// The Ranger's and the Orc's promoted moves: Full Quiver and Ricochet (kits/ranger), Thick Skin
// and War Cry (kits/orc). Their Rare ones are in rareMoves.test.ts.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { ownLifesteal } from "@/engine/AbilitySystem";
import { applyEffect, attackDelayMultiplier, hasEffect, makeEffect, moveSpeedMultiplier } from "@/engine/StatusEffectSystem";
import { AXE_BLOWS, AXE_TICKS, CRY_SEC, DOOMED, ROAR_TICKS, SKIN, SKIN_MOST } from "@/engine/kits/orc";
import { getKit } from "@/engine/kits/UnitKit";
import { timersOf } from "@/components/battle/party";
import { tipOf } from "@/assets/shotTips";
import { lookOf as wears, mirrorQualities, stepOpen } from "@/data/promotions";
import { getUnitDef } from "@/data/units";
import { lookOf as flies } from "@/engine/ShotFx";
import type { Projectile, Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise } from "./helpers";

const steps = (s: SimState, n: number, each?: (tick: number) => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.(i);
  }
};
function scene(id: string, to: Quality | null, foes: readonly [number, number][]) {
  const s = battleState(1);
  const unit = place(s, id, "player", 240, 500);
  if (to) raise(unit, to);
  const them = foes.map(([x, y]) => {
    const foe = makeDummy(place(s, "skeleton", "enemy", x, y));
    foe.hp = foe.maxHp = 5000;
    foe.moveSpeed = 0;
    return foe;
  });
  return { s, unit, them };
}
const RING: [number, number][] = [[130, 440], [175, 385], [240, 365], [305, 385], [350, 440], [240, 420]];
/** Every arrow he lets go of, in the tick it is first there. */
function arrows(s: SimState, n: number): { tick: number; p: Projectile }[] {
  const seen = new Set<string>();
  const out: { tick: number; p: Projectile }[] = [];
  steps(s, n, (tick) => {
    for (const p of s.projectiles) if (!seen.has(p.id)) {
      seen.add(p.id);
      out.push({ tick, p: { ...p, pos: { ...p.pos } } });
    }
  });
  return out;
}
const volleys = (all: { tick: number; p: Projectile }[]): Projectile[][] => {
  const by = new Map<number, Projectile[]>();
  for (const { tick, p } of all) if (!p.glanced) by.set(tick, [...(by.get(tick) ?? []), p]);
  return [...by.values()];
};

describe("Full Quiver (Epic)", () => {
  it("looses five arrows at five foes, every second shot", () => {
    const { s } = scene("ranger", "epic", RING);
    const sizes = volleys(arrows(s, secToTicks(5))).map((v) => v.length);
    expect(sizes.slice(0, 4)).toEqual([1, 5, 1, 5]);
    const { s: before } = scene("ranger", "rare", RING);
    expect(volleys(arrows(before, secToTicks(3))).map((v) => v.length)[1]).toBe(3);
  });

  it("puts what is left over into the one it aims at, for half", () => {
    const { s, unit, them } = scene("ranger", "epic", [[240, 385]]);
    const [, volley] = volleys(arrows(s, secToTicks(3)));
    expect(volley.map((p) => p.targetUid)).toEqual(Array(5).fill(them[0].uid));
    expect(volley.map((p) => p.damage)).toEqual([unit.damage, ...Array(4).fill(Math.round(unit.damage / 2))]);
    // (Fanned out: no two of them on the same line.)
    expect(new Set(volley.map((p) => Math.round(p.pos.x))).size).toBe(5);
  });
});

