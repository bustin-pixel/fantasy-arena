// ============================================================================
// ForgeFx — what the Forge Golem's big moves look like (kits/forgeGolem does them,
// engine/BossFx shows them with everybody else's).
//
//   Furnace Breath  the cone that lights up on the floor before him, the fire that
//                   runs down it, and the floor it leaves burnt.
//   Molten Floor    vents that crack open, and the lava that stays. It goes black and
//                   hard when he falls.
//   Meltdown        he goes from red to white and the floor under him with him, and the
//                   bar over his head says how near he is. Then a ring of fire that runs
//                   out over the whole room; or steam, and no light left in him.
//
// All in whole sprite pixels. What does not move is painted once and kept.
// ============================================================================
import type { BossMove, FloorMark, MarkShape, Unit, Vec2 } from "@/types";
import type { PixelFrame } from "@/assets/imageSprites";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { canvas, clamp01, clump, ease, grit, hash, inPixels, seedOf, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import {
  BLAST_AT, BLAST_SPEED, BLAST_TICKS, BREATH_BLOWS, BREATH_ENDS, BREATH_FRONT, COOL_TICKS, HEAT_RISES, LAVA_R, VENTS_OPEN,
} from "@/engine/kits/forgeGolemBeats";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { disc, pixelLine } from "@/engine/pixels";
import { FIELD_HEIGHT } from "@/utils/constants";

const FEET = 26;
const TICK = 50;
/** Fire, from its edge to its heart. */
const FIRE = ["#7a1c10", "#d8431a", "#f8942c", "#ffd35c", "#fff6d8"] as const;
const SPARKS: Rgb[] = [[255, 211, 92], [248, 148, 44], [255, 246, 216]];
const LUMPS: Rgb[] = [[248, 148, 44], [216, 67, 26], [255, 211, 92]];
const SOOT = ["", "#221c1e", "#332a2b", "#463a39", "#5a4b48"] as const;
const STEAM = ["", "#8f9aa6", "#b4bec8", "#d3dbe2", "#eef3f6"] as const;

// --- which picture of his ---------------------------------------------------------

const turn = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);

export function forgeClip({ id, t }: BossMove): [clip: string, frame: number] {
  if (id === "furnace_breath") {
    if (t < BREATH_BLOWS - 2) return ["breath", t < 5 ? 0 : t < 10 ? 1 : turn(t, 2, 2, 2)];
    if (t < BREATH_BLOWS) return ["breath", 4];
    return ["breath", t < BREATH_ENDS ? turn(t, 2, 5, 2) : t < BREATH_ENDS + 5 ? 7 : 8];
  }
  if (id === "molten_floor") {
    const s = t - VENTS_OPEN;
    if (s < 0) return ["pound", t < 6 ? 0 : turn(t, 3, 1, 2)];
    return ["pound", s < 2 ? 3 : s < 8 ? turn(t, 2, 4, 2) : s < 11 ? 6 : 7];
  }
  if (id === "meltdown") return ["melt", t < 5 ? 0 : turn(t, 2, 1, 4)];
  if (id === "boils_over") {
    if (t < BLAST_AT) return ["boil", 0];
    if (t < BLAST_AT + 16) return ["boil", turn(t, 2, 1, 2)];
    if (t < BLAST_AT + 21) return ["boil", 3];
    return ["cool", sag(t - BLAST_AT - 21, BLAST_TICKS - BLAST_AT - 21)];
  }
  return ["cool", sag(t, COOL_TICKS)];
}
/** Sags, hangs there, and comes to himself. */
const sag = (t: number, all: number): number => (t < 5 ? 0 : t < all - 10 ? turn(t, 12, 1, 2) : t < all - 4 ? 3 : 4);

// --- the heat in him -----------------------------------------------------------------

/** How hot he is seen to be, 0 to 5: whole steps, so that he does not flicker. */
const HOTTEST = 5;
export function heatIn(u: Unit): number {
  const mv = u.bossMove;
  if (!mv || u.state === "dead") return 0;
  if (mv.id === "meltdown") return Math.max(mv.t < HEAT_RISES ? 0 : 1, Math.min(HOTTEST, Math.ceil(mv.heat! * HOTTEST)));
  if (mv.id === "boils_over") return Math.max(0, HOTTEST - Math.max(0, Math.floor((mv.t - BLAST_AT - 8) / 3)));
  return 0;
}
/** What iron looks like that hot, from its shadows to its edges. */
const GLOW: Rgb[] = [[70, 14, 12], [150, 30, 16], [222, 74, 24], [250, 152, 48], [255, 218, 120], [255, 250, 232]];
const KEEP = 80;
const heated = new Map<string, HTMLCanvasElement>();
const strips = new WeakMap<HTMLImageElement, number>();
let named = 0;

