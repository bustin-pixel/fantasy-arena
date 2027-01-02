// ============================================================================
// Survivors: whoever is left of the warbands that went down before. A unit the
// player does not have yet is found partway through its dungeon, in trouble, and
// fights along to the end of the run, wounded as it is; with the boss's fall it
// joins for good (meta/battleGrant: the dungeon's gifts). Nobody down there
// speaks of seals: that story begins with the first broken one (data/sealStory).
//
// Here: who is found where, and what they say. The run keeps count
// (data/dungeonRun), the scene is hooks/SurvivorScene, and the Archivist's list
// of names reads the clues (components/keep).
// ============================================================================

/** Who says it: a survivor by defId, or "hero", the first of the warband. */
export interface SceneLine {
  who: string;
  says: string;
  /** What happens as it is said (hooks/scenes and its neighbours). */
  cue?: "fire_sinks" | "fire_flares" | "turns" | "to_arms" | "frees" | "smashes" | "steps_over" | "overloads" | "one_goes" | "all_go" | "hushes" | "smites" | "closer" | "stabs" | "thaws" | "knocks" | "comes_to"
    | "spat" | "drops" | "turns_back" | "holds" | "wakes" | "lands" | "shrinks";
}

export type FoundHow =
  | "last_stand" | "last_fire" | "belly"
  | "graves" | "chained" | "rooted" | "circle" | "battery" | "copies" | "hymn" | "captive" | "ice";

export interface Survivor {
  unit: string;
  /** In a room on the way, or only once the boss is down. */
  at: "room" | "boss";
  how: FoundHow;
  /** The Archivist's word on where it might be. */
  clue: string;
  /** The first time it is found. `along`: who of the others is there already. */
  tells?: (along: readonly string[]) => SceneLine[];
  /** Found again, after a run that was lost. */
  again?: string;
  /** At the fire, the evening it was found. */
  fire?: string;
  /** The boss is down, and it goes with the warband from now on. */
  last?: SceneLine[];
  /** It cannot be helped without somebody: who, what is said then, and what the next time. It is no gift
   *  of its dungeon's, can be found on any difficulty, and joins with the boss's fall like the others. */
  needs?: { unit: string; stuck: SceneLine[]; again: string };
}

