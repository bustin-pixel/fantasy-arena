// ============================================================================
// Economy data — every tunable number in the meta-layer economy lives here.
// Pure data: imports only from data/ and types (never state/ or engine/), so
// the persistence layer and the rewards module can both read it without
// cycles. All numbers are first-pass straw-men; tune here, nowhere else.
// ============================================================================

import type { ItemQuality } from "@/data/items";
import type { Rarity } from "@/types";
import type { TierId } from "@/data/tiers";

/** Units a brand-new save starts with, in the order they stand in the first warband:
 *  a tank, a healer, an archer and a mage, all Uncommon like everybody at first (picked by the user 2026-12-28; the
 *  Warrior was the fourth before, and is The Depths' gift now, where the Cleric was). The
 *  others (ogre, fire_mage) are per-dungeon gifts (`milestoneUnlocks`). Grandfathered
 *  saves (version < 3) unlock everything that existed at migration time; every existing
 *  save also gets these four retro-granted. */
export const STARTER_UNIT_IDS = [
  "knight",
  "healer", // the Cleric
  "archer",
  "mage",
] as const;

/** Gold price to unlock a locked unit from the Collection. (Everybody but the Legendaries
 *  starts Uncommon since 2026-12-30: before, twelve of them were Epic, and cost 1,200.) */
export const UNLOCK_PRICES: Record<Rarity, number> = {
  uncommon: 400,
  rare: 400,
  epic: 1200,
  legendary: 4000,
};

/** Gold refunded when a chest rolls a unit the player already owns. (An Uncommon one: what
 *  the old Rares and Epics paid between them, so that a chest is worth what it was.) */
export const DUPLICATE_GOLD: Record<Rarity, number> = {
  uncommon: 150,
  rare: 80,
  epic: 240,
  legendary: 800,
};

/** Flat battle gold. First clears pay base + perFloor×floor; replays pay a
 *  trickle so farming is possible but descending is always optimal. Losses
 *  and draws pay a consolation — never zero. Depths payouts were bumped ~1.5–2×
 *  with the floor rebalance (floors got 2–3× longer; keeps gold/min ≈ flat). */
export const GOLD_REWARDS = {
  depthsFirstClearBase: 50,
  depthsFirstClearPerFloor: 15,
  // Replay gold scales with a dungeon's Normal level (replayGoldFor): deeper
  // dungeons pay more per farm run, so grinding the late chain stays worthwhile.
  depthsReplayBase: 22,
  depthsReplayPerLevel: 2.3, // Depths (Lv 1) = 24 → fork (Lv 34) = 100, as before the road to 99
  depthsLoss: 15,
  arenaWin: 40,
  arenaLoss: 10,
} as const;

/** Replay (non-first-clear) dungeon gold, scaled by the dungeon's Normal level. */
export function replayGoldFor(level: number): number {
  return Math.round(GOLD_REWARDS.depthsReplayBase + GOLD_REWARDS.depthsReplayPerLevel * level);
}

/** What a boss beaten before leaves, every time, and there is always a piece of gear in it:
 *  by the mode and not by the dungeon, so a new dungeon pays like the others. (The first
 *  time is graded by the dungeon: effectiveBossChestTier, meta/rewards. A key: keyChest.) */
export const BOSS_CHEST: Record<TierId, ChestTier> = { normal: "silver", hard: "gold", elite: "arcane" };

/** Endless survival payout: a flat base plus per-wave-survived gold, granted
 *  regardless of the (always-eventual) wipe. Comparable gold/min to Depths. */
export const ENDLESS_GOLD = {
  base: 20,
  perWave: 8,
} as const;

/** The chest tier for crossing a NEW best-wave milestone (every 5 waves), or null
 *  if this run didn't push past a milestone the player had already banked. One
 *  chest per run at most: the highest fresh multiple of 5 in (prevBest, survived].
 *  Deeper milestones give fatter chests. */
export function endlessMilestoneChestTier(
  prevBest: number,
  wavesSurvived: number
): ChestTier | null {
  const milestone = Math.floor(wavesSurvived / 5) * 5; // 0, 5, 10, 15, …
  if (milestone <= 0) return null;
  if (milestone <= Math.floor(prevBest / 5) * 5) return null; // already banked
  if (milestone >= 20) return "arcane";
  if (milestone >= 10) return "gold";
  return "silver"; // milestone === 5
}

