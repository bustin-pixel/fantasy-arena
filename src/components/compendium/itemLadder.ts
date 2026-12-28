// ============================================================================
// What Arms & Relics says about a piece, for both of its looks: its power at
// each quality, from where the line starts to where it ends. Pure.
// ============================================================================

import { describeItemMods, describeLuckyCoin, ITEM_QUALITIES, makeItemKey, QUALITY_LABEL, resolveItemMods, type ItemQuality } from "@/data/items";
import { bestFound } from "@/meta/inventory";
import type { PlayerSave } from "@/state/persistence";

export const SLOT_LABEL: Record<string, string> = { weapon: "Weapon", armor: "Armor", trinket: "Trinket" };

export interface Step {
  quality: ItemQuality;
  name: string;
  star: number;
  /** Whether a piece of this quality (or a better one) was ever held: only then does the page
   *  say what it does (the user, 2026-12-28). */
  known: boolean;
  lines: string[];
}
const step = (lineId: string, quality: ItemQuality, star: number, best: number): Step => ({
  quality,
  name: QUALITY_LABEL[quality],
  star,
  known: ITEM_QUALITIES.indexOf(quality) <= best,
  lines: lineId === "lucky_coin" ? describeLuckyCoin(quality, star) : describeItemMods(resolveItemMods(makeItemKey(lineId, quality, star))),
});
/** Where the line starts, then each quality at its three-star peak; how many copies of it,
 *  of any quality, are in the bag; and the best one ever held (null: never any). */
export function itemLadder(lineId: string, save: Pick<PlayerSave, "items" | "found">): { ladder: Step[]; owned: number; best: ItemQuality | null } {
  const best = bestFound(save, lineId);
  return {
    best: ITEM_QUALITIES[best] ?? null,
    ladder: [step(lineId, ITEM_QUALITIES[0], 1, best), ...ITEM_QUALITIES.map((q) => step(lineId, q, 3, best))],
    owned: Object.entries(save.items).reduce((n, [key, count]) => (key.startsWith(`${lineId}:`) ? n + count : n), 0),
  };
}
