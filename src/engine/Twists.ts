// ============================================================================
// Twists - what a key (data/keys) puts into a fight, on top of Elite. Which ones is
// decided outside (twistsOf) and lies in `SimState.twists`; without a key it is empty and
// nothing here does anything.
//
//   Raging          a dungeon's boss and its rare: once under a third of their life they
//                   walk, strike and come round to the next big move half again as fast. The
//                   big moves themselves keep their time: a tap has as long as ever.
//   Bodyguards      two big ones of the dungeon's own come in with the boss, by the side
//                   ways. While one of them stands nothing gets through to him and nobody
//                   goes for him (TargetingSystem).
//   Iron Grip       twelve taps to break free, not eight, and whoever is held is hurt more.
//   Burning Ground  whoever dies on their side leaves fire where he fell, for a few
//                   seconds. The band walks out of it and round it, as it does with lava
//                   (it is a mark that `stays`). No taps: it is not aimed at anybody.
//
// Deterministic like the rest: no dice, ties by order.
// ============================================================================
import type { FloorMark, Team, Unit, Vec2 } from "@/types";
import { bodyguardOf, floorStatMultipliersIn, monsterLevelFor, type Dungeon } from "@/data/dungeons";
import { createUnit } from "@/entities/createUnit";
import { secToTicks } from "@/utils/constants";
import { callIn } from "./Arrivals";
import { joins } from "./Horde";
import { AT_ONCE, inMark, isAirborne } from "./BossMoves";
import type { SimState } from "./CombatSystem";
import type { KitCtx } from "./kits/UnitKit";
import { TAPS_TO_FREE } from "./Taps";

// --- raging -----------------------------------------------------------------------

const RAGES_BELOW = 1 / 3;

/** The waits between his big moves, wherever his kit keeps them, one tick shorter. */
function hurry(unit: Unit): void {
  const less = (n: number): number => (n > 1 ? n - 1 : n);
  unit.abilityCooldown = less(unit.abilityCooldown);
  const { rare, warden, forge, seraph, king } = unit;
  if (rare) {
    rare.rest = less(rare.rest);
    for (const id of Object.keys(rare.waits) as (keyof typeof rare.waits)[]) rare.waits[id] = less(rare.waits[id]!);
  }
  if (warden && !warden.sky) warden.next = less(warden.next);
  if (forge) forge.next = less(forge.next);
  if (seraph) [seraph.pray, seraph.rest] = [less(seraph.pray), less(seraph.rest)];
  if (king) [king.price, king.rest] = [less(king.price), less(king.rest)];
}

// --- bodyguards -------------------------------------------------------------------

/** Each has this part of his master's life, and strikes so many times as hard as one of
 *  its kind does. */
const GUARD = { life: 0.08, blow: 1.4, size: 1.5 } as const;

/** The two of them, on their way in; they arrive when he does. */
export function sendGuards(state: SimState, boss: Unit, dungeon: Dungeon, floor: number, key: number): void {
  const { dmg } = floorStatMultipliersIn(dungeon, floor);
  guard(state, boss, () => {
    const u = createUnit(bodyguardOf(dungeon), boss.team, { x: 0, y: 0 }, monsterLevelFor(dungeon, "fodder", "elite", key));
    u.damage = Math.round(u.damage * dmg * dungeon.might.elite * GUARD.blow);
    return u;
  });
}
/** …in Endless: as strong as the wave. */
export function sendEndlessGuards(state: SimState, boss: Unit, dungeon: Dungeon): void {
  guard(state, boss, () => {
    const u = createUnit(bodyguardOf(dungeon), boss.team, { x: 0, y: 0 });
    joins(u, boss);
    u.damage = Math.round(u.damage * GUARD.blow);
    return u;
  });
}
function guard(state: SimState, boss: Unit, make: () => Unit): void {
  const ticks = state.arrivals.find((a) => a.unit === boss)?.ticks ?? secToTicks(1.2);
  const by = (["guard_west", "guard_east"] as const).map((who) => {
    const u = make();
    u.maxHp = u.hp = Math.round(boss.maxHp * GUARD.life);
    u.shields = boss.uid;
    u.bulk = GUARD.size;
    callIn(state, u, who, ticks);
    return u.uid;
  });
  boss.guarded = { by, told: -Infinity };
}

/** Nothing gets through to him; he says so now and then. */
const TELLS_EVERY = secToTicks(1.5);
export function turnsAside(state: SimState, unit: Unit, say: () => void): boolean {
  const { guarded } = unit;
  if (!guarded) return false;
  if (state.tick - guarded.told >= TELLS_EVERY) {
    guarded.told = state.tick;
    say();
  }
  return true;
}

