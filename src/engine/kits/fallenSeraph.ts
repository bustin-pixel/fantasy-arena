// Seraphiel the Forsworn — the Fallen Cathedral boss, an angel in the ruin of his holy
// armour. Of the playable Seraph (kits/seraph) he keeps the bubbles of Sanctuary and
// the one Resurrection.
//   Prayer — every mode. He kneels, and a ring of gold round him fills. Full, it heals
//     him and his side; but whoever takes enough off him before that breaks it, and he
//     reels.
// His big moves (engine/BossMoves; the user picked them, 2026-12-27):
//   Judgement — every mode. A beam falls on one of them and follows it about; the
//     others get away from it. It stops, and a pillar of fire strikes the spot.
//   Choir — twice, on Normal once at half his life (`unit.bossPhase`). Two dead choristers climb out of
//     the floor (`choir_singer`, `Unit.growth`). While either sings, nothing hurts him.
//   Last Flight — Elite, once, at half his life (`unit.bossStacks`). Out of anybody's
//     reach he flies from wall to wall and pours fire down lanes that light up first;
//     then he crashes down in the middle and lies there dazed.
import type { BossMove, MarkShape, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { along, inMark, isAirborne, MARK_DEPTH, onAir } from "../BossMoves";
import { owes, whole } from "../BossStrength";
import { applyEffect, isSilenced, isStunned, makeEffect } from "../StatusEffectSystem";
import { fullest } from "./direAlpha";
import { FORSWORN_SANCTUARY, seraphTurn } from "./seraph";
import {
  ALOFT, BEAM_FALLS, BEAM_STOPS, CHOIR_CALLS, CHOIR_TICKS, CRASH_GLOWS, CRASH_R, CRASHES, FLIGHT_TICKS, flownAt, JUDGE_TICKS, LANE_BURNS, LANE_COUNT, LANE_FLOWN,
  LANE_GLOWS, LANE_R, OVER_MIDDLE, PILLAR_R, PILLAR_STRIKES, PRAYER_HEARD, PRAYER_KNEELS, PRAYER_TICKS, REEL_TICKS, SINGER_GONE, SINGS_AT, SONG_ENDS, WINGS_BEAT,
} from "./fallenSeraphBeats";

/** What the pillar does, in times his own blow. */
const PILLAR_BLOW = { normal: 4.6, hard: 3.6, elite: 3.6 };

/** His prayer: the part of its life it gives each of his side, the part of his own he
 *  has to lose for it to break, and how long until he prays again. */
const PRAYER = { heals: 0.15, breaks: 0.1, below: 0.85, first: secToTicks(7), every: secToTicks(14) };

/** The choir: at which part of his life he calls it, and the life of each singer (part
 *  of his). So many blows silence any of them, however weak the arm. */
const CHOIR = { at: { normal: [0.5], hard: [0.7, 0.3], elite: [0.7, 0.3] }, life: 0.1, blows: 10 };
/** Where they come up: straight beside him, or as near to that as there is room. */
const SINGERS_AT = [0, 180, 25, 155, 335, 205, 50, 130, 75, 105, 310, 230, 90, 285, 255];
const SINGER_FAR = 88;

/** What he pours down, and the crash, in times his own blow. */
const FLIGHT = { pours: 2.2, crash: 3, dazes: 0.6 };
export const MIDDLE: Vec2 = { x: FIELD_WIDTH / 2, y: 340 };
/** Where he can turn, round the edge of the room; no two turns near each other. */
const TURNS: readonly Vec2[] = [
  ...[180, 270, 360, 450, 540, 620].flatMap((y) => [{ x: 42, y }, { x: FIELD_WIDTH - 42, y }]),
  ...[140, 240, 340].flatMap((x) => [{ x, y: 160 }, { x, y: 640 }]),
];
const TURNS_APART = 95;
const LANE_LEAST = 250;

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit): boolean => e.state !== "dead";
const inReach = (e: Unit): boolean => up(e) && !isAirborne(e) && e.spreeTicks <= 0;
const hidden = (e: Unit): boolean => e.effects.some((f) => f.type === "stealth");

