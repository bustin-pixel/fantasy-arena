// ============================================================================
// Rivals: three who do not want to be helped. They come to the player, on their own
// terms, and join once they are beaten.
//
//   The Orc       hunts in The Wilds, storms into a fight there and makes a contest of it:
//                 whoever kills more. Out-count him, and he comes along.
//   The Assassin  is paid to put the lamp out: three ambushes in three dungeons.
//   The Warlock   is sent by the Fallen King, and comes loose from him in The Fallen
//                 Cathedral, where most of his seals are broken.
//
// (The Ice Mage, who has to be thawed, is a survivor with a condition: data/survivors.)
// Who waits for whom is decided here and only here; the scenes are hooks/scenesRivals,
// the fight is MatchController's (`rival`).
// ============================================================================

import { BORN_LEGENDARY, feudWaits } from "@/data/feuds";
import { canBeHelped, stillLost, survivorOf, type SceneLine } from "@/data/survivors";

export type RivalId = "orc" | "assassin" | "warlock";

/** So many times the Assassin has to be beaten. */
export const AMBUSHES = 3;
/** Nobody lies in wait here: the first dungeon has no lamp in it, the second is hard enough, and down in
 *  the rift there are others. */
const LEFT_ALONE: readonly string[] = ["depths", "bonefields", "rift", "yard"];
/** Who is to be met in one place only. (In The Wilds the Orc is enough: the Assassin begins in the dungeon
 *  after.) The Warlock comes for the lamp as the Assassin does, so there has to be one. */
const GROUND: Readonly<Record<string, RivalId>> = { wilds: "orc", fallen_cathedral: "warlock" };

export interface Rival {
  unit: RivalId;
  /** Where to look, for the Archivist's list. */
  place: string;
  clue: string;
  /** Before the fight, by how often it has been beaten already. */
  meets: readonly SceneLine[][];
  /** The fight was lost, and there it is again. */
  again: string;
  /** Beaten: the last time it joins. */
  beaten: readonly SceneLine[][];
  /** The Orc is not fought but out-counted ({ours} and {his}: the kills): as many, or fewer, and what he
   *  calls out meanwhile, at his so manieth or so many behind. */
  race?: { same: readonly SceneLine[]; fewer: readonly SceneLine[]; counts: { at: number; says: string }; behind: { by: number; says: string } };
  fire?: string;
}

export const RIVALS: Readonly<Record<RivalId, Rival>> = {
  orc: {
    unit: "orc",
    place: "The Wilds",
    clue: "Hunts there, and counts what he kills. Out loud. Nobody has ever had more than he.",
    meets: [[
      { who: "orc", says: "HEY! This is MY hunting ground! Nobody kills here without a CONTEST!" },
      { who: "orc", says: "Whoever kills more wins. You win, I fight for you. I win, I laugh at you!" },
      { who: "orc", says: "I do the counting. I am VERY good at it. I had to take my boots off to learn. GO!" },
    ]],
    again: "You came back! GOOD! Same contest! I count! GO!",
    beaten: [[
      { who: "orc", says: "{ours} for you. {his} for me. I counted TWICE. That never happens!" },
      { who: "orc", says: "Nobody beats me and then walks off alone. From now on we count TOGETHER!" },
    ]],
    race: {
      same: [
        { who: "orc", says: "{ours} for you. {his} for me. The SAME? Nobody ever had as many as ME!" },
        { who: "orc", says: "Then we go on until somebody wins. I am coming with you!" },
      ],
      fewer: [
        { who: "orc", says: "{his} for me! Only {ours} for you! HAHA! My grandmother kills more before breakfast!" },
        { who: "orc", says: "Go and practice! I will be right here. COUNTING!" },
      ],
      counts: { at: 3, says: "THREE! How many have YOU got?" },
      behind: { by: 3, says: "Not so FAST! I cannot count like this!" },
    },
    fire: "Eleven logs on this fire. I counted them.",
  },
  assassin: {
    unit: "assassin",
    place: "On your heels",
    clue: "Somebody has been paid to put out the lamp. Do not walk in front.",
    meets: [
      [
        { who: "assassin", says: "That lamp of yours. Somebody pays me to put it out." },
        { who: "hero", says: "Who?" },
        { who: "assassin", says: "Somebody who pays. So. Nothing personal." },
      ],
      [
        { who: "assassin", says: "You again. I asked for more money, because of you." },
        { who: "hero", says: "Did you get it?" },
        { who: "assassin", says: "Double. I feel almost bad about this." },
      ],
      [
        { who: "assassin", says: "The third time. If I fail again, I need not come back, he says." },
        { who: "hero", says: "Who is HE?" },
        { who: "assassin", says: "He sits on a throne of fire and never blinks. Let us get this over with." },
      ],
    ],
    again: "Still carrying that lamp? Then here we go again.",
    beaten: [
      [
        { who: "assassin", says: "Stop, stop. You are good. I should have asked for more money." },
        { who: "assassin", says: "Keep that lamp dry. I will be back for it.", cue: "comes_to" },
      ],
      [
        { who: "assassin", says: "Double was not enough either." },
        { who: "assassin", cue: "comes_to", says: "Somebody down there is very afraid of you. Have you ever asked yourself why?" },
      ],
      [
        { who: "assassin", says: "Enough. I am done with him." },
        { who: "hero", says: "And your money?", cue: "comes_to" },
        { who: "assassin", says: "His gold burns your fingers. And you people share your food. I have been watching." },
        { who: "assassin", says: "I know how he thinks. That is worth a place at your fire." },
      ],
    ],
    fire: "So this is what it looks like from the inside.",
  },
  warlock: {
    unit: "warlock",
    place: "The Fallen Cathedral",
    clue: "Sold a soul to the Fallen King. Asks for it back in the last place that might listen.",
    meets: [[
      { who: "warlock", says: "Turn back. Please. He can see you through my eyes." },
      { who: "hero", says: "Who can?" },
      { who: "warlock", says: "The King. I sold him my soul, for a little bit of fire. Now he sends me where he likes." },
      { who: "warlock", says: "I am going to attack you now. I cannot help it. You had better win." },
    ]],
    again: "He sent me again. I am so sorry about this.",
    beaten: [[
      { who: "warlock", says: "...It is quiet in here. He has let go of me." },
      { who: "hero", says: "Just like that?", cue: "comes_to" },
      { who: "warlock", says: "You keep breaking his seals. He needs both hands now to hold on to the rest." },
      { who: "warlock", says: "I have my soul back. I would like to use it to annoy him. May I?" },
    ]],
    fire: "This fire is only warm. It does not whisper. I like it.",
  },
};

