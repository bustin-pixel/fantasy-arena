// When things happen in the Chained Giant's half of the last fight, in ticks. By themselves, so
// that the pictures and the sounds can keep his time without bringing in the fight
// (kits/demonGiant, kits/giantDemons).
import { secToTicks } from "@/utils/constants";

/** From the Fallen King's last blow: he falls (engine/DemonFx: KING_GONE), it is quiet, and then
 *  a hand comes over the edge. So long until the hand, and so long he climbs. */
export const QUIET = secToTicks(10.4);
export const CLIMBS = secToTicks(10.4);
/** He throws his head back and roars, so long before he has done. */
export const ROARS_LEFT = secToTicks(1.9);
export const GIANT_IN = QUIET + CLIMBS;

// --- Sweep ---
/** His arm lies down at the edge of the floor and strains; then it goes across, and lifts. */
export const SWEEP_LIES = secToTicks(0.4);
export const SWEEP_GOES = secToTicks(1.7);
export const SWEEP_DRAGS = secToTicks(1);
export const SWEEP_TICKS = SWEEP_GOES + SWEEP_DRAGS + secToTicks(0.5);
/** How far out from the edge his claws reach, in field px. */
export const SWEEP_R = 178;

// --- Crushing Fist ---
/** His hand hangs open over somebody; it comes down and shuts; he lifts it up to his face. */
/** So long the hand still follows whoever it is after; then its shadow lies still. */
export const FIST_AIMS = secToTicks(0.8);
export const FIST_HANGS = secToTicks(1.5);
export const FIST_SHUTS = FIST_HANGS + 4;
export const FIST_UP = FIST_SHUTS + 12;
/** So long he squeezes, and how often it hurts. */
export const SQUEEZES = secToTicks(4.5);
export const SQUEEZE_EVERY = secToTicks(0.5);
export const FIST_OPENS = secToTicks(0.7);

// --- The Deal ---
/** He leans down. Then nothing moves until there is an answer (engine/Deal). */
export const DEAL_ASKS = secToTicks(1.1);
export const DEAL_TICKS = DEAL_ASKS + secToTicks(1.3);

// --- his demons ---
export const GIANT_CALLS = secToTicks(0.8);
export const GIANT_CALL_TICKS = GIANT_CALLS + secToTicks(0.9);
/** Ticks from the roar until each of them is in the fight. */
export const CRAWLERS_IN = [secToTicks(1.5), secToTicks(1.9), secToTicks(2.3)] as const;
export const SOULS_IN = [secToTicks(1.8), secToTicks(2.1), secToTicks(2.4), secToTicks(2.7), secToTicks(3)] as const;
export const BRUTE_IN = secToTicks(3.2);
export const SPITTERS_IN = [secToTicks(2), secToTicks(2.5)] as const;

// --- the Ash Crawler: it has somebody by the feet ---
export const HOLDS = secToTicks(6);
export const BITES = secToTicks(0.6);
export const SHAKEN = secToTicks(1);

// --- the Lost Soul: it screams, and dives ---
export const SCREAMS = secToTicks(1);
export const SOUL_DIVES = 9;
export const SOUL_R = 30;
