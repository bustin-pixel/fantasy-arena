// Bosses, rares and the mimic stand their ground (standsFirm): nothing on the field may move one
// that is not walking by itself, and a hit does not rock its sprite either. The bosses
// since 2026-12-25, the rares and the mimic since 2026-12-28 (all the user's).
import { beforeEach, describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { getUnitDef, standsFirm } from "@/data/units";
import { stepSimulation } from "@/engine/CombatSystem";
import { sendAsRare } from "@/engine/kits/rares";
import { makeRare } from "@/engine/kits/rares/moves";
import { observeMotion, resetMotion, unitMotion } from "@/engine/MotionFx";
import { bodyDist } from "@/engine/Reach";
import { HIT_FLASH_TICKS } from "@/utils/constants";
import type { SimState } from "@/engine/CombatSystem";
import type { Unit } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

const BOSSES = DUNGEON_IDS.flatMap((id) => getDungeon(id).tiers.flatMap((t) => t.boss ?? []));
const RARES = DUNGEON_IDS.map((id) => getDungeon(id).quest!.spawnId);
/** As it comes in the game: a rare is stamped by whoever sends it in. */
const send = (s: SimState, id: string, x = 240, y = 300): Unit => {
  const u = place(s, id, "enemy", x, y);
  if (id === "mimic") u.rare = makeRare("normal", u.damage, u.moveSpeed);
  if (RARES.includes(id)) sendAsRare(u, "normal");
  return u;
};

describe("bosses, rares and the mimic cannot be pushed", () => {
  beforeEach(() => resetMotion());

  it("covers the boss of every dungeon, and nothing holds any of them", () => {
    for (const id of BOSSES) {
      expect([id, getUnitDef(id).immovable]).toEqual([id, true]);
      expect([id, getUnitDef(id).wardedAgainst]).toEqual([id, ["stun", "slow", "snare", "silence", "fear", "polymorph"]]);
    }
  });

  it("covers every rare and the mimic, and their panels say so; the player's own Archmage, the goblin and what a rare calls give way", () => {
    const s = battleState(3);
    expect(RARES).toHaveLength(9);
    for (const id of [...RARES, "mimic"]) {
      expect([id, standsFirm(send(s, id))]).toEqual([id, true]);
      const said = (getUnitDef(id).traits ?? []).map((t) => t.description).join(" ");
      if (id !== "archmage") expect([id, /or pushes (it|him) back/.test(said)]).toEqual([id, true]);
    }
    expect(standsFirm(place(s, "archmage", "player", 240, 500))).toBe(false);
    for (const id of ["treasure_goblin", "arcane_wisp", "slime_clone", "skeleton"]) expect([id, standsFirm(place(s, id, "enemy", 240, 300))]).toEqual([id, false]);
  });

  it.each([...BOSSES, ...RARES, "mimic"])("%s does not budge in a crowd, and the crowd gives way", (id) => {
    const s = battleState(4);
    const boss = makeDummy(send(s, id));
    boss.blinkCooldown = 9999; // (nor may the Archmage blink away)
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
      const gap = bodyDist(u, boss); // (a foe at his side stands nearer: engine/Reach)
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

  it.each(["abomination", ...RARES, "mimic"])("a hit flashes the %s but neither slides nor lifts him, dead or alive", (id) => {
    const s = battleState(7);
    const boss = send(s, id);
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
