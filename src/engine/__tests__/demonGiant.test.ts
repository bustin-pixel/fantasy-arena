// The Chained Giant (kits/demonGiant): what climbs out where the Fallen King fell, the rift he stands
// in (engine/Rift), his offer (engine/Deal), and his demons (kits/giantDemons).
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { KING_Y, stepArrivals } from "@/engine/Arrivals";
import { inMark, isAirborne, marksOf } from "@/engine/BossMoves";
import { dealOpen } from "@/engine/Deal";
import { EDGE_Y, GIANT_POS } from "@/engine/Rift";
import { gripOn, tapUse, TAPS_TO_FREE } from "@/engine/Taps";
import { MatchController } from "@/engine/MatchController";
import { handAt, MOST_OF_HIS } from "@/engine/kits/demonGiant";
import {
  CLIMBS, DEAL_ASKS, FIST_AIMS, FIST_HANGS, FIST_SHUTS, GIANT_CALLS, GIANT_IN, SCREAMS, SOUL_DIVES, SQUEEZES, SWEEP_DRAGS, SWEEP_GOES, SWEEP_R,
} from "@/engine/kits/demonGiantBeats";
import { KING_GONE } from "@/engine/DemonFx";
import { strengthen } from "@/engine/BossStrength";
import type { TierId } from "@/data/tiers";
import type { BossMoveId, Unit } from "@/types";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { battleState, digest, place } from "./helpers";

