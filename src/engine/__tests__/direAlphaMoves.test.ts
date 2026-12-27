// The Dire Alpha's big moves (engine/BossMoves, kits/direAlpha): In His Jaws in every
// mode, Into the Dark on Hard and Elite, Too Fast to See on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, isAirborne, marksOf, NOTICE_TICKS, runClear } from "@/engine/BossMoves";
import { DARK_GOES, DARK_GONE, FAST_GOES, FAST_HALTS, FAST_PASSES, JAWS_SPRINGS } from "@/engine/kits/direAlphaBeats";
import { targetable } from "@/engine/TargetingSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import type { Unit } from "@/types";
import { battleState, digest, makeDummy, place } from "./helpers";

const until = (s: SimState, done: () => boolean, most = 600) => {
  let n = 0;
  while (!done() && n < most) {
    stepSimulation(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
/** One who does not fall, nor walk: he gets to nobody but by a move. */
const boss = (s: SimState, tier?: "hard" | "elite"): Unit => {
  const b = place(s, "dire_alpha", "enemy", 240, 260);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  if (tier) b.bossTier = tier;
  return b;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
const stun = (u: Unit, sec: number) => applyEffect(u, makeEffect("stun", { source: "test", durationSec: sec }));

describe("In His Jaws", () => {
  const scene = () => {
    const s = battleState(1);
    const b = boss(s);
    const strong = makeDummy(place(s, "archer", "player", 200, 480));
    const weak = makeDummy(place(s, "archer", "player", 330, 560));
    strong.hp = strong.maxHp = 4000;
    weak.hp = weak.maxHp = 3000;
    return { s, b, strong, weak };
  };

  it("goes for the one with the least life left, picks it up and shakes it", () => {
    const { s, b, weak } = scene();
    until(s, doing(b, "in_his_jaws"));
    expect(b.bossMove!.wants).toBe(weak.uid);
    expect(marksOf(s.units)).toHaveLength(0); // no dodging it: stun him, or hurt him
    until(s, () => weak.heldBy === b.uid);
    const then = weak.hp;
    for (let i = 0; i < 25; i++) stepSimulation(s);
    expect(weak.hp).toBeLessThan(then - 2);
    expect(weak.state).toBe("stunned");
  });

  it("never the same one twice running, and not a summoned one while there is a choice", () => {
    const { s, b, strong, weak } = scene();
    makeDummy(place(s, "wolf", "player", 240, 380)).hp = 1;
    until(s, () => weak.heldBy === b.uid);
    until(s, () => !b.bossMove);
    until(s, doing(b, "in_his_jaws"));
    expect(b.bossMove!.wants).toBe(strong.uid);
  });

  it("lets go once he has been hurt enough, and flings it away if he has not", () => {
    const { s, b, weak } = scene();
    until(s, () => weak.heldBy === b.uid);
    b.hp -= b.maxHp * 0.1;
    stepSimulation(s);
    expect(weak.heldBy).toBeUndefined();
    expect(b.bossMove!.over!.how).toBe("hurt");
    until(s, () => !b.bossMove);

    const o = scene();
    until(o.s, () => o.weak.heldBy === o.b.uid);
    until(o.s, () => !!o.weak.thrown);
    expect(o.b.bossMove!.over!.how).toBe("flung");
    until(o.s, () => !o.b.bossMove && !o.weak.thrown);
  });

  it("a stun stops him as he crouches, and makes him drop it when he has it", () => {
    const { s, b } = scene();
    until(s, doing(b, "in_his_jaws"));
    stun(b, 1);
    stepSimulation(s);
    expect(b.bossMove).toBeUndefined();

    const o = scene();
    until(o.s, () => o.weak.heldBy === o.b.uid);
    stun(o.b, 1);
    stepSimulation(o.s);
    expect(o.weak.heldBy).toBeUndefined();
  });

  it("whoever taunts him is the one he goes for", () => {
    const { s, b, strong } = scene();
    until(s, doing(b, "in_his_jaws"));
    until(s, () => !b.bossMove, 800);
    b.lastPrey = undefined;
    b.abilityCooldown = 0;
    b.tauntedByUid = strong.uid;
    applyEffect(b, makeEffect("taunt", { source: strong.uid, durationSec: 3 }));
    until(s, doing(b, "in_his_jaws"));
    expect(b.bossMove!.wants).toBe(strong.uid);
  });

  it("one who has slipped out of sight is not caught", () => {
    const { s, b, strong, weak } = scene();
    until(s, doing(b, "in_his_jaws"));
    for (const u of [strong, weak]) applyEffect(u, makeEffect("stealth", { source: "test", durationSec: 4 }));
    until(s, () => !!b.bossMove?.over);
    expect(b.bossMove!.over!.how).toBe("missed");
    expect(b.bossMove!.t).toBeLessThanOrEqual(JAWS_SPRINGS + 1);
  });

  it("is all he has in a mode without a tier", () => {
    const { s, b } = scene();
    b.hp = b.maxHp * 0.2;
    for (let i = 0; i < 600; i++) {
      stepSimulation(s);
      expect(b.bossMove?.id ?? "in_his_jaws").toBe("in_his_jaws");
    }
  });
});

describe("Into the Dark", () => {
  const scene = (tier: "hard" | "elite" = "hard") => {
    const s = battleState(2);
    const b = boss(s, tier);
    const stuck = makeDummy(place(s, "skeleton", "player", 300, 470)); // cannot walk
    stuck.hp = stuck.maxHp = 5000;
    b.abilityCooldown = 400;
    return { s, b, stuck };
  };

  it("comes at half his life, once; nothing touches him while he is gone, and two wolves come", () => {
    const { s, b } = scene();
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(b.bossMove).toBeUndefined();
    b.hp = b.maxHp * 0.5;
    const wolves = () => s.units.filter((u) => u.defId === "dire_wolf").length;
    const had = wolves();
    until(s, doing(b, "into_the_dark"));
    until(s, () => b.bossMove!.t > DARK_GONE);
    expect(targetable(b)).toBe(false);
    expect(isAirborne(b)).toBe(true);
    const hp = b.hp;
    until(s, () => !b.bossMove);
    expect(b.hp).toBe(hp);
    expect(targetable(b)).toBe(true);
    expect(wolves() - had).toBe(2);
    for (let i = 0; i < 200; i++) {
      stepSimulation(s);
      expect(b.bossMove?.id).not.toBe("into_the_dark");
    }
  });

  it("marks a lane right across the room and runs down it, from the one side and then the other", () => {
    const { s, b, stuck } = scene();
    b.hp = b.maxHp * 0.5;
    until(s, doing(b, "into_the_dark"));
    until(s, () => marksOf(s.units).length === 1);
    const [first] = marksOf(s.units);
    expect(first).toMatchObject({ kind: "lane", team: "enemy" });
    expect(inMark(first, stuck.pos)).toBe(true);
    expect(Math.abs(first.to!.x - first.pos.x)).toBeGreaterThan(380);
    until(s, () => stuck.hp < stuck.maxHp - 12);
    expect(stuck.thrown).toBeDefined();
    expect(inMark(first, stuck.thrown!.to)).toBe(false);
    until(s, () => marksOf(s.units).length === 0);
    until(s, () => marksOf(s.units).length === 1);
    expect(marksOf(s.units)[0].pos.x).toBeCloseTo(first.to!.x);
    until(s, () => !b.bossMove);
    expect(b.pos.x).toBeCloseTo(first.pos.x);
  });

  it("a stun while the dark creeps in only puts it off", () => {
    const { s, b } = scene();
    b.hp = b.maxHp * 0.5;
    until(s, doing(b, "into_the_dark"));
    stun(b, 1);
    stepSimulation(s);
    expect(b.bossMove).toBeUndefined();
    until(s, doing(b, "into_the_dark"), 40);
    until(s, () => b.bossMove!.t > DARK_GOES);
  });

  it("the quick step out of the lane by themselves", () => {
    const { s, b } = scene();
    const quick = place(s, "archer", "player", 200, 600);
    quick.hp = quick.maxHp = 100000;
    quick.damage = 0;
    b.hp = b.maxHp * 0.5;
    until(s, doing(b, "into_the_dark"));
    until(s, () => marksOf(s.units).length === 1);
    const [lane] = marksOf(s.units);
    s.units.find((u) => u.uid === quick.uid)!.pos = { x: 200, y: lane.pos.y + 4 };
    for (let i = 0; i < NOTICE_TICKS + 14; i++) stepSimulation(s);
    expect(inMark(lane, quick.pos)).toBe(false);
  });
});

describe("Too Fast to See", () => {
  const scene = (tier: "hard" | "elite" = "elite") => {
    const s = battleState(3);
    const b = boss(s, tier);
    const stuck = makeDummy(place(s, "skeleton", "player", 260, 430));
    stuck.hp = stuck.maxHp = 5000;
    b.abilityCooldown = 2000;
    b.bossStacks = 1;
    b.hp = b.maxHp * 0.33;
    return { s, b, stuck };
  };

  it("tears from wall to wall along lines that light up before him, and nothing can touch him", () => {
    const { s, b, stuck } = scene();
    until(s, doing(b, "too_fast"));
    const lines = new Map<string, number>();
    const start = stuck.hp;
    while (b.bossMove) {
      for (const m of marksOf(s.units)) lines.set(m.key, m.at - m.t);
      if (b.bossMove.t > FAST_GOES && b.bossMove.t < FAST_HALTS) expect(targetable(b)).toBe(false);
      stepSimulation(s);
    }
    expect(lines.size).toBe(FAST_PASSES);
    // He goes for where they stand: this one cannot get out of the way.
    expect(start - stuck.hp).toBeGreaterThan(b.damage * 2.6 * 3);
    expect(targetable(b)).toBe(true);
    expect(b.pos.x).toBeGreaterThan(150);
    expect(b.pos.x).toBeLessThan(330);
    expect(b.bossStacks).toBe(2);
  });

  it("only on Elite, and only once", () => {
    const h = scene("hard");
    for (let i = 0; i < 300; i++) stepSimulation(h.s);
    expect(h.b.bossStacks).toBe(1);
    const { s, b } = scene();
    until(s, () => b.bossStacks === 2);
    until(s, () => !b.bossMove);
    for (let i = 0; i < 200; i++) {
      stepSimulation(s);
      expect(b.bossMove?.id).not.toBe("too_fast");
    }
  });

  it("whoever runs from one line does not run into the next", () => {
    const { s, b } = scene();
    const u = place(s, "archer", "player", 240, 400);
    const line = { ownerUid: b.uid, team: b.team, kind: "rip" as const, r: 34, at: 27, t: 12 };
    const one = { ...line, key: "a", pos: { x: 34, y: 400 }, to: { x: 446, y: 410 } };
    const two = { ...line, key: "b", pos: { x: 446, y: 470 }, to: { x: 34, y: 460 } };
    u.pos = { x: 240, y: 415 }; // nearer to the lower edge, but there the next one runs
    runClear(u, one, [one, two]);
    expect(inMark(one, u.runTo!)).toBe(false);
    expect(inMark(two, u.runTo!)).toBe(false);
  });
});

describe("all of them", () => {
  it("the same fight twice is the same fight", () => {
    const fight = () => {
      const s = battleState(9);
      const b = place(s, "dire_alpha", "enemy", 240, 200, 20);
      b.bossTier = "elite";
      for (const [i, id] of ["knight", "archer", "healer", "berserker"].entries()) place(s, id, "player", 90 + i * 100, 600, 24);
      for (let i = 0; i < 1600; i++) stepSimulation(s);
      return digest(s);
    };
    expect(fight()).toBe(fight());
  });
});
