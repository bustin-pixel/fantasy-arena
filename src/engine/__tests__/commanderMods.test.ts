// Commander engine specs — the MatchOptions.commanderMods match input:
// identity/absence keeps sims byte-identical, the teamMods fold lands on the
// player side (with the arena stat mirror), deploy shields apply to deck
// deploys, and the input is recorded in the replay. The new TeamMods reads
// (magicDmgMult / abilityCooldownMult / summonStatPct / abilitiesStartReady)
// are exercised through hand-built states.
import { describe, expect, it } from "vitest";
import {
  BLOODLUST_ATK_FRAC,
  BLOODLUST_LIFESTEAL,
  TALENTS,
  resolveCommanderMods,
} from "@/meta/commander";
import { MatchController, type MatchMode } from "@/engine/MatchController";
import { stepSimulation } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { battleState, digest, makeDummy, place, runMatch } from "./helpers";

const DECK = ["knight", "archer", "warrior", "mage"];

/** A full stat-talent allocation for match-level tests. */
const STAT_ALLOC = {
  sharpened_steel: 3, // +6% dmg
  tempered_plate: 3, // −6% taken
};

describe("commanderMods — the match input", () => {
  it("absent and null are byte-identical to a pre-feature sim", () => {
    const a = runMatch(42, DECK, DECK);
    const b = runMatch(42, DECK, DECK, { commanderMods: null });
    expect(digest(b.state)).toBe(digest(a.state));
  });

  it("same mods + same seed reproduce byte-identically (determinism holds)", () => {
    const mods = resolveCommanderMods(STAT_ALLOC);
    const a = runMatch(42, DECK, DECK, { commanderMods: mods });
    const b = runMatch(42, DECK, DECK, { commanderMods: mods });
    expect(digest(b.state)).toBe(digest(a.state));
  });

  it("folds onto teamMods.player and stat-mirrors onto the arena enemy", () => {
    const mods = resolveCommanderMods({
      ...STAT_ALLOC,
      victory_feast: 2,
      bloodlust: 1,
    });
    const mc = new MatchController(1, DECK, DECK, { commanderMods: mods });
    const t = mc.state.teamMods.player;
    expect(t.dmgMult).toBeCloseTo(1.06);
    expect(t.damageTakenMult).toBeCloseTo(0.94);
    expect(t.killHeal).toBe(12);
    expect(t.atkDelayMult).toBeCloseTo(1 - BLOODLUST_ATK_FRAC);
    expect(t.lifestealBonus).toBeCloseTo(BLOODLUST_LIFESTEAL);
    // Arena mirror: flat stats only (Bloodlust's speed components ride it —
    // that's what keeps the fair fight fair), never procs/lifesteal.
    const e = mc.state.teamMods.enemy;
    expect(e.dmgMult).toBeCloseTo(1.06);
    expect(e.damageTakenMult).toBeCloseTo(0.94);
    expect(e.atkDelayMult).toBeCloseTo(1 - BLOODLUST_ATK_FRAC);
    expect(e.killHeal).toBe(0);
    expect(e.lifestealBonus).toBe(0);
  });

  it("PvE modes install player mods but never mirror to the horde", () => {
    const mods = resolveCommanderMods(STAT_ALLOC);
    const mc = new MatchController(1, DECK, ["skeleton"], {
      mode: "depths",
      floor: 1,
      commanderMods: mods,
    });
    expect(mc.state.teamMods.player.dmgMult).toBeCloseTo(1.06);
    expect(mc.state.teamMods.enemy.dmgMult).toBe(1);
  });

  it("Bulwark Training: deck deploys arrive with the absorb shield", () => {
    const mods = resolveCommanderMods({
      tempered_plate: 2,
      bulwark_training: 2, // 10% of max HP
    });
    const mc = new MatchController(1, DECK, DECK, { commanderMods: mods });
    const u = mc.deploy("player", "knight", { x: 100, y: 500 })!;
    expect(u.shieldHp).toBe(Math.round(u.maxHp * 0.1));
    // The enemy side never got the talent — bare deploys.
    const foe = mc.deploy("enemy", "knight", { x: 100, y: 100 })!;
    expect(foe.shieldHp).toBe(0);
  });

  it("is recorded in the replay exactly when present", () => {
    const mods = resolveCommanderMods(STAT_ALLOC)!;
    const withMods = new MatchController(1, DECK, DECK, { commanderMods: mods });
    expect(withMods.getReplay().commanderMods).toEqual(mods);
    const bare = new MatchController(1, DECK, DECK);
    expect(bare.getReplay().commanderMods).toBeUndefined();
  });
});

