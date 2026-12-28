// The Bandit King — the Rogue's Den boss. A crowned cutthroat who fights dirty:
//   Smoke Bomb — at 60% and 30% of his life he throws down smoke: cloaks for 1.2s
//     (breaking the players' target lock) and buries a parting knife in the nearest foe.
// His big moves (engine/BossMoves; the user picked them, 2026-12-27):
//   Fan of Knives — every mode. Five lines light up, fanned out from his hand; then the
//     knives fly along them, poisoned, and stick in the wall.
//   Call the Guards — every mode, in turn with the knives. He whistles, two Den Bruisers
//     kick the door in, run to him, shove everybody back and stand before him
//     (`Unit.post`). Behind them he drinks and mends, until both are down or he is
//     hurt enough.
//   Price on a Head — Hard and Elite, on Normal below half his life. A bag of gold, and a poster over whoever has hurt
//     him the most (`Unit.hunts`). Two Cutpurses jump off the roof (`Unit.hunter`), and
//     everybody goes for that one until the two are dead.
//   Hostage — Elite, once, badly hurt (`unit.bossStacks`). He grabs whoever is closest;
//     half of what hits him hurts that one instead, until he is hurt enough.
import type { BossMove, MarkShape, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { along, inMark, isAirborne, leapFree, MARK_DEPTH, onAir, throwClear } from "../BossMoves";
import { hardMove, owes, whole } from "../BossStrength";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { catchable } from "./direAlpha";
import {
  BAG_THROWN, DRINK_TICKS, DROPS_TICKS, FIRST_GULP, GRABS, GUARD_IN, GULP_EVERY, GULPS, HOLDS, HUNTER_IN, KNIFE_APART, KNIFE_FLIGHT, KNIFE_R, KNIVES, KNIVES_FLY,
  KNIVES_TICKS, LETS_GO_TICKS, LINES_LIT, PRICE_HOLDS, PRICE_TICKS, SHOVES, STAGGERS, WHISTLE_TICKS, WHISTLES,
} from "./banditKingBeats";
import { grownHit } from "../Growth";

const SMOKE_STEALTH_SEC = 1.2;
const SMOKE_BURST = 40;

/** What each knife does, in times his own blow. */
const KNIFE = { normal: 2, hard: 1.8, elite: 1.8 };

/** His guards: the life of each (part of his) and how hard they hit (of his blow). What a
 *  gulp gives him, and what he has to lose for the bottle to go: both parts of his life. */
const GUARD = { life: 0.12, hits: 1, runs: 150, gulp: 0.04, spills: 0.08, below: 0.9 };
/** Where they stand: so far before him, and to either side. */
const POST = { out: 46, side: 36 };
const SHOVE = { near: 124, far: 165 };

/** The two who want the gold, and when he first puts a price on somebody. */
const HUNTER = { life: 0.06, hits: 0.7, first: secToTicks(14), again: secToTicks(18) };

/** The hostage: at which part of his life, how much of a blow it takes for him, the part
 *  of his life he has to lose to let go, and the cut it gets if nobody makes him. */
const HOSTAGE = { below: 0.45, takes: 0.5, drop: 0.04, cut: 1.5, flung: 130, freed: 84, high: 37 };
const ARM = 40;
const RUSH_PER_TICK = 30;

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit): boolean => e.state !== "dead";
const inReach = (e: Unit): boolean => up(e) && !isAirborne(e) && e.spreeTicks <= 0;
const hidden = (e: Unit): boolean => e.effects.some((f) => f.type === "stealth");
const guardsOf = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.guards === unit.uid);
const huntersOf = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.hunter === unit.uid);

function closest(unit: Unit, foes: readonly Unit[]): Unit | undefined {
  return [...foes].sort((a, b) => dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || (a.uid < b.uid ? -1 : 1))[0];
}

function smokeBomb(unit: Unit, ctx: KitCtx): void {
  applyEffect(unit, makeEffect("stealth", { source: unit.uid, durationSec: SMOKE_STEALTH_SEC }));
  const foe = closest(unit, ctx.enemies.filter(up));
  if (foe) ctx.dealDamage(foe, grownHit(unit, SMOKE_BURST), unit);
  ctx.spawnFloatingText(unit, "Smoke Bomb!", "heal");
  ctx.spawnVfx({
    kind: "frost",
    pos: { x: unit.pos.x, y: unit.pos.y },
    life: secToTicks(0.5),
    maxLife: secToTicks(0.5),
    color: getUnitDef(unit.defId).accent,
  });
}
/** At 60% and 30%, but not with a hand full: then as soon as it is free. */
function smokes(unit: Unit, ctx: KitCtx): void {
  const missing = 1 - unit.hp / unit.maxHp;
  const want = (missing >= 0.4 ? 1 : 0) + (missing >= 0.7 ? 1 : 0);
  while (unit.bossPhase < want && !unit.bossMove) {
    unit.bossPhase++;
    smokeBomb(unit, ctx);
  }
}

