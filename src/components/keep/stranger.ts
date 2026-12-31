// ============================================================================
// The stranger beside the gate: his pictures (stranger.png, packed by
// tools/blender-sprites/keep/stranger.cjs), and what he does when. Leaning there he
// looks at his feet; now and then he lifts half a burnt face and throws the ninth seal
// into the air. KeepHome stands him at the wall, KeepStranger shows him close by.
// ============================================================================

import { ellipse, type Ctx } from "@/components/pixel/kit";

const CELL = { w: 36, h: 54 };
/** Where he stands in his picture, and the rows his shadow needs under it. */
export const GROUND = { x: 23, y: 53 };
export const STANDS = { w: CELL.w, h: CELL.h + 3 };
const ROW = { idle: 0, look: 1, toss: 2, go: 3 };
export type StrangerClip = keyof typeof ROW;
export type Shot = readonly [clip: StrangerClip, frame: number];
const LOOKS = 8;
const TOSSES = 10;
export const GOES = 12;
/** How many pictures each of them has. */
export const CLIPS: Readonly<Record<StrangerClip, number>> = { idle: 8, look: LOOKS, toss: TOSSES, go: GOES };

/** On Home's picture (columns of a phone's, as in KeepHome's SPOTS). */
export const AT_THE_GATE = { x: 131, y: 299 };

export function drawStranger(g: Ctx, art: HTMLImageElement | null, [clip, f]: Shot, x: number, foot: number): void {
  if (!art) return;
  // (Nothing is left of him to throw one.)
  if (clip !== "go" || f < 9) ellipse(g, x + 1, foot, 10, 2, "K", 2);
  g.drawImage(art, f * CELL.w, ROW[clip] * CELL.h, CELL.w, CELL.h, x - GROUND.x, foot - GROUND.y, CELL.w, CELL.h);
}

const SEALS = CELL.h * 4;
/** The ninth seal in the air, and on the floor (a glint runs over it now and then). */
export const drawSpinning = (g: Ctx, art: HTMLImageElement | null, f: number, x: number, y: number) => art && g.drawImage(art, (f % 6) * 24, SEALS, 24, 24, x - 12, y - 12, 24, 24);
export const drawLying = (g: Ctx, art: HTMLImageElement | null, t: number, x: number, y: number) => {
  const f = Math.floor(t * 10) % 22;
  if (art) g.drawImage(art, 144 + (f < 7 ? f : 0) * 32, SEALS, 32, 24, x - 16, y - 16, 32, 24);
};
export const drawBigSeal = (g: Ctx, art: HTMLImageElement | null, f: 0 | 1 | 2, x: number, y: number) => art && g.drawImage(art, f * 48, SEALS + 24, 48, 48, x - 24, y - 24, 48, 48);

/** Pictures a second. */
export const PACE = 8;
/** One round of it by the wall: looks at his feet, lifts his face, throws, looks down again. */
const DOWN = 64;
const UP = DOWN + LOOKS;
const HOLD = UP + 5;
const THROWN = HOLD + TOSSES;
const ROUND = THROWN + 4 + LOOKS;
export function leaning(t: number): Shot {
  const n = Math.floor(t * PACE + 0.01) % ROUND;
  if (n < DOWN) return ["idle", (n >> 1) % 8];
  if (n < UP) return ["look", n - DOWN];
  if (n < HOLD) return ["look", LOOKS - 1];
  if (n < THROWN) return ["toss", n - HOLD];
  return ["look", Math.min(LOOKS - 1, ROUND - 1 - n)];
}
/** Somebody talks to him: his face comes up and stays up, and he plays with it. */
const PLAYS = 34;
export function talking(a: number): Shot {
  const n = Math.floor(a * PACE + 0.01);
  if (n < LOOKS) return ["look", n];
  const p = (n - LOOKS) % PLAYS;
  return p >= PLAYS - TOSSES ? ["toss", p - (PLAYS - TOSSES)] : ["look", LOOKS - 1];
}

/** Paid: he throws it to you, stands up straight, and is gone in flames from the feet up. */
const LETS_GO = 5;
export const FLIES_AT = LETS_GO / PACE;
export const FLIES = 0.55;
export const GONE = (LETS_GO + GOES) / PACE;
export function leaving(a: number): Shot | null {
  const n = Math.floor(a * PACE + 0.01);
  if (n < LETS_GO) return ["toss", n];
  return n < LETS_GO + GOES ? ["go", n - LETS_GO] : null;
}
/** Where in his picture it leaves his hand. */
export const HAND = { x: -15, y: -46 };
