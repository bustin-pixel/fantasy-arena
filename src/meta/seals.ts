// ============================================================================
// The Nine Seals: the quest that makes one of the first four a Legendary
// (docs/road-to-legendary-plan.md). It is there once on every difficulty, each time with
// another of the four (the user, 2026-12-31): a round.
//   • Under the first boss there ever was lies a broken seal. The player takes it home without
//     knowing what it is; the Archivist does, and tells the story of the King (keep/KeepSeal).
//     Then somebody has to carry the lamp down, and what was left in that seal makes them Rare
//     on the spot; that all nine make them Legendary is said there, and not before. Bosses of this round that are dead by
//     then have lost their seals already; every other dungeon won on this difficulty with
//     that hero in the warband, in any place, breaks the one under its boss.
//   • The ninth has been sold: a stranger beside the gate has it, and he wants a fortune for
//     it, or a fight. All nine broken, what was in them makes the hero a Legendary there and
//     then, and the mountain over the cathedral opens on this difficulty (data/rift). He leaves
//     a chest behind with what he took from every warband that came for that seal: the player
//     takes any one piece of gear, Legendary (the user, 2027-01-01; before that the Archivist gave it).
//   • The last boss dead, the next difficulty stands open everywhere (state/persistence
//     tierOpen), and once the Archivist has heard of it the next round begins.
// Pure; the state binds it.
// ============================================================================

import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { ITEM_LINES, makeItemKey } from "@/data/items";
import { stepOpen, type Qualities } from "@/data/promotions";
import { UNITS } from "@/data/units";
import { RIFT } from "@/data/rift";
import { CHAPTERS, NINTH, TALE, type ChapterId } from "@/data/sealStory";
import { nextTier, TIER_IDS, type TierId } from "@/data/tiers";
import { YARD } from "@/data/yard";
import { STARTER_UNIT_IDS } from "./economy";

export { NINTH };

export interface SealSave {
  /** The difficulty it is at: one round of the quest on each. (Save v30.) */
  round: TierId;
  /** Who carries the lamp: chosen once a round, for good. */
  hero: string | null;
  /** The dungeons whose seal is broken, in the order they broke. */
  broken: string[];
  /** The Bandit King has been beaten for his, and had none. */
  sold: boolean;
  /** How the ninth was come by. */
  ninth: "paid" | "won" | null;
  /** He has been refused, and fought, and is still there. */
  fought: boolean;
  /** The last boss is dead on this difficulty. */
  kingFell: boolean;
  /** …and the Archivist has had the last word. (Only ever so after the last round: in the others
   *  the next one begins with it.) */
  done: boolean;
  /** Pieces taken out of the stranger's chest, one a round: so none is lost, however late. */
  taken: number;
  /** What the player has seen in the black book: chapters, and seals (by their dungeon) whose
   *  lock has sprung open. */
  read: string[];
  /** Who carried the lamp in the rounds before this one. */
  before: string[];
}
export const freshSeals = (): SealSave => ({ round: "normal", hero: null, broken: [], sold: false, ninth: null, fought: false, kingFell: false, done: false, taken: 0, read: [], before: [] });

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

/** Whether the boss of a dungeon (or of the rift) has been beaten on a difficulty. */
export const wonOn = (dungeons: SealSlice["dungeons"], id: string, tier: TierId): boolean =>
  tier === "normal" ? (dungeons[id]?.highestClearedFloor ?? 0) >= getDungeon(id).floors : dungeons[id]?.clearedTiers?.[tier] === true;

/** Something knocks as soon as the first boss is dead; on Hard and Elite from the start. */
export const knocking = ({ seals, dungeons }: Pick<SealSlice, "seals" | "dungeons">): boolean =>
  seals.round !== "normal" || DUNGEON_IDS.some((id) => wonOn(dungeons, id, "normal"));
/** Any of the first four who is not a Legendary yet; and if all of them are, whoever has not
 *  carried it. (So there is always somebody to go.) */
export function canCarry(save: SealSlice, id: string): boolean {
  const { seals, unlockedUnits, unitQuality } = save;
  if (seals.hero || !knocking(save)) return false;
  const able = HEROES.filter((h) => heroIsReady(h) && unlockedUnits.includes(h) && !seals.before.includes(h));
  const plain = able.filter((h) => unitQuality[h] !== "legendary");
  return (plain.length ? plain : able).includes(id);
}

