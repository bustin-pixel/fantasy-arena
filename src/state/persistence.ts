// ============================================================================
// Persistence layer
// A thin wrapper around localStorage. Isolated behind an interface so that when
// multiplayer arrives, this can be swapped for a server-backed store WITHOUT
// touching the rest of the app. Migration is a pure function (migrateSave) so
// Vitest can exercise it headlessly — loadSave only does the storage I/O.
// ============================================================================

import type { Deeds, ItemLoadouts } from "@/types";
import { DECKABLE_UNIT_IDS, SLAYER_MONSTER_IDS, UNITS } from "@/data/units";
import { firstKey } from "@/data/keys";
import { STARTER_UNIT_IDS } from "@/meta/economy";
import { TOTAL_XP_CAP } from "@/meta/leveling";
import { sanitizeFound, sanitizeItems, sanitizeLoadouts, withFound, type FoundGear } from "@/meta/inventory";
import { sanitizeEverHeld, withEverHeld, type MaterialId } from "@/meta/materials";
import { sanitizeShop, type ShopState } from "@/meta/shop";
import { sanitizeBoost, sanitizeStones, type StoneBag } from "@/meta/stones";
import { sanitizeQuests, type QuestSaveState } from "@/meta/quests";
import {
  sanitizeMonthlySaga,
  sanitizePendingPicks,
  sanitizeWeeklyQuests,
  type MonthlySagaState,
  type WeeklyQuestState,
} from "@/meta/questCycles";
import { freshSmith, sanitizeSmith, type SmithSave } from "@/meta/smith";
import { keptQualities, sanitizeDeeds, sanitizeHearts, sanitizeQualities, type HeartSave } from "@/meta/promotion";
import { allBroken, freshSeals, intoRounds, risen, sanitizeSeals, wonOn, type SealSave } from "@/meta/seals";
import type { Qualities } from "@/data/promotions";
import type { PendingPick } from "@/meta/rewards";
import {
  freshGuides,
  sanitizeGuides,
  veteranGuides,
  type GuideSaveState,
} from "@/meta/guides";
import { DEFAULT_AVATAR_ID, isAvatarUnlocked } from "@/meta/avatars";
import {
  computeRetroBestiaryRewards,
  earnedTitleIds,
} from "@/meta/bestiaryRewards";
import {
  addCommanderXp,
  commanderLevelFromXp,
  sanitizeEquippedSpell,
  sanitizeTalentAllocation,
  talentPointsForLevel,
  type SpellId,
  type TalentAllocation,
} from "@/meta/commander";
import {
  DUNGEON_IDS,
  DUNGEONS,
  getDungeon,
  isPlace,
  milestoneUnlocksFor,
  QUEST_LOCKED_UNITS,
} from "@/data/dungeons";
import { trialRift } from "./trial";
import { RIFT } from "@/data/rift";
import { prevTier, TIER_IDS, type TierId } from "@/data/tiers";

/** Compendium knowledge of one unit/monster. Encountered = faced it in battle
 *  (silhouette + name); defeated = it died to you at least once (full page). */
export interface BestiaryEntry {
  encountered: boolean;
  defeated: boolean;
}

/** Per-dungeon PvE progress. Floors are linear within a dungeon, so one
 *  high-water mark each: floor N is a "first clear" iff N > highestClearedFloor. */
export interface DungeonProgress {
  /** Highest floor with a recorded victory in this dungeon; 0 = none yet. */
  highestClearedFloor: number;
  /** Difficulty tiers whose boss has been beaten HERE — monotonic one-way
   *  flags, absent = neither. Normal's cleared signal stays
   *  highestClearedFloor (the gate chain / world map read it). (Save v14.) */
  clearedTiers?: { hard?: boolean; elite?: boolean };
  /** How hard it could be entered before v30, when every dungeon opened its own difficulties: it
   *  stays open. Absent: it goes by the rounds alone (tierOpen). */
  open?: TierId;
  /** The key held here (data/keys), once it has been tried: absent, it is what
   *  `keyOf` says. (Save v22.) */
  key?: number;
}

/** A fresh progress map: every known dungeon at floor 0. */
function freshDungeonProgress(): Record<string, DungeonProgress> {
  const out: Record<string, DungeonProgress> = {};
  for (const id of DUNGEON_IDS) out[id] = { highestClearedFloor: 0 };
  return out;
}

/** A dungeon's cleared-floor high-water mark (0 if never played). */
export function highestClearedFloorOf(
  save: PlayerSave,
  dungeonId: string
): number {
  return save.dungeons[dungeonId]?.highestClearedFloor ?? 0;
}

/** Whether a dungeon's boss has been defeated (the dungeon is cleared). In the
 *  RNG "hunt for the boss" descent, clearing a dungeon writes its floor count
 *  as the high-water mark, so completion is `highestClearedFloor >= floors` —
 *  the same signal the gate chain and world-map "completed" state already read.
 *  (Legacy per-floor saves that reached the last floor read as cleared too.) */
export function isDungeonCleared(save: PlayerSave, dungeonId: string): boolean {
  return isPlace(dungeonId) && highestClearedFloorOf(save, dungeonId) >= getDungeon(dungeonId).floors;
}

