// ============================================================================
// DemonFx — what the Fallen King does looks like (kits/demonKing), his Winged Fiend's
// catch (kits/wingedFiend), and the end of him: the floor breaks under him.
//
//   • Whisper: dark breath from his mouth to somebody's ear; then that one's eyes are red
//     and it smoulders, with his sign over its head running out.
//   • The Brand: his sign flies out of his fist and burns over whoever it lands on; the ring on
//     the floor goes about with it; it goes off, and leaves the floor scorched.
//   • Carry Off: how high the Fiend is, and where somebody hangs in its feet.
//   • Beaten, he kneels. The floor cracks round him and gives way; he falls (engine/KingDrops),
//     clings to the edge (engine/KingClings), and is gone into the fire.
//
// Presentation only: it reads snapshots. All of it is drawn in the units' pixels.
// ============================================================================
import type { BossMove, Unit, Vec2 } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { KING_HAND, KING_MOUTH, TALONS } from "@/assets/demonPoints";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { canvas, css, hash, seedOf, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { inSpritePixels } from "@/engine/PixelPass";
import { disc, pixelLine } from "@/engine/pixels";
import { bite, clinging, drawClawMarks, drawClinging, drawGrit, held, hungFor, JOLTS, LANDS, LIP, STONE_BREAKS } from "@/engine/KingClings";
import { DROPPED, drawSlabs, drawSword, drops, opened, SLIPS, type Drop } from "@/engine/KingDrops";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { BRANDS, BRAND_BURNS, BRAND_R, CALLS, CARRIES, DIVES, DIVE_TICKS, WHISPERS } from "@/engine/kits/demonKingBeats";
import { TICK_RATE } from "@/utils/constants";

const FEET = 26;
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (v: number) => v * v * (3 - 2 * v);

/** Black rock, and what burns in it: from the soot to the white of it. */
export const EMBER: readonly Rgb[] = [[30, 14, 14], [104, 24, 12], [196, 66, 16], [245, 130, 31], [255, 196, 92], [255, 244, 214]];
const ink = (i: number): string => css(EMBER[Math.max(0, Math.min(5, i))]);

// --- his own pictures ---------------------------------------------------------------

/** Four frames in turn (2 to 5), for as long as it takes. */
const goes = (t: number, each: number): number => 2 + (Math.floor(t / each) % 4);

export function demonClip(mv: BossMove): [clip: string, frame: number] {
  const { id, t, ticks } = mv;
  const left = ticks - t;
  if (id === "whisper") return ["whisper", t < 2 ? 0 : t < 5 ? 1 : left <= 2 ? 7 : left <= 5 ? 6 : goes(t - 5, 4)];
  if (id === "brand") return ["brand", t < 2 ? 0 : t < 6 ? 1 : t < BRANDS ? 2 : t < BRANDS + 4 ? 3 : left <= 2 ? 7 : left <= 5 ? 6 : 4 + (Math.floor(t / 3) % 2)];
  if (id === "carry_off") return fiendClip(mv);
  return ["call", t < 3 ? 0 : t < CALLS ? 1 : left <= 2 ? 7 : left <= 5 ? 6 : goes(t - CALLS, 3)];
}

// --- the Winged Fiend ------------------------------------------------------------------

/** So high (field px) whoever it has is carried. */
export const HAULED = 34;
/** From the floor to the shoulders of whoever stands there (sprite px). */
const SHOULDERS = 37;
/** Pulls up from the floor in so many ticks. */
const HAULS = 9;

function fiendClip({ t, over, caughtAt }: BossMove): [clip: string, frame: number] {
  if (over) return ["grab", t - over.t < 6 ? 5 + (Math.floor(t / 3) % 2) : 0];
  if (caughtAt === undefined) return ["grab", t < DIVES - 4 ? (t < 3 ? 0 : 1) : t < DIVES + 3 ? 2 : 3];
  const d = t - caughtAt;
  return d < HAULS ? ["grab", 4 + Math.floor(d / 3)] : ["carry", Math.floor((d - HAULS) / 2.5) % 8];
}

/** How far off its usual height (its feet a hand over the floor) it is, field px. */
export function fiendLift(mv: BossMove, frac: number, ratio: number): number {
  const t = mv.t + frac;
  const low = (SHOULDERS - TALONS[facing(mv)][1]) / ratio;
  const up = 44;
  if (mv.over) return (mv.over.how === "missed" ? low : low + HAULED) * (1 - ease(clamp01((t - mv.over.t) / 12)));
  if (mv.caughtAt === undefined) {
    if (t < DIVES) return up * ease(clamp01(t / (DIVES - 3)));
    return up + (low - up) * clamp01((t - DIVES) / DIVE_TICKS) ** 1.6;
  }
  return low + hauled(mv, frac);
}
const hauled = (mv: BossMove, frac: number): number => {
  const d = mv.t + frac - mv.caughtAt!;
  // It beats its wings: they go up and down with it.
  return HAULED * ease(clamp01(d / HAULS)) + (d > HAULS ? Math.round(1.6 * Math.sin((d - HAULS) * 0.5)) : 0);
};

/** Hanging by the shoulders, kicking. */
export function inTalons(u: Unit, by: Unit, frac: number, ratio: number): { pos: Vec2; lift: number } {
  const mv = by.bossMove!;
  const at = flying(by, frac);
  const p = clamp01((mv.t + frac - mv.caughtAt!) / 3);
  const from = mv.caught ?? u.pos;
  const x = at.x + (TALONS[facing(mv)][0] + (Math.floor(mv.t / 4) % 2)) / ratio;
  // (A hair behind it, so that the talons close over its shoulders.)
  const y = at.y - 0.02;
  return { pos: { x: from.x + (x - from.x) * p, y: from.y + (y - from.y) * p }, lift: hauled(mv, frac) };
}

/** Between two ticks it is on its way to where the next one puts it. */
export const flying = (u: Unit, frac: number): Vec2 => {
  const mv = u.bossMove!;
  return mv.t < DIVES || mv.over ? u.pos : { x: u.pos.x + (mv.aim.x - mv.from.x) * frac, y: u.pos.y + (mv.aim.y - mv.from.y) * frac };
};
const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);

