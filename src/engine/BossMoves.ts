// ============================================================================
// BossMoves — the big moves a boss announces before it makes them.
//
// A kit starts one by putting a BossMove on its unit; from then on the move owns
// the boss's whole turn (stepBossMove, called from CombatSystem before the stun
// gate) until its ticks run out. The kit's `stepMove` hook does the move itself.
//
//   • While it winds up (`t < stopBefore`) a stun stops it.
//   • The floor it is going to hit is MARKED until `mark.at`. Marks are not kept
//     anywhere: marksOf reads them off the bosses, for the fight and for the
//     Renderer alike, so what is drawn is exactly what is hit.
//   • Whoever stands in an enemy's mark walks out of it by the shortest way
//     (runClear) after a moment to notice. Slow feet do not always make it.
//
// Which moves a boss has depends on `unit.bossTier` (stamped by WaveController on
// Hard and Elite; absent everywhere else). Deterministic: no RNG, ties by order.
// ============================================================================

import type { BossMove, FloorMark, Unit, Vec2 } from "@/types";
import { getUnitDef } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dist } from "@/utils/math";
import { brambleStep, clearing, inClearing, wayIn } from "./Brambles";
import { getKit, type KitCtx } from "./kits/UnitKit";
import { BRAMBLES_LIT } from "./kits/elderTreantBeats";
import { eclipseNow, SAFE } from "./kits/eclipseWardenBeats";
import { LAVA_R } from "./kits/forgeGolemBeats";
import { isFeared, isPolymorphed, isStunned } from "./StatusEffectSystem";

/** The floor is seen at a slant: a mark is this much less deep than wide. */
export const MARK_DEPTH = 0.8;
/** How long a unit takes to see that it stands in the wrong place. */
export const NOTICE_TICKS = secToTicks(0.5);
/** How far past the edge it goes. */
const CLEAR = 6;
/** Ways out it weighs up. */
const WAYS = 16;

/** Every patch of floor that is about to be hit. */
export function marksOf(units: readonly Unit[]): FloorMark[] {
  const out: FloorMark[] = [];
  for (const u of units) {
    const mv = u.bossMove;
    if (u.state === "dead") continue;
    if (u.brambles) {
      const { step, lit, since } = brambleStep(u.brambles);
      const taken = (n: number, t: number, at: number): void => {
        out.push({ kind: "brambles", pos: u.brambles!.to, r: 0, but: clearing(u.brambles!, n), at, key: `${u.uid}:brambles:${n}`, ownerUid: u.uid, team: u.team, t });
      };
      // What they have already is as bad as a mark going off this moment.
      if (step > 0) taken(step, NOTICE_TICKS, NOTICE_TICKS);
      if (lit) taken(step + 1, since, BRAMBLES_LIT);
    }
    // So has lava.
    u.forge?.pools.forEach((p, i) => out.push({ kind: "lava", pos: p, r: LAVA_R, stays: true, at: NOTICE_TICKS, key: `${u.uid}:lava:${i}`, ownerUid: u.uid, team: u.team, t: NOTICE_TICKS }));
    // Half the floor: it is as bad while it burns.
    const sky = u.warden?.sky && eclipseNow(u.warden.sky);
    if (sky) {
      const [t, goes] = sky.burning ? [NOTICE_TICKS, NOTICE_TICKS] : [sky.since, sky.of];
      out.push({ kind: "half", pos: { x: SAFE[sky.side].x0, y: 0 }, r: 0, but: SAFE[sky.side], at: goes, key: `${u.uid}:half:${sky.turn}`, ownerUid: u.uid, team: u.team, t });
    }
    if (!mv) continue;
    (mv.marks ?? (mv.mark ? [mv.mark] : [])).forEach((m, i) => {
      const since = m.since ?? 0;
      if (mv.t < since || mv.t >= m.at) return;
      // One that goes about: they pick a new way out now and again.
      const key = `${u.uid}:${i}${m.follows || m.sweeps ? `:${Math.floor((mv.t - since) / 8)}` : ""}`;
      out.push({ ...m, at: m.at - since, key, ownerUid: u.uid, team: u.team, t: mv.t - since });
    });
  }
  return out;
}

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
const noticed = (m: FloorMark): boolean => m.t >= NOTICE_TICKS;
/** Whom it is meant for. (Brambles hurt none of his own, but they keep out of them all
 *  the same: nobody could get at them in there.) */
