// ============================================================================
// What an open Compendium book is made of, painted for the size it is needed
// at: parchment, tooled leather in the book's own colours, brass fittings, the
// edges of its leaves. Every surface is a value per pixel, dithered between the
// six steps of one colour, like the rooms behind it.
// ============================================================================

import { glyph, textWidth, wrapText, type Face } from "@/components/pixel/font";
import type { BookDef } from "@/components/compendium/books";
import { bookMark } from "./marks";

export type Picture = HTMLCanvasElement;
type RGB = readonly [number, number, number];
/** Six steps, dark to light. */
type Ramp = readonly RGB[];

const rgb = (hex: string): RGB => [0, 2, 4].map((i) => parseInt(hex.replace("#", "").slice(i, i + 2), 16)) as unknown as RGB;
const ramp = (s: string): Ramp => s.split(" ").map(rgb);
export const PARCHMENT = ramp("1a100a 422c1c 6e5133 957749 ad8f62 c3a676");
const BRASS = ramp("22180d 4a3717 7a5e22 b8913a e6c868 fff0bd");
const VELVET = ramp("1d0a0d 330d12 5a151b 872126 b5392f d05a44");

/** The steps of a leather or a gilding, from the book's one colour: the same
 *  sum the shelf's covers were rendered with. */
function steps(hex: string, light: number): Ramp {
  const c = rgb(hex);
  const mean = (c[0] + c[1] + c[2]) / 3;
  const deep = c.map((v) => Math.min(255, Math.max(0, (mean + (v - mean) * 1.12) * light)));
  const night = [10, 9, 14];
  const lamp = [18, 12, 2];
  return [0.24, 0.52, 0.8, 1, 1.32, 1.74].map((k) =>
    deep.map((v, i) => Math.round(Math.min(255, k < 1 ? v * k + night[i] * (1 - k) : v * k + lamp[i] * (k - 1) * 1.4)))
  ) as unknown as Ramp;
}
export interface Skin {
  leather: Ramp;
  gilt: Ramp;
}
export const skinOf = (book: Pick<BookDef, "leather" | "accent">): Skin => ({ leather: steps(book.leather, 1.22), gilt: steps(book.accent, 0.74) });

// --- noise and dither ---------------------------------------------------------

const hash = (a: number): number => {
  const v = Math.sin(a * 12.9898 + 4.1414) * 43758.5453;
  return v - Math.floor(v);
};
function cloud(x: number, y: number, seed: number): number {
  const [i, j] = [Math.floor(x), Math.floor(y)];
  let [u, v] = [x - i, y - j];
  u = u * u * (3 - 2 * u);
  v = v * v * (3 - 2 * v);
  const h = (a: number, b: number) => hash(a * 3.17 + b * 7.31 + seed);
  return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v;
}
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
/** 0 to just under 1, in a 4 x 4 weave. */
export const weave = (x: number, y: number): number => BAYER[(y & 3) * 4 + (x & 3)] / 16;

export function sheet(w: number, h: number): { c: Picture; g: CanvasRenderingContext2D } {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  return { c, g: c.getContext("2d", { willReadFrequently: true })! };
}
type Point = readonly [Ramp, number] | null;
/** `at` gives each pixel its colour's steps and how light it is, 0 to 5. */
function surface(w: number, h: number, at: (x: number, y: number) => Point): { c: Picture; g: CanvasRenderingContext2D } {
  const s = sheet(w, h);
  const img = s.g.createImageData(w, h);
  for (let y = 0, i = 0; y < h; y++) {
    for (let x = 0; x < w; x++, i += 4) {
      const p = at(x, y);
      if (!p) continue;
      const c = p[0][Math.min(5, Math.max(0, Math.floor(Math.min(5, Math.max(0, p[1])) + weave(x, y))))];
      img.data[i] = c[0];
      img.data[i + 1] = c[1];
      img.data[i + 2] = c[2];
      img.data[i + 3] = 255;
    }
  }
  s.g.putImageData(img, 0, 0);
  return s;
}

// --- parchment ------------------------------------------------------------------

/** One blank page, `spine` the side it is bound on: worn at its three free
 *  edges, foxed and stained, sinking into the fold. */
