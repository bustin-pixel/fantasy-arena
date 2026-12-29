// ============================================================================
// EntranceVault — how the Sealed Vault comes in (drawn for engine/EntranceFx).
// The user picked every one of these from a list, or put it in their own words.
//
//   sparks  the Arcane Wisp: sparks spin in the air and snap together into it
//   portal  the Imp: climbs out of a ring of blue fire (the Warlock's is red)
//   shade   the Cultist: a shadow with nobody in it slides in and stands up
//   images  the Archmage: the wrong spot, the wrong spot again, and there
//   crash   the Rune Golem: drops from the ceiling, and lights up in the dust
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// The poses are strips from the units' own models (public/arenas/fx); the
// Archmage's are his own clips.
// ============================================================================
import type { Vec2 } from "@/types";
import type { PixelFrame } from "@/assets/imageSprites";
import type { Stand } from "@/engine/EntranceGrove";
import { cell, frameAt } from "@/engine/EntranceWilds";
import { canvas, clamp01, css, dust, ease, grit, hash, lit, shadow, slab, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { BLUE_FIRE, type Fire, fireLight, fireRing, fireSparks, MOUTH } from "@/engine/FireRing";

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

// -- the Arcane Wisp --------------------------------------------------------

const VIOLET: readonly Rgb[] = [[245, 240, 255], [196, 181, 253], [124, 92, 255], [76, 29, 149]];
/** Its middle, above the ground. */
const WISP_UP = 24;
const SPINS = 640;
const SNAP: Clip = [[0, 60], [1, 70], [2, 70], [3, 90], [4, 130], [5, 110], [6, 80], [7, 80], [8, 90], [9, 100], [10, 100], [11, 1]];
const BURSTS = SPINS + lasts(SNAP, 5);

export function sparks(t: number, seed: number): Stand {
  return {
    shake: STILL,
    under: () => {},
    body: (c) => {
      if (t >= SPINS) {
        const s = clamp01((t - SPINS) / 400);
        shadow(c, 0, -1, 2 + 12 * s, 1 + 3.4 * s);
        cell(c, "arcane_wisp_s_gather", frameAt(SNAP, t - SPINS));
      }
      // They come out of nowhere, circle faster and faster, and fall in.
      const SWARM = 18;
      for (let i = 0; i < SWARM; i++) {
        const born = 260 * hash(seed + i * 3.3);
        const q = (t - born) / (SPINS + 170 * hash(seed + i) - born);
        if (q <= 0 || q >= 1) continue;
        const a0 = TAU * hash(seed + i * 7.9);
        const r0 = 20 + 17 * hash(seed + i * 5.1);
        const flat = 0.45 + 0.5 * hash(seed + i * 2.2);
        const at = (v: number): [number, number] => {
          const r = r0 * (1 - v ** 2.4);
          const a = a0 + 2.2 * v + 9 * v ** 2.6;
          return [Math.round(Math.cos(a) * r), Math.round(-WISP_UP + Math.sin(a) * r * flat)];
        };
        const tail = 1 + Math.round(4 * q);
        for (let j = tail; j >= 0; j--) {
          const [x, y] = at(Math.max(0, q - j * 0.022));
          c.fillStyle = css(VIOLET[Math.min(3, j === 0 ? 0 : 1 + Math.floor((2 * j) / tail))]);
          c.fillRect(x, y, j === 0 && i % 3 === 0 ? 2 : 1, 1);
        }
      }
      // And the burst throws a few back out.
      const s = (t - BURSTS) / 360;
      if (s > 0 && s < 1)
        for (let i = 0; i < 14; i++) {
          if (s > 0.6 + 0.4 * hash(seed + i)) continue;
          const a = (TAU * (i + 0.6 * hash(seed + i * 4))) / 14;
          const r = 9 + 22 * (1 - (1 - s) ** 2);
          c.fillStyle = css(VIOLET[s < 0.3 ? 0 : s < 0.6 ? 1 : 2]);
          for (let j = 0; j < 3; j++) c.fillRect(Math.round(Math.cos(a) * (r - j)), Math.round(-WISP_UP + Math.sin(a) * (r - j)), 1, 1);
        }
    },
  };
}

// -- the Imp ----------------------------------------------------------------

const OPENS = 380;
const CLIMB: Clip = [
  [0, 230], [1, 140], [2, 140], [3, 160], [4, 160], [5, 120], [6, 110], [7, 90],
  [8, 90], [9, 90], [10, 110], [11, 130], [12, 80], [13, 80], [14, 1],
];
/** It is out from this frame on, and the ring can go. */
const OUT = 7;
const SHUTS = OPENS + lasts(CLIMB, 8);
const SHUT_MS = 200;

export function portal(t: number, seed: number, fire: Fire = BLUE_FIRE, strip = "imp_s_portal"): Stand {
  const f = frameAt(CLIMB, t - OPENS);
  const open = t < SHUTS ? clamp01(t / 260) : 1 - (t - SHUTS) / SHUT_MS;
  return {
    shake: STILL,
    under: (c) => fireLight(c, open, fire),
    body: (c) => {
      fireRing(c, t, open, fire);
      if (t >= OPENS) {
        if (f >= OUT) shadow(c, 0, -1, 14, 4.4);
        c.save();
        if (f < 5) {
          // Still inside: whatever is not in the mouth is on the other side.
          c.beginPath();
          c.ellipse(0, -MOUTH.up, MOUTH.rx + 0.5, MOUTH.ry + 0.5, 0, 0, TAU);
          c.clip();
        }
        cell(c, strip, f);
        c.restore();
      }
      fireSparks(c, t, fire, seed, 120, SHUTS, SHUTS + SHUT_MS * 0.6);
    },
  };
}

// -- the Cultist ------------------------------------------------------------

const SLIDES = 860;
const RISE: Clip = [
  [0, 70], [1, 70], [2, 70], [3, 80], [4, 100], [5, 100], [6, 80], [7, 80],
  [8, 100], [9, 120], [10, 140], [11, 150], [12, 110], [13, 110], [14, 1],
];
const SHADE = "#07050d";
const SHADE_RIM = "#5b4691";
/** Half the width of somebody in a robe and a tall hood, from the hem up. */
const ROBED = [12, 13, 12, 12, 11, 11, 10, 10, 9, 9, 9, 8, 8, 8, 8, 8, 8, 8, 9, 9, 10, 10, 9, 7, 4, 4, 5, 6, 6, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 0];

/** Somebody's shadow lying on the floor, with its feet on 0,0 and nobody there.
 *  `stand` 0..1: how far it has drawn itself together into a pool. */
function lyingShade(c: Ctx, lean: number, sway: number, stand: number): void {
  const flat = 1 - stand;
  const tall = Math.round(ROBED.length * 0.86 * flat);
  // Row by row on the screen, so that its edges stay clean at any height.
  const row = (v: number): [number, number] => {
    const u = v / Math.max(1, tall);
    const i = Math.min(ROBED.length - 1, Math.floor(u * ROBED.length));
    return [Math.round((lean * u * 19 + Math.sin(u * 4 + sway) * 2 * u) * flat), ROBED[i]];
  };
  for (const rim of [1, 0]) {
    c.fillStyle = rim ? SHADE_RIM : SHADE;
    for (let v = 0; v < tall; v++) {
      const [x, w] = row(v);
      c.fillRect(x - w - rim, -v - rim, 2 * (w + rim) + 1, 1 + 2 * rim);
    }
  }
  if (stand > 0) {
    for (let v = -4; v <= 4; v++) {
      const half = Math.round(13 * stand * Math.sqrt(1 - (v / 4.6) ** 2));
      c.fillStyle = SHADE;
      c.fillRect(-half, v, 2 * half + 1, 1);
    }
  }
}

/** `from`: where it comes in, sprite pixels from the feet. */
export function shade(t: number, from: Vec2, seed: number): Stand {
  const q = ease(t / SLIDES);
  const lean = from.x < 0 ? -1 : 1;
  // It does not walk; it pours along the floor in a long bend.
  const at = (v: number): Vec2 => ({ x: from.x * (1 - v), y: from.y * (1 - v) + Math.sin(v * Math.PI) * 13 * (seed % 2 ? 1 : -1) });
  const f = frameAt(RISE, t - SLIDES);
  const stand = clamp01((t - SLIDES + 170) / 170);
  const gone = ease((t - SLIDES - lasts(RISE, 6)) / 260);
  return {
    shake: STILL,
    under: (c) => {
      if (gone >= 1) return;
      c.save();
      // Out of the dark at the wall, not out of a line.
      c.globalAlpha = Math.min(1, t / 160) * (1 - gone);
      const p = at(q);
      if (q < 1)
        for (let i = 3; i > 0; i--) {
          const b = at(Math.max(0, q - i * 0.05));
          c.globalAlpha = 0.16 * (4 - i) * Math.min(1, t / 160);
          c.fillStyle = SHADE;
          for (let v = -3; v <= 3; v++) {
            const half = Math.round((11 - i * 2) * Math.sqrt(1 - (v / 3.6) ** 2));
            c.fillRect(Math.round(b.x) - half, Math.round(b.y) + v, 2 * half + 1, 1);
          }
        }
      c.globalAlpha = Math.min(1, t / 160) * (1 - gone);
      c.translate(Math.round(p.x), Math.round(p.y));
      lyingShade(c, lean, t / 130, stand);
      c.restore();
    },
    body: (c) => {
      if (t < SLIDES) return;
      if (f >= 6) shadow(c, 0, -1, 12, 4);
      cell(c, "cultist_s_rise", f);
      // Shreds of it come away as the dark drains off.
      for (let i = 0; i < 14; i++) {
        const s = (t - SLIDES - 60 - 620 * hash(seed + i)) / (360 + 260 * hash(seed + i * 3));
        if (s <= 0 || s >= 1) continue;
        const side = i % 2 ? 1 : -1;
        c.fillStyle = s < 0.5 ? SHADE_RIM : "#2c2147";
        c.fillRect(Math.round(side * (9 + 9 * hash(seed + i * 5) + 5 * s)), Math.round(-4 - 34 * hash(seed + i * 7) - 12 * s), 1, s < 0.6 ? 2 : 1);
      }
    },
  };
}

// -- the Archmage -----------------------------------------------------------

/** Blue light, dark to white. */
const ARCANE: readonly Rgb[] = [[30, 58, 138], [59, 130, 246], [147, 197, 253], [239, 246, 255]];
const BLINK = 260;
interface Stay {
  /** Where, from the feet of the real one, in field units. */
  x: number;
  y: number;
  from: number;
  to: number;
}
/** The two wrong ones, then the right one. */
const WRONG: readonly Stay[] = [
  { x: -98, y: -14, from: 260, to: 1130 },
  { x: 98, y: 40, from: 1330, to: 2160 },
];
const THERE = 2380;
const CASTS = THERE + 420;
const CAST_MS = 900;
/** The staff comes down (frame 3 of 8), and the copies go. */
const CLAIMS = CASTS + (CAST_MS * 3) / 8;
const GO_MS = 620;

/** Which way he looks and what he does at one moment. Directions as in
 *  `dir8Index`: 0 is toward the viewer, 4 away, 2 to the right. An attack is
 *  shown from its first picture (phase 0) to its last. */
export type Figure = (dir: number, clip: "idle" | "attack", phase: number) => PixelFrame | null;

const ghosts = new Map<string, HTMLCanvasElement>();
/** One frame of him, washed pale blue (`pale`), with `gone` 0..5 of its pixels
 *  already missing. */
function washed(f: PixelFrame, pale: boolean, gone: number, key: string): HTMLCanvasElement {
  const id = `${key}|${f.sx}|${pale}|${gone}`;
  const have = ghosts.get(id);
  if (have) return have;
  const n = f.cell;
  const { cv, c } = canvas(n, n);
  c.drawImage(f.img, f.sx, 0, n, n, 0, 0, n, n);
  const img = c.getImageData(0, 0, n, n);
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    if (!d[i + 3]) continue;
    const p = i / 4;
    if (hash(p * 1.37) < gone / 5) {
      d[i + 3] = 0;
      continue;
    }
    if (!pale) continue;
    const v = (0.3 * d[i] + 0.55 * d[i + 1] + 0.15 * d[i + 2]) / 255;
    const u = Math.min(2.999, 0.35 + v * 3);
    const [a, b] = [ARCANE[Math.floor(u)], ARCANE[Math.floor(u) + 1]];
    for (let j = 0; j < 3; j++) d[i + j] = a[j] + (b[j] - a[j]) * (u % 1);
  }
  c.putImageData(img, 0, 0);
  if (ghosts.size > 120) ghosts.clear();
  ghosts.set(id, cv);
  return cv;
}

