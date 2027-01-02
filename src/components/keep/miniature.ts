// ============================================================================
// A unit as a miniature: its own battle sprite at half the size, for the map.
// Four pixels become the one of them closest to what they add up to, so it
// keeps the sprite's own colours, with a dark line round it to read on any
// ground.
// ============================================================================

import { getPixelFrame, type PixelFrame } from "@/assets/imageSprites";
import { wornBody } from "@/assets/wardrobe";
import type { Ctx } from "@/components/pixel/kit";

interface Small {
  c: HTMLCanvasElement;
  /** Its feet. */
  x: number;
  y: number;
}
const done = new WeakMap<HTMLImageElement, Map<number, Small>>();

function shrink({ img, sx, cell, ax, ay }: PixelFrame): Small {
  const from = document.createElement("canvas");
  from.width = from.height = cell;
  const s = from.getContext("2d", { willReadFrequently: true })!;
  s.drawImage(img, sx, 0, cell, cell, 0, 0, cell, cell);
  const d = s.getImageData(0, 0, cell, cell).data;
  // The feet's own pixel opens a block, so it stands as firmly as before.
  const [ox, oy] = [ax & 1, (ay + 1) & 1];
  const n = (cell >> 1) + 2;
  const c = document.createElement("canvas");
  c.width = c.height = n;
  const g = c.getContext("2d")!;
  const out = g.createImageData(n, n);
  const o = out.data;
  for (let j = 1; j < n - 1; j++) {
    for (let i = 1; i < n - 1; i++) {
      const four: number[] = [];
      for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
        const [x, y] = [(i - 1) * 2 + a + ox, (j - 1) * 2 + b + oy];
        if (x < cell && y < cell && d[(y * cell + x) * 4 + 3] > 127) four.push((y * cell + x) * 4);
      }
      if (four.length < 2) continue;
      const mean = [0, 1, 2].map((k) => four.reduce((q, p) => q + d[p + k], 0) / four.length);
      const off = (p: number) => Math.abs(d[p] - mean[0]) + Math.abs(d[p + 1] - mean[1]) + Math.abs(d[p + 2] - mean[2]);
      const best = four.reduce((a, b) => (off(b) < off(a) ? b : a));
      const at = (j * n + i) * 4;
      // A touch brighter: at this size the dark outlines weigh double.
      for (let k = 0; k < 3; k++) o[at + k] = Math.min(255, d[best + k] * 1.12 + 6);
      o[at + 3] = 255;
    }
  }
  const body = (i: number, j: number) => i >= 0 && j >= 0 && i < n && j < n && o[(j * n + i) * 4 + 3] === 255;
  const edge: number[] = [];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (!body(i, j) && (body(i - 1, j) || body(i + 1, j) || body(i, j - 1) || body(i, j + 1))) edge.push((j * n + i) * 4);
  for (const at of edge) o.set([6, 6, 10, 254], at);
  g.putImageData(out, 0, 0);
  return { c, x: ((ax - ox) >> 1) + 1, y: ((ay - oy) >> 1) + 1 };
}

/** Stands `id` on (x, foot), facing `dir` (assets/imageSprites DIRS). False
 *  until its art is here. */
export function drawMini(g: Ctx, id: string, x: number, foot: number, dir: number, state: "idle" | "walk", phase: number): boolean {
  const f = getPixelFrame(wornBody(id), dir, state, phase) ?? getPixelFrame(id, dir, state, phase);
  if (!f) return false;
  let sheet = done.get(f.img);
  if (!sheet) done.set(f.img, (sheet = new Map()));
  let small = sheet.get(f.sx);
  if (!small) sheet.set(f.sx, (small = shrink(f)));
  g.drawImage(small.c, Math.round(x) - small.x, Math.round(foot) - small.y);
  return true;
}
