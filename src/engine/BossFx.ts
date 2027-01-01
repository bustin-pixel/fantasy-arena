// ============================================================================
// BossFx — what a boss's big move looks like (engine/BossMoves says what it does).
//
//   • Which frame of its own clip a boss is in, and how high off the floor.
//   • The marks on the floor: a red ring round everything that will be hit, and a
//     fill that has reached the ring when it goes off.
//   • What a move throws: the Abomination's hook and threads (AbominationFx).
//   • The Dire Alpha's teeth, his dark and his runs (DireAlphaFx).
//   • What the Elder Treant grows, and the brambles he calls (TreantFx).
//   • The Rune Golem's lines of runes, his plates and his ward (RuneFx).
//   • The Forge Golem's fire, his lava and the heat in him (ForgeFx).
//   • The Eclipse Warden's arrows, the floor in two halves, and the two of him (WardenFx).
//   • Seraphiel's light, his prayer, his choir and his last flight (SeraphFx).
//   • The Fallen King's whisper, his mark, and the Fiend that carries somebody off (DemonFx).
//   • What the rares do (RareFx).
//   • What is left behind: cracks and dust, or goo all over half the room.
//
// Presentation only: it reads snapshots. Moves run on the fight's own ticks, what
// they leave behind on the wall clock. All of it is drawn in the units' pixels.
// ============================================================================

import { CALLED_DEMONS } from "@/data/units";
import type { BattleSnapshot, BossMove, FloorMark, RareMoveId, Unit, Vec2 } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { APART_FLY, BLAST } from "@/engine/kits/abomination";
import { drawHookGround, drawHookOver, drawPulls, drawSewing, hanging, hookFrame } from "@/engine/AbominationFx";
import { isAirborne, MARK_DEPTH, marksOf } from "@/engine/BossMoves";
import { banditClip, drawBanditGround, drawBanditOver, inHisArm, observeBandit } from "@/engine/BanditFx";
import { alphaClip, drawAlphaGround, drawAlphaOver, drawLane, inTeeth, letFall, observeAlpha } from "@/engine/DireAlphaFx";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { inSpritePixels } from "@/engine/PixelPass";
import { disc, pixelLine } from "@/engine/pixels";
import { drawArrowMark, drawWardenGround, drawWardenOver, halfShown, observeWarden, wardenClip } from "@/engine/WardenFx";
import { drawBeamMark, drawPillarMark, drawSeraphGround, drawSeraphOver, flightLift, observeSeraph, seraphClip } from "@/engine/SeraphFx";
import { drawForgeGround, drawForgeOver, drawVentMark, forgeClip, observeForge } from "@/engine/ForgeFx";
import { drawRareGround, drawRareOver, inBelly, isRareMove, observeRares, rareClip, rareDead, rareLift, rareRim, swallowed } from "@/engine/RareFx";
import { armsHold, inItsHand, onTongue, tongueHolds } from "@/engine/rareFx/mimic";
import { drawGolemGround, drawGolemOver, drawPlateMark, golemClip, observeGolem } from "@/engine/RuneFx";
import { atTheFoot, behindTheFoot, drawGiantGround, drawGiantOver, giantClip, hisDemonsClip, inHisFist, observeGiant, ownMark } from "@/engine/GiantFx";
import { leapAt } from "@/engine/OgreFx";
import { drawPit, drawRiftOver, observeRift, onTheLip, pitOpen } from "@/engine/RiftFx";
import { isGiant } from "@/engine/Rift";
import { demonClip, drawDemonGround, drawDemonOver, fiendLift, flying as onTheWing, inTalons, observeDemons } from "@/engine/DemonFx";
import { courtClip } from "@/engine/PrinceFx";
import { drawTreantGround, observeTreant, treantClip, type Floor } from "@/engine/TreantFx";
import { TICK_RATE } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;
const FEET = 26;
/** Sprite pixels to one unit of the field, on this screen. */
let ratio = 1;
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

// --- the boss himself ---------------------------------------------------------

export interface BossPose {
  /** The clip of its own and the frame of it; null = whatever it would show anyway. */
  clip: string | null;
  frame: number;
  /** Off the floor, world px. */
  lift: number;
  /** Lying across somebody's jaws. */
  turned?: boolean;
  /** Only the one side of it is there: up to so far past its middle. */
  half?: { side: -1 | 1; past: number };
  /** Down in something: how high that stands over the floor, in sprite pixels, column by
   *  column with its middle in the middle. */
  rim?: readonly number[];
  /** Head first in somebody's mouth: nothing above this height of the field is seen. */
  under?: number;
}

