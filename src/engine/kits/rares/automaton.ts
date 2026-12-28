// The Ancient Automaton, as the rare of the Deep Forge: its turrets and the wards they
// feed as before.
//   Sweeping Beam — its eye charges, then the beam swings slowly across the room.
//   Overclock — it spins and tears through the room three times; then it has run hot and
//     stands there steaming, and every blow goes deeper.
//   Rocket Fist — at whoever stands farthest off; it knocks down all in its way, and flies back.
import type { BossMove, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { getUnitDef } from "@/data/units";
import { dir, dist } from "@/utils/math";
import { ancientAutomatonKit } from "../ancientAutomaton";
import { along, inMark, MARK_DEPTH, onAir, throwClear } from "../../BossMoves";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import { BEAM_AHEAD, BEAM_FIRES, BEAM_LONG, BEAM_SWEEPS, BEAM_TICKS, BEAM_TURN, FIST_BACK, FIST_FIRES, FIST_OUT, FIST_R, FIST_TICKS, HOT_TICKS, SPIN_LIT, SPIN_R, SPIN_RUNS, SPINS, STEAM_TICKS } from "./beats";
import { at, band, blow, inReach, inRoom, middle, nearest, rareKit, span, toWall, up, wayTo, type Begins, type Power } from "./moves";

const BEAM: Power = [1.15, 1.45, 1.65];
const BEAM_HALF = 13;
const SPIN: Power = [0.9, 1.2, 1.35];
const FIST: Power = [1.35, 1.75, 2];
const FIST_DAZES = 2.4;
const HOT_TAKES = 1.5;

const turnOf = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));

/** Which way the beam points at tick `t` of the move. (`gain`: which way round it goes.) */
export const beamWay = (mv: BossMove, t = mv.t): number => mv.heat! + mv.gain! * BEAM_TURN * Math.max(0, Math.min(1, (t - BEAM_FIRES) / BEAM_SWEEPS));

function beam(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const way = beamWay(mv);
  const m = mv.mark!;
  m.arc = { way: way + mv.gain! * BEAM_AHEAD * 0.86, half: BEAM_AHEAD };
  mv.aim = { x: unit.pos.x + Math.cos(way) * 100, y: unit.pos.y + Math.sin(way) * 100 * MARK_DEPTH };
  if (mv.t < BEAM_FIRES || mv.t > BEAM_FIRES + BEAM_SWEEPS) return;
  const was = beamWay(mv, mv.t - 1);
  for (const e of ctx.enemies) {
    if (!inReach(e) || mv.struck?.includes(e.uid)) continue;
    const far = Math.max(1, span(unit.pos, e.pos));
    const to = wayTo(unit.pos, e.pos);
    // As wide as it is, wherever they stand; and nobody slips through between two ticks.
    const wide = Math.asin(Math.min(1, (BEAM_HALF + e.radius * 0.4) / far));
    const [a, b] = [turnOf(to - was) * mv.gain!, turnOf(to - way) * mv.gain!];
    if (far > BEAM_LONG || a < -wide || b > wide || Math.abs(b) > 1.6) continue;
    (mv.struck ??= []).push(e.uid);
    ctx.dealDamage(e, blow(unit, BEAM), unit);
    if (up(e)) applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 2, damagePerTick: Math.max(1, Math.round(unit.damage * 0.1)), tickIntervalSec: 0.5 }));
  }
}

