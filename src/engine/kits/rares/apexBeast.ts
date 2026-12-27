// The Apex Beast, as the rare of the Wilds: its pounce and its frenzy as before.
//   Blood Rage — at half its life, and once more near the end: red eyes, twice as fast,
//     and "it takes less damage" (the user). A stun puts it out.
//   Quake — it rears up and slams both paws down: whoever is still near is blown off his feet.
//   Three Swipes — left, right, straight ahead, each lit first.
import type { BossMove, MarkShape, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { apexBeastKit } from "../apexBeast";
import { inMark, throwClear } from "../../BossMoves";
import { applyEffect, isPolymorphed, isStunned, makeEffect } from "../../StatusEffectSystem";
import { QUAKE_R, QUAKE_SLAMS, QUAKE_TICKS, RAGE_ROARS, RAGE_TICKS, SWIPE_AT, SWIPE_HALF, SWIPE_LIT, SWIPE_R, SWIPE_TICKS } from "./beats";
import { at, blow, by, inReach, nearest, rareKit, up, wayTo, type Power } from "./moves";

const RAGE = { below: [0.5, 0.2], takes: 0.6, faster: 2, runs: 1.3 };
const RAGE_SEC: Power = [7, 8, 9];
const QUAKE: Power = [1.4, 1.9, 2.1];
const SWIPE: Power = [1, 1.35, 1.55];
const TURNS = [-0.78, 0.78, 0];

function quake(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== QUAKE_SLAMS) return;
  for (const e of ctx.enemies) {
    if (!inReach(e) || !inMark(mv.mark!, e.pos)) continue;
    ctx.dealDamage(e, blow(unit, QUAKE), unit);
    if (!up(e)) continue;
    applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: 1.1 }));
    if (!getUnitDef(e.defId).immovable && !e.heldBy) throwClear(e, unit.pos, 176);
  }
}

function swipes(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const i = SWIPE_AT.findIndex((t) => t === mv.t);
  if (i < 0) return;
  for (const e of ctx.enemies) if (inReach(e) && inMark(mv.marks![i], e.pos)) ctx.dealDamage(e, blow(unit, SWIPE), unit);
}

export const rareApexKit = rareKit(
  apexBeastKit,
  [
    { id: "blood_rage", every: 1, urgent: true, start: (unit, _ctx, rare) => {
      const n = rare.used.blood_rage ?? 0;
      return n < RAGE.below.length && unit.hp <= unit.maxHp * RAGE.below[n] && !rare.rage
        ? { ticks: RAGE_TICKS, stopBefore: 0, aim: { x: unit.pos.x, y: unit.pos.y + 1 } }
        : null;
    }, step(unit, mv, ctx, rare) {
      if (mv.t !== RAGE_ROARS) return;
      rare.rage = secToTicks(by(unit, RAGE_SEC));
      ctx.spawnFloatingText(unit, "Blood Rage!", "crit");
    } },
    { id: "quake", every: 11, start: (unit, ctx) => {
      const mark: MarkShape = { kind: "quake", pos: at(unit.pos), r: QUAKE_R, at: QUAKE_SLAMS };
      const near = ctx.enemies.filter((e) => inReach(e) && inMark(mark, e.pos));
      return near.length > 0 ? { ticks: QUAKE_TICKS, stopBefore: QUAKE_SLAMS, aim: at(nearest(unit, near)[0]?.pos ?? near[0].pos), mark } : null;
    }, step: quake },
    { id: "three_swipes", every: 9, start: (unit, ctx) => {
      const foe = nearest(unit, ctx.enemies)[0];
      if (!foe || !inMark({ pos: unit.pos, r: 110 }, foe.pos)) return null;
      const way = wayTo(unit.pos, foe.pos);
      return { ticks: SWIPE_TICKS, stopBefore: SWIPE_AT[0], aim: at(foe.pos), marks: TURNS.map((turn, i) => ({ kind: "swipe", pos: at(unit.pos), r: SWIPE_R[i], arc: { way: way + turn, half: SWIPE_HALF[i] }, since: SWIPE_LIT[i], at: SWIPE_AT[i] })) };
    }, step: swipes },
  ],
  {
    // (Its frenzy has just set how fast it strikes.)
    onTick(unit, ctx) {
      const rare = unit.rare!;
      unit.moveSpeed = rare.speed;
      if (!rare.rage) return;
      rare.rage--;
      if (isStunned(unit) || isPolymorphed(unit)) {
        rare.rage = 0;
        ctx.spawnFloatingText(unit, "Calmed!", "heal");
      }
      if (!rare.rage) return;
      unit.attackSpeed /= RAGE.faster;
      unit.moveSpeed *= RAGE.runs;
    },
    modifyIncomingDamage: (unit, amount) => (unit.rare!.rage || unit.bossMove?.id === "blood_rage" ? amount * RAGE.takes : amount),
  }
);
