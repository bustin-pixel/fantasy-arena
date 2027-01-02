// ============================================================================
// KingClings — the Fallen King does not go down at once (the user, 2026-12-29: "after he
// kneels he should be trying to hold on to the edges and then falls in").
//
// The floor gives way under him (engine/DemonFx) and he drops out of sight. A hand slams over
// the nearer edge, then the other; he hauls himself up to the shoulders and strains there. The
// stone breaks under his right hand. He hangs by the left, throws the right one over again,
// catches hold with his fingertips, and is dragged back, clawing. Then he lets go.
//
// The hole's nearer edge is a level lip where he holds it, because his picture is cut off there
// (tools/blender-sprites/demon/king_full, `demon_king_s_cling`). Presentation only.
// ============================================================================
import { cell, frameAt } from "@/engine/EntranceWilds";
import { DROPPED } from "@/engine/KingDrops";
import { css, hash, picture, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { CLAW_MARKS, CLING_HANDS } from "@/assets/demonPoints";

type Clip = readonly (readonly [frame: number, ms: number])[];
/** From the first hand on. */
const CLIP: Clip = [
  [0, 170], [1, 270], // the left hand
  [2, 210], [3, 110], [4, 520], // the right one; up
  [5, 170], [6, 170], [5, 170], [6, 170],
  [7, 170], [8, 520], // the stone breaks
  [9, 130], [10, 360], // once more
  [11, 180], [12, 180], [13, 380], [14, 150],
  [15, 1],
];
/** He is out of sight this long, in seconds since the floor gave way, before the first hand comes. */
const FIRST = DROPPED + 0.06;
const at = (step: number): number => FIRST + CLIP.slice(0, step).reduce((ms, [, d]) => ms + d, 0) / 1000;
/** Seconds since the floor gave way. */
export const LEFT_HAND = at(0);
export const RIGHT_HAND = at(2);
export const STONE_BREAKS = at(9);
export const CATCHES = at(12);
export const CLAWS = at(13);
export const LETS_GO = at(16);
export const HELD_ON = at(17);
/** Here he may be stopped, to say what he has to say (data/kingStory): up on both arms, and by his fingertips. */
export const HAULED_UP = at(5);
export const FINGERTIPS = at(13);
export type Hold = "edge" | "tips";
const STOPS: Record<Hold, { at: number; clip: Clip }> = {
  // He strains to get up, and gets no farther; he slips, and drags himself back.
  edge: { at: HAULED_UP, clip: [[5, 170], [6, 170], [4, 170], [6, 170], [5, 170], [4, 190]] },
  tips: { at: FINGERTIPS, clip: [[10, 620], [11, 210], [10, 940], [11, 170]] },
};
let hold: { on: Hold; since: number } | null = null;
/** So long he has hung there by now, all told. */
let hung = 0;
/** Stop him there, or let him go on from there. `now` in seconds. */
export function kingHangs(on: Hold | null, now: number): void {
  if (!on) hold = null;
  else if (hold?.on !== on) hold = { on, since: now };
}
/** Another fight. */
export const kingForgets = (): void => void ((hold = null), (hung = 0));
/** How far he is, so many seconds after the floor gave way: less whatever he has hung there. */
export function held(s: number): number {
  if (!Number.isFinite(s)) return s;
  if (hold) hung = s - STOPS[hold.on].at;
  return s - hung;
}
/** For what goes on round him meanwhile. */
export const hungFor = (): number => hung;
/** He is down there. */
export const LANDS = HELD_ON + 0.6;
/** The room shakes with it: `[when, how hard]`. */
export const JOLTS: readonly (readonly [number, number])[] = [[LEFT_HAND, 3], [RIGHT_HAND, 3], [STONE_BREAKS, 5], [CATCHES, 2], [LANDS, 6]];

/** Half the width of the lip, and how far it is under the middle of the hole (sprite px). */
export const LIP = { half: 58, low: 34 };

/** Which picture of him, so long after the floor gave way; null when there is none to see. */
export function clinging(s: number, now = 0): number | null {
  if (hold) {
    const { clip } = STOPS[hold.on];
    return frameAt(clip, ((now - hold.since) * 1000) % clip.reduce((ms, [, d]) => ms + d, 0));
  }
  return s < FIRST || s >= HELD_ON ? null : frameAt(CLIP, (s - FIRST) * 1000);
}
/** His ground point is at row 232 of 320 in these; `cell` puts row 312 on the floor. */
export function drawClinging(g: Ctx, frame: number, rim: (x: number) => number): void {
  const img = picture("demon_king_s_cling");
  // He is cut off level; where the edge is rough or broken out, there is more of him to see.
  if (img)
    for (let x = -LIP.half; x < LIP.half; x++) {
      const more = rim(x) - LIP.low + 1;
      if (more > 0) g.drawImage(img, frame * img.height + 160 + x, 231 + LIP.low, 1, 1, x, LIP.low, 1, more);
    }
  cell(g, "demon_king_s_cling", frame, 0, 0, 80);
}

const ROCK: Rgb[] = [[90, 80, 84], [58, 52, 56], [122, 112, 114]];
/** Grit and dust off the floor where a hand comes down or a stone goes: `[when, x, how much]`. */
const HITS = (): [number, number, number][] => [
  [LEFT_HAND, CLING_HANDS.left[0], 1], [RIGHT_HAND, CLING_HANDS.right[0], 1], [STONE_BREAKS, CLING_HANDS.right[0], 2], [CATCHES, CLING_HANDS.again[0], 1],
];
export function drawGrit(g: Ctx, s: number, seed: number): void {
  for (const [when, x, much] of HITS()) {
    const t = s - when;
    if (t < 0 || t > 0.9) continue;
    for (let i = 0; i < 9 * much; i++) {
      const q = t / (0.4 + 0.45 * hash(seed + i * 3 + x));
      if (q >= 1) continue;
      const out = (hash(seed + i * 7 + x) - 0.5) * (30 + 14 * much);
      const up = (8 + 16 * hash(seed + i * 5)) * 4 * q * (1 - q);
      const size = much > 1 && i % 4 === 0 ? 4 : i % 3 ? 1 : 2;
      g.fillStyle = css(ROCK[i % 3]);
      // What breaks off falls back into the hole; the rest is thrown over the floor.
      const y = LIP.low + (much > 1 && i % 2 === 0 ? 34 * q * q - 4 : 6 + 7 * hash(seed + i));
      if (much > 1 && i % 2 === 0 && y > LIP.low) continue;
      g.fillRect(Math.round(x + out * q), Math.round(y - up), size, size);
    }
  }
}
/** What his fingers leave in the floor. */
export function drawClawMarks(g: Ctx, s: number): void {
  const q = Math.max(0, Math.min(1, (s - CLAWS) / (at(15) - CLAWS)));
  if (q <= 0) return;
  for (const [x0, y0, x1, y1] of CLAW_MARKS)
    for (let i = 0, n = Math.max(1, Math.round((y0 - y1) * q)); i <= n; i++) {
      const p = i / Math.max(1, y0 - y1);
      const x = Math.round(x0 + (x1 - x0) * p);
      g.fillStyle = "#151013";
      g.fillRect(x, Math.round(y0 - i), 1, 1);
      g.fillStyle = "#7c7074";
      g.fillRect(x + 1, Math.round(y0 - i), 1, 1);
    }
}
/** The stone that breaks out of the edge under his right hand: how much lower the lip is there. */
export function bite(x: number, s: number): number {
  if (s < STONE_BREAKS) return 0;
  // (Its outer half: he catches hold again beside it.)
  const d = Math.abs(x - CLING_HANDS.right[0] + 9);
  return d > 10 ? 0 : Math.round((1 - (d / 11) ** 2) * 5 + hash(Math.floor(x / 3)) * 1.5);
}
