// ============================================================================
// What a scripted scene puts into a room (hooks/TalkScene): a fire, and the dark
// round the last light, with eyes in it. Presentation only.
// ============================================================================

import type { Vec2 } from "@/types";
import { clock } from "./Clock";
import { iceBlock } from "./NineFx";
import { eyes } from "./EntranceWilds";
import { inSpritePixels, pixelPass } from "./PixelPass";
import { CLOUD, cloudArea, drawCloud, PUFF_SEC, SOOT } from "./SheepFx";
import { dust, grit, hash, type Ctx, type Rgb } from "./EntrancePixels";

/** Whatever holds somebody. `at`: where it stands; `broke`: seconds since it came off. */
export type Prop =
  /** Iron, to four pegs in the floor. `half` and `high`: how broad and tall whoever is in it is, in sprite pixels. */
  | { kind: "chains"; at: Vec2; half: number; high: number; broke?: number }
  /** From a machine to whoever feeds it. */
  | { kind: "cable"; at: Vec2; to: Vec2; broke?: number }
  /** `melt`: from 0, whole, to 1, a puddle. */
  | { kind: "ice"; at: Vec2; half: number; high: number; melt: number }
  /** A line of runes on the floor, in field units; `lit` from 1 to 0. */
  | { kind: "circle"; at: Vec2; r: number; lit: number }
  | Brief;

/** What lasts a moment: `age` in seconds. */
export type Brief =
  /** Somebody comes or goes in it: the cloud of Polymorph. */
  | { kind: "smoke"; at: Vec2; age: number }
  /** Metal on metal: `x` and `up` from its feet, in sprite pixels. */
  | { kind: "sparks"; at: Vec2; x: number; up: number; age: number }
  /** Something inside a machine goes off: fire, soot, and bits of brass all over the floor. */
  | { kind: "bang"; at: Vec2; age: number }
  /** A spell somebody casts on himself: lights that rise round him. */
  | { kind: "motes"; at: Vec2; age: number };

export interface SceneShow {
  props?: readonly Prop[];
  fire?: { x: number; y: number; doused?: boolean };
  /** Lit as far as `r` from (x, y), in field units, and nothing to be seen beyond it. */
  dark?: { x: number; y: number; r: number; eyes: "watch" | "gone" } | null;
}

/** Three steps from the light into the dark, in sprite pixels. */
const STEPS = [[0, 0.42], [7, 0.55], [15, 0.72]] as const;
const INK = [7, 5, 12];
/** Where they wait: round the light, a little out of it. */
const PAIRS = Array.from({ length: 15 }, (_, i) => ({ a: (i * 2 * Math.PI) / 15 + ((i * 37) % 11) * 0.03, out: 10 + ((i * 53) % 34), seed: 3 + i * 17, size: i % 4 === 1 ? 1 : 2 }));

/** Over everybody, and the whole picture. `k`: how many of its pixels one of a sprite's is; `field`: where
 *  the field lies on it. */
export function drawDark(ctx: Ctx, k: number, ratio: number, dark: NonNullable<SceneShow["dark"]>, field: { scale: number; offsetX: number; offsetY: number }): void {
  const now = clock();
  // (A fire breathes: a pixel more, a pixel less.)
  const r = dark.r * ratio + [0, 1, 0, 2, 1, 0, 1][Math.floor(now * 9) % 7];
  const { scale, offsetX, offsetY } = field;
  const cx = Math.round((scale * dark.x + offsetX) / k), cy = Math.round((scale * dark.y + offsetY) / k);
  const cols = Math.ceil(ctx.canvas.width / k) + 1, rows = Math.ceil(ctx.canvas.height / k) + 1;
  ctx.save();
  ctx.setTransform(k, 0, 0, k, 0, 0);
  for (const [out, deep] of STEPS) {
    const R = r + out;
    ctx.fillStyle = `rgba(${INK.join()},${deep})`;
    ctx.beginPath();
    for (let y = 0; y < rows; y++) {
      const d = (y - cy) * 1.12;
      const half = Math.abs(d) < R ? Math.round(Math.sqrt(R * R - d * d)) : -1;
      if (half < 0) ctx.rect(0, y, cols, 1);
      else {
        if (cx - half > 0) ctx.rect(0, y, cx - half, 1);
        if (cx + half < cols) ctx.rect(cx + half, y, cols - cx - half, 1);
      }
    }
    ctx.fill();
  }
  if (dark.eyes === "gone") return void ctx.restore();
  ctx.setTransform(scale, 0, 0, scale, offsetX, offsetY);
  for (const p of PAIRS) {
    const far = r + 12 + p.out;
    const x = dark.x + (Math.cos(p.a) * far) / ratio, y = dark.y + (Math.sin(p.a) * far) / 1.12 / ratio;
    inSpritePixels(ctx, k, x, y, (g) => eyes(g, now * 1000, 0, 0, p.seed, [214, 226, 120], p.size + 3, p.size));
  }
  ctx.restore();
}

