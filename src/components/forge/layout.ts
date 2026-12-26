// ============================================================================
// The Smithy's layout, in art pixels. A phone shows the middle 195 columns of
// the forge with the racks under it; any other window shows more of the same
// room, and more pieces to a row. With enough width the weapons, armor and
// trinkets stand side by side.
//
// The forge and the two services stay put while the racks scroll. A window too short for both loses
// some wall above the smith and some floor before him, and in the shortest ones
// the forge scrolls away with the rest.
// ============================================================================

import type { ItemSlot } from "@/types";

/** The part of the room every window shows, and a phone's whole width. */
export const W = 195;
/** Rows of the room on show with nothing cropped or added. */
export const ROOM = 178;
/** The built-out room (wide.png): columns added each side, rows added above. */
export const WING = 270;
export const UP = 60;
/** The iron rail under the forge. */
export const RAIL = 6;
/** A phone's rows. */
const FULL = 422;
/** Rows that can go: wall above him, and floor in front of the anvil. */
const CROP_TOP = 20;
const CROP_FOOT = 12;

/** Up to this width it is a phone: the middle fills it exactly. */
const PHONE = 440;
/** Bigger windows are scaled to show about this many rows. */
const ROWS = 300;
/** Smallest readable size of an art pixel, in screen pixels. */
const K_MIN = 1.6;
/** Under the services there must be this much left for the racks to keep it all still. */
const LEFT_FOR_RACKS = 96;

/** A piece's alcove (the first row is headroom for a legendary's crest), and
 *  from one row of them to the next. */
export const CELL = { w: 36, h: 40 };
export const CELL_ROW = 41;
const PITCH = 37.7;
/** Racks stand side by side from this width on. */
const BESIDE = 380;

export interface Fit {
  /** Screen (CSS) pixels to one art pixel. */
  k: number;
  /** Art columns painted (the last may run off the edge), and wholly visible. */
  cols: number;
  view: number;
  /** Art rows that fit in the window. */
  rows: number;
}
export function fitForge(width: number, height: number, dpr: number): Fit {
  let k = width / W;
  if (width > PHONE) {
    // Whole device pixels, as large as leaves the racks some room.
    const across = Math.floor((width / W) * dpr + 1e-6);
    const down = Math.floor((height / ROWS) * dpr + 1e-6);
    k = Math.min(across, Math.max(down, Math.ceil(K_MIN * dpr))) / dpr;
  }
  return {
    k,
    cols: Math.ceil(width / k - 0.01),
    view: Math.floor(width / k + 0.01),
    rows: Math.floor(height / k + 0.01),
  };
}

export interface Rack {
  slot: ItemSlot;
  x: number;
  /** From the foot of the services' strip. */
  y: number;
  w: number;
  h: number;
  /** Alcoves to a row, and where the i-th stands in the rack. */
  per: number;
  at: (i: number) => { x: number; y: number };
}
export interface ForgeLayout {
  /** First row of the room on show: above 0 it is cropped, below 0 it is built
   *  out upwards. */
  top: number;
  /** Rows of room on show, so also the row the rail starts on. */
  scene: number;
  /** The forge and the services stay put while the racks scroll. */
  pinned: boolean;
  /** Column where the middle of the room starts. */
  mid: number;
  /** The two services: first column of each and its width. */
  all: { x: number; w: number };
  commission: { x: number; w: number };
  racks: Rack[];
  /** Where the words go when there are no racks: first column and width. */
  words: { x: number; w: number };
  /** Rows under the services; with what is above, more than `rows` means it scrolls. */
  under: number;
}
/** The strip under the rail for the two services, and where on it they start. */
export const STRIP = 31;
export const SERVICES = 3;
/** From the foot of the strip to the first rack. */
export const RACKS = 2;
export const RACK_HEAD = 10;

export function forgeLayout({ cols, view, rows }: Fit, stacks: Record<ItemSlot, number>): ForgeLayout {
  const lack = Math.max(0, Math.min(CROP_TOP + CROP_FOOT, ROOM + RAIL + STRIP + RACKS + LEFT_FOR_RACKS - rows));
  const cropTop = Math.min(CROP_TOP, Math.ceil(lack * 0.6));
  const up = Math.min(UP, Math.max(0, Math.floor((rows - FULL) / 2)));
  const scene = ROOM - lack + up;

  // The services sit together in the middle, as wide as on a phone or a bit more.
  const both = Math.min(view - 8, 226);
  const allW = Math.round((both - 3) * 0.549);
  const left = (view - both) >> 1;

  const slots = (Object.keys(stacks) as ItemSlot[]).filter((s) => stacks[s] > 0);
  const beside = view >= BESIDE && slots.length > 1;
  const racks: Rack[] = [];
  const GAP = 10;
  const n = beside ? slots.length : 1;
  const most = beside ? (n === 3 ? 5 : 7) : view >= BESIDE ? 12 : 8;
  const room = Math.floor((view - 8 - GAP * (n - 1)) / n);
  const per = Math.max(1, Math.min(most, Math.floor((room - CELL.w) / PITCH + 1e-6) + 1));
  // On a phone the alcoves run margin to margin; elsewhere they stand together.
  const pitch = view === W ? (room - CELL.w) / (per - 1) : PITCH;
  const w = Math.floor((per - 1) * pitch) + CELL.w;
  const x0 = (view - (w * n + GAP * (n - 1))) >> 1;
  let y = RACKS;
  slots.forEach((slot, i) => {
    const lines = Math.ceil(stacks[slot] / per);
    const h = RACK_HEAD + lines * CELL_ROW;
    racks.push({
      slot, x: beside ? x0 + i * (w + GAP) : x0, y: beside ? RACKS : y, w, h, per,
      at: (k) => ({ x: Math.floor((k % per) * pitch), y: RACK_HEAD - 1 + Math.floor(k / per) * CELL_ROW }),
    });
    y += h + 2;
  });
  const foot = racks.reduce((m, r) => Math.max(m, r.y + r.h), RACKS + 60) + 6;

  return {
    top: cropTop - up,
    scene,
    pinned: rows - scene - RAIL - STRIP >= LEFT_FOR_RACKS + RACKS - 6,
    mid: Math.floor((cols - W) / 2),
    all: { x: left, w: allW },
    commission: { x: left + allW + 3, w: both - 3 - allW },
    racks,
    words: { x: (view - Math.min(view - 10, 260)) >> 1, w: Math.min(view - 10, 260) },
    under: Math.max(rows - scene - RAIL - STRIP, foot),
  };
}
