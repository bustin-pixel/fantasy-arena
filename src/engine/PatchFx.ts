// ============================================================================
// What a promoted unit has laid on the floor or hung over it (kits/ground):
//   Blizzard     — the floor goes white from the middle outward, and snow drives across it.
//   Thundercloud — a black cloud over its own shadow, with rain under it; the bolts come out of it.
//   Toxic Cloud  — a flask turns over in the air and bursts, and green smoke lies there and bubbles.
//   Holy Ground  — a seal of light on the floor that beats once a second, and sparks rising off it.
// Presentation only: it goes by the simulation's clock and never writes to it.
// ============================================================================
import type { BattleSnapshot, Patch, Unit, Vec2 } from "@/types";
import { clamp01, clump, hash } from "@/engine/EntrancePixels";
import { CLOUD_UP } from "@/engine/kits/electricMage";
import { FLASK_TICKS } from "@/engine/kits/rogue";
import { inSpritePixels } from "@/engine/PixelPass";
import { SEC_PER_TICK } from "@/utils/constants";
import { prefersReducedMotion } from "@/utils/motion";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
const FEET = 26;
const SLANT = 0.8;
const GROW = 0.4;
const FADE = 0.6;

const SNOW = ["#ffffff", "#e0f2fe", "#a5d8f3", "#6ba6cf"] as const;
const GOLD = ["#fffbe6", "#fde68a", "#e0b04a", "#9a6b1f"] as const;
const VENOM = ["#e3f9a0", "#a3d63c", "#5f9a23", "#2f5a18"] as const;
const BOLT = ["#ffffff", "#fff3a3", "#f5cc3a", "#8a6a1c"] as const;
/** Edge first, then dark to light (EntrancePixels.clump). */
const CLOUD = ["#14141d", "#20212e", "#2f3142", "#454860", "#646a86"] as const;
const LIT = ["#2a2b3f", "#4a4d6b", "#7d82a8", "#b9bfdf", "#f4f1d0"] as const;
const GAS = ["#d3ee7c", "#9ccc3a", "#6ea327", "#446f1c"] as const;

interface Laid {
  p: Patch;
  at: number;
  seed: number;
  /** Since when it is going out. */
  ends?: number;
}
const laid = new Map<string, Laid>();
let going: Laid[] = [];
let bolts: { at: number; from: Vec2; to: Vec2; seed: number }[] = [];
const seen = new Set<string>();
let lastTick = -1;
let lastWall = -Infinity;

/** Once a frame, before anybody is drawn. */
export function observePatches(snap: BattleSnapshot, now: number): void {
  if (snap.tick < lastTick || now - lastWall > 1) {
    laid.clear();
    seen.clear();
    [going, bolts] = [[], []];
  }
  [lastTick, lastWall] = [snap.tick, now];
  going = going.filter((l) => now - l.ends! < FADE);
  bolts = bolts.filter((b) => now - b.at < 0.34);
  const on = new Set<string>();
  for (const u of snap.units) {
    const p = u.state === "dead" ? undefined : u.raised?.patch;
    if (!p) continue;
    on.add(u.uid);
    const l = laid.get(u.uid);
    if (l && p.left <= l.p.left) l.p = { ...p };
    else laid.set(u.uid, { p: { ...p }, at: now, seed: hash(p.x * 1.7 + p.y) * 97 });
  }
  for (const [uid, l] of laid) {
    if (on.has(uid)) continue;
    going.push({ ...l, ends: now });
    laid.delete(uid);
  }
  for (const v of snap.vfx) {
    if (v.look !== "sky_bolt" || seen.has(v.id) || !v.to) continue;
    seen.add(v.id);
    bolts.push({ at: now, from: { ...v.pos }, to: { ...v.to }, seed: hash(v.to.x + now) * 83 });
  }
}

