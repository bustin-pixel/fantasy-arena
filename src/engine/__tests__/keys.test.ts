// A fight at a key (data/keys): higher monsters, more of them, and the twists (engine/Twists).
import { describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { keyLevel, RAGE, type TwistId } from "@/data/keys";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { MatchController } from "@/engine/MatchController";
import { strengthen } from "@/engine/BossStrength";
import { attackDelayMultiplier, moveSpeedMultiplier } from "@/engine/StatusEffectSystem";
import { gripOn, TAPS_TO_FREE } from "@/engine/Taps";
import { FIRE_R, FIRE_TICKS } from "@/engine/Twists";
import type { Unit } from "@/types";
import { battleState, digest, makeDummy, place } from "./helpers";
import { gearFor } from "./sweepKit";
import { tapper } from "./tapper";

const DECK = ["knight", "berserker", "fire_mage", "healer"];
const fight = (dungeonId: string, key: number, opts: { boss?: boolean; seed?: number; twists?: TwistId[]; raised?: boolean } = {}): MatchController => {
  const mc = new MatchController(opts.seed ?? 11, DECK, [], {
    mode: "depths", dungeonId, tier: "elite", key, floor: opts.boss ? 6 : 4, isBoss: !!opts.boss, suppressQuestRare: true,
    unitLevels: Object.fromEntries(DECK.map((u) => [u, Math.min(99, keyLevel(Math.max(1, key)) + 3)])),
    itemLoadouts: gearFor(DECK, "leg3"),
    ...(opts.raised ? { unitQuality: Object.fromEntries(DECK.map((u) => [u, "legendary" as const])) } : {}),
  });
  if (opts.twists) mc.state.twists = opts.twists;
  DECK.forEach((u, i) => mc.deploy("player", u, { x: 90 + i * 100, y: 620 }));
  return mc;
};
const over = (mc: MatchController) => ["victory", "defeat", "draw"].includes(mc.phase);
const play = (mc: MatchController, each?: (mc: MatchController) => void | boolean, most = 9000): number => {
  let n = 0;
  while (!over(mc) && n++ < most) {
    mc.tick();
    if (each?.(mc)) break;
  }
  return n;
};
const until = (s: SimState, done: () => boolean, most = 600) => {
  let n = 0;
  while (!done() && n++ < most) stepSimulation(s);
  expect(done()).toBe(true);
};

describe("a room at a key", () => {
  it("has monsters of the key's level, and more of them", () => {
    const met = (key: number) => {
      const seen = new Map<string, Unit>();
      play(fight("deep_forge", key, { seed: 5 }), (mc) => void mc.state.units.forEach((u) => u.team === "enemy" && !u.spawnedBy && seen.set(u.uid, u)));
      return [...seen.values()];
    };
    const [plain, eight] = [met(0), met(8)];
    expect(new Set(plain.map((u) => u.level))).toEqual(new Set([getDungeon("deep_forge").levels.elite]));
    expect(new Set(eight.map((u) => u.level))).toEqual(new Set([99]));
    expect(eight.length).toBeGreaterThan(plain.length * 1.2);
  });

  it("has nine of them up at the most, whoever calls more in", () => {
    for (const id of ["bonefields", "depths", "eclipse_spire"]) {
      let most = 0;
      play(fight(id, 20), (mc) => void (most = Math.max(most, mc.state.units.filter((u) => u.team === "enemy" && u.state !== "dead").length)), 3000);
      expect(most, id).toBeLessThanOrEqual(9);
      expect(most, id).toBeGreaterThanOrEqual(7);
    }
  });

  it("is the same fight as ever without one", () => {
    const a = fight("wilds", 0);
    play(a);
    const b = new MatchController(11, DECK, [], { mode: "depths", dungeonId: "wilds", tier: "elite", floor: 4, isBoss: false, suppressQuestRare: true, unitLevels: Object.fromEntries(DECK.map((u) => [u, 88])), itemLoadouts: gearFor(DECK, "leg3") });
    DECK.forEach((u, i) => b.deploy("player", u, { x: 90 + i * 100, y: 620 }));
    play(b);
    expect(digest(a.state)).toBe(digest(b.state));
    expect(a.state.twists).toEqual([]);
  });

  it("is the same fight twice", () => {
    for (const id of ["wilds", "sealed_vault"]) {
      const run = () => {
        const mc = fight(id, 9, { boss: true });
        const finger = tapper();
        while (!over(mc)) {
          finger.look(mc);
          mc.tick();
        }
        return digest(mc.state);
      };
      expect(run()).toBe(run());
    }
  });
});

describe("Raging", () => {
  const raging = (id: string) => {
    const s = battleState(2);
    s.twists = ["raging"];
    const b = place(s, id, "enemy", 240, 220, 20);
    strengthen(b, "elite");
    b.bossTier = "elite";
    makeDummy(place(s, "skeleton", "player", 60, 660));
    return { s, b };
  };

  it("makes him half again as fast from a third of his life on, for good", () => {
    const { s, b } = raging("bloater");
    stepSimulation(s);
    expect(b.raging).toBeUndefined();
    const [walks, waits] = [moveSpeedMultiplier(b), attackDelayMultiplier(b)];
    b.hp = Math.floor(b.maxHp / 3);
    stepSimulation(s);
    expect(b.raging).toBe(true);
    expect(s.floatingTexts.some((t) => t.value === "Raging!")).toBe(true);
    expect(moveSpeedMultiplier(b) / walks).toBeCloseTo(RAGE);
    expect(waits / attackDelayMultiplier(b)).toBeCloseTo(RAGE);
    b.hp = b.maxHp;
    stepSimulation(s);
    expect(b.raging).toBe(true);
  });

  it("brings his big moves round sooner, and leaves everybody else as he was", () => {
    const { s, b } = raging("rune_golem");
    const other = makeDummy(place(s, "zombie_shambler", "enemy", 100, 200));
    [b.hp, other.hp] = [b.maxHp / 4, other.maxHp / 4];
    stepSimulation(s);
    b.marks = undefined; // (one he has gone past brings a move at once)
    b.abilityCooldown = 200;
    for (let i = 0; i < 40; i++) {
      b.bossMove = undefined;
      stepSimulation(s);
    }
    expect(200 - b.abilityCooldown).toBe(60);
    expect(other.raging).toBeUndefined();
  });

  it("is nothing without the twist", () => {
    const { s, b } = raging("bloater");
    s.twists = [];
    b.hp = 10;
    stepSimulation(s);
    expect(b.raging).toBeUndefined();
  });
});

describe("Bodyguards", () => {
  it("come in with the boss in every dungeon, and nothing gets through to him till both are down", () => {
    for (const id of DUNGEON_IDS) {
      const mc = fight(id, 1, { boss: true, twists: ["bodyguards"] });
      let boss: Unit | undefined;
      let guards: Unit[] = [];
      let guarded = 0;
      let gone = 0;
      play(mc, () => {
        const { units, arrivals } = mc.state;
        boss ??= units.find((u) => u.guarded);
        if (!boss) return;
        guards = units.filter((u) => u.shields === boss!.uid);
        const stand = guards.filter((g) => g.state !== "dead").length + arrivals.filter((a) => a.unit.shields).length;
        if (boss.guarded && stand === 0) gone++; // (the tick the second one fell)
        else if (boss.guarded) {
          guarded++;
          expect(boss.hp, id).toBe(boss.maxHp);
          expect(units.some((u) => u.team === "player" && u.targetUid === boss!.uid), id).toBe(false);
        } else {
          expect(stand, id).toBe(0);
          return true;
        }
      });
      expect(boss, id).toBeDefined();
      expect(guards.length, id).toBe(2);
      expect(new Set(guards.map((g) => g.defId)).size, id).toBe(1);
      expect(guarded, id).toBeGreaterThan(20);
      expect(gone, id).toBeLessThanOrEqual(1);
      play(mc);
      expect(boss!.hp, id).toBeLessThan(boss!.maxHp);
    }
  }, 60_000);

  it("walk in by the two side ways and are there when he is", () => {
    const mc = fight("wilds", 1, { boss: true, twists: ["bodyguards"] });
    play(mc, () => mc.state.arrivals.some((a) => a.unit.shields));
    const theirs = mc.state.arrivals.filter((a) => a.unit.shields);
    expect(theirs.map((a) => a.kind).sort()).toEqual(["east", "west"]);
    const his = mc.state.arrivals.find((a) => a.unit.guarded)!;
    for (const a of theirs) expect(a.ticks - a.age).toBe(his.ticks - his.age);
  });

  it("does not end the floor with him while one of them still stands", () => {
    const mc = fight("deep_forge", 1, { boss: true, twists: ["bodyguards"] });
    play(mc, () => mc.state.units.some((u) => u.guarded));
    const boss = mc.state.units.find((u) => u.guarded)!;
    boss.guarded = undefined;
    boss.hp = 0;
    boss.state = "dead";
    mc.tick();
    expect(over(mc)).toBe(false);
  });
});

describe("Iron Grip", () => {
  const caught = (twists: TwistId[]) => {
    const s = battleState(1);
    s.twists = twists;
    const b = place(s, "dire_alpha", "enemy", 240, 260);
    b.hp = b.maxHp = 5000;
    b.moveSpeed = 0;
    b.damage = 10;
    const u = makeDummy(place(s, "archer", "player", 330, 560));
    until(s, () => u.heldBy === b.uid);
    return { s, b, u };
  };

  it("takes twelve taps, and shows it before the first", () => {
    const { s, u } = caught(["iron_grip"]);
    stepSimulation(s);
    expect(u.struggle).toEqual({ taps: 0, need: 12 });
    for (let i = 0; i < 11; i++) s.pendingTaps.push(u.uid);
    stepSimulation(s);
    expect(u.heldBy).toBeDefined();
    s.pendingTaps.push(u.uid);
    stepSimulation(s);
    expect(u.heldBy).toBeUndefined();
    expect(TAPS_TO_FREE).toBe(8);
  });

  it("is kept for the bosses who do take hold of somebody (`bossGrips`)", () => {
    for (const id of DUNGEON_IDS) {
      let held = false;
      for (let seed = 1; seed <= 3 && !held; seed++)
        // (Raised, as a band is by then: the Bandit King takes his hostage only once he is badly hurt.)
        play(fight(id, 1, { boss: true, seed, raised: true }), (mc) => (held = mc.state.units.some((u) => u.team === "player" && u.state !== "dead" && gripOn(u, new Map(mc.state.units.map((o) => [o.uid, o]))))));
      expect(held, id).toBe(!!getDungeon(id).bossGrips);
    }
  }, 60_000);

  it("hurts whoever is held half as much again", () => {
    const lost = (twists: TwistId[]) => {
      const { s, u } = caught(twists);
      const was = u.hp;
      until(s, () => u.hp < was);
      return was - u.hp;
    };
    const [plain, iron] = [lost([]), lost(["iron_grip"])];
    expect(iron / plain).toBeGreaterThan(1.35);
    expect(iron / plain).toBeLessThan(1.65);
  });
});

describe("Burning Ground", () => {
  const scene = () => {
    const s = battleState(4);
    s.twists = ["burning_ground"];
    const prey = place(s, "zombie_shambler", "enemy", 240, 300);
    prey.hp = 1;
    prey.moveSpeed = 0;
    prey.damage = 0;
    // Somebody far off, or the fight is over.
    makeDummy(place(s, "zombie_shambler", "enemy", 240, 90)).damage = 0;
    const slayer = place(s, "berserker", "player", 240, 330, 20);
    until(s, () => prey.state === "dead");
    return { s, prey, slayer };
  };

  it("leaves a fire where one of theirs fell, for four seconds", () => {
    const { s, prey } = scene();
    expect(s.fires).toHaveLength(1);
    expect(s.fires[0]).toMatchObject({ by: prey.uid, x: prey.pos.x, y: prey.pos.y });
    for (let i = 0; i < FIRE_TICKS; i++) stepSimulation(s);
    expect(s.fires).toHaveLength(0);
  });

  it("burns whoever stands in it, and he gets out of it by himself", () => {
    const { s, slayer } = scene();
    // Rooted in the middle of it.
    slayer.pos = { ...s.fires[0] };
    slayer.moveSpeed = 0;
    slayer.maxHp = slayer.hp = 10_000;
    for (let i = 0; i < 40; i++) stepSimulation(s);
    expect(slayer.hp).toBeLessThan(9_500);
    const free = scene();
    free.slayer.pos = { x: free.s.fires[0].x + 4, y: free.s.fires[0].y + 4 };
    until(free.s, () => Math.hypot(free.slayer.pos.x - free.prey.pos.x, free.slayer.pos.y - free.prey.pos.y) > FIRE_R, 60);
  });

  it("is none of theirs' business, nor lit by one of ours", () => {
    const s = battleState(4);
    s.twists = ["burning_ground"];
    const ours = place(s, "skeleton", "player", 240, 400);
    makeDummy(place(s, "skeleton", "player", 40, 690));
    ours.hp = 1;
    place(s, "berserker", "enemy", 240, 370, 20);
    until(s, () => ours.state === "dead");
    expect(s.fires).toHaveLength(0);
    const burnt = scene();
    const foe = makeDummy(place(burnt.s, "zombie_shambler", "enemy", burnt.s.fires[0].x, burnt.s.fires[0].y));
    burnt.s.units.splice(burnt.s.units.indexOf(burnt.slayer), 1, makeDummy(place(burnt.s, "skeleton", "player", 40, 690)));
    burnt.s.units.pop();
    for (let i = 0; i < 40; i++) stepSimulation(burnt.s);
    expect(foe.hp).toBe(foe.maxHp);
  });
});

describe("whether anybody fell", () => {
  it("is known as long as he lies there", () => {
    const mc = fight("wilds", 1);
    play(mc, () => mc.phase === "battle");
    expect(mc.bandFell()).toBe(false);
    const rogue = mc.state.units.find((u) => u.defId === "berserker")!;
    rogue.state = "dead";
    expect(mc.bandFell()).toBe(true);
    rogue.state = "idle";
    expect(mc.bandFell()).toBe(false);
  });
});
