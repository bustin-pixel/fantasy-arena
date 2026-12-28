// ============================================================================
// The Counter's layout, in art pixels. A phone shows the middle 195 columns at
// 2 screen pixels to the art pixel, 422 rows tall. Any other window shows more
// of the same room instead of bars at its sides, and the shelf spreads out:
// two cards to a row in a tall window, four in a wide one.
//
// A window too short for the page loses some shelf above Grubbins and some
// counter below him before anything has to scroll; a taller one gets a little
// more air, then more wall above him. When it does scroll, he and the shelf's
// heading stay put and the goods go under them, unless that leaves too few.
//
// The XP Stones (2026-12-28) stand between the shelf and the vault. The room and
// the shelf are where they were without them, and as large: the vault moved down.
// ============================================================================

/** The part of the room every window shows, and a phone's whole width. */
export const W = 195;
/** Rows of the room on show with nothing cropped or added. */
export const ROOM = 168;
/** Height of the page but for the XP Stones: two cards to a row, and four. */
export const FULL = 422;
export const FULL_WIDE = 331;
/** Rows the XP Stones take, heading and all: upright cards, and lying ones. */
export const STONES = 95;
export const STONES_WIDE = 75;
/** Rows of the room that can go: above his head, and the counter's front. */
const CROP_TOP = 22;
const CROP_FOOT = 22;
/** The built-out room (wide.png): columns added each side, rows added above. */
export const WING = 270;
export const UP = 60;

/** Up to this width it is a phone: the middle fills it exactly. */
const PHONE = 440;
/** The least four cards to a row can do with, and the widest each page gets. */
const WIDE_MIN = 386;
const WIDE_MAX = 480;
const TALL_MAX = 300;
/** Under the shelf's heading there must be this much left for the goods to keep it still. */
const LEFT_FOR_GOODS = 92;
/** Smallest readable size of an art pixel, in screen pixels. */
const K_MIN = 1.6;

export interface Fit {
  /** Screen (CSS) pixels to one art pixel. */
  k: number;
  /** Art columns painted (the last may run off the edge), and wholly visible. */
  cols: number;
  view: number;
  /** Art rows that fit in the window. */
  rows: number;
  /** Four cards to a row. */
  wide: boolean;
}
/** Phones fill their width. Bigger windows keep the art on whole device pixels,
 *  as large as fits without scrolling, in whichever page comes out larger. */
export function fitScreen(width: number, height: number, dpr: number): Fit {
  let k = width / W;
  let wide = false;
  if (width > PHONE) {
    const largest = (cols: number, rows: number) => {
      const across = Math.floor((width / cols) * dpr + 1e-6);
      const down = Math.floor((height / rows) * dpr + 1e-6);
      return Math.min(across, Math.max(down, Math.ceil(K_MIN * dpr))) / dpr;
    };
    const kTall = largest(W, FULL - CROP_TOP - CROP_FOOT);
    const kWide = largest(WIDE_MIN, FULL_WIDE - CROP_TOP - CROP_FOOT);
    wide = kWide >= K_MIN && kWide >= kTall;
    k = wide ? kWide : kTall;
  }
  return {
    k,
    cols: Math.ceil(width / k - 0.01),
    view: Math.floor(width / k + 0.01),
    rows: Math.floor(height / k + 0.01),
    wide,
  };
}

export interface CounterLayout {
  /** First row of the room on show: above 0 it is cropped, below 0 it is built
   *  out upwards. */
  top: number;
  /** Rows of room on show, so also the row the trim starts on. */
  scene: number;
  /** Column where the middle of the room starts. */
  mid: number;
  /** The shelf and the vault: first column and width. */
  uiX: number;
  ui: number;
  /** Rows of the shelf's heading and cards, the stones', the vault's heading and packs. */
  shelfHead: number;
  cards: number;
  stoneHead: number;
  stones: number;
  vaultHead: number;
  packs: number;
  /** The page's height. More than `rows` means it scrolls. */
  height: number;
  /** Everything above the cards stays put while the rest scrolls. */
  pinned: boolean;
}
export function counterLayout({ cols, view, rows, wide }: Fit): CounterLayout {
  const full = wide ? FULL_WIDE : FULL;
  const lack = Math.max(0, Math.min(CROP_TOP + CROP_FOOT, full - rows));
  const cropTop = Math.min(CROP_TOP, Math.ceil(lack / 2));

  const more = wide ? STONES_WIDE : STONES;
  const spare = Math.max(0, rows - full - more);
  let airShelf = Math.min(4, Math.floor(spare / 3));
  let airVault = Math.min(6, Math.floor(spare / 3));
  const left = spare - airShelf - airVault - 4;
  const up = left < 8 ? 0 : Math.min(UP, left);
  const rest = Math.floor(Math.max(0, left - up) / 3);
  airShelf += rest;
  airVault += rest;

  const scene = ROOM - lack + up;
  const shelf = scene - ROOM + airShelf;
  const vault = shelf + airVault - (wide ? 46 : 0);
  const ui = Math.min(view, wide ? WIDE_MAX : TALL_MAX);
  const cards = 214 + shelf;
  return {
    top: cropTop - up,
    scene,
    mid: Math.floor((cols - W) / 2),
    uiX: Math.floor((view - ui) / 2),
    ui,
    shelfHead: 178 + shelf,
    cards,
    stoneHead: 306 + vault,
    stones: 331 + vault,
    vaultHead: 306 + vault + more,
    packs: 331 + vault + more,
    height: Math.max(rows, full + more + shelf + airVault),
    pinned: rows - cards >= LEFT_FOR_GOODS,
  };
}

/** `n` plates side by side across `inner` columns: their width, and where each
 *  starts. They stand 3 apart, or `least` when that would squeeze them. */
export function spread(n: number, inner: number, least: number, min: number): { w: number; at: (i: number) => number } {
  const width = (gap: number) => Math.floor((inner - gap * (n - 1)) / n);
  const w = width(3) >= min ? width(3) : width(least);
  return { w, at: (i) => Math.floor((i * (inner - w)) / (n - 1)) };
}
