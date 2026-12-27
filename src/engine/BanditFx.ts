// ============================================================================
// BanditFx — what the Bandit King's big moves look like (kits/banditKing does them,
// engine/BossFx shows them with everybody else's).
//
//   Fan of Knives      five thin lines on the floor, then five knives along them, that
//                      stick in the wall (or the floor, where there is no wall).
//   Call the Guards    rings from his lips; the shove; what he drinks and what he
//                      spills. The bottle flies and breaks.
//   Price on a Head    a bag of gold in the air and on the floor, and a wanted poster
//                      with the face of whoever is meant, over that one's head.
//   Hostage            the ring round whom he is after, and round him the time it has.
//                      His arm and his blade go over whoever he holds.
//
// All in whole sprite pixels. What does not move is painted once and kept.
// ============================================================================
import type { BossMove, FloorMark, Unit, Vec2 } from "@/types";
import { dir8Index, getMoveFrame, type PixelFrame } from "@/assets/imageSprites";
import { drawFace } from "@/components/keep/sprites";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { canvas, clamp01, css, dust, ease, grit, hash, inPixels, seedOf, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { cry } from "@/engine/EntranceWilds";
import {
  BAG_LANDS, BAG_THROWN, DRINK_TICKS, DROPS_TICKS, FIRST_GULP, GRABS, GULP_EVERY, GULPS, HOLDS, KNIFE_FLIGHT, KNIVES_FLY, LINES_LIT, SHOVES, STAGGERS, WHISTLES,
} from "@/engine/kits/banditKingBeats";
import { shakeRoom } from "@/engine/MotionFx";
import { disc, pixelLine } from "@/engine/pixels";
import { dizzy } from "@/engine/SeraphFx";
import { ring } from "@/engine/WardenFx";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";

const FEET = 26;
const TICK = 50;
interface Room {
  x0: number;
  y0: number;
  x1: number;
}
const STEEL: Rgb[] = [[255, 243, 196], [223, 230, 238], [157, 170, 184], [108, 119, 137], [60, 68, 84]];
const GOLD: Rgb[] = [[255, 243, 196], [255, 217, 122], [232, 176, 75], [200, 140, 52], [90, 50, 18]];
const GLASS: Rgb[] = [[200, 255, 224], [47, 174, 116], [29, 107, 76]];
const WINE: Rgb[] = [[196, 84, 92], [142, 40, 56], [84, 20, 34]];
const FLOOR_DUST: Rgb = [139, 124, 104];
const RED: Rgb = [228, 80, 46];

// --- which picture of his ---------------------------------------------------------

const turn = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);

export function banditClip({ id, t, ticks, over, caughtAt }: BossMove): [clip: string, frame: number] {
  if (id === "fan_of_knives") return ["knives", t < 4 ? 0 : t < KNIVES_FLY - 1 ? turn(t, 6, 1, 2) : t < KNIVES_FLY + 2 ? 3 : t < KNIVES_FLY + 8 ? 4 : 5];
  if (id === "call_guards") return ["whistle", t < 4 ? 0 : t < WHISTLES - 2 ? 1 : t < WHISTLES + 6 ? 2 : 3];
  if (id === "drinks") {
    if (over || t >= DRINK_TICKS - 8) return ["drink", 4];
    if (t < FIRST_GULP - 6) return ["drink", t < 12 ? 0 : 3];
    // Bottoms up for a gulp, then a breath.
    const c = (t - FIRST_GULP + 6) % GULP_EVERY;
    return ["drink", c < 11 ? turn(c, 3, 1, 2) : 3];
  }
  if (id === "bottle_drops") return ["spill", t < 7 ? 0 : t < DROPS_TICKS - 6 ? turn(t, 6, 1, 2) : 3];
  if (id === "price") return ["price", t < 4 ? 0 : t < 9 ? 1 : t < BAG_THROWN - 1 ? 2 : t < BAG_THROWN + 5 ? 3 : t < ticks - 3 ? 4 : 5];
  if (over) {
    const s = t - over.t;
    if (over.how === "flung") return ["hold", 2];
    if (over.how === "hurt") return ["spill", s < STAGGERS - 6 ? turn(s, 6, 1, 2) : 3];
    return over.how === "missed" ? ["grab", 0] : ["spill", 3];
  }
  if (caughtAt !== undefined) return ["hold", turn(t, 8, 0, 2)];
  return ["grab", t < GRABS ? 0 : 1];
}

/** Of him, what is in front of whoever he holds: his arm and his blade. */
export function armOver(by: Unit): PixelFrame | null {
  const mv = by.bossMove;
  if (mv?.id !== "hostage" || mv.caughtAt === undefined || mv.over) return null;
  return getMoveFrame(by.defId, 0, "hold_over", banditClip(mv)[1]);
}

/** Where the one he holds hangs, from his feet (sprite px), and how long it takes to get
 *  there out of where it stood. */
