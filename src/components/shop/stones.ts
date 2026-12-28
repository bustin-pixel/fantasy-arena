// ============================================================================
// The XP Stones' picture, for the shelf and for a unit's page, and the alcove
// they stand in. Art: tools/blender-sprites/grubbins (stones.py, stones.cjs).
// ============================================================================

import { clipped, dither, ellipse, rect, type Ctx, type Ink } from "@/components/pixel/kit";
import { pictures, usePictures } from "@/components/pixel/pictures";
import { XP_STONES, type StoneId } from "@/meta/economy";
import { STONE_ORDER } from "@/meta/stones";

const set = pictures("/sprites/shop/counter/", ["stones"]);
export type StoneArt = { stones: HTMLImageElement };
export const useStoneArt = (): StoneArt | null => usePictures(set);

const CELL = 40;
/** A stone stands on row 34 of its cell. */
const FOOT = 34;
/** Its marks burn in the XP bar's colours; the pair's in green. */
export const stoneInk = (id: StoneId): { c: Ink; glow: Ink } => (XP_STONES[id].wins > 0 ? { c: "l", glow: "L" } : { c: "E", glow: "x" });

/** A stone in its alcove, standing `foot` rows down. */
export function stoneBox(g: Ctx, art: StoneArt | null, id: StoneId, x: number, y: number, w: number, h: number, foot: number, small = false): void {
  const { glow } = stoneInk(id);
  const [mx, my] = [x + (w >> 1), y + (h >> 1)];
  rect(g, x, y, w, h, "k");
  dither(g, x + 2, y + 2, w - 4, h - 4, glow, 4);
  ellipse(g, mx, my, Math.round(w * 0.36), Math.round(h * 0.38), glow, 2);
  rect(g, x + 1, y + 1, w - 2, 1, "4");
  rect(g, x + 1, y + 1, 1, h - 2, "4");
  rect(g, x + 1, y + h - 2, w - 2, 1, "3");
  rect(g, x + w - 2, y + 1, 1, h - 2, "3");
  if (!art) return;
  clipped(g, x + 2, y + 2, w - 4, h - 4, () =>
    g.drawImage(art.stones, STONE_ORDER.indexOf(id) * CELL, small ? CELL : 0, CELL, CELL, mx - CELL / 2, y + foot - FOOT, CELL, CELL));
}

/** What it gives, and as short as a phone's card needs it. */
export const stoneGives = (id: StoneId, short = false): string =>
  XP_STONES[id].wins > 0 ? "XP x2" : `+${XP_STONES[id].xp.toLocaleString("en-US")}${short ? "" : " XP"}`;

