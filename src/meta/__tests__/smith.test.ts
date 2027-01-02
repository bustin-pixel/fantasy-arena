// The smith's levels and talents: how he learns, what may be taught, and what each talent
// really does to a forge. Above all that none of them ever hands out a Legendary.

import { describe, expect, it } from "vitest";
import { BASE_LINES_BY_SLOT, ITEM_QUALITIES, makeItemKey, nextItemKey, parseItemKey, prevItemKey } from "@/data/items";
import {
  cameOut, canMend, commissionManyFold, COMMISSION_QUALITY, crackedCopies, feeLost, forgeFold, forgeRisk, masterKey, mendFold, mendPrice, planForgeAll,
  rollCommission, rollForge, rollForgeAll, runForgeAll, salvageValue, type ForgeOutcome,
} from "@/meta/blacksmith";
import { FORGE_FAIL_CHANCE } from "@/meta/economy";
import { countReferences, mergeCost, mergeCostFor, type InventorySlice } from "@/meta/inventory";
import {
  canTeach, freshSmith, sanitizeSmith, SMITH_BRANCH_IDS, SMITH_LEVEL_CAP, SMITH_TALENTS, SMITH_XP, SMITH_XP_CAP, smithLevel, smithMods, smithPoints, smithPointsIn,
  smithPointsSpent, smithTalentsOf, smithXpForLevel, smithXpInto, smithXpNeed, tidyCracks, type SmithRanks, type SmithSave,
} from "@/meta/smith";
import { RNG } from "@/utils/rng";

const LINE = BASE_LINES_BY_SLOT.weapon[0];
const k = (q: (typeof ITEM_QUALITIES)[number], star: number) => makeItemKey(LINE, q, star);
const KEYS = ITEM_QUALITIES.flatMap((q) => [1, 2, 3].map((s) => k(q, s)));
const [U1, U2, U3, R1, R2, R3, E1, E2, E3, L1, L2] = KEYS;
const smith = (talents: SmithRanks = {}, over: Partial<SmithSave> = {}): SmithSave => ({ ...freshSmith(), talents, ...over });
const bag = (items: Record<string, number>, talents: SmithRanks = {}, over: Partial<InventorySlice> = {}): InventorySlice => ({
  items, loadouts: {}, gold: 20000, soulShards: 5000, smith: smith(talents), ...over,
});
const ALL = Object.fromEntries(SMITH_TALENTS.map((t) => [t.id, t.maxRanks]));

describe("how he learns", () => {
  it("levels 1 to 20, a point for each past the first, each a little longer than the last", () => {
    expect([smithLevel(0), smithLevel(SMITH_XP_CAP), smithLevel(1e9)]).toEqual([1, SMITH_LEVEL_CAP, SMITH_LEVEL_CAP]);
    expect([smithPoints(0), smithPoints(SMITH_XP_CAP)]).toEqual([0, 19]);
    for (let l = 2; l <= SMITH_LEVEL_CAP; l++) {
      const at = smithXpForLevel(l);
      expect([smithLevel(at - 1), smithLevel(at), smithXpInto(at)]).toEqual([l - 1, l, 0]);
      if (l < SMITH_LEVEL_CAP) expect(smithXpNeed(at)!).toBeGreaterThan(smithXpNeed(at - 1)!);
    }
    expect(smithXpNeed(SMITH_XP_CAP)).toBeNull();
  });

  it("from merging only, by the quality being made, and twice as much from a failure", () => {
    for (const key of [U1, U3, R3, E3]) {
      const q = parseItemKey(nextItemKey(key)!)!.quality;
      expect(forgeFold(bag({ [key]: 2 }), key, "made").smith!.xp).toBe(SMITH_XP[q]);
      expect(forgeFold(bag({ [key]: 2 }), key, "failed").smith!.xp).toBe(2 * SMITH_XP[q]);
    }
    const found = bag({ [U1]: 1 });
    expect(commissionManyFold(found, LINE, 3).smith).toBe(found.smith);
    expect(forgeFold(bag({ [U1]: 2 }, {}, { smith: smith({}, { xp: SMITH_XP_CAP }) }), U1, "failed").smith!.xp).toBe(SMITH_XP_CAP);
  });

  it("points for two of the three branches, not for all of them", () => {
    const size = (b: (typeof SMITH_BRANCH_IDS)[number]) => smithTalentsOf(b).reduce((n, t) => n + t.maxRanks, 0);
    const sizes = SMITH_BRANCH_IDS.map(size).sort((a, b) => a - b);
    expect(sizes[1] + sizes[2]).toBeLessThanOrEqual(smithPoints(SMITH_XP_CAP));
    expect(sizes.reduce((a, b) => a + b)).toBeGreaterThan(smithPoints(SMITH_XP_CAP) + 4);
  });

  it("every talent can be reached, no row before its time, no rank too many", () => {
    for (const b of SMITH_BRANCH_IDS) {
      let ranks: SmithRanks = {};
      for (const t of smithTalentsOf(b)) for (let i = 0; i < t.maxRanks; i++) {
        expect(canTeach(ranks, t.id, 19)).toBe(true);
        ranks = { ...ranks, [t.id]: (ranks[t.id] ?? 0) + 1 };
      }
      for (const t of smithTalentsOf(b)) expect(canTeach(ranks, t.id, 19)).toBe(false);
    }
    expect(canTeach({}, "legend_maker", 19)).toBe(false);
    expect(canTeach({ haggler: 4, spare_parts: 2 }, "legend_maker", 19)).toBe(true);
    expect(canTeach({ steady_hand: 1 }, "steady_hand", 1)).toBe(false); // no point left
    expect(canTeach({}, "nonsense", 19)).toBe(false);
  });

  it("a save from anywhere becomes a smith who could have got there", () => {
    expect(sanitizeSmith(null)).toEqual(freshSmith());
    const s = sanitizeSmith({ xp: 1e12, talents: { ...ALL, made_up: 4 }, streak: { epic: 3, silly: 2, rare: -1 }, cracked: { [R1]: 2, junk: 1, [R2]: "x" } });
    expect(s.xp).toBe(SMITH_XP_CAP);
    expect(smithPointsSpent(s.talents)).toBe(19);
    expect(s.streak).toEqual({ epic: 3 });
    expect(s.cracked).toEqual({ [R1]: 2 });
    expect(sanitizeSmith({ xp: smithXpForLevel(3), talents: { legend_maker: 1, haggler: 1 } }).talents).toEqual({ haggler: 1 });
    expect(sanitizeSmith(s)).toEqual(s);
    expect(smithPointsIn(s.talents, "steady")).toBeGreaterThan(0);
  });
});

