// ============================================================================
// What a key's twists look like (engine/Twists). Presentation only.
//
//   Bodyguards      their own pictures at one and a half times the size, worked up here
//                   from the ordinary ones: every pixel of them is as big as anybody's.
//                   A pale line runs round them and round the boss they shield, and lights
//                   go from them to him; it is gone with the second of them.
//   Raging          he is redder.
//   Burning Ground  small flames on a scorched patch: they lick up, stand, and die down.
// ============================================================================
import type { PixelFrame } from "@/assets/imageSprites";
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { MARK_DEPTH } from "./BossMoves";
import { disc, flame } from "./EntranceBones";
import { inPixels, type Ctx } from "./EntrancePixels";
import { kept } from "./RuneFx";
import { FIRE_CATCHES, FIRE_R, FIRE_TICKS } from "./Twists";

/** From where a unit stands to the ground under its feet. */
const FEET = 26;
const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

// --- bigger ---------------------------------------------------------------------------

/** One and a half times as big and still pixel art: three pixels for each (edges kept
 *  sharp, as "Scale3x" does it), and of those every other one. */
export function grown(f: PixelFrame): PixelFrame {
  const n = f.cell;
  const big = (n * 3) / 2;
  const img = kept("grown", f, big, (c) => {
    c.drawImage(f.img, f.sx, 0, n, n, 0, 0, n, n);
    const a = new Uint32Array(c.getImageData(0, 0, n, n).data.buffer);
    const out = c.createImageData(big, big);
    const o = new Uint32Array(out.data.buffer);
    const at = (x: number, y: number): number => (x < 0 || y < 0 || x >= n || y >= n ? 0 : a[y * n + x]);
    for (let y = 0; y < big; y++) {
      for (let x = 0; x < big; x++) {
        const [px, py] = [Math.floor((x * 2) / 3), Math.floor((y * 2) / 3)];
        const [i, j] = [(x * 2) % 3, (y * 2) % 3];
        const e = at(px, py);
        const [b, d, f2, h] = [at(px, py - 1), at(px - 1, py), at(px + 1, py), at(px, py + 1)];
        let v = e;
        if (b !== h && d !== f2) {
          const [A, C, G, I] = [at(px - 1, py - 1), at(px + 1, py - 1), at(px - 1, py + 1), at(px + 1, py + 1)];
          if (j === 0) {
            if (i === 0) v = d === b ? d : e;
            else if (i === 1) v = (d === b && e !== C) || (b === f2 && e !== A) ? b : e;
            else v = b === f2 ? f2 : e;
          } else if (j === 1) {
            if (i === 0) v = (d === b && e !== G) || (d === h && e !== A) ? d : e;
            else if (i === 2) v = (b === f2 && e !== I) || (h === f2 && e !== C) ? f2 : e;
          } else if (i === 0) v = d === h ? d : e;
          else if (i === 1) v = (d === h && e !== I) || (h === f2 && e !== G) ? h : e;
          else v = h === f2 ? f2 : e;
        }
        o[y * big + x] = v;
      }
    }
    c.clearRect(0, 0, big, big);
    c.putImageData(out, 0, 0);
  });
  return { ...f, img, sx: 0, cell: big, ax: f.ax * 1.5, ay: f.ay * 1.5, authoredScale: 1.5 };
}

/** Where the crown of a head is in a doubled picture, in sprite pixels from the ground under it. */
const crowns = new WeakMap<object, Vec2>();
/** The same of everybody who wears one now, as it was last drawn (rareFx/prince sets the crown there). */
export const crownOf = new Map<string, Vec2>();
/** The head is over the feet, more or less: so far to either side it is looked for (a mace goes up beside it). */
const NEAR_HEAD = 9;

/** Twice as big, edges kept sharp ("Scale2x"): the Fallen Prince's champion. */
export function doubled(f: PixelFrame): PixelFrame {
  const n = f.cell;
  let head: Vec2 | null = null;
  const img = kept("doubled", f, n * 2, (c) => {
    c.drawImage(f.img, f.sx, 0, n, n, 0, 0, n, n);
    const a = new Uint32Array(c.getImageData(0, 0, n, n).data.buffer);
    const out = c.createImageData(n * 2, n * 2);
    const o = new Uint32Array(out.data.buffer);
    const at = (x: number, y: number): number => (x < 0 || y < 0 || x >= n || y >= n ? 0 : a[y * n + x]);
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        const e = at(x, y);
        const [b, d, g, h] = [at(x, y - 1), at(x - 1, y), at(x + 1, y), at(x, y + 1)];
        const i = y * 2 * n * 2 + x * 2;
        const edge = b !== h && d !== g;
        o[i] = edge && d === b ? d : e;
        o[i + 1] = edge && b === g ? g : e;
        o[i + n * 2] = edge && d === h ? d : e;
        o[i + n * 2 + 1] = edge && h === g ? g : e;
        if (e && !head && Math.abs(x - f.ax) <= NEAR_HEAD) {
          // (The middle of what is there in the rows below its highest spot.)
          let [sum, many] = [0, 0];
          for (let q = 0; q < 6; q++) for (let p = f.ax - NEAR_HEAD - 4; p <= f.ax + NEAR_HEAD + 4; p++) if (at(p, y + q)) [sum, many] = [sum + p, many + 1];
          head = { x: Math.round((sum / many - f.ax) * 2), y: (y - f.ay) * 2 };
        }
      }
    }
    c.clearRect(0, 0, n * 2, n * 2);
    c.putImageData(out, 0, 0);
  });
  if (head) crowns.set(img, head);
  return { ...f, img, sx: 0, cell: n * 2, ax: f.ax * 2, ay: f.ay * 2, authoredScale: 2 };
}
const bigger = (u: Unit, f: PixelFrame): PixelFrame => (!u.bulk ? f : u.bulk >= 2 ? doubled(f) : grown(f));

