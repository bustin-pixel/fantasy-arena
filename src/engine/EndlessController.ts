// ============================================================================
// EndlessController
// The survival-mode horde director — a meta-layer sibling of the WaveController
// (NOT part of the per-tick combat core). It runs an unbounded sequence of waves:
// each 5-wave cycle is fodder → fodder → rare miniboss → fodder → dungeon boss,
// borrowing one dungeon's pool + boss per cycle (rotation shuffled per run seed).
//
// Between waves the run enters an INTERMISSION: the sim is frozen (MatchController
// stops ticking), the warband is healed, dead enemy corpses are pruned, and three
// party-wide boons are offered. The player's pick is an INPUT (like a deployment),
// so a run is a pure function of (seed, deployments, ordered pick indices) — no
// drift from how long the player deliberates.
//
// Determinism: owns its own seeded RNG (separate stream from the sim RNG, so an
// endless run never perturbs anything else), never Math.random. Boons fold into
// SimState.teamMods (read at the combat funnels) or fire one-shot events on the
// warband units; nothing here runs a per-unit defId branch in the combat core.
// ============================================================================

import { clamp, dist } from "@/utils/math";
import { boonSums, type BoonSum } from "./BoonSums";
import { RNG } from "@/utils/rng";
import { FIELD_HEIGHT, FIELD_WIDTH, TICK_RATE, secToTicks } from "@/utils/constants";
import { createUnit } from "@/entities/createUnit";
import { getUnitDef } from "@/data/units";
import { TWISTS, twistsOf, type TwistId } from "@/data/keys";
import { broughtBy } from "@/data/promotions";
import { RIFT } from "@/data/rift";
import type { Unit, Vec2, WaveBanner } from "@/types";
import {
  metaHeal,
  reviveUnit,
  type SimState,
  type TeamMods,
  type TeamRider,
} from "./CombatSystem";
import { getKit } from "./kits/UnitKit";
import { applyEffect, makeEffect } from "./StatusEffectSystem";
import { buildFodderQueue } from "./WaveController";
import { entersOnTelegraph, sendIn, SPAWN_Y, stepArrivals } from "./Arrivals";
import { sendAsRare } from "./kits/rares";
import { strengthen } from "./BossStrength";
import { harden } from "./Horde";
import { sendEndlessGuards } from "./Twists";
import {
  BOSS_BANNER_SEC,
  BOSS_TELEGRAPH_SEC,
} from "@/data/depths";
import {
  BOONS,
  boonCopiesOwned,
  boonDescription,
  boonIntStep,
  boonMaxStacks,
  boonSlotsUsed,
  boonStackStep,
  rollBoonOffers,
  FOLDS,
  type BandTraits,
  type BoonDef,
  type BoonRarity,
  type BoonStackStep,
  type TeamModField,
} from "@/data/boons";
import {
  ENDLESS_INTERMISSION_HEAL,
  ENDLESS_MOMENTUM_MAX,
  ENDLESS_MOMENTUM_PER_WAVE,
  ENDLESS_RARE_POOL,
  ENDLESS_RHYTHM_MAX,
  ENDLESS_RHYTHM_PER_SEC,
  ENDLESS_REROLLS_START,
  ENDLESS_REROLL_EVERY_WAVES,
  ENDLESS_FINAL_WAVE,
  ENDLESS_ROTATION_BASE,
  ENDLESS_SKIP_HEAL_PCT,
  ENDLESS_STALL_TIME_SEC,
  ENDLESS_WAVE_HARD_CAP_SEC,
  ENDLESS_WAVE_TIME_SEC,
  ENDLESS_DEMONS,
  ENDLESS_DEMONS_FROM,
  ENDLESS_DEMONS_SHARE,
  dungeonForCycle,
  endlessCycle,
  endlessEnemyActive,
  endlessGroup,
  ENDLESS_EACH,
  ENDLESS_GROUP_GAP_SEC,
  endlessFodder,
  endlessPauses,
  endlessRiftFloor,
  endlessStage,
  endlessStep,
  endlessWaveBudget,
  endlessWaveKind,
  endlessBigOneMult,
  endlessWaveStatMultipliers,
  endlessWaveToughness,
  themedRareFor,
} from "@/data/endless";

/** Per-wave lifecycle. Rare/boss waves open on "telegraph"; fodder waves skip
 *  straight to "spawning". A wave clears (→ "intermission") once its queue is
 *  spent AND the field is empty. */
type WavePhase = "telegraph" | "spawning" | "clearing" | "intermission";

/** So long a boss or a rare takes to go down. (The King hangs on for longer: `Unit.demon.gone`.) */
const BIG_ONE_FALLS_SEC = 1.7;
/** …and between two waves that follow one on the other. */
const BREATH_SEC = 1.2;
/** So long the fallen lie there under Phoenix Pact and Undying Legion. */
const RISES_AFTER_SEC = 3;
/** …and has so long to get back to its place. */
const RUNS_BACK_SEC = 7;

/** Who calls others to their side. */
const CALLERS = new Set(["summoner", "necromancer", "warlock", "engineer"]);
/** Its name in the middle of a line. */
const IN_THE_RIFT = RIFT.name.replace(/^The /, "the ");
/** A companion, against the average of the warband: this much of its life and of its damage a second.
 *  `drops`: it comes down in a crate beside one of them, and rolls along with them at this speed. */
const PET: Record<string, { life: number; blow: number; drops?: number }> = { wolf: { life: 0.68, blow: 0.9 }, turret: { life: 0.75, blow: 1.25, drops: 75 } };
/** A place at somebody's side, left and right in turn, on the field. */
const beside = (at: Vec2, n: number): Vec2 => ({ x: clamp(at.x + (n % 2 ? 42 : -42), 40, FIELD_WIDTH - 40), y: clamp(at.y + 14, 40, FIELD_HEIGHT - 40) });

/** A boon offer surfaced to the UI. `description` is this RANK's own share of the
 *  boon, not the completed thing — what you are buying, not what you'd end up
 *  with. `rank`/`maxRank` let the card say which of the two it is. */
