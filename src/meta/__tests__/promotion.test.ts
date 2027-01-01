import { describe, expect, it } from "vitest";
import { DUNGEON_IDS } from "@/data/dungeons";
import { DEED_IDS, GOLD_TO, HEART_PIECES, MILESTONES, milestonesTo, PIECES_ON } from "@/data/milestones";
import { PROMOTIONS, stepOpen } from "@/data/promotions";
import { kingRise } from "@/data/rift";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { applyBattleGrant, type BattleGrantCtx } from "@/meta/battleGrant";
import { computeBattleRewards, type BattleRewards } from "@/meta/rewards";
import { addDeeds, addPieces, filledBy, looksOf, promotable, promoteFold, roadOf, type PromotionSlice } from "@/meta/promotion";
import { lookMilestones } from "@/data/looks";
import { TIER_IDS, type TierId } from "@/data/tiers";
import { freshSeals } from "@/meta/seals";
import { DEFAULT_SAVE, type PlayerSave } from "@/state/persistence";
import type { DeedId, Deeds, Quality } from "@/types";

const cycles = { week: 1, month: 1 };
/** Everything a step takes, to the last one. */
const all = (id: string, to: Quality): Deeds => Object.fromEntries(milestonesTo(id, to).map((m) => [m.deed, m.need]));
const done = (over: Partial<PromotionSlice> = {}): PromotionSlice => ({
  gold: 6000,
  unlockedUnits: ["knight", "archer", "rogue", "hunter"],
  deeds: { knight: all("knight", "epic") },
  hearts: { held: 0, pieces: 0, won: 0 },
  unitQuality: { knight: "rare" },
  seals: freshSeals(),
  ...over,
});

/** The deeds that take a move. */
const NEEDS: Partial<Record<DeedId, string>> = {
  secondWinds: "second_wind", stolen: "lifesteal", burns: "kindling", freezes: "frostbite", shocks: "paralyze", blinks: "blink", vanishes: "vanish",
  renews: "renew", cleaves: "cleave", lastStands: "last_stand", lastKills: "last_stand", helpers: "visage_ranger", helperKills: "visage_ranger",
};

describe("the milestones", () => {
  it("are three different ones for every unit that is not born Legendary, and grow with the quality", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const n = getUnitDef(id).rarity === "legendary" ? 0 : 3;
      const [rare, epic, legendary] = (["rare", "epic", "legendary"] as const).map((q) => milestonesTo(id, q));
      expect([rare.length, epic.length, legendary.length], id).toEqual([n, n, n]);
      for (const step of [rare, epic, legendary]) expect(new Set(step.map((m) => m.deed)).size, id).toBe(n);
      for (const [low, high] of [[rare, epic], [epic, legendary]])
        for (const m of low) for (const h of high) if (h.deed === m.deed) expect(h.need, `${id} ${m.deed}`).toBeGreaterThan(m.need * 2);
      // Nobody is asked for what only the move of a later step can do.
      for (const [step, moves] of [[rare, []], [epic, ["rare"]]] as const)
        for (const { deed } of step) for (const q of ["rare", "epic", "legendary"] as const) if (NEEDS[deed] === PROMOTIONS[id][q]?.move && NEEDS[deed]) expect(moves, `${id} ${deed}`).toContain(q);
    }
    for (const list of Object.values(MILESTONES)) for (const m of list) expect(DEED_IDS).toContain(m.deed);
  });
});

