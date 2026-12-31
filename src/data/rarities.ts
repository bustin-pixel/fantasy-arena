import type { Rarity } from "@/types";

export interface RarityDef {
  id: Rarity;
  label: string;
  /** Border / UI color. */
  color: string;
  /** Relative weight when an AI deck is generated. */
  deckWeight: number;
  /** Power cost for budgeted AI-deck generation (see engine/AIDeck.ts). A warband of
   *  four that have all just started costs 4: the reference power level. */
  cost: number;
}

export const RARITIES: Record<Rarity, RarityDef> = {
  uncommon: { id: "uncommon", label: "Uncommon", color: "#4ade80", deckWeight: 6, cost: 1 },
  rare: { id: "rare", label: "Rare", color: "#3b82f6", deckWeight: 6, cost: 1 },
  epic: { id: "epic", label: "Epic", color: "#a855f7", deckWeight: 3, cost: 2 },
  legendary: { id: "legendary", label: "Legendary", color: "#f5b301", deckWeight: 1, cost: 4 },
};

export const RARITY_ORDER: Rarity[] = ["uncommon", "rare", "epic", "legendary"];

/** Power rank for sorting: higher = rarer (legendary > epic > rare > uncommon). */
export function rarityRank(r: Rarity): number {
  return RARITY_ORDER.indexOf(r);
}
