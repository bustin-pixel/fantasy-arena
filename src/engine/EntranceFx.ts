// ============================================================================
// EntranceFx — how a monster on its way in (engine/Arrivals) LOOKS.
//
//   north / west / east   walks in through a way of the pixel arena
//   grave                 breaks the floor open and climbs out of it
//   puddle                the Slime: puddles seep up, run together, stand up
//   squeeze               the Bloater: too fat for the gate, takes it with him
//
// Presentation only: it reads `Arrival.age` and draws. It needs a pixel arena
// (engine/ArenaStage); without one the monsters simply drop in when they join,
// as they always did (MotionFx, SummonFx).
//
// Everything is made of the same pixels the units are: shapes are laid out in
// whole sprite pixels round a point on the ground, then drawn at the units' own
// enlargement. The Bloater's gate scene belongs to the wall instead, so that
// one is drawn at the picture's.
// ============================================================================
import type { Arrival, Unit, Vec2 } from "@/types";
import { dir8Index, getPixelFrame } from "@/assets/imageSprites";
import type { GateDir } from "@/assets/arenaArt";
import type { ArenaStage, Passing } from "@/engine/ArenaStage";

type Ctx = CanvasRenderingContext2D;
type Rgb = readonly [number, number, number];

const FEET = 26;
const TICK = 50;
const TAU = Math.PI * 2;
const ROOT = `${import.meta.env.BASE_URL}arenas/fx/`;

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (v: number) => {
  const t = clamp01(v);
  return t * t * (3 - 2 * t);
};
const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
const seedOf = (uid: string) => {
  let h = 7;
  for (let i = 0; i < uid.length; i++) h = (h * 31 + uid.charCodeAt(i)) % 9973;
  return h;
};
const css = (c: Rgb) => `rgb(${c[0]},${c[1]},${c[2]})`;
const lit = (c: Rgb, f: number): Rgb => [
  Math.min(255, c[0] * f) | 0,
  Math.min(255, c[1] * f) | 0,
  Math.min(255, c[2] * f) | 0,
];

// Earth under the floor.
const EARTH: Rgb = [90, 68, 50];
const EARTH_DK: Rgb = [58, 42, 30];
const EARTH_LT: Rgb = [107, 86, 64];
const PIT: Rgb = [12, 9, 11];

const images = new Map<string, HTMLImageElement>();
/** A picture from arenas/fx, or null while it loads. */
function picture(name: string): HTMLImageElement | null {
  let img = images.get(name);
  if (!img) {
    img = new Image();
    img.src = `${ROOT}${name}.png`;
    images.set(name, img);
  }
  return img.complete && img.naturalWidth > 0 ? img : null;
}
/** Fetch the pictures a dungeon's entrances need before they are needed. */
export function preloadEntrances(): void {
  for (const n of ["zombie_shambler_climb", "skeleton_climb", "bloater_squeeze", "bloater_squeeze_y"]) picture(n);
}

function canvas(w: number, h: number): { cv: HTMLCanvasElement; c: Ctx } {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  return { cv, c: cv.getContext("2d")! };
}

/** Work in whole pixels of size `k` round field point `p`. */
function inPixels(ctx: Ctx, p: Vec2, k: number, draw: (c: Ctx) => void): void {
  const m = ctx.getTransform();
  ctx.save();
  ctx.setTransform(k, 0, 0, k, Math.round(m.a * p.x + m.e), Math.round(m.d * p.y + m.f));
  ctx.imageSmoothingEnabled = false;
  draw(ctx);
  ctx.restore();
}

// -- bits and dust ----------------------------------------------------------

interface Grit {
  at: number;
  x?: number;
  y?: number;
  n: number;
  colors: Rgb[];
  vx?: number;
  vy?: number;
  g?: number;
  seed?: number;
  spread?: number;
  /** How long a piece lies where it fell. */
  lie?: number;
}
/** Pieces thrown up at `at` that fall back to the ground and lie there a while. */
function grit(c: Ctx, t: number, o: Grit): void {
  const s = (t - o.at) / 1000;
  if (s < 0) return;
  const { x = 0, y = 0, vx = 60, vy = 110, g = 360, seed = 1, spread = 10, lie = 0 } = o;
  for (let i = 0; i < o.n; i++) {
    const a = hash(seed + i * 3.1);
    const b = hash(seed + i * 7.7);
    const v = hash(seed + i * 1.9);
    const up = vy * (0.45 + 0.55 * b);
    const land = (2 * up) / g;
    const q = Math.min(s, land);
    if ((s - land) * 1000 > lie + 270 * b) continue;
    const size = i % 3 ? 2 : 1;
    c.fillStyle = css(o.colors[i % o.colors.length]);
    c.fillRect(
      Math.round(x + (a - 0.5) * spread * 2 + (a - 0.5) * 2 * vx * q),
      Math.round(y + (v - 0.5) * 6 - (up * q - (g * q * q) / 2)),
      size,
      size
    );
  }
}

