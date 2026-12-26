// A battle waits until there is something to see, and never for good.
import { describe, expect, it } from "vitest";
import { FirstSight, MOST_WAIT_MS } from "@/hooks/firstSight";

describe("the start of a battle", () => {
  it("is not held up when everything is here", () => {
    expect(new FirstSight(() => true).holds(16)).toBe(false);
  });

  it("waits for its room and its fighters, and then never again", () => {
    let here = false;
    let begun = 0;
    const sight = new FirstSight(() => here, () => begun++);
    expect([sight.holds(16), sight.holds(16), begun]).toEqual([true, true, 0]);
    here = true;
    expect(sight.holds(16)).toBe(false);
    // The next room's pictures are none of its business.
    here = false;
    expect(sight.holds(16)).toBe(false);
    expect(begun).toBe(1);
  });

  it("begins anyway when they will not come", () => {
    const sight = new FirstSight(() => false);
    let ms = 0;
    while (sight.holds(100)) ms += 100;
    expect(ms).toBeLessThan(MOST_WAIT_MS);
    expect(ms).toBeGreaterThan(MOST_WAIT_MS - 200);
  });
});
