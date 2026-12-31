// The promoted moves of the Rogue (kits/rogue), and what it wears.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { getEffect, hasEffect } from "@/engine/StatusEffectSystem";
import { MOST_PILES } from "@/engine/kits/rogue";
import { timersOf } from "@/components/battle/party";
import { bodyOf } from "@/assets/bodies";
import { lookOf, PROMOTIONS, RAISED_BODIES } from "@/data/promotions";
import { UNITS } from "@/data/units";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise } from "./helpers";

const run = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
const until = (s: SimState, yes: () => boolean, most = 900): boolean => {
  for (let n = 0; n < most && !yes(); n++) stepSimulation(s);
  return yes();
};
const foeAt = (s: SimState, x: number, y: number, hp = 5000, id = "skeleton"): Unit => {
  const foe = makeDummy(place(s, id, "enemy", x, y));
  foe.hp = foe.maxHp = hp;
  return foe;
};
function scene(id: string, to: Quality | null, foes: readonly [number, number][], who = "skeleton") {
  const s = battleState(1);
  const unit = place(s, id, "player", 240, 500);
  if (to) raise(unit, to);
  return { s, unit, them: foes.map(([x, y]) => foeAt(s, x, y, 5000, who)) };
}

describe("Rogue", () => {
  it("Deep Poison: every stab puts more in the wound, up to five times", () => {
    const { s, unit, them } = scene("rogue", "epic", [[240, 430]]);
    const deep: number[] = [];
    const hurts: number[] = [];
    run(s, secToTicks(12), () => {
      const p = getEffect(them[0], "poison");
      if (p && p.piles !== deep[deep.length - 1]) (deep.push(p.piles!), hurts.push(p.damagePerTick!));
    });
    expect(deep).toEqual([1, 2, 3, 4, MOST_PILES]);
    expect(hurts).toEqual([3, 5, 7, 9, 11]);
    expect(unit.attackCount).toBeGreaterThan(5);
    const plain = scene("rogue", "rare", [[240, 430]]);
    run(plain.s, secToTicks(6));
    expect(getEffect(plain.them[0], "poison")!.damagePerTick).toBe(3);
  });
  it("Toxic Cloud: the flask flies, and whoever stands in the cloud is poisoned", () => {
    const { s, unit, them } = scene("rogue", "legendary", [[240, 430], [280, 330], [300, 350]]);
    expect(until(s, () => !!unit.raised!.flask)).toBe(true);
    expect(unit.raised!.patch).toBeUndefined();
    expect(until(s, () => unit.raised!.patch?.kind === "toxic_cloud", 20)).toBe(true);
    run(s, secToTicks(2));
    expect(them.slice(1).every((e) => hasEffect(e, "poison"))).toBe(true);
  });
});

describe("what comes with it", () => {
  it("wears its look, and has the flask on a timer", () => {
    expect([lookOf("rogue", "rare"), lookOf("rogue", "epic"), lookOf("rogue", "legendary")]).toEqual(["rogue", "rogue_epic", "rogue_legendary"]);
    expect(["rogue_epic", "rogue_legendary"].every((b) => RAISED_BODIES.has(b))).toBe(true);
    const { unit } = scene("rogue", "legendary", []);
    expect(bodyOf(unit)).toBe("rogue_legendary");
    expect(timersOf("rogue", "epic")).toEqual([]);
    expect(timersOf("rogue", "legendary").map((x) => x.name)).toEqual(["Toxic Cloud"]);
  });
  it("runs the same way twice, and gets to the end of a fight", () => {
    const fight = () => {
      const s = battleState(11);
      raise(place(s, "rogue", "player", 240, 520), "legendary");
      place(s, "warrior", "player", 200, 470);
      for (const [x, y] of [[180, 200], [240, 180], [300, 200]] as const) place(s, "orc", "enemy", x, y);
      run(s, secToTicks(40));
      return digest(s);
    };
    expect(fight()).toBe(fight());
  });
  it("everybody who starts green can go all the way up", () => {
    for (const d of Object.values(UNITS)) if (d.rarity === "uncommon" && PROMOTIONS[d.id]) expect(Object.keys(PROMOTIONS[d.id]!), d.id).toEqual(["rare", "epic", "legendary"]);
    expect(Object.keys(PROMOTIONS)).toHaveLength(19);
  });
});
