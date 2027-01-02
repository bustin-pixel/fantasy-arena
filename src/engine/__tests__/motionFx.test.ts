// MotionFx — the presentation-only battle motion (hit impact + depth).
//
// It reads snapshots and never writes them, so these specs drive it with
// hand-built snapshots and explicit wall-clock times rather than a real match.

import { beforeEach, describe, expect, it } from "vitest";
import { createUnit } from "@/entities/createUnit";
import {
  fallPhase,
  observeMotion,
  resetMotion,
  unitMotion,
} from "@/engine/MotionFx";
import type { BattleSnapshot, Unit } from "@/types";
import { HIT_FLASH_TICKS } from "@/utils/constants";

function snap(
  tick: number,
  units: Unit[],
  phase: BattleSnapshot["phase"] = "battle"
): BattleSnapshot {
  return {
    tick,
    phase,
    units,
    projectiles: [],
    floatingTexts: [],
    vfx: [],
    traps: [],
    clockTicks: 0,
    waveBanner: null,
  };
}

/** A warrior below and an orc above it, already on the field. */
function duel() {
  const warrior = createUnit("warrior", "player", { x: 200, y: 400 });
  const orc = createUnit("orc", "enemy", { x: 200, y: 360 });
  return { warrior, orc };
}

const T = 100; // wall clock, seconds

