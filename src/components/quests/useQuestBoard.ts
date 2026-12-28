// ============================================================================
// The Bulletin Board's rules, apart from how it looks: what is pinned to it
// today, what may be claimed, and the claim itself. components/keep/KeepQuests
// shows it.
//
// Claiming follows grant-then-reveal: the chest is rolled and the save fold
// committed FIRST, then the ceremony plays, so closing it early loses nothing.
// ============================================================================

import { useEffect, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import {
  boardCtx,
  normalizeQuestBoard,
  refreshCost,
  rollDailyBoard,
  type ActiveQuest,
  type QuestNotice,
} from "@/meta/quests";
import {
  currentStage,
  isFinalStage,
  normalizeSaga,
  normalizeWeekly,
  sagaStageClaimable,
  sweepEarned,
  themeForMonth,
  weeklyClaimable,
  weeklyCtx,
  type WeeklyQuest,
} from "@/meta/questCycles";
import {
  ITEM_PITY_THRESHOLD,
  QUEST_ACTIVE_MAX,
  SAGA_FINALE_CHEST,
  WEEKLY_SWEEP_CHEST_TIER,
  type ChestTier,
  type QuestDifficulty,
} from "@/meta/economy";
import { rollChest, type ChestContent } from "@/meta/rewards";
import { dayIndexLocal, monthIndexLocal, weekIndexLocal } from "@/meta/shop";
import { generateSeed } from "@/utils/rng";
import { playSfx } from "@/audio/sfx";

export const DIFFICULTY_LABEL: Record<QuestDifficulty, string> = {
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
};

/** Parchment flavor headers per ask — pure theming. */
export const KIND_TITLE: Record<QuestNotice["kind"], string> = {
  arena_wins: "Prove Your Mettle",
  unit_wins: "Champion's Contract",
  slay: "Bounty Posted",
  depths_clears: "Spelunker's Charter",
  endless_wave: "Hold the Line",
};

/** Flavor headers for the weekly contracts. */
export const WEEKLY_TITLE: Record<WeeklyQuest["kind"], string> = {
  arena_wins: "War Season",
  depths_clears: "Spelunker's Season",
  slay_any: "The Grand Hunt",
  endless_waves: "Endless Endurance",
  tier_wins: "Elite Campaigner",
  gold_earned: "Fortune Seeker",
  daily_clears: "Faithful Regular",
  weekly_clears: "Contract Broker",
};

/** The board's three cadences. Tabs rather than stacked sections: with the
 *  daily notices, three contracts and a saga all on one 86vh scroller, the
 *  longer cadences sat below the fold and were easy to miss entirely. */
export type BoardTab = "daily" | "weekly" | "monthly";

export const TAB_LABEL: Record<BoardTab, string> = {
  daily: "Daily",
  weekly: "Weekly",
  monthly: "Monthly",
};

/** The in-flight claim ceremony (set AFTER the save fold committed). One shape
 *  for every source — daily, weekly, sweep, saga finale — so they can't drift. */
export interface Ceremony {
  title: string;
  /** Flat gold line; omitted when 0 (the sweep's gold is inside the chest). */
  gold: number;
  chestTier: ChestTier;
  contents: ChestContent[];
  phase: "closed" | "opening" | "open";
}

export function useQuestBoard() {
  const {
    save,
    visitQuestBoard,
    acceptQuest,
    abandonQuest,
    refreshQuestBoard,
    claimQuest,
    visitQuestCycles,
    claimWeeklyQuest,
    claimWeeklySweep,
    claimSagaStage,
    resolveRelicPick,
  } = useGameState();
  const [confirmAbandon, setConfirmAbandon] = useState<string | null>(null);
  const [ceremony, setCeremony] = useState<Ceremony | null>(null);
  const [tab, setTab] = useState<BoardTab>("daily");

  // Opening the board rolls its day forward (clears the Home FAB pip). The
  // impure edge (local clock) stays out here, like visitShop.
  const todayIdx = dayIndexLocal();
  const weekIdx = weekIndexLocal();
  const monthIdx = monthIndexLocal();
  const cycles = { week: weekIdx, month: monthIdx };
  useEffect(() => {
    visitQuestBoard(todayIdx);
    visitQuestCycles(weekIdx, monthIdx);
    // Mount-only: the periods only move when the sheet (re)opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Offers derive from the NORMALIZED board so the pre-commit render (before
  // visitQuestBoard lands) already shows today's notices, not yesterday's.
  const board = normalizeQuestBoard(save.quests, todayIdx);
  const offers = rollDailyBoard(board.day, board.refreshes, boardCtx(save)).filter(
    (n) => !board.taken.includes(n.id)
  );
  const active = board.active;
  // Weekly + saga also render from their NORMALIZED state, so the pre-commit
  // render already shows this week's contracts rather than last week's.
  const weekly = normalizeWeekly(save.weeklyQuests, weekIdx, weeklyCtx(save));
  const saga = normalizeSaga(save.monthlySaga, monthIdx);
  const theme = themeForMonth(monthIdx);
  const stage = currentStage(saga);
  const pendingPick = save.pendingPicks[0] ?? null;
  const slotsFree = active.length < QUEST_ACTIVE_MAX;

  // Tabs hide what used to be one scroll away, so each one carries its own pip
  // — otherwise a finished contract behind an unselected tab is invisible and
  // the Home FAB's dot says "something is ready" without saying where.
  const tabAlert: Record<BoardTab, boolean> = {
    daily: active.some((q) => q.progress >= q.goal),
    weekly: weeklyClaimable(weekly) || sweepEarned(weekly),
    monthly: sagaStageClaimable(saga),
  };
  const cost = refreshCost(board.refreshes);
  const canRefresh = save.gold >= cost;

  const accept = (notice: QuestNotice) => {
    if (!slotsFree) return;
    playSfx("questSting");
    acceptQuest(todayIdx, notice.id);
  };

  const refresh = () => {
    if (!canRefresh) return;
    playSfx(cost > 0 ? "coinSpend" : "pageFlip");
    refreshQuestBoard(todayIdx);
  };

  // Roll a chest with the live pity counter on a fresh drop-time seed. Always
  // called BEFORE the fold that grants it — roll-first, fold-pure.
  const rollFor = (tier: ChestTier) =>
    rollChest(generateSeed(), tier, save.unlockedUnits, {
      forceItem: save.itemPity >= ITEM_PITY_THRESHOLD,
    });

  const claim = (quest: ActiveQuest) => {
    if (ceremony) return;
    const contents = rollFor(quest.chestTier);
    claimQuest(quest.id, contents, cycles);
    playSfx("coinShower");
    setCeremony({
      title: "Quest complete!",
      gold: quest.gold,
      chestTier: quest.chestTier,
      contents,
      phase: "closed",
    });
  };

  // Every handler below re-checks its own precondition and bails while a
  // ceremony is up: a double-tap would otherwise roll a second chest whose
  // fold no-ops on the gate, revealing loot that was never granted.
  const claimWeekly = (quest: WeeklyQuest) => {
    if (ceremony) return;
    if (quest.progress < quest.goal || weekly.claimed.includes(quest.id)) return;
    const contents = rollFor(quest.chestTier);
    claimWeeklyQuest(quest.id, contents, cycles);
    playSfx("coinShower");
    setCeremony({
      title: "Contract fulfilled!",
      gold: quest.gold,
      chestTier: quest.chestTier,
      contents,
      phase: "closed",
    });
  };

  const claimSweep = () => {
    if (ceremony || !sweepEarned(weekly)) return;
    const contents = rollFor(WEEKLY_SWEEP_CHEST_TIER);
    claimWeeklySweep(contents, cycles);
    playSfx("coinShower");
    setCeremony({
      title: "A perfect week!",
      gold: 0, // the hoard's gold rides inside its contents
      chestTier: WEEKLY_SWEEP_CHEST_TIER,
      contents,
      phase: "closed",
    });
  };

  const claimStage = () => {
    if (ceremony || !stage || saga.progress < stage.goal) return;
    if (!isFinalStage(saga)) {
      // Fixed gold and shards — nothing to roll, no chest.
      claimSagaStage(cycles, []);
      playSfx("questSting");
      return;
    }
    const contents = rollFor(SAGA_FINALE_CHEST);
    claimSagaStage(cycles, contents);
    playSfx("coinShower");
    setCeremony({
      title: `${theme.title} — complete!`,
      gold: stage.gold,
      chestTier: SAGA_FINALE_CHEST,
      // (The stage's own shards are shown with what was in the chest.)
      contents: [...contents, { kind: "shards", amount: stage.shards }],
      phase: "closed",
    });
  };

  return {
    save, board, offers, active, weekly, saga, theme, stage, pendingPick, slotsFree, tabAlert, cost, canRefresh,
    tab, setTab, confirmAbandon, setConfirmAbandon, ceremony, setCeremony,
    accept, refresh, abandonQuest, claim, claimWeekly, claimSweep, claimStage, resolveRelicPick,
  };
}
