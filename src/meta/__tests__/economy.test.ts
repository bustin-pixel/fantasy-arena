// Economy specs — the chest ladder. (Most economy numbers are exercised through
// the reward fold in rewards.test.ts; this covers bumpChestTier's edge.)
import { describe, expect, it } from "vitest";
import { bumpChestTier, CHEST_TIER_ORDER } from "@/meta/economy";
import { computeBattleRewards } from "@/meta/rewards";
import { makeItemKey } from "@/data/items";
import { ENDLESS_FINAL_WAVE } from "@/data/endless";

describe("bumpChestTier", () => {
  it("climbs and descends the ladder, clamped at both ends", () => {
    expect(bumpChestTier("wooden", 1)).toBe("silver");
    expect(bumpChestTier("gold", -1)).toBe("silver");
    expect(bumpChestTier("gold", 0)).toBe("gold");
    expect(bumpChestTier("wooden", -3)).toBe("wooden");
    expect(bumpChestTier("dragon", 3)).toBe("dragon");
  });

  it("leaves a tier that is off the ladder (legendary) exactly as it is", () => {
    // legendary is deliberately not in CHEST_TIER_ORDER; a bump used to read
    // its index as -1 and hand back the bottom of the ladder.
    expect(CHEST_TIER_ORDER).not.toContain("legendary");
    for (const steps of [-2, -1, 0, 1, 2, 5]) {
      expect(bumpChestTier("legendary", steps), `steps ${steps}`).toBe("legendary");
    }
  });

  it("a legendary Lucky Coin never downgrades the Endless wave-100 Reliquary", () => {
    // The coin's "upgrade a tier" roll lands about 1 time in 5 at 3 stars.
    const loadouts = { knight: { trinket: makeItemKey("lucky_coin", "legendary", 3) } };
    for (let seed = 1; seed <= 400; seed++) {
      const r = computeBattleRewards({
        mode: "endless",
        floor: 1,
        outcome: "defeat", // every endless run ends in a wipe or a retire
        unlockedUnits: ["knight"],
        chestSeed: (seed * 2654435761) >>> 0,
        deck: ["knight"],
        wavesSurvived: ENDLESS_FINAL_WAVE,
        bestWave: 0,
        itemLoadouts: loadouts,
      });
      expect(r.chest?.tier, `seed ${seed}`).toBe("legendary");
    }
  });
});
