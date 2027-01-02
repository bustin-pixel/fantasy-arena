// Endless mode — the survival wave loop + warband boons. Determinism (a run is a
// pure function of seed + deployments + pick indices), the frozen intermission,
// the 5-wave boss cadence, and that team-mod boons survive kits that recompute
// unit stats every tick. Headless like the rest of the engine specs.
import { describe, it, expect } from "vitest";
import {
  MatchController,
  REROLL_ACTION,
  SKIP_ACTION,
} from "@/engine/MatchController";
import {
  BOUNTY_WAVE_CAP_FRAC,
  metaHeal,
  reviveUnit,
  stepSimulation,
} from "@/engine/CombatSystem";
import { battleState, place, makeDummy, digest } from "./helpers";
import { entranceOf } from "@/engine/SummonFx";
import { secToTicks } from "@/utils/constants";
import { RNG } from "@/utils/rng";
import {
  BOONS,
  boonMaxStacks,
  boonRarityWeights,
  boonSlotsUsed,
  boonStackFraction,
  boonStackStep,
  ENDLESS_MYTHIC_WAVE,
  boonDescription,
  boonStackSummary,
  EXECUTE_BELOW,
  LAST_STAND_BELOW,
  rollBoonOffers,
  SWEEP_EVERY,
  type BandTraits,
} from "@/data/boons";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import {
  BOUNTY_TOTAL_CAP_FRAC,
  ENDLESS_FINAL_WAVE,
  ENDLESS_MIN_DAMAGE_TAKEN,
  ENDLESS_MOMENTUM_MAX,
  ENDLESS_MOMENTUM_PER_WAVE,
  ENDLESS_RARE_POOL,
  endlessFodder,
  endlessPauses,
  endlessRiftFloor,
  endlessStage,
  endlessStep,
  endlessWaveGrowthRate,
  endlessWaveKind,
  ENDLESS_STALL_TIME_SEC,
  endlessWaveStatMultipliers,
  endlessWaveToughness,
  ENDLESS_EACH,
  ENDLESS_ENEMY_ACTIVE_DEEP,
  endlessEnemyActive,
  endlessGroup,
  endlessWaveStatMultipliers as hardness,
  endlessWaveToughness as toughness,
} from "@/data/endless";
import { getUnitDef } from "@/data/units";

const DECK = ["ogre", "knight", "berserker", "archer"];
/** As grown as whoever has beaten the story on Normal, and a little more. */
const RUN = { mode: "endless" as const, unitLevels: Object.fromEntries(DECK.map((id) => [id, 50])) };
/** A warband that can use every boon there is. */
const ALL: BandTraits = { spell: true, magic: true, melee: true, ranged: true, helpers: true };

/** Drive a full endless run, answering each intermission via `choose`. Records the
 *  banner kinds seen per wave and guards the never-victory / reserves invariants. */
function drive(
  seed: number,
  choose: (mc: MatchController) => number,
  tickCap = 40000
): {
  mc: MatchController;
  wave: number;
  phase: string;
  bannersByWave: Map<number, Set<string>>;
  reservesEverZero: boolean;
} {
  const mc = new MatchController(seed, DECK, [], RUN);
  const bannersByWave = new Map<number, Set<string>>();
  let reservesEverZero = false;
  let guard = 0;
  // The loop exits the moment phase leaves battle/deployment, so if a "victory"
  // ever fired the returned `phase` would be it — that's the invariant assertion.
  while (
    mc.phase !== "defeat" &&
    mc.phase !== "victory" &&
    mc.phase !== "draw" &&
    guard < tickCap
  ) {
    mc.tick();
    guard++;
    const st = mc.endlessStatus();
    if (st && mc.state.phase === "battle" && !st.intermission) {
      // While enemies are on the field the reserve sentinel must stay ≥ 1, or the
      // win check (enemies gone AND reserves ≤ 0) could misfire as a "victory".
      const enemiesAlive = mc.state.units.filter(
        (u) => u.team === "enemy" && u.state !== "dead"
      ).length;
      if (enemiesAlive > 0 && mc.state.enemyReserves <= 0) reservesEverZero = true;
    }
    if (st && mc.state.waveBanner) {
      const set = bannersByWave.get(st.wave) ?? new Set<string>();
      set.add(mc.state.waveBanner.kind);
      bannersByWave.set(st.wave, set);
    }
    if (st?.intermission) mc.pickBoon(choose(mc));
  }
  return {
    mc,
    wave: mc.wavesSurvived(),
    phase: mc.phase,
    bannersByWave,
    reservesEverZero,
  };
}

/** Drive with the warband topped up to full each tick (god mode) so the run
 *  reliably reaches the boss wave regardless of balance — the point is to observe
 *  the wave cadence + banner wiring, not to measure difficulty. */
function driveGodMode(
  seed: number,
  tickCap = 20000
): {
  mc: MatchController;
  bannersByWave: Map<number, Set<string>>;
  phase: string;
  reservesEverZero: boolean;
  maxWave: number;
} {
  const mc = new MatchController(seed, DECK, [], RUN);
  const bannersByWave = new Map<number, Set<string>>();
  let reservesEverZero = false;
  let maxWave = 0;
  let guard = 0;
  while (
    mc.phase !== "defeat" &&
    mc.phase !== "victory" &&
    mc.phase !== "draw" &&
    guard < tickCap
  ) {
    mc.tick();
    guard++;
    for (const u of mc.state.units) {
      if (u.team === "player" && u.state !== "dead") metaHeal(mc.state, u, u.maxHp);
    }
    const st = mc.endlessStatus();
    if (st) {
      maxWave = Math.max(maxWave, st.wave);
      if (mc.state.phase === "battle" && !st.intermission) {
        const enemiesAlive = mc.state.units.filter(
          (u) => u.team === "enemy" && u.state !== "dead"
        ).length;
        if (enemiesAlive > 0 && mc.state.enemyReserves <= 0) reservesEverZero = true;
      }
      if (mc.state.waveBanner) {
        const set = bannersByWave.get(st.wave) ?? new Set<string>();
        set.add(mc.state.waveBanner.kind);
        bannersByWave.set(st.wave, set);
      }
      if (st.intermission) mc.pickBoon(0);
    }
    if (maxWave >= 6) break; // enough waves to cover the first full cycle
  }
  return { mc, bannersByWave, phase: mc.phase, reservesEverZero, maxWave };
}

describe("endless — slay-quest kill tally", () => {
  it("the run ledger records every kill (multiset), not just distinct types", () => {
    // God-mode reliably clears the first 6-wave cycle, killing many repeating
    // fodder. slain must carry duplicates so a slay bounty counts each kill —
    // the same defect as the dungeon "Slay 18× Spore Pod" +1/run report.
    const { mc } = driveGodMode(4242);
    const led = mc.endlessLedger()!;
    expect(led.slain.length).toBeGreaterThan(new Set(led.slain).size);
  });
});

describe("endless — determinism", () => {
  it("same seed + same pick sequence => byte-identical end state", () => {
    const a = drive(4242, () => 0, 6000);
    const b = drive(4242, () => 0, 6000);
    expect(digest(b.mc.state)).toBe(digest(a.mc.state));
    expect(b.wave).toBe(a.wave);
  });

  it("the offer sequence is deterministic from the seed", () => {
    const firstOffers = (seed: number): string[] => {
      const mc = new MatchController(seed, DECK, [], RUN);
      for (let i = 0; i < 8000; i++) {
        mc.tick();
        const st = mc.endlessStatus();
        if (st?.intermission) return st.intermission.offers.map((o) => o.id);
      }
      return [];
    };
    const offers = firstOffers(4242);
    expect(offers.length).toBe(3);
    expect(new Set(offers).size).toBe(3); // distinct slots
    expect(firstOffers(4242)).toEqual(offers);
  });

  it("different pick choices diverge the run", () => {
    const a = drive(4242, () => 0, 6000);
    const b = drive(4242, () => 1, 6000);
    expect(digest(b.mc.state)).not.toBe(digest(a.mc.state));
  });
});

describe("endless — reroll + skip determinism", () => {
  /** Drive a run answering each intermission from a scripted ACTION log, using
   *  the same sentinels the real input log uses: >=0 pick, -1 reroll, -2 skip. */
  function driveActions(seed: number, actions: number[], tickCap = 8000) {
    const mc = new MatchController(seed, DECK, [], RUN);
    let i = 0;
    let guard = 0;
    while (
      mc.phase !== "defeat" &&
      mc.phase !== "victory" &&
      guard < tickCap
    ) {
      mc.tick();
      guard++;
      if (mc.endlessStatus()?.intermission) {
        const a = actions[i % actions.length];
        i++;
        if (a === REROLL_ACTION) {
          // A refused reroll must not leave the run stuck in the intermission.
          if (!mc.rerollBoons()) mc.pickBoon(0);
        } else if (a === SKIP_ACTION) {
          mc.skipBoon();
        } else {
          mc.pickBoon(a);
        }
      }
    }
    return mc;
  }

  it("same seed + same mixed action log => byte-identical end state", () => {
    const log = [0, REROLL_ACTION, 2, SKIP_ACTION, 1, REROLL_ACTION, 0];
    const a = driveActions(4242, log);
    const b = driveActions(4242, log);
    expect(digest(b.state)).toBe(digest(a.state));
  });

  it("a reroll diverges the run from the same log without one", () => {
    const withReroll = driveActions(4242, [0, REROLL_ACTION, 0]);
    const without = driveActions(4242, [0, 0, 0]);
    expect(digest(withReroll.state)).not.toBe(digest(without.state));
  });

  it("rerolls are finite, and a REFUSED reroll consumes no randomness", () => {
    // The sneaky failure mode: if a refused reroll still drew from the stream,
    // a run that merely ATTEMPTED one would diverge from one that never tried.
    const drainThenPick = (seed: number, attempt: boolean) => {
      const mc = new MatchController(seed, DECK, [], RUN);
      let guard = 0;
      let spent = false;
      while (mc.phase !== "defeat" && guard < 8000) {
        mc.tick();
        guard++;
        if (mc.endlessStatus()?.intermission) {
          if (!spent) {
            // Burn every banked reroll at the first intermission.
            while (mc.rerollBoons()) { /* drain */ }
            expect(mc.endlessStatus()!.rerollsLeft).toBe(0);
            // Now the contested call: attempt one more (must be refused).
            if (attempt) expect(mc.rerollBoons()).toBe(false);
            spent = true;
          }
          mc.pickBoon(0);
        }
      }
      return digest(mc.state);
    };
    expect(drainThenPick(99, true)).toBe(drainThenPick(99, false));
  });

  it("skipping heals the warband instead of granting a boon", () => {
    const mc = new MatchController(777, DECK, [], RUN);
    let guard = 0;
    while (guard < 8000 && !mc.endlessStatus()?.intermission) {
      mc.tick();
      guard++;
    }
    expect(mc.endlessStatus()?.intermission).toBeTruthy();
    // Wound the warband so the skip heal is observable.
    const band = mc.state.units.filter(
      (u) => u.team === "player" && u.state !== "dead"
    );
    for (const u of band) u.hp = Math.max(1, Math.round(u.maxHp * 0.2));
    const before = band.map((u) => u.hp);
    const picksBefore = mc.endlessStatus()!.boonsPicked.length;

    expect(mc.skipBoon()).toBe(true);
    // No boon was banked, and everyone is healthier.
    expect(mc.endlessStatus()!.boonsPicked.length).toBe(picksBefore);
    band.forEach((u, i) => expect(u.hp).toBeGreaterThan(before[i]));
  });
});

