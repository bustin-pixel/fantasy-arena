// ============================================================================
// Brambles — the floor the Elder Treant's forest takes, from all four walls in
// (kits/elderTreant, Elite). What is left is a clearing: a box with round corners
// that gets smaller step by step, down to the last one round the spot he called
// from. The fight (BossMoves.marksOf) and the picture (TreantFx) both read it here.
// ============================================================================

import type { Box, Brambles, Vec2 } from "@/types";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";
import { clamp } from "@/utils/math";
import { BRAMBLES_EVERY, BRAMBLES_LIT, BRAMBLES_STEPS } from "./kits/elderTreantBeats";

/** Half the last clearing. */
const LAST = { x: 134, y: 116 };
/** The floor before the first step: up to the far wall, where nobody walks. */
const WHOLE: Box = { x0: 0, y0: 90, x1: FIELD_WIDTH, y1: FIELD_HEIGHT, round: 10 };

/** The middle of the clearing if he calls from `p`: all of it is inside the room. */
export const clearingAt = (p: Vec2): Vec2 => ({
  x: clamp(p.x, LAST.x + 6, FIELD_WIDTH - LAST.x - 6),
  y: clamp(p.y + 20, WHOLE.y0 + LAST.y + 40, FIELD_HEIGHT - LAST.y - 60),
});

/** What is still free after so many steps. */
export function clearing(b: Brambles, step: number): Box {
  const q = step / BRAMBLES_STEPS;
  const to = { x0: b.to.x - LAST.x, y0: b.to.y - LAST.y, x1: b.to.x + LAST.x, y1: b.to.y + LAST.y };
  const mix = (k: "x0" | "y0" | "x1" | "y1") => WHOLE[k] + (to[k] - WHOLE[k]) * q;
  return { x0: mix("x0"), y0: mix("y0"), x1: mix("x1"), y1: mix("y1"), round: WHOLE.round + (92 - WHOLE.round) * q };
}

/** How many steps are done, and whether the next is lit; `since`: for how long either. */
export function brambleStep(b: Brambles): { step: number; lit: boolean; since: number } {
  const n = Math.floor(b.t / BRAMBLES_EVERY);
  const into = b.t - n * BRAMBLES_EVERY;
  if (n >= BRAMBLES_STEPS) return { step: BRAMBLES_STEPS, lit: false, since: b.t - (BRAMBLES_STEPS - 1) * BRAMBLES_EVERY - BRAMBLES_LIT };
  return into < BRAMBLES_LIT ? { step: n, lit: true, since: into } : { step: n + 1, lit: false, since: into - BRAMBLES_LIT };
}

/** Is `p` in the clearing, at least `margin` from its edge? */
export function inClearing(box: Box, p: Vec2, margin = 0): boolean {
  const dx = Math.max(0, Math.abs(p.x - (box.x0 + box.x1) / 2) - ((box.x1 - box.x0) / 2 - box.round));
  const dy = Math.max(0, Math.abs(p.y - (box.y0 + box.y1) / 2) - ((box.y1 - box.y0) / 2 - box.round));
  return Math.hypot(dx, dy) <= box.round - margin;
}

/** The nearest spot (or as good as) at least `margin` inside. */
export function wayIn(box: Box, p: Vec2, margin: number): Vec2 {
  const m = { x: (box.x0 + box.x1) / 2, y: (box.y0 + box.y1) / 2 };
  const q = { x: clamp(p.x, box.x0 + margin, box.x1 - margin), y: clamp(p.y, box.y0 + margin, box.y1 - margin) };
  for (let i = 0; i < 20 && !inClearing(box, q, margin); i++) {
    q.x += (m.x - q.x) * 0.08;
    q.y += (m.y - q.y) * 0.08;
  }
  return q;
}
