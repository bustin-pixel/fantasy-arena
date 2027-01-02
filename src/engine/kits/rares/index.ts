// The nine rares, and what makes one: called by whoever sends it in (WaveController,
// EndlessController), before anything has happened to it.
import type { RareState, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { by, makeRare, type Power } from "./moves";

/** So much more life than its row in data/units says (tuned by win tests, 2026-12-27:
 *  "strong and hard to kill"). */
const LIFE: Record<string, number | Power> = {
  // (A new player's first dungeon on Normal: only later is it to be feared.)
  slime: [3, 4, 4.6],
  lich: 1.4,
  apex_beast: 1.9,
  wildheart: 1.8,
  archmage: 1.7,
  ancient_automaton: 1.5,
  eclipse_herald: 1.6,
  penitent: 1.6,
  silencer: 1.2,
  demon_prince: 1,
  kings_hand: 1,
};
/** Bosses who fight as a rare does: moves in turn, and marks that ask for one nobody has seen. */
export const FIGHTS_LIKE_A_RARE = new Set<string>(["kings_hand"]);
export function sendAsRare(unit: Unit, tier: RareState["tier"]): void {
  const more = LIFE[unit.defId];
  if (!more) return;
  unit.rare = makeRare(tier, unit.damage, unit.moveSpeed);
  unit.maxHp = unit.hp = Math.round(unit.maxHp * (typeof more === "number" ? more : by(unit, more)));
  // His spree fills up from the start, as an Outlaw's does: monsters are not deployed, so
  // nobody had ever wound it up, and all his panel's talk of it was idle.
  if (unit.defId === "silencer") unit.ultChargeMax = secToTicks(10);
}
