// ============================================================================
// What Arms & Relics says about a piece, for both of its looks: its power at
// each quality, from where the line starts to where it ends. Pure.
// ============================================================================

import { describeItemMods, describeLuckyCoin, ITEM_QUALITIES, makeItemKey, resolveItemMods, type ItemQuality } from "@/data/items";
import { RARITIES } from "@/data/rarities";
import type { PlayerSave } from "@/state/persistence";

export const SLOT_LABEL: Record<string, string> = { weapon: "Weapon", armor: "Armor", trinket: "Trinket" };

export interface Step {
  quality: ItemQuality;
  name: string;
  star: number;
  lines: string[];
}
const step = (lineId: string, quality: ItemQuality, star: number): Step => ({
  quality,
  name: RARITIES[quality].label,
  star,
  lines: lineId === "lucky_coin" ? describeLuckyCoin(quality, star) : describeItemMods(resolveItemMods(makeItemKey(lineId, quality, star))),
});
/** Where the line starts, then each quality at its three-star peak; and how many
 *  copies of it, of any quality, are in the bag. */
export function itemLadder(lineId: string, save: Pick<PlayerSave, "items">): { ladder: Step[]; owned: number } {
  return {
    ladder: [step(lineId, "rare", 1), ...ITEM_QUALITIES.map((q) => step(lineId, q, 3))],
    owned: Object.entries(save.items).reduce((n, [key, count]) => (key.startsWith(`${lineId}:`) ? n + count : n), 0),
  };
}
