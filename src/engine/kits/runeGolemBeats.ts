// When things happen in the Rune Golem's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/runeGolem).
import { secToTicks } from "@/utils/constants";

// --- Rune Slam ---
/** His fists come down, and every line goes off. */
export const SLAM_FALLS = secToTicks(1.2);
export const SLAM_TICKS = SLAM_FALLS + secToTicks(0.9);

// --- a plate breaks ---
export const PLATE_BURSTS = secToTicks(1.1);
export const PLATE_TICKS = PLATE_BURSTS + secToTicks(0.6);

// --- Shifting Ward ---
/** The first ward goes up this long after he joins, and it turns every so often. */
export const WARD_FIRST = secToTicks(3);
export const WARD_EVERY = secToTicks(5);

// --- Reforge ---
/** The pieces of a plate are down this long after it burst, and lie there so long. */
export const PIECE_DOWN = secToTicks(0.6);
export const PIECES_LIE = secToTicks(4);
/** He has called them up off the floor; they are back on him. */
export const CALL_LIFTS = secToTicks(1.3);
export const CALL_HOME = CALL_LIFTS + secToTicks(0.5);
export const CALL_TICKS = CALL_HOME + secToTicks(0.6);
