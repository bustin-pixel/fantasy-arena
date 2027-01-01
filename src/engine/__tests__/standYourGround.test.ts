// Stand Your Ground (the user, 2026-12-31: "Can't be pushed back by enemies", and then: "just when he's
// attacking and standing still"): what every knight is by nature. It still takes the blow, can be seized and
// pulled, makes way for the body of a boss, and on the move it gives way like anybody.
import { beforeEach, describe, expect, it } from "vitest";
import { NATURES } from "@/data/tendencies";
import { DECKABLE_UNIT_IDS, getUnitDef, holdsGround } from "@/data/units";
import { pushBack, throwClear } from "@/engine/BossMoves";
import { stepSimulation } from "@/engine/CombatSystem";
import { observeMotion, resetMotion, unitMotion } from "@/engine/MotionFx";
import { bodyDist } from "@/engine/Reach";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { HIT_FLASH_TICKS } from "@/utils/constants";
import { battleState, digest, makeDummy, place, runMatch } from "./helpers";

const KNIGHTS = ["knight", "holy_knight", "aegis_knight", "slime_knight"];
const at = (u: { pos: { x: number; y: number } }) => ({ x: u.pos.x, y: u.pos.y });

describe("who stands his ground", () => {
  it("the four knights, and the ghost of one; nobody else", () => {
    expect(DECKABLE_UNIT_IDS.filter((id) => holdsGround({ defId: id })).sort()).toEqual([...KNIGHTS].sort());
    expect(holdsGround({ defId: "visage_knight" })).toBe(true);
    expect(getUnitDef("knight").nature).toMatchObject({ name: "Stand Your Ground", text: "Can't be pushed back by enemies while attacking or standing still." });
  });
  it("the Book of Tendencies has a page for every nature there is", () => {
    expect(Object.keys(NATURES).sort()).toEqual([...new Set(DECKABLE_UNIT_IDS.flatMap((id) => getUnitDef(id).nature?.name ?? []))].sort());
  });
});

describe.each(KNIGHTS)("Stand Your Ground: %s", (id) => {
  beforeEach(() => resetMotion());

  it("does not budge in a crowd of enemies, and the crowd gives way", () => {
    const s = battleState(4);
    const knight = makeDummy(place(s, id, "player", 240, 300));
    const crowd = [[240, 284], [228, 288], [252, 288], [240, 300]].map(([x, y]) => makeDummy(place(s, "skeleton", "enemy", x, y)));
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(at(knight)).toEqual({ x: 240, y: 300 });
    for (const u of crowd) expect(bodyDist(u, knight)).toBeGreaterThan(u.radius + knight.radius - 6);
  });

  it("gives its own side room, as ever", () => {
    const s = battleState(5);
    const knight = makeDummy(place(s, id, "player", 240, 300));
    makeDummy(place(s, "warrior", "player", 250, 300));
    makeDummy(place(s, "skeleton", "enemy", 240, 640));
    stepSimulation(s);
    expect(knight.pos.x).toBeLessThan(240);
  });

  it("a move that throws everybody back leaves it standing; what held it still puts it down somewhere", () => {
    const s = battleState(6);
    const [knight, warrior] = [place(s, id, "player", 240, 300), place(s, "warrior", "player", 300, 300)];
    for (const u of [knight, warrior]) pushBack(u, { x: 260, y: 260 }, 150);
    expect([!!knight.thrown, !!warrior.thrown]).toEqual([false, true]);
    throwClear(knight, { x: 260, y: 260 }, 150);
    expect(!!knight.thrown).toBe(true);
  });

  it("makes way for a boss, a little at a time, and the boss stays put", () => {
    const s = battleState(7);
    const knight = makeDummy(place(s, id, "player", 250, 310));
    const boss = makeDummy(place(s, "bloater", "enemy", 240, 300));
    boss.abilityCooldown = 9999;
    let most = 0;
    for (let i = 0; i < 40; i++) {
      const was = at(knight);
      stepSimulation(s);
      most = Math.max(most, Math.hypot(knight.pos.x - was.x, knight.pos.y - was.y));
    }
    expect(at(boss)).toEqual({ x: 240, y: 300 });
    expect(most).toBeLessThan(6);
    expect(bodyDist(knight, boss)).toBeGreaterThan(knight.radius + boss.radius - 6);
  });

  it("a hit flashes it and does not rock it back; only the last one takes it off its feet", () => {
    const s = battleState(8);
    const knight = place(s, id, "player", 240, 300);
    const orc = place(s, "orc", "enemy", 240, 340);
    const look = (tick: number, now: number) => observeMotion({ ...s, tick, waveBanner: null, clockTicks: 0 }, now);
    look(1, 100);
    look(1, 101);
    knight.hitFlash = HIT_FLASH_TICKS;
    knight.attackedByUid = orc.uid;
    look(2, 102);
    expect(unitMotion(knight, 0, 0, 102).white).toBeGreaterThan(0.5);
    for (let t = 102; t < 102.7; t += 0.03) {
      const m = unitMotion(knight, 0, 0, t);
      expect([Math.abs(m.dx), Math.abs(m.dy), m.lift]).toEqual([0, 0, 0]);
    }
    knight.state = "dead";
    look(3, 102.8);
    expect(Math.abs(unitMotion(knight, 0, 0, 103.2).dy), "the last blow").toBeGreaterThan(0);
  });
});

describe("in a fight", () => {
  it("on the move he gives way like anybody: in the crowd, and to a move that throws him back", () => {
    const shared = (id: string, stride: { x: number; y: number }) => {
      const s = battleState(9);
      const [u, foe] = [place(s, id, "player", 240, 400), makeDummy(place(s, "skeleton", "enemy", 240, 350))];
      // (Frightened he runs; so it is a step of his own.)
      if (stride.y) applyEffect(u, makeEffect("fear", { source: foe.uid, durationSec: 5 }));
      else makeDummy(u);
      const was = at(u);
      stepSimulation(s);
      return { pushed: Math.hypot(u.pos.x - was.x - (u.stride?.x ?? 0), u.pos.y - was.y - (u.stride?.y ?? 0)), u };
    };
    const walks = shared("knight", { x: 0, y: 1 });
    expect(walks.pushed).toBeGreaterThan(1);
    expect(holdsGround(walks.u)).toBe(false);
    pushBack(walks.u, { x: 240, y: 300 }, 200);
    expect(!!walks.u.thrown).toBe(true);
    const stands = shared("knight", { x: 0, y: 0 });
    expect([stands.pushed, holdsGround(stands.u)]).toEqual([0, true]);
  });

  // (A queue of them used to shove him before it like a train, from the middle of the field to the wall at the bottom.)
  it.each([240, 250])("a row of skeletons behind one another does not shove him over the field, but comes round him (from x %i)", (x) => {
    const s = battleState(10);
    const knight = makeDummy(place(s, "knight", "player", 240, 320));
    const row = [0, 1, 2].map((i) => place(s, "skeleton", "enemy", x, 220 - i * 62));
    for (let i = 0; i < 400; i++) {
      knight.hp = knight.maxHp = 99999;
      for (const u of row) u.hp = u.maxHp = 9999;
      stepSimulation(s);
    }
    expect(at(knight)).toEqual({ x: 240, y: 320 });
    for (const u of row) expect([u.state, bodyDist(u, knight) < 84]).toEqual(["attacking", true]);
  });

  it("the same battle twice is the same battle", () => {
    const run = () => digest(runMatch(77, ["knight", "aegis_knight", "archer", "healer"], ["slime_knight", "holy_knight", "orc", "mage"]).state);
    expect(run()).toBe(run());
  });
});