const LEAP_PX = 92;
/** Struck dead in the air it is on the floor again this fast. */
const DROP_SEC = 0.22;

/** How far through its flight, 0..1. */
const flown = (mv: BossMove, frac: number): number =>
  mv.air ? clamp01((mv.t + frac - mv.air[0]) / (mv.air[1] - mv.air[0])) : 0;
const height = (p: number): number => LEAP_PX * 4 * p * (1 - p);
type Thrown = NonNullable<Unit["thrown"]>;
/** How high somebody goes who is thrown: the farther, the higher. (Of its own will, higher.) */
const tossed = (th: Thrown, p: number): number =>
  ((th.leap ? 17 : 8) + 0.22 * Math.hypot(th.to.x - th.from.x, th.to.y - th.from.y)) * 4 * p * (1 - p) + (th.high ?? 0) * (1 - p);

/** Two frames in turn, `each` ticks apiece. */
const tremble = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);

/** The tick the trunk of one who comes apart hits the floor, and the picture of it lying there. */
const FELL = 14;
const LIES = 4;

const CLIPS: Record<Exclude<BossMove["id"], RareMoveId>, (mv: BossMove, now: number) => [clip: string | null, frame: number]> = {
  belly_flop: (mv) => {
    const [up, down] = mv.air!;
    const { t } = mv;
    if (t < 4) return ["flop", 0];
    if (t < up) return ["flop", tremble(t - 4, 4, 1, 2)];
    if (t < down) return ["flop", t < up + 3 ? 3 : t < up + 9 ? 4 : 5];
    const d = t - down;
    return ["flop", d < 4 ? 6 : d < 17 ? 7 : d < 21 ? 8 : 9];
  },
  feast: ({ t, stopBefore }) => {
    if (t < 3) return ["feast", 0];
    if (t < stopBefore) return ["feast", tremble(t - 3, 5, 1, 2)];
    return ["feast", 3 + Math.min(7, Math.floor((t - stopBefore) / 3))];
  },
  hook_and_drag: ({ t }) => ["hook", hookFrame(t)],
  fresh_parts: ({ t, stopBefore }) => {
    if (t < 3) return ["stitch", 0];
    if (t < stopBefore) return ["stitch", tremble(t - 3, 6, 1, 2)];
    return ["stitch", 3 + Math.min(4, Math.floor((t - stopBefore) / 6))];
  },
  comes_apart: ({ t }) => ["apart", t < 3 ? 0 : t < 8 ? 1 : t < 11 ? 2 : t < FELL ? 3 : t < 19 ? LIES : tremble(t, 9, 5, 2)],
  gets_up: ({ t }) => ["rise", t < 28 ? Math.floor(t / 4) : tremble(t, 5, 7, 2)],
  in_his_jaws: alphaClip,
  into_the_dark: alphaClip,
  too_fast: alphaClip,
  bursting: ({ t }) => ["swell", t < 3 ? 0 : t < 27 ? 1 + Math.floor((t - 3) / 6) : tremble(t, 2, 5, 4)],
  root_cage: treantClip,
  saplings: treantClip,
  forest: treantClip,
  rune_slam: golemClip,
  plate_breaks: golemClip,
  reforge: golemClip,
  furnace_breath: forgeClip,
  molten_floor: forgeClip,
  meltdown: forgeClip,
  boils_over: forgeClip,
  cools_off: forgeClip,
  three_arrows: wardenClip,
  eclipse: wardenClip,
  two_wardens: wardenClip,
  last_light: wardenClip,
  judgement: seraphClip,
  prayer: seraphClip,
  prayer_breaks: seraphClip,
  choir: seraphClip,
  last_flight: seraphClip,
  fan_of_knives: banditClip,
  call_guards: banditClip,
  drinks: banditClip,
  bottle_drops: banditClip,
  price: banditClip,
  hostage: banditClip,
  whisper: demonClip,
  brand: demonClip,
  calls_hounds: demonClip,
  calls_imps: demonClip,
  calls_fiend: demonClip,
  carry_off: demonClip,
  arm_sweep: giantClip,
  crushing_fist: giantClip,
  the_deal: giantClip,
  calls_crawlers: giantClip,
  calls_souls: giantClip,
  calls_brute: giantClip,
  calls_spitters: giantClip,
  blood_heal: courtClip,
  bomb_throw: courtClip,
  jester_hops: courtClip,
  holds_feet: hisDemonsClip,
  soul_dive: hisDemonsClip,
};

/** Where a boss's hand is while he holds somebody, by the way he looks: the feet of
 *  whoever is in it from the ground under him, in sprite pixels, and whether his fist
 *  is over it. His own clip takes it from there. */
