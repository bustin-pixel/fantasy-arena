// ============================================================================
// SeraphFx — what Seraphiel's big moves look like (kits/fallenSeraph does them,
// engine/BossFx shows them with everybody else's).
//
//   Judgement    a beam that goes about with whoever it is on. It thins to a thread,
//                the floor lights up, and a pillar of golden fire comes down there.
//   His prayer   a ring of gold round him that fills; cracks where they hit him; it
//                rises into him, or flies to pieces.
//   Choir        light runs over the floor to two spots and splits it. Two dead singers
//                climb out, a golden thread from each to him, and a veil about him.
//   Last Flight  he goes up and pours fire down the lanes, and comes down in the middle.
//
// All in whole sprite pixels. What does not move is painted once and kept.
// ============================================================================
import type { BossMove, FloorMark, MarkShape, Unit, Vec2 } from "@/types";
import { dir8Index, getPixelFrame } from "@/assets/imageSprites";
import { along, MARK_DEPTH } from "@/engine/BossMoves";
import { clamp01, css, dust, ease, grit, hash, inPixels, lit, picture, seedOf, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { cell } from "@/engine/EntranceWilds";
import { look, noises, ofHex, point } from "@/engine/ForgeFx";
import { singing } from "@/engine/kits/fallenSeraph";
import {
  ALOFT, BEAM_FALLS, BEAM_STOPS, CHOIR_CALLS, CRASHES, FLIGHT_TICKS, flownAt, JUDGE_TICKS, LANE_BURNS, LANE_COUNT, LANE_FLOWN, OVER_MIDDLE, PILLAR_R, PILLAR_STRIKES,
  PRAYER_HEARD, PRAYER_KNEELS, REEL_TICKS, SINGER_GONE, SINGS_AT, SONG_ENDS, WINGS_BEAT,
} from "@/engine/kits/fallenSeraphBeats";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { disc, pixelLine } from "@/engine/pixels";
import { byPoint, FLAME, flameOf, ring } from "@/engine/WardenFx";

const FEET = 26;
const TICK = 50;
const SKY = 600;
/** Holy light, from the heart of it outwards. */
const GOLD: Rgb[] = [[255, 255, 255], [255, 246, 208], [252, 211, 77], [214, 150, 38], [138, 90, 18]];
const STONES: Rgb[] = [[112, 106, 122], [78, 74, 90], [146, 140, 156]];
const FEATHER: Rgb[] = [[52, 42, 66], [34, 27, 45], [78, 62, 96]];

// --- which picture of his ---------------------------------------------------------

const turn = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);

export function seraphClip({ id, t }: BossMove): [clip: string, frame: number] {
  if (id === "judgement") {
    if (t < BEAM_STOPS) return ["judge", t < 4 ? 0 : turn(t, 4, 1, 2)];
    if (t < PILLAR_STRIKES - 1) return ["judge", 3];
    return ["judge", t < PILLAR_STRIKES + 4 ? 4 : t < JUDGE_TICKS - 3 ? 5 : 6];
  }
  if (id === "prayer") {
    if (t < PRAYER_HEARD) return ["pray", t < PRAYER_KNEELS - 4 ? 0 : turn(t, 8, 1, 2)];
    return ["pray", t < PRAYER_HEARD + 8 ? 3 : 4];
  }
  if (id === "prayer_breaks") return ["reel", t < 6 ? 0 : t < REEL_TICKS - 7 ? turn(t, 9, 1, 2) : 3];
  if (id === "choir") return ["choir", t < 5 ? 0 : t < CHOIR_CALLS ? turn(t, 4, 1, 2) : t < CHOIR_CALLS + 10 ? 3 : 4];
  if (t < WINGS_BEAT) return ["fly", t < 6 ? 0 : 1];
  if (t < WINGS_BEAT + 4) return ["fly", 2];
  if (t < OVER_MIDDLE) return ["fly", turn(t, 3, 3, 4)];
  if (t < CRASHES) return ["fly", 7];
  return ["fly", t < CRASHES + 6 ? 8 : t < FLIGHT_TICKS - 8 ? turn(t, 10, 9, 2) : 11];
}

/** How high he is over the floor, in the field's own measure. Lower where the wall is
 *  near: a computer's screen ends where the field does, and he is 160 from foot to
 *  halo there. */
export function flightLift(u: Unit, mv: BossMove, frac: number): number {
  const t = mv.t + frac;
  if (t <= WINGS_BEAT || t >= CRASHES) return 0;
  const high = Math.max(9, Math.min(62, u.pos.y - 147));
  const up = ease((t - WINGS_BEAT) / (ALOFT - WINGS_BEAT));
  const drop = clamp01((t - OVER_MIDDLE) / (CRASHES - OVER_MIDDLE));
  return (high * up + 2.5 * Math.sin((t / 12) * TAU) * up) * (1 - drop * drop);
}

/** The way he looks up there: down the lane he is on, or already down the next. */
export function flightLooks(mv: BossMove): Vec2 {
  const [from, to] = [mv.from, mv.aim];
  if (mv.t < CRASHES && mv.air && mv.t >= mv.air[1]) {
    const next = mv.marks!.find((m, i) => m.to && mv.t < flownAt(i));
    if (next) return { x: next.to!.x - next.pos.x, y: next.to!.y - next.pos.y };
  }
  return { x: to.x - from.x, y: to.y - from.y };
}

/** Where the light of his staff is, by the way he faces (sprite px from his feet; read
 *  off the pictures): held to the sky, and held down out of the air. */
const swing = (dir: number, side: number, front: number, high: number): Vec2 => {
  const [s, q] = [Math.sin((dir * Math.PI) / 4), Math.cos((dir * Math.PI) / 4)];
  return { x: Math.round(side * q + front * s), y: Math.round(-high - 0.5 * (side * s - front * q)) };
};
const heldUp = (dir: number): Vec2 => swing(dir, -35, 8, 134);
const heldDown = (dir: number): Vec2 => swing(dir, -20, 51, 27);
const facing = (v: Vec2): number => dir8Index(v.x, v.y);

// --- light and fire ------------------------------------------------------------------

