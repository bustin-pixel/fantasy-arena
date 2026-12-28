// Rewards module specs — everything here is pure and seeded, so the assertions
// are exact. Seeds that need a particular roll shape are FOUND deterministically
// (fixed scan range) rather than hardcoded, so number tuning doesn't break them.
import { describe, expect, it } from "vitest";
import {
  computeBattleRewards,
  computeTreasureRewards,
  rollChest,
  type ChestContent,
} from "@/meta/rewards";
import {
  BOSS_CHEST,
  bumpChestTier,
  CHEST_TIER_ORDER,
  ITEM_QUALITY_WEIGHTS,
  relicChance,
  ROOM_ITEM_CHANCE,
  LEGENDARY_CHEST_GOLD,
  LEGENDARY_CHEST_SHARDS,
  CHEST_GOLD_RANGE,
  CHEST_UNIT_CHANCE,
  DUPLICATE_GOLD,
  ENDLESS_GOLD,
  endlessMilestoneChestTier,
  freshMilestonesCrossed,
  GOLD_REWARDS,
  replayGoldFor,
  SHARD_CHEST_DRIP,
  SHARD_REWARDS,
  STARMETAL_BOSS_CHANCE,
  STARTER_UNIT_IDS,
  TIER_REWARDS,
  UNLOCK_PRICES,
  type ChestTier,
} from "@/meta/economy";
import { richChestBump, TREASURE_ROOM_TIERS } from "@/data/encounters";
import { TIER_IDS, type TierId } from "@/data/tiers";
import {
  BASE_LINES_BY_SLOT,
  ITEM_LINES,
  ITEM_SLOTS,
  signatureLineFor,
} from "@/data/items";
import { XP_REWARDS, xpPay } from "@/meta/leveling";
import { ENDLESS_FINAL_WAVE } from "@/data/endless";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { RARITY_ORDER } from "@/data/rarities";
import {
  questRequiredUnits,
  questUnlockIds,
  rareSpawnQuestForFloor,
} from "@/data/depths";
import {
  bossChestTierFor,
  DUNGEON_IDS,
  DUNGEONS,
  milestoneUnlocksFor,
  QUEST_LOCKED_UNITS,
  getDungeon,
} from "@/data/dungeons";

const NO_UNITS: string[] = [];
const itemEntries = (contents: ChestContent[]) =>
  contents.filter(
    (c): c is Extract<ChestContent, { kind: "item" }> => c.kind === "item"
  );
const ALL_UNITS = [...DECKABLE_UNIT_IDS];

/** First seed in a fixed range whose chest contents satisfy the predicate.
 *  Deterministic: the scan order never changes. */
function findSeed(
  tier: ChestTier,
  unlocked: readonly string[],
  pred: (contents: ChestContent[]) => boolean
): number {
  for (let seed = 1; seed <= 5000; seed++) {
    if (pred(rollChest(seed, tier, unlocked))) return seed;
  }
  throw new Error("no seed in scan range satisfied the predicate");
}

describe("rollChest", () => {
  it("is deterministic: same seed + inputs → identical contents", () => {
    expect(rollChest(1234, "gold", NO_UNITS)).toEqual(
      rollChest(1234, "gold", NO_UNITS)
    );
    expect(rollChest(987654, "wooden", ALL_UNITS)).toEqual(
      rollChest(987654, "wooden", ALL_UNITS)
    );
  });

  it("always contains one gold entry within the tier's range", () => {
    for (const tier of Object.keys(CHEST_GOLD_RANGE) as ChestTier[]) {
      const [min, max] = CHEST_GOLD_RANGE[tier];
      for (let seed = 1; seed <= 200; seed++) {
        const gold = rollChest(seed, tier, NO_UNITS).filter(
          (c) => c.kind === "gold"
        );
        expect(gold).toHaveLength(1);
        const amount = (gold[0] as { amount: number }).amount;
        expect(amount).toBeGreaterThanOrEqual(min);
        expect(amount).toBeLessThanOrEqual(max);
      }
    }
  });

  it("can roll a unit, and can roll no unit (both outcomes reachable)", () => {
    const withUnit = findSeed("gold", NO_UNITS, (c) =>
      c.some((e) => e.kind === "unit")
    );
    const withoutUnit = findSeed("gold", NO_UNITS, (c) =>
      c.every((e) => e.kind === "gold")
    );
    // Re-assert on the found seeds so the test reads as exact expectations.
    expect(rollChest(withUnit, "gold", NO_UNITS).some((e) => e.kind === "unit")).toBe(true);
    expect(rollChest(withoutUnit, "gold", NO_UNITS)).toHaveLength(1);
  });

  it("converts already-owned unit drops to the rarity's duplicate gold", () => {
    const seed = findSeed("gold", NO_UNITS, (c) =>
      c.some((e) => e.kind === "unit")
    );
    const asNew = rollChest(seed, "gold", NO_UNITS);
    const asOwned = rollChest(seed, "gold", ALL_UNITS);
    const unit = asNew.find(
      (e): e is Extract<ChestContent, { kind: "unit" }> => e.kind === "unit"
    )!;
    const dup = asOwned.find(
      (e): e is Extract<ChestContent, { kind: "duplicate" }> =>
        e.kind === "duplicate"
    )!;
    expect(dup.unitId).toBe(unit.unitId);
    expect(dup.gold).toBe(DUPLICATE_GOLD[getUnitDef(unit.unitId).rarity]);
  });

  it("unit drops only reference deckable units", () => {
    for (let seed = 1; seed <= 500; seed++) {
      for (const entry of rollChest(seed, "gold", NO_UNITS)) {
        if (entry.kind === "unit") {
          expect(DECKABLE_UNIT_IDS).toContain(entry.unitId);
        }
      }
    }
  });

  it("never drops quest-locked units (they're earned by their quest, not chests)", () => {
    for (const tier of Object.keys(CHEST_UNIT_CHANCE) as ChestTier[]) {
      for (let seed = 1; seed <= 500; seed++) {
        for (const entry of rollChest(seed, tier, NO_UNITS)) {
          if (entry.kind === "unit" || entry.kind === "duplicate") {
            expect(QUEST_LOCKED_UNITS.has(entry.unitId)).toBe(false);
          }
        }
      }
    }
  });
});

