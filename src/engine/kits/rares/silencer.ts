// The Silencer, as the rare of the Rogue's Den: he slips half of all blows and goes on
// his spree as before (he shares both with the Outlaw).
//   Red Thread — a thread to one of them. When it is drawn in he stands behind that one:
//     one deadly stab. Hurt him enough, or stun him, and it snaps.
//   Smoke Bomb — part of the room fills with smoke. Nobody can aim at him in there, and
//     he strikes out of it, each time from another side.
//   Shadow Doubles — three shadows, each behind another of them; each stabs once.
//   Hush — a black knife at the healer or a mage, who then cannot cast until it is shaken off.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx } from "../UnitKit";
import { getUnitDef } from "@/data/units";
import { FIELD_WIDTH } from "@/utils/constants";
import { dist } from "@/utils/math";
import { outlawKit } from "../outlaw";
import { getKit } from "../UnitKit";
import { inMark, MARK_DEPTH, thickest } from "../../BossMoves";
import { applyEffect, isPolymorphed, isStunned, makeEffect } from "../../StatusEffectSystem";
import { HUSH_HITS, HUSH_THROWS, HUSH_TICKS, SHADE_R, SHADES, SHADES_STAB, SHADES_TICKS, SMOKE_BURSTS, SMOKE_R, SMOKE_SHOWN, SMOKE_STABS, SMOKE_TICKS, THREAD_CUTS, THREAD_TICKS } from "./beats";
import { at, band, blow, by, inReach, inRoom, lost, rareKit, up, type Power } from "./moves";

const THREAD: Power = [2.8, 3.5, 4];
const THREAD_SNAPS = 0.05;
const SMOKE: Power = [1.2, 1.55, 1.75];
const SHADE: Power = [1.15, 1.5, 1.7];
const HUSH: Power = [0.9, 1.2, 1.4];
const HUSH_SEC: Power = [5, 6, 7];

/** Behind him, as he faces; where there is floor. */
const behind = (e: Unit): Vec2 => {
  const off = e.radius * 2 - 14;
  const x = e.pos.x + (e.facing >= 0 ? -off : off);
  // (With the wall at his back: the other side of him, then.)
  return inRoom({ x: x < 20 || x > FIELD_WIDTH - 20 ? 2 * e.pos.x - x : x, y: e.pos.y - 3 }, 20);
};
const isHealer = (e: Unit): boolean => getKit(e.defId)?.roleClass === "support";
const isCaster = (e: Unit): boolean => getUnitDef(e.defId).school === "magic" || !!getKit(e.defId)?.fireAbility;
/** Healers first, then the mages, then whoever stands farthest back. */
function softest(unit: Unit, ctx: KitCtx): Unit[] {
  const rank = (e: Unit): number => (isHealer(e) ? 0 : getUnitDef(e.defId).school === "magic" ? 1 : getUnitDef(e.defId).range > 80 ? 2 : 3);
  return band(unit, ctx.enemies).filter(inReach).sort((a, b) => rank(a) - rank(b) || dist(unit.pos, b.pos) - dist(unit.pos, a.pos) || (a.uid < b.uid ? -1 : 1));
}

function thread(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  mv.life ??= unit.hp + unit.shieldHp;
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (mv.t > THREAD_CUTS) return;
  if (!prey || !inReach(prey) || isStunned(unit) || isPolymorphed(unit) || lost(unit, mv) >= THREAD_SNAPS) {
    ctx.spawnFloatingText(unit, "The thread snaps!", "heal");
    mv.over = { t: mv.t, how: "hurt" };
    mv.ticks = mv.t + 8;
    return;
  }
  mv.aim = at(prey.pos);
  if (mv.t < THREAD_CUTS) return;
  mv.caught = at(unit.pos);
  unit.pos = behind(prey);
  unit.targetUid = prey.uid;
  mv.aim = at(prey.pos);
  mv.hitAt = mv.t;
  ctx.dealDamage(prey, blow(unit, THREAD), unit);
}

