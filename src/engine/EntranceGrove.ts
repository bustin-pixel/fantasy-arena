// ============================================================================
// EntranceGrove — how the Overgrowth comes in (drawn for engine/EntranceFx).
// The user picked every one of these from a list.
//
//   roll    the Thornbeast: a ball of thorns, unrolls onto its feet
//   sprout  the Spore Pod: a button of a mushroom that swells and swells
//   grow    the Dryad: out of the ground and full grown in a flash
//   heart   the Wildheart: light runs together under the floor, a heart comes
//           up out of it and wood grows round the heart
//   weave   the Elder Treant: roots creep in from every side of the room, meet,
//           and weave themselves into it
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// The poses are strips from the units' own models (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { canvas, clamp01, css, dust, ease, grit, hash, lit, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

const EARTH: Rgb = [90, 68, 50];
const EARTH_DK: Rgb = [58, 42, 30];
const LEAVES: Rgb[] = [[143, 174, 82], [94, 128, 52], [58, 84, 40]];

type Clip = readonly (readonly [number, number])[];
const lasts = (clip: Clip, until: number): number => {
  let ms = 0;
  for (const [f, d] of clip) {
    if (f === until) break;
    ms += d;
  }
  return ms;
};

export interface Stand {
  under: (c: Ctx) => void;
  body: (c: Ctx) => void;
  shake: Vec2;
}
const STILL: Vec2 = { x: 0, y: 0 };
const shiver = (t: number) => (Math.floor(t / 60) % 2 ? 1 : 0);

// -- the Thornbeast ---------------------------------------------------------

const UNROLL: Clip = [[8, 120], [9, 110], [10, 130], [11, 90], [12, 90], [11, 80], [13, 1]];
/** How long it is on its feet before it joins. */
const UNROLLS = 650;
/** Once round is this far, in sprite pixels: it rolls, it does not slide. */
const ROUND = 94;

/** Where along its way it is (0..1) and which frame; `far` is the way's length. */
export function tumble(t: number, total: number, start: number, far: number): { u: number; f: number; hop: number; stop: number } {
  const stop = total - UNROLLS;
  const v = clamp01((t - start) / (stop - start));
  const u = 1 - (1 - v) ** 1.35;
  const f = v < 1 ? Math.floor(((u * far) / ROUND) * 8) % 8 : frameAt(UNROLL, t - stop);
  // It bounces over the threshold, lower each time.
  const hop = v < 1 ? Math.round(Math.abs(Math.sin(v * Math.PI * 3)) * 5 * (1 - v)) : 0;
  return { u, f, hop, stop };
}
/** What flies when it opens up, round the spot where it stands. */
export function unroll(c: Ctx, t: number, stop: number, tone: Rgb, seed: number): void {
  grit(c, t, { at: stop + 20, n: 7, y: -8, colors: [EARTH, lit(tone, 1.4)], vx: 50, vy: 60, seed, spread: 9, lie: 200 });
  grit(c, t, { at: stop + 360, n: 10, y: -16, colors: LEAVES, vx: 62, vy: 40, g: 200, seed: seed + 4, spread: 12, lie: 120 });
}

// -- the Spore Pod ----------------------------------------------------------

const STIRS = 260;
const SPROUT: Clip = [
  [0, 210], [1, 150], [2, 150], [3, 230], [4, 90], [5, 190], [6, 90], [7, 190],
  [8, 90], [9, 190], [10, 90], [11, 230], [12, 150], [13, 210], [14, 150], [15, 1],
];
const PUFFS = STIRS + lasts(SPROUT, 13);
const SPORE: Rgb = [217, 249, 157];