export interface BoonOffer {
  id: string;
  name: string;
  rarity: BoonRarity;
  description: string;
  rank: number;
  maxRank: number;
}

/** A tally row for the "your boons" strip. `count` of `maxRank` ranks bought —
 *  equal means the boon is complete and will never be offered again. */
export interface BoonTally {
  id: string;
  name: string;
  rarity: BoonRarity;
  count: number;
  maxRank: number;
}

/** Read-model handed to the React layer each snapshot. */
export interface EndlessStatus {
  wave: number;
  wavesCleared: number;
  intermission: { wave: number; offers: BoonOffer[]; ahead: string[] } | null;
  boonsPicked: BoonTally[];
  /** Momentum stacks banked (clean waves since picking it), or null if the boon
   *  isn't owned — drives the HUD chip. */
  momentumStacks: number | null;
  /** Berserker's Rhythm's live attack-speed bonus (0..max), or null if unowned. */
  rhythmBonus: number | null;
  /** Boon rerolls still banked this run. */
  rerollsLeft: number;
  /** True once the capstone wave has been cleared — drives the "Endless
   *  Conquered" intermission and the completed framing on the results card. */
  completedFinalWave: boolean;
  /** True only at the intermission immediately AFTER the capstone fell, i.e.
   *  the one moment the claim/continue choice is offered. */
  atFinalWaveChoice: boolean;
  /** The exclusive deep-tier slots this run has spent. A run may take ONE
   *  legendary and ONE mythic boon, ever; once taken, that whole tier stops being
   *  offered. Surfaced so the pick overlay can say so rather than leaving the
   *  player wondering why the gold cards dried up. */
  legendarySlotUsed: boolean;
  mythicSlotUsed: boolean;
}

export class EndlessController {
  private rng: RNG;
  private rotation: string[];

  /** Current wave being fought (1-based; the HUD pill shows this). */
  private wave = 1;
  /** Highest fully-cleared wave — the run's score. */
  private wavesCleared = 0;

  private phase: WavePhase = "spawning";
  /** Ticks until the pause: somebody big has just fallen, and goes down in full first. */
  private settles: number | null = null;
  /** Where each of the band took its stand at the start: there it stands again in a new room. */
  private stands = new Map<string, Vec2>();
  private queue: string[] = [];
  private telegraphTicks = 0;
  private spawnCooldown = 0;
  private offers: string[] | null = null;

  /** Captured on the first step (all player units on the field = the warband). */
  private warbandUids: Set<string> | null = null;

  // -- Persistent run modifiers, accumulated from boon picks. ----------------
  //
  // Most boons FOLD ONCE into state.teamMods at pick time (applyBoon); what has to be handed out
  // afresh every wave is kept here (applyWaveStartBoons).
  /** Mending Aura a second, and Bulwark at a wave's start: parts of each one's max HP. */
  private regenPct = 0;
  private shieldPct = 0;
  /** Berserker's Rhythm active + its live ramp (ticks since this wave began). */
  private rhythmActive = false;
  private rhythmTicks = 0;
  /** Momentum active — bumps team damage each clean-wave clear. */
  private momentumActive = false;
  /** Clean waves banked since Momentum was picked (HUD display only; the actual
   *  damage fold happens directly on teamMods at each clean clear). */
  private momentumStacks = 0;
  /** Wave-start summon orders (Kennel Master wolves, War Machine turret). */
  private summons: { defId: string; count: number }[] = [];

  // -- Legendary deep-tier boons -------------------------------------------------
  /** Ascendant: total per-wave compounding rate banked (0 = unowned). Applied
   *  again at every wave start, which is what makes it a RATE rather than a level
   *  and gives a strong run its tail — until `ascendantAccruedPct` reaches
   *  `ascendantCapPct`, at which point the warband is as grown as it will ever be.
   *  That ceiling is load-bearing, not flavour: it is what makes total player
   *  power finite, and a finite player is the only reason the wave curve can be
   *  gentle enough to keep deep-run numbers readable. See data/endless.ts. */
  private ascendantPerWave = 0;
  private ascendantCapPct = 0;
  private ascendantAccruedPct = 0;
  /** Warlord's Horn: read + cleared by MatchController's endless branch each wave
   *  (spellChargeUsed lives on the controller, out of reach from here). */
  spellRearmPending = false;
  private spellRechargeOwned = false;
  /** Phoenix Pact revive fraction (0 = unowned). */
  private phoenixHpPct = 0;
  /** So many may rise in one wave, and so many have. */
  private phoenixTimes = 0;
  private risen = 0;
  /** How many ticks each of the fallen has lain there. */
  private lying = new Map<string, number>();
  /** For the box at a computer's side (sums): the warband's numbers before its first boon, and its max HP against then. */
  private before: TeamMods | null = null;
  private life = 1;
  /** Siege Train, if owned. */
  private siege: { pctPer10Sec: number; cap: number } | null = null;
  /** Soul Harvest damage per kill for the rest of the wave (0 = unowned). */
  private killStackPct = 0;
  /** uids of the pets summoned last wave, cleared + respawned each wave. */
  private petUids = new Set<string>();

  // -- Stall detection (see ENDLESS_STALL_TIME_SEC) ---------------------------
  /** Ticks elapsed in the current wave, for the absolute hard cap. */
  private waveTicks = 0;
  /** High-watermark of total enemy HP REMOVED this wave, summed as `maxHp - hp`
   *  over every enemy (dead ones sit at hp 0 until the intermission prune, so they
   *  contribute their whole bar). Two properties make this the right signal:
   *  a freshly spawned enemy contributes 0, so the trickle can't fake progress;
   *  and comparing against a watermark rather than the previous frame means a boss
   *  that heals back everything you land never registers, while chipping one does. */
  private damageProgress = 0;
  /** How many of them have stood here in this wave, the dead included. */
  private foesSeen = 0;
  /** How many of the group that is coming in are still to come. */
  private groupLeft = 0;
  /** Corpses counted this wave (reset each wave; enemy dead bodies persist until
   *  the intermission prune, so this is monotone within a wave). */
  private killsThisWave = 0;
  /** Spawn queue length at the last progress check. */
  private lastQueueLen = 0;

