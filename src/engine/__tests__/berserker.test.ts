// Berserker Bloodrage additions: Last Stand (once per life, a killing blow leaves
// it at 1 HP and unkillable for 5s) and Bloodthirst (each kill restores 5% max HP).
import { describe, it, expect } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { MatchController, type MatchMode } from "@/engine/MatchController";
import type { ItemCarry } from "@/entities/createUnit";
import { getUnitDef } from "@/data/units";
import { resolveLoadoutMods } from "@/data/items";
import type { ItemLoadout, Unit } from "@/types";
import { battleState, place, makeDummy } from "./helpers";

describe("Berserker — Last Stand", () => {
  it("survives a killing blow at 1 HP, unkillable, once per life", () => {
    const s = battleState(1);
    const zerk = place(s, "berserker", "player", 240, 600);
    place(s, "knight", "enemy", 240, 560); // a real attacker (18 dmg)
    zerk.hp = 5; // the knight's next hit would kill it

    for (let i = 0; i < 6; i++) stepSimulation(s);

    expect(zerk.lastStandUsed).toBe(true);
    expect(zerk.state).not.toBe("dead");
    expect(zerk.hp).toBe(1);
    expect(zerk.effects.some((e) => e.type === "death_immune")).toBe(true);
  });
});

describe("Berserker — Bloodthirst", () => {
  it("restores 5% of max HP when it lands a killing blow", () => {
    const s = battleState(2);
    const zerk = place(s, "berserker", "player", 240, 600);
    const prey = makeDummy(place(s, "skeleton", "enemy", 240, 575));
    prey.hp = 10; // killable in one hit
    prey.maxHp = 10;
    zerk.hp = 100; // headroom below maxHp 160 so the heal isn't capped

    for (let i = 0; i < 5; i++) stepSimulation(s);

    expect(prey.state).toBe("dead");
    expect(zerk.hp).toBe(108); // 100 + 5% of 160
  });
});

// Regression: Bloodrage recomputes `damage` every tick. It used to do so from the
// static def.damage, throwing away the level / item / mirror bake on the very
// first tick; it now scales from unit.baseDamage (the spawn-time bake).
describe("Berserker — Bloodrage scales from the baked damage (level + gear)", () => {
  const WEAPON: ItemLoadout = { weapon: "soldiers_blade:legendary:3" };
  const carry = (defId: string): ItemCarry => {
    const mods = resolveLoadoutMods(WEAPON);
    if (!mods) throw new Error("empty loadout");
    return { mods, owner: defId };
  };
  /** Step until `dummy` first loses HP; return the size of that first hit. */
  const firstHit = (s: SimState, dummy: Unit, cap = 200): number => {
    const start = dummy.hp;
    for (let i = 0; i < cap; i++) {
      stepSimulation(s);
      if (dummy.hp < start) return start - dummy.hp;
    }
    return 0;
  };

  it("level 1, no gear: 14 at full HP, +90% scaled by missing HP (unchanged numbers)", () => {
    const s = battleState(1);
    const zerk = place(s, "berserker", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 100)); // far off — nothing gets hit
    expect(getUnitDef("berserker").damage).toBe(14);
    expect(zerk.baseDamage).toBe(14);

    stepSimulation(s);
    expect(zerk.damage).toBe(14); // full HP

    zerk.hp = zerk.maxHp / 2; // 80 of 160
    stepSimulation(s);
    expect(zerk.damage).toBe(20); // round(14 × 1.45)

    zerk.hp = 1;
    stepSimulation(s);
    expect(zerk.damage).toBe(27); // round(14 × (1 + 159/160 × 0.9))
    expect(zerk.baseDamage).toBe(14); // the base itself never drifts
  });

  it("level 30 + legendary 3★ weapon: keeps the 36 bake at full HP and rages up from there", () => {
    const s = battleState(1);
    const zerk = place(s, "berserker", "player", 240, 600, 30, carry("berserker"));
    makeDummy(place(s, "skeleton", "enemy", 240, 100));
    // Level 30 = ×1.87 dmg, legendary 3★ weapon = ×1.40 → 14 → 26 → 36.
    expect(zerk.damage).toBe(36);
    expect(zerk.baseDamage).toBe(36);

    stepSimulation(s);
    expect(zerk.hp).toBe(zerk.maxHp);
    expect(zerk.damage).toBe(36); // was 14 before the fix

    zerk.hp = zerk.maxHp / 2;
    stepSimulation(s);
    expect(zerk.damage).toBe(52); // round(36 × 1.45)

    zerk.hp = zerk.maxHp; // healed back up → back to the bake, not above it
    stepSimulation(s);
    expect(zerk.damage).toBe(36);
    expect(zerk.baseDamage).toBe(36);
  });

  it("the bake reaches the target: first hit 36 (maxed) vs 14 (bare)", () => {
    const hit = (level: number, items?: ItemCarry): number => {
      const s = battleState(7);
      place(s, "berserker", "player", 240, 600, level, items);
      const dummy = makeDummy(place(s, "skeleton", "enemy", 240, 575));
      return firstHit(s, dummy);
    };
    expect(hit(1)).toBe(14);
    expect(hit(30, carry("berserker"))).toBe(36);
  });

  it.each<MatchMode>(["arena", "depths", "endless"])(
    "a deployed level-30 geared Berserker still hits for 36 after the first tick (%s)",
    (mode) => {
      const mc = new MatchController(
        11,
        ["berserker", "knight", "archer", "ogre"],
        mode === "arena" ? ["knight", "archer", "ogre", "warrior"] : [],
        {
          mode,
          unitLevels: { berserker: 30 },
          itemLoadouts: { berserker: WEAPON },
        }
      );
      const zerk = mc.deploy("player", "berserker", { x: 240, y: 700 });
      expect(zerk).not.toBeNull();
      expect(zerk!.damage).toBe(36);
      let guard = 0;
      while (mc.state.tick < 1 && guard++ < 2000) mc.tick();
      expect(mc.state.tick).toBeGreaterThanOrEqual(1);
      expect(zerk!.hp).toBe(zerk!.maxHp);
      expect(zerk!.damage).toBe(36);
    }
  );

  it("the Arena AI's mirrored Berserker (enemyLevel 30) keeps its 26", () => {
    const mc = new MatchController(
      3,
      ["knight", "archer", "ogre", "warrior"],
      ["berserker", "knight", "archer", "ogre"],
      { unitLevels: { knight: 30, archer: 30, ogre: 30, warrior: 30 } }
    );
    const zerk = mc.deploy("enemy", "berserker", { x: 240, y: 100 });
    expect(zerk!.level).toBe(30);
    expect(zerk!.damage).toBe(26); // 14 × 1.87
    mc.deploy("player", "knight", { x: 240, y: 700 });
    let guard = 0;
    while (mc.state.tick < 1 && guard++ < 2000) mc.tick();
    expect(mc.state.tick).toBeGreaterThanOrEqual(1);
    expect(zerk!.hp).toBe(zerk!.maxHp);
    expect(zerk!.damage).toBe(26);
  });
});
