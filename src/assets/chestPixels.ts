// ============================================================================
// chestPixels — the six reward chests in the units' own pixels, square to the
// camera: Blender renders (tools/blender-sprites/chests) with the light, the
// sparks and the idle life put on here. Its beats: rattle, lid, burst.
//
// One strip a chest, 80 pixels a picture: eight closed and breathing, four of
// rattle, nine of the lid going up, eight open.
// ============================================================================

import type { ChestTier } from "@/meta/economy";
import { loadImage, shelf } from "./loadImage";

type Ctx = CanvasRenderingContext2D;

/** The timeline of an opening (ms): it rattles, the lid swings up, and what is
 *  inside shows the moment it lands. */
export const RATTLE_MS = 380;
const SWING_MS = 340;
export const OPEN_AT = RATTLE_MS + SWING_MS;

/** Side of a picture, the middle of the chest, and the row it stands on. */
export const CHEST_CELL = 80;
export const CHEST_X = 40;
export const CHEST_FOOT = 71;
/** Where the loot lies in it. */
const LOOT = 53;
/** Sparks are gone this long after the lid has landed. */
export const CHEST_REST = 2600;

interface Light {
  glow: string;
  sparks: readonly string[];
  n: number;
  /** 1: motes round it all the time. 2: beams as well. */
  aura: 0 | 1 | 2;
}
const LIGHT: Record<ChestTier, Light> = {
  wooden: { glow: "#f0d78a", sparks: ["#f0d78a", "#dfb968", "#fff2c8"], n: 14, aura: 0 },
  silver: { glow: "#cfe4ff", sparks: ["#ffffff", "#a9c8f0", "#e3eeff"], n: 18, aura: 0 },
  gold: { glow: "#ffe08a", sparks: ["#ffe9a0", "#ffd24d", "#fff6d8"], n: 24, aura: 0 },
  arcane: { glow: "#b18cff", sparks: ["#c9a8ff", "#8f6cff", "#f0e6ff"], n: 26, aura: 1 },
  dragon: { glow: "#ff9440", sparks: ["#ffb347", "#ff6b35", "#ffe08a", "#ff9440"], n: 28, aura: 1 },
  legendary: { glow: "#fff0b4", sparks: ["#ffffff", "#fff2b0", "#ffd76e", "#a8e6ff", "#ffb3f0", "#c8ffd8"], n: 48, aura: 2 },
};

/** The chest's strip, or null until it is here (asking fetches it). */
export const chestStrip = shelf((tier: ChestTier) => loadImage(`${import.meta.env.BASE_URL}sprites/chests/${tier}.png`));

/** The same chest open with nothing in it, eight pictures. Only those the treasure
 *  goblin may have sat in are drawn. */
const emptyStrip = shelf((tier: ChestTier) => loadImage(`${import.meta.env.BASE_URL}sprites/chests/${tier}_empty.png`));

const TAU = Math.PI * 2;
/** Everything alive about a closed or open chest repeats on this. */
const LOOP = 2.4;
const rnd = (i: number) => {
  const v = Math.sin(i * 12.9898 + 4.1414) * 43758.5453;
  return v - Math.floor(v);
};

/** Which picture: `ms` since the tap (0 = closed), `clock` seconds. */
export function chestFrame(ms: number, clock: number): number {
  const idle = Math.floor((((clock % LOOP) + LOOP) % LOOP) / LOOP * 8) % 8;
  if (ms <= 0) return idle;
  if (ms < RATTLE_MS) return 8 + (Math.floor(ms / 48) % 4);
  if (ms < OPEN_AT) return 12 + Math.min(8, Math.floor(((ms - RATTLE_MS) / SWING_MS) * 9));
  return 21 + idle;
}

