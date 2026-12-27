// When things happen in the Dire Alpha's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/direAlpha).
import { secToTicks } from "@/utils/constants";

// --- In His Jaws ---
export const JAWS_SPRINGS = secToTicks(0.9);
export const SHAKE_EVERY = secToTicks(0.5);

// --- Into the Dark ---
export const DARK_GOES = secToTicks(0.8);
export const DARK_GONE = DARK_GOES + 6;
export const DARK_WOLVES = DARK_GONE + 4;
/** A lane is lit this long before he comes, and he is through it in so many ticks. */
export const LANE_LIT = secToTicks(1.3);
export const LANE_RUN = 7;
export const LANES = [DARK_WOLVES + 4, DARK_WOLVES + 4 + LANE_LIT + LANE_RUN + 3] as const;
export const DARK_BACK = LANES[1] + LANE_LIT + LANE_RUN;

// --- Too Fast to See ---
export const FAST_GOES = secToTicks(1.2);
export const FAST_RUN = 5;
const FAST_EVERY = 10;
export const FAST_LIT = secToTicks(1);
export const FAST_PASSES = 6;
const FAST_FIRST = FAST_GOES + 12;
/** The tick he sets off on each pass. */
export const passAt = (i: number): number => FAST_FIRST + i * FAST_EVERY;
export const FAST_SKIDS = passAt(FAST_PASSES - 1) + FAST_RUN + 2;
export const FAST_HALTS = FAST_SKIDS + 7;