describe("commander TeamMods reads (hand-built states)", () => {
  // One attacker vs one skeleton dummy (a SUMMONED defId, so the mage never
  // burns ticks winding up Polymorph — pure basic attacks), total damage read
  // off the dummy. Isolated pairs keep attribution unambiguous.
  const soloDamage = (defId: string, magicMult: number) => {
    const s = battleState(7);
    s.teamMods.player.magicDmgMult = magicMult;
    s.castGraceTicks = 0;
    place(s, defId, "player", 100, 100);
    const dummy = makeDummy(place(s, "skeleton", "enemy", 140, 100));
    for (let i = 0; i < 100; i++) stepSimulation(s);
    return 100000 - dummy.hp;
  };

  it("magicDmgMult scales a magic-school source but not a physical one", () => {
    const baseMage = soloDamage("mage", 1);
    expect(baseMage).toBeGreaterThan(0);
    // ×1.5 exaggerated for a clean read; per-hit rounding allows slack.
    expect(soloDamage("mage", 1.5)).toBeGreaterThan(baseMage * 1.3);
    const baseWarrior = soloDamage("warrior", 1);
    expect(baseWarrior).toBeGreaterThan(0);
    expect(soloDamage("warrior", 1.5)).toBe(baseWarrior);
  });

  // The mage's Polymorph needs a legal (non-summoned) sheep target to begin
  // its cast — a knight dummy qualifies. No damage assertions, so its shield
  // doesn't matter.
  it("abilityCooldownMult shortens the cooldown stamped on cast", () => {
    const run = (mult: number) => {
      const s = battleState(9);
      s.teamMods.player.abilityCooldownMult = mult;
      s.castGraceTicks = 0;
      const mage = place(s, "mage", "player", 100, 100);
      makeDummy(place(s, "knight", "enemy", 200, 100));
      // Step until the mage has begun (and locked in) a cast.
      let guard = 0;
      while (mage.abilityCooldown <= 0 && guard++ < 200) stepSimulation(s);
      return mage.abilityCooldown;
    };
    const base = run(1);
    const reduced = run(0.91); // Keen Focus ×3
    expect(base).toBeGreaterThan(0);
    expect(reduced).toBe(Math.round(base * 0.91));
  });

  it("castTimeMult shortens the cast bar a spell winds up with", () => {
    const castBar = (mult: number) => {
      const s = battleState(13);
      s.teamMods.player.castTimeMult = mult;
      s.castGraceTicks = 0;
      const mage = place(s, "mage", "player", 100, 100);
      makeDummy(place(s, "knight", "enemy", 200, 100));
      let guard = 0;
      while (mage.castTicksMax <= 0 && guard++ < 200) stepSimulation(s);
      return mage.castTicksMax;
    };
    const base = castBar(1);
    expect(base).toBeGreaterThan(1);
    expect(castBar(0.8)).toBe(Math.max(1, Math.round(base * 0.8)));
  });

  it("abilitiesStartReady bypasses the opening cast grace", () => {
    const run = (ready: boolean) => {
      const s = battleState(11);
      s.castGraceTicks = 100;
      s.teamMods.player.abilitiesStartReady = ready;
      const mage = place(s, "mage", "player", 100, 100);
      makeDummy(place(s, "knight", "enemy", 200, 100));
      for (let i = 0; i < 30; i++) stepSimulation(s);
      return mage.castTicks > 0 || mage.abilityCooldown > 0;
    };
    expect(run(false)).toBe(false); // grace holds the cast
    expect(run(true)).toBe(true); // Chronomancer lets it fly
  });
});

