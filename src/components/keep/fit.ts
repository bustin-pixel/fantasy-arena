// ============================================================================
// How the Black Keep's three tabs fit a window, in art pixels. The tab bar and
// the three pages share one pixel size. A phone shows the middle 195 columns
// of each room; any other window shows more of the same rooms, more cards to a
// row and more books to a shelf, edge to edge.
// ============================================================================

import { MAX_DECK } from "@/utils/constants";
import type { RoomName } from "./sheets";

/** The part of every room that all windows show, and a phone's whole width. */
export const W = 195;
/** Rows of the tab bar. */
export const TABS = 30;

/** Up to this width an upright window is a phone: the middle fills it exactly. */
const PHONE = 440;
/** Fewer rows than this and Home's plate would run into the name stone. */
const PHONE_ROWS = 305;
/** Bigger windows show about this many rows, lying down or standing up. */
const ROWS_WIDE = 292;
const ROWS_TALL = 380;
/** Below this many screen pixels to one of ours, filling the window matters
 *  more than every pixel being the same size. */
const K_WHOLE = 1.6;

/** Screen (CSS) pixels to one art pixel. */
export function fitKeep(width: number, height: number, dpr: number): { k: number } {
  if (width <= PHONE && height > width) return { k: Math.min(width / W, height / PHONE_ROWS) };
  const rows = height > width * 1.1 ? ROWS_TALL : ROWS_WIDE;
  const steps = (size: number, n: number) => Math.floor((size / n) * dpr + 1e-6);
  const whole = Math.min(steps(width, W), steps(height, rows)) / dpr;
  return { k: whole >= K_WHOLE ? whole : Math.max(0.5, Math.min(width / W, height / rows)) };
}

/** The whole shell: its pixel size, and the tab bar's columns. */
export function fitShell(width: number, height: number, dpr: number): { k: number; cols: number; view: number } {
  const { k } = fitKeep(width, height, dpr);
  const { cols, view } = fitPage(k, width, height);
  return { k, cols, view };
}

export interface PageFit {
  /** Columns painted (the last may run off the edge), and wholly visible. */
  cols: number;
  view: number;
  /** The same for rows. */
  tall: number;
  rows: number;
  /** Column where the middle of the room starts. */
  mid: number;
}
export function fitPage(k: number, width: number, height: number): PageFit {
  const cols = Math.ceil(width / k - 0.01);
  return {
    cols,
    view: Math.floor(width / k + 0.01),
    tall: Math.ceil(height / k - 0.01),
    rows: Math.floor(height / k + 0.01),
    mid: Math.floor((cols - W) / 2),
  };
}

// --- Home -------------------------------------------------------------------

/** Home stands on the tab bar: this row of its picture touches it. */
export const HOME_FOOT = 392;

// --- Collection -------------------------------------------------------------

/** Rows of the armoury above the pedestals that nothing needs. */
export const HALL_TOP = 13;
/** The pedestals, the warband plate and the filters. */
export const STAGE = 175;
/** Middle of the i-th pedestal in the 195 columns, and the row where the plate under them starts. */
export const PED = (i: number): number => 26 + i * 48;
export const PLATE = 141;
/** None of the pedestals: whoever is carried off them and let go leaves the warband. */
export const OFF = "off";
/** Where a unit in the hand would go from (x, y) of the stage: a pedestal, `OFF` them
 *  all, or back to where it was (null). `from`: the pedestal it was taken from, -1 for
 *  a card; `count`: how many are in the warband. */
export function placeUnder(x: number, y: number, from: number, count: number): number | typeof OFF | null {
  const i = Math.max(0, Math.min(MAX_DECK - 1, Math.round((x - PED(0)) / (PED(1) - PED(0)))));
  if (y > PLATE || Math.abs(x - PED(i)) > 30) return from < 0 ? null : OFF;
  if (y < 12 || i === from) return null;
  // They stand in a row from the left: a newcomer takes the next free place.
  if (i >= count) return from < 0 ? count : null;
  return i;
}
/** Tall enough for the Orc's axe and the feather of a Legendary Archer: everyone stands wholly inside their card. */
export const CARD = { w: 61, h: 85 };
const PITCH = { x: 64, y: 89 };
/** Rows of a card under its unit's feet: the name strip and the frame. */
export const CARD_FOOT = 14;
/** Columns a unit stands off the middle of a card `w` wide, so that a long
 *  staff on one side of it (`left` and `right` of its feet) stays inside. */
export function sidestep(w: number, [left, right]: readonly [left: number, right: number]): number {
  const room = (w >> 1) - 3;
  return Math.max(0, left - room) - Math.max(0, right - room);
}
/** Where a unit stands whose place is at `x` of a screen `view` wide: there, or as far in as its
 *  long blade needs to stay on the screen, with the line of light round it. */
export function inView(x: number, view: number, [left, right]: readonly [left: number, right: number]): number {
  return Math.max(Math.min(x, view - 3 - right), left + 2);
}
/** Room above the first row for a chosen card to grow, and under the last for
 *  its Info / Use bar and a notice. */
const CARDS_TOP = 7;
const CARDS_FOOT = 34;
/** The pedestals stay put while a row and a half of cards shows under them. */
const LEFT_FOR_CARDS = 125;

export interface ArmouryLayout {
  /** The pedestals stay put while the cards scroll. */
  pinned: boolean;
  /** Cards to a row, and where the i-th stands under the stage. */
  per: number;
  at: (i: number) => { x: number; y: number };
  /** Rows under the stage. */
  under: number;
}
export function armouryLayout({ view, rows }: PageFit, cards: number): ArmouryLayout {
  const per = Math.max(1, Math.min(10, Math.floor((view - 6 + 3) / PITCH.x)));
  const x0 = (view - (per * PITCH.x - 3)) >> 1;
  const lines = Math.ceil(cards / per);
  return {
    pinned: rows - STAGE >= LEFT_FOR_CARDS,
    per,
    at: (i) => ({ x: x0 + (i % per) * PITCH.x, y: CARDS_TOP + Math.floor(i / per) * PITCH.y }),
    under: Math.max(rows - STAGE, CARDS_TOP + lines * PITCH.y + CARDS_FOOT),
  };
}

// --- Compendium -------------------------------------------------------------

/** Rows of the Archivist's desk picture. */
const DESK = 209;
/** What a phone trims off its top, and the most any window does. */
const DESK_CROP = 14;
const DESK_CROP_MOST = 30;
/** One shelf of tomes with their names; he stays put while that much shows. */
const SHELF = 82;
const LEFT_FOR_TOMES = 80;

export interface LibraryLayout {
  /** The desk picture's first row on show, and how many rows that leaves. */
  crop: number;
  desk: number;
  pinned: boolean;
  vault: Extract<RoomName, `vault${number}`>;
  /** Rows of vault under the desk. */
  under: number;
}
export function libraryLayout({ view, rows }: PageFit): LibraryLayout {
  const lack = DESK + SHELF + 14 - rows;
  const spare = Math.max(0, rows - HOME_FOOT);
  const crop = Math.max(Math.max(0, DESK_CROP - spare), Math.min(DESK_CROP_MOST, lack));
  const desk = DESK - crop;
  // Nine to a shelf, five and four, or three rows of three.
  const [vault, shelves] = view >= 585 ? (["vault9", 1] as const) : view >= 325 ? (["vault5", 2] as const) : (["vault3", 3] as const);
  return { crop, desk, pinned: rows - desk >= LEFT_FOR_TOMES, vault, under: Math.max(rows - desk, shelves * SHELF + 16) };
}
