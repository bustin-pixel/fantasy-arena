// ============================================================================
// The Smithy's pictures (tools/blender-sprites/forge/export.cjs packs them). A
// phone needs BASE; the built-out room is only fetched by a window that shows
// more than a phone does.
// ============================================================================

import { pictures, usePictures } from "@/components/pixel/pictures";
import { noise, rect, type Ctx } from "@/components/pixel/kit";
import { PIECES } from "./sheets";

const DIR = "/sprites/forge/smithy/";
const BASE = ["room", "smith", "fire", "lamps", "candles", "items"] as const;
const WIDE = ["wide", "wide_lamps", "wide_candles"] as const;
export type ForgeArt = Record<(typeof BASE)[number], HTMLImageElement>;
export type WideForgeArt = Record<(typeof WIDE)[number], HTMLImageElement>;

const base = pictures(DIR, BASE);
const wide = pictures(DIR, WIDE);

/** The art, or null until it is here. The Forge works without it: the names,
 *  prices and buttons are drawn, only the pictures are missing. */
export const useForgeArt = (): ForgeArt | null => usePictures(base);
/** The built-out room, once a window has needed it. */
export const useWideForgeArt = (needed: boolean): WideForgeArt | null => usePictures(wide, needed);

/** Only the pieces, for the panels that show a unit's gear. */
export const items = pictures(DIR, ["items"]);
export type Pieces = Pick<ForgeArt, "items">;
export const usePieces = (): Pieces | null => usePictures(items);

/** A piece stands on row 34 of its 40-pixel cell. */
export const PIECE = 40;
const FOOT = 34;
/** Which column of items.png a line is in, or -1 for one with no picture yet
 *  (its alcove stays empty; the specs keep every line in the game covered). */
export const pieceAt = (lineId: string): number => PIECES.indexOf(lineId);

/** The rows of items.png: full size, three quarters, two rings of hot rim. */
export type Cut = "full" | "small" | "rim" | "rimWide";
const ROW: Record<Cut, number> = { full: 0, small: 1, rim: 2, rimWide: 3 };
/** Draws a piece standing on (x, foot). */
export function piece(g: Ctx, art: Pieces | null, lineId: string, x: number, foot: number, cut: Cut = "full"): void {
  const i = pieceAt(lineId);
  if (!art || i < 0) return;
  g.drawImage(art.items, i * PIECE, ROW[cut] * PIECE, PIECE, PIECE, Math.round(x) - PIECE / 2, Math.round(foot) - FOOT, PIECE, PIECE);
}

/** How long a piece takes to crack, and then for the bits to be gone. */
export const CRACK = 0.4;
const BITS = 0.85;
/** A piece breaking on (x, foot), `a` seconds ago: a crack runs down it, then it
 *  flies apart. Nothing else may be drawn where the crack runs yet. */
export function shatter(g: Ctx, art: ForgeArt | null, lineId: string, x: number, foot: number, a: number, seed: number): void {
  const i = pieceAt(lineId);
  if (!art || i < 0 || a >= CRACK + BITS) return;
  const r = noise(seed);
  const [x0, y0] = [Math.round(x) - PIECE / 2, Math.round(foot) - FOOT];
  if (a < CRACK) {
    piece(g, art, lineId, x + (a > 0.2 ? (Math.floor(a * 20) % 2 ? 1 : -1) : 0), foot);
    // Only over the piece itself, however thin it is.
    g.globalCompositeOperation = "source-atop";
    let at = x0 + 20 + (r() - 0.5) * 6;
    for (let y = 0; y < PIECE * Math.min(1, a / 0.25); y++) {
      at += Math.floor(r() * 3) - 1 + (y % 7 === 0 ? (r() - 0.5) * 6 : 0);
      rect(g, at, y0 + y, 2, 1, "k");
      rect(g, at + 1, y0 + y, 1, 1, "F");
    }
    g.globalCompositeOperation = "source-over";
    return;
  }
  const b = a - CRACK;
  for (let v = 0; v < 8; v++) {
    for (let u = 0; u < 8; u++) {
      const vx = (u - 3.5) * 13 + (r() - 0.5) * 34;
      const vy = -28 - 70 * r();
      if (b > 0.4 + (BITS - 0.4) * r()) continue;
      g.drawImage(art.items, i * PIECE + u * 5, v * 5, 5, 5, Math.round(x0 + u * 5 + vx * b), Math.round(y0 + v * 5 + vy * b + 130 * b * b), 5, 5);
    }
  }
}
