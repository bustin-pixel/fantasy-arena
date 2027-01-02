// ============================================================================
// GiantFx — what the Chained Giant does looks like (kits/demonGiant), and his demons
// (kits/giantDemons). He and the rift are pictures of their own (engine/RiftFx draws that one).
//
//   • which of his pictures it is, at every tick of a move
//   • Sweep: the ring of floor his arm still has before it, and the dust it pushes along
//   • Crushing Fist: the shadow of his hand; whoever is in it, lifted and squeezed
//   • The Deal: while everything stands still he alone goes on breathing
//
// Presentation only: it reads snapshots. All of it is drawn in the units' pixels.
// ============================================================================
import { demonOf } from "@/data/units";
import type { BossMove, FloorMark, Unit, Vec2 } from "@/types";
import { ANKLE, gripAt } from "@/assets/giantPoints";
import { dir8Index, getMoveFrame } from "@/assets/imageSprites";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { canvas, clamp01, dust, ease, grit, hash, picture, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { realClock } from "@/engine/Clock";
import { shakeRoom } from "@/engine/MotionFx";
import { inSpritePixels } from "@/engine/PixelPass";
import { disc } from "@/engine/pixels";
import { isGiant } from "@/engine/Rift";
import { onTheLip } from "@/engine/RiftFx";
import { armWay } from "@/engine/kits/demonGiant";
import {
  DEAL_ASKS, FIST_HANGS, FIST_SHUTS, FIST_UP, GIANT_CALLS, SCREAMS, SQUEEZE_EVERY, SWEEP_DRAGS, SWEEP_GOES, SWEEP_LIES, SWEEP_R,
} from "@/engine/kits/demonGiantBeats";

/** `n` pictures in turn from `a` on, `each` ticks apiece. */
const turns = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);
const along = (t: number, ticks: number, a: number, n: number): number => a + Math.min(n - 1, Math.max(0, Math.floor((t / ticks) * n)));

export function giantClip(mv: BossMove, now: number): [clip: string, frame: number] {
  const { id, t, ticks, over } = mv;
  const left = ticks - t;
  switch (id) {
    case "arm_sweep": {
      const f =
        t < 3 ? 1 : t < SWEEP_LIES ? 2 : t < SWEEP_GOES ? turns(t - SWEEP_LIES, 5, 3, 2) : t < SWEEP_GOES + SWEEP_DRAGS ? along(t - SWEEP_GOES, SWEEP_DRAGS, 5, 7) : left <= 4 ? 13 : 12;
      return [mv.gain! > 0 ? "sweep" : "sweep2", f];
    }
    case "crushing_fist": {
      const clip = mv.hop ? "grab2" : "grab";
      if (over) {
        const o = t - over.t;
        return [clip, over.how === "missed" ? (o < 5 ? 5 : o < 9 ? 14 : 15) : o < 5 ? 13 : o < 9 ? 14 : 15];
      }
      if (t < FIST_HANGS) return [clip, t < 4 ? 1 : turns(t - 4, 5, 2, 2)];
      if (t < FIST_SHUTS) return [clip, 4];
      return [clip, t < FIST_SHUTS + 3 ? 5 : t < FIST_UP ? along(t - FIST_SHUTS - 3, FIST_UP - FIST_SHUTS - 3, 6, 3) : turns(t - FIST_UP, 3, 9, 4)];
    }
    case "the_deal": {
      if (t < DEAL_ASKS) return ["deal", t < 3 ? 0 : along(t - 3, DEAL_ASKS - 3, 1, 3)];
      // (No tick goes by while he waits.)
      if (!mv.answer) return ["deal", 4 + (Math.floor(realClock() * 4.5) % 4)];
      return ["deal", left <= 4 ? 9 : left <= 9 ? 8 : turns(t, 4, 4, 4)];
    }
    default:
      return ["call", t < 3 ? 0 : t < GIANT_CALLS ? 1 : left <= 2 ? 7 : left <= 5 ? 6 : turns(t - GIANT_CALLS, 3, 2, 4)];
  }
}