/** The floor it comes through: a star of cracks, wider as it swells. */
function crackle(c: Ctx, q: number, seed: number, tone: Rgb, reach: number): void {
  for (let i = 0; i < 7; i++) {
    let a = (TAU * (i + hash(seed + i))) / 7;
    let x = 0;
    let y = 0;
    const n = Math.round(reach * q * (0.6 + 0.4 * hash(seed + i * 3)));
    for (let s = 0; s < n; s++) {
      if (s % 4 === 0) a += (hash(seed + i * 5 + s) - 0.5) * 1.1;
      x += Math.cos(a);
      y += Math.sin(a) * 0.5;
      c.fillStyle = css(lit(tone, 1.35));
      c.fillRect(Math.round(x), Math.round(y) - 1, 1, 1);
      c.fillStyle = css(lit(tone, 0.32));
      c.fillRect(Math.round(x), Math.round(y), s < n * 0.5 ? 2 : 1, 1);
    }
  }
}

export function sprout(t: number, tone: Rgb, seed: number): Stand {
  const f = frameAt(SPROUT, t - STIRS);
  const size = clamp01((t - STIRS) / (PUFFS - STIRS));
  const shut = 1 - ease((t - PUFFS) / 420);
  return {
    shake: STILL,
    under: (c) => {
      c.save();
      c.globalAlpha = shut;
      crackle(c, Math.min(1, t / STIRS) * (0.5 + 0.5 * size), seed, tone, 24);
      c.restore();
    },
    body: (c) => {
      if (t < STIRS) {
        grit(c, t, { at: 60, n: 6, colors: [lit(tone, 1.4), EARTH], vx: 18, vy: 34, g: 300, seed, spread: 8, lie: 200 });
        return;
      }
      shadow(c, 0, -1, 4 + 13 * size, 1.5 + 4 * size);
      cell(c, "spore_pod_s_sprout", f);
      grit(c, t, { at: STIRS, n: 9, colors: [lit(tone, 1.5), EARTH, EARTH_DK], vx: 34, vy: 70, seed, spread: 7, lie: 700 });
      // Every gulp lifts a little more of the floor.
      for (let i = 0; i < 4; i++)
        grit(c, t, { at: STIRS + lasts(SPROUT, 4 + i * 2), n: 5, y: -1, colors: [lit(tone, 1.4), EARTH], vx: 44, vy: 36, seed: seed + 7 * i, spread: 13, lie: 300 });
      // And the cloud goes.
      dust(c, t, { at: PUFFS, y: -26, n: 11, r: 34, color: [168, 190, 110], seed: seed + 2, life: 560, up: 12 });
      for (let i = 0; i < 20; i++) {
        const s = (t - PUFFS - 70 * hash(seed + i)) / (420 + 240 * hash(seed + i * 3));
        if (s <= 0 || s >= 1) continue;
        const a = TAU * hash(seed + i * 7);
        const d = 8 + 34 * (1 - (1 - s) ** 2);
        c.fillStyle = css(lit(SPORE, s < 0.5 ? 1 : 0.75));
        const z = s < 0.6 && i % 3 === 0 ? 2 : 1;
        c.fillRect(Math.round(Math.cos(a) * d), Math.round(-28 + Math.sin(a) * d * 0.5 - s * 10), z, z);
      }
    },
  };
}

// -- the Dryad --------------------------------------------------------------

const GROW: Clip = [
  [0, 80], [1, 50], [2, 50], [3, 60], [4, 55], [5, 55], [6, 60], [7, 80],
  [8, 110], [9, 130], [10, 170], [11, 170], [12, 190], [13, 1],
];
const SHOOTS = 300;
const BURSTS = SHOOTS + lasts(GROW, 8);