interface Dust {
  at: number;
  x?: number;
  y?: number;
  n?: number;
  r?: number;
  color: Rgb;
  life?: number;
  seed?: number;
  up?: number;
}
function dust(c: Ctx, t: number, o: Dust): void {
  const { x = 0, y = 0, n = 6, r = 16, life = 520, seed = 3, up = 8 } = o;
  const s = (t - o.at) / life;
  if (s < 0 || s > 1) return;
  c.save();
  c.globalAlpha = s < 0.35 ? 0.72 : 0.72 * (1 - (s - 0.35) / 0.75);
  for (let i = 0; i < n; i++) {
    const a = (TAU * (i + hash(seed + i))) / n;
    const d = r * (0.35 + 0.65 * ease(Math.min(1, s * 1.5)));
    const rad = (3 + 3 * hash(seed + i * 5)) * (1 - s * 0.75);
    const cx = Math.round(x + Math.cos(a) * d);
    const cy = Math.round(y + Math.sin(a) * d * 0.45 - s * up);
    for (let v = -Math.floor(rad); v <= rad; v++) {
      const half = Math.floor(Math.sqrt(Math.max(0, rad * rad - v * v * 1.6)));
      c.fillStyle = css(lit(o.color, v < 0 ? 1.1 : 0.85));
      c.fillRect(cx - half, cy + v, half * 2 + 1, 1);
    }
  }
  c.restore();
}

function shadow(c: Ctx, x: number, y: number, rx: number, ry: number): void {
  c.fillStyle = "rgba(0,0,0,0.42)";
  for (let v = -Math.floor(ry); v <= ry; v++) {
    const half = Math.floor(rx * Math.sqrt(Math.max(0, 1 - (v / ry) ** 2)));
    c.fillRect(Math.round(x) - half, Math.round(y) + v, half * 2 + 1, 1);
  }
}

// -- broken floor -----------------------------------------------------------

const HOLE_W = 76;
const HOLE_H = 52;
/** The floor broken open, `q` 0..1 of the way: the cracks, the pit and the
 *  slabs behind it, or (`front`) only the slabs that stand before the body. */
function holeArt(tone: Rgb, q: number, seed: number, front: boolean): HTMLCanvasElement {
  const { cv, c } = canvas(HOLE_W, HOLE_H);
  c.translate(HOLE_W / 2, HOLE_H / 2);
  const px = (x: number, y: number, w = 1) => c.fillRect(Math.floor(x), Math.floor(y), w, 1);
  const r = clamp01((q - 0.4) / 0.6);
  if (!front) {
    for (let i = 0; i < 7; i++) {
      const a = (TAU * (i + 0.5 * hash(seed + i))) / 7;
      const len = (12 + 13 * hash(seed + i * 2.3)) * clamp01(q * 2);
      let x = 0;
      let y = 0;
      for (let k = 0; k < len; k++) {
        const w = a + Math.sin(k * 0.9 + i * 2) * 0.7;
        x += Math.cos(w);
        y += Math.sin(w) * 0.6;
        c.fillStyle = "rgba(0,0,0,0.62)";
        px(x, y);
        if (k < len * 0.5) {
          c.fillStyle = "rgba(0,0,0,0.4)";
          px(x + 1, y);
        }
      }
    }
    if (r > 0) {
      const rx = 17 * r;
      const ry = 8.5 * r;
      for (let y = Math.floor(-ry - 1); y <= ry + 1; y++) {
        for (let x = Math.floor(-rx - 2); x <= rx + 2; x++) {
          const w = 1 + 0.1 * Math.sin(Math.atan2(y * 2, x) * 5 + seed);
          if (Math.hypot(x / rx, y / ry) / w >= 1) continue;
          const top = y < 0 ? Math.hypot(x / rx, (y + 3.2) / ry) / w : 0;
          c.fillStyle = css(top > 1 ? (top > 1.22 ? EARTH : EARTH_DK) : PIT);
          px(x, y);
        }
      }
    }
  }
  if (r <= 0) return cv;
  for (let i = 0; i < 13; i++) {
    const a = (TAU * (i + 0.8 * hash(seed + i * 4.4))) / 13;
    if (Math.sin(a) > 0.12 !== front) continue;
    const far = 1 + 0.34 * hash(seed + i);
    const x0 = Math.round(Math.cos(a) * 18 * r * far);
    const y0 = Math.round(Math.sin(a) * 9.4 * r * far);
    const big = hash(seed + i * 6.1);
    const w = 2.2 + 3.6 * big;
    const h = 1.4 + 2.1 * big * hash(seed + i * 2.9) + 0.5;
    const n = 3 + Math.floor(hash(seed + i * 9.2) * 3);
    const turn = hash(seed + i * 5.5) * 6.28;
    const pts = Array.from({ length: n }, (_, k) => {
      const b = turn + (TAU * (k + 0.5 * hash(seed + i * 3 + k))) / n;
      return [Math.cos(b) * w, Math.sin(b) * h];
    });
    const flat = (x: number, y: number) =>
      pts.every(([ax, ay], k) => {
        const [bx, by] = pts[(k + 1) % n];
        return (bx - ax) * (y - ay) - (by - ay) * (x - ax) >= -0.4;
      });
    const thick = big > 0.45 ? 2 : 1;
    const on = (u: number, v: number) => {
      for (let k = 0; k <= thick; k++) if (flat(u, v - k)) return k === 0 ? 1 : 2;
      return 0;
    };
    for (let v = -6; v <= 8; v++) {
      for (let u = -8; u <= 8; u++) {
        const k = on(u, v);
        let shade = 0;
        if (k) shade = k === 2 ? 0.6 : !on(u, v - 1) || !on(u - 1, v) ? 1.8 : 1.3;
        else if (on(u - 1, v) || on(u + 1, v) || on(u, v - 1) || on(u, v + 1)) shade = 0.25;
        if (!shade) continue;
        c.fillStyle = css(lit(tone, shade));
        px(x0 + u, y0 + v - thick);
      }
    }
  }
  return cv;
}

