// ============================================================================
// Battle rewards — pure, seeded, meta-layer only.
// The sim never learns about rewards: the React layer calls these AFTER a
// match resolves, with a chest seed generated at drop time (generateSeed()
// in the caller, never here). Same seed + same inputs → identical contents,
// so a future server can re-roll and verify any claimed drop.
// ============================================================================

import type { BattleMode } from "@/hooks/useBattleEngine"; // type-only: erased at runtime
import type { ItemLoadouts } from "@/types";
import { PIECES_ON } from "@/data/milestones";
import { RIFT } from "@/data/rift";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { questRequiredUnits, questUnlockIds } from "@/data/depths";
import { RARITIES } from "@/data/rarities";
import {
  bossChestTierFor,
  dungeonLevel,
  getDungeon,
  isCapstoneDungeon,
  QUEST_LOCKED_UNITS,
  questForFloorIn,
} from "@/data/dungeons";
import {
  richChestBump,
  TREASURE_ROOM_TIERS,
  type EncounterKind,
} from "@/data/encounters";
import { BEST_CHEST } from "@/data/roomSecrets";
import {
  BASE_LINES_BY_SLOT,
  ITEM_SLOTS,
  luckyCoinBonus,
  makeItemKey,
  signatureLineFor,
  ITEM_QUALITIES,
  type ItemQuality,
} from "@/data/items";
import { RNG } from "@/utils/rng";
import {
  BOSS_CHEST,
  bumpChestTier,
  CHEST_TIER_ORDER,
  CHEST_GOLD_RANGE,
  CHEST_UNIT_CHANCE,
  DUPLICATE_GOLD,
  ENDLESS_GOLD,
  endlessMilestoneChestTier,
  freshMilestonesCrossed,
  GOLD_REWARDS,
  ITEM_DROP_CHANCE,
  ITEM_PITY_THRESHOLD,
  ITEM_QUALITY_WEIGHTS,
  relicChance,
  ROOM_ITEM_CHANCE,
  keyChest,
  keyShards,
  replayGoldFor,
  SHARD_CHEST_DRIP,
  SHARD_REWARDS,
  SIGNATURE_DROP_CHANCE,
  STARMETAL_BOSS_CHANCE,
  TIER_REWARDS,
  type ChestTier,
} from "./economy";
import { ENDLESS_FINAL_WAVE } from "@/data/endless";
import { XP_REWARDS, xpPay } from "./leveling";
import {
  computeBattleBestiaryRewards,
  type BestiaryMap,
  type BestiaryRewardResult,
} from "./bestiaryRewards";
import type { TierId } from "@/data/tiers";
import { keyAfterLoss, keyAfterWin } from "@/data/keys";

/** One thing inside a chest. A discriminated union so later slices can add
 *  entries without touching existing code — contents are granted instantly
 *  and never persisted, so there's no migration. Items drop at 1★ (stars come
 *  from merging, never from drops). */
export type ChestContent =
  | { kind: "gold"; amount: number }
  | { kind: "unit"; unitId: string }
  /** One that is owned already: gold, and a copy of it (meta/promotion). */
  | { kind: "duplicate"; unitId: string; gold: number }
  | { kind: "item"; lineId: string; quality: ItemQuality }
  | { kind: "shards"; amount: number }
  /** The Reliquary's relic: three lines (one per slot), the player keeps one.
   *  Unlike every other entry this one can't be granted by the fold — it
   *  becomes a PENDING PICK on the save and only turns into an item when the
   *  player chooses. See foldChestContents. */
  | { kind: "item_choice"; options: string[]; quality: ItemQuality };

export interface ChestResult {
  tier: ChestTier;
  /** The drop-time seed the contents were rolled from — kept for audit. */
  seed: number;
  contents: ChestContent[];
}

