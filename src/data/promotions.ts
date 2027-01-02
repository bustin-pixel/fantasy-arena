// ============================================================================
// What a unit is at each quality (docs/unit-promotions-plan.md). All but the ten born
// Legendaries start Uncommon, with the one ability in their row of data/units; every step
// up, to Rare, Epic and Legendary, brings one more move, and no more health or damage. A
// unit keeps the moves of the steps below it. Epic and Legendary bring another look as well.
//
// Built so far: Rare for all nineteen, everything for whoever has an Epic and a Legendary row below. What the way up takes:
// meta/promotion. Every quality can be tried out in the dev panel (state/trial).
// ============================================================================
import { CALLED_DEMONS, UNITS } from "@/data/units";
import type { AbilityId, Quality, Unit } from "@/types";

/** Whom of a warband has been promoted, and how far. */
export type Qualities = Readonly<Record<string, Quality>>;

export interface Step {
  move: AbilityId;
  /** A second one that comes with it. */
  also?: AbilityId;
  /** Whose strips it is drawn from now on (public/sprites/pixel/manifest.json), if not its own. */
  body?: string;
  /** Whose strips come along with it: his falcon, the demons he may call. */
  brings?: string | readonly string[];
  /** The move is there and the look is not: whoever is of that quality has it, but nobody
   *  can go up to it yet. */
  soon?: true;
}
export const PROMOTIONS: Readonly<Record<string, Partial<Record<Quality, Step>>>> = {
  knight: {
    rare: { move: "steadfast" },
    epic: { move: "intercept", body: "knight_epic" },
    legendary: { move: "oathkeeper", body: "knight_legendary" },
  },
  healer: { rare: { move: "shared_mend" }, epic: { move: "mercy", body: "healer_epic" }, legendary: { move: "miracle", body: "healer_legendary" } },
  archer: { rare: { move: "pinning_arrow" }, epic: { move: "steady_aim", body: "archer_epic" }, legendary: { move: "falcon", body: "archer_legendary", brings: "falcon" } },
  mage: { rare: { move: "visage_ranger" }, epic: { move: "visage_knight", body: "mage_epic" }, legendary: { move: "visage_cleric", body: "mage_legendary" } },
  ranger: { rare: { move: "no_arrow_wasted" }, epic: { move: "full_quiver", body: "ranger_epic" }, legendary: { move: "ricochet", body: "ranger_legendary" } },
  warrior: { rare: { move: "fighting_spirit" }, epic: { move: "bladestorm", body: "warrior_epic" }, legendary: { move: "maelstrom", body: "warrior_legendary" } },
  warlock: { rare: { move: "soul_link" }, epic: { move: "dark_pact", body: "warlock_epic" }, legendary: { move: "rift_call", body: "warlock_legendary", brings: Object.values(CALLED_DEMONS) } },
  ogre: { rare: { move: "second_wind", body: "ogre_rare" }, epic: { move: "wide_swing", body: "ogre_epic" }, legendary: { move: "ground_breaker", body: "ogre_legendary" } },
  orc: { rare: { move: "lifesteal" }, epic: { move: "thick_skin", also: "execute", body: "orc_epic" }, legendary: { move: "war_cry", body: "orc_legendary" } },
  fire_mage: { rare: { move: "kindling" }, epic: { move: "blast", body: "fire_mage_epic" }, legendary: { move: "out_of_ashes", body: "fire_mage_legendary" } },
  ice_mage: { rare: { move: "frostbite" }, epic: { move: "ice_shield", body: "ice_mage_epic" }, legendary: { move: "blizzard", body: "ice_mage_legendary" } },
  electric_mage: { rare: { move: "paralyze" }, epic: { move: "bouncing_bolt", body: "electric_mage_epic" }, legendary: { move: "thundercloud", body: "electric_mage_legendary" } },
  arcane_mage: { rare: { move: "blink" }, epic: { move: "rising_power", body: "arcane_mage_epic" }, legendary: { move: "time_warp", body: "arcane_mage_legendary" } },
  assassin: { rare: { move: "vanish" }, epic: { move: "back_to_dark", body: "assassin_epic" }, legendary: { move: "death_blow", body: "assassin_legendary" } },
  rogue: { rare: { move: "quick_hands" }, epic: { move: "deep_poison", body: "rogue_epic" }, legendary: { move: "toxic_cloud", body: "rogue_legendary" } },
  trickster: { rare: { move: "cloak" }, epic: { move: "decoy", body: "trickster_epic", brings: "shadow_demon" }, legendary: { move: "shadow_clones", body: "trickster_legendary" } },
  berserker: { rare: { move: "cleave" }, epic: { move: "last_stand", body: "berserker_epic" }, legendary: { move: "undying_rage", body: "berserker_legendary" } },
  holy_knight: { rare: { move: "bulwark_of_faith" }, epic: { move: "cleansing", body: "holy_knight_epic" }, legendary: { move: "holy_ground", body: "holy_knight_legendary" } },
  priest: { rare: { move: "renew" }, epic: { move: "prayer_shield", body: "priest_epic" }, legendary: { move: "great_hymn", body: "priest_legendary" } },
};
export const STEPS: readonly Quality[] = ["rare", "epic", "legendary"];