/** The thin shaft he comes and goes through; `s` 0..1. */
function shaft(c: Ctx, s: number, seed: number): void {
  if (s <= 0 || s >= 1) return;
  const wide = Math.round(10 * Math.sin(s * Math.PI));
  for (let y = -99; y <= 0; y++) {
    const edge = y < -75 ? (y + 99) / 24 : 1;
    if (hash(seed + y * 3.1 + Math.floor(s * 6)) > edge) continue;
    c.fillStyle = css(ARCANE[1]);
    c.fillRect(-wide - 1, y, 1, 1);
    c.fillRect(wide + 1, y, 1, 1);
    c.fillStyle = css(ARCANE[wide > 2 ? 2 : 3]);
    c.fillRect(-Math.ceil(wide / 2), y, wide + 1, 1);
    if (wide > 2) {
      c.fillStyle = css(ARCANE[3]);
      c.fillRect(-2, y, 4, 1);
    }
  }
  for (let i = 0; i < 18; i++) {
    const a = (TAU * i) / 18;
    const r = 9 + 22 * s;
    c.fillStyle = css(ARCANE[s < 0.5 ? 3 : 2]);
    c.fillRect(Math.round(Math.cos(a) * r), Math.round(-1 + Math.sin(a) * r * 0.36), 2, 1);
  }
}

