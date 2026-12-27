// When things happen in the Elder Treant's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/elderTreant).
import { secToTicks } from "@/utils/constants";

// --- Root Cage ---
/** The ring of cracks has closed, and the roots shoot up. */
export const CAGE_SHUTS = secToTicks(1.2);
export const CAGE_TICKS = CAGE_SHUTS + secToTicks(0.8);
/** How often a cage squeezes whoever is in it. */
export const SQUEEZE_EVERY = secToTicks(0.6);

// --- Saplings ---
export const SOW_BURSTS = secToTicks(1.4);
export const SOW_TICKS = SOW_BURSTS + secToTicks(0.8);
/** A sapling is up this long after it broke the floor, and feeds him this often. */
export const SAPLING_UP = secToTicks(0.8);
export const FEEDS_EVERY = secToTicks(1);

// --- The Forest Closes In ---
export const CALL_ANSWERED = secToTicks(1.4);
export const CALL_TICKS = CALL_ANSWERED + secToTicks(1);
/** The brambles come in so many steps, one every `BRAMBLES_EVERY`; the floor each will
 *  take is lit for `BRAMBLES_LIT` first. */
export const BRAMBLES_STEPS = 5;
export const BRAMBLES_EVERY = secToTicks(2.2);
export const BRAMBLES_LIT = secToTicks(1.3);
/** How often they tear at whoever stands in them. */
export const BRAMBLES_TEAR = secToTicks(0.5);