describe("computeBattleRewards — rare-spawn quest unlock", () => {
  const quest = rareSpawnQuestForFloor(5)!; // slime → slime_knight, requires knight
  const base = { unlockedUnits: NO_UNITS, chestSeed: 42 };

  it("slaying the rare spawn while fielding the required unit unlocks its purchase", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor, outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
    });
    expect(r.questUnlocks).toEqual(questUnlockIds(quest));
  });

  it("counts even on a loss — clear it during the floor", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor, outcome: "defeat",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
    });
    expect(r.questUnlocks).toEqual(questUnlockIds(quest));
  });

  it("no unlock without the required unit, without the kill, or on the wrong floor", () => {
    const noKnight = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor, outcome: "victory",
      deck: NO_UNITS, slain: [quest.spawnId],
    });
    const noKill = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor, outcome: "victory",
      deck: questRequiredUnits(quest), slain: NO_UNITS,
    });
    const wrongFloor = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor + 1, outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
    });
    expect(noKnight.questUnlocks).toBeUndefined();
    expect(noKill.questUnlocks).toBeUndefined();
    expect(wrongFloor.questUnlocks).toBeUndefined();
  });

  it("doesn't re-announce once already unlocked or owned", () => {
    const already = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor, outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
      questUnlocks: questUnlockIds(quest),
    });
    const owned = computeBattleRewards({
      ...base, mode: "depths", floor: quest.floor, outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
      unlockedUnits: questUnlockIds(quest),
    });
    expect(already.questUnlocks).toBeUndefined();
    expect(owned.questUnlocks).toBeUndefined();
  });

  it("arena never triggers a quest unlock (Depths only)", () => {
    const r = computeBattleRewards({
      ...base, mode: "solo", floor: quest.floor, outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
    });
    expect(r.questUnlocks).toBeUndefined();
  });
});

describe("computeBattleRewards — themed dungeon quest (The Bonefields)", () => {
  const dungeon = getDungeon("bonefields");
  const quest = dungeon.quest!; // lich → necromancer, requires fire_mage, floor 3
  const base = { unlockedUnits: NO_UNITS, chestSeed: 7 };

  it("slaying the rare Lich with a Fire Mage fielded unlocks the Necromancer", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "bonefields", floor: quest.floor,
      outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
    });
    expect(r.questUnlocks).toEqual(["necromancer"]);
  });

  it("a different dungeon's catalyst does NOT fire here (dungeon-scoped quests)", () => {
    // The Slime is the Depths catalyst; slaying it inside The Bonefields is inert.
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "bonefields", floor: quest.floor,
      outcome: "victory",
      deck: ["knight"], slain: ["slime"],
    });
    expect(r.questUnlocks).toBeUndefined();
  });

  it("its boss lair drops a gold chest (a deep boss), not silver", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "bonefields", floor: dungeon.floors,
      outcome: "victory", isBoss: true, // first boss kill → the clear chest
    });
    expect(r.chest?.tier).toBe("gold");
  });
});

describe("computeBattleRewards — any-of quest anchors (The Rogue's Den)", () => {
  // The Silencer quest accepts ANY stealth unit: Assassin, Rogue, or Trickster.
  const quest = getDungeon("rogues_den").quest!;
  const base = { unlockedUnits: NO_UNITS, chestSeed: 7 };
  const run = (deck: string[]) =>
    computeBattleRewards({
      ...base, mode: "depths", dungeonId: "rogues_den", floor: quest.floor,
      outcome: "victory",
      deck, slain: [quest.spawnId],
    });

  it("each stealth unit alone satisfies the quest", () => {
    for (const id of questRequiredUnits(quest)) {
      expect(run([id]).questUnlocks).toEqual(["outlaw"]);
    }
    expect(questRequiredUnits(quest)).toEqual(["assassin", "rogue", "trickster"]);
  });

  it("a deck with no stealth unit earns nothing", () => {
    expect(run(["knight", "mage"]).questUnlocks).toBeUndefined();
  });
});

describe("computeBattleRewards — dual-payout quest (The Sealed Vault)", () => {
  // Felling the Archmage with a Knight fielded unlocks BOTH the Aegis Knight
  // and the Archmage himself; each drops out of the announcement independently
  // once unlocked/owned.
  const quest = getDungeon("sealed_vault").quest!;
  const base = { unlockedUnits: NO_UNITS, chestSeed: 7 };
  const run = (over: Partial<Parameters<typeof computeBattleRewards>[0]> = {}) =>
    computeBattleRewards({
      ...base, mode: "depths", dungeonId: "sealed_vault", floor: quest.floor,
      outcome: "victory",
      deck: questRequiredUnits(quest), slain: [quest.spawnId],
      ...over,
    });

  it("one kill pays out both unlocks", () => {
    expect(questUnlockIds(quest)).toEqual(["aegis_knight", "archmage"]);
    expect(run().questUnlocks).toEqual(["aegis_knight", "archmage"]);
  });

  it("an already-earned half drops out; a fully-earned quest announces nothing", () => {
    expect(run({ questUnlocks: ["aegis_knight"] }).questUnlocks).toEqual([
      "archmage",
    ]);
    expect(run({ unlockedUnits: ["archmage"] }).questUnlocks).toEqual([
      "aegis_knight",
    ]);
    expect(
      run({ questUnlocks: ["aegis_knight", "archmage"] }).questUnlocks
    ).toBeUndefined();
  });
});

describe("computeBattleRewards — boss chest ladder (chain capstones)", () => {
  const base = { unlockedUnits: NO_UNITS, chestSeed: 7 };
  const bossTier = (dungeonId: string) =>
    computeBattleRewards({
      ...base,
      mode: "depths",
      dungeonId,
      floor: getDungeon(dungeonId).floors,
      outcome: "victory",
      isBoss: true,
    }).chest?.tier;

  it("mid-chain dungeons pay gold; the two capstones pay arcane and dragon", () => {
    expect(bossTier("wilds")).toBe("gold");
    expect(bossTier("overgrowth")).toBe("gold");
    expect(bossTier("sealed_vault")).toBe("gold");
    expect(bossTier("deep_forge")).toBe("arcane");
    expect(bossTier("eclipse_spire")).toBe("dragon");
  });

  it("bossChestTierFor grades the whole ladder and defaults to gold", () => {
    expect(bossChestTierFor("depths")).toBe("silver");
    expect(bossChestTierFor("bonefields")).toBe("gold");
    expect(bossChestTierFor("deep_forge")).toBe("arcane");
    expect(bossChestTierFor("eclipse_spire")).toBe("dragon");
    expect(bossChestTierFor("some_future_dungeon")).toBe("gold");
  });
});

