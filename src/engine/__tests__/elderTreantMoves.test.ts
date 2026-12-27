// The Elder Treant's big moves (engine/BossMoves, kits/elderTreant): Root Cage in every
// mode, Saplings on Hard and Elite, The Forest Closes In on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { battleEnemyLedger } from "@/engine/MatchController";
import { brambleStep, clearing, inClearing } from "@/engine/Brambles";
import { BRAMBLES_EVERY, BRAMBLES_LIT, BRAMBLES_STEPS, CAGE_SHUTS, CALL_ANSWERED, SOW_BURSTS } from "@/engine/kits/elderTreantBeats";
import { beds } from "@/engine/kits/elderTreant";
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
/** One who does not fall, nor walk. */
const boss = (s: SimState, tier?: "hard" | "elite"): Unit => {
  const b = place(s, "elder_treant", "enemy", 240, 260);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  if (tier) b.bossTier = tier;
  return b;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
const stun = (u: Unit, sec: number) => applyEffect(u, makeEffect("stun", { source: "test", durationSec: sec }));
const grown = (s: SimState, kind: "cage" | "sapling") => s.units.filter((u) => u.growth?.kind === kind && u.state !== "dead");

describe("Root Cage", () => {
  const scene = () => {
    const s = battleState(1);
    const b = boss(s);
    const near = makeDummy(place(s, "archer", "player", 240, 420));
    const far = makeDummy(place(s, "archer", "player", 330, 560));
    near.hp = near.maxHp = far.hp = far.maxHp = 3000;
    near.moveSpeed = far.moveSpeed = 1;
    far.damage = 1;
    far.attackCooldown = 9999;
    return { s, b, near, far };
  };

  it("shuts over whoever is nearest, who can do nothing and is squeezed", () => {
    const { s, b, near, far } = scene();
    until(s, doing(b, "root_cage"));
    expect(b.bossMove!.wants).toBe(near.uid);
    until(s, () => !!near.heldBy);
    const cage = grown(s, "cage")[0];
    expect(near.heldBy).toBe(cage.uid);
    expect(far.heldBy).toBeUndefined();
    const then = near.hp;
    const at = { ...near.pos };
    for (let i = 0; i < 30; i++) stepSimulation(s);
    expect(near.hp).toBeLessThan(then);
    expect(near.state).toBe("stunned");
    expect(near.pos).toEqual(at);
  });

  it("opens when it is hacked apart, and by itself in the end", () => {
    const { s, near } = scene();
    until(s, () => !!near.heldBy);
    const cage = grown(s, "cage")[0];
    until(s, () => cage.state === "dead", 100);
    until(s, () => !near.heldBy, 3);

    const o = scene();
    until(o.s, () => !!o.near.heldBy);
    const friend = place(o.s, "orc", "player", 240, 480);
    const c = grown(o.s, "cage")[0];
    c.hp = 40;
    c.maxHp = 41;
    until(o.s, () => c.hp < 40, 60);
    expect(friend.targetUid).toBe(c.uid);
    until(o.s, () => !o.near.heldBy, 80);
    expect(c.hp).toBe(0);
  });

  it("four blows open any cage, however weak the arm, and he turns back on whoever is out", () => {
    const { s, b, near } = scene();
    until(s, () => !!near.heldBy);
    const cage = grown(s, "cage")[0];
    const friend = place(s, "healer", "player", 240, 480);
    friend.damage = 1;
    let blows = 0;
    let hp = cage.hp;
    b.targetUid = friend.uid;
    until(s, () => {
      if (cage.hp < hp) blows++;
      hp = cage.hp;
      return !near.heldBy;
    }, 200);
    expect(cage.hp).toBe(0);
    expect(blows).toBeLessThanOrEqual(4);
    expect(b.targetUid).toBe(near.uid);
  });

  it("a stun while he reaches down stops it", () => {
    const { s, b, near } = scene();
    until(s, doing(b, "root_cage"));
    for (let i = 0; i < CAGE_SHUTS - 8; i++) stepSimulation(s);
    stun(b, 1);
    until(s, () => !b.bossMove, 5);
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(near.heldBy).toBeUndefined();
  });

  it("the last one standing is through by itself in half the time", () => {
    const s = battleState(1);
    boss(s);
    const one = place(s, "archer", "player", 240, 420);
    one.hp = one.maxHp = 5000;
    until(s, () => !!one.heldBy);
    expect(until(s, () => !one.heldBy)).toBeLessThan(55);
  });

  it("goes when he does", () => {
    const { s, b, near } = scene();
    until(s, () => !!near.heldBy);
    b.hp = 0;
    b.state = "dead";
    stepSimulation(s);
    stepSimulation(s);
    expect(grown(s, "cage")).toHaveLength(0);
    expect(near.heldBy).toBeUndefined();
  });
});

describe("Saplings", () => {
  const scene = (tier?: "hard" | "elite") => {
    const s = battleState(1);
    const b = boss(s, tier);
    const one = makeDummy(place(s, "archer", "player", 240, 620));
    one.hp = one.maxHp = 9000;
    b.hp = b.maxHp * 0.55;
    b.abilityCooldown = 9999;
    return { s, b, one };
  };

  it("never on Normal; once on Hard", () => {
    const n = scene();
    for (let i = 0; i < 200; i++) stepSimulation(n.s);
    expect(grown(n.s, "sapling")).toHaveLength(0);

    const { s, b } = scene("hard");
    until(s, doing(b, "saplings"), 3);
    for (let i = 0; i < SOW_BURSTS + 2; i++) stepSimulation(s);
    expect(grown(s, "sapling")).toHaveLength(3);
    for (const g of grown(s, "sapling")) g.hp = 0;
    for (const g of s.units) if (g.growth) g.state = "dead";
    for (let i = 0; i < 300; i++) stepSimulation(s);
    expect(grown(s, "sapling")).toHaveLength(0);
  });

  it("feed him until they are cut down, and burn twice as fast", () => {
    const { s, b } = scene("hard");
    until(s, () => grown(s, "sapling").length === 3);
    applyEffect(b, makeEffect("burn", { source: "test", durationSec: 60, magnitude: 0 })); // his own knitting is stopped
    for (let i = 0; i < 25; i++) stepSimulation(s);
    const then = b.hp;
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(b.hp).toBeGreaterThan(then + b.maxHp * 0.03);
    for (const g of s.units) if (g.growth) g.state = "dead";
    const now = b.hp;
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(b.hp).toBeLessThanOrEqual(now);
  });

  it("the band goes for them, but for the one who keeps him busy", () => {
    const { s, b, one } = scene("hard");
    makeDummy(one);
    const tank = place(s, "knight", "player", 240, 300);
    const shot = place(s, "archer", "player", 300, 560);
    for (const u of [tank, shot]) u.hp = u.maxHp = 5000;
    b.targetUid = tank.uid;
    until(s, () => grown(s, "sapling").length === 3);
    for (let i = 0; i < 5; i++) stepSimulation(s);
    expect(s.units.find((u) => u.uid === shot.uid)!.targetUid).toBe(grown(s, "sapling").sort((a, c) => Math.hypot(a.pos.x - shot.pos.x, a.pos.y - shot.pos.y) - Math.hypot(c.pos.x - shot.pos.x, c.pos.y - shot.pos.y))[0].uid);
    expect(tank.targetUid).toBe(b.uid);
  });

  it("find three beds wherever he stands", () => {
    for (let x = 60; x <= 420; x += 40) {
      for (let y = 120; y <= 640; y += 40) {
        const at = beds({ x, y });
        expect(at, `${x},${y}`).toHaveLength(3);
        for (const p of at) expect(Math.hypot(p.x - x, p.y - y)).toBeGreaterThan(130);
      }
    }
  });
});

describe("The Forest Closes In", () => {
  const scene = (tier: "hard" | "elite" = "elite") => {
    const s = battleState(1);
    const b = boss(s, tier);
    b.hp = b.maxHp * 0.3;
    b.bossStacks = 1; // the saplings are behind him
    b.abilityCooldown = 9999;
    const one = place(s, "archer", "player", 60, 660);
    one.hp = one.maxHp = 9000;
    return { s, b, one };
  };

  it("on Elite only", () => {
    const { s, b } = scene("hard");
    for (let i = 0; i < 200; i++) stepSimulation(s);
    expect(b.brambles).toBeUndefined();
  });

  it("comes in step by step, and everybody walks in before it does", () => {
    const { s, b, one } = scene();
    until(s, doing(b, "forest"), 3);
    until(s, () => !!b.brambles, CALL_ANSWERED + 3);
    let torn = 0;
    let last = one.hp;
    for (let i = 0; i < BRAMBLES_EVERY * (BRAMBLES_STEPS + 1); i++) {
      stepSimulation(s);
      if (one.hp < last && !inClearing(clearing(b.brambles!, brambleStep(b.brambles!).step), one.pos)) torn++;
      last = one.hp;
    }
    expect(brambleStep(b.brambles!).step).toBe(BRAMBLES_STEPS);
    expect(torn).toBe(0);
    expect(inClearing(clearing(b.brambles!, BRAMBLES_STEPS), one.pos)).toBe(true);
    for (let i = 0; i < 100; i++) {
      stepSimulation(s);
      expect(inClearing(clearing(b.brambles!, BRAMBLES_STEPS), one.pos)).toBe(true);
    }
  });

  it("tears at whoever is stuck in it, and chokes a sapling", () => {
    const { s, b } = scene();
    const stuck = makeDummy(place(s, "archer", "player", 30, 690));
    stuck.hp = stuck.maxHp = 9000;
    stuck.moveSpeed = 0;
    until(s, () => !!b.brambles, CALL_ANSWERED + 5);
    const sapling = place(s, "sapling", "enemy", 60, 400);
    sapling.growth = { kind: "sapling", by: b.uid, t: 0 };
    sapling.hp = sapling.maxHp = 9000;
    const then = stuck.hp;
    for (let i = 0; i < BRAMBLES_LIT - 2; i++) stepSimulation(s);
    expect(stuck.hp).toBe(then);
    for (let i = 0; i < BRAMBLES_EVERY * BRAMBLES_STEPS; i++) stepSimulation(s);
    expect(stuck.hp).toBeLessThan(then - 30);
    expect(sapling.state).toBe("dead");
  });

  it("the clearing never sticks out of the room, wherever he calls", () => {
    for (let x = 30; x <= 450; x += 30) {
      for (let y = 110; y <= 690; y += 40) {
        const s = scene();
        s.b.pos = { x, y };
        until(s.s, () => !!s.b.brambles, CALL_ANSWERED + 5);
        const c = clearing(s.b.brambles!, BRAMBLES_STEPS);
        expect(c.x0).toBeGreaterThan(0);
        expect(c.x1).toBeLessThan(480);
        expect(c.y0).toBeGreaterThan(90);
        expect(c.y1).toBeLessThan(720);
      }
    }
  });
});

it("a cage hacked open is nobody's kill", () => {
  const s = battleState(4);
  boss(s);
  place(s, "root_cage", "enemy", 100, 300).growth = { kind: "cage", by: "x", t: 0 };
  place(s, "dryad", "enemy", 200, 300);
  for (const u of s.units) u.state = "dead";
  expect(battleEnemyLedger(s.units)).toEqual({ seen: ["elder_treant", "dryad"], slain: ["elder_treant", "dryad"] });
});

it("the same seed gives the same fight, on every mode", () => {
  const play = (tier?: "hard" | "elite") => {
    const s = battleState(9);
    const b = boss(s, tier);
    b.hp = b.maxHp = 900;
    b.moveSpeed = 28;
    ["knight", "fire_mage", "berserker", "healer"].forEach((id, i) => {
      const u = place(s, id, "player", 90 + i * 100, 600);
      u.hp = u.maxHp = u.maxHp * 4;
    });
    for (let i = 0; i < 900; i++) stepSimulation(s);
    return digest(s);
  };
  for (const t of [undefined, "hard", "elite"] as const) expect(play(t)).toBe(play(t));
});
