// Who comes out of a treasure room's chests (engine/RoomGuests): the mimic and its five
// moves, the goblin who runs, and that the room goes on afterwards.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { inMark, isAirborne, marksOf, NOTICE } from "@/engine/BossMoves";
import { tappable, TAPS_TO_FREE } from "@/engine/Taps";
import { MatchController } from "@/engine/MatchController";
import { makeRare } from "@/engine/kits/rares/moves";
import * as B from "@/engine/kits/rares/beats";
import { WAY_Y } from "@/engine/kits/treasureGoblin";
import { applyEffect, hasEffect, makeEffect } from "@/engine/StatusEffectSystem";
import type { RoomSecret } from "@/data/roomSecrets";
import type { RareMoveId, Unit } from "@/types";
import { dist } from "@/utils/math";
import { battleState, digest, place } from "./helpers";

const CHESTS = [{ x: 128, y: 328.8 }, { x: 240, y: 316.8 }, { x: 352, y: 328.8 }];
const DECK = ["knight", "archer", "berserker", "healer"];
const room = (secret: RoomSecret | null, seed = 3, tier: "normal" | "hard" | "elite" = "normal", deck = DECK) => {
  const c = new MatchController(seed, deck, [], { mode: "depths", dungeonId: "depths", floor: 3, isBoss: false, tier, encounter: "treasure_room", secret, unitLevels: Object.fromEntries(deck.map((d) => [d, 12])) });
  c.state.units.forEach((u, i) => (u.pos = { x: 180 + i * 40, y: 400 }));
  return c;
};
const played = (c: MatchController, most = 6000) => {
  let n = 0;
  while (!c.guestNow()?.fate && c.phase === "battle" && n++ < most) c.tick();
  return c.guestNow()?.fate ?? null;
};
const guest = (c: MatchController): Unit => c.state.units.find((u) => u.uid === c.guestNow()!.uid)!;

describe("a treasure room", () => {
  it("is quiet until the wrong chest is tapped, and nothing comes out of an honest one", () => {
    const c = room({ kind: "mimic", chest: 2 });
    for (let i = 0; i < 100; i++) c.tick();
    expect(c.state.units.every((u) => u.team === "player")).toBe(true);
    const honest = room(null);
    honest.letOutGuest(CHESTS, "silver");
    expect(honest.guestNow()).toBeNull();
  });

  it("the mimic killed, the room goes on: no floor is won or lost by it", () => {
    const c = room({ kind: "mimic", chest: 2 });
    c.letOutGuest(CHESTS, "gold");
    expect(guest(c).rare!.suit).toBe("gold");
    guest(c).hp = 1;
    expect(played(c)).toBe("slain");
    expect(c.phase).toBe("battle");
    // It comes out once.
    c.guestGone();
    c.letOutGuest(CHESTS, "gold");
    expect(c.guestNow()).toBeNull();
  });

  it("the whole warband down, the run is over as anywhere else", () => {
    const c = room({ kind: "mimic", chest: 0 });
    c.letOutGuest(CHESTS, "silver");
    for (const u of c.state.units) if (u.team === "player") u.hp = 1;
    guest(c).hp = guest(c).maxHp = 1e6;
    expect(played(c)).toBeNull();
    expect(c.phase).toBe("defeat");
  });

  it.each(["mimic", "goblin"] as const)("%s: same seed, same fight", (kind) => {
    const end = () => {
      const c = room({ kind, chest: 1, way: "w" }, 11, "elite");
      c.letOutGuest(CHESTS, "gold");
      played(c);
      return digest(c.state);
    };
    expect(end()).toEqual(end());
  });
});

describe("the treasure goblin", () => {
  it("cannot be touched until he is out of the chest, and never hits anybody", () => {
    const c = room({ kind: "goblin", chest: 1, way: "e" });
    c.letOutGuest(CHESTS, "gold");
    const g = guest(c);
    const hp = c.state.units.filter((u) => u.team === "player").map((u) => u.hp);
    for (let i = 0; i < B.POP_LANDS; i++) c.tick();
    expect(g.hp).toBe(g.maxHp);
    played(c);
    expect(c.state.units.filter((u) => u.team === "player").map((u) => u.hp)).toEqual(hp);
  });

  it.each(["w", "e"] as const)("left alone he is out by the way to the %s, and gone", (way) => {
    const c = room({ kind: "goblin", chest: 1, way });
    c.letOutGuest(CHESTS, "gold");
    const g = guest(c);
    g.hp = g.maxHp = 1e6;
    expect(played(c)).toBe("fled");
    expect(Math.abs(g.pos.y - WAY_Y)).toBeLessThan(2);
    expect(g.pos.x > 240 ? "e" : "w").toBe(way);
    expect(g.eaten).toBe(true);
    expect(c.phase).toBe("battle");
  });

  it("brought down on the way he is caught", () => {
    const c = room({ kind: "goblin", chest: 1, way: "w" });
    c.letOutGuest(CHESTS, "gold");
    guest(c).hp = 1;
    expect(played(c)).toBe("caught");
    expect(guest(c).eaten).toBeFalsy();
  });

  it("no spell holds him for good", () => {
    const c = room({ kind: "goblin", chest: 1, way: "e" });
    c.letOutGuest(CHESTS, "gold");
    const g = guest(c);
    g.hp = g.maxHp = 1e6;
    let n = 0;
    while (!c.guestNow()?.fate && n++ < 1200) {
      applyEffect(g, makeEffect("stun", { source: "x", durationSec: 1 }));
      c.tick();
    }
    expect(c.guestNow()?.fate).toBe("fled");
  });
});

