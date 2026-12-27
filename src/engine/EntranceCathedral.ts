// ============================================================================
// EntranceCathedral — how the Fallen Cathedral comes in (drawn for
// engine/EntranceFx). All picked by the user:
//
//   storm    the Heretic Zealot: the doors fly open and it storms in, knife high
//   wail     the Grave Chorister: cold mist, then it floats up through the floor
//   glide    the Gargoyle: a winged shadow circles, grows, and lands on all fours
//   plunge   the Penitent: falls from the sky trailing burning feathers, stays
//            down, and pulls itself up on its crook
//   descend  Seraphiel: feathers first, then he sinks down in gold, and the gold
//            goes out when his feet touch the floor
//
// Drawings of their time `t` (ms), in whole sprite pixels round the feet. The
// poses are strips from the units' own models (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import type { Stand } from "@/engine/EntranceGrove";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { canvas, clamp01, clump, css, dust, ease, grit, hash, lit, picture, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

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

const EMBER: readonly Rgb[] = [[255, 240, 190], [255, 176, 72], [214, 88, 30], [96, 40, 26]];
const HOLY: readonly Rgb[] = [[255, 252, 236], [253, 226, 150], [232, 176, 75], [158, 108, 44]];
const CHAR: readonly Rgb[] = [[74, 61, 82], [44, 34, 52], [24, 18, 28]];
const COLD: readonly Rgb[] = [[232, 240, 255], [157, 184, 255], [92, 112, 160], [52, 62, 92]];

/** A feather with its middle at (x, y), rocking as it falls. */
function feather(c: Ctx, x: number, y: number, rock: number, body: Rgb, tip: Rgb): void {
  const [u, v] = [Math.round(x), Math.round(y)];
  const s = rock > 0 ? 1 : -1;
  c.fillStyle = css(lit(body, 0.55));
  c.fillRect(u - 2, v + 1, 5, 1);
  c.fillStyle = css(body);
  c.fillRect(u - 2, v, 4, 1);
  c.fillRect(u - 2 * s, v + (Math.abs(rock) > 0.5 ? -1 : 0), 2, 1);
  c.fillStyle = css(tip);
  c.fillRect(u + 2 * s, v, 1, 1);
}

// -- the Heretic Zealot -----------------------------------------------------

export const DOORS = 150;
const BRAKES: Clip = [[6, 110], [7, 100], [8, 110], [9, 110], [10, 70], [11, 1]];
const BRAKE_MS = lasts(BRAKES);

/** How far along its run it is (0..1), and the frame. */
export function storm(t: number, total: number): { u: number; f: number; stop: number } {
  const stop = total - BRAKE_MS - 60;
  const q = clamp01((t - stop) / 230);
  // It is right behind the doors as they fly open: it is what threw them open.
  const u = t < stop ? 0.1 + 0.76 * clamp01((t - DOORS) / (stop - DOORS)) : 0.86 + 0.14 * (1 - (1 - q) ** 2);
  return { u, f: t < stop ? Math.floor(t / 62) % 6 : frameAt(BRAKES, t - stop), stop };
}

/** What the doors throw out when they hit the wall (at the way's foot). */
export function slammed(c: Ctx, t: number, seed: number): void {
  dust(c, t, { at: DOORS, x: -22, y: 0, n: 6, r: 16, color: [96, 92, 104], seed, life: 420 });
  dust(c, t, { at: DOORS, x: 22, y: 0, n: 6, r: 16, color: [96, 92, 104], seed: seed + 3, life: 420 });
  grit(c, t, { at: DOORS, n: 9, y: -14, colors: [[132, 92, 58], [84, 56, 38], [176, 132, 84]], vx: 80, vy: 60, seed, spread: 22, lie: 260 });
}

// -- the Grave Chorister ----------------------------------------------------

const COMES_UP: Clip = [
  [0, 200], [1, 130], [2, 100], [3, 110], [4, 130], [5, 140], [6, 90], [7, 90], [8, 90], [9, 90], [10, 130], [11, 120], [12, 110], [13, 110], [12, 110], [13, 110], [14, 100], [15, 1],
];
const COMES_AT = 260;
export const WAILS = COMES_AT + lasts(COMES_UP, 12);
const COMES_END = COMES_AT + lasts(COMES_UP);

/** Close together: with more contrast it is a ring of stones. */
const MIST = ["", "#93a1bf", "#a6b3cd", "#bac6db", "#d3dceb"];
let bank: ReturnType<typeof canvas> | null = null;
/** A bank of mist, low over the floor: clumps that turn slowly round the spot,
 *  seen through as one. */