export function grow(t: number, tone: Rgb, seed: number): Stand {
  const f = frameAt(GROW, t - SHOOTS);
  const shut = 1 - ease((t - BURSTS - 250) / 420);
  return {
    shake: STILL,
    under: (c) => {
      c.save();
      c.globalAlpha = shut;
      crackle(c, ease(t / SHOOTS), seed, tone, 20);
      // Blades of grass race up round the spot, and wither again.
      for (let i = 0; i < 16; i++) {
        const a = (TAU * i) / 16 + hash(seed + i);
        const r = 7 + 15 * hash(seed + i * 3);
        const h = Math.round((2 + 5 * hash(seed + i * 5)) * ease((t - SHOOTS - 200 * hash(i)) / 160));
        if (h < 1) continue;
        c.fillStyle = css(LEAVES[i % 3]);
        c.fillRect(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * 0.45) - h, 1, h);
      }
      c.restore();
    },
    body: (c) => {
      if (t < SHOOTS) {
        grit(c, t, { at: 90, n: 6, colors: [lit(tone, 1.4), EARTH], vx: 16, vy: 40, g: 300, seed, spread: 6, lie: 150 });
        return;
      }
      if (f >= 4) shadow(c, 0, -1, f < 8 ? 7 : 11, f < 8 ? 2.5 : 4);
      cell(c, "dryad_s_grow", f);
      grit(c, t, { at: SHOOTS, n: 14, colors: [lit(tone, 1.6), EARTH, EARTH_DK], vx: 52, vy: 150, seed, spread: 5, lie: 420 });
      dust(c, t, { at: SHOOTS + 30, n: 7, r: 18, color: lit(tone, 1.5), seed });
      grit(c, t, { at: BURSTS, n: 18, y: -44, colors: [[187, 247, 208], [122, 196, 152], [66, 130, 92]], vx: 76, vy: 50, g: 120, seed: seed + 3, spread: 7, lie: 200 });
    },
  };
}

// -- the Wildheart ----------------------------------------------------------

/** Heart strip: how high its middle floats over the feet line. */
const HEART_UP = 46;
const RUNS = 1500;
const LIFTS = 1420;
const LIFTED = 2120;
const HEARTWOOD: Clip = [
  [3, 130], [4, 120], [5, 120], [6, 130], [7, 130], [8, 130], [9, 150], [10, 190], [11, 260],
  [12, 150], [13, 100], [14, 100], [13, 100], [14, 100], [13, 100], [14, 100], [15, 140], [16, 130], [17, 1],
];
const BLAZES = LIFTED + lasts(HEARTWOOD, 12);
const GOLD: readonly string[] = ["#5c3606", "#b8780f", "#facc15", "#fff6c4"];
/** Two beats and a rest. */
const BEAT = 700;
const beat = (t: number): number => {
  const u = (((t % BEAT) + BEAT) % BEAT) / BEAT;
  return Math.max(0, 1 - Math.abs(u - 0.1) / 0.1, 0.7 * (1 - Math.abs(u - 0.34) / 0.11));
};

interface Seam {
  pts: [number, number][];
}
const seams = new Map<number, Seam[]>();
/** Cracks that wander in from all round, `pts` from the outer end to the middle. */
function seamsFor(seed: number): Seam[] {
  const have = seams.get(seed);
  if (have) return have;
  const out: Seam[] = [];
  const run = (a0: number, from: number, to: number, x0: number, y0: number, k: number): [number, number][] => {
    const pts: [number, number][] = [];
    let [x, y, a] = [x0, y0, a0];
    for (let s = from; s < to; s++) {
      if (s % 5 === 0) a = a0 + (hash(k + s * 1.7) - 0.5) * 1.5;
      x += Math.cos(a);
      y += Math.sin(a) * 0.52;
      const p: [number, number] = [Math.round(x), Math.round(y)];
      const last = pts[pts.length - 1];
      if (!last || last[0] !== p[0] || last[1] !== p[1]) pts.push(p);
    }
    return pts;
  };
  for (let i = 0; i < 8; i++) {
    const a = (TAU * (i + 0.6 * hash(seed + i * 9))) / 8;
    const main = run(a, 0, 96 + Math.round(52 * hash(seed + i * 4)), 0, 0, seed + i * 31);
    out.push({ pts: main.slice().reverse() });
    // A side crack that joins it half-way.
    const [bx, by] = main[Math.floor(main.length * (0.4 + 0.25 * hash(seed + i)))];
    const side = run(a + (i % 2 ? 0.9 : -0.9), 0, 24 + Math.round(20 * hash(seed + i * 6)), bx, by, seed + i * 53);
    out.push({ pts: side.slice().reverse() });
  }
  if (seams.size > 8) seams.clear();
  seams.set(seed, out);
  return out;
}