/** Ascending order. Wooden/silver drop from ordinary floors and Depths bosses;
 *  gold from themed-dungeon deep bosses; arcane/dragon cap the dungeon chain
 *  (Deep Forge / Eclipse Spire boss first-clears — bossChestTierFor in
 *  meta/rewards.ts) plus arcane from deep endless milestones.
 *
 *  `legendary` sits above them all and is NOT part of the normal ladder economy:
 *  the boss of a key drops it once in a long while (relicChance; the user, 2026-12-28:
 *  "I want legendaries to be really rare", and from key bosses only), and it is the
 *  Endless wave-100 completion prize. Nothing else gives one. It is deliberately excluded
 *  from CHEST_TIER_ORDER so no `chestBump` can ever climb into it — an Elite-tier
 *  boss bumping two rungs off dragon must not hand out the capstone chest. */
export type ChestTier =
  | "wooden"
  | "silver"
  | "gold"
  | "arcane"
  | "dragon"
  | "legendary";

/** What each chest is called. */
export const CHEST_LABEL: Record<ChestTier, string> = {
  wooden: "Wooden Chest",
  silver: "Silver Chest",
  gold: "Golden Chest",
  arcane: "Arcane Chest",
  dragon: "Dragon's Hoard",
  legendary: "Legendary Reliquary",
};

/** Ascending chest ladder — the ONE ordering shared by the reward fold and
 *  the UI previews (was a rewards.ts local; exported with the tier system so
 *  chest bumps can't drift between the fold and the atlas sheet).
 *  NOTE: deliberately stops at dragon; see the `legendary` note above. */
export const CHEST_TIER_ORDER: readonly ChestTier[] = [
  "wooden",
  "silver",
  "gold",
  "arcane",
  "dragon",
];

/** The chance that the boss of a key drops the legendary chest in place of his own. The
 *  game says nothing about it, neither the number nor that there is one (the user picked
 *  that, 2026-12-28): a complete surprise. */
export const relicChance = (key: number): number => (key > 0 ? Math.min(0.02, 0.004 + 0.001 * (key - 1)) : 0);

/** The legendary chest's fixed payout. Unlike every other tier its gold is a
 *  flat number rather than a range — this is a ceremony, not a slot machine. */
export const LEGENDARY_CHEST_GOLD = 2500;
export const LEGENDARY_CHEST_SHARDS = 50;

/** Climb (or descend) the chest ladder by `steps`, clamped at both ends. */
export function bumpChestTier(tier: ChestTier, steps: number): ChestTier {
  const i = CHEST_TIER_ORDER.indexOf(tier);
  // (The Reliquary stands on no step: nothing is better, and a Lucky Coin leaves it alone.)
  if (i < 0) return tier;
  return CHEST_TIER_ORDER[
    Math.min(CHEST_TIER_ORDER.length - 1, Math.max(0, i + steps))
  ];
}

/** Difficulty-tier reward dials — every reward number lives here, but for XP: that goes
 *  by the monsters' level (xpPay, meta/leveling). goldMult multiplies the flat depths
 *  payouts (before the Lucky Coin); chestBump climbs the chest ladder
 *  (bumpChestTier, clamped at dragon); the shard entries are each tier's
 *  ONE-TIME boss first-clear payout (capstone = Deep Forge / Eclipse Spire).
 *  Higher tiers pay a real first clear again — that's the point of the climb. */
export const TIER_REWARDS: Record<
  TierId,
  {
    goldMult: number;
    chestBump: number;
    shardsBossFirstClear: number;
    shardsBossFirstClearCapstone: number;
  }
> = {
  normal: {
    goldMult: 1,
    chestBump: 0,
    shardsBossFirstClear: 15,
    shardsBossFirstClearCapstone: 25,
  },
  hard: {
    goldMult: 2,
    chestBump: 1,
    shardsBossFirstClear: 15,
    shardsBossFirstClearCapstone: 25,
  },
  elite: {
    goldMult: 3,
    chestBump: 2,
    shardsBossFirstClear: 25,
    shardsBossFirstClearCapstone: 40,
  },
};

/** What the boss is worth at a key (data/keys), every time: a chest, and Soul Shards. Gold
 *  and the rooms on the way there pay as on Elite. */
export const keyChest = (key: number): ChestTier => (key >= 5 ? "dragon" : "arcane");
export const keyShards = (key: number): number => 2 + Math.ceil(key / 3);

/** Chance a chest contains a unit unlock (rolled from the FULL deckable pool,
 *  so duplicates are possible by design — they convert to gold). */
