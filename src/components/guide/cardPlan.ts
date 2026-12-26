// ============================================================================
// The guide's card in the pixel look, worked out in art pixels: who is
// speaking on the left, their words on parchment to the right, the step dots
// and the button under those. Pure, so the specs can hold every line of every
// guide up against every window.
// ============================================================================

import type { Speaker } from "@/meta/guides";
import { textWidth, wrapText } from "@/components/pixel/font";

export const SPEAKER_NAME: Record<Speaker, string> = {
  archivist: "Archivist",
  grubbins: "Grubbins",
  smith: "The Smith",
};

// --- words ------------------------------------------------------------------

/** A run of letters in one ink; `name` is what `<b>` marked. */
export interface Run {
  s: string;
  name: boolean;
}
/** `<b>…</b>` marks a name; nothing else in the wording is parsed. */
const runsOf = (text: string): Run[] =>
  text
    .split(/<b>(.*?)<\/b>/g)
    .map((s, i) => ({ s, name: i % 2 === 1 }))
    .filter((r) => r.s);
export const plainText = (text: string): string => runsOf(text).map((r) => r.s).join("");

/** The wording broken into lines `max` art pixels wide, names still marked. */
export function richLines(text: string, max: number): Run[][] {
  const marks = runsOf(text).flatMap((r) => [...r.s].map(() => r.name));
  let at = 0;
  return wrapText(plainText(text), max).map((line) => {
    const out: Run[] = [];
    for (const ch of line) {
      const name = marks[at++];
      const last = out[out.length - 1];
      if (last?.name === name) last.s += ch;
      else out.push({ s: ch, name });
    }
    at++; // the space the line broke at
    return out;
  });
}

// --- the card ---------------------------------------------------------------

export const LINE = 9;
/** Rows the speaker's head stands over the top of the card. */
export const POP = 8;
/** The iron frame, and the shadow it throws one pixel outside itself. */
const EDGE = 4;
const SHADOW = 1;
export const ALCOVE = 50;
const GAP = 3;
/** Parchment round the words. */
const PAD = 5;
/** Rows of the board with the speaker's name on. */
export const BOARD = 13;
/** Low enough to stay a card, tall enough to show who is talking. */
const LEAST = 56;
const FOOT = 17;
/** Columns left beside the card, and the widest it gets. */
const BESIDE = 2;
const WIDEST = 246;
/** A path sign is drawn at half its size, its clear margin left off. */
export const SIGN = { w: 22, h: 29, left: 3, top: 2 };
const SIGN_GAP = 5;
/** Rows between one sign and the next. */
const SIGN_ROW = 5;

export interface Spot {
  x: number;
  y: number;
  w: number;
  h: number;
}
export interface CardPlan {
  /** The whole canvas, head and shadow included. */
  w: number;
  h: number;
  plate: Spot;
  alcove: Spot;
  sheet: Spot;
  lines: Run[][];
  /** Where the words start. */
  words: { x: number; y: number };
  signs: { y: number; lines: Run[][]; wordsAt: number }[];
  /** The row the dots and the button stand on; null when there are none. */
  foot: number | null;
}

export function cardPlan(view: number, text: string, signs: readonly string[], hasFoot: boolean): CardPlan {
  const w = Math.min(view - BESIDE * 2, WIDEST);
  const plate = { x: SHADOW, y: POP, w: w - SHADOW * 2, h: 0 };
  const alcove = { x: plate.x + EDGE, y: plate.y + EDGE, w: ALCOVE, h: 0 };
  const sheet = { x: alcove.x + ALCOVE + GAP, y: alcove.y, w: 0, h: 0 };
  sheet.w = plate.x + plate.w - EDGE - sheet.x;
  const room = sheet.w - PAD * 2;
  const lines = richLines(text, room);
  const words = { x: sheet.x + PAD, y: sheet.y + PAD };
  let y = words.y + lines.length * LINE;
  const listed = signs.map((s) => {
    const l = richLines(s, room - SIGN.w - SIGN_GAP);
    const h = Math.max(SIGN.h, l.length * LINE - 2);
    const at = { y: y + ((h - SIGN.h) >> 1) + 1, lines: l, wordsAt: y + ((h - (l.length * LINE - 2)) >> 1) + 1 };
    y += h + SIGN_ROW;
    return at;
  });
  const foot = hasFoot ? FOOT : 0;
  const inner = Math.max(y + PAD - 2 - sheet.y + foot, LEAST);
  alcove.h = inner;
  sheet.h = inner - foot;
  plate.h = inner + EDGE * 2;
  return {
    w, h: POP + plate.h + SHADOW, plate, alcove, sheet, lines, words, signs: listed,
    foot: hasFoot ? sheet.y + sheet.h + GAP - 1 : null,
  };
}
export const signWordsX = (p: CardPlan): number => p.words.x + SIGN.w + SIGN_GAP;

/** The button under the parchment. */
export const buttonWidth = (label: string): number => textWidth(label, "bold") + 18;
export const BUTTON = 14;

// --- the speaker ------------------------------------------------------------

/** One portrait on guides.png: a row a speaker, eight to a row. */
export const FACE = { w: 54, h: 74, row: { archivist: 0, grubbins: 1, smith: 2 } } as const satisfies { w: number; h: number; row: Record<Speaker, number> };
/** Pictures a second. */
export const FACE_FPS = 7;

/** How long someone is at it, saying `text`. */
export const talkFor = (text: string): number => Math.min(2.6, 0.5 + plainText(text).length * 0.018);

const FLAMES = [0, 1, 2, 3, 1, 0, 3, 2];
const TALK: Record<Speaker, readonly number[]> = {
  archivist: [1, 0, 1, 1, 0, 1, 0, 0], // his jaw
  grubbins: [4, 0, 5, 4, 3, 4, 0, 5],
  smith: [4, 0, 5, 0, 4, 4, 0, 5],
};
const BREATH = 1, BLINK = 2, BROW = 3;
/** The picture at `t` seconds. `flames` off holds the candle still. */
export function faceAt(who: Speaker, t: number, talking: boolean, flames = true): number {
  const n = Math.floor(t * FACE_FPS + 0.01);
  if (who === "archivist") return (flames ? FLAMES[n % 8] : 0) + (talking && TALK.archivist[n % 8] ? 4 : 0);
  if (talking) return TALK[who][n % 8];
  const u = n % 48;
  if (u === 19 || u === 33) return BLINK;
  if (who === "grubbins" ? u === 27 || u === 29 : u > 37 && u < 44) return BROW;
  return Math.floor(n / 7) % 2 ? BREATH : 0;
}
