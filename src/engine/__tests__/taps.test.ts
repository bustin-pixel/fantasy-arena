// The player's finger in a boss fight (engine/Taps): tapped loose out of a boss's grip,
// and out of the floor he is about to hit. Tried on the Dire Alpha first.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, LEAP_TICKS, marksOf, NOTICE } from "@/engine/BossMoves";
import { MatchController } from "@/engine/MatchController";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { tapFight, tappable, TAPS_TO_FREE, tapUse } from "@/engine/Taps";
import type { Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place } from "./helpers";
import { gearFor } from "./sweepKit";
import { tapper } from "./tapper";

const until = (s: SimState, done: () => boolean, most = 600) => {
  let n = 0;
  while (!done() && n++ < most) stepSimulation(s);
  expect(done()).toBe(true);
  return n;
};
/** One who does not fall, nor walk: he gets to nobody but by a move. */
const alpha = (s: SimState, tier?: "hard" | "elite"): Unit => {
  const b = place(s, "dire_alpha", "enemy", 240, 260);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  if (tier) b.bossTier = tier;
  return b;
};
const useOf = (s: SimState, u: Unit) => tapUse(u, marksOf(s.units), new Map(s.units.map((x) => [x.uid, x])));
const tap = (s: SimState, u: Unit) => {
  s.pendingTaps.push(u.uid);
  stepSimulation(s);
};

describe("tapping somebody loose", () => {
  const scene = () => {
    const s = battleState(1);
    const b = alpha(s);
    const u = makeDummy(place(s, "archer", "player", 330, 560));
    until(s, () => u.heldBy === b.uid);
    return { s, b, u };
  };

  it("takes eight taps, and he is left with empty jaws", () => {
    const { s, b, u } = scene();
    expect(useOf(s, u)).toBe("free");
    for (let i = 1; i < TAPS_TO_FREE; i++) {
      tap(s, u);
      expect(u.struggle).toEqual({ taps: i, need: TAPS_TO_FREE });
      expect(u.heldBy).toBe(b.uid);
    }
    tap(s, u);
    expect(u.heldBy).toBeUndefined();
    expect(b.bossMove!.over?.how).toBe("hurt");
    expect(u.thrown?.leap).toBe(true);
    const { hp } = u;
    until(s, () => !u.thrown, LEAP_TICKS + 1);
    expect(Math.hypot(u.pos.x - b.pos.x, u.pos.y - b.pos.y)).toBeGreaterThan(80);
    expect(u.hp).toBe(hp);
    expect(u.struggle).toBeUndefined();
    expect(useOf(s, u)).toBeNull();
  });

  it("left alone, it is shaken for six seconds", () => {
    const { s, b, u } = scene();
    const n = until(s, () => u.heldBy !== b.uid);
    expect(n).toBe(secToTicks(6));
  });

  it("starts from nothing with the next one he catches", () => {
    const { s, b, u } = scene();
    for (let i = 0; i < 5; i++) tap(s, u);
    until(s, () => u.heldBy !== b.uid);
    until(s, () => u.heldBy === b.uid, 2000);
    tap(s, u);
    expect(u.struggle?.taps).toBe(1);
  });
});