const IN_ARM = { x: 4, up: 29 };
const PULLED = 5;
export function inHisArm(u: Unit, by: Unit, frac: number, ratio: number): { pos: Vec2; lift: number } {
  const mv = by.bossMove!;
  const p = ease(clamp01((mv.t + frac - mv.caughtAt!) / PULLED));
  const from = mv.caught ?? u.pos;
  const to = { x: by.pos.x + IN_ARM.x / ratio, y: by.pos.y + 1 };
  return { pos: { x: from.x + (to.x - from.x) * p, y: Math.max(from.y + (to.y - from.y) * p, to.y) }, lift: (IN_ARM.up / ratio + 1) * p };
}

/** A place on him by the way he faces (sprite px from his feet): so far to his left, in
 *  front of him, over the floor. */
const onHim = (dir: number, side: number, front: number, high: number): Vec2 => {
  const [s, q] = [Math.sin((dir * Math.PI) / 4), Math.cos((dir * Math.PI) / 4)];
  return { x: Math.round(side * q + front * s), y: Math.round(-high - 0.5 * (side * s - front * q)) };
};
const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
const THROWS = [36, 54, 88] as const;
const TOSSES = [32, 48, 104] as const;
const SPILLS = [70, 16, 92] as const;
const LIPS = [6, 34, 106] as const;

// --- the knives -----------------------------------------------------------------------

const LONG = 21;
/** A throwing knife with its point at x, y; `buried` of it in the wall. */
function knife(c: Ctx, x: number, y: number, a: number, buried = 0): void {
  const [ux, uy] = [Math.cos(a), Math.sin(a)];
  const spot = (d: number): [number, number] => [x - ux * d, y - uy * d];
  const line = (from: number, to: number, w: number, ink: string, dx = 0, dy = 0) => {
    if (to >= from) return;
    c.fillStyle = ink;
    const [p, q] = [spot(from), spot(Math.max(to, buried))];
    pixelLine(c, [[p[0] - w / 2 + dx, p[1] - w / 2 + dy], [q[0] - w / 2 + dx, q[1] - w / 2 + dy]], w, true);
  };
  line(LONG + 1, -1, 4, "#150a0e");
  line(LONG, 14, 2, "#8a7056");
  line(14, 0, 2, css(STEEL[1]));
  // Poison along one edge.
  line(12, 2, 1, "#8fd95e", uy > 0.4 ? 1 : 0, Math.abs(uy) > 0.4 ? 0 : 1);
}

interface Flight {
  /** On the floor, from his feet and as far as it goes (sprite px); how high its end is. */
  x: number;
  y: number;
  high: number;
  hand: Vec2;
  angle: number;
}
const ways = new WeakMap<FloorMark["pos"], Flight & { ratio: number }>();
/** The way one of them flies: the line it lit up, on to the wall itself. */
function wayOf(m: { pos: Vec2; to?: Vec2 }, hand: Vec2, ratio: number, room: Room): Flight {
  const known = ways.get(m.to!);
  if (known && known.ratio === ratio) return known;
  const [dx, dy] = [m.to!.x - m.pos.x, m.to!.y - m.pos.y];
  const side = dx > 0 && m.to!.x > FIELD_WIDTH - 13 ? room.x1 - 3 : dx < 0 && m.to!.x < 13 ? room.x0 + 3 : null;
  const top = m.to!.y < 73;
  const far = side !== null ? (side - m.pos.x) / dx : top ? (room.y0 - FEET - m.pos.y) / dy : 1;
  const x = dx * far * ratio;
  const y = dy * far * ratio;
  const high = top ? 30 : side !== null ? 20 : m.to!.y > FIELD_HEIGHT - 29 ? 2 : 6;
  const f = { x, y, high, hand, angle: Math.atan2(y - high - hand.y, x - hand.x), ratio };
  ways.set(m.to!, f);
  return f;
}
const inAir = (f: Flight, p: number): Vec2 => ({ x: f.hand.x + (f.x - f.hand.x) * p, y: f.hand.y + (f.y - f.high - f.hand.y) * p });

