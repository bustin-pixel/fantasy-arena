// ============================================================================
// DireAlphaFx — what the Dire Alpha's big moves look like (kits/direAlpha does
// them, engine/BossFx shows them with everybody else's).
//
//   In His Jaws      the claw sign over the one he is after, and that one across
//                    his jaws while he shakes it.
//   Into the Dark    the dark that creeps in from the side walls, his eyes in it,
//                    the lanes he comes down.
//   Too Fast to See  the smear he is, the lines that light up before him, and the
//                    furrows his claws leave.
//
// The run itself is drawn like his way into the room (engine/EntranceStreak).
// Everything in whole sprite pixels; times in ms since the move began.
// ============================================================================
import type { BossMove, FloorMark, MarkShape, Unit, Vec2 } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { MIDDLE } from "@/assets/sprites";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { drawRip, drawStreak, ripArt, type Dash, type Rip, type Side } from "@/engine/EntranceStreak";
import { cry, eyes } from "@/engine/EntranceWilds";
import { canvas, clamp01, css, dust, grit, hash, inPixels, seedOf, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { DARK_BACK, DARK_GOES, DARK_GONE, FAST_GOES, FAST_HALTS, FAST_PASSES, FAST_RUN, FAST_SKIDS, JAWS_SPRINGS, LANE_RUN, LANES, passAt, SHAKE_EVERY } from "@/engine/kits/direAlphaBeats";
import { shakeRoom } from "@/engine/MotionFx";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";

const FEET = 26;
const TICK = 50;
const RED: Rgb = [255, 62, 48];
const GLOW: readonly Rgb[] = [[84, 10, 14], [176, 26, 22], [246, 78, 44]];
const CUT: readonly Rgb[] = [[122, 110, 98], [34, 27, 27], [14, 10, 13]];
/** He runs straight here: so do the marks. */
const BOW = 0.012;
const DUST: Rgb = [139, 124, 104];
const EARTH: Rgb = [96, 78, 62];
const BLOOD: readonly Rgb[] = [[150, 22, 24], [104, 14, 20]];

type Edges = (side: -1 | 1, y: number) => Vec2;
const HIS = new Set<BossMove["id"]>(["in_his_jaws", "into_the_dark", "too_fast"]);
export const isHis = (mv: BossMove | undefined): mv is BossMove => !!mv && HIS.has(mv.id);
const ms = (mv: BossMove, frac: number): number => (mv.t + frac) * TICK;

// --- which picture of his ---------------------------------------------------------

/** Out of sight, or too fast for a body: what there is of him is drawn here. */
export const outOfSight = (u: Unit): boolean => u.state !== "dead" && isHis(u.bossMove) && !!u.bossMove.away;

const roars = (t: number): [string, number] => ["cry", t < 3 ? 1 : t < 6 ? 2 : 3 + (Math.floor((t - 6) / 2) % 4)];
const SHAKES = [7, 8, 9, 8];

export function alphaClip(mv: BossMove): [clip: string, frame: number] {
  const { t } = mv;
  if (mv.id === "into_the_dark") return t < DARK_BACK ? ["jaws", t < 3 ? 0 : 1 + (Math.floor(t / 4) % 2)] : ["jaws", t < DARK_BACK + 5 ? 0 : 12];
  if (mv.id === "too_fast") return t < FAST_HALTS ? roars(t) : t >= mv.ticks - 3 ? ["cry", 7] : roars(t - FAST_HALTS);
  if (mv.over) {
    const since = t - mv.over.t;
    const end = { missed: [5, 0], hurt: [11, 11], flung: [10, 11], fed: [8, 6] }[mv.over.how];
    return ["jaws", since > 7 ? 12 : end[since > 4 ? 1 : 0]];
  }
  if (!mv.air) return ["jaws", t < 3 ? 0 : 1 + (Math.floor((t - 3) / 4) % 2)];
  if (mv.caughtAt === undefined) return ["jaws", t < mv.air[1] - 1 ? 3 : 4];
  const held = t - mv.caughtAt;
  return ["jaws", held < 3 ? 5 : held < 6 ? 6 : SHAKES[Math.floor(((held - 6) % SHAKE_EVERY) / (SHAKE_EVERY / 4))]];
}

// --- in his teeth ----------------------------------------------------------------------

/** Where his teeth are in each picture of the clip from the bite on, sprite pixels
 *  from the ground under him (tools/blender-sprites/wilds_wolves prints them). */
const TEETH: readonly (readonly (readonly [number, number])[])[] = [
  [[0, -13], [0, -13], [0, -55], [25, -46], [0, -32], [-25, -46]],
  [[52, -24], [47, -23], [41, -64], [56, -63], [45, -41], [21, -45]],
  [[73, -45], [67, -42], [58, -80], [55, -82], [64, -60], [55, -57]],
  [[52, -83], [47, -78], [41, -113], [21, -109], [45, -94], [56, -92]],
  [[0, -98], [0, -91], [0, -125], [-25, -112], [0, -107], [25, -112]],
  [[-52, -81], [-47, -76], [-41, -110], [-56, -90], [-45, -92], [-21, -107]],
  [[-73, -45], [-67, -42], [-58, -80], [-55, -57], [-64, -60], [-55, -82]],
  [[-52, -26], [-47, -25], [-41, -65], [-21, -47], [-45, -43], [-56, -65]],
];
/** Seen from the side it hangs by the shoulders; else it lies across his jaws. */
const HANGS = 34;
const FALLS = 5;
export interface InTeeth {
  pos: Vec2;
  lift: number;
  turned: boolean;
}

export function inTeeth(u: Unit, by: Unit, frac: number, ratio: number): InTeeth {
  const mv = by.bossMove!;
  const dir = dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
  const [x, y] = TEETH[dir][Math.max(0, Math.min(5, alphaClip(mv)[1] - 4))];
  const side = dir === 2 || dir === 6;
  const held = mv.over ? 9 : mv.t + frac - (mv.caughtAt ?? mv.t);
  const p = clamp01(held / 3);
  const down = mv.over ? clamp01(1 - ((mv.t + frac - mv.over.t) / FALLS) ** 2) : 1;
  const at = { x: by.pos.x + x / ratio, y: by.pos.y + (dir >= 3 && dir <= 5 ? -2 : side ? -1 : 2) };
  return {
    pos: mv.over ? u.pos : { x: u.pos.x + (at.x - u.pos.x) * p, y: u.pos.y + (at.y - u.pos.y) * p },
    lift: (Math.max(0, -y - (side ? HANGS : MIDDLE)) / ratio) * p * down,
    turned: !side && p >= 0.5 && down > 0,
  };
}
/** It has just been let go of, and is falling out of his mouth. */
export const letFall = (u: Unit, by: Unit): boolean => {
  const mv = by.bossMove;
  return !!mv?.over && by.lastPrey === u.uid && (mv.over.how === "hurt" || mv.over.how === "fed") && mv.t - mv.over.t < FALLS;
};

const SIGN = [
  "..#....#....#",
  ".##...##...##",
  ".##...##...#.",
  "##...##...##.",
  "##...##...##.",
  "##...##...##.",
  "##...##...##.",
  "#....#....#..",
  "#....#....#..",
];
/** Three claws over whoever he stares at, struck one after the other. */
function sign(c: Ctx, t: number): void {
  const lift = Math.floor(t / 180) % 2;
  for (const [ink, w] of [["rgb(24,6,9)", 1], [css(RED), 0]] as const) {
    c.fillStyle = ink;
    SIGN.forEach((row, y) => {
      for (let x = 0; x < row.length; x++) {
        if (row[x] !== "#" || t < 60 + Math.floor((x + y * 0.6) / 5) * 90 + y * 8) continue;
        c.fillRect((x - 6) * 2 - w, y * 2 - 9 - lift - w, 2 + w * 2, 2 + w * 2);
      }
    });
  }
}
/** A ring of his stare drawing tight round its feet. */
function noose(c: Ctx, p: number): void {
  const rx = 44 - 22 * p;
  for (const [ink, w] of [["rgba(28,6,8,0.8)", 3], [css(RED), 1]] as const) {
    c.fillStyle = ink;
    for (let i = 0; i < 150; i++) {
      const a = (i / 150) * Math.PI * 2 + p * 1.4;
      if (Math.floor((i / 150) * 18) % 3 === 2) continue;
      c.fillRect(Math.round(Math.cos(a) * rx) - (w >> 1), Math.round(Math.sin(a) * rx * 0.42) - (w >> 1), w, w);
    }
  }
}

// --- the lanes -------------------------------------------------------------------------

interface LaneArt {
  band: HTMLCanvasElement;
  claws: HTMLCanvasElement;
  /** From the lane's start to the pictures' corner, and how the lane runs. */
  x: number;
  y: number;
  dx: number;
  dy: number;
  clawY: number;
}
const art = new Map<string, LaneArt>();
const OVER = 26;

/** The picture of a lane: the strip of floor, and four claws down the length of it. */
function laneArt(m: MarkShape, ratio: number, key: string): LaneArt {
  let a = art.get(key);
  if (a) return a;
  const [dx, dy] = [(m.to!.x - m.pos.x) * ratio, (m.to!.y - m.pos.y) * ratio];
  const slope = dy / Math.abs(dx);
  const way = Math.sign(dx);
  // As deep, up and down, as the fight measures it.
  const half = Math.round(m.r * ratio * MARK_DEPTH * Math.sqrt(1 + (slope / MARK_DEPTH) ** 2));
  const long = Math.ceil(Math.abs(dx)) + OVER * 2;
  const tall = Math.ceil(Math.abs(dy) + Math.abs(slope) * OVER * 2) + half * 2 + 4;
  const { cv: band, c } = canvas(long, tall);
  const top = Math.max(0, -slope) * (long - OVER * 2) + Math.abs(slope) * OVER + half + 2;
  for (let x = 0; x < long; x++) {
    const s = way > 0 ? x : long - 1 - x;
    const y = Math.round(top + slope * (s - OVER));
    c.fillStyle = "rgba(214,62,34,0.17)";
    c.fillRect(x, y - half, 1, half * 2);
    if (m.kind !== "lane") continue;
    c.fillStyle = "rgba(28,8,8,0.75)";
    c.fillRect(x, y - half - 1, 1, 4);
    c.fillRect(x, y + half - 3, 1, 4);
    c.fillStyle = "#e4502e";
    c.fillRect(x, y - half, 1, 2);
    c.fillRect(x, y + half - 2, 1, 2);
  }
  // (Not the same marks twice.)
  const seed = seedOf(key) % 91;
  const claws = ripArt(dx, dy, GLOW, seed, 4, (half * 2) / 4.7, BOW);
  a = { band, claws, x: way > 0 ? -OVER : dx - OVER, y: -top, dx, dy, clawY: 0 };
  art.set(key, a);
  if (art.size > 12) art.delete(art.keys().next().value!);
  return a;
}

export function drawLane(c: Ctx, m: FloorMark, frac: number, ratio: number): void {
  const a = laneArt(m, ratio, `${m.key}:${m.since}:${ratio}`);
  const t = (m.t + frac) * TICK;
  c.save();
  c.globalAlpha = clamp01(t / 150);
  c.drawImage(a.band, Math.round(a.x), Math.round(a.y));
  // The claws run down it, and are at the other end well before he comes.
  const u = clamp01(t / ((m.at - (m.kind === "lane" ? LANE_RUN : FAST_RUN)) * TICK * 0.62));
  c.globalAlpha = m.kind === "lane" ? 0.8 : 1;
  drawRip(c, { from: m.pos, dx: a.dx, dy: a.dy, t0: 0, t1: 1, art: a.claws }, u);
  c.restore();
}

// --- the dark --------------------------------------------------------------------------

/** 0..1 how far the dark has come in. */
function creep(mv: BossMove, frac: number): number {
  const t = mv.t + frac;
  const p = Math.min(t / DARK_GOES, (mv.ticks - t) / (mv.ticks - DARK_BACK));
  return clamp01(p) ** 0.7;
}
/** Slow waves up and down the edge of it, never the same twice. */
const ragged = (y: number, t: number, i: number): number =>
  0.5 + 0.26 * Math.sin(y * 0.052 + t * 0.0011 + i * 2.1) + 0.16 * Math.sin(y * 0.131 - t * 0.0017 + i) + 0.08 * Math.sin(y * 0.37 + t * 0.0009);
/** Each shade of it: how far in it comes, and how far out past the wall it lies. What
 *  is beyond the room only dims. */
const BLACKS = [["rgba(9,7,14,0.34)", 1, 900], ["rgba(8,6,12,0.6)", 0.76, 78], ["rgb(6,4,9)", 0.52, 34]] as const;
const REACH = 96;
const STEP = 3;

function drawDark(ctx: Ctx, k: number, mv: BossMove, frac: number, ratio: number, edges: Edges): void {
  const p = creep(mv, frac);
  if (p <= 0) return;
  // It moves in steps, like everything else here.
  const t = Math.floor(ms(mv, frac) / 90) * 90;
  for (const side of [-1, 1] as const) {
    const from = edges(side, FIELD_HEIGHT / 2);
    // Where it comes to: a little way in over the field, wherever the wall is.
    const field = side < 0 ? 0 : FIELD_WIDTH;
    const width = (Math.max(0, (field - from.x) * -side) + REACH) * ratio;
    inPixels(ctx, { x: from.x, y: 0 }, k, (c) => {
      BLACKS.forEach(([ink, deep, past], i) => {
        c.fillStyle = ink;
        for (let y = -60; y < (FIELD_HEIGHT + 80) * ratio; y += STEP) {
          const w = Math.round((width - REACH * ratio * (1 - deep) - REACH * 0.62 * ratio * (1 - ragged(y, t, i + side * 3))) * p);
          if (w <= 0) continue;
          const out = Math.round(past * ratio * p * (0.55 + 0.9 * ragged(y, t, i + 7 + side)));
          c.fillRect(side < 0 ? -out : -w, y, out + w, STEP);
        }
      });
    });
  }
}

/** While he is in it: nothing but his eyes, where he will come from. */
function drawEyes(ctx: Ctx, k: number, u: Unit, mv: BossMove, frac: number): void {
  const t = ms(mv, frac);
  const i = mv.t < LANES[1] ? 0 : 1;
  const lane = mv.marks?.[i];
  if (!lane || mv.t < lane.since! + 3 || mv.t >= lane.at - LANE_RUN) return;
  const way = lane.to!.x > lane.pos.x ? 1 : -1;
  inPixels(ctx, { x: lane.pos.x - way * 6, y: lane.pos.y + FEET }, k, (c) => {
    for (const dx of [-8, 5]) {
      c.fillStyle = "rgba(255,62,48,0.2)";
      c.fillRect(dx - 3, -51, 10, 8);
    }
    eyes(c, t, 0, -48, seedOf(u.uid), RED, 13, 4);
  });
}

// --- the run -----------------------------------------------------------------------------

interface Leg {
  from: Vec2;
  to: Vec2;
  a: number;
  b: number;
}
/** Where he starts from: the move forgets it once he turns. */
const starts = new Map<string, Vec2>();

function legsOf(uid: string, mv: BossMove): Leg[] {
  const dark = mv.id === "into_the_dark";
  const go = dark ? DARK_GOES : FAST_GOES;
  const lanes = mv.marks ?? [];
  if (mv.t < go || (!dark && !lanes[0])) return [];
  const first = starts.get(uid) ?? mv.from;
  if (!starts.has(uid)) starts.set(uid, { ...mv.from });
  const side = first.x < FIELD_WIDTH / 2 ? 34 : FIELD_WIDTH - 34;
  const out: Leg[] = [{ from: first, to: dark ? { x: side, y: first.y } : lanes[0].pos, a: go, b: dark ? DARK_GONE : go + 5 }];
  for (const m of lanes) out.push({ from: m.pos, to: m.to!, a: m.at - (dark ? LANE_RUN : FAST_RUN), b: m.at });
  if (!dark && mv.t >= FAST_SKIDS) out.push({ from: lanes[FAST_PASSES - 1].to!, to: mv.aim, a: FAST_SKIDS, b: FAST_HALTS });
  return out;
}

function wayOf(uid: string, mv: BossMove): (t: number) => Dash | null {
  const legs = legsOf(uid, mv);
  const fast = mv.id === "too_fast";
  return (ms) => {
    const t = ms / TICK;
    for (let i = legs.length - 1; i >= 0; i--) {
      const l = legs[i];
      if (t < l.a) continue;
      const side: Side = l.to.x > l.from.x ? "e" : "w";
      const as = (pos: Vec2, d: Side, f: number, blur: boolean, dark: number): Dash => ({ pos, strip: `dire_alpha_${d}_dash`, side: d, f, blur, dark });
      const u = (t - l.a) / (l.b - l.a);
      const at = (q: number): Vec2 => ({ x: l.from.x + (l.to.x - l.from.x) * q, y: l.from.y + (l.to.y - l.from.y) * q });
      if (l.a === FAST_SKIDS && fast) {
        const s = clamp01(u);
        return as(at(1 - (1 - s) ** 2.4), side === "e" ? "se" : "sw", s < 0.45 ? 3 : 4, s < 0.45, 0.55 * (1 - s));
      }
      if (u < 1) return as(at(u), side, (3 + Math.floor((ms - l.a * TICK) / 42)) % 4, true, 0.66);
      if (!fast) return null;
      // At the wall: claws in, round, coiled for the next.
      const next = legs[i + 1];
      const w = (t - l.b) / ((next && next.a < FAST_SKIDS ? next.a : l.b + 5) - l.b);
      return w < 0.45 ? as(l.to, side, 4, false, 0.4) : as(l.to, side === "e" ? "w" : "e", 5, false, 0.4);
    }
    return null;
  };
}

// --- what is left on the floor --------------------------------------------------------------

interface Left {
  at: number;
  rip?: Rip;
  /** Where he dug in, and which way it flies. */
  spray?: { p: Vec2; way: number; seed: number };
  roar?: Vec2;
}
const STAY = 2.6;
const FADE = 0.9;
const left: Left[] = [];
const done = new Map<string, number>();
const caught = new Map<string, number>();

/** Once a frame: his claws in the floor, dust where he turns, the room under him. */
export function observeAlpha(units: readonly Unit[], now: number, ratio: number, fresh: boolean): void {
  if (fresh) {
    left.length = 0;
    for (const m of [done, caught, starts]) m.clear();
  }
  for (const u of units) {
    const mv = u.bossMove;
    if (!isHis(mv) || u.state === "dead") {
      for (const m of [done, caught, starts]) m.delete(u.uid);
      continue;
    }
    const was = done.get(u.uid) ?? -1;
    done.set(u.uid, mv.t);
    const passed = (t: number): boolean => was < t && mv.t >= t && was >= 0;
    if (mv.id === "in_his_jaws") {
      if (mv.caughtAt !== undefined && !caught.has(u.uid)) {
        caught.set(u.uid, now);
        shakeRoom(now, 3);
        left.push({ at: now, spray: { p: { ...u.pos }, way: Math.sign(mv.aim.x - mv.from.x), seed: seedOf(u.uid) } });
      }
      continue;
    }
    if (passed(8) || (mv.id === "too_fast" && passed(FAST_HALTS + 4))) {
      left.push({ at: now, roar: { ...u.pos } });
      shakeRoom(now, 2);
    }
    (mv.marks ?? []).forEach((m, i) => {
      const run = m.kind === "lane" ? LANE_RUN : FAST_RUN;
      if (passed(m.at - run)) {
        const [dx, dy] = [(m.to!.x - m.pos.x) * ratio, (m.to!.y - m.pos.y) * ratio];
        const gap = (m.r * MARK_DEPTH * ratio * 2) / 4.7;
        left.push({ at: now, rip: { from: m.pos, dx, dy, t0: 0, t1: run * TICK, art: ripArt(dx, dy, CUT, seedOf(`${u.uid}${i}`) % 91, 4, gap, BOW) } });
      }
      if (passed(m.at)) {
        shakeRoom(now, 3);
        left.push({ at: now, spray: { p: m.to!, way: Math.sign(m.pos.x - m.to!.x), seed: i * 7 + 3 } });
      }
    });
  }
  for (let i = left.length - 1; i >= 0; i--) if (now - left[i].at > STAY + FADE) left.splice(i, 1);
}

// --- drawn -------------------------------------------------------------------------------------

/** On the floor, under everybody. */
export function drawAlphaGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number): void {
  for (const l of left) {
    const t = (now - l.at) * 1000;
    if (l.rip) {
      ctx.save();
      ctx.globalAlpha *= clamp01((STAY + FADE - t / 1000) / FADE);
      inPixels(ctx, { x: l.rip.from.x, y: l.rip.from.y + FEET }, k, (c) => drawRip(c, l.rip!, t));
      ctx.restore();
    }
    if (l.roar) inPixels(ctx, { x: l.roar.x, y: l.roar.y + FEET }, k, (c) => {
      cry(c, t, 0, 900, -4, 190, [214, 196, 168]);
      cry(c, t, 45, 900, -4, 190, [140, 120, 100]);
    });
    if (l.spray) inPixels(ctx, { x: l.spray.p.x, y: l.spray.p.y + FEET }, k, (c) => {
      const { way, seed } = l.spray!;
      dust(c, t, { at: 0, x: way * 22, y: -2, n: 10, r: 31, color: DUST, seed, life: 560, up: 12 });
      grit(c, t, { at: 0, x: way * 20, y: -4, n: 16, colors: [DUST, EARTH], vx: 84, vy: 100, seed, spread: 12, lie: 420 });
    });
  }
  for (const u of units) {
    const mv = u.bossMove;
    if (mv?.id !== "in_his_jaws" || !mv.wants || u.state === "dead") continue;
    const prey = units.find((e) => e.uid === mv.wants);
    if (prey) inPixels(ctx, { x: prey.pos.x, y: prey.pos.y + FEET }, k, (c) => noose(c, clamp01((mv.t + frac) / JAWS_SPRINGS)));
  }
}

