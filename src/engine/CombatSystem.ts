// ============================================================================
// CombatSystem
// The orchestrator. Each tick it:
//   1. ticks status effects (DoT, expirations)
//   2. updates targets
//   3. runs the per-unit state machine (idle/moving/attacking/casting/stunned)
//   4. resolves basic attacks, ability casts, projectiles
//   5. advances movement + animation
//   6. checks win/loss/timeout
//
// ALL HP changes go through dealDamage/heal here so shields, lifesteal, hit
// flashes, floating numbers and death transitions stay in one deterministic
// place. No React, no Math.random — fully replayable from a seed.
// ============================================================================

import type {
  Arrival,
  BattleSnapshot,
  FloatingText,
  ItemEffect,
  MatchPhase,
  Projectile,
  ShotRider,
  Team,
  Trap,
  Unit,
  Vec2,
  Vfx,
  WaveBanner,
} from "@/types";
import { RNG } from "@/utils/rng";
import {
  FIELD_HEIGHT,
  FIELD_WIDTH,
  FLOAT_TEXT_TICKS,
  HIT_FLASH_TICKS,
  MAX_ACTIVE_UNITS_PER_SIDE,
  MAX_EFFECTS,
  MAX_PROJECTILES,
  SEC_PER_TICK,
  secToTicks,
} from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { CALLED_DEMONS, DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { CALLED_MAX, calledBy, calledLife } from "./Called";
import { knows, PROMOTIONS, raisedTo, STEPS } from "@/data/promotions";
import { EXECUTE_BELOW, LAST_STAND_BELOW, SWEEP_EVERY } from "@/data/boons";
import { BOUNTY_TOTAL_CAP_FRAC } from "@/data/endless";
import { createUnit, type ItemCarry } from "@/entities/createUnit";
import {
  abilityCastTimeTicks,
  abilityCooldownTicks,
  applyLifesteal,
  onProjectileHit,
  type AbilityContext,
  ownLifesteal,
} from "./AbilitySystem";
import { joins } from "./Horde";
import { calledPct, grownHit, grownRider, levelHeal, levelHit, rankWait } from "./Growth";
import { CALLED_FIRE } from "./kits/calledBeats";
import { getKit, type KitCtx } from "./kits/UnitKit";
import {
  applyItemRider as applyItemRiderTo,
  runSwingEffects,
} from "./items/swingEffects";
import type { TwistId } from "@/data/keys";
import { fireMarks, gripHurts, leaveFire, lightFire, stepFires, stepTwists, tapsToFree, turnsAside, type Fire } from "./Twists";
import { dearer, itself, marksOf, runClear, stepBossMove, stepsInto, stepThrown, stillHeld, stillTied, threatTo, wayRound } from "./BossMoves";
import { atMost, holdsAt, stepMarks } from "./BossStrength";
import { dealOpen } from "./Deal";
import { atTheRing, walledOff } from "./Duel";
import { gripOn, takeTaps } from "./Taps";
import { openRift } from "./kits/rares/kingsHand";
import { callIn } from "./Arrivals";
import { countKill, type KillRace } from "./KillRace";
import { note, noteHeal, noteKill, type DeedLog } from "./Deeds";
import { itsOwn, stepTurned } from "./Turned";
import { follows, stepMovement, type Post } from "./MovementSystem";
import { along, bodyDist, strikeDist } from "./Reach";
import { updateTarget } from "./TargetingSystem";
import {
  applyEffect,
  attackDelayMultiplier,
  hasEffect,
  isFeared,
  isPolymorphed,
  isSilenced,
  isStunned,
  isWarded,
  makeEffect,
  tickEffects,
  tryConsumeShield,
} from "./StatusEffectSystem";
import { stepAnimation } from "./AnimationSystem";
import {
  ARCANE_STORM_DAMAGE,
  BULWARK_SHIELD_FRAC,
  RALLY_HASTE_MAG,
  RALLY_SEC,
  RALLY_SURGE_FRAC,
  type SpellId as CommanderSpellId,
} from "@/meta/commander";

/** Team-wide combat multipliers, read at the funnel sites. Identity by default
 *  (all 1s / lifesteal 0) so Arena/Depths are unaffected; Endless mode's boons
 *  fold into the player's set. Reading these at the funnels (rather than mutating
 *  per-unit stats) means the mods survive kits that recompute stats every tick and
 *  cover summoned units for free. */
/** An every-Nth-attack status rider granted by a boon (Thunderclap stun, Venom
 *  poison). Applied to the target in performBasicAttack. */
export interface TeamRider {
  effectType: import("@/types").StatusEffectType;
  everyNth: number;
  durationSec: number;
  magnitude?: number;
  damagePerTick?: number;
  tickIntervalSec?: number;
  /** What it does a second, as a part of the blow that plants it. */
  ofBlow?: number;
  /** Whoever it cannot hold is struck again instead. */
  elseAgain?: true;
}

export interface TeamMods {
  /** Outgoing damage multiplier. */
  dmgMult: number;
  /** Attack-cooldown multiplier (<1 = faster attacks). */
  atkDelayMult: number;
  /** Move-speed multiplier. */
  moveSpeedMult: number;
  /** Incoming damage multiplier (<1 = takes less). */
  damageTakenMult: number;
  /** Additive lifesteal fraction on top of a unit's own (melee). */
  lifestealBonus: number;
  // --- proc / mechanic mods (Endless slice-2 boons; all identity by default) ---
  /** A commander's talent: +frac damage vs enemies below EXECUTE_THRESHOLD. */
  executeBonus: number;
  /** Thornmail: reflect this fraction of incoming damage at the attacker. */
  thornsFrac: number;
  /** Bloodfeast: heal the whole team this many HP per kill. */
  killHeal: number;
  /** Bounty Hunter: killer gains this FRACTION of its own max HP, permanently,
   *  per kill — capped per wave by BOUNTY_WAVE_CAP_FRAC. A percentage rather than
   *  a flat number so it keeps pace with a deep run without the flat version's
   *  runaway (see the note in EndlessController.applyBoon). */
  bountyPct: number;
  /** Overheal Ward: overheal banks as shield. */
  overheal: boolean;
  /** Last Breath: once-per-wave cheat death (consumes unit.cheatDeathReady). */
  lastBreath: boolean;
  /** Overkill: every Nth attack deals double (0 = off). */
  critEveryNth: number;
  /** Marksman's Focus: ranged basics lifesteal this fraction. */
  rangedLifesteal: number;
  /** Berserker's Rhythm: live attack-speed bonus, ramped by the controller. */
  rhythmBonus: number;
  /** Siege Train: live outgoing-damage bonus that climbs the longer the current
   *  wave has run. Ramped by the EndlessController like rhythmBonus; 0 = off. */
  siegeBonus: number;
  /** Soul Harvest: live outgoing-damage bonus accumulated from kills this wave.
   *  Reset each wave start by the EndlessController; 0 = off. */
  killStackBonus: number;
  /** Worldbreaker: each hit additionally rends this fraction of the TARGET's max
   *  HP. Unlike every other damage mod this is enemy-relative, so it does not
   *  decay against a growing horde. 0 = off. */
  maxHpRend: number;
  // (The rest of Endless' boons, data/boons. All 0 without them.)
  /** Vampirism and its like: what every attack of a melee and of a ranged unit gives it back of its max HP. */
  hitHeal: number;
  shotHeal: number;
  /** Marksman's Focus: more damage of ranged units. */
  shotDmg: number;
  /** Executioner: more damage to whoever is below EXECUTE_BELOW. */
  execute: number;
  /** Trophy Hunter: to and from a boss or a rare. */
  bossDmg: number;
  bossGuard: number;
  /** Festering Wounds: to whoever is poisoned. */
  festering: number;
  /** Shield Wall: by whoever has a shield. */
  shieldFury: number;
  /** Last Stand: taken off what hits somebody who is low. */
  lastStand: number;
  /** Sweeping Blows: what everybody close to the target gets of every SWEEP_EVERY-th blow. */
  sweep: number;
  /** Steady Hands: a shield of this much of max HP for everybody when somebody is tapped out of danger. */
  tapShield: number;
  /** Bloodfeast: each kill heals everybody by this much of their max HP. */
  killHealPct: number;
  /** Last Breath leaves them at this much of it (0: at 1 HP). */
  lastBreathAt: number;
  /** Thunderclap / Venom Coating on-hit riders. */
  onHitRiders: TeamRider[];
  /** Compendium slayer bonus: outgoing damage multiplier vs a specific enemy
   *  defId (missing = 1). Meta-precomputed per match from lifetime kills
   *  (MatchOptions.slayerBonuses); identity {} keeps slayer-less sims
   *  byte-identical. */
  slayerVs: Record<string, number>;
  // --- commander talent mods (MatchOptions.commanderMods; identity default) ---
  /** Units this team deploys arrive shielded for this fraction of max HP. */
  deployShieldFrac: number;
  /** Ability-cooldown multiplier (<1 = faster casts), the team twin of
   *  itemMods.cooldownMult (they stack multiplicatively). */
  abilityCooldownMult: number;
  /** Spell wind-up multiplier (<1 = shorter cast bars). Commander Swift
   *  Incantation; read where a cast-time ability begins its cast. */
  castTimeMult: number;
  /** Additive summon stat % on top of the summoner's own sigilPct. */
  summonStatPct: number;
  /** Outgoing damage multiplier for MAGIC-school sources only. */
  magicDmgMult: number;
  /** Chronomancer: this team's abilities begin the battle off cooldown. */
  abilitiesStartReady: boolean;
}

export function identityTeamMods(): TeamMods {
  return {
    dmgMult: 1,
    atkDelayMult: 1,
    moveSpeedMult: 1,
    damageTakenMult: 1,
    lifestealBonus: 0,
    executeBonus: 0,
    thornsFrac: 0,
    killHeal: 0,
    bountyPct: 0,
    overheal: false,
    lastBreath: false,
    critEveryNth: 0,
    rangedLifesteal: 0,
    rhythmBonus: 0,
    siegeBonus: 0,
    killStackBonus: 0,
    maxHpRend: 0,
    hitHeal: 0, shotHeal: 0, shotDmg: 0, execute: 0, bossDmg: 0, bossGuard: 0, festering: 0, shieldFury: 0, lastStand: 0, sweep: 0, tapShield: 0, killHealPct: 0, lastBreathAt: 0,
    onHitRiders: [],
    slayerVs: {},
    deployShieldFrac: 0,
    abilityCooldownMult: 1,
    castTimeMult: 1,
    summonStatPct: 0,
    magicDmgMult: 1,
    abilitiesStartReady: false,
  };
}

export interface SimState {
  tick: number;
  phase: MatchPhase;
  units: Unit[];
  projectiles: Projectile[];
  floatingTexts: FloatingText[];
  vfx: Vfx[];
  traps: Trap[];
  clockTicks: number;
  /** Endless: the last enemy of the wave is down. What was still on its way hurts nobody any more. */
  waveWon?: boolean;
  rng: RNG;
  idCounter: number;
  /** Reserve cards still deployable per side. Set by MatchController each tick.
   *  A side only loses when its board is empty AND it has no reserves left. */
  playerReserves: number;
  enemyReserves: number;
  /** Per-side concurrent-unit caps. Arena keeps the shared 2; The Depths raises
   *  them (player 4, enemy 8). MatchController sets these at match creation;
   *  the summon flush derives its ceiling from them. */
  activeCaps: { player: number; enemy: number; /** Nobody is called in on their side once so many of them are up (a key: for phones' sake). */ most?: number };
  /** Opening ability grace: ticks remaining during which units hold their active
   *  casts (they still move + basic-attack). MatchController arms this at battle
   *  start; a hand-built sim (tests, direct use) leaves it 0 = no grace. */
  castGraceTicks: number;
  /** Units queued to spawn from inside dealDamage (slime splits/clones).
   *  Flushed each tick alongside ability-driven summons. `init` stamps
   *  deterministic starting state on the created unit (Slime Knight blobs/rebirth). */
  /** What each of the player's units has done so far (engine/Deeds). */
  deeds: DeedLog;
  /** The Orc's contest in The Wilds (engine/KillRace). */
  race?: KillRace;
  damageSpawns: {
    defId: string;
    team: Team;
    pos: Vec2;
    /** Creator's level — summons inherit it (stats bake before `init` runs). */
    level?: number;
    /** Creator's carried equipment — rides INERT unless the spawn's defId is
     *  the gear's owner (Slime Knight rebirth). True summons never activate it. */
    items?: ItemCarry;
    /** Creator's Summoner's Sigil bonus and rank — spawned units get +frac stats. */
    sigilPct?: number;
    /** Creator's uid, stamped on the spawn as `spawnedBy` (presentation only). */
    from?: string;
    init?: (u: Unit) => void;
    /** However many there are already. */
    sure?: boolean;
  }[];
  /** Monsters still on their way in — not in the fight, not targetable. Filled
   *  by the wave directors, stepped by engine/Arrivals. */
  arrivals: Arrival[];
  /** What stands in the room and is walked round (a treasure room's chests). */
  posts?: readonly Post[];
  /** Boss-floor telegraph banner (rare catalyst / boss incoming), or null. Set
   *  by the WaveController; surfaced to the HUD via the snapshot. */
  waveBanner: WaveBanner | null;
  /** Per-team combat multipliers (Endless boons fold into `player`; identity in
   *  Arena/Depths). Read at the damage / attack-speed / movement / lifesteal
   *  funnels. */
  teamMods: { player: TeamMods; enemy: TeamMods };
  /** The commander's castable, queued by MatchController.castCommanderSpell and
   *  consumed at the TOP of the next tick — a deterministic seam, so a tap's
   *  wall-clock arrival inside a frame can never shift the outcome. Null = none. */
  pendingCommanderSpell: CommanderSpellId | null;
  /** Whom the player has tapped since the last tick, taken the same way (engine/Taps). */
  pendingTaps: string[];
  /** What a key puts into this fight, and the fire on the floor (engine/Twists). */
  twists: readonly TwistId[];
  /** How many times as strong a dungeon's plain monsters are because a Legendary came along
   *  (data/promotions pressOf). 1 = nothing. */
  press: number;
  fires: Fire[];
  /** Rally's remaining surge window (ticks): while > 0, player-side outgoing
   *  damage is scaled by 1 + RALLY_SURGE_FRAC. 0 = inactive (the identity). */
  commanderSurgeTicks: number;
}

export function createSimState(seed: number, clockSec: number): SimState {
  return {
    tick: 0,
    phase: "deployment",
    units: [],
    projectiles: [],
    floatingTexts: [],
    vfx: [],
    traps: [],
    clockTicks: secToTicks(clockSec),
    rng: new RNG(seed),
    idCounter: 0,
    playerReserves: 0,
    enemyReserves: 0,
    activeCaps: {
      player: MAX_ACTIVE_UNITS_PER_SIDE,
      enemy: MAX_ACTIVE_UNITS_PER_SIDE,
    },
    castGraceTicks: 0,
    pendingCommanderSpell: null,
    pendingTaps: [],
    commanderSurgeTicks: 0,
    twists: [],
    press: 1,
    fires: [],
    deeds: {},
    damageSpawns: [],
    arrivals: [],
    waveBanner: null,
    teamMods: { player: identityTeamMods(), enemy: identityTeamMods() },
  };
}

function nextId(state: SimState, prefix: string): string {
  return `${prefix}${state.idCounter++}`;
}

// ---------------------------------------------------------------------------
// Item-effect helpers — per-unit equipment (unit.itemMods), the per-unit twin
// of TeamMods. Every read is `?.`-guarded so an unequipped unit costs nothing
// and an itemless sim stays byte-identical to pre-items builds.
// ---------------------------------------------------------------------------

/** Items' execute threshold (Soldier's Blade legendary): below 25% HP. */
const ITEM_EXECUTE_THRESHOLD = 0.25;
/** …and the commander's. */
export const EXECUTE_THRESHOLD = 0.25;

function findItemEffect<K extends ItemEffect["kind"]>(
  unit: Unit,
  kind: K
): Extract<ItemEffect, { kind: K }> | undefined {
  return unit.itemMods?.effects.find(
    (e): e is Extract<ItemEffect, { kind: K }> => e.kind === kind
  );
}

/** Pack Tactics (Alpha's Pelt legendary): bonus fraction per LIVING ally. */
function packTacticsFrac(state: SimState, unit: Unit): number {
  const pt = findItemEffect(unit, "packTactics");
  if (!pt) return 0;
  let allies = 0;
  for (const u of state.units) {
    if (u !== unit && u.team === unit.team && u.state !== "dead") allies++;
  }
  return pt.perAlly * allies;
}

/** Apply an item rider's status + impact vfx to a target. Thin wrapper over the
 *  items-module resolver, binding this module's local spawnVfx. */
function applyItemRider(
  state: SimState,
  target: Unit,
  sourceUid: string,
  r: ShotRider
): void {
  applyItemRiderTo(target, sourceUid, r, (v) => spawnVfx(state, v));
}

/** Per-tick equipment upkeep: Heartwood regen (through the heal funnel, once
 *  per second on the global clock) and the Runeward barrier re-form timer.
 *  Runs in the pre-gate maintenance slot, so it ticks even while stunned. */
function stepItemUpkeep(
  state: SimState,
  unit: Unit,
  heal: (t: Unit, amt: number) => void
): void {
  for (const e of unit.itemMods!.effects) {
    if (e.kind === "regen") {
      if (state.tick % secToTicks(1) === 0 && unit.hp < unit.maxHp) {
        const doubled = e.doubledBelowHalf && unit.hp < unit.maxHp / 2 ? 2 : 1;
        heal(
          unit,
          Math.max(1, Math.round((unit.maxHp * e.pctPerSec * doubled) / 100))
        );
      }
    } else if (e.kind === "runicBarrier") {
      if (unit.barrierCountdown == null || unit.barrierCountdown <= 0) {
        const amt = Math.round(unit.maxHp * e.frac);
        unit.shieldHp = Math.max(unit.shieldHp, amt);
        unit.shieldHpMax = Math.max(unit.shieldHpMax, unit.shieldHp);
        unit.barrierCountdown = secToTicks(e.intervalSec);
      } else {
        unit.barrierCountdown--;
      }
    }
  }
}

// ---------------------------------------------------------------------------
// HP mutation helpers — the ONLY places hp changes.
// ---------------------------------------------------------------------------

/** Hard cap on how deep a damage REFLECT chain may recurse (see below). Set far
 *  above any converging chain — a geometric reflect at the harshest fraction in
 *  the game shrinks to nothing within ~13 bounces even from absurd damage — so
 *  it only ever truncates a chain that would otherwise never terminate. */
const MAX_DAMAGE_CHAIN = 24;

/** Bounty Hunter's per-wave ceiling, as a fraction of the killer's max HP at the
 *  START of the wave. Without it a deep 40-body wave compounds a warband into
 *  invulnerability; with it the boon stays a strong steady climb. */
export const BOUNTY_WAVE_CAP_FRAC = 0.25;

/** Worldbreaker's rend may add at most this multiple of the hit it rides on.
 *  See the note at its use site — without a cap it defeats the whole HP curve. */
export const MAX_HP_REND_CAP_MULT = 5;
/** Sweeping Blows reach this far round the target. */
const SWEEP_R = 60;

function makeDamageDealer(
  state: SimState,
  makeKitCtx: (subject: Unit, damageContext?: boolean) => KitCtx,
  heal: (target: Unit, amount: number) => void,
  /** This damage is a burn or a poison eating on. */
  isEating: () => boolean
) {
  // Re-entrancy depth. dealDamage recurses by design: a hit can fire the target's
  // reflect (Thornmail / Squire's Plate thorns / Runeward feedback), and that
  // reflect is itself a hit that can fire the ATTACKER's reflect. Fractional
  // reflects shrink geometrically and converge, which is what the code below
  // assumed — but a KIT reflect for a FLAT amount never shrinks. The Wildheart's
  // 6-damage Thorned Hide traded against any thornsFrac ping-ponged until the
  // call stack blew, hard-crashing the run (reachable in Endless via Thornmail,
  // and in the Overgrowth via a legendary Squire's Plate). Cap the chain here
  // rather than trusting every present and future kit to be fraction-based.
  // Deterministic: a plain counter, no RNG, identical on every replay.
  let depth = 0;

  function dealDamage(target: Unit, amount: number, source: Unit, sure = false): void {
    if (depth >= MAX_DAMAGE_CHAIN) return;
    depth++;
    try {
      resolveDamage(target, amount, source, sure);
    } finally {
      depth--;
    }
  }

  function resolveDamage(target: Unit, amount: number, source: Unit, sure: boolean): void {
    if (target.state === "dead" || (state.waveWon && target.team === "player")) return;
    if (turnsAside(state, target, () => spawnFloatingText(state, target, "Shielded!", "crit"))) return;

    const kit = getKit(target.defId);

    // [seam] kit full-negate veto: the target avoids the hit entirely and shows
    // its own text (the rogues' 50% Slippery dodge; Killing Spree damage immunity).
    // Runs before shield/mitigation so a dodged blow costs nothing — no HP change,
    // no hit flash, no "-0". Identity for every unit without the hook (the guard
    // is false), so no other unit's digest moves.
    if (
      amount > 0 &&
      !sure &&
      kit?.onWouldTakeDamage &&
      kit.onWouldTakeDamage(target, amount, source, makeKitCtx(target, true))
    ) {
      return;
    }

    if (amount > 0 && source.team !== target.team && !isEating()) note(state.deeds, target, "blows");

    // Shield fully blocks a single hit.
    if (!sure && tryConsumeShield(target)) {
      spawnFloatingText(state, target, "Block", "heal");
      target.hitFlash = HIT_FLASH_TICKS;
      return;
    }

    // [seam] kit incoming-damage modifier (open contract 1): reduce the hit before
    // HP is applied (Aegis magic soak → 0.25x). Identity while un-migrated; the
    // post-hit shield bank rides onDamaged below.
    let effAmount = amount;
    if (amount > 0 && kit?.modifyIncomingDamage) {
      effAmount = kit.modifyIncomingDamage(target, effAmount, source, makeKitCtx(target, true));
    }

    // Team-wide combat mods: the source's outgoing multiplier and the target's
    // incoming multiplier fold in alongside the unit's own damageTakenMult.
    // Identity (×1) in Arena/Depths, so those runs stay byte-identical.
    const srcMods = state.teamMods[source.team];
    // Commander: bonus damage vs a target already below the execute threshold.
    const execMult =
      srcMods.executeBonus > 0 &&
      target.maxHp > 0 &&
      target.hp / target.maxHp < EXECUTE_THRESHOLD
        ? 1 + srcMods.executeBonus
        : 1;
    // Compendium slayer: the team's lifetime-kill bonus vs this exact monster.
    const slayerMult = srcMods.slayerVs[target.defId] ?? 1;
    // Commander Arcane Infusion: school-gated team damage (identity ×1 unless
    // the talent is in play AND the source is a magic-school unit).
    const magicMult =
      srcMods.magicDmgMult !== 1 &&
      getUnitDef(source.defId).school === "magic"
        ? srcMods.magicDmgMult
        : 1;
    // Commander Rally: the surge window boosts PLAYER outgoing damage only
    // (the spell is the player's; identity while the window is closed).
    const surgeMult =
      state.commanderSurgeTicks > 0 && source.team === "player"
        ? 1 + RALLY_SURGE_FRAC
        : 1;
    // Equipment mods, the per-unit twins: source-side execute / giant slayer /
    // pack tactics, target-side damage reduction / magic reduction / pack
    // tactics. Both stay exactly 1 for unequipped units.
    let itemMult = 1;
    const srcItems = source.itemMods;
    if (srcItems) {
      if (
        srcItems.executeBonus > 0 &&
        target.maxHp > 0 &&
        target.hp / target.maxHp < ITEM_EXECUTE_THRESHOLD
      ) {
        itemMult *= 1 + srcItems.executeBonus;
      }
      if (srcItems.giantSlayerPct > 0 && target.maxHp > source.maxHp) {
        itemMult *= 1 + srcItems.giantSlayerPct;
      }
      const pt = packTacticsFrac(state, source);
      if (pt > 0) itemMult *= 1 + pt;
    }
    let itemTakenMult = 1;
    const tgtItems = target.itemMods;
    if (tgtItems) {
      itemTakenMult *= tgtItems.damageTakenMult;
      if (
        tgtItems.magicTakenMult !== 1 &&
        getUnitDef(source.defId).school === "magic"
      ) {
        itemTakenMult *= tgtItems.magicTakenMult;
      }
      const pt = packTacticsFrac(state, target);
      if (pt > 0) itemTakenMult *= Math.max(0, 1 - pt);
    }
    // Endless deep-tier boons: Siege Train ramps with how long this wave has run,
    // Soul Harvest with how many have died in it. Both turn "this wave is
    // dragging" into "this wave is getting easier", which is what stops a deep
    // wave becoming an unwinnable slog. Identity (×1) when both are 0.
    const rampMult = (1 + srcMods.siegeBonus + srcMods.killStackBonus) * boonsIn(srcMods, source, state.teamMods[target.team], target);
    const scaled =
      effAmount *
      srcMods.dmgMult *
      rampMult *
      execMult *
      slayerMult *
      magicMult *
      surgeMult *
      itemMult *
      gripHurts(state, target, source) *
      target.damageTakenMult *
      state.teamMods[target.team].damageTakenMult *
      itemTakenMult;
    // Worldbreaker (Endless mythic): a slice of the TARGET's max HP, added after
    // every multiplier so it is untouched by them.
    //
    // CAPPED AT A MULTIPLE OF YOUR OWN HIT, and that cap is the whole design.
    // Uncapped, percent-max-HP damage makes time-to-kill INDEPENDENT of enemy
    // HP — the horde's entire HP curve stops mattering and runs simply never
    // end (measured: 69% of god-tier runs ran past wave 300 without dying).
    // Bounding it by `scaled` keeps the flavour — you tear a real chunk out of
    // anything, however vast — while leaving time-to-kill a growing function of
    // enemy HP, so the curve still closes every run. Identity when 0.
    const rend =
      srcMods.maxHpRend > 0 && source.team !== target.team
        ? Math.min(target.maxHp * srcMods.maxHpRend, scaled * MAX_HP_REND_CAP_MULT)
        : 0;
    // Rounding each hit on its own throws away up to half a point every time.
    // That is nothing against a 300 HP skeleton and EVERYTHING against a target
    // resisting 98% of what it is hit by: a 0.4-damage hit rounds to zero, the
    // same hit lands forever, and the fight deadlocks. Measured in Endless, where
    // deep monsters carry exactly that much mitigation — it was the single
    // biggest cause of runs ending on the stall clock instead of in a fight
    // (46% of runs → 8%).
    //
    // So heavily-mitigated targets CARRY the remainder between hits instead:
    // exact, lossless, still whole-number hp, still deterministic. Anything that
    // can hurt them at all now eventually kills them — which is also what makes
    // the stall detector honest, since a stall becomes a real deadlock rather
    // than an arithmetic artifact.
    //
    // Deliberately OPT-IN per unit rather than global. Carrying on every target
    // is defensible arithmetic, but it is not free: measured over 80 seeds it
    // moved the Depths boss-floor winrates by 1-4 points, and a fix for Endless
    // has no business quietly retuning two shipped modes. The flag is set exactly
    // where the mitigation is (EndlessController).
    const exact = Math.max(0, scaled + rend);
    let dmg: number;
    if (sure) {
      dmg = Math.ceil(target.hp + target.shieldHp);
    } else if (target.carryDamage) {
      target.dmgCarry += exact;
      dmg = Math.floor(target.dmgCarry);
      target.dmgCarry -= dmg;
    } else {
      dmg = atMost(target, source, Math.round(exact));
    }
    let shown = dmg; // pre-absorb hit shown as the floating number

    // [seam] Nobody can hurt a boss past a mark on his health bar until he has made the
    // move it stands for (engine/BossStrength).
    const least = holdsAt(target);
    if (least > 0 && target.hp + target.shieldHp - dmg < least) {
      dmg = shown = Math.max(0, target.hp + target.shieldHp - least);
      if (target.marks![0].waited === undefined) {
        target.marks![0].waited = 0;
        shown = 0; // the word stands where the number would
        spawnFloatingText(state, target, "Not yet!", "crit");
      }
    }

    // Absorb shield (overhealth) soaks damage before HP.
    if (target.shieldHp > 0 && dmg > 0) {
      const absorbed = Math.min(target.shieldHp, dmg);
      target.shieldHp -= absorbed;
      dmg -= absorbed;
      if (target.shieldHp <= 0) target.shieldHpMax = 0;
    }

    target.hp = Math.max(0, target.hp - dmg);
    target.hitFlash = HIT_FLASH_TICKS;
    target.attackedByUid = source.uid;
    // A hit whose whole damage is still sitting in the carry has nothing to
    // report — "-0" floating off a monster is noise, and it reads as a bug.
    // Nor does a boss that finishes itself off (engine/BossMoves), or a demon that goes out
    // with its king (kits/demons), or burns itself out for a Warlock (kits/calledDemons).
    const goesOut = source === target && !!(target.master || CALLED_DEMONS[target.defId]);
    if (shown > 0 && !goesOut && !target.bossMove?.untouchable) spawnFloatingText(state, target, `-${shown}`, "damage");

    // [seam] kit post-hit reaction on a surviving target — gets the ORIGINAL
    // incoming amount (Slime split reads hp thresholds; the Aegis magic bank needs
    // the pre-mitigation hit). Slime split → kits/slime.ts; Aegis bank → aegisKnight.ts.
    if (kit?.onDamaged && target.hp > 0) {
      kit.onDamaged(target, amount, source, makeKitCtx(target, true));
    }

    // (Ogre Second Wind now lives in its kit — kits/ogre.ts. onDamaged catches a
    // non-lethal hit that crosses 25%; onWouldDie below catches the lethal one.)

    // Phasecloak (legendary): one-shot stealth the first time the wearer drops
    // below half HP. Timed, so it can't stalemate a last-unit-standing check.
    if (
      target.hp > 0 &&
      target.itemMods &&
      !target.stealthTriggerUsed &&
      target.hp < target.maxHp / 2
    ) {
      const cloak = findItemEffect(target, "stealthBelowHalf");
      if (cloak) {
        target.stealthTriggerUsed = true;
        applyEffect(
          target,
          makeEffect("stealth", {
            source: target.uid,
            durationSec: cloak.durationSec,
          })
        );
        spawnFloatingText(state, target, "Phase!", "heal");
      }
    }

    if (target.hp <= 0) {
      // [seam] kit death veto (open contract 3): runs BEFORE the generic
      // death_immune check, matching today's order. If the kit kept the unit
      // alive (Ogre Second Wind / Vanish / Last Stand), the hit is fully handled.
      if (kit?.onWouldDie && kit.onWouldDie(target, source, makeKitCtx(target, true))) {
        return;
      }
      // Last Breath boon (Endless): once per wave, a fatal blow leaves the unit at
      // 1 HP. Consumes the per-wave charge the controller refreshes.
      if (state.teamMods[target.team].lastBreath && target.cheatDeathReady) {
        target.cheatDeathReady = false;
        target.hp = Math.max(1, Math.round(target.maxHp * state.teamMods[target.team].lastBreathAt));
        spawnFloatingText(state, target, "Last Breath!", "heal");
        return;
      }
      // Death-immunity window (e.g. Assassin's Vanish): clamp to 1 HP and survive.
      // (Vanish + Berserker Last Stand now live in their kits' onWouldDie, above.)
      // (Nor does it die if somebody of its own side takes the blow for it.)
      if (hasEffect(target, "death_immune") || takenOn(state, target, source, dmg, makeKitCtx)) {
        target.hp = 1;
      } else {
        transitionTo(target, "dead");
        target.targetUid = null;
        leaveFire(state, target);
        noteKill(state.deeds, source, target, (uid) => state.units.find((u) => u.uid === uid));
        const nth = state.race && countKill(state.race, source, target);
        if (nth) spawnFloatingText(state, source, `${nth}!`, "crit");

        // [seam] kit on-kill reaction on the KILLER (Berserker Bloodthirst now
        // lives in kits/berserker.ts onKill, healing through the funnel).
        const srcKit = getKit(source.defId);
        if (srcKit?.onKill && source !== target && source.state !== "dead") {
          srcKit.onKill(source, target, makeKitCtx(source, true));
        }

        // Team on-kill boons (Endless): Bounty Hunter grows the killer, Bloodfeast
        // heals the whole warband. Identity when both are 0.
        if (source !== target && source.state !== "dead") {
          const km = state.teamMods[source.team];
          if (km.bountyPct > 0) {
            // Percentage of the killer's OWN max HP, so it keeps pace with a deep
            // run, under TWO ceilings. The per-wave one stops a 40-body wave
            // compounding the warband into invulnerability inside a single wave.
            // The run-total one stops the same thing happening slowly across
            // fifty of them — +25% a wave is still an exponential, and unbounded
            // player growth is precisely what the endless curve cannot afford
            // (see the curve preamble in data/endless.ts). Both are needed: the
            // wave counter resets every wave, the run ledger never does.
            const waveRoom = Math.max(
              0,
              Math.round(source.bountyBaseHp * BOUNTY_WAVE_CAP_FRAC) -
                source.bountyWaveGain
            );
            const runRoom = Math.max(
              0,
              Math.round(source.bountyRunBase * BOUNTY_TOTAL_CAP_FRAC) -
                source.bountyRunGain
            );
            const gain = Math.min(
              waveRoom,
              runRoom,
              Math.round(source.maxHp * km.bountyPct)
            );
            if (gain > 0) {
              source.bountyWaveGain += gain;
              source.bountyRunGain += gain;
              source.maxHp += gain;
              source.hp += gain; // grow into the new max
            }
          }
          if (km.killHealPct > 0) {
            for (const ally of state.units) {
              if (ally.team === source.team && ally.state !== "dead") heal(ally, Math.max(1, Math.round(ally.maxHp * km.killHealPct)));
            }
          }
          if (km.killHeal > 0) {
            for (const ally of state.units) {
              if (ally.team === source.team && ally.state !== "dead") {
                heal(ally, km.killHeal);
              }
            }
          }
          // Equipment on-kill: Gravewhisper heals the killer, Quicksilver
          // grants a haste burst. Absent on unequipped units.
          if (source.itemMods) {
            if (source.itemMods.killHeal > 0) {
              heal(source, levelHeal(source.level, source.itemMods.killHeal));
            }
            const hok = findItemEffect(source, "hasteOnKill");
            if (hok) {
              applyEffect(
                source,
                makeEffect("haste", {
                  source: source.uid,
                  durationSec: hok.durationSec,
                  magnitude: hok.magnitude,
                })
              );
            }
          }
        }

        spawnVfx(state, {
          kind: "death",
          pos: { x: target.pos.x, y: target.pos.y },
          life: secToTicks(0.5),
          maxLife: secToTicks(0.5),
          color: getUnitDef(target.defId).color,
        });

        // [seam] kit on-death reaction on the victim (Bloater / Slime burst —
        // may re-enter dealDamage; the makeKitCtx(damageContext) summon queue
        // keeps any spawned clones on the same-tick flush).
        if (kit?.onDeath) kit.onDeath(target, makeKitCtx(target, true));

        // (Bloater Putrid Burst + Slime death-burst now live in their kits'
        // onDeath, fired by the onDeath seam above; both re-enter dealDamage via
        // ctx.dealDamage on the same-tick damage funnel.)

        // [seam] kit death OBSERVERS on every other living unit (Slime Knight
        // Absorb Bones). After the victim's onDeath so corpse bursts resolve
        // first; a unit killed BY that burst re-enters here with any dead
        // observers already skipped. Array order = uid order = deterministic.
        for (const watcher of state.units) {
          if (watcher.state === "dead" || watcher === target) continue;
          const wKit = getKit(watcher.defId);
          if (wKit?.onUnitDeath) {
            wKit.onUnitDeath(watcher, target, source, makeKitCtx(watcher, true));
          }
        }

        // Elemental detonations (legendary Ember/Frostbite/Venom): a victim
        // dying while afflicted by burn/slow/poison erupts if that status's
        // SOURCE wears the matching detonation trinket. Statuses merge per
        // type, so at most one detonation per element fires per corpse. The
        // rider lands before the nova damage, so a nova kill can chain-detonate
        // — bounded (each corpse detonates once) and deterministic.
        for (const eff of target.effects) {
          if (
            eff.type !== "burn" &&
            eff.type !== "slow" &&
            eff.type !== "poison"
          ) {
            continue;
          }
          const wearer = state.units.find((u) => u.uid === eff.source);
          if (!wearer || wearer.state === "dead") continue;
          const det = wearer.itemMods?.effects.find(
            (e): e is Extract<ItemEffect, { kind: "detonateOnDeath" }> =>
              e.kind === "detonateOnDeath" && e.element === eff.type
          );
          if (!det) continue;
          spawnVfx(state, {
            kind: eff.type === "slow" ? "frost" : "burn_burst",
            pos: { x: target.pos.x, y: target.pos.y },
            life: secToTicks(0.45),
            maxLife: secToTicks(0.45),
            color: det.vfxColor,
          });
          for (const foe of state.units) {
            if (
              foe.state === "dead" ||
              foe.team === wearer.team ||
              foe === target
            ) {
              continue;
            }
            if (dist(foe.pos, target.pos) > det.radius) continue;
            if (det.rider) applyItemRider(state, foe, wearer.uid, grownRider(wearer, det.rider));
            if (det.damage > 0) dealDamage(foe, levelHit(wearer.level, det.damage), wearer);
          }
        }
      }
    }

    // Thornmail (Endless): after the hit fully resolves, reflect a fraction of it
    // back at the attacker. One level deep only — the reflected hit lands on an
    // enemy (thornsFrac 0), so it can't re-reflect. Identity when thornsFrac is 0.
    const thorns =
      state.teamMods[target.team].thornsFrac +
      (target.itemMods?.thornsFrac ?? 0); // Squire's Plate stacks with Thornmail
    if (thorns > 0 && source !== target && source.state !== "dead" && shown > 0) {
      const back = Math.round(shown * thorns);
      if (back > 0) dealDamage(source, back, target);
    }

    // Spell Feedback (Runeward legendary): reflect a fraction of a MAGIC hit
    // at the caster. Like thorns, reflections shrink geometrically (round of a
    // fraction), so mutual feedback converges.
    const feedback = target.itemMods
      ? findItemEffect(target, "spellFeedback")
      : undefined;
    if (
      feedback &&
      source !== target &&
      source.state !== "dead" &&
      shown > 0 &&
      getUnitDef(source.defId).school === "magic"
    ) {
      const back = Math.round(shown * feedback.frac);
      if (back > 0) dealDamage(source, back, target);
    }
  }

  return dealDamage;
}

function makeHealer(
  state: SimState,
  makeKitCtx: (subject: Unit, damageContext?: boolean) => KitCtx
) {
  // `tick` marks a heal-over-time tick — presentation only (it tags the floating
  // number so the Renderer can give it a soft glow); the heal itself is identical.
  return function heal(target: Unit, amount: number, tick = false): void {
    if (target.state === "dead" || amount <= 0) return;
    // Under the Eclipse Herald's black moon nothing heals (kits/rares/herald).
    if (state.units.some((u) => u.rare?.moon && u.team !== target.team && u.state !== "dead")) return;
    const kit = getKit(target.defId);
    // [seam] kit incoming-heal modifier (Druid bear form 1.5x). Identity while
    // un-migrated.
    let amt = amount;
    if (kit?.modifyIncomingHeal) {
      amt = kit.modifyIncomingHeal(target, amount, makeKitCtx(target, true));
    }
    const before = target.hp;
    const raw = before + Math.round(amt);
    target.hp = Math.min(target.maxHp, raw);
    // Overheal Ward (Endless): overflow past max HP banks as shield (capped at
    // one max-HP bar). Identity when the boon isn't owned.
    if (state.teamMods[target.team].overheal && raw > target.maxHp) {
      const overflow = raw - target.maxHp;
      target.shieldHp = Math.min(target.maxHp, target.shieldHp + overflow);
      target.shieldHpMax = Math.max(target.shieldHpMax, target.shieldHp);
    }
    const gained = target.hp - before;
    // (Gear and levels can leave somebody with a fraction of a point at the brim.)
    if (gained >= 0.5) spawnFloatingText(state, target, `+${Math.round(gained)}`, "heal", tick);
  };
}

/** Steady Hands: the player has tapped `unit` out of danger. */
function savedByHand(state: SimState, unit: Unit): void {
  for (const u of state.units) {
    if (u.team !== unit.team || u.state === "dead") continue;
    const shield = Math.round(u.maxHp * state.teamMods[u.team].tapShield);
    if (shield <= u.shieldHp) continue;
    u.shieldHp = shield;
    u.shieldHpMax = Math.max(u.shieldHpMax, shield);
  }
}

/** What Endless' boons make of a blow from `source` to `target`; 1 without them. */
function boonsIn(by: TeamMods, source: Unit, on: TeamMods, target: Unit): number {
  let m = 1;
  if (by.shotDmg > 0 && source.range > 80) m *= 1 + by.shotDmg;
  if (by.execute > 0 && target.hp < target.maxHp * EXECUTE_BELOW) m *= 1 + by.execute;
  // (Only a boss and a rare have a `fierce`: engine/BossStrength.)
  if (by.bossDmg > 0 && target.fierce !== undefined) m *= 1 + by.bossDmg;
  if (by.festering > 0 && hasEffect(target, "poison")) m *= 1 + by.festering;
  if (by.shieldFury > 0 && source.shieldHp > 0) m *= 1 + by.shieldFury;
  if (on.bossGuard > 0 && source.fierce !== undefined) m *= 1 - on.bossGuard;
  if (on.lastStand > 0 && target.hp < target.maxHp * LAST_STAND_BELOW) m *= 1 - on.lastStand;
  return m;
}

/** Out-of-combat heal used by the EndlessController between waves. Clamps to
 *  maxHp and shows a heal number. Deliberately bypasses kit `modifyIncomingHeal`
 *  (it's a meta recovery, not a Cleric cast) and only ever runs while the sim is
 *  frozen for an intermission — never inside the tick loop. */
export function metaHeal(state: SimState, unit: Unit, amount: number): void {
  if (unit.state === "dead" || amount <= 0) return;
  const before = unit.hp;
  unit.hp = Math.min(unit.maxHp, unit.hp + Math.round(amount));
  const gained = unit.hp - before;
  if (gained > 0) spawnFloatingText(state, unit, `+${gained}`, "heal");
}

/** Bring a fallen unit back at a fraction of max HP (Endless "Second Chance"
 *  boon). `transitionTo` treats "dead" as terminal, so this restores the state
 *  fields directly and clears the stale target/effect bookkeeping a corpse holds. */
export function reviveUnit(state: SimState, unit: Unit, hpFrac: number): void {
  if (unit.state !== "dead") return;
  unit.state = "idle";
  unit.animState = "idle";
  unit.hp = Math.max(1, Math.round(unit.maxHp * hpFrac));
  unit.effects = [];
  unit.thrown = undefined;
  unit.targetUid = null;
  unit.attackedByUid = null;
  unit.tauntedByUid = null;
  unit.deathFade = 0;
  unit.hitFlash = 0;
  spawnFloatingText(state, unit, "Revived!", "heal");
}

/** `ally` is about to die of `blow`: does one of its own side take it on itself (kits'
 *  onAllyWouldDie)? What that costs comes off its shield first, and never kills it. Part of
 *  the HP funnel: only ever called from dealDamage. */
function takenOn(state: SimState, ally: Unit, killer: Unit, blow: number, ctxOf: (u: Unit, damageContext?: boolean) => KitCtx): boolean {
  for (const u of state.units) {
    if (!u.raised || u === ally || u.team !== ally.team || u.state === "dead") continue;
    const cost = getKit(u.defId)?.onAllyWouldDie?.(u, ally, killer, blow, ctxOf(u, true));
    if (cost == null) continue;
    const soaked = Math.min(u.shieldHp, cost);
    u.shieldHp -= soaked;
    if (u.shieldHp <= 0) u.shieldHpMax = 0;
    u.hp -= Math.max(0, Math.min(cost - soaked, u.hp - 1));
    u.hitFlash = HIT_FLASH_TICKS;
    return true;
  }
  return false;
}

/** Eaten (kits/bloater): off the board without a kill, a burst or a body. */
function devourUnit(unit: Unit): void {
  if (unit.state === "dead") return;
  unit.hp = 0;
  unit.shieldHp = 0;
  unit.eaten = true;
  unit.heldBy = undefined;
  unit.targetUid = null;
  transitionTo(unit, "dead");
}

function spawnFloatingText(
  state: SimState,
  unit: Unit,
  value: string,
  kind: FloatingText["kind"],
  tick = false
): void {
  state.floatingTexts.push({
    id: nextId(state, "ft"),
    pos: { x: unit.pos.x, y: unit.pos.y - unit.radius },
    value,
    kind,
    life: FLOAT_TEXT_TICKS,
    maxLife: FLOAT_TEXT_TICKS,
    uid: unit.uid,
    ...(tick ? { tick: true } : {}),
  });
}

function spawnVfx(state: SimState, v: Omit<Vfx, "id">): void {
  if (state.vfx.length >= MAX_EFFECTS) state.vfx.shift();
  state.vfx.push({ ...v, id: nextId(state, "vfx") });
}

function spawnProjectile(
  state: SimState,
  p: Omit<Projectile, "id" | "alive">
): void {
  if (state.projectiles.length >= MAX_PROJECTILES) return;
  state.projectiles.push({ ...p, id: nextId(state, "proj"), alive: true });
}

// ---------------------------------------------------------------------------
// State machine
// ---------------------------------------------------------------------------

function transitionTo(unit: Unit, next: Unit["state"]): void {
  if (unit.state === "dead") return; // terminal
  unit.state = next;
}

// (Druid -> Bear shapeshift now lives in kits/druid.ts onTick — the pre-gate
// maintenance slot, together with its guard-timer countdown.)

// Orc Charge speed — well above any unit's normal moveSpeed so the rush reads as
// a fast lunge that quickly closes the gap, without being an instant teleport.
const CHARGE_SPEED = 340; // px/sec

// Hunter Scatter Trap tuning. (The lay-cadence, SCATTER_TRAP_CD_SEC, now lives in
// kits/hunter.ts; these two drive the generic trap TRIGGER, still in this file.)
const TRAP_STUN_SEC = 7; // how long a caught unit is held
const TRAP_RADIUS = 26; // how close a foe must step to trigger it

// Advance an in-progress Orc charge by one tick. The orc dashes toward its locked
// target at CHARGE_SPEED and slams on contact (bonus damage + brief stun). This
// owns the unit's movement for the duration (MovementSystem skips charging units)
// so the dash can't be double-applied. Fully deterministic — no randomness.
/** True: it got there, and that was its blow. */
function stepCharge(unit: Unit, ctx: KitCtx): boolean {
  unit.chargeTicks--;

  const target = unit.chargeTargetUid
    ? ctx.unitsByUid.get(unit.chargeTargetUid)
    : null;
  if (!target || target.state === "dead") {
    // Target gone — abandon the charge and resume normal AI next tick.
    unit.chargeTicks = 0;
    unit.chargeTargetUid = null;
    return false;
  }

  // Slightly beyond the two radii: collision resolution parks units exactly at
  // radius-sum apart, so a smaller threshold would never register against a
  // stationary target (the charge would oscillate at the collision boundary).
  const contact = unit.radius + target.radius + 4;
  const d = bodyDist(unit, target);

  if (d <= contact) {
    // [seam] the kit resolves the on-contact effect (Orc slam / Boar taunt); the
    // driver stays defId-free. Field-gated on chargeTicks, like stepArcaneBarrage.
    const struck = getKit(unit.defId)?.onChargeContact?.(unit, target, ctx) === true;
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: target.pos.x, y: target.pos.y },
      life: secToTicks(0.4),
      maxLife: secToTicks(0.4),
      color: getUnitDef(unit.defId).accent,
    });
    unit.chargeTicks = 0;
    unit.chargeTargetUid = null;
    transitionTo(unit, "attacking");
    return struck;
  }

  // Dash one step toward the (possibly moving) target.
  const v = dir(unit.pos, target.pos);
  const step = CHARGE_SPEED * SEC_PER_TICK;
  unit.pos.x = clamp(unit.pos.x + v.x * step, unit.radius, FIELD_WIDTH - unit.radius);
  unit.pos.y = clamp(unit.pos.y + v.y * step, unit.radius, FIELD_HEIGHT - unit.radius);
  unit.facing = v.x >= 0 ? 1 : -1;
  transitionTo(unit, "moving");

  // Safety cap reached without connecting — end the charge gracefully.
  if (unit.chargeTicks <= 0) unit.chargeTargetUid = null;
  return false;
}