  /** Ordered boon ids picked (for the tally + replay parity). */
  private picks: string[] = [];
  /** Rerolls banked. Starts at ENDLESS_REROLLS_START, +1 every
   *  ENDLESS_REROLL_EVERY_WAVES cleared; never regenerates otherwise. */
  private rerollsLeft = ENDLESS_REROLLS_START;
  /** Enemy defIds encountered this run (ledger; survives corpse pruning). */
  private bestiary = new Set<string>();
  /** Every enemy killed this run, recorded as corpses are pruned (the compendium
   *  can't scan them off the field afterward). A MULTISET — one entry per kill,
   *  NOT per type — so slay bounties count each kill; the compendium dedupes on
   *  its own side. */
  private slainLog: string[] = [];

  /** What the warband can make use of, for the cards it is dealt. */
  private band: BandTraits = {};

  constructor(seed: number, hasSpell = false) {
    // Own stream, xor-mixed so it never shares draws with the sim RNG.
    this.rng = new RNG((seed ^ 0xe17d1e55) >>> 0);
    this.rotation = this.rng.shuffle(ENDLESS_ROTATION_BASE);
    this.band.spell = hasSpell;
  }

  // -- Public read model ------------------------------------------------------

  get currentWave(): number {
    return this.wave;
  }
  get wavesSurvived(): number {
    return this.wavesCleared;
  }
  get inIntermission(): boolean {
    return this.phase === "intermission";
  }
  /** Enemy-reserve sentinel: always ≥ 1 while the run lives, so the win check
   *  (enemies dead AND reserves ≤ 0) can never fire. An endless run only ends on
   *  a player wipe or a wave-clock timeout, both handled by MatchController.
   *
   *  DELIBERATELY still unconditional now that wave 100 can be COMPLETED: the
   *  capstone victory is set explicitly by MatchController, never inferred from
   *  an empty field. Weakening this to "0 once you've won" would re-open the
   *  every-intermission-is-a-victory hole it exists to close. */
  get reservesSentinel(): number {
    return 1;
  }

  /** Whether this run has cleared the capstone wave. Latches true and stays
   *  true if the player chooses to press on past it. */
  get completedFinalWave(): boolean {
    return this.wavesCleared >= ENDLESS_FINAL_WAVE;
  }
  /** What the next wave brings that the last one had not: a harder horde, a key's twists, the rift. */
  private ahead(): string[] {
    const next = this.wave + 1, step = endlessStep(next);
    const into = endlessRiftFloor(next) === 1 ? [`Ahead: ${IN_THE_RIFT}`] : [];
    if (!step) return into;
    return [...into, `${into.length ? "And" : "Ahead:"} ${step}`, ...this.twistsAt(next).map((t) => `${TWISTS[t].name}: ${TWISTS[t].says}`)];
  }

  /** The run's compendium ledger: everything encountered (`seen`) and the subset
   *  that died to you (`slain`). Accumulated as we spawn + prune, so it survives
   *  corpse pruning that a live-unit scan would miss. */
  ledger(): { seen: string[]; slain: string[] } {
    return { seen: [...this.bestiary], slain: [...this.slainLog] };
  }

  /** What its boons come to, all together (BoonSums). */
  sums(state: SimState): BoonSum[] {
    if (!this.before) return [];
    return boonSums({
      now: state.teamMods.player,
      before: this.before,
      life: this.life,
      regen: this.regenPct,
      shield: this.shieldPct,
      climbs: { damage: this.momentumActive || !!this.siege || this.killStackPct > 0, speed: this.rhythmActive },
      companions: this.summons,
      rises: this.phoenixHpPct > 0 ? this.phoenixTimes : 0,
      spell: this.spellRechargeOwned,
    });
  }

  status(): EndlessStatus {
    const slots = boonSlotsUsed(this.picks);
    return {
      wave: this.wave,
      wavesCleared: this.wavesCleared,
      intermission:
        this.phase === "intermission" && this.offers
          ? {
              wave: this.wavesCleared,
              offers: this.offers.map((id) =>
                toOffer(id, boonCopiesOwned(this.picks, id))
              ),
              ahead: this.ahead(),
            }
          : null,
      boonsPicked: this.boonTally(),
      momentumStacks: this.momentumActive ? this.momentumStacks : null,
      rhythmBonus: this.rhythmActive
        ? Math.min(ENDLESS_RHYTHM_MAX, ENDLESS_RHYTHM_PER_SEC * (this.rhythmTicks / TICK_RATE))
        : null,
      rerollsLeft: this.rerollsLeft,
      completedFinalWave: this.completedFinalWave,
      atFinalWaveChoice:
        this.phase === "intermission" && this.wavesCleared === ENDLESS_FINAL_WAVE,
      legendarySlotUsed: slots.legendary,
      mythicSlotUsed: slots.mythic,
    };
  }

  private boonTally(): BoonTally[] {
    const counts = new Map<string, number>();
    for (const id of this.picks) counts.set(id, (counts.get(id) ?? 0) + 1);
    return [...counts.entries()].map(([id, count]) => {
      const b = BOONS[id];
      return { id, name: b.name, rarity: b.rarity, count, maxRank: boonMaxStacks(b) };
    });
  }

  // -- Tick -------------------------------------------------------------------

