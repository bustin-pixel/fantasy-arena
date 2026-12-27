// The Forge Golem's big moves (engine/BossMoves, kits/forgeGolem): Furnace Breath in
// every mode, Molten Floor on Hard and Elite, Meltdown on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, marksOf, MARK_DEPTH } from "@/engine/BossMoves";
import { BREATH, vents } from "@/engine/kits/forgeGolem";
import { BREATH_BLOWS, BREATH_ENDS, FLOOR_FIRST, HEAT_RISES, LAVA_R, VENTS_OPEN } from "@/engine/kits/forgeGolemBeats";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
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
/** One who does not fall, nor walk. */
const boss = (s: SimState, tier?: "hard" | "elite"): Unit => {
  const b = place(s, "forge_golem", "enemy", 240, 260);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  if (tier) b.bossTier = tier;
  return b;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
const alight = (u: Unit) => u.effects.some((e) => e.type === "burn");
const stop = (b: Unit, by: Unit) => applyEffect(b, makeEffect("stun", { source: by.uid, durationSec: 1 }));
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number): Unit => {
  const u = place(s, "warrior", "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0;
  u.hp = u.maxHp = 100000;
  return u;
};
const floor = (a: { x: number; y: number }, b: { x: number; y: number }) => Math.hypot(a.x - b.x, (a.y - b.y) / MARK_DEPTH);

describe("Furnace Breath", () => {
  it("covers a cone before him, near and far, and sets whoever stands in it alight", () => {
    const s = battleState(1);
    const b = boss(s);
    const near = post(s, 240, 320);
    const far = post(s, 250, 460);
    const beside = post(s, 420, 270);
    until(s, doing(b, "furnace_breath"));
    const m = b.bossMove!.mark!;
    expect([near, far, beside].map((u) => inMark(m, u.pos))).toEqual([true, true, false]);
    // The nearer one first.
    until(s, () => alight(near));
    expect(b.bossMove!.t).toBeGreaterThanOrEqual(BREATH_BLOWS);
    expect(alight(far)).toBe(false);
    until(s, () => !b.bossMove);
    for (const u of [near, far]) {
      expect(u.maxHp - u.hp).toBeGreaterThanOrEqual(15);
      expect(u.maxHp - u.hp).toBeLessThan(35); // once, and the burn
    }
    expect(beside.hp).toBe(beside.maxHp);
  });

  it("turns to where the most of them stand", () => {
    const s = battleState(1);
    const b = boss(s);
    post(s, 240, 310);
    const others = [post(s, 90, 300), post(s, 60, 250), post(s, 80, 220)];
    until(s, doing(b, "furnace_breath"));
    for (const u of others) expect(inMark(b.bossMove!.mark!, u.pos)).toBe(true);
  });

  it("whoever has feet is out at the side in time, and stays out while it pours", () => {
    const s = battleState(1);
    const b = boss(s);
    const quick = place(s, "archer", "player", 240, 400);
    quick.hp = quick.maxHp = 100000;
    quick.moveSpeed = 90;
    until(s, doing(b, "furnace_breath"));
    const m = b.bossMove!.mark!;
    for (let i = 0; i < BREATH_BLOWS; i++) stepSimulation(s);
    for (let i = BREATH_BLOWS; i < BREATH_ENDS; i++) {
      expect(inMark(m, quick.pos)).toBe(false);
      stepSimulation(s);
    }
    expect(alight(quick)).toBe(false);
  });

  it("a stun before the fire comes stops it", () => {
    const s = battleState(1);
    const b = boss(s);
    const on = post(s, 240, 400);
    until(s, doing(b, "furnace_breath"));
    for (let i = 0; i < BREATH_BLOWS - 6; i++) stepSimulation(s);
    stop(b, on);
    until(s, () => !b.bossMove, 4);
    for (let i = 0; i < 20; i++) stepSimulation(s);
    expect(alight(on)).toBe(false);
  });

  it("is all he does on Normal and in Endless", () => {
    const s = battleState(1);
    const b = boss(s);
    post(s, 240, 330);
    b.hp = 1000;
    const seen = new Set<string>();
    for (let i = 0; i < 900; i++) {
      stepSimulation(s);
      if (b.bossMove) seen.add(b.bossMove.id);
    }
    expect([...seen]).toEqual(["furnace_breath"]);
    expect(b.forge).toBeUndefined();
  });
});

describe("Molten Floor", () => {
  it("opens under them on Hard, and stays", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    const [one, two] = [post(s, 150, 420), post(s, 330, 420)];
    expect(until(s, doing(b, "molten_floor"))).toBeGreaterThanOrEqual(FLOOR_FIRST - 1);
    expect(b.bossMove!.marks!.map((m) => m.pos)).toEqual([one.pos, two.pos]);
    until(s, () => (b.forge?.pools.length ?? 0) === 2, VENTS_OPEN + 3);
    const had = one.hp;
    for (let i = 0; i < 200; i++) stepSimulation(s);
    expect(had - one.hp).toBeGreaterThan(20);
    expect(marksOf(s.units).filter((m) => m.kind === "lava").length).toBeGreaterThanOrEqual(2);
    // Gone with him.
    b.state = "dead";
    expect(marksOf(s.units)).toEqual([]);
  });

  it("a stun while his fists are up stops it", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    const on = post(s, 240, 420);
    until(s, doing(b, "molten_floor"));
    for (let i = 0; i < 8; i++) stepSimulation(s);
    stop(b, on);
    until(s, () => !b.bossMove, 4);
    for (let i = 0; i < 30; i++) stepSimulation(s);
    expect(b.forge!.pools).toEqual([]);
  });

  it("always leaves a path between the pools, and to the walls", () => {
    const s = battleState(1);
    const pools: { x: number; y: number }[] = [];
    const foes = [post(s, 240, 330), post(s, 250, 340), post(s, 60, 640), post(s, 420, 200)];
    for (let i = 0; i < 12; i++) pools.push(...vents(foes, pools, 3, i));
    expect(pools.length).toBeGreaterThan(6);
    pools.forEach((p, i) => {
      expect(p.x).toBeGreaterThan(LAVA_R + 10);
      expect(p.x).toBeLessThan(480 - LAVA_R - 10);
      for (const q of pools.slice(i + 1)) expect(floor(p, q)).toBeGreaterThan(LAVA_R * 2 + 10);
    });
  });

  it("whoever wants to get past one walks round it, and is not burnt", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    b.attackCooldown = b.abilityCooldown = 1e9;
    b.forge = { pools: [{ x: 240, y: 400, t: 50 }, { x: 336, y: 400, t: 50 }], next: 1e9 };
    const walker = place(s, "warrior", "player", 243, 560);
    walker.hp = walker.maxHp = 100000;
    walker.abilityCooldown = 1e9;
    const lava = marksOf(s.units);
    let into = 0;
    until(s, () => {
      if (lava.some((m) => inMark(m, walker.pos))) into++;
      return walker.state === "attacking";
    }, 300);
    expect(into).toBe(0);
    expect(walker.hp).toBe(walker.maxHp);
  });

  it("whoever stands in one between him and its edge gets out all the same", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    b.attackCooldown = b.abilityCooldown = 1e9;
    // (The nearest edge is under his feet: they pushed at it till they died.)
    b.pos = { x: 242, y: 140 };
    b.forge = { pools: [{ x: 233, y: 213, t: 50 }], next: 1e9 };
    const u = place(s, "knight", "player", 243, 203);
    u.hp = u.maxHp = 100000;
    u.abilityCooldown = 1e9;
    const pool = marksOf(s.units)[0];
    expect(inMark(pool, u.pos)).toBe(true);
    until(s, () => !inMark(pool, u.pos), 60);
    // And back at him, from where there is floor to stand on.
    until(s, () => u.state === "attacking" && !inMark(pool, u.pos), 200);
  });
});

