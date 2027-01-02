// ============================================================================
// One open Compendium book on its canvas: how big it is in a window, the
// pictures it is made of (each painted when it is first needed), and what it
// looks like at any moment of its opening, its reading and its closing.
// ============================================================================

import type { BookDef } from "@/components/compendium/books";
import { textWidth } from "@/components/pixel/font";
import { rect, text } from "@/components/pixel/kit";
import type { Place } from "@/components/pixel/page";
import { boardEdge, foreEdge, frontCover, halfBoard, insideCover, parchment, ribbonTail, sheet, skinOf, spine, type Picture } from "./bookArt";
import type { PageArt, Room } from "./bookInk";
import { drawLeaf, type Leaf } from "./bookPages";
import { castShadows, CLOSING, drawDust, drawSheets, during, dust, OPENING, settle, shutBook, smooth, SPIN, swing, swingingCover, turningLeaf, TURN_MS, type Mote, type Sheet, type View } from "./bookStage";
import type { PageFit } from "./fit";

// --- its size ---------------------------------------------------------------------

/** Kept clear round the writing on a page. */
export const MARGIN = { spine: 7, edge: 6, top: 9, foot: 14 };
/** Leaves that show under the open page, and the cover's own edge. */
const UNDER = 2;
const RIM = 3;
/** Rows over the book for the cross, and under it for the arrows. */
const HEAD = 21;
const NAV = { gap: 4, h: 20 };
/** The spine of the shut book. */
const DEEP = 22;

export interface BookFit {
  page: Room;
  /** What can be written on. */
  room: Room;
  board: Room;
  /** The middle of the open book, and of the window, across. */
  cx: number;
  cy: number;
  /** Its first row, and the row its arrows start on. */
  top: number;
  nav: number;
}
export function bookFit({ view, rows }: PageFit): BookFit {
  const side = UNDER + RIM;
  const w = Math.min(165, Math.floor((view - 2) / 2) - side);
  const h = Math.min(w < 120 ? 264 : 276, rows - HEAD - NAV.gap - NAV.h - side - RIM - 5);
  const board = { w: w + side, h: h + side + RIM };
  const top = HEAD + 1 + ((rows - 2 - HEAD - board.h - NAV.gap - NAV.h) >> 1);
  return {
    page: { w, h }, board, top,
    room: { w: w - MARGIN.spine - MARGIN.edge, h: h - MARGIN.top - MARGIN.foot },
    cx: view >> 1, cy: top + (board.h >> 1), nav: top + board.h + NAV.gap,
  };
}
/** Where a page's writing starts on the canvas. */
export function pageAt({ cx, top, page }: BookFit, side: "left" | "right"): { x: number; y: number } {
  return { x: side === "left" ? cx - page.w + MARGIN.edge : cx + MARGIN.spine, y: top + RIM + MARGIN.top };
}

// --- its pictures -------------------------------------------------------------------

export interface BookArt {
  cover: Picture;
  inside: Picture;
  spine: Picture;
  fore: Picture;
  edge: Picture;
  left: Picture;
  right: Picture;
  blankRight: Picture;
  ribbon: Picture;
  /** Page `i`: even ones lie on the left. */
  page: (i: number) => Picture;
  /** The left half as it lies there, page and all. */
  half: (page: Picture | null) => Picture;
  /** Prints the pages after spread `idx`, so the next turn starts at once. */
  warm: (idx: number) => void;
  /** What the opening will need, and the moment to paint it: a piece at a time
   *  while the book rises, the pictures while its title page lies still. */
  ahead: { at: number; paint: () => void }[];
}

type Still = Omit<BookArt, "page" | "half" | "warm" | "ahead"> & { paper: (left: boolean, n: number) => Picture };
/** All but the writing: it stays when the pages are laid out or drawn again. */
export function bindBook(book: BookDef, { page, board }: BookFit, nine: HTMLImageElement | null = null): Still {
  const skin = skinOf(book);
  const seed = book.id.length * 13 + book.id.charCodeAt(1);
  const place = { ...page, top: RIM };
  const kept = new Map<string, Picture>();
  const once = (key: string, make: () => Picture): Picture => {
    let p = kept.get(key);
    if (!p) kept.set(key, (p = make()));
    return p;
  };
  const paper = (left: boolean, n: number) => once(`paper ${left} ${n % 3}`, () => parchment(page.w, page.h, left ? "right" : "left", seed + (n % 3) * 31 + (left ? 7 : 0)));
  return {
    get cover() { return once("cover", () => frontCover(book, skin, board.w, board.h, nine)); },
    get inside() { return once("inside", () => insideCover(skin, board.w, board.h, place)); },
    get spine() { return once("spine", () => spine(skin, DEEP, board.h)); },
    get fore() { return once("fore", () => foreEdge(DEEP - 6, page.h)); },
    get edge() { return once("edge", () => boardEdge(skin, board.h)); },
    get left() { return once("left", () => halfBoard(skin, board.w, board.h, place, UNDER, "left")); },
    get right() { return once("right", () => halfBoard(skin, board.w, board.h, place, UNDER, "right")); },
    get blankRight() { return paper(false, 1); },
    get ribbon() { return once("ribbon", ribbonTail); },
    paper,
  };
}