  /** Called once per battle tick, before stepSimulation (MatchController skips
   *  this entirely while `inIntermission`, so the sim is frozen there). */
  step(state: SimState): void {
    if (this.warbandUids === null) {
      this.captureWarband(state);
      this.startWave(state); // wave 1 opens (banner + first spawn next tick)
      return;
    }

    // We own the banner countdown here (the WaveController's is a separate,
    // never-coexisting stream; endless mode uses no WaveController).
    if (state.waveBanner) {
      state.waveBanner.ticks--;
      if (state.waveBanner.ticks <= 0) state.waveBanner = null;
    }

    if (this.phase === "intermission") return; // frozen (guard; shouldn't be reached)

    stepArrivals(state);
    this.trackProgress(state);
    this.raise(state);
    this.back(state);

    // Berserker's Rhythm: ramp the live attack-speed bonus up over the wave.
    if (this.rhythmActive) {
      this.rhythmTicks++;
      state.teamMods.player.rhythmBonus = Math.min(
        ENDLESS_RHYTHM_MAX,
        ENDLESS_RHYTHM_PER_SEC * (this.rhythmTicks / TICK_RATE)
      );
    }
    // Siege Train: outgoing damage climbs with the wave's elapsed time, and Soul
    // Harvest with its body count (killsThisWave is maintained by trackProgress
    // just above).
    if (this.siege) state.teamMods.player.siegeBonus = Math.min(this.siege.cap, (this.siege.pctPer10Sec * this.waveTicks) / TICK_RATE / 10);
    if (this.killStackPct > 0) {
      state.teamMods.player.killStackBonus = this.killStackPct * this.killsThisWave;
    }

    if (this.phase === "telegraph") {
      if (this.telegraphTicks > 0) {
        this.telegraphTicks--;
        return;
      }
      this.phase = "spawning";
      this.spawnCooldown = 0;
    }

    if (this.phase === "spawning") {
      if (this.queue.length > 0) {
        if (this.spawnCooldown > 0) {
          this.spawnCooldown--;
          return;
        }
        // (The next group once there is room for all of it; whatever one of them calls up counts as well.)
        const group = endlessGroup(this.wave), alive = this.enemiesAlive(state);
        if (this.groupLeft <= 0) {
          if (alive > state.activeCaps.enemy - group) return;
          this.groupLeft = group;
        }
        if (alive >= state.activeCaps.enemy) return;
        this.groupLeft--;
        this.spawnMonster(state, this.queue.shift()!);
        return;
      }
      this.phase = "clearing";
    }

    if (this.phase === "clearing") {
      state.waveWon = this.enemiesAlive(state) === 0;
      if (!state.waveWon) return;
      if (this.settles === null) this.lastOneDown(state);
      if (this.settles!-- > 0) return;
      this.closeWave(state);
      if (endlessPauses(this.wave)) this.enterIntermission(state);
      else {
        this.wave++;
        this.startWave(state);
      }
    }
  }

  /** Refresh the stall clock whenever the warband is getting somewhere, and
   *  enforce the absolute per-wave ceiling. Owns every write to `state.clockTicks`
   *  during a wave; MatchController still owns the "clock ran out ⇒ run over"
   *  check, so there is exactly one place a run can end this way.
   *
   *  Progress is any of: an enemy died, the spawn queue drained by one, or the
   *  live enemy HP pool hit a new low for this wave. The last is what makes a
   *  BOSS wave work — there is only one enemy to kill, so a kill-only rule would
   *  guillotine any warband that can't burst a boss inside the stall window. */
  private trackProgress(state: SimState): void {
    this.waveTicks++;
    if (this.waveTicks >= secToTicks(ENDLESS_WAVE_HARD_CAP_SEC)) {
      state.clockTicks = 1; // MatchController ends the run on its next check
      return;
    }

    let kills = 0;
    let removed = 0;
    let seen = 0;
    for (const u of state.units) {
      if (u.team !== "enemy") continue;
      seen++;
      if (u.state === "dead" && !u.growth) kills++;
      removed += u.maxHp - u.hp;
    }

    // Somebody new stands there: from here on it counts anew. (The Eclipse Warden who becomes two is
    // whole again, and the blows on both of them were no progress until all he had lost was made up.)
    if (seen > this.foesSeen) this.damageProgress = Math.min(this.damageProgress, removed);
    this.foesSeen = seen;

    const progressed =
      kills > this.killsThisWave ||
      this.queue.length < this.lastQueueLen ||
      removed > this.damageProgress;

    this.killsThisWave = Math.max(this.killsThisWave, kills);
    this.lastQueueLen = this.queue.length;
    this.damageProgress = Math.max(this.damageProgress, removed);

    if (progressed) {
      state.clockTicks = Math.max(
        state.clockTicks,
        secToTicks(ENDLESS_STALL_TIME_SEC)
      );
    }
  }

  // -- Wave lifecycle ---------------------------------------------------------

  /** The wave is won. Nothing of it hurts anybody any more while its master goes down. */
  private lastOneDown(state: SimState): void {
    const gone = Math.max(0, ...state.units.map((u) => (u.demon?.gone ?? 0) - state.tick));
    this.settles = Math.max(gone, secToTicks(endlessWaveKind(this.wave) === "fodder" ? BREATH_SEC : BIG_ONE_FALLS_SEC));
    state.fires = [];
    for (const u of state.units) if (u.team === "player") u.effects = u.effects.filter((e) => e.type !== "burn" && e.type !== "poison");
  }

  /** On into another room: everybody stands where they stood at the start, those they have called close by. */
  private walkOn(state: SimState): void {
    state.projectiles = [];
    state.fires = [];
    let n = 0;
    for (const u of state.units) {
      if (u.team !== "player") continue;
      u.pos = { ...(this.stands.get(u.uid) ?? this.startPlace(n++)) };
      u.targetUid = null;
      if (u.runsBack) u.post = u.runsBack = undefined;
    }
  }