describe("endless — frozen intermission", () => {
  it("ticking during an intermission does not advance the sim", () => {
    const mc = new MatchController(777, DECK, [], RUN);
    let guard = 0;
    while (guard < 8000 && !mc.endlessStatus()?.intermission) {
      mc.tick();
      guard++;
    }
    expect(mc.endlessStatus()?.intermission).toBeTruthy();
    const before = digest(mc.state);
    for (let i = 0; i < 60; i++) mc.tick();
    expect(digest(mc.state)).toBe(before);
  });
});

describe("endless — cadence + win-condition safety", () => {
  it("rare telegraphs on wave 3, boss on wave 5; never a mid-run victory", () => {
    const run = driveGodMode(4242);

    // God mode guarantees we reach the first boss wave, so the cadence is exercised.
    expect(run.maxWave).toBeGreaterThanOrEqual(6);
    // An endless run must never resolve to a victory, and enemyReserves stays ≥ 1
    // while a wave is live so the win check can't fire between waves.
    expect(run.phase).not.toBe("victory");
    expect(run.reservesEverZero).toBe(false);

    // Fodder waves announce "Wave N"; wave 3 telegraphs a rare, wave 5 a boss.
    expect(run.bannersByWave.get(1)).toContain("wave");
    expect(run.bannersByWave.get(3)).toContain("rare");
    expect(run.bannersByWave.get(5)).toContain("boss");
  });

  it("a plain run is playable and ends in defeat (no crash / hang)", () => {
    const run = drive(4242, () => 0, 40000);
    expect(run.phase).toBe("defeat");
    expect(run.wave).toBeGreaterThanOrEqual(2);
  });

  it("endless monsters stay level 1 (dungeon monster levels never apply here)", () => {
    // Endless borrows dungeon pools per cycle but its own wave curve is the sole
    // difficulty driver — Dungeon.levels must not leak into its spawns.
    const mc = new MatchController(4242, DECK, [], RUN);
    let sawEnemy = false;
    let leveledEnemy: string | null = null;
    let guard = 0;
    while (
      mc.phase !== "defeat" &&
      mc.phase !== "victory" &&
      mc.phase !== "draw" &&
      guard < 8000
    ) {
      mc.tick();
      guard++;
      const st = mc.endlessStatus();
      if (st?.intermission) mc.pickBoon(0);
      for (const u of mc.state.units) {
        if (u.team !== "enemy") continue;
        sawEnemy = true;
        if (u.level !== 1 && leveledEnemy === null) {
          leveledEnemy = `${u.defId} Lv ${u.level}`;
        }
      }
    }
    expect(sawEnemy).toBe(true);
    expect(leveledEnemy).toBeNull();
  });

  it("every dungeon boss and every rare resolve to a real unit def", () => {
    for (const id of DUNGEON_IDS) {
      const boss = getDungeon(id).tiers[0].boss;
      expect(() => getUnitDef(boss)).not.toThrow();
    }
    for (const rare of ENDLESS_RARE_POOL) {
      expect(() => getUnitDef(rare)).not.toThrow();
    }
  });
});

describe("endless — boon correctness", () => {
  it("team dmg mult scales a Berserker's hit despite its per-tick stat recompute", () => {
    const firstHit = (dmgMult: number): number => {
      const s = battleState(9);
      s.teamMods.player.dmgMult = dmgMult;
      place(s, "berserker", "player", 200, 300);
      const dummy = makeDummy(place(s, "skeleton", "enemy", 200, 350));
      const start = dummy.hp;
      let guard = 0;
      while (dummy.hp === start && guard < 200) {
        stepSimulation(s);
        guard++;
      }
      return start - dummy.hp;
    };
    const base = firstHit(1);
    expect(base).toBeGreaterThan(0);
    // Berserker recomputes unit.damage each tick from its def; the team mult still
    // lands because it's read at the damage funnel, not stored on the unit.
    expect(firstHit(2)).toBe(base * 2);
  });

  it("team damage-taken mult reduces incoming damage", () => {
    const taken = (mult: number): number => {
      const s = battleState(10);
      s.teamMods.player.damageTakenMult = mult;
      const victim = place(s, "knight", "player", 200, 350);
      victim.moveSpeed = 0;
      const attacker = place(s, "berserker", "enemy", 200, 300);
      attacker.moveSpeed = 0;
      const start = victim.hp;
      let guard = 0;
      while (victim.hp === start && guard < 200) {
        stepSimulation(s);
        guard++;
      }
      return start - victim.hp;
    };
    const full = taken(1);
    const halved = taken(0.5);
    expect(full).toBeGreaterThan(0);
    expect(halved).toBeLessThan(full);
  });

  it("reviveUnit brings a dead unit back at a fraction of max HP", () => {
    const s = battleState(1);
    const u = place(s, "knight", "player", 100, 100);
    u.state = "dead";
    u.hp = 0;
    reviveUnit(s, u, 0.5);
    expect(u.state).toBe("idle");
    expect(u.hp).toBe(Math.round(u.maxHp * 0.5));
  });

  it("metaHeal clamps to maxHp and no-ops on the dead", () => {
    const s = battleState(1);
    const u = place(s, "knight", "player", 100, 100);
    u.hp = 10;
    metaHeal(s, u, 5);
    expect(u.hp).toBe(15);
    metaHeal(s, u, 99999);
    expect(u.hp).toBe(u.maxHp);
    const dead = place(s, "skeleton", "enemy", 50, 50);
    dead.state = "dead";
    dead.hp = 0;
    metaHeal(s, dead, 100);
    expect(dead.hp).toBe(0);
  });
});

