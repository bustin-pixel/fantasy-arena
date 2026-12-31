// Orc (defId "orc") — a melee gap-closer.
//   Lifesteal (Rare) — its blows heal it (data/units, AbilitySystem `ownLifesteal`).
//   Thick Skin (Epic) — the more foes stand close about it, the less every blow does.
//   Execute (Epic) — a foe in reach that is below a quarter of its health: it lifts an axe
//            of light over it and ends it. Bosses, rares and whatever else cannot be moved
//            take a triple blow instead (drawn by engine/AxeFx).
//   War Cry (Legendary) — it roars, and for a while everybody on its side moves and
//            strikes a quarter faster, and its own blows heal it for all they do
//            (the `war_cry` effect: StatusEffectSystem, drawn by engine/CryFx).
// From the start:
//   Charge — an instant ability (7s cooldown): when its target is out of melee
//            reach it commits to a fast RUSH (not a teleport), and on contact SLAMS
//            for bonus damage + a short stagger (stun). fireAbility only ARMS the
//            rush (locks chargeTargetUid + chargeTicks); the engine's stepCharge
//            drives the dash tick by tick, and onChargeContact resolves the slam.
// The dash driver stays engine plumbing (field-gated on chargeTicks, like the
// Arcane Barrage streamer) — the kit only arms it and defines the contact effect.
import type { KitCtx, UnitKit } from "./UnitKit";
import type { Unit } from "@/types";
import { ABILITIES } from "@/data/abilities";
import { learned } from "@/data/promotions";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { applyEffect, isIncapacitated, isSilenced, isStealthed, makeEffect, unmoved } from "../StatusEffectSystem";
import { abilityCastTimeTicks } from "../AbilitySystem";
import { bodyDist } from "@/engine/Reach";
import { grownHit, rankedTicks, rankPower } from "../Growth";

const CHARGE_SLAM_DAMAGE = 22;
const CHARGE_STUN_SEC = 0.8;

/** Thick Skin: whoever is this close counts, each takes so much off a blow, and so many at most. */
const CLOSE = 110;
export const SKIN = 0.1;
export const SKIN_MOST = 4;

/** War Cry: how much faster, for how long; how near a foe has to be before it is worth it, and how long it
 *  stands there roaring once it has begun. */
const CRY = 0.25;
export const CRY_SEC = 5;
const CRY_FROM = 150;
export const ROAR_TICKS = secToTicks(0.5);

/** Execute: how little of its health a foe has left, how far he reaches with that axe, how many of his blows
 *  it is worth to somebody it cannot end, and how long he is bent over it. */
export const DOOMED = 0.25;
const AXE_REACH = 100;
export const AXE_BLOWS = 3;
export const AXE_TICKS = secToTicks(0.65);

const doomed = (e: Unit): boolean => e.hp < e.maxHp * DOOMED;
const inReach = (unit: Unit, e: Unit): boolean => e.state !== "dead" && !e.growth && !isStealthed(e) && e.spreeTicks <= 0 && bodyDist(unit, e) <= AXE_REACH;
/** Whom: the one it is fighting, or else the strongest of those who are close to it; never something called up
 *  while there is only that. */
function condemned(unit: Unit, ctx: KitCtx): Unit | undefined {
  const all = ctx.enemies.filter((e) => inReach(unit, e) && doomed(e));
  return all.find((e) => e.uid === unit.targetUid) ?? all.filter((e) => !SUMMONED_UNIT_IDS.has(e.defId)).sort((a, b) => b.hp - a.hp || (a.uid < b.uid ? -1 : 1))[0];
}
function strikeOff(unit: Unit, ctx: KitCtx): void {
  const raised = unit.raised!;
  const was = ctx.unitsByUid.get(raised.axe!.uid);
  const foe = was && inReach(unit, was) ? was : condemned(unit, ctx);
  // (Somebody else was quicker: only the floor feels it, and it may try again soon.)
  raised.waits.epic = foe ? rankedTicks(unit, ABILITIES.execute.cooldown) : secToTicks(1);
  unit.attackCooldown = Math.max(unit.attackCooldown, AXE_TICKS);
  raised.axe = { uid: foe?.uid ?? raised.axe!.uid, x: foe?.pos.x ?? raised.axe!.x, y: foe?.pos.y ?? raised.axe!.y, left: AXE_TICKS };
  if (!foe) return;
  // (Healed in the meantime, it is as good as any other blow.)
  if (unmoved(foe) || !doomed(foe)) return ctx.dealDamage(foe, Math.round(AXE_BLOWS * unit.damage * rankPower(unit)), unit);
  ctx.spawnFloatingText(foe, "Execute!", "crit");
  ctx.dealDamage(foe, foe.hp, unit, true);
}

