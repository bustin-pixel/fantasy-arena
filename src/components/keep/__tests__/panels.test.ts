// What the Collection's panels promise at every window, for every unit, piece
// and creature: nothing runs out of its box, every word can be written, and the
// guides find what they point at.

import { describe, expect, it, vi } from "vitest";
import { TAB_LABEL } from "../KeepBag";
import { canWrite, textWidth, wrapText } from "@/components/pixel/font";
import { cardName } from "@/components/shop/goods";
import { DUNGEON_IDS } from "@/data/dungeons";
import { feudFor } from "@/data/feuds";
import { DEED_IDS, MILESTONES } from "@/data/milestones";

import { describeItemKey, ITEM_LINES, ITEM_QUALITIES, ITEM_SLOTS, makeItemKey, parseItemKey } from "@/data/items";
import { TENDENCIES } from "@/data/tendencies";
import { DECKABLE_UNIT_IDS, getUnitDef, UNITS } from "@/data/units";
import { newMovesOf, PROMOTIONS, stepOpen } from "@/data/promotions";
import { roadOf, type Road } from "@/meta/promotion";
import { unitFacts } from "@/meta/unitFacts";
import { DEFAULT_SAVE } from "@/state/persistence";
import type { ItemLoadout, ItemSlot } from "@/types";
import { fitPage } from "../fit";
import { BAG_FOOT, bagEmpty, lumpFor, lumpNote, MATERIALS_FOOT, MATERIALS_TAB, tabFace } from "../KeepBag";
import { POUCH_W } from "../lumps";
import { MATERIAL_ORDER, materialName, materialWords } from "@/meta/materials";
import { bannerPlan, nameWidth, ROW_END, rowPlan } from "../KeepEquip";
import { aboutBlocks, footing, footPlan, pickOrder, skillBlocks } from "../KeepUnit";
import { effectRow, holderLines, PICK_BUTTON, pickPlan, roleLines, skillPlan, STAT_ROOM, statEnd } from "../panelArt";
import { LOOK_EARNED, lookBlocks, LOOKS_TITLE, LOOKS_WORDS, lookPlan, newMoves, risingPlan, roadBlocks, counted } from "../KeepRise";
import { lookMilestones, SPARE_LOOKS } from "@/data/looks";
import { stoneBlocks } from "../KeepStones";
import { bagFit, BODY, COL, equipFit, infoFit, nicheFor, PLATE_H, SLOT_TABS, TILE } from "../panelFit";
import { ALCOVE, SATCHEL, TORCHES } from "../panelSheets";
import { sunk } from "../sprites";
import { pages, reach, size } from "./helpers";

// It needs a browser canvas as it loads, and nothing here draws.
vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

/** The panels lie over the tab bar as well. */
const windows = pages.map(({ name, k, w, h, page }) => ({ name, page, over: fitPage(k, w, h) }));
const EVERYONE = Object.keys(UNITS);
const KEYS = Object.values(ITEM_LINES).flatMap((l) => ITEM_QUALITIES.flatMap((q) => [1, 2, 3].map((s) => makeItemKey(l.id, q, s)))).filter((k) => parseItemKey(k));
/** Rows of its alcove. */
const tall = (id: string): number => {
  try {
    return nicheFor(reach(id).up - sunk(id));
  } catch {
    return ALCOVE.h; // no pixel sprite yet
  }
};
const MAXED = 1e9;
/** The heaviest a unit can be decked out, a few ways. */
const LOADOUTS: ItemLoadout[] = [0, 1, 2, 3, 4, 5, 6, 7, 8].map((n) =>
  Object.fromEntries(ITEM_SLOTS.map((slot) => {
    const keys = KEYS.filter((k) => parseItemKey(k)!.line.slot === slot && k.endsWith("legendary:3"));
    return [slot, keys[n % keys.length]];
  }))
);
const nobody = () => {};
const about = (id: string, loadout?: ItemLoadout, slot: ItemSlot | null = null) =>
  aboutBlocks({
    defId: id, facts: unitFacts(id, MAXED - 1, loadout), slot, pieces: null, onRead: nobody, onWear: nobody, onTakeOff: nobody,
    grab: () => ({ onPointerDown: nobody, "data-carry": "" }),
    gear: { items: Object.fromEntries(KEYS.map((k) => [k, 1])), loadouts: loadout ? { [id]: loadout } : {}, onEquip: nobody, onUnequip: nobody },
  });

