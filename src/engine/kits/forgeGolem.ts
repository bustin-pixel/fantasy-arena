// Forge Golem — the Deep Forge boss, a furnace that walks.
//   Overheat — below 50% HP its core runs away with it: +40% attack speed AND its
//     basic swings themselves ignite the target (onTick recompute + onAfterAttack).
// Its big moves (engine/BossMoves; the user picked them, 2026-12-27):
//   Furnace Breath — every mode. The grate in his chest goes white, a cone lights up
//     before him, and he pours fire over all of it.
//   Molten Floor — Hard and Elite, on Normal below half his life. His fists crack vents open under the band, and the
//     lava stays (`Unit.forge.pools`): less and less floor to stand on. They keep far
//     enough apart to walk between (MovementSystem goes round them).
//   Meltdown — Elite, once, at half his life. He stands still and heats (`BossMove.heat`).
//     Every hit cools him a little, frost on him a lot. At 1 he goes off across the whole
//     room; at 0 he is out cold for a while, and easier to hurt.
import type { BossMove, MarkShape, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { inMark, isAirborne, MARK_DEPTH } from "../BossMoves";
import { hardMove, owes } from "../BossStrength";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import {
  BLAST_AT, BLAST_SPEED, BLAST_TICKS, BREATH_BLOWS, BREATH_ENDS, BREATH_FRONT, BREATH_TICKS, COOL_TICKS, FLOOR_EVERY, FLOOR_FIRST, FLOOR_TICKS, HEAT_RISES,
  LAVA_BURNS, LAVA_R, MELT_TICKS, VENTS_OPEN,
} from "./forgeGolemBeats";
import { grownHit } from "../Growth";

const OVERHEAT_BELOW = 0.5;
const OVERHEAT_HASTE = 0.4; // +40% attack speed under half HP

/** The cone: how far, half how wide, and the blow, in times his own. */
export const BREATH = { r: 285, half: 0.74 };
const BREATH_BLOW = { normal: 2.2, hard: 2.6, elite: 2.8 };
/** Which ways he can turn it. */
const WAYS = 24;

/** The pools: how many he opens at once, how many in all, and what one burns
 *  every half second. They leave a path between them, and to the walls. */
const PATH = 16;
const FLOOR = { normal: { n: 2, most: 6, burns: 0.35 }, hard: { n: 2, most: 10, burns: 0.4 }, elite: { n: 3, most: 14, burns: 0.45 } };

/** Meltdown, a tick at a time: he heats (faster and faster), and frost on him cools; so
 *  does each hit, and one within `apart` ticks of the last `close` as much. */
const HEAT = { from: 0.45, rises: 0.0022, faster: secToTicks(3), frost: 0.008, hit: 0.1, apart: 7, close: 0.25 };
const BLAST = 5;
/** Out cold: every blow does this much more. */
const COLD_TAKES = 1.3;

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit): boolean => e.state !== "dead";
export const isOverheated = (unit: Unit): boolean => unit.hp < unit.maxHp * OVERHEAT_BELOW;
/** How far off on the floor, which is seen at a slant. */
const off = (a: Vec2, b: Vec2): number => Math.hypot(b.x - a.x, (b.y - a.y) / MARK_DEPTH);

function setAlight(e: Unit, unit: Unit, sec: number): void {
  applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: sec, damagePerTick: Math.max(1, Math.round(unit.damage * 0.15)), tickIntervalSec: 0.5 }));
}
/** What fire can get at. */
const inReach = (e: Unit): boolean => up(e) && !isAirborne(e) && e.spreeTicks <= 0;

/** The cone, turned so that it lies over as many of them as it can; of two as good,
 *  the one nearer to whom he fights. */
function cone(unit: Unit, ctx: KitCtx): MarkShape {
  const t = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined;
  const to = t && up(t) ? t.pos : { x: unit.pos.x, y: unit.pos.y + 1 };
  const base = Math.atan2((to.y - unit.pos.y) / MARK_DEPTH, to.x - unit.pos.x);
  let best: MarkShape | null = null;
  let most = -1;
  for (let i = 0; i < WAYS; i++) {
    // Straight at him, then a little to either side, and on round.
    const way = base + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * ((Math.PI * 2) / WAYS);
    const mark: MarkShape = { kind: "breath", pos: at(unit.pos), r: BREATH.r, arc: { way, half: BREATH.half }, at: BREATH_ENDS };
    const under = ctx.enemies.filter((e) => up(e) && inMark(mark, e.pos)).length;
    if (under > most) {
      most = under;
      best = mark;
    }
  }
  return best!;
}

