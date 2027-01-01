// ============================================================================
// What the Fallen King says from his throne, before he gets up: the other side
// of the Nine Seals (data/sealStory), in a bubble beside his head. All of it the
// first time on each difficulty; after that one line, and he does not wait.
// And what he says at the end of his fight, hanging over the fire.
// ============================================================================

import type { TierId } from "./tiers";

/** One bubble each. */
export const KING_TELLS: Record<TierId, readonly string[]> = {
  normal: [
    "So it was you. I sat here and listened. Nine locks, one after the other, and then it was quiet.",
    "I was your king once. We were losing the last war, so I went down and asked the fire for help.",
    "It said yes, and we won. But the fire would not go back down. So they chained the two of us to this chair.",
    "Nine jailers each held an end of that chain, and nine seals held the jailers. I have knocked for a hundred years.",
    "And then you came, with your little lamp, and opened every door for me.",
    "I ought to thank you. Kneel, and I will.",
  ],
  hard: [
    "You again. It is a long way down, little lamp. I had time to think.",
    "Did you wonder why my jailers stood up again? They swore on my chain. While one link holds, they cannot stay dead.",
    "The one with half a face, who waits at your gate? He is my Hand. He wanted that last seal open more than you did.",
    "You thought you were breaking my locks. You were only ever the key.",
    "And when I fell, some of my chain burned away. For one moment I remembered how big I am.",
    "So push me over once more, little lamp. I want the rest of it off.",
  ],
  elite: [
    "Three times nine locks. That was the last of them. There is nobody left to shut the door.",
    "Did they never tell you what was in the seals? I was. They cut me in nine, and hid a piece in every stone.",
    "Each time you broke all nine, it went into one of yours. You call them legends. I call them thieves.",
    "And you have seen what they were so afraid of. This is not my size. It is the size of the chain.",
    "Nobody has ever won this fight. I counted.",
    "Now give me back what is mine.",
  ],
};

/** From the second time on: as long as he has not been beaten there, and after that. */
export const KING_AGAIN: Record<TierId, { unbeaten: string; beaten: string }> = {
  normal: { unbeaten: "Back already? Kneel this time. It hurts less.", beaten: "You pushed me down there. I climbed. I always climb." },
  hard: { unbeaten: "Once more, then. I have nowhere else to be.", beaten: "You have seen how big I am. And you came back?" },
  elite: { unbeaten: "You got up again. Good. So do I.", beaten: "You beat me once. I have thought about nothing else." },
};

/** The seals were his chain, and the chain kept him as small as a man. On Hard and on Elite the last of it breaks as
 *  he clings to the edge (engine/KingClings): he goes down the Fallen King, and it is he who climbs out again as the
 *  Chained Giant. Up on both arms first, and then, when the stone has broken, by his fingertips. */
export interface LastWords {
  edge: readonly string[];
  tips: readonly string[];
}
/** Here a link of it is heard to break, and here the last one strains. */
export const CHAIN_BREAKS = "Wait. Did you hear that? That was not the stone. That was my chain.";
export const CHAIN_PULLS = "One link left. Listen to it.";
export const KING_LAST: Record<Exclude<TierId, "normal">, LastWords> = {
  hard: {
    edge: [
      "No! Not the fire! Not again!",
      CHAIN_BREAKS,
      "Nine seals to keep me small. And you broke them all for me.",
    ],
    tips: ["I am coming back up, little lamp. All of me."],
  },
  elite: {
    edge: [
      "You think I am holding on? I am waiting.",
      "They wound that chain round a giant until he fitted in a chair. You took it off me, lock by lock.",
      CHAIN_PULLS,
    ],
    tips: ["Step back. I need the room."],
  },
};
/** From the second time on: as long as he has not been beaten there as the Giant, and after that. */
export const KING_LAST_AGAIN: Record<Exclude<TierId, "normal">, { unbeaten: string; beaten: string }> = {
  hard: { unbeaten: "There it goes again. My chain!", beaten: "You know what I am without it." },
  elite: { unbeaten: "I said step back.", beaten: "Look up when I come back." },
};
/** What he says on the edge now: all of it, or a line. On Normal he goes without a word. */
export function kingLast(tier: TierId, heard: boolean, beaten: boolean): LastWords | null {
  if (tier === "normal") return null;
  return heard ? { edge: [KING_LAST_AGAIN[tier][beaten ? "beaten" : "unbeaten"]], tips: [] } : KING_LAST[tier];
}

/** What he says now. `son`: what he has to say about his son, if the band comes with a piece of his crown. */
export function kingSays(tier: TierId, heard: boolean, beaten: boolean, son?: string): string[] {
  if (!heard) return [...(son ? [son] : []), ...KING_TELLS[tier]];
  return [son ?? KING_AGAIN[tier][beaten ? "beaten" : "unbeaten"]];
}