export function heart(t: number, tone: Rgb, seed: number): Stand {
  const f = t < LIFTED ? (beat(t) > 0.55 ? 1 : beat(t) > 0.2 ? 2 : 0) : frameAt(HEARTWOOD, t - LIFTED);
  const up = ease((t - LIFTS) / (LIFTED - LIFTS));
  // The light drains into it, from the far ends inward.
  const drain = clamp01((t - LIFTED) / 1500);
  const shut = 1 - ease((t - BLAZES) / 500);
  const pit = ease((t - LIFTS + 260) / 300) * (1 - ease((t - LIFTED - 500) / 500));
  const blaze = t > BLAZES && t < BLAZES + 750;
  return {
    shake: { x: 0, y: blaze && t < BLAZES + 240 ? shiver(t) : 0 },
    under: (c) => {
      if (shut <= 0) return;
      c.save();
      c.globalAlpha = shut;
      // The cracks first, then the light in them.
      for (const gold of [false, true])
        for (const { pts } of seamsFor(seed)) {
          const n = pts.length;
          const head = Math.min(n, (t / RUNS) * n * 1.05);
          for (let i = gold ? Math.floor(drain * n) : 0; i < head; i++) {
            const [x, y] = pts[i];
            const u = i / n;
            const w = u > 0.6 ? 2 : u > 0.25 ? 1 : 0;
            if (gold) {
              // Every beat is a wave that runs in along it.
              const fresh = t < RUNS && head - i < 5;
              c.fillStyle = GOLD[fresh ? 3 : Math.min(3, Math.floor(1 + u * 0.75 + beat(t - 260 * u) * 1.7))];
              c.fillRect(x, y, w > 1 ? 2 : 1, 1);
            } else {
              c.fillStyle = css(lit(tone, 0.28));
              c.fillRect(x - w, y - 1, 1 + w * 2, w ? 3 : 2);
            }
          }
        }
      if (pit > 0.02) {
        c.fillStyle = GOLD[0];
        oval(c, 0, -1, 25.5 * pit, 11 * pit);
        c.fillStyle = GOLD[1];
        oval(c, 0, -1, 22.5 * pit, 9.3 * pit);
        c.fillStyle = GOLD[2];
        oval(c, 0, -1, 18 * pit, 7 * pit);
        c.fillStyle = GOLD[3];
        oval(c, 0, -1, (9 + 3 * beat(t)) * pit, 3.6 * pit);
      }
      c.restore();
    },
    body: (c) => {
      if (t < LIFTS) return;
      if (up < 1) {
        // What is still under the floor is not drawn.
        c.save();
        c.beginPath();
        c.rect(-60, -140, 120, 141);
        c.clip();
        cell(c, "wildheart_s_heart", f, 0, 0, Math.round((HEART_UP + 15) * (1 - up)));
        c.restore();
      } else {
        if (f >= 5) shadow(c, 0, -2, 26, 8);
        cell(c, "wildheart_s_heart", f);
      }
      // Sparks come up with it, and are drawn into the wood.
      for (let i = 0; i < 22; i++) {
        const s = (t - LIFTS - 1500 * hash(seed + i)) / (520 + 300 * hash(seed + i * 3));
        if (s <= 0 || s >= 1) continue;
        const a = TAU * hash(seed + i * 7);
        const r = 39 * (1 - ease(s));
        c.fillStyle = GOLD[s < 0.35 ? 3 : 2];
        c.fillRect(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * 0.45 - HEART_UP * ease(s)), 1, i % 3 ? 1 : 2);
      }
      grit(c, t, { at: LIFTS, n: 12, colors: [lit(tone, 1.5), EARTH], vx: 76, vy: 110, seed, spread: 18, lie: 500 });
      grit(c, t, { at: LIFTED + lasts(HEARTWOOD, 9), n: 14, y: -81, colors: [[250, 204, 21], [201, 138, 18], [140, 84, 16]], vx: 92, vy: 56, g: 130, seed: seed + 5, spread: 14, lie: 260 });
      if (blaze) {
        // One ring of light over the ground, no flash.
        const s = (t - BLAZES) / 620;
        if (s < 1)
          for (let i = 0; i < 130; i++) {
            if (hash(i * 3.7) < 0.25 + s * 0.6) continue;
            const a = (TAU * i) / 130;
            const r = 21 + 111 * (1 - (1 - s) ** 2);
            c.fillStyle = GOLD[s < 0.3 ? 3 : s < 0.65 ? 2 : 1];
            c.fillRect(Math.round(Math.cos(a) * r), Math.round(-2 + Math.sin(a) * r * 0.42), 2, 1);
          }
      }
    },
  };
}