/** What one of them is worth, lying in wait in a dungeon: life and blows on top of a rare one's level, and
 *  what part of the room's monsters are still there with it, so that the room is as hard as any other.
 *  (The Orc helps, in his way: there are more of them, and he kills about as many as make a contest of it.) */
export const ALONE: Readonly<Record<RivalId, { life: number; blow: number; crowd: number; /** …so many more of them at a time. */ more?: number }>> = {
  orc: { life: 2, blow: 3.4, crowd: 1.75, more: 4 },
  assassin: { life: 1.5, blow: 0.45, crowd: 0.45 },
  warlock: { life: 2.4, blow: 1.1, crowd: 0.6 },
};

export const rivalOf = (unit: string): Rival | undefined => RIVALS[unit as RivalId];

/** What of the save decides who comes. */
export interface RivalSlice {
  unlockedUnits: readonly string[];
  ambushes: readonly string[];
  seals: { round: string; hero: string | null };
}

/** Who is waiting somewhere on the way through `dungeonId`. */
export function whoWaits(save: RivalSlice, dungeonId: string): RivalId | null {
  const { unlockedUnits: owned, seals, ambushes } = save;
  if (LEFT_ALONE.includes(dungeonId)) return null;
  const its = GROUND[dungeonId];
  if (its && !owned.includes(its) && (its === "orc" || seals.hero || seals.round !== "normal")) return its;
  // (In a dungeon of its own each time.)
  if (!owned.includes("assassin") && seals.hero && its !== "orc" && !ambushes.includes(dungeonId)) return "assassin";
  return null;
}
/** How often it has been beaten before. */
export const beatenBefore = (unit: RivalId, save: Pick<RivalSlice, "ambushes">): number => (unit === "assassin" ? Math.min(save.ambushes.length, AMBUSHES - 1) : 0);
/** Who is nowhere else is not to be missed there: the boss waits until it has come. */
export const holdsUpBoss = (unit: RivalId | null): boolean => !!unit && Object.values(GROUND).includes(unit);
/** Whether it comes along when it is beaten this time. */
export const givesIn = (unit: RivalId, before: number): boolean => before >= RIVALS[unit].beaten.length - 1;

/** Whom the Archivist has heard of: the Orc is not to be missed, the others come with the lamp. */
export const heardOf = (save: Pick<RivalSlice, "unlockedUnits" | "seals">): RivalId[] =>
  (Object.keys(RIVALS) as RivalId[]).filter((id) => id === "orc" || !!save.seals.hero || save.seals.round !== "normal" || save.unlockedUnits.includes(id));

/** As what a meeting is remembered: one who comes more than once has something new to say each time. */
export const metAs = (unit: RivalId, before: number): string => (before > 0 ? `${unit}:${before}` : unit);
/** What may stand in the save's `met`. */
export const canBeMet = (id: string): boolean => !!survivorOf(id) || BORN_LEGENDARY.has(id) || (!!rivalOf(id.split(":")[0]) && /^[a-z]+(:[12])?$/.test(id));

/** Whom a warband comes upon on one way through a dungeon (data/dungeonRun). */
export interface WhoIsThere {
  /** Survivors, in the order they are found, and who of them cannot be helped by this warband. */
  lost: readonly string[];
  stuck: readonly string[];
  /** …and who lies in wait, beaten how often before. */
  rival: RivalId | null;
  before: number;
  /** In the rare one's room, if they come to it, somebody is fighting it already (data/feuds). */
  feud: boolean;
}
export const NOBODY_THERE: WhoIsThere = { lost: [], stuck: [], rival: null, before: 0, feud: false };
export function whoIsThere(save: RivalSlice & { deck: readonly string[] }, dungeonId: string, tier: string, key: number): WhoIsThere {
  if (key > 0) return NOBODY_THERE;
  const lost = stillLost(dungeonId, save.unlockedUnits, tier === "normal");
  // (Two in one descent are enough.)
  const rival = lost.length < 2 ? whoWaits(save, dungeonId) : null;
  return { lost, stuck: lost.filter((u) => !canBeHelped(u, save.deck)), rival, before: rival ? beatenBefore(rival, save) : 0, feud: feudWaits(dungeonId, save.unlockedUnits, tier, key) };
}
