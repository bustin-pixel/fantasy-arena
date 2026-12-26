// The guide's card in the pixel look: every line any of the three speakers
// has must be one the typeface can write, and every card must fit the window.
import { describe, expect, it } from "vitest";
import { canWrite } from "@/components/pixel/font";
import { pages, size } from "@/components/keep/__tests__/helpers";
import {
  DELVE,
  DELVE_TEXT,
  GUIDES,
  INTROS,
  OMEN_TEXT,
  speakerOf,
  withForgeGift,
  withWelcomeQuest,
  type GuideSaveSlice,
} from "@/meta/guides";
import { migrateSave } from "@/state/persistence";
import { cardPlan, FACE, faceAt, plainText, richLines, SIGN, SPEAKER_NAME } from "../cardPlan";

const saves: GuideSaveSlice[] = [
  migrateSave(null),
  withForgeGift(withWelcomeQuest(migrateSave(null)), "ember_charm"),
  migrateSave({ version: 19 }),
];
const signs = Object.values(OMEN_TEXT);
/** Everything a card can say, with the path signs it lists under it. */
const said = [
  ...new Set([
    ...GUIDES.flatMap((g) => saves.flatMap((s) => g.steps(s).map((step) => step.text))),
    ...INTROS.flatMap((i) => saves.map((s) => i.text(s))),
    ...Object.values(DELVE_TEXT),
  ]),
];

describe("who is speaking", () => {
  it("Grubbins has the shop, the smith the forge, the Archivist all the rest", () => {
    for (const g of GUIDES) {
      const who = g.place === "shop" ? "grubbins" : g.place === "forge" ? "smith" : "archivist";
      expect(speakerOf(g.id), g.id).toBe(who);
    }
    for (const id of [...INTROS.map((i) => i.id), DELVE.floor, DELVE.paths]) expect(speakerOf(id), id).toBe("archivist");
  });

  it("their portraits are all on the sheet", () => {
    expect(size("keep/guides.png")).toEqual([FACE.w * 8, FACE.h * Object.keys(FACE.row).length]);
    for (const who of ["archivist", "grubbins", "smith"] as const) {
      const drawn = who === "archivist" ? 8 : 6;
      for (let t = 0; t < 20; t += 0.1) {
        for (const talking of [true, false]) {
          const n = faceAt(who, t, talking);
          expect(n, `${who} at ${t}`).toBeGreaterThanOrEqual(0);
          expect(n, `${who} at ${t}`).toBeLessThan(drawn);
        }
      }
      // Motion off: one held picture.
      if (who === "archivist") expect(faceAt(who, 3.3, false, false)).toBe(0);
    }
  });
});

describe("the words", () => {
  it("can all be written", () => {
    for (const s of [...said, ...signs]) expect(canWrite(plainText(s)), s).toBe(true);
    for (const s of Object.values(SPEAKER_NAME)) expect(canWrite(s), s).toBe(true);
  });

  it("break into lines without losing a letter or a name", () => {
    for (const s of said) {
      const lines = richLines(s, 120);
      expect(lines.map((l) => l.map((r) => r.s).join("")).join(" ")).toBe(plainText(s));
      const names = (s.match(/<b>(.*?)<\/b>/g) ?? []).join("").replace(/<\/?b>| /g, "");
      expect(lines.flatMap((l) => l.filter((r) => r.name).map((r) => r.s)).join("").replace(/ /g, "")).toBe(names);
    }
  });
});

describe("the card", () => {
  it("fits every window, with room left for what it points at", () => {
    for (const { name, w, h, k } of pages) {
      const view = Math.floor(w / k);
      for (const s of said) {
        const p = cardPlan(view, s, [], true);
        expect(p.w * k, name).toBeLessThanOrEqual(w);
        expect(p.h * k, `${name}: ${s}`).toBeLessThanOrEqual(h * 0.62);
        expect(p.words.y + p.lines.length * 9, `${name}: ${s}`).toBeLessThanOrEqual(p.sheet.y + p.sheet.h);
      }
    }
  });

  it("lists the path signs one under another, none touching", () => {
    for (const { name, w, h, k } of pages) {
      const p = cardPlan(Math.floor(w / k), DELVE_TEXT.pathsFirst, signs, false);
      expect(p.h * k, name).toBeLessThanOrEqual(h);
      expect(p.signs).toHaveLength(3);
      p.signs.forEach((s, i) => {
        const end = Math.max(s.y + SIGN.h, s.wordsAt + s.lines.length * 9 - 2);
        const next = p.signs[i + 1];
        expect(end, name).toBeLessThan(next ? Math.min(next.y, next.wordsAt) - 2 : p.sheet.y + p.sheet.h);
      });
    }
  });
});
