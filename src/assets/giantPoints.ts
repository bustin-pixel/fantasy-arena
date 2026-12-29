// Where things are on the Chained Giant's pictures, measured on them (tools/blender-sprites/demon), in sprite
// pixels from the middle of the lip he stands behind; up is negative.
type Spot = readonly [x: number, y: number];

/** The middle of his skull in the last picture of his end with anything in it (`death`, frame 22). */
export const SKULL_FALLS: Spot = [0, -25];
/** Where the ankle in an Ash Crawler's hands meets the floor, from its own ground point (`hold`; s, se, e, ne, n, nw, w, sw). */
export const ANKLE: readonly Spot[] = [[0, -1], [18, -5], [26, -12], [17, -24], [1, -27], [-18, -21], [-26, -13], [-17, -7]];
/** The middle of whoever he holds in his right hand, in each picture of `grab` from the one where it closes (4) to
 *  the one where it opens (13). */
const HELD: readonly Spot[] = [[-70, 16], [-70, 16], [-66, -13], [-61, -52], [-56, -79], [-56, -79], [-56, -80], [-56, -79], [-56, -80], [-56, -77]];
/** ... in picture `f` of `grab` (his right hand, 0) or `grab2` (his left, 1). */
export const gripAt = (hand: number, f: number): Spot => {
  const [x, y] = HELD[Math.max(0, Math.min(HELD.length - 1, f - 4))];
  return [hand ? -x : x, y];
};