// -- the Elder Treant -------------------------------------------------------

/** The roots of its own picture, dark to light: these must match. */
const ROOT: readonly string[] = ["#20170f", "#3b2b1c", "#5f4a30", "#8f8068", "#bdb397"];
/** The first tips are there, and the weaving begins. */
export const MEET = 1850;
const WEAVE: Clip = [
  [0, 190], [1, 170], [2, 170], [3, 170], [4, 180], [5, 210], [6, 230], [7, 130], [8, 120], [9, 190], [10, 280], [11, 420],
  [12, 170], [13, 100], [14, 100], [15, 100], [13, 100], [14, 100], [15, 100], [13, 100], [14, 100], [15, 100], [16, 180], [17, 1],
];
/** By then the floor roots have all been drawn up into it. */
const DRAWN_IN = MEET + lasts(WEAVE, 7);
const LEAFS = MEET + lasts(WEAVE, 8);
const GROANS = MEET + lasts(WEAVE, 13);

interface Root {
  pts: { x: number; y: number; r: number }[];
  /** When it sets off, and where it comes out of the floor (a side root does not). */
  from: number;
  hole: boolean;
  /** A side root: how far along its parent it leaves it, and whether it ends in
   *  the open instead of reaching the middle. */
  at: number;
  dead: boolean;
}
export interface RootNet {
  roots: Root[];
  x: number;
  y: number;
  art: { cv: HTMLCanvasElement; c: Ctx };
  key: number;
}

/** A gnarled line from `a` to `b`: it bends at knees, not in curves. */
export function gnarl(a: Vec2, b: Vec2, r0: number, r1: number, k: number): Root["pts"] {
  const len = Math.hypot(b.x - a.x, b.y - a.y);
  const [nx, ny] = [-(b.y - a.y) / len, (b.x - a.x) / len];
  const n = Math.max(2, Math.round(len / 19));
  const wide = Math.min(15, len * 0.13);
  const knees = Array.from({ length: n + 1 }, (_, i) => {
    const w = i === 0 || i === n ? 0 : (hash(k + i * 3.3) - 0.5) * 2 * wide * (i === n - 1 ? 0.5 : 1);
    const u = clamp01((i + (i && i < n ? (hash(k + i * 5.1) - 0.5) * 0.5 : 0)) / n);
    return { x: a.x + (b.x - a.x) * u + nx * w, y: a.y + (b.y - a.y) * u + ny * w * 0.8 };
  });
  const pts: Root["pts"] = [];
  for (let i = 0; i < n; i++) {
    const [p, q] = [knees[i], knees[i + 1]];
    const m = Math.max(1, Math.round(Math.hypot(q.x - p.x, q.y - p.y)));
    for (let j = 0; j < m; j++) {
      const u = (i + j / m) / n;
      // Swollen at every knee.
      const knee = Math.max(0, 1 - Math.min(j, m - j) / 4) * (hash(k + i * 7) < 0.6 ? 0.9 : 0.3);
      pts.push({ x: p.x + ((q.x - p.x) * j) / m, y: p.y + ((q.y - p.y) * j) / m, r: r0 + (r1 - r0) * u ** 0.75 + knee * (1 - 0.6 * u) });
    }
  }
  return pts;
}