/** The same picture of him, `level` steps of the way from iron to white. */
export function inHeat(f: PixelFrame, level: number): PixelFrame {
  if (!strips.has(f.img)) strips.set(f.img, named++);
  const key = `${strips.get(f.img)}:${f.sx}:${level}`;
  let cv = heated.get(key);
  if (cv) heated.delete(key);
  else {
    const made = canvas(f.cell, f.cell);
    cv = made.cv;
    made.c.drawImage(f.img, f.sx, 0, f.cell, f.cell, 0, 0, f.cell, f.cell);
    const px = made.c.getImageData(0, 0, f.cell, f.cell);
    const d = px.data;
    const q = level / HOTTEST;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] === 0) continue;
      const light = (d[i] * 0.5 + d[i + 1] * 0.35 + d[i + 2] * 0.15) / 255;
      // (His lines and his outline stay: he keeps his shape.)
      if (light < 0.1) continue;
      const at = Math.min(GLOW.length - 1, light * 3.4 + q * 3.1 - 0.4);
      const [a, b] = [GLOW[Math.max(0, Math.floor(at))], GLOW[Math.max(0, Math.ceil(at))]];
      const by = Math.min(1, 0.25 + q * 0.75);
      // Few steps between two of them: it is drawn, not faded.
      const mid = Math.round((at - Math.floor(at)) * 2) / 2;
      for (let n = 0; n < 3; n++) d[i + n] = Math.max(d[i + n], Math.round(d[i + n] * (1 - by) + (a[n] + (b[n] - a[n]) * mid) * by));
    }
    made.c.putImageData(px, 0, 0);
    if (heated.size >= KEEP) heated.delete(heated.keys().next().value!);
  }
  heated.set(key, cv);
  return { ...f, img: cv as unknown as HTMLImageElement, sx: 0 };
}

/** The bar over his head: how near he is to going off. `cold`: frost is on him. */
export function drawHeatBar(c: Ctx, mv: BossMove, cold: boolean, w: number): void {
  const heat = clamp01(mv.heat!);
  const since = mv.t - (mv.hitAt ?? -99);
  // A blow jolts it.
  const x = -(w >> 1) + (since < 2 ? 1 : since < 4 ? -1 : 0);
  const h = 6;
  const near = heat > 0.75 && Math.floor(mv.t / 4) % 2 === 0;
  c.fillStyle = "#0d090b";
  c.fillRect(x - 2, -2, w + 4, h + 4);
  c.fillStyle = cold ? "#8fdcff" : near ? "#fff6d8" : "#8a5a3a";
  c.fillRect(x - 1, -1, w + 2, h + 2);
  c.fillStyle = "#1c1214";
  c.fillRect(x, 0, w, h);
  const full = Math.round(w * heat);
  for (let i = 0; i < full; i++) {
    const ink = FIRE[Math.min(4, 1 + Math.floor((i / w) * 4))];
    c.fillStyle = ink;
    c.fillRect(x + i, 0, 1, h);
  }
  // Lit along the top, dark along the foot; notches at each quarter.
  c.fillStyle = "rgba(255,255,255,0.4)";
  c.fillRect(x, 0, full, 1);
  c.fillStyle = "rgba(40,6,4,0.4)";
  c.fillRect(x, h - 2, full, 2);
  c.fillStyle = "#0d090b";
  for (let q = 1; q < 4; q++) c.fillRect(x + Math.round((w * q) / 4), 0, 1, 2);
  // A flame at the end it fills to.
  const fx = x + w + 1;
  disc(c, fx, 2, 5, 6, "#0d090b");
  disc(c, fx, 3, 4, 4, FIRE[1]);
  c.fillStyle = FIRE[1];
  c.fillRect(fx - 1, -3, 2, 4);
  disc(c, fx, 4, 2, 3, FIRE[near || heat > 0.5 ? 3 : 2]);
}

// --- a body of fire ---------------------------------------------------------------------------

/** Smooth noise, 128 by 128 and without a seam: made once, and only looked up. */
const N = 128;
let noise: Float32Array | null = null;
export function noises(): Float32Array {
  if (noise) return noise;
  noise = new Float32Array(N * N);
  const layer = (cells: number, seed: number, x: number, y: number) => {
    const [a, b] = [(x / N) * cells, (y / N) * cells];
    const [i, j] = [Math.floor(a), Math.floor(b)];
    const [u, v] = [ease(a - i), ease(b - j)];
    const at = (p: number, q: number) => hash((p % cells) * 12.9 + (q % cells) * 78.2 + seed);
    return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v;
  };
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) noise[y * N + x] = clamp01((layer(8, 1, x, y) * 0.62 + layer(20, 5, x, y) * 0.38 - 0.5) * 1.5 + 0.5);
  return noise;
}
/** A colour as one whole point of a picture's data (the lowest byte is its red). */
export const point = (r: number, g: number, b: number, a = 1): number => ((Math.round(a * 255) << 24) | (b << 16) | (g << 8) | r) >>> 0;
export const ofHex = (c: string): number => point(parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16));
const FIRES = FIRE.map(ofHex);
/** Where one colour of a fire ends and the next begins, by how hot it is there. */
const STEPS = [0.2, 0.32, 0.5, 0.7, 0.9];

/** A fire painted anew every so many moments, and shown again in between: it moves
 *  like drawn fire does, and costs a phone little. */
