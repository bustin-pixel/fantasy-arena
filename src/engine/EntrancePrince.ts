// ============================================================================
// EntrancePrince - how the Fallen Prince and his court come in (drawn for engine/EntranceFx).
// The user picked every one of these (2026-12-29).
//
//   hell_portal  the Fallen Prince: the floor cracks in a star, falls in, fire erupts, and he rises up
//                out of it, slowly; it shuts under his feet
//   bat_cloud    the Blood Priestess: bats whirl into one tight cloud, scatter, and she stands there
//   fire_wall    the Shield Bearers: a line of flames before him; shields come through it first
//   blood_drop   the Blood Bats: a drop flies off his blade, trembles, and grows wings
//   tall_flame   the Court Jester: a flame out of the floor, a grin in it, and he steps out
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// ============================================================================
import type { SfxKey } from "@/audio/sfx";
import type { Vec2 } from "@/types";
import type { Stand } from "@/engine/EntranceGrove";
import { clamp01, dust, ease, grit, hash, lit, picture, type Ctx, type Rgb } from "@/engine/EntrancePixels";

type Clip = readonly (readonly [frame: number, ms: number])[];
const frameOf = (clip: Clip, t: number): number => {
  let ms = 0;
  for (const [f, d] of clip) if (t < (ms += d)) return f;
  return clip[clip.length - 1][0];
};
const still = { x: 0, y: 0 };

/** One frame of a strip of cells, `ax`, `ay` of it on the feet. */
function put(c: Ctx, name: string, w: number, h: number, ax: number, ay: number, f: number, x = 0, y = 0): void {
  const img = picture(name);
  if (img && f >= 0) c.drawImage(img, f * w, 0, w, h, Math.round(x) - ax, Math.round(y) - ay, w, h);
}

// --- the portal ------------------------------------------------------------------------------------

/** Cracks; the slabs fall; the fire; he rises; he stands on nothing, and it shuts under him; his eyes. */
const CRACKS = [0, 260, 520, 780] as const;
export const SLABS_FALL = 1080;
export const FIRE_ERUPTS = SLABS_FALL + 20;
export const PRINCE_RISES = 1750;
export const PRINCE_UP = 4150;
const SHUTS = 4250;
export const PRINCE_LOOKS = 4350;
const EACH = 115;
export const PORTAL_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [
  [0, "ventsCrack"], [520, "ventsCrack"], [SLABS_FALL, "floorGives"], [FIRE_ERUPTS + 120, "fireRoars"], [PRINCE_RISES, "heatRises"], [2900, "fireRoars"], [SHUTS, "slam"], [PRINCE_LOOKS, "grateGlows"],
];

