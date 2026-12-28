// Bosses stand their ground (UnitDef.immovable): nothing on the field may move one
// that is not walking by itself, and a hit does not rock its sprite either.
import { beforeEach, describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { getUnitDef } from "@/data/units";
import { stepSimulation } from "@/engine/CombatSystem";
import { observeMotion, resetMotion, unitMotion } from "@/engine/MotionFx";
import { HIT_FLASH_TICKS } from "@/utils/constants";
import { battleState, makeDummy, place } from "./helpers";

const BOSSES = DUNGEON_IDS.flatMap((id) => getDungeon(id).tiers.flatMap((t) => t.boss ?? []));

describe("bosses cannot be pushed", () => {
  beforeEach(() => resetMotion());

  it("covers the boss of every dungeon, and nothing holds any of them", () => {
    for (const id of BOSSES) {
      expect([id, getUnitDef(id).immovable]).toEqual([id, true]);
      expect([id, getUnitDef(id).wardedAgainst]).toEqual([id, ["stun", "slow", "snare", "silence", "fear", "polymorph"]]);
    }
  });

  it.each(BOSSES)("%s does not budge in a crowd, and the crowd gives way", (id) => {
    const s = battleState(4);
    const boss = makeDummy(place(s, id, "enemy", 240, 300));
    boss.abilityCooldown = 9999; // (his big moves do take him places)
    const crowd = [
      place(s, "warrior", "player", 240, 316),
      place(s, "warrior", "player", 228, 312),
      place(s, "warrior", "player", 252, 312),
      place(s, "skeleton", "enemy", 240, 288), // his own side jostles him too
      place(s, "skeleton", "enemy", 240, 300), // standing exactly inside him
    ].map((u) => makeDummy(u));
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(boss.pos).toEqual({ x: 240, y: 300 });
    for (const u of crowd) {
      const gap = Math.hypot(u.pos.x - boss.pos.x, u.pos.y - boss.pos.y);
      expect(gap).toBeGreaterThan(u.radius + boss.radius - 6);
    }
  });

  it("two ordinary units still share the push", () => {
    const s = battleState(5);
    const a = makeDummy(place(s, "warrior", "player", 240, 300));
    const b = makeDummy(place(s, "skeleton", "enemy", 250, 300));
    stepSimulation(s);
    expect(a.pos.x).toBeLessThan(240);
    expect(b.pos.x).toBeGreaterThan(250);
  });

  it("two bosses still get out of each other", () => {
    const s = battleState(6);
    const a = makeDummy(place(s, "bloater", "enemy", 240, 300));
    const b = makeDummy(place(s, "abomination", "enemy", 250, 300));
    makeDummy(place(s, "warrior", "player", 240, 640)); // keep the match live
    for (let i = 0; i < 20; i++) stepSimulation(s);
    expect(b.pos.x - a.pos.x).toBeGreaterThan(a.radius + b.radius - 6);
  });

  it("a hit flashes a boss but neither slides nor lifts him, dead or alive", () => {
    const s = battleState(7);
    const boss = place(s, "abomination", "enemy", 240, 300);
    const orc = place(s, "orc", "player", 240, 340);
    const look = (tick: number, now: number) =>
      observeMotion({ ...s, tick, waveBanner: null, clockTicks: 0 }, now);
    look(1, 100);
    look(1, 101); // his drop-in is over
    boss.hitFlash = HIT_FLASH_TICKS;
    boss.attackedByUid = orc.uid;
    look(2, 102);
    expect(unitMotion(boss, 0, 0, 102).white).toBeGreaterThan(0.5);
    const still = (from: number) => {
      for (let t = from; t < from + 0.7; t += 0.03) {
        const m = unitMotion(boss, 0, 0, t);
        expect([Math.abs(m.dx), Math.abs(m.dy), m.lift]).toEqual([0, 0, 0]);
      }
    };
    still(102);
    boss.state = "dead";
    look(3, 104);
    still(104);
  });
});

describe("one that keeps its distance", () => {
  it("does not back its head off the top of the screen", () => {
    const s = battleState(4);
    const boss = makeDummy(place(s, "eclipse_warden", "enemy", 240, 200));
    boss.abilityCooldown = 9999;
    boss.moveSpeed = getUnitDef(boss.defId).moveSpeed;
    const foe = makeDummy(place(s, "warrior", "player", 240, 260));
    foe.moveSpeed = 90;
    let least = 999;
    for (let i = 0; i < 400; i++) {
      stepSimulation(s);
      least = Math.min(least, boss.pos.y);
    }
    expect(least).toBeGreaterThanOrEqual(getUnitDef("eclipse_warden").headroom!);
    expect(least).toBeLessThan(180); // (he did back away)
  });
});