export const SURVIVORS: Readonly<Record<string, readonly Survivor[]>> = {
  depths: [
    {
      unit: "warrior", at: "room", how: "last_stand",
      clue: "Held a door so that the others could run. Nobody has heard it open since.",
      tells: () => [
        { who: "warrior", says: "Stay back! I can do this all day! ...Wait. You are breathing.", cue: "turns" },
        { who: "warrior", says: "Five of us followed a lamp down here. I held this door so that the others could get away." },
        { who: "hero", says: "When was that?" },
        { who: "warrior", says: "Two days ago. They never stop coming. Listen... here are the next ones. Stand with me!", cue: "to_arms" },
      ],
      again: "You came back! Good. So did they.",
      fire: "A fire, and somebody to share it with. I had forgotten.",
    },
    {
      unit: "fire_mage", at: "room", how: "last_fire",
      clue: "Somebody down there still keeps a fire going. I can smell burnt paper.",
      tells: (along) => [
        { who: "fire_mage", says: "Stop! Do not step out of the light." },
        ...(along.includes("warrior")
          ? [
              { who: "warrior", says: "It is you! I told you to run!" },
              { who: "fire_mage", says: "I did run. This is as far as I got." },
            ]
          : []),
        { who: "fire_mage", says: "They will not come near a flame. So I burned the torches. Then the crates. Then my books." },
        { who: "fire_mage", says: "That was the last page.", cue: "fire_sinks" },
        { who: "hero", says: "Then burn THEM." },
        { who: "fire_mage", says: "...Why did I not think of that?", cue: "fire_flares" },
      ],
      again: "Into the light, quick! You know how this goes.",
      fire: "A fire I do not have to feed myself. Lovely.",
    },
    {
      unit: "berserker", at: "boss", how: "belly",
      clue: "Was last heard shouting. From the inside of something.",
    },
  ],
  bonefields: [
    {
      unit: "holy_knight", at: "room", how: "graves",
      clue: "Stayed to bury the dead. They keep getting up.",
      tells: () => [
        { who: "holy_knight", says: "Rest. I said, REST." },
        { who: "hero", says: "How many have you buried?" },
        { who: "holy_knight", says: "Forty. Nineteen of them twice. Something out there digs them up and sews them together." },
        { who: "hero", says: "Then let us bury that one first." },
        { who: "holy_knight", says: "Gladly. I would like to get to the end of this.", cue: "to_arms" },
      ],
      again: "You again. Did you bring a shovel?",
      fire: "My warband lies out there. I did it properly. With names.",
      last: [
        { who: "holy_knight", says: "It is done. They will stay down now." },
        { who: "holy_knight", says: "I have nobody left to bury, and I would like to keep it that way. Take me with you." },
      ],
    },
  ],
  wilds: [
    {
      unit: "ogre", at: "room", how: "chained",
      clue: "Went to feed the wolves. The wolves had other plans.",
      tells: () => [
        { who: "ogre", says: "Shoo! Go away! ...Oh. You are not wolves." },
        { who: "hero", says: "You are five times as big as they are. Hit them!" },
        { who: "ogre", says: "With what? Hunters put me on a chain. Then the wolves ate the hunters. Now they nibble on me." },
        { who: "hero", says: "Hold still.", cue: "frees" },
        { who: "ogre", says: "...NOW I hit them.", cue: "smashes" },
      ],
      again: "Chain again. I only sat down for one minute.",
      fire: "Do we have meat? ...Do we have MORE meat?",
      last: [
        { who: "ogre", says: "Big wolf is dead. Nobody nibbles on me any more." },
        { who: "ogre", says: "You broke my chain. So now I break things for you." },
      ],
    },
  ],
  overgrowth: [
    {
      unit: "ranger", at: "room", how: "rooted",
      clue: "Lay down to rest under the trees, and the trees liked that.",
      tells: () => [
        { who: "ranger", says: "Not so loud. It is asleep." },
        { who: "hero", says: "Who is?" },
        { who: "ranger", says: "The forest. I lay down here for an hour. That was in spring." },
        { who: "hero", says: "Hold still.", cue: "frees" },
        { who: "ranger", says: "Thank you. And now it is awake.", cue: "to_arms" },
      ],
      again: "It has me by the boots again. Same as last time, please.",
      fire: "Keep that fire small. The trees can smell it.",
      last: [
        { who: "ranger", says: "Listen. Only wind. The forest has let go." },
        { who: "ranger", says: "I know every path in there, and not one that leads home. I will take yours." },
      ],
    },
  ],
  sealed_vault: [
    {
      unit: "arcane_mage", at: "room", how: "circle",
      clue: "Stayed to finish a book. The vault did not wait.",
      tells: () => [
        { who: "arcane_mage", says: "Do not step over the line." },
        { who: "hero", says: "What line?", cue: "steps_over" },
        { who: "arcane_mage", says: "...That line." },
        { who: "arcane_mage", says: "It kept them out for nine days. All I wanted was to finish my book in peace." },
        { who: "hero", says: "And? How does it end?" },
        { who: "arcane_mage", says: "I had ONE page to go. Somebody is going to pay for this.", cue: "to_arms" },
      ],
      again: "Do not step over the... never mind.",
      fire: "It was a good book. The last page is missing. I checked.",
      last: [
        { who: "arcane_mage", says: "The vault is open. And I had just got used to the quiet." },
        { who: "arcane_mage", says: "You have a fire, food and a way out. I have one book. Shall we share?" },
      ],
    },
    {
      unit: "ice_mage", at: "room", how: "ice",
      clue: "Shut in ice, down in the Sealed Vault. It would take a mage's fire to reach that deep.",
      needs: {
        unit: "fire_mage",
        stuck: [
          { who: "hero", says: "There is somebody in there!", cue: "knocks" },
          { who: "hero", says: "Not even a scratch. This needs fire. A mage's fire." },
        ],
        again: "Still frozen. We have to bring the Fire Mage.",
      },
      tells: () => [
        { who: "fire_mage", says: "I know that hat. Everybody back. Further." },
        { who: "fire_mage", says: "I have been looking forward to this for years.", cue: "thaws" },
        { who: "ice_mage", says: "C-c-cold. That golem threw my own spell back at me." },
        { who: "fire_mage", says: "The great Ice Mage. Frozen." },
        { who: "ice_mage", says: "Tell nobody. And show me where that golem is.", cue: "to_arms" },
      ],
      again: "Y-y-you again. The same as last time, please.",
      fire: "Could we sit a little further away from the fire?",
      last: [
        { who: "ice_mage", says: "That was my own spell it threw at me. Now we are even." },
        { who: "ice_mage", says: "Nobody ever thawed me out before. I think I will stay with you. Not too close." },
      ],
    },
  ],
  deep_forge: [
    {
      unit: "electric_mage", at: "room", how: "battery",
      clue: "The machines down there needed a spark. They found one.",
      tells: () => [
        { who: "electric_mage", says: "Do not touch... bzzt... me. Sorry. It does that." },
        { who: "electric_mage", says: "They plugged me in. This whole floor has been running on me for a week." },
        { who: "hero", says: "Can you not just stop?" },
        { who: "electric_mage", says: "I tried less. I never tried MORE.", cue: "overloads" },
        { who: "electric_mage", says: "...Oh. That was easy.", cue: "to_arms" },
      ],
      again: "Plugged in again. Stand back, I know the trick now.",
      fire: "Does anybody need a light? I have some left over.",
      last: [
        { who: "electric_mage", says: "Do you hear that? Nothing hums any more." },
        { who: "electric_mage", says: "I am nobody's battery now. But if you ever need a spark, I am yours." },
      ],
    },
  ],
  eclipse_spire: [
    {
      unit: "trickster", at: "room", how: "copies",
      clue: "Somebody laughs up there in the dark. In three voices.",
      tells: () => [
        { who: "copy_m", says: "Three of us, and only one is real. Guess!" },
        { who: "hero", says: "You. In the middle.", cue: "one_goes" },
        { who: "trickster", says: "Wrong! Nobody ever guesses it. Well. Nobody ever came." },
        { who: "hero", says: "How long have you been up here on your own?" },
        { who: "trickster", says: "Long enough to need the company.", cue: "all_go" },
        { who: "trickster", says: "More weirdos! Floating lamps, sulking shadows, and robes that pray to the dark. And I am the odd one?", cue: "to_arms" },
      ],
      again: "Three of us, and only... oh, it is you. Fine.",
      fire: "Real people are better. They answer.",
      last: [
        { who: "trickster", says: "The sun is back. The game is over, and we won!" },
        { who: "trickster", says: "Take me along. I promise to be only one person. Mostly." },
      ],
    },
  ],
  fallen_cathedral: [
    {
      unit: "priest", at: "room", how: "hymn",
      clue: "Still sings the evening hymn in there, every night. Somebody is listening.",
      tells: () => [
        { who: "priest", says: "Please do not clap. As long as I sing, they only listen." },
        { who: "hero", says: "And when you stop?" },
        { who: "priest", says: "I have not dared to try. It has been six nights." },
        { who: "priest", says: "...And now I have lost my place.", cue: "hushes" },
        { who: "hero", says: "Then sing LOUDER!" },
        { who: "priest", says: "A-MEN!", cue: "smites" },
      ],
      again: "Six more nights. I am running out of verses.",
      fire: "If nobody minds, I would rather not sing tonight.",
      last: [
        { who: "priest", says: "Hear how quiet it is. The choir can sleep now, and so can I." },
        { who: "priest", says: "I would like to learn a new song. One with more people in it. Yours, perhaps." },
      ],
    },
  ],
  rogues_den: [
    {
      unit: "rogue", at: "room", how: "captive",
      clue: "Owes the bandits money. They are in no hurry to let go.",
      tells: () => [
        { who: "scene0", says: "Once more. Where did you hide our gold?" },
        { who: "rogue", says: "Closer. It is a secret.", cue: "closer" },
        { who: "rogue", says: "It is in your other pocket. Next to my knife.", cue: "stabs" },
        { who: "hero", says: "So you could have left at any time?" },
        { who: "rogue", says: "Since yesterday. But there are forty of them out there. I was waiting for a crowd.", cue: "to_arms" },
      ],
      again: "That took you long enough. I was running out of lies.",
      fire: "Somebody's purse fell into my hand. Whose is this?",
      last: [
        { who: "rogue", says: "He is dead. So now nobody owes anybody anything. I love it when that happens." },
        { who: "rogue", says: "You do the fighting, I open the doors. Do we have a deal?" },
      ],
    },
  ],
};