interface Blaze {
  cv: HTMLCanvasElement;
  c: Ctx;
  px: ImageData;
  all: Uint32Array;
  step: number;
}
const BEAT = 45;
const blazes = new Map<string, Blaze>();
/** `heat`: how hot it is at a point of a `w` by `h` picture; 0 and less is nothing. */
function blaze(key: string, w: number, h: number, ms: number, paint: (set: (i: number, heat: number) => void, ms: number) => void): HTMLCanvasElement {
  let b = blazes.get(key);
  if (!b || b.cv.width !== w || b.cv.height !== h) {
    const made = canvas(w, h);
    const px = made.c.createImageData(w, h);
    b = { ...made, px, all: new Uint32Array(px.data.buffer), step: -1 };
    if (blazes.size > 8) blazes.delete(blazes.keys().next().value!);
    blazes.set(key, b);
  }
  const step = Math.floor(ms / BEAT);
  if (step === b.step) return b.cv;
  b.step = step;
  const all = b.all.fill(0);
  paint((i, heat) => {
    if (heat < STEPS[0]) return;
    all[i] = FIRES[heat < STEPS[1] ? 0 : heat < STEPS[2] ? 1 : heat < STEPS[3] ? 2 : heat < STEPS[4] ? 3 : 4];
  }, step * BEAT);
  b.c.putImageData(b.px, 0, 0);
  return b.cv;
}
export const look = (n: Float32Array, x: number, y: number): number => n[((y & (N - 1)) << 7) | (x & (N - 1))];

// --- Furnace Breath -------------------------------------------------------------------------------

const EDGE = "#e4502e";
/** The floor of the room, on the field. */
interface Room {
  x0: number;
  y0: number;
  x1: number;
}
const inRoom = (p: Vec2, room: Room): boolean => p.x > room.x0 + 2 && p.x < room.x1 - 2 && p.y > room.y0 - FEET + 3 && p.y < FIELD_HEIGHT + 40;

interface Cone {
  key: string;
  /** Rows of it: from where, how wide, how far out from him (0 to 1) either end. */
  fill: HTMLCanvasElement;
  edge: HTMLCanvasElement;
  burnt: HTMLCanvasElement;
  /** Every point of it: where in the picture, how far out, which way round, how far off a wall. */
  spots: { at: Int32Array; far: Float32Array; side: Float32Array; wall: Float32Array };
  x: number;
  y: number;
}
const cones = new Map<string, Cone>();
const bend = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
function coneOf(m: MarkShape, ratio: number, room: Room): Cone {
  const key = [m.arc!.way.toFixed(3), Math.round(m.pos.x), Math.round(m.pos.y), ratio, Math.round(room.x0), Math.round(room.x1)].join("/");
  let w = cones.get(key);
  if (w) return w;
  const R = Math.ceil(m.r * ratio) + 2;
  const D = Math.ceil(R * MARK_DEPTH);
  const [W, H] = [R * 2 + 1, D * 2 + 1];
  const [fill, edge, burnt] = [0, 1, 2].map(() => {
    const made = canvas(W, H);
    const px = made.c.createImageData(W, H);
    return { ...made, px, all: new Uint32Array(px.data.buffer) };
  });
  // (A little smaller than it is: whoever has just stepped out of it stands clear.)
  const reach = (m.r - 13) * ratio;
  const { way, half } = m.arc!;
  // Which points are in it, a row at a time, and where the first and the last row are.
  const inside = new Uint8Array(W * H);
  const [at, far, side, wall]: number[][] = [[], [], [], []];
  const seed = Math.round(m.pos.x + m.pos.y);
  for (let v = 0; v < H; v++) {
    const y = v - D;
    if (!inRoom({ x: (room.x0 + room.x1) / 2, y: m.pos.y + y / ratio }, room)) continue;
    const deep = y / MARK_DEPTH;
    const wide = Math.floor(Math.sqrt(Math.max(0, reach * reach - deep * deep)));
    const from = Math.max(-wide, Math.ceil((room.x0 + 3 - m.pos.x) * ratio));
    const to = Math.min(wide, Math.floor((room.x1 - 3 - m.pos.x) * ratio));
    for (let x = from; x <= to; x++) {
      const d = Math.hypot(x, deep);
      const a = bend(Math.atan2(deep, x) - way);
      if (d < 2 || Math.abs(a) >= half - Math.min(0.4, (7 * ratio) / d)) continue;
      const i = v * W + x + R;
      inside[i] = 1;
      at.push(i);
      far.push(d);
      side.push(a);
      wall.push(ratio * Math.min(m.pos.x + x / ratio - room.x0, room.x1 - m.pos.x - x / ratio, m.pos.y + y / ratio - room.y0 + FEET));
    }
  }
  const [line, dark, soot, coal] = [ofHex(EDGE), point(28, 8, 8, 0.75), point(14, 8, 8, 0.34), point(14, 8, 8, 0.59)];
  const lit = ofHex(FIRE[2]);
  for (let n = 0; n < at.length; n++) {
    const i = at[n];
    fill.all[i] = lit;
    if (!(inside[i - 2] && inside[i + 2] && inside[i - W * 2] && inside[i + W * 2])) {
      edge.all[i] = line;
      for (const o of [i - 1, i + 1, i - W, i + W]) if (!inside[o]) edge.all[o] = dark;
      continue;
    }
    // Burnt: in tongues out from him, thinner the farther.
    const q = far[n] / R;
    const a = side[n] * 26 + seed;
    const k = Math.floor(a);
    const tongue = (hash(k) + (hash(k + 1) - hash(k)) * (a - k)) * 0.5;
    if (q > 0.1 && q < 0.5 + tongue) burnt.all[i] = q < 0.22 + tongue ? coal : soot;
  }
  for (const p of [fill, edge, burnt]) p.c.putImageData(p.px, 0, 0);
  w = { key, fill: fill.cv, edge: edge.cv, burnt: burnt.cv, spots: { at: Int32Array.from(at), far: Float32Array.from(far), side: Float32Array.from(side), wall: Float32Array.from(wall) }, x: -R, y: -D };
  if (cones.size > 5) cones.clear();
  cones.set(key, w);
  return w;
}

