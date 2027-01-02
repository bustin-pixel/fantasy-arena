// ============================================================================
// What the battle's furniture is drawn from, on top of the pixel kit: the
// countdown's great figures, the bands that announce a wave or a boss, the
// emblem over a result.
// ============================================================================

import { glyph, textWidth, type Face } from "@/components/pixel/font";
import { clipped, dither, dot, ellipse, icon, rect, text, type Ctx, type Ink } from "@/components/pixel/kit";

export const WAR_MARK = {
  lamp: ["..GGG..", ".G...G.", ".GGGGG.", ".GHFHG.", ".GFFFG.", ".GHFHG.", ".GGGGG.", "..xxx.."],
  sound: ["....D...", "...DD..D", "DDDDD.D.", "DDDDD.DD", "DDDDD.D.", "...DD..D", "....D..."],
  mute: ["....6....", "...66....", "66666Q..Q", "66666.QQ.", "66666.QQ.", "...66Q..Q", "....6...."],
  close: ["66...66", "666.666", ".66666.", "..666..", ".66666.", "666.666", "66...66"],
  again: ["..DDD.D", ".D...DD", "D...DDD", "D......", "D.....D", ".D...D.", "..DDD.."],
  crown: ["G...G...G", "GG.GGG.GG", "GHGGHGGHG", "GHHHHHHHG", ".hhhhhhh.", ".GRGuGRG.", ".hhhhhhh."],
  bag: ["....zzzz....", "...z....x...", ".zzzzzzzzzz.", "zCzzzzzzzzzx", "zzzzzzzzzzzx", "xxzzzGGzzzxx", "yxxxxGFxxxxy", "yyyyyGGyyyyw", "yyyyyyyyyyyw", ".wwwwwwwwww."],
  chest: [".xxxxxxx.", "xzzzzzzzx", "xzzzGzzzx", "GGGGFGGGG", "xyyyGyyyx", "xyyyyyyyx", "xxxxxxxxx"],
  map: [".zCDDDCDDDCz.", "zCDDDDDDDQDQz", ".DDDDDDDDDQDC", "zDDDyDyDDQDQC", "zDDyDDDDyDDDz", "zDyDDDDDDDDC.", "zCDDDDDDDDDCz", ".zCDDzCDDCzz."],
  spark: ["...H...", "...H...", "..HFH..", "HHFDFHH", "..HFH..", "...H...", "...H..."],
  gem: ["..u..", ".uDu.", "uDuuU", ".uuU.", "..U.."],
} as const satisfies Record<string, readonly string[]>;

// --- great letters ----------------------------------------------------------

type Mask = boolean[][];
/** Twice the size with its corners rounded (Scale2x), so letters grow without
 *  turning into blocks. */
function grown(m: Mask): Mask {
  const at = (y: number, x: number) => m[y]?.[x] ?? false;
  const out: Mask = m.flatMap((r) => [Array(r.length * 2).fill(false), Array(r.length * 2).fill(false)]);
  m.forEach((r, y) =>
    r.forEach((p, x) => {
      const [a, b, c, d] = [at(y - 1, x), at(y, x + 1), at(y, x - 1), at(y + 1, x)];
      out[y * 2][x * 2] = c === a && c !== d && a !== b ? a : p;
      out[y * 2][x * 2 + 1] = a === b && a !== c && b !== d ? b : p;
      out[y * 2 + 1][x * 2] = d === c && d !== b && c !== a ? c : p;
      out[y * 2 + 1][x * 2 + 1] = b === d && b !== a && d !== c ? d : p;
    })
  );
  return out;
}
/** A capital's rows, and those of a letter with a tail (g, j, p, q, y). */
const CAPITAL = 7;
export const GREAT_ROWS = 9;
const great = new Map<string, Mask>();
function word(s: string, times: number): Mask {
  const key = `${times}${s}`;
  let m = great.get(key);
  if (!m) {
    m = Array.from({ length: GREAT_ROWS }, () => Array<boolean>(textWidth(s, "bold")).fill(false));
    let x = 0;
    for (const ch of s) {
      const l = glyph(ch, "bold");
      for (const [px, py] of l.px) m[py][x + px] = true;
      x += l.w + 1;
    }
    for (let i = 0; i < times; i++) m = grown(m);
    great.set(key, m);
  }
  return m;
}
export type Metal = readonly [light: Ink, body: Ink, dark: Ink];
export const GOLD: Metal = ["F", "H", "h"];
export const EMBER: Metal = ["F", "E", "f"];
export const STEEL: Metal = ["D", "6", "d"];
export const greatWidth = (s: string, times: number): number => textWidth(s, "bold") << times;
/** Words cast in metal, a capital's rows doubled `times` over and room for tails
 *  under them, with their middle on cx. */