const dot = (g: Ctx, ink: string, x: number, y: number, w = 1, h = 1): void => {
  g.fillStyle = ink;
  g.fillRect(Math.round(x), Math.round(y), w, h);
};
/** How much of it is there: it grows, stays, goes out. */
const there = (l: Laid, now: number): number => clamp01((now - l.at) / GROW) * (l.ends === undefined ? 1 : 1 - clamp01((now - l.ends) / FADE));
const all = (): Laid[] => [...laid.values(), ...going];
/** A place on it that is always the same: `i`th of them, evenly strewn. */
const spot = (i: number, seed: number, rx: number): [number, number] => {
  const a = hash(i * 3.17 + seed) * TAU;
  const r = Math.sqrt(hash(i * 7.31 + seed)) * rx;
  return [Math.cos(a) * r, Math.sin(a) * r * SLANT];
};

/** A lump of gas: thick in the middle, thinner and thinner outward, in a pattern you can see through. */
const lumps = new Map<string, HTMLCanvasElement>();
function gas(r: number, kind: number): HTMLCanvasElement {
  const key = `${r}/${kind}`;
  let cv = lumps.get(key);
  if (cv) return cv;
  cv = document.createElement("canvas");
  [cv.width, cv.height] = [r * 2, Math.round(r * 1.3)];
  const g = cv.getContext("2d")!;
  const h = cv.height / 2;
  for (let y = 0; y < cv.height; y++)
    for (let x = 0; x < cv.width; x++) {
      const [u, v] = [(x - r) / r, (y - h) / h];
      const d = Math.hypot(u, v) + 0.16 * Math.sin(u * 5 + kind * 2) * Math.cos(v * 4 + kind);
      const place = BAYER[(y & 3) * 4 + (x & 3)] / 16;
      if (d > 1 || place > 0.78 * (1 - d) + 0.1) continue;
      const light = -u * 0.5 - v * 0.9 + 0.25 * Math.sin(u * 7 + v * 5 + kind);
      dot(g, GAS[light > 0.45 ? 0 : light > 0.05 ? 1 : light > -0.45 ? 2 : 3], x, y);
    }
  lumps.set(key, cv);
  return cv;
}
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

