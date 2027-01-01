// New-player guides specs — the rules are pure (meta/guides), so the pacing,
// the walk through a guide and the three gifts are all checked headlessly.
import { describe, expect, it } from "vitest";
import { TALENTS_SHUT } from "@/meta/commander";
import {
  ALL_GUIDE_IDS,
  DELVE,
  firstItemOwed,
  firstPathsOwed,
  FORGE_GIFT_LINES,
  freshGuides,
  GUIDE_BY_ID,
  GUIDES,
  guideStep,
  INTROS,
  PLACES,
  nextGuide,
  nextIntro,
  pathsCard,
  REPLAYABLE_GUIDES,
  sanitizeGuides,
  startGuide,
  veteranGuides,
  welcomeQuest,
  withBattlePlayed,
  withForgeGift,
  withGuideReplay,
  withGuidesSeen,
  withWelcomeQuest,
  type GuideRun,
  type GuideSaveSlice,
} from "@/meta/guides";
import { DEFAULT_SAVE, migrateSave, type PlayerSave } from "@/state/persistence";
import { DEED_IDS } from "@/data/milestones";
import { chooseHero, readBook } from "@/meta/seals";
import {
  canCombine,
  combineFold,
  mergeCost,
  mergeCostFor,
} from "@/meta/inventory";
import { applyShopPurchase, rollDailyStock, shopPriceFor } from "@/meta/shop";
import {
  applyClaimQuest,
  describeQuest,
  sanitizeQuests,
  WELCOME_QUEST_ASK,
  WELCOME_QUEST_ID,
} from "@/meta/quests";
import { QUEST_ACTIVE_MAX } from "@/meta/economy";
import { ITEM_LINES, makeItemKey } from "@/data/items";

const fresh = (): PlayerSave => migrateSave(null);

/** A new save that has finished first launch and come back from `battles`. */
function played(battles: number, over: Partial<PlayerSave> = {}): PlayerSave {
  const s = fresh();
  return {
    ...s,
    ...over,
    guides: { ...s.guides, seen: ["welcome"], battles, ...over.guides },
  };
}

const everywhere = () => true;
const nowhere = () => false;
const only =
  (...roots: string[]) =>
  (sel: string) =>
    roots.includes(sel);

describe("the tables", () => {
  it("ids are unique across guides, introductions and dungeon cards", () => {
    expect(new Set(ALL_GUIDE_IDS).size).toBe(ALL_GUIDE_IDS.length);
  });

  it("every guide has one to five steps, with wording that fits the card", () => {
    const variants: GuideSaveSlice[] = [
      fresh(),
      // gifts given: the welcome quest pinned, the forge pair in the Bag
      withForgeGift(withWelcomeQuest(fresh()), "ember_charm"),
      // an existing player replaying: no gifts
      migrateSave({ version: 19 }),
    ];
    for (const g of GUIDES) {
      for (const s of variants) {
        const steps = g.steps(s);
        expect(steps.length, g.id).toBeGreaterThanOrEqual(1);
        expect(steps.length, g.id).toBeLessThanOrEqual(5);
        for (const step of steps) {
          expect(step.text.length, `${g.id}: ${step.text}`).toBeLessThanOrEqual(190);
          // Only <b> is parsed; any other tag would print as text.
          expect(step.text.replace(/<\/?b>/g, ""), g.id).not.toMatch(/[<>]/);
          // A try-it step needs something to tap.
          if (step.tap) expect(step.anchor, g.id).toBeTruthy();
        }
      }
    }
  });

  it("every introduction is one short line and leads to a real guide", () => {
    for (const intro of INTROS) {
      for (const s of [fresh(), migrateSave({ version: 19 })]) {
        const text = intro.text(s);
        expect(text.length, intro.id).toBeLessThanOrEqual(110);
        expect(text.replace(/<\/?b>/g, ""), intro.id).not.toMatch(/[<>]/);
      }
      if (intro.guide) {
        expect(GUIDE_BY_ID[intro.guide], intro.id).toBeDefined();
        expect(GUIDE_BY_ID[intro.guide].intro).toBe(intro.id);
      }
    }
  });

  it("nothing in a guide can be skipped: the replay list leaves first launch out", () => {
    expect(REPLAYABLE_GUIDES.map((g) => g.id)).not.toContain("welcome");
    // Nor the Collection's last card, which only sends the player Home.
    expect(REPLAYABLE_GUIDES.map((g) => g.id)).not.toContain("roster");
    // Nor the one about going up a quality: it is about whoever can at that moment.
    expect(REPLAYABLE_GUIDES.map((g) => g.id)).not.toContain("rise");
    // Nor the lamp's: it is given once.
    expect(REPLAYABLE_GUIDES.map((g) => g.id)).not.toContain("lamp");
    // Nor the War Table's, while its talents are shut.
    expect(REPLAYABLE_GUIDES.some((g) => g.id === "cmd")).toBe(!TALENTS_SHUT);
    expect(REPLAYABLE_GUIDES.length).toBe(GUIDES.length - (TALENTS_SHUT ? 5 : 4));
  });
});

