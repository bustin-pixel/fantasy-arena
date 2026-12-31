// The Cleric's promoted moves (kits/cleric): Mercy (Epic) and Miracle (Legendary). Shared
// Mend, his Rare one, is in rareMoves.test.ts.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { lookOf, mirrorQualities, stepOpen, PROMOTIONS } from "@/data/promotions";
import { tipOf } from "@/assets/shotTips";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
/** The Cleric at the bottom, three of his (200 health each) far up the field, and a foe
 *  that hurts nobody. His own Mend is out of the way. */
function scene(to: Quality | null, left: readonly number[] = [200, 200, 200]) {
  const s = battleState(1);
  const unit = place(s, "healer", "player", 240, 640);
  if (to) raise(unit, to);
  unit.moveSpeed = 0;
  unit.damage = 0;
  unit.hp = unit.maxHp = 200;
  unit.abilityCooldown = 1e9;
  const band = left.map((hp, i) => {
    const u = makeDummy(place(s, i ? "archer" : "knight", "player", 120 + i * 120, 200));
    u.maxHp = 200;
    u.hp = hp;
    u.abilityCooldown = 1e9;
    return u;
  });
  const foe = makeDummy(place(s, "skeleton", "enemy", 240, 460));
  foe.hp = foe.maxHp = 1e6;
  return { s, unit, band, foe };
}
const GRACE = secToTicks(4);
const past = (s: SimState) => steps(s, GRACE);
const healths = (band: readonly Unit[]) => band.map((u) => u.hp);

describe("Mercy (Epic)", () => {
  it("a friend under 30% is healed for 64 at once, however far off; then it takes 15 s", () => {
    const { s, unit, band } = scene("epic");
    past(s);
    band[1].hp = 59;
    steps(s, 1);
    expect(healths(band)).toEqual([200, 123, 200]);
    expect(unit.raised!.waits.epic).toBe(secToTicks(15));
    band[2].hp = 10;
    steps(s, secToTicks(15) - 1);
    expect(band[2].hp).toBe(10);
    steps(s, 2);
    expect(band[2].hp).toBe(74);
  });

  it("not before he has it, nor for one with 30% left; and to the one worst off", () => {
    for (const [to, hp] of [["rare", 10], ["epic", 60]] as const) {
      const { s, band } = scene(to);
      past(s);
      band[0].hp = hp;
      steps(s, 20);
      expect(band[0].hp, to).toBe(hp);
    }
    const { s, band } = scene("epic");
    past(s);
    [band[0].hp, band[1].hp, band[2].hp] = [50, 20, 30];
    steps(s, 1);
    expect(healths(band)).toEqual([50, 84, 30]);
  });

  it("in the middle of a Mend too, and the Mend goes on; not silenced, not stunned", () => {
    const { s, unit, band } = scene("epic");
    past(s);
    unit.castTicks = unit.castTicksMax = 30;
    steps(s, 5);
    band[0].hp = 20;
    steps(s, 1);
    expect(band[0].hp).toBe(84);
    expect(unit.castTicks).toBe(24);
    for (const how of ["silence", "stun"] as const) {
      const t = scene("epic");
      past(t.s);
      applyEffect(t.unit, makeEffect(how, { source: t.foe.uid, durationSec: 1 }));
      t.band[0].hp = 20;
      steps(t.s, 10);
      expect(t.band[0].hp, how).toBe(20);
      steps(t.s, 15);
      expect(t.band[0].hp, how).toBe(84);
    }
  });

  it("what somebody has called up is not a friend in this", () => {
    const { s } = scene("epic");
    const wolf = makeDummy(place(s, "wolf", "player", 300, 300));
    past(s);
    wolf.maxHp = 100;
    wolf.hp = 5;
    steps(s, 10);
    expect(wolf.hp).toBe(5);
  });
});

