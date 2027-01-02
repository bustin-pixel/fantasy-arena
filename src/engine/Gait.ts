// ============================================================================
// Who runs, and when (asked for on 2026-12-28: a run for every melee unit). It
// runs while there is ground to cover to whoever it is after, and comes down to
// a walk for the last steps; it charges, gets clear of danger and flees in fear at a run.
//
// Presentation only: nobody is any faster for it. The run has the stride of the
// walk, the same foot leading in the same picture, so the one goes over into the
// other at any step. Who has no pictures of it (assets/imageSprites) walks.
// ============================================================================
import { isFeared } from "@/engine/StatusEffectSystem";
import type { Unit, Vec2 } from "@/types";
import { TICK_RATE } from "@/utils/constants";
import { dist } from "@/utils/math";

/** It starts to run with this far to go until it can strike, and walks again from here on. Well
 *  apart, or one who follows somebody about would change step all the time. */
export const RUN_FROM = 80;
export const WALK_FROM = 28;

/** How often it is looked at whether somebody gets on, in ticks, and how much of its speed it
 *  has to make: held up in a crowd nobody gallops on the spot. */
const LOOK_EVERY = 8;
const [HELD_UP, GETS_ON] = [0.35, 0.65];
/** Whoever has just changed step keeps it for so many ticks, wherever its next enemy stands. */
const KEEPS_STEP = 10;

export interface Gait {
  running: boolean;
  /** When it last changed from the one to the other on its way. */
  since: number;
  /** Where it was when it was last looked at, and whether others were in its way. */
  seen: Vec2;
  at: number;
  held: boolean;
}

/** How it goes now, told how it went a moment ago (none: just come in). `foe`: where the one
 *  it is after stands. */
export function gaitOf(u: Unit, foe: Vec2 | undefined, tick: number, last?: Gait): Gait {
  const g: Gait = last && tick >= last.at ? { ...last } : { running: false, since: -KEEPS_STEP, seen: { ...u.pos }, at: tick, held: false };
  if (u.animState !== "moving" || u.state === "dead") return { ...g, running: false, since: tick - KEEPS_STEP, seen: { ...u.pos }, at: tick };
  const ticks = tick - g.at;
  if (ticks >= LOOK_EVERY) {
    const share = dist(u.pos, g.seen) / ((u.moveSpeed * ticks) / TICK_RATE || 1);
    Object.assign(g, { seen: { ...u.pos }, at: tick, held: share < (g.held ? GETS_ON : HELD_UP) });
  }
  const charges = u.chargeTicks > 0 && !isFeared(u);
  const next = charges || (!g.held && wantsToRun(u, foe, g.running));
  if (next !== g.running && (charges || tick - g.since >= KEEPS_STEP)) Object.assign(g, { running: next, since: tick });
  return g;
}

function wantsToRun(u: Unit, foe: Vec2 | undefined, was: boolean): boolean {
  if (u.runTo || u.runsBack) return true;
  if (u.effects.some((e) => e.type === "slow")) return false;
  if (isFeared(u)) return true;
  if (!foe) return false;
  const toGo = dist(u.pos, foe) - u.range - u.radius * 0.5;
  return toGo > (was ? WALK_FROM : RUN_FROM);
}