/** A shaft of light down to 0,0: rows of it, wider in its foot. `w`: half as wide. */
function shaft(c: Ctx, w: number, from: number, alpha: number, ms = 0): void {
  c.globalCompositeOperation = "lighter";
  for (const [part, a, i] of [[1, 0.12, 2], [0.78, 0.09, 2], [0.56, 0.1, 2], [0.3, 0.15, 1]] as const) {
    const half = Math.max(1, Math.round(w * part));
    const foot = half * MARK_DEPTH;
    c.globalAlpha = alpha * a;
    c.fillStyle = css(GOLD[i]);
    if (from < 0) c.fillRect(-half, Math.round(from), half * 2, Math.round(-from));
    for (let y = 0; y < foot; y++) {
      const x = Math.round(half * Math.sqrt(1 - (y / foot) ** 2));
      c.fillRect(-x, y, x * 2, 1);
    }
  }
  // Slower and quicker streaks in it, as of dust in the sun.
  c.fillStyle = css(GOLD[1]);
  for (let i = 0; w > 12 && i < 9; i++) {
    const u = Math.sin(ms / (900 + 260 * hash(i)) + i * 2.1);
    c.globalAlpha = alpha * (0.05 + 0.07 * hash(i * 3.3)) * (1 - Math.abs(u) * 0.6);
    c.fillRect(Math.round(u * w * 0.9), Math.round(from), i % 3 ? 2 : 4, Math.round(-from + 4));
  }
  c.globalAlpha = 1;
  c.globalCompositeOperation = "source-over";
}

// The pillar: a piece of it that fits on itself, in three widths and four pictures.
const PILE = { h: 128, pics: 4 };
const piles = new Map<number, HTMLCanvasElement>();
const INKS = ["#8a4a10", "#dc941e", "#fcd34d", "#fff0b0", "#ffffff"].map(ofHex);
function pileOf(wide: number): HTMLCanvasElement {
  let cv = piles.get(wide);
  if (cv) return cv;
  const { h, pics } = PILE;
  const n = noises();
  cv = byPoint(wide * pics, h * 3, (all) => {
    for (let size = 0; size < 3; size++)
      for (let p = 0; p < pics; p++)
        for (let y = 0; y < h; y++)
          for (let x = 0; x < wide; x++) {
            const out = Math.abs(x + 0.5 - wide / 2) / ((wide / 2) * [0.24, 0.6, 0.94][size]);
            // (It licks upwards: long streaks, and torn at the sides.)
            const heat = 1.62 - out * 1.36 + (look(n, x * 3 + p * 41 + size * 17, y) - 0.5) * 1.2;
            if (heat < 0.24) continue;
            all[(size * h + y) * wide * pics + p * wide + x] = INKS[heat < 0.42 ? 0 : heat < 0.66 ? 1 : heat < 0.98 ? 2 : heat < 1.24 ? 3 : 4];
          }
  }).cv;
  if (piles.size > 2) piles.delete(piles.keys().next().value!);
  piles.set(wide, cv);
  return cv;
}
const pillarWide = (ratio: number): number => Math.round(PILLAR_R * ratio * 0.86) * 2;

/** `size` 0..2, its foot on 0,0, `ms` for how far it has run up. */
function drawPile(c: Ctx, wide: number, size: number, ms: number): void {
  const { h, pics } = PILE;
  const cv = pileOf(wide);
  const p = Math.floor(ms / 50) % pics;
  const up = Math.floor(ms / 50) * 26;
  const x = -wide / 2;
  // Its foot is round, like the mark it stands in.
  const half = wide / 2;
  const foot = Math.round(half * [0.24, 0.6, 0.94][size] * MARK_DEPTH * 0.8);
  for (let y = 0; y < foot; y++) {
    const w = Math.round((foot ? Math.sqrt(1 - (y / foot) ** 2) : 0) * half);
    c.drawImage(cv, p * wide + half - w, size * h + ((y + up) % h), w * 2, 1, -w, y, w * 2, 1);
  }
  for (let y = 0; y < SKY; ) {
    const at = (((-y + up - 1) % h) + h) % h;
    const n = Math.min(at + 1, SKY - y);
    c.drawImage(cv, p * wide, size * h + at + 1 - n, wide, n, x, -y - n, wide, n);
    y += n;
  }
}

/** One golden flame, foot at x,y; `size` 0..2. */
function flame(c: Ctx, x: number, y: number, size: number, ms: number, seed: number): void {
  const { w, h, pics, kinds } = FLAME;
  const p = Math.floor(ms / 75 + hash(seed + 1) * pics) % pics;
  const kind = Math.floor(hash(seed + 2) * kinds);
  c.drawImage(flameOf("left"), p * w, (kind * 3 + size) * h, w, h, Math.round(x - w / 2), Math.round(y) - h + 4, w, h);
}

/** Feathers that come down slowly, burnt at the tips. */
function feathers(c: Ctx, ms: number, n: number, from: number, wide: number, seed: number): void {
  for (let i = 0; i < n; i++) {
    const life = 1300 + 900 * hash(seed + i * 2.3);
    const s = ms / life;
    if (s >= 1) continue;
    const a = hash(seed + i * 5.1) * TAU;
    const out = wide * (0.3 + 0.7 * hash(seed + i * 3.7)) * (1 - (1 - Math.min(1, s * 2.4)) ** 2);
    const fall = s * s * 0.4 + s * 0.6;
    const x = Math.cos(a) * out + 7 * Math.sin(s * 9 + i * 2);
    const y = Math.sin(a) * out * 0.5 * fall - from * (1 - fall) * (0.6 + 0.6 * hash(seed + i));
    const lean = Math.sin(s * 9 + i * 2 + 1.2);
    c.globalAlpha = s > 0.85 ? (1 - s) / 0.15 : 1;
    for (let j = -3; j <= 3; j++) {
      c.fillStyle = j === 3 ? "#e08a2a" : css(FEATHER[j < -1 ? 1 : i % 3 ? 0 : 2]);
      c.fillRect(Math.round(x + j * 1.3), Math.round(y + j * lean * 0.8), 2, Math.abs(j) < 2 ? 2 : 1);
    }
  }
  c.globalAlpha = 1;
}

/** Cracks with light in them, in the floor round 0,0; `hot` 1..0 as it goes out. */
function cracks(c: Ctx, r: number, n: number, grown: number, hot: number, alpha: number, seed: number): void {
  c.globalAlpha = alpha;
  for (const light of [false, true])
  for (let i = 0; i < n; i++) {
    let a = (TAU * (i + 0.6 * hash(seed + i))) / n;
    let [x, y] = [0, 0];
    const long = Math.round(r * (0.55 + 0.45 * hash(seed + i * 3)) * grown);
    for (let s = 0; s < long; s++) {
      if (s % 6 === 0) a += (hash(seed + i * 5 + s) - 0.5) * 0.9;
      x += Math.cos(a);
      y += Math.sin(a) * MARK_DEPTH;
      const wide = s < long * 0.35 ? 3 : 2;
      if (!light) {
        c.fillStyle = "#0d090d";
        c.fillRect(Math.round(x) - 1, Math.round(y) - 1, wide, wide);
        continue;
      }
      const glow = hot * 1.25 - s / long;
      if (glow <= 0) break;
      c.fillStyle = css(GOLD[glow > 0.75 ? 1 : glow > 0.4 ? 2 : glow > 0.15 ? 3 : 4]);
      c.fillRect(Math.round(x), Math.round(y), s < long * 0.25 ? 2 : 1, 1);
    }
  }
  c.globalAlpha = 1;
}

