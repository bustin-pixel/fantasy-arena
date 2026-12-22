// ============================================================================
// Is this device struggling? (pure; fed by components/PerfOffer)
// Watches the time between frames. If the game runs well under full speed for
// a sustained stretch, the player is offered Low graphics, once.
//
// Deliberately hard to trip: a single stutter, a tab switch or a slow first
// second must never raise it. It takes three windows IN A ROW averaging under
// ~38 frames a second, and it gives up after a few minutes of watching.
// ============================================================================

export const PERF = {
  /** One measuring window of continuous frames. */
  windowMs: 4000,
  /** A window is slow when its frames average longer than this (≈ 38 fps). */
  slowAvgMs: 26,
  /** A gap this long is the page being hidden or stalled, not a frame rate:
   *  the window starts over. */
  gapMs: 250,
  /** Slow windows in a row before it says so. */
  slowWindows: 3,
  /** Total watched time after which it stops for the session. */
  budgetMs: 180_000,
} as const;

export interface PerfWatch {
  /** Feed the time since the previous frame. "slow": struggling (reported
   *  once). "done": watched long enough without trouble. null: keep going. */
  sample(dtMs: number): "slow" | "done" | null;
}

export function createPerfWatch(): PerfWatch {
  let winMs = 0;
  let frames = 0;
  let slowRun = 0;
  let total = 0;
  let over = false;
  return {
    sample(dt) {
      if (over || !(dt > 0)) return null;
      if (dt > PERF.gapMs) {
        winMs = 0;
        frames = 0;
        return null;
      }
      winMs += dt;
      frames += 1;
      total += dt;
      if (winMs >= PERF.windowMs) {
        slowRun = winMs / frames > PERF.slowAvgMs ? slowRun + 1 : 0;
        winMs = 0;
        frames = 0;
        if (slowRun >= PERF.slowWindows) {
          over = true;
          return "slow";
        }
      }
      if (total >= PERF.budgetMs) {
        over = true;
        return "done";
      }
      return null;
    },
  };
}
