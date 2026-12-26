// ============================================================================
// What the Quests, the Commander, the Profile, the Settings and the map are
// drawn with, on top of the panels' own pieces: iron without a quality, sheets
// of parchment, wax stamps, bars that fill, switches.
// ============================================================================

import { hasStance } from "@/assets/imageSprites";
import { button, dither, dot, icon, noise, plate, rect, text, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { oldPortrait } from "./bookPages";
import { LINE } from "./panelArt";
import { drawFace, UNDER_PLUME } from "./sprites";

export const SHEET_MARK = {
  back: ["...6.", "..66.", ".666.", "6666.", ".666.", "..66.", "...6."],
  skull: [".DDDDD.", "DDDDDDD", "DkkDkkD", "DkkDkkD", "DDDkDDD", ".DCDCD.", ".D.D.D."],
  chest: [".xxxxxxx.", "xzzzzzzzx", "xzzzGzzzx", "GGGGFGGGG", "xyyyGyyyx", "xyyyyyyyx", "xxxxxxxxx"],
  point: ["..F..", ".FHF.", "FHHHF", ".FHF.", "..F.."],
  cog: ["..6.6..", ".66666.", "666.666", ".6...6.", "666.666", ".66666.", "..6.6.."],
  warn: ["...E...", "..EEE..", "..EkE..", ".EEkEE.", ".EEEEE.", "EEEkEEE", "EEEEEEE"],
} as const satisfies Record<string, readonly string[]>;

/** The iron a panel is framed in when it speaks of no quality. Its shadow
 *  stands one pixel outside. */
export function iron(g: Ctx, x: number, y: number, w: number, h: number): void {
  rect(g, x + 1, y - 1, w - 2, h + 2, "K");
  rect(g, x - 1, y + 1, w + 2, h - 2, "K");
  rect(g, x, y, w, h, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, "c");
  plate(g, x + 2, y + 2, w - 4, h - 4, "a", "c", "K");
}

/** A heading in plain letters, with a line after it to the edge. */
export function head(g: Ctx, s: string, x: number, y: number, w: number, ink: Ink = "H", sub?: string): void {
  let tw = text(g, s, x, y, ink, { shadow: "k" });
  if (sub) tw += 6 + text(g, sub, x + tw + 6, y, "B", { shadow: "k" });
  rect(g, x + tw + 5, y + 3, w - tw - 5, 1, "3");
  rect(g, x + tw + 5, y + 4, w - tw - 5, 1, "K");
}

/** A sheet of parchment on a nail. Two rows under it and two columns beside it
 *  are its shadow; the nail stands one row over it. */
export function paper(g: Ctx, x: number, y: number, w: number, h: number, seed: number, edge: Ink = "k"): void {
  const r = noise(seed * 77 + 5);
  dither(g, x + 2, y + h, w - 1, 2, "K", 2);
  rect(g, x + w + 1, y + 3, 1, h - 2, "K");
  rect(g, x, y, w, h, edge);
  rect(g, x + 1, y + 1, w - 2, h - 2, "C");
  rect(g, x + 1, y + 1, w - 2, 1, "D");
  rect(g, x + 1, y + 1, 1, h - 2, "D");
  rect(g, x + 1, y + h - 2, w - 2, 1, "B");
  rect(g, x + w - 2, y + 2, 1, h - 3, "B");
  dither(g, x + 2, y + h - 5, w - 4, 3, "B", 4);
  dither(g, x + w - 5, y + 3, 3, h - 6, "B", 4);
  // Nibbled along its foot.
  for (let i = 2; i < w - 3; i++) {
    if (r() >= 0.1) continue;
    dot(g, x + i, y + h - 1, "K");
    dot(g, x + i, y + h - 2, edge);
  }
  if (r() < 0.7) {
    // One corner curls.
    rect(g, x + w - 5, y + h - 5, 5, 5, edge);
    for (let i = 0; i < 4; i++) rect(g, x + w - 5, y + h - 5 + i, 4 - i, 1, i ? "B" : "D");
  }
  const nx = x + (w >> 1) + Math.floor((r() - 0.5) * 8);
  rect(g, nx - 1, y - 1, 3, 4, "k");
  rect(g, nx, y - 1, 2, 2, "5");
  dot(g, nx, y - 1, "D");
}

const STAMPS = {
  easy: ["L", "J", "D"],
  medium: ["h", "G", "D"],
  hard: ["p", "Q", "D"],
  done: ["J", "l", "D"],
  weekly: ["U", "u", "D"],
  gone: ["4", "5", "C"],
  bonus: ["V", "v", "D"],
} as const satisfies Record<string, readonly [face: Ink, edge: Ink, ink: Ink]>;
export type StampKind = keyof typeof STAMPS;
export const stampWidth = (s: string) => textWidth(s) + 8;
export function stamp(g: Ctx, x: number, y: number, s: string, kind: StampKind): void {
  const [face, edge, ink] = STAMPS[kind];
  const w = stampWidth(s);
  rect(g, x + 1, y, w - 2, 11, "k");
  rect(g, x, y + 1, w, 9, "k");
  rect(g, x + 1, y + 1, w - 2, 9, face);
  rect(g, x + 1, y + 1, w - 2, 1, edge);
  rect(g, x + 1, y + 1, 1, 9, edge);
  text(g, s, x + 4, y + 2, ink);
}

/** How far along something is, 7 rows tall. */
export function gauge(g: Ctx, x: number, y: number, w: number, n: number, goal: number, [body, light, dark]: readonly [Ink, Ink, Ink] = ["f", "E", "e"], bg: Ink = "w"): void {
  rect(g, x, y, w, 7, "k");
  rect(g, x + 1, y + 1, w - 2, 5, bg);
  const f = Math.round((w - 2) * Math.max(0, Math.min(1, n / Math.max(1, goal))));
  rect(g, x + 1, y + 1, f, 5, body);
  rect(g, x + 1, y + 1, f, 2, light);
  rect(g, x + 1, y + 5, f, 1, dark);
  if (f > 2 && f < w - 2) rect(g, x + f, y + 1, 1, 5, "F");
}

/** One of those the battle still draws by hand, its head and shoulders filling
 *  `n` square. */
function oldFace(g: Ctx, id: string, n: number): void {
  const big = Math.round(n * 1.55);
  const pic = oldPortrait(id, big);
  const d = pic.getContext("2d")!.getImageData(0, 0, big, big).data;
  let [left, right, top, foot] = [big, 0, big, 0];
  for (let y = 0; y < big; y++) {
    for (let x = 0; x < big; x++) {
      if (d[(y * big + x) * 4 + 3] === 0) continue;
      left = Math.min(left, x);
      right = Math.max(right, x);
      top = Math.min(top, y);
      foot = Math.max(foot, y);
    }
  }
  if (foot < top) return;
  const h = foot - top + 1;
  // A small one stands on the floor of its box; a tall one shows from the top.
  g.drawImage(pic, Math.round((n - left - right - 1) / 2), h < n ? n - 1 - foot : 1 - top);
}

/** What light falls on a foe not met yet: its face, but deep in the dark. */
const DARK = [[8, 9, 14], [17, 19, 28], [31, 34, 49], [51, 56, 78], [80, 88, 118]];
function inShadow(g: Ctx, n: number): void {
  const all = g.getImageData(0, 0, n, n);
  const d = all.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] === 0) continue;
    const l = d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11;
    d.set(DARK[l < 30 ? 0 : l < 65 ? 1 : l < 110 ? 2 : l < 170 ? 3 : 4], i);
  }
  g.putImageData(all, 0, 0);
}

