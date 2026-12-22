// ============================================================================
// Gatehouse mist — tileable fractal noise, painted ONCE per texture, then
// drifted in layers by CSS transforms only (cheap at runtime). Ported from the
// approved mockup ("realistic mist"; archived in docs/hub-place-mockups.md).
//
// The seam fix that must survive: each texture holds TWO noise periods side by
// side in one image. Two separate tiles showed a faint vertical line where
// their edges met, and the line drifted with the mist.
// ============================================================================

import { useEffect, useState } from "react";

/** "soft": the bottom thins out a little; true: the bottom fades away. */
export type MistFade = "soft" | true;

/** The four textures the scene uses, in order (seed, bottom fade). */
export const MIST_SPECS: ReadonlyArray<readonly [number, MistFade]> = [
  [1, "soft"],
  [2, "soft"],
  [3, true],
  [4, true],
];

const smooth = (t: number) => t * t * (3 - 2 * t);
const step = (lo: number, hi: number, t: number) => {
  t = (t - lo) / (hi - lo);
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  return t * t * (3 - 2 * t);
};

/** A sampler for one texture: alpha (0..1) at normalised (xn, yn). Periodic in
 *  xn with period 1 — that is what makes the drifting band seamless. The
 *  lattice randoms are memoised (the same values the mockup computed with a
 *  sin() per lookup, just ~10x cheaper). */
export function mistSampler(seed: number, fade: MistFade) {
  const memo = new Float64Array(10 * 128 * 128).fill(NaN);
  const rnd = (i: number, j: number, o: number) => {
    const k = (o * 128 + (j & 127)) * 128 + (i & 127);
    const hit = memo[k];
    if (!Number.isNaN(hit)) return hit;
    const q = Math.sin(i * 127.1 + j * 311.7 + o * 74.7 + seed * 13.37) * 43758.5453;
    const v = q - Math.floor(q);
    memo[k] = v;
    return v;
  };
  // Value noise that wraps horizontally every `px` lattice cells.
  const vn = (u: number, v: number, px: number, o: number) => {
    const i = Math.floor(u);
    const j = Math.floor(v);
    const fu = smooth(u - i);
    const fv = smooth(v - j);
    const i0 = ((i % px) + px) % px;
    const i1 = (i0 + 1) % px;
    const a = rnd(i0, j, o);
    const b = rnd(i1, j, o);
    const c = rnd(i0, j + 1, o);
    const d = rnd(i1, j + 1, o);
    return a + (b - a) * fu + (c - a) * fv + (a - b - c + d) * fu * fv;
  };
  return (xn: number, yn: number): number => {
    const warp = (vn(xn * 3, yn * 2, 3, 9) - 0.5) * 0.22;
    let n = 0;
    let amp = 0.5;
    let sum = 0;
    let f = 3;
    for (let o = 0; o < 5; o++) {
      n += amp * vn((xn + warp) * f, yn * f + o * 5.3, f, o);
      sum += amp;
      amp *= 0.5;
      f *= 2;
    }
    n /= sum;
    let a = step(0.4, 0.82, n + (yn - 0.55) * 0.6) * step(0, 0.12, yn);
    if (fade === "soft") a *= 1 - 0.55 * step(0.76, 1, yn);
    else a *= 1 - step(0.62, 1, yn);
    return a;
  };
}

/** One period of a texture as RGBA pixels (pale blue-grey, alpha = mist). */
export function paintMist(
  seed: number,
  fade: MistFade,
  w: number,
  h: number
): Uint8ClampedArray {
  const sample = mistSampler(seed, fade);
  const d = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const k = (y * w + x) * 4;
      d[k] = 198;
      d[k + 1] = 212;
      d[k + 2] = 228;
      d[k + 3] = Math.round(sample(x / w, y / h) * 235);
    }
  }
  return d;
}

const TEX_W = 512;
const TEX_H = 256;

/** Paint one texture to an object URL: one period painted, then copied twice
 *  side by side into a single 2-period image (the seam fix). */
async function textureUrl(seed: number, fade: MistFade): Promise<string> {
  const one = document.createElement("canvas");
  one.width = TEX_W;
  one.height = TEX_H;
  const ctx = one.getContext("2d");
  if (!ctx) throw new Error("no 2d context");
  const img = ctx.createImageData(TEX_W, TEX_H);
  img.data.set(paintMist(seed, fade, TEX_W, TEX_H));
  ctx.putImageData(img, 0, 0);
  const two = document.createElement("canvas");
  two.width = TEX_W * 2;
  two.height = TEX_H;
  const ctx2 = two.getContext("2d");
  if (!ctx2) throw new Error("no 2d context");
  ctx2.drawImage(one, 0, 0);
  ctx2.drawImage(one, TEX_W, 0);
  const blob = await new Promise<Blob | null>((res) => two.toBlob(res, "image/png"));
  return blob ? URL.createObjectURL(blob) : two.toDataURL("image/png");
}

// Painted once per page load and shared by every mount (the shell unmounts
// for battles and the shop; the mist must not be repainted each time).
let pending: Promise<string[]> | null = null;

function loadTextures(): Promise<string[]> {
  if (!pending) {
    pending = (async () => {
      const out: string[] = [];
      for (const [seed, fade] of MIST_SPECS) {
        // Yield between textures so painting never blocks one long stretch.
        await new Promise((r) => setTimeout(r, 0));
        out.push(await textureUrl(seed, fade));
      }
      return out;
    })().catch((err) => {
      console.error("Gatehouse mist could not be painted", err);
      pending = null;
      return [];
    });
  }
  return pending;
}

/** The four mist texture URLs, or null until they are painted. */
export function useMistTextures(): string[] | null {
  const [urls, setUrls] = useState<string[] | null>(null);
  useEffect(() => {
    let live = true;
    loadTextures().then((u) => {
      if (live && u.length === MIST_SPECS.length) setUrls(u);
    });
    return () => {
      live = false;
    };
  }, []);
  return urls;
}
