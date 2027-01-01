// ============================================================================
// The looks that were drawn for a promoted unit and are not the one it wears. They are kept
// to be worn as skins one day (docs/_archive/skins; the user, 2026-12-30), and nobody can
// wear one yet: there is no skin system. What a Legendary unit can do already is earn them
// (the user, 2027-01-01: "new milestones for units that already are legendary for future
// skin unlocks from the unused legendary upgrades"). Each has one milestone of its own: one
// of the unit's three, counted on past what made it Legendary.
// ============================================================================

import { milestonesTo, type DeedId } from "./milestones";

export interface SpareLook {
  /** Its folder in the archive, under the unit's. */
  id: string;
  name: string;
}
const look = (id: string, name: string): SpareLook => ({ id, name });

/** Every look that has a Legendary form, by unit, in the order they were drawn and under the
 *  names they were drawn under. (The ten
 *  who are born Legendary have none: nothing else was ever drawn for them. Nor has the Holy
 *  Knight's Vigil with a bare helmet, which was only ever an Epic.) */
export const SPARE_LOOKS: Readonly<Record<string, readonly SpareLook[]>> = {
  knight: [look("banneret", "The Banneret"), look("champion", "The Champion")],
  healer: [look("shrine-bearer", "The Shrine Bearer"), look("war-priest", "The War Priest"), look("war-priest-cloaked", "The War Priest, cloaked")],
  archer: [look("green-and-bronze", "Green and bronze"), look("green-and-black", "Green and black")],
  mage: [look("veiled", "The Veiled"), look("shepherd", "The Shepherd")],
  warlock: [look("wingcloak", "The Wingcloak"), look("gatekeeper", "The Gatekeeper")],
  warrior: [
    look("stormblade", "The Stormblade"), look("wolf", "The Wolf"), look("hundred-blades", "The Hundred Blades"), look("gladiator", "The Gladiator"),
    look("blademaster", "The Blademaster"), look("dragonslayer", "The Dragonslayer"), look("warbringer", "The Warbringer"),
    look("executioner-barbed-sword", "The Executioner, barbed sword"),
  ],
  orc: [look("iron-warlord-in-green", "The Iron Warlord in green"), look("tusk-lord", "The Tusk Lord"), look("skull-taker", "The Skull Taker")],
  ranger: [look("stag-lord", "The Stag Lord"), look("raven", "The Raven"), look("wyrm-hunter", "The Wyrm Hunter")],
  berserker: [look("unkillable", "The Unkillable")],
  ogre: [look("siege-breaker", "The Siege Breaker")],
  electric_mage: [look("stormcaller", "The Stormcaller"), look("conductor", "The Conductor"), look("thunderlord", "The Thunderlord")],
  fire_mage: [look("phoenix", "The Phoenix"), look("furnace", "The Furnace")],
  ice_mage: [look("glacier", "The Glacier"), look("blizzard", "The Blizzard")],
  arcane_mage: [look("timekeeper", "The Timekeeper"), look("runelord", "The Runelord")],
  assassin: [look("reaper", "The Reaper"), look("oni", "The Oni")],
  priest: [look("radiant", "The Radiant"), look("bellringer", "The Bellringer")],
  trickster: [look("thousand-faces", "The Thousand Faces"), look("illusionist", "The Illusionist"), look("crown-thief", "The Crown Thief"), look("broken-mirror", "The Broken Mirror")],
  holy_knight: [look("sunbringer", "The Sunbringer"), look("paladin", "The Paladin"), look("vigil-with-candles", "The Vigil with Candles")],
  rogue: [look("plague-doctor", "The Plague Doctor"), look("viper", "The Viper"), look("corsair", "The Corsair"), look("black-fang", "The Black Fang")],
};

/** How much further each look is than the one before it, as a share of what Legendary took.
 *  That was measured at about 60 hours in the warband (data/milestones), so a quarter is
 *  about 15 more: the first look some 15 hours past the Legendary numbers, the second 30. */
export const LOOK_STEP = 0.25;
/** As the milestones are written: 12,500, not 12,480. Past a million to the tenth of one, which
 *  is all its page shows ("2.3M"). */
const tidy = (n: number): number => {
  const step = n >= 1e6 ? 1e5 : Math.max(1, 5 * 10 ** (Math.floor(Math.log10(n)) - 2));
  return Math.round(n / step) * step;
};

export interface LookMilestone extends SpareLook {
  deed: DeedId;
  /** On its page, over the bar. */
  says: string;
  need: number;
}
/** What each of a unit's spare looks takes: its three Legendary milestones in turn, each
 *  look a step further than the last. Nothing for a unit with no spare look. */
export function lookMilestones(defId: string): LookMilestone[] {
  const three = milestonesTo(defId, "legendary");
  if (!three.length) return [];
  return (SPARE_LOOKS[defId] ?? []).map((l, i) => {
    const { deed, says, need } = three[i % three.length];
    return { ...l, deed, says, need: tidy(need * (1 + LOOK_STEP * (i + 1))) };
  });
}