export const CHEST_UNIT_CHANCE: Record<ChestTier, number> = {
  wooden: 0.1,
  silver: 0.25,
  gold: 0.5,
  arcane: 0.75,
  dragon: 1,
  legendary: 1,
};

/** Bonus gold inside a chest, on top of the flat battle gold. */
export const CHEST_GOLD_RANGE: Record<ChestTier, [number, number]> = {
  wooden: [20, 40],
  silver: [60, 100],
  gold: [150, 250],
  arcane: [350, 550],
  dragon: [700, 1100],
  // Fixed, not a range — the capstone pays exactly LEGENDARY_CHEST_GOLD.
  legendary: [LEGENDARY_CHEST_GOLD, LEGENDARY_CHEST_GOLD],
};

// Milestone gift units now live on the Dungeon def (`milestoneUnlocks`, read
// via milestoneUnlocksFor in data/dungeons) — a dungeon owns its own facets.

// ---------------------------------------------------------------------------
// Items — ACQUISITION numbers (drop odds, merge costs, shard economy). Item
// POWER numbers live in data/items.ts; keep the split.
// ---------------------------------------------------------------------------

// THE LADDER (2026-12-28, picked by the user; measured over the 60 hours to level 99 with
// two pieces of gold in four spent on gear, docs/gear-ladder.md): a warband wears Epic ★ at
// the end of Normal, Epic ★★ after Hard, Epic ★★★ after Elite, and its first Legendaries
// from there on: about 2 at level 99, 6 after 100 hours, all 12 after 200 and more. The
// dungeons' strength (might, BossStrength) is set for a band in that gear. Whatever gives
// gear has to keep to it.

/** Chance a chest contains an item drop (rolled after gold/unit, so legacy
 *  chest seeds keep their old contents byte-identical). Two kinds of chest do not go by it:
 *  a boss's always holds a piece, and an ordinary room's past Normal goes by ROOM_ITEM_CHANCE. */
export const ITEM_DROP_CHANCE: Record<ChestTier, number> = {
  wooden: 0.5,
  silver: 0.65,
  gold: 0.8,
  arcane: 1,
  dragon: 1,
  legendary: 1,
};

/** Past Normal a room pays gold and XP, and only now and then a piece: gear comes from
 *  bosses, treasure rooms and the goblin (the user, 2026-12-28: "Fewer, better"). */
export const ROOM_ITEM_CHANCE = 0.04;

/** Item pity: after this many consecutive itemless chests, the next chest is
 *  FORCED to contain an item (rollChest opts.forceItem). The counter lives in
 *  the save (itemPity) and resets whenever any chest drops an item. */
export const ITEM_PITY_THRESHOLD = 3;

/** Item QUALITY odds by chest tier (normalized weights). Most of what
 *  drops is green; a Rare is a find and an Epic an event (the user, 2026-12-28: "Too many
 *  rares and epics are still dropping"). The climb itself is paid in gold, at the smith's:
 *  merges and commissions. A Legendary is in one chest only. */
export const ITEM_QUALITY_WEIGHTS: Record<ChestTier, Record<ItemQuality, number>> = {
  wooden: { uncommon: 1, rare: 0, epic: 0, legendary: 0 },
  silver: { uncommon: 0.95, rare: 0.05, epic: 0, legendary: 0 },
  gold: { uncommon: 0.8, rare: 0.19, epic: 0.01, legendary: 0 },
  arcane: { uncommon: 0.6, rare: 0.37, epic: 0.03, legendary: 0 },
  dragon: { uncommon: 0, rare: 0.9, epic: 0.1, legendary: 0 },
  // The whole point of the capstone chest: a guaranteed legendary line. The
  // weight walk in pickWeightedQuality normalises, so {0,0,1} always lands on
  // legendary. (It still drops at 1★ — stars only ever come from merging.)
  legendary: { uncommon: 0, rare: 0, epic: 0, legendary: 1 },
};

/** Extra roll on a themed-dungeon BOSS chest for that dungeon's signature
 *  line (quality from the same tier weights). */
export const SIGNATURE_DROP_CHANCE = 0.35;

/** Merge fee, keyed by the FUEL pair's quality and star (index star−1). Two
 *  3★ pay the quality-up fee. Gold funds the rare/epic climb; everything that
 *  produces or improves a LEGENDARY costs Soul Shards and gold on top. Both
 *  are the user's (2026-12-30): 100 shards a step (1,000 to 1,500 before), and
 *  the gold dearer to make up for commissions at a quarter of the price
 *  (docs/gear-ladder.md). Legendary 3★ is the cap (its slot is unreachable —
 *  mergeCost returns null there). */