/** The light behind it, as squares of see-through colour in steps. */
function shine(g: Ctx, tier: ChestTier, frame: number, t: number, clock: number): void {
  const { glow, aura } = LIGHT[tier];
  const beams = aura === 2;
  const ph = (clock / LOOP) * TAU;
  const burst = t < -0.17 ? 0 : t < 0 ? (t + 0.17) / 0.17 : Math.max(0.3, 1 - t * 0.75);
  if (!aura && !burst) return;
  const open = frame < 12 ? 0 : Math.min(1, (frame - 11) / 6);
  const ring = beams && t >= 0 && t < 0.6 ? t / 0.6 : -1;
  g.fillStyle = glow;
  for (let y = 4; y < CHEST_CELL; y++) {
    const dy = y + 0.5 - (LOOT - 6);
    let run = 0;
    let from = 0;
    for (let x = 0; x <= CHEST_CELL; x++) {
      let a = 0;
      if (x < CHEST_CELL) {
        const dx = x + 0.5 - CHEST_X;
        const d = Math.hypot(dx, dy);
        const soft = Math.hypot(dx, dy / 0.9);
        if (aura) a += Math.max(0, 1 - soft / (beams ? 38 : 34)) * ((beams ? 0.26 : 0.2) + 0.04 * Math.sin(ph));
        if (burst) a += Math.max(0, 1 - soft / (beams ? 40 : 37)) * (beams ? 0.62 : 0.5) * burst;
        if (beams) {
          for (const [n, sp, len, k] of [[12, 1, 39, 0.13], [8, -1, 30, 0.09]]) {
            const at = (Math.atan2(dy, dx) / TAU) * n - sp * (clock / LOOP) * 2;
            const i = Math.floor(at + 0.5);
            const reach = len * (((i % 2) + 2) % 2 ? 0.72 : 1);
            if (d < reach && Math.abs(at - i) < 0.13) a += k * (1 + open * 0.5 + burst) * (1 - d / reach);
          }
          if (ring >= 0) {
            const r = 14 + 26 * (1 - (1 - ring) ** 2);
            if (Math.abs(Math.hypot(dx, (dy - 2) / 0.86) - r) < 1.7 - ring) a += 0.45 * (1 - ring);
          }
        }
        // Tone on tone, its edges broken up like the rest of the battle's light.
        a = Math.min(0.7, Math.floor(a / 0.1 + ((x + y) & 1 ? 0.25 : 0.75)) * 0.1);
      }
      if (a === run) continue;
      if (run > 0.01) {
        g.globalAlpha = run;
        g.fillRect(from, y, x - from, 1);
      }
      run = a;
      from = x;
    }
  }
  g.globalAlpha = 1;
}

/** One chest in its 80 x 80 picture, whose corner is the origin. `ms` is the
 *  time since the tap, `clockMs` runs on by itself. */
