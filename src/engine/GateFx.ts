// ============================================================================
// The Warlock's two great moves (kits/warlock).
//
//   Call of the Rift   as he casts, a rift burns itself into the floor between him and the foe; when he
//               is done one kind of the last dungeon's demons comes up out of it, each its own way, and
//               it burns shut again. They look at the foe from the first moment (kits/calledBeats) and
//               never turn round: every way up is drawn from all eight sides
//   Dark Pact   one of his imps goes up in flames, and what is left of it flies to him
//
// In whole sprite pixels. Presentation only: it goes by the simulation's clock.
// ============================================================================
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { getPixelFrame } from "@/assets/imageSprites";
import { demonOf } from "@/data/units";
import { clamp01, css, grit, hash, picture, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { noise, RED_FIRE } from "@/engine/FireRing";
import { climbTicks, isAhead, RIFT_X as RX, RIFT_Y as RY } from "@/engine/kits/calledBeats";
import { inSpritePixels } from "@/engine/PixelPass";
import { SEC_PER_TICK } from "@/utils/constants";

const FEET = 26;
const easeOut = (p: number): number => 1 - (1 - p) * (1 - p);
const [OPENS_SEC, SHUTS_SEC] = [0.9, 0.4];
const LICK_MS = 75;

interface Gate {
  /** Its middle (where somebody would have his feet in it). */
  at: Vec2;
  /** How far open, 0..1; and whether it is to stay so. */
  open: number;
  held: boolean;
  /** The brute's own hole is broken into it: it shuts under that, not across it. */
  under?: boolean;
}
/** By the Warlock whose it is. */
const gates = new Map<string, Gate>();
/** The holes the brutes made, and since when they close (0: he is not out yet). */
const holes = new Map<string, { at: Vec2; dir: number; since: number }>();
let last = -Infinity;

/** Once a frame, before anything is drawn. */
export function observeGates(snap: BattleSnapshot, now: number): void {
  const dt = now - last;
  if (dt > 1 || dt < 0) [gates, holes].forEach((m) => m.clear());
  last = now;
  for (const g of gates.values()) g.held = false;
  for (const u of snap.units) {
    if (u.cameUp && u.climbs && u.state !== "dead" && climbedFor(u) >= 0 && demonOf(u.defId) === "pit_brute") holes.set(u.uid, { at: { ...u.pos }, dir: u.cameUp.looks, since: 0 });
    else if (holes.get(u.uid)?.since === 0) holes.get(u.uid)!.since = now;
    if (u.state === "dead") continue;
    if (u.raised?.gate && u.castTicks > 0 && snap.phase === "battle") {
      preloadClimb();
      const g = gates.get(u.uid) ?? { at: { ...u.raised.gate }, open: 0, held: true };
      gates.set(u.uid, g);
      g.held = true;
      g.at = { ...u.raised.gate };
      g.open = Math.max(g.open, clamp01(((u.castTicksMax - u.castTicks) * SEC_PER_TICK) / OPENS_SEC));
    } else if (u.climbs && u.spawnedBy) {
      const out = isOut(demonOf(u.defId), climbedFor(u));
      const g = gates.get(u.spawnedBy) ?? (out || !u.cameUp ? undefined : { at: { ...u.cameUp.rift }, open: 1, held: true });
      if (!g) continue; // (It has burnt shut.)
      gates.set(u.spawnedBy, g);
      if (demonOf(u.defId) === "pit_brute") g.under = true;
      // (Till the last of them is out.)
      if (!out) [g.held, g.open] = [true, 1];
    }
  }
  for (const [uid, h] of holes) if (h.since && now - h.since > (SETTLES.length * HOLE_MS) / 1000) holes.delete(uid);
  for (const [uid, g] of gates) {
    if (g.held) continue;
    g.open -= Math.max(0, dt === Infinity ? 0 : dt) / SHUTS_SEC;
    if (g.open <= 0) gates.delete(uid);
  }
}

/** A row of flames at height 0 of column `x`, `h` high. */
function flame(c: Ctx, x: number, y: number, h: number): void {
  for (let j = 0; j < h; j++) {
    const heat = 1 - j / h;
    c.fillStyle = css(RED_FIRE[heat > 0.86 ? 5 : heat > 0.62 ? 4 : heat > 0.36 ? 3 : heat > 0.16 ? 2 : 1]);
    c.fillRect(x, y - j, 1, 1);
  }
}
const licks = (x: number, step: number, seed: number): number => 0.62 * noise(x * 0.2 + seed, step * 0.5, 8) + 0.38 * noise(x * 0.55 + seed + 31, step, 8);

/** The hole, and the flames along its far rim. */
function hole(c: Ctx, open: number, step: number): void {
  const [rx, ry] = [RX * easeOut(open), RY * easeOut(open) ** 1.6];
  for (let y = -Math.ceil(ry) - 3; y <= ry + 4; y++) {
    for (let x = -Math.ceil(rx) - 6; x <= rx + 6; x++) {
      const e = Math.hypot(x / rx, y / ry);
      if (e < 0.9) {
        // Dark, with a slow whorl of embers in it.
        const whorl = Math.sin(2 * Math.atan2(y / ry, x / rx) - e * 7 + (step / 8) * TAU);
        c.fillStyle = css(RED_FIRE[e > 0.78 ? 2 : e > 0.6 && whorl > -0.1 ? 1 : whorl > 0.8 && e > 0.25 ? 1 : 0]);
      } else if (e < 1) c.fillStyle = css(RED_FIRE[4]);
      // Its light on the floor: patterned, not blended.
      else if (e < 1.32 && !((x + y) & 1) && (e < 1.16 || !(x & 3))) c.fillStyle = `rgba(${RED_FIRE[2].join(",")},0.5)`;
      else continue;
      c.fillRect(x, y, 1, 1);
    }
  }
}
function rim(c: Ctx, open: number, step: number, near: boolean): void {
  const [rx, ry] = [RX * easeOut(open), RY * easeOut(open) ** 1.6];
  for (let x = -Math.floor(rx); x <= rx; x++) {
    const y = Math.round(ry * Math.sqrt(Math.max(0, 1 - (x / rx) ** 2)));
    const tall = (near ? 9 : 17) * open;
    // (Low at the two ends, or it looks like a fence.)
    const h = Math.round((2 + tall * Math.max(0, licks(x, step, near ? 5 : 90) - 0.22) * 1.5) * (0.55 + 0.45 * Math.sqrt(1 - (x / rx) ** 2)));
    flame(c, x, near ? y : -y, h);
  }
}

/** What burns, for the list of everything that stands on the floor. */
export function gatesIn(ctx: Ctx, k: number, now: number): { y: number; draw: () => void }[] {
  const step = Math.floor((now * 1000) / LICK_MS) % 8;
  return [...gates.values()].flatMap((g) => {
    const put = (draw: (c: Ctx) => void) => () => inSpritePixels(ctx, k, g.at.x, g.at.y + FEET, draw);
    return [
      { y: g.at.y - RY, draw: put((c) => rim(c, g.open, step, false)) },
      ...(g.under && !g.held ? [] : [{ y: g.at.y + RY, draw: put((c) => rim(c, g.open, step, true)) }]),
    ];
  });
}
/** …and the hole itself, under everybody. */
export function drawGates(ctx: Ctx, k: number, now: number): void {
  const step = Math.floor((now * 1000) / LICK_MS) % 8;
  for (const g of gates.values())
    inSpritePixels(ctx, k, g.at.x, g.at.y + FEET, (c) => {
      hole(c, g.open, step);
      if (g.under && !g.held) rim(c, g.open, step, true);
    });
  for (const h of holes.values()) {
    const f = Math.min(SETTLES.length - 1, Math.floor(((now - h.since) * 1000) / HOLE_MS));
    if (h.since)
      inSpritePixels(ctx, k, h.at.x, h.at.y + FEET, (c) => {
        c.globalAlpha = SETTLES[f];
        shot(c, SHEETS.pit_brute, h.dir, HOLE + f, bruteFoot(h.dir), 0, 0);
      });
  }
}

// --- the climb ----------------------------------------------------------------------------------

type Clip = readonly (readonly [frame: number, ms: number])[];
const lasts = (clip: Clip): number => clip.reduce((n, [, d]) => n + d, 0);
const MS = SEC_PER_TICK * 1000;
/** Which picture of a clip it is, `ms` into it. */
function frameAt(clip: Clip, ms: number): number {
  for (const [f, d] of clip) if ((ms -= d) < 0) return f;
  return clip[clip.length - 1][0];
}
/** Their ways up, one picture each: a row for every way they may look (tools/blender-sprites/check/climbs.cjs). */
const SHEETS = { pit_brute: "climb_pit_brute", ash_crawler: "climb_ash_crawler", hellhound: "climb_hellhound", lost_soul: "climb_lost_soul", shield_bearer: "climb_shield_bearer", court_jester: "climb_court_jester" };
/** One of them, its feet on 0,0: `foot` rows are under those in the picture. */
function shot(c: Ctx, name: string, dir: number, f: number, foot: number, x: number, y: number): void {
  const img = picture(name);
  if (!img) return;
  const n = img.height / 8;
  c.drawImage(img, f * n, dir * n, n, n, x - n / 2, y - n + foot, n, n);
}

/** The brute from where both fists are out, and how long each picture stands. */
const HAULS: Clip = [[0, 110], [1, 150], [2, 210], [3, 190], [4, 180], [5, 160], [6, 140], [7, 130], [8, 110], [9, 90], [10, 70]];
/** From this one on it steps over the rim. */
const OUT = 6;
/** His own hole closes when he is out of it: these pictures, so long each, and it takes the floor's colour. */
const HOLE = 11;
const SETTLES = [1, 1, 1, 0.8, 0.45];
const HOLE_MS = 120;
/** With his back to us the hole is on our side of him, and he stands higher in his pictures. */
const bruteFoot = (dir: number): number => (dir > 2 && dir < 6 ? 22 : 16);

/** How the others come up: from so far down in the middle of the rift (`deep`, sprite px) till they are
 *  out of it (`out`, ms), and in one hop, or on their wings, over the rim on the foe's side (`there`). Seen
 *  as they stand, or in pictures of their own. */
interface Way {
  deep: number;
  out: number;
  there: number;
  hop: number;
  strip?: { name: string; clip: Clip; foot: number };
}
const WAYS: Readonly<Record<string, Way>> = {
  hellhound: { deep: 66, out: 380, there: 760, hop: 30, strip: { name: SHEETS.hellhound, clip: [[0, 130], [1, 130], [0, 130], [1, 130], [2, 140], [3, 140], [4, 200], [5, 1]], foot: 16 } },
  rift_imp: { deep: 52, out: 520, there: 900, hop: 10 },
  winged_fiend: { deep: 128, out: 640, there: 1050, hop: 22 },
  lost_soul: { deep: 56, out: 560, there: 900, hop: 8, strip: { name: SHEETS.lost_soul, clip: [[0, 200], [1, 180], [2, 160], [3, 130], [4, 130], [5, 130], [6, 1]], foot: 8 } },
  lava_spitter: { deep: 50, out: 640, there: 1000, hop: 18 },
  blood_priestess: { deep: 86, out: 720, there: 1120, hop: 3 },
  shield_bearer: { deep: 84, out: 620, there: 1000, hop: 10, strip: { name: SHEETS.shield_bearer, clip: [[0, 170], [1, 170], [0, 140], [1, 140], [2, 130], [3, 130], [4, 110], [5, 90], [6, 80], [7, 1]], foot: 12 } },
  blood_bat: { deep: 56, out: 460, there: 860, hop: 16 },
  // (He is spat out by a flame that stands in the middle of it.)
  court_jester: { deep: 0, out: 780, there: 1130, hop: 16, strip: { name: SHEETS.court_jester, clip: [[0, 90], [1, 80], [2, 80], [3, 100], [4, 170], [5, 80], [6, 90], [7, 110], [8, 110], [9, 150], [10, 90], [11, 1]], foot: 8 } },
};
/** It hauls itself over the rim on its hands. In the second half of its rows is what of it is under the floor. */
const CRAWLS: Clip = [[0, 170], [1, 190], [2, 120], [3, 110], [4, 110], [5, 100], [6, 90], [7, 90], [8, 90], [9, 90]];
const CRAWLS_ON = 800;
const UNDER = 10;
/** Where the edge lies in its pictures, from its feet, for each way it looks. */
const EDGE: readonly (readonly [x: number, y: number])[] = [[0, -14], [0, -14], [0, -12], [-1, -14], [1, -13], [1, -11], [1, -13], [2, -16]];
const UP_MS = 1200;
const standsAt = (who: string): number => (who === "pit_brute" ? lasts(HAULS) : UP_MS);
/** Out of the hole, so that it may burn shut. */
const isOut = (who: string, ms: number): boolean => (who === "pit_brute" ? frameAt(HAULS, ms) >= OUT : who === "ash_crawler" ? ms > CRAWLS_ON : ms > WAYS[who].out + 120);

/** So many ms since it began to climb; less than nothing: the others of its pack go first. */
const climbedFor = (u: Unit, frac = 0): number => (climbTicks(u.defId) - u.climbs! + frac) * MS;

/** Fetched before the fight begins, wherever a Warlock may call one of them. */
export const preloadClimb = (): void => {
  for (const name of Object.values(SHEETS)) picture(name);
};

/** In the hole, between its two rims, or on this side or the other of them: how far down the field it is, for
 *  the list of everything that stands there. Null: it does not climb. */
export function climbsAt(u: Unit, tickFrac: number): number | null {
  if (!u.climbs || !u.cameUp || u.state === "dead") return null;
  const who = demonOf(u.defId);
  const ms = climbedFor(u, tickFrac);
  const { y } = u.cameUp.rift;
  // (Beside one another in the hole, the nearer one is in front.)
  if (!isOut(who, ms)) return y + (u.pos.y - y) * 0.01;
  const way = WAYS[who];
  return way ? y + (u.pos.y - y) * clamp01((ms - way.out) / (way.there - way.out)) : u.pos.y;
}

/** What of it is in the hole is not seen behind its near rim (`x`, `y`: the middle of the hole); with
 *  `only`, nothing but what is inside it. */
function inTheHole(c: Ctx, x: number, y: number, only = false): void {
  c.beginPath();
  for (let i = -90; i <= 90; i++) {
    const e = i / RX;
    const deep = Math.abs(e) < 1 ? Math.round(RY * Math.sqrt(1 - e * e)) : 0;
    if (!only) c.rect(x + i, y - 300, 1, 300 + deep);
    else if (deep) c.rect(x + i, y - deep, 1, 2 * deep);
  }
  c.clip();
}
const EMBERS: Rgb[] = [[255, 196, 92], [245, 130, 31], [196, 66, 16]];

/** On its way out it is drawn from here. False: the pictures are not there yet, or it is out. `phase`: of the way it stands. */
export function drawClimb(ctx: Ctx, k: number, u: Unit, tickFrac: number, phase: number): boolean {
  const who = demonOf(u.defId);
  const ms = climbedFor(u, tickFrac);
  if (!u.cameUp || ms >= standsAt(who)) return false;
  if (ms < 0) return true;
  const { looks: dir, over, rift, side } = u.cameUp;
  const paint = (draw: (c: Ctx) => void): true => (inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, draw), true);
  if (who === "pit_brute") return !!picture(SHEETS.pit_brute) && paint((c) => shot(c, SHEETS.pit_brute, dir, frameAt(HAULS, ms), bruteFoot(dir), 0, 0));
  const one = k0(ctx) / k;
  const mid = { x: Math.round((rift.x - u.pos.x) * one), y: Math.round((rift.y - u.pos.y) * one) };
  const a = (over * Math.PI) / 4;
  if (who === "ash_crawler") {
    if (!picture(SHEETS.ash_crawler)) return false;
    // It lies on the edge at first, and then slides on to where it will be.
    const on = clamp01((ms - CRAWLS_ON) / 330);
    const b = a + Math.asin(side / RX);
    const [ex, ey] = EDGE[dir];
    const x = Math.round((mid.x + RX * Math.sin(b) - ex) * (1 - on));
    const y = Math.round((mid.y + RY * Math.cos(b) - ey) * (1 - on));
    const f = frameAt(CRAWLS, ms);
    return paint((c) => {
      if (on < 1) {
        c.save();
        inTheHole(c, mid.x, mid.y, true);
        shot(c, SHEETS.ash_crawler, dir, UNDER + f, 16, x, y);
        c.restore();
      }
      shot(c, SHEETS.ash_crawler, dir, f, 16, x, y);
    });
  }
  const way = WAYS[who];
  const p = clamp01(ms / way.out);
  const q = clamp01((ms - way.out) / (way.there - way.out));
  // Out of the middle of it, or right beside that.
  const from = { x: mid.x + Math.round(Math.cos(a) * side), y: mid.y - Math.round(Math.sin(a) * side * 0.35) };
  const x = Math.round(from.x * (1 - q));
  const y = Math.round(from.y * (1 - q) + way.deep * (1 - easeOut(p)) - way.hop * Math.sin(Math.PI * q));
  const still = way.strip ? null : getPixelFrame(who, dir, "idle", phase);
  if (way.strip ? !picture(way.strip.name) : !still) return false;
  return paint((c) => {
    c.save();
    if (p < 1) inTheHole(c, mid.x, mid.y);
    if (way.strip) shot(c, way.strip.name, dir, frameAt(way.strip.clip, ms), way.strip.foot, x, y);
    else if (still) c.drawImage(still.img, still.sx, 0, still.cell, still.high ?? still.cell, x - still.ax, y - still.ay, still.cell, still.high ?? still.cell);
    c.restore();
    c.translate(from.x, from.y);
    grit(c, ms, { at: 90, y: 0, n: 9, colors: EMBERS, vx: 46, vy: 120, seed: seedFor(u), spread: 12 });
  });
}
const seedFor = (u: Unit): number => Math.round(u.pos.x * 7 + u.pos.y);

