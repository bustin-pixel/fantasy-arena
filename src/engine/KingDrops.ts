// ============================================================================
// KingDrops — the Fallen King loses his footing and falls (the user, 2026-12-29: "looks
// like he's not actively looking like he's actually falling": his kneeling picture used to
// slide down as it was).
//
// The stone under his knee goes first: he lurches, looks up, throws an arm out. Then the rest
// goes. He tips over with nothing under him, arms and cloak flying up, faster and faster; the
// sword goes its own way, end over end; the slabs he knelt on go with him. The last there is to
// see of him is a hand reaching up — and that hand comes down on the edge (engine/KingClings).
//
// Times in seconds since the floor gave way (`GIVES` in engine/DemonFx); before that they are
// below nought. Presentation only.
// ============================================================================
import { SWORD_LEAVES } from "@/assets/demonPoints";
import { hash, picture, type Ctx } from "@/engine/EntrancePixels";

/** The stone goes from under his knee; he sees it. */
export const SLIPS = -0.46;
const SEES = -0.24;
/** From when on each picture of his `fall` shows. */
const FRAMES = [SLIPS, SEES, 0, 0.14, 0.29, 0.44, 0.59, 0.76] as const;
/** Sprite px a second, each second: what it is for somebody 185 px and four metres tall. */
const PULL = 480;
/** Out of sight, his hand too. */
export const DROPPED = 1.02;
/** His hips rise so far in his pictures as he stretches out: he does not go up for it. */
const HIPS = [0, 0, 0, 5, 10, 14, 17, 21] as const;

export interface Drop {
  frame: number;
  /** How far down he is, in sprite px. */
  sink: number;
  gone: boolean;
}
export function drops(s: number): Drop | null {
  if (s < SLIPS) return null;
  let frame = 0;
  while (frame < FRAMES.length - 1 && s >= FRAMES[frame + 1]) frame++;
  return { frame, sink: s <= 0 ? 0 : HIPS[frame] + Math.round((PULL / 2) * s * s), gone: s >= DROPPED };
}

/** How far the hole is open: a piece of it under his knee first, then all of it at once. */
export const opened = (s: number): number =>
  s < SLIPS ? 0 : s < 0 ? 0.36 * Math.min(1, (s - SLIPS) / 0.09) : Math.min(1, 0.36 + (0.64 * s) / 0.14);

/** His sword, let go of as the floor goes: end over end, and sooner down than he is. */
export function drawSword(g: Ctx, s: number, dir8: number): void {
  const img = picture("demon_king_sword_fall");
  if (!img || s < 0 || s > 1) return;
  const n = img.height;
  const [x, y, way, first] = SWORD_LEAVES[dir8];
  const f = (((first + Math.floor(s / 0.1) * way) % 8) + 8) % 8;
  g.drawImage(img, f * n, 0, n, n, Math.round(x - way * 45 * s) - n / 2, Math.round(y - 55 * s + 300 * s * s) - n / 2, n, n);
}

/** The slabs he knelt on, tipping as they go: `[x, y, width, when, which way]`. */
const SLABS = [
  [-58, -8, 26, 0.02, 1], [-24, -20, 30, 0.07, -1], [14, -16, 28, 0.03, 1], [50, -6, 26, 0.09, -1],
  [-40, 12, 30, 0, -1], [-4, 14, 34, 0.05, 1], [34, 12, 28, 0.01, -1],
] as const;
export function drawSlabs(g: Ctx, s: number, seed: number): void {
  if (s < 0 || s > 0.9) return;
  for (const [x, y, w, when, way] of SLABS) {
    const t = Math.max(0, s - when);
    const down = Math.round((PULL * 0.5) * t * t);
    const tip = way * Math.min(0.75, t * 1.9);
    const deep = 7;
    for (let i = 0; i < w; i++) {
      const top = Math.round(y + down + (i - w / 2) * tip + (hash(seed + Math.floor(i / 3) + x) > 0.7 ? 1 : 0));
      const cut = i < 2 || i > w - 3 ? 2 : 0;
      g.fillStyle = "#0c0709";
      g.fillRect(x - w / 2 + i, top - 1 + cut, 1, deep + 8 - cut * 2);
      if (i === 0 || i === w - 1) continue;
      g.fillStyle = hash(x + Math.floor(i / 5)) > 0.5 ? "#6b6064" : "#5f5559";
      g.fillRect(x - w / 2 + i, top + cut, 1, deep - cut);
      g.fillStyle = "#352c30";
      g.fillRect(x - w / 2 + i, top + deep, 1, 5 - cut);
    }
  }
}
