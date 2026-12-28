// What the mimic looks like at work (kits/rares/mimic does the moves): its tongue and who is
// on it, a ring of teeth on the floor, sharp gold, a crawl round the walls, and four arms
// more than anybody needs. It wears the suit of the chest it was taken for.
import type { BossMove, Unit, Vec2 } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { picture } from "@/engine/EntrancePixels";
import {
  ARMS, ARMS_BURST, ARMS_LEFT, COINS_FLY, COINS_HALF, COINS_R, CRAWL_DROPS, CRAWL_LANDS, CRAWL_LEAPS, MEAL_BITE, MEAL_OUT, MEAL_UP, SHUT_BURSTS, SHUT_CLOSES, TONGUE_BITES, TONGUE_GOES, TONGUE_OUT, WAKE_AT,
  WAKE_BITES, WAKE_STANDS,
} from "@/engine/kits/rares/beats";
import { hauled, served } from "@/engine/kits/rares/mimic";
import { frameAt } from "./goblin";
import {
  atFeet, clamp01, closing, crash, css, danger, disc, dust, ease, FEET, FLOOR_DUST, grit, hash, laneMark, MARK_DEPTH, offset, pixelLine, ring, roundMark, slice, steps, TAU, turn, wave, DUSTS,
  type Ctx, type RareLook, type Rgb, type Scene, type Standing,
} from "./core";

/** Outline, shade, skin, light: its tongue, and the skin of its arms. */
const MEAT: Rgb[] = [[42, 8, 20], [140, 36, 58], [204, 78, 92], [244, 148, 148]];
const SKIN: Rgb[] = [[26, 17, 24], [89, 72, 82], [134, 114, 122], [176, 160, 160]];
const GOLD: Rgb[] = [[255, 240, 170], [246, 196, 76], [190, 128, 40]];
const TOOTH: Rgb[] = [[250, 238, 200], [216, 190, 128], [40, 14, 18]];
const SPLINTERS: Rgb[] = [[168, 112, 62], [104, 64, 36], [214, 190, 160]];
const SPIT: Rgb[] = [[222, 206, 190], [190, 96, 104], [236, 224, 214]];

/** The middle of its mouth from its feet, picture by picture, in each of the eight views. */
type Mouths = readonly (readonly (readonly [number, number])[])[];
const TONGUE_AT: Mouths = [
  [[0, -87], [0, -94], [1, -95], [0, -46], [0, -85], [0, -64]],
  [[-3, -97], [-13, -101], [-13, -103], [26, -61], [-16, -92], [9, -76]],
  [[-5, -98], [-18, -97], [-19, -99], [37, -77], [-23, -87], [13, -83]],
  [[-3, -91], [-13, -86], [-14, -87], [26, -84], [-16, -73], [9, -82]],
  [[0, -81], [0, -74], [-1, -74], [0, -80], [0, -61], [0, -75]],
  [[3, -91], [13, -86], [13, -86], [-26, -84], [16, -73], [-9, -82]],
  [[5, -97], [18, -96], [19, -97], [-37, -76], [23, -86], [-13, -82]],
  [[3, -97], [13, -101], [14, -102], [-26, -61], [16, -92], [-9, -76]],
];
const SPIT_AT: Mouths = [
  [[0, -80], [0, -85], [1, -87], [0, -51]],
  [[0, -90], [-4, -95], [-4, -96], [23, -66]],
  [[-1, -92], [-7, -95], [-7, -97], [32, -81]],
  [[0, -87], [-4, -87], [-5, -90], [23, -87]],
  [[0, -78], [0, -78], [-1, -79], [0, -83]],
  [[0, -87], [4, -87], [4, -89], [-23, -87]],
  [[1, -91], [7, -94], [7, -95], [-32, -80]],
  [[0, -90], [4, -95], [5, -95], [-23, -66]],
];
const ARMS_AT: Mouths = [
  [[0, -47], [0, -70], [0, -67], [1, -68], [0, -56], [0, -70]],
  [[6, -62], [-3, -83], [-3, -80], [-3, -81], [9, -72], [7, -85]],
  [[8, -68], [-4, -85], [-4, -82], [-5, -83], [14, -81], [10, -93]],
  [[6, -63], [-3, -76], [-3, -72], [-4, -74], [9, -77], [7, -88]],
  [[0, -53], [0, -65], [0, -60], [-1, -61], [0, -68], [0, -78]],
  [[-6, -64], [3, -77], [3, -73], [3, -74], [-9, -78], [-7, -89]],
  [[-8, -68], [4, -85], [4, -82], [5, -82], [-14, -81], [-10, -93]],
  [[-6, -61], [3, -82], [3, -79], [4, -79], [-9, -71], [-7, -84]],
];

