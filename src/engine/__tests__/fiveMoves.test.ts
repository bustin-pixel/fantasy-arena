// The promoted moves of the Fire Mage, the Ice Mage, the Arcane Mage, the Assassin and the Priest (their kits), and what they wear.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, getEffect, hasEffect, isStealthed, makeEffect } from "@/engine/StatusEffectSystem";
import { targetable } from "@/engine/TargetingSystem";
import { ASHES } from "@/engine/kits/fireMage";
import { MOST_MISSILES } from "@/engine/kits/arcaneMage";
import { timersOf } from "@/components/battle/party";
import { tipOf } from "@/assets/shotTips";
import { lookOf, mirrorQualities, stepOpen } from "@/data/promotions";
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
const lost = (u: Unit) => u.maxHp - u.hp;

describe("Fire Mage", () => {
  it("Blast: the Fireball hurts whoever stands beside its target half as much, and nobody farther off", () => {
    for (const to of ["rare", "epic"] as const) {
      const { s, unit, them } = scene("fire_mage", to, [[240, 380], [290, 370], [60, 200]]);
      unit.damage = 0;
      unit.targetUid = them[0].uid;
      expect(until(s, () => lost(them[0]) >= 25)).toBe(true);
      expect(lost(them[2])).toBe(0);
      if (to === "epic") expect(lost(them[1])).toBeGreaterThan(5);
      else expect(lost(them[1])).toBe(0);
    }
  });
  it("Out of the Ashes: once a fight it burns down, nobody can touch it, and it stands up with half its health", () => {
    const { s, unit, them } = scene("fire_mage", "legendary", [[240, 440], [200, 450]]);
    unit.moveSpeed = 0;
    them[0].damage = 9999;
    expect(until(s, () => unit.raised!.ashes !== undefined)).toBe(true);
    expect(unit.state).not.toBe("dead");
    expect(targetable(unit)).toBe(false);
    them[0].damage = 0;
    const before = lost(them[1]);
    run(s, ASHES.burst + 1);
    expect(unit.hp).toBeGreaterThan(unit.maxHp * 0.45);
    expect(lost(them[1])).toBeGreaterThan(before);
    expect(hasEffect(them[1], "burn")).toBe(true);
    run(s, ASHES.over);
    expect(unit.raised!.ashes).toBeUndefined();
    expect(targetable(unit)).toBe(true);
    them[0].damage = 9999;
    expect(until(s, () => unit.state === "dead")).toBe(true);
  });
});

describe("Ice Mage", () => {
  it("Ice Shield: it soaks, and whoever strikes the mage is slowed", () => {
    const { s, unit, them } = scene("ice_mage", "epic", [[240, 440]]);
    unit.moveSpeed = 0;
    unit.damage = 0;
    unit.abilityCooldown = 1e9;
    them[0].damage = 4;
    expect(until(s, () => !!unit.raised!.ice)).toBe(true);
    expect(unit.shieldHp).toBeGreaterThan(40);
    const hp = unit.hp;
    expect(until(s, () => hasEffect(them[0], "slow"), 100)).toBe(true);
    expect(unit.hp).toBe(hp);
    unit.shieldHp = 0;
    run(s, 2);
    expect(unit.raised!.ice).toBeUndefined();
  });
  it("Blizzard: hurts and slows whoever is in it, and freezes them at the end; a boss keeps its feet", () => {
    const { s, unit, them } = scene("ice_mage", "legendary", [[240, 330], [300, 350]]);
    const boss = foeAt(s, 200, 320, 9000, "bloater");
    boss.abilityCooldown = 1e9;
    unit.moveSpeed = 0;
    unit.abilityCooldown = 1e9;
    unit.damage = 0;
    expect(until(s, () => unit.raised!.patch?.kind === "blizzard")).toBe(true);
    run(s, secToTicks(2));
    for (const e of them) {
      expect(lost(e)).toBeGreaterThan(10);
      expect(hasEffect(e, "slow")).toBe(true);
      expect(hasEffect(e, "stun")).toBe(false);
    }
    expect(until(s, () => !unit.raised!.patch, 200)).toBe(true);
    for (const e of them) expect(hasEffect(e, "stun")).toBe(true);
    expect(hasEffect(boss, "stun")).toBe(false);
  });
});