/** Whoever he has whispered to: red comes and goes in it. */
export const turnedTint = (u: Unit, now: number): { color: string; a: number; alpha?: number } | null =>
  u.turned && u.state !== "dead" ? { color: "#b3121a", a: 0.3 + 0.1 * Math.round(Math.sin(now * 5)) } : null;

// --- his sign ------------------------------------------------------------------------------

const CROWN = ["#...#...#", "##..#..##", "#.#####.#", "#########", ".........", "#########"];
/** A crown of points over a bar, burning; its middle on x, y. `hot` 0..1; `left` of it still there. */
function sign(g: Ctx, x: number, y: number, t: number, hot: number, left = 1): void {
  const [w, h] = [CROWN[0].length, CROWN.length];
  const [x0, y0] = [Math.round(x) - (w >> 1), Math.round(y) - (h >> 1)];
  const on = (i: number, j: number): boolean => CROWN[j]?.[i] === "#";
  g.fillStyle = ink(0);
  for (let j = -1; j <= h; j++) for (let i = -1; i <= w; i++) if (!on(i, j) && (on(i - 1, j) || on(i + 1, j) || on(i, j - 1) || on(i, j + 1))) g.fillRect(x0 + i, y0 + j, 1, 1);
  const lit = Math.ceil(w * left);
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      if (!on(i, j)) continue;
      g.fillStyle = i >= lit ? ink(1) : ink(3 + (hot > 0.7 ? 1 : 0) + (j < 3 && Math.floor(t * 6 + i * 0.7) % 3 === 0 ? 1 : 0));
      g.fillRect(x0 + i, y0 + j, 1, 1);
    }
}