export function cast(g: Ctx, s: string, cx: number, y: number, times: number, [light, body, dark]: Metal): void {
  const m = word(s, times);
  const x = cx - (m[0].length >> 1);
  const rows = CAPITAL << times;
  const each = (f: (px: number, py: number, j: number) => void) => m.forEach((r, j) => r.forEach((p, i) => p && f(x + i, y + j, j)));
  each((px, py) => rect(g, px - 1, py - 1, 3, times + 3, "k"));
  each((px, py, j) => {
    const part = j / rows;
    const lit = !m[j - 1]?.[px - x];
    dot(g, px, py, lit ? "D" : part < 0.36 || (part < 0.46 && ((px + py) & 1)) ? light : part < 0.72 || (part < 0.82 && ((px + py) & 1)) ? body : dark);
  });
}

// --- bands across the field -------------------------------------------------

/** A dark band the fight still shows through at its edges. */
export function band(g: Ctx, w: number, h: number, edge: Ink, line: Ink): void {
  const fade = Math.min(26, w >> 3);
  for (let i = 0; i < fade; i++) dither(g, i, 2, 1, h - 4, "k", i < fade / 3 ? 8 : i < (fade * 2) / 3 ? 4 : 2);
  for (let i = 0; i < fade; i++) dither(g, w - 1 - i, 2, 1, h - 4, "k", i < fade / 3 ? 8 : i < (fade * 2) / 3 ? 4 : 2);
  rect(g, fade, 1, w - fade * 2, h - 2, "k");
  rect(g, fade, 0, w - fade * 2, 1, "K");
  rect(g, fade >> 1, 2, w - fade, 1, line);
  rect(g, fade >> 1, h - 3, w - fade, 1, line);
  rect(g, fade * 2, 2, w - fade * 4, 1, edge);
  rect(g, fade * 2, h - 3, w - fade * 4, 1, edge);
}

/** A small plate with words on it, for the field: dark, one line of colour. */
export function slab(g: Ctx, w: number, h: number, edge: Ink, face: Ink = "1"): void {
  rect(g, 1, 0, w - 2, h, "k");
  rect(g, 0, 1, w, h - 2, "k");
  rect(g, 1, 1, w - 2, h - 2, edge);
  rect(g, 2, 2, w - 4, h - 4, face);
  rect(g, 2, h - 3, w - 4, 1, "K");
}

// --- over a result ----------------------------------------------------------

