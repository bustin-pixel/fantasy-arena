// Abomination — the Bonefields boss. A mindless mountain of stitched corpses:
//   Rot Aura — the reek around it festers, poisoning anything in melee reach every
//     2s (onTick, synced to the global clock).
//   Putrid Spew — belches a cloud over its target's cluster: damage + a lingering
//     poison + a heavy slow to everything caught in it.
// Its big moves (engine/BossMoves: marked first; nothing holds a boss, BOSS_WARDS in data/units):
//   Hook and Drag — every mode, in turn with the Spew. The hook flies at whoever is
//     farthest away and drags them in.
//   Fresh Parts — Hard and Elite, on Normal below half its life. Somebody falls near it: it tears an arm off them
//     and sews it on. Twice at most (`bossStacks` counts them; they show).
//   Comes Apart — Elite, once. The killing blow knocks it to pieces: the burst
//     throws everybody near it back, and the pieces land in the room it made. They crawl
//     back (`sewn_limb`). Every one that arrives gives it life; none, and it is dead.
import type { UnitKit, KitCtx } from "./UnitKit";
import type { BossMove, Limb, Unit, Vec2 } from "@/types";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { inMark, leapFree, pushBack } from "../BossMoves";
import { hardMove, owes, shown, whole } from "../BossStrength";
import { applyEffect, makeEffect, unmoved } from "../StatusEffectSystem";
import { grownHit } from "../Growth";

const SPEW_RADIUS = 120; // Putrid Spew's cloud around the target
const ROT_RADIUS = 78; // Rot Aura reach (just past melee)
const ROT_INTERVAL_SEC = 2;

const HOOK_REACH = [110, 470] as const;
/** Half as wide as the mark, and the bite in times its own blow. */
const HOOK = {
  normal: { r: 56, bite: 0.8 },
  hard: { r: 60, bite: 1.6 },
  elite: { r: 64, bite: 1.7 },
};
export const HOOK_THROWN = secToTicks(0.95);
export const HOOK_LANDS = HOOK_THROWN + secToTicks(0.3);
export const HOOK_PULLS = HOOK_LANDS + 3;
/** (Slowly: there is time to tap him off it, engine/Taps.) */
export const HOOK_HOME = HOOK_PULLS + secToTicks(2);
const HOOK_TICKS = HOOK_HOME + secToTicks(0.4);
const LET_GO = 62; // as near as two bodies stand
const HOOK_STUN_SEC = 0.8; // after it is let go

const PARTS_MOST = 2;
const PARTS_REACH = 150;
/** Too busy when they fell: it still has this long to turn to them. */
const PARTS_KEEP = secToTicks(1.2);
export const PARTS_TORN = secToTicks(1.8);
export const PARTS_SEWN = PARTS_TORN + secToTicks(0.6);
const PARTS_TICKS = PARTS_SEWN + secToTicks(1.2);
const PARTS_HEAL = 0.12;
const PARTS_DAMAGE = 0.25;

export const APART_FLY = 8;
/** It does not wait for ever: whatever still crawls by then has got there. */
const APART_MOST = secToTicks(14);
const LIMB_HP = 0.065;
const LIMB_GAIN = 0.08;
/** Where each piece lands. */
const LIMBS: readonly (readonly [Limb, number, number])[] = [
  ["arm", -132, 26],
  ["hook", 128, 44],
  ["head", 34, 118],
  ["leg", -52, 128],
];
export const GETS_UP = secToTicks(2);
/** The burst throws whoever is this near back, clear of where the pieces land. */
export const BLAST = 180;
const THROWN_TO = 200;

/** In pieces, or putting them together: nothing can hurt it. */
const inPieces = (unit: Unit): boolean => unit.bossMove?.id === "comes_apart" || unit.bossMove?.id === "gets_up";

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });

