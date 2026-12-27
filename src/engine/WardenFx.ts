// ============================================================================
// WardenFx — what the Eclipse Warden's big moves look like (kits/eclipseWarden does
// them, engine/BossFx shows them with everybody else's).
//
//   Three Arrows  light gathers on the arrow, three streaks go up, and three great
//                 arrows come down in the circles and stand there for a moment.
//   Eclipse       a small black sun over his hand; he cuts the floor in two with it, a
//                 gold half and a violet one. The one that is next fills up from the
//                 wall, and burns: gold fire that climbs, violet fire that sinks.
//   Two Wardens   a line of light down his middle, and the halves of him slide apart.
//                 When one has fallen his body goes over into the other, mote by mote,
//                 and gold and violet turn about that one from then on.
//
// All in whole sprite pixels. What does not move is painted once and kept.
// ============================================================================
import type { BossMove, Eclipse, FloorMark, Unit, Vec2 } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { canvas, clamp01, css, dust, ease, grit, hash, inPixels, picture, seedOf, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { look, noises, ofHex, point } from "@/engine/ForgeFx";
import {
  ARROW_EVERY, ARROW_LANDS, ARROWS_LEAVE, eclipseNow, HALF_BURNS, HALF_TICK, HALVES_PART, HALVES_STAND, LIGHT_ARRIVES, LIGHT_LEAVES, SKY_SPLITS,
} from "@/engine/kits/eclipseWardenBeats";
import { shakeRoom } from "@/engine/MotionFx";
import { disc } from "@/engine/pixels";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";

const FEET = 26;
const TICK = 50;
const MID = FIELD_WIDTH / 2;
/** Light and dark, from the heart of it outwards. */
const GOLD: Rgb[] = [[255, 255, 255], [255, 246, 208], [252, 211, 77], [201, 143, 36], [138, 90, 18]];
const DUSK: Rgb[] = [[255, 255, 255], [232, 200, 255], [191, 125, 255], [139, 63, 240], [90, 31, 156]];
type Side = "left" | "right";
const inkOf = (side: Side): Rgb[] => (side === "left" ? GOLD : DUSK);

// --- which picture of his ---------------------------------------------------------

const turn = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);
const LAST_LANDS = ARROW_LANDS + ARROW_EVERY * 2;

export function wardenClip({ id, t }: BossMove): [clip: string, frame: number] {
  if (id === "three_arrows") {
    if (t < ARROWS_LEAVE) return ["arrows", t < 4 ? 0 : turn(t, 3, 1, 2)];
    if (t < LAST_LANDS) return ["arrows", t < ARROWS_LEAVE + 3 ? 3 : 4];
    return ["arrows", t < LAST_LANDS + 4 ? 5 : 6];
  }
  if (id === "eclipse") {
    if (t < SKY_SPLITS) return ["sky", t < 5 ? 0 : turn(t, 3, 1, 2)];
    return ["sky", t < SKY_SPLITS + 3 ? 3 : t < SKY_SPLITS + 7 ? 4 : 5];
  }
  if (id === "two_wardens") return ["part", t < 6 ? 0 : t < HALVES_STAND ? turn(t, 3, 1, 2) : t < HALVES_STAND + 5 ? 3 : 4];
  return ["drink", t < LIGHT_LEAVES ? 0 : t < LIGHT_ARRIVES ? turn(t, 3, 1, 2) : t < LIGHT_ARRIVES + 8 ? 3 : 4];
}

/** While they slide apart each is only half there, up to the line between them and a
 *  little farther every moment: how far past his own middle he goes (world px). */
export function halfShown(u: Unit, frac: number): { side: -1 | 1; past: number } | null {
  const mv = u.bossMove;
  const half = u.warden?.half;
  if (mv?.id !== "two_wardens" || !half || half === "both" || mv.t >= HALVES_STAND) return null;
  const p = clamp01((mv.t + frac - HALVES_PART) / (HALVES_STAND - HALVES_PART));
  return { side: half === "light" ? -1 : 1, past: 70 * p * p };
}

/** How much is left to see of one whose light has gone over into the other. */
const leaving = new Map<string, number>();
export const bodyLeft = (u: Unit): number => leaving.get(u.uid) ?? 1;

// --- marks and small things ------------------------------------------------------------

const ARROW_CELL = 96;
const SKY = 560;
const LEAN = 0.19;
function arrowAt(c: Ctx, f: number, x: number, y: number, alpha = 1): void {
  const img = picture("eclipse_warden_arrow");
  if (!img) return;
  c.globalAlpha = alpha;
  c.drawImage(img, f * ARROW_CELL, 0, ARROW_CELL, ARROW_CELL, Math.round(x) - ARROW_CELL / 2, Math.round(y) - ARROW_CELL + 8, ARROW_CELL, ARROW_CELL);
  c.globalAlpha = 1;
}

