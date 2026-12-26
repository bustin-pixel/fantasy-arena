// Written by tools/blender-sprites/keep/export_panels.cjs with the pictures it packs.

import type { Patch } from "./sheets";

/** The niche behind a unit's Info. */
export const ALCOVE = { w: 181, h: 112 } as const;
/** Its two torches: three other pictures of each on alcove_fx.png, `step` rows
 *  apart. */
export const TORCHES: { step: number; flames: readonly Patch[] } = {
  step: 16,
  flames: [[40, 33, 11, 16, 0], [128, 33, 12, 16, 11]],
};
/** The open satchel, on nothing. */
export const SATCHEL = { w: 195, h: 344 } as const;