export const survivorsOf = (dungeonId: string): readonly Survivor[] => SURVIVORS[dungeonId] ?? [];
export const survivorOf = (unit: string): Survivor | undefined => Object.values(SURVIVORS).flat().find((s) => s.unit === unit);
/** The dungeon somebody is lost in. */
export const lostIn = (unit: string): string | undefined => Object.keys(SURVIVORS).find((id) => SURVIVORS[id].some((s) => s.unit === unit));

/** Who of them a warband still has to find on its way through `dungeonId`. They are gifts of its first clear on
 *  Normal; only whoever could not be helped then is still there afterwards (`first` false: a later way through). */
export const stillLost = (dungeonId: string, owned: readonly string[], first = true): string[] =>
  survivorsOf(dungeonId).filter((s) => s.at === "room" && !owned.includes(s.unit) && (first || !!s.needs)).map((s) => s.unit);
/** Whether it can come along once it is found. */
export const canBeHelped = (unit: string, deck: readonly string[]): boolean => {
  const needs = survivorOf(unit)?.needs;
  return !needs || deck.includes(needs.unit);
};
/** Who of them comes to light with the fall of its boss. */
export const underBoss = (dungeonId: string, owned: readonly string[]): string | null =>
  survivorsOf(dungeonId).find((s) => s.at === "boss" && !owned.includes(s.unit))?.unit ?? null;

