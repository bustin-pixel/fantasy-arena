// ============================================================================
// EntranceGiant — how the Chained Giant and his demons come in (drawn for
// engine/EntranceFx). The user picked every one of these (2026-12-29).
//
//   climb        the Chained Giant: it is quiet; then a hand slams over the edge, and the other;
//                the edge breaks out under them, and he hauls himself up
//   over_edge    the Ash Crawler: black hands, a face, and it is over the edge of the rift
//   rift_sparks  the Lost Soul: one spark out of the fire grows a face
//   two_fists    the Pit Brute: two stone fists come up through the floor, and he after them
//   lava_pool    the Lava Spitter: the floor melts, two eyes look out of it
//
// Pure drawings of their time `t` (ms), in whole sprite pixels round the feet.
// ============================================================================
import type { SfxKey } from "@/audio/sfx";
import type { Vec2 } from "@/types";
import type { Stand } from "@/engine/EntranceGrove";
import { cell } from "@/engine/EntranceWilds";
import { clamp01, dust, grit, hash, lit, type Rgb } from "@/engine/EntrancePixels";

type Clip = readonly (readonly [frame: number, ms: number])[];
export const CLIMB: Clip = [
  [0, 220], [1, 560], [2, 520], [3, 220], [4, 600], [5, 820],
  [6, 260], [7, 320], [8, 400], [9, 380], [10, 360], [11, 420], [12, 520], [13, 600],
  [14, 340], [15, 440], [16, 340], [17, 340], [18, 360], [19, 400],
  [20, 280], [21, 230], [22, 230], [21, 230], [22, 230], [21, 230], [22, 250], [23, 300],
];
const startOf = (clip: Clip, f: number): number => clip.slice(0, clip.findIndex(([n]) => n === f)).reduce((ms, [, d]) => ms + d, 0);
/** One hand, the other; the edge goes; they come down farther out; his eyes; his shoulders; his chest; the roar. */
export const SLAMS = [startOf(CLIMB, 1), startOf(CLIMB, 4), startOf(CLIMB, 7), startOf(CLIMB, 8)] as const;
export const EDGE_GOES = startOf(CLIMB, 6);
export const EYES_BURN = startOf(CLIMB, 13);
export const HAULS = [startOf(CLIMB, 5), startOf(CLIMB, 9), startOf(CLIMB, 16), startOf(CLIMB, 18)] as const;
export const GIANT_ROARS = startOf(CLIMB, 21);

type Beats = readonly (readonly [ms: number, sound: SfxKey])[];
const sorted = (beats: Beats): Beats => [...beats].sort((a, b) => a[0] - b[0]);
export const CLIMB_BEATS: Beats = sorted([
  ...SLAMS.map((at) => [at, "handSlams"] as const), ...HAULS.map((at) => [at, "giantHauls"] as const),
  [EDGE_GOES, "floorGives"], [EYES_BURN, "grateGlows"], [GIANT_ROARS, "giantRoars"],
]);
export const CRAWLS_BEATS: Beats = [[0, "ankleHeld"], [420, "crawls"], [820, "crawls"]];
export const SPARKS_BEATS: Beats = [[200, "heatHiss"], [1150, "fireWhoosh"]];
export const BRUTE_BEATS: Beats = [[0, "ventsCrack"], [260, "slam"], [560, "slam"], [1000, "handSlams"], [1350, "roar"], [2300, "slam"]];
export const POOL_BEATS: Beats = [[0, "ventsCrack"], [900, "heatHiss"], [1250, "slimeSquish"]];

// -- the drawings -------------------------------------------------------------------------------

const frameOf = (clip: Clip, t: number): number => {
  let ms = 0;
  for (const [f, d] of clip) if (t < (ms += d)) return f;
  return clip[clip.length - 1][0];
};
/** Which picture of his climb it is (engine/RiftFx puts it on the lip). */
export const giantClimbs = (t: number): number => frameOf(CLIMB, t);

const EMBERS = ["#fff4d6", "#ffc45c", "#f5821f", "#c44210", "#68180c"];
const still = { x: 0, y: 0 };

/** Over the edge. `edge`: how far down from its feet the lip is (sprite px; it is up, so below 0). In its
 *  pictures that is 14 rows over the feet; it crawls the rest of the way in the last of them. */