/** Whether `dungeonId` is cleared AT `tier`: Normal reads the existing
 *  highestClearedFloor signal (untouched by the tier system); Hard/Elite read
 *  the v14 clearedTiers flags. */
export function isTierCleared(
  save: PlayerSave,
  dungeonId: string,
  tier: TierId
): boolean {
  return isPlace(dungeonId) && wonOn(save.dungeons, dungeonId, tier);
}

/** Whether a dungeon can be entered on a difficulty. Hard stands open everywhere once the last
 *  boss is dead on Normal, Elite once he is on Hard (the user, 2026-12-31); and his own
 *  mountain once the nine seals of that round are broken (meta/seals). What has been won, or
 *  stood open in a save from before the rounds, stays open. */
export function tierOpen(save: PlayerSave, dungeonId: string, tier: TierId): boolean {
  const kept = save.dungeons[dungeonId]?.open;
  if (isTierCleared(save, dungeonId, tier) || (kept && TIER_IDS.indexOf(tier) <= TIER_IDS.indexOf(kept))) return true;
  if (dungeonId === RIFT.id) return trialRift || (save.seals.round === tier && allBroken(save.seals));
  const below = prevTier(tier);
  return !below || isTierCleared(save, RIFT.id, below);
}
/** Whether the mountain over the Fallen Cathedral has split open, on any difficulty. */
export const riftOpen = (save: PlayerSave): boolean => TIER_IDS.some((tier) => tierOpen(save, RIFT.id, tier));

/** Whether 2.5x may be used in a battle: a dungeon has to have been beaten on that
 *  difficulty first (the user, 2026-12-28). A key is Elite, and only held once that is
 *  beaten. Everywhere else they are always there. */
export function speedsOpen(save: PlayerSave, mode: string, dungeonId: string, tier: TierId): boolean {
  return mode !== "depths" || isTierCleared(save, dungeonId, tier);
}

/** The key held for a dungeon: 0 until its Elite is cleared, then +1 or half the highest
 *  key there is, until it is tried and has a number of its own. */
export function keyOf(save: Pick<PlayerSave, "dungeons">, dungeonId: string): number {
  const d = save.dungeons[dungeonId];
  // (The rift and the yard have none.)
  if (d?.clearedTiers?.elite !== true || !(dungeonId in DUNGEONS)) return 0;
  return d.key ?? firstKey(Object.values(save.dungeons).map((o) => o.key ?? 0));
}

/** The hardest difficulty that stands open here: the one the atlas's card opens on. */
export function highestUnlockedTier(
  save: PlayerSave,
  dungeonId: string
): TierId {
  return [...TIER_IDS].reverse().find((tier) => tierOpen(save, dungeonId, tier)) ?? "normal";
}

/** Endless survival progress. Just the deepest wave ever reached, for now. */
export interface EndlessProgress {
  bestWave: number;
}

/** The player's best endless wave (0 if never played). */
export function endlessBestWave(save: PlayerSave): number {
  return save.endless?.bestWave ?? 0;
}