/** Over everybody. */
export function drawAlphaOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number, edges: Edges): void {
  for (const u of units) {
    const mv = u.bossMove;
    if (!isHis(mv) || u.state === "dead") continue;
    if (mv.id === "in_his_jaws") {
      const prey = mv.wants ? units.find((e) => e.uid === mv.wants) : undefined;
      if (prey) inPixels(ctx, { x: prey.pos.x, y: prey.pos.y + FEET }, k, (c) => {
        c.translate(0, -84);
        sign(c, ms(mv, frac));
      });
      if (mv.preyUid && mv.caughtAt !== undefined) drops(ctx, k, u, mv, frac);
      continue;
    }
    if (mv.away) drawStreak(ms(mv, frac), wayOf(u.uid, mv), 1 / ratio, (p, draw) => inPixels(ctx, { x: p.x, y: p.y + FEET }, k, draw));
    if (mv.id !== "into_the_dark") continue;
    drawDark(ctx, k, mv, frac, ratio, edges);
    drawEyes(ctx, k, u, mv, frac);
  }
}

/** A few drops off his teeth with every shake. */
function drops(ctx: Ctx, k: number, u: Unit, mv: BossMove, frac: number): void {
  const held = mv.t + frac - mv.caughtAt!;
  const [x, y] = TEETH[dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y)][4];
  inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
    for (let i = Math.max(0, Math.floor(held / SHAKE_EVERY) - 1); i * SHAKE_EVERY <= held; i++) {
      const s = ((held - i * SHAKE_EVERY) * TICK) / 1000;
      for (let j = 0; j < 7; j++) {
        const [a, b] = [hash(i * 13 + j * 3.1), hash(i * 7 + j * 5.7)];
        const px = x + (a - 0.5) * 2 * 90 * s;
        const py = y - (70 + 60 * b) * s + 300 * s * s;
        if (py > 4) continue;
        c.fillStyle = css(BLOOD[j % 2]);
        c.fillRect(Math.round(px), Math.round(py), j % 3 ? 1 : 2, j % 3 ? 2 : 2);
      }
    }
  });
}
