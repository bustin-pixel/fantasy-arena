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

/** A knight below and an orc above it, already on the field. */
function duel() {
  const knight = createUnit("knight", "player", { x: 200, y: 400 });
  const orc = createUnit("orc", "enemy", { x: 200, y: 360 });
  return { knight, orc };
}

const T = 100; // wall clock, seconds

describe("MotionFx", () => {
  beforeEach(() => resetMotion());

  it("a direct hit flashes white, then knocks the victim away from its attacker", () => {
    const { knight, orc } = duel();
    observeMotion(snap(1, [knight, orc]), T);

    knight.hitFlash = HIT_FLASH_TICKS;
    knight.attackedByUid = orc.uid;
    observeMotion(snap(2, [knight, orc]), T + 0.05);

    const flash = unitMotion(knight, 0, 0, false, T + 0.05);
    expect(flash.white).toBeCloseTo(0.9);
    // Hit-stop: frozen in place for the first beat.
    expect(flash.dy).toBe(0);

    // After the freeze it slides away from the orc (which is above it: +y)
    // and hops up off the ground.
    const pushed = unitMotion(knight, 0, 0, false, T + 0.05 + 0.065 + 0.08);
    expect(pushed.dy).toBeGreaterThan(2);
    expect(Math.abs(pushed.dx)).toBeLessThan(0.01);
    expect(pushed.lift).toBeGreaterThan(0);

    // ...and it is all over within a second.
    const later = unitMotion(knight, 0, 0, false, T + 1);
    expect(later.white).toBe(0);
    expect(later.dy).toBe(0);
    expect(later.lift).toBe(0);
  });

  it("a burn tick flashes softly but never knocks back or hops", () => {
    const { knight, orc } = duel();
    knight.effects.push({
      type: "burn",
      ticksLeft: 60,
      tickInterval: 20,
      tickCountdown: 20,
      damagePerTick: 3,
      source: orc.uid,
    });
    observeMotion(snap(1, [knight, orc]), T);
    knight.hitFlash = HIT_FLASH_TICKS;
    knight.attackedByUid = orc.uid;
    observeMotion(snap(2, [knight, orc]), T + 0.05);

    expect(unitMotion(knight, 0, 0, false, T + 0.05).white).toBeCloseTo(0.45);
    const after = unitMotion(knight, 0, 0, false, T + 0.2);
    expect(after.dx).toBe(0);
    expect(after.dy).toBe(0);
    expect(after.lift).toBe(0);
  });

  it("a kill topples the body, keeps it down, then fades it and leaves the floor clear", () => {
    const { knight, orc } = duel();
    observeMotion(snap(1, [knight, orc]), T);
    orc.state = "dead";
    orc.attackedByUid = knight.uid;
    observeMotion(snap(2, [knight, orc]), T + 0.05);

    const fallen = unitMotion(orc, 0, 1, false, T + 0.05 + 0.14 + 0.33);
    expect(fallen.sprite.topple).toBeCloseTo(Math.PI / 2);
    expect(fallen.hidden).toBe(false);
    expect(fallen.alpha).toBe(1);
    // Knocked back, away from the knight below it (-y), and it stays there.
    expect(fallen.dy).toBeLessThan(-8);
    expect(unitMotion(orc, 0, 1, false, T + 1).alpha).toBe(1);

    const fading = unitMotion(orc, 0, 1, false, T + 0.05 + 2.3);
    expect(fading.alpha).toBeGreaterThan(0);
    expect(fading.alpha).toBeLessThan(1);

    expect(unitMotion(orc, 0, 1, false, T + 3).hidden).toBe(true);
  });

  it("pixel art never topples — its own death clip does the falling", () => {
    const { knight, orc } = duel();
    observeMotion(snap(1, [knight, orc]), T);
    orc.state = "dead";
    orc.attackedByUid = knight.uid;
    observeMotion(snap(2, [knight, orc]), T + 0.05);
    expect(unitMotion(orc, 7, 1, true, T + 0.6).sprite.topple).toBeUndefined();
  });

  it("units on the field when it starts stay put; later arrivals drop in", () => {
    const { knight, orc } = duel();
    observeMotion(snap(1, [knight], "deployment"), T);
    expect(unitMotion(knight, 0, 0, false, T).lift).toBe(0);

    observeMotion(snap(2, [knight, orc], "deployment"), T + 0.05);
    const falling = unitMotion(orc, 0, 0, false, T + 0.1);
    expect(falling.lift).toBeGreaterThan(40);
    expect(unitMotion(orc, 0, 0, false, T + 1).lift).toBe(0);
  });

  it("a turn is an instant flip: no squeeze, no held old facing or direction", () => {
    const { knight } = duel();
    knight.facing = 1;
    observeMotion(snap(1, [knight]), T);
    unitMotion(knight, 1, 0, false, T);

    knight.facing = -1;
    observeMotion(snap(2, [knight]), T + 0.05);
    for (const pixel of [false, true]) {
      const turned = unitMotion(knight, 7, 0, pixel, T + 0.05);
      expect(turned.sprite).toEqual({});
      expect(turned.dir8).toBe(7);
    }
  });

  it("observing and drawing never mutate the snapshot", () => {
    const { knight, orc } = duel();
    const s1 = snap(1, [knight, orc]);
    observeMotion(s1, T);
    knight.hitFlash = HIT_FLASH_TICKS;
    knight.attackedByUid = orc.uid;
    orc.state = "dead";
    const s2 = snap(2, [knight, orc]);
    const before = JSON.stringify(s2);
    observeMotion(s2, T + 0.05);
    for (const u of s2.units) unitMotion(u, 0, 0.5, false, T + 0.1);
    expect(JSON.stringify(s2)).toBe(before);
  });

  it("the blow that ends a fight is seen through to the ground, though the sim has stopped", () => {
    const { knight, orc } = duel();
    const boss = createUnit("abomination", "enemy", { x: 240, y: 200 });
    observeMotion(snap(1, [knight, orc, boss]), T);
    orc.state = "dead";
    boss.state = "dead";
    // The sim never ticks again: deathFade stays 0 from here on.
    observeMotion(snap(2, [knight, orc, boss], "victory"), T + 0.05);
    expect(fallPhase(orc, T + 0.1)).toBe(0);
    expect(fallPhase(orc, T + 0.9)).toBe(1);
    // A boss takes longer to go down, and lies there longer before he fades.
    expect(fallPhase(boss, T + 0.9)).toBeGreaterThan(0.3);
    expect(fallPhase(boss, T + 0.9)).toBeLessThan(0.7);
    expect(fallPhase(boss, T + 1.8)).toBe(1);
    expect(unitMotion(boss, 0, 1, true, T + 3).alpha).toBe(1);
    expect(unitMotion(boss, 0, 1, true, T + 4.5).hidden).toBe(true);
  });

  it("killed while still frozen from the blow before, it starts its fall standing", () => {
    const { knight, orc } = duel();
    observeMotion(snap(1, [knight, orc]), T);
    orc.hitFlash = 4;
    orc.attackedByUid = knight.uid;
    observeMotion(snap(2, [knight, orc]), T + 0.05);
    // Frozen near the end of its swing ...
    expect(unitMotion(orc, 0, 0.9, true, T + 0.05).animPhase).toBe(0.9);
    orc.state = "dead";
    orc.hitFlash = 0;
    observeMotion(snap(3, [knight, orc]), T + 0.08);
    // ... which in the fall would be the body on the ground.
    expect(unitMotion(orc, 0, fallPhase(orc, T + 0.08), true, T + 0.08).animPhase).toBe(0);
  });
});
