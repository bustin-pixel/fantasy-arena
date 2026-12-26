// ============================================================================
// Sparks, flashes and embers: everything that flies in the Smithy. Each effect
// is a plain function of how long ago it started, so a dropped frame never
// leaves anything hanging.
// ============================================================================

import { dot, ellipse, noise, rect, type Ctx, type Ink } from "@/components/pixel/kit";

const HOT: Ink[] = ["D", "F", "F", "E", "E", "f", "e"];
const hot = (i: number): Ink => HOT[Math.max(0, Math.min(6, i))];

/** How long a blow's sparks last. */
export const SPARKS = 0.8;
/** A blow on the anvil at (x, y), `a` seconds ago: streaks off both sides of
 *  the billet, then a shower. `force` 1 is a plain blow; better work flies
 *  further and thicker. */
export function sparks(g: Ctx, x: number, y: number, a: number, seed: number, force = 1): void {
  if (a < 0 || a > SPARKS) return;
  const r = noise(seed);
  const HALF = 11;
  if (a < 0.15) {
    const f = Math.floor(a * 20 + 0.01);
    for (let i = 0; i < 10; i++) {
      const side = i % 2 ? 1 : -1;
      const th = 0.03 + 0.85 * r() * r() + (i < 2 ? 0 : 0.08);
      const from = HALF - 1 + f * 6;
      const len = [13, 10, 5][f] * (0.45 + 0.75 * r()) * (1 - th * 0.4);
      for (let q = 0; q < len; q++) {
        rect(g, x + side * Math.cos(th) * (from + q), y + 1 - Math.sin(th) * (from + q), q < len * 0.35 && f < 2 ? 2 : 1, 1, q < len * 0.35 ? "D" : q < len * 0.7 ? "F" : "E");
      }
    }
    if (f < 2) {
      for (let i = -HALF - 4; i <= HALF + 4; i++) {
        if (Math.abs(i) <= HALF - 2) continue;
        dot(g, x + i, y + 1, "D");
        dot(g, x + i, y + 2, "F");
      }
    }
  }
  for (let i = 0; i < 46 * force; i++) {
    const th = -Math.PI * (0.04 + 0.92 * r());
    const v = (50 + 130 * r()) * (0.75 + 0.25 * force);
    const life = a / (0.28 + 0.5 * r());
    if (life >= 1) continue;
    const vx = Math.cos(th) * v;
    const vy = Math.sin(th) * v * 0.92;
    const at = (b: number): [number, number] => [Math.round(x + Math.sign(vx) * HALF * (a < 0.25 ? 0.9 : 0.75) + vx * b), Math.round(y + vy * b + 150 * b * b)];
    const age = Math.floor(life * 7);
    dot(g, ...at(Math.max(0, a - 0.03)), hot(age + 3));
    dot(g, ...at(Math.max(0, a - 0.015)), hot(age + 1));
    const [px, py] = at(a);
    const big = life < 0.45 && i % 3 === 0 ? 2 : 1;
    rect(g, px, py, big, big, hot(age));
  }
}

/** Embers drifting up off a fire that fills (x - x + w, y). */
export function drift(g: Ctx, t: number, x: number, y: number, w: number, h: number, n: number, seed: number): void {
  const r = noise(seed);
  for (let i = 0; i < n; i++) {
    const T = [2, 2.667, 4][Math.floor(r() * 3)];
    const k = ((t + r() * T) % T) / T;
    const sx = x + r() * w;
    const sway = 2 + r() * 4;
    const turns = 1 + Math.floor(r() * 3);
    const climb = 0.5 + r() * 0.5;
    if (k < 0.03) continue;
    dot(g, sx + Math.sin(k * turns * 6.28 + i) * sway, y - k * h * climb, k < 0.35 ? "F" : k < 0.6 ? "E" : k < 0.8 ? "f" : "e");
  }
}

export const FLASH = 0.2;
/** Two pieces becoming one: a four-pointed star, `a` seconds ago. */
export function burst(g: Ctx, x: number, y: number, a: number): void {
  if (a < 0 || a >= FLASH) return;
  const s = a < 0.05 ? 18 : a < 0.1 ? 25 : a < 0.15 ? 18 : 10;
  for (let i = -s; i <= s; i++) {
    const e = 1 - Math.abs(i) / s;
    const h = Math.round(s * 0.85 * e * e * e);
    const q = Math.min(h, Math.round(s * 0.4 * e * e));
    rect(g, x + i, y - h, 1, h * 2 + 1, h < 2 ? "E" : "F");
    if (q > 0) rect(g, x + i, y - q, 1, q * 2 + 1, "D");
  }
}

/** A soft round light. */
export function halo(g: Ctx, x: number, y: number, r: number, c: Ink, heart: Ink): void {
  ellipse(g, x, y, r, r, c, 4);
  ellipse(g, x, y, Math.round(r * 0.72), Math.round(r * 0.72), c, 2);
  ellipse(g, x, y, Math.round(r * 0.42), Math.round(r * 0.42), heart, 2);
}

