// Elder Treant — the Overgrowth boss. An ancient walking tree:
//   Regrowth — below 60% HP it knits itself back together, UNLESS it is burning:
//     flames sear the wound shut and stop the regrowth cold (onTick). Fire is the hard
//     counter — and by the Overgrowth the player has a Fire Mage.
// His big moves (engine/BossMoves; the user picked them, 2026-12-26):
//   Root Cage — every mode. A ring of cracks closes in round whoever is nearest, and
//     roots weave shut over them (`root_cage`). They can do nothing and are squeezed
//     until the others have hacked it apart.
//   Saplings — once, below 60% (on Normal at half). Three of them (`sapling`) come up round
//     the room and feed him through their roots until they are cut down. Fire bites
//     them twice as hard.
//   The Forest Closes In — Elite, once, at a third. Brambles creep in from the walls,
//     step by step (engine/Brambles), until only a small clearing round him is left.
// `bossStacks` counts the moves he does only once. What he grows are units of his
// that never act (`Unit.growth`): CombatSystem gives them their onTick and no more.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { brambleStep, clearing, clearingAt, inClearing } from "../Brambles";
import { leapFree } from "../BossMoves";
import { whole } from "../BossStrength";
import { applyEffect, hasEffect, makeEffect } from "../StatusEffectSystem";
import { BRAMBLES_TEAR, CAGE_SHUTS, CAGE_TICKS, CALL_ANSWERED, CALL_TICKS, FEEDS_EVERY, SAPLING_UP, SOW_BURSTS, SOW_TICKS, SQUEEZE_EVERY } from "./elderTreantBeats";

const REGROW_BELOW = 0.6; // only knits when hurt past this
// 1.5%/s (was 2.5%): high enough to demand focus/burst, low enough that a deck
// without the fire counter can still out-damage it. Burning stops it entirely.
const REGROW_PCT = 0.015; // of max HP, per second

/** A cage: its life (part of his, and he has far more of it on Hard and Elite), each squeeze (in times his own blow), and how long
 *  it holds at most. */
const CAGE = {
  normal: { life: 0.075, squeeze: 0.4, most: secToTicks(4) },
  hard: { life: 0.055, squeeze: 0.4, most: secToTicks(4) },
  elite: { life: 0.06, squeeze: 0.4, most: secToTicks(4) },
};
/** This many blows open any cage, however weak the arm: a band with one tank has only its
 *  shooters and its healer to cut him out. */
const BLOWS = 4;
/** The last one standing has nobody to cut it out: it is through by itself after this. */
const CAGE_ALONE = secToTicks(2.4);
/** Tapped loose, whoever was in it lands this far off. */
const CAGE_OUT = 46;
/** Whoever is this near the middle of the ring when it closes is caught. */
export const CAGE_R = 44;

/** A sapling: its life, and what it gives him a second (parts of his life). */
const SAPLING = { normal: { life: 0.045, feeds: 0.006 }, hard: { life: 0.05, feeds: 0.008 }, elite: { life: 0.055, feeds: 0.01 } };
/** Where they can come up, and how far from him and from each other. */
const BEDS: readonly Vec2[] = [62, 150, 240, 330, 418].flatMap((x) => [190, 290, 390, 490].map((y) => ({ x, y })));
const FROM_HIM = 135;
const FROM_EACH_OTHER = 170;

/** What the brambles do to whoever is in them, twice a second (times his blow). */
const TEAR = 0.6;

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit): boolean => e.state !== "dead";

/** Can it be shut in a cage? */
const cageable = (e: Unit | undefined): e is Unit =>
  !!e && up(e) && e.spreeTicks <= 0 && !e.thrown && !e.heldBy && e.moveSpeed > 0 && !getUnitDef(e.defId).immovable && !e.effects.some((f) => f.type === "stealth");

/** Whom he shuts in: whoever taunts him; else whoever is nearest, and a summoned one
 *  only for want of another. */
