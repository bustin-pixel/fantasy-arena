// ============================================================================
// TreantFx — what the Elder Treant's big moves look like (kits/elderTreant does
// them, engine/BossFx shows them with everybody else's).
//
//   Root Cage             the crack that runs to its prey, the ring that closes in
//                         round it, and the cage: its far roots behind whoever is
//                         in it, its near ones in front.
//   Saplings              the glow where they will come up, the trees themselves
//                         (pictures from his own model), and the root each is tied
//                         to him by, with the life running down it to him.
//   The Forest Closes In  the floor that lights up, and the brambles that take it.
//
// All in whole sprite pixels. What does not move is painted once and kept.
// ============================================================================
import type { Box, BossMove, Brambles, Growth, Unit, Vec2 } from "@/types";
import { brambleStep, clearing, inClearing } from "@/engine/Brambles";
import { canvas, clamp01, dust, ease, grit, hash, inPixels, picture, seedOf, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { gnarl } from "@/engine/EntranceGrove";
import { CAGE_R as CAGE_REACH } from "@/engine/kits/elderTreant";
import { BRAMBLES_LIT, BRAMBLES_STEPS, CAGE_SHUTS, CALL_ANSWERED, SAPLING_UP, SOW_BURSTS, SQUEEZE_EVERY } from "@/engine/kits/elderTreantBeats";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { disc } from "@/engine/pixels";
import { FIELD_HEIGHT } from "@/utils/constants";

const FEET = 26;
const TICK = 50;
/** The floor between the walls, on the field; down, it goes on out of the picture. */
export interface Floor {
  x0: number;
  y0: number;
  x1: number;
}

const BARK = ["#20170f", "#3b2b1c", "#5f4a30", "#8f8068", "#bdb397"] as const;
const EARTH: Rgb = [90, 68, 50];
const STONE: Rgb = [128, 116, 98];
const CHIPS: Rgb[] = [[143, 128, 104], [95, 74, 48], [189, 179, 151]];
const LEAVES: Rgb[] = [[94, 128, 52], [58, 84, 40], [143, 174, 82]];
const SAP = "#4fc238";
const SAP_HOT = "#cdfb8e";
const SAP_DARK = "#1f5a24";

const HIS = new Set<BossMove["id"]>(["root_cage", "saplings", "forest"]);

// --- which picture of his ---------------------------------------------------------

const turn = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);

export function treantClip({ id, t }: BossMove): [clip: string, frame: number] {
  if (id === "root_cage") {
    const s = t - CAGE_SHUTS;
    if (s < 0) return ["cage", t < 4 ? 0 : t < 9 ? 1 : t < 11 ? 2 : turn(t, 4, 3, 2)];
    return ["cage", s < 5 ? 5 : s < 8 ? 6 : s < 12 ? 7 : 8];
  }
  if (id === "saplings") {
    const s = t - SOW_BURSTS;
    if (s < 0) return ["sow", t < 4 ? 0 : turn(t, 3, 1, 4)];
    return ["sow", s < 4 ? 5 : s < 13 ? turn(s, 4, 6, 2) : 8];
  }
  const s = t - CALL_ANSWERED;
  if (s < 0) return ["call", t < 4 ? 0 : t < 7 ? 1 : turn(t, 3, 2, 2)];
  return ["call", s < 4 ? 4 : s < 16 ? turn(s, 4, 5, 2) : 7];
}

// --- knobbly wood -------------------------------------------------------------------

type Pt = { x: number; y: number; r: number };
/** One root: a dark edge, its body, and the light along the upper left of it. */
function wood(c: Ctx, pts: readonly Pt[], ink: readonly string[] = BARK): void {
  const dot = (p: Pt, r: number, dx = 0, dy = 0) => {
    const n = Math.max(1, Math.round(r * 2));
    c.fillRect(Math.round(p.x - n / 2 + dx), Math.round(p.y - n / 2 + dy), n, n);
  };
  c.fillStyle = ink[0];
  for (const p of pts) dot(p, p.r + 1);
  c.fillStyle = ink[2];
  for (const p of pts) dot(p, p.r);
  c.fillStyle = ink[1];
  for (const p of pts) if (p.r > 1.2) dot(p, p.r * 0.45, p.r * 0.5, p.r * 0.4);
  c.fillStyle = ink[3];
  pts.forEach((p, i) => i % 9 < 7 && p.r > 0.8 && dot(p, p.r * 0.4, -p.r * 0.5, -p.r * 0.4));
  c.fillStyle = ink[4];
  pts.forEach((p, i) => i % 17 < 3 && p.r > 1.4 && dot(p, 0.5, -p.r * 0.7, -p.r * 0.5));
}
const FAR = [BARK[0], "#1a120c", BARK[1], BARK[2], BARK[2]];

