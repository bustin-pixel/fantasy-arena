// ============================================================================
// What the pictures of the rares' big moves have in common (kits/rares does the moves,
// engine/RareFx shows them; one file here for each of the nine).
//
//   • Danger on the floor: a patch of any shape in the bosses' red ring, with a fill
//     that has reached its edge when it goes off.
//   • What a move leaves behind for a while: `leave`, drawn on the floor or over everybody.
//   • What stands in the room with the units (thorns, hands, chains): `Standing`, drawn in
//     its turn, so that whoever is nearer stands before it.
//
// Everything is in whole sprite pixels, reads snapshots and changes nothing.
// ============================================================================
import type { BossMove, FloorMark, Unit, Vec2 } from "@/types";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { clamp01, css, dust, ease, grit, hash, inPixels, seedOf, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { disc, pixelLine } from "@/engine/pixels";

export { clamp01, css, disc, dust, ease, grit, hash, inPixels, MARK_DEPTH, pixelLine, seedOf, TAU };
export type { Ctx, Rgb };

/** A unit's middle to its feet, in the field's own measure. */
export const FEET = 26;
export const TICK = 50;
export const RED: Rgb = [228, 80, 46];
export const DARK = "rgba(28,8,8,0.75)";
export const FLOOR_DUST: Rgb = [139, 124, 104];

export interface Room {
  x0: number;
  y0: number;
  x1: number;
}
/** All a look needs to draw one frame. */
export interface Scene {
  ctx: Ctx;
  k: number;
  units: readonly Unit[];
  /** The part of the next tick that is over. */
  frac: number;
  /** Sprite pixels to one unit of the field. */
  ratio: number;
  room: Room;
  /** Seconds of the fight. */
  clock: number;
  /** It is decided: nothing ticks any more, and what held somebody lets go. */
  over: boolean;
}
/** With the units, in its turn: `y` is where its feet are. */
export interface Standing {
  y: number;
  draw: () => void;
}
export type Pose = [clip: string, frame: number];
export interface RareLook {
  /** Which picture of its own it is in, `t` ticks into a move. */
  clip(mv: BossMove, u: Unit): Pose;
  /** Off the floor, in field units (less than nothing: down in something). */
  lift?(mv: BossMove, t: number, ratio: number): number;
  /** The way it looks in this one, if not where the move goes (index into `DIRS`). */
  faces?(mv: BossMove): number | null;
  /** What it is down in, column by column from its middle: so many sprite pixels over the
   *  floor nothing lower of it is seen. */
  rim?(mv: BossMove): readonly number[] | undefined;
  /** Once a frame: has something happened since? */
  watch?(u: Unit, mv: BossMove | undefined, on: Watch): void;
  /** Under everybody. `mv` only while it lives. */
  ground?(s: Scene, u: Unit, mv: BossMove | undefined, t: number, marks: readonly FloorMark[]): void;
  standing?(s: Scene, u: Unit, mv: BossMove | undefined, t: number): Standing[];
  /** Over everybody. */
  over?(s: Scene, u: Unit, mv: BossMove | undefined, t: number): void;
}

// --- what has happened -------------------------------------------------------------

export interface Left {
  pos: Vec2;
  /** Seconds. */
  lasts: number;
  ground?: (c: Ctx, sec: number, fade: number) => void;
  over?: (c: Ctx, sec: number, fade: number) => void;
  /** Among the units: `dy` in front of the spot, in field units. */
  stand?: readonly { dy: number; draw: (c: Ctx, sec: number, fade: number) => void }[];
}
export interface Watch {
  units: readonly Unit[];
  over: boolean;
  ratio: number;
  seed: number;
  /** `then` the moment `is` becomes true (not for what was so already when we came in). */
  once(key: string, is: boolean, then: () => void): void;
  /** `then` the moment `is` is over. */
  ends(key: string, is: boolean, then: () => void): void;
  /** At somebody's feet. `fade`, which the drawing gets, runs out over the last third. */
  leave(pos: Vec2, lasts: number, how: Omit<Left, "pos" | "lasts">): void;
  shake(px: number): void;
}

// --- where things are ----------------------------------------------------------------

/** From `a` to `b` in sprite pixels. */
export const offset = (a: Vec2, b: Vec2, ratio: number): Vec2 => ({ x: (b.x - a.x) * ratio, y: (b.y - a.y) * ratio });
/** Draw with somebody's feet in the middle. */
export const atFeet = (s: Scene, p: Vec2, draw: (c: Ctx) => void): void => inPixels(s.ctx, { x: p.x, y: p.y + FEET }, s.k, draw);
/** A spot on a body by the way it faces, in sprite pixels from its feet: so far to its
 *  left, in front of it, over the floor. */
export function onBody(dir: number, side: number, front: number, high: number): Vec2 {
  const [s, q] = [Math.sin((dir * Math.PI) / 4), Math.cos((dir * Math.PI) / 4)];
  return { x: Math.round(side * q + front * s), y: Math.round(-high - 0.5 * (side * s - front * q)) };
}
/** Two or more frames in turn, `each` ticks apiece. */
export const turn = (t: number, each: number, first: number, n: number): number => first + (Math.floor(t / each) % n);
/** How long it takes until the picture may change for good: a value that goes 0..1 in steps. */
export const steps = (v: number, n: number): number => Math.floor(clamp01(v) * n) / n;
export const mix = (a: Rgb, b: Rgb, p: number): Rgb => [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p, a[2] + (b[2] - a[2]) * p].map(Math.round) as unknown as Rgb;

// --- danger on the floor -----------------------------------------------------------------

/** One row of a patch of floor, `v` from its spot on the floor itself (not as it is seen):
 *  from where to where it goes, with `grow` more all round, and only the first `p` of it. */
export type Shape = (v: number, grow: number, p: number) => readonly [number, number] | null;

/** Narrow `[lo, hi]` to a <= k*x <= b. */
function cut(row: [number, number], k: number, a: number, b: number): void {
  if (Math.abs(k) < 1e-4) {
    if (a > 0 || b < 0) row[0] = Infinity;
    return;
  }
  row[0] = Math.max(row[0], Math.min(a / k, b / k));
  row[1] = Math.min(row[1], Math.max(a / k, b / k));
}
export const round = (r: number): Shape => (v, grow, p) => {
  const h = (r * p + grow) ** 2 - v * v;
  return h > 0 ? [-Math.sqrt(h), Math.sqrt(h)] : null;
};
/** From here to `to` (sprite pixels, as it is seen), `r` to either side. */
export function lane(to: Vec2, r: number): Shape {
  const L = Math.max(1, Math.hypot(to.x, to.y / MARK_DEPTH));
  const [ux, uv] = [to.x / L, to.y / MARK_DEPTH / L];
  return (v, grow, p) => {
    const R = r + grow;
    const e = L * p;
    let [lo, hi] = [Infinity, -Infinity];
    for (const d of [0, e]) {
      const h = R * R - (v - uv * d) ** 2;
      if (h <= 0) continue;
      lo = Math.min(lo, ux * d - Math.sqrt(h));
      hi = Math.max(hi, ux * d + Math.sqrt(h));
    }
    const row: [number, number] = [-1e5, 1e5];
    cut(row, uv, v * ux - R, v * ux + R);
    cut(row, ux, -v * uv, e - v * uv);
    if (row[0] < row[1]) [lo, hi] = [Math.min(lo, row[0]), Math.max(hi, row[1])];
    return lo < hi ? [lo, hi] : null;
  };
}
/** A slice: `half` to either side of `way`, less than a quarter turn. */
export const slice = (r: number, way: number, half: number): Shape => {
  const [a, b] = [way - half, way + half];
  return (v, grow, p) => {
    const h = (r * p + grow) ** 2 - v * v;
    if (h <= 0) return null;
    const row: [number, number] = [-Math.sqrt(h), Math.sqrt(h)];
    cut(row, -Math.sin(a), -grow - Math.cos(a) * v, 1e6);
    cut(row, Math.sin(b), -grow + Math.cos(b) * v, 1e6);
    return row[0] < row[1] ? row : null;
  };
};

/** A patch in one colour. */
export function patch(c: Ctx, shape: Shape, [up, down]: readonly [number, number], ink: string): void {
  c.fillStyle = ink;
  for (let y = -Math.ceil(up); y <= Math.ceil(down); y++) {
    const r = shape((y + 0.5) / MARK_DEPTH, 0, 1);
    if (r) c.fillRect(Math.round(r[0]), y, Math.round(r[1]) - Math.round(r[0]), 1);
  }
}
/** Is a spot, so many sprite pixels from `from`, still on the floor of the room? */
export const inside = (s: Scene, from: Vec2) => (x: number, y: number): boolean => {
  const fx = from.x + x / s.ratio;
  const fy = from.y + y / s.ratio + FEET;
  return fx > Math.min(4, s.room.x0) && fx < Math.max(476, s.room.x1) && fy > s.room.y0;
};
/** A patch that is about to be hit: the bosses' red ring round it, and a fill that gets to
 *  the edge when it goes off. `up`, `down`: how far it goes from its spot (sprite px). */
export function danger(c: Ctx, shape: Shape, [up, down]: readonly [number, number], p: number, alpha: number, ink: string): void {
  if (alpha <= 0) return;
  const was = c.globalAlpha;
  c.globalAlpha = was * alpha;
  const row = (y: number, [a, b]: readonly [number, number], color: string) => {
    const x = Math.round(a);
    c.fillStyle = color;
    c.fillRect(x, y, Math.round(b) - x, 1);
  };
  for (let y = -Math.ceil(up) - 2; y <= Math.ceil(down) + 2; y++) {
    const v = (y + 0.5) / MARK_DEPTH;
    const out = shape(v, 1.5, 1);
    if (!out) continue;
    const red = shape(v, 0, 1);
    const inner = shape(v, -2.2, 1);
    if (red) row(y, red, `rgba(${ink},0.13)`);
    const filled = p > 0 ? shape(v, 0, p) : null;
    if (filled) row(y, filled, `rgba(${ink},0.2)`);
    if (!red) row(y, out, DARK);
    else {
      row(y, [out[0], red[0]], DARK);
      row(y, [red[1], out[1]], DARK);
      if (!inner) row(y, red, "#e4502e");
      else {
        row(y, [red[0], inner[0]], "#e4502e");
        row(y, [inner[1], red[1]], "#e4502e");
      }
    }
  }
  c.globalAlpha = was;
}
/** The same for a round mark of the fight. */
export function roundMark(c: Ctx, m: FloorMark, s: Scene, ink: string): number {
  const p = clamp01((m.t + s.frac) / m.at);
  const R = m.r * s.ratio;
  danger(c, round(R), [R * MARK_DEPTH, R * MARK_DEPTH], p, clamp01((m.t + s.frac) / 3), ink);
  return p;
}
export function laneMark(c: Ctx, m: FloorMark, s: Scene, ink: string): number {
  const p = clamp01((m.t + s.frac) / m.at);
  const to = offset(m.pos, m.to!, s.ratio);
  const r = m.r * s.ratio;
  danger(c, lane(to, r), [Math.max(0, -to.y) + r, Math.max(0, to.y) + r], p, clamp01((m.t + s.frac) / 3), ink);
  return p;
}

/** A ring on the floor in broken pixels: `gone` 0..1 of it is missing. */
export function ring(c: Ctx, r: number, ink: Rgb, gone: number, seed: number, thick = 1, keep?: (x: number, y: number) => boolean): void {
  const n = Math.max(12, Math.round((r * 5) / thick));
  c.fillStyle = css(ink);
  for (let i = 0; i < n; i++) {
    if (hash(seed + i * 1.7) < gone) continue;
    const a = (i / n) * TAU;
    const [x, y] = [Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * MARK_DEPTH)];
    if (!keep || keep(x, y)) c.fillRect(x, y, thick, thick);
  }
}
/** Claws that close round somebody it is after: `p` 0 (open) to 1. */
export function closing(c: Ctx, p: number, alpha: number, ink: Rgb = RED): void {
  c.globalAlpha = alpha;
  disc(c, 0, 0, 22, 22 * MARK_DEPTH * 0.7, `rgba(${ink},0.16)`);
  const R = 52 - 28 * ease(p);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * TAU + TAU / 8 + p * 0.8;
    const pts = [-0.32, -0.16, 0, 0.16, 0.32].map((d) => [Math.cos(a + d) * R, Math.sin(a + d) * R * 0.62] as [number, number]);
    c.fillStyle = "rgba(28,8,8,0.8)";
    pixelLine(c, pts.map(([x, y]) => [x - 1, y - 1]), 4, true);
    c.fillStyle = css(ink);
    pixelLine(c, pts, 2, true);
  }
  c.globalAlpha = 1;
}
/** How much of its time is over, as a ring that runs full from the top. */
export function timeRing(c: Ctx, r: number, p: number, ink: Rgb, flat = 0.42): void {
  const n = Math.round(r * 4.4);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU - TAU / 4;
    const [x, y] = [Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * flat)];
    const on = i / n <= p;
    c.fillStyle = on ? css(ink) : "rgba(12,8,14,0.55)";
    c.fillRect(x - 1, y - 1, 3, on ? 3 : 2);
  }
}
/** A band of links round somebody, `y` over his feet: the half behind him, or in front. */
export function links(c: Ctx, y: number, rx: number, ry: number, inks: readonly [string, string, string], front: boolean, n = 14): void {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU;
    if (Math.sin(a) >= 0 !== front) continue;
    const [px, py] = [Math.round(Math.cos(a) * rx), Math.round(y + Math.sin(a) * ry)];
    c.fillStyle = inks[0];
    c.fillRect(px - 2, py - 2, i % 2 ? 5 : 4, i % 2 ? 4 : 5);
    c.fillStyle = inks[i % 2 ? 1 : 2];
    c.fillRect(px - 1, py - 1, i % 2 ? 3 : 2, i % 2 ? 2 : 3);
  }
}
/** A chain from `a` to `b`, `p` of it, hanging `sag` px in the middle. */
export function chain(c: Ctx, a: Vec2, b: Vec2, p: number, sag: number, inks: readonly [string, string, string]): void {
  const n = Math.max(1, Math.round(Math.hypot(b.x - a.x, b.y - a.y) / 5));
  const flat = Math.abs(b.x - a.x) > Math.abs(b.y - a.y);
  for (let i = 0; i <= n * p; i++) {
    const u = i / n;
    const [x, y] = [Math.round(a.x + (b.x - a.x) * u), Math.round(a.y + (b.y - a.y) * u + sag * Math.sin(u * Math.PI))];
    const [w, h] = i % 2 ? [3, 3] : flat ? [6, 4] : [4, 6];
    c.fillStyle = inks[0];
    c.fillRect(x - (w >> 1) - 1, y - (h >> 1) - 1, w + 2, h + 2);
    c.fillStyle = inks[i % 2 ? 1 : 2];
    c.fillRect(x - (w >> 1), y - (h >> 1), w, h);
    if (i % 2) continue;
    c.fillStyle = inks[0];
    c.fillRect(x - (flat ? 1 : 0), y - (flat ? 0 : 1), flat ? 2 : 1, flat ? 1 : 2);
  }
}
/** Little plus signs that rise: it does somebody good. */
export function mending(c: Ctx, sec: number, seed: number, wide: number, tall: number, ink = "#8fd95e", n = 8): void {
  for (let i = 0; i < n; i++) {
    const q = (sec - 0.05 * i) / 0.55;
    if (q <= 0 || q >= 1) continue;
    const x = Math.round((hash(seed + i * 3.3) - 0.5) * wide);
    const y = Math.round(-14 - tall * hash(seed + i * 5.1) - 20 * q);
    c.globalAlpha = Math.sin(q * Math.PI);
    c.fillStyle = ink;
    c.fillRect(x - 2, y, 5, 1);
    c.fillRect(x, y - 2, 1, 5);
  }
  c.globalAlpha = 1;
}

