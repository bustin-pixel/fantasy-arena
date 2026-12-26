// ============================================================================
// Units as they stand about in the menus: the battle's own sprites, one art
// pixel to one of ours, breathing on the shared clock.
// ============================================================================

import { getStance } from "@/assets/imageSprites";
import type { Ctx } from "@/components/pixel/kit";

/** A sheet turned to stone: the padlocked, and those who can't take a place. */
const stone = new WeakMap<HTMLImageElement, HTMLCanvasElement>();
const RAMP = [[17, 17, 24], [28, 28, 37], [42, 42, 53], [61, 62, 74], [86, 88, 101]];
function greyed(img: HTMLImageElement): HTMLCanvasElement {
  const done = stone.get(img);
  if (done) return done;
  const c = document.createElement("canvas");
  c.width = img.width;
  c.height = img.height;
  const g = c.getContext("2d")!;
  g.drawImage(img, 0, 0);
  const all = g.getImageData(0, 0, c.width, c.height);
  const d = all.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 128) {
      d[i + 3] = 0;
      continue;
    }
    const l = d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11;
    const tone = RAMP[l < 26 ? 0 : l < 60 ? 1 : l < 105 ? 2 : l < 160 ? 3 : 4];
    d.set(tone, i);
    d[i + 3] = 255;
  }
  g.putImageData(all, 0, 0);
  stone.set(img, c);
  return c;
}

let cut: HTMLCanvasElement | null = null;
/** The one frame, filled with a single colour. */
function shape(src: CanvasImageSource, sx: number, cell: number, colour: string): HTMLCanvasElement {
  cut ??= document.createElement("canvas");
  cut.width = cell;
  cut.height = cell;
  const g = cut.getContext("2d")!;
  g.drawImage(src, sx, 0, cell, cell, 0, 0, cell, cell);
  g.globalCompositeOperation = "source-in";
  g.fillStyle = colour;
  g.fillRect(0, 0, cell, cell);
  g.globalCompositeOperation = "source-over";
  return cut;
}

export interface Stance {
  /** Frames it runs ahead of the clock, so a row of them doesn't breathe as one. */
  lag?: number;
  grey?: boolean;
  /** A line of light round it: it is the chosen one. */
  lit?: boolean;
}
/** Stands `id` on (x, foot) as it is at `t`. False until its art is here. */
export function drawUnit(g: Ctx, id: string, x: number, foot: number, t: number, { lag = 0, grey, lit }: Stance = {}): boolean {
  const f = getStance(id, grey ? 0 : ((t * 7 + 0.01 + lag) / 8) % 1);
  if (!f) return false;
  const src = grey ? greyed(f.img) : f.img;
  const [X, Y] = [Math.round(x) - f.ax, Math.round(foot) - f.ay];
  if (lit) {
    const edge = shape(src, f.sx, f.cell, "#ffd978");
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) g.drawImage(edge, X + dx, Y + dy);
  }
  g.drawImage(src, f.sx, 0, f.cell, f.cell, X, Y, f.cell, f.cell);
  return true;
}

/** Only the shape of it, in one colour: a creature not met yet. */
export function shadowOf(g: Ctx, id: string, x: number, foot: number, colour: string): boolean {
  const f = getStance(id, 0);
  if (!f) return false;
  g.drawImage(shape(f.img, f.sx, f.cell, colour), Math.round(x) - f.ax, Math.round(foot) - f.ay);
  return true;
}

interface Reach {
  sides: [left: number, right: number];
  up: number;
}
const reaches = new WeakMap<HTMLImageElement, Reach>();
/** How far `id` reaches either side of its feet as it breathes: a long staff
 *  or a wing. Null until its art is here. */
