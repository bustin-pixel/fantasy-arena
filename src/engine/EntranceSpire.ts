// ============================================================================
// EntranceSpire — how the Eclipse Spire comes in (drawn for engine/EntranceFx).
// All picked by the user:
//
//   beam     the Light Wisp: gathers out of the dust in a beam of sunlight
//   smoke    the Shadow Wraith: rolls in as smoke under the shut gate, opens its
//            eyes in it and pulls itself up
//   pray     the Eclipse Acolyte: walks in with a bowed head, and a small black
//            sun lights between the hands
//   halves   the Eclipse Herald: a dark figure and a light one glide in by
//            opposite side gates and slide together
//   arrows   the Eclipse Warden: three arrows of light strike the roof, and he
//            is kneeling where the third one bursts
//
// Drawings of their time `t` (ms), in whole sprite pixels round the feet. The
// poses are strips from the units' own models (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import type { Stand } from "@/engine/EntranceGrove";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { clamp01, clump, css, dust, ease, grit, hash, lit, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

type Clip = readonly (readonly [number, number])[];
const lasts = (clip: Clip, until = Infinity): number => {
  let ms = 0;
  for (const [f, d] of clip) {
    if (f === until) break;
    ms += d;
  }
  return ms;
};
const STILL: Vec2 = { x: 0, y: 0 };
const shiver = (t: number) => (Math.floor(t / 60) % 2 ? 1 : 0);
/** Up and out of the picture, whatever the screen. */
const SKY = 460;

const SUN: readonly Rgb[] = [[255, 251, 235], [253, 230, 138], [251, 191, 36], [185, 121, 26]];
const NIGHT: readonly Rgb[] = [[201, 205, 240], [78, 66, 130], [46, 38, 88], [22, 18, 48]];

/** A flat ring of single pixels round the ground point. */
function ring(c: Ctx, r: number, color: Rgb, gaps: number, seed: number, squash = 0.42): void {
  const n = Math.max(8, Math.round(r * 2.4));
  c.fillStyle = css(color);
  for (let i = 0; i < n; i++) {
    if (hash(seed + i * 3.7) < gaps) continue;
    const a = (TAU * i) / n;
    c.fillRect(Math.round(Math.cos(a) * r), Math.round(-1 + Math.sin(a) * r * squash), 2, 1);
  }
}

// -- the Light Wisp ---------------------------------------------------------

const GATHERS: Clip = [[0, 170], [1, 150], [2, 130], [3, 140], [4, 120], [5, 90], [6, 110], [7, 90], [8, 80], [9, 1]];
const GATHER_AT = 420;
export const BEAM_FULL = GATHER_AT + lasts(GATHERS, 6);

/** A slanting shaft of light, `w` wide at the floor, in steps from the edge in. */
function shaft(c: Ctx, w: number, strength: number, t: number): void {
  if (strength <= 0 || w < 1) return;
  c.save();
  for (let y = 0; y < SKY; y += 2) {
    // It leans in from the left, where the windows and the sun are.
    const x = -Math.round(y * 0.16);
    const half = w * (1 + y * 0.0008);
    [1, 0.7, 0.38].forEach((q, i) => {
      const h = Math.round(half * q);
      c.globalAlpha = strength * [0.1, 0.12, 0.17][i];
      c.fillStyle = i === 2 ? "#fff3c4" : "#fcd34d";
      c.fillRect(x - h, -y - 2, 2 * h + 1, 2);
    });
  }
  // Dust that glitters in it, drifting down.
  c.globalAlpha = 1;
  for (let i = 0; i < 34; i++) {
    const fall = (hash(i * 3.3) + t / (2600 + 1400 * hash(i))) % 1;
    const y = Math.round(-190 * (1 - fall));
    const blink = Math.floor(t / 110 + i * 1.7) % 5;
    if (blink > 2) continue;
    c.fillStyle = css(SUN[blink]);
    c.fillRect(Math.round(y * 0.16 + (hash(i * 7.1) - 0.5) * 1.7 * w), y, 1, 1);
  }
  c.restore();
}

