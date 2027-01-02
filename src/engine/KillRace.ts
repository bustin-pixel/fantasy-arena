// ============================================================================
// The Orc's contest (data/rivals): he storms into a fight in The Wilds and fights the
// monsters too, for himself. Whoever has more kills when the room is empty has won.
//
// He is on the player's side and one of nobody's warband (`rival`): he takes no place,
// the battle is lost without him, and what he does counts for no milestone. Both start
// to count once he stands in the room.
// ============================================================================

import type { Unit } from "@/types";
import { SIDE_SHOW_SEC } from "./Arrivals";
import { secToTicks } from "@/utils/constants";

export interface KillRace {
  /** Ticks until he sets off. */
  waits: number;
  /** His uid, once he has. */
  who: string | null;
  /** He stands in the room, and it counts. */
  on: boolean;
  ours: number;
  his: number;
}

/** So long into the fight, when the first of the monsters are there. */
const WAITS_SEC = 2;
export const IN_TICKS = secToTicks(SIDE_SHOW_SEC);
export const newRace = (): KillRace => ({ waits: secToTicks(WAITS_SEC), who: null, on: false, ours: 0, his: 0 });

/** Somebody has struck `victim` dead. His so manieth, if it was him. */
export function countKill(race: KillRace, killer: Unit, victim: Unit): number | null {
  if (!race.on || victim.team !== "enemy" || victim.growth || killer.team === "enemy") return null;
  if (killer.uid === race.who) return ++race.his;
  race.ours++;
  return null;
}
/** Whether he comes along: he is out-counted, or nobody is. */
export const raceWon = (race: Pick<KillRace, "ours" | "his">): boolean => race.ours >= race.his;
