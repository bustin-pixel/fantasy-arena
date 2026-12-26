// ============================================================================
// EntrancePixels — what the entrances (engine/EntranceFx, EntranceBones) are
// drawn with: whole pixels, thrown grit, dust, shadows, and their pictures.
// Presentation only; every function here is a pure drawing of its arguments.
// ============================================================================
import type { Vec2 } from "@/types";

export type Ctx = CanvasRenderingContext2D;
export type Rgb = readonly [number, number, number];

export const TAU = Math.PI * 2;
const ROOT = `${import.meta.env.BASE_URL}arenas/fx/`;

export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const ease = (v: number) => {
  const t = clamp01(v);
  return t * t * (3 - 2 * t);
};
export const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
export const seedOf = (uid: string) => {
  let h = 7;
  for (let i = 0; i < uid.length; i++) h = (h * 31 + uid.charCodeAt(i)) % 9973;
  return h;
};
export const css = (c: Rgb) => `rgb(${c[0]},${c[1]},${c[2]})`;
export const lit = (c: Rgb, f: number): Rgb => [
  Math.min(255, c[0] * f) | 0,
  Math.min(255, c[1] * f) | 0,
  Math.min(255, c[2] * f) | 0,
];

const images = new Map<string, HTMLImageElement>();
/** A picture from arenas/fx, or null while it loads. */
export function picture(name: string): HTMLImageElement | null {
  let img = images.get(name);
  if (!img) {
    img = new Image();
    img.src = `${ROOT}${name}.png`;
    images.set(name, img);
  }
  return img.complete && img.naturalWidth > 0 ? img : null;
}
export function canvas(w: number, h: number): { cv: HTMLCanvasElement; c: Ctx } {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  return { cv, c: cv.getContext("2d")! };
}

const clumps = new Map<string, HTMLCanvasElement>();
/** One clump of smoke or mist: three lumps grown together, lit from the upper
 *  left. `colors`: its edge ("" for none), then from the dark to the light.
 *  `kind` 0..3 are different ones. Its foot is 3 rows above the picture's. */
export function clump(r: number, kind: number, colors: readonly string[]): HTMLCanvasElement {
  const key = [r, kind, colors].join("/");
  let cv = clumps.get(key);
  if (cv) return cv;
  const [w, h] = [r * 4 + 6, r * 2 + 6];
  const made = canvas(w, h);
  cv = made.cv;
  const balls = [0, 1, 2].map((i) => ({
    x: w / 2 + (i - 1) * r * (0.85 + 0.3 * hash(kind + i)),
    y: h - 3 - r * (i === 1 ? 0.95 : 0.62),
    r: r * (i === 1 ? 1 : 0.55 + 0.25 * hash(kind * 3 + i)),
  }));
  const inside = (x: number, y: number) => balls.some((b) => ((x - b.x) / 1.15) ** 2 + ((y - b.y) / 0.85) ** 2 <= b.r * b.r);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      if (!inside(x, y)) {
        if (colors[0] && (inside(x - 1, y) || inside(x + 1, y) || inside(x, y - 1) || inside(x, y + 1))) {
          made.c.fillStyle = colors[0];
          made.c.fillRect(x, y, 1, 1);
        }
        continue;
      }
      // How far to the light it lies on the lump that is nearest the eye there.
      const near = balls.reduce((a, b) => (Math.hypot(x - a.x, y - a.y) / a.r < Math.hypot(x - b.x, y - b.y) / b.r ? a : b));
      const l = -((x - near.x) * 0.45 + (y - near.y) * 0.9) / near.r;
      made.c.fillStyle = colors[l > 0.72 ? 4 : l > 0.3 ? 3 : l > -0.35 ? 2 : 1];
      made.c.fillRect(x, y, 1, 1);
    }
  clumps.set(key, cv);
  return cv;
}

/** Work in whole pixels of size `k` round field point `p`. */
export function inPixels(ctx: Ctx, p: Vec2, k: number, draw: (c: Ctx) => void): void {
  const m = ctx.getTransform();
  ctx.save();
  ctx.setTransform(k, 0, 0, k, Math.round(m.a * p.x + m.e), Math.round(m.d * p.y + m.f));
  ctx.imageSmoothingEnabled = false;
  draw(ctx);
  ctx.restore();
}

// -- bits and dust ----------------------------------------------------------

