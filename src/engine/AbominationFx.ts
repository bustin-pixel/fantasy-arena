// ============================================================================
// AbominationFx — the hook on its chain and the threads of the Abomination's big
// moves (kits/abomination does them, engine/BossFx shows them with everybody
// else's). His own pictures have the arm that throws and hauls; what leaves his
// hand is drawn here, because it goes wherever the one it catches stands.
//
// All of it in sprite pixels, round the ground he stands on.
// ============================================================================

import type { BattleSnapshot, BossMove, Unit, Vec2 } from "@/types";
import { getUnitDef } from "@/data/units";
import { APART_FLY, backFrom, cameEmpty, draggedTo, HOOK_HOME, HOOK_LANDS, HOOK_PULLS, HOOK_THROWN, PARTS_TORN } from "@/engine/kits/abomination";
import { disc, pixelLine } from "@/engine/pixels";

type Ctx = CanvasRenderingContext2D;
type P = [number, number];
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

/** The end of the arm the chain hangs from, by the way he looks: whirling, the arm
 *  out, and the two pulls of the haul (tools/blender-sprites/boss_moves). */
const CAP: readonly (readonly [whirl: P, out: P, pull: P, pulled: P])[] = [
  [[33, -109], [-2, -43], [29, -60], [36, -72]],
  [[23, -117], [32, -46], [35, -71], [23, -81]],
  [[0, -125], [46, -65], [21, -85], [-4, -88]],
  [[-22, -118], [34, -80], [-6, -86], [-28, -79]],
  [[-33, -103], [2, -83], [-29, -75], [-36, -62]],
  [[-23, -88], [-31, -75], [-35, -59], [-23, -48]],
  [[0, -91], [-46, -66], [-21, -55], [4, -52]],
  [[23, -101], [-33, -54], [6, -57], [28, -63]],
];
/** His chest, where the threads come out. */
const CHEST: readonly P[] = [[-2, -66], [3, -63], [6, -68], [6, -68], [2, -66], [-3, -63], [-6, -69], [-6, -71]];

const DARK = "#1c2018";
const IRON = "#868c98";
const IRON_LIGHT = "#b4bac4";
const IRON_DIM = "#4d525e";
const THREAD = "#cfc4a4";
const THREAD_DIM = "#5a4a3c";

/** Ticks one turn of the whirling hook takes: the four pictures of his arm. */
const TURN = 8;
/** One pull of the haul. */
const PULL = 3;

// --- which picture of his ---------------------------------------------------------

export function hookFrame(t: number): number {
  if (t < 3) return 0;
  if (t < HOOK_THROWN) return 1 + (Math.floor(((t - 3) / TURN) * 4) % 4);
  if (t < HOOK_THROWN + 2) return 5;
  if (t < HOOK_PULLS) return 6;
  if (t < HOOK_HOME) return 7 + (Math.floor((t - HOOK_PULLS) / PULL) % 2);
  return 9;
}

// --- the hook and its chain -----------------------------------------------------

/** Where the one on the hook is between two ticks. */
export const hanging = (mv: BossMove, frac: number): Vec2 => draggedTo(mv, mv.over?.t ?? mv.t - 1 + frac);

/** The hook, its shank along (dx, dy). */
function drawHook(g: Ctx, [x, y]: P, dx: number, dy: number): void {
  const n: P = [dy, -dx];
  const pts: P[] = [[x - dx * 3, y - dy * 3], [x + dx * 7, y + dy * 7]];
  for (let i = 1; i <= 6; i++) {
    const a = (i / 6) * Math.PI * 1.15;
    const [c, s] = [6 * (1 - Math.cos(a)), 6 * Math.sin(a)];
    pts.push([x + dx * (7 + s) + n[0] * c, y + dy * (7 + s) + n[1] * c]);
  }
  const put = (off: number, w: number, ink: string, from = 0) => {
    g.fillStyle = ink;
    pixelLine(g, pts.slice(from).map(([a, b]): P => [a + off, b + off]), w, true);
  };
  put(-1, 5, DARK);
  put(0, 3, IRON);
  g.fillStyle = IRON_LIGHT;
  pixelLine(g, pts.slice(0, 4), 1, true);
}

/** Links along a line that hangs `sag` low in the middle. */
function drawChain(g: Ctx, a: P, b: P, sag: number): void {
  const n = Math.max(2, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 6));
  const at = (q: number): P => [a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q + sag * 4 * q * (1 - q)];
  const pts = Array.from({ length: n + 1 }, (_, i) => at(i / n));
  g.fillStyle = DARK;
  pixelLine(g, pts.map(([x, y]): P => [x - 1, y - 1]), 4, true);
  for (let i = 0; i < n; i++) {
    // A link seen flat, a link seen on its edge.
    g.fillStyle = i % 2 ? IRON_DIM : IRON_LIGHT;
    pixelLine(g, [pts[i], at((i + 0.62) / n)], i % 2 ? 1 : 2, true);
  }
}

