// Where things leave the Fallen King, and where the Winged Fiend's talons shut: measured on their pictures, in
// sprite pixels from the spot they stand on; up is negative (for the talons: how high). In the order of
// `DIRS`: s, se, e, ne, n, nw, w, sw.
type Spot = readonly [x: number, y: number];
type Views = readonly Spot[];

/** The palm of his left hand as he shuts it (`brand`, frame 3). */
export const KING_HAND: Views = [[1, -92], [41, -104], [57, -122], [39, -139], [-2, -147], [-42, -138], [-58, -121], [-40, -106]];
/** His mouth as he whispers (`whisper`, frame 3). */
export const KING_MOUTH: Views = [[0, -115], [20, -122], [27, -129], [20, -136], [0, -139], [-21, -136], [-28, -129], [-21, -124]];
/** Between its shut feet (`carry`, frame 0): so far to the side, and so high over the ground. */
export const TALONS: Views = [[0, 35], [0, 35], [0, 35], [0, 35], [0, 35], [0, 35], [0, 35], [0, 35]];

/** Where his hands come down on the edge of the pit (`cling`): the left, the right, and the right once more. */
export const CLING_HANDS: { left: Spot; right: Spot; again: Spot } = { left: [36, 44], right: [-38, 44], again: [-29, 41] };
/** The scratches his fingers leave as he is dragged back: from, to. */
export const CLAW_MARKS: readonly (readonly [x0: number, y0: number, x1: number, y1: number])[] = [
  [29, 48, 28, 40], [34, 49, 33, 40], [41, 50, 40, 41], [46, 49, 45, 41], [-23, 48, -22, 40], [-28, 49, -27, 40], [-35, 50, -34, 41], [-40, 49, -39, 41],
];
/** His sword as he lets go of it (`fall`, frame 1), by the way he faces: its middle, from his feet; which way it turns
 *  (1: clockwise), so that its point goes outward and not across him; the picture of it alone to begin with. */
export const SWORD_LEAVES: readonly (readonly [x: number, y: number, way: 1 | -1, first: number])[] = [
  [-27, -19, 1, 7], [10, -18, 1, 7], [40, -26, -1, 7], [47, -41, -1, 1], [27, -56, -1, 1], [-10, -60, -1, 1], [-40, -53, 1, 0], [-47, -40, 1, 0],
];