  private startWave(state: SimState): void {
    const wave = this.wave;
    state.clockTicks = secToTicks(ENDLESS_WAVE_TIME_SEC); // fresh per-wave backstop
    state.waveBanner = null;
    this.settles = null;
    state.waveWon = false;
    this.risen = 0;
    this.spawnCooldown = 0;
    this.groupLeft = 0;
    if (wave > 1 && endlessRiftFloor(wave) !== endlessRiftFloor(wave - 1)) this.walkOn(state);
    // The horde THICKENS with depth as well as hardening. Read at every spawn
    // (see the cap check in step), so re-stamping it here is all it takes.
    // This is half the deep-run difficulty — see ENDLESS_ENEMY_ACTIVE_DEEP for
    // why it does more work than the stat curve ever could.
    state.activeCaps.enemy = endlessEnemyActive(wave);
    // Fresh stall accounting for the new wave. The previous wave's corpses are
    // pruned at the intermission, so every counter genuinely restarts at zero.
    this.waveTicks = 0;
    this.damageProgress = 0;
    this.foesSeen = 0;
    this.killsThisWave = 0;
    this.lastQueueLen = Infinity;

    const dungeon = dungeonForCycle(this.rotation, endlessCycle(wave));
    const kind = endlessWaveKind(wave);
    state.twists = this.twistsAt(wave);

    if (kind === "fodder") {
      const budget = endlessWaveBudget(wave), pool = endlessFodder(dungeon, wave);
      const demons = wave >= ENDLESS_DEMONS_FROM && !endlessRiftFloor(wave) ? Math.round(budget * ENDLESS_DEMONS_SHARE) : 0;
      this.queue = buildFodderQueue(this.rng, pool, budget - demons);
      if (demons) this.queue = this.rng.shuffle([...this.queue, ...buildFodderQueue(this.rng, ENDLESS_DEMONS, demons)]);
      this.phase = "spawning";
      this.setBanner(state, "wave", `Wave ${wave}`);
      const step = endlessStep(wave), rift = endlessRiftFloor(wave) === 1;
      if (step || rift) state.waveBanner!.news = rift ? `Into ${IN_THE_RIFT}` : `${step} from here on`;
    } else {
      const id =
        kind === "rare"
          ? themedRareFor(dungeon, endlessCycle(wave)) ?? this.rng.pick(ENDLESS_RARE_POOL)
          : dungeon.tiers[0].boss;
      this.queue = [id];
      this.telegraphTicks = secToTicks(BOSS_TELEGRAPH_SEC);
      this.phase = "telegraph";
      this.setBanner(state, kind, getUnitDef(id).name);
      // The Slime and the Bloater come in DURING the announcement (engine/Arrivals).
      if (entersOnTelegraph(id)) this.spawnMonster(state, this.queue.shift()!);
    }

    this.applyWaveStartBoons(state);
  }

  /** (Nobody stands beside the King: he is not short of company.) */
  private twistsAt(wave: number): TwistId[] {
    const { key } = endlessStage(wave);
    return key > 0 ? twistsOf(dungeonForCycle(this.rotation, endlessCycle(wave)), key).filter((t) => t !== "bodyguards" || !endlessRiftFloor(wave)) : [];
  }

  /** The wave is won: what the boons pay for it, and a moment to recover. */
  private closeWave(state: SimState): void {
    this.wavesCleared = this.wave;
    this.pruneDeadEnemies(state);

    // A fresh reroll every so many waves cleared.
    if (this.wave % ENDLESS_REROLL_EVERY_WAVES === 0) this.rerollsLeft++;

    // Momentum: a clean wave (no warband death) grants a permanent damage bump.
    // Checked before the heal so a dead unit still counts as a death this wave.
    if (
      this.momentumActive &&
      (this.momentumStacks + 1) * ENDLESS_MOMENTUM_PER_WAVE <= ENDLESS_MOMENTUM_MAX + 1e-9 &&
      this.warbandUnits(state).every((u) => u.state !== "dead")
    ) {
      // ADDITIVE stacking: total bonus is +5% × stacks, not ×1.05^stacks — the
      // compounding version eventually outruns the horde's own curve and makes
      // runs literally unkillable. Fold in the ratio that moves the team mult
      // from the old additive total to the new one.
      this.momentumStacks++;
      state.teamMods.player.dmgMult *=
        (1 + ENDLESS_MOMENTUM_PER_WAVE * this.momentumStacks) /
        (1 + ENDLESS_MOMENTUM_PER_WAVE * (this.momentumStacks - 1));
    }

    // Whoever still lay there under Phoenix Pact or Undying Legion gets up now. Ordered deliberately:
    // AFTER the Momentum check (you were saved, not spared), BEFORE the heal, and before the
    // offers are rolled, so that a warband that is whole again is not offered a Second Chance.
    for (const u of this.warbandUnits(state)) {
      if (u.state !== "dead" || this.phoenixHpPct <= 0 || this.risen >= this.phoenixTimes) continue;
      this.risen++;
      this.getsUp(state, u, this.phoenixHpPct);
    }

    // Recovery on the living warband.
    for (const u of this.warbandUnits(state)) {
      if (u.state === "dead") continue;
      const missing = u.maxHp - u.hp;
      if (missing > 0) metaHeal(state, u, Math.round(missing * ENDLESS_INTERMISSION_HEAL));
    }
  }

  private enterIntermission(state: SimState): void {
    const hasDead = this.warbandUnits(state).some((u) => u.state === "dead");
    this.offers = rollBoonOffers(
      this.wave,
      this.rng,
      hasDead,
      this.picks,
      this.traits()
    );
    this.phase = "intermission";
  }

  /** Reroll the current offer set. Stays in the intermission — the wave does NOT
   *  advance — so the run's input log records it as its own action.
   *
   *  DETERMINISM: this simply draws from the same RNG stream again. `this.rng` is
   *  a stream, not a hash of the wave, so the second draw naturally differs and
   *  the run stays a pure function of (seed, ordered inputs). Deliberately NO
   *  per-attempt counter — that would make the Nth reroll independent of how many
   *  draws earlier rolls consumed, which is a strictly weaker guarantee. Also
   *  deliberately no "reroll until the set differs" loop: extra draws, a new
   *  edge case, and with the widened rarity table an identical reroll is
   *  vanishingly unlikely anyway.
   *
   *  Returns false when refused, and a refusal must consume NO randomness — see
   *  the guard order below, and the spec that pins it. */
  rerollBoons(state: SimState): boolean {
    if (this.phase !== "intermission" || !this.offers) return false;
    if (this.rerollsLeft <= 0) return false;
    this.rerollsLeft--;
    const hasDead = this.warbandUnits(state).some((u) => u.state === "dead");
    this.offers = rollBoonOffers(
      this.wave,
      this.rng,
      hasDead,
      this.picks,
      this.traits()
    );
    return true;
  }