describe("Arcane Mage", () => {
  it("Rising Power: every Barrage has one missile more, up to seven", () => {
    const { s, unit } = scene("arcane_mage", "epic", [[240, 380]]);
    unit.moveSpeed = 0;
    const most: number[] = [];
    let was = 0;
    run(s, secToTicks(90), () => {
      if (unit.barrageShots > was) most.push(unit.barrageShots);
      was = unit.barrageShots;
    });
    expect(most.slice(0, 6)).toEqual([3, 4, 5, 6, MOST_MISSILES, MOST_MISSILES]);
  });
  it("Time Warp: the whole warband strikes a third faster while it lasts", () => {
    const blows = (warp: boolean) => {
      const { s, unit, them } = scene("arcane_mage", "legendary", [[240, 380]]);
      const friend = place(s, "archer", "player", 200, 500);
      friend.moveSpeed = unit.moveSpeed = 0;
      friend.abilityCooldown = unit.abilityCooldown = 1e9;
      if (!warp) unit.raised!.waits.legendary = 1e9;
      them[0].hp = them[0].maxHp = 1e6;
      until(s, () => hasEffect(friend, "time_warp") || (!warp && s.tick > 100));
      const from = friend.attackCount;
      run(s, secToTicks(7));
      return friend.attackCount - from;
    };
    const [fast, slow] = [blows(true), blows(false)];
    expect(fast / slow).toBeGreaterThan(1.2);
    expect(fast / slow).toBeLessThan(1.5);
  });
});

describe("Assassin", () => {
  it("Back to the Dark: a kill hides it, and the next strike is an Ambush", () => {
    const { s, unit, them } = scene("assassin", "epic", [[240, 430], [240, 300]]);
    them[0].hp = 5;
    expect(until(s, () => them[0].state === "dead")).toBe(true);
    expect(isStealthed(unit)).toBe(true);
    expect(unit.ambushReady).toBe(true);
    expect(until(s, () => hasEffect(them[1], "stun"))).toBe(true);
  });
  it("Back to the Dark: two who fall in the same moment hide it once, not twice", () => {
    const { s, unit, them } = scene("assassin", "epic", [[240, 200], [280, 200]]);
    unit.ambushReady = false;
    unit.effects = [];
    for (const f of them) {
      f.hp = 1;
      applyEffect(f, makeEffect("burn", { source: unit.uid, durationSec: 5, damagePerTick: 50, tickIntervalSec: 0.5 }));
    }
    const said = new Set<string>();
    expect(
      until(s, () => {
        for (const w of s.floatingTexts) if (w.value === "Back to the Dark!") said.add(w.id);
        return them.every((f) => f.state === "dead");
      }),
    ).toBe(true);
    expect(isStealthed(unit)).toBe(true);
    expect(said.size).toBe(1);
  });
  it("Death Blow: a foe under a fifth of its health dies at once; a boss takes a triple blow", () => {
    const { s, unit, them } = scene("assassin", "legendary", [[240, 430]]);
    unit.damage = 5;
    expect(until(s, () => unit.attackCount > 0)).toBe(true);
    them[0].hp = them[0].maxHp * 0.19;
    expect(until(s, () => them[0].state === "dead", secToTicks(2))).toBe(true);
    expect(unit.raised!.waits.legendary).toBeGreaterThan(secToTicks(1));
    const two = scene("assassin", "legendary", [[240, 430]], "bloater");
    const boss = two.them[0];
    boss.abilityCooldown = 1e9;
    two.unit.damage = 5;
    boss.hp = 700;
    until(two.s, () => two.s.vfx.some((v) => v.look === "death_blow"), secToTicks(6));
    expect(two.s.vfx.some((v) => v.look === "death_blow")).toBe(true);
    expect(boss.state).not.toBe("dead");
    expect(boss.hp).toBeGreaterThan(500);
  });
});

