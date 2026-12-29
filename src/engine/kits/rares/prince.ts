// The Fallen Prince, the rare of the rift: he waits on the way to his father. (The user picked all of
// it, 2026-12-29: docs/road-to-legendary-plan.md.) On his own:
//   Kneel! - all of them are stunned at a word; one tap each, and they are up again.
//   Father's Shadow - the King's shadow grows up at the end of the room and brings its sword down
//     on a wide strip of floor.
//   Duel - a ring of fire round him and one of them: nobody else reaches him (engine/Duel).
//     Three times he lunges, along a line that lights up first.
//   Burning Step - three quick dashes, each along a lit line; the floor burns behind him.
//   Torrent - he points his sword at one of them, and fire pours out of it, all the way to the wall.
// And with his demons (kits/princeCourt):
//   Blood Oath - the Blood Priestess comes, and as long as she lives he cannot die.
//   Sacrifice - he drives his sword into one of his own: he heals, and strikes harder for a while.
//   Crown a Champion - one of them wears a crown of fire: twice the size, twice as strong.
//   …and Shield Bearers, Blood Bats and the Court Jester.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { CalledIn } from "../../Arrivals";
import type { KitCtx, UnitKit } from "../UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_WIDTH } from "@/utils/constants";
import { dist } from "@/utils/math";
import { inMark, midOf, throwClear } from "../../BossMoves";
import { ringOn, sideOf, walledOff } from "../../Duel";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import { getKit } from "../UnitKit";
import {
  BATS_IN, BEARERS_IN, CALLS_AT, CALLS_TICKS, CROWN_LANDS, CROWN_TICKS, DUEL_ENDS, DUEL_R, DUEL_SHUTS, DUEL_TICKS, FLICKS, FLICK_TICKS, FURY_TICKS, JESTER_IN, KNEEL_SAYS, KNEEL_SEC,
  KNEEL_TICKS, LUNGES, LUNGE_LIT, LUNGE_R, OATH_SWORN, OATH_TICKS, PRIESTESS_IN, SACRIFICE_STABS, SACRIFICE_STANDS, SACRIFICE_TICKS, SHADOW_R, SHADOW_STRIKES, SHADOW_TICKS, SHADOW_TO, SHADOW_Y,
  STEPS_GO, STEPS_TICKS, STEP_FAR, STEP_R, STEP_TICKS, TORRENT_AIMS, TORRENT_POURS, TORRENT_R, TORRENT_RUNS, TORRENT_STOPS, TORRENT_TICKS,
} from "./princeBeats";
import { at, band, inReach, inRoom, middle, rareKit, reach, span, toWall, up, wayTo, type RareMove } from "./moves";

/** What each does, in times his own blow. */
export const BLOW = { shadow: 2.4, lunge: 1.8, step: 1.2, torrent: 1, pours: 0.4, burn: 0.11 };
/** So many of his own at once, on the floor or on their way. */
export const MOST_COURT = 8;
/** Parts of his life: what a stabbed one is worth to him. */
const SACRIFICE_HEALS = 0.05;
const FURY = 1.25;
/** Part of what is meant for him that each Shield Bearer beside him takes. */
const SOAKS = 0.25;
const SOAKS_WITHIN = 120;

type Called = "blood_priestess" | "shield_bearer" | "blood_bat" | "court_jester";
/** Whom he calls: from where, when, and how strong (parts of his life, and of his blow). */
export const COURT: Record<Called, { who: readonly CalledIn[]; in: readonly number[]; life: number; hits: number }> = {
  blood_priestess: { who: ["priestess"], in: [PRIESTESS_IN], life: 0.09, hits: 0.55 },
  shield_bearer: { who: ["bearer_1", "bearer_2"], in: [BEARERS_IN, BEARERS_IN], life: 0.09, hits: 0.65 },
  blood_bat: { who: ["bat_1", "bat_2", "bat_3", "bat_4"], in: BATS_IN, life: 0.02, hits: 0.25 },
  court_jester: { who: ["jester"], in: [JESTER_IN], life: 0.05, hits: 1.4 },
};
const courtOf = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.master === unit.uid && up(a));
/** (Counted while they are still on their way.) */
const onTheWay = (unit: Unit): number => unit.demon?.coming.length ?? 0;
const room = (unit: Unit, ctx: KitCtx, more: number): boolean => courtOf(unit, ctx).length + onTheWay(unit) + more <= MOST_COURT;
const has = (unit: Unit, ctx: KitCtx, id: Called): boolean => courtOf(unit, ctx).some((a) => a.defId === id);

