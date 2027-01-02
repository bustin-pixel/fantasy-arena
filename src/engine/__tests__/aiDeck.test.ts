// AIDeck — budgeted enemy generation: every deck costs 4 (four that anybody
// starts with) or 7 (a legendary 4, and three of them), obeys the deck rules, and never fields the
// Druid (priced out as the intentional balance outlier).
import { describe, it, expect } from "vitest";
import { generateEnemyDeck, rivalBudget, unitCost } from "@/engine/AIDeck";
import { getUnitDef } from "@/data/units";

describe("AIDeck — budgeted enemy decks", () => {
  it("costs 4 or 7 with valid composition (500 seeds)", () => {
    for (let seed = 1; seed <= 500; seed++) {
      const deck = generateEnemyDeck(seed);
      expect(deck).toHaveLength(4);
      expect(new Set(deck).size).toBe(4); // no duplicates
      const legendaries = deck.filter(
        (id) => getUnitDef(id).rarity === "legendary"
      );
      expect(legendaries.length).toBeLessThanOrEqual(1);
      const total = deck.reduce((s, id) => s + unitCost(id), 0);
      expect(total).toBe(legendaries.length ? 7 : 4);
      expect(deck).not.toContain("summoner"); // Druid priced out
    }
  });

  it("brings a legendary about one time in eleven", () => {
    let n = 0;
    for (let seed = 1; seed <= 2200; seed++) if (generateEnemyDeck(seed).some((id) => getUnitDef(id).rarity === "legendary")) n++;
    expect(n).toBeGreaterThan(150);
    expect(n).toBeLessThan(250);
  });

  it("is deterministic in the seed, and varies across seeds", () => {
    expect(generateEnemyDeck(42)).toEqual(generateEnemyDeck(42));
    const distinct = new Set(
      Array.from({ length: 50 }, (_, i) => generateEnemyDeck(i + 1).join(","))
    );
    expect(distinct.size).toBeGreaterThan(10);
  });

  it("meets a band of several born Legendaries with all but one as many", () => {
    const born = ["aegis_knight", "seraph", "archmage", "hunter"];
    expect(rivalBudget(["knight", "healer", "archer", "mage"])).toBeUndefined();
    expect(rivalBudget(["knight", "seraph", "archer", "mage"])).toBeUndefined();
    for (const n of [2, 3, 4]) {
      const band = [...born.slice(0, n), "knight", "healer"].slice(0, 4);
      for (let seed = 1; seed <= 150; seed++) {
        const deck = generateEnemyDeck(seed, 4, rivalBudget(band));
        expect(new Set(deck).size).toBe(4);
        expect(deck.filter((id) => getUnitDef(id).rarity === "legendary")).toHaveLength(n - 1);
        expect(deck).not.toContain("summoner");
      }
    }
  });

  it("honors an explicit budget (progression hook)", () => {
    for (let seed = 1; seed <= 100; seed++) {
      const deck = generateEnemyDeck(seed, 4, 8);
      const total = deck.reduce((s, id) => s + unitCost(id), 0);
      expect(total).toBe(8);
    }
  });
});
