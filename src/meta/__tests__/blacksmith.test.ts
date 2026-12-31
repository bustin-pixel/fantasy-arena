// ============================================================================
// Blacksmith specs — salvage / commission / forge-all folds, plus the economy
// guardrails as executable spec (the SALVAGE_GOLD table rules from economy.ts:
// monotone in power order, below every acquisition price, and the no-pump
// inequality so merge fees always evaporate), and what a forge risks: failing,
// cracking, hardening, and Starmetal. What the smith's talents do to all that is in
// smith.test.ts. Luck is rolled outside the folds, so
// every outcome here is handed in.
// ============================================================================

import { describe, expect, it } from "vitest";
import {
  BASE_LINES_BY_SLOT,
  ITEM_LINES,
  ITEM_QUALITIES,
  MAX_STARS,
  makeItemKey,
  nextItemKey,
  parseItemKey,
} from "@/data/items";
import {
  COMMISSION_PRICE,
  FORGE_FAIL_CHANCE,
  MERGE_COSTS,
  SALVAGE_GOLD,
  SHOP_PRICES,
  STARMETAL_PRICE,
} from "@/meta/economy";
import { RNG } from "@/utils/rng";
import type { InventorySlice } from "@/meta/inventory";
import { countReferences, mergeCost, withFound } from "@/meta/inventory";
import { canCrack } from "@/meta/smith";
import {
  COMMISSION_QUALITY,
  COMMISSION_STAR,
  buyStarmetalFold,
  canCommission,
  canSalvage,
  commissionFold,
  commissionManyFold,
  forgeAllFold,
  forgeableStackCount,
  forgeFold,
  forgeRisk,
  maxCommission,
  planForgeAll,
  rollForge,
  rollForgeAll,
  runForgeAll,
  salvageFold,
  salvageValue,
  takesStarmetal,
} from "@/meta/blacksmith";

// Base-pool line ids, derived from data so renames can't rot the spec.
const W1 = BASE_LINES_BY_SLOT.weapon[0];
const W2 = BASE_LINES_BY_SLOT.weapon[1];
const A1 = BASE_LINES_BY_SLOT.armor[0];
const SIGNATURE = Object.values(ITEM_LINES).find((l) => l.dungeonId)!.id;

const R1 = makeItemKey(W1, "rare", 1);
const R2 = makeItemKey(W1, "rare", 2);
const R3 = makeItemKey(W1, "rare", 3);
const E3 = makeItemKey(W1, "epic", 3);
const L1 = makeItemKey(W1, "legendary", 1);

const slice = (over: Partial<InventorySlice> = {}): InventorySlice => ({
  items: {},
  loadouts: {},
  gold: 0,
  soulShards: 0,
  ...over,
});

describe("salvage", () => {
  it("pays exactly the SALVAGE_GOLD table for every quality/star", () => {
    for (const q of ITEM_QUALITIES) {
      for (let s = 1; s <= MAX_STARS; s++) {
        expect(salvageValue(makeItemKey(W1, q, s))).toBe(SALVAGE_GOLD[q][s - 1]);
      }
    }
    expect(salvageValue("garbage:key:9")).toBeNull();
  });

  it("removes one copy, deletes the stack at zero, grants the gold", () => {
    const s0 = slice({ items: { [R1]: 2 }, gold: 10 });
    const s1 = salvageFold(s0, R1);
    expect(s1.items[R1]).toBe(1);
    expect(s1.gold).toBe(10 + SALVAGE_GOLD.rare[0]);
    const s2 = salvageFold(s1, R1);
    expect(R1 in s2.items).toBe(false);
    expect(s2.gold).toBe(10 + 2 * SALVAGE_GOLD.rare[0]);
  });

  it("never touches loadouts (same reference through the fold)", () => {
    const loadouts = { knight: { weapon: R1 } };
    const s0 = slice({ items: { [R1]: 2 }, loadouts });
    const s1 = salvageFold(s0, R1);
    expect(s1.loadouts).toBe(loadouts);
  });

  it("no-ops (same reference) on invalid keys and missing stacks", () => {
    const s0 = slice({ items: { [R1]: 1 } });
    expect(salvageFold(s0, "not:a:key")).toBe(s0);
    expect(salvageFold(s0, R2)).toBe(s0);
  });

  it("refuses to melt a copy a unit is wearing", () => {
    const s0 = slice({ items: { [R1]: 1 }, loadouts: { knight: { weapon: R1 } } });
    expect(canSalvage(s0, R1)).toEqual({ ok: false, reason: "equipped" });
    expect(salvageFold(s0, R1)).toBe(s0);

    // A second (free) copy melts fine, and the invariant holds after.
    const s1 = slice({ items: { [R1]: 2 }, loadouts: { knight: { weapon: R1 } } });
    const s2 = salvageFold(s1, R1);
    expect(s2.items[R1]).toBe(1);
    expect(countReferences(s2.loadouts, R1)).toBeLessThanOrEqual(s2.items[R1]);
  });
});

