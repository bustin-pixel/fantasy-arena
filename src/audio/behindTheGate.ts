// The boss of a run, heard through the gate when it is only one floor away: two heavy
// steps, and then a voice of its own (all of them sounds it makes in its lair).
import { playMuffled, type SfxKey } from "@/audio/sfx";

const VOICES: Readonly<Record<string, readonly [sound: SfxKey, rate: number]>> = {
  bloater: ["gulp", 0.8],
  abomination: ["kingGrunts", 0.72],
  dire_alpha: ["snarl", 0.95],
  elder_treant: ["woodGroan", 1],
  rune_golem: ["pieceBreaks", 0.8],
  forge_golem: ["heatRises", 0.9],
  eclipse_warden: ["himParts", 0.9],
  fallen_seraph: ["deadSong", 1],
  bandit_king: ["kingLaughs", 0.95],
  demon_king: ["whispered", 0.8],
};
const STEP_MS = 640;

/** Returns what stops it, for a screen that is left early. */
export function bossStirs(id: string): () => void {
  const [voice, rate] = VOICES[id] ?? ["snarl", 0.9];
  const timers = [
    window.setTimeout(() => playMuffled("slam", 1.15), 0),
    window.setTimeout(() => playMuffled("slam", 1.05), STEP_MS),
    window.setTimeout(() => playMuffled(voice, rate), STEP_MS * 2.1),
  ];
  return () => timers.forEach((t) => window.clearTimeout(t));
}
export const BOSSES_HEARD = Object.keys(VOICES);
