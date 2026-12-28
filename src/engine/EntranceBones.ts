// ============================================================================
// EntranceBones — the Bonefields' three grand entrances (see EntranceFx).
//
//   gatherAt   the Abomination: which picture, which holes, when the room jolts
//   boneRite   the Bonecaller: bones rise and circle, he fades up inside them
//   darkRite   the Lich: a circle of runes, a black pool, and he rises from it
//
// Each is a pure function of the time since it began (ms). The rites are laid
// out in sprite pixels round the point between his feet, and use the unit's own
// approved pictures: nothing about how he looks is decided here.
// ============================================================================
import { getAttackFrame, getPixelFrame, type PixelFrame } from "@/assets/imageSprites";
import type { Vec2 } from "@/types";
import { canvas, clamp01, ease, grit, hash, shadow, TAU, type Ctx } from "@/engine/EntrancePixels";

// -- the Abomination --------------------------------------------------------

/** The strip's cell, and the row of its feet (tools/.../entrances/enter.py). */
export const GATHER_CELL = 240;
export const GATHER_FEET = 170;
/** The ground stirs first. Then: picture, ms. */
const LEAD = 370;
const PIECES = [
  [0, 260], // a fist comes up
  [1, 200],
  [2, 300], // it drags its own shoulder out; the back stirs, the hook
  [3, 260],
  [4, 360], // the head looks about
  [5, 260], // he sits up, the threads pull
  [6, 240],
  [7, 280], // the big arm is on
  [8, 260],
  [9, 300], // he feels for his head
  [10, 220],
  [11, 200],
  [12, 260], // pressed down
  [13, 170], // and bellows
  [14, 170],
  [13, 170],
  [14, 170],
  [15, 150],
];
const pieceAt = (frame: number) => {
  let t = LEAD;
  for (const [f, d] of PIECES) {
    if (f === frame) return t;
    t += d;
  }
  return t;
};
/** A hole per piece: where, how wide, when it starts to open, how long that
 *  takes, and the picture from which nothing stands in it any more. */
const HOLES = [
  { x: -60, y: -16, size: 1.15, at: 0, dur: LEAD, until: 2 },
  // (its slabs stand before him only between the two heads that lie there)
  { x: 2, y: -17, size: 1.9, at: pieceAt(0) + 60, dur: 380, until: 7, clear: [-15, 16] },
  { x: 58, y: -15, size: 0.8, at: pieceAt(1), dur: 180, until: 4 },
  { x: -29, y: 5, size: 0.7, at: pieceAt(2) + 60, dur: 230, until: 4 },
  { x: 26, y: 7, size: 0.62, at: pieceAt(3), dur: 250, until: 5 },
];

export const GATHER = {
  grit: [
    { at: LEAD, x: -60, y: -18, n: 20, vx: 66, vy: 150, seed: 3, spread: 10, lie: 600 },
    { at: pieceAt(2), x: 2, y: -20, n: 24, vx: 80, vy: 120, seed: 11, spread: 26, lie: 600 },
    { at: pieceAt(2), x: 58, y: -16, n: 9, vx: 40, vy: 100, seed: 17, spread: 7, lie: 400 },
    { at: pieceAt(3), x: -29, y: 3, n: 8, vx: 36, vy: 80, seed: 23, spread: 7, lie: 400 },
    { at: pieceAt(4), x: 26, y: 5, n: 7, vx: 34, vy: 76, seed: 29, spread: 6, lie: 400 },
    { at: pieceAt(5), x: 2, y: -14, n: 14, vx: 70, vy: 90, seed: 31, spread: 28, lie: 400 },
  ],
  dust: [
    { at: LEAD, x: -60, y: -16, r: 22, seed: 5 },
    { at: pieceAt(1) + 40, x: -46, y: 0, n: 6, r: 16, seed: 9 },
    { at: pieceAt(2), x: 2, y: -16, n: 9, r: 40, seed: 12, life: 620 },
    { at: pieceAt(7), x: -44, y: 0, n: 7, r: 22, seed: 19 },
    { at: pieceAt(13), x: 0, y: -2, n: 14, r: 58, seed: 27, life: 620 },
  ],
};

const JOLTS = [
  [LEAD, 100],
  [pieceAt(7), 130],
  [pieceAt(13), 420],
];

