// Whoever Polymorph takes is drawn as a sheep, from the sheep's own pictures.

import { describe, expect, it } from "vitest";

const DIRS = ["e", "n", "ne", "nw", "s", "se", "sw", "w"];

describe("the sheep", () => {
  it("has a picture for everything it does, in all eight views, and none it does not need", async () => {
    const fs = await import("node:fs" as string);
    const dir = "public/sprites/pixel/";
    const sheep = JSON.parse(fs.readFileSync(dir + "manifest.json", "utf8")).sheep;
    // It breathes and it dies. It cannot walk or strike, so nothing is fetched for that.
    for (const kind of ["still", "idle", "death", "corpse"]) {
      expect(Object.keys(sheep[kind]).sort(), kind).toEqual(DIRS);
      for (const d of DIRS) expect(fs.existsSync(dir + (sheep[kind][d].file ?? sheep[kind][d])), `${kind} ${d}`).toBe(true);
    }
    for (const kind of ["walk", "attack", "walk_attack"]) expect(sheep[kind], kind).toEqual({});
  });
});
