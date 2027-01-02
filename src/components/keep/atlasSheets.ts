// Written by tools/blender-sprites/keep/export_atlas.cjs with the pictures it packs.

/** Columns of a _wide picture left of the 195 a phone shows. */
export const LEFT = 172;
/** The map of all nine: `up` rows of country above the 396 that the places
 *  are spread over (WORLD_POINTS), and as much below as it takes. */
export const WORLD = { rows: 652, up: 182, h: 396 } as const;
/** Each dungeon close up: its lair's row on the path and its first floor's. */
export const LANDS: Record<string, { rows: number; top: number; foot: number }> = {
  depths: { rows: 564, top: 72, foot: 172 },
  bonefields: { rows: 564, top: 68, foot: 180 },
  wilds: { rows: 564, top: 68, foot: 172 },
  overgrowth: { rows: 564, top: 74, foot: 172 },
  sealed_vault: { rows: 564, top: 74, foot: 172 },
  deep_forge: { rows: 564, top: 76, foot: 174 },
  eclipse_spire: { rows: 564, top: 92, foot: 176 },
  fallen_cathedral: { rows: 564, top: 74, foot: 172 },
  rogues_den: { rows: 564, top: 74, foot: 172 },
  rift: { rows: 564, top: 104, foot: 182 },
};
/** The Burning Rift on that map: one picture's size and where it lies, on the
 *  places' own columns and rows. Whole, then tearing open; from picture up the
 *  demon castle rises in it; from picture steps it stands, its fire in six. */
export const TORN = { x: -20, y: -140, w: 134, h: 120, up: 4, steps: 11, fires: 6 } as const;
/** The notice board, narrow and wide; the War Table; the gilt frame; the wheels
 *  behind the Settings, narrow and wide. */
export const BOARD = { narrow: { w: 195, h: 620 }, wide: { w: 540, h: 500 } } as const;
export const TABLE = { w: 195, h: 88 } as const;
export const FRAME = { w: 195, h: 132 } as const;
export const WORKS = { narrow: { w: 195, h: 74 }, wide: { w: 500, h: 74 } } as const;
