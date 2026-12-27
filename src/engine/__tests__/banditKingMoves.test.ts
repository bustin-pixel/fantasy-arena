// The Bandit King's big moves (engine/BossMoves, kits/banditKing): knives along lines that
// light up first and his guards in every mode, a price on somebody's head on Hard and
// Elite, a hostage on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { stepArrivals } from "@/engine/Arrivals";
import { inMark, marksOf } from "@/engine/BossMoves";
import { fanLines, HELD_AT, posts } from "@/engine/kits/banditKing";
import { BAG_THROWN, FIRST_GULP, GRABS, GUARD_IN, GULP_EVERY, GULPS, HOLDS, HUNTER_IN, KNIFE_FLIGHT, KNIVES, KNIVES_FLY, PRICE_HOLDS, SHOVES, WHISTLES } from "@/engine/kits/banditKingBeats";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { getUnitDef } from "@/data/units";
import type { Unit } from "@/types";
import { battleState, digest, place } from "./helpers";

/** (The controllers bring in whoever is on the way before each tick.) */
const step = (s: SimState) => {
  stepArrivals(s);
  stepSimulation(s);
};
const until = (s: SimState, done: () => boolean, most = 900) => {
  let n = 0;
  while (!done() && n < most) {
    step(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
/** One who does not walk, and whose own blows do next to nothing. */
const boss = (s: SimState, tier?: "hard" | "elite", y = 260): Unit => {
  const b = place(s, "bandit_king", "enemy", 240, y);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  // His smoke is another matter.
  b.bossPhase = 2;
  if (tier) b.bossTier = tier;
  return b;
};
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number, id = "warrior"): Unit => {
  const u = place(s, id, "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0.001;
  u.hp = u.maxHp = 100000;
  return u;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
const stun = (u: Unit, sec: number) => applyEffect(u, makeEffect("stun", { source: "x", durationSec: sec }));
const guards = (s: SimState) => s.units.filter((u) => u.guards && u.state !== "dead");
const hunters = (s: SimState) => s.units.filter((u) => u.hunter && u.state !== "dead");
/** Next is his whistle. */
const thirsty = (b: Unit) => {
  b.king = { turns: 1, price: 1e9, rest: 0, hurt: {} };
  b.abilityCooldown = 0;
  b.hp = b.maxHp * 0.6;
};

describe("Fan of Knives", () => {
  it("lights up five lines as far as the wall, and only then the knives fly", () => {
    const s = battleState(1);
    const b = boss(s);
    const mark = post(s, 240, 420);
    until(s, doing(b, "fan_of_knives"));
    const mv = b.bossMove!;
    expect(mv.marks).toHaveLength(KNIVES);
    const had = mark.hp;
    until(s, () => mv.t >= KNIVES_FLY);
    expect(marksOf(s.units)).toHaveLength(0);
    expect(mark.hp).toBe(had);
    until(s, () => mv.t >= KNIVES_FLY + KNIFE_FLIGHT);
    expect(mark.hp).toBeLessThan(had);
    expect(mark.effects.some((e) => e.type === "poison")).toBe(true);
  });

  it("each ends inside the room, whichever way he throws", () => {
    for (let a = 0; a < 24; a++) {
      for (const from of [{ x: 40, y: 120 }, { x: 240, y: 300 }, { x: 440, y: 640 }]) {
        for (const m of fanLines(from, (a / 24) * Math.PI * 2)) {
          expect(m.to!.x).toBeGreaterThanOrEqual(0);
          expect(m.to!.x).toBeLessThanOrEqual(480);
          expect(m.to!.y).toBeGreaterThan(71.9);
          expect(m.to!.y).toBeLessThanOrEqual(700);
        }
      }
    }
  });

  it("whoever stands between two lines is not hit, and they step there by themselves", () => {
    const s = battleState(2);
    const b = boss(s);
    const u = place(s, "archer", "player", 240, 440);
    u.attackCooldown = u.abilityCooldown = 1e9;
    until(s, doing(b, "fan_of_knives"));
    const mv = b.bossMove!;
    expect(mv.marks!.some((m) => inMark(m, u.pos))).toBe(true);
    const had = u.hp;
    until(s, () => mv.t >= KNIVES_FLY + KNIFE_FLIGHT);
    expect(u.hp).toBe(had);
  });

  it("a stun stops it", () => {
    const s = battleState(3);
    const b = boss(s);
    const u = post(s, 240, 420);
    until(s, doing(b, "fan_of_knives"));
    until(s, () => b.bossMove!.t > 8);
    stun(b, 1);
    step(s);
    expect(b.bossMove).toBeUndefined();
    for (let i = 0; i < 30; i++) step(s);
    expect(u.hp).toBe(u.maxHp);
  });
});

describe("Call the Guards", () => {
  const drinking = (seed: number, band = [[215, 300], [265, 300]]) => {
    const s = battleState(seed);
    const b = boss(s);
    const us = band.map(([x, y]) => post(s, x, y));
    thirsty(b);
    until(s, doing(b, "call_guards"));
    until(s, doing(b, "drinks"));
    return { s, b, us };
  };

  it("they come in by the gate, run to him, and stand between him and the band", () => {
    const s = battleState(4);
    const b = boss(s);
    const us = [post(s, 210, 420), post(s, 270, 420)];
    thirsty(b);
    until(s, doing(b, "call_guards"));
    until(s, () => b.bossMove?.t === WHISTLES + 1);
    expect(s.arrivals.map((a) => a.kind)).toEqual(["kick", "north"]);
    expect(guards(s)).toHaveLength(0);
    for (let i = 0; i < GUARD_IN[1] + 1; i++) step(s);
    expect(guards(s)).toHaveLength(2);
    expect(guards(s).every((g) => g.defId === "den_bruiser" && g.pos.y < 200)).toBe(true);
    until(s, doing(b, "drinks"), 160);
    for (const g of guards(s)) expect(g.pos.y).toBeGreaterThan(b.pos.y + 10);
    expect(us.every((u) => u.state !== "dead")).toBe(true);
  });

  it("shoves everybody by him back, and mends gulp by gulp", () => {
    const { s, b, us } = drinking(5);
    until(s, () => b.bossMove!.t > SHOVES);
    expect(us.every((u) => u.thrown)).toBe(true);
    const had = b.hp;
    until(s, () => b.bossMove!.t > FIRST_GULP);
    expect(b.hp).toBeGreaterThan(had);
    until(s, () => !b.bossMove, FIRST_GULP + GULP_EVERY * GULPS + 5);
    expect(b.hp).toBeCloseTo(had + b.maxHp * 0.04 * GULPS, -2);
    // After that they are two bruisers like any other.
    for (const g of guards(s)) {
      expect(g.post).toBeUndefined();
      expect(g.moveSpeed).toBe(getUnitDef("den_bruiser").moveSpeed);
    }
  });

  it("the ones who fight hand to hand go for the guards, the others go on shooting him", () => {
    const { s, b } = drinking(6, [[240, 420]]);
    const steel = place(s, "warrior", "player", 200, 380);
    const bow = place(s, "archer", "player", 280, 460);
    bow.targetUid = b.uid;
    bow.range = 400;
    for (let i = 0; i < 5; i++) step(s);
    expect(s.units.find((u) => u.uid === steel.targetUid)?.guards).toBe(b.uid);
    expect(bow.targetUid).toBe(b.uid);
  });

  it.each(["stun", "hurt"])("the bottle goes when he is %s", (how) => {
    const { s, b, us } = drinking(7);
    until(s, () => b.bossMove!.t > FIRST_GULP + 2);
    if (how === "stun") stun(b, 0.5);
    else b.hp -= b.maxHp * 0.09;
    step(s);
    expect(b.bossMove?.id).toBe("bottle_drops");
    expect(guards(s).every((g) => !g.post)).toBe(true);
    const had = b.hp;
    for (let i = 0; i < 60; i++) step(s);
    expect(b.hp).toBeLessThanOrEqual(had);
    expect(us).toHaveLength(2);
  });

  it("both down: they have broken through, and he drinks no more", () => {
    const { s, b } = drinking(8);
    until(s, () => b.bossMove!.t > SHOVES + 2);
    for (const g of guards(s)) {
      g.hp = 0;
      g.state = "dead";
    }
    const had = b.hp;
    until(s, () => !b.bossMove, 20);
    expect(b.hp).toBe(had);
  });

  it("calls nobody while he is as good as whole, nor while the last two are up", () => {
    const s = battleState(9);
    const b = boss(s);
    post(s, 240, 420);
    b.king = { turns: 1, price: 1e9, rest: 0, hurt: {} };
    until(s, doing(b, "fan_of_knives"));
    expect(b.king.turns).toBe(1);
    const again = drinking(10);
    until(again.s, () => !again.b.bossMove, 400);
    again.b.king!.turns = 1;
    again.b.abilityCooldown = 0;
    until(again.s, doing(again.b, "fan_of_knives"), 200);
  });

  it("stands with them on the side the band is on", () => {
    const s = battleState(11);
    const b = boss(s);
    const [p, q] = posts(b, [post(s, 420, 260)]);
    expect(p.x).toBeGreaterThan(b.pos.x + 30);
    expect(Math.sign(p.y - b.pos.y)).toBe(-Math.sign(q.y - b.pos.y));
  });
});

describe("Price on a Head", () => {
  const priced = (seed: number) => {
    const s = battleState(seed);
    const b = boss(s, "hard");
    const [tank, bow, mage] = [post(s, 240, 310), post(s, 120, 560, "archer"), post(s, 360, 560, "fire_mage")];
    b.king = { turns: 0, price: 1, rest: 0, hurt: { [tank.uid]: 50, [bow.uid]: 400, [mage.uid]: 100 } };
    b.abilityCooldown = 1e9;
    until(s, doing(b, "price"));
    until(s, () => !!b.king!.bounty);
    return { s, b, tank, bow, mage };
  };

  it("falls on whoever has hurt him the most, and they all go for that one", () => {
    const { s, b, tank, bow } = priced(12);
    expect(b.king!.bounty!.uid).toBe(bow.uid);
    expect(s.arrivals.map((a) => a.kind)).toEqual(["rooftop", "rooftop"]);
    const other = place(s, "den_bruiser", "enemy", 250, 330);
    for (let i = 0; i < HUNTER_IN[1] + 2; i++) step(s);
    expect(hunters(s)).toHaveLength(2);
    for (const u of [b, other, ...hunters(s)]) expect(u.targetUid).toBe(bow.uid);
    expect(tank.state).not.toBe("dead");
  });

  it("is off once both are cut down", () => {
    const { s, b } = priced(13);
    for (let i = 0; i < HUNTER_IN[1] + 2; i++) step(s);
    const [h] = hunters(s);
    h.hp = 0;
    h.state = "dead";
    step(s);
    expect(b.king!.bounty).toBeDefined();
    const [k] = hunters(s);
    k.hp = 0;
    k.state = "dead";
    step(s);
    expect(b.king!.bounty).toBeUndefined();
    expect(s.units.some((u) => u.hunts && u.state !== "dead")).toBe(false);
  });

  it("…or that one is dead, or nobody has earned it for long enough", () => {
    const one = priced(14);
    one.bow.hp = 0;
    one.bow.state = "dead";
    step(one.s);
    expect(one.b.king!.bounty).toBeUndefined();
    const two = priced(15);
    until(two.s, () => !two.b.king!.bounty, PRICE_HOLDS + 5);
  });

  it("a taunt still pulls them off", () => {
    const { s, tank } = priced(16);
    for (let i = 0; i < HUNTER_IN[1] + 2; i++) step(s);
    const [h] = hunters(s);
    h.tauntedByUid = tank.uid;
    applyEffect(h, makeEffect("taunt", { source: tank.uid, durationSec: 1 }));
    step(s);
    expect(h.targetUid).toBe(tank.uid);
  });

  it("the band goes for the two, and nothing of it happens on Normal", () => {
    const { s } = priced(17);
    const u = place(s, "rogue", "player", 200, 480);
    for (let i = 0; i < HUNTER_IN[1] + 2; i++) step(s);
    expect(s.units.find((e) => e.uid === u.targetUid)?.hunter).toBeDefined();
    const n = battleState(18);
    const b = boss(n);
    post(n, 240, 400);
    post(n, 200, 400);
    b.king = { turns: 0, price: 1, rest: 0, hurt: {} };
    for (let i = 0; i < 200; i++) step(n);
    expect(b.king.bounty).toBeUndefined();
  });

  it("a stun as he winds up saves the lot", () => {
    const s = battleState(19);
    const b = boss(s, "hard");
    post(s, 240, 310);
    post(s, 120, 560);
    b.king = { turns: 0, price: 1, rest: 0, hurt: {} };
    b.abilityCooldown = 1e9;
    until(s, doing(b, "price"));
    until(s, () => b.bossMove!.t === BAG_THROWN - 3);
    stun(b, 0.5);
    for (let i = 0; i < 20; i++) step(s);
    expect(b.king.bounty).toBeUndefined();
    expect(s.arrivals).toHaveLength(0);
  });
});

describe("Hostage", () => {
  const held = (seed: number) => {
    const s = battleState(seed);
    const b = boss(s, "elite");
    const [near, far] = [post(s, 240, 330), post(s, 240, 560, "archer")];
    b.king = { turns: 0, price: 1e9, rest: 0, hurt: {} };
    b.abilityCooldown = 1e9;
    b.hp = b.maxHp * 0.4;
    until(s, doing(b, "hostage"));
    until(s, () => !!b.bossMove!.preyUid, GRABS + 20);
    return { s, b, near, far };
  };

  it("takes whoever is closest and holds it in front of him", () => {
    const { s, b, near } = held(20);
    expect(near.heldBy).toBe(b.uid);
    for (let i = 0; i < 20; i++) step(s);
    expect(near.pos).toEqual({ x: b.pos.x, y: b.pos.y + HELD_AT });
    expect(b.pos.y).toBeLessThan(330);
  });

  it("half of what hits him hurts that one", () => {
    const { s, b, near, far } = held(21);
    const [his, its] = [b.hp, near.hp];
    far.range = 600;
    far.damage = 100;
    far.attackCooldown = 0;
    until(s, () => b.hp < his, 60);
    expect(his - b.hp).toBe(50);
    expect(its - near.hp).toBe(50);
  });

  it.each(["stunned", "hurt enough"])("lets go when he is %s, and never does it again", (how) => {
    const { s, b, near } = held(22);
    if (how === "stunned") stun(b, 0.5);
    else b.hp -= b.maxHp * 0.07;
    step(s);
    expect(near.heldBy).toBeUndefined();
    // …and it springs clear, out of the height of his arm.
    expect(near.thrown?.high).toBeGreaterThan(0);
    expect(b.bossMove?.over?.how).toBe("hurt");
    until(s, () => !b.bossMove, 60);
    for (let i = 0; i < 200; i++) {
      step(s);
      expect(b.bossMove?.id).not.toBe("hostage");
    }
  });

  it("nobody makes him: a cut, and it is pushed away", () => {
    const { s, near } = held(23);
    const had = near.hp;
    until(s, () => !!near.thrown, HOLDS + 5);
    expect(near.hp).toBeLessThan(had);
    expect(near.heldBy).toBeUndefined();
  });

  it("he dies with it in his arms: it is free", () => {
    const { s, b, near } = held(24);
    b.hp = 0;
    b.state = "dead";
    step(s);
    expect(near.heldBy).toBeUndefined();
  });
});

describe("the whole of it", () => {
  it("is the same fight every time", () => {
    const run = () => {
      const s = battleState(30);
      const b = place(s, "bandit_king", "enemy", 240, 180);
      b.hp = b.maxHp = 4000;
      b.bossTier = "elite";
      ["knight", "fire_mage", "berserker", "healer"].forEach((id, i) => {
        const u = place(s, id, "player", 90 + i * 100, 560);
        u.hp = u.maxHp = 1500;
        u.damage *= 3;
      });
      for (let i = 0; i < 2400; i++) step(s);
      return digest(s);
    };
    expect(run()).toBe(run());
  });
});