describe("tapping somebody out of the way", () => {
  const scene = (tier: "hard" | "elite") => {
    const s = battleState(1);
    const b = alpha(s, tier);
    b.hp = b.maxHp * 0.49;
    b.abilityCooldown = 9999;
    const u = makeDummy(place(s, "archer", "player", 200, 480));
    u.moveSpeed = 70;
    until(s, () => marksOf(s.units).length > 0);
    expect(inMark(marksOf(s.units)[0], u.pos)).toBe(true);
    // (The two wolves that come out of the dark are not what this is about.)
    for (const w of s.units) if (w.defId === "dire_wolf") w.damage = 0;
    return { s, b, u };
  };

  it("leaps clear at once, is not hit, and does not walk back into it", () => {
    const { s, u } = scene("elite");
    const { hp } = u;
    expect(useOf(s, u)).toBe("leap");
    tap(s, u);
    expect(u.thrown?.leap).toBe(true);
    expect(useOf(s, u)).toBeNull();
    until(s, () => !u.thrown, LEAP_TICKS);
    while (marksOf(s.units).length > 0) {
      expect(marksOf(s.units).some((m) => inMark(m, u.pos))).toBe(false);
      stepSimulation(s);
    }
    expect(u.hp).toBe(hp);
  });

  it("they notice later by themselves on Hard, and later still on Elite", () => {
    for (const tier of ["hard", "elite"] as const) {
      const { s, u } = scene(tier);
      const n = until(s, () => !!u.runTo, 60);
      expect(marksOf(s.units)[0].t).toBeGreaterThanOrEqual(NOTICE[tier]);
      expect(n).toBeLessThanOrEqual(NOTICE[tier] + 1);
    }
  });

  it("nobody leaps who is stunned, stands clear of it, or is not yours", () => {
    const { s, u } = scene("hard");
    const clear = makeDummy(place(s, "archer", "player", 240, 640));
    const wolf = makeDummy(place(s, "dire_wolf", "enemy", u.pos.x, u.pos.y));
    clear.moveSpeed = wolf.moveSpeed = 70;
    expect(useOf(s, u)).toBe("leap");
    expect([clear, wolf].map((x) => useOf(s, x))).toEqual([null, null]);
    applyEffect(u, makeEffect("stun", { source: "test", durationSec: 1 }));
    expect(useOf(s, u)).toBeNull();
    tap(s, u);
    expect(u.thrown).toBeUndefined();
  });
});

describe("a whole fight", () => {
  const deck = ["knight", "berserker", "fire_mage", "healer"];
  const fight = () => {
    const mc = new MatchController(7, deck, [], { mode: "depths", dungeonId: "wilds", floor: 5, isBoss: true, suppressQuestRare: true, tier: "elite", unitLevels: Object.fromEntries(deck.map((u) => [u, 69])), itemLoadouts: gearFor(deck, "leg2") });
    deck.forEach((u, i) => mc.deploy("player", u, { x: 90 + i * 100, y: 620 }));
    return mc;
  };
  const play = (each: (mc: MatchController) => void) => {
    const mc = fight();
    for (let n = 0; n < 6000 && !["victory", "defeat", "draw"].includes(mc.phase); n++) {
      each(mc);
      mc.tick();
    }
    return mc;
  };

  it("the same taps make the same fight, played back from its log", () => {
    const finger = tapper();
    const first = play((mc) => finger.look(mc));
    const { taps } = first.getReplay();
    expect(finger.count.free).toBeGreaterThan(0);
    expect(finger.count.leap).toBeGreaterThan(0);
    expect(taps).toHaveLength(finger.count.free + finger.count.leap);
    let i = 0;
    const again = play((mc) => {
      while (taps![i]?.tick === mc.state.tick) expect(mc.tapUnit(taps![i++].uid)).not.toBeNull();
    });
    expect(digest(again.state)).toBe(digest(first.state));
    const without = play(() => {});
    expect(without.getReplay().taps).toBeUndefined();
    expect(digest(without.state)).not.toBe(digest(first.state));
  });

  it("is one with taps in it as long as he stands: a unit's card then takes a long press", () => {
    const s = battleState(1);
    makeDummy(place(s, "archer", "player", 200, 600));
    place(s, "dire_wolf", "enemy", 100, 100);
    expect(tapFight(s.units)).toBe(false);
    const b = alpha(s);
    expect(tapFight(s.units)).toBe(true);
    b.state = "dead";
    expect(tapFight(s.units)).toBe(false);
  });

  it("a tap that does nothing is no input at all", () => {
    const mc = fight();
    while (mc.phase !== "battle") mc.tick();
    expect(tappable(mc.state.units)).toEqual([]);
    expect(mc.tapUnit(mc.state.units[0].uid)).toBeNull();
    expect(mc.state.pendingTaps).toEqual([]);
    expect(mc.getReplay().taps).toBeUndefined();
  });
});
