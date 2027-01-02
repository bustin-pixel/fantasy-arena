// The King's Hand (kits/rares/kingsHand): the stranger who has the ninth seal, in front of the keep.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { stepArrivals } from "@/engine/Arrivals";
import { tappable, TAPS_TO_FREE } from "@/engine/Taps";
import { sendAsRare } from "@/engine/kits/rares";
import { CHAINED_TAPS, RIFT_OPEN, RIFT_TAPS, SHADOW_STABS, SINK_TICKS, WHIRL_GOES } from "@/engine/kits/rares/handBeats";
import { MatchController } from "@/engine/MatchController";
import { observeRares, rareStanding, rareTint } from "@/engine/RareFx";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { DECKABLE_UNIT_IDS, RIFT_IDS } from "@/data/units";
import type { BossMoveId, Unit } from "@/types";
import { battleState, digest, place } from "./helpers";
import { tapper } from "./tapper";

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
/** `only`: of his moves he makes just this one. */
const hand = (s: SimState, only: BossMoveId, x = 240, y = 230): Unit => {
  const b = place(s, "kings_hand", "enemy", x, y);
  sendAsRare(b, "elite");
  b.hp = b.maxHp = 50000;
  b.moveSpeed = 0;
  b.attackCooldown = 1e9;
  b.marks = [];
  b.demon = { turn: 1e9, coming: [] };
  for (const id of ["cuts", "through_shadow", "two_of_them", "cracked_seal", "cloak_of_fire"] as const) b.rare!.waits[id] = id === only ? 0 : 1e9;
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
const makes = (s: SimState, b: Unit, id: BossMoveId) => until(s, () => b.bossMove?.id === id, 400);
const held = (u: Unit) => u.effects.some((e) => e.type === "stun");
const tap = (s: SimState, u: Unit, n = 1) => {
  for (let i = 0; i < n; i++) {
    s.pendingTaps.push(u.uid);
    step(s);
  }
};

describe("Through the Shadow", () => {
  const starts = () => {
    const s = battleState(5);
    const b = hand(s, "through_shadow");
    const all = [post(s, 170, 420), post(s, 310, 420)];
    makes(s, b, "through_shadow");
    return { s, b, prey: all.find((u) => u.uid === b.bossMove!.wants)! };
  };
  it("stabs from behind whoever nobody warns", () => {
    const { s, b, prey } = starts();
    until(s, () => b.bossMove!.t > SINK_TICKS + 4, 60);
    expect(b.bossMove!.untouchable).toBe(true);
    const was = prey.hp;
    until(s, () => b.bossMove!.t > SHADOW_STABS + 1, 80);
    expect(prey.hp).toBeLessThan(was - b.damage * 3);
    // He is on the far side of it, seen from where he went down.
    expect(b.pos.y).toBeGreaterThan(prey.pos.y);
    expect(b.bossMove!.over).toBeUndefined();
  });
  it("one tap in time: it blocks, he reels, and everything hurts him more", () => {
    const { s, b, prey } = starts();
    until(s, () => b.bossMove!.t > SINK_TICKS + 4, 60);
    expect(tappable(s.units)).toEqual([{ unit: prey, use: "block" }]);
    const was = prey.hp;
    tap(s, prey);
    expect(tappable(s.units)).toEqual([]);
    until(s, () => !!b.bossMove!.over, 80);
    expect(prey.hp).toBe(was);
    const hits = () => {
      const hp = b.hp;
      prey.pos = { x: b.pos.x + 40, y: b.pos.y };
      prey.targetUid = b.uid;
      prey.attackCooldown = 0;
      until(s, () => b.hp < hp, 60);
      prey.attackCooldown = 1e9;
      return hp - b.hp;
    };
    const open = hits();
    until(s, () => !b.bossMove, 100);
    b.rare!.waits.through_shadow = 1e9;
    expect(open).toBeGreaterThan(hits() * 1.3);
  });
});

describe("Two of Them", () => {
  it("chains one of them, sixteen taps, and stuns another, eight", () => {
    const s = battleState(7);
    const b = hand(s, "two_of_them");
    const all = [post(s, 240, 310), post(s, 120, 420), post(s, 360, 420), post(s, 240, 480)];
    makes(s, b, "two_of_them");
    until(s, () => all.filter(held).length === 2, 60);
    const chained = all.find((u) => u.effects.some((e) => e.chains))!;
    const stunned = all.find((u) => held(u) && u !== chained)!;
    expect(tappable(s.units).map((t) => [t.unit.uid, t.need]).sort()).toEqual([[chained.uid, CHAINED_TAPS], [stunned.uid, TAPS_TO_FREE]].sort());
    tap(s, stunned, TAPS_TO_FREE);
    step(s);
    expect(held(stunned)).toBe(false);
    tap(s, chained, CHAINED_TAPS - 1);
    step(s);
    expect(held(chained)).toBe(true);
    tap(s, chained);
    step(s);
    expect(held(chained)).toBe(false);
  });
  it("leaves one of two to fight, and does not bother with a single one", () => {
    const s = battleState(7);
    const b = hand(s, "two_of_them");
    const [one, other] = [post(s, 240, 310), post(s, 120, 420)];
    makes(s, b, "two_of_them");
    until(s, () => held(one) || held(other), 60);
    until(s, () => !b.bossMove, 100);
    expect([one, other].filter(held)).toHaveLength(1);
    const alone = battleState(7);
    const c = hand(alone, "two_of_them");
    post(alone, 240, 310);
    for (let i = 0; i < 200; i++) step(alone);
    expect(c.bossMove).toBeUndefined();
  });
});

describe("The Cracked Seal", () => {
  it("lets imps out until ten taps have shut the rift", () => {
    const s = battleState(9);
    const b = hand(s, "cracked_seal");
    post(s, 240, 420);
    makes(s, b, "cracked_seal");
    until(s, () => s.units.some((u) => u.defId === "rift_imp"), 200);
    const [t] = tappable(s.units);
    expect(t).toMatchObject({ unit: b, use: "shut", need: RIFT_TAPS, at: b.bossMove!.spots![0] });
    tap(s, b, RIFT_TAPS - 1);
    expect(b.bossMove!.over).toBeUndefined();
    tap(s, b);
    expect(b.bossMove!.over?.how).toBe("missed");
    expect(b.struggle).toBeUndefined();
  });
  it("flies out of his hand if it hurts enough", () => {
    const s = battleState(9);
    const b = hand(s, "cracked_seal");
    post(s, 240, 420);
    makes(s, b, "cracked_seal");
    until(s, () => b.bossMove!.t > RIFT_OPEN + 2, 60);
    b.hp -= b.maxHp * 0.2;
    step(s);
    expect(b.bossMove!.over?.how).toBe("hurt");
  });
  it("opens where the band is not, and inside the walls", () => {
    for (const x of [90, 240, 390]) {
      const s = battleState(9);
      const b = hand(s, "cracked_seal", x);
      const u = post(s, x + (x > 240 ? -70 : 70), 236);
      makes(s, b, "cracked_seal");
      const spot = b.bossMove!.spots![0];
      expect(Math.hypot(spot.x - u.pos.x, spot.y - u.pos.y)).toBeGreaterThan(48);
      expect(spot.x).toBeGreaterThanOrEqual(52);
      expect(spot.x).toBeLessThanOrEqual(428);
    }
  });
});

describe("Cloak of Fire", () => {
  it("drags them in, but nobody who has leapt clear", () => {
    const s = battleState(11);
    const b = hand(s, "cloak_of_fire");
    const [one, other] = [post(s, 240, 370), post(s, 370, 300)];
    makes(s, b, "cloak_of_fire");
    const off = (u: Unit) => Math.hypot(u.pos.x - b.pos.x, u.pos.y - b.pos.y);
    const [was, too] = [off(one), off(other)];
    until(s, () => b.bossMove!.t > WHIRL_GOES + 24, 80);
    expect(off(one)).toBeLessThan(was - 40);
    expect(off(other)).toBeLessThan(too - 40);
    until(s, () => tappable(s.units).some((t) => t.unit === one && t.use === "leap"), 60);
    tap(s, one);
    until(s, () => !one.thrown, 40);
    const clear = off(one);
    step(s);
    step(s);
    expect(off(one)).toBeCloseTo(clear, 0);
    expect(off(other)).toBeLessThan(too - 60);
  });
});

describe("the King's Hand", () => {
  it("is quick: whoever is far off has him there in a blink, and it costs him no breath", () => {
    const s = battleState(3);
    const b = hand(s, "two_of_them");
    const one = post(s, 240, 560);
    b.demon!.turn = 0;
    b.moveSpeed = 100;
    const rest = b.rare!.rest;
    until(s, () => b.bossMove?.id === "blur", 40);
    until(s, () => !b.bossMove, 20);
    expect(Math.hypot(b.pos.x - one.pos.x, b.pos.y - one.pos.y)).toBeLessThan(70);
    expect(b.rare!.rest).toBeLessThanOrEqual(rest);
    expect(b.rare!.used.blur).toBeUndefined();
  });
  it("cannot be stunned, and is nobody's card", () => {
    const s = battleState(3);
    const b = hand(s, "cuts");
    applyEffect(b, makeEffect("stun", { source: "x", durationSec: 3 }));
    applyEffect(b, makeEffect("slow", { source: "x", durationSec: 3, magnitude: 0.5 }));
    expect(b.effects).toEqual([]);
    expect(RIFT_IDS.has("kings_hand")).toBe(true);
    expect(DECKABLE_UNIT_IDS).not.toContain("kings_hand");
  });

  const yard = (seed: number, deck: string[], taps: boolean) => {
    const mc = new MatchController(seed, deck, [], { mode: "depths", dungeonId: "yard", floor: 1, isBoss: true, suppressQuestRare: true, tier: "elite", unitLevels: Object.fromEntries(deck.map((d) => [d, 88])) });
    deck.forEach((d, i) => mc.deploy("player", d, { x: 90 + i * 100, y: 600 }));
    const finger = taps ? tapper() : null;
    let first: Unit | undefined;
    const enemies = new Set<string>();
    for (let i = 0; i < 7000 && !["victory", "defeat", "draw"].includes(mc.phase); i++) {
      finger?.look(mc);
      mc.tick();
      first ??= mc.state.units.find((u) => u.defId === "kings_hand");
      for (const u of mc.state.units) if (u.team === "enemy") enemies.add(u.defId);
    }
    return { mc, first: first!, enemies, taps: finger?.count };
  };
  it("waits in the yard by himself, fights like a rare, and the same taps make the same fight", () => {
    const deck = ["knight", "aegis_knight", "healer", "fire_mage"];
    const [a, b] = [yard(41, deck, true), yard(41, deck, true)];
    expect(digest(a.mc.state)).toEqual(digest(b.mc.state));
    expect(a.first.rare).toBeDefined();
    expect(a.first.bossTier).toBeUndefined();
    expect([...a.enemies].sort()).toEqual(["kings_hand", "rift_imp"]);
    expect(a.taps!.block).toBeGreaterThan(0);
    expect(["victory", "defeat"]).toContain(a.mc.phase);
  });
});

// (Nothing ticks once it is decided, so the effects themselves never run out.)
describe("whoever is held when the last of them falls", () => {
  const seen = (by: string, held: Parameters<typeof makeEffect>[0], more: object) => {
    const s = battleState(5);
    const boss = place(s, by, "enemy", 240, 230);
    sendAsRare(boss, "elite");
    const prey = place(s, "knight", "player", 240, 330);
    applyEffect(prey, makeEffect(held, { source: boss.uid, durationSec: 5, taps: true, ...more }));
    return [false, true].map((over) => {
      if (over) boss.state = "dead";
      observeRares(s.units, 1, 1.6, !over, 100, 0, over);
      // (What breaks or sinks back is gone in a moment.)
      if (over) observeRares(s.units, 2, 1.6, false, 100, 0, over);
      const stands = rareStanding({} as never, 1, s.units, 0, 1, { x0: 0, y0: 90, x1: 480 }).length;
      return stands + (rareTint(prey, undefined, 0) ? 1 : 0);
    });
  };

  it.each([
    ["the chains of the King's Hand", "kings_hand", "stun", { chains: true }],
    ["a snare", "lich", "snare", {}],
    ["the hands of the Lich", "lich", "stun", {}],
    ["the ice of the Archmage", "archmage", "stun", {}],
  ] as const)("is let go: %s", (_, by, held, more) => {
    const [during, after] = seen(by, held, more);
    expect(during).toBeGreaterThan(0);
    expect(after).toBe(0);
  });
});
