// ============================================================================
// RareFx — what the big moves of the nine rares look like (kits/rares says what they do).
// One file for each of them in engine/rareFx; this one joins them to the painter:
//
//   • which frame of its own clip a rare is in, and how high off the floor
//   • what is drawn under everybody, over everybody, and in between (`rareStanding`)
//   • what a move does to the look of others: green in the Slime's belly, pale in the
//     Archmage's stopped clock, dead hands round the feet of whoever cannot walk
//
// Presentation only: it reads snapshots.
// ============================================================================
import type { BossMove, FloorMark, RareMoveId, Unit, Vec2 } from "@/types";
import { bodyOf, isVaultMage } from "@/assets/bodies";
import { marksOf } from "@/engine/BossMoves";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { RITES_HEARD } from "@/engine/kits/rares/beats";
import { apexLook } from "@/engine/rareFx/apex";
import { archmageLook, broken, frozen, stopped } from "@/engine/rareFx/archmage";
import { automatonLook } from "@/engine/rareFx/automaton";
import { atFeet, clamp01, seedOf, type Left, type RareLook, type Room, type Scene, type Standing, type Watch } from "@/engine/rareFx/core";
import { goblinLook } from "@/engine/rareFx/goblin";
import { heraldLook } from "@/engine/rareFx/herald";
import { drawJar, lichDead, lichLook, shackle } from "@/engine/rareFx/lich";
import { mimicLook } from "@/engine/rareFx/mimic";
import { aloft, penitentLook } from "@/engine/rareFx/penitent";
import { handLook, sunk } from "@/engine/rareFx/hand";
import { calledLook, princeLook } from "@/engine/rareFx/prince";
import { inSmoke, silencerLook } from "@/engine/rareFx/silencer";
import { IN_BELLY, slimeLook } from "@/engine/rareFx/slime";
import { wildheartLook } from "@/engine/rareFx/wildheart";
import { TICK_RATE } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;

const LOOKS: Readonly<Record<string, RareLook>> = {
  slime: slimeLook,
  lich: lichLook,
  apex_beast: apexLook,
  wildheart: wildheartLook,
  archmage: archmageLook,
  ancient_automaton: automatonLook,
  eclipse_herald: heraldLook,
  penitent: penitentLook,
  silencer: silencerLook,
  // (The rift's.)
  demon_prince: princeLook,
  // (The boss of the yard, who fights like one.)
  kings_hand: handLook,
  // (Out of the chests of a treasure room: engine/RoomGuests.)
  mimic: mimicLook,
  treasure_goblin: goblinLook,
};
const lookOf = (u: Unit): RareLook | undefined => (u.rare ? LOOKS[u.defId] : undefined);
/** …and whoever else has something to be drawn that is not on its own pictures. */
const effectsOf = (u: Unit): Partial<RareLook> | undefined => lookOf(u) ?? (u.defId === "pact_jester" || u.defId === "pact_priestess" ? calledLook : undefined);
const alive = (u: Unit): boolean => u.state !== "dead";
const moveOf = (u: Unit): BossMove | undefined => (alive(u) ? u.bossMove : undefined);

/** Whether it is one of theirs, and not a boss's. */
export const isRareMove = (u: Unit, id: BossMove["id"]): id is RareMoveId => !!lookOf(u) && !!id;

// --- the rare itself ---------------------------------------------------------------

