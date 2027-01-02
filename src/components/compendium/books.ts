// ============================================================================
// Library Compendium — the book manifest. Pure data assembly (no React, no
// engine): turns the dungeon registry, the hero roster, and the item catalog
// into an ordered shelf of BookDefs, each pre-paginated into two-page spreads
// for components/keep/KeepBook. The spine palette lives here too: hand-picked
// hexes per dungeon (mockup-auditioned 2026-07-11).
// ============================================================================

import {
  DUNGEONS,
  dungeonBestiaryIds,
  getDungeon,
  isDungeonUnlocked,
  type Dungeon,
} from "@/data/dungeons";
import { FEUDS, wonBy } from "@/data/feuds";
import { DECKABLE_UNIT_IDS, UNIT_IDS, getUnitDef } from "@/data/units";
import { NATURES, TENDENCIES, type TendencyId } from "@/data/tendencies";
import { ALL_BOON_IDS, BOONS, type BoonRarity } from "@/data/boons";
import { rarityRank } from "@/data/rarities";
import { ITEM_LINES, ITEM_SLOTS } from "@/data/items";
import { heardOf } from "@/data/rivals";
import { SURVIVORS } from "@/data/survivors";
import { bestFound } from "@/meta/inventory";
import type { ItemSlot } from "@/types";
import {
  highestClearedFloorOf,
  type PlayerSave,
} from "@/state/persistence";

// ---------------------------------------------------------------------------
// Page / book shapes
// ---------------------------------------------------------------------------

export interface MonsterEntry {
  kind: "monster";
  defId: string;
}
export interface ItemEntry {
  kind: "item";
  lineId: string;
}
export interface BoonEntry {
  kind: "boon";
  boonId: string;
}
export type PageEntry = MonsterEntry | ItemEntry | BoonEntry;

export interface BookPage {
  heading: string;
  entries: PageEntry[];
  /** Title page: renders just the book's name on plain parchment (the opening
   *  leaf). The painted cover already carries the art — this page mustn't
   *  repeat it. */
  title?: boolean;
  /** Splash-painting plate (lore pages): the book id whose picture it is
   *  (components/keep/scenes). */
  art?: string;
  /** Italic flavor line under the entries (lore page, rare-quest hint). */
  note?: string;
  /** Small italic epithet line under the heading (a tendency's panel blurb). */
  sub?: string;
  /** Treatise pages (Book of Tendencies): bearer cards also count as revealed
   *  when the player OWNS the unit — you know your own warband's instincts —
   *  on top of the usual slain-in-battle bestiary reveal. */
  knownReveal?: boolean;
  /** Boss showcase page: one big framed portrait instead of the card grid. */
  boss?: { defId: string };
  /** The rare one's page names who of the ten is won there. */
  rareTag?: string;
  /** A seal's page in the black book: its lock and its guard over the note. */
  seal?: SealPage;
  /** Somebody's last words, under the note. */
  quote?: string;
  /** The Archivist's list: units that are lost somewhere (data/survivors), and where they were heard of last. */
  lost?: readonly string[];
  /** The page on which the lamp is given, or stands with whoever has it. */
  lamp?: boolean;
  /** Always on the left, whatever comes before it. */
  left?: boolean;
}

export interface SealPage {
  /** The dungeon it lies under. */
  id: string;
  boss: string;
  /** Whole; there no more, because it was sold; broken. */
  state: "whole" | "sold" | "broken";
  /** Broken since the book was last read: its lock springs open before the reader's eyes. */
  fresh?: boolean;
}

export interface BookSpread {
  left: BookPage;
  right: BookPage;
}

export interface BookDef {
  id: string;
  title: string;
  /** Leather base + embossing accent (Grand Athenaeum palette). */
  leather: string;
  accent: string;
  /** Chained shut (dungeon gate not met). */
  locked: boolean;
  gateHint?: string;
  spreads: BookSpread[];
  /** Progress plaque: defeated/total (bestiary books) or owned/total lines
   *  (items book). Absent on locked books (the plaque is hidden anyway). */
  progress?: { done: number; total: number };
  kind: "bestiary" | "items";
  /** The nine locks on its cover, in dungeon order: true for one that is broken. */
  locks?: boolean[];
  /** The heading it is leafed through to as it opens: what is new in it. */
  openAt?: string;
  /** The heading the reader is wanted at: until then the arrow for the next pages is lit. */
  leadsTo?: string;
}

// ---------------------------------------------------------------------------
// Spine palette + motifs (mockup variant 1 — Grand Athenaeum)
// ---------------------------------------------------------------------------