describe("salvage economy guardrails (executable spec)", () => {
  const ladder = [
    ...SALVAGE_GOLD.uncommon,
    ...SALVAGE_GOLD.rare,
    ...SALVAGE_GOLD.epic,
    ...SALVAGE_GOLD.legendary,
  ];

  it("is monotone in power order", () => {
    for (let i = 1; i < ladder.length; i++) {
      expect(ladder[i]).toBeGreaterThan(ladder[i - 1]);
    }
  });

  it("sits strictly below every acquisition price", () => {
    expect(SALVAGE_GOLD.rare[0]).toBeLessThan(SHOP_PRICES.rare);
    expect(SALVAGE_GOLD.epic[0]).toBeLessThan(SHOP_PRICES.epic);
    expect(SALVAGE_GOLD.rare[0]).toBeLessThan(COMMISSION_PRICE);
  });

  it("never lets a merge mint melt value: salvage(next) ≤ 2·salvage(cur) + goldFee", () => {
    for (const q of ITEM_QUALITIES) {
      for (let s = 1; s <= MAX_STARS; s++) {
        const key = makeItemKey(W1, q, s);
        const next = nextItemKey(key);
        if (!next) continue; // legendary 3★ cap
        const p = parseItemKey(next)!;
        const cur = SALVAGE_GOLD[q][s - 1];
        const nextVal = SALVAGE_GOLD[p.quality][p.star - 1];
        const fee = {
          gold: MERGE_COSTS[q].gold[s - 1],
          shards: MERGE_COSTS[q].shards[s - 1],
        };
        expect(nextVal).toBeLessThanOrEqual(2 * cur + fee.gold);
        if (nextVal === 2 * cur + fee.gold) {
          // Gold-equality is only tolerable when shards burn on the rung.
          expect(fee.shards).toBeGreaterThan(0);
        }
      }
    }
  });
});

