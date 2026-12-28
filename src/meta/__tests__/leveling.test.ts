// Leveling module specs — pure math, so every assertion is exact. The pacing
// block encodes the design targets as an executable spec: if XP numbers get
// retuned, these tests say what the retune must still deliver.
import { describe, expect, it } from "vitest";
import {
  addXp,
  averageDeckLevel,
  grown,
  LEVEL_CAP,
  levelFromXp,
  levelStatMultipliers,
  nextRankAt,
  rankAt,
  STEADY_FROM,
  TOTAL_XP_CAP,
  totalXpForLevel,
  XP_REWARDS,
  xpForNext,
  xpIntoLevel,
  xpPay,
} from "@/meta/leveling";

/** XP for winning a floor once, per the reward formula. */
function winXp(floor: number): number {
  return XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * floor;
}

describe("level thresholds", () => {
  it("cumulative thresholds are exact and the cap is their top", () => {
    expect(totalXpForLevel(1)).toBe(0);
    expect(totalXpForLevel(2)).toBe(50);
    expect(totalXpForLevel(5)).toBe(500);
    expect(totalXpForLevel(10)).toBe(2250); // the old cap — now a waypoint
    expect(totalXpForLevel(20)).toBe(9500); // the Normal band's top
    expect(totalXpForLevel(30)).toBe(21750); // the cap until the road to 99: no save moves
    expect(totalXpForLevel(50)).toBe(73500);
    expect(totalXpForLevel(75)).toBe(227350);
    expect(totalXpForLevel(99)).toBe(508800);
    expect(LEVEL_CAP).toBe(99);
    expect(TOTAL_XP_CAP).toBe(totalXpForLevel(LEVEL_CAP));
  });

  it("levelFromXp lands exactly on thresholds and clamps at both ends", () => {
    expect(levelFromXp(0)).toBe(1);
    expect(levelFromXp(49)).toBe(1);
    expect(levelFromXp(50)).toBe(2);
    expect(levelFromXp(totalXpForLevel(9) - 1)).toBe(8);
    expect(levelFromXp(totalXpForLevel(9))).toBe(9);
    expect(levelFromXp(TOTAL_XP_CAP - 1)).toBe(LEVEL_CAP - 1);
    expect(levelFromXp(TOTAL_XP_CAP)).toBe(LEVEL_CAP);
    expect(levelFromXp(TOTAL_XP_CAP * 10)).toBe(LEVEL_CAP); // never exceeds cap
  });

  it("xpIntoLevel/xpForNext round-trip against the thresholds", () => {
    for (const total of [0, 49, 50, 137, 500, 1799, 1800, 2249]) {
      const level = levelFromXp(total);
      expect(xpIntoLevel(total)).toBe(total - totalXpForLevel(level));
      expect(xpForNext(total)).toBe(
        totalXpForLevel(level + 1) - totalXpForLevel(level)
      );
    }
    expect(xpForNext(TOTAL_XP_CAP)).toBeNull();
    expect(xpIntoLevel(TOTAL_XP_CAP)).toBe(0);
  });

  it("addXp clamps to the cap and never goes negative", () => {
    expect(addXp(0, 70)).toBe(70);
    expect(addXp(TOTAL_XP_CAP - 10, 70)).toBe(TOTAL_XP_CAP);
    expect(addXp(TOTAL_XP_CAP, 70)).toBe(TOTAL_XP_CAP);
    expect(addXp(-5, 0)).toBe(0);
    expect(addXp(10, -5)).toBe(10); // gains can't drain XP
  });
});

