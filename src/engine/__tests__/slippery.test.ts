// Slippery — the rogue family's shared 50% dodge (kits/slippery.ts). The Outlaw's
// own spec covers how it sits beside Killing Spree; this one pins the family rule:
// who has it, what it covers, and what still lands.
import { describe, expect, it } from "vitest";
import { getUnitDef } from "@/data/units";
import { stepSimulation } from "@/engine/CombatSystem";
import { getKit, type KitCtx } from "@/engine/kits/UnitKit";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { RNG } from "@/utils/rng";
import { battleState, digest, makeDummy, place, runMatch } from "./helpers";

const FAMILY = ["rogue", "outlaw", "assassin", "trickster"];

describe.each(FAMILY)("Slippery — %s", (id) => {
  it("says so on its panel", () => {
    expect(getUnitDef(id).traits?.some((t) => t.name === "Slippery")).toBe(true);
  });

  it("dodges about half of incoming hits", () => {
    const s = battleState(1);
    const unit = place(s, id, "player", 240, 500);
    const ctx = { rng: new RNG(12345), spawnFloatingText: () => {} } as unknown as KitCtx;
    let dodged = 0;
    for (let i = 0; i < 1000; i++) {
      if (getKit(id)!.onWouldTakeDamage!(unit, 10, unit, ctx)) dodged++;
    }
    expect(dodged).toBeGreaterThan(430);
    expect(dodged).toBeLessThan(570);
  });

  it("loses HP only to the hits that connect", () => {
    const s = battleState(7);
    const unit = makeDummy(place(s, id, "player", 240, 500));
    const foe = place(s, "skeleton", "enemy", 240, 470);
    foe.moveSpeed = 0;
    foe.hp = foe.maxHp = 100000;
    const dodges = new Set<string>();
    const hits = new Set<string>();
    for (let i = 0; i < 200; i++) {
      stepSimulation(s);
      for (const f of s.floatingTexts) {
        if (f.value === "Dodge!") dodges.add(f.id);
        else if (f.value === `-${foe.damage}`) hits.add(f.id);
      }
    }
    expect(dodges.size).toBeGreaterThan(0);
    expect(hits.size).toBeGreaterThan(0);
    expect(unit.maxHp - unit.hp).toBe(hits.size * foe.damage);
  });

  it("dodges poison ticks too, but not the effects themselves", () => {
    const s = battleState(3);
    const unit = makeDummy(place(s, id, "player", 240, 700));
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 100));
    applyEffect(unit, makeEffect("stun", { source: foe.uid, durationSec: 12 }));
    applyEffect(
      unit,
      makeEffect("poison", { source: foe.uid, durationSec: 12, damagePerTick: 5, tickIntervalSec: 0.5 })
    );
    expect(unit.effects.some((e) => e.type === "stun")).toBe(true);
    for (let i = 0; i < 180; i++) stepSimulation(s); // 9 s: 17-18 ticks of 5
    const lost = unit.maxHp - unit.hp;
    expect(lost).toBeGreaterThan(0);
    expect(lost).toBeLessThan(17 * 5);
  });
});

describe("Slippery — determinism", () => {
  it("replays byte-identically with the whole family on the field", () => {
    const run = () => digest(runMatch(4242, FAMILY, ["knight", "archer", "mage", "warrior"]).state);
    expect(run()).toBe(run());
  });
});
