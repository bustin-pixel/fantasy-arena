// How the pictures of a blow are spread over the wait for the next one. Presentation
// only: when a blow lands is the simulation's business, and this is told afterwards.
//
// Spread over all of it, a mage who throws a shot every 2.4 seconds lifts the staff in slow
// motion. So nobody takes longer over a blow than this; whoever has time left stands (or
// walks) till it is time to raise the arm again. Every attack begins and ends in the very
// picture its owner stands in, so there is no seam.

/** The longest a blow takes, from raising the arm to having it down again. */
export const SWING_SEC = 1.2;
/** The same of the giants: what is heavy must look it. */
export const GIANT_SWING_SEC = 1.5;
/** Not worth standing still for less than this: then the blow takes all there is. */
const LEAST_REST = 0.3;

export interface SwingNow {
  /** 0..1: the blow lands at 0, the arm comes down, and goes up again towards 1. */
  phase: number;
  /** Standing in between: for how long now, of how long in all (seconds). Null in a blow. */
  rest: { since: number; of: number } | null;
}

/** @param since seconds since the last blow landed  @param every seconds between two of them
 *  @param lasts the longest a blow may take  @param after how much of its pictures come after
 *  it has landed, 0..1 */
export function swingAt(since: number, every: number, lasts: number, after: number): SwingNow {
  if (every <= 0) return { phase: 0, rest: null };
  if (every - lasts < LEAST_REST) return { phase: Math.min(1, Math.max(0, since / every)), rest: null };
  const down = lasts * after;
  if (since < down) return { phase: Math.max(0, since) / lasts, rest: null };
  const left = Math.max(0, every - since);
  if (left <= lasts - down) return { phase: Math.max(after, 1 - left / lasts), rest: null };
  return { phase: after, rest: { since: since - down, of: every - lasts } };
}