describe("computeBattleRewards — the reward matrix", () => {
  const base = {
    unlockedUnits: NO_UNITS,
    chestSeed: 42,
  };

  it("an ordinary floor pays 50 + 15×floor gold + a wooden chest — never a first clear", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
    });
    expect(r.gold).toBe(95);
    expect(r.chest?.tier).toBe("wooden");
    expect(r.chest?.seed).toBe(42);
    expect(r.chest?.contents).toEqual(rollChest(42, "wooden", NO_UNITS));
    // Only the lair pays out: a floor's NUMBER earns no clear and no shards.
    expect(r.firstClear).toBe(false);
    expect(r.shards).toBe(0);
  });

  it("the Depths lair's first kill: 50 + 15×floor gold, silver chest, the clear + its shards", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: 5, outcome: "victory", isBoss: true,
    });
    expect(r.gold).toBe(125);
    expect(r.chest?.tier).toBe("silver");
    expect(r.firstClear).toBe(true);
    expect(r.shards).toBe(TIER_REWARDS.normal.shardsBossFirstClear);
  });

  it("a capstone's first kill pays the capstone shard rate", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "eclipse_spire", floor: 5,
      outcome: "victory", isBoss: true,
    });
    expect(r.shards).toBe(TIER_REWARDS.normal.shardsBossFirstClearCapstone);
  });

  it("ordinary floors pay the same whether or not the dungeon is already cleared", () => {
    // The run model has no per-floor high-water mark: only the lair tracks a
    // clear, so re-descending a beaten dungeon's floors pays full freight.
    const fresh = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
      bossCleared: false,
    });
    const again = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
      bossCleared: true,
    });
    expect(again).toEqual(fresh);
    expect(again.gold).toBe(95);
    expect(again.chest?.tier).toBe("wooden");
  });

  it("a cleared dungeon's lair drops to replay gold + FULL floor XP, no clear", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: 5, outcome: "victory",
      isBoss: true, bossCleared: true, chestSeed: 42,
    });
    expect(r.gold).toBe(replayGoldFor(getDungeon("depths").levels.normal));
    expect(r.xp).toBe(
      XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 5
    );
    expect(r.firstClear).toBe(false);
    expect(r.shards).toBe(0);
  });

  it("a boss beaten before leaves the chest of the mode, in every dungeon, with a piece in it", () => {
    for (const dungeonId of DUNGEON_IDS)
      for (const tier of TIER_IDS)
        for (let seed = 1; seed <= 20; seed++) {
          const { chest } = computeBattleRewards({
            ...base, mode: "depths", dungeonId, floor: 5, tier,
            outcome: "victory", isBoss: true, bossCleared: true, chestSeed: seed,
          });
          expect(chest!.tier, dungeonId + tier).toBe(BOSS_CHEST[tier]);
          expect(itemEntries(chest!.contents).length).toBeGreaterThanOrEqual(1);
        }
  });

  it("an ordinary room seldom holds a piece past Normal, and bad luck there counts for nothing", () => {
    const share = (tier: TierId, itemPity = 0) => {
      let n = 0;
      for (let seed = 1; seed <= 3000; seed++)
        n += itemEntries(computeBattleRewards({
          ...base, mode: "depths", dungeonId: "wilds", floor: 2, tier, itemPity, outcome: "victory", chestSeed: seed * 7919,
        }).chest!.contents).length ? 1 : 0;
      return n / 3000;
    };
    expect(share("normal")).toBeGreaterThan(0.4);
    for (const tier of ["hard", "elite"] as const) {
      expect(share(tier)).toBeGreaterThan(ROOM_ITEM_CHANCE / 2);
      expect(share(tier)).toBeLessThan(ROOM_ITEM_CHANCE * 2);
      expect(share(tier, 99)).toBe(share(tier));
    }
    expect(share("normal", 99)).toBe(1);
  });

  it("a dungeon boss carries Starmetal about once in a hundred kills, first or replay", () => {
    const N = 20000;
    for (const bossCleared of [false, true]) {
      let found = 0;
      for (let seed = 1; seed <= N; seed++) {
        const r = computeBattleRewards({ ...base, mode: "depths", floor: 5, outcome: "victory", isBoss: true, bossCleared, chestSeed: seed * 7919 });
        if (r.starmetal !== undefined) {
          expect(r.starmetal).toBe(1);
          found++;
        }
      }
      expect(STARMETAL_BOSS_CHANCE).toBe(1 / 300);
      expect(found / N).toBeGreaterThan(0.002);
      expect(found / N).toBeLessThan(0.0052);
    }
  });

  it("nothing but a beaten boss ever pays Starmetal", () => {
    for (let seed = 1; seed <= 3000; seed++) {
      const input = { ...base, floor: 5, chestSeed: seed };
      for (const r of [
        computeBattleRewards({ ...input, mode: "depths", outcome: "victory", isBoss: false }),
        computeBattleRewards({ ...input, mode: "depths", outcome: "defeat", isBoss: true }),
        computeBattleRewards({ ...input, mode: "solo", outcome: "victory" }),
      ]) expect(r).not.toHaveProperty("starmetal");
    }
  });

  it("depths defeat and draw both pay the consolation + fractional XP, no chest", () => {
    const winXp = XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 3;
    for (const outcome of ["defeat", "draw"] as const) {
      const r = computeBattleRewards({
        ...base, mode: "depths", floor: 3, outcome,
      });
      expect(r).toEqual({
        gold: GOLD_REWARDS.depthsLoss,
        xp: Math.round(XP_REWARDS.lossFrac * winXp),
        chest: null,
        shards: 0,
        firstClear: false,
      });
    }
  });

  it("arena win: flat gold + wooden chest", () => {
    const r = computeBattleRewards({
      ...base, mode: "solo", floor: 1, outcome: "victory",
    });
    expect(r.gold).toBe(GOLD_REWARDS.arenaWin);
    expect(r.chest?.tier).toBe("wooden");
    expect(r.firstClear).toBe(false);
  });

  it("arena loss/draw: consolation gold, never zero", () => {
    for (const outcome of ["defeat", "draw"] as const) {
      const r = computeBattleRewards({
        ...base, mode: "solo", floor: 1, outcome,
      });
      expect(r.gold).toBe(GOLD_REWARDS.arenaLoss);
      expect(r.gold).toBeGreaterThan(0);
      expect(r.chest).toBeNull();
    }
  });

  it("pvp yields nothing (scaffold only)", () => {
    for (const outcome of ["victory", "defeat", "draw"] as const) {
      expect(
        computeBattleRewards({ ...base, mode: "pvp", floor: 1, outcome })
      ).toEqual({ gold: 0, xp: 0, chest: null, shards: 0, firstClear: false });
    }
  });

  it("XP scales with the floor fought (win) and arena pays its flat rates", () => {
    const floor5 = computeBattleRewards({
      ...base, mode: "depths", floor: 5, outcome: "victory", isBoss: true,
    });
    expect(floor5.xp).toBe(
      XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 5
    );
    const win = computeBattleRewards({
      ...base, mode: "solo", floor: 1, outcome: "victory",
    });
    const loss = computeBattleRewards({
      ...base, mode: "solo", floor: 1, outcome: "defeat",
    });
    expect(win.xp).toBe(XP_REWARDS.arenaWin);
    expect(loss.xp).toBe(XP_REWARDS.arenaLoss);
  });

  it("is deterministic end to end", () => {
    const input = {
      ...base, mode: "depths" as const, floor: 5,
      outcome: "victory" as const, isBoss: true,
    };
    expect(computeBattleRewards(input)).toEqual(computeBattleRewards(input));
  });
});