/** In the circle: four points of light that close in on the middle. */
export function drawArrowMark(c: Ctx, m: FloorMark, frac: number, ratio: number): void {
  const p = clamp01((m.t + frac) / m.at);
  const R = m.r * ratio;
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * TAU + p * 1.2;
    for (let j = 0; j < 9; j++) {
      const d = R * (0.92 - 0.7 * p) - j * 1.6;
      if (d < 2) break;
      c.fillStyle = css(GOLD[j < 3 ? 1 : 2]);
      const wide = j < 5 ? 2 : 1;
      c.fillRect(Math.round(Math.cos(a) * d), Math.round(Math.sin(a) * d * MARK_DEPTH), wide, wide);
    }
  }
  disc(c, 0, 0, 3 + 2 * p, 2 + 2 * p, css(GOLD[1]));
}

/** A ring on the floor in broken pixels: `gone` 0..1 of it is missing. */
export function ring(c: Ctx, r: number, ink: Rgb, gone: number, seed: number, thick = 1): void {
  const n = Math.max(12, Math.round(r * 5));
  c.fillStyle = css(ink);
  for (let i = 0; i < n; i++) {
    if (hash(seed + i * 1.7) < gone) continue;
    const a = (i / n) * TAU;
    c.fillRect(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * MARK_DEPTH), thick, thick);
  }
}

/** Where the arrow's head is when he draws at the sky, by the way he faces (sprite px
 *  from his feet). Turned out of the model, and set by eye on the still from the front. */
function tipOf(dir: number): Vec2 {
  const [s, q] = [Math.sin((dir * Math.PI) / 4), Math.cos((dir * Math.PI) / 4)];
  return { x: Math.round(90.6 * (0.18 * q + 0.12 * s)), y: Math.round(-14 - 90.6 * ((0.18 * s - 0.12 * q) * 0.5 + 1.23)) };
}
/** …and his right hand when he holds it up. */
function handOf(dir: number): Vec2 {
  const [s, q] = [Math.sin((dir * Math.PI) / 4), Math.cos((dir * Math.PI) / 4)];
  return { x: Math.round(-90.6 * 0.27 * q), y: Math.round(-14 + 90.6 * 0.27 * s * 0.5 - 90.6 * 1.16) };
}

/** Light runs together from all round. */
function gather(c: Ctx, at: Vec2, ms: number, all: number, inks: readonly Rgb[][], n: number, wide: number): void {
  for (let i = 0; i < n; i++) {
    const s = (ms / 420 + hash(i * 3.3)) % 1;
    if (ms / all < hash(i * 9.1) * 0.5) continue;
    const a = hash(i * 5.7) * TAU + s * 1.4;
    const d = wide * (1 - ease(s));
    c.fillStyle = css(inks[i % inks.length][s > 0.6 ? 1 : 2]);
    const big = s > 0.7 ? 1 : 2;
    c.fillRect(at.x + Math.round(Math.cos(a) * d), at.y + Math.round(Math.sin(a) * d * 0.8), big, big);
  }
}

/** The black sun over his hand. */
function drawSun(c: Ctx, at: Vec2, r: number, ms: number): void {
  if (r < 1) return;
  for (let i = 0; i < 22; i++) {
    const a = (i / 22) * TAU + ms / 900;
    const long = r + 2 + 3.5 * (0.5 + 0.5 * Math.sin(ms / 90 + i * 2.4));
    const inks = Math.cos(a) < 0 ? GOLD : DUSK;
    for (let d = r; d < long; d++) {
      c.fillStyle = css(inks[d < r + 2 ? 1 : 2]);
      c.fillRect(at.x + Math.round(Math.cos(a) * d), at.y + Math.round(Math.sin(a) * d), 1, 1);
    }
  }
  disc(c, at.x, at.y, r + 1, r + 1, css(GOLD[1]));
  disc(c, at.x, at.y, r, r, "#07040f");
}

// --- the floor in two halves --------------------------------------------------------------

interface Room {
  x0: number;
  y0: number;
  x1: number;
}
/** One half, sprite px: its size, and where its corner is from the head of the line between them. */
interface Half {
  side: Side;
  w: number;
  h: number;
  x: number;
}
const halfOf = (side: Side, ratio: number, room: Room): Half => {
  const w = Math.round((side === "left" ? MID - room.x0 : room.x1 - MID) * ratio);
  return { side, w, h: Math.round((FIELD_HEIGHT + 66 - room.y0) * ratio), x: side === "left" ? -w : 0 };
};