function spew(ctx: KitCtx): boolean {
  const { unit, unitsByUid } = ctx;
  const target = unit.targetUid ? unitsByUid.get(unit.targetUid) : null;
  if (!target || target.state === "dead") return false;
  let hit = 0;
  for (const e of ctx.enemies) {
    if (e.state === "dead") continue;
    if (dist(target.pos, e.pos) <= SPEW_RADIUS) {
      ctx.dealDamage(e, grownHit(unit, 12), unit);
      applyEffect(
        e,
        makeEffect("poison", {
          source: unit.uid,
          durationSec: 3,
          damagePerTick: grownHit(unit, 4),
          tickIntervalSec: 0.5,
        })
      );
      applyEffect(
        e,
        makeEffect("slow", {
          source: unit.uid,
          durationSec: 2.5,
          magnitude: 0.4,
        })
      );
      hit++;
    }
  }
  if (hit === 0) return false;
  shown(unit, "spew");
  ctx.spawnVfx({
    kind: "burn_burst",
    pos: { x: target.pos.x, y: target.pos.y },
    life: secToTicks(0.5),
    maxLife: secToTicks(0.5),
    color: getUnitDef(unit.defId).accent,
  });
  return true;
}

/** Can the hook take hold of this one? */
const hookable = (e: Unit): boolean =>
  e.state !== "dead" && e.spreeTicks <= 0 && !e.thrown && !unmoved(e) && !e.effects.some((f) => f.type === "stealth");

/** The hook goes for whoever stands farthest off (ties by uid). */
function throwHook(ctx: KitCtx): boolean {
  const { unit } = ctx;
  let far: Unit | null = null;
  let most: number = HOOK_REACH[0];
  for (const e of ctx.enemies) {
    if (!hookable(e)) continue;
    const d = dist(unit.pos, e.pos);
    if (d > HOOK_REACH[1] || d < most || (d === most && far && e.uid > far.uid)) continue;
    far = e;
    most = d;
  }
  if (!far) return false;
  const aim = at(far.pos);
  unit.bossMove = {
    id: "hook_and_drag", t: 0, ticks: HOOK_TICKS, stopBefore: HOOK_THROWN, from: at(unit.pos), aim,
    mark: { kind: "hook", pos: aim, r: HOOK[unit.bossTier ?? "normal"].r, at: HOOK_LANDS },
  };
  return true;
}

/** Where whoever hangs on the hook is, `t` ticks into the move. */
export function draggedTo(mv: BossMove, t: number): Vec2 {
  const p = clamp((t - HOOK_PULLS) / (HOOK_HOME - HOOK_PULLS), 0, 1);
  const q = p * p * (3 - 2 * p);
  const v = dir(mv.from, mv.aim);
  const c = mv.caught!;
  return { x: c.x + (mv.from.x + v.x * LET_GO - c.x) * q, y: c.y + (mv.from.y + v.y * LET_GO - c.y) * q };
}

export const cameEmpty = (mv: BossMove): boolean => mv.t > HOOK_LANDS && (!mv.caught || !!mv.over);

/** Tapped off it, somebody lands this much farther away. */
const HOOK_LOSES = 40;
/** Torn off whoever was on it, the hook is this long on its way home at least. */
const HOOK_BACK = 12;
/** …and that is when it starts. */
export const backFrom = (mv: BossMove): number => Math.min(mv.over!.t, HOOK_HOME - HOOK_BACK);
function comesOff(mv: BossMove): void {
  mv.preyUid = undefined;
  mv.over = { t: mv.t, how: "hurt" };
  mv.t = backFrom(mv);
}