const SPINES: Record<string, { leather: string; accent: string }> = {
  depths: { leather: "#2e4239", accent: "#9fd4bb" },
  bonefields: { leather: "#4a4438", accent: "#e3d9b8" },
  wilds: { leather: "#4d3a22", accent: "#e0b573" },
  overgrowth: { leather: "#2f4a26", accent: "#a8e07f" },
  sealed_vault: { leather: "#2b3350", accent: "#ffd873" },
  deep_forge: { leather: "#402420", accent: "#ff9d4d" },
  eclipse_spire: { leather: "#241a38", accent: "#c4aeff" },
  fallen_cathedral: { leather: "#3d3244", accent: "#ffd76a" },
  rogues_den: { leather: "#33261a", accent: "#e8b04b" },
  heroes: { leather: "#243a5e", accent: "#f5b301" },
  tendencies: { leather: "#4a2e1f", accent: "#e09c5f" },
  boons: { leather: "#31214d", accent: "#c9a2ff" },
  items: { leather: "#571f1f", accent: "#e8c06a" },
};

// ---------------------------------------------------------------------------
// Pagination helpers
// ---------------------------------------------------------------------------

/** Cards per page — 4 keeps a 2×2 grid roomy on a phone-width spread. */
const PER_PAGE = 4;

function chunk<T>(arr: T[], size: number): T[][] {
  const out: T[][] = [];
  for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size));
  return out;
}

const ROMAN = ["", " II", " III", " IV", " V", " VI", " VII", " VIII"];
function headed(base: string, pages: PageEntry[][]): BookPage[] {
  return pages.map((entries, i) => ({ heading: base + (ROMAN[i] ?? ` ${i + 1}`), entries }));
}

/** Pair a flat page list into spreads, padding with a blank parchment page
 *  when odd so showcase pages always land face-right. */
function toSpreads(pages: BookPage[]): BookSpread[] {
  if (pages.length % 2 === 1) pages.push({ heading: "", entries: [] });
  const out: BookSpread[] = [];
  for (let i = 0; i < pages.length; i += 2) out.push({ left: pages[i], right: pages[i + 1] });
  return out;
}

// ---------------------------------------------------------------------------
// Per-book builders
// ---------------------------------------------------------------------------

function dungeonBook(dungeon: Dungeon, save: PlayerSave): BookDef {
  const spine = SPINES[dungeon.id];
  const locked = !isDungeonUnlocked(dungeon, (id) => highestClearedFloorOf(save, id));

  // Roster in tier order: fodder, then the rare quest spawn, then the boss —
  // the same walk CompendiumScreen's old MONSTER_IDS flatten did, kept per
  // dungeon. The quest spawn is included even when deckable (the Slime): it IS
  // this dungeon's rare, so its page belongs here.
  const fodder: string[] = [];
  const bosses: string[] = [];
  for (const tier of dungeon.tiers) {
    for (const id of Object.keys(tier.monsters)) if (!fodder.includes(id)) fodder.push(id);
    if (!bosses.includes(tier.boss)) bosses.push(tier.boss);
  }

  // Front page: the dungeon's lore plate. Then fodder chunks. The final spread
  // is always rare (left) + boss (right); extra bosses of multi-tier dungeons
  // (the Depths' per-tier Bloaters are one id today) ride the rare page.
  const pages: BookPage[] = [
    { heading: dungeon.name, entries: [], title: true },
    { heading: "", entries: [] },
    { heading: dungeon.name, entries: [], art: dungeon.id, note: dungeon.entryHint },
    ...headed("Denizens", chunk(fodder.map((defId) => ({ kind: "monster", defId }) as PageEntry), PER_PAGE)),
  ];
  const rare = dungeon.rare;
  const feud = FEUDS[dungeon.id];
  // The rare gets the same big showcase frame as the boss facing it.
  const rarePage: BookPage = rare
    ? {
        heading: "Rare Sighting",
        entries: [],
        boss: { defId: rare.spawnId },
        ...(feud && { rareTag: `On Hard: ${wonBy(feud).map((id) => getUnitDef(id).name).join(" & ")}`, note: feud.clue }),
      }
    : { heading: "", entries: [] };
  const bossPage: BookPage = {
    heading: "Dungeon Boss",
    entries: [],
    boss: { defId: bosses[bosses.length - 1] },
  };
  // Pad so the rare+boss pair starts a fresh spread.
  if (pages.length % 2 === 1) pages.push({ heading: "", entries: [] });
  pages.push(rarePage, bossPage);

  // The plaque's completion set is the shared dungeonBestiaryIds walk (fodder +
  // bosses + rare catalyst) — the same set the book-completion reward reads, so
  // the plaque hitting done===total and the reward firing can't drift.
  const tracked = dungeonBestiaryIds(dungeon);

  return {
    id: dungeon.id,
    title: dungeon.name,
    ...spine,
    locked,
    gateHint: locked
      ? `Clear ${getDungeon(dungeon.gate!.dungeonId).name} to unlock`
      : undefined,
    spreads: toSpreads(pages),
    progress: locked
      ? undefined
      : {
          done: tracked.filter((id) => save.bestiary[id]?.defeated).length,
          total: tracked.length,
        },
    kind: "bestiary",
  };
}