/** One line: thin and hot, in a faint band as wide as the knife cuts. */
function drawLine(c: Ctx, f: Flight, r: number, t: number): void {
  const L = Math.hypot(f.x, f.y / MARK_DEPTH);
  const [ux, uy] = [f.x / L, f.y / MARK_DEPTH / L];
  const p = ease((t - LINES_LIT) / 6);
  const gone = clamp01((t - KNIVES_FLY) / 5);
  if (p <= 0 || gone >= 1) return;
  const near = 26;
  const end = near + (L - near) * p;
  // The band, row by row, so that nothing in it is painted twice.
  c.fillStyle = css(RED);
  c.globalAlpha = 0.13 * (1 - gone);
  const [ya, yb] = [near * uy, end * uy];
  const w = r + 1;
  for (let y = Math.floor((Math.min(ya, yb) - w) * MARK_DEPTH); y <= (Math.max(ya, yb) + w) * MARK_DEPTH; y++) {
    const v = (y + 0.5) / MARK_DEPTH;
    // |x*uy - v*ux| <= w and near <= x*ux + v*uy <= end
    let [lo, hi] = [-9999, 9999];
    const cut = (k: number, a: number, b: number) => {
      if (Math.abs(k) < 1e-4) {
        if (a > 0 || b < 0) lo = 9999;
        return;
      }
      lo = Math.max(lo, Math.min(a / k, b / k));
      hi = Math.min(hi, Math.max(a / k, b / k));
    };
    cut(uy, v * ux - w, v * ux + w);
    cut(ux, near - v * uy, end - v * uy);
    if (hi > lo) c.fillRect(Math.round(lo), y, Math.round(hi) - Math.round(lo), 1);
  }
  // The line, and light that runs out along it.
  const soon = clamp01((t - KNIVES_FLY + 7) / 6);
  c.globalAlpha = 1 - gone;
  const pt = (d: number): [number, number] => [ux * d, uy * d * MARK_DEPTH];
  c.fillStyle = "rgba(28,8,8,0.7)";
  pixelLine(c, [[pt(near)[0] - 1, pt(near)[1] - 1], [pt(end)[0] - 1, pt(end)[1] - 1]], 3, true);
  c.fillStyle = css(soon > 0.5 ? [255, 176, 120] : RED);
  pixelLine(c, [pt(near), pt(end)], 1, true);
  c.fillStyle = "#fff0c8";
  for (let d = near + ((t * 11) % 46); d < end; d += 46) pixelLine(c, [pt(d), pt(Math.min(end, d + 9 + 14 * soon))], 1, true);
  c.globalAlpha = 1;
}

// --- gold ---------------------------------------------------------------------------------

function coin(c: Ctx, x: number, y: number, up = false): void {
  c.fillStyle = css(GOLD[4]);
  c.fillRect(x - 2, y - (up ? 3 : 1), 4, up ? 6 : 4);
  c.fillRect(x - 3, y - (up ? 2 : 0), 6, up ? 4 : 2);
  c.fillStyle = css(GOLD[2]);
  c.fillRect(x - 2, y - (up ? 2 : 1), 4, up ? 4 : 2);
  c.fillStyle = css(GOLD[1]);
  c.fillRect(x - 2, y - (up ? 2 : 1), 2, 1);
}
let bags: { shut: HTMLCanvasElement; open: HTMLCanvasElement } | null = null;
/** The bag as it flies (its middle in the middle) and as it lies there, gold run out of
 *  it (its foot at 26, 30). */
function bagArt(): { shut: HTMLCanvasElement; open: HTMLCanvasElement } {
  if (bags) return bags;
  const sack = (c: Ctx, x: number, y: number) => {
    disc(c, x, y, 11, 10, "#150a0e");
    disc(c, x, y, 10, 9, "#8a7056");
    disc(c, x - 2, y - 2, 7, 6, "#b89c7a");
    disc(c, x - 4, y - 4, 3, 2, "#d9c49a");
    disc(c, x + 4, y + 5, 4, 2, "#5f4a38");
  };
  const shut = canvas(30, 34);
  sack(shut.c, 15, 21);
  for (const [x, w, y, ink] of [[10, 10, 4, "#150a0e"], [11, 8, 5, "#b89c7a"], [12, 6, 8, "#150a0e"], [12, 6, 10, css(GOLD[2])]] as const) {
    shut.c.fillStyle = ink;
    shut.c.fillRect(x, y, w, ink === "#150a0e" ? 6 : 3);
  }
  const open = canvas(54, 38);
  const { c } = open;
  sack(c, 19, 21);
  // Its mouth, on its side, and what runs out of it.
  disc(c, 29, 22, 5, 7, "#150a0e");
  disc(c, 29, 22, 4, 6, "#5f4a38");
  disc(c, 30, 23, 3, 4, css(GOLD[3]));
  for (let i = 0; i < 26; i++) {
    const d = hash(i * 3.7);
    coin(c, Math.round(30 + 17 * d + 4 * hash(i * 1.3) - 2), Math.round(24 + 9 * hash(i * 5.1) * (0.5 + d) - 2 * (1 - d)), i % 5 === 0);
  }
  return (bags = { shut: shut.cv, open: open.cv });
}