/** Tongues of fire along a row, each on its own time. */
function tongues(g: Ctx, x: number, y: number, wide: number, high: number, n: number, t: number, seed: number): void {
  for (let i = 0; i < n; i++) {
    const s = (t * (1.1 + 0.5 * hash(seed + i)) + hash(seed + i * 3.1)) % 1;
    const px = x + (hash(seed + i * 7.7 + Math.floor(t * 1.2 + hash(seed + i * 3.1))) - 0.5) * wide;
    const size = s < 0.35 ? 3 : s < 0.7 ? 2 : 1;
    g.fillStyle = ink(s < 0.2 ? 5 : s < 0.45 ? 4 : s < 0.75 ? 3 : 2);
    g.fillRect(Math.round(px + 1.5 * Math.sin(s * 6 + i)), Math.round(y - high * s), size, size);
  }
}

// --- what is remembered between two frames --------------------------------------------

interface Burst {
  pos: Vec2;
  at: number;
  seed: number;
}
const bursts: Burst[] = [];
const BURST_SEC = 0.75;
const SCORCH_SEC = 4;
let lastBurst = -1;
let falling: { uid: string; seed: number; cracked: boolean; slips: boolean; gone: boolean; jolts: number } | null = null;

export function observeDemons(units: readonly Unit[], now: number, fresh: boolean): void {
  if (fresh) {
    bursts.length = 0;
    lastBurst = -1;
    falling = null;
  }
  const king = units.find((u) => u.defId === "demon_king");
  if (!king) return;
  const b = king.demon?.burst;
  if (b && b.tick !== lastBurst) {
    if (!fresh) {
      bursts.push({ pos: b.pos, at: now, seed: b.tick });
      shakeRoom(now, 6);
    }
    lastBurst = b.tick;
  }
  for (let i = bursts.length - 1; i >= 0; i--) if (now - bursts[i].at > SCORCH_SEC) bursts.splice(i, 1);
  const mv = king.bossMove;
  if (mv && king.state !== "dead" && mv.id.startsWith("calls_") && mv.t === CALLS) shakeRoom(now, 4);
  if (king.state !== "dead") return;
  const t = kingDownFor(king, now);
  if (!falling) falling = { uid: king.uid, seed: seedOf(king.uid), cracked: t > KNEELS, slips: t > GIVES + SLIPS, gone: t > GIVES, jolts: JOLTS.filter(([s]) => t > GIVES + s).length };
  if (!falling.cracked && t > KNEELS) {
    falling.cracked = true;
    shakeRoom(now, 5);
  }
  if (!falling.slips && t > GIVES + SLIPS) {
    falling.slips = true;
    shakeRoom(now, 4);
  }
  if (!falling.gone && t > GIVES) {
    falling.gone = true;
    shakeRoom(now, 10);
  }
  const jolt = JOLTS[falling.jolts];
  if (jolt && t > GIVES + jolt[0]) {
    falling.jolts++;
    shakeRoom(now, jolt[1]);
  }
}

// --- the floor breaks under him ---------------------------------------------------------------

/** Seconds since the last blow: the floor cracks round him; it gives way; it is over. */
export const KNEELS = 1.9;
export const GIVES = 2.75;
export const KING_GONE = GIVES + LANDS + 0.4;
/** Seconds since his last blow, as far as his fall goes: he may hang on the edge as long as he talks. */
export const kingDownFor = (king: Unit, now: number): number => GIVES + held(deadFor(king, now) - GIVES);
/** Half the hole, in sprite px. */
const HOLE = { rx: 92, ry: 37 };

/** Him clinging to the edge (from his feet, in sprite px), when that is what there is to see of him. */
export function kingClings(u: Unit, now: number): ((g: Ctx) => void) | null {
  if (u.defId !== "demon_king" || u.state !== "dead") return null;
  const s = kingDownFor(u, now) - GIVES;
  const frame = clinging(s, now);
  return frame === null ? null : (g) => drawClinging(g, frame, (x) => nearRim(x, falling?.seed ?? 0) + bite(x, s));
}
/** Him falling, from when the stone goes from under his knee; `sword`: his sword (from his feet, in sprite px). */
export function kingFalls(u: Unit, now: number): (Drop & { sword(g: Ctx, dir8: number): void }) | null {
  if (u.defId !== "demon_king" || u.state !== "dead") return null;
  const s = kingDownFor(u, now) - GIVES;
  const drop = drops(s);
  return drop && { ...drop, sword: (g, dir8) => drawSword(g, s, dir8) };
}
/** What of him is still over the edge of the hole: everything behind its nearer rim. `x`, `y`: his feet on the field. */
export function clipToHole(ctx: Ctx, x: number, y: number, ratio: number): void {
  ctx.beginPath();
  // (An arm flung out wide is over the floor, not behind it.)
  ctx.moveTo(x - 300, y - 600);
  ctx.lineTo(x - 300, y);
  for (let i = -HOLE.rx; i <= HOLE.rx; i += 4) ctx.lineTo(x + i / ratio, y + nearRim(i, 0) / ratio);
  ctx.lineTo(x + 300, y);
  ctx.lineTo(x + 300, y - 600);
  ctx.closePath();
  ctx.clip();
}

