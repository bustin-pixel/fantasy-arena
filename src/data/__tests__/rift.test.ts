// The Burning Rift (data/rift): when its mountain opens, the one way down through it, what a save
// remembers of it, and who comes in its rooms. The fights with the King and the Prince themselves
// are in engine/__tests__/demonKing, demonGiant and demonPrince.

import { describe, expect, it } from "vitest";
import { dungeonRoom, dungeonRooms } from "@/assets/arenaArt";
import { pendingUnlocks } from "@/components/atlas/atlasSeen";
import { DUNGEON_IDS, DUNGEONS, getDungeon } from "@/data/dungeons";
import { goDeeper, isBossDepth, makeRun, type DungeonRun } from "@/data/dungeonRun";
import { RIFT, riftWay, storyBeaten } from "@/data/rift";
import { RIFT_IDS, UNITS } from "@/data/units";
import { MatchController } from "@/engine/MatchController";
import { applyBattleGrant } from "@/meta/battleGrant";
import { TIER_IDS } from "@/data/tiers";
import { DEFAULT_SAVE, isDungeonCleared, isTierCleared, keyOf, migrateSave, riftOpen, speedsOpen, tierOpen, type PlayerSave } from "@/state/persistence";

const save = (elite: readonly string[], more: PlayerSave["dungeons"] = {}): PlayerSave => ({
  ...structuredClone(DEFAULT_SAVE),
  // (The third round, and a seal breaks where the hero has won on Elite.)
  seals: { ...DEFAULT_SAVE.seals, round: "elite", before: ["healer", "archer"], hero: "knight", broken: [...elite], sold: elite.includes("rogues_den") },
  dungeons: { ...Object.fromEntries(DUNGEON_IDS.map((id) => [id, { highestClearedFloor: getDungeon(id).floors, clearedTiers: { hard: true, elite: elite.includes(id) } }])), rift: { highestClearedFloor: 5, clearedTiers: { hard: true } }, ...more },
});
/** As it is on the way through Normal, with these seals broken. */
const first = (broken: readonly string[]): PlayerSave => ({
  ...structuredClone(DEFAULT_SAVE),
  seals: { ...DEFAULT_SAVE.seals, hero: "knight", broken: [...broken], sold: broken.includes("rogues_den") },
  dungeons: Object.fromEntries(DUNGEON_IDS.map((id) => [id, { highestClearedFloor: getDungeon(id).floors }])),
});
const grant = (s: PlayerSave) =>
  applyBattleGrant(s, { gold: 0, xp: 0, chest: null, shards: 0, firstClear: true }, { mode: "depths", floor: 5, dungeonId: "rift", tier: "elite", outcome: "victory", cycles: { week: 2900, month: 24318 } });

describe("the story told once", () => {
  it("is over with the last boss of Normal: then Endless opens, with Hard, and not one step sooner", () => {
    expect(storyBeaten(DEFAULT_SAVE.dungeons)).toBe(false);
    // All nine dungeons, all nine seals, the stranger too.
    const before = first(DUNGEON_IDS);
    expect([storyBeaten(before.dungeons), riftOpen(before), tierOpen(before, "depths", "hard")]).toEqual([false, true, false]);
    const win = (outcome: "victory" | "defeat") =>
      applyBattleGrant(before, { gold: 0, xp: 0, chest: null, shards: 0, firstClear: outcome === "victory" }, { mode: "depths", floor: 5, boss: true, dungeonId: "rift", tier: "normal", outcome, cycles: { week: 2900, month: 660 } });
    expect(storyBeaten(win("defeat").dungeons)).toBe(false);
    const after = win("victory");
    expect([storyBeaten(after.dungeons), tierOpen(after, "depths", "hard")]).toEqual([true, true]);
  });
});

describe("when the mountain opens", () => {
  it("is after all nine seals have been broken, and not one sooner", () => {
    expect(riftOpen(DEFAULT_SAVE)).toBe(false);
    for (const id of DUNGEON_IDS) {
      expect(riftOpen(first(DUNGEON_IDS.filter((o) => o !== id))), id).toBe(false);
      expect(tierOpen(save(DUNGEON_IDS.filter((o) => o !== id)), "rift", "elite"), id).toBe(false);
    }
    expect(riftOpen(first(DUNGEON_IDS))).toBe(true);
    // On the difficulty of the round only, and where it has been won.
    expect(TIER_IDS.map((t) => tierOpen(first(DUNGEON_IDS), "rift", t))).toEqual([true, false, false]);
    expect(TIER_IDS.map((t) => tierOpen(save(DUNGEON_IDS), "rift", t))).toEqual([true, true, true]);
    // Winning everywhere is not it.
    expect(riftOpen({ ...first(DUNGEON_IDS), seals: DEFAULT_SAVE.seals })).toBe(false);
  });

  it("is shown on the map once", () => {
    const s = first(DUNGEON_IDS);
    const seen = Object.fromEntries(DUNGEON_IDS.map((id) => [id, s.dungeons[id].highestClearedFloor]));
    expect(pendingUnlocks(s, seen)).toEqual([expect.objectContaining({ dungeonId: "fallen_cathedral", unlockedDungeonIds: ["rift"] })]);
    expect(pendingUnlocks(s, { ...seen, rift: 1 })).toEqual([]);
    expect(pendingUnlocks(first(DUNGEON_IDS.slice(1)), seen)).toEqual([]);
  });

  it("makes it none of the nine", () => {
    expect(DUNGEON_IDS).not.toContain("rift");
    expect(DUNGEONS.rift).toBeUndefined();
    expect(getDungeon("rift")).toBe(RIFT);
  });
});

