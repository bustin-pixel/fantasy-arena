// ============================================================================
// StatusEffectSystem
// A reusable framework for timed effects. The four spec'd effects (burn, slow,
// stun, shield) are implemented; haste, poison and silence are wired into the
// type system and apply/query helpers so future expansion needs no refactor.
//
// All durations are in TICKS. This system only mutates ActiveStatusEffect
// timers and applies DoT damage; movement/attack systems QUERY it for modifiers.
// ============================================================================

import type { ActiveStatusEffect, StatusEffectType, Unit } from "@/types";
import { RAGE } from "@/data/keys";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";

export interface StatusFactoryArgs {
  source: string;
  durationSec: number;
  magnitude?: number;
  damagePerTick?: number;
  healPerTick?: number;
  tickIntervalSec?: number;
  charges?: number;
  cold?: true;
  pin?: true;
  bleeds?: true;
  taps?: true;
  once?: true;
  need?: number;
  chains?: true;
}

/** Build (but do not yet attach) a status effect. */
export function makeEffect(
  type: StatusEffectType,
  args: StatusFactoryArgs
): ActiveStatusEffect {
  const ticks = secToTicks(args.durationSec);
  const tickInterval =
    args.tickIntervalSec != null ? secToTicks(args.tickIntervalSec) : undefined;
  return {
    type,
    ticksLeft: ticks,
    magnitude: args.magnitude,
    damagePerTick: args.damagePerTick,
    healPerTick: args.healPerTick,
    tickInterval,
    tickCountdown: tickInterval,
    charges: args.charges,
    ...(args.cold ? { cold: true } : {}),
    ...(args.pin ? { pin: true } : {}),
    ...(args.bleeds ? { bleeds: true } : {}),
    ...(args.taps ? { taps: true } : {}),
    ...(args.once ? { once: true } : {}),
    ...(args.need ? { need: args.need } : {}),
    ...(args.chains ? { chains: true } : {}),
    source: args.source,
  };
}

/** What keeps a unit from doing what it wants. */
const HOLDS: ReadonlySet<ActiveStatusEffect["type"]> = new Set(["stun", "slow", "fear", "polymorph", "silence", "snare"]);
/** In the middle of a Bladestorm (kits/warrior), or of a leap (kits/ogre), nothing holds, pushes or carries it off. */
export const unstoppable = (unit: Unit): boolean => (!!unit.raised?.storm || (unit.raised?.leap?.t ?? 0) >= LEAP_OFF) && unit.state !== "dead";
/** The Ogre is off the floor after so many ticks. */
export const LEAP_OFF = 7;
/** It cannot be pulled, thrown or carried off: whoever is made so, and for as long as it lasts a Bladestorm. */
export const unmoved = (unit: Unit): boolean => unstoppable(unit) || getUnitDef(unit.defId).immovable === true;

/** Immune to this affliction (data-driven: bosses and rares vs everything that holds a unit,
 *  the Aegis Knight vs burn/slow/poison). */
export function isWarded(unit: Unit, type: ActiveStatusEffect["type"]): boolean {
  const def = getUnitDef(unit.defId);
  return (unstoppable(unit) && HOLDS.has(type)) || def.wardedAgainst?.includes(type) === true || (!!unit.rare && def.rareWards?.includes(type) === true);
}

/** Attach an effect, merging with an existing one of the same type (refresh). */
export function applyEffect(unit: Unit, effect: ActiveStatusEffect): void {
  if (unit.state === "dead") return;
  // Warded units drop the afflictions they're immune to.
  if (isWarded(unit, effect.type)) {
    if (!effect.cold || !getUnitDef(unit.defId).feelsCold) return;
    // The chill alone: a slow that slows nothing, also where the frost came as a stun
    // (the Ice Mage's freeze).
    effect = { ...effect, type: "slow", magnitude: 0 };
  }
  const existing = unit.effects.find((e) => e.type === effect.type);
  if (existing) {
    // Refresh duration to the longer of the two; keep stronger magnitude.
    existing.ticksLeft = Math.max(existing.ticksLeft, effect.ticksLeft);
    if (effect.cold) existing.cold = true;
    if (effect.pin) existing.pin = true;
    if (effect.taps) existing.taps = true;
    if (effect.need) existing.need = effect.need;
    if (effect.chains) existing.chains = true;
    if (effect.magnitude != null) {
      existing.magnitude = Math.max(existing.magnitude ?? 0, effect.magnitude);
    }
    if (effect.piles != null) existing.piles = effect.piles;
    if (effect.charges != null) {
      existing.charges = (existing.charges ?? 0) + effect.charges;
    }
    if (effect.damagePerTick != null) {
      existing.damagePerTick = effect.damagePerTick;
      // (Poisoned and cut open at once, it shows what hurts it now.)
      if (effect.bleeds) existing.bleeds = true;
      else delete existing.bleeds;
      existing.tickInterval = effect.tickInterval;
      existing.tickCountdown = effect.tickInterval;
    }
    if (effect.healPerTick != null) {
      existing.healPerTick = effect.healPerTick;
      existing.tickInterval = effect.tickInterval;
      existing.tickCountdown = effect.tickInterval;
    }
  } else {
    unit.effects.push(effect);
  }
}

