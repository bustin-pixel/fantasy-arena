// ============================================================================
// BossMoves — the big moves a boss announces before it makes them.
//
// A kit starts one by putting a BossMove on its unit; from then on the move owns
// the boss's whole turn (stepBossMove, called from CombatSystem before the stun
// gate) until its ticks run out. The kit's `stepMove` hook does the move itself.
//
//   • Nothing holds a boss, a rare or the mimic (BOSS_WARDS, data/units): no stun stops one.
//     Only when the one it is meant for dies while it winds up (`t < stopBefore`) is it off.
//   • The floor it is going to hit is MARKED until `mark.at`. Marks are not kept
//     anywhere: marksOf reads them off the bosses, for the fight and for the
//     Renderer alike, so what is drawn is exactly what is hit.
//   • Whoever stands in an enemy's mark walks out of it by the shortest way
//     (runClear) after a moment to notice. Slow feet do not always make it.
//
// Which moves a boss has depends on `unit.bossTier` (stamped by WaveController; absent
// everywhere else). On Normal his Hard move joins in at half his life (hardMove). How
// strong he is, and the marks on his health bar: engine/BossStrength. Deterministic: no RNG, ties by order.
// ============================================================================

import type { BossMove, FloorMark, Unit, Vec2 } from "@/types";
import { CALLED_DEMONS, getUnitDef, GROUND_GIVEN, holdsGround, standsFirm } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dist } from "@/utils/math";
import { shown } from "./BossStrength";
import { brambleStep, clearing, inClearing, wayIn } from "./Brambles";
import { getKit, type KitCtx } from "./kits/UnitKit";
import { BRAMBLES_LIT } from "./kits/elderTreantBeats";
import { eclipseNow, SAFE } from "./kits/eclipseWardenBeats";
import { PRAYER_KNEELS } from "./kits/fallenSeraphBeats";
import { LAVA_R } from "./kits/forgeGolemBeats";
import { BRAND_BURNS, BRAND_NOTICED, BRAND_R } from "./kits/demonKingBeats";
import { SWEEP_DRAGS } from "./kits/demonGiantBeats";
import { backFrom, riftMark } from "./Rift";
import { unstoppable } from "./StatusEffectSystem";

/** The floor is seen at a slant: a mark is this much less deep than wide. */
export const MARK_DEPTH = 0.8;
/** How long a unit takes to see that it stands in the wrong place: on Hard and Elite it is
 *  slower to than the player's finger (engine/Taps). */
export const NOTICE = { normal: secToTicks(0.5), hard: secToTicks(0.9), elite: secToTicks(1.3) };
/** What burns or tears already is seen at once. */
export const AT_ONCE = 0;
/** Does this one make big moves at all: a boss, a rare, the mimic? */
export const hasMoves = (u: Unit): boolean => !!getKit(u.defId)?.stepMove;
/** How far past the edge it goes. */
const CLEAR = 6;
/** Ways out it weighs up. */
const WAYS = 16;

