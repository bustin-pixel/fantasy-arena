// ============================================================================
// What a unit has to have done to go up a quality: three things of its own, counted over
// all its battles, won or lost (engine/Deeds writes them down, meta/promotion decides).
// The way to Epic and to Legendary is the same three, counted on, but for a deed that takes
// the move Rare brings: something else stands in for that one at first. Whoever carries the
// lamp needs none of them for Legendary: the nine seals make it one (meta/seals).
// ============================================================================

import type { Quality } from "@/types";
import type { TierId } from "./tiers";

/** Everything that is counted (engine/Deeds). */
export const DEED_IDS = [
  "wins", "flawless", "bosses", "kills", "helperKills", "helpers", "hits", "bolts", "blows", "dodges",
  "heals", "saves", "renews", "blessings", "stolen", "taunts", "leaps", "volleys", "poisons",
  "cleaves", "sheep", "slams", "secondWinds", "charges", "burns", "freezes", "shocks", "chains",
  "blinks", "ambushes", "vanishes", "kicks", "lastStands", "lastKills",
] as const;
export type DeedId = (typeof DEED_IDS)[number];

export interface Milestone {
  deed: DeedId;
  /** On its page, over the bar. */
  says: string;
  /** How many of them each step takes. Absent: that step does not ask for it. */
  rare?: number;
  epic?: number;
  legendary?: number;
}
/** So many pieces make a Demon Heart, and so many he leaves behind: on Elite a whole one. */
export const HEART_PIECES = 5;
export const PIECES_ON: Record<TierId, number> = { normal: 1, hard: 2, elite: HEART_PIECES };
const m = (deed: DeedId, says: string, rare: number, epic: number, legendary: number): Milestone => ({ deed, says, rare, epic, legendary });
/** For the first step only… */
const first = (deed: DeedId, says: string, rare: number): Milestone => ({ deed, says, rare });
/** …and what comes in its place once it can do it. */
const then = (deed: DeedId, says: string, epic: number, legendary: number): Milestone => ({ deed, says, epic, legendary });

/** Measured 2026-12-30: whole runs of nine dungeons on every difficulty with four different
 *  bands, 40 a stage for each unit, 7 rooms' worth of walking and chests in between. All
 *  three of a unit's come to about 15 hours in the warband for Epic, and about 60, which is
 *  when a unit reaches level 99, for Legendary. (A born Legendary has none.) Rare is meant to
 *  come easily (the user, 2026-12-31): about 45 minutes, some five runs, measured with green
 *  beginners' bands in the first five dungeons on Normal. */
export const MILESTONES: Readonly<Record<string, readonly Milestone[]>> = {
  knight: [m("taunts", "Foes taunted", 400, 13000, 58000), m("blows", "Blows taken", 1500, 40000, 175000), m("bosses", "Bosses beaten", 3, 70, 280)],
  healer: [m("heals", "Friends healed", 250, 4500, 19000), m("saves", "Lives saved", 20, 500, 2000), m("flawless", "Flawless wins", 6, 250, 900)],
  archer: [m("hits", "Arrows hit", 1500, 30000, 125000), m("leaps", "Leaps to safety", 35, 600, 2700), m("kills", "Foes killed", 130, 3000, 12500)],
  mage: [m("sheep", "Foes made sheep", 50, 1400, 6000), m("hits", "Bolts hit", 750, 16000, 65000), m("flawless", "Flawless wins", 6, 300, 1100)],
  ranger: [m("volleys", "Volleys on three", 60, 1000, 5000), m("kills", "Foes killed", 110, 3000, 11500), m("bosses", "Bosses beaten", 3, 60, 200)],
  warrior: [m("poisons", "Foes bleeding", 220, 5500, 24000), m("cleaves", "Spins on three", 45, 450, 2400), m("kills", "Foes killed", 60, 2000, 8000)],
  // (Half as many imps, and three quarters of their kills, since it calls one at a time, 2027-01-01.)
  warlock: [m("helpers", "Imps called", 150, 3000, 13500), m("helperKills", "Kills by its imps", 90, 1900, 8000), m("wins", "Battles won", 18, 500, 2000)],
  ogre: [m("slams", "Slams landed", 140, 5500, 22500), first("kills", "Foes killed", 50), then("secondWinds", "Second winds", 190, 1000), m("bosses", "Bosses beaten", 2, 65, 240)],
  orc: [m("charges", "Charges hit", 35, 1200, 4800), first("blows", "Blows taken", 850), then("stolen", "Life stolen", 175000, 1500000), m("kills", "Foes killed", 40, 1600, 6500)],
  fire_mage: [first("hits", "Shots hit", 450), then("burns", "Foes burned", 1700, 10000), m("bolts", "Fireballs hit", 320, 6500, 28000), m("kills", "Foes killed", 110, 3000, 11500)],
  ice_mage: [first("hits", "Shots hit", 500), then("freezes", "Foes frozen", 2000, 12000), m("bolts", "Frost bolts hit", 260, 5500, 24000), m("flawless", "Flawless wins", 7, 350, 1200)],
  electric_mage: [first("hits", "Shots hit", 420), then("shocks", "Foes shocked", 6000, 32000), m("chains", "Chains of five", 35, 900, 3600), m("kills", "Foes killed", 90, 2300, 9500)],
  arcane_mage: [m("bolts", "Missiles hit", 600, 12000, 53000), first("hits", "Shots hit", 1000), then("blinks", "Blinks to safety", 580, 3200), m("kills", "Foes killed", 110, 2600, 11000)],
  assassin: [m("ambushes", "Ambushes", 25, 600, 2300), m("dodges", "Blows dodged", 400, 10500, 45000), m("kills", "Foes killed", 130, 3300, 13000)],
  rogue: [m("poisons", "Foes poisoned", 180, 4500, 18000), m("dodges", "Blows dodged", 450, 12500, 50000), m("kills", "Foes killed", 100, 2500, 9500)],
  trickster: [m("wins", "Battles won", 8, 350, 1300), m("dodges", "Blows dodged", 425, 12000, 49000), m("kills", "Foes killed", 90, 2400, 9500)],
  berserker: [first("blows", "Blows taken", 750), then("cleaves", "Cleaves on three", 560, 4200), { deed: "wins", says: "Battles won", rare: 4, epic: 400 }, { deed: "lastKills", says: "Last Stand kills", legendary: 1400 }, m("kills", "Foes killed", 60, 3000, 12500)],
  holy_knight: [m("blessings", "Blessings", 500, 17000, 70000), m("blows", "Blows taken", 1400, 25000, 105000), m("flawless", "Flawless wins", 6, 400, 1500)],
  priest: [m("heals", "Friends healed", 400, 7500, 32000), first("wins", "Battles won", 10), then("renews", "Renews cast", 3300, 19000), m("saves", "Lives saved", 20, 400, 1800)],
};

/** What is left of them for the step to `to`: three. */
export const milestonesTo = (defId: string, to: Quality): { deed: DeedId; says: string; need: number }[] =>
  (MILESTONES[defId] ?? []).flatMap(({ deed, says, [to]: need }) => (need ? [{ deed, says, need }] : []));

export const GOLD_TO: Readonly<Record<Quality, number>> = { rare: 250, epic: 5000, legendary: 40000 };
/** And whoever does not carry the lamp takes one of the Fallen King's Demon Hearts to become Legendary. */
export const HEARTS_TO: Readonly<Record<Quality, number>> = { rare: 0, epic: 0, legendary: 1 };
