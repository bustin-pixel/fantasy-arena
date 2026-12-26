import { describe, expect, it } from "vitest";
import { FIRE } from "@/boot/gate";
import { painted } from "@/components/keep/__tests__/helpers";

describe("the gate's fires", () => {
  const { alpha } = painted("boot/parts.png");
  const [x, y, w, h] = FIRE;
  const row = (r: number) => Array.from({ length: w }, (_, i) => alpha(x + i, r)).some(Boolean);
  // They were once cut off flat: air over every tip, and feet on the last row.
  it.each([0, 1, 2, 3])("shows picture %i whole", (n) => {
    expect(row(y + n * h)).toBe(false);
    expect(row(y + n * h + h - 2)).toBe(true);
  });
});