function holeFrame(t: number): number {
  if (t < SLABS_FALL) return CRACKS.filter((at) => t >= at).length - 1;
  if (t < SLABS_FALL + 4 * EACH) return 4 + Math.floor((t - SLABS_FALL) / EACH);
  if (t < SHUTS) return 8 + (Math.floor(t / 110) % 4);
  return Math.min(19, 12 + Math.floor((t - SHUTS) / 130));
}
function fireFrame(t: number): number {
  if (t < SLABS_FALL) return -1;
  if (t < SLABS_FALL + 4 * EACH) return Math.floor((t - SLABS_FALL) / EACH);
  if (t < SHUTS) return 4 + (Math.floor(t / 85) % 8);
  const f = 12 + Math.floor((t - SHUTS) / 130);
  return f > 15 ? -1 : f;
}
/** From sunk head and shut eyes to the way he always stands. */
const RISEN: Clip = [[4, 150], [5, 220], [6, 110], [7, 110], [8, 150], [9, 200], [10, 140], [11, 1]];
/** How far down he still is, sprite px, and which picture. */
const DEEP = 128;
/** Half of the hole. */
const [HOLE_X, HOLE_Y] = [66, 24];
export function hellPortal(t: number, tone: Rgb, seed: number): Stand {
  const [hole, fire] = [holeFrame(t), fireFrame(t)];
  const up = clamp01((t - PRINCE_RISES) / (PRINCE_UP - PRINCE_RISES));
  const down = Math.round(DEEP * (1 - (0.65 * up + 0.35 * ease(up))));
  const rise = t < PRINCE_LOOKS ? Math.floor(t / 110) % 4 : frameOf(RISEN, t - PRINCE_LOOKS);
  const rumbles = (t > SLABS_FALL && t < SLABS_FALL + 620) || (t > SHUTS && t < SHUTS + 200);
  return {
    shake: rumbles ? { x: 0, y: Math.floor(t / 45) % 2 ? 3 : -2 } : t < SLABS_FALL && Math.floor(t / 260) * 260 + 90 > t ? { x: Math.floor(t / 45) % 2 ? 1 : -1, y: 0 } : still,
    under: (c) => put(c, "prince_portal", 224, 112, 112, 60, hole),
    body: (c) => {
      put(c, "prince_portal_fire", 224, 224, 112, 190, fire);
      const img = picture("demon_prince_s_rise");
      if (img && t > PRINCE_RISES) {
        const n = img.height;
        const foot = n - 24;
        // Nothing of him is seen lower than the near edge of the hole.
        for (let x = 0; x < n; x += 2) {
          const off = (x + 1 - n / 2) / HOLE_X;
          const rim = down <= 0 ? 24 : Math.abs(off) >= 1 ? 0 : Math.round(HOLE_Y * Math.sqrt(1 - off * off));
          const rows = Math.min(n, foot - down + rim);
          if (rows > 0) c.drawImage(img, rise * n + x, 0, 2, rows, x - n / 2, down - foot, 2, rows);
        }
      }
      put(c, "prince_portal_front", 224, 112, 112, 60, hole);
      put(c, "prince_portal_fire_front", 224, 224, 112, 190, fire);
      for (const at of CRACKS) grit(c, t, { at, n: 8, colors: [lit(tone, 1.5), lit(tone, 0.9), [245, 130, 31]], vx: 110, vy: 90, seed: seed + at, spread: 34, lie: 500 });
      grit(c, t, { at: SLABS_FALL + 200, n: 34, colors: [lit(tone, 1.4), lit(tone, 0.8), [255, 196, 92], [196, 66, 16]], vx: 210, vy: 230, seed, spread: 46, lie: 700 });
      dust(c, t, { at: SHUTS + 60, n: 14, r: 70, color: lit(tone, 1.5), seed, life: 700 });
    },
  };
}

// --- the Blood Priestess ------------------------------------------------------------------------------

const WHIRL: Clip = [[0, 170], [1, 150], [2, 150], [3, 150], [4, 100], [5, 100], [6, 100], [4, 100], [5, 100], [6, 100], [7, 190], [8, 90], [9, 90], [10, 100], [11, 190], [12, 160], [13, 1]];
export const BATS_SCATTER = 1410;
export const CLOUD_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [[0, "takesWing"], [420, "takesWing"], [820, "takesWing"], [BATS_SCATTER, "fiendCries"], [BATS_SCATTER + 60, "takesWing"]];
export const batCloud = (t: number): Stand => ({ shake: still, under: () => {}, body: (c) => put(c, "blood_priestess_s_enter", 160, 160, 80, 148, frameOf(WHIRL, t)) });

// --- the Shield Bearers ----------------------------------------------------------------------------------