/** Glints coming and going round a finished piece. */
export function twinkle(g: Ctx, t: number, x: number, y: number, n: number, reach: number, c: Ink = "F"): void {
  const r = noise(5);
  for (let i = 0; i < n; i++) {
    const k = (t * 1.25 + r()) % 1;
    const th = r() * 6.28;
    const px = x + Math.cos(th) * reach;
    const py = y + Math.sin(th) * (reach - 2);
    if (k >= 0.5) continue;
    if (k > 0.15 && k < 0.35) for (const [p, q] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dot(g, px + p, py + q, c);
    dot(g, px, py, "D");
  }
}

/** A ring opening out from a piece that has gone up a whole quality. */
export function ring(g: Ctx, x: number, y: number, a: number, c: Ink): void {
  if (a < 0 || a > 0.5) return;
  const r = 14 + a * 62;
  const n = Math.round(r * 3);
  for (let i = 0; i < n; i++) {
    if (a > 0.25 && i % 2) continue;
    const th = (i / n) * 6.283;
    const w = a < 0.2 ? 2 : 1;
    rect(g, x + Math.cos(th) * r, y + Math.sin(th) * r * 0.9, w, w, c);
  }
}

/** Something thrown in the fire: it roars up out of the hearth's mouth. */
export function flare(g: Ctx, x: number, y: number, a: number): void {
  if (a < 0 || a > 0.7) return;
  if (a < 0.3) halo(g, x, y, Math.round(10 + a * 40), "E", "F");
  const r = noise(23);
  for (let i = 0; i < 40; i++) {
    const life = a / (0.3 + 0.4 * r());
    const v = 26 + 70 * r();
    const th = -Math.PI * (0.18 + 0.64 * r());
    const wide = (r() - 0.5) * 22;
    if (life >= 1) continue;
    const s = life < 0.4 && i % 3 === 0 ? 2 : 1;
    rect(g, x + wide + Math.cos(th) * v * a, y + 4 + Math.sin(th) * v * a, s, s, hot(Math.floor(life * 7)));
  }
}

/** Light drawn into the work while he gathers himself for the last blow, `k` of
 *  the way to it. */
export function gather(g: Ctx, x: number, y: number, k: number, c: Ink): void {
  if (k < 0 || k > 1) return;
  const r = noise(61);
  for (let i = 0; i < 34; i++) {
    const th = r() * 6.283;
    const start = r() * 0.75;
    const far = 26 + r() * 26;
    const b = (k - start) / 0.25;
    if (b < 0 || b >= 1) continue;
    const d = far * (1 - b * b) + 6;
    for (let q = 0; q < 4; q++) dot(g, x + Math.cos(th) * (d + q * 1.6), y + Math.sin(th) * (d + q * 1.6) * 0.8, q === 0 ? "D" : c);
  }
}

/** Beams standing behind a legendary piece: they grow out once and stay put. */
export function rays(g: Ctx, x: number, y: number, a: number, left: number, c: Ink): void {
  const grow = Math.min(1, a / 0.35, Math.max(0, left / 0.25));
  if (a < 0 || grow <= 0) return;
  for (let i = 0; i < 12; i++) {
    const th = (i / 12) * 6.283 + 0.13;
    const long = (i % 2 ? 25 : 34) * grow;
    for (let d = 12; d < long; d++) {
      const k = d / long;
      if (k > 0.55 && Math.floor(d) % 2) continue;
      dot(g, x + Math.cos(th) * d, y + Math.sin(th) * d * 0.92, k < 0.5 ? "F" : c);
    }
  }
}

/** How long the smoke of a failure hangs about. */
export const SMOKE = 1.3;
/** The metal has gone dead: grey smoke off the anvil, `a` seconds ago. */
export function smoke(g: Ctx, x: number, y: number, a: number, seed: number): void {
  if (a < 0 || a > SMOKE) return;
  const r = noise(seed);
  for (let i = 0; i < 15; i++) {
    const side = (r() - 0.5) * 34;
    const late = r() * 0.3;
    const life = (a - late) / (0.55 + 0.45 * r());
    const size = 3 + r() * 5;
    const climb = 20 + r() * 26;
    if (life < 0 || life >= 1) continue;
    const c: Ink = life < 0.3 ? "6" : life < 0.6 ? "5" : "4";
    const px = x + side * (1 + life * 0.5) + Math.sin(life * 4 + i) * 2;
    const py = y - 3 - climb * life;
    const s = Math.round(size * (0.7 + life * 0.7));
    ellipse(g, px, py, s, s, c, life < 0.35 ? 1 : life < 0.65 ? 2 : 4);
    if (life < 0.35) ellipse(g, px - 1, py - 1, Math.max(1, s - 2), Math.max(1, s - 2), "D", 4);
  }
}