describe("first launch", () => {
  it("a new save starts with Welcome and nothing else", () => {
    const s = fresh();
    expect(nextIntro(s)).toBeNull();
    expect(nextGuide(s, everywhere, new Set())?.id).toBe("welcome");
    // Even with every screen somehow open, no other guide may start.
    const others = GUIDES.filter((g) => g.id !== "welcome").map((g) => g.root);
    expect(nextGuide(s, only(...others), new Set())).toBeNull();
  });

  it("Welcome is a card, then the gate and The Depths", () => {
    const steps = GUIDE_BY_ID.welcome.steps(fresh());
    expect(steps).toHaveLength(3);
    expect(steps[0].anchor).toBeUndefined();
    expect(steps[0].anyTap).toBe(true);
    expect(steps.slice(1).every((x) => x.tap)).toBe(true);
    expect(steps[1].anchor).toContain(".gatehouse-hit.gate");
    expect(steps[2].anchor).toContain("depths");
  });

  it("the dungeon's panel is explained before Enter Dungeon", () => {
    // The Depths tap ends Welcome; the panel's guide starts in the same visit.
    const s = withGuidesSeen(fresh(), ["welcome"]);
    expect(nextGuide(s, only(".atlas-enter"), new Set(["home"]), "welcome")?.id).toBe("atlas2");
    const steps = GUIDE_BY_ID.atlas2.steps(s);
    expect(steps[0].text).toContain("dungeon");
    expect(steps.map((x) => x.anchor).join(" ")).toMatch(
      /tier-pills.*info-sub.*enemies.*rewards.*quest-hint/
    );
    // Only the last step is a tap: Enter Dungeon.
    expect(steps.filter((x) => x.tap)).toHaveLength(1);
    expect(steps.slice(-1)[0].anchor).toBe(".atlas-enter");
    // Replayed later, it explains the panel but does not force a descent.
    const later = GUIDE_BY_ID.atlas2.steps(played(3));
    expect(later).toHaveLength(steps.length - 1);
    expect(later.some((x) => x.tap)).toBe(false);
  });

  it("once the first battle starts, Welcome never comes back", () => {
    const s = withGuidesSeen(fresh(), ["welcome"]);
    expect(nextGuide(s, only(".pager"), new Set())).toBeNull();
    // ...and nothing is introduced before a battle has been played.
    expect(nextIntro(s)).toBeNull();
  });
});