export function gatherAt(t: number): {
  /** −1 while only the ground stirs. */
  frame: number;
  holes: { x: number; y: number; size: number; q: number; stir: number; inside: boolean; clear?: number[] }[];
  shake: Vec2;
} {
  let u = t - LEAD;
  let i = 0;
  while (i < PIECES.length - 1 && u >= PIECES[i][1]) u -= PIECES[i++][1];
  const frame = t < LEAD ? -1 : PIECES[i][0];
  const beat = Math.floor(t / 60) % 2;
  return {
    frame,
    holes: HOLES.map((h) => {
      const s = (t - h.at) / h.dur;
      return {
        x: h.x,
        y: h.y,
        size: h.size,
        q: s <= 0 ? 0 : s < 1 ? 0.4 * s : s < 1.3 ? 0.75 : 1,
        stir: s > 0 && s < 1 ? beat : 0,
        inside: frame < h.until,
        clear: frame > 2 ? h.clear : undefined,
      };
    }),
    shake: JOLTS.some(([at, dur]) => t >= at && t < at + dur) ? { x: beat, y: 1 - beat } : { x: 0, y: 0 },
  };
}

// -- his own pictures, taken apart ------------------------------------------

export interface Rite {
  /** On the ground, his body with what is behind and before it, over all. */
  under: (c: Ctx) => void;
  body: (c: Ctx) => void;
  over: (c: Ctx) => void;
}

/** One picture of his attack. */
const swing = (id: string, i: number) => getAttackFrame(id, 0, i);
const stand = (id: string, t: number) => getPixelFrame(id, 0, "idle", (t / 1100) % 1);

type Pixel = (x: number, y: number, d: Uint8ClampedArray, at: number) => void;
const work = new Map<string, { cv: HTMLCanvasElement; c: Ctx }>();
/** His picture with every pixel passed through `f`; x and y count from his feet. */
function through(f: PixelFrame, id: string, change: Pixel): HTMLCanvasElement {
  const N = f.cell;
  let w = work.get(id);
  if (!w || w.cv.width !== N) work.set(id, (w = canvas(N, N)));
  w.c.clearRect(0, 0, N, N);
  w.c.drawImage(f.img, f.sx, 0, N, N, 0, 0, N, N);
  const im = w.c.getImageData(0, 0, N, N);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const at = (y * N + x) * 4;
      if (im.data[at + 3]) change(x - f.ax, y - f.ay, im.data, at);
    }
  }
  w.c.putImageData(im, 0, 0);
  return w.cv;
}

/** Points of a ring lying on the ground, one per pixel, from the far side round. */
function ring(rx: number, ry: number, plot: (x: number, y: number, u: number) => void): void {
  const n = Math.ceil(TAU * Math.max(rx, ry));
  let was = "";
  for (let i = 0; i < n; i++) {
    const a = (TAU * i) / n - Math.PI / 2;
    const [x, y] = [Math.round(Math.cos(a) * rx), Math.round(Math.sin(a) * ry)];
    if (`${x},${y}` === was) continue;
    was = `${x},${y}`;
    plot(x, y, i / n);
  }
}
export function disc(c: Ctx, rx: number, ry: number, color: string, y0 = 0): void {
  c.fillStyle = color;
  for (let v = -Math.floor(ry); v <= ry; v++) {
    const half = Math.floor(rx * Math.sqrt(Math.max(0, 1 - (v / ry) ** 2)));
    if (half > 0) c.fillRect(-half, y0 + v, half * 2, 1);
  }
}

/** A small flame, its foot at x, y. */
const GRAVE_FIRE = { edge: "#7a1fb8", tip: "#b03cf0", core: "#ffd9ff" };
export function flame(c: Ctx, x: number, y: number, t: number, seed: number, size: number, inks = GRAVE_FIRE): void {
  if (size <= 0) return;
  const beat = (Math.floor(t / 80) + seed) % 4;
  const h = Math.round((7 + [0, 1, 2, 1][beat]) * size);
  for (let v = 0; v < h; v++) {
    const u = v / h;
    const w = Math.max(1, Math.round((u < 0.35 ? 3 + 4 * u : 4.6 * (1 - u)) * size));
    const lean = u > 0.5 ? [0, 1, 0, -1][beat] : 0;
    c.fillStyle = u > 0.75 ? inks.edge : inks.tip;
    c.fillRect(x - (w >> 1) + lean, y - v, w, 1);
    if (w > 2 && u < 0.55) {
      c.fillStyle = inks.core;
      c.fillRect(x - ((w - 2) >> 1) + lean, y - v, w - 2, 1);
    }
  }
}

