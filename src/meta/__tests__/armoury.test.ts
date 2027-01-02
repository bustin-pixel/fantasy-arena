// Armoury rule specs — the Collection screen's warband actions, headless.
import { describe, expect, it } from "vitest";
import {
  dropInto,
  equipDelta,
  placeInto,
  shownStats,
  swapSlots,
  useOutcome,
} from "@/meta/armoury";
import { sanitizeDeck } from "@/state/persistence";
import { DECKABLE_UNIT_IDS, UNITS } from "@/data/units";
import { makeItemKey } from "@/data/items";

const LEGS = DECKABLE_UNIT_IDS.filter((id) => UNITS[id].rarity === "legendary");
const [L1, L2] = LEGS;
const FULL = ["knight", "archer", "warrior", "mage"];

describe("Armoury warband rules", () => {
  it("has at least two Legendaries to test the one-per-warband rule with", () => {
    expect(LEGS.length).toBeGreaterThanOrEqual(2);
  });

  it("Use with room joins on the next free pedestal", () => {
    expect(useOutcome(["knight"], "archer")).toEqual({
      kind: "join",
      deck: ["knight", "archer"],
    });
    expect(useOutcome([], L1)).toEqual({ kind: "join", deck: [L1] });
  });

  it("Use on a full warband asks for a pedestal, any target", () => {
    expect(useOutcome(FULL, "ogre")).toEqual({ kind: "place" });
  });

  it("any number of Legendaries may stand together (the user, 2026-12-31)", () => {
    expect(useOutcome(["knight", L1], L2)).toEqual({ kind: "join", deck: ["knight", L1, L2] });
    const four = LEGS.slice(0, 4);
    expect(four).toHaveLength(4);
    expect(sanitizeDeck(four, DECKABLE_UNIT_IDS)).toEqual(four);
    expect(placeInto(four, LEGS[4], four[2])).toEqual([four[0], four[1], LEGS[4], four[3]]);
  });

  it("placeInto replaces the target and keeps everyone else in place", () => {
    expect(placeInto(FULL, "ogre", "warrior")).toEqual([
      "knight",
      "archer",
      "ogre",
      "mage",
    ]);
    expect(placeInto(["knight", L1, "mage"], L2, L1)).toEqual(["knight", L2, "mage"]);
  });

  it("placeInto refuses illegal placements (dupes, strangers)", () => {
    expect(placeInto(FULL, "knight", "archer")).toBeNull(); // already in it
    expect(placeInto(FULL, "ogre", "rogue")).toBeNull(); // not in the warband
  });

  it("every placement result already passes the deck rules", () => {
    const owned = [...DECKABLE_UNIT_IDS];
    const decks = [FULL, ["knight", L1, "mage", "archer"], [L1]];
    for (const deck of decks) {
      for (const id of DECKABLE_UNIT_IDS) {
        for (const target of deck) {
          const out = placeInto(deck, id, target);
          if (out) expect(sanitizeDeck(out, owned)).toEqual(out);
        }
        const use = useOutcome(deck, id);
        if (use.kind === "join" && !deck.includes(id)) {
          expect(sanitizeDeck(use.deck, owned)).toEqual(use.deck);
        }
      }
    }
  });

  it("a card let go on a pedestal joins, or takes that one's place", () => {
    expect(dropInto(["knight", "archer"], "mage", 2)).toEqual({ deck: ["knight", "archer", "mage"], out: null });
    // Any free pedestal is the next free one: there are no gaps in a warband.
    expect(dropInto(["knight"], "mage", 3)).toEqual({ deck: ["knight", "mage"], out: null });
    expect(dropInto(FULL, "rogue", 1)).toEqual({ deck: ["knight", "rogue", "warrior", "mage"], out: "archer" });
    expect(dropInto(FULL, "archer", 0)).toBeNull(); // in there already
    expect(dropInto(FULL, "rogue", 4)).toBeNull(); // no such pedestal
    for (const slot of [0, 1, 2, 3]) expect(sanitizeDeck((dropInto(FULL, L1, slot) as { deck: string[] }).deck, DECKABLE_UNIT_IDS)).toHaveLength(4);
  });

  it("a second Legendary may be let go anywhere", () => {
    const band = ["knight", L1, "mage"];
    expect(dropInto(band, L2, 0)).toEqual({ deck: [L2, L1, "mage"], out: "knight" });
    expect(dropInto(band, L2, 1)).toEqual({ deck: ["knight", L2, "mage"], out: L1 });
    expect(dropInto(band, L2, 3)).toEqual({ deck: ["knight", L1, "mage", L2], out: null });
  });

  it("swapSlots trades exactly two pedestals; bad indices change nothing", () => {
    expect(swapSlots(FULL, 0, 3)).toEqual(["mage", "archer", "warrior", "knight"]);
    expect(swapSlots(FULL, 1, 1)).toEqual(FULL);
    expect(swapSlots(FULL, 0, 4)).toEqual(FULL);
    expect(swapSlots(FULL, -1, 2)).toEqual(FULL);
    const copy = [...FULL];
    swapSlots(copy, 0, 1);
    expect(copy).toEqual(FULL); // pure
  });
});

describe("Armoury equip readout", () => {
  const BLADE = makeItemKey("soldiers_blade", "rare", 1);

  it("shownStats matches the base stats with no level or gear", () => {
    expect(shownStats("knight", 1, undefined)).toEqual({
      hp: UNITS.knight.hp,
      dmg: UNITS.knight.damage,
    });
  });

  it("equipDelta reports a gain, and a loss as down", () => {
    const up = equipDelta("knight", 1, undefined, BLADE);
    expect(up.down).toBe(false);
    expect(up.text).toMatch(/DMG \d+ → \d+/);
    const better = makeItemKey("soldiers_blade", "legendary", 3);
    const down = equipDelta("knight", 1, { weapon: better }, BLADE);
    expect(down.down).toBe(true);
  });
});