export const rareClip = (u: Unit, mv: BossMove): [clip: string, frame: number] => lookOf(u)!.clip(mv, u);
export const rareMoveClip = (u: Unit): string | null => (u.bossMove && isRareMove(u, u.bossMove.id) ? rareClip(u, u.bossMove)[0] : null);
/** Off the floor, in field units. */
export const rareLift = (u: Unit, mv: BossMove, t: number): number => lookOf(u)!.lift?.(mv, t, ratio) ?? 0;
export const rareFaces = (u: Unit): number | null => (u.bossMove && lookOf(u)?.faces?.(u.bossMove)) ?? null;
export const rareRim = (u: Unit, mv: BossMove): readonly number[] | undefined => lookOf(u)!.rim?.(mv);
/** How it lies there, if it fell in the middle of a move and that has a picture of it. */
export const rareDead = (u: Unit, mv: BossMove): [clip: string, frame: number] | null => (u.defId === "lich" ? lichDead(mv) : null);
/** Not to be seen: up over the room, in the smoke, down in his shadow, or only ever a picture. */
export const rareHides = (u: Unit): boolean => (alive(u) ? !!u.rare && !!u.bossMove && (aloft(u.bossMove) || inSmoke(u.bossMove) || sunk(u.bossMove)) : u.defId === "archmage_double");

// --- the others ----------------------------------------------------------------------

/** Ticks from the bite until he can be seen in there. */
const SINKS = 4;
export const inBelly = (by: Unit): boolean => by.bossMove?.id === "swallow";
/** Whoever the Slime has swallowed: in the middle of it, just in front. */
export function swallowed(by: Unit, ratio: number, frac: number): { pos: Vec2; lift: number } {
  const t = by.bossMove!.t + frac;
  return { pos: { x: by.pos.x + (3 * Math.sin(t / 9)) / ratio, y: by.pos.y + 0.5 }, lift: ((bodyOf(by) === "slime_grown" ? 20 : IN_BELLY) + 2.5 * Math.sin(t / 6)) / ratio };
}
const byWhom = (units: readonly Unit[], u: Unit): boolean => u.effects.some((e) => e.type === "stun" && units.some((o) => o.uid === e.source && !!o.rare && isVaultMage(o)));
const cold = new Set<string>();
export interface Worn {
  color: string;
  a: number;
  alpha: number;
}
/** What a move does to the look of somebody else. */
export function rareTint(u: Unit, by: Unit | undefined, frac: number): Worn | null {
  if (by && inBelly(by)) return { color: "#1f9a4a", a: 0.4, alpha: 0.92 * clamp01((by.bossMove!.t + frac - (by.bossMove!.caughtAt ?? 0) - SINKS) / 5) };
  return cold.has(u.uid) ? { color: "#6fa8ff", a: 0.58, alpha: 1 } : null;
}

// --- what has happened -------------------------------------------------------------------

const left: (Left & { at: number })[] = [];
const was = new Map<string, boolean>();
let baseline = true;
let clock = 0;
let ratio = 1;
let over = false;

/** Once a frame, before anything is drawn. */
/** The fallen the Penitent kneels over: their bodies can be seen again, and get up the way
 *  they went down. */
const GETS_UP = 9;
const prayed = new Map<string, { at: number; see: number; up: number }>();
export function prayedFor(u: Unit, now: number): { see: number; up: number } | null {
  const p = u.state === "dead" ? prayed.get(u.uid) : undefined;
  // (Broken off: they fade away once more.)
  return p ? { see: p.see * (1 - clamp01((now - p.at) / 0.4)), up: p.up } : null;
}