describe("XP Stones on a unit's page", () => {
  const bag = { small: 12, large: 1, great: 104, double: 3 };
  const store = (unitXp: Record<string, number>, boost = {}, own: typeof bag | Record<string, never> = bag) => ({ bag: own, unitXp, boost, onUse: nobody });
  const keys = (s: ReturnType<typeof store>) => stoneBlocks("rogue", s, null, nobody).map((b) => b.key);

  it("says nothing to whoever has none, and offers them only where they work", () => {
    expect(keys(store({ knight: 90_000, rogue: 0 }, {}, {}))).toEqual([]);
    expect(keys(store({ knight: 90_000, rogue: 0 }))).toEqual(["title stones", "stones"]);
    expect(keys(store({ knight: 90_000, rogue: 90_000 }))).toEqual(["title stones", "no stones"]);
    expect(keys(store({ rogue: 0 }))).toEqual(["title stones", "no stones"]);
    expect(keys(store({ knight: 90_000, rogue: 0 }, { rogue: 7 }, {}))).toEqual(["boost"]);
  });

  it("can write every word, inside the column", () => {
    for (const s of [store({ rogue: 90_000 }), store({ rogue: 0 }), store({ knight: 90_000 }, { rogue: 1 }), store({ knight: 90_000 }, { rogue: 9990 })])
      for (const { say } of stoneBlocks("rogue", s, null, nobody)) {
        if (!say) continue;
        expect(canWrite(say), say).toBe(true);
        for (const l of wrapText(say, BODY.w)) expect(textWidth(l), l).toBeLessThanOrEqual(BODY.w);
      }
    expect(4 * 42 - 2).toBeLessThanOrEqual(BODY.w); // all four stones in one row
  });
});

