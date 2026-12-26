// ============================================================================
// EntranceDen — how the Rogue's Den comes in (drawn for engine/EntranceFx). All
// picked by the user:
//
//   rooftop   the Cutpurse: up over the top of the wall, down, one roll
//   rope      the Knife Thrower: down a rope with one hand; it is pulled up again
//   kick      the Den Bruiser: the gate flies open, he cracks his knuckles, walks in
//   behind    the Silencer: a guard walks in, stops, falls; it was behind him
//   retinue   the Bandit King: two guards walk in and step aside, and he climbs
//             out of a door that is far too small for him
//
// Drawings of their time `t` (ms), in whole sprite pixels round the feet. The
// poses are strips from the units' own models (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import type { ArenaStage } from "@/engine/ArenaStage";
import type { Stand } from "@/engine/EntranceGrove";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { canvas, clamp01, css, dust, ease, grit, inPixels, lit, picture, shadow, type Ctx, type Rgb } from "@/engine/EntrancePixels";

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
const COIN: readonly Rgb[] = [[255, 240, 170], [232, 176, 75], [158, 108, 44]];

// -- the Cutpurse -----------------------------------------------------------

/** Climbs into sight, looks down, jumps, lands, rolls. */
const PEEKS = 220;
const JUMPS = 560;
export const DROPPED = 980;
const TUMBLES: Clip = [[5, 90], [6, 70], [7, 70], [8, 70], [9, 70], [10, 120], [11, 170], [12, 90], [13, 150], [14, 80], [15, 1]];
/** How far he rolls on, in sprite pixels. */
const ROLLS = 34;

/** `top` is where he sits on the wall, from his last spot, in sprite pixels. */
export function rooftop(t: number, top: Vec2, tone: Rgb, seed: number): Stand & { depth: number } {
  const u = clamp01((t - JUMPS) / (DROPPED - JUMPS));
  const roll = ease((t - DROPPED - 60) / 300);
  const land = { x: 0, y: -ROLLS };
  // A jump out and up a little, then down hard.
  const x = t < JUMPS ? top.x : top.x + (land.x - top.x) * u;
  const y = t < JUMPS ? top.y : top.y + (land.y - top.y) * u * u - 26 * Math.sin(Math.PI * u) * (1 - u);
  const p = t < DROPPED ? { x, y } : { x: 0, y: -ROLLS * (1 - roll) };
  const f = t < JUMPS - 70 ? 0 : t < JUMPS + 50 ? 1 : t < DROPPED - 110 ? 2 + (Math.floor(t / 90) % 2) : t < DROPPED ? 4 : frameAt(TUMBLES, t - DROPPED);
  return {
    depth: t < DROPPED ? p.y : -ROLLS * (1 - roll),
    shake: STILL,
    under: (c) => {
      if (t > JUMPS && t < DROPPED) shadow(c, p.x, top.y + 78 + (land.y - top.y - 78) * u - 1, 4 + 7 * u, 1.6 + 2.4 * u);
      else if (t >= DROPPED) shadow(c, 0, p.y - 1, 12, 4.2);
    },
    body: (c) => {
      if (t < PEEKS) {
        // From behind the top of the wall: only what is above it.
        const up = Math.round(30 * (1 - ease(t / PEEKS)));
        c.save();
        c.beginPath();
        c.rect(Math.round(p.x) - 40, Math.round(p.y) - 80, 80, 80);
        c.clip();
        cell(c, "cutpurse_s_drop", 0, 0, Math.round(p.x), Math.round(p.y) + up);
        c.restore();
      } else cell(c, "cutpurse_s_drop", f, 0, Math.round(p.x), Math.round(p.y));
      dust(c, t, { at: JUMPS, x: top.x, y: top.y, n: 4, r: 9, color: [120, 104, 88], seed, life: 320 });
      dust(c, t, { at: DROPPED, y: -ROLLS, n: 7, r: 22, color: lit(tone, 1.6), seed: seed + 2, life: 420 });
      dust(c, t, { at: DROPPED + 260, y: -8, n: 5, r: 16, color: lit(tone, 1.5), seed: seed + 5, life: 380 });
      // A coin or two that he will not miss.
      grit(c, t, { at: DROPPED + 140, y: -14, n: 5, colors: [COIN[0], COIN[1]], vx: 60, vy: 90, seed, spread: 6, lie: 700 });
    },
  };
}