describe("Meltdown", () => {
  const melting = (seed = 1) => {
    const s = battleState(seed);
    const b = boss(s, "elite");
    b.forge = { pools: [], next: 1e9 };
    b.abilityCooldown = 1e9;
    b.hp = 1600;
    const on = post(s, 80, 640);
    until(s, doing(b, "meltdown"), 5);
    return { s, b, on };
  };
  /** Struck every so many ticks, from now to the end of it. */
  const strikes = (s: SimState, b: Unit, every: number) => {
    const by = place(s, "archer", "player", 240, 430);
    by.hp = by.maxHp = 100000;
    by.moveSpeed = 0;
    by.damage = 1;
    by.abilityCooldown = 1e9;
    until(s, () => {
      by.attackCooldown = s.tick % every === 0 ? 0 : 1e9;
      return b.bossMove?.id !== "meltdown";
    });
    return b.bossMove?.id;
  };

  it("left alone he goes off, and it reaches the far corner: the nearer the sooner", () => {
    const { s, b, on } = melting();
    const near = post(s, 240, 420);
    until(s, doing(b, "boils_over"));
    until(s, () => near.hp < near.maxHp);
    expect(on.hp).toBe(on.maxHp);
    until(s, () => on.hp < on.maxHp, 60);
    expect(on.maxHp - on.hp).toBeGreaterThanOrEqual(30);
    // Once in a fight.
    until(s, () => !b.bossMove, 100);
    for (let i = 0; i < 400; i++) stepSimulation(s);
    expect(b.bossMove).toBeUndefined();
  });

  it("enough blows cool him, and then he is easier to hurt", () => {
    const { s, b, on } = melting();
    expect(strikes(s, b, 5)).toBe("cools_off");
    expect(on.hp).toBe(on.maxHp);
    const by = s.units.find((u) => u.defId === "archer")!;
    by.damage = 100;
    by.attackCooldown = 0;
    const had = b.hp;
    until(s, () => had - b.hp > 10, 60); // (an arrow of before may still be on its way)
    expect(had - b.hp).toBeGreaterThanOrEqual(125);
  });

  it("too few do not; frost does it alone", () => {
    const slow = melting();
    expect(strikes(slow.s, slow.b, 40)).toBe("boils_over");
    const { s, b, on } = melting();
    until(s, () => b.bossMove!.t >= HEAT_RISES, 40);
    applyEffect(b, makeEffect("slow", { source: on.uid, durationSec: 12, magnitude: 0.3, cold: true }));
    until(s, () => b.bossMove?.id !== "meltdown");
    expect(b.bossMove?.id).toBe("cools_off");
  });

  it("fire does not cool him", () => {
    const { s, b, on } = melting();
    until(s, () => b.bossMove!.t >= HEAT_RISES, 40);
    applyEffect(b, makeEffect("burn", { source: on.uid, durationSec: 30, damagePerTick: 1, tickIntervalSec: 0.1 }));
    until(s, () => b.bossMove?.id !== "meltdown");
    expect(b.bossMove?.id).toBe("boils_over");
  });

  it("the Ice Mage's blows are frost", () => {
    const { s, b } = melting();
    const mage = place(s, "ice_mage", "player", 240, 380);
    mage.hp = mage.maxHp = 100000;
    until(s, () => b.effects.some((e) => e.cold), 200);
  });

  it("does not begin on Hard", () => {
    const s = battleState(1);
    const b = boss(s, "hard");
    b.hp = 1000;
    post(s, 240, 420);
    for (let i = 0; i < 600; i++) {
      stepSimulation(s);
      expect(b.bossMove?.id).not.toBe("meltdown");
    }
  });
});

it("same seed, same fight", () => {
  const run = () => {
    const s = battleState(5);
    const b = place(s, "forge_golem", "enemy", 240, 200);
    b.bossTier = "elite";
    ["warrior", "archer", "ice_mage", "healer"].forEach((id, i) => place(s, id as Unit["defId"], "player", 90 + i * 100, 600));
    for (let i = 0; i < 1500; i++) stepSimulation(s);
    return digest(s);
  };
  expect(run()).toEqual(run());
  expect(BREATH.r).toBeGreaterThan(200);
});
