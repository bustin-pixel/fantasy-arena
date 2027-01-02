// The Nine Seals (meta/seals): who may carry the lamp and when, what breaks a seal and what
// does not, that the ninth makes the hero a Legendary, the stranger with the ninth, the book's
// chapters, one round after another on Normal, Hard and Elite with the Archivist's piece
// between them, and that all of it comes back out of a save.

import { describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { ITEM_LINES } from "@/data/items";
import { RIFT } from "@/data/rift";
import { BOSS_LINES, CHAPTERS, chapterText, FOUND, FOUND_SAYS, LAMP, LAST_WORD, LOOT, LOOT_TAKEN, STRANGER, TALE } from "@/data/sealStory";
import { nextTier, TIER_IDS, type TierId } from "@/data/tiers";
import { applyBattleGrant, type BattleGrantCtx } from "@/meta/battleGrant";
import { GUIDE_BY_ID } from "@/meta/guides";
import { roadOf } from "@/meta/promotion";
import {
  allBroken, bookCalls, canCarry, chaptersOf, chooseHero, deskCalls, endRound, foldSeals, freshSeals, HEROES, lampWaits, lastWordWaits, heroIsReady, knocking, newsIn, nextSeal, NINTH,
  payStranger, readBook, refuseStranger, sealAtStake, sealNews, STRANGER_PRICE, strangerDeals, strangerFights, strangerWaits, lootOwed, roundOver, takeLoot, taleOwed, type SealFacts, type SealSave,
} from "@/meta/seals";
import { DEFAULT_SAVE, migrateSave, riftOpen, tierOpen, type PlayerSave } from "@/state/persistence";

const EIGHT = DUNGEON_IDS.filter((id) => id !== NINTH);
const won = (over: Partial<PlayerSave> = {}): PlayerSave => ({
  ...structuredClone(DEFAULT_SAVE),
  dungeons: { ...DEFAULT_SAVE.dungeons, depths: { highestClearedFloor: getDungeon("depths").floors } },
  ...over,
});
const on = (seals: Partial<SealSave>, over: Partial<PlayerSave> = {}): PlayerSave => won({ seals: { ...freshSeals(), hero: "knight", ...seals }, ...over });
const facts = (over: Partial<SealFacts> = {}): SealFacts => ({ dungeonId: "depths", tier: "normal", boss: true, won: true, deck: ["knight", "archer"], ...over });
const back = (s: PlayerSave): PlayerSave => migrateSave(JSON.parse(JSON.stringify(s)));
const cycles = { week: 1, month: 1 };
const fight = (s: PlayerSave, over: Partial<BattleGrantCtx> = {}) =>
  applyBattleGrant(s, { gold: 0, xp: 0, chest: null, shards: 0, firstClear: true }, { mode: "depths", floor: 9, dungeonId: "wilds", tier: "normal", boss: true, outcome: "victory", deck: ["knight", "archer"], cycles, ...over });

describe("who carries the lamp", () => {
  it("is asked after the first boss, and not before", () => {
    expect(knocking(DEFAULT_SAVE)).toBe(false);
    expect(canCarry(DEFAULT_SAVE, "knight")).toBe(false);
    expect(chooseHero(DEFAULT_SAVE, "knight")).toBe(DEFAULT_SAVE);
    expect(knocking({ ...DEFAULT_SAVE, dungeons: { depths: { highestClearedFloor: getDungeon("depths").floors - 1 } } })).toBe(false);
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

  it("finds the seals of whoever is dead already broken, and the ninth sold", () => {
    expect(chooseHero(won(), "knight").seals.broken).toEqual(["depths"]);
    const two = won({ dungeons: { depths: { highestClearedFloor: 99 }, [NINTH]: { highestClearedFloor: 99 }, wilds: { highestClearedFloor: 1 } } });
    expect(chooseHero(two, "knight").seals).toMatchObject({ broken: ["depths"], sold: true });
    // On Hard it is what has been beaten on Hard.
    const hard = won({ seals: { ...freshSeals(), round: "hard", before: ["knight"] }, dungeons: { depths: { highestClearedFloor: 99 }, wilds: { highestClearedFloor: 99, clearedTiers: { hard: true } } } });
    expect(chooseHero(hard, "mage").seals).toMatchObject({ round: "hard", hero: "mage", broken: ["wilds"] });
  });

  it("is somebody else every time, and not a Legendary while there is another", () => {
    const hard = (over: Partial<PlayerSave>, before = ["knight"]) => won({ seals: { ...freshSeals(), round: "hard", before }, ...over });
    const able = (s: PlayerSave) => HEROES.filter((h) => canCarry(s, h));
    expect(able(hard({}))).toEqual(["healer", "archer", "mage"]);
    expect(able(hard({ unitQuality: { knight: "legendary", mage: "legendary" } }))).toEqual(["healer", "archer"]);
    expect(able(hard({ unitQuality: { healer: "legendary", archer: "legendary", mage: "legendary" } }))).toEqual(["healer", "archer", "mage"]);
    expect(able(hard({}, ["knight", "mage"]))).toEqual(["healer", "archer"]);
  });
});

describe("a seal", () => {
  const save = on({});

  it("breaks when its boss falls to a band with the hero in it, on the difficulty of its round", () => {
    for (const round of TIER_IDS) for (const tier of TIER_IDS) {
      const news = sealNews(on({ round }), facts({ tier }));
      if (round === tier) expect(news, round).toMatchObject({ broke: "depths", next: { round } });
      else expect(news, `${tier} in ${round}`).toBeNull();
    }
    expect(sealNews(save, facts())).toMatchObject({ hero: "knight", broke: "depths", sold: false, risen: false, next: { broken: ["depths"] } });
    // In any place (the user, 2027-01-01).
    for (const deck of [["archer", "knight"], ["archer", "mage", "healer", "knight"]]) expect(sealNews(save, facts({ deck })), deck.join()).toMatchObject({ broke: "depths" });
  });

  it("holds against everything else", () => {
    for (const not of [{ won: false }, { boss: false }, { deck: ["archer", "mage"] }, { deck: ["archer"] }]) {
      expect(sealNews(save, facts(not)), JSON.stringify(not)).toBeNull();
    }
    // (Nobody carries the lamp, and the first of them has been found.)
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
    for (const round of TIER_IDS) expect(Object.keys(BOSS_LINES[round]).sort()).toEqual([...DUNGEON_IDS].sort());
    expect(new Set(TIER_IDS.flatMap((round) => Object.values(BOSS_LINES[round]).flatMap((l) => [l.meets, l.falls]))).size).toBe(DUNGEON_IDS.length * 6);
    expect(sealAtStake(save, facts())?.broke).toBe("depths");
    expect(sealAtStake(save, facts({ deck: ["archer", "mage"] }))).toBeNull();
  });
});

describe("the first seal", () => {
  const before = structuredClone(DEFAULT_SAVE);

  it("is found under the first boss to fall, whoever is there, and breaks nothing yet", () => {
    for (const deck of [["knight", "archer"], ["berserker"]]) {
      expect(sealNews(before, facts({ deck }))).toEqual({ hero: null, found: true, broke: "depths", sold: false, king: false, risen: false, next: before.seals });
    }
    expect(sealAtStake(before, facts())).toMatchObject({ found: true, broke: "depths" });
    for (const not of [{ won: false }, { boss: false }, { tier: "hard" as const }, { dungeonId: NINTH }, { dungeonId: RIFT.id }]) expect(sealNews(before, facts(not)), JSON.stringify(not)).toBeNull();
    // Only the first; and nobody who is in a later round finds one again.
    expect(sealNews(won(), facts({ dungeonId: "bonefields" }))).toBeNull();
    expect(sealNews({ ...before, seals: { ...freshSeals(), round: "hard", before: ["knight"] } }, facts({ tier: "hard" }))).toBeNull();
    expect(sealNews(on({}), facts())!.found).toBe(false);
  });

  it("is told of once, before anything else, and only on Normal", () => {
    expect(taleOwed(before)).toBe(false);
    expect(taleOwed(won())).toBe(true);
    // Once it is told, the lamp waits until somebody takes it.
    expect([lampWaits(before), lampWaits(won()), lampWaits(readBook(won())), lampWaits(readBook(on({})))]).toEqual([false, false, true, false]);
    expect(chaptersOf(won()).slice(0, 4)).toEqual([...TALE]);
    expect(taleOwed(readBook(won()))).toBe(false);
    expect(taleOwed(on({}))).toBe(false);
    expect(taleOwed(won({ seals: { ...freshSeals(), round: "hard", before: ["knight"] } }))).toBe(false);
  });

  it("makes whoever takes the lamp Rare, for nothing, and nobody who is that already", () => {
    expect(chooseHero(won(), "mage")).toMatchObject({ unitQuality: { mage: "rare" }, gold: won().gold });
    expect(chooseHero(won({ unitQuality: { mage: "epic" } }), "mage").unitQuality).toEqual({ mage: "epic" });
    // No seal, no spark: it comes with the first one this hero breaks.
    const dry = won({ seals: { ...freshSeals(), round: "hard", before: ["knight"] } });
    const hero = chooseHero(dry, "mage");
    expect([hero.seals.broken, hero.unitQuality]).toEqual([[], {}]);
    expect(fight(hero, { tier: "hard", deck: ["mage"] }).unitQuality).toEqual({ mage: "rare" });
    // Loading a save changes nobody.
    expect(back(on({ broken: ["depths"] })).unitQuality).toEqual({});
  });

  it("says what becomes of whoever carries the lamp where it is given, and of a piece of gear nowhere", () => {
    const story = [...FOUND, ...Object.values(FOUND_SAYS), ...TALE.map((id) => CHAPTERS[id].text), CHAPTERS.names.text, CHAPTERS.knock.text];
    for (const s of story) expect(s).not.toMatch(/legendary/i);
    const cards = GUIDE_BY_ID.lamp.steps(won()).map((c) => c.text);
    for (const s of [LAMP.ask.normal, LAMP.gone.normal, cards.join(" ")]) expect(s).toMatch(/Legendary/);
    // (The user: "nothing about any legendary item".)
    const all = [...story, LAMP.ask.normal, LAMP.gone.normal, ...cards, ...(["jailers", "stranger", "guards", "rift"] as const).map((id) => CHAPTERS[id].text), ...Object.values(STRANGER.normal)];
    for (const s of all) expect(String(s)).not.toMatch(/\bitem|relic|reward|prize|\bgear\b|piece/i);
  });

  it("leaves the warband as it is: whoever took the lamp breaks the next one from any place in it", () => {
    const s = chooseHero(won(), "mage");
    expect([s.seals.hero, s.deck]).toEqual(["mage", DEFAULT_SAVE.deck]);
    expect(s.deck[0]).not.toBe("mage");
    expect(sealNews(s, facts({ dungeonId: "bonefields", deck: s.deck }))).toMatchObject({ broke: "bonefields" });
  });

  it("is followed by the next one, all the way to the Bandit King's", () => {
    expect(nextSeal(freshSeals())).toBeNull();
    expect(nextSeal(on({ broken: ["depths"] }).seals)).toBe("bonefields");
    expect(nextSeal(on({ broken: ["depths", "wilds"] }).seals)).toBe("bonefields");
    expect(nextSeal(on({ broken: EIGHT }).seals)).toBe(NINTH);
    expect(nextSeal(on({ broken: EIGHT, sold: true }).seals)).toBeNull();
    expect(nextSeal(on({ broken: [...EIGHT, NINTH], sold: true, ninth: "won" }).seals)).toBeNull();
  });
});

describe("the ninth seal", () => {

  it("makes the hero Legendary there and then, for nothing, bought or fought for", () => {
    let s = chooseHero(won(), "knight");
    for (const id of DUNGEON_IDS) s = fight(s, { dungeonId: id });
    expect(strangerDeals(s.seals)).toBe(true);
    expect([s.unitQuality, s.seals.broken.length]).toEqual([{ knight: "rare" }, 8]);
    const paid = payStranger({ ...s, gold: STRANGER_PRICE });
    expect(paid).toMatchObject({ gold: 0, unitQuality: { knight: "legendary" } });
    const beaten = fight({ ...s, gold: 5, unitQuality: { knight: "epic" } }, { dungeonId: "yard" });
    expect(beaten).toMatchObject({ gold: 5, unitQuality: { knight: "legendary" }, hearts: { held: 0, pieces: 0, won: 0 } });
    expect(allBroken(beaten.seals) && allBroken(paid.seals)).toBe(true);
    expect(roadOf(beaten, "knight")).toBeNull();
    // Whoever had them all before it was so finds the same.
    expect(back({ ...beaten, unitQuality: { knight: "epic" } }).unitQuality).toEqual({ knight: "legendary" });
  });
});

describe("the stranger", () => {
  const early = on({ sold: true, broken: EIGHT.slice(1) }, { gold: STRANGER_PRICE });
  const last = on({ sold: true, broken: EIGHT }, { gold: STRANGER_PRICE });

  it("waits from the day the Bandit King falls, and deals when his seal is the last", () => {
    expect(strangerWaits(freshSeals())).toBe(false);
    expect([strangerWaits(early.seals), strangerDeals(early.seals)]).toEqual([true, false]);
    expect(payStranger(early)).toBe(early);
    expect(strangerDeals(on({ broken: EIGHT }).seals)).toBe(false);
    expect(strangerDeals(last.seals)).toBe(true);
  });

  it("wants a million for it, in every round, and nothing else", () => {
    expect(STRANGER_PRICE).toBe(1_000_000);
    const bag = { ...last, gold: last.gold - 1, items: { "ember_charm:legendary:3": 2 } };
    expect(payStranger(bag)).toBe(bag);
    const s = payStranger(last);
    expect(s).toMatchObject({ gold: 0, seals: { ninth: "paid" } });
    expect([riftOpen(last), riftOpen(s), strangerWaits(s.seals)]).toEqual([false, true, false]);
    for (const round of TIER_IDS) {
      const at = { ...last, seals: { ...last.seals, round } };
      expect([payStranger({ ...at, gold: at.gold - 1 }).seals.ninth, payStranger(at).gold], round).toEqual([null, 0]);
    }
  });

  it("fights only a band with the lamp in it, and remembers it", () => {
    expect(strangerFights(last.seals, ["knight", "archer"])).toBe(true);
    expect(strangerFights(last.seals, ["archer", "knight"])).toBe(true);
    expect(strangerFights(last.seals, ["archer", "mage"])).toBe(false);
    expect(strangerFights(early.seals, ["knight"])).toBe(false);
    expect(refuseStranger(early)).toBe(early);
    const s = refuseStranger(last);
    expect([last.seals.fought, s.seals.fought, back(s).seals.fought]).toEqual([false, true, true]);
    expect(refuseStranger(s)).toBe(s);
    // A fight lost takes nothing, and he is there again.
    expect([s.gold, strangerDeals(s.seals)]).toEqual([last.gold, true]);
  });

  it("or a fight in the yard, on Elite as hard as a +1 key", () => {
    const yard = facts({ dungeonId: "yard" });
    expect(getDungeon("yard").levels).toEqual({ normal: 35, hard: 60, elite: 85 });
    expect(sealNews(early, yard)).toBeNull();
    expect(sealNews(last, { ...yard, won: false })).toBeNull();
    expect(sealNews(last, yard)).toMatchObject({ broke: NINTH, risen: true, next: { ninth: "won" } });
  });
});

describe("the end of it", () => {
  const nine = { broken: [...EIGHT, NINTH], sold: true, ninth: "paid" as const };

  it("is the Fallen King, whoever went down there", () => {
    expect(sealNews(on(nine), facts({ dungeonId: "rift" }))).toMatchObject({ king: true, risen: false, next: { kingFell: true } });
    expect(sealNews(on(nine), facts({ dungeonId: "rift", deck: ["archer", "knight"] }))).toMatchObject({ king: true });
    expect(sealNews(on(nine), facts({ dungeonId: "rift", tier: "elite" }))).toBeNull();
    expect(sealNews(on({ ...nine, kingFell: true }), facts({ dungeonId: "rift" }))).toBeNull();
  });
});

describe("the chest of the King's Hand", () => {
  const his = (round: TierId, before: string[] = []) => on({ round, before, broken: [...EIGHT, NINTH], sold: true, ninth: "won", taken: before.length });

  it("is the player's as soon as he is beaten, or paid and gone", () => {
    const last = on({ broken: EIGHT, sold: true });
    expect(lootOwed(last.seals)).toBe(false);
    expect(lootOwed(foldSeals(last, sealNews(last, facts({ dungeonId: "yard" }))).seals)).toBe(true);
    expect(lootOwed(payStranger({ ...last, gold: STRANGER_PRICE }).seals)).toBe(true);
    expect([lootOwed(DEFAULT_SAVE.seals), lootOwed(won().seals)]).toEqual([false, false]);
  });

  it("holds any piece there is, Legendary, one star, and one of them is all there is to take", () => {
    for (const line of Object.keys(ITEM_LINES)) expect(takeLoot(his("normal"), line).items[`${line}:legendary:1`], line).toBe(1);
    const s = takeLoot(his("normal"), "ember_charm");
    expect(s.seals).toEqual({ ...his("normal").seals, taken: 1 });
    expect([lootOwed(s.seals), takeLoot(s, "ember_charm") === s]).toEqual([false, true]);
    expect(takeLoot(his("normal"), "a_big_hat").items).toEqual({});
    expect(takeLoot(his("hard", ["mage"]), "ember_charm").seals).toMatchObject({ round: "hard", taken: 2 });
    expect(back(s).seals).toEqual(s.seals);
  });

  it("is not lost to whoever leaves it standing until the next round", () => {
    const late = endRound(readBook({ ...his("normal"), seals: { ...his("normal").seals, kingFell: true } }));
    expect([late.seals.round, lootOwed(late.seals), lootOwed(back(late).seals)]).toEqual(["hard", true, true]);
    expect(lootOwed(takeLoot(late, "ember_charm").seals)).toBe(false);
  });

  it("stands there too for a save from when the Archivist gave it", () => {
    const old = (seals: object) => migrateSave({ ...structuredClone(DEFAULT_SAVE), seals: { ...freshSeals(), taken: undefined, done: undefined, ...seals } } as never).seals;
    const nine = { hero: "knight", broken: [...EIGHT, NINTH], sold: true, ninth: "won" };
    expect(lootOwed(old({ ...nine, given: false }))).toBe(true);
    // Rounds that were over by then had theirs.
    expect(lootOwed(old({ round: "hard", before: ["mage"] }))).toBe(false);
    const all = old({ ...nine, round: "elite", before: ["mage", "archer"], kingFell: true, given: true });
    expect([lootOwed(all), roundOver(all)]).toEqual([false, false]);
  });
});

describe("the Archivist's last word", () => {
  const over = (round: TierId, before: string[] = []) => on({ round, before, broken: [...EIGHT, NINTH], sold: true, ninth: "won", kingFell: true, taken: before.length + 1 });

  it("is there once the last boss is dead and the end of the story read", () => {
    const s = over("normal");
    expect([roundOver(s.seals), lastWordWaits(s), deskCalls(s)]).toEqual([true, false, true]);
    expect([lastWordWaits(readBook(s)), deskCalls(readBook(s))]).toEqual([true, true]);
    expect(roundOver(on({ broken: [...EIGHT, NINTH], ninth: "won" }).seals)).toBe(false);
  });

  it("begins the next round, and gives nothing away", () => {
    const s = endRound(over("normal"));
    expect(s.items).toEqual({});
    expect(s.seals).toEqual({ ...freshSeals(), round: "hard", before: ["knight"], taken: 1 });
    expect([knocking(s), bookCalls(s), chaptersOf(s)]).toEqual([true, true, ["names", "knock"]]);
    expect(endRound(s)).toBe(s);
    expect(endRound(over("hard", ["mage"])).seals).toMatchObject({ round: "elite", before: ["mage", "knight"] });
  });

  it("is the end of it after Elite", () => {
    const s = endRound(readBook(over("elite", ["mage", "archer"])));
    expect(s.seals).toMatchObject({ round: "elite", hero: "knight", kingFell: true, done: true });
    expect([roundOver(s.seals), deskCalls(s), endRound(s) === s]).toEqual([false, false, true]);
    expect(back(s).seals).toEqual(s.seals);
  });
});

describe("the three rounds, one after another", () => {
  const cycles = { week: 1, month: 1 };
  const beat = (s: PlayerSave, dungeonId: string, tier: TierId) =>
    applyBattleGrant(s, { gold: 0, xp: 0, chest: null, shards: 0, firstClear: true }, { mode: "depths", floor: getDungeon(dungeonId).floors, dungeonId, tier, boss: true, outcome: "victory", deck: [s.seals.hero ?? "knight"], cycles });
  const opens = (s: PlayerSave) => TIER_IDS.map((t) => `${DUNGEON_IDS.filter((id) => tierOpen(s, id, t)).length}${tierOpen(s, RIFT.id, t) ? "+rift" : ""}`);

  it("open the next difficulty only with the last boss dead, and make three of the four Legendary", () => {
    let s = structuredClone(DEFAULT_SAVE);
    for (const [i, tier] of TIER_IDS.entries()) {
      s = beat(s, "depths", tier);
      s = readBook(chooseHero(s, HEROES[i]));
      expect(s.seals).toMatchObject({ round: tier, hero: HEROES[i], broken: ["depths"] });
      for (const id of DUNGEON_IDS) s = beat(s, id, tier);
      const before = opens(s);
      expect(before[i]).toBe("9");
      if (i < 2) expect(before[i + 1]).toBe("0");
      s = beat(s, "yard", tier);
      expect(s.unitQuality[HEROES[i]]).toBe("legendary");
      expect(opens(s)[i]).toBe("9+rift");
      if (i < 2) expect(opens(s)[i + 1]).toBe("0");
      s = back(takeLoot(s, "ember_charm"));
      expect(s.items["ember_charm:legendary:1"]).toBe(i + 1);
      s = beat(s, RIFT.id, tier);
      const next = nextTier(tier);
      if (next) expect(opens(s)[i + 1]).toBe("9");
      s = back(readBook(s));
      expect(lastWordWaits(s)).toBe(true);
      s = endRound(s);
      expect(s.seals.round).toBe(next ?? "elite");
    }
    expect(Object.keys(s.unitQuality).sort()).toEqual(HEROES.slice(0, 3).sort());
    expect(Object.values(s.items).reduce((a, b) => a + b, 0)).toBe(3);
    expect(opens(s)).toEqual(["9+rift", "9+rift", "9+rift"]);
  });

  it("each tell it in words of their own, with every name filled in by the book", () => {
    for (const id of Object.keys(CHAPTERS) as (keyof typeof CHAPTERS)[]) {
      const said = TIER_IDS.map((t) => chapterText(id, t));
      // (How it all began is told on Normal and never again.)
      expect(new Set(said).size, id).toBe((TALE as readonly string[]).includes(id) ? 1 : 3);
      for (const s of said) expect(s.replace(/\{(hero|last|first)\}/g, ""), id).not.toMatch(/[{}]/);
      expect(said[0]).not.toMatch(/\{(last|first)\}/);
    }
    expect(LAMP.ask.normal).not.toMatch(/\{/);
    for (const t of TIER_IDS) expect([LAST_WORD[t], LOOT[t], LOOT_TAKEN, ...Object.values(STRANGER[t])].every((s) => s.length > 0), t).toBe(true);
  });
});

describe("the black book", () => {
  it("is written as the story goes, and calls when there is something new", () => {
    expect(chaptersOf(DEFAULT_SAVE)).toEqual([]);
    expect(bookCalls(DEFAULT_SAVE)).toBe(false);
    expect(chaptersOf(won())).toEqual([...TALE, "names", "knock"]);
    // Read, but the question who goes is still open.
    expect(bookCalls(readBook(won()))).toBe(true);
    const chosen = readBook(on({}));
    expect(bookCalls(chosen)).toBe(false);
    // Every broken seal is news: its lock has yet to spring open.
    expect([...chaptersOf(on({ round: "hard", before: ["mage"] }, { dungeons: {} }))]).toEqual(["names", "knock"]);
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
    expect(chaptersOf(on({ sold: true }))).toEqual([...TALE, "names", "knock", "stranger"]);
  });
});

describe("in a save", () => {
  it("comes back as it was", () => {
    for (const seals of [{}, { round: "hard" as const, before: ["mage"], broken: ["wilds"] }, { round: "elite" as const, before: ["mage", "archer"] }, { broken: ["wilds"], read: ["names", "knock"] }, { sold: true, broken: EIGHT }, { sold: true, broken: [...EIGHT, NINTH], ninth: "won" as const, kingFell: true, read: ["names", "depths"] }]) {
      const s = on(seals);
      expect(back(s).seals).toEqual(s.seals);
    }
  });

  it("is put right where it cannot be", () => {
    const odd = (seals: unknown) => migrateSave({ version: 30, seals } as never).seals;
    expect(odd(undefined)).toEqual(freshSeals());
    expect(odd({ hero: "bloater", broken: ["depths"], kingFell: true })).toEqual(freshSeals());
    expect(odd({ hero: "knight", broken: ["depths", "depths", "rift", NINTH], kingFell: true, read: ["knock", "depths", "yard", 4] })).toEqual({ ...freshSeals(), hero: "knight", broken: ["depths"], read: ["knock", "depths"] });
    // Nobody goes twice, and only so many have gone.
    expect(odd({ round: "hard", before: ["knight", "mage"], hero: "knight", given: true })).toEqual({ ...freshSeals(), round: "hard", before: ["knight"], taken: 1 });
  });

  it("is not there in an older one, and whoever has won is asked at once", () => {
    const s = migrateSave({ version: 26, dungeons: { wilds: { highestClearedFloor: 9, clearedTiers: { hard: true } } } } as never);
    expect(s.seals).toEqual(freshSeals());
    expect(bookCalls(s)).toBe(true);
  });

  it("from before the rounds keeps every difficulty that stood open, and its quest is the first round", () => {
    const old = migrateSave({
      version: 29, unlockedUnits: ["knight", "archer"],
      dungeons: {
        depths: { highestClearedFloor: 99, clearedTiers: { hard: true, elite: true } },
        bonefields: { highestClearedFloor: 99, clearedTiers: { hard: true } },
        wilds: { highestClearedFloor: 99 },
        overgrowth: { highestClearedFloor: 2 },
      },
      seals: { hero: "knight", broken: ["depths"], read: ["names", "knock", "depths"] },
      hearts: { held: 1, won: 2 },
    } as never);
    const stand = (id: string) => TIER_IDS.filter((t) => tierOpen(old, id, t)).join();
    expect(["depths", "bonefields", "wilds", "overgrowth", RIFT.id].map(stand)).toEqual(["normal,hard,elite", "normal,hard,elite", "normal,hard", "normal", ""]);
    expect(old.seals).toMatchObject({ round: "normal", hero: "knight", broken: ["depths", "bonefields", "wilds"], before: [] });
    expect(old.hearts).toEqual({ held: 1, pieces: 0, won: 2 });
    expect(back(old)).toEqual(old);
    // And the day nobody ever opened anything.
    expect(TIER_IDS.filter((t) => tierOpen(DEFAULT_SAVE, "depths", t))).toEqual(["normal"]);
  });

  it("that had all nine broken keeps the mountain open, and can go on from there", () => {
    const all = Object.fromEntries(DUNGEON_IDS.map((id) => [id, { highestClearedFloor: 99, clearedTiers: { hard: true, elite: true } }]));
    const old = migrateSave({ version: 29, dungeons: { ...all, [RIFT.id]: { highestClearedFloor: 99, clearedTiers: { elite: true } } }, seals: { hero: "knight", broken: [...EIGHT, NINTH], sold: true, ninth: "paid", kingFell: true } } as never);
    expect(TIER_IDS.map((t) => tierOpen(old, RIFT.id, t))).toEqual([true, true, true]);
    expect([roundOver(old.seals), lootOwed(old.seals)]).toEqual([true, true]);
    expect(endRound(takeLoot(old, "ember_charm")).seals).toEqual({ ...freshSeals(), round: "hard", before: ["knight"], taken: 1 });
  });
});