const HOLD: Partial<Record<number, { x: number; y: number; over: boolean }>> = {
  0: { x: -17, y: 23, over: false },
  1: { x: 34, y: 17, over: false },
  2: { x: 57, y: -9, over: true },
  6: { x: -56, y: -24, over: true },
  7: { x: -50, y: -1, over: true },
};
const PULL_TICKS = 6;
/** Who is held, and by whom. */
const holders = new Map<string, Unit>();
/** Whose foot an Ash Crawler has hold of. */
const feet = new Map<string, Unit>();
/** … and who has this one's, from the far side of it. */
export const atItsFeet = (u: Unit): Unit[] => (u.tiedTo ? [...feet].filter(([, prey]) => prey.uid === u.uid).flatMap(([uid]) => clinging.get(uid) ?? []) : []);
const clinging = new Map<string, Unit>();
const crept = new Map<string, Vec2>();
/** The last of them has fallen, and the ticks stand still: whoever is in the air just then
 *  is brought down frame by frame (`settleField` in hooks/OutroCinematic). */
let ended = false;
const flight = (th: Thrown, frac: number): number => clamp01((th.t + (ended ? 0 : frac)) / th.ticks);

export function bossPose(u: Unit, frac: number, now: number): BossPose | null {
  const mv = u.bossMove;
  const by = holders.get(u.uid);
  if (u.thrown) {
    const dead = u.state === "dead";
    const lift = fallsFrom(u, frac).lift + tossed(u.thrown, dead ? clamp01(u.thrown.t / u.thrown.ticks) : flight(u.thrown, frac));
    return { clip: null, frame: 0, lift: dead ? lift * Math.max(0, 1 - (deadFor(u, now) / DROP_SEC) ** 2) : lift };
  }
  if (by) return { clip: null, frame: 0, ...(onHook(by) ? { lift: 0 } : held(u, by, frac)) };
  if (!mv) return null;
  if (u.state === "dead") {
    if (mv.id === "comes_apart") return { clip: "apart", frame: LIES, lift: 0 };
    if (isRareMove(u, mv.id)) {
      const lies = rareDead(u, mv);
      return { clip: lies?.[0] ?? null, frame: lies?.[1] ?? 0, lift: rareLift(u, mv, mv.t) * Math.max(0, 1 - (deadFor(u, now) / DROP_SEC) ** 2) };
    }
    if (mv.id !== "belly_flop") return null;
    const p = flown(mv, 0);
    if (p <= 0 || p >= 1) return null;
    return { clip: null, frame: 0, lift: height(p) * Math.max(0, 1 - (deadFor(u, now) / DROP_SEC) ** 2) };
  }
  if (isRareMove(u, mv.id)) {
    const [clip, frame] = rareClip(u, mv);
    return { clip, frame, lift: rareLift(u, mv, mv.t + frac), rim: rareRim(u, mv) };
  }
  const [clip, frame] = CLIPS[mv.id](mv, now);
  return { clip, frame, lift: mv.id === "belly_flop" ? height(flown(mv, frac)) : mv.id === "last_flight" ? flightLift(u, mv, frac) : mv.id === "carry_off" ? fiendLift(mv, frac, ratio) : 0, half: halfShown(u, frac) ?? undefined };
}

/** Tapped loose, it goes from where it was held, and not from the floor under that. */
const heldAt = new Map<string, { pos: Vec2; lift: number }>();
function fallsFrom(u: Unit, frac: number): { pos: Vec2; lift: number } {
  const was = u.thrown!.leap ? heldAt.get(u.uid) : undefined;
  return { pos: was?.pos ?? u.thrown!.from, lift: was ? was.lift * (1 - flight(u.thrown!, frac)) : 0 };
}

/** Where a unit is on the screen: held up, thrown, or simply where it stands. */
export function shownAt(u: Unit, frac: number, now: number): Vec2 {
  const { pos } = onItsWay(u, frac);
  return { x: pos.x, y: pos.y - (bossPose(u, frac, now)?.lift ?? 0) };
}

/** Whoever holds this one, if anybody does. */
export const holderOf = (u: Unit): Unit | undefined => holders.get(u.uid);

/** Caught by the Abomination's hook, not in anybody's hand. */
const onHook = (by: Unit): boolean => by.bossMove?.id === "hook_and_drag";

/** The way somebody who is held looks: out of a fist straight at us, on a hook at the
 *  one who hauls. */
export function heldFacing(u: Unit): number {
  const mv = holders.get(u.uid)?.bossMove;
  if (mv?.id === "tongue_lash") return dir8Index(mv.from.x - mv.aim.x, mv.from.y - mv.aim.y);
  return mv?.id === "hook_and_drag" ? dir8Index(mv.from.x - mv.aim.x, mv.from.y - mv.aim.y) : 0;
}

