// ============================================================================
// The map as the player knows it: lands they have reached in the light of the
// moon, the next one in the dark, and everything beyond that under cloud. The
// mountains at the top stay under cloud until the Burning Rift opens, with
// something glowing red in there.
// ============================================================================

import type { TrailNode } from "@/data/atlasLayout";
import { dot, ellipse, icon, ICONS, rect, text, type Ctx, type Ink } from "@/components/pixel/kit";
import type { Vec2 } from "@/types";
import { placeAt, stones } from "./atlasPlan";
import { TORN, WORLD } from "./atlasSheets";
import { MARK } from "./panelArt";

const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const at = (a: number, b: number, s: number) => {
  const v = Math.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453;
  return v - Math.floor(v);
};
/** Smooth noise for every pixel, its corners worked out once each. */
function haze(w: number, h: number, left: number, up: number, sx: number, sy: number, seed: number): Float32Array {
  const [i0, j0] = [Math.floor(-left / sx), Math.floor(-up / sy)];
  const n = Math.ceil(w / sx) + 3;
  const m = Math.ceil(h / sy) + 3;
  const c = Float32Array.from({ length: n * m }, (_, k) => at(i0 + (k % n), j0 + Math.floor(k / n), seed));
  const out = new Float32Array(w * h);
  const ease = (t: number) => t * t * (3 - 2 * t);
  for (let y = 0; y < h; y++) {
    const fy = (y - up) / sy;
    const j = Math.floor(fy);
    const v = ease(fy - j);
    for (let x = 0; x < w; x++) {
      const fx = (x - left) / sx;
      const i = Math.floor(fx);
      const u = ease(fx - i);
      const k = (j - j0) * n + i - i0;
      const a = c[k] + (c[k + 1] - c[k]) * u;
      out[y * w + x] = a + (c[k + n] + (c[k + n + 1] - c[k + n]) * u - a) * v;
    }
  }
  return out;
}

const kept = new Map<string, HTMLCanvasElement>();
/** From this row up the clouds lie on the mountains, their edge not a straight one. */
const CLOUDS_FROM = -14;
/** The land under `nodes` as they stand, the size of its picture (whose first
 *  column is `left` of the phone's 195); `clear`: nothing hides the mountains any more.
 *  The last few are kept. */
export function country(nodes: readonly TrailNode[], land: HTMLImageElement, fog: HTMLImageElement, left: number, clear: boolean): HTMLCanvasElement {
  const key = `${left}|${clear ? "" : "~"}|${nodes.map((n) => `${n.id}${n.uncharted ? "?" : n.state[0]}`).join()}`;
  const had = kept.get(key);
  if (had) return had;
  const [w, h] = [land.width, land.height];
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d", { willReadFrequently: true })!;
  const spots = (f: (n: TrailNode) => boolean | undefined) => nodes.filter(f).map((n) => placeAt(n.id));
  const beyond = spots((n) => n.uncharted);
  const next = spots((n) => n.state === "locked" && !n.uncharted);
  const open = spots((n) => n.state !== "locked");
  if (beyond.length || next.length || !clear) {
    g.drawImage(fog, 0, 0);
    const F = g.getImageData(0, 0, w, h).data;
    g.drawImage(land, 0, 0);
    const img = g.getImageData(0, 0, w, h);
    const D = img.data;
    const [big, fine] = [haze(w, h, left, WORLD.up, 26, 20, 3), haze(w, h, left, WORLD.up, 10, 8, 7)];
    const near = (L: Vec2[], x: number, y: number) => {
      let best = 999;
      for (const p of L) best = Math.min(best, Math.hypot((x - p.x) * 0.62, y - p.y + 20));
      return best;
    };
    for (let j = 0; j < h; j++) {
      const y = j - WORLD.up;
      for (let k = 0; k < w; k++) {
        const x = k - left;
        const i = (j * w + k) * 4;
        const n = big[j * w + k] * 0.6 + fine[j * w + k] * 0.4;
        const b = BAYER[(y & 3) * 4 + (k & 3)];
        const under = clear || y > 12 ? 0 : (CLOUDS_FROM - y) / 14 + (n - 0.5) * 2.4 - b * 0.5;
        if (under > 0) {
          const a = under > 0.5 ? 0.96 : 0.84;
          for (let e = 0; e < 3; e++) D[i + e] = D[i + e] * (1 - a) + F[i + e] * a;
          continue;
        }
        if (!beyond.length && !next.length) continue;
        const [dOpen, dNext] = [near(open, x, y), near(next, x, y)];
        if (next.length && (dOpen - dNext) / 16 + (n - 0.5) * 1.4 > b * 0.8 - 0.2) {
          const m = (D[i] + D[i + 1] + D[i + 2]) / 3;
          D[i] = (D[i] * 0.35 + m * 0.65) * 0.5 + 2;
          D[i + 1] = (D[i + 1] * 0.35 + m * 0.65) * 0.5 + 4;
          D[i + 2] = (D[i + 2] * 0.35 + m * 0.65) * 0.5 + 10;
        }
        if (!beyond.length) continue;
        const f = (Math.min(dOpen, dNext) - near(beyond, x, y)) / 20 + (n - 0.5) * 2 - 0.1;
        if (f <= b * 0.7) continue;
        const a = f > 0.8 ? 0.88 : 0.78;
        for (let e = 0; e < 3; e++) D[i + e] = D[i + e] * (1 - a) + F[i + e] * a;
      }
    }
    g.putImageData(img, 0, 0);
  } else g.drawImage(land, 0, 0);
  kept.set(key, c);
  for (const old of kept.keys()) {
    if (kept.size <= 3) break;
    kept.delete(old);
  }
  return c;
}

