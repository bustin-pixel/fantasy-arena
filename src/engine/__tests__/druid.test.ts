// Druid additions: Rejuvenation (instant HoT on the most-wounded nearby ally),
// faster wolf summons, and a reworked Bear Form (80% damage reduction for only
// 5s, still summons/rejuvenates, and +50% healing received).
import { describe, it, expect } from "vitest";
import { reviveUnit, stepSimulation } from "@/engine/CombatSystem";
import type { ItemCarry } from "@/entities/createUnit";
import { getUnitDef } from "@/data/units";
import { resolveLoadoutMods } from "@/data/items";
import { battleState, place, makeDummy } from "./helpers";

describe("Druid — Rejuvenation (HoT)", () => {
  it("lays a regen on a wounded ally that heals over time", () => {
    const s = battleState(1);
    place(s, "summoner", "player", 240, 600);
    const ally = makeDummy(place(s, "skeleton", "player", 240, 500)); // wounded, in range
    ally.maxHp = 45;
    ally.hp = 20;
    makeDummy(place(s, "skeleton", "enemy", 240, 100)); // gives the Druid a target

    for (let i = 0; i < 5; i++) stepSimulation(s);
    expect(ally.effects.some((e) => e.type === "regen")).toBe(true);

    const hp = ally.hp;
    for (let i = 0; i < 45; i++) stepSimulation(s); // past one 2s HoT tick
    expect(ally.hp).toBeGreaterThan(hp);
  });
});

describe("Druid — Bear Form", () => {
  it("takes 80% reduced damage for 5s, then reverts, and still summons", () => {
    const s = battleState(2);
    const druid = place(s, "summoner", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 560)); // a harmless target
    druid.hp = 39; // 30% of 130 → transforms to bear

    stepSimulation(s);
    expect(druid.transformed).toBe(true);
    expect(druid.damageTakenMult).toBeCloseTo(0.2);

    for (let i = 0; i < 105; i++) stepSimulation(s); // past the 5s guard
    expect(druid.damageTakenMult).toBe(1); // reverted to normal toughness
    expect(
      s.units.some((u) => u.defId === "wolf" && u.team === "player")
    ).toBe(true); // it kept summoning as a bear
  });

  it("receives 50% more healing while a bear", () => {
    const s = battleState(3);
    const druid = place(s, "summoner", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 560));
    druid.transformed = true; // already a bear
    druid.hp = 50; // wounded, with headroom
    druid.rejuvCooldown = 9999; // suppress auto-Rejuvenation for a clean read
    druid.effects.push({
      type: "regen",
      ticksLeft: 200,
      healPerTick: 6,
      tickInterval: 40,
      tickCountdown: 40,
      source: druid.uid,
    });

    for (let i = 0; i < 45; i++) stepSimulation(s); // one 2s HoT tick
    expect(druid.hp).toBe(59); // 50 + 6 × 1.5 (bear bonus)
  });

  it("attacks in melee, not with a projectile", () => {
    const s = battleState(4);
    const druid = place(s, "summoner", "player", 240, 600);
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 575)); // adjacent
    druid.transformed = true;
    druid.range = 48; // bear range (as transformDruid sets)
    druid.rejuvCooldown = 9999; // isolate the basic attack
    druid.abilityCooldown = 9999;
    const before = foe.hp;

    let firedProjectile = false;
    for (let i = 0; i < 10; i++) {
      stepSimulation(s);
      if (s.projectiles.some((p) => p.sourceUid === druid.uid)) firedProjectile = true;
    }

    expect(foe.hp).toBeLessThan(before); // it hit something
    expect(firedProjectile).toBe(false); // …in melee, no projectile
  });
});

describe("Druid — Summon Wolves", () => {
  it("summons a spirit wolf on its own team from caster form", () => {
    const s = battleState(5);
    place(s, "summoner", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 300)); // a target to commit to

    // abilityCooldown starts at 0, so the 0.5s summon cast begins at once and
    // fires well within 30 ticks; the Druid is at full HP (caster, not bear).
    for (let i = 0; i < 30; i++) stepSimulation(s);

    expect(
      s.units.some((u) => u.defId === "wolf" && u.team === "player")
    ).toBe(true);
  });
});