/** Every patch of floor that is about to be hit. */
export function marksOf(units: readonly Unit[]): FloorMark[] {
  const out: FloorMark[] = [];
  for (const u of units) {
    const mv = u.bossMove;
    if (u.demon?.opens) out.push(riftMark(u, units));
    if (u.state === "dead") continue;
    // (Nobody taps a monster out of the way: it sees a called demon coming as late as ours do on Elite.)
    const slow = NOTICE[CALLED_DEMONS[u.defId] ? "elite" : u.bossTier ?? u.rare?.tier ?? "normal"];
    if (u.brambles) {
      const { step, lit, since } = brambleStep(u.brambles);
      const taken = (n: number, t: number, at: number, notice: number): void => {
        out.push({ kind: "brambles", pos: u.brambles!.to, r: 0, but: clearing(u.brambles!, n), at, key: `${u.uid}:brambles:${n}`, ownerUid: u.uid, team: u.team, t, notice });
      };
      // What they have already is as bad as a mark going off this moment.
      if (step > 0) taken(step, 0, 0, AT_ONCE);
      if (lit) taken(step + 1, since, BRAMBLES_LIT, slow);
    }
    // So has lava.
    u.forge?.pools.forEach((p, i) => out.push({ kind: "lava", pos: p, r: LAVA_R, stays: true, at: 0, key: `${u.uid}:lava:${i}`, ownerUid: u.uid, team: u.team, t: 0, notice: AT_ONCE }));
    // The Fallen King's mark goes about with whoever wears it.
    const b = u.demon?.brand;
    if (b) out.push({ kind: "brand", pos: b.pos, r: BRAND_R, follows: b.uid, at: BRAND_BURNS, key: `${u.uid}:brand:${Math.floor(b.t / 8)}`, ownerUid: u.uid, team: u.team, t: b.t, notice: BRAND_NOTICED });
    // Half the floor: it is as bad while it burns.
    const sky = u.warden?.sky && eclipseNow(u.warden.sky);
    if (sky) {
      const [t, goes, notice] = sky.burning ? [0, 0, AT_ONCE] : [sky.since, sky.of, slow];
      out.push({ kind: "half", pos: { x: SAFE[sky.side].x0, y: 0 }, r: 0, but: SAFE[sky.side], at: goes, key: `${u.uid}:half:${sky.turn}`, ownerUid: u.uid, team: u.team, t, notice });
    }
    if (!mv) continue;
    (mv.marks ?? (mv.mark ? [mv.mark] : [])).forEach((m, i) => {
      const since = m.since ?? 0;
      if (mv.t < since || mv.t >= m.at) return;
      // One that goes about: they pick a new way out now and again.
      const key = `${u.uid}:${i}${m.follows || m.sweeps ? `:${Math.floor((mv.t - since) / 8)}` : ""}`;
      out.push({ ...m, at: m.at - since, key, ownerUid: u.uid, team: u.team, t: mv.t - since, notice: m.now ? AT_ONCE : slow, done: OVER_THEM[m.kind]?.(mv.struck ?? [], i) });
    });
  }
  return out;
}

/** Those that go over the floor bit by bit and hit nobody twice: whom each has been over. */
const all = (struck: string[]): string[] => struck;
const OVER_THEM: Partial<Record<FloorMark["kind"], (struck: string[], i: number) => string[]>> = {
  thorns: all,
  sweep: all,
  arm: all,
  breath: all,
  light: (struck, i) => struck.flatMap((s) => (s.startsWith(`${i}:`) ? [s.slice(`${i}:`.length)] : [])),
};

type Shape = Pick<FloorMark, "pos" | "to" | "r" | "but" | "arc">;
/** How far along a lane `p` stands, 0 (its start) to 1. */
export function along(m: Shape, p: Vec2): number {
  if (!m.to) return 0;
  const [dx, dy] = [m.to.x - m.pos.x, (m.to.y - m.pos.y) / MARK_DEPTH];
  return clamp(((p.x - m.pos.x) * dx + ((p.y - m.pos.y) / MARK_DEPTH) * dy) / (dx * dx + dy * dy || 1), 0, 1);
}
/** The middle of the mark, abreast of `p`. */
export function midOf(m: Shape, p: Vec2): Vec2 {
  const u = along(m, p);
  return m.to ? { x: m.pos.x + (m.to.x - m.pos.x) * u, y: m.pos.y + (m.to.y - m.pos.y) * u } : m.pos;
}
/** In the cone, or within `over` of it. */
function inCone(from: Vec2, r: number, arc: { way: number; half: number }, p: Vec2, over: number): boolean {
  const [x, y] = [p.x - from.x, (p.y - from.y) / MARK_DEPTH];
  const d = Math.hypot(x, y);
  if (d > r + over) return false;
  if (d < 1) return true;
  let turn = Math.abs(Math.atan2(y, x) - arc.way) % (Math.PI * 2);
  if (turn > Math.PI) turn = Math.PI * 2 - turn;
  // Beside it: how far to its edge.
  return turn <= arc.half || (turn < arc.half + Math.PI / 2 ? d * Math.sin(turn - arc.half) : d) < over;
}
export function inMark(m: Shape, p: Vec2, over = 0): boolean {
  if (m.but) return !inClearing(m.but, p, over);
  if (m.arc) return inCone(m.pos, m.r, m.arc, p, over);
  const c = midOf(m, p);
  return Math.hypot(p.x - c.x, (p.y - c.y) / MARK_DEPTH) <= m.r + over;
}

