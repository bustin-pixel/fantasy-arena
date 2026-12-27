// What is new about treasure rooms and hard paths (the user's picks, 2026-12-27): a hard
// path brings the boss nearer, a chest may be a mimic, a goblin may sit in the best one,
// and his map leads to where he hides it all.
import { describe, expect, it } from "vitest";
import { DUNGEONS, getDungeon } from "@/data/dungeons";
import { BOSSES_HEARD } from "@/audio/behindTheGate";
import { bossAfter, bossNearness, goDeeper, makeRun, NEAREST_BOSS, type DungeonRun } from "@/data/dungeonRun";
import { assignOmens, isHoard, omenFor, withMap, type OmenArrow } from "@/data/encounters";
import { BEST_CHEST, GOBLIN_CHANCE, MIMIC_CHANCE, mimicChance, roomSecret } from "@/data/roomSecrets";
import { CHEST_TIER_ORDER } from "@/meta/economy";
import { computeTreasureRewards, hoardTiers, sackChest } from "@/meta/rewards";
import { DELVE, firstHoardOwed } from "@/meta/guides";

const dungeon = getDungeon("depths");
const run = (over: Partial<DungeonRun> = {}): DungeonRun => ({ ...makeRun("depths", dungeon, 7), depth: 1, bossDepth: 8, ...over });
const HARD: OmenArrow = { kind: "cursed", omen: "ominous" };
const SAFE: OmenArrow = { kind: "normal", omen: "safe" };
const GOLD: OmenArrow = { kind: "treasure_room", omen: "treasure" };

describe("hard paths bring the boss nearer", () => {
  it("by one floor each, and nothing else does", () => {
    expect(goDeeper(run(), HARD).bossDepth).toBe(7);
    expect(goDeeper(run(), SAFE).bossDepth).toBe(8);
    expect(goDeeper(run(), GOLD).bossDepth).toBe(8);
  });

  it("counts by the sign, whatever was behind it", () => {
    expect(goDeeper(run(), { kind: "rare_spawn", omen: "ominous" }).bossDepth).toBe(7);
    expect(goDeeper(run(), { kind: "rare_spawn", omen: "safe" }).bossDepth).toBe(8);
  });

  it(`never before floor ${NEAREST_BOSS}, never onto the floor just entered, and never farther off`, () => {
    for (let boss = NEAREST_BOSS; boss <= 10; boss++)
      for (let depth = 1; depth < boss; depth++) {
        const next = bossAfter(boss, depth, "ominous");
        expect(next).toBeLessThanOrEqual(boss);
        expect(next).toBeGreaterThanOrEqual(Math.min(boss, NEAREST_BOSS));
        if (boss > depth + 1) expect(next).toBeGreaterThan(depth + 1);
      }
  });

  it("always hard, and the boss is met on floor 4 or 5 instead of up to 10", () => {
    for (let seed = 1; seed <= 200; seed++) {
      let r = makeRun("depths", dungeon, seed);
      while (r.depth < r.bossDepth) r = goDeeper(r, HARD);
      expect(r.depth).toBeGreaterThanOrEqual(NEAREST_BOSS);
      expect(r.depth).toBeLessThanOrEqual(6);
    }
  });

  it("is felt from two floors away", () => {
    expect([3, 5, 6, 7, 8].map((depth) => bossNearness(run({ depth })))).toEqual([0, 0, 2, 1, 0]);
  });
});