export interface PlayerSave {
  version: number;
  username: string;
  /** Profile icon — resolved via meta/avatars.getAvatar. Currently always a
   *  unit defId gated on unlockedUnits (avatar ⊆ unlocked, enforced in
   *  migrateSave like the deck). (Save v4.) */
  avatarId: string;
  /** The ACTIVE warband (unit ids), up to 4. Always equal to
   *  `warbands[activeWarband]` — kept as its own field so every reader (battle
   *  start, the atlas, quest facts, the battle grant) stays a plain
   *  `save.deck`. Only the state setters write it, and they write both. */
  deck: string[];
  /** The three saved warbands, each a sanitized deck (may be empty). Exactly
   *  WARBAND_COUNT entries. (Save v19.) */
  warbands: string[][];
  /** Index into `warbands` of the one in use, 0..WARBAND_COUNT-1. (Save v19.) */
  activeWarband: number;
  /** Local battle stats (wins/losses) — display only for now. */
  wins: number;
  losses: number;
  /** Compendium reveal state, keyed by defId. Recorded by the meta layer on
   *  battle end — the sim never learns about it. (Save v2.) */
  bestiary: Record<string, BestiaryEntry>;
  /** Spendable currency, earned from battles and chests. (Save v3.) */
  gold: number;
  /** Deckable unit ids the player owns. New saves start with the starter
   *  four; units added to the game AFTER a save reaches v3 arrive locked —
   *  they're drops/purchases, only the v2→v3 boundary grandfathers. */
  unlockedUnits: string[];
  /** Per-dungeon PvE progress, keyed by dungeonId (includes "depths"). Replaces
   *  the single `depths` high-water mark once multiple dungeons exist. (Save v6.) */
  dungeons: Record<string, DungeonProgress>;
  /** Units whose rare-spawn quest is complete → their (discounted) purchase is
   *  unlocked in the Collection. Distinct from unlockedUnits (owned): a quest
   *  makes a unit BUYABLE; gold still completes the recruit. (Save v5.) */
  questUnlocks: string[];
  /** Endless survival high-water mark. (Save v7.) */
  endless: EndlessProgress;
  /** Total battle XP per deckable unit id. LEVEL IS ALWAYS DERIVED from this
   *  via meta/leveling.levelFromXp — never store a level, so the two can't
   *  desync. Missing id = 0 XP = level 1. Clamped to TOTAL_XP_CAP. (Save v8.) */
  unitXp: Record<string, number>;
  /** Soul Shards — the premium currency. Earned from one-time first clears
   *  and a rare top-chest drip; spent on legendary-tier item merges. (Save v9.) */
  soulShards: number;
  /** Lumps of Starmetal: one makes a legendary forge certain. (Save v21.) */
  starmetal: number;
  /** XP Stones bought and not used yet, by kind (meta/stones). (Save v22.) */
  stones: StoneBag;
  /** Units a Double XP Stone was used on → dungeon rooms won that still pay them double.
   *  (Save v22.) */
  xpBoost: Record<string, number>;
  /** The best quality ever held of every line of gear (meta/inventory). (Save v23.) */
  found: FoundGear;
  /** Item inventory: STACK COUNTS keyed by ItemKey "lineId:quality:star"
   *  (equipped copies included — loadouts REFERENCE these stacks). The
   *  invariant references ≤ count is enforced by meta/inventory folds and
   *  re-enforced in migrateSave. (Save v9.) */
  items: Record<string, number>;
  /** Equipped item keys per unit defId (weapon/armor/trinket). (Save v9.) */
  loadouts: ItemLoadouts;
  /** Grubbins' shop bookkeeping — which local day the counters refer to, paid
   *  rerolls used, and shelf slots bought. The STOCK itself is never stored:
   *  it's re-derived from (day, rerolls) in meta/shop. (Save v10.) */
  shop: ShopState;
  /** Quest-board bookkeeping + accepted quests. Offers are never stored —
   *  re-derived from (day, refreshes) in meta/quests. (Save v11.) */
  quests: QuestSaveState;
  /** Consecutive chests opened without an item drop — at ITEM_PITY_THRESHOLD
   *  the next chest is forced to contain one. (Save v11.) */
  itemPity: number;
  /** Lifetime kills per monster defId (SLAYER_MONSTER_IDS only — heroes and
   *  summon-only defs never appear; PvE kills only, arena grants nothing).
   *  SLAYER LEVEL IS ALWAYS DERIVED from this via
   *  meta/slayer.slayerLevelFromKills — never store a level, the unitXp rule.
   *  Missing id = 0 kills. (Save v15.) */
  monsterKills: Record<string, number>;
  /** The EQUIPPED cosmetic title id, or null for none. The earned SET is always
   *  derived from bestiary + monsterKills (meta/bestiaryRewards.earnedTitleIds)
   *  — never stored, the unitXp rule; only the player's choice lives here, and
   *  it's cleared on load if no longer earned. (Save v16.) */
  title: string | null;
  /** Commander XP — the account-wide pool every battle feeds. LEVEL AND TALENT
   *  POINTS ARE ALWAYS DERIVED via meta/commander (the unitXp rule). (Save v17.) */
  commanderXp: number;
  /** Talent ranks bought, keyed by talent id. Sanitized on load by replaying
   *  the tree's gate rules, so it can never hold an unreachable build. (v17.) */
  talents: TalentAllocation;
  /** The EQUIPPED commander spell, or null. The UNLOCKED set is always derived
   *  from branch investment (the title rule); cleared on load if the pick is
   *  no longer unlocked. (Save v17.) */
  equippedSpell: SpellId | null;
  /** The week's contracts + their claim ledger. Unlike the daily board these
   *  ARE stored: they carry progress, and re-deriving them on read would let a
   *  mid-week unlock silently re-target a contract already in flight. Rolled
   *  and rolled over in meta/questCycles. (Save v18.) */
  weeklyQuests: WeeklyQuestState;
  /** The monthly saga's position in its chain. The theme itself is derived
   *  from the month index, never stored. (Save v18.) */
  monthlySaga: MonthlySagaState;
  /** Unresolved Legendary Reliquary relic choices, oldest first. A queue rather
   *  than one slot so a second Reliquary can't overwrite an unclaimed pick.
   *  (Save v18.) */
  pendingPicks: PendingPick[];
  /** New-player guides: which introductions / guides / dungeon cards have been
   *  seen, how many battles the player has come back from, and the gifts still
   *  owed. Rules in meta/guides. In the save (not a side key) so "Reset all
   *  progress" replays everything. (Save v20.) */
  guides: GuideSaveState;
  /** The smith's own road: his XP, the talents he was taught, how often in a row he
   *  has failed, and the pieces that cracked. Rules in meta/smith. (Save v24.) */
  smith: SmithSave;
  /** What each unit has done in all its battles: its milestones are counted from it. Only
   *  ever goes up. Rules in meta/promotion. (Save v28.) */
  deeds: Record<string, Deeds>;
  /** The Fallen King's Demon Hearts. (Save v28.) */
  hearts: HeartSave;
  /** Every material ever held (Demon Heart, Starmetal, each XP Stone): the Bag lists those, and
   *  goes on listing one when the last is used. Rules in meta/materials. (Save v31.) */
  everHeld: MaterialId[];
  /** The difficulties on which the Fallen King has told his story (data/kingStory). (Save v30.) */
  kingHeard: TierId[];
  /** And where he has been heard out on the edge of the hole. */
  kingLast: TierId[];
  /** How far above Uncommon each unit has come. (Save v26; in v29 whoever was born Rare or
   *  Epic before got that written down.) */
  unitQuality: Qualities;
  /** The Nine Seals: who carries the lamp, and how far it has come. Rules in
   *  meta/seals. (Save v27; once on every difficulty since v30.) */
  seals: SealSave;
}

