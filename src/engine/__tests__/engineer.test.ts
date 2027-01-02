// Engineer: the Deploy Turret active (builds a stationary ranged construct on a
// 9s cooldown) and the Field Repairs passive (every 2s it heals itself and
// nearby turrets).
import { describe, it, expect } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { bodyOf } from "@/assets/bodies";
import { createUnit } from "@/entities/createUnit";
import { CALLED_LIFE } from "@/engine/Called";
import { battleState, place, makeDummy } from "./helpers";

const turretCount = (s: SimState) =>
  s.units.filter((u) => u.defId === "turret" && u.state !== "dead").length;

describe("Engineer", () => {
  it("Deploy Turret builds a turret beside it, which rolls as fast as he walks", () => {
    const s = battleState(1);
    const eng = place(s, "engineer", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 420)); // a target so it engages

    for (let i = 0; i < 4; i++) stepSimulation(s); // Deploy fires ~tick 1

    const turret = s.units.find((u) => u.defId === "turret" && u.team === "player");
    expect(turret).toBeTruthy();
    expect(turret!.moveSpeed).toBe(eng.moveSpeed);
    // It looks like the Deep Forge's, and is what it always was.
    expect(bodyOf(turret!)).toBe("sentry");
    const plain = createUnit("turret", "player", { x: 0, y: 0 }, eng.level);
    expect([turret!.maxHp, turret!.damage, turret!.range]).toEqual([Math.round(plain.maxHp * CALLED_LIFE), plain.damage, plain.range]);
    expect(
      Math.hypot(turret!.pos.x - eng.pos.x, turret!.pos.y - eng.pos.y)
    ).toBeLessThan(70); // built right beside the engineer
  });

  it("its turrets roll after the fight, shooting as they go; the Ancient Automaton's stay where they are", () => {
    const far = (maker: string, team: "player" | "enemy") => {
      const s = battleState(5);
      const by = place(s, maker, team, 240, team === "player" ? 620 : 120);
      const foe = makeDummy(place(s, "knight", team === "player" ? "enemy" : "player", 240, team === "player" ? 330 : 420));
      for (let i = 0; i < 400 && !s.units.some((u) => u.defId === "turret"); i++) stepSimulation(s);
      const turret = s.units.find((u) => u.defId === "turret")!, from = { ...turret.pos };
      const shots = turret.attackCount;
      for (let i = 0; i < 160; i++) { stepSimulation(s); for (const u of [by, foe, turret]) u.hp = u.maxHp; }
      return { rolled: Math.hypot(turret.pos.x - from.x, turret.pos.y - from.y), shot: turret.attackCount - shots };
    };
    const his = far("engineer", "player");
    expect(his.rolled).toBeGreaterThan(60);
    expect(his.shot).toBeGreaterThan(0);
    expect(far("ancient_automaton", "enemy").rolled).toBeLessThan(3);
  });

  it("Field Repairs heals itself and nearby turrets over time", () => {
    const s = battleState(2);
    const eng = place(s, "engineer", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 420));

    for (let i = 0; i < 4; i++) stepSimulation(s);
    const turret = s.units.find((u) => u.defId === "turret" && u.team === "player")!;
    eng.hp = eng.maxHp - 40;
    turret.hp = turret.maxHp - 30;

    for (let i = 0; i < 60; i++) stepSimulation(s); // ~3s — at least one repair tick

    expect(eng.hp).toBeGreaterThan(eng.maxHp - 40); // self-repaired
    expect(turret.hp).toBeGreaterThan(turret.maxHp - 30); // turret repaired
  });

  it("stops Field Repairs while stunned (stun now punishes the fort)", () => {
    const s = battleState(4);
    const eng = place(s, "engineer", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 420)); // deals no damage
    eng.hp = eng.maxHp - 40; // wounded
    applyEffect(eng, makeEffect("stun", { source: "x", durationSec: 20 }));
    const hpBefore = eng.hp;

    for (let i = 0; i < 60; i++) stepSimulation(s); // ~3s — would be repair ticks
    expect(eng.hp).toBe(hpBefore); // no self-repair while stunned
  });

  it("respects the 9s Deploy cooldown (one turret per cooldown)", () => {
    const s = battleState(3);
    place(s, "engineer", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 420));

    for (let i = 0; i < 150; i++) stepSimulation(s); // ~7.5s < 9s
    expect(turretCount(s)).toBe(1);
    for (let i = 0; i < 60; i++) stepSimulation(s); // past 9s
    expect(turretCount(s)).toBe(2);
  });
});
