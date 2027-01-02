// When things happen in the Fallen Prince's big moves, in ticks since one began, and how far
// they go. By themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/rares/prince, kits/princeCourt).
import { secToTicks } from "@/utils/constants";

// --- Kneel! ---
/** His flat hand hangs in the air; it presses them down. */
export const KNEEL_SAYS = secToTicks(1.1);
export const KNEEL_TICKS = KNEEL_SAYS + secToTicks(0.6);
export const KNEEL_SEC = 4.5;

// --- Father's Shadow ---
/** It grows up out of the floor, lifts its sword, and strikes. */
export const SHADOW_GROWS = secToTicks(0.6);
export const SHADOW_LIFTS = secToTicks(1);
export const SHADOW_STRIKES = secToTicks(1.9);
export const SHADOW_TICKS = SHADOW_STRIKES + secToTicks(0.8);
export const SHADOW_R = 54;
/** Where it stands, and how far down the room its sword comes. */
export const SHADOW_Y = 128;
export const SHADOW_TO = 660;

// --- Duel ---
/** He salutes; the ring shuts; three times he lunges; it goes out. */
export const DUEL_SHUTS = secToTicks(1);
export const DUEL_R = 88;
/** Each lights up, and is struck so long after. */
export const LUNGES = [secToTicks(1.7), secToTicks(3.3), secToTicks(4.9)] as const;
export const LUNGE_LIT = secToTicks(1.1);
export const LUNGE_R = 20;
export const DUEL_ENDS = secToTicks(6.6);
export const DUEL_TICKS = DUEL_ENDS + secToTicks(0.4);

// --- Burning Step ---
/** Each line lights up as he comes to a stop on the one before; then he is through it. */
export const STEPS_GO = [20, 43, 66] as const;
export const STEP_TICKS = 5;
export const STEP_R = 21;
export const STEP_FAR = 215;
export const STEPS_TICKS = STEPS_GO[2] + STEP_TICKS + secToTicks(0.5);

// --- Torrent ---
/** He points, and goes on pointing at whoever it is; then the line stays where it is; it pours. */
export const TORRENT_AIMS = secToTicks(0.7);
export const TORRENT_POURS = secToTicks(1.4);
export const TORRENT_STOPS = TORRENT_POURS + secToTicks(1.3);
export const TORRENT_TICKS = TORRENT_STOPS + secToTicks(0.4);
export const TORRENT_R = 25;
/** The front of it goes so many field px a tick. */
export const TORRENT_RUNS = 90;

// --- with his demons ---
/** He swears it: blood runs through his fist. */
export const OATH_SWORN = secToTicks(1);
export const OATH_TICKS = OATH_SWORN + secToTicks(0.6);
export const PRIESTESS_IN = secToTicks(2.2);
/** His open hand, with the fire in it. */
export const CALLS_AT = secToTicks(0.8);
export const CALLS_TICKS = CALLS_AT + secToTicks(0.7);
export const BEARERS_IN = secToTicks(1.9);
export const JESTER_IN = secToTicks(1.4);
/** Blood off his blade: each drop flies, trembles, and grows wings. */
export const FLICKS = secToTicks(0.6);
export const FLICK_TICKS = FLICKS + secToTicks(0.6);
export const BATS_IN = [secToTicks(1), secToTicks(1.1), secToTicks(1.2), secToTicks(1.3)] as const;
/** He strides to one of his own, and drives his sword into it. */
export const SACRIFICE_STANDS = secToTicks(0.9);
export const SACRIFICE_STABS = secToTicks(1.5);
export const SACRIFICE_TICKS = SACRIFICE_STABS + secToTicks(0.8);
export const FURY_TICKS = secToTicks(10);
/** A crown of fire leaves his hand, and lands on somebody's head. */
export const CROWN_LEAVES = secToTicks(0.6);
export const CROWN_LANDS = secToTicks(1.3);
export const CROWN_TICKS = CROWN_LANDS + secToTicks(0.4);

// --- the Blood Priestess ---
export const HEAL_BEGINS = secToTicks(0.6);
export const HEAL_EVERY = 6;
export const HEAL_TICKS = secToTicks(2.6);

// --- the Court Jester ---
/** The bomb leaves his hand, and goes off where it lands. */
export const BOMB_LEAVES = secToTicks(0.45);
export const BOMB_LANDS = secToTicks(1.45);
export const BOMB_R = 44;
export const BOMB_TICKS = BOMB_LANDS + 6;
/** A flame swallows him; another spits him out behind them. */
export const HOP_GONE = 14;
export const HOP_THERE = 22;
export const HOP_STANDS = 38;
export const HOP_TICKS = HOP_STANDS + 6;