/** Small stars that go round a head: he does not know where he is. */
export function dizzy(c: Ctx, y: number, ms: number, alpha: number): void {
  c.globalAlpha = alpha;
  for (let i = 0; i < 4; i++) {
    const a = ms / 260 + (i / 4) * TAU;
    const [x, h] = [Math.round(Math.cos(a) * 25), Math.round(y + Math.sin(a) * 7)];
    c.fillStyle = css(GOLD[Math.sin(a) > 0 ? 1 : 3]);
    c.fillRect(x - 2, h, 5, 1);
    c.fillRect(x, h - 2, 1, 5);
    c.fillStyle = css(GOLD[Math.sin(a) > 0 ? 0 : 2]);
    c.fillRect(x - 1, h - 1, 3, 3);
  }
  c.globalAlpha = 1;
}

// --- the marks --------------------------------------------------------------------------

/** While it looks for its spot: a pool of light, and a rim in pieces that goes round. */
export function drawBeamMark(c: Ctx, m: FloorMark, frac: number, ratio: number): void {
  const R = m.r * ratio;
  const t = m.t + frac;
  const p = clamp01(t / 4);
  c.globalAlpha = 0.16 * p;
  disc(c, 0, 0, R, R * MARK_DEPTH, css(GOLD[2]));
  disc(c, 0, 0, R * 0.62, R * 0.62 * MARK_DEPTH, css(GOLD[1]));
  c.globalAlpha = p;
  const n = Math.round(R * 6);
  for (let i = 0; i < n; i++) {
    if ((i / n) * 10 % 1 > 0.62) continue;
    const a = (i / n) * TAU + t * 0.045;
    const [x, y] = [Math.round(Math.cos(a) * R), Math.round(Math.sin(a) * R * MARK_DEPTH)];
    c.fillStyle = css(GOLD[2]);
    c.fillRect(x - 1, y - 1, 3, 3);
    c.fillStyle = css(GOLD[1]);
    c.fillRect(x, y - 1, 1, 1);
  }
  c.globalAlpha = 1;
}

/** In the ring where it will strike: the light in the floor comes up, and closes in. */
export function drawPillarMark(c: Ctx, m: FloorMark, frac: number, ratio: number): void {
  const p = clamp01((m.t + frac) / m.at);
  const R = m.r * ratio;
  c.globalAlpha = 0.16 + 0.3 * p;
  disc(c, 0, 0, R * (0.2 + 0.5 * p), R * (0.2 + 0.5 * p) * MARK_DEPTH, css(GOLD[2]));
  c.globalAlpha = 1;
  ring(c, R * (1 - 0.72 * p), GOLD[1], 0.25, 7, 2);
  cracks(c, R * 0.8, 7, clamp01(p * 1.5), 0.5 + 0.5 * p, 1, Math.round(m.pos.x + m.pos.y));
  disc(c, 0, 0, 3 + 5 * p, 2 + 4 * p, css(GOLD[0]));
}

interface Lane {
  lit: HTMLCanvasElement;
  burnt: HTMLCanvasElement;
  /** The pictures' corner, from the lane's start (sprite px). */
  x: number;
  y: number;
}
const lanes = new Map<string, Lane>();
/** A lane, painted once: how it lies in wait, and how it looks when he has been. */
function laneOf(m: MarkShape, ratio: number): Lane {
  const to = m.to!;
  const key = [m.pos.x, m.pos.y, to.x, to.y, ratio].join();
  let lane = lanes.get(key);
  if (lane) return lane;
  const edge = m.r + 4;
  const [x0, y0] = [Math.min(m.pos.x, to.x) - edge, Math.min(m.pos.y, to.y) - edge];
  const w = Math.ceil((Math.abs(to.x - m.pos.x) + edge * 2) * ratio);
  const h = Math.ceil((Math.abs(to.y - m.pos.y) + edge * 2) * ratio);
  const n = noises();
  const [soft, dark, red, soot, ash] = [point(252, 196, 70, 0.17), point(28, 8, 8, 0.75), ofHex("#e4502e"), point(14, 9, 10, 0.52), point(30, 20, 18, 0.34)];
  // How far each point is out of it (how the fight measures it: BossMoves, inMark), once.
  const [dx, dy] = [to.x - m.pos.x, (to.y - m.pos.y) / MARK_DEPTH];
  const all2 = dx * dx + dy * dy;
  const out = new Float32Array(w * h);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const [px, py] = [x0 + x / ratio - m.pos.x, (y0 + y / ratio - m.pos.y) / MARK_DEPTH];
      const u = Math.max(0, Math.min(1, (px * dx + py * dy) / all2));
      const [ex, ey] = [px - dx * u, py - dy * u];
      out[y * w + x] = (Math.sqrt(ex * ex + ey * ey) - m.r) * ratio;
    }
  const paint = (burnt: boolean) =>
    byPoint(w, h, (all) => {
      for (let i = 0; i < out.length; i++) {
        const o = out[i];
        if (o > 1) continue;
        if (!burnt) all[i] = o > 0 ? dark : o > -2 ? red : o > -3 ? dark : soft;
        else {
          const v = look(n, i % w, Math.floor(i / w) * 2);
          if (o <= -16 * v - 2) all[i] = v > 0.42 ? soot : ash;
        }
      }
    }).cv;
  lane = { lit: paint(false), burnt: paint(true), x: Math.round((x0 - m.pos.x) * ratio), y: Math.round((y0 - m.pos.y) * ratio) };
  lanes.set(key, lane);
  if (lanes.size > 8) lanes.delete(lanes.keys().next().value!);
  return lane;
}

