// When things happen in Seraphiel's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/fallenSeraph).
import { secToTicks } from "@/utils/constants";

// --- Judgement ---
/** His staff is up, and the beam comes down on one of them. */
export const BEAM_FALLS = secToTicks(0.4);
/** It stops where it is, and the floor lights up… */
export const BEAM_STOPS = secToTicks(1.7);
/** …until the pillar strikes. */
export const PILLAR_STRIKES = BEAM_STOPS + secToTicks(1.2);
export const JUDGE_TICKS = PILLAR_STRIKES + secToTicks(0.5);
export const PILLAR_R = 58;

// --- his prayer ---
/** He is down on one knee, and the ring begins to fill. */
export const PRAYER_KNEELS = secToTicks(0.5);
/** It is full. */
export const PRAYER_HEARD = PRAYER_KNEELS + secToTicks(2.6);
export const PRAYER_TICKS = PRAYER_HEARD + secToTicks(0.6);
/** Broken: he reels this long. */
export const REEL_TICKS = secToTicks(1.7);

// --- Choir ---
/** He has called, and the floor breaks open on either side of him. */
export const CHOIR_CALLS = secToTicks(1);
export const CHOIR_TICKS = CHOIR_CALLS + secToTicks(0.8);
/** Ticks since a singer broke the floor: it is up and sings; it has sung itself out;
 *  it is back in the ground. */
export const SINGS_AT = secToTicks(1.2);
export const SONG_ENDS = SINGS_AT + secToTicks(10);
export const SINGER_GONE = SONG_ENDS + secToTicks(0.9);

// --- Last Flight ---
/** His wings come down hard and he is off the floor; he is all the way up. */
export const WINGS_BEAT = secToTicks(0.9);
export const ALOFT = WINGS_BEAT + secToTicks(0.5);
/** A lane lights up this long before he flies down it, and he is through it in so many
 *  ticks. The next one lights up as he sets off. */
export const LANE_GLOWS = secToTicks(1.3);
export const LANE_FLOWN = 18;
/** What he pours burns there this long after he is past. */
export const LANE_BURNS = 10;
export const LANE_COUNT = 4;
export const LANE_R = 42;
/** The tick he sets off on each. */
export const flownAt = (i: number): number => ALOFT + LANE_GLOWS * (i + 1);
const LAST_FLOWN = flownAt(LANE_COUNT - 1) + LANE_FLOWN;
/** Over the middle of the room, which lights up… */
export const CRASH_GLOWS = LAST_FLOWN - 10;
export const OVER_MIDDLE = LAST_FLOWN + 10;
/** …and he drops into it. */
export const CRASHES = OVER_MIDDLE + 6;
export const CRASH_R = 88;
/** He lies there dazed, and gets up. */
export const FLIGHT_TICKS = CRASHES + secToTicks(2.2);
