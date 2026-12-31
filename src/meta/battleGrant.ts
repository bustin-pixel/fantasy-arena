// ============================================================================
// Battle grant — the one atomic fold that turns a resolved match into save
// deltas. Gold + chest contents + unlock drops + deck XP + quest progress +
// dungeon clears + Compendium reveals all land together, so a crash can never
// persist half a grant (the bestiary reveal and the gold it pays are the same
// write — that's why recording moved in here from its own setSave pass).
// Pure: every random roll already happened in computeBattleRewards (RNG before
// fold, like the quest-claim path), which is what lets a StrictMode double-run
// — and a spec — call it twice with the same result.
// Lives here rather than in rewards.ts because it composes rewards + quests,
// and rewards.ts is what quests.ts imports (folding it in would cycle).
// ============================================================================

import type { BattleMode } from "@/hooks/useBattleEngine"; // type-only: erased at runtime
import { getDungeon, milestoneUnlocksFor } from "@/data/dungeons";
import type { TierId } from "@/data/tiers";
import type { Qualities } from "@/data/promotions";
import type { Deeds } from "@/types";
import { addDeeds, type HeartSave } from "@/meta/promotion";
import { foldSeals, sealNews, type SealSave } from "@/meta/seals";
import { payUnits } from "@/meta/stones";
import { addCommanderXp } from "@/meta/commander";
import {
  foldBestiarySeen,
  foldMonsterKills,
  type BestiaryMap,
} from "@/meta/bestiaryRewards";
import { tickQuestProgress, type QuestSaveState } from "@/meta/quests";
import {
  normalizeSaga,
  normalizeWeekly,
  tickSagaProgress,
  tickWeeklyProgress,
  weeklyCtx,
  type CycleIdx,
  type MonthlySagaState,
  type WeeklyQuestState,
} from "@/meta/questCycles";
import {
  foldChestContents,
  nextItemPity,
  type BattleRewards,
  type ChestContent,
  type ChestGrantSlice,
} from "@/meta/rewards";

/** The save slice a battle grant folds into — PlayerSave satisfies it. */
export interface BattleGrantSlice extends ChestGrantSlice {
  weeklyQuests: WeeklyQuestState;
  monthlySaga: MonthlySagaState;
  unitXp: Record<string, number>;
  xpBoost: Record<string, number>;
  commanderXp: number;
  monsterKills: Record<string, number>;
  bestiary: BestiaryMap;
  dungeons: Record<
    string,
    {
      highestClearedFloor: number;
      clearedTiers?: { hard?: boolean; elite?: boolean };
      key?: number;
    }
  >;
  questUnlocks: string[];
  endless: { bestWave: number };
  quests: QuestSaveState;
  itemPity: number;
  starmetal: number;
  deeds: Record<string, Deeds>;
  hearts: HeartSave;
  unitQuality: Qualities;
  seals: SealSave;
}

/** What the fold needs to know about the match that just ended. */
export interface BattleGrantCtx {
  mode: BattleMode;
  floor: number;
  dungeonId: string;
  wavesSurvived?: number;
  deck?: readonly string[];
  outcome?: "victory" | "defeat" | "draw";
  slain?: readonly string[];
  /** What each of the band has done in it, won or lost (engine/Deeds battleDeeds). */
  deeds?: Record<string, Deeds>;
  /** Enemy defIds FIELDED against the player this battle (the ledger's `seen`).
   *  Folded into the Compendium here — reveals ride the same atomic write as
   *  the rewards they pay out, so a crash can't record a discovery unpaid. */
  seen?: readonly string[];
  /** Difficulty tier the dungeon run was fought at (default normal) — routes
   *  the first-clear fold: Normal marks highestClearedFloor + gifts; Hard/
   *  Elite flip their clearedTiers flag. */
  tier?: TierId;
  /** This floor was the boss's: a win of it is a win of the dungeon. */
  boss?: boolean;
  /** A treasure room, paid as it is entered: a win on the quest board, but no fight was
   *  won for it, so it neither pays double XP nor counts as one of the ten. */
  hoard?: boolean;
  /** Current week/month indices, computed at the UI's impure clock edge.
   *  REQUIRED, not optional, on purpose: a caller that silently skipped it
   *  would drop weekly and saga progress for any battle fought without opening
   *  the quest board first — exactly the bug this field exists to prevent. */
  cycles: CycleIdx;
}

/** One chest of a treasure room, paid as it is opened: what is in it, the gold it counts
 *  for in the week's and the month's quests, and nothing else (the room itself was paid
 *  for on entry). `first`: the first chest of this room, the only one a dry streak is
 *  counted by. */