/** Pulled to his hand, and struggling in it. */
function held(u: Unit, by: Unit, frac: number): { pos: Vec2; lift: number; turned?: boolean; under?: number } {
  const mv = by.bossMove!;
  if (mv.id === "in_his_jaws") return inTeeth(u, by, frac, ratio);
  if (mv.id === "hostage") return inHisArm(u, by, frac, ratio);
  if (mv.id === "carry_off") return inTalons(u, by, frac, ratio);
  if (mv.id === "crushing_fist") return inHisFist(u, by, ratio);
  if (inBelly(by)) return swallowed(by, ratio, frac);
  if (tongueHolds(by)) return onTongue(by, frac);
  if (armsHold(by)) return inItsHand(by, frac, ratio);
  const h = HOLD[dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y)] ?? HOLD[0]!;
  const p = clamp01((mv.t + frac) / PULL_TICKS);
  const kick = p < 1 ? 0 : tremble(mv.t, 3, -1, 2) * 2 + 1;
  const x = by.pos.x + (h.x + kick) / ratio;
  // On the floor just before him, or behind the fist that has it by the head.
  const y = by.pos.y + (h.over ? -1 : Math.max(1, h.y / ratio));
  return {
    pos: { x: u.pos.x + (x - u.pos.x) * p, y: u.pos.y + (y - u.pos.y) * p },
    lift: h.y < 0 ? (-h.y / ratio) * p : 0,
  };
}

/** A leap covers more floor in a tick than a step does, so between two ticks it is
 *  drawn on its way. Everybody else: as they are. */
export function onItsWay(u: Unit, frac: number): Unit {
  // (He stands where the lip of his pit is drawn: engine/RiftFx.)
  if (isGiant(u)) return { ...u, pos: onTheLip() ?? u.pos };
  const leap = leapAt(u, frac);
  if (leap) return { ...u, pos: leap };
  if (u.thrown && u.state !== "dead") {
    const { to } = u.thrown;
    const from = fallsFrom(u, frac).pos;
    const p = flight(u.thrown, frac);
    return { ...u, pos: { x: from.x + (to.x - from.x) * p, y: from.y + (to.y - from.y) * p } };
  }
  const by = holders.get(u.uid);
  if (by) return { ...u, pos: onHook(by) ? hanging(by.bossMove!, frac) : held(u, by, frac).pos };
  const foot = feet.get(u.uid);
  if (foot) {
    const pos = atTheFoot(u, foot.pos, frac, ratio);
    crept.set(u.uid, pos);
    return { ...u, pos };
  }
  // (Dead, it lies where it was seen last.)
  const lies = u.state === "dead" ? crept.get(u.uid) : undefined;
  if (lies) return { ...u, pos: lies };
  const mv = u.bossMove;
  if (!mv || !isAirborne(u)) return u;
  if (mv.id === "carry_off") return { ...u, pos: onTheWing(u, frac) };
  const p = flown(mv, frac);
  return { ...u, pos: { x: mv.from.x + (mv.aim.x - mv.from.x) * p, y: mv.from.y + (mv.aim.y - mv.from.y) * p } };
}

// --- the marks ----------------------------------------------------------------

const FILL: Partial<Record<FloorMark["kind"], string>> = { flop: "214,62,34", hook: "214,62,34", burst: "168,196,52", plate: "72,168,232", vent: "236,108,30", arrow: "252,200,77", pillar: "252,200,77", brand: "245,130,31", soul: "245,130,31", crash: "252,200,77", bomb: "236,108,30" };

function drawMark(g: Ctx, m: FloorMark, frac: number): void {
  const R = m.r * ratio;
  const D = R * MARK_DEPTH;
  const t = m.t + frac;
  const p = clamp01(t / m.at);
  g.globalAlpha = clamp01(t / 3);
  disc(g, 0, 0, R, D, `rgba(${FILL[m.kind]},0.13)`);
  disc(g, 0, 0, R * p, D * p, `rgba(${FILL[m.kind]},0.2)`);
  disc(g, 0, 0, R + 1, D + 1, "rgba(28,8,8,0.75)", (R - 3) / (R + 1));
  disc(g, 0, 0, R, D, "#e4502e", (R - 2) / R);
  g.globalAlpha = 1;
}

/** Where he will come down: his shadow, growing. */
function drawFallShadow(g: Ctx, mv: BossMove, frac: number): void {
  const p = flown(mv, frac);
  if (p <= 0) return;
  disc(g, 0, 0, (16 + 34 * p) * ratio, (7 + 15 * p) * ratio, `rgba(8,5,8,${0.25 + 0.35 * p})`);
}