// --- the cage ------------------------------------------------------------------------

/** Its ring on the floor, how flat that lies, and how high it stands. */
const CAGE_R = 23;
const FLAT = 0.42;
const CAGE_H = 74;
const CAGE_W = 200;
const CAGE_UP = 92;
const CAGE_DOWN = 44;
const RIBS = 11;
const GROWS = 8;
const TOPPLES = 9;
const TOPPLE_MS = 620;
/** The wreck of it lies there this long. */
const WRECK_MS = 1500;
const SINK_MS = 380;

/** How far out it stands at height `u`, in parts of its ring: it bulges, then closes. */
const girth = (u: number): number => (1 + 0.2 * Math.sin(Math.PI * u)) * (1 - 0.84 * u ** 2.6);

interface CageLook {
  /** 0..GROWS: how much of it is up. */
  up: number;
  /** 0 whole, 1 and 2 hacked about. */
  worn: number;
  tight: boolean;
  /** 0..TOPPLES: how far its roots have fallen outward. */
  down: number;
}
const cages = new Map<string, HTMLCanvasElement>();
function cageArt(l: CageLook, near: boolean): HTMLCanvasElement {
  const key = `${l.up}/${l.worn}/${l.tight}/${l.down}/${near}`;
  let cv = cages.get(key);
  if (cv) return cv;
  const made = canvas(CAGE_W, CAGE_UP + CAGE_DOWN);
  cv = made.cv;
  const c = made.c;
  c.translate(CAGE_W / 2, CAGE_UP);
  const R = CAGE_R - (l.tight ? 3 : 0);
  const tip = (l.up / GROWS) * 1.02;
  const lean = (l.down / TOPPLES) ** 1.6 * 1.45;
  const at = (a: number, u: number, k: number): { x: number; y: number } => {
    const out = R * girth(u) + Math.sin(lean) * u * CAGE_H;
    const knee = (hash(k + Math.floor(u * 6)) - 0.5) * 3.4 * Math.sin(Math.PI * u);
    return { x: Math.cos(a) * out + knee, y: Math.sin(a) * out * FLAT - Math.cos(lean) * u * CAGE_H };
  };
  const paint = (path: (u: number) => { a: number; x: number; y: number }, r: number, cut: number) => {
    // In runs, for a winding one goes from the far side to the near one and back.
    let run: Pt[] = [];
    const flush = () => {
      if (run.length > 1) wood(c, run, near ? BARK : FAR);
      run = [];
    };
    for (let i = 0; i <= 96; i++) {
      const u = i / 96;
      const p = path(u);
      const hacked = cut > 0 && u > cut && u < cut + 0.17;
      if (u > tip || hacked || Math.sin(p.a) >= 0 !== near) flush();
      else run.push({ x: p.x, y: p.y, r: Math.max(0.7, (r * (1 - 0.62 * u) + 0.5 * Math.sin(u * 40 + r * 9)) * Math.min(1, (tip - u) * 7 + 0.3)) });
      if (hacked && u - cut < 0.011 && u < tip && Math.sin(p.a) >= 0 === near) {
        c.fillStyle = BARK[4];
        c.fillRect(Math.round(p.x) - 1, Math.round(p.y) - 1, 3, 2);
      }
    }
    flush();
  };
  // The upright ones: the farthest first.
  const ribs = Array.from({ length: RIBS }, (_, i) => ({ i, a: (TAU * (i + 0.35 * hash(i * 3.7))) / RIBS + 0.2 })).sort((p, q) => Math.sin(p.a) - Math.sin(q.a));
  for (const { i, a } of ribs) {
    const cut = l.worn > 0 && i % 4 === 1 ? 0.42 : l.worn > 1 && i % 4 === 3 ? 0.3 : 0;
    paint((u) => ({ a, ...at(a + 0.3 * Math.sin(u * 5 + i), u, i * 13) }), 2.9 + 0.9 * hash(i), cut);
  }
  // And those that wind about them, till the first of them give.
  if (l.down === 0)
    for (let i = 0; i < 3 - l.worn; i++) {
      const [a0, way] = [i * 2.3 + 0.5, i % 2 ? -1 : 1];
      paint((u) => {
        const a = a0 + way * u * 4.4;
        return { a, ...at(a, 0.06 + u * 0.82, 50 + i * 9) };
      }, 2.1, 0);
    }
  // Earth pushed up round the foot of it.
  if (near || l.up > 0)
    for (let i = 0; i < 22; i++) {
      const a = (TAU * (i + hash(i + 5))) / 22;
      if (Math.sin(a) >= 0 !== near) continue;
      const s = 1.5 + 2 * hash(i + 31);
      disc(c, Math.cos(a) * (R + 3), Math.sin(a) * (R + 3) * FLAT + 1, s + 1, s * 0.6 + 0.5, "#2a1d13");
      disc(c, Math.cos(a) * (R + 3), Math.sin(a) * (R + 3) * FLAT, s, s * 0.55, i % 3 ? "#5a4432" : "#7d654a");
    }
  cages.set(key, cv);
  return cv;
}