/** A picture made point by point, in one go (a stroke for each would take a phone a third of a second). */
export function byPoint(w: number, h: number, paint: (all: Uint32Array) => void): { cv: HTMLCanvasElement; c: Ctx } {
  const made = canvas(w, h);
  const px = made.c.createImageData(w, h);
  paint(new Uint32Array(px.data.buffer));
  made.c.putImageData(px, 0, 0);
  return made;
}

const floors = new Map<string, HTMLCanvasElement>();
/** What lies over the stones as long as it lasts: slanting light, or night with stars. */
function floorOf({ side, w, h }: Half): HTMLCanvasElement {
  const key = `${side}${w}x${h}`;
  let cv = floors.get(key);
  if (cv) return cv;
  const n = noises();
  const gold = side === "left";
  const [plain, soft, bright] = gold ? [point(255, 186, 54, 0.17), point(255, 204, 96, 0.25), point(255, 214, 122, 0.32)] : [point(38, 10, 92, 0.42), point(54, 19, 118, 0.51), point(66, 28, 137, 0.54)];
  const made = byPoint(w, h, (all) => {
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        let ink = plain;
        if (gold) {
          // Bars of light, as through a high window.
          const at = (x + y * 0.55) % 74;
          if (at < 22 && look(n, x, y >> 1) > 0.36) ink = at < 5 || at > 17 ? soft : bright;
        } else {
          const v = look(n, x >> 1, y >> 1);
          if (v > 0.58) ink = v > 0.76 ? bright : soft;
        }
        all[y * w + x] = ink;
      }
  });
  cv = made.cv;
  if (!gold) {
    const { c } = made;
    for (let i = 0; i < (w * h) / 1500; i++) {
      const [x, y] = [Math.floor(hash(i * 3.7) * w), Math.floor(hash(i * 8.3) * h)];
      c.fillStyle = css(DUSK[i % 3 ? 2 : 1]);
      c.fillRect(x, y, 1, 1);
      if (i % 7) continue;
      c.fillRect(x - 1, y, 3, 1);
      c.fillRect(x, y - 1, 1, 3);
    }
  }
  if (floors.size > 5) floors.delete(floors.keys().next().value!);
  floors.set(key, cv);
  return cv;
}

/** The one that is next: it fills from the wall, and small arrows run ahead to the line. */
function drawLit(c: Ctx, f: Half, p: number, ms: number): void {
  const inks = inkOf(f.side);
  const way = f.side === "left" ? 1 : -1;
  const wide = Math.round(f.w * p);
  const from = f.side === "left" ? f.x : f.w - wide;
  c.globalAlpha = 0.22 + 0.06 * Math.sin(ms / 130);
  c.fillStyle = css(inks[f.side === "left" ? 2 : 3]);
  c.fillRect(from, 0, wide, f.h);
  c.globalAlpha = 0.8;
  const edge = f.x + (f.side === "left" ? wide : f.w - wide);
  c.fillStyle = css(inks[1]);
  for (let y = 0; y < f.h; y += 3) c.fillRect(edge + Math.round(1.5 * Math.sin(y / 9 + ms / 90)), y, 2, 3);
  // Which way to go.
  const step = 46;
  for (let y = 20; y < f.h; y += 62)
    for (let i = 0; i * step < f.w + step; i++) {
      const at = (i * step + ms * 0.055 + (y % 124 ? 23 : 0)) % (f.w + step);
      const x = f.side === "left" ? f.x + at : f.w - at;
      if (x < f.x + 8 || x > f.x + f.w - 8) continue;
      c.globalAlpha = 0.75 * clamp01(at / 30);
      for (let j = -4; j <= 4; j++) {
        c.fillStyle = "rgba(20,8,20,0.7)";
        c.fillRect(Math.round(x - way * Math.abs(j)) - 1, y + j + 1, 4, 1);
        c.fillStyle = css(inks[1]);
        c.fillRect(Math.round(x - way * Math.abs(j)), y + j, 2, 1);
      }
    }
  c.globalAlpha = 1;
  // The same red edge as every mark.
  c.fillStyle = "rgba(28,8,8,0.75)";
  c.fillRect(f.x, 0, f.w, 3);
  c.fillRect(f.side === "left" ? -4 : 1, 0, 3, f.h);
  c.fillStyle = "#e4502e";
  c.fillRect(f.x, 0, f.w, 2);
  c.fillRect(f.side === "left" ? -3 : 1, 0, 2, f.h);
}