// The key names the storage SLOT, not the schema — the version lives inside
// the payload, so bumping the schema must not change the key. It has changed once, and on
// purpose: the fresh start (the user, 2027-01-01: "is there a way to reset progress on
// everyone's save?", "everything"). Nobody's old slot is read any more, so everybody begins
// anew once, and it lies on the device untouched: a tab with the old game in it writes there
// and not over the new save, and putting BEFORE back in here brings all of it back.
const KEY = "fantasy-arena/save/v2";
const BEFORE = "fantasy-arena/save/v1";
/** Set once the player has read why (components/keep/KeepFresh). */
const TOLD = "fantasy-arena/fresh-start";
/** The first version of a save from after the fresh start: a backup code of an older one is
 *  refused (state/backup). */
export const FRESH_START = 32;

/** How many saved warbands the Armoury offers (the 1 / 2 / 3 switch). */
export const WARBAND_COUNT = 3;

export const DEFAULT_SAVE: PlayerSave = {
  version: 32,
  username: "Champion",
  avatarId: DEFAULT_AVATAR_ID,
  deck: [...STARTER_UNIT_IDS],
  warbands: [[...STARTER_UNIT_IDS], [], []],
  activeWarband: 0,
  wins: 0,
  losses: 0,
  bestiary: {},
  gold: 0,
  unlockedUnits: [...STARTER_UNIT_IDS],
  dungeons: freshDungeonProgress(),
  questUnlocks: [],
  endless: { bestWave: 0 },
  unitXp: {},
  soulShards: 0,
  starmetal: 0,
  stones: {},
  xpBoost: {},
  items: {},
  found: {},
  loadouts: {},
  shop: { day: -1, rerolls: 0, bought: [] },
  quests: { day: -1, refreshes: 0, taken: [], active: [] },
  itemPity: 0,
  monsterKills: {},
  title: null,
  commanderXp: 0,
  talents: {},
  equippedSpell: null,
  weeklyQuests: { week: -1, quests: [], claimed: [], sweepClaimed: false },
  monthlySaga: { month: -1, stage: 0, progress: 0 },
  pendingPicks: [],
  guides: freshGuides(),
  smith: freshSmith(),
  deeds: {},
  hearts: { held: 0, pieces: 0, won: 0 },
  everHeld: [],
  kingHeard: [],
  kingLast: [],
  unitQuality: {},
  seals: freshSeals(),
};

export function loadSave(): PlayerSave {
  try {
    const raw = localStorage.getItem(KEY);
    return migrateSave(raw ? (JSON.parse(raw) as Partial<PlayerSave>) : null);
  } catch {
    return migrateSave(null);
  }
}

/** Pure migration: raw parsed JSON of ANY version (or null for a brand-new
 *  player) → a valid current-version save. Versioned merge: defaults fill any
 *  fields an older save lacks, then version-specific rules apply on top. */