// Arcane Mage: Arcane Barrage volley. The kit's fireAbility (kits/arcaneMage.ts)
// arms a 3-shot burst locked onto one target; this streamer fires the missiles one
// at a time in quick succession so they leave in sequence rather than all at once.
// Field-gated on barrageShots (not defId) — like stepCharge, it stays engine
// plumbing while the kit only arms it. Runs every tick while a volley is queued.
const ARCANE_MISSILE_DAMAGE = 12;
const ARCANE_VOLLEY_GAP = 2; // ticks between consecutive missiles (~0.15s)

function stepArcaneBarrage(
  state: SimState,
  unit: Unit,
  byUid: Map<string, Unit>
): void {
  if (unit.barrageTimer > 0) {
    unit.barrageTimer--;
    return;
  }
  const tgt = unit.barrageTargetUid ? byUid.get(unit.barrageTargetUid) : null;
  if (!tgt || tgt.state === "dead") {
    // Locked target gone — abort the rest of the volley.
    unit.barrageShots = 0;
    unit.barrageTargetUid = null;
    return;
  }
  spawnProjectile(state, {
    pos: { x: unit.pos.x, y: unit.pos.y },
    target: { x: tgt.pos.x, y: tgt.pos.y },
    targetUid: tgt.uid,
    speed: 360,
    damage: grownHit(unit, ARCANE_MISSILE_DAMAGE),
    team: unit.team,
    sourceUid: unit.uid,
    ability: "arcane_barrage",
    color: getUnitDef(unit.defId).accent,
    angle: 0,
  });
  unit.barrageShots--;
  unit.barrageTimer = unit.barrageShots > 0 ? ARCANE_VOLLEY_GAP : 0;
}

