// The puff of smoke round a polymorph: it comes both ways, and the body changes
// inside it, never in plain sight.

import { beforeEach, describe, expect, it } from "vitest";
import { isSheep, observeSheep, puffArea, resetSheep } from "@/engine/SheepFx";
import type { BattleSnapshot, Unit } from "@/types";

const unit = (uid: string, sheep: boolean, state = "idle") =>
  ({ uid, defId: "ogre", state, pos: { x: 200, y: 300 }, effects: sheep ? [{ type: "polymorph" }] : [] }) as unknown as Unit;
const see = (tick: number, now: number, ...units: Unit[]) => observeSheep({ tick, units } as unknown as BattleSnapshot, now);

beforeEach(resetSheep);

describe("SheepFx", () => {
  it("puffs, and changes the body a moment later, on the way in and on the way out", () => {
    let tick = 0;
    for (const sheep of [false, true, false]) {
      const [u, from] = [unit("a", sheep), 10 + tick * 0.5];
      see(++tick, from, u);
      if (tick === 1) {
        expect(puffArea(u)).toBeNull();
        expect(isSheep("a")).toBe(false);
        continue;
      }
      // The smoke is there at once; what is inside it is still the old body.
      expect(puffArea(u)).not.toBeNull();
      expect(isSheep("a")).toBe(!sheep);
      see(tick, from + 0.2, u);
      expect(puffArea(u)).not.toBeNull();
      expect(isSheep("a")).toBe(sheep);
      // And it clears.
      see(tick, from + 0.45, u);
      see(tick, from + 0.9, u);
      expect(puffArea(u)).toBeNull();
      expect(isSheep("a")).toBe(sheep);
      tick++;
    }
  });

  it("makes no smoke for a sheep that was one already, nor for one that dies", () => {
    see(5, 1, unit("a", true));
    expect(isSheep("a")).toBe(true);
    expect(puffArea(unit("a", true))).toBeNull();
    see(6, 1.05, unit("a", true, "dead"));
    expect(isSheep("a")).toBe(true);
    expect(puffArea(unit("a", true))).toBeNull();
    // Back from another screen, long after the spell ran out: nothing replays.
    see(200, 60, unit("a", false));
    expect(isSheep("a")).toBe(false);
    expect(puffArea(unit("a", false))).toBeNull();
  });
});