/** His demons' own moves. */
export function hisDemonsClip({ id, t, over }: BossMove): [clip: string | null, frame: number] {
  if (id === "holds_feet") return over ? [null, 0] : ["hold", turns(t, 3, 0, 8)];
  // It hangs there and screams, and then it comes.
  return t < SCREAMS - 6 ? ["attack", t < 4 ? 1 : 2] : ["dive", turns(t, 2, 0, 4)];
}

const FEET = 26;
const STONE: Rgb[] = [[90, 80, 84], [58, 52, 56], [122, 110, 112]];
const DUST: Rgb = [112, 98, 96];

// --- his blows ------------------------------------------------------------------------------------

/** The blow lands in the fourth picture of eight. */
const LANDS = 3;
/** `phase` 0 is the moment it lands; the end of it is the wind-up for the next, which may be the other hand. */
export function blowClip(u: Unit, phase: number): [clip: string, frame: number] | null {
  if (!isGiant(u) || !u.demon) return null;
  const f = Math.floor(phase * 8);
  const after = f < 8 - LANDS;
  const hand = after ? u.demon.hand : u.demon.next ?? u.demon.hand;
  return [hand ? "palm2" : "palm", after ? f + LANDS : f - (8 - LANDS)];
}

/** What lies over whoever is held: his fingers; or an Ash Crawler's hands, where it is behind the foot it has. */
export function fingersOver(by: Unit, now: number): string | null {
  const mv = by.bossMove;
  if (behindTheFoot(by)) return "hold_over";
  if (mv?.id !== "crushing_fist" || mv.preyUid === undefined) return null;
  const clip = `${giantClip(mv, now)[0]}_over`;
  return getMoveFrame(demonOf(by.defId), 0, clip, 0) ? clip : null;
}

/** Whoever is in his fist, where that is in this picture of it. */
export function inHisFist(u: Unit, by: Unit, ratio: number): { pos: Vec2; lift: number } {
  const mv = by.bossMove!;
  const lip = onTheLip() ?? by.pos;
  const [, f] = giantClip(mv, 0);
  const at = gripAt(mv.hop!, f);
  const p = clamp01((mv.t - mv.caughtAt!) / 3);
  // Every time he squeezes there is a jerk in it.
  const jerk = mv.t >= FIST_UP && (mv.t - FIST_SHUTS) % SQUEEZE_EVERY < 3 ? (mv.t % 2 ? 1 : -1) : 0;
  const x = lip.x + (at[0] + jerk) / ratio;
  const from = mv.caught ?? u.pos;
  // It is just behind his fingers, whatever height it hangs at.
  const y = lip.y + 0.02;
  return { pos: { x: from.x + (x - from.x) * p, y }, lift: (y - from.y) * (1 - p) + (-(at[1] + BODY_MID) / ratio) * p };
}
/** From somebody's feet to where his fingers close round them: head and shoulders are clear of the fist. */
const BODY_MID = 18;

/** The numbers over whoever is in his fist go up from there, and not from the floor where they were taken:
 *  each keeps the way it has been moved (`by`: who holds the one it is on, if anybody does). */
const raised = new Map<string, Vec2>();
export function numberAt(id: string, u: Unit | undefined, by: Unit | undefined, ratio: number): Vec2 | null {
  const known = raised.get(id);
  if (known) return known;
  if (!u || by?.bossMove?.id !== "crushing_fist") return null;
  if (raised.size > 60) raised.clear();
  const { pos, lift } = inHisFist(u, by, ratio);
  const to = { x: pos.x - u.pos.x, y: pos.y - u.pos.y - lift };
  raised.set(id, to);
  return to;
}

/** It lies on the far side of whoever it holds, and looks this way. */
export const behindTheFoot = (u: Unit): boolean => {
  const mv = u.bossMove;
  return mv?.id === "holds_feet" && !mv.over && u.state !== "dead" && [0, 1, 7].includes(dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y));
};
/** How far down the floor it is drawn among the others: behind the leg it has hold of (`prey`), and
 *  under everybody who stands there once it is a heap of ash. */