// -- the ones that climb out ------------------------------------------------

interface Climb {
  strip: string;
  /** Row of the ground in the strip's cell, ms per frame, and how far the body
   *  has come forward out of the hole in each. */
  ground: number;
  frames: number[];
  out: number[];
}
const CLIMBS: Record<string, Climb> = {
  zombie_shambler: {
    strip: "zombie_shambler_climb",
    ground: 67,
    frames: [190, 150, 220, 140, 150, 150, 130, 120, 110],
    out: [0, 0, 0, 0, 0, 1, 4, 8, 11],
  },
  skeleton: {
    strip: "skeleton_climb",
    ground: 69,
    frames: [190, 150, 190, 130, 130, 130, 120, 110],
    out: [0, 0, 0, 0, 0, 2, 7, 11],
  },
};
/** The ground stirs this long before the first hand comes through. */
const STIR = 420;
/** An empty hole stays open a while, then the floor settles. */
const HOLE_STAY = 9;
const HOLE_FADE = 1.2;
const MAX_HOLES = 10;

interface Hole {
  /** Middle of the hole, on the field. */
  p: Vec2;
  seed: number;
  tone: Rgb;
  key: number;
  back: HTMLCanvasElement | null;
  front: HTMLCanvasElement | null;
  /** When whoever dug it had left it; null while it is in use. */
  leftAt: number | null;
}

// -- the Slime --------------------------------------------------------------

const SLIME = { rim: [4, 31, 13], body: [15, 130, 59], low: [10, 97, 48], high: [22, 163, 74], shine: "#c4f5a6" } as const;
/** Puddles round where it will stand: across, down, size (sprite pixels). */
const PUDDLES = [
  [-86, -30, 14],
  [94, -24, 15],
  [-54, 40, 12],
  [82, 34, 12],
  [-8, -60, 11],
  [14, 54, 13],
  [2, 4, 8],
];
const SEEP = 800;
const MERGE = SEEP + 1250;
/** Its own collapse, played backwards: frame, ms. */
const STAND = [
  [7, 230],
  [4, 110],
  [3, 120],
  [2, 150],
  [1, 140],
  [0, 120],
];
const STOOD = MERGE + STAND.reduce((a, b) => a + b[1], 0);
const POOL_W = 264;
const POOL_H = 176;
const POOL_X = 128;
const POOL_Y = 92;

// -- the Bloater ------------------------------------------------------------

const SQ_CELL = 240;
const SQ_GROUND = 159;
/** The way opens first. Then: strip frame, ms (he strains at 3, 5, 6 and 8). */
const SQ_LEAD = 350;
const SQUEEZE = [
  [0, 300],
  [1, 280],
  [2, 260],
  [3, 480],
  [4, 280],
  [5, 230],
  [6, 230],
  [5, 190],
  [6, 190],
  [7, 460],
  [8, 640],
  [9, 130],
  [10, 180],
  [11, 180],
  [12, 220],
];
const sqAt = (frame: number) => {
  let t = SQ_LEAD;
  for (const [f, d] of SQUEEZE) {
    if (f === frame) return t;
    t += d;
  }
  return t;
};
const STRAINS = [sqAt(3), sqAt(5), sqAt(6), sqAt(8)];
const BURST = sqAt(9);
const LAND = sqAt(10);
const CRACKS = [
  [[-27, -36], [-38, -43], [-44, -54], [-57, -60]],
  [[27, -30], [37, -41], [50, -44], [58, -56]],
  [[-14, -55], [-18, -66], [-12, -74], [-17, -86]],
  [[17, -54], [24, -66], [21, -76], [30, -85]],
  [[-27, -14], [-37, -19], [-46, -15]],
  [[27, -12], [38, -14], [45, -22]],
];
const CRACK_AT = [STRAINS[0], STRAINS[0] + 250, STRAINS[1], STRAINS[2], STRAINS[3], STRAINS[3] + 250];
const BRICKS = [
  [-20, -56, 9, 6],
  [-4, -62, 10, 6],
  [13, -58, 9, 6],
  [-30, -44, 7, 6],
  [25, -46, 8, 6],
];
/** The scene round the gate, in art pixels: its size, and the gate's foot. */
const SC_W = 360;
const SC_H = 280;
const SC_X = 180;
const SC_Y = 160;