interface Grit {
  at: number;
  x?: number;
  y?: number;
  n: number;
  colors: Rgb[];
  vx?: number;
  vy?: number;
  g?: number;
  seed?: number;
  spread?: number;
  /** How long a piece lies where it fell. */
  lie?: number;
}
/** Pieces thrown up at `at` that fall back to the ground and lie there a while. */
export function grit(c: Ctx, t: number, o: Grit): void {
  const s = (t - o.at) / 1000;
  if (s < 0) return;
  const { x = 0, y = 0, vx = 60, vy = 110, g = 360, seed = 1, spread = 10, lie = 0 } = o;
  for (let i = 0; i < o.n; i++) {
    const a = hash(seed + i * 3.1);
    const b = hash(seed + i * 7.7);
    const v = hash(seed + i * 1.9);
    const up = vy * (0.45 + 0.55 * b);
    const land = (2 * up) / g;
    const q = Math.min(s, land);
    if ((s - land) * 1000 > lie + 270 * b) continue;
    const size = i % 3 ? 2 : 1;
    c.fillStyle = css(o.colors[i % o.colors.length]);
    c.fillRect(
      Math.round(x + (a - 0.5) * spread * 2 + (a - 0.5) * 2 * vx * q),
      Math.round(y + (v - 0.5) * 6 - (up * q - (g * q * q) / 2)),
      size,
      size
    );
  }
}

interface Dust {
  at: number;
  x?: number;
  y?: number;
  n?: number;
  r?: number;
  color: Rgb;
  life?: number;
  seed?: number;
  up?: number;
}
export function dust(c: Ctx, t: number, o: Dust): void {
  const { x = 0, y = 0, n = 6, r = 16, life = 520, seed = 3, up = 8 } = o;
  const s = (t - o.at) / life;
  if (s < 0 || s > 1) return;
  c.save();
  c.globalAlpha = s < 0.35 ? 0.72 : 0.72 * (1 - (s - 0.35) / 0.75);
  for (let i = 0; i < n; i++) {
    const a = (TAU * (i + hash(seed + i))) / n;
    const d = r * (0.35 + 0.65 * ease(Math.min(1, s * 1.5)));
    const rad = (3 + 3 * hash(seed + i * 5)) * (1 - s * 0.75);
    const cx = Math.round(x + Math.cos(a) * d);
    const cy = Math.round(y + Math.sin(a) * d * 0.45 - s * up);
    for (let v = -Math.floor(rad); v <= rad; v++) {
      const half = Math.floor(Math.sqrt(Math.max(0, rad * rad - v * v * 1.6)));
      c.fillStyle = css(lit(o.color, v < 0 ? 1.1 : 0.85));
      c.fillRect(cx - half, cy + v, half * 2 + 1, 1);
    }
  }
  c.restore();
}

/** A broken-off piece of floor, tilted, `w` x `h` from its middle. */
export function slab(c: Ctx, x0: number, y0: number, w: number, h: number, n: number, turn: number, thick: number, tone: Rgb, k: number): void {
  const pts = Array.from({ length: n }, (_, i) => {
    const b = turn + (TAU * (i + 0.5 * hash(k + i))) / n;
    return [Math.cos(b) * w, Math.sin(b) * h];
  });
  const flat = (x: number, y: number) =>
    pts.every(([ax, ay], i) => {
      const [bx, by] = pts[(i + 1) % n];
      return (bx - ax) * (y - ay) - (by - ay) * (x - ax) >= -0.4;
    });
  const on = (u: number, v: number) => {
    for (let i = 0; i <= thick; i++) if (flat(u, v - i)) return i === 0 ? 1 : 2;
    return 0;
  };
  const [bw, bh] = [Math.ceil(w) + 2, Math.ceil(h) + 2];
  for (let v = -bh; v <= bh + thick; v++) {
    for (let u = -bw; u <= bw; u++) {
      const s = on(u, v);
      let shade = 0;
      if (s) shade = s === 2 ? 0.6 : !on(u, v - 1) || !on(u - 1, v) ? 1.8 : 1.3;
      else if (on(u - 1, v) || on(u + 1, v) || on(u, v - 1) || on(u, v + 1)) shade = 0.25;
      if (!shade) continue;
      c.fillStyle = css(lit(tone, shade));
      c.fillRect(Math.floor(x0 + u), Math.floor(y0 + v - thick), 1, 1);
    }
  }
}

export function shadow(c: Ctx, x: number, y: number, rx: number, ry: number): void {
  c.fillStyle = "rgba(0,0,0,0.42)";
  for (let v = -Math.floor(ry); v <= ry; v++) {
    const half = Math.floor(rx * Math.sqrt(Math.max(0, 1 - (v / ry) ** 2)));
    c.fillRect(Math.round(x) - half, Math.round(y) + v, half * 2 + 1, 1);
  }
}