const HEAP = 40;
export const depthOf = (u: Unit, prey?: Vec2): number =>
  behindTheFoot(u) ? Math.min(u.pos.y, (prey ?? u.pos).y - 0.01) : demonOf(u.defId) === "ash_crawler" && u.state === "dead" ? u.pos.y - HEAP : u.pos.y;
/** So many ticks until its hands are round it. */
const REACHES = 5;
/** It has crept up to whoever it holds, so that the ankle is where its hands are. */
export function atTheFoot(u: Unit, prey: Vec2, frac: number, ratio: number): Vec2 {
  const mv = u.bossMove!;
  const p = mv.over ? 1 - clamp01((mv.t + frac - mv.over.t) / REACHES) : clamp01((mv.t + frac) / REACHES);
  const [x, y] = ANKLE[dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y)];
  const to = { x: prey.x - x / ratio, y: prey.y - y / ratio };
  return { x: u.pos.x + (to.x - u.pos.x) * p, y: u.pos.y + (to.y - u.pos.y) * p };
}

// --- what is remembered between two frames ---------------------------------------------------------

interface Hit {
  kind: "palm" | "smash" | "soul";
  pos: Vec2;
  at: number;
  seed: number;
}
const hits: Hit[] = [];
const seen = new Map<string, number>();
const HIT_SEC = 1.1;
const SOUL_MS = 70;

export function observeGiant(units: readonly Unit[], now: number, fresh: boolean): void {
  if (fresh) {
    hits.length = 0;
    raised.clear();
    seen.clear();
  }
  for (const u of units) {
    const b = u.demon?.burst;
    const kind = isGiant(u) ? "palm" : demonOf(u.defId) === "pit_brute" ? "smash" : demonOf(u.defId) === "lost_soul" ? "soul" : null;
    if (!b || !kind || seen.get(u.uid) === b.tick) continue;
    seen.set(u.uid, b.tick);
    if (fresh) continue;
    hits.push({ kind, pos: b.pos, at: now, seed: b.tick });
    if (kind !== "soul") shakeRoom(now, kind === "palm" ? 4 : 2.5);
  }
  for (let i = hits.length - 1; i >= 0; i--) if (now - hits[i].at > HIT_SEC) hits.splice(i, 1);
  // His hand shuts on the floor; his arm lies down on it; he roars.
  const giant = units.find((u) => isGiant(u) && u.state !== "dead");
  const mv = giant?.bossMove;
  if (!mv) return void seen.delete("move");
  const beat = mv.id === "arm_sweep" ? (mv.t >= SWEEP_GOES ? 2 : mv.t >= SWEEP_LIES ? 1 : 0) : mv.id === "crushing_fist" ? (mv.t >= FIST_SHUTS ? 1 : 0) : mv.id.startsWith("calls_") ? (mv.t >= GIANT_CALLS ? 1 : 0) : 0;
  if (beat > (seen.get("move") ?? 0) && !fresh) shakeRoom(now, mv.id === "arm_sweep" ? (beat === 1 ? 4 : 5) : 5);
  seen.set("move", beat);
}

// --- on the floor --------------------------------------------------------------------------------

const RED = [214, 62, 34];
/** One row of a pattern at a time is quick enough only when it is painted once. */
const fans = new Map<string, HTMLCanvasElement>();
/** The floor his arm goes over, on a round of `R` px, from way `a` to way `b` (radians; the right is 0, towards us is half a turn on). */
function fan(R: number, a: number, b: number, dark: number): HTMLCanvasElement {
  const steps = 24;
  const [i, j] = [Math.round((a / Math.PI) * steps), Math.round((b / Math.PI) * steps)];
  const key = `${R}:${i}:${j}:${dark}`;
  let cv = fans.get(key);
  if (cv) return cv;
  const D = Math.round(R * MARK_DEPTH);
  const made = canvas(R * 2 + 1, D + 1);
  cv = made.cv;
  const img = made.c.createImageData(cv.width, cv.height);
  const [from, to] = [(i / steps) * Math.PI, (j / steps) * Math.PI];
  for (let y = 0; y <= D; y++)
    for (let x = -R; x <= R; x++) {
      const d = Math.hypot(x, y / MARK_DEPTH);
      const w = Math.atan2(y / MARK_DEPTH, x);
      if (d > R || d < 26 || w < from || w > to) continue;
      const rim = d > R - 2.4;
      const edge = rim || (w - from) * d < 1.6 || (to - w) * d < 1.6;
      const o = (y * cv.width + x + R) * 4;
      // Bars across the way it goes, so that it does not look like a pool of something.
      const bar = Math.floor(d / 14) % 2 === 0;
      img.data[o] = edge ? 228 : RED[0];
      img.data[o + 1] = edge ? 80 : RED[1];
      img.data[o + 2] = edge ? 46 : RED[2];
      img.data[o + 3] = edge ? 255 : Math.round(255 * (dark / 100) * (bar ? 1 : 0.7));
    }
  made.c.putImageData(img, 0, 0);
  if (fans.size > 120) fans.clear();
  fans.set(key, cv);
  return cv;
}

