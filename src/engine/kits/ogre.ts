// Ogre — a tank that refuses to fall the first time. Second Wind: the first hit
// that drops it to/below 25% HP (a lethal blow included) surges it back to full
// instead, once per match. Because that trigger spans both a non-lethal crossing
// and a killing blow, it's split across two seam hooks: onDamaged catches the
// survivor case (hp > 0), onWouldDie catches the lethal one (hp <= 0). Active:
// Crushing Slam (instant) — a melee nuke + stun.
//   Wide Swing (Epic) — every third blow goes through everybody in front of it. (It is its second
//                 attack: engine/MixedSwings. The air it moves: engine/OgreFx.)
//   Ground Breaker (Legendary) — it crouches, leaps to where the foes stand thickest and smashes the
//                 floor: everybody close by is hurt and stunned. Whoever cannot be moved (bosses, rares,
//                 the mimic) is hurt like the rest, no more, and not stunned.
import type { UnitKit, KitCtx } from "./UnitKit";
import type { Unit, Vec2 } from "@/types";
import { ABILITIES } from "@/data/abilities";
import { getUnitDef } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dist } from "@/utils/math";
import { strikeDist } from "@/engine/Reach";
import { applyEffect, isIncapacitated, isSilenced, LEAP_OFF, makeEffect } from "../StatusEffectSystem";
import { inMark, thickest } from "../BossMoves";
import { grownHit, rankedTicks } from "../Growth";
import { knows, learned } from "@/data/promotions";

/** Every so many blows is a wide one; it reaches so much farther than the others, and so far round to
 *  either side (the cosine of the angle from where it strikes). */
export const SWING_EVERY = 3;
const SWING_MORE = 26;
const SWING_ROUND = -0.2;

/** Ground Breaker, in ticks: (it is off the floor,) it comes down, it has got up again. */
export const LEAP_LANDS = LEAP_OFF + 11;
export const LEAP_OVER = LEAP_LANDS + 10;
/** How far it leaps, how far round it the floor breaks, what that does, and how long they lie. */
const LEAP_FAR = 250;
export const BREAK_R = 120;
const BREAK_HIT = 30;
const BREAK_STUN = 1.5;
/** The fight has been going so long before the first. */
const LEAP_FIRST = 3;

export const isWide = (unit: Unit, blow: number): boolean => learned(unit, "wide_swing") && blow > 0 && blow % SWING_EVERY === 0;

/** Where it would come down: just short of the one with the most others about it. */
function comesDown(unit: Unit, ctx: KitCtx): Vec2 | null {
  const foes = ctx.enemies.filter((e) => !e.growth && !e.heldBy);
  const on = thickest(unit, foes, LEAP_FAR, BREAK_R);
  if (!on) return null;
  const d = dist(unit.pos, on.pos);
  const short = unit.radius + on.radius;
  if (d <= short) return { ...unit.pos };
  return {
    x: clamp(on.pos.x + ((unit.pos.x - on.pos.x) / d) * short, unit.radius, FIELD_WIDTH - unit.radius),
    y: clamp(on.pos.y + ((unit.pos.y - on.pos.y) / d) * short, unit.radius, FIELD_HEIGHT - unit.radius),
  };
}

function breakFloor(unit: Unit, ctx: KitCtx): void {
  for (const e of ctx.enemies) {
    if (e.state === "dead" || !inMark({ pos: unit.pos, r: BREAK_R }, e.pos)) continue;
    ctx.dealDamage(e, grownHit(unit, BREAK_HIT), unit);
    applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: BREAK_STUN }));
  }
  ctx.spawnVfx({
    kind: "slam",
    pos: { ...unit.pos },
    life: secToTicks(0.5),
    maxLife: secToTicks(0.5),
    color: getUnitDef(unit.defId).accent,
    look: "ground_breaker",
    uid: unit.uid,
    r: BREAK_R,
  });
}

function secondWind(unit: Unit, ctx: KitCtx): void {
  unit.secondWindUsed = true;
  ctx.did?.("secondWinds");
  unit.hp = unit.maxHp;
  ctx.spawnFloatingText(unit, "Second Wind!", "heal");
  ctx.spawnVfx({
    kind: "shield_pop",
    pos: { x: unit.pos.x, y: unit.pos.y - 4 },
    life: secToTicks(0.7),
    maxLife: secToTicks(0.7),
    color: "#fbbf24",
  });
}