const LETTERS: Record<string, string[]> = {
  W: ["10001", "10001", "10101", "10101", "01010"],
  A: ["010", "101", "111", "101", "101"],
  N: ["1001", "1101", "1011", "1001", "1001"],
  T: ["111", "010", "010", "010", "010"],
  E: ["111", "100", "110", "100", "111"],
  D: ["110", "101", "101", "101", "110"],
};
const SHEET = { w: 32, h: 39 };
const posters = new Map<string, HTMLCanvasElement>();
/** WANTED, a face, and what it is worth. */
function posterOf(defId: string): HTMLCanvasElement {
  let cv = posters.get(defId);
  if (cv) return cv;
  const { w, h } = SHEET;
  const p = canvas(w, h);
  cv = p.cv;
  const { c } = p;
  const rect = (x: number, y: number, a: number, b: number, ink: string) => {
    c.fillStyle = ink;
    c.fillRect(x, y, a, b);
  };
  rect(0, 1, w, h - 2, "#2a1a12");
  rect(1, 0, w - 2, h, "#2a1a12");
  rect(1, 1, w - 2, h - 2, "#d9c49a");
  rect(1, 1, w - 2, 1, "#f0e2bc");
  rect(1, h - 3, w - 2, 2, "#b89c7a");
  for (let i = 0; i < 26; i++) rect(1 + Math.floor(hash(i * 2.3) * (w - 3)), 1 + Math.floor(hash(i * 4.9) * (h - 3)), 1 + (i % 2), 1, "#c7b083");
  // A corner gone, and a nail.
  rect(w - 3, h - 2, 3, 2, "rgba(0,0,0,0)");
  c.clearRect(w - 2, h - 2, 2, 2);
  let x = 3;
  for (const l of "WANTED") {
    LETTERS[l].forEach((row, j) => [...row].forEach((on, i) => on === "1" && rect(x + i, 4 + j, 1, 1, "#5a1218")));
    x += LETTERS[l][0].length + 1;
  }
  rect(5, 11, 22, 18, "#2a1a12");
  rect(6, 12, 20, 16, "#8a7056");
  const drawn = drawFace(c, defId, 8, 12, 16, 2);
  for (let i = 0; i < 3; i++) coin(c, 9 + i * 7, 33, true);
  if (drawn) posters.set(defId, cv);
  return cv;
}

// --- what has happened -------------------------------------------------------------------------

type Kind = "stuck" | "shove" | "gulp" | "splash" | "smash" | "torn" | "rush" | "caught" | "cut";
const LASTS: Record<Kind, number> = { stuck: 5, shove: 0.6, gulp: 0.9, splash: 0.7, smash: 4.6, torn: 0.8, rush: 0.7, caught: 0.45, cut: 0.35 };
interface After {
  kind: Kind;
  pos: Vec2;
  at: number;
  seed: number;
  /** From its spot, in sprite px. */
  off?: Vec2;
  angle?: number;
  defId?: string;
  size?: number;
}
const after: After[] = [];
const did = new Set<string>();
/** The gold he has put down, by whose it is. */
const gold = new Map<string, { pos: Vec2; at: number; off?: number }>();
/** Who has a price on their head, and since when. */
const wanted = new Map<string, { uid: string; at: number }>();
/** How much he had spilled, and when he was last hit with the bottle at his lips. */
const spilt = new Map<string, number>();
let clock = 0;
let lastSim = 0;
let lastWall = 0;

/** Where the bag comes down: before him, towards whoever is meant. */
const bagAt = (mv: BossMove): Vec2 => {
  const [dx, dy] = [mv.aim.x - mv.from.x, mv.aim.y - mv.from.y];
  const l = Math.max(1, Math.hypot(dx, dy));
  const d = Math.min(78, Math.max(50, l * 0.55));
  return { x: Math.min(FIELD_WIDTH - 40, Math.max(40, mv.from.x + (dx / l) * d)), y: Math.min(FIELD_HEIGHT - 50, Math.max(100, mv.from.y + (dy / l) * d)) };
};
/** Where the bottle breaks, from his feet (sprite px). */
const breaksAt = (mv: BossMove): Vec2 => onHim(facing(mv), 88, 26, 0);
const BREAKS = 9;

