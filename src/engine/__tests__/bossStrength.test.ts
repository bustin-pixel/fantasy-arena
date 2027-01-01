// The marks on a boss's health bar, his strength by mode, and the Hard move that joins in on
// Normal (engine/BossStrength; docs/level-99-plan.md, step 3).
import { describe, expect, it } from "vitest";
import { MatchController } from "@/engine/MatchController";
import { WaveController } from "@/engine/WaveController";
import { stepSimulation } from "@/engine/CombatSystem";
import { STRENGTH, atMark, hardMove, holdsAt, owes, shown, stepMarks, strengthen, whole, type Mode } from "@/engine/BossStrength";
import { BOSS_IDS, DUNGEONS, DUNGEON_IDS, getDungeon, monsterLevelFor } from "@/data/dungeons";
import type { Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, place } from "./helpers";
import { gearFor } from "./sweepKit";

const MODES: readonly Mode[] = ["normal", "hard", "elite"];
const DECK = ["knight", "berserker", "fire_mage", "healer"];

/** A boss with his marks. */
function boss(id: string, mode: Mode): { s: ReturnType<typeof battleState>; b: Unit } {
  const s = battleState(3);
  const b = place(s, id, "enemy", 240, 200, 20);
  strengthen(b, mode);
  b.bossTier = mode;
  return { s, b };
}

/** Somebody beside him who strikes far too hard, and lives through anything. */
function brute(s: ReturnType<typeof battleState>, by: number): Unit {
  const u = place(s, "berserker", "player", 240, 260, 20);
  u.damage = by;
  u.maxHp = u.hp = 1e9;
  return u;
}

/** His whole fight at the right level, with nobody tapping. */
function fight(dungeonId: string, tier: Mode, who: "boss" | "rare", seed: number, each?: (b: Unit, mc: MatchController) => void): MatchController {
  const level = Math.min(99, monsterLevelFor(getDungeon(dungeonId), "fodder", tier) + 3);
  const mc = new MatchController(seed, DECK, [], {
    mode: "depths", dungeonId, tier,
    ...(who === "boss" ? { floor: 5, isBoss: true, suppressQuestRare: true } : { floor: 4, isBoss: false, encounter: "rare_spawn" as const }),
    unitLevels: Object.fromEntries(DECK.map((u) => [u, level])),
    itemLoadouts: gearFor(DECK, tier === "normal" ? "rare2" : tier === "hard" ? "epic2" : "epic3"),
  });
  DECK.forEach((u, i) => mc.deploy("player", u, { x: 90 + i * 100, y: 620 }));
  let b: Unit | undefined;
  for (let n = 0; n < 7000 && !["victory", "defeat", "draw"].includes(mc.phase); n++) {
    mc.tick();
    b ??= mc.state.units.find((u) => u.marks);
    if (b) each?.(b, mc);
  }
  return mc;
}

describe("the table", () => {
  it("has a row for every dungeon's boss and rare, the three in the rift, the one in the yard, and for nobody else", () => {
    const all = ["demon_king", "demon_giant", "demon_prince", "kings_hand", ...BOSS_IDS, ...DUNGEON_IDS.map((d) => DUNGEONS[d].quest!.spawnId)];
    expect(Object.keys(STRENGTH).sort()).toEqual([...new Set(all)].sort());
  });

  it("makes the King's Hand and the Prince stronger on every difficulty: a band of Legendaries meets them on Elite", () => {
    for (const id of ["demon_prince", "kings_hand"]) for (const row of [STRENGTH[id].life, STRENGTH[id].blow]) expect(row[0] < row[1] && row[1] < row[2], id).toBe(true);
  });

  it("puts a boss's marks in order, highest first, and gives a harder mode no fewer of them", () => {
    for (const id of Object.keys(STRENGTH)) {
      const many = MODES.map((mode) => {
        const { b } = boss(id, mode);
        const at = b.marks!.map((m) => m.at);
        // (The Chained Giant never comes on Normal.)
        if (id === "demon_giant" && mode === "normal") expect(at).toEqual([]);
        else expect(at.length, id).toBeGreaterThan(0);
        expect(at, id).toEqual([...at].sort((p, q) => q - p));
        for (const a of at) expect(a > 0 && a < 1, id).toBe(true);
        return at.length;
      });
      expect(many, id).toEqual([...many].sort((p, q) => p - q));
    }
  });

  it("his life goes up, and a part of it is still measured by what he was", () => {
    const { b } = boss("bloater", "normal");
    const was = place(battleState(3), "bloater", "enemy", 240, 200, 20);
    expect(b.maxHp).toBe(Math.round(was.maxHp * STRENGTH.bloater.life[0]));
    expect(b.hp).toBe(b.maxHp);
    expect(Math.abs(whole(b) - was.maxHp)).toBeLessThan(1);
    expect(whole(was)).toBe(was.maxHp);
  });
});

