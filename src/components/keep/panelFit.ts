// ============================================================================
// How the Collection's panels fit a window, in art pixels. A phone gets a unit's
// page in one column, the satchel edge to edge and one unit to a row; a wider
// window puts the page side by side, opens the satchel wider and lists the
// units two or three abreast.
// ============================================================================

import type { PageFit } from "./fit";
import { ALCOVE, SATCHEL } from "./panelSheets";

type View = Pick<PageFit, "view" | "rows">;

// --- a unit's Info ----------------------------------------------------------

/** Rows of the plate with its name, and columns of a page of the panel. */
export const PLATE_H = 28;
export const COL = ALCOVE.w;
/** Columns its words may take, leaving room for the bar. */
export const BODY = { x: 5, w: 168 };
/** A course of the alcove's wall, and the rows it takes over a unit `up` rows
 *  tall: only a boss too tall for it makes it any higher. */
export const COURSE = 8;
export const nicheFor = (up: number): number => ALCOVE.h + COURSE * Math.max(0, Math.ceil((up + 4 - ALCOVE.h) / COURSE));
const EDGE = 3;
/** The hinge between the two pages. */
const HINGE = 5;
/** A page never needs to be taller than the phone it was drawn for. */
const MOST = 414;
/** In two columns it stays at least this tall, so a slot's list has room. */
const LEAST = 288;

export interface InfoFit {
  two: boolean;
  /** The panel. */
  x: number;
  y: number;
  w: number;
  h: number;
  /** Where its left (or only) page starts, and the right one. */
  left: number;
  right: number;
  /** Rows of the scrolling part under the name, and the row it starts on. */
  body: { y: number; h: number };
  foot: number;
}
/** `about` and `skills` are the rows of its two halves, `foot` of its buttons,
 *  `niche` of its alcove. */
export function infoFit({ view, rows }: View, about: number, skills: number, foot: number, niche: number = ALCOVE.h): InfoFit {
  const two = view >= COL * 2 + HINGE + EDGE * 2 + 8;
  const w = COL * (two ? 2 : 1) + (two ? HINGE : 0) + EDGE * 2;
  const top = EDGE + niche + PLATE_H;
  const need = two ? Math.max(LEAST, top + about + foot + EDGE, skills + EDGE * 2) : MOST;
  const h = Math.min(need, rows - 8, two ? 340 : MOST);
  const y = (rows - h) >> 1;
  return { two, x: (view - w) >> 1, y, w, h, left: EDGE, right: EDGE + COL + HINGE, body: { y: top, h: h - top - foot - EDGE }, foot };
}

// --- the Bag ----------------------------------------------------------------

export const TILE = { w: 57, h: 99 };
const GAP = { x: 2, y: 3 };
/** Rows of the satchel above the tabs, the tabs, and the pocket at its foot. */
export const FLAP = 64;
const TILES_AT = 84;
const POCKET = 42;

/** A tab of the row: where it starts, from the row's own left edge, and how wide it is. */
interface TabFit {
  x: number;
  w: number;
}
export interface BagFit {
  x: number;
  y: number;
  w: number;
  h: number;
  /** The tabs: where the row starts, how wide the widest of the three for gear is and how
   *  wide the three are together, each of them, and the one for materials where there is
   *  one: a word if the row has room for four, else a small picture. */
  tabs: { x: number; w: number; three: number; at: (i: number) => TabFit; fourth: (TabFit & { word: boolean }) | null };
  tiles: { y: number; h: number; tall: number; at: (i: number) => { x: number; y: number } };
}
const TAB_GAP = 2;
/** The narrowest a tab may be for "Weapons 999", "Armor 999" and "Trinkets 999" each, and
 *  the widest the picture needs to be, when a phone's row has to take a fourth. */
export const SLOT_TABS = [56, 45, 56] as const;
const PICTURE_TAB = 19;
/** `n`: tiles on the open tab. `fourth`: whether there is a tab for materials. */
export function bagFit({ view, rows }: View, n: number, fourth = false): BagFit {
  const w = Math.min(view, 388);
  const h = Math.min(SATCHEL.h, rows - 22);
  const inner = w - 20;
  const per = Math.floor((inner + GAP.x) / (TILE.w + GAP.x));
  const x0 = (w - (per * (TILE.w + GAP.x) - GAP.x)) >> 1;
  return {
    x: (view - w) >> 1, y: rows - h, w, h,
    tabs: tabsFit(w, fourth),
    tiles: {
      y: TILES_AT, h: h - POCKET - TILES_AT, tall: Math.ceil(n / per) * (TILE.h + GAP.y) + 2,
      at: (i) => ({ x: x0 + (i % per) * (TILE.w + GAP.x), y: 1 + Math.floor(i / per) * (TILE.h + GAP.y) }),
    },
  };
}

function tabsFit(w: number, fourth: boolean): BagFit["tabs"] {
  const inner = w - 20;
  if (!fourth) {
    const tab = Math.floor((Math.min(inner, 300) - TAB_GAP * 2) / 3);
    return { x: (w - tab * 3 - TAB_GAP * 2) >> 1, w: tab, three: tab * 3 + TAB_GAP * 2, at: (i) => ({ x: i * (tab + TAB_GAP), w: tab }), fourth: null };
  }
  // Four words side by side, where each has room for a hundred of its kind.
  const tab = Math.floor((Math.min(inner, 400) - TAB_GAP * 3) / 4);
  if (tab >= Math.max(...SLOT_TABS)) {
    return {
      x: (w - tab * 4 - TAB_GAP * 3) >> 1, w: tab, three: tab * 3 + TAB_GAP * 2,
      at: (i) => ({ x: i * (tab + TAB_GAP), w: tab }), fourth: { x: 3 * (tab + TAB_GAP), w: tab, word: true },
    };
  }
  // A phone: each word as wide as it needs, and a small picture after them.
  const starts = SLOT_TABS.map((_, i) => SLOT_TABS.slice(0, i).reduce((x, t) => x + t + TAB_GAP, 0));
  const three = starts[2] + SLOT_TABS[2];
  const picture = Math.min(PICTURE_TAB, w - 16 - three - TAB_GAP);
  return {
    x: (w - three - TAB_GAP - picture) >> 1, w: Math.max(...SLOT_TABS), three,
    at: (i) => ({ x: starts[i], w: SLOT_TABS[i] }), fourth: { x: three + TAB_GAP, w: picture, word: false },
  };
}

// --- equipping from it ------------------------------------------------------

export interface EquipFit {
  /** Units to a row, and the columns all of it stands in. */
  per: number;
  x: number;
  w: number;
  /** One unit's row. */
  row: number;
}
export function equipFit({ view }: Pick<PageFit, "view">): EquipFit {
  const per = Math.max(1, Math.min(3, Math.floor(view / 200)));
  const w = Math.min(view, per * 250);
  return { per, x: (view - w) >> 1, w, row: Math.floor((w - 6 - (per - 1) * 3) / per) };
}