/** As it warns: it fills out from him, and is full when the fire comes. */
function drawCone(c: Ctx, w: Cone, m: MarkShape, t: number, ratio: number): void {
  const p = clamp01(t / BREATH_BLOWS);
  const pour = t >= BREATH_BLOWS;
  c.globalAlpha = 0.16 * clamp01(t / 3);
  c.drawImage(w.fill, w.x, w.y);
  c.save();
  c.beginPath();
  // (Whole pixels: rows, not an arc.)
  const R = m.r * ratio * (pour ? 1.1 : p);
  for (let y = -Math.round(R * MARK_DEPTH); y <= R * MARK_DEPTH; y++) {
    const half = Math.round(Math.sqrt(Math.max(0, R * R - (y / MARK_DEPTH) ** 2)));
    c.rect(-half, y, half * 2 + 1, 1);
  }
  c.clip();
  c.globalAlpha = 0.24;
  c.drawImage(w.fill, w.x, w.y);
  c.restore();
  c.globalAlpha = clamp01(t / 3);
  c.drawImage(w.edge, w.x, w.y);
  c.globalAlpha = 1;
}

/** Its mouth is so far out from his feet. */
const MOUTH = 40;
const POURS_MS = (BREATH_ENDS - BREATH_BLOWS) * TICK;
/** The last of it is out this long after the grate shuts. */
const DIES_MS = 480;
/** Fire that streams out along the floor: in long tongues, white at his grate and red
 *  at its far end. */
function drawBreath(c: Ctx, w: Cone, m: MarkShape, now: number, ratio: number): void {
  const n = noises();
  const { at, far, side, wall } = w.spots;
  const R = m.r * ratio;
  const cv = blaze("breath", w.fill.width, w.fill.height, now, (set, ms) => {
    const front = MOUTH + R * 1.25 * clamp01(ms / (BREATH_FRONT * TICK * 1.25));
    const gone = clamp01((ms - POURS_MS) / DIES_MS);
    const from = gone > 0 ? MOUTH + R * 1.1 * gone : 0;
    const run = ms * 0.3;
    for (let i = 0; i < at.length; i++) {
      const f = far[i];
      if (f < 12 || f > front) continue;
      const a = side[i] * 62;
      // Long tongues, and small ones across them.
      const v = look(n, f * 0.34 - run, a + 40) * 0.68 + look(n, f * 0.8 - run * 2.1, a * 2.3) * 0.32;
      if (f > front - v * 60 || f < from + (v - 0.4) * 70 * (gone > 0 ? 1 : 0)) continue;
      const q = f / R;
      const rim = Math.max(0, Math.abs(side[i]) / m.arc!.half - 0.62) * 1.5 + Math.max(0, q - 0.78) * 2.2;
      // (Against a wall it breaks up: no straight edge.)
      set(at[i], 1.3 - 0.85 * q - rim - gone * 0.35 + (v - 0.5) * 1.35 - Math.max(0, 18 - wall[i]) * 0.055);
    }
  });
  c.drawImage(cv, w.x, w.y);
}

/** What flies out of it over everybody's heads. */
function drawBreathSparks(c: Ctx, m: MarkShape, ms: number, ratio: number): void {
  const R = m.r * ratio;
  for (let i = 0; i < 34; i++) {
    const s = ms - hash(i + 40) * (BREATH_ENDS - BREATH_BLOWS) * TICK;
    const life = 420 + 300 * hash(i + 9);
    if (s < 0 || s > life) continue;
    const q = s / life;
    const way = m.arc!.way + (hash(i * 5) * 2 - 1) * m.arc!.half;
    const far = MOUTH + R * 0.8 * hash(i * 2.3) * ease(q * 1.6);
    c.fillStyle = q < 0.4 ? FIRE[4] : q < 0.75 ? FIRE[3] : FIRE[1];
    c.fillRect(Math.round(Math.cos(way) * far), Math.round(Math.sin(way) * far * MARK_DEPTH - 16 - 34 * q - 8 * Math.sin(s / 90 + i)), i % 3 ? 1 : 2, i % 3 ? 1 : 2);
  }
}

// --- the lava ------------------------------------------------------------------------------------------

const POOLS = 5;
const MOVES = 8;
/** How big it is as it opens. (Never quite as wide as it burns: whoever has stepped off it
 *  should be seen to stand on stone.) */
