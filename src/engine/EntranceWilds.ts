// ============================================================================
// EntranceWilds — how the Wilds' beasts come in (drawn for engine/EntranceFx).
//
//   leap    the Dire Wolf: eyes in the trees, then it jumps the edge
//   roar    the Grizzly: lopes in, rears up, lets everybody know
//   charge  the Razorback: through its way at a gallop, skids to a stop
//   howl    the Dire Alpha: red eyes in the dark, stalks out, calls the pack
//   wake    the Apex Beast: the mound in the middle was asleep
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// The poses are strips from the units' own models (public/arenas/fx).
// ============================================================================
import type { Vec2 } from "@/types";
import { canvas, clamp01, css, dust, ease, grit, hash, lit, picture, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

const EARTH: Rgb = [90, 68, 50];
const EARTH_DK: Rgb = [58, 42, 30];

/** Which frame of a list of [frame, ms] is up at `t`; the last one stays. */
export function frameAt(clip: readonly (readonly [number, number])[], t: number): number {
  let u = t;
  for (const [f, ms] of clip) {
    if (u < ms) return f;
    u -= ms;
  }
  return clip[clip.length - 1][0];
}

const scratch = new Map<number, ReturnType<typeof canvas>>();
/** One cell of a strip, feet on 0,0; `dark` is how far it stands in the dark. */
export function cell(c: Ctx, name: string, f: number, dark = 0, x = 0, y = 0): void {
  const img = picture(name);
  if (!img) return;
  const n = img.height;
  let src: CanvasImageSource = img;
  let sx = f * n;
  if (dark > 0.02) {
    let s = scratch.get(n);
    if (!s) scratch.set(n, (s = canvas(n, n)));
    s.c.globalCompositeOperation = "copy";
    s.c.drawImage(img, f * n, 0, n, n, 0, 0, n, n);
    s.c.globalCompositeOperation = "source-atop";
    s.c.fillStyle = `rgba(11,9,13,${dark})`;
    s.c.fillRect(0, 0, n, n);
    src = s.cv;
    sx = 0;
  }
  c.drawImage(src, sx, 0, n, n, Math.round(x) - n / 2, Math.round(y) - (n - 8), n, n);
}

/** Two eyes, a pixel or a few each, that blink now and then. */
export function eyes(c: Ctx, t: number, x: number, y: number, seed: number, glow: Rgb, gap = 3, size = 1): void {
  if ((Math.floor(t / 80) + seed) % 13 === 0) return;
  for (const s of [-1, 1]) {
    const ex = Math.round(x + (s * gap) / 2 - size / 2);
    c.fillStyle = css(lit(glow, 0.45));
    c.fillRect(ex - 1, y - 1, size + 2, size + 1);
    c.fillStyle = css(glow);
    c.fillRect(ex, y, size, size);
  }
}

/** A cry you can see: broken rings running out over the ground. */
function cry(c: Ctx, t: number, at: number, ms: number, y: number, reach: number, color: Rgb): void {
  for (let r = 0; r * 210 < ms - 260; r++) {
    const u = (t - at - r * 210) / 620;
    if (u <= 0 || u >= 1) continue;
    const rad = 10 + reach * ease(u);
    c.fillStyle = `rgba(${color[0]},${color[1]},${color[2]},${(0.85 * (1 - u)).toFixed(2)})`;
    const n = Math.round(rad * 2);
    for (let i = 0; i < n; i++) {
      if (hash(i * 3.7 + r) < 0.35) continue;
      const a = (TAU * i) / n;
      c.fillRect(Math.round(Math.cos(a) * rad), Math.round(y + Math.sin(a) * rad * 0.42), u < 0.6 ? 2 : 1, u < 0.3 ? 2 : 1);
    }
  }
}

const shiver = (t: number) => (Math.floor(t / 60) % 2 ? 1 : 0);

// -- the Dire Wolf ----------------------------------------------------------

export const LURK = 430;
const SPRING = 90;
const FLIGHT = 460;
const LEAP_H = 30;
/** Where the eye is in the crouch, from the feet. */
const EYE = { x: 22, y: -17 };

export interface Shot {
  /** Where the feet are now, from the landing point, in sprite pixels. */
  x: number;
  y: number;
  draw: (c: Ctx) => void;
}
/** `from` is where the edge of the trees is, seen from the landing point.
 *  `trees`: real ones stand there, and shake by themselves (engine/Thicket):
 *  until it jumps there is nothing of it to be seen but the eyes. */
export function leap(t: number, from: Vec2, green: Rgb, tone: Rgb, seed: number, trees = false): Shot {
  const w = from.x < 0;
  const strip = w ? "dire_wolf_e_leap" : "dire_wolf_w_leap";
  const u = clamp01((t - LURK - SPRING) / FLIGHT);
  const x = from.x * (1 - u);
  const y = from.y * (1 - u);
  const up = LEAP_H * Math.sin(Math.PI * u);
  const land = LURK + SPRING + FLIGHT;
  const f = t < LURK ? 0 : t < LURK + SPRING ? 1 : u < 0.2 ? 2 : u < 0.42 ? 3 : u < 0.7 ? 4 : u < 1 ? 5 : t < land + 130 ? 6 : 7;
  const leaf: Rgb[] = [lit(green, 1.5), lit(green, 1.1), lit(green, 0.7)];
  return {
    x,
    y,
    draw: (c) => {
      if (t < LURK) {
        // Still among the trees: eyes first, then a darker dark round them.
        if (!trees) {
          c.save();
          c.globalAlpha *= ease((t - 120) / 260);
          cell(c, strip, 0, 0.88 - 0.25 * (t / LURK), from.x, from.y);
          c.restore();
        }
        // (With no body to be seen they belong in among the branches.)
        const out = trees ? 7 : EYE.x;
        if (t > 40) eyes(c, t, from.x + (w ? out : -out - 1), from.y + EYE.y, seed, [246, 190, 74], 2);
      } else {
        shadow(c, x, y, u > 0 && u < 1 ? 15 : 18, u > 0 && u < 1 ? 4 : 5);
        cell(c, strip, f, 0.6 * (1 - clamp01((t - LURK) / 200)), x, y - up);
      }
      if (!trees) grit(c, t, { at: 120, x: from.x, y: from.y - 24, n: 5, colors: leaf, vx: 16, vy: 26, g: 130, seed, spread: 8, lie: 260 });
      if (!trees) grit(c, t, { at: LURK + 20, x: from.x, y: from.y - 14, n: 12, colors: leaf, vx: 40, vy: 62, g: 190, seed: seed + 5, spread: 12, lie: 420 });
      dust(c, t, { at: land, n: 7, r: 21, color: lit(tone, 1.45), seed, life: 420 });
    },
  };
}

// -- the Grizzly ------------------------------------------------------------

/** He is in his place by then, still on all fours. */
export const LOPE = 1700;
const REAR = [[0, 110], [1, 110], [2, 100], [3, 100], [4, 90], [5, 90], [4, 90], [5, 90], [4, 90], [5, 90], [6, 100], [7, 1]] as const;
/** Up on its hind legs its feet are drawn this far off the ground: set down. */
const REARED = [0, 0, 5, 4, 4, 4, 6, 0];
const ROARS = LOPE + 420;
const DROPS = ROARS + 540 + 60;

export function roar(t: number, tone: Rgb, seed: number): { under: (c: Ctx) => void; body: (c: Ctx) => void; shake: Vec2 } {
  const f = frameAt(REAR, t - LOPE);
  return {
    under: (c) => cry(c, t, ROARS, 540, 0, 62, lit(tone, 2.1)),
    body: (c) => {
      shadow(c, 0, -1, 19, 6);
      cell(c, "grizzly_s_rear", f, 0, 0, REARED[f]);
      dust(c, t, { at: LOPE, y: 2, n: 6, r: 20, color: lit(tone, 1.4), seed });
      dust(c, t, { at: DROPS + 40, y: 2, n: 10, r: 30, color: lit(tone, 1.4), seed: seed + 4 });
      grit(c, t, { at: DROPS + 40, n: 10, colors: [lit(tone, 1.5), EARTH], vx: 60, vy: 70, seed, spread: 14, lie: 300 });
    },
    shake: { x: 0, y: t > DROPS + 40 && t < DROPS + 160 ? shiver(t) : 0 },
  };
}

// -- the Razorback ----------------------------------------------------------

/** How far along its run it is (0..1), and the frame, `left` ms before the end. */
export function gallop(t: number, total: number, start = 260): { u: number; f: number; skid: number } {
  const stop = total - 420;
  const skid = clamp01((t - stop) / 300);
  // Flat out, then sliding to a stop over the last fifth of the way.
  const u = t < stop ? 0.8 * clamp01((t - start) / (stop - start)) : 0.8 + 0.2 * (1 - (1 - skid) ** 2);
  return { u, f: t < stop ? Math.floor(t / 65) % 4 : skid < 1 ? 4 : 5, skid };
}
export function furrow(c: Ctx, t: number, total: number, back: Vec2, tone: Rgb, seed: number): void {
  const stop = total - 420;
  for (let i = 0; i < 4; i++) dust(c, t, { at: stop + i * 60, x: back.x * (0.9 - i * 0.24), y: back.y * (0.9 - i * 0.24), n: 5, r: 11, color: lit(tone, 1.7), seed: seed + i, life: 460 });
  grit(c, t, { at: stop + 40, n: 12, x: -back.x * 0.15, y: -back.y * 0.15, colors: [lit(tone, 1.5), EARTH, EARTH_DK], vx: 46, vy: 74, seed, spread: 12, lie: 320 });
}

// -- the Dire Alpha ---------------------------------------------------------

/** Eyes only, then he comes, and by then he stands there. */
export const PROWL = 860;
export const PROWLED = 2450;
const HOWL = [[1, 210], [2, 130], [3, 130], [4, 95], [5, 95], [6, 95], [4, 95], [5, 95], [6, 95], [4, 95], [5, 95], [6, 95], [4, 95], [5, 95], [6, 95], [7, 150], [8, 460], [9, 1]] as const;
const CALLS = PROWLED + 440;
const CALLED = CALLS + 1140;

export function howl(t: number, tone: Rgb): { under: (c: Ctx) => void; body: (c: Ctx) => void; shake: Vec2; pack: number } {
  const f = frameAt(HOWL, t - PROWLED);
  return {
    under: (c) => cry(c, t, CALLS, 1140, -4, 150, lit(tone, 2.3)),
    body: (c) => {
      shadow(c, 0, -3, 32, 10);
      cell(c, "dire_alpha_s_howl", f);
      dust(c, t, { at: CALLED + 150, y: 3, n: 9, r: 40, color: lit(tone, 1.4), seed: 5 });
    },
    shake: { x: t > CALLS && t < CALLS + 260 ? shiver(t) : 0, y: 0 },
    pack: t < CALLS + 250 ? 0 : t < CALLED + 500 ? 1 : 0,
  };
}
/** The pack answers from the trees: eye pairs, one after the other. */
export const PACK = [-118, -52, 30, 96, 168, 236].flatMap((y, i) => [
  { side: -1, y, at: i * 90 },
  { side: 1, y: y + 24, at: i * 90 + 45 },
]);
export const packSince = (t: number) => t - CALLS - 250;

// -- the Apex Beast ---------------------------------------------------------

const SWELLS = 640;
const WAKE = [
  [0, 300], [1, 300], [0, 200], [1, 260], [2, 460], [3, 250], [4, 200], [5, 200],
  [6, 110], [7, 110], [6, 110], [7, 110], [8, 160],
  [9, 95], [10, 95], [9, 95], [10, 95], [9, 95], [10, 95], [9, 95], [10, 95], [9, 95], [10, 95], [11, 1],
] as const;
const STANDS = SWELLS + 300 + 300 + 200 + 260 + 460 + 250;
const SHEDS = STANDS + 400;
const BELLOWS = SHEDS + 440 + 160;

export function wake(t: number, tone: Rgb, seed: number): { under: (c: Ctx) => void; body: (c: Ctx) => void; shake: Vec2 } {
  const f = t < SWELLS ? 0 : frameAt(WAKE, t - SWELLS);
  const up = ease(t / SWELLS);
  const bits: Rgb[] = [EARTH, lit(tone, 1.4), EARTH_DK, [74, 92, 50]];
  return {
    under: (c) => {
      // The ground it broke when it swelled up, left lying round it.
      c.fillStyle = css(EARTH_DK);
      for (let i = 0; i < 44; i++) {
        const a = (TAU * i) / 44 + hash(seed + i) * 0.1;
        const r = (36 + 9 * hash(seed + i * 2.3)) * (0.6 + 0.4 * up);
        c.fillStyle = css(lit(i % 3 ? EARTH : tone, 0.7 + 0.5 * hash(i)));
        const s = i % 4 ? 2 : 3;
        c.fillRect(Math.round(Math.cos(a) * r), Math.round(-8 + Math.sin(a) * r * 0.4), s, s - 1);
      }
      cry(c, t, BELLOWS, 950, -4, 110, lit(tone, 2.2));
    },
    body: (c) => {
      shadow(c, 0, -5, 34 * up, 11 * up);
      if (up < 1) {
        // Pushed up from below: what is still under is not drawn yet.
        c.save();
        c.beginPath();
        c.rect(-80, -120, 160, 122);
        c.clip();
        cell(c, "apex_beast_s_wake", 0, 0, shiver(t), Math.round(44 * (1 - up)));
        c.restore();
      } else cell(c, "apex_beast_s_wake", f, 0, 0, f === 8 ? 9 : f === 9 || f === 10 ? 7 : 0);
      grit(c, t, { at: 60, n: 18, colors: bits, vx: 70, vy: 90, seed, spread: 30, lie: 500 });
      grit(c, t, { at: 330, n: 14, colors: bits, vx: 60, vy: 80, seed: seed + 3, spread: 30, lie: 500 });
      grit(c, t, { at: STANDS - 200, y: -26, n: 12, colors: bits, vx: 50, vy: 40, seed: seed + 6, spread: 22, lie: 300 });
      for (let i = 0; i < 4; i++)
        grit(c, t, { at: SHEDS + i * 110, y: -34, n: 13, colors: bits, vx: 110, vy: 70, seed: seed + 11 + i, spread: 20, lie: 420 });
      dust(c, t, { at: 80, n: 12, r: 42, color: lit(tone, 1.4), seed });
    },
    shake: {
      x: t > BELLOWS && t < BELLOWS + 360 ? shiver(t) : 0,
      y: t < 420 ? shiver(t) : 0,
    },
  };
}