// One flame, at three heights, in eight pictures that go round.
export const FLAME = { w: 34, h: 50, pics: 8, kinds: 4 };
const flames = new Map<Side, HTMLCanvasElement>();
export function flameOf(side: Side): HTMLCanvasElement {
  let cv = flames.get(side);
  if (cv) return cv;
  const { w, h, pics, kinds } = FLAME;
  const n = noises();
  const inks = (side === "left" ? ["#9a5a10", "#e09a20", "#fcd34d", "#fff0a8", "#ffffff"] : ["#3f1580", "#7c33e0", "#bf7dff", "#2a0d5c", "#0d0520"]).map(ofHex);
  cv = byPoint(w * pics, h * 3 * kinds, (all) => {
    for (let kind = 0; kind < kinds; kind++)
      for (let size = 0; size < 3; size++)
        for (let p = 0; p < pics; p++)
          for (let y = 0; y < h; y++)
            for (let x = 0; x < w; x++) {
              // How far up it, how far out of its middle; the noise comes round after eight.
              const up = (h - 1 - y) / (h * [0.36, 0.66, 1][size] * (kind % 2 ? 1 : 0.86));
              if (up > 1) continue;
              const sway = (3 + size) * up * Math.sin(up * 4.4 - (p / pics) * TAU + kind * 2);
              const wide = (w / 2) * [0.45, 0.72, 0.92][size] * Math.pow(1 - up, 0.8) * Math.min(1, 0.5 + up * 3.4);
              const out = Math.abs(x - w / 2 + 0.5 - sway) / Math.max(1, wide);
              const heat = 1.12 - out + (look(n, x * 2 + kind * 37, y * 2 + p * 16) - 0.5) * 1.15 - up * 0.3;
              if (heat < 0.24) continue;
              all[((kind * 3 + size) * h + y) * w * pics + p * w + x] = inks[heat < 0.42 ? 0 : heat < 0.7 ? 1 : heat < 1.02 ? 2 : heat < 1.3 ? 3 : 4];
            }
  }).cv;
  flames.set(side, cv);
  return cv;
}

const clampIn = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
/** The half on fire, for as long as it hurts: flames all over it, from the wall to the
 *  line and not across it. It flares up each time it does. */
function drawBurning(c: Ctx, f: Half, t: number): void {
  const { w, h, pics, kinds } = FLAME;
  const inks = inkOf(f.side);
  const over = clamp01((HALF_BURNS - t) / 6);
  const beat = Math.max(0, 1 - (t % HALF_TICK) / 5);
  c.globalAlpha = clamp01(t / 3) * over * (0.26 + 0.14 * beat);
  c.fillStyle = css(inks[f.side === "left" ? 2 : 3]);
  c.fillRect(f.x, 0, f.w, f.h);
  c.globalAlpha = 1;
  const cv = flameOf(f.side);
  const [dx, dy] = [34, 21];
  const n = noises();
  const cols = Math.floor((f.w - 6) / dx);
  const gap = (f.w - 6) / cols;
  for (let j = 0, y = 18; y < f.h; j++, y += dy)
    for (let i = 0; i < cols; i++) {
      const seed = j * 31 + i * 7.3 + (f.side === "left" ? 0 : 400);
      const x = f.x + 5 + (i + 0.5 + (j % 2 ? 0.25 : -0.25)) * gap + (hash(seed + 9) - 0.5) * 16;
      // Not all at the same moment, and higher in some places than in others.
      const high = look(n, Math.round(x / 3 + j * 1.3), Math.round(y / 2.4)) + 0.3 * hash(seed + 5);
      const s = Math.min((t - 5 * hash(seed)) / 2, (HALF_BURNS - 6 * hash(seed + 3) - t) / 2, 2 + beat);
      if (s <= 0) continue;
      const size = Math.min(Math.floor(s), high > 0.74 ? 2 : high > 0.5 ? 1 : 0);
      const p = Math.floor((t * TICK) / 75 + hash(seed + 1) * pics) % pics;
      const kind = Math.floor(hash(seed + 2) * kinds);
      c.drawImage(cv, p * w, (kind * 3 + size) * h, w, h, Math.round(clampIn(x, f.x + 9, f.x + f.w - 9) - w / 2), Math.round(y + (hash(seed + 11) - 0.5) * 12) - h + 4, w, h);
    }
}

/** Bits of it in the air. */
function drawMotes(c: Ctx, f: Half, t: number): void {
  const ms = t * TICK;
  const inks = inkOf(f.side);
  const n = Math.round(f.w / 6);
  for (let i = 0; i < n; i++) {
    const s = (ms / 900 + hash(i * 2.9)) % 1;
    const x = f.x + hash(i * 6.1 + Math.floor(ms / 900 + hash(i * 2.9))) * f.w;
    const y = hash(i * 4.3) * f.h - s * 46;
    c.globalAlpha = Math.sin(s * Math.PI) * clamp01(t / 3) * clamp01((HALF_BURNS + 6 - t) / 6);
    c.fillStyle = css(inks[i % 3 ? 2 : 1]);
    c.fillRect(Math.round(x + 3 * Math.sin(s * 7 + i)), Math.round(y), 1, i % 2 ? 3 : 2);
  }
  c.globalAlpha = 1;
}