describe("introductions on Home", () => {
  it("one per battle, in order, each only when ready", () => {
    let s = played(1);
    expect(nextIntro(s)?.id).toBe("i-warband");
    // Opening the Collection starts its guide, which uses the introduction up.
    s = withGuidesSeen(s, ["i-warband", "warband"]);
    expect(nextIntro(s)).toBeNull(); // same battle: nothing more
    s = withBattlePlayed(s);
    expect(nextIntro(s)?.id).toBe("i-shop");
    s = withGuidesSeen(s, ["i-shop", "shop"]);
    s = withBattlePlayed(s);
    expect(nextIntro(s)?.id).toBe("i-quests");
  });

  it("a new player's journey: the seal, then the band, the gear, the stall, the forge, the board", () => {
    let s = withBattlePlayed({ ...withGuidesSeen(fresh(), ["welcome"]), dungeons: { depths: { highestClearedFloor: 8 } }, items: { [makeItemKey("soldiers_blade", "rare", 1)]: 1 } });
    const told: string[] = [];
    for (let i = 0; i < 6; i++) {
      const next = nextIntro(s)!;
      told.push(next.id);
      s = withGuidesSeen(s, [next.id, ...(next.guide ? [next.guide] : [])]);
      expect(nextIntro(s), next.id).toBeNull(); // one new thing each time they come home
      if (next.id === "i-knock") {
        // At the desk it is the story's turn, and only the story's: not a word about the shelves.
        expect(nextGuide(s, only(GUIDE_BY_ID.shelf.root), new Set())).toBeNull();
        // The lamp is explained when its page lies open, and called for as long as nobody has it.
        expect(nextGuide(s, only(GUIDE_BY_ID.shelf.root, PLACES.lamp), new Set())?.id).toBe("lamp");
        s = withGuidesSeen(s, ["lamp"]);
        expect(nextIntro(withBattlePlayed(readBook(s)))?.id).toBe("i-lamp");
        s = readBook(chooseHero(s, "mage"));
        expect(nextGuide(s, only(GUIDE_BY_ID.shelf.root), new Set())).toBeNull();
      }
      s = withBattlePlayed(s);
    }
    expect(told).toEqual(["i-knock", "i-warband", "i-gear", "i-shop", "i-forge", "i-quests"]);
    expect(nextGuide(s, only(GUIDE_BY_ID.shelf.root), new Set())?.id).toBe("shelf");
  });

  it("the first unit to have earned a quality is pointed out, and the gold stays the player's", () => {
    const full = { ...played(5), gold: 250, deeds: { archer: Object.fromEntries(DEED_IDS.map((d) => [d, 1e9])) as never } };
    expect(nextIntro(full)?.id).toBe("i-warband"); // nobody has shown them a unit's page yet
    const s = { ...full, guides: { ...full.guides, seen: ["welcome", "i-warband", "warband", "unit"] } };
    expect(nextIntro(s)).toMatchObject({ id: "i-rise", guide: "rise" });
    expect(nextIntro(s)!.text(s)).toContain("Archer");
    expect(nextGuide(s, only(PLACES.collection), new Set())?.id).toBe("rise");
    const steps = GUIDE_BY_ID.rise.steps(s);
    expect(steps[0].anchor).toContain('data-unit="archer"');
    expect(steps.slice(-1)[0].tap).toBeUndefined();
    expect(nextIntro({ ...s, gold: 249 })?.id).not.toBe("i-rise");
    // Not to anybody who has done it before; whoever carries the lamp has not.
    expect(nextIntro({ ...s, unitQuality: { cleric: "rare" } } as never)?.id).not.toBe("i-rise");
    expect(nextIntro({ ...s, unitQuality: { knight: "rare" }, seals: { ...s.seals, hero: "knight", broken: ["depths"] } })?.id).toBe("i-rise");
  });

  it("putting one away does not use it up: it is still next after more battles", () => {
    let s = played(1);
    for (let i = 0; i < 4; i++) s = withBattlePlayed(s);
    expect(nextIntro(s)?.id).toBe("i-warband");
  });

  it("walking into a place drops its introduction without spending the battle's slot", () => {
    let s = played(2);
    expect(nextIntro(s)?.id).toBe("i-warband");
    // The player opens the Shop by themselves: its guide plays.
    s = withGuidesSeen(s, ["i-shop", "shop"]);
    expect(nextIntro(s)?.id).toBe("i-warband"); // still owed, still this battle
    s = withGuidesSeen(s, ["i-warband", "warband"]);
    s = withBattlePlayed(s);
    // The Shop's turn is skipped: nothing left to introduce there.
    expect(nextIntro(s)?.id).toBe("i-quests");
  });

  it("Gear waits for an item, and the Forge follows the Gear guide", () => {
    const done = ["i-warband", "warband", "i-quests", "quests", "i-shop", "shop"];
    let s = played(4, { guides: { ...freshGuides(), seen: ["welcome", ...done], battles: 4, introAt: 3 } });
    expect(nextIntro(s)).toBeNull(); // no gear, nothing else ready
    s = { ...s, items: { [makeItemKey("soldiers_blade", "rare", 1)]: 1 } };
    expect(nextIntro(s)?.id).toBe("i-gear");
    s = withGuidesSeen(s, ["i-gear", "gear"]);
    expect(nextIntro(s)).toBeNull(); // the Forge is the NEXT battle's
    s = withBattlePlayed(s);
    expect(nextIntro(s)?.id).toBe("i-forge");
    expect(nextIntro(s)?.text(s)).toContain("free");
  });

  it("the War Table waits for a talent point; Arena and Endless for their turn", () => {
    const all = INTROS.filter((i) => !["i-cmd", "i-arena", "i-endless"].includes(i.id));
    const seenIds = ["welcome", ...all.flatMap((i) => [i.id, i.guide ?? ""])].filter(Boolean);
    let s = played(6, { guides: { ...freshGuides(), seen: seenIds, battles: 6, introAt: 5 } });
    expect(nextIntro(s)).toBeNull();
    s = { ...s, commanderXp: 100000 };
    // (Shut for now, nobody is sent there.)
    if (!TALENTS_SHUT) {
      expect(nextIntro(s)?.id).toBe("i-cmd");
      s = withGuidesSeen(s, ["i-cmd", "cmd"]);
    }
    s = withBattlePlayed(s);
    expect(nextIntro(s)?.id).toBe("i-arena");
    s = withBattlePlayed(withGuidesSeen(s, ["i-arena"]));
    expect(nextIntro(s)).toBeNull();
    // The pit opens with the last boss of Normal (data/rift storyBeaten).
    s = { ...s, dungeons: { ...s.dungeons, depths: { highestClearedFloor: 9 } } };
    expect(nextIntro(s)).toBeNull();
    s = { ...s, dungeons: { ...s.dungeons, rift: { highestClearedFloor: 5 } } };
    expect(nextIntro(s)?.id).toBe("i-endless");
  });

  it("teaches nothing at the War Table while its talents are shut", () => {
    const s = played(6, { guides: { ...freshGuides(), seen: GUIDES.map((g) => g.id).filter((id) => id !== "cmd").concat("i-cmd"), battles: 6, introAt: 5 } });
    expect(nextGuide({ ...s, commanderXp: 100000 }, (root) => root === ".cmd-head", new Set())?.id).toBe(TALENTS_SHUT ? undefined : "cmd");
  });

  it("the story goes first, whoever hears it: the knocking, and the man at the gate", () => {
    const hard = { depths: { highestClearedFloor: 9, clearedTiers: { hard: true } } };
    let s = withBattlePlayed(migrateSave({ version: 19, dungeons: hard } as never));
    expect(nextIntro(s)).toMatchObject({ id: "i-knock", anchor: ".pager-tab:nth-child(3)" });
    // Whoever has given the lamp already is past that.
    s = { ...s, seals: { ...s.seals, hero: "knight" } };
    expect(nextIntro(s)).toBeNull();
    expect(nextIntro({ ...s, seals: { ...s.seals, sold: true } })?.id).toBe("i-stranger");
  });

  it("an existing save is never introduced to anything", () => {
    const s = migrateSave({ version: 19, wins: 40, losses: 9, gold: 9999 });
    expect(nextIntro(s)).toBeNull();
    expect(nextGuide(s, everywhere, new Set())).toBeNull();
    expect(nextIntro(withBattlePlayed(s))).toBeNull();
  });
});