export interface BattleRewards {
  /** Flat battle gold (chest gold lives inside the chest contents). */
  gold: number;
  /** Battle XP, granted in full to EVERY unit in the fielded deck (the grant
   *  fold in meta/battleGrant caps each unit at TOTAL_XP_CAP). Dungeon wins
   *  scale by floor; losses pay a fraction; replays pay full — XP is the
   *  grind currency, unlike first-clear gold. */
  xp: number;
  chest: ChestResult | null;
  /** Soul Shards earned this battle. Every source but a key's boss is a one-time
   *  monotonic signal (first clears, fresh endless milestones) so re-running the fold
   *  can't double-pay; the repeatable drip lives INSIDE chest contents. */
  shards: number;
  /** Depths only: this victory beat the player's high-water floor. Drives
   *  the progress bump and the milestone unlock. */
  firstClear: boolean;
  /** A rare-spawn quest was completed this battle: the unit id(s) whose
   *  PURCHASE is now unlocked (discounted) — the Sealed Vault pays out two.
   *  Present (non-empty) only the first time each is earned — left undefined
   *  otherwise so exact reward comparisons stay stable. */
  questUnlocks?: string[];
  /** Lumps of Starmetal the boss was carrying (STARMETAL_BOSS_CHANCE). Absent
   *  when there was none, like questUnlocks. */
  starmetal?: number;
  /** Pieces of a Demon Heart, every time the Fallen King is beaten: more of them the harder he
   *  was, and on Elite a whole one (data/milestones PIECES_ON). Absent for anybody else. */
  heartPieces?: number;
  /** A run at a key (data/keys) has come to its end: the key it was, and what has become of
   *  it (`clean`: nobody fell on the way). Absent as long as the run goes on. */
  key?: { from: number; to: number; clean: boolean };
  /** Bestiary/slayer/book payouts from this battle's discoveries + kills
   *  (meta/bestiaryRewards). Its gold/shards are ADDED by the grant fold on top
   *  of `gold`/`shards`; the lists drive the results screen. Present only when
   *  something new crossed — absent (identity) otherwise, so a battle with no
   *  new Compendium progress keeps a byte-stable bundle. */
  bestiary?: BestiaryRewardResult;
}

/** Roll a chest's contents. Pure: same (seed, tier, unlockedUnits, opts) →
 *  same contents. Unit drops roll from the FULL deckable pool weighted by
 *  rarity deckWeight — already-owned units are a copy and gold.
 *
 *  The item-era rolls (shard drip → item → dungeon signature) are APPENDED
 *  after the legacy gold/unit rolls, so any pre-items seed keeps its old
 *  gold/unit contents byte-identical. `opts.dungeonId` enables the extra
 *  signature-line roll (themed BOSS chests only — callers gate it).
 *
 *  `opts.forceItem` is the pity valve, and a boss's sure piece: the item roll still
 *  CONSUMES its rng.next() (so a non-forced roll from the same seed stays
 *  byte-identical) but the outcome is treated as a hit regardless. `opts.itemChance`
 *  takes the place of the chest's own (ITEM_DROP_CHANCE): a room's past Normal.
 *  `opts.noGreen` turns an Uncommon piece into a Rare one: also a room's past Normal. */