// --- ringed, and redder ---------------------------------------------------------------

const SHIELD = { line: [168, 216, 236], mote: "#dff4ff", glow: "rgba(150,210,236,0.28)" } as const;

/** The same picture with a pale line round it. */
function ringed(f: PixelFrame): PixelFrame {
  const n = f.cell;
  const img = kept("ringed", f, n, (c) => {
    c.drawImage(f.img, f.sx, 0, n, n, 0, 0, n, n);
    const px = c.getImageData(0, 0, n, n);
    const was = px.data.slice();
    const solid = (x: number, y: number): boolean => x >= 0 && y >= 0 && x < n && y < n && was[(y * n + x) * 4 + 3] > 127;
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        if (solid(x, y) || !(solid(x - 1, y) || solid(x + 1, y) || solid(x, y - 1) || solid(x, y + 1))) continue;
        px.data.set([...SHIELD.line, 255], (y * n + x) * 4);
      }
    c.putImageData(px, 0, 0);
  });
  return { ...f, img, sx: 0 };
}

function reddened(f: PixelFrame): PixelFrame {
  const n = f.cell;
  const img = kept("red", f, n, (c) => {
    c.drawImage(f.img, f.sx, 0, n, n, 0, 0, n, n);
    const px = c.getImageData(0, 0, n, n);
    const d = px.data;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] === 0) continue;
      const light = 0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2];
      d[i] = Math.min(255, d[i] * 0.7 + light * 0.55 + 14);
      d[i + 1] *= 0.68;
      d[i + 2] *= 0.68;
    }
    c.putImageData(px, 0, 0);
  });
  return { ...f, img, sx: 0 };
}

/** The picture of this one, as a twist makes it look. */
export function twisted(u: Unit, f: PixelFrame): PixelFrame {
  let out = bigger(u, f);
  if (u.state === "dead") return out;
  if (u.crowned) crownOf.set(u.uid, crowns.get(out.img) ?? { x: 0, y: -100 });
  if (u.raging) out = reddened(out);
  return u.guarded || u.shields ? ringed(out) : out;
}

// --- on the floor -----------------------------------------------------------------------

/** Where the flames of a fire stand, in parts of its radius, the farthest first. */
const FLAMES: readonly [x: number, y: number, size: number][] = [
  [-0.1, -0.72, 0.9], [0.52, -0.5, 1], [-0.62, -0.36, 1.1], [0.16, -0.14, 1.35], [0.78, 0.08, 0.9],
  [-0.34, 0.16, 1.4], [-0.8, 0.3, 0.8], [0.44, 0.4, 1.2], [-0.12, 0.72, 1],
];
const FIRE_INKS = { edge: "#a8300f", tip: "#e2601a", core: "#ffd66b" };
/** It dies down over the last so many ticks. */
const DIES = 14;
/** The fight is over, and with it the ticks: what still burns goes out by the clock. */
const GOES_OUT = { after: 0.4, over: 0.9 } as const;
let ticked = { tick: -1, at: 0 };
function burning(tick: number, now: number): number {
  if (tick !== ticked.tick || now < ticked.at) ticked = { tick, at: now };
  return 1 - clamp01((now - ticked.at - GOES_OUT.after) / GOES_OUT.over);
}

export function drawFires(ctx: Ctx, k: number, snap: BattleSnapshot, frac: number, now: number, ratio: number): void {
  const { fires } = snap;
  if (!fires?.length) return;
  const R = FIRE_R * ratio;
  const on = burning(snap.tick, now);
  if (on === 0) return;
  for (const f of [...fires].sort((a, b) => a.y - b.y)) {
    const t = f.t + frac;
    const up = clamp01(t / FIRE_CATCHES);
    const left = clamp01((FIRE_TICKS - t) / DIES) * on;
    const seed = Math.round(f.x * 3 + f.y);
    inPixels(ctx, { x: f.x, y: f.y + FEET }, k, (c) => {
      const r = R * (0.45 + 0.55 * up);
      disc(c, r * 1.12, r * 1.12 * MARK_DEPTH, `rgba(240,110,30,${0.13 * left})`);
      disc(c, r * 0.94, r * 0.94 * MARK_DEPTH, `rgba(24,12,8,${0.55 * Math.min(1, left * 2)})`);
      FLAMES.forEach(([x, y, size], i) => {
        // One after the other, from the middle out.
        const lit = clamp01(up * 1.6 - Math.hypot(x, y) * 0.6) * left;
        flame(c, Math.round(x * r), Math.round(y * r * MARK_DEPTH), now * 1000 + i * 37, seed + i, size * lit, FIRE_INKS);
      });
    });
  }
}

/** Lights that go from the bodyguards to him, on the floor. */
const MOTES = 5;
const MOTE_SEC = 1.1;
export function drawShielding(ctx: Ctx, k: number, units: readonly Unit[], now: number): void {
  for (const g of units) {
    if (!g.shields || g.state === "dead") continue;
    const boss = units.find((u) => u.uid === g.shields);
    if (!boss || boss.state === "dead") continue;
    for (let i = 0; i < MOTES; i++) {
      const p = (now / MOTE_SEC + i / MOTES) % 1;
      const at = { x: g.pos.x + (boss.pos.x - g.pos.x) * p, y: g.pos.y + (boss.pos.y - g.pos.y) * p + FEET };
      inPixels(ctx, at, k, (c) => {
        disc(c, 4, 2, SHIELD.glow);
        c.fillStyle = SHIELD.mote;
        c.fillRect(-1, -1, 2, 2);
      });
    }
  }
}
