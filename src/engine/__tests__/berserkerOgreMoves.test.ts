// The Berserker's and the Ogre's promoted moves: Last Stand's roar and Undying Rage (kits/berserker),
// Wide Swing and Ground Breaker (kits/ogre). Their Rare ones are in rareMoves.test.ts.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { ownLifesteal } from "@/engine/AbilitySystem";
import { applyEffect, hasEffect, LEAP_OFF, makeEffect, unstoppable } from "@/engine/StatusEffectSystem";
import { RAGE_ROAR, STAND_SEC } from "@/engine/kits/berserker";
import { BREAK_R, LEAP_LANDS, LEAP_OVER, SWING_EVERY } from "@/engine/kits/ogre";
import { mixedTurn } from "@/engine/MixedSwings";
import { timersOf } from "@/components/battle/party";
import { stepOpen } from "@/data/promotions";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { battleState, digest, makeDummy, place, raise } from "./helpers";

const steps = (s: SimState, n: number, each?: (tick: number) => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.(i);
  }
};
const dummy = (s: SimState, x: number, y: number, id = "skeleton"): Unit => {
  const foe = makeDummy(place(s, id, "enemy", x, y));
  foe.hp = foe.maxHp = 5000;
  foe.moveSpeed = 0;
  return foe;
};
function scene(id: string, to: Quality | null, foes: readonly [number, number][], who = "skeleton") {
  const s = battleState(1);
  const unit = place(s, id, "player", 240, 500);
  if (to) raise(unit, to);
  return { s, unit, them: foes.map(([x, y]) => dummy(s, x, y, who)) };
}
const until = (s: SimState, yes: () => boolean, most = 600): boolean => {
  for (let n = 0; n < most && !yes(); n++) stepSimulation(s);
  return yes();
};
/** Somebody strikes it down: it is in its Last Stand from this tick on. */
function fell(s: SimState, unit: Unit, foe: Unit): void {
  foe.damage = 9999;
  until(s, () => unit.lastStandUsed, 100);
  foe.damage = 0;
}

describe("Last Stand (Epic)", () => {
  it("roars where it stands, whatever holds it, and fights on till the five seconds are over", () => {
    const { s, unit, them } = scene("berserker", "epic", [[240, 420]]);
    fell(s, unit, them[0]);
    expect(unit.lastStandUsed).toBe(true);
    expect(unit.hp).toBeLessThan(5);
    const [where, blows, left] = [{ ...unit.pos }, unit.attackCount, unit.raised!.roars!];
    expect(left).toBeGreaterThan(RAGE_ROAR - 3);
    applyEffect(unit, makeEffect("stun", { source: "x", durationSec: 0.2 }));
    steps(s, left - 1);
    expect(unit.pos).toEqual(where);
    expect(unit.attackCount).toBe(blows);
    steps(s, secToTicks(2));
    expect(unit.attackCount).toBeGreaterThan(blows);
    expect(unit.raised!.rage).toBeGreaterThan(0);
    until(s, () => !unit.raised!.rage, secToTicks(STAND_SEC));
    expect(hasEffect(unit, "death_immune")).toBe(false);
  });
  it("does not heal it by its blows: that is for a Legendary one", () => {
    const { s, unit, them } = scene("berserker", "epic", [[240, 420]]);
    fell(s, unit, them[0]);
    steps(s, secToTicks(3));
    expect(unit.hp).toBeLessThan(5);
    expect(ownLifesteal(unit)).toBe(0);
  });
});

describe("Undying Rage (Legendary)", () => {
  it("heals it for all it does, the ones beside its foe too, and only as long as it lasts", () => {
    const { s, unit, them } = scene("berserker", "legendary", [[208, 438], [272, 438]]);
    expect(ownLifesteal(unit)).toBe(0);
    fell(s, unit, them[0]);
    expect(ownLifesteal(unit)).toBe(1);
    const was = unit.hp;
    const at = unit.attackCount;
    until(s, () => unit.attackCount > at, 60);
    steps(s, 1);
    // (Two of them, each for the whole blow.)
    expect(unit.hp - was).toBeGreaterThan(2 * unit.baseDamage!);
    until(s, () => !unit.raised!.rage, secToTicks(STAND_SEC));
    expect(unit.hp).toBeGreaterThan(unit.maxHp * 0.6);
    expect(ownLifesteal(unit)).toBe(0);
  });
  it("shows as going on in the box at the side", () => {
    const stand = timersOf("berserker", "legendary").find((t) => t.name === "Last Stand")!;
    const { s, unit, them } = scene("berserker", "legendary", [[240, 420]]);
    expect(stand.on!(unit)).toBe(false);
    fell(s, unit, them[0]);
    expect(stand.on!(unit)).toBe(true);
    expect(stand.spent!(unit)).toBe(true);
  });
});

