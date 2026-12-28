// The player's finger against all nine bosses and all nine rares (engine/Taps): whatever of
// theirs takes hold of a unit for longer than a moment, eight taps get it loose; out of
// whatever they mark it leaps. (Taps themselves: taps.test.ts, on the Dire Alpha.)
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { stepArrivals } from "@/engine/Arrivals";
import { inMark, itself, marksOf, threatTo } from "@/engine/BossMoves";
import { sendAsRare } from "@/engine/kits/rares";
import { MatchController } from "@/engine/MatchController";
import { gripOn, TAPS_TO_FREE, tapUse } from "@/engine/Taps";
import { DUNGEON_IDS, getDungeon, monsterLevelFor } from "@/data/dungeons";
import type { FloorMark, RareMoveId, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, place } from "./helpers";
import { gearFor } from "./sweepKit";
import { tapper } from "./tapper";

const step = (s: SimState) => {
  stepArrivals(s);
  stepSimulation(s);
};
const until = (s: SimState, done: () => boolean, most = 900) => {
  let n = 0;
  while (!done() && n++ < most) step(s);
  expect(done()).toBe(true);
  return n;
};
const tap = (s: SimState, u: Unit) => {
  s.pendingTaps.push(u.uid);
  step(s);
};
const byUid = (s: SimState) => new Map(s.units.map((u) => [u.uid, u]));
const grip = (s: SimState, u: Unit) => gripOn(u, byUid(s));
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number, id = "warrior"): Unit => {
  const u = place(s, id, "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0.001;
  u.hp = u.maxHp = 100000;
  return u;
};
const boss = (s: SimState, id: string, more: Partial<Unit> = {}): Unit =>
  Object.assign(place(s, id, "enemy", 240, 260), { hp: 5000, maxHp: 5000, moveSpeed: 0, damage: 10 }, more);
/** A rare with only this one of its moves. */
const rare = (s: SimState, id: string, only: RareMoveId | null, more: Partial<Unit> = {}): Unit => {
  const u = place(s, id, "enemy", 240, 260);
  sendAsRare(u, "normal");
  u.hp = u.maxHp = 10000;
  u.damage = u.rare!.blow = 20;
  u.rare!.speed = u.moveSpeed = 0;
  u.attackCooldown = u.abilityCooldown = u.curseCooldown = u.renewCooldown = u.blinkCooldown = 1e9;
  u.ultChargeMax = 0;
  u.rare!.rest = 0;
  u.rare!.waits = new Proxy({} as Partial<Record<RareMoveId, number>>, { get: (o, k) => (k in o ? o[k as RareMoveId] : k === only ? 0 : 1e9) });
  return Object.assign(u, more);
};

const HOLDS: [what: string, by: "held" | "tied" | "stuck", (s: SimState) => Unit][] = [
  ["the Abomination's hook", "held", (s) => boss(s, "abomination")],
  ["the Elder Treant's cage", "held", (s) => boss(s, "elder_treant")],
  ["the Bandit King's arm", "held", (s) => boss(s, "bandit_king", { bossTier: "elite", bossPhase: 2, hp: 2000, abilityCooldown: 1e9, king: { turns: 0, price: 1e9, rest: 0, hurt: {} } })],
  ["the Slime's belly", "held", (s) => rare(s, "slime", "swallow")],
  ["the Penitent's chains", "held", (s) => rare(s, "penitent", "chains_of_guilt")],
  ["the Wildheart's roots", "tied", (s) => rare(s, "wildheart", "sapping_roots", { hp: 5000 })],
  ["the Lich's snare", "stuck", (s) => rare(s, "lich", "ring_of_dead")],
  ["dead hands", "stuck", (s) => rare(s, "lich", "grave_hands")],
  ["the Apex Beast's quake", "stuck", (s) => rare(s, "apex_beast", "quake")],
  ["the Archmage's clock", "stuck", (s) => rare(s, "archmage", "time_stop")],
  ["being a sheep", "stuck", (s) => rare(s, "archmage", null, { abilityCooldown: 0 })],
  ["the Automaton's fist", "stuck", (s) => rare(s, "ancient_automaton", "rocket_fist")],
  ["changing places", "stuck", (s) => rare(s, "eclipse_herald", "trading_places")],
];

describe.each(HOLDS)("out of %s", (_, kind, send) => {
  /** Somebody in his grip, just taken. */
  const caught = () => {
    const s = battleState(3);
    const b = send(s);
    const us = [post(s, 240, 330), post(s, 200, 480, "archer")];
    until(s, () => us.some((u) => grip(s, u)), 3000);
    return { s, b, u: us.find((x) => grip(s, x))! };
  };

  it("eight taps, and seven are not enough", () => {
    const { s, b, u } = caught();
    expect(grip(s, u)!.kind).toBe(kind);
    const n = until(s, () => tapUse(u, marksOf(s.units), byUid(s)) === "free", 30);
    expect(n).toBeLessThan(30);
    for (let i = 1; i < TAPS_TO_FREE; i++) {
      tap(s, u);
      expect(u.struggle).toEqual({ taps: i, need: TAPS_TO_FREE });
      expect(grip(s, u)).not.toBeNull();
    }
    tap(s, u);
    expect(grip(s, u)).toBeNull();
    expect(u.thrown?.leap).toBe(true);
    until(s, () => !u.thrown, 12);
    // It stays out: he has to do the whole thing again.
    for (let i = 0; i < 6; i++) {
      expect([u.heldBy, u.tiedTo, u.struggle, u.eaten || undefined]).toEqual([undefined, undefined, undefined, undefined]);
      expect(u.effects.some((e) => e.taps)).toBe(false);
      step(s);
    }
    expect(b.state).not.toBe("dead");
  });

  it("left alone, it holds long enough for eight", () => {
    const { s, u } = caught();
    expect(until(s, () => !grip(s, u))).toBeGreaterThanOrEqual(secToTicks(1.9));
    expect(u.state).not.toBe("dead");
  });
});

describe("whoever is let go", () => {
  it("was not all he had: the Penitent keeps the other one", () => {
    const s = battleState(3);
    const b = rare(s, "penitent", "chains_of_guilt");
    const us = [post(s, 180, 400), post(s, 300, 400)];
    until(s, () => us.every((u) => u.heldBy === b.uid));
    for (let i = 0; i < TAPS_TO_FREE; i++) tap(s, us[0]);
    expect(us[0].heldBy).toBeUndefined();
    expect(us[1].heldBy).toBe(b.uid);
  });

  it("no longer feeds the Wildheart, the other one does", () => {
    const s = battleState(3);
    const b = rare(s, "wildheart", "sapping_roots", { hp: 5000 });
    const us = [post(s, 180, 400), post(s, 300, 400)];
    until(s, () => us.every((u) => u.tiedTo === b.uid));
    for (let i = 0; i < TAPS_TO_FREE; i++) tap(s, us[0]);
    const [a, o] = us.map((u) => u.hp);
    until(s, () => us[1].hp < o, 60);
    expect(us[0].hp).toBe(a);
  });

  it("leaves the hook to fly home by itself, and he is done with it sooner", () => {
    const [tapped, not] = [true, false].map((taps) => {
      const s = battleState(3);
      const b = boss(s, "abomination");
      const u = post(s, 240, 560);
      until(s, () => u.heldBy === b.uid);
      for (let i = 0; taps && i < TAPS_TO_FREE; i++) tap(s, u);
      if (taps) expect(b.bossMove!.over?.how).toBe("hurt");
      return until(s, () => !b.bossMove) + (taps ? TAPS_TO_FREE : 0);
    });
    expect(tapped).toBeLessThan(not);
  });
});

describe("in the air", () => {
  it("nothing that lands under it hurts it: the Bloater's flop", () => {
    const s = battleState(3);
    const b = boss(s, "bloater", { bossTier: "elite", damage: 100, attackCooldown: 1e9 });
    const u = post(s, 240, 420);
    until(s, () => marksOf(s.units).length > 0);
    // At the last moment.
    until(s, () => marksOf(s.units)[0].at - marksOf(s.units)[0].t <= 3, 80);
    const { hp } = u;
    expect(tapUse(u, marksOf(s.units), byUid(s))).toBe("leap");
    tap(s, u);
    until(s, () => !u.thrown, 12);
    expect(b.bossMove).toBeDefined();
    expect(u.hp).toBe(hp);
  });

  it("goes over the Automaton's beam, not away from it", () => {
    const s = battleState(3);
    const b = rare(s, "ancient_automaton", "sweeping_beam");
    const u = post(s, 240, 420);
    until(s, () => tapUse(u, marksOf(s.units), byUid(s)) === "leap");
    // Let it come close.
    const near = () => marksOf(s.units).find((m) => m.kind === "sweep")!;
    const m = near();
    expect(Math.abs(m.sweeps!)).toBe(1);
    tap(s, u);
    const to = u.thrown!.to;
    const turned = Math.atan2(to.y - b.pos.y, to.x - b.pos.x) - Math.atan2(420 - b.pos.y, 240 - b.pos.x);
    expect(Math.sign(turned)).toBe(-m.sweeps!);
    expect(inMark(m, to)).toBe(false);
  });
});

describe.each(DUNGEON_IDS.flatMap((d) => [[d, "boss"], [d, "rare"]] as const))("a whole fight on Elite: %s, the %s", (dungeonId, who) => {
  const deck = ["knight", "berserker", "fire_mage", "healer"];
  const play = (each: (mc: MatchController) => void) => {
    const level = Math.min(99, monsterLevelFor(getDungeon(dungeonId), "fodder", "elite") + 3);
    const mc = new MatchController(5, deck, [], {
      mode: "depths", dungeonId, tier: "elite",
      ...(who === "boss" ? { floor: 5, isBoss: true, suppressQuestRare: true } : { floor: 4, isBoss: false, encounter: "rare_spawn" as const }),
      unitLevels: Object.fromEntries(deck.map((u) => [u, level])), itemLoadouts: gearFor(deck, "leg2"),
    });
    deck.forEach((u, i) => mc.deploy("player", u, { x: 90 + i * 100, y: 620 }));
    for (let n = 0; n < 6000 && !["victory", "defeat", "draw"].includes(mc.phase); n++) {
      each(mc);
      mc.tick();
    }
    return mc;
  };

  it("there is something to tap, a leap ends outside, and the same taps make the same fight", () => {
    const finger = tapper();
    const into: string[] = [];
    let tapped: { u: Unit; m: FloorMark } | null = null;
    const first = play((mc) => {
      // (Half the room takes two; and one that follows somebody comes after him.)
      if (tapped?.u.thrown?.leap && !tapped.m.but && !tapped.m.follows && inMark(tapped.m, tapped.u.thrown.to)) into.push(itself(tapped.m));
      tapped = null;
      const was = finger.count.leap;
      finger.look(mc);
      if (finger.count.leap === was) return;
      const u = byUid(mc.state).get(mc.state.pendingTaps[mc.state.pendingTaps.length - 1])!;
      tapped = { u, m: threatTo(u, marksOf(mc.state.units), true)! };
    });
    expect(into).toEqual([]);
    expect(finger.count.free + finger.count.leap).toBeGreaterThan(0);
    const { taps } = first.getReplay();
    let i = 0;
    const again = play((mc) => {
      while (taps![i]?.tick === mc.state.tick) expect(mc.tapUnit(taps![i++].uid)).not.toBeNull();
    });
    expect(digest(again.state)).toBe(digest(first.state));
  });
});
