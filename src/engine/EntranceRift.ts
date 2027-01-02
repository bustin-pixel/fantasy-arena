// ============================================================================
// EntranceRift — how the Fallen King and his demons come in (drawn for
// engine/EntranceFx). The user picked every one of these (2026-12-29).
//
//   throne  the Fallen King: he has been sitting there all along. Two sparks in the
//           dark, the crack in his chest lights up, he looks at you, and stands
//   prints  the Hellhound: burning paw prints run over the floor with nobody in them; the
//           fire climbs up out of them and is a dog
//   (portal) the Cinder Imp: the Warlock's ring of fire, in black and orange
//   (glide)  the Winged Fiend: a shadow circles on the floor, and it comes down on it
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// ============================================================================
import type { Vec2 } from "@/types";
import type { PixelFrame } from "@/assets/imageSprites";
import type { Stand } from "@/engine/EntranceGrove";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { clamp01, css, dust, grit, hash, lit, picture, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { EMBER } from "@/engine/DemonFx";
import type { Fire } from "@/engine/FireRing";

export const COAL_FIRE: Fire = [[6, 4, 6], [34, 22, 24], [178, 64, 14], [245, 130, 31], [255, 196, 92], [255, 244, 214]];
const ember = (i: number): string => css(EMBER[Math.max(0, Math.min(5, i))]);

// -- the Fallen King -----------------------------------------------------------------

type Clip = readonly (readonly [number, number])[];
const WAKES: Clip = [
  [0, 900], [1, 520], [2, 460], [3, 520], [4, 200], [5, 760], [6, 170], [7, 420],
  [8, 210], [9, 230], [10, 230], [11, 230], [12, 260], [13, 1],
];
const startsAt = (f: number): number => WAKES.slice(0, WAKES.findIndex(([n]) => n === f)).reduce((ms, [, d]) => ms + d, 0);
/** Two sparks in the dark; the fire in him; he looks at them; his fist shuts round the hilt; he is up. */
export const EYES_LIT = startsAt(1);
export const FIRE_LIT = startsAt(3);
export const LOOKS_UP = startsAt(4);
export const GRIPS = startsAt(7);
export const KING_RISES = startsAt(8);
export const KING_UP = startsAt(12);

/** His cell keeps 24 rows under his feet, for the point of the sword; the others keep 8. */
const DEEP = 16;
const ASH: Rgb[] = [[122, 114, 112], [92, 86, 86], [152, 144, 140]];

/** The throne, with him asleep in it (`"asleep"`), or empty. */
export function throne(c: Ctx, who: "asleep" | "empty"): void {
  if (who === "asleep") cell(c, "demon_king_s_throne", 0, 0, 0, DEEP);
  else cell(c, "demon_king_throne", 0, 0, 0, DEEP);
}
/** The strips it is drawn from. */
export const throneHere = (): boolean => picture("demon_king_throne") !== null;

/** While he tells his story he does not wake any further, but what rises and falls about him goes on. */
let told = 0;
let tells: number | null = null;
export function kingTells(on: boolean): void {
  const at = performance.now();
  if (on) tells ??= at;
  else if (tells !== null) {
    told += at - tells;
    tells = null;
  }
}
export const kingHushed = (): void => void ((told = 0), (tells = null));

export function wakes(t: number, tone: Rgb, seed: number): Stand {
  const f = frameAt(WAKES, t);
  const on = t + told + (tells === null ? 0 : performance.now() - tells);
  const step = t - KING_UP;
  return {
    shake: { x: t > KING_RISES && t < KING_RISES + 260 ? (Math.floor(t / 60) % 2 ? 1 : 0) : 0, y: step > 0 && step < 280 ? (Math.floor(t / 50) % 2 ? 2 : -1) : 0 },
    under: () => {},
    body: (c) => {
      cell(c, "demon_king_s_throne", f, 0, 0, DEEP);
      // Old ash comes off his shoulders and his crown.
      for (const [at, n] of [[LOOKS_UP, 26], [LOOKS_UP + 300, 16], [GRIPS + 120, 18], [KING_RISES + 120, 34], [KING_RISES + 520, 26]] as const)
        grit(c, at < GRIPS ? on : t, { at, y: -128, n, colors: ASH, vx: 46, vy: 26, g: 230, seed: seed + at, spread: 46, lie: 0 });
      // Sparks go up from him once he burns.
      if (t > FIRE_LIT)
        for (let i = 0; i < 22; i++) {
          const s = ((on - FIRE_LIT) / (1100 + 700 * hash(seed + i)) + hash(seed + i * 3)) % 1;
          if (on - FIRE_LIT < 500 && s > (on - FIRE_LIT) / 500) continue;
          c.fillStyle = ember(s < 0.3 ? 5 : s < 0.55 ? 4 : s < 0.8 ? 3 : 2);
          const z = s < 0.4 && i % 3 === 0 ? 2 : 1;
          c.fillRect(Math.round((hash(seed + i * 7) - 0.5) * 80 + 5 * Math.sin(s * 6 + i)), Math.round(-70 - 120 * s), z, z);
        }
      dust(c, t, { at: KING_UP, n: 14, r: 62, color: lit(tone, 1.5), seed, life: 620 });
    },
  };
}

// -- the Hellhound --------------------------------------------------------------------

/** It is seen from here on (ms before the end), and is all dog `DRAWN` later. */
const SEEN = 620;
const FRAME = 70;
/** So far apart, in sprite px, and to either side of its line. */
const STRIDE = 13;
const WIDE = 4;

/** `from`: where the prints begin, in sprite px from where it stops. `strip`: its burning run that way. */
export function prints(t: number, total: number, from: Vec2, strip: string): Stand & { at: Vec2 } {
  const far = Math.hypot(from.x, from.y);
  const [ux, uy] = [-from.x / far, -from.y / far];
  // It comes on at the same pace all the way.
  const when = (d: number): number => (d / far) * (total - 60);
  const p = clamp01(t / (total - 60));
  const here = { x: from.x * (1 - p), y: from.y * (1 - p) };
  const seen = t - (total - SEEN);
  return {
    at: here,
    shake: { x: 0, y: 0 },
    under: (c) => {
      const img = picture("hellhound_print");
      for (let i = 0; i * STRIDE < far - 8; i++) {
        const age = t - when(i * STRIDE);
        // Two and two, like a gallop: the paws of a pair come down almost together.
        const lead = i % 4 < 2 ? 5 : -5;
        if (age < 0 || age > 700) continue;
        const d = i * STRIDE + lead;
        const s = i % 2 ? WIDE : -WIDE;
        const x = from.x + ux * d - uy * s;
        const y = from.y + uy * d + ux * s * 0.6;
        const f = Math.min(4, Math.floor(age / 140));
        if (img) c.drawImage(img, f * 16, 0, 16, 10, Math.round(x) - 8, Math.round(y) - 5, 16, 10);
        // A tongue of fire stands on each while it is fresh.
        if (age < 420)
          for (let j = 0; j < 3; j++) {
            const q = (age / 260 + j * 0.33) % 1;
            c.fillStyle = ember(q < 0.3 ? 5 : q < 0.6 ? 4 : 3);
            c.fillRect(Math.round(x + (hash(i * 3 + j) - 0.5) * 7), Math.round(y - 2 - 9 * q * (1 - age / 520)), q < 0.5 ? 2 : 1, 2);
          }
      }
    },
    body: (c) => {
      // (16 rows under his paws in his pictures: the near ones come down in front of the others.)
      if (seen >= 0) cell(c, strip, Math.min(7, Math.floor(seen / FRAME)), 0, 0, 8);
    },
  };
}

// -- the Winged Fiend --------------------------------------------------------------------

const CIRCLES = 1500;
export const FIEND_DOWN = 2350;
const SKIES = 340;

const wings = new Map<string, HTMLCanvasElement>();
/** The shadow of something with wings, seen from above, on its way along `a` (radians). */
export function wingShadow(c: Ctx, x: number, y: number, a: number, size: number, dark: number, beat = 0): void {
  const turn = ((Math.round((a / TAU) * 16) % 16) + 16) % 16;
  const s = Math.max(6, Math.round(size / 3) * 3);
  const key = `${turn}:${s}:${beat}`;
  let cv = wings.get(key);
  if (!cv) {
    cv = document.createElement("canvas");
    cv.width = s * 2 + 2;
    cv.height = Math.ceil(s * 1.3) + 2;
    const g = cv.getContext("2d")!;
    g.fillStyle = "#070507";
    const [co, si] = [Math.cos((turn * TAU) / 16), Math.sin((turn * TAU) / 16)];
    const span = beat ? 0.78 : 1;
    for (let j = 0; j < cv.height; j++)
      for (let i = 0; i < cv.width; i++) {
        const [dx, dy] = [(i - s - 1) / s, (j - cv.height / 2) / (s * 0.62)];
        // `f` along its way, `w` out along a wing.
        const f = dx * co + dy * si;
        const w = Math.abs(-dx * si + dy * co) / span;
        const body = Math.hypot(f / 0.34, w / 0.13) < 1 || (f < 0 && f > -0.62 && w < 0.045);
        // Swept back, with three points on the hinder edge.
        const front = 0.24 - 0.34 * w * w;
        const back = -0.22 - 0.1 * w + 0.13 * Math.abs(Math.sin(w * Math.PI * 3));
        if (body || (w < 1 && f < front && f > back)) g.fillRect(i, j, 1, 1);
      }
    wings.set(key, cv);
  }
  c.save();
  c.globalAlpha *= dark;
  c.drawImage(cv, Math.round(x - cv.width / 2), Math.round(y - cv.height / 2));
  c.restore();
}

export type Flier = (clip: "idle" | "walk", phase: number) => PixelFrame | null;

export function swoop(t: number, tone: Rgb, seed: number, flier: Flier): Stand {
  const turn = seed % 2 ? 1 : -1;
  const u = clamp01(t / CIRCLES);
  const spot = (v: number): Vec2 => {
    const a = turn * (TAU * 1.2 * v) + seed;
    const r = 92 * (1 - v) ** 0.75;
    return { x: Math.cos(a) * r, y: Math.sin(a) * r * 0.6 };
  };
  const p = spot(u);
  const q = spot(Math.min(1, u + 0.02));
  const drop = clamp01((t - CIRCLES + 200) / (FIEND_DOWN - CIRCLES + 200));
  const down = drop >= 1;
  const beat = Math.floor(t / 130) % 2;
  return {
    shake: { x: 0, y: 0 },
    under: (c) => {
      const way = u > 0.95 ? Math.PI / 2 : Math.atan2((q.y - p.y) / 0.6, q.x - p.x);
      wingShadow(c, down ? 0 : p.x, down ? 0 : p.y, way, down ? 30 : 58 - 20 * drop, (down ? 0.34 : 0.3 + 0.3 * u) * Math.min(1, t / 200), beat);
    },
    body: (c) => {
      if (drop <= 0) return;
      const f = flier(down ? "idle" : "walk", ((t - FIEND_DOWN) / (down ? 1000 : 620) + 20) % 1);
      const high = Math.round(SKIES * (1 - drop) ** 1.5);
      if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay - high, f.cell, f.cell);
      // Its wings blow the ash off the floor as it catches itself.
      for (const at of [FIEND_DOWN - 180, FIEND_DOWN + 120]) dust(c, t, { at, n: 14, r: 60, color: lit(tone, 1.5), seed: seed + at, life: 560 });
    },
  };
}