/** On the floor, under everybody. */
export function drawPatchGround(ctx: Ctx, k: number, now: number): void {
  for (const l of all()) {
    const n = there(l, now);
    if (n <= 0) continue;
    const { p, seed } = l;
    const field = ctx.getTransform().a / k;
    const rx = p.r * field;
    const age = now - l.at;
    inSpritePixels(ctx, k, p.x, p.y + FEET, (g) => {
      if (p.kind === "blizzard") {
        // Snow on the floor, thicker toward the middle; it spreads from there, and melts back to there.
        const high = Math.floor(rx * SLANT * n);
        for (let y = -high; y < high; y++) {
          const w = Math.floor(rx * n * Math.sqrt(1 - (y / high) ** 2) * (0.93 + 0.07 * hash(Math.floor(y / 3) + seed)));
          for (let x = -w; x < w; x++) {
            const thick = 1 - Math.hypot(x, y / SLANT) / (rx * n);
            if (BAYER[(y & 3) * 4 + (x & 3)] / 16 < 0.06 + 0.42 * thick) dot(g, SNOW[(x + y) & 2 ? 2 : 3], x, y);
          }
        }
        const many = Math.round(rx * 1.5);
        for (let i = 0; i < many; i++) {
          const [x, y] = spot(i, seed, rx);
          const out = Math.hypot(x, y / SLANT) / rx;
          if (out > n * 1.05) continue;
          const w = 4 + Math.floor(hash(i * 2.9 + seed) * (out < 0.6 ? 17 : 8));
          dot(g, SNOW[out < 0.5 ? 1 : 2], x - w / 2, y, w, out < 0.6 ? 3 : 2);
          if (i % 3) dot(g, SNOW[0], x - w / 2 + 1, y - 1, Math.max(1, w - 3), out < 0.6 ? 2 : 1);
        }
      } else if (p.kind === "thundercloud") {
        // Only its shadow, in a pattern.
        for (let y = -Math.floor(rx * SLANT * 0.62); y < rx * SLANT * 0.62; y++) {
          const w = Math.floor(rx * 0.86 * n * Math.sqrt(Math.max(0, 1 - (y / (rx * SLANT * 0.62)) ** 2)));
          if (y & 1) continue;
          for (let x = -w - (w & 1) + ((y >> 1) & 1) * 2; x < w; x += 4) dot(g, "#0c0c14", x, y, 2, 1);
        }
      } else if (p.kind === "toxic_cloud") {
        const many = Math.round(rx * 2.4);
        for (let i = 0; i < many; i++) {
          const [x, y] = spot(i, seed, rx * n);
          const w = 3 + Math.floor(hash(i * 4.1 + seed) * 9);
          dot(g, VENOM[i % 5 === 0 ? 2 : 3], x - w / 2, y, w, 1 + (i & 1));
        }
      } else {
        // The seal: two rings, a cross with split ends between them, and a beat that runs out once a second.
        const beat = (age % 1) / 0.55;
        const ring = (r: number, thick: number, ink: string, gaps = 0) => {
          const c = Math.ceil(r * TAU);
          for (let i = 0; i < c; i++) {
            if (gaps && Math.floor((i / c) * gaps) & 1) continue;
            const a = (i / c) * TAU;
            dot(g, ink, Math.cos(a) * r, Math.sin(a) * r * SLANT, thick, thick > 1 ? 2 : 1);
          }
        };
        for (let y = -Math.floor(rx * SLANT * n); y < rx * SLANT * n; y++) {
          const w = Math.floor(rx * n * Math.sqrt(Math.max(0, 1 - (y / (rx * SLANT * n)) ** 2)));
          for (let x = -w; x < w; x++) if (!(y & 1) && ((x + (y & 2) * 2) & 7) === 0) dot(g, GOLD[2], x, y, 2, 1);
        }
        ring(rx * n, 2, GOLD[2]);
        ring(rx * n - 1, 1, GOLD[0]);
        ring(rx * 0.8 * n, 1, GOLD[1], 48);
        ring(rx * 0.34 * n, 2, GOLD[2]);
        for (let i = 0; i < 4; i++) {
          const [dx, dy] = [[1, 0], [0, 1], [-1, 0], [0, -1]][i];
          for (let j = rx * 0.34; j < rx * 0.76 * n; j++) {
            const wide = 1 + Math.floor(3 * ((j / rx - 0.34) / 0.42));
            const [x, y] = [dx * j, dy * j * SLANT];
            dot(g, GOLD[1], x - (dy ? wide : 0), y - (dx ? wide : 0), dy ? wide * 2 : 1, dx ? wide * 2 : 1);
          }
          for (const t of [-1, 1]) {
            const a = (i / 4) * TAU + TAU / 8 + t * 0.12;
            for (let j = rx * 0.5; j < rx * 0.7 * n; j += 2) dot(g, GOLD[1], Math.cos(a) * j, Math.sin(a) * j * SLANT, 2, 1);
          }
        }
        if (beat < 1 && l.ends === undefined && age > 0.5) ring(rx * (0.15 + 0.85 * beat), beat < 0.6 ? 2 : 1, GOLD[0], beat > 0.7 ? 60 : 0);
      }
    });
  }
}

/** Two pixels wide with a dark edge: jagged, and another shape every other picture. */
function zigzag(g: Ctx, x0: number, y0: number, x1: number, y1: number, seed: number, thick: number): void {
  const steps = Math.max(3, Math.round(Math.hypot(x1 - x0, y1 - y0) / 9));
  const at = (i: number): [number, number] => {
    const q = i / steps;
    const off = i === 0 || i === steps ? 0 : (hash(i * 5.3 + seed) - 0.5) * 13;
    return [x0 + (x1 - x0) * q + off, y0 + (y1 - y0) * q + (hash(i * 9.1 + seed) - 0.5) * 5 * (i && i < steps ? 1 : 0)];
  };
  for (const [ink, wide] of [[BOLT[3], thick + 2], [BOLT[1], thick], [BOLT[0], Math.max(1, thick - 1)]] as const)
    for (let i = 0; i < steps; i++) {
      const [[ax, ay], [bx, by]] = [at(i), at(i + 1)];
      const n = Math.max(1, Math.ceil(Math.max(Math.abs(bx - ax), Math.abs(by - ay))));
      for (let j = 0; j <= n; j++) dot(g, ink, ax + ((bx - ax) * j) / n - wide / 2, ay + ((by - ay) * j) / n, wide, 1);
    }
}