describe("a win over the King", () => {
  it("is kept, through a save and back, and gives no key", () => {
    const before = save(DUNGEON_IDS);
    expect(isTierCleared(before, "rift", "elite")).toBe(false);
    expect(speedsOpen(before, "depths", "rift", "elite")).toBe(false);
    const won = grant(before);
    const back = migrateSave(JSON.parse(JSON.stringify(won)));
    for (const s of [won, back]) {
      expect(isDungeonCleared(s, "rift")).toBe(true);
      expect(s.dungeons.rift.clearedTiers?.elite).toBe(true);
      expect(speedsOpen(s, "depths", "rift", "elite")).toBe(true);
      expect(keyOf(s, "rift")).toBe(0);
    }
    expect(won.dungeons.depths).toEqual(before.dungeons.depths);
  });
});

/** A whole run, always by the one way there is. */
function wayDown(seed: number): DungeonRun[] {
  const rooms = [makeRun("rift", RIFT, seed, "elite")];
  while (!isBossDepth(rooms[rooms.length - 1], rooms.length)) {
    if (rooms.length > 9) throw new Error("no end to it");
    rooms.push(goDeeper(rooms[rooms.length - 1], riftWay(seed, rooms.length + 1), { formation: [] }));
  }
  return rooms;
}

describe("the way down", () => {
  const runs = Array.from({ length: 400 }, (_, i) => wayDown(i * 7919 + 3));

  it("is four rooms and the throne, every time", () => {
    for (const rooms of runs) {
      expect(rooms.map((r) => r.depth)).toEqual([1, 2, 3, 4, 5]);
      expect(rooms.every((r) => ["normal", "rare_spawn"].includes(r.encounter))).toBe(true);
    }
  });

  it("has the Prince at home now and then, in his own hall and nowhere else", () => {
    const home = runs.filter((rooms) => rooms[3].encounter === "rare_spawn").length;
    expect(home / runs.length).toBeGreaterThan(0.1);
    expect(home / runs.length).toBeLessThan(0.2);
    for (const rooms of runs) for (const at of [0, 1, 2, 4]) expect(rooms[at].encounter).toBe("normal");
    // (His father hears of it in the next room.)
    for (const rooms of runs) expect(rooms[4].rareSpawned).toBe(rooms[3].encounter === "rare_spawn");
  });

  it("goes through a room of its own each time", () => {
    for (const turn of [0, 1]) expect([1, 2, 3, 4, 5].map((floor) => dungeonRoom("rift", floor, floor === 5, turn))).toEqual(dungeonRooms("rift"));
    expect(new Set(dungeonRooms("rift")).size).toBe(5);
  });
});

describe("its rooms", () => {
  const deck = ["knight", "berserker", "fire_mage", "healer"];
  const fight = (floor: number, over: object = {}, seed = floor * 31) => {
    const mc = new MatchController(seed, deck, [], { mode: "depths", dungeonId: "rift", floor, isBoss: floor === 5, tier: "elite", unitLevels: Object.fromEntries(deck.map((id) => [id, 88])), ...over });
    deck.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
    return mc;
  };

  it("send in the demons of that room, each in its own way, onto the floor", () => {
    for (const floor of [1, 2, 3, 4]) {
      const mine = Object.keys(RIFT.tiers[floor - 1].monsters);
      const met = new Map<string, string>();
      for (const seed of [1, 2, 3, 4]) {
        const mc = fight(floor, {}, seed * 7919);
        const [coming, here] = [new Set<string>(), new Set<string>()];
        for (let t = 0; t < 1200 && mc.phase !== "victory" && mc.phase !== "defeat"; t++) {
          mc.tick();
          for (const a of mc.state.arrivals ?? []) coming.add(a.unit.uid);
          for (const u of mc.state.units) {
            if (u.team !== "enemy") continue;
            if (!here.has(u.uid)) expect(coming, `${u.defId} in room ${floor}`).toContain(u.uid);
            here.add(u.uid);
            met.set(`${seed} ${u.uid}`, u.defId);
          }
        }
        expect(here.size, `room ${floor}`).toBeGreaterThan(3);
      }
      expect([...new Set(met.values())].sort(), `room ${floor}`).toEqual(mine.sort());
    }
  });

  it("have the Prince come alone with his court when he is at home", () => {
    const mc = fight(4, { encounter: "rare_spawn" });
    for (let t = 0; t < 400; t++) mc.tick();
    const foes = new Set(mc.state.units.filter((u) => u.team === "enemy").map((u) => u.defId));
    expect(foes).toContain("demon_prince");
    for (const id of Object.keys(RIFT.tiers[3].monsters)) if (id !== "rift_imp") expect(foes, id).not.toContain(id);
  });

  it("have nobody before the King in his", () => {
    const mc = fight(5);
    for (let t = 0; t < 400; t++) mc.tick();
    expect(mc.state.units.find((u) => u.team === "enemy")?.defId).toBe("demon_king");
  });

  it("know everybody who can come", () => {
    for (const t of RIFT.tiers) for (const id of [...Object.keys(t.monsters), t.boss]) {
      expect(RIFT_IDS, id).toContain(id);
      expect(UNITS[id], id).toBeDefined();
    }
  });
});
