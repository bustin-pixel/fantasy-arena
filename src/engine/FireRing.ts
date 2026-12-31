// ============================================================================
// FireRing — a way torn open in the air, with fire burning all round it.
//
// The imps come out of one: the Warlock's (engine/SummonFx) out of red fire, the
// Sealed Vault's (engine/EntranceVault) out of blue. One picture, two palettes.
//
// Painted pixel by pixel in whole sprite pixels: a black mouth, a white-hot rim,
// and flames that climb it. Every step of the loop is painted once and kept.
// Presentation only; pure drawings of their arguments.
// ============================================================================
import { canvas, clamp01, css, ease, hash, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

/** From the dark of the mouth to the white of the rim. */
export type Fire = readonly [Rgb, Rgb, Rgb, Rgb, Rgb, Rgb];
export const RED_FIRE: Fire = [[14, 5, 9], [98, 14, 16], [196, 42, 18], [246, 124, 28], [255, 202, 92], [255, 247, 220]];
export const BLUE_FIRE: Fire = [[4, 7, 20], [16, 38, 118], [26, 92, 222], [48, 172, 250], [150, 232, 255], [244, 253, 255]];

/** The mouth: half its width and height, and its middle above the feet. */
export const MOUTH = { rx: 13, ry: 19, up: 19 } as const;

const LOOP = 12;
const LICK_MS = 75;
const [W, H, CX, CY] = [64, 82, 32, 54];
/** How it tears open: a slit first, then wide, a bit too wide, and there. */
const TEAR: readonly (readonly [number, number])[] = [[0.08, 0.42], [0.22, 0.86], [0.55, 1.05], [0.88, 1], [1.12, 1.03], [1, 1]];

/** Soft noise on a grid that repeats every `py` rows, so that it can climb for ever. */
export function noise(x: number, y: number, py: number): number {
  const [x0, y0] = [Math.floor(x), Math.floor(y)];
  const [fx, fy] = [ease(x - x0), ease(y - y0)];
  const at = (i: number, j: number) => hash(i * 17.3 + (((j % py) + py) % py) * 5.9 + py);
  const top = at(x0, y0) + (at(x0 + 1, y0) - at(x0, y0)) * fx;
  const low = at(x0, y0 + 1) + (at(x0 + 1, y0 + 1) - at(x0, y0 + 1)) * fx;
  return top + (low - top) * fy;
}

function paint(fire: Fire, tear: number, step: number): HTMLCanvasElement {
  const { cv, c } = canvas(W, H);
  const [wide, high] = TEAR[tear];
  const rx = Math.max(1, MOUTH.rx * wide);
  const ry = MOUTH.ry * high;
  const turn = step / LOOP;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const dx = x + 0.5 - CX;
      const dy = y + 0.5 - CY;
      const e = Math.hypot(dx / rx, dy / ry);
      const r = Math.hypot(dx, dy) || 0.01;
      // How many pixels outside the rim (inside: less than nothing).
      const d = e > 0 ? r - r / e : -ry;
      let tone = -1;
      if (d < -0.9) {
        // The dark, with a slow whorl in it that brightens toward the fire.
        const whorl = Math.sin(2 * Math.atan2(dy / ry, dx / rx) - e * 6 + turn * TAU);
        tone = d > -2.2 ? 2 : d > -4 && whorl > -0.2 ? 1 : whorl > 0.86 && e > 0.3 ? 1 : 0;
      } else if (d < 0.9) {
        tone = noise(x * 0.5, y * 0.5 + turn * 4, 4) > 0.36 ? 5 : 4;
      } else {
        // It licks outward everywhere, and climbs where it can.
        const rise = Math.max(0, -dy / r);
        const n = 0.62 * noise(x * 0.3, y * 0.2 + turn * 4, 4) + 0.38 * noise(x * 0.62 + 40, y * 0.42 + turn * 8, 8);
        const tall = (1.4 + 3 * rise + (3.5 + 15 * rise) * Math.max(0, n - 0.3)) * Math.min(1, 0.35 + wide * 0.7);
        const heat = 1 - (d - 0.9) / tall;
        if (heat > 0) tone = heat > 0.8 ? 4 : heat > 0.5 ? 3 : heat > 0.22 ? 2 : 1;
      }
      if (tone < 0) continue;
      c.fillStyle = css(fire[tone]);
      c.fillRect(x, y, 1, 1);
    }
  }
  return cv;
}

