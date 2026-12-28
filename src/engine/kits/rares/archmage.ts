// The Archmage, as the rare of the Sealed Vault: his grimoire and his blink as before.
// (In anybody's warband he is just that: none of this.)
//   He calls wisps ("he should summon wisps as well", the user).
//   Gravity Well — a violet hole drags everybody near to it, then bursts.
//   Time Stop — a clock on the floor; when its hand has gone round, whoever stands on it stands still.
//   Meteor Rain — five circles, five rocks, one after another.
//   Four of Him — one of the four is real. The others cast too, but break at a touch.
import type { BossMove, MarkShape, Unit } from "@/types";
import type { KitCtx, UnitKit } from "../UnitKit";
import { getUnitDef } from "@/data/units";
import { dir, dist } from "@/utils/math";
import { archMageKit } from "../archMage";
import { inMark, thickest } from "../../BossMoves";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import { CLOCK_R, CLOCK_STRIKES, CLOCK_TICKS, METEOR_APART, METEOR_FIRST, METEOR_LIT, METEOR_R, METEOR_TICKS, METEORS, SPLIT_TICKS, SPLITS, WELL_BURSTS, WELL_OPENS, WELL_R, WELL_REACH, WELL_TICKS, WISPS, WISPS_COME, WISPS_TICKS } from "./beats";
import { at, band, blow, by, called, inReach, inRoom, middle, rareKit, reach, up, type Power } from "./moves";

const WISP = { life: 0.05, hits: 0.45, most: 4 };
const WELL: Power = [1.5, 2, 2.3];
/** How far it drags them in a tick, close by; less farther out. */
const DRAG: Power = [1.9, 2.1, 2.2];
const FROZEN_SEC: Power = [3, 3.5, 4];
const METEOR: Power = [1.05, 1.4, 1.6];
const FOUR = { below: 0.75, hits: 0.4, out: 84 };

const pictures = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.pictureOf === unit.uid);

function wisps(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== WISPS_COME) return;
  for (const p of mv.spots!) ctx.spawnUnit("arcane_wisp", unit.team, p, (u) => called(unit, u, WISP.life, WISP.hits), true);
}

function well(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const m = mv.mark!;
  if (mv.t >= WELL_OPENS && mv.t < WELL_BURSTS) {
    for (const e of ctx.enemies) {
      if (!inReach(e) || e.heldBy || getUnitDef(e.defId).immovable) continue;
      const d = dist(e.pos, m.pos);
      if (d > WELL_REACH || d < 7) continue;
      const v = dir(e.pos, m.pos);
      const pull = by(unit, DRAG) * (1 - 0.5 * (d / WELL_REACH));
      e.pos = { x: e.pos.x + v.x * pull, y: e.pos.y + v.y * pull };
    }
  }
  if (mv.t !== WELL_BURSTS) return;
  for (const e of ctx.enemies) if (inReach(e) && inMark(m, e.pos)) ctx.dealDamage(e, blow(unit, WELL), unit);
}

function clock(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== CLOCK_STRIKES) return;
  mv.struck = [];
  for (const e of ctx.enemies) {
    if (!inReach(e) || !inMark(mv.mark!, e.pos)) continue;
    mv.struck.push(e.uid);
    applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: by(unit, FROZEN_SEC), taps: true }));
    ctx.spawnFloatingText(e, "Frozen!", "crit");
  }
}

function meteors(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  for (const m of mv.marks!) {
    if (m.at !== mv.t) continue;
    for (const e of ctx.enemies) {
      if (!inReach(e) || !inMark(m, e.pos)) continue;
      ctx.dealDamage(e, blow(unit, METEOR), unit);
      if (up(e)) applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 3, damagePerTick: Math.max(1, Math.round(unit.damage * 0.12)), tickIntervalSec: 0.5 }));
    }
  }
}

function split(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== SPLITS) return;
  const [mine, ...others] = mv.spots!;
  unit.pos = at(mine);
  for (const p of others) {
    ctx.spawnUnit("archmage_double", unit.team, p, (u) => {
      u.pictureOf = unit.uid;
      // On the bar he looks as hurt as he is.
      u.maxHp = unit.maxHp;
      u.hp = unit.hp;
      u.damage = Math.max(1, Math.round(unit.damage * FOUR.hits));
      u.facing = unit.facing;
      u.attackCooldown = 12 + others.indexOf(p) * 7;
    }, true);
  }
  // Nobody knows any more which one he was after.
  for (const e of ctx.enemies) if (e.targetUid === unit.uid) e.targetUid = null;
}

