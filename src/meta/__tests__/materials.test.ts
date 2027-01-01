// The materials in the Bag: what is held, what was ever held, and what each is for.

import { describe, expect, it } from "vitest";
import { HEART_PIECES, PIECES_ON } from "@/data/milestones";
import { XP_STONES } from "../economy";
import {
  isStone, MATERIAL_ORDER, materialCount, materialName, materialsListed, materialWords, piecesSay, sanitizeEverHeld, STARMETAL_WORDS, withEverHeld,
  type MaterialSlice,
} from "../materials";
import { STONE_ORDER } from "../stones";

const none: MaterialSlice = { hearts: { held: 0, pieces: 0, won: 0 }, starmetal: 0, stones: {}, everHeld: [] };

describe("what was ever held", () => {
  it("is nothing for a player who has had none, and the same save comes back", () => {
    expect(withEverHeld(none)).toBe(none);
    expect(materialsListed(none)).toEqual([]);
    // Beating the Fallen King on Elite is counted in `won`: that alone is no heart in the bag.
    const won = { ...none, hearts: { held: 0, pieces: 0, won: 3 } };
    expect(withEverHeld(won)).toBe(won);
  });

  it("writes each down with its first one, a heart with its first piece", () => {
    const piece = withEverHeld({ ...none, hearts: { held: 0, pieces: 1, won: 0 } });
    expect(piece.everHeld).toEqual(["heart"]);
    const more = withEverHeld({ ...piece, starmetal: 1, stones: { great: 2, small: 0 } });
    expect(more.everHeld).toEqual(["heart", "starmetal", "great"]);
    expect(withEverHeld(more)).toBe(more);
    // A whole heart and no piece of the next is one as well.
    expect(withEverHeld({ ...none, hearts: { held: 1, pieces: 0, won: 0 } }).everHeld).toEqual(["heart"]);
  });

  it("goes on listing one when the last is used, in the Bag's order", () => {
    const used = withEverHeld({ ...none, everHeld: ["starmetal", "double"], stones: { small: 1 } });
    expect(used.everHeld).toEqual(["starmetal", "small", "double"]);
    expect(materialsListed(used)).toEqual(["starmetal", "small", "double"]);
    expect(materialCount(used, "starmetal")).toBe(0);
    expect(MATERIAL_ORDER).toEqual(["heart", "starmetal", ...STONE_ORDER]);
  });

  it("is rebuilt from whatever a save holds", () => {
    expect(sanitizeEverHeld(undefined)).toEqual([]);
    expect(sanitizeEverHeld("heart")).toEqual([]);
    expect(sanitizeEverHeld(["double", "heart", "gold", 7, "heart", null])).toEqual(["heart", "double"]);
  });
});

describe("what each is", () => {
  it("counts whole hearts, lumps and stones", () => {
    const s = { ...none, hearts: { held: 2, pieces: 3, won: 1 }, starmetal: 4, stones: { large: 5 } };
    expect(MATERIAL_ORDER.map((id) => materialCount(s, id))).toEqual([2, 4, 0, 5, 0, 0]);
    expect(piecesSay(3)).toBe(`3 of ${HEART_PIECES} pieces`);
    expect(MATERIAL_ORDER.filter(isStone)).toEqual(STONE_ORDER);
  });

  it("has a name and says what it is for, where more come from and where it is used", () => {
    expect(MATERIAL_ORDER.map(materialName)).toEqual(["Demon Heart", "Starmetal", ...STONE_ORDER.map((id) => XP_STONES[id].name)]);
    for (const id of MATERIAL_ORDER) {
      const { lore, does } = materialWords(id, 12);
      expect(lore.length, id).toBeGreaterThan(10);
      expect(does.length, id).toBeGreaterThanOrEqual(3);
      expect(does[does.length - 1], id).toMatch(/^Used (on|at) /);
    }
    // The heart's numbers are the rules', and the Forge says the same of Starmetal.
    expect(materialWords("heart", 1).does[1]).toContain(`${PIECES_ON.normal} on Normal, ${PIECES_ON.hard} on Hard, a whole heart on Elite. ${HEART_PIECES} pieces make one.`);
    expect(PIECES_ON.elite).toBe(HEART_PIECES);
    const star = materialWords("starmetal", 1);
    expect([star.lore, ...star.does].join(" ")).toContain(STARMETAL_WORDS.join(" "));
    expect(materialWords("small", 30).does.join(" ")).toContain("level 30");
  });
});