function mist(c: Ctx, t: number, strength: number, seed: number, front: boolean): void {
  if (strength <= 0) return;
  bank ??= canvas(120, 60);
  bank.c.clearRect(0, 0, 120, 60);
  const all = Array.from({ length: 24 }, (_, i) => {
    const a = (TAU * (i + 0.7 * hash(seed + i))) / 24 + t / 2600;
    const out = 5 + 25 * hash(seed + i * 5);
    return {
      i,
      x: Math.cos(a) * out * (0.55 + 0.45 * strength),
      y: Math.sin(a) * out * 0.34 - 1.6 * Math.sin(t / 420 + i * 2),
      r: Math.round((2.4 + 3 * hash(seed + i * 3)) * (1.2 - out / 60) * strength),
    };
  }).filter((m) => m.y > 0 === front && m.r > 0);
  for (const m of all.sort((a, b) => a.y - b.y)) {
    const cv = clump(m.r, m.i % 4, MIST);
    bank.c.drawImage(cv, Math.round(60 + m.x) - (cv.width >> 1), Math.round(36 + m.y) - cv.height + 6);
  }
  c.save();
  c.globalAlpha = 0.4;
  c.drawImage(bank.cv, -60, -36);
  c.restore();
}

export function wail(t: number, seed: number): Stand {
  const f = t < COMES_AT ? -1 : frameAt(COMES_UP, t - COMES_AT);
  const strength = ease(t / 420) * (1 - ease((t - COMES_END + 330) / 330));
  return {
    shake: STILL,
    under: (c) => {
      // Between the stones it is lighter than it should be.
      const glow = ease(t / 300) * (1 - ease((t - WAILS) / 400));
      if (glow > 0)
        for (let j = 0; j < 9; j++) {
          const a = (TAU * (j + 0.5 * hash(seed + j))) / 9;
          const len = (9 + 12 * hash(seed + j * 3)) * glow;
          for (let r = 2; r < len; r++) {
            const bend = 2.4 * Math.sin(r * 0.5 + j * 2.4);
            c.fillStyle = css(COLD[r < len * 0.4 ? 0 : r < len * 0.75 ? 1 : 2]);
            c.fillRect(Math.round(Math.cos(a) * r - Math.sin(a) * bend), Math.round((Math.sin(a) * r + Math.cos(a) * bend) * 0.42), 1, 1);
          }
        }
      mist(c, t, strength, seed, false);
      if (f >= 10) shadow(c, 0, 0, 9, 3);
    },
    body: (c) => {
      if (f >= 0) cell(c, "grave_chorister_s_rise", f);
      mist(c, t, strength, seed, true);
      // The wail: thin broken rings, out from the mouth.
      for (let r = 0; r < 4; r++) {
        const s = (t - WAILS - 105 * r) / 420;
        if (s <= 0 || s >= 1) continue;
        const rad = 7 + 26 * s;
        const n = Math.round(rad * 3);
        c.fillStyle = css(COLD[s < 0.35 ? 0 : s < 0.7 ? 1 : 2]);
        for (let i = 0; i < n; i++) {
          const a = (TAU * i) / n;
          if (Math.abs(Math.cos(a)) < 0.45 || hash(i * 1.9 + r) < s * 0.7) continue;
          c.fillRect(Math.round(Math.cos(a) * rad), Math.round(-34 + Math.sin(a) * rad * 0.9), 1, 1);
        }
      }
    },
  };
}

// -- the Gargoyle -----------------------------------------------------------

const CIRCLES = 1380;
export const GLIDE_LANDS = 1640;
const LANDS_ON: Clip = [[3, 90], [4, 150], [5, 130], [6, 190], [7, 260], [8, 130], [9, 100], [10, 110], [11, 90], [12, 80], [13, 1]];
/** The strip of its shadow, by heading: s, se, e, ne, n, nw, w, sw. */
const HEADINGS = 8;