/** The boss is down. `freed`: whoever was inside him (The Depths); `along`: whoever has been found on the way. */
export function farewell(dungeonId: string, freed: string | null, along: readonly string[]): SceneLine[] {
  if (dungeonId !== "depths") return survivorsOf(dungeonId).flatMap((s) => (along.includes(s.unit) ? s.last ?? [] : []));
  const lines: SceneLine[] = [];
  const warrior = along.includes("warrior"), mage = along.includes("fire_mage");
  if (freed === "berserker") {
    lines.push({ who: "berserker", says: "FINALLY! Three days in there!" });
    if (warrior) {
      lines.push({ who: "warrior", says: "You? We saw him eat you! That is why we ran!" });
      lines.push({ who: "berserker", says: "He DID eat me. So I bit him, from the inside, until he felt sick." });
    } else lines.push({ who: "berserker", says: "He ate me whole. So I bit him, from the inside, until he felt sick." });
  }
  if (mage) lines.push({ who: "fire_mage", says: freed && warrior ? "Five of us went down, and three are left. That is more than I had hoped for." : "I did not think I would see the sky again." });
  if (warrior) lines.push({ who: "warrior", says: "Our warband is gone. If there is room in yours, we will go where you go." });
  else if (freed) lines.push({ who: freed, says: "You hit hard. I hit harder. Where do we go next?" });
  else if (mage) lines.push({ who: "fire_mage", says: "Where you go, my fire goes with you. If you will have me." });
  return lines;
}

/** What is left of somebody who has held out down there: a part of the health and of the blows. */
export const WOUNDED = { life: 0.6, blow: 0.6 } as const;
/** What the dungeon makes up for it with, for each of them who walks along: its monsters stand so much
 *  more and hit so much harder. A run with company is as long and as hard as one without. (Measured with the
 *  warbands that really get there: beside starters without gear somebody wounded is worth a lot, later less.) */
export const MADE_UP = {
  first: { life: 0.25, blow: 0.05 },
  normal: { life: 0.14, blow: 0.03 },
  harder: { life: 0.07, blow: 0.02 },
} as const;
export const madeUp = (dungeonId: string, tier: string): { life: number; blow: number } =>
  tier !== "normal" ? MADE_UP.harder : dungeonId === "depths" ? MADE_UP.first : MADE_UP.normal;
