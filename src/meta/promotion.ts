// ============================================================================
// How a unit goes up a quality (docs/road-to-legendary-plan.md; what it then is and
// does: data/promotions). It takes three deeds of its own (data/milestones), counted over
// everything it has ever fought, and gold; for Legendary one of the Fallen King's Demon
// Hearts as well. It never fails, and no deed is ever used up. Whoever carries the lamp
// needs none of that for Legendary: the ninth seal makes it one, on the spot (meta/seals).
// Pure: the state binds it.
// ============================================================================

import { DUNGEON_IDS } from "@/data/dungeons";
import { lookMilestones } from "@/data/looks";
import { DEED_IDS, GOLD_TO, HEART_PIECES, HEARTS_TO, milestonesTo } from "@/data/milestones";
import { PROMOTIONS, stepOpen, type Qualities } from "@/data/promotions";
import type { TierId } from "@/data/tiers";
import { DECKABLE_UNIT_IDS, UNITS } from "@/data/units";
import type { DeedId, Deeds, Quality, Rarity } from "@/types";
import type { SealSave } from "./seals";

/** Demon Hearts. */
export interface HeartSave {
  /** Whole ones, not used yet. */
  held: number;
  /** Pieces of the next. (Save v30.) */
  pieces: number;
  /** How often the Fallen King has been beaten on Elite: he comes back stronger by it. */
  won: number;
}
/** What he leaves behind, put to what is there. */
export function addPieces(hearts: HeartSave, n: number, tier: TierId): HeartSave {
  const all = hearts.pieces + n;
  return { held: hearts.held + Math.floor(all / HEART_PIECES), pieces: all % HEART_PIECES, won: hearts.won + (tier === "elite" ? 1 : 0) };
}
/** The part of the save that decides it. */
export interface PromotionSlice {
  gold: number;
  unlockedUnits: readonly string[];
  /** Unit → what it has done in all its battles. */
  deeds: Record<string, Deeds>;
  hearts: HeartSave;
  unitQuality: Qualities;
  seals: SealSave;
}

const RANKS: readonly Rarity[] = ["uncommon", "rare", "epic", "legendary"];
const bornAs = (defId: string): Rarity => UNITS[defId]?.rarity ?? "legendary";
export const qualityOf = (all: Qualities, defId: string): Rarity => all[defId] ?? bornAs(defId);

export interface RoadDeed {
  deed: DeedId;
  says: string;
  have: number;
  need: number;
}
/** How far a unit is on the way to its next quality. */
export interface Road {
  to: Quality;
  /** Its three milestones. None for whoever carries the lamp: */
  deeds: RoadDeed[];
  /** …that goes by the seals, every dungeon and whether its own is broken, and pays nothing. */
  seals?: { id: string; broken: boolean }[];
  /** On which difficulty. */
  round?: TierId;
  /** The Bandit King has been asked for the ninth: he has sold it. */
  sold?: boolean;
  gold: number;
  /** Demon Hearts, where it takes one. */
  hearts?: { have: number; need: number; pieces: number };
  /** What it turns into is in the game. */
  open: boolean;
  /** The seals could do it too, if the lamp were given to it: nobody carries it yet. */
  lamp?: boolean;
  /** It carries the lamp, and so many seals are broken: all nine make it Legendary from any quality. */
  carries?: number;
  /** Everything is done but the paying. */
  earned: boolean;
  /** …and the gold and the heart are there. */
  ready: boolean;
}
/** Null: it is not owned, or a Legendary already. */
export function roadOf(save: PromotionSlice, defId: string): Road | null {
  if (!save.unlockedUnits.includes(defId)) return null;
  const to = RANKS[RANKS.indexOf(qualityOf(save.unitQuality, defId)) + 1] as Quality | undefined;
  if (!to) return null;
  const last = to === "legendary";
  const open = stepOpen(defId, to);
  const { hero, broken, sold, round } = save.seals;
  if (last && hero === defId)
    return { to, deeds: [], seals: DUNGEON_IDS.map((id) => ({ id, broken: broken.includes(id) })), round, sold, gold: 0, open, earned: false, ready: false };
  const deeds = milestonesTo(defId, to).map((m) => ({ ...m, have: save.deeds[defId]?.[m.deed] ?? 0 }));
  const [gold, hearts] = [GOLD_TO[to], HEARTS_TO[to]];
  const earned = open && deeds.every((d) => d.have >= d.need);
  return {
    to, deeds, gold, open, earned,
    ...(hearts > 0 && { hearts: { have: save.hearts.held, need: hearts, pieces: save.hearts.pieces } }),
    ...(last && open && !hero && { lamp: true }),
    ...(hero === defId && { carries: broken.length }),
    ready: earned && save.gold >= gold && save.hearts.held >= hearts,
  };
}
/** One of a Legendary's spare looks (data/looks), and how far the unit is towards it. */
export interface LookRoad extends RoadDeed {
  id: string;
  name: string;
  earned: boolean;
}
/** The looks a Legendary of the player's can still earn, and has. Nothing for anybody else, nor
 *  for one that has no spare look (whoever was born Legendary). Nothing is paid and nothing
 *  written down: a look is earned while its milestone is filled, and deeds only ever go up. So
 *  a number in data/looks must never be raised once players have earned by it. */
