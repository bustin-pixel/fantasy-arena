// What the map promises at every window, however far a save has come: every
// place can be read and reached, nothing lies on anything else, and all nine
// dungeons (and the rift behind the last of them) have their picture, their path
// and a card with every word on it.

import { describe, expect, it, vi } from "vitest";
import { dungeonFacts, LOCKED_FLOOR, lockedWords, marginNotes } from "@/components/atlas/atlasRules";
import { canWrite, textWidth } from "@/components/pixel/font";
import { worldNodes, type TrailNode } from "@/data/atlasLayout";
import { DUNGEONS, getDungeon } from "@/data/dungeons";
import { RIFT } from "@/data/rift";
import { TIER_IDS } from "@/data/tiers";
import { DEFAULT_SAVE, type PlayerSave } from "@/state/persistence";
import { along, CARD_PAD, CARD_W, cardPlan, whyFace, floorsAt, HEAD, headLines, headRows, landFit, lengthOf, namePlate, placeAt, ROADS, route, slips, stones, tapBox, worldFit, type Rect } from "../atlasPlan";
import { BOARD, FRAME, LANDS, LEFT, TABLE, TORN, WORKS, WORLD } from "../atlasSheets";
import { fitPage } from "../fit";
import { exists, pages, size } from "./helpers";

vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

const NINE = Object.keys(DUNGEONS);
const IDS = [...NINE, RIFT.id];
/** The map covers the tab bar as well. */
const windows = pages.map(({ name, k, w, h }) => ({ name, page: fitPage(k, w, h) }));
/** A save after each boss, in the order the gates allow. */
const STAGES: { name: string; nodes: TrailNode[]; done: string[] }[] = [];
for (let done: string[] = []; ; ) {
  const nodes = worldNodes((id) => (done.includes(id) ? getDungeon(id).floors : 0));
  STAGES.push({ name: `${done.length} cleared`, nodes, done });
  const next = nodes.find((n) => n.state === "current");
  if (!next) break;
  done = [...done, next.id];
}
// All of them on Elite: the mountain opens. And then the King falls.
STAGES.push({ name: "the rift open", nodes: worldNodes((id) => (id === RIFT.id ? 0 : getDungeon(id).floors), true), done: NINE });
STAGES.push({ name: "the King beaten", nodes: worldNodes((id) => getDungeon(id).floors, true), done: IDS });
/** (The mountains go on over the old top of the map.) */
const inside = (r: Rect, w: number, h: number) => r.x >= 0 && r.y >= -WORLD.up && r.x + r.w <= w && r.y + r.h <= h;
const meet = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