describe("the way up a quality, on a unit's page", () => {
  const save = { ...DEFAULT_SAVE, gold: 1e6, unlockedUnits: DECKABLE_UNIT_IDS };
  const roads = DECKABLE_UNIT_IDS.flatMap((id) => [undefined, "rare", "epic"].flatMap((q) => {
    const at = { ...save, unitQuality: q && PROMOTIONS[id] ? { [id]: q as "rare" | "epic" } : {} };
    const none = roadOf(at, id);
    const most = roadOf({ ...at, hearts: { held: 1, pieces: 0, won: 1 }, deeds: { [id]: Object.fromEntries(DEED_IDS.map((d) => [d, 9999999])) } }, id);
    return none && most ? [[id, none], [id, most]] as [string, Road][] : [];
  }));

  it("can write every word, inside the column", () => {
    expect(roads.length).toBeGreaterThan(30);
    for (const [id, road] of roads) {
      const blocks = roadBlocks(id, { road, gold: 0 }, nobody);
      for (const { say, h } of blocks) {
        expect(h, id).toBeGreaterThan(0);
        if (!say) continue;
        expect(canWrite(say), say).toBe(true);
        for (const l of wrapText(say, BODY.w)) expect(textWidth(l), l).toBeLessThanOrEqual(BODY.w);
      }
      // One button, and only where there is something to be seen.
      expect(blocks.some((b) => b.own), id).toBe(stepOpen(id, road.to));
    }
  });

  it("has room for every milestone beside its count, filled and ticked", () => {
    for (const [id, list] of Object.entries(MILESTONES))
      for (const { says, rare, epic, legendary } of list)
        for (const n of [rare, epic, legendary]) if (n) for (const have of [Math.min(n, 999_999), n]) expect(textWidth(says) + 6 + textWidth(counted(have, n)) + (have < n ? 0 : 11), `${id}: ${says}`).toBeLessThanOrEqual(BODY.w);
  });

  it("has room for a Legendary's spare looks: each name on a line, each count beside what is counted", () => {
    for (const id of Object.keys(SPARE_LOOKS)) {
      const took = lookMilestones(id);
      for (const { name, says, need } of took) {
        expect(textWidth(name), `${id}: ${name}`).toBeLessThanOrEqual(BODY.w);
        for (const have of [0, Math.min(need, 999_999)]) expect(textWidth(says) + 6 + textWidth(counted(have, need)), `${id}: ${says}`).toBeLessThanOrEqual(BODY.w);
        expect(textWidth(says) + 6 + textWidth(LOOK_EARNED) + 11, `${id}: ${says}`).toBeLessThanOrEqual(BODY.w);
      }
      // A heading, the words, and a block a look: the earned ones say so in place of the count.
      const half = took.map((m, i) => ({ ...m, have: i % 2 ? m.need : 3, earned: i % 2 === 1 }));
      const blocks = lookBlocks(half);
      expect(blocks.length, id).toBe(took.length + 2);
      expect(blocks[0].say, id).toBe(LOOKS_TITLE);
      expect(blocks[1].say, id).toBe(LOOKS_WORDS);
      blocks.slice(2).forEach((b, i) => expect(b.say, id).toBe(`${took[i].name}. ${took[i].says}: ${i % 2 ? LOOK_EARNED : counted(3, took[i].need)}`));
      expect(blocks.some((b) => b.own), id).toBe(false);
    }
  });

  it("shows whoever carries the lamp whose seals are whole", () => {
    const eight = DUNGEON_IDS.filter((id) => id !== "rogues_den");
    const said = (seals: Partial<typeof save.seals>): string => {
      const road = roadOf({ ...save, unitQuality: { knight: "epic" }, seals: { ...save.seals, hero: "knight", ...seals } }, "knight")!;
      const blocks = roadBlocks("knight", { road, gold: 0 }, nobody);
      for (const { say } of blocks) if (say) for (const l of wrapText(say, BODY.w)) expect(textWidth(l), l).toBeLessThanOrEqual(BODY.w);
      expect(blocks.some((b) => b.own)).toBe(true);
      return blocks.map((b) => b.say).join(" / ");
    };
    expect(said({ broken: ["depths"] })).toContain("The ninth seal makes it Legendary on the spot.");
    // A step or two earlier its page is about the milestones, and says so as well.
    const rare = roadOf({ ...save, unitQuality: { knight: "rare" }, seals: { ...save.seals, hero: "knight", broken: ["depths"] } }, "knight")!;
    expect(rare).toMatchObject({ to: "epic", carries: 1 });
    expect(roadBlocks("knight", { road: rare, gold: 0 }, nobody).map((b) => b.say).join(" / ")).toContain("1 of 9 seals broken. All nine make it Legendary");
    expect(said({ broken: ["depths"] })).toContain("1 of 9 / ");
    expect(said({ broken: ["depths"] })).toContain("Next: The Bonefields, Normal");
    expect(said({ broken: ["depths"], round: "hard", before: ["mage"] })).toContain("Next: The Bonefields, Hard");
    expect(said({ broken: eight })).toContain("Next: The Rogue's Den, Normal");
    expect(said({ broken: eight, sold: true })).toContain("Next: the stranger at the gate");
    expect(said({ broken: eight, sold: true })).not.toContain("gold");
  });

  it("shows what it would be, and becomes it, in any window", () => {
    for (const id of Object.keys(PROMOTIONS)) {
      const road = roadOf(save, id)!;
      const moves = newMoves(id, road.to, unitFacts(id, MAXED, undefined, road.to).skills);
      expect(moves.length, id).toBe(newMovesOf(id, road.to).length);
      expect(moves.length > 0 && moves.every(Boolean), id).toBe(true);
      for (const { name, over } of windows) {
        // (On the smallest phone there is, the first of them scrolls a little.)
        expect(risingPlan(moves).h, `${id} in ${name}`).toBeLessThanOrEqual(over.rows - 8);
        expect(lookPlan(id, road, moves).h, `${id} in ${name}`).toBeLessThanOrEqual(over.rows - 8);
        expect(COL + 6, name).toBeLessThanOrEqual(over.view - 2);
      }
    }
  });
});

