// ============================================================================
// How the battle's own furniture fits a window, in art pixels: the bar over the
// field, the reserves under it, and the panels that cover it. The menus aim for
// bigger pixels (keep/fit); here the fight comes first, so the pieces round it
// are a little smaller and leave it the room.
// ============================================================================

import { getUnitDef } from "@/data/units";
import { textWidth, type Face } from "@/components/pixel/font";
import type { ArenaSize } from "@/assets/arenaArt";
import { pickSize } from "@/engine/ArenaStage";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";

/** The part every window shows: a phone's whole width. */
export const WAR_W = 195;
const PHONE = 440;
const ROWS = 400;
/** A window lying down has less height to give. */
const ROWS_LOW = 292;
const K_WHOLE = 1.6;

/** Screen (CSS) pixels to one art pixel. */
export function fitWar(width: number, height: number, dpr: number): number {
  if (width <= PHONE && height > width) return Math.min(width / WAR_W, height / 380);
  const rows = height < 560 ? ROWS_LOW : ROWS;
  const whole = Math.floor(Math.min(width / WAR_W, height / rows) * dpr + 1e-6) / dpr;
  return whole >= K_WHOLE ? whole : Math.max(0.5, Math.min(width / WAR_W, height / rows));
}

/** Rows of the bar over the field. */
export const BAR = 22;

// --- at the arena's sides, on a computer ------------------------------------

/** Columns of a panel there. */
export const SIDE_W = 108;
/** Field units past the field's edge that the side walls and ways take up. */
const WALLS = 38;
/** Where the two panels start, in columns. */
export interface Sides {
  left: number;
  right: number;
}
/** With a mouse and scenery enough beside the field when it takes the whole
 *  height, the bar and the tray give way to panels over that scenery. Phones
 *  and tablets keep theirs however wide they lie: `mouse` is false there. */
export function sidesOf(width: number, height: number, k: number, mouse: boolean): Sides | null {
  if (!mouse) return null;
  const scale = Math.min(width / FIELD_WIDTH, height / FIELD_HEIGHT);
  const room = Math.floor((width / 2 - (FIELD_WIDTH / 2 + WALLS) * scale) / k);
  if (room < SIDE_W + 6) return null;
  // In the middle of what is free, but on a very wide window near the fight.
  const left = room - SIDE_W - Math.min(40, (room - SIDE_W) >> 1);
  return { left, right: Math.floor(width / k + 0.01) - left - SIDE_W };
}
/** Plates of one width for whoever waits in the panel, and their lettering. */
export function sideHand(ids: readonly string[]): { w: number; face: Face } {
  const w = SIDE_W - 12;
  return { w, face: ids.every((id) => slimWidth(id, "body") <= w) ? "body" : "narrow" };
}

// --- the reserves -----------------------------------------------------------

/** Rows from the top of a reserve's frame to its feet: room for the Orc's axe. */
export const STAND = 68;
export const RESERVE_H = STAND + 15;
/** Rows of the whole tray: its gold seam, the badge that overlaps the frame,
 *  and the frames. */
export const TRAY = RESERVE_H + 10;
const RESERVE_MIN = 38;
const GAP = 3;

// --- the same on a computer: a strip of faces and names, so the arena keeps the height

/** A window lying down, or wider than any phone held upright. */
export const slimTray = (width: number, height: number): boolean => width > height || width >= 700;
export const FACE = 18;
/** Rows of a reserve's plate, and of the whole strip. */
export const SLIM_H = FACE + 4;
export const SLIM_TRAY = SLIM_H + 7;
/** Which of an arena's pictures a battle in this window is fought in: what the
 *  bar and the tray leave of it decides. The first loading (boot) fetches those. */
export function arenaShape(width: number, height: number, dpr: number, mouse: boolean): ArenaSize {
  const k = fitWar(width, height, dpr);
  const bars = sidesOf(width, height, k, mouse) ? 0 : (BAR + (slimTray(width, height) ? SLIM_TRAY : TRAY)) * k;
  const fine = Math.min(2, Math.max(1, Math.floor(dpr)));
  return pickSize(Math.round(width * fine), Math.round((height - bars) * fine)).size;
}
export const slimWidth = (id: string, face: Face): number => FACE + 11 + Math.max(textWidth(getUnitDef(id).name, face), textWidth(NEXT, face));
/** What the chosen one says under its name. */
export const NEXT = "Next in";

export type Reach = readonly [left: number, right: number];
/** Columns of a reserve's frame: its unit's own reach, staff and all, and its
 *  name. */
export function reserveWidth(id: string, [left, right]: Reach, face: Face): number {
  return Math.max(RESERVE_MIN, left + right + 5, textWidth(getUnitDef(id).name, face) + 6);
}
const across = (widths: readonly number[]) => widths.reduce((n, w) => n + w + GAP, -GAP);
/** How a hand stands in `view` columns, given how wide each of it is in a
 *  lettering: which one its names take, and how much smaller its pixels are
 *  than the rest of the battle's (four wide ones on a phone). */
export function reservesFit(wide: readonly ((face: Face) => number)[], view: number): { face: Face; times: number } {
  const need = (face: Face) => across(wide.map((w) => w(face))) + 6;
  if (need("body") <= view) return { face: "body", times: 1 };
  return { face: "narrow", times: Math.min(1, view / need("narrow")) };
}
/** Where each frame starts, side by side in the middle of `view` columns. */
export function reserveSpots(widths: readonly number[], view: number): number[] {
  let x = Math.floor((view - across(widths)) / 2);
  return widths.map((w) => {
    const at = x;
    x += w + GAP;
    return at;
  });
}
