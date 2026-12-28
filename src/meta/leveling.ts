// ============================================================================
// Leveling data — every tunable number for unit XP/levels lives here.
// Pure data + pure math: imports nothing (like economy.ts), so persistence,
// rewards, the engine, and the UI can all read it without cycles.
//
// The road is 99 levels long (the user, 2026-12-27; docs/level-99-plan.md): about
// 60 hours for one warband. Monsters stand on the same ladder (Dungeon.levels), so a
// level is worth the same to both sides.
// ============================================================================

export const LEVEL_CAP = 99;

/** Growth goes two ways: up to here in even steps, from here on by a share of what
 *  there is, so that five levels ahead means the same at 40 and at 90 and a fight
 *  between equals does not get longer on the way. */
export const STEADY_FROM = 30;
export const LEVEL_HP_PER_LEVEL = 0.05;
export const LEVEL_DMG_PER_LEVEL = 0.03;
export const LEVEL_GROWTH = 0.02;

/** XP to go from level L to L+1: 50×L up to STEADY_FROM, then dearer by 3 % of that a
 *  level. Waypoints: Lv 10 = 2,250, Lv 20 = 9,500, Lv 30 = 21,750, Lv 50 = 73,500,
 *  Lv 75 = 227,350, Lv 99 = 508,800. */
const step = (level: number): number => 50 * Math.round(level * (1 + 0.03 * Math.max(0, level - STEADY_FROM)));
const TOTALS = [0, 0];
for (let l = 1; l < LEVEL_CAP; l++) TOTALS.push(TOTALS[l] + step(l));

/** Everything it takes to REACH a level. */
export function totalXpForLevel(level: number): number {
  return TOTALS[Math.min(LEVEL_CAP, Math.max(1, level))];
}

/** Total XP at which a unit is maxed; stored XP is clamped here. */
export const TOTAL_XP_CAP = totalXpForLevel(LEVEL_CAP);

/** Level for a total-XP amount, clamped to [1, LEVEL_CAP]. */
export function levelFromXp(totalXp: number): number {
  let level = 1;
  while (level < LEVEL_CAP && totalXp >= totalXpForLevel(level + 1)) level++;
  return level;
}

/** XP progress within the current level (0 at a fresh level-up). */
export function xpIntoLevel(totalXp: number): number {
  return Math.max(0, totalXp - totalXpForLevel(levelFromXp(totalXp)));
}

/** XP needed to fill the current level's bar, or null at the cap. */
export function xpForNext(totalXp: number): number | null {
  const level = levelFromXp(totalXp);
  if (level >= LEVEL_CAP) return null;
  return totalXpForLevel(level + 1) - totalXpForLevel(level);
}

/** The single clamp shared by the save-side grant fold and the results
 *  screen's preview, so the animated "after" always equals the persisted value. */
export function addXp(total: number, gained: number): number {
  return Math.min(TOTAL_XP_CAP, Math.max(0, total) + Math.max(0, gained));
}

/** Stat multipliers baked into a unit at spawn (createUnit). Level 1 is the
 *  exact identity, so unleveled play is byte-identical to pre-leveling. */
export function levelStatMultipliers(level: number): { hp: number; dmg: number } {
  const even = Math.min(level, STEADY_FROM) - 1;
  const more = steadyGrowth(level);
  return { hp: (1 + LEVEL_HP_PER_LEVEL * even) * more, dmg: (1 + LEVEL_DMG_PER_LEVEL * even) * more };
}

/** How much of that is growth past STEADY_FROM. */
export const steadyGrowth = (level: number): number => (1 + LEVEL_GROWTH) ** Math.max(0, level - STEADY_FROM);

/** At these levels a warband unit's ability gets a rank: what it does is stronger by
 *  RANK_POWER and ready sooner by RANK_SOONER, each (engine/Growth). */
export const RANK_LEVELS = [20, 40, 60, 80, 99] as const;
export const RANK_POWER = 0.08;
export const RANK_SOONER = 0.03;
export const rankAt = (level: number): number => RANK_LEVELS.filter((l) => level >= l).length;
/** The level of the next rank, or null with all of them. */
export const nextRankAt = (level: number): number | null => RANK_LEVELS.find((l) => l > level) ?? null;

/** An amount given at level 1, as it is at a level and a rank: damage goes with a unit's
 *  blows, healing and shields with its health. The fights (engine/Growth) and the words on
 *  a unit's page both ask here. */
export const grown = (kind: "dmg" | "hp", amount: number, level: number, rank = 0): number =>
  Math.round(amount * levelStatMultipliers(level)[kind] * (1 + RANK_POWER * rank));

/** What a fight against monsters of this level pays, times XP_REWARDS. */
export const xpPay = (level: number): number => 1 + (level - 1) / 20;

/** Battle XP, granted to EVERY unit in the deck at match end (full amount, no
 *  participation tracking), at level 1: xpPay raises all of it. Dungeon wins scale by
 *  floor — fighting at your edge is always the best XP; replays pay full (XP is the grind currency,
 *  unlike first-clear gold). Losses/draws pay lossFrac so a failed attempt
 *  still inches the deck toward the level that beats it. */
export const XP_REWARDS = {
  dungeonWinBase: 20,
  dungeonWinPerFloor: 10,
  lossFrac: 0.4, // dungeon loss/draw = round(lossFrac × the floor's win XP)
  arenaWin: 25,
  arenaLoss: 10,
  endlessBase: 10,
  endlessPerWave: 8, // granted at the (always-eventual) wipe, like ENDLESS_GOLD
} as const;

/** Arena AI mirror: the enemy deck fights at the player's average deck level
 *  (rounded), so arena stays a fair fight at any progression point. Takes a
 *  per-defId LEVEL map (missing ids count as level 1), not raw XP. */
export function averageDeckLevel(
  deck: readonly string[],
  unitLevels: Record<string, number>
): number {
  if (deck.length === 0) return 1;
  const sum = deck.reduce((acc, id) => acc + (unitLevels[id] ?? 1), 0);
  return Math.round(sum / deck.length);
}