/** The front of the fire runs down the cone; whoever it finds there, or walks into it
 *  while it pours, is hit once. */
function stepBreath(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < BREATH_BLOWS || mv.t >= BREATH_ENDS) return;
  const far = (BREATH.r * (mv.t - BREATH_BLOWS + 1)) / BREATH_FRONT;
  for (const e of ctx.enemies) {
    if (!inReach(e) || mv.struck!.includes(e.uid) || off(unit.pos, e.pos) > far || !inMark(mv.mark!, e.pos)) continue;
    mv.struck!.push(e.uid);
    ctx.dealDamage(e, Math.round(unit.damage * BREATH_BLOW[unit.bossTier ?? "normal"]), unit);
    if (up(e)) setAlight(e, unit, 2);
  }
}

/** Where the next vents open: under one of them each, or as near as the other pools and
 *  the walls allow. */
export function vents(foes: readonly Unit[], pools: readonly Vec2[], n: number, turn: number): Vec2[] {
  const out: Vec2[] = [];
  const free = (p: Vec2) =>
    p.x >= LAVA_R + PATH && p.x <= FIELD_WIDTH - LAVA_R - PATH && p.y >= 150 && p.y <= 660 && [...pools, ...out].every((o) => off(o, p) >= LAVA_R * 2 + PATH);
  for (let i = 0; i < foes.length && out.length < n; i++) {
    const p = foes[(i + turn) % foes.length].pos;
    const spots = [p, ...[24, 48, 80, 115].flatMap((far) => Array.from({ length: 8 }, (_, k) => ({ x: p.x + Math.cos((k / 8) * Math.PI * 2) * far, y: p.y + Math.sin((k / 8) * Math.PI * 2) * far * MARK_DEPTH })))];
    const spot = spots.find(free);
    if (spot) out.push(at(spot));
  }
  return out;
}

function stepFloor(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== VENTS_OPEN) return;
  const { burns } = FLOOR[unit.bossTier!];
  for (const m of mv.marks!) unit.forge!.pools.push({ ...at(m.pos), t: 0 });
  for (const e of ctx.enemies) {
    if (!inReach(e) || !mv.marks!.some((m) => inMark(m, e.pos))) continue;
    ctx.dealDamage(e, Math.max(1, Math.round(unit.damage * burns * 2)), unit);
    if (up(e)) setAlight(e, unit, 1.5);
  }
}

/** The lava that lies there already. */
function burnFloor(unit: Unit, ctx: KitCtx): void {
  const f = unit.forge!;
  for (const p of f.pools) p.t++;
  if (f.pools.length === 0 || ctx.tick % LAVA_BURNS !== 0) return;
  for (const e of ctx.enemies) {
    if (!inReach(e) || !f.pools.some((p) => p.t > 1 && inMark({ pos: p, r: LAVA_R }, e.pos))) continue;
    ctx.dealDamage(e, Math.max(1, Math.round(unit.damage * FLOOR[unit.bossTier!].burns)), unit);
  }
}

function stepMelt(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < HEAT_RISES) return;
  mv.heat! += HEAT.rises * (1 + (mv.t - HEAT_RISES) / HEAT.faster) - (unit.effects.some((e) => e.cold) ? HEAT.frost : 0);
  if (mv.heat! > 0 && mv.heat! < 1) return;
  const hot = mv.heat! >= 1;
  unit.bossMove = { id: hot ? "boils_over" : "cools_off", t: 0, ticks: hot ? BLAST_TICKS : COOL_TICKS, stopBefore: 0, from: mv.from, aim: mv.aim, struck: [] };
  ctx.spawnFloatingText(unit, hot ? "MELTDOWN!" : "Cooled!", "crit");
}

/** A ring of fire runs out over the whole floor. */
function stepBlast(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < BLAST_AT) return;
  const far = (mv.t - BLAST_AT + 1) * BLAST_SPEED;
  for (const e of ctx.enemies) {
    if (!inReach(e) || mv.struck!.includes(e.uid) || off(unit.pos, e.pos) > far) continue;
    mv.struck!.push(e.uid);
    ctx.dealDamage(e, Math.round(unit.damage * BLAST), unit);
    if (up(e)) setAlight(e, unit, 2);
  }
}