// Killing Spree (Outlaw ultimate). While spreeTicks is live the Outlaw teleports
// between enemies, striking each — this streamer owns the blink + strike cadence.
// Field-gated on spreeTicks (not defId), exactly like stepArcaneBarrage/stepCharge:
// the kit ARMS it (charge-up in kits/outlaw.ts onTick) and the funnel veto grants
// the immunity; here we just drive the hops. Fully deterministic — the enemy
// rotation is uid-sorted, no RNG.
const SPREE_JUMP_INTERVAL = secToTicks(0.5); // a blink-strike every ~0.5s (~10 over 5s)
const SPREE_JUMP_DAMAGE = 26; // ~260 total across a full spree

function stepKillingSpree(
  state: SimState,
  unit: Unit,
  dealDamage: (target: Unit, amount: number, source: Unit) => void
): void {
  unit.spreeTicks--;

  if (unit.spreeJumpTimer > 0) {
    unit.spreeJumpTimer--;
  } else {
    // Uid-sorted living enemies → a deterministic round-robin the blink walks.
    const enemies = state.units
      .filter((e) => e.team !== unit.team && e.state !== "dead")
      .sort((a, b) => (a.uid < b.uid ? -1 : 1));
    if (enemies.length > 0) {
      const target = enemies[unit.spreeIndex % enemies.length];
      unit.spreeIndex++;

      // Blink in just short of the target along the line of approach (as the
      // Trickster's Shadow Step lands), then strike.
      let toward = dir(unit.pos, target.pos);
      if (toward.x === 0 && toward.y === 0) {
        toward = { x: 0, y: unit.team === "player" ? -1 : 1 };
      }
      const standoff = along(unit, target, toward, unit.radius + target.radius - 4);
      unit.pos.x = clamp(
        target.pos.x - toward.x * standoff,
        unit.radius,
        FIELD_WIDTH - unit.radius
      );
      unit.pos.y = clamp(
        target.pos.y - toward.y * standoff,
        unit.radius,
        FIELD_HEIGHT - unit.radius
      );
      unit.facing = target.pos.x >= unit.pos.x ? 1 : -1;

      dealDamage(target, grownHit(unit, SPREE_JUMP_DAMAGE), unit);
      spawnVfx(state, {
        kind: "slam",
        pos: { x: target.pos.x, y: target.pos.y },
        life: secToTicks(0.35),
        maxLife: secToTicks(0.35),
        color: getUnitDef(unit.defId).accent,
        look: "spree", // sound only: engine/SpreeFx shows it
      });
      unit.spreeJumpTimer = SPREE_JUMP_INTERVAL;
    }
  }

  // Reads as an active strike; MovementSystem declines to move a spreeing unit.
  transitionTo(unit, "attacking");
}

