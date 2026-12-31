// Knight — the protector tank. Taunting Roar (an instant active cast): forces
// nearby enemies to attack the Knight for a few seconds (overriding their normal
// target priority) and grants the Knight an absorb shield to soak the incoming
// fire, scaling a little with how many it pulled. It pulls aggro off your
// backline. The engine still owns the cast pipeline (cooldown from ABILITIES,
// the stun/silence gate); the kit just supplies the effect.
//
// Promoted (data/promotions; the user's picks of 2026-12-28) he has two more:
//   Epic, Intercept: every 10 s, when an enemy gets to somebody who cannot take it
//     (a shooter, a healer, anybody under 70%), he runs there, slams it with his shield
//     and it must fight him. The Orc's rush (chargeTicks) carries him.
//   Legendary, Oathkeeper: once a fight one of his who would die does not. He takes the
//     blow. It asks nothing of him but to be alive: it is an oath, not an act.
// The Mage's ghost of him has the Roar, and a third of its shield.
import type { Unit } from "@/types";
import { SUMMONED_UNIT_IDS, VISAGE_IDS } from "@/data/units";
import { getKit, type KitCtx, type UnitKit } from "./UnitKit";
import { applyEffect, isSnared, isStealthed, makeEffect } from "../StatusEffectSystem";
import { targetable } from "../TargetingSystem";
import { bodyDist } from "../Reach";
import { dist } from "@/utils/math";
import { secToTicks } from "@/utils/constants";
import { grownHeal, grownHit } from "../Growth";
import { learned } from "@/data/promotions";

const TAUNT_RADIUS = 200;
const TAUNT_SEC = 2.5;
const SHIELD = 45;
const SHIELD_PER_FOE = 10;
/** Steadfast: what is left of a blow while the Roar holds. */
const STEADFAST = 0.75;

// (Measured, 2026-12-28: at 40% and only once the enemy was there he ran in one fight out of two.)
/** Under this share of its health anybody is worth running for. */
const IN_NEED = 0.7;
/** At somebody, or all but there: this much farther than its blow reaches. */
const AT_HIM = 120;
/** Closer than this to his own reach he only has to take a step. */
const WORTH_A_RUN = 40;
const RUN_SEC = 1.5;
const SLAM_DAMAGE = 20;
const SLAM_DAZE_SEC = 0.8;
const HOLD_SEC = 4;
const OATH_SEC = 3;
/** The most of his full health the oath can cost him. */
const OATH_SHARE = 1 / 3;

/** From now on it fights him. */
function pull(foe: Unit, unit: Unit, sec: number): void {
  applyEffect(foe, makeEffect("taunt", { source: unit.uid, durationSec: sec }));
  foe.tauntedByUid = unit.uid;
  foe.targetUid = unit.uid; // immediately yank their target
}

const share = (u: Unit): number => u.hp / u.maxHp;
const own = (u: Unit): boolean => !SUMMONED_UNIT_IDS.has(u.defId);

/** The enemy he would run to, if there is one: hand to hand with somebody who needs him. */
function trouble(unit: Unit, ctx: KitCtx, safe: (at: { x: number; y: number }) => boolean): Unit | null {
  let best: { foe: Unit; left: number } | null = null;
  for (const foe of ctx.enemies) {
    if (foe.range > 80 || !targetable(foe) || foe.tauntedByUid === unit.uid) continue;
    const ally = ctx.allies.find((a) => a.uid === foe.targetUid);
    if (!ally || !own(ally) || bodyDist(foe, ally) > foe.range + AT_HIM) continue;
    const role = getKit(ally.defId)?.roleClass;
    if (role !== "ranged" && role !== "support" && share(ally) >= IN_NEED) continue;
    if (bodyDist(unit, foe) < unit.range + unit.radius + WORTH_A_RUN || !safe(foe.pos)) continue;
    const left = share(ally);
    if (!best || left < best.left || (left === best.left && foe.uid < best.foe.uid)) best = { foe, left };
  }
  return best?.foe ?? null;
}

