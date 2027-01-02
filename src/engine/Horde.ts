// ============================================================================
// Horde - what a wave of Endless makes of its monsters.
//
// Endless has no monster levels: a wave multiplies the level 1 row (data/endless). Whatever
// one of them calls up, grows or falls to pieces into is as strong as the wave too, and so is
// every flat number of its moves (engine/Growth): a cage takes as long to cut open there as in the
// dungeon, and a pool of acid hurts as much.
// ============================================================================
import type { Horde, Unit } from "@/types";

export function harden(unit: Unit, horde: Horde): void {
  unit.horde = horde;
  unit.maxHp = unit.hp = Math.max(1, Math.round(unit.maxHp * horde.hp));
  unit.damage = Math.round(unit.damage * horde.dmg);
  // Most of a deep monster's toughness is what it shrugs off, so that the bar stays readable
  // (endlessWaveToughness). Mitigated this heavily, rounded damage would round to nothing: see the
  // carry note in dealDamage. Set together with the mitigation, always.
  unit.damageTakenMult = horde.taken;
  unit.carryDamage = true;
}
/** Somebody called up by `by`: before its own first touches, which may set its life in parts of his. */
export function joins(unit: Unit, by: Unit | undefined): void {
  if (by?.horde && by.team === unit.team) harden(unit, by.horde);
}