export const MERGE_COSTS: Record<
  ItemQuality,
  { gold: [number, number, number]; shards: [number, number, number] }
> = {
  uncommon: { gold: [20, 40, 100], shards: [0, 0, 0] },
  rare: { gold: [250, 500, 1000], shards: [0, 0, 0] },
  epic: { gold: [2000, 5000, 5000], shards: [0, 0, 100] },
  legendary: { gold: [7500, 10000, 0], shards: [100, 100, 0] },
};

/** Soul Shard grants — every source is a ONE-TIME monotonic signal (first
 *  clears, fresh endless milestones), so the reward fold stays idempotent
 *  without a claims ledger. The repeatable drip lives in SHARD_CHEST_DRIP;
 *  the per-tier boss first-clear grants live in TIER_REWARDS (one source per
 *  number — ordinary floors still pay no shards at any tier). */
export const SHARD_REWARDS = {
  /** Per FRESH 5-wave endless milestone crossed in one run. */
  endlessPerMilestone: 8,
} as const;

// Which dungeons are chain capstones now lives on the Dungeon def
// (`capstone`, read via isCapstoneDungeon in data/dungeons).

/** Repeatable shard drip inside top-tier chests (seeded roll in rollChest). */
export const SHARD_CHEST_DRIP: Partial<
  Record<ChestTier, { chance: number; range: [number, number] }>
> = {
  arcane: { chance: 0.1, range: [1, 2] },
  dragon: { chance: 0.2, range: [1, 3] },
  // Guaranteed and fixed. Keeping the shards INSIDE the chest (rather than on
  // the reward alongside it) is what lets the capstone pay identically whether
  // it came from the Endless wave-100 clear or a key's boss — the chest IS the
  // prize, wherever it was found.
  legendary: {
    chance: 1,
    range: [LEGENDARY_CHEST_SHARDS, LEGENDARY_CHEST_SHARDS],
  },
};

// ---------------------------------------------------------------------------
// Shop (Grubbins' pawn-den) — daily-stock acquisition numbers. The stock roll
// and purchase folds live in meta/shop.ts; these are the tunables.
// ---------------------------------------------------------------------------

/** Gold price per offered quality. Sits deliberately ABOVE the duplicate-gold
 *  conversion (80/240) so a shop buy never reads as cheaper than a chest dupe.
 *  Legendary quality is never sold — that stays a merge/dungeon achievement. */
export const SHOP_PRICES: Record<"rare" | "epic", number> = {
  rare: 250,
  epic: 1500,
};

/** Chance an offered slot rolls epic quality (else rare). */
export const SHOP_EPIC_CHANCE = 0.25;

/** Gold price to re-roll the whole shelf (allowed only before the day's
 *  first purchase — see applyShopReroll). */
export const SHOP_REROLL_COST = 200;

/** Paid rerolls per day. */
export const SHOP_REROLLS_PER_DAY = 1;

/** XP Stones: always on the counter, as many as you can pay for (rules in meta/stones).
 *  A first set of prices, picked by the user 2026-12-27 as the plan's; the larger, the
 *  cheaper by the point. The Double XP Stone was 500 there: measured, ten rooms pay 600
 *  to 1,600 XP extra on Normal, which a Small Stone or two beat for less, so it is 200,
 *  a better buy than the others for whoever takes the unit along. `wins`: rooms won that
 *  pay double. */
export type StoneId = "small" | "large" | "great" | "double";
export const XP_STONES: Record<StoneId, { name: string; xp: number; wins: number; price: number }> = {
  small: { name: "Small XP Stone", xp: 1000, wins: 0, price: 250 },
  large: { name: "Large XP Stone", xp: 5000, wins: 0, price: 1200 },
  great: { name: "Great XP Stone", xp: 20000, wins: 0, price: 4500 },
  double: { name: "Double XP Stone", xp: 0, wins: 10, price: 200 },
};

/** Premium shelf — DISPLAY-ONLY stub ("the mint isn't open yet"): there is no
 *  payment path, no grants, no prices. Real packs arrive with accounts/backend. */
