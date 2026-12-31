// ============================================================================
// The Orc's Execute (kits/orc): out of his axe grows another one of red light, twice as big.
// While he lifts it a ring closes round the feet of whom it is meant for; where it comes down
// the floor cracks, the cracks glow and go out, and splinters of light fly.
// Presentation only: it goes by the simulation's clock and never writes to it.
// ============================================================================
import type { BattleSnapshot, Unit } from "@/types";
import { getMoveFrame } from "@/assets/imageSprites";
import { clamp01, hash } from "@/engine/EntrancePixels";
import { AXE_TICKS } from "@/engine/kits/orc";
import { inSpritePixels } from "@/engine/PixelPass";
import { SEC_PER_TICK } from "@/utils/constants";
import { prefersReducedMotion } from "@/utils/motion";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
const FEET = 26;
const SLANT = 0.55;
/** The light of it, from its heart outwards. */
const LIGHT = ["#fff0dc", "#ffa07c", "#ee4a30", "#bd211b", "#7e1512", "#3a0808"] as const;
/** How long the floor glows, how long the splinters fly, how long the cut through the air is there (seconds). */
const CRACK_SEC = 1.1;
const SPLINTER_SEC = 0.5;
const CUT_SEC = 0.16;

interface Chop {
  uid: string;
  at: number;
  x: number;
  y: number;
  seed: number;
}
let chops: Chop[] = [];
let lifted: { u: Unit; p: number }[] = [];
/** Whose axe is down just now: it strikes the floor once, however long he is over it. */
const down = new Set<string>();
/** The fight is over and its clock stands still: his last stroke still runs out, by the clock on the wall. */
let over = false;
let wall = 0;
let lastTick = -1;
let lastWall = -Infinity;

const lifts = (u: Unit): boolean => u.state !== "dead" && u.raised?.casts === "execute" && u.castTicks > 0 && !!u.raised.axe;
/** 0 as he begins to lift it .. 1 as it comes down. */
const high = (u: Unit): number => clamp01(1 - u.castTicks / Math.max(1, u.castTicksMax));

/** Once a frame, before anybody is drawn. */
export function observeAxes(snap: BattleSnapshot, now: number): void {
  if (snap.tick < lastTick || now - lastWall > 1) {
    chops = [];
    down.clear();
  }
  [lastTick, lastWall, wall, over] = [snap.tick, now, now, snap.phase !== "battle"];
  chops = chops.filter((c) => now - c.at < CRACK_SEC);
  lifted = [];
  for (const u of snap.units) {
    if (lifts(u)) lifted.push({ u, p: high(u) });
    const axe = u.raised?.axe;
    if (!axe?.left || u.state === "dead") down.delete(u.uid);
    else if (!down.has(u.uid)) {
      down.add(u.uid);
      chops.push({ uid: u.uid, at: now - (AXE_TICKS - axe.left) * SEC_PER_TICK, x: axe.x, y: axe.y, seed: hash(snap.tick * 1.7 + axe.x) * 97 });
    }
  }
}

/** Where whoever is at it looks: to whom the axe is meant for. */
export const axeFalls = (u: Unit): { x: number; y: number } | null => (lifts(u) || (u.state !== "dead" && u.raised?.axe?.left) ? u.raised!.axe! : null);

/** The picture he is in, or null; `art`: whose strips he is drawn from. A body that has none of its own strikes as it always does. */
export function chopOf(u: Unit, art: string, dir: number): { clip: string; frame: number } | null {
  const up = lifts(u);
  const left = u.state === "dead" ? 0 : u.raised?.axe?.left ?? 0;
  if (!up && !left) return null;
  const own = !!getMoveFrame(art, dir, "execute", 0);
  const p = high(u);
  const last = over && !up ? chops.find((c) => c.uid === u.uid) : undefined;
  const since = over && !up ? (last ? (wall - last.at) / SEC_PER_TICK : AXE_TICKS) : AXE_TICKS - left;
  if (!up && since >= AXE_TICKS) return null;
  const frame = up ? (p < 0.25 ? 1 : p < 0.5 ? 2 : 3) : since < 3 ? 4 : since < 7 ? 5 : since < 10 ? 6 : 7;
  return own ? { clip: "execute", frame } : { clip: "attack", frame: up ? Math.min(frame, 2) : frame - 1 };
}

const dot = (g: Ctx, ink: string, x: number, y: number, w = 1, h = 1): void => {
  g.fillStyle = ink;
  g.fillRect(Math.round(x), Math.round(y), w, h);
};

