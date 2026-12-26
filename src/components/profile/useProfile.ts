// ============================================================================
// The Profile's state, apart from how it looks. Icon and title taps apply
// INSTANTLY; the name commits once, on any way out, and an emptied field goes
// back to the name before. The hand-drawn sheet (components/ProfileSheet) and
// the pixel one (components/keep/KeepProfile) both stand on this.
// ============================================================================

import { useMemo, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { rarityRank } from "@/data/rarities";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { earnedTitleIds } from "@/meta/bestiaryRewards";
import { useGameState } from "@/state/GameStateContext";

export const NO_TITLES = "No titles yet \u2014 fell a dungeon boss to earn your first.";

/** Unlike the Collection (a shop, rarest first), a picker leads with what you
 *  can wear: owned faces first, rarest first within each group. Locked ones
 *  stay on show below. */
export function iconOrder(unlocked: readonly string[]): string[] {
  const ownedFirst = (a: string, b: string) => Number(!unlocked.includes(a)) - Number(!unlocked.includes(b));
  return [...DECKABLE_UNIT_IDS].sort((a, b) => ownedFirst(a, b) || rarityRank(getUnitDef(b).rarity) - rarityRank(getUnitDef(a).rarity));
}

export function useProfile(onClose: () => void) {
  const { save, setUsername, setAvatar, setTitle } = useGameState();
  const [draft, setDraft] = useState(save.username);
  // Titles are DERIVED (boss first kills, a complete bestiary), never stored:
  // only the one that is worn is.
  const titles = useMemo(() => earnedTitleIds(save.bestiary, save.monsterKills), [save.bestiary, save.monsterKills]);
  const icons = useMemo(() => iconOrder(save.unlockedUnits), [save.unlockedUnits]);
  return {
    save, draft, setDraft, titles, icons,
    /** Every way out funnels through here, so the name is never left behind. */
    commitAndClose: () => {
      playSfx("uiClose");
      setUsername(draft);
      onClose();
    },
    wearTitle: (id: string | null) => {
      playSfx("uiSelect");
      setTitle(id);
    },
    wearIcon: (id: string) => {
      playSfx("uiSelect");
      setAvatar(id);
    },
  };
}
