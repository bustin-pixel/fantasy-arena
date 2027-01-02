// ============================================================================
// How the War Table and the Profile fit a window, in art pixels: one panel with
// its picture on top on a phone, two pages side by side in a wider window. The
// words that must fit in them are measured here too.
// ============================================================================

import { BRANCHES, RESPEC_GOLD, SPELL_UNLOCK_POINTS, SPELLS, type SpellId } from "@/meta/commander";
import { textWidth, wrapText } from "@/components/pixel/kit";
import { cardName } from "@/components/shop/goods";
import { sidestep, type PageFit } from "./fit";
import { LINE } from "./panelArt";
import { chipWidth } from "./ui";

/** Columns of a page: what a picture 195 wide shows of itself inside a frame. */
export const PAGE = 181;
const EDGE = 3;
export const FOOT_H = 24;
/** The right-hand page of a wide window, at least and at most. */
const RIGHT = { least: 195, most: 252 };

export interface PairFit {
  two: boolean;
  x: number;
  y: number;
  w: number;
  h: number;
  /** Rows of the picture on show. */
  pic: number;
  /** Where the part under the picture starts, on the left (or only) page. */
  under: number;
  /** The right-hand page; on a phone the same as the left. */
  right: { x: number; w: number };
  foot: number;
}
/** `need` is what one page would like to be tall, `pic` the picture's rows (and
 *  the fewest it may shrink to), `two` the rows of the wide panel. */
export function pairFit({ view, rows }: Pick<PageFit, "view" | "rows">, need: number, pic: [most: number, least: number], wide: { h: number; pic: number }): PairFit {
  const two = view >= PAGE + RIGHT.least + 3 + EDGE * 2 + 4;
  const rw = Math.min(RIGHT.most, view - PAGE - 3 - EDGE * 2 - 4);
  const w = two ? PAGE + 3 + rw + EDGE * 2 : PAGE + EDGE * 2;
  const h = Math.min(rows - 6, two ? wide.h : need);
  // A short phone gives up some of the picture before it gives up rows to read.
  const shown = two ? wide.pic : Math.max(pic[1], pic[0] - Math.max(0, need - h));
  return {
    two, x: (view - w) >> 1, y: (rows - h) >> 1, w, h, pic: shown, under: EDGE + shown,
    right: two ? { x: EDGE + PAGE + 3, w: rw } : { x: EDGE, w: PAGE }, foot: h - EDGE - FOOT_H,
  };
}
export const EDGES = EDGE;

// --- the War Table ----------------------------------------------------------

export const TABLE_PIC: [most: number, least: number] = [72, 24];
export const PLATE_H = 40;
export const NODE_H = 24;
/** Rows of the three branches: a banner and six talents. */
export const BRANCH_TOP = 24;
export const BRANCHES_H = BRANCH_TOP + 6 * (NODE_H + 2);
export const branchWidth = (w: number) => Math.floor((w - 6) / 3);

/** A talent's name inside its plate, in the narrow letters. */
export function talentName(name: string, w: number): string[] {
  const room = w - 5;
  return textWidth(name, "narrow") <= room ? [name] : cardName(name, room).lines;
}

/** What a talent says of itself, the Commander's or the smith's. */
export interface TalentWords {
  name: string;
  description: string;
  maxRanks: number;
  keystone?: boolean;
}
/** What the picked talent offers: a button, or what stands in its way. */
export interface Offer {
  ranks: number;
  /** Set while its row is still out of reach. */
  gate: string | null;
  buyable: boolean;
  label: string;
}

export interface DetailPlan {
  ranks: string;
  /** The KEYSTONE tag beside its name, or on a row over it. */
  tag: "none" | "beside" | "over";
  name: number;
  text: string[];
  textAt: number;
  gate: string[];
  /** The button, if nothing stands in the way. */
  button: number | null;
  h: number;
}
export function detailPlan(t: TalentWords, offer: Offer, w: number): DetailPlan {
  const max = w - 14;
  const ranks = `${offer.ranks}/${t.maxRanks}`;
  const said = textWidth(t.name) + 6 + textWidth(ranks);
  const tag = !t.keystone ? "none" : said + 6 + textWidth("KEYSTONE", "narrow") + 6 <= max ? "beside" : "over";
  const name = tag === "over" ? 17 : 5;
  const text = wrapText(t.description, max);
  const textAt = name + 11;
  let y = textAt + text.length * LINE;
  const gate = offer.gate ? wrapText(offer.gate, max) : [];
  const button = offer.gate ? null : y + 1;
  y += offer.gate ? 2 + gate.length * LINE + 3 : 21;
  return { ranks, tag, name, text, textAt, gate, button, h: y };
}

