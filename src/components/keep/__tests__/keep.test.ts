// The Black Keep's rules that a screenshot can't hold: the three tabs fill any
// window, every unit stands wholly inside its card facing us, every book has
// its mark and its place in every vault, and all of it can be written in the
// pixel typeface.

import { describe, expect, it } from "vitest";
import { buildBooks } from "@/components/compendium/books";
import { canWrite, textWidth, wrapText } from "@/components/pixel/font";
import { lookOf } from "@/data/promotions";
import { boxOf } from "../sprites";
import { plateOf } from "../bookPages";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { DEFAULT_SAVE } from "@/state/persistence";
import { armouryLayout, CARD, CARD_FOOT, HALL_TOP, inView, libraryLayout, OFF, PED, placeUnder, PLATE, sidestep, STAGE, TABS, W } from "../fit";
import { hasMark } from "../marks";
import { ARCHIVIST, MIST, PINNED, ROOMS, SIDE, TOMES, WING } from "../sheets";
import { fitted, pedestalName } from "../ui";
import { exists, pages, reach, size } from "./helpers";

describe("the window", () => {
  it("is filled edge to edge at every size", () => {
    for (const { name, w, h, k, page } of pages) {
      expect(page.cols * k, name).toBeGreaterThanOrEqual(w - 0.02 * k);
      expect((page.tall + TABS) * k, name).toBeGreaterThanOrEqual(h - 0.02 * k);
      // The middle of every room, with all its buttons, is on show.
      expect(page.view, name).toBeGreaterThanOrEqual(W);
      expect(page.mid, name).toBeGreaterThanOrEqual(0);
      expect(page.mid + W, name).toBeLessThanOrEqual(page.cols);
    }
  });

  it("keeps whole pixels where the window has room for them", () => {
    for (const { name, w, h, k, dpr } of pages) {
      if ((w <= 440 && h > w) || k < 1.6) continue;
      expect(Math.abs(k * dpr - Math.round(k * dpr)), name).toBeLessThan(1e-6);
    }
  });
});

describe("a unit let go in the Collection", () => {
  it("leaves the warband under the pedestals or beside them, if it stood on one", () => {
    for (const [x, y] of [[PED(1), PLATE + 1], [PED(0) - 31, 80], [PED(3) + 31, 80]] as const) {
      expect(placeUnder(x, y, 1, 4)).toBe(OFF);
      expect(placeUnder(x, y, -1, 4)).toBeNull(); // one from its card just goes back
    }
  });

  it("goes back after a slip, over the wall above, and on its own or a free pedestal", () => {
    expect(placeUnder(PED(1) + 20, 70, 1, 4)).toBeNull();
    expect(placeUnder(PED(1), PLATE, 1, 4)).toBeNull();
    expect(placeUnder(PED(2), 5, 1, 4)).toBeNull();
    expect(placeUnder(PED(3), 70, 1, 3)).toBeNull();
  });

  it("swaps with whoever stands there; a newcomer takes the next free pedestal", () => {
    expect(placeUnder(PED(2) + 10, 70, 0, 4)).toBe(2);
    expect(placeUnder(PED(0), 70, -1, 2)).toBe(0);
    expect(placeUnder(PED(3), 70, -1, 2)).toBe(2);
  });
});

/** A unit as it is born, and in whatever a promotion dresses it in. */
const looksOf = (id: string): string[] => [...new Set([id, ...(["rare", "epic", "legendary"] as const).map((q) => lookOf(id, q))])];