/** `sim`: seconds of the fight so far. */
export function observeBandit(units: readonly Unit[], now: number, ratio: number, fresh: boolean, sim: number): void {
  clock += sim > lastSim ? sim - lastSim : Math.max(0, now - lastWall);
  [lastSim, lastWall] = [sim, now];
  if (fresh) {
    after.length = 0;
    did.clear();
    gold.clear();
    wanted.clear();
    spilt.clear();
  }
  for (const u of units) {
    if (u.defId !== "bandit_king") continue;
    const mv = u.state === "dead" ? undefined : u.bossMove;
    const seed = seedOf(u.uid);
    const once = (key: string, on: boolean, then: () => void) => {
      if (!on) did.delete(u.uid + key);
      else if (!did.has(u.uid + key)) {
        did.add(u.uid + key);
        if (!fresh) then();
      }
    };
    const leave = (kind: Kind, pos: Vec2, more: Partial<After> = {}) => after.push({ kind, pos: { ...pos }, at: clock, seed, ...more });
    once("stuck", mv?.id === "fan_of_knives" && mv.t >= KNIVES_FLY + KNIFE_FLIGHT, () => {
      for (const m of mv!.marks!) {
        const f = ways.get(m.to!);
        if (f) leave("stuck", mv!.from, { off: { x: f.x, y: f.y - f.high }, angle: f.angle, seed: seed + Math.round(f.x) });
      }
    });
    once("shove", mv?.id === "drinks" && mv.t >= SHOVES, () => {
      for (const g of units) if (g.guards === u.uid && g.state !== "dead") leave("shove", g.pos);
      shakeRoom(now, 4);
    });
    const gulp = mv?.id === "drinks" && !mv.over ? Math.floor((mv.t - FIRST_GULP) / GULP_EVERY) : -1;
    if (gulp >= 0 && gulp < GULPS) once(`gulp${gulp}`, true, () => leave("gulp", u.pos, { off: onHim(facing(mv!), ...LIPS), seed: seed + gulp }));
    else for (let i = 0; i < GULPS; i++) did.delete(`${u.uid}gulp${i}`);
    if (mv?.id === "drinks") {
      const had = spilt.get(u.uid) ?? 0;
      if (mv.cracks! > had + 0.02 && !fresh) leave("splash", u.pos, { off: onHim(facing(mv), 26, 34, 92), size: mv.cracks! - had, seed: seed + mv.t });
      spilt.set(u.uid, mv.cracks!);
    } else spilt.delete(u.uid);
    once("smash", mv?.id === "bottle_drops" && mv.t >= BREAKS, () => leave("smash", mv!.from, { off: breaksAt(mv!) }));
    once("bag", mv?.id === "price" && mv.t >= BAG_LANDS, () => gold.set(u.uid, { pos: bagAt(mv!), at: clock }));
    // The poster hangs as long as the price stands.
    const b = u.state === "dead" ? undefined : u.king?.bounty;
    const was = wanted.get(u.uid);
    if (b && was?.uid !== b.uid) wanted.set(u.uid, { uid: b.uid, at: fresh ? -9 : clock });
    if (was && b?.uid !== was.uid) {
      const e = units.find((o) => o.uid === was.uid);
      if (e) leave("torn", e.pos, { defId: e.defId });
      if (!b) wanted.delete(u.uid);
    }
    const g = gold.get(u.uid);
    if (g && !b && mv?.id !== "price") {
      g.off ??= clock;
      if (clock - g.off > 0.8) gold.delete(u.uid);
    }
    once("rush", mv?.id === "hostage" && !!mv.air && mv.t >= mv.air[0], () => {
      leave("rush", mv!.from);
      shakeRoom(now, 3);
    });
    once("caught", mv?.id === "hostage" && mv.caughtAt !== undefined, () => {
      leave("caught", u.pos);
      shakeRoom(now, 5);
    });
    once("cut", mv?.id === "hostage" && mv.over?.how === "flung", () => leave("cut", u.pos));
  }
  for (let i = after.length - 1; i >= 0; i--) if (clock - after[i].at > LASTS[after[i].kind]) after.splice(i, 1);
}