/** Too near it for comfort: they stop a step clear of a fire, and off the rim of lava. */
const comfort = (m: FloorMark): number => (m.arc ? 12 : m.stays ? 5 : 0);
const inOrBy = (m: FloorMark, p: Vec2): boolean => inMark(m, p, comfort(m));
/** The mark itself, however far it has gone about since. */
export const itself = (m: FloorMark): string => (m.follows || m.sweeps ? m.key.slice(0, m.key.lastIndexOf(":")) : m.key);
const noticed = (m: FloorMark, unit: Unit): boolean => m.t >= m.notice || !!unit.knows?.includes(itself(m));
/** Whom it is meant for. (Brambles hurt none of his own, but they keep out of them all
 *  the same: nobody could get at them in there. And what a Warlock's demons do on our side moves no
 *  boss and no rare an inch.) */
const minds = (m: FloorMark, unit: Unit): boolean => (m.team !== unit.team ? !standsFirm(unit) || !!CALLED_DEMONS[unit.defId] : m.kind === "brambles");

/** The mark `unit` has to get out of, if any: the one that goes off first. (`told`: seen or
 *  not, but only what it really stands in and what is still to come.) */
export function threatTo(unit: Unit, marks: readonly FloorMark[], told = false): FloorMark | null {
  if (unit.moveSpeed <= 0 || unit.homeAnchor || unit.brambles) return null;
  let worst: FloorMark | null = null;
  for (const m of marks) {
    if (!minds(m, unit) || m.follows === unit.uid || (told && m.kind === "rift")) continue;
    if (told ? m.done?.includes(unit.uid) || !inMark(m, unit.pos) : !noticed(m, unit) || !inOrBy(m, unit.pos)) continue;
    if (!worst || m.at - m.t < worst.at - worst.t) worst = m;
  }
  return worst;
}

/** Would going from `from` to `to` be walking into a mark? */
export const stepsInto = (unit: Unit, marks: readonly FloorMark[], from: Vec2, to: Vec2): boolean =>
  marks.some((m) => minds(m, unit) && noticed(m, unit) && !inOrBy(m, from) && inOrBy(m, to));

/** One step round whatever stays in the way between `from` and `to` (a step towards
 *  `goal`): along its edge, by the shorter side. Nothing if it has to wait instead. */
export function wayRound(unit: Unit, marks: readonly FloorMark[], from: Vec2, to: Vec2, goal: Vec2): Vec2 | null {
  const m = marks.find((q) => q.stays && minds(q, unit) && inOrBy(q, to));
  if (!m) return null;
  // Along the edge of the rift, if that gets it anywhere.
  if (m.but) {
    const on = { x: to.x, y: from.y };
    return Math.abs(on.x - from.x) > 0.3 && !stepsInto(unit, marks, from, on) ? on : null;
  }
  const [px, py] = [from.x - m.pos.x, (from.y - m.pos.y) / MARK_DEPTH];
  const far = Math.hypot(px, py) || 1;
  const step = dist(from, to);
  const ways = [1, -1].map((side) => {
    const [tx, ty] = [(-py / far) * side, (px / far) * side * MARK_DEPTH];
    const l = Math.hypot(tx, ty) || 1;
    return { x: from.x + (tx / l) * step, y: from.y + (ty / l) * step, good: tx * (goal.x - from.x) + ty * (goal.y - from.y) };
  });
  if (ways[1].good > ways[0].good) ways.reverse();
  const pick = ways.find((p) => p.x >= unit.radius && p.x <= FIELD_WIDTH - unit.radius && p.y >= 90 && p.y <= FIELD_HEIGHT - unit.radius && !stepsInto(unit, marks, from, p));
  return pick ? { x: pick.x, y: pick.y } : null;
}