export function beam(t: number, seed: number): Stand {
  const f = t < GATHER_AT ? -1 : frameAt(GATHERS, t - GATHER_AT);
  const open = ease(t / 260);
  const shut = ease((t - BEAM_FULL - 60) / 300);
  const strength = Math.min(open, 1 - shut) * 1.15;
  const w = 13 * (0.35 + 0.65 * open) * (1 - 0.7 * shut);
  return {
    shake: STILL,
    under: (c) => {
      if (strength > 0) {
        c.save();
        for (const [r, a] of [[w * 1.15, 0.2], [w * 0.75, 0.24]] as const) {
          c.globalAlpha = a * strength;
          c.fillStyle = "#fde68a";
          for (let v = -Math.floor(r * 0.42); v <= r * 0.42; v++) {
            const half = Math.floor(r * Math.sqrt(Math.max(0, 1 - (v / (r * 0.42)) ** 2)));
            c.fillRect(-half, v - 1, 2 * half + 1, 1);
          }
        }
        c.restore();
      }
      if (f >= 3) shadow(c, 0, 0, f < 5 ? 4 : 6, f < 5 ? 1.6 : 2.4);
    },
    body: (c) => {
      shaft(c, w, strength, t);
      // The dust leaves the light and goes round and in to one point.
      for (let i = 0; i < 46; i++) {
        const born = 180 + 760 * hash(seed + i * 1.7);
        const s = (t - born) / (330 + 160 * hash(seed + i));
        if (s <= 0 || s >= 1) continue;
        const a = TAU * hash(seed + i * 5.3) + 3.4 * s;
        const r = (10 + 24 * hash(seed + i * 2.9)) * (1 - ease(s));
        const from = -24 - 70 * hash(seed + i * 4.1) * (1 - ease(s * 1.2));
        c.fillStyle = css(SUN[s < 0.4 ? 2 : s < 0.75 ? 1 : 0]);
        c.fillRect(Math.round(Math.cos(a) * r), Math.round(from + Math.sin(a) * r * 0.6), 1, 1);
      }
      if (f >= 0) cell(c, "light_wisp_s_gather", f);
      const flare = t - BEAM_FULL;
      if (flare > 0 && flare < 300)
        for (let i = 0; i < 14; i++) {
          const a = (TAU * i) / 14;
          const r = 13 + 13 * ease(flare / 300);
          c.fillStyle = css(SUN[flare < 150 ? 0 : 1]);
          c.fillRect(Math.round(Math.cos(a) * r), Math.round(-24 + Math.sin(a) * r), 1, 1);
        }
    },
  };
}

// -- the Shadow Wraith ------------------------------------------------------

/** It seeps for a moment, rolls over the floor, and stops where it will stand. */
export const SEEPS = 340;
export const ROLLED = 1120;
const RISES: Clip = [
  [4, 110], [5, 210], [6, 90], [5, 90], [7, 110], [8, 110], [9, 110], [10, 110], [11, 110], [12, 100], [13, 80], [14, 170], [15, 100], [16, 70], [17, 1],
];
export const WRAITH_UP = ROLLED + lasts(RISES, 14);

/** The colours of its own smoke, from the edge to the light. */
const MURK = ["#08050f", "#1d1531", "#2a2140", "#4b3a78", "#7a63b4"];
/** A clump with its foot at (x, y); it shrinks as it goes. */
function murk(c: Ctx, x: number, y: number, r: number, kind = 0): void {
  const n = Math.round(r);
  if (n < 1) return;
  const cv = clump(n, kind % 4, MURK);
  c.drawImage(cv, Math.round(x) - (cv.width >> 1), Math.round(y) - cv.height + 3);
}

/** Where the bank of smoke is on its way (0 at the gate .. 1 there). */
export const rolled = (t: number): number => ease((t - SEEPS) / (ROLLED - SEEPS));

