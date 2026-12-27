// ============================================================================
// EntranceStreak — the Dire Alpha comes in too fast to see (drawn for
// engine/EntranceFx).
//
// The boulder rolls aside, two red eyes are in the dark; then something black
// is out and tears round the den from wall to wall. All that can be made out of
// it is where it turns: claws in the floor, coiled, gone again. It skids to a
// halt facing the band, and roars, and the pack answers from the dark.
//
// Pure drawings of their time `t` (ms). His run, skid and roar are strips from
// his own model (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import { canvas, clamp01, css, dust, ease, grit, hash, lit, shadow, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { cell, cry, frameAt } from "@/engine/EntranceWilds";

const EARTH: Rgb = [90, 68, 50];
const EARTH_DK: Rgb = [58, 42, 30];
const EYES: Rgb = [255, 62, 48];

// The banner with his name lies across the middle of the room for the first 2.7
// seconds. So the boulder and the eyes come under it, the first two runs stay
// above it, and the long ones through the middle wait until it has gone. (He
// cannot come later instead: every second the band waits costs it the fight.)
/** The far way opens; eyes in it. */
export const ROLLS = 650;
export const GLARES = 1060;
/** Out of the dark; four times wall to wall, a moment at each; the skid. */
export const BOLTS = 2190;
const PASS = 185;
const TURN = 85;
const TURNS = 4;
const RUNS_IN = BOLTS + TURNS * (PASS + TURN);
const RUN = 85;
const DIGS_IN = RUNS_IN + RUN;
export const HALTS = DIGS_IN + 350;
const STANCE = [[0, 50], [1, 100], [2, 85], [3, 88], [4, 88], [5, 88], [6, 88], [3, 88], [4, 88], [5, 88], [7, 110], [8, 1]] as const;
export const ROARS = HALTS + 235;
export const ROARED = ROARS + 700;
/** What is heard, and when. */
export const PASSES = [0, 1, 2, 3, 4].map((i) => BOLTS + i * (PASS + TURN));
export const RIPS = [...[1, 2, 3, 4].map((i) => BOLTS + i * (PASS + TURN) - TURN), DIGS_IN];

/** Where his eyes are in each frame of a strip, the nearer one first. */
const EYE_AT: Record<string, readonly (readonly [number, number])[][]> = {
  e: [[[61, -61]], [[59, -41]], [[55, -63]], [[55, -70]], [[42, -53]], [[48, -39]]],
  w: [[[-62, -57]], [[-60, -41]], [[-56, -60]], [[-56, -70]], [[-43, -53]], [[-49, -39]]],
  se: [[[37, -40], [50, -46]], [[36, -25], [49, -31]], [[32, -40], [46, -45]], [[32, -55], [46, -61]], [[24, -43], [37, -49]], [[28, -27], [41, -33]]],
  sw: [[[-38, -38], [-51, -44]], [[-37, -27], [-50, -32]], [[-33, -39], [-47, -45]], [[-33, -57], [-47, -63]], [[-25, -45], [-38, -50]], [[-29, -29], [-42, -35]]],
};
export type Side = "e" | "w" | "se" | "sw";

/** His way round the room, all of it feet on the floor of the field. */
export interface Round {
  /** In the dark of the far way, and out of it. */
  beyond: Vec2;
  mouth: Vec2;
  /** Where he turns, wall and wall about. */
  turns: readonly Vec2[];
  at: Vec2;
}

/** `reach`: how far to either side of the middle he can go. */
export function roundOf(way: { beyond: Vec2; mouth: Vec2 }, at: Vec2, reach: number, first: -1 | 1): Round {
  const down = [40, 22, 172, 26];
  return { ...way, at, turns: down.map((y, i) => ({ x: at.x + reach * first * (i % 2 ? -1 : 1), y: at.y + y })) };
}

export interface Dash {
  pos: Vec2;
  strip: string;
  side: Side | null;
  f: number;
  /** Too fast to make out. */
  blur: boolean;
  /** How much of him is only a black shape. */
  dark: number;
}

