// Bloater & Bloatling — the floor-5 Depths boss, a Slime-style splitter.
//   Putrid Burst — on death it ruptures, dealing AoE damage to every enemy in a
//                  radius and leaving a lingering poison cloud on each (onDeath).
//                  A unit only dies once, so the burst is one-shot and chain kills
//                  are safe.
//   Sloughing Mass — the boss spawns a Bloatling each time its HP crosses a 25%
//                  threshold (up to 3), exactly the Slime's split mechanic.
//                  Bloatlings are terminal (never split) but rupture weaker.
// Its big moves (engine/BossMoves: marked first; nothing holds a boss, BOSS_WARDS in data/units):
//   Belly Flop   — every mode. Leaps onto the thickest of the band.
//   Feast        — Hard and Elite, on Normal below half his life. Grabs a Bloatling of
//                  its own and eats it, for as much life as the Bloatling had left.
//                  Kill it in its hand.
//   Bursting Point — Elite. The killing blow makes it swell for three seconds
//                  instead; then it bursts across half the room.
import type { UnitKit, KitCtx } from "./UnitKit";
import type { BossMove, Unit } from "@/types";
import { getUnitDef } from "@/data/units";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { inMark, isAirborne, thickest } from "../BossMoves";
import { hardMove } from "../BossStrength";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { grownHit } from "../Growth";

const CLOUD_RADIUS = 110;

/** The first big move comes this long after it joins; then ABILITIES says. */
const FIRST_MOVE = secToTicks(4);

const FLOP_REACH = 230;
/** Half as wide as the mark, and the blow, in times his own. On Hard and Elite he
 *  has more weight behind it: a move costs him the blows he would have struck. */
const FLOP = {
  normal: { r: 95, blow: 1.6 },
  hard: { r: 115, blow: 2.8 },
  elite: { r: 120, blow: 3.5 },
};
const flopOf = (unit: Unit) => FLOP[unit.bossTier ?? "normal"];
const FLOP_LEAPS = secToTicks(1.1);
const FLOP_LANDS = FLOP_LEAPS + secToTicks(0.7);
const FLOP_TICKS = FLOP_LANDS + secToTicks(1.3); // on his belly, then up again
const FLOP_STUN_SEC = 0.6;

const FEAST_REACH = 150;
const FEAST_EATS = secToTicks(2);
const FEAST_SWALLOWS = FEAST_EATS + secToTicks(0.8);
const FEAST_TICKS = FEAST_SWALLOWS + secToTicks(0.4);

const BURST_R = 240;
const BURST_TICKS = secToTicks(3);
const BURST_DAMAGE = 5; // times his own blow

const swelling = (unit: Unit): boolean => unit.bossMove?.id === "bursting";

// Rupture shared by the boss and its spawn: AoE damage + poison cloud.
// Iterating ctx.enemies (the death-moment live snapshot in unit order) with the
// dead-skip matches the old state.units scan exactly, and the skip also guards
// the poison from landing on a foe killed mid-burst.
function putridBurst(
  unit: Unit,
  ctx: KitCtx,
  damage: number,
  poisonSec: number,
  poisonTick: number,
  reaches: (e: Unit) => boolean = (e) => dist(unit.pos, e.pos) <= CLOUD_RADIUS
): void {
  for (const e of ctx.enemies) {
    if (e.state === "dead") continue;
    if (reaches(e)) {
      ctx.dealDamage(e, damage, unit);
      applyEffect(
        e,
        makeEffect("poison", {
          source: unit.uid,
          durationSec: poisonSec,
          damagePerTick: grownHit(unit, poisonTick),
          tickIntervalSec: 0.5,
        })
      );
    }
  }
}

function ripple(unit: Unit, ctx: KitCtx): void {
  ctx.spawnVfx({
    kind: "slam",
    pos: { x: unit.pos.x, y: unit.pos.y },
    life: secToTicks(0.6),
    maxLife: secToTicks(0.6),
    color: getUnitDef(unit.defId).accent,
  });
}

