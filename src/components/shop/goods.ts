// ============================================================================
// What is on Grubbins' shelf, as pixel art: where each piece sits on the goods
// sheet, and how its name fits a card. Pure lookups, no canvas.
// Art: tools/blender-sprites/grubbins (items.py draws the pieces, goods.py the
// packs, export.cjs packs public/sprites/shop/counter/goods.png).
// ============================================================================

import { textWidth, type Face } from "@/components/pixel/font";

/** Cell size on the sheet; a piece stands on row 34 of its cell. */
export const GOOD = 40;

/** Row 1 of the sheet: every base item line, in items.py's order. */
const ITEM_ORDER = [
  "soldiers_blade", "bloodletter_axe", "stormpiercer", "hexblade", "twinfang_daggers", "windlash_saber",
  "squires_plate", "bulwark_shield", "wanderers_cloak", "golem_core", "phasecloak",
  "ember_charm", "frostbite_locket", "venom_fang", "quicksilver_band", "chrono_amulet",
  "giant_slayer_idol", "summoners_sigil", "lucky_coin",
];
/** Row 2: the premium packs. */
const PACK_ORDER = ["shards_s", "shards_m", "shards_l", "gold_s", "gold_m", "gold_l"];

export interface Cell {
  x: number;
  y: number;
}
/** An item line's cell, or null for a line with no pixel art (the card then
 *  shows its empty alcove; the specs keep the shop's whole pool covered). */
export function itemCell(lineId: string): Cell | null {
  const i = ITEM_ORDER.indexOf(lineId);
  return i < 0 ? null : { x: i * GOOD, y: 0 };
}
export function packCell(packId: string): Cell | null {
  const i = PACK_ORDER.indexOf(packId);
  return i < 0 ? null : { x: i * GOOD, y: GOOD };
}
/** The purse and the hoard spread wide at the foot, so they stand 2 px higher. */
export const packLift = (packId: string): number => (packId === "gold_s" || packId === "gold_l" ? 2 : 0);

/** Room for a name beside the alcove on a phone's card. */
export const NAME_W = 47;

export interface CardName {
  lines: string[];
  face: Face;
}
/** Fit an item name in two lines, broken where the longer line is shortest: as
 *  it is, else in the narrow cut, else its one long word split by a hyphen. */
export function cardName(name: string, room = NAME_W): CardName {
  const words = name.split(" ");
  const breaks = words.length === 1 ? [[name]]
    : words.slice(1).map((_, i) => [words.slice(0, i + 1).join(" "), words.slice(i + 1).join(" ")]);
  for (const face of ["body", "narrow"] as Face[]) {
    const wide = (lines: string[]) => Math.max(...lines.map((l) => textWidth(l, face)));
    const lines = breaks.reduce((best, b) => (wide(b) < wide(best) ? b : best));
    if (wide(lines) <= room) return { lines, face };
  }
  const half = SPLIT[name] ?? Math.ceil(name.length / 2);
  const cut = (at: number) => [`${name.slice(0, at)}-`, name.slice(at)];
  // As near the middle as fits, inside a word.
  const near = Array.from({ length: name.length - 5 }, (_, i) => i + 3)
    .filter((at) => !name.slice(at - 1, at + 1).includes(" "))
    .sort((a, b) => Math.abs(a - half) - Math.abs(b - half));
  for (const face of ["body", "narrow"] as Face[]) {
    const at = [half, ...near].find((n) => cut(n).every((l) => textWidth(l, face) <= room));
    if (at !== undefined) return { lines: cut(at), face };
  }
  return { lines: cut(half), face: "body" };
}
/** Where a long compound reads best when it has to break. */
const SPLIT: Record<string, number> = { Stormpiercer: 5, "Forgemaster's Hammer": 8 };

/** A pack label over two lines: "Fistful of / Shards", "Coin / Purse". */
export function packLines(label: string): string[] {
  const w = label.split(" ");
  return w.length > 1 ? [w.slice(0, -1).join(" "), w[w.length - 1]] : [label];
}