function nearest(unit: Unit, ctx: KitCtx): Unit | null {
  const by = unit.tauntedByUid ? ctx.unitsByUid.get(unit.tauntedByUid) : undefined;
  if (cageable(by)) return by;
  const all = ctx.enemies.filter(cageable);
  const band = all.filter((e) => !SUMMONED_UNIT_IDS.has(e.defId));
  let best: Unit | null = null;
  let near = Infinity;
  for (const e of band.length > 0 ? band : all) {
    const d = dist(unit.pos, e.pos);
    if (d < near || (d === near && best !== null && e.uid < best.uid)) {
      best = e;
      near = d;
    }
  }
  return best;
}

function reachDown(ctx: KitCtx): boolean {
  const { unit } = ctx;
  if (ctx.allies.some((a) => a.growth?.kind === "cage" && up(a))) return false;
  const prey = nearest(unit, ctx);
  if (!prey) return false;
  // The first roots have it by the ankles.
  applyEffect(prey, makeEffect("slow", { source: unit.uid, durationSec: CAGE_SHUTS / secToTicks(1), magnitude: 0.85 }));
  unit.bossMove = { id: "root_cage", t: 0, ticks: CAGE_TICKS, stopBefore: CAGE_SHUTS, from: at(unit.pos), aim: at(prey.pos), wants: prey.uid };
  return true;
}

function stepCage(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== CAGE_SHUTS) return;
  let prey = ctx.unitsByUid.get(mv.wants!);
  if (!cageable(prey) || dist(prey.pos, mv.aim) > CAGE_R) prey = ctx.enemies.filter(cageable).find((e) => dist(e.pos, mv.aim) <= CAGE_R);
  mv.wants = undefined;
  if (!prey) {
    mv.over = { t: mv.t, how: "missed" };
    return;
  }
  const caught = prey;
  mv.aim = at(caught.pos);
  const { life } = CAGE[unit.bossTier ?? "normal"];
  ctx.spawnUnit("root_cage", unit.team, at(caught.pos), (u) => {
    u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * life));
    u.growth = { kind: "cage", by: unit.uid, t: 0, holds: caught.uid };
    caught.heldBy = u.uid;
    caught.chargeTicks = 0;
    caught.runTo = undefined;
    caught.castTicks = caught.castTicksMax = 0;
    caught.castTargetUid = null;
  });
}

/** Three beds, none on top of him or of each other: the nearest that will do. */
export function beds(from: Vec2): Vec2[] {
  const out: Vec2[] = [];
  const free = BEDS.filter((p) => dist(p, from) >= FROM_HIM).sort((a, b) => dist(a, from) - dist(b, from) || a.y - b.y || a.x - b.x);
  for (const p of free) if (out.length < 3 && out.every((o) => dist(o, p) >= FROM_EACH_OTHER)) out.push(at(p));
  return out;
}

function stepSow(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== SOW_BURSTS) return;
  unit.bossStacks = 1;
  const { life } = SAPLING[unit.bossTier!];
  for (const p of mv.spots!) {
    ctx.spawnUnit("sapling", unit.team, p, (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * life));
      u.growth = { kind: "sapling", by: unit.uid, t: 0 };
    });
  }
}

/** The brambles creep on, whatever he does, and tear at whoever stands in them. */
function creep(unit: Unit, ctx: KitCtx): void {
  const b = unit.brambles!;
  b.t++;
  if (b.t % BRAMBLES_TEAR !== 0) return;
  const { step } = brambleStep(b);
  if (step === 0) return;
  const free = clearing(b, step);
  for (const e of ctx.enemies) {
    if (!up(e) || e.spreeTicks > 0 || e.thrown || e.heldBy || inClearing(free, e.pos)) continue;
    ctx.dealDamage(e, Math.max(1, Math.round(unit.damage * TEAR)), unit);
  }
}

