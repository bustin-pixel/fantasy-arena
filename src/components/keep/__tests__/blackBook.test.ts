// The black book on the Archivist's desk (compendium/blackBook, keep/ninePages): at every step
// of the quest and in every window its pages hold what is on them, one leaf to a page, the lamp
// lies across from its question, it opens where something is new, and its pictures are there.

import { describe, expect, it, vi } from "vitest";
import { BLACK_BOOK, blackBook } from "@/components/compendium/blackBook";
import { canWrite, textWidth } from "@/components/pixel/font";
import { DUNGEON_IDS } from "@/data/dungeons";
import { lookOf } from "@/data/promotions";
import { BOOK_SHUT, CHAPTERS, LAMP, NINTH } from "@/data/sealStory";
import { freshSeals, HEROES, newsIn, readBook, type SealSave } from "@/meta/seals";
import { GUIDES } from "@/meta/guides";
import { DEFAULT_SAVE, type PlayerSave } from "@/state/persistence";
import { lettered } from "../bookInk";
import { layBook, spotsOf } from "../bookPages";
import { bookFit, MARGIN } from "../bookShow";
import { fitPage, sidestep } from "../fit";
import { hasMark } from "../marks";
import { BOX, LAMP_SAYS, lampPlan, LOCK_FRAMES, NINE_DESK, WHOLE } from "../ninePages";
import { SCENES } from "../sceneSheet";
import { pages, reach, size } from "./helpers";

vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

const EIGHT = DUNGEON_IDS.filter((id) => id !== NINTH);
const at = (seals: Partial<SealSave>): PlayerSave => ({
  ...structuredClone(DEFAULT_SAVE),
  dungeons: { depths: { highestClearedFloor: 9, clearedTiers: { hard: true } } },
  seals: { ...freshSeals(), ...seals },
});
const STEPS: Record<string, PlayerSave> = {
  "the knocking": at({}),
  "the lamp given": at({ hero: "knight" }),
  "one broken": at({ hero: "knight", broken: ["wilds"] }),
  "one sold": at({ hero: "knight", sold: true }),
  "five broken": at({ hero: "knight", broken: EIGHT.slice(0, 5), sold: true }),
  "eight broken": at({ hero: "knight", broken: EIGHT, sold: true }),
  "all of it": at({ hero: "knight", broken: [...EIGHT, NINTH], sold: true, ninth: "won", kingFell: true }),
};
const windows = pages.map(({ name, k, w, h }) => ({ name, fit: bookFit(fitPage(k, w, h)) }));

