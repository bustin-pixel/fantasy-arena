// Rogue — a fast stealth skirmisher. Enters stealthed (onSpawn), reveals on its
// first strike (onBeforeAttack), and envenoms every melee hit with a short,
// fast-ticking poison that refreshes (never stacks) so it keeps damaging between
// its quick swings (onAfterAttack). Its `venom` ability slot is a passive (no
// active cast), so the cast pipeline leaves it alone. Dodges half of all hits
// (Slippery, kits/slippery.ts).
//   Deep Poison (Epic) — every stab puts more in the wound, up to five times.
//   Toxic Cloud (Legendary) — it throws a flask where they stand thickest; the cloud that comes out
//                 of it poisons whoever is in it.
import type { UnitKit } from "./UnitKit";
import type { Unit } from "@/types";
import { MATCH_TIME_SEC, secToTicks } from "@/utils/constants";
import { applyEffect, getEffect, hasEffect, makeEffect } from "../StatusEffectSystem";
import { thickest } from "../BossMoves";
import { lay, ownCast, stepPatch } from "./ground";
import { rollDodge } from "./slippery";
import { grownHit } from "../Growth";
import { getUnitDef } from "@/data/units";
import { learned } from "@/data/promotions";

/** Quick Hands: a third faster at somebody who is poisoned already. */
const QUICK = 1 / (1 + 1 / 3);

/** What a poison does, and how much more with every pile of it. */
const VENOM = 3;
const DEEPER = 2;
export const MOST_PILES = 5;
export const GAS_R = 92;
const GAS_SEC = 6;
const THROWN = 270;
/** So many ticks the flask flies. */
export const FLASK_TICKS = secToTicks(0.4);

function envenom(unit: Unit, target: Unit, more: number): void {
  const deep = learned(unit, "deep_poison");
  const piles = deep ? Math.min(MOST_PILES, (getEffect(target, "poison")?.piles ?? 0) + more) : 1;
  const poison = makeEffect("poison", { source: unit.uid, durationSec: 3, damagePerTick: grownHit(unit, VENOM + DEEPER * (Math.max(1, piles) - 1)), tickIntervalSec: 0.5 });
  if (deep) poison.piles = Math.max(1, piles);
  applyEffect(target, poison);
}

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
    envenom(unit, target, 1);
  },

  onTick(unit, ctx) {
    const { raised } = unit;
    if (!raised) return;
    if (raised.flask && ++raised.flask.t >= FLASK_TICKS) {
      lay(unit, "toxic_cloud", raised.flask.to, GAS_R, GAS_SEC);
      raised.flask = undefined;
    }
    stepPatch(unit, ctx, secToTicks(0.5), (p, foes) => {
      // (In the cloud it gets deeper too, only slower.)
      for (const e of foes) envenom(unit, e, (p.all - p.left) % secToTicks(1) === 0 ? 1 : 0);
    });
  },

  onActTick(unit, ctx) {
    const at = () => thickest(unit, ctx.enemies, THROWN, GAS_R);
    return ownCast(unit, "toxic_cloud", 3, () => !!at(), () => {
      const foe = at();
      if (!foe) return;
      unit.raised!.flask = { from: { ...unit.pos }, to: { ...foe.pos }, t: 0 };
      ctx.spawnFloatingText(unit, "Toxic Cloud!", "crit");
    });
  },
};