describe("Miracle (Legendary)", () => {
  it("with the warband down to half its health: a second's cast, and all of them are whole; once", () => {
    const { s, unit, band } = scene("legendary");
    past(s);
    unit.raised!.waits.epic = 1e9; // (Mercy is not what is tried here)
    unit.hp = 170;
    [band[0].hp, band[1].hp, band[2].hp] = [70, 80, 81]; // 401 of 800
    steps(s, 10);
    expect(unit.castTicks).toBe(0);
    band[2].hp = 80;
    steps(s, 1);
    expect([unit.castTicks, unit.raised!.casts, unit.state]).toEqual([20, "miracle", "casting"]);
    steps(s, 19);
    expect(healths(band)).toEqual([70, 80, 80]);
    steps(s, 1);
    expect([unit.hp, ...healths(band)]).toEqual([200, 200, 200, 200]);
    expect(unit.raised!.spent.legendary).toBe(true);
    for (const u of band) u.hp = 65;
    steps(s, 60);
    expect(healths(band)).toEqual([65, 65, 65]);
  });

  it("stunned out of it, he has not spent it and begins again", () => {
    const { s, unit, band, foe } = scene("legendary", [61, 61, 61]);
    for (let i = 0; i < GRACE + 20 && unit.raised!.casts !== "miracle"; i++) stepSimulation(s);
    steps(s, 8);
    applyEffect(unit, makeEffect("stun", { source: foe.uid, durationSec: 0.5 }));
    steps(s, 5);
    expect([unit.castTicks, unit.raised!.spent.legendary]).toEqual([0, undefined]);
    steps(s, 30);
    expect(healths(band)).toEqual([200, 200, 200]);
  });

  it("neither of the two under the black moon, where nothing heals", () => {
    const { s, unit, band, foe } = scene("legendary", [40, 40, 40]);
    foe.rare = { moon: 1 } as unknown as Unit["rare"];
    past(s);
    steps(s, 40);
    expect(healths(band)).toEqual([40, 40, 40]);
    expect([unit.raised!.waits.epic ?? 0, unit.raised!.spent.legendary]).toEqual([0, undefined]);
  });
});

describe("in a match", () => {
  const deck = ["healer", "knight", "archer", "ranger"];
  it("the same twice over, and he does both of them in some fight or other", () => {
    let [mercies, miracles] = [0, 0];
    for (const seed of [3, 11, 29]) {
      const play = () => runMatch(seed, deck, ["rogue", "ogre", "orc", "warrior"], { unitQuality: { healer: "legendary" } }).state;
      const one = play();
      expect(digest(play())).toBe(digest(one));
      const his = one.units.find((u) => u.defId === "healer" && u.team === "player");
      if (his?.raised?.waits.epic !== undefined) mercies++;
      if (his?.raised?.spent.legendary) miracles++;
    }
    expect([mercies > 0, miracles > 0]).toEqual([true, true]);
  });

  it("he can go up to them, a Bishop from then on, and a rival comes with them too", () => {
    expect([stepOpen("healer", "rare"), stepOpen("healer", "epic"), stepOpen("healer", "legendary")]).toEqual([true, true, true]);
    expect([lookOf("healer", "rare"), lookOf("healer", "epic"), lookOf("healer", "legendary")]).toEqual(["healer", "healer_epic", "healer_legendary"]);
    expect(mirrorQualities(["knight"], ["healer"], { knight: "legendary" })).toEqual({ healer: "legendary" });
  });
  it("nobody goes up to a move whose look is still to be drawn, and no rival comes with it", () => {
    // (Everybody's is drawn since 2026-12-31; so one is held back here for a moment.)
    const step = PROMOTIONS.rogue!.epic as { soon?: boolean };
    const last = PROMOTIONS.rogue!.legendary as { soon?: boolean };
    step.soon = last.soon = true;
    expect([stepOpen("rogue", "rare"), stepOpen("rogue", "epic")]).toEqual([true, false]);
    expect(mirrorQualities(["knight"], ["rogue"], { knight: "legendary" })).toEqual({ rogue: "rare" });
    delete step.soon;
    delete last.soon;
    expect(mirrorQualities(["knight"], ["rogue"], { knight: "legendary" })).toEqual({ rogue: "legendary" });
  });
  it("the shots of a Bishop leave the same staff and the same hand", () => {
    for (const body of ["healer_epic", "healer_legendary"]) for (let d = 0; d < 8; d++) for (const which of [0, 1]) expect(tipOf(body, d, which), `${body}, view ${d}`).toEqual(tipOf("healer", d, which));
  });
});