/** The floor's own marks: which way it will fly, and the scrape of whoever comes back. */
export function drawHookGround(g: Ctx, mv: BossMove, ratio: number, frac: number): void {
  const t = mv.t + frac;
  const flat = (p: Vec2): P => [(p.x - mv.from.x) * ratio, (p.y - mv.from.y) * ratio];
  if (t < HOOK_LANDS) {
    const [x, y] = flat(mv.aim);
    const far = Math.hypot(x, y);
    g.fillStyle = "#e4502e";
    g.globalAlpha = 0.6 * clamp01(t / 4);
    const stop = far - mv.mark!.r * ratio * 0.9;
    for (let d = 34 + ((t * 2) % 14); d < stop; d += 14) {
      for (let i = 0; i < 6; i++) g.fillRect(Math.round((x * (d + i)) / far), Math.round((y * (d + i)) / far), 2, 2);
    }
    g.globalAlpha = 1;
    return;
  }
  if (!mv.caught || t <= HOOK_PULLS) return;
  const p = clamp01((Math.max(t, mv.over?.t ?? 0) - HOOK_PULLS) / (HOOK_HOME - HOOK_PULLS));
  const [a, b] = [flat(mv.caught), flat(hanging(mv, frac))];
  g.globalAlpha = 0.45 * clamp01((1.35 - p) / 0.6);
  g.fillStyle = "#0d0a0b";
  for (const [off, w] of [[-7, 3], [4, 4]] as const) pixelLine(g, [[a[0] + off, a[1]], [b[0] + off, b[1]]], w, true);
  g.globalAlpha = 1;
}

/** Over everybody's heads. `dir`: the way he looks; `prey`: still alive on the hook. */
export function drawHookOver(g: Ctx, mv: BossMove, dir: number, ratio: number, frac: number, prey: boolean): void {
  const t = mv.t + (cameEmpty(mv) ? 2 : 1) * frac;
  if (t < 3 || t >= HOOK_HOME) return;
  const [whirl, out, pull, pulled] = CAP[dir];
  const field = (p: Vec2, up: number): P => [(p.x - mv.from.x) * ratio, (p.y - mv.from.y) * ratio - up];
  if (t < HOOK_THROWN) {
    // Round and round over his head, a paler hook trailing the true one.
    const put = (when: number, alpha: number) => {
      const a = ((when - 3) / TURN) * Math.PI * 2;
      const wide = 18 + 22 * clamp01((when - 3) / 8);
      const c: P = [whirl[0], whirl[1] - 2];
      const h: P = [c[0] + Math.cos(a) * wide, c[1] + Math.sin(a) * wide * 0.36];
      g.globalAlpha = alpha;
      if (alpha === 1) drawChain(g, c, h, 2);
      const way = Math.hypot(Math.cos(a), Math.sin(a) * 0.36);
      drawHook(g, h, Math.cos(a) / way, (Math.sin(a) * 0.36) / way);
    };
    put(t - 1.5, 0.22);
    put(t - 0.8, 0.4);
    put(t, 1);
    g.globalAlpha = 1;
    return;
  }
  let from = out;
  let to: P;
  let sag = 0;
  if (t < HOOK_LANDS) {
    const p = clamp01((t - HOOK_THROWN) / (HOOK_LANDS - HOOK_THROWN));
    const end = field(mv.aim, 14);
    to = [out[0] + (end[0] - out[0]) * p, out[1] + (end[1] - out[1]) * p - 34 * 4 * p * (1 - p)];
    sag = 10 * p;
  } else {
    const p = clamp01((t - HOOK_PULLS) / (HOOK_HOME - HOOK_PULLS));
    if (t >= HOOK_PULLS) from = Math.floor((t - HOOK_PULLS) / PULL) % 2 ? pulled : pull;
    if (mv.over) {
      // Torn off: it flies back into his hand.
      const q = clamp01((t - backFrom(mv)) / (HOOK_HOME - backFrom(mv)));
      const off = field(hanging(mv, frac), 24);
      to = [off[0] + (from[0] - off[0]) * q, off[1] + (from[1] - off[1]) * q - 22 * 4 * q * (1 - q)];
      sag = 12 * (1 - q);
    } else if (mv.caught) to = field(hanging(mv, frac), prey ? 24 : 4);
    else {
      // Nobody there: it comes back over the floor.
      const end = field(mv.aim, 3);
      to = [end[0] * (1 - p * 0.9), end[1] * (1 - p * 0.9)];
      sag = 8 * (1 - p);
    }
  }
  drawChain(g, from, to, sag);
  const d = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1;
  drawHook(g, to, (to[0] - from[0]) / d, (to[1] - from[1]) / d);
}

