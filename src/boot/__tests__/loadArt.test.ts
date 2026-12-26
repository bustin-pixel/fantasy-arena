import { describe, expect, it } from "vitest";
import { arenaShape } from "@/components/battle/fit";
import { dungeonFirst, loadDungeons } from "@/boot/dungeonArt";
import { loadArt, type ArtFile, type Fetch } from "@/boot/loadArt";
import { planArt, type ArtList } from "@/boot/plan";
import { DUNGEONS } from "@/data/dungeons";
import { DECKABLE_UNIT_IDS } from "@/data/units";

const files = (n: number, name = "f"): ArtFile[] => Array.from({ length: n }, (_, i) => ({ path: `${name}${i}`, bytes: 100 + i }));
const here: Fetch = async () => ({ ok: true, arrayBuffer: async () => null });
const pause = async () => {};

describe("loadArt", () => {
  it("asks for every file once and climbs to exactly 1", async () => {
    const asked: string[] = [];
    const seen: number[] = [];
    const get: Fetch = (path, priority) => (asked.push(path), here(path, priority));
    expect(await loadArt(files(200), (p) => seen.push(p), { get, pause })).toBe(true);
    expect(new Set(asked).size).toBe(200);
    expect(asked).toHaveLength(200);
    expect(seen).toEqual([...seen].sort((a, b) => a - b));
    expect(seen[seen.length - 1]).toBeCloseTo(1, 10);
  });

  it("tries again when a file drops, and counts it as here", async () => {
    let goes = 0;
    const get: Fetch = async (path, priority) => {
      if (path === "f7" && ++goes < 3) throw new Error("dropped");
      return here(path, priority);
    };
    expect(await loadArt(files(50), () => {}, { get, pause })).toBe(true);
    expect(goes).toBe(3);
  });

  it("does without a file the server hasn't got", async () => {
    let goes = 0;
    let last = 0;
    const get: Fetch = async (path, priority) => (path === "f3" ? (goes++, { ok: false, arrayBuffer: async () => null }) : here(path, priority));
    expect(await loadArt(files(50), (p) => (last = p), { get, pause })).toBe(true);
    expect(goes).toBe(1);
    expect(last).toBeCloseTo(1, 10);
  });

  it("lets the player in when the connection is gone, and says it is not finished", async () => {
    let goes = 0;
    const get: Fetch = async () => {
      goes++;
      throw new Error("offline");
    };
    expect(await loadArt(files(3000), () => {}, { get, pause })).toBe(false);
    expect(goes).toBeLessThan(400);
  });
});

describe("loadDungeons", () => {
  const dungeons = [
    { id: "a", files: files(60, "a") },
    { id: "b", files: files(60, "b") },
    { id: "c", files: [...files(60, "c"), ...files(3, "a")] },
  ];

  it("takes them in order, each file once", async () => {
    const asked: string[] = [];
    expect(await loadDungeons(dungeons, (path, p) => (asked.push(path), here(path, p)))).toBe(true);
    expect(asked).toEqual([...files(60, "a"), ...files(60, "b"), ...files(60, "c")].map((f) => f.path));
  });

  it("puts the one being looked at in front, and still gets to the rest", async () => {
    const asked: string[] = [];
    const get: Fetch = (path, p) => {
      asked.push(path);
      if (asked.length === 10) dungeonFirst("c");
      return here(path, p);
    };
    expect(await loadDungeons(dungeons, get)).toBe(true);
    expect(asked.slice(0, 10).every((p) => p[0] === "a")).toBe(true);
    expect(asked.slice(10, 70).every((p) => p[0] === "c")).toBe(true);
    expect(new Set(asked).size).toBe(180);
    expect(asked).toHaveLength(180);
  });
});

describe("planArt", () => {
  const rooms = ["wilds", "wilds2", "wilds3", "wilds4", "depths", "solo_depths"];
  const list: ArtList = {
    folders: {
      "sprites/keep/": { "home.png": 1, "home_wide.png": 1 },
      "sprites/forge/smithy/": { "wide.png": 1, "wide_lamps.png": 1, "room.png": 1 },
      "arenas/": Object.fromEntries(rooms.flatMap((r) => ["tall", "w3"].flatMap((s) => [[`${r}_${s}.json`, 1], [`${r}_${s}.png`, 1]]))),
    },
    units: { knight: { "k.png": 1 }, dire_wolf: { "wolf.png": 1 }, skeleton: { "bones.png": 1 } },
  };
  const paths = (l: readonly ArtFile[]) => l.map((f) => f.path);

  it("keeps the menus, the units, the solo arenas and the Depths for the gate", () => {
    const { hub } = planArt(list, "tall", true);
    expect(paths(hub).sort()).toEqual(["arenas/depths_tall.json", "arenas/depths_tall.png", "arenas/solo_depths_tall.json", "arenas/solo_depths_tall.png", "sprites/forge/smithy/room.png", "sprites/keep/home.png", "sprites/pixel/bones.png", "sprites/pixel/k.png"]);
    expect(paths(planArt(list, "w3", false).hub)).toContain("sprites/keep/home_wide.png");
  });

  it("gives every other dungeon its rooms, and the monsters that are not here yet", () => {
    const { dungeons } = planArt(list, "tall", true);
    // The skeletons walk the Bonefields too.
    expect(dungeons.flatMap((d) => paths(d.files)).filter((p) => /depths|bones/.test(p))).toEqual([]);
    const wilds = paths(dungeons.find((d) => d.id === "wilds")!.files);
    expect(wilds).toHaveLength(9);
    expect(wilds).toContain("sprites/pixel/wolf.png");
  });

  it("has one picture of every monster at the gate, and does not fetch it twice", () => {
    const wolf = { folders: {}, units: { dire_wolf: { "blender/dire_wolf_s_idle.png?v=3": 1, "blender/dire_wolf_n_idle.png?v=3": 1, "blender/dire_wolf_s.png?v=3": 1 } } };
    const { hub, dungeons } = planArt(wolf, "tall", true);
    expect(paths(hub)).toEqual(["sprites/pixel/blender/dire_wolf_s_idle.png?v=3"]);
    expect(paths(dungeons.find((d) => d.id === "wilds")!.files).sort()).toEqual(["sprites/pixel/blender/dire_wolf_n_idle.png?v=3", "sprites/pixel/blender/dire_wolf_s.png?v=3"]);
  });

  it("never leaves a playable unit for later", () => {
    const every: ArtList = { folders: {}, units: Object.fromEntries(DECKABLE_UNIT_IDS.map((id) => [id, { [`${id}.png`]: 1 }])) };
    expect(planArt(every, "tall", true).hub).toHaveLength(DECKABLE_UNIT_IDS.length);
    expect(Object.keys(DUNGEONS)).toEqual(["depths", ...planArt(every, "tall", true).dungeons.map((d) => d.id)]);
  });
});

// What real battles were measured to use (tools/blender-sprites/check/arenasize.cjs).
describe("arenaShape", () => {
  it.each([
    [390, 664, 2, false, "w1"],
    [390, 844, 2, false, "tall"],
    [430, 932, 2, false, "tall"],
    [820, 1180, 2, false, "w2"],
    [1366, 768, 1, true, "w3"],
    [1920, 1080, 1, true, "w1"],
    [2560, 1440, 1, true, "w2"],
  ] as const)("%ix%i@%i mouse %s is fought in %s", (w, h, dpr, mouse, shape) => {
    expect(arenaShape(w, h, dpr, mouse)).toBe(shape);
  });
});
