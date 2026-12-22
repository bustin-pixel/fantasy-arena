// What the Home screen shows besides its buttons: alerts, locks and the
// Commander's level. Shared by HomeScreen (the tap targets) and the Gatehouse
// art in AppShell's hall (badges, dimmed props), so both always agree.
// The rules are exactly the old HomeScreen's, moved here unchanged.

import { useGameState } from "@/state/GameStateContext";
import { commanderLevelFromXp, pointsSpent, talentPointsForLevel } from "@/meta/commander";
import { endlessBestWave, highestClearedFloorOf } from "@/state/persistence";
import { dayIndexLocal, monthIndexLocal, weekIndexLocal } from "@/meta/shop";
import { sagaStageClaimable, sweepEarned, weeklyClaimable } from "@/meta/questCycles";
import { forgeableStackCount } from "@/meta/blacksmith";

/** Endless unlocks once the player has cleared the fifth Depths floor — the same
 *  gate the themed legendary dungeons use. */
export const ENDLESS_GATE_FLOOR = 5;

export interface HomeStatus {
  /** Stacks the smith can merge right now (the Forge count). */
  forgeable: number;
  /** Today's shelf hasn't been seen yet (the Shop dot). */
  newStock: boolean;
  /** Fresh notices, or something ready to claim (the Quests dot). */
  questAlert: boolean;
  /** At least one unit in the active warband: battles are allowed. */
  ready: boolean;
  endlessUnlocked: boolean;
  bestWave: number;
  commanderLevel: number;
  /** Unspent Commander talent points. */
  freePoints: number;
}

export function useHomeStatus(): HomeStatus {
  const { save } = useGameState();
  // Forge pip: stacks with an affordable merge RIGHT NOW — self-clears as
  // merges complete or stop being affordable (unlike a raw item count).
  const forgeable = forgeableStackCount(save);
  // Shop pip: today's shelf hasn't been seen yet (opening the shop rolls
  // save.shop.day forward via visitShop, which clears this).
  const newStock = save.shop.day !== dayIndexLocal();
  // Quest pip: fresh notices today (board day is stale) OR an accepted quest
  // is ready to claim. Opening the board clears the day half.
  // Extended for the longer cadences: a fresh week or month, a finished
  // contract or saga stage, or a Reliquary relic still unchosen all light it.
  const questAlert =
    save.quests.day !== dayIndexLocal() ||
    save.quests.active.some((q) => q.progress >= q.goal) ||
    save.weeklyQuests.week !== weekIndexLocal() ||
    weeklyClaimable(save.weeklyQuests) ||
    sweepEarned(save.weeklyQuests) ||
    save.monthlySaga.month !== monthIndexLocal() ||
    sagaStageClaimable(save.monthlySaga) ||
    save.pendingPicks.length > 0;
  // A single unit is enough to battle — the engine fields whatever you bring
  // (readiness is min(deckSize, activeCap)); an empty deck is the only block.
  const ready = save.deck.length >= 1;
  const endlessUnlocked = highestClearedFloorOf(save, "depths") >= ENDLESS_GATE_FLOOR;
  const bestWave = endlessBestWave(save);
  const commanderLevel = commanderLevelFromXp(save.commanderXp);
  const freePoints = talentPointsForLevel(commanderLevel) - pointsSpent(save.talents);
  return {
    forgeable,
    newStock,
    questAlert,
    ready,
    endlessUnlocked,
    bestWave,
    commanderLevel,
    freePoints,
  };
}
