// MysticShots — which of its two attacks the Mystic Archer shows (presentation only): the
// second belongs to the shot that sets an enemy off.
import { describe, expect, it } from "vitest";
import { MatchController } from "@/engine/MatchController";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { mysticTurn, observeMystic } from "@/engine/MysticShots";
import type { BattleSnapshot, Unit } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

const see = (s: SimState) => observeMystic(s as unknown as BattleSnapshot);

describe("the Mystic Archer's second attack", () => {
  it("is every third one for as long as it stays on one enemy", () => {
    const s = battleState(1);
    const m = place(s, "mystic_archer", "player", 240, 600);
    makeDummy(place(s, "ogre", "enemy", 240, 420)).hp = 1e6;
    const shown: number[] = [];
    for (let i = 0; i < 900 && shown.length < 12; i++) {
      see(s);
      const was = m.attackCount;
      stepSimulation(s);
      see(s);
      if (m.attackCount > was) shown.push(mysticTurn(m)!.landed);
    }
    expect(shown).toEqual([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]);
  });

  it("does not change its mind once the arm is on its way up", () => {
    const s = battleState(1);
    const m = place(s, "mystic_archer", "player", 240, 600);
    const ogre = makeDummy(place(s, "ogre", "enemy", 240, 420));
    m.targetUid = ogre.uid;
    ogre.lightStacks = ogre.darkStacks = 2;
    see(s);
    expect(mysticTurn(m, true)).toMatchObject({ landed: 0, next: 1 });
    ogre.lightStacks = ogre.darkStacks = 0;
    see(s);
    expect(mysticTurn(m)!.next).toBe(1);
    m.attackCount++;
    see(s);
    expect(mysticTurn(m)).toMatchObject({ landed: 1, next: 0 });
    expect(mysticTurn(ogre)).toBeNull();
  });

  it("in real fights hardly a burst goes without it", () => {
    let [shown, missed] = [0, 0];
    for (let seed = 1; seed <= 12; seed++) {
      const mc = new MatchController(seed, ["knight", "mystic_archer", "healer", "warrior"], ["orc", "skeleton", "archer", "ogre"]);
      const drawn = new Map<string, boolean[]>();
      for (let i = 0; i < 3000 && !["victory", "defeat", "draw"].includes(mc.phase); i++) {
        const was = new Map(mc.state.units.map((u) => [u.uid, { form: u.mysticForm, shots: u.attackCount }]));
        mc.tick();
        see(mc.state);
        for (const u of mc.state.units as Unit[]) {
          const b = was.get(u.uid);
          if (u.defId !== "mystic_archer" || !b) continue;
          const mine = drawn.get(u.uid) ?? [];
          drawn.set(u.uid, mine);
          if (u.attackCount > b.shots) mine.push(mysticTurn(u)!.landed === 1);
          const flying = mc.state.projectiles.filter((p) => p.sourceUid === u.uid).length;
          while (mine.length > flying) {
            const big = mine.shift()!;
            if (u.mysticForm !== b.form && mine.length === flying) big ? shown++ : missed++;
          }
          mysticTurn(u, u.animState === "attacking" && u.attackCooldown <= 7);
        }
      }
    }
    expect(shown).toBeGreaterThan(10);
    expect(missed / (shown + missed)).toBeLessThan(0.1);
  });
});