export const SHOP_PREMIUM_PACKS: readonly {
  id: string;
  kind: "shards" | "gold";
  amount: number;
  label: string;
}[] = [
  { id: "shards_s", kind: "shards", amount: 40, label: "Fistful of Shards" },
  { id: "shards_m", kind: "shards", amount: 110, label: "Pouch of Shards" },
  { id: "shards_l", kind: "shards", amount: 260, label: "Casket of Shards" },
  { id: "gold_s", kind: "gold", amount: 1200, label: "Coin Purse" },
  { id: "gold_m", kind: "gold", amount: 3200, label: "Coin Chest" },
  { id: "gold_l", kind: "gold", amount: 8000, label: "Dragon's Hoard" },
];

// ---------------------------------------------------------------------------
// Blacksmith (the Forge) — smith-service acquisition numbers. The salvage /
// commission / forge-all folds live in meta/blacksmith.ts; these are the
// tunables.
// ---------------------------------------------------------------------------

/** Gold returned for melting ONE free (unequipped) copy, [star−1] per quality.
 *  Rules this table must keep (spec-enforced in meta/__tests__/blacksmith):
 *  monotone in power order (a rare 3★ never melts for more than an epic 1★);
 *  strictly below every acquisition price (shop, commission — no buy→salvage
 *  loop); and melt value at most DOUBLES per merge rung so merge fees always
 *  evaporate (no merge→salvage pump; the legendary rungs sit at gold-equality
 *  and burn both their fees). Gold ONLY — a shard yield would
 *  turn salvage into a gold→shards pump on the premium currency. */
export const SALVAGE_GOLD: Record<ItemQuality, [number, number, number]> = {
  uncommon: [5, 10, 20],
  rare: [40, 80, 160],
  epic: [200, 400, 800],
  legendary: [1000, 2000, 4000],
};

/** How often a forge fails, by the quality being MADE (so rare 3★ → epic 1★ is
 *  an epic forge), before the smith's talents (meta/smith). Picked by the user
 *  2026-12-28 (until then 0 / 5 / 15 / 30%). A commission and the guides' free
 *  first forge never fail. How often a failure also CRACKS a copy, dropping it a
 *  step, is in meta/smith too (1 in 4, less with talents). */
export const FORGE_FAIL_CHANCE: Record<ItemQuality, number> = { uncommon: 0.25, rare: 0.3, epic: 0.4, legendary: 0.5 };
/** The part of a failed Legendary forge's Soul Shards that comes back to
 *  everybody; the gold of any other failed forge is lost. */
export const LEGENDARY_SHARDS_BACK = 0.5;
/** Starmetal: spend one on a legendary forge and it cannot fail. Ultra rare. */
export const STARMETAL_PRICE = 1000; // Soul Shards, at the Forge
/** Chance that beating a dungeon's boss turns one up (first kill or replay). */
export const STARMETAL_BOSS_CHANCE = 1 / 300;

/** Commission: forge a copy of a base-pool line the player has found, at uncommon
 *  1★, no RNG. (Until 2026-12-28: any line, at rare, for 500.) The price is the
 *  user's: 1,000 at first, 250 since 2026-12-30, with dearer work in `MERGE_COSTS`
 *  to make up for it (docs/gear-ladder.md). Exact + unlimited vs Grubbins's cheap +
 *  random + daily-limited. */
export const COMMISSION_PRICE = 250;

// ---------------------------------------------------------------------------
// Quest board (the bulletin board) — daily-notice acquisition numbers. The
// board roll and progress/claim folds live in meta/quests.ts; these are the
// tunables.
// ---------------------------------------------------------------------------

/** Notices pinned on the daily board. */
export const QUEST_BOARD_SIZE = 4;

/** Accepted quests the player can carry at once. */
export const QUEST_ACTIVE_MAX = 3;

/** Gold price per manual board refresh AFTER the daily free one. */
export const QUEST_REFRESH_COST = 100;

/** Free manual refreshes per day (further refreshes cost gold, uncapped). */
export const QUEST_FREE_REFRESHES = 1;

export type QuestDifficulty = "easy" | "medium" | "hard";

/** Board difficulty mix (normalized weights): hard quests — the gold-chest
 *  payouts — stay the rare big asks. */
export const QUEST_DIFFICULTY_WEIGHTS: Record<QuestDifficulty, number> = {
  easy: 0.45,
  medium: 0.35,
  hard: 0.2,
};

/** Flat gold paid on claim, rolled uniformly in range at board-roll time. */
export const QUEST_GOLD_RANGE: Record<QuestDifficulty, [number, number]> = {
  easy: [60, 90],
  medium: [120, 180],
  hard: [200, 300],
};

