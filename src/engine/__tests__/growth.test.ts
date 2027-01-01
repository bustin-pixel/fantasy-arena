// Everything an ability does with a number of its own keeps up with the level, and a
// warband unit's ability has ranks (engine/Growth). The first test reads the source: a bare
// number is the easiest thing to write in a new kit, and nobody would notice it at level 1.
import { describe, expect, it } from "vitest";
import { ABILITIES } from "@/data/abilities";
import { boonDescription, boonStackSummary } from "@/data/boons";
import { describeItemKey, makeItemKey } from "@/data/items";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { calledPct, grownHeal, grownHit, grownRider, rankedTicks, rankOf } from "@/engine/Growth";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { MatchController } from "@/engine/MatchController";
import { createUnit } from "@/entities/createUnit";
import { levelStatMultipliers, totalXpForLevel } from "@/meta/leveling";
import { spoken, unitFacts } from "@/meta/unitFacts";
import type { Unit } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

const { readdirSync, readFileSync } = (await import("node:fs" as string)) as {
  readdirSync: (p: string) => string[];
  readFileSync: (p: string, e: string) => string;
};

const at = (id: string, level: number, team: "player" | "enemy" = "player"): Unit => createUnit(id, team, { x: 240, y: 300 }, level);

const field = (s: SimState, id: string, level: number, team: "player" | "enemy", x: number, y: number): Unit => place(s, id, team, x, y, level);

describe("no number is left behind", () => {
  it("no kit deals, heals, shields or poisons a bare number", () => {
    const dir = "src/engine/kits/";
    const files = [...readdirSync(dir), ...readdirSync(`${dir}rares`).map((f) => `rares/${f}`)].filter((f) => f.endsWith(".ts"));
    expect(files.length).toBeGreaterThan(40);
    const N = "(?:\\d[\\d.]*|[A-Z][A-Z_0-9]{2,})";
    const bare = [
      new RegExp(`dealDamage\\([^,()]+, *${N} *,`),
      new RegExp(`\\bheal\\([^,()]+, *${N} *[,)]`),
      new RegExp(`\\b(?:damagePerTick|healPerTick): *${N}\\b`),
      new RegExp(`^(?!.*(?:grown|= 0;)).*\\bshieldHp = .*[ (]${N}[ ;),]`),
      new RegExp(`\\bdamage: *${N} *,`),
      new RegExp(`\\.damage = ${N};`),
    ];
    const found: string[] = [];
    for (const f of files) readFileSync(dir + f, "utf8").split("\n").forEach((l, i) => {
      if (!/^\s*(\/\/|\*)/.test(l) && bare.some((re) => re.test(l))) found.push(`${f}:${i + 1} ${l.trim()}`);
    });
    expect(found, "use grownHit / grownHeal (engine/Growth)").toEqual([]);
  });

  it("level 1 is the exact identity", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const u = at(id, 1);
      expect([grownHit(u, 25), grownHeal(u, 32), rankedTicks(u, 8), calledPct(u, "skeleton")], id).toEqual([25, 32, 160, 0]);
    }
  });
});

describe("in a fight", () => {
  /** How much of its health the Cleric's prayer gives a Knight back. */
  const mended = (level: number): number => {
    const s = battleState(5);
    const k = field(s, "knight", level, "player", 240, 500);
    const { maxHp } = k;
    makeDummy(k);
    k.maxHp = maxHp;
    const c = field(s, "healer", level, "player", 240, 560);
    const foe = makeDummy(field(s, "ogre", level, "enemy", 240, 100));
    foe.moveSpeed = k.moveSpeed = c.moveSpeed = 0;
    k.hp = 1;
    for (let i = 0; i < 200 && k.hp === 1; i++) stepSimulation(s);
    return (k.hp - 1) / k.maxHp;
  };

  it("a Cleric's heal is the same share of a Knight at 1, 30 and 99, and a little more by rank", () => {
    const [one, thirty, top] = [mended(1), mended(30), mended(99)];
    expect(one).toBeCloseTo(32 / 230, 2);
    expect(thirty / one).toBeCloseTo(1.08, 1);
    expect(top / one).toBeCloseTo(1.4, 1);
  });

  it("a Berserker and a bear strike as their level and gear say", () => {
    const s = battleState(5);
    const b = field(s, "berserker", 60, "player", 240, 500);
    const d = field(s, "summoner", 60, "player", 100, 500);
    makeDummy(field(s, "ogre", 60, "enemy", 240, 100)).moveSpeed = 0;
    const [rage, claws] = [b.damage, d.damage];
    expect(rage).toBe(Math.round(getUnitDef("berserker").damage * levelStatMultipliers(60).dmg));
    d.hp = Math.round(d.maxHp * 0.25);
    stepSimulation(s);
    expect(b.damage).toBe(rage);
    expect(d.transformed).toBe(true);
    expect(d.damage).toBe(Math.round((claws * 26) / getUnitDef("summoner").damage));
    b.hp = Math.round(b.maxHp / 2);
    stepSimulation(s);
    expect(b.damage / rage).toBeCloseTo(1 + 0.45 * 1.24, 1);
  });

  it("what a ranked unit calls is stronger, its own body come back is not", () => {
    const n = at("necromancer", 60);
    expect(rankOf(n)).toBe(3);
    expect(calledPct(n, "skeleton")).toBeCloseTo(0.24, 10);
    expect(calledPct(at("slime_knight", 60), "slime_knight")).toBe(0);
  });

  it("monsters have levels but no ranks, a rare Archmage neither", () => {
    expect(rankOf(at("bloater", 85, "enemy"))).toBe(0);
    expect(grownHit(at("bloater", 85, "enemy"), 30)).toBe(Math.round(30 * levelStatMultipliers(85).dmg));
    const mage = at("archmage", 85, "enemy");
    mage.rare = {} as Unit["rare"];
    expect(rankOf(mage)).toBe(0);
  });

  it("gear's burn grows with the wearer, not with its rank", () => {
    const rider = { effectType: "burn", durationSec: 3, damagePerTick: 7, vfxKind: "burn_burst", color: "#fff" } as never;
    expect(grownRider(at("knight", 60), rider).damagePerTick).toBe(Math.round(7 * levelStatMultipliers(60).dmg));
    expect(grownRider(at("knight", 60), { effectType: "stun" } as never).damagePerTick).toBeUndefined();
  });
});

