// ============================================================================
// EntranceForge — how the Deep Forge comes in (drawn for engine/EntranceFx).
// The user picked every one of these from a list, with one rule added: nothing
// may appear out of thin air.
//
//   chain   the Clockwork Spider: let down out of the dark, lets go, scuttles
//   crate   the Forge Sentry: an iron crate drops and falls open round it
//   scrap   the Animated Armor: thrown in through the gate as scrap, puts itself on
//   core    the Ancient Automaton: its core floats in and calls its parts, which
//           fly in through the side gates
//   melt    the Forge Golem: the shut gate glows, sags, and is torn open
//
// Drawings of their time `t` (ms), in whole sprite pixels round the feet. The
// poses are strips from the units' own models (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import type { ArenaStage } from "@/engine/ArenaStage";
import type { Stand } from "@/engine/EntranceGrove";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { canvas, clamp01, css, dust, ease, grit, hash, inPixels, lit, picture, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

type Clip = readonly (readonly [number, number])[];
const lasts = (clip: Clip, until = Infinity): number => {
  let ms = 0;
  for (const [f, d] of clip) {
    if (f === until) break;
    ms += d;
  }
  return ms;
};
const STILL: Vec2 = { x: 0, y: 0 };
const shiver = (t: number) => (Math.floor(t / 60) % 2 ? 1 : 0);
/** Soot and old mortar, whatever the floor. */
const SOOT: Rgb = [120, 112, 108];
const SPARK: readonly Rgb[] = [[255, 246, 214], [255, 190, 84], [240, 110, 30]];

// -- the Clockwork Spider ---------------------------------------------------

/** The ring on its back, from the ground point, while it hangs. */
const RING = { x: 0, y: -40 };
/** How high it hangs, and when: it comes down in three jerks. */
const DOWN: readonly (readonly [number, number])[] = [[60, 330], [330, 132], [410, 128], [610, 62], [690, 58], [850, 25], [900, 22]];
const LETS_GO = 1080;
export const CHAIN_LANDS = LETS_GO + 100;
const SETTLES: Clip = [[6, 80], [7, 70], [8, 70], [9, 110], [10, 60], [11, 1]];

function hangsAt(t: number): number {
  if (t >= LETS_GO) return DOWN[DOWN.length - 1][1] * (1 - clamp01((t - LETS_GO) / (CHAIN_LANDS - LETS_GO)) ** 2);
  for (let i = 1; i < DOWN.length; i++) {
    const [t0, h0] = DOWN[i - 1];
    const [t1, h1] = DOWN[i];
    if (t < t1) return h0 + (h1 - h0) * ease((t - t0) / (t1 - t0));
  }
  return DOWN[DOWN.length - 1][1];
}

/** Links from (x, y) up out of sight. */
function links(c: Ctx, x: number, y: number, slip: number): void {
  for (let i = 0; i < 120; i++) {
    const at = Math.round(y - i * 5 - slip);
    c.fillStyle = "#16141a";
    c.fillRect(x - 1, at - 4, 3, 4);
    c.fillStyle = i % 2 ? "#8b909c" : "#5d616c";
    c.fillRect(x, at - 4, 1, 3);
    if (i % 2) {
      c.fillStyle = "#b9bfca";
      c.fillRect(x - 1, at - 3, 1, 1);
    }
  }
}

export function chain(t: number, tone: Rgb, seed: number): Stand {
  const h = hangsAt(t);
  const swing = t < LETS_GO ? Math.round(2.2 * Math.sin(t / 150) * (1 - 0.5 * clamp01(t / LETS_GO))) : 0;
  const f = t < LETS_GO ? (t > 990 ? 4 : t > 860 ? 3 : swing > 0 ? 1 : swing < 0 ? 2 : 0) : t < CHAIN_LANDS ? 5 : frameAt(SETTLES, t - CHAIN_LANDS);
  const near = clamp01(1 - h / 200);
  return {
    shake: STILL,
    under: (c) => {
      if (t > 160) shadow(c, 0, -1, 5 + 9 * near, 2 + 2.6 * near);
    },
    body: (c) => {
      if (t < LETS_GO) links(c, RING.x + swing, RING.y - Math.round(h), 0);
      else {
        const s = (t - LETS_GO) / 1000;
        const up = 22 + 260 * s + 900 * s * s;
        if (up < 420) links(c, RING.x + Math.round(3 * Math.sin(t / 45)), RING.y - Math.round(up), 0);
      }
      cell(c, "clockwork_spider_s_chain", f, 0, swing, -Math.round(h));
      // What the chain shakes loose up there.
      for (let i = 0; i < 9; i++) {
        const s = (t - 40 - 700 * hash(seed + i * 3)) / 420;
        if (s <= 0 || s >= 1) continue;
        c.fillStyle = css(lit(SOOT, i % 2 ? 1 : 0.7));
        c.fillRect(Math.round((hash(seed + i) - 0.5) * 26), Math.round(-260 * (1 - s * s)), 1, 2);
      }
      dust(c, t, { at: CHAIN_LANDS, n: 6, r: 19, color: lit(tone, 1.6), seed, life: 380 });
      grit(c, t, { at: CHAIN_LANDS, n: 6, colors: [SPARK[0], SPARK[1]], vx: 60, vy: 60, seed, spread: 16 });
    },
  };
}

// -- the Forge Sentry -------------------------------------------------------

export const CRATE_LANDS = 520;
const CRATE_DROP = 330;
const UNPACKS: Clip = [
  [2, 80], [3, 100], [4, 170], [5, 230], [6, 110], [7, 80], [8, 80], [9, 90],
  [10, 170], [11, 110], [12, 180], [13, 140], [14, 130], [15, 100], [16, 130], [17, 1],
];
const FLAT = CRATE_LANDS + lasts(UNPACKS, 9);
const EMPTY = CRATE_LANDS + lasts(UNPACKS, 10);
const WOOD: Rgb = [112, 78, 50];

/** The crate's sides and lid as they lie there afterwards (a "hole" of the kind
 *  EntranceFx keeps for a while: its middle is the ground point). */
export function crateArt(_tone: Rgb, _q: number, _seed: number, front: boolean): HTMLCanvasElement {
  const img = picture("sentry_crate_open");
  const n = img?.height ?? 112;
  const { cv, c } = canvas(n, 2 * (n - 8));
  if (img && !front) c.drawImage(img, 0, 0);
  return cv;
}
/** From when on the crate is only what lies on the floor. */
export const crateOpen = (t: number): boolean => t >= EMPTY;

export function crate(t: number, tone: Rgb, seed: number): Stand {
  const fell = clamp01((t - 130) / (CRATE_LANDS - 130));
  const f = t < CRATE_LANDS ? (Math.floor(t / 100) % 2 ? 1 : 0) : frameAt(UNPACKS, t - CRATE_LANDS);
  const hit = t - CRATE_LANDS;
  return {
    shake: { x: 0, y: hit > 0 && hit < 150 ? shiver(t) : 0 },
    under: (c) => {
      if (t < CRATE_LANDS) shadow(c, 0, -1, 8 + 15 * fell, 3 + 4 * fell);
      else if (t < EMPTY) shadow(c, 0, -1, 24, 7);
      else shadow(c, 0, -1, 13, 4.5);
    },
    body: (c) => {
      if (t > 130) cell(c, "sentry_s_crate", f, 0, 0, t < CRATE_LANDS ? -Math.round(CRATE_DROP * (1 - fell * fell)) : 0);
      dust(c, t, { at: CRATE_LANDS, n: 11, r: 34, color: lit(tone, 1.6), seed, life: 560 });
      grit(c, t, { at: CRATE_LANDS, n: 12, colors: [WOOD, lit(WOOD, 1.5), lit(tone, 1.7)], vx: 90, vy: 110, seed, spread: 22, lie: 500 });
      dust(c, t, { at: FLAT, n: 12, r: 44, color: lit(tone, 1.5), seed: seed + 5, life: 480 });
      // Steam, once there is a fire in it again.
      for (let i = 0; i < 8; i++) {
        const s = (t - EMPTY - 280 - 90 * i) / 420;
        if (s <= 0 || s >= 1) continue;
        c.fillStyle = `rgba(214,216,222,${(0.6 * (1 - s)).toFixed(2)})`;
        const r = 1 + Math.round(2 * s);
        c.fillRect(Math.round(10 + (hash(seed + i) - 0.5) * 5 + 5 * s), Math.round(-40 - 20 * s), r, r);
      }
    },
  };
}

// The same crate for an Engineer's turret (engine/SummonFx). It comes down in the middle of a
// fight, and shoots from the moment it is there: so all of it takes less than a second.
const QUICK_LANDS = 230;
const UNPACKS_QUICK: Clip = [[2, 45], [3, 35], [5, 50], [6, 45], [7, 45], [8, 45], [9, 50], [11, 60], [14, 60], [15, 60], [17, 1]];
const QUICK_FLAT = QUICK_LANDS + lasts(UNPACKS_QUICK, 9);
const EARTH: Rgb = [168, 152, 128];
export const QUICK_CRATE = {
  /** Its sides are down far enough to shoot out of it. */
  open: QUICK_LANDS + lasts(UNPACKS_QUICK, 7),
  /** What is left of the crate lies on the floor. */
  empty: QUICK_LANDS + lasts(UNPACKS_QUICK, 11),
  /** It stands on its own feet. */
  out: QUICK_LANDS + lasts(UNPACKS_QUICK, 17),
  pictures: ["sentry_s_crate", "sentry_crate_open"],
} as const;
/** @param drop from how high it falls (sprite pixels): out of sight. */
export function quickCrate(c: Ctx, t: number, drop: number, seed: number): void {
  const fell = clamp01(t / QUICK_LANDS);
  if (t < QUICK_CRATE.out) shadow(c, 0, -1, t < QUICK_LANDS ? 8 + 15 * fell : t < QUICK_CRATE.empty ? 24 : 13, t < QUICK_LANDS ? 3 + 4 * fell : t < QUICK_CRATE.empty ? 7 : 4.5);
  const f = t < QUICK_LANDS ? (Math.floor(t / 100) % 2 ? 1 : 0) : frameAt(UNPACKS_QUICK, t - QUICK_LANDS);
  if (t < QUICK_CRATE.out) cell(c, "sentry_s_crate", f, 0, 0, -Math.round(drop * (1 - fell * fell)));
  dust(c, t, { at: QUICK_LANDS, n: 9, r: 30, color: EARTH, seed, life: 420 });
  grit(c, t, { at: QUICK_LANDS, n: 10, colors: [WOOD, lit(WOOD, 1.5), EARTH], vx: 90, vy: 110, seed, spread: 22, lie: 300 });
  dust(c, t, { at: QUICK_FLAT, n: 9, r: 38, color: EARTH, seed: seed + 5, life: 380 });
}
/** The boards that stay behind. */
export function quickBoards(c: Ctx): void {
  const img = picture("sentry_crate_open");
  if (img) c.drawImage(img, -(img.width >> 1), -(img.height - 8));
}

// -- the Animated Armor -----------------------------------------------------

/** The gate is up, and somebody throws. */
export const THROWN = 250;
export const SCRAP_LANDS = 860;
const DONS: Clip = [
  [4, 70], [5, 120], [6, 260], [7, 60], [6, 60], [7, 50], [6, 50], [7, 40], [6, 40], [7, 40], [8, 230], [9, 200],
  [10, 120], [11, 100], [12, 100], [13, 100], [14, 130], [15, 130], [16, 110], [17, 110], [18, 170], [19, 1],
];
export const SCRAP_STIRS = SCRAP_LANDS + lasts(DONS, 8);
const TIGHT = SCRAP_LANDS + lasts(DONS, 18);
const GHOST: readonly Rgb[] = [[224, 246, 255], [125, 211, 252], [56, 130, 190]];

/** How far along the throw is (0..1), and how high, in sprite pixels. */
export function thrown(t: number): { u: number; up: number } {
  const u = clamp01((t - THROWN) / (SCRAP_LANDS - THROWN));
  // Flat out under the lintel first; it only rises once it is through.
  return { u, up: Math.round(16 * Math.sin(Math.PI * clamp01((u - 0.2) / 0.8))) };
}

export function scrap(c: Ctx, t: number, dark: number, tone: Rgb, seed: number): void {
  const { u, up } = thrown(t);
  if (u < 1) {
    if (!dark) shadow(c, 0, -1, 12 + 6 * u, 4 + 2 * u);
    cell(c, "animated_armor_s_scrap", Math.min(3, Math.floor(u * 4)), dark, 0, -up);
    return;
  }
  const f = frameAt(DONS, t - SCRAP_LANDS);
  shadow(c, 0, -1, f < 10 ? 34 - 2 * Math.max(0, f - 5) * (f > 8 ? 2 : 0) : 13, f < 10 ? 10 : 4.5);
  cell(c, "animated_armor_s_scrap", f);
  dust(c, t, { at: SCRAP_LANDS, n: 10, r: 40, color: lit(tone, 1.55), seed, life: 520 });
  grit(c, t, { at: SCRAP_LANDS, n: 9, colors: [SPARK[0], SPARK[1], lit(tone, 1.8)], vx: 90, vy: 70, seed, spread: 30 });
  grit(c, t, { at: SCRAP_LANDS + 90, n: 6, colors: [SPARK[1]], vx: 60, vy: 50, seed: seed + 4, spread: 34 });
  // Cold light creeps in from the edge of the heap to the middle.
  for (let i = 0; i < 26; i++) {
    const s = (t - SCRAP_STIRS - 760 * hash(seed + i * 2.3)) / 380;
    if (s <= 0 || s >= 1) continue;
    const a = TAU * hash(seed + i * 5.1);
    const r = 40 * (1 - ease(s));
    c.fillStyle = css(GHOST[s < 0.35 ? 2 : s < 0.8 ? 1 : 0]);
    c.fillRect(Math.round(Math.cos(a) * r), Math.round(-3 + Math.sin(a) * r * 0.35 - 26 * s * s), 1, 1);
  }
  if (t > TIGHT)
    for (let i = 0; i < 12; i++) {
      const s = (t - TIGHT) / (260 + 200 * hash(seed + i));
      if (s >= 1) continue;
      const a = (TAU * (i + hash(seed + i))) / 12;
      c.fillStyle = css(GHOST[s < 0.4 ? 0 : 1]);
      c.fillRect(Math.round(Math.cos(a) * (10 + 14 * s)), Math.round(-24 + Math.sin(a) * (16 + 12 * s)), 1, 1);
    }
}

// -- the Ancient Automaton --------------------------------------------------

const GOLD: readonly Rgb[] = [[255, 251, 230], [255, 216, 107], [217, 142, 50]];
export const PART = 72;
interface Part {
  /** Its row in the sheet, and its middle in the still, from the ground point. */
  row: number;
  x: number;
  y: number;
  /** When it sets off, and when it locks on. */
  from: number;
  to: number;
  side: "w" | "e";
}
/** The core first: it hovers there a moment before it calls. */
export const CORE_IN = { from: 260, to: 1040 };
const CALLS = 1160;
export const PARTS: readonly Part[] = [
  { row: 1, x: 11, y: -12, from: 1240, to: 1880, side: "e" },
  { row: 2, x: -11, y: -14, from: 1240, to: 1880, side: "w" },
  { row: 3, x: 0, y: -28, from: 1520, to: 2160, side: "w" },
  { row: 4, x: 0, y: -49, from: 1780, to: 2430, side: "e" },
  { row: 5, x: 30, y: -40, from: 2080, to: 2740, side: "e" },
  { row: 6, x: -30, y: -40, from: 2260, to: 2930, side: "w" },
  { row: 7, x: 0, y: -72, from: 2620, to: 3320, side: "w" },
];
/** Where the core hangs in the chest. */
export const CORE_AT = { x: 0, y: -45 };
const JOINS: readonly (readonly [number, number])[] = [
  [CORE_IN.to, 0], [CALLS + 420, 1], [1880, 2], [1990, 3], [2160, 4], [2430, 5], [2560, 6], [2740, 7], [2930, 8], [3050, 9], [3320, 10], [3560, 11], [3840, 12], [4020, 13],
];

/** The core alone, or a part on its way: `s` is how far it has come (0..1). */
export function corePart(c: Ctx, row: number, t: number, s: number, dark: number): void {
  const img = picture("ancient_automaton_parts");
  if (!img) return;
  // One slow turn and a half; it hangs straight again as it arrives.
  const f = row === 0 ? Math.floor(t / 110) % 4 : s > 0.86 ? 3 : Math.floor(s * 7) % 4;
  c.save();
  c.globalAlpha *= 1 - 0.75 * dark;
  c.drawImage(img, f * PART, row * PART, PART, PART, -PART / 2, -PART / 2, PART, PART);
  c.restore();
}

/** Bits of gold left hanging in the air behind something that flies: `at(s)`
 *  is where it was, from the feet, when it had come `s` of its way. */
export function goldTrail(c: Ctx, t: number, from: number, to: number, seed: number, at: (s: number) => Vec2): void {
  for (let i = 0; i < 16; i++) {
    const born = from + ((to - from) * (i + 0.6 * hash(seed + i))) / 16;
    const s = (t - born) / 420;
    if (s <= 0 || s >= 1) continue;
    const p = at((born - from) / (to - from));
    c.fillStyle = css(GOLD[s < 0.3 ? 0 : s < 0.65 ? 1 : 2]);
    c.fillRect(Math.round(p.x + (hash(seed + i * 3) - 0.5) * 10), Math.round(p.y + (hash(seed + i * 7) - 0.5) * 10 + 7.5 * s), s < 0.4 ? 2 : 1, 1);
  }
}

export function core(t: number, tone: Rgb, seed: number): Stand {
  let f = -1;
  for (const [at, k] of JOINS) if (t >= at) f = k;
  const locks = PARTS.map((p) => p.to);
  const blaze = t - 3840;
  return {
    shake: { x: 0, y: locks.some((l) => t > l && t < l + 70) || (blaze > 0 && blaze < 120) ? shiver(t) : 0 },
    under: (c) => {
      if (t > CORE_IN.to) shadow(c, 0, -1, f < 2 ? 6 : f < 5 ? 15 : 26, f < 2 ? 2.4 : f < 5 ? 5.4 : 8.4);
      // It calls: rings of gold over the floor, out to the gates.
      for (let r = 0; r < 3; r++) {
        const s = (t - CALLS - r * 170) / 620;
        if (s <= 0 || s >= 1) continue;
        const rad = 12 + 120 * ease(s);
        const n = Math.round(rad * 2.2);
        for (let i = 0; i < n; i++) {
          if (hash(i * 3.7 + r) < 0.3 + s * 0.45) continue;
          const a = (TAU * i) / n;
          c.fillStyle = css(GOLD[s < 0.3 ? 0 : s < 0.65 ? 1 : 2]);
          c.fillRect(Math.round(Math.cos(a) * rad), Math.round(-1 + Math.sin(a) * rad * 0.4), 2, 1);
        }
      }
    },
    body: (c) => {
      if (f >= 0) cell(c, "ancient_automaton_s_core", f, 0, 0, f < 2 ? Math.round(2.1 * Math.sin(t / 170)) : 0);
      for (const p of PARTS) grit(c, t, { at: p.to, x: p.x, y: p.y, n: 7, colors: [GOLD[0], GOLD[1]], vx: 60, vy: 40, g: 240, seed: seed + p.row, spread: 10 });
      dust(c, t, { at: PARTS[0].to, n: 9, r: 30, color: lit(tone, 1.5), seed, life: 420 });
      if (blaze > 0 && blaze < 420)
        for (let i = 0; i < 26; i++) {
          const s = blaze / (240 + 180 * hash(seed + i));
          if (s >= 1) continue;
          const a = (TAU * (i + hash(seed + i * 3))) / 26;
          c.fillStyle = css(GOLD[s < 0.4 ? 0 : 1]);
          c.fillRect(Math.round(Math.cos(a) * (24 + 33 * s)), Math.round(-48 + Math.sin(a) * (36 + 27 * s)), 1, 1);
        }
    },
  };
}

// -- the Forge Golem --------------------------------------------------------

/** Cold iron to white heat. */
const HEAT: readonly Rgb[] = [[46, 14, 10], [110, 24, 10], [190, 48, 12], [246, 118, 24], [255, 190, 84], [255, 246, 214]];
const heatOf = (h: number): Rgb => {
  const u = clamp01(h) * (HEAT.length - 1);
  return HEAT[Math.min(HEAT.length - 1, Math.round(u))];
};
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const grain = (x: number, y: number) => (BAYER[((y & 3) << 2) | (x & 3)] - 7.5) / 16;

/** When each picture of the strip is up. */
const TEARS: Clip = [[0, 760], [1, 490], [2, 260], [3, 330], [4, 400], [5, 290], [6, 290], [7, 270], [8, 180], [9, 110]];
const T = (f: number) => lasts(TEARS, f);
export const STRIDES = lasts(TEARS);
export const STANDS_AT = STRIDES + 1500;
const ROARS: Clip = [[10, 130], [11, 170], [12, 110], [13, 110], [12, 110], [13, 110], [12, 110], [13, 110], [14, 170], [15, 1]];
export const MELT_ROARS = STANDS_AT + 300;
/** When the gate gives, and when he is through it. */
export const MELT_TEARS = T(3);
export const MELT_OUT = T(7);
/** Half the gap between his hands, in sprite pixels, at each of those. */
const GAP: readonly (readonly [number, number])[] = [
  [T(2) - 60, 0], [T(2), 3], [T(3) - 40, 4], [T(3) + 20, 12], [T(4) - 40, 14], [T(4) + 40, 30], [T(5), 44],
];

/** The hole he leaves: half as wide, and as high, as it is on the way out. */
const HOLE_HALF = 42;
const HOLE_HIGH = 84;
const SC = { w: 176, h: 150, x: 88, y: 112 };

const along = (keys: readonly (readonly [number, number])[], t: number): number => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t0, v0] = keys[i - 1];
    const [t1, v1] = keys[i];
    if (t < t1) return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0));
  }
  return keys[keys.length - 1][1];
};