/** A lane of his, from the tick it lights up till the last of it has gone out. */
function drawLightLane(c: Ctx, m: MarkShape, i: number, t: number, ratio: number): void {
  const art = laneOf(m, ratio);
  const [dx, dy] = [(m.to!.x - m.pos.x) * ratio, (m.to!.y - m.pos.y) * ratio];
  const long = Math.hypot(dx, dy);
  const flown = t - flownAt(i);
  const s = t - m.since!;
  const over = t - m.at;
  if (flown > 0) {
    c.globalAlpha = clamp01(flown / 8) * (1 - clamp01((over - 14) / 14));
    c.drawImage(art.burnt, art.x, art.y);
  }
  c.globalAlpha = clamp01(s / 4) * (1 - clamp01((flown - LANE_FLOWN) / 6));
  c.drawImage(art.lit, art.x, art.y);
  // Which way he will come: arrows of light that run down it, faster the nearer it is.
  const [ux, uy] = [dx / long, dy / long];
  if (flown < LANE_FLOWN) {
    const p = clamp01(s / (flownAt(i) - m.since!));
    for (let d = ((s * (3 + 4 * p)) % 46) - 10; d < long; d += 46) {
      if (d < 6 || d > long * Math.min(1, p * 2.2) || (flown > 0 && d < (flown / LANE_FLOWN) * long)) continue;
      for (const [grow, ink] of [[1, "rgba(28,14,8,0.75)"], [0, css(GOLD[2])], [-1, css(GOLD[1])]] as const)
        for (let j = -14; j <= 14; j++) {
          const back = d - Math.abs(j) * 0.75;
          c.fillStyle = ink;
          c.fillRect(Math.round(ux * back - uy * j) - 1 - grow, Math.round(uy * back + ux * j * MARK_DEPTH) - 1 - grow, 4 + grow * 2, 4 + grow * 2);
        }
    }
  }
  c.globalAlpha = 1;
  if (flown <= 0) return;
  // What he pours burns behind him, all across the lane.
  const [px, py] = [-uy, ux];
  const half = m.r * ratio * 0.74;
  const flames: [number, number, number, number][] = [];
  for (let d = 8, j = 0; d < long + 10; d += 19, j++)
    for (const side of [-1, 0, 1]) {
      const seed = i * 97 + j * 13 + side * 5;
      const x = ux * d + px * side * half + (hash(seed) - 0.5) * 14;
      const y = uy * d + py * side * half * MARK_DEPTH + (hash(seed + 4) - 0.5) * 10;
      const since = flown - along(m, { x: m.pos.x + x / ratio, y: m.pos.y + y / ratio }) * LANE_FLOWN;
      const size = Math.min(since / 2, (LANE_FLOWN + LANE_BURNS + 7 * hash(seed + 6) - flown) / 2, side ? 1.9 : 2.6);
      if (since > 0 && size > 0) flames.push([x, y, Math.min(2, Math.floor(size)), seed]);
    }
  for (const [x, y, size, seed] of flames.sort((a, b) => a[1] - b[1])) flame(c, x, y, size, t * TICK, seed);
}

// --- his prayer -----------------------------------------------------------------------------

const HALO_R = 66;
/** The ring round him while he prays: dark where it is still empty, and cracked where
 *  they have hit him. */
function drawPrayer(c: Ctx, mv: BossMove, frac: number, ratio: number, seed: number, jolt: number): void {
  const t = mv.t + frac;
  const R = HALO_R * ratio;
  const p = clamp01((t - PRAYER_KNEELS) / (PRAYER_HEARD - PRAYER_KNEELS));
  const there = clamp01(t / 6);
  const broken = clamp01(mv.cracks!);
  c.globalAlpha = there * (0.1 + 0.2 * p);
  disc(c, 0, 0, R, R * MARK_DEPTH, css(GOLD[2]));
  c.globalAlpha = there;
  const pieces = 9;
  const n = Math.round(R * 7);
  for (const [grow, dark] of [[2, true], [0, false]] as const)
    for (let i = 0; i < n; i++) {
      const u = i / n;
      const piece = Math.floor(u * pieces);
      // Every piece that has come loose sits a little off, and there is a gap before it.
      const loose = clamp01(broken * pieces - (hash(seed + piece * 7) * pieces - 0.6));
      if (loose > 0 && (u * pieces) % 1 < 0.05 + 0.1 * loose) continue;
      const off = loose * (2 + 4 * hash(seed + piece)) + (jolt > 0 ? (hash(piece + Math.floor(t)) - 0.4) * 4 * jolt : 0);
      const a = u * TAU - TAU / 4;
      const [x, y] = [Math.cos(a) * (R + off), Math.sin(a) * (R + off) * MARK_DEPTH];
      const full = u <= p;
      c.fillStyle = dark ? "rgba(20,12,14,0.85)" : css(full ? (p - u < 0.03 ? GOLD[0] : jolt > 0.5 ? GOLD[1] : GOLD[2]) : [128, 92, 46]);
      const w = (full ? 5 : 3) + grow;
      c.fillRect(Math.round(x - w / 2), Math.round(y - w / 2), w, w);
      if (!dark && full) {
        c.fillStyle = css(GOLD[0]);
        c.fillRect(Math.round(x - 1), Math.round(y - 2), 1, 1);
      }
    }
  if (broken > 0) cracks(c, R * 1.15, 9, 0.35 + 0.65 * broken, 0.7, there, seed);
  // The head of it.
  if (p > 0 && p < 1) {
    const a = p * TAU - TAU / 4;
    disc(c, Math.cos(a) * R, Math.sin(a) * R * MARK_DEPTH, 4, 4, css(GOLD[1]));
    disc(c, Math.cos(a) * R, Math.sin(a) * R * MARK_DEPTH, 2, 2, css(GOLD[0]));
  }
  c.globalAlpha = 1;
}

// --- the choir --------------------------------------------------------------------------------

/** From his feet to where one will come up: light runs over the floor, and it splits. */
function drawCall(c: Ctx, to: Vec2, t: number, seed: number): void {
  const p = clamp01((t - 5) / (CHOIR_CALLS - 10));
  const long = Math.hypot(to.x, to.y);
  for (const light of [false, true])
  for (let d = 18; d < long * p; d++) {
    const u = d / long;
    const bend = 4 * Math.sin(d * 0.16 + seed) * Math.sin(Math.PI * u);
    const [x, y] = [Math.round(to.x * u - (to.y / long) * bend), Math.round(to.y * u + (to.x / long) * bend)];
    if (!light) {
      c.fillStyle = "rgb(24,15,16)";
      c.fillRect(x - 1, y - 1, 5, 5);
      continue;
    }
    c.fillStyle = css(GOLD[u > p - 0.12 ? 0 : (d + Math.floor(t * 3)) % 9 < 4 ? 1 : 2]);
    c.fillRect(x, y, 3, 3);
  }
  const q = clamp01((t - 12) / (CHOIR_CALLS - 12));
  if (q <= 0) return;
  c.save();
  c.translate(Math.round(to.x), Math.round(to.y));
  c.globalAlpha = 0.35 * q;
  disc(c, 0, 0, 20 * q, 20 * q * 0.5, css(GOLD[2]));
  c.restore();
  c.save();
  c.translate(Math.round(to.x), Math.round(to.y));
  cracks(c, 26, 7, q, 0.6 + 0.4 * q, 1, seed);
  c.restore();
}