describe("MotionFx", () => {
  beforeEach(() => resetMotion());

  it("a direct hit flashes white, then knocks the victim away from its attacker", () => {
    const { warrior, orc } = duel();
    observeMotion(snap(1, [warrior, orc]), T);

    warrior.hitFlash = HIT_FLASH_TICKS;
    warrior.attackedByUid = orc.uid;
    observeMotion(snap(2, [warrior, orc]), T + 0.05);

    const flash = unitMotion(warrior, 0, 0, T + 0.05);
    expect(flash.white).toBeCloseTo(0.9);
    // Hit-stop: frozen in place for the first beat.
    expect(flash.dy).toBe(0);

    // After the freeze it slides away from the orc (which is above it: +y)
    // and hops up off the ground.
    const pushed = unitMotion(warrior, 0, 0, T + 0.05 + 0.065 + 0.08);
    expect(pushed.dy).toBeGreaterThan(2);
    expect(Math.abs(pushed.dx)).toBeLessThan(0.01);
    expect(pushed.lift).toBeGreaterThan(0);

    // ...and it is all over within a second.
    const later = unitMotion(warrior, 0, 0, T + 1);
    expect(later.white).toBe(0);
    expect(later.dy).toBe(0);
    expect(later.lift).toBe(0);
  });

  it("a burn tick flashes softly but never knocks back or hops", () => {
    const { warrior, orc } = duel();
    warrior.effects.push({
      type: "burn",
      ticksLeft: 60,
      tickInterval: 20,
      tickCountdown: 20,
      damagePerTick: 3,
      source: orc.uid,
    });
    observeMotion(snap(1, [warrior, orc]), T);
    warrior.hitFlash = HIT_FLASH_TICKS;
    warrior.attackedByUid = orc.uid;
    observeMotion(snap(2, [warrior, orc]), T + 0.05);

    expect(unitMotion(warrior, 0, 0, T + 0.05).white).toBeCloseTo(0.45);
    const after = unitMotion(warrior, 0, 0, T + 0.2);
    expect(after.dx).toBe(0);
    expect(after.dy).toBe(0);
    expect(after.lift).toBe(0);
  });

  it("a killed body stays down where it fell, then fades and leaves the floor clear", () => {
    const { warrior, orc } = duel();
    observeMotion(snap(1, [warrior, orc]), T);
    orc.state = "dead";
    orc.attackedByUid = warrior.uid;
    observeMotion(snap(2, [warrior, orc]), T + 0.05);

    const fallen = unitMotion(orc, 0, 1, T + 0.05 + 0.14 + 0.33);
    expect(fallen.hidden).toBe(false);
    expect(fallen.alpha).toBe(1);
    // Knocked back, away from the warrior below it (-y), and it stays there.
    expect(fallen.dy).toBeLessThan(-8);
    expect(unitMotion(orc, 0, 1, T + 1).alpha).toBe(1);

    const fading = unitMotion(orc, 0, 1, T + 0.05 + 2.3);
    expect(fading.alpha).toBeGreaterThan(0);
    expect(fading.alpha).toBeLessThan(1);

    expect(unitMotion(orc, 0, 1, T + 3).hidden).toBe(true);
  });

  it("units on the field when it starts stay put; later arrivals drop in", () => {
    const { warrior, orc } = duel();
    observeMotion(snap(1, [warrior], "deployment"), T);
    expect(unitMotion(warrior, 0, 0, T).lift).toBe(0);

    observeMotion(snap(2, [warrior, orc], "deployment"), T + 0.05);
    const falling = unitMotion(orc, 0, 0, T + 0.1);
    expect(falling.lift).toBeGreaterThan(40);
    expect(unitMotion(orc, 0, 0, T + 1).lift).toBe(0);
  });

  it("a turn is instant: no held old direction", () => {
    const { warrior } = duel();
    warrior.facing = 1;
    observeMotion(snap(1, [warrior]), T);
    unitMotion(warrior, 1, 0, T);

    warrior.facing = -1;
    observeMotion(snap(2, [warrior]), T + 0.05);
    expect(unitMotion(warrior, 7, 0, T + 0.05).dir8).toBe(7);
  });

  it("observing and drawing never mutate the snapshot", () => {
    const { warrior, orc } = duel();
    const s1 = snap(1, [warrior, orc]);
    observeMotion(s1, T);
    warrior.hitFlash = HIT_FLASH_TICKS;
    warrior.attackedByUid = orc.uid;
    orc.state = "dead";
    const s2 = snap(2, [warrior, orc]);
    const before = JSON.stringify(s2);
    observeMotion(s2, T + 0.05);
    for (const u of s2.units) unitMotion(u, 0, 0.5, T + 0.1);
    expect(JSON.stringify(s2)).toBe(before);
  });

  it("the blow that ends a fight is seen through to the ground, though the sim has stopped", () => {
    const { warrior, orc } = duel();
    const boss = createUnit("abomination", "enemy", { x: 240, y: 200 });
    observeMotion(snap(1, [warrior, orc, boss]), T);
    orc.state = "dead";
    boss.state = "dead";
    // The sim never ticks again: deathFade stays 0 from here on.
    observeMotion(snap(2, [warrior, orc, boss], "victory"), T + 0.05);
    expect(fallPhase(orc, T + 0.1)).toBe(0);
    expect(fallPhase(orc, T + 0.9)).toBe(1);
    // A boss takes longer to go down, and lies there longer before he fades.
    expect(fallPhase(boss, T + 0.9)).toBeGreaterThan(0.3);
    expect(fallPhase(boss, T + 0.9)).toBeLessThan(0.7);
    expect(fallPhase(boss, T + 1.8)).toBe(1);
    expect(unitMotion(boss, 0, 1, T + 3).alpha).toBe(1);
    expect(unitMotion(boss, 0, 1, T + 4.5).hidden).toBe(true);
  });

  it("killed while still frozen from the blow before, it starts its fall standing", () => {
    const { warrior, orc } = duel();
    observeMotion(snap(1, [warrior, orc]), T);
    orc.hitFlash = 4;
    orc.attackedByUid = warrior.uid;
    observeMotion(snap(2, [warrior, orc]), T + 0.05);
    // Frozen near the end of its swing ...
    expect(unitMotion(orc, 0, 0.9, T + 0.05).animPhase).toBe(0.9);
    orc.state = "dead";
    orc.hitFlash = 0;
    observeMotion(snap(3, [warrior, orc]), T + 0.08);
    // ... which in the fall would be the body on the ground.
    expect(unitMotion(orc, 0, fallPhase(orc, T + 0.08), T + 0.08).animPhase).toBe(0);
  });
});