describe("level stat multipliers", () => {
  it("level 1 is the exact identity (unleveled play stays byte-identical)", () => {
    expect(levelStatMultipliers(1)).toEqual({ hp: 1, dmg: 1 });
  });

  it("grows +5% HP / +3% dmg per level up to 30, and 2% of what there is from there on", () => {
    const max = levelStatMultipliers(STEADY_FROM);
    expect(max.hp).toBeCloseTo(2.45, 10);
    expect(max.dmg).toBeCloseTo(1.87, 10);
    // Lv 10 — the old cap — is unchanged by the cap raise, so pre-v14 maxed
    // units keep their exact baked stats.
    for (const level of [31, 60, 99]) {
      const [a, b] = [levelStatMultipliers(level - 1), levelStatMultipliers(level)];
      expect(b.hp / a.hp).toBeCloseTo(1.02, 10);
      expect(b.dmg / a.dmg).toBeCloseTo(1.02, 10);
    }
    const lv10 = levelStatMultipliers(10);
    expect(lv10.hp).toBeCloseTo(1.45, 10);
    expect(lv10.dmg).toBeCloseTo(1.27, 10);
  });

  it("is strictly increasing (a level is never a no-op)", () => {
    for (let level = 2; level <= LEVEL_CAP; level++) {
      expect(levelStatMultipliers(level).hp).toBeGreaterThan(
        levelStatMultipliers(level - 1).hp
      );
      expect(levelStatMultipliers(level).dmg).toBeGreaterThan(
        levelStatMultipliers(level - 1).dmg
      );
    }
  });
});

describe("ability ranks", () => {
  it("come at 20, 40, 60, 80 and 99", () => {
    expect([1, 19, 20, 39, 40, 60, 80, 98, 99].map(rankAt)).toEqual([0, 0, 1, 1, 2, 3, 4, 4, 5]);
    expect([1, 20, 79, 80, 99].map(nextRankAt)).toEqual([20, 40, 80, 99, null]);
  });

  it("an amount goes with blows or with health, and a little with the rank", () => {
    expect(grown("hp", 32, 1)).toBe(32);
    expect(grown("dmg", 25, 1)).toBe(25);
    expect(grown("hp", 32, 30)).toBe(78);
    expect(grown("dmg", 25, 30)).toBe(47);
    expect(grown("hp", 32, 30, 1)).toBe(85);
  });
});

describe("pacing targets (executable design spec)", () => {
  // The RNG descent: a clearing run fights floors 1..B, with the boss lair at
  // a run-seeded B ∈ 5–10 (E[B] ≈ 6.5). The spec models a typical run at B=6.
  const MODELED_BOSS_DEPTH = 6;
  const runXp = (monsters: number) => {
    let total = 0;
    for (let f = 1; f <= MODELED_BOSS_DEPTH; f++) total += Math.round(winXp(f) * xpPay(monsters));
    return total;
  };
  /** The dungeon nearest under a warband's level, all three modes (Dungeon.levels). */
  const LEVELS = [1, 5, 10, 14, 18, 23, 28, 34, 35, 38, 41, 44, 47, 50, 54, 59, 60, 63, 66, 69, 72, 75, 79, 84];
  const runsTo = (goal: number): number => {
    let [xp, runs] = [0, 0];
    while (levelFromXp(xp) < goal) {
      const at = levelFromXp(xp);
      xp += runXp(LEVELS.filter((l) => l <= at).pop()!);
      runs++;
    }
    return runs;
  };

  it("one Normal Depths clearing run lands a fresh unit at level 3–5", () => {
    const level = levelFromXp(runXp(1));
    expect(level).toBeGreaterThanOrEqual(3);
    expect(level).toBeLessThanOrEqual(5);
  });

  // The user's pick, 2026-12-27: about 60 hours for one warband to 99. A run takes about
  // nine minutes and one in five is lost, so an hour is a little over five won ones.
  it("30 is early, and 99 a long way: some 330 runs won", () => {
    expect(runsTo(30)).toBeGreaterThan(25);
    expect(runsTo(30)).toBeLessThan(50);
    expect(runsTo(99)).toBeGreaterThan(280);
    expect(runsTo(99)).toBeLessThan(400);
  });

  it("losses pay a meaningful fraction so wall-bumping still progresses", () => {
    expect(XP_REWARDS.lossFrac).toBeGreaterThan(0);
    expect(XP_REWARDS.lossFrac).toBeLessThan(1);
  });
});

describe("averageDeckLevel (arena AI mirror)", () => {
  it("averages the deck's levels, rounding, with missing ids at level 1", () => {
    expect(averageDeckLevel([], {})).toBe(1);
    expect(averageDeckLevel(["a", "b"], {})).toBe(1);
    expect(averageDeckLevel(["a", "b"], { a: 5, b: 2 })).toBe(4); // 3.5 rounds up
    expect(averageDeckLevel(["a", "b", "c", "d"], { a: 30, b: 30, c: 30, d: 30 })).toBe(30);
    expect(averageDeckLevel(["a", "b", "c"], { a: 4 })).toBe(2);
  });
});