export const forgeGolemKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    // Overheat: recompute attack speed from base each tick so the bonus toggles the
    // instant HP crosses the threshold (and survives any external stat reset).
    const base = getUnitDef(unit.defId).attackSpeed;
    unit.attackSpeed = isOverheated(unit) ? base / (1 + OVERHEAT_HASTE) : base;
    if (!unit.bossTier) return;
    const f = (unit.forge ??= { pools: [], next: FLOOR_FIRST });
    burnFloor(unit, ctx);
    if (owes(unit, "molten_floor")) f.next = 0;
    if (f.next > 0 && hardMove(unit)) f.next--;
    if (unit.bossMove || !ctx.enemies.some(up)) return;
    const from = at(unit.pos);
    const aim = { x: from.x, y: from.y + 1 };
    if (unit.bossTier === "elite" && unit.bossStacks === 0 && unit.hp <= unit.maxHp / 2) {
      unit.bossStacks = 1;
      unit.bossMove = { id: "meltdown", t: 0, ticks: MELT_TICKS, stopBefore: 0, from, aim, heat: HEAT.from };
    } else if (f.next === 0 && hardMove(unit)) {
      const { n, most } = FLOOR[unit.bossTier];
      f.next = FLOOR_EVERY;
      const foes = ctx.enemies.filter((e) => inReach(e)).sort((a, b) => (a.uid < b.uid ? -1 : 1));
      const marks = vents(foes, f.pools, Math.min(n, most - f.pools.length), f.pools.length).map((pos): MarkShape => ({ kind: "vent", pos, r: LAVA_R, at: VENTS_OPEN }));
      if (marks.length > 0) unit.bossMove = { id: "molten_floor", t: 0, ticks: FLOOR_TICKS, stopBefore: VENTS_OPEN, from, aim, marks };
    }
  },

  // Overheated basics ignite the target.
  onAfterAttack(unit, target, ctx) {
    if (!isOverheated(unit)) return;
    applyEffect(target, makeEffect("burn", { source: unit.uid, durationSec: 2, damagePerTick: grownHit(unit, 4), tickIntervalSec: 0.5 }));
    ctx.spawnVfx({ kind: "burn_burst", pos: at(target.pos), life: secToTicks(0.3), maxLife: secToTicks(0.3), color: "#f97316" });
  },

  modifyIncomingDamage: (unit, amount) => (unit.bossMove?.id === "cools_off" ? amount * COLD_TAKES : amount),

  // A burn is no blow: fire does not cool a furnace.
  onDamaged(unit, amount, _source, ctx) {
    const mv = unit.bossMove;
    if (mv?.id !== "meltdown" || mv.t < HEAT_RISES || amount <= 0 || ctx.dot) return;
    // One on the heels of another takes off less: a band of three can do it, and one with
    // a swarm of helpers does not do it in a second.
    const full = mv.t - (mv.hitAt ?? -99) >= HEAT.apart;
    mv.heat! -= full ? HEAT.hit : HEAT.hit * HEAT.close;
    if (full) mv.hitAt = mv.t;
  },

  fireAbility(ctx) {
    const { unit } = ctx;
    const mark = cone(unit, ctx);
    const { way } = mark.arc!;
    const aim = { x: unit.pos.x + Math.cos(way) * 100, y: unit.pos.y + Math.sin(way) * 100 * MARK_DEPTH };
    unit.bossMove = { id: "furnace_breath", t: 0, ticks: BREATH_TICKS, stopBefore: BREATH_BLOWS, from: at(unit.pos), aim, mark, struck: [] };
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "furnace_breath") stepBreath(unit, mv, ctx);
    else if (mv.id === "molten_floor") stepFloor(unit, mv, ctx);
    else if (mv.id === "meltdown") stepMelt(unit, mv, ctx);
    else if (mv.id === "boils_over") stepBlast(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t !== mv.ticks - 1) return;
    unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(2.5));
    if (unit.forge) unit.forge.next = Math.max(unit.forge.next, secToTicks(3));
  },
};