// Regression: the Undying Will keystone ("once per battle, each of your units
// survives a killing blow at 1 HP") installs teamMods.player.lastBreath, but the
// funnel also needs unit.cheatDeathReady — and only the Endless controller ever
// armed that. In the Arena and in dungeons the keystone did nothing.
// MatchController.deploy now arms it on every deck deploy.
describe("commander keystone — Undying Will arms on deploy (Arena + dungeons)", () => {
  const keystone = TALENTS.find((t) => t.effect.kind === "lastBreath")!;
  const mods = resolveCommanderMods({ [keystone.id]: 1 } as never);
  const PLAYER = ["knight", "archer", "ogre", "warrior"]; // no summoners: every player unit is a deck deploy
  const FOES = ["berserker", "ogre", "knight", "fire_mage"];

  function run(mode: MatchMode, withKeystone: boolean) {
    const mc = new MatchController(8, PLAYER, mode === "arena" ? FOES : [], {
      mode,
      ...(withKeystone ? { commanderMods: mods } : {}),
      ...(mode === "depths" ? { dungeonId: "fallen_cathedral", floor: 5 } : {}),
    });
    const armedAtFirstSight = new Map<string, boolean>(); // player uid → armed when first seen
    let enemyArmedEver = false;
    const saves = new Map<string, number>(); // uid → "Last Breath!" count
    const seenText = new Set<string>();
    let guard = 0;
    while (
      mc.phase !== "victory" &&
      mc.phase !== "defeat" &&
      mc.phase !== "draw" &&
      guard++ < 8000
    ) {
      mc.tick();
      for (const u of mc.state.units) {
        if (u.team === "player") {
          if (!armedAtFirstSight.has(u.uid)) armedAtFirstSight.set(u.uid, u.cheatDeathReady);
        } else if (u.cheatDeathReady) enemyArmedEver = true;
      }
      for (const f of mc.state.floatingTexts) {
        if (f.value === "Last Breath!" && !seenText.has(f.id)) {
          seenText.add(f.id);
          saves.set(f.uid!, (saves.get(f.uid!) ?? 0) + 1);
        }
      }
    }
    const players = mc.state.units.filter((u) => u.team === "player");
    return { mc, players, armedAtFirstSight, enemyArmedEver, saves };
  }

  it("resolves to the lastBreath team mod", () => {
    expect(keystone.name).toBe("Undying Will");
    expect(mods?.lastBreath).toBe(true);
  });

  it("a deployed unit is armed, survives ONE killing blow at 1 HP, and dies to the next", () => {
    const mc = new MatchController(3, PLAYER, FOES, { commanderMods: mods });
    const archer = mc.deploy("player", "archer", { x: 240, y: 700 })!;
    const foe = mc.deploy("enemy", "ogre", { x: 240, y: 100 })!;
    expect(archer.cheatDeathReady).toBe(true); // armed by deploy()
    expect(foe.cheatDeathReady).toBe(false); // the keystone does not mirror to the AI

    let guard = 0;
    while (mc.phase !== "battle" && guard++ < 4000) mc.tick();
    expect(mc.phase).toBe("battle");

    /** One tick in which the ONLY damage is a single lethal burn tick on the
     *  archer (every enemy is held stunned, so exactly one blow lands). */
    const lethalBlow = (): void => {
      for (const u of mc.state.units) {
        if (u.team !== "enemy") continue;
        u.hp = u.maxHp;
        applyEffect(u, makeEffect("stun", { source: u.uid, durationSec: 5 }));
      }
      applyEffect(
        archer,
        makeEffect("burn", {
          source: archer.uid,
          durationSec: 0.05,
          damagePerTick: 99999,
          tickIntervalSec: 0.05,
        })
      );
      mc.tick();
    };

    lethalBlow();
    expect(archer.state).not.toBe("dead"); // survived the killing blow…
    expect(archer.hp).toBe(1); // …at 1 HP
    expect(archer.cheatDeathReady).toBe(false); // charge spent
    expect(
      mc.state.floatingTexts.filter((f) => f.value === "Last Breath!" && f.uid === archer.uid)
    ).toHaveLength(1);

    lethalBlow();
    expect(archer.state).toBe("dead"); // once per battle — no second save
  });

  it.each<MatchMode>(["arena", "depths"])(
    "%s: every deck unit deploys armed and each fallen unit was saved exactly once",
    (mode) => {
      const r = run(mode, true);
      expect(r.mc.state.teamMods.player.lastBreath).toBe(true);
      expect(r.players.length).toBeGreaterThan(0);
      for (const u of r.players) expect(r.armedAtFirstSight.get(u.uid)).toBe(true);
      expect(r.enemyArmedEver).toBe(false);

      const dead = r.players.filter((u) => u.state === "dead");
      expect(dead.length).toBeGreaterThan(0); // units did take killing blows
      for (const u of dead) expect(r.saves.get(u.uid)).toBe(1);
      for (const n of r.saves.values()) expect(n).toBe(1); // never twice
      const playerUids = new Set(r.players.map((u) => u.uid));
      for (const uid of r.saves.keys()) expect(playerUids.has(uid)).toBe(true);
    }
  );

  it.each<MatchMode>(["arena", "depths"])(
    "%s: without the keystone nothing is armed and nobody is saved",
    (mode) => {
      const r = run(mode, false);
      expect(r.mc.state.teamMods.player.lastBreath).toBe(false);
      expect([...r.armedAtFirstSight.values()].some(Boolean)).toBe(false);
      expect(r.saves.size).toBe(0);
      // …and a talent-less commander is still byte-identical to no commander.
      const none = resolveCommanderMods({} as never);
      const a = runMatch(42, DECK, DECK);
      const b = runMatch(42, DECK, DECK, { commanderMods: none });
      expect(digest(b.state)).toBe(digest(a.state));
    }
  );
});