const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
const mouth = (of: Mouths, dir: number, frame: number): Vec2 => {
  const [x, y] = of[dir]?.[frame] ?? [0, -80];
  return { x, y };
};
/** Which picture of the move it is in. */
function pose(mv: BossMove, t = mv.t): [clip: string, frame: number] {
  const left = mv.ticks - t;
  if (mv.id === "mimic_wakes") return ["wake", frameAt(WAKE_AT, t)];
  if (mv.id === "tongue_lash") {
    if (t < TONGUE_GOES) return ["tongue", t < 5 ? 0 : turn(t, 3, 1, 2)];
    if (mv.over?.how === "missed" || mv.over?.how === "hurt") return ["tongue", left > 5 ? 3 : 5];
    return ["tongue", t < TONGUE_GOES + TONGUE_OUT + 1 ? 3 : t < TONGUE_BITES ? 4 : 5];
  }
  if (mv.id === "snap_shut") return ["shut", t < SHUT_CLOSES ? 0 : t < SHUT_BURSTS ? turn(t, 2, 1, 2) : t < SHUT_BURSTS + 6 ? 3 : turn(t, 7, 4, 2)];
  if (mv.id === "coin_spit") return ["spit", t < 4 ? 0 : t < COINS_FLY ? turn(t, 3, 1, 2) : left > 4 ? 3 : 0];
  if (mv.id === "spider_crawl") {
    if (t < CRAWL_DROPS) return ["pounce", 0];
    if (t < CRAWL_LEAPS) return ["crawl", (t - CRAWL_DROPS) % 8];
    return ["pounce", t < CRAWL_LANDS ? 1 : t < CRAWL_LANDS + 5 ? 2 : left > 6 ? 3 : 4];
  }
  if (t < ARMS_BURST) return ["arms", 0];
  if (mv.over) return ["arms", left > 4 ? 4 : 5];
  // The lid is down on somebody from the bite until it spits him out.
  const eats = mv.preyUid ? t - mv.caughtAt! : -1;
  return ["arms", eats > MEAL_BITE && eats <= MEAL_OUT ? 4 : t < ARMS_BURST + 5 ? 1 : turn(t, 3, 2, 2)];
}

/** Something long and soft or bony through these points: a dark line round it, light on top. */
function limb(c: Ctx, pts: readonly [number, number][], wide: (i: number) => number, inks: readonly Rgb[]): void {
  const each = (grow: number, dy: number, ink: string) => {
    c.fillStyle = ink;
    for (let i = 0; i + 1 < pts.length; i++) {
      const [[x0, y0], [x1, y1]] = [pts[i], pts[i + 1]];
      const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
      for (let j = 0; j <= n; j++) {
        const w = Math.max(1, Math.round(wide(i + j / n) + grow));
        c.fillRect(Math.round(x0 + ((x1 - x0) * j) / n - w / 2), Math.round(y0 + ((y1 - y0) * j) / n - w / 2) + dy, w, w);
      }
    }
  };
  each(2, 0, css(inks[0]));
  each(0, 0, css(inks[1]));
  each(-1.6, -1, css(inks[2]));
  each(-4, -1, css(inks[3]));
}

