// ============================================================================
// The book in motion. It is looked at straight on and only ever turns about
// upright lines, so everything that moves (a cover, a bending leaf, the closed
// book on its way up from the shelf) is an outline seen from above, stood up as
// a sheet. A sheet is drawn one column of whole art pixels at a time, each
// column nearer or further away and lit by the way it faces.
//
// Lengths are art pixels: x along the spread from the spine, z towards us.
// ============================================================================

import type { Picture } from "./bookArt";
import { weave } from "./bookArt";

/** How far off we stand: nearer bends a turning page more. */
const EYE = 620;
/** Where the light comes from, seen from above: over our left shoulder. */
const LAMP = { x: -0.42, z: 0.907 };

export interface Sheet {
  /** The outline from above, and how far along the picture each point is. */
  x: number[];
  z: number[];
  u: number[];
  /** Seen where it runs left to right, and where it has turned over. */
  front: Picture | null;
  back: Picture | null;
  /** Rows of the picture above the middle of the book. */
  up: number;
  /** Lifts it over another sheet at the same height. */
  over?: number;
  /** A gleam passing over it: which column of the picture, and how bright. */
  gleam?: { at: number; k: number };
}
export interface View {
  /** Where the spine's middle stands on the canvas. */
  cx: number;
  cy: number;
  /** Size across and up: 1 at rest. */
  sx: number;
  sy: number;
}
export const AT_REST = (cx: number, cy: number): View => ({ cx, cy, sx: 1, sy: 1 });

interface Column {
  X: number;
  z: number;
  picture: Picture;
  u: number;
  shade: number;
  gleam: number;
  up: number;
  grow: number;
}

const HALF_PI = Math.PI / 2;
const clamp = (v: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));

/** Every visible column of `sheets`, the furthest first. */
function columns(sheets: readonly Sheet[], { cx, sx }: View): Column[] {
  const out: Column[] = [];
  for (const s of sheets) {
    for (let i = 1; i < s.x.length; i++) {
      const at = (j: number) => cx + sx * s.x[j] * (EYE / (EYE - s.z[j]));
      const [X0, X1] = [at(i - 1), at(i)];
      const picture = X1 > X0 ? s.front : s.back;
      if (!picture || X1 === X0) continue;
      // How squarely this stretch faces the lamp, against a page lying flat.
      const [dx, dz] = [s.x[i] - s.x[i - 1], s.z[i] - s.z[i - 1]];
      const long = Math.hypot(dx, dz) || 1;
      const face = X1 > X0 ? 1 : -1;
      const lit = ((-dz * LAMP.x + dx * LAMP.z) / long) * face;
      const shade = (LAMP.z - lit) * 0.62;
      const [from, to] = [Math.min(X0, X1), Math.max(X0, X1)];
      for (let X = Math.ceil(from - 0.5); X < to - 0.5; X++) {
        const t = (X + 0.5 - X0) / (X1 - X0);
        const along = s.u[i - 1] + (s.u[i] - s.u[i - 1]) * t;
        const z = s.z[i - 1] + dz * t;
        const u = clamp(Math.floor(face > 0 ? along : picture.width - along - 1e-6), 0, picture.width - 1);
        const gleam = s.gleam && face > 0 ? s.gleam.k * clamp(1 - Math.abs(along - s.gleam.at) / 9) : 0;
        out.push({ X, z: z + (s.over ?? 0), picture, u, shade, gleam, up: s.up, grow: EYE / (EYE - z) });
      }
    }
  }
  return out.sort((a, b) => a.z - b.z || a.X - b.X);
}

/** Light and shade come in steps, neighbours sharing the ones between. */
const step = (v: number, X: number) => Math.floor(v * 16 + (X & 1 ? 0.75 : 0.25)) / 16;