/** Where he is, and how he holds himself; null before he comes and once he stands. */
export function dashAt(t: number, r: Round): Dash | null {
  if (t < BOLTS || t >= HALTS) return null;
  const leg = Math.min(TURNS, Math.floor((t - BOLTS) / (PASS + TURN)));
  const since = t - BOLTS - leg * (PASS + TURN);
  const from = leg ? r.turns[leg - 1] : r.beyond;
  const to = leg < TURNS ? r.turns[leg] : r.at;
  const right = to.x > (leg ? from.x : r.mouth.x);
  const near = (d: boolean): Side => (d ? "se" : "sw");
  const flat = (d: boolean): Side => (d ? "e" : "w");
  const run = (3 + Math.floor(since / 42)) % 4;
  const mix = (a: Vec2, b: Vec2, u: number): Vec2 => ({ x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u });
  const as = (pos: Vec2, side: Side, f: number, blur: boolean, dark = blur ? 0.66 : 0.4): Dash => ({ pos, strip: `dire_alpha_${side}_dash`, side, f, blur, dark });
  if (leg === TURNS) {
    // Half-way at a run; the rest on his claws, coming round to face the band.
    if (t < DIGS_IN) return as(mix(from, to, 0.42 * (since / RUN)), flat(right), run, true);
    const s = (t - DIGS_IN) / (HALTS - DIGS_IN);
    const pos = mix(from, to, 0.42 + 0.58 * (1 - (1 - s) ** 3.2));
    const dark = 0.4 * (1 - clamp01(s / 0.7));
    return s < 0.34 ? as(pos, near(right), 4, false, dark) : { pos, strip: "dire_alpha_s_roar", side: null, f: 0, blur: false, dark };
  }
  if (since < PASS) {
    const u = since / PASS;
    if (leg) return as(mix(from, to, u), flat(right), run, true);
    // Out of the way first, then off to the side.
    const l1 = Math.hypot(r.mouth.x - from.x, r.mouth.y - from.y);
    const l2 = Math.hypot(to.x - r.mouth.x, to.y - r.mouth.y);
    const d = u * (l1 + l2);
    return as(d < l1 ? mix(from, r.mouth, d / l1) : mix(r.mouth, to, (d - l1) / l2), near(right), run, true);
  }
  // At the wall: claws in, round, coiled.
  const w = (since - PASS) / TURN;
  return w < 0.42 ? as(to, leg ? flat(right) : near(right), 4, false) : as(to, flat(!right), 5, false);
}

/** The height his eyes keep on the whole, at a run. */
const LEVEL = -56;
const LAGS = 10;
const LAG = 12;
/** One frame of him: the black smear he leaves, himself in front of it, and the
 *  two red lines his eyes draw. `put` works in art pixels round a floor point,
 *  `px` is one of them on the field. */
export const drawDash = (t: number, r: Round, px: number, put: Put): void => drawStreak(t, (q) => dashAt(q, r), px, put);
export type Put = (p: Vec2, draw: (c: Ctx) => void) => void;
/** The same for whatever way he takes: `way` says where he is when. */
export function drawStreak(t: number, way: (t: number) => Dash | null, px: number, put: Put): void {
  const now = way(t);
  if (!now) return;
  for (let i = LAGS; i > 0; i--) {
    const was = way(t - i * LAG);
    if (!was?.blur) continue;
    put(was.pos, (c) => {
      c.globalAlpha *= 0.42 * (1 - i / (LAGS + 1));
      cell(c, was.strip, was.f, 0.94);
    });
  }
  put(now.pos, (c) => {
    if (!now.blur) shadow(c, 0, -3, 44, 9);
    cell(c, now.strip, now.f, now.dark);
  });
  if (!now.side) return;
  // The eyes, and the line they draw. It runs level behind him and only bends up
  // or down to where they are now: his bounding would saw it to pieces.
  const eye = EYE_AT[now.side][now.f];
  const off = eye[0][1] - LEVEL;
  for (let i = LAGS * 2; i > 0; i--) {
    const [a, b] = [way(t - i * (LAG / 2)), way(t - (i - 1) * (LAG / 2))];
    if (!a?.side || !b || !a.blur) continue;
    const e = eye[0];
    const far = Math.abs(b.pos.x - a.pos.x) / px;
    const w = Math.max(1, Math.ceil(far));
    const fade = 1 - i / (LAGS * 2 + 1);
    put(a.pos, (c) => {
      c.globalAlpha *= fade;
      c.fillStyle = css(lit(EYES, 0.5 + 0.5 * fade));
      const slope = (b.pos.y - a.pos.y) / px / w;
      const dir = b.pos.x < a.pos.x ? -1 : 1;
      const behind = Math.abs(now.pos.x - a.pos.x) / px;
      // (One shape: pieces laid over each other would show as beads.)
      c.beginPath();
      for (let s = 0; s < w; s += 3) {
        const y = LEVEL + off * Math.exp(-Math.max(0, behind - s) / 16);
        c.rect(e[0] + dir * s, Math.round(y + slope * s) - 1, Math.min(3, w - s), Math.max(fade > 0.55 ? 2 : 1, Math.ceil(Math.abs(slope * Math.min(3, w - s)))));
      }
      c.fill();
    });
  }
  put(now.pos, (c) => {
    for (const [x, y] of eye) {
      c.fillStyle = css(EYES);
      c.fillRect(x - 1, y - 1, 3, 2);
      c.fillStyle = "rgb(255,214,170)";
      c.fillRect(x, y - 1, 1, 1);
    }
  });
}

