// ============================================================================
// Dungeons — the PvE dungeon registry.
// A Dungeon generalizes what used to be global to "The Depths": its monster
// tier table(s), boss cadence, stat-scaling curve, wave budget, backdrop theme,
// floor count, and its rare one. The Depths is now simply DUNGEONS.depths; the
// themed dungeons are its siblings (on Hard one of the ten born Legendary may be
// fighting the rare one already: data/feuds).
//
// Pure data + pure helpers (no engine / React / DOM). The WaveController, the
// reward fold, the floor picker, and the dungeon-select map all read from here.
// ============================================================================

import type { ArenaThemeId } from "@/assets/arenaThemes";
import type { ChestTier } from "@/meta/economy"; // leaf constants module — no cycle
import type { TierId } from "./tiers";
import { RIFT } from "./rift";
import { YARD } from "./yard";
import { keyLevel } from "./keys";
import { LEVEL_CAP } from "@/meta/leveling"; // leaf module - no cycle
import {
  BOSS_FLOOR_FODDER_SHARE,
  BOSS_FLOOR_INTERVAL,
  DEPTHS_DMG_PER_FLOOR,
  DEPTHS_HP_PER_FLOOR,
  DEPTHS_TIERS,
  THE_SLIME,
  type DepthsTier,
  type RareSpawn,
} from "./depths";

export interface Dungeon {
  id: string;
  name: string;
  /** Backdrop theme (assets/arenaThemes). */
  theme: ArenaThemeId;
  /** What the results say when its boss has fallen, if "the dungeon is yours" would be wrong. */
  won?: Record<TierId, { title: string; say: string }>;
  /** Deepest selectable floor (the floor picker caps here). */
  floors: number;
  /** Monster tables, in floor-range bands (same shape as DEPTHS_TIERS). */
  tiers: DepthsTier[];
  /** A boss is appended on every Nth floor. Short dungeons set this equal to
   *  `floors` so the boss appears only on the last floor. */
  bossFloorInterval: number;
  /** Fraction of a boss floor's budget spent on fodder (rest is the boss). */
  bossFloorFodderShare: number;
  /** Wave budget = base + perFloor × floor (the length dial). */
  budgetBase: number;
  budgetPerFloor: number;
  /** Linear per-floor stat scaling past floor 1 (the difficulty dial). */
  hpPerFloor: number;
  dmgPerFloor: number;
  /** The fodder's unit level in each mode, on the same ladder as the players' (meta/leveling).
   *  Bosses and rares come in at +ELITE_LEVEL_BONUS. Written out rather than worked out from
   *  the place in the chain: a new dungeon takes any three numbers and moves nobody else's. */
  levels: Record<TierId, number>;
  /** How strong everything in it is over and above its level, health and blows alike:
   *  what the band wears by then, and who lives here, is worth more than the levels say.
   *  Measured, not guessed (NOTES §8, "Tuning a dungeon's rooms"). */
  might: Record<TierId, number>;
  /** …and how many times that the monsters of its plain rooms have besides (1: no more). Not for the
   *  boss's room and the rare's (set one by one: engine/BossStrength), nor for a cursed one (hard as it is). */
  rooms?: Partial<Record<TierId, number>>;
  /** Its rare one. Absent = none. */
  rare?: RareSpawn;
  /** Nobody comes in before its rare, on a floor that is the rare's own. */
  quarryAlone?: true;
  /** RNG boss-depth tuning (all optional — dungeonRun.ts supplies the defaults).
   *  In the "hunt for the boss" descent the boss lair sits at a run-seeded random
   *  floor: always safe below `bossMinFloor`, then a chance that ramps each floor
   *  deeper, GUARANTEED by `bossMaxFloor`. Leave unset for the standard curve. */
  bossMinFloor?: number;
  bossMaxFloor?: number;
  bossBaseChance?: number;
  bossChanceStep?: number;
  /** Availability gate: locked until `floor` of dungeon `dungeonId` is cleared.
   *  Absent = always available (The Depths itself). The gates form a chain
   *  through the Eclipse Spire, then FORK: the Fallen Cathedral and the
   *  Rogue's Den both open off the Spire's last floor. A dungeon with any
   *  cleared progress of its own never re-locks — see isDungeonUnlocked. */
  gate?: { dungeonId: string; floor: number };
  /** Lore blurb shown on the dungeon-select card. */
  entryHint: string;
  /** Its boss takes hold of somebody (his kit has a `tornFree`): only then does Iron Grip
   *  turn up among its keys' twists (data/keys). */
  bossGrips?: true;
  /** How long a fight there may last, if not as long as everywhere (constants: DEPTHS_MATCH_TIME_SEC). */
  clockSec?: number;
  /** Which of its monsters stands beside the boss under Bodyguards. Absent: the dearest. */
  bodyguard?: string;
  /** Chest tier this dungeon's boss pays on its first kill. Absent = "gold"
   *  (an ordinary deep boss); the chain's capstones pay the top tiers, the only
   *  place arcane/dragon chests drop. Read via bossChestTierFor. */
  bossChestTier?: ChestTier;
  /** A chain capstone: its boss first-kill pays the top shard grant. */
  capstone?: boolean;
  /** Units gifted on clearing this dungeon, keyed by the floor they're themed
   *  around (the grant hands over ALL of them at once — see meta/battleGrant).
   *  Read via milestoneUnlocksFor. */
  milestoneUnlocks?: Record<number, string>;
}