describe("Steady Hand", () => {
  it("takes 2 points off every chance per rank", () => {
    const at = (key: string, n: number) => forgeRisk(bag({ [key]: 2 }, { steady_hand: n }), key);
    expect([0, 1, 5].map((n) => at(R1, n))).toEqual([0.3, 0.28, 0.2]);
    expect([U1, R3, E3].map((key) => at(key, 5))).toEqual([0.15, 0.3, 0.4]);
  });
  it("Old Habits: Uncommon work never fails, the piece that turns blue still can", () => {
    expect([U1, U2, U3].map((key) => forgeRisk(bag({ [key]: 2 }, { old_habits: 1 }), key))).toEqual([0, 0, 0.3]);
  });
  it("Learns From It: 5 points a rank for every failure in a row at that quality, until one works", () => {
    let s = bag({ [R3]: 9 }, { learns_from_it: 2 });
    const seen = [forgeRisk(s, R3)];
    for (let i = 0; i < 5; i++) seen.push(forgeRisk((s = forgeFold(s, R3, "failed")), R3));
    expect(seen).toEqual([0.4, 0.3, 0.2, 0.1, 0, 0]);
    expect(forgeRisk({ ...s, items: { [R1]: 2 } }, R1)).toBe(0.3); // Rare work learned nothing from it
    expect(forgeRisk(forgeFold(s, R3, "made"), R3)).toBe(0.4);
    // Untaught, he keeps count but makes nothing of it.
    expect(forgeRisk(forgeFold(bag({ [R3]: 9 }), R3, "failed"), R3)).toBe(0.4);
  });
  it("Forge All learns from one pair to the next, and plays out just as it was rolled", () => {
    const s = bag({ [U1]: 40, [R1]: 12, [R3]: 6 }, { learns_from_it: 2, masterwork: 1, spare_parts: 2 });
    const plan = planForgeAll(s);
    for (let seed = 1; seed < 60; seed++) {
      const rng = new RNG(seed);
      const rolls = rollForgeAll(s, plan, () => rng.next());
      const { end, results } = runForgeAll(s, rolls);
      const won = results.filter((r) => cameOut(r.outcome)).length;
      const kept = results.filter((r) => r.outcome === "spare").length;
      const n = (x: InventorySlice) => Object.values(x.items).reduce((a, b) => a + b, 0);
      expect(n(end)).toBe(n(s) - won + kept);
      const xp = results.reduce((a, r) => a + SMITH_XP[parseItemKey(nextItemKey(r.from)!)!.quality] * (cameOut(r.outcome) ? 1 : 2), 0);
      expect(end.smith!.xp).toBe(xp);
    }
  });
});

