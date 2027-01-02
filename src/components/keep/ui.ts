// ============================================================================
// The pieces the Black Keep's tabs add to the pixel kit: plates with a history,
// hanging labels, alert studs, small square buttons, filter chips, the marks
// for a unit's gear. Same rules as the kit: whole art pixels, nothing blurred.
// ============================================================================

import type { ItemLoadout } from "@/types";
import { ITEM_SLOTS, parseItemKey } from "@/data/items";
import { dither, dot, icon, ICONS, nails, noise, plate, rect, RARITY_INK, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import type { Face } from "@/components/pixel/font";

export const ART = {
  cog: ["...666...", ".6.6d6.6.", "..66d66..", "666dkd666", "6ddk.kdd6", "666dkd6dd", "..66d6d..", ".6.6d6.d.", "...66d..."],
  bag: ["..kkkkk..", ".kzk.kyk.", ".kzkkkyk.", "kzzzyyyxk", "kzkkkkkxk", "kzyyGyyxk", "kyyyGyxxk", "kyyxxxxxk", ".kkkkkkk."],
  keep: ["kkk.kkk.kkk", "kdk.kdk.kck", "kdkkkdkkkck", "kdddddcccck", "kddkkkkkcbk", "kdkKKKKKkbk", "kdkKEKEKkbk", "kdkKKKKKkbk", "kkkkkkkkkkk"],
  helm: ["...kkkkk...", "..kdddcck..", ".kdddcccbk.", ".kddccccbk.", ".kkkkkkkkk.", ".kKKkdkKKk.", ".kdckdkcbk.", ".kdckdkcbk.", "..kckkkbk..", "...kk.kk..."],
  book: [".kkkkkkkk..", "kQqqqqqqpk.", "kQqqGGqqpk.", "kQqGqqGqpk.", "kQqqGGqqpk.", "kQqqqqqqpk.", "kQqqqqqqpk.", "kkkkkkkkkCk", ".kCCCCCCCCk", "..kkkkkkkk."],
  star: ["..H..", ".HHH.", "HHGHH", ".HGH.", "H...H"],
} as const satisfies Record<string, readonly string[]>;

/** An iron plate that has seen use: scratches and tarnish, the same every time. */
export function wornPlate(g: Ctx, x: number, y: number, w: number, h: number, shine = false): void {
  plate(g, x, y, w, h);
  if (shine) rect(g, x + 1, y + 1, Math.min(w - 2, Math.max(3, w >> 2)), 1, "d");
  const r = noise(x * 31 + y * 17 + w * 7 + h);
  for (let i = (w * h) >> 6; i > 0; i--) {
    const px = x + 3 + Math.floor(r() * (w - 8));
    const py = y + 3 + Math.floor(r() * (h - 6));
    rect(g, px, py, 1 + Math.floor(r() * 3), 1, r() < 0.6 ? "a" : "c");
  }
  for (let i = (w * h) >> 10; i > 0; i--) {
    dither(g, x + 4 + Math.floor(r() * (w - 14)), y + 4 + Math.floor(r() * (h - 10)), 5 + Math.floor(r() * 6), 3 + Math.floor(r() * 3), "a", 4);
  }
}

export const tagWidth = (label: string) => textWidth(label, "bold") + 10;
/** The label hung under a place on Home. */
export function tag(g: Ctx, x: number, y: number, label: string, ink: Ink = "D", edge: Ink = "c"): void {
  const w = tagWidth(label);
  plate(g, x, y, w, 11, "a", edge, "K");
  dot(g, x + 2, y + 5, "d");
  dot(g, x + w - 3, y + 5, "d");
  text(g, label, x + (w >> 1), y + 2, ink, { face: "bold", align: "center", shadow: "K" });
}

/** An ember stud: something here wants you. 11 x 11 at (x, y); a count too long
 *  for it widens it. */
export const studWidth = (s: string) => Math.max(11, textWidth(s) + 6);
export function stud(g: Ctx, x: number, y: number, s: string): void {
  const w = studWidth(s);
  rect(g, x + 2, y, w - 4, 11, "k");
  rect(g, x, y + 2, w, 7, "k");
  rect(g, x + 1, y + 1, w - 2, 9, "k");
  rect(g, x + 2, y + 1, w - 4, 9, "E");
  rect(g, x + 1, y + 2, w - 2, 7, "E");
  rect(g, x + 2, y + 1, w - 4, 1, "F");
  rect(g, x + 1, y + 2, 1, 4, "F");
  rect(g, x + 2, y + 9, w - 4, 1, "f");
  rect(g, x + w - 2, y + 5, 1, 4, "f");
  text(g, s, x + (w >> 1) + 1, y + 2, "k", { align: "center", face: s === "!" ? "bold" : "body" });
}

const KNOBS = {
  iron: { top: "c", foot: "b", hi: "d", edge: "d", lo: "a", ink: "D", shadow: "k" },
  ember: { top: "q", foot: "p", hi: "E", edge: "f", lo: "o", ink: "F", shadow: "o" },
} as const satisfies Record<string, Record<string, Ink>>;
/** A small button with a picture or one figure on it, square unless told how tall: `h` + 1 rows. */
export function knob(g: Ctx, x: number, y: number, s: number, kind: keyof typeof KNOBS, face: readonly string[] | string, h = s): void {
  const k = KNOBS[kind];
  rect(g, x + 1, y, s - 2, h, "k");
  rect(g, x, y + 1, s, h - 2, "k");
  rect(g, x + 1, y + h, s - 2, 1, "K");
  rect(g, x + 1, y + 1, s - 2, h - 2, k.foot);
  rect(g, x + 1, y + 1, s - 2, (h - 2) >> 1, k.top);
  rect(g, x + 2, y + 1, s - 4, 1, k.hi);
  rect(g, x + 1, y + 2, 1, h - 4, k.edge);
  rect(g, x + 2, y + h - 2, s - 4, 1, k.lo);
  rect(g, x + s - 2, y + 2, 1, h - 4, k.lo);
  if (typeof face === "string") text(g, face, x + (s >> 1) + 1, y + ((h - 7) >> 1), k.ink, { face: "bold", align: "center", shadow: k.shadow });
  else icon(g, face, x + ((s - face[0].length) >> 1), y + ((h - face.length) >> 1));
}

/** (`slim`: small letters, close to its edges, for a row of many.) */
export const chipWidth = (label: string, slim = false) => (slim ? textWidth(label, "narrow") + 6 : textWidth(label) + 8);
/** One filter, 13 rows tall. */
export function chip(g: Ctx, label: string, on: boolean, ink: Ink = "C", slim = false): void {
  const w = chipWidth(label, slim);
  rect(g, 1, 0, w - 2, 13, "k");
  rect(g, 0, 1, w, 11, "k");
  rect(g, 1, 1, w - 2, 11, on ? "p" : "a");
  rect(g, 1, 1, w - 2, 1, on ? "E" : "c");
  rect(g, 1, 11, w - 2, 1, on ? "o" : "K");
  text(g, label, slim ? 3 : 4, 3, on ? "F" : ink, slim ? { face: "narrow" } : undefined);
}

/** The ember line round a chosen card, two pixels outside (x, y, w, h). */
export function glow(g: Ctx, x: number, y: number, w: number, h: number): void {
  rect(g, x - 2, y - 1, w + 4, h + 2, "k");
  rect(g, x - 1, y - 2, w + 2, h + 4, "k");
  rect(g, x - 1, y - 1, w + 2, h + 2, "E");
  rect(g, x, y - 1, w, 1, "F");
  rect(g, x - 1, y, 1, h >> 1, "F");
  rect(g, x, y + h, w, 1, "f");
  rect(g, x + w, y + (h >> 1), 1, h >> 1, "f");
}

/** Weapon, armor, trinket: a diamond, a shield, a ring. */
const GEAR = {
  weapon: ["..#..", ".###.", "#####", ".###.", "..#.."],
  armor: ["#####", "#####", "#####", ".###.", "..#.."],
  trinket: [".###.", "##.##", "#...#", "##.##", ".###."],
} as const;
/** What a unit wears: each mark lit in its piece's quality, or left dark. They
 *  run across, 9 apart, or down, 8 apart. */
export function gearMarks(g: Ctx, x: number, y: number, loadout: ItemLoadout | undefined, down = false): void {
  ITEM_SLOTS.forEach((slot, i) => {
    const key = loadout?.[slot];
    const worn = key ? parseItemKey(key) : null;
    const X = x + (down ? 0 : i * 9);
    const Y = y + (down ? i * 8 : 0);
    const each = (f: (px: number, py: number) => void) =>
      GEAR[slot].forEach((row, j) => [...row].forEach((ch, q) => ch === "#" && f(X + q, Y + j)));
    each((px, py) => {
      rect(g, px - 1, py, 3, 1, "k");
      rect(g, px, py - 1, 1, 3, "k");
    });
    each((px, py) => dot(g, px, py, worn ? RARITY_INK[worn.quality].c : "3"));
    if (worn) dot(g, X + (slot === "trinket" ? 1 : 2), Y + (slot === "trinket" ? 0 : 1), "D");
  });
}

/** The roomiest lettering `s` fits `max` columns in; cut short if none does. */
export function fitted(s: string, max: number, faces: readonly Face[] = ["body", "narrow"]): { s: string; face: Face } {
  for (const face of faces) if (textWidth(s, face) <= max) return { s, face };
  const face = faces[faces.length - 1];
  const all = [...s];
  while (all.length > 1 && textWidth(`${all.join("").trimEnd()}.`, face) > max) all.pop();
  return { s: `${all.join("").trimEnd()}.`, face };
}

/** Words over a picture, ringed in black. */
export function caption(g: Ctx, lines: readonly string[], cx: number, y: number, face: Face, ink: Ink): void {
  lines.forEach((l, i) => {
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1]]) text(g, l, cx + dx, y + i * 9 + dy, "K", { face, align: "center", shadow: "K" });
    text(g, l, cx, y + i * 9, ink, { face, align: "center", shadow: "K" });
  });
}