describe("economy data sanity (guards designer typos)", () => {
  it("every dungeon gift grants a non-starter, non-quest-locked deckable unit on a real floor", () => {
    for (const dungeonId of DUNGEON_IDS) {
      const dungeon = getDungeon(dungeonId); // throws on an unknown dungeon id
      for (const [floorStr, unitId] of Object.entries(
        milestoneUnlocksFor(dungeonId)
      )) {
        const floor = Number(floorStr);
        expect(floor).toBeGreaterThanOrEqual(1);
        expect(floor).toBeLessThanOrEqual(dungeon.floors);
        expect(DECKABLE_UNIT_IDS).toContain(unitId);
        expect(STARTER_UNIT_IDS).not.toContain(unitId); // gifts aren't already-owned
        expect(QUEST_LOCKED_UNITS.has(unitId)).toBe(false); // legendaries stay quest-locked
      }
    }
  });

  it("every quest's required unit is a starter or gifted before that dungeon's quest", () => {
    // Units the player is guaranteed to own by the time they can attempt a
    // dungeon's fusion quest: the starters, this dungeon's gifts BELOW the quest
    // floor, and every gift from the gate-ancestors (fully cleared to progress
    // — you can't reach a gate floor without clearing the earlier floors).
    const ownableBefore = (
      dungeon: ReturnType<typeof getDungeon>
    ): Set<string> => {
      const owned = new Set<string>(STARTER_UNIT_IDS);
      const qFloor = dungeon.quest?.floor ?? dungeon.floors;
      for (const [fStr, u] of Object.entries(milestoneUnlocksFor(dungeon.id))) {
        if (Number(fStr) < qFloor) owned.add(u);
      }
      let cur = dungeon;
      const seen = new Set<string>();
      while (cur.gate && !seen.has(cur.gate.dungeonId)) {
        seen.add(cur.gate.dungeonId);
        const anc = getDungeon(cur.gate.dungeonId);
        for (const u of Object.values(milestoneUnlocksFor(anc.id))) owned.add(u);
        cur = anc;
      }
      return owned;
    };
    for (const dungeon of Object.values(DUNGEONS)) {
      if (!dungeon.quest) continue;
      const ownable = ownableBefore(dungeon);
      const reqs = questRequiredUnits(dungeon.quest); // any-of
      expect(reqs.some((id) => ownable.has(id))).toBe(true);
    }
  });

  it("every dungeon's rare-spawn quest is valid (real catalyst on a real floor; deckable, non-starter, quest-locked reward)", () => {
    for (const dungeon of Object.values(DUNGEONS)) {
      const quest = dungeon.quest;
      if (!quest) continue;
      expect(quest.floor).toBeGreaterThanOrEqual(1);
      // The catalyst must appear on a real floor of ITS OWN dungeon.
      expect(quest.floor).toBeLessThanOrEqual(dungeon.floors);
      expect(quest.chance).toBeGreaterThan(0);
      expect(quest.chance).toBeLessThanOrEqual(1);
      expect(quest.price).toBeGreaterThan(0);
      expect(quest.hint.trim().length).toBeGreaterThan(0);
      // The rare enemy and the required unit must be real unit defs.
      expect(getUnitDef(quest.spawnId).id).toBe(quest.spawnId);
      // Every unit that can satisfy the quest must be a real deckable unit.
      expect(questRequiredUnits(quest).length).toBeGreaterThan(0);
      for (const id of questRequiredUnits(quest)) {
        expect(DECKABLE_UNIT_IDS).toContain(id);
      }
      // Every reward must be a deckable non-starter (earned, not started with)
      // and quest-locked (excluded from chests / grandfathering).
      expect(questUnlockIds(quest).length).toBeGreaterThan(0);
      for (const id of questUnlockIds(quest)) {
        expect(DECKABLE_UNIT_IDS).toContain(id);
        expect(STARTER_UNIT_IDS).not.toContain(id);
        expect(QUEST_LOCKED_UNITS.has(id)).toBe(true);
      }
    }
  });

  it("prices, duplicate gold, and chest tables cover every rarity/tier", () => {
    for (const rarity of RARITY_ORDER) {
      expect(UNLOCK_PRICES[rarity]).toBeGreaterThan(0);
      expect(DUPLICATE_GOLD[rarity]).toBeGreaterThan(0);
      expect(DUPLICATE_GOLD[rarity]).toBeLessThan(UNLOCK_PRICES[rarity]);
    }
    const tiers = Object.keys(CHEST_GOLD_RANGE) as ChestTier[];
    let prevMax = 0;
    let prevChance = -1;
    for (const tier of tiers) {
      const [min, max] = CHEST_GOLD_RANGE[tier];
      expect(min).toBeGreaterThan(0);
      expect(max).toBeGreaterThanOrEqual(min);
      expect(CHEST_UNIT_CHANCE[tier]).toBeGreaterThanOrEqual(0);
      expect(CHEST_UNIT_CHANCE[tier]).toBeLessThanOrEqual(1);
      // Tiers are declared in ascending order — better tier, better loot. Gold
      // must strictly climb; the unit chance only has to not go BACKWARDS,
      // because it is a probability that saturated at 1.0 back at dragon — a
      // guaranteed unit cannot become more guaranteed.
      expect(min).toBeGreaterThan(prevMax);
      expect(CHEST_UNIT_CHANCE[tier]).toBeGreaterThanOrEqual(prevChance);
      prevMax = max;
      prevChance = CHEST_UNIT_CHANCE[tier];
    }
  });
});

