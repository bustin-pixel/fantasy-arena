// ============================================================================
// The oldest book in the keep: black, shut with nine locks, and none of the thirteen on
// the shelves (books.ts). It tells the quest for the Nine Seals (meta/seals) and grows
// with it: two chapters and the question who carries the lamp, a page for every seal, and
// a new chapter where the story has got to. keep/ninePages lays out what no other book has.
// ============================================================================

import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { BOOK_SHUT, BOSS_LINES, CHAPTERS, LAMP, NINTH, SEAL_PAGES, SEAL_SOLD, type ChapterId } from "@/data/sealStory";
import { getUnitDef } from "@/data/units";
import { chaptersOf, knocking, newsIn, strangerWaits } from "@/meta/seals";
import type { PlayerSave } from "@/state/persistence";
import type { BookDef, BookPage } from "./books";

export const BLACK_BOOK = "nine";
const TITLE = "The Nine Seals";

/** The Bloater, Seraphiel, the Bandit King. */
const called = (id: string): string => {
  const { name } = getUnitDef(id);
  return name.startsWith("The ") ? name.replace("The", "the") : name.includes(" the ") ? name.split(" the ")[0] : `the ${name}`;
};

/** `news`: what is new in it for this reader (newsIn, as it was when the book was opened). */
export function blackBook(save: PlayerSave, news: readonly string[] = newsIn(save)): BookDef {
  const { seals } = save;
  const { hero, broken } = seals;
  const open = knocking(save) || hero !== null;
  const there = chaptersOf(save);
  const name = hero ? getUnitDef(hero).name : "";
  const chapter = (id: ChapterId): BookPage[] => {
    const { heading, art, text } = CHAPTERS[id];
    return there.includes(id) ? [{ heading, entries: [], art, note: text.replace("{hero}", name) }] : [];
  };
  const seal = (id: string): BookPage => {
    const boss = getDungeon(id).tiers[0].boss;
    const state = broken.includes(id) ? "broken" : id === NINTH && strangerWaits(seals) ? "sold" : "whole";
    return {
      heading: getDungeon(id).name, entries: [],
      seal: { id, boss, state, ...(state === "broken" && news.includes(id) && { fresh: true }) },
      note: state === "broken" ? SEAL_PAGES[id] : state === "sold" ? SEAL_SOLD : `Beat ${called(boss)} on Elite with ${name ? `your ${name}` : "the lamp"} in the first place.`,
      ...(state === "broken" && id !== NINTH && { quote: BOSS_LINES[id].falls }),
    };
  };
  const opened = broken.filter((id) => id !== NINTH);
  const pages: BookPage[] = !open ? [] : [
    { heading: TITLE, entries: [], title: true },
    ...chapter("names"),
    ...chapter("knock"),
    { heading: LAMP.who, entries: [], note: hero ? LAMP.gone.replace("{hero}", name) : LAMP.ask, left: true },
    { heading: LAMP.heading, entries: [], lamp: true },
    ...opened.slice(0, 3).map(seal),
    ...chapter("jailers"),
    ...opened.slice(3).map(seal),
    ...chapter("guards"),
    ...chapter("stranger"),
    ...(broken.includes(NINTH) ? [seal(NINTH)] : []),
    ...chapter("rift"),
    ...chapter("throne"),
    ...chapter("hero"),
    ...DUNGEON_IDS.filter((id) => !broken.includes(id)).map(seal),
  ];
  // The first page with something new on it; or, the rest read, the lamp nobody has taken yet.
  const fresh = pages.find((p) => (p.seal ? p.seal.fresh : news.some((id) => id in CHAPTERS && CHAPTERS[id as ChapterId].heading === p.heading)));
  return {
    id: BLACK_BOOK, title: TITLE, leather: "#211f25", accent: "#a9b2bd",
    locked: !open, gateHint: open ? undefined : BOOK_SHUT,
    spreads: pages.map((left) => ({ left, right: { heading: "", entries: [] } })),
    kind: "bestiary",
    locks: DUNGEON_IDS.map((id) => broken.includes(id)),
    openAt: fresh?.heading ?? (hero ? undefined : LAMP.heading),
  };
}