// --- burning ground ---------------------------------------------------------------

export interface Fire {
  x: number;
  y: number;
  /** Ticks since it was lit. */
  t: number;
  /** Who fell here, or lit it; for whom it burns; and what it does to them each time, if not a part of their life. */
  by: string;
  team: Team;
  hurts?: number;
}
export const FIRE_R = 25;
export const FIRE_TICKS = secToTicks(4);
/** It takes hold first: whoever stood over him has that long to step out. */
export const FIRE_CATCHES = secToTicks(0.6);
const FIRE_BURNS = secToTicks(0.5);
/** Of whoever stands in it, each time. */
const FIRE_HURTS = 0.035;
const FIRES_AT_MOST = 9;

export function leaveFire(state: SimState, dead: Unit): void {
  if (dead.team !== "enemy" || dead.growth || dead.limb || dead.eaten || !state.twists.includes("burning_ground")) return;
  lightFire(state, dead.pos, dead.uid);
}
export function lightFire(state: SimState, at: Vec2, by: string, team: Team = "enemy", hurts?: number): void {
  state.fires.push({ x: at.x, y: at.y, t: 0, by, team, ...(hurts !== undefined && { hurts }) });
  if (state.fires.length > FIRES_AT_MOST) state.fires.shift();
}

export const fireMarks = (state: SimState): FloorMark[] =>
  state.fires.map((f) => ({ kind: "lava", pos: { x: f.x, y: f.y }, r: FIRE_R, stays: true, at: 0, key: `fire:${f.by}:${Math.round(f.x)}:${Math.round(f.y)}`, ownerUid: f.by, team: f.team, t: 0, notice: AT_ONCE }));

export function stepFires(state: SimState, byUid: Map<string, Unit>, dealDamage: KitCtx["dealDamage"]): void {
  if (state.fires.length === 0) return;
  for (const f of state.fires) f.t++;
  state.fires = state.fires.filter((f) => f.t < FIRE_TICKS);
  if (state.tick % FIRE_BURNS !== 0) return;
  for (const u of state.units) {
    if (u.state === "dead" || isAirborne(u)) continue;
    const f = state.fires.find((o) => o.team !== u.team && o.t >= FIRE_CATCHES && inMark({ pos: o, r: FIRE_R }, u.pos));
    const by = f && byUid.get(f.by);
    if (by) dealDamage(u, f.hurts ?? Math.max(1, Math.round(u.maxHp * FIRE_HURTS)), by);
  }
}

// --- iron grip --------------------------------------------------------------------

const GRIP_TAPS = 12;
const GRIP_HURTS = 1.5;
export const tapsToFree = (state: Pick<SimState, "twists">): number => (state.twists.includes("iron_grip") ? GRIP_TAPS : TAPS_TO_FREE);
const isHeld = (unit: Unit): boolean => !!unit.heldBy || !!unit.tiedTo || unit.effects.some((e) => e.taps);
/** How much more a blow does to somebody who is held. */
export const gripHurts = (state: SimState, target: Unit, source: Unit): number =>
  state.twists.includes("iron_grip") && source.team === "enemy" && target.team === "player" && isHeld(target) ? GRIP_HURTS : 1;

// --- every tick -------------------------------------------------------------------

/** What the twists do to this one, once a tick. */
export function stepTwists(state: SimState, unit: Unit, byUid: Map<string, Unit>, ctx: () => KitCtx): void {
  if (unit.guarded && !unit.guarded.by.some((uid) => (byUid.has(uid) ? byUid.get(uid)!.state !== "dead" : state.arrivals.some((a) => a.unit.uid === uid)))) {
    unit.guarded = undefined;
    ctx().spawnFloatingText(unit, "Unguarded!", "crit");
  }
  // (Only a dungeon's boss and its rare have a `fierce`.)
  if (unit.fierce !== undefined && state.twists.includes("raging")) {
    if (!unit.raging && unit.hp <= unit.maxHp * RAGES_BELOW) {
      unit.raging = true;
      ctx().spawnFloatingText(unit, "Raging!", "crit");
    }
    if (unit.raging && state.tick % 2 === 0) hurry(unit);
  }
  if (unit.team === "player" && isHeld(unit) && state.twists.includes("iron_grip")) unit.struggle ??= { taps: 0, need: GRIP_TAPS };
}