/** The nearer edge of the hole at `x`: a level lip where he holds on to it, round at the sides. `seed` 0: smooth. */
function nearRim(x: number, seed: number): number {
  const round = HOLE.ry * Math.sqrt(Math.max(0, 1 - (x / HOLE.rx) ** 2));
  const side = clamp01((Math.abs(x) - LIP.half) / 14);
  return round * side + (LIP.low + (seed && hash(Math.floor(x / 7) * 1.3 + seed) > 0.6 ? 1 : 0)) * (1 - side);
}
const rimAt = (a: number, seed: number): number => 1 + 0.1 * Math.sin(a * 5 + seed) + 0.07 * Math.sin(a * 11 + seed * 2);
function hole(g: Ctx, t: number, seed: number): void {
  const broken = t - GIVES > STONE_BREAKS ? 1 : 0;
  const open = opened(t - GIVES);
  const cracks = clamp01((t - KNEELS) / (GIVES - KNEELS));
  if (cracks <= 0) return;
  // Cracks out from under him, and the fire that shows in them.
  if (open < 1 || t < GIVES + 6)
    for (let i = 0; i < 13; i++) {
      const a = (TAU * (i + 0.5 * hash(seed + i))) / 13;
      const far = (0.75 + 0.75 * hash(seed + i * 3)) * cracks;
      const pts: [number, number][] = [];
      for (let d = open < 1 ? 0.12 : 0.98; d <= Math.max(far, open < 1 ? 0 : 1.05 + 0.4 * hash(seed + i * 3)); d += 0.12) {
        const turn = a + 0.16 * (hash(seed + i * 9 + Math.round(d * 50)) - 0.5);
        pts.push([Math.cos(turn) * d * HOLE.rx, Math.sin(turn) * d * HOLE.ry]);
      }
      if (pts.length < 2) continue;
      g.fillStyle = "#0c0709";
      pixelLine(g, pts, 4, true);
      g.fillStyle = ink(hash(i) > 0.5 ? 3 : 2);
      pixelLine(g, pts.map(([x, y]) => [x + 1, y + 1]), 2, true);
    }
  if (open <= 0) return;
  if (open < 1) {
    pit(g, open, seed, 0);
    return inHole(g, () => drawSlabs(g, t - GIVES, seed));
  }
  // Once it is open it stays as it is, so it is painted once.
  if (dug?.seed !== seed || dug.broken !== broken) {
    const { cv, c } = canvas(DUG.w * 2, DUG.h * 2);
    c.translate(DUG.w, DUG.h);
    pit(c, 1, seed, t - GIVES);
    dug = { seed, broken, cv };
  }
  g.drawImage(dug.cv, -DUG.w, -DUG.h);
  inHole(g, () => drawSlabs(g, t - GIVES, seed));
  drawClawMarks(g, t - GIVES);
}
/** Hidden by the nearer edge, like everything that goes down there. */
function inHole(g: Ctx, draw: () => void): void {
  g.save();
  clipToHole(g, 0, 0, 1);
  draw();
  g.restore();
}
const DUG = { w: Math.ceil(HOLE.rx * 1.25) + 2, h: Math.ceil(HOLE.ry * 1.25) + 2 };
let dug: { seed: number; broken: number; cv: HTMLCanvasElement } | null = null;
/** The hole itself, so far open: the far wall of it lit from below, the fire deep down. */
function pit(g: Ctx, open: number, seed: number, s: number): void {
  const [rx, ry] = [HOLE.rx * open, HOLE.ry * open];
  for (let y = -Math.ceil(ry * 1.2); y <= ry * 1.2; y++)
    for (let x = -Math.ceil(rx * 1.2); x <= rx * 1.2; x++) {
      const near = open * nearRim(x / open, seed) + bite(x, s);
      const lip = y > 0 && Math.abs(x) < (LIP.half + 14) * open;
      const e = lip ? (y <= near ? 0.9 : y <= near + 2 ? 1.02 : 2) : Math.hypot(x / rx, y / ry) / rimAt(Math.atan2(y / ry, x / rx), seed);
      if (e > 1.045) continue;
      if (e > 1) g.fillStyle = "#0c0709";
      else {
        // From the far edge down: rock, then heat.
        const top = -ry * Math.sqrt(Math.max(0, 1 - (x / rx) ** 2)) * rimAt(Math.atan2(-1, x / rx), seed);
        const down = y - top;
        const rough = 3 * hash(Math.floor(x / 5) * 1.7 + seed);
        g.fillStyle = down < 5 + rough ? "#2a2024" : down < 13 + rough ? "#1d1216" : down < 22 + rough * 2 ? css([54, 16, 12]) : down < 36 + rough * 2 ? ink(1) : (x + y) & 1 && down < 46 + rough * 3 ? ink(1) : ink(2);
      }
      g.fillRect(x, y, 1, 1);
    }
}
/** Stones that go down with him, and the fire that comes up. */
function holeOver(g: Ctx, t: number, seed: number): void {
  const s = t - GIVES;
  if (s < 0) return;
  if (s < 1.5) {
    for (let i = 0; i < 34; i++) {
      const q = (s - 0.35 * hash(seed + i * 5)) / (0.5 + 0.4 * hash(seed + i));
      if (q <= 0 || q >= 1) continue;
      const a = TAU * hash(seed + i * 3.7);
      const out = 0.55 + 0.6 * hash(seed + i * 2.2);
      const size = i % 5 === 0 ? 5 : i % 2 ? 3 : 2;
      g.fillStyle = i % 3 ? "#5a5054" : "#3a3438";
      g.fillRect(Math.round(Math.cos(a) * HOLE.rx * out * (0.8 + 0.4 * q)), Math.round(Math.sin(a) * HOLE.ry * out - (60 + 50 * hash(seed + i)) * 4 * q * (1 - q) * 0.6 + 26 * q * q), size, size);
    }
  }
  drawGrit(g, s, seed);
  // He is down there: the fire comes up after him, once.
  if (s > LANDS && s < LANDS + 1.3)
    for (let i = 0; i < 46; i++) {
      const q = (s - LANDS - 0.25 * hash(seed + i * 6)) / (0.55 + 0.45 * hash(seed + i * 2));
      if (q <= 0 || q >= 1) continue;
      g.fillStyle = ink(q < 0.2 ? 5 : q < 0.45 ? 4 : q < 0.75 ? 3 : 2);
      const z = q < 0.5 && i % 3 === 0 ? 3 : i % 2 ? 2 : 1;
      g.fillRect(Math.round((hash(seed + i * 8.1) - 0.5) * (60 + 70 * q)), Math.round(14 - (60 + 80 * hash(seed + i * 3)) * q * (2 - q)), z, z);
    }
  // Sparks go on rising out of it.
  const calm = s < 2 ? 1 : 0.45;
  for (let i = 0; i < 26 * calm; i++) {
    const q = ((s + hungFor()) * (0.55 + 0.3 * hash(seed + i)) + hash(seed + i * 4.4)) % 1;
    if (s < 0.3 && q > s * 3) continue;
    g.fillStyle = ink(q < 0.25 ? 5 : q < 0.5 ? 4 : q < 0.8 ? 3 : 2);
    const z = q < 0.4 && i % 3 === 0 ? 2 : 1;
    g.fillRect(Math.round((hash(seed + i * 8.1) - 0.5) * 1.5 * HOLE.rx + 4 * Math.sin(q * 7 + i)), Math.round(8 - (70 + 70 * hash(seed + i * 2)) * q), z, z);
  }
}

