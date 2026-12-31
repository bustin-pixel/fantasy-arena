// Rogue — a fast stealth skirmisher. Enters stealthed (onSpawn), reveals on its
// first strike (onBeforeAttack), and envenoms every melee hit with a short,
// fast-ticking poison that refreshes (never stacks) so it keeps damaging between
// its quick swings (onAfterAttack). Its `venom` ability slot is a passive (no
// active cast), so the cast pipeline leaves it alone. Dodges half of all hits
// (Slippery, kits/slippery.ts).
import type { UnitKit } from "./UnitKit";
import { MATCH_TIME_SEC } from "@/utils/constants";
import { applyEffect, hasEffect, makeEffect } from "../StatusEffectSystem";
import { rollDodge } from "./slippery";
import { grownHit } from "../Growth";
import { getUnitDef } from "@/data/units";
import { learned } from "@/data/promotions";

/** Quick Hands: a third faster at somebody who is poisoned already. */
const QUICK = 1 / (1 + 1 / 3);

export const rogueKit: UnitKit = {
  roleClass: "melee",

  onSpawn(unit) {
    applyEffect(
      unit,
      makeEffect("stealth", { source: unit.uid, durationSec: MATCH_TIME_SEC })
    );
  },

  onBeforeAttack(unit) {
    // Reveal on the strike (a no-op once already revealed).
    unit.effects = unit.effects.filter((e) => e.type !== "stealth");
  },

  // Slippery: half of all incoming hits miss (shared by the rogue family).
  onWouldTakeDamage(unit, _amount, _source, ctx) {
    return rollDodge(unit, ctx);
  },

  onAfterAttack(unit, target, ctx) {
    // How long until the next one: by what this one found.
    unit.attackSpeed = getUnitDef(unit.defId).attackSpeed * (learned(unit, "quick_hands") && hasEffect(target, "poison") ? QUICK : 1);
    if (!hasEffect(target, "poison")) ctx.did?.("poisons");
    applyEffect(
      target,
      makeEffect("poison", {
        source: unit.uid,
        durationSec: 3,
        damagePerTick: grownHit(unit, 3),
        tickIntervalSec: 0.5,
      })
    );
  },
};