export function parchment(w: number, h: number, spine: "left" | "right", seed: number): Picture {
  const rough = (n: number, s: number) => Array.from({ length: n }, (_, u) => Math.floor(cloud(u / 6, 0, seed + s) * 2.6 + cloud(u / 2.3, 0, seed + s + 4) * 1.5 - 0.9));
  const [side, head, foot] = [rough(h, spine === "left" ? 2 : 1), rough(w, 3), rough(w, 5)];
  return surface(w, h, (x, y) => {
    const fold = spine === "left" ? x : w - 1 - x;
    const free = (spine === "left" ? w - 1 - x : x) - side[y];
    const e = Math.min(free, y - head[x], h - 1 - y - foot[x]);
    const worn = Math.max(e, 0);
    let v = 4.03 - 2.9 * Math.exp(-fold / 3.4) - Math.exp(-fold / 11) - 1.2 * Math.exp(-worn / 3.2);
    const stain = cloud(x / 21, y / 17, seed + 11) * 0.65 + cloud(x / 7, y / 6, seed + 23) * 0.35 + Math.exp(-worn / 26) * 0.22;
    if (stain > 0.74) v -= 0.36;
    if (stain > 0.84) v -= 0.4;
    // Where somebody once put down a cup.
    const cup = Math.abs(Math.hypot(x - w * (spine === "left" ? 0.72 : 0.3), (y - h * 0.8) * 1.04) - 13);
    if (cup < 0.9 && cloud(x / 4, y / 4, seed) > 0.34) v -= 0.5;
    if (v > 3.9) v = 4.03;
    let t = Math.floor(Math.min(5, Math.max(0, v)) + weave(x, y));
    if (hash(x * 3.31 + y * 7.77 + seed) > 0.9962) t -= 1;
    if (e < 2) t = Math.min(t, 3);
    if (e < 1) t = 2;
    if (e < 0) t = (x + y) % 3 < 1 ? 1 : 0;
    return [PARCHMENT, t];
  }).c;
}

/** The leaves seen from the side, `w` columns or rows of them. */
const leafEdge = (d: number, along: number): number => (d & 1 ? 3 : 1) - (hash(Math.floor(along / 9) + d * 3.7) > 0.7 ? 1 : 0);

// --- leather --------------------------------------------------------------------

/** Rows from the top of a cover to the middle of each clasp. */
const claspRows = (h: number) => [Math.round(h * 0.27), Math.round(h * 0.73)];
/** Its front boss, from the middle. */
const BOSS = 17;
/** The spine's groove takes this much off the panel's left. */
const HINGE = 9;

function grain(x: number, y: number, w: number, h: number, seed: number): number {
  const worn = hash(Math.floor(x / 2.2) * 3.3 + Math.floor(y / 3.4) * 7.9 + seed);
  return 3.05 - (x / w) * 0.5 - (y / h) * 0.7 + (cloud(x / 13, y / 11, seed) - 0.5) * 0.9 + (worn > 0.93 ? 0.6 : worn < 0.07 ? -0.6 : 0);
}

/** A brass corner, (dx, dy) in from its point; null outside it. */
function corner(dx: number, dy: number): Point {
  if (dx + dy > 15 || (dx > 5 && dy > 5)) return null;
  const rim = dx + dy === 15 || (dx === 5 && dy > 5) || (dy === 5 && dx > 5) || (dx === 5 && dy === 5);
  if (rim) return [BRASS, 0.4];
  const stud = Math.hypot(dx - 4, dy - 4);
  if (stud < 1.2) return [BRASS, 5];
  if (stud < 2.2) return [BRASS, 1.4];
  return [BRASS, dx === 1 || dy === 1 ? 4.4 : 3 - (dx + dy) * 0.07];
}

/** Words pressed into the cover and gilded. */
function gilded(g: CanvasRenderingContext2D, s: string, cx: number, y: number, face: Face, { gilt, leather }: Skin): void {
  for (const [dx, dy, c] of [[0, -1, leather[0]], [1, 1, leather[4]], [0, 0, gilt[4]]] as const) {
    g.fillStyle = `rgb(${c.join(",")})`;
    let x = cx - (textWidth(s, face) >> 1) + dx;
    for (const ch of s) {
      const gl = glyph(ch, face);
      for (const [px, py] of gl.px) g.fillRect(x + px, y + dy + py, 1, 1);
      x += gl.w + 1;
    }
  }
}

/** Where a title may stand on a cover `w` wide: broken into lines that fit. */
export function titleLines(title: string, w: number): { L: string[]; face: Face } {
  const room = w - HINGE - 24;
  const L = wrapText(title, room);
  return L.every((l) => textWidth(l) <= room) ? { L, face: "body" } : { L: wrapText(title, room, "narrow"), face: "narrow" };
}

/** The front cover, its spine on the left: a gilt frame, a lozenge, its name
 *  and its mark on a sunken boss, brass at the corners and two clasps. */