describe("a unit's Info", () => {
  it("stands inside any window with room to read in", () => {
    for (const id of EVERYONE) {
      const [a, s] = [about(id).h, skillBlocks(unitFacts(id)).h];
      for (const { name, over } of windows) {
        const foot = footPlan({ defId: id, deck: [], onToggle: nobody, onClose: nobody, locked: true, lockHint: feudFor(id)?.clue });
        const at = infoFit(over, a, s, foot.h, tall(id));
        const who = `${id} in ${name}`;
        expect(at.x, who).toBeGreaterThanOrEqual(1);
        expect(at.x + at.w, who).toBeLessThanOrEqual(over.view - 1);
        expect(at.y, who).toBeGreaterThanOrEqual(1);
        expect(at.y + at.h, who).toBeLessThanOrEqual(over.rows - 1);
        // (The King and the Giant are so tall that on the smallest phone there is, what they can do scrolls sooner.)
        expect(at.body.h, who).toBeGreaterThanOrEqual(id.startsWith("demon_") ? 30 : 60);
      }
    }
  });

  it("lists what a slot holds first, and leaves it there when it is taken off", () => {
    const [a, b, c] = KEYS;
    expect(pickOrder([a, b, c])).toEqual([a, b, c]);
    expect(pickOrder([a, b, c], b, b)).toEqual([b, a, c]);
    expect(pickOrder([a, b, c], undefined, b)).toEqual([b, a, c]); // just taken off
    expect(pickOrder([a, c], c, b)).toEqual([c, a]); // sold or handed on since
  });

  it("keeps its size when a slot's list opens", () => {
    for (const { name, over } of windows) {
      const shut = infoFit(over, about("knight").h, 100, 24);
      if (!shut.two) expect(infoFit(over, about("knight", undefined, "weapon").h, 100, 24), name).toEqual(shut);
    }
  });

  it("has room for every name, number and skill", () => {
    for (const id of EVERYONE) {
      const def = getUnitDef(id);
      expect(textWidth(def.name), def.name).toBeLessThanOrEqual(COL - 12);
      const t = TENDENCIES[def.tendency ?? "brawler"];
      for (const line of roleLines(def.role, t.name, BODY.w).beside ? [`${def.role} \u00b7 ${t.name}`] : [def.role, t.name]) {
        expect(textWidth(line), line).toBeLessThanOrEqual(BODY.w);
      }
      // Creatures have no levels and wear nothing.
      const deckable = DECKABLE_UNIT_IDS.includes(id);
      for (const loadout of [undefined, ...(deckable ? LOADOUTS : [])]) {
        const facts = unitFacts(id, deckable ? MAXED : undefined, loadout);
        for (const s of facts.stats) expect(statEnd(s), `${id} ${s.label} ${s.value} ${s.bonus}`).toBeLessThan(STAT_ROOM);
        for (const s of facts.skills) {
          const plan = skillPlan(s, BODY.w);
          expect(14 + textWidth(s.name, "bold") + textWidth(s.kind, "narrow") + 6, s.name).toBeLessThanOrEqual(BODY.w - 2);
          for (const l of plan.L) expect(textWidth(l), l).toBeLessThanOrEqual(BODY.w - 14);
        }
      }
    }
  });

  it("stands every pixel unit wholly in the alcove, clear of its gear", () => {
    let seen = 0;
    for (const id of EVERYONE) {
      let r;
      try {
        r = reach(id);
      } catch {
        continue; // no pixel sprite yet
      }
      seen++;
      if (sunk(id)) continue; // he fills it from wall to wall
      expect(footing(r.up) - r.up, `${id}, top`).toBeGreaterThanOrEqual(0);
      expect(footing(r.up), `${id}, feet`).toBeLessThanOrEqual(nicheFor(r.up) - 2);
      const side = DECKABLE_UNIT_IDS.includes(id) ? 51 : 88;
      expect(r.left, `${id}, left`).toBeLessThanOrEqual(side);
      expect(r.right, `${id}, right`).toBeLessThanOrEqual(side);
    }
    expect(seen).toBeGreaterThanOrEqual(DECKABLE_UNIT_IDS.length);
  });

  it("lists every piece without a word outside its row", () => {
    for (const key of KEYS) {
      // Its button stands beside the words: Equip, or Remove on the one it wears.
      for (const [worn, b] of [[false, PICK_BUTTON.equip], [true, PICK_BUTTON.remove]] as const) {
        const plan = pickPlan(key, BODY.w, worn);
        plan.effects.forEach((l, i) => {
          const beside = effectRow(plan.name, i) < (worn ? 34 : PICK_BUTTON.y + PICK_BUTTON.h);
          expect(textWidth(l, "narrow"), `${key}: ${l}`).toBeLessThanOrEqual(BODY.w - 40 - (beside ? b.x : 4));
        });
        plan.name.L.forEach((l, i) => {
          const end = textWidth(l) + (i === plan.name.L.length - 1 ? 3 + plan.name.star * 6 : 0);
          expect(end, `${key}: ${l}`).toBeLessThanOrEqual(BODY.w - 40 - b.x + 2);
        });
      }
    }
  });
});