function call(unit: Unit, ctx: KitCtx, id: Called, from?: (i: number) => Vec2): void {
  const c = COURT[id];
  c.who.forEach((who, i) => {
    ctx.callIn(id, who, c.in[i], (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(unit.maxHp * c.life));
      u.damage = Math.max(1, Math.round((unit.rare?.blow ?? unit.damage) * c.hits));
      u.damageTakenMult = unit.damageTakenMult;
      u.carryDamage = unit.carryDamage;
      u.master = unit.uid;
    }, from?.(i));
    (unit.demon ??= { turn: 0, coming: [] }).coming.push(c.in[i]);
  });
}

// --- on his own ----------------------------------------------------------------------------------

function kneel(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== KNEEL_SAYS) return;
  ctx.spawnFloatingText(unit, "Kneel!", "crit");
  for (const e of ctx.enemies) {
    if (!inReach(e) || e.growth || e.heldBy || e.moveSpeed <= 0) continue;
    applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: KNEEL_SEC, taps: true, once: true }));
  }
}

/** The strip with the most of them in it. */
function thickStrip(ctx: KitCtx): number | null {
  const foes = ctx.enemies.filter((e) => inReach(e) && !e.growth);
  let [best, most] = [null as number | null, 0];
  for (const e of [...foes].sort((a, b) => (a.uid < b.uid ? -1 : 1))) {
    const x = Math.max(SHADOW_R, Math.min(FIELD_WIDTH - SHADOW_R, e.pos.x));
    const n = foes.reduce((s, o) => s + (Math.abs(o.pos.x - x) <= SHADOW_R ? (SUMMONED_UNIT_IDS.has(o.defId) ? 0.4 : 1) : 0), 0);
    if (n > most) [best, most] = [x, n];
  }
  return best;
}
function shadow(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== SHADOW_STRIKES) return;
  for (const e of ctx.enemies) if (inReach(e) && !e.heldBy && inMark(mv.mark!, e.pos)) ctx.dealDamage(e, Math.round(unit.damage * BLOW.shadow), unit);
}