// -- what holds them -------------------------------------------------------------

/** From a unit's middle down to the floor it stands on, in field units. */
const FEET = 26;
const IRON = ["#16141b", "#565863", "#8d909c", "#c4c8d2"] as const;
const COPPER = ["#1a120e", "#5a3a22", "#96602f", "#d79a4e"] as const;
const RUNE = ["#d6f4ff", "#7dd3fc", "#38bdf8", "#1c5a80", "#5b5a66"] as const;
const WATER = ["#d6f1ff", "#8fcdf0", "#3f7da8"] as const;
const HOT: Rgb[] = [[255, 246, 208], [255, 204, 92], [244, 132, 40]];
const BRASS: Rgb[] = [[214, 150, 62], [150, 92, 34], [240, 196, 110]];
/** How long any of them lasts at the most. */
export const BRIEF_SEC = 3.4;
const dot = (g: Ctx, ink: string, x: number, y: number, w = 1, h = 1): void => {
  g.fillStyle = ink;
  g.fillRect(Math.round(x), Math.round(y), w, h);
};

/** One link after another, hanging a little. Broken, they drop where they were and lie there. */
function links(g: Ctx, a: Vec2, b: Vec2, sag: number, s: number | undefined, seed: number, inks: readonly string[], step = 3): void {
  const n = Math.max(2, Math.round(Math.hypot(b.x - a.x, b.y - a.y) / step));
  for (let i = 0; i <= n; i++) {
    const p = i / n;
    let x = a.x + (b.x - a.x) * p, y = a.y + (b.y - a.y) * p + sag * 4 * p * (1 - p);
    if (s !== undefined) {
      // (The floor is where its peg is.)
      const fell = y + (hash(seed + i) * -40 - 10) * s + 330 * s * s, floor = a.y + (hash(seed + i * 3) - 0.5) * 7;
      x += (hash(seed + i * 7) - 0.5) * 60 * Math.min(s, 0.45);
      y = Math.min(Math.max(floor, y), fell);
    }
    const flat = i % 2 === 0;
    dot(g, inks[0], x - 2, y - 1, flat ? 5 : 3, flat ? 4 : 5);
    dot(g, inks[flat ? 2 : 1], x - 1, y, flat ? 3 : 1, flat ? 2 : 3);
    if (flat) dot(g, inks[3], x - 1, y);
  }
}
function peg(g: Ctx, x: number, y: number): void {
  dot(g, IRON[0], x - 3, y - 4, 7, 6);
  dot(g, IRON[1], x - 2, y - 3, 5, 4);
  dot(g, IRON[3], x - 2, y - 3, 5, 1);
}

