// Units that are drawn from other strips than those under their own id.

import type { Unit } from "@/types";

/** Everything else a unit may turn into in a fight, for whoever loads pictures. */
export const OTHER_BODIES: Readonly<Record<string, readonly string[]>> = {
  abomination: ["abomination_sewn1", "abomination_sewn2", "sewn_limb_arm", "sewn_limb_hook", "sewn_limb_head", "sewn_limb_leg"],
  rune_golem: ["rune_golem_plates2", "rune_golem_plates1", "rune_golem_plates0"],
};

/** Whose strips its body is on: the Abomination wears what it has sewn on, and each
 *  of its pieces is a picture of its own. The Rune Golem goes without the plates that
 *  have burst (one that is put together again counts once it is most of one). */
export function bodyOf(unit: Unit): string {
  if (unit.limb) return `sewn_limb_${unit.limb}`;
  if (unit.defId === "rune_golem" && unit.plates !== undefined && unit.plates < 2.5) return `rune_golem_plates${Math.round(unit.plates)}`;
  return unit.defId === "abomination" && unit.bossStacks > 0 ? `abomination_sewn${Math.min(2, unit.bossStacks)}` : unit.defId;
}
