// ============================================================================
// The Warrior's storm (kits/warrior): for as long as his Bladestorm lasts he goes round and
// round, with the wind about him. The great one (Maelstrom, Legendary) throws blades of wind
// as far out as it cuts, and draws the dust of the whole floor in to him, all of it as red
// as his sword.
//
// A turn is one picture of his spin, seen from each of the eight sides in turn: one a tick,
// eight to a turn, which is when it cuts. So the blade is where the simulation has it.
// Presentation only: it goes by the simulation's clock.
// ============================================================================
import type { BattleSnapshot, Unit } from "@/types";
import { inSpritePixels } from "@/engine/PixelPass";
import { clamp01, hash } from "@/engine/EntrancePixels";
import { DRAWS_FROM, stormReach, TURN_TICKS } from "@/engine/kits/warrior";
import { learned } from "@/data/promotions";
import { SEC_PER_TICK } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
/** The picture of the spin with the blade out and its trail behind it. */
export const WHIRL = 3;
/** From the middle of a body down to the floor. */
const FEET = 26;

interface Storm {
  /** The way he looked as it began, and when that was (in ticks). */
  look: number;
  from: number;
  /** It is over: he comes round to the way he looks now. */
  over: { at: number; turned: number } | null;
  /** How far round the wind is, and how strong (0..1). */
  way: number;
  wind: number;
  at: { x: number; y: number };
  /** The great one: how far out it cuts. */
  great: number;
}
const storms = new Map<string, Storm>();
let lastT = 0;
let lastWall = -Infinity;
let clock = 0;

/** Once a frame, before anybody is drawn. `looks`: which way a unit looked last (0 S … 7 SW). */
export function observeStorms(snap: BattleSnapshot, tickFrac: number, now: number, looks: (uid: string) => number): void {
  const t = snap.tick + tickFrac;
  const jumped = t < lastT - 1 || now - lastWall > 1;
  if (jumped) storms.clear();
  const wall = jumped ? 0 : now - lastWall;
  // (Between two fights only the wall clock goes.)
  const dt = snap.phase === "battle" && !jumped ? Math.max(0, t - lastT) * SEC_PER_TICK : wall;
  [lastT, lastWall, clock] = [t, now, t];
  for (const u of snap.units) {
    const turns = u.state !== "dead" && snap.phase === "battle" && !!u.raised?.storm;
    let s = storms.get(u.uid);
    if (!s) {
      if (!turns) continue;
      s = { look: looks(u.uid), from: -1, over: null, way: 0, wind: 0, at: u.pos, great: 0 };
      storms.set(u.uid, s);
    }
    if (turns && (s.from < 0 || s.over)) [s.look, s.from, s.over] = [looks(u.uid), t, null];
    else if (!turns && s.from >= 0 && !s.over) s.over = { at: now, turned: Math.floor(t - s.from) };
    s.at = u.pos;
    s.great = learned(u, "maelstrom") ? stormReach(u) : 0;
    s.wind += Math.max(-dt * 1.6, Math.min(dt * 2.2, (turns ? 1 : 0) - s.wind));
    s.way += dt * (1.1 + 1.7 * s.wind) * TAU;
    if (s.wind <= 0.01 && !turns && (s.from < 0 || (s.over && now - s.over.at > 0.5))) storms.delete(u.uid);
  }
  for (const uid of storms.keys()) if (!snap.units.some((u) => u.uid === uid)) storms.delete(uid);
}

/** From which side his spin is seen just now, or null: he is not in a storm. `look`: the way he really looks. */
export function whirlOf(u: Unit, look: number, now: number): number | null {
  const s = storms.get(u.uid);
  if (!s || s.from < 0 || u.state === "dead") return null;
  if (!s.over) return (s.look + Math.max(0, Math.floor(clock - s.from))) % 8;
  // He does not stop in the middle of a turn.
  const at = (s.look + s.over.turned) % 8;
  const left = (look - at + 8) % 8;
  const gone = Math.floor((now - s.over.at) / SEC_PER_TICK);
  if (gone < left) return (at + gone) % 8;
  s.from = -1;
  s.over = null;
  return null;
}