/** `gate` is the foot of the shut gate from here, in sprite pixels. */
export function smoke(t: number, gate: Vec2, seed: number): Stand {
  const u = rolled(t);
  const at = { x: gate.x * (1 - u), y: gate.y * (1 - u) };
  const f = t < ROLLED ? Math.floor(t / 105) % 4 : frameAt(RISES, t - ROLLED);
  const burst = t - WRAITH_UP;
  return {
    shake: STILL,
    under: (c) => {
      // Out from under the gate, all along its foot.
      for (let i = 0; i < 15; i++) {
        const born = 40 * i;
        const s = (t - born) / 620;
        if (s <= 0 || s >= 1) continue;
        murk(c, gate.x + (hash(seed + i) - 0.5) * 40 * (0.5 + s), gate.y + 4 + 8 * s, (1 + 4 * Math.sin(Math.PI * Math.min(1, s * 1.1))) * (1 - s * 0.2), i);
      }
      // And what it leaves behind on the way.
      for (let i = 0; i < 18; i++) {
        const v = (i + 0.5) / 18;
        const born = SEEPS + (ROLLED - SEEPS) * (0.12 + 0.82 * v);
        const s = (t - born) / 460;
        if (s <= 0 || s >= 1) continue;
        const w = ease(v);
        murk(c, gate.x * (1 - w) + (hash(seed + i * 3) - 0.5) * 26, gate.y * (1 - w) + (hash(seed + i * 5) - 0.5) * 7 - 3 * s, 4.6 * (1 - s), i);
      }
      if (f >= 12) shadow(c, 0, 0, 14, 5);
    },
    body: (c) => {
      if (t > SEEPS * 0.55) cell(c, "shadow_wraith_s_smoke", f, 0, Math.round(at.x), Math.round(at.y));
      // The rest is flung off when the wings open.
      if (burst > 0)
        for (let i = 0; i < 16; i++) {
          const s = burst / (300 + 200 * hash(seed + i));
          if (s >= 1) continue;
          const a = (TAU * (i + hash(seed + i * 7))) / 16;
          const r = 21 + 24 * ease(s);
          murk(c, Math.cos(a) * r, -26 + Math.sin(a) * r * 0.75 + 10 * s * s, 3.4 * (1 - s), i);
        }
    },
  };
}

// -- the Eclipse Acolyte ----------------------------------------------------

/** Walks from here to here, then stands and lights it. */
export const PRAY_FROM = 220;
export const PRAYED = 1840;
const LIGHTS: Clip = [[8, 150], [9, 90], [10, 90], [11, 150], [12, 130], [13, 230], [14, 120], [15, 150], [16, 90], [17, 1]];
export const SUN_LIT = PRAYED + lasts(LIGHTS, 13);

/** Step of the walk, or what it does when it stands. */
export const prayFrame = (t: number): number => (t < PRAYED ? Math.floor((t - PRAY_FROM) / 125) % 8 : frameAt(LIGHTS, t - PRAYED));

export function pray(c: Ctx, t: number, dark: number, seed: number): void {
  const f = prayFrame(t);
  if (dark < 0.5) shadow(c, 0, -1, 12, 4.2);
  const glow = clamp01((t - SUN_LIT + 130) / 130) * (1 - 0.65 * clamp01((t - SUN_LIT - 200) / 240));
  if (glow > 0) {
    c.save();
    c.globalAlpha = 0.24 * glow;
    c.fillStyle = "#fcd34d";
    for (let v = -7; v <= 7; v++) {
      const half = Math.floor(19 * Math.sqrt(1 - (v / 7.5) ** 2));
      c.fillRect(-half, v, 2 * half + 1, 1);
    }
    c.restore();
  }
  cell(c, "eclipse_acolyte_s_pray", f, dark);
  // Specks of the dark run in to it, and light runs out.
  for (let i = 0; i < 20; i++) {
    const s = (t - PRAYED - 160 - 330 * hash(seed + i * 1.9)) / 300;
    if (s > 0 && s < 1) {
      const a = TAU * hash(seed + i * 5.7);
      const r = 20 * (1 - ease(s));
      c.fillStyle = css(NIGHT[s < 0.5 ? 1 : 2]);
      c.fillRect(Math.round(Math.cos(a) * r), Math.round(-24 + Math.sin(a) * r), 2, 1);
    }
    const o = (t - SUN_LIT) / (260 + 200 * hash(seed + i));
    if (o > 0 && o < 1) {
      const a = (TAU * (i + hash(seed + i))) / 20;
      const r = 7 + 17 * ease(o);
      c.fillStyle = css(SUN[o < 0.3 ? 0 : o < 0.65 ? 1 : 2]);
      c.fillRect(Math.round(Math.cos(a) * r), Math.round(-24 + Math.sin(a) * r), 1, 1);
    }
  }
}

