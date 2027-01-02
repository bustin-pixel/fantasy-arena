// ============================================================================
// What every page of a Compendium book is written with: its inks, a heading, a block
// of words, a painting in its brass frame. bookPages lays pages out of them, ninePages
// those of the black book.
// ============================================================================

import type { Face } from "@/components/pixel/font";
import type { Pieces } from "@/components/forge/art";
import { dither, dot, rect, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { drawScene } from "./scenes";

/** The pictures pages are printed with; one that is not here yet leaves its
 *  place dark until it is. */
export interface PageArt {
  pieces: Pieces | null;
  scenes: HTMLImageElement | null;
  /** The black book's locks (ninePages). */
  nine: HTMLImageElement | null;
}
/** The writable part of a page. */
export interface Room {
  w: number;
  h: number;
}
/** Something on a page that is more than ink: the guides point at some of them,
 *  a tap opens others. */
export interface Spot {
  cls: string;
  x: number;
  y: number;
  w: number;
  h: number;
  label?: string;
  /** What a tap opens. Without either it is only a place. */
  unit?: string;
  item?: string;
  /** Something of its own that lives there while the page lies open (KeepNine). */
  own?: string;
  /** A card there is nothing behind yet. */
  shut?: boolean;
  inside?: Spot[];
}
export interface Block {
  h: number;
  /** Rows it can make use of, if the page has them to spare. */
  most?: number;
  /** Rows kept clear above it. */
  gap: number;
  draw: (g: Ctx, y: number, h: number, art: PageArt) => void;
  spots?: (y: number, h: number) => Spot[];
  /** Neighbours of one group share a box of this name. */
  group?: string;
}
// --- writing -----------------------------------------------------------------

export const INK: Ink = "w";
export const SOFT: Ink = "x";
export const HEAD: Ink = "p";
export const RULE: Ink = "y";
export const GOOD: Ink = "L";

export interface Words {
  L: string[];
  face: Face;
}
/** In the roomier letters if no word is wider than the page in them. */
export function lettered(s: string, w: number, faces: readonly Face[] = ["body", "narrow"]): Words {
  for (const face of faces) {
    const L = wrapText(s, w, face);
    if (face === faces[faces.length - 1] || L.every((l) => textWidth(l, face) <= w)) return { L, face };
  }
  return { L: [s], face: "narrow" };
}
export const LINE = { body: 9, bold: 9, narrow: 8 } as const;
export const rows = ({ L, face }: Words) => L.length * LINE[face];
export function write(g: Ctx, { L, face }: Words, x: number, y: number, ink: Ink, align: "left" | "center" = "left"): void {
  L.forEach((l, i) => text(g, l, x, y + i * LINE[face], ink, { face, align }));
}

export const titled = (s: string, w: number): Words =>
  textWidth(s) <= w ? { L: [s], face: "body" } : textWidth(s, "narrow") <= w ? { L: [s], face: "narrow" } : lettered(s, w);
/** `lines`: as tall as the longer heading of the page beside it. */
export function headingBlock(s: string, w: number, lines = 1): Block {
  const words = titled(s, w);
  const n = Math.max(lines, words.L.length);
  const h = 7 + n * 9;
  return {
    h, gap: 0,
    draw: (g, y) => {
      write(g, words, w >> 1, y + (((n - words.L.length) * 9) >> 1), HEAD, "center");
      const [r, m] = [y + h - 6, w >> 1];
      rect(g, 4, r, w - 8, 1, RULE);
      dither(g, 0, r, 4, 1, RULE, 2);
      dither(g, w - 4, r, 4, 1, RULE, 2);
      for (const [a, b] of [[0, 2], [1, 1], [2, 0]]) {
        rect(g, m - a, r - b, a * 2 + 1, 1, HEAD);
        rect(g, m - a, r + b, a * 2 + 1, 1, HEAD);
      }
    },
  };
}
export function wordsBlock(words: Words, w: number, ink: Ink, align: "left" | "center", gap: number, cls?: string): Block {
  const h = rows(words);
  return {
    h, gap,
    draw: (g, y) => write(g, words, align === "center" ? w >> 1 : 0, y, ink, align),
    spots: cls ? (y) => [{ cls, x: 0, y, w, h }] : undefined,
  };
}

/** The book's scene in a brass frame. */
export function framed(g: Ctx, scenes: HTMLImageElement | null, id: string, x: number, y: number, w: number, h: number): void {
  rect(g, x, y, w, h, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, "h");
  rect(g, x + 1, y + 1, w - 2, 1, "H");
  rect(g, x + 1, y + 1, 1, h - 2, "G");
  rect(g, x + 2, y + 2, w - 4, h - 4, "x");
  rect(g, x + 3, y + 3, w - 6, h - 6, "k");
  if (scenes) drawScene(g, scenes, id, x + 4, y + 4, w - 8, h - 8);
  for (const [a, b] of [[x, y], [x + w - 5, y], [x, y + h - 5], [x + w - 5, y + h - 5]]) {
    rect(g, a, b, 5, 5, "k");
    rect(g, a + 1, b + 1, 3, 3, "G");
    dot(g, a + 1, b + 1, "F");
    dot(g, a + 3, b + 3, "h");
  }
}