/** The far gate of one room while it melts, and as it stays afterwards. */
export class GateMelt {
  private door: { cv: HTMLCanvasElement; d: ImageData; x: number; y: number } | null = null;
  private sheet: ReturnType<typeof canvas> | null = null;
  private hole = canvas(SC.w, SC.h);
  private rim = canvas(SC.w, SC.h);
  private deep = canvas(160, 160);
  private holeKey = "";
  private sheetKey = -1;
  /** When he was through, by the wall clock: the metal cools from then on. */
  private coolFrom: number | null = null;

  constructor(private stage: ArenaStage) {}

  /** Is there a gate here that can melt? (Not trees, not an open arch.) */
  ready(): boolean {
    if (this.door) return true;
    const got = this.stage.farDoor();
    if (!got) return false;
    this.door = { ...got, d: got.cv.getContext("2d")!.getImageData(0, 0, got.cv.width, got.cv.height) };
    this.sheet = canvas(got.cv.width + 24, got.cv.height + 14);
    return true;
  }

  /** The gate's iron, glowing from the middle outward, sagging, and pulled
   *  apart. In the wall's own (art) pixels. */
  private paintDoor(t: number, k: number): void {
    const step = Math.floor(t / 45);
    if (this.sheetKey === step) return;
    this.sheetKey = step;
    const { d, x: x0, y: y0 } = this.door!;
    const { cv, c } = this.sheet!;
    const im = c.createImageData(cv.width, cv.height);
    // From sprite pixels to the wall's.
    const gap = (along(GAP, t) * k) / this.stage.pixel;
    const hw = d.width / 2;
    const heat = 1.5 * ease(t / 1350);
    const sag = clamp01((t - 1000) / 1500);
    if (gap < hw)
      for (let ay = 0; ay < cv.height; ay++) {
        if (y0 + ay > 2) break;
        for (let ax = 0; ax < cv.width; ax++) {
          // Pulled to the sides it bunches up; from each spot back to the iron
          // that has come there, so that no holes open in it.
          const x = ax - 12 - hw + 0.5;
          const dx = ((Math.abs(x) - gap) / (1 - gap / hw)) * (x < 0 ? -1 : 1);
          if (Math.abs(x) < gap || Math.abs(dx) >= hw) continue;
          const sx = Math.min(d.width - 1, Math.floor(dx + hw));
          const run = sag * sag * (10 + 34 * hash(Math.floor(sx / 2) * 3.1 + 4)) * (1 - 0.4 * (Math.abs(dx) / hw));
          const sy = Math.floor((ay - 0.35 * run) / (1 + (0.65 * run) / d.height));
          if (sy < 0) continue;
          const i = (Math.min(sy, d.height - 1) * d.width + sx) * 4;
          if (!d.data[i + 3]) continue;
          const l = (0.3 * d.data[i] + 0.55 * d.data[i + 1] + 0.15 * d.data[i + 2]) / 255;
          const far = Math.hypot(dx / hw, (sy - d.height * 0.52) / (d.height * 0.62));
          // The torn edge is the hottest; rivets and bands stay to be seen.
          const torn = gap > 1 ? 0.5 * Math.max(0, 1 - (Math.abs(x) - gap) / 5) : 0;
          const h = Math.min(heat - far * 0.72, 0.84) + (l - 0.3) * 0.62 + torn + grain(ax, ay) * 0.12;
          const col = h < 0.12 ? d.data.subarray(i, i + 3) : heatOf(h);
          const o = (ay * cv.width + ax) * 4;
          im.data[o] = col[0];
          im.data[o + 1] = col[1];
          im.data[o + 2] = col[2];
          im.data[o + 3] = 255;
        }
      }
    c.putImageData(im, 0, 0);
  }