const OPENS = [0.38, 0.6, 0.78, 0.9];
/** Hot; then, when he is down: dull, duller, stone. */
type Crust = 0 | 1 | 2 | 3;
const LAVA: Record<Crust, readonly string[]> = {
  0: ["#17100f", "#3a1712", "#a82a12", "#ea6a1c", "#fbb03a", "#fff0b4"],
  1: ["#17100f", "#331613", "#6d1f12", "#b8421a", "#de7a28", "#f2ae4e"],
  2: ["#17100f", "#2b1816", "#3b1a15", "#5e2216", "#84321a", "#a84a20"],
  3: ["#17100f", "#241a19", "#2a1f1d", "#302422", "#382a27", "#40312d"],
};
const pools = new Map<string, HTMLCanvasElement>();
const LAVAS = [0, 1, 2, 3].map((c) => LAVA[c as Crust].map(ofHex));
function pool(kind: number, size: number, step: number, crust: Crust, ratio: number): HTMLCanvasElement {
  const key = [kind, size, step, crust, ratio].join("/");
  let cv = pools.get(key);
  if (cv) return cv;
  const R = Math.round(LAVA_R * ratio * OPENS[size]);
  const D = Math.round(R * MARK_DEPTH);
  const pad = 6;
  const made = canvas((R + pad) * 2 + 1, (D + pad) * 2 + 1);
  cv = made.cv;
  const px = made.c.createImageData(cv.width, cv.height);
  const all = new Uint32Array(px.data.buffer);
  const n = noises();
  const ph = (step / MOVES) * TAU;
  for (let y = -D - pad; y <= D + pad; y++) {
    for (let x = -R - pad; x <= R + pad; x++) {
      const a = Math.atan2(y / MARK_DEPTH, x);
      // Its shore: no two alike, and none a circle.
      const shore = 0.95 + 0.05 * Math.sin(a * 3 + kind * 2.1) + 0.045 * Math.sin(a * 7 + kind * 4.4);
      const q = Math.hypot(x, y / MARK_DEPTH) / (R * shore);
      const cracked = 1 + (4.5 / R) * (0.4 + look(n, a * 40 + 200, kind * 23) * 1.1);
      if (q > cracked) continue;
      let ink = 0;
      if (q > 1) ink = q > cracked - 1.6 / R ? 0 : 1;
      else {
        const m = look(n, x * 1.25 + Math.cos(ph) * 7 + kind * 37 + 200, y * 1.6 + Math.sin(ph) * 6 + kind * 53 + 200);
        // Skins of crust drift on it; between them it shows.
        const vein = Math.abs(m - 0.5);
        ink = q > 0.93 ? 2 : vein < 0.05 ? 5 : vein < 0.12 ? 4 : vein < 0.25 ? 3 : 2;
        if (q < 0.93 && q > 0.84) ink = Math.max(2, ink - 1);
      }
      // The broken edge at the back is lit from below, the one in front is not seen.
      if (ink === 1 && y < 0 && crust < 2 && q < 1 + 2 / R) ink = 2;
      all[(y + D + pad) * px.width + x + R + pad] = LAVAS[crust][ink];
    }
  }
  made.c.putImageData(px, 0, 0);
  pools.set(key, cv);
  return cv;
}

function drawPool(c: Ctx, p: { x: number; y: number; t: number }, i: number, frac: number, dead: number, ratio: number): void {
  const t = p.t + frac;
  const kind = Math.round(p.x * 3 + p.y) % POOLS;
  const size = Math.min(OPENS.length - 1, Math.floor(t / 2));
  const crust: Crust = dead < 0.5 ? 0 : dead < 1.3 ? 1 : dead < 2.3 ? 2 : 3;
  // It hardly moves: a step every third of a second, and no two at once.
  const step = crust === 3 ? 0 : Math.floor(t / 7 + kind * 1.7) % MOVES;
  const R = LAVA_R * ratio;
  if (crust < 2) disc(c, 0, 0, R * 1.24 * OPENS[size], R * 1.24 * OPENS[size] * MARK_DEPTH, crust ? "rgba(190,50,16,0.07)" : "rgba(236,92,24,0.13)");
  const cv = pool(kind, size, step, crust, ratio);
  c.drawImage(cv, -(cv.width >> 1), -(cv.height >> 1));
  if (crust > 0) return;
  // Bubbles swell and burst.
  for (let b = 0; b < 3; b++) {
    const all = 34 + b * 13;
    const s = (t + i * 11 + b * 17) % all;
    if (s > 11) continue;
    const n = Math.floor((t + i * 11 + b * 17) / all) + b * 9 + i * 31;
    const [x, y] = [(hash(n) - 0.5) * R * 1.15, (hash(n + 0.5) - 0.5) * R * 1.05 * MARK_DEPTH];
    const r = s < 8 ? 1 + s / 3.2 : 3.6;
    if (s < 8) {
      disc(c, x, y - r * 0.4, r + 1, r, LAVA[0][2]);
      disc(c, x, y - r * 0.4, r, r - 0.6, LAVA[0][4]);
      c.fillStyle = LAVA[0][5];
      c.fillRect(Math.round(x - r * 0.4), Math.round(y - r), 1, 1);
    } else disc(c, x, y, r + 1, r * 0.6, LAVA[0][5], 0.7);
  }
}