export function drawPixelChest(g: Ctx, tier: ChestTier, ms: number, clockMs: number, empty = false): boolean {
  const none = empty ? emptyStrip(tier) : null;
  const img = none ?? chestStrip(tier);
  if (!img) return false;
  const { glow, sparks, n, aura } = LIGHT[tier];
  const clock = clockMs / 1000;
  const frame = chestFrame(ms, clock);
  const t = ms > 0 ? (ms - OPEN_AT) / 1000 : -9;
  const ph = (clock / LOOP) * TAU;
  const dot = (x: number, y: number, c: string, a = 1) => {
    const [X, Y] = [Math.round(x), Math.round(y)];
    if (X < 0 || Y < 0 || X >= CHEST_CELL || Y >= CHEST_CELL) return;
    g.globalAlpha = a;
    g.fillStyle = c;
    g.fillRect(X, Y, 1, 1);
    g.globalAlpha = 1;
  };
  g.save();
  g.globalAlpha = 1;
  g.fillStyle = "rgba(8,8,12,0.42)";
  for (let y = -4; y <= 4; y++) {
    const half = Math.round(24 * Math.sqrt(1 - (y / 4.8) ** 2));
    g.fillRect(CHEST_X - half, CHEST_FOOT + y, half * 2, 1);
  }
  if (none) {
    // What shone in it is gone.
    g.imageSmoothingEnabled = false;
    g.drawImage(none, (chestFrame(0, clock) % 8) * CHEST_CELL, 0, CHEST_CELL, CHEST_CELL, 0, 0, CHEST_CELL, CHEST_CELL);
    g.restore();
    return true;
  }
  shine(g, tier, frame, t, clock);

  const motes = (front: boolean) => {
    if (!aura) return;
    const count = aura === 2 ? 7 : 5;
    for (let i = 0; i < count; i++) {
      if (aura === 2) {
        const a = ph + (i / count) * TAU;
        const z = Math.sin(a);
        if (z > 0 !== front) continue;
        const x = CHEST_X + Math.cos(a) * (25 + (i % 3) * 4);
        const y = LOOT - 5 + z * (9 + (i % 2) * 4);
        dot(x, y, sparks[i % 6]);
        if (front && i % 2) dot(x + 1, y, sparks[(i + 1) % 6]);
      } else if (front) {
        const q = (clock / LOOP + i / count) % 1;
        if (q >= 0.85) continue;
        const x = CHEST_X + (rnd(i + (tier === "dragon" ? 9 : 40)) - 0.5) * 50 + Math.sin(ph + i * 2) * 1.6;
        dot(x, 68 - q * (tier === "dragon" ? 34 : 28), q > 0.6 ? sparks[1] : sparks[i % 3], q > 0.6 ? 0.6 : 1);
      }
    }
  };
  motes(false);
  g.imageSmoothingEnabled = false;
  g.drawImage(img, frame * CHEST_CELL, 0, CHEST_CELL, CHEST_CELL, 0, 0, CHEST_CELL, CHEST_CELL);
  motes(true);

  const glint = (x: number, y: number, a: number) => {
    if (a < 0 || a > 0.32) return;
    dot(x, y, "#ffffff");
    if (a > 0.07 && a < 0.25) for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dot(x + i, y + j, "#ffffff", 0.8);
    if (a > 0.12 && a < 0.2) for (const [i, j] of [[2, 0], [-2, 0], [0, 2], [0, -2]]) dot(x + i, y + j, glow);
  };
  if (!aura && ms <= 0) {
    // The plain ones catch the light now and then.
    glint(CHEST_X + 18, 43, (clock % LOOP) - 0.7);
    glint(CHEST_X - 3, 61, (clock % LOOP) - 1.15);
  }
  if (t >= 0) {
    [[-13, 1, 0.12], [6, -3, 0.5], [13, 2, 0.9], [-3, 2, 1.3], [-9, -1, 1.7], [9, 0, 2.1]].forEach(([x, y, at]) => glint(CHEST_X + x, LOOT + y, t - at));
    const big = aura === 2;
    for (let i = 0; i < n; i++) {
      const a = t - rnd(i + 200) * (big ? 0.42 : 0.25);
      const life = big ? 0.9 + rnd(i + 250) : 0.55 + rnd(i + 250) * 0.7;
      if (a < 0 || a > life) continue;
      const x = CHEST_X + (rnd(i) - 0.5) * (big ? 38 : 28) + (rnd(i + 100) - 0.5) * (big ? 44 : 24) * a;
      const y = LOOT - 1 + rnd(i + 50) * 3 - (24 + rnd(i + 150) * (big ? 52 : 38)) * a + 16 * a * a;
      const left = a / life;
      const c = sparks[i % sparks.length];
      dot(x, y, c, left > 0.72 ? 0.55 : 1);
      if (left < 0.45) dot(x, y + 1, sparks[1]);
      if (left < 0.3 && i % 3 === 0) {
        dot(x + 1, y, c);
        dot(x - 1, y, c);
      }
    }
  }
  g.restore();
  return true;
}

const kept = new Map<string, { g: Ctx; beat: number }>();
/** The same as a picture that is only drawn again 15 times a second (30 while
 *  the lid moves), for a chest standing on the floor. */
export function chestPicture(key: string, tier: ChestTier, ms: number, clockMs: number, empty = false): HTMLCanvasElement | null {
  const beat = Math.floor((clockMs / 1000) * (ms > 0 && ms < CHEST_REST ? 30 : 15));
  let it = kept.get(key);
  if (it && it.beat === beat) return it.g.canvas;
  if (!it) {
    const c = document.createElement("canvas");
    c.width = c.height = CHEST_CELL;
    const g = c.getContext("2d");
    if (!g) return null;
    it = { g, beat: -1 };
    kept.set(key, it);
  }
  it.g.clearRect(0, 0, CHEST_CELL, CHEST_CELL);
  if (!drawPixelChest(it.g, tier, ms, clockMs, empty)) return null;
  it.beat = beat;
  return it.g.canvas;
}