/** Rings of wind: how wide, how deep, how high over the floor, from how much wind on, and where in the round. */
const RINGS = [
  { rx: 21, ry: 7, up: 0, from: 0.1, at: 0 },
  { rx: 17, ry: 5, up: 9, from: 0.4, at: 2.4 },
  { rx: 24, ry: 8, up: 4, from: 0.65, at: 4.1 },
  { rx: 29, ry: 10, up: 1, from: 0.8, at: 1.1 },
  { rx: 20, ry: 6, up: 31, from: 0.85, at: 5.2 },
] as const;
/** The blades of wind of the great one: how far out of its reach, how high up, where in the round, how long. */
const BLADES = [
  { out: 1, up: 15, at: 0, long: 2.1 },
  { out: 0.94, up: 13, at: Math.PI, long: 1.7 },
  { out: 0.7, up: 24, at: 1.9, long: 1.3 },
] as const;
/** Seen from above at a slant, a ring is so much less deep than it is wide. */
const SLANT = 0.5;
/** Its reach is to the middle of a foe; the blade ends at the near side of one. */
const SHORT = 26;
/** Light to dark, and what is under it. The great one has the reds of his sword. */
const WIND = { inks: ["#f4f7f8", "#cfd7dd", "#9aa5b0", "#6c7683"], under: "#3f4754", dust: ["#b9ad98", "#857b6d"] } as const;
const RED = { inks: ["#ff8a70", "#f04a38", "#c9251e", "#8f1512"], under: "#4c0b0c", dust: ["#df6a54", "#9c3a33"] } as const;
type Inks = typeof WIND | typeof RED;

/** Drawn twice: what is behind him before him, and the rest after. */
export function drawWind(ctx: Ctx, k: number, u: Unit, front: boolean): void {
  const s = storms.get(u.uid);
  if (!s || s.wind < 0.08 || u.state === "dead") return;
  const c = s.great ? RED : WIND;
  inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
    for (const r of RINGS) {
      const full = clamp01((s.wind - r.from + 0.07) / 0.14);
      if (full <= 0) continue;
      const grow = 0.75 + 0.25 * s.wind;
      const long = (1 + 0.96 * s.wind) * full;
      for (const half of [0, Math.PI]) streak(g, r.rx * grow, r.ry * grow, r.up, -(s.way + r.at + half), long, front, c);
    }
    if (s.wind > 0.83) grit(g, s, front, c);
    if (!s.great) return;
    // (Once round with every turn of the sword.)
    const turn = -((clock - Math.max(0, s.from)) / TURN_TICKS) * TAU;
    const rx = ((s.great - SHORT) * ctx.getTransform().a) / k;
    for (const b of BLADES) edge(g, rx * b.out * (0.5 + 0.5 * s.wind), b.up, turn + b.at, b.long * s.wind, front, c);
  });
}

/** A blade of wind: three pixels thick at its head, thin at the back, and dark along its under side. */
function edge(g: Ctx, rx: number, up: number, a: number, long: number, front: boolean, c: Inks): void {
  const ry = rx * SLANT;
  const n = Math.ceil(rx * long * 1.2);
  for (const dark of [true, false]) {
    let [px, py] = [NaN, NaN];
    for (let i = n; i >= 0; i--) {
      const q = i / n;
      const b = a + q * long;
      if (Math.sin(b) > 0 !== front) continue;
      const [x, y] = [Math.round(Math.cos(b) * rx), Math.round(Math.sin(b) * ry) - up];
      if ((x === px && y === py) || (q > 0.75 && (x + y) & 1)) continue;
      [px, py] = [x, y];
      const thick = q < 0.03 ? 1 : q < 0.35 ? 3 : q < 0.65 ? 2 : 1;
      if (dark) {
        if (q > 0.7) continue;
        g.fillStyle = c.under;
        g.fillRect(x, y - 1, 1, thick + 2);
      } else {
        g.fillStyle = c.inks[Math.min(3, Math.floor(q * 4.2))];
        g.fillRect(x, y, 1, thick);
        if (thick === 3) {
          g.fillStyle = c.inks[2];
          g.fillRect(x, y + 2, 1, 1);
        }
      }
    }
  }
}