const step = (s: SimState) => {
  stepArrivals(s);
  stepSimulation(s);
};
const until = (s: SimState, done: () => boolean, most = 900) => {
  let n = 0;
  while (!done() && n < most) {
    step(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
const giant = (s: SimState): Unit => {
  const b = place(s, "demon_giant", "enemy", GIANT_POS.x, GIANT_POS.y);
  b.hp = b.maxHp = 50000;
  b.damage = 40;
  b.attackCooldown = 1e9;
  b.abilityCooldown = 0;
  return b;
};
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number, id = "warrior"): Unit => {
  const u = place(s, id, "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0.001;
  u.hp = u.maxHp = 100000;
  return u;
};
const next = (b: Unit, move: BossMoveId) => {
  b.abilityCooldown = 0;
  b.marks = [{ at: 1, move }];
};
const byUid = (s: SimState) => new Map(s.units.map((u) => [u.uid, u]));
const use = (u: Unit, s: SimState) => tapUse(u, marksOf(s.units), byUid(s));
const his = (s: SimState) => s.units.filter((u) => u.master && u.state !== "dead");
const tapTill = (s: SimState, u: Unit, done: () => boolean) => {
  for (let i = 0; i < 40 && !done(); i++) {
    s.pendingTaps.push(u.uid);
    step(s);
  }
  expect(done()).toBe(true);
};

describe("he climbs out where the King fell", () => {
  const DECK = ["knight", "fire_mage", "berserker", "healer"];
  const room = (tier: TierId = "elite") => {
    const mc = new MatchController(11, DECK, [], { mode: "depths", dungeonId: "rift", floor: 1, isBoss: true, tier, unitLevels: Object.fromEntries(DECK.map((id) => [id, 88])) });
    DECK.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
    const who = (id: string) => mc.state.units.find((u) => u.defId === id);
    for (let t = 0; t < 900 && !who("demon_king"); t++) mc.tick();
    for (let t = 0; t < 60; t++) mc.tick();
    return { mc, who };
  };

  it("the fight is not over with the King; the band waits clear of the edge; he has a whole bar of his own", () => {
    const { mc, who } = room();
    const king = who("demon_king")!;
    for (const u of mc.state.units) if (u.team === "player") u.hp = u.maxHp = 1e6;
    king.hp = 1;
    let n = 0;
    while (king.state !== "dead" && n++ < 400) mc.tick();
    expect(king.state).toBe("dead");
    expect(mc.phase).toBe("battle");
    for (let t = 0; t < GIANT_IN - 1; t++) {
      mc.tick();
      expect(mc.phase).toBe("battle");
      if (t === GIANT_IN - CLIMBS) for (const u of mc.state.units) if (u.team === "player") expect(u.pos.y).toBeGreaterThan(EDGE_Y + 30);
    }
    for (let t = 0; t < 3 && !who("demon_giant"); t++) mc.tick();
    const g = who("demon_giant")!;
    expect(g.hp).toBe(g.maxHp);
    expect(g.maxHp).toBeGreaterThan(king.maxHp * 0.7);
    expect(g.marks!.length).toBe(7);
    expect(g.pos).toEqual(GIANT_POS);
    // Nobody lined up again for him, and he is announced.
    expect(mc.isBraceHeld()).toBe(false);
    expect(mc.state.waveBanner?.name).toBe("The Chained Giant");
    // And only when he falls it is won.
    g.marks = [];
    g.hp = 1;
    for (let t = 0; t < 400 && mc.phase === "battle"; t++) mc.tick();
    expect(mc.phase).toBe("victory");
  });

  it("but not on Normal: there the King is gone for good, and the room is won as soon as he is", () => {
    const { mc, who } = room("normal");
    who("demon_king")!.hp = 1;
    let fell = 0;
    for (let t = 0; t < 900 && mc.phase !== "victory"; t++) {
      mc.tick();
      if (!fell && who("demon_king")!.state === "dead") fell = mc.state.tick;
      expect(mc.phase).not.toBe("defeat");
    }
    expect(mc.phase).toBe("victory");
    // Not before he has let go of the edge, and nobody waits about for long after it.
    expect(mc.state.tick - fell).toBeGreaterThanOrEqual(secToTicks(KING_GONE));
    expect(mc.state.tick - fell).toBeLessThanOrEqual(secToTicks(KING_GONE) + 40);
    expect(who("demon_giant")).toBeUndefined();
  });

  it("nor is it lost to what the King leaves behind while he sinks", () => {
    const { mc, who } = room("normal");
    who("demon_king")!.hp = 1;
    for (let t = 0; t < 400 && who("demon_king")!.state !== "dead"; t++) mc.tick();
    for (const u of mc.state.units) if (u.team === "player") { u.hp = 0; u.state = "dead"; }
    mc.tick();
    expect(mc.phase).toBe("victory");
  });

  it("the King never strays more than a step or two from his throne, whoever he is after: the pit opens there", () => {
    const { mc, who } = room();
    const king = who("demon_king")!;
    king.hp = king.maxHp = 1e7;
    for (const u of mc.state.units) if (u.team === "player") u.hp = u.maxHp = 1e6;
    let far = 0;
    for (let i = 0; i < 900; i++) {
      mc.tick();
      if (i > 120) far = Math.max(far, dist(king.pos, { x: FIELD_WIDTH / 2, y: KING_Y }));
    }
    expect(far).toBeLessThan(48);
  });

  it("whoever fights hand to hand walks up to the edge and hits him", () => {
    const s = battleState(3);
    const b = giant(s);
    b.abilityCooldown = 1e9;
    b.marks = [];
    const w = place(s, "warrior", "player", 180, 560);
    w.hp = w.maxHp = 1e6;
    until(s, () => b.hp < 50000 - 3 * w.damage);
    expect(w.pos.y).toBeGreaterThanOrEqual(EDGE_Y);
    expect(w.pos.y).toBeLessThan(EDGE_Y + 70);
  });

  it("the hand he lifts is the hand that comes down", () => {
    const s = battleState(5);
    const b = giant(s);
    b.abilityCooldown = 1e9;
    b.marks = [];
    b.attackCooldown = 1;
    for (const x of [180, 300]) post(s, x, EDGE_Y + 10).damage = 0;
    let blows = 0;
    for (let i = 0, lifted: number | undefined; i < 600; i++) {
      step(s);
      if (b.demon!.next === undefined && lifted !== undefined) {
        expect(b.demon!.hand).toBe(lifted);
        blows++;
      }
      lifted = b.demon!.next;
    }
    expect(blows).toBeGreaterThan(5);
  });

  it("nobody of the band is ever behind the edge while he stands there", () => {
    const s = battleState(4);
    giant(s).abilityCooldown = 1e9;
    const u = post(s, 200, 200);
    step(s);
    expect(u.pos.y).toBeGreaterThanOrEqual(EDGE_Y);
  });
});

describe("Sweep", () => {
  it("goes from one side to the other, hits everybody once, and whoever is tapped jumps over it", () => {
    const s = battleState(3);
    const b = giant(s);
    const [left, mid, right, far] = [post(s, 150, 350), post(s, 240, 380), post(s, 330, 350), post(s, 240, GIANT_POS.y + SWEEP_R + 40)];
    next(b, "arm_sweep");
    until(s, () => !!b.bossMove);
    b.marks = undefined;
    const rightArm = b.bossMove!.gain! > 0;
    const mark = marksOf(s.units).find((m) => m.kind === "arm")!;
    for (const u of [left, mid, right]) expect(inMark(mark, u.pos)).toBe(true);
    expect(inMark(mark, far.pos)).toBe(false);
    until(s, () => b.bossMove!.t >= SWEEP_GOES + 5);
    expect(use(mid, s)).toBe("leap");
    s.pendingTaps.push(mid.uid);
    const hit: string[] = [];
    const had = new Map([left, mid, right, far].map((u) => [u.uid, u.hp]));
    if (left.hp < 100000) hit.push("left");
    if (right.hp < 100000) hit.push("right");
    for (let t = 0; t < SWEEP_DRAGS + 4; t++) {
      step(s);
      if (left.hp < 100000 && !hit.includes("left")) hit.push("left");
      if (right.hp < 100000 && !hit.includes("right")) hit.push("right");
    }
    expect(hit).toEqual(rightArm ? ["left", "right"] : ["right", "left"]);
    expect(mid.hp).toBe(had.get(mid.uid));
    expect(far.hp).toBe(100000);
    expect(b.bossMove!.struck).toHaveLength(2);
  });
});

describe("Crushing Fist", () => {
  const over = () => {
    const s = battleState(5);
    const b = giant(s);
    const prey = post(s, 160, 330);
    const other = post(s, 300, 420);
    next(b, "crushing_fist");
    until(s, () => !!b.bossMove);
    b.marks = undefined;
    expect(b.bossMove!.wants).toBe(prey.uid);
    return { s, b, prey, other };
  };

  it("comes down on whoever stands nearest to a hand, holds it and squeezes", () => {
    const { s, b, prey } = over();
    until(s, () => prey.heldBy === b.uid);
    expect(b.bossMove!.t).toBe(FIST_SHUTS + 1);
    expect(dist(prey.pos, handAt(b, 0))).toBeLessThan(1);
    const had = prey.hp;
    const n = until(s, () => !prey.heldBy);
    expect(n).toBeGreaterThan(SQUEEZES);
    expect(prey.hp).toBeLessThan(had - b.damage * 3);
    until(s, () => !b.bossMove);
    expect(b.abilityCooldown).toBeGreaterThan(20);
  });

  it("goes after whoever walks on, for a moment, but not after one that has leapt away", () => {
    const { s, b, prey } = over();
    prey.pos = { x: 150, y: 318 };
    step(s);
    expect(dist(b.bossMove!.mark!.pos, prey.pos)).toBeLessThan(5);
    until(s, () => b.bossMove!.t > FIST_AIMS + 1);
    prey.pos = { x: 170, y: 340 };
    step(s);
    expect(dist(b.bossMove!.mark!.pos, prey.pos)).toBeGreaterThan(15);
    const two = over();
    two.s.pendingTaps.push(two.prey.uid);
    step(two.s);
    step(two.s);
    expect(two.prey.thrown).toBeDefined();
    const left = { ...two.b.bossMove!.mark!.pos };
    until(two.s, () => two.b.bossMove!.t > FIST_AIMS);
    expect(dist(two.b.bossMove!.mark!.pos, left)).toBeLessThan(1);
  });

  it("tapped as the hand hangs over it, it gets out from under", () => {
    const { s, b, prey } = over();
    until(s, () => b.bossMove!.t > FIST_HANGS - 12);
    expect(use(prey, s)).toBe("leap");
    s.pendingTaps.push(prey.uid);
    until(s, () => !!b.bossMove?.over);
    expect(b.bossMove!.over!.how).toBe("missed");
    expect(prey.hp).toBe(100000);
  });

  it("is broken by taps, or by blows", () => {
    const one = over();
    until(one.s, () => !!one.prey.heldBy);
    expect(gripOn(one.prey, byUid(one.s))?.kind).toBe("held");
    tapTill(one.s, one.prey, () => !one.prey.heldBy);
    expect(TAPS_TO_FREE).toBe(8);
    expect(isAirborne(one.prey)).toBe(true);
    const two = over();
    until(two.s, () => !!two.prey.heldBy);
    two.b.hp -= two.b.maxHp * 0.06;
    step(two.s);
    step(two.s);
    expect(two.prey.heldBy).toBeUndefined();
  });

  it("never the last one", () => {
    const s = battleState(6);
    const b = giant(s);
    post(s, 160, 330);
    next(b, "crushing_fist");
    until(s, () => !!b.bossMove);
    expect(b.bossMove!.id).not.toBe("crushing_fist");
  });
});

describe("The Deal", () => {
  const asked = () => {
    const s = battleState(7);
    const b = giant(s);
    b.hp = 20000;
    b.bossTier = "elite";
    const big = post(s, 160, 420);
    big.hp = big.maxHp = 5000;
    const small = post(s, 300, 420);
    small.hp = small.maxHp = 3000;
    b.marks = [{ at: 0.5, move: "the_deal" }];
    until(s, () => !!dealOpen(s.units));
    return { s, b, big, small };
  };

  it("nothing moves until there is an answer", () => {
    const { s, b, big } = asked();
    expect(dealOpen(s.units)!.prey).toBe(big);
    expect(b.bossMove!.t).toBe(DEAL_ASKS);
    const was = digest(s);
    for (let t = 0; t < 200; t++) stepSimulation(s);
    expect(digest(s)).toBe(was);
  });

  it("he heals, or it costs one of them half its life for good", () => {
    const heal = asked();
    heal.b.bossMove!.answer = "heal";
    const had = heal.b.hp;
    step(heal.s);
    step(heal.s);
    expect(heal.b.hp).toBeCloseTo(had + heal.b.maxHp * 0.16, -2);
    expect(heal.big.maxHp).toBe(5000);
    const blood = asked();
    blood.b.bossMove!.answer = "blood";
    step(blood.s);
    step(blood.s);
    expect([blood.big.hp, blood.big.maxHp]).toEqual([2500, 2500]);
    expect(blood.small.hp).toBe(3000);
    expect(blood.b.hp).toBeLessThanOrEqual(20000);
    // Once.
    until(blood.s, () => !blood.b.bossMove);
    for (let t = 0; t < 600; t++) {
      step(blood.s);
      expect(blood.b.bossMove?.id).not.toBe("the_deal");
    }
  });
});

describe("his demons", () => {
  it("come when he roars, never more than the floor holds, and go out with him", () => {
    const s = battleState(8);
    const b = giant(s);
    post(s, 200, 560);
    post(s, 300, 560);
    for (const move of ["calls_crawlers", "calls_souls", "calls_brute", "calls_spitters"] as const) {
      next(b, move);
      until(s, () => !b.bossMove, 200);
      b.abilityCooldown = 0;
      for (let t = 0; t < 40; t++) step(s);
      expect(his(s).length + s.arrivals.length).toBeLessThanOrEqual(MOST_OF_HIS);
      b.marks = undefined;
    }
    expect(his(s).length).toBeGreaterThan(0);
    b.hp = 0;
    b.state = "dead";
    for (let t = 0; t < 120; t++) step(s);
    expect(his(s)).toHaveLength(0);
    expect(s.arrivals).toHaveLength(0);
  });

  it("an Ash Crawler has somebody by the feet until it is dead or tapped off", () => {
    const s = battleState(9);
    const prey = post(s, 240, 420);
    prey.moveSpeed = 60;
    const c = place(s, "ash_crawler", "enemy", 240, 370);
    c.hp = c.maxHp = 5000;
    until(s, () => c.bossMove?.id === "holds_feet");
    step(s);
    expect(prey.tiedTo).toBe(c.uid);
    expect(prey.effects.some((e) => e.type === "snare")).toBe(true);
    expect(use(prey, s)).toBe("free");
    tapTill(s, prey, () => !prey.tiedTo);
    expect(prey.effects.some((e) => e.type === "snare")).toBe(false);
    until(s, () => c.bossMove?.id === "holds_feet" && !c.bossMove.over);
    c.hp = 1;
    c.effects = [];
    prey.attackCooldown = 0;
    until(s, () => c.state === "dead");
    step(s);
    expect(prey.effects.some((e) => e.type === "snare")).toBe(false);
    expect(prey.tiedTo).toBeUndefined();
  });

  it("a Lost Soul dives at one of them, bursts there, and is gone; a tap gets out of its way", () => {
    for (const tapped of [false, true]) {
      const s = battleState(10);
      const prey = post(s, 240, 460);
      const soul = place(s, "lost_soul", "enemy", 240, 300);
      place(s, "ogre", "enemy", 40, 60).moveSpeed = 0.001;
      until(s, () => soul.bossMove?.id === "soul_dive");
      until(s, () => soul.bossMove!.t >= SCREAMS - 7);
      if (tapped) s.pendingTaps.push(prey.uid);
      const n = until(s, () => soul.state === "dead");
      expect(n).toBeLessThanOrEqual(SOUL_DIVES + 9);
      expect(prey.hp < 100000).toBe(!tapped);
    }
  });

  it("the Pit Brute's fists knock them back; a Spitter's gob burns on the floor", () => {
    const s = battleState(12);
    const [a, b] = [post(s, 230, 420), post(s, 262, 430)];
    const brute = place(s, "pit_brute", "enemy", 240, 360);
    until(s, () => !!a.thrown || !!b.thrown);
    for (let t = 0; t < 12; t++) step(s);
    expect(Math.max(dist(a.pos, brute.pos), dist(b.pos, brute.pos))).toBeGreaterThan(84);
    const s2 = battleState(13);
    const prey = post(s2, 240, 460);
    place(s2, "lava_spitter", "enemy", 240, 300);
    until(s2, () => s2.fires.length > 0);
    expect(dist(s2.fires[0], prey.pos)).toBeLessThan(20);
  });

  it("the calls come out of his roar", () => {
    const s = battleState(14);
    const b = giant(s);
    post(s, 240, 560);
    next(b, "calls_crawlers");
    until(s, () => s.arrivals.length === 3);
    expect(b.bossMove!.t).toBe(GIANT_CALLS + 1);
  });
});

describe("what he can do", () => {
  const ON_HARD = ["arm_sweep", "calls_crawlers", "calls_souls", "crushing_fist"];
  /** What he makes of four minutes with nobody in his way, and what he has on his bar. */
  const shows = (tier: TierId) => {
    const s = battleState(15);
    const b = giant(s);
    b.bossTier = tier;
    strengthen(b, tier);
    const bar = b.marks!.map((m) => m.move as string).sort();
    b.marks = [];
    for (const x of [120, 200, 280, 360]) post(s, x, 400);
    const seen = new Set<string>();
    for (let t = 0; t < 4800; t++) {
      for (const u of s.units) if (u.team === "player") u.hp = u.maxHp;
      // (So that there is always room for more of them.)
      for (const u of his(s)) u.hp = Math.min(u.hp, 1);
      b.hp = b.maxHp;
      step(s);
      if (b.bossMove) seen.add(b.bossMove.id);
    }
    return { bar, seen: [...seen].sort() };
  };

  it("is half of it on Hard, and all of it on Elite", () => {
    expect(shows("hard")).toEqual({ bar: ON_HARD, seen: ON_HARD });
    const elite = shows("elite");
    expect(elite.bar).toEqual([...ON_HARD, "the_deal", "calls_spitters", "calls_brute"].sort());
    for (const id of [...ON_HARD, "calls_spitters", "calls_brute"]) expect(elite.seen, id).toContain(id);
  }, 30_000);
});
