// ============================================================================
// EntranceHand - how the King's Hand comes to the fight in front of the keep, and how the imps climb out of
// the ninth seal (drawn for engine/EntranceFx).
//
//   cloaked      he has been standing there since they came out of the gate, a stranger in a shut cloak. He
//                lifts his head, throws the cloak open, and the broken crown on his chest lights up.
//   out_of_rift  something dark in the light of the rift; then it is out of it, and flaps down.
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// ============================================================================
import type { SfxKey } from "@/audio/sfx";
import type { Vec2 } from "@/types";
import { getMoveFrame } from "@/assets/imageSprites";
import type { Stand } from "@/engine/EntranceGrove";
import { clamp01, ease, grit, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { FIRE } from "@/engine/rareFx/fire";

/** He looks up; the cloak goes; the crown burns; one dagger, and the other; he rolls his shoulders. */
const LOOKS_UP = 700;
export const CLOAK_GOES = 1900;
export const CROWN_BURNS = 2320;
const BLADES = 3000;
const READY = 3500;
export const CLOAK_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [
  [LOOKS_UP, "whispered"], [CLOAK_GOES, "rushBy"], [CROWN_BURNS, "grateGlows"], [CROWN_BURNS + 60, "fireWhoosh"], [BLADES, "knivesDrawn"],
];
const POSES: readonly (readonly [at: number, frame: number])[] = [
  [0, 0], [LOOKS_UP, 1], [LOOKS_UP + 180, 2], [LOOKS_UP + 360, 3], [CLOAK_GOES, 4], [CLOAK_GOES + 110, 5], [CLOAK_GOES + 220, 6], [CROWN_BURNS, 7],
  [BLADES, 8], [BLADES + 120, 9], [BLADES + 240, 10], [READY, 11], [READY + 200, 12], [READY + 420, 13],
];
/** He himself, in one of these pictures. */
export function strangerWaits(c: Ctx, frame = 0): void {
  const f = getMoveFrame("kings_hand", 0, "reveal", frame);
  if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.high ?? f.cell, -f.ax, -f.ay, f.cell, f.high ?? f.cell);
}
export function cloaked(t: number, tone: Rgb, seed: number): Stand {
  const frame = POSES.filter(([at]) => t >= at).pop()![1];
  const open = t - CLOAK_GOES;
  const burns = t - CROWN_BURNS;
  return {
    shake: burns > 0 && burns < 260 ? { x: 0, y: Math.floor(burns / 45) % 2 ? 2 : -1 } : { x: 0, y: 0 },
    under: (c) => {
      // Dust runs from under the cloak as it flies open; then the light of the brand lies on the floor.
      if (open > 60) grit(c, open - 60, { at: 0, y: 2, n: 14, colors: [tone, FIRE[0]], vx: 150, vy: 40, seed, spread: 22, lie: 200 });
    },
    body: (c) => {
      strangerWaits(c, frame);
      if (burns > 0) grit(c, burns, { at: 0, y: -62, n: 16, colors: [FIRE[3], FIRE[2], FIRE[1]], vx: 90, vy: 110, seed: seed + 5, spread: 8, lie: 160 });
    },
  };
}

/** So long it is only something dark in the light. */
const SEEN = 320;
export const OUT_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [[60, "heatHiss"], [SEEN, "leap"]];
/** Where it is between the rift and its place, how dark, and whether it is still inside. */
export function outOfRift(t: number, total: number, rift: Vec2, at: Vec2): { pos: Vec2; dark: number; inside: boolean } {
  const q = ease(clamp01((t - SEEN) / (total - SEEN)));
  return { pos: { x: rift.x + (at.x - rift.x) * q, y: rift.y + 1 + (at.y - rift.y - 1) * q }, dark: 0.92 * (1 - clamp01((t - 120) / (SEEN + 160))), inside: q < 0.3 };
}