export function drawGiantGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number): void {
  const giant = units.find((u) => isGiant(u) && u.state !== "dead");
  const mv = giant?.bossMove;
  const lip = onTheLip();
  if (!giant || !mv || !lip) return;
  const m = mv.mark;
  if (mv.id === "arm_sweep" && m && mv.t < SWEEP_GOES + SWEEP_DRAGS) {
    const way = armWay(mv, mv.t + frac);
    const [a, b] = mv.gain! > 0 ? [0, way] : [way, Math.PI];
    const R = Math.round(SWEEP_R * ratio);
    const p = clamp01((mv.t + frac) / SWEEP_GOES);
    if (b - a > 0.14)
      inSpritePixels(ctx, k, lip.x, lip.y + FEET, (g) => {
        g.globalAlpha = clamp01((mv.t + frac) / 4);
        g.drawImage(fan(R, a, b, mv.t >= SWEEP_GOES ? 34 : 18 + 4 * Math.floor(p * 4)), -R, 0);
        // Which way it will go: arrows run along the middle of it.
        const run = ((mv.t + frac) / 16) % 1;
        for (let i = 0; i < 7; i++) {
          const w = a + (b - a) * ((i + (mv.gain! > 0 ? 1 - run : run)) / 7);
          chevron(g, Math.cos(w) * R * 0.68, Math.sin(w) * R * 0.68 * MARK_DEPTH, w + (mv.gain! > 0 ? -1 : 1) * (Math.PI / 2));
        }
        g.globalAlpha = 1;
      });
  }
  if (mv.id === "crushing_fist" && m && mv.preyUid === undefined && !mv.over) palmShadow(ctx, k, m, mv.t + frac, ratio);
}

/** Two strokes that meet in a point, `way` it points (radians, on the floor). */
function chevron(g: Ctx, x: number, y: number, way: number): void {
  const [ux, uy] = [Math.cos(way), Math.sin(way) * MARK_DEPTH];
  const [nx, ny] = [-Math.sin(way), Math.cos(way) * MARK_DEPTH];
  for (const [ink, off] of [["rgba(28,8,8,0.8)", 1], ["#ffb27a", 0]] as const) {
    g.fillStyle = ink;
    for (let i = -6; i <= 6; i++) {
      const back = -Math.abs(i);
      g.fillRect(Math.round(x + nx * i + ux * back) - 1, Math.round(y + ny * i + uy * back) + off, 3, 2);
    }
  }
}

