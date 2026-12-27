// Seraphiel's big moves (engine/BossMoves, kits/fallenSeraph): Judgement and the prayer
// that can be broken in every mode, his choir on Hard and Elite, his last flight on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, isAirborne, marksOf } from "@/engine/BossMoves";
import { battleEnemyLedger } from "@/engine/MatchController";
import { choirSpots, MIDDLE, singing } from "@/engine/kits/fallenSeraph";
import { BEAM_STOPS, CRASHES, flownAt, LANE_COUNT, LANE_FLOWN, LANE_GLOWS, PILLAR_STRIKES, PRAYER_HEARD, SINGER_GONE, SINGS_AT, WINGS_BEAT } from "@/engine/kits/fallenSeraphBeats";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { targetable } from "@/engine/TargetingSystem";
import type { Unit } from "@/types";
import { battleState, digest, place } from "./helpers";

const until = (s: SimState, done: () => boolean, most = 900) => {
  let n = 0;
  while (!done() && n < most) {
    stepSimulation(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
/** One who does not walk, and whose own shots do next to nothing. */
const boss = (s: SimState, tier?: "hard" | "elite", y = 200): Unit => {
  const b = place(s, "fallen_seraph", "enemy", 240, y);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  b.resurrectionUsed = true;
  b.sanctuaryCooldown = 1e9;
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
const choir = (s: SimState) => s.units.filter((u) => u.defId === "choir_singer" && u.state !== "dead");
const stun = (u: Unit, sec: number) => applyEffect(u, makeEffect("stun", { source: "x", durationSec: sec }));

describe("Judgement", () => {
  it("follows the one with the most round it, stops, and strikes the spot", () => {
    const s = battleState(1);
    const b = boss(s);
    const alone = post(s, 400, 330);
    const [a, c, d] = [post(s, 120, 330), post(s, 150, 340), post(s, 135, 310)];
    until(s, doing(b, "judgement"));
    const mv = b.bossMove!;
    expect([a, c, d].map((u) => u.uid)).toContain(mv.wants);
    const prey = s.units.find((u) => u.uid === mv.wants)!;
    // It goes where that one goes…
    prey.pos = { x: 200, y: 420 };
    stepSimulation(s);
    expect(mv.marks![0].pos).toEqual({ x: 200, y: 420 });
    until(s, () => mv.t > BEAM_STOPS);
    prey.pos = { x: 330, y: 500 };
    const mate = prey === a ? c : a;
    mate.pos = { x: 205, y: 425 };
    const had = [mate, prey, alone].map((u) => u.hp);
    // …until it stops.
    until(s, () => mv.t > PILLAR_STRIKES);
    expect(mate.hp).toBeLessThan(had[0]);
    expect(prey.hp).toBe(had[1]);
    expect(alone.hp).toBe(had[2]);
  });

  it("the others walk away from it, and the one it follows does not run", () => {
    const s = battleState(2);
    const b = boss(s);
    const band = [post(s, 222, 245), post(s, 262, 245)];
    for (const u of band) u.moveSpeed = 80;
    until(s, doing(b, "judgement"));
    const mv = b.bossMove!;
    const prey = band.find((u) => u.uid === mv.wants)!;
    const mate = band.find((u) => u !== prey)!;
    until(s, () => mv.t >= BEAM_STOPS - 1);
    expect(prey.runTo).toBeUndefined();
    expect(inMark(mv.marks![0], mate.pos)).toBe(false);
    until(s, () => mv.t >= PILLAR_STRIKES - 1);
    expect(inMark(mv.marks![1], prey.pos)).toBe(false);
  });

  it("not twice running on the same one, and a stun stops it", () => {
    const s = battleState(3);
    const b = boss(s);
    post(s, 100, 330);
    post(s, 390, 330);
    until(s, doing(b, "judgement"));
    until(s, () => !b.bossMove);
    const first = b.lastPrey;
    until(s, doing(b, "judgement"));
    expect(b.bossMove!.wants).not.toBe(first);
    stun(b, 0.5);
    stepSimulation(s);
    expect(b.bossMove).toBeUndefined();
  });
});

describe("his prayer", () => {
  const praying = (tier?: "hard" | "elite") => {
    const s = battleState(4);
    const b = boss(s, tier);
    post(s, 240, 330);
    b.hp = 4000;
    b.abilityCooldown = 1e9;
    until(s, doing(b, "prayer"));
    return { s, b };
  };
  it("heals him when the ring is full", () => {
    const { s, b } = praying();
    until(s, () => !b.bossMove);
    expect(b.hp).toBeCloseTo(4750, -1);
  });
  it("breaks when he loses enough in time, his bubble counted, and he heals nothing", () => {
    const { s, b } = praying();
    until(s, () => b.bossMove!.t > 20);
    b.shieldHp = 0;
    b.hp -= 250;
    stepSimulation(s);
    expect(b.bossMove!.id).toBe("prayer");
    b.hp -= 250;
    stepSimulation(s);
    expect(b.bossMove!.id).toBe("prayer_breaks");
    until(s, () => !b.bossMove);
    expect(b.hp).toBe(3500);
  });
  it("too late is too late", () => {
    const { s, b } = praying();
    until(s, () => b.bossMove!.t > PRAYER_HEARD);
    b.hp -= 1000;
    stepSimulation(s);
    expect(b.bossMove!.id).toBe("prayer");
  });
  it("he does not pray while he is whole, nor silenced", () => {
    const s = battleState(5);
    const b = boss(s);
    post(s, 240, 330);
    b.abilityCooldown = 1e9;
    for (let i = 0; i < 300; i++) stepSimulation(s);
    expect(b.bossMove).toBeUndefined();
    b.hp = 2000;
    for (let i = 0; i < 100; i++) {
      applyEffect(b, makeEffect("silence", { source: "x", durationSec: 1 }));
      stepSimulation(s);
      expect(b.bossMove).toBeUndefined();
    }
  });
});

describe("Choir", () => {
  const called = (tier: "hard" | "elite" = "hard") => {
    const s = battleState(6);
    const b = boss(s, tier);
    b.abilityCooldown = 1e9;
    const u = post(s, 240, 330);
    until(s, () => !!b.seraph);
    b.seraph!.pray = 1e9;
    b.hp = 3400;
    until(s, () => choir(s).length === 2);
    return { s, b, u };
  };

  it("only on Hard and Elite", () => {
    const s = battleState(7);
    const b = boss(s);
    post(s, 240, 330);
    b.hp = 1000;
    for (let i = 0; i < 400; i++) stepSimulation(s);
    expect(s.units.some((u) => u.defId === "choir_singer")).toBe(false);
  });

  it("nothing hurts him while either of them sings", () => {
    const { s, b } = called();
    until(s, () => choir(s).every(singing));
    b.sanctuaryCooldown = 1e9;
    const had = b.hp;
    applyEffect(b, makeEffect("burn", { source: s.units[1].uid, durationSec: 3, damagePerTick: 50, tickIntervalSec: 0.5 }));
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(b.hp).toBe(had);
    choir(s)[0].hp = 0;
    choir(s)[0].state = "dead";
    for (let i = 0; i < 10; i++) stepSimulation(s);
    expect(b.hp).toBe(had);
    // Stunned, the last one has to hold its breath.
    stun(choir(s)[0], 5);
    for (let i = 0; i < 20; i++) stepSimulation(s);
    expect(b.hp).toBeLessThan(had);
  });

  it("a band goes and silences them, whatever it is made of", () => {
    for (const deck of [["knight", "healer", "rogue"], ["archer", "priest"], ["fire_mage", "warlock", "healer"]]) {
      const s = battleState(8);
      const b = boss(s, "hard");
      b.damage = 0;
      b.abilityCooldown = 1e9;
      const band = deck.map((id, i) => place(s, id, "player", 200 + i * 60, 360));
      for (const u of band) u.hp = u.maxHp = 100000;
      until(s, () => !!b.seraph);
      b.seraph!.pray = 1e9;
      b.hp = 3400;
      until(s, () => choir(s).length === 2);
      until(s, () => choir(s).length === 0, SINGER_GONE + 30);
      expect(s.units.filter((u) => u.defId === "choir_singer" && !u.eaten).length).toBe(2);
    }
  });

  it("sung out, or when he falls, they go back into the ground, and nobody earns them", () => {
    const { s, b } = called();
    const two = choir(s);
    until(s, () => two.every((u) => u.eaten), SINGER_GONE + 5);
    expect(b.state).not.toBe("dead");
    expect(battleEnemyLedger(s.units).slain).toEqual([]);
    const t = called();
    until(t.s, () => choir(t.s).every(singing));
    t.b.hp = 0;
    t.b.state = "dead";
    until(t.s, () => choir(t.s).length === 0, 40);
  });

  it("twice in a fight, beside him, clear of the walls and of each other", () => {
    const { s, b } = called();
    for (const u of choir(s)) u.state = "dead";
    until(s, () => !b.bossMove);
    for (let i = 0; i < 100; i++) stepSimulation(s);
    expect(choir(s).length).toBe(0);
    b.hp = 1400;
    until(s, () => choir(s).length === 2);
    expect(b.bossPhase).toBe(2);
    for (const from of [{ x: 240, y: 200 }, { x: 30, y: 114 }, { x: 450, y: 114 }, { x: 30, y: 690 }, { x: 450, y: 690 }, { x: 240, y: 690 }]) {
      const spots = choirSpots(from);
      expect(spots.length).toBe(2);
      for (const p of spots) {
        expect(p.x).toBeGreaterThanOrEqual(36);
        expect(p.x).toBeLessThanOrEqual(444);
        expect(Math.hypot(p.x - from.x, p.y - from.y)).toBeGreaterThan(60);
      }
      expect(Math.hypot(spots[0].x - spots[1].x, spots[0].y - spots[1].y)).toBeGreaterThanOrEqual(66);
    }
  });
});

describe("Last Flight", () => {
  const off = (seed = 9) => {
    const s = battleState(seed);
    const b = boss(s, "elite");
    b.bossPhase = 2;
    b.abilityCooldown = 1e9;
    const band = [post(s, 120, 330), post(s, 360, 420), post(s, 240, 560)];
    b.hp = 2400;
    until(s, doing(b, "last_flight"));
    return { s, b, band, mv: b.bossMove! };
  };

  it("only on Elite, and once", () => {
    const s = battleState(10);
    const b = boss(s, "hard");
    b.bossPhase = 2;
    post(s, 240, 330);
    b.hp = 1000;
    for (let i = 0; i < 300; i++) {
      stepSimulation(s);
      expect(b.bossMove?.id).not.toBe("last_flight");
    }
    const t = off();
    until(t.s, () => !t.b.bossMove);
    for (let i = 0; i < 300; i++) {
      stepSimulation(t.s);
      expect(t.b.bossMove?.id).not.toBe("last_flight");
    }
  });

  it("nobody can reach him up there, and every lane is lit before it burns", () => {
    const { s, b, band, mv } = off();
    until(s, () => mv.t > WINGS_BEAT + 1);
    expect(targetable(b)).toBe(false);
    expect(isAirborne(b)).toBe(true);
    const had = b.hp;
    applyEffect(b, makeEffect("burn", { source: band[0].uid, durationSec: 3, damagePerTick: 50, tickIntervalSec: 0.5 }));
    let hits = 0;
    let last = band.map((u) => u.hp);
    while (mv.t < CRASHES) {
      const now = marksOf(s.units);
      stepSimulation(s);
      band.forEach((u, i) => {
        if (u.hp < last[i]) {
          hits++;
          // Whoever was hit stood on floor that had been lit for a while.
          expect(now.some((m) => inMark(m, u.pos) && m.t >= LANE_GLOWS - 1)).toBe(true);
        }
      });
      last = band.map((u) => u.hp);
    }
    expect(hits).toBeGreaterThan(1);
    expect(b.hp).toBe(had);
    expect(mv.marks!.filter((m) => m.kind === "light").length).toBe(LANE_COUNT);
    // Each from where the last one ended.
    for (let i = 1; i < LANE_COUNT; i++) expect(mv.marks![i].pos).toEqual(mv.marks![i - 1].to);
    expect(flownAt(LANE_COUNT - 1) + LANE_FLOWN).toBeLessThan(CRASHES);
  });

  it("he comes down in the middle, and lies there where they can hit him", () => {
    const { s, b, mv } = off();
    const under = post(s, 250, 350);
    until(s, () => mv.t > CRASHES);
    expect(b.pos).toEqual(MIDDLE);
    expect(under.hp).toBeLessThan(100000);
    expect(targetable(b)).toBe(true);
    expect(b.bossMove).toBe(mv);
    until(s, () => !b.bossMove);
  });

  it("whoever has feet walks clear of the lanes and the crash", () => {
    const { s, band, mv } = off();
    for (const u of band) u.moveSpeed = 80;
    let hit = 0;
    let had = band.map((u) => u.hp);
    until(s, () => {
      hit += band.filter((u, i) => u.hp < had[i]).length;
      had = band.map((u) => u.hp);
      return mv.t > CRASHES;
    });
    expect(hit).toBeLessThanOrEqual(2);
  });
});

it("the same fight twice is the same fight", () => {
  const run = () => {
    const s = battleState(11);
    const b = place(s, "fallen_seraph", "enemy", 240, 200);
    b.bossTier = "elite";
    b.hp = b.maxHp = 3000;
    for (const [i, id] of ["knight", "archer", "fire_mage", "healer"].entries()) {
      const u = place(s, id, "player", 120 + i * 80, 420);
      u.hp = u.maxHp = 2000;
      u.damage *= 5;
    }
    for (let i = 0; i < 1500; i++) stepSimulation(s);
    return digest(s);
  };
  expect(run()).toBe(run());
  expect(SINGS_AT).toBeGreaterThan(0);
});
