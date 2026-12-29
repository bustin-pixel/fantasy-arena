// MixedSwings — the Cleric's second attack turns up at random (presentation only).
import { describe, expect, it } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { mixedTurn } from "@/engine/MixedSwings";
import type { Unit } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

/** Which attack each of his first `n` is. */
function shown(u: Unit, n: number): number[] {
  const out: number[] = [];
  for (u.attackCount = 1; u.attackCount <= n; u.attackCount++) out.push(mixedTurn(u)!.landed);
  return out;
}

describe("the Cleric's two attacks", () => {
  it("come at random: about one in three is the second, never two running, and not on a beat", () => {
    for (const [x, y] of [[240, 600], [120, 560], [300, 640]]) {
      const all = shown(place(battleState(1), "healer", "player", x, y), 600);
      const at = all.flatMap((k, i) => (k ? [i] : []));
      expect(at.length).toBeGreaterThan(150);
      expect(at.length).toBeLessThan(250);
      const gaps = at.slice(1).map((n, i) => n - at[i]);
      expect(Math.min(...gaps)).toBe(2);
      for (const g of [2, 3, 4]) expect(gaps.filter((n) => n === g).length, `${g} apart`).toBeGreaterThan(gaps.length * 0.08);
      expect(Math.max(...gaps)).toBeLessThan(12);
    }
  });

  it("the arm that goes up is the one that lets go, in a fight as well", () => {
    const s = battleState(1);
    const c = place(s, "healer", "player", 240, 600);
    makeDummy(place(s, "ogre", "enemy", 240, 480)).hp = 1e6;
    let blows = 0;
    for (let i = 0; i < 1500; i++) {
      const [was, next] = [c.attackCount, mixedTurn(c)!.next];
      stepSimulation(s);
      if (c.attackCount === was) expect(mixedTurn(c)!.next).toBe(next);
      else {
        blows++;
        expect(mixedTurn(c)!.landed).toBe(next);
      }
    }
    expect(blows).toBeGreaterThan(20);
  });

  it("is another order from another place, and the same one in a replay", () => {
    const from = (x: number) => shown(place(battleState(1), "healer", "player", x, 600), 40).join("");
    expect(from(240)).toBe(from(240));
    expect(from(240)).not.toBe(from(200));
  });

  it("nobody else rolls for it", () => {
    for (const id of ["priest", "ranger", "rogue"]) expect(mixedTurn(place(battleState(1), id, "player", 240, 600))).toBeNull();
  });
});