export function drawSheets(g: CanvasRenderingContext2D, sheets: readonly Sheet[], view: View): void {
  g.imageSmoothingEnabled = false;
  for (const c of columns(sheets, view)) {
    const k = c.grow * view.sy;
    const y0 = Math.round(view.cy - c.up * k);
    const y1 = Math.round(view.cy + (c.picture.height - c.up) * k);
    g.drawImage(c.picture, c.u, 0, 1, c.picture.height, c.X, y0, 1, y1 - y0);
    const dark = step(clamp(c.shade, 0, 0.75), c.X);
    if (dark > 0) {
      g.fillStyle = `rgba(16,8,6,${dark})`;
      g.fillRect(c.X, y0, 1, y1 - y0);
    }
    const bright = step(clamp(-c.shade * 0.5 + c.gleam, 0, 0.5), c.X);
    if (bright > 0) {
      g.fillStyle = `rgba(255,236,190,${bright})`;
      g.fillRect(c.X, y0, 1, y1 - y0);
    }
  }
}

/** What `sheets` keep the lamp off: the pages between columns `x0` and `x1`
 *  under them, from row `y` down. */
export function castShadows(g: CanvasRenderingContext2D, sheets: readonly Sheet[], cx: number, x0: number, x1: number, y: number, h: number): void {
  const dark = new Float32Array(Math.max(0, x1 - x0));
  for (const s of sheets) {
    const at = (i: number) => cx + s.x[i] + s.z[i] * 0.46;
    for (let i = 1; i < s.x.length; i++) {
      const z = (s.z[i] + s.z[i - 1]) / 2;
      if (z < 0.6) continue;
      const k = 0.5 * clamp(1 - z / 150, 0.2) * clamp(z / 8);
      const [from, to] = [Math.min(at(i - 1), at(i)), Math.max(at(i - 1), at(i))];
      for (let X = Math.max(x0, Math.floor(from)); X < Math.min(x1, Math.ceil(to)); X++) dark[X - x0] = Math.max(dark[X - x0], k);
    }
  }
  dark.forEach((k, i) => {
    // Soft at its ends.
    const soft = (k * 2 + (dark[i - 3] ?? k) + (dark[i + 3] ?? k)) / 4;
    const a = step(soft, x0 + i);
    if (a <= 0) return;
    g.fillStyle = `rgba(16,8,6,${a})`;
    g.fillRect(x0 + i, y, 1, h);
  });
}

// --- the things that move ---------------------------------------------------------

const ease = (t: number) => t * t * (3 - 2 * t);
const BENDS = 40;

export interface LeafArt {
  /** The right-hand page it shows before the turn, the left-hand one after. */
  front: Picture;
  back: Picture;
  up: number;
}
/** A leaf `t` of the way over from right to left (0 to 1): the free edge goes
 *  first and the rest follows it round, so it bends the way paper does. */
export function turningLeaf(art: LeafArt, w: number, t: number, over = 0): Sheet {
  const tip = Math.PI * ease(clamp(t * 1.32));
  const root = Math.PI * ease(clamp(t * 1.32 - 0.32));
  const s: Sheet = { x: [0], z: [0], u: [0], front: art.front, back: art.back, up: art.up, over };
  const len = w / BENDS;
  for (let i = 1; i <= BENDS; i++) {
    const a = root + (tip - root) * Math.pow((i - 0.5) / BENDS, 1.2);
    s.x.push(s.x[i - 1] + Math.cos(a) * len);
    s.z.push(Math.max(0, s.z[i - 1] + Math.sin(a) * len));
    s.u.push(i * len);
  }
  return s;
}

/** Thickness of a cover. */
const BOARD = 3;
export interface CoverArt {
  outside: Picture;
  inside: Picture;
  edge: Picture;
  up: number;
}
/** The front cover swung `t` of the way open about the spine (0 to 1). */
export function swingingCover(art: CoverArt, w: number, t: number, gleam?: Sheet["gleam"]): Sheet[] {
  const a = Math.PI * t;
  const [c, s] = [Math.cos(a), Math.sin(a)];
  // The inner face turns about the top of the pages; the outer lies BOARD over it.
  const inner = (u: number) => [u * c, 0.5 + u * s] as const;
  const outer = (u: number) => [u * c - s * BOARD, 0.5 + u * s + c * BOARD] as const;
  const line = (p: readonly (readonly [number, number])[], u: number[]) => ({ x: p.map((q) => q[0]), z: p.map((q) => Math.max(q[1], -2)), u, up: art.up });
  return [
    { ...line([outer(0), outer(w)], [0, w]), front: art.outside, back: null, gleam },
    { ...line([inner(0), inner(w)], [0, w]), front: null, back: art.inside },
    { ...line([outer(w), inner(w)], [0, 1]), front: art.edge, back: art.edge },
  ];
}