// --- on the floor -------------------------------------------------------------------------------

function scorch(g: Ctx, b: Burst, age: number, ratio: number): void {
  const R = BRAND_R * ratio;
  g.globalAlpha = 0.62 * clamp01((SCORCH_SEC - age) / 1.4);
  disc(g, 0, 0, R * 0.62, R * 0.62 * MARK_DEPTH, "#0d080a");
  for (let i = 0; i < 16; i++) {
    const a = (TAU * (i + hash(b.seed + i))) / 16;
    const far = R * (0.6 + 0.34 * hash(b.seed + i * 3));
    g.fillStyle = "#0d080a";
    pixelLine(g, [[Math.cos(a) * R * 0.5, Math.sin(a) * R * 0.5 * MARK_DEPTH], [Math.cos(a) * far, Math.sin(a) * far * MARK_DEPTH]], 3);
  }
  // It glows at the edges for a while.
  if (age < 1.8) {
    g.globalAlpha = 1;
    for (let i = 0; i < 40; i++) {
      if (hash(b.seed + i * 2.9) < age / 1.8) continue;
      const a = TAU * hash(b.seed + i * 5.3);
      const d = R * (0.35 + 0.35 * hash(b.seed + i));
      g.fillStyle = ink(age < 0.6 ? 4 : age < 1.2 ? 3 : 2);
      g.fillRect(Math.round(Math.cos(a) * d), Math.round(Math.sin(a) * d * MARK_DEPTH), 2, 1);
    }
  }
  g.globalAlpha = 1;
}