/** Does this one sing just now? (A stun or a silence shuts it up while it lasts.) */
export const singing = (u: Unit): boolean =>
  up(u) && u.growth?.kind === "singer" && u.growth.t >= SINGS_AT && u.growth.t < SONG_ENDS && !isStunned(u) && !isSilenced(u);
const choirOf = (unit: Unit, all: readonly Unit[]): Unit[] => all.filter((a) => a.growth?.kind === "singer" && a.growth.by === unit.uid && up(a));
const guarded = (unit: Unit, all: readonly Unit[]): boolean => choirOf(unit, all).some(singing);

/** Whom the beam falls on: whoever taunts him; else the one with the most of them round
 *  it, but not the same twice running, and a summoned one only for want of another. */
function judged(unit: Unit, ctx: KitCtx): Unit | null {
  const can = (e: Unit | undefined): e is Unit => !!e && inReach(e) && !hidden(e) && e.moveSpeed > 0;
  const by = unit.tauntedByUid ? ctx.unitsByUid.get(unit.tauntedByUid) : undefined;
  if (can(by)) return by;
  const all = ctx.enemies.filter(can);
  const fresh = all.filter((e) => e.uid !== unit.lastPrey);
  const band = fresh.filter((e) => !SUMMONED_UNIT_IDS.has(e.defId));
  const crowd = (e: Unit): number => all.filter((o) => inMark({ pos: e.pos, r: PILLAR_R + 20 }, o.pos)).length;
  let best: Unit | null = null;
  for (const e of band.length > 0 ? band : fresh.length > 0 ? fresh : all) {
    const more = best ? crowd(e) - crowd(best) : 1;
    if (more > 0 || (more === 0 && e.uid < best!.uid)) best = e;
  }
  return best;
}

function stepJudgement(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < BEAM_STOPS) {
    let prey = ctx.unitsByUid.get(mv.wants!);
    if (!prey || !up(prey)) prey = judged(unit, ctx) ?? undefined;
    if (prey) {
      mv.wants = prey.uid;
      mv.aim = at(prey.pos);
      mv.marks![0] = { ...mv.marks![0], pos: at(prey.pos), follows: prey.uid };
    }
  } else if (mv.t === BEAM_STOPS) {
    unit.lastPrey = mv.wants;
    mv.wants = undefined;
    mv.marks!.push({ kind: "pillar", pos: mv.marks![0].pos, r: PILLAR_R, since: mv.t, at: PILLAR_STRIKES });
  } else if (mv.t === PILLAR_STRIKES) {
    for (const e of ctx.enemies) {
      if (inReach(e) && inMark(mv.marks![1], e.pos)) ctx.dealDamage(e, Math.round(unit.damage * PILLAR_BLOW[unit.bossTier ?? "normal"]), unit);
    }
  }
}

/** The ring fills by itself. What they take off him, bubble and all, cracks it. */
function stepPrayer(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const left = unit.hp + unit.shieldHp;
  if (mv.t >= PRAYER_KNEELS && mv.t < PRAYER_HEARD && left < mv.life!) mv.cracks! += (mv.life! - left) / (whole(unit) * PRAYER.breaks);
  mv.life = left;
  if (mv.cracks! >= 1 && mv.t < PRAYER_HEARD) {
    unit.bossMove = { id: "prayer_breaks", t: 0, ticks: REEL_TICKS, stopBefore: 0, from: mv.from, aim: mv.aim };
    ctx.spawnFloatingText(unit, "Broken!", "crit");
  } else if (mv.t === PRAYER_HEARD) {
    for (const a of [unit, ...ctx.allies]) if (up(a) && !a.growth) ctx.heal(a, Math.round(whole(a) * PRAYER.heals));
  }
}