describe("the Bag", () => {
  it("opens inside any window, every tile between its sides", () => {
    for (const { name, over } of windows) {
      for (const n of [0, 1, 7, 60]) {
        const at = bagFit(over, n);
        expect(at.x, name).toBeGreaterThanOrEqual(0);
        expect(at.x + at.w, name).toBeLessThanOrEqual(over.view);
        expect(at.y, name).toBeGreaterThanOrEqual(15);
        expect(at.y + at.h, name).toBeGreaterThanOrEqual(over.rows);
        expect(at.tiles.h, name).toBeGreaterThanOrEqual(TILE.h);
        for (let i = 0; i < n; i++) {
          const { x, y } = at.tiles.at(i);
          expect(x, name).toBeGreaterThanOrEqual(8);
          expect(x + TILE.w, name).toBeLessThanOrEqual(at.w - 8);
          expect(y + TILE.h, name).toBeLessThanOrEqual(at.tiles.tall);
        }
        for (const s of ITEM_SLOTS) {
          const label = `${TAB_LABEL[s]} 999`;
          expect(textWidth(label, tabFace(label, at.tabs.w)), name).toBeLessThanOrEqual(at.tabs.w - 2);
        }
        expect(wrapText(BAG_FOOT, at.w - 22, "narrow").length, name).toBeLessThanOrEqual(3);
        // Nobody who has held no material sees a fourth tab, and the three stand where they always did.
        expect(at.tabs.fourth, name).toBeNull();
        expect(ITEM_SLOTS.map((_, i) => at.tabs.at(i)), name).toEqual(ITEM_SLOTS.map((_, i) => ({ x: i * (at.tabs.w + 2), w: at.tabs.w })));
        expect(at.tabs.three, name).toBe(at.tabs.w * 3 + 4);
      }
    }
  });

  it("has room for a fourth tab in any window: a word where four fit, else a picture", () => {
    let [words, pictures] = [0, 0];
    for (const { name, over } of windows) {
      const at = bagFit(over, MATERIAL_ORDER.length, true);
      const { tabs } = at;
      const fourth = tabs.fourth!;
      expect(fourth, name).not.toBeNull();
      // A hundred of a kind still fit on its tab, and no tab lies on the next.
      ITEM_SLOTS.forEach((s, i) => {
        const label = `${TAB_LABEL[s]} 999`;
        const t = tabs.at(i);
        expect(textWidth(label, tabFace(label, t.w)), `${name} ${s}`).toBeLessThanOrEqual(t.w - 2);
        expect(t.x + t.w, `${name} ${s}`).toBeLessThanOrEqual(i < 2 ? tabs.at(i + 1).x - 2 : tabs.three);
      });
      expect(fourth.x, name).toBe(tabs.three + 2);
      expect(tabs.x, name).toBeGreaterThanOrEqual(8);
      expect(tabs.x + fourth.x + fourth.w, name).toBeLessThanOrEqual(at.w - 8);
      if (fourth.word) {
        words++;
        expect(textWidth(MATERIALS_TAB, tabFace(MATERIALS_TAB, fourth.w)), name).toBeLessThanOrEqual(fourth.w - 2);
      } else {
        pictures++;
        expect(fourth.w, name).toBeGreaterThanOrEqual(POUCH_W + 4);
        expect(ITEM_SLOTS.map((_, i) => tabs.at(i).w), name).toEqual([...SLOT_TABS]);
      }
      // Its tiles lie as the gear's do.
      for (let i = 0; i < MATERIAL_ORDER.length; i++) {
        const { x, y } = at.tiles.at(i);
        expect(x, name).toBeGreaterThanOrEqual(8);
        expect(x + TILE.w, name).toBeLessThanOrEqual(at.w - 8);
        expect(y + TILE.h, name).toBeLessThanOrEqual(at.tiles.tall);
      }
      expect(wrapText(MATERIALS_FOOT, at.w - 22, "narrow").length, name).toBeLessThanOrEqual(3);
    }
    // Both ways are in use: phones get the picture, everything wider the word.
    expect(words).toBeGreaterThan(0);
    expect(pictures).toBeGreaterThan(0);
  });

  it("has room on a tile for every material's name and what it is for", () => {
    for (const id of MATERIAL_ORDER) {
      const { lines, face } = cardName(materialName(id), TILE.w - 3);
      expect(lines.length, id).toBeLessThanOrEqual(2);
      for (const l of lines) expect(textWidth(l, face), id).toBeLessThanOrEqual(TILE.w - 3);
      for (const l of [lumpNote(id, 4), ...lumpFor(id)]) expect(textWidth(l, "narrow"), `${id}: ${l}`).toBeLessThanOrEqual(TILE.w - 4);
    }
  });

  it("has room for every piece's name and whoever wears it", () => {
    for (const { name } of Object.values(ITEM_LINES)) {
      const { lines, face } = cardName(name, TILE.w - 3);
      for (const l of lines) expect(textWidth(l, face), l).toBeLessThanOrEqual(TILE.w - 3);
    }
    for (const id of DECKABLE_UNIT_IDS) {
      const { name } = getUnitDef(id);
      const L = holderLines(name, TILE.w - 26);
      expect(L.length, name).toBeLessThanOrEqual(2);
      for (const l of L) expect(textWidth(l, "narrow"), l).toBeLessThanOrEqual(TILE.w - 26);
    }
  });
});

