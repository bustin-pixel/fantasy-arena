// ============================================================================
// Feuds: the ten who are born Legendary. Nobody finds them, and nobody buys them: each
// is fighting the rare one of its dungeon when the warband walks in, on Hard and nowhere
// else, and has been for a while. They finish it together, and then it comes along.
//
// Whether a warband comes upon it is luck, as it is with the rare one everywhere (about
// four descents in ten); on Hard that room is where it is, and no longer the boss's.
// (In the Sealed Vault the rare one is one of the ten itself: beaten, it joins as well.)
//
// Here: who, where they stand, and what they say. The scenes are hooks/scenesFeuds, the
// fight is MatchController's (`feud`).
// ============================================================================

import type { SceneLine } from "@/data/survivors";
import type { Vec2 } from "@/types";

/** The difficulty they are won on. */
export const FEUD_TIER = "hard";

export interface Feud {
  /** Who fights the rare one. */
  unit: string;
  /** Who else comes along with that. */
  too?: string;
  /** What they say about it, for whoever does not have it yet. */
  clue: string;
  /** Where the two of them stand when the fight is the warband's too. */
  stands: { them: Vec2; foe: Vec2 };
  /** What is left of it after all this time, of its health and of its blows; and what part of that room's
   *  other monsters there is. So the room is as hard as it is elsewhere, where the rare one comes late and
   *  nobody helps. (Measured with the warbands that really get there.) */
  left: number;
  crowd: number;
  /** How hard the rare one hits here, against 1 elsewhere (1 if not given). */
  foe?: number;
  /** …and how much dearer still what a tap would have kept off somebody is (1 if not given). */
  slow?: number;
  meets: readonly SceneLine[];
  /** That fight was lost, and here it is again. */
  again: string;
  beaten: readonly SceneLine[];
  /** At the fire: it goes on ahead to the keep. */
  fire: string;
  /** …and what `too` says to that. */
  then?: string;
}

