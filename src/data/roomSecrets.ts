// ============================================================================
// Room secrets — what a treasure room is hiding (the user's picks, 2026-12-27).
//
//   • A MIMIC in one of its three chests. The odds grow with every treasure room of
//     the same run, and start over with the next: greed is what it feeds on. Nothing
//     gives it away.
//   • The TREASURE GOBLIN in the best chest: 1 room in 10, whatever number it is.
//     Never both.
//
// Rolled off the run's own seed and the floor (a meta stream, never the sim RNG), so
// the same room always hides the same thing.
// ============================================================================

import { TREASURE_ROOM_TIERS } from "@/data/encounters";
import type { ChestTier } from "@/meta/economy";
import type { Unit } from "@/types";
import { RNG } from "@/utils/rng";

/** A mimic in the first treasure room of a run, the second, the third, and from then on. */
export const MIMIC_CHANCE = [0.2, 0.4, 0.6, 0.8] as const;
/** The goblin, in any of them. */
export const GOBLIN_CHANCE = 0.1;
/** The best chest of the three: his. */
export const BEST_CHEST = TREASURE_ROOM_TIERS.indexOf("gold");

export interface RoomSecret {
  kind: "mimic" | "goblin";
  /** Which of the three chests. */
  chest: number;
  /** The goblin: which side way he makes for. */
  way?: "w" | "e";
}

/** What the mimic is made of, by the chest it is taken for. */
export const suitOf = (chest: ChestTier): NonNullable<NonNullable<Unit["rare"]>["suit"]> =>
  chest === "wooden" ? "silver" : chest === "legendary" ? "dragon" : chest;

export const mimicChance = (nth: number): number =>
  MIMIC_CHANCE[Math.min(MIMIC_CHANCE.length, Math.max(1, nth)) - 1];

const SECRET_SALT = 0x3a7e_5ec2;

/** What the `nth` treasure room of a run (1 = its first), on that floor, is hiding. */
export function roomSecret(runSeed: number, depth: number, nth: number): RoomSecret | null {
  const rng = new RNG((runSeed ^ SECRET_SALT ^ Math.imul(depth, 0x9e37_79b1)) >>> 0);
  const r = rng.next();
  if (r < GOBLIN_CHANCE) return { kind: "goblin", chest: BEST_CHEST, way: rng.next() < 0.5 ? "w" : "e" };
  if (r >= GOBLIN_CHANCE + mimicChance(nth)) return null;
  return { kind: "mimic", chest: Math.floor(rng.next() * TREASURE_ROOM_TIERS.length) };
}