/** Two spots beside him, clear of him, of each other and of the walls. */
export function choirSpots(from: Vec2): Vec2[] {
  const out: Vec2[] = [];
  for (const deg of SINGERS_AT) {
    const a = (deg / 180) * Math.PI;
    const p = { x: from.x + Math.cos(a) * SINGER_FAR, y: from.y + 6 + Math.sin(a) * SINGER_FAR * MARK_DEPTH };
    if (p.x >= 36 && p.x <= FIELD_WIDTH - 36 && p.y >= 118 && p.y <= 670 && out.every((o) => dist(o, p) >= 66)) out.push(p);
    if (out.length === 2) break;
  }
  return out;
}

function stepChoir(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== CHOIR_CALLS) return;
  unit.bossPhase++;
  for (const p of mv.spots!) {
    ctx.spawnUnit("choir_singer", unit.team, p, (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * CHOIR.life));
      u.growth = { kind: "singer", by: unit.uid, t: 0 };
    });
  }
}

function stepFlight(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < WINGS_BEAT) return;
  const lanes = mv.marks!;
  const fly = (to: Vec2, from: number, until: number): void => {
    mv.from = at(unit.pos);
    mv.aim = at(to);
    mv.air = [from, until];
  };
  if (mv.t === WINGS_BEAT) {
    unit.bossStacks = 1;
    mv.untouchable = mv.away = true;
    mv.air = [mv.t, mv.t + 1];
    mv.aim = at(mv.from);
  }
  for (let i = 0; i < LANE_COUNT; i++) {
    if (mv.t === flownAt(i) - LANE_GLOWS) {
      // Each from where the last one ends, over as many of them as may be.
      const near = [...TURNS].sort((a, b) => dist(a, unit.pos) - dist(b, unit.pos) || a.y - b.y || a.x - b.x)[0];
      const from = lanes[i - 1]?.to ?? near;
      const fresh = TURNS.filter((p) => dist(p, from) >= LANE_LEAST && !lanes.some((m) => dist(m.to!, p) < TURNS_APART || dist(m.pos, p) < TURNS_APART));
      const to = fullest(fresh, () => from, LANE_R, ctx.enemies);
      lanes.push({ kind: "light", pos: at(from), to: at(to), r: LANE_R, since: mv.t, at: flownAt(i) + LANE_FLOWN + LANE_BURNS });
      if (i === 0) fly(from, mv.t, flownAt(0));
    }
    const k = mv.t - flownAt(i);
    if (k === 0) fly(lanes[i].to!, mv.t, mv.t + LANE_FLOWN);
    if (k < 0 || k >= LANE_FLOWN + LANE_BURNS) continue;
    for (const e of ctx.enemies) {
      const key = `${i}:${e.uid}`;
      if (!inReach(e) || mv.struck!.includes(key) || !inMark(lanes[i], e.pos) || along(lanes[i], e.pos) * LANE_FLOWN > k + 1) continue;
      mv.struck!.push(key);
      ctx.dealDamage(e, Math.round(unit.damage * FLIGHT.pours), unit);
    }
  }
  if (mv.t === CRASH_GLOWS) lanes.push({ kind: "crash", pos: at(MIDDLE), r: CRASH_R, since: mv.t, at: CRASHES });
  if (mv.t === flownAt(LANE_COUNT - 1) + LANE_FLOWN) fly(MIDDLE, mv.t, OVER_MIDDLE);
  if (mv.t < CRASHES) unit.pos = onAir(mv);
  else if (mv.t === CRASHES) {
    mv.untouchable = mv.away = false;
    unit.pos = at(MIDDLE);
    for (const e of ctx.enemies) {
      if (!inReach(e) || !inMark(lanes[LANE_COUNT], e.pos)) continue;
      ctx.dealDamage(e, Math.round(unit.damage * FLIGHT.crash), unit);
      if (up(e)) applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: FLIGHT.dazes }));
    }
  }
}

