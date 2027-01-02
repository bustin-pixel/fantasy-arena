// Promotions (data/promotions): what a unit gains above the quality it started with, and
// who keeps it where. Here the Knight's: Intercept (Epic) and Oathkeeper (Legendary); what
// Rare brings to everybody: rareMoves.test.ts.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { MatchController } from "@/engine/MatchController";
import { applyEffect, hasEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { bodyOf } from "@/assets/bodies";
import { mixedTurn } from "@/engine/MixedSwings";
import { PROMOTIONS, arenaQualities, lookOf, mirrorQualities, movesOf } from "@/data/promotions";
import { ABILITIES } from "@/data/abilities";
import { UNITS } from "@/data/units";
import type { Quality } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number) => {
  for (let i = 0; i < n; i++) stepSimulation(s);
};
/** The Knight down the field, somebody of his up it, and an enemy at that one's throat. */
function scene(to: Quality | null, whom: string, by = "skeleton") {
  const s = battleState(1);
  const knight = place(s, "knight", "player", 200, 620);
  if (to) raise(knight, to);
  const ally = makeDummy(place(s, whom, "player", 240, 330));
  const foe = makeDummy(place(s, by, "enemy", 240, 270));
  foe.targetUid = ally.uid;
  ally.abilityCooldown = 1e9; // (the Archer would leap away)
  return { s, knight, ally, foe };
}

describe("the table", () => {
  it("knows its units and moves; each step keeps those before it", () => {
    for (const [id, steps] of Object.entries(PROMOTIONS)) {
      expect(UNITS[id]).toBeDefined();
      for (const s of Object.values(steps)) expect(ABILITIES[s.move].id).toBe(s.move);
    }
    expect([movesOf("knight", null), movesOf("knight", "epic"), movesOf("knight", "legendary")]).toEqual([[], ["steadfast", "intercept"], ["steadfast", "intercept", "oathkeeper"]]);
    expect([lookOf("knight", null), lookOf("knight", "epic"), lookOf("knight", "legendary"), lookOf("rogue", "rare")]).toEqual(["knight", "knight_epic", "knight_legendary", "rogue"]);
  });

  it("in the arena only the first of the band keeps it", () => {
    expect(arenaQualities(["knight", "ogre"], { knight: "epic" })).toEqual({ knight: "epic" });
    expect(arenaQualities(["ogre", "knight"], { knight: "epic" })).toEqual({});
  });

  it("…and the first of the other side comes at yours, or as near to it as there is one", () => {
    expect(mirrorQualities(["knight", "ogre"], ["rogue", "orc"], { knight: "legendary", ogre: "epic" })).toEqual({ rogue: "legendary" });
    // (Everybody has all three steps by now; a new unit might not.)
    const rogue = PROMOTIONS.rogue as Record<string, unknown>;
    const { epic, legendary } = rogue;
    delete rogue.epic;
    delete rogue.legendary;
    expect(mirrorQualities(["knight"], ["rogue", "orc"], { knight: "legendary" })).toEqual({ rogue: "rare" });
    Object.assign(rogue, { epic, legendary });
    expect(mirrorQualities(["ogre"], ["knight"], { ogre: "epic" })).toEqual({ knight: "epic" });
    expect(mirrorQualities(["knight"], ["hunter", "archer"], { knight: "epic" })).toEqual({});
    expect(mirrorQualities(["ogre", "knight"], ["knight"], { knight: "epic" })).toEqual({});
  });
});