  /** The hole in the wall and its rim. `q`: from the gate's own size to his;
   *  `hot`: 1 dripping, 0 black slag. In sprite pixels. */
  private paintHole(q: number, hot: number, beat: number, k: number): void {
    const key = `${Math.round(q * 24)}|${Math.round(hot * 20)}|${hot > 0.15 ? beat : 0}`;
    if (this.holeKey === key) return;
    this.holeKey = key;
    const { d, y: y0 } = this.door!;
    const a = this.stage.pixel / k;
    const hw = (d.width / 2) * a + (HOLE_HALF - (d.width / 2) * a) * q;
    const high = -y0 * a + (HOLE_HIGH + y0 * a) * q;
    const round = Math.min(high * 0.62, hw * 1.05);
    const inside = new Uint8Array(SC.w * SC.h);
    for (let y = 0; y < SC.y; y++) {
      const up = SC.y - 1 - y;
      if (up > high) continue;
      const over = Math.max(0, up - (high - round)) / round;
      const w = hw * Math.sqrt(Math.max(0, 1 - over * over));
      for (let x = 0; x < SC.w; x++) {
        const dx = x - SC.x + 0.5;
        const bite = q * 2.6 * (hash(Math.floor(up / 5) * 3.3 + (dx < 0 ? 7 : 1)) - 0.5) * 2;
        if (Math.abs(dx) < w + bite) inside[y * SC.w + x] = 1;
      }
    }
    const H = this.hole.c.createImageData(SC.w, SC.h);
    const R = this.rim.c.createImageData(SC.w, SC.h);
    const put = (im: ImageData, i: number, [r, g, b]: Rgb) => im.data.set([r, g, b, 255], i * 4);
    const thick = 1 + 3.4 * q;
    for (let y = 0; y < SC.y; y++) {
      for (let x = 0; x < SC.w; x++) {
        const i = y * SC.w + x;
        if (inside[i]) {
          put(H, i, [11, 9, 13]);
          continue;
        }
        if (q <= 0.02) continue;
        let near = 9;
        for (let v = -4; v <= 4; v++)
          for (let u = -4; u <= 4; u++) {
            const [xx, yy] = [x + u, y + v];
            if (xx < 0 || yy < 0 || xx >= SC.w || yy >= SC.y || !inside[yy * SC.w + xx]) continue;
            near = Math.min(near, Math.hypot(u, v));
          }
        if (near > thick + grain(x, y) * 2) continue;
        const h = hot * (1.12 - near * 0.2) + grain(x, y) * 0.16 + 0.12 * hash(Math.floor(x / 3) * 5.1 + Math.floor(y / 3) * 2.3 + beat);
        put(R, i, hot < 0.08 ? (near < 1.5 ? [58, 44, 42] : [28, 22, 24]) : heatOf(h));
      }
    }
    // Drops run down from the top edge and off the sides.
    if (q > 0.3)
      for (let j = 0; j < 9; j++) {
        const x = Math.round(SC.x + (hash(j * 4.7) - 0.5) * 1.7 * hw);
        let y = 0;
        while (y < SC.y && !inside[y * SC.w + x]) y++;
        if (y >= SC.y) continue;
        const len = Math.round(3 + 9 * hash(j * 2.9) * q);
        for (let s = 0; s < len; s++) {
          const i = (y + s) * SC.w + x;
          const h = hot * (1 - 0.35 * (s / len));
          const tip = s > len - 3;
          for (const u of tip ? [0, 1] : [0]) put(R, i + u, hot < 0.08 ? [36, 28, 28] : heatOf(h));
        }
      }
    this.hole.c.putImageData(H, 0, 0);
    this.rim.c.putImageData(R, 0, 0);
  }

