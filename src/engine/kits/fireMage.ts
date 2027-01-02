// Fire Mage (defId "fire_mage") — a ranged DoT caster:
//   Fireball — a 0.8s cast (fireAbility) that lobs a pure-burst fire projectile at
//              its current target; the impact resolves in the shared projectile
//              resolver (AbilitySystem.onProjectileHit, keyed on the "fireball"
//              tag, like the Arcane Barrage missiles).
//   Kindling — (Rare) every 3rd basic attack ignites the target (Burn). That rider is
//              pure DATA on the UnitDef (`basicShotRider`), not code — see
//              performBasicAttack / stepProjectiles.
//   Blast    — (Epic) the Fireball bursts: half of it for everybody beside its target.
//   Out of the Ashes — (Legendary) once a fight the blow that would kill it burns it down; it lies
//              there as ashes, nobody can touch it, and it stands up out of the flames again.
import type { UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { learned } from "@/data/promotions";
import { secToTicks } from "@/utils/constants";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { inMark } from "../BossMoves";
import { grownHit } from "../Growth";

export const BLAST_R = 105;
/** Out of the Ashes, in ticks: it is down, the flames shoot up, it stands again. */
export const ASHES = { down: 12, burst: 30, over: 44 } as const;
export const REBIRTH_R = 120;
const REBIRTH_HP = 0.5;

export const fireMageKit: UnitKit = {
  roleClass: "ranged",

  // Fired on cast completion: lob a fireball at the current target.
  fireAbility(ctx) {
    const { unit, unitsByUid } = ctx;
    const target = unit.targetUid ? unitsByUid.get(unit.targetUid) : null;
    if (!target || target.state === "dead") return false;

    ctx.spawnProjectile({
      pos: { x: unit.pos.x, y: unit.pos.y },
      target: { x: target.pos.x, y: target.pos.y },
      targetUid: target.uid,
      speed: 300,
      damage: grownHit(unit, 25),
      team: unit.team,
      sourceUid: unit.uid,
      ability: "fireball",
      color: getUnitDef(unit.defId).accent,
      angle: 0,
    });
    return true;
  },

  afterSpell(unit, target, proj, ctx) {
    if (proj.ability !== "fireball" || !learned(unit, "blast")) return;
    for (const e of ctx.enemies) if (e !== target && e.state !== "dead" && inMark({ pos: target.pos, r: BLAST_R }, e.pos)) ctx.dealDamage(e, Math.round(proj.damage / 2), unit);
    ctx.spawnVfx({ kind: "burn_burst", pos: { ...target.pos }, life: secToTicks(0.5), maxLife: secToTicks(0.5), color: proj.color, look: "blast", uid: target.uid, r: BLAST_R });
  },

  onWouldDie(unit, _source, ctx) {
    if (!unit.raised || unit.raised.spent.legendary || !learned(unit, "out_of_ashes")) return false;
    unit.raised.spent.legendary = true;
    unit.raised.ashes = 0;
    unit.hp = 1;
    unit.effects = [];
    unit.castTicks = unit.castTicksMax = 0;
    applyEffect(unit, makeEffect("death_immune", { source: unit.uid, durationSec: ASHES.over / secToTicks(1) }));
    ctx.spawnFloatingText(unit, "Out of the Ashes!", "crit");
    return true;
  },

  ownTurn(unit, ctx) {
    const { raised } = unit;
    if (raised?.ashes === undefined) return false;
    raised.ashes++;
    if (raised.ashes === ASHES.burst) {
      ctx.heal(unit, unit.maxHp * REBIRTH_HP);
      for (const e of ctx.enemies) {
        if (e.state === "dead" || !inMark({ pos: unit.pos, r: REBIRTH_R }, e.pos)) continue;
        ctx.dealDamage(e, grownHit(unit, 30), unit);
        applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 3, damagePerTick: grownHit(unit, 7), tickIntervalSec: 1 }));
      }
      ctx.spawnVfx({ kind: "burn_burst", pos: { ...unit.pos }, life: secToTicks(0.7), maxLife: secToTicks(0.7), color: getUnitDef(unit.defId).accent, look: "rebirth", uid: unit.uid, r: REBIRTH_R });
    }
    if (raised.ashes >= ASHES.over) raised.ashes = undefined;
    return true;
  },
};