// --- what they leave behind -----------------------------------------------------

/** A bit thrown from the middle: where it lands (parts of the radius), how high it
 *  goes, how long it flies, how big it is, which of the inks. */
interface Bit {
  x: number;
  y: number;
  up: number;
  sec: number;
  size: number;
  ink: number;
}
interface Aftermath {
  kind: keyof typeof LASTS;
  x: number;
  y: number;
  r: number;
  at: number;
  bits: Bit[];
  /** Cracks: points out from the middle, in parts of the radius. */
  cracks: [number, number][][];
}

const FLOP_SEC = 3.2;
const BURST_SEC = 5;
/** He lands; he bursts; he flies to pieces; a plate flies off him; somebody he threw comes down. */
const LASTS = { flop: FLOP_SEC, burst: BURST_SEC, pieces: 1.1, plate: 1.1, thud: 0.6 };
/** How wide the dust comes up, round how much of it, for how long (sprite px, count, s). */
const WAVE = { flop: [12, 40, 0.62], burst: [13, 90, 0.42], pieces: [12, 72, 0.5], plate: [11, 64, 0.46], thud: [5, 14, 0.42] } as const;
const BITS = { flop: 16, burst: 46, pieces: 26, plate: 34, thud: 0 };

const STONE = ["#8d8478", "#5f574f", "#b0a696"];
/** The Rune Golem's. */
const SLATE = ["#8e9bb0", "#4a5568", "#c3ccd9"];
const SLATE_DUST = ["#78808f", "#59616f", "#959eae"];
/** Bone, dead skin, old blood. */
const SCRAPS = ["#cfc6ac", "#7f9079", "#5c2a2a"];
const DUST = ["#8b7c68", "#6f6253", "#a39581"];
const GOO = ["#7f8f34", "#a8ba48", "#5b6826"];
const GOO_DARK = "#343c16";
const GOO_LIGHT = "#d4e27a";

const left: Aftermath[] = [];
const seen = new Set<string>();
/** Who has flown to pieces, and whose trunk has hit the floor. */
const flew = new Set<string>();
const fell = new Set<string>();
/** Whose plate has burst. */
const cracked = new Set<string>();
/** Who is in the air, thrown; and who of them jumped. */
const flying = new Set<string>();
const leapt = new Set<string>();
let lastTick = -1;
let lastWall = -Infinity;
let baseline = true;

/** 0..1, always the same for the same i. */
const uneven = (i: number): number => {
  const v = Math.sin(i * 12.9898 + 4.1) * 43758.5453;
  return v - Math.floor(v);
};
const rnd = (a: number, b: number) => a + Math.random() * (b - a);
/** Somewhere in the ellipse, evenly. */
function spot(from: number, to: number): { x: number; y: number } {
  const a = Math.random() * Math.PI * 2;
  const d = Math.sqrt(rnd(from * from, to * to));
  return { x: Math.cos(a) * d, y: Math.sin(a) * d * MARK_DEPTH };
}

function aftermath(kind: Aftermath["kind"], x: number, y: number, r: number, at: number): Aftermath {
  const burst = kind === "burst";
  const bits: Bit[] = [];
  for (let i = 0; i < BITS[kind]; i++) {
    bits.push({
      ...spot(burst ? 0.12 : 0.35, burst ? 0.97 : 0.95),
      up: burst ? rnd(40, 120) : rnd(14, 46),
      sec: burst ? rnd(0.35, 0.8) : rnd(0.28, 0.5),
      size: burst ? rnd(4, 13) : kind === "plate" ? rnd(1, 5) : rnd(1, 3),
      ink: i % 3,
    });
  }
  const cracks: Aftermath["cracks"] = [];
  for (let i = 0; i < (kind === "flop" ? 9 : 0); i++) {
    const a = (i / 9) * Math.PI * 2 + rnd(-0.2, 0.2);
    const far = rnd(0.5, 0.86);
    const line: [number, number][] = [];
    for (let d = 0.2; d < far; d += 0.11) {
      const turn = a + rnd(-0.16, 0.16);
      line.push([Math.cos(turn) * d, Math.sin(turn) * d * MARK_DEPTH]);
    }
    cracks.push(line);
  }
  return { kind, x, y, r, at, bits, cracks };
}

