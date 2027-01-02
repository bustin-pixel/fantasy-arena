// The Warrior's promoted moves (kits/warrior): Bladestorm (Epic) and Maelstrom (Legendary).
// Fighting Spirit, his Rare one, is in rareMoves.test.ts.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { throwClear } from "@/engine/BossMoves";
import { applyEffect, hasEffect, makeEffect, shownAs } from "@/engine/StatusEffectSystem";
import { bodyDist, strikeDist } from "@/engine/Reach";
import { catchable } from "@/engine/kits/direAlpha";
import { timersOf } from "@/components/battle/party";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number, each?: (tick: number) => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.(i);
  }
};
/** He stands among `foes` of 5000 health each, who hurt nobody and stay where they are. */
function scene(to: Quality | null, foes: readonly [string, number, number][] = [["skeleton", 240, 400]]) {
  const s = battleState(1);
  const unit = place(s, "warrior", "player", 240, 470);
  if (to) raise(unit, to);
  const them = foes.map(([id, x, y]) => {
    const foe = makeDummy(place(s, id, "enemy", x, y));
    foe.hp = foe.maxHp = 5000;
    foe.moveSpeed = 0;
    return foe;
  });
  return { s, unit, them };
}
/** The ticks on which he strikes (a blow, not what it leaves behind). */
function blows(s: SimState, unit: Unit, foe: Unit, n: number): number[] {
  const out: number[] = [];
  let was = foe.hp;
  steps(s, n, (i) => {
    if (was - foe.hp >= unit.damage) out.push(i);
    was = foe.hp;
  });
  return out;
}
const gaps = (at: number[]): number[] => at.slice(1).map((t, i) => t - at[i]);

describe("what his spin leaves behind", () => {
  it("is a wound and shows as blood, until somebody's venom hurts more lately", () => {
    const { s, unit, them: [foe] } = scene(null, [["skeleton", 240, 420]]);
    while (!hasEffect(foe, "poison")) stepSimulation(s);
    expect(foe.effects.map(shownAs)).toEqual(["bleed"]);
    const venom = () => makeEffect("poison", { source: unit.uid, durationSec: 2, damagePerTick: 3, tickIntervalSec: 0.5 });
    applyEffect(foe, venom());
    expect(foe.effects.map(shownAs)).toEqual(["poison"]);
    applyEffect(foe, { ...venom(), bleeds: true });
    expect(foe.effects.map(shownAs)).toEqual(["bleed"]);
  });
});

describe("Bladestorm (Epic)", () => {
  it("begins with somebody in reach, lasts 5 s, cuts everybody once a turn, and comes again after 28 s", () => {
    const { s, unit, them } = scene("epic");
    const on: number[] = [];
    const cuts: number[] = [];
    let was = them[0].hp;
    steps(s, secToTicks(36), (i) => {
      if (unit.raised!.storm) {
        on.push(i);
        if (was - them[0].hp >= Math.round(unit.damage * 0.6)) cuts.push(i);
      }
      was = them[0].hp;
    });
    const first = on.filter((i) => i < on[0] + 150);
    expect(first.length).toBe(100);
    // (Twelve turns; and it may begin with a spin of the ordinary kind.)
    expect([12, 13]).toContain(cuts.filter((i) => i < on[0] + 150).length);
    expect(new Set(gaps(cuts.filter((i) => i < on[0] + 150)))).toEqual(new Set([8]));
    expect(on.find((i) => i > on[0] + 150)! - on[0]).toBe(secToTicks(28));
  });

  it("walks through its foes, one after the other", () => {
    const { s, unit, them } = scene("epic", [["skeleton", 240, 400], ["skeleton", 330, 350], ["skeleton", 150, 350]]);
    const through = new Set<string>();
    while (!unit.raised!.storm) stepSimulation(s);
    const stood = them.map((f) => ({ ...f.pos }));
    while (unit.raised!.storm) {
      stepSimulation(s);
      for (const f of them) if (Math.hypot(f.pos.x - unit.pos.x, f.pos.y - unit.pos.y) < 16) through.add(f.uid);
      // (Nobody is pushed out of his way.)
      if (unit.raised!.storm) expect(them.map((f) => f.pos)).toEqual(stood);
    }
    expect(through.size).toBeGreaterThanOrEqual(2);
  });

  it("goes round a boss and never stands on it", () => {
    const { s, unit, them } = scene("epic", [["rune_golem", 240, 380]]);
    const xs: number[] = [];
    let nearest = Infinity;
    steps(s, 130, () => {
      if (!unit.raised!.storm) return;
      xs.push(unit.pos.x);
      nearest = Math.min(nearest, bodyDist(unit, them[0]));
      expect(strikeDist(unit, them[0])).toBeLessThan(unit.range + unit.radius);
    });
    expect(nearest).toBeGreaterThan(60);
    expect(Math.max(...xs) - Math.min(...xs)).toBeGreaterThan(40);
  });

  it("no hold, no push and no grip stops it, and it still can be hurt", () => {
    const { s, unit, them } = scene("epic");
    applyEffect(unit, makeEffect("slow", { source: them[0].uid, durationSec: 30, magnitude: 0.4 }));
    while (!unit.raised!.storm) stepSimulation(s);
    expect(hasEffect(unit, "slow")).toBe(false);
    for (const type of ["stun", "slow", "fear", "polymorph", "silence", "snare"] as const) {
      applyEffect(unit, makeEffect(type, { source: them[0].uid, durationSec: 3 }));
      expect(hasEffect(unit, type), type).toBe(false);
    }
    throwClear(unit, them[0].pos, 100);
    expect(unit.thrown).toBeUndefined();
    expect(catchable(unit)).toBe(false);
    applyEffect(unit, makeEffect("burn", { source: them[0].uid, durationSec: 2, damagePerTick: 5, tickIntervalSec: 0.5 }));
    const hp = unit.hp;
    steps(s, 12);
    expect(unit.hp).toBeLessThan(hp);
    // …and once it is over it is like anybody else.
    while (unit.raised!.storm) stepSimulation(s);
    applyEffect(unit, makeEffect("stun", { source: them[0].uid, durationSec: 3 }));
    expect(hasEffect(unit, "stun")).toBe(true);
    expect(catchable(unit)).toBe(true);
  });

  it("nobody has it below Epic, and its box has a clock for it", () => {
    const { s, unit } = scene("rare");
    steps(s, 200, () => expect(unit.raised!.storm).toBeUndefined());
    expect(timersOf("warrior", "rare")).toEqual([]);
    // (…which goes by the name he calls it.)
    for (const [to, name] of [["epic", "Bladestorm"], ["legendary", "Maelstrom"]] as const) expect(timersOf("warrior", to).map((t) => t.name)).toEqual([name]);
  });

  it("is over when he falls", () => {
    const { s, unit } = scene("epic");
    while (!unit.raised!.storm) stepSimulation(s);
    unit.hp = 1;
    applyEffect(unit, makeEffect("burn", { source: unit.uid, durationSec: 2, damagePerTick: 5, tickIntervalSec: 0.1 }));
    steps(s, 10);
    expect(unit.state).toBe("dead");
    expect(unit.raised!.storm).toBeUndefined();
  });
});

