// Where the hands of the King's Hand are in his pictures (sprites/pixel/blender/kings_hand_*), measured by the
// script that drew him: sprite pixels from the ground under his feet, by the way he faces (DIRS).
type Points = readonly (readonly [number, number])[];

/** The ninth seal, held up (seal 3). */
export const HAND_SEAL: Points = [[17, -106], [16, -109], [6, -116], [-9, -115], [-18, -108], [-17, -97], [-7, -97], [8, -102]];
/** The hand the chain leaves, and the one the bolt leaves (two 3). */
export const HAND_CHAIN: Points = [[41, -78], [34, -90], [6, -100], [-26, -96], [-42, -80], [-35, -60], [-7, -57], [25, -65]];
export const HAND_BOLT: Points = [[-38, -82], [-23, -66], [5, -64], [30, -71], [37, -84], [22, -92], [-6, -101], [-31, -98]];
/** The point of the long dagger, driven home (strike 4). */
export const HAND_STAB: Points = [[0, -25], [40, -30], [56, -51], [39, -71], [-1, -72], [-41, -65], [-57, -50], [-40, -34]];