export function migrateSave(parsed: Partial<PlayerSave> | null): PlayerSave {
  if (!parsed || typeof parsed !== "object") {
    return structuredCloneSave(DEFAULT_SAVE);
  }
  const merged: PlayerSave = { ...structuredCloneSave(DEFAULT_SAVE), ...parsed };
  merged.bestiary = { ...(parsed.bestiary ?? {}) };
  // v6: per-dungeon progress map. Migrate the legacy single Depths high-water
  // mark (parsed.depths, pre-v6) into dungeons.depths; drop unknown ids.
  const dungeons = freshDungeonProgress();
  const legacyDepths = (parsed as { depths?: { highestClearedFloor?: number } })
    .depths?.highestClearedFloor;
  if (typeof legacyDepths === "number") {
    dungeons.depths.highestClearedFloor = Math.max(0, legacyDepths);
  }
  for (const [id, prog] of Object.entries(parsed.dungeons ?? {})) {
    if (isPlace(id)) {
      dungeons[id] = {
        highestClearedFloor: Math.max(0, prog?.highestClearedFloor ?? 0),
      };
      // v14: per-tier clear flags — strict `=== true` booleans only, ladder
      // invariant enforced generously (elite implies hard, like the v12/v13
      // retro-grants); junk shapes and empty objects drop the field entirely.
      const rawTiers = prog?.clearedTiers;
      if (rawTiers && typeof rawTiers === "object") {
        const elite = rawTiers.elite === true;
        const hard = rawTiers.hard === true || elite;
        if (hard) {
          dungeons[id].clearedTiers = elite
            ? { hard: true, elite: true }
            : { hard: true };
        }
      }
      const kept = TIER_IDS.find((t) => t !== "normal" && t === prog?.open);
      if (kept) dungeons[id].open = kept;
      if (typeof prog?.key === "number" && Number.isFinite(prog.key) && dungeons[id].clearedTiers?.elite) {
        dungeons[id].key = Math.max(1, Math.floor(prog.key));
      }
    }
  }
  merged.dungeons = dungeons;
  delete (merged as unknown as { depths?: unknown }).depths; // drop legacy field
  merged.gold = Math.max(0, parsed.gold ?? 0);
  // Quest-unlock progress — keep only ids that are still quest-locked units
  // (defensive against removed units / hand-edited saves).
  merged.questUnlocks = [...(parsed.questUnlocks ?? [])].filter((id) =>
    QUEST_LOCKED_UNITS.has(id)
  );
  // v13: the Sealed Vault quest now ALSO unlocks the Archmage himself. A save
  // that already completed it (Aegis Knight buyable or bought) gets the
  // Archmage's purchase retroactively. Idempotent + monotonic, like the v12
  // gift retro-grant — safe on every load.
  if (
    (merged.questUnlocks.includes("aegis_knight") ||
      (parsed.unlockedUnits ?? []).includes("aegis_knight")) &&
    !merged.questUnlocks.includes("archmage")
  ) {
    merged.questUnlocks.push("archmage");
  }
  // v7: endless survival high-water mark (defaults to 0 for older saves).
  merged.endless = { bestWave: Math.max(0, parsed.endless?.bestWave ?? 0) };
  // v8: per-unit XP — keep only deckable ids with finite values, floored and
  // clamped to [0, TOTAL_XP_CAP] (defensive against hand-edited saves).
  const unitXp: Record<string, number> = {};
  for (const [id, xp] of Object.entries(parsed.unitXp ?? {})) {
    if (!DECKABLE_UNIT_IDS.includes(id)) continue;
    if (typeof xp !== "number" || !Number.isFinite(xp)) continue;
    unitXp[id] = Math.min(TOTAL_XP_CAP, Math.max(0, Math.floor(xp)));
  }
  merged.unitXp = unitXp;
  // v9: Soul Shards + item inventory + per-unit loadouts. The sanitizers
  // rebuild both maps defensively (parseable keys, slot-type match, and the
  // references ≤ count invariant) — see meta/inventory.
  const rawShards = Number(parsed.soulShards ?? 0);
  merged.soulShards = Number.isFinite(rawShards)
    ? Math.max(0, Math.floor(rawShards))
    : 0;
  // v21: Starmetal. Older saves simply have none.
  const rawStarmetal = Number(parsed.starmetal ?? 0);
  merged.starmetal = Number.isFinite(rawStarmetal) ? Math.max(0, Math.floor(rawStarmetal)) : 0;
  // v22: XP Stones and the double XP they give. Older saves have neither.
  merged.stones = sanitizeStones(parsed.stones);
  merged.xpBoost = sanitizeBoost(parsed.xpBoost, DECKABLE_UNIT_IDS);
  merged.items = sanitizeItems(parsed.items);
  // v23: what gear was ever found. An older save has found what is in its bag.
  merged.found = withFound({ items: merged.items, found: sanitizeFound(parsed.found) }).found;
  merged.loadouts = sanitizeLoadouts(
    parsed.loadouts,
    merged.items,
    DECKABLE_UNIT_IDS
  );
  // v10: shop bookkeeping — rebuilt defensively; older saves get the fresh
  // "never visited" state (day -1), which normalizes on first shop open.
  merged.shop = sanitizeShop(parsed.shop);
  // v11: quest-board bookkeeping + accepted quests, and the item-pity counter.
  merged.quests = sanitizeQuests(parsed.quests);
  const rawPity = Number(parsed.itemPity ?? 0);
  merged.itemPity = Number.isFinite(rawPity)
    ? Math.max(0, Math.floor(rawPity))
    : 0;
  // v15: lifetime monster kills — keep only slayer-trackable ids with finite
  // values, floored and clamped ≥ 0 (defensive against hand-edited saves).
  const monsterKills: Record<string, number> = {};
  for (const [id, n] of Object.entries(parsed.monsterKills ?? {})) {
    if (!SLAYER_MONSTER_IDS.has(id)) continue;
    if (typeof n !== "number" || !Number.isFinite(n)) continue;
    monsterKills[id] = Math.max(0, Math.floor(n));
  }
  merged.monsterKills = monsterKills;
  // v16: the equipped title — kept only while it's still in the DERIVED earned
  // set (a title can't be un-earned today, but this stays honest if a boss or
  // dungeon is ever removed). Runs after bestiary + monsterKills are final.
  merged.title =
    typeof parsed.title === "string" &&
    earnedTitleIds(merged.bestiary, merged.monsterKills).includes(parsed.title)
      ? parsed.title
      : null;
  // v16: one-time bestiary retro-grant. Everything this save already
  // discovered, every slayer threshold already crossed, and every already-
  // complete Compendium book pays its reward ONCE, so the feature doesn't
  // silently skip a veteran's whole back catalog. Version-gated (not
  // idempotent-by-nature like the v12 gift grant — this one MOVES currency),
  // so it fires exactly once per save and never on a brand-new account.
  if ((parsed.version ?? 1) < 16) {
    const retro = computeRetroBestiaryRewards(merged.bestiary, merged.monsterKills);
    merged.gold += retro.gold;
    merged.soulShards += retro.shards;
  }
  // v17: the Commander — XP pool clamped, talents replayed through the tree's
  // gate rules against the points the CLAMPED level actually grants, and the
  // equipped spell kept only while still unlocked. Older saves start at the
  // zero state (no retro-grant — XP simply starts accruing).
  const rawCommanderXp = Number(parsed.commanderXp ?? 0);
  merged.commanderXp = Number.isFinite(rawCommanderXp)
    ? addCommanderXp(0, Math.floor(rawCommanderXp))
    : 0;
  merged.talents = sanitizeTalentAllocation(
    parsed.talents,
    talentPointsForLevel(commanderLevelFromXp(merged.commanderXp))
  );
  merged.equippedSpell = sanitizeEquippedSpell(
    parsed.equippedSpell,
    merged.talents
  );

  // v18: weekly contracts, the monthly saga, and pending Reliquary relic
  // choices. All three rebuild defensively from whatever is on disk; older
  // saves land on the "never seen" states, which the first normalize turns
  // into a live board. No retro-grant — a cycle that never ran owes nothing.
  merged.weeklyQuests = sanitizeWeeklyQuests(parsed.weeklyQuests);
  merged.monthlySaga = sanitizeMonthlySaga(parsed.monthlySaga);
  merged.pendingPicks = sanitizePendingPicks(parsed.pendingPicks);

  // v24: the smith learns. Older saves start with one who has yet to.
  merged.smith = sanitizeSmith(parsed.smith);

  // v28: milestones. Older saves start counting now: nobody wrote down what a unit had done
  // before. (The copies and the Hard wins of v26 are gone; they were never on the live site.)
  merged.deeds = sanitizeDeeds(parsed.deeds);
  merged.hearts = sanitizeHearts(parsed.hearts);
  // v31: the materials ever held. An older save has held what it holds now.
  merged.everHeld = withEverHeld({ hearts: merged.hearts, starmetal: merged.starmetal, stones: merged.stones, everHeld: sanitizeEverHeld(parsed.everHeld) }).everHeld;
  for (const heard of ["kingHeard", "kingLast"] as const) merged[heard] = TIER_IDS.filter((t) => Array.isArray(parsed[heard]) && parsed[heard].includes(t));
  for (const old of ["unitCopies", "hardWins"]) delete (merged as unknown as Record<string, unknown>)[old];
  merged.unitQuality = sanitizeQualities(parsed.unitQuality);

  // v27: the Nine Seals. Nobody has been given the lamp yet; whoever has won a dungeon on
  // Hard hears the knocking at once.
  merged.seals = sanitizeSeals(parsed.seals);
  // v30: the quest is there once on every difficulty, and the last boss of one opens the next.
  // What stood open before stays open, and what has been beaten on Normal counts.
  if ((parsed.version ?? 1) < 30) {
    for (const id of DUNGEON_IDS) {
      const d = merged.dungeons[id];
      if (isTierCleared(merged, id, "normal")) d.open = isTierCleared(merged, id, "hard") ? "elite" : "hard";
    }
    if (allBroken(merged.seals)) merged.dungeons[RIFT.id] = { ...(merged.dungeons[RIFT.id] ?? { highestClearedFloor: 0 }), open: "elite" };
    merged.seals = intoRounds(merged.seals, merged.dungeons);
  }
  // (Whoever had all nine before they made a Legendary of anybody.)
  merged.unitQuality = risen(merged).unitQuality;

  // v20: new-player guides. A save from before they existed is never
  // interrupted: everything reads as seen and no gift is owed (the guides are
  // still replayable from Settings). Only a brand-new save (the null branch
  // above) starts with nothing seen and the three gifts owed.
  const battlesSoFar =
    Math.max(0, Number(parsed.wins) || 0) + Math.max(0, Number(parsed.losses) || 0);
  merged.guides =
    (parsed.version ?? 1) < 20
      ? veteranGuides(battlesSoFar)
      : sanitizeGuides(parsed.guides, battlesSoFar);

  // Grandfathering: saves from before the unlock system keep every unit that
  // exists today — EXCEPT quest-locked ones, whose purchase must always be
  // earned via the quest. Only this one-time boundary is generous; post-v3
  // saves meet new units as locked drops/purchases.
  if ((parsed.version ?? 1) < 3) {
    merged.unlockedUnits = DECKABLE_UNIT_IDS.filter(
      (id) => !QUEST_LOCKED_UNITS.has(id)
    );
  } else {
    // Defensive: drop unknown/non-deckable ids, and starters are always owned.
    const owned = new Set(
      (parsed.unlockedUnits ?? []).filter((id) =>
        DECKABLE_UNIT_IDS.includes(id)
      )
    );
    for (const id of STARTER_UNIT_IDS) owned.add(id);
    // v25: the Cleric took the Warrior's place among the starters. Whoever played
    // before that keeps the Warrior (and has just been handed the Cleric).
    if ((parsed.version ?? 1) < 25) owned.add("warrior");
    // v12: retro-grant per-dungeon gifts the player has already earned — any
    // gift whose floor is at/below that dungeon's cleared high-water mark.
    // Idempotent + monotonic (only ever adds), so it's safe on every load and
    // covers saves made before a dungeon's gift existed.
    for (const dungeonId of DUNGEON_IDS) {
      const cleared = merged.dungeons[dungeonId]?.highestClearedFloor ?? 0;
      for (const [floorStr, unitId] of Object.entries(
        milestoneUnlocksFor(dungeonId)
      )) {
        if (Number(floorStr) <= cleared) owned.add(unitId);
      }
    }
    merged.unlockedUnits = [...owned];
  }

  // v29: everybody but the ten Legendaries starts Uncommon. Whoever is owned already stays
  // what it was: Rare or Epic (the user, 2026-12-30).
  if ((parsed.version ?? 1) < 29) merged.unitQuality = keptQualities(merged.unlockedUnits, merged.unitQuality);

  merged.username = sanitizeUsername(
    typeof parsed.username === "string" ? parsed.username : "",
    DEFAULT_SAVE.username
  );
  merged.avatarId = sanitizeAvatarId(parsed.avatarId, merged.unlockedUnits);

  merged.version = DEFAULT_SAVE.version;

  // v19: three saved warbands. A save that already has them keeps them (each
  // re-sanitized, padded/truncated to WARBAND_COUNT) — and an empty ACTIVE one
  // stays empty across a reload: with three slots an empty warband is a normal
  // state the player chose. An older save's single deck becomes warband 1 (the
  // others start empty) and keeps the pre-v19 load rule: never boot into an
  // empty warband — refill with whatever of the default deck the player owns.
  if (Array.isArray(parsed.warbands)) {
    merged.warbands = sanitizeWarbands(parsed.warbands, merged.unlockedUnits);
    merged.activeWarband = sanitizeWarbandIndex(parsed.activeWarband);
  } else {
    let legacy = sanitizeDeck(
      Array.isArray(parsed.deck) ? parsed.deck : DEFAULT_SAVE.deck,
      merged.unlockedUnits
    );
    if (legacy.length === 0) {
      legacy = DEFAULT_SAVE.deck.filter((id) =>
        merged.unlockedUnits.includes(id)
      );
    }
    merged.warbands = sanitizeWarbands([legacy], merged.unlockedUnits);
    merged.activeWarband = 0;
  }
  // The one invariant: `deck` IS the active warband (a stale `deck` on disk
  // never wins over the warbands it should mirror).
  merged.deck = [...merged.warbands[merged.activeWarband]];
  return merged;
}