export const elderTreantKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    if (unit.brambles) creep(unit, ctx);
    const left = unit.hp / unit.maxHp;
    // Regrowth: 1s-cadence self-heal while wounded — shut off entirely while burning.
    if (ctx.tick % secToTicks(1) === 0 && left < REGROW_BELOW && !hasEffect(unit, "burn")) ctx.heal(unit, Math.round(whole(unit) * REGROW_PCT));
    // What he does once: as soon as he is hurt enough and has his hands free. Stopped
    // while he winds up, he does it again.
    if (!unit.bossTier || unit.bossMove) return;
    if (!ctx.enemies.some(up)) return;
    const from = at(unit.pos);
    const aim = { x: from.x, y: from.y + 1 };
    if (unit.bossStacks === 0 && left <= (unit.bossTier === "normal" ? 0.5 : REGROW_BELOW)) {
      unit.bossMove = { id: "saplings", t: 0, ticks: SOW_TICKS, stopBefore: SOW_BURSTS, from, aim, spots: beds(from) };
    } else if (unit.bossStacks === 1 && unit.bossTier === "elite" && left <= 1 / 3) {
      unit.bossMove = { id: "forest", t: 0, ticks: CALL_TICKS, stopBefore: CALL_ANSWERED, from, aim };
    }
  },

  fireAbility: reachDown,

  stepMove(unit, mv, ctx) {
    if (mv.id === "root_cage") stepCage(unit, mv, ctx);
    else if (mv.id === "saplings") stepSow(unit, mv, ctx);
    else if (mv.t === CALL_ANSWERED) {
      unit.bossStacks = 2;
      unit.brambles = { t: 0, to: clearingAt(unit.pos) };
    }
    if (mv.t === mv.ticks - 1 && mv.id !== "root_cage") unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(3));
  },
};

/** Whoever was in it is free the moment it is gone. */
function open(cage: Unit, ctx: KitCtx): void {
  const prey = ctx.unitsByUid.get(cage.growth?.holds ?? "");
  if (prey?.heldBy !== cage.uid) return;
  prey.heldBy = undefined;
  // He turns back on the one that got away from him.
  const his = ctx.unitsByUid.get(cage.growth!.by);
  if (his && up(his) && up(prey) && !his.bossMove) his.targetUid = prey.uid;
}

/** Is there anybody to cut it open? */
const helped = (ctx: KitCtx, prey: Unit): boolean => ctx.enemies.some((e) => e !== prey && up(e) && !e.heldBy && e.damage > 0);

/** The cage: holds whoever is in it where they are, and tightens. */
export const rootCageKit: UnitKit = {
  onDeath: open,

  // Tapped loose, it bursts the thing from inside.
  tornFree(cage, prey, ctx) {
    const his = ctx.unitsByUid.get(cage.growth!.by);
    ctx.dealDamage(cage, cage.maxHp * 2, prey);
    leapFree(prey, his?.pos ?? cage.pos, dist(his?.pos ?? cage.pos, prey.pos) + CAGE_OUT);
  },

  // Every blow hacks through a root or two, however weak the arm.
  modifyIncomingDamage: (unit, amount) => Math.max(amount, unit.maxHp / BLOWS),


  onTick(unit, ctx) {
    const g = unit.growth;
    if (!g) return;
    g.t++;
    const his = ctx.unitsByUid.get(g.by);
    const prey = ctx.unitsByUid.get(g.holds!);
    const { squeeze, most } = CAGE[his?.bossTier ?? "normal"];
    if (!his || !up(his) || !prey || !up(prey) || g.t >= (helped(ctx, prey) ? most : CAGE_ALONE)) {
      open(unit, ctx);
      ctx.devour(unit);
      return;
    }
    prey.pos = at(unit.pos);
    if (g.t % SQUEEZE_EVERY === 0) ctx.dealDamage(prey, Math.max(1, Math.round(his.damage * squeeze)), his);
  },
};

/** The sapling: feeds him until it is cut down, or the brambles choke it. */
export const saplingKit: UnitKit = {
  onTick(unit, ctx) {
    const g = unit.growth;
    if (!g) return;
    g.t++;
    const his = ctx.unitsByUid.get(g.by);
    if (!his || !up(his) || (his.brambles && !inClearing(clearing(his.brambles, brambleStep(his.brambles).step), unit.pos))) {
      ctx.devour(unit);
      return;
    }
    if (g.t > SAPLING_UP && g.t % FEEDS_EVERY === 0) ctx.heal(his, Math.max(1, Math.round(whole(his) * SAPLING[his.bossTier ?? "hard"].feeds)));
  },
  // Green wood, but it burns: twice as fast while it is alight.
  modifyIncomingDamage(unit, amount) {
    return hasEffect(unit, "burn") ? amount * 2 : amount;
  },
};
