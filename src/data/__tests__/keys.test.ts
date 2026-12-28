// The rules of a key, apart from any fight (data/keys), and what becomes of one in the save.
import { describe, expect, it } from "vitest";
import { bodyguardOf, DUNGEON_IDS, getDungeon, monsterLevelFor, recommendedLevel } from "@/data/dungeons";
import { firstKey, keyAfterLoss, keyAfterWin, keyCrowd, keyLevel, keyRoom, TWISTS, twistsOf, type TwistId } from "@/data/keys";
import { goDeeper, makeRun } from "@/data/dungeonRun";
import { getUnitDef } from "@/data/units";
import { applyBattleGrant } from "@/meta/battleGrant";
import { keyChest, keyShards } from "@/meta/economy";
import { computeBattleRewards } from "@/meta/rewards";
import { dungeonFacts, picksOf } from "@/components/atlas/atlasRules";
import { DEFAULT_SAVE, keyOf, migrateSave, type PlayerSave } from "@/state/persistence";

const KEYS = Array.from({ length: 30 }, (_, i) => i + 1);
const done = { highestClearedFloor: 9, clearedTiers: { hard: true, elite: true } };
const saveWith = (dungeons: PlayerSave["dungeons"]): PlayerSave => ({ ...DEFAULT_SAVE, dungeons: { ...DEFAULT_SAVE.dungeons, ...dungeons } });

describe("what a key is", () => {
  it("is level 85 at +1 and 99 at +8, and goes on", () => {
    expect([1, 2, 8, 12].map(keyLevel)).toEqual([85, 87, 99, 107]);
    const d = getDungeon("wilds");
    expect(monsterLevelFor(d, "fodder", "elite", 8)).toBe(99);
    expect(monsterLevelFor(d, "boss", "elite", 8)).toBe(100);
    expect(recommendedLevel(d, "elite", 1)).toBe(88);
    expect(recommendedLevel(d, "elite", 12)).toBe(99); // no warband gets any higher
    expect(monsterLevelFor(d, "fodder", "elite", 0)).toBe(d.levels.elite);
  });

  it("brings 5 % more monsters with every +, twice as many at most", () => {
    expect(keyCrowd(0)).toBe(1);
    expect(keyCrowd(1)).toBeCloseTo(1.05);
    expect(keyCrowd(10)).toBeCloseTo(1.5);
    expect([20, 21, 90].map(keyCrowd)).toEqual([2, 2, 2]);
    // Seven at a time without a key, nine at most with one.
    expect([0, 1, 4, 5, 9, 10, 60].map(keyRoom)).toEqual([0, 0, 0, 1, 1, 2, 2]);
  });

  it("goes up one, two if nobody fell, and down one, never under +1", () => {
    expect([keyAfterWin(4, true), keyAfterWin(4, false), keyAfterLoss(4), keyAfterLoss(1)]).toEqual([5, 6, 3, 1]);
  });
});

