// Written by tools/blender-sprites/keep/export.cjs with the pictures it packs.
// Columns count from the left of the middle 195 (the part every window shows),
// so what stands to its left is negative; rows count from the picture's top.

/** x, y, width, height, and where it starts on its strip. */
export type Patch = readonly [x: number, y: number, w: number, h: number, at: number];
export interface Room {
  rows: number;
  /** Rows of the picture above the top of the approved phone picture. */
  up: number;
  /** Three other pictures of each flame on <room>_fx.png, `step` rows apart. */
  step: number;
  flames: readonly Patch[];
}
export interface Tome {
  box: readonly [x0: number, y0: number, x1: number, y1: number];
  /** The same tome unchained, on <vault>_open.png. */
  open: Patch;
}

/** Columns of a room's picture left of the middle 195: the small file a phone
 *  gets, and the whole of it. */
export const SIDE = 30;
export const WING = 270;

export const ROOMS = {
  home: {
    rows: 502, up: 110, step: 20,
    flames: [
      [-151, 322, 13, 17, 0], [-112, 425, 19, 20, 13], [-95, 322, 13, 17, 32], [43, 414, 6, 7, 45], [44, 300, 14, 18, 51],
      [55, 411, 8, 9, 65], [136, 300, 14, 18, 73], [158, 404, 25, 13, 87], [238, 419, 19, 19, 112], [275, 309, 13, 17, 131],
      [292, 419, 23, 7, 144], [335, 309, 13, 17, 167],
    ],
  },
  hall: {
    rows: 502, up: 0, step: 15,
    flames: [
      [-258, 98, 6, 7, 0], [-250, 43, 11, 15, 6], [-154, 43, 11, 15, 17], [-58, 43, 11, 15, 28], [44, 43, 11, 15, 39],
      [140, 43, 11, 15, 50], [197, 109, 3, 8, 61], [197, 121, 3, 3, 64], [242, 43, 11, 15, 67], [338, 43, 11, 15, 78],
      [378, 98, 6, 7, 89], [434, 43, 11, 15, 95],
    ],
  },
  desk: {
    rows: 209, up: 0, step: 22,
    flames: [
      [-203, 108, 6, 6, 0], [-196, 114, 6, 6, 6], [-162, 175, 5, 7, 12], [-129, 111, 6, 7, 17], [-116, 17, 1, 12, 23],
      [-116, 33, 1, 21, 24], [-116, 57, 1, 21, 25], [-116, 82, 1, 21, 26], [-64, 175, 5, 7, 27], [-57, 109, 12, 12, 32],
      [9, 117, 6, 6, 44], [15, 104, 6, 6, 50], [22, 114, 6, 6, 56], [46, 175, 6, 7, 62], [56, 17, 1, 12, 68],
      [56, 33, 1, 21, 69], [56, 57, 1, 21, 70], [56, 82, 1, 5, 71], [95, 175, 6, 7, 78], [136, 17, 1, 12, 84],
      [136, 33, 1, 21, 85], [144, 175, 6, 7, 89], [172, 105, 6, 6, 95], [245, 106, 12, 14, 101], [256, 51, 1, 3, 113],
      [256, 57, 1, 21, 114], [256, 81, 1, 22, 115], [279, 175, 5, 7, 116], [307, 106, 6, 11, 121], [308, 17, 1, 12, 127],
      [308, 33, 1, 21, 128], [308, 57, 1, 19, 129], [308, 98, 1, 5, 130], [371, 109, 13, 13, 131], [377, 175, 5, 7, 144],
      [390, 17, 1, 12, 149], [390, 33, 1, 21, 150], [390, 57, 1, 21, 151], [390, 82, 1, 21, 152], [390, 106, 1, 9, 153],
      [435, 111, 6, 7, 154],
    ],
  },
  vault3: {
    rows: 440, up: 0, step: 14,
    flames: [
      [-265, 14, 10, 14, 0], [-265, 178, 10, 14, 10], [-264, 134, 10, 11, 20], [-200, 14, 10, 14, 30], [-200, 178, 10, 14, 40],
      [-199, 134, 10, 11, 50], [-135, 14, 10, 14, 60], [-135, 178, 10, 14, 70], [-134, 134, 10, 11, 80], [-70, 14, 10, 14, 90],
      [-70, 178, 10, 14, 100], [-69, 134, 10, 11, 110], [60, 14, 10, 14, 120], [60, 178, 10, 14, 130], [61, 134, 10, 11, 140],
      [125, 14, 10, 14, 150], [125, 178, 10, 14, 160], [126, 134, 10, 11, 170], [255, 14, 10, 14, 180], [255, 178, 10, 14, 190],
      [256, 134, 10, 11, 200], [320, 14, 10, 14, 210], [320, 178, 10, 14, 220], [321, 134, 10, 11, 230], [385, 14, 10, 14, 240],
      [385, 178, 10, 14, 250], [386, 134, 10, 11, 260], [450, 14, 10, 14, 270], [450, 178, 10, 14, 280], [451, 134, 10, 11, 290],
    ],
  },
  vault5: {
    rows: 340, up: 0, step: 14,
    flames: [
      [-265, 14, 10, 14, 0], [-232, 134, 11, 11, 10], [-200, 14, 10, 14, 21], [-167, 134, 11, 11, 31], [-135, 14, 10, 14, 42],
      [-102, 134, 11, 11, 52], [-70, 14, 10, 14, 63], [-37, 134, 11, 11, 73], [-5, 14, 10, 14, 84], [28, 134, 11, 11, 94],
      [60, 14, 10, 14, 105], [93, 134, 11, 11, 115], [125, 14, 10, 14, 126], [158, 134, 11, 11, 136], [190, 14, 10, 14, 147],
      [223, 134, 11, 11, 157], [255, 14, 10, 14, 168], [288, 134, 11, 11, 178], [320, 14, 10, 14, 189], [353, 134, 11, 11, 199],
      [385, 14, 10, 14, 210], [418, 134, 11, 11, 220], [450, 14, 10, 14, 231],
    ],
  },
  vault9: {
    rows: 340, up: 0, step: 14,
    flames: [
      [-265, 14, 10, 14, 0], [-200, 14, 10, 14, 10], [-135, 14, 10, 14, 20], [-70, 14, 10, 14, 30], [-5, 14, 10, 14, 40],
      [60, 14, 10, 14, 50], [125, 14, 10, 14, 60], [190, 14, 10, 14, 70], [255, 14, 10, 14, 80], [320, 14, 10, 14, 90],
      [385, 14, 10, 14, 100], [450, 14, 10, 14, 110],
    ],
  },
} as const satisfies Record<string, Room>;
export type RoomName = keyof typeof ROOMS;

