// The Chained Giant — what climbs out of the rift the Fallen King fell into, with a bar of life
// of his own. He stands in it up to his belly and does not leave it (engine/Rift):
//   Sweep — his whole arm drags over the floor from one side to the other. Whoever is tapped
//     as it comes jumps over it.
//   Crushing Fist — he picks somebody up, holds it before his face and squeezes. Tapped, or if
//     he is hurt enough, he drops it.
//   The Deal — once: he heals, or one of them loses half its life. The player says which
//     (engine/Deal).
//   His demons — Ash Crawlers, Lost Souls, Lava Spitters, a Pit Brute (kits/giantDemons).
// (The user picked all of it, 2026-12-29: docs/road-to-legendary-plan.md.)
import type { BossMove, Unit, Vec2 } from "@/types";
import type { CalledIn } from "../Arrivals";
import type { KitCtx, UnitKit } from "./UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { dist } from "@/utils/math";
import { secToTicks } from "@/utils/constants";
import { inMark, isAirborne, leapTo, MARK_DEPTH, pushBack, throwClear } from "../BossMoves";
import { atMark, whole } from "../BossStrength";
import { bodyDist } from "../Reach";
import { catchable } from "./direAlpha";
import {
  BRUTE_IN, CRAWLERS_IN, DEAL_ASKS, DEAL_TICKS, FIST_AIMS, FIST_HANGS, FIST_OPENS, FIST_SHUTS, FIST_UP, GIANT_CALLS, GIANT_CALL_TICKS, SOULS_IN, SPITTERS_IN,
  SQUEEZES, SQUEEZE_EVERY, SWEEP_DRAGS, SWEEP_GOES, SWEEP_R, SWEEP_TICKS,
} from "./demonGiantBeats";

type GiantMove = "arm_sweep" | "crushing_fist" | "the_deal" | "calls_crawlers" | "calls_souls" | "calls_brute" | "calls_spitters";
const ON_THEM: readonly GiantMove[] = ["arm_sweep", "crushing_fist"];
const CALLS_THEM: readonly GiantMove[] = ["calls_crawlers", "calls_souls", "calls_spitters", "calls_brute"];

/** What he can do on Hard. The rest he keeps for Elite (the user, 2026-12-31: "with fewer moves"). */
const ON_HARD: readonly GiantMove[] = ["arm_sweep", "crushing_fist", "calls_crawlers", "calls_souls"];
const knows = (unit: Unit, id: GiantMove): boolean => unit.bossTier !== "hard" || ON_HARD.includes(id);

/** Whom he calls: how many, where from and when, and how strong (parts of his life, and of his blow). */
const CALLED: Record<"calls_crawlers" | "calls_souls" | "calls_brute" | "calls_spitters", { id: string; who: readonly CalledIn[]; at: readonly number[]; life: number; hits: number }> = {
  calls_crawlers: { id: "ash_crawler", who: ["crawler_1", "crawler_2", "crawler_3"], at: CRAWLERS_IN, life: 0.034, hits: 0.22 },
  calls_souls: { id: "lost_soul", who: ["soul_1", "soul_2", "soul_3", "soul_4", "soul_5"], at: SOULS_IN, life: 0.014, hits: 0.8 },
  calls_spitters: { id: "lava_spitter", who: ["spitter_1", "spitter_2"], at: SPITTERS_IN, life: 0.045, hits: 0.3 },
  calls_brute: { id: "pit_brute", who: ["brute"], at: [BRUTE_IN], life: 0.17, hits: 0.75 },
};
/** So many of them at once, on the floor or on their way. */
export const MOST_OF_HIS = 8;

/** Where his palm comes down: so far to either side of him, and in front of the edge. */
export const HAND = { x: 84, y: 44 };
const PALM_R = 58;
/** So long before it comes down his hand goes up, in ticks. */
const LIFTS = 12;
/** What a blow of his does to those round the one it is for. */
const BESIDE = 0.55;
/** What his two big moves cost whoever they get: parts of ITS whole life, so that no four of them
 *  have it much easier than another four. */