describe("commission", () => {
  const found = { [W1]: "uncommon" as const };
  it("deducts the flat price and grants exactly lineId:uncommon:1, stacking", () => {
    const key = makeItemKey(W1, COMMISSION_QUALITY, COMMISSION_STAR);
    const s0 = slice({ items: { [key]: 2 }, gold: COMMISSION_PRICE + 50 });
    const s1 = commissionFold(s0, W1);
    expect(key).toBe(`${W1}:uncommon:1`);
    expect(s1.gold).toBe(50);
    expect(s1.items[key]).toBe(3);
  });

  it("no-ops when broke or the line is unknown", () => {
    const broke = slice({ gold: COMMISSION_PRICE - 1, found });
    expect(canCommission(broke, W1)).toEqual({ ok: false, reason: "gold" });
    expect(commissionFold(broke, W1)).toBe(broke);
    const rich = slice({ gold: 99999 });
    expect(commissionFold(rich, "no_such_line")).toBe(rich);
  });

  it("copies only what the player has found, be it long gone", () => {
    const never = slice({ gold: 99999, found: { [W2]: "epic" } });
    expect(canCommission(never, W1)).toEqual({ ok: false, reason: "unfound" });
    expect(commissionFold(never, W1)).toBe(never);
    expect(commissionManyFold(never, W1, 5)).toBe(never);
    expect(canCommission(never, W2)).toEqual({ ok: true });
    // In the bag is found, at whatever quality; and a piece melted since still is.
    expect(canCommission(slice({ gold: 99999, items: { [E3]: 1 } }), W1)).toEqual({ ok: true });
    const held = withFound(slice({ gold: 99999, items: { [E3]: 1 } }));
    expect(canCommission(salvageFold(held, E3), W1)).toEqual({ ok: true });
  });

  it("refuses every dungeon-signature line", () => {
    const rich = slice({ gold: 99999, found: { [SIGNATURE]: "legendary" } });
    for (const line of Object.values(ITEM_LINES)) {
      if (!line.dungeonId) continue;
      expect(canCommission(rich, line.id)).toEqual({
        ok: false,
        reason: "invalid",
      });
      expect(commissionFold(rich, line.id)).toBe(rich);
    }
    expect(ITEM_LINES[SIGNATURE].dungeonId).toBeTruthy(); // the loop ran
  });

  it("bulk-commissions N copies atomically, deducting N × price", () => {
    const key = makeItemKey(W1, COMMISSION_QUALITY, COMMISSION_STAR);
    const s0 = slice({ items: { [key]: 1 }, gold: COMMISSION_PRICE * 5 + 10 });
    const s1 = commissionManyFold(s0, W1, 3);
    expect(s1.items[key]).toBe(4); // 1 owned + 3 forged
    expect(s1.gold).toBe(COMMISSION_PRICE * 2 + 10);
  });

  it("clamps bulk qty to what gold affords — never overdraws", () => {
    const key = makeItemKey(W1, COMMISSION_QUALITY, COMMISSION_STAR);
    const s0 = slice({ gold: COMMISSION_PRICE * 2, found });
    expect(maxCommission(s0)).toBe(2);
    const s1 = commissionManyFold(s0, W1, 99);
    expect(s1.items[key]).toBe(2);
    expect(s1.gold).toBe(0);
  });

  it("bulk no-ops (same ref) on qty ≤ 0, signature lines, and when broke", () => {
    const rich = slice({ gold: 99999, found });
    expect(commissionManyFold(rich, W1, 0)).toBe(rich);
    expect(commissionManyFold(rich, W1, -3)).toBe(rich);
    expect(commissionManyFold(rich, SIGNATURE, 3)).toBe(rich);
    const broke = slice({ gold: COMMISSION_PRICE - 1, found });
    expect(commissionManyFold(broke, W1, 5)).toBe(broke);
  });
});

