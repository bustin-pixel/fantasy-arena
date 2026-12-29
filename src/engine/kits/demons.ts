// The Fallen King's demons. None of them outlives him: when he falls, they go out.
//   Hellhound — past everybody else, at whoever heals or shoots from the back; only a
//     Taunt turns it round. The pack is after one and the same.
//   Cinder Imp — hovers, and throws fire. Nothing more.
//   Winged Fiend — picks somebody up and flies about with it (kits/wingedFiend).
import type { Unit } from "@/types";
import { getKit, type KitCtx, type UnitKit } from "./UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";

/** Its master is dead: so is it. */
export function goesOutWith(unit: Unit, ctx: KitCtx): boolean {
  if (!unit.master) return false;
  const by = ctx.unitsByUid.get(unit.master);
  if (by && by.state !== "dead") return false;
  unit.guarded = undefined;
  unit.shieldHp = 0;
  ctx.dealDamage(unit, unit.maxHp * 20, unit);
  return true;
}

/** Healers first, then whoever reaches farthest. */
function quarry(ctx: KitCtx): Unit | undefined {
  const rank = (e: Unit): number => {
    const role = getKit(e.defId)?.roleClass;
    return (SUMMONED_UNIT_IDS.has(e.defId) ? 0 : 4) + (role === "support" ? 2 : e.range > 80 ? 1 : 0);
  };
  return ctx.enemies
    .filter((e) => !e.growth && !e.turned && !e.effects.some((f) => f.type === "stealth"))
    .sort((a, b) => rank(b) - rank(a) || b.range - a.range || (a.uid < b.uid ? -1 : 1))[0];
}

export const hellhoundKit: UnitKit = {
  roleClass: "melee",
  onTick(unit, ctx) {
    if (goesOutWith(unit, ctx)) return;
    unit.hunts = quarry(ctx)?.uid;
  },
};

export const riftImpKit: UnitKit = {
  roleClass: "ranged",
  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },
};
