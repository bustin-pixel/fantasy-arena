// The Eclipse Herald, as the rare of the Eclipse Spire: his veil and his two faces as before.
//   Sun and Moon — a golden and a violet disc along two lit lines, out and back.
//   Trading Places — whoever is nearest and whoever is farthest change places.
//   Dark Moon — a black moon over the room: while it hangs there nothing heals. A stun
//     brings it down.
//   Ring of Twilight — two rings run out over the floor from him: the golden one burns,
//     the violet one slows.
import type { BossMove, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { eclipseHeraldKit } from "../eclipseHerald";
import { along, inMark } from "../../BossMoves";
import { applyEffect, isPolymorphed, isStunned, makeEffect } from "../../StatusEffectSystem";
import { DISCS_FLY, DISCS_OUT, DISCS_R, DISCS_TICKS, DISCS_WAIT, MOON_RISES, MOON_TICKS, PLACES_SWAP, PLACES_TICKS, RING_FAR, RING_GROWS, RING_LATER, RINGS_GO, RINGS_TICKS } from "./beats";
import { at, band, blow, by, inReach, middle, rareKit, span, toWall, up, wayTo, type Power } from "./moves";

const DISC: Power = [1, 1.25, 1.4];
const SWAP: Power = [0.7, 0.95, 1.1];
const MOON_SEC: Power = [7, 8, 9];
const RING: Power = [0.55, 0.75, 0.85];
const DARK = 1.3;

/** Where the discs are: 0 in his hands, 1 at the wall. */
export function discAt(t: number): number {
  const d = t - DISCS_FLY;
  if (d < 0) return 0;
  if (d <= DISCS_OUT) return d / DISCS_OUT;
  return Math.max(0, 1 - Math.max(0, d - DISCS_OUT - DISCS_WAIT) / DISCS_OUT);
}

function discs(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const [was, is] = [discAt(mv.t - 1), discAt(mv.t)];
  if (was === is) {
    // Turning round: on the way back they cut again.
    if (mv.t > DISCS_FLY) mv.struck = [];
    return;
  }
  const [lo, hi] = [Math.min(was, is) - 0.03, Math.max(was, is) + 0.03];
  mv.marks!.slice(0, 2).forEach((m, i) => {
    for (const e of ctx.enemies) {
      const u = along(m, e.pos);
      if (!inReach(e) || mv.struck?.includes(e.uid) || !inMark(m, e.pos) || u < lo || u > hi) continue;
      (mv.struck ??= []).push(e.uid);
      ctx.dealDamage(e, blow(unit, DISC), unit);
      if (!up(e)) continue;
      if (i === 0) applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 2, damagePerTick: Math.max(1, Math.round(unit.damage * 0.1)), tickIntervalSec: 0.5 }));
      else applyEffect(e, makeEffect("slow", { source: unit.uid, durationSec: 2, magnitude: 0.4 }));
    }
  });
}

function places(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== PLACES_SWAP) return;
  const [a, b] = mv.ties!.map((uid) => ctx.unitsByUid.get(uid));
  if (!a || !b || !inReach(a) || !inReach(b) || a.heldBy || b.heldBy) return;
  mv.spots = [at(a.pos), at(b.pos)];
  [a.pos, b.pos] = [at(b.pos), at(a.pos)];
  for (const e of [a, b]) {
    e.runTo = undefined;
    e.chargeTicks = 0;
    e.targetUid = null;
    ctx.dealDamage(e, blow(unit, SWAP), unit);
    if (up(e)) applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: 1 }));
  }
  // He has the far one before him now.
  if (up(b)) unit.targetUid = b.uid;
}