export type Tone = "won" | "lost" | "drawn" | "crowned";
const RIBBON: Record<Tone, readonly [light: Ink, face: Ink, dark: Ink, ink: Ink]> = {
  won: ["f", "q", "o", "F"],
  crowned: ["F", "G", "x", "k"],
  lost: ["5", "3", "1", "D"],
  drawn: ["d", "b", "a", "D"],
};
const SWORD = ["........kkk", ".......k6Dk", "......k6D6k", ".....k6D6k.", "....k6D6k..", "...k6D6k...", "kk.k6D6k...", "kGk6D6k....", ".kGGdk.....", "..kGGk.....", ".kykkGk....", "kyxk.kk....", "kxk........", ".k........."];
const SHIELD = ["kkkkkkkkkkkkk", "kHHHHHHHHHHhk", "kHuuuuuUUUUhk", "kHuuuuuUUUUhk", "kHuuuFFFUUUhk", "kHuuuFFFUUUhk", "kHuFFFFFFFUhk", "kHuFFFFFFFUhk", "kHuuuFFFUUUhk", "khuuuFFFUUUhk", ".khuuFFFUUhk.", ".khuuuUUUUhk.", "..khuuUUUhk..", "...khhUhhk...", "....kkhkk....", "......k......"];
const SKULL = ["...kkkkkkk...", "..kDDDDDDCk..", ".kDDDDDDDCCk.", "kDDDDDDDDDCCk", "kDDkkkDkkkDCk", "kDkkkkDkkkkCk", "kDkkfkDkfkkCk", "kDDkkkDkkkDBk", ".kDDDkkkDDBk.", "..kDDDDDDBk..", "..kDkDkDkBk..", "..kCkCkCkBk..", "...kkkkkkk..."];
/** 27 rows: the arms over the word. */
/** Light behind a panel's heading, thinning outwards; it stops at the frame. */
export function halo(g: Ctx, cx: number, cy: number, rx: number, ry: number, ink: Ink, top: number, bottom: number): void {
  clipped(g, cx - rx, top, rx * 2, bottom - top, () => {
    for (const [part, p] of [[1, 8], [0.72, 4], [0.44, 2]] as const) ellipse(g, cx, cy, Math.round(rx * part), Math.round(ry * part), ink, p);
  });
}

export function emblem(g: Ctx, cx: number, y: number, tone: Tone): void {
  const swords = (yy: number) => {
    icon(g, SWORD, cx - 17, yy);
    icon(g, SWORD.map((r) => [...r].reverse().join("")), cx + 7, yy);
  };
  const laurel = (side: 1 | -1) => {
    for (let i = 0; i < 6; i++) {
      const [lx, ly] = [cx + side * (21 + [0, 2, 3, 3, 2, 0][i]), y + 21 - i * 3];
      rect(g, lx - 2, ly - 1, 5, 3, "k");
      rect(g, lx - 1, ly, 3, 1, "J");
      dot(g, lx + side, ly - 1, "l");
      dot(g, lx, ly, "l");
    }
  };
  if (tone === "won" || tone === "crowned") {
    laurel(1);
    laurel(-1);
    icon(g, SWORD, cx - 16, y + 3);
    icon(g, SWORD.map((r) => [...r].reverse().join("")), cx + 6, y + 3);
    icon(g, SHIELD, cx - 6, y + 5);
    if (tone === "crowned") {
      rect(g, cx - 5, y - 3, 11, 8, "k");
      icon(g, WAR_MARK.crown, cx - 4, y - 3);
    }
    return;
  }
  if (tone === "drawn") {
    icon(g, SWORD, cx - 8, y + 6);
    icon(g, SWORD.map((r) => [...r].reverse().join("")), cx - 2, y + 6);
    return;
  }
  swords(y + 8);
  icon(g, SKULL, cx - 6, y + 7);
}
/** The word on a ribbon with its tails folded back, 15 rows. */
export function ribbon(g: Ctx, cx: number, y: number, s: string, tone: Tone, max: number): void {
  const [light, face, dark, ink] = RIBBON[tone];
  const f: Face = "bold";
  const w = Math.min(max - 20, Math.max(74, textWidth(s, f) + 22));
  const x = cx - (w >> 1);
  for (const side of [-1, 1] as const) {
    const tx = side < 0 ? x - 9 : x + w - 5;
    rect(g, tx, y + 4, 14, 13, "k");
    rect(g, tx + 1, y + 5, 12, 11, dark);
    // A notch in its end.
    const nx = side < 0 ? tx : tx + 13;
    for (let i = 0; i < 3; i++) rect(g, side < 0 ? nx : nx - 2 + i, y + 8 + i, 3 - i, 5 - i * 2, "k");
  }
  rect(g, x, y, w, 15, "k");
  rect(g, x + 1, y + 1, w - 2, 13, face);
  rect(g, x + 1, y + 1, w - 2, 1, light);
  rect(g, x + 1, y + 13, w - 2, 1, dark);
  dither(g, x + 2, y + 11, w - 4, 2, dark, 4);
  text(g, s, cx, y + 4, ink, { face: f, align: "center", shadow: tone === "crowned" ? "H" : "k" });
}
