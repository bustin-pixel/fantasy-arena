// ============================================================================
// What lies in the Bag beside the gear: Demon Hearts and their pieces, Starmetal
// and XP Stones. Nothing is spent from there: each is used where it always was.
// This says what the player holds, which of them they have ever held (a material
// is listed from its first one on, and stays listed once the last is used), and
// what each is for.
// ============================================================================

import { HEART_PIECES, PIECES_ON } from "@/data/milestones";
import { XP_STONES, type StoneId } from "./economy";
import type { HeartSave } from "./promotion";
import { STONE_ORDER, stoneWords, type StoneBag } from "./stones";

export type MaterialId = "heart" | "starmetal" | StoneId;
/** As they lie in the Bag. */
export const MATERIAL_ORDER: readonly MaterialId[] = ["heart", "starmetal", ...STONE_ORDER];

/** The slice these rules read and write; PlayerSave satisfies it. */
export interface MaterialSlice {
  hearts: HeartSave;
  starmetal: number;
  stones: StoneBag;
  /** Every material ever held, in MATERIAL_ORDER. (Save v31.) */
  everHeld: readonly MaterialId[];
}
type Held = Pick<MaterialSlice, "hearts" | "starmetal" | "stones">;

export const isStone = (id: MaterialId): id is StoneId => id !== "heart" && id !== "starmetal";

/** How many there are of it now. Of hearts the whole ones: `hearts.pieces` are on their way
 *  to the next. */
export const materialCount = (s: Held, id: MaterialId): number => (id === "heart" ? s.hearts.held : id === "starmetal" ? s.starmetal : s.stones[id] ?? 0);
const holds = (s: Held, id: MaterialId): boolean => materialCount(s, id) > 0 || (id === "heart" && s.hearts.pieces > 0);

/** Writes down whatever is held for the first time. Every change to the save goes through
 *  here (GameStateContext), like withFound, so no source of a material has to think of it.
 *  The same object back when there is nothing to write. */
export function withEverHeld<S extends MaterialSlice>(save: S): S {
  const now = MATERIAL_ORDER.filter((id) => save.everHeld.includes(id) || holds(save, id));
  return now.length === save.everHeld.length ? save : { ...save, everHeld: now };
}
/** Rebuilt from whatever a save holds: only materials there are, each once, in order. */
export function sanitizeEverHeld(raw: unknown): MaterialId[] {
  const r: readonly unknown[] = Array.isArray(raw) ? raw : [];
  return MATERIAL_ORDER.filter((id) => r.includes(id));
}
/** What the Bag lists. Nothing: a player who has never held any does not see the tab. */
export const materialsListed = (s: Pick<MaterialSlice, "everHeld">): MaterialId[] => MATERIAL_ORDER.filter((id) => s.everHeld.includes(id));

/** The Forge says the same of it where it sells one (forge/panels BuyPanel). */
export const STARMETAL_WORDS = [
  "A glowing lump of metal from a fallen star.",
  "Melt one into the forge and a Legendary piece can't fail.",
  "Dungeon bosses carry one, very rarely.",
] as const;

export const materialName = (id: MaterialId): string => (id === "heart" ? "Demon Heart" : id === "starmetal" ? "Starmetal" : XP_STONES[id].name);
/** The pieces of the next heart, as its tile and its page say them. */
export const piecesSay = (pieces: number): string => `${pieces} of ${HEART_PIECES} pieces`;

export interface MaterialWords {
  lore: string;
  /** What it does, where more come from, and where it is used: in that order. */
  does: string[];
}
/** `limit`: the level XP Stones stop at today (meta/stones stoneLevel). */
export function materialWords(id: MaterialId, limit: number): MaterialWords {
  if (id === "heart") {
    return {
      lore: "Black, and still burning in its cracks.",
      does: [
        "Making a unit Legendary takes one, on top of its milestones and its gold.",
        `The Fallen King leaves pieces behind: ${PIECES_ON.normal} on Normal, ${PIECES_ON.hard} on Hard, a whole heart on Elite. ${HEART_PIECES} pieces make one.`,
        "Used on the unit's own page, in your Collection.",
      ],
    };
  }
  if (id === "starmetal") {
    return {
      lore: STARMETAL_WORDS[0],
      does: [STARMETAL_WORDS[1], `${STARMETAL_WORDS[2]} The Smith sells them for Soul Shards.`, "Used at the Forge, as you forge a piece."],
    };
  }
  const { lore, does } = stoneWords(id, limit);
  return { lore, does: [...does.slice(0, -1), "Grubbins sells them in his shop.", does[does.length - 1]] };
}