describe("Intercept", () => {
  it("runs to whoever has got to an archer, slams it, and has it on himself", () => {
    const { s, knight, ally, foe } = scene("epic", "archer");
    const hp = foe.hp;
    stepSimulation(s);
    expect([knight.chargeTargetUid, knight.raised!.waits.epic]).toEqual([foe.uid, secToTicks(ABILITIES.intercept.cooldown)]);
    expect(ally.hp).toBe(ally.maxHp);
    let ran = 0;
    while (knight.chargeTicks > 0 && ran++ < 40) stepSimulation(s);
    expect(ran).toBeLessThan(secToTicks(1.5));
    expect(hp - foe.hp).toBe(20);
    expect([foe.targetUid, foe.tauntedByUid]).toEqual([knight.uid, knight.uid]);
    expect(foe.effects.find((e) => e.type === "taunt")!.ticksLeft).toBeGreaterThan(secToTicks(3.8));
    expect(hasEffect(foe, "stun")).toBe(true);
    // The slam was a blow with his shield, and the next comes after his usual wait.
    expect(mixedTurn(knight)!.landed).toBe(1);
    expect(knight.attackCooldown).toBe(secToTicks(UNITS.knight.attackSpeed));
    expect(knight.attackCount).toBe(0);
    steps(s, secToTicks(UNITS.knight.attackSpeed) + 1);
    expect(knight.attackCount).toBe(1);
    expect(mixedTurn(knight)).toBeNull();
  });

  it.each([
    ["as he started", null, "archer", "skeleton"],
    ["at Rare", "rare", "archer", "skeleton"],
    ["for a fighter in good health", "epic", "ogre", "skeleton"],
    ["for a pet", "epic", "turret", "skeleton"],
    ["for one who is shot at", "epic", "archer", "skeleton_archer"],
  ] as const)("stays where he is %s", (_, to, whom, by) => {
    const { s, knight } = scene(to, whom, by);
    for (let i = 0; i < 40; i++) {
      stepSimulation(s);
      expect(knight.chargeTicks).toBe(0);
    }
  });

  it("runs for a fighter too once he has less than 70% left, and to the one worst off", () => {
    const { s, knight, ally } = scene("epic", "archer");
    const hurt = makeDummy(place(s, "ogre", "player", 100, 330));
    const his = makeDummy(place(s, "skeleton", "enemy", 100, 270));
    his.targetUid = hurt.uid;
    hurt.hp = hurt.maxHp * 0.6;
    ally.hp = ally.maxHp * 0.8;
    stepSimulation(s);
    expect(knight.chargeTargetUid).toBe(his.uid);
  });

  it("not in the first seconds, silenced, held by the feet, or into a floor about to be hit", () => {
    const early = scene("epic", "archer");
    early.s.castGraceTicks = 20;
    steps(early.s, 19);
    expect(early.knight.chargeTicks).toBe(0);
    steps(early.s, 3);
    expect(early.knight.chargeTicks).toBeGreaterThan(0);
    for (const ail of ["silence", "snare"] as const) {
      const { s, knight, foe } = scene("epic", "archer");
      applyEffect(knight, makeEffect(ail, { source: foe.uid, durationSec: 1 }));
      steps(s, 15);
      expect(knight.chargeTicks).toBe(0);
      steps(s, 10);
      expect(knight.chargeTicks).toBeGreaterThan(0);
    }
  });

  it("a boss has to fight him, but is not dazed", () => {
    const { s, knight, foe } = scene("epic", "archer", "bloater");
    foe.abilityCooldown = 1e9;
    let guard = 0;
    while (foe.tauntedByUid !== knight.uid && guard++ < 60) stepSimulation(s);
    expect(foe.targetUid).toBe(knight.uid);
    expect(hasEffect(foe, "stun")).toBe(false);
  });
});