/** What glows under the clouds while the mountain is whole, on the columns and rows of TORN: red in
 *  the hollows between the puffs, brighter the darker they are. */
const GLOW: readonly (readonly number[])[] = [[44, 14, 22], [92, 22, 24], [150, 40, 26], [208, 78, 34]];
export function underCloud(g: Ctx, fog: HTMLImageElement, left: number): void {
  const [x0, w, h] = [Math.max(TORN.x, -left), TORN.w, TORN.h];
  g.drawImage(fog, -(x0 + left), -(TORN.y + WORLD.up));
  const img = g.getImageData(0, 0, w, h);
  const D = img.data;
  const edge = haze(w, h, -x0, -TORN.y, 12, 9, 5);
  for (let j = 0; j < h; j++) {
    const y = j + TORN.y;
    for (let k = 0; k < w; k++) {
      const x = k + x0;
      const i = (j * w + k) * 4;
      // Hottest low over the pass, where it will tear.
      const far = Math.hypot((x - 47) / 52, (y + 60) / (y < -60 ? 50 : 34));
      const puff = (D[i] + D[i + 1] + D[i + 2]) / 210;
      const v = 1.15 - far - puff * 0.62 + (edge[j * w + k] - 0.5) * 0.5 + (BAYER[(y & 3) * 4 + (k & 3)] - 0.5) * 0.16;
      const step = v < 0.04 ? -1 : v < 0.26 ? 0 : v < 0.52 ? 1 : v < 0.82 ? 2 : 3;
      if (step >= 0) for (let e = 0; e < 3; e++) D[i + e] = GLOW[step][e];
      D[i + 3] = step < 0 ? 0 : 255;
    }
  }
  g.putImageData(img, 0, 0);
}

/** One stone of the road: gold where the player has been, dull ahead. */
export function stone(g: Ctx, { x, y }: Vec2, lit: boolean): void {
  const [X, Y] = [Math.round(x), Math.round(y)];
  rect(g, X - 2, Y - 1, 4, 3, "k");
  rect(g, X - 1, Y - 1, 2, 2, lit ? "F" : "4");
  if (lit) rect(g, X - 1, Y, 2, 1, "G");
}
export function stoneRow(g: Ctx, line: readonly Vec2[], lit: boolean, start?: number, end?: number): void {
  for (const p of stones(line, start, end)) stone(g, p, lit);
}

const SKULL = [".DDDDD.", "DDDDDDD", "DkkDkkD", "DkkDkkD", "DDDkDDD", ".DCDCD.", ".D.D.D."];
const FLOOR_INK: Record<TrailNode["state"], [rim: Ink, face: Ink]> = { completed: ["L", "J"], current: ["G", "x"], locked: ["3", "1"] };
/** Half its size: the lair's is the bigger one. */
export const floorSize = (boss: boolean) => (boss ? 9 : 7);
/** A floor on a dungeon's path: ticked, waiting or barred; the lair's a skull. */
export function floorMark(g: Ctx, x: number, y: number, state: TrailNode["state"], boss: boolean): void {
  const r = floorSize(boss);
  const [rim, face] = FLOOR_INK[state];
  ellipse(g, x, y + 2, r + 2, r, "K", 1);
  ellipse(g, x, y, r + 1, r + 1, "k", 1);
  ellipse(g, x, y, r, r, rim, 1);
  ellipse(g, x, y, r - 2, r - 2, face, 1);
  if (boss) icon(g, SKULL, x - 3, y - 3);
  else if (state === "completed") icon(g, MARK.check, x - 3, y - 3);
  else if (state === "locked") icon(g, ICONS.lock, x - 3, y - 4);
}
/** The seal on the floor a dungeon's secret waits on. */
export function questSeal(g: Ctx, x: number, y: number): void {
  rect(g, x + 1, y, 7, 9, "k");
  rect(g, x, y + 1, 9, 7, "k");
  rect(g, x + 1, y + 1, 7, 7, "q");
  rect(g, x + 1, y + 1, 7, 1, "Q");
  dot(g, x + 1, y + 7, "p");
  text(g, "!", x + 5, y + 1, "F", { align: "center" });
}

/** What was painted from row `y0` on, `h` rows of it, turned over at its top and
 *  its foot until the page is full. */
export function onward(g: Ctx, cols: number, rows: number, y0: number, h: number): void {
  const turn = (y: number, from: number, n: number) => {
    g.save();
    g.setTransform(1, 0, 0, -1, 0, 2 * y);
    g.drawImage(g.canvas, 0, from, cols, n, 0, from, cols, n);
    g.restore();
  };
  if (y0 > 0) turn(y0, y0, Math.min(h, y0));
  const foot = y0 + h;
  if (foot < rows) turn(foot, foot - Math.min(h, rows - foot), Math.min(h, rows - foot));
}
