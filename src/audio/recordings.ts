// ============================================================================
// Recorded music
// The last fight's pieces have a choir, horns and bells in them: made up while
// they play, as the other tracks are (audio/music), they would cost a phone half
// its time. So they are sound files, made from tools/music/lastFight.js by
// tools/music/make.html. In each of them the loop has half a second of itself
// before and after it: any stretch as long as the loop joins up with itself, and
// it does not matter how much silence a browser leaves in front.
// ============================================================================

import { getAudioContext } from "./context";

export type RecordingId = "throneBelow" | "noKingButMe" | "outOfThePit";

interface Recording {
  file: string;
  /** Seconds the loop takes: bars exactly, to the sample (48,000 a second). */
  loop: number;
  /** How loud it is played: the files are as loud as they go. About as loud as the other bosses' music. */
  level: number;
}
export const RECORDINGS: Record<RecordingId, Recording> = {
  throneBelow: { file: "/music/throne_below.m4a", loop: 2_468_571 / 48_000, level: 0.45 },
  noKingButMe: { file: "/music/no_king_but_me.m4a", loop: 2_560_000 / 48_000, level: 0.41 },
  outOfThePit: { file: "/music/out_of_the_pit.m4a", loop: 2_560_000 / 48_000, level: 0.43 },
};
/** Half a second before the loop, and the same after it. */
export const LEAD = 0.5;
export const isRecording = (id: string): id is RecordingId => id in RECORDINGS;

const files = new Map<RecordingId, Promise<ArrayBuffer>>();
const sounds = new Map<RecordingId, Promise<AudioBuffer>>();

function file(id: RecordingId): Promise<ArrayBuffer> {
  let f = files.get(id);
  if (!f) {
    f = fetch(RECORDINGS[id].file).then((r) => {
      if (!r.ok) throw new Error(`${RECORDINGS[id].file}: ${r.status}`);
      return r.arrayBuffer();
    });
    files.set(id, f);
    // (Another try the next time somebody asks.)
    f.catch(() => files.delete(id));
  }
  return f;
}
/** Fetch them, so that they are there when they are wanted. */
export function fetchRecordings(ids: readonly RecordingId[]): void {
  for (const id of ids) file(id).catch(() => {});
}
/** Ready to play. (It takes twenty times the room it has as a file: dropRecordings.) */
export function sound(id: RecordingId): Promise<AudioBuffer> {
  let s = sounds.get(id);
  if (!s) {
    // (decodeAudioData takes what it is given away from everybody else: a copy. And the callback
    // form, for old Safaris.)
    s = file(id).then((b) => new Promise<AudioBuffer>((done, fail) => {
      const ctx = getAudioContext();
      if (!ctx) fail(new Error("no sound yet"));
      else ctx.decodeAudioData(b.slice(0), done, fail);
    }));
    sounds.set(id, s);
    s.catch(() => sounds.delete(id));
  }
  return s;
}
/** Nobody is going to play them for a while (but `keep`). */
export function dropRecordings(keep?: RecordingId): void {
  for (const id of [...sounds.keys()]) if (id !== keep) sounds.delete(id);
}

/** Play it round and round from `at` on. Gives back how to stop it. */
export function playLoop(ctx: AudioContext, buf: AudioBuffer, id: RecordingId, out: AudioNode, at: number): () => void {
  const src = ctx.createBufferSource();
  const level = ctx.createGain();
  src.buffer = buf;
  src.loop = true;
  src.loopStart = LEAD;
  src.loopEnd = LEAD + RECORDINGS[id].loop;
  level.gain.value = RECORDINGS[id].level;
  src.connect(level);
  level.connect(out);
  src.start(at, LEAD);
  return () => {
    try {
      src.stop();
    } catch {
      /* already over */
    }
  };
}