/** Roots from `starts` (sprite pixels from the feet) to the middle. */
export function rootNet(starts: readonly Vec2[], seed: number): RootNet {
  const roots: Root[] = [];
  const goal = (s: Vec2, k: number): Vec2 => ({ x: Math.sign(s.x || 1) * (5 + 27 * hash(k)), y: Math.max(-10, Math.min(10, s.y * 0.05 + (hash(k * 3) - 0.5) * 8)) });
  starts.forEach((s, n) => {
    const k = seed + n * 17;
    const pts = gnarl(s, goal(s, k), 5.2, 1.5, k);
    const from = 380 * hash(k + 2);
    roots.push({ pts, from, hole: true, at: 0, dead: false });
    // It splits, and splits again: the side roots find their own way in, or
    // give up in the open.
    for (let i = 0; i < 4; i++) {
      const u = 0.16 + 0.19 * i + 0.1 * hash(k + i * 11);
      const p = pts[Math.floor(u * pts.length)];
      const all = i % 2 === 0;
      const out = i % 4 < 2 ? 1 : -1;
      const to = goal(s, k + i * 5 + 1);
      const l = Math.hypot(to.x - p.x, to.y - p.y);
      if (l < 34) continue;
      const end = all ? to : { x: p.x + ((to.x - p.x) * 0.42 - (to.y - p.y) * 0.3 * out) * Math.min(1, 90 / l), y: p.y + ((to.y - p.y) * 0.42 + (to.x - p.x) * 0.26 * out) * Math.min(1, 90 / l) };
      if (Math.hypot(end.x - p.x, end.y - p.y) < 12) continue;
      roots.push({ pts: gnarl(p, end, Math.max(1.6, p.r * 0.62), all ? 1.2 : 0.4, k + i * 29), from: from + (MEET - from) * u, hole: false, at: u, dead: !all });
    }
  });
  let [x0, y0, x1, y1] = [-50, -30, 50, 30];
  for (const { pts } of roots)
    for (const p of pts) {
      x0 = Math.min(x0, p.x - 16);
      y0 = Math.min(y0, p.y - 14);
      x1 = Math.max(x1, p.x + 16);
      y1 = Math.max(y1, p.y + 14);
    }
  const [x, y] = [Math.floor(x0), Math.floor(y0)];
  // The thin ones lie underneath.
  roots.sort((a, b) => a.pts[0].r - b.pts[0].r);
  return { roots, x, y, art: canvas(Math.ceil(x1) - x, Math.ceil(y1) - y), key: -1 };
}

function disc(c: Ctx, x: number, y: number, r: number): void {
  const n = Math.max(0, Math.round(r));
  for (let v = -n; v <= n; v++) {
    const half = Math.round(Math.sqrt(Math.max(0, r * r - v * v)));
    c.fillRect(x - half, y + v, half * 2 + 1, 1);
  }
}

function oval(c: Ctx, x: number, y: number, rx: number, ry: number): void {
  for (let v = -Math.floor(ry); v <= ry; v++) {
    const half = Math.round(rx * Math.sqrt(Math.max(0, 1 - (v / (ry + 0.4)) ** 2)));
    c.fillRect(Math.round(x) - half, Math.round(y) + v, half * 2 + 1, 1);
  }
}

