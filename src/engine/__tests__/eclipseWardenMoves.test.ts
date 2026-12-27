// The Eclipse Warden's big moves (engine/BossMoves, kits/eclipseWarden): Three Arrows in
// every mode, the eclipse on Hard and Elite, Two Wardens on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, marksOf } from "@/engine/BossMoves";
import { battleEnemyLedger } from "@/engine/MatchController";
import { arrowSpots } from "@/engine/kits/eclipseWarden";
import { ARROW_EVERY, ARROW_LANDS, ARROWS_LEAVE, ECLIPSE_FIRST, eclipseNow, HALF_BURNS, HALF_LIT, HALF_LIT_FIRST } from "@/engine/kits/eclipseWardenBeats";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { FIELD_WIDTH } from "@/utils/constants";
import type { Unit } from "@/types";
import { battleState, digest, place } from "./helpers";

const until = (s: SimState, done: () => boolean, most = 600) => {
  let n = 0;
  while (!done() && n < most) {
    stepSimulation(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
/** One who neither falls nor walks, and whose own shots do next to nothing. */
const boss = (s: SimState, tier?: "hard" | "elite"): Unit => {
  const b = place(s, "eclipse_warden", "enemy", 240, 200);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  if (tier) b.bossTier = tier;
  return b;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number): Unit => {
  const u = place(s, "warrior", "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0;
  u.hp = u.maxHp = 100000;
  return u;
};
const dusk = (s: SimState): Unit | undefined => s.units.find((u) => u.defId === "dusk_warden");
const sky = (b: Unit) => (b.warden?.sky ? eclipseNow(b.warden.sky) : null);
/** On Elite, down to half his life and in two. */
const inTwo = (s: SimState): [Unit, Unit] => {
  const b = boss(s, "elite");
  b.warden = { next: 1e9 };
  b.abilityCooldown = 1e9;
  b.hp = b.maxHp / 2;
  until(s, () => !!dusk(s));
  until(s, () => !b.bossMove);
  return [b, dusk(s)!];
};

describe("Three Arrows", () => {
  it("lights up under three of them, and comes down one after another", () => {
    const s = battleState(1);
    const b = boss(s);
    const band = [post(s, 100, 330), post(s, 240, 360), post(s, 390, 330)];
    until(s, doing(b, "three_arrows"));
    const marks = b.bossMove!.marks!;
    expect(marks.map((m) => m.at)).toEqual([0, 1, 2].map((i) => ARROW_LANDS + ARROW_EVERY * i));
    for (const u of band) expect(marks.filter((m) => inMark(m, u.pos))).toHaveLength(1);
    // Whoever stands in one is hit when that one lands, and no sooner.
    b.attackCooldown = 1e9;
    for (const m of marks) {
      const u = band.find((e) => inMark(m, e.pos))!;
      until(s, () => b.bossMove!.t === m.at);
      const before = u.hp;
      stepSimulation(s);
      expect(before - u.hp).toBeGreaterThanOrEqual(25);
    }
  });

  it("with one of them left, the other two fall beside that one", () => {
    const spots = arrowSpots([{ pos: { x: 240, y: 400 } } as Unit], 0);
    expect(spots).toHaveLength(3);
    expect(spots[0]).toEqual({ x: 240, y: 400 });
    for (const p of spots) expect(Math.hypot(p.x - 240, p.y - 400)).toBeLessThan(100);
  });

  it("is stopped by a stun before they leave the bow, and not after", () => {
    for (const [when, stopped] of [[ARROWS_LEAVE - 4, true], [ARROWS_LEAVE + 2, false]] as const) {
      const s = battleState(1);
      const b = boss(s);
      const u = post(s, 240, 360);
      until(s, doing(b, "three_arrows"));
      until(s, () => b.bossMove!.t === when);
      applyEffect(b, makeEffect("stun", { source: u.uid, durationSec: 1 }));
      stepSimulation(s);
      stepSimulation(s);
      expect(!b.bossMove).toBe(stopped);
    }
  });

  it("whoever has feet walks out of the circle", () => {
    const s = battleState(1);
    const b = boss(s);
    const u = place(s, "rogue", "player", 240, 420);
    u.hp = u.maxHp = 100000;
    until(s, doing(b, "three_arrows"));
    const mine = b.bossMove!.marks![0];
    until(s, () => b.bossMove!.t === mine.at);
    expect(inMark(mine, u.pos)).toBe(false);
  });
});

describe("Eclipse", () => {
  it("only on Hard and Elite", () => {
    const s = battleState(1);
    const b = boss(s);
    post(s, 240, 360);
    for (let i = 0; i < ECLIPSE_FIRST * 3; i++) {
      stepSimulation(s);
      expect(b.warden?.sky).toBeUndefined();
    }
  });

  it("burns the half most of them stand on, then the other", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    b.abilityCooldown = b.attackCooldown = 1e9;
    const left = [post(s, 120, 330), post(s, 80, 400)];
    const right = post(s, 400, 360);
    until(s, () => !!sky(b));
    expect(sky(b)!.side).toBe("left");
    b.attackCooldown = 1e9;
    until(s, () => sky(b)!.burning);
    expect(left[0].hp).toBe(left[0].maxHp);
    until(s, () => sky(b)!.turn === 1);
    for (const u of left) expect(u.hp).toBeLessThan(u.maxHp);
    expect(right.hp).toBe(right.maxHp);
    until(s, () => !b.warden!.sky);
    expect(right.hp).toBeLessThan(right.maxHp);
  });

  it("they run across, and back", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    b.abilityCooldown = 1e9;
    const u = place(s, "archer", "player", 170, 380);
    u.hp = u.maxHp = 100000;
    post(s, 60, 640);
    until(s, () => !!sky(b));
    until(s, () => !!sky(b)?.burning);
    expect(sky(b)!.side).toBe("left");
    expect(u.pos.x).toBeGreaterThan(FIELD_WIDTH / 2);
    until(s, () => sky(b)?.turn === 1 && sky(b)!.burning);
    expect(u.pos.x).toBeLessThan(FIELD_WIDTH / 2);
  });

  it("the floor that is lit is the floor that burns", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    post(s, 120, 330);
    until(s, () => !!sky(b));
    const seen = new Set<string>();
    while (b.warden!.sky) {
      const now = sky(b);
      if (now) {
        const [half] = marksOf(s.units).filter((m) => m.kind === "half");
        expect(inMark(half, { x: 100, y: 400 })).toBe(now.side === "left");
        expect(inMark(half, { x: 380, y: 400 })).toBe(now.side === "right");
        seen.add(`${now.turn}${now.burning}`);
      }
      stepSimulation(s);
    }
    expect(seen.size).toBe(4);
  });

  it("no arrows fall while it lasts", () => {
    const s = battleState(1);
    const b = boss(s, "elite");
    post(s, 240, 360);
    until(s, () => !!b.warden?.sky);
    for (let i = 0; i < HALF_LIT_FIRST + HALF_LIT * 2 + HALF_BURNS * 3 + 2; i++) {
      expect(b.bossMove?.id).not.toBe("three_arrows");
      stepSimulation(s);
    }
    expect(b.warden!.sky).toBeUndefined();
  });
});

describe("Two Wardens", () => {
  it("only on Elite", () => {
    for (const tier of [undefined, "hard"] as const) {
      const s = battleState(1);
      const b = boss(s, tier);
      post(s, 240, 360);
      b.hp = b.maxHp * 0.3;
      for (let i = 0; i < 400; i++) stepSimulation(s);
      expect(dusk(s)).toBeUndefined();
    }
  });

  it("at half his life there are two, apart, each with a life of his own", () => {
    const s = battleState(1);
    post(s, 240, 420);
    const [gold, violet] = inTwo(s);
    expect([gold.warden!.half, violet.warden!.half]).toEqual(["light", "dark"]);
    expect(violet.pos.x - gold.pos.x).toBeGreaterThan(150);
    expect(violet.maxHp).toBe(gold.maxHp);
    expect(violet.hp / violet.maxHp).toBeGreaterThan(0.99);
    const before = violet.hp;
    gold.hp -= 100;
    stepSimulation(s);
    expect(violet.hp).toBe(before);
  });

  it("from the very wall there is still room for both", () => {
    const s = battleState(1);
    post(s, 240, 420);
    const b = boss(s, "elite");
    b.pos = { x: 40, y: 200 };
    b.warden = { next: 1e9 };
    b.hp = b.maxHp / 2;
    until(s, () => !!dusk(s) && !b.bossMove);
    for (const u of [b, dusk(s)!]) {
      expect(u.pos.x).toBeGreaterThan(30);
      expect(u.pos.x).toBeLessThan(FIELD_WIDTH - 30);
    }
    expect(dusk(s)!.pos.x - b.pos.x).toBeGreaterThan(150);
  });

  it("the golden one calls the arrows, the violet one the eclipse", () => {
    const s = battleState(1);
    post(s, 240, 420);
    const [gold, violet] = inTwo(s);
    gold.abilityCooldown = 0;
    violet.abilityCooldown = 0;
    gold.warden!.next = violet.warden!.next = 0;
    const did = new Set<string>();
    for (let i = 0; i < 500; i++) {
      stepSimulation(s);
      if (gold.bossMove) did.add(`gold ${gold.bossMove.id}`);
      if (violet.bossMove) did.add(`violet ${violet.bossMove.id}`);
    }
    expect([...did].sort()).toEqual(["gold three_arrows", "violet eclipse"]);
  });

  it("whichever falls, the other takes in his light: faster, and hits harder", () => {
    for (const falls of ["light", "dark"] as const) {
      const s = battleState(1);
      const u = post(s, 240, 420);
      const [gold, violet] = inTwo(s);
      const [first, last] = falls === "light" ? [gold, violet] : [violet, gold];
      const was = { damage: last.damage, every: last.attackSpeed };
      first.hp = 1;
      applyEffect(first, makeEffect("burn", { source: u.uid, durationSec: 2, damagePerTick: 50, tickIntervalSec: 0.1 }));
      until(s, () => first.state === "dead");
      expect(s.phase).toBe("battle");
      // Not slain while the other stands.
      expect(battleEnemyLedger(s.units).slain).not.toContain(first.defId);
      until(s, doing(last, "last_light"));
      until(s, () => last.warden!.half === "both" && !last.bossMove);
      stepSimulation(s);
      expect(last.damage).toBeGreaterThan(was.damage * 2);
      expect(last.attackSpeed).toBeLessThan(was.every);
      // And he has both moves again.
      last.abilityCooldown = 0;
      last.warden!.next = 200;
      until(s, doing(last, "three_arrows"));
      until(s, doing(last, "eclipse"));
    }
  });

  it("when both have fallen the fight is won, and he is slain once", () => {
    const s = battleState(1);
    post(s, 240, 420);
    const [gold, violet] = inTwo(s);
    for (const u of [gold, violet]) {
      u.hp = 1;
      applyEffect(u, makeEffect("burn", { source: "x", durationSec: 2, damagePerTick: 50, tickIntervalSec: 0.1 }));
    }
    until(s, () => s.phase !== "battle");
    expect(battleEnemyLedger(s.units).slain.filter((id) => id === "eclipse_warden")).toHaveLength(1);
  });
});

it("the same fight twice is the same fight", () => {
  const run = () => {
    const s = battleState(7);
    const b = place(s, "eclipse_warden", "enemy", 240, 200);
    b.bossTier = "elite";
    b.hp = b.maxHp = 900;
    for (const [i, id] of ["knight", "fire_mage", "ranger", "healer"].entries()) {
      const u = place(s, id, "player", 90 + i * 100, 560);
      u.hp = u.maxHp = 900;
    }
    for (let i = 0; i < 900; i++) stepSimulation(s);
    return digest(s);
  };
  expect(run()).toEqual(run());
});
