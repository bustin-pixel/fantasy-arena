// The Nine Seals (meta/seals): who may carry the lamp and when, what breaks a seal and what
// does not, that the ninth makes the hero a Legendary, the stranger with the ninth, the book's chapters, and that
// all of it comes back out of a save.

import { describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { BOSS_LINES, CHAPTERS } from "@/data/sealStory";
import { applyBattleGrant, type BattleGrantCtx } from "@/meta/battleGrant";
import { roadOf } from "@/meta/promotion";
import {
  allBroken, bookCalls, canCarry, chaptersOf, chooseHero, freshSeals, goodPieces, HEROES, heroIsReady, isGoodPiece, knocking, newsIn, NINTH,
  payStranger, readBook, refuseStranger, sealAtStake, sealNews, STRANGER_GOLD, strangerDeals, strangerFights, strangerWaits, type SealFacts, type SealSave,
} from "@/meta/seals";
import { DEFAULT_SAVE, migrateSave, riftOpen, type PlayerSave } from "@/state/persistence";

const EIGHT = DUNGEON_IDS.filter((id) => id !== NINTH);
const won = (over: Partial<PlayerSave> = {}): PlayerSave => ({
  ...structuredClone(DEFAULT_SAVE),
  dungeons: { ...DEFAULT_SAVE.dungeons, depths: { highestClearedFloor: 9, clearedTiers: { hard: true } } },
  ...over,
});
const on = (seals: Partial<SealSave>, over: Partial<PlayerSave> = {}): PlayerSave => won({ seals: { ...freshSeals(), hero: "knight", ...seals }, ...over });
const facts = (over: Partial<SealFacts> = {}): SealFacts => ({ dungeonId: "depths", tier: "elite", boss: true, won: true, deck: ["knight", "archer"], ...over });
const back = (s: PlayerSave): PlayerSave => migrateSave(JSON.parse(JSON.stringify(s)));

describe("who carries the lamp", () => {
  it("is asked after the first win on Hard, and not before", () => {
    expect(knocking(DEFAULT_SAVE)).toBe(false);
    expect(canCarry(DEFAULT_SAVE, "knight")).toBe(false);
    expect(chooseHero(DEFAULT_SAVE, "knight")).toBe(DEFAULT_SAVE);
    expect(knocking(won())).toBe(true);
    expect(canCarry(won(), "knight")).toBe(true);
  });

  it("is one of the first four, whoever has a Legendary form to go to and is owned", () => {
    expect(HEROES).toEqual(["knight", "healer", "archer", "mage"]);
    expect(HEROES.filter(heroIsReady)).toEqual(HEROES);
    expect(chooseHero(won(), "healer").seals.hero).toBe("healer");
    for (const id of ["berserker", "rogue", "hunter"]) expect(canCarry(won(), id), id).toBe(false);
    expect(canCarry(won({ unlockedUnits: ["archer"] }), "knight")).toBe(false);
  });

  it("is chosen once", () => {
    const s = chooseHero(won(), "knight");
    expect(s.seals.hero).toBe("knight");
    expect(chooseHero(s, "knight")).toBe(s);
  });
});

describe("a seal", () => {
  const save = on({});

  it("breaks when its boss falls on Elite to a band with the hero in front", () => {
    expect(sealNews(save, facts())).toMatchObject({ hero: "knight", broke: "depths", sold: false, risen: false, next: { broken: ["depths"] } });
  });

  it("holds against everything else", () => {
    for (const not of [{ won: false }, { boss: false }, { tier: "hard" as const }, { tier: "normal" as const }, { deck: ["archer", "knight"] }, { deck: ["archer"] }]) {
      expect(sealNews(save, facts(not)), JSON.stringify(not)).toBeNull();
    }
    expect(sealNews({ ...save, seals: freshSeals() }, facts())).toBeNull();
    expect(sealNews(on({ broken: ["depths"] }), facts())).toBeNull();
  });

  it("is not there under the Rogue's Den: he has sold it", () => {
    const news = sealNews(save, facts({ dungeonId: NINTH }))!;
    expect(news).toMatchObject({ broke: null, sold: true, risen: false });
    expect(strangerWaits(news.next)).toBe(true);
    expect(sealNews({ ...save, seals: news.next }, facts({ dungeonId: NINTH }))).toBeNull();
  });

  it("has a boss with something to say, before and after", () => {
    expect(Object.keys(BOSS_LINES).sort()).toEqual([...DUNGEON_IDS].sort());
    expect(new Set(Object.values(BOSS_LINES).flatMap((l) => [l.meets, l.falls])).size).toBe(DUNGEON_IDS.length * 2);
    expect(sealAtStake(save, facts())?.broke).toBe("depths");
    expect(sealAtStake(save, facts({ deck: ["archer", "knight"] }))).toBeNull();
  });
});

describe("the ninth seal", () => {
  const cycles = { week: 1, month: 1 };
  const fight = (s: PlayerSave, over: Partial<BattleGrantCtx> = {}) =>
    applyBattleGrant(s, { gold: 0, xp: 0, chest: null, shards: 0, firstClear: true }, { mode: "depths", floor: 9, dungeonId: "wilds", tier: "elite", boss: true, outcome: "victory", deck: ["knight", "archer"], cycles, ...over });

  it("makes the hero Legendary there and then, for nothing, bought or fought for", () => {
    let s = chooseHero(won(), "knight");
    for (const id of DUNGEON_IDS) s = fight(s, { dungeonId: id });
    expect(strangerDeals(s.seals)).toBe(true);
    expect([s.unitQuality, s.seals.broken.length]).toEqual([{}, 8]);
    const paid = payStranger({ ...s, gold: STRANGER_GOLD }, null);
    expect(paid).toMatchObject({ gold: 0, unitQuality: { knight: "legendary" } });
    const beaten = fight({ ...s, gold: 5, unitQuality: { knight: "epic" } }, { dungeonId: "yard" });
    expect(beaten).toMatchObject({ gold: 5, unitQuality: { knight: "legendary" }, hearts: { held: 0, won: 0 } });
    expect(allBroken(beaten.seals) && allBroken(paid.seals)).toBe(true);
    expect(roadOf(beaten, "knight")).toBeNull();
    // Whoever had them all before it was so finds the same.
    expect(back({ ...beaten, unitQuality: { knight: "epic" } }).unitQuality).toEqual({ knight: "legendary" });
  });
});

describe("the stranger", () => {
  const early = on({ sold: true, broken: EIGHT.slice(1) }, { gold: 99999 });
  const last = on({ sold: true, broken: EIGHT }, { gold: STRANGER_GOLD });

  it("waits from the day the Bandit King falls, and deals when his seal is the last", () => {
    expect(strangerWaits(freshSeals())).toBe(false);
    expect([strangerWaits(early.seals), strangerDeals(early.seals)]).toEqual([true, false]);
    expect(payStranger(early, null)).toBe(early);
    expect(strangerDeals(on({ broken: EIGHT }).seals)).toBe(false);
    expect(strangerDeals(last.seals)).toBe(true);
  });

  it("takes gold", () => {
    expect(payStranger({ ...last, gold: STRANGER_GOLD - 1 }, null).seals.ninth).toBeNull();
    const s = payStranger(last, null);
    expect(s).toMatchObject({ gold: 0, seals: { ninth: "paid" } });
    expect([riftOpen(last), riftOpen(s), strangerWaits(s.seals)]).toEqual([false, true, false]);
  });

  it("or one good piece that nobody is wearing", () => {
    expect(["ember_charm:rare:3", "ember_charm:epic:2", "ember_charm:epic:3", "ember_charm:legendary:1", "junk"].map(isGoodPiece)).toEqual([false, false, true, true, false]);
    const bag = { ...last, gold: 0, items: { "ember_charm:epic:3": 1, "soldiers_blade:epic:3": 2, "ember_charm:rare:3": 4 }, loadouts: { knight: { trinket: "ember_charm:epic:3", weapon: "soldiers_blade:epic:3" } } };
    expect(goodPieces(bag)).toEqual(["soldiers_blade:epic:3"]);
    expect(payStranger(bag, "ember_charm:epic:3")).toBe(bag);
    const s = payStranger(bag, "soldiers_blade:epic:3");
    expect(s.items["soldiers_blade:epic:3"]).toBe(1);
    expect(allBroken(s.seals)).toBe(true);
  });

  it("fights only whoever has the lamp in front, and remembers it", () => {
    expect(strangerFights(last.seals, ["knight", "archer"])).toBe(true);
    expect(strangerFights(last.seals, ["archer", "knight"])).toBe(false);
    expect(strangerFights(early.seals, ["knight"])).toBe(false);
    expect(refuseStranger(early)).toBe(early);
    const s = refuseStranger(last);
    expect([last.seals.fought, s.seals.fought, back(s).seals.fought]).toEqual([false, true, true]);
    expect(refuseStranger(s)).toBe(s);
    // A fight lost takes nothing, and he is there again.
    expect([s.gold, strangerDeals(s.seals)]).toEqual([last.gold, true]);
  });

  it("or a fight in the yard, as hard as a +1 key", () => {
    const yard = facts({ dungeonId: "yard" });
    expect(getDungeon("yard").levels.elite).toBe(85);
    expect(sealNews(early, yard)).toBeNull();
    expect(sealNews(last, { ...yard, won: false })).toBeNull();
    expect(sealNews(last, yard)).toMatchObject({ broke: NINTH, risen: true, next: { ninth: "won" } });
  });
});

describe("the end of it", () => {
  const nine = { broken: [...EIGHT, NINTH], sold: true, ninth: "paid" as const };

  it("is the Fallen King, with the hero in front", () => {
    expect(sealNews(on(nine), facts({ dungeonId: "rift" }))).toMatchObject({ king: true, risen: false, next: { kingFell: true } });
    expect(sealNews(on(nine), facts({ dungeonId: "rift", deck: ["archer", "knight"] }))).toBeNull();
    expect(sealNews(on({ ...nine, kingFell: true }), facts({ dungeonId: "rift" }))).toBeNull();
  });
});

describe("the black book", () => {
  it("is written as the story goes, and calls when there is something new", () => {
    expect(chaptersOf(DEFAULT_SAVE)).toEqual([]);
    expect(bookCalls(DEFAULT_SAVE)).toBe(false);
    expect(chaptersOf(won())).toEqual(["names", "knock"]);
    // Read, but the question who goes is still open.
    expect(bookCalls(readBook(won()))).toBe(true);
    const chosen = readBook(on({}));
    expect(bookCalls(chosen)).toBe(false);
    // Every broken seal is news: its lock has yet to spring open.
    const three = { ...chosen, seals: { ...chosen.seals, broken: EIGHT.slice(0, 3) } };
    expect(newsIn(three)).toEqual(["jailers", ...EIGHT.slice(0, 3)]);
    expect(bookCalls(three)).toBe(true);
    expect(newsIn(readBook(three))).toEqual([]);
    expect(readBook(readBook(three))).toEqual(readBook(three));
  });

  it("has every chapter in it at the end, in one order whatever came first", () => {
    const order = Object.keys(CHAPTERS);
    const all = on({ broken: [...EIGHT, NINTH], sold: true, ninth: "won", kingFell: true });
    expect([...chaptersOf(all)].sort()).toEqual([...order].sort());
    expect(chaptersOf(on({ sold: true }))).toEqual(["names", "knock", "stranger"]);
  });
});

describe("in a save", () => {
  it("comes back as it was", () => {
    for (const seals of [{}, { broken: ["wilds"], read: ["names", "knock"] }, { sold: true, broken: EIGHT }, { sold: true, broken: [...EIGHT, NINTH], ninth: "won" as const, kingFell: true, read: ["names", "depths"] }]) {
      const s = on(seals);
      expect(back(s).seals).toEqual(s.seals);
    }
  });

  it("is put right where it cannot be", () => {
    const odd = (seals: unknown) => migrateSave({ version: 27, seals } as never).seals;
    expect(odd(undefined)).toEqual(freshSeals());
    expect(odd({ hero: "bloater", broken: ["depths"], kingFell: true })).toEqual(freshSeals());
    expect(odd({ hero: "knight", broken: ["depths", "depths", "rift", NINTH], kingFell: true, read: ["knock", "depths", "yard", 4] })).toEqual({ ...freshSeals(), hero: "knight", broken: ["depths"], read: ["knock", "depths"] });
  });

  it("is not there in an older one, and whoever has won on Hard is asked at once", () => {
    const s = migrateSave({ version: 26, dungeons: { wilds: { highestClearedFloor: 9, clearedTiers: { hard: true } } } } as never);
    expect(s.seals).toEqual(freshSeals());
    expect(bookCalls(s)).toBe(true);
  });
});