// -- the Bonecaller ---------------------------------------------------------

const BONE = { light: "#ded4b4", mid: "#a89e7f", edge: "#2f2a24" };
/** o edge, x bone, - its shaded side. */
const DRAWN_BONES = [
  [" ooooo ", "oxxxxxo", "oooxooo", "oooxooo", "oxxoxx-", " oxoxo ", " ooooo "],
  ["oo   oo", "oxoooxo", "ox-x-xo", "oxoooxo", "oo   oo"],
  ["oo  ", "oxo ", " oxo", " o-o", " oxo", "oxo ", "oo  "],
  [" oo ", "oxxo", "ox-o", " xo ", " xo ", "oxxo", " oo "],
];
let shapes: HTMLCanvasElement[] | null = null;
const boneShapes = () =>
  (shapes ??= DRAWN_BONES.map((rows) => {
    const w = Math.max(...rows.map((r) => r.length));
    const { cv, c } = canvas(w, rows.length);
    rows.forEach((r, y) => {
      const pad = (w - r.length) >> 1;
      [...r].forEach((ch, x) => {
        if (ch === " ") return;
        c.fillStyle = ch === "o" ? BONE.edge : ch === "x" ? BONE.light : BONE.mid;
        c.fillRect(x + pad, y, 1, 1);
      });
    });
    return cv;
  }));
const BONES = 15;
/** He lifts the staff, and the bones go into the skull on top of it. */
const LIFTS = 1330;
const TAKEN = 1720;
const TIP: Vec2 = { x: -18, y: -50 };

export function boneRite(t: number, seed: number): Rite {
  const near: (() => [HTMLCanvasElement, number, number])[] = [];
  const far: typeof near = [];
  for (let i = 0; i < BONES; i++) {
    const at = 120 + i * 58;
    const s = (t - at) / 1000;
    if (s < 0 || t > TAKEN) continue;
    const a = (TAU * i * 0.382 + seed) % TAU;
    const turn = a + s * (2.6 + 1.6 * hash(seed + i));
    const rise = ease(s / 0.75);
    const R = 27 - 7 * rise;
    const drawn = ease((t - LIFTS - i * 9) / 280);
    const x = Math.cos(turn) * R * (1 - drawn) + TIP.x * drawn;
    const y = (Math.sin(turn) * R * 0.42 - rise * (8 + 36 * hash(seed + i * 5.3))) * (1 - drawn) + TIP.y * drawn;
    if (drawn >= 1) continue;
    const art = boneShapes()[i % 5 === 0 ? 0 : 1 + ((i + Math.floor(t / 150)) % 3)];
    (Math.sin(turn) < 0 ? far : near).push(() => [art, Math.round(x - art.width / 2), Math.round(y - art.height / 2)]);
  }
  const glow = clamp01(t / 260) * clamp01((2050 - t) / 330);
  const spin = Math.floor(t / 70);
  return {
    under: (c) => {
      c.save();
      c.globalAlpha = glow;
      // Light on the ground, thinning out toward the ring.
      c.fillStyle = "rgba(124,92,214,0.55)";
      for (let y = -9; y <= 9; y++) {
        for (let x = -22; x <= 22; x++) {
          const d = Math.hypot(x / 23, y / 9.5);
          if (d < 1 && hash(x * 5.3 + y * 11.9) > 0.35 + 0.6 * d) c.fillRect(x, y, 1, 1);
        }
      }
      const n = 96;
      ring(27, 11.5, (x, y, u) => {
        const k = (Math.floor(u * n) + spin) % 8;
        if (k > 4) return;
        c.fillStyle = k === 0 ? "#efe8ff" : k < 3 ? "#a98cff" : "#6b4fd0";
        c.fillRect(x, y, 1, 1);
      });
      c.restore();
    },
    body: (c) => {
      for (const b of far) c.drawImage(...b());
      if (t < 420) return;
      const f =
        t < LIFTS ? stand("bonecaller", t)
        : t < LIFTS + 90 ? swing("bonecaller", 1)
        : t < TAKEN ? swing("bonecaller", 2)
        : t < TAKEN + 110 ? swing("bonecaller", 3)
        : t < TAKEN + 200 ? swing("bonecaller", 4)
        : t < TAKEN + 290 ? swing("bonecaller", 6)
        : stand("bonecaller", 0);
      if (!f) return;
      const top = ((t - 420) / 760) * 62;
      if (top > 60) {
        shadow(c, 0, -2, 14, 5);
        c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
        return;
      }
      shadow(c, 0, -2, 14 * clamp01(top / 20), 5);
      // He comes from the feet up; the edge of him burns and crumbles.
      const cv = through(f, "bonecaller", (x, y, d, i) => {
        const over = -y - top + 5 * hash(x * 3.1 + y * 7.7);
        if (over > 0) d[i + 3] = 0;
        else if (over > -5) d.set(over > -2 ? [239, 232, 255] : [142, 112, 238], i);
      });
      c.drawImage(cv, -f.ax, -f.ay);
    },
    over: (c) => {
      for (const b of near) c.drawImage(...b());
      for (let i = 0; i < 5; i++)
        grit(c, t, { at: 120 + i * 190, x: Math.round(Math.cos(i * 2.4 + seed) * 24), y: Math.round(Math.sin(i * 2.4 + seed) * 10), n: 4, colors: [[107, 86, 64], [167, 140, 255]], vx: 16, vy: 60, seed: i * 7 + 1, spread: 3, lie: 200 });
      const s = (t - TAKEN) / 200;
      if (s >= 0 && s < 1) {
        c.fillStyle = s < 0.4 ? "#ffffff" : "#c9b6ff";
        const r = Math.round(3 + 9 * s);
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) c.fillRect(-24 + dx * r, -22 + dy * r, 1, 1);
      }
    },
  };
}

