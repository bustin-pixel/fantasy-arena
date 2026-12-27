// When things happen in the Bandit King's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without bringing in
// the fight (kits/banditKing).
import { secToTicks } from "@/utils/constants";

// --- Fan of Knives ---
export const KNIVES = 5;
/** The lines light up on the floor… */
export const LINES_LIT = 4;
/** …the knives leave his hand, and are at the far end so many ticks later. */
export const KNIVES_FLY = LINES_LIT + secToTicks(1);
export const KNIFE_FLIGHT = 6;
export const KNIVES_TICKS = KNIVES_FLY + secToTicks(0.6);
/** Half as wide as a line, and how far apart two of them are (radians, on the floor). */
export const KNIFE_R = 11;
export const KNIFE_APART = 0.31;

// --- Call the Guards ---
/** Two fingers in his mouth, and the whistle. */
export const WHISTLES = secToTicks(0.8);
export const WHISTLE_TICKS = WHISTLES + secToTicks(0.5);
/** Ticks from the whistle until each of them is in the room. */
export const GUARD_IN = [secToTicks(2.7), secToTicks(2.8)] as const;
/** They stand before him, and shove everybody back; he has the bottle out. */
export const SHOVES = 6;
export const FIRST_GULP = secToTicks(1.5);
export const GULP_EVERY = secToTicks(0.8);
export const GULPS = 6;
export const DRINK_TICKS = FIRST_GULP + GULP_EVERY * GULPS;
/** The bottle is out of his hand: he stands there this long. */
export const DROPS_TICKS = secToTicks(1.4);

// --- Price on a Head ---
/** The bag of gold leaves his hand, and lies on the floor. */
export const BAG_THROWN = secToTicks(0.7);
export const BAG_LANDS = BAG_THROWN + secToTicks(0.45);
export const PRICE_TICKS = BAG_LANDS + secToTicks(0.4);
/** Ticks from the throw until each of the two is off the roof. */
export const HUNTER_IN = [secToTicks(2.05), secToTicks(2.3)] as const;
/** Nobody has earned it by then: it is off. */
export const PRICE_HOLDS = secToTicks(16);

// --- Hostage ---
/** He goes for whoever is closest. */
export const GRABS = secToTicks(0.7);
/** He holds it this long at most. */
export const HOLDS = secToTicks(5);
/** After that: one cut, and it is pushed away. */
export const LETS_GO_TICKS = 12;
/** Hurt or stunned he lets go, and staggers. */
export const STAGGERS = secToTicks(1.1);