function stepHook(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === HOOK_LANDS) {
    // Whoever is still there: the nearest to the middle of it.
    const { r, bite } = HOOK[unit.bossTier ?? "normal"];
    let prey: Unit | null = null;
    let near = Infinity;
    for (const e of ctx.enemies) {
      if (!hookable(e) || !inMark({ pos: mv.aim, r }, e.pos)) continue;
      const d = dist(mv.aim, e.pos);
      if (d < near) {
        near = d;
        prey = e;
      }
    }
    if (!prey) return;
    ctx.dealDamage(prey, Math.round(unit.damage * bite), unit);
    if (prey.hp <= 0) return;
    mv.preyUid = prey.uid;
    mv.caught = at(prey.pos);
    prey.heldBy = unit.uid;
    applyEffect(prey, makeEffect("stun", { source: unit.uid, durationSec: (HOOK_HOME - HOOK_LANDS) / secToTicks(1) + HOOK_STUN_SEC, taps: true }));
    return;
  }
  // With nothing on it, it is back twice as fast.
  if (cameEmpty(mv) && mv.t < HOOK_HOME - 1) mv.t++;
  const prey = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (prey?.state === "dead" && mv.t < HOOK_HOME) comesOff(mv);
  if (!prey || prey.state === "dead" || prey.heldBy !== unit.uid || mv.t <= HOOK_PULLS) return;
  prey.pos = draggedTo(mv, mv.t);
  if (mv.t >= HOOK_HOME) prey.heldBy = undefined;
}

/** Somebody of theirs lies near enough: the arm is as good as his. */
function takePart(unit: Unit, body: Unit): boolean {
  if (!hardMove(unit) || unit.bossStacks >= PARTS_MOST || body.state !== "dead" || dist(unit.pos, body.pos) > PARTS_REACH) return false;
  unit.fresh = undefined;
  unit.bossMove = { id: "fresh_parts", t: 0, ticks: PARTS_TICKS, stopBefore: PARTS_TORN, from: at(unit.pos), aim: at(body.pos) };
  return true;
}

function stepParts(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === PARTS_SEWN) {
    ctx.heal(unit, Math.round(whole(unit) * PARTS_HEAL));
    // A quarter of its first strength each time: what it had, not what it has.
    unit.damage = Math.round((unit.damage * (1 + PARTS_DAMAGE * (unit.bossStacks + 1))) / (1 + PARTS_DAMAGE * unit.bossStacks));
    ctx.spawnFloatingText(unit, "Stronger!", "crit");
  }
  if (mv.t === mv.ticks - 1) unit.bossStacks++;
}

function fallApart(unit: Unit, slayerUid: string): void {
  // The arm was already on: it stays on.
  if (unit.bossMove?.id === "fresh_parts" && unit.bossMove.t > PARTS_SEWN) unit.bossStacks++;
  unit.splitsSpawned = 1;
  unit.fresh = undefined;
  unit.castTicks = unit.castTicksMax = 0;
  const from = at(unit.pos);
  unit.bossMove = { id: "comes_apart", t: 0, ticks: APART_MOST + 1, stopBefore: 0, from, aim: from, untouchable: true, slayerUid, gain: 0 };
}

function stepApart(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === APART_FLY) {
    for (const e of [...ctx.enemies, ...ctx.allies]) {
      if (e === unit || e.state === "dead" || e.spreeTicks > 0 || unmoved(e)) continue;
      if (dist(e.pos, unit.pos) <= BLAST) pushBack(e, unit.pos, THROWN_TO);
    }
    for (const [limb, dx, dy] of LIMBS) {
      // Off the wall and back: always the same way to crawl.
      const x = unit.pos.x + dx;
      ctx.spawnUnit("sewn_limb", unit.team, { x: x < 34 || x > FIELD_WIDTH - 34 ? unit.pos.x - dx : x, y: unit.pos.y + dy > 640 ? unit.pos.y - dy : unit.pos.y + dy }, (u) => {
        u.limb = limb;
        u.maxHp = u.hp = Math.max(1, Math.round(whole(unit) * LIMB_HP));
        u.homeAnchor = at(unit.pos);
      });
    }
    return;
  }
  if (mv.t <= APART_FLY + 1) return;
  let left = 0;
  for (const a of ctx.allies) {
    if (!a.limb || a.state === "dead") continue;
    if (dist(a.pos, unit.pos) > 16 && mv.t < APART_MOST) {
      left++;
      continue;
    }
    ctx.devour(a);
    const gain = Math.round(whole(unit) * LIMB_GAIN);
    mv.gain = (mv.gain ?? 0) + gain;
    ctx.spawnFloatingText(unit, `+${gain}`, "heal");
  }
  if (left > 0) return;
  if (mv.gain) {
    unit.bossMove = { id: "gets_up", t: 0, ticks: GETS_UP, stopBefore: 0, from: mv.from, aim: mv.from, untouchable: true, gain: mv.gain };
  } else {
    // Not one of them got there. The blow that did it was struck a while ago.
    mv.t = APART_MOST;
    ctx.dealDamage(unit, unit.maxHp, ctx.unitsByUid.get(mv.slayerUid ?? "") ?? unit);
  }
}

