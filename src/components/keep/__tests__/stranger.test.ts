// The stranger beside the gate (keep/stranger): every picture he is drawn from is one there is,
// none of them for a single eighth of a second and gone again, and his spot is on the wall.

import { describe, expect, it } from "vitest";
import { CLIPS, FLIES, FLIES_AT, GOES, GONE, leaning, leaving, PACE, talking, type Shot } from "../stranger";

const every = (sec: number, at: (t: number) => Shot | null): (Shot | null)[] => Array.from({ length: Math.round(sec * PACE) }, (_, i) => at(i / PACE));

describe("the stranger", () => {
  it("is only ever drawn from pictures there are", () => {
    for (const shot of [...every(120, leaning), ...every(60, talking), ...every(GONE, leaving)]) {
      expect(shot).not.toBeNull();
      expect(shot![1]).toBeGreaterThanOrEqual(0);
      expect(shot![1], shot![0]).toBeLessThan(CLIPS[shot![0]]);
    }
  });

  it("lifts his face before he throws, and once it is up it stays up while he is talked to", () => {
    const by = every(120, leaning).map((s) => s![0]);
    for (let i = 1; i < by.length; i++) if (by[i] === "toss" && by[i - 1] !== "toss") expect(by[i - 1]).toBe("look");
    expect(new Set(by)).toEqual(new Set(["idle", "look", "toss"]));
    expect(every(60, talking).some((s) => s![0] === "idle")).toBe(false);
  });

  it("throws the seal first, and is gone after the last of his flames", () => {
    expect(leaving(FLIES_AT - 0.01)![0]).toBe("toss");
    expect(leaving(FLIES_AT)).toEqual(["go", 0]);
    expect(leaving(GONE - 0.01)).toEqual(["go", GOES - 1]);
    expect(leaving(GONE)).toBeNull();
    expect(FLIES_AT + FLIES).toBeLessThan(GONE);
  });
});
