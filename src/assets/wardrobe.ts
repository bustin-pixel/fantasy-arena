// ============================================================================
// What the player's own units wear: the look and the frame of the quality they have
// been promoted to (data/promotions). The menus and the panels beside a fight draw a
// unit by its id; here is which picture that means. On the field each unit says it itself
// (assets/bodies), for the other side may have the same one as it was born.
// ============================================================================
import { lookOf, type Qualities } from "@/data/promotions";
import { getUnitDef } from "@/data/units";
import type { Quality, Rarity } from "@/types";

let everyday: Qualities = {};
let here: Qualities | null = null;
/** From now on it is these. */
export const wear = (all: Qualities): void => {
  everyday = all;
};
/** …but for as long as a battle is up, these (hooks/useWardrobe). Null: no more. */
export const wearHere = (all: Qualities | null): void => {
  here = all;
};
const worn = (defId: string): Quality | undefined => (here ?? everyday)[defId];
export const wornQuality = (defId: string): Quality | null => worn(defId) ?? null;
export const wornBody = (defId: string): string => lookOf(defId, worn(defId));
/** The quality its frame shows. */
export const wornRarity = (defId: string): Rarity => worn(defId) ?? getUnitDef(defId).rarity;