/** The tongue's tip, from its feet; null while it is in its mouth. */
function tipOf(s: Scene, u: Unit, mv: BossMove, t: number): { x: number; y: number; prey?: Unit } | null {
  if (t < TONGUE_GOES) return null;
  // Empty: home it goes, from as far as it got.
  if (mv.over?.how === "missed" || mv.over?.how === "hurt") {
    const p = 1 - ease((t - mv.over.t) / 6);
    const to = offset(u.pos, mv.over.how === "hurt" ? hauled(mv, u.pos, mv.over.t) : mv.mark?.to ?? mv.aim, s.ratio);
    return p <= 0 ? null : { x: to.x * p, y: to.y * p - 8 };
  }
  if (mv.caught && !mv.over) {
    const p = offset(u.pos, hauled(mv, u.pos, t), s.ratio);
    const prey = s.units.find((e) => e.uid === mv.preyUid);
    return { x: p.x, y: p.y - 24 - rises(mv, t) * s.ratio, prey };
  }
  if (mv.over) return null;
  // Out faster than anybody can look.
  const p = ease((t - TONGUE_GOES) / TONGUE_OUT);
  const to = offset(u.pos, mv.mark!.to!, s.ratio);
  return { x: to.x * p, y: to.y * p - 20 };
}
/** Whoever is on it comes off the floor close to the teeth (field units). */
const HIGH = 40;
export const rises = (mv: BossMove, t: number): number => HIGH * clamp01((t - mv.caughtAt! - 6) / (TONGUE_BITES - mv.caughtAt! - 6)) ** 2;
/** Whoever is on the tongue. */
export function onTongue(by: Unit, frac: number): { pos: Vec2; lift: number } {
  const mv = by.bossMove!;
  return { pos: hauled(mv, by.pos, mv.t + frac), lift: rises(mv, mv.t + frac) };
}
export const tongueHolds = (by: Unit): boolean => by.bossMove?.id === "tongue_lash";

function tongue(c: Ctx, from: Vec2, to: Vec2, t: number, loose: boolean): void {
  const L = Math.hypot(to.x - from.x, to.y - from.y) || 1;
  const n = Math.max(3, Math.round(L / 9));
  const [nx, ny] = [-(to.y - from.y) / L, (to.x - from.x) / L];
  const pts = Array.from({ length: n + 1 }, (_, i): [number, number] => {
    const v = i / n;
    // It hangs a little, and a wave runs along it.
    const w = Math.sin(v * Math.PI) * (loose ? 5 : 2.2) * Math.sin(v * 9 - t * 0.9);
    const sag = Math.sin(v * Math.PI) * Math.min(12, L * 0.06);
    return [from.x + (to.x - from.x) * v + nx * w, from.y + (to.y - from.y) * v + ny * w + sag];
  });
  limb(c, pts, (i) => 8 - 3 * (i / n), MEAT);
  if (loose) {
    disc(c, to.x, to.y, 6, 5, css(MEAT[0]));
    disc(c, to.x, to.y, 5, 4, css(MEAT[2]));
    disc(c, to.x - 1, to.y - 1, 2, 1, css(MEAT[3]));
  }
}
/** Twice round whoever it has. */
function coils(c: Ctx, at: Vec2, front: boolean): void {
  for (const y of [-5, 3]) {
    const half = Array.from({ length: 9 }, (_, i): [number, number] => {
      const a = (front ? 0 : Math.PI) + (i / 8) * Math.PI;
      return [at.x + Math.cos(a) * 13, at.y + y + Math.sin(a) * 4];
    });
    limb(c, half, () => 5, MEAT);
  }
}

/** Whoever it is eating: up in its hand to its mouth, and then head first in it, until it
 *  spits him out. */
export function inItsHand(by: Unit, frac: number, ratio: number): { pos: Vec2; lift: number; under?: number } {
  const mv = by.bossMove!;
  const since = mv.t + frac - mv.caughtAt!;
  const m = mouth(ARMS_AT, 0, pose(mv)[1]);
  const p = ease(since / MEAL_UP);
  const bitten = mv.t - mv.caughtAt! > MEAL_BITE;
  const pos = served(by.pos, mv.caught!, since);
  // Under its eyes, with his belt where its teeth will be.
  const lift = (SERVED / ratio + 6) * p;
  return {
    // He kicks.
    pos: { x: pos.x + (bitten ? Math.round(Math.sin(mv.t * 1.9) * 1.4) / ratio : 0), y: pos.y },
    lift,
    under: bitten ? by.pos.y + FEET + (m.y + LIP) / ratio : undefined,
  };
}
export const armsHold = (by: Unit): boolean => by.bossMove?.id === "too_many_arms";
/** How far over the floor it holds his feet to eat him; and how far under the middle of
 *  its mouth its lips are (sprite pixels). */