// (Arcane Mage Blink now lives in kits/arcaneMage.ts onReactTick — the pre-idle
// reactive teleport away from a closing melee threat, on its own blinkCooldown.)

// (Trickster Shadow Step + its tuning now live in kits/trickster.ts — onReactTick
// blinks to a nearby casting enemy and kicks/interrupts it, in the pre-idle
// reactive act slot.)

// (Necromancer casting — the dual Curse/Terrify cast bar — now lives in
// kits/necromancer.ts onActTick, which returns true so the engine bypasses its
// standard cast-handling chain. Raise Dead moved to that kit's onTick.)

/** A tick more off all it waits for. */
function hurry(unit: Unit): void {
  if (unit.abilityCooldown > 0) unit.abilityCooldown--;
  if (unit.blinkCooldown > 0) unit.blinkCooldown--;
  if (unit.shadowCooldown > 0) unit.shadowCooldown--;
  if (unit.curseCooldown > 0) unit.curseCooldown--;
  if (unit.rejuvCooldown > 0) unit.rejuvCooldown--;
  if (unit.renewCooldown > 0) unit.renewCooldown--;
  if (unit.sanctuaryCooldown > 0) unit.sanctuaryCooldown--;
  if (unit.castTicks > 1 && !unit.bossMove) unit.castTicks--;
}