/** Exactly WARBAND_COUNT sanitized decks: junk entries become empty warbands,
 *  extras are dropped, missing ones are padded. Each warband independently
 *  obeys the deck rules (owned, no dupes, max four). */
export function sanitizeWarbands(
  raw: unknown,
  unlockedUnits: readonly string[]
): string[][] {
  const list = Array.isArray(raw) ? raw : [];
  const out: string[][] = [];
  for (let i = 0; i < WARBAND_COUNT; i++) {
    const entry = list[i];
    const ids = Array.isArray(entry)
      ? entry.filter((id): id is string => typeof id === "string")
      : [];
    out.push(sanitizeDeck(ids, unlockedUnits));
  }
  return out;
}

/** Pure setter: replace the ACTIVE warband (sanitized — the deck ⊆ unlocked
 *  rules hold at the state boundary, not just in the UI) and mirror it into
 *  `deck`. May produce an empty warband; that is a valid interactive state. */
export function withActiveDeck(save: PlayerSave, deck: string[]): PlayerSave {
  const clean = sanitizeDeck(deck, save.unlockedUnits);
  const warbands = save.warbands.map((w, i) =>
    i === save.activeWarband ? clean : w
  );
  return { ...save, warbands, deck: [...clean] };
}

/** Pure setter: switch which saved warband is in use. Out-of-range or
 *  non-integer indices are a no-op (same object back). */