// --- threads ----------------------------------------------------------------------

/** One thread, drawn as far as `grown`, shivering. */
function thread(g: Ctx, a: P, b: P, sag: number, grown: number, seed: number, t: number): void {
  const n = Math.max(3, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 9));
  const pts: P[] = [];
  for (let i = 0; i <= n; i++) {
    const q = i / n;
    if (q > grown) break;
    const shiver = Math.sin(t * 1.7 + i * 1.3 + seed) * 1.2 * Math.sin(Math.PI * q);
    pts.push([a[0] + (b[0] - a[0]) * q + shiver, a[1] + (b[1] - a[1]) * q + sag * 4 * q * (1 - q)]);
  }
  if (pts.length < 2) return;
  g.fillStyle = THREAD_DIM;
  pixelLine(g, pts.map(([x, y]): P => [x, y + 1]), 1, true);
  g.fillStyle = THREAD;
  pixelLine(g, pts, 1, true);
}

/** Fresh Parts: threads out of his chest into the one who fell, and the arm that
 *  comes back along them. */
export function drawSewing(g: Ctx, snap: BattleSnapshot, boss: Unit, dir: number, ratio: number, frac: number): void {
  const mv = boss.bossMove!;
  const t = mv.t + frac;
  if (t < 3 || t >= PARTS_TORN + 2) return;
  const chest = CHEST[dir];
  const body: P = [(mv.aim.x - mv.from.x) * ratio, (mv.aim.y - mv.from.y) * ratio - 5];
  const grown = clamp01((t - 3) / 7);
  const slack = 1 - clamp01((t - 9) / 6);
  [[-5, -6, 16], [2, 0, 9], [6, 5, 20]].forEach(([dx, dy, sag], i) =>
    thread(g, [chest[0] + dx * 0.6, chest[1] + dy], [body[0] + dx, body[1] + dy * 0.4], sag * (0.25 + slack), grown, i * 2.1, t)
  );
  const q = clamp01((t - 20) / (PARTS_TORN - 20));
  if (q <= 0) return;
  // It gives, then it comes: tumbling end over end.
  const p = q * q;
  const side = body[0] < chest[0] ? -1 : 1;
  const x = body[0] + (chest[0] + side * 16 - body[0]) * p;
  const y = body[1] + (chest[1] + 8 - body[1]) * p - 12 * 4 * p * (1 - p);
  const a = p * Math.PI * 2.5 + 0.4;
  const [dx, dy] = [Math.cos(a) * 9, Math.sin(a) * 9];
  const owner = snap.units.find((u) => u.state === "dead" && u.team !== boss.team && u.pos.x === mv.aim.x && u.pos.y === mv.aim.y);
  const sleeve = owner ? getUnitDef(owner.defId).color : "#6e593d";
  const arm: P[] = [[x - dx, y - dy], [x, y - 1], [x + dx, y + dy]];
  g.fillStyle = DARK;
  pixelLine(g, arm.map(([u, v]): P => [u - 1, v - 1]), 6, true);
  g.fillStyle = sleeve;
  pixelLine(g, arm.slice(0, 2), 4, true);
  g.fillStyle = "#b98f74";
  pixelLine(g, arm.slice(1), 4, true);
  disc(g, x - dx, y - dy, 2, 2, "#7c1f1c");
}

/** Comes Apart: the threads that pull his pieces home, along the floor. */
export function drawPulls(g: Ctx, snap: BattleSnapshot, boss: Unit, ratio: number, frac: number): void {
  const t = boss.bossMove!.t + frac;
  const grown = clamp01((t - APART_FLY - 8) / 8);
  if (grown <= 0) return;
  let i = 0;
  for (const u of snap.units) {
    if (!u.limb || u.team !== boss.team || u.state === "dead") continue;
    const to: P = [(u.pos.x - boss.pos.x) * ratio, (u.pos.y - boss.pos.y) * ratio - 5];
    const side = to[0] < 0 ? -1 : 1;
    for (const off of [-3, 4]) thread(g, [side * 12 + off, -9 + off], [to[0], to[1] + off * 0.7], 3, grown, (i += 1.7), t);
  }
}