/** `pit`: his hole is part of a bigger one by now (engine/RiftFx). */
export function drawDemonGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number, pit: boolean): void {
  for (const b of bursts) inSpritePixels(ctx, k, b.pos.x, b.pos.y + FEET, (g) => scorch(g, b, now - b.at, ratio));
  for (const u of units) {
    if (u.defId === "demon_king" && u.state === "dead" && !pit) inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => hole(g, kingDownFor(u, now), falling?.seed ?? 0));
    if (u.state === "dead") continue;
    // Its shadow: on whoever it is about to dive at, then under both of them.
    if (u.bossMove?.id === "carry_off" && !u.bossMove.over) {
      const mv = u.bossMove;
      const prey = units.find((o) => o.uid === mv.wants);
      const on = mv.t < DIVES && prey ? prey.pos : flying(u, frac);
      const q = clamp01((mv.t + frac) / DIVES);
      const held = mv.caughtAt !== undefined;
      inSpritePixels(ctx, k, on.x, on.y + FEET, (g) => {
        const [rx, ry] = held ? [30, 9] : [14 + 22 * q, 4 + 7 * q];
        // Two wings and a body.
        g.globalAlpha = held ? 0.42 : 0.2 + 0.34 * q;
        disc(g, 0, 0, rx * 0.36, ry, "#070507");
        for (const s of [-1, 1]) disc(g, s * rx * 0.72, -ry * 0.3, rx * 0.5, ry * 0.55, "#070507");
        g.globalAlpha = 1;
        if (mv.t < DIVES && Math.floor(mv.t / 4) % 2) disc(g, 0, 0, 20, 8, "#e4502e", 0.88);
      });
    }
    if (u.turned) {
      // It stands in a ring of his: dark, with the red creeping round in it.
      inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
        g.globalAlpha = 0.5;
        disc(g, 0, 0, 19, 8, "#2a0608");
        g.globalAlpha = 1;
        disc(g, 0, 0, 20, 8.5, "#8c1418", 0.9);
        for (let i = 0; i < 3; i++) {
          const a = now * 2.6 + (TAU * i) / 3;
          for (let j = 0; j < 5; j++) {
            g.fillStyle = j ? "#e02a24" : "#ff8a6a";
            g.fillRect(Math.round(Math.cos(a - j * 0.13) * 20), Math.round(Math.sin(a - j * 0.13) * 8.5), 2, 1);
          }
        }
      });
    }
  }
}

// --- over everybody ----------------------------------------------------------------------------

