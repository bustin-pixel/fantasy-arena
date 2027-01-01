// ============================================================================
// The War Table's state, apart from how it looks: the Commander's level, the
// talent that is picked out, what may be learned, the respec that asks twice.
// The tree's own rules live in meta/commander; components/keep/KeepCommander
// shows it.
// ============================================================================

import { useMemo, useState } from "react";
import { playSfx } from "@/audio/sfx";
import {
  BRANCHES,
  canBuyTalent,
  commanderLevelFromXp,
  commanderXpForNext,
  commanderXpIntoLevel,
  freeTalentPoints,
  pointsSpent,
  pointsSpentInBranch,
  RESPEC_GOLD,
  spellsUnlocked,
  TALENTS,
  TALENTS_BY_ID,
  talentPointsForLevel,
  TALENTS_SHUT,
  TIER_GATES,
  type BranchId,
  type SpellId,
  type TalentAllocation,
  type TalentDef,
} from "@/meta/commander";
import type { Offer } from "@/components/keep/sheetFit";
import { useGameState } from "@/state/GameStateContext";

/** A branch's talents, from its root down. */
export const talentsOf = (branch: BranchId): TalentDef[] =>
  TALENTS.filter((t) => t.branch === branch).sort((a, b) => a.tier - b.tier || a.id.localeCompare(b.id));

/** While the talents are shut (meta/commander TALENTS_SHUT). */
export const SHUT_WORDS = "Locked for now";
export const SHUT_GATE = "Locked for now. Your points are kept.";

export function pointsWords(free: number, total: number, shut = false): string {
  if (shut) return SHUT_WORDS;
  if (free > 0) return `${free} talent point${free === 1 ? "" : "s"} to spend`;
  return total === 0 ? "Win battles to earn talent points" : "All points spent";
}

export function offerOf(t: TalentDef, talents: TalentAllocation, total: number, shut = false): Offer {
  const ranks = talents[t.id] ?? 0;
  if (shut) return { ranks, buyable: false, gate: total > 0 ? SHUT_GATE : `${SHUT_WORDS}.`, label: "Locked" };
  const buyable = canBuyTalent(talents, t.id, total);
  const need = TIER_GATES[t.tier];
  return {
    ranks, buyable,
    gate: !buyable && pointsSpentInBranch(talents, t.branch) < need ? `Requires ${need} points in ${BRANCHES[t.branch].label}` : null,
    label: ranks >= t.maxRanks ? "Maxed" : total - pointsSpent(talents) <= 0 ? "No points" : "Learn (1 pt)",
  };
}

export function useWarTable(onClose: () => void) {
  const { save, spendTalentPoint, respecTalents, setEquippedSpell } = useGameState();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [confirmRespec, setConfirmRespec] = useState(false);

  const level = commanderLevelFromXp(save.commanderXp);
  const totalPoints = talentPointsForLevel(level);
  const spent = pointsSpent(save.talents);
  const unlockedSpells = useMemo(() => spellsUnlocked(save.talents), [save.talents]);
  const selected = selectedId ? TALENTS_BY_ID[selectedId] : null;
  const offer = selected ? offerOf(selected, save.talents, totalPoints, TALENTS_SHUT) : null;

  return {
    talents: save.talents, equippedSpell: save.equippedSpell, level, totalPoints, spent, shut: TALENTS_SHUT, free: freeTalentPoints(save), unlockedSpells, selected, offer, confirmRespec,
    xpInto: commanderXpIntoLevel(save.commanderXp),
    /** null at the last level. */
    xpNeed: commanderXpForNext(save.commanderXp),
    canRespec: !TALENTS_SHUT && spent > 0 && save.gold >= RESPEC_GOLD,
    close: () => {
      playSfx("uiClose");
      onClose();
    },
    select: (id: string) => {
      playSfx("uiSelect");
      setSelectedId(id);
      setConfirmRespec(false);
    },
    buySelected: () => {
      if (!selected || !offer?.buyable) return;
      playSfx("uiConfirm");
      spendTalentPoint(selected.id);
    },
    respec: () => {
      if (!confirmRespec) return setConfirmRespec(true);
      playSfx("coinSpend");
      respecTalents();
      setConfirmRespec(false);
      setSelectedId(null);
    },
    pickSpell: (id: SpellId) => {
      playSfx("uiSelect");
      setEquippedSpell(save.equippedSpell === id ? null : id);
    },
  };
}