/** On the floor, under everybody. */
export function drawBanditGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number, room: Room): void {
  for (const a of after) {
    const s = clock - a.at;
    const fade = clamp01((LASTS[a.kind] - s) / 0.7);
    const at = { x: a.pos.x, y: a.pos.y + FEET };
    if (a.kind === "stuck")
      inPixels(ctx, at, k, (c) => {
        // It quivers a moment.
        const q = Math.sin(s * 70) * 0.13 * Math.max(0, 1 - s / 0.35);
        c.globalAlpha = fade;
        knife(c, a.off!.x, a.off!.y, a.angle! + q, 5);
        c.globalAlpha = 1;
      });
    if (a.kind === "smash")
      inPixels(ctx, at, k, (c) => {
        const { x, y } = a.off!;
        const r = 17 * ease(s / 0.25);
        c.globalAlpha = 0.85 * fade;
        for (const [dx, dy, p] of [[0, 0, 1], [13, 3, 0.55], [-12, 4, 0.45], [5, -5, 0.5]] as const) disc(c, x + dx * (r / 17), y + dy * (r / 17), r * p, r * p * 0.45, css(WINE[2]));
        disc(c, x - 3, y - 1, r * 0.55, r * 0.2, css(WINE[1]));
        c.globalAlpha = fade;
        for (let i = 0; i < 9; i++) {
          if (s < 0.2) break;
          const [px, py] = [Math.round(x + (hash(i * 3.1) - 0.5) * 44), Math.round(y + (hash(i * 7.3) - 0.5) * 16)];
          c.fillStyle = css(GLASS[2]);
          c.fillRect(px, py, 3 + (i % 2), 2);
          c.fillStyle = css(GLASS[i % 3 ? 1 : 0]);
          c.fillRect(px, py, 2, 1);
        }
        c.globalAlpha = 1;
      });
  }
  for (const u of units) {
    if (u.defId !== "bandit_king" || u.state === "dead") continue;
    // (Painted while he comes in, not in the middle of a move.)
    bagArt();
    const mv = u.bossMove;
    const t = mv ? mv.t + frac : 0;
    if (mv?.id === "fan_of_knives")
      inPixels(ctx, { x: mv.from.x, y: mv.from.y + FEET }, k, (c) => {
        const hand = onHim(facing(mv), ...THROWS);
        for (const m of mv.marks!) drawLine(c, wayOf(m, hand, ratio, room), m.r * ratio, t);
      });
    if (mv?.id === "drinks" && mv.cracks! > 0.02)
      inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
        // What he has lost of it so far.
        const { x, y } = onHim(facing(mv), 26, 34, 0);
        const r = 6 + 17 * mv.cracks!;
        c.globalAlpha = 0.85;
        disc(c, x, y + 4, r, r * 0.45, css(WINE[2]));
        disc(c, x + r * 0.7, y + 6, r * 0.5, r * 0.24, css(WINE[2]));
        disc(c, x - 2, y + 3, r * 0.5, r * 0.2, css(WINE[1]));
        c.globalAlpha = 1;
      });
    if (mv?.id === "hostage" && !mv.over) {
      if (mv.caughtAt === undefined) {
        const prey = units.find((o) => o.uid === mv.wants);
        if (prey)
          inPixels(ctx, { x: prey.pos.x, y: prey.pos.y + FEET }, k, (c) => {
            const p = ease(t / (GRABS + 2));
            c.globalAlpha = clamp01(t / 3);
            disc(c, 0, 0, 22, 22 * MARK_DEPTH * 0.7, `rgba(${RED},0.16)`);
            const R = 54 - 30 * p;
            for (let i = 0; i < 4; i++) {
              // Four claws that close on it.
              const a = (i / 4) * TAU + TAU / 8 + p * 0.8;
              const pts = [-0.32, -0.16, 0, 0.16, 0.32].map((d) => [Math.cos(a + d) * R, Math.sin(a + d) * R * 0.62] as [number, number]);
              c.fillStyle = "rgba(28,8,8,0.8)";
              pixelLine(c, pts.map(([x, y]) => [x - 1, y - 1]), 4, true);
              c.fillStyle = css(RED);
              pixelLine(c, pts, 2, true);
            }
            c.globalAlpha = 1;
          });
      } else
        inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
          // The time it has: the ring runs full.
          const p = clamp01((t - mv.caughtAt!) / HOLDS);
          const n = 260;
          for (let i = 0; i < n; i++) {
            const a = (i / n) * TAU - TAU / 4;
            const [x, y] = [Math.round(Math.cos(a) * 60), Math.round(Math.sin(a) * 60 * 0.42)];
            const on = i / n <= p;
            c.fillStyle = on ? css(RED) : "rgba(28,8,8,0.55)";
            c.fillRect(x - 1, y - 1, 3, on ? 3 : 2);
            if (on) {
              c.fillStyle = "#ffb47a";
              c.fillRect(x, y - 1, 1, 1);
            }
          }
        });
    }
  }
  for (const g of gold.values())
    inPixels(ctx, { x: g.pos.x, y: g.pos.y + FEET }, k, (c) => {
      const s = clock - g.at;
      c.globalAlpha = g.off === undefined ? 1 : clamp01(1 - (clock - g.off) / 0.8);
      disc(c, 2, 1, 24, 7, "rgba(8,5,8,0.4)");
      c.drawImage(bagArt().open, -26, -30);
      // One coin after the other catches the light.
      const i = Math.floor(s / 0.55);
      const q = (s / 0.55) % 1;
      if (q < 0.45) {
        const [x, y] = [Math.round(8 + 14 * hash(i * 3.3)), Math.round(-4 + 6 * hash(i * 5.9))];
        c.fillStyle = css(GOLD[0]);
        c.fillRect(x - 2, y, 5, 1);
        c.fillRect(x, y - 2, 1, 5);
      }
      c.globalAlpha = 1;
    });
  for (const { uid, at } of wanted.values()) {
    const e = units.find((o) => o.uid === uid);
    if (!e || e.state === "dead" || e.heldBy) continue;
    inPixels(ctx, { x: e.pos.x, y: e.pos.y + FEET }, k, (c) => {
      const p = ease((clock - at) / 0.35);
      const spin = clock * 0.9;
      c.globalAlpha = p;
      disc(c, 0, 0, 26, 26 * 0.62, `rgba(${GOLD[2]},0.14)`);
      for (let i = 0; i < 6; i++) {
        const a = spin + (i / 6) * TAU;
        const pts = [0, 0.18, 0.36, 0.54].map((d) => [Math.cos(a + d) * (46 - 20 * p), Math.sin(a + d) * (46 - 20 * p) * 0.62] as [number, number]);
        c.fillStyle = css(GOLD[4]);
        pixelLine(c, pts.map(([x, y]) => [x, y + 1]), 2, true);
        c.fillStyle = css(GOLD[2]);
        pixelLine(c, pts, 1, true);
      }
      c.globalAlpha = 1;
    });
  }
}

