// Units that are drawn from other strips than those under their own id.

import type { Unit } from "@/types";

/** Everything else a unit may turn into in a fight, for whoever loads pictures. */
export const OTHER_BODIES: Readonly<Record<string, readonly string[]>> = {
  abomination: ["abomination_sewn1", "abomination_sewn2", "sewn_limb_arm", "sewn_limb_hook", "sewn_limb_head", "sewn_limb_leg"],
  eclipse_warden: ["eclipse_warden_light", "eclipse_warden_dark", "eclipse_warden_both"],
  // (The dead who sing for him.)
  fallen_seraph: ["grave_chorister"],
  rune_golem: ["rune_golem_plates2", "rune_golem_plates1", "rune_golem_plates0"],
};

/** Whose strips its body is on: the Abomination wears what it has sewn on, and each
 *  of its pieces is a picture of its own. The Eclipse Warden comes apart into a golden and
 *  a violet one, and the last of the two is half the one, half the other. The Rune Golem
 *  goes without the plates that have burst (one that is put together again counts once it
 *  is most of one). */
export function bodyOf(unit: Unit): string {
  if (unit.warden?.half) return `eclipse_warden_${unit.warden.half}`;
  if (unit.limb) return `sewn_limb_${unit.limb}`;
  if (unit.defId === "rune_golem" && unit.plates !== undefined && unit.plates < 2.5) return `rune_golem_plates${Math.round(unit.plates)}`;
  return unit.defId === "abomination" && unit.bossStacks > 0 ? `abomination_sewn${Math.min(2, unit.bossStacks)}` : unit.defId;
}
