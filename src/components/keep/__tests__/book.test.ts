// What an open Compendium book promises at every window: each page of all
// thirteen holds what is on it, nothing is left out, and the guides find what
// they point at. And of its motion: every leaf and cover starts and ends flat.

import { describe, expect, it, vi } from "vitest";
import { buildBooks, type BookDef } from "@/components/compendium/books";
import { canWrite, textWidth } from "@/components/pixel/font";
import { BOONS } from "@/data/boons";
import { DUNGEONS } from "@/data/dungeons";
import { ITEM_LINES } from "@/data/items";
import { SURVIVORS } from "@/data/survivors";
import { getUnitDef, UNITS } from "@/data/units";
import { GUIDES, MAX_SEEK } from "@/meta/guides";
import { DEFAULT_SAVE, type PlayerSave } from "@/state/persistence";
import { titleLines, type Picture } from "../bookArt";
import { lettered, type Spot } from "../bookInk";
import { boonTags, BROAD, isBust, joined, layBook, plateFor, spotsOf, type Leaf } from "../bookPages";
import { bookFit, MARGIN, pageAt } from "../bookShow";
import { CLOSING, OPENING, shutBook, swingingCover, turningLeaf, type Sheet } from "../bookStage";
import { fitPage, sidestep } from "../fit";
import { hasMark } from "../marks";
import { sceneWindow } from "../scenes";
import { SCENE, SCENES } from "../sceneSheet";
import { FACES } from "../sprites";
import { exists, pages, reach, size } from "./helpers";

// It needs a browser canvas as it loads, and nothing here draws.
vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

/** The book lies over the tab bar as well. */
const windows = pages.map(({ name, k, w, h }) => ({ name, over: fitPage(k, w, h) }));
/** Different kinds of player: nothing met, and all of it hunted a long way. */
const NOVICE: PlayerSave = DEFAULT_SAVE;
const cleared = Object.fromEntries(Object.keys(DUNGEONS).map((id) => [id, { highestClearedFloor: 99 }]));
const VETERAN = {
  ...DEFAULT_SAVE,
  dungeons: cleared,
  unlockedUnits: Object.keys(UNITS),
  bestiary: Object.fromEntries(Object.keys(UNITS).map((id) => [id, { encountered: true, defeated: true }])),
  monsterKills: Object.fromEntries(Object.keys(UNITS).map((id, i) => [id, [0, 12, 148, 12345][i % 4]])),
} as unknown as PlayerSave;
const WITNESS = { ...VETERAN, bestiary: Object.fromEntries(Object.keys(UNITS).map((id) => [id, { encountered: true, defeated: false }])), unlockedUnits: [] } as unknown as PlayerSave;
/** Has found one of those who are lost, and another has joined. */
const FINDER = { ...NOVICE, met: ["warrior", "fire_mage"], unlockedUnits: [...NOVICE.unlockedUnits, "warrior"] } as PlayerSave;
const PLAYERS = { NOVICE, VETERAN, WITNESS, FINDER };

const each = (f: (book: BookDef, leaves: Leaf[], fit: ReturnType<typeof bookFit>, who: string, save: PlayerSave) => void, players: (keyof typeof PLAYERS)[] = ["NOVICE", "VETERAN", "WITNESS", "FINDER"]) => {
  for (const { name, over } of windows) {
    const fit = bookFit(over);
    for (const p of players) for (const book of buildBooks(PLAYERS[p])) f(book, layBook(book, PLAYERS[p], fit.room, MARGIN.spine), fit, `${book.id} for the ${p} in ${name}`, PLAYERS[p]);
  }
};
const flat = (spots: readonly Spot[]): Spot[] => spots.flatMap((s) => [s, ...flat(s.inside ?? [])]);

