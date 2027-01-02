// The Archer's promoted moves (kits/archer): Steady Aim (Epic) and the Falcon (Legendary).
// Pinning Arrow, his Rare one, is in rareMoves.test.ts.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { lookOf as shotOf } from "@/engine/ShotFx";
import { timersOf } from "@/components/battle/party";
import { lookOf, mirrorQualities, stepOpen } from "@/data/promotions";
import { tipOf } from "@/assets/shotTips";
import type { Projectile, Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
/** He stands where he is, and `foes` of 1000 health each hurt nobody. */
function scene(to: Quality | null, foes: readonly [string, number, number][] = [["skeleton", 240, 380]]) {
  const s = battleState(1);
  const unit = place(s, "archer", "player", 240, 500);
  if (to) raise(unit, to);
  unit.moveSpeed = 0;
  unit.abilityCooldown = 1e9;
  const them = foes.map(([id, x, y]) => {
    const foe = makeDummy(place(s, id, "enemy", x, y));
    foe.hp = foe.maxHp = 1000;
    return foe;
  });
  return { s, unit, them };
}
/** What he shoots in `n` ticks, each arrow once. */
function arrows(s: SimState, n: number, each?: (p: Projectile) => void): Projectile[] {
  const seen = new Map<string, Projectile>();
  steps(s, n, () => {
    for (const p of s.projectiles) if (!seen.has(p.id)) seen.set(p.id, { ...p }) && each?.(p);
  });
  return [...seen.values()];
}

describe("Steady Aim (Epic)", () => {
  it("every arrow into the same foe is a tenth harder, up to half again", () => {
    const { s, unit } = scene("epic");
    const shot = arrows(s, 160);
    expect(shot.length).toBeGreaterThan(7);
    expect(shot.slice(0, 8).map((p) => p.damage / unit.damage).map((x) => +x.toFixed(3))).toEqual([1, 1.1, 1.2, 1.3, 1.4, 1.5, 1.5, 1.5]);
  });

  it("starts from nothing on another foe, and nobody has it at Rare", () => {
    const { s, unit, them } = scene("epic", [["skeleton", 240, 380], ["skeleton", 300, 380]]);
    arrows(s, 90);
    const first = them.find((f) => f.uid === unit.targetUid)!;
    expect(unit.raised!.aim!.n).toBeGreaterThan(2);
    first.hp = 0;
    first.state = "dead";
    const [next] = arrows(s, 40).filter((p) => p.targetUid !== first.uid);
    expect(next.damage).toBe(unit.damage);
    const rare = scene("rare");
    expect(new Set(arrows(rare.s, 160).map((p) => p.damage))).toEqual(new Set([rare.unit.damage]));
  });

  it("the sharpest arrows look it, but for the one that pins", () => {
    const { s, unit } = scene("epic");
    const looks: string[] = [];
    arrows(s, 200, (p) => looks.push(shotOf(p, unit)));
    expect(looks.slice(0, 9)).toEqual(["arrow_archer", "arrow_archer", "arrow_archer", "arrow_pin", "arrow_archer", "arrow_true", "arrow_true", "arrow_pin", "arrow_true"]);
  });
});

describe("Falcon (Legendary)", () => {
  /** When it strikes whom, and for how much, his arrows left out. */
  function dives(at: ReturnType<typeof scene>, sec: number) {
    at.unit.attackCooldown = 1e9;
    const was = new Map(at.them.map((f) => [f.uid, f.hp]));
    const out: { tick: number; who: number; hit: number }[] = [];
    let tick = 0;
    steps(at.s, secToTicks(sec), () => {
      tick++;
      at.them.forEach((f, who) => {
        if (f.hp < was.get(f.uid)!) out.push({ tick, who, hit: was.get(f.uid)! - f.hp });
        was.set(f.uid, f.hp);
      });
    });
    return out;
  }

  it("dives on the weakest, however far off, first after 3 s and then every 6", () => {
    const at = scene("legendary", [["ogre", 240, 380], ["skeleton", 60, 60], ["warrior", 400, 200]]);
    at.them[2].hp = 400;
    const seen = dives(at, 17);
    expect(seen.map((d) => [d.who, d.hit])).toEqual([[2, 30], [2, 30], [2, 30]]);
    expect(Math.abs(seen[0].tick - secToTicks(3.6))).toBeLessThanOrEqual(2);
    expect(seen.slice(1).map((d, i) => d.tick - seen[i].tick)).toEqual([secToTicks(6), secToTicks(6)]);
    expect(dives(scene("epic"), 12)).toEqual([]);
  });

  it("leaves what was only called up for last, and what nobody can see alone", () => {
    const at = scene("legendary", [["wolf", 200, 300], ["warrior", 280, 300]]);
    at.them[0].hp = 20;
    expect(dives(at, 5).map((d) => d.who)).toEqual([1]);
    const hidden = scene("legendary");
    applyEffect(hidden.them[0], makeEffect("stealth", { source: "x", durationSec: 60 }));
    expect(dives(hidden, 10)).toEqual([]);
  });

  it("does not care that he is stunned; it goes when he falls", () => {
    const at = scene("legendary");
    applyEffect(at.unit, makeEffect("stun", { source: "x", durationSec: 60 }));
    expect(dives(at, 5).length).toBe(1);
    at.unit.state = "dead";
    expect(dives(at, 14)).toEqual([]);
  });

  it("whoever falls on the way down costs it a second, not six", () => {
    const at = scene("legendary", [["warrior", 200, 300], ["warrior", 280, 300]]);
    at.unit.attackCooldown = 1e9;
    let guard = 0;
    while (!at.unit.raised!.dive && guard++ < 100) stepSimulation(at.s);
    const [gone] = at.them.filter((f) => f.uid === at.unit.raised!.dive!.uid);
    gone.state = "dead";
    gone.hp = 0;
    steps(at.s, 1);
    expect(at.unit.raised).toMatchObject({ dive: undefined, waits: { legendary: secToTicks(1) } });
    expect(dives(at, 2).length).toBe(1);
  });

  it("has its line in his party box", () => {
    expect(timersOf("archer", "legendary").map((t) => t.name)).toEqual(["Kiting Leap", "Falcon"]);
  });
});

describe("in a match", () => {
  it("the same twice over, with both of them in it", () => {
    const deck = ["archer", "knight", "healer", "warrior"];
    let [sharp, dived] = [0, 0];
    for (const seed of [4, 12]) {
      const play = () => runMatch(seed, deck, ["orc", "ogre", "mage", "rogue"], { unitQuality: { archer: "legendary" } }).state;
      const one = play();
      expect(digest(play())).toBe(digest(one));
      const his: Unit | undefined = one.units.find((u) => u.defId === "archer" && u.team === "player");
      if ((his?.raised?.aim?.n ?? 0) > 0) sharp++;
      if (his?.raised?.waits.legendary !== undefined) dived++;
    }
    expect([sharp > 0, dived > 0]).toEqual([true, true]);
  });
  it("he can go up to them, in the hat from then on, and a rival comes with them too", () => {
    expect([stepOpen("archer", "rare"), stepOpen("archer", "epic"), stepOpen("archer", "legendary")]).toEqual([true, true, true]);
    expect([lookOf("archer", "rare"), lookOf("archer", "epic"), lookOf("archer", "legendary")]).toEqual(["archer", "archer_epic", "archer_legendary"]);
    expect(mirrorQualities(["knight"], ["archer"], { knight: "legendary" })).toEqual({ archer: "legendary" });
  });
  it("his shots leave the same bow in every look", () => {
    for (const body of ["archer_epic", "archer_legendary"]) for (let d = 0; d < 8; d++) for (const which of [0, 1]) expect(tipOf(body, d, which), `${body}, view ${d}`).toEqual(tipOf("archer", d, which));
  });
});
