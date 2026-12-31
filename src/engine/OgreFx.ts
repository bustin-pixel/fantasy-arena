// ============================================================================
// The Ogre's two promoted moves (kits/ogre).
//   Wide Swing     — the air his club shoves round in front of him, from his right to his left.
//   Ground Breaker — he leaps, and where he comes down the floor breaks: a ring of slabs tips
//                    up and falls back, cracks run out as far as it reaches, stones and dust fly.
// Presentation only: it goes by the simulation's clock and never writes to it.
// ============================================================================
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { getMoveFrame } from "@/assets/imageSprites";
import { clamp01, hash } from "@/engine/EntrancePixels";
import { BREAK_R, LEAP_LANDS, LEAP_OVER } from "@/engine/kits/ogre";
import { inSpritePixels } from "@/engine/PixelPass";
import { LEAP_OFF } from "@/engine/StatusEffectSystem";
import { prefersReducedMotion } from "@/utils/motion";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
const FEET = 26;
const SLANT = 0.72;

/** Stone and dust, light to dark. */
const STONE = ["#d9cbb0", "#a99a80", "#776a56", "#4a4136", "#241e19"] as const;
/** The air behind the club. */
const AIR = ["#f1e8d4", "#cfc0a3", "#978872", "#5c5143"] as const;
const SWING_SEC = 0.3;
const BREAK_SEC = 1.7;
/** How high he goes (field units). */
const HIGH = 78;

interface Swing {
  uid: string;
  at: number;
  way: number;
}
interface Broken {
  at: number;
  x: number;
  y: number;
  seed: number;
}
let swings: Swing[] = [];
let broken: Broken[] = [];
const seen = new Set<string>();
let lastTick = -1;
let lastWall = -Infinity;

/** Once a frame, before anybody is drawn. */
export function observeOgres(snap: BattleSnapshot, now: number): void {
  if (snap.tick < lastTick || now - lastWall > 1) {
    [swings, broken] = [[], []];
    seen.clear();
  }
  [lastTick, lastWall] = [snap.tick, now];
  swings = swings.filter((s) => now - s.at < SWING_SEC);
  broken = broken.filter((b) => now - b.at < BREAK_SEC);
  for (const v of snap.vfx) {
    if ((v.look !== "wide_swing" && v.look !== "ground_breaker") || seen.has(v.id)) continue;
    seen.add(v.id);
    if (v.look === "wide_swing") swings.push({ uid: v.uid!, at: now, way: Math.atan2(v.to!.y - v.pos.y, v.to!.x - v.pos.x) });
    else broken.push({ at: now, x: v.pos.x, y: v.pos.y, seed: hash(v.pos.x * 1.3 + v.pos.y) * 91 });
  }
}

const leaping = (u: Unit): NonNullable<NonNullable<Unit["raised"]>["leap"]> | null => (u.state === "dead" ? null : u.raised?.leap ?? null);
/** How far through the air he is (0 before, 1 after). */
const aloft = (t: number): number => clamp01((t - LEAP_OFF) / (LEAP_LANDS - LEAP_OFF));

/** Where he is this moment, between two ticks. */
export function leapAt(u: Unit, frac: number): Vec2 | null {
  const l = leaping(u);
  if (!l || l.t < LEAP_OFF || l.t >= LEAP_LANDS) return null;
  const p = aloft(l.t + frac);
  return { x: l.from.x + (l.to.x - l.from.x) * p, y: l.from.y + (l.to.y - l.from.y) * p };
}
/** Whither he looks. */
export function leapLooks(u: Unit): Vec2 | null {
  const l = leaping(u);
  return l && (l.from.x !== l.to.x || l.from.y !== l.to.y) ? { x: l.to.x - l.from.x, y: l.to.y - l.from.y } : null;
}
/** The picture he leaps in and how high he is, or null; `art`: whose strips he is drawn from. A body that has none of its own strikes as it always does. */
export function leapOf(u: Unit, art: string, dir: number, frac: number): { clip: string; frame: number; lift: number } | null {
  const l = leaping(u);
  if (!l) return null;
  const p = aloft(l.t + (l.t >= LEAP_OFF ? frac : 0));
  const since = l.t - LEAP_LANDS;
  const frame = l.t < LEAP_OFF ? 1 : since >= 0 ? (since < 3 ? 5 : since < 7 ? 6 : 7) : p < 0.28 ? 2 : p < 0.66 ? 3 : 4;
  // Up fast, a moment at the top, and down faster than up.
  const lift = since >= 0 ? 0 : HIGH * Math.sin(Math.PI * Math.pow(p, 1.15));
  return getMoveFrame(art, dir, "leap", 0) ? { clip: "leap", frame, lift } : { clip: "attack", frame: Math.min(4, Math.max(0, frame - 1)), lift };
}

const dot = (g: Ctx, ink: string, x: number, y: number, w = 1, h = 1): void => {
  g.fillStyle = ink;
  g.fillRect(Math.round(x), Math.round(y), w, h);
};