describe("an open book", () => {
  it("stands whole in every window, with its cross and its arrows", () => {
    for (const { name, over } of windows) {
      const { board, cx, top, nav, page, room } = bookFit(over);
      expect(cx - board.w, name).toBeGreaterThanOrEqual(0);
      expect(cx + board.w, name).toBeLessThanOrEqual(over.view);
      expect(top - 20, name).toBeGreaterThanOrEqual(1);
      expect(nav + 20, name).toBeLessThanOrEqual(over.rows);
      expect(room.w, name).toBeGreaterThanOrEqual(76);
      expect(room.h, name).toBeGreaterThanOrEqual(180);
      const [l, r] = [pageAt(bookFit(over), "left"), pageAt(bookFit(over), "right")];
      expect(l.x + room.w + MARGIN.spine).toBe(cx);
      expect(r.x + room.w + MARGIN.edge).toBe(cx + page.w);
    }
  });

  it("keeps everything on its pages inside them", () => {
    each((_book, leaves, { room }, who) => {
      expect(leaves.length % 2, who).toBe(0);
      leaves.forEach((leaf, i) => {
        for (const { b, y, h } of leaf.blocks) {
          expect(h, `${who}, page ${i}`).toBeGreaterThanOrEqual(b.h);
          expect(y, `${who}, page ${i}`).toBeGreaterThanOrEqual(0);
          expect(y + h, `${who}, page ${i} (${leaf.heading})`).toBeLessThanOrEqual(room.h);
        }
        const inside = (spots: readonly Spot[], w: number, h: number) => {
          for (const s of spots) {
            expect(s.x, `${who}, ${s.cls}`).toBeGreaterThanOrEqual(0);
            expect(s.x + s.w, `${who}, ${s.cls}`).toBeLessThanOrEqual(w);
            expect(s.y + s.h, `${who}, ${s.cls}`).toBeLessThanOrEqual(h);
            inside(s.inside ?? [], s.w, s.h);
          }
        };
        inside(spotsOf(leaf), room.w, room.h);
      });
    });
  });

  it("opens on its title, then its first pages, and never on two empty ones", () => {
    each((book, leaves, _fit, who) => {
      expect(leaves[0].blocks, who).toEqual([]);
      expect(leaves[1].title, who).toBe(book.title);
      expect(leaves.length, who).toBeGreaterThanOrEqual(4);
      for (let i = 2; i < leaves.length; i += 2) expect(leaves[i].blocks.length + leaves[i + 1].blocks.length, `${who}, page ${i}`).toBeGreaterThan(0);
    });
  });

  it("leaves nothing out", () => {
    each((book, leaves, _fit, who, save) => {
      const written = book.spreads.flatMap((s) => [s.left, s.right]);
      const spots = leaves.flatMap((l) => flat(spotsOf(l)));
      const open = (kind: "unit" | "item") => new Set(spots.flatMap((s) => s[kind] ?? []));
      const wanted = written.flatMap((p) => [...p.entries.flatMap((e) => (e.kind === "monster" ? [e.defId] : [])), ...(p.boss ? [p.boss.defId] : [])]);
      if (save === VETERAN) expect(open("unit"), who).toEqual(new Set(wanted));
      expect(open("item"), who).toEqual(new Set(written.flatMap((p) => p.entries.flatMap((e) => (e.kind === "item" ? [e.lineId] : [])))));
      const boons = written.flatMap((p) => p.entries.filter((e) => e.kind === "boon"));
      expect(spots.filter((s) => s.cls === "book-boon"), who).toHaveLength(boons.length);
      const words = leaves.map((l) => l.words).join(" ");
      for (const p of written) for (const s of [p.note, p.sub, p.rareTag]) if (s) expect(words, who).toContain(s);
    });
  });

  it("puts the numbered pages back together", () => {
    for (const book of buildBooks(VETERAN)) {
      const before = book.spreads.flatMap((s) => [s.left, s.right]).filter((p) => p.heading);
      const after = joined(before);
      expect(after.flatMap((p) => p.entries)).toEqual(before.flatMap((p) => p.entries));
      for (const p of after) expect(p.heading, book.id).not.toMatch(/ (II|III|IV|V|\d+)$/);
    }
  });

  it("has room for every creature in its plate", () => {
    for (const { name, over } of windows) {
      const { room } = bookFit(over);
      const books = buildBooks(VETERAN);
      for (const leaves of books.map((b) => layBook(b, VETERAN, room, MARGIN.spine))) {
        for (const s of leaves.flatMap((l) => flat(spotsOf(l)))) {
          if (!s.unit || !exists(`pixel/blender/${s.unit}_s_idle.png`)) continue;
          if (!s.cls.startsWith("book-bossbox") && isBust(s.unit, s.w)) {
            // Only his portrait: then the page must know where his face is.
            expect(FACES[s.unit], s.unit).toBeDefined();
            continue;
          }
          const { up, left, right } = reach(s.unit);
          const w = s.cls.startsWith("book-bossbox") && BROAD[s.unit] > room.w - 4 ? (room.w + MARGIN.spine) * 2 : s.w;
          const aside = Math.abs(sidestep(w, [left, right]));
          expect(Math.max(left, right) - aside, `${s.unit} in ${name}`).toBeLessThanOrEqual((w >> 1) - 2);
          expect(left + right, `${s.unit} in ${name}`).toBeLessThanOrEqual(w - 4);
          if (!BROAD[s.unit]) expect(up + 8, s.unit).toBeLessThanOrEqual((s.cls.startsWith("book-bossbox") ? 78 : plateFor(s.unit)) - 2);
          else expect(up + 8, s.unit).toBeLessThanOrEqual(BROAD[s.unit] + 6);
        }
      }
    }
  });

  it("hangs both halves of a boss across the fold at one height, however long its name", () => {
    each((_, leaves, { room }, where) => {
      leaves.forEach((leaf, i) => {
        const [mine] = flat(spotsOf(leaf)).filter((s) => s.cls.startsWith("book-bossbox") && BROAD[s.unit ?? ""] > room.w - 4);
        if (!mine) return;
        const [other] = flat(spotsOf(leaves[i ^ 1])).filter((s) => s.cls.startsWith("book-bossbox"));
        expect(other?.unit, where).toBe(mine.unit);
        expect(other.y, where).toBe(mine.y);
      });
    });
  });

  it("has a scene for every book's first page, big enough for any window", () => {
    expect(size("keep/scenes.png")).toEqual([SCENE.w * SCENES.length, SCENE.h]);
    const wanted = new Set(buildBooks(VETERAN).flatMap((b) => b.spreads.flatMap((s) => [s.left, s.right].flatMap((p) => p.art ?? []))));
    expect([...wanted].filter((id) => !SCENES.includes(id))).toEqual([]);
    for (const { name, over } of windows) {
      const { room } = bookFit(over);
      for (const id of wanted) {
        for (let h = 60; h <= Math.min(room.h - 60, 170) - 8; h++) {
          const cut = sceneWindow(id, room.w - 8, h);
          const inside = cut.x >= 0 && cut.y >= 0 && cut.x + cut.w <= SCENE.w && cut.y + cut.h <= SCENE.h;
          if (!inside) expect.fail(`${id} at ${h} in ${name}: ${JSON.stringify(cut)}`);
        }
      }
    }
  });
  it("can write every word, and no word is wider than its place", () => {
    const narrowest = Math.min(...windows.map(({ over }) => bookFit(over).room.w));
    const cell = Math.min(narrowest, 63);
    const say = (s: string, w: number) => {
      expect(canWrite(s), s).toBe(true);
      for (const l of lettered(s, w, ["narrow"]).L) expect(textWidth(l, "narrow"), `${l} of ${s}`).toBeLessThanOrEqual(w);
    };
    for (const book of buildBooks(VETERAN)) {
      expect(hasMark(book.id), book.id).toBe(true);
      for (const p of book.spreads.flatMap((s) => [s.left, s.right])) for (const s of [p.heading, p.note, p.sub, p.rareTag]) if (s) say(s, narrowest);
      for (const { name, over } of windows) {
        const { board } = bookFit(over);
        const { L, face } = titleLines(book.title, board.w);
        for (const l of L) expect(textWidth(l, face), `${book.title} in ${name}`).toBeLessThanOrEqual(board.w - 33);
        expect(L.length, book.title).toBeLessThanOrEqual(3);
      }
    }
    for (const id of Object.keys(UNITS)) say(getUnitDef(id).name, cell);
    for (const l of Object.values(ITEM_LINES)) say(l.name, cell);
    for (const b of Object.values(BOONS)) for (const s of [b.name, b.description, boonTags(b.id)]) say(s, narrowest - 8);
  });

  it("lists the lost once the first of them is found, and names only who has been met", () => {
    const pages = (save: PlayerSave) => buildBooks(save).find((b) => b.id === "heroes")!.spreads.flatMap((s) => [s.left, s.right]).filter((p) => p.lost);
    expect(pages(NOVICE)).toEqual([]);
    expect(pages(FINDER)[0].lost).toEqual(Object.values(SURVIVORS).flat().map((s) => s.unit));
    each((book, leaves, _fit, who) => {
      const list = leaves.filter((l) => l.heading === "The Lost Warbands");
      expect(list.length > 0, who).toBe(book.id === "heroes");
      for (const s of Object.values(SURVIVORS).flat()) if (book.id === "heroes") expect(list.map((l) => l.words).join(" "), who).toContain(s.clue);
    }, ["FINDER"]);
  });

  it("has what its guides point at, in every window", () => {
    const books = GUIDES.filter((g) => g.place === "book");
    expect(books.length).toBe(5);
    each((book, leaves, _fit, who, save) => {
      const guide = books.find((g) => (g.root!.includes(":not") ? book.kind === "bestiary" && !["heroes", "tendencies", "boons"].includes(book.id) : new RegExp(g.root!.match(/"([^"]+)"\]$/)![1]).test(book.title)))!;
      expect(guide, who).toBeTruthy();
      const has = (sel: string, idx: number) => {
        const [first, ...rest] = sel.split(" ");
        const sides = first === ".book-page.left" ? [0] : first === ".book-page.right" ? [1] : [0, 1];
        const spots = sides.flatMap((i) => (leaves[idx * 2 + i] ? flat(spotsOf(leaves[idx * 2 + i])) : []));
        return !rest.length || spots.some((s) => rest[0].slice(1).split(".").every((c) => s.cls.split(" ").includes(c)));
      };
      for (const step of guide.steps(save)) {
        if (!step.anchor?.startsWith(".book-page")) continue;
        // How far on it stands depends on the window: such a step turns pages
        // until it is there.
        const turns = step.seek ? [...Array(MAX_SEEK + 1).keys()] : [0];
        expect(turns.some((n) => has(step.anchor!, 1 + n)) || (!!step.fallback && has(step.fallback, 1)), `${step.anchor}: ${who}`).toBe(true);
      }
    });
  });
});

describe("a book in motion", () => {
  const paper = (width: number) => ({ width, height: 10 }) as Picture;
  const long = (s: Sheet) => s.x.slice(1).reduce((n, x, i) => n + Math.hypot(x - s.x[i], s.z[i + 1] - s.z[i]), 0);

  it("turns a leaf from flat on the right to flat on the left, always its own length", () => {
    const leaf = (t: number) => turningLeaf({ front: paper(91), back: paper(91), up: 5 }, 91, t);
    expect(leaf(0).x[40]).toBeCloseTo(91);
    expect(leaf(1).x[40]).toBeCloseTo(-91);
    for (const t of [0, 1]) for (const z of leaf(t).z) expect(z).toBeCloseTo(0);
    for (let t = 0; t <= 1; t += 0.05) {
      expect(long(leaf(t))).toBeCloseTo(91, 0);
      expect(Math.min(...leaf(t).z)).toBeGreaterThanOrEqual(0);
    }
    // The free edge goes ahead of the middle.
    expect(leaf(0.4).x[40]).toBeLessThan(leaf(0.4).x[20] * 2);
  });

  it("swings the cover from shut to flat", () => {
    const art = { outside: paper(96), inside: paper(96), edge: paper(1), up: 5 };
    const [out, inn] = swingingCover(art, 96, 0);
    expect(out.x).toEqual([0, 96]);
    expect(inn.z[0]).toBeCloseTo(inn.z[1]);
    const [, open] = swingingCover(art, 96, 1);
    expect(open.x[1]).toBeCloseTo(-96);
    expect(open.z[1]).toBeCloseTo(0.5);
    // Shut, it lies exactly where the shut book's cover was.
    const shut = shutBook({ ...art, spine: paper(22), leaves: paper(16), leavesUp: 5 }, 96, 91, 0);
    expect(shut[shut.length - 1].x).toEqual(out.x);
    expect(shut[shut.length - 1].z).toEqual(out.z);
  });

  it("does one thing after another, and is open before a guide speaks", () => {
    const { lift, cover, fly, first } = OPENING;
    expect(lift[1]).toBeLessThan(cover[0]);
    // A blank leaf may only land on an open cover.
    expect(fly[0][1]).toBeGreaterThan(cover[1]);
    expect(fly[1][1]).toBeLessThan(first[0]);
    expect(first[1]).toBeLessThan(2500);
    expect(CLOSING.drop[1]).toBeLessThan(first[1]);
    for (const g of GUIDES.filter((x) => x.place === "book")) expect(cover[0] + g.settle!, g.id).toBeGreaterThan(first[1]);
  });
});
