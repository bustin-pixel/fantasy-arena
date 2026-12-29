// Two foes side by side stand close enough for the weapon to land (engine/Reach).
import { describe, expect, it } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { makeRare } from "@/engine/kits/rares/moves";
import { bodyDist, along, sideways, strikeDist } from "@/engine/Reach";
import { dir, dist } from "@/utils/math";
import { battleState, makeDummy, place } from "./helpers";

/** How far apart the two are when the first blow lands. */
function blowFrom(id: string, foe: string, at: { x: number; y: number }): { x: number; y: number } {
  const s = battleState(5);
  const u = place(s, id, "player", at.x, at.y);
  const o = makeDummy(place(s, foe, "enemy", 240, 360));
  o.moveSpeed = 0;
  o.abilityCooldown = 1e9; // (no big move of his own)
  u.abilityCooldown = 1e9;
  for (let i = 0; i < 400 && u.attackCount === 0; i++) stepSimulation(s);
  expect(u.attackCount).toBeGreaterThan(0);
  return { x: Math.abs(u.pos.x - o.pos.x), y: Math.abs(u.pos.y - o.pos.y) };
}

describe("how near two foes stand", () => {
  for (const id of ["knight", "rogue", "berserker", "orc", "ogre", "slime_knight"]) {
    it(`${id}: strikes from close by at the side, and from where it always did above and below`, () => {
      const side = blowFrom(id, "skeleton", { x: 60, y: 360 });
      expect(side.x).toBeGreaterThan(40);
      expect(side.x).toBeLessThan(57);
      const below = blowFrom(id, "skeleton", { x: 240, y: 560 });
      expect(below.y).toBeGreaterThan(60);
      expect(below.y).toBeLessThan(81);
    });
  }

  it("a boar, a rare and a boss keep more room at their sides than a man, each as much as it is broad", () => {
    const s = battleState(1);
    const k = place(s, "knight", "player", 100, 300);
    const by = (id: string, rare = false) => {
      const u = place(s, id, "enemy", 300, 300);
      if (rare) u.rare = makeRare("normal", 1, 0);
      return sideways(k, u);
    };
    const order = [by("skeleton"), by("grizzly"), by("silencer", true), by("forge_golem"), by("rune_golem"), by("bloater"), by("dire_alpha")];
    expect(order).toEqual([...order].sort((x, y) => y - x));
    expect(new Set(order).size).toBe(order.length);
    expect(by("apex_beast", true)).toBeLessThan(by("slime", true));
  });

  for (const [id, body] of [["dire_alpha", 80], ["bloater", 67], ["rune_golem", 60], ["bandit_king", 56]] as const) {
    it(`${id}: whoever fights him at his side stands beside his body, not on it, and reaches him`, () => {
      const side = blowFrom("knight", id, { x: 30, y: 360 });
      expect(side.x).toBeGreaterThan(body);
      expect(side.x - body).toBeLessThan(45); // (as far as a weapon goes)
      const below = blowFrom("knight", id, { x: 240, y: 620 });
      expect(below.y).toBeLessThan(81);
    });
  }

  it("friends keep the room they had, and an arrow flies as far as it did", () => {
    const s = battleState(1);
    const [a, b, foe] = [place(s, "archer", "player", 100, 300), place(s, "knight", "player", 180, 340), place(s, "skeleton", "enemy", 200, 330)];
    expect(bodyDist(a, b)).toBeCloseTo(dist(a.pos, b.pos));
    expect(strikeDist(a, foe)).toBeCloseTo(dist(a.pos, foe.pos));
  });

  it("`along` is the way that makes so much of it", () => {
    const s = battleState(1);
    const [k, foe] = [place(s, "knight", "player", 100, 300), place(s, "skeleton", "enemy", 220, 390)];
    const v = dir(foe.pos, k.pos);
    const far = along(k, foe, v, 60);
    k.pos = { x: foe.pos.x + v.x * far, y: foe.pos.y + v.y * far };
    expect(bodyDist(k, foe)).toBeCloseTo(60);
  });

  it("the parts of one Slime Knight do not keep each other from the body", () => {
    const s = battleState(2);
    const home = { x: 240, y: 300 };
    const parts = [[200, 300], [262, 330], [258, 266]].map(([x, y]) => place(s, "slime_squire", "enemy", x, y));
    place(s, "knight", "player", 60, 660).moveSpeed = 0;
    for (const p of parts) p.homeAnchor = { ...home };
    for (let i = 0; i < 80 && !s.units.some((u) => u.defId === "slime_knight"); i++) stepSimulation(s);
    expect(s.units.some((u) => u.defId === "slime_knight" && u.state !== "dead")).toBe(true);
  });
});