export function applyChestGrant<S extends BattleGrantSlice>(
  save: S,
  contents: readonly ChestContent[],
  opts: { first: boolean; cycles: CycleIdx }
): S {
  const folded = foldChestContents(save, contents);
  const facts = {
    mode: "depths",
    outcome: "draw",
    deck: [],
    slain: [],
    wavesSurvived: 0,
    tier: "normal",
    goldEarned: folded.gold - save.gold,
  } as const;
  const pity = nextItemPity(save.itemPity, contents);
  return {
    ...folded,
    itemPity: opts.first || pity === 0 ? pity : save.itemPity,
    weeklyQuests: tickWeeklyProgress(
      normalizeWeekly(save.weeklyQuests, opts.cycles.week, weeklyCtx(save)),
      facts
    ),
    monthlySaga: tickSagaProgress(
      normalizeSaga(save.monthlySaga, opts.cycles.month),
      facts
    ),
  };
}

/** Whether this battle was a dungeon room won in a fight: what a Double XP Stone counts. */
export const paysDouble = (ctx: Pick<BattleGrantCtx, "mode" | "outcome" | "hoard">): boolean =>
  ctx.mode === "depths" && ctx.outcome === "victory" && !ctx.hoard;

/** The key of a dungeon, set to what a run has made of it. */
export function turnKey<D extends BattleGrantSlice["dungeons"]>(dungeons: D, dungeonId: string, key: number): D {
  return { ...dungeons, [dungeonId]: { ...(dungeons[dungeonId] ?? { highestClearedFloor: 0 }), key } };
}

