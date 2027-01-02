// ============================================================================
// Deal — the Chained Giant makes an offer, once: he heals, or one of the band loses half its
// life. (The user picked it, 2026-12-29.) He leans down (kits/demonGiant), and from then on
// NOTHING moves until the player has answered: no tick, no clock, no arrivals. So the
// answer is an input like a tap (MatchController.answerDeal logs it), and how long somebody
// thinks about it changes nothing.
// ============================================================================
import type { Unit } from "@/types";
import { DEAL_ASKS } from "./kits/demonGiantBeats";

export type DealAnswer = "heal" | "blood";
export interface Deal {
  by: Unit;
  /** Who would pay. */
  prey: Unit;
  /** How much life he would win back. */
  gain: number;
}

/** The offer that is waiting for an answer. */
export function dealOpen(units: readonly Unit[]): Deal | null {
  const by = units.find((u) => u.bossMove?.id === "the_deal" && u.state !== "dead");
  const mv = by?.bossMove;
  if (!by || !mv || mv.t < DEAL_ASKS || mv.answer) return null;
  const prey = units.find((u) => u.uid === mv.wants);
  return prey ? { by, prey, gain: mv.gain ?? 0 } : null;
}