/** Whoever he fights already, if it can stand up to him; no healer, if there is anybody else. */
function rival(unit: Unit, ctx: KitCtx): Unit | undefined {
  const near = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.heldBy && !e.turned && e.moveSpeed > 0 && !SUMMONED_UNIT_IDS.has(e.defId) && span(unit.pos, e.pos) <= DUEL_R * 1.7);
  const fighters = near.filter((e) => getKit(e.defId)?.roleClass !== "support");
  const all = fighters.length > 0 ? fighters : near;
  return all.find((e) => e.uid === unit.targetUid) ?? all[0];
}
function endDuel(unit: Unit, ctx: KitCtx): void {
  for (const e of ctx.enemies) if (e.duels === unit.uid) e.duels = undefined;
}
function duel(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (!prey || !up(prey)) {
    endDuel(unit, ctx);
    mv.over = { t: mv.t, how: "fed" };
    mv.marks = [];
    mv.ticks = mv.t + 8;
    return;
  }
  const lunge = LUNGES.findIndex((n) => mv.t >= n && mv.t <= n + LUNGE_LIT);
  // (On his mark he looks where he is going to strike.)
  if (lunge < 0 || mv.t === LUNGES[lunge]) mv.aim = at(prey.pos);
  if (mv.t === DUEL_SHUTS) {
    const mid = middle([unit, prey]);
    const c = (mv.caught = { x: Math.max(DUEL_R + 6, Math.min(FIELD_WIDTH - DUEL_R - 6, mid.x)), y: Math.max(200, Math.min(600, mid.y)) });
    prey.duels = unit.uid;
    prey.chargeTicks = 0;
    prey.targetUid = unit.uid;
    unit.pos = at(sideOf(c, unit.pos, true));
    prey.pos = at(sideOf(c, prey.pos, true));
    unit.targetUid = prey.uid;
    for (const e of ctx.enemies) {
      if (e === prey) continue;
      if (e.targetUid === unit.uid) e.targetUid = null;
      if (inReach(e) && !e.heldBy && !e.growth && e.moveSpeed > 0 && inMark({ pos: c, r: DUEL_R }, e.pos, 12)) throwClear(e, c, DUEL_R + 34, 10);
    }
    ctx.spawnFloatingText(prey, "Duel!", "crit");
  }
  if (lunge >= 0 && mv.t === LUNGES[lunge]) {
    const c = mv.caught!;
    const way = wayTo(unit.pos, prey.pos);
    // Right through, to the flames on the other side.
    let far = 20;
    while (far < DUEL_R * 2 && span(c, reach(unit.pos, way, far)) < DUEL_R - 6) far += 4;
    mv.marks = [{ kind: "lunge", pos: at(unit.pos), to: reach(unit.pos, way, far), r: LUNGE_R, since: mv.t, at: mv.t + LUNGE_LIT }];
    mv.hop = lunge;
  }
  if (lunge >= 0 && mv.t === LUNGES[lunge] + LUNGE_LIT) {
    if (inReach(prey) && inMark(mv.marks![0], prey.pos)) {
      mv.struck!.push(prey.uid);
      ctx.dealDamage(prey, Math.round(unit.damage * BLOW.lunge), unit);
    }
  }
  if (mv.t === DUEL_ENDS) {
    endDuel(unit, ctx);
    mv.marks = [];
  }
}

/** Through one of them and on, to where he can stand. */
function nextStep(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const from = at(unit.pos);
  const foes = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.growth);
  // Not the same one three times over, if there are others.
  const prey = foes.find((e) => !mv.struck!.includes(e.uid)) ?? foes[0];
  const way = prey ? wayTo(from, prey.pos) : wayTo(from, { x: FIELD_WIDTH / 2, y: 360 });
  let to = toWall(from, way, STEP_FAR);
  // (With the wall just behind it: along the wall, not into it.)
  if (span(from, to) < 90) to = toWall(from, wayTo(from, { x: FIELD_WIDTH / 2, y: 380 }), STEP_FAR);
  if (prey) mv.wants = prey.uid;
  const i = (mv.hop = (mv.hop ?? -1) + 1);
  const goal = inRoom(to, 34);
  mv.marks = [...(mv.marks ?? []), { kind: "dash", pos: from, to: goal, r: STEP_R, since: mv.t, at: STEPS_GO[i] }];
  mv.from = from;
  mv.aim = goal;
}
function step(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const goes = STEPS_GO.findIndex((n) => mv.t >= n && mv.t < n + STEP_TICKS);
  if (goes >= 0) {
    const m = mv.marks![goes];
    if (mv.t === STEPS_GO[goes]) mv.struck = [];
    const k = (mv.t + 1 - STEPS_GO[goes]) / STEP_TICKS;
    const was = at(unit.pos);
    unit.pos = { x: m.pos.x + (m.to!.x - m.pos.x) * k, y: m.pos.y + (m.to!.y - m.pos.y) * k };
    for (const e of ctx.enemies) {
      if (!inReach(e) || e.heldBy || mv.struck!.includes(e.uid) || !inMark({ pos: was, to: unit.pos, r: STEP_R }, e.pos)) continue;
      mv.struck!.push(e.uid);
      ctx.dealDamage(e, Math.round(unit.damage * BLOW.step), unit);
    }
    // Three fires behind him, each time.
    if (k === 0.2 || k === 0.6 || k === 1) ctx.lightFire?.(midOf({ pos: m.pos, to: m.to, r: 0 }, was));
  }
  // The next line begins where this one ends.
  if (mv.t === 0 || mv.t === STEPS_GO[0] + STEP_TICKS || mv.t === STEPS_GO[1] + STEP_TICKS) nextStep(unit, mv, ctx);
}