/** Once a frame, before anything is drawn. `px`: sprite pixels to one of the field. */
export function observeBossMoves(snap: BattleSnapshot, now: number, px: number, frac: number): void {
  ratio = px;
  ended = !snap.units.some((u) => u.team === "enemy" && u.state !== "dead");
  holders.clear();
  feet.clear();
  clinging.clear();
  for (const u of snap.units) {
    if (u.state === "dead") continue;
    const prey = u.bossMove?.id === "holds_feet" ? snap.units.find((o) => o.uid === u.bossMove!.wants) : undefined;
    if (prey) feet.set(u.uid, prey);
    else crept.delete(u.uid);
    if (prey && behindTheFoot(u)) clinging.set(u.uid, u);
    // (Whoever waits for the Fallen Prince's sword stands on its own feet.)
    const by = u.heldBy ? snap.units.find((b) => b.uid === u.heldBy && b.bossMove?.preyUid === u.uid && b.bossMove.id !== "sacrifice") : snap.units.find((b) => letFall(u, b));
    if (by && by.state !== "dead") holders.set(u.uid, by);
    if (by && by.state !== "dead" && u.heldBy) heldAt.set(u.uid, { pos: onItsWay(u, frac).pos, lift: bossPose(u, frac, now)?.lift ?? 0 });
    else if (!u.thrown) heldAt.delete(u.uid);
  }
  const fresh = snap.tick < lastTick || now - lastWall > 1;
  observeAlpha(snap.units, now, px, fresh);
  observeTreant(snap.units, now, fresh);
  observeGolem(snap.units, now, fresh);
  observeForge(snap.units, now, fresh, (snap.tick + frac) / TICK_RATE);
  observeWarden(snap.units, now, fresh, (snap.tick + frac) / TICK_RATE);
  observeSeraph(snap.units, now, px, fresh, (snap.tick + frac) / TICK_RATE);
  observeBandit(snap.units, now, px, fresh, (snap.tick + frac) / TICK_RATE);
  observeRift(snap, now, frac, px, fresh);
  observeDemons(snap.units, now, fresh);
  observeGiant(snap.units, now, fresh);
  observeRares(snap.units, now, px, fresh, snap.tick, frac, snap.phase !== "battle" && snap.phase !== "deployment");
  if (fresh) {
    left.length = 0;
    seen.clear();
    flew.clear();
    fell.clear();
    cracked.clear();
    flying.clear();
    leapt.clear();
    heldAt.clear();
    baseline = true;
  }
  lastTick = snap.tick;
  lastWall = now;
  for (const v of snap.vfx) {
    if ((v.look !== "belly_flop" && v.look !== "boss_burst") || seen.has(v.id)) continue;
    seen.add(v.id);
    if (baseline) continue;
    const burst = v.look === "boss_burst";
    left.push(aftermath(burst ? "burst" : "flop", v.pos.x, v.pos.y + FEET, v.r ?? 60, now));
    shakeRoom(now, burst ? 9 : 6);
  }
  for (const u of snap.units) {
    if (u.thrown && u.state !== "dead") flying.add(u.uid);
    else if (flying.delete(u.uid)) left.push(aftermath("thud", u.pos.x, u.pos.y + FEET, leapt.delete(u.uid) ? 17 : 30, now));
    if (u.thrown?.leap) leapt.add(u.uid);
    const mv = u.bossMove;
    if (mv?.id !== "plate_breaks") cracked.delete(u.uid);
    else if (mv.t >= mv.mark!.at && !cracked.has(u.uid)) {
      cracked.add(u.uid);
      if (!baseline) {
        left.push(aftermath("plate", u.pos.x, u.pos.y + FEET, mv.mark!.r, now));
        shakeRoom(now, 7);
      }
    }
    if (mv?.id !== "comes_apart") continue;
    if (mv.t > APART_FLY && !flew.has(u.uid)) {
      flew.add(u.uid);
      if (!baseline) {
        left.push(aftermath("pieces", u.pos.x, u.pos.y + FEET, BLAST, now));
        shakeRoom(now, 8);
      }
    }
    if (mv.t < FELL || fell.has(u.uid)) continue;
    fell.add(u.uid);
    if (!baseline) shakeRoom(now, 5);
  }
  for (let i = left.length - 1; i >= 0; i--) if (now - left[i].at > LASTS[left[i].kind]) left.splice(i, 1);
  baseline = false;
}

function drawCracks(g: Ctx, a: Aftermath, R: number, age: number): void {
  const fade = clamp01((FLOP_SEC - age) / 1.1);
  g.globalAlpha = 0.28 * fade;
  disc(g, 0, 0, R * 0.42, R * 0.42 * MARK_DEPTH, "#0b0709");
  g.globalAlpha = 0.85 * fade;
  const grown = clamp01(age / 0.12);
  for (const c of a.cracks) {
    const pts = c.slice(0, Math.max(2, Math.ceil(c.length * grown))).map(([x, y]) => [x * R, y * R] as [number, number]);
    // The far edge of a crack catches the light.
    g.fillStyle = "#77707c";
    pixelLine(g, pts.map(([x, y]) => [x, y + 2]), 1);
    g.fillStyle = "#0a0709";
    pixelLine(g, pts, 3);
  }
  g.globalAlpha = 1;
}

