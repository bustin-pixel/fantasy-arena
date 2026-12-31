// Holy Knight (defId "holy_knight") — a frontline melee support. One mechanic:
//   Blessing — an instant pulse (8s cooldown) that grants an absorb shield + small
//              heal to itself and every ally within radius. The shield STACKS on
//              top of any existing absorb (the Knight's Taunt bubble, the Aegis
//              Knight's banked magic), capped per unit so a stack of shielders is
//              strong, not unkillable.
// Blessing has no cast time, so it fires through the instant-cast seam (fireAbility,
// gated on stun/silence exactly like the old tryCastAbility path). No defId gating.
import type { UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { grownHeal } from "../Growth";
import { knows } from "@/data/promotions";

const BLESSING_RADIUS = 180;
const SHIELD_GRANT = 40;
const SHIELD_CAP = 150; // per-unit absorb ceiling
const HEAL = 15;

export const holyKnightKit: UnitKit = {
  roleClass: "melee",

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