export const FEUDS: Readonly<Record<string, Feud>> = {
  depths: {
    unit: "slime_knight",
    clue: "They say somebody is still fighting a rare ooze in The Depths. From the inside. Only on Hard.",
    stands: { them: { x: 292, y: 250 }, foe: { x: 240, y: 206 } },
    left: 0.8, crowd: 0.8,
    meets: [
      { who: "slime_knight", says: "Hello? Is somebody out there? Do not mind me. I am winning." },
      { who: "hero", says: "You are INSIDE it." },
      { who: "slime_knight", says: "Four days now. I hit it, it digests me, I hit it again. Nobody gives in." },
      { who: "slime_knight", says: "You hit it from your side, and I hit it from mine. One, two, THREE!" },
      { who: "slime_knight", says: "I am out! And I think half of it came along. Never mind. Get it!", cue: "spat" },
    ],
    again: "I went back in for my helmet. You know how this goes. One, two, THREE!",
    beaten: [
      { who: "slime_knight", says: "It is in pieces. So was I, for a while. But I pulled myself together." },
      { who: "hero", says: "You are dripping." },
      { who: "slime_knight", says: "Half of me is knight, and half is what I ate in there. You will find it very handy." },
    ],
    fire: "I go on ahead to your keep. Follow the wet trail if you lose the way.",
  },
  bonefields: {
    unit: "necromancer",
    clue: "They say two masters quarrel over the same dead in The Bonefields, and one still breathes. Only on Hard.",
    stands: { them: { x: 132, y: 250 }, foe: { x: 300, y: 196 } },
    left: 0.8, crowd: 0.6,
    meets: [
      { who: "necromancer", says: "To ME! I dug you up, you lazy bones! To ME!" },
      { who: "lich", says: "They have served me for a thousand years, little thief." },
      { who: "hero", says: "Why are the dead walking up and down?" },
      { who: "necromancer", says: "We both raised them, and now neither of us gets them. It has been like this all night." },
      { who: "necromancer", says: "Hit him! He cannot pull and fight at the same time!", cue: "drops" },
    ],
    again: "He has them again! Same as before: you hit him, and I pull!",
    beaten: [
      { who: "necromancer", says: "Quiet at last. A thousand years of work, and he never once said thank you." },
      { who: "hero", says: "And you do?" },
      { who: "necromancer", says: "Every time. They get up faster that way. You will see: I am coming with you." },
    ],
    fire: "We shall walk to your keep, all of us. Tell the guards not to scream. They only want to wave.",
  },
  wilds: {
    unit: "hunter",
    clue: "They say somebody has hunted the Apex Beast for three winters, and now it hunts back. Only on Hard.",
    stands: { them: { x: 348, y: 248 }, foe: { x: 226, y: 208 } },
    left: 0.8, crowd: 0.85,
    meets: [
      { who: "hero", says: "Was that a BOAR?" },
      { who: "hunter", says: "He does that. He always comes back. Stay where you are, it only has eyes for me!" },
      { who: "hunter", says: "Three winters I have been after this beast. Since this morning it has been after me." },
      { who: "hunter", says: "It cannot turn on all of us. You take the front. I have seen enough of the front." },
    ],
    again: "You again? Good! It has not got any smaller!",
    beaten: [
      { who: "hunter", says: "Three winters alone out here. With you it took one evening." },
      { who: "hunter", says: "And the boar likes you. He does not like anybody. So that is settled: we are coming along." },
    ],
    fire: "I am off to your keep with the boar. He will need a bed. Not a stable. A bed.",
  },
  overgrowth: {
    unit: "summoner",
    clue: "They say a bear wrestles with the sick heart of The Overgrowth, and that it can talk. Only on Hard.",
    stands: { them: { x: 316, y: 250 }, foe: { x: 240, y: 200 } },
    left: 0.9, crowd: 0.5,
    meets: [
      { who: "hero", says: "There are TWO of them!" },
      { who: "summoner", says: "Look again. One of us is on your side." },
      { who: "hero", says: "The bear can talk." },
      { who: "summoner", says: "The bear can do many things. This is the heart of the grove. It is sick, and it knows nobody now.", cue: "turns_back" },
      { who: "summoner", says: "I have held it as long as I could. Help me lay it to rest." },
    ],
    again: "The grove grew a new heart, and it is sick again. Help me once more.",
    beaten: [
      { who: "summoner", says: "Sleep now. Something better will grow here." },
      { who: "hero", says: "And you?" },
      { who: "summoner", says: "The grove needs no keeper for a while. You look as if you do." },
    ],
    fire: "The wolves already smell your keep. We run there tonight. Leave a gate open, and a window.",
  },
  sealed_vault: {
    unit: "aegis_knight",
    too: "archmage",
    clue: "They say one shield still holds a door in The Sealed Vault against every spell there is. Only on Hard.",
    stands: { them: { x: 240, y: 290 }, foe: { x: 240, y: 200 } },
    left: 0.5, crowd: 1,
    meets: [
      { who: "aegis_knight", says: "Behind me! All of you! NOW!" },
      { who: "hero", says: "How long can you hold that?" },
      { who: "aegis_knight", says: "They told me to hold this door until somebody relieves me. That was eleven years ago." },
      { who: "archmage", says: "Eleven years! Every spell I know! And there is not even a SCRATCH on that shield!" },
      { who: "aegis_knight", says: "I hold. You hit. That is how it was always meant to be.", cue: "holds" },
    ],
    again: "Still here. Still holding. You know what to do.",
    beaten: [
      { who: "archmage", says: "Enough! Eleven years, and then somebody simply walks in and HITS me." },
      { who: "aegis_knight", says: "Then I am relieved." },
      { who: "hero", says: "And what do we do with the wizard?", cue: "comes_to" },
      { who: "archmage", says: "A beaten master owes the winner a debt. It is a very old rule. I wrote it, when I still won." },
      { who: "archmage", says: "One moment. I only make myself this big for the door.", cue: "shrinks" },
      { who: "aegis_knight", says: "So THAT is the wizard. Then we both come along. And I walk behind him." },
    ],
    fire: "I bring the wizard to your keep. He walks in front, and I walk behind. We agreed on that.",
    then: "There is a perfectly good spell for that. Nobody asked me.",
  },
  deep_forge: {
    unit: "engineer",
    clue: "They say somebody in The Deep Forge cannot keep their hands off an ancient machine. Only on Hard.",
    stands: { them: { x: 158, y: 250 }, foe: { x: 240, y: 196 } },
    left: 0.9, crowd: 0.6,
    meets: [
      { who: "engineer", says: "Not so loud! It is asleep. I have its chest open, and there is one part I cannot name." },
      { who: "hero", says: "Should you be doing that?" },
      { who: "engineer", says: "It has guarded this forge for three hundred years. I only want to see how." },
      { who: "hero", says: "It is humming." },
      { who: "engineer", says: "That is a good hum. Look, this little part here does nothing at all. I take it out, and..." },
      { who: "engineer", says: "It does something! It DOES something! It is awake, and it wants that back!", cue: "wakes" },
    ],
    again: "You again! Good. It is asleep, and this time I know exactly which part does nothing...",
    beaten: [
      { who: "engineer", says: "Off. Really off this time. I have that little part in my pocket." },
      { who: "hero", says: "Is that why it stopped?" },
      { who: "engineer", says: "No. You smashed it to bits. But I like having it. Do you need somebody who builds things?" },
    ],
    fire: "I am off to your keep. Is there a drawbridge? Do not tell me. I want to be surprised.",
  },
  eclipse_spire: {
    unit: "mystic_archer",
    clue: "They say two duel in the Eclipse Spire, light against dark, and no shot has ever landed. Only on Hard.",
    stands: { them: { x: 116, y: 236 }, foe: { x: 364, y: 206 } },
    left: 0.85, crowd: 0.65,
    meets: [
      { who: "mystic_archer", says: "Light meets dark. Dark meets light. We began with the last eclipse." },
      { who: "hero", says: "Who is winning?" },
      { who: "eclipse_herald", says: "Nobody. That is the beauty of it. Every arrow has its answer." },
      { who: "mystic_archer", says: "Every arrow of MINE. I wonder what happens if there are five of us.", cue: "lands" },
    ],
    again: "We began again from the start. One, one. Two, two. Come and spoil it.",
    beaten: [
      { who: "mystic_archer", says: "So this is how it ends. I had always wondered." },
      { who: "hero", says: "Are you the light or the dark?" },
      { who: "mystic_archer", says: "Yes. And I do not miss with either. Take me along, and I will show you." },
    ],
    fire: "Half of me is already on the way to your keep. The other half only wants to get warm first.",
  },
  fallen_cathedral: {
    unit: "seraph",
    clue: "They say two angels fight under the roof of The Fallen Cathedral, and one wants to lose. Only on Hard.",
    stands: { them: { x: 298, y: 240 }, foe: { x: 226, y: 196 } },
    // (It mends everybody at once: with `slow` at 1 nobody had to tap, and the owner won it without touching the screen, 2027-01-02.
    // Measured again the same night, when the Seraph's healing was toned down.)
    left: 0.9, crowd: 0.8, foe: 0.9, slow: 1.8,
    meets: [
      { who: "seraph", says: "We sang in the same choir once. Look at what is left of it." },
      { who: "penitent", says: "Then end it, little light. I am so tired." },
      { who: "hero", says: "It WANTS to lose?" },
      { who: "seraph", says: "It wants to rest. But those hands will fight us to the last, whatever it wants." },
      { who: "seraph", says: "So be quick. There is no other kindness left in here.", cue: "to_arms" },
    ],
    again: "It found no rest. So it is back, and so am I. Be quick.",
    beaten: [
      { who: "seraph", says: "Rest now. Somebody will sing for you." },
      { who: "hero", says: "And who sings for you?" },
      { who: "seraph", says: "Nobody has asked me that in a very long time. I think I will go where you go." },
    ],
    fire: "I fly ahead to your keep. Somebody has to get the beds ready, the way you fight.",
  },
  rogues_den: {
    unit: "outlaw",
    clue: "They say the guild's best blade cannot hit a certain somebody in the Rogue's Den. Only on Hard.",
    stands: { them: { x: 272, y: 244 }, foe: { x: 226, y: 204 } },
    left: 0.8, crowd: 0.75,
    meets: [
      { who: "outlaw", says: "Missed. Missed. Oh, that was close. No. Missed." },
      { who: "silencer", says: "Hold. Still." },
      { who: "hero", says: "Why do you not hit back?" },
      { who: "outlaw", says: "There is a price on my head, and they sent their best. I wanted to see what they paid for." },
      { who: "outlaw", says: "Now I have seen it. Shall we?", cue: "to_arms" },
    ],
    again: "Back so soon? Missed. So is my friend here. Missed. Come on in.",
    beaten: [
      { who: "outlaw", says: "There goes their best. They will have to raise the price now." },
      { who: "hero", says: "On you?" },
      { who: "outlaw", says: "On all of us. Welcome to the list. I had better come along and show you how it is done." },
    ],
    fire: "I find my own way to your keep. Do not lock anything on my account. It never helps.",
  },
};

/** Everybody who is won that way. */
export const wonBy = (feud: Feud): string[] => [feud.unit, ...(feud.too ? [feud.too] : [])];
/** The ten: no gold buys them, and no dungeon gives them away. */
export const BORN_LEGENDARY: ReadonlySet<string> = new Set(Object.values(FEUDS).flatMap(wonBy));
export const feudFor = (unit: string): Feud | undefined => Object.values(FEUDS).find((f) => wonBy(f).includes(unit));
/** What is still to be won in that dungeon, whatever the difficulty. */
export const openFeud = (dungeonId: string, owned: readonly string[]): Feud | null => {
  const feud = FEUDS[dungeonId];
  return feud && wonBy(feud).some((u) => !owned.includes(u)) ? feud : null;
};
/** Whether a warband may come upon it on that way down. */
export const feudWaits = (dungeonId: string, owned: readonly string[], tier: string, key: number): boolean =>
  tier === FEUD_TIER && key === 0 && openFeud(dungeonId, owned) !== null;

/** The odds of the rare one's room behind one of three paths where the boss's room has none: together as
 *  likely as elsewhere, where both may have it (four descents in ten). */
export const FEUD_CHANCE = 0.4;