describe("endless — boon offer gating", () => {
  it("revive is offered only when a warband unit is dead; slots stay distinct", () => {
    const noDead = rollBoonOffers(3, new RNG(5), false);
    expect(noDead).not.toContain("second_chance");
    expect(noDead.length).toBe(3);
    expect(new Set(noDead).size).toBe(3);

    const withDead = rollBoonOffers(3, new RNG(5), true);
    expect(withDead).toContain("second_chance");
    expect(withDead.length).toBe(3);
    expect(new Set(withDead).size).toBe(3);
  });

  it("rarity odds keep improving with depth instead of freezing at wave 11", () => {
    // They used to freeze at wave 11: a wave-40 offer had the same odds as a
    // wave-11 one, so the player's rate of gain stopped improving exactly where
    // the horde's started accelerating.
    expect(boonRarityWeights(40).epic).toBeGreaterThan(
      boonRarityWeights(11).epic
    );
    expect(boonRarityWeights(40).common).toBeLessThan(
      boonRarityWeights(11).common
    );
    // Wave 11 itself is unchanged, so nothing below it regresses.
    expect(boonRarityWeights(11)).toEqual({
      common: 45,
      rare: 38,
      epic: 17,
      legendary: 0,
      mythic: 0,
    });
    // The five always total exactly 100, stay non-negative, and the deep-tier
    // share never goes backwards — that last one is the actual contract, and a
    // clamped (rather than proportionally squeezed) common floor used to break
    // it right at the cap boundary.
    let prevDeepShare = -1;
    for (let w = 1; w <= 120; w++) {
      const t = boonRarityWeights(w);
      expect(
        Math.min(t.common, t.rare, t.epic, t.legendary, t.mythic)
      ).toBeGreaterThanOrEqual(0);
      expect(
        t.common + t.rare + t.epic + t.legendary + t.mythic
      ).toBeCloseTo(100, 6);
      const deepShare = t.epic + t.legendary + t.mythic;
      expect(deepShare).toBeGreaterThanOrEqual(prevDeepShare - 1e-9);
      prevDeepShare = deepShare;
    }
  });

  it("mythic is the rarest tier and never appears before its wave gate", () => {
    // It must be strictly thinner than legendary wherever both exist, or it
    // isn't really the top tier — and absent entirely before the gate.
    expect(boonRarityWeights(ENDLESS_MYTHIC_WAVE - 1).mythic).toBe(0);
    for (const w of [40, 55, 80, 120]) {
      const t = boonRarityWeights(w);
      expect(t.mythic).toBeGreaterThan(0);
      expect(t.mythic).toBeLessThan(t.legendary);
    }
    const mythics = Object.values(BOONS)
      .filter((b) => b.rarity === "mythic")
      .map((b) => b.id);
    expect(mythics.length).toBeGreaterThan(0);
    for (let seed = 1; seed <= 60; seed++) {
      const early = rollBoonOffers(30, new RNG(seed), false, [], ALL);
      for (const id of early) expect(mythics).not.toContain(id);
    }
    let sawMythic = false;
    for (let seed = 1; seed <= 400 && !sawMythic; seed++) {
      sawMythic = rollBoonOffers(60, new RNG(seed), false, [], ALL).some(
        (id) => mythics.includes(id)
      );
    }
    expect(sawMythic).toBe(true);
  });

  it("legendary boons are gated out of the early pool by minWave", () => {
    const legendaries = Object.values(BOONS)
      .filter((b) => b.rarity === "legendary")
      .map((b) => b.id);
    expect(legendaries.length).toBeGreaterThan(0);
    for (let seed = 1; seed <= 60; seed++) {
      for (const id of rollBoonOffers(10, new RNG(seed), false, [], ALL)) {
        expect(legendaries).not.toContain(id);
      }
    }
    // …and they do show up deep.
    let sawMythic = false;
    for (let seed = 1; seed <= 200 && !sawMythic; seed++) {
      sawMythic = rollBoonOffers(45, new RNG(seed), false, [], ALL).some(
        (id) => legendaries.includes(id)
      );
    }
    expect(sawMythic).toBe(true);
  });

  it("Warlord's Horn is never offered without a battle spell to recharge", () => {
    for (let seed = 1; seed <= 120; seed++) {
      const noSpell = rollBoonOffers(45, new RNG(seed), false, [], { ...ALL, spell: false });
      expect(noSpell).not.toContain("warlords_horn");
    }
    let sawHorn = false;
    for (let seed = 1; seed <= 400 && !sawHorn; seed++) {
      sawHorn = rollBoonOffers(45, new RNG(seed), false, [], ALL).includes(
        "warlords_horn"
      );
    }
    expect(sawHorn).toBe(true);
  });

  it("owned unique boons leave the offer pool; unfinished ranks stay", () => {
    // A second copy of a unique boon (Momentum, Overkill, …) is a no-op, so it
    // must never be re-offered. A RANKED boon may repeat until it completes.
    // DERIVED from the data rather than hardcoded, so adding a unique can't
    // silently under-test.
    const uniques = Object.values(BOONS)
      .filter(
        (b) =>
          boonMaxStacks(b) === 1 && b.offerIf == null && !b.needs && (b.minWave ?? 0) <= 12
      )
      .map((b) => b.id);
    expect(uniques.length).toBeGreaterThan(0);
    for (let seed = 1; seed <= 40; seed++) {
      const offers = rollBoonOffers(12, new RNG(seed), false, uniques);
      for (const id of offers) expect(uniques).not.toContain(id);
    }
    // Sanity: with nothing owned, uniques CAN appear (find at least one).
    let sawUnique = false;
    for (let seed = 1; seed <= 40 && !sawUnique; seed++) {
      sawUnique = rollBoonOffers(12, new RNG(seed), false).some((id) =>
        uniques.includes(id)
      );
    }
    expect(sawUnique).toBe(true);
  });

  it("a boon leaves the pool for good once all its ranks are bought", () => {
    // The load-bearing half of the bounded-economy argument: every boon finishes.
    const ranked = Object.values(BOONS).find(
      (b) => boonMaxStacks(b) === 3 && (b.minWave ?? 0) <= 12
    );
    expect(ranked).toBeDefined();
    const id = ranked!.id;
    // One short of complete it is still offerable…
    const partial = Array(boonMaxStacks(ranked!) - 1).fill(id);
    let sawPartial = false;
    for (let seed = 1; seed <= 200 && !sawPartial; seed++) {
      sawPartial = rollBoonOffers(12, new RNG(seed), false, partial).includes(id);
    }
    expect(sawPartial).toBe(true);
    // …and completed it is gone, at any depth.
    const complete = Array(boonMaxStacks(ranked!)).fill(id);
    for (let seed = 1; seed <= 200; seed++) {
      expect(rollBoonOffers(12, new RNG(seed), false, complete)).not.toContain(id);
      expect(rollBoonOffers(70, new RNG(seed), false, complete, ALL)).not.toContain(id);
    }
  });

  it("ranks buy ascending shares of the headline and complete at exactly 100%", () => {
    for (const boon of Object.values(BOONS)) {
      const max = boonMaxStacks(boon);
      let cum = 0;
      let prev = 0;
      for (let i = 0; i < max; i++) {
        const step = boonStackStep(boon, i);
        expect(step.frac).toBeGreaterThan(0);
        // "Starts small": no rank ever adds less than the one before it.
        expect(step.frac).toBeGreaterThanOrEqual(prev - 1e-9);
        expect(step.cumBefore).toBeCloseTo(cum, 9);
        cum += step.frac;
        expect(step.cumAfter).toBeCloseTo(cum, 9);
        prev = step.frac;
      }
      // The whole headline, never more — this is the cap the curve relies on.
      expect(cum).toBeCloseTo(1, 9);
      expect(boonStackFraction(boon, max)).toBeCloseTo(1, 9);
    }
  });
});

describe("endless — exclusive legendary/mythic tier slots", () => {
  const idsOfRarity = (r: string) =>
    Object.values(BOONS)
      .filter((b) => b.rarity === r)
      .map((b) => b.id);

  it("taking a legendary closes the whole legendary tier, mythic untouched", () => {
    // Deliberately uses ASCENDANT — a boon that used to be freely stackable — so
    // this pins the rule as "the rarity slot is spent", not merely "unique".
    const legendaries = idsOfRarity("legendary");
    const mythics = idsOfRarity("mythic");
    let sawMythic = false;
    for (let seed = 1; seed <= 200; seed++) {
      const offers = rollBoonOffers(70, new RNG(seed), false, ["ascendant"], ALL);
      for (const id of offers) expect(legendaries).not.toContain(id);
      if (offers.some((id) => mythics.includes(id))) sawMythic = true;
    }
    expect(sawMythic).toBe(true); // the other slot is still live
  });

  it("taking a mythic closes the whole mythic tier, legendary untouched", () => {
    const legendaries = idsOfRarity("legendary");
    const mythics = idsOfRarity("mythic");
    let sawLegendary = false;
    for (let seed = 1; seed <= 200; seed++) {
      const offers = rollBoonOffers(70, new RNG(seed), false, ["worldbreaker"], ALL);
      for (const id of offers) expect(mythics).not.toContain(id);
      if (offers.some((id) => legendaries.includes(id))) sawLegendary = true;
    }
    expect(sawLegendary).toBe(true);
  });

  it("a closed tier's weight is redistributed, never leaked to the flat fallback", () => {
    // THE REGRESSION THIS EXISTS FOR. Excluding a tier from the POOL alone leaves
    // its weight in the table; every roll landing there falls through to
    // rollBoonOffers' empty-candidates fallback, which draws flat across the whole
    // pool — ignoring the rarity curve, and able to deal a MYTHIC on a legendary
    // roll. With both slots spent that would be doubly wrong.
    const deep = [...idsOfRarity("legendary"), ...idsOfRarity("mythic")];
    for (let seed = 1; seed <= 300; seed++) {
      const offers = rollBoonOffers(
        80,
        new RNG(seed),
        false,
        ["ascendant", "worldbreaker"],
        ALL
      );
      expect(offers.length).toBe(3);
      expect(new Set(offers).size).toBe(3);
      for (const id of offers) expect(deep).not.toContain(id);
    }
    // And the weights themselves stay a valid distribution.
    const closed = boonRarityWeights(80, { legendary: true, mythic: true });
    expect(closed.legendary).toBe(0);
    expect(closed.mythic).toBe(0);
    expect(
      closed.common + closed.rare + closed.epic + closed.legendary + closed.mythic
    ).toBeCloseTo(100, 6);
    // Redistributed PROPORTIONALLY: the survivors keep their relative shape.
    const open = boonRarityWeights(80);
    expect(closed.epic / closed.rare).toBeCloseTo(open.epic / open.rare, 6);
    // One slot closed still leaves the other's weight alone in relative terms.
    const halfClosed = boonRarityWeights(80, { legendary: true, mythic: false });
    expect(halfClosed.legendary).toBe(0);
    expect(halfClosed.mythic).toBeGreaterThan(0);
  });

  it("the forced revive slot still fills when both deep tiers are spent", () => {
    for (let seed = 1; seed <= 60; seed++) {
      const offers = rollBoonOffers(
        80,
        new RNG(seed),
        true,
        ["ascendant", "worldbreaker"],
        ALL
      );
      expect(offers).toContain("second_chance");
      expect(offers.length).toBe(3);
      expect(new Set(offers).size).toBe(3);
    }
  });

  it("boonSlotsUsed reads the tiers off the pick log", () => {
    expect(boonSlotsUsed([])).toEqual({ legendary: false, mythic: false });
    expect(boonSlotsUsed(["hardy", "aegis"])).toEqual({
      legendary: false,
      mythic: false,
    });
    expect(boonSlotsUsed(["hardy", "siege_train"])).toEqual({
      legendary: true,
      mythic: false,
    });
    expect(boonSlotsUsed(["apotheosis", "phoenix_pact"])).toEqual({
      legendary: true,
      mythic: true,
    });
  });
});

describe("endless — the wave curve", () => {
  it("climbs with every wave, for ever", () => {
    // Strictly positive forever: this is what guarantees that a bounded warband loses in the end.
    for (const w of [1, 10, 20, 21, 40, 41, 60, 61, 99, 150, 400]) expect(endlessWaveGrowthRate(w)).toBeGreaterThan(0);
  });

  it("the multiplier climbs monotonically and never runs away", () => {
    let prev = 0;
    for (let w = 1; w <= 200; w++) {
      const m = endlessWaveStatMultipliers(w);
      expect(Number.isFinite(m.hp)).toBe(true);
      expect(m.hp).toBeGreaterThan(prev);
      expect(m.hp).toBe(m.dmg); // the axes move together, by design
      prev = m.hp;
    }
  });

  it("splits toughness into a readable bar plus mitigation, losing nothing", () => {
    // THE READABILITY COMPLAINT THIS FIXES. A maxed warband only dies once the
    // horde is ~2000x its base stats — that is measured, not chosen — and printing
    // all of it on the HP bar is what produced the unreadable deep numbers. Most
    // of it rides as mitigation instead, so the bar shrinks by two orders of
    // magnitude while the FIGHT is bit-for-bit identical.
    for (let w = 1; w <= 150; w++) {
      const t = endlessWaveToughness(w);
      const raw = endlessWaveStatMultipliers(w).hp;
      // The invariant that makes this presentation rather than balance.
      expect(t.shownHpMult / t.damageTakenMult).toBeCloseTo(raw, 6);
      expect(t.damageTakenMult).toBeGreaterThanOrEqual(ENDLESS_MIN_DAMAGE_TAKEN);
      expect(t.damageTakenMult).toBeLessThanOrEqual(1);
      expect(t.shownHpMult).toBeGreaterThanOrEqual(1);
    }
    // Wave 1 is untouched: full bar, no resistance.
    expect(endlessWaveToughness(1).shownHpMult).toBeCloseTo(1, 9);
    expect(endlessWaveToughness(1).damageTakenMult).toBeCloseTo(1, 9);
    // Around where a strong run actually ends (~77), a ~3000 HP boss reads in the
    // hundreds of thousands rather than the hundreds of millions.
    const bossAt = (w: number) => 3000 * endlessWaveToughness(w).shownHpMult;
    expect(bossAt(70)).toBeLessThan(400_000);
    expect(bossAt(ENDLESS_FINAL_WAVE)).toBeLessThan(20_000_000);
    // Integer arithmetic stays exact by a wide margin past any reachable wave
    // (2^53 is where Math.round stops being trustworthy). No sweep run has ever
    // passed ~125; this holds to 150 with orders of magnitude to spare.
    expect(bossAt(150)).toBeLessThan(2 ** 53 / 1000);
  });

});

