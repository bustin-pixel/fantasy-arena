// Ice Mage (defId "ice_mage") — a ranged control caster:
//   Frost Blast — a 0.8s cast (fireAbility) that hurls a frost projectile at its
//                 current target; on impact (resolved in the shared projectile
//                 resolver, keyed on the "frost_blast" tag) it deals damage and
//                 SLOWS the target.
//   Frostbite   — (Rare) every 2nd basic attack freezes the target (a 2s stun). That
//                 rider is pure DATA on the UnitDef (`basicShotRider`), not code —
//                 see performBasicAttack / stepProjectiles.
//   Ice Shield  — (Epic) ice round itself: it soaks blows, and whoever strikes the mage while it
//                 holds is slowed.
//   Blizzard    — (Legendary) a snowstorm over half the field: it hurts and slows, and at its end
//                 whoever is still in it freezes.
import type { UnitKit } from "./UnitKit";
import { learned } from "@/data/promotions";
import { secToTicks } from "@/utils/constants";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { thickest } from "../BossMoves";
import { grownHeal } from "../Growth";
import { lay, ownCast, stepPatch } from "./ground";
import { getUnitDef } from "@/data/units";
import { grownHit } from "../Growth";

const ICE = 50;
export const ICE_SEC = 10;
/** Somebody has to be this near, or it is hurt already. */
const ICE_NEAR = 170;
export const STORM_R = 145;
const STORM_SEC = 5;
const STORM_HIT = 3;
const FROZEN_SEC = 2;

export const iceMageKit: UnitKit = {
  roleClass: "ranged",

  onTick(unit, ctx) {
    const { raised } = unit;
    if (!raised) return;
    if (raised.ice && (unit.shieldHp <= 0 || --raised.ice <= 0)) raised.ice = undefined;
    stepPatch(
      unit,
      ctx,
      secToTicks(0.5),
      (_, foes) => {
        for (const e of foes) {
          ctx.dealDamage(e, grownHit(unit, STORM_HIT), unit);
          applyEffect(e, makeEffect("slow", { source: unit.uid, durationSec: 1, magnitude: 0.4, cold: true }));
        }
      },
      (_, foes) => {
        for (const e of foes) {
          applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: FROZEN_SEC, cold: true }));
          ctx.spawnVfx({ kind: "frost", pos: { ...e.pos }, life: secToTicks(FROZEN_SEC), maxLife: secToTicks(FROZEN_SEC), color: "#bae6fd", look: "frozen", uid: e.uid });
        }
      }
    );
  },

  epicMove(unit, ctx) {
    if (unit.raised!.ice || (unit.hp >= unit.maxHp * 0.7 && !ctx.enemies.some((e) => e.state !== "dead" && e.targetUid === unit.uid && Math.hypot(e.pos.x - unit.pos.x, e.pos.y - unit.pos.y) <= ICE_NEAR))) return false;
    unit.shieldHp = Math.max(unit.shieldHp, grownHeal(unit, ICE));
    unit.shieldHpMax = Math.max(unit.shieldHpMax, unit.shieldHp);
    unit.raised!.ice = secToTicks(ICE_SEC);
    ctx.spawnFloatingText(unit, "Ice Shield!", "heal");
    ctx.spawnVfx({ kind: "frost", pos: { ...unit.pos }, life: secToTicks(0.5), maxLife: secToTicks(0.5), color: "#bae6fd", look: "ice_shield", uid: unit.uid });
    return true;
  },
  epicAtOnce: true,

  modifyIncomingDamage(unit, amount, source) {
    if (unit.raised?.ice && source && source.team !== unit.team) applyEffect(source, makeEffect("slow", { source: unit.uid, durationSec: 2, magnitude: 0.4, cold: true }));
    return amount;
  },

  onActTick(unit, ctx) {
    const over = () => thickest(unit, ctx.enemies, 520, STORM_R);
    return ownCast(unit, "blizzard", 3, () => !!over(), () => {
      const at = over();
      if (!at) return;
      lay(unit, "blizzard", at.pos, STORM_R, STORM_SEC);
      ctx.spawnFloatingText(unit, "Blizzard!", "crit");
    });
  },

  // Fired on cast completion: hurl a frost blast at the current target.
  fireAbility(ctx) {
    const { unit, unitsByUid } = ctx;
    const target = unit.targetUid ? unitsByUid.get(unit.targetUid) : null;
    if (!target || target.state === "dead") return false;

    ctx.spawnProjectile({
      pos: { x: unit.pos.x, y: unit.pos.y },
      target: { x: target.pos.x, y: target.pos.y },
      targetUid: target.uid,
      speed: 320,
      damage: grownHit(unit, 20),
      team: unit.team,
      sourceUid: unit.uid,
      ability: "frost_blast",
      color: getUnitDef(unit.defId).accent,
      angle: 0,
    });
    return true;
  },
};
