// Holy Knight (defId "holy_knight") — a frontline melee support:
//   Blessing — an instant pulse (8s cooldown) that grants an absorb shield + small
//              heal to itself and every ally within radius. The shield STACKS on
//              top of any existing absorb (the Knight's Taunt bubble, the Aegis
//              Knight's banked magic), capped per unit so a stack of shielders is
//              strong, not unkillable.
// Blessing has no cast time, so it fires through the instant-cast seam (fireAbility,
// gated on stun/silence exactly like the old tryCastAbility path). No defId gating.
//   Bulwark of Faith (Rare) — that it stacks.
//   Cleansing (Epic) — the Blessing also takes off fire, poison, slowness and fear.
//   Holy Ground (Legendary) — it drives its weapon into the floor; round it the floor glows, friends on
//              it heal and foes on it burn.
import type { UnitKit } from "./UnitKit";
import type { StatusEffectType } from "@/types";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { lay, onPatch, ownCast, stepPatch } from "./ground";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { grownHeal, grownHit } from "../Growth";
import { knows, learned } from "@/data/promotions";

const BLESSING_RADIUS = 180;
const SHIELD_GRANT = 40;
const SHIELD_CAP = 150; // per-unit absorb ceiling
const HEAL = 15;

/** What a Cleansing takes off. */
const ILLS: ReadonlySet<StatusEffectType> = new Set(["burn", "poison", "slow", "fear"]);
export const HOLY_R = 135;
const HOLY_SEC = 8;
const HOLY_HEAL = 5;
const HOLY_BURN = 5;

export const holyKnightKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    stepPatch(unit, ctx, secToTicks(1), (p, foes) => {
      for (const a of [unit, ...ctx.allies]) if (onPatch(p, a)) ctx.heal(a, grownHeal(unit, HOLY_HEAL));
      for (const e of foes) applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 1.5, damagePerTick: grownHit(unit, HOLY_BURN), tickIntervalSec: 1 }));
    });
  },

  onActTick(unit, ctx) {
    return ownCast(unit, "holy_ground", 3, () => ctx.enemies.some((e) => e.state !== "dead" && !e.growth && dist(unit.pos, e.pos) <= HOLY_R - 20), () => {
      lay(unit, "holy_ground", unit.pos, HOLY_R, HOLY_SEC);
      ctx.spawnFloatingText(unit, "Holy Ground!", "crit");
    });
  },

  fireAbility(ctx) {
    const { unit, allies } = ctx;
    const blessed = [unit, ...allies].filter(
      (u) => u.state !== "dead" && dist(unit.pos, u.pos) <= BLESSING_RADIUS
    );

    const piles = knows(unit, "bulwark_of_faith");
    ctx.did?.("blessings", blessed.length);
    for (const ally of blessed) {
      const grant = grownHeal(unit, SHIELD_GRANT);
      // On top of whatever shield is there, once it has the Bulwark; until then the bigger counts.
      ally.shieldHp = piles ? Math.min(grownHeal(unit, SHIELD_CAP), ally.shieldHp + grant) : Math.max(ally.shieldHp, grant);
      ally.shieldHpMax = Math.max(ally.shieldHpMax, ally.shieldHp);
      ctx.heal(ally, grownHeal(unit, HEAL));
      if (learned(unit, "cleansing") && ally.effects.some((e) => ILLS.has(e.type))) {
        ally.effects = ally.effects.filter((e) => !ILLS.has(e.type));
        ctx.spawnVfx({ kind: "shield_pop", pos: { ...ally.pos }, life: secToTicks(0.7), maxLife: secToTicks(0.7), color: "#fde68a", look: "cleansed", uid: ally.uid });
      }
      ctx.spawnVfx({
        kind: "shield_pop",
        pos: { x: ally.pos.x, y: ally.pos.y - 4 },
        life: secToTicks(0.5),
        maxLife: secToTicks(0.5),
        color: getUnitDef(unit.defId).accent,
        look: "heal",
        uid: ally.uid,
        fromUid: unit.uid,
      });
    }
    return true;
  },
};