/** How a run gets harder from floor to floor, in every dungeon but the first: half as
 *  steep as the Depths. With levels and might set for each mode (the road to 99), a run is
 *  lost to its length and its boss, not to a wall at the fifth floor. */
const BUDGET_PER_FLOOR = 1;
const HP_PER_FLOOR = 0.03;
const DMG_PER_FLOOR = 0.02;

// ---------------------------------------------------------------------------
// The registry, in gate-chain order (each dungeon requires the previous one's
// floor 5): Depths → Bonefields → Wilds → Overgrowth → Sealed Vault →
// Deep Forge → Eclipse Spire, where the chain FORKS: the Fallen Cathedral and
// the Rogue's Den both open off Eclipse Spire floor 5 (both Lv 34 — the
// player picks their path). The Depths wraps the legacy tuning from depths.ts
// unchanged. The themed dungeons are shorter self-contained trials whose boss
// floor may have a rare one before it; their `levels`
// climb with the warband's own: Normal 1 to 34, Hard 35 to 59, Elite 60 to 84.
// ---------------------------------------------------------------------------

/** Its rare one: on the boss's floor, where that is a number. */
const rare = (spawnId: string): RareSpawn => ({ floor: 5, spawnId, chance: 0.15 });

export const DUNGEONS: Record<string, Dungeon> = {
  depths: {
    id: "depths",
    name: "The Depths",
    theme: "dungeon",
    floors: DEPTHS_TIERS[DEPTHS_TIERS.length - 1].floors[1],
    tiers: DEPTHS_TIERS,
    bossFloorInterval: BOSS_FLOOR_INTERVAL,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: 2,
    hpPerFloor: DEPTHS_HP_PER_FLOOR,
    dmgPerFloor: DEPTHS_DMG_PER_FLOOR,
    levels: { normal: 1, hard: 35, elite: 60 },
    might: { normal: 1, hard: 1.4, elite: 1.55 },
    rooms: { elite: 1.15 },
    rare: THE_SLIME,
    entryHint:
      "The endless descent beneath the arena — a rising horde, floor after floor.",
    bossChestTier: "silver", // the starter dungeon: a rung below the themed bosses
    milestoneUnlocks: {
      2: "warrior", // (the Cleric until he became a starter)
      3: "fire_mage", // burn — the Bonefields quest needs it
      5: "berserker", // epic capstone for downing the Bloater
    },
  },
  bonefields: {
    id: "bonefields",
    name: "The Bonefields",
    theme: "bonefields",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        // skeleton_archer + bonecaller thinned (2→3, 4→5) in the retune: their
        // cheap ranged + raise-dead density made Bonefields a self-replenishing
        // kiting swarm — a huge difficulty spike vs the all-melee Wilds after it.
        monsters: { skeleton: 1, skeleton_archer: 3, ghoul: 2, bonecaller: 5 },
        boss: "abomination",
      },
    ],
    bossFloorInterval: 5, // boss on the last floor
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 5, hard: 38, elite: 63 },
    might: { normal: 1.1, hard: 1.25, elite: 1.5 },
    rooms: { elite: 1.09 },
    rare: rare("lich"),
    gate: { dungeonId: "depths", floor: 5 },
    bossGrips: true,
    bodyguard: "skeleton", // (a Bonecaller hides behind others)
    entryHint:
      "A haunted barrow of the restless dead — and something older still commanding them.",
    milestoneUnlocks: { 5: "holy_knight" }, // light vs undead
  },
  wilds: {
    id: "wilds",
    name: "The Wilds",
    theme: "huntingGrounds",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { dire_wolf: 1, grizzly: 2, razorback: 3 },
        boss: "dire_alpha",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 10, hard: 41, elite: 66 },
    might: { normal: 1, hard: 1.25, elite: 1.25 },
    rooms: { elite: 1.09 },
    rare: rare("apex_beast"),
    gate: { dungeonId: "bonefields", floor: 5 },
    bossGrips: true,
    entryHint:
      "Untamed hunting grounds where the whole pack answers to one apex beast.",
    // The Deep Forge quest needs the Ogre (arrives a few dungeons early).
    milestoneUnlocks: { 5: "ogre" },
  },
  overgrowth: {
    id: "overgrowth",
    name: "The Overgrowth",
    theme: "overgrowth",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { thornbeast: 1, spore_pod: 2, dryad: 3 },
        boss: "elder_treant",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 14, hard: 44, elite: 69 },
    might: { normal: 1.15, hard: 1.35, elite: 1.45 },
    rooms: { elite: 1.21 },
    rare: rare("wildheart"),
    gate: { dungeonId: "wilds", floor: 5 },
    bossGrips: true,
    entryHint:
      "A blighted grove run wild — brambles, spores, and an ancient heart beating at its center.",
    milestoneUnlocks: { 5: "ranger" }, // woodland archer
  },
  sealed_vault: {
    id: "sealed_vault",
    name: "The Sealed Vault",
    theme: "sealedVault",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { arcane_wisp: 1, imp: 2, cultist: 3 },
        boss: "rune_golem",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 18, hard: 47, elite: 72 },
    might: { normal: 1.1, hard: 1.2, elite: 1.25 },
    rooms: { elite: 1.18 },
    rare: rare("archmage"),
    gate: { dungeonId: "overgrowth", floor: 5 },
    entryHint:
      "A quarantined hall of loosed magic — its wards strain against the arcana within.",
    milestoneUnlocks: { 5: "arcane_mage" }, // the vault of arcana
  },
  deep_forge: {
    id: "deep_forge",
    name: "The Deep Forge",
    theme: "deepForge",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { clockwork_spider: 1, sentry: 2, animated_armor: 3 },
        boss: "forge_golem",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 23, hard: 50, elite: 75 },
    might: { normal: 1, hard: 1.15, elite: 1.25 },
    rooms: { hard: 1.15, elite: 1.15 },
    rare: rare("ancient_automaton"),
    gate: { dungeonId: "sealed_vault", floor: 5 },
    entryHint:
      "A dwarven foundry gone silent — its constructs still clank the halls, tended by one great engine.",
    bossChestTier: "arcane",
    capstone: true,
    milestoneUnlocks: { 5: "electric_mage" }, // lightning + machinery
  },
  eclipse_spire: {
    id: "eclipse_spire",
    name: "The Eclipse Spire",
    theme: "eclipseSpire",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { light_wisp: 1, shadow_wraith: 2, eclipse_acolyte: 3 },
        boss: "eclipse_warden",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 28, hard: 54, elite: 79 },
    might: { normal: 1.1, hard: 1.25, elite: 1.3 },
    rooms: { hard: 1.1, elite: 1.19 },
    rare: rare("eclipse_herald"),
    gate: { dungeonId: "deep_forge", floor: 5 },
    entryHint:
      "A tower where light and dark war without end — motes, shades, and the Warden between them.",
    bossChestTier: "dragon",
    capstone: true,
    milestoneUnlocks: { 5: "trickster" }, // satisfies the Den's any-of quest
  },
  fallen_cathedral: {
    id: "fallen_cathedral",
    name: "The Fallen Cathedral",
    theme: "fallenCathedral",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { heretic_zealot: 1, grave_chorister: 2, gargoyle: 3 },
        boss: "fallen_seraph",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    // Endgame fork — a true long-term project that expects a leveled,
    // legendary-geared warband.
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 34, hard: 59, elite: 84 },
    might: { normal: 1.05, hard: 1.2, elite: 1.25 },
    rooms: { hard: 1.15, elite: 1.21 },
    rare: rare("penitent"),
    gate: { dungeonId: "eclipse_spire", floor: 5 },
    entryHint:
      "A desecrated sanctum where hymns curdled into heresy — something holy fell here.",
    // A fork boss pays an arcane first-clear, so its replay chest (one tier
    // below) is gold — a worthwhile late-game farm. Not a chain capstone.
    bossChestTier: "arcane",
    milestoneUnlocks: { 2: "priest" }, // the Cathedral's own F5 quest needs it
  },
  rogues_den: {
    id: "rogues_den",
    name: "The Rogue's Den",
    theme: "shadowPit",
    floors: 5,
    tiers: [
      {
        floors: [1, 5],
        monsters: { cutpurse: 1, knife_thrower: 2, den_bruiser: 3 },
        boss: "bandit_king",
      },
    ],
    bossFloorInterval: 5,
    bossFloorFodderShare: BOSS_FLOOR_FODDER_SHARE,
    // Endgame fork (twin of the Cathedral).
    budgetBase: 20,
    budgetPerFloor: BUDGET_PER_FLOOR,
    hpPerFloor: HP_PER_FLOOR,
    dmgPerFloor: DMG_PER_FLOOR,
    levels: { normal: 34, hard: 59, elite: 84 },
    might: { normal: 1.05, hard: 1.15, elite: 1.25 },
    rooms: { hard: 1.13, elite: 1.14 },
    rare: rare("silencer"),
    gate: { dungeonId: "eclipse_spire", floor: 5 },
    bossGrips: true,
    entryHint:
      "A lantern-lit warren of cutthroats and coin — the guild does not welcome guests.",
    bossChestTier: "arcane", // fork boss, like the Cathedral
    milestoneUnlocks: { 2: "rogue" }, // the Den's own F5 quest needs it
  },
};