/** The floor cracks open: lines that run out from the middle, with the light coming up. */
export function drawVentMark(c: Ctx, m: FloorMark, frac: number, ratio: number): void {
  const p = clamp01((m.t + frac) / m.at);
  const seed = seedOf(m.key) + Math.round(m.pos.x);
  const R = m.r * ratio;
  for (const [ink, thick] of [["#17100f", 3], [p > 0.55 ? FIRE[2] : FIRE[1], 1]] as const) {
    if (thick === 1 && p < 0.25) continue;
    c.fillStyle = ink;
    for (let i = 0; i < 7; i++) {
      const pts: [number, number][] = [[0, 0]];
      let a = ((i + hash(seed + i)) / 7) * TAU;
      const n = 1 + Math.floor(p * 4.99);
      for (let s = 1; s <= n; s++) {
        a += (hash(seed + i * 5 + s) - 0.5) * 1.1;
        const d = (R * 0.94 * s) / 5;
        pts.push([Math.cos(a) * d, Math.sin(a) * d * MARK_DEPTH]);
      }
      pixelLine(c, pts.map(([x, y]) => [x - (thick >> 1), y - (thick >> 1)]), thick, true);
    }
  }
}

const SPOUT_MS = 520;
/** What it throws up as it opens. */
function drawSpout(c: Ctx, p: Vec2, ms: number, ratio: number): void {
  const R = LAVA_R * ratio;
  if (ms < SPOUT_MS) {
    const n = noises();
    const [W, H] = [Math.round(R * 1.5) | 1, Math.round(R * 2.9)];
    const cv = blaze(`spout${Math.round(p.x)},${Math.round(p.y)}`, W, H, ms, (set, t) => {
      const q = t / SPOUT_MS;
      // Up fast, and then it falls in on itself.
      const top = H * 0.95 * Math.sin(Math.min(1, 0.18 + q * 0.95) * Math.PI) ** 0.7;
      for (let y = 0; y < H; y++) {
        const up = H - 1 - y;
        const s = up / Math.max(top, 1);
        if (s > 1.15) continue;
        const wide = (W / 2) * (0.9 - 0.72 * s ** 0.6) * (1 - q * 0.35);
        const sway = (look(n, up * 0.5 - t * 0.12, p.x) - 0.5) * 16 * s;
        for (let x = 0; x < W; x++) {
          const dx = x - W / 2 + sway;
          // Its foot is round: it stands on a floor.
          if (up < 9 * (dx / (W * 0.4)) ** 2) continue;
          const v = look(n, x * 1.1 + p.x, y * 0.55 + t * 0.17);
          set(y * W + x, 1.25 - s * 0.7 - (dx / wide) ** 2 * 0.95 - q * 0.45 + (v - 0.5) * 1.15);
        }
      }
    });
    c.drawImage(cv, -(W >> 1), 9 - H);
  }
  grit(c, ms, { at: 0, n: 22, colors: LUMPS, vx: 74, vy: 170, seed: p.x, spread: R * 0.35, lie: 260 });
  grit(c, ms, { at: 0, n: 12, colors: [[58, 44, 42], [84, 66, 62]], vx: 90, vy: 130, seed: p.y, spread: R * 0.5, lie: 700 });
}

// --- Meltdown --------------------------------------------------------------------------------------------

/** The floor under him takes the heat. */
function drawGlow(c: Ctx, level: number): void {
  for (let i = 0; i < level; i++) disc(c, 0, 0, 46 + i * 11, (46 + i * 11) * 0.62, i > 2 ? "rgba(255,170,70,0.09)" : "rgba(232,74,20,0.1)");
}
/** Sparks go up off him: more of them the hotter. */
function drawRising(c: Ctx, ms: number, level: number): void {
  for (let i = 0; i < level * 7; i++) {
    const life = 700 + 500 * hash(i + 3);
    const at = ms + hash(i) * life;
    const q = (at % life) / life;
    const n = Math.floor(at / life) * 13 + i;
    c.fillStyle = q < 0.35 ? FIRE[4] : q < 0.7 ? FIRE[3] : FIRE[1];
    c.fillRect(Math.round((hash(n) - 0.5) * 118 + 5 * Math.sin(at / 130 + i)), Math.round(-20 - 90 * hash(n + 7) * 0.6 - 74 * q), i % 4 ? 1 : 2, i % 4 ? 2 : 3);
  }
}
/** A few puffs of white, up off his back. */
function drawSteam(c: Ctx, ms: number, how: number): void {
  for (let i = 0; i < Math.round(12 * how); i++) {
    const life = 900 + 500 * hash(i + 11);
    const at = ms - hash(i * 2.7) * 1100;
    if (at < 0) continue;
    const q = (at % life) / life;
    const n = Math.floor(at / life) * 7 + i;
    const cv = clump(q < 0.18 ? 4 : q < 0.5 ? 7 : q < 0.8 ? 9 : 6, n % 4, STEAM);
    c.globalAlpha = q < 0.6 ? 0.62 : 0.62 * (1 - (q - 0.6) / 0.4);
    c.drawImage(cv, Math.round((hash(n) - 0.5) * 100 + 10 * Math.sin(q * 3 + n) - cv.width / 2), Math.round(-58 - 34 * hash(n + 5) - 66 * q - cv.height / 2));
  }
  c.globalAlpha = 1;
}

