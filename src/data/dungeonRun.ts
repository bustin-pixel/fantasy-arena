// ============================================================================
// Dungeon runs — the RNG "hunt for the boss" descent model.
//
// A run is a single dive into one dungeon: you descend randomized floors,
// deeper = harder, until the boss LAIR appears — at a run-seeded random depth —
// and you defeat it, which clears the dungeon. Leaving or losing ends the run;
// the next attempt re-rolls a fresh seed (a fresh-run roguelike loop). The floor
// NUMBER is an internal difficulty/scaling counter (fed to the existing pure
// (dungeon, floor) wave/scaling helpers), hidden from the player.
//
// Determinism: the boss-depth roll draws its OWN seeded meta stream off the run
// seed (never the sim RNG), exactly like encounters.assignOmens — so it can
// never perturb combat, and a run's boss depth is fixed the moment it starts
// (and reproducible for tests).
// ============================================================================

import { RNG } from "@/utils/rng";
import type { Dungeon } from "@/data/dungeons";
import type { EncounterKind, Omen, OmenArrow } from "@/data/encounters";
import type { TierId } from "@/data/tiers";
import type { FormationMark } from "@/types";
import { givesIn, holdsUpBoss, NOBODY_THERE, type RivalId, type WhoIsThere } from "@/data/rivals";
import { isHoard } from "@/data/encounters";

/** XOR salt so the boss-depth roll is its own stream, distinct from OMEN_SALT
 *  and every wave/reward stream. */
const BOSS_DEPTH_SALT = 0x5b0_5de6;

export interface BossDepthConfig {
  /** Earliest floor the boss can appear (floors below are always safe). */
  minFloor: number;
  /** Floor the boss is GUARANTEED by (caps a run's length). */
  maxFloor: number;
  /** Boss chance at minFloor. */
  baseChance: number;
  /** Added boss chance per floor past minFloor (ramps toward the guarantee). */
  chanceStep: number;
}

/** Global defaults: floors 1–4 are always safe (the lair can never appear before
 *  floor 5), then a ramping boss chance (25% at floor 5, +15%/floor), forced by
 *  floor 10. Expected boss depth ≈ floor 6–7, so a run is a real descent with
 *  room to vary. A dungeon overrides any field via its bossMinFloor/
 *  bossMaxFloor/bossBaseChance/bossChanceStep. */
export const DEFAULT_BOSS_DEPTH: BossDepthConfig = {
  minFloor: 5,
  maxFloor: 10,
  baseChance: 0.25,
  chanceStep: 0.15,
};

export function bossDepthConfig(dungeon: Dungeon): BossDepthConfig {
  return {
    minFloor: dungeon.bossMinFloor ?? DEFAULT_BOSS_DEPTH.minFloor,
    maxFloor: dungeon.bossMaxFloor ?? DEFAULT_BOSS_DEPTH.maxFloor,
    baseChance: dungeon.bossBaseChance ?? DEFAULT_BOSS_DEPTH.baseChance,
    chanceStep: dungeon.bossChanceStep ?? DEFAULT_BOSS_DEPTH.chanceStep,
  };
}

/** The floor this run's boss lair sits on — a run-seeded escalating roll. Below
 *  minFloor is always safe; from minFloor the chance ramps each floor; maxFloor
 *  is a hard guarantee. Deterministic in runSeed (reproducible for tests). */
export function rollBossDepth(runSeed: number, dungeon: Dungeon): number {
  const cfg = bossDepthConfig(dungeon);
  const rng = new RNG((runSeed ^ BOSS_DEPTH_SALT) >>> 0);
  for (let f = cfg.minFloor; f < cfg.maxFloor; f++) {
    const chance = Math.min(
      1,
      cfg.baseChance + cfg.chanceStep * (f - cfg.minFloor)
    );
    if (rng.next() < chance) return f;
  }
  return cfg.maxFloor;
}

/** A single dive into one dungeon, carried across floors by the app shell. The
 *  floor NUMBER (`depth`) drives scaling but is hidden from the player; the boss
 *  sits at `bossDepth`. `encounter` is the CURRENT floor's flavor (from the omen
 *  chosen leaving the previous floor; "normal" on entry). */
export interface DungeonRun {
  dungeonId: string;
  depth: number;
  runSeed: number;
  bossDepth: number;
  encounter: EncounterKind;
  /** Difficulty tier picked on the atlas sheet — frozen for the whole run (a
   *  deterministic match input, like unitLevels; it never draws RNG). */
  tier: TierId;
  /** The key it is run at, on top of Elite (data/keys); 0 = none. */
  key: number;
  /** Whether anybody of the warband has fallen in a room behind us: a key turns up two if
   *  nobody has. */
  fallen: boolean;
  /** Whether this run has already met its fusion-quest rare on a rare-quarry
   *  encounter floor. Once true, the boss floor skips its rare roll (mutual
   *  exclusivity) and no further rare quarry is offered — one rare per run. */
  rareSpawned: boolean;
  /** How many treasure rooms this run has been in: the more, the likelier a mimic
   *  (data/roomSecrets). */
  rooms: number;
  /** Whether one of them had a mimic in it. That is the end of treasure rooms for this
   *  run (the user, 2026-12-27). */
  mimicMet: boolean;
  /** Who of this dungeon's survivors has still to be found (data/survivors), who has been and
   *  walks along, and who is in trouble in this very room. */
  lost: string[];
  along: string[];
  found: string | null;
  /** Who of them cannot be helped with this warband. */
  stuck: readonly string[];
  /** Who still lies in wait on this way (data/rivals), beaten how often before, and who does in this very room. */
  rival: RivalId | null;
  before: number;
  facing: RivalId | null;
  /** The rare one of this dungeon has company (data/feuds): then it is in its own room, if anywhere, and
   *  not at the boss's. */
  feud: boolean;
  /** The previous floor's deploy-time marks, carried forward so the next floor
   *  fields the warband automatically (the march-in). Set as the player leaves a
   *  floor; unset on floor 1 (manual placement). Transient App state — never
   *  persisted, so it dies with the run. */
  formation?: FormationMark[];
}