// --- Fan of Knives ---------------------------------------------------------

/** The five lines from `from`, the middle one this way round (on the floor), each as
 *  far as the wall. */
export function fanLines(from: Vec2, way: number): MarkShape[] {
  return Array.from({ length: KNIVES }, (_, i) => {
    const a = way + (i - (KNIVES - 1) / 2) * KNIFE_APART;
    const v = { x: Math.cos(a), y: Math.sin(a) * MARK_DEPTH };
    const tx = v.x > 0 ? (FIELD_WIDTH - 12 - from.x) / v.x : v.x < 0 ? (12 - from.x) / v.x : Infinity;
    const ty = v.y > 0 ? (FIELD_HEIGHT - 28 - from.y) / v.y : v.y < 0 ? (72 - from.y) / v.y : Infinity;
    const far = Math.max(40, Math.min(tx, ty));
    return { kind: "knife", pos: at(from), to: { x: from.x + v.x * far, y: from.y + v.y * far }, r: KNIFE_R, since: LINES_LIT, at: KNIVES_FLY };
  });
}

function throwKnives(ctx: KitCtx): boolean {
  const { unit } = ctx;
  const foes = ctx.enemies.filter((e) => up(e) && !hidden(e));
  let best: { way: number; n: number; far: number; to: Vec2 } | null = null;
  for (const e of foes) {
    const way = Math.atan2((e.pos.y - unit.pos.y) / MARK_DEPTH, e.pos.x - unit.pos.x);
    const lines = fanLines(unit.pos, way);
    const n = foes.filter((o) => lines.some((m) => inMark(m, o.pos))).length;
    const far = dist(unit.pos, e.pos);
    if (!best || n > best.n || (n === best.n && far < best.far)) best = { way, n, far, to: at(e.pos) };
  }
  if (!best) return false;
  unit.bossMove = { id: "fan_of_knives", t: 0, ticks: KNIVES_TICKS, stopBefore: KNIVES_FLY, from: at(unit.pos), aim: best.to, marks: fanLines(unit.pos, best.way) };
  return true;
}

function stepKnives(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const k = mv.t - KNIVES_FLY;
  if (k < 0 || k >= KNIFE_FLIGHT) return;
  for (const m of mv.marks!) {
    for (const e of ctx.enemies) {
      if (!inReach(e) || !inMark(m, e.pos) || Math.min(KNIFE_FLIGHT - 1, Math.floor(along(m, e.pos) * KNIFE_FLIGHT)) !== k) continue;
      ctx.dealDamage(e, Math.max(1, Math.round(unit.damage * KNIFE[unit.bossTier ?? "normal"])), unit);
      if (up(e)) applyEffect(e, makeEffect("poison", { source: unit.uid, durationSec: 3, damagePerTick: grownHit(unit, 3), tickIntervalSec: 0.5 }));
    }
  }
}

// --- Call the Guards -------------------------------------------------------

/** Between him and them, side by side. */
export function posts(unit: Unit, foes: readonly Unit[]): [Vec2, Vec2] {
  const all = foes.filter(up);
  const mid = all.length > 0 ? { x: all.reduce((n, e) => n + e.pos.x, 0) / all.length, y: all.reduce((n, e) => n + e.pos.y, 0) / all.length } : { x: unit.pos.x, y: unit.pos.y + 60 };
  const [dx, dy] = [mid.x - unit.pos.x, (mid.y - unit.pos.y) / MARK_DEPTH];
  const l = Math.hypot(dx, dy);
  const f = l > 1 ? { x: dx / l, y: dy / l } : { x: 0, y: 1 };
  const spot = (s: -1 | 1): Vec2 => ({
    x: clamp(unit.pos.x + f.x * POST.out - f.y * POST.side * s, 24, FIELD_WIDTH - 24),
    y: clamp(unit.pos.y + (f.y * POST.out + f.x * POST.side * s) * MARK_DEPTH, 96, FIELD_HEIGHT - 40),
  });
  return [spot(-1), spot(1)];
}