export function glide(t: number, tone: Rgb, seed: number): Stand {
  const turn = seed % 2 ? 1 : -1;
  // One full circle and a bit, closing in on the spot.
  const u = clamp01(t / CIRCLES);
  const spot = (v: number) => {
    const a = turn * (TAU * 1.15 * v) + seed;
    const r = 78 * (1 - v) ** 0.8;
    return { x: Math.cos(a) * r, y: Math.sin(a) * r * 0.6 };
  };
  const p = spot(u);
  const q = spot(Math.min(1, u + 0.02));
  const drop = clamp01((t - CIRCLES + 60) / (GLIDE_LANDS - CIRCLES + 60));
  const f = t < GLIDE_LANDS - 90 ? Math.floor(t / 110) % 2 : t < GLIDE_LANDS ? 2 : frameAt(LANDS_ON, t - GLIDE_LANDS);
  const hit = t - GLIDE_LANDS;
  return {
    shake: { x: 0, y: hit > 0 && hit < 170 ? 2 * shiver(t) - 1 : 0 },
    under: (c) => {
      const img = picture("gargoyle_shadow");
      if (t < GLIDE_LANDS && img) {
        const n = img.height;
        // Straight on at the end; higher up it is smaller and fainter.
        const head = u > 0.96 ? 0 : (Math.round((Math.PI / 2 - Math.atan2((q.y - p.y) / 0.6, q.x - p.x)) / (TAU / 8)) + 16) % HEADINGS;
        const size = Math.round(n * (0.8 + 0.3 * u + 0.25 * drop));
        c.save();
        // The Cathedral's floors are dark: any fainter and nobody sees it circle.
        c.globalAlpha = (0.46 + 0.18 * u + 0.1 * drop) * Math.min(1, t / 160);
        c.drawImage(img, head * n, 0, n, n, Math.round(p.x - size / 2), Math.round(p.y - size / 2), size, size);
        c.restore();
      } else shadow(c, 0, -1, t < GLIDE_LANDS + 420 ? 26 : 17, t < GLIDE_LANDS + 420 ? 7.5 : 5.4);
      // Stones break where it comes down.
      if (hit > 0)
        for (let j = 0; j < 8; j++) {
          const a = (TAU * (j + 0.6 * hash(seed + j))) / 8;
          const len = (11 + 13 * hash(seed + j * 3)) * Math.min(1, hit / 80);
          c.fillStyle = css(lit(tone, 0.45));
          for (let r = 5; r < len; r++) c.fillRect(Math.round(Math.cos(a) * r + 1.6 * Math.sin(r * 0.6 + j)), Math.round(Math.sin(a) * r * 0.42), 1, 1);
        }
    },
    body: (c) => {
      if (drop > 0) cell(c, "gargoyle_s_land", f, 0, 0, hit >= 0 ? 0 : -Math.round(330 * (1 - drop) ** 1.4));
      dust(c, t, { at: GLIDE_LANDS, n: 12, r: 44, color: lit(tone, 1.55), seed, life: 640 });
      dust(c, t, { at: GLIDE_LANDS + lasts(LANDS_ON, 8), n: 6, r: 22, y: -16, color: [150, 140, 126], seed: seed + 4, life: 420 });
      grit(c, t, { at: GLIDE_LANDS, n: 14, colors: [[143, 135, 124], [87, 83, 78], lit(tone, 1.6)], vx: 110, vy: 100, seed, spread: 20, lie: 520 });
    },
  };
}

// -- the Penitent -----------------------------------------------------------

const FALLS_AT = 260;
export const PLUNGED = 900;
const KNEELS: Clip = [
  [3, 120], [4, 190], [5, 340], [6, 340], [5, 340], [7, 260], [8, 190], [9, 210], [10, 260], [11, 220], [12, 260], [13, 220], [14, 220], [15, 260], [16, 120], [17, 1],
];
export const HALO_LIT = PLUNGED + lasts(KNEELS, 15);