export function rollChest(
  seed: number,
  tier: ChestTier,
  unlockedUnits: readonly string[],
  opts?: { dungeonId?: string; forceItem?: boolean; itemChance?: number; noGreen?: boolean }
): ChestContent[] {
  const rng = new RNG(seed);
  const [min, max] = CHEST_GOLD_RANGE[tier];
  const contents: ChestContent[] = [{ kind: "gold", amount: rng.int(min, max) }];

  if (rng.next() < CHEST_UNIT_CHANCE[tier]) {
    const unitId = pickWeightedUnit(rng);
    if (unlockedUnits.includes(unitId)) {
      const rarity = getUnitDef(unitId).rarity;
      contents.push({ kind: "duplicate", unitId, gold: DUPLICATE_GOLD[rarity] });
    } else {
      contents.push({ kind: "unit", unitId });
    }
  }

  // Repeatable Soul Shard drip (top tiers only — see SHARD_CHEST_DRIP).
  const drip = SHARD_CHEST_DRIP[tier];
  if (drip && rng.next() < drip.chance) {
    contents.push({ kind: "shards", amount: rng.int(drip.range[0], drip.range[1]) });
  }

  // Item drop: slot first (so 6 weapons aren't drowned by 8 trinkets), then a
  // uniform line within the slot; quality weighted by tier. The chance roll
  // happens unconditionally so forceItem never desyncs the stream.
  const itemHit = rng.next() < (opts?.itemChance ?? ITEM_DROP_CHANCE[tier]);
  if (itemHit || opts?.forceItem) {
    const rolled = pickWeightedQuality(rng, tier);
    const quality = rolled === "uncommon" && opts?.noGreen ? "rare" : rolled;
    if (tier === "legendary") {
      // The Reliquary offers a CHOICE instead of a single roll: one line per
      // slot, so the three are always distinct (the pools are disjoint) and
      // the player is never asked to choose between three trinkets. Only this
      // branch draws differently, so every other tier's stream — and so every
      // legacy chest seed — still rolls byte-identically.
      const options = ITEM_SLOTS.map((slot) => {
        const pool = BASE_LINES_BY_SLOT[slot];
        return pool[rng.int(0, pool.length - 1)];
      });
      contents.push({ kind: "item_choice", options, quality });
    } else {
      const slot = ITEM_SLOTS[rng.int(0, ITEM_SLOTS.length - 1)];
      const pool = BASE_LINES_BY_SLOT[slot];
      contents.push({ kind: "item", lineId: pool[rng.int(0, pool.length - 1)], quality });
    }
  }

  // Themed-dungeon signature line: one extra roll on that dungeon's boss chest.
  const signature = opts?.dungeonId ? signatureLineFor(opts.dungeonId) : undefined;
  if (signature && rng.next() < SIGNATURE_DROP_CHANCE) {
    contents.push({
      kind: "item",
      lineId: signature.id,
      quality: pickWeightedQuality(rng, tier),
    });
  }
  return contents;
}

/** Weighted quality pick for `tier` (normalized ITEM_QUALITY_WEIGHTS walk,
 *  always walked from Uncommon up to Legendary). */
function pickWeightedQuality(rng: RNG, tier: ChestTier): ItemQuality {
  const weights = ITEM_QUALITY_WEIGHTS[tier];
  const order = ITEM_QUALITIES;
  const total = order.reduce((sum, q) => sum + weights[q], 0);
  let roll = rng.next() * total;
  for (const q of order) {
    roll -= weights[q];
    if (roll < 0) return q;
  }
  return "rare";
}

/** Chest-droppable pool: deckables minus quest-locked units (those are earned
 *  by their rare-spawn quest and bought — they never drop). Stable order. */
const CHEST_POOL = DECKABLE_UNIT_IDS.filter((id) => !QUEST_LOCKED_UNITS.has(id));

/** Weighted pick over the chest pool (rare-heavy, like AI-deck rolls).
 *  Iterates CHEST_POOL in its stable declaration order. */
function pickWeightedUnit(rng: RNG): string {
  let total = 0;
  for (const id of CHEST_POOL) {
    total += RARITIES[getUnitDef(id).rarity].deckWeight;
  }
  let roll = rng.next() * total;
  for (const id of CHEST_POOL) {
    roll -= RARITIES[getUnitDef(id).rarity].deckWeight;
    if (roll < 0) return id;
  }
  return CHEST_POOL[CHEST_POOL.length - 1];
}

/** XOR salt for whether the boss of a key drops the Reliquary: a stream of its own, so it
 *  never shifts what his chest holds. */
const RELIC_SALT = 0x1e6e0d;
/** …and for the Starmetal roll on every boss kill, first or replay. */
const STARMETAL_SALT = 0x57a2;

/** XOR salts so a treasure room's three chests roll INDEPENDENT contents off the
 *  one drop-time seed (distinct from 0x5eed / 0x1e6e0d and each other). */
const TREASURE_SALT_A = 0x77a1;
const TREASURE_SALT_B = 0x77b2;
/** The treasure goblin's sack. */
const SACK_SALT = 0x77c3;
/** So much better than the best chest of the room he sat in. */
const SACK_BUMP = 2;

/** The three chests that stand in a room of them: a treasure room's, or the goblin's own
 *  a step better each; and a step better past Normal, up to Arcane (the Dragon's Hoard is
 *  for bosses, and for the goblin). What is drawn and what is paid both come from here. */
export function hoardTiers(kind: EncounterKind, tier: TierId = "normal"): ChestTier[] {
  const more = (tier === "normal" ? 0 : 1) + (kind === "hideout" ? 1 : 0);
  return TREASURE_ROOM_TIERS.map((t) => bumpChestTier(t, more));
}

