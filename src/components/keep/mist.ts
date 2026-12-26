// ============================================================================
// Home's mist: two drifting layers of soft noise, thinning in dithered steps,
// behind the gate's bars and low over the stones in front of it. mist.png says
// where it may lie. Only this one small patch is painted for it.
// ============================================================================

import { noise } from "@/components/pixel/kit";
import { MIST } from "./sheets";

const N = 64;
let lattice: Float32Array | null = null;
function field(): Float32Array {
  if (!lattice) {
    const r = noise(41);
    lattice = Float32Array.from({ length: N * N }, r);
  }
  return lattice;
}
const smooth = (u: number) => u * u * (3 - 2 * u);

/** Smooth noise along one row: `out[x]` for x / scale + from, at height y. */
function drift(out: Float32Array, y: number, scale: number, from: number): void {
  const f = field();
  const j = Math.floor(y);
  const b = smooth(y - j);
  const up = (j & (N - 1)) * N;
  const down = ((j + 1) & (N - 1)) * N;
  for (let x = 0; x < out.length; x++) {
    const v = x / scale + from;
    const i = Math.floor(v);
    const a = smooth(v - i);
    const l = i & (N - 1);
    const r = (i + 1) & (N - 1);
    out[x] = (f[up + l] * (1 - a) + f[up + r] * a) * (1 - b) + (f[down + l] * (1 - a) + f[down + r] * a) * b;
  }
}

const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const THICK = [0, 33, 64, 94, 122];
const DEEP = [104, 122, 152];
const LOW = [128, 142, 166];

export type Mask = Uint8ClampedArray;
export function maskOf(img: HTMLImageElement): Mask {
  const c = document.createElement("canvas");
  c.width = MIST.w;
  c.height = MIST.h;
  const g = c.getContext("2d")!;
  g.drawImage(img, 0, 0);
  return g.getImageData(0, 0, MIST.w, MIST.h).data;
}

const [slow, fine] = [new Float32Array(MIST.w), new Float32Array(MIST.w)];
export function paintMist(g: CanvasRenderingContext2D, mask: Mask, t: number): void {
  const img = g.createImageData(MIST.w, MIST.h);
  const d = img.data;
  for (let j = 0; j < MIST.h; j++) {
    const y = MIST.y + j;
    drift(slow, y / 6 + t * 0.06, 17, MIST.x / 17 - t * 0.32);
    drift(fine, y / 3.4, 8, MIST.x / 8 + t * 0.22);
    for (let i = 0; i < MIST.w; i++) {
      const at = (j * MIST.w + i) * 4;
      const deep = mask[at] > 0;
      if (!deep && !mask[at + 1]) continue;
      const x = MIST.x + i;
      const lies = deep ? 0.18 + ((y - 205) / 90) * 0.72 : Math.max(0, 0.92 - (y - 289) / 34 - Math.max(0, Math.abs(x - 97) - 26) / 46);
      const n = slow[i] * 0.62 + fine[i] * 0.38;
      const step = Math.min(4, Math.floor(lies * (n * 1.75 - 0.28) * 4.2 + BAYER[(y & 3) * 4 + (x & 3)] / 16));
      if (step <= 0) continue;
      const c = deep ? DEEP : LOW;
      d[at] = c[0];
      d[at + 1] = c[1];
      d[at + 2] = c[2];
      d[at + 3] = THICK[step];
    }
  }
  g.putImageData(img, 0, 0);
}