describe("a mark", () => {
  it("lets nobody hurt him past it until its move has been made", () => {
    const { s, b } = boss("abomination", "normal");
    brute(s, b.maxHp * 5);
    // (He opens with his Spew: that mark is gone before the first blow lands.)
    stepSimulation(s);
    const [first] = b.marks!;
    expect(first.move).toBe("hook_and_drag");
    const stood = holdsAt(b);
    const said = new Set<string>();
    let held = 0;
    for (let i = 0; i < 1200 && b.marks![0] === first; i++) {
      stepSimulation(s);
      for (const t of s.floatingTexts) if (t.value === "Not yet!") said.add(t.id);
      if (b.marks![0] !== first) break;
      expect(b.hp).toBeGreaterThanOrEqual(stood);
      if (!atMark(b)) continue;
      expect(owes(b, first.move!)).toBe(true);
      held++;
    }
    // The first blow brought him there, and it is said once a mark, not with every blow.
    expect(held).toBeGreaterThan(0);
    expect(said.size).toBe(1);
    // He made the move: now he can be hurt again.
    expect(b.marks).not.toContain(first);
    for (let i = 0; i < 100 && b.hp >= stood; i++) stepSimulation(s);
    expect(b.hp).toBeLessThan(stood);
  });

  it("goes as soon as its move has been made, wherever his bar is", () => {
    const { b } = boss("bandit_king", "elite");
    const n = b.marks!.length;
    shown(b, "price");
    expect(b.marks).toHaveLength(n - 1);
    expect(b.marks!.some((m) => m.move === "price")).toBe(false);
  });

  it("a rare's stands for one more move that nobody has seen yet", () => {
    const { b } = boss("silencer", "normal");
    b.rare = { shown: undefined } as never;
    shown(b, "red_thread" as never);
    shown(b, "red_thread" as never);
    expect(b.marks).toHaveLength(3);
    shown(b, "smoke_bomb" as never);
    expect(b.marks).toHaveLength(2);
  });

  it("never holds for good: with no chance to make the move it goes after four seconds", () => {
    const { b } = boss("dire_alpha", "hard");
    b.hp = holdsAt(b);
    const n = b.marks!.length;
    for (let i = 0; i < secToTicks(4); i++) stepMarks(b);
    expect(b.marks).toHaveLength(n);
    stepMarks(b);
    expect(b.marks).toHaveLength(n - 1);
  });
});

describe("the modes", () => {
  it("on Normal the Hard move joins in at half his life, on Hard and Elite it is there from the start", () => {
    for (const mode of MODES) {
      const { b } = boss("forge_golem", mode);
      expect(hardMove(b)).toBe(mode !== "normal");
      b.hp = Math.floor(b.maxHp / 2);
      expect(hardMove(b)).toBe(true);
    }
  });

  it("in Endless a boss has none of it", () => {
    const s = battleState(1);
    const b = place(s, "bloater", "enemy", 240, 200, 20);
    expect([b.marks, b.tough, b.fierce, b.bossTier]).toEqual([undefined, undefined, undefined, undefined]);
    expect(hardMove(b)).toBe(false);
    brute(s, b.maxHp * 5);
    for (let i = 0; i < 200 && b.hp > 0; i++) stepSimulation(s);
    expect(b.hp).toBeLessThanOrEqual(0);
  });

  it("only the boss and the rare are told, not whom they bring", () => {
    const s = battleState(1);
    const waves = new WaveController(7, DUNGEONS.depths, 5, "normal", true, true, "hard");
    for (let i = 0; i < 3000; i++) {
      waves.step(s);
      s.tick++;
      for (const u of s.units) if (u.defId !== "bloater") u.state = "dead";
    }
    expect(s.units.length).toBeGreaterThan(1);
    for (const u of s.units) expect(!!u.marks, u.defId).toBe(u.defId === "bloater");
  });
});

// (Two players, 2026-12: a band of melee units was struck down in a moment at the Abomination's hook. Nobody
// stood far enough away for it, and he made his other move at every tick instead.)
describe("with nobody but melee units round him", () => {
  it.each([...BOSS_IDS].filter((id) => Array.isArray(STRENGTH[id]?.marks)))("no mark makes a storm of blows: %s", (id) => {
    for (const mode of MODES)
      for (const k of boss(id, mode).b.marks!.keys()) {
        const { s, b } = boss(id, mode);
        b.marks = b.marks!.slice(k);
        b.hp = holdsAt(b);
        const band = [[-30, 40], [30, 40], [-62, 0], [62, 0]].map(([x, y]) => place(s, "knight", "player", b.pos.x + x, b.pos.y + y, 20));
        for (const u of band) u.maxHp = u.hp = 1e6;
        const strikes = b.damage;
        for (let i = 0; i < secToTicks(4.5); i++) stepSimulation(s);
        expect(band.reduce((sum, u) => sum + u.maxHp - u.hp, 0) / strikes, `${mode}, mark ${k}`).toBeLessThan(20);
      }
  });

  it("the Abomination throws his hook as soon as somebody steps back", () => {
    const { s, b } = boss("abomination", "normal");
    b.marks = b.marks!.slice(1);
    b.hp = holdsAt(b);
    const near = place(s, "knight", "player", 240, 250, 20);
    near.maxHp = near.hp = 1e6;
    for (let i = 0; i < 30; i++) stepSimulation(s);
    expect([b.bossMove?.id, b.marks!.length]).toEqual([undefined, 1]);
    place(s, "archer", "player", 240, 420, 20).moveSpeed = 0;
    for (let i = 0; i < 20 && !b.bossMove; i++) stepSimulation(s);
    expect(b.bossMove?.id).toBe("hook_and_drag");
  });
});

describe.each(DUNGEON_IDS.flatMap((d) => [[d, "boss"], [d, "rare"]] as const))("a whole fight: %s, the %s", (dungeonId, who) => {
  it("he is never hurt past a mark he still has, and the same seed is the same fight", () => {
    for (const tier of ["normal", "elite"] as const) {
      let past = 0;
      const each = (b: Unit): void => {
        if (b.marks?.length && b.state !== "dead" && b.hp < holdsAt(b)) past++;
      };
      const first = fight(dungeonId, tier, who, 4, each);
      expect(past, tier).toBe(0);
      expect(digest(fight(dungeonId, tier, who, 4).state), tier).toBe(digest(first.state));
    }
  });
});