describe("Soft Landing", () => {
  it("Save the Scraps: a tenth of what was lost a rank, on top of a Legendary's half", () => {
    expect(feeLost(bag({}), R1)).toEqual({ gold: mergeCost(R1)!.gold, shards: 0 });
    expect(feeLost(bag({}, { save_the_scraps: 5 }), E1)).toEqual({ gold: mergeCost(E1)!.gold / 2, shards: 0 });
    expect(feeLost(bag({}), E3)).toEqual({ gold: 5000, shards: 50 });
    expect(feeLost(bag({}, { save_the_scraps: 5 }), E3)).toEqual({ gold: 2500, shards: 25 });
    const s = bag({ [E3]: 2 }, { save_the_scraps: 2 });
    expect(s.soulShards - forgeFold(s, E3, "failed").soulShards).toBe(40);
  });
  it("Soft Hammer: one crack in 4, then 6, then 8 failures; Nothing Cracks: none", () => {
    const share = (talents: SmithRanks) => {
      const rng = new RNG(5);
      const n = { failed: 0, cracked: 0 } as Record<ForgeOutcome, number>;
      const s = bag({ [E1]: 2 }, talents);
      for (let i = 0; i < 40000; i++) n[rollForge(s, E1, () => rng.next())]++;
      return n.cracked / (n.failed + n.cracked);
    };
    expect(share({})).toBeCloseTo(1 / 4, 1.8);
    expect(share({ soft_hammer: 1 })).toBeCloseTo(1 / 6, 1.8);
    expect(share({ soft_hammer: 2 })).toBeCloseTo(1 / 8, 1.8);
    expect(share({ soft_hammer: 2, nothing_cracks: 1 })).toBe(0);
  });
  it("Mend the Crack: back up a step for the fee, no second copy, only what really cracked", () => {
    const hurt = forgeFold(bag({ [R2]: 2 }, { mend_the_crack: 1 }), R2, "cracked");
    expect([crackedCopies(hurt, R1), hurt.items]).toEqual([1, { [R2]: 1, [R1]: 1 }]);
    const well = mendFold(hurt, R1);
    expect(well.items).toEqual({ [R2]: 2 });
    expect(hurt.gold - well.gold).toBe(mendPrice(hurt, R1));
    expect(well.smith!.cracked).toEqual({});
    expect(mendFold(well, R2)).toBe(well); // whole
    expect(canMend({ ...hurt, smith: { ...hurt.smith!, talents: {} } }, R1)).toEqual({ ok: false, reason: "untaught" });
    expect(canMend({ ...hurt, gold: 0 }, R1)).toEqual({ ok: false, reason: "gold" });
    expect(hurt.items).toEqual({ [R2]: 1, [R1]: 1 }); // the save handed in is untouched
  });
  it("mends on the wearer, and forgets a cracked piece that has left the bag", () => {
    const worn = { knight: { weapon: R2 }, archer: { weapon: R2 } };
    const hurt = forgeFold(bag({ [R2]: 2 }, { mend_the_crack: 1 }, { loadouts: worn }), R2, "cracked");
    expect(hurt.loadouts).toEqual({ archer: { weapon: R2 }, knight: { weapon: R1 } });
    expect(mendFold(hurt, R1).loadouts).toEqual(worn);
    const s = { items: { [R1]: 1 } as Record<string, number>, smith: smith({}, { cracked: { [R1]: 1 } }) };
    expect(tidyCracks(s)).toBe(s);
    expect(tidyCracks({ ...s, items: {} }).smith.cracked).toEqual({});
  });
});