/** What the goblin was carrying. */
export function sackChest(
  chestSeed: number,
  tier: TierId,
  unlockedUnits: readonly string[]
): ChestResult {
  const best = hoardTiers("treasure_room", tier).reduce((a, b) =>
    CHEST_TIER_ORDER.indexOf(b) > CHEST_TIER_ORDER.indexOf(a) ? b : a
  );
  const seed = (chestSeed ^ SACK_SALT) >>> 0;
  const t = bumpChestTier(best, SACK_BUMP);
  return { tier: t, seed, contents: rollChest(seed, t, unlockedUnits, {}) };
}

/** The boss chest tier a dungeon pays at a difficulty tier: the chain grade
 *  (bossChestTierFor) bumped up the ladder by the tier's chestBump, clamped at
 *  dragon. The reward fold and the atlas preview share this one source, so the
 *  sheet can't promise a chest the fold wouldn't pay. */
export function effectiveBossChestTier(
  dungeonId: string,
  tier: TierId = "normal"
): ChestTier {
  return bumpChestTier(bossChestTierFor(dungeonId), TIER_REWARDS[tier].chestBump);
}

export interface BattleRewardInput {
  mode: BattleMode;
  floor: number;
  /** Which dungeon this Depths battle ran in (defaults to "depths"). */
  dungeonId?: string;
  outcome: "victory" | "defeat" | "draw";
  unlockedUnits: readonly string[];
  chestSeed: number;
  /** The warband fielded this battle — for rare-spawn quest `requires` checks. */
  deck?: readonly string[];
  /** Enemy defIds that died this battle (the battle ledger's `slain`). */
  slain?: readonly string[];
  /** Rare-spawn quests already completed, so a repeat kill doesn't re-announce. */
  questUnlocks?: readonly string[];
  /** Endless: waves fully cleared this run (the score). */
  wavesSurvived?: number;
  /** Endless: the player's previous best wave, for the milestone-chest check. */
  bestWave?: number;
  /** Equipped items by defId — read ONLY for the Lucky Coin (gold boost +
   *  seeded chest-tier upgrade). Combat item effects never reach this layer. */
  itemLoadouts?: ItemLoadouts;
  /** Consecutive itemless chests so far (save.itemPity). At the threshold the
   *  chest's item roll is forced — see rollChest opts.forceItem. */
  itemPity?: number;
  /** This floor's encounter flavor — a rich kind (cursed/treasure_vault/
   *  rare_spawn) bumps the first-clear end-chest a tier. Ignored outside depths. */
  encounter?: EncounterKind;
  /** Depths: whether this floor is the run's boss lair — the only floor that
   *  pays a first clear. Absent = an ordinary floor. */
  isBoss?: boolean;
  /** RNG run model: whether the dungeon's boss was ALREADY defeated before this
   *  battle AT THIS TIER (first boss kill per tier = that tier's first clear;
   *  a later kill is a replay farm). */
  bossCleared?: boolean;
  /** The warband's average level: what the Arena's and the Endless monsters' level is
   *  too, so it sets their XP. Absent = 1. */
  warbandLevel?: number;
  /** Difficulty tier the run was fought at — multiplies depths gold, bumps
   *  chest tiers, and grades the per-tier first-clear shards (TIER_REWARDS).
   *  Ignored outside depths. */
  tier?: TierId;
  /** The key the run is at, on top of Elite (0 = none), and whether anybody of the warband
   *  has fallen in it, this battle included. */
  key?: number;
  anyFell?: boolean;
  /** Pre-battle Compendium snapshots (save.bestiary / save.monsterKills) + this
   *  battle's `seen` ledger — the inputs to the bestiary/slayer/book payouts.
   *  Default to empty (a non-combat caller pays no bestiary rewards). */
  priorBestiary?: BestiaryMap;
  priorKills?: Record<string, number>;
  seen?: readonly string[];
}

/** The full post-battle reward matrix. Callers pass chestSeed from
 *  generateSeed() at drop time so this stays pure. Wraps the combat/currency
 *  rewards (baseBattleRewards) with the one-time bestiary payouts, attached only
 *  when something new crossed so a no-progress battle keeps a byte-stable bundle. */