// -- what he does to the floor ----------------------------------------------

/** Four claws dragged through the floor, `dx`,`dy` art pixels long. */
export interface Rip {
  from: Vec2;
  /** Art pixels from its start to its end. */
  dx: number;
  dy: number;
  /** When his claws are at its start, and at its end. */
  t0: number;
  t1: number;
  art: HTMLCanvasElement;
}
const PAD = 26;

/** The lit edge of a cut in a floor of this colour, the cut, and the bottom of it. */
const cutIn = (tone: Rgb): Rgb[] => [lit(tone, 1.55), lit(tone, 0.42), lit(tone, 0.2)];
export function ripArt(dx: number, dy: number, inks: readonly Rgb[], seed: number, claws: number, gap: number, bow = 0.07): HTMLCanvasElement {
  const { cv, c } = canvas(Math.ceil(Math.abs(dx)) + PAD * 2, Math.ceil(Math.abs(dy)) + PAD * 2);
  c.translate(PAD + Math.max(0, -dx), PAD + Math.max(0, -dy));
  const n = Math.ceil(Math.hypot(dx, dy));
  const [lip, cut, deep] = inks.map(css);
  for (const lay of [0, 1])
    for (let k = 0; k < claws; k++) {
      const [a, b] = [0.13 * hash(seed + k * 3), 1 - 0.16 * hash(seed + k * 5 + 1)];
      const off = (k - (claws - 1) / 2) * gap;
      for (let s = Math.floor(a * n); s < b * n; s++) {
        const u = (s / n - a) / (b - a);
        // Bites in deep, and comes out of the floor in a scratch.
        const wide = Math.round(4.6 * Math.min(1, u * 7) * (1 - u) ** 0.6);
        if (!wide || (wide === 1 && hash(seed + k * 31 + (s >> 2)) < 0.3)) continue;
        const x = Math.round((dx * s) / n);
        // A slash, not a ruled line.
        const y = Math.round((dy * s) / n + off - n * bow * Math.sin(Math.PI * u) + 0.8 * Math.sin(s / 13 + k + seed));
        if (lay) {
          c.fillStyle = cut;
          c.fillRect(x, y, 1, wide);
          c.fillStyle = deep;
          c.fillRect(x, y, 1, Math.max(1, wide - 1));
        } else {
          // The broken edge catches the light here and there, and chips lie by it.
          c.fillStyle = lip;
          if (wide > 1 && hash(seed + k * 17 + (s >> 2)) < 0.55) c.fillRect(x, y + wide, 1, 1);
          if (wide > 1 && hash(seed + k * 7 + s) < 0.07) c.fillRect(x, y + (hash(s) < 0.5 ? wide + 1 : -2), 2, 1);
        }
      }
    }
  return cv;
}

/** Every mark of his round: across the room on each pass, at each turn, and the
 *  long ones he comes to a halt in. */
