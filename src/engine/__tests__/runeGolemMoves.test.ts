// The Rune Golem's big moves (engine/BossMoves, kits/runeGolem): Rune Slam and the
// plates that burst in every mode, Shifting Ward on Hard and Elite, Reforge on Elite.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { battleEnemyLedger } from "@/engine/MatchController";
import { inMark } from "@/engine/BossMoves";
import { platesOn, runeGolemKit, scattered } from "@/engine/kits/runeGolem";
import { PLATE_BURSTS, SLAM_FALLS, WARD_EVERY, WARD_FIRST } from "@/engine/kits/runeGolemBeats";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { getUnitDef } from "@/data/units";
import type { Unit } from "@/types";
import type { KitCtx } from "@/engine/kits/UnitKit";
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
  const b = place(s, "rune_golem", "enemy", 240, 260);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  b.damage = 10;
  if (tier) b.bossTier = tier;
  return b;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
const pieces = (s: SimState) => s.units.filter((u) => u.growth?.kind === "plate" && u.state !== "dead");
const stunned = (u: Unit) => u.effects.some((e) => e.type === "stun");
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number): Unit => {
  const u = place(s, "warrior", "player", x, y); // (an archer would tumble away)
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0;
  u.hp = u.maxHp = 100000;
  return u;
};

describe("Rune Slam", () => {
  it("lights spokes all round him, hits who stands on one and nobody in a gap", () => {
    const s = battleState(1);
    const b = boss(s);
    const on = post(s, 240, 500);
    until(s, doing(b, "rune_slam"));
    const marks = b.bossMove!.marks!;
    expect(marks).toHaveLength(6);
    expect(marks.some((m) => inMark(m, on.pos))).toBe(true);
    // Every one of them ends at a wall.
    for (const m of marks) expect(m.to!.x < 10 || m.to!.x > 470 || m.to!.y < 94 || m.to!.y > 704).toBe(true);
    const mid = { x: (marks[0].to!.x + marks[1].to!.x) / 2, y: (marks[0].to!.y + marks[1].to!.y) / 2 };
    const off = post(s, mid.x, mid.y);
    expect(marks.some((m) => inMark(m, off.pos))).toBe(false);
    until(s, () => !b.bossMove || b.bossMove.t > SLAM_FALLS);
    expect(on.maxHp - on.hp).toBeGreaterThanOrEqual(18);
    expect(stunned(on)).toBe(true);
    expect(off.hp).toBe(off.maxHp);
  });

  it("whoever has feet steps into a gap in time", () => {
    const s = battleState(1);
    const b = boss(s);
    const quick = place(s, "archer", "player", 240, 500);
    quick.hp = quick.maxHp = 100000;
    quick.moveSpeed = 60;
    until(s, doing(b, "rune_slam"));
    const marks = b.bossMove!.marks!;
    for (let i = 0; i < SLAM_FALLS; i++) stepSimulation(s);
    expect(marks.some((m) => inMark(m, quick.pos))).toBe(false);
  });

  it("a stun while his fists are up stops it", () => {
    const s = battleState(1);
    const b = boss(s);
    const on = post(s, 240, 500);
    until(s, doing(b, "rune_slam"));
    for (let i = 0; i < SLAM_FALLS - 6; i++) stepSimulation(s);
    applyEffect(b, makeEffect("stun", { source: on.uid, durationSec: 1 }));
    until(s, () => !b.bossMove, 4);
    for (let i = 0; i < 12; i++) stepSimulation(s);
    expect(stunned(on)).toBe(false);
  });
});

describe("Runic Plating", () => {
  it("a plate cracks at each quarter, warns, then bursts: weaker armour, quicker fists", () => {
    const s = battleState(2);
    const b = boss(s);
    const near = post(s, 240, 310);
    const far = post(s, 240, 420);
    const slow = b.attackSpeed;
    b.abilityCooldown = 100000;
    b.hp = b.maxHp * 0.74;
    until(s, doing(b, "plate_breaks"), 3);
    expect(platesOn(b)).toBe(3);
    // A stun does not hold it back.
    applyEffect(b, makeEffect("stun", { source: near.uid, durationSec: 3 }));
    for (let i = 0; i < PLATE_BURSTS - 2; i++) stepSimulation(s);
    expect(stunned(near)).toBe(false);
    until(s, () => platesOn(b) === 2, 4);
    expect(stunned(near)).toBe(true);
    expect(stunned(far)).toBe(false);
    expect(b.attackSpeed).toBeLessThan(slow);
    expect(pieces(s)).toHaveLength(0);
    // Struck down to a tenth in one go: the other two go one after the other.
    b.hp = b.maxHp * 0.1;
    until(s, () => platesOn(b) === 0, 90);
    expect(b.bossPhase).toBe(3);
  });
});