/** The nine dungeon tomes, three, five or nine to a row. */
export const TOMES = {
  vault3: {
    depths: { box: [14, 16, 52, 65], open: [-2, 12, 56, 55, 0] },
    bonefields: { box: [80, 16, 116, 65], open: [78, 12, 45, 55, 56] },
    wilds: { box: [144, 16, 182, 65], open: [127, 12, 57, 55, 101] },
    overgrowth: { box: [14, 98, 52, 147], open: [2, 94, 52, 54, 158] },
    sealed_vault: { box: [80, 98, 116, 147], open: [78, 94, 41, 54, 210] },
    deep_forge: { box: [144, 98, 182, 147], open: [143, 95, 41, 53, 251] },
    eclipse_spire: { box: [14, 180, 52, 229], open: [13, 176, 44, 54, 292] },
    fallen_cathedral: { box: [80, 180, 116, 229], open: [78, 175, 45, 56, 336] },
    rogues_den: { box: [144, 180, 182, 229], open: [127, 176, 57, 55, 381] },
  },
  vault5: {
    depths: { box: [-50, 16, -14, 65], open: [-52, 12, 41, 54, 0] },
    bonefields: { box: [14, 16, 52, 65], open: [-1, 12, 55, 55, 41] },
    wilds: { box: [80, 16, 116, 65], open: [78, 12, 41, 55, 96] },
    overgrowth: { box: [144, 16, 182, 65], open: [143, 12, 41, 55, 137] },
    sealed_vault: { box: [210, 16, 246, 65], open: [208, 12, 41, 54, 178] },
    deep_forge: { box: [-18, 98, 19, 147], open: [-18, 94, 43, 54, 219] },
    eclipse_spire: { box: [47, 98, 84, 147], open: [47, 94, 40, 54, 262] },
    fallen_cathedral: { box: [112, 98, 149, 147], open: [112, 94, 40, 54, 302] },
    rogues_den: { box: [177, 98, 214, 147], open: [177, 94, 40, 54, 342] },
  },
  vault9: {
    depths: { box: [-180, 16, -144, 65], open: [-182, 12, 41, 54, 0] },
    bonefields: { box: [-116, 16, -78, 65], open: [-117, 12, 50, 54, 41] },
    wilds: { box: [-50, 16, -14, 65], open: [-52, 12, 41, 54, 91] },
    overgrowth: { box: [14, 16, 52, 65], open: [-1, 12, 55, 54, 132] },
    sealed_vault: { box: [80, 16, 116, 65], open: [78, 12, 45, 55, 187] },
    deep_forge: { box: [144, 16, 182, 65], open: [127, 12, 57, 55, 232] },
    eclipse_spire: { box: [210, 16, 246, 65], open: [208, 12, 41, 54, 289] },
    fallen_cathedral: { box: [274, 16, 312, 65], open: [273, 12, 41, 54, 330] },
    rogues_den: { box: [340, 16, 376, 65], open: [338, 12, 41, 54, 371] },
  },
} as const satisfies Record<string, Record<string, Tome>>;

/** The four pinned books in the front of his desk. */
export const PINNED = {
  heroes: [9, 147, 40, 185],
  tendencies: [58, 147, 89, 185],
  boons: [107, 147, 138, 185],
  items: [156, 147, 187, 185],
} as const;
/** The Archivist writing: 24 frames, 8 to a row on archivist.png. */
export const ARCHIVIST = { x: 60, y: 44, w: 77, h: 87, frames: 24 };
/** Where mist may lie on Home (mist.png): red behind the bars, green over the
 *  stones. Rows of the phone picture. */
export const MIST = { x: 24, y: 205, w: 147, h: 140 };
