// Damage-over-time through the HP funnel — two regressions:
//
//  1. CREDIT. stepSimulation used to look the DoT's source up AFTER tickEffects
//     had filtered expired effects, and only among burn/poison. So Curse ticks
//     were always "self-inflicted" (scaled by the VICTIM's team mods, no kill
//     credit), the final tick of any burn/poison was self-inflicted too, and a
//     unit carrying a burn and a curse credited the curse to the burn's caster.
//     tickEffects now returns the applier's uid with every tick.
//
//  2. REFRESH. applyEffect used to restart the tick countdown on every refresh,
//     so an effect re-applied faster than its interval never ticked at all —
//     more poisoners dealt LESS poison. A refresh now keeps the running
//     countdown (capped at the incoming interval).
import { describe, it, expect } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyCurse } from "@/engine/AbilitySystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { battleState, place, makeDummy } from "./helpers";
import type { Unit } from "@/types";

/** Keep a unit completely inert for the whole spec (no casts, no Raise Dead). */
function freeze(u: Unit): Unit {
  u.moveSpeed = 0;
  u.damage = 0;
  applyEffect(u, makeEffect("stun", { source: u.uid, durationSec: 600 }));
  return u;
}

/** Fire the REAL Necromancer / Lich Curse resolver at `victim` (2 dmg / 0.5s). */
function curse(caster: Unit, victim: Unit, all: Unit[]): void {
  caster.castTargetUid = victim.uid;
  const ok = applyCurse({
    unit: caster,
    unitsByUid: new Map(all.map((u) => [u.uid, u])),
    spawnVfx: () => {},
  } as never);
  caster.castTargetUid = null;
  expect(ok).toBe(true);
}

/** Step `ticks` times, logging every tick on which `victim` lost HP. */
function hpLog(
  s: SimState,
  victim: Unit,
  ticks: number
): { at: number; lost: number; by: string | null }[] {
  const log: { at: number; lost: number; by: string | null }[] = [];
  let hp = victim.hp;
  for (let i = 0; i < ticks; i++) {
    stepSimulation(s);
    if (victim.hp !== hp) {
      log.push({ at: s.tick, lost: hp - victim.hp, by: victim.attackedByUid });
      hp = victim.hp;
    }
  }
  return log;
}

describe("DoT credit — every tick belongs to whoever applied the effect", () => {
  it("an enemy Lich's Curse is scaled by the ENEMY's damage mult and credited to the Lich", () => {
    const s = battleState(1);
    const victim = freeze(makeDummy(place(s, "skeleton", "player", 240, 600)));
    const lich = freeze(place(s, "lich", "enemy", 240, 100));
    s.teamMods.player.dmgMult = 3; // the victim's own side — must NOT scale the Curse
    s.teamMods.enemy.dmgMult = 5; // the Lich's side

    curse(lich, victim, s.units);
    expect(victim.effects.find((e) => e.type === "curse")?.source).toBe(lich.uid);

    // Exactly one 0.5s Curse tick: 2 × 5 = 10 (it was 2 × 3 = 6, self-sourced).
    expect(hpLog(s, victim, 10)).toEqual([{ at: 10, lost: 10, by: lich.uid }]);
  });

  it("a Curse kill is the caster's kill (Bloodfeast heals the caster's warband)", () => {
    const s = battleState(2);
    const necro = freeze(place(s, "necromancer", "player", 240, 650));
    const ally = freeze(makeDummy(place(s, "skeleton", "player", 300, 650)));
    const victim = freeze(place(s, "skeleton", "enemy", 240, 100));
    victim.hp = 1;
    ally.hp = 500; // wounded, so a Bloodfeast heal is visible
    s.teamMods.player.killHeal = 50; // Bloodfeast: heal the warband on a kill

    curse(necro, victim, s.units);
    for (let i = 0; i < 10; i++) stepSimulation(s);

    expect(victim.state).toBe("dead"); // the Curse tick killed it
    expect(victim.attackedByUid).toBe(necro.uid);
    expect(ally.hp).toBe(550); // kill credit → +50 (was 500: nobody got the kill)
  });

  it.each(["burn", "poison"] as const)(
    "the FINAL tick of a %s is credited to the applier like the others",
    (type) => {
      const s = battleState(3);
      const victim = freeze(makeDummy(place(s, "skeleton", "player", 240, 600)));
      const mage = freeze(place(s, "fire_mage", "enemy", 240, 100));
      s.teamMods.enemy.dmgMult = 2; // the caster's side

      // The Fire Mage's basicShotRider burn numbers (data/units.ts): 7 / 1s for 3s.
      applyEffect(
        victim,
        makeEffect(type, {
          source: mage.uid,
          durationSec: 3,
          damagePerTick: 7,
          tickIntervalSec: 1,
        })
      );

      // Three ticks; the last lands on the tick the effect expires. All 7 × 2,
      // all the mage's (the last one used to be 7, credited to the victim).
      expect(hpLog(s, victim, 70)).toEqual([
        { at: 20, lost: 14, by: mage.uid },
        { at: 40, lost: 14, by: mage.uid },
        { at: 60, lost: 14, by: mage.uid },
      ]);
      expect(victim.effects.some((e) => e.type === type)).toBe(false);
    }
  );

  it("a burn and a curse from different casters: each tick is credited to its own caster", () => {
    const s = battleState(4);
    const victim = freeze(makeDummy(place(s, "skeleton", "player", 240, 600)));
    const mage = freeze(place(s, "fire_mage", "enemy", 200, 100));
    const lich = freeze(place(s, "lich", "enemy", 280, 100));

    curse(lich, victim, s.units); // ticks at 10, 20, 30, …
    for (let i = 0; i < 5; i++) stepSimulation(s);
    applyEffect(
      victim,
      makeEffect("burn", {
        source: mage.uid,
        durationSec: 30,
        damagePerTick: 7,
        tickIntervalSec: 1,
      })
    ); // offset by 5 ticks so it never shares a tick with the Curse: 25, 45, …

    expect(hpLog(s, victim, 40)).toEqual([
      { at: 10, lost: 2, by: lich.uid }, // (was credited to the burn's caster)
      { at: 20, lost: 2, by: lich.uid },
      { at: 25, lost: 7, by: mage.uid },
      { at: 30, lost: 2, by: lich.uid },
      { at: 40, lost: 2, by: lich.uid },
      { at: 45, lost: 7, by: mage.uid },
    ]);
  });
});