function blit(c: Ctx, f: PixelFrame, pale: boolean, gone: number, key: string): void {
  if (gone >= 5) return;
  if (!pale && gone <= 0) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
  else c.drawImage(washed(f, pale, Math.max(0, Math.round(gone)), key), -f.ax, -f.ay);
}

export interface Apparition {
  /** From the real one's feet, in field units. */
  x: number;
  y: number;
  under: (c: Ctx) => void;
  body: (c: Ctx) => void;
}
const COPY = 0.72;

/** Everybody who looks like him at `t`: two copies, and in the end himself. */
export function images(t: number, seed: number, figure: Figure): Apparition[] {
  const idle = (t / 1000) % 1;
  const seen: Apparition[] = [];
  WRONG.forEach((w, i) => {
    if (t < w.from - 90) return;
    const age = t - w.from;
    // The first time he comes out with his back to everybody. The second time
    // he is looking at a wall. Each time he turns, and thinks better of it.
    const turned = age > 470;
    const dir = turned ? 0 : i === 0 ? 4 : 2;
    const left = t >= w.to;
    const fading = clamp01((t - CLAIMS - i * 90) / GO_MS);
    if (fading >= 1) return;
    seen.push({
      x: w.x,
      y: w.y,
      under: (c) => {
        if (age > 60 && fading < 0.5) shadow(c, 0, -1, left ? 12 : 18, left ? 3.8 : 6);
      },
      body: (c) => {
        const f = figure(dir, "idle", left ? 0 : idle);
        if (f && age > 0) {
          const coming = 5 * (1 - clamp01(age / BLINK));
          c.save();
          if (left) c.globalAlpha *= COPY;
          blit(c, f, left || age < BLINK * 0.6, left ? 5 * fading : coming, `m${dir}`);
          c.restore();
        }
        shaft(c, (age + 90) / (BLINK + 90), seed + i);
        shaft(c, (t - w.to + 60) / BLINK, seed + i + 5);
        // A copy comes apart from the top down, and what is left of it goes home.
        if (fading > 0)
          for (let j = 0; j < 34; j++) {
            const s = (t - CLAIMS - i * 90 - 260 * hash(seed + j)) / 460;
            if (s <= 0 || s >= 1) continue;
            const x0 = (hash(seed + j * 3) - 0.5) * 36;
            const y0 = -9 - 63 * hash(seed + j * 5);
            const go = s * s;
            c.fillStyle = css(ARCANE[s < 0.6 ? 3 : 2]);
            c.fillRect(Math.round(x0 - Math.sign(w.x) * 46 * go), Math.round(y0 - 12 * s), 1, 1);
          }
      },
    });
  });
  if (t > THERE - 90) {
    const age = t - THERE;
    const casting = t >= CASTS && t < CASTS + CAST_MS;
    seen.push({
      x: 0,
      y: 0,
      under: (c) => {
        if (age > 40) shadow(c, 0, -1, 20, 6.8);
        // His circle writes itself under him: this one is real.
        const q = ease((t - CLAIMS) / 260) * (1 - ease((t - CLAIMS - 620) / 420));
        if (q <= 0) return;
        c.save();
        c.globalAlpha = q;
        for (const [r, n, tone] of [[37, 124, 2], [30, 92, 1]] as const)
          for (let i = 0; i < n * clamp01((t - CLAIMS) / 260); i++) {
            const a = (TAU * i) / n + t / 1500;
            c.fillStyle = css(ARCANE[i % 7 === 0 ? 3 : tone]);
            c.fillRect(Math.round(Math.cos(a) * r), Math.round(-1 + Math.sin(a) * r * 0.4), 1, 1);
          }
        for (let i = 0; i < 8; i++) {
          const a = (TAU * i) / 8 - t / 1100;
          const [x, y] = [Math.round(Math.cos(a) * 33.5), Math.round(-1 + Math.sin(a) * 13.4)];
          c.fillStyle = css(ARCANE[3]);
          c.fillRect(x - 1, y, 3, 1);
          c.fillRect(x, y - 1, 1, i % 2 ? 3 : 2);
        }
        c.restore();
      },
      body: (c) => {
        const f = casting ? figure(0, "attack", (t - CASTS) / CAST_MS) : figure(0, "idle", idle);
        if (f && age > 0) blit(c, f, age < BLINK * 0.6, 5 * (1 - clamp01(age / BLINK)), `r${casting}`);
        shaft(c, (age + 90) / (BLINK + 90), seed + 9);
      },
    });
  }
  return seen;
}