  /** The gate scene behind everybody at `t`; his part behind the wall is `f`. */
  draw(ctx: Ctx, t: number, now: number, k: number): void {
    const st = this.stage;
    const foot = st.farFoot();
    const q = ease((t - T(4) - 120) / (T(6) - T(4)));
    const heat = clamp01((t - T(3) + 200) / 300);
    if (t > T(7)) this.coolFrom ??= now;
    const f = frameAt(TEARS, t);
    this.paintHole(q, heat * this.hot(now), Math.floor(t / 90), k);
    inPixels(ctx, foot, k, (c) => {
      c.drawImage(this.hole.cv, -SC.x, -SC.y);
      if (f < 7 && t < STRIDES) {
        const { c: g, cv } = this.deep;
        const img = picture("forge_golem_s_gate_in");
        g.globalCompositeOperation = "copy";
        g.drawImage(this.hole.cv, 80 - SC.x, 152 - SC.y);
        g.globalCompositeOperation = "source-in";
        if (img) g.drawImage(img, f * 160, 0, 160, 160, 0, 0, 160, 160);
        else g.clearRect(0, 0, 160, 160);
        c.drawImage(cv, -80, -152);
      }
    });
    if (t < T(5)) {
      this.paintDoor(t, k);
      const m = ctx.getTransform();
      const p = st.pixel;
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.imageSmoothingEnabled = false;
      const { cv } = this.sheet!;
      ctx.drawImage(cv, Math.round(m.a * foot.x + m.e + (this.door!.x - 12) * p), Math.round(m.d * foot.y + m.f + this.door!.y * p), cv.width * p, cv.height * p);
      ctx.restore();
    }
    inPixels(ctx, foot, k, (c) => {
      c.drawImage(this.rim.cv, -SC.x, -SC.y);
      this.sparks(c, t);
    });
  }