// ---------------------------------------------------------------------------

/** Something to draw among the bodies, by its field y. Whoever is still inside
 *  a way is drawn apart, before that way's cover. */
export interface EntranceBody {
  y: number;
  way: GateDir | null;
  draw: (ctx: Ctx) => void;
}

export interface EntranceLayers {
  /** Under every body: broken floor, puddles, rubble. */
  ground: ((ctx: Ctx) => void)[];
  bodies: EntranceBody[];
  /** The Bloater shaking the room, in art pixels. */
  shake: Vec2;
}

/** The Renderer's own unit drawing, for a stand-in walking its way in. */
export type DrawStandIn = (ctx: Ctx, u: Unit, dir8: number, pass: Passing | null) => void;

export class EntranceFx {
  private holes = new Map<string, Hole>();
  private pool = canvas(POOL_W, POOL_H);
  private poolAt = -1;
  private scene: { cv: HTMLCanvasElement; c: Ctx } | null = null;
  private squeezed = new Map<number, HTMLCanvasElement>();
  /** The gate as the Bloater left it. */
  private scars: HTMLCanvasElement | null = null;
  private wall: Rgb | null = null;

  constructor(private stage: ArenaStage) {}

  /** This frame's entrances. `frac` is how far the clock is into the next tick
   *  (0 while the fight is held), `k` the units' own enlargement. */
  layers(arrivals: readonly Arrival[], now: number, frac: number, k: number, drawUnit: DrawStandIn): EntranceLayers {
    const out: EntranceLayers = { ground: [], bodies: [], shake: { x: 0, y: 0 } };
    const busy = new Set<string>();
    for (const a of arrivals) {
      // Its own pictures load when first asked for: ask now, not when it joins.
      getPixelFrame(a.unit.defId, 0, "idle", 0);
      const t = (a.age - (a.ticks - a.shown) + frac) * TICK;
      if (t < 0) continue;
      const total = a.shown * TICK;
      busy.add(a.unit.uid);
      switch (a.kind) {
        case "grave":
          this.climb(out, a, t, now, k);
          break;
        case "puddle":
          this.puddle(out, a, t, k, drawUnit);
          break;
        case "squeeze":
          this.squeeze(out, a, t, now);
          break;
        default:
          this.walk(out, a, t, total, now, k, drawUnit);
      }
    }
    this.oldHoles(out, busy, now, k);
    // The Bloater is out: the wall stays as he left it, and the way open.
    if (this.wall && !this.scars && !arrivals.some((a) => a.kind === "squeeze")) this.keepScars();
    if (this.scars) out.ground.unshift((ctx) => this.blitScene(ctx, this.scars!));
    return out;
  }

  // -- through a way ----------------------------------------------------------

  private walk(
    out: EntranceLayers,
    a: Arrival,
    t: number,
    total: number,
    now: number,
    k: number,
    drawUnit: DrawStandIn
  ): void {
    const dir: GateDir = a.kind === "north" ? "n" : a.kind === "west" ? "w" : "e";
    const rat = a.unit.defId === "giant_rat";
    // Rats go under a portcullis that has barely moved.
    const steps = rat && this.stage.room === "depths" ? (dir === "n" ? 2 : 4) : 7;
    this.stage.open(dir, now, steps, 40, 1100);
    const lead = steps * 40 * 0.8;
    const seed = seedOf(a.unit.uid);
    const lane = (seed % 2 ? 1 : -1) * (0.4 + 0.6 * hash(seed));
    const { mouth, beyond } = this.stage.way(dir, lane, true);
    if (rat && t < lead + 260) this.eyes(out, dir, beyond, mouth, seed, t, k);
    if (t < lead) return;

    const end = a.unit.pos;
    const l1 = Math.hypot(mouth.x - beyond.x, mouth.y - beyond.y);
    const l2 = Math.hypot(end.x - mouth.x, end.y - mouth.y);
    const d = clamp01((t - lead) / (total - lead)) * (l1 + l2);
    const [p, q, u] = d < l1 ? [beyond, mouth, d / l1] : [mouth, end, l2 > 0 ? (d - l1) / l2 : 1];
    const pos = { x: p.x + (q.x - p.x) * u, y: p.y + (q.y - p.y) * u };
    const speed = (l1 + l2) / ((total - lead) / 1000);
    const hurry = Math.max(1, Math.min(1.7, speed / Math.max(30, a.unit.moveSpeed)));
    const pass = this.stage.passing(dir, pos);
    const fade = clamp01((t - lead) / 160);
    const body: Unit = {
      ...a.unit,
      pos,
      facing: q.x < p.x ? -1 : 1,
      state: "moving",
      animState: "moving",
      animTime: (t / 1000) * hurry + hash(seed),
    };
    const heading = dir8Index(q.x - p.x, q.y - p.y);
    out.bodies.push({
      y: pos.y,
      way: pass ? dir : null,
      draw: (ctx) => drawUnit(ctx, body, heading, pass ? { ...pass, alpha: pass.alpha * fade } : { dir, dark: 0, alpha: fade }),
    });
  }