export function applyBattleGrant<S extends BattleGrantSlice>(
  save: S,
  rewards: BattleRewards,
  ctx: BattleGrantCtx
): S {
  // Whole-deck XP: every fielded unit earns the full amount, and twice that while a
  // Double XP Stone lasts (payUnits is what the results screen's preview uses, so
  // preview ≡ persisted).
  const { unitXp, xpBoost } = payUnits(
    save,
    ctx.deck ?? [],
    rewards.xp,
    paysDouble(ctx)
  );
  // Commander XP: the account-wide pool eats the same per-battle amount the
  // deck earns — one feed, so every mode already tuned for unit XP paces the
  // commander identically (meta/commander holds the curve).
  const commanderXp = addCommanderXp(save.commanderXp, rewards.xp);
  // Slayer kills: every trackable monster in the slain multiset adds one
  // lifetime kill, PvE ONLY — arena (solo/pvp) grants nothing, which is what
  // lets the skeleton be trackable without arena Necromancer-summon farming.
  // Any PvE outcome counts (pre-wipe kills, like slay bounties).
  const slayerCounts = ctx.mode === "depths" || ctx.mode === "endless";
  const monsterKills = foldMonsterKills(
    save.monsterKills,
    ctx.slain ?? [],
    slayerCounts
  );
  // Compendium reveals ride this same atomic write (rather than a separate
  // recordBestiary pass): everything fielded counts as encountered, everything
  // slain as defeated. The bundle's bestiary payouts were computed from the
  // SAME prior maps + ledgers via the same helpers, so preview ≡ persisted.
  const bestiary = foldBestiarySeen(
    save.bestiary,
    ctx.seen ?? [],
    ctx.slain ?? []
  );
  // Chest contents → currency/unlocks/stacks (the fold shared with quest
  // claims), on top of the flat battle gold/shards and the one-time bestiary
  // payouts (discoveries + slayer milestones + book completions).
  const folded = foldChestContents(
    {
      gold: save.gold + rewards.gold + (rewards.bestiary?.gold ?? 0),
      soulShards:
        save.soulShards + rewards.shards + (rewards.bestiary?.shards ?? 0),
      items: save.items,
      unlockedUnits: save.unlockedUnits,
      pendingPicks: save.pendingPicks,
    },
    rewards.chest?.contents ?? []
  );
  const unlocked = new Set(folded.unlockedUnits);
  // Quest progress: fold this battle's facts into the accepted quests.
  const activeQuests = tickQuestProgress(save.quests.active, {
    mode: ctx.mode,
    outcome: ctx.outcome ?? "draw",
    deck: ctx.deck ?? [],
    slain: ctx.slain ?? [],
    wavesSurvived: ctx.wavesSurvived ?? 0,
  });
  const quests =
    activeQuests === save.quests.active
      ? save.quests
      : { ...save.quests, active: activeQuests };
  const tier = ctx.tier ?? "normal";
  // Weekly contracts + the monthly saga. Both NORMALIZE here before ticking,
  // which is load-bearing: a battle fought after Monday rollover by a player
  // who hasn't opened the board yet rolls the new week's contracts and credits
  // them in this same atomic write, instead of throwing the progress away. The
  // roll is derived from the pre-battle save, so it's deterministic per state
  // and a StrictMode double-invoke lands identically.
  const cycleFacts = {
    mode: ctx.mode,
    outcome: ctx.outcome ?? "draw",
    deck: ctx.deck ?? [],
    slain: ctx.slain ?? [],
    wavesSurvived: ctx.wavesSurvived ?? 0,
    tier,
    // Total gold this grant moved: flat battle gold, bestiary payouts, chest
    // gold and duplicate conversions all included, measured once as a delta.
    goldEarned: folded.gold - save.gold,
  } as const;
  const weeklyQuests = tickWeeklyProgress(
    normalizeWeekly(save.weeklyQuests, ctx.cycles.week, weeklyCtx(save)),
    cycleFacts
  );
  const monthlySaga = tickSagaProgress(
    normalizeSaga(save.monthlySaga, ctx.cycles.month),
    cycleFacts
  );
  // Endless: fold the run's depth into the best-wave high-water mark.
  const endless =
    ctx.mode === "endless"
      ? { bestWave: Math.max(save.endless.bestWave, ctx.wavesSurvived ?? 0) }
      : save.endless;
  let dungeons = save.dungeons;
  if (ctx.mode === "depths" && rewards.firstClear) {
    const prev = save.dungeons[ctx.dungeonId] ?? { highestClearedFloor: 0 };
    if (tier === "normal") {
      // First boss kill CLEARS the dungeon (the RNG "hunt for the boss" model:
      // firstClear fires only on the first boss defeat). Write the dungeon's
      // floor count as the completion high-water mark — the same >= floors
      // signal the gate chain and world map already read as "cleared".
      const floors = getDungeon(ctx.dungeonId).floors;
      dungeons = {
        ...save.dungeons,
        [ctx.dungeonId]: {
          ...prev,
          highestClearedFloor: Math.max(prev.highestClearedFloor, floors),
        },
      };
      // Clearing a dungeon hands over ALL of its milestone gifts at once.
      for (const unitId of Object.values(milestoneUnlocksFor(ctx.dungeonId))) {
        unlocked.add(unitId);
      }
    } else {
      // Hard/Elite first boss kill: flip that tier's monotonic cleared flag
      // (idempotent — a StrictMode double-fold lands the same save). Normal's
      // floor mark and the milestone gifts stay untouched: the per-dungeon
      // ladder means Hard/Elite always follow a Normal clear.
      dungeons = {
        ...save.dungeons,
        [ctx.dungeonId]: {
          ...prev,
          // (Where there is only the one difficulty, that is all there is to win.)
          ...(getDungeon(ctx.dungeonId).only && { highestClearedFloor: getDungeon(ctx.dungeonId).floors }),
          clearedTiers: { ...prev.clearedTiers, [tier]: true },
        },
      };
    }
  }
  // A run at a key is over: the key turns.
  if (rewards.key) dungeons = turnKey(dungeons, ctx.dungeonId, rewards.key.to);
  // The Nine Seals: one broken, and with the ninth the hero turns Legendary. (The battle
  // screen has asked the same question of the same save, to show it.)
  const sealed = foldSeals(
    { seals: save.seals, unitQuality: save.unitQuality },
    ctx.mode === "depths"
      ? sealNews(save, { dungeonId: ctx.dungeonId, tier, boss: ctx.boss, won: ctx.outcome === "victory", deck: ctx.deck ?? [] })
      : null
  );
  // Rare-spawn quest completion → the reward unit(s) become purchasable
  // (the Sealed Vault quest pays out two from the one kill).
  const questUnlocks = new Set(save.questUnlocks);
  for (const id of rewards.questUnlocks ?? []) questUnlocks.add(id);
  return {
    ...save,
    gold: folded.gold,
    soulShards: folded.soulShards,
    starmetal: save.starmetal + (rewards.starmetal ?? 0),
    items: folded.items,
    unitXp,
    xpBoost,
    commanderXp,
    monsterKills,
    bestiary,
    unlockedUnits: [...unlocked],
    dungeons,
    questUnlocks: [...questUnlocks],
    endless,
    quests,
    weeklyQuests,
    monthlySaga,
    pendingPicks: folded.pendingPicks,
    seals: sealed.seals,
    unitQuality: sealed.unitQuality,
    deeds: ctx.deeds ? addDeeds(save.deeds, ctx.deeds) : save.deeds,
    hearts: rewards.demonHeart ? { held: save.hearts.held + rewards.demonHeart, won: save.hearts.won + rewards.demonHeart } : save.hearts,
    itemPity: nextItemPity(save.itemPity, rewards.chest?.contents ?? null),
  };
}