describe("what a treasure room hides", () => {
  const rooms = (nth: number, n = 6000) => Array.from({ length: n }, (_, i) => roomSecret(i * 7919 + 13, 3, nth));
  const share = (nth: number, kind: "mimic" | "goblin") => rooms(nth).filter((s) => s?.kind === kind).length / 6000;

  it("a mimic: 20, 40, 60, 80 in a hundred, by how many rooms this run has had", () => {
    expect([1, 2, 3, 4, 5, 9].map(mimicChance)).toEqual([...MIMIC_CHANCE, 0.8, 0.8]);
    for (const nth of [1, 2, 3, 4]) expect(share(nth, "mimic")).toBeCloseTo(MIMIC_CHANCE[nth - 1], 1);
  });

  it("the goblin: one in ten, whichever room it is, in the best chest", () => {
    for (const nth of [1, 4]) expect(share(nth, "goblin")).toBeCloseTo(GOBLIN_CHANCE, 1);
    for (const s of rooms(1)) if (s?.kind === "goblin") expect(s.chest).toBe(BEST_CHEST);
  });

  it("the mimic can be any of the three, and the same room always hides the same", () => {
    expect(new Set(rooms(4).filter((s) => s?.kind === "mimic").map((s) => s!.chest))).toEqual(new Set([0, 1, 2]));
    expect(roomSecret(99, 4, 2)).toEqual(roomSecret(99, 4, 2));
  });

  it("counts the rooms of this run only, by what is behind the sign", () => {
    let r = run();
    r = goDeeper(goDeeper(goDeeper(r, GOLD), { kind: "rare_spawn", omen: "treasure" }), GOLD);
    expect(r.rooms).toBe(2);
    expect(makeRun("depths", dungeon, 8).rooms).toBe(0);
  });

  it("has had its last treasure room once it has had a mimic, and only that", () => {
    const met = goDeeper(run(), SAFE, { mimic: true });
    expect(met.mimicMet).toBe(true);
    // for the whole run, whatever is taken after that, and not for the next one
    expect(goDeeper(goDeeper(met, HARD), GOLD).mimicMet).toBe(true);
    expect(goDeeper(run(), GOLD).mimicMet).toBe(false);
    expect(makeRun("depths", dungeon, 8).mimicMet).toBe(false);
    let rooms = 0;
    for (let seed = 1; seed <= 600; seed++) {
      const before = assignOmens(seed, dungeon, 3), after = assignOmens(seed, dungeon, 3, false, true, false);
      for (const way of ["up", "left", "right"] as const) {
        if (before[way].kind === "treasure_room") {
          rooms++;
          expect(after[way]).toEqual({ kind: "normal", omen: "safe" });
        } else if (before[way].kind !== "rare_spawn") expect(after[way]).toEqual(before[way]);
        expect(after[way].kind).not.toBe("treasure_room");
      }
    }
    expect(rooms).toBeGreaterThan(100);
  });

  it("leaves a player's very first treasure room alone", () => {
    const save = (seen: string[], battles: number) => ({ guides: { seen, battles } }) as unknown as Parameters<typeof firstHoardOwed>[0];
    expect(firstHoardOwed(save([], 3))).toBe(true);
    expect(firstHoardOwed(save([DELVE.hoard], 3))).toBe(false);
    expect(firstHoardOwed(save([], 10))).toBe(false);
  });
});

describe("the goblin's map", () => {
  it("shows one way more, honestly, and never costs the treasure when there is another to give", () => {
    for (let seed = 1; seed <= 300; seed++) {
      const plain = assignOmens(seed, dungeon, 3);
      const with_ = withMap(seed, plain);
      const maps = Object.values(with_).filter((a) => a.omen === "map");
      expect(maps).toHaveLength(1);
      expect(omenFor(maps[0].kind)).toBe("map");
      const gold = (o: typeof plain) => Object.values(o).filter((a) => a.omen === "treasure").length;
      if (Object.values(plain).some((a) => a.omen !== "treasure")) expect(gold(with_)).toBe(gold(plain));
    }
  });

  it("makes a boss who is next wait for one floor", () => {
    const at = run({ depth: 6, bossDepth: 7 });
    expect(goDeeper(at, { kind: "hideout", omen: "map" }, { map: true })).toMatchObject({ depth: 7, bossDepth: 8, encounter: "hideout", rooms: 0 });
    expect(goDeeper(run({ depth: 3 }), SAFE, { map: true }).bossDepth).toBe(8);
  });
});

describe("what the chests hold", () => {
  const at = (t: string) => CHEST_TIER_ORDER.indexOf(t as never);
  it("in his hideout each is a step better, and what he carried two better than the best", () => {
    expect(isHoard("hideout") && isHoard("treasure_room") && !isHoard("cursed")).toBe(true);
    for (const tier of ["normal", "hard", "elite"] as const) {
      const [room, den] = [hoardTiers("treasure_room", tier), hoardTiers("hideout", tier)];
      room.forEach((t, i) => expect(at(den[i])).toBe(Math.min(CHEST_TIER_ORDER.length - 1, at(t) + 1)));
      const best = Math.max(...room.map(at));
      expect(at(sackChest(5, tier, ["knight"]).tier)).toBe(Math.min(CHEST_TIER_ORDER.length - 1, best + 2));
    }
  });

  it("the mimic held nothing, and the other two are what they would have been", () => {
    const of = (mimic?: number) => computeTreasureRewards({ floor: 3, highestClearedFloor: 5, chestSeed: 77, unlockedUnits: ["knight"], mimic }).chests;
    const honest = of();
    expect(honest).toHaveLength(3);
    for (const m of [0, 1, 2]) of(m).forEach((c, i) => expect(c.contents).toEqual(i === m ? [] : honest[i].contents));
  });
});

it("every boss has a voice of its own behind the gate", () => {
  for (const d of Object.values(DUNGEONS)) for (const t of d.tiers) expect(BOSSES_HEARD).toContain(t.boss);
});