export function frontCover(book: BookDef, skin: Skin, w: number, h: number, nine: HTMLImageElement | null = null): Picture {
  const { leather, gilt } = skin;
  const [cx, cy] = [HINGE + ((w - HINGE) >> 1), h >> 1];
  const seed = book.id.length * 7 + book.id.charCodeAt(0);
  const half = Math.min((w - HINGE) / 2 - 11, 62);
  const tall = Math.min(h / 2 - 48, half * 2.1);
  const { L, face } = titleLines(book.title, w);
  const art = surface(w, h, (x, y) => {
    const [r, b] = [w - 1 - x, h - 1 - y];
    if ((r === 0 && (y < 2 || b < 2)) || (r === 1 && (y === 0 || b === 0))) return null;
    if (x === 0 || r === 0 || y === 0 || b === 0) return [leather, 0];
    const brass = corner(r, Math.min(y, b)) ?? corner(x, Math.min(y, b));
    if (brass) return brass;
    for (const c of claspRows(h)) {
      const d = Math.abs(y - c);
      if (r > 12 || d > 4) continue;
      if (d === 4 || r === 12) return [BRASS, 0.5];
      return [BRASS, r > 7 && r < 10 && d < 2 ? 5 : r === 5 ? 1.2 : y < c - 1 ? 4.2 : 3 - d * 0.2];
    }
    let v = grain(x, y, w, h, seed);
    if (x === 1 || y === 1) v += 1;
    if (r === 1 || b === 1) v -= 1.2;
    if (x === HINGE - 2 || x === HINGE - 3) v -= 1.6;
    if (x === HINGE - 1) v += 0.7;
    // The frame: two gilt lines with a row of pin-pricks between.
    const f = Math.min(x - HINGE, r, y, b);
    const light = 0.9 - (x / w) * 0.5 - (y / h) * 0.6;
    if (f === 5) return [gilt, 3 + light];
    if (f === 9) return [gilt, 1.9 + light];
    if (f === 7 && (x + y) % 4 === 0) return [gilt, 2.4 + light];
    if (f === 6 || f === 10) v -= 0.8;
    if (book.locks) return [leather, v];
    // The boss.
    const d = Math.hypot(x - cx, y - cy);
    if (d < BOSS - 3) return [leather, 1.2 + (y - cy) / 26 + (d > BOSS - 5 && y < cy ? -0.7 : 0)];
    if (d < BOSS - 1.6) return [gilt, 1.6 + light];
    if (d < BOSS - 0.4) return [leather, 0.8];
    if (d < BOSS + 1.2) return [gilt, 3.6 + (x < cx && y < cy ? 0.9 : 0) + (x > cx && y > cy ? -1 : 0)];
    if (d < BOSS + 3) v -= 0.9;
    // The lozenge round it, and its shadow line inside.
    const z = Math.abs(x - cx) / half + Math.abs(y - cy) / tall;
    const line = 0.75 / half;
    if (Math.abs(z - 1) < line) return [gilt, 2.6 + light];
    if (Math.abs(z - 1 + 4 / half) < line) v -= 1.3;
    if (z < 1 - 4 / half) v += 0.25;
    // A star of dots at each point of it.
    for (const [px, py] of [[cx, cy - tall - 6], [cx, cy + tall + 6]]) {
      const m = Math.abs(x - px) + Math.abs(y - py);
      if (m === 2 || m === 0) return [gilt, 3.2 + light];
    }
    return [leather, v];
  });
  if (book.locks) {
    if (nine) lockedCover(art.g, nine, book.locks, cx, cy);
    return art.c;
  }
  L.forEach((l, i) => gilded(art.g, l, cx, Math.max(14, Math.round((cy - tall) / 2) - L.length * 5 + i * 10 + 3), face, skin));
  // The mark, twice its size on the shelf.
  const mark = sheet(15, 15);
  bookMark(mark.g, book.id, 7, 7, book.accent);
  art.g.imageSmoothingEnabled = false;
  art.g.drawImage(mark.c, cx - 14, cy - 14, 30, 30);
  return art.c;
}

/** On nine.png (ninePages): a small lock, whole and broken, and the plate. */
const SMALL = { y: 75, w: 11, h: 13 };
const PLATE = { x: 24, y: 75, w: 56, h: 18 };
/** The black book's: a name plate nobody can read any more, and three rows of three locks. */
function lockedCover(g: CanvasRenderingContext2D, nine: HTMLImageElement, locks: readonly boolean[], cx: number, cy: number): void {
  const { w, h, y } = SMALL;
  // Twice their size where there is room for it, like the marks of the other books.
  const n = cx > 80 ? 2 : 1;
  const [dx, dy] = [w * n + 9 * n, h * n + 11 * n];
  const top = cy - ((PLATE.h * n + 16 * n + dy * 3 - 11 * n) >> 1);
  g.imageSmoothingEnabled = false;
  g.drawImage(nine, PLATE.x, PLATE.y, PLATE.w, PLATE.h, cx - ((PLATE.w * n) >> 1), top, PLATE.w * n, PLATE.h * n);
  locks.forEach((broken, i) => {
    g.drawImage(nine, broken ? w : 0, y, w, h, cx - ((w * n) >> 1) + ((i % 3) - 1) * dx, top + (PLATE.h + 16) * n + Math.floor(i / 3) * dy, w * n, h * n);
  });
}

