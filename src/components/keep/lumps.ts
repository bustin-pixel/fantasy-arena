// ============================================================================
// What lies in the Bag beside the gear, drawn big enough for a tile: the Demon
// Heart in its five pieces, and a lump of Starmetal. String art in the kit's inks,
// the same two things as the small marks (panelArt MARK.demon, kit ICONS.star).
// ============================================================================

import { dither, dot, ellipse, rect, type Ctx, type Ink } from "@/components/pixel/kit";

/** Black, and still burning in its cracks. */
const HEART = [
  ".......kk.........kk.......",
  "....kkkQQkkk...kkkQQkkk....",
  "...kQQQQQQQQk.kQQQQQQQQk...",
  "..kQQQQQQQQQQkQQQQQQQQQqk..",
  ".kQQQQQQQQQQqhQQQQQQQqqqqk.",
  ".kQQQQQQQQqqqGQQQQQqqqqqqk.",
  "kQQQQQQQQqqqqGQQQQqqqqqqqqk",
  "kQQQQQQqqqqqQGQQqqqqqqqqqqk",
  "kQQQQqqqqqqQHQqqqqqqqqqqppk",
  "kQQqqqqQqqqQHQqqqqqqqqqpppk",
  "khhhGGGQQqqQQHQqqqqqqpppppk",
  ".kqqqqQHQQppQHQQqqqQQpphhk.",
  ".kqqqqQQHQQQpQFQqqQQGGGhpk.",
  ".kqqqqqQQHHFQFFQpQQHQppppk.",
  "..kqqpppQQQFFFFFQQHQQppok..",
  "...kpppppppQFQFFHHQQppok...",
  "...kppppppQQFQFQQQQpoook...",
  "....kppppoQHQpQHQQooQok....",
  ".....kppooQHQpQQHHQQGk.....",
  "......kooooQHQpoQQGGk......",
  ".......kkoQQHQoooQkk.......",
  ".........kQGQQoook.........",
  "..........kkoookk..........",
  "............kok............",
  ".............k.............",
] as const;
/** Which of its five pieces each pixel is part of. */
const PIECE = [
  ".......11.........22.......",
  "....11111111...22222222....",
  "...1111111111.2222222222...",
  "..11111111111122222222222..",
  ".1111111111111222222222222.",
  ".1111111111111222222222222.",
  "111111111111112222222222222",
  "111111111111112222222222222",
  "111111111111122222222222222",
  "111111111111122222222222222",
  "111111111111122222222222222",
  ".3333331111111222222222222.",
  ".3333333111111222222222444.",
  ".3333333311111222222444444.",
  "..33333333331522222444444..",
  "...333333333355422444444...",
  "...333333333355444444444...",
  "....3333333355544444444....",
  ".....33333335555444444.....",
  "......333333555555444......",
  ".......3333335555554.......",
  ".........333555555.........",
  "..........3555555..........",
  "............555............",
  ".............5.............",
] as const;
/** Off a fallen star: dark outside, white-hot at its heart. */
const STAR = [
  "...........................",
  "..........kkkkkk...........",
  ".......kkk555555kkk........",
  "......kf55555555555k.......",
  ".....k55f55555555555k......",
  "....k5555E55555555555k.....",
  "...k55555E55555555554Ek....",
  "..k555555EER54555544EE3k...",
  ".k5555544RFREEEEE4RFE333k..",
  ".k5554444RFEEFFFEEEFR3322k.",
  ".k5444444REFFFFFFFFR32222k.",
  ".k4444443EFFDDDDDFFE22222k.",
  ".k4444333EFFDDDDDFFE22222k.",
  ".k4fE43R3EFDDDDDDDFE22222k.",
  ".k55EEEFREFFDDDDDFFERR222k.",
  ".k44444FFFFFDDDDDFFFFFEEEk.",
  "..k44443RREFFFFFFFERR221k..",
  "...k433333EEEFFFEEE2211k...",
  "....k3333322EEEFE111111k...",
  ".....k3332222RFRR11111k....",
  "......k222221EE111111k.....",
  "......k22211EE11111kk......",
  ".......kkkk1E1111kk........",
  "...........kkkkkk..........",
  "...........................",
] as const;

export const LUMP = { w: 27, h: 25 };

/** The heart, `pieces` fifths of it there and the rest only its shadow. */
export function drawHeart(g: Ctx, x: number, y: number, pieces: number): void {
  HEART.forEach((row, j) =>
    [...row].forEach((ch, i) => {
      if (ch === ".") return;
      const there = ORDER.indexOf(PIECE[j][i]) < pieces;
      dot(g, x + i, y + j, there ? (ch as Ink) : ch === "k" ? "3" : "1");
    })
  );
}
/** It is put together from the bottom up. */
const ORDER = ["3", "5", "4", "1", "2"];

export function drawStarmetal(g: Ctx, x: number, y: number): void {
  STAR.forEach((row, j) => [...row].forEach((ch, i) => ch !== "." && dot(g, x + i, y + j, ch as Ink)));
}

export type LumpId = "heart" | "starmetal";
const GLOW: Record<LumpId, Ink> = { heart: "o", starmetal: "m" };
/** One of them in its alcove, as a stone stands in its own (shop/stones stoneBox). Of the
 *  heart, `pieces` fifths. */
export function lumpBox(g: Ctx, id: LumpId, x: number, y: number, w: number, h: number, pieces = 5): void {
  const [mx, my] = [x + (w >> 1), y + (h >> 1)];
  rect(g, x, y, w, h, "k");
  dither(g, x + 2, y + 2, w - 4, h - 4, GLOW[id], 4);
  ellipse(g, mx, my, Math.round(w * 0.36), Math.round(h * 0.38), GLOW[id], 2);
  rect(g, x + 1, y + 1, w - 2, 1, "4");
  rect(g, x + 1, y + 1, 1, h - 2, "4");
  rect(g, x + 1, y + h - 2, w - 2, 1, "3");
  rect(g, x + w - 2, y + 1, 1, h - 2, "3");
  const [lx, ly] = [mx - (LUMP.w >> 1), my - (LUMP.h >> 1)];
  if (id === "heart") drawHeart(g, lx, ly, pieces);
  else drawStarmetal(g, lx, ly);
}

/** A pouch, for the tab a phone has no room to write "Materials" on. */
const POUCH = [
  "..#.##.#..",
  "..######..",
  "...####...",
  "..######..",
  ".########.",
  "##########",
  "##########",
  "##########",
  ".########.",
  "..######..",
] as const;
export const POUCH_W = POUCH[0].length;
export function drawPouch(g: Ctx, x: number, y: number, ink: Ink, shadow: Ink): void {
  for (const [dy, c] of [[1, shadow], [0, ink]] as const) POUCH.forEach((row, j) => [...row].forEach((ch, i) => ch === "#" && dot(g, x + i, y + j + dy, c)));
}