export function computeBattleRewards(input: BattleRewardInput): BattleRewards {
  const base = baseBattleRewards(input);
  const bestiary = computeBattleBestiaryRewards({
    priorBestiary: input.priorBestiary ?? {},
    priorKills: input.priorKills ?? {},
    seen: input.seen ?? [],
    slain: input.slain ?? [],
    // Slayer kills — and thus milestones — accrue in PvE only (the arena gate).
    countKills: input.mode === "depths" || input.mode === "endless",
  });
  const hasBestiary =
    bestiary.discoveries.length > 0 ||
    bestiary.milestones.length > 0 ||
    bestiary.completedBooks.length > 0;
  return hasBestiary ? { ...base, bestiary } : base;
}

function baseBattleRewards(input: BattleRewardInput): BattleRewards {
  const {
    mode,
    floor,
    dungeonId = "depths",
    outcome,
    unlockedUnits,
    chestSeed,
    deck = [],
    slain = [],
    questUnlocks = [],
    wavesSurvived = 0,
    bestWave = 0,
    itemLoadouts,
    itemPity = 0,
    encounter = "normal",
    tier = "normal",
    key = 0,
    anyFell = false,
    warbandLevel = 1,
  } = input;
  const none: BattleRewards = {
    gold: 0,
    xp: 0,
    chest: null,
    shards: 0,
    firstClear: false,
  };

  // Lucky Coin (the one meta-layer item): boosts flat battle gold and, at
  // legendary, may upgrade the reward chest a tier. Both deterministic — the
  // upgrade rolls a SEPARATE stream off chestSeed so the chest's own
  // contents-roll (and every legacy seed) is untouched.
  const coin = luckyCoinBonus(deck, itemLoadouts);
  const boostGold = (g: number) => Math.round(g * (1 + coin.goldPct / 100));
  const upgradeTier = (chestTier: ChestTier): ChestTier => {
    if (coin.chestUpgradeChance <= 0) return chestTier;
    const rng = new RNG(chestSeed ^ 0x5eed);
    if (rng.next() >= coin.chestUpgradeChance) return chestTier;
    return bumpChestTier(chestTier, 1);
  };
  /** A boss's chest names its dungeon: the line of that dungeon may be in it, and a piece is
   *  for certain. An ordinary room's names its chance of one. */
  const makeChest = (chestTier: ChestTier, from: { dungeonId?: string; itemChance?: number; noGreen?: boolean } = {}): ChestResult => {
    const t = upgradeTier(chestTier);
    return {
      tier: t,
      seed: chestSeed,
      contents: rollChest(chestSeed, t, unlockedUnits, {
        ...from,
        // (Rooms that seldom hold a piece do not count as bad luck.)
        forceItem: !!from.dungeonId || (from.itemChance === undefined && itemPity >= ITEM_PITY_THRESHOLD),
      }),
    };
  };

  // PvP is scaffolding only; server-authoritative rewards replace this later.
  if (mode === "pvp") return none;

  // Endless: gold scales with waves survived (paid regardless of the eventual
  // wipe), plus a chest the first time a run crosses a new 5-wave milestone.
  // `firstClear` doubles as "new best wave" for the results copy. Shards pay
  // per FRESH milestone crossed (a 3→12 run banks the 5 AND 10 marks).
  if (mode === "endless") {
    // Reaching the capstone pays the Legendary Reliquary — EVERY time, not just
    // the first, since at ~3.5% of runs even at max power it can't be farmed.
    // It supersedes the milestone chest rather than stacking (one chest per run
    // is the shape the whole reward path assumes), and the Reliquary is worth
    // several arcane chests on its own.
    const tier =
      wavesSurvived >= ENDLESS_FINAL_WAVE
        ? ("legendary" as const)
        : endlessMilestoneChestTier(bestWave, wavesSurvived);
    return {
      gold: boostGold(ENDLESS_GOLD.base + ENDLESS_GOLD.perWave * wavesSurvived),
      xp: Math.round((XP_REWARDS.endlessBase + XP_REWARDS.endlessPerWave * wavesSurvived) * xpPay(warbandLevel)),
      chest: tier ? makeChest(tier) : null,
      shards:
        SHARD_REWARDS.endlessPerMilestone *
        freshMilestonesCrossed(bestWave, wavesSurvived),
      firstClear: wavesSurvived > bestWave,
    };
  }

  if (mode === "depths") {
    const dungeon = getDungeon(dungeonId);
    // Rare-spawn "fusion" quest: clearing the rare enemy while fielding the
    // required unit unlocks the reward's PURCHASE. Counts on a loss too — "clear
    // it during the floor". Announced once: skip if already unlocked or owned.
    // The fusion-quest rare appears on the boss floor OR a rare-quarry
    // encounter floor — both count for the unlock. Off those, the legacy
    // floor-number gate (questForFloorIn) still applies (keeps the specs, and
    // any non-run caller, byte-stable). Slaying the rare is the real gate
    // regardless — it only ever spawns where the dungeon intends.
    const rareHere = encounter === "rare_spawn" || input.isBoss === true;
    const quest = rareHere ? dungeon.quest : questForFloorIn(dungeon, floor);
    const questDone =
      quest != null &&
      slain.includes(quest.spawnId) &&
      questRequiredUnits(quest).some((id) => deck.includes(id));
    // One kill can pay out several unlocks (the Sealed Vault); each id is
    // announced only the first time — already-unlocked/owned ones drop out.
    const newQuestUnlocks = questDone
      ? questUnlockIds(quest).filter(
          (id) => !questUnlocks.includes(id) && !unlockedUnits.includes(id)
        )
      : [];
    const questUnlock =
      newQuestUnlocks.length > 0 ? newQuestUnlocks : undefined;

    // XP scales with the floor fought AND the monsters' level, win or lose —
    // replays pay full (unlike gold) so fighting at your edge is always the
    // best XP. The loss fraction rounds off the rounded win.
    const tr = TIER_REWARDS[tier];
    const turned = (to: number) => (key > 0 ? { key: { from: key, to, clean: !anyFell } } : {});
    const winXp = Math.round(
      (XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * floor) *
        xpPay(dungeonLevel(dungeon, tier, key))
    );
    if (outcome !== "victory") {
      return {
        ...none,
        gold: boostGold(Math.round(GOLD_REWARDS.depthsLoss * tr.goldMult)),
        xp: Math.round(XP_REWARDS.lossFrac * winXp),
        questUnlocks: questUnlock,
        ...turned(keyAfterLoss(key)),
      };
    }

    // RNG "hunt for the boss" descent: rewards key off (isBoss, bossCleared) —
    // the run's boss floor and whether the dungeon is already cleared — never a
    // per-floor high-water mark (a fresh run has none). A floor's NUMBER buys
    // nothing but XP/gold scaling; only the lair pays out.
    const boss = input.isBoss ?? false;
    const bossCleared = input.bossCleared ?? false;
    const starmetal = boss && new RNG(chestSeed ^ STARMETAL_SALT).next() < STARMETAL_BOSS_CHANCE ? { starmetal: 1 } : {};
    const heart = boss && dungeonId === RIFT.id ? { heartPieces: PIECES_ON[tier] } : {};
    if (boss && key > 0) {
      // A key pays every time, and the more the higher it was.
      return {
        ...none,
        gold: boostGold(Math.round(replayGoldFor(dungeon.levels.normal) * tr.goldMult)),
        xp: winXp,
        chest: makeChest(new RNG(chestSeed ^ RELIC_SALT).next() < relicChance(key) ? "legendary" : keyChest(key), { dungeonId }),
        shards: keyShards(key),
        questUnlocks: questUnlock,
        ...starmetal,
        ...turned(keyAfterWin(key, anyFell)),
      };
    }
    if (boss && !bossCleared) {
      // First boss kill AT THIS TIER = that tier's first clear (its big
      // payout; Normal's clear also grants gifts in the state fold off
      // `firstClear`). Chests are graded by the dungeon's place in the chain
      // (Depths silver → themed gold → Forge arcane → Spire dragon), bumped
      // up the ladder by the tier (effectiveBossChestTier), and roll the
      // dungeon's signature item line; capstones pay the most shards.
      const shards = isCapstoneDungeon(dungeonId)
        ? tr.shardsBossFirstClearCapstone
        : tr.shardsBossFirstClear;
      return {
        gold: boostGold(
          Math.round(
            (GOLD_REWARDS.depthsFirstClearBase +
              GOLD_REWARDS.depthsFirstClearPerFloor * floor) *
              tr.goldMult
          )
        ),
        xp: winXp,
        chest: makeChest(effectiveBossChestTier(dungeonId, tier), { dungeonId }),
        shards,
        firstClear: true,
        questUnlocks: questUnlock,
        ...starmetal,
        ...heart,
      };
    }
    if (boss) {
      // Beaten before: the chest of the mode, signature roll intact. Gold scales by
      // dungeon depth.
      return {
        ...none,
        // replayGoldFor reads the Normal level — the tier's goldMult is
        // the only tier layer here (feeding a tier-banded level would double-dip).
        gold: boostGold(
          Math.round(replayGoldFor(dungeon.levels.normal) * tr.goldMult)
        ),
        xp: winXp,
        chest: makeChest(BOSS_CHEST[tier], { dungeonId }),
        questUnlocks: questUnlock,
        ...starmetal,
        ...heart,
      };
    }
    // A non-boss floor within a run: a modest, repeatable clear reward — gold
    // scaled by depth + a wooden chest, bumped up the ladder by a rich
    // encounter AND the difficulty tier (the bumps stack, clamped at dragon).
    const floorTier: ChestTier = bumpChestTier(
      "wooden",
      richChestBump(encounter) + tr.chestBump
    );
    return {
      ...none,
      gold: boostGold(
        Math.round(
          (GOLD_REWARDS.depthsFirstClearBase +
            GOLD_REWARDS.depthsFirstClearPerFloor * floor) *
            tr.goldMult
        )
      ),
      xp: winXp,
      chest: makeChest(floorTier, tier === "normal" ? {} : { itemChance: ROOM_ITEM_CHANCE, noGreen: true }),
      questUnlocks: questUnlock,
    };
  }

  // Arena ("solo").
  if (outcome !== "victory") {
    return {
      ...none,
      gold: boostGold(GOLD_REWARDS.arenaLoss),
      xp: Math.round(XP_REWARDS.arenaLoss * xpPay(warbandLevel)),
    };
  }
  return {
    gold: boostGold(GOLD_REWARDS.arenaWin),
    xp: Math.round(XP_REWARDS.arenaWin * xpPay(warbandLevel)),
    chest: makeChest("wooden"),
    shards: 0,
    firstClear: false,
  };
}