/** The inside of the front cover, its spine on the right: the leather turned
 *  over its edges, and a patterned paper where the pages will lie. */
export function insideCover(skin: Skin, w: number, h: number, page: { w: number; h: number; top: number }): Picture {
  const { leather, gilt } = skin;
  const { c, g } = sheet(w, h);
  g.drawImage(halfBoard(skin, w, h, page, 0, "left"), 0, 0);
  const lining = surface(page.w, page.h, (x, y) => {
    if (x === 0 || y === 0 || y === page.h - 1) return [leather, 0.4];
    const [px, py] = [(x + (Math.floor(y / 9) & 1) * 6) % 12, y % 9];
    const bud = Math.abs(px - 6) + Math.abs(py - 4);
    const v = 1.5 - Math.exp(-(page.w - 1 - x) / 9) * 1.5;
    return bud === 0 || bud === 2 ? [gilt, v] : [leather, v + 0.5];
  });
  g.drawImage(lining.c, w - page.w, page.top);
  return c;
}

/** The back of the book, `w` round it: raised bands, gilt lines. */
export function spine({ leather, gilt }: Skin, w: number, h: number): Picture {
  return surface(w, h, (x, y) => {
    const round = Math.sin(((x + 0.5) / w) * Math.PI);
    if (y === 0 || y === h - 1) return [leather, 0];
    for (const q of [0.06, 0.22, 0.5, 0.78, 0.94]) {
      const d = Math.abs(y - Math.round(h * q));
      if (d === 0) return [gilt, 1.4 + round * 2.4];
      if (d < 3) return [leather, 1.6 + round * 2.4 + (y < h * q ? 0.6 : -0.6)];
      if (d === 3) return [leather, 0.6 + round];
    }
    return [leather, 0.9 + round * 2.2 + (cloud(x / 5, y / 9, 5) - 0.5) * 0.7];
  }).c;
}

/** The leaves between the covers, seen from the fore edge. */
export const foreEdge = (w: number, h: number): Picture => surface(w, h, (x, y) => (y === 0 || y === h - 1 ? [PARCHMENT, 1] : [PARCHMENT, leafEdge(x, y)])).c;

/** One pixel of plain leather, for the thickness of a cover. */
export const boardEdge = ({ leather }: Skin, h: number): Picture => surface(1, h, (_x, y) => [leather, y === 0 || y === h - 1 ? 0 : 3.6]).c;

/** Half of the open book under its pages, mirrored for the left: the cover's
 *  edge with its gilt line and brass corners, then `n` leaves. The page itself
 *  goes on top, from `top` down. */
export function halfBoard({ leather, gilt }: Skin, w: number, h: number, page: { w: number; h: number; top: number }, n: number, side: "left" | "right"): Picture {
  const foot = page.top + page.h;
  return surface(w, h, (X, y) => {
    const x = side === "right" ? X : w - 1 - X;
    // Under the page: never seen.
    if (x < page.w && y >= page.top && y < foot) return [leather, 0];
    const [r, b] = [w - 1 - x, h - 1 - y];
    if ((r === 0 && (y < 2 || b < 2)) || (r === 1 && (y === 0 || b === 0))) return null;
    // The leaves under this one, a hair further out each.
    if (y >= page.top && y < foot && x >= page.w && x < page.w + n) return [PARCHMENT, leafEdge(x - page.w + 1, y)];
    if (y >= foot && y < foot + n && x < page.w + y - foot) return [PARCHMENT, leafEdge(y - foot + 1, x)];
    if (r === 0 || y === 0 || b === 0) return [leather, 0];
    const brass = corner(r, Math.min(y, b));
    if (brass) return brass;
    const e = Math.min(r, y, b);
    if (e === 2) return [gilt, 2.6 - (y / h) * 0.8 + (side === "left" ? 0.4 : 0)];
    return [leather, grain(X, y, w, h, 9) + (e === 1 ? 0.8 : 0) - (x < 3 ? 1.6 : 0) - (y >= foot || x >= page.w ? 0.6 : 0)];
  }).c;
}

/** The end of the ribbon that hangs out under the spine. */
export const ribbonTail = (): Picture =>
  surface(5, 13, (x, y) => {
    const lean = y > 7 ? 1 : 0;
    const u = x - lean;
    if (u < 0 || u > 3 || (y > 10 && (u === 1 || u === 2)) || (y === 12 && u === 0)) return null;
    return [VELVET, y < 3 ? 1.2 : u === 0 ? 1 : u === 1 ? 3.6 : 2.6 - (y > 9 ? 0.6 : 0)];
  }).c;
