// When things happen in the big moves of the King's Hand, in ticks since one began, and how far
// they go. By themselves, so that the pictures and the sounds can keep his time without bringing
// in the fight (kits/rares/kingsHand).
import { secToTicks } from "@/utils/constants";

// --- too quick to see ---
/** To whoever he goes for, if it is far: a blur, and he is there. */
export const BLUR_TICKS = 5;
export const BLUR_REST = secToTicks(1.6);

// --- Quicker Than Sight ---
/** Five lines light up one after the other, end to end; then he is through all of them. */
export const CUTS = 5;
export const CUT_LIT = 5;
export const CUTS_GO = 28;
export const CUT_EACH = 5;
export const CUT_TICKS = 4;
export const CUT_R = 20;
export const CUT_FAR = 270;
export const CUTS_TICKS = CUTS_GO + CUTS * CUT_EACH + secToTicks(0.5);

// --- Through the Shadow ---
/** He sinks; it slides there; he comes up behind; he stabs. */
export const SINK_TICKS = 13;
export const SHADOW_THERE = 28;
export const SHADOW_RISES = 38;
export const SHADOW_STABS = 48;
export const SHADOW_REACH = 74;
export const STRIKE_TICKS = SHADOW_STABS + 14;
/** Blocked, he reels so long. */
export const REELS = secToTicks(2.4);

// --- Two of Them ---
export const TWO_THROWS = 16;
export const TWO_LANDS = 21;
export const TWO_TICKS = TWO_LANDS + 14;
export const CHAINED_SEC = 13;
export const STUNNED_SEC = 9;
export const CHAINED_TAPS = 16;

// --- The Cracked Seal ---
/** He holds it up; it cracks, and the rift beside him opens; one imp after another. */
export const SEAL_HELD = 14;
export const RIFT_OPENS = 20;
export const RIFT_OPEN = 28;
export const IMP_EVERY = 24;
export const IMPS = 6;
export const IMP_IN = secToTicks(1);
export const SEAL_SHUTS = RIFT_OPEN + IMPS * IMP_EVERY + 6;
export const SEAL_LEAVES = 16;
export const KNOCKED_TICKS = secToTicks(2);
export const RIFT_TAPS = 10;
/** The rift stands so far beside him (field px). */
export const RIFT_ASIDE = 78;

// --- Cloak of Fire ---
export const WHIRL_GOES = 26;
export const WHIRL_ENDS = WHIRL_GOES + secToTicks(4);
export const WHIRL_TICKS = WHIRL_ENDS + 9;
export const WHIRL_R = 98;
/** It draws them in from so far off. */
export const WHIRL_REACH = 210;
export const WHIRL_BURNS = 8;