describe("what a forge risks", () => {
  const E1 = makeItemKey(W1, "epic", 1);
  const L2 = makeItemKey(W1, "legendary", 2);
  const L3 = makeItemKey(W1, "legendary", 3);
  const rich = (items: Record<string, number>, over: Partial<InventorySlice> = {}) => slice({ items, gold: 5000, soulShards: 2000, ...over });

  it("goes by the quality being made: 25% uncommon, 30% rare, 40% epic, 50% legendary", () => {
    const at = (key: string) => forgeRisk(rich({ [key]: 2 }), key);
    expect([1, 2].map((s) => at(makeItemKey(W1, "uncommon", s)))).toEqual([0.25, 0.25]);
    expect([makeItemKey(W1, "uncommon", 3), R1, R2].map(at)).toEqual([0.3, 0.3, 0.3]);
    expect([R3, E1, makeItemKey(W1, "epic", 2)].map(at)).toEqual([0.4, 0.4, 0.4]);
    expect([E3, L1, L2].map(at)).toEqual([0.5, 0.5, 0.5]);
    expect(at(L3)).toBe(0); // fully upgraded, nothing to forge
  });

  it("cracks what has a step below it; epic 3★ is hardened, legendary never", () => {
    const cracks = ITEM_QUALITIES.flatMap((q) => [1, 2, 3].filter((st) => canCrack(makeItemKey(W1, q, st))).map((st) => `${q}${st}`));
    expect(cracks).toEqual(["uncommon2", "uncommon3", "rare1", "rare2", "rare3", "epic1", "epic2"]);
  });

  it("comes out that often over a long run", () => {
    const N = 40000;
    const tally = (key: string, starmetal = false) => {
      const rng = new RNG(20261225);
      const n = { made: 0, master: 0, spare: 0, failed: 0, cracked: 0 };
      const held = rich({ [key]: 2 }, { starmetal: 1 });
      for (let i = 0; i < N; i++) n[rollForge(held, key, () => rng.next(), starmetal)]++;
      return n;
    };
    for (const [key, p] of [[R1, FORGE_FAIL_CHANCE.rare], [R3, FORGE_FAIL_CHANCE.epic], [E3, FORGE_FAIL_CHANCE.legendary]] as const) {
      const n = tally(key);
      expect((n.failed + n.cracked) / N).toBeCloseTo(p, 1.8);
      expect(n.cracked / N).toBeCloseTo(canCrack(key) ? p / 4 : 0, 1.8);
      expect(n.master + n.spare).toBe(0); // luck he hasn't learned yet
    }
    expect(tally(L1).cracked).toBe(0);
    expect(tally(E3, true)).toEqual({ made: N, master: 0, spare: 0, failed: 0, cracked: 0 });
    // Starmetal does nothing for lesser work.
    expect(tally(R3, true).made).toBeLessThan(N);
  });

  it("a failure takes the gold, or half the shards, and gives both copies back", () => {
    for (const key of [R1, R3, E3, L1]) {
      const before = rich({ [key]: 2 }, { gold: 20000 });
      const after = forgeFold(before, key, "failed");
      const fee = mergeCost(key)!;
      expect(after.items).toEqual({ [key]: 2 });
      expect(after.gold).toBe(20000 - fee.gold);
      expect(after.soulShards).toBe(2000 - fee.shards / 2);
    }
  });

  it("a crack drops one copy a step, and never one it shouldn't", () => {
    expect(forgeFold(rich({ [R2]: 2 }), R2, "cracked").items).toEqual({ [R2]: 1, [R1]: 1 });
    expect(forgeFold(rich({ [R1]: 5 }), R1, "cracked").items).toEqual({ [R1]: 4, [makeItemKey(W1, "uncommon", 3)]: 1 });
    expect(forgeFold(rich({ [E1]: 2 }), E1, "cracked").items).toEqual({ [E1]: 1, [R3]: 1 });
    for (const key of [makeItemKey(W1, "uncommon", 1), E3, L1]) expect(forgeFold(rich({ [key]: 2 }), key, "cracked").items).toEqual({ [key]: 2 });
  });

  it("cracks a spare before a worn copy, and the last wearer goes on wearing theirs", () => {
    const worn = { knight: { weapon: R1 } };
    const U3 = makeItemKey(W1, "uncommon", 3);
    expect(forgeFold(rich({ [R1]: 2 }, { loadouts: worn }), R1, "cracked").loadouts).toBe(worn);
    const both = { knight: { weapon: R1, armor: "x" }, archer: { weapon: R1 } } as unknown as InventorySlice["loadouts"];
    const after = forgeFold(rich({ [R1]: 2 }, { loadouts: both }), R1, "cracked");
    expect(after.items).toEqual({ [R1]: 1, [U3]: 1 });
    expect(after.loadouts).toEqual({ archer: { weapon: R1 }, knight: { weapon: U3, armor: "x" } });
    expect(countReferences(after.loadouts, R1)).toBe(1);
    expect(both.knight.weapon).toBe(R1); // the save handed in is untouched
  });

  it("costs nothing and can't fail for the pair the smith gave away", () => {
    const gift = slice({ items: { [R1]: 2 }, guides: { forgeGift: R1 } });
    expect(forgeRisk(gift, R1)).toBe(0);
    expect(rollForge(gift, R1, () => 0)).toBe("made");
    expect(forgeFold(gift, R1)).toMatchObject({ items: { [R2]: 1 }, gold: 0 });
  });

  it("Starmetal: one lump, legendary work only, and it is certain", () => {
    expect([R3, E1, E3, L1, L2, L3].map(takesStarmetal)).toEqual([false, false, true, true, true, false]);
    const before = rich({ [E3]: 2 }, { starmetal: 2 });
    expect(rollForge(before, E3, () => 0, true)).toBe("made");
    const after = forgeFold(before, E3, "made", true);
    expect(after).toMatchObject({ items: { [L1]: 1 }, starmetal: 1, soulShards: 2000 - mergeCost(E3)!.shards });
    // Whatever it is told, a lump thrown in always makes the piece.
    expect(forgeFold(before, E3, "failed", true).items).toEqual({ [L1]: 1 });
    // None to spend, or nothing it helps with: nothing happens at all.
    const none = rich({ [E3]: 2 });
    expect(forgeFold(none, E3, "made", true)).toBe(none);
    const lesser = rich({ [R1]: 2 }, { starmetal: 1 });
    expect(forgeFold(lesser, R1, "made", true)).toBe(lesser);
    expect(forgeFold(rich({ [E3]: 2 }, { starmetal: 2 }), E3, "failed").starmetal).toBe(2);
  });

  it("sells Starmetal for 1,000 shards, and only to those who have them", () => {
    expect(STARMETAL_PRICE).toBe(1000);
    const short = slice({ soulShards: 999 });
    expect(buyStarmetalFold(short)).toBe(short);
    expect(buyStarmetalFold(slice({ soulShards: 1200, starmetal: 1 }))).toMatchObject({ soulShards: 200, starmetal: 2 });
  });
});