const SERVED = 35;
const LIP = 4;
/** From somebody's feet to where it has hold of him. */
const GRIPS = 32;

/** From behind it on both sides, two over its shoulders and two past its ribs: where each
 *  begins (from the middle of its mouth, so that the chest is in front of it), where its
 *  fingers show first, its elbow, and where the hand goes that has nobody (from its feet). */
const LIMBS = ([[-1, false], [-1, true], [1, true], [1, false]] as const).map(([s, high]) => ({
  s, high,
  root: { x: s * (high ? 9 : 13), y: high ? -14 : 6 },
  peeps: { x: s * (high ? 17 : 27), y: high ? -34 : -2 },
  elbow: { x: s * (high ? 37 : 60), y: high ? -142 : -112 },
  free: { x: s * (high ? 62 : 88), y: high ? -150 : -88 },
}));
type Pt = [number, number];
const mix = (a: Vec2, b: Vec2, p: number): Vec2 => ({ x: a.x + (b.x - a.x) * p, y: a.y + (b.y - a.y) * p });

/** A knuckle where there should be none. */
function knuckle(c: Ctx, p: Vec2): void {
  disc(c, p.x, p.y, 4, 4, css(SKIN[0]));
  disc(c, p.x, p.y, 3, 3, css(SKIN[1]));
  disc(c, p.x - 1, p.y - 1, 2, 1.5, css(SKIN[3]));
}
/** The upper half of one of the four, as far as the elbow. */
function upperArm(c: Ctx, root: Vec2, elbow: Vec2): void {
  limb(c, [[root.x, root.y], [elbow.x, elbow.y]], (i) => 5.6 - 1.3 * i, SKIN);
  knuckle(c, elbow);
}
/** The rest of it: out and round its body to the hand. */
function foreArm(c: Ctx, s: number, elbow: Vec2, wrist: Vec2, hand: "open" | "grip"): void {
  const half = mix(elbow, wrist, 0.5);
  // In front of its belly it has to go round it.
  const out = Math.max(0, 40 - s * half.x) * clamp01((wrist.y - elbow.y) / 40);
  const low = { x: half.x + s * (6 + out * 0.8), y: half.y - 2 };
  const pts: Pt[] = [[elbow.x, elbow.y], [low.x, low.y], [wrist.x, wrist.y]];
  limb(c, pts, (i) => 4.4 - 0.6 * i, SKIN);
  knuckle(c, elbow);
  knuckle(c, low);
  const img = picture(`mimic_hand_${hand}`);
  const cell = img ? img.naturalHeight : 0;
  if (img && cell) c.drawImage(img, dir8Index(wrist.x - low.x, wrist.y - low.y) * cell, 0, cell, cell, Math.round(wrist.x - cell / 2), Math.round(wrist.y - cell / 2), cell, cell);
}

/** Where somebody is who is being pulled to it. */
const onHisWay = (e: Unit, frac: number): Vec2 => (e.thrown ? mix(e.thrown.from, e.thrown.to, clamp01((e.thrown.t + frac) / e.thrown.ticks)) : e.pos);
/** Ticks before they burst out that the fingers come creeping round the chest. */
const PEEPS = 13;