describe("Priest", () => {
  it("Prayer Shield: on the one most foes go for, before anybody is hurt", () => {
    const { s } = scene("priest", "epic", []);
    const front = place(s, "warrior", "player", 240, 430);
    foeAt(s, 220, 360);
    foeAt(s, 262, 360);
    expect(until(s, () => front.shieldHp > 0, 200)).toBe(true);
    expect(front.shieldHp).toBe(30);
    expect(front.hp).toBe(front.maxHp);
  });
  it("Great Hymn: five seconds of it, and everybody heals every second", () => {
    const { s, unit } = scene("priest", "legendary", [[240, 380]]);
    const [a, b] = [place(s, "warrior", "player", 200, 440), place(s, "archer", "player", 280, 520)];
    for (const u of [a, b, unit]) (u.maxHp = 1000), (u.hp = 300), (u.moveSpeed = 0);
    unit.abilityCooldown = unit.renewCooldown = 1e9;
    expect(until(s, () => !!unit.raised!.hymn)).toBe(true);
    const at = unit.attackCount;
    unit.abilityCooldown = unit.renewCooldown = 1e9;
    run(s, secToTicks(5) - 1);
    expect(unit.attackCount).toBe(at);
    run(s, 2);
    expect(unit.raised!.hymn).toBe(0);
    for (const u of [a, b, unit]) expect(u.hp).toBeGreaterThanOrEqual(300 + 4 * 12);
  });
});

const FIVE = ["fire_mage", "ice_mage", "arcane_mage", "assassin", "priest"];
describe("all five", () => {
  it("run the same way twice, and get to the end of a fight", () => {
    for (const id of FIVE) {
      const fight = () => {
        const s = battleState(11);
        raise(place(s, id, "player", 240, 520), "legendary");
        place(s, "warrior", "player", 200, 470);
        for (const [x, y] of [[180, 200], [240, 180], [300, 200]] as const) place(s, "orc", "enemy", x, y);
        run(s, secToTicks(40));
        return digest(s);
      };
      expect(fight(), id).toBe(fight());
    }
  });
  it("can go up all the way, each to a body of its own, and a rival comes in it too", () => {
    for (const id of FIVE) {
      expect([stepOpen(id, "rare"), stepOpen(id, "epic"), stepOpen(id, "legendary")], id).toEqual([true, true, true]);
      expect([lookOf(id, "rare"), lookOf(id, "epic"), lookOf(id, "legendary")]).toEqual([id, `${id}_epic`, `${id}_legendary`]);
      expect(mirrorQualities(["knight"], [id], { knight: "legendary" })).toEqual({ [id]: "legendary" });
    }
  });
  it("let go of their shots where the old staff did", () => {
    for (const id of FIVE.filter((x) => x !== "assassin")) for (const q of ["epic", "legendary"]) for (let d = 0; d < 8; d++) for (const which of [0, 1]) {
      expect(tipOf(id, d, which), id).not.toBeNull();
      expect(tipOf(`${id}_${q}`, d, which), `${id} ${q}, view ${d}`).toEqual(tipOf(id, d, which));
    }
  });
  it("have timers in the box at the side for what takes time to come back, or comes once", () => {
    const names = (id: string) => timersOf(id, "legendary").map((t) => t.name);
    expect(names("fire_mage")).toEqual(["Fireball", "Out of the Ashes"]);
    expect(names("ice_mage")).toEqual(["Frost Blast", "Ice Shield", "Blizzard"]);
    expect(names("arcane_mage")).toEqual(["Arcane Barrage", "Blink", "Time Warp"]);
    expect(names("assassin")).toEqual(["Vanish", "Death Blow"]);
    expect(names("priest")).toEqual(["Flash Heal", "Renew", "Prayer Shield", "Great Hymn"]);
  });
});