function whistle(ctx: KitCtx): boolean {
  const { unit } = ctx;
  unit.bossMove = { id: "call_guards", t: 0, ticks: WHISTLE_TICKS, stopBefore: WHISTLES, from: at(unit.pos), aim: { x: unit.pos.x, y: unit.pos.y + 1 } };
  return true;
}

/** Somebody of his, on the way in: as strong as he makes him. */
function called(unit: Unit, u: Unit, life: number, hits: number): void {
  u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * life));
  u.damage = Math.max(1, Math.round(unit.damage * hits));
  u.damageTakenMult = unit.damageTakenMult;
  u.carryDamage = unit.carryDamage;
}

function stepWhistle(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== WHISTLES) return;
  unit.king!.turns++;
  unit.king!.watch = 0;
  GUARD_IN.forEach((ticks, i) =>
    ctx.callIn("den_bruiser", i === 0 ? "guard" : "second_guard", ticks, (u) => {
      called(unit, u, GUARD.life, GUARD.hits);
      u.guards = unit.uid;
    })
  );
}

/** They run to him, and once they stand he gets out the bottle. */
function keepWatch(unit: Unit, ctx: KitCtx, free: boolean): void {
  const k = unit.king!;
  if (k.watch === undefined || unit.bossMove?.id === "drinks") return;
  const guards = guardsOf(unit, ctx);
  k.watch++;
  const allIn = k.watch > GUARD_IN[1] + 1;
  if (allIn && guards.length === 0) {
    k.watch = undefined;
    return;
  }
  const [a, b] = posts(unit, ctx.enemies);
  const [g, h] = guards;
  const crossed = g && dist(g.pos, a) + (h ? dist(h.pos, b) : 0) > dist(g.pos, b) + (h ? dist(h.pos, a) : 0);
  guards.forEach((u, i) => {
    u.post = (i === 0) !== !!crossed ? a : b;
    u.moveSpeed = GUARD.runs;
  });
  const there = guards.every((u) => dist(u.pos, u.post!) < 26);
  if (!allIn || !free || !(there || k.watch > GUARD_IN[1] + secToTicks(7))) return;
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  unit.bossMove = { id: "drinks", t: 0, ticks: DRINK_TICKS, stopBefore: 0, from: at(unit.pos), aim: mid, cracks: 0, gain: 0, life: unit.hp + unit.shieldHp };
}

/** Nobody has to stand anywhere any more. */
function dismiss(unit: Unit, ctx: KitCtx): void {
  if (unit.king) unit.king.watch = undefined;
  for (const g of guardsOf(unit, ctx)) {
    g.post = undefined;
    g.moveSpeed = getUnitDef(g.defId).moveSpeed;
  }
}

function stepDrink(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  const left = unit.hp + unit.shieldHp;
  if (left < mv.life!) mv.cracks! += (mv.life! - left) / (whole(unit) * GUARD.spills);
  if (mv.cracks! >= 1) {
    ctx.spawnFloatingText(unit, "Spilled!", "crit");
    unit.bossMove = { id: "bottle_drops", t: 0, ticks: DROPS_TICKS, stopBefore: 0, from: mv.from, aim: mv.aim };
    dismiss(unit, ctx);
    return;
  }
  const guards = guardsOf(unit, ctx);
  if (guards.length === 0) {
    ctx.spawnFloatingText(unit, "Broken through!", "crit");
    mv.over = { t: mv.t, how: "missed" };
    mv.ticks = mv.t + 10;
    return;
  }
  if (mv.t === SHOVES) {
    for (const e of ctx.enemies) {
      if (inReach(e) && !e.heldBy && !getUnitDef(e.defId).immovable && dist(e.pos, unit.pos) <= SHOVE.near) throwClear(e, unit.pos, SHOVE.far);
    }
    // (That was their blow: it is seen, and the next one waits.)
    for (const g of guards) g.attackCooldown = g.swingEvery = Math.max(g.attackCooldown, secToTicks(0.8));
  }
  const n = mv.t - FIRST_GULP;
  if (n >= 0 && n % GULP_EVERY === 0 && n / GULP_EVERY < GULPS) {
    ctx.heal(unit, Math.round(whole(unit) * GUARD.gulp));
    mv.gain! += GUARD.gulp;
  }
  mv.life = unit.hp + unit.shieldHp;
}

// --- Price on a Head -------------------------------------------------------

