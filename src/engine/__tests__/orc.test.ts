// Orc — Charge: when its target is out of melee reach, the Orc commits to a fast
// dash (not a teleport) and SLAMS on contact for bonus damage + a brief stun. The
// kit arms the rush (fireAbility); the engine's stepCharge drives it; the kit's
// onChargeContact resolves the slam.
import { describe, it, expect } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { battleState, place, makeDummy } from "./helpers";

describe("Orc — Charge", () => {
  it("rushes a distant target and slams it (damage + stun) on contact", () => {
    const s = battleState(1);
    const orc = place(s, "orc", "player", 240, 600);
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 300)); // ~300px away
    const startY = orc.pos.y;
    const startHp = foe.hp;

    // Run until the rush connects (the foe first takes damage).
    let guard = 0;
    while (foe.hp === startHp && guard++ < 120) stepSimulation(s);

    expect(orc.pos.y).toBeLessThan(startY - 100); // it dashed a long way in
    expect(foe.hp).toBeLessThan(startHp); // slammed for bonus damage
    expect(foe.effects.some((e) => e.type === "stun")).toBe(true); // + a stagger
  });

  it("scared in the middle of it he runs away like anybody else, then charges on", () => {
    const s = battleState(1);
    const orc = place(s, "orc", "player", 240, 600);
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 200));
    let guard = 0;
    while (orc.chargeTicks === 0 && guard++ < 50) stepSimulation(s);
    for (let i = 0; i < 3; i++) stepSimulation(s);
    const [y, left] = [orc.pos.y, orc.chargeTicks];
    applyEffect(orc, makeEffect("fear", { source: foe.uid, durationSec: 1 }));
    for (let i = 0; i < 15; i++) stepSimulation(s);
    expect(orc.pos.y).toBeGreaterThan(y + 20);
    expect(orc.chargeTicks).toBe(left);
    const hp = foe.hp;
    guard = 0;
    while (foe.hp === hp && guard++ < 60) stepSimulation(s);
    expect(foe.effects.some((e) => e.type === "stun")).toBe(true);
  });
});