describe("forge all, when things go wrong", () => {
  it("carries on past a failure, skips what it now lacks copies for, never overspends", () => {
    const before = slice({ items: { [R1]: 4 }, gold: 5000 });
    const plan = planForgeAll(before); // R1+R1, R1+R1, R2+R2
    expect(plan.steps.map((st) => st.from)).toEqual([R1, R1, R2]);
    const { end, results } = runForgeAll(before, ["made", "failed", "made"]);
    expect(results.map((r) => [r.from, r.outcome])).toEqual([[R1, "made"], [R1, "failed"]]);
    expect(end.items).toEqual({ [R1]: 2, [R2]: 1 });
    expect(5000 - end.gold).toBe(2 * mergeCost(R1)!.gold);
    const cracked = runForgeAll(before, ["cracked", "made", "made"]);
    expect(cracked.end.items).toEqual({ [R1]: 1, [R2]: 1, [makeItemKey(W1, "uncommon", 3)]: 1 });
    expect(forgeAllFold(before, ["cracked", "made", "made"]).items).toEqual(cracked.end.items);
  });

  it("whatever the luck: copies add up, nothing worn goes missing, no shards or Starmetal spent", () => {
    const start = slice({
      items: { [R1]: 9, [R3]: 3, [makeItemKey(A1, "epic", 1)]: 5, [E3]: 4 },
      loadouts: { knight: { weapon: R1 }, archer: { weapon: R3 }, warrior: { weapon: R3 }, mage: { weapon: R3 } },
      gold: 6000, soulShards: 300, starmetal: 2,
    });
    const plan = planForgeAll(start);
    for (let seed = 1; seed <= 300; seed++) {
      const rng = new RNG(seed);
      const rolls = rollForgeAll(start, plan, () => rng.next());
      expect(rolls).toHaveLength(plan.steps.length);
      const end = forgeAllFold(start, rolls);
      const { results } = runForgeAll(start, rolls);
      const count = (s: InventorySlice) => Object.values(s.items).reduce((a, b) => a + b, 0);
      const made = results.filter((r) => r.outcome === "made").length;
      expect(count(end)).toBe(count(start) - made); // a crack loses nothing but a step
      expect(start.gold - end.gold).toBeLessThanOrEqual(plan.totalGold);
      expect([end.soulShards, end.starmetal]).toEqual([300, 2]);
      for (const key of Object.keys({ ...start.items, ...end.items })) {
        expect(countReferences(end.loadouts, key)).toBeLessThanOrEqual(end.items[key] ?? 0);
      }
    }
  });
});