/** Whether `depth` is this run's boss floor (the lair). */
export function isBossDepth(run: DungeonRun, depth: number = run.depth): boolean {
  return depth === run.bossDepth;
}

/** Start a fresh run at floor 1. `runSeed` is generated OUTSIDE (App) so this
 *  module stays free of Math.random, like the other leaf data modules. */
export function makeRun(
  dungeonId: string,
  dungeon: Dungeon,
  runSeed: number,
  tier: TierId = "normal",
  key = 0,
  /** Whom they will come upon. */
  who: WhoIsThere = NOBODY_THERE
): DungeonRun {
  return {
    dungeonId,
    depth: 1,
    runSeed,
    bossDepth: rollBossDepth(runSeed, dungeon),
    encounter: "normal",
    tier,
    key,
    fallen: false,
    rareSpawned: false,
    rooms: 0,
    mimicMet: false,
    lost: [...who.lost],
    along: [],
    found: null,
    stuck: who.stuck,
    rival: who.rival,
    before: who.before,
    facing: null,
    feud: who.feud,
  };
}

/** However many hard paths are taken, the boss is never sooner than this. */
export const NEAREST_BOSS = 4;

/** Where the boss is once a path with that sign is taken from `depth`: every ominous one
 *  brings the lair a floor nearer (the user, 2026-12-27), but never onto the floor just
 *  entered. It goes by the SIGN and not by what is behind it: a rare can hide behind an
 *  ominous one, and a hard path that did nothing would look broken. */
export function bossAfter(bossDepth: number, depth: number, omen: Omen): number {
  if (omen !== "ominous") return bossDepth;
  return Math.min(bossDepth, Math.max(NEAREST_BOSS, depth + 2, bossDepth - 1));
}

/** How many floors away the boss is, if it is near enough to be noticed (0 = it is not,
 *  or this is its own). */
export function bossNearness(run: DungeonRun): 0 | 1 | 2 {
  const far = run.bossDepth - run.depth;
  return far === 1 || far === 2 ? far : 0;
}

/** Who walks along once the room this run is in lies behind it. `outdone`: the Orc had more kills. */
export function alongAfter(run: Pick<DungeonRun, "along" | "found" | "stuck" | "facing" | "before">, outdone = false): string[] {
  const { along, found, stuck, facing, before } = run;
  return [...along, ...(found && !stuck.includes(found) ? [found] : []), ...(facing && givesIn(facing, before) && !outdone ? [facing] : [])];
}
/** In a room with a fight of its own, one a room. A boss waits until everybody lost is found:
 *  `depth` is the room just entered, and there must be one left for each of them. (Nobody waits for a
 *  rival but the Orc: that one comes after them, if there is a room for it.) */
function findNext(run: DungeonRun, depth: number, kind: EncounterKind, bossDepth: number, outdone = false): Pick<DungeonRun, "lost" | "along" | "found" | "rival" | "facing" | "bossDepth"> {
  const room = depth < bossDepth && kind !== "rare_spawn" && !isHoard(kind);
  const found = room ? run.lost[0] ?? null : null;
  const facing = room && !found ? run.rival : null;
  const lost = found ? run.lost.slice(1) : run.lost;
  const rival = facing ? null : run.rival;
  const still = lost.length + (holdsUpBoss(rival) ? 1 : 0);
  return {
    lost, along: alongAfter(run, outdone), found, facing, rival,
    bossDepth: still > 0 ? Math.max(bossDepth, depth + still + 1) : bossDepth,
  };
}

/** One floor further down, by the path taken. With the goblin's map in hand
 *  (`map`) a boss that would have been next waits one floor longer; `mimic`: the floor being
 *  left had one; `fell`: somebody of the warband fell on it; `outdone`: the Orc was there and had more kills. */
export function goDeeper(
  run: DungeonRun,
  way: OmenArrow,
  opts: { formation?: FormationMark[] | null; map?: boolean; mimic?: boolean; fell?: boolean; outdone?: boolean } = {}
): DungeonRun {
  const { formation, map, mimic, fell, outdone } = opts;
  const boss = map ? Math.max(run.bossDepth, run.depth + 2) : run.bossDepth;
  return {
    ...run,
    depth: run.depth + 1,
    ...findNext(run, run.depth + 1, way.kind, bossAfter(boss, run.depth, way.omen), outdone),
    encounter: way.kind,
    // One rare per run: entering its floor marks it as met.
    rareSpawned: run.rareSpawned || way.kind === "rare_spawn",
    rooms: run.rooms + (way.kind === "treasure_room" ? 1 : 0),
    mimicMet: run.mimicMet || !!mimic,
    fallen: run.fallen || !!fell,
    formation: formation ?? undefined,
  };
}