function smoke(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < SMOKE_BURSTS) return;
  if (mv.t === SMOKE_BURSTS) {
    mv.untouchable = true;
    for (const e of ctx.enemies) if (e.targetUid === unit.uid) e.targetUid = null;
  }
  const i = SMOKE_STABS.indexOf(mv.t as (typeof SMOKE_STABS)[number]);
  if (i >= 0) {
    // Whoever is nearest to the smoke and has not had it yet.
    const foes = ctx.enemies.filter((e) => inReach(e) && !e.heldBy).sort((a, b) => Number(mv.struck!.includes(a.uid)) - Number(mv.struck!.includes(b.uid)) || dist(a.pos, mv.caught!) - dist(b.pos, mv.caught!) || (a.uid < b.uid ? -1 : 1));
    const e = foes[0];
    if (e) {
      mv.struck!.push(e.uid);
      unit.pos = behind(e);
      mv.aim = at(e.pos);
      mv.hitAt = mv.t;
      // Out of the smoke he can be hit like anybody else.
      mv.untouchable = undefined;
      ctx.dealDamage(e, blow(unit, SMOKE), unit);
    }
  } else if (mv.hitAt !== undefined && mv.t === mv.hitAt + SMOKE_SHOWN) {
    const a = 1.1 + mv.struck!.length * 2.2;
    unit.pos = inRoom({ x: mv.caught!.x + Math.cos(a) * 40, y: mv.caught!.y + Math.sin(a) * 40 * MARK_DEPTH }, 24);
    mv.untouchable = true;
    for (const e of ctx.enemies) if (e.targetUid === unit.uid) e.targetUid = null;
  }
  if (mv.t === mv.ticks - 1) mv.untouchable = undefined;
}

function doubles(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== SHADES_STAB) return;
  const hit = new Set<string>();
  for (const m of mv.marks!) {
    for (const e of ctx.enemies) {
      if (!inReach(e) || hit.has(e.uid) || !inMark(m, e.pos)) continue;
      hit.add(e.uid);
      ctx.dealDamage(e, blow(unit, SHADE), unit);
    }
  }
}

function hush(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (prey && mv.t <= HUSH_HITS) mv.aim = at(prey.pos);
  if (mv.t !== HUSH_HITS || !prey || !inReach(prey)) return;
  ctx.dealDamage(prey, blow(unit, HUSH), unit);
  if (!up(prey)) return;
  applyEffect(prey, makeEffect("silence", { source: unit.uid, durationSec: by(unit, HUSH_SEC) }));
  prey.castTicks = prey.castTicksMax = 0;
  prey.castTargetUid = null;
  ctx.spawnFloatingText(prey, "Hushed!", "crit");
}

export const rareSilencerKit = rareKit(outlawKit, [
  { id: "hush", every: 12, start: (unit, ctx) => {
    const prey = softest(unit, ctx).find((e) => isHealer(e) || isCaster(e));
    return prey ? { ticks: HUSH_TICKS, stopBefore: HUSH_THROWS, aim: at(prey.pos), wants: prey.uid } : null;
  }, step: hush },
  { id: "red_thread", every: 13, start: (unit, ctx) => {
    const prey = softest(unit, ctx)[0];
    return prey ? { ticks: THREAD_TICKS, stopBefore: THREAD_CUTS, aim: at(prey.pos), wants: prey.uid } : null;
  }, step: thread },
  { id: "shadow_doubles", every: 10, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies).filter(inReach).slice(0, SHADES);
    if (foes.length === 0) return null;
    return { ticks: SHADES_TICKS, stopBefore: SHADES_STAB, aim: at(foes[0].pos), marks: foes.map((e) => ({ kind: "shade", pos: at(e.pos), r: SHADE_R, at: SHADES_STAB })), spots: foes.map((e) => behind(e)) };
  }, step: doubles },
  { id: "smoke_bomb", every: 16, start: (unit, ctx) => {
    const to = thickest(unit, ctx.enemies, 300, SMOKE_R);
    if (!to) return null;
    // Between him and them.
    const mid = inRoom({ x: (unit.pos.x + to.pos.x) / 2, y: (unit.pos.y + to.pos.y) / 2 }, 70);
    return { ticks: SMOKE_TICKS, stopBefore: SMOKE_BURSTS, aim: at(to.pos), caught: mid, struck: [] };
  }, step: smoke },
]);