function heroesBook(save: PlayerSave): BookDef {
  // Rarity order (uncommon → legendary), stable within a rarity; grouped so page
  // headings stay honest.
  const byRarity = [...DECKABLE_UNIT_IDS].sort(
    (a, b) => rarityRank(getUnitDef(a).rarity) - rarityRank(getUnitDef(b).rarity)
  );
  const groups = new Map<string, string[]>();
  for (const id of byRarity) {
    const label = getUnitDef(id).rarity;
    if (!groups.has(label)) groups.set(label, []);
    groups.get(label)!.push(id);
  }
  const pages: BookPage[] = [
    { heading: "Heroes of the Arena", entries: [], title: true },
    { heading: "", entries: [] },
    {
      heading: "Heroes of the Arena",
      entries: [],
      art: "heroes",
      note: "Rival champions of the sand. Defeat each in the Arena to complete their pages.",
    },
    // (The Archivist begins his list when the first of them turns up alive.)
    ...(save.met.length ? [{ heading: "The Lost Warbands", entries: [], sub: "They went down with a lamp. Nobody came back.", lost: Object.values(SURVIVORS).flat().map((s) => s.unit) },
      { heading: "Not Lost at All", entries: [], sub: "Nobody has to look for these. They will come.", lost: heardOf(save) }] : []),
  ];
  for (const [rarity, ids] of groups) {
    const label = rarity === "legendary" ? "Legends" : "Champions";
    pages.push(...headed(label, chunk(ids.map((defId) => ({ kind: "monster", defId }) as PageEntry), PER_PAGE)));
  }
  return {
    id: "heroes",
    title: "Heroes of the Arena",
    ...SPINES.heroes,
    locked: false,
    spreads: toSpreads(pages),
    progress: {
      done: DECKABLE_UNIT_IDS.filter((id) => save.bestiary[id]?.defeated).length,
      total: DECKABLE_UNIT_IDS.length,
    },
    kind: "bestiary",
  };
}

/** All units bearing `id`, deckables first (uncommon → legendary), then monsters
 *  (stable by defId). Summons ride with the deckables' sort tail — the wolf
 *  and boar ARE the pack pages' whole point. */
function bearersOf(id: TendencyId): string[] {
  return inOrder(UNIT_IDS.filter((u) => getUnitDef(u).tendency === id));
}
function inOrder(bearers: string[]): string[] {
  const deckable = (u: string) => (DECKABLE_UNIT_IDS.includes(u) ? 0 : 1);
  return bearers.sort(
    (a, b) =>
      deckable(a) - deckable(b) ||
      rarityRank(getUnitDef(a).rarity) - rarityRank(getUnitDef(b).rarity) ||
      (a < b ? -1 : 1)
  );
}

function tendenciesBook(): BookDef {
  const pages: BookPage[] = [
    { heading: "The Book of Tendencies", entries: [], title: true },
    { heading: "", entries: [] },
    {
      heading: "The Book of Tendencies",
      entries: [],
      art: "tendencies",
      note:
        "Every creature fights by instinct — the tendency that chooses its prey. Learn them, and the field stops being chaos: screen your healer from the faithbane, feed the brawler a shield. One law binds them all: a bellowed taunt overrides every instinct, without exception.",
    },
  ];
  // One treatise entry per tendency, in registry order (Brawler — the default —
  // opens the chapter). Bearer cards spill onto continuation pages if a
  // tendency ever collects more than a grid's worth.
  for (const [id, t] of Object.entries(TENDENCIES) as [
    TendencyId,
    (typeof TENDENCIES)[TendencyId],
  ][]) {
    const chunks = chunk(
      bearersOf(id).map((defId) => ({ kind: "monster", defId }) as PageEntry),
      PER_PAGE
    );
    if (chunks.length === 0) chunks.push([]);
    pages.push(
      ...chunks.map((entries, i) => ({
        heading: t.name + (i > 0 ? (ROMAN[i] ?? ` ${i + 1}`) : ""),
        sub: t.blurb,
        entries,
        knownReveal: true,
        // The full treatise text rides the last (usually only) page.
        note: i === chunks.length - 1 ? t.detail : undefined,
      }))
    );
  }
  // And what a whole family is by nature, besides.
  for (const [name, note] of Object.entries(NATURES)) {
    const family = inOrder(DECKABLE_UNIT_IDS.filter((u) => getUnitDef(u).nature?.name === name));
    pages.push({
      heading: name,
      sub: getUnitDef(family[0]).nature!.text,
      entries: family.map((defId) => ({ kind: "monster", defId })),
      knownReveal: true,
      note,
    });
  }
  return {
    id: "tendencies",
    title: "The Book of Tendencies",
    ...SPINES.tendencies,
    locked: false,
    spreads: toSpreads(pages),
    kind: "bestiary",
  };
}