  /** Decline every offer in exchange for extra recovery, and open the next wave.
   *  Same shape as pickBoon (advances the run), so the input log stays a flat
   *  ordered list of actions. */
  skipBoon(state: SimState): boolean {
    if (this.phase !== "intermission" || !this.offers) return false;
    for (const u of this.warbandUnits(state)) {
      if (u.state === "dead") continue;
      const missing = u.maxHp - u.hp;
      if (missing > 0) {
        metaHeal(state, u, Math.round(missing * ENDLESS_SKIP_HEAL_PCT));
      }
    }
    this.offers = null;
    this.wave += 1;
    this.startWave(state);
    return true;
  }

  /** Apply the chosen offer and open the next wave. Returns false if not in an
   *  intermission or the index is out of range (idempotent-safe). */
  pickBoon(state: SimState, offerIndex: number): boolean {
    if (this.phase !== "intermission" || !this.offers) return false;
    if (offerIndex < 0 || offerIndex >= this.offers.length) return false;
    const boon = BOONS[this.offers[offerIndex]];
    if (!boon) return false;

    // Which RANK this copy is decides how much of the boon it buys.
    this.applyBoon(state, boon, boonStackStep(boon, boonCopiesOwned(this.picks, boon.id)));
    this.picks.push(boon.id);
    this.offers = null;
    this.wave += 1;
    this.startWave(state);
    return true;
  }

  // -- Boon application -------------------------------------------------------

  /** Apply ONE RANK of a boon. `step` is that rank's share of the boon's headline
   *  (see boonStackStep) — every number below is scaled by it, so three ranks of
   *  Hardy add up to the +26% its card promises and there is no fourth.
   *
   *  The multiplicative fields drift a hair above the headline, because the
   *  controller folds each rank separately ((1+.065)(1+.091)(1+.104) = 1.283 for a
   *  1.26 headline) rather than solving for the exact product. Two percent on a
   *  bounded total is not worth the arithmetic; boonStackSummary mirrors the same
   *  folds so the panel and the sim never disagree about what you own. */
  private applyBoon(state: SimState, boon: BoonDef, step: BoonStackStep): void {
    this.before ??= { ...state.teamMods.player };
    const f = step.frac;
    for (const eff of boon.effects) {
      switch (eff.type) {
        case "teamMod":
          foldTeamMod(state.teamMods.player, eff.field, eff.value * f);
          break;
        case "maxHp":
          this.applyMaxHp(state, eff.pct * f);
          break;
        case "regen":
          this.regenPct += eff.pctPerSec * f;
          break;
        case "waveShield":
          this.shieldPct += eff.pct * f;
          break;
        case "tapShield":
          state.teamMods.player.tapShield += eff.pct * f;
          break;
        case "revive":
          // Never rank-scaled: half a revive is not a thing, and the boon that
          // carries this is the force-offered one that pays full value every time.
          this.reviveLowest(state, eff.hpPct);
          break;
        // --- slice-2 proc / mechanic boons ---
        case "thorns":
          state.teamMods.player.thornsFrac += eff.frac * f;
          break;
        case "killHeal":
          state.teamMods.player.killHealPct += eff.pct * f;
          break;
        case "bounty":
          // Bounty Hunter grants PERMANENT max HP per kill, so it is the one flat
          // boon that must NOT ride the enemy curve: scaled naively a wave-70 kill
          // would grant ~150 max HP, and 40 of them ~6,000, compounding forever —
          // the exact runaway the deep-end backstop exists to prevent. It scales
          // off the killer's OWN max HP instead, capped per wave AND per run in
          // dealDamage (the per-wave cap alone is still an exponential).
          state.teamMods.player.bountyPct += eff.pctOfMax * f;
          break;
        case "lastBreath":
          state.teamMods.player.lastBreath = true;
          state.teamMods.player.lastBreathAt = eff.hpPct;
          break;
        case "crit":
          state.teamMods.player.critEveryNth = eff.everyNth;
          break;
        case "rhythm":
          this.rhythmActive = true;
          break;
        case "momentum":
          this.momentumActive = true;
          break;
        case "onHitRider": {
          // A second RANK deepens the rider it already owns rather than pushing a duplicate: two
          // entries with the same cadence would fire twice per proc.
          const { onHitRiders } = state.teamMods.player;
          const own = onHitRiders.find((r) => r.effectType === eff.effectType);
          if (own) own.ofBlow = (own.ofBlow ?? 0) + (eff.ofBlow ?? 0) * f;
          else onHitRiders.push({ effectType: eff.effectType, everyNth: eff.everyNth, durationSec: eff.durationSec, elseAgain: eff.elseAgain, ofBlow: eff.ofBlow === undefined ? undefined : eff.ofBlow * f });
          break;
        }
        case "waveSummon": {
          // Whole bodies only: the rank's share is rounded off the running total
          // so N ranks summon exactly the headline count, never N+1.
          const add = boonIntStep(eff.count, step);
          if (add > 0) {
            const owned = this.summons.find((s) => s.defId === eff.defId);
            if (owned) owned.count += add;
            else this.summons.push({ defId: eff.defId, count: add });
          }
          break;
        }
        // --- legendary deep tier ---
        case "ascendant":
          // The base lands immediately; the per-wave part is re-applied at every
          // subsequent wave start (see applyWaveStartBoons) until it has accrued
          // its cap, which is what keeps total player power finite.
          this.applyMaxHp(state, eff.basePct * f);
          foldTeamMod(state.teamMods.player, "dmgMult", eff.basePct * f);
          this.ascendantPerWave += eff.perWavePct * f;
          this.ascendantCapPct += eff.capPct * f;
          break;
        case "spellRecharge":
          this.spellRechargeOwned = true;
          this.spellRearmPending = true; // and again at every wave start
          break;
        case "phoenix":
          this.phoenixHpPct = Math.max(this.phoenixHpPct, eff.hpPct);
          this.phoenixTimes = Math.max(this.phoenixTimes, eff.times ?? Infinity);
          break;
        case "maxHpRend":
          state.teamMods.player.maxHpRend += eff.frac * f;
          break;
        case "siege":
          this.siege = eff;
          break;
        case "killStack":
          this.killStackPct += eff.dmgPct * f;
          break;
      }
    }
  }

