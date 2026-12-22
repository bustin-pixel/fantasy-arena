// Aegis Knight behavior (kits/aegisKnight.ts + data-driven Warded): immunity to
// burn/slow/poison, and the magic soak that banks overhealth shield.
import { describe, it, expect } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { battleState, place } from "./helpers";

describe("Aegis Knight — Warded (data-driven immunity)", () => {
  it("drops burn / slow / poison but not stun", () => {
    const s = battleState(12);
    const aegis = place(s, "aegis_knight", "player", 240, 560);

    applyEffect(aegis, makeEffect("burn", { source: "x", durationSec: 3, damagePerTick: 5, tickIntervalSec: 1 }));
    applyEffect(aegis, makeEffect("slow", { source: "x", durationSec: 3, magnitude: 0.5 }));
    applyEffect(aegis, makeEffect("poison", { source: "x", durationSec: 3, damagePerTick: 3, tickIntervalSec: 0.5 }));
    expect(aegis.effects.some((e) => ["burn", "slow", "poison"].includes(e.type))).toBe(false);

    applyEffect(aegis, makeEffect("stun", { source: "x", durationSec: 1 }));
    expect(aegis.effects.some((e) => e.type === "stun")).toBe(true); // not warded vs stun
  });
});

describe("Aegis Knight — magic soak", () => {
  it("soaks a magic hit into shield instead of taking full HP damage", () => {
    const s = battleState(13);
    const aegis = place(s, "aegis_knight", "player", 240, 560);
    aegis.moveSpeed = 0; // stay put so it soaks rather than closing for a Backlash
    place(s, "fire_mage", "enemy", 240, 400); // magic-school caster in range

    for (let i = 0; i < 80; i++) stepSimulation(s);

    expect(aegis.shieldHp).toBeGreaterThan(0); // banked absorbed magic
    expect(aegis.hp).toBeGreaterThan(aegis.maxHp * 0.7); // most of it was soaked
  });
});

// Regression: the bank did `shieldHp = min(120, shieldHp + bank)`, so ANY magic
// hit clamped a larger shield from another source (Sanctuary caps at 150) down
// to 120. The cap now only limits what banking can build UP to.
describe("Aegis Knight — the 120 bank cap never shrinks a bigger shield", () => {
  /** A stationary Aegis Knight with a pre-set shield takes `hits` Fire Mage
   *  basic attacks (20 magic → 5 leaks through the soak, 12 is banked). */
  function hitWithShield(shield: number, hits = 1) {
    const s = battleState(6);
    const aegis = place(s, "aegis_knight", "player", 240, 600);
    aegis.moveSpeed = 0;
    aegis.shieldHp = aegis.shieldHpMax = shield;
    const mage = place(s, "fire_mage", "enemy", 240, 450);
    mage.abilityCooldown = 999999; // basic attack only: 20 magic damage
    mage.moveSpeed = 0;
    let landed = 0;
    let guard = 0;
    while (landed < hits && guard++ < 400) {
      const before = aegis.shieldHp;
      stepSimulation(s);
      if (aegis.shieldHp !== before) landed++;
    }
    expect(landed).toBe(hits);
    return aegis;
  }

  it("a 150 shield (Sanctuary's cap) only loses the 5 it actually absorbed: 145, not 120", () => {
    const a = hitWithShield(150);
    expect(a.shieldHp).toBe(145);
    expect(a.shieldHpMax).toBeGreaterThanOrEqual(a.shieldHp); // bar never over-full
    expect(a.hp).toBe(a.maxHp);
  });

  it("…and keeps eroding only by real damage: 150 → 145 → 140 → 135", () => {
    expect(hitWithShield(150, 3).shieldHp).toBe(135);
  });

  it("a 100 shield still GROWS toward the cap (100 − 5 absorbed + 12 banked = 107)", () => {
    const a = hitWithShield(100);
    expect(a.shieldHp).toBe(107);
    expect(a.shieldHpMax).toBe(120);
    expect(a.hp).toBe(a.maxHp);
  });

  it("banking still stops at 120 (115 − 5 + 12 = 122 → 120)", () => {
    const a = hitWithShield(115);
    expect(a.shieldHp).toBe(120);
    expect(a.shieldHpMax).toBe(120);
  });
});
