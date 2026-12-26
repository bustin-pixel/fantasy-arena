// ============================================================================
// The Black Keep's pictures (public/sprites/keep). Every room comes as the
// middle a phone shows and the whole built-out picture; the second is fetched
// only by a window that shows more than the first.
// ============================================================================

import { useEffect } from "react";
import { drawWide, pictures, usePictures, type Pictures } from "@/components/pixel/pictures";
import { rect, type Ctx } from "@/components/pixel/kit";
import { items } from "@/components/forge/art";
import { W } from "./fit";
import { COURSE } from "./panelFit";
import { ALCOVE, TORCHES } from "./panelSheets";
import { ROOMS, SIDE, WING, type Patch, type RoomName } from "./sheets";

const DIR = "/sprites/keep/";
const sets = new Map<string, Pictures<string>>();
function setOf(...names: string[]): Pictures<string> {
  const id = names.join();
  let set = sets.get(id);
  if (!set) sets.set(id, (set = pictures(DIR, names)));
  return set;
}

export interface RoomArt {
  still: HTMLImageElement;
  flames: HTMLImageElement;
  /** Columns of the picture left of the middle 195. */
  side: number;
}
/** The room's art for a window `cols` wide, or null until it is here. */
export function useRoom(room: RoomName, cols: number): RoomArt | null {
  const small = usePictures(setOf(room, `${room}_fx`));
  const big = usePictures(setOf(`${room}_wide`), cols > W + SIDE * 2);
  if (!small) return null;
  const wide = big?.[`${room}_wide`];
  return { still: wide ?? small[room], flames: small[`${room}_fx`], side: wide ? WING : SIDE };
}
/** One picture of its own (the Archivist, the mist's mask, the open tomes). */
export const usePicture = (name: string): HTMLImageElement | null => usePictures(setOf(name))?.[name] ?? null;

/** Every flame in the keep keeps this time, 7 pictures a second. */
export const FPS = 7;
const FLAMES = [0, 1, 2, 3, 1, 0, 3, 2];
const flameAt = (t: number) => FLAMES[Math.floor(t * FPS + 0.01) % FLAMES.length];

/** The window onto a room: columns and rows painted, the column its middle
 *  starts at, and the row at the top (row 0 is the top of a phone's picture;
 *  Home's goes on above it). */
export interface Sight {
  cols: number;
  rows: number;
  mid: number;
  top: number;
}
/** Rows at the top and foot of every picture with nothing in them but sky or
 *  bricks. */
const SPARE = 60;
/** Columns at each end of the long shelf before the first tome, to the middle
 *  of a pillar: an ultrawide window shows more of those, not more tomes. */
const NICHE = 75;
/** Mirrors that many rows over the line at `y`: upwards (-1) or down (1). */
function flip(g: Ctx, y: number, cols: number, way: -1 | 1): void {
  g.save();
  g.setTransform(1, 0, 0, -1, 0, 2 * y);
  const from = way < 0 ? y : y - SPARE;
  g.drawImage(g.canvas, 0, from, cols, SPARE, 0, from, cols, SPARE);
  g.restore();
}

/** The room, and its flames as they are at `t`. Only the flames ever change:
 *  the light they throw stays still. */
export function paintRoom(g: Ctx, room: RoomName, art: RoomArt, { cols, rows, mid, top }: Sight, t: number): void {
  const { step, flames, up } = ROOMS[room];
  const y0 = -top - up;
  const h = art.still.height;
  rect(g, 0, 0, cols, rows, "K");
  drawWide(g, art.still, 0, h, mid - art.side, y0, cols, room === "vault9" ? NICHE : art.side);
  // Past the picture's top and bottom: more of the plain sky, or of the wall.
  for (let y = y0; y > 0; y -= SPARE) flip(g, y, cols, -1);
  for (let y = y0 + h; y < rows; y += SPARE) flip(g, y, cols, 1);
  const n = flameAt(t);
  if (n === 0) return;
  for (const [x, y, w, fh, at] of flames as readonly Patch[]) {
    const X = mid + x;
    if (x < -art.side || x + w > W + art.side || X + w <= 0 || X >= cols || y0 + y + fh <= 0 || y0 + y >= rows) continue;
    g.drawImage(art.flames, at, (n - 1) * step, w, fh, X, y0 + y, w, fh);
  }
}

/** Fetches what the panels stand on while the page is still being read, so that
 *  the first one opens with its picture in it. (A panel that finds one missing
 *  asks again, and says so if it can't be had.) */
export function usePanelsAhead(): void {
  useEffect(() => {
    for (const set of [setOf("alcove", "alcove_fx"), setOf("satchel"), items]) set.load().catch(() => {});
  }, []);
}
/** The niche behind a unit's Info, and its two torches. */
export const useAlcove = () => usePictures(setOf("alcove", "alcove_fx"));
export function paintAlcove(g: Ctx, art: Record<string, HTMLImageElement>, t: number, more = 0): void {
  g.save();
  g.translate(0, more);
  g.drawImage(art.alcove, 0, 0);
  // They don't flicker as one.
  TORCHES.flames.forEach(([x, y, w, h, at], i) => {
    const n = flameAt(t + i * 0.43);
    if (n > 0) g.drawImage(art.alcove_fx, at, (n - 1) * TORCHES.step, w, h, x, y, w, h);
  });
  g.restore();
  if (more > 0) raise(g, art.alcove, more);
}
/** For a boss too tall for it, the niche gets `more` rows of wall over its arch:
 *  courses of the stone between the posts, and taller doors and posts. */
function raise(g: Ctx, pic: HTMLImageElement, more: number): void {
  const [top, post, w] = [3, 52, ALCOVE.w];
  for (const x of [0, w - post]) g.drawImage(pic, x, 12, post, more, x, top, post, more);
  for (let y = 0; y < more; y += COURSE) {
    g.save();
    // Every other course the other way round, so that no stone sits on its twin.
    if ((y / COURSE) % 2) g.transform(-1, 0, 0, 1, w, 0);
    g.drawImage(pic, post, top, w - post * 2, COURSE, post, top + y, w - post * 2, COURSE);
    g.restore();
  }
  g.drawImage(pic, 0, 0, w, top, 0, 0, w, top);
}
