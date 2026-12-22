// The slow-device watcher must be hard to trip: it interrupts the player.
import { describe, expect, it } from "vitest";
import { PERF, createPerfWatch } from "@/meta/perfWatch";

/** Feed `ms` of frames `dt` apart; the first verdict it gives, if any. */
function run(w: ReturnType<typeof createPerfWatch>, dt: number, ms: number) {
  for (let t = 0; t < ms; t += dt) {
    const v = w.sample(dt);
    if (v) return v;
  }
  return null;
}

describe("perfWatch", () => {
  it("says nothing about a device at full speed, then stops watching", () => {
    const w = createPerfWatch();
    expect(run(w, 16.7, PERF.budgetMs - 1000)).toBeNull();
    expect(run(w, 16.7, 2000)).toBe("done");
    // Finished for the session: later slowness is not reported.
    expect(run(w, 40, 60_000)).toBeNull();
  });

  it("reports a device that stays slow, once", () => {
    const w = createPerfWatch();
    // Not before three whole windows have gone by.
    expect(run(w, 33, PERF.windowMs * PERF.slowWindows - 500)).toBeNull();
    expect(run(w, 33, 1000)).toBe("slow");
    expect(run(w, 33, 60_000)).toBeNull();
  });

  it("is not tripped by a slow patch that passes", () => {
    const w = createPerfWatch();
    for (let i = 0; i < 6; i++) {
      // Two slow windows, then a good one: never three in a row.
      expect(run(w, 33, PERF.windowMs * 2)).toBeNull();
      expect(run(w, 16.7, PERF.windowMs)).toBeNull();
    }
  });

  it("ignores gaps: a hidden or stalled page is not a frame rate", () => {
    const w = createPerfWatch();
    // A frame every second for a long time (a throttled background page).
    expect(run(w, 1000, 120_000)).toBeNull();
    // And a gap in the middle of a slow window throws that window away.
    for (let i = 0; i < 10; i++) {
      expect(run(w, 33, PERF.windowMs - 200)).toBeNull();
      expect(w.sample(PERF.gapMs + 1)).toBeNull();
    }
  });
});