const minds = (m: FloorMark, team: Unit["team"]): boolean => m.team !== team || m.kind === "brambles";

/** The mark `unit` has to get out of, if any: the one that goes off first. */
export function threatTo(unit: Unit, marks: readonly FloorMark[]): FloorMark | null {
  if (unit.moveSpeed <= 0 || unit.homeAnchor || unit.brambles) return null;
  let worst: FloorMark | null = null;
  for (const m of marks) {
    if (!minds(m, unit.team) || m.follows === unit.uid || !noticed(m) || !inOrBy(m, unit.pos)) continue;
    if (!worst || m.at - m.t < worst.at - worst.t) worst = m;
  }
  return worst;
}

/** Would going from `from` to `to` be walking into a mark? */
export const stepsInto = (team: Unit["team"], marks: readonly FloorMark[], from: Vec2, to: Vec2): boolean =>
  marks.some((m) => minds(m, team) && noticed(m) && !inOrBy(m, from) && inOrBy(m, to));

/** One step round whatever stays in the way between `from` and `to` (a step towards
 *  `goal`): along its edge, by the shorter side. Nothing if it has to wait instead. */
export function wayRound(unit: Unit, marks: readonly FloorMark[], from: Vec2, to: Vec2, goal: Vec2): Vec2 | null {
  const m = marks.find((q) => q.stays && minds(q, unit.team) && inOrBy(q, to));
  if (!m) return null;
  const [px, py] = [from.x - m.pos.x, (from.y - m.pos.y) / MARK_DEPTH];
  const far = Math.hypot(px, py) || 1;
  const step = dist(from, to);
  const ways = [1, -1].map((side) => {
    const [tx, ty] = [(-py / far) * side, (px / far) * side * MARK_DEPTH];
    const l = Math.hypot(tx, ty) || 1;
    return { x: from.x + (tx / l) * step, y: from.y + (ty / l) * step, good: tx * (goal.x - from.x) + ty * (goal.y - from.y) };
  });
  if (ways[1].good > ways[0].good) ways.reverse();
  const pick = ways.find((p) => p.x >= unit.radius && p.x <= FIELD_WIDTH - unit.radius && p.y >= 90 && p.y <= FIELD_HEIGHT - unit.radius && !stepsInto(unit.team, marks, from, p));
  return pick ? { x: pick.x, y: pick.y } : null;
}