describe("equipping from it", () => {
  const widths = [...new Set(windows.map(({ page }) => equipFit(page).row))];

  it("fills any window with one, two or three units to a row", () => {
    for (const { name, page } of windows) {
      const { per, x, w, row } = equipFit(page);
      expect(x, name).toBeGreaterThanOrEqual(0);
      expect(x + w, name).toBeLessThanOrEqual(page.view);
      expect(3 + per * row + (per - 1) * 3, name).toBeLessThanOrEqual(w - 3);
      expect(row, name).toBeGreaterThanOrEqual(180);
    }
  });

  it("names every unit inside its row", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      expect(nameWidth(getUnitDef(id).name, unitFacts(id, MAXED).level), id).toBeLessThanOrEqual(Math.min(...widths) - 4);
    }
  });

  it("says what comes off and what changes inside the row", () => {
    const { level } = unitFacts("knight", MAXED);
    for (const id of DECKABLE_UNIT_IDS) {
      for (const key of KEYS) {
        const slot = parseItemKey(key)!.line.slot;
        const other = KEYS.find((k) => k !== key && parseItemKey(k)!.line.slot === slot)!;
        for (const on of [undefined, key, other]) {
          // The words start at column 49 and stop short of the button.
          for (const w of [Math.min(...widths), 200, Math.max(...widths)]) {
            const plan = rowPlan(id, key, level, on ? { [slot]: on } : undefined, w);
            const now = plan.now?.L.map((l, i, L) => textWidth(l, "narrow") + (i === L.length - 1 ? 3 + plan.now!.star * 6 : 0)) ?? [];
            for (const end of [...now, ...plan.change.L.map((l) => textWidth(l, "narrow"))]) if (49 + end > w - ROW_END) throw new Error(`${id}, ${key} in ${w}: ${end}`);
            if (plan.h > 80) throw new Error(`${id}, ${key}: ${plan.h} rows`);
          }
        }
      }
    }
  });

  it("fits every piece on its banner", () => {
    for (const { name, page } of windows) {
      const { w } = equipFit(page);
      for (const key of KEYS) {
        for (const wearers of [null, ["knight"], ["aegis_knight", "holy_knight", "slime_knight"]]) {
          const plan = bannerPlan(key, wearers, w);
          for (const { L } of plan.effects) for (const l of L) if (textWidth(l, "narrow") > w - 62) throw new Error(`${name}, ${key}: ${l}`);
          for (const l of plan.name.L) if (textWidth(l, plan.name.face) > w - 103) throw new Error(`${name}, ${key}: ${l}`);
          if (page.rows - plan.h < 100) throw new Error(`${name}, ${key}: banner ${plan.h} of ${page.rows}`);
        }
      }
    }
  });
});