export const rareArchmageKit = rareKit(archMageKit, [
  { id: "meteor_rain", every: 11, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies);
    if (foes.length === 0) return null;
    // On each of them once; what is left over falls close by.
    const marks: MarkShape[] = Array.from({ length: METEORS }, (_, i) => {
      const e = foes[i % foes.length];
      const pos = i < foes.length ? at(e.pos) : inRoom(reach(e.pos, ctx.rng.next() * Math.PI * 2, 58));
      const since = METEOR_FIRST + METEOR_APART * i;
      return { kind: "meteor", pos, r: METEOR_R, since, at: since + METEOR_LIT };
    });
    return { ticks: METEOR_TICKS, stopBefore: METEOR_FIRST + METEOR_LIT, aim: middle(foes), marks };
  }, step: meteors },
  { id: "call_wisps", every: 16, start: (unit, ctx) => {
    if (ctx.allies.filter((a) => a.defId === "arcane_wisp").length > WISP.most - WISPS + 1) return null;
    const foe = middle(ctx.enemies.filter(up));
    const way = Math.atan2(foe.y - unit.pos.y, foe.x - unit.pos.x);
    return { ticks: WISPS_TICKS, stopBefore: WISPS_COME, aim: foe, spots: Array.from({ length: WISPS }, (_, i) => inRoom(reach(unit.pos, way + (i - 1) * 1.15, 52))) };
  }, step: wisps },
  { id: "gravity_well", every: 13, start: (unit, ctx) => {
    const to = thickest(unit, ctx.enemies, 420, 120);
    if (!to) return null;
    const pos = inRoom(to.pos, 60);
    return { ticks: WELL_TICKS, stopBefore: WELL_BURSTS, aim: pos, mark: { kind: "well", pos, r: WELL_R, at: WELL_BURSTS } };
  }, step: well },
  { id: "four_of_him", every: 18, start: (unit, ctx) => {
    if (unit.hp > unit.maxHp * FOUR.below || pictures(unit, ctx).length > 0) return null;
    const mid = inRoom(unit.pos, FOUR.out + 34);
    const spots = [0, 1, 2, 3].map((i) => inRoom(reach({ x: mid.x, y: Math.max(200, mid.y) }, Math.PI / 4 + (i * Math.PI) / 2, FOUR.out)));
    // Which of them he is.
    const n = Math.floor(ctx.rng.next() * 4) % 4;
    return { ticks: SPLIT_TICKS, stopBefore: SPLITS, aim: { x: unit.pos.x, y: unit.pos.y + 1 }, spots: [spots[n], ...spots.filter((_, i) => i !== n)] };
  }, step: split },
  { id: "time_stop", every: 14, start: (unit, ctx) => {
    const to = thickest(unit, ctx.enemies, 420, CLOCK_R);
    if (!to) return null;
    const pos = inRoom(to.pos, 70);
    return { ticks: CLOCK_TICKS, stopBefore: CLOCK_STRIKES, aim: pos, mark: { kind: "clock", pos, r: CLOCK_R, at: CLOCK_STRIKES } };
  }, step: clock },
], {
  // They go when he goes.
  onDeath(unit, ctx) {
    for (const a of pictures(unit, ctx)) ctx.devour(a);
  },
});

/** One of his pictures: it stands there, shoots, and breaks at the first touch. */
export const archmageDoubleKit: UnitKit = {
  roleClass: "ranged",
  onTick(unit, ctx) {
    const him = ctx.unitsByUid.get(unit.pictureOf ?? "");
    if (!him || !up(him)) return ctx.devour(unit);
    unit.hp = Math.max(1, him.hp);
  },
  onWouldTakeDamage(unit, _amount, _source, ctx) {
    ctx.spawnFloatingText(unit, "Not him!", "crit");
    ctx.devour(unit);
    return true;
  },
};