// --- little pictures -------------------------------------------------------------------------

/** A picture out of letters, with a dark line round it. Kept by whoever asks for it. */
export function stamp(rows: readonly string[], inks: Readonly<Record<string, string>>, line: string | null = "#0d0a0e"): HTMLCanvasElement {
  const cv = document.createElement("canvas");
  cv.width = Math.max(...rows.map((r) => r.length)) + 2;
  cv.height = rows.length + 2;
  const c = cv.getContext("2d")!;
  const each = (put: (x: number, y: number, ch: string) => void) => rows.forEach((r, y) => [...r].forEach((ch, x) => ch !== "." && put(x + 1, y + 1, ch)));
  if (line) {
    c.fillStyle = line;
    each((x, y) => {
      c.fillRect(x - 1, y, 3, 1);
      c.fillRect(x, y - 1, 1, 3);
    });
  }
  each((x, y, ch) => {
    c.fillStyle = inks[ch];
    c.fillRect(x, y, 1, 1);
  });
  return cv;
}
/** Once made, kept. */
export function kept<K, V>(make: (k: K) => V): (k: K) => V {
  const all = new Map<K, V>();
  return (k) => {
    let v = all.get(k);
    if (v === undefined) all.set(k, (v = make(k)));
    return v;
  };
}

// --- blows ------------------------------------------------------------------------------------