export function observeRares(units: readonly Unit[], now: number, px: number, fresh: boolean, tick: number, frac: number, decided: boolean): void {
  [ratio, clock, over] = [px, (tick + frac) / TICK_RATE, decided];
  if (fresh) {
    left.length = 0;
    was.clear();
    baseline = true;
  }
  cold.clear();
  if (fresh) prayed.clear();
  for (const u of units) {
    const mv = u.rare && moveOf(u);
    if (!mv || mv.id !== "last_rites" || mv.t >= RITES_HEARD) continue;
    const t = mv.t + frac;
    for (const uid of mv.ties!) prayed.set(uid, { at: now, see: clamp01(t / 14), up: clamp01((t - RITES_HEARD + GETS_UP) / GETS_UP) });
  }
  for (const u of units) if (!over && alive(u) && u.effects.length > 0 && byWhom(units, u)) cold.add(u.uid);
  const on = (u: Unit): Watch => {
    const turned = (key: string, is: boolean, to: boolean): boolean => {
      const before = was.get(u.uid + key) ?? !to;
      was.set(u.uid + key, is);
      return is === to && before !== is && !baseline;
    };
    return {
      units,
      over,
      ratio,
      seed: seedOf(u.uid),
      once: (key, is, then) => void (turned(key, is, true) && then()),
      ends: (key, is, then) => {
        const had = was.get(u.uid + key);
        if (turned(key, is, false) && had) then();
      },
      leave: (pos, lasts, how) => void left.push({ pos: { x: pos.x, y: pos.y }, lasts, at: now, ...how }),
      shake: (amp) => shakeRoom(now, amp),
    };
  };
  for (const u of units) {
    effectsOf(u)?.watch?.(u, moveOf(u), on(u));
    if (u.defId === "archmage_double") {
      const w = on(u);
      w.once("breaks", !alive(u), () => w.leave(u.pos, 0.8, { over: (c, s) => broken(c, s, w.seed) }));
    }
  }
  for (let i = left.length - 1; i >= 0; i--) if (now - left[i].at > left[i].lasts) left.splice(i, 1);
  baseline = false;
}

// --- drawing --------------------------------------------------------------------------------

const scene = (ctx: Ctx, k: number, units: readonly Unit[], frac: number, room: Room): Scene => ({ ctx, k, units, frac, ratio, room, clock, over });
function leftovers(s: Scene, now: number, how: "ground" | "over"): void {
  for (const l of left) {
    const draw = l[how];
    const age = now - l.at;
    if (draw) atFeet(s, l.pos, (c) => {
      draw(c, age, clamp01((l.lasts - age) / (l.lasts * 0.34)));
      c.globalAlpha = 1;
    });
  }
}

/** On the floor, under everybody. */
export function drawRareGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, room: Room): void {
  const s = scene(ctx, k, units, frac, room);
  leftovers(s, now, "ground");
  const rares = units.filter(lookOf);
  if (rares.length > 0) {
    const marks: FloorMark[] = marksOf(units);
    for (const u of rares) {
      const mv = moveOf(u);
      lookOf(u)!.ground?.(s, u, mv, mv ? mv.t + frac : 0, mv ? marks.filter((m) => m.ownerUid === u.uid) : []);
    }
  }
  for (const u of units) if (cold.has(u.uid)) atFeet(s, u.pos, stopped);
}

/** Over everybody. */
export function drawRareOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, room: Room): void {
  const s = scene(ctx, k, units, frac, room);
  for (const u of units) {
    const mv = moveOf(u);
    effectsOf(u)?.over?.(s, u, mv, mv ? mv.t + frac : 0);
    if (cold.has(u.uid)) atFeet(s, u.pos, (c) => frozen(c, seedOf(u.uid)));
  }
  leftovers(s, now, "over");
}

/** Among everybody, each at its own depth. */
export function rareStanding(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, room: Room): Standing[] {
  const s = scene(ctx, k, units, frac, room);
  const out: Standing[] = [];
  for (const u of units) {
    const mv = moveOf(u);
    const look = lookOf(u);
    if (look?.standing) out.push(...look.standing(s, u, mv, mv ? mv.t + frac : 0));
    if (!over && alive(u) && !u.growth && u.effects.some((e) => e.type === "snare"))
      for (const front of [false, true]) out.push({ y: u.pos.y + (front ? 0.02 : -0.02), draw: () => atFeet(s, u.pos, (c) => shackle(c, front)) });
  }
  for (const l of left) {
    const age = now - l.at;
    for (const st of l.stand ?? []) out.push({ y: l.pos.y + st.dy, draw: () => atFeet(s, l.pos, (c) => st.draw(c, age, clamp01((l.lasts - age) / (l.lasts * 0.34)))) });
  }
  return out;
}

/** The jar with the Lich's soul in it, whole or smashed. */
export const drawSoulJar = (ctx: Ctx, k: number, u: Unit, frac: number, now: number): boolean => drawJar(ctx, k, u, frac, alive(u) ? -1 : deadFor(u, now));
