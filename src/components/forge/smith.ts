// ============================================================================
// What the smith does and when: which of his frames shows, and the beats of
// each piece of work. Pure, so the specs can check it; SmithyScene draws it and
// BlacksmithScreen times its sounds by it.
// ============================================================================

import type { SmithAct, SmithActKind } from "./act";
import { nextItemKey, parseItemKey, type ItemQuality } from "@/data/items";
import { cameOut, type ForgeOutcome } from "@/meta/blacksmith";
import { HEAD, POSE, SHAKE, STRIKE } from "./sheets";

export const FPS = 20;
/** STRIKE is three blows: when the first lands, how long to the next, and how
 *  long he takes to shoulder the hammer after the last. It goes up over his
 *  shoulder and behind his head each time (swing1 in the tools' smiths.py).
 *  Before the third he draws it further back, over DRAW more frames. */
const FIRST = 0.8;
const GAP = 0.75;
const TAIL = 1.35;
const DRAW = 8;
/** From a blow until the hammer hangs behind his head. */
const TOP = 0.45;
/** The billet is still glowing for this long after the last blow. */
const COOL = 0.34;
const frames = (s: number) => Math.round(s * FPS);

/** His frame `a` seconds into `n` blows, with `wind` seconds spent gathering
 *  himself for the last. The middle blow repeats as often as it takes. */
export function strikeFrame(a: number, n: number, wind = 0): number {
  const at = (i: number) => STRIKE[Math.min(STRIKE.length - 1, Math.max(0, i))];
  const [first, gap, top, w] = [FIRST, GAP, TOP, wind].map(frames);
  let i = Math.floor(a * FPS + 1e-6);
  if (i < first) return at(i);
  i -= first;
  const plain = gap * (w ? n - 2 : n - 1); // gaps with nothing special in them
  if (i < plain) return at(first + (i % gap));
  i -= plain;
  if (w) {
    if (i < top) return at(first + gap + i);
    if (i < top + w) return at(first + gap + top + Math.floor(((i - top) * DRAW) / w));
    if (i < gap + w) return at(first + gap + DRAW + i - w);
    i -= gap + w;
  }
  return at(first + 2 * gap + DRAW + i);
}

/** Better work takes longer: how many blows, how long he gathers himself before
 *  the last, and how long the piece is held up. From the first tap to its
 *  alcove that is about 4, 4½, 7 and 10 seconds. */
export const WORK: Record<ItemQuality, { blows: number; wind: number; show: number }> = {
  uncommon: { blows: 2, wind: 0, show: 1.05 },
  rare: { blows: 3, wind: 0, show: 1.05 },
  epic: { blows: 5, wind: 0.4, show: 1.5 },
  legendary: { blows: 8, wind: 0.8, show: 1.9 },
};

/** The most blows (and pieces shown) however much Forge All has to do. */
export const MOST_BLOWS = 6;
/** How long a piece takes from the rack to the anvil, or home again. */
export const FLY = 0.45;
/** Forge All: how long each piece hangs over the anvil. */
export const TOSS = 0.4;
/** Salvage: the piece is in the fire, and its gold is in the purse. */
export const MELT = 0.55;
const PAID = 1.3;

export interface Beats {
  /** When he starts to swing (until then he looks down at the work), and when
   *  each blow lands. Empty for salvage. */
  swing: number;
  hits: number[];
  /** How long he gathers himself for the last blow, and when he starts to. */
  wind: number;
  gather: number;
  /** It shows how it came out (salvage: the gold arrives). */
  reveal: number;
  /** What is on the anvil sets off for its alcove, and lands there. */
  home: number;
  landed: number;
  /** He can take another order; and he stops beaming (or shaking his head). */
  free: number;
  end: number;
}
export function beatsOf(kind: SmithActKind, count = 1, quality: ItemQuality = "rare"): Beats {
  if (kind === "salvage") return { swing: 0, hits: [], wind: 0, gather: 0, reveal: PAID, home: PAID, landed: PAID, free: PAID, end: PAID + 0.9 };
  const work = WORK[quality];
  const blows = kind === "montage" ? Math.min(MOST_BLOWS, Math.max(1, count)) : work.blows;
  const wind = kind === "montage" ? 0 : work.wind;
  const swing = FLY; // two copies have to reach the anvil first, and he has to look down at them
  const hits = Array.from({ length: blows }, (_, i) => swing + FIRST + GAP * i + (i === blows - 1 ? wind : 0));
  const last = hits[blows - 1];
  const reveal = last + COOL;
  const home = kind === "montage" ? last + TOSS : reveal + work.show;
  const landed = home + FLY;
  const free = Math.max(landed, last + TAIL);
  return { swing, hits, wind, gather: last - wind - (GAP - TOP), reveal, home, landed, free, end: free + 1.7 };
}
/** The quality of the work as he sets out on it. A masterwork is one by luck, so until it
 *  shows he works at it, and it glows, like the piece that was ordered. */
