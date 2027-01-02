// ============================================================================
// SheepFx — the puff of smoke when Polymorph turns somebody into a sheep, and
// again when the spell runs out. Presentation only: it reads snapshots, like
// MotionFx and SpellFx, and nothing here feeds the sim.
//
// The spell takes hold on one tick, but a picture that simply changes looks
// like a mistake. So the smoke comes first, and the body changes inside it a
// moment later, at its thickest: ask `isSheep`, not the unit's effects, for
// what to draw.
// ============================================================================

import { bigness } from "@/assets/bodies";
import { getUnitDef } from "@/data/units";
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { isPolymorphed } from "@/engine/StatusEffectSystem";
import { around, type Area } from "@/engine/PixelPass";

type Ctx = CanvasRenderingContext2D;

export const PUFF_SEC = 0.85;
/** The smoke is thickest now (and it is when the sound pops). */
export const SWAP_SEC = 0.14;
const BLOBS = 22;
const CORE = 6;
/** The smoke from its shade to its light. (Tones PixelPass leaves as they are;
 *  it rounds others, and a pale violet comes out pink.) */
const SMOKE: readonly string[] = ["#555571", "#71718e", "#8e8eaa", "#c6c6c6", "#e3e3e3"];
/** …and out of something that has burst: soot. */
export const SOOT: readonly string[] = ["#1c1c1c", "#393939", "#4b4b55", "#555571", "#71717c"];

interface Turn {
  sheep: boolean;
  at: number;
}
const turns = new Map<string, Turn>();
let clock = 0;
let lastTick = -1;

export function resetSheep(): void {
  turns.clear();
  lastTick = -1;
}

/** Call once per frame, before drawing. */
export function observeSheep(snap: BattleSnapshot, now: number): void {
  // A new match, or back from another screen: whoever is a sheep simply is one.
  if (snap.tick < lastTick || now - clock > 1) resetSheep();
  lastTick = snap.tick;
  clock = now;
  const here = new Set<string>();
  for (const u of snap.units) {
    here.add(u.uid);
    const sheep = isPolymorphed(u);
    const t = turns.get(u.uid);
    if (!t) turns.set(u.uid, { sheep, at: -Infinity });
    else if (t.sheep !== sheep) turns.set(u.uid, { sheep, at: now });
  }
  for (const uid of turns.keys()) if (!here.has(uid)) turns.delete(uid);
}

/** Is it drawn as a sheep this very moment? */
export function isSheep(uid: string): boolean {
  const t = turns.get(uid);
  return !!t && t.sheep === clock - t.at >= SWAP_SEC;
}

/** Where its smoke is, or null when there is none. */
export function puffArea(u: Unit): Area | null {
  const t = turns.get(u.uid);
  if (!t || clock - t.at >= PUFF_SEC) return null;
  return cloudArea(u.pos, sizeOf(u));
}
export const cloudArea = (at: Vec2, size: number): Area => around(null, at.x, at.y, 58 * size, 68 * size, 50 * size);
/** Enough to hide an Ogre; more for whoever is drawn larger. */
export const CLOUD = 1.12;
const sizeOf = (u: Unit) => CLOUD * bigness(u);

const rnd = (i: number) => {
  const x = Math.sin(i * 127.1 + 3.7) * 43758.5453;
  return x - Math.floor(x);
};

export function drawPuff(ctx: Ctx, u: Unit): void {
  const t = turns.get(u.uid);
  if (t) drawCloud(ctx, u.pos, sizeOf(u), clock - t.at);
}
/** The smoke itself, so many seconds old: one cloud that bursts open, then rises and falls apart. */
export function drawCloud(ctx: Ctx, at: Vec2, size: number, age: number, tones = SMOKE): void {
  const s = age / PUFF_SEC;
  if (s >= 1) return;
  const open = 1 - (1 - Math.min(1, s * 1.7)) ** 3;
  const thin = Math.max(0, (s - 0.34) / 0.66);
  const balls: [number, number, number][] = [];
  for (let i = 0; i < BLOBS; i++) {
    const core = i < CORE;
    const a = ((i + 0.7 * rnd(i)) / (core ? CORE : BLOBS - CORE)) * Math.PI * 2;
    const far = (core ? 10 : 25) * (0.4 + 0.6 * open + 0.25 * thin) * (0.72 + 0.5 * rnd(i + 20));
    const r = (core ? 12 + 4 * rnd(i + 60) : 5 + 9 * rnd(i + 60)) * (0.55 + 0.45 * Math.min(1, s / 0.1));
    // The middle goes first, and each one in its own time.
    const left = 1 - thin ** 1.4 * (core ? 1.5 : 0.75 + 0.5 * rnd(i + 40));
    if (r * left < 0.8) continue;
    const up = 26 * s * (0.3 + rnd(i + 80));
    balls.push([at.x + Math.cos(a) * far * size, at.y + (Math.sin(a) * far * 0.9 - up) * size, r * left * size]);
  }
  // Layer over layer, each a little smaller and nearer the light, so that it is
  // one cloud with folds in it and not a heap of balls.
  ctx.save();
  ctx.globalAlpha = 1 - thin ** 1.5;
  tones.forEach((color, layer) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    for (const [x, y, r] of balls) {
      const k = 1 - 0.17 * layer;
      const [cx, cy] = [x - r * 0.13 * layer, y - r * 0.2 * layer];
      ctx.moveTo(cx + r * k, cy);
      ctx.arc(cx, cy, r * k, 0, Math.PI * 2);
    }
    ctx.fill();
  });
  ctx.restore();
}