export function ripsOf(r: Round, toneAt: (p: Vec2) => Rgb, px: number, seed: number): Rip[] {
  const out: Rip[] = [];
  const add = (a: Vec2, b: Vec2, t0: number, t1: number, u0: number, u1: number, claws: number, gap: number, y = 0): void => {
    const from = { x: a.x + (b.x - a.x) * u0, y: a.y + (b.y - a.y) * u0 + y * px };
    const [dx, dy] = [((b.x - a.x) * (u1 - u0)) / px, ((b.y - a.y) * (u1 - u0)) / px];
    out.push({ from, dx, dy, t0: t0 + (t1 - t0) * u0, t1: t0 + (t1 - t0) * u1, art: ripArt(dx, dy, cutIn(toneAt({ x: from.x + (dx * px) / 2, y: from.y + (dy * px) / 2 })), seed + out.length * 13, claws, gap) });
  };
  for (let i = 1; i < TURNS; i++) {
    const t0 = PASSES[i];
    // Late in each run: the two long ones share a line, and would lie on each other.
    const u = (i === 1 ? 0.28 : 0.46) + 0.1 * hash(seed + i);
    add(r.turns[i - 1], r.turns[i], t0, t0 + PASS, u, u + 0.36, 4, 7);
  }
  r.turns.forEach((p, i) => {
    const way = (i ? p.x > r.turns[i - 1].x : p.x > r.at.x) ? 1 : -1;
    const t0 = RIPS[i];
    add({ x: p.x - way * 16 * px, y: p.y }, { x: p.x + way * 34 * px, y: p.y + 5 * px }, t0 - 20, t0 + 55, 0, 1, 4, 6, -2);
  });
  const last = r.turns[TURNS - 1];
  add(last, r.at, DIGS_IN, DIGS_IN + 300, 0.45, 0.97, 3, 5, -13);
  add(last, r.at, DIGS_IN, DIGS_IN + 340, 0.42, 1, 3, 5, 3);
  return out;
}

/** A mark as far as his claws have got; all of it by then on. */
export function drawRip(c: Ctx, rip: Rip, t: number): void {
  const u = clamp01((t - rip.t0) / (rip.t1 - rip.t0));
  if (u <= 0) return;
  const { art, dx, dy } = rip;
  const w = Math.round(PAD + Math.abs(dx) * u + (u === 1 ? PAD : 0));
  const sx = dx < 0 ? art.width - w : 0;
  c.drawImage(art, sx, 0, w, art.height, Math.round(-PAD - Math.max(0, -dx)) + sx, Math.round(-PAD - Math.max(0, -dy)), w, art.height);
}

/** What flies up where he digs in, from the turn at `turn` (art pixels round it). */
export function spray(c: Ctx, t: number, i: number, way: number, tone: Rgb, seed: number): void {
  const at = RIPS[i];
  dust(c, t, { at, x: way * 26, y: -2, n: 10, r: 31, color: lit(tone, 1.9), seed: seed + i, life: 560, up: 12 });
  grit(c, t, { at: at + 20, x: way * 24, y: -4, n: 18, colors: [lit(tone, 1.9), EARTH, EARTH_DK], vx: 84, vy: 100, seed: seed + i * 7, spread: 12, lie: 420 });
}

const shiver = (t: number) => (Math.floor(t / 55) % 2 ? 1 : 0);

/** How the room takes it: a knock at every turn, and his roar. */
export function shaken(t: number): Vec2 {
  const knock = RIPS.some((at) => t > at && t < at + 110);
  const roars = t > ROARS && t < ROARS + 760;
  return { x: roars ? shiver(t) : 0, y: knock || (roars && t < ROARS + 420) ? shiver(t + 25) : 0 };
}

/** The roar running out over the floor. It goes on when he is already in the fight. */
export const RUNG = ROARED + 700;
export function ringing(c: Ctx, t: number, tone: Rgb): void {
  cry(c, t, ROARS, ROARED - ROARS + 210, -4, 190, lit(tone, 3.6));
  cry(c, t, ROARS + 45, ROARED - ROARS + 210, -4, 190, lit(tone, 2.2));
}

/** He stands, and lets them know. */
export function stance(t: number, tone: Rgb): (c: Ctx) => void {
  const f = frameAt(STANCE, t - HALTS);
  return (c) => {
    shadow(c, 0, -3, 32 + 6 * (1 - ease((t - HALTS) / 400)), 10);
    cell(c, "dire_alpha_s_roar", f);
    // It blows the dust off the floor in front of him.
    for (const [i, r] of [54, 82, 104].entries()) dust(c, t, { at: ROARS + 20 + i * 80, y: 6 + i * 3, n: 12 + i * 3, r, color: lit(tone, 1.9 - i * 0.2), seed: 5 + i, life: 560 });
    grit(c, t, { at: ROARS + 40, y: 4, n: 20, colors: [lit(tone, 1.9), EARTH], vx: 150, vy: 60, seed: 9, spread: 30, lie: 320 });
  };
}