/** Over everybody. */
export function drawPatchOver(ctx: Ctx, k: number, snap: BattleSnapshot, frac: number, now: number): void {
  const still = prefersReducedMotion();
  for (const u of snap.units) if (u.raised?.flask && u.state !== "dead") drawFlask(ctx, k, u, frac);
  for (const l of all()) {
    const n = there(l, now);
    if (n <= 0) continue;
    const { p, seed } = l;
    const field = ctx.getTransform().a / k;
    const rx = p.r * field;
    const age = now - l.at;
    inSpritePixels(ctx, k, p.x, p.y + FEET, (g) => {
      if (p.kind === "blizzard" && !still) {
        // The wind drives it from the right to the left and a little down.
        const many = Math.round(rx * 1.5 * n);
        for (let i = 0; i < many; i++) {
          const fast = 150 + 130 * hash(i * 1.3 + seed);
          const lane = (hash(i * 6.7 + seed) * 2 - 1) * rx * SLANT;
          const half = rx * Math.sqrt(Math.max(0, 1 - (lane / (rx * SLANT)) ** 2));
          if (half < 10) continue;
          const run = (hash(i * 9.7 + seed) * 2 * half + fast * age) % (2 * half);
          const x = half - run;
          const y = lane - 4 - 52 * hash(i * 2.1 + seed) + run * 0.16;
          const near = Math.min(run, 2 * half - run);
          const long = near < 12 ? 2 : i % 4 === 0 ? 7 : 4;
          dot(g, SNOW[i % 5 === 0 ? 2 : 1], x, y, long, 1);
          dot(g, SNOW[0], x, y, i % 4 === 0 ? 3 : 2, i % 7 === 0 ? 2 : 1);
        }
      } else if (p.kind === "thundercloud") {
        const up = CLOUD_UP * field;
        const flash = bolts.some((b) => now - b.at < 0.13 && Math.hypot(b.to.x - p.x, b.to.y - p.y) <= p.r * 1.3);
        if (!still) {
          for (let i = 0; i < 74 * n; i++) {
            const [x, y] = spot(i, seed, rx * 0.72);
            const q = (hash(i * 4.9 + seed) + age * 1.9) % 1;
            dot(g, i % 3 ? "#7f92b8" : "#b4c6e4", x + 3 - 5 * q, y - up * (1 - q), 1, 5);
            if (q > 0.93) dot(g, "#8fa3c4", x - 3, y, 4, 1);
          }
        }
        // Lumps of it, the far ones first; they heave a little where they are.
        const lumps: [number, number, number][] = [];
        for (const [many, wide] of [[12, 0.62], [8, 0.38], [4, 0.14]] as const)
          for (let i = 0; i < many; i++) lumps.push([((i + 0.4 * hash(i + many)) / many) * TAU + seed + many, wide, lumps.length]);
        lumps.sort((a, b) => Math.sin(a[0]) * a[1] - Math.sin(b[0]) * b[1]);
        for (const [a, wide, i] of lumps) {
          const x = Math.cos(a) * rx * wide * n + Math.round(Math.sin(age * 0.9 + i * 2.1) * 2);
          const y = Math.sin(a) * rx * wide * 0.36 - up - (0.62 - wide) * 16 + Math.round(Math.sin(age * 1.3 + i));
          const pic = clump(Math.round((wide > 0.5 ? 7 : 10) + 5 * hash(i * 3.3 + seed)), i % 4, flash && i % 3 === 0 ? LIT : CLOUD);
          g.drawImage(pic, Math.round(x - pic.width / 2), Math.round(y - pic.height / 2));
        }
      } else if (p.kind === "toxic_cloud") {
        // Smoke lying low; it goes round slowly. Every lump swells, thins out and comes up somewhere else.
        for (let i = 0; i < 20; i++) {
          const life = (hash(i * 5.9 + seed) + age / (1.7 + hash(i) * 1.1)) % 1;
          const [sx, sy] = spot(i, seed + Math.floor(hash(i * 5.9 + seed) + age / (1.7 + hash(i) * 1.1)) * 13.7, rx * 0.78);
          const size = Math.round((17 + 15 * hash(i * 1.9 + seed)) * Math.min(1, 1.7 * Math.sin(Math.PI * clamp01(life))) * n);
          if (size < 5) continue;
          const pic = gas(size, i % 4);
          g.drawImage(pic, Math.round(sx - pic.width / 2 + 5 * Math.sin(age * 0.8 + i)), Math.round(sy - pic.height * 0.7 - 7 * life));
        }
        for (let i = 0; i < 16; i++) {
          const q = (hash(i * 8.3 + seed) + age * 0.8) % 1;
          const [x, y] = spot(i + 60, seed, rx * 0.8 * n);
          const up = y - 26 * q;
          if (q > 0.9) for (const [dx, dy] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) dot(g, VENOM[0], x + dx, up + dy);
          else {
            dot(g, VENOM[3], x - 1, up - 1, 4, 4);
            dot(g, VENOM[1], x, up, 2, 2);
            dot(g, VENOM[0], x, up);
          }
        }
      } else if (p.kind === "holy_ground") {
        for (let i = 0; i < 34; i++) {
          const q = (hash(i * 8.3 + seed) + age * (0.5 + 0.4 * hash(i))) % 1;
          const [x, y] = spot(i, seed, rx * 0.95 * n);
          if (q < 0.7 || i & 1) dot(g, GOLD[q < 0.5 ? 0 : 1], x, y - 34 * q, 1, q < 0.6 ? 3 : 1);
        }
      }
    });
  }
  for (const b of bolts) {
    const age = now - b.at;
    const field = ctx.getTransform().a / k;
    inSpritePixels(ctx, k, b.to.x, b.to.y, (g) => {
      const [x0, y0] = [(b.from.x - b.to.x) * field, (b.from.y - b.to.y) * field];
      const pic = Math.floor(age / 0.07);
      if (pic < 3) zigzag(g, x0, y0, 0, 8, b.seed + pic * 31, pic < 2 ? 3 : 1);
      // Where it goes in: sparks, off along the floor.
      const q = clamp01(age / 0.3);
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * TAU + b.seed;
        const r = 5 + (12 + 9 * hash(i + b.seed)) * q;
        dot(g, BOLT[q < 0.5 ? 0 : 2], Math.cos(a) * r, 16 + Math.sin(a) * r * 0.6 - 14 * q * (1 - q), q < 0.6 ? 2 : 1, q < 0.6 ? 2 : 1);
      }
    });
  }
}