function torrent(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (mv.t <= TORRENT_AIMS && prey && up(prey)) {
    const to = toWall(unit.pos, wayTo(unit.pos, prey.pos));
    mv.aim = to;
    for (const m of mv.marks!) [m.pos, m.to] = [at(unit.pos), to];
  }
  if (mv.t < TORRENT_POURS || mv.t >= TORRENT_STOPS) return;
  const lane = mv.marks![1];
  const front = (mv.t - TORRENT_POURS + 1) * TORRENT_RUNS;
  for (const e of ctx.enemies) {
    if (!inReach(e) || e.heldBy || !inMark(lane, e.pos) || span(unit.pos, e.pos) > front) continue;
    const first = !mv.struck!.includes(e.uid);
    if (first) mv.struck!.push(e.uid);
    else if ((mv.t - TORRENT_POURS) % 8 !== 0) continue;
    ctx.dealDamage(e, Math.round(unit.damage * (first ? BLOW.torrent : BLOW.pours)), unit);
    if (up(e)) applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 4, damagePerTick: Math.max(1, Math.round(unit.damage * BLOW.burn)), tickIntervalSec: 0.5 }));
  }
}
/** Down the longest line of them. */
function inLine(unit: Unit, ctx: KitCtx): Unit | undefined {
  const foes = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.heldBy && !e.growth && span(unit.pos, e.pos) > 40);
  const n = (e: Unit): number => foes.filter((o) => inMark({ pos: unit.pos, to: toWall(unit.pos, wayTo(unit.pos, e.pos)), r: TORRENT_R }, o.pos)).length;
  return [...foes].sort((a, b) => n(b) - n(a) || dist(unit.pos, b.pos) - dist(unit.pos, a.pos) || (a.uid < b.uid ? -1 : 1))[0];
}

// --- with his demons -----------------------------------------------------------------------------

/** Whom he can stab: the most hurt of them, near enough to stride to; his champion only if there is nobody else. */
const victim = (unit: Unit, ctx: KitCtx): Unit | undefined =>
  courtOf(unit, ctx)
    .filter((a) => (a.defId === "shield_bearer" || a.defId === "court_jester") && !a.bossMove && dist(a.pos, unit.pos) < 300)
    .sort((a, b) => Number(!!a.crowned) - Number(!!b.crowned) || a.hp / a.maxHp - b.hp / b.maxHp || (a.uid < b.uid ? -1 : 1))[0];
function sacrifice(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (!prey || mv.t > SACRIFICE_STABS) return;
  mv.from = at(unit.pos);
  mv.aim = { x: prey.pos.x, y: prey.pos.y + 0.01 };
  // To where it is one step in front of him.
  if (mv.t < SACRIFICE_STANDS) {
    const far = dist(unit.pos, prey.pos);
    const go = Math.min(17, Math.max(0, far - 34 * (prey.bulk ?? 1)));
    if (go > 0) unit.pos = { x: unit.pos.x + ((prey.pos.x - unit.pos.x) / far) * go, y: unit.pos.y + ((prey.pos.y - unit.pos.y) / far) * go };
    return;
  }
  if (mv.t < SACRIFICE_STABS) return;
  prey.heldBy = undefined;
  prey.shieldHp = 0;
  ctx.dealDamage(prey, prey.maxHp * 20, prey);
  ctx.heal(unit, Math.round(unit.maxHp * SACRIFICE_HEALS));
  unit.rare!.fury = FURY_TICKS;
  ctx.spawnFloatingText(unit, "Sacrifice!", "crit");
}

