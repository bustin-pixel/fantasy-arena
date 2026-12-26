// ============================================================================
// PixelPass — turns whatever is drawn with curves and soft light into the same
// pixels the units are made of.
//
// The battle's spells, remains and shots are drawn by code (SpellFx, SummonFx,
// corpseArt). With pixel sprites on, that code draws into a small canvas at one
// pixel per SPRITE pixel; `harden` then leaves only a few tones and a few steps
// of see-through, patterned the way old games faked them; and the result is
// enlarged by whole pixels. The effects themselves know nothing about it.
// ============================================================================

type Ctx = CanvasRenderingContext2D;

/** Screen pixels to one sprite pixel at this field scale (assets/sprites does
 *  the same sum for the units). */
export const spritePixel = (scale: number): number => Math.max(1, Math.round(scale));

export interface Area {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}
/** The smallest area holding both; null holds nothing. */
export function around(a: Area | null, x: number, y: number, side: number, up: number, down: number): Area {
  const b = { x0: x - side, y0: y - up, x1: x + side, y1: y + down };
  if (!a) return b;
  return { x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) };
}

const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
/** See-through comes in this many steps, and each colour channel in this many. */
const STEPS = 4;
const TONES = 9;
const TONE = Uint8ClampedArray.from({ length: 256 }, (_, v) => Math.round((v / 255) * TONES) * (255 / TONES));
/** [place in the pattern][alpha] → alpha. */
const FADE = BAYER.map((b) =>
  Uint8ClampedArray.from({ length: 256 }, (_, a) => Math.round((a / 255) * STEPS + ((b - 7.5) / 16) * 0.94) * (255 / STEPS))
);
/** `ox`, `oy`: where the canvas stands in the pattern, so that a moving piece
 *  slides over it instead of carrying it along. */
export function harden(g: Ctx, w: number, h: number, ox = 0, oy = 0): void {
  const img = g.getImageData(0, 0, w, h);
  const d = img.data;
  const whole = new Uint32Array(d.buffer);
  for (let y = 0, p = 0; y < h; y++) {
    const row = ((y + oy) & 3) << 2;
    for (let x = 0; x < w; x++, p++) {
      if (whole[p] === 0) continue;
      const i = p << 2;
      d[i] = TONE[d[i]];
      d[i + 1] = TONE[d[i + 1]];
      d[i + 2] = TONE[d[i + 2]];
      d[i + 3] = FADE[row | ((x + ox) & 3)][d[i + 3]];
    }
  }
  g.putImageData(img, 0, 0);
}

/** A canvas that is read back every frame: kept off the graphics card. */
function sheet(): Ctx | null {
  return document.createElement("canvas").getContext("2d", { willReadFrequently: true });
}
function room(g: Ctx, w: number, h: number): void {
  if (g.canvas.width < w) g.canvas.width = w;
  if (g.canvas.height < h) g.canvas.height = h;
}

interface Cut {
  left: number;
  top: number;
  w: number;
  h: number;
}
/** `area` of the field in whole sprite pixels, no larger than the canvas. */
function cutOf(ctx: Ctx, k: number, area: Area): Cut | null {
  const m = ctx.getTransform();
  const left = Math.max(-8, Math.floor((m.a * area.x0 + m.e) / k));
  const top = Math.max(-8, Math.floor((m.d * area.y0 + m.f) / k));
  const right = Math.min(Math.ceil(ctx.canvas.width / k) + 8, Math.ceil((m.a * area.x1 + m.e) / k));
  const foot = Math.min(Math.ceil(ctx.canvas.height / k) + 8, Math.ceil((m.d * area.y1 + m.f) / k));
  return right > left && foot > top ? { left, top, w: right - left, h: foot - top } : null;
}
function into(g: Ctx, ctx: Ctx, k: number, { left, top, w, h }: Cut, draw: (g: Ctx) => void): void {
  room(g, w, h);
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.clearRect(0, 0, w, h);
  const m = ctx.getTransform();
  g.save();
  // Whatever stands left over from a larger cut stays out of it.
  g.beginPath();
  g.rect(0, 0, w, h);
  g.clip();
  g.setTransform(m.a / k, 0, 0, m.d / k, m.e / k - left, m.f / k - top);
  draw(g);
  g.restore();
  g.setTransform(1, 0, 0, 1, 0, 0);
  harden(g, w, h, left, top);
}
function stamp(ctx: Ctx, g: Ctx, k: number, { left, top, w, h }: Cut): void {
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(g.canvas, 0, 0, w, h, left * k, top * k, w * k, h * k);
  ctx.restore();
}

let scratch: Ctx | null = null;
/** One small piece (a unit's aura, its shield), drawn now. `ctx` must be
 *  moved and enlarged only, never turned. */
export function pixelPass(ctx: Ctx, k: number, area: Area, draw: (g: Ctx) => void): void {
  scratch ??= sheet();
  const cut = scratch && cutOf(ctx, k, area);
  if (!scratch || !cut) return;
  into(scratch, ctx, k, cut, draw);
  stamp(ctx, scratch, k, cut);
}

/** A layer over the whole fight, drawn again 30 times a second at most: it is
 *  the costliest pass, and steps suit the look. */
export class PixelLayer {
  private g: Ctx | null = null;
  private cut: Cut | null = null;
  private k = 0;
  private at = -1;
  draw(ctx: Ctx, k: number, area: Area | null, now: number, draw: (g: Ctx) => void): void {
    if (!area) {
      this.cut = null;
      return;
    }
    this.g ??= sheet();
    if (!this.g) return;
    if (!this.cut || this.k !== k || now < this.at || now - this.at > 0.03) {
      this.cut = cutOf(ctx, k, area);
      this.k = k;
      this.at = now;
      if (this.cut) into(this.g, ctx, k, this.cut, draw);
    }
    if (this.cut) stamp(ctx, this.g, k, this.cut);
  }
}

/** Runs `draw` in whole sprite pixels round the field point (x, y), on the
 *  screen's own pixels. */
export function inSpritePixels(ctx: Ctx, k: number, x: number, y: number, draw: (g: Ctx) => void): void {
  const m = ctx.getTransform();
  ctx.save();
  ctx.setTransform(k, 0, 0, k, Math.round(m.a * x + m.e), Math.round(m.d * y + m.f));
  ctx.imageSmoothingEnabled = false;
  draw(ctx);
  ctx.restore();
}