/** What is fought through like a dungeon and is none of the nine: the rift, and the yard where the
 *  stranger waits. */
const APART: Record<string, Dungeon> = { [RIFT.id]: RIFT, [YARD.id]: YARD };
export const isApart = (id: string): boolean => id in APART;
export const isPlace = (id: string): boolean => id in DUNGEONS || id in APART;

export function getDungeon(id: string): Dungeon {
  const d = DUNGEONS[id] ?? APART[id];
  if (!d) throw new Error(`Unknown dungeon: ${id}`);
  return d;
}

/** Ordered dungeon ids for the select map (gate-chain order, Depths first). */
export const DUNGEON_IDS: string[] = Object.keys(DUNGEONS);

/** Chest tier a dungeon's boss pays on its first kill. Unlisted dungeons are
 *  "gold" deep bosses; the chain's capstones pay the top tiers (the only place
 *  arcane/dragon chests drop). The reward fold and the atlas preview read this
 *  one source, so a preview can't drift from what actually drops. */
export function bossChestTierFor(dungeonId: string): ChestTier {
  return DUNGEONS[dungeonId]?.bossChestTier ?? "gold";
}

/** Whether a dungeon's boss first-kill pays the capstone shard grant. */
export function isCapstoneDungeon(dungeonId: string): boolean {
  return DUNGEONS[dungeonId]?.capstone === true;
}

