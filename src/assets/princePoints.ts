// Where things are on the Fallen Prince in his own pictures: sprite pixels from the spot he stands on, by
// the way he looks (s, se, e, ne, n, nw, w, sw). Out of `demon_prince_moves.json` (tools/blender-sprites/demon).
type Points = readonly (readonly [number, number])[];
/** The point of his sword while he aims, and while it pours. */
export const PRINCE_AIMS: Points = [[-3, -30], [71, -42], [104, -76], [75, -113], [2, -128], [-72, -113], [-105, -81], [-76, -48]];
/** The open hand he holds beside his head, with the fire in it. */
export const PRINCE_PALM: Points = [[28, -94], [24, -103], [5, -107], [-17, -105], [-29, -94], [-25, -83], [-16, -81], [16, -87]];
/** The point of his sword as he flicks the blood off it. */
export const PRINCE_FLICKS: Points = [[-105, -60], [-52, -26], [31, -20], [96, -46], [104, -86], [51, -118], [-32, -127], [-97, -104]];
/** The Priestess's fingers, from where the blood goes to him. */
export const PRIESTESS_HANDS: Points = [[18, -43], [24, -50], [25, -61], [10, -69], [-10, -68], [-25, -61], [-26, -52], [-20, -55]];
/** The jester's hand as the bomb leaves it. */
export const JESTER_THROWS: Points = [[-2, -24], [15, -26], [23, -35], [17, -43], [1, -45], [-16, -42], [-24, -36], [-18, -29]];