/** Cracks out from the middle (points in parts of the radius), the same for the same seed. */
export function cracks(seed: number, n = 9): [number, number][][] {
  return Array.from({ length: n }, (_, i) => {
    const a = (i / n) * TAU + (hash(seed + i) - 0.5) * 0.4;
    const far = 0.5 + 0.4 * hash(seed + i * 3.1);
    const line: [number, number][] = [];
    for (let d = 0.12; d < far; d += 0.1) {
      const b = a + (hash(seed + i * 7 + d * 91) - 0.5) * 0.34;
      line.push([Math.cos(b) * d, Math.sin(b) * d * MARK_DEPTH]);
    }
    return line;
  });
}
/** …and drawn, `grown` 0..1 of them. */
export function drawCracks(c: Ctx, lines: readonly [number, number][][], R: number, grown: number, alpha: number, ink = "#0a0709", edge = "#77707c"): void {
  c.globalAlpha = alpha;
  for (const l of lines) {
    const pts = l.slice(0, Math.max(2, Math.ceil(l.length * grown))).map(([x, y]) => [x * R, y * R] as [number, number]);
    c.fillStyle = edge;
    pixelLine(c, pts.map(([x, y]) => [x, y + 2]), 1);
    c.fillStyle = ink;
    pixelLine(c, pts, 2);
  }
  c.globalAlpha = 1;
}
/** Dust that rolls out over the floor. */
export function wave(c: Ctx, sec: number, R: number, size: number, n: number, lasts: number, inks: readonly string[], seed = 0): void {
  const q = sec / lasts;
  if (q < 0 || q >= 1) return;
  const d = R * (0.25 + 0.75 * (1 - (1 - q) ** 2));
  const s = size * (1 - q * 0.65);
  c.globalAlpha = q < 0.6 ? 0.9 : 0.55;
  for (let i = 0; i < n; i++) {
    const [u, v] = [hash(seed + i * 1.3), hash(seed + 500 + i * 2.7)];
    const an = ((i + u) / n) * TAU;
    const out = d * (1 - 0.34 * v * v);
    const w = s * (0.35 + 0.85 * u * (1 - 0.4 * v));
    disc(c, Math.cos(an) * out, Math.sin(an) * out * MARK_DEPTH - w * 0.6, w, w * 0.62, inks[Math.floor(v * inks.length)]);
  }
  c.globalAlpha = 1;
}
export const DUSTS = ["#8b7c68", "#6f6253", "#a39581"];
export const STONES: Rgb[] = [[141, 132, 120], [95, 87, 79], [176, 166, 150]];
/** Something heavy came down here: cracks, dust, stones. */
export function crash(on: Watch, pos: Vec2, r: number, o: { stones?: number; shake?: number; inks?: readonly string[]; bits?: Rgb[]; lasts?: number } = {}): void {
  const R = r * on.ratio;
  const seed = on.seed + pos.x;
  const lines = cracks(seed);
  on.leave(pos, o.lasts ?? 3, {
    ground: (c, s, fade) => {
      c.globalAlpha = 0.28 * fade;
      disc(c, 0, 0, R * 0.42, R * 0.42 * MARK_DEPTH, "#0b0709");
      drawCracks(c, lines, R, clamp01(s / 0.12), 0.85 * fade);
    },
    over: (c, s) => {
      wave(c, s, R, 10, Math.round(R * 0.5), 0.55, o.inks ?? DUSTS, seed);
      grit(c, s * 1000, { at: 0, n: o.stones ?? 18, colors: o.bits ?? STONES, vx: R * 1.3, vy: 120, seed, spread: R * 0.3 });
    },
  });
  if (o.shake) on.shake(o.shake);
}