/** Pick the way out and keep to it (MovementSystem walks it). */
export function runClear(unit: Unit, mark: FloorMark, marks: readonly FloorMark[], units: readonly Unit[] = []): void {
  if (unit.runTo && unit.runTo.from === mark.key && dist(unit.pos, unit.runTo) > 3) return;
  if (mark.but) {
    unit.runTo = { ...wayIn(mark.but, unit.pos, unit.radius + CLEAR), from: mark.key };
    return;
  }
  const others = marks.filter((m) => m.key !== mark.key && m.team !== unit.team);
  // Lava stays, so a way out that ends under a boss would be pushed at for ever.
  const firm = mark.stays ? units.filter((u) => u.state !== "dead" && u.team !== unit.team && getUnitDef(u.defId).immovable) : [];
  const R = mark.r + CLEAR + (mark.stays ? comfort(mark) : 0);
  const px = unit.pos.x - mark.pos.x;
  const py = (unit.pos.y - mark.pos.y) / MARK_DEPTH;
  let best = Infinity;
  for (let i = 0; i < WAYS; i++) {
    const a = (i / WAYS) * Math.PI * 2;
    const dx = Math.cos(a);
    const dy = Math.sin(a);
    // Where this line leaves the mark.
    const vy = dy / MARK_DEPTH;
    const A = dx * dx + vy * vy;
    const B = px * dx + py * vy;
    const C = px * px + py * py - R * R;
    let far = mark.to || mark.arc ? outOfLane(mark, unit.pos, dx, dy) : (-B + Math.sqrt(Math.max(0, B * B - A * C))) / A;
    const x = unit.pos.x + dx * far;
    const y = unit.pos.y + dy * far;
    // A way that ends in the wall is only for want of another.
    if (x < unit.radius || x > FIELD_WIDTH - unit.radius || y < unit.radius || y > FIELD_HEIGHT - unit.radius) far += 10000;
    // Nor one that ends in the next mark.
    if (others.some((m) => inMark(m, { x, y }))) far += 5000;
    if (firm.some((b) => dist(b.pos, { x, y }) < b.radius + unit.radius)) far += 2500;
    if (far < best - 0.01) {
      best = far;
      unit.runTo = { x, y, from: mark.key };
    }
  }
}

/** How far it is that way to the edge of a lane, or of a cone. */
function outOfLane(m: FloorMark, p: Vec2, dx: number, dy: number): number {
  let far = 0;
  while (far < 400 && inMark(m, { x: p.x + dx * far, y: p.y + dy * far }, CLEAR)) far += 3;
  return far;
}

export const THROW_TICKS = secToTicks(0.55);

/** Blow `unit` off its feet, straight away from `from`, to land `far` from there: or
 *  as near to straight as there is floor to land on. It can do nothing on the way. */
export function throwClear(unit: Unit, from: Vec2, far: number, high = 0): void {
  const x = unit.pos.x - from.x;
  const y = unit.pos.y - from.y;
  const away = x === 0 && y === 0 ? Math.PI / 2 : Math.atan2(y, x);
  // Nobody lands on the wall at the top.
  const top = 100;
  let to: Vec2 | null = null;
  for (let i = 0; i <= 30 && !to; i++) {
    // Straight, then a little to the one side, a little to the other, and on round.
    const a = away + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (Math.PI / 15);
    const p = { x: from.x + Math.cos(a) * far, y: from.y + Math.sin(a) * far };
    if (p.x >= unit.radius && p.x <= FIELD_WIDTH - unit.radius && p.y >= top && p.y <= FIELD_HEIGHT - unit.radius) to = p;
  }
  if (!to) return;
  unit.thrown = { from: { x: unit.pos.x, y: unit.pos.y }, to, t: 0, ticks: THROW_TICKS, high };
  unit.heldBy = undefined;
  unit.runTo = undefined;
  unit.chargeTicks = 0;
  unit.chargeTargetUid = null;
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

/** One tick of a boss's move. False = it was stopped, and the unit goes on with
 *  its turn (the stun that stopped it is next). */
export function stepBossMove(unit: Unit, ctx: KitCtx): boolean {
  const mv = unit.bossMove!;
  const kit = getKit(unit.defId);
  const prey = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (mv.t < mv.stopBefore) {
    if (isStunned(unit) || isPolymorphed(unit) || isFeared(unit) || (prey && prey.state === "dead")) {
      unit.bossMove = undefined;
      ctx.spawnFloatingText(unit, "Stopped!", "crit");
      // A stun leaves the cast bar to the engine's own "the spell fizzles".
      if (!isStunned(unit)) unit.castTicks = unit.castTicksMax = 0;
      return false;
    }
  }
  kit?.stepMove?.(unit, mv, ctx);
  if (unit.state === "dead") return true;
  // One move can end in another.
  if (unit.bossMove !== mv) {
    unit.state = "casting";
    return true;
  }
  mv.t++;
  // The wind-up shows as a cast, and whoever breaks casts goes for it.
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