describe("the twists of a dungeon", () => {
  it("are none at +1, one from +2 and two different ones from +5, always the same", () => {
    for (const id of DUNGEON_IDS) {
      const d = getDungeon(id);
      for (const key of KEYS) {
        const t = twistsOf(d, key);
        expect(t.length, `${id} +${key}`).toBe(key < 2 ? 0 : key < 5 ? 1 : 2);
        expect(new Set(t).size).toBe(t.length);
        expect(twistsOf(d, key)).toEqual(t);
      }
    }
  });

  it("all turn up in the first few keys, and change with every +", () => {
    for (const id of DUNGEON_IDS) {
      const d = getDungeon(id);
      const seen = new Set(KEYS.slice(1, 5).flatMap((k) => twistsOf(d, k)));
      expect(seen.size, id).toBe(d.bossGrips ? 4 : 3);
      for (const k of KEYS.slice(1)) expect(twistsOf(d, k), `${id} +${k}`).not.toEqual(twistsOf(d, k + 1));
    }
    // Not every dungeon has the same one.
    expect(new Set(DUNGEON_IDS.map((id) => twistsOf(getDungeon(id), 2)[0])).size).toBeGreaterThan(2);
  });

  it("have Iron Grip only where the boss takes hold of somebody", () => {
    for (const id of DUNGEON_IDS) {
      const d = getDungeon(id);
      expect(KEYS.some((k) => twistsOf(d, k).includes("iron_grip")), id).toBe(!!d.bossGrips);
    }
  });

  it("have a bodyguard of the dungeon's own, no boss and nobody who shields others", () => {
    for (const id of DUNGEON_IDS) {
      const d = getDungeon(id);
      const guard = bodyguardOf(d);
      expect(Object.keys(d.tiers[d.tiers.length - 1].monsters), id).toContain(guard);
      expect(getUnitDef(guard)).toBeTruthy();
    }
    expect(bodyguardOf(getDungeon("bonefields"))).toBe("skeleton");
  });

  it("have a name and a line each", () => {
    for (const t of Object.keys(TWISTS) as TwistId[]) expect(TWISTS[t].name && TWISTS[t].says).toBeTruthy();
  });
});

describe("the key held for a dungeon", () => {
  it("is none until its Elite is done, then +1, or half the highest there is", () => {
    expect(keyOf(DEFAULT_SAVE, "wilds")).toBe(0);
    expect(keyOf(saveWith({ wilds: { highestClearedFloor: 9, clearedTiers: { hard: true } } }), "wilds")).toBe(0);
    expect(keyOf(saveWith({ wilds: done }), "wilds")).toBe(1);
    expect(keyOf(saveWith({ wilds: done, depths: { ...done, key: 9 } }), "wilds")).toBe(4);
    expect(keyOf(saveWith({ wilds: { ...done, key: 2 }, depths: { ...done, key: 9 } }), "wilds")).toBe(2);
    expect(firstKey([])).toBe(1);
  });

  it("is kept by the save, and put right if it is nonsense", () => {
    const after = (key: unknown, d: object = done) => migrateSave({ ...DEFAULT_SAVE, dungeons: { wilds: { ...d, key } } } as unknown as PlayerSave).dungeons.wilds.key;
    expect(after(7)).toBe(7);
    expect(after(3.9)).toBe(3);
    expect(after(-4)).toBe(1);
    expect(after("12")).toBeUndefined();
    expect(after(NaN)).toBeUndefined();
    expect(after(7, { highestClearedFloor: 9, clearedTiers: { hard: true } })).toBeUndefined();
  });
});