// Create queued summons into the live unit list. A unit has three places of its own for whoever it
// calls (engine/Called). A horde's monsters share what room their side has, so that a caller or a
// splitting slime can't flood the board past the perf ceiling: three over its concurrent cap. Called after the AI loop AND again
// after projectiles, so a unit finished off by a ranged blow still lands its onDeath
// summons (the Slime Knight's blobs) before the win/loss check runs.
const OWN_UNITS = new Set(DECKABLE_UNIT_IDS);
const BOSS_PARTS = new Set(["sewn_limb", "root_cage", "sapling", "rune_plate", "dusk_warden", "choir_singer"]);
function flushSpawns(
  state: SimState,
  byUid: Map<string, Unit>,
  spawns: SimState["damageSpawns"]
): void {
  for (const spawn of spawns) {
    const isClone = spawn.defId === "slime_clone" || spawn.defId === "bloatling";
    const cap = state.activeCaps[spawn.team] + (isClone ? 5 : 3);
    const { most } = state.activeCaps;
    const crowded = most !== undefined && spawn.team === "enemy" && state.arrivals.length + state.units.filter((u) => u.team === "enemy" && u.state !== "dead").length >= most;
    const teamCount = state.units.filter((u) => u.team === spawn.team && u.state !== "dead").length;
    // A warband's unit, ours or the arena's other one.
    const own = spawn.from !== undefined && (spawn.team === "player" || OWN_UNITS.has(byUid.get(spawn.from)?.defId ?? ""));
    const full = own ? calledBy(spawn.from!, state.units) >= CALLED_MAX : teamCount >= cap || crowded;
    // (Who comes back is not called: the Slime Knight. A boss that falls to pieces falls to all of
    // them, and what one grows it grows.)
    if (full && !spawn.sure && !OWN_UNITS.has(spawn.defId) && !BOSS_PARTS.has(spawn.defId)) continue;
    // Summons inherit their creator's level (spawn.level) — a leveled
    // summoner's skeletons/turrets/blobs must not under-scale the rest of
    // the warband. Level bakes into hp/maxHp BEFORE init runs, so inits that
    // derive from maxHp (Slime Knight rebirth) scale correctly. Carried
    // equipment (spawn.items) activates inside createUnit ONLY when the
    // spawn's defId owns it (Slime Knight rebirth keeps its gear).
    const summoned = createUnit(
      spawn.defId,
      spawn.team,
      spawn.pos,
      spawn.level ?? 1,
      spawn.items
    );
    // Summoner's Sigil + the commander's Empowered Bindings: additive summon
    // stat bonus, applied before `init` (like the level bake) so maxHp-derived
    // inits scale. A self-respawn that reactivated its own gear is not a
    // "summon" — skip it (both sources).
    const summonPct = summoned.itemMods
      ? 0
      : (spawn.sigilPct ?? 0) + state.teamMods[spawn.team].summonStatPct;
    if (summonPct > 0) {
      summoned.hp = Math.round(summoned.hp * (1 + summonPct));
      summoned.maxHp = summoned.hp;
      summoned.damage = Math.round(summoned.damage * (1 + summonPct));
    }
    if (own) summoned.hp = summoned.maxHp = Math.max(1, Math.round(summoned.maxHp * calledLife(spawn.defId)));
    if (spawn.from) joins(summoned, byUid.get(spawn.from));
    spawn.init?.(summoned); // stamp deterministic starting state (blob anchor / rebirth HP)
    // Who made it — read only by the Renderer's summon entrances (SummonFx).
    if (spawn.from) summoned.spawnedBy = spawn.from;
    state.units.push(summoned);
    byUid.set(summoned.uid, summoned);
    getKit(summoned.defId)?.onSpawn?.(summoned); // [seam] spawn hook (both spawn paths)
  }
}

// ---------------------------------------------------------------------------
// Main tick
// ---------------------------------------------------------------------------

