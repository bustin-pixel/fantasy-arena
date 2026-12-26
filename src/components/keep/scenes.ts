// ============================================================================
// The scene under the name on a Compendium book's first page. They are kept in
// big pixels, like a picture in a 16-bit game, and every page cuts its own
// window out of one: tall and narrow on a phone, nearly the whole on a wide
// screen. What a scene is about stands in its middle.
// ============================================================================

import type { Ctx } from "@/components/pixel/kit";
import { SCENE, SCENES } from "./sceneSheet";

/** Art pixels to one of a scene's own. */
export const BIG = 2;
/** The row of its own a scene is centred on, and those with something further up
 *  (a moon, the gems) that has to stay in the picture: the last row they may
 *  start at. */
const MIDDLE = 44;
const START: Record<string, number> = { depths: 6, bonefields: 7, boons: 6, eclipse_spire: 8, fallen_cathedral: 11 };

export interface Window {
  /** Columns and rows of the scene, cut from here. */
  x: number;
  y: number;
  w: number;
  h: number;
}
/** The part of a scene that fills `w` x `h` art pixels. */
export function sceneWindow(book: string, w: number, h: number): Window {
  const [cols, rows] = [Math.ceil(w / BIG), Math.ceil(h / BIG)];
  const top = Math.min(MIDDLE - (rows >> 1), START[book] ?? SCENE.h);
  return { x: (SCENE.w - cols) >> 1, y: Math.min(SCENE.h - rows, Math.max(0, top)), w: cols, h: rows };
}
export function drawScene(g: Ctx, sheet: HTMLImageElement, book: string, x: number, y: number, w: number, h: number): void {
  const at = SCENES.indexOf(book);
  if (at < 0) return;
  const cut = sceneWindow(book, w, h);
  g.save();
  g.beginPath();
  g.rect(x, y, w, h);
  g.clip();
  g.imageSmoothingEnabled = false;
  g.drawImage(sheet, at * SCENE.w + cut.x, cut.y, cut.w, cut.h, x, y, cut.w * BIG, cut.h * BIG);
  g.restore();
}