describe("the map", () => {
  it("has every picture it asks for, as big as it thinks", () => {
    const want: [string, number, number][] = [
      ["world", 195, WORLD.rows], ["world_wide", 540, WORLD.rows], ["atlas_fog", 195, WORLD.rows], ["atlas_fog_wide", 540, WORLD.rows],
      ...IDS.flatMap((id): [string, number, number][] => [[`floor_${id}`, 195, LANDS[id].rows], [`floor_${id}_wide`, 540, LANDS[id].rows]]),
      ["rift", TORN.w * (TORN.steps + TORN.fires), TORN.h],
      ["board", BOARD.narrow.w, BOARD.narrow.h], ["board_wide", BOARD.wide.w, BOARD.wide.h], ["table", TABLE.w, TABLE.h], ["frame", FRAME.w, FRAME.h], ["works", WORKS.narrow.w, WORKS.narrow.h], ["works_wide", WORKS.wide.w, WORKS.wide.h],
    ];
    for (const [name, w, h] of want) {
      expect(exists(`keep/${name}.png`), name).toBe(true);
      expect(size(`keep/${name}.png`), name).toEqual([w, h]);
    }
    expect(LEFT + 195).toBeLessThan(540);
  });

  it("goes through every stage of the game", () => {
    expect(STAGES.length).toBe(NINE.length + 3);
    for (const s of STAGES.slice(0, -2)) expect(s.nodes.map((n) => n.id), s.name).not.toContain(RIFT.id);
    for (const s of STAGES.slice(-2)) expect(s.nodes.map((n) => n.id), s.name).toEqual(expect.arrayContaining(IDS));
  });

  it("leads to the rift past the left of the cathedral, and from nowhere else", () => {
    const at = placeAt(RIFT.id);
    const under = placeAt("fallen_cathedral");
    expect(at.y).toBeLessThan(0);
    expect([...ROADS.keys()].filter((id) => id === RIFT.id)).toHaveLength(1);
    const line = route("fallen_cathedral", RIFT.id);
    expect(Math.min(...line.map((p) => p.x))).toBeLessThan(under.x - 15);
    // From the den across the way it goes round by the spire and the cathedral.
    const round = route("rogues_den", RIFT.id);
    expect(lengthOf(round)).toBeGreaterThan(lengthOf(line) + 50);
  });

  it("keeps every name in the window, clear of the others and in its tap", () => {
    for (const { name, page } of windows) {
      const fit = { ox: worldFit(page).ox, view: page.view };
      for (const s of STAGES) {
        const plates = s.nodes.map((n) => namePlate(n, fit));
        s.nodes.forEach((n, i) => {
          const who = `${n.id}, ${s.name}, ${name}`;
          const p = plates[i];
          expect(inside(p, page.view, WORLD.h), who).toBe(true);
          expect(p.L.every((l) => canWrite(l) && textWidth(l, p.face) <= p.w - (n.uncharted ? 0 : 9 + p.lead)), who).toBe(true);
          const t = tapBox(n, fit);
          expect(p.x >= t.x && p.y >= t.y && p.x + p.w <= t.x + t.w && p.y + p.h <= t.y + t.h, who).toBe(true);
          for (let j = 0; j < i; j++) expect(meet(p, plates[j]), `${who} over ${s.nodes[j].id}`).toBe(false);
        });
      }
    }
  });

  it("fills any window, and never scrolls past the land", () => {
    for (const { name, page } of windows) {
      const { tall, up } = worldFit(page);
      expect(tall, name).toBeGreaterThanOrEqual(page.rows - HEAD);
      expect(up, name).toBeGreaterThanOrEqual(0);
      expect(up + WORLD.h, name).toBeLessThanOrEqual(tall);
    }
  });

  it("pins its notes beside the places, over nothing", () => {
    for (const { name, page } of windows) {
      const fit = { ox: worldFit(page).ox, view: page.view };
      for (const s of STAGES) {
        const notes = marginNotes(s.nodes);
        const out = slips(notes, s.nodes, fit);
        if (page.view >= 320) expect(out.length, `${s.name}, ${name}`).toBe(notes.length);
        for (const o of out) {
          const who = `${o.id}, ${s.name}, ${name}`;
          expect(inside(o, page.view, WORLD.h), who).toBe(true);
          expect(o.L.every((l) => canWrite(l) && textWidth(l, "narrow") <= o.w - 10), who).toBe(true);
          expect(s.nodes.some((n) => meet(o, namePlate(n, fit))), who).toBe(false);
        }
      }
    }
  });

  it("says why a place is barred", () => {
    for (const s of STAGES) for (const n of s.nodes) if (n.state === "locked") expect(canWrite(lockedWords(n)), n.id).toBe(true);
    expect(canWrite(LOCKED_FLOOR)).toBe(true);
  });
});

describe("the roads", () => {
  it("lead from every dungeon to every other, without a gap", () => {
    for (const a of IDS) {
      for (const b of IDS) {
        const line = route(a, b);
        if (a === b) {
          expect(line).toEqual([]);
          continue;
        }
        const [from, to] = [placeAt(a), placeAt(b)];
        expect(Math.hypot(line[0].x - from.x, line[0].y - from.y), `${a} to ${b}`).toBeLessThan(0.01);
        const end = line[line.length - 1];
        expect(Math.hypot(end.x - to.x, end.y - to.y), `${a} to ${b}`).toBeLessThan(0.01);
        for (let i = 1; i < line.length; i++) expect(Math.hypot(line[i].x - line[i - 1].x, line[i].y - line[i - 1].y), `${a} to ${b}`).toBeLessThan(3);
      }
    }
  });

  it("can be walked to the last step", () => {
    const line = route("depths", "bonefields");
    const p = along(line, lengthOf(line));
    const to = placeAt("bonefields");
    expect(Math.hypot(p.x - to.x, p.y - to.y)).toBeLessThan(0.01);
    for (const [id, road] of ROADS) expect(stones(road.line).length, id).toBeGreaterThan(3);
  });
});