describe("which guide starts", () => {
  it("only where the player is, and only once", () => {
    const s = played(1);
    expect(nextGuide(s, nowhere, new Set())).toBeNull();
    expect(nextGuide(s, only(GUIDE_BY_ID.warband.root), new Set())?.id).toBe("warband");
    const after = withGuidesSeen(s, ["warband"]);
    expect(nextGuide(after, only(GUIDE_BY_ID.warband.root), new Set())?.id).not.toBe("warband");
  });

  it("one guide per visit: nothing follows Your warband in the Collection itself", () => {
    const s = played(1, { items: { [makeItemKey("soldiers_blade", "rare", 1)]: 1 } });
    const here = only(GUIDE_BY_ID.warband.root);
    expect(nextGuide(s, here, new Set())?.id).toBe("warband");
    const after = withGuidesSeen(s, ["warband"]);
    expect(nextGuide(after, here, new Set(["collection"]), "warband")).toBeNull();
    expect(nextGuide(after, here, new Set())?.id).toBe("gear"); // next visit
  });

  it("Your warband ends on the Equip tap, and the unit's panel takes over", () => {
    const steps = GUIDE_BY_ID.warband.steps(played(1));
    expect(steps).toHaveLength(2);
    expect(steps.every((x) => x.tap)).toBe(true);
    expect(steps[1].text).toContain("Equip"); // what the button says
    // The panel is its own place, so its guide may start in the same visit.
    const after = withGuidesSeen(played(1), ["warband"]);
    const open = only(GUIDE_BY_ID.warband.root, GUIDE_BY_ID.unit.root);
    expect(nextGuide(after, open, new Set(["collection"]), "warband")?.id).toBe("unit");
  });

  it("the way Home runs straight on from the unit's panel, with nothing on Remove, warbands 1 2 3 or the filters", () => {
    const here = only(GUIDE_BY_ID.warband.root);
    const visited = new Set(["collection", "unit"]);
    const s = withGuidesSeen(played(1), ["warband", "unit"]);
    expect(nextGuide(s, here, visited, "unit")?.id).toBe("roster");
    const steps = GUIDE_BY_ID.roster.steps(s);
    expect(steps.map((x) => x.text).join(" ")).toMatch(/Home/);
    expect(steps.map((x) => x.text).join(" ")).not.toMatch(/Remove|three warbands|Owned|<b>All/);
    // Its first step puts the panel away before pointing at the Collection.
    expect(steps[0].pre?.join()).toContain(".detail-close");
    // Only straight on from the panel: after anything else the visit is over.
    expect(nextGuide(s, here, visited, "warband")).toBeNull();
    expect(nextGuide(s, here, visited)).toBeNull();
  });

  it("with a piece in the Bag, Gear comes straight after the unit's panel", () => {
    const blade = { [makeItemKey("soldiers_blade", "rare", 1)]: 1 };
    const here = only(GUIDE_BY_ID.warband.root);
    const visited = new Set(["collection", "unit"]);
    const owns = withGuidesSeen(played(1, { items: blade }), ["warband", "unit"]);
    // The panel's last card is about gear slots, so the Bag comes next...
    expect(GUIDE_BY_ID.unit.steps(owns).slice(-1)[0].text).toContain("gear slots");
    expect(nextGuide(owns, here, visited, "unit")?.id).toBe("gear");
    expect(GUIDE_BY_ID.gear.steps(owns)[0].pre?.join()).toContain(".detail-close");
    // ...then the way Home.
    const geared = withGuidesSeen(owns, ["gear"]);
    expect(nextGuide(geared, here, visited, "gear")?.id).toBe("roster");
    // After that the visit is over: it sends the player Home.
    const carded = withGuidesSeen(geared, ["roster"]);
    expect(nextGuide(carded, here, visited, "roster")).toBeNull();
    // With nothing to equip, it follows the panel directly.
    const none = withGuidesSeen(played(1), ["warband", "unit"]);
    expect(nextGuide(none, here, visited, "unit")?.id).toBe("roster");
  });

  it("a new player's chests hold a piece until they own one", () => {
    const blade = { [makeItemKey("soldiers_blade", "rare", 1)]: 1 };
    expect(firstItemOwed(fresh())).toBe(true);
    expect(firstItemOwed(played(1))).toBe(true); // lost, or left early
    expect(firstItemOwed(played(1, { items: blade }))).toBe(false);
    // Sold or merged away later: the Bag guide has been had, no more forcing.
    expect(firstItemOwed(withGuidesSeen(played(4), ["gear"]))).toBe(false);
    // A save from before the guides is never scripted.
    const vet = { ...fresh(), guides: veteranGuides(12) };
    expect(firstItemOwed(vet)).toBe(false);
    expect(firstPathsOwed(vet)).toBe(false);
  });

  it("the first choice of path is scripted until the paths card has been shown", () => {
    expect(firstPathsOwed(fresh())).toBe(true);
    expect(firstPathsOwed(withGuidesSeen(fresh(), [DELVE.paths]))).toBe(false);
  });

  it("the Collection's run ends by sending the player Home", () => {
    const steps = GUIDE_BY_ID.roster.steps(played(1));
    const last = steps.slice(-1)[0];
    expect(last.tap).toBe(true);
    expect(last.anchor).toContain(".pager-tab");
    expect(last.text).toMatch(/Home.*next battle/);
    // Nothing comes before it: the cards on Remove, the three warbands and the
    // All chip went on 2026-12-28 (asked for).
    expect(steps.length).toBe(1);
  });

  it("Legendaries plays when any Legendary that is still a rumor is tapped", () => {
    const def = GUIDE_BY_ID.legend;
    // Any Legendary, not one by name; only while locked with no price.
    expect(def.root).toContain('[data-rarity="legendary"]');
    expect(def.root).toContain(".locked.big");
    expect(def.root).toContain(".lock-only");
    expect(def.root).not.toMatch(/slime/i);
    // Nothing leads the player to it: it does not run on from another guide.
    expect(def.follows).toBeUndefined();
    const here = only(GUIDE_BY_ID.warband.root);
    const s = withGuidesSeen(played(1), ["warband", "unit", "gear", "roster"]);
    expect(nextGuide(s, here, new Set())).toBeNull();
    // Its own place: it can play in a visit that has had the Collection's guide.
    const tapped = only(GUIDE_BY_ID.warband.root, def.root);
    expect(nextGuide(s, tapped, new Set(["collection", "unit"]))?.id).toBe("legend");
    // Explains the system, then opens that unit's panel on its rumor.
    const steps = def.steps(s);
    expect(steps.some((x) => x.tap)).toBe(false);
    expect(steps[0].text).toMatch(/Legendary.*gold alone.*earned/i);
    expect(steps[1].pre?.join()).toContain(".armoury-card.big");
    expect(steps[1].anchor).toBe(".detail-lockhint");
  });

  it("the unit's panel guide explains tendencies", () => {
    const steps = GUIDE_BY_ID.unit.steps(played(1));
    expect(steps[0].text).toContain("tendency");
    expect(steps[0].anchor).toContain(".detail-tendency-blurb");
  });

  it("Gear and the Forge wait for a piece of gear", () => {
    const empty = played(1);
    expect(nextGuide(withGuidesSeen(empty, ["warband", "roster", "legend"]), only(GUIDE_BY_ID.gear.root), new Set())).toBeNull();
    expect(nextGuide(empty, only(".smith-screen"), new Set())).toBeNull();
  });

  it("a book is its own place, so its guide can follow the shelf's", () => {
    const s = withGuidesSeen(played(6), ["shelf"]);
    const open = only(GUIDE_BY_ID.shelf.root, GUIDE_BY_ID["book-boons"].root);
    expect(nextGuide(s, open, new Set(["compendium"]))?.id).toBe("book-boons");
  });
});