/** On the floor, under everybody: what the great one draws in, from as far away as it draws foes. */
export function drawPull(ctx: Ctx, k: number): void {
  for (const s of storms.values()) {
    if (!s.great || s.wind < 0.25) continue;
    const field = ctx.getTransform().a / k;
    inSpritePixels(ctx, k, s.at.x, s.at.y + FEET, (g) => {
      for (let i = 0; i < WISPS; i++) {
        const life = clock / 26 + i / WISPS;
        const p = life % 1;
        const from = hash(i * 5.3 + Math.floor(life) * 2.9) * TAU;
        // Slow at first, and faster the nearer it comes.
        const at = (q: number): [number, number] => {
          const r = (DRAWS_FROM * (1 - q * q) + 20 * q * q) * field;
          const a = from - 2.3 * q * q;
          return [Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * 0.62)];
        };
        // One long puff: thick and light at its head, gone in specks at the back.
        const long = 0.05 + 0.13 * p;
        const n = Math.round(12 + 34 * p);
        let [px, py] = [NaN, NaN];
        for (let j = n; j >= 0; j--) {
          const q = p - (long * j) / n;
          if (q <= 0) continue;
          const [x, y] = at(q);
          if ((x === px && y === py) || (j > n * 0.55 && (x + y) & 1)) continue;
          [px, py] = [x, y];
          const head = j < n * 0.3 && p > 0.1;
          if (head) {
            g.fillStyle = RED.under;
            g.fillRect(x, y + 1, 2, 1);
          }
          g.fillStyle = head ? RED.inks[0] : j < n * 0.6 ? RED.inks[2] : RED.inks[3];
          g.fillRect(x, y, head ? 2 : 1, 1);
        }
      }
    });
  }
}
const WISPS = 18;

/** One curl of wind, `long` radians behind its head at `a`: light in front, and gone in specks at the back. */
function streak(g: Ctx, rx: number, ry: number, up: number, a: number, long: number, front: boolean, c: Inks): void {
  const n = Math.ceil(rx * long * 1.3);
  let [px, py] = [NaN, NaN];
  for (let i = n; i >= 0; i--) {
    const q = i / n;
    const b = a + q * long;
    if (Math.sin(b) > 0 !== front) continue;
    const [x, y] = [Math.round(Math.cos(b) * rx), Math.round(Math.sin(b) * ry) - up - 1];
    if ((x === px && y === py) || (q > 0.7 && (x + y) & 1)) continue;
    [px, py] = [x, y];
    if (q < 0.55) {
      g.fillStyle = c.under;
      g.fillRect(x, y + (q < 0.3 ? 2 : 1), 1, 1);
    }
    g.fillStyle = c.inks[Math.min(3, Math.floor(q * 4.2))];
    g.fillRect(x, y, 1, q < 0.3 ? 2 : 1);
  }
}

/** What the storm throws up off the floor. */
function grit(g: Ctx, s: Storm, front: boolean, c: Inks): void {
  for (let i = 0; i < 14; i++) {
    const p = (s.way / TAU / 1.6 + hash(i * 3.7)) % 1;
    const a = -(hash(i * 9.1 + Math.floor(s.way / TAU / 1.6 + hash(i * 3.7)) * 1.3) * TAU + p * 2.2);
    if (Math.sin(a) > 0 !== front) continue;
    const far = 14 + 22 * p;
    g.fillStyle = c.dust[p < 0.5 ? 0 : 1];
    g.fillRect(Math.round(Math.cos(a) * far), Math.round(Math.sin(a) * far * 0.36 - 1 - 13 * p * (1 - p) * 2 * (0.5 + hash(i))), p < 0.4 && i % 3 === 0 ? 2 : 1, 1);
  }
}