describe("Master's Work", () => {
  it("Haggler: 5% off the gold a rank, never off shards", () => {
    expect(mergeCostFor(bag({}, { haggler: 4 }), E1)).toEqual({ gold: mergeCost(E1)!.gold * 0.8, shards: 0 });
    expect(mergeCostFor(bag({}, { haggler: 4 }), E3)).toEqual({ gold: mergeCost(E3)!.gold * 0.8, shards: mergeCost(E3)!.shards });
    const s = bag({ [R1]: 4 }, { haggler: 2 });
    expect(planForgeAll(s).totalGold).toBe(0.9 * (2 * mergeCost(R1)!.gold + mergeCost(R2)!.gold));
    expect(s.gold - runForgeAll(s).end.gold).toBe(planForgeAll(s).totalGold);
  });
  it("Masterwork: two steps up, 1 success in 20; Spare Parts: a copy to spare, 1 in 10", () => {
    const rng = new RNG(9);
    const s = bag({ [R1]: 2 }, { masterwork: 1, spare_parts: 2 });
    const n = { made: 0, master: 0, spare: 0, failed: 0, cracked: 0 };
    for (let i = 0; i < 60000; i++) n[rollForge(s, R1, () => rng.next())]++;
    const won = n.made + n.master + n.spare;
    expect(n.master / won).toBeCloseTo(0.05, 1.9);
    expect(n.spare / won).toBeCloseTo(0.1, 1.9);
    expect(forgeFold(s, R1, "master").items).toEqual({ [R3]: 1 });
    expect(forgeFold(s, R1, "spare").items).toEqual({ [R1]: 1, [R2]: 1 });
    // Both copies worn: the one left over stays on, the other wearer gets the new piece.
    const worn = { ...s, loadouts: { knight: { weapon: R1 }, archer: { weapon: R1 } } };
    expect(forgeFold(worn, R1, "spare").loadouts).toEqual({ archer: { weapon: R1 }, knight: { weapon: R2 } });
    expect(forgeFold(worn, R1, "master").loadouts).toEqual({ archer: { weapon: R3 }, knight: {} });
  });
  it("Fine Commission: 1 in 10 comes out Rare, for the same price", () => {
    const s = bag({ [U1]: 1 }, { fine_commission: 2 });
    const rng = new RNG(3);
    expect(rollCommission(s, 20000, () => rng.next()) / 20000).toBeCloseTo(0.1, 1.9);
    expect(rollCommission(bag({}), 500, () => 0)).toBe(0);
    expect(COMMISSION_QUALITY).toBe("uncommon");
    const after = commissionManyFold(s, LINE, 5, 2);
    expect(after.items).toEqual({ [U1]: 4, [R1]: 2 });
    expect(after.gold).toBe(commissionManyFold(s, LINE, 5).gold);
  });
  it("Legend Maker: Legendary forges only, 15 points", () => {
    expect([R1, R3, E3, L2].map((key) => forgeRisk(bag({ [key]: 2 }, { legend_maker: 1 }), key))).toEqual([0.3, 0.4, 0.35, 0.35]);
    expect(forgeRisk(bag({ [E3]: 2 }, ALL), E3)).toBe(FORGE_FAIL_CHANCE.legendary - 0.25);
  });
});

describe("with everything he could ever know", () => {
  it("no luck ever hands out a Legendary: they come of two Epic ★★★ or two Legendaries, one each", () => {
    for (const key of KEYS) {
      const up = masterKey(key);
      if (up) expect(parseItemKey(up)!.quality).not.toBe("legendary");
      const s = bag({ [key]: 2 }, ALL);
      if (!nextItemKey(key)) continue;
      for (const luck of [0, 0.03, 0.06, 0.12, 0.5]) {
        const rolls = [0.99, 0, luck];
        const how = rollForge(s, key, () => rolls.shift()!);
        expect(cameOut(how)).toBe(true);
        const legends = (x: InventorySlice) => Object.entries(x.items).reduce((n, [i, c]) => n + (parseItemKey(i)!.quality === "legendary" ? c : 0), 0);
        const gained = legends(forgeFold(s, key, how)) - legends(s);
        expect(gained).toBe(key === E3 ? 1 : key === L1 || key === L2 ? -1 : 0);
      }
    }
  });

  it("gold can't be made at the anvil: merging, mending and melting always end in less", () => {
    const m = smithMods({ talents: ALL });
    for (const key of KEYS) {
      const next = nextItemKey(key);
      const s = bag({ [key]: 2 }, ALL);
      if (!next || mergeCost(key)!.shards > 0) continue;
      const worth = (x: string | null) => (x ? salvageValue(x)! : 0);
      const best = (1 - m.master - m.spare) * worth(next) + m.master * worth(masterKey(key) ?? next) + m.spare * (worth(next) + worth(key));
      expect(best - mergeCostFor(s, key)!.gold).toBeLessThan(2 * worth(key));
      expect(worth(next) - mendPrice(s, key)).toBeLessThan(worth(key));
    }
  });

  it("whatever he does, nobody wears a piece that isn't there", () => {
    const start = bag({ [U3]: 4, [R1]: 5, [R2]: 3, [R3]: 3, [E1]: 4, [E2]: 2 }, ALL, { loadouts: { a: { weapon: R1 }, b: { weapon: R3 }, c: { weapon: E1 }, d: { weapon: R3 }, e: { weapon: R3 }, f: { weapon: E2 } }, gold: 30000 });
    for (let seed = 1; seed <= 200; seed++) {
      const rng = new RNG(seed);
      let s = { ...start, smith: smith({ ...ALL, nothing_cracks: 0, soft_hammer: 0, steady_hand: 0 }) };
      for (let i = 0; i < 12; i++) {
        const key = KEYS[rng.int(0, 7)];
        s = { ...s, ...forgeFold(s, key, rollForge(s, key, () => rng.next())) };
        const low = prevItemKey(key);
        if (low && rng.next() < 0.5) s = mendFold(s, low);
        for (const x of KEYS) expect(countReferences(s.loadouts, x)).toBeLessThanOrEqual(s.items[x] ?? 0);
      }
    }
  });
});