describe("walking a guide", () => {
  const run = (): GuideRun => {
    const out = startGuide(GUIDE_BY_ID.warband, played(1));
    if (!("run" in out)) throw new Error("did not start");
    return out.run;
  };
  const step = (r: GuideRun, ...events: Parameters<typeof guideStep>[1][]) => {
    let cur = r;
    for (const e of events) {
      const out = guideStep(cur, e);
      if (!("run" in out)) return out;
      cur = out.run;
    }
    return { run: cur };
  };

  it("a try-it step waits for the tap, then for the next control", () => {
    const r = run();
    expect(r.steps[0].tap).toBe(true);
    // Next does move on (the layer only offers it when the control is missing).
    const waiting = step(r, { kind: "tapped" });
    expect("run" in waiting && waiting.run.phase).toBe("wait");
    expect("run" in waiting && waiting.run.index).toBe(0);
    const arrived = step(r, { kind: "tapped" }, { kind: "arrived" });
    expect("run" in arrived && arrived.run.index).toBe(1);
    expect("run" in arrived && arrived.run.phase).toBe("show");
  });

  it("stray events are no-ops", () => {
    const r = run();
    expect(guideStep(r, { kind: "arrived" })).toEqual({ run: r });
    expect(guideStep(r, { kind: "timeout", anchorPresent: true })).toEqual({ run: r });
    const panel = startGuide(GUIDE_BY_ID.unit, played(1));
    if (!("run" in panel)) throw new Error("did not start");
    const read = panel.run; // a Next step
    expect(read.steps[0].tap).toBeUndefined();
    expect(guideStep(read, { kind: "tapped" })).toEqual({ run: read });
    const waiting: GuideRun = { ...r, phase: "wait" };
    expect(guideStep(waiting, { kind: "next" })).toEqual({ run: waiting });
    expect(guideStep(waiting, { kind: "tapped" })).toEqual({ run: waiting });
  });

  it("a tap that leads nowhere is forgiven once, then the guide moves on (never a trap)", () => {
    const r = run();
    const again = step(r, { kind: "tapped" }, { kind: "timeout", anchorPresent: true });
    expect("run" in again && again.run).toMatchObject({ index: 0, phase: "show", misses: 1 });
    const moved = step(
      r,
      { kind: "tapped" },
      { kind: "timeout", anchorPresent: true },
      { kind: "tapped" },
      { kind: "timeout", anchorPresent: true }
    );
    expect("run" in moved && moved.run).toMatchObject({ index: 1, phase: "show", misses: 0 });
    // The control vanished without the next one appearing: move on at once.
    const gone = step(r, { kind: "tapped" }, { kind: "timeout", anchorPresent: false });
    expect("run" in gone && gone.run.index).toBe(1);
  });

  it("finishes on the last step, by Next or by its tap", () => {
    const r = run();
    const last: GuideRun = { ...r, index: r.steps.length - 1 };
    expect(last.steps[last.index].tap).toBe(true);
    expect(guideStep(last, { kind: "tapped" })).toEqual({ done: "finished" });
    expect(guideStep(last, { kind: "next" })).toEqual({ done: "finished" });
  });

  it("the place closing under it aborts, from either phase", () => {
    const r = run();
    expect(guideStep(r, { kind: "lost" })).toEqual({ done: "aborted" });
    expect(guideStep({ ...r, phase: "wait" }, { kind: "lost" })).toEqual({ done: "aborted" });
  });

  it("there is no way to skip", () => {
    const r = run();
    // @ts-expect-error — "skip" is not an event the machine knows
    expect(guideStep(r, { kind: "skip" })).toEqual({ run: r });
  });
});