const SWEEP = { takes: 0.34, pushes: 62 };
const FIST = { reach: 108, r: 34, grabs: 0.1, squeezes: 0.06, crushes: 0.3, drop: 0.055, high: 150 };
const partOf = (e: Unit, share: number): number => Math.max(1, Math.round(e.maxHp * share));
/** Of all his life; and of the life of whoever pays. */
const DEAL = { heals: 0.16, takes: 0.5 };

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit | undefined): e is Unit => !!e && e.state !== "dead";
const band = (ctx: KitCtx): Unit[] => ctx.enemies.filter((e) => up(e) && !SUMMONED_UNIT_IDS.has(e.defId) && !e.growth);
/** His hands: 0 the right one (on the left of the screen), 1 the left one. */
export const handAt = (unit: Unit, hand: number): Vec2 => ({ x: unit.pos.x + (hand ? HAND.x : -HAND.x), y: unit.pos.y + HAND.y });
const nearer = (unit: Unit, e: Unit): 0 | 1 => (e.pos.x < unit.pos.x ? 0 : 1);

// --- Sweep -------------------------------------------------------------------------------------

/** Which way his arm points at tick `t` of the move, round from the right (`gain` 1: his right arm,
 *  from the left of the room to the right; -1 the other way). */
export const armWay = (mv: BossMove, t = mv.t): number => {
  const p = Math.max(0, Math.min(1, (t - SWEEP_GOES) / SWEEP_DRAGS));
  return mv.gain! > 0 ? Math.PI * (1 - p) : Math.PI * p;
};
const inFront = (unit: Unit, e: Unit): number => Math.hypot(e.pos.x - unit.pos.x, (e.pos.y - unit.pos.y) / MARK_DEPTH);
const wayTo = (unit: Unit, e: Unit): number => Math.atan2((e.pos.y - unit.pos.y) / MARK_DEPTH, e.pos.x - unit.pos.x);

function sweeps(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const m = mv.mark!;
  if (mv.t < SWEEP_GOES) return;
  // What is still ahead of it.
  const way = armWay(mv);
  const left = mv.gain! > 0 ? way : Math.PI - way;
  m.arc = { way: mv.gain! > 0 ? way / 2 : (way + Math.PI) / 2, half: left / 2 };
  m.sweeps = mv.gain! > 0 ? -1 : 1;
  if (mv.t > SWEEP_GOES + SWEEP_DRAGS) return;
  const was = armWay(mv, mv.t - 1);
  const [lo, hi] = [Math.min(way, was) - 0.06, Math.max(way, was) + 0.06];
  for (const e of ctx.enemies) {
    if (!up(e) || isAirborne(e) || e.heldBy || e.spreeTicks > 0 || mv.struck?.includes(e.uid)) continue;
    const to = wayTo(unit, e);
    if (inFront(unit, e) > SWEEP_R + 8 || to < lo || to > hi) continue;
    (mv.struck ??= []).push(e.uid);
    ctx.dealDamage(e, partOf(e, SWEEP.takes), unit);
    // It takes them along, and out of its way.
    if (up(e)) pushBack(e, { x: e.pos.x - (mv.gain! > 0 ? 60 : -60), y: e.pos.y - 60 }, 85 + SWEEP.pushes, 16);
  }
}

// --- Crushing Fist -----------------------------------------------------------------------------

/** Whoever stands nearest to one of his hands; not the same one twice running. */
function grabs(unit: Unit, ctx: KitCtx): { prey: Unit; hand: 0 | 1 } | undefined {
  const all = band(ctx);
  if (all.length < 2) return undefined;
  const near = all
    .filter((e) => catchable(e) && !e.turned && !e.heldBy)
    .map((prey) => ({ prey, hand: nearer(unit, prey), far: dist(handAt(unit, nearer(unit, prey)), prey.pos) }))
    .filter((g) => g.far <= FIST.reach)
    .sort((a, b) => a.far - b.far || (a.prey.uid < b.prey.uid ? -1 : 1));
  return near.find((g) => g.prey.uid !== unit.lastPrey) ?? near[0];
}

function opens(mv: BossMove, prey: Unit | undefined, how: NonNullable<BossMove["over"]>["how"]): void {
  if (prey) prey.heldBy = undefined;
  mv.preyUid = undefined;
  mv.over = { t: mv.t, how };
  mv.ticks = mv.t + FIST_OPENS;
}