describe("DoT refresh — re-applying an effect keeps its tick running", () => {
  function inert(u: Unit): Unit {
    u.moveSpeed = 0;
    u.damage = 0;
    return u;
  }

  it("applyEffect: a refresh carries the running countdown on, capped at the new interval", () => {
    const s = battleState(1);
    const u = place(s, "skeleton", "enemy", 240, 300);
    const poison = (tickIntervalSec: number, damagePerTick = 6) =>
      makeEffect("poison", { source: "x", durationSec: 4, damagePerTick, tickIntervalSec });

    applyEffect(u, poison(1));
    const e = u.effects.find((x) => x.type === "poison")!;
    expect(e.tickCountdown).toBe(20);

    e.tickCountdown = 7; // 13 ticks into its 1s interval
    applyEffect(u, poison(1, 9));
    expect(e.tickCountdown).toBe(7); // NOT restarted at 20
    expect(e.damagePerTick).toBe(9); // the refresh still updates the payload
    expect(e.tickInterval).toBe(20);

    e.tickCountdown = 15;
    applyEffect(u, poison(0.5)); // a faster effect pulls the next tick in…
    expect(e.tickCountdown).toBe(10);
    expect(e.tickInterval).toBe(10);

    e.tickCountdown = 3;
    applyEffect(u, poison(2)); // …a slower one never pushes it out
    expect(e.tickCountdown).toBe(3);
    expect(e.tickInterval).toBe(40);

    // Same rule for a heal-over-time.
    const regen = () =>
      makeEffect("regen", { source: "x", durationSec: 8, healPerTick: 6, tickIntervalSec: 2 });
    applyEffect(u, regen());
    const r = u.effects.find((x) => x.type === "regen")!;
    expect(r.tickCountdown).toBe(40);
    r.tickCountdown = 11;
    applyEffect(u, regen());
    expect(r.tickCountdown).toBe(11);
  });

  it("a 1s-interval poison re-applied every 0.75s ticks once per second (60 over 10s, was 0)", () => {
    const s = battleState(1);
    const victim = inert(makeDummy(place(s, "skeleton", "enemy", 240, 300)));
    const src = inert(place(s, "skeleton", "player", 240, 700));
    src.range = 0; // never reaches, never attacks
    const before = victim.hp;
    const tickedAt: number[] = [];
    for (let i = 0; i < 200; i++) {
      if (i % 15 === 0) {
        applyEffect(
          victim,
          makeEffect("poison", {
            source: src.uid,
            durationSec: 4,
            damagePerTick: 6,
            tickIntervalSec: 1,
          })
        );
      }
      const hp = victim.hp;
      stepSimulation(s);
      if (victim.hp < hp) tickedAt.push(s.tick);
    }
    expect(tickedAt).toEqual([20, 40, 60, 80, 100, 120, 140, 160, 180, 200]);
    expect(before - victim.hp).toBe(60);
  });

  /** Venom Coating exactly as data/boons.ts declares it (rank 1, wave-1 scale). */
  const VENOM = {
    effectType: "poison" as const,
    everyNth: 2,
    durationSec: 4,
    damagePerTick: 6,
    tickIntervalSec: 1,
  };

  /** N zero-damage plain archers (no kit riders) shooting one stationary boss
   *  dummy with Venom Coating on the team; returns total poison damage dealt. */
  function venomRun(attackSpeeds: number[], seconds: number, atkDelayMult = 1): number {
    const s: SimState = battleState(7);
    const boss = makeDummy(place(s, "skeleton", "enemy", 240, 300));
    attackSpeeds.forEach((as, i) => {
      const a = inert(place(s, "skeleton_archer", "player", 150 + i * 60, 420));
      a.attackSpeed = as;
      a.hp = a.maxHp = 100000;
    });
    s.teamMods.player.onHitRiders = [VENOM];
    s.teamMods.player.atkDelayMult = atkDelayMult;
    const before = boss.hp;
    for (let i = 0; i < seconds * 20; i++) stepSimulation(s);
    return before - boss.hp; // attackers deal 0, so every point is poison
  }

  it("Venom Coating over 60s deals its nominal ~6/s whatever the attacker count or speed", () => {
    const nominal = 6 * 60;
    const solo = venomRun([0.85], 60); // one Archer-speed attacker
    const band = venomRun([2.0, 2.0, 1.3, 0.85], 60); // Ogre/Knight/Berserker/Archer cadences
    const bandFast = venomRun([2.0, 2.0, 1.3, 0.85], 60, 1 / 1.8); // +80% attack speed
    const eight = venomRun([2.0, 2.0, 1.3, 0.85, 1.0, 1.0, 1.2, 1.1], 60);

    // One tick a second from the first proc on (59 ticks in 60s) — never more
    // than nominal, and only the opening second (before the first proc) short.
    expect(solo).toBe(354);
    expect(band).toBe(354);
    expect(bandFast).toBe(354);
    expect(eight).toBe(354);
    for (const total of [solo, band, bandFast, eight]) {
      expect(total).toBeLessThanOrEqual(nominal);
      expect(total).toBeGreaterThanOrEqual(nominal * 0.95);
    }
    // More poisoners / faster swings can no longer mean LESS poison
    // (band used to deal under half of nominal, and less than solo).
    expect(band).toBeGreaterThanOrEqual(solo);
    expect(bandFast).toBeGreaterThanOrEqual(band);
    expect(eight).toBeGreaterThanOrEqual(band);
  });

  it("Rogue Venom (3 / 0.5s): full uptime at base speed AND at capped attack speed", () => {
    const run = (atkDelayMult: number, rhythmBonus: number) => {
      const s = battleState(9);
      const boss = makeDummy(place(s, "skeleton", "enemy", 240, 300));
      const rogue = place(s, "rogue", "player", 240, 330);
      rogue.damage = 0; // isolate the poison (kit applies it on every hit)
      rogue.hp = rogue.maxHp = 100000;
      s.teamMods.player.atkDelayMult = atkDelayMult;
      s.teamMods.player.rhythmBonus = rhythmBonus;
      const before = boss.hp;
      for (let i = 0; i < 30 * 20; i++) stepSimulation(s);
      return { dmg: before - boss.hp, swings: rogue.attackCount };
    };
    const base = run(1, 0);
    // Endless: Quickened (+12% → ×1/1.12) and Berserker's Rhythm at its 0.6 cap —
    // swings land under 0.5s apart, which used to mean the poison NEVER ticked.
    const fast = run(1 / 1.12, 0.6);

    // 6 dmg/s at full uptime = 180 over 30s, less the opening wind-up.
    expect(base.dmg).toBe(177);
    expect(fast.dmg).toBe(177);
    expect(fast.swings).toBeGreaterThan(base.swings);
  });
});