describe("the Collection", () => {
  it("lays out every card inside the window, none over another", () => {
    for (const { name, page } of pages) {
      for (const n of [0, 1, 25, 29]) {
        const at = armouryLayout(page, n);
        const spots = Array.from({ length: n }, (_, i) => at.at(i));
        for (const { x, y } of spots) {
          expect(x, name).toBeGreaterThanOrEqual(1);
          expect(x + CARD.w, name).toBeLessThanOrEqual(page.view - 1);
          expect(y + CARD.h, name).toBeLessThanOrEqual(at.under);
        }
        expect(new Set(spots.map(({ x, y }) => `${x},${y}`)).size).toBe(n);
        expect(STAGE + at.under, name).toBeGreaterThanOrEqual(page.rows);
      }
      expect(armouryLayout(page, 29).per, name).toBeGreaterThanOrEqual(3);
    }
  });

  it("stands every unit wholly inside its card", () => {
    // …and in whatever a promotion dresses it in.
    const looks = DECKABLE_UNIT_IDS.flatMap(looksOf);
    expect(looks).toContain("archer_legendary");
    for (const id of looks) {
      const { up, left, right } = reach(boxOf(id));
      // The frame is two pixels thick; chosen, the card grows and they fit still.
      for (const [w, h] of [[CARD.w, CARD.h], [CARD.w + 6, CARD.h + 7]]) {
        const x = (w >> 1) + sidestep(w, [left, right]);
        expect(x - left, `${id}, left`).toBeGreaterThanOrEqual(2);
        expect(x + right, `${id}, right`).toBeLessThanOrEqual(w - 3);
        expect(h - CARD_FOOT - up, `${id}, top`).toBeGreaterThanOrEqual(2);
      }
    }
  });

  it("has a plate in the book tall enough for every look", () => {
    for (const id of DECKABLE_UNIT_IDS) for (const look of looksOf(id)) expect(reach(boxOf(look)).up + 8, look).toBeLessThanOrEqual(plateOf(id, boxOf(look)) - 2);
  });

  it("shows whoever stands on a pedestal whole, long blade and all, a step aside at most", () => {
    const looks = DECKABLE_UNIT_IDS.flatMap(looksOf);
    for (const id of looks) {
      const { left, right } = reach(id);
      for (const i of [0, 1, 2, 3]) {
        const x = inView(PED(i), W, [left, right]);
        expect(x - left, id).toBeGreaterThanOrEqual(2); // (the line of light round it, and one more)
        expect(x + right, id).toBeLessThanOrEqual(W - 3);
        // (The biggest Ogre and the tails of a Legendary Trickster's cloak are broader than two pedestals are apart.)
        expect(Math.abs(x - PED(i)), id).toBeLessThanOrEqual(i % 3 ? 0 : ["ogre_legendary", "trickster_legendary"].includes(id) ? 10 : 6);
      }
    }
  });

  it("can write every unit's name on its strip and under its pedestal", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const { name } = getUnitDef(id);
      expect(canWrite(name), name).toBe(true);
      expect(fitted(name, CARD.w - 6).s, name).toBe(name);
      const lines = pedestalName(name);
      expect(lines.length, name).toBeLessThanOrEqual(2);
      for (const l of lines) expect(textWidth(l.s, l.face), l.s).toBeLessThanOrEqual(46);
    }
  });
});

describe("the Compendium", () => {
  const books = buildBooks(DEFAULT_SAVE);
  const pinned = Object.keys(PINNED);

  it("has a mark and one place for every book", () => {
    expect(books.filter((b) => !hasMark(b.id)).map((b) => b.id)).toEqual([]);
    const tomes = books.map((b) => b.id).filter((id) => !pinned.includes(id));
    expect(tomes.length + pinned.length).toBe(books.length);
    for (const [vault, set] of Object.entries(TOMES)) expect(Object.keys(set).sort(), vault).toEqual([...tomes].sort());
  });

  it("can write every title and every way to unlock one", () => {
    for (const b of books) {
      expect(canWrite(b.title), b.title).toBe(true);
      if (b.gateHint) expect(canWrite(b.gateHint), b.gateHint).toBe(true);
      if (!pinned.includes(b.id)) for (const l of wrapText(b.title, 62)) expect(textWidth(l), l).toBeLessThanOrEqual(66);
    }
  });

  it("shows the Archivist, his four books and every tome in any window", () => {
    for (const { name, page } of pages) {
      const at = libraryLayout(page);
      expect(at.crop, name).toBeGreaterThanOrEqual(0);
      expect(at.crop, name).toBeLessThanOrEqual(ARCHIVIST.y);
      expect(at.desk + at.under, name).toBeGreaterThanOrEqual(page.rows);
      for (const { box: [x0, , x1, y1] } of Object.values(TOMES[at.vault])) {
        expect(page.mid + x0, name).toBeGreaterThanOrEqual(0);
        expect(page.mid + x1, name).toBeLessThanOrEqual(page.view);
        expect(y1 + 20, name).toBeLessThanOrEqual(at.under);
      }
    }
  });
});

describe("the pictures", () => {
  it("are all there, at the sizes the code cuts them by", () => {
    for (const [room, { rows }] of Object.entries(ROOMS)) {
      expect(size(`keep/${room}.png`), room).toEqual([W + SIDE * 2, rows]);
      expect(size(`keep/${room}_wide.png`), room).toEqual([W + WING * 2, rows]);
      expect(exists(`keep/${room}_fx.png`), room).toBe(true);
    }
    expect(size("keep/archivist.png")).toEqual([ARCHIVIST.w * 8, ARCHIVIST.h * (ARCHIVIST.frames / 8)]);
    expect(size("keep/mist.png")).toEqual([MIST.w, MIST.h]);
    expect(HALL_TOP + STAGE).toBeLessThan(ROOMS.hall.rows);
  });
});