export function printBook(book: BookDef, still: Still, { page, room, board }: BookFit, leaves: readonly Leaf[], pictures: PageArt): BookArt {
  const kept = new Map<number, Picture>();
  const print = (i: number): Picture => {
    const done = kept.get(i);
    if (done) return done;
    const left = i % 2 === 0;
    const { c, g } = sheet(page.w, page.h);
    g.drawImage(still.paper(left, i >> 1), 0, 0);
    const leaf = leaves[i];
    if (leaf) {
      drawLeaf(g, leaf, room, left ? MARGIN.edge : MARGIN.spine, MARGIN.top, book.id, pictures);
      if (i > 1) {
        const n = String(i - 1);
        text(g, n, left ? MARGIN.edge + 2 : page.w - MARGIN.edge - 2 - textWidth(n, "narrow"), page.h - 11, "y", { face: "narrow" });
      }
    }
    // Whatever runs into the fold sinks in it too.
    [0.42, 0.24, 0.12].forEach((a, n) => {
      g.fillStyle = `rgba(16,8,6,${a})`;
      g.fillRect(left ? page.w - 1 - n : n, 0, 1, page.h);
    });
    kept.set(i, c);
    return c;
  };
  const halves = new Map<Picture | null, Picture>();
  const half = (p: Picture | null): Picture => {
    let c = halves.get(p);
    if (!c) {
      const s = sheet(board.w, board.h);
      s.g.drawImage(p ? still.left : still.inside, 0, 0);
      if (p) s.g.drawImage(p, board.w - page.w, RIM);
      halves.set(p, (c = s.c));
    }
    return c;
  };
  const parts = ["cover", "spine", "fore", "edge", "right", "blankRight", "inside", "left"] as const;
  return Object.assign(Object.create(still) as Still, {
    page: print, half,
    warm: (idx: number) => [2, 3].forEach((i) => idx * 2 + i < leaves.length && print(idx * 2 + i)),
    ahead: [
      ...parts.map((k) => ({ at: 0, paint: () => void still[k] })),
      ...[1, 0].map((i) => ({ at: 0, paint: () => void print(i) })), { at: 0, paint: () => void half(null) }, { at: 0, paint: () => void half(print(0)) },
      ...[2, 3].map((i) => ({ at: OPENING.fly[1][1], paint: () => void print(i) })),
    ],
  });
}

// --- its moments ----------------------------------------------------------------------

/** A leaf in the air: leaf `n` has page 2n + 1 on its front and 2n + 2 on its
 *  back. */
export interface Flight {
  n: number;
  dir: 1 | -1;
  t0: number;
}
interface Turning {
  front: Picture;
  back: Picture;
  t: number;
}
interface Scene {
  /** The left page; none while only the lining of the cover lies there. */
  left: Picture | null;
  right: Picture;
  turning: Turning[];
  /** How far the cover is open. */
  cover: number;
  gleam?: Sheet["gleam"];
}

/** The book with its cover open some way, in the middle of the window. */
function drawOpen(g: CanvasRenderingContext2D, art: BookArt, fit: BookFit, { left, right, turning, cover, gleam }: Scene): void {
  const { page, board, cy, top } = fit;
  // Shut, it is the cover that stands in the middle; open, the spine.
  const cx = Math.round(fit.cx - (board.w / 2) * (1 - cover));
  const up = cy - top;
  g.drawImage(art.ribbon, cx - 2, top + board.h - 3);
  g.drawImage(art.right, cx, top);
  g.drawImage(right, cx, top + RIM);
  const sheets: Sheet[] = [];
  if (cover < 1) sheets.push(...swingingCover({ outside: art.cover, inside: art.half(left), edge: art.edge, up }, board.w, cover, gleam));
  else g.drawImage(art.half(left), cx - board.w, top);
  turning.forEach(({ front, back, t }, i) => {
    // Those lying on each other keep their order: the last to go is the lowest
    // on the right and the highest on the left.
    sheets.push(turningLeaf({ front, back, up: up - RIM }, page.w, t, 0.4 + i * (t > 0.5 ? 0.02 : -0.02)));
  });
  if (!sheets.length) return;
  castShadows(g, sheets, cx, cx, cx + page.w, top + RIM, page.h);
  if (cover >= 1) castShadows(g, sheets, cx, cx - page.w, cx, top + RIM, page.h);
  drawSheets(g, sheets, { cx, cy, sx: 1, sy: 1 });
}

/** The shut book `p` of the way from its place on the shelf (0) to the middle
 *  of the window (1), turned a little on the way. */
