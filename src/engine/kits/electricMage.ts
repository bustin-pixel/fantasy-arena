// Electric Mage (defId "electric_mage") — a ranged burst caster. One mechanic:
//   Chain Lightning — a ~2s cast (8s cooldown) that arcs from the mage to its cast
//                     target (or the nearest enemy if it died mid-cast), then jumps
//                     to the nearest un-hit enemy within range, up to 5 targets —
//                     heavy damage decaying 20% per jump, briefly stunning each.
//   Paralyze (Rare) — it stuns them all.
//   Bouncing Bolt (Epic) — with too few foes it comes back, till it has struck five times. It goes
//                     from one to the next so that you can follow it (onTick).
//   Thundercloud (Legendary) — a cloud over the foes strikes one of them every second.
// Pure cast-time ability (no projectile rider, no defId gating): the engine owns
// the cast bar and fires this on completion via fireAbility. It always has a reason
// to cast (there's an enemy to arc at), so no wantsToCast gate is needed.
import type { Unit } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { applyEffect, hasEffect, makeEffect } from "../StatusEffectSystem";
import { grownHit } from "../Growth";
import { thickest } from "../BossMoves";
import { knows, learned } from "@/data/promotions";
import { lay, ownCast, stepPatch } from "./ground";

const MAX_TARGETS = 5;
const JUMP_RADIUS = 130;
const STUN_SEC = 0.8;

// Fired when the cast completes. Re-acquires the nearest enemy as the arc origin
// if the cast target died during the wind-up; then chains jump-to-nearest-un-hit,
// decaying per jump. Deterministic: ties broken by uid. Exported for the
// Archmage's Grand Grimoire, which can roll the same bolt.
export function castChainLightning(ctx: KitCtx): boolean {
  const { unit, unitsByUid, enemies } = ctx;
  let origin = unit.castTargetUid ? unitsByUid.get(unit.castTargetUid) : null;
  if (!origin || origin.state === "dead") {
    origin = null;
    let nd = Infinity;
    for (const e of enemies) {
      if (e.state === "dead") continue;
      const d = dist(unit.pos, e.pos);
      if (d < nd || (d === nd && origin && e.uid < origin.uid)) {
        nd = d;
        origin = e;
      }
    }
  }
  if (!origin) return false; // no enemies left — the cast fizzles harmlessly

  if (learned(unit, "bouncing_bolt")) {
    unit.raised!.bolt = { uid: origin.uid, from: { x: unit.pos.x, y: unit.pos.y - unit.radius * 0.4 }, left: MAX_TARGETS, wait: 0, dmg: grownHit(unit, 30), hits: {} };
    return true;
  }
  let dmg = grownHit(unit, 30);
  const numbs = knows(unit, "paralyze"); // (the Archmage's always does)
  const hit = new Set<string>();
  let current: Unit | null = origin;
  let from = { x: unit.pos.x, y: unit.pos.y - unit.radius * 0.4 };

  for (let i = 0; i < MAX_TARGETS && current; i++) {
    ctx.dealDamage(current, Math.round(dmg), unit);
    if (numbs) applyEffect(current, makeEffect("stun", { source: unit.uid, durationSec: STUN_SEC }));
    if (numbs && hasEffect(current, "stun")) ctx.did?.("shocks");
    ctx.spawnVfx({
      kind: "lightning",
      pos: { x: from.x, y: from.y },
      to: { x: current.pos.x, y: current.pos.y },
      life: secToTicks(0.35),
      maxLife: secToTicks(0.35),
      color: "#fde047",
      // (Only the first comes out of the staff.)
      fromUid: i === 0 ? unit.uid : undefined,
    });
    hit.add(current.uid);
    from = { x: current.pos.x, y: current.pos.y };
    dmg *= 0.8; // decay per jump

    let next: Unit | null = null;
    let nd = Infinity;
    for (const e of enemies) {
      if (e.state === "dead" || hit.has(e.uid)) continue;
      const d = dist(current.pos, e.pos);
      if (d <= JUMP_RADIUS && (d < nd || (d === nd && next && e.uid < next.uid))) {
        nd = d;
        next = e;
      }
    }
    current = next;
  }
  if (hit.size === MAX_TARGETS) ctx.did?.("chains");
  return true;
}