/** Pick the way out and keep to it (MovementSystem walks it). */
export function runClear(unit: Unit, mark: FloorMark, marks: readonly FloorMark[], units: readonly Unit[] = []): void {
  if (unit.runTo && unit.runTo.from === mark.key && dist(unit.pos, unit.runTo) > 3) return;
  unit.runTo = { ...wayOut(unit, mark, marks, units), from: mark.key };
}

/** Where the shortest way out of `mark` ends: `past` its edge, no nearer to the wall at
 *  the top than `top`. */
function wayOut(unit: Unit, mark: FloorMark, marks: readonly FloorMark[], units: readonly Unit[], past = CLEAR, top = unit.radius): Vec2 {
  if (mark.kind === "rift") return backFrom(mark, unit.pos);
  if (mark.but) return wayIn(mark.but, unit.pos, unit.radius + past);
  const others = marks.filter((m) => m.key !== mark.key && m.team !== unit.team);
  // Lava stays, so a way out that ends under a boss would be pushed at for ever.
  const firm = mark.stays ? units.filter((u) => u.state !== "dead" && u.team !== unit.team && standsFirm(u)) : [];
  const R = mark.r + past + (mark.stays ? comfort(mark) : 0);
  const px = unit.pos.x - mark.pos.x;
  const py = (unit.pos.y - mark.pos.y) / MARK_DEPTH;
  let best = Infinity;
  let out = unit.pos;
  for (let i = 0; i < WAYS; i++) {
    const a = (i / WAYS) * Math.PI * 2;
    const dx = Math.cos(a);
    const dy = Math.sin(a);
    // Where this line leaves the mark.
    const vy = dy / MARK_DEPTH;
    const A = dx * dx + vy * vy;
    const B = px * dx + py * vy;
    const C = px * px + py * py - R * R;
    let far = mark.to || mark.arc ? outOfLane(mark, unit.pos, dx, dy, past) : (-B + Math.sqrt(Math.max(0, B * B - A * C))) / A;
    const x = unit.pos.x + dx * far;
    const y = unit.pos.y + dy * far;
    // A way that ends in the wall is only for want of another.
    if (x < unit.radius || x > FIELD_WIDTH - unit.radius || y < top || y > FIELD_HEIGHT - unit.radius) far += 10000;
    // Nor one that ends in the next mark.
    if (others.some((m) => inMark(m, { x, y }))) far += 5000;
    if (firm.some((b) => dist(b.pos, { x, y }) < b.radius + unit.radius)) far += 2500;
    if (far < best - 0.01) {
      best = far;
      out = { x, y };
    }
  }
  return { x: out.x, y: out.y };
}

export const LEAP_TICKS = secToTicks(0.35);
/** So far past the edge a leap lands, and no higher up the room than this. */
const LEAP_PAST = 14;
const LEAP_TOP = 100;
/** Out of half the room nobody gets in one leap. */
const LEAP_MOST = 150;

/** Tapped: off the floor this tick, and down again beside the mark. It has seen now what
 *  lies there, and does not walk back into it. */
export function leapClear(unit: Unit, mark: FloorMark, marks: readonly FloorMark[], units: readonly Unit[]): void {
  if (mark.kind === "arm" && mark.sweeps) return hopsOver(unit, mark);
  const out = mark.sweeps ? overBeam(unit, mark) : wayOut(unit, mark, marks, units, LEAP_PAST, LEAP_TOP);
  const far = mark.but ? Math.max(1, dist(unit.pos, out) / LEAP_MOST) : 1;
  leapTo(unit, { x: unit.pos.x + (out.x - unit.pos.x) / far, y: unit.pos.y + (out.y - unit.pos.y) / far });
  unit.knows = marks.filter((m) => minds(m, unit)).map(itself);
}