  /** Eyes in the dark, just before a rat comes out. */
  private eyes(out: EntranceLayers, dir: GateDir, from: Vec2, to: Vec2, seed: number, t: number, k: number): void {
    if ((Math.floor(t / 70) + seed) % 9 === 0) return;
    const u = 0.35;
    const p = { x: from.x + (to.x - from.x) * u, y: from.y + (to.y - from.y) * u + FEET };
    out.bodies.push({
      y: p.y - 60,
      way: dir,
      draw: (ctx) =>
        inPixels(ctx, p, k, (c) => {
          for (const x of [-2, 1]) {
            c.fillStyle = "#8a2a1c";
            c.fillRect(x, -9, 1, 1);
            c.fillStyle = "#ff6a48";
            c.fillRect(x, -8, 1, 1);
          }
        }),
    });
  }

  // -- out of the ground ------------------------------------------------------

  private holeFor(a: Arrival, k: number, scale: number): Hole {
    const have = this.holes.get(a.unit.uid);
    if (have) return have;
    const C = CLIMBS[a.unit.defId] ?? CLIMBS.skeleton;
    // The last frame stands on the unit's own feet line; the hole is behind it.
    const back = ((83 - C.ground) * k) / scale;
    const p = { x: a.unit.pos.x, y: a.unit.pos.y + FEET - back };
    const hole: Hole = { p, seed: seedOf(a.unit.uid) % 97, tone: this.stage.toneAt(p), key: -1, back: null, front: null, leftAt: null };
    this.holes.set(a.unit.uid, hole);
    return hole;
  }

  private shape(h: Hole, q: number): void {
    const key = Math.round(q * 16);
    if (h.key === key) return;
    h.key = key;
    h.back = holeArt(h.tone, key / 16, h.seed, false);
    h.front = holeArt(h.tone, key / 16, h.seed, true);
  }

  private climb(out: EntranceLayers, a: Arrival, t: number, now: number, k: number): void {
    const C = CLIMBS[a.unit.defId] ?? CLIMBS.skeleton;
    const strip = picture(C.strip);
    const h = this.holeFor(a, k, this.stage.scale);
    this.shape(h, t < STIR ? 0.4 * (t / STIR) : t < STIR + 110 ? 0.75 : 1);
    h.leftAt = now;
    const stir = t < STIR && Math.floor(t / 60) % 2 ? 1 : 0;
    const { p, tone, seed } = h;
    const back = h.back!;
    const front = h.front!;
    out.ground.push((ctx) =>
      inPixels(ctx, p, k, (c) => {
        c.drawImage(back, -HOLE_W / 2 + stir, -HOLE_H / 2);
        if (t < STIR) {
          grit(c, t, { at: 90, n: 6, colors: [lit(tone, 1.4), EARTH], vx: 18, vy: 34, g: 300, seed, spread: 12, lie: 200 });
        }
      })
    );
    if (t < STIR) return;

    let u = t - STIR;
    let i = 0;
    while (i < C.frames.length - 1 && u >= C.frames[i]) u -= C.frames[i++];
    const shift = C.out[i];
    const strain = i > 1 && i < 5 && Math.floor(t / 60) % 2 ? 1 : 0;
    out.bodies.push({
      y: shift > 3 ? a.unit.pos.y : p.y - FEET + 2,
      way: null,
      draw: (ctx) =>
        inPixels(ctx, p, k, (c) => {
          const slabs = () => c.drawImage(front, -HOLE_W / 2, -HOLE_H / 2);
          if (shift > 3) {
            slabs();
            shadow(c, 0, shift + 3, 13, 4.5);
          }
          if (strip) c.drawImage(strip, i * 80, 0, 80, 80, -40 + strain, -C.ground + shift, 80, 80);
          if (shift <= 3) slabs();
          grit(c, t, { at: STIR, n: 16, colors: [lit(tone, 1.7), lit(tone, 1.2), EARTH, EARTH_LT], vx: 58, vy: 130, seed: seed + 9, spread: 9, lie: 500 });
          grit(c, t, { at: STIR + C.frames[0] + C.frames[1], n: 9, colors: [EARTH, lit(tone, 1.4)], vx: 46, vy: 80, seed: seed + 31, spread: 16, lie: 300 });
          dust(c, t, { at: STIR, r: 22, color: lit(tone, 1.5), seed });
        }),
    });
  }