describe("Ricochet (Legendary)", () => {
  it("sends every arrow on to the nearest other foe, once, for a quarter", () => {
    const { s, unit, them } = scene("ranger", "legendary", [[240, 385], [300, 385], [240, 40]]);
    const all = arrows(s, secToTicks(1.2)).map(({ p }) => p);
    const [first, next] = all;
    expect(first.targetUid).toBe(them[0].uid);
    expect(next).toMatchObject({ glanced: them[0].uid, targetUid: them[1].uid, damage: Math.round(unit.damage / 4), sourceUid: unit.uid });
    // One hit, one bounce: a bounced one does not bounce again.
    expect(all.filter((p) => p.glanced === next.targetUid && p.targetUid === them[0].uid && p.damage < Math.round(unit.damage / 4))).toEqual([]);
    expect(them[0].hp).toBe(5000 - unit.damage);
    expect(them[1].hp).toBe(5000 - Math.round(unit.damage / 4));
    expect(them[2].hp).toBe(5000);
  });

  it("does nothing with nobody else near, and not before Legendary", () => {
    const alone = scene("ranger", "legendary", [[240, 385]]);
    expect(arrows(alone.s, secToTicks(4)).some(({ p }) => p.glanced)).toBe(false);
    const epic = scene("ranger", "epic", RING);
    expect(arrows(epic.s, secToTicks(4)).some(({ p }) => p.glanced)).toBe(false);
  });
});

describe("Thick Skin (Epic)", () => {
  const takes = (to: Quality | null, foes: [number, number][]): number => {
    const { s, unit } = scene("orc", to, foes);
    stepSimulation(s);
    return getKit("orc")!.modifyIncomingDamage!(unit, 100, unit, {} as never);
  };
  it("takes a tenth off every blow for each foe close by, up to four of them", () => {
    expect(takes("epic", [])).toBe(100);
    expect(takes("epic", [[240, 420]])).toBeCloseTo(100 * (1 - SKIN));
    expect(takes("epic", [[240, 420], [300, 440], [180, 440]])).toBeCloseTo(100 * (1 - 3 * SKIN));
    expect(takes("epic", [[240, 420], [300, 440], [180, 440], [310, 510], [170, 510], [240, 570]])).toBeCloseTo(100 * (1 - SKIN_MOST * SKIN));
    // Too far away to count; and nothing of it before he is Epic.
    expect(takes("epic", [[240, 100]])).toBe(100);
    expect(takes("rare", [[240, 420], [300, 440]])).toBe(100);
  });
});