// -- the Rune Golem ---------------------------------------------------------

const RUNE: readonly Rgb[] = [[214, 244, 255], [125, 211, 252], [56, 189, 248]];
/** Something is coming down; then it is there. */
const FALLS = 1330;
export const LANDS = 1640;
const DROP = 340;
const RISES: Clip = [
  [2, 130], [3, 150], [4, 520], [5, 170], [6, 150], [7, 160], [8, 210], [9, 270], [10, 200], [11, 180], [12, 180], [13, 200],
  [14, 110], [15, 110], [16, 110], [14, 110], [15, 110], [16, 110], [17, 160], [18, 140], [19, 1],
];
const KINDLES = LANDS + lasts(RISES, 5);
const STANDS = LANDS + lasts(RISES, 11);
const BLAZES = LANDS + lasts(RISES, 14);
const BLAZE_MS = 660;
/** The floor gives way in the first moment. */
export const craterAt = (t: number): number => (t < LANDS ? 0 : 0.5 + 0.5 * clamp01((t - LANDS) / 80));
/** Pale stone dust, whatever the floor. */
const POWDER: Rgb = [146, 158, 176];

/** The floor where it came down: beaten in, cracked far out, slabs on end round
 *  the edge. Behind its feet, or (`front`) before them. */
export function craterArt(tone: Rgb, q: number, seed: number, front: boolean): HTMLCanvasElement {
  const [W, H] = [240, 120];
  const { cv, c } = canvas(W, H);
  c.translate(W / 2, H / 2);
  const [rx, ry] = [45 * q, 18.5 * q];
  if (!front) {
    for (let y = -Math.ceil(ry) - 2; y <= ry + 2; y++) {
      for (let x = -Math.ceil(rx) - 2; x <= rx + 2; x++) {
        const w = 1 + 0.07 * Math.sin(Math.atan2(y * 2.4, x) * 7 + seed);
        const e = Math.hypot(x / rx, y / ry) / w;
        if (e >= 1) continue;
        const wall = y < 0 && Math.hypot(x / rx, (y - 4) / ry) / w > 1;
        const low = y > 0 && Math.hypot(x / rx, (y + 1.6) / ry) / w > 1;
        c.fillStyle = css(lit(tone, wall ? 0.34 : low ? 1.5 : e < 0.55 && (x + y) & 1 ? 0.56 : 0.72));
        c.fillRect(x, y, 1, 1);
      }
    }
    const crack = (a0: number, r0: number, x0: number, y0: number, len: number, k: number, wide: number): void => {
      let [x, y, a] = [x0 + Math.cos(a0) * r0, y0 + Math.sin(a0) * r0 * 0.44, a0];
      for (let s = 0; s < len; s++) {
        if (s % 8 === 0) a = a0 + (hash(k + s) - 0.5) * 1.5;
        x += Math.cos(a);
        y += Math.sin(a) * 0.5;
        const n = s < len * 0.35 ? wide : s < len * 0.75 ? 2 : 1;
        c.fillStyle = css(lit(tone, 1.55));
        c.fillRect(Math.round(x), Math.round(y) + n - (n > 1 ? 1 : 0), 1, 1);
        c.fillStyle = css(lit(tone, 0.24));
        c.fillRect(Math.round(x), Math.round(y) - 1, 1, n);
        if (wide > 2 && s === Math.floor(len * 0.4)) crack(a0 + (hash(k) < 0.5 ? 0.8 : -0.8), 0, x, y, len * 0.42, k + 3, 2);
      }
    };
    for (let i = 0; i < 11; i++) {
      const k = seed + i * 13;
      crack((TAU * (i + 0.6 * hash(k))) / 11, 12, 0, 0, (44 + 46 * hash(k + 2)) * q, k, 3);
    }
  }
  const N = 19;
  for (let i = 0; i < N; i++) {
    const k = seed + i * 4.7;
    const a = (TAU * (i + 0.7 * hash(k))) / N;
    if (Math.sin(a) > 0.12 !== front) continue;
    const big = hash(k + 1);
    const far = 1.02 + 0.2 * hash(k + 2);
    slab(c, Math.round(Math.cos(a) * rx * far), Math.round(Math.sin(a) * ry * far), 3 + 6 * big, 2 + 3.4 * big * (0.5 + 0.5 * hash(k + 3)), 4 + Math.floor(2 * hash(k + 4)), TAU * hash(k + 5), big > 0.6 ? 4 : 2, tone, k);
  }
  return cv;
}