function cry(unit: Unit, ctx: KitCtx): void {
  for (const a of [unit, ...ctx.allies]) if (!a.growth) applyEffect(a, makeEffect("war_cry", { source: unit.uid, durationSec: CRY_SEC, magnitude: CRY }));
  ctx.spawnFloatingText(unit, "War Cry!", "crit");
}

export const orcKit: UnitKit = {
  roleClass: "melee",

  // Thick Skin.
  onTick(unit, ctx) {
    // (Stunned out of it, the light goes out.)
    if (unit.raised?.axe && !unit.raised.axe.left && unit.castTicks <= 0) unit.raised.axe = undefined;
    if (learned(unit, "thick_skin")) unit.raised!.skin = Math.min(SKIN_MOST, ctx.enemies.filter((e) => e.state !== "dead" && !e.growth && bodyDist(e, unit) <= CLOSE).length);
  },
  modifyIncomingDamage: (unit, amount) => amount * (1 - SKIN * (unit.raised?.skin ?? 0)),

  // Execute, as soon as there is somebody for it; War Cry, as soon as somebody is near. (Stunned out of
  // either, it begins again.)
  onActTick(unit, ctx) {
    const { raised } = unit;
    if (!raised || unit.state === "dead") return false;
    if (raised.casts && unit.castTicks > 0) {
      unit.state = "casting";
      const foe = raised.axe && ctx.unitsByUid.get(raised.axe.uid);
      if (foe && foe.state !== "dead") [raised.axe!.x, raised.axe!.y] = [foe.pos.x, foe.pos.y];
      if (--unit.castTicks > 0) return true;
      const what = raised.casts;
      raised.casts = undefined;
      unit.castTicksMax = 0;
      if (what === "execute") {
        strikeOff(unit, ctx);
        return true;
      }
      raised.waits.legendary = rankedTicks(unit, ABILITIES.war_cry.cooldown);
      raised.roars = ROAR_TICKS;
      cry(unit, ctx);
      return true;
    }
    raised.casts = undefined;
    if (unit.castTicks > 0 || isIncapacitated(unit) || isSilenced(unit)) return false;
    const begin = (what: "execute" | "war_cry"): true => {
      raised.casts = what;
      unit.castTicks = unit.castTicksMax = abilityCastTimeTicks(what);
      unit.castTargetUid = null;
      unit.state = "casting";
      return true;
    };
    const foe = learned(unit, "execute") && !raised.waits.epic && unit.chargeTicks <= 0 ? condemned(unit, ctx) : undefined;
    if (foe) {
      raised.axe = { uid: foe.uid, x: foe.pos.x, y: foe.pos.y, left: 0 };
      unit.facing = foe.pos.x >= unit.pos.x ? 1 : -1;
      return begin("execute");
    }
    if (!learned(unit, "war_cry") || raised.waits.legendary) return false;
    if (!ctx.enemies.some((e) => e.state !== "dead" && !e.growth && dist(unit.pos, e.pos) <= CRY_FROM)) return false;
    return begin("war_cry");
  },
  // It stands there till the roar has rung out, or the axe is free again.
  ownTurn(unit) {
    const { raised } = unit;
    if (raised?.axe?.left) {
      raised.axe.left = isIncapacitated(unit) ? 0 : raised.axe.left - 1;
      if (raised.axe.left > 0) return true;
      raised.axe = undefined;
    }
    if (!raised?.roars) return false;
    raised.roars = isIncapacitated(unit) ? 0 : raised.roars - 1;
    return raised.roars > 0;
  },

  // Arm the rush when the target is far enough to be worth charging.
  fireAbility(ctx) {
    const { unit, unitsByUid } = ctx;
    const target = unit.targetUid ? unitsByUid.get(unit.targetUid) : null;
    if (!target || target.state === "dead") return false;

    const d = dist(unit.pos, target.pos);
    // Only worth charging if there's real distance to cover.
    if (d < unit.range + unit.radius + 40) return false;

    unit.chargeTargetUid = target.uid;
    unit.chargeTicks = secToTicks(1.5); // safety cap so a charge that misses ends
    unit.facing = target.pos.x >= unit.pos.x ? 1 : -1;
    ctx.spawnVfx({
      kind: "frost",
      pos: { x: unit.pos.x, y: unit.pos.y }, // dust kick-up at the orc's feet
      life: secToTicks(0.25),
      maxLife: secToTicks(0.25),
      color: getUnitDef(unit.defId).accent,
    });
    return true;
  },

  // On contact: slam for bonus damage + a short stagger.
  onChargeContact(unit, target, ctx) {
    ctx.did?.("charges");
    ctx.dealDamage(target, grownHit(unit, CHARGE_SLAM_DAMAGE), unit);
    applyEffect(
      target,
      makeEffect("stun", { source: unit.uid, durationSec: CHARGE_STUN_SEC })
    );
  },
};
