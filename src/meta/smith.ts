// ============================================================================
// The smith's own road (the user, 2026-12-28): every forge teaches him
// something, a failed one twice as much, and each level past the first is a
// point for his talents. Three branches, points for about two of them; starting
// over costs a little gold. Built like the Commander's tree (meta/commander).
//
// Pure data and pure math: imports only the item types, so the inventory, the
// forge folds and the save can all read it. The LEVEL IS ALWAYS DERIVED from the
// XP, never stored. What the talents do is resolved to SmithMods here and applied
// in meta/blacksmith. RULE: no talent may hand out a Legendary.
// ============================================================================

import { parseItemKey, prevItemKey, type ItemKey, type ItemQuality } from "@/data/items";

export const SMITH_LEVEL_CAP = 20;

/** What he learns from one forge, by the quality being made. A failure teaches double. */
export const SMITH_XP: Record<ItemQuality, number> = { uncommon: 1, rare: 3, epic: 10, legendary: 100 };
export const SMITH_FAIL_LESSON = 2;

/** XP in all to reach `level`: each level asks a little more than the last. Tuned so that a
 *  busy forge is done with it after about 60 hours, when the warband is near 99. */
const STEP = 18;
export const smithXpForLevel = (level: number): number => STEP * (level - 1) * level;
export const SMITH_XP_CAP = smithXpForLevel(SMITH_LEVEL_CAP);

export function smithLevel(xp: number): number {
  let level = 1;
  while (level < SMITH_LEVEL_CAP && xp >= smithXpForLevel(level + 1)) level++;
  return level;
}
export const smithXpInto = (xp: number): number => Math.max(0, xp - smithXpForLevel(smithLevel(xp)));
/** The length of this level's bar, or null at the last level. */
export function smithXpNeed(xp: number): number | null {
  const level = smithLevel(xp);
  return level >= SMITH_LEVEL_CAP ? null : smithXpForLevel(level + 1) - smithXpForLevel(level);
}
export const smithPoints = (xp: number): number => smithLevel(xp) - 1;
/** Gold to take every point back, the same as the Commander asks. */
export const SMITH_RESPEC_GOLD = 150;

// ---------------------------------------------------------------------------
// The tree
// ---------------------------------------------------------------------------

export type SmithBranch = "steady" | "soft" | "master";
export const SMITH_BRANCHES: Record<SmithBranch, { label: string; blurb: string }> = {
  steady: { label: "Steady Hand", blurb: "Fewer failures." },
  soft: { label: "Soft Landing", blurb: "Failures hurt less." },
  master: { label: "Master's Work", blurb: "Better results." },
};
export const SMITH_BRANCH_IDS: SmithBranch[] = ["steady", "soft", "master"];
/** Points in a branch before each of its rows opens. */
export const SMITH_GATES = [0, 2, 4, 6] as const;

export interface SmithTalent {
  id: string;
  branch: SmithBranch;
  /** Row, an index into SMITH_GATES. */
  tier: number;
  name: string;
  description: string;
  maxRanks: number;
  keystone?: boolean;
}

export const SMITH_TALENTS: SmithTalent[] = [
  {
    id: "steady_hand", branch: "steady", tier: 0, name: "Steady Hand", maxRanks: 5,
    description: "Every forge fails 2 points less per rank: at rank 5, 30% becomes 20%.",
  },
  {
    id: "old_habits", branch: "steady", tier: 1, name: "Old Habits", maxRanks: 1,
    description: "Uncommon work never fails again. He has done it a thousand times.",
  },
  {
    id: "learns_from_it", branch: "steady", tier: 2, name: "Learns From It", maxRanks: 2,
    description: "After a failure, the next forge of that quality fails 5 points less per rank, and less again after another, until one works.",
  },
  {
    id: "save_the_scraps", branch: "soft", tier: 0, name: "Save the Scraps", maxRanks: 5,
    description: "A failed forge gives back 10% of the fee you lost per rank, gold or shards.",
  },
  {
    id: "soft_hammer", branch: "soft", tier: 1, name: "Soft Hammer", maxRanks: 2,
    description: "Copies crack less often: 1 failure in 6 instead of 1 in 4, and 1 in 8 at rank 2.",
  },
  {
    id: "mend_the_crack", branch: "soft", tier: 2, name: "Mend the Crack", maxRanks: 1,
    description: "A piece that cracked can be lifted back to its old star for the fee of one forge. No second copy needed.",
  },
  {
    id: "nothing_cracks", branch: "soft", tier: 3, name: "Nothing Cracks", maxRanks: 1, keystone: true,
    description: "A failure never drops a copy a step again. You only lose the fee.",
  },
  {
    id: "haggler", branch: "master", tier: 0, name: "Haggler", maxRanks: 4,
    description: "Forging costs 5% less gold per rank.",
  },
  {
    id: "spare_parts", branch: "master", tier: 1, name: "Spare Parts", maxRanks: 2,
    description: "A 5% chance per rank that a forge uses up only one of the two copies. Not with Legendary copies.",
  },
  {
    id: "fine_commission", branch: "master", tier: 1, name: "Fine Commission", maxRanks: 2,
    description: "A 5% chance per rank that a commission comes out Rare instead of Uncommon.",
  },
  {
    id: "masterwork", branch: "master", tier: 2, name: "Masterwork", maxRanks: 1,
    description: "A 5% chance that a forge comes out two steps better instead of one. Never a Legendary.",
  },
  {
    id: "legend_maker", branch: "master", tier: 3, name: "Legend Maker", maxRanks: 1, keystone: true,
    description: "Legendary forges fail 15 points less.",
  },
];
export const SMITH_TALENTS_BY_ID: Record<string, SmithTalent> = Object.fromEntries(SMITH_TALENTS.map((t) => [t.id, t]));
/** A branch's talents, from its root down. */
export const smithTalentsOf = (branch: SmithBranch): SmithTalent[] => SMITH_TALENTS.filter((t) => t.branch === branch).sort((a, b) => a.tier - b.tier);