function drawCage(c: Ctx, u: Unit, g: Growth, near: boolean, frac: number, gone: number): void {
  const t = (g.t + frac) * TICK;
  const seed = seedOf(u.uid);
  const worn = u.hp > u.maxHp * 0.66 ? 0 : u.hp > u.maxHp * 0.33 ? 1 : 2;
  const look: CageLook = { up: GROWS, worn, tight: false, down: 0 };
  let dx = 0;
  if (gone >= 0) {
    // Hacked apart it falls outward; else it sinks back where it came from.
    if (u.eaten) look.up = Math.round(GROWS * (1 - gone / SINK_MS));
    else {
      look.worn = 2;
      look.down = Math.min(TOPPLES, 1 + Math.floor((gone / TOPPLE_MS) * TOPPLES));
      if (gone > WRECK_MS - 400) c.globalAlpha = gone > WRECK_MS - 200 ? 0.35 : 0.7;
    }
  } else {
    look.up = Math.min(GROWS, 1 + Math.floor(t / 34));
    const since = g.t % SQUEEZE_EVERY;
    look.tight = g.t >= SQUEEZE_EVERY && since < 4;
    if (u.hitFlash > 0) dx = g.t % 2 ? 1 : -1;
  }
  if (look.up > 0) c.drawImage(cageArt(look, near), -CAGE_W / 2 + dx, -CAGE_UP);
  c.globalAlpha = 1;
  if (!near) return;
  if (gone < 0) {
    grit(c, t, { at: 0, n: 16, colors: [EARTH, STONE], vx: 60, vy: 150, seed, spread: 22, lie: 300 });
    dust(c, t, { at: 40, n: 12, r: 36, color: STONE, seed, life: 480 });
  } else if (!u.eaten) {
    grit(c, gone, { at: 0, n: 20, y: -34, colors: CHIPS, vx: 110, vy: 90, seed, spread: 18, lie: 700 });
    dust(c, gone, { at: 260, n: 12, r: 52, color: STONE, seed, life: 520 });
  }
}

/** It is closing round this spot: it keeps up with the slow feet of its prey, as far
 *  as it can still catch it. */
function ringAt({ aim }: BossMove, prey: Unit | undefined): Vec2 {
  if (!prey || prey.state === "dead") return aim;
  const [dx, dy] = [prey.pos.x - aim.x, prey.pos.y - aim.y];
  const q = Math.min(1, CAGE_REACH / (Math.hypot(dx, dy) || 1));
  return { x: aim.x + dx * q, y: aim.y + dy * q };
}