/** The line between them, drawn from the far wall to the near one. */
function drawLine(c: Ctx, h: number, grown: number, ms: number): void {
  const to = Math.round(h * grown);
  for (let y = 0; y < to; y += 2) {
    const w = Math.round(0.8 * Math.sin(y / 7 + ms / 120));
    c.fillStyle = css(GOLD[2]);
    c.fillRect(w - 2, y, 1, 2);
    c.fillStyle = "#ffffff";
    c.fillRect(w - 1, y, 2, 2);
    c.fillStyle = css(DUSK[2]);
    c.fillRect(w + 1, y, 1, 2);
  }
  if (grown < 1) disc(c, 0, to, 6, 4, "#ffffff");
}

// --- once they have happened --------------------------------------------------------------------

interface After {
  kind: "loose" | "strike" | "split" | "seam" | "join" | "dims";
  uid: string;
  pos: Vec2;
  at: number;
  /** Which way he faced; or how the floor was. */
  dir?: number;
  sky?: Eclipse;
}
const LASTS = { loose: 0.5, strike: 2, split: 0.8, seam: 1, join: 1.1, dims: 0.45 };
const STANDS = 1.15;
const after: After[] = [];
const did = new Set<string>();
const skies = new Map<string, Eclipse>();
/** The fight's own time (see ForgeFx). */
let clock = 0;
let lastSim = 0;
let lastWall = 0;

/** `sim`: seconds of the fight so far. */
export function observeWarden(units: readonly Unit[], now: number, fresh: boolean, sim: number): void {
  clock += sim > lastSim ? sim - lastSim : Math.max(0, now - lastWall);
  [lastSim, lastWall] = [sim, now];
  if (fresh) {
    leaving.clear();
    after.length = 0;
    did.clear();
    skies.clear();
  }
  for (const u of units) {
    // (Gone is gone, also when the other one falls after him.)
    if (u.warden?.half === "both" && u.warden.other) leaving.set(u.warden.other, 0);
    if (!u.warden || u.state === "dead") {
      const was = skies.get(u.uid);
      if (was) after.push({ kind: "dims", uid: u.uid, pos: { ...u.pos }, at: clock, sky: was });
      skies.delete(u.uid);
      continue;
    }
    const { sky, half, other } = u.warden;
    if (sky) skies.set(u.uid, { ...sky });
    else {
      const was = skies.get(u.uid);
      if (was) after.push({ kind: "dims", uid: u.uid, pos: { ...u.pos }, at: clock, sky: was });
      skies.delete(u.uid);
    }
    const mv = u.bossMove;
    const once = (key: string, on: boolean, then: () => void) => {
      if (!on) did.delete(u.uid + key);
      else if (!did.has(u.uid + key)) {
        did.add(u.uid + key);
        if (!fresh) then();
      }
    };
    const back = (t: number) => clock - (mv!.t - t) * (TICK / 1000);
    once("loose", mv?.id === "three_arrows" && mv.t >= ARROWS_LEAVE, () => after.push({ kind: "loose", uid: u.uid, pos: { ...mv!.from }, at: back(ARROWS_LEAVE), dir: facing(mv!) }));
    for (let i = 0; i < 3; i++) {
      const m = mv?.id === "three_arrows" ? mv.marks?.[i] : undefined;
      once(`strike${i}`, !!m && mv!.t >= m.at, () => {
        after.push({ kind: "strike", uid: u.uid, pos: { ...m!.pos }, at: back(m!.at) });
        shakeRoom(now, 5);
      });
    }
    once("split", !!sky, () => {
      after.push({ kind: "split", uid: u.uid, pos: { ...u.pos }, at: clock });
      shakeRoom(now, 6);
    });
    once("seam", mv?.id === "two_wardens" && mv.t >= HALVES_PART, () => {
      if (half === "dark") return; // (one of them is enough)
      after.push({ kind: "seam", uid: u.uid, pos: { ...mv!.from }, at: back(HALVES_PART) });
      shakeRoom(now, 7);
    });
    once("join", mv?.id === "last_light" && mv.t >= LIGHT_ARRIVES, () => {
      after.push({ kind: "join", uid: u.uid, pos: { ...u.pos }, at: back(LIGHT_ARRIVES) });
      shakeRoom(now, 7);
    });
    if (other && half !== "both" && mv?.id === "last_light") leaving.set(other, 1 - ease(clamp01((mv.t - LIGHT_LEAVES) / (LIGHT_ARRIVES - LIGHT_LEAVES))));
  }
  for (let i = after.length - 1; i >= 0; i--) if (clock - after[i].at > LASTS[after[i].kind]) after.splice(i, 1);
}
const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);