// -- the Eclipse Herald -----------------------------------------------------

export const HALF_FROM = 300;
export const MET = 2350;
/** How far apart they stand when the last strip takes over, sprite pixels. */
export const HALF_GAP = 33;
const JOINS: Clip = [
  [0, 260], [1, 210], [2, 260], [3, 130], [4, 120], [5, 190], [6, 170], [7, 230], [8, 170], [9, 130], [10, 190], [11, 150], [12, 170], [13, 170], [14, 210], [15, 1],
];
export const TOUCH = MET + lasts(JOINS, 2);
export const BLOOMS = MET + lasts(JOINS, 10);

/** One half on its way: `side` is where it comes from. */
export function half(c: Ctx, t: number, side: "w" | "e", dark: number, seed: number): void {
  const night = side === "w";
  shadow(c, 0, 0, 14, 4.5);
  cell(c, night ? "eclipse_herald_dark" : "eclipse_herald_light", Math.floor(t / 130) % 4, dark, 0, Math.round(1.8 * Math.sin(t / 210)));
  // Each leaves a little of itself in the air.
  for (let i = 0; i < 12; i++) {
    const s = (t / 620 + hash(seed + i * 3.1)) % 1;
    c.fillStyle = css((night ? NIGHT : SUN)[s < 0.35 ? 0 : s < 0.7 ? 1 : 2]);
    c.fillRect(Math.round((night ? -1 : 1) * (9 + 39 * s) + (hash(seed + i) - 0.5) * 9), Math.round(-12 - 51 * hash(seed + i * 7.3) + 6 * s), s < 0.5 ? 3 : 2, 1);
  }
}

export function halves(t: number, tone: Rgb, seed: number): Stand {
  const f = frameAt(JOINS, t - MET);
  const bloom = t - BLOOMS;
  return {
    shake: { x: 0, y: bloom > 0 && bloom < 110 ? shiver(t) : 0 },
    under: (c) => {
      if (f < 5) for (const x of [-1, 1]) shadow(c, x * [33, 33, 30, 18, 9][f], 0, 14, 4.5);
      else shadow(c, 0, 0, f < 10 ? 14 : 20, f < 10 ? 4.5 : 6.6);
      for (const [at, reach] of [[TOUCH, 51], [BLOOMS, 111]] as const) {
        const s = (t - at) / 520;
        if (s <= 0 || s >= 1) continue;
        ring(c, 8 + reach * ease(s), SUN[s < 0.4 ? 0 : s < 0.7 ? 1 : 2], 0.35 + 0.4 * s, seed);
        ring(c, 2 + reach * 0.86 * ease(s), NIGHT[s < 0.4 ? 0 : s < 0.7 ? 1 : 2], 0.4 + 0.4 * s, seed + 9);
      }
    },
    body: (c) => {
      cell(c, "eclipse_herald_s_merge", f);
      const spark = t - TOUCH;
      if (spark > 0 && spark < 260)
        for (let i = 0; i < 12; i++) {
          const a = (TAU * i) / 12;
          const r = 3 + 18 * ease(spark / 260);
          c.fillStyle = css((i % 2 ? NIGHT : SUN)[spark < 130 ? 0 : 1]);
          c.fillRect(Math.round(Math.cos(a) * r), Math.round(-42 + Math.sin(a) * r), 2, 1);
        }
      // Feathers of both kinds, let go when the wings burst open.
      if (bloom > 0)
        for (let i = 0; i < 22; i++) {
          const s = bloom / (900 + 500 * hash(seed + i));
          if (s >= 1) continue;
          const side = i % 2 ? 1 : -1;
          const x = side * (18 + 51 * ease(s * 1.6) * (0.4 + 0.6 * hash(seed + i * 3))) + 6 * Math.sin(s * 9 + i);
          const y = -66 * (0.6 + 0.6 * hash(seed + i * 5)) + 66 * s * s;
          c.fillStyle = css(side > 0 ? SUN[i % 4 ? 1 : 2] : NIGHT[i % 4 ? 1 : 0]);
          c.fillRect(Math.round(x), Math.round(y), 5, 2);
          c.fillRect(Math.round(x) + (Math.sin(s * 9 + i) > 0 ? 2 : 0), Math.round(y) + 2, 3, 1);
        }
      dust(c, t, { at: BLOOMS, n: 10, r: 36, color: lit(tone, 1.5), seed, life: 460 });
    },
  };
}