  /** Holes nobody is in any more stay a while, then the floor settles. */
  private oldHoles(out: EntranceLayers, busy: Set<string>, now: number, k: number): void {
    let over = this.holes.size - MAX_HOLES;
    for (const [uid, h] of this.holes) {
      if (busy.has(uid) || h.leftAt === null) continue;
      if (over-- > 0) h.leftAt = Math.min(h.leftAt, now - HOLE_STAY);
      const fade = 1 - (now - h.leftAt - HOLE_STAY) / HOLE_FADE;
      if (fade <= 0) {
        this.holes.delete(uid);
        continue;
      }
      this.shape(h, 1);
      out.ground.push((ctx) =>
        inPixels(ctx, h.p, k, (c) => {
          c.globalAlpha = Math.min(1, fade);
          c.drawImage(h.back!, -HOLE_W / 2, -HOLE_H / 2);
          c.drawImage(h.front!, -HOLE_W / 2, -HOLE_H / 2);
        })
      );
    }
  }

  // -- out of puddles -----------------------------------------------------------

  private puddle(out: EntranceLayers, a: Arrival, t: number, k: number, drawUnit: DrawStandIn): void {
    const feet = { x: a.unit.pos.x, y: a.unit.pos.y + FEET };
    if (t < MERGE) {
      out.ground.push((ctx) => {
        this.paintPool(t);
        inPixels(ctx, feet, k, (c) => c.drawImage(this.pool.cv, -POOL_X, -POOL_Y - 6));
      });
      return;
    }
    if (t >= STOOD) {
      const body: Unit = { ...a.unit, state: "idle", animState: "idle", animTime: (t - STOOD) / 1000 };
      out.bodies.push({ y: a.unit.pos.y, way: null, draw: (ctx) => drawUnit(ctx, body, 0, { dir: "n", dark: 0, alpha: 1 }) });
    } else {
      let u = t - MERGE;
      let i = 0;
      while (i < STAND.length - 1 && u >= STAND[i][1]) u -= STAND[i++][1];
      const f = getPixelFrame("slime", 0, "dead", (STAND[i][0] + 0.5) / 8);
      out.bodies.push({
        y: a.unit.pos.y,
        way: null,
        draw: (ctx) =>
          inPixels(ctx, feet, k, (c) => {
            shadow(c, 0, -3, 20, 6);
            if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
          }),
      });
    }
    out.bodies.push({
      y: a.unit.pos.y + 1,
      way: null,
      draw: (ctx) =>
        inPixels(ctx, feet, k, (c) =>
          grit(c, t, { at: MERGE + 340, y: -6, n: 9, colors: [SLIME.body, SLIME.high, SLIME.low], vx: 60, vy: 95, seed: 5, spread: 14, lie: 250 })
        ),
    });
  }

  /** The puddles and what runs between them, as one slick with one edge. */
  private paintPool(t: number): void {
    const step = Math.floor(t / 40);
    if (step === this.poolAt) return;
    this.poolAt = step;
    const at = (time: number) =>
      PUDDLES.map(([x, y, r], i) => {
        const u = ease((time - SEEP - i * 70) / (MERGE - 120 - SEEP - i * 70)) ** 1.25;
        const grown = ease((time - i * 70) / 620);
        const arc = Math.sin(u * Math.PI);
        return { x: x * (1 - u) + arc * 8 * (i % 2 ? 1 : -1), y: y * (1 - u), r: r * grown * (1 - 0.22 * arc) * (1 - 0.32 * u), u };
      });
    const blobs = at(t);
    const all = blobs.map((b) => ({ x: b.x, y: b.y, r: b.r }));
    for (let k = 1; k < 4; k++) {
      at(t - k * 75).forEach((p, i) => {
        if (blobs[i].u > 0.05 && blobs[i].u < 0.98) all.push({ x: p.x, y: p.y, r: blobs[i].r * (0.62 - 0.13 * k) });
      });
    }
    const field = new Float32Array(POOL_W * POOL_H);
    for (const b of all) {
      if (b.r <= 0.6) continue;
      const reach = b.r * 4.5;
      const y0 = Math.max(0, Math.floor(POOL_Y + b.y - reach * 0.48));
      const y1 = Math.min(POOL_H - 1, Math.ceil(POOL_Y + b.y + reach * 0.48));
      const x0 = Math.max(0, Math.floor(POOL_X + b.x - reach));
      const x1 = Math.min(POOL_W - 1, Math.ceil(POOL_X + b.x + reach));
      for (let y = y0; y <= y1; y++) {
        for (let x = x0; x <= x1; x++) {
          const dx = x - POOL_X - b.x;
          const dy = y - POOL_Y - b.y;
          const wob = 1 + 0.13 * Math.sin(Math.atan2(dy * 2, dx) * 3 + b.r + t / 260);
          field[y * POOL_W + x] += (b.r * b.r * wob) / (dx * dx + (dy / 0.48) ** 2 + 1);
        }
      }
    }
    const c = this.pool.c;
    const im = c.createImageData(POOL_W, POOL_H);
    const on = (x: number, y: number) => x >= 0 && y >= 0 && x < POOL_W && y < POOL_H && field[y * POOL_W + x] > 1;
    const heap = ease((t - MERGE + 260) / 260) > 0.2;
    for (let y = 0; y < POOL_H; y++) {
      for (let x = 0; x < POOL_W; x++) {
        if (!on(x, y)) continue;
        const f = field[y * POOL_W + x];
        const edge = !on(x - 1, y) || !on(x + 1, y) || !on(x, y - 1) || !on(x, y + 1);
        const col = edge
          ? SLIME.rim
          : !on(x, y + 2) || (f > 3.2 && heap)
            ? SLIME.low
            : !on(x, y - 2) || !on(x - 3, y - 1)
              ? SLIME.high
              : SLIME.body;
        im.data.set([col[0], col[1], col[2], 255], (y * POOL_W + x) * 4);
      }
    }
    c.putImageData(im, 0, 0);
    blobs.forEach((b, i) => {
      if (b.r <= 4 || (b.u >= 0.72 && i !== 6)) return;
      const x = POOL_X + b.x;
      const y = POOL_Y + b.y;
      c.fillStyle = SLIME.shine;
      c.fillRect(Math.floor(x - b.r * 0.35), Math.floor(y - b.r * 0.2), 2, 1);
      const beat = Math.floor(t / 90 + i * 5) % 14;
      if (beat < 4 && b.u < 0.1) {
        const w = beat > 1 ? 2 : 1;
        c.fillStyle = css(beat === 3 ? SLIME.body : SLIME.high);
        const bx = Math.floor(x + b.r * 0.3);
        const by = Math.floor(y);
        for (const [dx, dy] of [[0, -1], [-w, 0], [w, 0], [0, 1]]) c.fillRect(bx + dx, by + dy, 1, 1);
      }
    });
  }

