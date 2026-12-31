// Berserker — a comeback bruiser that gets scarier as it's hurt:
//   Bloodrage    — damage + attack speed scale with missing HP (onTick, recomputed
//                  from base each tick so it applies even while stunned).
//   Cleave       — (Rare) its melee swing also hits every other enemy in reach (onAfterAttack).
//   Last Stand   — (Epic) once per life, a killing blow leaves it at 1 HP + death-immune 5s
//                  (onWouldDie; no stealth — it stays in the fight). It roars first
//                  (engine/CryFx), and nothing keeps it from that.
//   Undying Rage — (Legendary) for those five seconds every blow heals it for all it does
//                  (AbilitySystem `ownLifesteal`; what the Cleave strikes besides, here).
//   Bloodthirst  — a killing blow heals it 5% of max HP, per kill (onKill).
import type { UnitKit } from "./UnitKit";
import type { Unit } from "@/types";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { strikeDist } from "@/engine/Reach";
import { applyEffect, hasEffect, makeEffect } from "../StatusEffectSystem";
import { rankPower } from "../Growth";
import { knows, learned } from "@/data/promotions";

/** A swing through as many foes as this is one to remember. */
const WIDE = 3;
/** So long nothing can kill it, and so much of that it stands there and roars. */
export const STAND_SEC = 5;
export const RAGE_ROAR = secToTicks(0.6);

/** In the middle of its Last Stand, and every blow gives it life back. */
export const undying = (unit: Unit): boolean => !!unit.raised?.rage && learned(unit, "undying_rage");

export const berserkerKit: UnitKit = {
  roleClass: "melee",

  onTick(unit) {
    const def = getUnitDef(unit.defId);
    const missing = 1 - unit.hp / unit.maxHp; // 0 at full, ~1 near death
    // From the blow it came with: level, gear and a summoner's bonus are in that.
    unit.baseDamage ??= unit.damage;
    unit.damage = Math.round(unit.baseDamage * (1 + missing * 0.9 * rankPower(unit))); // up to +90% damage
    unit.attackSpeed = def.attackSpeed * (1 - missing * 0.4); // up to 40% faster
    if (unit.raised?.rage) unit.raised.rage--;
  },

  onWouldDie(unit, _source, ctx) {
    if (unit.lastStandUsed || !knows(unit, "last_stand")) return false;
    unit.lastStandUsed = true;
    ctx.did?.("lastStands");
    unit.hp = 1;
    applyEffect(
      unit,
      makeEffect("death_immune", { source: unit.uid, durationSec: STAND_SEC })
    );
    if (unit.raised) {
      unit.raised.rage = secToTicks(STAND_SEC);
      unit.raised.roars = RAGE_ROAR;
    }
    ctx.spawnFloatingText(unit, learned(unit, "undying_rage") ? "Undying Rage!" : "Last Stand!", "heal");
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.5),
      maxLife: secToTicks(0.5),
      color: getUnitDef(unit.defId).accent,
      ...(unit.raised ? { look: "last_stand" as const, uid: unit.uid } : {}),
    });
    return true;
  },

  // It stands there till the roar has rung out.
  ownTurn(unit) {
    if (!unit.raised?.roars) return false;
    unit.raised.roars--;
    return true;
  },

  onKill(source, _victim, ctx) {
    // Same round+clamp as the old direct write; runs through the HP funnel.
    if (hasEffect(source, "death_immune")) ctx.did?.("lastKills");
    ctx.heal(source, source.maxHp * 0.05);
  },

  onAfterAttack(unit, target, ctx) {
    if (!knows(unit, "cleave")) return;
    const reach = unit.range + unit.radius;
    let struck = 1;
    for (const e of ctx.enemies) {
      if (e === target) continue; // primary already took the hit
      if (strikeDist(unit, e) > reach) continue;
      struck++;
      ctx.dealDamage(e, unit.damage, unit);
      if (undying(unit)) ctx.heal(unit, unit.damage);
    }
    if (struck >= WIDE) ctx.did?.("cleaves");
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.3),
      maxLife: secToTicks(0.3),
      color: getUnitDef(unit.defId).accent,
    });
  },
};