export function plunge(t: number, tone: Rgb, seed: number): Stand {
  const u = clamp01((t - FALLS_AT) / (PLUNGED - FALLS_AT));
  // It comes down across the sky, from the upper right.
  const off = (v: number) => ({ x: 120 * (1 - v), y: -400 * (1 - v) });
  const p = off(u);
  const f = t < FALLS_AT + 260 ? Math.floor(t / 90) % 2 : t < PLUNGED ? (t > PLUNGED - 150 ? 2 : Math.floor(t / 90) % 2) : frameAt(KNEELS, t - PLUNGED);
  const hit = t - PLUNGED;
  return {
    shake: { x: 0, y: hit > 0 && hit < 200 ? 2 * shiver(t) - 1 : 0 },
    under: (c) => {
      if (hit < 0) shadow(c, 0, -1, 7.5 + 21 * u, 2.7 + 5.4 * u);
      else {
        // Scorched where it struck; the edge glows a while.
        const cool = clamp01(hit / 3200);
        for (let i = 0; i < 270; i++) {
          const a = TAU * hash(seed + i * 1.1);
          const r = 51 * Math.sqrt(hash(seed + i * 2.3)) * Math.min(1, hit / 90);
          c.fillStyle = r > 36 && hash(i) > cool ? css(EMBER[hash(i * 3) > cool ? 1 : 2]) : css(lit(tone, 0.42));
          c.fillRect(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * 0.42), 2, 1);
        }
        shadow(c, 0, -1, f < 11 ? 36 : 22, f < 11 ? 10 : 7);
      }
    },
    body: (c) => {
      // The tail it draws: fire near it, then burnt feathers that stay up there.
      for (let i = 0; i < 90; i++) {
        const v = hash(seed + i * 1.7);
        const born = FALLS_AT + (PLUNGED - FALLS_AT) * v;
        const s = (t - born) / (180 + 260 * hash(seed + i));
        if (s <= 0 || s >= 1) continue;
        const at = off(v);
        const k = s < 0.25 ? 0 : s < 0.5 ? 1 : s < 0.8 ? 2 : 3;
        const size = Math.max(1, Math.round(6 * (1 - s)));
        c.fillStyle = css(EMBER[k]);
        c.fillRect(Math.round(at.x + (hash(seed + i * 5) - 0.5) * 33 * (0.5 + s)), Math.round(at.y - 39 + (hash(seed + i * 7) - 0.5) * 30), size, size);
      }
      if (t > FALLS_AT) cell(c, "penitent_s_fall", f, 0, Math.round(p.x), Math.round(p.y));
      dust(c, t, { at: PLUNGED, n: 20, r: 72, color: lit(tone, 1.5), seed, life: 700 });
      grit(c, t, { at: PLUNGED, n: 16, colors: [EMBER[1], EMBER[2], CHAR[1]], vx: 180, vy: 180, seed, spread: 27, lie: 420 });
      for (let i = 0; i < 20; i++) {
        const v = 0.3 + 0.7 * hash(seed + i * 2.1);
        const born = FALLS_AT + (PLUNGED - FALLS_AT) * v;
        const at = off(v);
        const s = (t - born) / (1500 + 1300 * hash(seed + i * 3.1));
        if (s <= 0 || s >= 1) continue;
        const rock = Math.sin(s * 11 + i);
        const y = at.y * 0.55 - 30 + (33 - at.y * 0.55) * s;
        feather(c, at.x * 0.8 + (hash(seed + i) - 0.5) * 105 + 10 * rock, Math.min(3, y), rock, CHAR[i % 2], EMBER[s < 0.5 ? 1 : s < 0.8 ? 2 : 3]);
      }
      // The halo comes back, cold.
      const h = t - HALO_LIT;
      if (h > 0 && h < 420)
        for (let i = 0; i < 16; i++) {
          const a = (TAU * i) / 16;
          const r = 12 + 21 * ease(h / 420);
          c.fillStyle = css(COLD[h < 200 ? 0 : 1]);
          c.fillRect(Math.round(Math.cos(a) * r), Math.round(-80 + Math.sin(a) * r * 0.5), 1, 1);
        }
    },
  };
}

// -- Seraphiel --------------------------------------------------------------

const SINKS_AT = 620;
export const TOUCHES = 3250;
const DARKENS: Clip = [[4, 190], [5, 330], [6, 150], [7, 150], [8, 150], [9, 150], [10, 200], [11, 280], [12, 420], [13, 340], [14, 220], [15, 150], [16, 110], [17, 1]];
export const HALO_CRACKS = TOUCHES + lasts(DARKENS, 11);
export const BEATS_WINGS = TOUCHES + lasts(DARKENS, 14);
const HIGH = 360;

