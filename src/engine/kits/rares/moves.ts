// ============================================================================
// The rares' big moves (the user picked all 33 of them, 2026-12-27) - what the nine
// have in common.
//
// A rare keeps everything it could do already; on top of that it has two to five big
// moves, in every mode, built like a boss's (engine/BossMoves): marked on the floor
// first. Nothing holds a rare (BOSS_WARDS, data/units). Who is a rare is stamped on
// the unit (`Unit.rare`) by the controller that sends it in. The same creature met
// anywhere else (an Archmage in somebody's warband) has none of it.
//
// `rareKit` puts the moves on top of the kit it had: they take turns, each with its own
// wait, with a breath between two of them. No dice but ctx.rng; ties by uid.
// ============================================================================
import type { BossMove, RareMoveId, RareState, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "../UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { isAirborne, MARK_DEPTH } from "../../BossMoves";
import { atMark, shown, whole } from "../../BossStrength";

/** On Normal, on Hard, on Elite. */
export type Power = readonly [normal: number, hard: number, elite: number];
const TIER = { normal: 0, hard: 1, elite: 2 } as const;
export const by = (unit: Unit, p: Power): number => p[TIER[unit.rare?.tier ?? "normal"]];
/** So many times its own blow. */
export const blow = (unit: Unit, p: Power): number => Math.max(1, Math.round(unit.damage * by(unit, p)));

/** From the end of one big move to the next, and before the first. */
const BREATH: Power = [secToTicks(2.8), secToTicks(2.4), secToTicks(2.1)];
const FIRST = secToTicks(2.5);

export function makeRare(tier: RareState["tier"], blow: number, speed: number): RareState {
  return { tier, blow, speed, rest: FIRST, turn: -1, waits: {}, used: {} };
}

/** What a move needs to begin: the rest of it is the same for all. */
export type Begins = Pick<BossMove, "ticks" | "stopBefore" | "aim"> & Partial<BossMove>;
export interface RareMove {
  id: RareMoveId;
  /** Seconds until it may come again. */
  every: number;
  /** It does not wait for its turn, nor for the breath. */
  urgent?: boolean;
  /** Null: not now. */
  start(unit: Unit, ctx: KitCtx, rare: RareState): Begins | null;
  step(unit: Unit, mv: BossMove, ctx: KitCtx, rare: RareState): void;
}

export const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
export const up = (e: Unit): boolean => e.state !== "dead";
export const inReach = (e: Unit): boolean => up(e) && !isAirborne(e) && e.spreeTicks <= 0;
export const hidden = (e: Unit): boolean => e.effects.some((f) => f.type === "stealth");
const byUid = (a: Unit, b: Unit): number => (a.uid < b.uid ? -1 : 1);
/** Those of them it can see, nearest first. */
export const nearest = (unit: Unit, foes: readonly Unit[]): Unit[] =>
  foes.filter((e) => up(e) && !hidden(e)).sort((a, b) => dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || byUid(a, b));
/** The same without anybody's wolves and turrets, unless there is nobody else. */
export function band(unit: Unit, foes: readonly Unit[]): Unit[] {
  const all = nearest(unit, foes);
  const own = all.filter((e) => !SUMMONED_UNIT_IDS.has(e.defId) && !e.growth);
  return own.length > 0 ? own : all;
}
export function middle(foes: readonly Unit[]): Vec2 {
  const n = Math.max(1, foes.length);
  return { x: foes.reduce((s, e) => s + e.pos.x, 0) / n, y: foes.reduce((s, e) => s + e.pos.y, 0) / n };
}
/** The way from one spot to another, on the floor itself (it is seen at a slant). */
export const wayTo = (a: Vec2, b: Vec2): number => Math.atan2((b.y - a.y) / MARK_DEPTH, b.x - a.x);
/** How far it is, on the floor itself. */
export const span = (a: Vec2, b: Vec2): number => Math.hypot(b.x - a.x, (b.y - a.y) / MARK_DEPTH);
/** So far from `from` that way. */
export const reach = (from: Vec2, way: number, far: number): Vec2 => ({ x: from.x + Math.cos(way) * far, y: from.y + Math.sin(way) * far * MARK_DEPTH });
/** As far as that way goes, up to `most`. */
export function toWall(from: Vec2, way: number, most = Infinity): Vec2 {
  const [vx, vy] = [Math.cos(way), Math.sin(way) * MARK_DEPTH];
  const tx = vx > 0 ? (FIELD_WIDTH - 14 - from.x) / vx : vx < 0 ? (14 - from.x) / vx : Infinity;
  const ty = vy > 0 ? (FIELD_HEIGHT - 30 - from.y) / vy : vy < 0 ? (84 - from.y) / vy : Infinity;
  return reach(from, way, Math.max(30, Math.min(tx, ty, most)));
}
export const inRoom = (p: Vec2, margin = 30): Vec2 => ({
  x: Math.max(margin, Math.min(FIELD_WIDTH - margin, p.x)),
  y: Math.max(110, Math.min(FIELD_HEIGHT - 60, p.y)),
});
/** How much of its life it has lost since the move began to count. */
export const lost = (unit: Unit, mv: BossMove): number => (mv.life! - unit.hp - unit.shieldHp) / whole(unit);
/** One of its own, made with part of its life and its blow. */
export function called(unit: Unit, u: Unit, life: number, hits: number): void {
  u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * life));
  u.damage = Math.max(0, Math.round(unit.damage * hits));
  u.carryDamage = unit.carryDamage;
}

