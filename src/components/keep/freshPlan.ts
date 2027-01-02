// What the plate of the fresh start says and how tall that makes it (KeepFresh draws it). The
// words are plain ones, from the game to its players: nobody in the story says them.
import { wrapText } from "@/components/pixel/kit";
import { LINE } from "./panelArt";

export const FRESH = {
  w: 175,
  pad: 8,
  button: 19,
  title: "A FRESH START",
  act: "BEGIN",
  words: [
    "Fantasy Arena has changed so much that everybody begins anew with this update.",
    "There is a new warband to start with, a story to follow, and every fight has been rebalanced. Your old progress could not come along.",
    "Your settings are as you left them. Thank you for playing!",
  ],
} as const;
/** Rows between two paragraphs. */
const GAP = 4;

export function freshPlan() {
  const room = FRESH.w - FRESH.pad * 2 - 4;
  let y = 23;
  const paras = FRESH.words.map((s) => {
    const p = { L: wrapText(s, room), y };
    y += p.L.length * LINE + GAP;
    return p;
  });
  const actY = y + 2;
  return { room, paras, actY, h: actY + FRESH.button + 6 };
}