export function descend(t: number, tone: Rgb, seed: number): Stand {
  const u = clamp01((t - SINKS_AT) / (TOUCHES - SINKS_AT));
  // Slower and slower, as if the floor were not good enough.
  const h = Math.round(HIGH * (1 - u) ** 1.7);
  const f = t < TOUCHES ? Math.floor(t / 190) % 4 : frameAt(DARKENS, t - TOUCHES);
  const holy = 1 - clamp01((t - TOUCHES - lasts(DARKENS, 6)) / 700);
  const gust = t - BEATS_WINGS;
  return {
    shake: { x: 0, y: gust > 0 && gust < 160 ? 2 * shiver(t) - 1 : 0 },
    under: (c) => {
      // The light he brings lies on the floor before he does.
      const strength = ease((t - 500) / 1200) * holy;
      if (strength > 0) {
        c.save();
        for (const [r, a] of [[70, 0.12], [50, 0.14], [30, 0.18]] as const) {
          c.globalAlpha = a * strength;
          c.fillStyle = "#fde68a";
          const wide = r * (0.55 + 0.45 * u);
          const ry = wide * 0.42;
          for (let v = -Math.floor(ry); v <= ry; v++) {
            const half = Math.floor(wide * Math.sqrt(Math.max(0, 1 - (v / ry) ** 2)));
            c.fillRect(-half, v - 2, 2 * half + 1, 1);
          }
        }
        c.restore();
      }
      if (u > 0.35) shadow(c, 0, -3, 12 + 20 * clamp01((u - 0.35) / 0.65), 4 + 5.5 * clamp01((u - 0.35) / 0.65));
      // Where he stands it goes out: a dark ring runs over the stones.
      const s = (t - TOUCHES - lasts(DARKENS, 6)) / 900;
      if (s > 0 && s < 1)
        for (const [k, col] of [[0, CHAR[2]], [0.1, CHAR[1]]] as const) {
          const rad = 10 + 96 * ease(s - k);
          const n = Math.round(rad * 2.6);
          c.fillStyle = css(col);
          for (let i = 0; i < n; i++) {
            if (hash(i * 2.9 + k * 70) < 0.2 + s * 0.6) continue;
            const a = (TAU * i) / n;
            c.fillRect(Math.round(Math.cos(a) * rad), Math.round(-2 + Math.sin(a) * rad * 0.42), 3, 2);
          }
        }
    },
    body: (c) => {
      // The feathers come first, white and gold; the last ones are black.
      for (let i = 0; i < 46; i++) {
        const born = 5200 * hash(seed + i * 1.31) - 200;
        const s = (t - born) / (1700 + 1100 * hash(seed + i * 3.7));
        if (s <= 0 || s >= 1) continue;
        const rock = Math.sin(s * 10 + i * 2);
        const x = (hash(seed + i * 5.9) - 0.5) * 190 + 9 * rock;
        const y = -230 + 236 * s;
        const gold = born + 500 < TOUCHES;
        if (i % 2 === 0) feather(c, x, Math.min(4, y), rock, gold ? HOLY[1] : CHAR[0], gold ? HOLY[0] : EMBER[2]);
      }
      if (t > SINKS_AT) cell(c, "fallen_seraph_s_sink", f, 0, 0, -h);
      for (let i = 0; i < 46; i++) {
        if (i % 2 === 0) continue;
        const born = 5200 * hash(seed + i * 1.31) - 200;
        const s = (t - born) / (1700 + 1100 * hash(seed + i * 3.7));
        if (s <= 0 || s >= 1) continue;
        const rock = Math.sin(s * 10 + i * 2);
        const gold = born + 500 < TOUCHES;
        feather(c, (hash(seed + i * 5.9) - 0.5) * 190 + 9 * rock, Math.min(9, -226 + 236 * s), rock, gold ? HOLY[2] : CHAR[1], gold ? HOLY[0] : EMBER[1]);
      }
      // Gold runs off him as it goes out.
      for (let i = 0; i < 50; i++) {
        const born = TOUCHES + 520 + 900 * hash(seed + i * 2.1);
        const s = (t - born) / (420 + 300 * hash(seed + i));
        if (s <= 0 || s >= 1) continue;
        c.fillStyle = css(HOLY[s < 0.3 ? 0 : s < 0.6 ? 1 : s < 0.85 ? 2 : 3]);
        c.fillRect(Math.round((hash(seed + i * 4.3) - 0.5) * 70), Math.round(-110 * (1 - (born - TOUCHES - 520) / 1400) * hash(seed + i * 8.3) - 14 * (1 - s) + 12 * s * s), 1, s < 0.5 ? 2 : 1);
      }
      grit(c, t, { at: HALO_CRACKS, y: -114, n: 9, colors: [HOLY[1], HOLY[2]], vx: 50, vy: 40, seed, spread: 14 });
      dust(c, t, { at: BEATS_WINGS + 60, x: -34, n: 9, r: 40, color: lit(tone, 1.5), seed, life: 640 });
      dust(c, t, { at: BEATS_WINGS + 60, x: 34, n: 9, r: 40, color: lit(tone, 1.5), seed: seed + 6, life: 640 });
      if (gust > 0)
        for (let i = 0; i < 40; i++) {
          const s = (gust - 120 * hash(seed + i)) / (520 + 380 * hash(seed + i * 3));
          if (s <= 0 || s >= 1) continue;
          const side = i % 2 ? 1 : -1;
          c.fillStyle = css(EMBER[s < 0.3 ? 0 : s < 0.6 ? 1 : 2]);
          c.fillRect(Math.round(side * (22 + 74 * ease(s) * (0.4 + 0.6 * hash(i * 7)))), Math.round(-30 - 76 * hash(i * 5) + 22 * s * s), s < 0.5 ? 2 : 1, 1);
        }
    },
  };
}
