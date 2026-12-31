// ============================================================================
// What the Dungeon Atlas says and allows, apart from how it looks
// (components/keep/KeepAtlas asks here).
// ============================================================================

import {
  dungeonLevel,
  getDungeon,
  isCapstoneDungeon,
  milestoneUnlocksFor,
  monsterLevelFor,
  recommendedLevel,
  tierForFloorIn,
  type Dungeon,
} from "@/data/dungeons";
import type { TrailNode } from "@/data/atlasLayout";
import { questUnlockIds } from "@/data/depths";
import { kingRise, RIFT } from "@/data/rift";
import { keyAfterLoss, keyAfterWin, keyCrowd, TWISTS, twistsOf } from "@/data/keys";
import { isTierUnlocked, prevTier, TIER_IDS, TIER_LABEL, type TierId } from "@/data/tiers";
import { getUnitDef } from "@/data/units";
import { BOSS_CHEST, CHEST_LABEL, keyChest, keyShards, TIER_REWARDS } from "@/meta/economy";
import { averageDeckLevel, LEVEL_CAP, levelFromXp, xpPay } from "@/meta/leveling";
import { effectiveBossChestTier } from "@/meta/rewards";
import { isDungeonCleared, isTierCleared, keyOf, type PlayerSave } from "@/state/persistence";
import { markAllSeen, pendingUnlocks, readAtlasSeen } from "./atlasSeen";

/** How far whoever sits in there has risen above his first level: only the King does. */
const riseIn = (save: PlayerSave, dungeon: Dungeon): number => (dungeon.id === RIFT.id ? kingRise(save.hearts.won) : 0);
/** What the map advises for it: the dungeon's own level, and the King's rise on top. */
export const advisedLevel = (save: PlayerSave, dungeon: Dungeon, tier: TierId, key = 0): number =>
  Math.min(LEVEL_CAP, recommendedLevel(dungeon, tier, key) + riseIn(save, dungeon));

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
    .map((n) => ({ nodeId: n.id, text: getDungeon(n.id).entryHint }));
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
/** What a dungeon is entered at: a difficulty, or its key (data/keys). */
export type Pick = TierId | "key";
/** The ones its card has to choose from: the key shows from the day Elite stands open. */
export const picksOf = (save: PlayerSave, dungeonId: string): Pick[] => {
  const { only } = getDungeon(dungeonId);
  return only ? [only] : isTierUnlocked("elite", (t) => isTierCleared(save, dungeonId, t)) ? [...TIER_IDS, "key"] : [...TIER_IDS];
};

