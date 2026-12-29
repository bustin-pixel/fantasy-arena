// Berserker — a comeback bruiser that gets scarier as it's hurt. Four mechanics:
//   Bloodrage  — damage + attack speed scale with missing HP (onTick, recomputed
//                from base each tick so it applies even while stunned).
//   Last Stand — once per life, a killing blow leaves it at 1 HP + death-immune 5s
//                (onWouldDie; no stealth — it stays in the fight).
//   Bloodthirst— a killing blow heals it 5% of max HP, per kill (onKill).
//   Cleave     — its melee swing also hits every other enemy in reach (onAfterAttack).
import type { UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { strikeDist } from "@/engine/Reach";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { rankPower } from "../Growth";

export const berserkerKit: UnitKit = {
  roleClass: "melee",

  onTick(unit) {
    const def = getUnitDef(unit.defId);
    const missing = 1 - unit.hp / unit.maxHp; // 0 at full, ~1 near death
    // From the blow it came with: level, gear and a summoner's bonus are in that.
    unit.baseDamage ??= unit.damage;
    unit.damage = Math.round(unit.baseDamage * (1 + missing * 0.9 * rankPower(unit))); // up to +90% damage
    unit.attackSpeed = def.attackSpeed * (1 - missing * 0.4); // up to 40% faster
  },

  onWouldDie(unit, _source, ctx) {
    if (unit.lastStandUsed) return false;
    unit.lastStandUsed = true;
    unit.hp = 1;
    applyEffect(
      unit,
      makeEffect("death_immune", { source: unit.uid, durationSec: 5 })
    );
    ctx.spawnFloatingText(unit, "Last Stand!", "heal");
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.5),
      maxLife: secToTicks(0.5),
      color: getUnitDef(unit.defId).accent,
    });
    return true;
  },

  onKill(source, _victim, ctx) {
    // Same round+clamp as the old direct write; runs through the HP funnel.
    ctx.heal(source, source.maxHp * 0.05);
  },

  onAfterAttack(unit, target, ctx) {
    const reach = unit.range + unit.radius;
    for (const e of ctx.enemies) {
      if (e === target) continue; // primary already took the hit
      if (strikeDist(unit, e) <= reach) ctx.dealDamage(e, unit.damage, unit);
    }
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.3),
      maxLife: secToTicks(0.3),
      color: getUnitDef(unit.defId).accent,
    });
  },
};