describe("endless rewards", () => {
  const base = {
    mode: "endless" as const,
    floor: 1,
    outcome: "defeat" as const,
    unlockedUnits: NO_UNITS,
    highestClearedFloor: 0,
    chestSeed: 42,
  };

  it("pays base + perWave gold regardless of the (always) defeat outcome", () => {
    const r = computeBattleRewards({ ...base, wavesSurvived: 7, bestWave: 0 });
    expect(r.gold).toBe(ENDLESS_GOLD.base + ENDLESS_GOLD.perWave * 7);
    expect(r.xp).toBe(XP_REWARDS.endlessBase + XP_REWARDS.endlessPerWave * 7);
  });

  it("pays the same on a capstone VICTORY as on a defeat", () => {
    // Endless rewards have always been outcome-independent; wave 100 introduced
    // the first endless "victory", so pin that it didn't change the payout.
    const win = computeBattleRewards({
      ...base, outcome: "victory", wavesSurvived: 40, bestWave: 0,
    });
    const loss = computeBattleRewards({ ...base, wavesSurvived: 40, bestWave: 0 });
    expect(win.gold).toBe(loss.gold);
    expect(win.xp).toBe(loss.xp);
    expect(win.chest?.tier).toBe(loss.chest?.tier);
  });

  it("clearing the capstone wave pays the Legendary Reliquary, every time", () => {
    // Repeatable by design: at ~3.5% of runs even at max power it can't be
    // farmed, so a fresh run and a hundredth one both pay it.
    const first = computeBattleRewards({
      ...base, wavesSurvived: ENDLESS_FINAL_WAVE, bestWave: 0,
    });
    const repeat = computeBattleRewards({
      ...base, wavesSurvived: ENDLESS_FINAL_WAVE, bestWave: ENDLESS_FINAL_WAVE,
    });
    expect(first.chest?.tier).toBe("legendary");
    expect(repeat.chest?.tier).toBe("legendary"); // no milestone gating
    // …and it supersedes the milestone chest rather than stacking.
    const below = computeBattleRewards({
      ...base, wavesSurvived: ENDLESS_FINAL_WAVE - 1, bestWave: 0,
    });
    expect(below.chest?.tier).not.toBe("legendary");
  });

  it("the Reliquary guarantees a legendary relic CHOICE, 2500 gold and 250 shards", () => {
    // Seed-independent: the whole point of the capstone is that it never
    // disappoints, so sweep a spread of seeds rather than trusting one.
    for (const chestSeed of [1, 42, 1337, 90210, 5555]) {
      const r = computeBattleRewards({
        ...base, chestSeed, wavesSurvived: ENDLESS_FINAL_WAVE, bestWave: 0,
      });
      const contents = r.chest!.contents;
      const gold = contents.find((c) => c.kind === "gold");
      const choice = contents.find((c) => c.kind === "item_choice");
      const shards = contents.find((c) => c.kind === "shards");
      expect(gold).toMatchObject({ amount: LEGENDARY_CHEST_GOLD });
      expect(shards).toMatchObject({ amount: LEGENDARY_CHEST_SHARDS });
      // The relic is offered, not rolled: one line per slot, so the three are
      // always distinct and never three trinkets.
      expect(choice).toMatchObject({ quality: "legendary" });
      const options = (choice as { options: string[] }).options;
      expect(options).toHaveLength(ITEM_SLOTS.length);
      expect(new Set(options).size).toBe(ITEM_SLOTS.length);
      for (const [i, slot] of ITEM_SLOTS.entries()) {
        expect(BASE_LINES_BY_SLOT[slot]).toContain(options[i]);
      }
      // A plain `item` would mean the choice regressed to a single roll.
      expect(contents.some((c) => c.kind === "item")).toBe(false);
    }
  });

  it("no chest bump can ever climb INTO the legendary tier", () => {
    // The tier is excluded from CHEST_TIER_ORDER on purpose: an Elite boss
    // bumps +2 off dragon, and must clamp there rather than handing out the
    // capstone chest routinely.
    expect(bumpChestTier("dragon", 1)).toBe("dragon");
    expect(bumpChestTier("dragon", 5)).toBe("dragon");
    expect(bumpChestTier("arcane", 2)).toBe("dragon");
    expect(CHEST_TIER_ORDER).not.toContain("legendary");
  });

  it("flags a new best wave via firstClear", () => {
    expect(computeBattleRewards({ ...base, wavesSurvived: 9, bestWave: 6 }).firstClear).toBe(true);
    expect(computeBattleRewards({ ...base, wavesSurvived: 4, bestWave: 6 }).firstClear).toBe(false);
  });

  it("drops a milestone chest only when a NEW 5-wave milestone is crossed", () => {
    // First run to wave 5 → a silver chest.
    expect(computeBattleRewards({ ...base, wavesSurvived: 5, bestWave: 0 }).chest?.tier).toBe("silver");
    // Wave 4 has crossed no milestone → no chest.
    expect(computeBattleRewards({ ...base, wavesSurvived: 4, bestWave: 0 }).chest).toBeNull();
    // Already banked wave 5 before; reaching 7 stays in the same milestone → none.
    expect(computeBattleRewards({ ...base, wavesSurvived: 7, bestWave: 5 }).chest).toBeNull();
    // Pushing from best 7 to 12 crosses the 10 milestone → gold.
    expect(computeBattleRewards({ ...base, wavesSurvived: 12, bestWave: 7 }).chest?.tier).toBe("gold");
  });
});

