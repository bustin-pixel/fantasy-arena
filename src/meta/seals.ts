// ============================================================================
// The Nine Seals: the quest that makes one of the first four a Legendary
// (docs/road-to-legendary-plan.md). After the first win on Hard the Archivist hears
// knocking under the dungeons, and the player says who carries the lamp down. From then
// on every dungeon won on Elite with that hero in front breaks the seal under its boss.
// The ninth has been sold: a stranger beside the gate has it, and he wants gold for it,
// or a fight. All nine broken, what was in them makes the hero a Legendary there and then,
// and the mountain over the cathedral opens (state/persistence riftOpen): the Fallen King's
// end is what is left of the story. Pure; the state binds it.
// ============================================================================

import { DUNGEON_IDS } from "@/data/dungeons";
import { ITEM_QUALITIES, MAX_STARS, parseItemKey, type ItemKey } from "@/data/items";
import { stepOpen, type Qualities } from "@/data/promotions";
import { RIFT } from "@/data/rift";
import { CHAPTERS, NINTH, type ChapterId } from "@/data/sealStory";
import type { TierId } from "@/data/tiers";
import { YARD } from "@/data/yard";
import type { ItemLoadouts } from "@/types";
import { STARTER_UNIT_IDS } from "./economy";
import { availableCount } from "./inventory";

export { NINTH };

export interface SealSave {
  /** Who carries the lamp: chosen once, for good. */
  hero: string | null;
  /** The dungeons whose seal is broken, in the order they broke. */
  broken: string[];
  /** The Bandit King has been beaten for his, and had none. */
  sold: boolean;
  /** How the ninth was come by. */
  ninth: "paid" | "won" | null;
  /** He has been refused, and fought, and is still there. */
  fought: boolean;
  /** The Fallen King's reign is over, and the hero was there. */
  kingFell: boolean;
  /** What the player has seen in the black book: chapters, and seals (by their dungeon) whose
   *  lock has sprung open. */
  read: string[];
}
export const freshSeals = (): SealSave => ({ hero: null, broken: [], sold: false, ninth: null, fought: false, kingFell: false, read: [] });

/** The part of the save the quest reads and writes. */
export interface SealSlice {
  seals: SealSave;
  dungeons: Record<string, { highestClearedFloor: number; clearedTiers?: { hard?: boolean; elite?: boolean } } | undefined>;
  unitQuality: Qualities;
  unlockedUnits: readonly string[];
}

/** Whom the lamp can be given to; the others wait for their own Legendary form. */
export const HEROES: readonly string[] = STARTER_UNIT_IDS;
export const heroIsReady = (id: string): boolean => HEROES.includes(id) && stepOpen(id, "legendary");

/** Something knocks as soon as any dungeon has been won on Hard. */
export const knocking = (save: Pick<SealSlice, "dungeons">): boolean =>
  DUNGEON_IDS.some((id) => save.dungeons[id]?.clearedTiers?.hard || save.dungeons[id]?.clearedTiers?.elite);
export const canCarry = (save: SealSlice, id: string): boolean => !save.seals.hero && knocking(save) && heroIsReady(id) && save.unlockedUnits.includes(id);

/** The lamp is given. */
export function chooseHero<S extends SealSlice>(save: S, id: string): S {
  if (!canCarry(save, id)) return save;
  return { ...save, seals: { ...save.seals, hero: id } };
}

// --- a battle is over ---------------------------------------------------------

export interface SealFacts {
  dungeonId: string;
  tier?: TierId;
  /** The boss's own room. */
  boss?: boolean;
  won: boolean;
  deck: readonly string[];
}
/** What a won battle does for the quest; `next` is the quest after it. */
export interface SealNews {
  hero: string;
  /** This dungeon's seal broke. */
  broke: string | null;
  /** There was none: he had sold it. */
  sold: boolean;
  king: boolean;
  /** That was the last of the nine: the hero is Legendary. */
  risen: boolean;
  next: SealSave;
}
/** `save` as it was before the battle. Null: nothing came of it. */
export function sealNews(save: Pick<SealSlice, "seals">, { dungeonId, tier = "normal", boss, won, deck }: SealFacts): SealNews | null {
  const { seals } = save;
  const { hero } = seals;
  if (!hero || !won || !boss || !deck.includes(hero)) return null;
  const ahead = deck[0] === hero;
  const one = DUNGEON_IDS.includes(dungeonId);
  const down = ahead && tier === "elite";
  const ninth = down && dungeonId === YARD.id && strangerDeals(seals);
  const broke = ninth ? NINTH : down && one && dungeonId !== NINTH && !seals.broken.includes(dungeonId) ? dungeonId : null;
  const sold = down && dungeonId === NINTH && !seals.sold;
  const king = down && dungeonId === RIFT.id && !seals.kingFell;
  if (!broke && !sold && !king) return null;
  const broken = broke ? [...seals.broken, broke] : seals.broken;
  return {
    hero, broke, sold, king,
    risen: broke !== null && allBroken({ broken }),
    next: {
      ...seals,
      broken,
      sold: seals.sold || sold,
      ninth: ninth ? "won" : seals.ninth,
      kingFell: seals.kingFell || king,
    },
  };
}
export const foldSeals = <S extends Pick<SealSlice, "seals" | "unitQuality">>(save: S, news: SealNews | null): S => (news ? risen({ ...save, seals: news.next }) : save);
/** With all nine broken whoever carries the lamp is Legendary, whatever it was. */
export function risen<S extends Pick<SealSlice, "seals" | "unitQuality">>(save: S): S {
  const { hero } = save.seals;
  return hero && allBroken(save.seals) && save.unitQuality[hero] !== "legendary" ? { ...save, unitQuality: { ...save.unitQuality, [hero]: "legendary" } } : save;
}