export function withActiveWarband(save: PlayerSave, index: number): PlayerSave {
  if (sanitizeWarbandIndex(index) !== index || index === save.activeWarband) {
    return save;
  }
  return { ...save, activeWarband: index, deck: [...save.warbands[index]] };
}

/** A warband index clamped to a valid slot; anything malformed → 0. */
export function sanitizeWarbandIndex(raw: unknown): number {
  return typeof raw === "number" &&
    Number.isInteger(raw) &&
    raw >= 0 &&
    raw < WARBAND_COUNT
    ? raw
    : 0;
}

/** Deep-ish copy so callers can't mutate DEFAULT_SAVE through a returned save. */
function structuredCloneSave(save: PlayerSave): PlayerSave {
  return {
    ...save,
    deck: [...save.deck],
    warbands: save.warbands.map((w) => [...w]),
    bestiary: { ...save.bestiary },
    unlockedUnits: [...save.unlockedUnits],
    dungeons: Object.fromEntries(
      Object.entries(save.dungeons).map(([id, p]) => [
        id,
        {
          ...p,
          ...(p.clearedTiers ? { clearedTiers: { ...p.clearedTiers } } : {}),
        },
      ])
    ),
    questUnlocks: [...save.questUnlocks],
    endless: { ...save.endless },
    unitXp: { ...save.unitXp },
    stones: { ...save.stones },
    xpBoost: { ...save.xpBoost },
    items: { ...save.items },
    loadouts: Object.fromEntries(
      Object.entries(save.loadouts).map(([id, l]) => [id, { ...l }])
    ),
    shop: { ...save.shop, bought: [...save.shop.bought] },
    quests: {
      ...save.quests,
      taken: [...save.quests.taken],
      active: save.quests.active.map((q) => ({ ...q })),
    },
    monsterKills: { ...save.monsterKills },
    talents: { ...save.talents },
    weeklyQuests: {
      ...save.weeklyQuests,
      quests: save.weeklyQuests.quests.map((q) => ({ ...q })),
      claimed: [...save.weeklyQuests.claimed],
    },
    monthlySaga: { ...save.monthlySaga },
    pendingPicks: save.pendingPicks.map((p) => ({
      ...p,
      options: [...p.options],
    })),
    guides: {
      ...save.guides,
      seen: [...save.guides.seen],
      gifts: { ...save.guides.gifts },
    },
    smith: { xp: save.smith.xp, talents: { ...save.smith.talents }, streak: { ...save.smith.streak }, cracked: { ...save.smith.cracked } },
    deeds: Object.fromEntries(Object.entries(save.deeds).map(([id, d]) => [id, { ...d }])),
    hearts: { ...save.hearts },
    everHeld: [...save.everHeld],
    kingHeard: [...save.kingHeard],
    kingLast: [...save.kingLast],
    unitQuality: { ...save.unitQuality },
    seals: { ...save.seals, broken: [...save.seals.broken] },
  };
}