const heir = (unit: Unit, ctx: KitCtx): Unit | undefined => {
  const rank = { shield_bearer: 0, court_jester: 1, blood_bat: 2 } as Record<string, number>;
  return courtOf(unit, ctx)
    .filter((a) => a.defId in rank)
    .sort((a, b) => rank[a.defId] - rank[b.defId] || b.hp - a.hp || (a.uid < b.uid ? -1 : 1))[0];
};
function crown(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const one = ctx.unitsByUid.get(mv.wants!);
  if (one && up(one) && mv.t <= CROWN_LANDS) mv.aim = at(one.pos);
  if (mv.t !== CROWN_LANDS || !one || !up(one)) return;
  one.crowned = true;
  one.bulk = 2;
  one.hp += one.maxHp;
  one.maxHp *= 2;
  one.damage *= 2;
  ctx.spawnFloatingText(one, "Champion!", "crit");
}

const calls = (id: "calls_shields" | "calls_jester", who: Called, every: number, from?: (unit: Unit, i: number) => Vec2): RareMove => ({
  id, every,
  start: (unit, ctx) => (has(unit, ctx, who) || !room(unit, ctx, COURT[who].who.length) ? null : { ticks: CALLS_TICKS, stopBefore: CALLS_AT, aim: { x: unit.pos.x, y: unit.pos.y + 60 } }),
  step: (unit, mv, ctx) => {
    if (mv.t === CALLS_AT) call(unit, ctx, who, from && ((i) => from(unit, i)));
  },
});

const base: UnitKit = { roleClass: "melee" };
const more: UnitKit = {
  onTick(unit, ctx) {
    const d = (unit.demon ??= { turn: 0, coming: [] });
    d.coming = d.coming.map((n) => n - 1).filter((n) => n > 0);
    const { rare } = unit;
    if (rare!.fury) rare!.fury--;
    unit.damage = Math.round(rare!.blow * (rare!.fury ? FURY : 1));
  },
  // Behind his fire nobody gets at him but the one.
  onWouldTakeDamage: (unit, _amount, source) => walledOff(unit, source),
  // The shields beside him take their part.
  modifyIncomingDamage(unit, amount, source, ctx) {
    if (source === unit || ringOn(unit.bossMove)) return amount;
    let left = amount;
    for (const a of courtOf(unit, ctx)) {
      if (a.defId !== "shield_bearer" || a.heldBy || dist(a.pos, unit.pos) > SOAKS_WITHIN) continue;
      left -= amount * SOAKS;
      ctx.dealDamage(a, amount * SOAKS, source);
    }
    return left;
  },
  // As long as she lives he does not die.
  onWouldDie(unit, _source, ctx) {
    if (!has(unit, ctx, "blood_priestess")) return false;
    unit.hp = 1;
    if ((unit.demon!.last ?? "") !== "sworn") {
      unit.demon!.last = "sworn";
      ctx.spawnFloatingText(unit, "Blood Oath!", "crit");
    }
    return true;
  },
  onDeath(unit, ctx) {
    endDuel(unit, ctx);
  },
};

/** He swears it twice: when it begins to go against him, and when he is nearly done for. */
const SWEARS_AT = [0.8, 0.27];

