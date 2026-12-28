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

const veiled = new Map<string, HTMLCanvasElement>();
/** A piece nobody has found yet: it lies in deep shadow, its shape and no more than a hint of
 *  what is on it (as the faces of monsters not met yet do). */
export function veiledPiece(g: Ctx, art: Pieces | null, lineId: string, x: number, foot: number, cut: Cut = "full"): void {
  if (!art || pieceAt(lineId) < 0) return;
  const key = `${lineId} ${cut}`;
  let c = veiled.get(key);
  if (!c) {
    c = document.createElement("canvas");
    c.width = c.height = PIECE;
    const v = c.getContext("2d")!;
    piece(v, art, lineId, PIECE / 2, FOOT, cut);
    v.globalCompositeOperation = "source-atop";
    v.fillStyle = "rgba(38, 42, 52, 0.86)";
    v.fillRect(0, 0, PIECE, PIECE);
    veiled.set(key, c);
  }
  g.drawImage(c, Math.round(x) - PIECE / 2, Math.round(foot) - FOOT);
}

/** How long a piece takes to crack. */
export const CRACK = 0.4;
/** A piece cracking on (x, foot), `a` seconds ago: it shakes, a hot crack runs down
 *  it, and the crack stays, gone cold. Nothing else may be drawn there yet. */
export function crackOpen(g: Ctx, art: ForgeArt | null, lineId: string, x: number, foot: number, a: number, seed: number): void {
  const i = pieceAt(lineId);
  if (!art || i < 0 || a < 0) return;
  const r = noise(seed);
  const [x0, y0] = [Math.round(x) - PIECE / 2, Math.round(foot) - FOOT];
  piece(g, art, lineId, x + (a > 0.2 && a < CRACK ? (Math.floor(a * 20) % 2 ? 1 : -1) : 0), foot);
  // Only over the piece itself, however thin it is.
  g.globalCompositeOperation = "source-atop";
  let at = x0 + 20 + (r() - 0.5) * 6;
  for (let y = 0; y < PIECE * Math.min(1, a / 0.25); y++) {
    at += Math.floor(r() * 3) - 1 + (y % 7 === 0 ? (r() - 0.5) * 6 : 0);
    rect(g, at, y0 + y, 2, 1, "k");
    rect(g, at + 1, y0 + y, 1, 1, a < CRACK ? "F" : a < CRACK + 0.5 ? "f" : "K");
  }
  g.globalCompositeOperation = "source-over";
}
