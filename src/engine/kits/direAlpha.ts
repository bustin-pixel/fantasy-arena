// Dire Alpha — the Wilds boss. A pack leader whose fight escalates in stages
// rather than the old borrowed Berserker rage:
//   Call of the Wild — at 66% and 33% HP it throws back its head and howls: two
//     dire wolves lope in, the whole pack surges forward (haste), and the players
//     recoil in fear for 1s (onDamaged, HP-threshold gated via bossPhase).
//   Savage Bite — every third strike tears a bleeding wound (a poison DoT) into
//     its target (onAfterAttack, keyed on the engine-bumped attackCount).
// His big moves (engine/BossMoves; the user picked them, 2026-12-26):
//   In His Jaws — every mode. He crouches and stares at the weakest of them, rushes
//     it, picks it up and shakes it, until he is hurt enough or it is tapped loose.
//   Into the Dark — every mode, once, at half his life. The dark creeps in from
//     the side walls; he slips into it, two wolves come out of it, and he charges
//     across the room from the one side and then the other, down a marked lane.
//   Too Fast to See — Elite, once, at a third. His way into the room as an attack:
//     from wall to wall, untouchable, along lines that light up just before him.
// `bossStacks` counts the moves he does only once.
import type { BossMove, MarkShape, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { along, inMark, leapTo, midOf, onAir, pushBack, throwClear } from "../BossMoves";
import { whole } from "../BossStrength";
import { applyEffect, makeEffect, unmoved } from "../StatusEffectSystem";
import { DARK_BACK, DARK_GOES, DARK_GONE, DARK_WOLVES, FAST_GOES, FAST_HALTS, FAST_LIT, FAST_PASSES, FAST_RUN, FAST_SKIDS, JAWS_SPRINGS, LANE_LIT, LANE_RUN, LANES, passAt, SHAKE_EVERY } from "./direAlphaBeats";
import { grownHit } from "../Growth";

const HOWL_FEAR_RADIUS = 220;
// A brief recoil, not a lock — a full 1s fear per howl chain-stunned the player
// out of ever damaging the boss (swept 0%). 0.5s reads as a flinch.
const HOWL_FEAR_SEC = 0.5;
const PACK_HASTE = 0.3; // +30% move speed for the surging pack
const PACK_HASTE_SEC = 4;
const BLEED_EVERY = 3; // every Nth melee strike bleeds

/** The bite that catches, each shake (in times his own blow), the part of his life
 *  he has to lose before he lets go, and how long he shakes it at most, if nobody taps
 *  it loose. */
const JAWS = {
  normal: { bite: 0.6, shake: 0.2, drop: 0.07, most: secToTicks(6) },
  hard: { bite: 0.8, shake: 0.4, drop: 0.08, most: secToTicks(7) },
  elite: { bite: 0.9, shake: 0.4, drop: 0.09, most: secToTicks(8) },
};
/** How far before him whoever is in his mouth is. */
const MOUTH = 48;
const RUSH_PER_TICK = 34;
const FLUNG_TO = 170;
const TORN_TO = 96;
const AFTER = 10;

const DARK = { normal: { bite: 1.5, r: 42 }, hard: { bite: 1.7, r: 44 }, elite: { bite: 1.9, r: 48 } };
const DARK_TICKS = DARK_BACK + AFTER;
const HURLED_TO = 110;

const FAST = { bite: 4, r: 38 };
const FAST_TICKS = FAST_HALTS + secToTicks(0.9);
/** Where he can turn, along either wall, and how far from where he last did there:
 *  every pass goes over other floor. */
const TURNS_AT = [150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 650];
const TURNS_APART = 100;

/** How near the side walls he goes. */
const EDGE = 34;
const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const wall = (side: -1 | 1): number => (side < 0 ? EDGE : FIELD_WIDTH - EDGE);
const nearer = (p: Vec2): -1 | 1 => (p.x < FIELD_WIDTH / 2 ? -1 : 1);

/** Can he get his teeth into this one? */
export const catchable = (e: Unit | undefined): e is Unit =>
  !!e && e.state !== "dead" && e.spreeTicks <= 0 && !e.thrown && !unmoved(e) && !e.effects.some((f) => f.type === "stealth");

/** Whom he goes for: whoever taunts him; else the one with the least life left, but
 *  not the same twice running, and a summoned one only for want of another. */
function weakest(unit: Unit, ctx: KitCtx): Unit | null {
  const by = unit.tauntedByUid ? ctx.unitsByUid.get(unit.tauntedByUid) : undefined;
  if (catchable(by)) return by;
  const all = ctx.enemies.filter(catchable);
  const fresh = all.filter((e) => e.uid !== unit.lastPrey);
  const band = fresh.filter((e) => !SUMMONED_UNIT_IDS.has(e.defId));
  let best: Unit | null = null;
  for (const e of band.length > 0 ? band : fresh.length > 0 ? fresh : all) {
    if (!best || e.hp < best.hp || (e.hp === best.hp && e.uid < best.uid)) best = e;
  }
  return best;
}

function crouch(ctx: KitCtx): boolean {
  const { unit } = ctx;
  const prey = weakest(unit, ctx);
  if (!prey) return false;
  unit.bossMove = { id: "in_his_jaws", t: 0, ticks: JAWS_SPRINGS + 200, stopBefore: JAWS_SPRINGS, from: at(unit.pos), aim: at(prey.pos), wants: prey.uid };
  return true;
}

function letGo(mv: BossMove, prey: Unit | undefined, how: NonNullable<BossMove["over"]>["how"]): void {
  if (prey) prey.heldBy = undefined;
  mv.preyUid = undefined;
  mv.over = { t: mv.t, how };
  mv.ticks = mv.t + AFTER;
}

function stepJaws(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  if (mv.t <= JAWS_SPRINGS) {
    let prey = ctx.unitsByUid.get(mv.wants!);
    if (!catchable(prey)) prey = weakest(unit, ctx) ?? undefined;
    if (!prey) {
      mv.wants = undefined;
      letGo(mv, undefined, "missed");
      return;
    }
    mv.wants = prey.uid;
    mv.aim = at(prey.pos);
    if (mv.t < JAWS_SPRINGS) return;
    // Off he goes, to where it is within reach of his teeth.
    const v = dir(mv.from, mv.aim);
    const far = Math.max(1, dist(mv.from, mv.aim) - MOUTH);
    mv.aim = { x: mv.from.x + v.x * far, y: mv.from.y + v.y * far };
    mv.air = [mv.t, mv.t + clamp(Math.ceil(far / RUSH_PER_TICK), 4, 12)];
  }
  const { bite, shake, drop, most } = JAWS[unit.bossTier ?? "normal"];
  if (mv.t < mv.air![1]) {
    unit.pos = onAir(mv);
    if (mv.t < mv.air![1] - 1) return;
    const prey = ctx.unitsByUid.get(mv.wants!);
    mv.wants = undefined;
    if (!catchable(prey) || dist(unit.pos, prey.pos) > MOUTH + 44) {
      letGo(mv, undefined, "missed");
      return;
    }
    unit.lastPrey = prey.uid;
    ctx.dealDamage(prey, Math.round(unit.damage * bite), unit);
    if (!catchable(prey) || prey.hp <= 0) {
      letGo(mv, undefined, "fed");
      return;
    }
    mv.preyUid = prey.uid;
    mv.caught = at(prey.pos);
    mv.caughtAt = mv.t;
    mv.life = unit.hp;
    prey.heldBy = unit.uid;
    prey.chargeTicks = 0;
    prey.castTicks = prey.castTicksMax = 0;
    prey.castTargetUid = null;
    return;
  }
  const prey = ctx.unitsByUid.get(mv.preyUid!);
  const held = mv.t - mv.caughtAt!;
  if (!catchable(prey)) {
    letGo(mv, prey, "fed");
    return;
  }
  const v = dir(mv.from, mv.aim);
  prey.pos = { x: unit.pos.x + v.x * MOUTH, y: unit.pos.y + v.y * MOUTH };
  if (mv.life! - unit.hp >= whole(unit) * drop) {
    ctx.spawnFloatingText(prey, "Let go!", "crit");
    letGo(mv, prey, "hurt");
    return;
  }
  if (held % SHAKE_EVERY === 0) {
    ctx.dealDamage(prey, Math.round(unit.damage * shake), unit);
    if (prey.hp <= 0) {
      letGo(mv, prey, "fed");
      return;
    }
  }
  if (held >= most) {
    throwClear(prey, unit.pos, FLUNG_TO);
    letGo(mv, prey, "flung");
  }
}

/** Everybody on this stretch of the lane he is on, `k` ticks into a run of `run`. */
function rake(unit: Unit, lane: MarkShape, k: number, run: number, bite: number, ctx: KitCtx, hit?: (e: Unit) => void): void {
  for (const e of ctx.enemies) {
    if (e.state === "dead" || e.spreeTicks > 0 || e.thrown?.leap || !inMark(lane, e.pos)) continue;
    if (Math.min(run - 1, Math.floor(along(lane, e.pos) * run)) !== k) continue;
    ctx.dealDamage(e, Math.round(unit.damage * bite), unit);
    if (e.hp > 0) hit?.(e);
  }
}

/** Of these lanes the one that would catch the most of them; of two as good, the one
 *  that passes nearer to somebody; ties to the first. */
export function fullest(lanes: readonly Vec2[], from: (to: Vec2) => Vec2, r: number, foes: readonly Unit[]): Vec2 {
  let best = lanes[0];
  let most = -Infinity;
  for (const to of lanes) {
    const lane = { pos: from(to), to, r };
    const up = foes.filter((e) => e.state !== "dead");
    const misses = up.map((e) => dist(e.pos, midOf(lane, e.pos)));
    const worth = up.filter((e) => inMark(lane, e.pos)).length * 1000 - Math.min(999, ...misses);
    if (worth > most) {
      most = worth;
      best = to;
    }
  }
  return best;
}

function stepDark(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const { bite, r } = DARK[unit.bossTier!];
  if (mv.t < DARK_GOES) return;
  if (mv.t === DARK_GOES) {
    unit.bossStacks = 1;
    mv.untouchable = mv.away = true;
    mv.from = at(unit.pos);
    mv.aim = { x: wall(nearer(unit.pos)), y: unit.pos.y };
    mv.air = [mv.t, DARK_GONE];
    mv.marks = [];
  }
  if (mv.t === DARK_WOLVES) {
    for (const side of [-1, 1] as const) ctx.spawnUnit("dire_wolf", unit.team, { x: wall(side), y: clamp(unit.pos.y + side * 60, 160, 560) });
  }
  LANES.forEach((lit, i) => {
    if (mv.t === lit) {
      const side = nearer(unit.pos);
      const rows = ctx.enemies.filter((e) => e.state !== "dead").map((e) => ({ x: wall(side < 0 ? 1 : -1), y: clamp(e.pos.y, 130, 640) }));
      const to = rows.length > 0 ? fullest(rows, (p) => ({ x: wall(side), y: p.y }), r, ctx.enemies) : { x: wall(side < 0 ? 1 : -1), y: unit.pos.y };
      unit.pos = { x: wall(side), y: to.y };
      mv.from = at(unit.pos);
      mv.aim = to;
      mv.air = [lit + LANE_LIT, lit + LANE_LIT + LANE_RUN];
      mv.marks!.push({ kind: "lane", pos: at(unit.pos), to: at(to), r, since: lit, at: mv.air[1] });
    }
    const k = mv.t - lit - LANE_LIT;
    if (k < 0 || k >= LANE_RUN) return;
    const lane = mv.marks![i];
    rake(unit, lane, k, LANE_RUN, bite, ctx, (e) => {
      if (!unmoved(e)) pushBack(e, midOf(lane, e.pos), HURLED_TO);
    });
  });
  if (mv.t < mv.air![0]) return;
  unit.pos = onAir(mv);
  if (mv.t >= DARK_BACK - 1) mv.untouchable = mv.away = false;
}

function stepFast(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const { bite, r } = FAST;
  mv.marks ??= [];
  // The lines light up one after another, each from where the last one ends.
  for (let i = 0; i < FAST_PASSES; i++) {
    const start = passAt(i);
    if (mv.t === start - FAST_LIT) {
      const last = mv.marks[i - 1];
      const from = last ? last.to! : { x: wall(nearer(unit.pos)), y: clamp(unit.pos.y, 150, 560) };
      const x = wall(from.x < FIELD_WIDTH / 2 ? 1 : -1);
      const fresh = TURNS_AT.filter((y) => !mv.marks!.some((m) => m.to!.x === x && Math.abs(m.to!.y - y) < TURNS_APART) && Math.abs(y - from.y) >= TURNS_APART);
      const { y } = fullest(fresh.map((y) => ({ x, y })), () => from, r, ctx.enemies);
      mv.marks.push({ kind: "rip", pos: at(from), to: { x, y }, r, since: mv.t, at: start + FAST_RUN });
    }
    if (mv.t === start - 3) {
      mv.from = at(mv.marks[i].pos);
      mv.aim = at(mv.marks[i].to!);
      mv.air = [start, start + FAST_RUN];
    }
    const k = mv.t - start;
    if (k >= 0 && k < FAST_RUN) rake(unit, mv.marks[i], k, FAST_RUN, bite, ctx);
  }
  if (mv.t < FAST_GOES) return;
  if (mv.t === FAST_GOES) {
    unit.bossStacks = 2;
    mv.untouchable = mv.away = true;
    mv.from = at(unit.pos);
    mv.aim = at(mv.marks[0].pos);
    mv.air = [mv.t, mv.t + 5];
  }
  if (mv.t === FAST_SKIDS) {
    mv.from = at(unit.pos);
    mv.aim = { x: FIELD_WIDTH / 2, y: clamp(unit.pos.y, 200, 380) };
    mv.air = [mv.t, FAST_HALTS];
  }
  if (mv.t >= FAST_HALTS) {
    mv.untouchable = mv.away = false;
    return;
  }
  unit.pos = onAir(mv);
}

function howl(unit: Unit, ctx: KitCtx): void {
  // Two wolves lope in beside the alpha (routes through the same-tick spawn queue).
  for (const side of [-1, 1]) {
    ctx.spawnUnit("dire_wolf", unit.team, {
      x: unit.pos.x + side * 34,
      y: unit.pos.y + 18,
    });
  }
  // The pack surges — haste the alpha and every packmate.
  for (const ally of [unit, ...ctx.allies]) {
    if (ally.state === "dead") continue;
    applyEffect(
      ally,
      makeEffect("haste", {
        source: unit.uid,
        durationSec: PACK_HASTE_SEC,
        magnitude: PACK_HASTE,
      })
    );
  }
  // The players recoil in terror.
  for (const e of ctx.enemies) {
    if (e.state === "dead") continue;
    if (dist(unit.pos, e.pos) <= HOWL_FEAR_RADIUS) {
      applyEffect(
        e,
        makeEffect("fear", { source: unit.uid, durationSec: HOWL_FEAR_SEC })
      );
    }
  }
  ctx.spawnFloatingText(unit, "AWOOO!", "heal");
  ctx.spawnVfx({
    kind: "slam",
    pos: { x: unit.pos.x, y: unit.pos.y },
    life: secToTicks(0.6),
    maxLife: secToTicks(0.6),
    color: getUnitDef(unit.defId).accent,
  });
}

export const direAlphaKit: UnitKit = {
  roleClass: "melee",

  // What he does once: as soon as he is hurt enough and has his paws free. Stopped
  // while he winds up, he does it again.
  onTick(unit, ctx) {
    if (!unit.bossTier || unit.bossMove) return;
    if (!ctx.enemies.some((e) => e.state !== "dead")) return;
    const left = unit.hp / unit.maxHp;
    const from = at(unit.pos);
    if (unit.bossStacks === 0 && left <= 0.5) {
      unit.bossMove = { id: "into_the_dark", t: 0, ticks: DARK_TICKS, stopBefore: DARK_GOES, from, aim: { x: from.x, y: from.y + 1 } };
    } else if (unit.bossStacks === 1 && unit.bossTier === "elite" && left <= 1 / 3) {
      unit.bossMove = { id: "too_fast", t: 0, ticks: FAST_TICKS, stopBefore: FAST_GOES, from, aim: { x: from.x, y: from.y + 1 } };
    }
  },

  fireAbility: crouch,

  stepMove(unit, mv, ctx) {
    if (mv.id === "in_his_jaws") stepJaws(unit, mv, ctx);
    else if (mv.id === "into_the_dark") stepDark(unit, mv, ctx);
    else stepFast(unit, mv, ctx);
    if (mv.t === mv.ticks - 1 && mv.id !== "in_his_jaws") unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(3));
  },

  // Tapped loose: it drops out of his jaws onto its feet, a step away from him.
  tornFree(unit, prey) {
    const mv = unit.bossMove!;
    letGo(mv, prey, "hurt");
    const v = dir(mv.from, mv.aim);
    leapTo(prey, { x: clamp(unit.pos.x + v.x * TORN_TO, prey.radius, FIELD_WIDTH - prey.radius), y: clamp(unit.pos.y + v.y * TORN_TO, 100, FIELD_HEIGHT - prey.radius) });
  },

  onWouldTakeDamage(unit) {
    return !!unit.bossMove?.away;
  },

  onDamaged(unit, _amount, _source, ctx) {
    const missing = 1 - unit.hp / unit.maxHp;
    const want = (missing >= 0.34 ? 1 : 0) + (missing >= 0.67 ? 1 : 0);
    while (unit.bossPhase < want) {
      unit.bossPhase++;
      howl(unit, ctx);
    }
  },

  onAfterAttack(unit, target, ctx) {
    if (unit.attackCount % BLEED_EVERY !== 0) return;
    applyEffect(
      target,
      makeEffect("poison", {
        source: unit.uid,
        durationSec: 3,
        damagePerTick: grownHit(unit, 3),
        tickIntervalSec: 0.5,
        bleeds: true,
      })
    );
    ctx.spawnVfx({
      kind: "death",
      pos: { x: target.pos.x, y: target.pos.y - 4 },
      life: secToTicks(0.3),
      maxLife: secToTicks(0.3),
      color: "#ef4444",
    });
  },
};