describe("the way to the next quality", () => {
  it("starts at Uncommon, and Rare takes 250 gold", () => {
    const green = done({ unitQuality: {}, deeds: { archer: all("archer", "rare") } });
    expect(roadOf(green, "archer")).toMatchObject({ to: "rare", gold: 250, open: true, ready: true });
    expect(roadOf(green, "rogue")).toMatchObject({ to: "rare", ready: false });
    expect(promoteFold(green, "archer")).toMatchObject({ gold: 5750, unitQuality: { archer: "rare" } });
    expect(GOLD_TO).toEqual({ rare: 250, epic: 5000, legendary: 40000 });
  });

  it("is its three milestones and 5,000 gold", () => {
    expect(roadOf(done(), "knight")).toMatchObject({ to: "epic", gold: 5000, open: true, earned: true, ready: true });
    for (const { deed } of milestonesTo("knight", "epic")) {
      const short = all("knight", "epic");
      short[deed]!--;
      expect(roadOf(done({ deeds: { knight: short } }), "knight"), deed).toMatchObject({ earned: false, ready: false });
    }
    expect(roadOf(done({ deeds: { archer: all("knight", "epic") } }), "knight")!.earned).toBe(false);
    expect(roadOf(done({ gold: 4999 }), "knight")).toMatchObject({ earned: true, ready: false });
    expect(roadOf(done({ unlockedUnits: [] }), "knight")).toBeNull();
  });

  it("costs its gold once, keeps what was done, and never happens too soon", () => {
    const up = promoteFold(done(), "knight");
    expect(up).toMatchObject({ gold: 1000, unitQuality: { knight: "epic" }, deeds: done().deeds });
    // On from there the same three count on.
    expect(roadOf(up, "knight")!.deeds.map((d) => d.have)).toEqual(milestonesTo("knight", "epic").map((m) => m.need));
    const early = done({ deeds: {} });
    expect(promoteFold(early, "knight")).toBe(early);
  });

  it("takes a Demon Heart to Legendary for whoever does not carry the lamp, and uses it up", () => {
    const epic = done({ gold: 50000, unitQuality: { knight: "epic" }, deeds: { knight: all("knight", "legendary") } });
    expect(roadOf(epic, "knight")).toMatchObject({ to: "legendary", gold: 40000, hearts: { have: 0, need: 1 }, earned: true, ready: false, lamp: true });
    expect(promoteFold(epic, "knight")).toBe(epic);
    const with2 = { ...epic, hearts: { held: 2, pieces: 3, won: 5 } };
    expect(promoteFold(with2, "knight")).toMatchObject({ gold: 10000, hearts: { held: 1, pieces: 3, won: 5 }, unitQuality: { knight: "legendary" } });
    // With the lamp it is the seals and nothing else, and no gold can hurry it.
    const lamp = roadOf({ ...with2, seals: { ...freshSeals(), hero: "knight", broken: ["depths"] } }, "knight")!;
    expect(lamp).toMatchObject({ to: "legendary", deeds: [], gold: 0, ready: false });
    expect([lamp.hearts, lamp.seals!.filter((s) => s.broken).length, lamp.seals!.length]).toEqual([undefined, 1, 9]);
  });

  it("is open only for those whose next look and move are in the game", () => {
    const everybody = done({
      gold: 1e9, unlockedUnits: DECKABLE_UNIT_IDS, hearts: { held: 99, pieces: 0, won: 99 },
      deeds: Object.fromEntries(DECKABLE_UNIT_IDS.map((id) => [id, { ...all(id, "rare"), ...all(id, "epic"), ...all(id, "legendary") }])),
    });
    expect(promotable(everybody)).toEqual(Object.keys(PROMOTIONS));
    const rare = { ...everybody, unitQuality: Object.fromEntries(Object.keys(PROMOTIONS).map((id) => [id, "rare" as const])) };
    expect(promotable(rare)).toEqual(["knight", "healer", "archer", "mage", "ranger", "warrior", "warlock", "ogre", "orc", "fire_mage", "ice_mage", "electric_mage", "arcane_mage", "assassin", "rogue", "trickster", "berserker", "holy_knight", "priest"]);
    for (const id of DECKABLE_UNIT_IDS) {
      const born = getUnitDef(id).rarity;
      expect(roadOf(rare, id)?.to ?? null, id).toBe(born === "legendary" ? null : "epic");
      expect(roadOf(rare, id)?.open ?? false, id).toBe(stepOpen(id, "epic"));
    }
  });
});