export const ogreKit: UnitKit = {
  roleClass: "melee",

  onDamaged(unit, _amount, _source, ctx) {
    if (!unit.secondWindUsed && knows(unit, "second_wind") && unit.hp <= unit.maxHp * 0.25) secondWind(unit, ctx);
  },

  onWouldDie(unit, _source, ctx) {
    if (unit.secondWindUsed || !knows(unit, "second_wind")) return false;
    secondWind(unit, ctx);
    return true; // survived this blow at full HP
  },

  // Ground Breaker, from the crouch till it is up again: nothing else happens meanwhile.
  ownTurn(unit, ctx, _clear, safe) {
    const { raised } = unit;
    if (!raised || !learned(unit, "ground_breaker")) return false;
    const { leap } = raised;
    if (!leap) {
      raised.waits.legendary ??= secToTicks(LEAP_FIRST);
      if (raised.waits.legendary || unit.castTicks > 0 || isIncapacitated(unit) || isSilenced(unit)) return false;
      const to = comesDown(unit, ctx);
      if (!to || !safe(to)) return false;
      raised.leap = { from: { ...unit.pos }, to, t: 0 };
      raised.waits.legendary = rankedTicks(unit, ABILITIES.ground_breaker.cooldown);
      if (to.x !== unit.pos.x) unit.facing = to.x > unit.pos.x ? 1 : -1;
      return true;
    }
    // (While it still crouches it can be held; it tries again soon.)
    if (leap.t < LEAP_OFF && isIncapacitated(unit)) {
      raised.leap = undefined;
      raised.waits.legendary = secToTicks(1);
      return false;
    }
    leap.t++;
    const p = clamp((leap.t - LEAP_OFF) / (LEAP_LANDS - LEAP_OFF), 0, 1);
    if (leap.t > LEAP_OFF && leap.t <= LEAP_LANDS) unit.pos = { x: leap.from.x + (leap.to.x - leap.from.x) * p, y: leap.from.y + (leap.to.y - leap.from.y) * p };
    if (leap.t === LEAP_LANDS) breakFloor(unit, ctx);
    if (leap.t >= LEAP_OVER) raised.leap = undefined;
    return true;
  },

  onDeath(unit) {
    if (unit.raised) unit.raised.leap = undefined;
  },

  onAfterAttack(unit, target, ctx) {
    if (!isWide(unit, unit.attackCount)) return;
    const [x, y] = [target.pos.x - unit.pos.x, target.pos.y - unit.pos.y];
    const long = Math.hypot(x, y) || 1;
    for (const e of ctx.enemies) {
      if (e === target || e.state === "dead" || strikeDist(unit, e) > unit.range + unit.radius + SWING_MORE) continue;
      const [ex, ey] = [e.pos.x - unit.pos.x, e.pos.y - unit.pos.y];
      if ((x * ex + y * ey) / (long * (Math.hypot(ex, ey) || 1)) < SWING_ROUND) continue;
      ctx.dealDamage(e, unit.damage, unit);
    }
    ctx.spawnVfx({
      kind: "slam",
      pos: { ...unit.pos },
      to: { ...target.pos },
      life: secToTicks(0.3),
      maxLife: secToTicks(0.3),
      color: getUnitDef(unit.defId).accent,
      look: "wide_swing",
      uid: unit.uid,
    });
  },

  // Crushing Slam: heavy hit + 1.5s stun on the current melee target. Returns
  // false (so the cooldown isn't spent) if there's no target in reach.
  fireAbility(ctx) {
    const { unit, unitsByUid } = ctx;
    const target = unit.targetUid ? unitsByUid.get(unit.targetUid) : null;
    if (!target || target.state === "dead") return false;
    if (strikeDist(unit, target) > unit.range + unit.radius) return false;

    ctx.dealDamage(target, grownHit(unit, 25), unit);
    applyEffect(
      target,
      makeEffect("stun", { source: unit.uid, durationSec: 1.5 })
    );
    ctx.did?.("slams");
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: target.pos.x, y: target.pos.y },
      life: secToTicks(0.4),
      maxLife: secToTicks(0.4),
      color: getUnitDef(unit.defId).accent,
      look: "ground_slam", // shockwave + cracks; the target bounces (presentation)
      uid: target.uid,
      fromUid: unit.uid,
    });
    return true;
  },
};