const RISEN = 11;
const LIES = 1500;
/** How high one stands over the floor, in sprite pixels. */
export const SINGER_TOP = 58;
const MOUTH = -43;

/** One of the choir: out of the floor, singing, back into it; or struck down. */
export function drawSinger(ctx: Ctx, k: number, u: Unit, frac: number, now: number): void {
  const g = u.growth!;
  const gone = u.state === "dead" ? deadFor(u, now) * 1000 : -1;
  if (gone > LIES || (u.eaten && gone >= 0)) return;
  const seed = seedOf(u.uid);
  const t = g.t + frac;
  const ms = t * TICK;
  inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
    if (gone >= 0) {
      if (gone > LIES - 500) c.globalAlpha = gone > LIES - 250 ? 0.35 : 0.7;
      const f = getPixelFrame("grave_chorister", 0, "dead", clamp01(gone / 640));
      if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
      c.globalAlpha = 1;
      grit(c, gone, { at: 0, y: -34, n: 12, colors: [GOLD[1], GOLD[2]], vx: 60, vy: 60, seed, spread: 14, lie: 240 });
      return;
    }
    const sings = singing(u);
    const sinks = clamp01((t - SONG_ENDS) / (SINGER_GONE - SONG_ENDS));
    const p = clamp01(t / SINGS_AT) * (1 - sinks);
    // The hole it stands in, with light in it.
    disc(c, 0, 0, 13 * Math.min(1, p * 3), 5 * Math.min(1, p * 3), "rgba(12,8,14,0.8)");
    cracks(c, 24, 7, Math.min(1, p * 2 + 0.4), sings ? 0.75 + 0.15 * Math.sin(ms / 160) : 0.35, Math.min(1, p * 4), seed);
    if (sings) {
      c.globalAlpha = 0.3 + 0.08 * Math.sin(ms / 160);
      disc(c, 0, 0, 24, 11, css(GOLD[2]), 0.72);
      c.globalAlpha = 1;
    }
    const f = p < 1 ? Math.min(RISEN, Math.floor(p * (RISEN + 1))) : sings ? turn(t, 5, 12, 2) : 14;
    cell(c, "grave_chorister_s_rise", f, 0, u.hitFlash > 0 ? (g.t % 2 ? 1 : -1) : 0);
    // Its song: thin golden bows, out from the mouth to either side.
    if (sings)
      for (let r = 0; r < 3; r++) {
        const s = (ms / 780 + r / 3) % 1;
        const rad = 8 + 20 * s;
        c.fillStyle = css(GOLD[s < 0.35 ? 1 : s < 0.7 ? 2 : 3]);
        for (let i = 0; i < rad * 3; i++) {
          const a = (TAU * i) / (rad * 3);
          if (Math.abs(Math.cos(a)) < 0.72 || hash(i * 1.9 + r) < s * 0.6) continue;
          c.fillRect(Math.round(Math.cos(a) * rad), Math.round(MOUTH + Math.sin(a) * rad * 0.9), 1, 1);
        }
      }
    grit(c, ms, { at: 0, n: 16, colors: [STONES[0], STONES[1], GOLD[2]], vx: 60, vy: 130, seed, spread: 10, lie: 420 });
    dust(c, ms, { at: 20, n: 9, r: 26, color: STONES[0], seed, life: 520 });
    const down = ms - SONG_ENDS * TICK;
    if (down > 0) dust(c, down, { at: 60, n: 8, r: 20, color: STONES[1], seed, life: 620 });
  });
}

/** The points of a thread from one's mouth to him, which swings while it is sung on. */
function threadOf(a: Vec2, b: Vec2, ms: number, seed: number): [number, number][] {
  const n = Math.max(6, Math.round(Math.hypot(b.x - a.x, b.y - a.y) / 4));
  return Array.from({ length: n + 1 }, (_, i) => {
    const u = i / n;
    const free = Math.sin(Math.PI * u);
    return [a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u + free * (9 + 2.6 * Math.sin(u * 15 - ms / 75 + seed))];
  });
}
function drawThread(c: Ctx, a: Vec2, b: Vec2, ms: number, seed: number): void {
  const pts = threadOf(a, b, ms, seed);
  c.fillStyle = "rgba(40,20,6,0.55)";
  pixelLine(c, pts.map(([x, y]) => [x, y + 2]), 2, true);
  c.fillStyle = css(GOLD[3]);
  pixelLine(c, pts, 2, true);
  c.fillStyle = css(GOLD[1]);
  pixelLine(c, pts, 1, true);
  // What runs along it, to him.
  for (let i = 0; i < 4; i++) {
    const u = (ms / 620 + i / 4 + seed * 0.13) % 1;
    const [x, y] = pts[Math.floor(u * (pts.length - 1))];
    disc(c, x, y, 2, 2, css(GOLD[1]));
    disc(c, x, y, 1, 1, css(GOLD[0]));
  }
}

/** Nothing gets through: light that goes round him in bows, brighter when they try. */
function drawVeil(c: Ctx, ms: number, struck: number, back: boolean): void {
  for (let bow = 0; bow < 5; bow++) {
    const y = -14 - bow * 23;
    const r = [38, 47, 50, 44, 30][bow];
    const n = Math.round(r * 5);
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU;
      if (Math.sin(a) < 0 !== back) continue;
      const u = (((i / n) * 3 + (bow % 2 ? -1 : 1) * (ms / 2600) + bow * 0.37) % 1 + 1) % 1;
      if (u > (struck > 0 ? 0.8 : 0.5)) continue;
      c.globalAlpha = (back ? 0.45 : 0.95) * (struck > 0 ? 1 : 0.45 + u * 1.1);
      c.fillStyle = css(GOLD[struck > 0.5 ? 0 : u > 0.36 ? 0 : u > 0.2 ? 1 : 2]);
      c.fillRect(Math.round(Math.cos(a) * r), Math.round(y + Math.sin(a) * r * 0.3), 1, struck > 0 || u > 0.25 ? 2 : 1);
    }
  }
  c.globalAlpha = 1;
}

