// A Killing Spree as it is seen: smoke where he goes, smoke where he comes out, and he looks at whoever he struck.
import { beforeEach, describe, expect, it } from "vitest";
import { HOP_TICKS, observeSpree, resetSpree, spreeFaces, spreeLeft, spreeSmoke } from "@/engine/SpreeFx";
import { dir8Index } from "@/assets/imageSprites";
import { createUnit } from "@/entities/createUnit";
import type { BattleSnapshot, Unit } from "@/types";

const ctx = {} as CanvasRenderingContext2D;
const snap = (tick: number, units: Unit[]) => ({ tick, units }) as unknown as BattleSnapshot;
const puffs = (now: number) => spreeSmoke(ctx, 1, now).length;

describe("the smoke of a Killing Spree", () => {
  beforeEach(resetSpree);
  const start = (at: { x: number; y: number }) => {
    const he = createUnit("outlaw", "player", { x: 100, y: 400 });
    const foe = createUnit("warrior", "enemy", at);
    Object.assign(he, { ultChargeMax: 100, spreeTicks: 60, spreeIndex: 0, spreeJumpTimer: HOP_TICKS - 1 });
    return { he, foe };
  };

  it("begins shortly before he goes, and another is there where he comes out", () => {
    const { he, foe } = start({ x: 340, y: 200 });
    observeSpree(snap(1, [he, foe]), 1, 0);
    expect(puffs(1)).toBe(0);
    he.spreeJumpTimer = 2;
    observeSpree(snap(9, [he, foe]), 1.4, 0);
    observeSpree(snap(10, [he, foe]), 1.45, 0);
    expect(puffs(1.45)).toBe(1);
    Object.assign(he, { pos: { x: 300, y: 200 }, spreeIndex: 1, spreeJumpTimer: HOP_TICKS - 1 });
    observeSpree(snap(12, [he, foe]), 1.55, 0);
    expect(puffs(1.55)).toBe(2);
    // He struck to his right, and looks there (not where he was going).
    expect(spreeFaces(he)).toBe(dir8Index(1, 0));
    expect(spreeLeft(he, 0)).toBe(HOP_TICKS);
    observeSpree(snap(60, [he, foe]), 4, 0);
    expect(puffs(4)).toBe(0);
  });

  it("is not there for one who stays beside the same one, or has no spree", () => {
    const { he, foe } = start({ x: 140, y: 400 });
    for (let t = 1; t < 30; t++) {
      he.spreeJumpTimer = HOP_TICKS - 1 - (t % HOP_TICKS);
      if (t % HOP_TICKS === 0) he.spreeIndex++;
      observeSpree(snap(t, [he, foe]), 1 + t / 20, 0);
      expect(puffs(1 + t / 20)).toBe(0);
    }
    he.spreeTicks = 0;
    observeSpree(snap(40, [he, foe]), 3, 0);
    expect([spreeFaces(he), puffs(3)]).toEqual([null, 0]);
  });
});