/** The shadow of an open hand: five fingers and a palm, darker and smaller the nearer it is. */
function palmShadow(ctx: Ctx, k: number, m: FloorMark | NonNullable<BossMove["mark"]>, t: number, ratio: number): void {
  const p = clamp01(t / FIST_SHUTS);
  const R = m.r * ratio * (1.5 - 0.5 * ease(p));
  inSpritePixels(ctx, k, m.pos.x, m.pos.y + FEET, (g) => {
    g.globalAlpha = 0.22 + 0.34 * p;
    disc(g, 0, 0, R * 0.62, R * 0.62 * MARK_DEPTH, "#070507");
    for (let i = 0; i < 5; i++) {
      const a = -Math.PI * (0.06 + 0.22 * i);
      for (const [d, w] of [[0.7, 0.2], [0.92, 0.17], [1.12, 0.13]] as const) disc(g, Math.cos(a) * R * d, -Math.sin(a) * R * d * MARK_DEPTH, R * w, R * w * MARK_DEPTH, "#070507");
    }
    g.globalAlpha = clamp01(t / 3);
    const r = m.r * ratio;
    disc(g, 0, 0, r + 1, (r + 1) * MARK_DEPTH, "rgba(28,8,8,0.75)", (r - 3) / (r + 1));
    disc(g, 0, 0, r, r * MARK_DEPTH, Math.floor(t / 4) % 2 ? "#ff8a5a" : "#e4502e", (r - 2) / r);
    g.globalAlpha = 1;
  });
}

// --- over everybody ------------------------------------------------------------------------------

export function drawGiantOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number): void {
  const giant = units.find((u) => isGiant(u) && u.state !== "dead");
  const mv = giant?.bossMove;
  const lip = onTheLip();
  if (mv?.id === "arm_sweep" && lip && mv.t >= SWEEP_GOES - 2 && mv.t < SWEEP_GOES + SWEEP_DRAGS + 6)
    inSpritePixels(ctx, k, lip.x, lip.y + FEET, (g) => {
      const R = SWEEP_R * ratio;
      const on = mv.gain! > 0 ? -1 : 1;
      const t = mv.t + frac;
      // What it pushes along: stones that tumble ahead of the arm, and a wall of dust over them.
      for (let i = 0; i < 46; i++) {
        const d = R * (0.3 + 0.72 * hash(i * 3.1));
        const lag = 0.03 + 0.16 * hash(i * 1.7);
        const w = armWay(mv, t) + on * lag;
        if (w < -0.05 || w > Math.PI + 0.05) continue;
        const hop = Math.abs(Math.sin(t * 0.9 + i * 2)) * (5 + 9 * hash(i));
        const [x, y] = [Math.cos(w) * d, Math.sin(w) * d * MARK_DEPTH - hop];
        const z = i % 4 === 0 ? 5 : i % 2 ? 3 : 2;
        g.fillStyle = "#141014";
        g.fillRect(Math.round(x), Math.round(y) + 1, z, z);
        g.fillStyle = i % 3 ? "#7a6e70" : "#5a5054";
        g.fillRect(Math.round(x), Math.round(y), z, z);
      }
      for (let j = 0; j < 7; j++) {
        const at = (SWEEP_GOES + (SWEEP_DRAGS * j) / 7) * 50;
        const w = armWay(mv, SWEEP_GOES + (SWEEP_DRAGS * j) / 7);
        for (const far of [0.55, 0.95]) dust(g, t * 50, { at, x: Math.cos(w) * R * far, y: Math.sin(w) * R * far * MARK_DEPTH, n: 7, r: 26, life: 620, color: DUST, seed: j * 3 + far });
      }
    });
  for (const h of hits) {
    const t = (now - h.at) * 1000;
    if (h.kind === "soul") {
      const img = picture("lost_soul_burst");
      const f = Math.floor(t / SOUL_MS);
      if (img && f < 7) inSpritePixels(ctx, k, h.pos.x, h.pos.y + FEET, (g) => g.drawImage(img, f * 96, 0, 96, 96, -48, -48 - 26, 96, 96));
      continue;
    }
    const big = h.kind === "palm";
    inSpritePixels(ctx, k, h.pos.x, h.pos.y + FEET, (g) => {
      dust(g, t, { at: 0, n: big ? 16 : 11, r: big ? 52 : 36, life: big ? 640 : 520, color: DUST, seed: h.seed });
      grit(g, t, { at: 0, n: big ? 26 : 18, colors: STONE, vx: 110, vy: big ? 130 : 110, seed: h.seed, spread: big ? 34 : 20, lie: 300 });
    });
  }
}

/** Where the brood's own rings are drawn for them (engine/BossFx leaves these out). */
export const ownMark = (m: FloorMark): boolean => m.kind === "rift" || m.kind === "arm" || m.kind === "palm";