/** The ring of cracks closing in, and the one that runs there from under his hands. */
function drawReach(c: Ctx, mv: BossMove, frac: number, ratio: number): void {
  const t = mv.t + frac;
  const p = clamp01((t - 3) / (CAGE_SHUTS - 5));
  if (p <= 0) return;
  // (Its middle is where the prey is; he is at `from`.)
  const him = { x: (mv.from.x - mv.aim.x) * ratio, y: (mv.from.y - mv.aim.y) * ratio };
  const far = Math.hypot(him.x, him.y) || 1;
  const run = clamp01((t - 9) / 8);
  if (run > 0 && far > 50) {
    const a = { x: him.x * (1 - 16 / far), y: him.y * (1 - 16 / far) };
    const pts = gnarl(a, { x: (him.x / far) * 24, y: (him.y / far) * 10 }, 2.4, 1.6, 5);
    const n = Math.ceil(pts.length * run);
    for (const [ink, w, dy] of [["#77604a", 2, 2], ["#0b0709", 1, 0]] as const) {
      c.fillStyle = ink;
      for (let i = 0; i < n; i++) c.fillRect(Math.round(pts[i].x) - w, Math.round(pts[i].y) - 1 + dy, w * 2 + 1, 2);
    }
    const tip = pts[n - 1];
    if (run < 1) {
      disc(c, tip.x, tip.y - 1, 7, 4, "#3a2a1c");
      disc(c, tip.x - 1, tip.y - 2, 5, 2, "#7d654a");
    }
  }
  const R = 78 - (78 - CAGE_R - 2) * ease(p);
  const spin = p * 0.9;
  const ring = (dy: number, w: number, ink: string) => {
    c.fillStyle = ink;
    const n = Math.round(R * 5);
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU;
      // Seven cracks, and gaps between them that shut as it closes.
      const part = ((a / TAU) * 7) % 1;
      if (part > 0.62 + 0.38 * p) continue;
      const r = R * (1 + 0.05 * Math.sin(a * 11) + 0.035 * Math.sin(a * 23 + 1));
      c.fillRect(Math.round(Math.cos(a + spin) * r) - (w >> 1), Math.round(Math.sin(a + spin) * r * 0.5) - (w >> 1) + dy, w, w);
    }
  };
  c.globalAlpha = clamp01(p * 5);
  ring(2, 3, "#7a4a34");
  ring(0, 4, "#12090a");
  ring(0, 2, "#e4502e");
  c.globalAlpha = 1;
  // The first of them feel their way up.
  const q = clamp01((t - CAGE_SHUTS + 9) / 9);
  if (q > 0)
    for (let i = 0; i < 9; i++) {
      const a = (TAU * (i + 0.4 * hash(i))) / 9;
      const [x, y] = [Math.cos(a) * R, Math.sin(a) * R * 0.5];
      const h = (4 + 7 * hash(i + 9)) * q;
      wood(c, Array.from({ length: 6 }, (_, j) => ({ x: x + Math.sin(j + i) * 0.8, y: y - (h * j) / 5, r: 1.7 - 0.22 * j })));
    }
}

// --- the saplings -----------------------------------------------------------------------

const TREE_W = 128;
const TREE_H = 96;
const TREE_X = 64;
const TREE_FOOT = 84;
const GROW_FRAMES = 9;
const FALL_FRAMES = 7;
const FALL_MS = 80;
const LIES_MS = 1500;

function tree(c: Ctx, clip: "grow" | "idle" | "fall", f: number, dx = 0): void {
  const img = picture(`elder_treant_sapling_${clip}`);
  if (img) c.drawImage(img, f * TREE_W, 0, TREE_W, TREE_H, -TREE_X + dx, -TREE_FOOT, TREE_W, TREE_H);
}

function drawSapling(c: Ctx, u: Unit, g: Growth, frac: number, gone: number): void {
  const t = (g.t + frac) * TICK;
  const seed = seedOf(u.uid);
  if (gone >= 0) {
    if (gone > LIES_MS - 400) c.globalAlpha = gone > LIES_MS - 200 ? 0.35 : 0.7;
    tree(c, "fall", Math.min(FALL_FRAMES - 1, Math.floor(gone / FALL_MS)));
    c.globalAlpha = 1;
    grit(c, gone, { at: 60, n: 14, y: -34, colors: LEAVES, vx: 60, vy: 40, g: 190, seed, spread: 20, lie: 500 });
    dust(c, gone, { at: FALL_MS * 4, x: 26, n: 8, r: 26, color: STONE, seed, life: 420 });
    return;
  }
  const f = Math.floor((t / (SAPLING_UP * TICK)) * GROW_FRAMES);
  shadow(c, 0, 0, Math.min(16, 3 + f * 2), Math.min(5, 1 + f * 0.6));
  const dx = u.hitFlash > 0 ? (g.t % 2 ? 1 : -1) : 0;
  if (f < GROW_FRAMES) tree(c, "grow", f, dx);
  else tree(c, "idle", Math.floor(t / 130) % 8, dx);
  grit(c, t, { at: 0, n: 14, colors: [EARTH, STONE], vx: 46, vy: 120, seed, spread: 10, lie: 400 });
  dust(c, t, { at: 30, n: 9, r: 24, color: STONE, seed, life: 460 });
}