export const knightKit: UnitKit = {
  roleClass: "melee",

  onTick(unit) {
    if (unit.raised?.holds) unit.raised.holds--;
  },

  modifyIncomingDamage: (unit, amount) => (unit.raised?.holds ? amount * STEADFAST : amount),

  fireAbility(ctx) {
    const { unit, enemies } = ctx;
    const steadfast = learned(unit, "steadfast");
    if (steadfast) unit.raised!.holds = secToTicks(TAUNT_SEC);
    let taunted = 0;
    for (const e of enemies) {
      if (e.state === "dead") continue;
      if (isStealthed(e)) continue; // can't taunt an enemy it can't see
      if (dist(unit.pos, e.pos) <= TAUNT_RADIUS) {
        pull(e, unit, TAUNT_SEC);
        taunted++;
      }
    }
    ctx.did?.("taunts", taunted);

    // Grant the Knight an absorb shield (overhealth) — scales a bit with how many
    // it pulled, so a big group taunt is rewarded with more protection. (Kept in
    // sync with the absorb numbers in the taunt_roar description in abilities.ts.)
    const whole = SHIELD + taunted * SHIELD_PER_FOE;
    const bubble = grownHeal(unit, VISAGE_IDS.has(unit.defId) ? whole / 3 : whole);
    unit.shieldHp = Math.max(unit.shieldHp, bubble);
    unit.shieldHpMax = Math.max(unit.shieldHpMax, unit.shieldHp);

    ctx.spawnVfx({
      kind: "shield_pop",
      pos: { x: unit.pos.x, y: unit.pos.y - 4 },
      life: secToTicks(0.6),
      maxLife: secToTicks(0.6),
      color: steadfast ? "#f0c96a" : "#cbd5e1",
    });
    return true;
  },

  // Intercept: off he goes (the engine's stepCharge carries him there).
  epicMove(unit, ctx, safe) {
    if (isSnared(unit)) return false;
    const foe = trouble(unit, ctx, safe);
    if (!foe) return false;
    unit.targetUid = foe.uid;
    unit.chargeTargetUid = foe.uid;
    unit.chargeTicks = secToTicks(RUN_SEC);
    unit.facing = foe.pos.x >= unit.pos.x ? 1 : -1;
    ctx.spawnFloatingText(unit, "Intercept!", "crit");
    return true;
  },

  // ... and there he is: the shield, in place of his next blow.
  onChargeContact(unit, foe, ctx) {
    ctx.dealDamage(foe, grownHit(unit, SLAM_DAMAGE), unit);
    if (unit.raised) unit.raised.slam = unit.attackCount;
    if (foe.state === "dead") return true;
    pull(foe, unit, HOLD_SEC);
    applyEffect(foe, makeEffect("stun", { source: unit.uid, durationSec: SLAM_DAZE_SEC }));
    unit.targetUid = foe.uid;
    return true;
  },

  // Oathkeeper.
  onAllyWouldDie(unit, ally, killer, blow, ctx) {
    if (unit.raised?.to !== "legendary" || unit.raised.spent.legendary) return null;
    if (!own(ally) || getKit(ally.defId)?.comesBack?.(ally)) return null;
    unit.raised.spent.legendary = true;
    applyEffect(ally, makeEffect("death_immune", { source: unit.uid, durationSec: OATH_SEC }));
    if (killer.team !== unit.team && targetable(killer)) pull(killer, unit, HOLD_SEC);
    ctx.spawnVfx({ kind: "oath", uid: ally.uid, pos: { x: ally.pos.x, y: ally.pos.y }, life: secToTicks(1.1), maxLife: secToTicks(1.1), color: "#285bab" });
    const cost = Math.min(blow, Math.floor(unit.maxHp * OATH_SHARE));
    ctx.spawnFloatingText(unit, `Oathkeeper! -${cost}`, "crit");
    return cost;
  },
};
