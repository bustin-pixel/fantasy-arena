// ============================================================================
// ClawMarks — the boss of this run is near (data/dungeonRun: bossNearness), and it has
// been here: gouges in the floor before the far way, one or two when it is two floors
// off, and right across the room when it is behind the next gate. Cut in the floor's own
// colour, so they belong to whatever room this is. Presentation only.
// ============================================================================

import type { Vec2 } from "@/types";
import { inSpritePixels } from "@/engine/PixelPass";

/** 0 = nowhere near (or this is its lair), 2 = two floors on, 1 = behind the next gate. */
export type BossNear = 0 | 1 | 2;
type Ctx = CanvasRenderingContext2D;
type Rgb = readonly [number, number, number];

/** One swipe: where on the floor (from the far way's foot, field units), which way it was
 *  drawn (radians; 0 = to the right), how long, and how bent. */
interface Swipe {
  x: number;
  y: number;
  way: number;
  long: number;
  bend: number;
}
const FAR: readonly Swipe[] = [
  { x: 58, y: 66, way: 2.0, long: 46, bend: 5 },
  { x: -84, y: 98, way: 1.2, long: 34, bend: -4 },
];
const NEXT: readonly Swipe[] = [
  { x: 34, y: 44, way: 1.9, long: 54, bend: 6 },
  { x: -58, y: 62, way: 1.15, long: 56, bend: -6 },
  { x: 108, y: 104, way: 2.3, long: 46, bend: 5 },
  { x: -132, y: 142, way: 0.9, long: 42, bend: -5 },
  { x: 12, y: 138, way: 1.7, long: 60, bend: 7 },
];
/** Those that would lie in a river, a bog, the lava or a gutter: left out there. */
const WET: Record<string, { far?: readonly number[]; next?: readonly number[] }> = {
  wilds2: { far: [1], next: [3, 4] },
  overgrowth3: { next: [3] },
  deep_forge3: { next: [3] },
  shadow_pit3: { next: [4] },
};
/** The floor is seen from above and in front. */
const FLAT = 0.62;
const CLAWS = 4;
const APART = 7;

const ink = ([r, g, b]: Rgb, by: number): string => `rgb(${[r, g, b].map((v) => Math.round(Math.min(255, v * by))).join(",")})`;
const noise = (n: number): number => {
  const v = Math.sin(n * 127.1) * 43758.5453;
  return v - Math.floor(v);
};

/** Four claws dragged through the floor, in whole pixels round their middle. */
function carve(s: Swipe, tone: Rgb, k: number, seed: number): HTMLCanvasElement {
  const long = (s.long * k) | 0;
  const size = long + 40;
  const cv = document.createElement("canvas");
  cv.width = cv.height = size;
  const g = cv.getContext("2d")!;
  const [ux, uy] = [Math.cos(s.way), Math.sin(s.way) * FLAT];
  const [nx, ny] = [-Math.sin(s.way), Math.cos(s.way) * FLAT];
  const dabs: { x: number; y: number; w: number; p: number }[] = [];
  for (let c = 0; c < CLAWS; c++) {
    const off = (c - (CLAWS - 1) / 2) * APART;
    // The outer claws are shorter, and each sets in where it likes.
    const len = long * (c === 0 || c === CLAWS - 1 ? 0.72 : 1) * (0.88 + 0.2 * noise(seed + c));
    const from = -len / 2 + 5 * (noise(seed + c * 3.1) - 0.5);
    for (let i = 0; i <= len; i++) {
      const p = i / len;
      const bow = s.bend * Math.sin(p * Math.PI);
      const [a, b] = [from + i, off + bow];
      // Deep where it struck, and thinning out to where it let go.
      const w = p < 0.12 ? 2 : p < 0.62 ? 3 : p < 0.85 ? 2 : 1;
      dabs.push({ x: Math.round(size / 2 + ux * a + nx * b), y: Math.round(size / 2 + uy * a + ny * b), w, p });
    }
  }
  // Its raised lip catches the light, below and to the right; then the cut itself.
  g.fillStyle = ink(tone, 1.5);
  for (const d of dabs) if (d.p < 0.9) g.fillRect(d.x + 1, d.y + 1, d.w, d.w);
  g.fillStyle = ink(tone, 0.5);
  for (const d of dabs) g.fillRect(d.x, d.y, d.w, d.w);
  g.fillStyle = ink(tone, 0.2);
  for (const d of dabs) if (d.w > 1) g.fillRect(d.x, d.y, d.w - 1, d.w - 1);
  // What it tore out of there lies at the end of it.
  for (let i = 0; i < 9; i++) {
    const a = long / 2 + 2 + 10 * noise(seed + i * 5.3);
    const b = (noise(seed + i * 7.7) - 0.5) * APART * CLAWS;
    const [x, y] = [Math.round(size / 2 + ux * a + nx * b), Math.round(size / 2 + uy * a + ny * b)];
    const w = 1 + (i % 3 === 0 ? 1 : 0);
    g.fillStyle = ink(tone, 0.3);
    g.fillRect(x, y + 1, w + 1, w);
    g.fillStyle = ink(tone, 1.25);
    g.fillRect(x, y, w, w);
  }
  return cv;
}

/** What the marks need to know of the room. */
export interface Clawed {
  readonly room: string;
  readonly pixel: number;
  readonly scale: number;
  boss: BossNear;
  farFoot(): Vec2;
  toneAt(p: Vec2): [number, number, number];
}
const cut = new WeakMap<Clawed, { key: string; art: { at: Vec2; cv: HTMLCanvasElement }[] }>();

/** On the floor, under everybody. `k`: screen pixels to a sprite pixel. */
export function drawClawMarks(ctx: Ctx, k: number, stage: Clawed): void {
  if (!stage.boss) return;
  const per = stage.scale / k;
  const key = `${stage.boss}:${per.toFixed(3)}:${stage.pixel}`;
  let had = cut.get(stage);
  if (had?.key !== key) {
    const foot = stage.farFoot();
    const next = stage.boss === 1;
    const wet = WET[stage.room]?.[next ? "next" : "far"];
    had = {
      key,
      art: (next ? NEXT : FAR).flatMap((s, i) => {
        if (wet?.includes(i)) return [];
        const at = { x: foot.x + s.x, y: foot.y + s.y };
        return [{ at, cv: carve(s, stage.toneAt(at), per, i * 13 + stage.room.length) }];
      }),
    };
    cut.set(stage, had);
  }
  for (const { at, cv } of had.art) inSpritePixels(ctx, k, at.x, at.y, (g) => g.drawImage(cv, -(cv.width >> 1), -(cv.height >> 1)));
}
