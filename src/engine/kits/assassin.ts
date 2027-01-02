// Assassin — a fragile backline burst diver:
//   Ambush — enters stealthed (opening stealth via onSpawn); its first strike out
//     of stealth stuns the victim 3s and reveals it (onBeforeAttack). One-time,
//     gated by ambushReady (set in createUnit for ability "ambush").
//   Vanish — (Rare) the first lethal blow doesn't kill: survive at 1 HP, untargetable
//     (stealth) + death-immune 2.5s to slip away (onWouldDie). Once per match.
//   Back to the Dark — (Epic) every kill hides it again, and the next strike is an Ambush once more.
//   Death Blow — (Legendary) whoever is in reach and has less than a fifth of its health left dies of
//     one crossed cut. Whoever cannot be moved (bosses, rares, the mimic) takes a triple blow instead.
//   Slippery — dodges half of all hits (kits/slippery.ts).
import type { KitCtx, UnitKit } from "./UnitKit";
import type { Unit } from "@/types";
import { MATCH_TIME_SEC, secToTicks } from "@/utils/constants";
import { applyEffect, isIncapacitated, isStealthed, makeEffect, unmoved } from "../StatusEffectSystem";
import { bodyDist } from "@/engine/Reach";
import { ABILITIES } from "@/data/abilities";
import { ownCast } from "./ground";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { rollDodge } from "./slippery";
import { rankedTicks, rankPower } from "../Growth";
import { knows, learned } from "@/data/promotions";

export const NEARLY_DEAD = 0.2;
const BLOW_REACH = 92;
const BLOWS = 3;
/** So long it is still bent over the cut. */
export const BLOW_TICKS = secToTicks(0.4);
const within = (unit: Unit, e: Unit): boolean => e.state !== "dead" && !e.growth && !isStealthed(e) && e.spreeTicks <= 0 && bodyDist(unit, e) <= BLOW_REACH;
const nearlyDead = (e: Unit): boolean => e.hp < e.maxHp * NEARLY_DEAD;
/** Whom: the one it is fighting first; nothing merely called up while that is all there is. */
function marked(unit: Unit, ctx: KitCtx): Unit | undefined {
  const all = ctx.enemies.filter((e) => within(unit, e) && nearlyDead(e));
  return all.find((e) => e.uid === unit.targetUid) ?? all.filter((e) => !SUMMONED_UNIT_IDS.has(e.defId)).sort((a, b) => b.hp - a.hp || (a.uid < b.uid ? -1 : 1))[0];
}
function cutDown(unit: Unit, ctx: KitCtx): void {
  const raised = unit.raised!;
  const was = ctx.unitsByUid.get(raised.blow!.uid);
  const foe = was && within(unit, was) ? was : marked(unit, ctx);
  raised.waits.legendary = foe ? rankedTicks(unit, ABILITIES.death_blow.cooldown) : secToTicks(1);
  unit.attackCooldown = Math.max(unit.attackCooldown, BLOW_TICKS);
  raised.blow = { uid: foe?.uid ?? raised.blow!.uid, x: foe?.pos.x ?? raised.blow!.x, y: foe?.pos.y ?? raised.blow!.y, left: BLOW_TICKS };
  if (!foe) return;
  ctx.spawnVfx({ kind: "slam", pos: { ...foe.pos }, to: { ...unit.pos }, life: secToTicks(0.4), maxLife: secToTicks(0.4), color: getUnitDef(unit.defId).accent, look: "death_blow", uid: foe.uid, fromUid: unit.uid });
  if (unmoved(foe) || !nearlyDead(foe)) return ctx.dealDamage(foe, Math.round(BLOWS * unit.damage * rankPower(unit)), unit);
  ctx.spawnFloatingText(foe, "Death Blow!", "crit");
  ctx.dealDamage(foe, foe.hp, unit, true);
}

export const assassinKit: UnitKit = {
  roleClass: "assassin",

  onSpawn(unit) {
    applyEffect(
      unit,
      makeEffect("stealth", { source: unit.uid, durationSec: MATCH_TIME_SEC })
    );
  },

  // (Stunned out of it, it lets go.)
  onTick(unit) {
    if (unit.raised?.blow && !unit.raised.blow.left && unit.castTicks <= 0) unit.raised.blow = undefined;
  },

  ownTurn(unit) {
    const blow = unit.raised?.blow;
    if (!blow?.left) return false;
    blow.left = isIncapacitated(unit) ? 0 : blow.left - 1;
    if (blow.left > 0) return true;
    unit.raised!.blow = undefined;
    return false;
  },

  onActTick(unit, ctx) {
    const { raised } = unit;
    if (!raised) return false;
    const foe = raised.blow && ctx.unitsByUid.get(raised.blow.uid);
    if (foe && foe.state !== "dead") [raised.blow!.x, raised.blow!.y] = [foe.pos.x, foe.pos.y];
    return ownCast(
      unit,
      "death_blow",
      0,
      () => {
        const on = marked(unit, ctx);
        if (on) raised.blow = { uid: on.uid, x: on.pos.x, y: on.pos.y, left: 0 };
        return !!on;
      },
      () => cutDown(unit, ctx)
    );
  },

  onKill(unit, _victim, ctx) {
    if (unit.state === "dead" || !learned(unit, "back_to_dark")) return;
    // (Two may fall at once: hidden is hidden.)
    if (unit.ambushReady && isStealthed(unit)) return;
    unit.ambushReady = true;
    unit.attackedByUid = null;
    applyEffect(unit, makeEffect("stealth", { source: unit.uid, durationSec: MATCH_TIME_SEC }));
    ctx.spawnFloatingText(unit, "Back to the Dark!", "heal");
    ctx.spawnVfx({ kind: "death", pos: { ...unit.pos }, life: secToTicks(0.5), maxLife: secToTicks(0.5), color: getUnitDef(unit.defId).accent, look: "rehide", uid: unit.uid });
  },

  onBeforeAttack(unit, target, ctx) {
    if (!unit.ambushReady) return;
    unit.ambushReady = false;
    ctx.did?.("ambushes");
    unit.effects = unit.effects.filter((e) => e.type !== "stealth");
    applyEffect(target, makeEffect("stun", { source: unit.uid, durationSec: 3 * rankPower(unit) }));
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: target.pos.x, y: target.pos.y },
      life: secToTicks(0.4),
      maxLife: secToTicks(0.4),
      color: getUnitDef(unit.defId).accent,
    });
  },

  // Slippery: half of all incoming hits miss (shared by the rogue family).
  onWouldTakeDamage(unit, _amount, _source, ctx) {
    return rollDodge(unit, ctx);
  },

  onWouldDie(unit, _source, ctx) {
    if (unit.vanishUsed || !knows(unit, "vanish")) return false;
    unit.vanishUsed = true;
    ctx.did?.("vanishes");
    unit.hp = 1;
    applyEffect(
      unit,
      makeEffect("death_immune", { source: unit.uid, durationSec: 2.5 })
    );
    applyEffect(
      unit,
      makeEffect("stealth", { source: unit.uid, durationSec: 2.5 })
    );
    unit.attackedByUid = null;
    ctx.spawnFloatingText(unit, "Vanish!", "heal");
    ctx.spawnVfx({
      kind: "death",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.5),
      maxLife: secToTicks(0.5),
      color: getUnitDef(unit.defId).accent,
    });
    return true;
  },
};