export const NO_SPELL = `Invest ${SPELL_UNLOCK_POINTS} points in a branch to unlock its battle spell.`;
export interface SpellPlan {
  chips: { id: SpellId; x: number; y: number; w: number }[];
  none: string[];
  h: number;
}
export function spellPlan(open: readonly SpellId[], w: number, without = NO_SPELL): SpellPlan {
  if (!open.length) {
    const none = wrapText(without, w);
    return { chips: [], none, h: 11 + none.length * LINE + 2 };
  }
  let [x, y] = [0, 11];
  const chips = open.map((id) => {
    const cw = chipWidth(SPELLS[id].name);
    if (x > 0 && x + cw > w) [x, y] = [0, y + 16];
    const spot = { id, x, y, w: cw };
    x += cw + 4;
    return spot;
  });
  return { chips, none: [], h: y + 15 };
}

export const RESPEC = "RESPEC";
export const RESPEC_COINS = String(RESPEC_GOLD);
export const RESPEC_SURE = "CONFIRM RESPEC?";
/** As wide as the longer of the two things it says. */
export const RESPEC_W = Math.max(textWidth(RESPEC, "bold") + 16 + textWidth(RESPEC_COINS, "bold"), textWidth(RESPEC_SURE, "bold")) + 8;
export const branchLabel = (id: keyof typeof BRANCHES, w: number): { s: string; face: "body" | "narrow" } => {
  const s = BRANCHES[id].label;
  return { s, face: textWidth(s) > w - 16 ? "narrow" : "body" };
};

// --- the Profile ------------------------------------------------------------

/** The portrait's wall; a short phone loses a few rows of bricks over it. */
export const FRAME_PIC: [most: number, least: number] = [132, 118];
/** Where the unit's feet go: from the page's left, and up from the picture's foot. */
export const STAND = { x: 90, up: 48 };
/** The dusk behind it: from the page's left and the picture's first row. */
export const OPENING = { x: 61, y: 20, w: 60, h: 66 };
/** Where `up` tall, reaching this far to its sides, it stands wholly in it: a
 *  giant a little lower, a long staff a little aside. */
export const standAt = (up: number, sides: readonly [left: number, right: number]) => ({ x: STAND.x + sidestep(OPENING.w, sides), up: STAND.up - Math.max(0, up - 62) });
/** The plate under the frame starts this many rows above the picture's foot. */
export const NAMED = 32;

export interface TitlePlan {
  chips: { id: string | null; s: string; x: number; y: number; w: number }[];
  none: string[];
  h: number;
}
/** "None" and every title earned, as many to a row as fit. */
export function titlePlan(earned: readonly { id: string; label: string }[], none: string, w: number): TitlePlan {
  if (!earned.length) {
    const L = wrapText(none, w);
    return { chips: [], none: L, h: L.length * LINE };
  }
  let [x, y] = [0, 0];
  const chips = [{ id: null as string | null, s: "None" }, ...earned.map(({ id, label }) => ({ id, s: label }))].map((c) => {
    const cw = chipWidth(c.s);
    if (x > 0 && x + cw > w) [x, y] = [0, y + 16];
    const spot = { ...c, x, y, w: cw };
    x += cw + 3;
    return spot;
  });
  return { chips, none: [], h: y + 13 };
}

export const ICON = { w: 31, h: 32, step: { x: 34, y: 35 } };
export function iconGrid(n: number, w: number): { per: number; at: (i: number) => { x: number; y: number }; h: number } {
  const per = Math.max(1, Math.floor((w + 3) / ICON.step.x));
  const x0 = (w - per * ICON.step.x + 3) >> 1;
  return { per, at: (i) => ({ x: x0 + (i % per) * ICON.step.x, y: Math.floor(i / per) * ICON.step.y }), h: Math.ceil(n / per) * ICON.step.y };
}