function drawStrikeGround(c: Ctx, s: number, seed: number): void {
  const q = s / 0.55;
  if (q < 1) for (const k of [0, 0.18]) if (q > k) ring(c, 5 + 62 * ease(q - k), GOLD[q < 0.35 ? 0 : q < 0.65 ? 1 : 2], 0.15 + 0.7 * q, seed + k * 50, q < 0.5 ? 2 : 1);
  // Cracks with light in them, that go out slowly.
  const left = 1 - clamp01((s - 0.7) / 1.2);
  for (let j = 0; j < 8 && left > 0; j++) {
    const a = (TAU * (j + 0.6 * hash(seed + j))) / 8;
    const long = 26 * (0.6 + 0.4 * hash(seed + j * 3)) * Math.min(1, s * 9);
    for (let r = 3; r < long; r++) {
      if (r / long > left * 1.2) break;
      const bend = 3 * Math.sin(r * 0.4 + j * 2);
      c.fillStyle = css(GOLD[r / long < 0.4 * left ? 0 : r / long < 0.75 * left ? 2 : 3]);
      c.fillRect(Math.round(Math.cos(a) * r - Math.sin(a) * bend * 0.5), Math.round((Math.sin(a) * r + Math.cos(a) * bend * 0.5) * 0.5), 1, 1);
    }
  }
  if (s < STANDS + 0.35) {
    disc(c, 6, 0, 9, 3, "rgba(8,5,12,0.35)");
    // It quivers, stands, and comes apart into light.
    const going = clamp01((s - STANDS) / 0.35);
    arrowAt(c, s < 0.42 ? turn(Math.floor(s / 0.06), 1, 1, 2) : 3, 0, 0, 1 - going);
  }
}

/** On the floor, under everybody. */
export function drawWardenGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number, room: Room): void {
  const line = { x: MID, y: room.y0 };
  const halves = (["left", "right"] as const).map((side) => halfOf(side, ratio, room));
  const lay = (c: Ctx, alpha: number) => {
    c.globalAlpha = alpha;
    for (const f of halves) c.drawImage(floorOf(f), f.x, 0);
    c.globalAlpha = 1;
  };
  // (Painted while he comes in, not in the middle of his fire.)
  if (units.some((u) => u.warden && u.bossTier)) for (const f of halves) floorOf(f), flameOf(f.side);
  for (const a of after) if (a.kind === "dims") inPixels(ctx, line, k, (c) => lay(c, 1 - (clock - a.at) / LASTS.dims));
  for (const u of units) {
    const sky = u.state !== "dead" && u.warden?.sky;
    if (!sky) continue;
    const t = sky.t + frac;
    const now = eclipseNow(sky);
    inPixels(ctx, line, k, (c) => {
      lay(c, clamp01((t - 2) / 6));
      if (now) {
        const f = halves.find((h) => h.side === now.side)!;
        const s = now.since + frac;
        if (now.burning) drawBurning(c, f, s);
        else drawLit(c, f, clamp01(s / now.of), t * TICK);
      }
      drawLine(c, halves[0].h, clamp01(t / 6), t * TICK);
    });
  }
  for (const u of units) {
    // Both lights in him: two bows of a ring that go round his feet.
    if (u.state === "dead" || u.warden?.half !== "both") continue;
    inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
      for (let i = 0; i < 88; i++) {
        const a = (i / 88) * TAU + clock * 1.3;
        const q = (i % 44) / 44;
        if (q > 0.8) continue;
        c.fillStyle = css((i < 44 ? GOLD : DUSK)[q > 0.55 ? 1 : q > 0.25 ? 2 : 3]);
        const wide = q > 0.4 ? 2 : 1;
        c.fillRect(Math.round(Math.cos(a) * 40), Math.round(Math.sin(a) * 40 * 0.42), wide, wide);
      }
    });
  }
  for (const a of after) {
    const s = clock - a.at;
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      const seed = seedOf(a.uid) + a.pos.x;
      if (a.kind === "strike") drawStrikeGround(c, s, seed);
      if (a.kind === "seam" || a.kind === "join") {
        const q = s / 0.7;
        if (q >= 1) return;
        ring(c, 8 + 104 * ease(q), GOLD[q < 0.4 ? 1 : 2], 0.2 + 0.7 * q, seed, 2);
        if (q > 0.12) ring(c, 8 + 104 * ease(q - 0.12), DUSK[q < 0.5 ? 1 : 2], 0.2 + 0.7 * q, seed + 9, 2);
      }
    });
  }
}