const from = (r: Root) => Math.round(r.from);

/** The floor's roots at `t`, painted 20 times a second and kept in between. */
function paintRoots(net: RootNet, t: number, tone: Rgb): void {
  const key = Math.floor(t / 50);
  if (net.key === key) return;
  net.key = key;
  const { c, cv } = net.art;
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.clearRect(0, 0, cv.width, cv.height);
  c.setTransform(1, 0, 0, 1, -net.x, -net.y);
  const pull = ease((t - MEET - 260) / (DRAWN_IN - MEET - 260));
  // Where each one broke the floor open.
  for (const { pts, from, hole } of net.roots) {
    const q = hole ? ease((t - from) / 220) * (1 - ease((pull - 0.55) / 0.4)) : 0;
    if (q < 0.05) continue;
    const [x, y] = [Math.round(pts[0].x), Math.round(pts[0].y)];
    c.fillStyle = css(lit(tone, 1.45));
    for (let i = 0; i < 11; i++) {
      const a = (TAU * i) / 11 + hash(from + i);
      const z = i % 3 ? 2 : 3;
      c.fillRect(Math.round(x + Math.cos(a) * 11 * q), Math.round(y - 1 + Math.sin(a) * 6 * q), z, z - 1);
    }
    c.fillStyle = "#0d090a";
    oval(c, x, y, 9.5 * q, 4.6 * q);
  }
  const bitten: (() => void)[] = [];
  const live = net.roots.flatMap((root) => {
    const n = root.pts.length;
    const go = clamp01((t - root.from) / (MEET - root.from));
    // In rushes, as something that gropes its way.
    // One that ends in the open slips back into its parent before that goes.
    const back = root.dead ? 1 - clamp01((pull - root.at + 0.2) / 0.18) : 1;
    const reach = Math.min(back, go >= 1 ? 1 : clamp01(go + 0.03 * Math.sin(go * 26)));
    const gone = root.dead ? 0 : clamp01((pull - root.at) / (1 - root.at));
    const [i0, i1] = [Math.floor(gone * n), Math.floor(reach * n)];
    if (i1 - i0 < 2) return [];
    // It comes up out of the dark: the first of it is still in the hole.
    if (root.hole && i0 < 6)
      bitten.push(() => {
        const [p, q] = [root.pts[0], root.pts[Math.min(n - 1, 9)]];
        const d = Math.hypot(q.x - p.x, q.y - p.y) || 1;
        c.fillStyle = "#0d090a";
        oval(c, p.x - ((q.x - p.x) / d) * 3, p.y - ((q.y - p.y) / d) * 2.5, 7.5, 4.4);
        c.fillStyle = "rgba(13,9,10,0.55)";
        oval(c, p.x + ((q.x - p.x) / d) * 1.5, p.y + ((q.y - p.y) / d) * 1.5, 6.5, 4.4);
        c.fillStyle = css(lit(tone, 1.3));
        for (let i = 0; i < 5; i++) c.fillRect(Math.round(p.x - 9 + i * 4 + 2 * hash(from(root) + i)), Math.round(p.y + 5 - (i === 0 || i === 4 ? 2 : 0)), i % 2 ? 2 : 3, 2);
      });
    // A point at its tip until it gets there; the same behind, once drawn in.
    const fat = (i: number) => root.pts[i].r * (go < 1 ? 0.2 + 0.8 * clamp01((i1 - i) / 24) : 1) * (gone > 0 ? 0.25 + 0.75 * clamp01((i - i0) / 16) : 1);
    return [(f: (x: number, y: number, r: number, i: number) => void) => {
      for (let i = i0; i < i1; i++) f(Math.round(root.pts[i].x), Math.round(root.pts[i].y), fat(i), i);
    }];
  });
  c.fillStyle = "rgba(0,0,0,0.3)";
  for (const each of live) each((x, y, r, i) => i % 2 && disc(c, x + 1, y + 2, r + 1));
  for (const each of live) {
    c.fillStyle = ROOT[0];
    each((x, y, r) => disc(c, x, y, r + 1));
    c.fillStyle = ROOT[2];
    each((x, y, r) => disc(c, x, y, r));
    c.fillStyle = ROOT[3];
    each((x, y, r) => r > 0.9 && disc(c, x, y - 1, r - 0.9));
    // Bark: long lit ridges with furrows between them.
    each((x, y, r, i) => {
      if (r < 1.5) return;
      c.fillStyle = ROOT[4];
      if (i % 31 < 25) c.fillRect(x - 1, Math.round(y - r * 0.62), 2, 1);
      if (r > 2.6) {
        c.fillStyle = ROOT[1];
        if (i % 29 < 19) c.fillRect(x, y, 1, 1);
        if (r > 4 && i % 23 < 13) c.fillRect(x, Math.round(y + r * 0.5), 1, 1);
      }
    });
  }
  for (const bite of bitten) bite();
}