/** From `a` to `b` on the field, as px of a sprite round `a`'s feet. */
const offTo = (a: Vec2, b: Vec2, ratio: number): Vec2 => ({ x: (b.x - a.x) * ratio, y: (b.y - a.y) * ratio });

/** Dark breath: it winds its way from his mouth to an ear. */
function breath(g: Ctx, from: Vec2, to: Vec2, p: number, t: number, seed: number): void {
  const n = 46;
  const d = Math.hypot(to.x - from.x, to.y - from.y) || 1;
  const [nx, ny] = [-(to.y - from.y) / d, (to.x - from.x) / d];
  for (let i = 0; i < n; i++) {
    const s = i / n;
    // Its head is `p` of the way there, its tail lets go of him at the end.
    if (s > p || s < p - 0.62) continue;
    const near = (s - (p - 0.62)) / 0.62;
    for (const w of [0, 1, 2]) {
      const sway = Math.sin(s * 11 + w * 2.1 - t * 9) * (3 + 5 * Math.sin(Math.PI * s)) + (hash(seed + i * 3 + w) - 0.5) * 3;
      const x = from.x + (to.x - from.x) * s + nx * sway;
      const y = from.y + (to.y - from.y) * s + ny * sway - 10 * Math.sin(Math.PI * s);
      const z = near > 0.75 ? 3 : near > 0.35 ? 2 : 1;
      g.fillStyle = w === 0 ? "#12060a" : w === 1 ? (near > 0.5 ? "#8c1418" : "#4a0c12") : near > 0.8 ? "#ff5a3c" : "#2a080e";
      g.fillRect(Math.round(x), Math.round(y), z, z);
    }
  }
}

export function drawDemonOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number, topOf: (u: Unit) => number, pit: boolean): void {
  const at = (u: Unit): Vec2 => ({ x: u.pos.x, y: u.pos.y + FEET });
  /** Over its head, in sprite px from its feet. */
  const over = (u: Unit): number => (topOf(u) - u.pos.y - FEET) * ratio;
  for (const u of units) {
    if (u.defId === "demon_king") {
      if (u.state === "dead") {
        if (!pit) inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => holeOver(g, kingDownFor(u, now), falling?.seed ?? 0));
        continue;
      }
      const mv = u.bossMove;
      const prey = mv && units.find((o) => o.uid === mv.wants);
      if (mv && prey && (mv.id === "whisper" || mv.id === "brand")) {
        const t = mv.t + frac;
        const to = offTo(at(u), at(prey), ratio);
        inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
          if (mv.id === "whisper") {
            const p = clamp01((t - 5) / (WHISPERS - 5)) + 0.62 * clamp01((t - WHISPERS) / 6);
            const [x, y] = KING_MOUTH[facing(mv)];
            if (p > 0) breath(g, { x, y }, { x: to.x, y: to.y - 40 }, p, now, 3);
          } else if (t >= BRANDS && t < BRANDS + 5) {
            // Out of his fist, in an arc, on to it.
            const p = (t - BRANDS) / 5;
            const [x, y] = KING_HAND[facing(mv)];
            const spot = (q: number): Vec2 => ({ x: x + (to.x - x) * q, y: y + (to.y + over(prey) - 8 - y) * q - 34 * 4 * q * (1 - q) });
            for (let j = 9; j > 0; j--) {
              const { x: tx, y: ty } = spot(Math.max(0, p - j * 0.035));
              const z = j < 3 ? 4 : j < 6 ? 3 : 2;
              g.fillStyle = ink(j < 3 ? 4 : j < 6 ? 3 : 2);
              g.fillRect(Math.round(tx - z / 2), Math.round(ty - z / 2), z, z);
            }
            const now2 = spot(p);
            sign(g, now2.x, now2.y, now, 1);
          }
        });
      }
      const b = u.demon?.brand;
      const e = b && units.find((o) => o.uid === b.uid);
      if (b && e && !(mv?.id === "brand" && mv.t < BRANDS + 5)) {
        const left = 1 - (b.t + frac) / BRAND_BURNS;
        const beat = left < 0.3 ? Math.floor(now * 9) % 2 : 0;
        inSpritePixels(ctx, k, e.pos.x, e.pos.y + FEET, (g) => {
          // It burns on whoever wears it, more and more.
          tongues(g, 0, -10, 24, 34, Math.round(7 + 9 * (1 - left)), now, 5);
          sign(g, 0, over(e) - 9 - beat, now, beat ? 1 : 1 - left, left);
        });
      }
    }
    if (u.turned && u.state !== "dead") {
      const left = 1 - (u.turned.t + frac) / u.turned.ticks;
      inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
        // Black smoke with red in it off its shoulders.
        for (let i = 0; i < 12; i++) {
          const s = (now * (0.7 + 0.3 * hash(i)) + hash(i * 3.3)) % 1;
          const x = (hash(i * 7 + Math.floor(now * 0.8 + hash(i * 3.3))) - 0.5) * 26 + 3 * Math.sin(s * 5 + i);
          const z = s < 0.6 ? 2 : 1;
          g.fillStyle = i % 3 === 0 ? "#e02a24" : i % 3 === 1 ? "#5a0f14" : "#1a080c";
          g.fillRect(Math.round(x), Math.round(-26 - 34 * s), z, z);
        }
        eye(g, 0, over(u) - 8, left, now);
      });
    }
  }
  for (const b of bursts) {
    const age = now - b.at;
    if (age > BURST_SEC) continue;
    inSpritePixels(ctx, k, b.pos.x, b.pos.y + FEET, (g) => blast(g, age / BURST_SEC, BRAND_R * ratio, b.seed));
  }
}