function next(unit: Unit, ctx: KitCtx, rare: RareState, moves: readonly RareMove[]): void {
  const n = moves.length;
  // Which comes first is anybody's guess: not every fight opens the same.
  if (rare.turn < 0) rare.turn = Math.floor(ctx.rng.next() * n) % n;
  // At a mark it is the turn of one nobody has seen yet, and at once.
  const fresh = atMark(unit) ? Array.from({ length: n }, (_, i) => moves[(rare.turn + i) % n]).filter((m) => !rare.shown?.includes(m.id)) : [];
  const order = [...fresh, ...moves.filter((m) => m.urgent), ...(rare.rest > 0 ? [] : Array.from({ length: n }, (_, i) => moves[(rare.turn + i) % n]).filter((m) => !m.urgent))];
  for (const m of order) {
    if ((rare.waits[m.id] ?? 0) > 0) continue;
    const begins = m.start(unit, ctx, rare);
    if (!begins) continue;
    unit.bossMove = { id: m.id, t: 0, from: at(unit.pos), ...begins };
    unit.chargeTicks = 0;
    unit.runTo = undefined;
    rare.waits[m.id] = secToTicks(m.every);
    rare.used[m.id] = (rare.used[m.id] ?? 0) + 1;
    if (!m.urgent) rare.turn = (moves.indexOf(m) + 1) % n;
    return;
  }
}

type Step = RareMove["step"];
/** `base`, and on top of it the moves; `ends`: what one of them can turn into. Whatever
 *  `more` has comes on top of the base's own. */
export function rareKit(base: UnitKit, moves: readonly RareMove[], more: UnitKit = {}, ends: Partial<Record<RareMoveId, Step>> = {}): UnitKit {
  const steps: Partial<Record<string, Step>> = { ...ends };
  for (const m of moves) steps[m.id] = m.step;
  return {
    ...base,
    // (Only whose grip can be broken has it: engine/Taps asks.)
    ...(more.tornFree ? { tornFree: more.tornFree } : {}),

    onTick(unit, ctx) {
      base.onTick?.(unit, ctx);
      const { rare } = unit;
      if (!rare || !up(unit)) return;
      more.onTick?.(unit, ctx);
      for (const m of moves) if ((rare.waits[m.id] ?? 0) > 0) rare.waits[m.id]!--;
      if (unit.bossMove) return;
      if (rare.rest > 0) rare.rest--;
      if (unit.castTicks > 0 || unit.thrown || unit.heldBy || unit.spreeTicks > 0 || !ctx.enemies.some(up)) return;
      next(unit, ctx, rare, moves);
    },

    stepMove(unit, mv, ctx) {
      const { rare } = unit;
      if (!rare) return;
      if (mv.t === mv.stopBefore && moves.some((m) => m.id === mv.id)) shown(unit, mv.id);
      steps[mv.id]?.(unit, mv, ctx, rare);
      // (He needs no breath for one quick step.)
      if (mv.id !== "blur") rare.rest = by(unit, BREATH);
      // Nor does it cast right on top of one.
      unit.abilityCooldown = Math.max(unit.abilityCooldown, 12);
    },

    onWouldTakeDamage(unit, amount, source, ctx) {
      return (unit.rare && more.onWouldTakeDamage?.(unit, amount, source, ctx)) || base.onWouldTakeDamage?.(unit, amount, source, ctx) || false;
    },
    modifyIncomingDamage(unit, amount, source, ctx) {
      const n = base.modifyIncomingDamage?.(unit, amount, source, ctx) ?? amount;
      return unit.rare ? more.modifyIncomingDamage?.(unit, n, source, ctx) ?? n : n;
    },
    onDamaged(unit, amount, source, ctx) {
      base.onDamaged?.(unit, amount, source, ctx);
      if (unit.rare && up(unit)) more.onDamaged?.(unit, amount, source, ctx);
    },
    onWouldDie(unit, source, ctx) {
      return (unit.rare && more.onWouldDie?.(unit, source, ctx)) || base.onWouldDie?.(unit, source, ctx) || false;
    },
    onDeath(unit, ctx) {
      base.onDeath?.(unit, ctx);
      if (unit.rare) more.onDeath?.(unit, ctx);
    },
  };
}
