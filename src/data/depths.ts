// ============================================================================
// THE DEPTHS — floor / wave data
// Declarative tuning for the PvE descent. The WaveController reads these to
// build a floor's monster queue; nothing here runs inside the tick loop.
//
// Floors roll out the bestiary in themed tiers; every BOSS_FLOOR_INTERVAL-th
// floor appends the tier's boss to the end of the wave (it emerges once the
// fodder has thinned). Wave sizes are budget-driven, mirroring the AIDeck
// cost model: deeper floor → bigger budget → more / meatier monsters.
// ============================================================================

export interface DepthsTier {
  /** Inclusive floor range this tier covers. */
  floors: [number, number];
  /** Monster id → wave-budget cost. Cheap fodder fills a wave; costly
   *  monsters make it meaner. */
  monsters: Record<string, number>;
  /** Boss appended on boss floors (every 5th). */
  boss: string;
}

/** Every 5th floor is a boss floor. */
export const BOSS_FLOOR_INTERVAL = 5;

/** Fraction of a boss floor's budget spent on fodder (the rest is the boss).
 *  Dropped 0.7 → 0.45 in the progression retune: with the whole chain's fodder
 *  now beatable (cap 9), a 70% pool arrived at the boss with a spent, depleted
 *  warband and no time left to burn its HP — every boss floor swept 0%. Less
 *  fodder means the warband reaches the boss healthier, so the boss itself
 *  becomes the fight (targets ~50% at intended power). */
export const BOSS_FLOOR_FODDER_SHARE = 0.45;

/** Seconds between trickle-spawns while the field has room. */
export const WAVE_SPAWN_INTERVAL_SEC = 0.5;

// ---------------------------------------------------------------------------
// Boss-floor pacing. On a boss floor the fodder no longer shares the field with
// the boss: the whole fodder pool must be CLEARED first, then the rare catalyst
// (if it rolled), then the boss — each heralded by a telegraph banner. This
// turns boss floors into a real climax instead of a swarm. Applies to every
// dungeon's boss floors (incl. the Depths' every-5th). Non-boss floors keep the
// continuous trickle above.
// ---------------------------------------------------------------------------

/** Telegraph pause (seconds) between the banner appearing and the rare/boss
 *  actually entering from the top edge. */
export const BOSS_TELEGRAPH_SEC = 2;
/** How long (seconds) the telegraph banner stays on screen — a touch longer
 *  than the pause, so it lingers as the unit walks in. */
export const BOSS_BANNER_SEC = 2.7;

/** Boss "brace up" beat: when a boss/rare telegraph fires on a cleared field, the
 *  sim FREEZES and the survivors pull back into a centered row facing the entrance,
 *  then the fight resumes from that formation. These tune the frozen window (the
 *  in-battle twin of the descent march-in hold). */
/** The row's y as a fraction of field height (arena center = 0.5). */
export const BOSS_BRACE_ROW_Y_FRAC = 0.5;
/** Failsafe cap on the frozen window (seconds). The client cinematic releases the
 *  hold the instant the band lands; headless (no cinematic) auto-releases here, so
 *  the reposition is deterministic either way — frozen ticks change no sim state. */
export const BOSS_BRACE_FAILSAFE_SEC = 3;

// ---------------------------------------------------------------------------
// Per-floor stat scaling — the depth pressure dial. Monsters spawn with these
// linear multipliers so floor 1 matches the bestiary exactly and every floor
// deeper is meaner. HP climbs faster than damage on purpose: tankier monsters
// saturate the field and create pressure, while damage growth is what makes
// player deaths feel cheap. When unit levels/items land, they become the
// player-side counter-curve to this.
// ---------------------------------------------------------------------------

/** Extra monster HP per floor past 1 (linear). Softened 0.08 → 0.06 in the
 *  progression retune: the per-floor multiplier compounds with the elite-level
 *  bake on bosses, inflating deep-floor boss HP so far that mid-tier boss floors
 *  swept 0% at their intended (non-legendary) gear. */
export const DEPTHS_HP_PER_FLOOR = 0.06;
/** Extra monster damage per floor past 1 (linear). Softened 0.05 → 0.04 to match. */
export const DEPTHS_DMG_PER_FLOOR = 0.04;

/** Stat multipliers for monsters spawned on `floor` (bosses included). */
export function floorStatMultipliers(floor: number): { hp: number; dmg: number } {
  const depth = Math.max(0, floor - 1);
  return {
    hp: 1 + DEPTHS_HP_PER_FLOOR * depth,
    dmg: 1 + DEPTHS_DMG_PER_FLOOR * depth,
  };
}

/**
 * The tier rollout. Only the fodder tier exists so far (Depths slice 1);
 * later tiers (undead / deep crypt / the throne) slot in as their monsters
 * are built. Floors past the last tier reuse it.
 */
export const DEPTHS_TIERS: DepthsTier[] = [
  {
    floors: [1, 5],
    // Cheap costs keep early waves swarmy — floor 1 (budget 13) rolls a dozen
    // or so bodies rather than a handful of expensive ones.
    monsters: { giant_rat: 1, skeleton: 1, zombie_shambler: 2 },
    boss: "bloater",
  },
];

export function tierForFloor(floor: number): DepthsTier {
  for (const tier of DEPTHS_TIERS) {
    if (floor >= tier.floors[0] && floor <= tier.floors[1]) return tier;
  }
  return DEPTHS_TIERS[DEPTHS_TIERS.length - 1];
}

/** Total wave budget for a floor — the length dial (stat scaling above is the
 *  difficulty dial). High baseline + gentle growth: every floor is a real
 *  horde (~28 bodies on floor 1), while attrition ramps via stat scaling. */
export function waveBudget(floor: number): number {
  return 25 + floor * 3;
}

export function isBossFloor(floor: number): boolean {
  return floor % BOSS_FLOOR_INTERVAL === 0;
}

// ---------------------------------------------------------------------------
// The rare one. Every dungeon has one: in a room of its own behind one of the
// paths, or before the boss. Where somebody of the ten is fighting it already, on
// Hard, it is data/feuds. The spawn is pure (seed, floor).
// ---------------------------------------------------------------------------

export interface RareSpawn {
  /** The floor it is on where the boss's floor is a number (tests, and whoever has no run). */
  floor: number;
  spawnId: string;
  /** How likely it comes before the boss. */
  chance: number;
}

export const THE_SLIME: RareSpawn = { floor: 5, spawnId: "slime", chance: 0.15 };

// This module is the home
// of the shared shapes (DepthsTier, RareSpawn) + the Depths' own tuning.