function allArms(s: Scene, u: Unit, mv: BossMove, t: number): Standing[] {
  if (t < ARMS_BURST - PEEPS) return [];
  const m = mouth(ARMS_AT, 0, pose(mv)[1]);
  // Gone home, all of them, in the time it has left.
  const home = mv.over ? ease((t - mv.over.t) / (ARMS_LEFT - 2)) : 0;
  const creeps = ease((t - ARMS_BURST + PEEPS) / (PEEPS - 3));
  const out: Standing[] = [];
  LIMBS.slice(0, ARMS).forEach((l, i) => {
    const from = (p: Vec2): Vec2 => ({ x: m.x + p.x, y: m.y + p.y });
    const root = from(l.root);
    const peeps = mix(root, from(l.peeps), creeps * (1 - home));
    const free = { x: l.free.x + 5 * Math.sin(t / 5 + i * 2), y: l.free.y + 7 * Math.sin(t / 4 + i * 1.7) };
    const uid = mv.ties?.[i];
    const e = uid ? s.units.find((o) => o.uid === uid && o.state !== "dead") : undefined;
    let [wrist, hand, y] = [free, "open" as "open" | "grip", u.pos.y - 0.04];
    let p = ease((t - ARMS_BURST) / 6);
    if (e && !mv.over) {
      // As far as whoever it has, and in front of him.
      const meal = uid === mv.preyUid ? inItsHand(u, s.frac, s.ratio) : null;
      const him = offset(u.pos, meal?.pos ?? onHisWay(e, s.frac), s.ratio);
      const bitten = meal?.under !== undefined;
      wrist = { x: him.x + l.s * 8, y: him.y - (meal?.lift ?? 0) * s.ratio - GRIPS };
      // His head is in its mouth: it can let go.
      if (bitten) wrist = mix(wrist, free, ease((t - mv.caughtAt! - MEAL_BITE - 1) / 7));
      hand = bitten ? "open" : "grip";
      y = (meal?.pos ?? e.pos).y + 0.03;
      p = clamp01((t - ARMS_BURST + 1) / 3);
    } else if (uid && mv.over && mv.spots) {
      const spot = offset(u.pos, mv.spots[i], s.ratio);
      wrist = { x: spot.x, y: spot.y - GRIPS };
      y = mv.spots[i].y > u.pos.y ? mv.spots[i].y + 0.03 : y;
    }
    p *= 1 - home;
    const at = mix(peeps, wrist, p);
    // The elbow follows the hand some of the way.
    const bend = { x: l.elbow.x + (wrist.x - l.free.x) * 0.12, y: Math.min(l.elbow.y, at.y - 6) + 3 * Math.sin(t / 6 + i) };
    const elbow = mix(mix(root, peeps, 0.5), bend, p);
    if (p <= 0.02) {
      if (creeps * (1 - home) > 0.05) out.push({ y: u.pos.y - 0.05, draw: () => atFeet(s, u.pos, (c) => foreArm(c, l.s, root, peeps, "open")) });
      return;
    }
    out.push({ y: u.pos.y - 0.05, draw: () => atFeet(s, u.pos, (c) => upperArm(c, root, elbow)) });
    out.push({ y, draw: () => atFeet(s, u.pos, (c) => foreArm(c, l.s, elbow, at, hand)) });
  });
  return out;
}

/** Teeth out of the floor round the rim of what it will bite, pointing in. */
function teeth(c: Ctx, R: number, p: number, alpha: number): void {
  c.globalAlpha = alpha;
  const n = 22;
  for (let i = 0; i < n; i++) {
    const a = ((i + 0.5) / n) * TAU;
    const [x, y] = [Math.cos(a) * (R - 4), Math.sin(a) * (R - 4) * MARK_DEPTH];
    const high = Math.round((5 + 7 * p) * (0.75 + 0.4 * hash(i * 3.1)));
    for (let h = 0; h <= high; h++) {
      const w = Math.max(1, Math.round(5 * (1 - h / (high + 1))));
      const [tx, ty] = [Math.round(x - Math.cos(a) * h * 0.6), Math.round(y - h)];
      c.fillStyle = css(TOOTH[2]);
      c.fillRect(tx - (w >> 1) - 1, ty, w + 2, 1);
    }
    for (let h = 0; h < high; h++) {
      const w = Math.max(1, Math.round(5 * (1 - h / (high + 1))) - 1);
      const [tx, ty] = [Math.round(x - Math.cos(a) * h * 0.6), Math.round(y - h)];
      c.fillStyle = css(TOOTH[1]);
      c.fillRect(tx - (w >> 1), ty, w, 1);
      c.fillStyle = css(TOOTH[0]);
      c.fillRect(tx - (w >> 1), ty, Math.max(1, w - 2), 1);
    }
  }
  c.globalAlpha = 1;
}

