// Slippery — the rogue family's shared passive: a 50% chance to fully dodge any
// incoming hit. Used from `onWouldTakeDamage`, the HP funnel's full-negate veto,
// so it covers everything that deals damage (swings, arrows, spells, poison and
// burn ticks). It negates DAMAGE only: a stun, slow or poison riding on the hit
// still lands. Draws the seeded sim RNG, so replays stay byte-identical.
import type { Unit } from "@/types";
import type { KitCtx } from "./UnitKit";

export const DODGE_CHANCE = 0.5;

/** Roll the dodge. True = the hit misses entirely (and "Dodge!" is shown). */
export function rollDodge(unit: Unit, ctx: KitCtx): boolean {
  if (ctx.rng.next() >= DODGE_CHANCE) return false;
  ctx.did?.("dodges");
  ctx.spawnFloatingText(unit, "Dodge!", "heal");
  return true;
}