  /** 1 while it drips, down to 0 as the slag goes black. */
  private hot(now: number): number {
    return this.coolFrom === null ? 1 : 1 - clamp01((now - this.coolFrom) / 6);
  }

  private sparks(c: Ctx, t: number): void {
    // Embers drift off the hot iron, more and more of them.
    for (let i = 0; i < 60; i++) {
      const born = 300 + 3000 * hash(i * 1.7) ** 0.7;
      const s = (t - born) / (420 + 400 * hash(i * 3.1));
      if (s <= 0 || s >= 1) continue;
      const wide = born < T(4) ? 24 : 40;
      c.fillStyle = css(SPARK[s < 0.3 ? 0 : s < 0.65 ? 1 : 2]);
      c.fillRect(Math.round((hash(i * 5.3) - 0.5) * 2 * wide + 6 * Math.sin(s * 5 + i)), Math.round(-8 - 52 * hash(i * 7.9) - 34 * s), 1, 1);
    }
    for (const [at, x, n] of [[T(2), 0, 10], [T(3) + 120, -18, 12], [T(3) + 120, 18, 12], [T(4) + 160, -36, 16], [T(4) + 160, 36, 16], [T(5) + 60, -40, 14], [T(5) + 60, 40, 14]] as const)
      grit(c, t, { at, x, y: -34, n, colors: [...SPARK], vx: 70, vy: 60, g: 300, seed: at + x, spread: 5, lie: 260 });
    // What ran off the gate lies at its foot, and goes out.
    const pool = clamp01((t - 1500) / 900);
    if (pool > 0)
      for (let i = 0; i < 26; i++) {
        const w = Math.round((2 + 7 * hash(i * 2.2)) * pool);
        const x = Math.round((hash(i * 3.9) - 0.5) * 74);
        const y = Math.round(3 + 7 * hash(i * 6.1));
        c.fillStyle = css(heatOf(1 - 0.5 * hash(i) - 0.7 * clamp01((t - T(6)) / 3600)));
        c.fillRect(x - w, y, 2 * w, hash(i * 9.1) > 0.5 ? 2 : 1);
      }
  }