function drawFlask(ctx: Ctx, k: number, u: Unit, frac: number): void {
  const f = u.raised!.flask!;
  const q = clamp01((f.t + frac) / FLASK_TICKS);
  const x = f.from.x + (f.to.x - f.from.x) * q;
  const y = f.from.y + (f.to.y - f.from.y) * q;
  inSpritePixels(ctx, k, x, y + FEET, (g) => {
    dot(g, "#0c0c14", -3, -1, 6, 2);
    const up = Math.round(26 * (1 - q) + 74 * Math.sin(Math.PI * q));
    // It turns over as it flies: four pictures.
    const turn = Math.floor((f.t + frac) * SEC_PER_TICK * 16) % 4;
    g.save();
    g.translate(0, -up);
    g.rotate((turn * Math.PI) / 2);
    dot(g, "#16240f", -4, -3, 8, 8);
    dot(g, "#16240f", -2, -7, 4, 5);
    dot(g, VENOM[2], -3, -2, 6, 6);
    dot(g, VENOM[1], -3, 0, 4, 3);
    dot(g, VENOM[0], -2, -1, 1, 2);
    dot(g, "#c9d6cf", -1, -5, 2, 3);
    dot(g, "#8a5a2b", -1, -7, 2, 2);
    g.restore();
    for (let i = 1; i < 5; i++) dot(g, VENOM[i < 3 ? 1 : 2], (hash(i + f.t) - 0.5) * 5 - (f.to.x - f.from.x) * 0.03 * i, -up + 3 * i - 3);
  });
}