/** The blow that would have killed him sets him swelling. */
function swell(unit: Unit, slayerUid: string): void {
  const from = { x: unit.pos.x, y: unit.pos.y };
  unit.castTicks = unit.castTicksMax = 0;
  unit.bossMove = {
    id: "bursting", t: 0, ticks: BURST_TICKS, stopBefore: 0, from, aim: from, untouchable: true,
    mark: { kind: "burst", pos: from, r: BURST_R, at: BURST_TICKS },
    slayerUid,
  };
}

/** A Bloatling of its own near enough to grab. */
function snack(unit: Unit, ctx: KitCtx): Unit | null {
  let best: Unit | null = null;
  let near = FEAST_REACH;
  for (const a of ctx.allies) {
    if (a.defId !== "bloatling" || a.state === "dead" || a.heldBy) continue;
    const d = dist(unit.pos, a.pos);
    if (d < near) {
      near = d;
      best = a;
    }
  }
  return best;
}

function stepFlop(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < FLOP_LEAPS || mv.t >= FLOP_LANDS) return;
  const p = (mv.t + 1 - FLOP_LEAPS) / (FLOP_LANDS - FLOP_LEAPS);
  unit.pos.x = mv.from.x + (mv.aim.x - mv.from.x) * p;
  unit.pos.y = mv.from.y + (mv.aim.y - mv.from.y) * p;
  if (mv.t + 1 < FLOP_LANDS) return;
  ctx.spawnVfx({
    kind: "slam",
    look: "belly_flop",
    pos: { x: unit.pos.x, y: unit.pos.y },
    r: flopOf(unit).r,
    life: secToTicks(0.6),
    maxLife: secToTicks(0.6),
    color: getUnitDef(unit.defId).accent,
  });
  for (const e of ctx.enemies) {
    if (e.state === "dead" || isAirborne(e) || !inMark(mv.mark!, e.pos)) continue;
    const had = e.hp + e.shieldHp;
    ctx.dealDamage(e, Math.round(unit.damage * flopOf(unit).blow), unit);
    // Whoever dodged it is not winded by it either.
    if (e.hp > 0 && e.hp + e.shieldHp < had) applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: FLOP_STUN_SEC }));
  }
  if (mv.slayerUid) swell(unit, mv.slayerUid);
}

function stepFeast(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = ctx.unitsByUid.get(mv.preyUid!);
  if (mv.t < FEAST_EATS && prey) {
    // Pulled in front of him, and held there.
    const pull = Math.min(1, (mv.t + 1) / 6);
    prey.pos.x += (mv.aim.x - prey.pos.x) * pull;
    prey.pos.y += (mv.aim.y - prey.pos.y) * pull;
  } else if (mv.t === FEAST_EATS && prey) {
    mv.gain = prey.hp;
    ctx.devour(prey);
  } else if (mv.t === FEAST_SWALLOWS && mv.gain) {
    ctx.heal(unit, mv.gain);
  }
}