/** Ranks learned, by talent id. */
export type SmithRanks = Record<string, number>;

export const smithPointsSpent = (ranks: SmithRanks): number => Object.values(ranks).reduce((a, n) => a + n, 0);
export const smithPointsIn = (ranks: SmithRanks, branch: SmithBranch): number =>
  Object.entries(ranks).reduce((a, [id, n]) => a + (SMITH_TALENTS_BY_ID[id]?.branch === branch ? n : 0), 0);

export function canTeach(ranks: SmithRanks, id: string, points: number): boolean {
  const t = SMITH_TALENTS_BY_ID[id];
  if (!t || (ranks[id] ?? 0) >= t.maxRanks || smithPointsSpent(ranks) >= points) return false;
  return smithPointsIn(ranks, t.branch) >= SMITH_GATES[t.tier];
}

// ---------------------------------------------------------------------------
// The save's part
// ---------------------------------------------------------------------------

export interface SmithSave {
  xp: number;
  talents: SmithRanks;
  /** Failures in a row since the last success, by the quality that was to be made. */
  streak: Partial<Record<ItemQuality, number>>;
  /** Copies that cracked and still lie a step below where they were, by the key they are NOW. */
  cracked: Record<ItemKey, number>;
}
export const freshSmith = (): SmithSave => ({ xp: 0, talents: {}, streak: {}, cracked: {} });

const count = (v: unknown, most = Infinity): number => (typeof v === "number" && Number.isFinite(v) ? Math.min(most, Math.max(0, Math.floor(v))) : 0);

/** Whatever lies on disk → a smith who could have got there by the rules. */
export function sanitizeSmith(raw: unknown): SmithSave {
  if (!raw || typeof raw !== "object") return freshSmith();
  const r = raw as Record<string, unknown>;
  const xp = count(r.xp, SMITH_XP_CAP);
  const points = smithPoints(xp);
  // Learned again from the top, so no row is reached that is still shut.
  let talents: SmithRanks = {};
  const asked = (r.talents && typeof r.talents === "object" ? r.talents : {}) as Record<string, unknown>;
  for (const t of [...SMITH_TALENTS].sort((a, b) => a.tier - b.tier)) {
    for (let i = count(asked[t.id], t.maxRanks); i > 0 && canTeach(talents, t.id, points); i--) talents = { ...talents, [t.id]: (talents[t.id] ?? 0) + 1 };
  }
  const streak: SmithSave["streak"] = {};
  for (const q of Object.keys(SMITH_XP) as ItemQuality[]) {
    const n = count((r.streak as Record<string, unknown> | undefined)?.[q], 99);
    if (n) streak[q] = n;
  }
  const cracked: SmithSave["cracked"] = {};
  for (const [key, v] of Object.entries((r.cracked && typeof r.cracked === "object" ? r.cracked : {}) as Record<string, unknown>)) {
    if (parseItemKey(key) && count(v)) cracked[key] = count(v);
  }
  return { xp, talents, streak, cracked };
}

/** Forgets cracked copies that have left the bag since. Every change to the save goes through
 *  here (GameStateContext). The same object back when nothing has changed. */
export function tidyCracks<S extends { items: Record<string, number>; smith: SmithSave }>(save: S): S {
  const { cracked } = save.smith;
  const keys = Object.keys(cracked);
  if (keys.every((k) => cracked[k] <= (save.items[k] ?? 0))) return save;
  const kept: SmithSave["cracked"] = {};
  for (const k of keys) {
    const n = Math.min(cracked[k], save.items[k] ?? 0);
    if (n > 0) kept[k] = n;
  }
  return { ...save, smith: { ...save.smith, cracked: kept } };
}

/** Whether a copy of `key` has a step below it to drop to, and may crack at all: Epic 3★ has
 *  hardened, and Legendary never cracks. */
export function canCrack(key: ItemKey): boolean {
  const p = parseItemKey(key);
  return !!p && prevItemKey(key) !== null && p.quality !== "legendary" && !(p.quality === "epic" && p.star === 3);
}

// ---------------------------------------------------------------------------
// What the talents come to
// ---------------------------------------------------------------------------

export interface SmithMods {
  /** Points (0..1) off every fail chance. */
  steady: number;
  oldHabits: boolean;
  /** Points off per failure in a row. */
  learns: number;
  /** Part of a lost fee that comes back. */
  scraps: number;
  /** One failure in so many cracks a copy; 0 = none does. */
  crackOneIn: number;
  mends: boolean;
  /** Part of the gold fee he lets go. */
  haggle: number;
  spare: number;
  fine: number;
  master: number;
  legend: number;
}
const CRACK_ONE_IN = [4, 6, 8];
export function smithMods(smith?: Pick<SmithSave, "talents">): SmithMods {
  const r = (id: string) => smith?.talents[id] ?? 0;
  return {
    steady: 0.02 * r("steady_hand"),
    oldHabits: r("old_habits") > 0,
    learns: 0.05 * r("learns_from_it"),
    scraps: 0.1 * r("save_the_scraps"),
    crackOneIn: r("nothing_cracks") ? 0 : CRACK_ONE_IN[r("soft_hammer")] ?? 8,
    mends: r("mend_the_crack") > 0,
    haggle: 0.05 * r("haggler"),
    spare: 0.05 * r("spare_parts"),
    fine: 0.05 * r("fine_commission"),
    master: 0.05 * r("masterwork"),
    legend: 0.15 * r("legend_maker"),
  };
}
