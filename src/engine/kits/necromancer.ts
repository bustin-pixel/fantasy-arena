// Necromancer (defId "necromancer") — a legendary controller/summoner and the
// most bespoke caster: it juggles TWO casts on ONE cast bar, so it OWNS its cast
// pipeline (onActTick) rather than using the shared one. Raise Dead is a separate
// pre-gate passive (onTick).
//   Raise Dead — every 5s it raises two skeletons at once, one that fights hand to
//                hand and one with a bow (the user, 2027-01-01), onTick, synced to the
//                GLOBAL tick so every Necromancer raises in lockstep. Suppressed
//                while incapacitated (stun/fear/polymorph) — a balance dividend of
//                the seam: stun is now a real answer to the summon pressure.
//   Curse      — a heavy single-target DoT, saved for its long cooldown.
//   Terrify    — an AoE fear when Curse is on cooldown and a foe is in reach.
// Curse/Terrify share the cast bar. onActTick returns true so the engine bypasses
// its standard cast-handling chain and locks the unit while the cast is mid-flight
// (the seam derives "locked" from castTicks > 0).
import type { Unit } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import {
  abilityCastTimeTicks,
  abilityCooldownTicks,
  applyCurse,
  applyTerrify,
} from "../AbilitySystem";
import {
  isIncapacitated,
  isSilenced,
  isStealthed,
  isStunned,
  isWarded,
} from "../StatusEffectSystem";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { rankWait } from "../Growth";

const NECRO_FEAR_REACH = 210; // a foe must be roughly within Terrify's range to bother
const RAISE_INTERVAL_SEC = 5; // Raise Dead cadence
/** The one with the bow stands this far to the side, towards the middle of the field. */
const BOW_ASIDE = 30;
/** …and is up out of the ground before its first arrow (engine/SummonFx: the grave). */
const STANDS_SEC = 0.6;

const raisesNow = (unit: Unit, ctx: KitCtx): boolean =>
  !isIncapacitated(unit) && ctx.tick % secToTicks(RAISE_INTERVAL_SEC) === 0;

/** The one that fights hand to hand, a step in front. */
function raiseFighter(unit: Unit, ctx: KitCtx): void {
  ctx.spawnUnit("skeleton", unit.team, {
    x: unit.pos.x,
    y: unit.pos.y + (unit.team === "player" ? -24 : 24),
  });
}
function raiseBowman(unit: Unit, ctx: KitCtx): void {
  ctx.spawnUnit("raised_archer", unit.team, {
    x: unit.pos.x + (unit.pos.x > FIELD_WIDTH / 2 ? -BOW_ASIDE : BOW_ASIDE),
    y: unit.pos.y,
  }, (u) => {
    u.attackCooldown = u.swingEvery = secToTicks(STANDS_SEC);
  });
}

function hasFearTarget(unit: Unit, enemies: Unit[]): boolean {
  return enemies.some(
    (e) =>
      e.state !== "dead" &&
      !isStealthed(e) &&
      !isWarded(e, "fear") && // a boss would only shrug it off
      dist(unit.pos, e.pos) <= NECRO_FEAR_REACH
  );
}

// Replicates CombatSystem.transitionTo(unit, "casting") — the dead-guard matters
// (a Necromancer killed earlier this tick can still reach onActTick with a live
// target, and its state must stay "dead").
function lockCasting(unit: Unit): void {
  if (unit.state !== "dead") unit.state = "casting";
}

// The dual-cast pipeline (was CombatSystem.stepNecromancerCast). Mutates the
// shared cast-bar fields; the seam reads castTicks > 0 to decide whether the unit
// is locked this tick. Curse first (saved for its long cooldown), then Terrify.
function necroCast(unit: Unit, ctx: KitCtx): void {
  if (unit.castTicks > 0) {
    unit.castTicks--;
    if (unit.castTicks <= 0) {
      // Cast complete: Curse (a target is set) or Terrify (AoE, no target).
      if (unit.castTargetUid) applyCurse(ctx);
      else applyTerrify(ctx);
      unit.castTicksMax = 0;
      unit.castTargetUid = null;
    } else {
      lockCasting(unit);
    }
    return;
  }

  if (isStunned(unit) || isSilenced(unit)) return;
  const target = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : null;

  if (unit.curseCooldown <= 0 && target && target.state !== "dead") {
    unit.castTicks = abilityCastTimeTicks("curse");
    unit.castTicksMax = unit.castTicks;
    unit.castTargetUid = target.uid;
    unit.curseCooldown = Math.round(abilityCooldownTicks("curse") * rankWait(unit));
    lockCasting(unit);
    return;
  }
  if (unit.abilityCooldown <= 0 && hasFearTarget(unit, ctx.enemies)) {
    unit.castTicks = abilityCastTimeTicks("fear_aura");
    unit.castTicksMax = unit.castTicks;
    unit.castTargetUid = null; // AoE → Terrify on completion
    unit.abilityCooldown = Math.round(abilityCooldownTicks("fear_aura") * rankWait(unit));
    lockCasting(unit);
    return;
  }
}

export const necromancerKit: UnitKit = {
  roleClass: "ranged",

  // Raise Dead: every 5s, raise one of each beside the Necromancer, synced to the
  // GLOBAL tick (not a per-unit timer) so every Necromancer raises in lockstep.
  // Suppressed while incapacitated — a stunned/feared/sheeped Necromancer stops
  // raising. The summon cap still gates the flush: where there is room for one only,
  // it is the sort it has fewer of (whoever is asked for first gets the place).
  onTick(unit, ctx) {
    if (!raisesNow(unit, ctx)) return;
    const has = (defId: string): number => ctx.allies.filter((a) => a.defId === defId && a.spawnedBy === unit.uid).length;
    const both = has("raised_archer") < has("skeleton") ? [raiseBowman, raiseFighter] : [raiseFighter, raiseBowman];
    for (const raise of both) raise(unit, ctx);
  },

  // Owns the cast pipeline: run the dual Curse/Terrify cast bar and return true so
  // the engine bypasses its standard cast-handling chain (and locks the unit for
  // the tick when castTicks > 0).
  onActTick(unit, ctx) {
    necroCast(unit, ctx);
    return true;
  },
};

/** The Lich's: he raises them one at a time, as he always has. */
export const lichKit: UnitKit = {
  ...necromancerKit,
  onTick(unit, ctx) {
    if (raisesNow(unit, ctx)) raiseFighter(unit, ctx);
  },
};