/** Where one will come up: the floor cracks, and there is light under it. */
function drawBed(c: Ctx, t: number, seed: number): void {
  const p = clamp01(t / SOW_BURSTS);
  const beat = 0.5 + 0.5 * Math.sin(t * 0.7);
  c.globalAlpha = 0.18 + 0.16 * p;
  disc(c, 0, 0, 8 + 16 * p + 2 * beat, 3 + 7 * p + beat, SAP);
  c.globalAlpha = 1;
  for (let i = 0; i < 7; i++) {
    let a = (TAU * (i + 0.6 * hash(seed + i))) / 7;
    let [x, y] = [0, 0];
    const n = Math.round((9 + 12 * hash(seed + i * 3)) * p);
    for (let s = 0; s < n; s++) {
      if (s % 4 === 0) a += (hash(seed + i * 5 + s) - 0.5) * 1.1;
      x += Math.cos(a);
      y += Math.sin(a) * 0.5;
      c.fillStyle = "#0f1a0d";
      c.fillRect(Math.round(x) - 1, Math.round(y) - 1, 3, 3);
      c.fillStyle = s < n * 0.45 + 2 * beat ? SAP_HOT : SAP;
      c.fillRect(Math.round(x), Math.round(y), 1, 1);
    }
  }
  if (p > 0.6) disc(c, 0, -1, 7 * (p - 0.4), 3 * (p - 0.4) + 1, "#5a4432");
}

/** The root from a sapling at `a` to him at `b`: how much of it is there (from him
 *  out), and whether anything runs in it. */
export function drawTie(c: Ctx, b: Vec2, seed: number, there: number, alive: boolean, now: number, sap: readonly [string, string, string] = [SAP_DARK, SAP, SAP_HOT]): void {
  const len = Math.hypot(b.x, b.y);
  if (len < 8) return;
  const [nx, ny] = [-b.y / len, b.x / len];
  const [p1, p2] = [hash(seed) * TAU, hash(seed + 5) * TAU];
  const at = (u: number): Vec2 => {
    const w = Math.sin(Math.PI * u) * (9 * Math.sin(u * 7 + p1) + 4.5 * Math.sin(u * 17 + p2) + 2 * Math.sin(u * 41));
    return { x: Math.round(b.x * u + nx * w), y: Math.round(b.y * u + ny * w * 0.8) };
  };
  const n = Math.round(len);
  const pts: Vec2[] = [];
  for (let i = Math.round(n * (1 - there)); i <= n; i++) pts.push(at(i / n));
  const line = (ink: string, w: number, dy: number) => {
    c.fillStyle = ink;
    for (const p of pts) c.fillRect(p.x - (w >> 1), p.y - (w >> 1) + dy, w, w);
  };
  line("rgba(0,0,0,0.4)", 6, 2);
  line(BARK[0], 5, 0);
  line(BARK[2], 3, 0);
  if (!alive) return;
  line(sap[0], 2, 0);
  // Life, a swallow at a time, on its way to him.
  const first = n - pts.length + 1;
  pts.forEach((p, i) => {
    const q = (((first + i) / 46 - now * 1.5) % 1 + 1) % 1;
    if (q > 0.36) return;
    c.fillStyle = q > 0.1 && q < 0.26 ? sap[2] : sap[1];
    const w = q > 0.1 && q < 0.26 ? 3 : 2;
    c.fillRect(p.x - 1, p.y - 1, w, w);
  });
}

// --- the brambles --------------------------------------------------------------------------

/** Dark canes, their thorns no paler than they must be to be seen. */
const VINE = ["#120c0b", "#291a17", "#46302a", "#674a3b", "#7d5f4a"];
const THORN = "#9c8464";
const GREEN = ["#1b2f18", "#2a4a22", "#3d642b"];
export const CLUMP_W = 84;
const CLUMP_H = 62;
export const CLUMP_FOOT = 46;
const KINDS = 7;
/** How far up a clump is, in the pictures of it. */
const SIZES = [0.24, 0.6, 1.1, 1] as const;
const POP_MS = 70;

