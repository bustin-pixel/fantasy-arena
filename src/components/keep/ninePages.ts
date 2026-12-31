// ============================================================================
// What the black book has on its pages and no other book does: a seal's lock beside the
// face of whoever guards it, and the four who could carry the lamp. Both stand in the
// picture of a page as it is printed; while the book lies open, KeepNine draws the ones that
// move over them with the same hands. Their pictures are on nine.png
// (tools/blender-sprites/keep/nine/pack.cjs).
// ============================================================================

import type { SealPage } from "@/components/compendium/books";
import { button, clipped, dither, rect, text, textWidth, type Ctx } from "@/components/pixel/kit";
import { getUnitDef } from "@/data/units";
import { DUNGEON_IDS } from "@/data/dungeons";
import { canCarry, HEROES, type SealSlice } from "@/meta/seals";
import type { PlayerSave } from "@/state/persistence";
import { HEAD, INK, lettered, LINE, rows, wordsBlock, write, type Block } from "./bookInk";
import { foeBox } from "./sheetArt";
import { sidestep } from "./fit";
import { drawUnit, reachOf, shadowOf } from "./sprites";

// --- a seal ---------------------------------------------------------------------

/** Where things are on nine.png: the lock's eight pictures, the crack that goes over its
 *  sign, the nine signs in dungeon order. (Its cover's plate and small locks: bookArt.) */
const LOCK = { w: 24, h: 30, over: 30, sign: { y: 60, s: 15, x: 4, at: 12 } };
/** The first picture of it whole, the last of it broken. */
export const LOCK_FRAMES = 8;
export const BOX = 38;
/** The book on the Archivist's desk: where its piece of the desk goes and its cover lies (columns
 *  and rows of the desk's picture), and its rows on nine.png. */
export const NINE_DESK = {
  x: 26, y: 109, w: 44, h: 30, sheet: 93, cover: [31, 110, 60, 130],
  rows: { shut: { row: 0, frames: 1 }, calls: { row: 1, frames: 6 }, open: { row: 2, frames: 1 }, broken: { row: 3, frames: 1 } },
  /** Its nine locks, row by row, counted from its own corner. */
  locks: [5, 10, 15].flatMap((y) => [9, 17, 25].map((x) => [x, y] as const)),
  lock: [5, 4],
} as const;

/** The lock in its box; `f` counts from shut to sprung open. */
export function drawLock(g: Ctx, nine: HTMLImageElement | null, { id, state }: SealPage, f: number, x: number, y: number): void {
  rect(g, x, y, BOX, BOX, "k");
  rect(g, x + 1, y + 1, BOX - 2, BOX - 2, "4");
  rect(g, x + 2, y + 2, BOX - 4, BOX - 4, "1");
  dither(g, x + 2, y + BOX - 9, BOX - 4, 7, "K", 2);
  if (!nine) return;
  const [lx, ly] = [x + ((BOX - LOCK.w) >> 1), y + 4];
  g.drawImage(nine, f * LOCK.w, 0, LOCK.w, LOCK.h, lx, ly, LOCK.w, LOCK.h);
  if (state === "sold") return;
  const { s } = LOCK.sign;
  g.drawImage(nine, DUNGEON_IDS.indexOf(id) * s, LOCK.sign.y, s, s, lx + LOCK.sign.x, ly + LOCK.sign.at, s, s);
  g.drawImage(nine, f * LOCK.w, LOCK.over, LOCK.w, LOCK.h, lx, ly, LOCK.w, LOCK.h);
}

const twoBoxes = (w: number) => {
  const gap = Math.min(w - BOX * 2, 24);
  const x = (w - BOX * 2 - gap) >> 1;
  return { face: x, lock: x + BOX + gap };
};
/** Its guard and its lock, side by side. */
export function sealBlock(seal: SealPage, save: PlayerSave, w: number): Block {
  const { face, lock } = twoBoxes(w);
  const known = seal.state === "broken" || !!save.bestiary[seal.boss]?.encountered;
  return {
    h: BOX, gap: 2,
    draw: (g, y, _h, { nine }) => {
      foeBox(g, seal.boss, known, face, y, BOX, "4");
      drawLock(g, nine, seal, seal.state === "broken" && !seal.fresh ? LOCK_FRAMES - 1 : 0, lock, y);
    },
    spots: (y) => [{ cls: "nine-lock", x: lock, y, w: BOX, h: BOX, ...(seal.fresh && { own: `lock ${seal.id}` }) }],
  };
}
/** Somebody's last words, in red. */
export function quoteBlock(s: string, w: number, small: boolean): Block {
  return wordsBlock(lettered(`"${s}"`, w - 6, small ? ["narrow"] : ["body", "narrow"]), w, HEAD, "center", 7);
}

// --- the lamp -------------------------------------------------------------------

/** What the button says: nobody picked, somebody picked, and asked once more. */
export const LAMP_SAYS = ["Pick one", "Give the lamp", "For good?"] as const;

export interface LampPlan {
  w: number;
  h: number;
  cells: { id: string; x: number; y: number; w: number; h: number }[];
  button: { x: number; y: number; w: number; h: number };
  /** Too narrow for all of them, staffs and all (a phone's page): their faces, as in every small square. */
  faces: boolean;
}
/** A cell the Cleric and his crook stand in with air on either side. */
export const WHOLE = 50;
const FOOT = 58;
const CELL_H = FOOT + 31;
/** Rows of it that are not the four: their frame, the button, the gap between. */
const REST = 33;
/** Four figures two by two, and a button under them, in no more than `room` rows. */
export function lampPlan(w: number, room = 999): LampPlan {
  const wide = Math.min(w, 112);
  const left = (w - wide) >> 1;
  const cw = (wide - 6) >> 1;
  const faces = cw < WHOLE;
  const ch = Math.min(faces ? cw + 13 : CELL_H, (room - REST) >> 1);
  const cells = HEROES.map((id, i) => ({ id, x: left + 2 + (i % 2) * (wide - 4 - cw), y: 2 + (i >> 1) * (ch + 2), w: cw, h: ch }));
  const at = ch * 2 + 6 + 5;
  return { w, h: at + 22, cells, button: { x: left + 1, y: at, w: wide - 2, h: 21 }, faces };
}