/** Whoever has hurt him the most, but not the same twice running. */
function wanted(unit: Unit, ctx: KitCtx): Unit | null {
  const band = ctx.enemies.filter((e) => up(e) && !hidden(e) && !SUMMONED_UNIT_IDS.has(e.defId) && !e.growth);
  if (band.length < 2) return null;
  const hurt = (e: Unit): number => unit.king!.hurt[e.uid] ?? 0;
  return band.filter((e) => e.uid !== unit.lastPrey).sort((a, b) => hurt(b) - hurt(a) || (a.uid < b.uid ? -1 : 1))[0];
}

function stepPrice(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const k = unit.king!;
  if (mv.t < BAG_THROWN) {
    const e = ctx.unitsByUid.get(mv.wants!);
    if (e && up(e)) mv.aim = at(e.pos);
    return;
  }
  if (mv.t !== BAG_THROWN) return;
  const e = ctx.unitsByUid.get(mv.wants!);
  if (!e || !up(e)) return;
  unit.lastPrey = e.uid;
  k.bounty = { uid: e.uid, t: 0 };
  k.hurt = {};
  HUNTER_IN.forEach((ticks, i) =>
    ctx.callIn("cutpurse", i === 0 ? "hunter" : "second_hunter", ticks, (u) => {
      called(unit, u, HUNTER.life, HUNTER.hits);
      u.hunter = unit.uid;
      u.hunts = e.uid;
    })
  );
}

function keepPrice(unit: Unit, ctx: KitCtx): void {
  const k = unit.king!;
  const b = k.bounty;
  if (!b) return;
  b.t++;
  const e = ctx.unitsByUid.get(b.uid);
  const dead = !e || !up(e);
  const saved = b.t > HUNTER_IN[1] + 1 && huntersOf(unit, ctx).length === 0;
  const off = dead || saved || b.t >= PRICE_HOLDS;
  if (off) {
    if (!dead) ctx.spawnFloatingText(e, "The price is off!", "heal");
    k.bounty = undefined;
    k.price = HUNTER.again;
  }
  for (const a of [unit, ...ctx.allies]) if (!a.growth) a.hunts = off ? undefined : b.uid;
}

// --- Hostage ---------------------------------------------------------------

function letGo(unit: Unit, mv: BossMove, prey: Unit | undefined, how: NonNullable<BossMove["over"]>["how"]): void {
  if (prey) prey.heldBy = undefined;
  mv.preyUid = undefined;
  mv.over = { t: mv.t, how };
  mv.ticks = mv.t + (how === "hurt" ? STAGGERS : LETS_GO_TICKS);
  mv.from = at(unit.pos);
}

function stepHostage(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  if (mv.t <= GRABS) {
    const prey = closest(unit, ctx.enemies.filter(catchable));
    if (!prey) {
      letGo(unit, mv, undefined, "missed");
      return;
    }
    mv.wants = prey.uid;
    mv.aim = at(prey.pos);
    if (mv.t < GRABS) return;
    unit.bossStacks = 1;
    const v = dir(mv.from, mv.aim);
    const far = Math.max(1, dist(mv.from, mv.aim) - ARM);
    mv.aim = { x: mv.from.x + v.x * far, y: mv.from.y + v.y * far };
    mv.air = [mv.t, mv.t + clamp(Math.ceil(far / RUSH_PER_TICK), 3, 12)];
  }
  if (mv.t < mv.air![1]) {
    unit.pos = onAir(mv);
    if (mv.t < mv.air![1] - 1) return;
    const prey = closest(unit, ctx.enemies.filter(catchable));
    mv.wants = undefined;
    if (!prey || dist(unit.pos, prey.pos) > ARM + 50) {
      letGo(unit, mv, undefined, "missed");
      return;
    }
    mv.preyUid = prey.uid;
    mv.caught = at(prey.pos);
    mv.caughtAt = mv.t;
    mv.life = unit.hp;
    prey.heldBy = unit.uid;
    prey.chargeTicks = 0;
    prey.castTicks = prey.castTicksMax = 0;
    prey.castTargetUid = null;
    // From here on he looks at the rest of them.
    mv.aim = { x: unit.pos.x, y: unit.pos.y + 60 };
    ctx.spawnFloatingText(prey, "Hostage!", "crit");
    return;
  }
  const prey = ctx.unitsByUid.get(mv.preyUid!);
  if (!catchable(prey)) {
    letGo(unit, mv, prey, "fed");
    return;
  }
  // Close in front of him, the blade at its throat.
  prey.pos = { x: unit.pos.x, y: unit.pos.y + HELD_AT };
  if (mv.life! - unit.hp >= whole(unit) * HOSTAGE.drop) {
    ctx.spawnFloatingText(prey, "Let go!", "crit");
    throwClear(prey, { x: unit.pos.x, y: unit.pos.y - 10 }, HOSTAGE.freed, HOSTAGE.high);
    letGo(unit, mv, prey, "hurt");
  } else if (mv.t - mv.caughtAt! >= HOLDS) {
    ctx.dealDamage(prey, Math.round(unit.damage * HOSTAGE.cut), unit);
    if (up(prey)) throwClear(prey, { x: unit.pos.x, y: unit.pos.y - 10 }, HOSTAGE.flung, HOSTAGE.high);
    letGo(unit, mv, prey, "flung");
  }
}
export const HELD_AT = 9;