/** Straight up, and down again when the Chained Giant's arm has gone by under it. */
function hopsOver(unit: Unit, m: FloorMark): void {
  const to = Math.atan2((unit.pos.y - m.pos.y) / MARK_DEPTH, unit.pos.x - m.pos.x);
  const arm = m.arc!.way - m.sweeps! * m.arc!.half;
  const by = (Math.abs(to - arm) / Math.PI) * SWEEP_DRAGS;
  leapTo(unit, { x: unit.pos.x, y: unit.pos.y }, 40);
  unit.thrown!.ticks = Math.max(LEAP_TICKS + 2, Math.ceil(by) + 5);
}

/** Tapped, whoever wears the Fallen King's mark carries it off: one leap, and on from there to where it is
 *  farthest from all the others. It stays there until it has gone off (his kit takes the post away again). */
export function carryClear(unit: Unit, units: readonly Unit[], marks: readonly FloorMark[]): void {
  const rest = units.filter((u) => u !== unit && u.team === unit.team && u.state !== "dead");
  const others = marks.filter((m) => m.follows !== unit.uid && m.team !== unit.team);
  let best = -Infinity;
  let to = at(unit.pos);
  for (let y = LEAP_TOP + 30; y <= FIELD_HEIGHT - 60; y += 40) {
    for (let x = 48; x <= FIELD_WIDTH - 48; x += 32) {
      const p = { x, y };
      const clear = Math.min(170, ...rest.map((u) => Math.hypot(u.pos.x - x, (u.pos.y - y) / MARK_DEPTH)));
      // Well clear is enough: then the nearer, the better.
      const good = clear * 3 - dist(unit.pos, p) - (others.some((m) => inMark(m, p, 10)) ? 500 : 0);
      if (good > best + 0.01) [best, to] = [good, p];
    }
  }
  const far = Math.max(1, dist(unit.pos, to) / LEAP_MOST);
  leapTo(unit, { x: unit.pos.x + (to.x - unit.pos.x) / far, y: unit.pos.y + (to.y - unit.pos.y) / far });
  unit.post = to;
  unit.branded = { ...unit.branded!, ran: true };
}
const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });

/** Not away from what swings round, where it would catch up with him, but over it: the near
 *  edge of what lights up is where it is. With a wall close behind it, on round until there
 *  is floor. */
function overBeam(unit: Unit, m: FloorMark): Vec2 {
  const [x, y] = [unit.pos.x - m.pos.x, (unit.pos.y - m.pos.y) / MARK_DEPTH];
  const far = Math.max(30, Math.hypot(x, y));
  const over = m.arc!.half + 34 / far;
  let to = unit.pos;
  for (let back = over; back < Math.PI * 2 - over; back += 0.2) {
    const way = m.arc!.way - m.sweeps! * back;
    to = {
      x: clamp(m.pos.x + Math.cos(way) * far, unit.radius, FIELD_WIDTH - unit.radius),
      y: clamp(m.pos.y + Math.sin(way) * far * MARK_DEPTH, LEAP_TOP, FIELD_HEIGHT - unit.radius),
    };
    if (!inMark(m, to)) break;
  }
  return { x: to.x, y: to.y };
}

/** Pulled loose: it comes down on its feet `far` from `from`, or as near to that as there is
 *  floor. */
export function leapFree(unit: Unit, from: Vec2, far: number): void {
  leapTo(unit, landing(unit, from, far) ?? { x: unit.pos.x, y: unit.pos.y });
}

/** `high`: how far over the floor it is as it goes. */
export function leapTo(unit: Unit, to: Vec2, high = 0): void {
  unit.thrown = { from: { x: unit.pos.x, y: unit.pos.y }, to, t: 0, ticks: LEAP_TICKS, high, leap: true };
  unit.heldBy = undefined;
  unit.runTo = undefined;
}