function drawShut(g: CanvasRenderingContext2D, art: BookArt, fit: BookFit, shelf: Place | null, p: number, yaw: number, gleam?: Sheet["gleam"]): void {
  const { board, page, cx, cy, top } = fit;
  const from = shelf ?? { x: cx - board.w * 0.1, y: cy - board.h * 0.1, w: board.w * 0.2, h: board.h * 0.2 };
  const mix = (a: number, b: number) => a + (b - a) * p;
  const [sx, sy] = [mix(from.w / board.w, 1), mix(from.h / board.h, 1)];
  const view: View = { cx: mix(from.x + from.w / 2, cx) - (board.w / 2) * sx, cy: mix(from.y + from.h / 2, cy), sx, sy };
  const shut = { outside: art.cover, inside: art.inside, edge: art.edge, spine: art.spine, leaves: art.fore, up: cy - top, leavesUp: cy - top - RIM };
  drawSheets(g, shutBook(shut, board.w, page.w, yaw, gleam), view);
}

/** The gap it left on the shelf. */
function drawGap(g: CanvasRenderingContext2D, shelf: Place | null): void {
  if (!shelf) return;
  const [x, y] = [Math.round(shelf.x), Math.round(shelf.y)];
  rect(g, x, y, shelf.w, shelf.h, "K");
  rect(g, x, y, shelf.w, 1, "k");
}

const turnOf = (now: number, { dir, t0 }: Flight): number => {
  const t = during(now - t0, [0, TURN_MS]);
  return dir === 1 ? t : 1 - t;
};
/** Still in the air at `now`. */
export const airborne = (now: number) => (f: Flight): boolean => now - f.t0 < TURN_MS;

export const shaken = ({ cx, top, board }: BookFit): Mote[] => [
  ...dust(26, cx - board.w * 0.5, cx + board.w * 0.5, top + 6, top + board.h - 12, OPENING.cover[0] + 60, 3),
  ...dust(16, cx - board.w * 0.9, cx - 6, top + board.h * 0.3, top + board.h - 6, OPENING.cover[1] - 40, 11),
];

/** `ms` after the tap, until the title page starts to turn. */
export function drawOpening(g: CanvasRenderingContext2D, art: BookArt, fit: BookFit, shelf: Place | null, motes: Mote[], ms: number): void {
  drawGap(g, shelf);
  const shine = during(ms, OPENING.gleam);
  const gleam = shine > 0 && shine < 1 ? { at: -10 + shine * (fit.board.w + 20), k: 0.42 } : undefined;
  if (ms < OPENING.cover[0]) {
    const t = during(ms, OPENING.lift);
    drawShut(g, art, fit, shelf, settle(t), SPIN * Math.sin(Math.PI * smooth(t)) * (1 - t * 0.3), gleam);
  } else {
    const flying = OPENING.fly.map((span) => during(ms, span));
    drawOpen(g, art, fit, {
      left: flying.some((t) => t >= 1) ? art.page(0) : null,
      right: flying.some((t) => t <= 0) ? art.blankRight : art.page(1),
      turning: flying.filter((t) => t > 0 && t < 1).map((t) => ({ front: art.blankRight, back: art.page(0), t })),
      cover: swing(during(ms, OPENING.cover)), gleam,
    });
  }
  drawDust(g, motes, ms);
}

/** Open at spread `idx`, with any leaves still on their way there. */
export function drawReading(g: CanvasRenderingContext2D, art: BookArt, fit: BookFit, idx: number, flights: readonly Flight[], now: number, shelf: Place | null): void {
  drawGap(g, shelf);
  const air = flights.filter(airborne(now));
  const [first, last] = [air[0], air[air.length - 1]];
  // Under the leaves: the page they left on one side, the one they uncover on the other.
  const left = !first ? idx : first.dir === 1 ? first.n : last.n;
  const right = !first ? idx : first.dir === 1 ? last.n + 1 : first.n + 1;
  const turning = air.map((f) => ({ front: art.page(f.n * 2 + 1), back: art.page(f.n * 2 + 2), t: turnOf(now, f) }));
  if (first?.dir === -1) turning.reverse();
  drawOpen(g, art, fit, { left: art.page(left * 2), right: art.page(right * 2 + 1), turning, cover: 1 });
}

/** How far it had come when it was told to close. */
export interface Halfway {
  cover: number;
  lift: number;
  /** The spread it was open at; -1 for none yet. */
  idx: number;
}
export function drawClosing(g: CanvasRenderingContext2D, art: BookArt, fit: BookFit, shelf: Place | null, { cover, lift, idx }: Halfway, ms: number): void {
  const t = during(ms, CLOSING.drop);
  if (t < 1) drawGap(g, shelf);
  const shut = during(ms, CLOSING.cover);
  if (cover > 0 && shut < 1) {
    drawOpen(g, art, fit, { left: idx < 0 ? null : art.page(idx * 2), right: art.page(Math.max(idx, 0) * 2 + 1), turning: [], cover: cover * (1 - swing(shut)) });
  } else if (t < 1) drawShut(g, art, fit, shelf, lift * (1 - smooth(t)), SPIN * 0.8 * Math.sin(Math.PI * t));
}