/** Enforce deck rules: drop unknown ids, locked units and dupes, and keep four. (Any number
 *  of them may be Legendary since 2026-12-31: what that costs is pressOf in data/promotions.) The deck ⊆ unlocked invariant lives here — grandfathered
 *  saves unlock everything first, so their decks pass through untouched.
 *  May return [] (an empty warband is a valid interactive state — Clear);
 *  the never-boot-empty fallback lives in migrateSave, not here. */
export function sanitizeDeck(
  deck: string[],
  unlockedUnits: readonly string[]
): string[] {
  const out: string[] = [];
  for (const id of deck) {
    if (!UNITS[id]) continue; // unknown / removed unit
    if (!unlockedUnits.includes(id)) continue; // locked
    if (out.includes(id)) continue;
    out.push(id);
    if (out.length >= 4) break;
  }
  return out;
}

export const MAX_USERNAME_LENGTH = 16;

/** Normalize a profile name: strip control/format characters, collapse
 *  whitespace runs, trim, and cap the length (by code point, so a trailing
 *  emoji is dropped whole rather than split into a lone surrogate). An input
 *  that sanitizes to nothing yields the fallback — "clear the field and hit
 *  Done" reverts rather than resets. Permissive otherwise (unicode is fine):
 *  this is a local solo game; a future PvP server re-validates its own rules. */
export function sanitizeUsername(raw: string, fallback: string): string {
  // Whitespace collapses FIRST so a newline becomes a word break ("a\nb" →
  // "a b") instead of silently gluing words together; remaining Cc/Cf
  // (bells, zero-widths, bidi controls) then strip outright.
  const cleaned = raw
    .replace(/\s+/g, " ")
    .replace(/[\p{Cc}\p{Cf}]/gu, "")
    .trim();
  const capped = [...cleaned].slice(0, MAX_USERNAME_LENGTH).join("").trim();
  return capped.length > 0 ? capped : fallback;
}

/** Avatar ⊆ unlocked, the profile twin of the deck invariant. Unknown ids
 *  (removed units, hand-edited saves) and locked units fall back to the
 *  default — which is a starter, so it's always owned. */
export function sanitizeAvatarId(
  id: unknown,
  unlockedUnits: readonly string[]
): string {
  return typeof id === "string" && isAvatarUnlocked(id, unlockedUnits)
    ? id
    : DEFAULT_AVATAR_ID;
}

export function writeSave(save: PlayerSave): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(save));
  } catch {
    // Storage may be unavailable (private mode); fail soft.
  }
}

/** Whether this player had a save from before the fresh start and has not been told of it. */
export function freshStartUntold(): boolean {
  try {
    return localStorage.getItem(BEFORE) !== null && localStorage.getItem(TOLD) === null;
  } catch {
    return false;
  }
}

export function freshStartTold(): void {
  try {
    localStorage.setItem(TOLD, "told");
  } catch {
    // Storage may be unavailable: then there is no old save to tell of either.
  }
}

/** Wipe all progress (deck, gold, unlocks). Settings live under their own key
 *  and survive. Callers should reload the app so React state re-initializes. */
export function resetSave(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // Storage may be unavailable — nothing to wipe.
  }
}