/** How far it is that way to the edge of a lane, or of a cone. */
function outOfLane(m: FloorMark, p: Vec2, dx: number, dy: number, past: number): number {
  let far = 0;
  while (far < 400 && inMark(m, { x: p.x + dx * far, y: p.y + dy * far }, past)) far += 3;
  return far;
}

export const THROW_TICKS = secToTicks(0.55);

/** Straight away from `from`, `far` from there: or as near to straight as there is floor. */
function landing(unit: Unit, from: Vec2, far: number, top = LEAP_TOP): Vec2 | null {
  const x = unit.pos.x - from.x;
  const y = unit.pos.y - from.y;
  const away = x === 0 && y === 0 ? Math.PI / 2 : Math.atan2(y, x);
  // Nobody lands on the wall at the top (nor in the rift: `top`).
  for (let i = 0; i <= 30; i++) {
    // Straight, then a little to the one side, a little to the other, and on round.
    const a = away + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (Math.PI / 15);
    const p = { x: from.x + Math.cos(a) * far, y: from.y + Math.sin(a) * far };
    if (p.x >= unit.radius && p.x <= FIELD_WIDTH - unit.radius && p.y >= top && p.y <= FIELD_HEIGHT - unit.radius) return p;
  }
  return null;
}

/** Blow `unit` off its feet, to land `far` from `from`. It can do nothing on the way. */
export function throwClear(unit: Unit, from: Vec2, far: number, high = 0, top?: number, ticks = THROW_TICKS): void {
  const to = unstoppable(unit) ? null : landing(unit, from, far, top);
  if (!to) return;
  unit.thrown = { from: { x: unit.pos.x, y: unit.pos.y }, to, t: 0, ticks, high };
  unit.heldBy = undefined;
  unit.runTo = undefined;
  unit.chargeTicks = 0;
  unit.chargeTargetUid = null;
}

/** A blow that throws back whoever it hits: a knight who holds his ground flies only a part of the way, and is
 *  back on his feet the sooner for it (`GROUND_GIVEN`). Not for letting go of somebody who was held: him one has to
 *  put down somewhere (`throwClear`). */
export function pushBack(unit: Unit, from: Vec2, far: number, high = 0, top?: number): void {
  if (!holdsGround(unit)) return throwClear(unit, from, far, high, top);
  const near = dist(unit.pos, from);
  throwClear(unit, from, near + (far - near) * GROUND_GIVEN, high * GROUND_GIVEN, top, Math.max(1, Math.round(THROW_TICKS * Math.sqrt(GROUND_GIVEN))));
}

/** One tick of its flight, or a part of one. */
export function stepThrown(unit: Unit, ticks = 1): void {
  const th = unit.thrown!;
  th.t = Math.min(th.ticks, th.t + ticks);
  const p = th.t / th.ticks;
  unit.pos = { x: th.from.x + (th.to.x - th.from.x) * p, y: th.from.y + (th.to.y - th.from.y) * p };
  if (th.t >= th.ticks) unit.thrown = undefined;
}

/** Off the floor: nobody bumps into it, nothing holds it. */
export function isAirborne(u: Unit): boolean {
  if (u.thrown) return true;
  if (u.bossMove?.away && u.state !== "dead") return true;
  const air = u.bossMove?.air;
  return !!air && u.state !== "dead" && u.bossMove!.t >= air[0] && u.bossMove!.t < air[1];
}

/** On its way from `from` to `aim`: where it is when this tick is over. */
export function onAir(mv: BossMove): Vec2 {
  const [a, b] = mv.air!;
  const p = clamp((mv.t + 1 - a) / (b - a), 0, 1);
  return { x: mv.from.x + (mv.aim.x - mv.from.x) * p, y: mv.from.y + (mv.aim.y - mv.from.y) * p };
}

/** A move has been made once it lands. This one has once he kneels: it is there to be broken. */
const SEEN_AT: Partial<Record<BossMove["id"], number>> = { prayer: PRAYER_KNEELS };

/** One tick of a boss's move. False = it was stopped, and the unit goes on with
 *  its turn. */