const clumps = new Map<number, HTMLCanvasElement>();
export function clumpArt(kind: number, size: number): HTMLCanvasElement {
  const key = kind * 10 + size;
  let cv = clumps.get(key);
  if (cv) return cv;
  const made = canvas(CLUMP_W, CLUMP_H);
  cv = made.cv;
  const c = made.c;
  c.translate(CLUMP_W / 2, CLUMP_FOOT);
  const s = SIZES[size];
  const flat = Math.min(1, s);
  const k = kind * 37;
  // What it stands on is lost in the dark of it.
  for (let i = 0; i < 6; i++) disc(c, (hash(k + i * 2.1) - 0.5) * 38 * flat, (hash(k + i * 3.3) - 0.5) * 12 * flat, 13 * flat, 5 * flat, i < 3 ? "#0e0a0b" : "#181110");
  for (let i = 0; i < 4; i++) {
    // A cane arches over from one spot on the floor to another.
    const side = i % 2 ? 1 : -1;
    const [x0, x1] = [-side * (10 + 18 * hash(k + i)), side * (16 + 18 * hash(k + i + 9))];
    const [y0, y1] = [-6 + i * 3 + 4 * hash(k + i + 3), -5 + i * 4 + 4 * hash(k + i + 6)];
    const h = (15 + 19 * hash(k + i * 5)) * s;
    const pts: Pt[] = Array.from({ length: 71 }, (_, j) => {
      const u = j / 70;
      const w = Math.sin(Math.PI * u ** 0.8);
      return { x: (x0 + (x1 - x0) * u) * (0.4 + 0.6 * flat), y: y0 + (y1 - y0) * u - h * w, r: 2.3 - 1.3 * u };
    });
    for (let j = 8; j < 66; j += 11) {
      const p = pts[j];
      const out = (j + i) % 2 ? 1 : -1;
      c.fillStyle = VINE[0];
      c.fillRect(Math.round(p.x) + out * 2 - 1, Math.round(p.y) - 5, 3, 5);
      c.fillStyle = THORN;
      c.fillRect(Math.round(p.x) + out * 2, Math.round(p.y) - 4, 1, 4);
    }
    wood(c, pts, VINE);
    // Leaves by threes, where the light gets in.
    if (s > 0.5)
      for (let j = 0; j < 2; j++) {
        const p = pts[14 + Math.floor(hash(k + i * 7 + j) * 44)];
        const [x, y] = [Math.round(p.x), Math.round(p.y)];
        c.fillStyle = VINE[0];
        c.fillRect(x - 4, y - 2, 9, 5);
        c.fillStyle = GREEN[1];
        c.fillRect(x - 3, y - 1, 3, 2);
        c.fillRect(x + 1, y - 1, 3, 2);
        c.fillStyle = GREEN[(i + j) % 3 ? 2 : 0];
        c.fillRect(x - 1, y - 3, 3, 3);
      }
  }
  if (kind % 3 === 0 && s > 0.5)
    for (let i = 0; i < 3; i++) {
      const [x, y] = [Math.round((hash(k + i * 8) - 0.5) * 34), Math.round(-4 - 10 * hash(k + i * 6))];
      disc(c, x, y, 2, 2, VINE[0]);
      disc(c, x, y, 1, 1, "#8c2424");
    }
  clumps.set(key, cv);
  return cv;
}

interface Tuft {
  x: number;
  y: number;
  kind: number;
  late: number;
}
interface Thicket {
  key: string;
  /** [n]: what the n-th step takes (from 1), sprite pixels from the field's corner. */
  steps: Tuft[][];
  /** Whatever is up for good, painted, and how many steps of it. */
  cv: HTMLCanvasElement;
  c: Ctx;
  baked: number;
  left: number;
  /** The floor the next step takes, lit. */
  lit: { n: number; cv: HTMLCanvasElement } | null;
}
const thickets = new Map<string, Thicket>();
/** They go on under the edge of the picture, as the floor does. */
const BELOW = 130;

function thicketOf(uid: string, b: Brambles, ratio: number, floor: Floor): Thicket {
  const key = [ratio, Math.round(floor.x0), Math.round(floor.x1), Math.round(floor.y0), b.to.x, b.to.y].join(":");
  let k = thickets.get(uid);
  if (k?.key === key) return k;
  const steps: Tuft[][] = Array.from({ length: BRAMBLES_STEPS + 1 }, () => []);
  const boxes = Array.from({ length: BRAMBLES_STEPS + 1 }, (_, n) => clearing(b, n));
  let i = 0;
  const [a, z] = [floor.x0 * ratio + 22, floor.x1 * ratio - 22];
  const across = Math.ceil((z - a) / 31);
  for (let y = floor.y0 * ratio + 12, r = 0; y < (FIELD_HEIGHT + BELOW) * ratio; y += 14, r++) {
    for (let j = 0; j <= across; j++) {
      i++;
      // (The rows are set like bricks, and the last ones stand at the walls.)
      const q = Math.max(0, Math.min(1, (j + (r % 2) / 2 - 0.25) / across));
      const at = { x: a + (z - a) * q + (hash(i) - 0.5) * 12, y: y + (hash(i + 0.5) - 0.5) * 8 };
      const p = { x: at.x / ratio, y: at.y / ratio - FEET };
      const n = boxes.findIndex((box, q) => q > 0 && !inClearing(box, p, -7));
      if (n > 0) steps[n].push({ ...at, kind: Math.floor(hash(i * 1.7) * KINDS), late: hash(i * 2.3) * 260 });
    }
  }
  for (const s of steps) s.sort((p, q) => p.y - q.y);
  // (Nothing of them is on the walls.)
  const left = Math.floor(floor.x0 * ratio) - 2;
  const made = canvas(Math.ceil(floor.x1 * ratio) + 2 - left, Math.ceil((FIELD_HEIGHT + BELOW) * ratio) + 20);
  k = { key, steps, ...made, baked: 0, left, lit: null };
  thickets.set(uid, k);
  return k;
}

