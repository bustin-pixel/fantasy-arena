import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { arenaShape } from "@/components/battle/fit";
import { dungeonFirst, loadDungeons } from "@/boot/dungeonArt";
import { fromNet, loadArt, type ArtFile, type Fetch } from "@/boot/loadArt";
import { planArt, type ArtList } from "@/boot/plan";
import { DUNGEONS } from "@/data/dungeons";
import { DECKABLE_UNIT_IDS } from "@/data/units";

const files = (n: number, name = "f"): ArtFile[] => Array.from({ length: n }, (_, i) => ({ path: `${name}${i}`, bytes: 100 + i }));
const here: Fetch = async () => {};
const pause = async () => {};

describe("loadArt", () => {
  it("asks for every file once and climbs to exactly 1", async () => {
    const asked: string[] = [];
    const seen: number[] = [];
    const get: Fetch = async (path) => void asked.push(path);
    expect(await loadArt(files(200), (p) => seen.push(p), { get, pause })).toBe(true);
    expect(new Set(asked).size).toBe(200);
    expect(asked).toHaveLength(200);
    expect(seen).toEqual([...seen].sort((a, b) => a - b));
    expect(seen[seen.length - 1]).toBeCloseTo(1, 10);
  });

  it("tries again when a file drops, and counts it as here", async () => {
    let goes = 0;
    const get: Fetch = async (path) => {
      if (path === "f7" && ++goes < 3) throw new Error("dropped");
    };
    expect(await loadArt(files(50), () => {}, { get, pause })).toBe(true);
    expect(goes).toBe(3);
  });

  it("climbs while a big file is still coming, and never back when it drops half way", async () => {
    const seen: number[] = [];
    let goes = 0;
    const get: Fetch = async (_path, _priority, came) => {
      came(50);
      if (++goes === 1) throw new Error("dropped");
      // Its size was measured before the server packed it: a little more than it said.
      came(30);
      came(40);
    };
    expect(await loadArt([{ path: "boss", bytes: 100 }], (p) => seen.push(p), { get, pause })).toBe(true);
    expect(seen).toEqual([0.5, 0.8, 1]);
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

describe("a file over the net", () => {
  beforeEach(() => void vi.useFakeTimers());
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });
  /** Answers with this; the body, if any, brings a byte whenever `drip` is called. */
  const server = (status: number) => {
    let drip = () => {};
    let end = () => {};
    vi.stubGlobal("fetch", async (_src: string, { signal }: RequestInit) => {
      const body = new ReadableStream({
        start(c) {
          drip = () => c.enqueue(new Uint8Array(1));
          end = () => c.close();
          signal!.addEventListener("abort", () => c.error(new Error("aborted")));
        },
      });
      return new Response(body, { status });
    });
    return { drip: () => drip(), end: () => end() };
  };
  const wait = (ms: number) => vi.advanceTimersByTimeAsync(ms);

  it("does without one the server hasn't got, and asks a busy server again", async () => {
    server(404);
    await expect(fromNet("f", "auto", () => {})).resolves.toBeUndefined();
    for (const busy of [403, 429, 503]) {
      server(busy);
      await expect(fromNet("f", "auto", () => {})).rejects.toThrow(String(busy));
    }
  });

  it("waits for as long as anything comes, and no longer", async () => {
    const line = server(200);
    let bytes = 0;
    const slow = fromNet("slow", "auto", (n) => (bytes += n));
    await wait(0);
    // Two minutes for six bytes.
    for (let i = 0; i < 6; i++) {
      await wait(18_000);
      line.drip();
      await wait(1000);
    }
    line.end();
    await slow;
    expect(bytes).toBe(6);

    server(200);
    let lost = 0;
    fromNet("dead", "auto", () => {}).catch(() => lost++);
    await wait(19_000);
    expect(lost).toBe(0);
    await wait(21_000);
    expect(lost).toBe(1);
  });

  it("does not give up on one that waits for its turn behind another", async () => {
    server(200);
    let lost = 0;
    fromNet("behind", "auto", () => {}).catch(() => lost++);
    await wait(0);
    const line = server(200);
    void fromNet("before", "auto", () => {}).catch(() => {});
    for (let i = 0; i < 5; i++) {
      await wait(15_000);
      line.drip();
    }
    expect(lost).toBe(0);
    await wait(41_000);
    expect(lost).toBe(1);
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
    expect(await loadDungeons(dungeons, async (path) => void asked.push(path))).toBe(true);
    expect(asked).toEqual([...files(60, "a"), ...files(60, "b"), ...files(60, "c")].map((f) => f.path));
  });

  it("puts the one being looked at in front, and still gets to the rest", async () => {
    const asked: string[] = [];
    const get: Fetch = async (path) => {
      asked.push(path);
      if (asked.length === 10) dungeonFirst("c");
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
      "sprites/pixel/": { "stances.pack?v=a": 1 },
      "sprites/keep/": { "home.png": 1, "home_wide.png": 1 },
      "sprites/forge/smithy/": { "wide.png": 1, "wide_lamps.png": 1, "room.png": 1 },
      "arenas/": Object.fromEntries(rooms.flatMap((r) => ["tall", "w3"].flatMap((s) => [[`${r}_${s}.json`, 1], [`${r}_${s}.png`, 1]]))),
    },
    units: { knight: { "knight.pack?v=3": 1 }, dire_wolf: { "wolf.pack": 1 }, skeleton: { "bones.pack": 1 } },
  };
  const paths = (l: readonly ArtFile[]) => l.map((f) => f.path);

  it("keeps the menus, the units, the solo arenas and the Depths for the gate", () => {
    const { hub } = planArt(list, "tall", true);
    expect(paths(hub).sort()).toEqual(["arenas/depths_tall.json", "arenas/depths_tall.png", "arenas/solo_depths_tall.json", "arenas/solo_depths_tall.png", "sprites/forge/smithy/room.png", "sprites/keep/home.png", "sprites/pixel/bones.pack", "sprites/pixel/knight.pack?v=3", "sprites/pixel/stances.pack?v=a"]);
    expect(paths(planArt(list, "w3", false).hub)).toContain("sprites/keep/home_wide.png");
  });

  it("gives every other dungeon its rooms, and the monsters that are not here yet", () => {
    const { dungeons } = planArt(list, "tall", true);
    // The skeletons walk the Bonefields too.
    expect(dungeons.flatMap((d) => paths(d.files)).filter((p) => /depths|bones/.test(p))).toEqual([]);
    const wilds = paths(dungeons.find((d) => d.id === "wilds")!.files);
    expect(wilds).toHaveLength(9);
    expect(wilds).toContain("sprites/pixel/wolf.pack");
  });

  it("brings what a monster may turn into along with it, not to the gate", () => {
    const some: ArtList = { folders: {}, units: Object.fromEntries(["abomination", "abomination_sewn1", "sewn_limb_leg"].map((id) => [id, { [`${id}.pack`]: 1 }])) };
    const { hub, dungeons } = planArt(some, "tall", true);
    expect(hub).toEqual([]);
    expect(dungeons.find((d) => d.id === "bonefields")!.files).toHaveLength(3);
  });

  it("never leaves a playable unit for later", () => {
    const every: ArtList = { folders: {}, units: Object.fromEntries(DECKABLE_UNIT_IDS.map((id) => [id, { [`${id}.pack`]: 1 }])) };
    expect(planArt(every, "tall", true).hub).toHaveLength(DECKABLE_UNIT_IDS.length);
    // (And the yard and the rift last of all.)
    expect([...Object.keys(DUNGEONS), "yard", "rift"]).toEqual(["depths", ...planArt(every, "tall", true).dungeons.map((d) => d.id)]);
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