export const banditKingKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    const k = (unit.king ??= { turns: 0, price: HUNTER.first, rest: 0, hurt: {} });
    if (k.rest > 0) k.rest--;
    if (owes(unit, "price") && !k.bounty) k.price = 0;
    if (k.price > 0 && !k.bounty && (!unit.bossTier || hardMove(unit))) k.price--;
    const free = !unit.bossMove && ctx.enemies.some(up);
    keepPrice(unit, ctx);
    keepWatch(unit, ctx, free);
    if (!free || unit.bossMove) return;
    smokes(unit, ctx);
    if (!unit.bossTier || k.rest > 0 || k.watch !== undefined) return;
    const from = at(unit.pos);
    if (unit.bossTier === "elite" && unit.bossStacks === 0 && unit.hp <= unit.maxHp * HOSTAGE.below) {
      const prey = closest(unit, ctx.enemies.filter(catchable));
      if (!prey) return;
      k.rest = secToTicks(4);
      unit.bossMove = { id: "hostage", t: 0, ticks: GRABS + HOLDS + 40, stopBefore: GRABS, from, aim: at(prey.pos), wants: prey.uid };
    } else if (k.price === 0 && !k.bounty && hardMove(unit)) {
      const prey = wanted(unit, ctx);
      if (!prey) return;
      // Stopped, he tries again before long.
      k.price = secToTicks(8);
      unit.bossMove = { id: "price", t: 0, ticks: PRICE_TICKS, stopBefore: BAG_THROWN, from, aim: at(prey.pos), wants: prey.uid };
    }
  },

  // The knives, and his guards, in turn; the guards only if there are none, and he has
  // anything to drink for.
  fireAbility(ctx) {
    const { unit } = ctx;
    const k = unit.king;
    if (k && k.turns % 2 === 1 && k.watch === undefined && unit.hp < unit.maxHp * GUARD.below && guardsOf(unit, ctx).length === 0) return whistle(ctx);
    if (!throwKnives(ctx)) return false;
    if (k && k.turns % 2 === 0) k.turns++;
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "fan_of_knives") stepKnives(unit, mv, ctx);
    else if (mv.id === "call_guards") stepWhistle(unit, mv, ctx);
    else if (mv.id === "drinks") stepDrink(unit, mv, ctx);
    else if (mv.id === "price") stepPrice(unit, mv, ctx);
    else if (mv.id === "hostage") stepHostage(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t !== mv.ticks - 1 || unit.bossMove !== mv) return;
    if (mv.id === "drinks") dismiss(unit, ctx);
    unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(2.5));
    if (unit.king) unit.king.rest = secToTicks(2);
  },

  // Tapped loose, it is out from under his arm, and he staggers.
  tornFree(unit, prey) {
    const mv = unit.bossMove!;
    letGo(unit, mv, prey, "hurt");
    leapFree(prey, { x: unit.pos.x, y: unit.pos.y - 10 }, HOSTAGE.freed);
  },

  /** What hits him hurts the one he holds as well. */
  modifyIncomingDamage(unit, amount, _source, ctx) {
    const prey = unit.bossMove?.id === "hostage" && unit.bossMove.preyUid ? ctx.unitsByUid.get(unit.bossMove.preyUid) : undefined;
    if (!prey || !up(prey)) return amount;
    ctx.dealDamage(prey, amount * HOSTAGE.takes, unit);
    return amount * (1 - HOSTAGE.takes);
  },

  onDamaged(unit, amount, source, ctx) {
    if (unit.king && source.team !== unit.team) unit.king.hurt[source.uid] = (unit.king.hurt[source.uid] ?? 0) + amount;
    smokes(unit, ctx);
  },

  // His men are on their own.
  onDeath(unit, ctx) {
    dismiss(unit, ctx);
    for (const a of ctx.allies) a.hunts = undefined;
  },
};