export const bloaterKit: UnitKit = {
  roleClass: "melee",

  fireAbility(ctx) {
    const { unit } = ctx;
    if (unit.bossPhase === 0) {
      unit.bossPhase = 1;
      unit.abilityCooldown = FIRST_MOVE;
      return false;
    }
    const from = { x: unit.pos.x, y: unit.pos.y };
    // Never twice running: between two meals he leaps.
    const prey = hardMove(unit) && unit.bossStacks === 0 && unit.hp < unit.maxHp ? snack(unit, ctx) : null;
    if (prey) {
      // To one side of him or in front, where his hand can be seen.
      const at = dir(unit.pos, prey.pos);
      const to = at.y >= 0 ? at : { x: at.x < 0 ? -1 : 1, y: 0 };
      prey.heldBy = unit.uid;
      unit.bossStacks = 1;
      unit.bossMove = {
        id: "feast", t: 0, ticks: FEAST_TICKS, stopBefore: FEAST_EATS, from,
        aim: { x: from.x + to.x * 58, y: from.y + (to.x === 0 && to.y === 0 ? 34 : to.y * 34) },
        preyUid: prey.uid,
      };
      return true;
    }
    const under = thickest(unit, ctx.enemies, FLOP_REACH, flopOf(unit).r);
    if (!under) return false;
    // Not into a wall, and not so high up that his head leaves the screen.
    const aim = { x: clamp(under.pos.x, 60, FIELD_WIDTH - 60), y: clamp(under.pos.y, 114, 650) };
    unit.bossStacks = 0;
    unit.bossMove = {
      id: "belly_flop", t: 0, ticks: FLOP_TICKS, stopBefore: FLOP_LEAPS, from, aim,
      air: [FLOP_LEAPS, FLOP_LANDS],
      mark: { kind: "flop", pos: aim, r: flopOf(unit).r, at: FLOP_LANDS },
    };
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "belly_flop") stepFlop(unit, mv, ctx);
    else if (mv.id === "feast") stepFeast(unit, mv, ctx);
    else if (mv.t === mv.ticks - 1) {
      // The last blow was struck three seconds ago; its owner gets the kill.
      ctx.dealDamage(unit, unit.maxHp, ctx.unitsByUid.get(mv.slayerUid ?? "") ?? unit);
    }
  },

  // Bursting Point: the blow that kills him sets him off instead.
  onWouldDie(unit, source) {
    if (unit.bossTier !== "elite" || swelling(unit)) return false;
    unit.hp = 1;
    unit.effects = [];
    // In mid-leap he comes down first.
    if (isAirborne(unit)) unit.bossMove!.slayerUid = source.uid;
    else swell(unit, source.uid);
    return true;
  },
  onWouldTakeDamage(unit) {
    return swelling(unit) && unit.bossMove!.t < BURST_TICKS - 1;
  },

  // Sloughing Mass: spawn a Bloatling each time HP crosses a 25% threshold (at
  // 75/50/25% remaining → up to 3). Same shape as the Slime's split: fires
  // post-hit on a surviving boss (the onDamaged seam already gates hp > 0), and
  // the spawn routes through the same-tick damageSpawns queue.
  onDamaged(unit, _amount, _source, ctx) {
    const thresholdsCrossed = Math.floor((1 - unit.hp / unit.maxHp) / 0.25);
    const wantSplits = Math.min(3, thresholdsCrossed);
    while (unit.splitsSpawned < wantSplits) {
      unit.splitsSpawned++;
      const side = unit.splitsSpawned % 2 === 0 ? 1 : -1;
      ctx.spawnUnit("bloatling", unit.team, {
        x: unit.pos.x + side * 30,
        y: unit.pos.y + 20,
      });
      ctx.spawnVfx({
        kind: "frost",
        pos: { x: unit.pos.x, y: unit.pos.y },
        life: secToTicks(0.3),
        maxLife: secToTicks(0.3),
        color: getUnitDef(unit.defId).accent,
        look: "summon", // sound only: the goo fling (engine/SummonFx) is the look
      });
    }
  },

  onDeath(unit, ctx) {
    if (!swelling(unit)) {
      putridBurst(unit, ctx, grownHit(unit, 30), 4, 4);
      ripple(unit, ctx);
      return;
    }
    const mark = unit.bossMove!.mark!;
    putridBurst(unit, ctx, Math.round(unit.damage * BURST_DAMAGE), 4, 4, (e) => !isAirborne(e) && inMark(mark, e.pos));
    ctx.spawnVfx({
      kind: "slam",
      look: "boss_burst",
      pos: { x: unit.pos.x, y: unit.pos.y },
      r: BURST_R,
      life: secToTicks(0.6),
      maxLife: secToTicks(0.6),
      color: getUnitDef(unit.defId).accent,
    });
  },
};

// Bloatling: terminal — never splits, but still ruptures (weaker) on death.
export const bloatlingKit: UnitKit = {
  roleClass: "melee",

  onDeath(unit, ctx) {
    putridBurst(unit, ctx, grownHit(unit, 15), 2, 3);
    ripple(unit, ctx);
  },
};
