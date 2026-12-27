// When things happen in the rares' big moves, in ticks since one began. By themselves,
// so that the pictures (engine/RareFx) and the sounds can keep time without bringing in
// the fight.
import { secToTicks } from "@/utils/constants";

// --- the Slime ---
/** It opens up, throws itself at whoever is closest, and shuts. */
export const GULP_LEAPS = secToTicks(0.8);
export const GULP_SHUTS = GULP_LEAPS + 5;
export const ACID_EVERY = secToTicks(0.5);
export const BELLY_HOLDS = secToTicks(4);
export const SPIT_TICKS = secToTicks(0.6);
export const BOUNCES = 3;
/** Squashed before the first leap, and before the others; in the air; and flat after the last. */
export const BOUNCE_CROUCH = [secToTicks(1), secToTicks(0.6), secToTicks(0.6)] as const;
export const BOUNCE_AIR = secToTicks(0.7);
export const BOUNCE_R = 62;
export const BOUNCE_FLAT = 14;
export const CALL_GOES = secToTicks(0.8);
export const CALL_MOST = secToTicks(6);

// --- the Lich ---
export const RING_RISES = secToTicks(1.2);
export const RING_TICKS = RING_RISES + secToTicks(0.6);
export const RING_BONES = 5;
export const RING_R = 92;
export const HANDS_GRAB = secToTicks(1.1);
export const HANDS_R = 40;
export const HANDS_HOLD = secToTicks(1.4);
export const HANDS_TICKS = HANDS_GRAB + secToTicks(0.7);
/** He falls in on himself, his soul flies, and lies in the jar this long. */
export const SOUL_FLIES = 12;
export const SOUL_LANDS = 24;
export const JAR_MOST = SOUL_LANDS + secToTicks(6);
export const RETURN_TICKS = secToTicks(1.5);

// --- the Apex Beast ---
export const RAGE_ROARS = secToTicks(0.7);
export const RAGE_TICKS = RAGE_ROARS + secToTicks(0.8);
export const QUAKE_SLAMS = secToTicks(1.2);
export const QUAKE_TICKS = QUAKE_SLAMS + secToTicks(0.6);
export const QUAKE_R = 116;
/** Left, right, ahead: when each lights up, and when it comes. */
export const SWIPE_LIT = [0, 13, 26] as const;
export const SWIPE_AT = [18, 31, 46] as const;
export const SWIPE_R = [108, 108, 146] as const;
export const SWIPE_HALF = [0.62, 0.62, 0.42] as const;
export const SWIPE_TICKS = SWIPE_AT[2] + 12;

// --- the Wildheart ---
export const HEART_OPENS = 8;
export const HEART_BEAT = secToTicks(0.5);
export const HEART_BEATS = 8;
export const HEART_TICKS = HEART_OPENS + HEART_BEAT * HEART_BEATS + 6;
/** The wall of thorns sets off, and is at the bottom of the room so much later. */
export const WAVE_GOES = secToTicks(1.7);
export const WAVE_ROLLS = secToTicks(1.7);
export const WAVE_TICKS = WAVE_GOES + 10;
export const WAVE_TOP = 78;
export const SAP_TAKES = secToTicks(0.8);
export const SAP_EVERY = secToTicks(0.5);
export const SAP_TICKS = SAP_TAKES + secToTicks(5);

// --- the Archmage ---
export const WISPS_COME = secToTicks(0.9);
export const WISPS_TICKS = WISPS_COME + secToTicks(0.4);
export const WISPS = 3;
export const WELL_OPENS = secToTicks(0.5);
export const WELL_BURSTS = secToTicks(3);
export const WELL_TICKS = WELL_BURSTS + 10;
export const WELL_R = 66;
export const WELL_REACH = 205;
export const CLOCK_STRIKES = secToTicks(1.9);
export const CLOCK_TICKS = CLOCK_STRIKES + 10;
export const CLOCK_R = 112;
export const METEORS = 5;
export const METEOR_FIRST = 6;
export const METEOR_APART = 6;
export const METEOR_LIT = secToTicks(1.2);
export const METEOR_R = 44;
export const METEOR_TICKS = METEOR_FIRST + METEOR_APART * (METEORS - 1) + METEOR_LIT + 8;
export const SPLITS = secToTicks(0.7);
export const SPLIT_TICKS = SPLITS + 8;