export interface ShutArt extends CoverArt {
  spine: Picture;
  leaves: Picture;
  /** Rows of the leaves above the middle. */
  leavesUp: number;
}
/** The shut book, turned `yaw` about its own middle: to the right shows us its
 *  spine. `w` across the cover, `pages` across the leaves in it. */
export function shutBook(art: ShutArt, w: number, pages: number, yaw: number, gleam?: Sheet["gleam"]): Sheet[] {
  const deep = art.spine.width;
  const [c, s] = [Math.cos(yaw), Math.sin(yaw)];
  const turn = (x: number, z: number) => [(x - w / 2) * c + z * s + w / 2, -(x - w / 2) * s + z * c] as const;
  const wall = (x0: number, z0: number, x1: number, z1: number, u: number, front: Picture, up = art.up): Sheet => {
    const [p, q] = [turn(x0, z0), turn(x1, z1)];
    return { x: [p[0], q[0]], z: [p[1], q[1]], u: [0, u], front, back: null, up };
  };
  const top = 0.5 + BOARD;
  return [
    wall(0, top - deep, 0, top, deep, art.spine),
    wall(pages, top - BOARD, pages, top - deep + BOARD, art.leaves.width, art.leaves, art.leavesUp),
    wall(w, top, w, top - BOARD, 1, art.edge),
    wall(w, top - deep + BOARD, w, top - deep, 1, art.edge),
    { ...wall(0, top, w, top, w, art.outside), gleam },
  ];
}

// --- the timing --------------------------------------------------------------------

/** Everything the opening does, in milliseconds from the tap. */
export const OPENING = {
  /** It comes up off the shelf, turning. */
  lift: [0, 470],
  /** The light runs over the gilding. */
  gleam: [330, 720],
  cover: [600, 1180],
  /** Two blank leaves go over after the cover. */
  fly: [[740, 1290], [850, 1420]],
  /** The title page has been read: over it goes, to the first page. */
  first: [1640, 2260],
} as const;
export const TURN_MS = 620;
export const CLOSING = { cover: [0, 360], drop: [300, 620] } as const;

export const during = (ms: number, [from, to]: readonly [number, number]): number => clamp((ms - from) / (to - from));
/** Off quickly, and a touch past the mark before it settles. */
export function settle(t: number): number {
  const u = t - 1;
  return 1 + 2.2 * u * u * u + 1.2 * u * u;
}
export const smooth = ease;
export const swing = (t: number): number => (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t));
/** The widest the closed book turns on its way up. */
export const SPIN = HALF_PI * 0.42;

// --- dust --------------------------------------------------------------------------

export interface Mote {
  x: number;
  y: number;
  dx: number;
  dy: number;
  from: number;
  life: number;
}
/** Dust shaken out of the pages along a line, the same every time. */
export function dust(n: number, x0: number, x1: number, y0: number, y1: number, from: number, seed: number): Mote[] {
  const r = (i: number) => {
    const v = Math.sin((i + seed) * 127.1) * 43758.5453;
    return v - Math.floor(v);
  };
  return Array.from({ length: n }, (_, i) => ({
    x: x0 + (x1 - x0) * r(i * 5 + 1),
    y: y0 + (y1 - y0) * r(i * 5 + 2),
    dx: (r(i * 5 + 3) - 0.5) * 46,
    dy: -10 - r(i * 5 + 4) * 26,
    from: from + r(i * 5 + 5) * 160,
    life: 420 + r(i * 7 + 6) * 420,
  }));
}
export function drawDust(g: CanvasRenderingContext2D, motes: readonly Mote[], ms: number): void {
  for (const m of motes) {
    const t = (ms - m.from) / m.life;
    if (t <= 0 || t >= 1) continue;
    const slow = 1 - (1 - t) * (1 - t);
    const [x, y] = [Math.round(m.x + m.dx * slow), Math.round(m.y + m.dy * slow)];
    if (t > 0.6 && weave(x, y) < t - 0.4) continue;
    g.fillStyle = t < 0.35 ? "#ffe9b0" : t < 0.7 ? "#c9a25a" : "#7a5e33";
    g.fillRect(x, y, 1, 1);
  }
}