// --- tapped loose (engine/Taps) ------------------------------------------------------------
describe("the mimic and the player's finger", () => {
  const tapsOn = (s: SimState, u: Unit, n: number): void => {
    for (let i = 0; i < n; i++) {
      s.pendingTaps.push(u.uid);
      step(s);
    }
  };

  it("eight taps pull somebody off its tongue, unbitten, and leave time to", () => {
    const s = battleState(1);
    const m = mimic(s, "tongue_lash", "normal");
    const u = post(s, 240, 560);
    for (let n = 0; n < 200 && u.heldBy !== m.uid; n++) step(s);
    expect(u.heldBy).toBe(m.uid);
    expect(B.TONGUE_HAULS).toBeGreaterThanOrEqual(36);
    const { hp } = u;
    tapsOn(s, u, TAPS_TO_FREE - 1);
    expect(u.heldBy).toBe(m.uid);
    tapsOn(s, u, 1);
    expect(u.heldBy).toBeUndefined();
    expect(m.bossMove?.over?.how).toBe("hurt");
    step(s, B.TONGUE_LETS_GO + 2);
    expect(m.bossMove).toBeUndefined();
    expect(u.hp).toBe(hp);
  });

  it("whoever is on the way to its mouth can be tapped out of its hand, and it takes the next", () => {
    const s = battleState(1);
    const m = mimic(s, "too_many_arms");
    const us = [170, 240, 310].map((x) => post(s, x, 370));
    for (const u of us) u.damage = 0;
    const held = (): Unit | undefined => us.find((u) => u.heldBy === m.uid);
    const eaten: string[] = [];
    for (let k = 0; k < 3; k++) {
      for (let n = 0; n < 300 && !held(); n++) step(s);
      const u = held()!;
      eaten.push(u.uid);
      const { hp } = u;
      tapsOn(s, u, TAPS_TO_FREE);
      expect(u.heldBy).toBeUndefined();
      expect(u.hp).toBe(hp);
    }
    expect(new Set(eaten).size).toBe(3);
    step(s, 3);
    expect(m.bossMove?.over).toBeTruthy();
  });

  it("they leap out of all it marks on the floor, and on Hard notice later by themselves", () => {
    for (const [id, tier, late] of [["coin_spit", "normal", NOTICE.normal], ["coin_spit", "hard", NOTICE.hard], ["too_many_arms", "elite", NOTICE.elite]] as const) {
      const s = battleState(1);
      mimic(s, id, tier);
      const u = post(s, 240, 400);
      for (let n = 0; n < 200 && marksOf(s.units).length === 0; n++) step(s);
      expect(marksOf(s.units)[0].notice).toBe(late);
      expect(tappable(s.units).map((t) => t.use)).toEqual(["leap"]);
      const { hp } = u;
      tapsOn(s, u, 1);
      expect(u.thrown?.leap).toBe(true);
      while (marksOf(s.units).length > 0) step(s);
      step(s, 3);
      expect(u.hp).toBe(hp);
    }
  });
});

// --- the mimic's moves, one at a time ------------------------------------------------------