/** One run through them: at whoever is next, and on past him. */
function spin(unit: Unit, ctx: KitCtx, hop: number, last?: string): Begins | null {
  const foes = nearest(unit, ctx.enemies);
  const to = foes.find((e) => e.uid !== last && dist(unit.pos, e.pos) > 40) ?? foes[0];
  if (!to) return null;
  const v = dir(unit.pos, to.pos);
  const far = Math.min(290, dist(unit.pos, to.pos) + 78);
  const aim = inRoom({ x: unit.pos.x + v.x * far, y: unit.pos.y + v.y * far }, 42);
  const goes = (hop === 0 ? STEAM_TICKS : 0) + SPIN_LIT;
  return { ticks: goes + SPIN_RUNS + 1, stopBefore: hop === 0 ? STEAM_TICKS : 0, aim, hop, wants: to.uid, struck: [], air: [goes, goes + SPIN_RUNS], mark: { kind: "spin", pos: at(unit.pos), to: aim, r: SPIN_R, since: goes - SPIN_LIT, at: goes } };
}
function overclock(unit: Unit, mv: BossMove, ctx: KitCtx, rare: NonNullable<Unit["rare"]>): void {
  const [goes, there] = mv.air!;
  if (mv.t >= goes && mv.t < there) {
    unit.pos = onAir(mv);
    for (const e of ctx.enemies) {
      if (!inReach(e) || mv.struck!.includes(e.uid) || !inMark({ pos: unit.pos, r: SPIN_R + 4 }, e.pos)) continue;
      mv.struck!.push(e.uid);
      ctx.dealDamage(e, blow(unit, SPIN), unit);
      if (up(e) && !e.heldBy && !getUnitDef(e.defId).immovable) throwClear(e, unit.pos, 92);
    }
  }
  if (mv.t !== mv.ticks - 1) return;
  const again = mv.hop! < SPINS - 1 ? spin(unit, ctx, mv.hop! + 1, mv.wants) : null;
  if (again) unit.bossMove = { id: "overclock", t: 0, from: at(unit.pos), ...again };
  else {
    rare.hot = HOT_TICKS;
    ctx.spawnFloatingText(unit, "Overheated!", "heal");
    unit.bossMove = { id: "overheats", t: 0, ticks: HOT_TICKS, stopBefore: 0, from: at(unit.pos), aim: { x: unit.pos.x, y: unit.pos.y + 1 } };
  }
}

/** How far out the fist is, 0 (on his arm) to 1. */
export const fistAt = (t: number): number =>
  t < FIST_FIRES ? 0 : t <= FIST_FIRES + FIST_OUT ? (t - FIST_FIRES) / FIST_OUT : Math.max(0, 1 - (t - FIST_FIRES - FIST_OUT) / FIST_BACK);

function fist(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t <= FIST_FIRES || mv.t > FIST_FIRES + FIST_OUT) return;
  const m = mv.mark!;
  for (const e of ctx.enemies) {
    if (!inReach(e) || mv.struck?.includes(e.uid) || !inMark(m, e.pos) || along(m, e.pos) > fistAt(mv.t) + 0.02) continue;
    (mv.struck ??= []).push(e.uid);
    ctx.dealDamage(e, blow(unit, FIST), unit);
    if (!up(e)) continue;
    applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: FIST_DAZES, taps: true }));
    if (!e.heldBy && !getUnitDef(e.defId).immovable) throwClear(e, unit.pos, dist(unit.pos, e.pos) + 44);
  }
}

export const rareAutomatonKit = rareKit(
  ancientAutomatonKit,
  [
    { id: "rocket_fist", every: 9, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies);
      const to = foes[foes.length - 1];
      if (!to || dist(unit.pos, to.pos) < 70) return null;
      const aim = toWall(unit.pos, wayTo(unit.pos, to.pos), span(unit.pos, to.pos) + 46);
      return { ticks: FIST_TICKS, stopBefore: FIST_FIRES, aim, wants: to.uid, mark: { kind: "fist", pos: at(unit.pos), to: aim, r: FIST_R, at: FIST_FIRES } };
    }, step: fist },
    { id: "sweeping_beam", every: 12, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies);
      if (foes.length === 0) return null;
      const round = ctx.rng.next() < 0.5 ? 1 : -1;
      // From beside them, across them, and out the other side.
      const heat = wayTo(unit.pos, middle(foes)) - round * BEAM_TURN * 0.55;
      const mark = { kind: "sweep" as const, pos: at(unit.pos), r: BEAM_LONG, arc: { way: heat, half: BEAM_AHEAD }, sweeps: round as 1 | -1, at: BEAM_FIRES + BEAM_SWEEPS };
      return { ticks: BEAM_TICKS, stopBefore: BEAM_FIRES, aim: middle(foes), heat, gain: round, mark };
    }, step: beam },
    { id: "overclock", every: 16, start: (unit, ctx) => spin(unit, ctx, 0), step: overclock },
  ],
  {
    onTick(unit) {
      if (unit.rare!.hot) unit.rare!.hot--;
    },
    modifyIncomingDamage: (unit, amount) => (unit.rare!.hot ? amount * HOT_TAKES : amount),
  },
  { overheats: () => {} }
);