const tuft = (c: Ctx, t: Tuft, size: number): void =>
  c.drawImage(clumpArt(t.kind, size), Math.round(t.x) - CLUMP_W / 2, Math.round(t.y) - CLUMP_FOOT);

/** From where to where a box runs in the row `y`, or null. */
function row(box: Box, y: number): [number, number] | null {
  if (y < box.y0 || y > box.y1) return null;
  const v = Math.max(0, box.y0 + box.round - y, y - box.y1 + box.round);
  const cut = box.round - Math.sqrt(Math.max(0, box.round ** 2 - v ** 2));
  return [box.x0 + cut, box.x1 - cut];
}

/** The floor the n-th step will take: red, with a burning edge where it will stop. */
function litArt(k: Thicket, b: Brambles, n: number, ratio: number, floor: Floor): HTMLCanvasElement {
  if (k.lit?.n === n) return k.lit.cv;
  const { cv, c } = canvas(k.cv.width, k.cv.height);
  const [was, next] = [clearing(b, n - 1), clearing(b, n)];
  const px = (x: number) => Math.round(x * ratio) - k.left;
  let prev: [number, number] | null = null;
  for (let y = Math.round(floor.y0 * ratio); y < k.cv.height; y++) {
    const at = y / ratio - FEET;
    // The first step takes everything up to the walls.
    const out: [number, number] | null = n === 1 ? [floor.x0, floor.x1] : row(was, at);
    const now = row(next, at);
    if (out) {
      c.fillStyle = "rgba(214,62,34,0.24)";
      const [l, r] = [px(out[0]), px(out[1])];
      if (!now) c.fillRect(l, y, r - l, 1);
      else {
        c.fillRect(l, y, px(now[0]) - l, 1);
        c.fillRect(px(now[1]), y, r - px(now[1]), 1);
      }
    }
    const edge = now && ([px(now[0]), px(now[1])] as [number, number]);
    if (edge) {
      // As wide as the edge steps from row to row, so that it has no holes.
      const [pl, pr] = prev ?? [(edge[0] + edge[1]) / 2, (edge[0] + edge[1]) / 2];
      for (const [ink, grow] of [["rgba(28,8,8,0.7)", 2], ["#e4502e", 0]] as const) {
        c.fillStyle = ink;
        c.fillRect(Math.min(edge[0], pl) - 1 - grow, y, Math.abs(edge[0] - pl) + 3 + grow, prev ? 1 : 2);
        c.fillRect(Math.min(edge[1], pr) - 1, y, Math.abs(edge[1] - pr) + 3 + grow, prev ? 1 : 2);
      }
    } else if (prev) {
      c.fillStyle = "#e4502e";
      c.fillRect(prev[0], y - 1, prev[1] - prev[0], 2);
    }
    prev = edge;
  }
  k.lit = { n, cv };
  return cv;
}

function drawBrambles(ctx: Ctx, k: number, u: Unit, b: Brambles, frac: number, ratio: number, floor: Floor, gone: number): void {
  const th = thicketOf(u.uid, b, ratio, floor);
  const { step, lit, since } = brambleStep(b);
  const ms = (since + (gone >= 0 ? 0 : frac)) * TICK;
  const settled = lit || ms > 260 + POP_MS * SIZES.length ? step : step - 1;
  while (th.baked < settled) {
    th.baked++;
    th.c.setTransform(1, 0, 0, 1, -th.left, 0);
    for (const t of th.steps[th.baked]) tuft(th.c, t, SIZES.length - 1);
  }
  inPixels(ctx, { x: 0, y: 0 }, k, (c) => {
    if (gone >= 0) c.globalAlpha = Math.ceil((1 - gone / WITHER_MS) * 4) / 4;
    if (lit && step < BRAMBLES_STEPS && gone < 0) {
      // It flares three times before they come.
      c.globalAlpha = clamp01(since / 4) * (0.72 + 0.28 * Math.sin((since / BRAMBLES_LIT) * Math.PI * 6 - 1.5));
      c.drawImage(litArt(th, b, step + 1, ratio, floor), th.left, 0);
      c.globalAlpha = 1;
    }
    c.drawImage(th.cv, th.left, 0);
    c.beginPath();
    c.rect(th.left, 0, th.cv.width, th.cv.height);
    c.clip();
    if (lit) {
      // Shoots, here and there, then more of them.
      const p = since / BRAMBLES_LIT;
      for (const t of th.steps[step + 1] ?? []) if (t.late / 260 < (p - 0.3) * 1.2) tuft(c, t, 0);
    } else
      for (const t of settled < step ? th.steps[step] : []) tuft(c, t, Math.max(0, Math.min(SIZES.length - 1, Math.floor((ms - t.late) / POP_MS) + 1)));
  });
  ctx.globalAlpha = 1;
}
const WITHER_MS = 1100;