const taken = (defId: string, to: Quality | null | undefined): Step[] =>
  to ? STEPS.slice(0, STEPS.indexOf(to) + 1).flatMap((q) => PROMOTIONS[defId]?.[q] ?? []) : [];

const both = (s: Step): AbilityId[] => (s.also ? [s.move, s.also] : [s.move]);
/** The moves it has on top of the one it started with, the first first. */
export const movesOf = (defId: string, to: Quality | null | undefined): AbilityId[] => taken(defId, to).flatMap(both);
/** Those that the very step to `to` brings. */
export const newMovesOf = (defId: string, to: Quality): AbilityId[] => [PROMOTIONS[defId]?.[to] ?? []].flat().flatMap(both);
/** Whose strips it is on at that quality. */
export const lookOf = (defId: string, to: Quality | null | undefined): string =>
  taken(defId, to).reduce((body, s) => s.body ?? body, defId);
/** …and whose else have to be there for it. */
export const broughtBy = (defId: string, to: Quality | null | undefined): string[] => taken(defId, to).flatMap((s) => s.brings ?? []);
/** It can go up to that one: the move is there, and the look. */
export const stepOpen = (defId: string, to: Quality): boolean => !!PROMOTIONS[defId]?.[to] && !PROMOTIONS[defId][to]!.soon;

type Fighter = Pick<Unit, "defId" | "raised">;
/** It has come at least that far. */
export const raisedTo = (unit: Fighter, q: Quality): boolean => !!unit.raised && STEPS.indexOf(unit.raised.to) >= STEPS.indexOf(q);
/** It has learned that move on its way up. Never true of a monster that shares its kit. */
export const learned = (unit: Fighter, move: AbilityId): boolean =>
  !!unit.raised && STEPS.some((q) => newMovesOf(unit.defId, q).includes(move) && raisedTo(unit, q));
/** …and for a move that monsters with the same kit have had all along. */
export const knows = (unit: Fighter, move: AbilityId): boolean => !PROMOTIONS[unit.defId] || learned(unit, move);

/** Everybody's other looks: nobody waits for them who has none of them. */
export const RAISED_BODIES: ReadonlySet<string> = new Set(Object.values(PROMOTIONS).flatMap((p) => Object.values(p).flatMap((s) => [s.body ?? [], s.brings ?? []].flat())));

/** In the arena only the first of a warband keeps what it was promoted to; the others
 *  fight, and look, as they started (the user, 2026-12-28). */
export const arenaQualities = (deck: readonly string[], all: Qualities): Qualities =>
  all[deck[0]] ? { [deck[0]]: all[deck[0]] } : {};
/** …and so does the first of the other side: it comes at the quality of yours, or as near to
 *  it as there is one of it. */
export function mirrorQualities(deck: readonly string[], foes: readonly string[], all: Qualities): Qualities {
  const yours = all[deck[0]];
  const its = yours && STEPS.slice(0, STEPS.indexOf(yours) + 1).filter((q) => stepOpen(foes[0], q)).pop();
  return its ? { [foes[0]]: its } : {};
}

/** Any number of a band may be Legendary, born so or raised (the user, 2026-12-31). If anybody in it
 *  is, the plain monsters of a dungeon have a tenth more life and strike a tenth harder: once, however
 *  many there are. Not its boss, its rare or the mimic, and the player is never told (the user,
 *  2027-01-01). */
const LEGEND_PRESS = 1.1;
export const pressOf = (deck: readonly string[], all: Qualities): number =>
  deck.some((id) => (all[id] ?? UNITS[id]?.rarity) === "legendary") ? LEGEND_PRESS : 1;