export function stepSimulation(state: SimState): void {
  if (state.phase !== "battle") return;
  // The Chained Giant has asked something: until he has his answer nothing moves.
  if (dealOpen(state.units)) return;
  state.tick++;
  state.clockTicks = Math.max(0, state.clockTicks - 1);

  const living = state.units.filter((u) => u.state !== "dead");
  const byUid = new Map(state.units.map((u) => [u.uid, u]));

  // Units summoned this tick are queued here and flushed after the AI loop, so we
  // never mutate the array we're iterating. Hoisted above the funnel so the kit
  // context builder can route a kit's ability-driven summons into this queue.
  const pendingSpawns: SimState["damageSpawns"] = [];

  // The single HP funnel, forward-declared so makeKitCtx (which a kit hook fired
  // from *inside* dealDamage/heal captures) can reference them. Both are assigned
  // immediately below, before any tick logic — and thus any hook — runs.
  let dealDamage!: (target: Unit, amount: number, source: Unit, sure?: boolean) => void;
  let heal!: (target: Unit, amount: number, tick?: boolean) => void;

  // Build the context a kit hook receives. `damageContext` routes a kit's summons
  // to the same-tick damageSpawns queue (on-damage / on-death hooks re-enter the
  // funnel); otherwise they join pendingSpawns like ability-driven summons. Only
  // ever invoked from a guarded call site, so it costs nothing while no unit is
  // migrated (the registry is empty).
  let eating = false;
  const callFor =
    (caller: Unit): KitCtx["callIn"] =>
    (defId, who, ticks, init, at) => {
      const u = createUnit(defId, caller.team, { x: 0, y: 0 }, caller.level);
      joins(u, caller);
      init(u);
      callIn(state, u, who, ticks, at);
    };
  /** Healing at somebody's hands: it is remembered whose (engine/Deeds). */
  const healBy = (by: Unit) => (target: Unit, amount: number): void => {
    const before = target.hp;
    heal(target, amount);
    noteHeal(state.deeds, by, target, before);
  };
  // What a kit does to somebody, as against a plain blow.
  const byKit: typeof dealDamage = (target, amount, source, sure) => dealDamage(target, dearer(target, amount, source), source, sure);
  const makeKitCtx = (subject: Unit, damageContext = false): KitCtx => {
    const liveNow = state.units.filter((u) => u.state !== "dead");
    return {
      unit: subject,
      tick: state.tick,
      rng: state.rng,
      unitsByUid: byUid,
      enemies: liveNow.filter((e) => e.team !== subject.team),
      allies: liveNow.filter(
        (a) => a.team === subject.team && a.uid !== subject.uid
      ),
      dealDamage: byKit,
      heal: healBy(subject),
      did: (deed, n) => note(state.deeds, subject, deed, n),
      spawnProjectile: (p) => spawnProjectile(state, p),
      spawnVfx: (v) => spawnVfx(state, v),
      spawnUnit: (defId, team, pos, init, sure) =>
        (damageContext ? state.damageSpawns : pendingSpawns).push({
          defId,
          team,
          pos,
          level: subject.level, // summons inherit their creator's level
          items: subject.latentItems, // carried gear (inert unless owner-defId)
          sigilPct: (subject.itemMods?.summonStatPct ?? 0) + calledPct(subject, defId),
          from: subject.uid,
          init,
          sure,
        }),
      callIn: callFor(subject),
      lightFire: (at) => lightFire(state, at, subject.uid, subject.team),
      spawnTrap: (t) => state.traps.push(t),
      spawnFloatingText: (u, v, k) => spawnFloatingText(state, u, v, k),
      revive: (u, frac) => reviveUnit(state, u, frac),
      devour: devourUnit,
      dot: eating,
    };
  };

  heal = makeHealer(state, makeKitCtx);
  dealDamage = makeDamageDealer(state, makeKitCtx, heal, () => eating);

  // 0. The commander's castable (one charge per battle). Queued by
  // MatchController.castCommanderSpell, consumed HERE — the top of the tick —
  // so the tap's wall-clock arrival within a frame can never shift the sim,
  // and Arcane Storm's damage rides the one HP funnel like everything else.
  if (state.commanderSurgeTicks > 0) state.commanderSurgeTicks--;
  if (state.pendingCommanderSpell) {
    const spell = state.pendingCommanderSpell;
    state.pendingCommanderSpell = null;
    const players = living.filter((u) => u.team === "player");
    if (spell === "rally") {
      state.commanderSurgeTicks = secToTicks(RALLY_SEC);
      for (const u of players) {
        applyEffect(
          u,
          makeEffect("haste", {
            source: u.uid,
            durationSec: RALLY_SEC,
            magnitude: RALLY_HASTE_MAG,
          })
        );
        spawnFloatingText(state, u, "Rally!", "crit");
      }
    } else if (spell === "bulwark") {
      for (const u of players) {
        u.shieldHp += Math.round(u.maxHp * BULWARK_SHIELD_FRAC);
        u.shieldHpMax = Math.max(u.shieldHpMax, u.shieldHp);
        spawnFloatingText(state, u, "Bulwark", "heal");
      }
    } else if (players.length > 0) {
      // Arcane Storm: the same damage to every living enemy (it grows with the
      // highest level there is on your side), attributed to the
      // lowest-uid living player unit (the funnel needs a source; deterministic
      // by the uid ordering rule). No source left standing = a dead cast.
      const source = [...players].sort((a, b) =>
        a.uid < b.uid ? -1 : 1
      )[0];
      const storm = levelHit(Math.max(...players.map((u) => u.level)), ARCANE_STORM_DAMAGE);
      for (const e of living.filter((u) => u.team === "enemy")) {
        if (e.state === "dead") continue;
        spawnVfx(state, {
          kind: "frost",
          pos: { x: e.pos.x, y: e.pos.y - 4 },
          life: secToTicks(0.4),
          maxLife: secToTicks(0.4),
          color: "#c9a6ff", // arcane violet crackle
        });
        dealDamage(e, storm, source);
      }
    }
  }

  // And the player's taps on whoever is held, or stands in the wrong place.
  if (state.pendingTaps.length > 0) takeTaps(state.pendingTaps.splice(0), state.units, byUid, makeKitCtx, tapsToFree(state), (u) => savedByHand(state, u));

  // 1. Status effect timers + DoT / HoT.
  const { dots, hots } = tickEffects(living);
  eating = true;
  for (const { unit, damage } of dots) {
    const src = unit.effects.find((e) => e.type === "burn" || e.type === "poison");
    const source = src ? byUid.get(src.source) ?? unit : unit;
    dealDamage(unit, damage, source);
  }
  eating = false;
  for (const { unit, amount } of hots) heal(unit, amount, true);
  stepFires(state, byUid, dealDamage);

  // Recompute living after DoT (some may have died).
  const alive = state.units.filter((u) => u.state !== "dead");

  // Clear stale "attackedBy" if aggressor died.
  for (const u of alive) {
    if (u.attackedByUid) {
      const agg = byUid.get(u.attackedByUid);
      if (!agg || agg.state === "dead") u.attackedByUid = null;
    }
    // Clear taunt link once the taunt status has expired or the taunter died.
    if (u.tauntedByUid) {
      const taunter = byUid.get(u.tauntedByUid);
      const stillTaunted = u.effects.some((e) => e.type === "taunt");
      if (!stillTaunted || !taunter || taunter.state === "dead") {
        u.tauntedByUid = null;
      }
    }
  }

  // One basic attack, and the wait until the next.
  const strike = (unit: Unit, target: Unit, ctx: KitCtx): void => {
    performBasicAttack(state, unit, target, byUid, dealDamage, heal, ctx);
    untilNext(unit);
  };
  const untilNext = (unit: Unit): void => {
    // Berserker's Rhythm (Endless): the live rhythm bonus shrinks the delay on
    // top of the flat attack-speed mod. Identity when rhythmBonus is 0.
    const tm = state.teamMods[unit.team];
    // Equipment attack speed: the flat item multiplier (Windlash /
    // Quicksilver) plus Tempo stacks built in performBasicAttack.
    let itemDelay = unit.itemMods?.atkDelayMult ?? 1;
    const tempo = unit.itemMods ? findItemEffect(unit, "tempo") : undefined;
    if (tempo && unit.tempoStacks) {
      itemDelay /= 1 + tempo.perStack * unit.tempoStacks;
    }
    const delay =
      (unit.attackSpeed *
        attackDelayMultiplier(unit) *
        tm.atkDelayMult *
        itemDelay) /
      (1 + tm.rhythmBonus);
    unit.attackCooldown = unit.swingEvery = secToTicks(delay);
  };

  // The quiet first seconds, for whoever keeps them.
  const opening = (unit: Unit): boolean =>
    state.castGraceTicks > 0 &&
    !state.teamMods[unit.team].abilitiesStartReady &&
    !(unit.itemMods && findItemEffect(unit, "abilityStartsReady"));

  // The floor that is about to be hit, as it lies at the start of this tick.
  const marks = state.fires.length > 0 ? [...marksOf(state.units), ...fireMarks(state)] : marksOf(state.units);

  // 2 & 3 & 4. Per-unit AI / state machine. (pendingSpawns is declared above the
  // funnel so the kit context builder can queue ability-driven summons into it.)
  for (const unit of alive) {
    // Cooldowns always tick down.
    if (unit.attackCooldown > 0) unit.attackCooldown--;
    if (unit.abilityCooldown > 0) unit.abilityCooldown--;
    if (unit.blinkCooldown > 0) unit.blinkCooldown--;
    if (unit.shadowCooldown > 0) unit.shadowCooldown--;
    if (unit.curseCooldown > 0) unit.curseCooldown--;
    if (unit.rejuvCooldown > 0) unit.rejuvCooldown--;
    if (unit.renewCooldown > 0) unit.renewCooldown--;
    if (unit.sanctuaryCooldown > 0) unit.sanctuaryCooldown--;
    if (unit.raised) for (const q of STEPS) if (unit.raised.waits[q]) unit.raised.waits[q]!--;
    // In a Time Warp every third tick counts twice, for what it casts and for what it waits for.
    if (state.tick % 3 === 0 && unit.effects.some((e) => e.type === "time_warp")) hurry(unit);

    // Equipment upkeep (Heartwood regen, Runeward barrier) — pre-gate like kit
    // onTick, so it runs even while stunned. No-op for unequipped units.
    if (unit.itemMods) stepItemUpkeep(state, unit, heal);

    // (Bear Form's guard-timer countdown now lives in kits/druid.ts onTick — the
    // pre-gate maintenance slot, decremented before the transform check.)

    // (Trickster re-cloak countdown now lives in kits/trickster.ts onTick — the
    // pre-gate maintenance slot.)

    // [seam] kit pre-gate maintenance slot — runs every tick, even while stunned
    // (periodic passives, per-tick stat recompute, threshold transforms). This is
    // where Field Repairs / Raise Dead / boar+trap / bloodrage / momentum / bear
    // transform migrate. Placement is behavior-defining once units move here, so
    // each migration re-verifies digest().
    {
      const kit = getKit(unit.defId);
      if (state.twists.length > 0) stepTwists(state, unit, byUid, () => makeKitCtx(unit));
      if (unit.marks) stepMarks(unit);
      if (kit?.onTick) kit.onTick(unit, makeKitCtx(unit));
    }

    // [driver] A boss's big move owns its whole turn (engine/BossMoves); a stun
    // while it winds up stops it. Whoever it has hold of has no turn at all, nor
    // whoever it has blown off its feet.
    if (unit.bossMove && stepBossMove(unit, makeKitCtx(unit))) continue;
    // What the Elder Treant has grown only stands there.
    if (unit.growth) continue;
    if (unit.knows && !marks.some((m) => unit.knows!.includes(itself(m)))) unit.knows = undefined;
    if (unit.tiedTo && !stillTied(unit, byUid)) unit.tiedTo = undefined;
    const held = !unit.thrown && stillHeld(unit, byUid);
    if (unit.struggle && !gripOn(unit, byUid) && !openRift(unit)) unit.struggle = undefined;
    if (unit.thrown || held) {
      // (One who leaps clear of his own will is not stunned.)
      transitionTo(unit, unit.thrown?.leap ? "moving" : "stunned");
      if (unit.thrown) stepThrown(unit);
      continue;
    }

    // [driver] Killing Spree — while a spree is live the Outlaw owns its whole
    // turn: it teleports between enemies (stepKillingSpree) and is immune to all
    // damage (the funnel veto) and to crowd control. Placed BEFORE the stun / fear
    // / polymorph gates below so nothing can interrupt the rampage. Field-gated on
    // spreeTicks, not defId — the same engine-driver pattern as stepCharge.
    if (unit.spreeTicks > 0) {
      stepKillingSpree(state, unit, dealDamage);
      continue;
    }

    // [seam] A turn nothing can keep it from (Bladestorm: kits/warrior; a brute that climbs out: kits/warlock).
    {
      const clear = (): boolean => {
        const mark = marks.length > 0 ? threatTo(unit, marks) : null;
        if (mark) runClear(unit, mark, marks, state.units);
        return !!mark;
      };
      if (getKit(unit.defId)?.ownTurn?.(unit, makeKitCtx(unit), clear, (at) => !stepsInto(unit, marks, unit.pos, at))) {
        transitionTo(unit, unit.runTo ? "moving" : "idle");
        continue;
      }
    }

    // (Engineer Field Repairs now lives in kits/engineer.ts onTick — the pre-gate
    // maintenance slot, on the same 2s cadence, healing itself + nearby turrets.)

    // (Necromancer Raise Dead now lives in kits/necromancer.ts onTick — the
    // pre-gate maintenance slot, synced to the global tick.)

    // (Hunter Boar Companion + Scatter Trap laying now live in kits/hunter.ts
    // onTick — the pre-gate maintenance slot. The generic trap TRIGGER stays
    // below in the movement step; the boar's guard-charge stays gated by defId
    // pending the shared charge-system refactor.)

    // A spell cast in progress (the cast bar) is interrupted by a stun or fear —
    // the spell fizzles. Runs before the stun check so the stun can cancel it;
    // the cast's tick-down + release happens after targeting (see below).
    if (
      unit.castTicks > 0 &&
      (isStunned(unit) || isFeared(unit) || isPolymorphed(unit))
    ) {
      unit.castTicks = 0;
      unit.castTicksMax = 0;
      unit.castTargetUid = null;
      spawnVfx(state, {
        kind: "frost",
        pos: { x: unit.pos.x, y: unit.pos.y - 4 },
        life: secToTicks(0.3),
        maxLife: secToTicks(0.3),
        color: "#fde047",
      });
    }

    // (Druid Bear Form shapeshift now lives in kits/druid.ts onTick — the
    // pre-gate maintenance slot.)

    // (Berserker Bloodrage now lives in kits/berserker.ts onTick — the pre-gate
    // maintenance slot, recomputed each tick from base stats.)

    // (Mystic Archer Momentum recompute now lives in kits/mysticArcher.ts onTick
    // — the pre-gate maintenance slot, recomputed each tick from base stats.)

    // Stun overrides everything.
    if (isStunned(unit)) {
      if (unit.state !== "dead") transitionTo(unit, "stunned");
      continue;
    }
    // Polymorph: a harmless sheep — can't move, attack, or cast (stands frozen).
    if (isPolymorphed(unit)) {
      if (unit.state !== "dead") transitionTo(unit, "stunned");
      continue;
    }
    if (unit.state === "stunned") transitionTo(unit, "idle");

    // Fear: the unit can't attack or cast — it flees. Movement handles the
    // actual retreat; here we just force it into the moving state and skip the
    // combat logic so it never attacks while afraid.
    if (isFeared(unit)) {
      transitionTo(unit, "moving");
      continue;
    }

    // Stream out any queued Arcane Barrage missiles (one at a time), armed by the
    // Arcane Mage kit's fireAbility. Field-gated on barrageShots, so it stays engine
    // plumbing. Non-blocking — the mage still moves/attacks normally during the volley.
    if (unit.barrageShots > 0) stepArcaneBarrage(state, unit, byUid);

    // (Boar guard-charge arming now lives in kits/boar.ts onTick — guarded to match
    // its old post-gate spot, it locks a rush at the Hunter's attacker before the
    // charge-step below fires it the same tick.)

    // Orc Charge (and Boar guard-charge): while a rush is in progress it owns
    // movement until contact. The dash driver is field-gated on chargeTicks (not
    // defId); the kit arms it (Orc fireAbility / Boar onTick) and defines the
    // contact effect (onChargeContact).
    if (unit.chargeTicks > 0) {
      if (stepCharge(unit, makeKitCtx(unit))) untilNext(unit);
      continue;
    }

    // Whoever has a post goes there first, and holds it.
    if (unit.post && dist(unit.pos, unit.post) > 8) {
      transitionTo(unit, "moving");
      continue;
    }

    // Whispered to: it goes for its own, and does nothing else (engine/Turned).
    if (unit.turned) {
      const foe = stepTurned(unit, alive, byUid);
      if (foe) {
        if (strikeDist(unit, foe) > unit.range + unit.radius) transitionTo(unit, "moving");
        else {
          transitionTo(unit, "attacking");
          unit.facing = foe.pos.x >= unit.pos.x ? 1 : -1;
          if (unit.attackCooldown <= 0) strike(unit, foe, { ...makeKitCtx(unit), enemies: itsOwn(unit, alive), allies: [] });
        }
        continue;
      }
    }

    const enemies = alive.filter((e) => e.team !== unit.team);
    updateTarget(unit, byUid, enemies);

    // [seam] The move a promotion to Epic brought (data/promotions), if it is time for it.
    const kitOf = getKit(unit.defId);
    const madeEpicMove = (): boolean => {
      if (!kitOf?.epicMove || !unit.raised || !raisedTo(unit, "epic") || unit.raised.waits.epic) return false;
      if ((unit.castTicks > 0 && !kitOf.epicAtOnce) || isSilenced(unit) || opening(unit)) return false;
      if (!kitOf.epicMove(unit, makeKitCtx(unit), (at) => !stepsInto(unit, marks, unit.pos, at))) return false;
      unit.raised.waits.epic = Math.round(
        abilityCooldownTicks(PROMOTIONS[unit.defId].epic!.move) *
          rankWait(unit) *
          (unit.itemMods?.cooldownMult ?? 1) *
          state.teamMods[unit.team].abilityCooldownMult
      );
      return true;
    };
    if (kitOf?.epicAtOnce) madeEpicMove();

    // Standing where a big move is about to land: get out of there. The ranged
    // go on shooting as they walk; a cast already begun is finished first.
    const danger = marks.length > 0 && unit.castTicks <= 0 ? threatTo(unit, marks) : null;
    if (danger) {
      runClear(unit, danger, marks, state.units);
      const foe = unit.targetUid ? byUid.get(unit.targetUid) : undefined;
      if (unit.range > 80 && foe && foe.state !== "dead" && dist(unit.pos, foe.pos) <= unit.range + unit.radius) {
        transitionTo(unit, "attacking");
        unit.facing = foe.pos.x >= unit.pos.x ? 1 : -1;
        if (unit.attackCooldown <= 0) strike(unit, foe, makeKitCtx(unit));
      } else {
        transitionTo(unit, "moving");
      }
      continue;
    }
    if (unit.runTo) unit.runTo = undefined;

    // [seam] pre-idle reactive act slot — runs after targeting but BEFORE the
    // target-dead idle-out below, so a kit reacts even when its committed target
    // just died (Trickster Shadow Step interrupts any nearby caster; Arcane Mage
    // Blinks away from a closing melee threat, on its own blinkCooldown). The
    // post-idle act slot (onActTick: Rejuvenation / Necromancer cast) is after the
    // idle-out, where an instant act needs a live target.
    {
      if (kitOf?.onReactTick) kitOf.onReactTick(unit, makeKitCtx(unit));

      // (An Epic move may send it off after somebody else altogether.)
      if (!kitOf?.epicAtOnce && madeEpicMove()) {
        transitionTo(unit, "moving");
        continue;
      }
    }

    // (Trickster Shadow Step + Arcane Mage Blink now fire from the pre-idle
    // onReactTick seam above — kits/trickster.ts, kits/arcaneMage.ts.)

    const target = unit.targetUid ? byUid.get(unit.targetUid) : null;

    // A casting unit keeps going even if its target died — the spell still fires
    // on completion (re-acquiring the nearest enemy as the origin).
    if ((!target || target.state === "dead") && unit.castTicks <= 0) {
      transitionTo(unit, "idle");
      continue;
    }

    const allies = alive.filter(
      (a) => a.team === unit.team && a.uid !== unit.uid
    );

    const abilityCtx: AbilityContext = {
      unit,
      tick: state.tick,
      rng: state.rng,
      unitsByUid: byUid,
      enemies,
      allies,
      dealDamage: byKit,
      heal: healBy(unit),
      did: (deed, n) => note(state.deeds, unit, deed, n),
      spawnProjectile: (p) => spawnProjectile(state, p),
      spawnVfx: (v) => spawnVfx(state, v),
      spawnUnit: (defId, team, pos, init, sure) =>
        pendingSpawns.push({
          defId,
          team,
          pos,
          level: unit.level, // summons inherit their creator's level
          items: unit.latentItems, // carried gear (inert unless owner-defId)
          sigilPct: (unit.itemMods?.summonStatPct ?? 0) + calledPct(unit, defId),
          from: unit.uid,
          init,
          sure,
        }),
      callIn: callFor(unit),
      spawnTrap: (t) => state.traps.push(t),
      spawnFloatingText: (u, v, k) => spawnFloatingText(state, u, v, k),
      revive: (u, frac) => reviveUnit(state, u, frac),
      devour: devourUnit,
    };
    const abilityKit = getKit(unit.defId);

    // [seam] kit post-idle act slot — reached only with a LIVE target (the idle-out
    // above already fired for a dead/absent target) or mid-cast, and always
    // un-stunned/un-feared. Druid Rejuvenation runs here (instant → returns void).
    // A kit that OWNS its whole cast pipeline (the Necromancer's dual Curse/Terrify
    // on one bar) returns true, so the standard cast-handling chain below is
    // bypassed. Passes the loop's abilityCtx so allies/enemies match the funnel
    // exactly (makeKitCtx would rebuild a fresher snapshot).
    // [opening grace] For the first OPENING_CAST_GRACE_SEC of battle, hold every
    // active ability cast so the opening reads clearly — units still move and
    // basic-attack, they just don't cast. This gates the kit-owned cast pipeline
    // (Necromancer) here and the begin-cast/instant-fire paths below; passive and
    // reactive kit hooks (shields, on-hit riders, Second Wind) are unaffected.
    // Chrono Amulet legendary ("ability starts the battle ready"): the wearer
    // ignores the opening cast grace — its first cast comes before anyone's.
    // The commander's Chronomancer keystone is the team-wide twin.
    const inOpeningGrace = opening(unit);
    const ownsCast = inOpeningGrace
      ? undefined
      : abilityKit?.onActTick?.(unit, abilityCtx);

    // Cast handling. An in-flight cast (the cast bar) ticks down and fires its
    // spell on completion, locking the mage meanwhile. Otherwise, begin a
    // cast-time ability (the mages) or fire an instant one (taunt, mend, charge,
    // kiting leap, summon, …) — kiting leap can interrupt the approach.
    if (ownsCast) {
      // The kit ran its own cast pipeline (Necromancer). If it's mid-cast the unit
      // is locked for the tick; otherwise fall through to attack — either way the
      // standard cast-handling chain below is skipped.
      if (unit.castTicks > 0) continue;
    } else if (unit.castTicks > 0) {
      unit.castTicks--;
      if (unit.castTicks <= 0) {
        // The kit fires the completed cast's effect (every cast unit has one).
        abilityKit?.fireAbility?.(abilityCtx); // the spell goes off
        unit.castTicksMax = 0;
        unit.castTargetUid = null;
      } else {
        transitionTo(unit, "casting"); // locked in place, committed
        continue;
      }
    } else if (!inOpeningGrace && unit.abilityCooldown <= 0) {
      // Commander Swift Incantation: team-wide shorter wind-ups (×1 default).
      // Floors at 1 tick so a cast-time ability can never collapse into an
      // instant (castTime > 0 is the "has a cast bar" discriminator below).
      const baseCastTime = abilityCastTimeTicks(unit.ability);
      const castTime =
        baseCastTime > 0
          ? Math.max(
              1,
              Math.round(
                baseCastTime * state.teamMods[unit.team].castTimeMult
              )
            )
          : 0;
      if (castTime > 0) {
        // Begin a cast. A stun/silence blocks the start, and some casts (Mend)
        // only begin when they have a reason to — so the Cleric doesn't freeze
        // mid-field winding up a heal with no wounded ally to land it on.
        // A kit may gate its begin-cast (Cleric Mend / Mage Polymorph won't wind
        // up with no valid target); every other cast always wants to (there's an
        // enemy to hit).
        const wants = abilityKit?.wantsToCast
          ? abilityKit.wantsToCast(abilityCtx)
          : true;
        if (!isStunned(unit) && !isSilenced(unit) && wants) {
          unit.castTicks = castTime;
          unit.castTicksMax = castTime;
          unit.castTargetUid = target ? target.uid : null;
          // Chrono Amulet item + commander Keen Focus cooldown reductions
          // (both ×1 by default; they stack multiplicatively).
          unit.abilityCooldown = Math.round(
            abilityCooldownTicks(unit.ability) *
              rankWait(unit) *
              (unit.itemMods?.cooldownMult ?? 1) *
              state.teamMods[unit.team].abilityCooldownMult
          );
          transitionTo(unit, "casting");
          continue;
        }
      } else {
        // Instant cast: the kit fires the effect (has-an-active-cast <=>
        // fireAbility defined), gated on stun/silence. A unit with no active-cast
        // kit does nothing here — its passive/reactive mechanics run elsewhere.
        const fired =
          abilityKit?.fireAbility != null &&
          !isStunned(unit) &&
          !isSilenced(unit) &&
          abilityKit.fireAbility(abilityCtx);
        if (fired) {
          // Chrono Amulet item + commander Keen Focus cooldown reductions
          // (both ×1 by default; they stack multiplicatively).
          unit.abilityCooldown = Math.round(
            abilityCooldownTicks(unit.ability) *
              rankWait(unit) *
              (unit.itemMods?.cooldownMult ?? 1) *
              state.teamMods[unit.team].abilityCooldownMult
          );
          // It has begun a big move: no blow on top of that.
          if (unit.bossMove) {
            transitionTo(unit, "casting");
            continue;
          }
        }
      }
    }

    // A unit that just finished a cast may have lost its target (it died during
    // the cast). With nothing to attack, idle out the rest of the tick.
    if (!target || target.state === "dead") {
      transitionTo(unit, "idle");
      continue;
    }

    const reach = unit.range + unit.radius;
    const d = strikeDist(unit, target);

    // It waits at the edge of a marked patch rather than walk into it.
    const v = dir(unit.pos, target.pos);
    const ahead = { x: unit.pos.x + v.x * 8, y: unit.pos.y + v.y * 8 };
    const barred = marks.length > 0 && stepsInto(unit, marks, unit.pos, ahead) && !wayRound(unit, marks, unit.pos, ahead, target.pos);
    if (d > reach) {
      transitionTo(unit, barred || unit.post || atTheRing(target, unit) ? "idle" : "moving");
    } else if (unit.attackCooldown > 0 && !barred && !unit.post && follows(unit, target, state.units, d, reach)) {
      transitionTo(unit, "moving");
    } else {
      // In range: attack if off cooldown.
      transitionTo(unit, "attacking");
      unit.facing = target.pos.x >= unit.pos.x ? 1 : -1;
      if (unit.attackCooldown <= 0 && !walledOff(target, unit)) strike(unit, target, abilityCtx);
    }
  }

  // Flush summons created this tick into the live unit list (ability-driven +
  // same-tick death/damage spawns), respecting the per-team cap. See flushSpawns.
  flushSpawns(state, byUid, [...pendingSpawns, ...state.damageSpawns]);
  state.damageSpawns = [];

  // 5a. Movement + collisions.
  stepMovement({
    units: state.units,
    unitsByUid: byUid,
    teamMods: state.teamMods,
    marks,
    posts: state.posts,
  });

  // 5a-ii. Scatter Traps: an enemy of the trap's owner that has stepped onto it is
  // caught (stunned) and the trap is spent. Checked after movement so it fires the
  // moment a foe walks in.
  if (state.traps.length > 0) {
    for (let i = state.traps.length - 1; i >= 0; i--) {
      const trap = state.traps[i];
      for (const u of state.units) {
        if (u.state === "dead" || u.team === trap.team) continue;
        // A snare trap cannot hold a boss: it stays set for whoever it can.
        if (!trap.rider && isWarded(u, "stun")) continue;
        if (dist(u.pos, trap) <= TRAP_RADIUS) {
          if (trap.rider) {
            // A boss hazard (burn/poison vent) — funnel through the shared item
            // rider path so the status + tinted impact vfx match everything else.
            applyItemRider(state, u, trap.sourceUid ?? "trap", trap.rider);
          } else {
            applyEffect(
              u,
              makeEffect("stun", { source: "trap", durationSec: TRAP_STUN_SEC })
            );
            spawnVfx(state, {
              kind: "slam",
              pos: { x: trap.x, y: trap.y },
              life: secToTicks(0.4),
              maxLife: secToTicks(0.4),
              color: "#9ca3af",
            });
          }
          state.traps.splice(i, 1);
          break; // trap consumed
        }
      }
    }
  }

  // 5b. Projectiles.
  stepProjectiles(state, byUid, dealDamage, heal, makeKitCtx);

  // 5b-ii. A unit finished off by a projectile THIS tick (a ranged blow killing a
  // Slime Knight) queued its onDeath summons into damageSpawns AFTER the flush above.
  // Flush them now so those units are on the board for the win/loss check below —
  // otherwise a projectile-killed last unit is declared "out" before its blobs spawn,
  // and the match ends before the Slime Knight ever splits.
  if (state.damageSpawns.length > 0) {
    flushSpawns(state, byUid, state.damageSpawns);
    state.damageSpawns = [];
  }

  // 5c. Floating texts / vfx decay.
  for (const ft of state.floatingTexts) ft.life--;
  state.floatingTexts = state.floatingTexts.filter((f) => f.life > 0);
  for (const v of state.vfx) v.life--;
  state.vfx = state.vfx.filter((v) => v.life > 0);

  // 6. Animation (presentation only).
  stepAnimation(state.units);

  // 6b. Opening ability grace winds down (gated the cast pipeline above this tick).
  if (state.castGraceTicks > 0) state.castGraceTicks--;

  // 7. Win/loss.
  evaluateOutcome(state);
}