describe("Endless", () => {
  /** The first wave's monsters against a band of this level. */
  const horde = (level: number) => {
    const deck = ["knight", "fire_mage", "berserker", "healer"];
    const mc = new MatchController(7, deck, [], { mode: "endless", unitLevels: Object.fromEntries(deck.map((id) => [id, level])) });
    for (let i = 0; i < 2000 && !mc.state.units.some((u) => u.team === "enemy"); i++) mc.tick();
    return mc.state.units.find((u) => u.team === "enemy")!;
  };

  it("the horde is what it was up to 30, and from there on grows as the band does", () => {
    const [one, thirty, top] = [horde(1), horde(30), horde(99)];
    expect([thirty.defId, thirty.maxHp, thirty.damage]).toEqual([one.defId, one.maxHp, one.damage]);
    const more = levelStatMultipliers(99).hp / levelStatMultipliers(30).hp;
    expect(top.maxHp / one.maxHp).toBeCloseTo(more, 1);
    expect(top.damage / one.damage).toBeCloseTo(more, 0);
  });
});

describe("in words", () => {
  it("gear quotes what it does on its wearer", () => {
    const key = makeItemKey("venom_fang", "legendary", 3);
    const [bare, worn] = [describeItemKey(key), describeItemKey(key, 99)];
    expect(worn).not.toEqual(bare);
    expect(describeItemKey(key, 1)).toEqual(bare);
  });

  it("a boon's flat numbers go up with the warband past 30, its shares do not", () => {
    const step = { frac: 1, cumBefore: 0, cumAfter: 1 };
    expect(boonDescription("bulwark", 1, { ...step, grown: 2 })).toContain("150 HP");
    expect(boonStackSummary("bulwark", 3, 1, 2).join(" ")).toContain("150 HP");
    expect(boonDescription("hardy", 1, { ...step, grown: 2 })).toBe(boonDescription("hardy", 1, step));
  });
});

describe("on its page", () => {
  it("every amount is written as it is at that level, and nothing of the marks is left", () => {
    for (const id of DECKABLE_UNIT_IDS) for (const level of [1, 45, 99]) {
      for (const s of unitFacts(id, totalXpForLevel(level)).skills) expect(s.text, `${id} ${s.name}`).not.toMatch(/[{}]|NaN/);
    }
    for (const a of Object.values(ABILITIES)) expect(spoken(a.description, 1, 0)).not.toMatch(/[{}]/);
    expect(spoken("{h6} every 2s ({h6*4} total)", 1, 0)).toBe("6 every 2s (24 total)");
    const mend = (level: number) => unitFacts("healer", totalXpForLevel(level)).skills[0];
    expect(mend(1).text).toContain("for 32.");
    expect(mend(60).text).toContain(`for ${grownHeal(at("healer", 60), 32)}.`);
  });

  it("its own ability says what its rank does and when the next comes; a creature's does not", () => {
    const rank = (id: string, level: number) => unitFacts(id, totalXpForLevel(level)).skills.map((s) => s.rank);
    expect(rank("knight", 1)[0]).toBe("At Lv 20: 8% stronger, ready 3% sooner.");
    expect(rank("knight", 45)[0]).toBe("Rank 2: 16% stronger, ready 6% sooner. Rank 3 at Lv 60.");
    expect(rank("ranger", 99)[0]).toBe("Rank 5: 40% stronger.");
    expect(rank("priest", 45).slice(1).every((r) => r === undefined)).toBe(true);
    expect(unitFacts("bloater").skills.every((s) => s.rank === undefined)).toBe(true);
  });
});
