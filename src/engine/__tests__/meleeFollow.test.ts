import { describe, expect, it } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { battleState, digest, makeDummy, place } from "./helpers";

/** Every stretch of one state a unit goes through: how long, and was a blow in it. */
function stretches(me: string, foe: string, ticks = 500) {
  const s = battleState(3);
  const a = place(s, me, "player", 240, 500);
  const b = place(s, foe, "enemy", 240, 330);
  a.hp = a.maxHp = b.hp = b.maxHp = 100000;
  const runs: { state: string; n: number; blow: boolean }[] = [];
  let cd = 0;
  let blows = 0;
  for (let i = 0; i < ticks; i++) {
    stepSimulation(s);
    const blow = a.attackCooldown > cd;
    cd = a.attackCooldown;
    if (blow) blows++;
    const last = runs[runs.length - 1];
    if (last?.state === a.state) {
      last.n++;
      last.blow ||= blow;
    } else runs.push({ state: a.state, n: 1, blow });
  }
  return { runs, blows, end: digest(s) };
}

describe("a melee unit after a target that backs away", () => {
  for (const [me, foe] of [["knight", "archer"], ["berserker", "fire_mage"], ["orc", "ranger"], ["ogre", "healer"], ["rogue", "archer"]]) {
    it(`${me} behind ${foe}: walks or stands, no stop-and-go`, () => {
      const { runs, blows } = stretches(me, foe);
      expect(blows).toBeGreaterThan(2);
      // Before: 17 to 154 of these in the same 25 seconds.
      const short = runs.slice(0, -1).filter((r) => r.n < 3 && !r.blow);
      expect(short.length).toBeLessThanOrEqual(3);
    });
  }

  it("is the same twice", () => {
    expect(stretches("rogue", "archer").end).toBe(stretches("rogue", "archer").end);
  });

  it("stands still in front of one that stands still, and strikes on time", () => {
    const s = battleState(1);
    const a = place(s, "warrior", "player", 240, 400);
    const b = makeDummy(place(s, "ogre", "enemy", 240, 325));
    b.hp = b.maxHp = 100000;
    const at: number[] = [];
    let cd = 0;
    for (let i = 0; i < 200; i++) {
      stepSimulation(s);
      expect(a.state).not.toBe("moving");
      if (a.attackCooldown > cd) at.push(i);
      cd = a.attackCooldown;
    }
    expect(at.length).toBeGreaterThan(4);
    // Blow after blow without a tick lost; only its own ability comes between.
    const late = at.slice(1).filter((t, i) => t - at[i] !== a.swingEvery);
    expect(late.length).toBeLessThanOrEqual(2);
  });
});