describe("a battle", () => {
  const save: PlayerSave = { ...DEFAULT_SAVE, unlockedUnits: ["knight", "archer"] };
  const none: BattleRewards = { gold: 0, xp: 0, chest: null, shards: 0, firstClear: false };
  const fight = (over: Partial<BattleGrantCtx> = {}) => ({ mode: "depths", floor: 5, dungeonId: "wilds", deck: ["knight", "archer"], outcome: "victory", tier: "hard", boss: true, cycles, ...over }) as BattleGrantCtx;

  it("adds what each of the band has done, won or lost", () => {
    const deeds = { knight: { taunts: 12, blows: 40 }, archer: { hits: 60 } };
    const once = applyBattleGrant(save, none, fight({ deeds }));
    expect(once.deeds).toEqual(deeds);
    expect(applyBattleGrant(once, none, fight({ deeds: { knight: { taunts: 3, stolen: 2.8 } }, outcome: "defeat" })).deeds)
      .toEqual({ knight: { taunts: 15, blows: 40, stolen: 2 }, archer: { hits: 60 } });
    expect(applyBattleGrant(once, none, fight()).deeds).toBe(once.deeds);
    expect(save.deeds).toEqual({});
  });

  it("says which milestones it has filled, the once", () => {
    const [first] = milestonesTo("knight", "epic");
    const before = done({ deeds: { knight: { [first.deed]: first.need - 5 } } });
    expect(filledBy(before, { knight: { [first.deed]: 4 } })).toEqual([]);
    expect(filledBy(before, { knight: { [first.deed]: 5 } })).toEqual([{ defId: "knight", says: first.says, need: first.need }]);
    const after = { ...before, deeds: addDeeds(before.deeds, { knight: { [first.deed]: 5 } }) };
    expect(filledBy(after, { knight: { [first.deed]: 5 } })).toEqual([]);
  });

  it("past Legendary, earns its spare looks: one milestone each, for nobody who is not Legendary yet", () => {
    const [banneret, champion] = lookMilestones("knight");
    const legend = (deeds: Deeds) => done({ unitQuality: { knight: "legendary" }, deeds: { knight: deeds } });
    // Not owned, not Legendary yet, or born one: nothing.
    expect(looksOf(done({ deeds: { knight: { [banneret.deed]: banneret.need } } }), "knight")).toEqual([]);
    expect(looksOf(done({ unitQuality: { warrior: "legendary" } }), "warrior")).toEqual([]);
    expect(looksOf(done(), "hunter")).toEqual([]);
    // A Legendary's: how far each is, and earned once it is full. Through the lamp it may be far from it.
    expect(looksOf(legend({}), "knight").map((l) => [l.name, l.have, l.need, l.earned])).toEqual([["The Banneret", 0, banneret.need, false], ["The Champion", 0, champion.need, false]]);
    const one = legend({ [banneret.deed]: banneret.need, [champion.deed]: champion.need - 1 });
    expect(looksOf(one, "knight").map((l) => l.earned)).toEqual([true, false]);
    expect(roadOf(one, "knight")).toBeNull();
    // The battle that fills one says so, like any milestone, and only once.
    expect(filledBy(one, { knight: { [champion.deed]: 1, [banneret.deed]: 50 } })).toEqual([{ defId: "knight", says: champion.says, need: champion.need }]);
    expect(filledBy({ ...one, deeds: addDeeds(one.deeds, { knight: { [champion.deed]: 1 } }) }, { knight: { [champion.deed]: 9 } })).toEqual([]);
  });

  it("with the Fallen King leaves a piece of a Demon Heart every time, two on Hard, a whole one on Elite, and no other boss does", () => {
    const pay = (dungeonId: string, over = {}) => computeBattleRewards({ mode: "depths", floor: 5, dungeonId, outcome: "victory", unlockedUnits: DECKABLE_UNIT_IDS, chestSeed: 7, isBoss: true, tier: "elite", ...over } as never);
    for (const id of DUNGEON_IDS) expect(pay(id).heartPieces, id).toBeUndefined();
    for (const bossCleared of [false, true]) for (const tier of TIER_IDS) expect(pay("rift", { bossCleared, tier }).heartPieces).toBe(PIECES_ON[tier]);
    expect([PIECES_ON.normal, PIECES_ON.hard, PIECES_ON.elite, HEART_PIECES]).toEqual([1, 2, 5, 5]);
    expect([pay("rift", { outcome: "defeat" }).heartPieces, pay("rift", { isBoss: false }).heartPieces, pay("yard").heartPieces]).toEqual([undefined, undefined, undefined]);
    const after = (hearts: PlayerSave["hearts"], tier: TierId) => applyBattleGrant({ ...save, hearts }, pay("rift", { tier }), fight({ dungeonId: "rift", tier })).hearts;
    expect(after({ held: 1, pieces: 2, won: 3 }, "elite")).toEqual({ held: 2, pieces: 2, won: 4 });
    expect(after({ held: 1, pieces: 2, won: 3 }, "normal")).toEqual({ held: 1, pieces: 3, won: 3 });
    expect(after({ held: 0, pieces: 4, won: 0 }, "hard")).toEqual({ held: 1, pieces: 1, won: 0 });
    // Five wins on Normal are one heart.
    let h: PlayerSave["hearts"] = { held: 0, pieces: 0, won: 0 };
    for (let i = 0; i < 5; i++) h = addPieces(h, 1, "normal");
    expect(h).toEqual({ held: 1, pieces: 0, won: 0 });
  });

  it("makes him two levels stronger each time, up to level 99, on Elite only", () => {
    expect([0, 1, 2, 6, 7, 40].map((n) => kingRise(n, "elite"))).toEqual([0, 2, 4, 12, 13, 13]);
    for (const tier of ["normal", "hard"] as const) expect([0, 1, 40].map((n) => kingRise(n, tier))).toEqual([0, 0, 0]);
  });
});