// -- the Knife Thrower ------------------------------------------------------

/** His hand on the rope, from the ground point, in frames 0 to 4. */
export const GRIP = { x: 0, y: -62 };
const SLIDES = 330;
export const LETS_GO = 1000;
const ENDS: Clip = [[5, 110], [6, 110], [7, 90], [8, 150], [9, 90], [10, 100], [11, 100], [10, 100], [11, 100], [12, 120], [13, 240], [14, 90], [15, 1]];
const TUGS = LETS_GO + lasts(ENDS, 8) + 90;

/** A twisted rope hanging from the dark down to `end`, swinging a little. */
function rope(c: Ctx, x: number, end: number, t: number, taut: boolean): void {
  const wave = taut ? 0.6 : 2.4;
  for (let y = Math.round(end); y > -460; y--) {
    const down = (y - end) / 300;
    const u = Math.round(x + wave * Math.sin(y / 26 + t / 130) * Math.max(0, 1 + down));
    c.fillStyle = "#1c1410";
    c.fillRect(u - 1, y, 4, 1);
    c.fillStyle = (y + 460) % 4 < 2 ? "#a58453" : "#6f5433";
    c.fillRect(u, y, 2, 1);
  }
  // Its frayed end.
  c.fillStyle = "#a58453";
  c.fillRect(Math.round(x) - 1, Math.round(end), 1, 2);
  c.fillRect(Math.round(x) + 2, Math.round(end) + 1, 1, 2);
}

export function ropeDown(t: number, tone: Rgb, seed: number): Stand {
  const u = clamp01((t - SLIDES) / (LETS_GO - SLIDES));
  // Fast, and braked with the hand at the end.
  const h = Math.round(400 * (1 - u) ** 1.55);
  const f = t < LETS_GO - 130 ? Math.floor(t / 120) % 4 : t < LETS_GO ? 4 : frameAt(ENDS, t - LETS_GO);
  const fall = clamp01(t / 260);
  const up = t > TUGS ? 0.5 * ((t - TUGS) / 420) ** 2 * 900 : 0;
  return {
    shake: STILL,
    under: (c) => shadow(c, 0, -1, 3 + 9 * u, 1.4 + 2.8 * u),
    body: (c) => {
      const end = t < 260 ? -460 + (448 * fall * fall) : -12 - up;
      if (end > -455) rope(c, GRIP.x, end, t, t > SLIDES && t < LETS_GO);
      if (t > SLIDES) cell(c, "knife_thrower_s_rope", f, 0, 0, -h);
      dust(c, t, { at: LETS_GO, n: 6, r: 18, color: lit(tone, 1.6), seed, life: 380 });
      grit(c, t, { at: 250, y: -6, n: 5, colors: [[165, 132, 83], [111, 84, 51]], vx: 30, vy: 40, seed, spread: 4 });
    },
  };
}

// -- the Den Bruiser --------------------------------------------------------

/** One thump that only shakes the gate, then the kick. */
export const THUMP = 140;
export const KICKED = 420;
const STANDS: Clip = [[1, 130], [2, 170], [3, 190], [6, 130], [7, 110], [8, 230], [12, 150], [14, 190]];
export const BRUISER_WALKS = KICKED + lasts(STANDS);
export const bruiserFrame = (t: number): number => frameAt(STANDS, t - KICKED);