function drawPuddles(g: Ctx, a: Aftermath, R: number, age: number): void {
  // The pool he leaves where he stood.
  const pool = clamp01(age / 0.25) * clamp01((BURST_SEC - age) / 1.4);
  if (pool > 0) {
    // Under him: a pool with arms, not a plate.
    for (const [rim, ink] of [[1.5, GOO_DARK], [0, GOO[2]]] as const) {
      disc(g, 0, 0, 38 * pool + rim, 15 * pool + rim, ink);
      for (let i = 0; i < 9; i++) {
        const an = ((i + uneven(i) * 0.7) / 9) * Math.PI * 2;
        const w = (7 + 9 * uneven(i + 40)) * pool;
        const out = 34 + 12 * uneven(i + 80);
        disc(g, Math.cos(an) * out * pool, Math.sin(an) * out * 0.42 * pool, w + rim, w * 0.42 + rim, ink);
      }
    }
    disc(g, -8, -2, 17 * pool, 4 * pool, GOO[0]);
  }
  for (const b of a.bits) {
    const lying = age - b.sec;
    if (lying < 0) continue;
    const k = clamp01(lying / 0.1) * clamp01((BURST_SEC - age - (b.ink * 0.3)) / 1.2);
    if (k <= 0) continue;
    // No two alike: a main pool and two that run off it.
    const w = b.size * 1.15 * k;
    const h = Math.max(1, w * 0.42);
    const x = b.x * R;
    const y = b.y * R;
    const pools = [
      [0, 0, 1],
      [w * (0.75 + b.x * 0.3), h * b.y * 1.6, 0.62],
      [-w * (0.8 - b.x * 0.3), h * 0.7, 0.45],
    ] as const;
    for (const [dx, dy, s] of pools) disc(g, x + dx, y + dy, w * s + 1, h * s + 1, GOO_DARK);
    for (const [dx, dy, s] of pools) disc(g, x + dx, y + dy, w * s, h * s, GOO[2]);
    if (w > 7) disc(g, x - w * 0.2, y - h * 0.2, w * 0.35, h * 0.2, GOO[0]);
  }
}

/** On the floor, under everybody. `floor`: the walls round it. */
export function drawBossGround(ctx: Ctx, k: number, snap: BattleSnapshot, frac: number, now: number, floor: Floor): void {
  drawTreantGround(ctx, k, snap.units, frac, now, ratio, floor);
  drawGolemGround(ctx, k, snap.units, frac, now, ratio, floor);
  drawForgeGround(ctx, k, snap.units, frac, now, ratio, floor);
  drawWardenGround(ctx, k, snap.units, frac, ratio, floor);
  drawSeraphGround(ctx, k, snap.units, frac, ratio);
  drawBanditGround(ctx, k, snap.units, frac, ratio, floor);
  drawPit(ctx, k);
  drawDemonGround(ctx, k, snap.units, frac, now, ratio, pitOpen());
  drawGiantGround(ctx, k, snap.units, frac, ratio);
  drawRareGround(ctx, k, snap.units, frac, now, floor);
  for (const a of left) {
    if (a.kind !== "burst" && a.kind !== "flop") continue;
    inSpritePixels(ctx, k, a.x, a.y, (g) => (a.kind === "burst" ? drawPuddles : drawCracks)(g, a, a.r * ratio, now - a.at));
  }
  for (const m of marksOf(snap.units)) {
    if (m.kind === "brambles" || m.kind === "rune" || m.kind === "breath" || m.kind === "lava" || m.kind === "half" || m.kind === "light" || m.kind === "knife") continue; // (TreantFx, RuneFx, ForgeFx, WardenFx, SeraphFx, BanditFx)
    const by = snap.units.find((u) => u.uid === m.ownerUid);
    const mv = by?.bossMove;
    if (by && mv && isRareMove(by, mv.id)) continue;
    if (ownMark(m)) continue; // (GiantFx)
    // (A red ring means: out of here, tap! What a Warlock's demon is about to hit is no such place.)
    if (by && CALLED_DEMONS[by.defId]) continue;
    inSpritePixels(ctx, k, m.pos.x, m.pos.y + FEET, (g) => {
      if (m.to) return drawLane(g, m, frac, ratio);
      if (m.kind === "beam") return drawBeamMark(g, m, frac, ratio);
      drawMark(g, m, frac);
      if (m.kind === "plate") drawPlateMark(g, m, frac, ratio);
      if (m.kind === "vent") drawVentMark(g, m, frac, ratio);
      if (m.kind === "arrow") drawArrowMark(g, m, frac, ratio);
      if (m.kind === "pillar") drawPillarMark(g, m, frac, ratio);
      if (mv?.air) drawFallShadow(g, mv, frac);
    });
  }
  drawAlphaGround(ctx, k, snap.units, frac, now);
  for (const u of snap.units) {
    const mv = u.bossMove;
    if (!mv || u.state === "dead") continue;
    if (mv.id === "hook_and_drag") inSpritePixels(ctx, k, mv.from.x, mv.from.y + FEET, (g) => drawHookGround(g, mv, ratio, frac));
    if (mv.id === "comes_apart") inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => drawPulls(g, snap, u, ratio, frac));
  }
}