describe("endlessMilestoneChestTier", () => {
  it("returns the fresh milestone tier, or null when none is newly crossed", () => {
    expect(endlessMilestoneChestTier(0, 4)).toBeNull();
    expect(endlessMilestoneChestTier(0, 5)).toBe("silver");
    expect(endlessMilestoneChestTier(5, 9)).toBeNull(); // still in the 5-milestone
    expect(endlessMilestoneChestTier(7, 10)).toBe("gold");
    expect(endlessMilestoneChestTier(14, 15)).toBe("gold");
    expect(endlessMilestoneChestTier(15, 22)).toBe("arcane");
  });
});

// ---------------------------------------------------------------------------
// Items & Soul Shards
// ---------------------------------------------------------------------------

describe("rollChest — item drops", () => {

  it("is deterministic with opts, and no-signature opts change nothing", () => {
    expect(rollChest(777, "gold", NO_UNITS, { dungeonId: "wilds" })).toEqual(
      rollChest(777, "gold", NO_UNITS, { dungeonId: "wilds" })
    );
    // "depths" has no signature line → identical to the no-opts roll.
    expect(rollChest(777, "gold", NO_UNITS, { dungeonId: "depths" })).toEqual(
      rollChest(777, "gold", NO_UNITS)
    );
  });

  it("keeps the legacy gold/unit prefix: gold first, item-era entries appended", () => {
    for (let seed = 1; seed <= 200; seed++) {
      const contents = rollChest(seed, "arcane", NO_UNITS);
      expect(contents[0].kind).toBe("gold");
      const firstExtra = contents.findIndex(
        (c) => c.kind === "item" || c.kind === "shards"
      );
      if (firstExtra !== -1) {
        for (const later of contents.slice(firstExtra)) {
          expect(["item", "shards"]).toContain(later.kind);
        }
      }
    }
  });

  it("respects tier quality gates: mostly green, a Rare is a find, an Epic an event, a Legendary in none", () => {
    const seen = (tier: ChestTier, opts = {}) => {
      const q = new Set<string>();
      for (let seed = 1; seed <= 400; seed++) for (const item of itemEntries(rollChest(seed, tier, NO_UNITS, opts))) q.add(item.quality);
      return [...q].sort();
    };
    expect(seen("wooden")).toEqual(["uncommon"]);
    expect(seen("silver")).toEqual(["rare", "uncommon"]);
    for (const tier of ["gold", "arcane"] as ChestTier[]) expect(seen(tier), tier).toEqual(["epic", "rare", "uncommon"]);
    expect(seen("dragon")).toEqual(["epic", "rare"]);
    // ("Too many rares and epics are still dropping", the user, 2026-12-28.)
    for (const tier of ["silver", "gold", "arcane"] as const) {
      const w = ITEM_QUALITY_WEIGHTS[tier];
      expect(w.uncommon, tier).toBeGreaterThanOrEqual(0.6);
      expect(w.epic, tier).toBeLessThanOrEqual(0.03);
    }
    // The few pieces lying about in the rooms past Normal are never green.
    expect(seen("silver", { noGreen: true })).toEqual(["rare"]);
    // Gold can reach epic but never legendary.
    for (let seed = 1; seed <= 400; seed++) {
      for (const item of itemEntries(rollChest(seed, "gold", NO_UNITS))) {
        expect(item.quality).not.toBe("legendary");
      }
    }
  });

  it("dragon chests always contain an item", () => {
    for (let seed = 1; seed <= 200; seed++)
      expect(itemEntries(rollChest(seed, "dragon", NO_UNITS)).length).toBeGreaterThanOrEqual(1);
  });

  it("a Legendary is in the Reliquary and in no other chest", () => {
    for (const tier of CHEST_TIER_ORDER) {
      expect(ITEM_QUALITY_WEIGHTS[tier].legendary).toBe(0);
      for (let seed = 1; seed <= 400; seed++)
        expect(rollChest(seed, tier, NO_UNITS, { dungeonId: "wilds", forceItem: true }).some((c) => c.kind === "item_choice" || (c.kind === "item" && c.quality === "legendary"))).toBe(false);
    }
  });

  it("the boss of a key, and nothing else in a dungeon, drops the Reliquary: seldom, and oftener the higher the key", () => {
    const N = 20000;
    const share = (over: Partial<Parameters<typeof computeBattleRewards>[0]>) => {
      let n = 0;
      for (let seed = 1; seed <= N; seed++)
        n += computeBattleRewards({
          mode: "depths", dungeonId: "wilds", floor: 5, tier: "elite", outcome: "victory", isBoss: true, bossCleared: true,
          unlockedUnits: NO_UNITS, chestSeed: seed * 104729, ...over,
        }).chest?.tier === "legendary" ? 1 : 0;
      return n / N;
    };
    expect(share({})).toBe(0);
    expect(share({ bossCleared: false })).toBe(0);
    expect(share({ isBoss: false, key: 9 })).toBe(0);
    const [low, high] = [share({ key: 1 }), share({ key: 11 })];
    expect(low).toBeGreaterThan(0);
    expect(Math.abs(low - relicChance(1))).toBeLessThan(0.0025);
    expect(Math.abs(high - relicChance(11))).toBeLessThan(0.004);
    expect(high).toBeGreaterThan(low);
    expect(relicChance(0)).toBe(0);
    expect(relicChance(99)).toBeLessThanOrEqual(0.02);
  });

  it("base rolls never drop dungeon-signature lines", () => {
    for (const tier of Object.keys(CHEST_GOLD_RANGE) as ChestTier[]) {
      for (let seed = 1; seed <= 300; seed++) {
        for (const item of itemEntries(rollChest(seed, tier, NO_UNITS))) {
          expect(ITEM_LINES[item.lineId].dungeonId).toBeUndefined();
        }
      }
    }
  });

  it("a themed dungeonId adds (only) that dungeon's signature line, reachably", () => {
    const sig = signatureLineFor("wilds")!;
    let sawSignature = false;
    for (let seed = 1; seed <= 300; seed++) {
      const items = itemEntries(
        rollChest(seed, "gold", NO_UNITS, { dungeonId: "wilds" })
      );
      for (const item of items) {
        const line = ITEM_LINES[item.lineId];
        if (line.dungeonId) {
          expect(line.id).toBe(sig.id);
          sawSignature = true;
        }
      }
    }
    expect(sawSignature).toBe(true);
  });

  it("shard drips appear only in arcane/dragon chests, within their range", () => {
    for (const tier of Object.keys(CHEST_GOLD_RANGE) as ChestTier[]) {
      const drip = SHARD_CHEST_DRIP[tier];
      let saw = false;
      for (let seed = 1; seed <= 300; seed++) {
        for (const c of rollChest(seed, tier, NO_UNITS)) {
          if (c.kind !== "shards") continue;
          expect(drip).toBeDefined();
          expect(c.amount).toBeGreaterThanOrEqual(drip!.range[0]);
          expect(c.amount).toBeLessThanOrEqual(drip!.range[1]);
          saw = true;
        }
      }
      if (drip) expect(saw).toBe(true);
    }
  });
});