/** Over everybody. */
export function drawBanditOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, ratio: number, room: Room): void {
  for (const u of units) {
    if (u.defId !== "bandit_king" || u.state === "dead") continue;
    const mv = u.bossMove;
    if (!mv) continue;
    const t = mv.t + frac;
    const ms = t * TICK;
    inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
      const p = (t - KNIVES_FLY) / KNIFE_FLIGHT;
      if (mv.id === "fan_of_knives" && p >= 0 && p < 1)
        for (const m of mv.marks!) {
          const f = wayOf(m, onHim(facing(mv), ...THROWS), ratio, room);
          for (const [late, w, a] of [[0.16, 1, 0.3], [0.09, 2, 0.5]] as const) {
            c.globalAlpha = a;
            c.fillStyle = css(STEEL[1]);
            const [from, to] = [inAir(f, Math.max(0, p - late)), inAir(f, p)];
            pixelLine(c, [[from.x, from.y], [to.x, to.y]], w, true);
          }
          c.globalAlpha = 1;
          const at = inAir(f, p);
          knife(c, at.x, at.y, f.angle);
        }
      if (mv.id === "call_guards") cry(c, ms, (WHISTLES - 2) * TICK, 690, -84, 62, STEEL[0]);
      if (mv.id === "bottle_drops" && t < BREAKS) {
        // Out of his hand, over and over, on to the floor.
        const q = t / BREAKS;
        const [a, b] = [onHim(facing(mv), ...SPILLS), breaksAt(mv)];
        const [x, y] = [a.x + (b.x - a.x) * q, a.y + (b.y - a.y) * q - 46 * 4 * q * (1 - q) * 0.6];
        const an = t * 0.85;
        const [ux, uy] = [Math.cos(an), Math.sin(an)];
        c.fillStyle = "#150a0e";
        pixelLine(c, [[x - ux * 9 - 4, y - uy * 9 - 4], [x + ux * 9 - 4, y + uy * 9 - 4]], 9, true);
        pixelLine(c, [[x + ux * 9 - 2, y + uy * 9 - 2], [x + ux * 17 - 2, y + uy * 17 - 2]], 5, true);
        c.fillStyle = css(GLASS[2]);
        pixelLine(c, [[x - ux * 8 - 3, y - uy * 8 - 3], [x + ux * 8 - 3, y + uy * 8 - 3]], 7, true);
        c.fillStyle = css(GLASS[1]);
        pixelLine(c, [[x - ux * 8 - 2, y - uy * 8 - 3], [x + ux * 16 - 1, y + uy * 16 - 1]], 3, true);
        for (let i = 0; i < 9; i++) {
          const s = t - 1 - i * 0.7;
          if (s < 0) continue;
          c.fillStyle = css(WINE[i % 2]);
          c.fillRect(Math.round(a.x + (b.x - a.x) * (i * 0.08) + (hash(i) - 0.5) * 12), Math.round(a.y - 14 * s * 0.6 + 1.5 * s * s), 2, 2);
        }
      }
      if (mv.id === "price" && t >= BAG_THROWN && t < BAG_LANDS) {
        const q = (t - BAG_THROWN) / (BAG_LANDS - BAG_THROWN);
        const a = onHim(facing(mv), ...TOSSES);
        const to = bagAt(mv);
        const b = { x: (to.x - mv.from.x) * ratio, y: (to.y - mv.from.y) * ratio - 10 };
        disc(c, a.x + (b.x - a.x) * q, b.y + 10, 5 + 6 * q, 2 + 2 * q, "rgba(8,5,8,0.4)");
        c.save();
        c.translate(Math.round(a.x + (b.x - a.x) * q), Math.round(a.y + (b.y - a.y) * q - 34 * 4 * q * (1 - q)));
        // Four ways up, not a smear of angles.
        c.rotate((Math.floor(q * 6) % 4) * (Math.PI / 2));
        c.drawImage(bagArt().shut, -15, -20);
        c.restore();
      }
      if (mv.id === "hostage" && mv.over?.how === "hurt" && t > mv.over.t + 2) dizzy(c, -114, ms, clamp01((mv.over.t + STAGGERS - t) / 5));
    });
  }
  for (const g of gold.values()) {
    const ms = (clock - g.at) * 1000;
    if (ms > 1300) continue;
    inPixels(ctx, { x: g.pos.x, y: g.pos.y + FEET }, k, (c) => {
      dust(c, ms, { at: 0, n: 8, r: 26, color: FLOOR_DUST });
      grit(c, ms, { at: 0, n: 22, colors: [GOLD[1], GOLD[2], GOLD[0], GOLD[3]], vx: 95, vy: 130, seed: 11, spread: 8, lie: 500 });
    });
  }
  for (const a of after) {
    const s = clock - a.at;
    const ms = s * 1000;
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      if (a.kind === "shove") {
        dust(c, ms, { at: 0, n: 12, r: 44, color: FLOOR_DUST, life: 560, seed: a.seed });
        if (s < 0.4) ring(c, 14 + 46 * ease(s / 0.4), FLOOR_DUST, 0.25 + 0.6 * (s / 0.4), a.seed, 2);
      }
      if (a.kind === "gulp") {
        const { x, y } = a.off!;
        for (let i = 0; i < 5; i++) {
          const q = (s - i * 0.07) / 0.6;
          if (q <= 0 || q >= 1) continue;
          c.globalAlpha = 1 - q;
          c.fillStyle = css(GLASS[i % 2]);
          c.fillRect(Math.round(x + 12 + (hash(a.seed + i) - 0.5) * 22), Math.round(y - 8 - 26 * q), i % 2 ? 3 : 2, i % 2 ? 3 : 2);
        }
        // It does him good.
        for (let i = 0; i < 8; i++) {
          const q = (s - 0.1 - 0.05 * i) / 0.5;
          if (q <= 0 || q >= 1) continue;
          const [px, py] = [Math.round((hash(a.seed + i * 3.3) - 0.5) * 84), Math.round(-20 - 60 * hash(a.seed + i * 5.1) - 20 * q)];
          c.globalAlpha = Math.sin(q * Math.PI);
          c.fillStyle = "#8fd95e";
          c.fillRect(px - 2, py, 5, 1);
          c.fillRect(px, py - 2, 1, 5);
        }
        c.globalAlpha = 1;
      }
      if (a.kind === "splash") {
        const n = Math.min(16, 4 + Math.round(a.size! * 60));
        grit(c, ms, { at: 0, x: a.off!.x, y: a.off!.y, n, colors: [WINE[0], WINE[1], GLASS[0]], vx: 60, vy: 70, g: 420, seed: a.seed, spread: 4 });
      }
      if (a.kind === "smash") {
        grit(c, ms, { at: 0, x: a.off!.x, y: a.off!.y, n: 26, colors: [GLASS[1], GLASS[0], GLASS[2], WINE[0], WINE[1]], vx: 110, vy: 130, seed: a.seed, spread: 6 });
      }
      if (a.kind === "rush") dust(c, ms, { at: 0, n: 10, r: 34, color: FLOOR_DUST, life: 620, seed: a.seed });
      if (a.kind === "caught") {
        dust(c, ms, { at: 0, n: 9, r: 40, color: FLOOR_DUST, seed: a.seed });
      }
      if (a.kind === "cut") {
        // One stroke of light where the blade went.
        const q = s / 0.35;
        const pts = Array.from({ length: 13 }, (_, i) => {
          const v = i / 12;
          return [-46 + 84 * v, -52 - 16 * Math.sin(v * Math.PI)] as [number, number];
        });
        const [lo, hi] = [Math.floor(13 * clamp01(q * 2 - 1)), Math.ceil(13 * clamp01(q * 2.6))];
        c.fillStyle = css(STEEL[1]);
        pixelLine(c, pts.slice(lo, hi), 3, true);
        c.fillStyle = "#ffffff";
        pixelLine(c, pts.slice(lo, hi), 1, true);
      }
    });
  }
  // The posters, over everything.
  const { w, h } = SHEET;
  for (const { uid, at } of wanted.values()) {
    const e = units.find((o) => o.uid === uid);
    if (!e || e.state === "dead" || e.heldBy) continue;
    inPixels(ctx, { x: e.pos.x, y: e.pos.y + FEET }, k, (c) => {
      // It rolls open, and sways a little.
      const p = ease((clock - at) / 0.3);
      const y = OVER_HEAD - h + Math.round(Math.sin(clock * 2.2));
      const rows = Math.max(3, Math.round(h * p));
      c.drawImage(posterOf(e.defId), 0, 0, w, rows, -w / 2, y, w, rows);
      if (p < 1) {
        c.fillStyle = "#2a1a12";
        c.fillRect(-w / 2 - 1, y + rows - 1, w + 2, 4);
        c.fillStyle = "#b89c7a";
        c.fillRect(-w / 2, y + rows, w, 2);
      }
    });
  }
  for (const a of after) {
    if (a.kind !== "torn") continue;
    const s = clock - a.at;
    inPixels(ctx, { x: a.pos.x, y: a.pos.y + FEET }, k, (c) => {
      // In two, and gone.
      c.globalAlpha = clamp01((LASTS.torn - s) / 0.4);
      const cv = posterOf(a.defId!);
      const y = OVER_HEAD - h + Math.round(70 * s * s);
      for (const side of [0, 1]) c.drawImage(cv, (side * w) / 2, 0, w / 2, h, Math.round((side ? 1 : -w / 2 - 1) + (side ? 1 : -1) * 16 * s), y + (side ? Math.round(10 * s) : 0), w / 2, h);
      c.globalAlpha = 1;
    });
  }
}
/** The foot of the poster, over the feet of whoever it is about: over its bar. */
const OVER_HEAD = -70;
