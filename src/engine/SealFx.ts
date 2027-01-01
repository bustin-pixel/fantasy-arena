// ============================================================================
// SealFx — what lies under a boss (meta/seals). When he is down and gone, a round stone shows
// in the floor where he fell: its lines light up, it splits in two, and its light flies to
// whoever carries the lamp (nobody does yet when the first of them breaks). The Bandit King has sold his: there the lines run out and find
// nothing. The broken stone stays where it is. The ninth lies under nobody: it falls out of the
// hand of whoever bought it, glints, and is in the hero's before anybody bends down.
//
// Presentation only: it reads snapshots. Whether it happens at all is the quest's business.
// ============================================================================
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import type { SfxKey } from "@/audio/sfx";
import { clamp01, dust, ease, picture, type Ctx } from "@/engine/EntrancePixels";
import { inSpritePixels } from "@/engine/PixelPass";
import { deadFor, keepsLying } from "@/engine/MotionFx";
import { FIELD_WIDTH } from "@/utils/constants";

/** A seal at stake in this room: whose it is, and who breaks it. */
export interface Seal {
  /** The boss it lies under. */
  boss: string;
  /** Its picture: `seal_<sign>`, null where there is none any more, or `NINTH_SIGN`. */
  sign: string | null;
  /** Null: nobody carries the lamp yet. It breaks, and its light goes nowhere. */
  hero: string | null;
}
/** The one that is no stone in the floor. */
export const NINTH_SIGN = "ninth";
/** The same, from the moment (on the clock) it shows. */
export interface SealShow extends Seal {
  from: number | null;
}

const FEET = 26;
/** Its pictures, how long each stands (s). The last one stays. */
const LASTS = [0.1, 0.1, 0.1, 0.1, 0.1, 0.55, 0.1, 0.3, 0.09, 0.09, 0.4, 0.09, 0.09, 0.09, 0.15];
const NONE_LASTS = [0.1, 0.1, 0.1, 0.12, 0.34, 0.4, 0.14];
const upTo = (n: number, lasts = LASTS) => lasts.slice(0, n).reduce((a, b) => a + b, 0);
const CRACKS = upTo(6);
const SPLITS = upTo(8);
const LEAVES = upTo(10);
const FLIES = 0.85;
const SINKS = 0.64;
/** The ninth: it falls, lies there, catches the light, and goes. */
const DROPS = 0.55;
const GLINTS = 1.35;
const GOES = 2.7;
/** What is to be heard when, in seconds from the first there is to see of it. */
export const sealBeats = (sign: string | null, flies = true): readonly (readonly [sec: number, sound: SfxKey])[] =>
  sign && !flies ? [[0, "sealRise"], [CRACKS, "sealCrack"], [SPLITS, "sealBreak"]]
  : sign === NINTH_SIGN ? [[DROPS - 0.08, "stoneToss"], [GLINTS, "sealRise"], [GOES, "leap"], [GOES + FLIES, "sealLight"]]
  : sign ? [[0, "sealRise"], [CRACKS, "sealCrack"], [SPLITS, "sealBreak"], [LEAVES + FLIES, "sealLight"]]
  : [[0, "sealRise"]];
/** How long all of it takes. */
export const sealSec = (sign: string | null, flies = true): number => (sign && !flies ? LEAVES + 1.1 : sign === NINTH_SIGN ? GOES + FLIES + SINKS + 0.35 : sign ? LEAVES + FLIES + SINKS + 0.35 : upTo(NONE_LASTS.length, NONE_LASTS) + 0.5);
/** He has to be gone first (engine/MotionFx fades him out); the ninth falls as he does. */
const HE_IS_GONE = 3.55;
const HE_LETS_GO = 0.75;

/** Whoever it was under: the last of them to fall. */
const under = (units: readonly Unit[], boss: string, now: number): Unit | null =>
  units.filter((u) => u.defId === boss && u.state === "dead" && u.team === "enemy")
    .sort((a, b) => deadFor(a, now) - deadFor(b, now))[0] ?? null;

/** How long until it may show, in seconds; null without anybody to lie under. */
export function sealIn(units: readonly Unit[], { boss, sign }: Seal, now: number): number | null {
  const he = under(units, boss, now);
  if (!he) return null;
  return sign === NINTH_SIGN ? Math.max(0, HE_LETS_GO - deadFor(he, now)) : Math.max(0.5, HE_IS_GONE - deadFor(he, now));
}

let lies: { from: number; at: Vec2; hand: Vec2 } | null = null;
let to: Vec2 | null = null;

/** Every frame, before anything is drawn. */
export function observeSeal(snap: BattleSnapshot, seal: SealShow | null | undefined, now: number, ratio: number): void {
  // Whoever has the lamp stays where they fall: the light still has to find them.
  keepsLying(seal ? seal.hero : null);
  if (!seal || seal.from === null) {
    lies = to = null;
    return;
  }
  if (lies?.from !== seal.from) {
    const he = under(snap.units, seal.boss, now);
    if (!he) return;
    const half = 82 / ratio;
    const at = { x: Math.min(FIELD_WIDTH - half, Math.max(half, he.pos.x)), y: Math.max(150, he.pos.y + FEET - 6 / ratio) };
    // (The ninth beside him, where nobody stands on it.)
    if (seal.sign === NINTH_SIGN) {
      const free = (p: Vec2): number => Math.min(...snap.units.filter((u) => u.state !== "dead").map((u) => Math.hypot(u.pos.x - p.x, (u.pos.y + FEET - 14 - p.y) * 1.3)), 90);
      Object.assign(at, [[70, 10], [-70, 10], [52, 44], [-52, 44], [0, 58], [52, -34], [-52, -34]].map(([x, y]) => ({ x: at.x + x / ratio, y: at.y + y / ratio })).reduce((a, b) => (free(b) > free(a) ? b : a)));
    }
    lies = { from: seal.from, at, hand: { x: he.pos.x, y: he.pos.y + FEET - 58 / ratio } };
  }
  const hero = snap.units.find((u) => u.defId === seal.hero && u.team === "player" && !u.spawnedBy);
  if (hero) to = { x: hero.pos.x, y: hero.pos.y + FEET };
}

