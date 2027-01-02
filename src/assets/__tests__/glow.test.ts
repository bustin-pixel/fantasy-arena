// The light round a body: an edge in the outer tone, then one in the inner as well, then the body too.
import { describe, expect, it } from "vitest";
import { light } from "@/assets/glow";

const W = 9;
/** One violet pixel in the middle of a picture nine broad. */
const dot = (): Uint8ClampedArray => {
  const d = new Uint8ClampedArray(W * W * 4);
  d.set([112, 70, 152, 255], (4 * W + 4) * 4);
  return d;
};
const at = (d: Uint8ClampedArray, x: number, y: number): string => (d[(y * W + x) * 4 + 3] ? [0, 1, 2].map((i) => d[(y * W + x) * 4 + i].toString(16).padStart(2, "0")).join("") : "-");
const tones = ["5eead4", "2a8c82"] as const;

describe("the light round a body", () => {
  it("is one edge at first, in the outer tone, and leaves the body alone", () => {
    const d = dot();
    light(d, W, { level: 1, tones });
    expect([at(d, 4, 4), at(d, 5, 4), at(d, 4, 3), at(d, 6, 4), at(d, 5, 5)]).toEqual(["704698", "2a8c82", "2a8c82", "-", "-"]);
  });
  it("then has the inner tone next to the body and the outer round that", () => {
    const d = dot();
    light(d, W, { level: 2, tones });
    expect([at(d, 4, 4), at(d, 5, 4), at(d, 6, 4), at(d, 5, 5), at(d, 7, 4)]).toEqual(["704698", "5eead4", "2a8c82", "2a8c82", "-"]);
  });
  it("and at its height the body is lit as well", () => {
    const d = dot();
    light(d, W, { level: 3, tones });
    expect(at(d, 4, 4)).toBe("6890b3");
  });
  it("does not run round the edge of the picture", () => {
    const d = new Uint8ClampedArray(W * W * 4);
    d.set([112, 70, 152, 255], (4 * W + 8) * 4);
    light(d, W, { level: 2, tones });
    expect([at(d, 0, 5), at(d, 0, 4), at(d, 7, 4)]).toEqual(["-", "-", "5eead4"]);
  });
});