  /** Bump every warband unit's max HP (living AND dead, so a later revive isn't
   *  weaker) and heal the living the gain. */
  private applyMaxHp(state: SimState, pct: number): void {
    this.life *= 1 + pct;
    for (const u of this.warbandUnits(state)) {
      const diff = Math.round(u.maxHp * pct);
      u.maxHp += diff;
      metaHeal(state, u, diff); // no-op on the dead
    }
  }

  /** Phoenix Pact and Undying Legion: who has lain there long enough gets up again, in the middle of
   *  the wave, if there is still somebody on their feet. */
  private raise(state: SimState): void {
    for (const u of this.warbandUnits(state)) {
      if (u.state !== "dead") {
        // (A Seraph has raised it.)
        if (this.lying.has(u.uid)) this.sentBack(state, u);
        continue;
      }
      const lain = (this.lying.get(u.uid) ?? 0) + 1;
      this.lying.set(u.uid, lain);
      if (this.phoenixHpPct <= 0 || lain < secToTicks(RISES_AFTER_SEC) || this.risen >= this.phoenixTimes) continue;
      this.risen++;
      this.getsUp(state, u, this.phoenixHpPct);
    }
  }

  /** Mending Aura, for as long as a wave can last. */
  private mends(u: Unit): void {
    if (this.regenPct > 0) applyEffect(u, makeEffect("regen", { source: u.uid, healPerTick: u.maxHp * this.regenPct, tickIntervalSec: 1, durationSec: ENDLESS_WAVE_HARD_CAP_SEC }));
  }

  /** Whoever is raised runs back to where it took its stand at the start, and fights on from there
   *  (the user, 2027-01-01): not where it fell, in the middle of those who killed it. */
  private getsUp(state: SimState, u: Unit, hpFrac: number): void {
    reviveUnit(state, u, hpFrac);
    this.sentBack(state, u);
  }

  private sentBack(state: SimState, u: Unit): void {
    this.lying.delete(u.uid);
    this.mends(u);
    const mark = this.stands.get(u.uid);
    if (!mark) return;
    u.post = { ...mark };
    u.runsBack = state.tick + secToTicks(RUNS_BACK_SEC);
  }

  /** There, held up too long, or fallen again: it is its own master once more. (Whoever the King has put
   *  his brand on has somewhere else to be.) */
  private back(state: SimState): void {
    for (const u of state.units) {
      if (!u.runsBack || (!u.branded && u.state !== "dead" && state.tick < u.runsBack && u.post && dist(u.pos, u.post) > 20)) continue;
      if (!u.branded) u.post = undefined;
      u.runsBack = undefined;
    }
  }

  /** (Somebody who was no help before is one with wolves about.) */
  private traits(): BandTraits {
    return { ...this.band, helpers: this.band.helpers || this.summons.length > 0 };
  }

  private reviveLowest(state: SimState, hpFrac: number): void {
    const dead = this.warbandUnits(state)
      .filter((u) => u.state === "dead")
      .sort((a, b) => (a.uid < b.uid ? -1 : 1));
    if (dead.length > 0) this.getsUp(state, dead[0], hpFrac);
  }

  /** Wave-start boons on the living warband: refresh shields, (re)apply the regen
   *  HoT, and arm the Last Breath charge. Also re-arms the units' own once-per-
   *  battle one-shots, resets the rhythm ramp and summons fresh pets. Called at
   *  the top of every wave.
   */
  private applyWaveStartBoons(state: SimState): void {
    const lastBreath = state.teamMods.player.lastBreath;

    // Ascendant: the compounding tick. Applied every wave, so owning it raises
    // the warband's growth RATE rather than its level — but only until it has
    // paid out `ascendantCapPct` in total. After that the tick is a no-op and the
    // warband is finished growing while the horde is not, which is exactly how an
    // endless run is guaranteed to end now that the curve itself is gentle.
    if (this.ascendantPerWave > 0) {
      const grant = Math.min(
        this.ascendantPerWave,
        this.ascendantCapPct - this.ascendantAccruedPct
      );
      if (grant > 0) {
        this.ascendantAccruedPct += grant;
        this.applyMaxHp(state, grant);
        foldTeamMod(state.teamMods.player, "dmgMult", grant);
      }
    }
    // Warlord's Horn re-arms the commander's spell; MatchController reads this.
    if (this.spellRechargeOwned) this.spellRearmPending = true;
    // Fresh per-wave ramps for Siege Train / Soul Harvest.
    state.teamMods.player.siegeBonus = 0;
    state.teamMods.player.killStackBonus = 0;

    for (const u of this.warbandUnits(state)) {
      if (u.state === "dead") continue;
      if (lastBreath) u.cheatDeathReady = true;
      // Each wave is a fresh fight: re-arm the once-per-battle one-shots — the
      // death-cheats (Vanish / Second Wind / Last Stand), the Phasecloak item's
      // one-time stealth, the Seraph's Resurrection, and the Ambush opener
      // (flag is only ever set for ability "ambush"; re-arming includes its
      // opening stealth, like onSpawn).
      u.vanishUsed = false;
      u.secondWindUsed = false;
      u.lastStandUsed = false;
      u.stealthTriggerUsed = false;
      u.resurrectionUsed = false;
      if (u.raised) u.raised.spent = {};
      // Fresh Bounty Hunter allowance, measured against this wave's opening max HP.
      u.bountyWaveGain = 0;
      u.bountyBaseHp = u.maxHp;
      // The RUN-total allowance is latched once, at the first wave, and never
      // refreshed — that is the whole point of it (see BOUNTY_TOTAL_CAP_FRAC).
      if (u.bountyRunBase === 0) u.bountyRunBase = u.maxHp;
      if (u.ability === "ambush") {
        u.ambushReady = true;
        applyEffect(
          u,
          makeEffect("stealth", { source: u.uid, durationSec: ENDLESS_WAVE_TIME_SEC })
        );
      }
      if (this.shieldPct > 0) {
        u.shieldHp = Math.max(u.shieldHp, Math.round(u.maxHp * this.shieldPct));
        u.shieldHpMax = Math.max(u.shieldHpMax, u.shieldHp);
      }
      this.mends(u);
    }
    // Fresh rhythm ramp for the new wave.
    this.rhythmTicks = 0;
    if (this.rhythmActive) state.teamMods.player.rhythmBonus = 0;
    this.spawnPets(state);
  }