  // -- stuck in the gate ----------------------------------------------------------

  private blitScene(ctx: Ctx, cv: HTMLCanvasElement): void {
    const st = this.stage;
    const m = ctx.getTransform();
    const p = st.farFoot();
    const k = st.pixel;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(cv, Math.round(m.a * p.x + m.e - SC_X * k), Math.round(m.d * p.y + m.f - SC_Y * k), SC_W * k, SC_H * k);
    ctx.restore();
  }

  /** One frame of him: what is still behind the wall's face is dark, and cut off
   *  where the wall stands in front of it. */
  private sqFrame(f: number): HTMLCanvasElement | null {
    const have = this.squeezed.get(f);
    if (have) return have;
    const img = picture("bloater_squeeze");
    const deep = picture("bloater_squeeze_y");
    if (!img || !deep) return null;
    const N = SQ_CELL;
    const read = (src: HTMLImageElement) => {
      const { c } = canvas(N, N);
      c.drawImage(src, f * N, 0, N, N, 0, 0, N, N);
      return c.getImageData(0, 0, N, N);
    };
    const front = read(img);
    const y = read(deep).data;
    const back = new ImageData(new Uint8ClampedArray(front.data), N, N);
    const dim = f === 0 ? 0.5 : f === 1 ? 0.8 : 1;
    for (let i = 0; i < N * N; i++) {
      const d = y[i * 4] / 200;
      if (d <= 0.03) {
        back.data[i * 4 + 3] = 0;
        continue;
      }
      front.data[i * 4 + 3] = 0;
      const dk = Math.max(0.12, 1 - d * 1.15) * dim;
      for (let ch = 0; ch < 3; ch++) back.data[i * 4 + ch] *= dk;
    }
    const b = canvas(N, N);
    b.c.putImageData(back, 0, 0);
    b.c.globalCompositeOperation = "destination-out";
    this.stage.farCover(b.c, N / 2, SQ_GROUND);
    const o = canvas(N, N);
    o.c.drawImage(b.cv, 0, 0);
    const fr = canvas(N, N);
    fr.c.putImageData(front, 0, 0);
    o.c.drawImage(fr.cv, 0, 0);
    this.squeezed.set(f, o.cv);
    return o.cv;
  }

  private paintCracks(c: Ctx, t: number): void {
    CRACKS.forEach((pts, i) => {
      const g = clamp01((t - CRACK_AT[i]) / 260);
      if (g <= 0) return;
      const n = (pts.length - 1) * 12;
      for (let k = 0; k < n * g; k++) {
        const j = Math.floor(k / 12);
        const u = k / 12 - j;
        const x = Math.floor(pts[j][0] + (pts[j + 1][0] - pts[j][0]) * u + (k % 5 === 2 ? 1 : 0));
        const y = Math.floor(pts[j][1] + (pts[j + 1][1] - pts[j][1]) * u);
        c.fillStyle = "rgba(0,0,0,0.72)";
        c.fillRect(x, y, 1, 1);
        if (k < n * 0.6) {
          c.fillStyle = "rgba(0,0,0,0.5)";
          c.fillRect(x + 1, y, 1, 1);
        }
        c.fillStyle = "rgba(255,255,255,0.10)";
        c.fillRect(x - 1, y, 1, 1);
      }
    });
    if (t <= BURST) return;
    for (const [x, y, w, h] of BRICKS) {
      c.fillStyle = css(lit(this.wall!, 0.42));
      c.fillRect(x - Math.floor(w / 2), y, w, h);
      c.fillStyle = "rgb(14,12,16)";
      c.fillRect(x - Math.floor(w / 2), y, w, 1);
      c.fillRect(x - Math.floor(w / 2), y, 1, h);
    }
  }