// -- the Lich ---------------------------------------------------------------

const [CX, CY] = [46, 20];
/** When: the circle is drawn, the pool opens, he rises, he strikes, it is over. */
const DRAWN = 950;
const POOL = 1000;
const RISES = 1300;
const RISEN = 2750;
const STRIKES = 3080;
const FADES = 3300;
const DEEP = 66;
const MARKS = [
  ["x x", " x ", "x x"],
  ["xxx", "  x", "xx "],
  ["x x", "xxx", " x "],
  [" x ", "x x", "xxx"],
  ["xx ", " xx", "x  "],
  ["x  ", "xx ", "x x"],
];

export function darkRite(t: number, seed: number): Rite {
  const drawn = t / DRAWN;
  const out = clamp01((t - FADES) / 620);
  const pool = ease((t - POOL) / 380) * (1 - ease((t - RISEN - 60) / 300));
  const rise = clamp01((t - RISES) / (RISEN - RISES));
  // He comes up slowly, then stands: no bob, nothing springs.
  const down = Math.round(DEEP * (1 - ease(rise)));
  const points = Array.from({ length: 6 }, (_, i) => {
    const a = (TAU * i) / 6 - Math.PI / 2;
    return { x: Math.round(Math.cos(a) * CX), y: Math.round(Math.sin(a) * CY), u: i / 6 };
  });
  const lights = (c: Ctx, front: boolean) =>
    points.forEach((p, i) => {
      if (p.y > 0 !== front) return;
      const on = clamp01((t - p.u * DRAWN - 60) / 160);
      flame(c, p.x, p.y, t, i + seed, on * (1 - clamp01((t - FADES - i * 70) / 200)));
    });
  return {
    under: (c) => {
      c.save();
      c.globalAlpha = 1 - out;
      const pulse = Math.floor(t / 110);
      // The circle runs round from the far side, burning where it is new.
      ring(CX, CY, (x, y, u) => {
        if (u > drawn) return;
        const fresh = drawn - u;
        c.fillStyle = fresh < 0.05 ? "#ffffff" : fresh < 0.14 ? "#ff8cff" : (x + y + pulse) % 9 ? "#a32be0" : "#e07bff";
        c.fillRect(x, y, 1, 1);
        c.fillStyle = "rgba(40,8,60,0.8)";
        c.fillRect(x, y + 1, 1, 1);
      });
      ring(CX - 11, CY - 5, (x, y, u) => {
        if (u > drawn * 1.05 - 0.1) return;
        c.fillStyle = "#6d1ca0";
        c.fillRect(x, y, 1, 1);
      });
      for (let i = 0; i < 12; i++) {
        const u = (i + 0.5) / 12;
        if (u > drawn) continue;
        const a = TAU * u - Math.PI / 2;
        const [x, y] = [Math.round(Math.cos(a) * (CX - 5.5)) - 1, Math.round(Math.sin(a) * (CY - 2.5)) - 1];
        c.fillStyle = (i + Math.floor(t / 160)) % 6 ? "#c04df0" : "#ffd9ff";
        MARKS[(i + seed) % 6].forEach((r, v) => [...r].forEach((ch, h) => ch === "x" && c.fillRect(x + h, y + v, 1, 1)));
      }
      if (pool > 0.02) {
        const [rx, ry] = [(CX - 14) * pool, (CY - 6.5) * pool];
        disc(c, rx + 1, ry + 1, "#7a1fb8");
        disc(c, rx, ry, "#1c0a2c");
        disc(c, rx * 0.86, ry * 0.8, "#0a0512", 1);
        // Slow rings on it while he comes through.
        for (let i = 0; i < 2; i++) {
          const s = ((t - POOL) / 900 + i / 2) % 1;
          c.fillStyle = "rgba(150,60,210,0.55)";
          ring(rx * 0.8 * s, ry * 0.74 * s, (x, y, u) => (Math.floor(u * 40) + i) % 5 && c.fillRect(x, y + 1, 1, 1));
        }
      }
      c.restore();
      // The staff comes down: one ring of it runs out over the ground.
      const s = (t - STRIKES) / 520;
      if (s >= 0 && s < 1) {
        const r = CX * (0.35 + 1.15 * (1 - (1 - s) ** 2));
        ring(r, r * (CY / CX), (x, y, u) => {
          if (hash(Math.floor(u * 70)) < s * 0.9) return;
          c.fillStyle = s < 0.3 ? "#ffd9ff" : s < 0.65 ? "#d05cff" : "#7a1fb8";
          c.fillRect(x, y, 2, 1);
        });
      }
    },
    body: (c) => {
      lights(c, false);
      if (t < RISES) return;
      const f =
        t < RISEN + 60 ? stand("lich", t)
        : t < RISEN + 170 ? swing("lich", 1)
        : t < STRIKES ? swing("lich", 2)
        : t < STRIKES + 160 ? swing("lich", 3)
        : t < STRIKES + 300 ? swing("lich", 4)
        : t < STRIKES + 420 ? swing("lich", 5)
        : t < STRIKES + 520 ? swing("lich", 6)
        : stand("lich", t - STRIKES - 520);
      if (!f) return;
      if (down === 0 && t > RISEN) {
        shadow(c, 0, -2, 16, 5.5);
        c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
        return;
      }
      // Black as the pool at first, all but the eyes and the stone in the staff.
      const light = 0.16 + 0.84 * ease((rise - 0.25) / 0.7);
      const cv = through(f, "lich", (x, y, d, i) => {
        const wet = y + down - 2 - 3 * Math.sqrt(Math.max(0, 1 - (x / 30) ** 2));
        if (wet > 0) {
          d[i + 3] = 0;
          return;
        }
        if (wet > -1.5) {
          d.set([176, 60, 240], i);
          return;
        }
        if (d[i] > 130 && d[i + 2] > 170 && d[i + 1] < 130) return;
        d[i] *= light;
        d[i + 1] *= light * 0.96;
        d[i + 2] = Math.min(255, d[i + 2] * light + 26 * (1 - light));
      });
      c.drawImage(cv, -f.ax, -f.ay + down);
    },
    over: (c) => {
      lights(c, true);
      if (t < POOL || t > FADES + 300) return;
      // Sparks go up with him.
      for (let i = 0; i < 16; i++) {
        const s = ((t - POOL) / (900 + 500 * hash(seed + i)) + hash(seed + i * 3)) % 1;
        if (t - POOL < s * 900) continue;
        const a = TAU * hash(seed + i * 7);
        const x = Math.round(Math.cos(a) * 30 + Math.sin(s * 6 + i) * 2);
        const y = Math.round(Math.sin(a) * 11 - s * 44);
        c.fillStyle = s < 0.4 ? "#ff8cff" : s < 0.75 ? "#a32be0" : "#5a1788";
        c.fillRect(x, y, 1, i % 3 ? 1 : 2);
      }
    },
  };
}
