import { describe, expect, it } from "vitest";
import { GIANT_SWING_SEC, SWING_SEC, swingAt } from "@/engine/Swing";

const TICK = 0.05;
/** What is shown on every tick between two blows: a picture of the attack, or "-" for standing. */
function shown(every: number, hit: number, lasts = SWING_SEC): (number | "-")[] {
  const out: (number | "-")[] = [];
  for (let t = 0; t < Math.round(every / TICK); t++) {
    const now = swingAt(t * TICK, every, lasts, 1 - hit / 8);
    out.push(now.rest ? "-" : (Math.floor(now.phase * 8 + 1e-9) + hit) % 8);
  }
  return out;
}

describe("how long a blow takes", () => {
  it("fills the wait of whoever strikes often, as ever", () => {
    for (const every of [0.65, 0.85, 1, 1.2, 1.4]) {
      for (let t = 0; t < every; t += TICK) {
        const now = swingAt(t, every, SWING_SEC, 5 / 8);
        expect(now.rest).toBeNull();
        expect(now.phase).toBeCloseTo(t / every);
      }
    }
  });

  it("takes no longer than a blow should for the slow ones, who stand in between", () => {
    for (const hit of [3, 4, 5]) {
      for (const every of [1.5, 1.8, 2, 2.4, 2.6, 3.9]) {
        const s = shown(every, hit);
        const blow = s.filter((p) => p !== "-").length * TICK;
        expect(blow).toBeGreaterThan(SWING_SEC - 0.11);
        expect(blow).toBeLessThan(SWING_SEC + 0.11);
        // It lands in its own picture, comes down in order, stands once, and goes up in order.
        expect(s[0]).toBe(hit);
        const steps = s.filter((p, i) => p !== s[i - 1]);
        const down = Array.from({ length: 8 - hit }, (_, i) => hit + i);
        const up = Array.from({ length: hit }, (_, i) => i);
        expect(steps).toEqual([...down, "-", ...up]);
      }
    }
  });

  it("never stands for the blink of an eye", () => {
    for (let every = 0.3; every < 4; every += TICK) {
      for (const lasts of [SWING_SEC, GIANT_SWING_SEC]) {
        const stood = shown(every, 3, lasts).filter((p) => p === "-").length;
        if (stood) expect(stood).toBeGreaterThanOrEqual(5);
      }
    }
  });

  it("starts over when nobody has struck yet", () => {
    expect(swingAt(0, 0, SWING_SEC, 0.5)).toEqual({ phase: 0, rest: null });
  });
});