/** `step` 0: nobody is picked; 1: `picked` is; 2: and the button has been pressed once. */
export function drawLamp(g: Ctx, save: SealSlice, plan: LampPlan, y0: number, picked: string | null = null, step: 0 | 1 | 2 = 0, t = 0): void {
  const { cells, button: b } = plan;
  const [x, w] = [cells[0].x - 2, cells[1].x + cells[1].w - cells[0].x + 4];
  const tall = b.y - 5;
  rect(g, x, y0, w, tall, "k");
  rect(g, x + 1, y0 + 1, w - 2, tall - 2, "h");
  for (const c of cells) {
    const y = y0 + c.y;
    const can = canCarry(save, c.id);
    const lit = picked === c.id;
    rect(g, c.x, y, c.w, c.h, lit ? "H" : "k");
    rect(g, c.x + 1, y + 1, c.w - 2, c.h - 2, can ? "a" : "1");
    const m = c.x + (c.w >> 1);
    const { name } = getUnitDef(c.id);
    if (plan.faces) {
      foeBox(g, c.id, can, c.x, y, c.w, lit ? "H" : "5");
      if (lit) lantern(g, c.x + c.w - 10, y + 2, 4);
      text(g, name, m, y + c.w + 3, can ? "D" : "5", { align: "center", face: "narrow", shadow: "K" });
      continue;
    }
    const stand = m + sidestep(c.w, reachOf(c.id) ?? [0, 0]);
    clipped(g, c.x + 1, y + 1, c.w - 2, c.h - 2, () => {
      if (lit) {
        dither(g, c.x + 1, y + 1, c.w - 2, FOOT, "b", 2);
        dither(g, c.x + 5, y + 18, c.w - 10, FOOT - 16, "c", 2);
      }
      rect(g, c.x + 1, y + FOOT - 4, c.w - 2, 8, can ? "b" : "2");
      rect(g, c.x + 1, y + FOOT - 4, c.w - 2, 1, can ? "c" : "3");
      if (can) drawUnit(g, c.id, stand, y + FOOT, lit ? t : 0);
      else shadowOf(g, c.id, stand, y + FOOT, "#08080c");
      if (lit) lantern(g, c.x + c.w - 9, y + 1, 5);
    });
    text(g, name, m, y + FOOT + 5, can ? "D" : "5", { align: "center", face: "narrow", shadow: "K" });
  }
  const says = LAMP_SAYS[step];
  button(g, b.x, y0 + b.y, b.w, b.h - 1, "", step ? "gold" : "off");
  text(g, says, b.x + (b.w >> 1), y0 + b.y + 6, step ? "k" : "4", { align: "center", face: textWidth(says) < b.w - 6 ? "body" : "narrow" });
}
const LANTERN = [".666.", "6...6", ".kkk.", "kFDFk", "kDDDk", "kFDFk", "kHFHk", ".kkk."];
/** Hanging on `cord` rows of chain from (x, y). */
function lantern(g: Ctx, x: number, top: number, cord: number): void {
  for (let i = 0; i < cord; i++) rect(g, x + 2, top + i, 1, 1, i % 2 ? "4" : "6");
  const y = top + cord;
  LANTERN.forEach((r, j) => [...r].forEach((c, i) => c !== "." && rect(g, x + i, y + j, 1, 1, c as "k")));
}

/** Everybody who could go; or, when it is settled, who went. */
export function lampBlocks(save: PlayerSave, w: number, room: number): Block[] {
  const { hero, broken } = save.seals;
  if (!hero) {
    const plan = lampPlan(w, room);
    return [{ h: plan.h, gap: 0, draw: (g, y) => drawLamp(g, save, plan, y), spots: (y) => [{ cls: "nine-lamp", x: 0, y, w, h: plan.h, own: "lamp" }] }];
  }
  const box = Math.min(w, 84);
  const x = (w - box) >> 1;
  const says = lettered(`The ${getUnitDef(hero).name} carries the lamp.`, w);
  const count = lettered(broken.length === DUNGEON_IDS.length ? "All nine seals are broken." : `${broken.length} of 9 seals broken.`, w);
  return [
    {
      h: 78, gap: 2,
      draw: (g, y) => {
        rect(g, x, y, box, 78, "k");
        rect(g, x + 1, y + 1, box - 2, 76, "h");
        rect(g, x + 2, y + 2, box - 4, 74, "a");
        dither(g, x + 2, y + 2, box - 4, 60, "b", 2);
        dither(g, x + 16, y + 16, box - 32, 46, "c", 2);
        rect(g, x + 2, y + 62, box - 4, 14, "b");
        rect(g, x + 2, y + 62, box - 4, 1, "c");
        drawUnit(g, hero, w >> 1, y + 68, 0);
        lantern(g, x + box - 15, y + 2, 9);
      },
    },
    { h: rows(says), gap: 7, draw: (g, y) => write(g, says, w >> 1, y, INK, "center") },
    { h: rows(count), gap: LINE.body >> 1, draw: (g, y) => write(g, count, w >> 1, y, INK, "center") },
  ];
}