/** A no-combat treasure room's payout: three INDEPENDENT chests (a hoard) plus a
 *  reduced XP token — combat stays the real XP path. Pure + seeded like
 *  computeBattleRewards; the caller records the clear, and folds each chest as it is
 *  opened (battleGrant.applyChestGrant). */
export function computeTreasureRewards(input: {
  /** A treasure room, or the goblin's hideout. */
  kind?: EncounterKind;
  /** The chest that is none: the one the mimic is. */
  mimic?: number;
  floor: number;
  highestClearedFloor: number;
  chestSeed: number;
  unlockedUnits: readonly string[];
  itemPity?: number;
  /** Difficulty tier — bumps each hoard chest up the ladder. */
  tier?: TierId;
  /** The key the run is at (0 = none). */
  key?: number;
  /** Which dungeon the room is in: its level sets the XP token, as on the combat floors. */
  dungeonId?: string;
}): { chests: ChestResult[]; xp: number; firstClear: boolean } {
  const {
    floor,
    highestClearedFloor,
    chestSeed,
    unlockedUnits,
    itemPity = 0,
    tier = "normal",
    key = 0,
    kind = "treasure_room",
    mimic,
    dungeonId = "depths",
  } = input;
  const salts = [0, TREASURE_SALT_A, TREASURE_SALT_B];
  // Pity insurance rides the first real chest only.
  const insured = mimic === 0 ? 1 : 0;
  // Past Normal a treasure room holds one piece, for certain, in the best chest that is one.
  // (The goblin's own hoard has one in every chest, like any on Normal.)
  const best = mimic === BEST_CHEST ? insured : BEST_CHEST;
  const one = tier !== "normal" && kind !== "hideout";
  const chests: ChestResult[] = hoardTiers(kind, tier).map((chestTier, i) => {
    const seed = (chestSeed ^ salts[i]) >>> 0;
    return {
      tier: chestTier,
      seed,
      contents:
        i === mimic
          ? []
          : rollChest(seed, chestTier, unlockedUnits, one
              ? { itemChance: 0, forceItem: i === best }
              : { forceItem: i === insured && itemPity >= ITEM_PITY_THRESHOLD }),
    };
  });
  const xp = Math.round(
    (XP_REWARDS.dungeonWinBase + XP_REWARDS.dungeonWinPerFloor * floor) *
      0.4 *
      xpPay(dungeonLevel(getDungeon(dungeonId), tier, key))
  );
  return { chests, xp, firstClear: floor > highestClearedFloor };
}