export const fallenSeraphKit: UnitKit = {
  roleClass: "support",

  onTick(unit, ctx) {
    const s = (unit.seraph ??= { pray: PRAYER.first, rest: 0, told: 0 });
    if (s.pray > 0) s.pray--;
    if (s.rest > 0) s.rest--;
    if (s.told > 0) s.told--;
    if (unit.bossMove || unit.castTicks > 0 || s.rest > 0 || !ctx.enemies.some(up) || choirOf(unit, ctx.allies).length > 0) return;
    const from = at(unit.pos);
    const aim = { x: from.x, y: from.y + 1 };
    const left = unit.hp / unit.maxHp;
    const sings = unit.bossTier ? CHOIR.at[unit.bossTier][unit.bossPhase] ?? 0 : 0;
    if (owes(unit, "prayer")) s.pray = 0;
    if (unit.bossTier === "elite" && unit.bossStacks === 0 && left <= 0.5) {
      unit.bossMove = { id: "last_flight", t: 0, ticks: FLIGHT_TICKS, stopBefore: WINGS_BEAT, from, aim, marks: [], struck: [] };
    } else if (left <= sings) {
      unit.bossMove = { id: "choir", t: 0, ticks: CHOIR_TICKS, stopBefore: CHOIR_CALLS, from, aim, spots: choirSpots(from) };
    } else if (s.pray === 0 && left < PRAYER.below) {
      s.pray = PRAYER.every;
      unit.bossMove = { id: "prayer", t: 0, ticks: PRAYER_TICKS, stopBefore: PRAYER_HEARD, from, aim, cracks: 0, life: unit.hp + unit.shieldHp };
    }
  },

  // The bubbles and the one Resurrection; the rest of his turn is anybody's.
  onActTick(unit, ctx) {
    const praying = unit.castTicks > 0;
    seraphTurn(unit, ctx, false, FORSWORN_SANCTUARY);
    return praying || unit.castTicks > 0;
  },

  fireAbility(ctx) {
    const { unit } = ctx;
    const prey = judged(unit, ctx);
    if (!prey) return false;
    const mark: MarkShape = { kind: "beam", pos: at(prey.pos), r: PILLAR_R, since: BEAM_FALLS, at: BEAM_STOPS, follows: prey.uid };
    unit.bossMove = { id: "judgement", t: 0, ticks: JUDGE_TICKS, stopBefore: PILLAR_STRIKES, from: at(unit.pos), aim: at(prey.pos), wants: prey.uid, marks: [mark] };
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "judgement") stepJudgement(unit, mv, ctx);
    else if (mv.id === "prayer") stepPrayer(unit, mv, ctx);
    else if (mv.id === "choir") stepChoir(unit, mv, ctx);
    else if (mv.id === "last_flight") stepFlight(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t !== mv.ticks - 1) return;
    unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(2.5));
    if (unit.seraph) {
      unit.seraph.rest = secToTicks(1.5);
      unit.seraph.pray = Math.max(unit.seraph.pray, secToTicks(2.5));
    }
  },

  // Out of reach in the air, and while they sing for him nothing gets through.
  onWouldTakeDamage(unit, _amount, _source, ctx) {
    if (unit.bossMove?.away) return true;
    if (!guarded(unit, ctx.allies)) return false;
    if (unit.seraph && unit.seraph.told === 0) {
      unit.seraph.told = secToTicks(1);
      ctx.spawnFloatingText(unit, "Guarded", "heal");
    }
    return true;
  },
};

/** One of the choir: it stands there and sings, until it is silenced or sung out. */
export const choirSingerKit: UnitKit = {
  modifyIncomingDamage: (unit, amount) => Math.max(amount, unit.maxHp / CHOIR.blows),

  onDeath(unit, ctx) {
    const his = ctx.unitsByUid.get(unit.growth?.by ?? "");
    if (his && up(his) && !choirOf(his, [...ctx.unitsByUid.values()]).some((u) => u !== unit)) ctx.spawnFloatingText(his, "Silenced!", "crit");
  },

  onTick(unit, ctx) {
    const g = unit.growth;
    if (!g) return;
    g.t++;
    const his = ctx.unitsByUid.get(g.by);
    if (!his || !up(his)) g.t = Math.max(g.t, SONG_ENDS);
    if (g.t >= SINGER_GONE) ctx.devour(unit);
  },
};