function performBasicAttack(
  state: SimState,
  unit: Unit,
  target: Unit,
  _byUid: Map<string, Unit>,
  dealDamage: (t: Unit, amt: number, s: Unit) => void,
  heal: (t: Unit, amt: number, tick?: boolean) => void,
  ctx: KitCtx
): void {
  const def = getUnitDef(unit.defId);
  const kit = getKit(unit.defId);
  // Use the LIVE range, not the static def — the Druid's bear form drops its range
  // to melee, so it should swing, not fire a projectile.
  const ranged = unit.range > 80;

  // [seam] before the swing resolves (open contract 2). Assassin Ambush (opening
  // stun + reveal) and the Trickster's reveal + re-cloak restart now live in their
  // kits (kits/assassin.ts, kits/trickster.ts onBeforeAttack).
  if (kit?.onBeforeAttack) kit.onBeforeAttack(unit, target, ctx);

  unit.attackCount += 1;

  // Windlash Tempo: consecutive hits on the SAME target stack attack speed;
  // switching targets resets. Bookkept before the swing so kit-replaced swings
  // count too; the attack-cooldown site reads the stacks.
  const im = unit.itemMods;
  if (im) {
    const tempo = findItemEffect(unit, "tempo");
    if (tempo) {
      if (unit.tempoTargetUid === target.uid) {
        unit.tempoStacks = Math.min(
          tempo.maxStacks,
          (unit.tempoStacks ?? 0) + 1
        );
      } else {
        unit.tempoTargetUid = target.uid;
        unit.tempoStacks = 0;
      }
    }
  }

  // Team on-hit boons (Endless): every-Nth-attack status riders (Thunderclap stun,
  // Venom poison) apply to the primary target on any swing; Overkill's crit doubles
  // the default swing below. Both are no-ops when the team has none.
  const tmods = state.teamMods[unit.team];
  for (const r of tmods.onHitRiders) {
    if (unit.attackCount % r.everyNth === 0) {
      if (r.elseAgain && isWarded(target, r.effectType)) {
        dealDamage(target, unit.damage, unit);
        continue;
      }
      // (A poison that is begun anew before it has bitten never bites.)
      if (r.ofBlow !== undefined && hasEffect(target, r.effectType)) continue;
      applyEffect(
        target,
        makeEffect(r.effectType, {
          source: unit.uid,
          durationSec: r.durationSec,
          magnitude: r.magnitude,
          damagePerTick: r.ofBlow === undefined ? r.damagePerTick : Math.max(1, Math.round(unit.damage * r.ofBlow)),
          tickIntervalSec: r.ofBlow === undefined ? r.tickIntervalSec : 1,
        })
      );
    }
  }
  const back = ranged ? tmods.shotHeal : tmods.hitHeal;
  if (back > 0) heal(unit, Math.max(1, Math.round(unit.maxHp * back)), true);
  // Sweeping Blows: whoever stands close to the one it strikes gets a part of the blow too.
  if (tmods.sweep > 0 && unit.attackCount % SWEEP_EVERY === 0) {
    const near = state.units.filter((u) => u !== target && u.team === target.team && u.state !== "dead" && dist(u.pos, target.pos) <= SWEEP_R + u.radius);
    for (const u of near) dealDamage(u, Math.max(1, Math.round(unit.damage * tmods.sweep)), unit);
    if (near.length > 0) spawnVfx(state, { kind: "slam", pos: { ...target.pos }, life: secToTicks(0.3), maxLife: secToTicks(0.3), color: def.accent });
  }
  // Crit: team Overkill or the item's own crit cadence (Forgemaster's Hammer)
  // — either firing doubles the default swing.
  const itemCrit =
    im != null && im.critEveryNth > 0 && unit.attackCount % im.critEveryNth === 0;
  const sharp = kit?.blowPower?.(unit, target) ?? 1; // [seam]
  const critMult =
    ((tmods.critEveryNth > 0 && unit.attackCount % tmods.critEveryNth === 0) ||
    itemCrit
      ? 2
      : 1) * sharp;

  // [seam] replace the default swing entirely (open contract 2 — Mystic / Ranger /
  // Warrior do their own thing). attackCount is already bumped, matching today.
  // Mystic Archer fires its form-tagged shot here (kits/mysticArcher.ts
  // onBasicAttack); its stacking/detonation resolves on impact (onProjectileHit).
  if (kit?.onBasicAttack && kit.onBasicAttack(unit, target, ctx)) return;

  // [seam] Ranger Multishot (the every-2nd-shot three-arrow spread) now lives in
  // kits/ranger.ts onBasicAttack, fired above.

  // (The Arcane Mage has no special basic attack — it uses the default ranged
  // shot below, and nukes with its active Arcane Barrage on cooldown.)

  // Equipment on-hit rider (Ember/Frostbite/Venom/Hexblade): fires every Nth
  // attack, riding the projectile for ranged units (a SECOND slot so it never
  // displaces an innate basicShotRider) and applying directly for melee.
  const itemRiderEff = im?.effects.find(
    (e): e is Extract<ItemEffect, { kind: "onHitRider" }> =>
      e.kind === "onHitRider" && unit.attackCount % e.everyNth === 0
  );

  if (ranged) {
    // Ranged basic attacks spawn a simple projectile (archer arrows etc.). A unit
    // with a basicShotRider (Ice Mage freeze / Fire Mage burn) plants its on-hit
    // rider every Nth attack — pure UnitDef data, resolved in stepProjectiles.
    const sr = def.basicShotRider;
    const rider =
      sr && unit.attackCount % sr.everyNthAttack === 0 && (!sr.move || knows(unit, sr.move)) ? grownRider(unit, sr.rider, true) : undefined;
    spawnProjectile(state, {
      pos: { x: unit.pos.x, y: unit.pos.y },
      target: { x: target.pos.x, y: target.pos.y },
      targetUid: target.uid,
      speed: 380,
      damage: unit.damage * critMult,
      team: unit.team,
      sourceUid: unit.uid,
      ability: "lifesteal", // sentinel: "basic"; on-hit rider carried in `rider`
      color: rider ? rider.color : def.accent,
      angle: 0,
      basic: true,
      rider,
      ...(sharp > 1 ? { sharp: sharp - 1 } : {}),
      itemRider: itemRiderEff && grownRider(unit, itemRiderEff.rider),
    });
  } else {
    // [seam] Warrior Whirlwind (the AoE spin + bleed that replaces the swing) now
    // lives in kits/warrior.ts onBasicAttack, fired above.
    dealDamage(target, unit.damage * critMult, unit);
    const before = unit.hp;
    applyLifesteal(
      unit,
      unit.damage * critMult,
      heal,
      tmods.lifestealBonus + (im?.lifesteal ?? 0) // Bloodletter adds on top
    );
    note(state.deeds, unit, "stolen", Math.round(unit.hp - before));

    // Equipment on-hit rider lands with the melee swing.
    if (itemRiderEff) {
      applyItemRider(state, target, unit.uid, grownRider(unit, itemRiderEff.rider));
    }

    // [seam] after the default melee swing lands (open contract 2). Zombie
    // Shambler's Numbing Bite now lives in its kit (kits/zombieShambler.ts);
    // Venom / Cleave / Backlash migrate here next.
    if (kit?.onAfterAttack) kit.onAfterAttack(unit, target, ctx);

    // (Rogue Venom now lives in kits/rogue.ts onAfterAttack, fired by the seam.)

    // (Berserker Cleave now lives in kits/berserker.ts onAfterAttack, fired by
    // the onAfterAttack seam above.)

    // (Aegis Knight Backlash now lives in kits/aegisKnight.ts onAfterAttack,
    // fired by the onAfterAttack seam above.)
  }

  // --- Equipment swing effects (default swings only — a kit-replaced swing
  // returned above). All share the attackCount cadence counter, and they
  // resolve in a FIXED order that is part of the sim — see items/swingEffects.
  if (!im) return;
  runSwingEffects({
    ctx,
    unit,
    target,
    critMult,
    ranged,
    accent: def.accent,
    lifestealFrac: tmods.lifestealBonus + im.lifesteal,
    applyLifesteal: (u, dmg, frac) => applyLifesteal(u, dmg, heal, frac),
  });
}