/** Over everybody: what flies. */
export function drawBossOver(ctx: Ctx, k: number, snap: BattleSnapshot, frac: number, now: number, edges: (side: -1 | 1, y: number) => Vec2, floor: Floor, topOf: (u: Unit) => number): void {
  drawAlphaOver(ctx, k, snap.units, frac, ratio, edges);
  drawGolemOver(ctx, k, snap.units, frac, now, ratio);
  drawForgeOver(ctx, k, snap.units, frac, ratio);
  drawWardenOver(ctx, k, snap.units, frac, ratio, floor);
  drawSeraphOver(ctx, k, snap.units, frac, ratio);
  drawBanditOver(ctx, k, snap.units, frac, ratio, floor);
  drawDemonOver(ctx, k, snap.units.map((u) => onItsWay(u, frac)), frac, now, ratio, (u) => topOf(u) - (bossPose(u, frac, now)?.lift ?? 0), pitOpen());
  drawRiftOver(ctx, k);
  drawGiantOver(ctx, k, snap.units, frac, now, ratio);
  drawRareOver(ctx, k, snap.units, frac, now, floor);
  for (const u of snap.units) {
    const mv = u.bossMove;
    if (!mv || u.state === "dead" || (mv.id !== "hook_and_drag" && mv.id !== "fresh_parts")) continue;
    const dir = dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
    inSpritePixels(ctx, k, mv.from.x, mv.from.y + FEET, (g) => {
      if (mv.id === "fresh_parts") drawSewing(g, snap, u, dir, ratio, frac);
      else drawHookOver(g, mv, dir, ratio, frac, [...holders.values()].includes(u));
    });
  }
  for (const a of left) {
    const age = now - a.at;
    if (age > 1.1) continue;
    const R = a.r * ratio;
    const burst = a.kind === "burst";
    inSpritePixels(ctx, k, a.x, a.y, (g) => {
      // A wave rolls out along the floor: dust, or goo.
      const [size, n, sec] = WAVE[a.kind];
      const q = age / sec;
      if (q < 1) {
        const inks = burst ? GOO : a.kind === "plate" ? SLATE_DUST : DUST;
        const d = R * (0.25 + 0.75 * (1 - (1 - q) ** 2));
        const s = size * (1 - q * 0.65);
        g.globalAlpha = q < 0.6 ? 0.9 : 0.55;
        for (let i = 0; i < n; i++) {
          // Ragged: some of it hurries ahead, most of it trails.
          const [u, v] = [uneven(i), uneven(i + 500)];
          const an = ((i + u) / n) * Math.PI * 2;
          const out = d * (1 - 0.34 * v * v);
          const w = s * (0.35 + 0.85 * u * (1 - 0.4 * v));
          disc(g, Math.cos(an) * out, Math.sin(an) * out * MARK_DEPTH - w * 0.6, w, w * 0.62, inks[Math.floor(v * 3)]);
        }
        g.globalAlpha = 1;
      }
      for (const b of a.bits) {
        const p = age / b.sec;
        if (p >= 1) continue;
        const x = b.x * R * p;
        const y = b.y * R * p - (a.kind === "flop" ? 0 : 46 * (1 - p)) - b.up * 4 * p * (1 - p);
        const s = burst ? Math.max(1.5, b.size * 0.6) : b.size;
        if (burst) disc(g, x, y, s + 1, s + 1, GOO_DARK);
        disc(g, x, y, s, s, (burst ? GOO : a.kind === "pieces" ? SCRAPS : a.kind === "plate" ? SLATE : STONE)[b.ink]);
        if (burst && s > 3) disc(g, x - s * 0.35, y - s * 0.35, s * 0.25, s * 0.25, GOO_LIGHT);
      }
    });
  }
}