/** At the foot of the gate: what the kick throws out. */
export function kicked(c: Ctx, t: number, seed: number): void {
  dust(c, t, { at: THUMP, n: 5, r: 24, color: [108, 92, 78], seed, life: 320 });
  dust(c, t, { at: KICKED, x: -20, n: 8, r: 26, color: [120, 100, 82], seed: seed + 2, life: 560 });
  dust(c, t, { at: KICKED, x: 20, n: 8, r: 26, color: [120, 100, 82], seed: seed + 6, life: 560 });
  grit(c, t, { at: KICKED, n: 14, y: -20, colors: [[132, 92, 58], [84, 56, 38], [176, 132, 84]], vx: 110, vy: 90, seed, spread: 22, lie: 420 });
}

// -- the Silencer -----------------------------------------------------------

export const GUARD_FROM = 220;
export const GUARD_STOPS = 1500;
const DIES: Clip = [[0, 190], [1, 90], [2, 420], [3, 110], [4, 230], [5, 100], [6, 90], [7, 1]];
export const GUARD_DOWN = GUARD_STOPS + lasts(DIES, 6);
/** The shape comes up behind him while he stands there stiff. */
const LOOMS = GUARD_STOPS + 230;
const REVEALS: Clip = [[0, 260], [1, 220], [2, 260], [3, 150], [4, 140], [5, 170], [6, 130], [7, 170], [8, 130], [9, 150], [10, 90], [11, 170], [12, 90], [13, 1]];
const REVEAL_AT = LOOMS + 420;
export const BLADES_LIT = REVEAL_AT + lasts(REVEALS, 5);

export const guardWalk = (t: number): number => Math.floor(t / 105) % 8;
/** Where he stops: just in front of whoever is behind him (sprite pixels). */
export const GUARD_AHEAD = 7;
/** He topples forward, picture by picture, until he lies clear of the cloak:
 *  the body on the floor is drawn under everybody. */
const TOPPLES = [GUARD_AHEAD, GUARD_AHEAD, GUARD_AHEAD, 11, 16, 21, 24, 24];
const LIES = TOPPLES[7];

/** The body on the floor afterwards (kept a while like any other mark). */
export function guardArt(_tone: Rgb, _q: number, _seed: number, front: boolean): HTMLCanvasElement {
  const img = picture("den_guard_s_fall");
  const n = img?.height ?? 80;
  const { cv, c } = canvas(n, 2 * (n - 8) + 2 * LIES);
  if (img && !front) c.drawImage(img, 7 * n, 0, n, n, 0, 2 * LIES, n, n);
  return cv;
}
export const guardLies = (t: number): boolean => t >= GUARD_STOPS + lasts(DIES, 7);

export function behind(t: number, tone: Rgb, seed: number): Stand {
  const g = frameAt(DIES, t - GUARD_STOPS);
  const rise = ease((t - LOOMS) / 380);
  const f = t < REVEAL_AT ? 0 : frameAt(REVEALS, t - REVEAL_AT);
  return {
    shake: { x: 0, y: t > GUARD_DOWN && t < GUARD_DOWN + 70 ? shiver(t) : 0 },
    under: (c) => {
      if (rise > 0) shadow(c, 0, -1, 13, 4.4);
      if (g < 5) shadow(c, 0, TOPPLES[g] - 1, 12, 4);
    },
    body: (c) => {
      if (rise > 0) {
        // Up out of his shadow, never seen before he is already there.
        c.save();
        c.beginPath();
        c.rect(-60, -120, 120, 121);
        c.clip();
        cell(c, "silencer_s_reveal", f, 0, 0, Math.round(26 * (1 - rise)));
        c.restore();
      }
      if (!guardLies(t)) cell(c, "den_guard_s_fall", g, 0, 0, TOPPLES[g]);
      dust(c, t, { at: GUARD_DOWN, y: LIES, n: 8, r: 28, color: lit(tone, 1.5), seed, life: 460 });
      // The light runs down the blades and drips off as sparks.
      for (const [at, side] of [[BLADES_LIT, -1], [REVEAL_AT + lasts(REVEALS, 7), 1]] as const)
        grit(c, t, { at: at + 90, x: side * 16, y: -14, n: 7, colors: [[255, 120, 100], [255, 59, 48], [185, 28, 28]], vx: 34, vy: 40, g: 240, seed: seed + side, spread: 4 });
    },
  };
}