describe("endless — once-per-battle passives re-arm each wave", () => {
  it("spent one-shots reset and Ambush re-stealths when the next wave opens", () => {
    const mc = new MatchController(
      321,
      ["ogre", "assassin", "berserker", "archer"],
      [],
      { mode: "endless" }
    );
    let guard = 0;
    while (guard < 12000 && !mc.endlessStatus()?.intermission) {
      mc.tick();
      guard++;
      // God-mode heal so the whole warband reliably survives to the intermission.
      for (const u of mc.state.units) {
        if (u.team === "player" && u.state !== "dead") metaHeal(mc.state, u, u.maxHp);
      }
    }
    expect(mc.endlessStatus()?.intermission).toBeTruthy();

    // Mark every one-shot as spent, as a long wave would have.
    const warband = mc.state.units.filter((u) => u.team === "player");
    const assassin = warband.find((u) => u.defId === "assassin")!;
    for (const u of warband) {
      u.vanishUsed = true;
      u.secondWindUsed = true;
      u.lastStandUsed = true;
      u.stealthTriggerUsed = true;
      u.resurrectionUsed = true; // the Seraph's once-per-battle rez
      u.ambushReady = false;
    }
    assassin.effects = assassin.effects.filter((e) => e.type !== "stealth");

    mc.pickBoon(0); // next wave opens -> wave-start prep runs

    for (const u of warband) {
      expect(u.vanishUsed).toBe(false);
      expect(u.secondWindUsed).toBe(false);
      expect(u.lastStandUsed).toBe(false);
      expect(u.stealthTriggerUsed).toBe(false);
      expect(u.resurrectionUsed).toBe(false);
    }
    // Ambush re-arms only on the assassin (flag + fresh opening stealth).
    expect(assassin.ambushReady).toBe(true);
    expect(assassin.effects.some((e) => e.type === "stealth")).toBe(true);
    const ogre = warband.find((u) => u.defId === "ogre")!;
    expect(ogre.ambushReady).toBe(false);
  });
});

describe("endless — the wave-100 capstone", () => {
  /** Drive to a target wave by fiat: top the warband up AND fell every monster
   *  the instant it lands. Plain god-mode healing is NOT enough to get here —
   *  taking the first offered boon every time leaves the warband unable to
   *  out-damage a wave-88 horde, and the stall detector correctly ends the run.
   *  That's the balance working, but it makes it useless as a way to reach the
   *  capstone, so this harness removes the fight entirely and tests only the
   *  capstone plumbing. */
  function driveToWave(seed: number, target: number) {
    const mc = new MatchController(seed, DECK, [], RUN);
    let guard = 0;
    while (
      mc.phase !== "defeat" &&
      mc.phase !== "victory" &&
      guard < 400_000 &&
      mc.wavesSurvived() < target
    ) {
      mc.tick();
      guard++;
      hurry(mc);
      // Stop AT the target intermission rather than answering it — otherwise
      // the pick advances to the next wave and the choice beat is missed.
      const inter = mc.endlessStatus()?.intermission;
      if (inter) {
        if (mc.wavesSurvived() >= target) break;
        if (inter.offers.length > 0) mc.pickBoon(0);
        else mc.skipBoon();
      }
    }
    return mc;
  }

  it("finishing is refused before the capstone falls", () => {
    const mc = new MatchController(4242, DECK, [], RUN);
    expect(mc.finishEndless()).toBe(false); // not even in an intermission
    let guard = 0;
    while (guard < 8000 && !mc.endlessStatus()?.intermission) {
      mc.tick();
      guard++;
    }
    expect(mc.endlessStatus()?.intermission).toBeTruthy();
    // In an intermission, but nowhere near wave 100.
    expect(mc.finishEndless()).toBe(false);
    expect(mc.phase).not.toBe("victory");
  });

  it("the reserve sentinel stays pinned at 1 even after the capstone", () => {
    // The mid-run protection must hold by CONSTRUCTION, not by tuning: an empty
    // field between waves must never be readable as a win, at any wave number.
    const mc = driveToWave(4242, ENDLESS_FINAL_WAVE);
    expect(mc.wavesSurvived()).toBeGreaterThanOrEqual(ENDLESS_FINAL_WAVE);
    expect(mc.state.enemyReserves).toBe(1);
    // Reaching wave 100 does NOT auto-win — the player still chooses.
    expect(mc.phase).not.toBe("victory");
  });

  it("clearing the capstone offers the choice, and claiming it wins the run", () => {
    const mc = driveToWave(4242, ENDLESS_FINAL_WAVE);
    const st = mc.endlessStatus()!;
    expect(st.completedFinalWave).toBe(true);
    expect(st.atFinalWaveChoice).toBe(true);
    expect(mc.finishEndless()).toBe(true);
    expect(mc.phase).toBe("victory"); // the only victory endless can produce
    expect(mc.wavesSurvived()).toBe(ENDLESS_FINAL_WAVE);
  });

  it("declining lets the run continue past 100, still flagged as completed", () => {
    const mc = driveToWave(4242, ENDLESS_FINAL_WAVE);
    expect(mc.endlessStatus()!.atFinalWaveChoice).toBe(true);
    // Press on instead of claiming. A run this deep has completed the whole boon
    // pool, so "press on" is the heal rather than a pick — either way the wave
    // advances and the capstone stays banked.
    if (mc.endlessStatus()!.intermission!.offers.length > 0) mc.pickBoon(0);
    else mc.skipBoon();
    expect(mc.phase).toBe("battle"); // the run did NOT end
    // The choice prompt is a one-time beat, but the completion latches.
    const after = mc.endlessStatus()!;
    expect(after.completedFinalWave).toBe(true);
    expect(after.atFinalWaveChoice).toBe(false);
    expect(after.wave).toBe(ENDLESS_FINAL_WAVE + 1);
    // …and it can still be banked later.
    expect(mc.finishEndless()).toBe(false); // mid-wave, not an intermission
  });
});

describe("endless — retire", () => {
  it("retiring is only legal at an intermission; it ends the run keeping the score", () => {
    const mc = new MatchController(777, DECK, [], RUN);
    expect(mc.retireEndless()).toBe(false); // mid-wave: refused
    let guard = 0;
    while (guard < 8000 && !mc.endlessStatus()?.intermission) {
      mc.tick();
      guard++;
    }
    expect(mc.endlessStatus()?.intermission).toBeTruthy();
    const cleared = mc.wavesSurvived();
    expect(cleared).toBeGreaterThanOrEqual(1);
    expect(mc.retireEndless()).toBe(true);
    expect(mc.phase).toBe("defeat"); // the endless end-of-run phase
    expect(mc.wavesSurvived()).toBe(cleared); // the banked score is untouched
  });
});

