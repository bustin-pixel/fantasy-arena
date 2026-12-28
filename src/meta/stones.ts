// ============================================================================
// XP Stones: how the units on the bench catch up. Grubbins always has all four
// (prices in economy.ts), and one is used on a unit from its page. They only ever
// bring a unit up BEHIND your best one: STONE_GAP levels under it they stop, and so
// does the double XP. The front unit climbs by fighting and in no other way.
// Pure folds, like the shop's. No clock and no luck in any of it.
// ============================================================================

import { XP_STONES, type StoneId } from "./economy";
import { addXp, levelFromXp, totalXpForLevel } from "./leveling";

/** As they lie on the counter: the three sizes, then the pair. The art's order too. */
export const STONE_ORDER: readonly StoneId[] = ["small", "large", "great", "double"];

/** How far under your highest unit the stones stop, in levels. */
export const STONE_GAP = 5;

export type StoneBag = Partial<Record<StoneId, number>>;

/** The slice these rules read and write; PlayerSave satisfies it. */
export interface StoneSlice {
  gold: number;
  unlockedUnits: readonly string[];
  unitXp: Record<string, number>;
  /** Stones owned and not used yet. */
  stones: StoneBag;
  /** Unit → rooms won that still pay it double. */
  xpBoost: Record<string, number>;
}

export const stonesOwned = (stones: StoneBag): number => STONE_ORDER.reduce((n, id) => n + (stones[id] ?? 0), 0);

/** The highest level a stone can bring a unit to: five under the best of them all. */
export function stoneLevel(unitXp: Record<string, number>): number {
  const best = Object.values(unitXp).reduce((n, xp) => Math.max(n, xp), 0);
  return Math.max(1, levelFromXp(best) - STONE_GAP);
}

/** What one stone would do for a unit. `lost`: XP of it that would go to waste at the
 *  limit. Null: nothing at all, the unit stands at the limit or over it. */
export function stoneUse(save: Pick<StoneSlice, "unitXp">, stone: StoneId, unitId: string): { xp: number; lost: number } | null {
  const now = save.unitXp[unitId] ?? 0;
  const limit = totalXpForLevel(stoneLevel(save.unitXp));
  if (now >= limit) return null;
  const xp = Math.min(limit, now + XP_STONES[stone].xp);
  return { xp, lost: now + XP_STONES[stone].xp - xp };
}

/** Buy one: they never sell out, and the guides' free piece is not one of these. */
export function buyStone<S extends Pick<StoneSlice, "gold" | "stones">>(save: S, stone: StoneId): S {
  const def = XP_STONES[stone];
  if (!def || save.gold < def.price) return save;
  return { ...save, gold: save.gold - def.price, stones: { ...save.stones, [stone]: (save.stones[stone] ?? 0) + 1 } };
}

/** Use one on a unit. Nothing happens (and no stone goes) if there is none, or it would
 *  do nothing. */
export function applyStone<S extends StoneSlice>(save: S, stone: StoneId, unitId: string): S {
  const left = (save.stones[stone] ?? 0) - 1;
  const use = stoneUse(save, stone, unitId);
  if (left < 0 || !use || !save.unlockedUnits.includes(unitId)) return save;
  const stones = { ...save.stones, [stone]: left };
  const { wins } = XP_STONES[stone];
  return wins > 0
    ? { ...save, stones, xpBoost: { ...save.xpBoost, [unitId]: (save.xpBoost[unitId] ?? 0) + wins } }
    : { ...save, stones, unitXp: { ...save.unitXp, [unitId]: use.xp } };
}

/** What a battle's XP does to everybody who fought in it. The save's grant and the bars
 *  on the results screen both ask here, so they end on the same number. `roomWon`: a
 *  dungeon room won in a fight, the only thing that pays double. The extra stops where a
 *  stone would, and a win that had nothing extra to give does not count as one of the ten. */
export function payUnits(
  save: Pick<StoneSlice, "unitXp" | "xpBoost">,
  deck: readonly string[],
  xp: number,
  roomWon: boolean
): { unitXp: Record<string, number>; xpBoost: Record<string, number>; extra: Record<string, number> } {
  const unitXp = { ...save.unitXp };
  const extra: Record<string, number> = {};
  let xpBoost = save.xpBoost;
  if (xp <= 0) return { unitXp, xpBoost, extra };
  const limit = totalXpForLevel(stoneLevel(save.unitXp));
  for (const id of new Set(deck)) {
    const paid = addXp(save.unitXp[id] ?? 0, xp);
    const more = roomWon && (xpBoost[id] ?? 0) > 0 ? Math.max(0, Math.min(xp, limit - paid)) : 0;
    unitXp[id] = paid + more;
    if (more === 0) continue;
    extra[id] = more;
    const { [id]: wins, ...others } = xpBoost;
    xpBoost = wins > 1 ? { ...others, [id]: wins - 1 } : others;
  }
  return { unitXp, xpBoost, extra };
}

const count = (raw: unknown): number => {
  const n = Number(raw ?? 0);
  return Number.isFinite(n) ? Math.max(0, Math.floor(n)) : 0;
};
/** Rebuilt from whatever a save holds: only stones there are, whole and not negative. */
export function sanitizeStones(raw: unknown): StoneBag {
  const r = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  return Object.fromEntries(STONE_ORDER.map((id) => [id, count(r[id])] as const).filter(([, n]) => n > 0));
}
export function sanitizeBoost(raw: unknown, unitIds: readonly string[]): Record<string, number> {
  const r = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  return Object.fromEntries(unitIds.map((id) => [id, count(r[id])] as const).filter(([, n]) => n > 0));
}

const LORE: Record<StoneId, string> = {
  small: "A pebble that has seen a fight or two.",
  large: "Heavy with other people's battles.",
  great: "It stood over a battlefield for a hundred years.",
  double: "Two stones on one cord. What one learns, so does the other.",
};
/** What Grubbins' panel says of a stone. `limit`: the level they stop at today. */
export function stoneWords(id: StoneId, limit: number): { lore: string; does: string[] } {
  const { xp, wins } = XP_STONES[id];
  return {
    lore: LORE[id],
    does: [
      wins > 0 ? `One unit earns double XP in the next ${wins} dungeon rooms it helps to win.` : `Gives one unit ${xp.toLocaleString("en-US")} XP.`,
      limit > 1
        ? `Stops ${STONE_GAP} levels under your highest unit: level ${limit} for now.`
        : `No use to you yet: it stops ${STONE_GAP} levels under your highest unit.`,
      "Used on the unit's own page, in your Collection.",
    ],
  };
}
