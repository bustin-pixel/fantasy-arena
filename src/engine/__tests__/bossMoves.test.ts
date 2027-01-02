// The big moves bosses announce (engine/BossMoves). What all of them have in common
// is tried on the Bloater: Belly Flop in every mode, Feast on Hard and Elite, Bursting
// Point on Elite. Then the Abomination: Hook and Drag, Fresh Parts, Comes Apart.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, marksOf, NOTICE } from "@/engine/BossMoves";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { WaveController } from "@/engine/WaveController";
import { DUNGEONS } from "@/data/dungeons";
import type { Unit } from "@/types";
import { dist } from "@/utils/math";
import { battleState, digest, makeDummy, place } from "./helpers";

const until = (s: SimState, done: () => boolean, most = 600) => {
  let n = 0;
  while (!done() && n < most) {
    stepSimulation(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
/** A Bloater who does not fall, nor walk: he gets to nobody but by leaping. */
const boss = (s: SimState, tier?: "hard" | "elite"): Unit => {
  const b = place(s, "bloater", "enemy", 240, 260);
  b.hp = b.maxHp = 5000;
  b.moveSpeed = 0;
  if (tier) b.bossTier = tier;
  return b;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;

describe("Belly Flop", () => {
  it("marks the floor first, leaps there, and hurts whoever is still in the mark", () => {
    const s = battleState(1);
    const b = boss(s);
    const stuck = makeDummy(place(s, "skeleton", "player", 240, 430)); // cannot walk
    const away = makeDummy(place(s, "skeleton", "player", 400, 640));
    until(s, doing(b, "belly_flop"));
    const mark = marksOf(s.units)[0];
    expect(mark).toMatchObject({ kind: "flop", team: "enemy", pos: { x: 240, y: 430 } });
    const from = b.pos.y;
    until(s, () => stuck.hp < stuck.maxHp);
    expect(b.bossMove!.t).toBe(mark.at);
    expect(from).toBeLessThan(300);
    expect(b.pos).toEqual(mark.pos); // on top of him, not pushed off
    expect(stuck.effects.some((e) => e.type === "stun")).toBe(true);
    expect(away.hp).toBe(away.maxHp);
    expect(marksOf(s.units)).toHaveLength(0);
    until(s, () => !b.bossMove);
  });

  it("the quick get out of it by themselves, the slow in the middle do not", () => {
    const caught = (id: string) => {
      const s = battleState(1);
      const b = boss(s);
      const u = place(s, id, "player", 240, 420);
      u.hp = u.maxHp = 100000;
      until(s, doing(b, "belly_flop"));
      const mark = marksOf(s.units)[0];
      let there = false;
      until(s, () => {
        there = inMark(mark, u.pos);
        return !b.bossMove || b.bossMove.t >= mark.at;
      });
      return there;
    };
    expect(caught("aegis_knight")).toBe(true);
    expect(caught("berserker")).toBe(false);
    expect(caught("archer")).toBe(false);
  });

  it("nobody stirs before they have had time to notice, and none walks in after that", () => {
    const s = battleState(3);
    const b = boss(s);
    const u = place(s, "warrior", "player", 240, 420);
    const late = place(s, "warrior", "player", 60, 640);
    u.hp = u.maxHp = late.hp = late.maxHp = 100000;
    until(s, doing(b, "belly_flop"));
    const mark = marksOf(s.units)[0];
    while (b.bossMove && b.bossMove.t < mark.at) {
      const out = !inMark(mark, late.pos);
      stepSimulation(s);
      if (b.bossMove && b.bossMove.t <= NOTICE.normal) expect(u.runTo).toBeUndefined();
      else if (out && b.bossMove && b.bossMove.t < mark.at) expect(inMark(mark, late.pos)).toBe(false);
    }
  });

  it("no stun stops it, neither as he crouches nor in the air", () => {
    const s = battleState(1);
    const b = boss(s);
    const u = makeDummy(place(s, "skeleton", "player", 240, 430));
    until(s, doing(b, "belly_flop"));
    for (let i = 0; i < 6; i++) stepSimulation(s);
    expect(b.castTicks).toBeGreaterThan(0);
    applyEffect(b, makeEffect("stun", { source: u.uid, durationSec: 1 }));
    stepSimulation(s);
    expect(b.bossMove?.id).toBe("belly_flop");
    expect(s.floatingTexts.some((t) => t.value === "Stopped!")).toBe(false);
    until(s, () => (b.bossMove?.t ?? 0) > b.bossMove?.stopBefore! + 2);
    applyEffect(b, makeEffect("stun", { source: u.uid, durationSec: 1 }));
    until(s, () => u.hp < u.maxHp, 30);
  });
});

describe("Feast", () => {
  const grabbed = (tier?: "hard" | "elite") => {
    const s = battleState(2);
    const b = boss(s, tier);
    b.hp = 2000;
    b.splitsSpawned = 3; // no fresh ones
    const u = makeDummy(place(s, "skeleton", "player", 240, 450));
    const small = makeDummy(place(s, "bloatling", "enemy", 200, 330));
    small.hp = small.maxHp = 200;
    return { s, b, u, small };
  };

  it("on Hard he eats one of his own and heals by what it had left", () => {
    const { s, b, small } = grabbed("hard");
    until(s, doing(b, "feast"));
    expect(small.heldBy).toBe(b.uid);
    small.hp = 120;
    until(s, () => !b.bossMove);
    expect(b.hp).toBe(2000 + 120);
    expect(small).toMatchObject({ state: "dead", eaten: true });
    until(s, doing(b, "belly_flop")); // never two meals running
  });

  it("the band goes for the one in his hand, and its death saves his dinner from him", () => {
    const { s, b, small } = grabbed("hard");
    const w = place(s, "warrior", "player", 240, 400);
    w.hp = w.maxHp = 100000;
    small.hp = 5;
    small.damage = 0;
    until(s, () => small.state === "dead");
    expect(small.eaten).toBeUndefined();
    until(s, () => !b.bossMove, 3);
    expect(b.hp).toBeLessThanOrEqual(2000);
  });

  it("never on Normal", () => {
    const { s, b } = grabbed();
    for (let i = 0; i < 900; i++) {
      stepSimulation(s);
      expect(b.bossMove?.id).not.toBe("feast");
    }
  });
});

describe("Bursting Point", () => {
  const felled = (tier?: "hard" | "elite") => {
    const s = battleState(4);
    const b = boss(s, tier);
    b.hp = 1;
    const near = makeDummy(place(s, "skeleton", "player", 300, 330));
    const far = makeDummy(place(s, "skeleton", "player", 240, 700));
    const w = place(s, "archer", "player", 240, 380);
    w.hp = w.maxHp = 100000;
    return { s, b, near, far, w };
  };

  it("on Elite the killing blow makes him swell, and three seconds later he bursts", () => {
    const { s, b, near, far, w } = felled("elite");
    until(s, doing(b, "bursting"));
    const mark = marksOf(s.units)[0];
    expect(mark.kind).toBe("burst");
    const n = until(s, () => b.state === "dead");
    expect(n).toBe(60);
    expect(near.hp).toBeLessThan(near.maxHp);
    expect(far.hp).toBe(far.maxHp);
    expect(inMark(mark, w.pos)).toBe(false); // the archer ran
    expect(w.hp).toBe(w.maxHp);
    until(s, () => s.phase === "victory", 5);
  });

  it("elsewhere he dies there and then", () => {
    for (const tier of [undefined, "hard"] as const) {
      const { s, b } = felled(tier);
      until(s, () => b.state === "dead" || !!b.bossMove);
      expect(b.state).toBe("dead");
    }
  });
});

describe("the Abomination", () => {
  const stitched = (s: SimState, tier?: "hard" | "elite"): Unit => {
    const b = place(s, "abomination", "enemy", 240, 200);
    b.hp = b.maxHp = 5000;
    b.moveSpeed = 0;
    b.bossPhase = 1; // the hook first
    if (tier) b.bossTier = tier;
    return b;
  };

  describe("Hook and Drag", () => {
    it("goes for the farthest, and drags whoever is still in the mark to him", () => {
      const s = battleState(1);
      const b = stitched(s);
      const near = makeDummy(place(s, "skeleton", "player", 100, 260));
      const far = makeDummy(place(s, "skeleton", "player", 300, 560));
      until(s, doing(b, "hook_and_drag"));
      const mark = marksOf(s.units)[0];
      expect(mark).toMatchObject({ kind: "hook", pos: { x: 300, y: 560 } });
      until(s, () => !!far.heldBy);
      expect(far.hp).toBeLessThan(far.maxHp);
      until(s, () => !b.bossMove);
      expect(far.heldBy).toBeUndefined();
      expect(Math.hypot(far.pos.x - b.pos.x, far.pos.y - b.pos.y)).toBeLessThan(66);
      expect(near.pos).toEqual({ x: 100, y: 260 });
      expect(far.effects.some((e) => e.type === "stun")).toBe(true);
    });

    it("comes back empty when the one it was meant for has got away", () => {
      const s = battleState(1);
      const b = stitched(s);
      const u = place(s, "archer", "player", 240, 600);
      u.hp = u.maxHp = 100000;
      until(s, doing(b, "hook_and_drag"));
      until(s, () => {
        expect(u.heldBy).toBeUndefined();
        return !b.bossMove;
      });
    });

    it("no stun stops it as it whirls, and nobody is held by a dead hand", () => {
      const s = battleState(1);
      const b = stitched(s);
      const u = makeDummy(place(s, "skeleton", "player", 240, 560));
      until(s, doing(b, "hook_and_drag"));
      applyEffect(b, makeEffect("stun", { source: u.uid, durationSec: 1 }));
      until(s, () => !!u.heldBy);
      b.state = "dead";
      stepSimulation(s);
      expect(u.heldBy).toBeUndefined();
    });
  });

  describe("Fresh Parts", () => {
    const fallen = (tier?: "hard" | "elite", y = 300) => {
      const s = battleState(5);
      const b = stitched(s, tier);
      b.hp = 2000;
      b.abilityCooldown = 100000;
      makeDummy(place(s, "skeleton", "player", 240, 700));
      const u = makeDummy(place(s, "warrior", "player", 240, y));
      u.hp = 1;
      applyEffect(u, makeEffect("poison", { source: b.uid, durationSec: 3, damagePerTick: 5, tickIntervalSec: 0.5 }));
      until(s, () => u.state === "dead");
      return { s, b, u };
    };

    it("on Hard he sews an arm on: healed, stronger for good, and it shows", () => {
      const { s, b } = fallen("hard");
      const blow = b.damage;
      until(s, doing(b, "fresh_parts"), 5);
      until(s, () => !b.bossMove);
      expect(b.hp).toBe(2000 + 600);
      expect(b.damage).toBe(Math.round(blow * 1.25));
      expect(b.bossStacks).toBe(1);
    });

    it("a stun while the threads pull changes nothing", () => {
      const { s, b, u } = fallen("hard");
      until(s, doing(b, "fresh_parts"), 5);
      applyEffect(b, makeEffect("stun", { source: u.uid, durationSec: 0.5 }));
      for (let i = 0; i < 120; i++) stepSimulation(s);
      expect(b).toMatchObject({ hp: 2600, bossStacks: 1 });
    });

    it("never on Normal, nor from too far away", () => {
      for (const { s, b } of [fallen(), fallen("elite", 420)]) {
        for (let i = 0; i < 60; i++) stepSimulation(s);
        expect(b.bossStacks).toBe(0);
        expect(b.bossMove).toBeUndefined();
      }
    });
  });

  describe("Comes Apart", () => {
    const felled = (tier: "hard" | "elite") => {
      const s = battleState(6);
      const b = stitched(s, tier);
      b.abilityCooldown = 100000;
      const w = place(s, "archer", "player", 240, 420);
      w.hp = w.maxHp = 100000;
      b.hp = 1;
      until(s, () => b.state === "dead" || !!b.bossMove);
      const pieces = () => s.units.filter((u) => u.limb && u.state !== "dead");
      return { s, b, w, pieces };
    };

    it("on Elite the blow that kills him leaves four pieces that crawl home, and each gives him life", () => {
      const { s, b, w, pieces } = felled("elite");
      expect(b.bossMove!.id).toBe("comes_apart");
      until(s, () => pieces().length === 4, 20);
      expect(pieces().map((u) => u.limb)).toEqual(["arm", "hook", "head", "leg"]);
      w.damage = 0;
      const gone = pieces()[0];
      gone.hp = 0;
      gone.state = "dead";
      until(s, doing(b, "gets_up"));
      expect(b.hp).toBe(1); // nothing hurts him, and he has nothing yet
      until(s, () => !b.bossMove);
      expect(b.hp).toBe(3 * 400);
      b.hp = 1;
      w.damage = 50;
      until(s, () => b.state === "dead"); // once only
    });

    it("the band goes for the pieces, and with all four dead so is he", () => {
      const { s, b, w, pieces } = felled("elite");
      until(s, () => pieces().length === 4, 20);
      until(s, () => pieces().some((u) => u.uid === w.targetUid), 40);
      w.damage = 100000;
      w.attackSpeed = 0.2;
      until(s, () => b.state === "dead");
      until(s, () => s.phase === "victory", 5);
      expect(s.units.filter((u) => u.eaten)).toHaveLength(0);
    });

    it("the burst throws a knight who stands there only half the way", () => {
      const s = battleState(6);
      const b = stitched(s, "elite");
      b.abilityCooldown = 100000;
      const [knight, berserker] = ([["knight", 240, 264], ["berserker", 300, 180]] as const).map(([id, x, y]) => makeDummy(place(s, id, "player", x, y)));
      berserker.damage = 22;
      b.hp = 1;
      until(s, doing(b, "comes_apart"));
      const was = { ...knight.pos };
      until(s, () => !!berserker.thrown, 12);
      until(s, () => !berserker.thrown, 13);
      expect(knight.thrown).toBeUndefined();
      const off = (p: { x: number; y: number }): number => Math.hypot(p.x - b.pos.x, p.y - b.pos.y);
      expect(off(knight.pos)).toBeCloseTo((off(was) + off(berserker.pos)) / 2, 0);
    });

    it("the burst throws everybody near him back, clear of the pieces and onto the floor", () => {
      const s = battleState(6);
      const b = stitched(s, "elite");
      b.abilityCooldown = 100000;
      const near = ([["warrior", 240, 264], ["orc", 178, 214], ["berserker", 300, 180], ["turret", 240, 140]] as const)
        .map(([id, x, y]) => makeDummy(place(s, id, "player", x, y)));
      near[2].damage = 22; // the blow that takes him apart
      const rat = makeDummy(place(s, "giant_rat", "enemy", 330, 260));
      const far = makeDummy(place(s, "knight", "player", 420, 600));
      const w = place(s, "archer", "player", 200, 440);
      w.hp = w.maxHp = 100000;
      b.hp = 1;
      until(s, doing(b, "comes_apart"));
      until(s, () => near.every((u) => u.thrown), 12);
      expect(far.thrown).toBeUndefined();
      until(s, () => !s.units.some((u) => u.thrown), 13);
      const pieces = s.units.filter((u) => u.limb);
      for (const u of [...near, rat]) {
        expect(dist(u.pos, b.pos)).toBeGreaterThan(190);
        expect(u.pos.x).toBeGreaterThanOrEqual(u.radius);
        expect(u.pos.x).toBeLessThanOrEqual(480 - u.radius);
        expect(u.pos.y).toBeGreaterThan(80); // (two who land together push each other a little)
        for (const p of pieces) expect(dist(u.pos, p.pos)).toBeGreaterThan(45);
      }
      expect(far.pos).toEqual({ x: 420, y: 600 });
    });

    it("on Hard he is simply dead", () => {
      expect(felled("hard").b.state).toBe("dead");
    });
  });
});

describe("the modes", () => {
  it("only a dungeon's boss is told which", () => {
    const { depths } = DUNGEONS;
    for (const tier of ["normal", "hard", "elite"] as const) {
      const s = battleState(1);
      const waves = new WaveController(7, depths, 5, "normal", true, true, tier);
      const seen = new Map<string, Unit>();
      for (let i = 0; i < 4000 && !seen.has("bloater"); i++) {
        waves.step(s);
        s.tick++;
        for (const u of s.units) {
          seen.set(u.defId, u);
          if (u.defId !== "bloater") u.state = "dead";
        }
      }
      expect(seen.get("bloater")!.bossTier).toBe(tier);
      for (const [id, u] of seen) if (id !== "bloater") expect(u.bossTier).toBeUndefined();
    }
  });

  it("the same fight twice is the same fight", () => {
    const run = (id: string) => {
      const s = battleState(11);
      const b = place(s, id, "enemy", 240, 200);
      b.bossTier = "elite";
      for (const [id, x] of [["knight", 180], ["orc", 300], ["archer", 160], ["fire_mage", 320]] as const) place(s, id, "player", x, 520);
      const seen: string[] = [];
      for (let i = 0; i < 2400 && s.phase === "battle"; i++) {
        stepSimulation(s);
        if (b.bossMove && !seen.includes(b.bossMove.id)) seen.push(b.bossMove.id);
      }
      return digest(s) + seen;
    };
    for (const id of ["bloater", "abomination"]) expect(run(id)).toBe(run(id));
  });
});