function fist(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  const prey = ctx.unitsByUid.get(mv.wants!);
  const to = handAt(unit, mv.hop!);
  if (mv.t < FIST_HANGS) {
    // The hand goes after whoever it wants, until it has settled over a spot; who leaps away has got out from under it.
    if (prey?.thrown) mv.struck ??= [];
    if (mv.t <= FIST_AIMS && !mv.struck && up(prey) && dist(to, prey.pos) <= FIST.reach) mv.mark!.pos = at(prey.pos);
    return;
  }
  if (mv.preyUid === undefined) {
    // Down it comes. Whoever has got out of its shadow is out of it.
    if (!up(prey) || !catchable(prey) || prey.thrown || !inMark(mv.mark!, prey.pos, 6)) {
      if (mv.t >= FIST_SHUTS) opens(mv, undefined, "missed");
      return;
    }
    const left = FIST_SHUTS - mv.t;
    prey.pos = { x: prey.pos.x + (to.x - prey.pos.x) / (left + 1), y: prey.pos.y + (to.y - prey.pos.y) / (left + 1) };
    mv.mark!.pos = at(prey.pos);
    if (left > 0) return;
    prey.pos = to;
    mv.preyUid = prey.uid;
    mv.caughtAt = mv.t;
    mv.caught = at(to);
    mv.life = unit.hp + unit.shieldHp;
    unit.lastPrey = prey.uid;
    prey.heldBy = unit.uid;
    prey.chargeTicks = 0;
    prey.castTicks = prey.castTicksMax = 0;
    prey.castTargetUid = null;
    ctx.dealDamage(prey, partOf(prey, FIST.grabs), unit);
    ctx.spawnFloatingText(prey, "Grabbed!", "crit");
    return;
  }
  if (!up(prey)) return opens(mv, prey, "fed");
  prey.pos = at(to);
  const held = mv.t - mv.caughtAt!;
  if (mv.life! - unit.hp - unit.shieldHp >= unit.maxHp * FIST.drop) {
    ctx.spawnFloatingText(prey, "Let go!", "crit");
    opens(mv, prey, "hurt");
    throwClear(prey, { x: to.x, y: to.y - 20 }, 60, FIST.high);
  } else if (held >= FIST_UP - FIST_SHUTS + SQUEEZES) {
    ctx.dealDamage(prey, partOf(prey, FIST.crushes), unit);
    opens(mv, prey, "flung");
    if (up(prey)) throwClear(prey, { x: to.x, y: to.y - 20 }, 60, FIST.high);
  } else if (held > FIST_UP - FIST_SHUTS && held % SQUEEZE_EVERY === 0) ctx.dealDamage(prey, partOf(prey, FIST.squeezes), unit);
}

// --- The Deal ----------------------------------------------------------------------------------

function deal(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== DEAL_ASKS) return;
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (mv.answer === "heal" || !up(prey)) {
    ctx.heal(unit, mv.gain!);
    return;
  }
  // Half of all it has, for the rest of the fight: nobody can mend that.
  prey.maxHp = Math.max(1, Math.ceil(prey.maxHp * DEAL.takes));
  prey.hp = Math.max(1, Math.ceil(prey.hp * DEAL.takes));
  ctx.spawnFloatingText(prey, "Half its life!", "crit");
}

// --- what comes next -----------------------------------------------------------------------------

const hisOwn = (unit: Unit, ctx: KitCtx): number => ctx.allies.filter((a) => a.master === unit.uid).length + (unit.demon?.coming.length ?? 0);

function begin(unit: Unit, id: GiantMove, ctx: KitCtx): boolean {
  const from = at(unit.pos);
  const aim = { x: unit.pos.x, y: unit.pos.y + 60 };
  if (id === "arm_sweep") {
    const reached = ctx.enemies.filter((e) => up(e) && inFront(unit, e) <= SWEEP_R);
    if (reached.length === 0) return false;
    // From the side fewer of them are on: the others see it come.
    const right = reached.filter((e) => e.pos.x > unit.pos.x).length * 2 - reached.length;
    const gain = right > 0 || (right === 0 && ctx.rng.next() < 0.5) ? 1 : -1;
    const mark = { kind: "arm" as const, pos: at(unit.pos), r: SWEEP_R, arc: { way: Math.PI / 2, half: Math.PI / 2 }, at: SWEEP_GOES + SWEEP_DRAGS };
    unit.bossMove = { id, t: 0, ticks: SWEEP_TICKS, stopBefore: SWEEP_GOES, from, aim, gain, mark };
    return true;
  }
  if (id === "crushing_fist") {
    const g = grabs(unit, ctx);
    if (!g) return false;
    const mark = { kind: "palm" as const, pos: at(g.prey.pos), r: FIST.r, at: FIST_SHUTS };
    unit.bossMove = { id, t: 0, ticks: FIST_UP + SQUEEZES + 4, stopBefore: FIST_HANGS, from, aim, wants: g.prey.uid, hop: g.hand, mark };
    return true;
  }
  if (id === "the_deal") {
    // Whoever has the most to lose.
    const prey = band(ctx).sort((a, b) => b.maxHp - a.maxHp || (a.uid < b.uid ? -1 : 1))[0];
    if (!prey) return false;
    unit.bossMove = { id, t: 0, ticks: DEAL_TICKS, stopBefore: DEAL_ASKS, from, aim, wants: prey.uid, gain: Math.round(unit.maxHp * DEAL.heals) };
    return true;
  }
  const c = CALLED[id];
  if (hisOwn(unit, ctx) + c.who.length > MOST_OF_HIS) return false;
  // (One Brute is enough for anybody.)
  if (id === "calls_brute" && ctx.allies.some((a) => a.defId === "pit_brute")) return false;
  unit.bossMove = { id, t: 0, ticks: GIANT_CALL_TICKS, stopBefore: GIANT_CALLS, from, aim };
  return true;
}