/** On the floor, under everybody. */
export function drawAxeGround(ctx: Ctx, k: number, now: number): void {
  for (const { u, p } of lifted) {
    const at = u.raised!.axe!;
    inSpritePixels(ctx, k, at.x, at.y + FEET, (g) => {
      const rx = 34 - 14 * p;
      const n = Math.ceil(rx * TAU);
      const turn = prefersReducedMotion() ? 0 : p * 1.1;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * TAU;
        // (Four pieces, and the gaps between them close.)
        if (((a / TAU) * 4 + turn) % 1 < 0.34 * (1 - p)) continue;
        const [x, y] = [Math.cos(a) * rx, Math.sin(a) * rx * SLANT];
        dot(g, LIGHT[5], x, y + 2);
        dot(g, LIGHT[p > 0.66 ? 1 : p > 0.33 ? 2 : 3], x, y, 1, 2);
      }
    });
  }
  for (const c of chops) {
    const t = (now - c.at) / CRACK_SEC;
    inSpritePixels(ctx, k, c.x, c.y + FEET, (g) => {
      const grown = clamp01((now - c.at) / 0.09);
      const cool = Math.floor(clamp01((t - 0.12) / 0.88) * 4);
      for (let i = 0; i < 9; i++) {
        const way = ((i + 0.5 * hash(i * 3.1 + c.seed)) / 9) * TAU;
        const long = (15 + 19 * hash(i * 7.7 + c.seed)) * grown;
        let bend = 0;
        for (let j = 2; j < long; j++) {
          if (j % 5 === 0) bend += (hash(i * 13.1 + j * 1.9 + c.seed) - 0.5) * 0.5;
          // (They go out from their ends.)
          if (t > 0.45 && j > long * (1.45 - t)) break;
          const [x, y] = [Math.cos(way + bend) * j, Math.sin(way + bend) * j * SLANT];
          dot(g, LIGHT[5], x, y + 1, j < long * 0.5 ? 2 : 1);
          dot(g, LIGHT[Math.min(5, cool + (j < long * 0.35 ? 0 : j < long * 0.7 ? 1 : 2))], x, y, j < long * 0.4 ? 2 : 1);
        }
      }
    });
  }
}

/** Over everybody: sparks that run into the lifted axe, and what flies where it strikes. */
export function drawAxeOver(ctx: Ctx, k: number, now: number): void {
  const still = prefersReducedMotion();
  if (!still) for (const { u, p } of lifted) {
    inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
      for (let i = 0; i < 16; i++) {
        const life = now * 3.1 + hash(i * 5.3);
        const q = life % 1;
        const a = hash(i * 9.1 + Math.floor(life) * 3.7) * TAU;
        const r = 44 * (1 - q) + 9;
        dot(g, LIGHT[q > 0.7 ? 0 : q > 0.35 ? 1 : 2], Math.cos(a) * r, -62 - 22 * p + Math.sin(a) * r * 0.8, 1, q > 0.5 ? 2 : 1);
      }
    });
  }
  for (const c of chops) {
    const t = now - c.at;
    if (t > SPLINTER_SEC) continue;
    inSpritePixels(ctx, k, c.x, c.y + FEET, (g) => {
      if (t < CUT_SEC) {
        // The cut: straight down through whoever stands there, thin at its ends.
        const q = t / CUT_SEC;
        for (let y = -62; y <= 2; y++) {
          const w = Math.round(3.4 * Math.sin(((y + 63) / 66) * Math.PI) * (1 - 0.6 * q));
          if (w < 1) continue;
          dot(g, LIGHT[2], -w - 1, y, w * 2 + 3);
          dot(g, LIGHT[q < 0.5 ? 0 : 1], -w + 1, y, Math.max(1, w * 2 - 1));
        }
      }
      if (still) return;
      const s = t / SPLINTER_SEC;
      for (let i = 0; i < 18; i++) {
        const a = hash(i * 4.3 + c.seed) * TAU;
        const fast = 26 + 46 * hash(i * 8.9 + c.seed);
        const x = Math.cos(a) * fast * s;
        const y = Math.sin(a) * fast * s * 0.45 - 14 - 52 * hash(i * 2.7 + c.seed) * s * (1 - s) * 2 + 16 * s * s;
        const long = s < 0.5 ? 3 : s < 0.8 ? 2 : 1;
        dot(g, LIGHT[Math.min(4, Math.floor(s * 4) + (i % 3 === 0 ? 1 : 0))], x, y, i % 2 ? long : 1, i % 2 ? 1 : long);
      }
    });
  }
}