export function crash(t: number, tone: Rgb, seed: number): Stand {
  const near = clamp01(t / FALLS);
  const fell = clamp01((t - FALLS) / (LANDS - FALLS));
  const f = t < LANDS ? (Math.floor(t / 90) % 2 ? 1 : 0) : frameAt(RISES, t - LANDS);
  const blaze = t > BLAZES && t < BLAZES + BLAZE_MS;
  const hit = t - LANDS;
  return {
    // Feet in the dust: a hard knock, a step for each knee, and the roar.
    shake: { x: hit > 0 && hit < 260 ? shiver(t) * 2 : blaze && t < BLAZES + 330 ? shiver(t) : 0, y: hit > 0 && hit < 420 ? (hit < 140 ? 3 : 1) * (shiver(t) * 2 - 1) : t > STANDS && t < STANDS + 120 ? shiver(t) : 0 },
    under: (c) => {
      if (t < LANDS) {
        // A shadow with an edge that hardens, and dust coming down in it.
        const r = 8 + 34 * ease(near) + 4 * fell;
        c.fillStyle = `rgba(0,0,0,${(0.16 + 0.24 * near).toFixed(2)})`;
        const ry = r * 0.36;
        for (let v = -Math.floor(ry); v <= ry; v++) {
          const half = Math.round(r * Math.sqrt(Math.max(0, 1 - (v / ry) ** 2)));
          c.fillRect(-half, v, half * 2 + 1, 1);
        }
        c.fillStyle = `rgba(0,0,0,${(0.22 + 0.2 * near).toFixed(2)})`;
        for (let v = -Math.floor(ry * 0.66); v <= ry * 0.66; v++) {
          const half = Math.round(r * 0.7 * Math.sqrt(Math.max(0, 1 - (v / (ry * 0.66)) ** 2)));
          c.fillRect(-half, v, half * 2 + 1, 1);
        }
      }
      if (blaze) {
        // One ring of light over the floor, no flash.
        const s = (t - BLAZES) / BLAZE_MS;
        for (let i = 0; i < 170; i++) {
          if (hash(i * 3.7) < 0.22 + s * 0.6) continue;
          const a = (TAU * i) / 170;
          const r = 30 + 86 * (1 - (1 - s) ** 2);
          c.fillStyle = css(RUNE[s < 0.3 ? 0 : s < 0.65 ? 1 : 2]);
          c.fillRect(Math.round(Math.cos(a) * r), Math.round(-2 + Math.sin(a) * r * 0.42), 2, 1);
        }
      }
    },
    body: (c) => {
      // The ceiling lets go first: sand, then small stones.
      for (let i = 0; i < 26; i++) {
        const at = 120 + 1150 * hash(seed + i * 3.9);
        const s = (t - at) / 420;
        if (s <= 0 || s >= 1 || t > LANDS + 80) continue;
        const x = Math.round((hash(seed + i * 7.3) - 0.5) * 78);
        const y = Math.round((hash(seed + i * 1.7) - 0.5) * 18 - 300 * (1 - s * s));
        c.fillStyle = css(lit(POWDER, i % 3 ? 0.75 : 1.1));
        c.fillRect(x, y, i % 5 === 0 ? 2 : 1, i % 5 === 0 ? 2 : 3);
      }
      for (let i = 0; i < 7; i++)
        grit(c, t, { at: 520 + 130 * i, x: (hash(seed + i * 7.3) - 0.5) * 60, y: (hash(seed + i) - 0.5) * 12, n: 3, colors: [POWDER, lit(POWDER, 0.7)], vx: 26, vy: 40, seed: seed + i, spread: 2, lie: 260 });
      if (t < FALLS) return;
      if (t >= LANDS) shadow(c, 0, -3, f < 11 ? 42 : 36, f < 11 ? 12 : 10);
      cell(c, "rune_golem_s_crash", f, 0, 0, t < LANDS ? -Math.round(DROP * (1 - fell * fell)) : 0);
      if (t < LANDS) {
        // The air it pushes before it.
        c.fillStyle = css(lit(tone, 1.9));
        for (let i = 0; i < 9; i++) c.fillRect(-40 + i * 10, Math.round(-DROP * (1 - fell * fell) - 120 - 30 * hash(seed + i)), 1, 14);
        return;
      }
      for (let i = 0; i < 3; i++)
        dust(c, t, { at: LANDS + i * 60, n: 13, r: 52 + i * 22, color: lit(POWDER, 0.92 - 0.16 * i), seed: seed + i * 5, life: 760 + 180 * i, up: 14 });
      grit(c, t, { at: LANDS, n: 34, colors: [POWDER, lit(tone, 1.9), lit(tone, 1.2)], vx: 190, vy: 190, seed, spread: 30, lie: 900 });
      // Sand still runs off it while the light finds its way.
      for (let i = 0; i < 24; i++) {
        const s = (t - LANDS - 500 - 1900 * hash(seed + i * 2.1)) / 520;
        if (s <= 0 || s >= 1) continue;
        c.fillStyle = css(lit(POWDER, 0.95));
        c.fillRect(Math.round((hash(seed + i * 5.7) - 0.5) * 74), Math.round(-78 * hash(seed + i * 9) * (1 - s * s)), 1, 2);
      }
      for (let i = 0; i < 18; i++) {
        const s = (t - KINDLES - 1500 * hash(seed + i)) / 700;
        if (s <= 0 || s >= 1) continue;
        c.fillStyle = css(RUNE[s < 0.4 ? 0 : s < 0.7 ? 1 : 2]);
        c.fillRect(Math.round((hash(seed + i * 4.1) - 0.5) * 80), Math.round(-20 - 60 * hash(seed + i * 6.3) - 30 * s), 1, 1);
      }
      dust(c, t, { at: STANDS, n: 9, r: 40, color: lit(POWDER, 0.7), seed: seed + 3 });
    },
  };
}