const kept = new Map<Fire, (HTMLCanvasElement | undefined)[]>();
function art(fire: Fire, tear: number, step: number): HTMLCanvasElement {
  let all = kept.get(fire);
  if (!all) kept.set(fire, (all = []));
  return (all[tear * LOOP + step] ??= paint(fire, tear, step));
}

/** Which step of the tearing it stands at, `open` 0..1; -1 while it is shut. */
const tearOf = (open: number) => (open <= 0 ? -1 : Math.min(TEAR.length - 1, Math.floor(clamp01(open) * TEAR.length)));

/** The ring itself, feet on 0,0. `t` in ms keeps it burning. */
export function fireRing(c: Ctx, t: number, open: number, fire: Fire): void {
  const tear = tearOf(open);
  if (tear < 0) return;
  c.drawImage(art(fire, tear, ((Math.floor(t / LICK_MS) % LOOP) + LOOP) % LOOP), -CX, -MOUTH.up - CY);
}

/** Its light on the floor: patterned, not blended. */
export function fireLight(c: Ctx, open: number, fire: Fire): void {
  const q = clamp01(open);
  if (q <= 0) return;
  const [rx, ry] = [30 * q, 9.5 * q];
  for (let y = -Math.floor(ry); y <= ry; y++) {
    for (let x = -Math.floor(rx); x <= rx; x++) {
      const e = Math.hypot(x / rx, y / ry);
      if (e > 1 || (e > 0.5 && (x + y) & 1) || (e > 0.8 && (x & 3 || y & 1))) continue;
      c.fillStyle = `rgba(${fire[e < 0.36 ? 3 : 2].join(",")},${e < 0.36 ? 0.5 : 0.42})`;
      c.fillRect(x, y, 1, 1);
    }
  }
}

/** Sparks off the rim, from `from` until `until` (ms), and the last of the fire
 *  thrown out as it snaps shut at `shut`. */
export function fireSparks(c: Ctx, t: number, fire: Fire, seed: number, from: number, until: number, shut: number): void {
  for (let i = 0; i < 16; i++) {
    const born = from + (until - from) * hash(seed + i * 2.7);
    const s = (t - born) / (420 + 380 * hash(seed + i));
    if (s <= 0 || s >= 1) continue;
    const a = TAU * hash(seed + i * 7.1);
    const x = Math.cos(a) * (MOUTH.rx + 2 + 7 * s) + 2.5 * Math.sin(s * 7 + i);
    const y = -MOUTH.up + Math.sin(a) * MOUTH.ry - 30 * s;
    c.fillStyle = css(fire[s < 0.3 ? 5 : s < 0.6 ? 4 : s < 0.82 ? 3 : 2]);
    const z = i % 3 === 0 && s < 0.5 ? 2 : 1;
    c.fillRect(Math.round(x), Math.round(y), z, z);
  }
  const s = (t - shut) / 380;
  if (s <= 0 || s >= 1) return;
  for (let i = 0; i < 18; i++) {
    if (s > 0.55 + 0.45 * hash(seed + i * 9.7)) continue;
    const a = TAU * hash(seed + i * 5.3);
    const r = 4 + (18 + 16 * hash(seed + i)) * (1 - (1 - s) ** 2);
    c.fillStyle = css(fire[s < 0.25 ? 5 : s < 0.5 ? 4 : 3]);
    c.fillRect(Math.round(Math.cos(a) * r * 0.75), Math.round(-MOUTH.up + Math.sin(a) * r + 14 * s * s), i % 4 ? 1 : 2, 1);
  }
}