const step = (s: SimState, n = 1) => {
  for (let i = 0; i < n; i++) stepSimulation(s);
};
const mimic = (s: SimState, only: RareMoveId, tier: "normal" | "hard" | "elite" = "elite"): Unit => {
  const u = place(s, "mimic", "enemy", 240, 300);
  u.hp = u.maxHp = 10000;
  u.damage = 20;
  u.rare = makeRare(tier, 20, 0);
  u.rare.rest = 0;
  u.moveSpeed = 0;
  u.attackCooldown = 1e9;
  u.rare.waits = new Proxy({} as Partial<Record<RareMoveId, number>>, { get: (o, k) => (k in o ? o[k as RareMoveId] : k === only ? 0 : 1e9) });
  return u;
};
const post = (s: SimState, x: number, y: number): Unit => {
  const u = place(s, "warrior", "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0.001;
  u.hp = u.maxHp = 100000;
  return u;
};
const begins = (s: SimState, m: Unit, id: RareMoveId) => {
  let n = 0;
  while (m.bossMove?.id !== id && n++ < 200) step(s);
  expect(m.bossMove?.id).toBe(id);
};
const stun = (u: Unit) => applyEffect(u, makeEffect("stun", { source: "x", durationSec: 1 }));

describe("the mimic", () => {
  it("Tongue Lash: the farthest on the line is hauled into its teeth; off the line, nobody", () => {
    const s = battleState(1);
    const m = mimic(s, "tongue_lash", "normal");
    const [near, far] = [post(s, 240, 380), post(s, 250, 560)];
    begins(s, m, "tongue_lash");
    expect(m.bossMove!.wants).toBe(far.uid);
    step(s, B.TONGUE_GOES + B.TONGUE_OUT + 1);
    expect(far.heldBy).toBe(m.uid);
    step(s, B.TONGUE_HAULS + 1);
    expect(far.heldBy).toBeUndefined();
    expect(far.hp).toBeLessThan(100000);
    expect(near.hp).toBe(100000);
    expect(dist(far.pos, m.pos)).toBeLessThan(110);

    const s2 = battleState(1);
    const m2 = mimic(s2, "tongue_lash", "normal");
    const quick = post(s2, 240, 560);
    begins(s2, m2, "tongue_lash");
    quick.pos = { x: 400, y: 420 };
    step(s2, B.TONGUE_GOES + B.TONGUE_OUT + 1);
    expect(m2.bossMove?.over?.how).toBe("missed");
    expect(quick.hp).toBe(100000);
  });

  it("Snap Shut: hardly anything gets through the lid, more than ever once it hangs open", () => {
    const s = battleState(1);
    const m = mimic(s, "snap_shut", "normal");
    const by = post(s, 240, 350);
    begins(s, m, "snap_shut");
    const hit = () => {
      const before = m.hp;
      by.attackCooldown = 0;
      step(s, 1);
      by.attackCooldown = 1e9;
      return before - m.hp;
    };
    step(s, B.SHUT_CLOSES + 2);
    const lid = hit();
    step(s, B.SHUT_BURSTS - m.bossMove!.t + 1);
    expect(by.hp).toBeLessThan(100000);
    // (Back beside it.)
    by.thrown = undefined;
    by.pos = { x: 240, y: 350 };
    const open = hit();
    expect(lid).toBeGreaterThan(0);
    expect(open).toBeGreaterThan(lid * 6);
  });

  it("Coin Spit: whoever is in the fan, and nobody else", () => {
    const s = battleState(1);
    const m = mimic(s, "coin_spit", "normal");
    const [a, b, out] = [post(s, 240, 440), post(s, 265, 470), post(s, 60, 300)];
    begins(s, m, "coin_spit");
    const { mark } = m.bossMove!;
    step(s, B.COINS_FLY + 1);
    for (const u of [a, b, out]) expect(u.hp < 100000).toBe(inMark({ ...mark! }, u.pos));
    expect(a.hp).toBeLessThan(100000);
    expect(out.hp).toBe(100000);
  });

  it("Spider Crawl is for Hard and Elite, and ends on top of the weakest", () => {
    const plain = battleState(1);
    const tame = mimic(plain, "spider_crawl", "normal");
    post(plain, 240, 440);
    step(plain, 300);
    expect(tame.bossMove).toBeUndefined();

    const s = battleState(1);
    const m = mimic(s, "spider_crawl", "hard");
    const [strong, weak] = [post(s, 200, 420), post(s, 320, 520)];
    weak.hp = weak.maxHp = 5000;
    begins(s, m, "spider_crawl");
    let far = 0;
    let at = { ...m.pos };
    while (m.bossMove!.t < B.CRAWL_LEAPS) {
      step(s);
      expect(isAirborne(m)).toBe(true);
      far += dist(at, m.pos);
      at = { ...m.pos };
      expect(m.pos.x).toBeGreaterThanOrEqual(39);
      expect(m.pos.x).toBeLessThanOrEqual(441);
    }
    expect(far).toBeGreaterThan(600);
    step(s, B.CRAWL_LANDS - B.CRAWL_LEAPS + 1);
    expect(dist(m.pos, weak.pos)).toBeLessThan(40);
    expect(weak.hp).toBeLessThan(5000);
    expect(strong.hp).toBe(100000);
  });

  describe("Too Many Arms (Elite's)", () => {
    /** Four caught, and it has not begun to eat. */
    const four = () => {
      const s = battleState(1);
      const m = mimic(s, "too_many_arms");
      const all = [post(s, 180, 330), post(s, 300, 330), post(s, 220, 400), post(s, 270, 400)];
      begins(s, m, "too_many_arms");
      step(s, B.ARMS_BURST + B.ARMS_HAUL + 2);
      return { s, m, all };
    };

    it("four are held, can fight, and are let go when it hurts", () => {
      const { s, m, all } = four();
      expect([...m.bossMove!.ties!].sort()).toEqual(all.map((u) => u.uid).sort());
      for (const u of all) {
        expect(hasEffect(u, "snare")).toBe(true);
        expect(dist(u.pos, m.pos)).toBeLessThan(60);
      }
      // They still can.
      const before = m.hp;
      for (const u of all) u.attackCooldown = 0;
      step(s, 2);
      expect(m.hp).toBeLessThan(before);
      m.hp -= m.maxHp * 0.12;
      step(s, 2);
      expect(m.bossMove?.over?.how).toBe("hurt");
      for (const u of all) expect(hasEffect(u, "snare")).toBe(false);
    });

    it("the left ones hang in its left arms, the right ones in its right", () => {
      const { s, m } = four();
      const xs = m.bossMove!.ties!.map((uid) => s.units.find((u) => u.uid === uid)!.pos.x);
      expect(xs).toEqual([...xs].sort((a, b) => a - b));
      expect(xs[1]).toBeLessThan(m.pos.x);
      expect(xs[2]).toBeGreaterThan(m.pos.x);
    });

    it("goes to its mouth with one after another: a bite each, and out again", () => {
      const { s, m, all } = four();
      const eaten: string[] = [];
      let most = 0;
      for (let n = 0; n < B.ARMS_MOST && !m.bossMove?.over; n++) {
        const held = all.filter((u) => u.heldBy === m.uid);
        most = Math.max(most, held.length);
        if (held[0] && held[0].uid !== eaten[eaten.length - 1]) eaten.push(held[0].uid);
        step(s);
      }
      expect(most).toBe(1);
      expect([...eaten].sort()).toEqual(all.map((u) => u.uid).sort());
      expect(m.bossMove!.struck).toEqual(eaten);
      expect(m.bossMove!.over!.how).toBe("fed");
      const [first, ...rest] = all.map((u) => u.maxHp - u.hp);
      expect(first).toBeGreaterThan(0);
      for (const hurt of rest) expect(hurt).toBe(first);
      step(s, 12);
      for (const u of all) {
        expect(u.heldBy).toBeUndefined();
        expect(hasEffect(u, "snare")).toBe(false);
      }
    });

    it("has only as many bites as it has caught", () => {
      const s = battleState(1);
      const m = mimic(s, "too_many_arms");
      const two = [post(s, 190, 340), post(s, 290, 340)];
      begins(s, m, "too_many_arms");
      for (let n = 0; n < B.ARMS_MOST && !m.bossMove?.over; n++) step(s);
      expect([...m.bossMove!.struck!].sort()).toEqual(two.map((u) => u.uid).sort());
    });

    it("whoever is at its mouth comes down from there when it dies, and not for a stun", () => {
      {
        const { s, m, all } = four();
        while (!all.some((u) => u.heldBy)) step(s);
        step(s, B.MEAL_UP + 1);
        const prey = all.find((u) => u.heldBy)!;
        stun(m);
        step(s, 1);
        expect(prey.heldBy).toBe(m.uid);
        m.hp = 1;
        for (const u of all) u.attackCooldown = 0;
        step(s, 3);
        expect(prey.heldBy).toBeUndefined();
        expect(prey.thrown?.high).toBeGreaterThan(0);
        // (That was the last of them: the fight stops there, and the scene lands him.)
        for (const u of all) expect(hasEffect(u, "snare")).toBe(false);
      }
    });
  });

  it.each(["tongue_lash", "snap_shut", "coin_spit", "spider_crawl", "too_many_arms"] as const)("%s: no stun stops it as it winds up", (id) => {
    const s = battleState(1);
    const m = mimic(s, id);
    post(s, 240, id === "tongue_lash" ? 480 : 360);
    begins(s, m, id);
    step(s, 3);
    stun(m);
    step(s, 1);
    expect(m.bossMove?.id).toBe(id);
  });
});

describe("the room round them", () => {
  it("the warband goes round the shut chests, and the room is clear when it is over", () => {
    const c = room({ kind: "mimic", chest: 1 });
    c.letOutGuest(CHESTS, "gold");
    expect(c.state.posts).toHaveLength(2);
    played(c);
    c.guestGone();
    expect(c.state.posts).toBeUndefined();
    expect(c.guestNow()).toBeNull();
  });

  it("the goblin's life goes by who is after him", () => {
    const life = (deck: string[]) => {
      const c = room({ kind: "goblin", chest: 1, way: "e" }, 3, "normal", deck);
      c.letOutGuest(CHESTS, "gold");
      return guest(c).maxHp;
    };
    expect(life(["knight", "archer", "berserker", "healer"])).toBeGreaterThan(life(["knight"]));
  });
});