describe("Execute", () => {
  /** A foe beside him with that much of its health left, and the ticks until it is dead (or 60). */
  const beside = (part: number, to: Quality | null = "epic", id = "skeleton") => {
    const { s, unit } = scene("orc", to, []);
    const foe = makeDummy(place(s, id, "enemy", 240, 430));
    foe.moveSpeed = 0;
    foe.maxHp = 5000;
    foe.hp = 5000 * part;
    unit.attackCooldown = 200;
    return { s, unit, foe };
  };
  const lifts = (s: SimState, unit: Unit, most = 200): number => {
    for (let i = 0; i < most; i++) {
      if (unit.raised?.casts === "execute") return i;
      stepSimulation(s);
    }
    return -1;
  };

  it("ends a foe in reach that is below a quarter of its health, in one blow", () => {
    const { s, unit, foe } = beside(DOOMED - 0.02);
    makeDummy(place(s, "skeleton", "enemy", 240, 120)).moveSpeed = 0; // (or the fight is over with the first)
    expect(lifts(s, unit)).toBeGreaterThanOrEqual(0);
    const at = foe.hp;
    steps(s, secToTicks(0.6) - 2);
    expect(foe.hp).toBe(at);
    steps(s, 3);
    expect(foe.state).toBe("dead");
    // He is bent over it for a moment, then it is over; and it takes a while to come again.
    expect(unit.raised!.axe!.left).toBeGreaterThan(AXE_TICKS - 4);
    expect(unit.raised!.waits.epic).toBeGreaterThan(secToTicks(6));
    const timer = timersOf("orc", "epic").find((t) => t.name === "Execute")!;
    const left = () => timer.left!(unit, { units: s.units, mine: [] } as never);
    const was = left();
    expect(was).toBeGreaterThan(0);
    steps(s, AXE_TICKS);
    expect(unit.raised!.axe).toBeUndefined();
    expect(left()).toBeLessThan(was);
  });

  it("leaves everybody else alone, and is not a Rare Orc's", () => {
    const well = beside(DOOMED + 0.02);
    expect(lifts(well.s, well.unit)).toBe(-1);
    const rare = beside(DOOMED - 0.02, "rare");
    expect(lifts(rare.s, rare.unit)).toBe(-1);
    const far = beside(DOOMED - 0.02);
    far.unit.moveSpeed = 0;
    far.unit.abilityCooldown = 9999;
    far.foe.pos = { x: 240, y: 330 };
    expect(lifts(far.s, far.unit)).toBe(-1);
  });

  it("cannot be dodged or blocked", () => {
    for (let i = 0; i < 6; i++) {
      const { s, unit, foe } = beside(DOOMED - 0.02, "epic", "rogue");
      s.rng.next();
      foe.effects = [];
      applyEffect(foe, makeEffect("shield", { source: foe.uid, durationSec: 60, charges: 3 }));
      foe.shieldHp = foe.shieldHpMax = 400;
      expect(lifts(s, unit), `${i}`).toBeGreaterThanOrEqual(0);
      steps(s, secToTicks(0.6) + 1);
      expect(foe.state, `${i}`).toBe("dead");
    }
  });

  it("is a triple blow to a boss, a rare and the mimic, who live on", () => {
    for (const id of ["bloater", "slime", "mimic"]) {
      const { s, unit, foe } = beside(DOOMED - 0.02, "epic", id);
      expect(lifts(s, unit), id).toBeGreaterThanOrEqual(0);
      const at = foe.hp;
      unit.attackCooldown = 200;
      steps(s, secToTicks(0.6) + 1);
      expect(foe.state, id).not.toBe("dead");
      expect(at - foe.hp, id).toBeGreaterThan(unit.damage * (AXE_BLOWS - 1));
      expect(at - foe.hp, id).toBeLessThan(unit.damage * (AXE_BLOWS + 1));
    }
  });

  it("goes out when he is stunned, and he lifts it again", () => {
    const { s, unit, foe } = beside(DOOMED - 0.02);
    lifts(s, unit);
    steps(s, 4);
    applyEffect(unit, makeEffect("stun", { source: foe.uid, durationSec: 1 }));
    steps(s, 3);
    expect(unit.raised!.axe).toBeUndefined();
    steps(s, secToTicks(2.2));
    expect(foe.state).toBe("dead");
  });

  it("may try again at once when somebody else was quicker", () => {
    const { s, unit, foe } = beside(DOOMED - 0.02);
    const next = makeDummy(place(s, "skeleton", "enemy", 240, 120));
    next.moveSpeed = 0;
    lifts(s, unit);
    foe.hp = 0;
    foe.state = "dead";
    steps(s, secToTicks(0.6) + 1);
    expect(unit.raised!.waits.epic ?? 0).toBeLessThanOrEqual(secToTicks(1));
  });

  it("has a timer of its own in the box at the side", () => {
    expect(timersOf("orc", "epic").map((t) => t.name)).toContain("Execute");
    expect(timersOf("orc", "rare").map((t) => t.name)).not.toContain("Execute");
  });
});