/** A brass plaque with a count on it. */
export function plaque(g: Ctx, cx: number, y: number, s: string): void {
  const w = textWidth(s, "narrow") + 6;
  const x = cx - (w >> 1);
  rect(g, x, y, w, 10, "k");
  rect(g, x + 1, y + 1, w - 2, 8, "x");
  rect(g, x + 1, y + 1, w - 2, 1, "h");
  text(g, s, cx, y + 2, "F", { face: "narrow", align: "center" });
}

/** A price in gold, centred on cx. */
export function goldPrice(g: Ctx, cx: number, y: number, n: string, ink: Ink): void {
  const x = cx - ((11 + textWidth(n)) >> 1);
  icon(g, ICONS.gold, x, y - 1);
  text(g, n, x + 11, y, ink, { shadow: "k" });
}

/** A unit's name under its pedestal, on one line or two: none runs into its
 *  neighbour's, a pedestal's 48 columns away. */
export function pedestalName(name: string): { s: string; face: Face }[] {
  const lines = textWidth(name) > 60 && !name.includes(" ") ? [`${name.slice(0, 5)}-`, name.slice(5)] : wrapText(name, 40);
  return lines.map((s) => ({ s, face: textWidth(s) <= 46 ? "body" : "narrow" }));
}
export { nails, wrapText };