export const demonPrinceKit = rareKit(base, [
  { id: "blood_oath", every: 8, urgent: true, start: (unit, ctx, rare) => {
    if (has(unit, ctx, "blood_priestess") || unit.hp > unit.maxHp * (SWEARS_AT[rare.used.blood_oath ?? 0] ?? -1)) return null;
    return { ticks: OATH_TICKS, stopBefore: OATH_SWORN, aim: { x: unit.pos.x, y: unit.pos.y + 60 } };
  }, step: (unit, mv, ctx) => {
    if (mv.t !== OATH_SWORN) return;
    // At the side of the room he is not on: easy to see, and to get at.
    call(unit, ctx, "blood_priestess", () => ({ x: unit.pos.x < FIELD_WIDTH / 2 ? FIELD_WIDTH - 84 : 84, y: 226 }));
    unit.demon!.last = undefined;
  } },
  { id: "kneel", every: 17, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies).filter(inReach);
    return foes.length > 0 ? { ticks: KNEEL_TICKS, stopBefore: KNEEL_SAYS, aim: middle(foes) } : null;
  }, step: kneel },
  { id: "torrent", every: 11, start: (unit, ctx) => {
    const prey = inLine(unit, ctx);
    if (!prey) return null;
    const lane = { kind: "torrent" as const, pos: at(unit.pos), to: toWall(unit.pos, wayTo(unit.pos, prey.pos)), r: TORRENT_R };
    return { ticks: TORRENT_TICKS, stopBefore: TORRENT_POURS, aim: at(prey.pos), wants: prey.uid, struck: [], marks: [{ ...lane, at: TORRENT_POURS }, { ...lane, since: TORRENT_POURS, at: TORRENT_STOPS, now: true }] };
  }, step: torrent },
  // Side by side, a step before him.
  calls("calls_shields", "shield_bearer", 18, (unit, i) => {
    const x = Math.max(70, Math.min(FIELD_WIDTH - 70, unit.pos.x));
    return { x: x + (i ? 34 : -34), y: Math.min(590, unit.pos.y + 58) };
  }),
  { id: "crown_champion", every: 20, start: (unit, ctx) => {
    if (courtOf(unit, ctx).some((a) => a.crowned)) return null;
    const one = heir(unit, ctx);
    return one ? { ticks: CROWN_TICKS, stopBefore: CROWN_LANDS, aim: at(one.pos), wants: one.uid } : null;
  }, step: crown },
  { id: "sacrifice", every: 19, start: (unit, ctx) => {
    if (unit.hp > unit.maxHp * 0.9 && !unit.marks?.length) return null;
    const prey = victim(unit, ctx);
    if (!prey) return null;
    prey.heldBy = unit.uid;
    return { ticks: SACRIFICE_TICKS, stopBefore: SACRIFICE_STABS, aim: at(prey.pos), preyUid: prey.uid };
  }, step: sacrifice },
  { id: "burning_step", every: 13, start: (unit, ctx) => {
    if (!band(unit, ctx.enemies).some(inReach)) return null;
    return { ticks: STEPS_TICKS, stopBefore: STEPS_GO[0], aim: at(unit.pos), struck: [], marks: [] };
  }, step },
  { id: "calls_bats", every: 15, start: (unit, ctx) => {
    if (has(unit, ctx, "blood_bat") || !room(unit, ctx, 4)) return null;
    const foes = band(unit, ctx.enemies);
    return foes.length > 0 ? { ticks: FLICK_TICKS, stopBefore: FLICKS, aim: middle(foes) } : null;
  }, step: (unit, mv, ctx) => {
    if (mv.t !== FLICKS) return;
    const way = wayTo(unit.pos, mv.aim);
    call(unit, ctx, "blood_bat", (i) => inRoom(reach(unit.pos, way + (i - 1.5) * 0.45, 74 + (i % 2) * 16), 30));
  } },
  { id: "fathers_shadow", every: 13, start: (_unit, ctx) => {
    const x = thickStrip(ctx);
    if (x === null) return null;
    const mark = { kind: "shadow" as const, pos: { x, y: SHADOW_Y }, to: { x, y: SHADOW_TO }, r: SHADOW_R, at: SHADOW_STRIKES };
    return { ticks: SHADOW_TICKS, stopBefore: SHADOW_STRIKES, aim: { x, y: 420 }, mark };
  }, step: shadow },
  { id: "duel", every: 21, start: (unit, ctx) => {
    // (Two at least: one alone has him to itself as it is.)
    const prey = band(unit, ctx.enemies).length > 1 ? rival(unit, ctx) : undefined;
    return prey ? { ticks: DUEL_TICKS, stopBefore: DUEL_SHUTS, aim: at(prey.pos), wants: prey.uid, struck: [] } : null;
  }, step: duel },
  calls("calls_jester", "court_jester", 20),
], more);
