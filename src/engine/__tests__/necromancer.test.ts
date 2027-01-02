// The reworked Necromancer: Raise Dead is now a passive that raises two skeletons at
// once every 5s, one that fights hand to hand and one with a bow; Terrify and Curse are two active casts (Curse, a heavy DoT, fires on
// its long cooldown, otherwise Terrify). Each is exercised in isolation.
import { describe, it, expect } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { battleState, place, makeDummy } from "./helpers";

const mine = (s: ReturnType<typeof battleState>, defId: string) =>
  s.units.filter((u) => u.defId === defId && u.team === "player" && u.state !== "dead");
const playerSkeletons = (s: ReturnType<typeof battleState>) =>
  mine(s, "skeleton").length + mine(s, "raised_archer").length;

describe("Necromancer — Raise Dead (passive summon)", () => {
  it("continuously raises skeletons over time", () => {
    const s = battleState(1);
    place(s, "necromancer", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 80)); // far, unkillable target
    expect(playerSkeletons(s)).toBe(0);

    for (let i = 0; i < 230; i++) stepSimulation(s); // ~11.5s → two 5s ticks
    expect(playerSkeletons(s)).toBeGreaterThanOrEqual(2);
  });

  it("raises two at once: one in front, one with a bow beside it", () => {
    const s = battleState(1);
    const necro = place(s, "necromancer", "player", 240, 600);
    makeDummy(place(s, "ogre", "enemy", 240, 80));
    for (let i = 0; i < 99; i++) stepSimulation(s);
    expect(playerSkeletons(s)).toBe(0);
    stepSimulation(s); // five seconds: both on the same tick
    const [fighter] = mine(s, "skeleton");
    const [bowman] = mine(s, "raised_archer");
    expect(playerSkeletons(s)).toBe(2);
    expect([fighter.spawnedBy, bowman.spawnedBy]).toEqual([necro.uid, necro.uid]);
    expect(fighter.range).toBeLessThan(60);
    expect(bowman.range).toBeGreaterThan(140);
    expect(Math.hypot(fighter.pos.x - bowman.pos.x, fighter.pos.y - bowman.pos.y)).toBeGreaterThan(25);
  });

  it("the one with the bow is up out of the ground before it shoots", () => {
    const s = battleState(1);
    const necro = place(s, "necromancer", "player", 240, 600);
    const foe = makeDummy(place(s, "ogre", "enemy", 240, 500));
    for (let i = 0; i < 100; i++) stepSimulation(s);
    const bowman = mine(s, "raised_archer")[0];
    expect(Math.hypot(bowman.pos.x - foe.pos.x, bowman.pos.y - foe.pos.y)).toBeLessThan(bowman.range);
    const arrows = () => s.projectiles.filter((p) => p.sourceUid === bowman.uid).length;
    for (let i = 0; i < 11; i++) { stepSimulation(s); expect(arrows()).toBe(0); }
    let shot = false;
    for (let i = 0; i < 20; i++) { stepSimulation(s); shot ||= arrows() > 0; }
    expect(shot).toBe(true);
    expect(necro.state).not.toBe("dead");
  });

  it("with room for one only, raises the sort it has fewer of", () => {
    const s = battleState(1);
    place(s, "necromancer", "player", 240, 600).curseCooldown = 9999;
    makeDummy(place(s, "ogre", "enemy", 240, 80));
    const run = (n: number) => { for (let i = 0; i < n; i++) stepSimulation(s); };
    for (let i = 0; i < 12 && playerSkeletons(s) < 3; i++) run(100); // as many as he may have
    expect([mine(s, "skeleton").length, mine(s, "raised_archer").length]).toEqual([2, 1]);
    run(200);
    expect(playerSkeletons(s)).toBe(3);
    // (Who is raised is the one he lacks, so there is always one of each.)
    for (const [gone, left] of [["raised_archer", [2, 1]], ["skeleton", [2, 1]], ["raised_archer", [2, 1]]] as const) {
      const u = mine(s, gone)[0];
      u.hp = 0;
      u.state = "dead";
      run(100);
      expect([gone, mine(s, "skeleton").length, mine(s, "raised_archer").length]).toEqual([gone, ...left]);
    }
  });

  it("the Lich, who shares his spells, still raises one at a time and none with a bow", () => {
    const s = battleState(1);
    place(s, "lich", "enemy", 240, 120);
    makeDummy(place(s, "ogre", "player", 240, 640));
    for (let i = 0; i < 100; i++) stepSimulation(s);
    const his = s.units.filter((u) => u.team === "enemy" && u.defId !== "lich").map((u) => u.defId);
    expect(his).toEqual(["skeleton"]);
  });

  it("raises nothing while stunned (stun now answers the summon pressure)", () => {
    const s = battleState(5);
    const necro = place(s, "necromancer", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 80)); // far, unkillable target
    // Hold it stunned across the raise-ticks it would otherwise hit.
    applyEffect(necro, makeEffect("stun", { source: "x", durationSec: 20 }));

    for (let i = 0; i < 230; i++) stepSimulation(s); // ~11.5s — two 5s raise-ticks
    expect(playerSkeletons(s)).toBe(0); // every raise suppressed by the stun
  });
});

describe("Necromancer — Curse (DoT cast)", () => {
  it("afflicts its target with a curse that deals damage over time", () => {
    const s = battleState(2);
    place(s, "necromancer", "player", 240, 600);
    const victim = makeDummy(place(s, "skeleton", "enemy", 240, 480)); // in range

    for (let i = 0; i < 40; i++) stepSimulation(s); // past the 1.5s curse cast
    expect(victim.effects.some((e) => e.type === "curse")).toBe(true);

    const hp = victim.hp;
    for (let i = 0; i < 25; i++) stepSimulation(s); // > one curse tick
    expect(victim.hp).toBeLessThan(hp); // the curse keeps ticking
  });
});

describe("Necromancer — Terrify (fear cast)", () => {
  it("terrifies nearby enemies when Curse is on cooldown", () => {
    const s = battleState(3);
    const necro = place(s, "necromancer", "player", 240, 600);
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 480)); // within fear reach
    necro.curseCooldown = 9999; // force it to choose Terrify, not Curse

    for (let i = 0; i < 30; i++) stepSimulation(s); // past the 1.2s terrify cast
    expect(foe.effects.some((e) => e.type === "fear")).toBe(true);
  });

  it("does not scare a boss, and does not waste the cast on him alone", () => {
    const s = battleState(3);
    const necro = place(s, "necromancer", "player", 240, 600);
    const boss = makeDummy(place(s, "dire_alpha", "enemy", 240, 480));
    boss.abilityCooldown = 9999; // (nobody casts from between his teeth)
    necro.curseCooldown = 9999;
    for (let i = 0; i < 40; i++) {
      stepSimulation(s);
      expect(necro.castTicks).toBe(0);
      expect(boss.effects.some((e) => e.type === "fear")).toBe(false);
    }
    // With a lackey in reach too he wails: the lackey runs, the boss does not.
    const lackey = makeDummy(place(s, "skeleton", "enemy", 280, 480));
    let ran = false;
    for (let i = 0; i < 40; i++) {
      stepSimulation(s);
      ran ||= lackey.effects.some((e) => e.type === "fear");
      expect(boss.effects.some((e) => e.type === "fear")).toBe(false);
    }
    expect(ran).toBe(true);
  });
});