// --- once they have happened --------------------------------------------------------------------

interface After {
  kind: "pillar" | "heard" | "shatter" | "snap" | "beat" | "crash";
  uid: string;
  pos: Vec2;
  at: number;
  /** A thread: from here to there, sprite px. */
  thread?: [Vec2, Vec2];
}
const LASTS = { pillar: 2.2, heard: 0.9, shatter: 1.1, snap: 0.7, beat: 2.2, crash: 3.4 };
const after: After[] = [];
const did = new Set<string>();
/** Whose thread runs where, and how far his ring had cracked, and when last. */
const threads = new Map<string, { by: string; pos: Vec2; thread: [Vec2, Vec2] }>();
const cracked = new Map<string, { was: number; at: number }>();
/** The fight's own time (see ForgeFx). */
let clock = 0;
let lastSim = 0;
let lastWall = 0;

const chest = (u: Unit): number => (u.bossMove?.id === "prayer" ? -44 : -62);

/** `sim`: seconds of the fight so far. */
export function observeSeraph(units: readonly Unit[], now: number, ratio: number, fresh: boolean, sim: number): void {
  clock += sim > lastSim ? sim - lastSim : Math.max(0, now - lastWall);
  [lastSim, lastWall] = [sim, now];
  if (fresh) {
    after.length = 0;
    did.clear();
    threads.clear();
    cracked.clear();
  }
  const tied = new Set<string>();
  for (const u of units) {
    if (u.defId === "choir_singer") {
      const him = singing(u) ? units.find((o) => o.uid === u.growth!.by && o.state !== "dead") : undefined;
      if (!him) continue;
      tied.add(u.uid);
      threads.set(u.uid, { by: him.uid, pos: { ...u.pos }, thread: [{ x: 0, y: MOUTH }, { x: (him.pos.x - u.pos.x) * ratio, y: (him.pos.y - u.pos.y) * ratio + chest(him) }] });
      continue;
    }
    if (u.defId !== "fallen_seraph") continue;
    const mv = u.state === "dead" ? undefined : u.bossMove;
    const once = (key: string, on: boolean, then: () => void) => {
      if (!on) did.delete(u.uid + key);
      else if (!did.has(u.uid + key)) {
        did.add(u.uid + key);
        if (!fresh) then();
      }
    };
    const leave = (kind: After["kind"], pos: Vec2, since: number) => after.push({ kind, uid: u.uid, pos: { ...pos }, at: clock - (mv!.t - since) * (TICK / 1000) });
    once("pillar", mv?.id === "judgement" && mv.t >= PILLAR_STRIKES, () => {
      leave("pillar", mv!.marks![1].pos, PILLAR_STRIKES);
      shakeRoom(now, 6);
    });
    once("heard", mv?.id === "prayer" && mv.t >= PRAYER_HEARD, () => leave("heard", u.pos, PRAYER_HEARD));
    once("shatter", mv?.id === "prayer_breaks", () => {
      leave("shatter", u.pos, 0);
      shakeRoom(now, 5);
    });
    once("beat", mv?.id === "last_flight" && mv.t >= WINGS_BEAT, () => {
      leave("beat", mv!.from, WINGS_BEAT);
      shakeRoom(now, 4);
    });
    once("crash", mv?.id === "last_flight" && mv.t >= CRASHES, () => {
      leave("crash", u.pos, CRASHES);
      shakeRoom(now, 10);
    });
    if (mv?.id === "prayer") {
      const was = cracked.get(u.uid);
      if (!was || mv.cracks! > was.was) cracked.set(u.uid, { was: mv.cracks!, at: was && mv.cracks! > was.was ? clock : -9 });
    } else cracked.delete(u.uid);
  }
  for (const [uid, { pos, thread }] of threads) {
    if (tied.has(uid)) continue;
    threads.delete(uid);
    after.push({ kind: "snap", uid, pos, at: clock, thread });
  }
  for (let i = after.length - 1; i >= 0; i--) if (clock - after[i].at > LASTS[after[i].kind]) after.splice(i, 1);
}

/** On the floor, under everybody. */
export function drawSeraphGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number): void {
  for (const a of after) {
    const { kind } = a;
    if (kind === "snap") continue;
    const s = clock - a.at;
    const seed = seedOf(a.uid) + Math.round(a.pos.x);
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      const big = kind === "crash";
      if (kind === "pillar" || big) {
        const all = LASTS[kind];
        const fade = clamp01((all - s) / 0.8);
        const R = (big ? 74 : PILLAR_R * 0.72) * ratio;
        c.globalAlpha = 0.45 * fade;
        disc(c, 0, 0, R * 0.72, R * 0.72 * MARK_DEPTH, "#0b0709");
        c.globalAlpha = 1;
        cracks(c, R, big ? 13 : 9, Math.min(1, s * 9), 1 - clamp01((s - 0.3) / (all * 0.6)), fade, seed);
      }
      const q = s / (big ? 0.75 : 0.5);
      if (q < 1) {
        const far = { crash: 118, pillar: 78, beat: 70, shatter: 84, heard: 78 }[kind] * ratio;
        for (const [late, thick] of [[0, 2], [0.16, 1]] as const) if (q > late) ring(c, 10 + far * ease(q - late), kind === "beat" ? STONES[2] : GOLD[q < 0.4 ? 0 : q < 0.7 ? 1 : 2], 0.15 + 0.75 * q, seed + late * 50, thick);
      }
    });
  }
  for (const u of units) {
    if (u.defId !== "fallen_seraph" || u.state === "dead") continue;
    // (Painted while he comes in, not in the middle of his fire.)
    flameOf("left"), pileOf(pillarWide(ratio));
    if (u.bossTier) picture("grave_chorister_s_rise");
    const mv = u.bossMove;
    if (!mv) continue;
    const t = mv.t + frac;
    const feet = { x: u.pos.x, y: u.pos.y + FEET };
    if (mv.id === "prayer") {
      const hit = cracked.get(u.uid);
      if (t < PRAYER_HEARD) inPixels(ctx, feet, k, (c) => drawPrayer(c, mv, frac, ratio, seedOf(u.uid), hit ? clamp01(1 - (clock - hit.at) / 0.16) : 0));
    }
    if (mv.id === "choir" && t < CHOIR_CALLS + 1)
      inPixels(ctx, feet, k, (c) => mv.spots!.forEach((p, i) => drawCall(c, { x: (p.x - u.pos.x) * ratio, y: (p.y - u.pos.y) * ratio }, t, i * 31 + 5)));
    if (mv.id === "last_flight")
      mv.marks!.forEach((m, i) => {
        if (m.to && t < m.at + 28) inPixels(ctx, { x: m.pos.x, y: m.pos.y + FEET }, k, (c) => drawLightLane(c, m, i, t, ratio));
      });
    if (guardedNow(u)) inPixels(ctx, feet, k, (c) => drawVeil(c, clock * 1000, (u.seraph!.told - 15) / 5, true));
  }
}
/** Does one of them sing for him? */
const guardedNow = (u: Unit): boolean => [...threads.values()].some((t) => t.by === u.uid);