// -- the Eclipse Warden -----------------------------------------------------

const FLIGHT = 130;
/** The three of them: where they strike (from the ground point), and when. */
const ARROWS: readonly { x: number; y: number; at: number }[] = [
  { x: -64, y: 12, at: 520 },
  { x: 62, y: 4, at: 1080 },
  { x: 0, y: 0, at: 1760 },
];
export const ARROW_HITS = ARROWS.map((a) => a.at);
const KNEELS_AT = ARROWS[2].at + 90;
const KNEELS: Clip = [
  [0, 190], [1, 140], [2, 140], [3, 170], [4, 400], [5, 200], [6, 260], [7, 210], [8, 170], [9, 150], [10, 210], [11, 170], [12, 420], [13, 170], [14, 110], [15, 1],
];
const LIFTS = KNEELS_AT + lasts(KNEELS, 11);
export const WARDEN_UP = KNEELS_AT + lasts(KNEELS, 10);

/** How far they lean: sideways for every pixel up, as in the picture. */
const LEAN = 0.19;
/** A streak of gold down out of the sky, with the arrow at its foot. */
function shot(c: Ctx, t: number, a: { x: number; y: number; at: number }, last: boolean): void {
  const s = t - a.at;
  if (s < -FLIGHT) return;
  if (s < 0) {
    const high = SKY * (-s / FLIGHT);
    cell(c, "eclipse_warden_arrow", 0, 0, Math.round(a.x + LEAN * high), Math.round(a.y - high));
  } else if (!last && t < LIFTS + 160) {
    const f = s < 420 ? [1, 2][Math.floor(s / 60) % 2] : 3;
    cell(c, "eclipse_warden_arrow", s < 420 ? f : 3, 0, a.x, a.y);
  }
  // The line it drew in the air thins out and is gone.
  const q = s < 0 ? 0 : s / 340;
  if (q < 1) {
    const foot = s < 0 ? a.y - SKY * (-s / FLIGHT) - 60 : a.y - 56 * (1 - q);
    for (const [w, k] of [[last ? 7 : 5, 2], [last ? 4 : 3, 1], [1, 0]] as const) {
      const wide = Math.round(w * (1 - q));
      if (wide < 1) continue;
      c.fillStyle = css(SUN[k]);
      for (let y = Math.round(foot) - SKY; y < foot; y += 5) c.fillRect(Math.round(a.x + LEAN * (a.y - y - 2)) - (wide >> 1), y, wide, 5);
    }
  }
}