  private paintStones(c: Ctx, t: number, lying: boolean): void {
    const wall = this.wall!;
    BRICKS.forEach(([x, y, w, h], i) => {
      const s = (t - BURST) / 1000;
      const vx = [-96, 64, 118, -128, 150][i];
      const flight = 0.6 + 0.05 * i;
      const q = Math.min(s, flight);
      const down = [62, 84, 50, 40, 34][i];
      if (s >= 0 && s >= flight === lying) {
        const px = Math.round(x + vx * q);
        const py = Math.round(y + (down - y) * (q / flight) - 150 * (q / flight) * (1 - q / flight));
        const turned = s < flight && Math.floor(t / 70) % 2;
        const a = turned ? h : w;
        const b = turned ? w : h;
        const x0 = px - Math.floor(a / 2);
        const y0 = py - b;
        c.fillStyle = "rgb(18,15,20)";
        c.fillRect(x0 - 1, y0, a + 2, b);
        c.fillRect(x0, y0 - 1, a, b + 2);
        c.fillStyle = css(lit(wall, 1.12));
        c.fillRect(x0, y0, a, b);
        c.fillStyle = css(lit(wall, 1.5));
        c.fillRect(x0, y0, a, 1);
        c.fillStyle = css(lit(wall, 0.7));
        c.fillRect(x0, y0 + b - 1, a, 1);
      }
      dust(c, t, { at: BURST + flight * 1000, x: x + vx * flight, y: down, n: 4, r: 8, color: lit(wall, 1.3), seed: i + 3, life: 360 });
    });
  }

  private keepScars(): void {
    const { cv, c } = canvas(SC_W, SC_H);
    c.translate(SC_X, SC_Y);
    this.paintCracks(c, 1e6);
    this.paintStones(c, 1e6, true);
    this.scars = cv;
  }

  private squeeze(out: EntranceLayers, a: Arrival, t: number, now: number): void {
    const st = this.stage;
    st.open("n", now, 7, 45, 1e7); // it will not shut again after this
    if (!this.wall) {
      const f = st.farFoot();
      this.wall = st.toneAt({ x: f.x - (40 * st.pixel) / st.scale, y: f.y - (40 * st.pixel) / st.scale });
    }
    if (!this.scene) this.scene = canvas(SC_W, SC_H);
    const { cv, c } = this.scene;

    let u = t - SQ_LEAD;
    let i = 0;
    while (i < SQUEEZE.length - 1 && u >= SQUEEZE[i][1]) u -= SQUEEZE[i++][1];
    const f = SQUEEZE[i][0];
    // He lands where the fight will find him, however the window is cut.
    const feet = ((a.unit.pos.y + FEET - st.farFoot().y) * st.scale) / st.pixel;
    const extra = Math.round((feet - 37) * clamp01((t - BURST) / (LAND + 120 - BURST)));

    const shakes = t > BURST && t < BURST + 110
      ? { x: 1, y: 2 }
      : t >= LAND && t < LAND + 240
        ? { x: 0, y: Math.floor(t / 60) % 2 ? 2 : -1 }
        : t > STRAINS[3] + 200 && t < BURST
          ? { x: Math.floor(t / 60) % 2, y: 0 }
          : { x: 0, y: 0 };
    out.shake = shakes;

    const wall = this.wall;
    out.bodies.push({
      y: t < BURST ? -1000 : a.unit.pos.y - 2,
      way: null,
      draw: (ctx) => {
        c.setTransform(1, 0, 0, 1, 0, 0);
        c.clearRect(0, 0, SC_W, SC_H);
        c.setTransform(1, 0, 0, 1, SC_X, SC_Y);
        this.paintCracks(c, t);
        if (t > BURST) this.paintStones(c, t, true);
        dust(c, t, { at: BURST, y: -30, n: 16, r: 66, color: lit(wall, 1.4), seed: 8, life: 700, up: 10 });
        if (t >= SQ_LEAD) {
          const body = this.sqFrame(f);
          const jolt = (f === 3 || f === 8) && Math.floor(t / 60) % 2 ? 1 : 0;
          if (f >= 9) shadow(c, 0, 37 + extra - 6 - (f === 9 ? 14 : 0), 44, 13);
          if (body) c.drawImage(body, -SQ_CELL / 2 + jolt, -SQ_GROUND + extra);
        }
        STRAINS.forEach((at, j) =>
          grit(c, t, { at: at + 60, x: j % 2 ? 20 : -20, y: -52, n: 7 + j, colors: [lit(wall, 1.3), lit(wall, 0.8)], vx: 14, vy: 8, g: 260, seed: j * 17 + 2, spread: 14, lie: 60 })
        );
        if (t > BURST) this.paintStones(c, t, false);
        dust(c, t, { at: LAND, y: 35 + extra, n: 12, r: 62, color: lit(wall, 1.3), seed: 21, life: 560 });
        this.blitScene(ctx, cv);
      },
    });
  }
}