// Regression: Bear Form used to hard-set damage 26, so a levelled / geared Druid
// LOST damage by transforming. The claws now carry the caster form's bake:
// round(26 × baseDamage / def.damage) — exactly 26 at level 1 with no gear.
describe("Druid — Bear Form claws carry the level / gear bake", () => {
  const bear = (level: number, items?: ItemCarry) => {
    const s = battleState(1);
    const d = place(s, "summoner", "player", 240, 600, level, items);
    makeDummy(place(s, "skeleton", "enemy", 240, 200));
    const caster = d.damage;
    d.hp = Math.floor(d.maxHp * 0.25);
    stepSimulation(s);
    expect(d.transformed).toBe(true);
    return { caster, bear: d.damage, base: d.baseDamage };
  };

  it("level 1, no gear: exactly 26 (unchanged)", () => {
    expect(getUnitDef("summoner").damage).toBe(12);
    expect(bear(1)).toEqual({ caster: 12, bear: 26, base: 12 });
  });

  it("level 30: 48 — the level bake (12 → 22) carries into the claws", () => {
    expect(bear(30)).toEqual({ caster: 22, bear: 48, base: 22 }); // round(26 × 22 / 12)
  });

  it("level 30 + legendary 3★ weapon: 67, an upgrade over the 31 caster form", () => {
    const mods = resolveLoadoutMods({ weapon: "soldiers_blade:legendary:3" })!;
    const r = bear(30, { mods, owner: "summoner" });
    expect(r.caster).toBe(31); // 12 → 22 (lvl 30) → 31 (+40%)
    expect(r.bear).toBe(67); // round(26 × 31 / 12); was a flat 26 before the fix
    expect(r.bear).toBeGreaterThan(r.caster);
  });
});

// Regression: the tick loop iterates a snapshot taken before the loop, so a
// Druid one-shot earlier in the same tick (by a lower-uid attacker) still got
// its onTick with hp 0 <= 30% and "shapeshifted" as a corpse — then came back
// from a revive as a melee bear. onTick now skips dead units.
describe("Druid — a corpse does not shapeshift", () => {
  /** A ghoul (placed FIRST → lower uid, acts first) one-shots a full-HP Druid. */
  function oneShot() {
    const s = battleState(1);
    const killer = place(s, "ghoul", "enemy", 240, 560); // u0
    const druid = place(s, "summoner", "player", 240, 600); // u1
    // A far-off ally so the Druid's death doesn't end the battle.
    makeDummy(place(s, "skeleton", "player", 40, 780));
    killer.damage = 99999;
    expect(druid.hp).toBe(druid.maxHp);
    let guard = 0;
    while (druid.state !== "dead" && guard++ < 100) stepSimulation(s);
    expect(druid.state).toBe("dead");
    return { s, killer, druid };
  }

  it("killed from full HP by a lower-uid attacker: stays a caster, no 'Bear Form!' shout", () => {
    const { s, druid } = oneShot();
    const def = getUnitDef("summoner");
    for (let i = 0; i < 5; i++) stepSimulation(s);
    expect(druid.transformed).toBe(false);
    expect(
      s.floatingTexts.some((f) => f.value === "Bear Form!" && f.uid === druid.uid)
    ).toBe(false);
    expect(druid.range).toBe(def.range);
    expect(druid.damage).toBe(def.damage);
    expect(druid.damageTakenMult).toBe(1);
    expect(druid.bearGuardTimer).toBe(0);
  });

  it("revived at 50% HP it is a ranged caster again, not a pre-transformed bear", () => {
    const { s, killer, druid } = oneShot();
    const def = getUnitDef("summoner");
    killer.damage = 0;
    killer.hp = killer.maxHp = 100000;
    expect(s.phase).toBe("battle");

    reviveUnit(s, druid, 0.5); // Second Chance / Phoenix Pact / Resurrection path
    expect(druid.hp).toBe(Math.round(druid.maxHp * 0.5)); // above the 30% threshold
    for (let i = 0; i < 5; i++) {
      druid.hp = Math.round(druid.maxHp * 0.5);
      stepSimulation(s);
    }
    expect(druid.transformed).toBe(false);
    expect(druid.range).toBe(def.range);
    expect(druid.damage).toBe(12);
    expect(druid.damageTakenMult).toBe(1);

    // ...and Bear Form is still available to it the normal way.
    druid.hp = Math.floor(druid.maxHp * 0.25);
    stepSimulation(s);
    expect(druid.transformed).toBe(true);
    expect(druid.range).toBe(48);
    expect(druid.damage).toBe(26);
    expect(druid.damageTakenMult).toBe(0.2);
  });
});