/** One sharp coin in the air. */
function flat(c: Ctx, x: number, y: number, spin: number): void {
  const w = [5, 4, 2, 4][Math.floor(spin) % 4];
  c.fillStyle = "#1c1206";
  c.fillRect(Math.round(x - w / 2) - 1, Math.round(y) - 3, w + 2, 7);
  c.fillStyle = css(GOLD[1]);
  c.fillRect(Math.round(x - w / 2), Math.round(y) - 2, w, 5);
  c.fillStyle = css(GOLD[w > 3 ? 0 : 2]);
  c.fillRect(Math.round(x - w / 2), Math.round(y) - 2, Math.max(1, w - 3), 4);
}
const COINS = 34;
const FLIES = 0.3;
const flights = (seed: number, way: number) => Array.from({ length: COINS }, (_, i) => {
  const a = way + (((i + hash(seed + i)) / COINS) * 2 - 1) * COINS_HALF * 0.96;
  const far = COINS_R * (0.42 + 0.56 * Math.sqrt(hash(seed + i * 3.3)));
  return { x: Math.cos(a) * far, y: Math.sin(a) * far * MARK_DEPTH, late: 0.09 * hash(seed + i * 5.7) };
});

export const mimicLook: RareLook = {
  clip: (mv) => pose(mv),
  faces: (mv) => (mv.id === "mimic_wakes" || mv.id === "snap_shut" || mv.id === "too_many_arms" ? 0 : null),
  lift: (mv, t) => (mv.id === "spider_crawl" && t > CRAWL_LEAPS && t < CRAWL_LANDS ? 66 * Math.sin(((t - CRAWL_LEAPS) / (CRAWL_LANDS - CRAWL_LEAPS)) * Math.PI) : 0),

  watch(u, mv, on) {
    const { seed } = on;
    const spit = (at: Vec2, n = 16, high = -60) => on.leave(at, 0.7, { over: (c, s) => grit(c, s * 1000, { at: 0, y: high, n, colors: SPIT, vx: 90, vy: 80, seed: seed + at.x, spread: 12 }) });
    on.once("opens", mv?.id === "mimic_wakes" && mv.t >= WAKE_AT[2], () => on.shake(3));
    on.once("bites", mv?.id === "mimic_wakes" && mv.t >= WAKE_BITES, () => {
      on.leave(u.pos, 0.6, { ground: (c, s) => wave(c, s, 74, 9, 34, 0.5, DUSTS, seed) });
      spit(u.pos, 20, -24);
      on.shake(6);
    });
    on.once("hands", mv?.id === "mimic_wakes" && mv.t >= WAKE_AT[5], () => on.leave(u.pos, 0.5, { ground: (c, s) => dust(c, s * 1000, { at: 0, n: 12, r: 46, color: FLOOR_DUST, seed }) }));
    on.once("stands", mv?.id === "mimic_wakes" && mv.t >= WAKE_STANDS, () => on.shake(3));

    on.once("lashes", mv?.id === "tongue_lash" && mv.t >= TONGUE_GOES, () => on.shake(2));
    on.once("winds", mv?.id === "tongue_lash" && !!mv.caught, () => spit(mv!.caught!, 12, -26));
    on.once("eats", mv?.id === "tongue_lash" && mv.over?.how === "fed", () => {
      spit(u.pos, 22, -46);
      on.shake(6);
    });

    on.once("bursts", mv?.id === "snap_shut" && mv.t >= SHUT_BURSTS, () => {
      crash(on, u.pos, 84, { stones: 14, shake: 8, lasts: 2 });
      spit(u.pos, 20);
    });

    on.once("spits", mv?.id === "coin_spit" && mv.t >= COINS_FLY, () => {
      const all = flights(seed + mv!.t + u.pos.x, mv!.mark?.arc?.way ?? Math.atan2(mv!.aim.y - mv!.from.y, mv!.aim.x - mv!.from.x));
      const from = mouth(SPIT_AT, facing(mv!), 3);
      const r = on.ratio;
      on.shake(3);
      on.leave(u.pos, 2.6, {
        ground: (c, s, fade) => {
          for (const f of all) {
            if (s < FLIES + f.late) continue;
            c.globalAlpha = fade;
            c.fillStyle = "#1c1206";
            c.fillRect(Math.round(f.x * r) - 3, Math.round(f.y * r) - 2, 6, 4);
            c.fillStyle = css(GOLD[1]);
            c.fillRect(Math.round(f.x * r) - 2, Math.round(f.y * r) - 1, 4, 2);
            c.fillStyle = css(GOLD[0]);
            c.fillRect(Math.round(f.x * r) - 2, Math.round(f.y * r) - 1, 2, 1);
          }
        },
        over: (c, s) => all.forEach((f, i) => {
          const q = (s - f.late) / FLIES;
          if (q <= 0 || q >= 1) return;
          flat(c, from.x + (f.x * r - from.x) * q, from.y * (1 - q * q) + f.y * r * q, s * 26 + i);
        }),
      });
    });

    if (mv?.id === "spider_crawl" && mv.t > CRAWL_DROPS && mv.t < CRAWL_LEAPS) {
      const n = Math.floor(mv.t / 2);
      on.once(`runs${n}`, true, () => on.leave(u.pos, 0.45, { ground: (c, s) => dust(c, s * 1000, { at: 0, n: 5, r: 24, color: FLOOR_DUST, life: 430, seed: seed + n }) }));
    }
    on.once("lands", mv?.id === "spider_crawl" && mv.t >= CRAWL_LANDS, () => crash(on, u.pos, 46, { stones: 14, shake: 6, lasts: 2 }));

    on.once("arms", mv?.id === "too_many_arms" && mv.t >= ARMS_BURST, () => {
      // Out from behind it: splinters fly off both its sides.
      for (const side of [-1, 1]) on.leave(u.pos, 0.7, { over: (c, s) => grit(c, s * 1000, { at: 0, x: side * 26, y: -76, n: 12, colors: SPLINTERS, vx: 90, vy: 80, seed: seed + side, spread: 8 }) });
      on.shake(5);
    });
    const bites = mv?.id === "too_many_arms" ? mv.struck?.length ?? 0 : 0;
    on.once(`bite${bites}`, bites > 0, () => {
      spit(u.pos, 18, -56);
      on.shake(4);
    });
    // It dies like a chest that is broken open.
    on.once("falls", u.state === "dead", () => {
      on.leave(u.pos, 0.9, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -70, n: 26, colors: [...TOOTH.slice(0, 2), ...SPIT], vx: 100, vy: 90, seed, spread: 20 }) });
      on.shake(5);
    });
  },

  ground(s, u, mv, t, marks) {
    for (const m of marks)
      atFeet(s, m.pos, (c) => {
        const R = m.r * s.ratio;
        if (m.kind === "tongue") return void laneMark(c, m, s, "204,64,84");
        if (m.kind === "coins") {
          const p = clamp01((m.t + s.frac) / m.at);
          const { way, half } = m.arc!;
          danger(c, slice(R, way, half), [R * MARK_DEPTH, R * MARK_DEPTH], p, clamp01((m.t + s.frac) / 3), "246,176,48");
          return;
        }
        if (m.kind === "snatch") return closing(c, clamp01((t - m.since!) / (m.at - m.since!)), clamp01((t - m.since!) / 4));
        const p = roundMark(c, m, s, m.kind === "jaws" ? "204,64,84" : "150,96,120");
        if (m.kind === "jaws") teeth(c, R, steps(p, 6), clamp01((m.t + s.frac) / 4));
      });
    if (mv?.id === "too_many_arms" && t < ARMS_BURST) atFeet(s, u.pos, (c) => {
      // Something moves about in there.
      ring(c, 20 + 30 * ((t / 9) % 1), SKIN[1], 0.35 + 0.6 * ((t / 9) % 1), Math.floor(t / 9), 2);
    });
  },

  standing(s, u, mv, t) {
    if (!mv) return [];
    if (mv.id === "too_many_arms") return allArms(s, u, mv, t);
    if (mv.id !== "tongue_lash") return [];
    const tip = tipOf(s, u, mv, t);
    if (!tip) return [];
    const dir = facing(mv);
    const from = mouth(TONGUE_AT, dir, pose(mv)[1]);
    // From behind the mouth is on its far side.
    const out: Standing[] = [{ y: u.pos.y + (dir >= 3 && dir <= 5 ? -0.04 : 0.04), draw: () => atFeet(s, u.pos, (c) => tongue(c, from, tip, t, !tip.prey)) }];
    if (tip.prey) for (const front of [false, true]) out.push({ y: tip.prey.pos.y + (front ? 0.03 : -0.03), draw: () => atFeet(s, u.pos, (c) => coils(c, tip, front)) });
    return out;
  },
};

/** What it needs beside its own strips. */
export function preloadMimic(): void {
  picture("mimic_hand_open");
  picture("mimic_hand_grip");
}