/** Flat on the floor, under everybody. */
export function drawSceneGround(ctx: Ctx, k: number, props: readonly Prop[] | undefined, now: number, ratio: number): void {
  for (const p of props ?? []) {
    if (p.kind === "circle") {
      inSpritePixels(ctx, k, p.at.x, p.at.y + FEET, (g) => {
        const r = p.r * ratio, dead = p.lit <= 0;
        // (Two lines with the signs between them, and a shine on the stones inside.)
        if (!dead)
          for (let y = -Math.floor(r * 0.5) + 3; y < r * 0.5 - 2; y++) {
            const half = Math.floor((r - 4) * Math.sqrt(Math.max(0, 1 - (y / (r * 0.5)) ** 2)));
            g.globalAlpha = 0.16 * p.lit * (0.85 + 0.15 * Math.sin(now * 2.1));
            dot(g, RUNE[2], -half, y, half * 2, 1);
          }
        g.globalAlpha = 1;
        for (const [out, ink] of [[-1, 2], [0, 1], [13, 2]] as const) {
          const n = Math.round((r + out) * 5);
          for (let i = 0; i < n; i++) {
            const a = (i / n) * Math.PI * 2;
            if (hash(i * 3.3 + out) > (dead ? 0.45 : 0.1 + 0.9 * p.lit)) continue;
            dot(g, dead ? RUNE[4] : RUNE[(i + Math.floor(now * 14)) % 23 < 3 ? 0 : ink], Math.cos(a) * (r + out), Math.sin(a) * (r + out) * 0.5, 2, 1);
          }
        }
        for (let i = 0; i < 14; i++) {
          const a = (i / 14) * Math.PI * 2 - (dead ? 0 : now * 0.12);
          const x = Math.round(Math.cos(a) * (r + 6.5)), y = Math.round(Math.sin(a) * (r + 6.5) * 0.5);
          const ink = dead ? RUNE[4] : RUNE[(Math.floor(now * 3) + i) % 7 === 0 ? 0 : 1];
          dot(g, ink, x - 1, y - 2, 1, 4);
          dot(g, ink, x + 1, y - 2 + (i % 3), 1, 2);
          if (i % 2) dot(g, ink, x - 1, y - 2, 3, 1);
        }
      });
    }
    if (p.kind === "ice" && p.melt > 0)
      inSpritePixels(ctx, k, p.at.x, p.at.y + FEET, (g) => {
        const rx = 10 + 20 * p.melt, ry = 4 + 6 * p.melt;
        for (let y = -Math.round(ry); y <= ry; y++) {
          const half = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y / ry) ** 2)));
          dot(g, WATER[2], -half, y, half * 2, 1);
          if (y & 1) dot(g, WATER[1], -half + 3 + (y & 3), y, Math.max(1, half >> 1), 1);
        }
        dot(g, WATER[0], -rx * 0.4, -1, 5, 1);
      });
  }
}