describe("endless — proc boon mechanics (via teamMods funnels)", () => {
  /** Step until `target`'s HP first changes, returning the amount lost. */
  function firstHpLoss(s: ReturnType<typeof battleState>, target: { hp: number }) {
    const start = target.hp;
    let guard = 0;
    while (target.hp === start && guard < 300) {
      stepSimulation(s);
      guard++;
    }
    return start - target.hp;
  }

  it("Executioner adds damage only vs targets below the execute threshold", () => {
    const hit = (bonus: number, hpFrac: number): number => {
      const s = battleState(31);
      s.teamMods.player.execute = bonus;
      place(s, "berserker", "player", 200, 300); // base 14 dmg at full HP
      const dummy = place(s, "skeleton", "enemy", 200, 350);
      dummy.moveSpeed = 0;
      dummy.damage = 0;
      dummy.maxHp = 1000;
      dummy.hp = Math.round(1000 * hpFrac);
      return firstHpLoss(s, dummy);
    };
    // Healthy target (80% HP): the execute bonus does nothing.
    expect(hit(1, 0.8)).toBe(hit(0, 0.8));
    // Low target (20% HP): +100% execute doubles the hit.
    const base = hit(0, 0.2);
    expect(hit(1, 0.2)).toBe(base * 2);
  });

  it("Overkill's crit doubles the marked swing", () => {
    const hit = (everyNth: number): number => {
      const s = battleState(32);
      s.teamMods.player.critEveryNth = everyNth;
      place(s, "berserker", "player", 200, 300);
      const dummy = makeDummy(place(s, "skeleton", "enemy", 200, 350));
      return firstHpLoss(s, dummy);
    };
    const base = hit(0);
    expect(base).toBeGreaterThan(0);
    expect(hit(1)).toBe(base * 2); // every attack crits
  });

  it("Thornmail reflects a fraction of damage taken back at the attacker", () => {
    const s = battleState(33);
    s.teamMods.player.thornsFrac = 0.5;
    // Player victim soaks hits and deals none; enemy attacker takes reflect.
    const victim = place(s, "skeleton", "player", 200, 340);
    victim.moveSpeed = 0;
    victim.damage = 0;
    victim.maxHp = victim.hp = 100000;
    const attacker = place(s, "berserker", "enemy", 200, 300);
    attacker.moveSpeed = 0;
    const loss = firstHpLoss(s, attacker); // only source of loss is thorns
    expect(loss).toBeGreaterThan(0);
  });

  it("an on-hit rider stuns the target every Nth attack", () => {
    const s = battleState(34);
    s.teamMods.player.onHitRiders = [
      { effectType: "stun", everyNth: 1, durationSec: 1 },
    ];
    place(s, "berserker", "player", 200, 300);
    const dummy = makeDummy(place(s, "skeleton", "enemy", 200, 350));
    let guard = 0;
    while (!dummy.effects.some((e) => e.type === "stun") && guard < 200) {
      stepSimulation(s);
      guard++;
    }
    expect(dummy.effects.some((e) => e.type === "stun")).toBe(true);
  });

  it("Bloodfeast heals the whole warband on a kill", () => {
    const s = battleState(35);
    s.teamMods.player.killHeal = 20;
    place(s, "berserker", "player", 200, 300); // the slayer
    // A wounded, idle ally that should be topped up by the kill.
    const ally = place(s, "skeleton", "player", 100, 300);
    ally.moveSpeed = 0;
    ally.damage = 0;
    ally.maxHp = 1000;
    ally.hp = 10;
    const prey = place(s, "skeleton", "enemy", 200, 350);
    prey.moveSpeed = 0;
    prey.damage = 0;
    prey.hp = prey.maxHp = 5; // one berserker swing kills it
    let guard = 0;
    while (prey.state !== "dead" && guard < 200) {
      stepSimulation(s);
      guard++;
    }
    expect(prey.state).toBe("dead");
    expect(ally.hp).toBe(30); // 10 + 20 killHeal
  });

  it("Bounty Hunter grows the slayer's max HP by a fraction on a kill", () => {
    const s = battleState(36);
    s.teamMods.player.bountyPct = 0.1; // 10% of max per kill
    const slayer = place(s, "berserker", "player", 200, 300);
    const startMax = slayer.maxHp;
    slayer.bountyBaseHp = startMax; // as the wave start would set it
    slayer.bountyRunBase = startMax; // …and the run baseline, latched at wave 1
    const prey = place(s, "skeleton", "enemy", 200, 350);
    prey.moveSpeed = 0;
    prey.damage = 0;
    prey.hp = prey.maxHp = 5;
    let guard = 0;
    while (prey.state !== "dead" && guard < 200) {
      stepSimulation(s);
      guard++;
    }
    expect(prey.state).toBe("dead");
    expect(slayer.maxHp).toBe(startMax + Math.round(startMax * 0.1));
  });

  it("Bounty Hunter's per-wave cap stops it compounding into invulnerability", () => {
    // A deep wave is 40 bodies. Uncapped at 10%/kill that is 1.1^40 = 45x max HP
    // in a single wave; the cap holds it to +25% of the wave's opening max.
    const s = battleState(40);
    s.teamMods.player.bountyPct = 0.1;
    const slayer = place(s, "berserker", "player", 200, 300);
    const startMax = slayer.maxHp;
    slayer.bountyBaseHp = startMax;
    slayer.bountyRunBase = startMax * 100; // run cap far away; isolate the wave cap
    for (let i = 0; i < 12; i++) {
      const prey = place(s, "skeleton", "enemy", 200 + i, 350);
      prey.moveSpeed = 0;
      prey.damage = 0;
      prey.hp = prey.maxHp = 5;
      let guard = 0;
      while (prey.state !== "dead" && guard < 300) {
        stepSimulation(s);
        guard++;
      }
    }
    expect(slayer.maxHp).toBeGreaterThan(startMax); // it did pay out
    expect(slayer.maxHp).toBeLessThanOrEqual(
      startMax + Math.round(startMax * BOUNTY_WAVE_CAP_FRAC)
    );
  });

  it("Bounty Hunter's RUN cap bounds it across waves, not just within one", () => {
    // The per-wave cap alone bounds nothing: +25% every wave is still an
    // exponential, just a polite one, and unbounded player growth is exactly what
    // forces an enemy curve steep enough to make deep numbers unreadable. Simulate
    // many waves by refreshing the WAVE allowance repeatedly (as the controller
    // does) and check the RUN ledger still holds the line.
    const s = battleState(41);
    s.teamMods.player.bountyPct = 0.1;
    const slayer = place(s, "berserker", "player", 200, 300);
    const startMax = slayer.maxHp;
    slayer.bountyRunBase = startMax;
    for (let wave = 0; wave < 30; wave++) {
      slayer.bountyWaveGain = 0; // as applyWaveStartBoons does
      slayer.bountyBaseHp = slayer.maxHp;
      for (let i = 0; i < 4; i++) {
        const prey = place(s, "skeleton", "enemy", 200 + i, 350);
        prey.moveSpeed = 0;
        prey.damage = 0;
        prey.hp = prey.maxHp = 5;
        let guard = 0;
        while (prey.state !== "dead" && guard < 300) {
          stepSimulation(s);
          guard++;
        }
      }
    }
    // Uncapped this would be ~1.1^120; the run ledger holds it to one doubling.
    expect(slayer.maxHp).toBeGreaterThan(startMax);
    expect(slayer.maxHp).toBeLessThanOrEqual(
      startMax + Math.round(startMax * BOUNTY_TOTAL_CAP_FRAC)
    );
  });

  it("Last Breath cheats a fatal blow once, then is spent", () => {
    const s = battleState(37);
    s.teamMods.player.lastBreath = true;
    const victim = place(s, "skeleton", "player", 200, 340);
    victim.moveSpeed = 0;
    victim.damage = 0;
    victim.hp = victim.maxHp = 10;
    victim.cheatDeathReady = true;
    const attacker = place(s, "berserker", "enemy", 200, 300); // ~14 dmg, lethal
    attacker.moveSpeed = 0;
    // First lethal blow: survives at 1 HP, charge consumed.
    let guard = 0;
    while (victim.cheatDeathReady && guard < 200) {
      stepSimulation(s);
      guard++;
    }
    expect(victim.state).not.toBe("dead");
    expect(victim.hp).toBe(1); // (a commander's talent; the boon leaves more, see below)
    expect(victim.cheatDeathReady).toBe(false);
    // Next lethal blow finishes it (charge is spent).
    guard = 0;
    while (victim.state !== "dead" && guard < 200) {
      stepSimulation(s);
      guard++;
    }
    expect(victim.state).toBe("dead");
  });

  it("Vampirism and Marksman's Focus give a part of max HP back with every attack, each to its own", () => {
    for (const [id, mine, others] of [["berserker", "hitHeal", "shotHeal"], ["archer", "shotHeal", "hitHeal"]] as const) {
      const healed = (field: "hitHeal" | "shotHeal"): number => {
        const s = battleState(39);
        s.teamMods.player[field] = 0.1;
        const unit = place(s, id, "player", 200, 300);
        unit.maxHp = 1000;
        unit.hp = 10;
        makeDummy(place(s, "skeleton", "enemy", 200, 350));
        for (let i = 0; i < 200 && unit.attackCount === 0; i++) stepSimulation(s);
        return unit.hp - 10;
      };
      expect(healed(mine)).toBe(100);
      expect(healed(others)).toBe(0);
    }
  });

  it("Kennel Master / War Machine summon defIds are real units", () => {
    expect(() => getUnitDef("wolf")).not.toThrow();
    expect(() => getUnitDef("turret")).not.toThrow();
  });

  it("picking a summon boon puts pets on the field at the next wave", () => {
    // God-mode survival so the run reaches deep-enough offers to be shown a summon
    // boon, then pick it and confirm wolves/turrets appear on the player team.
    const mc = new MatchController(9182, DECK, [], RUN);
    let guard = 0;
    let pickedSummon = false;
    let sawPet = false;
    while (guard < 40000) {
      mc.tick();
      guard++;
      hurry(mc);
      if (
        mc.state.units.some(
          (u) => u.team === "player" && (u.defId === "wolf" || u.defId === "turret")
        )
      ) {
        sawPet = true;
        break;
      }
      const st = mc.endlessStatus();
      if (st?.intermission) {
        const idx = st.intermission.offers.findIndex(
          (o) => o.id === "kennel_master" || o.id === "war_machine"
        );
        if (idx >= 0) {
          mc.pickBoon(idx);
          pickedSummon = true;
        } else {
          mc.pickBoon(0);
        }
      }
    }
    expect(pickedSummon).toBe(true);
    expect(sawPet).toBe(true);
  });

  it("a boon's pets take no place from the ones the warband calls up itself", () => {
    const mc = new MatchController(77, ["summoner", "necromancer", "knight", "priest"], [], { mode: "endless" });
    const run = Object.values(mc).find((v) => Array.isArray(v?.summons)) as { summons: { defId: string; count: number }[] };
    run.summons.push({ defId: "wolf", count: 2 }, { defId: "turret", count: 2 });
    let [most, lent] = [0, 0];
    for (let t = 0; t < 2400 && !mc.endlessStatus()?.intermission; t++) {
      mc.tick();
      for (const u of mc.state.units) if (u.team === "player") metaHeal(mc.state, u, u.maxHp);
      const mine = mc.state.units.filter((u) => u.team === "player" && u.state !== "dead");
      const called = mine.filter((u) => u.spawnedBy).length;
      most = Math.max(most, called);
      lent = Math.max(lent, mine.length - called - 4);
    }
    expect(lent).toBe(4);
    // The Druid's three and the Necromancer's, as without any boon.
    expect(most).toBe(6);
  });
});

// ---------------------------------------------------------------------------
// One climb through the whole game (2027-01-01, NOTES 4r)
// ---------------------------------------------------------------------------