const frameAt = (t: number, lasts: readonly number[]): number => {
  let f = 0;
  for (let at = 0; f < lasts.length && t >= (at += lasts[f]); f++);
  return f;
};
const show = (g: Ctx, name: string, f: number, w: number, h: number, ax: number, ay: number): void => {
  const img = picture(name);
  if (img) g.drawImage(img, f * w, 0, w, h, -ax, -ay, w, h);
};

/** The stone itself: under everybody's feet. */
export function drawSealGround(ctx: Ctx, k: number, seal: SealShow | null | undefined, now: number): void {
  if (!seal || !lies) return;
  const t = now - lies.from;
  if (t < 0) return;
  if (seal.sign === NINTH_SIGN) {
    if (t >= DROPS && t < GOES) inSpritePixels(ctx, k, lies.at.x, lies.at.y, (g) => {
      show(g, "seal_ninth", t < GLINTS ? 0 : Math.min(7, 1 + Math.floor((t - GLINTS) / 0.09)) % 7, 32, 24, 16, 16);
      dust(g, t * 1000, { at: DROPS * 1000, x: 0, y: 2, n: 5, r: 18, life: 420, color: [110, 108, 122], seed: 7 });
    });
    return;
  }
  const f = frameAt(t, seal.sign ? LASTS : NONE_LASTS);
  inSpritePixels(ctx, k, lies.at.x, lies.at.y, (g) => {
    show(g, seal.sign ? `seal_${seal.sign}` : "seal_den", f, 160, 72, 80, 36);
    if (!seal.sign) return;
    // Stone dust, as it goes and as its halves settle.
    dust(g, t * 1000, { at: CRACKS * 1000, x: 0, y: 2, n: 5, r: 26, life: 460, color: [120, 112, 108], seed: 11 });
    dust(g, t * 1000, { at: SPLITS * 1000, x: 0, y: 4, n: 9, r: 58, life: 620, color: [120, 112, 108], seed: 23 });
  });
}

/** Its light: over everybody. */
export function drawSealLight(ctx: Ctx, k: number, seal: SealShow | null | undefined, now: number, ratio: number): void {
  if (!seal?.sign || !lies || !to) return;
  const ninth = seal.sign === NINTH_SIGN;
  const falls = now - lies.from;
  if (ninth && falls >= 0 && falls < DROPS) {
    // Out of his hand, over, and once more off the stones.
    const q = falls / DROPS;
    const hop = q < 0.68 ? 26 * Math.sin((q / 0.68) * Math.PI) : 9 * Math.sin(((q - 0.68) / 0.32) * Math.PI);
    const g = Math.min(1, q / 0.68);
    const p = { x: lies.hand.x + (lies.at.x - lies.hand.x) * q, y: lies.hand.y + (lies.at.y - lies.hand.y) * g * g - hop / ratio };
    inSpritePixels(ctx, k, p.x, p.y, (c) => show(c, "seal_fly", Math.floor(falls / 0.07) % 6, 24, 24, 12, 16));
    return;
  }
  const t = falls - (ninth ? GOES : LEAVES);
  if (t < 0 || t > FLIES + SINKS) return;
  const from = { x: lies.at.x, y: lies.at.y - 6 / ratio };
  const heart = { x: to.x, y: to.y - 26 / ratio };
  if (t >= FLIES) {
    inSpritePixels(ctx, k, to.x, to.y, (g) => show(g, "seal_in", Math.min(7, Math.floor((t - FLIES) / 0.08)), 64, 80, 32, 72));
    return;
  }
  // Up over the stone first, then down to them, faster and faster.
  const over = { x: from.x + (heart.x - from.x) * 0.25, y: Math.min(from.y, heart.y) - 74 };
  const at = (q: number): Vec2 => {
    const p = q < 0.5 ? ease(q) : q + (ease(q) - q) * (1 - (q - 0.5) * 2);
    const r = 1 - p;
    return { x: r * r * from.x + 2 * r * p * over.x + p * p * heart.x, y: r * r * from.y + 2 * r * p * over.y + p * p * heart.y };
  };
  const q = clamp01(t / FLIES);
  for (let i = 7; i > 0; i--) {
    const back = q - i * 0.035;
    if (back <= 0) continue;
    const p = at(back);
    const n = i < 3 ? 3 : i < 5 ? 2 : 1;
    inSpritePixels(ctx, k, p.x, p.y, (g) => {
      g.fillStyle = i < 3 ? "#ffe9a8" : i < 5 ? "#e8b04c" : "#a8702c";
      g.fillRect(-(n >> 1), -(n >> 1), n, n);
    });
  }
  const here = at(q);
  inSpritePixels(ctx, k, here.x, here.y, (g) => show(g, ninth ? "seal_fly" : "seal_light", Math.floor(t / 0.08) % (ninth ? 6 : 4), 24, 24, 12, 12));
}