/** A foe's box, `s` square: its face, in shadow until it has been met. Those
 *  the battle still draws by hand stand whole in it. */
export function foeBox(g: Ctx, id: string, known: boolean, x: number, y: number, s: number, edge: Ink): void {
  const n = s - 4;
  rect(g, x, y, s, s, "k");
  rect(g, x + 1, y + 1, s - 2, s - 2, edge);
  rect(g, x + 2, y + 2, n, n, known ? "a" : "2");
  dither(g, x + 2, y + s - 9, n, 7, known ? "K" : "a", 2);
  const c = document.createElement("canvas");
  c.width = c.height = n;
  const q = c.getContext("2d")!;
  if (hasStance(id)) drawFace(q, id, 0, 0, n, UNDER_PLUME);
  else oldFace(q, id, n);
  if (!known) inShadow(q, n);
  g.drawImage(c, x + 2, y + 2);
}

/** A button's worth of words in the panels' plain letters. */
export function plainButton(g: Ctx, w: number, h: number, label: string, mark?: readonly string[]): void {
  button(g, 0, 0, w, h, "", "iron");
  const lw = textWidth(label) + (mark ? mark[0].length + 3 : 0);
  const x = (w - lw) >> 1;
  if (mark) icon(g, mark, x, (h - mark.length) >> 1);
  text(g, label, x + (mark ? mark[0].length + 3 : 0), (h - 7) >> 1, "D", { shadow: "k" });
}

/** Lines in dark ink, for parchment. */
export function inked(g: Ctx, L: readonly string[], x: number, y: number, ink: Ink = "k", face: "body" | "narrow" = "body", step = LINE): void {
  L.forEach((l, i) => text(g, l, x, y + i * step, ink, { face }));
}