/** A run taken to the start of `wave` without a fight; `take` answers the pauses. */
function runTo(wave: number, opts: { deck?: string[]; level?: number; take?: (offers: string[]) => number } = {}): MatchController {
  const deck = opts.deck ?? DECK;
  const mc = new MatchController(4242, deck, [], { mode: "endless", unitLevels: Object.fromEntries(deck.map((id) => [id, opts.level ?? 1])) });
  for (let t = 0; t < 60000 && (mc.endlessStatus()?.wave ?? 1) < wave; t++) {
    mc.tick();
    if (mc.endlessStatus()!.wave >= wave) break;
    hurry(mc);
    const inter = mc.endlessStatus()?.intermission;
    if (!inter) continue;
    if (opts.take) mc.pickBoon(opts.take(inter.offers.map((o) => o.id)));
    else mc.skipBoon();
  }
  expect(mc.endlessStatus()!.wave).toBe(wave);
  return mc;
}
/** …and nobody more of this wave is to come. */
function hurry(mc: MatchController): void {
  const run = (mc as unknown as { endless: { queue: string[]; telegraphTicks: number } }).endless;
  run.queue = [];
  run.telegraphTicks = 0;
  mc.state.arrivals = [];
  fell(mc);
}
function fell(mc: MatchController): void {
  for (const u of mc.state.units) {
    if (u.team === "player") {
      if (u.state !== "dead") u.hp = u.maxHp;
    } else if (u.state !== "dead") {
      u.hp = 0;
      u.state = "dead";
    }
  }
}
const band = (mc: MatchController) => mc.state.units.filter((u) => u.team === "player" && DECK.includes(u.defId));
const foes = (mc: MatchController) => mc.state.units.filter((u) => u.team === "enemy" && u.state !== "dead");
/** Ticks until somebody of the enemy stands there. */
function firstFoe(mc: MatchController, id?: string) {
  for (let t = 0; t < 1200; t++) {
    const u = foes(mc).find((x) => !id || x.defId === id);
    if (u) return u;
    mc.tick();
  }
  throw new Error(`nobody came (${id ?? "anybody"})`);
}

describe("endless — one climb through the whole game", () => {
  it("is Normal, Hard, Elite and then the keys, whoever plays it", () => {
    const at = (w: number) => { const s = endlessStage(w); return s.key ? `${s.tier}+${s.key}` : s.tier; };
    expect([1, 20, 21, 40, 41, 60, 61, 65, 66, 96, 100].map(at)).toEqual(["normal", "normal", "hard", "hard", "elite", "elite", "elite+1", "elite+1", "elite+2", "elite+8", "elite+8"]);
    expect([1, 2, 21, 22, 41, 61, 66].map(endlessStep)).toEqual([null, null, "Hard", null, "Elite", "Elite +1", "Elite +2"]);
  });

  it("sends the same horde against a warband of level 1 and one of level 99", () => {
    const [one, top] = [1, 99].map((level) => firstFoe(runTo(21, { level })));
    expect([top.defId, top.maxHp, top.damage, top.level]).toEqual([one.defId, one.maxHp, one.damage, 1]);
  });

  it("has his Hard moves for a boss of Hard, and a key's twists from +2 on", () => {
    expect(firstFoe(runTo(5)).bossTier).toBe("normal");
    expect(firstFoe(runTo(25)).bossTier).toBe("hard");
    expect(firstFoe(runTo(45)).bossTier).toBe("elite");
    expect(runTo(61).state.twists).toEqual([]);
    expect(runTo(66).state.twists.length).toBeGreaterThan(0);
  });

  it("says so when it gets harder: on the wave's band, and in the pause before it", () => {
    const mc = runTo(20);
    for (let t = 0; t < 4000 && !mc.endlessStatus()!.intermission; t++) { mc.tick(); hurry(mc); }
    expect(mc.endlessStatus()!.intermission!.ahead[0]).toBe("Ahead: Hard");
    mc.skipBoon();
    expect(mc.state.waveBanner).toMatchObject({ name: "Wave 21", news: "Hard from here on" });
    expect(runTo(22).state.waveBanner?.news).toBeUndefined();
    expect(runTo(56).state.waveBanner?.news).toBe("Into the Burning Rift");
  });

  it("stops for a boon after a rare and after a boss, and goes on by itself after any other wave", () => {
    expect([1, 2, 3, 4, 5, 6].map(endlessPauses)).toEqual([false, false, true, false, true, false]);
    const mc = new MatchController(4242, DECK, [], RUN);
    const pauses: number[] = [];
    for (let t = 0; t < 12000 && mc.endlessStatus()!.wave < 11; t++) {
      mc.tick();
      hurry(mc);
      if (mc.endlessStatus()!.intermission) { pauses.push(mc.wavesSurvived()); mc.skipBoon(); }
    }
    expect(pauses).toEqual([3, 5, 8, 10]);
  });

  it("waits until somebody big has gone down before it stops, and nothing burns on meanwhile", () => {
    const mc = runTo(5);
    firstFoe(mc);
    mc.state.fires.push({ ...({} as (typeof mc.state.fires)[number]) });
    fell(mc);
    mc.tick();
    expect(mc.endlessStatus()!.intermission).toBeNull();
    expect(mc.state.fires).toEqual([]);
    let t = 0;
    for (; t < 200 && !mc.endlessStatus()!.intermission; t++) mc.tick();
    expect(t).toBeGreaterThan(20);
    expect(t).toBeLessThan(60);
  });
});

describe("endless — the clock knows who is winning", () => {
  it("a boss who becomes two and is whole again is no standstill: every blow on them counts", () => {
    const mc = runTo(5);
    const boss = firstFoe(mc);
    boss.hp = Math.round(boss.maxHp / 2);
    mc.tick();
    // Somebody else beside him, and he himself mended (the Eclipse Warden's Two Wardens).
    const two = { ...structuredClone(boss), uid: "u_two", hp: boss.maxHp };
    boss.hp = boss.maxHp;
    mc.state.units.push(two);
    mc.tick();
    mc.state.clockTicks = 10;
    two.hp -= 5;
    mc.tick();
    expect(mc.state.clockTicks).toBeGreaterThan(secToTicks(ENDLESS_STALL_TIME_SEC) - 5);
  });

  it("but healing up again and again is one", () => {
    const mc = runTo(5);
    const boss = firstFoe(mc);
    mc.state.units = mc.state.units.filter((u) => u === boss || u.team === "player");
    boss.hp = Math.round(boss.maxHp / 2);
    mc.tick();
    boss.hp = boss.maxHp;
    mc.state.clockTicks = 100;
    mc.tick();
    expect(mc.state.clockTicks).toBeLessThan(100);
  });
});

describe("endless — the rift in the deep waves", () => {
  const rift = getDungeon("rift");

  it("leads through its rooms in waves 56-60, 76-80 and 96-100, and nowhere else", () => {
    const rooms = Array.from({ length: 120 }, (_, i) => i + 1).filter((w) => endlessRiftFloor(w) > 0);
    expect(rooms.filter((w) => w <= ENDLESS_FINAL_WAVE)).toEqual([56, 57, 58, 59, 60, 76, 77, 78, 79, 80, 96, 97, 98, 99, 100]);
    expect(endlessRiftFloor(ENDLESS_FINAL_WAVE)).toBe(rift.floors);
  });

  it("has the Prince or the King's Hand for its rare, and the King at its end - and no Giant after him", () => {
    expect(firstFoe(runTo(58)).defId).toBe("demon_prince");
    expect(firstFoe(runTo(78)).defId).toBe("kings_hand");
    const mc = runTo(60);
    const king = firstFoe(mc);
    expect(king.defId).toBe("demon_king");
    // (Struck down: that is when the Giant climbs out in his own room, from Hard on.)
    for (let t = 0; t < 2400 && king.state !== "dead"; t++) {
      king.marks = [];
      king.hp = Math.min(king.hp, 1);
      for (const u of band(mc)) u.hp = u.maxHp;
      mc.tick();
    }
    expect([king.bossTier, king.state]).toEqual(["elite", "dead"]);
    for (let t = 0; t < 400 && !mc.endlessStatus()!.intermission; t++) {
      mc.tick();
      expect(mc.state.arrivals.length + foes(mc).filter((u) => u.defId === "demon_giant").length).toBe(0);
    }
    expect(mc.endlessStatus()!.intermission).not.toBeNull();
  });

  it("puts the warband back where it took its stand when the room changes", () => {
    const mc = new MatchController(4242, DECK, [], RUN);
    for (let t = 0; t < 400 && mc.state.phase !== "battle"; t++) mc.tick();
    const marks = new Map(mc.state.units.filter((u) => u.team === "player").map((u) => [u.uid, { ...u.pos }]));
    for (let t = 0; t < 60000 && mc.endlessStatus()!.wave < 56; t++) {
      mc.tick();
      hurry(mc);
      if (mc.endlessStatus()!.intermission) {
        for (const u of mc.state.units) if (u.team === "player") u.pos = { x: 200, y: 200 };
        mc.skipBoon();
      }
    }
    expect(mc.endlessStatus()!.wave).toBe(56);
    for (const u of mc.state.units) if (marks.has(u.uid)) expect(u.pos).toEqual(marks.get(u.uid));
  });

  it("has his demons among everybody else's hordes once the keys begin", () => {
    const demons = new Set(rift.tiers.flatMap((t) => Object.keys(t.monsters)));
    const seen = (wave: number): boolean => {
      const mc = runTo(wave);
      const queue = (Object.values(mc).find((v) => Array.isArray(v?.queue)) as { queue: string[] }).queue;
      return queue.some((id) => demons.has(id));
    };
    expect([62, 71].map(seen)).toEqual([true, true]);
    expect([42, 51].map(seen)).toEqual([false, false]);
    for (const id of Object.keys(endlessFodder(rift, 56))) expect(() => getUnitDef(id)).not.toThrow();
  });
});