/** Units gifted on clearing a dungeon, keyed by the floor they're themed
 *  around. Gifted units pace acquisition across the whole chain.
 *  Ids, not display names ("healer" shows as Cleric); every value stays
 *  deckable and outside STARTER_UNIT_IDS + BORN_LEGENDARY (data/feuds). */
export function milestoneUnlocksFor(dungeonId: string): Record<number, string> {
  return DUNGEONS[dungeonId]?.milestoneUnlocks ?? {};
}

/** Bosses and telegraphed rare quest catalysts spawn this many levels above the
 *  dungeon's fodder, in every mode. */
export const ELITE_LEVEL_BONUS = 1;

export type MonsterSpawnKind = "fodder" | "rare" | "boss";

/** The level of this dungeon's monsters: its own at `tier`, or the key's (data/keys). */
export const dungeonLevel = (dungeon: Dungeon, tier: TierId, key = 0): number => (key > 0 ? keyLevel(key) : dungeon.levels[tier]);

/** The unit level a monster of `kind` spawns at in this dungeon at `tier`. */
export function monsterLevelFor(
  dungeon: Dungeon,
  kind: MonsterSpawnKind,
  tier: TierId = "normal",
  key = 0
): number {
  return dungeonLevel(dungeon, tier, key) + (kind === "fodder" ? 0 : ELITE_LEVEL_BONUS);
}

/** Who stands beside the boss under Bodyguards (data/keys). */
export function bodyguardOf(dungeon: Dungeon): string {
  const { monsters } = dungeon.tiers[dungeon.tiers.length - 1];
  return dungeon.bodyguard ?? Object.keys(monsters).reduce((a, b) => (monsters[b] > monsters[a] ? b : a));
}

/** The warband level a dungeon is made for: three over its monsters, where its rooms were
 *  measured. At one under it a run is a gamble, at five over it a stroll. (High keys are
 *  over what any warband can reach.) */