describe("a run at a key", () => {
  it("is on Elite, and remembers on the way whether anybody fell", () => {
    const run = makeRun("wilds", getDungeon("wilds"), 5, "elite", 4);
    expect([run.key, run.tier, run.fallen]).toEqual([4, "elite", false]);
    expect(makeRun("wilds", getDungeon("wilds"), 5).key).toBe(0);
    const way = { kind: "normal", omen: "normal" } as unknown as Parameters<typeof goDeeper>[1];
    const on = goDeeper(run, way, {});
    expect([on.key, on.fallen]).toEqual([4, false]);
    const hurt = goDeeper(on, way, { fell: true });
    expect(goDeeper(hurt, way, {}).fallen).toBe(true);
  });

  const pay = (over: Partial<Parameters<typeof computeBattleRewards>[0]>) =>
    computeBattleRewards({ mode: "depths", floor: 6, dungeonId: "wilds", outcome: "victory", unlockedUnits: [], chestSeed: 3, isBoss: true, bossCleared: true, tier: "elite", key: 4, warbandLevel: 95, ...over });

  it("pays for its boss every time, and more the higher it was", () => {
    for (const bossCleared of [true, false]) {
      const r = pay({ bossCleared });
      expect(r.chest?.tier).toBe(keyChest(4));
      expect(r.shards).toBe(keyShards(4));
      expect(r.firstClear).toBe(false);
    }
    expect([keyChest(1), keyChest(5)]).toEqual(["arcane", "dragon"]);
    expect(pay({ key: 9 }).shards).toBeGreaterThan(pay({ key: 4 }).shards);
    expect(pay({ key: 9 }).xp).toBeGreaterThan(pay({ key: 4 }).xp);
    expect(pay({ key: 4 }).xp).toBeGreaterThan(pay({ key: 0 }).xp);
  });

  it("turns the key when it is over, and not before", () => {
    expect(pay({}).key).toEqual({ from: 4, to: 6, clean: true });
    expect(pay({ anyFell: true }).key).toEqual({ from: 4, to: 5, clean: false });
    for (const outcome of ["defeat", "draw"] as const)
      for (const isBoss of [true, false]) expect(pay({ outcome, isBoss, anyFell: true }).key, outcome).toEqual({ from: 4, to: 3, clean: false });
    // (Lost to the mimic: a treasure room only comes here when the band has fallen.)
    expect(pay({ outcome: "defeat", isBoss: false, encounter: "treasure_room", anyFell: true }).key).toEqual({ from: 4, to: 3, clean: false });
    expect(pay({ isBoss: false }).key).toBeUndefined();
    expect(pay({ key: 0 }).key).toBeUndefined();
  });

  it("puts the new key in the save, in the same go as what it paid", () => {
    const save = saveWith({ wilds: { ...done, key: 4 }, depths: { ...done, key: 9 } });
    const grant = (rewards: ReturnType<typeof pay>) => applyBattleGrant(save, rewards, { mode: "depths", floor: 6, dungeonId: "wilds", deck: [], outcome: "victory", tier: "elite", cycles: { week: 1, month: 1 } } as unknown as Parameters<typeof applyBattleGrant>[2]);
    const won = grant(pay({}));
    expect(won.dungeons.wilds).toEqual({ ...done, key: 6 });
    expect(won.dungeons.depths).toEqual({ ...done, key: 9 });
    expect(grant(pay({ outcome: "defeat" })).dungeons.wilds.key).toBe(3);
    expect(grant(pay({ isBoss: false })).dungeons.wilds.key).toBe(4);
    expect(save.dungeons.wilds.key).toBe(4);
  });
});

describe("the dungeon's card", () => {
  it("shows the key from the day Elite is open, locked till Elite is done", () => {
    expect(picksOf(DEFAULT_SAVE, "wilds")).not.toContain("key");
    const open = saveWith({ wilds: { highestClearedFloor: 9, clearedTiers: { hard: true } } });
    const pill = (save: PlayerSave) => dungeonFacts(save, getDungeon("wilds"), "elite", 80).tiers.find((t) => t.id === "key");
    expect(pill(open)).toMatchObject({ label: "Key", open: false, why: "Clear Elite first" });
    expect(pill(saveWith({ wilds: { ...done, key: 3 } }))).toMatchObject({ label: "+3", open: true });
  });

  it("says what it brings, what it pays and what may become of it", () => {
    const f = dungeonFacts(saveWith({ wilds: { ...done, key: 6 } }), getDungeon("wilds"), "key", 90);
    expect(f.key).toBe(6);
    expect(f.twists[0]).toBe("30% more monsters");
    expect(f.twists).toHaveLength(3);
    expect(f.reward).toBe("Slay the boss for a Dragon's Hoard + 4 \u25c6");
    expect(f.bonus).toContain("Win: +7, or +8 if nobody falls. Lose: +5");
    expect(f.foes[0].level).toBe(95);
    expect(dungeonFacts(saveWith({ wilds: done }), getDungeon("wilds"), "key", 90).bonus).toContain("Lose: it stays");
    expect(dungeonFacts(saveWith({ wilds: { ...done, key: 6 } }), getDungeon("wilds"), "elite", 90)).toMatchObject({ key: 0, twists: [] });
  });
});