export function stepBossMove(unit: Unit, ctx: KitCtx): boolean {
  const mv = unit.bossMove!;
  const kit = getKit(unit.defId);
  const prey = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (mv.t < mv.stopBefore && prey?.state === "dead") {
    unit.bossMove = undefined;
    ctx.spawnFloatingText(unit, "Stopped!", "crit");
    unit.castTicks = unit.castTicksMax = 0;
    return false;
  }
  kit?.stepMove?.(unit, mv, ctx);
  if (unit.state === "dead") return true;
  // One move can end in another.
  if (unit.bossMove !== mv) {
    unit.state = "casting";
    return true;
  }
  mv.t++;
  if (unit.bossTier && mv.t > (SEEN_AT[mv.id] ?? mv.stopBefore)) shown(unit, mv.id);
  // The wind-up shows as a cast.
  unit.castTicks = Math.max(0, mv.stopBefore - mv.t);
  unit.castTicksMax = unit.castTicks > 0 ? mv.stopBefore : 0;
  if (mv.t >= mv.ticks) {
    unit.bossMove = undefined;
    unit.state = "idle";
  } else {
    unit.state = "casting";
  }
  return true;
}

/** Whoever is held, or shut in a cage of roots, cannot do a thing until it is let go. */
export function stillHeld(unit: Unit, byUid: Map<string, Unit>): boolean {
  if (!unit.heldBy) return false;
  const holder = byUid.get(unit.heldBy);
  if (holder && holder.state !== "dead" && ((holder.bossMove?.preyUid ?? holder.growth?.holds) === unit.uid || holder.bossMove?.holds?.includes(unit.uid))) return true;
  unit.heldBy = undefined;
  return false;
}

/** Do somebody's roots still drink from it? */
export function stillTied(unit: Unit, byUid: Map<string, Unit>): boolean {
  const to = unit.tiedTo ? byUid.get(unit.tiedTo) : undefined;
  return !!to?.bossMove && to.state !== "dead" && !to.bossMove.over && !!to.bossMove.ties?.includes(unit.uid);
}

/** Could a tap have kept this from `unit`: does somebody hold it, or does it stand in floor `by` had marked? */
function warned(unit: Unit, by: Unit): boolean {
  if (unit.heldBy || unit.tiedTo === by.uid) return true;
  if (unit.moveSpeed <= 0 || unit.homeAnchor) return false;
  // (What goes off this very tick is no mark any more: marksOf has let go of it.)
  const mv = by.bossMove;
  if ((mv?.marks ?? (mv?.mark ? [mv.mark] : [])).some((m) => mv!.t >= (m.since ?? 0) && inMark(m, unit.pos))) return true;
  return marksOf([by]).some((m) => m.follows !== unit.uid && inMark(m, unit.pos));
}
/** What a kit's blow comes to: a boss's or a rare's is dearer to whoever was not tapped out of its way.
 *  Their plain blows, their poison and what flies from them never come through here. */
export const dearer = (target: Unit, amount: number, source: Unit): number =>
  source.missed !== undefined && source.missed !== 1 && amount > 0 && source.team !== target.team && warned(target, source) ? Math.round(amount * source.missed) : amount;

/** The spot whose mark would catch the most of `foes`: on one of them, no farther
 *  than `reach`. Ties go to the nearer one, then by uid. */
export function thickest(unit: Unit, foes: readonly Unit[], reach: number, r: number): Unit | null {
  let best: Unit | null = null;
  let most = 0;
  let near = Infinity;
  for (const e of foes) {
    if (e.state === "dead" || e.effects.some((f) => f.type === "stealth")) continue;
    const d = dist(unit.pos, e.pos);
    if (d > reach) continue;
    const n = foes.filter((o) => o.state !== "dead" && inMark({ pos: e.pos, r }, o.pos)).length;
    if (n > most || (n === most && (d < near || (d === near && best !== null && e.uid < best.uid)))) {
      best = e;
      most = n;
      near = d;
    }
  }
  return best;
}