/** The ring of fire, `ms` after he went off, over a floor that has walls. */
function drawRing(c: Ctx, from: Vec2, ms: number, ratio: number, room: Room): void {
  const n = noises();
  // As much of the floor as there is, from him.
  const [x0, x1] = [Math.ceil((room.x0 + 3 - from.x) * ratio), Math.floor((room.x1 - 3 - from.x) * ratio)];
  const [y0, y1] = [Math.ceil((room.y0 - FEET + 4 - from.y) * ratio), Math.floor((FIELD_HEIGHT + 30 - from.y) * ratio)];
  const [W, H] = [x1 - x0, y1 - y0];
  const cv = blaze("ring", W, H, ms, (set, t) => {
    const far = ((t / TICK) * BLAST_SPEED + 14) * ratio;
    const wide = 46 + Math.min(26, far * 0.12);
    for (let y = 0; y < H; y++) {
      const dy = (y + y0) / MARK_DEPTH;
      if (Math.abs(dy) > far) continue;
      // Against a wall it breaks up: no straight edge.
      const lost = Math.max(0, 16 - y) * 0.055;
      const out = Math.sqrt(far * far - dy * dy);
      const inner = Math.abs(dy) < far - wide ? Math.sqrt((far - wide) ** 2 - dy * dy) : 0;
      for (const side of [-1, 1]) {
        // (The two halves of a row; where the ring is whole they meet in the middle.)
        const [a, b] = side < 0 ? [-out, -inner] : [inner, out];
        for (let x = Math.max(0, Math.ceil(a - x0)); x < Math.min(W, b - x0); x++) {
          const dx = x + x0;
          const d = Math.sqrt(dx * dx + dy * dy);
          const back = (far - d) / wide;
          const v = look(n, dx * 0.62 - (dx / (d + 1)) * t * 0.12, dy * 0.62 - (dy / (d + 1)) * t * 0.12);
          // A bright front, ragged, and a tail that thins out behind it.
          set(y * W + x, (back < 0.16 ? 0.35 + back * 5 : 1.25 - back * 1.15) + (v - 0.5) * 1.25 - lost - Math.max(0, 7 - Math.min(x, W - 1 - x)) * 0.1);
        }
      }
    }
  });
  c.drawImage(cv, x0, y0);
}
const BALL_MS = 620;
/** Where he stood when it went: one ball of fire, and what it throws. */
function drawBall(c: Ctx, ms: number): void {
  if (ms < BALL_MS) {
    const n = noises();
    const [W, H] = [241, 221];
    const cv = blaze("ball", W, H, ms, (set, t) => {
      const q = t / BALL_MS;
      const r = 26 + 84 * (1 - (1 - q) ** 3);
      for (let y = 0; y < H; y++) {
        for (let x = 0; x < W; x++) {
          const [dx, dy] = [x - 120, (y - 112) * 1.18];
          const d = Math.sqrt(dx * dx + dy * dy) / r;
          if (d > 1.25) continue;
          const v = look(n, dx * (0.8 - q * 0.42) + 60, dy * (0.8 - q * 0.42) + t * 0.05);
          // It burns out from the middle.
          set(y * W + x, 1.55 - d * d * 1.0 - Math.max(0, q - 0.3) * (2.3 - d * 0.9) + (v - 0.5) * 1.2);
        }
      }
    });
    c.drawImage(cv, -120, -166);
  }
  for (let i = 0; i < 14; i++) {
    const s = (ms - 300 - i * 45) / 1300;
    if (s < 0 || s > 1) continue;
    const cv = clump(s < 0.2 ? 7 : s < 0.6 ? 11 : 9, i % 4, SOOT);
    c.globalAlpha = s < 0.5 ? 0.6 : 1.2 * (1 - s) * 1;
    const a = hash(i + 60) * TAU;
    c.drawImage(cv, Math.round(Math.cos(a) * (30 + 60 * hash(i)) - cv.width / 2), Math.round(-52 + Math.sin(a) * 34 - 60 * s - cv.height / 2));
  }
  c.globalAlpha = 1;
  grit(c, ms, { at: 0, y: -40, n: 40, colors: SPARKS, vx: 210, vy: 260, seed: 5, spread: 30, lie: 200 });
}

// --- all of it ------------------------------------------------------------------------------------------

interface After {
  kind: "cone" | "blast" | "spout";
  uid: string;
  pos: Vec2;
  mark?: MarkShape;
  at: number;
}
const LASTS = { cone: 5, blast: 2.6, spout: 1.5 };
const after: After[] = [];
const did = new Set<string>();
/** All of this keeps the fight's own time, at whatever speed it is played: a fire that is
 *  out in the rules is out on the floor. When the fight stands still it goes on by itself. */
let clock = 0;
let lastSim = 0;
let lastWall = 0;