function calls(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== GIANT_CALLS) return;
  const c = CALLED[mv.id as keyof typeof CALLED];
  c.who.forEach((who, i) => {
    ctx.callIn(c.id, who, c.at[i], (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * c.life));
      u.damage = Math.max(1, Math.round(unit.damage * c.hits));
      u.damageTakenMult = unit.damageTakenMult;
      u.carryDamage = unit.carryDamage;
      u.master = unit.uid;
    });
    unit.demon!.coming.push(c.at[i]);
  });
}

export const demonGiantKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    const d = (unit.demon ??= { turn: 0, coming: [] });
    d.coming = d.coming.map((n) => n - 1).filter((n) => n > 0);
    // He lifts the hand he will strike with.
    const foe = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined;
    if (unit.bossMove || unit.attackCooldown > LIFTS || !up(foe)) d.next = undefined;
    else d.next ??= nearer(unit, foe);
    // Nobody within reach of his hands: he does not wait so long.
    if (unit.abilityCooldown > 0 && !unit.bossMove && !ctx.enemies.some((e) => bodyDist(unit, e) <= unit.range + unit.radius)) unit.abilityCooldown--;
  },

  // The palm of whichever hand is nearer comes down flat: on the one it is for, and on whoever stands beside it.
  onBasicAttack(unit, target, ctx) {
    const hand = unit.demon!.next ?? nearer(unit, target);
    unit.demon!.hand = hand;
    unit.demon!.next = undefined;
    const pos = handAt(unit, hand);
    unit.demon!.burst = { pos, tick: ctx.tick };
    const near = ctx.enemies.filter((e) => e !== target && up(e) && !isAirborne(e) && e.spreeTicks <= 0 && !e.heldBy && inMark({ pos, r: PALM_R }, e.pos));
    ctx.dealDamage(target, unit.damage, unit);
    for (const e of near) ctx.dealDamage(e, Math.round(unit.damage * BESIDE), unit);
    return true;
  },

  // At a mark on his health bar the move it stands for; else one there is any use in: two on them, then a call.
  fireAbility(ctx) {
    const { unit } = ctx;
    if (!unit.demon) return false;
    const asked = atMark(unit) ? unit.marks![0].move : undefined;
    if (asked && [...ON_THEM, ...CALLS_THEM, "the_deal"].includes(asked) && begin(unit, asked as GiantMove, ctx)) return true;
    const shuffled = (list: readonly GiantMove[]): GiantMove[] => list.map((id) => ({ id, n: ctx.rng.next() })).sort((a, b) => a.n - b.n).map(({ id }) => id);
    const [on, call] = [shuffled(ON_THEM), shuffled(CALLS_THEM.filter((id) => knows(unit, id)))];
    const next = [...(unit.demon.turn >= 2 ? [...call, ...on] : [...on, ...call])].find((id) => begin(unit, id, ctx));
    if (next) unit.demon.turn = CALLS_THEM.includes(next) ? 0 : unit.demon.turn + 1;
    return !!next;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "arm_sweep") sweeps(unit, mv, ctx);
    else if (mv.id === "crushing_fist") fist(unit, mv, ctx);
    else if (mv.id === "the_deal") deal(unit, mv, ctx);
    else calls(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t === mv.ticks - 1) unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(2.5));
  },

  tornFree(unit, prey) {
    const from = handAt(unit, unit.bossMove!.hop!);
    opens(unit.bossMove!, prey, "hurt");
    leapTo(prey, { x: from.x, y: from.y + 46 }, FIST.high);
  },

  onDeath(unit, ctx) {
    const prey = unit.bossMove?.preyUid ? ctx.unitsByUid.get(unit.bossMove.preyUid) : undefined;
    if (!prey) return;
    prey.heldBy = undefined;
    throwClear(prey, { x: prey.pos.x, y: prey.pos.y - 20 }, 60, FIST.high);
  },
};