/** The light of the one who fell, on its way over. */
function drawStream(c: Ctx, by: Vec2, ms: number, inks: Rgb[]): void {
  const from = LIGHT_LEAVES * TICK;
  const all = LIGHT_ARRIVES * TICK - from;
  for (let i = 0; i < 150; i++) {
    const start = from + (i / 150) * all * 0.55;
    const p = (ms - start) / (all * 0.45);
    if (p <= 0 || p >= 1) continue;
    const e = ease(p);
    const side = hash(i * 7.3) - 0.5;
    const [x0, y0] = [by.x + (hash(i * 3.1) - 0.5) * 88, by.y - hash(i * 5.9) * 30];
    const [x1, y1] = [(hash(i * 2.3) - 0.5) * 14, -58 - hash(i * 4.7) * 22];
    const over = Math.sin(Math.PI * e);
    for (let j = 0; j < 4; j++) {
      const q = Math.max(0, e - j * 0.022);
      c.globalAlpha = 1 - j * 0.24;
      c.fillStyle = css(inks[j ? 2 : 1]);
      const big = j < 1 && i % 3 === 0 ? 3 : j < 2 ? 2 : 1;
      c.fillRect(Math.round(x0 + (x1 - x0) * q + side * 46 * over), Math.round(y0 + (y1 - y0) * q - (30 + side * 40) * over), big, big);
    }
  }
  c.globalAlpha = 1;
}

