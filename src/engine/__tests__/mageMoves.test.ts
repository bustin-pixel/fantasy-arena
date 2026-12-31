// The Mage's ghosts (kits/mage): the Ranger's (Rare) is in rareMoves.test.ts; here the
// Knight's (Epic) and the Cleric's (Legendary), and all three together.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, hasEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { bodyOf } from "@/assets/bodies";
import { tipOf } from "@/assets/shotTips";
import { petsOf, timersOf } from "@/components/battle/party";
import { lookOf, mirrorQualities, stepOpen } from "@/data/promotions";
import { UNITS, VISAGE_IDS, VISAGE_OF } from "@/data/units";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
const ghosts = (s: SimState): Unit[] => s.units.filter((u) => VISAGE_IDS.has(u.defId) && u.state !== "dead");
const ids = (s: SimState): string[] => ghosts(s).map((u) => u.defId);
function scene(to: Quality | null, by = "skeleton") {
  const s = battleState(1);
  const unit = place(s, "mage", "player", 200, 560);
  if (to) raise(unit, to);
  unit.abilityCooldown = 1e9;
  const foe = makeDummy(place(s, by, "enemy", 240, 330));
  foe.hp = foe.maxHp = 1e6;
  return { s, unit, foe };
}

describe("the Mage's ghosts", () => {
  it("one more with every step, one after the other, at the start of the fight", () => {
    for (const [to, all] of [["rare", ["visage_ranger"]], ["epic", ["visage_ranger", "visage_knight"]], ["legendary", ["visage_ranger", "visage_knight", "visage_cleric"]]] as const) {
      const { s, unit } = scene(to);
      const seen: string[][] = [];
      steps(s, 30, () => ids(s).length !== (seen[seen.length - 1]?.length ?? 0) && seen.push(ids(s)));
      expect(seen).toEqual(all.map((_, i) => all.slice(0, i + 1)));
      for (const g of ghosts(s)) expect(g).toMatchObject({ team: "player", spawnedBy: unit.uid, level: unit.level });
    }
  });

  it("the Ranger's has half, the others a third of what the one it is a ghost of has, and his body", () => {
    for (const [id, of] of Object.entries(VISAGE_OF)) {
      const part = id === "visage_ranger" ? 2 : 3;
      expect(Math.abs(UNITS[id].hp - UNITS[of].hp / part), id).toBeLessThan(1);
      expect(Math.abs(UNITS[id].damage - UNITS[of].damage / part), id).toBeLessThanOrEqual(0.5);
      expect(bodyOf({ defId: id } as Unit)).toBe(of);
    }
  });

  it("each comes back a while (20 s) after it has fallen, the others stay", () => {
    const { s } = scene("legendary");
    steps(s, 40);
    const knight = ghosts(s).find((u) => u.defId === "visage_knight")!;
    const others = ghosts(s).filter((u) => u !== knight).map((u) => u.uid);
    knight.state = "dead";
    knight.hp = 0;
    let n = 0;
    while (!ids(s).includes("visage_knight") && n++ < 500) stepSimulation(s);
    expect(Math.abs(n - secToTicks(20))).toBeLessThanOrEqual(2);
    expect(ghosts(s).filter((u) => u.defId !== "visage_knight").map((u) => u.uid)).toEqual(others);
  });

  it("none comes while he cannot call it, and they take nobody's place", () => {
    const { s, unit } = scene("legendary");
    applyEffect(unit, makeEffect("silence", { source: "x", durationSec: 3 }));
    steps(s, 50);
    expect(ids(s)).toEqual([]);
    steps(s, 40);
    expect(ids(s).length).toBe(3);
    const imps = (to: Quality | null) => {
      const t = battleState(4);
      const m = place(t, "mage", "player", 200, 600);
      if (to) raise(m, to);
      place(t, "warlock", "player", 300, 600);
      makeDummy(place(t, "skeleton", "enemy", 240, 260));
      let most = 0;
      steps(t, 400, () => (most = Math.max(most, t.units.filter((u) => u.defId === "void_imp" && u.state !== "dead").length)));
      return most;
    };
    expect(imps("legendary")).toBe(imps(null));
  });
});

describe("Visage of a Knight (Epic)", () => {
  it("its roar turns foes on it, a boss as well, and gives it a third of a Knight's shield", () => {
    for (const by of ["ogre", "bloater"]) {
      const { s, foe } = scene("epic", by);
      let shield = 0;
      let turned = false;
      steps(s, secToTicks(8), () => {
        const knight = ghosts(s).find((u) => u.defId === "visage_knight");
        shield = Math.max(shield, knight?.shieldHp ?? 0);
        if (hasEffect(foe, "taunt") && foe.targetUid === knight?.uid) turned = true;
      });
      expect(turned, by).toBe(true);
      expect(shield, by).toBe(Math.round((45 + 10) / 3));
    }
  });
});

describe("Visage of a Cleric (Legendary)", () => {
  it("mends whoever is hurt worst, by a third of a Mend", () => {
    const { s, unit } = scene("legendary");
    unit.maxHp = 400;
    unit.hp = 100;
    let most = 0;
    let was = unit.hp;
    steps(s, secToTicks(10), () => {
      most = Math.max(most, unit.hp - was);
      was = unit.hp;
    });
    expect(most).toBe(11);
    expect(unit.hp).toBeGreaterThanOrEqual(100 + 11);
  });
});

describe("the Mage's party box, and a match", () => {
  it("counts for each ghost, and shows more than one", () => {
    expect(timersOf("mage", "legendary").map((t) => t.name)).toEqual(["Polymorph", "Visage of a Ranger", "Visage of a Knight", "Visage of a Cleric"]);
    expect([null, "rare", "epic", "legendary"].map((q) => petsOf("mage", q as Quality | null))).toEqual([null, "one", "some", "some"]);
  });
  it("he can go up to them, a Stargazer from then on, and a rival comes with them too", () => {
    expect([stepOpen("mage", "rare"), stepOpen("mage", "epic"), stepOpen("mage", "legendary")]).toEqual([true, true, true]);
    expect([lookOf("mage", "rare"), lookOf("mage", "epic"), lookOf("mage", "legendary")]).toEqual(["mage", "mage_epic", "mage_legendary"]);
    expect(mirrorQualities(["knight"], ["mage"], { knight: "legendary" })).toEqual({ mage: "legendary" });
  });
  it("the shots of a Stargazer leave the same staff", () => {
    for (const body of ["mage_epic", "mage_legendary"]) for (let d = 0; d < 8; d++) for (const which of [0, 1]) expect(tipOf(body, d, which), `${body}, view ${d}`).toEqual(tipOf("mage", d, which));
  });
  it("comes out the same twice over", () => {
    const deck = ["mage", "knight", "healer", "archer"];
    for (const seed of [6, 14]) {
      const play = () => runMatch(seed, deck, ["orc", "ogre", "ranger", "rogue"], { unitQuality: { mage: "legendary" } }).state;
      const one = play();
      expect(digest(play())).toBe(digest(one));
      expect(new Set(one.units.filter((u) => VISAGE_IDS.has(u.defId)).map((u) => u.defId)).size).toBe(3);
    }
  });
});