/** Whether the boss of this room has a seal under him that this band would break: he has
 *  something to say about it. */
export const sealAtStake = (save: Pick<SealSlice, "seals">, facts: Omit<SealFacts, "won">): SealNews | null => {
  const news = sealNews(save, { ...facts, won: true });
  return news && (news.broke || news.sold) ? news : null;
};

// --- the stranger -------------------------------------------------------------

/** He stands beside the gate from the day the Bandit King is beaten until he is rid of it… */
export const strangerWaits = ({ sold, broken }: SealSave): boolean => sold && !broken.includes(NINTH);
/** …and does business when his is the last. */
export const strangerDeals = (seals: SealSave): boolean => strangerWaits(seals) && seals.broken.length === DUNGEON_IDS.length - 1;

export const STRANGER_GOLD = 15000;
/** A good piece: Epic with all of its stars, or Legendary; and nobody is wearing it. */
export const isGoodPiece = (key: ItemKey): boolean => {
  const p = parseItemKey(key);
  if (!p) return false;
  const rank = ITEM_QUALITIES.indexOf(p.quality) - ITEM_QUALITIES.indexOf("epic");
  return rank > 0 || (rank === 0 && p.star === MAX_STARS);
};
interface Purse extends SealSlice {
  gold: number;
  items: Record<string, number>;
  loadouts: ItemLoadouts;
}
export const goodPieces = (save: Pick<Purse, "items" | "loadouts">): ItemKey[] =>
  Object.keys(save.items).filter((key) => isGoodPiece(key) && availableCount(save.items, save.loadouts, key) > 0);

/** He fights the one with the lamp: the hero has to stand first. */
export const strangerFights = (seals: SealSave, deck: readonly string[]): boolean => strangerDeals(seals) && deck[0] === seals.hero;
/** Refused: the next time he remembers. */
export const refuseStranger = <S extends Pick<SealSlice, "seals">>(save: S): S =>
  strangerDeals(save.seals) && !save.seals.fought ? { ...save, seals: { ...save.seals, fought: true } } : save;

/** The ninth seal, bought: for gold, or for `piece`. */
export function payStranger<S extends Purse>(save: S, piece: ItemKey | null): S {
  const { seals } = save;
  if (!seals.hero || !strangerDeals(seals)) return save;
  if (piece ? !goodPieces(save).includes(piece) : save.gold < STRANGER_GOLD) return save;
  const items = { ...save.items };
  if (piece && --items[piece] <= 0) delete items[piece];
  return risen({
    ...save, items, gold: piece ? save.gold : save.gold - STRANGER_GOLD,
    seals: { ...seals, broken: [...seals.broken, NINTH], ninth: "paid" },
  });
}

// --- the book -----------------------------------------------------------------

export const allBroken = ({ broken }: Pick<SealSave, "broken">): boolean => broken.length === DUNGEON_IDS.length;
const JAILERS_AT = 3;
/** The chapters written so far. */
export function chaptersOf(save: Pick<SealSlice, "seals" | "dungeons">): ChapterId[] {
  const { seals } = save;
  if (!knocking(save) && !seals.hero) return [];
  const n = seals.broken.length;
  const steps: [ChapterId, boolean][] = [
    ["names", true],
    ["knock", true],
    ["jailers", n >= JAILERS_AT],
    ["stranger", seals.sold],
    ["guards", n >= DUNGEON_IDS.length - 1],
    ["rift", n === DUNGEON_IDS.length],
    ["throne", seals.kingFell],
    ["hero", seals.kingFell],
  ];
  return steps.filter(([, there]) => there).map(([id]) => id);
}
/** What has come into it since it was last read: chapters, and locks that have yet to open. */
export const newsIn = (save: Pick<SealSlice, "seals" | "dungeons">): string[] =>
  [...chaptersOf(save), ...save.seals.broken].filter((id) => !save.seals.read.includes(id));
/** It wants to be opened: for the news in it, or for the question who goes. */
export const bookCalls = (save: Pick<SealSlice, "seals" | "dungeons">): boolean => newsIn(save).length > 0 || (!save.seals.hero && knocking(save));
export const readBook = <S extends Pick<SealSlice, "seals" | "dungeons">>(save: S): S => {
  const news = newsIn(save);
  return news.length ? { ...save, seals: { ...save.seals, read: [...save.seals.read, ...news] } } : save;
};

// --- out of a save --------------------------------------------------------------

export function sanitizeSeals(raw: unknown): SealSave {
  const s = (raw && typeof raw === "object" ? raw : {}) as Partial<Record<keyof SealSave, unknown>>;
  const hero = typeof s.hero === "string" && heroIsReady(s.hero) ? s.hero : null;
  const read = listOf(s.read, [...Object.keys(CHAPTERS), ...DUNGEON_IDS]);
  if (!hero) return { ...freshSeals(), read: read.filter((id) => id in CHAPTERS) };
  const broken = listOf(s.broken, DUNGEON_IDS);
  const whole = broken.length === DUNGEON_IDS.length;
  const has9 = broken.includes(NINTH);
  // (The ninth is only ever come by last.)
  return {
    hero,
    broken: has9 && !whole ? broken.filter((id) => id !== NINTH) : broken,
    sold: s.sold === true || whole,
    ninth: whole ? (s.ninth === "won" ? "won" : "paid") : null,
    fought: s.fought === true,
    kingFell: whole && s.kingFell === true,
    read,
  };
}
const listOf = (raw: unknown, known: readonly string[]): string[] => (Array.isArray(raw) ? [...new Set(raw.filter((id): id is string => known.includes(id as string)))] : []);