describe("computeBattleRewards — Soul Shards", () => {
  const base = { unlockedUnits: NO_UNITS, chestSeed: 42 };

  it("only a lair's FIRST kill pays shards: boss rate, or the capstone rate", () => {
    const bossClear = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "bonefields", floor: 5,
      outcome: "victory", isBoss: true,
    });
    expect(bossClear.shards).toBe(TIER_REWARDS.normal.shardsBossFirstClear);
    const capstone = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "eclipse_spire", floor: 5,
      outcome: "victory", isBoss: true,
    });
    expect(capstone.shards).toBe(TIER_REWARDS.normal.shardsBossFirstClearCapstone);
  });

  it("ordinary floors, boss replays, and losses all pay zero (first-time signals only)", () => {
    const ordinary = computeBattleRewards({
      ...base, mode: "depths", floor: 2, outcome: "victory", isBoss: false,
    });
    const bossReplay = computeBattleRewards({
      ...base, mode: "depths", floor: 5, outcome: "victory",
      isBoss: true, bossCleared: true,
    });
    const loss = computeBattleRewards({
      ...base, mode: "depths", floor: 2, outcome: "defeat",
    });
    expect(ordinary.shards).toBe(0);
    expect(bossReplay.shards).toBe(0);
    expect(loss.shards).toBe(0);
    expect(
      computeBattleRewards({ ...base, mode: "solo", floor: 1, outcome: "victory" })
        .shards
    ).toBe(0);
  });

  it("endless pays per FRESH milestone crossed in the run", () => {
    const endlessBase = {
      ...base, mode: "endless" as const, floor: 1, outcome: "defeat" as const,
    };
    // 3 → 12 crosses the 5 and 10 marks.
    expect(
      computeBattleRewards({ ...endlessBase, wavesSurvived: 12, bestWave: 3 }).shards
    ).toBe(SHARD_REWARDS.endlessPerMilestone * 2);
    // Already banked 10; reaching 12 crosses nothing new.
    expect(
      computeBattleRewards({ ...endlessBase, wavesSurvived: 12, bestWave: 10 }).shards
    ).toBe(0);
    expect(
      computeBattleRewards({ ...endlessBase, wavesSurvived: 4, bestWave: 0 }).shards
    ).toBe(0);
  });

  it("freshMilestonesCrossed counts multiples of 5 in (prevBest, survived]", () => {
    expect(freshMilestonesCrossed(0, 4)).toBe(0);
    expect(freshMilestonesCrossed(0, 5)).toBe(1);
    expect(freshMilestonesCrossed(3, 12)).toBe(2);
    expect(freshMilestonesCrossed(10, 12)).toBe(0);
    expect(freshMilestonesCrossed(15, 30)).toBe(3);
  });
});