export const abominationKit: UnitKit = {
  roleClass: "melee",

  // Rot Aura: poison every enemy in reach on the 2s cadence.
  onTick(unit, ctx) {
    if (unit.fresh && !unit.bossMove) {
      const body = ctx.unitsByUid.get(unit.fresh.uid);
      if (ctx.tick > unit.fresh.until || !body) unit.fresh = undefined;
      else takePart(unit, body);
    }
    if (inPieces(unit) || ctx.tick % secToTicks(ROT_INTERVAL_SEC) !== 0) return;
    for (const e of ctx.enemies) {
      if (e.state === "dead") continue;
      if (dist(unit.pos, e.pos) <= ROT_RADIUS) {
        applyEffect(
          e,
          makeEffect("poison", {
            source: unit.uid,
            durationSec: 2,
            damagePerTick: grownHit(unit, 3),
            tickIntervalSec: 0.5,
          })
        );
      }
    }
  },

  // The Spew and the hook in turn; if one finds nobody, the other. False with
  // nothing in reach, so the cooldown isn't wasted. At the mark of the hook nothing comes in its
  // place: he need not wait there (BossStrength.stepMarks), and with nobody far enough away for it
  // he spewed at every tick for four seconds, which no warband of melee units lived through.
  fireAbility(ctx) {
    const { unit } = ctx;
    if (owes(unit, "hook_and_drag")) return throwHook(ctx);
    const spews = unit.bossPhase === 0;
    const [first, second] = spews ? [spew, throwHook] : [throwHook, spew];
    if (first(ctx)) unit.bossPhase = spews ? 1 : 0;
    else if (!second(ctx)) return false;
    return true;
  },

  // Tapped off the hook: that comes home without anybody.
  tornFree(unit, prey) {
    comesOff(unit.bossMove!);
    leapFree(prey, unit.pos, dist(unit.pos, prey.pos) + HOOK_LOSES);
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "hook_and_drag") stepHook(unit, mv, ctx);
    else if (mv.id === "fresh_parts") stepParts(unit, mv, ctx);
    else if (mv.id === "comes_apart") stepApart(unit, mv, ctx);
    else if (mv.t === mv.ticks - 1) {
      unit.hp = Math.min(unit.maxHp, mv.gain ?? 1);
      unit.abilityCooldown = secToTicks(3);
    }
  },

  // Fresh Parts: summons have nothing worth sewing on.
  onUnitDeath(unit, victim, _killer, ctx) {
    if (!hardMove(unit) || victim.team === unit.team || SUMMONED_UNIT_IDS.has(victim.defId) || inPieces(unit)) return;
    if (unit.bossStacks >= PARTS_MOST || dist(unit.pos, victim.pos) > PARTS_REACH) return;
    unit.fresh = { uid: victim.uid, until: ctx.tick + PARTS_KEEP };
  },

  // Comes Apart: the first blow that kills it knocks it to pieces instead.
  onWouldDie(unit, source) {
    if (unit.bossTier !== "elite" || unit.splitsSpawned > 0) return false;
    unit.hp = 1;
    unit.effects = [];
    fallApart(unit, source.uid);
    return true;
  },
  onWouldTakeDamage(unit) {
    return inPieces(unit) && unit.bossMove!.t < APART_MOST;
  },
};