/** On the floor, under everybody: what he broke. */
export function drawBroken(ctx: Ctx, k: number, now: number): void {
  for (const b of broken) {
    const age = now - b.at;
    const t = age / BREAK_SEC;
    const field = ctx.getTransform().a / k;
    inSpritePixels(ctx, k, b.x, b.y + FEET, (g) => {
      const far = BREAK_R * field * 0.92;
      const out = clamp01(age / 0.13);
      // Cracks, from under him to as far as it reaches; they close from their ends.
      for (let i = 0; i < 13; i++) {
        const way = ((i + 0.6 * hash(i * 3.1 + b.seed)) / 13) * TAU;
        const long = far * (0.6 + 0.4 * hash(i * 7.7 + b.seed)) * out;
        let bend = 0;
        for (let j = 6; j < long; j++) {
          if (j % 6 === 0) bend += (hash(i * 13.1 + j * 1.9 + b.seed) - 0.5) * 0.42;
          if (t > 0.5 && j > long * (2 - 2 * t)) break;
          const [x, y] = [Math.cos(way + bend) * j, Math.sin(way + bend) * j * SLANT];
          dot(g, STONE[4], x, y, j < long * 0.45 ? 2 : 1, j < long * 0.7 ? 2 : 1);
          if (j < long * 0.8) dot(g, STONE[2], x, y + (j < long * 0.7 ? 2 : 1));
        }
      }
      // Slabs in a ring: they tip up as the blow goes by under them, and drop back.
      for (let i = 0; i < 15; i++) {
        const way = ((i + 0.5 * hash(i * 5.7 + b.seed)) / 15) * TAU;
        const r = far * (0.36 + 0.52 * hash(i * 2.3 + b.seed));
        const p = clamp01((age - 0.02 - 0.14 * (r / far)) / 0.36);
        if (p <= 0 || p >= 1) continue;
        const up = Math.sin(Math.PI * Math.pow(p, 0.7));
        const w = 5 + Math.floor(5 * hash(i * 9.9 + b.seed));
        const [x, y] = [Math.cos(way) * r, Math.sin(way) * r * SLANT];
        const h = Math.round(2 + 6 * up);
        dot(g, STONE[4], x - w / 2 - 1, y - h - 1, w + 2, h + 3);
        dot(g, STONE[2], x - w / 2, y - h + 1, w, h);
        dot(g, STONE[1], x - w / 2, y - h, w, 2);
        dot(g, STONE[0], x - w / 2 + 1, y - h, Math.max(1, w - 4), 1);
      }
      // One ring of dust runs out over the floor.
      const q = clamp01(age / 0.42);
      if (q < 1) {
        const rx = 14 + (far * 1.04 - 14) * (1 - (1 - q) * (1 - q));
        const n = Math.ceil(rx * TAU * 0.6);
        for (let i = 0; i < n; i++) {
          const a = (i / n) * TAU;
          if (hash(Math.floor((a / TAU) * 40) + b.seed) < 0.15 + 0.6 * q) continue;
          const fat = q < 0.4 ? 3 : q < 0.75 ? 2 : 1;
          dot(g, STONE[q < 0.35 ? 0 : q < 0.7 ? 1 : 2], Math.cos(a) * rx, Math.sin(a) * rx * SLANT - fat, 2, fat);
        }
      }
    });
  }
}

/** Over everybody: the stones that fly. */
export function drawStones(ctx: Ctx, k: number, now: number): void {
  if (prefersReducedMotion()) return;
  for (const b of broken) {
    const s = (now - b.at) / 0.62;
    if (s >= 1) continue;
    inSpritePixels(ctx, k, b.x, b.y + FEET, (g) => {
      for (let i = 0; i < 20; i++) {
        const a = hash(i * 4.3 + b.seed) * TAU;
        const from = 14 + 22 * hash(i * 6.1 + b.seed);
        const fast = 30 + 40 * hash(i * 8.9 + b.seed);
        const x = Math.cos(a) * (from + fast * s);
        const y = Math.sin(a) * (from + fast * s) * SLANT - (46 + 62 * hash(i * 2.7 + b.seed)) * s * (1 - s) * 2;
        const big = i % 4 === 0 ? 4 : i % 2 ? 2 : 3;
        const w = s < 0.75 ? big : Math.max(1, big - 1);
        dot(g, STONE[4], x - 1, y - 1, w + 2, w + 2);
        dot(g, STONE[2], x, y, w, w);
        dot(g, STONE[i % 3 ? 1 : 0], x, y, w, Math.max(1, w - 2));
      }
    });
  }
}

/** Drawn twice: what is behind him before him, and the rest after. `wide`: how far his club goes, in sprite pixels. */
export function drawSwing(ctx: Ctx, k: number, u: Unit, front: boolean, wide: number, now: number): void {
  const s = swings.find((q) => q.uid === u.uid);
  if (!s || u.state === "dead") return;
  const p = clamp01((now - s.at) / SWING_SEC);
  inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
    // (His right hand: on a floor seen from above that is the way he looks and a quarter round.)
    const head = s.way + 1.75 - 3.5 * Math.min(1, p * 1.5);
    const long = 2.3 * (p < 0.66 ? 1 : (1 - p) * 3);
    for (const [lane, up, thick] of [[1, 15, 4], [0.86, 17, 3], [0.7, 14, 2]] as const) {
      const rx = wide * lane;
      const n = Math.ceil(rx * long * 1.2);
      for (const dark of [true, false]) {
        let [px, py] = [NaN, NaN];
        for (let i = n; i >= 0; i--) {
          const q = i / n;
          const a = head + q * long;
          if (a > s.way + 1.8 || Math.sin(a) > 0 !== front) continue;
          const [x, y] = [Math.round(Math.cos(a) * rx), Math.round(Math.sin(a) * rx * SLANT - (up * wide) / 58)];
          if ((x === px && y === py) || (q > 0.7 && (x + y) & 1)) continue;
          [px, py] = [x, y];
          const fat = q < 0.05 ? 1 : q < 0.4 ? thick : q < 0.7 ? Math.max(1, thick - 1) : 1;
          if (dark) {
            if (q < 0.6) dot(g, STONE[4], x, y - 1, 1, fat + 2);
          } else dot(g, AIR[Math.min(3, Math.floor(q * 4))], x, y, 1, fat);
        }
      }
    }
  });
}
/** He has got up again after so many ticks (for the sounds). */
export const LEAP_BEATS = { off: LEAP_OFF, lands: LEAP_LANDS, over: LEAP_OVER } as const;