describe("computeBattleRewards — difficulty tiers", () => {
  const base = { unlockedUnits: NO_UNITS, chestSeed: 42 };

  it("an explicit tier 'normal' changes nothing (byte-compat default)", () => {
    const a = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
    });
    const b = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
      tier: "normal",
    });
    expect(b).toEqual(a);
  });

  it("hard/elite multiply floor gold and XP: round(base × mult)", () => {
    const baseGold =
      GOLD_REWARDS.depthsFirstClearBase +
      GOLD_REWARDS.depthsFirstClearPerFloor * 3;
    const baseXp = XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 3;
    for (const tier of ["hard", "elite"] as const) {
      const r = computeBattleRewards({
        ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
        tier,
      });
      expect(r.gold).toBe(Math.round(baseGold * TIER_REWARDS[tier].goldMult));
      expect(r.xp).toBe(Math.round(baseXp * xpPay(getDungeon("depths").levels[tier])));
    }
  });

  it("floor chests climb the ladder with the tier: wooden → silver (Hard) → gold (Elite)", () => {
    const chestTier = (tier?: TierId) =>
      computeBattleRewards({
        ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
        tier,
      }).chest?.tier;
    expect(chestTier()).toBe("wooden");
    expect(chestTier("hard")).toBe("silver");
    expect(chestTier("elite")).toBe("gold");
  });

  it("a rich encounter's chest bump STACKS with the tier bump, clamped at dragon", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "victory", isBoss: false,
      tier: "elite", encounter: "cursed",
    });
    expect(r.chest?.tier).toBe(
      bumpChestTier("wooden", richChestBump("cursed") + TIER_REWARDS.elite.chestBump)
    );
  });

  it("a tier's lair FIRST kill is a real first clear: bumped chest, tier shards, multiplied gold", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "deep_forge", floor: 5,
      outcome: "victory", isBoss: true, tier: "elite",
    });
    expect(r.firstClear).toBe(true);
    expect(r.chest?.tier).toBe("dragon"); // arcane +2, the ladder's top
    expect(r.shards).toBe(TIER_REWARDS.elite.shardsBossFirstClearCapstone);
    expect(r.gold).toBe(
      Math.round(
        (GOLD_REWARDS.depthsFirstClearBase +
          GOLD_REWARDS.depthsFirstClearPerFloor * 5) *
          TIER_REWARDS.elite.goldMult
      )
    );
  });

  it("bossCleared is PER-TIER from the caller: a Normal-cleared lair at Hard still pays Hard's first clear", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "bonefields", floor: 5,
      outcome: "victory", isBoss: true, bossCleared: false, tier: "hard",
    });
    expect(r.firstClear).toBe(true);
    expect(r.shards).toBe(TIER_REWARDS.hard.shardsBossFirstClear);
  });

  it("Elite Spire: first clear clamps at dragon", () => {
    const first = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "eclipse_spire", floor: 5,
      outcome: "victory", isBoss: true, tier: "elite",
    });
    expect(first.chest?.tier).toBe("dragon");
  });

  it("replay gold reads the Normal level × goldMult — no tier-level double-dip", () => {
    const r = computeBattleRewards({
      ...base, mode: "depths", dungeonId: "bonefields", floor: 5,
      outcome: "victory", isBoss: true, bossCleared: true, tier: "hard",
      chestSeed: 7,
    });
    expect(r.gold).toBe(
      Math.round(
        replayGoldFor(getDungeon("bonefields").levels.normal) *
          TIER_REWARDS.hard.goldMult
      )
    );
  });

  it("losses at a tier pay the multiplied consolation + loss fraction of the multiplied win XP", () => {
    const winXp = Math.round(
      (XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 3) *
        xpPay(getDungeon("depths").levels.hard)
    );
    const r = computeBattleRewards({
      ...base, mode: "depths", floor: 3, outcome: "defeat", tier: "hard",
    });
    expect(r.xp).toBe(Math.round(XP_REWARDS.lossFrac * winXp));
    expect(r.gold).toBe(
      Math.round(GOLD_REWARDS.depthsLoss * TIER_REWARDS.hard.goldMult)
    );
  });

  it("treasure rooms scale too: a step better past Normal, one piece for certain, multiplied XP token", () => {
    const normal = computeTreasureRewards({
      floor: 3, highestClearedFloor: 0, chestSeed: 42, unlockedUnits: NO_UNITS,
    });
    const elite = computeTreasureRewards({
      floor: 3, highestClearedFloor: 0, chestSeed: 42, unlockedUnits: NO_UNITS,
      tier: "elite",
    });
    expect(normal.chests.map((c) => c.tier)).toEqual([...TREASURE_ROOM_TIERS]);
    expect(elite.chests.map((c) => c.tier)).toEqual(
      TREASURE_ROOM_TIERS.map((t) => bumpChestTier(t, 1))
    );
    // One piece, in the best chest that is a chest.
    for (const mimic of [undefined, 0, 1, 2])
      for (let chestSeed = 1; chestSeed <= 50; chestSeed++) {
        const { chests } = computeTreasureRewards({
          floor: 3, highestClearedFloor: 9, chestSeed, unlockedUnits: NO_UNITS, tier: "hard", mimic,
        });
        const at = chests.map((c, i) => (itemEntries(c.contents).length ? i : -1)).filter((i) => i >= 0);
        expect(at).toEqual([mimic === 1 ? 0 : 1]);
      }
    expect(elite.xp).toBe(
      Math.round(
        (XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * 3) *
          0.4 *
          xpPay(getDungeon("depths").levels.elite)
      )
    );
  });
});

describe("computeBattleRewards — Lucky Coin", () => {
  const base = { unlockedUnits: NO_UNITS, highestClearedFloor: 0, chestSeed: 42 };
  const coined = (key: string) => ({
    deck: ["knight"],
    itemLoadouts: { knight: { trinket: key } },
  });

  it("boosts flat battle gold by the coin's percentage", () => {
    const plain = computeBattleRewards({
      ...base, mode: "solo", floor: 1, outcome: "victory",
    });
    const boosted = computeBattleRewards({
      ...base, mode: "solo", floor: 1, outcome: "victory",
      ...coined("lucky_coin:rare:1"),
    });
    expect(boosted.gold).toBe(Math.round(plain.gold * 1.05));
  });

  it("a coin equipped on a unit NOT in the deck does nothing", () => {
    const r = computeBattleRewards({
      ...base, mode: "solo", floor: 1, outcome: "victory",
      deck: ["ogre"],
      itemLoadouts: { knight: { trinket: "lucky_coin:legendary:3" } },
    });
    expect(r.gold).toBe(GOLD_REWARDS.arenaWin);
  });

  it("no coin touches the Reliquary: there is nothing better", () => {
    for (let chestSeed = 1; chestSeed <= 300; chestSeed++)
      expect(computeBattleRewards({
        ...base, chestSeed, mode: "endless", floor: 1, outcome: "victory", wavesSurvived: ENDLESS_FINAL_WAVE,
        ...coined("lucky_coin:legendary:3"),
      }).chest!.tier).toBe("legendary");
  });

  it("legendary coin can upgrade the chest tier (seeded, both outcomes reachable)", () => {
    const roll = (chestSeed: number) =>
      computeBattleRewards({
        ...base, chestSeed, mode: "solo", floor: 1, outcome: "victory",
        ...coined("lucky_coin:legendary:3"),
      }).chest!.tier;
    let upgraded: number | null = null;
    let plain: number | null = null;
    for (let seed = 1; seed <= 5000 && (upgraded == null || plain == null); seed++) {
      const tier = roll(seed);
      if (tier === "silver" && upgraded == null) upgraded = seed;
      if (tier === "wooden" && plain == null) plain = seed;
    }
    expect(upgraded).not.toBeNull();
    expect(plain).not.toBeNull();
    // Re-assert exactly on the found seeds.
    expect(roll(upgraded!)).toBe("silver");
    expect(roll(plain!)).toBe("wooden");
    // Rare coins never upgrade.
    const rareTier = computeBattleRewards({
      ...base, chestSeed: upgraded!, mode: "solo", floor: 1, outcome: "victory",
      ...coined("lucky_coin:rare:1"),
    }).chest!.tier;
    expect(rareTier).toBe("wooden");
  });
});