export function weave(t: number, net: RootNet, tone: Rgb, seed: number): Stand {
  const f = frameAt(WEAVE, t - MEET);
  const groan = t > GROANS && t < GROANS + 900;
  return {
    shake: { x: groan && t < GROANS + 420 ? shiver(t) : 0, y: t > MEET && t < MEET + 200 ? shiver(t) : 0 },
    under: (c) => {
      if (t < DRAWN_IN) {
        paintRoots(net, t, tone);
        c.drawImage(net.art.cv, net.x, net.y);
        // Earth comes up where a tip is pushing along.
        for (const [n, root] of net.roots.entries())
          for (let i = 0; i < 6; i++) {
            if (!root.hole) break;
            const at = root.from + (MEET - root.from) * ((i + 0.1) / 6);
            const p = root.pts[Math.floor(((i + 0.1) / 6) * (root.pts.length - 1))];
            grit(c, t, { at, x: p.x, y: p.y, n: 5, colors: [lit(tone, 1.5), EARTH, EARTH_DK], vx: 24, vy: 46, seed: seed + n * 7 + i, spread: 6, lie: 260 });
          }
      }
    },
    body: (c) => {
      if (t < MEET) return;
      const w = clamp01((t - MEET) / 1100);
      shadow(c, 0, -3, 16 + 22 * w, 5 + 7 * w);
      cell(c, "elder_treant_s_weave", f);
      dust(c, t, { at: MEET, n: 10, r: 34, color: lit(tone, 1.4), seed });
      for (let i = 0; i < 4; i++)
        grit(c, t, { at: MEET + i * 230, n: 10, colors: [lit(tone, 1.5), EARTH, EARTH_DK], vx: 74, vy: 90, seed: seed + i * 5, spread: 26, lie: 400 });
      grit(c, t, { at: LEAFS, n: 34, y: -92, colors: LEAVES, vx: 130, vy: 60, g: 120, seed: seed + 9, spread: 34, lie: 500 });
      grit(c, t, { at: GROANS, n: 18, y: -88, colors: LEAVES, vx: 110, vy: 30, g: 90, seed: seed + 21, spread: 36, lie: 300 });
      if (groan) {
        for (let r = 0; r < 3; r++) {
          const u = (t - GROANS - r * 210) / 620;
          if (u <= 0 || u >= 1) continue;
          const rad = 16 + 118 * ease(u);
          c.fillStyle = `rgba(214,196,150,${(0.7 * (1 - u)).toFixed(2)})`;
          for (let i = 0; i < rad * 2; i++) {
            if (hash(i * 3.7 + r) < 0.4) continue;
            const a = (TAU * i) / (rad * 2);
            c.fillRect(Math.round(Math.cos(a) * rad), Math.round(-3 + Math.sin(a) * rad * 0.42), u < 0.6 ? 2 : 1, 1);
          }
        }
      }
    },
  };
}
