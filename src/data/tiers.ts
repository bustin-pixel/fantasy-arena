// ============================================================================
// Difficulty tiers — Normal / Hard / Elite, picked per dungeon RUN on the
// atlas and frozen for the whole descent, exactly like
// unitLevels: a deterministic match input that never draws RNG.
//
// A tier changes how high the monsters' levels are, and what a boss can do: on Hard he
// has a second big move, on Elite a third (engine/BossMoves). The levels are written on
// the dungeon itself (Dungeon.levels), three numbers a dungeon, so that a new dungeon can
// be put in anywhere without moving another. Wave composition, budgets, and floor scaling
// are untouched, so the same seed at a different tier is the same battle with different
// stats, up to the boss. Normal is 1-35 across the chain, Hard 35-60, Elite 60-85.
//
// The unlock ladder is per dungeon: clear its Normal → Hard opens; clear its
// Hard → Elite opens (isTierUnlocked; the cleared flags live in the save as
// DungeonProgress.clearedTiers). Reward numbers live in meta/economy.ts
// (TIER_REWARDS) — this module is the ladder only.
// ============================================================================

export type TierId = "normal" | "hard" | "elite";

/** Ladder order (unlock + UI pill order). */
export const TIER_IDS: readonly TierId[] = ["normal", "hard", "elite"];

export const TIER_LABEL: Record<TierId, string> = {
  normal: "Normal",
  hard: "Hard",
  elite: "Elite",
};

/** The tier below on the ladder (null for Normal). */
export function prevTier(tier: TierId): TierId | null {
  const i = TIER_IDS.indexOf(tier);
  return i > 0 ? TIER_IDS[i - 1] : null;
}

/** The tier above on the ladder (null for Elite). */
export function nextTier(tier: TierId): TierId | null {
  const i = TIER_IDS.indexOf(tier);
  return i >= 0 && i < TIER_IDS.length - 1 ? TIER_IDS[i + 1] : null;
}

/** Per-dungeon ladder gate: Normal is always open; Hard/Elite need the tier
 *  below cleared IN THIS DUNGEON. `isCleared` abstracts the save (this module
 *  stays persistence-free, like isDungeonUnlocked). */
export function isTierUnlocked(
  tier: TierId,
  isCleared: (tier: TierId) => boolean
): boolean {
  const prev = prevTier(tier);
  return prev == null || isCleared(prev);
}