export function recommendedLevel(dungeon: Dungeon, tier: TierId, key = 0): number {
  const level = dungeonLevel(dungeon, tier, key);
  return level === 1 ? 1 : Math.min(LEVEL_CAP, level + 3);
}

/** Gate check for the dungeon-select map. `clearedFloorOf` abstracts the save
 *  (this module stays persistence-free). A dungeon with any cleared progress of
 *  its own is always unlocked — saves from before the gate chain may hold
 *  out-of-order clears, and those must never re-lock. */
export function isDungeonUnlocked(
  dungeon: Dungeon,
  clearedFloorOf: (dungeonId: string) => number
): boolean {
  if (!dungeon.gate) return true;
  if (clearedFloorOf(dungeon.id) > 0) return true;
  return clearedFloorOf(dungeon.gate.dungeonId) >= dungeon.gate.floor;
}

// ---------------------------------------------------------------------------
// Per-dungeon wave helpers — the dungeon-scoped twins of the Depths globals in
// depths.ts. They read the dungeon's own dials so every dungeon scales
// independently (the WaveController calls these; the Depths dungeon reproduces
// its legacy numbers exactly).
// ---------------------------------------------------------------------------

/** The tier covering `floor` in this dungeon (last tier for out-of-range). */
export function tierForFloorIn(dungeon: Dungeon, floor: number): DepthsTier {
  for (const tier of dungeon.tiers) {
    if (floor >= tier.floors[0] && floor <= tier.floors[1]) return tier;
  }
  return dungeon.tiers[dungeon.tiers.length - 1];
}

export function isBossFloorIn(dungeon: Dungeon, floor: number): boolean {
  return floor % dungeon.bossFloorInterval === 0;
}

export function waveBudgetIn(dungeon: Dungeon, floor: number): number {
  return dungeon.budgetBase + floor * dungeon.budgetPerFloor;
}

export function floorStatMultipliersIn(
  dungeon: Dungeon,
  floor: number
): { hp: number; dmg: number } {
  const depth = Math.max(0, floor - 1);
  return {
    hp: 1 + dungeon.hpPerFloor * depth,
    dmg: 1 + dungeon.dmgPerFloor * depth,
  };
}

/** The rare one that may appear on `floor` of this dungeon, if any. */
export function rareForFloorIn(
  dungeon: Dungeon,
  floor: number
): RareSpawn | undefined {
  return dungeon.rare && dungeon.rare.floor === floor
    ? dungeon.rare
    : undefined;
}

// ---------------------------------------------------------------------------
// Cross-dungeon derivations (single source of truth for the whole app).
// ---------------------------------------------------------------------------

/** Every dungeon-boss defId across all dungeons — the tier bosses (not the rare
 *  quest catalysts). Bestiary rewards read this to pay a boss's first defeat
 *  its fatter gold + shard grant and to award its slayer title. Derived from
 *  the same tier `boss` field the WaveController spawns, so it can't drift. */
export const BOSS_IDS = new Set<string>(
  Object.values(DUNGEONS).flatMap((d) => d.tiers.map((t) => t.boss))
);

/** Every monster/catalyst id whose Compendium page lives in this dungeon's book
 *  — its fodder, tier bosses, and rare-spawn catalyst, in that walk order. The
 *  bestiary progress plaque (components/compendium/books) and the book-completion
 *  reward (meta/bestiaryRewards) share this ONE set so "complete" means the same
 *  thing in both places. */
export function dungeonBestiaryIds(dungeon: Dungeon): string[] {
  const ids: string[] = [];
  for (const tier of dungeon.tiers) {
    for (const id of Object.keys(tier.monsters)) if (!ids.includes(id)) ids.push(id);
  }
  for (const tier of dungeon.tiers) if (!ids.includes(tier.boss)) ids.push(tier.boss);
  if (dungeon.rare && !ids.includes(dungeon.rare.spawnId)) {
    ids.push(dungeon.rare.spawnId);
  }
  return ids;
}

/** Every dungeon that can spawn `defId` — in a tier's fodder roster or as a
 *  tier boss — in registry order. The "where do I hunt this?" answer a slay
 *  bounty needs; a monster in two rosters (skeletons walk both the Depths and
 *  the Bonefields) returns both. Rare-spawn catalysts are deliberately absent:
 *  they appear on one quest floor under their own conditions, so naming their
 *  dungeon as a hunting ground would mislead. Empty for anything unspawnable. */
export function dungeonsWithMonster(defId: string): Dungeon[] {
  return Object.values(DUNGEONS).filter((d) =>
    d.tiers.some((t) => t.boss === defId || t.monsters[defId] != null)
  );
}