/** From one strike of a Bouncing Bolt to the next, in ticks. */
export const HOP = 4;
export const CLOUD_R = 130;
/** So high over the floor it hangs (field units). */
export const CLOUD_UP = 118;
const CLOUD_SEC = 8;
const CLOUD_HIT = 20;
/** It drifts after them, so far a second. */
const DRIFT = 26;

/** One strike of it, and on to the next: whom it has struck least, the nearest of those; and if there is nobody
 *  else, out of the mage's staff into the same one again. */
function bounce(unit: Unit, ctx: KitCtx): void {
  const b = unit.raised!.bolt!;
  if (b.wait > 0) return void b.wait--;
  let foe = ctx.unitsByUid.get(b.uid);
  if (!foe || foe.state === "dead") foe = nextFor(b.from, ctx.enemies, b.hits, "") ?? undefined;
  if (!foe) return void (unit.raised!.bolt = undefined);
  const first = b.left === MAX_TARGETS;
  ctx.dealDamage(foe, Math.round(b.dmg), unit);
  applyEffect(foe, makeEffect("stun", { source: unit.uid, durationSec: STUN_SEC }));
  if (hasEffect(foe, "stun")) ctx.did?.("shocks");
  b.hits[foe.uid] = (b.hits[foe.uid] ?? 0) + 1;
  ctx.spawnVfx({ kind: "lightning", pos: { ...b.from }, to: { ...foe.pos }, life: secToTicks(0.3), maxLife: secToTicks(0.3), color: "#fde047", fromUid: first || b.from.y === -1 ? unit.uid : undefined });
  if (Object.keys(b.hits).length === MAX_TARGETS) ctx.did?.("chains");
  if (--b.left <= 0) return void (unit.raised!.bolt = undefined);
  const to = nextFor(foe.pos, ctx.enemies.filter((e) => dist(e.pos, foe.pos) <= JUMP_RADIUS), b.hits, foe.uid);
  // (Nobody else there: it comes out of the staff again.)
  b.from = to ? { ...foe.pos } : { x: unit.pos.x, y: -1 };
  b.uid = (to ?? foe).uid;
  b.dmg *= 0.8;
  b.wait = HOP - 1;
}
function nextFor(at: { x: number; y: number }, foes: readonly Unit[], hits: Record<string, number>, not: string): Unit | null {
  let best: Unit | null = null;
  const how = (e: Unit): [number, number] => [hits[e.uid] ?? 0, dist(at, e.pos)];
  for (const e of foes) {
    if (e.state === "dead" || e.uid === not) continue;
    const [n, d] = how(e);
    const [bn, bd] = best ? how(best) : [Infinity, Infinity];
    if (n < bn || (n === bn && (d < bd || (d === bd && e.uid < best!.uid)))) best = e;
  }
  return best;
}

export const electricMageKit: UnitKit = {
  roleClass: "ranged",

  onTick(unit, ctx) {
    if (!unit.raised) return;
    if (unit.raised.bolt) bounce(unit, ctx);
    const p = unit.raised.patch;
    if (p) {
      const to = thickest(unit, ctx.enemies, 900, CLOUD_R);
      const far = to ? dist(p, to.pos) : 0;
      if (to && far > 4) {
        const step = Math.min(far, DRIFT / secToTicks(1)) / far;
        [p.x, p.y] = [p.x + (to.pos.x - p.x) * step, p.y + (to.pos.y - p.y) * step];
      }
    }
    stepPatch(unit, ctx, secToTicks(1), (c, foes) => {
      if (foes.length === 0) return;
      const foe = ctx.rng.pick(foes);
      ctx.dealDamage(foe, grownHit(unit, CLOUD_HIT), unit);
      ctx.spawnVfx({ kind: "lightning", pos: { x: c.x + (foe.pos.x - c.x) * 0.45, y: c.y - CLOUD_UP + 22 }, to: { ...foe.pos }, life: secToTicks(0.3), maxLife: secToTicks(0.3), color: "#fde047", look: "sky_bolt", uid: foe.uid });
    });
  },

  onActTick(unit, ctx) {
    const under = () => thickest(unit, ctx.enemies, 520, CLOUD_R);
    return ownCast(unit, "thundercloud", 3, () => !!under(), () => {
      const at = under();
      if (!at) return;
      lay(unit, "thundercloud", at.pos, CLOUD_R, CLOUD_SEC);
      ctx.spawnFloatingText(unit, "Thundercloud!", "crit");
    });
  },

  fireAbility: castChainLightning,
};