describe("forge all", () => {
  it("chains gold-only merges to fixpoint (4× rare 1★ → one rare 3★)", () => {
    const s0 = slice({ items: { [R1]: 4 }, gold: 1200 });
    const plan = planForgeAll(s0);
    const s1 = forgeAllFold(s0);
    expect(s1.items).toEqual({ [R3]: 1 });
    // two 1★ merges (250g each) + one 2★ merge (500g)
    expect(s1.gold).toBe(200);
    expect(plan.steps.length).toBe(3);
    expect(plan.totalGold).toBe(1000);
    expect(plan.totalGold).toBe(s0.gold - s1.gold);
  });

  it("never auto-spends shards: shard-fee stacks stay untouched", () => {
    const s0 = slice({
      items: { [R1]: 2, [E3]: 2, [L1]: 2 },
      gold: 100000,
      soulShards: 999,
    });
    const s1 = forgeAllFold(s0);
    expect(s1.items[E3]).toBe(2); // epic 3★ → legendary costs shards
    expect(s1.items[L1]).toBe(2); // legendary star-ups cost shards
    expect(s1.soulShards).toBe(999);
    expect(s1.items[R2]).toBe(1); // the gold merge still happened
  });

  it("stops deterministically when gold runs dry mid-walk", () => {
    const s0 = slice({ items: { [R1]: 4 }, gold: 250 });
    const s1 = forgeAllFold(s0);
    expect(s1.items).toEqual({ [R1]: 2, [R2]: 1 });
    expect(s1.gold).toBe(0);
    expect(planForgeAll(s0).steps.length).toBe(1);
  });

  it("is independent of items-key insertion order", () => {
    const k1 = makeItemKey(W1, "rare", 1);
    const k2 = makeItemKey(W2, "rare", 1);
    // Gold for exactly one merge — canonical order must pick the same winner.
    const a = slice({ items: { [k1]: 2, [k2]: 2 }, gold: 250 });
    const b = slice({ items: { [k2]: 2, [k1]: 2 }, gold: 250 });
    expect(planForgeAll(a).steps.length).toBe(1);
    expect(forgeAllFold(a)).toEqual(forgeAllFold(b));
    expect(planForgeAll(a)).toEqual(planForgeAll(b));
    expect(forgeAllFold(a)).toEqual(forgeAllFold(a)); // and deterministic
  });

  it("flags equipped fuel and keeps the upgrade equipped (repair pass)", () => {
    const bare = slice({ items: { [R1]: 2 }, gold: 250 });
    expect(planForgeAll(bare).touchesEquipped).toBe(false);

    const worn = slice({
      items: { [R1]: 2 },
      loadouts: { knight: { weapon: R1 } },
      gold: 250,
    });
    expect(planForgeAll(worn).touchesEquipped).toBe(true);
    const s1 = forgeAllFold(worn);
    expect(s1.items).toEqual({ [R2]: 1 });
    expect(s1.loadouts.knight.weapon).toBe(R2);
    expect(countReferences(s1.loadouts, R2)).toBeLessThanOrEqual(s1.items[R2]);
  });

  it("no-ops (same reference) when nothing is forgeable", () => {
    const s0 = slice({ items: { [R1]: 1 }, gold: 99999 });
    expect(forgeAllFold(s0)).toBe(s0);
    expect(planForgeAll(s0).steps.length).toBe(0);
  });
});

describe("forgeableStackCount (the FAB pip)", () => {
  it("counts distinct stacks with an OK merge right now", () => {
    const a1 = makeItemKey(A1, "rare", 1);
    expect(
      forgeableStackCount(slice({ items: { [R1]: 2, [a1]: 2 }, gold: 250 }))
    ).toBe(2);
    expect(
      forgeableStackCount(slice({ items: { [R1]: 2, [a1]: 2 }, gold: 249 }))
    ).toBe(0);
    expect(forgeableStackCount(slice({ items: { [R1]: 1 }, gold: 999 }))).toBe(0);
  });
});