/** The save slice chest contents fold into — PlayerSave satisfies it. */
/** A Reliquary relic waiting to be chosen. Queued (not a single slot) so two
 *  Reliquaries won before either is resolved can't overwrite each other — an
 *  unresolved pick is a PAID entitlement and must never be silently dropped. */
export interface PendingPick {
  options: string[];
  quality: ItemQuality;
}

export interface ChestGrantSlice {
  gold: number;
  soulShards: number;
  items: Record<string, number>;
  unlockedUnits: string[];
  /** Unresolved Reliquary relic choices, oldest first. (Save v18.) */
  pendingPicks: PendingPick[];
}

/** Fold rolled chest contents into a save slice — the ONE place a chest's
 *  entries become currency/unlocks/stacks, shared by the battle grant and the
 *  quest-claim fold so the two can't drift. Pure (fresh objects, inputs
 *  untouched); items land at 1★ — stars only ever come from merging. */
export function foldChestContents<S extends ChestGrantSlice>(
  save: S,
  contents: readonly ChestContent[]
): S {
  let gold = save.gold;
  let soulShards = save.soulShards;
  const items = { ...save.items };
  const unlocked = new Set(save.unlockedUnits);
  const pendingPicks = [...save.pendingPicks];
  for (const entry of contents) {
    if (entry.kind === "gold") gold += entry.amount;
    else if (entry.kind === "duplicate") gold += entry.gold;
    else if (entry.kind === "unit") unlocked.add(entry.unitId);
    else if (entry.kind === "shards") soulShards += entry.amount;
    else if (entry.kind === "item_choice") {
      // Grant-then-reveal, one level up: what commits here is the ENTITLEMENT,
      // not the item — the reveal contains a decision the fold can't make. The
      // item itself lands in resolvePendingPick once the player chooses, so
      // dismissing the ceremony mid-pick loses nothing.
      pendingPicks.push({ options: [...entry.options], quality: entry.quality });
    } else {
      const key = makeItemKey(entry.lineId, entry.quality, 1);
      items[key] = (items[key] ?? 0) + 1;
    }
  }
  return {
    ...save,
    gold,
    soulShards,
    items,
    unlockedUnits: [...unlocked],
    pendingPicks,
  };
}

