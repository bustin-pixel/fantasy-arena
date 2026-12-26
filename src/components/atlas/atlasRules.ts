// ============================================================================
// What the Dungeon Atlas says and allows, apart from how it looks: the
// hand-drawn parchment and the pixel map (components/keep/KeepAtlas) both ask
// here, so neither can drift from what a dungeon really holds.
// ============================================================================

import {
  DUNGEONS,
  getDungeon,
  isCapstoneDungeon,
  milestoneUnlocksFor,
  monsterLevelFor,
  tierForFloorIn,
  type Dungeon,
} from "@/data/dungeons";
import type { TrailNode } from "@/data/atlasLayout";
import { questUnlockIds } from "@/data/depths";
import { isTierUnlocked, prevTier, TIER_IDS, TIER_LABEL, tierMonsterLevel, type TierId } from "@/data/tiers";
import { getUnitDef } from "@/data/units";
import { CHEST_LABEL } from "@/components/RewardPanel";
import { TIER_REWARDS } from "@/meta/economy";
import { averageDeckLevel, LEVEL_CAP, levelFromXp } from "@/meta/leveling";
import { effectiveBossChestTier } from "@/meta/rewards";
import { isDungeonCleared, isTierCleared, type PlayerSave } from "@/state/persistence";
import { markAllSeen, pendingUnlocks, readAtlasSeen } from "./atlasSeen";

export const warbandLevel = (save: PlayerSave): number =>
  averageDeckLevel(save.deck, Object.fromEntries(save.deck.map((id) => [id, levelFromXp(save.unitXp[id] ?? 0)])));

// --- new roads --------------------------------------------------------------

/** A dungeon cleared since the atlas was last open, and what that opened. */
export interface WorldPending {
  fromId: string;
  unlockedIds: string[];
}
/** The unlock ceremonies the map owes. A save meeting the atlas for the first
 *  time owes none, however far along it is. */
export function owedUnlocks(save: PlayerSave): WorldPending[] {
  const seen = readAtlasSeen();
  if (seen === null) {
    markAllSeen(save);
    return [];
  }
  return pendingUnlocks(save, seen)
    .filter((p) => p.unlockedDungeonIds.length > 0)
    .map((p) => ({ fromId: p.dungeonId, unlockedIds: p.unlockedDungeonIds }));
}

// --- words on the map -------------------------------------------------------

/** Why a dungeon can't be entered yet. The fog gives away neither its name nor
 *  its gate. */
export function lockedWords(node: TrailNode): string {
  if (node.uncharted) return "Uncharted \u2014 the path beyond is not yet drawn\u2026";
  const gate = getDungeon(node.id).gate;
  return gate ? `Locked \u2014 clear ${getDungeon(gate.dungeonId).name} first` : "Locked";
}
export const LOCKED_FLOOR = "Uncharted \u2014 descend from the entrance to reach it";

/** Lore beside the frontier dungeons, plus a tease on the next visible gate. */
export function marginNotes(nodes: readonly TrailNode[]): { nodeId: string; text: string }[] {
  const next = nodes.find((n) => n.state === "locked" && !n.uncharted);
  return [...nodes.filter((n) => n.state === "current"), ...(next ? [next] : [])]
    .slice(0, 3)
    .map((n) => ({ nodeId: n.id, text: DUNGEONS[n.id].entryHint }));
}

/** The dungeon's secret, while it is still one. */
export function openQuest(dungeon: Dungeon, save: PlayerSave): Dungeon["quest"] | null {
  const { quest } = dungeon;
  if (!quest) return null;
  const done = questUnlockIds(quest).every((id) => save.questUnlocks.includes(id) || save.unlockedUnits.includes(id));
  return done ? null : quest;
}

// --- a dungeon's card -------------------------------------------------------

export interface FoeFact {
  id: string;
  /** Met before, or still only a shadow. */
  known: boolean;
  level: number;
  kind: "fodder" | "rare" | "boss";
}
export interface DungeonFacts {
  /** Its boss has fallen, on any difficulty. */
  conquered: boolean;
  tiers: { id: TierId; label: string; open: boolean; done: boolean; why?: string }[];
  recommended: number;
  underleveled: boolean;
  foes: FoeFact[];
  /** This difficulty is done already. */
  cleared: boolean;
  reward: string;
  /** What the harder difficulties pay on top. */
  bonus: string | null;
  gift: string | null;
  secret: string | null;
  enter: string;
}
export function dungeonFacts(save: PlayerSave, dungeon: Dungeon, tier: TierId, warbandLv: number): DungeonFacts {
  const done = (t: TierId) => isTierCleared(save, dungeon.id, t);
  const conquered = isDungeonCleared(save, dungeon.id);
  const known = (id: string, kind: FoeFact["kind"]) => save.bestiary[id]?.encountered === true || (kind === "boss" && conquered);
  const cleared = done(tier);
  // One band of monsters serves all of a dungeon's floors; read it off the first.
  const band = tierForFloorIn(dungeon, 1);
  const foe = (id: string, kind: FoeFact["kind"]): FoeFact => ({ id, known: known(id, kind), level: monsterLevelFor(dungeon, kind, tier), kind });
  const chest = CHEST_LABEL[effectiveBossChestTier(dungeon.id, tier)];
  const gifts = Object.values(milestoneUnlocksFor(dungeon.id)).filter((id) => !save.unlockedUnits.includes(id));
  const pay = TIER_REWARDS[tier];
  const shards = isCapstoneDungeon(dungeon.id) ? pay.shardsBossFirstClearCapstone : pay.shardsBossFirstClear;
  const level = tierMonsterLevel(dungeon.monsterLevel, tier);
  return {
    conquered,
    tiers: TIER_IDS.map((id) => {
      const [open, below] = [isTierUnlocked(id, done), prevTier(id)];
      return { id, label: TIER_LABEL[id], open, done: done(id), why: open || !below ? undefined : `Clear ${TIER_LABEL[below]} first` };
    }),
    recommended: Math.min(LEVEL_CAP, level + 1),
    underleveled: warbandLv < level,
    foes: [
      // Cheapest first: the wave's bread before its butter.
      ...Object.keys(band.monsters).sort((a, b) => band.monsters[a] - band.monsters[b]).map((id) => foe(id, "fodder")),
      ...(dungeon.quest ? [foe(dungeon.quest.spawnId, "rare")] : []),
      foe(band.boss, "boss"),
    ],
    cleared,
    reward: cleared ? `Cleared \u00b7 descend again to farm the boss (${chest})` : `Descend and slay the boss for a ${chest}${tier === "normal" ? " + recruits" : ""}`,
    bonus: tier === "normal" ? null : `\u00d7${pay.xpMult} XP \u00b7 \u00d7${pay.goldMult} gold${cleared ? "" : ` \u00b7 +${shards} \u25c6 on the first clear`}`,
    gift: tier === "normal" && gifts.length ? `${gifts.length === 1 ? "Recruit" : "Recruits"} on clear: ${gifts.map((id) => getUnitDef(id).name).join(", ")}` : null,
    secret: openQuest(dungeon, save)?.hint ?? null,
    enter: cleared ? `Descend Again \u2014 ${TIER_LABEL[tier]}` : tier === "normal" ? "Enter Dungeon" : `Enter Dungeon \u2014 ${TIER_LABEL[tier]}`,
  };
}