// (Mystic Archer's on-hit resolution now lives in kits/mysticArcher.ts
// onProjectileHit — Light single-target mark/detonate + Dark radius chain + form
// flip + Momentum stack, dispatched from stepProjectiles via the source's kit.)

/** Ranged lifesteal — the projectile-impact half of `applyLifesteal` (which is
 *  the melee half, applied at the swing). Same three sources as melee: the
 *  unit's innate `UnitDef.lifesteal`, the team fraction (Marksman's Focus boon /
 *  Marksman's Guile talent / the Warlord's Bloodlust keystone) and item lifesteal
 *  (Bloodletter Axe / Gravewhisper Blade). Gated on `proj.basic`, NOT on the
 *  ability tag, so a kit that fires its own basic shot heals exactly like the
 *  default arrow. No-op at 0, so lifesteal-free sims stay byte-identical. */
function applyRangedLifesteal(
  state: SimState,
  source: Unit,
  proj: Projectile,
  heal: (u: Unit, amt: number) => void
): void {
  if (!proj.basic) return;
  const frac =
    ownLifesteal(source) +
    state.teamMods[source.team].rangedLifesteal +
    (source.itemMods?.lifesteal ?? 0);
  if (frac > 0) heal(source, Math.round(proj.damage * frac));
}

function stepProjectiles(
  state: SimState,
  byUid: Map<string, Unit>,
  dealDamage: (t: Unit, amt: number, s: Unit) => void,
  heal: (t: Unit, amt: number) => void,
  makeKitCtx: (subject: Unit, damageContext?: boolean) => KitCtx
): void {
  for (const proj of state.projectiles) {
    if (!proj.alive) continue;
    const target = byUid.get(proj.targetUid);

    // Home toward live target; if dead, fly to last known point and fizzle.
    const aim = target && target.state !== "dead" ? target.pos : proj.target;
    const dx = aim.x - proj.pos.x;
    const dy = aim.y - proj.pos.y;
    const len = Math.hypot(dx, dy);
    const step = proj.speed * SEC_PER_TICK;
    proj.angle = Math.atan2(dy, dx);

    if (len <= step || len === 0) {
      // Impact.
      if (target && target.state !== "dead") {
        const source = byUid.get(proj.sourceUid);
        const isBasic =
          proj.ability === "lifesteal"; // sentinel for basic ranged shot
        // [seam] the SOURCE unit's kit resolves its own shot's impact (Mystic
        // Light/Dark stacks/detonate/flip → kits/mysticArcher.ts onProjectileHit).
        // Keyed on the mystic_shift tag so a dead source fizzles exactly as before;
        // the kit owns the damage + stack bookkeeping via ctx.
        if (proj.ability === "mystic_shift") {
          if (source) {
            getKit(source.defId)?.onProjectileHit?.(
              source,
              target,
              proj,
              makeKitCtx(source, true)
            );
            // A kit-resolved swing is still a basic attack — same lifesteal as
            // the default arrow below (the kit owns the damage, not the heal).
            applyRangedLifesteal(state, source, proj, heal);
          }
        } else if (isBasic) {
          if (source) {
            note(state.deeds, source, "hits");
            dealDamage(target, proj.damage, source);
            applyRangedLifesteal(state, source, proj, heal);
            if (proj.burnsFloor) lightFire(state, target.pos, source.uid, source.team, CALLED_DEMONS[source.defId] ? Math.max(1, Math.round(source.damage * CALLED_FIRE)) : undefined);
          }
          // On-hit rider (Ice freeze / Fire burn) — applied generically from the
          // shot's data-descriptor (UnitDef.basicShotRider → proj.rider), so no
          // per-unit defId branch lives here.
          if (proj.rider) {
            const r = proj.rider;
            applyEffect(
              target,
              makeEffect(r.effectType, {
                source: proj.sourceUid,
                durationSec: r.durationSec,
                damagePerTick: r.damagePerTick,
                tickIntervalSec: r.tickIntervalSec,
                magnitude: r.magnitude,
                cold: r.vfxKind === "frost" || undefined,
                pin: !r.vfxKind || undefined,
              })
            );
            if (source && r.vfxKind && hasEffect(target, r.effectType)) note(state.deeds, source, r.effectType === "burn" ? "burns" : "freezes");
            if (r.vfxKind) spawnVfx(state, {
              kind: r.vfxKind,
              pos: { x: target.pos.x, y: target.pos.y },
              life: secToTicks(0.4),
              maxLife: secToTicks(0.4),
              color: r.color,
            });
          }
          // Equipment on-hit rider (second slot — never displaces the innate
          // rider above; both may land on the same shot).
          if (proj.itemRider) {
            applyItemRider(state, target, proj.sourceUid, proj.itemRider);
          }
          // [seam]
          if (source?.raised) getKit(source.defId)?.afterShot?.(source, target, proj, makeKitCtx(source));
        } else {
          if (source) note(state.deeds, source, "bolts");
          onProjectileHit(proj, target, source, {
            dealDamage,
            spawnVfx: (v) => spawnVfx(state, v),
          });
          // [seam]
          if (source?.raised) getKit(source.defId)?.afterSpell?.(source, target, proj, makeKitCtx(source));
        }
      }
      proj.alive = false;
    } else {
      proj.pos.x += (dx / len) * step;
      proj.pos.y += (dy / len) * step;
    }
  }
  state.projectiles = state.projectiles.filter((p) => p.alive);
}

// ---------------------------------------------------------------------------
// Outcome / timeout resolution
// ---------------------------------------------------------------------------

function teamAlive(state: SimState, team: Team): Unit[] {
  return state.units.filter((u) => u.team === team && u.state !== "dead");
}

function evaluateOutcome(state: SimState): void {
  // (The Orc in The Wilds fights for himself: it is lost without him.)
  const players = teamAlive(state, "player").filter((u) => !u.rival);
  const enemies = teamAlive(state, "enemy");

  // A side is only "out" when it has no units on the field AND no reserves
  // left to deploy. This prevents an instant loss when your last active unit
  // dies but you still have cards in hand (they auto-deploy next tick).
  const playerOut = players.length === 0 && state.playerReserves <= 0;
  // (Somebody may be on the way since this very tick: what climbs out where the Fallen King fell.)
  const beaten = enemies.length === 0 && state.enemyReserves <= 0 && state.arrivals.length === 0;
  // (And where nothing does, he has to be gone first.)
  const enemyOut = beaten && !state.units.some((u) => state.tick < (u.demon?.gone ?? 0));

  if (playerOut && enemyOut) {
    state.phase = "draw";
    return;
  }
  if (enemyOut) {
    state.phase = "victory";
    return;
  }
  if (playerOut) {
    state.phase = beaten ? "victory" : "defeat";
    return;
  }

  if (state.clockTicks <= 0) {
    // Timeout: most survivors, then highest total HP, else draw.
    if (players.length !== enemies.length) {
      state.phase = players.length > enemies.length ? "victory" : "defeat";
      return;
    }
    const phpTotal = players.reduce((s, u) => s + u.hp, 0);
    const ehpTotal = enemies.reduce((s, u) => s + u.hp, 0);
    if (phpTotal === ehpTotal) state.phase = "draw";
    else state.phase = phpTotal > ehpTotal ? "victory" : "defeat";
  }
}

// ---------------------------------------------------------------------------
// Snapshot for the renderer (cheap shallow copy of arrays).
// ---------------------------------------------------------------------------

export function snapshot(state: SimState): BattleSnapshot {
  return {
    tick: state.tick,
    phase: state.phase,
    units: state.units,
    projectiles: state.projectiles,
    floatingTexts: state.floatingTexts,
    vfx: state.vfx,
    traps: state.traps,
    clockTicks: state.clockTicks,
    waveBanner: state.waveBanner,
    arrivals: state.arrivals,
    fires: state.fires,
  };
}