describe("Oathkeeper", () => {
  const deadly = (to: Quality, whom = "archer") => {
    const all = scene(to, whom);
    all.ally.maxHp = 100;
    all.ally.hp = 10;
    all.foe.damage = 500;
    all.knight.moveSpeed = 0; // he has to do nothing for it
    all.knight.raised!.waits.epic = 1e9;
    all.knight.abilityCooldown = 1e9; // nor has he the shield of his roar
    return all;
  };

  it("one who would die does not; he takes a third of his health for it, and has the killer on him", () => {
    const { s, knight, ally, foe } = deadly("legendary");
    const hp = knight.hp;
    let guard = 0;
    while (!knight.raised!.spent.legendary && guard++ < 60) stepSimulation(s);
    expect([ally.state !== "dead", ally.hp]).toEqual([true, 1]);
    expect(hp - knight.hp).toBe(Math.floor(knight.maxHp / 3));
    expect([foe.targetUid, foe.tauntedByUid]).toEqual([knight.uid, knight.uid]);
    expect(s.vfx.some((v) => v.kind === "oath" && v.uid === ally.uid)).toBe(true);
    // Three seconds in which nothing can kill it; and then it is mortal again.
    foe.effects = [];
    foe.tauntedByUid = null;
    foe.targetUid = ally.uid;
    steps(s, secToTicks(2.8));
    expect(ally.hp).toBe(1);
    steps(s, secToTicks(4));
    expect(ally.state).toBe("dead");
  });

  it("stunned as well, from his shield first, and it never kills him", () => {
    const { s, knight, ally } = deadly("legendary");
    applyEffect(knight, makeEffect("stun", { source: "x", durationSec: 60 }));
    knight.shieldHp = knight.shieldHpMax = 30;
    knight.hp = 12;
    let guard = 0;
    while (!knight.raised!.spent.legendary && guard++ < 60) stepSimulation(s);
    expect([ally.hp, knight.hp, knight.shieldHp, knight.state !== "dead"]).toEqual([1, 1, 0, true]);
  });

  it("a burn too, and a blow smaller than the third costs him no more than it was", () => {
    const { s, knight, ally, foe } = deadly("legendary");
    foe.damage = 0;
    ally.hp = 3;
    const hp = knight.hp;
    applyEffect(ally, makeEffect("burn", { source: foe.uid, durationSec: 4, damagePerTick: 6, tickIntervalSec: 0.5 }));
    let guard = 0;
    while (!knight.raised!.spent.legendary && guard++ < 60) stepSimulation(s);
    expect(ally.hp).toBe(1);
    expect(hp - knight.hp).toBe(6);
  });

  it.each([["an Epic Knight", "epic", "archer"], ["for a pet", "legendary", "wolf"], ["for a Slime Knight, who comes back by himself", "legendary", "slime_knight"]] as const)("not %s", (_, to, whom) => {
    const { s, knight, ally } = deadly(to, whom);
    let guard = 0;
    while (ally.state !== "dead" && guard++ < 80) stepSimulation(s);
    expect([ally.state, knight.raised!.spent.legendary]).toEqual(["dead", undefined]);
  });

  it("not for himself, and not once he is dead", () => {
    const { s, knight, ally, foe } = deadly("legendary");
    foe.targetUid = knight.uid;
    [foe.pos.x, foe.pos.y] = [200, 560];
    foe.damage = 5000;
    ally.hp = ally.maxHp;
    let guard = 0;
    while (knight.state !== "dead" && guard++ < 80) stepSimulation(s);
    expect([knight.state, knight.raised!.spent.legendary]).toEqual(["dead", undefined]);
  });
});

describe("in a match", () => {
  const all = { knight: "legendary", ogre: "epic" } as const;
  const his = (mc: MatchController) => mc.state.units.filter((u) => u.defId === "knight").map((u) => [u.team, u.raised?.to ?? null, bodyOf(u)]);

  it("in a dungeon everybody keeps it, in the arena the first, and the other side's first has as much", () => {
    const deep = new MatchController(5, ["archer", "knight"], [], { mode: "depths", unitQuality: all });
    for (const id of ["archer", "knight"]) deep.deploy("player", id, { x: 200, y: 600 });
    expect(his(deep)).toEqual([["player", "legendary", "knight_legendary"]]);
    for (const [deck, to] of [[["knight", "archer", "healer", "mage"], "legendary"], [["archer", "knight", "healer", "mage"], null]] as const) {
      const mc = runMatch(5, [...deck], ["rogue", "knight", "priest", "orc"], { unitQuality: all });
      expect(mc.state.units.filter((u) => u.team === "enemy" && u.raised).map((u) => [u.defId, u.raised!.to])).toEqual(to ? [["rogue", "legendary"]] : []);
      expect(his(mc).sort()).toEqual([["enemy", null, "knight"], ["player", to, to ? "knight_legendary" : "knight"]]);
      expect(mc.getReplay().unitQuality).toEqual(to ? { knight: to } : undefined);
    }
  });

  it("the same twice over; and with nobody promoted a fight is what it always was", () => {
    const deck = ["knight", "archer", "healer", "mage"];
    for (const seed of [3, 11, 29]) {
      const play = (q?: Record<string, Quality>) => digest(runMatch(seed, deck, ["rogue", "assassin", "orc", "berserker"], { unitQuality: q }).state);
      expect(play({ knight: "legendary" })).toBe(play({ knight: "legendary" }));
      expect(play({ archer: "rare" })).toBe(play());
    }
  });

  it("every Endless wave gives him the oath back", () => {
    const mc = new MatchController(5, ["knight"], [], { mode: "endless", unitQuality: all });
    const knight = mc.deploy("player", "knight", { x: 240, y: 600 })!;
    knight.raised!.spent.legendary = true;
    const guard = { n: 0 };
    while (knight.raised!.spent.legendary && guard.n++ < 600) mc.tick();
    expect(knight.raised!.spent).toEqual({});
  });
});