/** The bosses who are dead already on the difficulty of this round have no seals left. */
const openedBy = (seals: SealSave, dungeons: SealSlice["dungeons"]): SealSave => ({
  ...seals,
  broken: DUNGEON_IDS.filter((id) => seals.broken.includes(id) || (id !== NINTH && wonOn(dungeons, id, seals.round))),
  sold: seals.sold || wonOn(dungeons, NINTH, seals.round),
});
/** The lamp is given. */
export function chooseHero<S extends SealSlice>(save: S, id: string): S {
  if (!canCarry(save, id)) return save;
  return sparked({ ...save, seals: openedBy({ ...save.seals, hero: id }, save.dungeons) });
}
/** What was in the first broken seal goes into whoever carries the lamp: Uncommon no longer. */
export function sparked<S extends Pick<SealSlice, "seals" | "unitQuality">>(save: S): S {
  const { hero, broken } = save.seals;
  const plain = hero && broken.length > 0 && !save.unitQuality[hero] && UNITS[hero]?.rarity === "uncommon";
  return plain ? { ...save, unitQuality: { ...save.unitQuality, [hero]: "rare" } } : save;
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
  /** Whoever carries the lamp; nobody yet, where the first of them is found. */
  hero: string | null;
  /** It is the first one: it lay under the first boss to fall, and nobody knows what it is. */
  found: boolean;
  /** This dungeon's seal broke. */
  broke: string | null;
  /** There was none: he had sold it. */
  sold: boolean;
  /** The last boss is dead: the round is won. */
  king: boolean;
  /** That was the last of the nine: the hero is Legendary. */
  risen: boolean;
  next: SealSave;
}
/** `save` as it was before the battle. Null: nothing came of it. */
export function sealNews(save: Pick<SealSlice, "seals" | "dungeons">, { dungeonId, tier = "normal", boss, won, deck }: SealFacts): SealNews | null {
  const { seals } = save;
  const { hero } = seals;
  if (!won || !boss || tier !== seals.round) return null;
  const one = DUNGEON_IDS.includes(dungeonId);
  if (!hero) return one && dungeonId !== NINTH && !knocking(save) ? { hero, found: true, broke: dungeonId, sold: false, king: false, risen: false, next: seals } : null;
  // (In any place: the user, 2027-01-01.)
  const down = deck.includes(hero);
  const ninth = down && dungeonId === YARD.id && strangerDeals(seals);
  const broke = ninth ? NINTH : down && one && dungeonId !== NINTH && !seals.broken.includes(dungeonId) ? dungeonId : null;
  const sold = down && dungeonId === NINTH && !seals.sold;
  // (Whoever went down there: with him dead the next difficulty is open, and so the
  // round has to be over.)
  const king = dungeonId === RIFT.id && allBroken(seals) && !seals.kingFell;
  if (!broke && !sold && !king) return null;
  const broken = broke ? [...seals.broken, broke] : seals.broken;
  return {
    hero, found: false, broke, sold, king,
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
export const foldSeals = <S extends Pick<SealSlice, "seals" | "unitQuality">>(save: S, news: SealNews | null): S => (news ? risen(sparked({ ...save, seals: news.next })) : save);
/** With all nine broken whoever carries the lamp is Legendary, whatever it was. */
export function risen<S extends Pick<SealSlice, "seals" | "unitQuality">>(save: S): S {
  const { hero } = save.seals;
  return hero && allBroken(save.seals) && save.unitQuality[hero] !== "legendary" ? { ...save, unitQuality: { ...save.unitQuality, [hero]: "legendary" } } : save;
}

/** Whether the boss of this room has a seal under him that this band would break: he has
 *  something to say about it. */
export const sealAtStake = (save: Pick<SealSlice, "seals" | "dungeons">, facts: Omit<SealFacts, "won">): SealNews | null => {
  const news = sealNews(save, { ...facts, won: true });
  return news && (news.broke || news.sold) ? news : null;
};

// --- the stranger -------------------------------------------------------------

/** He stands beside the gate from the day the Bandit King is beaten until he is rid of it… */
export const strangerWaits = ({ sold, broken }: SealSave): boolean => sold && !broken.includes(NINTH);
/** …and does business when his is the last. */
export const strangerDeals = (seals: SealSave): boolean => strangerWaits(seals) && seals.broken.length === DUNGEON_IDS.length - 1;

/** What he wants for it, in every round: next to nobody will ever have it, so he has to be
 *  fought (the user, 2026-12-31). */
export const STRANGER_PRICE = 1_000_000;

/** He fights the one with the lamp: the hero has to be in the warband. */
export const strangerFights = (seals: SealSave, deck: readonly string[]): boolean => strangerDeals(seals) && !!seals.hero && deck.includes(seals.hero);
/** Refused: the next time he remembers. */
export const refuseStranger = <S extends Pick<SealSlice, "seals">>(save: S): S =>
  strangerDeals(save.seals) && !save.seals.fought ? { ...save, seals: { ...save.seals, fought: true } } : save;

/** The ninth seal, bought after all. */
export function payStranger<S extends SealSlice & { gold: number }>(save: S): S {
  const { seals } = save;
  if (!seals.hero || !strangerDeals(seals) || save.gold < STRANGER_PRICE) return save;
  return risen({
    ...save, gold: save.gold - STRANGER_PRICE,
    seals: { ...seals, broken: [...seals.broken, NINTH], ninth: "paid" },
  });
}

/** His chest is the player's: he is dead, or paid and gone. */
export const lootOwed = ({ broken, before, taken }: SealSave): boolean => before.length + (broken.includes(NINTH) ? 1 : 0) > taken;
/** One piece out of it: any line there is, Legendary, one star. */
export function takeLoot<S extends Pick<SealSlice, "seals"> & { items: Record<string, number> }>(save: S, lineId: string): S {
  const { seals } = save;
  if (!lootOwed(seals) || !(lineId in ITEM_LINES)) return save;
  const key = makeItemKey(lineId, "legendary", 1);
  return { ...save, items: { ...save.items, [key]: (save.items[key] ?? 0) + 1 }, seals: { ...seals, taken: seals.taken + 1 } };
}

// --- the round is over ----------------------------------------------------------

/** The player has beaten the last boss, and the Archivist has not heard of it yet. */
export const roundOver = ({ kingFell, done }: SealSave): boolean => kingFell && !done;
/** …and has read the end of the story. */
export const lastWordWaits = (save: Pick<SealSlice, "seals" | "dungeons">): boolean => roundOver(save.seals) && newsIn(save).length === 0;
/** He has had his last word: the next round begins, if there is one. */
export function endRound<S extends Pick<SealSlice, "seals">>(save: S): S {
  const { seals } = save;
  if (!roundOver(seals) || !seals.hero) return save;
  const on = nextTier(seals.round);
  return { ...save, seals: on ? { ...freshSeals(), round: on, before: [...seals.before, seals.hero], taken: seals.taken } : { ...seals, done: true } };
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
    ...TALE.map((id): [ChapterId, boolean] => [id, seals.round === "normal"]),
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
/** The first seal is on the way to his desk, and he has not told the story yet. */
export const taleOwed = ({ seals, dungeons }: Pick<SealSlice, "seals" | "dungeons">): boolean =>
  seals.round === "normal" && !seals.hero && knocking({ seals, dungeons }) && !seals.read.includes(TALE[0]);
/** The story has been heard, and nobody has taken the lamp yet. */
export const lampWaits = ({ seals, dungeons }: Pick<SealSlice, "seals" | "dungeons">): boolean =>
  !seals.hero && knocking({ seals, dungeons }) && !taleOwed({ seals, dungeons });
/** The dungeon the next seal is to be had in, the Bandit King's last of all. Null: nobody
 *  carries the lamp, or what is left to do is not in a dungeon (the stranger has it). */
export function nextSeal(seals: SealSave): string | null {
  const { hero, broken } = seals;
  if (!hero || strangerDeals(seals) || broken.includes(NINTH)) return null;
  return DUNGEON_IDS.find((id) => id !== NINTH && !broken.includes(id)) ?? NINTH;
}
/** The Archivist wants the player: there is something in the book, or he wants to hear how it ended. */
export const deskCalls = (save: Pick<SealSlice, "seals" | "dungeons">): boolean => bookCalls(save) || roundOver(save.seals);
export const readBook = <S extends Pick<SealSlice, "seals" | "dungeons">>(save: S): S => {
  const news = newsIn(save);
  return news.length ? { ...save, seals: { ...save.seals, read: [...save.seals.read, ...news] } } : save;
};

// --- out of a save --------------------------------------------------------------

export function sanitizeSeals(raw: unknown): SealSave {
  const s = (raw && typeof raw === "object" ? raw : {}) as Partial<Record<keyof SealSave, unknown>>;
  const old = s as { given?: unknown };
  const round = TIER_IDS.find((t) => t === s.round) ?? "normal";
  const before = listOf(s.before, HEROES).slice(0, TIER_IDS.indexOf(round));
  const hero = typeof s.hero === "string" && heroIsReady(s.hero) && !before.includes(s.hero) ? s.hero : null;
  const read = listOf(s.read, [...Object.keys(CHAPTERS), ...DUNGEON_IDS]);
  // (Until 2027-01-01 the Archivist gave the piece away as a round ended, and `given` was the last of them.)
  const most = before.length + (hero && listOf(s.broken, DUNGEON_IDS).length === DUNGEON_IDS.length ? 1 : 0);
  const taken = typeof s.taken === "number" && Number.isInteger(s.taken) ? Math.max(0, Math.min(most, s.taken)) : before.length + (hero && old.given === true ? 1 : 0);
  if (!hero) return { ...freshSeals(), round, before, taken, read: read.filter((id) => id in CHAPTERS) };
  const broken = listOf(s.broken, DUNGEON_IDS);
  const whole = broken.length === DUNGEON_IDS.length;
  const has9 = broken.includes(NINTH);
  // (The ninth is only ever come by last.)
  return {
    round,
    hero,
    broken: has9 && !whole ? broken.filter((id) => id !== NINTH) : broken,
    sold: s.sold === true || whole,
    ninth: whole ? (s.ninth === "won" ? "won" : "paid") : null,
    fought: s.fought === true,
    kingFell: whole && s.kingFell === true,
    done: whole && s.kingFell === true && (s.done === true || old.given === true) && !nextTier(round),
    taken,
    read,
    before,
  };
}
/** Until v30 the quest was there once, and on Elite. Now that is its first round: whoever
 *  carried the lamp carries it there, and what has been beaten on Normal counts. */
export const intoRounds = (old: SealSave, dungeons: SealSlice["dungeons"]): SealSave => (old.hero ? openedBy(old, dungeons) : old);
const listOf = (raw: unknown, known: readonly string[]): string[] => (Array.isArray(raw) ? [...new Set(raw.filter((id): id is string => known.includes(id as string)))] : []);