/** Which way a called demon looks: on its way out as it came up, and still so as long as its foe is about
 *  there, though that may have moved on a little. Null: it goes by its foe, as all do. */
export function cameLooking(u: Unit, foe: Vec2 | undefined, looked: number | undefined): number | null {
  if (!u.cameUp) return null;
  const { looks } = u.cameUp;
  return u.climbs || (looked === looks && foe && isAhead(u.pos, looks, foe)) ? looks : null;
}

// --- the pact -----------------------------------------------------------------------------------

/** `s`: seconds since. The imp burns where it was; seven sparks of it fly to him, and light him up from below. */
export function drawPact(ctx: Ctx, k: number, from: Vec2, to: Vec2, s: number, now: number): void {
  const step = Math.floor((now * 1000) / LICK_MS) % 8;
  if (s < 0.5) {
    const q = s < 0.12 ? s / 0.12 : 1 - (s - 0.12) / 0.38;
    inSpritePixels(ctx, k, from.x, from.y + 14, (c) => {
      const wide = Math.round(3 + 9 * q);
      for (let x = -wide; x <= wide; x++) {
        const h = Math.round((6 + 34 * q) * (1 - (x / (wide + 1)) ** 2) * (0.45 + 0.75 * licks(x, step, 12)));
        flame(c, x, Math.round(2 * Math.sqrt(1 - (x / (wide + 1)) ** 2)), h);
      }
    });
  }
  const [dx, dy] = [((to.x - from.x) * k0(ctx)) / k, ((to.y - from.y) * k0(ctx)) / k];
  inSpritePixels(ctx, k, from.x, from.y, (c) => {
    for (let i = 0; i < 7; i++) {
      const p = (s - 0.1 - i * 0.035) / 0.42;
      if (p <= 0 || p >= 1) continue;
      // Each on a bow of its own, faster and faster.
      const bow = (i % 2 ? 1 : -1) * (6 + 4 * i);
      const at = (q: number): Vec2 => ({
        x: dx * q ** 1.7 + (hash(i) - 0.5) * 14 * (1 - q),
        y: dy * q ** 1.7 - Math.sin(Math.PI * q) * 14 + Math.sin(Math.PI * q) * bow * 0.5 - 6 * (1 - q),
      });
      for (let tail = 5; tail >= 0; tail--) {
        const o = at(Math.max(0, p - tail * 0.035));
        c.fillStyle = css(RED_FIRE[tail === 0 ? 5 : tail < 2 ? 4 : tail < 4 ? 3 : 2]);
        const z = tail < 3 ? 2 : 1;
        c.fillRect(Math.round(o.x), Math.round(o.y), z, z);
      }
    }
  });
  // Round him, from his feet up.
  const p = (s - 0.42) / 0.5;
  if (p <= 0 || p >= 1) return;
  inSpritePixels(ctx, k, to.x, to.y + FEET, (c) => {
    for (let i = 0; i < 22; i++) {
      const a = (i / 22) * TAU + p * 5;
      const up = 46 * easeOut(p) * (0.5 + 0.5 * hash(i * 3.3));
      const r = 15 * (1 - 0.35 * p);
      if (p > 0.55 + 0.45 * hash(i * 7.7)) continue;
      c.fillStyle = css(RED_FIRE[p < 0.35 ? 4 : p < 0.7 ? 3 : 2]);
      c.fillRect(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * 0.35 - up), 1, i % 3 ? 2 : 3);
    }
  });
}
/** Screen pixels to one of the field's. */
const k0 = (ctx: Ctx): number => ctx.getTransform().a;
