// XP Stones: they bring the bench up to five levels behind the best unit, never past
// it, never the best one itself, and double XP keeps to the same line.
import { describe, expect, it } from "vitest";
import { XP_STONES, type StoneId } from "@/meta/economy";
import { levelFromXp, totalXpForLevel, xpPay, XP_REWARDS } from "@/meta/leveling";
import { applyStone, buyStone, payUnits, STONE_GAP, STONE_ORDER, stoneLevel, stonesOwned, stoneUse, type StoneSlice } from "@/meta/stones";
import { DUNGEONS } from "@/data/dungeons";

const base = (over: Partial<StoneSlice> = {}): StoneSlice => ({
  gold: 0,
  unlockedUnits: ["knight", "rogue", "archer"],
  unitXp: { knight: totalXpForLevel(30) },
  stones: {},
  xpBoost: {},
  ...over,
});
const all = { small: 9, large: 9, great: 9, double: 9 };
const LIMIT = totalXpForLevel(25);

describe("buying", () => {
  it("takes the gold, adds the stone, as often as there is gold for it", () => {
    let save = base({ gold: 1000 });
    for (let i = 0; i < 5; i++) save = buyStone(save, "small");
    expect(save.gold).toBe(0);
    expect(save.stones).toEqual({ small: 4 });
    expect(stonesOwned({ small: 4, double: 2 })).toBe(6);
  });

  it("does nothing when short, or for a stone there isn't", () => {
    const save = base({ gold: 4499 });
    expect(buyStone(save, "great")).toBe(save);
    expect(buyStone(save, "pebble" as StoneId)).toBe(save);
  });

  it("pays off to buy larger ones", () => {
    const rate = (id: StoneId) => XP_STONES[id].xp / XP_STONES[id].price;
    expect(rate("large")).toBeGreaterThan(rate("small"));
    expect(rate("great")).toBeGreaterThan(rate("large"));
  });

  it("makes double XP the better buy from the Wilds on, for whoever takes the unit along", () => {
    // Ten rooms won, at the floors a run has, against as much gold in Small Stones.
    const ten = (level: number) => 10 * (XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 3.75) * xpPay(level);
    const small = (XP_STONES.small.xp / XP_STONES.small.price) * XP_STONES.double.price;
    expect(ten(DUNGEONS.wilds.levels.normal)).toBeGreaterThan(small);
    expect(ten(DUNGEONS.depths.levels.hard)).toBeGreaterThan(small * 1.8);
  });
});

describe("using one", () => {
  it("gives its XP and is gone", () => {
    const save = applyStone(base({ stones: { small: 2 } }), "small", "rogue");
    expect(save.unitXp.rogue).toBe(1000);
    expect(save.stones.small).toBe(1);
    expect(save.unitXp.knight).toBe(totalXpForLevel(30));
  });

  it("stops five levels under the best unit, and says what is lost", () => {
    const save = base({ stones: all, unitXp: { knight: totalXpForLevel(30) + 90, rogue: LIMIT - 400 } });
    expect(stoneLevel(save.unitXp)).toBe(30 - STONE_GAP);
    expect(stoneUse(save, "small", "rogue")).toEqual({ xp: LIMIT, lost: 600 });
    const after = applyStone(save, "small", "rogue");
    expect(levelFromXp(after.unitXp.rogue)).toBe(25);
    for (const id of STONE_ORDER) {
      expect(stoneUse(after, id, "rogue"), id).toBeNull();
      expect(applyStone(after, id, "rogue"), id).toBe(after);
      expect(applyStone(after, id, "knight"), id).toBe(after);
    }
  });

  it("never carries the front unit, however many are used on the others", () => {
    let save = base({ stones: { great: 50 } });
    for (let i = 0; i < 50; i++) save = applyStone(save, "great", i % 2 ? "rogue" : "archer");
    expect([save.unitXp.rogue, save.unitXp.archer]).toEqual([LIMIT, LIMIT]);
    expect(stoneLevel(save.unitXp)).toBe(25);
    expect(save.stones.great).toBe(48);
  });

  it("does nothing on a new account, without a stone, or for a unit not owned", () => {
    const fresh = base({ stones: all, unitXp: {} });
    expect(applyStone(fresh, "small", "rogue")).toBe(fresh);
    const none = base();
    expect(applyStone(none, "small", "rogue")).toBe(none);
    const other = base({ stones: all });
    expect(applyStone(other, "small", "lich")).toBe(other);
  });

  it("adds ten rooms to whatever double XP is left", () => {
    let save = base({ stones: all, xpBoost: { rogue: 3 } });
    save = applyStone(save, "double", "rogue");
    expect(save.xpBoost).toEqual({ rogue: 13 });
    expect(save.unitXp.rogue).toBeUndefined();
  });
});

describe("double XP", () => {
  const deck = ["knight", "rogue"];

  it("pays the unit twice, one room of the ten each time, then is over", () => {
    let save = base({ xpBoost: { rogue: 2 } });
    for (let i = 0; i < 3; i++) save = { ...save, ...payUnits(save, deck, 50, true) };
    expect(save.unitXp.rogue).toBe(250);
    expect(save.unitXp.knight).toBe(totalXpForLevel(30) + 150);
    expect(save.xpBoost).toEqual({});
  });

  it("counts rooms won only", () => {
    const save = base({ xpBoost: { rogue: 2 } });
    const lost = payUnits(save, deck, 20, false);
    expect([lost.unitXp.rogue, lost.xpBoost, lost.extra]).toEqual([20, { rogue: 2 }, {}]);
  });

  it("keeps to the stones' limit, and no room is used up for nothing", () => {
    const near = base({ unitXp: { knight: totalXpForLevel(30), rogue: LIMIT - 70 }, xpBoost: { rogue: 5 } });
    const once = payUnits(near, deck, 50, true);
    expect([once.unitXp.rogue, once.xpBoost.rogue, once.extra.rogue]).toEqual([LIMIT, 4, 20]);
    const twice = payUnits(once, deck, 50, true);
    expect([twice.unitXp.rogue, twice.xpBoost.rogue, twice.extra.rogue]).toEqual([LIMIT + 50, 4, undefined]);
  });

  it("stays with a unit that is not along", () => {
    expect(payUnits(base({ xpBoost: { archer: 4 } }), deck, 50, true).xpBoost).toEqual({ archer: 4 });
  });
});