describe("endless — every card is of use", () => {
  it("never offers what nobody in the warband could use, nor half of a pair without the other", () => {
    for (let seed = 1; seed <= 200; seed++) {
      for (const id of rollBoonOffers(45, new RNG(seed), false, [], {})) expect([BOONS[id].offerIf, BOONS[id].needs]).toEqual([undefined, undefined]);
    }
    for (const b of Object.values(BOONS)) {
      if (!b.needs) continue;
      expect(BOONS[b.needs]).toBeDefined();
      let saw = false;
      for (let seed = 1; seed <= 600 && !saw; seed++) saw = rollBoonOffers(45, new RNG(seed), false, [b.needs], ALL).includes(b.id);
      expect(saw, b.id).toBe(true);
    }
  });

  it("knows who is in the warband", () => {
    const offered = (deck: string[]): Set<string> => {
      const all = new Set<string>();
      runTo(56, { deck, take: (o) => { o.forEach((id) => all.add(id)); return 0; } });
      return all;
    };
    const steel = offered(["knight", "berserker", "ogre", "warrior"]);
    for (const id of ["marksmans_focus", "arcane_flood"]) expect(steel.has(id), id).toBe(false);
  });

  it("there are far more ranks than a run has picks", () => {
    const ranks = Object.values(BOONS).reduce((n, b) => n + boonMaxStacks(b), 0);
    const picks = Array.from({ length: ENDLESS_FINAL_WAVE }, (_, i) => i + 1).filter(endlessPauses).length;
    expect(picks).toBe(40);
    expect(ranks).toBeGreaterThan(picks * 2);
  });

  it("a card quotes its rank's own share, and the list what has been bought", () => {
    const whole = boonDescription("war_banner"), first = boonDescription("war_banner", boonStackStep(BOONS.war_banner, 0));
    expect(first).not.toBe(whole);
    expect(whole).toBe(BOONS.war_banner.description);
    for (const b of Object.values(BOONS)) {
      expect(!!b.describe, b.id).toBe(boonMaxStacks(b) > 1);
      expect(b.description).not.toMatch(/NaN|undefined/);
      for (let n = 1; n <= boonMaxStacks(b); n++) {
        const said = boonStackSummary(b.id, n);
        expect(said.length, b.id).toBeGreaterThan(0);
        for (const s of said) expect(s).not.toMatch(/NaN|undefined/);
      }
    }
  });
});

describe("endless — what the new boons do in a fight", () => {
  type Mods = ReturnType<typeof battleState>["teamMods"]["player"];
  /** What a berserker's next blow takes from a monster that stands still. */
  const blow = (mods: Partial<Mods>, set: (me: ReturnType<typeof place>, foe: ReturnType<typeof place>) => void = () => {}): number => {
    const s = battleState(50);
    Object.assign(s.teamMods.player, mods);
    const me = place(s, "berserker", "player", 200, 300), foe = makeDummy(place(s, "skeleton", "enemy", 200, 350));
    foe.maxHp = foe.hp = 100000;
    set(me, foe);
    const was = foe.hp;
    for (let i = 0; i < 300 && foe.hp === was; i++) stepSimulation(s);
    return was - foe.hp;
  };
  const plain = blow({});

  it("Trophy Hunter: only against a boss or a rare, and only from one", () => {
    expect(blow({ bossDmg: 1 })).toBe(plain);
    expect(blow({ bossDmg: 1 }, (_, foe) => { foe.fierce = 1; })).toBe(plain * 2);
    const taken = (bossGuard: number, fierce?: number): number => {
      const s = battleState(51);
      s.teamMods.player.bossGuard = bossGuard;
      const me = makeDummy(place(s, "skeleton", "player", 200, 350)), foe = place(s, "berserker", "enemy", 200, 300);
      me.maxHp = me.hp = 100000;
      foe.fierce = fierce;
      for (let i = 0; i < 300 && me.hp === me.maxHp; i++) stepSimulation(s);
      return me.maxHp - me.hp;
    };
    expect(taken(0.5)).toBe(taken(0));
    expect(taken(0.5, 1)).toBe(Math.round(taken(0, 1) / 2));
  });

  it("Executioner, Festering Wounds, Shield Wall and Marksman's Focus: when it is so, and not else", () => {
    expect(blow({ execute: 1 }, (_, foe) => { foe.hp = foe.maxHp * (EXECUTE_BELOW + 0.1); })).toBe(plain);
    expect(blow({ execute: 1 }, (_, foe) => { foe.hp = foe.maxHp * (EXECUTE_BELOW - 0.1); })).toBe(plain * 2);
    expect(blow({ shieldFury: 1 })).toBe(plain);
    expect(blow({ shieldFury: 1 }, (me) => { me.shieldHp = me.shieldHpMax = 50; })).toBe(plain * 2);
    expect(blow({ festering: 1 })).toBe(plain);
    expect(blow({ festering: 1 }, (_, foe) => { foe.effects.push({ type: "poison", ticksLeft: 9999, source: "x" } as never); })).toBe(plain * 2);
    expect(blow({ shotDmg: 1 })).toBe(plain);
  });

  it("Last Stand: less damage once somebody is low", () => {
    const taken = (lastStand: number, frac: number): number => {
      const s = battleState(52);
      s.teamMods.player.lastStand = lastStand;
      const me = makeDummy(place(s, "skeleton", "player", 200, 350));
      place(s, "berserker", "enemy", 200, 300);
      me.maxHp = 100000;
      me.hp = Math.round(me.maxHp * frac);
      const was = me.hp;
      for (let i = 0; i < 300 && me.hp === was; i++) stepSimulation(s);
      return was - me.hp;
    };
    expect(taken(0.5, LAST_STAND_BELOW + 0.1)).toBe(taken(0, LAST_STAND_BELOW + 0.1));
    expect(taken(0.5, LAST_STAND_BELOW - 0.1)).toBe(Math.round(taken(0, LAST_STAND_BELOW - 0.1) / 2));
  });

  it("Sweeping Blows: every so many attacks strikes those close to the target too", () => {
    const s = battleState(53);
    s.teamMods.player.sweep = 1;
    const me = place(s, "archer", "player", 200, 300);
    const [foe, near, far] = [[200, 380], [230, 380], [380, 380]].map(([x, y]) => makeDummy(place(s, "skeleton", "enemy", x, y)));
    for (const u of [foe, near, far]) u.maxHp = u.hp = 100000;
    for (let i = 0; i < 600 && me.attackCount < SWEEP_EVERY - 1; i++) stepSimulation(s);
    const struck = near.hp < near.maxHp;
    for (let i = 0; i < 600 && me.attackCount < SWEEP_EVERY; i++) stepSimulation(s);
    expect([struck, near.hp < near.maxHp, far.hp < far.maxHp]).toEqual([false, true, false]);
  });

  it("Venom Coating bites every second although the blows keep coming, for a part of the blow", () => {
    const s = battleState(54);
    s.teamMods.player.onHitRiders = [{ effectType: "poison", everyNth: 1, durationSec: 4, ofBlow: 0.5 }];
    const me = place(s, "berserker", "player", 200, 300), foe = makeDummy(place(s, "skeleton", "enemy", 200, 350));
    foe.maxHp = foe.hp = 100000;
    for (let i = 0; i < 100 && me.attackCount === 0; i++) stepSimulation(s);
    const poison = foe.effects.find((e) => e.type === "poison")!;
    expect(poison.damagePerTick).toBe(Math.round(me.damage * 0.5));
    // (Begun anew by every blow, it would never have got to its first bite.)
    const left = poison.ticksLeft;
    for (let i = 0; i < 30; i++) stepSimulation(s);
    expect(foe.effects.find((e) => e.type === "poison")!.ticksLeft).toBe(left - 30);
  });

  it("Thunderclap strikes again whoever cannot be stunned", () => {
    const struck = (id: string): number => {
      const s = battleState(55);
      s.teamMods.player.onHitRiders = [{ effectType: "stun", everyNth: 1, durationSec: 1, elseAgain: true }];
      const me = place(s, "berserker", "player", 200, 300), foe = makeDummy(place(s, id, "enemy", 200, 350));
      foe.maxHp = foe.hp = 100000;
      for (let i = 0; i < 300 && me.attackCount === 0; i++) stepSimulation(s);
      return foe.maxHp - foe.hp;
    };
    expect(struck("bloater")).toBe(struck("skeleton") * 2);
  });

  it("Steady Hands: whoever is tapped out of danger brings everybody a shield", () => {
    const s = battleState(56);
    s.teamMods.player.tapShield = 0.5;
    const [held, other] = [place(s, "knight", "player", 200, 500), place(s, "archer", "player", 300, 500)];
    place(s, "skeleton", "enemy", 200, 60);
    held.effects.push({ type: "stun", ticksLeft: 400, source: "x", taps: true } as never);
    for (let i = 0; i < 40 && held.effects.some((e) => e.taps); i++) { s.pendingTaps.push(held.uid); stepSimulation(s); }
    for (const u of [held, other]) expect(u.shieldHp).toBe(Math.round(u.maxHp * 0.5));
  });

  it("Last Breath leaves the part of his life its card says", () => {
    const s = battleState(57);
    Object.assign(s.teamMods.player, { lastBreath: true, lastBreathAt: 0.6 });
    const me = makeDummy(place(s, "skeleton", "player", 200, 350));
    me.maxHp = 1000;
    me.hp = 1;
    me.cheatDeathReady = true;
    place(s, "berserker", "enemy", 200, 300);
    for (let i = 0; i < 300 && me.cheatDeathReady; i++) stepSimulation(s);
    expect(me.hp).toBe(600);
  });
});