export const reachOf = (id: string): [left: number, right: number] | null => measure(id)?.sides ?? null;
/** Rows from its feet to its highest point. */
export const heightOf = (id: string): number => measure(id)?.up ?? 0;
function measure(id: string): Reach | null {
  const f = getStance(id, 0);
  if (!f) return null;
  const done = reaches.get(f.img);
  if (done) return done;
  const c = document.createElement("canvas");
  c.width = f.img.width;
  c.height = f.img.height;
  const g = c.getContext("2d")!;
  g.drawImage(f.img, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height).data;
  const at: [number, number] = [0, 0];
  let up = 0;
  for (let i = 3, n = 0; i < d.length; i += 4, n++) {
    if (d[i] === 0) continue;
    const x = ((n % c.width) % f.cell) - f.ax;
    at[0] = Math.max(at[0], -x);
    at[1] = Math.max(at[1], x);
    up = Math.max(up, f.ay - Math.floor(n / c.width));
  }
  const reach = { sides: at, up };
  reaches.set(f.img, reach);
  return reach;
}

/** Columns across at which a head starts, for `drawFace` below: the helmet, not
 *  the plume on it. */
export const UNDER_PLUME = 9;
/** The middle of the face on those who do not carry it on top (four legs, a
 *  hump): rows above the feet, columns right of them. The dungeon card's "boss"
 *  and "rare" tags hide the top four rows of a box, so eyes go under that. */
const FACES: Record<string, { up: number; x?: number }> = {
  grizzly: { up: 23 },
  razorback: { up: 16 },
  apex_beast: { up: 22 },
  dire_alpha: { up: 41 },
  abomination: { up: 82, x: 5 },
  rune_golem: { up: 86 },
  thornbeast: { up: 14 },
  spore_pod: { up: 16 },
  dryad: { up: 38 },
  wildheart: { up: 49 },
  elder_treant: { up: 47 },
  arcane_wisp: { up: 24, x: 2 },
};

/** Its face, `size` square, for a small frame: the top of the sprite, centred
 *  on the head, or wherever `FACES` says. The head starts at the first row `wide` pixels across; asking
 *  for more of them starts it under a helmet's plume. */
export function drawFace(g: Ctx, id: string, x: number, y: number, size: number, wide = 3): boolean {
  const f = getStance(id, 0);
  if (!f) return false;
  const face = FACES[id];
  if (face) {
    const [left, top] = [f.ax + (face.x ?? 0) - (size >> 1), f.ay - face.up - (size >> 1)];
    g.save();
    g.beginPath();
    g.rect(x, y, size, size);
    g.clip();
    g.drawImage(f.img, f.sx + left, top, size, size, x, y, size, size);
    g.restore();
    return true;
  }
  const c = document.createElement("canvas");
  c.width = c.height = f.cell;
  const h = c.getContext("2d", { willReadFrequently: true })!;
  h.drawImage(f.img, f.sx, 0, f.cell, f.cell, 0, 0, f.cell, f.cell);
  const d = h.getImageData(0, 0, f.cell, f.cell).data;
  // The highest row with any body near the middle (a raised staff is thinner
  // and stands off to one side), then the middle of what is under it.
  const solid = (i: number, j: number) => d[(j * f.cell + i) * 4 + 3] > 128;
  const reach = 9;
  const body = (j: number) => {
    let n = 0;
    for (let i = f.ax - reach; i <= f.ax + reach; i++) if (solid(i, j)) n++;
    return n;
  };
  const from = (j: number) => {
    while (j < f.cell && body(j) < wide) j++;
    return j;
  };
  let top = from(0);
  // A halo hanging free over the head: where it would fill a small picture, the
  // face goes first.
  for (let j = top; j < top + size; j++) {
    if (j >= f.cell || body(j) > 0) continue;
    const head = from(j);
    if (head < f.cell && (head - top) * 2 > size) top = head;
    break;
  }
  let sum = 0;
  let count = 0;
  for (let j = top; j < Math.min(f.cell, top + size - 3); j++) {
    for (let i = f.ax - reach; i <= f.ax + reach; i++) {
      if (!solid(i, j)) continue;
      sum += i;
      count++;
    }
  }
  const mid = count ? Math.round(sum / count) : f.ax;
  const sx = mid - (size >> 1);
  const sy = Math.max(0, top - 1);
  g.save();
  g.beginPath();
  g.rect(x, y, size, size);
  g.clip();
  g.drawImage(c, sx, sy, size, size, x, y, size, size);
  g.restore();
  return true;
}

