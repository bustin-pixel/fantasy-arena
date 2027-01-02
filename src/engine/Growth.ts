// ============================================================================
// Growth — amounts that keep up with the level.
//
// A unit's health and blows are raised when it is made (createUnit). Everything else an
// ability does with a number of its own (a heal of 32, a shield of 45, a poison of 3)
// goes through here, or it would be worth less with every level: at 99 a band's heals
// would be a tenth of what they are at 1 (measured, docs/level-99-plan.md). So: NO bare
// number in a dealDamage, heal, shield, poison or burn. `unit.damage` and shares of
// `maxHp` have grown already.
//
// A warband unit's ability also has a RANK (meta/leveling, RANK_LEVELS): stronger and
// ready sooner. Monsters have none. Level 1 and rank 0 are the exact identity.
// ============================================================================

import { DECKABLE_UNIT_IDS } from "@/data/units";
import { grown, RANK_POWER, RANK_SOONER, rankAt } from "@/meta/leveling";
import type { ShotRider, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";

const PLAYABLE: ReadonlySet<string> = new Set(DECKABLE_UNIT_IDS);

/** 0 to 5. A rare may be a playable unit's double (the Archmage): it is a monster. */
export const rankOf = (unit: Unit): number => (!unit.rare && PLAYABLE.has(unit.defId) ? rankAt(unit.level) : 0);

/** What a rank makes of an effect that has grown already (a share of `unit.damage`), or that
 *  is a time or a way. */
export const rankPower = (unit: Unit): number => 1 + RANK_POWER * rankOf(unit);

/** What it makes of a wait. */
export const rankWait = (unit: Unit): number => 1 - RANK_SOONER * rankOf(unit);
export const rankedTicks = (unit: Unit, sec: number): number => Math.round(secToTicks(sec) * rankWait(unit));

/** Damage an ability does at level 1, as this unit does it. (A dungeon's boss and rare do
 *  more or less of it: engine/BossStrength.) */
export function grownHit(unit: Unit, amount: number): number {
  const n = grown("dmg", amount, unit.level, rankOf(unit));
  return unit.fierce === undefined && !unit.horde ? n : Math.max(1, Math.round(n * (unit.fierce ?? 1) * (unit.horde?.dmg ?? 1)));
}

/** Health an ability gives (heals, shields) at level 1, as this unit gives it. */
export const grownHeal = (unit: Unit, amount: number): number => {
  const n = grown("hp", amount, unit.level, rankOf(unit));
  return unit.horde ? Math.round(n * unit.horde.hp) : n;
};

/** The same for what is not its own ability (gear, the commander's spell): the level alone. */
export const levelHit = (level: number, amount: number): number => grown("dmg", amount, level);
export const levelHeal = (level: number, amount: number): number => grown("hp", amount, level);

/** A blow's burn or poison, as this unit lays it: its own (`own`), or its gear's. */
export function grownRider(unit: Unit, rider: ShotRider, own = false): ShotRider {
  const n = rider.damagePerTick;
  return n == null ? rider : { ...rider, damagePerTick: own ? grownHit(unit, n) : levelHit(unit.level, n) };
}

/** What a unit's rank adds to those it calls (its own body coming back is not one). */
export const calledPct = (caller: Unit, defId: string): number => (defId === caller.defId ? 0 : rankPower(caller) - 1);