describe("the words and pictures", () => {
  it("can all be written", () => {
    const words = [
      BAG_FOOT, ...ITEM_SLOTS.map(bagEmpty), "0123456789,+%/\u00d7\u00b7\u2014",
      LOOKS_TITLE, LOOKS_WORDS, LOOK_EARNED, ...Object.values(SPARE_LOOKS).flatMap((looks) => looks.map((l) => l.name)),
      MATERIALS_TAB, MATERIALS_FOOT, ...MATERIAL_ORDER.flatMap((id) => [materialName(id), lumpNote(id, 3), ...lumpFor(id), materialWords(id, 12).lore, ...materialWords(id, 12).does, ...materialWords(id, 1).does]),
      ...Object.values(ITEM_LINES).flatMap((l) => [l.name, l.desc]), ...KEYS.flatMap(describeItemKey),
      ...Object.values(TENDENCIES).flatMap((t) => [t.name, t.blurb]),
      ...EVERYONE.flatMap((id) => {
        const def = getUnitDef(id);
        return [def.name, def.role, feudFor(id)?.clue ?? "", ...unitFacts(id).skills.flatMap((s) => [s.name, s.text])];
      }),
    ];
    expect([...new Set(words)].filter((s) => !canWrite(s))).toEqual([]);
  });

  it("are the sizes the code cuts them by", () => {
    expect(size("keep/alcove.png")).toEqual([ALCOVE.w, ALCOVE.h]);
    expect(size("keep/satchel.png")).toEqual([SATCHEL.w, SATCHEL.h]);
    expect(size("keep/alcove_fx.png")).toEqual([TORCHES.flames.reduce((n, f) => n + f[2], 0), TORCHES.step * 3]);
    expect(ALCOVE.w).toBe(COL);
    expect(PLATE_H).toBeGreaterThan(20);
  });
});