/** What stands behind somebody and in front of them, to be sorted in with everybody else. */
export function sceneStanding(ctx: Ctx, k: number, props: readonly Prop[] | undefined, now: number, ratio: number): { y: number; draw: () => void }[] {
  const out: { y: number; draw: () => void }[] = [];
  for (const p of props ?? []) {
    const at = (off: number, draw: (g: Ctx) => void) => out.push({ y: p.at.y + off, draw: () => inSpritePixels(ctx, k, p.at.x, p.at.y + FEET, draw) });
    if (p.kind === "chains") {
      // Their pegs stand wider than they do; two chains to the shoulders behind, two round the middle in front.
      const wide = p.half + 20, mid = -p.high * 0.4, up = -p.high * 0.68, rattle = p.broke === undefined && Math.floor(now * 9) % 23 < 2 ? 1 : 0;
      at(-0.02, (g) => {
        for (const side of [-1, 1]) {
          peg(g, side * (wide - 4), -9);
          links(g, { x: side * (wide - 4), y: -11 }, { x: side * p.half * 0.55, y: up + rattle }, 5, p.broke, 20 + side, IRON);
        }
      });
      at(0.02, (g) => {
        for (const side of [-1, 1]) {
          links(g, { x: side * wide, y: 4 }, { x: side * p.half * 0.85, y: mid + rattle }, 6, p.broke, 40 + side, IRON);
          peg(g, side * wide, 6);
        }
        links(g, { x: -p.half * 0.85, y: p.broke === undefined ? mid : 2 }, { x: p.half * 0.85, y: p.broke === undefined ? mid : 2 }, p.broke === undefined ? 5 : 0, p.broke === undefined ? undefined : Math.min(p.broke, 0.2), 60, IRON);
      });
    }
    if (p.kind === "cable") {
      const to = { x: (p.to.x - p.at.x) * ratio, y: (p.to.y - p.at.y) * ratio };
      at(-0.02, (g) => {
        links(g, { x: 0, y: -12 }, { x: to.x * 0.94, y: to.y - 20 }, 15, p.broke, 80, COPPER, 2);
        // (What it takes out of them runs along it.)
        if (p.broke !== undefined) return;
        for (let i = 0; i < 3; i++) {
          const q = 1 - ((now * 0.9 + i / 3) % 1);
          const x = to.x * 0.94 * q, y = -12 + (to.y - 8) * q + 60 * q * (1 - q);
          dot(g, "#8be0ff", x - 2, y - 1, 5, 4);
          dot(g, "#ffffff", x - 1, y, 3, 2);
        }
      });
    }
    if (p.kind === "smoke" && p.age < PUFF_SEC)
      out.push({ y: p.at.y + 0.03, draw: () => pixelPass(ctx, k, cloudArea(p.at, CLOUD), (g) => drawCloud(g, p.at, CLOUD, p.age)) });
    if (p.kind === "sparks") at(0.03, (g) => grit(g, p.age * 1000, { at: 0, x: p.x, y: -p.up, n: 7, colors: HOT, vx: 46, vy: 62, g: 330, seed: p.at.x + Math.round(p.x * 7), spread: 1 }));
    // (Thick, and it hangs there for a while.)
    const soot = { age: p.kind === "bang" ? (p.age - 0.06) * 0.62 : 0, at: { x: p.at.x, y: p.at.y - 18 - (p.kind === "bang" ? 26 * p.age : 0) } };
    if (p.kind === "bang" && soot.age > 0 && soot.age < PUFF_SEC) out.push({ y: p.at.y + 0.04, draw: () => pixelPass(ctx, k, cloudArea(soot.at, CLOUD), (g) => drawCloud(g, soot.at, CLOUD, soot.age, SOOT)) });
    if (p.kind === "bang")
      at(0.05, (g) => {
        const ms = p.age * 1000;
        dust(g, ms, { at: 40, n: 13, r: 44, color: [102, 92, 92], life: 900, up: 10, seed: 5 });
        grit(g, ms, { at: 0, y: -26, n: 26, colors: HOT, vx: 150, vy: 120, seed: 3, spread: 5 });
        grit(g, ms, { at: 0, y: 2, n: 11, colors: BRASS, vx: 88, vy: 190, seed: 29, spread: 8, lie: 2200 });
      });
    if (p.kind === "motes" && p.age < 1.5)
      at(0.03, (g) => {
        for (let i = 0; i < 22; i++) {
          const s = (p.age - hash(i * 3.7) * 0.85) / 0.6;
          if (s <= 0 || s >= 1) continue;
          // (Closer and closer round him, as he gets smaller.)
          const r = 27 - 13 * Math.min(1, Math.max(0, (p.age - 0.65) / 0.5));
          const a = hash(i * 5.3) * Math.PI * 2 + p.age * 2.4, size = s < 0.6 ? 2 : 1;
          dot(g, RUNE[s < 0.35 ? 0 : s < 0.7 ? 1 : 2], Math.cos(a) * r, Math.sin(a) * r * 0.45 - 4 - 54 * s, size, size);
        }
      });
    if (p.kind === "ice" && p.melt < 1)
      at(0.02, (g) => iceBlock(g, Math.round(p.half * (1 - 0.25 * p.melt)), Math.max(6, Math.round((p.high + 5) * (1 - p.melt))), 3, p.melt > 0));
  }
  return out;
}
