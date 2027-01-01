// The spare looks of the promoted units, and the milestone each one takes of a Legendary.

import { describe, expect, it } from "vitest";
import { LOOK_STEP, lookMilestones, SPARE_LOOKS } from "../looks";
import { milestonesTo } from "../milestones";
import { PROMOTIONS, stepOpen } from "../promotions";
import { DECKABLE_UNIT_IDS, UNITS } from "../units";

const EVERY = Object.entries(SPARE_LOOKS);

describe("the spare looks", () => {
  it("belong to the nineteen that can be raised to Legendary, and to none who is born one", () => {
    expect(EVERY.map(([id]) => id).sort()).toEqual(Object.keys(PROMOTIONS).sort());
    for (const [id] of EVERY) {
      expect(DECKABLE_UNIT_IDS, id).toContain(id);
      expect(stepOpen(id, "legendary"), id).toBe(true);
      expect(UNITS[id].rarity, id).not.toBe("legendary");
    }
    for (const id of DECKABLE_UNIT_IDS.filter((u) => UNITS[u].rarity === "legendary")) expect(lookMilestones(id), id).toEqual([]);
    expect(lookMilestones("nobody")).toEqual([]);
  });

  it("are the fifty-one with a Legendary form in the archive, each named once", () => {
    const all = EVERY.flatMap(([id, looks]) => looks.map((l) => `${id}/${l.id}`));
    expect(all.length).toBe(51);
    expect(new Set(all).size).toBe(all.length);
    for (const [id, looks] of EVERY) {
      expect(looks.length, id).toBeGreaterThan(0);
      expect(new Set(looks.map((l) => l.name)).size, id).toBe(looks.length);
      for (const l of looks) expect(l.id, id).toMatch(/^[a-z]+(-[a-z]+)*$/);
    }
    expect(SPARE_LOOKS.warrior.length).toBe(8);
  });
});

describe("what a look takes", () => {
  it("is one of the unit's three Legendary milestones, in turn, counted on", () => {
    for (const [id, looks] of EVERY) {
      const three = milestonesTo(id, "legendary");
      expect(three.length, id).toBe(3);
      const took = lookMilestones(id);
      expect(took.map((m) => m.id), id).toEqual(looks.map((l) => l.id));
      took.forEach((m, i) => {
        const base = three[i % 3];
        expect([m.deed, m.says], `${id} ${m.id}`).toEqual([base.deed, base.says]);
        // Each a quarter of the Legendary number further than the one before, give or take the rounding.
        const want = base.need * (1 + LOOK_STEP * (i + 1));
        expect(Math.abs(m.need - want) / want, `${id} ${m.id}`).toBeLessThan(0.03);
        expect(m.need, `${id} ${m.id}`).toBeGreaterThan(base.need);
        expect(Number.isInteger(m.need), `${id} ${m.id}`).toBe(true);
      });
      // The same deed never asks for less the second time round.
      for (let i = 3; i < took.length; i++) expect(took[i].need, `${id} ${took[i].id}`).toBeGreaterThan(took[i - 3].need);
    }
  });

  it("is written as the milestones are", () => {
    const knight = lookMilestones("knight");
    expect(knight.map((m) => [m.name, m.says, m.need])).toEqual([["The Banneret", "Foes taunted", 72500], ["The Champion", "Blows taken", 265000]]);
    expect(lookMilestones("ranger")[2]).toMatchObject({ name: "The Wyrm Hunter", deed: "bosses", need: 350 });
    expect(lookMilestones("warrior")[7]).toMatchObject({ id: "executioner-barbed-sword", deed: "cleaves", need: 7200 });
  });
});