// --- the Ancient Automaton ---
export const BEAM_FIRES = secToTicks(1);
export const BEAM_SWEEPS = secToTicks(2.6);
export const BEAM_TICKS = BEAM_FIRES + BEAM_SWEEPS + 8;
export const BEAM_LONG = 460;
export const BEAM_TURN = 1.9;
/** Half as wide as what lights up ahead of it, and how far ahead (radians). */
export const BEAM_AHEAD = 0.24;
export const STEAM_TICKS = secToTicks(1);
export const SPINS = 3;
export const SPIN_LIT = 14;
export const SPIN_RUNS = 13;
export const SPIN_R = 40;
export const HOT_TICKS = secToTicks(2.6);
export const FIST_FIRES = secToTicks(1);
export const FIST_OUT = 7;
export const FIST_BACK = 11;
export const FIST_R = 24;
export const FIST_TICKS = FIST_FIRES + FIST_OUT + FIST_BACK + 8;

// --- the Eclipse Herald ---
export const DISCS_FLY = secToTicks(1.1);
export const DISCS_OUT = 11;
export const DISCS_WAIT = 9;
export const DISCS_R = 21;
export const DISCS_TICKS = DISCS_FLY + DISCS_OUT * 2 + DISCS_WAIT + 7;
export const PLACES_SWAP = secToTicks(0.9);
export const PLACES_TICKS = PLACES_SWAP + 10;
export const MOON_RISES = secToTicks(1);
export const MOON_TICKS = MOON_RISES + 8;
export const RINGS_GO = secToTicks(0.9);
export const RINGS_TICKS = RINGS_GO + 10;
/** The violet one sets off so much later; how fast they grow, how far. */
export const RING_LATER = 14;
export const RING_GROWS = 7;
export const RING_FAR = 420;
export const RING_THICK = 16;

// --- the Penitent ---
export const CRY_HEARD = secToTicks(1);
export const CRY_TICKS = CRY_HEARD + secToTicks(0.6);
/** Ticks from the cry until each of them is in the room. */
export const FALLEN_IN = [secToTicks(2.2), secToTicks(2.6)] as const;
export const FEATHERS_FLY = secToTicks(1);
export const FEATHERS_OUT = 6;
export const FEATHERS_STUCK = secToTicks(1);
export const FEATHERS_HOME = FEATHERS_FLY + FEATHERS_OUT + FEATHERS_STUCK;
export const FEATHERS_TICKS = FEATHERS_HOME + FEATHERS_OUT + 8;
export const FEATHERS = 7;
export const FEATHER_APART = 0.36;
export const FEATHER_R = 11;
export const FEATHER_FAR = 270;
export const RITES_HEARD = secToTicks(2.2);
export const RITES_TICKS = RITES_HEARD + 14;
export const CHAINS_CATCH = secToTicks(0.8);
export const CHAINS_EVERY = secToTicks(0.5);
export const CHAINS_HOLD = secToTicks(4.5);
export const CHAINS_LEFT = 10;
export const FALL_RISES = 12;
export const FALL_GONE = 22;
export const FALL_LANDS = secToTicks(2.4);
export const FALL_TICKS = FALL_LANDS + secToTicks(0.9);
export const FALL_R = 84;

// --- the Silencer ---
export const THREAD_CUTS = secToTicks(2.3);
export const THREAD_TICKS = THREAD_CUTS + 16;
export const SMOKE_BURSTS = 12;
export const SMOKE_STABS = [36, 62, 88] as const;
export const SMOKE_SHOWN = 11;
export const SMOKE_TICKS = 108;
export const SMOKE_R = 104;
export const SHADES_STAB = secToTicks(1.1);
export const SHADES_TICKS = SHADES_STAB + 10;
export const SHADES = 3;
export const SHADE_R = 32;
export const HUSH_THROWS = secToTicks(0.8);
export const HUSH_HITS = HUSH_THROWS + 5;
export const HUSH_TICKS = HUSH_HITS + 8;