export interface DungeonFacts {
  /** Its boss has fallen, on any difficulty. */
  conquered: boolean;
  /** None where there is only one. */
  tiers: { id: Pick; label: string; open: boolean; done: boolean; why?: string }[];
  /** The key it would be entered with, 0 = none. */
  key: number;
  /** What the key brings with it, a sentence each. */
  twists: string[];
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
export function dungeonFacts(save: PlayerSave, dungeon: Dungeon, pick: Pick, warbandLv: number): DungeonFacts {
  const held = keyOf(save, dungeon.id);
  const tier = pick === "key" ? "elite" : pick;
  const key = pick === "key" ? Math.max(1, held) : 0;
  const done = (t: TierId) => isTierCleared(save, dungeon.id, t);
  const conquered = isDungeonCleared(save, dungeon.id);
  const known = (id: string, kind: FoeFact["kind"]) => save.bestiary[id]?.encountered === true || (kind === "boss" && conquered);
  const cleared = key === 0 && done(tier);
  // One band of monsters serves all of a dungeon's floors; read it off the first. (Only the
  // rift has others in every room.)
  const band = { ...tierForFloorIn(dungeon, 1), ...(dungeon.only && { monsters: Object.assign({}, ...dungeon.tiers.map((t) => t.monsters)) as Record<string, number> }) };
  // (The Fallen King comes back stronger, and leaves a heart behind every time.)
  const inRift = dungeon.id === RIFT.id;
  const rise = riseIn(save, dungeon);
  const foe = (id: string, kind: FoeFact["kind"]): FoeFact => ({ id, known: known(id, kind), level: monsterLevelFor(dungeon, kind, tier, key) + (kind === "boss" ? rise : 0), kind });
  const chest = CHEST_LABEL[effectiveBossChestTier(dungeon.id, tier)];
  const gifts = Object.values(milestoneUnlocksFor(dungeon.id)).filter((id) => !save.unlockedUnits.includes(id));
  const pay = TIER_REWARDS[tier];
  const shards = isCapstoneDungeon(dungeon.id) ? pay.shardsBossFirstClearCapstone : pay.shardsBossFirstClear;
  const level = dungeonLevel(dungeon, tier, key);
  // XP next to what the same dungeon pays on Normal.
  const xp = Math.round((xpPay(level) / xpPay(dungeon.levels.normal)) * 10) / 10;
  const words = key > 0
    ? {
        reward: `Slay the boss for ${keyChest(key) === "arcane" ? "an" : "a"} ${CHEST_LABEL[keyChest(key)]} + ${keyShards(key)} \u25c6`,
        bonus: `\u00d7${xp} XP \u00b7 \u00d7${pay.goldMult} gold. Win: +${keyAfterWin(key, true)}, or +${keyAfterWin(key, false)} if nobody falls. ${key > 1 ? `Lose: +${keyAfterLoss(key)}` : "Lose: it stays"}`,
        enter: `Enter Dungeon \u2014 Key +${key}`,
      }
    : null;
  return {
    conquered,
    key,
    twists: key > 0 ? [`${Math.round((keyCrowd(key) - 1) * 100)}% more monsters`, ...twistsOf(dungeon, key).map((t) => `${TWISTS[t].name}: ${TWISTS[t].says}`)] : [],
    tiers: (dungeon.only ? [] : picksOf(save, dungeon.id)).map((id) => {
      if (id === "key") return { id, label: held > 0 ? `+${held}` : "Key", open: held > 0, done: false, why: held > 0 ? undefined : `Clear ${TIER_LABEL.elite} first` };
      const [open, below] = [isTierUnlocked(id, done), prevTier(id)];
      return { id, label: TIER_LABEL[id], open, done: done(id), why: open || !below ? undefined : `Clear ${TIER_LABEL[below]} first` };
    }),
    recommended: advisedLevel(save, dungeon, tier, key),
    underleveled: warbandLv < Math.min(LEVEL_CAP, level),
    foes: [
      // Cheapest first: the wave's bread before its butter.
      ...Object.keys(band.monsters).sort((a, b) => band.monsters[a] - band.monsters[b]).map((id) => foe(id, "fodder")),
      ...(dungeon.quest ? [foe(dungeon.quest.spawnId, "rare")] : []),
      foe(band.boss, "boss"),
    ],
    cleared,
    reward: words ? words.reward : inRift ? (rise ? "A Demon Heart each time you beat him. He comes back stronger." : `Beat the Fallen King for a Demon Heart + a ${chest}`) : cleared ? `Cleared \u00b7 descend again to farm the boss (${CHEST_LABEL[BOSS_CHEST[tier]]})` : `Descend and slay the boss for a ${chest}${tier === "normal" ? " + recruits" : ""}`,
    bonus: words ? words.bonus : tier === "normal" ? null : `${dungeon.only ? "" : `\u00d7${xp} XP \u00b7 `}\u00d7${pay.goldMult} gold${cleared ? "" : ` \u00b7 +${shards} \u25c6 on the first clear`}`,
    gift: tier === "normal" && gifts.length ? `${gifts.length === 1 ? "Recruit" : "Recruits"} on clear: ${gifts.map((id) => getUnitDef(id).name).join(", ")}` : null,
    // (The other difficulties tell of it: the key's own words need the room.)
    secret: key > 0 ? null : openQuest(dungeon, save)?.hint ?? null,
    enter: words ? words.enter : cleared ? `Descend Again${dungeon.only ? "" : ` \u2014 ${TIER_LABEL[tier]}`}` : tier === "normal" || dungeon.only ? "Enter Dungeon" : `Enter Dungeon \u2014 ${TIER_LABEL[tier]}`,
  };
}