  /** The companions of this wave (Kennel Master's wolves, War Machine's turrets). Whoever of them
   *  still stands goes on, mended and as strong as the warband has grown; for each that fell another
   *  comes. A wolf where the warband takes its stand at the start, a turret in its crate beside one
   *  of them, as an Engineer's - only that these roll along with everybody (user, 2027-01-01). */
  private spawnPets(state: SimState): void {
    if (this.summons.length === 0) return;
    state.units = state.units.filter((u) => !this.petUids.has(u.uid) || u.state !== "dead");
    const here = state.units.filter((u) => this.petUids.has(u.uid));
    this.petUids = new Set(here.map((u) => u.uid));
    const band = this.warbandUnits(state), up = band.filter((u) => u.state !== "dead");
    const mean = (f: (u: Unit) => number): number => band.reduce((s, u) => s + f(u), 0) / Math.max(1, band.length);
    const [life, blows] = [mean((u) => u.maxHp), mean((u) => u.damage / u.attackSpeed)];
    const more = 1 + state.teamMods.player.summonStatPct;
    let n = 0;
    for (const order of this.summons) {
      const pet = PET[order.defId];
      for (let i = 0; i < order.count; i++, n++) {
        const k = here.findIndex((u) => u.defId === order.defId);
        const unit = k >= 0 ? here.splice(k, 1)[0] : createUnit(order.defId, "player", pet.drops && up.length ? beside(up[i % up.length].pos, n) : this.startPlace(n));
        unit.maxHp = unit.hp = Math.round(life * pet.life * more);
        unit.damage = Math.max(1, Math.round(blows * unit.attackSpeed * pet.blow * more));
        if (this.petUids.has(unit.uid)) continue;
        unit.boonPet = true;
        if (pet.drops) {
          unit.forged = true;
          unit.moveSpeed = pet.drops;
        }
        getKit(order.defId)?.onSpawn?.(unit);
        state.units.push(unit);
        this.petUids.add(unit.uid);
      }
    }
  }

  /** Beside where one of the band took its stand at the start. */
  private startPlace(n: number): Vec2 {
    const marks = [...this.stands.values()];
    return beside(marks[n % Math.max(1, marks.length)] ?? { x: FIELD_WIDTH / 2, y: FIELD_HEIGHT - 120 }, n);
  }

  // -- Helpers ----------------------------------------------------------------

  private captureWarband(state: SimState): void {
    for (const u of state.units) {
      if (u.team !== "player") continue;
      this.stands.set(u.uid, { ...u.pos });
      this.band[u.range > 80 ? "ranged" : "melee"] = true;
      if (getUnitDef(u.defId).school === "magic") this.band.magic = true;
      if (CALLERS.has(u.defId) || broughtBy(u.defId, u.raised?.to).length > 0) this.band.helpers = true;
    }
    this.warbandUids = new Set(
      state.units.filter((u) => u.team === "player").map((u) => u.uid)
    );
  }

  private warbandUnits(state: SimState): Unit[] {
    const uids = this.warbandUids;
    if (!uids) return [];
    return state.units.filter((u) => uids.has(u.uid));
  }

  /** Enemies on the field or on their way to it. */
  private enemiesAlive(state: SimState): number {
    return (
      state.arrivals.length +
      state.units.filter((u) => u.team === "enemy" && u.state !== "dead").length
    );
  }

  private pruneDeadEnemies(state: SimState): void {
    for (const u of state.units) {
      if (u.team === "enemy" && u.state === "dead" && !u.growth) this.slainLog.push(u.defId);
    }
    state.units = state.units.filter(
      (u) => !(u.team === "enemy" && u.state === "dead")
    );
  }

  private spawnMonster(state: SimState, defId: string): void {
    const x = this.rng.float(60, FIELD_WIDTH - 60);
    const unit = createUnit(defId, "enemy", { x, y: SPAWN_Y });
    const kind = endlessWaveKind(this.wave);
    const tough = endlessWaveToughness(this.wave), big = endlessBigOneMult(this.wave), part = kind === "fodder" ? ENDLESS_EACH : { hp: big, dmg: big };
    harden(unit, { hp: tough.shownHpMult * part.hp, dmg: endlessWaveStatMultipliers(this.wave).dmg * part.dmg, taken: tough.damageTakenMult });
    // The difficulty this wave belongs to decides which big moves they have.
    const { tier } = endlessStage(this.wave);
    if (kind !== "fodder") strengthen(unit, tier);
    if (kind === "boss") unit.bossTier = tier;
    if (kind === "rare") sendAsRare(unit, tier);
    sendIn(state, unit, x);
    if (kind === "boss" && state.twists.includes("bodyguards")) sendEndlessGuards(state, unit, dungeonForCycle(this.rotation, endlessCycle(this.wave)));
    this.bestiary.add(defId);
    this.spawnCooldown = secToTicks(ENDLESS_GROUP_GAP_SEC);
  }

  private setBanner(state: SimState, kind: WaveBanner["kind"], name: string): void {
    state.waveBanner = { kind, name, ticks: secToTicks(BOSS_BANNER_SEC) };
  }
}

/** Fold a boon's team modifier into the player's mod set (multiplicative, so
 *  repeats stack). `value` is the buff magnitude; each field knows its direction. */
function foldTeamMod(mods: TeamMods, field: TeamModField, value: number): void {
  const how = FOLDS[field];
  if (how === "sum") mods[field] += value;
  else mods[field] *= how === "up" ? 1 + value : how === "down" ? 1 - value : 1 / (1 + value);
}

function toOffer(id: string, copiesOwned: number): BoonOffer {
  const b = BOONS[id];
  const maxRank = boonMaxStacks(b);
  return {
    id,
    name: b.name,
    rarity: b.rarity,
    description: boonDescription(id, boonStackStep(b, copiesOwned)),
    // Clamped because Second Chance is force-offered and deliberately repeatable,
    // so its copy count can outrun its (nominal) single rank.
    rank: Math.min(copiesOwned + 1, maxRank),
    maxRank,
  };
}