describe("Maelstrom (Legendary)", () => {
  /** Everybody free to be moved, and he stays where he is. */
  const about = (to: Quality, foes: readonly [string, number, number][]) => {
    const made = scene(to, foes);
    made.unit.moveSpeed = 0;
    for (const f of made.them) f.moveSpeed = 0.01;
    while (!made.unit.raised!.storm) stepSimulation(made.s);
    return made;
  };
  const AWAY: readonly [string, number, number][] = [["skeleton", 240, 400], ["skeleton", 240, 300], ["skeleton", 420, 470]];

  it("cuts half as far again", () => {
    for (const [to, hit] of [["epic", false], ["legendary", true]] as const) {
      const { s, unit, them } = about(to, [["skeleton", 240, 400], ["rune_golem", 240, 365]]);
      const golem = them[1];
      unit.pos = { x: 240, y: 470 };
      expect(strikeDist(unit, golem)).toBeGreaterThan(unit.range + unit.radius);
      const hp = golem.hp;
      for (let n = 0; n < 16 && unit.raised!.storm; n++) {
        unit.pos = { x: 240, y: 470 };
        stepSimulation(s);
      }
      expect(golem.hp < hp, to).toBe(hit);
    }
  });

  it("draws foes in a little at a time, and no nearer than to its side", () => {
    const { s, unit, them } = about("legendary", AWAY);
    const far = them.map((f) => Math.hypot(f.pos.x - unit.pos.x, f.pos.y - unit.pos.y));
    steps(s, 10);
    const now = them.map((f) => Math.hypot(f.pos.x - unit.pos.x, f.pos.y - unit.pos.y));
    for (const n of [1, 2]) {
      expect(far[n] - now[n]).toBeGreaterThan(8);
      expect(far[n] - now[n]).toBeLessThan(28);
    }
    while (unit.raised!.storm) {
      stepSimulation(s);
      expect(them.every((f) => Number.isFinite(f.pos.x) && f.pos.x > 0 && f.pos.x < 480 && f.pos.y > 0 && f.pos.y < 720)).toBe(true);
    }
  });

  it("the Epic storm draws nobody, and neither does the great one draw whoever stands firm", () => {
    const epic = about("epic", AWAY);
    const was = epic.them.map((f) => ({ ...f.pos }));
    steps(epic.s, 10);
    // (They come at him by themselves, at the pace of a snail.)
    for (const n of [1, 2]) expect(Math.hypot(epic.them[n].pos.x - was[n].x, epic.them[n].pos.y - was[n].y)).toBeLessThan(0.1);
    const boss = about("legendary", [["skeleton", 240, 400], ["rune_golem", 240, 300], ["turret", 400, 440]]);
    const there = boss.them.slice(1).map((f) => ({ ...f.pos }));
    boss.them[2].moveSpeed = 0;
    steps(boss.s, 10);
    boss.them.slice(1).forEach((f, n) => expect(Math.hypot(f.pos.x - there[n].x, f.pos.y - there[n].y)).toBeLessThan(0.1));
  });
});

describe("a spin that is his last", () => {
  it("ends the storm: foes with thorns gave it back to him", () => {
    const { s, unit } = scene("epic", [["skeleton", 240, 400], ["skeleton", 300, 420]]);
    while (!unit.raised!.storm) stepSimulation(s);
    s.teamMods.enemy.thornsFrac = 50;
    unit.hp = 1;
    steps(s, 12);
    expect(unit.state).toBe("dead");
    expect(unit.raised!.storm).toBeUndefined();
  });
});

describe("determinism", () => {
  it("comes out the same twice over", () => {
    const deck = ["warrior", "knight", "healer", "archer"];
    for (const seed of [6, 14]) {
      const play = () => runMatch(seed, deck, ["orc", "ogre", "ranger", "rogue"], { unitQuality: { warrior: "legendary" } }).state;
      const one = play();
      expect(digest(play())).toBe(digest(one));
      expect(one.units.find((u) => u.defId === "warrior")!.raised!.to).toBe("legendary");
    }
  });
});