// -- the Bandit King --------------------------------------------------------

const GUARDS_FROM = 260;
const GUARDS_IN = 1500;
const CLIMBS_AT = 1350;
const CLIMBS: Clip = [
  [0, 300], [1, 420], [2, 260], [3, 280], [4, 240], [5, 220], [6, 210], [7, 230], [8, 170], [9, 240], [10, 240], [11, 130], [12, 240], [13, 230],
  [14, 190], [15, 210], [16, 220], [17, 170], [18, 330],
];
const K = (f: number) => CLIMBS_AT + lasts(CLIMBS, f);
export const KING_STEPS = K(Infinity);
export const KING_STANDS = KING_STEPS + 1050;
const LAUGHS: Clip = [[19, 140], [20, 140], [19, 140], [20, 140], [21, 1]];
export const KING_OUT = K(11);
export const KING_STABS = K(3);
export const KING_LAUGHS = KING_STANDS;
/** How far in front of the wall he is when he is his own man again. */
export const KING_AHEAD = 20;

/** From his soles to a little over his crown. */
export const KING_TALL = 130;
/** 0..1: how far the view has followed him up as he works himself out. */
export const kingLooms = (t: number): number => ease((t - K(6)) / (K(9) - K(6)));

export function kingAt(t: number): { f: number; shake: Vec2 } {
  const f = t < CLIMBS_AT ? -1 : t < KING_STEPS ? frameAt(CLIMBS, t - CLIMBS_AT) : frameAt(LAUGHS, t - KING_STANDS);
  const thud = (at: number, ms = 140) => t > at && t < at + ms;
  const strains = t > K(6) && t < K(8);
  const steps = [0, 1, 2].some((i) => thud(KING_STEPS + 160 + i * 340, 90));
  return {
    f,
    shake: {
      x: strains ? shiver(t) : 0,
      y: thud(KING_STABS + 40) || thud(KING_OUT + 40, 220) || thud(K(12) + 60) || steps ? 2 * shiver(t) - 1 : 0,
    },
  };
}

/** The doorway with as much of him as is still behind the wall. */
export class Doorway {
  private deep = canvas(160, 160);
  private hole = canvas(160, 160);
  private ready = false;
  constructor(private stage: ArenaStage) {}

  /** The opening itself, in sprite pixels: an arch, or the gate's own shape. */
  private cut(k: number): void {
    if (this.ready) return;
    const door = this.stage.farDoor();
    const { c } = this.hole;
    c.clearRect(0, 0, 160, 160);
    if (door) {
      const a = this.stage.pixel / k;
      c.imageSmoothingEnabled = false;
      c.drawImage(door.cv, Math.round(80 + door.x * a), Math.round(152 + door.y * a), Math.round(door.cv.width * a), Math.round(-door.y * a) + 1);
    } else {
      c.fillStyle = "#000";
      for (let y = 0; y < 56; y++) {
        const over = Math.max(0, y - 30) / 26;
        const w = Math.round(28 * Math.sqrt(Math.max(0, 1 - over * over)));
        c.fillRect(80 - w, 152 - y, 2 * w, 1);
      }
    }
    this.ready = true;
  }

  draw(ctx: Ctx, t: number, k: number): void {
    const f = kingAt(t).f;
    if (f < 0 || f > 13) return;
    this.cut(k);
    const img = picture("bandit_king_s_door_in");
    if (!img) return;
    const { c, cv } = this.deep;
    c.globalCompositeOperation = "copy";
    c.drawImage(this.hole.cv, 0, 0);
    c.globalCompositeOperation = "source-in";
    c.drawImage(img, f * 160, 0, 160, 160, 0, 0, 160, 160);
    inPixels(ctx, this.stage.farFoot(), k, (p) => p.drawImage(cv, -80, -152));
  }
}

/** Where a guard is, in sprite pixels from the foot of the gate, and which way
 *  he looks: in, aside, stiff while the King comes, then out again behind him. */