const EYE = ["..#####..", ".#ooooo#.", "#oo*O*oo#", ".#ooooo#.", "..#####.."];
/** A red eye over somebody's head that slowly shuts: so long it still has to go. */
function eye(g: Ctx, x: number, y: number, left: number, now: number): void {
  const [x0, y0] = [Math.round(x) - 4, Math.round(y) - 2];
  const shut = left < 0.12 ? 2 : left < 0.4 ? 1 : 0;
  const beat = Math.floor(now * 5) % 2;
  EYE.forEach((row, j) => {
    [...row].forEach((q, i) => {
      if (q === ".") return;
      const lid = q !== "#" && (j <= shut || (shut === 2 && j !== 2));
      g.fillStyle = q === "#" ? "#14060a" : lid ? "#4a0c12" : q === "O" ? "#fff0d8" : q === "*" ? "#ffb08a" : beat ? "#ff4a30" : "#d0241c";
      g.fillRect(x0 + i, y0 + j, 1, 1);
    });
  });
}

/** It goes off: a ring of fire runs out along the floor, a pillar stands up in the middle. */
function blast(g: Ctx, p: number, R: number, seed: number): void {
  const far = R * (1 - (1 - p) ** 3);
  const n = 64;
  for (let i = 0; i < n; i++) {
    const a = (TAU * (i + hash(seed + i))) / n;
    const d = far * (0.8 + 0.24 * hash(seed + i * 3));
    const w = (9 - 8 * p) * (0.5 + 0.7 * hash(seed + i * 5));
    const high = 14 * Math.sin(Math.PI * Math.min(1, p * 1.2)) * hash(seed + i * 7);
    if (w < 0.8) continue;
    disc(g, Math.cos(a) * d, Math.sin(a) * d * MARK_DEPTH - high, w, w * 0.8, ink(p < 0.2 ? 5 - (i % 2) : p < 0.45 ? 4 - (i % 2) : p < 0.7 ? 3 - (i % 2) : i % 3 ? 1 : 0));
  }
  if (p < 0.6) {
    const q = p / 0.6;
    for (let i = 0; i < 22; i++) {
      const up = (18 + 62 * hash(seed + i * 2)) * Math.sin(Math.PI * Math.min(1, q + 0.1));
      const w = 9 * (1 - q) * (0.5 + hash(seed + i));
      if (w < 0.8) continue;
      disc(g, (hash(seed + i * 9) - 0.5) * 26 * (1 - 0.4 * q), -up, w, w, ink(q < 0.3 ? 5 : q < 0.55 ? 4 : q < 0.8 ? 3 : 2));
    }
  }
}