describe("Wide Swing (Epic)", () => {
  const RING: [number, number][] = [[240, 420], [190, 445], [290, 445], [240, 597]];
  it("goes through everybody in front of it with every third blow, and nobody behind it", () => {
    const { s, unit, them } = scene("ogre", "epic", RING);
    unit.abilityCooldown = 9999;
    const hurt = () => them.map((e) => 5000 - e.hp);
    const each: number[][] = [];
    let was = hurt();
    let blows = 0;
    until(s, () => {
      if (unit.attackCount > blows) {
        blows = unit.attackCount;
        const now = hurt();
        each.push(now.map((n, i) => n - was[i]));
        was = now;
      }
      return blows >= 6;
    }, 1200);
    const wide = each.map((e) => e.filter((n) => n > 0).length);
    expect(wide).toEqual([1, 1, 3, 1, 1, 3]);
    expect(each[2].slice(0, 3)).toEqual([unit.damage, unit.damage, unit.damage]);
    expect(5000 - them[3].hp).toBe(0);
  });
  it("is his second attack, and a Rare one takes them in turn", () => {
    const { unit } = scene("ogre", "epic", []);
    unit.attackCount = SWING_EVERY - 1;
    expect(mixedTurn(unit)).toEqual({ landed: 0, next: 1 });
    unit.attackCount = SWING_EVERY;
    expect(mixedTurn(unit)).toEqual({ landed: 1, next: 0 });
    expect(mixedTurn(scene("ogre", "rare", []).unit)).toBeNull();
  });
});

describe("Ground Breaker (Legendary)", () => {
  const CROWD: [number, number][] = [[240, 300], [190, 290], [290, 290], [60, 420]];
  it("leaps to where they stand thickest, hurts and stuns all of them close by", () => {
    const { s, unit, them } = scene("ogre", "legendary", CROWD);
    unit.moveSpeed = 0;
    expect(until(s, () => !!unit.raised!.leap)).toBe(true);
    const from = { ...unit.pos };
    steps(s, LEAP_OFF - 1);
    expect(unit.pos).toEqual(from);
    expect(them.map((e) => e.hp)).toEqual([5000, 5000, 5000, 5000]);
    steps(s, LEAP_LANDS - LEAP_OFF + 1);
    expect(dist(unit.pos, them[0].pos)).toBeLessThan(BREAK_R);
    expect(them.map((e) => 5000 - e.hp)).toEqual([30, 30, 30, 0]);
    expect(them.map((e) => hasEffect(e, "stun"))).toEqual([true, true, true, false]);
    steps(s, LEAP_OVER - LEAP_LANDS);
    expect(unit.raised!.leap).toBeUndefined();
    expect(unit.raised!.waits.legendary).toBeGreaterThan(secToTicks(12));
  });
  it("hurts bosses, rares and the mimic no more than the others, and does not stun them", () => {
    for (const id of ["bloater", "slime", "mimic"]) {
      const { s, unit, them } = scene("ogre", "legendary", [[240, 380]], id);
      unit.attackCooldown = unit.abilityCooldown = 9999;
      expect(until(s, () => !!unit.raised!.leap), id).toBe(true);
      const at = them[0].hp;
      steps(s, LEAP_LANDS + 1);
      expect(at - them[0].hp, id).toBeGreaterThan(0);
      expect(at - them[0].hp, id).toBeLessThanOrEqual(30);
      expect(hasEffect(them[0], "stun"), id).toBe(false);
    }
  });
  it("can be stopped in the crouch, and not in the air", () => {
    const { s, unit } = scene("ogre", "legendary", CROWD);
    until(s, () => !!unit.raised!.leap);
    applyEffect(unit, makeEffect("stun", { source: "x", durationSec: 0.5 }));
    steps(s, 2);
    expect(unit.raised!.leap).toBeUndefined();
    expect(until(s, () => (unit.raised!.leap?.t ?? 0) > LEAP_OFF)).toBe(true);
    expect(unstoppable(unit)).toBe(true);
    applyEffect(unit, makeEffect("stun", { source: "x", durationSec: 0.5 }));
    expect(hasEffect(unit, "stun")).toBe(false);
  });
  it("has a timer of its own, and is not an Epic Ogre's", () => {
    expect(timersOf("ogre", "legendary").map((t) => t.name)).toEqual(["Crushing Slam", "Second Wind", "Ground Breaker"]);
    expect(timersOf("ogre", "epic").map((t) => t.name)).toEqual(["Crushing Slam", "Second Wind"]);
    const { s, unit } = scene("ogre", "epic", CROWD);
    steps(s, secToTicks(6));
    expect(unit.raised!.leap).toBeUndefined();
  });
});

describe("both of them", () => {
  it("can go all the way up", () => {
    for (const id of ["berserker", "ogre"]) expect([stepOpen(id, "rare"), stepOpen(id, "epic"), stepOpen(id, "legendary")], id).toEqual([true, true, true]);
  });
  it("play the same fight twice", () => {
    for (const id of ["berserker", "ogre"]) {
      const once = () => {
        const s: SimState = battleState(7);
        raise(place(s, id, "player", 240, 500), "legendary");
        place(s, "knight", "player", 180, 470);
        for (const [x, y] of [[130, 290], [175, 235], [240, 215], [305, 235], [350, 290], [240, 270]]) place(s, "skeleton", "enemy", x, y);
        steps(s, 600);
        return digest(s);
      };
      expect(once()).toBe(once());
    }
  });
});