/** `sim`: seconds of the fight so far. */
export function observeForge(units: readonly Unit[], now: number, fresh: boolean, sim: number): void {
  clock += sim > lastSim ? sim - lastSim : Math.max(0, now - lastWall);
  [lastSim, lastWall] = [sim, now];
  if (fresh) {
    after.length = 0;
    did.clear();
  }
  for (const u of units) {
    if (u.defId !== "forge_golem" || u.state === "dead") continue;
    // (Made while he comes in, not in the middle of his fire.)
    noises();
    const mv = u.bossMove;
    const once = (key: string, on: boolean, then: () => void) => {
      if (!on) did.delete(u.uid + key);
      else if (!did.has(u.uid + key)) {
        did.add(u.uid + key);
        if (!fresh) then();
      }
    };
    const back = (t: number) => clock - (mv!.t - t) * (TICK / 1000);
    once("breath", mv?.id === "furnace_breath" && mv.t >= BREATH_BLOWS, () => {
      after.push({ kind: "cone", uid: u.uid, pos: { ...mv!.from }, mark: mv!.mark, at: back(BREATH_BLOWS) });
      shakeRoom(now, 5);
    });
    once("vents", mv?.id === "molten_floor" && mv.t >= VENTS_OPEN, () => {
      for (const m of mv!.marks!) after.push({ kind: "spout", uid: u.uid, pos: { ...m.pos }, at: back(VENTS_OPEN) });
      shakeRoom(now, 8);
    });
    once("blast", mv?.id === "boils_over" && mv.t >= BLAST_AT, () => {
      after.push({ kind: "blast", uid: u.uid, pos: { ...mv!.from }, at: back(BLAST_AT) });
      shakeRoom(now, 14);
    });
  }
  for (let i = after.length - 1; i >= 0; i--) if (clock - after[i].at > LASTS[after[i].kind]) after.splice(i, 1);
}

/** On the floor, under everybody. */
export function drawForgeGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number, room: Room): void {
  const at = (p: Vec2) => ({ x: p.x, y: p.y + FEET });
  for (const a of after) {
    if (a.kind !== "cone") continue;
    const s = clock - a.at;
    const w = coneOf(a.mark!, ratio, room);
    inPixels(ctx, at(a.pos), k, (c) => {
      c.globalAlpha = clamp01(s / 0.3) * clamp01((LASTS.cone - s) / 1.6);
      c.drawImage(w.burnt, w.x, w.y);
      c.globalAlpha = 1;
    });
  }
  for (const u of units) {
    if (u.forge) {
      const dead = u.state === "dead" ? deadFor(u, now) : 0;
      u.forge.pools.forEach((p, i) => inPixels(ctx, at(p), k, (c) => drawPool(c, p, i, dead ? 0 : frac, dead, ratio)));
    }
    if (u.state === "dead" || u.defId !== "forge_golem") continue;
    const mv = u.bossMove;
    if (mv?.id === "furnace_breath" && mv.t < BREATH_ENDS) inPixels(ctx, at(mv.from), k, (c) => drawCone(c, coneOf(mv.mark!, ratio, room), mv.mark!, mv.t + frac, ratio));
    const hot = heatIn(u);
    if (hot > 0) inPixels(ctx, at(u.pos), k, (c) => drawGlow(c, hot));
  }
  // The fire itself runs along the floor: nobody is lost in it.
  for (const a of after) {
    const ms = (clock - a.at) * 1000;
    if (a.kind === "cone" && ms < POURS_MS + DIES_MS) inPixels(ctx, at(a.pos), k, (c) => drawBreath(c, coneOf(a.mark!, ratio, room), a.mark!, ms, ratio));
    if (a.kind === "blast" && ms < 1900) inPixels(ctx, at(a.pos), k, (c) => drawRing(c, a.pos, ms, ratio, room));
  }
}

/** Over everybody. */
export function drawForgeOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number): void {
  for (const a of after) {
    const ms = (clock - a.at) * 1000;
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      if (a.kind === "cone") drawBreathSparks(c, a.mark!, ms, ratio);
      else if (a.kind === "spout") drawSpout(c, a.pos, ms, ratio);
      else drawBall(c, ms);
    });
  }
  for (const u of units) {
    const mv = u.bossMove;
    if (!mv || u.state === "dead" || u.defId !== "forge_golem") continue;
    const ms = (mv.t + frac) * TICK;
    const cold = u.effects.some((e) => e.cold);
    const steams = mv.id === "cools_off" ? (mv.t < 30 ? 1 : 0.5) : mv.id === "boils_over" ? (mv.t > BLAST_AT + 26 ? 0.4 : 0) : mv.id === "meltdown" && cold ? 0.6 : 0;
    inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
      if (mv.id === "meltdown") drawRising(c, ms, heatIn(u));
      if (steams > 0) drawSteam(c, ms, steams);
      // Every blow that cools him hisses.
      const since = mv.id === "meltdown" ? mv.t + frac - (mv.hitAt ?? -99) : 99;
      if (since < 9) {
        const cv = clump(since < 3 ? 5 : 8, mv.hitAt! % 4, STEAM);
        c.globalAlpha = 0.75 * (1 - since / 9);
        c.drawImage(cv, Math.round((hash(mv.hitAt!) - 0.5) * 80 - cv.width / 2), Math.round(-60 - 40 * hash(mv.hitAt! + 1) - since * 2 - cv.height / 2));
        c.globalAlpha = 1;
      }
    });
  }
}