/** The flames stand; he is through them; they go out. */
const [WALL_UP, WALKS, WALL_DOWN] = [460, 640, 1480] as const;
export const WALL_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [[0, "fireLane"], [WALKS + 220, "anvil"], [WALKS + 640, "slam"]];
/** The tall flames at the back of his portal burn in a line of their own: from where to where in their cell. */
const LINE = { from: 40, to: 184, foot: 180 };
/** `half`: which half of the line is his (-1 the left one, 1 the right); `gap`: px from him to the middle of it. */
export function fireWall(t: number, half: -1 | 1, gap: number, seed: number): Stand {
  const f = Math.max(0, Math.min(7, Math.floor((t - WALKS) / 105)));
  // From just behind the line to a step before it.
  const step = Math.round(-16 + 16 * clamp01((t - WALKS) / 760));
  const flames = (c: Ctx): void => {
    const img = picture("prince_portal_fire");
    if (!img) return;
    const n = t < WALL_UP ? Math.min(3, 1 + Math.floor((t * 3) / WALL_UP)) : t < WALL_DOWN ? 4 + (Math.floor(t / 85) % 8) : 12 + Math.floor((t - WALL_DOWN) / 110);
    if (n > 15) return;
    const mid = (LINE.from + LINE.to) / 2;
    // It spreads from the middle to both ends.
    const wide = Math.round(((LINE.to - LINE.from) / 2) * clamp01(t / (WALL_UP * 0.8)));
    const [x0, x1] = half < 0 ? [mid - wide, mid] : [mid, mid + wide];
    if (x1 > x0) c.drawImage(img, n * 224 + x0, 0, x1 - x0, LINE.foot, Math.round(-half * gap + x0 - mid), -LINE.foot - 6, x1 - x0, LINE.foot);
  };
  const him = (c: Ctx): void => put(c, "shield_bearer_s_enter", 120, 120, 60, 108, f, 0, step);
  return {
    shake: still,
    under: () => {},
    body: (c) => {
      if (t > WALKS && t < WALKS + 230) him(c);
      flames(c);
      if (t >= WALKS + 230) him(c);
      grit(c, t, { at: WALKS + 230, y: -20, n: 12, colors: [[255, 196, 92], [245, 130, 31], [196, 66, 16]], vx: 70, vy: 90, seed, spread: 16 });
    },
  };
}

// --- a Blood Bat ---------------------------------------------------------------------------------------------

const FLIES = 420;
export const DROP_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [[0, "bloodFlung"], [FLIES + 260, "slimeSquish"]];
/** `from`: the point of his sword, from where it will hang. */
export function bloodDrop(t: number, total: number, from: Vec2): Stand {
  const q = clamp01(t / FLIES);
  const grows = Math.max(0, Math.min(7, Math.floor(((t - FLIES) * 8) / Math.max(1, total - FLIES))));
  return {
    shake: still,
    under: () => {},
    body: (c) => {
      const [x, y] = [from.x * (1 - q), (from.y + 34) * (1 - q) - 26 * Math.sin(Math.PI * q)];
      if (q < 1) {
        // Three little ones run after it.
        for (let i = 3; i > 0; i--) {
          const p = clamp01(q - i * 0.07);
          c.fillStyle = i === 1 ? "#c01f2a" : "#7a0f18";
          c.fillRect(Math.round(from.x * (1 - p)), Math.round((from.y + 34) * (1 - p) - 26 * Math.sin(Math.PI * p)) - 35, 2, 2);
        }
        c.fillStyle = "#4a090f";
        c.fillRect(Math.round(x) - 2, Math.round(y) - 37, 5, 5);
        c.fillStyle = "#c01f2a";
        c.fillRect(Math.round(x) - 1, Math.round(y) - 36, 3, 3);
      } else put(c, "blood_bat_s_enter", 80, 80, 40, 72, grows);
    },
  };
}

// --- the Court Jester ---------------------------------------------------------------------------------------------

export const FLAME_BEATS: readonly (readonly [ms: number, sound: SfxKey])[] = [[0, "heatHiss"], [140, "fireWhoosh"], [430, "jesterLaughs"]];
const GRINS: Clip = [[0, 130], [1, 90], [2, 90], [3, 120], [4, 230], [5, 90], [6, 100], [7, 130], [8, 130], [9, 170], [10, 90], [11, 1]];
export const tallFlame = (t: number, seed: number): Stand => ({
  shake: still,
  under: () => {},
  body: (c) => {
    put(c, "court_jester_s_enter", 80, 80, 40, 72, frameOf(GRINS, t));
    grit(c, t, { at: 130, n: 8, colors: [[255, 196, 92], [196, 66, 16]], vx: 50, vy: 120, seed: seed + hash(seed), spread: 6 });
  },
});