  /** Afterwards: the hole stays, its edge cools and goes black. */
  drawLeft(ctx: Ctx, now: number, k: number): void {
    this.coolFrom ??= now;
    const hot = this.hot(now);
    this.paintHole(1, hot, Math.floor(now * 7), k);
    inPixels(ctx, this.stage.farFoot(), k, (c) => {
      c.drawImage(this.hole.cv, -SC.x, -SC.y);
      c.drawImage(this.rim.cv, -SC.x, -SC.y);
      for (let i = 0; i < 26; i++) {
        const w = Math.round(2 + 7 * hash(i * 2.2));
        c.fillStyle = hot > 0.1 ? css(heatOf(0.3 * hot * (1 - 0.5 * hash(i)))) : i % 3 ? "#1d181a" : "#352c2c";
        c.fillRect(Math.round((hash(i * 3.9) - 0.5) * 74) - w, Math.round(3 + 7 * hash(i * 6.1)), 2 * w, hash(i * 9.1) > 0.5 ? 2 : 1);
      }
    });
  }
}

/** He himself, in front of the wall: which picture, and the shaking. */
export function golemAt(t: number): { f: number; shake: Vec2 } {
  const f = t < STRIDES ? frameAt(TEARS, t) : frameAt(ROARS, t - STANDS_AT);
  const thud = (at: number, ms = 150) => t > at && t < at + ms;
  const roar = t > MELT_ROARS && t < MELT_ROARS + 660;
  const steps = [0, 1, 2, 3].some((i) => thud(STRIDES + 180 + i * 375, 90));
  return {
    f,
    shake: {
      x: thud(T(3), 300) ? shiver(t) : roar && t < MELT_ROARS + 420 ? shiver(t) : 0,
      y: thud(T(5) + 40) || thud(T(6)) || thud(T(7)) || steps ? 2 * shiver(t) - 1 : 0,
    },
  };
}