export function orderedQuality(act: Omit<SmithAct, "nonce">): ItemQuality | undefined {
  const key = act.outcome === "master" && act.fromKey ? nextItemKey(act.fromKey) : act.toKey;
  return key ? parseItemKey(key)?.quality : undefined;
}
/** What an act's own beats are. With motion reduced nothing is worth ten
 *  seconds of waiting, so everything takes as long as the plainest work. */
export function beatsFor(act: Omit<SmithAct, "nonce">, still = false): Beats {
  return beatsOf(act.kind, act.pieces?.length ?? act.count ?? 1, still ? "uncommon" : orderedQuality(act));
}
/** When the screen's reveal sound should play, in milliseconds. */
export const revealMs = (act: Omit<SmithAct, "nonce">, still = false): number => Math.round(beatsFor(act, still).reveal * 1000);

// --- between orders ---------------------------------------------------------

/** What he is about when he isn't swinging: at ease, looking down at the work,
 *  beaming, or shaking his head over a failure. */
export type Mood = "rest" | "look" | "glad" | "sorry";
const STEP: Record<Mood, number> = { look: 0, rest: 4, glad: 7, sorry: 0 };
/** Where his head is: a step along HEAD, and how many frames into a shake. */
export interface Neck {
  at: number;
  shake: number;
}
export const AT_REST: Neck = { at: STEP.rest, shake: 0 };
/** One frame later. His head moves a step at a time, whatever he turns to. */
export function turn(n: Neck, mood: Mood): Neck {
  if (n.shake > 0 && (mood === "sorry" ? n.shake < 32 : n.shake % 8 !== 0)) return { at: 0, shake: n.shake + 1 };
  if (mood === "sorry" && n.shake >= 32) return n;
  if (mood === "sorry" && n.at === 0) return { at: 0, shake: 1 };
  return { at: n.at + Math.sign(STEP[mood] - n.at), shake: 0 };
}
/** His frame at `t` seconds with his head so. He breathes at rest and beams up
 *  and down, but only once he has got there. */
export function neckFrame(n: Neck, t: number): number {
  if (n.shake > 0) return SHAKE[Math.floor(n.shake / 2) % SHAKE.length];
  if (n.at === STEP.glad) return Math.floor(t / 0.3) % 2 ? POSE.gladup : POSE.glad;
  if (n.at !== STEP.rest) return HEAD[n.at];
  if (t % 3.4 > 1.5 && t % 3.4 < 1.64) return POSE.blink;
  return Math.floor(t / 0.7) % 2 ? POSE.breath : POSE.rest;
}

/** Left to himself, `t` seconds after he last had something to do: the hammer
 *  stays on his shoulder, and now and then he glances at the anvil. */
export const idleMood = (t: number): Mood => (t % 9 > 5.2 && t % 9 < 6.7 ? "look" : "rest");
/** `a` seconds into a piece of work: his mood, or "swing" while strikeFrame has
 *  him. */
export function moodAt(kind: SmithActKind, beats: Beats, a: number, outcome: ForgeOutcome = "made"): Mood | "swing" {
  if (kind === "salvage") return a < MELT + 0.2 ? "look" : "glad";
  if (a < beats.swing) return "look";
  if (a < beats.hits[beats.hits.length - 1] + TAIL) return "swing";
  return cameOut(outcome) ? "glad" : "sorry";
}

/** Which of `all` to show coming off the anvil when there are more than he has
 *  blows for: spread over the whole run, ending on the last. */
export function pickPieces<T>(all: readonly T[]): T[] {
  if (all.length <= MOST_BLOWS) return [...all];
  return Array.from({ length: MOST_BLOWS }, (_, i) => all[Math.round(((i + 1) * all.length) / MOST_BLOWS) - 1]);
}

/** Which picture of the lantern, and of the candles, ten times a second. They
 *  gutter on their own. */
const LAMP = [0, 0, 4, 4, 0, 1, 1, 0, 2, 2, 0, 0, 1, 3, 1, 0, 0, 4, 2, 0];
const CANDLE = [0, 1, 1, 0, 2, 2, 4, 0, 0, 3, 3, 1, 0, 4, 4, 0, 2, 0, 3, 0];
export const lightsAt = (t: number): { fire: number; lamp: number; candle: number } => {
  const i = Math.floor(t * 10 + 1e-6) % 20;
  return { fire: i, lamp: LAMP[i], candle: CANDLE[i] };
};