describe("the quest board's gift", () => {
  it("pins one finished quest, once, ahead of the player's own", () => {
    const s = fresh();
    const given = withWelcomeQuest(s);
    expect(given.quests.active).toEqual([welcomeQuest()]);
    expect(given.guides.gifts.quest).toBe(false);
    expect(withWelcomeQuest(given)).toBe(given); // StrictMode re-run / second visit
    expect(describeQuest(given.quests.active[0])).toBe(WELCOME_QUEST_ASK);
  });

  it("claims like any easy daily: 60 gold, and it is gone", () => {
    const given = withWelcomeQuest(fresh());
    const claimed = applyClaimQuest(given, WELCOME_QUEST_ID, []);
    expect(claimed.gold).toBe(given.gold + 60);
    expect(claimed.quests.active).toEqual([]);
  });

  it("does not take one of the three quest slots across a reload", () => {
    const own = Array.from({ length: QUEST_ACTIVE_MAX }, (_, i) => ({
      ...welcomeQuest(),
      id: `q:1:0:${i}`,
      progress: 0,
    }));
    const kept = sanitizeQuests({ day: 1, refreshes: 0, taken: [], active: [welcomeQuest(), ...own] });
    expect(kept.active.map((q) => q.id)).toEqual([WELCOME_QUEST_ID, ...own.map((q) => q.id)]);
  });

  it("with the gift the guide starts at Claim; without it, at the notices", () => {
    const def = GUIDE_BY_ID.quests;
    expect(def.gift).toBe("quest");
    expect(def.steps(withWelcomeQuest(fresh()))).toHaveLength(5);
    expect(def.steps(withWelcomeQuest(fresh()))[0].anchor).toContain(".quest-btn.claim");
    const replay = def.steps(migrateSave({ version: 19 }));
    expect(replay).toHaveLength(2);
    expect(replay.every((x) => !x.tap)).toBe(true);
  });
});

describe("the shop's gift", () => {
  const DAY = 1_037_543;
  const at = (s: PlayerSave): PlayerSave => ({ ...s, shop: { day: DAY, rerolls: 0, bought: [] } });

  it("the first piece is free, whichever it is, and only the first", () => {
    const stock = rollDailyStock(DAY, 0);
    for (const offer of stock) {
      const s = at(fresh()); // 0 gold
      expect(shopPriceFor(s, offer)).toBe(0);
      const bought = applyShopPurchase(s, DAY, offer.slotIdx);
      expect(bought.gold).toBe(0);
      expect(bought.items[makeItemKey(offer.lineId, offer.quality, 1)]).toBe(1);
      expect(bought.shop.bought).toEqual([offer.slotIdx]); // a normal sale otherwise
      expect(bought.guides.gifts.shop).toBe(false);
      // The second piece costs gold again — and this player has none.
      const other = stock.find((o) => o.slotIdx !== offer.slotIdx)!;
      expect(shopPriceFor(bought, other)).toBe(other.price);
      expect(applyShopPurchase(bought, DAY, other.slotIdx)).toBe(bought);
    }
  });

  it("an existing save pays full price", () => {
    const s = at(migrateSave({ version: 19, gold: 0 }));
    const offer = rollDailyStock(DAY, 0)[0];
    expect(shopPriceFor(s, offer)).toBe(offer.price);
    expect(applyShopPurchase(s, DAY, 0)).toBe(s);
  });

  it("the guide hands the player the purchase only while the gift is owed", () => {
    const def = GUIDE_BY_ID.shop;
    const owed = def.steps(fresh());
    expect(owed).toHaveLength(4);
    expect(owed.filter((x) => x.tap)).toHaveLength(2);
    expect(owed[3].anchor).toBe(".shop-detail-buy");
    const replay = def.steps(migrateSave({ version: 19 }));
    expect(replay.some((x) => x.tap)).toBe(false); // a replay can never spend gold
  });
});