const BOON_CHAPTER: Record<BoonRarity, string> = {
  common: "Common Boons",
  rare: "Rare Boons",
  epic: "Epic Boons",
  legendary: "Legendary Boons",
  mythic: "Mythic Boons",
};

/** The Book of Boons — the full Endless-mode boon catalog, chaptered by
 *  rarity. Pure rules reference like the tendency treatise: never locked, no
 *  reveal tiers, no progress plaque. */
function boonsBook(): BookDef {
  const pages: BookPage[] = [
    { heading: "The Book of Boons", entries: [], title: true },
    { heading: "", entries: [] },
    {
      heading: "The Book of Boons",
      entries: [],
      art: "boons",
      note:
        "Whenever a rare or a boss falls in the Endless deep, the horde pauses and three boons are offered — take one, and it blesses the whole warband for the rest of the run. Choose with care: there are far more than you can ever take, and one made complete is worth more than three begun. The deeper you descend the rarer the offers: the legendary and mythic blessings will not show themselves at all until the horde has taken your measure. Spend a reroll if the offer displeases you, or decline it entirely and let your warband bind its wounds instead. Marked boons come only once; a fallen ally calls forth a Second Chance.",
    },
  ];
  // Derived from BOON_CHAPTER, NOT a literal list. This loop used to be
  // hardcoded to ["common", "rare", "epic"], so adding the legendary and mythic
  // tiers left seven boons with chapter headings written but no chapter ever
  // built — invisible in the book, with nothing to fail at compile time. Keying
  // off the Record means a new rarity is a type error in BOON_CHAPTER (which is
  // exhaustive) and appears here automatically.
  for (const rarity of Object.keys(BOON_CHAPTER) as BoonRarity[]) {
    const ids = ALL_BOON_IDS.filter((id) => BOONS[id].rarity === rarity);
    if (ids.length === 0) continue;
    pages.push(
      ...headed(
        BOON_CHAPTER[rarity],
        chunk(ids.map((boonId) => ({ kind: "boon", boonId }) as PageEntry), PER_PAGE)
      )
    );
  }
  return {
    id: "boons",
    title: "The Book of Boons",
    ...SPINES.boons,
    locked: false,
    spreads: toSpreads(pages),
    kind: "bestiary",
  };
}

const SLOT_LABEL: Record<ItemSlot, string> = {
  weapon: "Weapons",
  armor: "Armor",
  trinket: "Trinkets",
};

/** Does the save own any copy of this line, at any quality/star? (What was ever found:
 *  bestFound in meta/inventory.) */
export function ownsLine(save: PlayerSave, lineId: string): boolean {
  return Object.keys(save.items).some(
    (key) => key.startsWith(lineId + ":") && save.items[key] > 0
  );
}

function itemsBook(save: PlayerSave): BookDef {
  const lineIds = Object.keys(ITEM_LINES);
  const pages: BookPage[] = [
    { heading: "Arms & Relics", entries: [], title: true },
    { heading: "", entries: [] },
    {
      heading: "Arms & Relics",
      entries: [],
      art: "items",
      note: "A full catalog of the armory — every weapon, armor, and trinket line, and the dungeon signatures beside them. Each page fills in as you find the piece.",
    },
  ];
  // Chapters by slot, base lines first then that slot's dungeon signatures.
  for (const slot of ITEM_SLOTS) {
    const ids = lineIds.filter((id) => ITEM_LINES[id].slot === slot);
    ids.sort((a, b) => Number(!!ITEM_LINES[a].dungeonId) - Number(!!ITEM_LINES[b].dungeonId));
    pages.push(
      ...headed(SLOT_LABEL[slot], chunk(ids.map((lineId) => ({ kind: "item", lineId }) as PageEntry), PER_PAGE))
    );
  }
  return {
    id: "items",
    title: "Arms & Relics",
    ...SPINES.items,
    locked: false,
    spreads: toSpreads(pages),
    progress: {
      done: lineIds.filter((id) => bestFound(save, id) >= 0).length,
      total: lineIds.length,
    },
    kind: "items",
  };
}

// ---------------------------------------------------------------------------
// The shelf
// ---------------------------------------------------------------------------

/** Every book on the shelf, in shelf order: the nine dungeons down the gate
 *  chain, then the Heroes tome, the two rules treatises (tendencies, boons),
 *  and the item catalog. */
export function buildBooks(save: PlayerSave): BookDef[] {
  return [
    ...Object.values(DUNGEONS).map((d) => dungeonBook(d, save)),
    heroesBook(save),
    tendenciesBook(),
    boonsBook(),
    itemsBook(save),
  ];
}