/** Chest tier paid on claim — every quest pays a chest (locked design
 *  decision: harder notices climb the tier ladder, capped at gold; arcane/
 *  dragon stay dungeon-capstone achievements). The weekly SWEEP below is the
 *  one sanctioned exception to the dragon half of that rule. */
export const QUEST_CHEST_TIER: Record<QuestDifficulty, ChestTier> = {
  easy: "wooden",
  medium: "silver",
  hard: "gold",
};

// ---------------------------------------------------------------------------
// Weekly contracts + the monthly saga (meta/questCycles.ts). The daily board
// above is the workhorse loop; these are the longer cadences layered on top.
// Weekly GOALS live next to the kind pool in questCycles.ts (the QUEST_GOALS
// precedent — a goal is part of the ask, not an economy dial); the money and
// the chest tiers live here with every other payout.
// ---------------------------------------------------------------------------

/** Contracts pinned per week. Auto-active — there is no accept step, so this
 *  is both the board size and the slot budget. */
export const WEEKLY_QUEST_COUNT = 3;

/** Flat gold per contract, rolled at board-roll time. Roughly 4× a hard daily:
 *  a contract is ~5-7 dailies of work. */
export const WEEKLY_GOLD_RANGE: [number, number] = [350, 500];

/** Chest per contract. Matches the hard-daily grade — the WEEK's escalation is
 *  the sweep below, not a fatter per-quest chest. */
export const WEEKLY_CHEST_TIER: ChestTier = "gold";

/** Clearing all WEEKLY_QUEST_COUNT contracts in one week pays the sweep bonus.
 *  This is the one REPEATABLE dragon chest in the economy — it deliberately
 *  softens the "arcane/dragon stay dungeon-capstone achievements" rule above,
 *  because a perfect week is itself a capstone. The Reliquary (legendary) stays
 *  out of reach. */
export const WEEKLY_SWEEP_CHEST_TIER: ChestTier = "dragon";
/** The monthly saga's last stage: this chest, and the shards its row says. (It
 *  was the Reliquary until Legendaries became really rare, 2026-12-28.) */
export const SAGA_FINALE_CHEST: ChestTier = "dragon";

// ---------------------------------------------------------------------------
// Bestiary rewards — the payouts for discovering, mastering, and completing the
// Compendium. Every source is a ONE-TIME monotonic signal (a false→true reveal
// flip, a slayer threshold crossing, a book's last defeat), so the reward fold
// stays idempotent without a claims ledger — the same guarantee the first-clear
// shard grants rely on. All meta-layer; the sim never learns about any of it.
// Straw-man numbers — tune here, nowhere else. See meta/bestiaryRewards.ts.
// ---------------------------------------------------------------------------

/** One-time discovery gold, split by whether the entry is an ordinary monster
 *  or a dungeon boss. Encountering pays a scouting trickle; the first defeat is
 *  the real payout. Bosses (rare by nature) pay a premium AND a Soul Shard. */
export const BESTIARY_REWARDS = {
  /** First time an ordinary monster is fielded against you (silhouette + name). */
  encounterGold: 10,
  /** First time an ordinary monster dies to you (full page). */
  defeatGold: 25,
  /** First time a dungeon boss is fielded against you. */
  bossEncounterGold: 25,
  /** First time a dungeon boss dies to you. */
  bossDefeatGold: 100,
  /** Soul Shards on a boss's first defeat (bosses only). */
  bossDefeatShards: 1,
  /** Defeating every monster in one dungeon's Compendium book. */
  bookCompletionGold: 250,
  bookCompletionShards: 2,
} as const;

/** Gold paid for REACHING each slayer level (index level−1, so level 1 → [0]).
 *  Escalating like the kill thresholds behind them (10/25/50/100/200 kills) —
 *  the grind's visible punctuation. Level 5 (mastery) also pays a Soul Shard. */
export const SLAYER_MILESTONE_GOLD = [25, 50, 100, 200, 400] as const;

/** Soul Shards on hitting the slayer cap (level 5) for a monster. */
export const SLAYER_MASTERY_SHARDS = 1;

/** How many FRESH 5-wave milestones this endless run crossed — the shard twin
 *  of endlessMilestoneChestTier (which pays one chest for the deepest); shards
 *  pay per milestone (a 3→12 run banks the 5 AND 10 marks). */
export function freshMilestonesCrossed(
  prevBest: number,
  wavesSurvived: number
): number {
  return Math.max(
    0,
    Math.floor(wavesSurvived / 5) - Math.floor(Math.max(0, prevBest) / 5)
  );
}
