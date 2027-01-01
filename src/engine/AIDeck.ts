// ============================================================================
// AIDeck
// Generates a deck deterministically from a seed using rarity weights. Kept
// separate from MatchController so the future progression layer can swap in
// trophy-scaled generation without touching combat.
// ============================================================================

import { RNG } from "@/utils/rng";
import { UNITS, DECKABLE_UNIT_IDS } from "@/data/units";
import { RARITIES } from "@/data/rarities";
import { MAX_DECK } from "@/utils/constants";

/** Build a valid deck — rarity-weighted, no duplicate units. An `existing` partial
 *  deck is kept in order and topped up to `count`; pass nothing for a fresh
 *  deck. Deterministic in `seed`. */
export function generateRandomDeck(
  seed: number,
  count = MAX_DECK,
  existing: readonly string[] = [],
  /** Candidate ids to draw from (e.g. only a player's unlocked units). */
  pool: readonly string[] = DECKABLE_UNIT_IDS
): string[] {
  const rng = new RNG(seed ^ 0x9e3779b9);
  // Weighted pool of candidate ids.
  const weighted: string[] = [];
  for (const id of pool) {
    const w = RARITIES[UNITS[id].rarity].deckWeight;
    for (let i = 0; i < w; i++) weighted.push(id);
  }

  const deck = existing.slice(0, count);
  let guard = 0;
  while (deck.length < count && guard < 500) {
    guard++;
    const pick = rng.pick(weighted);
    if (deck.includes(pick)) continue; // no duplicates
    deck.push(pick);
  }
  return deck;
}

/** Per-unit cost overrides on top of the rarity cost. The Druid is priced out
 *  of standard AI budgets deliberately — it's the intentional balance outlier
 *  (~100% 1v1 win rate, see NOTES.md), so players shouldn't face it until a
 *  difficulty/progression layer can gate it. */
const UNIT_COST_OVERRIDES: Record<string, number> = { summoner: 5 };

/** A unit's power cost for deck budgeting. */
export function unitCost(id: string): number {
  return UNIT_COST_OVERRIDES[id] ?? RARITIES[UNITS[id].rarity].cost;
}

/** Can `slots` more distinct units sum to exactly `remaining`? Everybody costs 1, a legendary
 *  4, and the Druid, if he is not in it yet (`druid`), 5. */
function canFill(remaining: number, slots: number, druid: boolean): boolean {
  const over = remaining - slots;
  if (over < 0) return false;
  if (over % 3 === 0) return over / 3 <= slots;
  return druid && over % 3 === 1 && (over - 4) / 3 <= slots - 1 && over >= 4;
}

/** What a rival's deck may cost (undefined: as the seed has it). Against a band with several born
 *  Legendaries he brings them too, all but one as many: how far ahead of him one puts a
 *  band stays what it was while there could be only one. */
export function rivalBudget(deck: readonly string[]): number | undefined {
  const born = deck.filter((id) => UNITS[id]?.rarity === "legendary").length;
  return born > 1 ? MAX_DECK + 3 * (born - 1) : undefined;
}

/**
 * Build a deterministic enemy deck from the match seed, constrained to a power
 * budget so every opponent lands near the starter deck's level instead of the old
 * unbounded rarity lottery (a third of decks packed a legendary and played like boss
 * fights; the audit measured a 43-point win-rate swing).
 *
 * Budget: 4 (four units everybody starts with), or 7 one time in eleven, as often as it
 * was while there were born Epics: a legendary (4), escorted by three of the others.
 * Three more for every other legendary (rivalBudget).
 * A future progression layer can pass an explicit (trophy-scaled) budget.
 */
export function generateEnemyDeck(
  seed: number,
  count = MAX_DECK,
  budget?: number
): string[] {
  const rng = new RNG(seed ^ 0x51ed270b);
  const target = budget ?? (rng.int(0, 10) === 0 ? 7 : 4);

  const deck: string[] = [];
  let spent = 0;
  let guard = 0;
  while (deck.length < count && guard < 500) {
    guard++;
    const slotsAfter = count - deck.length - 1;
    // Candidates that keep the remaining budget exactly fillable by the
    // remaining slots (see canFill).
    const candidates = DECKABLE_UNIT_IDS.filter((id) => {
      if (deck.includes(id)) return false;
      return canFill(target - spent - unitCost(id), slotsAfter, id !== "summoner" && !deck.includes("summoner"));
    });
    if (candidates.length === 0) break; // (a budget nothing adds up to)
    // Rarity-weighted pick within the feasible set, for variety inside the band.
    const weighted: string[] = [];
    for (const id of candidates) {
      const w = RARITIES[UNITS[id].rarity].deckWeight;
      for (let i = 0; i < w; i++) weighted.push(id);
    }
    const pick = rng.pick(weighted);
    deck.push(pick);
    spent += unitCost(pick);
  }
  return deck;
}