describe("a dungeon's own page", () => {
  const nobody = DEFAULT_SAVE;
  const veteran: PlayerSave = {
    ...DEFAULT_SAVE,
    dungeons: Object.fromEntries(IDS.map((id) => [id, { highestClearedFloor: 99, clearedTiers: [...TIER_IDS] }])) as unknown as PlayerSave["dungeons"],
  };
  /** Four Legendaries in the warband make the monsters stronger, and the card keeps quiet about it
   *  (the user, 2027-01-01: "an invisible stat line"). */
  const gilded = (save: PlayerSave): PlayerSave => ({ ...save, deck: ["aegis_knight", "seraph", "archmage", "hunter"] });
  /** Everything done, and a key held for each. */
  const holder = (key: number): PlayerSave => ({
    ...DEFAULT_SAVE,
    dungeons: Object.fromEntries(IDS.map((id) => [id, { highestClearedFloor: 99, clearedTiers: { hard: true, elite: true }, key }])),
  });
  const keyed = NINE.flatMap((id) => [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 28].map((key) => ({ id, lv: 99, f: dungeonFacts(holder(key), getDungeon(id), "key", 99), who: `${id} at +${key}` })));
  const cards = [...keyed, ...IDS.flatMap((id) => [nobody, veteran].flatMap((save) => TIER_IDS.flatMap((t) => [1, 99].map((lv) => ({ id, lv, f: dungeonFacts(save, getDungeon(id), t, lv), who: `${id}, ${t}, level ${lv}` })))))];

  it("has every word of its card, inside the card", () => {
    for (const { f, lv, who } of cards) {
      const p = cardPlan(f, lv);
      const w = CARD_W - CARD_PAD * 2;
      const lead = f.cleared ? 10 : 0;
      for (const l of [...p.level, ...p.bonus, ...p.gift]) expect(canWrite(l) && textWidth(l) <= w, `${who}: ${l}`).toBe(true);
      for (const l of p.reward) expect(canWrite(l) && textWidth(l) <= w - lead, `${who}: ${l}`).toBe(true);
      expect(p.twists.length, who).toBe(f.twists.length); // a line each
      for (const l of p.twists) expect(canWrite(l) && textWidth(l, "narrow") <= w, `${who}: ${l}`).toBe(true);
      for (const { why } of f.tiers) if (why) expect(canWrite(why) && textWidth(why, whyFace(why)) <= w - 11, `${who}: ${why}`).toBe(true);
      for (const l of p.secret) expect(canWrite(l) && textWidth(l, "narrow") <= w, `${who}: ${l}`).toBe(true);
      expect(canWrite(f.enter) && textWidth(f.enter.toUpperCase(), "bold") <= CARD_W - 20, `${who}: ${f.enter}`).toBe(true);
      expect((p.foe + 3) * p.abreast - 3, who).toBeLessThanOrEqual(w);
      expect(Math.ceil(f.foes.length / p.abreast), who).toBeLessThanOrEqual(2);
      expect(p.foe, who).toBeGreaterThanOrEqual(20);
      // Every difficulty done: three ticks still fit in a row, with the key beside them too.
      expect(f.tiers.reduce((n, t) => n + textWidth(t.label) + (f.tiers.length > 3 ? 21 : 23), -3), who).toBeLessThanOrEqual(w);
    }
  });

  it("reads the same with four Legendaries in the warband", () => {
    for (const id of IDS) {
      for (const save of [nobody, veteran]) for (const t of TIER_IDS) expect(dungeonFacts(gilded(save), getDungeon(id), t, 50)).toEqual(dungeonFacts(save, getDungeon(id), t, 50));
      expect(dungeonFacts(gilded(holder(9)), getDungeon(id), "key", 99)).toEqual(dungeonFacts(holder(9), getDungeon(id), "key", 99));
    }
  });

  it("stands in any window, its card under the plate and its path in view", () => {
    for (const { name, page } of windows) {
      for (const id of IDS) {
        const lines = headLines(getDungeon(id).entryHint, page.view);
        const head = headRows(lines.length);
        expect(lines.every((l) => canWrite(l) && textWidth(l, "narrow") <= page.view - 14), `${id} in ${name}`).toBe(true);
        expect(textWidth(getDungeon(id).name) + 57, `${id} in ${name}`).toBeLessThanOrEqual(page.view - 22);
        const h = Math.max(...cards.filter((c) => c.id === id).map((c) => cardPlan(c.f, c.lv).h));
        const at = landFit(page, head, h);
        const who = `${id} in ${name}`;
        expect(at.card.x, who).toBeGreaterThanOrEqual(2);
        expect(at.card.x + CARD_W, who).toBeLessThanOrEqual(page.view - 2);
        expect(at.card.y, who).toBeGreaterThanOrEqual(head + 2);
        expect(at.card.y + h, who).toBeLessThanOrEqual(page.rows - 2);
        const spots = floorsAt(id, getDungeon(id).floors);
        expect(head + spots[0].y + 12, who).toBeLessThanOrEqual(page.rows);
        for (const s of spots) expect(s.x > 12 && s.x < 183, who).toBe(true);
        // A phone held upright shows the whole path over the card.
        if (!at.two && page.rows >= 420) expect(head + spots[0].y + 3, who).toBeLessThanOrEqual(at.card.y);
      }
    }
  });
});