// --- all of it ------------------------------------------------------------------------------

/** The step each boss's brambles have been heard and felt to take. */
const taken = new Map<string, number>();
const shaken = new Set<string>();

export function observeTreant(units: readonly Unit[], now: number, fresh: boolean): void {
  if (fresh) {
    taken.clear();
    shaken.clear();
    thickets.clear();
  }
  for (const u of units) {
    if (u.growth && !shaken.has(u.uid)) {
      shaken.add(u.uid);
      if (!fresh) shakeRoom(now, u.growth.kind === "cage" ? 4 : 2);
    }
    if (!u.brambles || u.state === "dead") continue;
    const { step, lit } = brambleStep(u.brambles);
    if (lit || (taken.get(u.uid) ?? 0) >= step) continue;
    taken.set(u.uid, step);
    if (!fresh) shakeRoom(now, 4);
  }
}

/** How long it has been gone, in ms; below 0: it is not. */
const goneFor = (u: Unit, now: number): number => (u.state === "dead" ? deadFor(u, now) * 1000 : -1);

/** On the floor, under everybody. */
export function drawTreantGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number, floor: Floor): void {
  for (const u of units) {
    const gone = goneFor(u, now);
    if (u.brambles && gone < WITHER_MS) drawBrambles(ctx, k, u, u.brambles, frac, ratio, floor, gone);
  }
  for (const u of units) {
    const mv = u.state === "dead" ? undefined : u.bossMove;
    if (mv && HIS.has(mv.id)) {
      // (Till what comes up there is there: it is a tick behind the move.)
      const still = (until: number, kind: Growth["kind"]) =>
        mv.t < until || (mv.t <= until + 1 && !units.some((o) => o.growth?.kind === kind && o.growth.by === u.uid && o.state !== "dead"));
      if (mv.id === "root_cage" && still(CAGE_SHUTS, "cage")) {
        const at = ringAt(mv, units.find((o) => o.uid === mv.wants));
        inPixels(ctx, { x: at.x, y: at.y + FEET }, k, (c) => drawReach(c, { ...mv, aim: at }, frac, ratio));
      }
      if (mv.id === "saplings" && still(SOW_BURSTS, "sapling"))
        (mv.spots ?? []).forEach((s, i) =>
          inPixels(ctx, { x: s.x, y: s.y + FEET }, k, (c) => {
            drawTie(c, { x: (u.pos.x - s.x) * ratio, y: (u.pos.y - s.y) * ratio }, i * 31 + 7, clamp01((mv.t + frac - 5) / (SOW_BURSTS - 9)), true, now);
            drawBed(c, mv.t + frac, i * 31 + 7);
          })
        );
    }
    if (u.growth?.kind !== "sapling") continue;
    const him = units.find((b) => b.uid === u.growth!.by);
    const gone = goneFor(u, now);
    const there = gone < 0 ? 1 : 1 - gone / 520;
    if (!him || there <= 0) continue;
    // (The same root that was laid for it.)
    const seed = units.filter((o) => o.growth?.kind === "sapling" && o.growth.by === him.uid).indexOf(u) * 31 + 7;
    inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => drawTie(c, { x: (him.pos.x - u.pos.x) * ratio, y: (him.pos.y - u.pos.y) * ratio }, seed, there, gone < 0 && him.state !== "dead", now));
  }
}

/** What he has grown: `near`, what of it stands in front of whoever is in it. False:
 *  there is nothing left of it to see. */
export function drawGrowth(ctx: Ctx, k: number, u: Unit, near: boolean, frac: number, now: number): boolean {
  const g = u.growth!;
  const gone = goneFor(u, now);
  if (gone > (g.kind === "cage" ? (u.eaten ? SINK_MS : WRECK_MS) : LIES_MS)) return false;
  inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => (g.kind === "cage" ? drawCage(c, u, g, near, frac, gone) : drawSapling(c, u, g, frac, gone)));
  return true;
}
/** How high it stands over the floor, in sprite pixels. */
export const growthTop = (g: Growth): number => (g.kind === "cage" ? CAGE_H + 8 : 60);