/** Out of the gate: the drawing of him round his own feet. */
export function golem(c: Ctx, t: number, tone: Rgb, seed: number): void {
  const { f } = golemAt(t);
  if (t >= T(6)) shadow(c, 0, -3, f < 9 ? 44 : 38, f < 9 ? 12 : 10);
  cell(c, "forge_golem_s_gate", f);
  dust(c, t, { at: T(5) + 40, x: -30, n: 7, r: 20, color: lit(tone, 1.5), seed, life: 520 });
  dust(c, t, { at: T(7), n: 13, r: 52, color: lit(tone, 1.5), seed: seed + 3, life: 700 });
  dust(c, t, { at: STANDS_AT, n: 12, r: 46, color: lit(tone, 1.4), seed: seed + 7, life: 600 });
  // The fire goes up out of him.
  for (let i = 0; i < 54; i++) {
    const s = (t - MELT_ROARS - 640 * hash(seed + i * 1.3)) / (460 + 300 * hash(seed + i));
    if (s <= 0 || s >= 1) continue;
    const from = i % 3; // the mouth in the chest, or a vent on either shoulder
    const x = from === 0 ? (hash(i * 3.3) - 0.5) * 30 : (from === 1 ? -36 : 36) + (hash(i * 3.3) - 0.5) * 12;
    const y = from === 0 ? -46 - 16 * hash(i * 5.1) : -104;
    c.fillStyle = css(SPARK[s < 0.3 ? 0 : s < 0.65 ? 1 : 2]);
    c.fillRect(Math.round(x * (1 + (from ? 0.1 : 1.2) * s)), Math.round(y - 40 * s), s < 0.5 ? 2 : 1, s < 0.5 ? 2 : 1);
  }
}