/** The two rings, which go on by themselves once they have left him. */
function stepRings(unit: Unit, ctx: KitCtx): void {
  const rare = unit.rare!;
  if (!rare.rings) return;
  for (const r of rare.rings) {
    r.t++;
    if (r.t <= 0) continue;
    const [was, is] = [(r.t - 1) * RING_GROWS, r.t * RING_GROWS];
    for (const e of ctx.enemies) {
      if (!inReach(e) || r.struck.includes(e.uid)) continue;
      const d = span(r.from, e.pos);
      if (d < was - 4 || d > is + 4) continue;
      r.struck.push(e.uid);
      ctx.dealDamage(e, blow(unit, RING), unit);
      if (!up(e)) continue;
      if (r.ink === "gold") applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 3, damagePerTick: Math.max(1, Math.round(unit.damage * 0.12)), tickIntervalSec: 0.5 }));
      else applyEffect(e, makeEffect("slow", { source: unit.uid, durationSec: 3, magnitude: 0.5 }));
    }
  }
  rare.rings = rare.rings.filter((r) => r.t * RING_GROWS < RING_FAR);
  if (rare.rings.length === 0) rare.rings = undefined;
}

export const rareHeraldKit = rareKit(
  eclipseHeraldKit,
  [
    { id: "sun_and_moon", every: 9, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies);
      if (foes.length === 0) return null;
      const one = wayTo(unit.pos, foes[0].pos);
      const other = foes.length > 1 ? wayTo(unit.pos, foes[foes.length - 1].pos) : one + 0.5;
      const back = DISCS_FLY + DISCS_OUT + DISCS_WAIT;
      const lanes = [one, other].map((way) => ({ kind: "disc" as const, pos: at(unit.pos), to: toWall(unit.pos, way), r: DISCS_R }));
      return { ticks: DISCS_TICKS, stopBefore: DISCS_FLY, aim: middle(foes), struck: [], marks: [...lanes.map((m) => ({ ...m, at: DISCS_FLY })), ...lanes.map((m) => ({ ...m, since: DISCS_FLY + 6, at: back }))] };
    }, step: discs },
    { id: "trading_places", every: 11, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.heldBy && !getUnitDef(e.defId).immovable);
      if (foes.length < 2 || dist(foes[0].pos, foes[foes.length - 1].pos) < 60) return null;
      return { ticks: PLACES_TICKS, stopBefore: PLACES_SWAP, aim: middle(foes), ties: [foes[0].uid, foes[foes.length - 1].uid] };
    }, step: places },
    { id: "ring_of_twilight", every: 10, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies);
      return foes.length > 0 ? { ticks: RINGS_TICKS, stopBefore: RINGS_GO, aim: at(foes[0].pos) } : null;
    }, step(unit, mv, _ctx, rare) {
      if (mv.t !== RINGS_GO) return;
      rare.rings = [
        { ink: "gold", from: at(unit.pos), t: 0, struck: [] },
        { ink: "violet", from: at(unit.pos), t: -RING_LATER, struck: [] },
      ];
    } },
    { id: "dark_moon", every: 18, start: (unit, ctx, rare) => {
      const foes = band(unit, ctx.enemies);
      if (rare.moon || !foes.some((e) => e.hp < e.maxHp * 0.85)) return null;
      return { ticks: MOON_TICKS, stopBefore: MOON_RISES, aim: middle(foes) };
    }, step(unit, mv, _ctx, rare) {
      if (mv.t === MOON_RISES) rare.moon = { t: 0, of: secToTicks(by(unit, MOON_SEC)) };
    } },
  ],
  {
    onTick(unit, ctx) {
      const rare = unit.rare!;
      // (Which face he wears sets his blow; and he keeps what his level gives him.)
      unit.damage = Math.round(rare.blow * (unit.mysticForm === "dark" ? DARK : 1));
      stepRings(unit, ctx);
      if (!rare.moon) return;
      rare.moon.t++;
      if (isStunned(unit) || isPolymorphed(unit)) {
        ctx.spawnFloatingText(unit, "The moon falls!", "heal");
        rare.moon = undefined;
      } else if (rare.moon.t >= rare.moon.of) rare.moon = undefined;
    },
  }
);
