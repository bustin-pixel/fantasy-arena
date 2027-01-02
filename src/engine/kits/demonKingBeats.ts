// When things happen in the Fallen King's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without bringing in
// the fight (kits/demonKing).
import { secToTicks } from "@/utils/constants";

// --- Whisper ---
/** He leans down and beckons; then it is in somebody's ear. */
export const WHISPERS = secToTicks(1);
export const WHISPER_TICKS = WHISPERS + secToTicks(0.5);
/** Its eyes are red for so long, if nobody wakes it. */
export const TURNED_TICKS = secToTicks(5);

// --- The Brand ---
/** The sign lights in his palm; he shuts his fist, and it burns on somebody. */
export const BRANDS = secToTicks(0.8);
export const BRAND_TICKS = BRANDS + secToTicks(0.6);
/** So long until it goes off, and how far. */
export const BRAND_BURNS = secToTicks(4);
export const BRAND_R = 86;
/** Whoever stands next to it sees it only this late (engine/BossMoves: `notice`). */
export const BRAND_NOTICED = secToTicks(2.9);

// --- his end, on Normal ---
/** So long he kneels, falls, clings to the edge and lets go (engine/DemonFx KING_GONE), while the band keeps away from it. */
export const SINKS = secToTicks(10.4);

// --- his demons ---
/** He roars. */
export const CALLS = secToTicks(0.8);
export const CALL_TICKS = CALLS + secToTicks(0.9);
/** Ticks from the roar until each of them is in the fight. */
export const HOUNDS_IN = [secToTicks(1.6), secToTicks(1.8), secToTicks(2)] as const;
export const IMPS_IN = [secToTicks(2.15), secToTicks(2.3), secToTicks(2.45), secToTicks(2.6)] as const;
export const FIEND_IN = secToTicks(3.1);

// --- the Winged Fiend: Carry Off ---
/** It rises, and its shadow falls on somebody; it dives; its talons shut. */
export const DIVES = secToTicks(0.9);
export const DIVE_TICKS = 8;
/** So long it flies about with whoever it has, and lets it fall. */
export const CARRIES = secToTicks(4.5);
/** Tapped loose, or hurt enough: it reels. */
export const REELS = secToTicks(0.8);