export function guardAt(t: number, side: -1 | 1): { x: number; y: number; strip: string; f: number; out: boolean } | null {
  const post = { x: side * 74, y: 20 };
  const mid = { x: side * 13, y: 24 };
  const walk = guardWalk(t + (side > 0 ? 210 : 0));
  if (t < GUARDS_FROM) return null;
  if (t < GUARDS_IN) {
    const u = (t - GUARDS_FROM) / (GUARDS_IN - GUARDS_FROM);
    if (u < 0.5) return { x: side * 9 + (mid.x - side * 9) * (u * 2), y: -34 + (mid.y + 34) * (u * 2), strip: "den_guard_s_walk", f: walk, out: false };
    const v = u * 2 - 1;
    return { x: mid.x + (post.x - mid.x) * v, y: mid.y + (post.y - mid.y) * v, strip: side < 0 ? "den_guard_w_walk" : "den_guard_e_walk", f: walk, out: false };
  }
  // At attention, facing the carpet between them.
  const leave = KING_STEPS + 260;
  if (t < leave) return { ...post, strip: t < K(1) ? "den_guard_s" : side < 0 ? "den_guard_e" : "den_guard_w", f: 0, out: false };
  const u = (t - leave) / 1250;
  if (u >= 1) return null;
  if (u < 0.55) {
    const v = u / 0.55;
    return { x: post.x + (side * 9 - post.x) * v, y: post.y + (8 - post.y) * v, strip: side < 0 ? "den_guard_e_walk" : "den_guard_w_walk", f: walk, out: true };
  }
  const v = (u - 0.55) / 0.45;
  return { x: side * 9, y: 8 - 42 * v, strip: "den_guard_n_walk", f: walk, out: true };
}

/** He himself, in front of the wall, round the gate's foot or his own. */
export function king(c: Ctx, t: number, tone: Rgb, seed: number): void {
  const { f } = kingAt(t);
  if (f < 0) return;
  if (f >= 12) shadow(c, 0, -3, f < 14 ? 26 : 38, f < 14 ? 7 : 10);
  cell(c, "bandit_king_s_door", f);
  // The wall does not like it.
  for (const [at, n] of [[K(5), 6], [K(6) + 60, 9], [K(7) + 40, 11], [KING_OUT, 14]] as const) {
    grit(c, t, { at, y: -56, n, colors: [[120, 92, 64], [84, 62, 44], [164, 128, 88]], vx: 44, vy: 26, seed: seed + at, spread: 26, lie: 800 });
    dust(c, t, { at, y: -54, n: 5, r: 26, color: [128, 108, 88], seed: seed + n, life: 520 });
  }
  grit(c, t, { at: KING_STABS + 40, x: -34, n: 9, colors: [[223, 230, 238], COIN[0], lit(tone, 1.7)], vx: 60, vy: 70, seed, spread: 4 });
  dust(c, t, { at: K(12) + 60, x: -20, n: 9, r: 28, color: lit(tone, 1.6), seed: seed + 3, life: 520 });
  dust(c, t, { at: K(16), n: 8, r: 44, color: lit(tone, 1.5), seed: seed + 8, life: 520 });
  // Coins shaken out of his pockets as he comes free, and when he laughs.
  for (const [at, n] of [[KING_OUT + 30, 12], [KING_LAUGHS + 90, 9], [KING_LAUGHS + 330, 9]] as const)
    grit(c, t, { at, y: -34, n, colors: [...COIN], vx: 100, vy: 90, seed: seed + at, spread: 20, lie: 900 });
  // One star of light on the crown when it sits straight.
  const s = (t - K(18) - 190) / 260;
  if (s > 0 && s < 1) {
    const r = Math.round(4 * Math.sin(Math.PI * s));
    c.fillStyle = "#fff6d0";
    c.fillRect(6 - r, -117, 2 * r + 1, 1);
    c.fillRect(6, -117 - r, 1, 2 * r + 1);
  }
}