describe("the forge's gift", () => {
  it("is two copies of one basic Rare ★ piece, once", () => {
    for (const lineId of FORGE_GIFT_LINES) {
      expect(ITEM_LINES[lineId].dungeonId, lineId).toBeUndefined(); // never a relic
      const s = withForgeGift(fresh(), lineId);
      const key = makeItemKey(lineId, "rare", 1);
      expect(s.items).toEqual({ [key]: 2 });
      expect(s.guides.forgeGift).toBe(key);
      expect(s.guides.gifts.forge).toBe(false);
      expect(withForgeGift(s, lineId)).toBe(s);
    }
    expect(FORGE_GIFT_LINES.length).toBe(19);
  });

  it("refuses anything that is not a basic line", () => {
    const relic = Object.values(ITEM_LINES).find((l) => l.dungeonId)!;
    const s = fresh();
    expect(withForgeGift(s, relic.id)).toBe(s);
    expect(withForgeGift(s, "no_such_line")).toBe(s);
  });

  it("the pair merges with an empty purse; every other merge still costs", () => {
    const s = withForgeGift(fresh(), "ember_charm"); // 0 gold
    const key = s.guides.forgeGift!;
    const other = makeItemKey("soldiers_blade", "rare", 1);
    const both = { ...s, items: { ...s.items, [other]: 2 } };
    expect(mergeCostFor(both, key)).toEqual({ gold: 0, shards: 0 });
    expect(mergeCostFor(both, other)).toEqual(mergeCost(other));
    expect(canCombine(both, key)).toEqual({ ok: true });
    expect(canCombine(both, other)).toEqual({ ok: false, reason: "gold" });
    const merged = combineFold(both, key);
    expect(merged.gold).toBe(0);
    expect(merged.items[makeItemKey("ember_charm", "rare", 2)]).toBe(1);
    expect(merged.items[key]).toBeUndefined();
  });

  it("can never be an Epic: only a basic Rare ★ key survives a reload", () => {
    const keep = (forgeGift: string) =>
      sanitizeGuides({ ...freshGuides(), forgeGift }).forgeGift;
    expect(keep(makeItemKey("ember_charm", "rare", 1))).toBe("ember_charm:rare:1");
    expect(keep(makeItemKey("ember_charm", "epic", 1))).toBeNull();
    expect(keep(makeItemKey("ember_charm", "rare", 2))).toBeNull();
    expect(keep("junk")).toBeNull();
  });

  it("the guide points at the pair, then at what it became", () => {
    const def = GUIDE_BY_ID.forge;
    const s = withForgeGift(fresh(), "ember_charm");
    const steps = def.steps(s);
    expect(steps).toHaveLength(5);
    expect(steps[0].anchor).toBe('.smith-cell[data-key="ember_charm:rare:1"]');
    expect(steps[1].anchor).toBe(".smith-forge-btn");
    expect(steps[2].anchor).toBe('.smith-cell[data-key="ember_charm:rare:2"]');
    // Replayed, or the pair already merged: a tour with nothing to tap.
    const tour = def.steps({ ...s, items: {}, guides: { ...s.guides, forgeGift: null } });
    expect(tour).toHaveLength(3);
    expect(tour.some((x) => x.tap)).toBe(false);
  });
});

describe("the Gear guide and the Bag's tabs", () => {
  const pieceStep = (items: Record<string, number>) =>
    GUIDE_BY_ID.gear.steps({ ...DEFAULT_SAVE, items })[2];

  it("leaves the Bag on Weapons when the player owns one", () => {
    expect(
      pieceStep({ [makeItemKey("soldiers_blade", "rare", 1)]: 1 }).pre
    ).toBeUndefined();
  });

  it("turns to the first tab that holds a piece otherwise", () => {
    const trinket = makeItemKey("quicksilver_band", "rare", 1);
    const armor = makeItemKey("bulwark_shield", "rare", 1);
    expect(ITEM_LINES.quicksilver_band.slot).toBe("trinket");
    expect(ITEM_LINES.bulwark_shield.slot).toBe("armor");
    expect(pieceStep({ [trinket]: 1 }).pre).toEqual([
      ".armoury-sheet-tabs > :nth-child(3)",
    ]);
    expect(pieceStep({ [trinket]: 1, [armor]: 1 }).pre).toEqual([
      ".armoury-sheet-tabs > :nth-child(2)",
    ]);
    // A stack that has been used up does not count.
    expect(pieceStep({ [trinket]: 1, [armor]: 0 }).pre).toEqual([
      ".armoury-sheet-tabs > :nth-child(3)",
    ]);
  });
});

