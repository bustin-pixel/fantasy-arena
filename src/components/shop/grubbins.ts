// ============================================================================
// What Grubbins is doing at any moment: breathing, blinking, tapping his
// fingers, grinning at a sale, and every few seconds flipping his coin. Pure
// functions of time, so the scene only paints when the answer changes.
// ============================================================================

/** The timeline is stepped at this rate; his frames were drawn for it. */
export const FPS = 20;
const LOOP = 8;
/** When in each loop the coin goes up, and for how many frames. */
const FLIP_AT = 6.2;
export const FLIP_FRAMES = 36;
/** How long he stays pleased. */
const CHEER = 1.7;

const REST = 0, BREATH = 1, BLINK = 2, EAR = 3, TAP_A = 4, TAP_B = 5, PLEASED_A = 6, PLEASED_B = 7;

export type Pose = { strip: "idle" | "flip"; frame: number };

const loop = (t: number) => ((t % LOOP) + LOOP) % LOOP;
/** The coin's frame at `t`, or -1 when it is in his fingers. */
const flipFrame = (t: number): number => {
  const f = Math.floor((loop(t) - FLIP_AT) * FPS);
  return f >= 0 && f < FLIP_FRAMES ? f : -1;
};

function idle(t: number): number {
  const u = loop(t);
  if ((u > 3.1 && u < 3.24) || (u > 4.62 && u < 4.76)) return BLINK;
  if ((u > 4.0 && u < 4.16) || (u > 4.3 && u < 4.42)) return EAR;
  if (u > 4.9 && u < 6.1) return [TAP_A, REST, TAP_B, REST][Math.floor((u - 4.9) / 0.11) % 4];
  return Math.floor(u / 0.95) % 2 ? BREATH : REST;
}

/** His pose at `t` seconds, given when his last cheer started. */
export function poseAt(t: number, cheerFrom: number): Pose {
  const cheering = (at: number) => at >= cheerFrom && at < cheerFrom + CHEER;
  if (cheering(t)) {
    return { strip: "idle", frame: Math.floor((t - cheerFrom) / 0.28) % 2 ? PLEASED_B : PLEASED_A };
  }
  const f = flipFrame(t);
  // A flip that would have begun mid-cheer is skipped, never joined half way.
  if (f >= 0 && !cheering(t - loop(t) + FLIP_AT)) return { strip: "flip", frame: f };
  return { strip: "idle", frame: f >= 0 ? REST : idle(t) };
}

/** When a cheer asked for at `t` really starts, given when the last one did: a
 *  coin already in the air is caught first. */
export const cheerStart = (t: number, lastFrom: number): number =>
  poseAt(t, lastFrom).strip === "flip" ? t - loop(t) + FLIP_AT + FLIP_FRAMES / FPS : t;

/** Pleased, whichever of the two grins it is. */
export const isPleased = (p: Pose): boolean => p.strip === "idle" && p.frame >= PLEASED_A;

/** Which of the lamps' 4 phases is showing (0 is the room as painted). */
export const lampPhase = (t: number): number => Math.floor(t * 7) % 4;

/** Glints on the coins and the vault wheel: [x, y, when in the loop]. */
const GLINTS: [number, number, number][] = [[17, 120, 2.2], [33, 116, 5.4], [98, 121, 3.9]];
/** The arm length (0-2) of each glint showing now, as [x, y, arm]. */
export function glintsAt(t: number): [number, number, number][] {
  return GLINTS.flatMap(([x, y, at]): [number, number, number][] => {
    const q = loop(t - at);
    if (q > 0.5) return [];
    return [[x, y, q < 0.12 || q > 0.38 ? 0 : q < 0.2 || q > 0.3 ? 1 : 2]];
  });
}