const CRAWLS: Clip = [[0, 230], [1, 260], [2, 130], [3, 110], [4, 110], [5, 100], [6, 90], [7, 90], [8, 90], [9, 90]];
export function overEdge(t: number, edge: number): Stand {
  const f = frameOf(CRAWLS, t);
  const on = f < 7 ? 0 : clamp01((t - 940) / 330);
  return {
    shake: still,
    under: () => {},
    body: (c) => {
      cell(c, "ash_crawler_s_enter", f, 0, 0, Math.round((edge + 14) * (1 - on)) + 8);
      // Ash runs off its hands and its back.
      for (const at of [20, 260, 560, 780]) grit(c, t, { at, y: edge + 2, n: 9, colors: ASH, vx: 26, vy: 34, g: 260, seed: at, spread: 20, lie: 200 });
    },
  };
}
const ASH: Rgb[] = [[122, 114, 112], [92, 86, 86], [152, 144, 140]];

/** Sparks fly up out of the rift, `from` there (sprite px from its feet). Most of them go out; one hangs in the air, and grows a face. */
export const FACE_AT = 830;
export function riftSparks(t: number, from: Vec2, seed: number): Stand {
  const HANGS = -28;
  return {
    shake: still,
    under: () => {},
    body: (c) => {
      for (let i = 0; i < 9; i++) {
        const own = i === 0;
        const s = (t - (own ? 0 : 60 * i)) / (own ? FACE_AT : 420 + 260 * hash(seed + i));
        if (s <= 0 || s >= 1) continue;
        const to = own ? { x: 0, y: HANGS } : { x: (hash(seed + i * 3) - 0.5) * 150, y: from.y * 0.4 - 90 * hash(seed + i * 5) };
        for (let j = 0; j < (own ? 9 : 4); j++) {
          const q = s - j * 0.022;
          if (q <= 0) continue;
          const e = 1 - (1 - q) ** 2;
          const x = from.x + (to.x - from.x) * e + (own ? 7 : 4) * Math.sin(q * 9 + i);
          const y = from.y + (to.y - from.y) * e - 60 * Math.sin(Math.PI * q) * (own ? 1 : 0.6);
          const z = own ? (j < 2 ? 4 : j < 5 ? 3 : 2) : j ? 1 : 2;
          c.fillStyle = EMBERS[Math.min(4, Math.floor(j / 2) + (own ? 0 : Math.floor(q * 3)))];
          c.fillRect(Math.round(x - z / 2), Math.round(y - z / 2), z, z);
        }
      }
      if (t >= FACE_AT) cell(c, "lost_soul_s_enter", Math.min(9, Math.floor((t - FACE_AT) / 77)));
    },
  };
}

/** Two fists through the floor, and he after them. The hole is in his pictures; afterwards it closes (`pit_brute_hole`). */
const FISTS: Clip = [[0, 260], [1, 160], [2, 140], [3, 180], [4, 260], [5, 240], [6, 220], [7, 200], [8, 180], [9, 180], [10, 160], [11, 150], [12, 130], [13, 140]];
export function twoFists(t: number, tone: Rgb, seed: number): Stand {
  const f = frameOf(FISTS, t);
  const hit = (at: number): boolean => t > at && t < at + 170;
  return {
    shake: hit(260) || hit(560) || hit(1000) || hit(2300) ? { x: 0, y: Math.floor(t / 45) % 2 ? 2 : -1 } : still,
    under: () => {},
    body: (c) => {
      cell(c, "pit_brute_s_enter", f, 0, 0, 8);
      const stones = [lit(tone, 1.5), lit(tone, 1.1), lit(tone, 0.8)];
      for (const [at, n, x] of [[260, 24, -26], [560, 24, 26], [1000, 14, 0]] as const) {
        dust(c, t, { at, x, n: 9, r: 26, color: lit(tone, 1.6), seed: seed + at, life: 620 });
        grit(c, t, { at, x, n, colors: stones, vx: 90, vy: 150, seed: seed + at, spread: 18, lie: 900 });
      }
    },
  };
}
/** The floor melts; two eyes look out of it. It too closes after him (`lava_spitter_pool`). */
const POOL: Clip = [[0, 200], [1, 190], [2, 190], [3, 330], [4, 300], [5, 130], [6, 110], [7, 100], [8, 90], [9, 90], [10, 90], [11, 80]];
export function lavaPool(t: number): Stand {
  return { shake: still, under: () => {}, body: (c) => cell(c, "lava_spitter_s_enter", frameOf(POOL, t), 0, 0, 4) };
}