/** Resolve the OLDEST pending relic choice by keeping `lineId`. Pure and
 *  idempotent-per-state: the gate reads committed state, so a StrictMode
 *  re-run (or a double-tap) can't grant twice. Returns `save` unchanged when
 *  there's nothing pending or the line wasn't on offer. */
export function resolvePendingPick<S extends ChestGrantSlice>(
  save: S,
  lineId: string
): S {
  const [pick, ...rest] = save.pendingPicks;
  if (!pick || !pick.options.includes(lineId)) return save;
  const key = makeItemKey(lineId, pick.quality, 1);
  return {
    ...save,
    items: { ...save.items, [key]: (save.items[key] ?? 0) + 1 },
    pendingPicks: rest,
  };
}

/** The pity counter's step: no chest → unchanged; itemless chest → +1;
 *  any item inside → reset. Battle grants and quest claims both use this. */
export function nextItemPity(
  prev: number,
  chestContents: readonly ChestContent[] | null
): number {
  if (!chestContents) return prev;
  // An item_choice IS the chest's item (the player just hasn't picked which
  // one yet) — counting it as itemless would let the richest chest in the game
  // BUMP the pity counter.
  return chestContents.some((e) => e.kind === "item" || e.kind === "item_choice")
    ? 0
    : prev + 1;
}