export function arrows(t: number, tone: Rgb, seed: number): Stand {
  const f = t < KNEELS_AT ? -1 : frameAt(KNEELS, t - KNEELS_AT);
  const hits = ARROWS.map((a) => t - a.at);
  const lift = t - LIFTS;
  return {
    shake: { x: 0, y: (hits[0] > 0 && hits[0] < 80) || (hits[1] > 0 && hits[1] < 80) || (hits[2] > 0 && hits[2] < 260) ? 2 * shiver(t) - 1 : 0 },
    under: (c) => {
      ARROWS.forEach((a, i) => {
        const s = hits[i] / 700;
        if (s <= 0) return;
        c.save();
        c.translate(a.x, a.y);
        if (i < 2 && t < LIFTS + 160) shadow(c, 6, 0, 9, 2.4);
        // Light runs out over the stones from where it struck.
        const wide = i === 2 ? 96 : 40;
        if (s < 1)
          for (const k of [0, 0.16]) if (s > k) ring(c, 4 + wide * ease(s - k), SUN[s < 0.35 ? 0 : s < 0.65 ? 1 : 2], 0.2 + 0.6 * s, seed + i * 5 + k * 50);
        // Cracks with light in them, that go out slowly.
        const left = 1 - clamp01((hits[i] - 900) / (i === 2 ? 2400 : 1500));
        if (left > 0)
          for (let j = 0; j < 7; j++) {
            const ang = (TAU * (j + 0.6 * hash(seed + i * 11 + j))) / 7;
            const len = (i === 2 ? 34 : 15) * (0.6 + 0.4 * hash(seed + j)) * Math.min(1, s * 6);
            for (let r = 3; r < len; r++) {
              const bend = 3 * Math.sin(r * 0.4 + j * 2 + i);
              if (r / len > left * 1.2) break;
              c.fillStyle = css(SUN[r / len < 0.4 * left ? 0 : r / len < 0.75 * left ? 2 : 3]);
              c.fillRect(Math.round(Math.cos(ang) * r - Math.sin(ang) * bend * 0.5), Math.round((Math.sin(ang) * r + Math.cos(ang) * bend * 0.5) * 0.42), 1, 1);
            }
          }
        c.restore();
      });
      if (f >= 2) shadow(c, 0, -3, f < 9 ? 34 : 28, f < 9 ? 10 : 8.5);
    },
    body: (c) => {
      if (f >= 0) cell(c, "eclipse_warden_s_kneel", f);
      ARROWS.forEach((a, i) => shot(c, t, a, i === 2));
      ARROWS.forEach((a, i) => {
        grit(c, t, { at: a.at, x: a.x, y: a.y, n: i === 2 ? 20 : 8, colors: [SUN[0], SUN[1], lit(tone, 1.7)], vx: i === 2 ? 130 : 70, vy: i === 2 ? 140 : 80, seed: seed + i * 7, spread: 6 });
        dust(c, t, { at: a.at + 20, x: a.x, y: a.y, n: i === 2 ? 11 : 6, r: i === 2 ? 46 : 18, color: lit(tone, 1.5), seed: seed + i, life: 560 });
      });
      // The third one bursts: sheaves of light stand round him for a breath.
      const b = hits[2] / 520;
      if (b > 0 && b < 1)
        for (let j = 0; j < 13; j++) {
          const x = Math.round((j - 6) * 6.5 + 3 * hash(seed + j));
          const high = (96 - 9 * Math.abs(j - 6)) * Math.sin(Math.PI * Math.min(1, b * 1.25 + 0.1)) * (0.7 + 0.3 * hash(seed + j * 3));
          if (high < 2) continue;
          c.fillStyle = css(SUN[b < 0.3 ? 0 : b < 0.6 ? 1 : 2]);
          c.fillRect(x, Math.round(-high), b < 0.5 ? 2 : 1, Math.round(high));
        }
      // When he lifts the bow the other two let go and fly up into it.
      if (lift > 0)
        for (let i = 0; i < 52; i++) {
          const a = ARROWS[i % 2];
          const s = (lift - 260 * hash(seed + i * 1.3)) / 420;
          if (s <= 0 || s >= 1) continue;
          const w = ease(s);
          const y0 = a.y - 62 * hash(seed + i * 2.7);
          c.fillStyle = css(SUN[s < 0.4 ? 1 : 0]);
          c.fillRect(Math.round(a.x + (0 - a.x) * w + 6 * Math.sin(s * 7 + i)), Math.round(y0 + (-122 - y0) * w - 16 * Math.sin(Math.PI * s)), s < 0.6 ? 2 : 1, 1);
        }
    },
  };
}