/** Over everybody. */
export function drawSeraphOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number): void {
  for (const [uid, { pos, thread }] of threads) inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => drawThread(c, thread[0], thread[1], clock * 1000, seedOf(uid) % 7));
  for (const u of units) {
    if (u.defId !== "fallen_seraph" || u.state === "dead") continue;
    const feet = { x: u.pos.x, y: u.pos.y + FEET };
    if (guardedNow(u)) inPixels(ctx, feet, k, (c) => drawVeil(c, clock * 1000, (u.seraph!.told - 15) / 5, false));
    const mv = u.bossMove;
    if (!mv) continue;
    const t = mv.t + frac;
    const ms = t * TICK;
    if (mv.id === "judgement" && t > 3 && t < PILLAR_STRIKES) {
      const at = mv.marks![0].pos;
      inPixels(ctx, { x: at.x, y: at.y + FEET }, k, (c) => {
        // Down it comes, goes about, and thins to a thread; the last moment it swells.
        const down = clamp01((t - 4) / (BEAM_FALLS - 4));
        const thin = clamp01((t - BEAM_STOPS) / 6);
        const swells = clamp01((t - PILLAR_STRIKES + 5) / 5);
        const w = PILLAR_R * ratio * 0.66;
        if (down < 1) {
          c.fillStyle = css(GOLD[1]);
          c.fillRect(-2, -SKY, 4, Math.round(SKY * down));
          return;
        }
        shaft(c, w * (1 - 0.86 * thin + 0.5 * swells), -SKY, 1 + 1.8 * thin, ms);
        for (let i = 0; i < 18; i++) {
          const s = (ms / 1500 + hash(i * 3.3)) % 1;
          c.globalAlpha = Math.sin(s * Math.PI) * (1 - 0.6 * thin);
          c.fillStyle = css(GOLD[i % 3 ? 2 : 1]);
          c.fillRect(Math.round((hash(i * 7.1) - 0.5) * 1.7 * w * (1 - 0.8 * thin) + 3 * Math.sin(s * 8 + i)), Math.round(-150 * (1 - s) * (0.3 + hash(i))), i % 4 ? 1 : 2, 2);
        }
        c.globalAlpha = 1;
      });
      if (t < BEAM_STOPS)
        inPixels(ctx, { x: mv.from.x, y: mv.from.y + FEET }, k, (c) => {
          // The light of his staff goes up to it.
          const tip = heldUp(facing({ x: mv.aim.x - mv.from.x, y: mv.aim.y - mv.from.y }));
          c.fillStyle = css(GOLD[1]);
          for (let y = 0; y < SKY; y += 7) {
            const p = (y / 90 - ms / 260) % 1;
            c.globalAlpha = 0.75 * (1 - y / SKY) * (((p % 1) + 1) % 1);
            c.fillRect(tip.x, tip.y - 8 - y, 1, 5);
          }
          c.globalAlpha = 1;
        });
    }
    if (mv.id === "prayer" && t > PRAYER_KNEELS && t < PRAYER_HEARD)
      inPixels(ctx, feet, k, (c) => {
        const p = (t - PRAYER_KNEELS) / (PRAYER_HEARD - PRAYER_KNEELS);
        for (let i = 0; i < 26; i++) {
          if (hash(i * 9.1) > 0.25 + p) continue;
          const s = (ms / 1200 + hash(i * 3.3)) % 1;
          const a = hash(i * 5.7) * TAU;
          c.globalAlpha = Math.sin(s * Math.PI);
          c.fillStyle = css(GOLD[i % 3 ? 2 : 1]);
          c.fillRect(Math.round(Math.cos(a) * HALO_R * ratio * (1 - 0.5 * s)), Math.round(Math.sin(a) * HALO_R * ratio * MARK_DEPTH * (1 - 0.7 * s) - 66 * s), i % 4 ? 1 : 2, 2);
        }
        c.globalAlpha = 1;
      });
    if (mv.id === "prayer_breaks" && t > 7) inPixels(ctx, feet, k, (c) => dizzy(c, -98, ms, clamp01((REEL_TICKS - t) / 5)));
    if (mv.id !== "last_flight") continue;
    if (t > CRASHES + 7) inPixels(ctx, feet, k, (c) => dizzy(c, -92, ms, clamp01((FLIGHT_TICKS - 3 - t) / 6)));
    const i = Array.from({ length: LANE_COUNT }, (_, n) => n).find((n) => t >= flownAt(n) && t < flownAt(n) + LANE_FLOWN);
    if (i === undefined) continue;
    // Out of his staff on to the floor under it.
    const tip = heldDown(facing(flightLooks(mv)));
    const lift = Math.round(flightLift(u, mv, frac) * ratio);
    inPixels(ctx, feet, k, (c) => {
      const high = lift - tip.y;
      for (const [w0, w1, ink] of [[4, 17, 3], [3, 12, 2], [1, 6, 1], [0, 3, 0]] as const)
        for (let y = 0; y < high; y++) {
          const p = y / high;
          const w = w0 + (w1 - w0) * p + (look(noises(), y * 3 - Math.floor(ms / 25) * 9, ink * 29) - 0.5) * 7 * p;
          if (w < 0.5) continue;
          c.fillStyle = css(GOLD[ink]);
          c.fillRect(Math.round(tip.x - w), Math.round(tip.y - lift + y), Math.round(w * 2), 1);
        }
      disc(c, tip.x, 2, 24, 10, css(GOLD[2]));
      disc(c, tip.x, 2, 14, 6, css(GOLD[1]));
      for (let j = 0; j < 14; j++) {
        const s = (ms / 260 + hash(j * 3.1)) % 1;
        const a = hash(j * 7.7 + Math.floor(ms / 260 + hash(j * 3.1))) * TAU;
        c.fillStyle = css(GOLD[s < 0.5 ? 1 : 2]);
        c.fillRect(Math.round(tip.x + Math.cos(a) * 40 * s), Math.round(2 + Math.sin(a) * 18 * s - 60 * s * (1 - s)), 2, 2);
      }
    });
  }
  for (const a of after) {
    const s = clock - a.at;
    const ms = s * 1000;
    const seed = seedOf(a.uid) + Math.round(a.pos.x);
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      if (a.kind === "pillar") {
        const R = PILLAR_R * ratio;
        const wide = pillarWide(ratio);
        const flames = (front: boolean) => {
          for (let i = 0; i < 14; i++) {
            const an = (TAU * (i + 0.5 * hash(seed + i))) / 14;
            if (Math.sin(an) > 0 !== front) continue;
            const size = Math.min(ms / 45, (620 + 380 * hash(seed + i * 3) - ms) / 90, 2.4);
            if (size > 0) flame(c, Math.cos(an) * R * 0.86, Math.sin(an) * R * 0.8 * MARK_DEPTH, Math.min(2, Math.floor(size)), ms, seed + i);
          }
        };
        flames(false);
        if (ms < 480) drawPile(c, wide, ms < 50 ? 1 : ms < 290 ? 2 : ms < 390 ? 1 : 0, ms);
        flames(true);
        grit(c, ms, { at: 20, n: 22, colors: [GOLD[1], GOLD[2], STONES[0]], vx: 130, vy: 150, seed, spread: 18, lie: 200 });
        // Embers go up where it stood.
        for (let i = 0; i < 26; i++) {
          const p = (ms - 200 - 500 * hash(seed + i * 2)) / 900;
          if (p <= 0 || p >= 1) continue;
          c.globalAlpha = 1 - p;
          c.fillStyle = css(GOLD[i % 3 ? 2 : 1]);
          c.fillRect(Math.round((hash(seed + i * 5) - 0.5) * wide * 0.8 + 5 * Math.sin(p * 7 + i)), Math.round((hash(seed + i * 7) - 0.4) * 34 - 120 * p), i % 4 ? 1 : 2, 2);
        }
        c.globalAlpha = 1;
      }
      if (a.kind === "heard") {
        // The whole ring goes up into him.
        const q = s / 0.55;
        if (q < 1) {
          c.save();
          c.translate(0, -Math.round(96 * ease(q)));
          ring(c, HALO_R * ratio * (1 - 0.62 * ease(q)), GOLD[q < 0.5 ? 0 : 1], 0.05 + 0.5 * q, seed, 3);
          c.restore();
          shaft(c, 34 * (1 - q * 0.6), -SKY * (1 - q), 1.2 * (1 - q));
        }
        for (let i = 0; i < 12; i++) {
          const p = (ms - i * 38) / 620;
          if (p <= 0 || p >= 1) continue;
          const [x, y] = [Math.round((hash(seed + i * 3) - 0.5) * 78), Math.round(-14 - hash(seed + i) * 44 - 46 * p)];
          c.globalAlpha = 1 - p * p;
          c.fillStyle = css(GOLD[i % 2 ? 2 : 1]);
          c.fillRect(x - 3, y - 1, 7, 2);
          c.fillRect(x - 1, y - 4, 2, 9);
        }
        c.globalAlpha = 1;
      }
      if (a.kind === "shatter") {
        const R = HALO_R * ratio;
        for (let i = 0; i < 26; i++) {
          const an = (TAU * (i + hash(seed + i))) / 26;
          const speed = 60 + 70 * hash(seed + i * 3);
          const up = 70 + 90 * hash(seed + i * 5);
          const land = (2 * up) / 380;
          const q = Math.min(s, land);
          if (s - land > 0.35 * hash(seed + i * 9)) continue;
          const [x, y] = [Math.cos(an) * (R + speed * q), Math.sin(an) * (R + speed * q) * MARK_DEPTH - (up * q - 190 * q * q)];
          // Each is a bit of the ring, and tumbles.
          const lean = an + TAU / 4 + (s < land ? s * 9 * (i % 2 ? 1 : -1) : 0);
          for (let j = -4; j <= 4; j++) {
            c.fillStyle = css(GOLD[j < -1 ? 1 : i % 4 ? 2 : 0]);
            c.fillRect(Math.round(x + Math.cos(lean) * j), Math.round(y + Math.sin(lean) * j * 0.8), 2, 3);
          }
        }
        grit(c, ms, { at: 0, n: 26, colors: [GOLD[0], GOLD[1], GOLD[2]], vx: 190, vy: 120, seed, spread: 30, lie: 260 });
      }
      if (a.kind === "snap") {
        // It lets go of both ends and falls.
        const pts = threadOf(a.thread![0], a.thread![1], 0, seed % 7);
        pts.forEach(([x, y], i) => {
          if (hash(seed + i * 1.7) < s / 0.7) return;
          c.fillStyle = css(GOLD[s < 0.15 ? 0 : i % 3 ? 2 : 1]);
          c.fillRect(Math.round(x + 3 * Math.sin(s * 14 + i * 0.5)), Math.round(y + 150 * s * s * (0.6 + 0.8 * hash(seed + i))), 2, 2);
        });
      }
      if (a.kind === "beat") {
        dust(c, ms, { at: 0, n: 16, r: 74, color: STONES[0], seed, life: 620, up: 14 });
        feathers(c, ms, 14, 92, 74, seed);
      }
      if (a.kind === "crash") {
        dust(c, ms, { at: 0, n: 22, r: 92, color: STONES[0], seed, life: 760, up: 20 });
        dust(c, ms, { at: 60, n: 14, r: 58, color: lit(STONES[0], 0.8), seed: seed + 5, life: 820, up: 34 });
        grit(c, ms, { at: 0, n: 40, colors: [STONES[0], STONES[1], STONES[2], GOLD[2]], vx: 210, vy: 230, seed, spread: 30, lie: 900 });
        feathers(c, ms, 20, 120, 100, seed + 3);
        const n = 12;
        for (let i = 0; i < n; i++) {
          const an = (TAU * (i + 0.4 * hash(seed + i))) / n;
          const size = Math.min(ms / 60, (520 + 420 * hash(seed + i * 3) - ms) / 90, 2.2);
          if (size > 0) flame(c, Math.cos(an) * 52 * ratio, Math.sin(an) * 52 * ratio * MARK_DEPTH, Math.min(2, Math.floor(size)), ms, seed + i);
        }
      }
    });
  }
}