describe("endless — what the new boons do over a run", () => {
  interface Inner { applyBoon(s: unknown, b: unknown, step: unknown): void }
  const give = (mc: MatchController, id: string, ranks = boonMaxStacks(BOONS[id])): void => {
    const inner = (mc as unknown as { endless: Inner }).endless;
    for (let k = 0; k < ranks; k++) inner.applyBoon(mc.state, BOONS[id], boonStackStep(BOONS[id], k));
  };
  const next = (mc: MatchController): void => { const w = mc.endlessStatus()!.wave; for (let t = 0; t < 4000 && mc.endlessStatus()!.wave === w; t++) { mc.tick(); hurry(mc); if (mc.endlessStatus()!.intermission) mc.skipBoon(); } };

  it("Bulwark and Mending Aura are parts of each one's own health", () => {
    const mc = runTo(6);
    give(mc, "bulwark");
    give(mc, "mending_aura");
    next(mc);
    for (const u of band(mc)) {
      const { pct } = BOONS.bulwark.effects[0] as { pct: number }, { pctPerSec } = BOONS.mending_aura.effects[0] as { pctPerSec: number };
      expect(u.shieldHp).toBe(Math.round(u.maxHp * pct));
      expect(u.effects.find((e) => e.type === "regen")!.healPerTick).toBeCloseTo(u.maxHp * pctPerSec, 6);
    }
  });

  it("Phoenix Pact raises so many in a wave and no more; Undying Legion as long as one stands", () => {
    const rises = (id: string, falls: number): number => {
      const mc = runTo(6);
      give(mc, id);
      let n = 0;
      for (let k = 0; k < falls; k++) {
        const u = band(mc)[k % 3];
        u.hp = 0;
        u.state = "dead";
        for (let t = 0; t < 80 && u.hp <= 0; t++) { mc.tick(); for (const x of band(mc)) if (x !== u && x.hp > 0) x.hp = x.maxHp; }
        if (u.hp > 0) n++;
        else { u.state = "idle"; u.hp = u.maxHp; }
      }
      return n;
    };
    expect(rises("phoenix_pact", 4)).toBe((BOONS.phoenix_pact.effects[0] as { times?: number }).times);
    expect(rises("undying_legion", 4)).toBe(4);
  });

  it("whoever is raised runs back to where it took its stand, and only then fights on", () => {
    const mc = runTo(6);
    give(mc, "phoenix_pact");
    const u = band(mc)[0];
    const mark = (mc as unknown as { endless: { stands: Map<string, { x: number; y: number }> } }).endless.stands.get(u.uid)!;
    u.pos = { x: 240, y: 120 };
    u.hp = 0;
    u.state = "dead";
    const keep = () => { for (const x of mc.state.units) if (x.state !== "dead" && x.hp > 0) x.hp = x.maxHp; };
    for (let t = 0; t < 200 && u.hp <= 0; t++) { mc.tick(); keep(); }
    expect(u.runsBack).toBeDefined();
    const shots = u.attackCount;
    for (let t = 0; t < 200 && u.runsBack; t++) { mc.tick(); keep(); }
    expect(Math.hypot(u.pos.x - mark.x, u.pos.y - mark.y)).toBeLessThan(40);
    expect([u.attackCount, u.post]).toEqual([shots, undefined]);
  });

  it("and so does the one a Seraph raises", () => {
    const mc = runTo(6);
    const u = band(mc)[0];
    u.pos = { x: 240, y: 120 };
    u.hp = 0;
    u.state = "dead";
    for (let t = 0; t < 5; t++) mc.tick();
    reviveUnit(mc.state, u, 0.5);
    mc.tick();
    expect(u.runsBack).toBeDefined();
  });

  it("and so does the one a Second Chance brings back, as the next wave begins", () => {
    const mc = runTo(8);
    const u = band(mc)[0];
    for (let t = 0; t < 2000 && !mc.endlessStatus()!.intermission; t++) { mc.tick(); hurry(mc); u.pos = { x: 240, y: 120 }; u.hp = 0; u.state = "dead"; }
    const offers = mc.endlessStatus()!.intermission!.offers.map((o) => o.id);
    expect(offers).toContain("second_chance");
    mc.pickBoon(offers.indexOf("second_chance"));
    expect([u.state, u.runsBack !== undefined]).toEqual(["idle", true]);
    const from = u.pos.y;
    for (let t = 0; t < 60; t++) mc.tick();
    expect(u.pos.y).toBeGreaterThan(from + 100);
  });

  it("once the last enemy is down, what was still on its way hurts nobody", () => {
    const mc = runTo(6);
    const u = band(mc)[0];
    const foe = firstFoe(mc);
    const hit = () => mc.state.projectiles.push({ id: "late", pos: { ...u.pos }, target: { ...u.pos }, targetUid: u.uid, speed: 400, damage: 5, team: "enemy", sourceUid: foe.uid, ability: "none" as never, color: "#fff", angle: 0, alive: true });
    u.shieldHp = 0;
    const before = u.hp;
    hit();
    mc.tick();
    expect(u.hp).toBeLessThan(before);
    for (let t = 0; t < 4000 && !mc.state.waveWon; t++) { hurry(mc); mc.tick(); }
    expect(mc.state.waveWon).toBe(true);
    u.shieldHp = 0;
    const was = u.hp;
    hit();
    for (let t = 0; t < 10; t++) mc.tick();
    expect(u.hp).toBeGreaterThanOrEqual(was);
    for (let t = 0; t < 400 && mc.endlessStatus()!.wave === 6; t++) mc.tick();
    expect(mc.state.waveWon).toBe(false);
  });

  it("every boon shows in what they all come to, and the numbers are the fight's own", () => {
    for (const id of Object.keys(BOONS)) {
      if (id === "second_chance") continue; // (Done once it is picked.)
      const mc = runTo(6);
      expect(mc.boonSums(), id).toEqual([]);
      give(mc, id);
      expect(mc.boonSums().length, id).toBeGreaterThan(0);
    }
    const mc = runTo(6);
    const hp = band(mc)[0].maxHp;
    for (const id of ["sharpened", "war_banner", "hardy", "juggernaut", "quickened", "stoneskin", "aegis"]) give(mc, id);
    const line = (label: string) => parseFloat(mc.boonSums().find((s) => s.label === label)!.value) / 100;
    const mods = mc.state.teamMods.player;
    expect(line("Damage")).toBeCloseTo(mods.dmgMult - 1, 1);
    expect(line("Attack speed")).toBeCloseTo(1 / mods.atkDelayMult - 1, 1);
    expect(line("Damage taken")).toBeCloseTo(mods.damageTakenMult - 1, 1);
    expect(line("Max HP")).toBeCloseTo(band(mc)[0].maxHp / hp - 1, 1);
    // What climbs by itself climbs here as well.
    give(mc, "siege_train");
    const was = line("Damage");
    firstFoe(mc);
    for (let t = 0; t < 100; t++) mc.tick();
    expect(line("Damage")).toBeGreaterThan(was);
  });

  it("whatever grows by itself has a ceiling", () => {
    const mc = runTo(6);
    give(mc, "momentum");
    const was = mc.state.teamMods.player.dmgMult;
    for (let i = 0; i < 50; i++) next(mc);
    expect(mc.endlessStatus()!.momentumStacks).toBe(Math.round(ENDLESS_MOMENTUM_MAX / ENDLESS_MOMENTUM_PER_WAVE));
    expect(mc.state.teamMods.player.dmgMult / was).toBeCloseTo(1 + ENDLESS_MOMENTUM_MAX, 6);
  });

  it("a wolf starts beside where the units started, and goes on from wave to wave; only the fallen are replaced", () => {
    const mc = runTo(6);
    const marks = [...(mc as unknown as { endless: { stands: Map<string, { x: number; y: number }> } }).endless.stands.values()];
    give(mc, "kennel_master");
    for (const u of band(mc)) u.pos = { x: 240, y: 200 };
    next(mc);
    const wolves = () => mc.state.units.filter((u) => u.defId === "wolf" && u.boonPet && u.state !== "dead");
    const first = wolves();
    expect(first.length).toBe((BOONS.kennel_master.effects[0] as { count: number }).count);
    for (const w of first) expect(Math.min(...marks.map((m) => Math.hypot(m.x - w.pos.x, m.y - w.pos.y)))).toBeLessThan(60);
    first[0].hp = 0;
    first[0].state = "dead";
    next(mc);
    const then = wolves().map((u) => u.uid);
    expect(then.length).toBe(first.length);
    expect(then).not.toContain(first[0].uid);
    for (const w of first.slice(1)) expect(then).toContain(w.uid);
  });

  it("a turret drops in its crate beside one of the units, and rolls along with them", () => {
    const mc = runTo(6);
    give(mc, "war_machine");
    next(mc);
    const turret = mc.state.units.find((u) => u.defId === "turret")!;
    expect(Math.min(...band(mc).map((u) => Math.hypot(turret.pos.x - u.pos.x, turret.pos.y - u.pos.y)))).toBeLessThan(60);
    // (The Engineer's crate and his sentry, which has wheels to roll on.)
    expect(entranceOf(turret, "battle")).toBe("forged");
    for (const u of [turret, ...band(mc)]) u.pos = { x: u.pos.x, y: 640 };
    const from = turret.pos.y;
    for (let t = 0; t < 400 && turret.pos.y > from - 100; t++) { mc.tick(); for (const u of foes(mc)) u.hp = u.maxHp; turret.hp = turret.maxHp; }
    expect(turret.pos.y).toBeLessThanOrEqual(from - 100);
  });

  it("companions are as strong as the warband is by then", () => {
    const wolf = (richer: boolean): number => {
      const mc = runTo(6);
      give(mc, "kennel_master");
      if (richer) give(mc, "juggernaut");
      next(mc);
      return mc.state.units.find((u) => u.defId === "wolf" && u.boonPet)!.maxHp;
    };
    const { pct } = BOONS.juggernaut.effects[0] as { pct: number };
    expect(wolf(true) / wolf(false)).toBeGreaterThan(1 + pct * 0.9);
  });
});

// The user, 2027-01-01: "the amount of monsters coming per wave isn't enough", "I want more on screen as well".
describe("the hordes come in groups", () => {
  const foesOf = (mc: MatchController) => mc.state.units.filter((u) => u.team === "enemy" && u.state !== "dead");
  it.each([7, 22, 47])("wave %i comes in many at a time, and never past what there is room for", (wave) => {
    const mc = runTo(wave), room = endlessEnemyActive(wave), up: number[] = [];
    for (let t = 0; t < secToTicks(12); t++) {
      mc.tick();
      for (const u of mc.state.units) if (u.team === "player" && u.state !== "dead") u.hp = u.maxHp;
      up.push(foesOf(mc).length + mc.state.arrivals.length);
    }
    // (The next group waits until all of it fits: a warband that kills slowly has less to face at once.)
    expect(Math.max(...up)).toBeGreaterThan(room / 2);
    expect(up.slice(0, secToTicks(4)).some((n) => n >= endlessGroup(wave))).toBe(true);
    // (Cut in two, a slime is two: those are the few above it.)
    expect(Math.max(...up)).toBeLessThanOrEqual(ENDLESS_ENEMY_ACTIVE_DEEP + 1);
  });
  it("each of them is weaker than its wave, and only they", () => {
    const mc = runTo(22);
    for (let t = 0; t < secToTicks(8) && !foesOf(mc).length; t++) mc.tick();
    const u = foesOf(mc)[0];
    expect(u.horde!.hp).toBeCloseTo(toughness(22).shownHpMult * ENDLESS_EACH.hp);
    expect(u.horde!.dmg).toBeCloseTo(hardness(22).dmg * ENDLESS_EACH.dmg);
    const rare = runTo(23);
    for (let t = 0; t < secToTicks(12) && !foesOf(rare).length; t++) rare.tick();
    expect(foesOf(rare)[0].horde!.hp).toBeGreaterThanOrEqual(toughness(23).shownHpMult);
  });
});
