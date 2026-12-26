// A small square shows a face, not the hat over it: everybody playable has a row
// in FACES, and it points into their head as they stand facing us.

import { describe, expect, it, vi } from "vitest";
import { DECKABLE_UNIT_IDS } from "@/data/units";
import { FACES } from "../sprites";
import { painted, reach, standing } from "./helpers";

vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

describe("faces in small squares", () => {
  it("are placed for every playable unit", () => {
    expect(DECKABLE_UNIT_IDS.filter((id) => !FACES[id])).toEqual([]);
  });

  it("lie well inside the head, with something of it on every side", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const { file, anchor } = standing(id);
      const { alpha } = painted(file);
      const { up, x = 0 } = FACES[id];
      const [cx, cy] = [anchor[0] + x, anchor[1] - up];
      for (let j = -3; j <= 3; j++) for (let i = -3; i <= 3; i++) expect(alpha(cx + i, cy + j), `${id} ${i},${j}`).toBeTruthy();
      // Below the top of whatever they wear, above the belt.
      expect(up, id).toBeLessThan(reach(id).up - 5);
      expect(up, id).toBeGreaterThan(22);
    }
  });
});