describe("War Cry (Legendary)", () => {
  function band(to: Quality = "legendary") {
    const it = scene("orc", to, [[240, 420]]);
    const friend = place(it.s, "warrior", "player", 160, 560);
    return { ...it, friend, foe: it.them[0] };
  }
  const until = (s: SimState, yes: () => boolean, most = 400): number => {
    let n = 0;
    while (!yes() && n++ < most) stepSimulation(s);
    return n;
  };

  it("makes the whole warband a quarter faster for five seconds, and comes again after twenty", () => {
    const { s, unit, friend, foe } = band();
    until(s, () => hasEffect(friend, "war_cry"));
    const at = s.tick;
    expect(hasEffect(unit, "war_cry")).toBe(true);
    expect(hasEffect(foe, "war_cry")).toBe(false);
    expect(attackDelayMultiplier(friend)).toBeCloseTo(1 / 1.25);
    expect(moveSpeedMultiplier(friend)).toBeCloseTo(1.25);
    until(s, () => !hasEffect(friend, "war_cry"));
    expect(Math.abs(s.tick - at - secToTicks(CRY_SEC))).toBeLessThanOrEqual(1);
    expect(attackDelayMultiplier(friend)).toBe(1);
    until(s, () => hasEffect(friend, "war_cry"));
    expect(Math.abs(s.tick - at - secToTicks(20.6))).toBeLessThanOrEqual(3);
  });

  it("heals him for all his blows do meanwhile, and nobody else", () => {
    const { s, unit, friend } = band();
    expect(ownLifesteal(unit)).toBe(getUnitDef("orc").lifesteal);
    until(s, () => hasEffect(unit, "war_cry"));
    expect(ownLifesteal(unit)).toBe(1);
    expect(ownLifesteal(friend)).toBe(0);
  });

  it("stands there roaring before he strikes again", () => {
    const { s, unit } = scene("orc", "legendary", [[240, 420]]);
    until(s, () => (unit.raised!.roars ?? 0) > 0);
    const [where, blows] = [{ ...unit.pos }, unit.attackCount];
    steps(s, ROAR_TICKS - 2);
    expect(unit.pos).toEqual(where);
    expect(unit.attackCount).toBe(blows);
    steps(s, secToTicks(2));
    expect(unit.attackCount).toBeGreaterThan(blows);
  });

  it("begins again when he is stunned out of it", () => {
    const { s, unit, friend } = band();
    until(s, () => unit.castTicks === 6);
    applyEffect(unit, makeEffect("stun", { source: "x", durationSec: 1 }));
    steps(s, 15);
    expect(hasEffect(friend, "war_cry")).toBe(false);
    expect(unit.raised!.waits.legendary).toBeFalsy();
    until(s, () => hasEffect(friend, "war_cry"), 60);
    expect(hasEffect(friend, "war_cry")).toBe(true);
  });

  it("waits for a foe to come near, and is an Epic Orc's not", () => {
    const { s, unit } = scene("orc", "legendary", [[240, 60]]);
    unit.moveSpeed = 0;
    unit.abilityCooldown = 9999;
    steps(s, secToTicks(3));
    expect(unit.castTicks).toBe(0);
    const epic = band("epic");
    steps(epic.s, secToTicks(8));
    expect(hasEffect(epic.friend, "war_cry")).toBe(false);
  });

  it("has a timer of its own in the box at the side", () => {
    expect(timersOf("orc", "legendary").map((t) => t.name)).toEqual(["Charge", "Execute", "War Cry"]);
    expect(timersOf("orc", "epic").map((t) => t.name)).toEqual(["Charge", "Execute"]);
  });
});

describe("the Phantom", () => {
  it("is what he goes up to, and a rival comes as one too", () => {
    expect([stepOpen("ranger", "rare"), stepOpen("ranger", "epic"), stepOpen("ranger", "legendary")]).toEqual([true, true, true]);
    expect([wears("ranger", "rare"), wears("ranger", "epic"), wears("ranger", "legendary")]).toEqual(["ranger", "ranger_epic", "ranger_legendary"]);
    expect(mirrorQualities(["knight"], ["ranger"], { knight: "legendary" })).toEqual({ ranger: "legendary" });
  });
  it("shoots an arrow of his own colour, from where the old bow let go of it", () => {
    const arrows = (to: Quality | null) => {
      const { s, unit } = scene("ranger", to, RING);
      const seen = new Set<string>();
      steps(s, 200, () => s.projectiles.forEach((p) => p.sourceUid === unit.uid && seen.add(flies(p, unit))));
      return [...seen].sort();
    };
    expect(arrows("rare")).toEqual(["arrow_ranger"]);
    expect(arrows("epic")).toEqual(["arrow_phantom"]);
    expect(arrows("legendary")).toEqual(["arrow_glance", "arrow_spirit"]);
    for (const body of ["ranger_epic", "ranger_legendary"]) for (let d = 0; d < 8; d++) for (const which of [0, 1]) expect(tipOf(body, d, which), `${body}, view ${d}`).toEqual(tipOf("ranger", d, which));
  });
});

describe("both of them", () => {
  it("play the same fight twice", () => {
    for (const id of ["ranger", "orc"]) {
      const once = () => {
        const s: SimState = battleState(7);
        raise(place(s, id, "player", 240, 500), "legendary");
        place(s, "knight", "player", 180, 470);
        for (const [x, y] of RING) place(s, "skeleton", "enemy", x, y - 150);
        steps(s, 600);
        return digest(s);
      };
      expect(once()).toBe(once());
    }
  });
});