describe("the black book", () => {
  it("is shut until something knocks", () => {
    expect(blackBook(DEFAULT_SAVE)).toMatchObject({ id: BLACK_BOOK, locked: true, gateHint: BOOK_SHUT, spreads: [] });
    expect(canWrite(BOOK_SHUT)).toBe(true);
    for (const s of Object.values(STEPS)) expect(blackBook(s).locked).toBe(false);
  });

  it("has a leaf for every page, in every window, with all of it on the leaf", () => {
    for (const [step, save] of Object.entries(STEPS)) for (const { name, fit: { room } } of windows) {
      const book = blackBook(save);
      const leaves = layBook(book, save, room, MARGIN.spine);
      const who = `${step} in ${name}`;
      expect(leaves.length % 2, who).toBe(0);
      expect(leaves[1].title, who).toBe(book.title);
      for (const leaf of leaves) {
        for (const { b, y, h } of leaf.blocks) {
          expect(h, `${who}: ${leaf.heading}`).toBeGreaterThanOrEqual(b.h);
          expect(y + h, `${who}: ${leaf.heading}`).toBeLessThanOrEqual(room.h);
        }
        for (const s of spotsOf(leaf)) expect(s.x + s.w, `${who}: ${s.cls}`).toBeLessThanOrEqual(room.w);
      }
      const on = (heading: string) => leaves.findIndex((l) => l.heading === heading);
      expect(on(LAMP.who) % 2, who).toBe(0);
      expect(on(LAMP.heading), who).toBe(on(LAMP.who) + 1);
      // A page is never cut in two: nobody turns a leaf in the middle of a jailer's last words.
      for (const p of book.spreads.map((s) => s.left)) expect(leaves.filter((l) => l.heading === p.heading && l.blocks.length), `${who}: ${p.heading}`).toHaveLength(p.title ? 0 : 1);
    }
  });

  it("can write every word of it", () => {
    const narrowest = Math.min(...windows.map(({ fit }) => fit.room.w));
    for (const save of Object.values(STEPS)) for (const { left: p } of blackBook(save).spreads) {
      for (const s of [p.heading, p.note, p.quote]) {
        if (!s) continue;
        expect(canWrite(s), s).toBe(true);
        for (const l of lettered(s, narrowest - 6, ["narrow"]).L) expect(textWidth(l, "narrow"), l).toBeLessThanOrEqual(narrowest - 6);
      }
    }
    for (const s of LAMP_SAYS) expect(textWidth(s, "narrow")).toBeLessThanOrEqual(lampPlan(narrowest).button.w - 6);
  });

  it("opens where something is new, and springs each lock once", () => {
    expect(blackBook(STEPS["the knocking"]).openAt).toBe(CHAPTERS.king.heading);
    // Read, and nobody has taken the lamp: the question.
    expect(blackBook(readBook(STEPS["the knocking"])).openAt).toBe(LAMP.heading);
    // And the arrow is lit all the way to it, until it is answered.
    expect(blackBook(STEPS["the knocking"]).leadsTo).toBe(LAMP.heading);
    expect(blackBook(STEPS["the lamp given"]).leadsTo).toBeUndefined();
    const before = readBook(STEPS["the lamp given"]);
    expect(blackBook(before).openAt).toBeUndefined();
    const after = { ...before, seals: { ...before.seals, broken: ["wilds"] } };
    const book = blackBook(after);
    expect(book.openAt).toBe("The Wilds");
    expect(book.spreads.flatMap((s) => (s.left.seal?.fresh ? [s.left.seal.id] : []))).toEqual(["wilds"]);
    expect(blackBook(readBook(after)).spreads.some((s) => s.left.seal?.fresh)).toBe(false);
    // Still new for as long as it lies open, whatever is written down meanwhile.
    expect(blackBook(readBook(after), newsIn(after)).openAt).toBe("The Wilds");
  });

  it("has nine seals and nine locks, and says how the whole ones break", () => {
    for (const [step, save] of Object.entries(STEPS)) {
      const book = blackBook(save);
      const seals = book.spreads.flatMap((s) => s.left.seal ?? []);
      expect(seals.map((s) => s.id).sort(), step).toEqual([...DUNGEON_IDS].sort());
      expect(book.locks!.filter(Boolean), step).toHaveLength(save.seals.broken.length);
    }
    const page = (step: string, id: string) => blackBook(STEPS[step]).spreads.find((s) => s.left.seal?.id === id)!.left;
    expect(page("the knocking", "depths").note).toBe("Beat the Bloater on Normal with the lamp in the warband.");
    expect(page("the lamp given", NINTH).note).toBe("Beat the Bandit King on Normal with your Knight in the warband.");
    expect(page("one sold", NINTH).seal!.state).toBe("sold");
  });

  it("has its pictures", () => {
    expect(hasMark(BLACK_BOOK)).toBe(true);
    for (const c of Object.values(CHAPTERS)) expect(SCENES, c.id).toContain(c.art);
    const [w, h] = size("keep/nine.png");
    expect(w).toBeGreaterThanOrEqual(LOCK_FRAMES * 24);
    for (const { row, frames } of Object.values(NINE_DESK.rows)) {
      expect(frames * NINE_DESK.w).toBeLessThanOrEqual(w);
      expect(NINE_DESK.sheet + (row + 1) * NINE_DESK.h).toBeLessThanOrEqual(h);
    }
    expect(BOX).toBeGreaterThan(30);
    expect(lampPlan(78).cells.map((c) => c.id)).toEqual(HEROES);
  });

  it("stands the four wholly inside their boxes, or shows only their faces", () => {
    expect([lampPlan(78).faces, lampPlan(112).faces]).toEqual([true, false]);
    const looks = HEROES.flatMap((id) => [id, lookOf(id, "epic")]);
    for (const id of looks) {
      const { left, right } = reach(id);
      const x = (WHOLE >> 1) + sidestep(WHOLE, [left, right]);
      expect(x - left, id).toBeGreaterThanOrEqual(1);
      expect(x + right, id).toBeLessThanOrEqual(WHOLE - 2);
    }
  });

  it("is nobody's how-to: no guide of the other books starts on it", () => {
    for (const g of GUIDES.filter((x) => x.place === "book")) {
      const named = [...g.root!.matchAll(/(:not\()?\[aria-label[*^]?="([^"]+)"\]/g)].map((m) => ({ not: !!m[1], name: m[2] }));
      expect(named.some((n) => (n.not ? n.name === "The Nine Seals" : n.name !== "The Nine Seals")), g.id).toBe(true);
    }
  });
});
