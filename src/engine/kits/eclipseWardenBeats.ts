// When things happen in the Eclipse Warden's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/eclipseWarden).
import type { Eclipse } from "@/types";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";

// --- Three Arrows ---
/** They leave his bow, straight up… */
export const ARROWS_LEAVE = secToTicks(0.9);
/** …and the first is down again. The others follow, one at a time. */
export const ARROW_LANDS = secToTicks(1.4);
export const ARROW_EVERY = secToTicks(0.35);
export const ARROW_R = 60;
export const ARROWS_TICKS = ARROW_LANDS + ARROW_EVERY * 2 + secToTicks(0.4);

// --- Eclipse ---
/** The first this long after he joins, and then so long after each. */
export const ECLIPSE_FIRST = secToTicks(6);
export const ECLIPSE_EVERY = secToTicks(8);
/** His hand is up, and the floor comes apart in two. */
export const SKY_SPLITS = secToTicks(1);
export const SKY_TICKS = SKY_SPLITS + secToTicks(0.5);
/** How long a half glows before it burns: the first time there is the whole way to go. */
export const HALF_LIT_FIRST = secToTicks(2.3);
export const HALF_LIT = secToTicks(1.5);
export const HALF_BURNS = secToTicks(1.8);
/** How often it burns whoever is on it. */
export const HALF_TICK = secToTicks(0.45);

/** What the sky is doing: which half is next (or burning), and for how long. */
export interface EclipseNow {
  turn: number;
  side: "left" | "right";
  burning: boolean;
  /** Ticks since this half lit up, or since it caught fire. */
  since: number;
  /** …and how many it has of that in all. */
  of: number;
}
export function eclipseNow(e: Eclipse): EclipseNow | null {
  let t = e.t;
  for (let turn = 0; turn < e.turns; turn++) {
    const lit = turn === 0 ? HALF_LIT_FIRST : HALF_LIT;
    const side = turn % 2 === 0 ? e.first : e.first === "left" ? "right" : "left";
    if (t < lit) return { turn, side, burning: false, since: t, of: lit };
    t -= lit;
    if (t < HALF_BURNS) return { turn, side, burning: true, since: t, of: HALF_BURNS };
    t -= HALF_BURNS;
  }
  return null;
}
/** The half that is safe, well past the walls of the room. */
export const SAFE = {
  left: { x0: FIELD_WIDTH / 2, y0: -300, x1: FIELD_WIDTH * 1.5, y1: FIELD_HEIGHT + 300, round: 80 },
  right: { x0: -FIELD_WIDTH / 2, y0: -300, x1: FIELD_WIDTH / 2, y1: FIELD_HEIGHT + 300, round: 80 },
} as const;

// --- Two Wardens ---
/** The line down his middle opens, the two halves slide apart, and each is whole. */
export const HALVES_PART = secToTicks(1);
export const HALVES_STAND = secToTicks(1.7);
export const PART_TICKS = secToTicks(2.2);
/** How far each goes. */
export const APART = 92;
/** One has fallen: his light sets out for the other, and is all there. */
export const LIGHT_LEAVES = secToTicks(0.5);
export const LIGHT_ARRIVES = secToTicks(1.5);
export const LIGHT_TICKS = secToTicks(2.1);