describe("down the dungeon", () => {
  it("the first paths card explains every sign on screen", () => {
    const card = pathsCard([], ["safe", "ominous", "safe"])!;
    expect(card.signs).toEqual(["safe", "ominous"]);
    expect(card.head).toContain("heals at the fire");
    expect(card.marks).toEqual([DELVE.paths, DELVE.sign("safe"), DELVE.sign("ominous")]);
  });

  it("later, only a sign the player has not met gets a line", () => {
    const seenIds = [DELVE.paths, DELVE.sign("safe"), DELVE.sign("ominous")];
    expect(pathsCard(seenIds, ["safe", "ominous", "safe"])).toBeNull();
    const card = pathsCard(seenIds, ["safe", "treasure", "ominous"])!;
    expect(card.signs).toEqual(["treasure"]);
    expect(card.head).toBe("A sign you haven't met:");
    expect(card.marks).toEqual([DELVE.sign("treasure")]);
  });
});

describe("the save", () => {
  it("a new save has seen nothing and is owed all three gifts", () => {
    const s = fresh();
    expect(s.guides).toEqual(freshGuides());
    expect(s.guides.gifts).toEqual({ quest: true, shop: true, forge: true });
    // No reference into DEFAULT_SAVE leaks out.
    s.guides.seen.push("welcome");
    s.guides.gifts.shop = false;
    expect(DEFAULT_SAVE.guides.seen).toEqual([]);
    expect(DEFAULT_SAVE.guides.gifts.shop).toBe(true);
  });

  it("a save from before v20 has seen everything and is owed nothing", () => {
    const s = migrateSave({ version: 19, wins: 12, losses: 3 });
    expect(s.version).toBe(32);
    // (All but the story, which has yet to happen to anybody.)
    expect([...s.guides.seen, "i-back", "i-knock", "i-lamp", "lamp", "i-knock-again", "i-stranger"].sort()).toEqual([...ALL_GUIDE_IDS].sort());
    expect(s.guides.gifts).toEqual({ quest: false, shop: false, forge: false });
    expect(s.guides.battles).toBe(15);
    expect(s.guides).toEqual(veteranGuides(15));
  });

  it("a v20 save round-trips; junk is dropped", () => {
    let s = withBattlePlayed(withGuidesSeen(fresh(), ["welcome"]));
    s = withGuidesSeen(s, ["i-warband", "warband"]);
    // (A reload keeps the same ids; it lists them in table order.)
    const back = migrateSave(JSON.parse(JSON.stringify(s))).guides;
    expect({ ...back, seen: [...back.seen].sort() }).toEqual({
      ...s.guides,
      seen: [...s.guides.seen].sort(),
    });
    const junk = migrateSave({
      version: 20,
      guides: {
        seen: ["welcome", "no-such-guide", 7, "welcome"],
        battles: -3,
        introAt: 99,
        gifts: { quest: "yes", shop: true },
        forgeGift: 12,
      },
    } as unknown as Partial<PlayerSave>);
    expect(junk.guides).toEqual({
      seen: ["welcome"],
      battles: 0,
      introAt: 0,
      gifts: { quest: false, shop: true, forge: false },
      forgeGift: null,
    });
  });

  it("a damaged v20 save reads as a veteran, never as a new player", () => {
    const s = migrateSave({ version: 20, wins: 2, guides: "oops" } as unknown as Partial<PlayerSave>);
    expect(s.guides).toEqual(veteranGuides(2));
  });

  it("marking seen ignores unknown ids and repeats", () => {
    const s = played(1);
    expect(withGuidesSeen(s, ["nope"])).toBe(s);
    expect(withGuidesSeen(s, ["welcome"])).toBe(s);
    expect(withGuidesSeen(s, ["warband", "warband"]).guides.seen).toEqual(["welcome", "warband"]);
  });

  it("a replay plays the guide again but never re-arms a gift", () => {
    const vet = migrateSave({ version: 19, wins: 5 });
    const one = withGuideReplay(vet, "shop");
    expect(one.guides.seen).not.toContain("shop");
    expect(one.guides.gifts.shop).toBe(false);
    expect(nextGuide(one, only(GUIDE_BY_ID.shop.root), new Set())?.id).toBe("shop");
    expect(withGuideReplay(vet, "welcome")).toBe(vet); // first launch is not replayable
    expect(withGuideReplay(vet, "nope")).toBe(vet);

    const all = withGuideReplay(vet, "all");
    expect(all.guides.seen).toEqual(["welcome"]);
    expect(all.guides.gifts).toEqual({ quest: false, shop: false, forge: false });
    expect(nextIntro(all)?.id).toBe("i-warband"); // shows at once
  });
});