describe("Shifting Ward", () => {
  const through = (b: Unit, by: Unit) => runeGolemKit.modifyIncomingDamage!(b, 100, by, {} as KitCtx);

  it("turns magic aside, then weapons, in turn, and only on Hard and Elite", () => {
    const s = battleState(3);
    const b = boss(s, "hard");
    const mage = post(s, 100, 600);
    mage.defId = "fire_mage";
    const steel = post(s, 380, 600);
    steel.defId = "knight";
    b.abilityCooldown = 100000;
    for (let i = 0; i < WARD_FIRST - 1; i++) stepSimulation(s);
    expect(through(b, mage)).toBeCloseTo(40);
    for (let i = 0; i < 3; i++) stepSimulation(s);
    expect(b.ward!.against).toBe("magic");
    expect(through(b, mage)).toBeLessThan(25);
    expect(through(b, steel)).toBeCloseTo(40);
    for (let i = 0; i < WARD_EVERY; i++) stepSimulation(s);
    expect(b.ward!.against).toBe("weapons");
    expect(through(b, mage)).toBeCloseTo(40);
    expect(through(b, steel)).toBeLessThan(25);

    const n = battleState(3);
    const plain = boss(n);
    post(n, 100, 600);
    for (let i = 0; i < 200; i++) stepSimulation(n);
    expect(plain.ward).toBeUndefined();
  });
});

describe("Reforge", () => {
  const scene = () => {
    const s = battleState(4);
    const b = boss(s, "elite");
    b.abilityCooldown = 100000;
    const one = post(s, 60, 690);
    one.damage = 0;
    b.hp = b.maxHp * 0.7;
    until(s, () => pieces(s).length > 0, 40);
    return { s, b, one };
  };

  it("what is left of a plate lies there, and he calls it back on", () => {
    const { s, b } = scene();
    expect(pieces(s)).toHaveLength(3);
    expect(platesOn(b)).toBe(2);
    // Two are smashed: only a third of it comes back.
    for (const u of pieces(s).slice(0, 2)) {
      u.hp = 0;
      u.state = "dead";
    }
    until(s, doing(b, "reforge"), 120);
    until(s, () => !b.bossMove, 80);
    expect(platesOn(b)).toBeCloseTo(2 + 1 / 3);
    expect(pieces(s)).toHaveLength(0);
    // It does not burst again for the same quarter.
    for (let i = 0; i < 100; i++) stepSimulation(s);
    expect(b.bossPhase).toBe(1);
  });

  it("smashed in time there is nothing to call, and a stun makes him start over", () => {
    const { s, b, one } = scene();
    until(s, doing(b, "reforge"), 120);
    applyEffect(b, makeEffect("stun", { source: one.uid, durationSec: 0.5 }));
    until(s, () => !b.bossMove, 4);
    expect(pieces(s)).toHaveLength(3);
    until(s, doing(b, "reforge"), 30);
    for (const u of pieces(s)) {
      u.hp = 0;
      u.state = "dead";
    }
    until(s, () => !b.bossMove, 4);
    expect(platesOn(b)).toBe(2);
  });

  it("the band goes for the pieces, ten blows smash any, and they are nobody's kill", () => {
    const { s } = scene();
    const orc = place(s, "archer", "player", 240, 470);
    orc.hp = orc.maxHp = 100000;
    until(s, () => !!orc.targetUid && s.units.find((u) => u.uid === orc.targetUid)?.defId === "rune_plate", 30);
    const u = pieces(s)[0];
    orc.damage = 1;
    let blows = 0;
    const kit = { ...u };
    while (kit.hp > 0 && blows < 50) {
      kit.hp -= Math.max(1, kit.maxHp / 10);
      blows++;
    }
    expect(blows).toBeLessThanOrEqual(11);
    for (const p of pieces(s)) p.state = "dead";
    expect(battleEnemyLedger(s.units).slain).not.toContain("rune_plate");
  });

  it("they go when he does", () => {
    const { s, b } = scene();
    b.hp = 0;
    b.state = "dead";
    stepSimulation(s);
    stepSimulation(s);
    expect(pieces(s)).toHaveLength(0);
  });

  it("comes down inside the room, well apart, wherever he stands", () => {
    for (let x = 30; x <= 450; x += 30) {
      for (let y = 114; y <= 690; y += 36) {
        const spots = scattered({ x, y }, [], (x + y) % 3);
        expect(spots).toHaveLength(3);
        for (const p of spots) {
          expect(p.x).toBeGreaterThanOrEqual(34);
          expect(p.x).toBeLessThanOrEqual(446);
          expect(p.y).toBeGreaterThanOrEqual(124);
          expect(p.y).toBeLessThanOrEqual(672);
        }
      }
    }
  });
});

it("the same seed gives the same fight, on every mode", () => {
  const play = (tier?: "hard" | "elite") => {
    const s = battleState(9);
    const b = boss(s, tier);
    b.hp = b.maxHp = 700;
    b.moveSpeed = getUnitDef("rune_golem").moveSpeed;
    ["knight", "fire_mage", "berserker", "healer"].forEach((id, i) => {
      const u = place(s, id, "player", 90 + i * 100, 600);
      u.hp = u.maxHp = u.maxHp * 4;
    });
    for (let i = 0; i < 900; i++) stepSimulation(s);
    return digest(s);
  };
  for (const t of [undefined, "hard", "elite"] as const) expect(play(t)).toBe(play(t));
});
