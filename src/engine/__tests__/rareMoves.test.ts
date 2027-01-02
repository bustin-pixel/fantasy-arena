// What Rare brings (data/promotions). Eight moves are new and are tried here one by one; the
// eleven others are what those units could do from the start until everybody started
// Uncommon (each has a spec of its own): here, that they cannot before.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, hasEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { bodyOf } from "@/assets/bodies";
import { ABILITIES } from "@/data/abilities";
import { PROMOTIONS } from "@/data/promotions";
import { UNITS, VISAGE_IDS } from "@/data/units";
import { CALLED_LIFE } from "@/engine/Called";
import type { Deeds, Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
/** Two who cannot hurt each other, side by side. */
function pair(id: string, to: Quality | null, foeAt = 60, by = "skeleton") {
  const s = battleState(1);
  const unit = place(s, id, "player", 240, 500);
  if (to) raise(unit, to);
  const foe = makeDummy(place(s, by, "enemy", 240, 500 - foeAt));
  return { s, unit, foe };
}
const BOTH = [["Uncommon", null], ["Rare", "rare"]] as const;

describe("Steadfast (the Knight)", () => {
  it.each(BOTH)("%s: a blow while the Roar holds, and one after it", (_, to) => {
    const { s, unit, foe } = pair("knight", to);
    steps(s, 2);
    unit.abilityCooldown = 1e9;
    const hit = () => {
      unit.shieldHp = 0;
      unit.hp = unit.maxHp = 1000;
      foe.damage = 40;
      foe.attackCooldown = 0;
      let guard = 0;
      while (unit.hp === unit.maxHp && guard++ < 40) stepSimulation(s);
      foe.damage = 0;
      return unit.maxHp - unit.hp;
    };
    expect(hit()).toBe(to ? 30 : 40);
    steps(s, secToTicks(2.6));
    expect(hit()).toBe(40);
  });
});

describe("Shared Mend (the Cleric)", () => {
  it.each(BOTH)("%s: who is mended by one Mend", (_, to) => {
    const { s, unit } = pair("healer", to, 200);
    const [low, next, well] = [200, 280, 320].map((x) => makeDummy(place(s, "ogre", "player", x, 520)));
    for (const u of [low, next, well]) u.hp = u.maxHp = 200;
    low.hp = 60;
    next.hp = 100;
    steps(s, secToTicks(4), () => (unit.damage = 0));
    const n = Math.round((low.hp - 60) / 32);
    expect(n).toBeGreaterThan(0);
    expect([low.hp, next.hp, well.hp]).toEqual([60 + 32 * n, 100 + (to ? 16 * n : 0), 200]);
  });

  it("for one alone it is one Mend and no more", () => {
    const { s, unit } = pair("healer", "rare", 200);
    unit.hp = 40;
    let most = 0;
    let was = unit.hp;
    steps(s, 60, () => {
      most = Math.max(most, unit.hp - was);
      was = unit.hp;
    });
    expect(most).toBe(32);
  });
});

describe("Pinning Arrow (the Archer)", () => {
  it.each(BOTH)("%s: the fourth arrow, and only that", (_, to) => {
    const { s, unit, foe } = pair("archer", to, 160);
    unit.abilityCooldown = 1e9;
    const loaded: number[] = [];
    const seen = new Set<string>();
    steps(s, 200, () => {
      for (const p of s.projectiles) if (!seen.has(p.id) && seen.add(p.id) && p.rider) loaded.push(seen.size);
      if (hasEffect(foe, "slow")) expect(foe.effects.find((e) => e.type === "slow")).toMatchObject({ pin: true, magnitude: 0.4 });
    });
    expect(seen.size).toBeGreaterThan(8);
    expect(loaded).toEqual(to ? loaded.map((_, i) => 4 * (i + 1)) : []);
    // An arrow is no frost: nothing counts it as a foe frozen.
    expect(s.deeds.archer?.freezes).toBeUndefined();
  });
});

describe("Visage of a Ranger (the Mage)", () => {
  const ghosts = (s: SimState) => s.units.filter((u) => VISAGE_IDS.has(u.defId) && u.state !== "dead");
  it("is beside him from the start, and back twelve seconds after it has fallen", () => {
    const { s, unit } = pair("mage", "rare", 220);
    steps(s, 2);
    const [ghost, ...more] = ghosts(s);
    expect(more).toEqual([]);
    expect(ghost).toMatchObject({ team: "player", spawnedBy: unit.uid, level: unit.level });
    expect(Math.hypot(ghost.pos.x - unit.pos.x, ghost.pos.y - unit.pos.y)).toBeLessThan(70);
    expect([ghost.maxHp, ghost.damage]).toEqual([Math.round(UNITS.visage_ranger.hp * CALLED_LIFE), UNITS.visage_ranger.damage]);
    expect(UNITS.visage_ranger.hp * 2).toBeLessThanOrEqual(UNITS.ranger.hp + 1);
    expect(bodyOf(ghost)).toBe("ranger");
    steps(s, 40);
    ghost.state = "dead";
    ghost.hp = 0;
    let n = 0;
    while (!ghosts(s).length && n++ < 400) stepSimulation(s);
    expect(Math.abs(n - secToTicks(ABILITIES.visage_ranger.cooldown))).toBeLessThanOrEqual(2);
  });

  it("nobody has one at Uncommon, and none comes while he cannot call it", () => {
    const green = pair("mage", null, 220);
    steps(green.s, 60);
    expect(ghosts(green.s)).toEqual([]);
    const held = pair("mage", "rare", 220);
    applyEffect(held.unit, makeEffect("stun", { source: "x", durationSec: 2 }));
    steps(held.s, 30);
    expect(ghosts(held.s)).toEqual([]);
    steps(held.s, 15);
    expect(ghosts(held.s).length).toBe(1);
  });

  it("shoots like an Uncommon Ranger, and takes nobody's place", () => {
    const { s, foe } = pair("mage", "rare", 200);
    for (const x of [160, 320]) makeDummy(place(s, "skeleton", "enemy", x, 300));
    let arrows = 0;
    const seen = new Set<string>();
    steps(s, 160, () => {
      const ghost = ghosts(s)[0];
      for (const p of s.projectiles) if (ghost && p.sourceUid === ghost.uid && !seen.has(p.id) && seen.add(p.id)) arrows++;
      foe.hp = foe.maxHp;
    });
    expect(arrows).toBeGreaterThan(6);
    const imps = (ghost: boolean) => {
      const t = battleState(4);
      const m = place(t, "mage", "player", 200, 600);
      if (ghost) raise(m, "rare");
      place(t, "warlock", "player", 300, 600);
      makeDummy(place(t, "skeleton", "enemy", 240, 260));
      let most = 0;
      steps(t, 900, () => (most = Math.max(most, t.units.filter((u) => u.defId === "void_imp" && u.state !== "dead").length)));
      return most;
    };
    expect(imps(true)).toBe(imps(false));
  });
});

describe("No Arrow Wasted (the Ranger)", () => {
  /** The arrows of his first volley: whom each was meant for, and what it does. */
  const volley = (to: Quality | null, foes: number) => {
    const { s, unit } = pair("ranger", to, 120);
    for (const x of [175, 305, 370].slice(0, foes - 1)) makeDummy(place(s, "skeleton", "enemy", x, 400));
    let guard = 0;
    while (unit.attackCount < 2 && guard++ < 200) stepSimulation(s);
    const all = s.projectiles.filter((p) => p.sourceUid === unit.uid);
    return { hits: all.map((p) => p.damage).sort((a, b) => b - a), foes: new Set(all.map((p) => p.targetUid)).size, own: unit.damage };
  };
  it("sends the spare ones after the same foe, for half", () => {
    const one = volley("rare", 1);
    expect([one.foes, one.hits]).toEqual([1, [one.own, Math.round(one.own / 2), Math.round(one.own / 2)]]);
    const two = volley("rare", 2);
    expect([two.foes, two.hits]).toEqual([2, [two.own, two.own, Math.round(two.own / 2)]]);
    for (const to of [null, "rare"] as const) expect(volley(to, 4)).toEqual({ hits: [one.own, one.own, one.own], foes: 3, own: one.own });
    expect(volley(null, 1).hits).toEqual([one.own]);
  });
});

describe("Fighting Spirit (the Warrior)", () => {
  it.each(BOTH)("%s: what a spin through three gives back", (_, to) => {
    const { s, unit } = pair("warrior", to, 60);
    for (const x of [190, 290]) makeDummy(place(s, "skeleton", "enemy", x, 480));
    unit.hp = unit.maxHp / 2;
    const from = unit.hp;
    let guard = 0;
    while (!s.deeds.warrior?.cleaves && guard++ < 300) stepSimulation(s);
    expect(guard).toBeLessThan(300);
    expect((unit.hp - from) % 12).toBe(0);
    expect(unit.hp > from).toBe(!!to);
  });
});

describe("Soul Link (the Warlock)", () => {
  const struck = (to: Quality | null, imps: number) => {
    const { s, unit, foe } = pair("warlock", to, 60);
    unit.abilityCooldown = 1e9;
    unit.moveSpeed = 0;
    unit.hp = unit.maxHp = 1000;
    const all = Array.from({ length: imps }, (_, i) => {
      const imp = place(s, "void_imp", "player", 200 + i * 80, 560);
      imp.spawnedBy = unit.uid;
      imp.hp = imp.maxHp = 100 + i;
      imp.moveSpeed = 0;
      return imp;
    });
    foe.damage = 41;
    foe.targetUid = unit.uid;
    let guard = 0;
    while (unit.hp === 1000 && guard++ < 60) stepSimulation(s);
    return { lost: 1000 - unit.hp, imps: all.map((x) => x.maxHp - x.hp), seen: s.vfx.some((v) => v.kind === "link") };
  };
  it("half of a blow goes to the imp that has most left", () => {
    expect(struck("rare", 2)).toEqual({ lost: 21, imps: [0, 20], seen: true });
    expect(struck("rare", 0)).toEqual({ lost: 41, imps: [], seen: false });
    expect(struck(null, 2)).toEqual({ lost: 41, imps: [0, 0], seen: false });
  });
});

describe("Quick Hands (the Rogue)", () => {
  it.each(BOTH)("%s: how often it stabs somebody who is poisoned", (_, to) => {
    const { s, unit } = pair("rogue", to, 60);
    steps(s, 40);
    const from = unit.attackCount;
    steps(s, 400);
    const every = 400 / (unit.attackCount - from) / secToTicks(UNITS.rogue.attackSpeed);
    expect(every).toBeGreaterThan(to ? 0.68 : 0.93);
    expect(every).toBeLessThan(to ? 0.86 : 1.1);
  });
});

describe("what used to be there from the start", () => {
  /** What happens to a unit alone among foes, over `sec` seconds. */
  interface Life { seen: Set<string>; unit: Unit; deeds: Deeds; friend: Unit }
  const life = (id: string, to: Quality | null, sec: number, arrange?: (u: Unit, s: SimState) => void): Life => {
    const { s, unit, foe } = pair(id, to, 60);
    makeDummy(place(s, "skeleton", "enemy", 290, 480));
    const friend = makeDummy(place(s, "archer", "player", 200, 560));
    friend.hp = friend.maxHp / 2;
    arrange?.(unit, s);
    const seen = new Set<string>();
    steps(s, secToTicks(sec), () => {
      for (const u of [foe, friend]) for (const e of u.effects) seen.add(e.type);
      for (const e of unit.effects) seen.add(`own ${e.type}`);
      if (unit.blinkCooldown > 0) seen.add("blinked");
    });
    return { seen, unit, deeds: s.deeds[id] ?? {}, friend };
  };
  it.each([
    ["ogre", (u: Unit) => { u.hp = 40; }, (r: Life) => r.unit.secondWindUsed],
    ["orc", (u: Unit) => { u.hp = 40; }, (r: Life) => (r.deeds.stolen ?? 0) > 0],
    ["fire_mage", (u: Unit) => { u.moveSpeed = 0; }, (r: Life) => (r.deeds.burns ?? 0) > 0],
    ["ice_mage", (u: Unit) => { u.moveSpeed = 0; }, (r: Life) => (r.deeds.freezes ?? 0) > 0],
    ["electric_mage", (u: Unit) => { u.moveSpeed = 0; }, (r: Life) => (r.deeds.shocks ?? 0) > 0],
    ["arcane_mage", () => {}, (r: Life) => r.seen.has("blinked")],
    ["berserker", () => {}, (r: Life) => (r.deeds.cleaves ?? 0) > 0],
    ["priest", () => {}, (r: Life) => r.seen.has("regen")],
  ] as const)("%s: not before Rare", (id, arrange, has) => {
    const third = (u: Unit, s: SimState) => {
      arrange(u);
      if (id === "berserker") makeDummy(place(s, "skeleton", "enemy", 190, 480));
    };
    expect([has(life(id, null, 12, third)), has(life(id, "rare", 12, third))]).toEqual([false, true]);
  });

  it.each([["assassin", "rare"], ["berserker", "epic"]] as const)("%s: dies of the first deadly blow before %s", (id, to) => {
    const falls = (q: Quality | null) => {
      const { s, unit, foe } = pair(id, q);
      unit.effects = [];
      unit.hp = 1;
      foe.damage = 500;
      let least = 1;
      for (let i = 0; i < 400 && least && !unit.vanishUsed && !unit.lastStandUsed; i++) {
        stepSimulation(s);
        if (unit.state === "dead") least = 0;
      }
      return !least;
    };
    expect([falls(null), falls(to)]).toEqual([true, false]);
  });

  it("the Trickster does not hide a second time, and the Holy Knight's shields do not add up", () => {
    const hides = (q: Quality | null) => {
      const { s, unit, foe } = pair("trickster", q, 60);
      steps(s, 30);
      foe.state = "dead";
      foe.hp = 0;
      makeDummy(place(s, "skeleton", "enemy", 240, 40)); // (a long way off)
      steps(s, secToTicks(1.7));
      return hasEffect(unit, "stealth");
    };
    expect([hides(null), hides("rare")]).toEqual([false, true]);
    const shield = (q: Quality | null) => {
      const { friend } = life("holy_knight", q, 12);
      return friend.shieldHp;
    };
    expect([shield(null), shield("rare")]).toEqual([40, 80]);
  });
});

describe("all of them", () => {
  const ids = Object.keys(PROMOTIONS);
  it("the same twice over, in both warbands", () => {
    const all = Object.fromEntries(ids.map((id) => [id, "rare" as const]));
    for (let i = 0; i + 4 <= ids.length; i += 4) {
      const play = () => digest(runMatch(40 + i, ids.slice(i, i + 4), ids.slice(i).concat(ids).slice(4, 8), { unitQuality: all }).state);
      expect(play()).toBe(play());
    }
  });
});