/** What it shows as over a unit, in its box and on its card. */
export const shownAs = (e: ActiveStatusEffect): StatusEffectType | "bleed" => (e.bleeds ? "bleed" : e.type);

export function hasEffect(unit: Unit, type: StatusEffectType): boolean {
  return unit.effects.some((e) => e.type === type);
}

export function getEffect(
  unit: Unit,
  type: StatusEffectType
): ActiveStatusEffect | undefined {
  return unit.effects.find((e) => e.type === type);
}

export function isStunned(unit: Unit): boolean {
  return hasEffect(unit, "stun");
}

export function isFeared(unit: Unit): boolean {
  return hasEffect(unit, "fear");
}

/** Turned into a harmless sheep — fully incapacitated (can't move, attack, cast). */
export function isPolymorphed(unit: Unit): boolean {
  return hasEffect(unit, "polymorph");
}

export function isSilenced(unit: Unit): boolean {
  return hasEffect(unit, "silence");
}

/** Can't take actions this tick — stunned, feared, or polymorphed. Mirrors the
 *  main tick loop's stun/fear/polymorph gates (silence only blocks casts, so it's
 *  excluded). Kits use this to suppress active upkeep (Raise Dead, Field Repairs,
 *  Hunter traps) while incapacitated, matching that post-gate behavior. */
export function isIncapacitated(unit: Unit): boolean {
  return isStunned(unit) || isFeared(unit) || isPolymorphed(unit);
}

/** Stealthed = invisible to enemies: untargetable AND ignored by reactive AI
 *  (kiting, Blink, taunt, fear). The canonical "you can't react to what you
 *  can't see" check. */
export function isStealthed(unit: Unit): boolean {
  return hasEffect(unit, "stealth");
}

/** Held by the feet: it stands where it is, and fights on. */
export function isSnared(unit: Unit): boolean {
  return hasEffect(unit, "snare");
}

/** An Orc's War Cry: so much faster in everything (kits/orc). */
const stirred = (unit: Unit): number => 1 + (getEffect(unit, "war_cry")?.magnitude ?? 0);

/** Movement multiplier from slow (and future haste). */
export function moveSpeedMultiplier(unit: Unit): number {
  if (isSnared(unit)) return 0;
  let mult = 1;
  const slow = getEffect(unit, "slow");
  if (slow?.magnitude) mult *= 1 - slow.magnitude;
  const haste = getEffect(unit, "haste");
  if (haste?.magnitude) mult *= 1 + haste.magnitude;
  mult *= stirred(unit);
  if (unit.raging) mult *= RAGE;
  return mult;
}

/** Attack-speed multiplier (slow lengthens cooldowns -> returns >1 delay). */
export function attackDelayMultiplier(unit: Unit): number {
  const slow = getEffect(unit, "slow");
  const rage = (unit.raging ? RAGE : 1) * stirred(unit);
  const warp = 1 + (getEffect(unit, "time_warp")?.magnitude ?? 0);
  if (slow?.magnitude) return 1 / (1 - slow.magnitude) / rage / warp;
  return 1 / rage / warp;
}

/**
 * Consume a shield charge if present. Returns true if the incoming hit was
 * fully blocked.
 */
export function tryConsumeShield(unit: Unit): boolean {
  const shield = getEffect(unit, "shield");
  if (shield && (shield.charges ?? 0) > 0) {
    shield.charges! -= 1;
    if (shield.charges! <= 0) {
      unit.effects = unit.effects.filter((e) => e !== shield);
    }
    return true;
  }
  return false;
}

export interface DotResult {
  unit: Unit;
  damage: number;
}
export interface HotResult {
  unit: Unit;
  amount: number;
}
export interface EffectTickResult {
  dots: DotResult[];
  hots: HotResult[];
}

/**
 * Advance all effect timers by one tick. Returns the DoT damage and HoT healing
 * to be applied by the CombatSystem (kept separate so all HP changes funnel
 * through dealDamage / heal in one place).
 */
export function tickEffects(units: Unit[]): EffectTickResult {
  const dots: DotResult[] = [];
  const hots: HotResult[] = [];
  for (const unit of units) {
    if (unit.state === "dead") continue;
    for (const effect of unit.effects) {
      effect.ticksLeft -= 1;
      if (
        (effect.damagePerTick != null || effect.healPerTick != null) &&
        effect.tickInterval != null &&
        effect.tickCountdown != null
      ) {
        effect.tickCountdown -= 1;
        if (effect.tickCountdown <= 0) {
          if (effect.damagePerTick != null) {
            dots.push({ unit, damage: effect.damagePerTick });
          }
          if (effect.healPerTick != null) {
            hots.push({ unit, amount: effect.healPerTick });
          }
          effect.tickCountdown = effect.tickInterval;
        }
      }
    }
    unit.effects = unit.effects.filter((e) => e.ticksLeft > 0);
  }
  return { dots, hots };
}
