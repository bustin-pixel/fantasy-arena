// The nine rares' big moves (engine/kits/rares): what each one does, what stops it, and
// that a creature met anywhere else has none of it.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { stepArrivals } from "@/engine/Arrivals";
import { inMark, marksOf } from "@/engine/BossMoves";
import { getKit } from "@/engine/kits/UnitKit";
import { sendAsRare } from "@/engine/kits/rares";
import { fistAt } from "@/engine/kits/rares/automaton";
import * as B from "@/engine/kits/rares/beats";
import { applyEffect, hasEffect, isSilenced, isSnared, isStunned, makeEffect } from "@/engine/StatusEffectSystem";
import { getUnitDef } from "@/data/units";
import type { RareMoveId, Unit } from "@/types";
import { dist } from "@/utils/math";
import { battleState, digest, place } from "./helpers";

const step = (s: SimState) => {
  stepArrivals(s);
  stepSimulation(s);
};
const run = (s: SimState, n: number) => {
  for (let i = 0; i < n; i++) step(s);
};
const until = (s: SimState, done: () => boolean, most = 600) => {
  let n = 0;
  while (!done() && n < most) {
    step(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
/** Does only this one of its moves, does not walk, and hardly hits. */
const rare = (s: SimState, id: string, only?: RareMoveId, tier: "normal" | "hard" | "elite" = "normal", x = 240, y = 260): Unit => {
  const u = place(s, id, "enemy", x, y);
  sendAsRare(u, tier);
  u.hp = u.maxHp = 10000;
  u.damage = u.rare!.blow = 20;
  u.rare!.speed = u.moveSpeed = 0;
  u.attackCooldown = u.abilityCooldown = u.curseCooldown = u.renewCooldown = u.blinkCooldown = 1e9;
  u.ultChargeMax = 0;
  u.rare!.rest = 0;
  if (only) u.rare!.waits = new Proxy({} as Partial<Record<RareMoveId, number>>, { get: (o, k) => (k in o ? o[k as RareMoveId] : k === only ? 0 : 1e9) });
  return u;
};
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number, id = "warrior"): Unit => {
  const u = place(s, id, "player", x, y);
  u.attackCooldown = u.abilityCooldown = u.blinkCooldown = u.curseCooldown = u.rejuvCooldown = u.renewCooldown = 1e9;
  u.moveSpeed = 0.001;
  u.hp = u.maxHp = 100000;
  return u;
};
const doing = (b: Unit, id: string) => () => b.bossMove?.id === id;
const stun = (u: Unit, sec = 1) => applyEffect(u, makeEffect("stun", { source: "x", durationSec: sec }));
const alive = (s: SimState, id: string) => s.units.filter((u) => u.defId === id && u.state !== "dead");
const RARES = ["slime", "lich", "apex_beast", "wildheart", "archmage", "ancient_automaton", "eclipse_herald", "penitent", "silencer"];

describe("who is a rare", () => {
  it.each(RARES)("%s: nothing new anywhere else, bigger and tougher as the rare", (id) => {
    const s = battleState(1);
    const plain = place(s, id, "player", 240, 420);
    place(s, "warrior", "enemy", 240, 380).hp = 100000;
    plain.hp = plain.maxHp = 100000;
    const seen = new Set<string>();
    for (let i = 0; i < 400; i++) {
      step(s);
      if (plain.bossMove) seen.add(plain.bossMove.id);
    }
    expect([...seen]).toEqual([]);
    const s2 = battleState(1);
    const r = place(s2, id, "enemy", 240, 300);
    const hp = r.maxHp;
    sendAsRare(r, "normal");
    expect(r.maxHp).toBeGreaterThan(hp);
  });

  it.each(RARES)("%s: uses every one of its moves, in every mode, and ends the same twice", (id) => {
    const want: Record<string, RareMoveId[]> = {
      slime: ["swallow", "big_bounce", "pull_together"], lich: ["ring_of_dead", "grave_hands"], apex_beast: ["blood_rage", "quake", "three_swipes"],
      wildheart: ["open_heart", "bramble_wave", "sapping_roots"], archmage: ["call_wisps", "gravity_well", "time_stop", "meteor_rain", "four_of_him"],
      ancient_automaton: ["sweeping_beam", "overclock", "overheats", "rocket_fist"], eclipse_herald: ["sun_and_moon", "trading_places", "dark_moon", "ring_of_twilight"],
      penitent: ["call_the_fallen", "ash_feathers", "last_rites", "chains_of_guilt", "the_fall"], silencer: ["red_thread", "smoke_bomb", "shadow_doubles", "hush"],
    };
    for (const tier of ["normal", "hard", "elite"] as const) {
      const once = () => {
        const s = battleState(7);
        const dead = place(s, "heretic_zealot", "enemy", 120, 240);
        dead.hp = 0;
        dead.state = "dead";
        const r = place(s, id, "enemy", 240, 240);
        sendAsRare(r, tier);
        r.hp = r.maxHp = 4000;
        for (const [d, x] of [["warrior", 200], ["ranger", 150], ["ice_mage", 330], ["priest", 260]] as const) {
          const u = place(s, d, "player", x, d === "warrior" ? 330 : 470);
          u.hp = u.maxHp = 30000;
          if (d === "warrior") u.hp = 20000;
        }
        const seen = new Set<string>();
        for (let i = 0; i < 2400 && r.state !== "dead"; i++) {
          if (i === 300) r.hp = Math.min(r.hp, 1900);
          step(s);
          if (r.bossMove) seen.add(r.bossMove.id);
        }
        return { seen, end: digest(s) };
      };
      const a = once();
      expect([...a.seen]).toEqual(expect.arrayContaining(want[id]));
      expect(once().end).toBe(a.end);
    }
  }, 60000);
});

describe("the Slime", () => {
  it("swallows whoever is closest, and spits him out when it is hurt enough", () => {
    const s = battleState(1);
    const b = rare(s, "slime", "swallow");
    const near = post(s, 240, 330);
    const far = post(s, 100, 470, "ranger");
    until(s, () => b.bossMove?.preyUid === near.uid);
    const had = near.hp;
    run(s, B.ACID_EVERY + 1);
    expect(near.hp).toBeLessThan(had);
    expect(far.hp).toBe(far.maxHp);
    expect(dist(near.pos, b.pos)).toBeLessThan(4);
    b.hp -= b.maxHp * 0.07;
    run(s, 2);
    expect(b.bossMove?.over?.how).toBe("hurt");
    until(s, () => !near.thrown);
    expect(dist(near.pos, b.pos)).toBeGreaterThan(80);
  });
  it("lets go of him after a while by itself", () => {
    const s = battleState(1);
    const b = rare(s, "slime", "swallow");
    const near = post(s, 240, 330);
    until(s, () => b.bossMove?.preyUid === near.uid);
    until(s, () => !b.bossMove, B.BELLY_HOLDS + 40);
    expect(near.state).not.toBe("dead");
  });
  it("bounces three times, each with a mark that lights up first", () => {
    const s = battleState(1);
    const b = rare(s, "slime", "big_bounce");
    const p = post(s, 240, 420);
    const hits: number[] = [];
    until(s, doing(b, "big_bounce"));
    let hp = p.hp;
    let marks = 0;
    while (b.bossMove?.id === "big_bounce") {
      if (marksOf(s.units).length > 0) marks++;
      step(s);
      if (p.hp < hp) hits.push(s.tick);
      hp = p.hp;
    }
    expect(hits).toHaveLength(B.BOUNCES);
    expect(marks).toBeGreaterThan(30);
  });
  it("calls the small ones home: each mends it and makes it bigger; the dead ones do not", () => {
    const s = battleState(1);
    const b = rare(s, "slime", "pull_together");
    b.hp = 5000;
    b.splitsSpawned = 9;
    post(s, 60, 650);
    until(s, () => alive(s, "slime_clone").length === 3);
    const one = alive(s, "slime_clone")[0];
    one.state = "dead";
    one.hp = 0;
    until(s, () => !b.bossMove);
    expect(b.rare!.grown).toBe(2);
    expect(b.hp).toBeGreaterThanOrEqual(5000 + 2 * 500);
    expect(alive(s, "slime_clone")).toHaveLength(0);
  });
});

describe("the Lich", () => {
  it("snares everybody, and rings them with five skeletons", () => {
    const s = battleState(1);
    const b = rare(s, "lich", "ring_of_dead");
    const band = [post(s, 200, 430), post(s, 280, 430, "ranger"), post(s, 240, 480, "priest")];
    until(s, () => b.bossMove?.t === B.RING_RISES + 1);
    expect(band.every(isSnared)).toBe(true);
    step(s);
    expect(alive(s, "skeleton").filter((k) => dist(k.pos, { x: 240, y: 440 }) < 130)).toHaveLength(B.RING_BONES);
  });
  it("whoever is snared fights on where he stands", () => {
    const s = battleState(1);
    const w = place(s, "warrior", "player", 240, 400);
    const e = place(s, "ogre", "enemy", 240, 200);
    e.moveSpeed = 0;
    applyEffect(w, makeEffect("snare", { source: "x", durationSec: 2 }));
    run(s, 30);
    expect(w.pos.y).toBeCloseTo(400, 0);
    expect(isStunned(w)).toBe(false);
  });
  it("dead hands hold whoever is still in a circle", () => {
    const s = battleState(1);
    const b = rare(s, "lich", "grave_hands");
    const stays = post(s, 240, 430);
    until(s, doing(b, "grave_hands"));
    const had = stays.hp;
    expect(marksOf(s.units).length).toBeGreaterThan(0);
    until(s, () => stays.hp < had);
    expect(isStunned(stays)).toBe(true);
  });
  const falls = (smash: boolean) => {
    const s = battleState(1);
    const b = rare(s, "lich", "soul_jar");
    b.hp = 1;
    const w = place(s, "warrior", "player", 240, 300);
    w.damage = 50;
    w.hp = w.maxHp = 100000;
    until(s, doing(b, "soul_jar"));
    until(s, () => alive(s, "soul_jar").length === 1);
    if (!smash) w.damage = 0;
    else alive(s, "soul_jar")[0].hp = 1;
    return { s, b };
  };
  it("his soul in the jar: smashed in time, he is gone", () => {
    const { s, b } = falls(true);
    until(s, () => b.state === "dead", B.JAR_MOST);
    expect(alive(s, "soul_jar")).toHaveLength(0);
  });
  it("not smashed, he stands up once, with a third of his life", () => {
    const { s, b } = falls(false);
    until(s, () => !b.bossMove, 300);
    expect(b.state).not.toBe("dead");
    expect(b.hp / b.maxHp).toBeCloseTo(0.33, 1);
    expect(alive(s, "soul_jar")).toHaveLength(0);
    b.hp = 1;
    s.units.find((u) => u.defId === "warrior")!.damage = 50;
    until(s, () => b.state === "dead");
  });
});

describe("the Apex Beast", () => {
  it("rages at half its life: less damage taken, twice as fast; a stun ends it", () => {
    const s = battleState(1);
    const b = rare(s, "apex_beast", "blood_rage");
    post(s, 240, 330);
    run(s, 20);
    expect(b.rare!.rage).toBeUndefined();
    const slow = b.attackSpeed;
    b.hp = b.maxHp * 0.49;
    until(s, () => !b.bossMove && !!b.rare!.rage);
    step(s);
    expect(b.attackSpeed).toBeCloseTo(slow / 2, 5);
    expect(getKit("apex_beast")!.modifyIncomingDamage!(b, 100, b, null as never)).toBe(60);
    stun(b);
    run(s, 2);
    expect(b.rare!.rage).toBeGreaterThan(0);
    until(s, () => !b.rare!.rage && !b.bossMove, 400);
    step(s);
    expect(b.attackSpeed).toBeCloseTo(slow, 5);
  });
  it("Quake throws and dazes everybody in the circle, and nobody out of it", () => {
    const s = battleState(1);
    const b = rare(s, "apex_beast", "quake");
    const [near, far] = [post(s, 240, 330), post(s, 60, 600, "ranger")];
    until(s, doing(b, "quake"));
    until(s, () => b.bossMove?.t === B.QUAKE_SLAMS + 1);
    expect(near.hp).toBeLessThan(near.maxHp);
    expect(near.thrown).toBeTruthy();
    expect(far.hp).toBe(far.maxHp);
  });
  it("no stun stops it as it rears up", () => {
    const s = battleState(1);
    const b = rare(s, "apex_beast", "quake");
    const near = post(s, 240, 330);
    until(s, doing(b, "quake"));
    stun(b);
    until(s, () => near.hp < near.maxHp, 60);
  });
  it("Three Swipes: left, right, ahead, each lit before it comes", () => {
    const s = battleState(1);
    const b = rare(s, "apex_beast", "three_swipes");
    const [left, ahead, right] = [post(s, 176, 325), post(s, 240, 330), post(s, 304, 325)];
    until(s, doing(b, "three_swipes"));
    const at: Record<string, number[]> = {};
    while (b.bossMove?.id === "three_swipes") {
      const had = [left, ahead, right].map((u) => u.hp);
      const t = b.bossMove.t;
      step(s);
      [left, ahead, right].forEach((u, i) => u.hp < had[i] && (at[i] ??= []).push(t));
    }
    expect(Object.values(at).flat().length).toBeGreaterThanOrEqual(3);
    for (const t of Object.values(at).flat()) expect(B.SWIPE_AT).toContain(t);
    expect(at[1]).toContain(B.SWIPE_AT[2]);
  });
});

describe("the Wildheart", () => {
  it("opens its heart: mends fast, takes half; no stun shuts it, and it shuts by itself", () => {
    const s = battleState(1);
    const b = rare(s, "wildheart", "open_heart");
    post(s, 240, 400);
    b.hp = 5000;
    until(s, () => (b.bossMove?.t ?? 0) > B.HEART_OPENS + B.HEART_BEAT * 3);
    expect(b.hp).toBeGreaterThan(5000 + 3 * 270);
    expect(getKit("wildheart")!.modifyIncomingDamage!(b, 100, b, null as never)).toBe(50);
    stun(b);
    run(s, 2);
    expect(b.bossMove?.id).toBe("open_heart");
    until(s, () => !b.bossMove, B.HEART_TICKS);
  });
  it("Bramble Wave cuts everybody but those in the gap, from the top down", () => {
    const s = battleState(1);
    const b = rare(s, "wildheart", "bramble_wave");
    const [one, two] = [post(s, 40, 330), post(s, 440, 600)];
    until(s, doing(b, "bramble_wave"));
    const gap = b.bossMove!.mark!.but!;
    const safe = post(s, (gap.x0 + gap.x1) / 2, 450);
    until(s, () => one.hp < one.maxHp);
    expect(two.hp).toBe(two.maxHp);
    until(s, () => !b.bossMove);
    expect(two.hp).toBeLessThan(two.maxHp);
    expect(safe.hp).toBe(safe.maxHp);
  });
  it("Sapping Roots draws on two and lets go when hurt enough", () => {
    const s = battleState(1);
    const b = rare(s, "wildheart", "sapping_roots");
    b.hp = 5000;
    const [a, c, d] = [post(s, 240, 340), post(s, 200, 420), post(s, 240, 560, "ranger")];
    until(s, () => (b.bossMove?.t ?? 0) > B.SAP_TAKES + B.SAP_EVERY * 2);
    expect(a.hp).toBeLessThan(a.maxHp);
    expect(d.hp).toBeLessThan(d.maxHp);
    expect(c.hp).toBe(c.maxHp);
    expect(b.hp).toBeGreaterThan(5000);
    b.hp -= b.maxHp * 0.07;
    run(s, 2);
    expect(b.bossMove?.over?.how).toBe("hurt");
  });
});

describe("the Archmage", () => {
  it("calls three wisps", () => {
    const s = battleState(1);
    const b = rare(s, "archmage", "call_wisps");
    post(s, 240, 450);
    until(s, () => (b.bossMove?.t ?? 0) > B.WISPS_COME + 1);
    expect(alive(s, "arcane_wisp")).toHaveLength(3);
  });
  it("Gravity Well drags them in, then bursts", () => {
    const s = battleState(1);
    const b = rare(s, "archmage", "gravity_well");
    const [a, c] = [post(s, 240, 430), post(s, 340, 430)];
    until(s, doing(b, "gravity_well"));
    const at = b.bossMove!.mark!.pos;
    const [one, other] = dist(a.pos, at) < dist(c.pos, at) ? [a, c] : [c, a];
    const far = dist(other.pos, at);
    until(s, () => b.bossMove?.t === B.WELL_BURSTS);
    expect(dist(other.pos, at)).toBeLessThan(far - 40);
    step(s);
    expect(one.hp).toBeLessThan(one.maxHp);
  });
  it("Time Stop freezes whoever is on the clock when the hand is round", () => {
    const s = battleState(1);
    const b = rare(s, "archmage", "time_stop");
    const [a, far] = [post(s, 240, 430), post(s, 40, 650, "ranger")];
    until(s, () => b.bossMove?.t === B.CLOCK_STRIKES);
    expect(isStunned(a)).toBe(false);
    step(s);
    expect(isStunned(a)).toBe(true);
    expect(isStunned(far)).toBe(false);
  });
  it("Meteor Rain: five circles, one after another", () => {
    const s = battleState(1);
    const b = rare(s, "archmage", "meteor_rain");
    const a = post(s, 240, 430);
    until(s, doing(b, "meteor_rain"));
    const ats = b.bossMove!.marks!.map((m) => m.at);
    expect(new Set(ats).size).toBe(5);
    until(s, () => !b.bossMove);
    expect(a.hp).toBeLessThan(a.maxHp);
  });
  it("Four of Him: three pictures that shoot, and break at a touch without hurting him", () => {
    const s = battleState(1);
    const b = rare(s, "archmage", "four_of_him");
    b.hp = 6000;
    const a = post(s, 240, 520, "ranger");
    until(s, () => alive(s, "archmage_double").length === 3);
    const it = alive(s, "archmage_double")[0];
    expect(it.maxHp).toBe(b.maxHp);
    expect(getUnitDef("archmage_double").name).toBe(getUnitDef("archmage").name);
    run(s, 60);
    expect(a.hp).toBeLessThan(a.maxHp);
    a.damage = 30;
    a.attackCooldown = 0;
    a.targetUid = it.uid;
    until(s, () => alive(s, "archmage_double").length < 3);
    b.hp = 1;
    const w = place(s, "warrior", "player", b.pos.x, b.pos.y + 40);
    w.hp = w.maxHp = 100000;
    until(s, () => b.state === "dead");
    run(s, 2);
    expect(alive(s, "archmage_double")).toHaveLength(0);
  });
});

describe("the Ancient Automaton", () => {
  it("the beam sweeps across them once each, in turn", () => {
    const s = battleState(1);
    const b = rare(s, "ancient_automaton", "sweeping_beam");
    const all = [post(s, 170, 420), post(s, 240, 440, "ranger"), post(s, 310, 420, "priest")];
    until(s, doing(b, "sweeping_beam"));
    const when: number[] = [];
    let had = all.map((u) => u.hp);
    while (b.bossMove?.id === "sweeping_beam") {
      const t = b.bossMove.t;
      step(s);
      all.forEach((u, i) => {
        if (had[i] - u.hp > 10) when.push(t);
      });
      had = all.map((u) => u.hp);
    }
    expect(when.length).toBeGreaterThanOrEqual(2);
    expect(new Set(when).size).toBe(when.length);
    expect(Math.min(...when)).toBeGreaterThanOrEqual(B.BEAM_FIRES);
  });
  it("Overclock: three runs through them, then it stands there and every blow goes deeper", () => {
    const s = battleState(1);
    const b = rare(s, "ancient_automaton", "overclock");
    const a = post(s, 240, 380);
    let runs = 0;
    until(s, doing(b, "overclock"));
    let from = b.pos;
    while (b.bossMove?.id === "overclock") {
      const mv = b.bossMove;
      step(s);
      if (b.bossMove === mv && mv.t === mv.air![1]) {
        runs++;
        expect(dist(from, b.pos)).toBeGreaterThan(20);
        from = { ...b.pos };
      }
    }
    expect(runs).toBe(B.SPINS);
    expect(a.hp).toBeLessThan(a.maxHp);
    expect(b.bossMove?.id).toBe("overheats");
    expect(getKit("ancient_automaton")!.modifyIncomingDamage!(b, 100, a, { allies: [] } as never)).toBe(150);
    until(s, () => !b.bossMove);
    step(s);
    expect(b.rare!.hot).toBeFalsy();
  });
  it("Rocket Fist: at the farthest, floors him, and flies home", () => {
    const s = battleState(1);
    const b = rare(s, "ancient_automaton", "rocket_fist");
    const [near, far] = [post(s, 160, 300), post(s, 330, 560, "ranger")];
    until(s, doing(b, "rocket_fist"));
    expect(b.bossMove!.wants).toBe(far.uid);
    until(s, () => far.hp < far.maxHp);
    expect(near.hp).toBe(near.maxHp);
    expect(fistAt(B.FIST_FIRES + B.FIST_OUT)).toBe(1);
    expect(fistAt(B.FIST_FIRES + B.FIST_OUT + B.FIST_BACK)).toBe(0);
  });
});

describe("the Eclipse Herald", () => {
  it("Sun and Moon cut on the way out and on the way back", () => {
    const s = battleState(1);
    const b = rare(s, "eclipse_herald", "sun_and_moon");
    const a = post(s, 240, 430);
    until(s, doing(b, "sun_and_moon"));
    const when: number[] = [];
    while (b.bossMove?.id === "sun_and_moon") {
      const [had, t] = [a.hp, b.bossMove.t];
      step(s);
      if (had - a.hp > 10) when.push(t);
    }
    expect(when).toHaveLength(2);
  });
  it("Trading Places: nearest and farthest change", () => {
    const s = battleState(1);
    const b = rare(s, "eclipse_herald", "trading_places");
    const [near, far] = [post(s, 240, 330), post(s, 200, 560, "priest")];
    until(s, () => (b.bossMove?.t ?? 0) > B.PLACES_SWAP);
    expect(near.pos.y).toBeGreaterThan(500);
    expect(far.pos.y).toBeLessThan(400);
  });
  it("under the Dark Moon nothing of ours heals, his own do; no stun brings it down, only time", () => {
    const s = battleState(1);
    const b = rare(s, "eclipse_herald", "dark_moon");
    const a = post(s, 240, 430);
    a.hp = 50000;
    until(s, () => !!b.rare!.moon && !b.bossMove);
    applyEffect(a, makeEffect("regen", { source: "x", healPerTick: 5, tickIntervalSec: 0.1, durationSec: 5 }));
    const had = a.hp;
    run(s, 20);
    expect(a.hp).toBe(had);
    stun(b);
    run(s, 2);
    expect(b.rare!.moon).toBeTruthy();
    until(s, () => !b.rare!.moon, 400);
    a.hp = had;
    applyEffect(a, makeEffect("regen", { source: "x", healPerTick: 5, tickIntervalSec: 0.1, durationSec: 5 }));
    run(s, 20);
    expect(a.hp).toBeGreaterThan(had);
  });
  it("two rings run out over the floor: one burns, one slows", () => {
    const s = battleState(1);
    const b = rare(s, "eclipse_herald", "ring_of_twilight");
    const a = post(s, 240, 420);
    until(s, () => hasEffect(a, "burn"));
    until(s, () => hasEffect(a, "slow"));
    until(s, () => !b.rare!.rings);
  });
});

describe("the Penitent", () => {
  it("calls a zealot and a chorister in from outside", () => {
    const s = battleState(1);
    const b = rare(s, "penitent", "call_the_fallen");
    post(s, 240, 450);
    until(s, () => alive(s, "heretic_zealot").length === 1 && alive(s, "grave_chorister").length === 1);
    expect(alive(s, "heretic_zealot")[0].entered).toBe(true);
    b.rare!.waits.call_the_fallen = 0;
    run(s, 120);
    expect(alive(s, "heretic_zealot").length).toBe(1);
  });
  it("the feathers cut going out, stick, and cut again coming back", () => {
    const s = battleState(1);
    const b = rare(s, "penitent", "ash_feathers");
    const a = post(s, 240, 380);
    until(s, doing(b, "ash_feathers"));
    const when: number[] = [];
    while (b.bossMove?.id === "ash_feathers") {
      const [had, t] = [a.hp, b.bossMove.t];
      step(s);
      if (a.hp < had) when.push(t);
    }
    expect(when).toHaveLength(2);
    expect(when[1] - when[0]).toBeGreaterThan(B.FEATHERS_STUCK);
  });
  it("Last Rites: two of the fallen stand up with half their life, stun or no stun", () => {
    for (const stunned of [false, true]) {
      const s = battleState(1);
      const b = rare(s, "penitent", "last_rites");
      b.hp = 5000;
      post(s, 240, 450);
      const dead = [120, 200, 300].map((x) => place(s, "heretic_zealot", "enemy", x, 300));
      for (const d of dead) {
        d.hp = 0;
        d.state = "dead";
      }
      until(s, doing(b, "last_rites"));
      if (stunned) stun(b);
      run(s, B.RITES_HEARD + 2);
      const up = dead.filter((d) => d.state !== "dead");
      expect(up).toHaveLength(2);
      expect(up[0].hp).toBe(Math.round(up[0].maxHp / 2));
    }
  });
  it("Chains of Guilt pin two until he has been hurt enough", () => {
    const s = battleState(1);
    const b = rare(s, "penitent", "chains_of_guilt");
    const band = [post(s, 180, 400), post(s, 300, 400), post(s, 240, 560, "priest")];
    until(s, () => (b.bossMove?.holds?.length ?? 0) === 2);
    run(s, B.CHAINS_EVERY + 1);
    expect(band.filter((u) => u.heldBy === b.uid && u.state === "stunned")).toHaveLength(2);
    expect(band.filter((u) => u.hp < u.maxHp)).toHaveLength(2);
    b.hp -= b.maxHp * 0.06;
    run(s, 3);
    expect(band.some((u) => u.state === "stunned")).toBe(false);
  });
  it("The Fall: out of reach, then down on the shadow", () => {
    const s = battleState(1);
    const b = rare(s, "penitent", "the_fall");
    const a = post(s, 240, 480);
    until(s, () => !!b.bossMove?.away);
    expect(a.hp).toBe(a.maxHp);
    until(s, () => marksOf(s.units).length > 0);
    until(s, () => a.hp < a.maxHp);
    expect(b.bossMove?.away).toBeFalsy();
    expect(dist(b.pos, { x: 240, y: 480 })).toBeLessThan(40);
  });
});

describe("the Silencer", () => {
  it("the Red Thread: he is behind him for one deadly stab, unless it snaps", () => {
    for (const snaps of [false, true]) {
      const s = battleState(1);
      const b = rare(s, "silencer", "red_thread");
      const [front, soft] = [post(s, 240, 330), post(s, 240, 560, "priest")];
      until(s, doing(b, "red_thread"));
      expect(b.bossMove!.wants).toBe(soft.uid);
      run(s, 5);
      if (snaps) b.hp -= b.maxHp * 0.06;
      until(s, () => !b.bossMove);
      expect(front.hp).toBe(front.maxHp);
      if (snaps) expect(soft.hp).toBe(soft.maxHp);
      else {
        expect(soft.hp).toBeLessThan(soft.maxHp);
        expect(dist(b.pos, soft.pos)).toBeLessThan(70);
      }
    }
  });
  it("in the smoke nobody can aim at him; he stabs out of it three times", () => {
    const s = battleState(1);
    const b = rare(s, "silencer", "smoke_bomb");
    const band = [post(s, 200, 340), post(s, 280, 360), post(s, 240, 430, "ranger")];
    until(s, () => !!b.bossMove?.untouchable);
    step(s);
    expect(band.some((u) => u.targetUid === b.uid)).toBe(false);
    until(s, () => !b.bossMove);
    expect(band.filter((u) => u.hp < u.maxHp)).toHaveLength(3);
  });
  it("three shadows, three of them, one stab each", () => {
    const s = battleState(1);
    const b = rare(s, "silencer", "shadow_doubles");
    const band = [post(s, 160, 340), post(s, 320, 360), post(s, 240, 470, "ranger")];
    until(s, doing(b, "shadow_doubles"));
    expect(b.bossMove!.marks!.every((m, i) => band.some((u) => inMark(m, u.pos)) && i < 3)).toBe(true);
    until(s, () => !b.bossMove);
    expect(band.every((u) => u.hp < u.maxHp)).toBe(true);
  });
  it("Hush: the healer cannot cast for a while", () => {
    const s = battleState(1);
    const b = rare(s, "silencer", "hush");
    const [, heals] = [post(s, 240, 330), post(s, 240, 560, "priest")];
    until(s, () => isSilenced(heals));
    until(s, () => !b.bossMove);
    run(s, 80);
    expect(isSilenced(heals)).toBe(true);
    run(s, 60);
    expect(isSilenced(heals)).toBe(false);
  });
});