export function looksOf(save: PromotionSlice, defId: string): LookRoad[] {
  if (!save.unlockedUnits.includes(defId) || qualityOf(save.unitQuality, defId) !== "legendary") return [];
  return lookMilestones(defId).map((m) => {
    const have = save.deeds[defId]?.[m.deed] ?? 0;
    return { ...m, have, earned: have >= m.need };
  });
}

/** Whoever could be promoted this very moment. */
export const promotable = (save: PromotionSlice): string[] => Object.keys(PROMOTIONS).filter((id) => roadOf(save, id)?.ready);

/** Up it goes. The same save back when it is not ready. */
export function promoteFold<S extends PromotionSlice>(save: S, defId: string): S {
  const road = roadOf(save, defId);
  if (!road?.ready) return save;
  return {
    ...save,
    gold: save.gold - road.gold,
    hearts: { ...save.hearts, held: save.hearts.held - (road.hearts?.need ?? 0) },
    unitQuality: { ...save.unitQuality, [defId]: road.to },
  };
}

/** A battle's deeds on top of all the others. */
export function addDeeds(all: Record<string, Deeds>, fresh: Record<string, Deeds>): Record<string, Deeds> {
  const out = { ...all };
  for (const [id, deeds] of Object.entries(fresh)) {
    const own: Deeds = { ...out[id] };
    for (const [deed, n] of Object.entries(deeds) as [DeedId, number][]) own[deed] = (own[deed] ?? 0) + Math.floor(n);
    out[id] = own;
  }
  return out;
}
/** Which milestones a battle has filled, a Legendary's for its looks too: `save` as it was before it. */
export function filledBy(save: PromotionSlice, fresh: Record<string, Deeds>): { defId: string; says: string; need: number }[] {
  return Object.entries(fresh).flatMap(([defId, deeds]) =>
    [...(roadOf(save, defId)?.deeds ?? []), ...looksOf(save, defId)].flatMap(({ deed, says, have, need }) => (have < need && have + (deeds[deed] ?? 0) >= need ? [{ defId, says, need }] : [])));
}

// --- out of a save ----------------------------------------------------------

const DEEDS: ReadonlySet<string> = new Set(DEED_IDS);
const entries = (raw: unknown): [string, unknown][] => (raw && typeof raw === "object" ? Object.entries(raw).filter(([id]) => DECKABLE_UNIT_IDS.includes(id)) : []);
const whole = (n: unknown): number => (typeof n === "number" && Number.isFinite(n) && n >= 1 ? Math.floor(n) : 0);
export function sanitizeDeeds(raw: unknown): Record<string, Deeds> {
  return Object.fromEntries(entries(raw).flatMap(([id, own]) => {
    const kept = Object.entries(own && typeof own === "object" ? own : {}).flatMap(([deed, n]) => (DEEDS.has(deed) && whole(n) ? [[deed, whole(n)]] : []));
    return kept.length ? [[id, Object.fromEntries(kept)]] : [];
  }));
}
export function sanitizeHearts(raw: unknown): HeartSave {
  const h = (raw && typeof raw === "object" ? raw : {}) as Partial<Record<keyof HeartSave, unknown>>;
  return { won: whole(h.won), held: whole(h.held), pieces: whole(h.pieces) % HEART_PIECES };
}
/** Only what is above what everybody starts at. Epic also where that step is not in the game
 *  yet: twelve of them were born Epic once, and keep it (state/persistence). */
export function sanitizeQualities(raw: unknown): Qualities {
  return Object.fromEntries(entries(raw).flatMap(([id, q]) => (PROMOTIONS[id] && (q === "rare" || q === "epic" || (q === "legendary" && PROMOTIONS[id].legendary)) ? [[id, q]] : [])));
}
/** Those who were Epic before everybody started Uncommon (2026-12-30); the others were Rare. */
const WERE_EPIC: ReadonlySet<string> = new Set([
  "ogre", "orc", "fire_mage", "ice_mage", "electric_mage", "arcane_mage", "assassin", "rogue", "trickster", "berserker", "holy_knight", "priest",
]);
/** Whoever is owned already stays what it was (the user: "if a player already has them epic
 *  etc let them keep it"). What is unlocked from now on starts Uncommon. */
export const keptQualities = (owned: readonly string[], all: Qualities): Qualities => ({
  ...Object.fromEntries(owned.filter((id) => PROMOTIONS[id]).map((id) => [id, WERE_EPIC.has(id) ? ("epic" as const) : ("rare" as const)])),
  ...all,
});
