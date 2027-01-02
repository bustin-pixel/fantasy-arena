// The light round a body and on it, whenever what plays round it asks for that (the `glow` of its aura,
// assets/imageSprites auraOf): the Trickster when its shadows run into it, the Holy Knight in his holy light.
import type { PixelFrame } from "@/assets/imageSprites";

/** `level`: 1 an edge in the outer tone, 2 one in the inner with the outer round it, 3 the body lit up as well. */
export interface Glow {
  level: number;
  tones: readonly [inner: string, outer: string];
}

/** So far beyond the picture the light may reach. */
const EDGE = 2;
/** So many lit pictures are kept (one is about 60 kB). */
const KEEP = 192;
const strips = new WeakMap<CanvasImageSource & object, number>();
let named = 0;
const lit = new Map<string, HTMLCanvasElement>();
const rgb = (hex: string): number[] => [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));

/** Paints the light into a picture `w` broad (RGBA), in place. */
export function light(d: Uint8ClampedArray, w: number, { level, tones }: Glow): void {
  const [inner, outer] = tones.map(rgb);
  const n = d.length / 4;
  const body = new Uint8Array(n);
  for (let i = 0; i < n; i++) body[i] = d[i * 4 + 3] ? 1 : 0;
  if (level >= 3)
    for (let i = 0; i < n; i++) {
      if (!body[i]) continue;
      // (Its lines stay darker than the rest: it keeps its shape.)
      const by = d[i * 4] + d[i * 4 + 1] + d[i * 4 + 2] < 130 ? 0.22 : 0.45;
      for (let c = 0; c < 3; c++) d[i * 4 + c] = Math.round(d[i * 4 + c] + (inner[c] - d[i * 4 + c]) * by);
    }
  const rings = level >= 2 ? [inner, outer] : [outer];
  let is = body;
  for (const tone of rings) {
    const next = is.slice();
    for (let i = 0; i < n; i++) {
      if (is[i]) continue;
      const x = i % w;
      if ((x > 0 && is[i - 1]) || (x < w - 1 && is[i + 1]) || (i >= w && is[i - w]) || (i + w < n && is[i + w])) {
        next[i] = 1;
        d.set([tone[0], tone[1], tone[2], 255], i * 4);
      }
    }
    is = next;
  }
}

/** The same picture of it with the light round it. */
export function inLight(f: PixelFrame, glow: Glow): PixelFrame {
  if (!strips.has(f.img)) strips.set(f.img, named++);
  const key = `${strips.get(f.img)}:${f.sx}:${glow.level}:${glow.tones.join()}`;
  let cv = lit.get(key);
  if (cv) lit.delete(key);
  else {
    const size = f.cell + 2 * EDGE;
    cv = document.createElement("canvas");
    cv.width = cv.height = size;
    const g = cv.getContext("2d", { willReadFrequently: true })!;
    g.drawImage(f.img, f.sx, 0, f.cell, f.cell, EDGE, EDGE, f.cell, f.cell);
    const px = g.getImageData(0, 0, size, size);
    light(px.data, size, glow);
    g.putImageData(px, 0, 0);
    if (lit.size >= KEEP) lit.delete(lit.keys().next().value!);
  }
  lit.set(key, cv);
  return { ...f, img: cv as unknown as HTMLImageElement, sx: 0, cell: f.cell + 2 * EDGE, ax: f.ax + EDGE, ay: f.ay + EDGE };
}