/** Over everybody. */
export function drawWardenOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number, room: Room): void {
  for (const u of units) {
    if (!u.warden || u.state === "dead") continue;
    const { sky, half } = u.warden;
    const now = sky ? eclipseNow(sky) : null;
    if (now?.burning) inPixels(ctx, { x: MID, y: room.y0 }, k, (c) => drawMotes(c, halfOf(now.side, ratio, room), now.since + frac));
    const feet = { x: u.pos.x, y: u.pos.y + FEET };
    if (half === "both")
      inPixels(ctx, feet, k, (c) => {
        // Gold and violet, going up about him.
        for (let i = 0; i < 18; i++) {
          const s = (clock * 0.55 + hash(i * 3.7)) % 1;
          const a = clock * 1.9 + i * 2.4;
          c.globalAlpha = Math.sin(s * Math.PI) * (Math.sin(a) > 0 ? 1 : 0.45);
          c.fillStyle = css((i % 2 ? GOLD : DUSK)[i % 3 ? 2 : 1]);
          c.fillRect(Math.round(Math.cos(a) * (36 - 10 * s)), Math.round(-6 - s * 104 + Math.sin(a) * 8), i % 3 ? 1 : 2, 2);
        }
        c.globalAlpha = 1;
      });
    const mv = u.bossMove;
    if (!mv) continue;
    const t = mv.t + frac;
    const ms = t * TICK;
    if (mv.id === "three_arrows") {
      if (t > 3 && t < ARROWS_LEAVE) inPixels(ctx, { x: mv.from.x, y: mv.from.y + FEET }, k, (c) => gather(c, tipOf(facing(mv)), ms, ARROWS_LEAVE * TICK, [GOLD, GOLD, DUSK], 16, 30));
      for (const m of mv.marks!) {
        const s = (m.at - t) / 3.4;
        if (s <= 0 || s > 1) continue;
        inPixels(ctx, { x: m.pos.x, y: m.pos.y + FEET }, k, (c) => {
          const high = SKY * s;
          for (const [w, i] of [[5, 2], [3, 1], [1, 0]] as const) {
            c.fillStyle = css(GOLD[i]);
            for (let y = -high - 60; y > -high - SKY; y -= 5) c.fillRect(Math.round(LEAN * -y) - (w >> 1), Math.round(y), w, 5);
          }
          arrowAt(c, 0, LEAN * high, -high);
        });
      }
    }
    if (mv.id === "eclipse" && t < SKY_SPLITS + 1)
      inPixels(ctx, feet, k, (c) => {
        const hand = handOf(facing(mv));
        const p = clamp01((t - 4) / (SKY_SPLITS - 6));
        gather(c, { x: hand.x, y: hand.y - 14 }, ms, SKY_SPLITS * TICK, [GOLD, DUSK], 20, 34);
        drawSun(c, { x: hand.x, y: hand.y - 14 }, Math.round(11 * ease(p)), ms);
      });
    if (mv.id === "two_wardens" && !half) {
      // It opens from the crown down.
      const p = clamp01((t - 5) / (HALVES_PART - 6));
      inPixels(ctx, feet, k, (c) => {
        const to = -128 + 126 * ease(p);
        for (let y = -128; y < to; y++) {
          const w = 1 + Math.round(1.3 * p + 0.9 * Math.sin(y / 5 + ms / 60) * p);
          c.fillStyle = css(GOLD[2]);
          c.fillRect(-w - 1, y, 1, 1);
          c.fillStyle = "#ffffff";
          c.fillRect(-w, y, w * 2, 1);
          c.fillStyle = css(DUSK[2]);
          c.fillRect(w, y, 1, 1);
        }
        gather(c, { x: 0, y: -70 }, ms, HALVES_PART * TICK, [GOLD, DUSK], 26, 60);
      });
    }
    const cut = halfShown(u, frac);
    if (cut)
      inPixels(ctx, feet, k, (c) => {
        // The torn edge of him, in light that closes up.
        const inks = half === "light" ? GOLD : DUSK;
        const edge = -cut.side * cut.past * ratio;
        const thin = 1 - cut.past / 70;
        for (let y = -118; y < -4; y += 2) {
          const x = Math.round(edge + 2 * Math.sin(y / 6 + ms / 70));
          if (hash(y * 1.3 + Math.floor(ms / 60)) > 0.35 + thin) continue;
          c.fillStyle = css(inks[Math.abs(y) % 3 ? 1 : 0]);
          c.fillRect(x - 1, y, 1 + Math.round(2 * thin), 2);
        }
      });
    if (mv.id === "last_light" && t > LIGHT_LEAVES && t < LIGHT_ARRIVES + 1) {
      const by = { x: (mv.aim.x - u.pos.x) * ratio, y: (mv.aim.y - u.pos.y) * ratio };
      // (His own colour till it is all in: the other's is what comes.)
      inPixels(ctx, feet, k, (c) => drawStream(c, by, ms, half === "light" || (half === "both" && u.defId === "eclipse_warden") ? DUSK : GOLD));
    }
  }
  for (const a of after) {
    const s = clock - a.at;
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      const ms = s * 1000;
      const seed = seedOf(a.uid) + a.pos.x;
      if (a.kind === "loose") {
        // Three streaks, straight up and a little apart.
        const tip = tipOf(a.dir ?? 0);
        for (let i = 0; i < 3; i++) {
          const p = (ms - i * 45) / 260;
          if (p <= 0 || p >= 1) continue;
          const y = tip.y - 620 * p;
          c.fillStyle = css(GOLD[1]);
          for (let j = 0; j < 70; j += 4) {
            c.globalAlpha = 1 - j / 74;
            const x = tip.x + (i - 1) * (6 + 60 * p) + (i - 1) * -j * 0.08;
            c.fillStyle = css(GOLD[j < 12 ? 0 : j < 32 ? 1 : 2]);
            c.fillRect(Math.round(x), Math.round(y + j), j < 24 ? 2 : 1, 4);
          }
        }
        c.globalAlpha = 1;
      }
      if (a.kind === "strike") {
        grit(c, ms, { at: 0, n: 16, colors: [GOLD[0], GOLD[2], [96, 80, 120]], vx: 110, vy: 120, seed, spread: 6 });
        dust(c, ms, { at: 20, n: 9, r: 34, color: [116, 96, 146], seed, life: 560 });
        // The line it drew in the air thins out.
        const q = ms / 240;
        if (q < 1)
          for (const [w, i] of [[5, 2], [3, 1], [1, 0]] as const) {
            const wide = Math.round(w * (1 - q));
            if (wide < 1) continue;
            c.fillStyle = css(GOLD[i]);
            for (let y = -70; y > -SKY; y -= 5) c.fillRect(Math.round(LEAN * -y) - (wide >> 1), y, wide, 5);
          }
        const going = s - STANDS;
        if (going > 0)
          for (let i = 0; i < 20; i++) {
            const p = clamp01(going / (0.35 + 0.35 * hash(seed + i)));
            if (p >= 1) continue;
            const y = -hash(seed + i * 3) * 74;
            c.fillStyle = css(GOLD[i % 3 ? 2 : 1]);
            c.fillRect(Math.round(LEAN * -y + (hash(seed + i * 5) - 0.5) * (6 + 16 * p)), Math.round(y - 20 * p), 1, p < 0.5 ? 2 : 1);
          }
      }
      if (a.kind === "seam" || a.kind === "join") {
        for (const [inks, i] of [[GOLD, 0], [DUSK, 1]] as const) grit(c, ms, { at: 0, y: -40, n: 18, colors: [inks[0], inks[1], inks[2]], vx: 150, vy: 130, seed: seed + i * 31, spread: 14 });
      }
    });
  }
}
