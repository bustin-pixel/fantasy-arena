// The Collection's cards are painted once, off screen, while the player is still
// at Home. Whatever they ask for then has to come by itself, and soon.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { canBeSeen, fetchFirst, getPixelFrame, getStance, hasStance, preloadEverybody, preloadStances, resetPixelSprites, subscribeSpriteLoad } from "@/assets/imageSprites";
import { shelf } from "@/assets/loadImage";
import { STANCE } from "@/boot/plan";
import { DUNGEONS, dungeonBestiaryIds } from "@/data/dungeons";
import { UNITS } from "@/data/units";

const { readFileSync } = await import("node:fs" as string);

const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const strips = (id: string, kind: string) => Object.fromEntries(DIRS.map((d) => [d, { file: `${id}_${d}_${kind}.png`, frames: 8 }]));
const unit = (id: string) => ({
  cell: 80, anchor: [40, 72], version: 7, still: Object.fromEntries(DIRS.map((d) => [d, `${id}_${d}.png`])),
  idle: strips(id, "idle"), walk: strips(id, "walk"), attack: strips(id, "attack"), death: {}, corpse: {},
});
const IDS = ["orc", "knight", "rogue", "ranger"];

let asked: { src: string; onload?: () => void; onerror?: () => void }[] = [];
let sendManifest = (_: unknown) => {};
const settle = () => new Promise((r) => setTimeout(r, 0));
const arrive = async (which: (src: string) => boolean = () => true) => {
  for (const img of asked.splice(0)) which(img.src) ? img.onload?.() : asked.push(img);
  await settle();
};
const names = () => asked.map((i) => i.src.replace(/^.*\//, "")).sort();
const manifestComes = async () => {
  sendManifest({ ok: true, json: async () => Object.fromEntries(IDS.map((id) => [id, unit(id)])) });
  await settle();
};

beforeEach(() => {
  resetPixelSprites();
  asked = [];
  vi.stubGlobal("fetch", () => new Promise((r) => (sendManifest = r)));
  vi.stubGlobal("Image", class {
    src = "";
    constructor() {
      asked.push(this);
    }
  });
});
afterEach(() => vi.unstubAllGlobals());

describe("how units stand in the menus", () => {
  it("comes for whoever asked before the manifest was here, without asking twice", async () => {
    expect(getStance("orc", 0)).toBeNull();
    const rang = vi.fn();
    const off = subscribeSpriteLoad(rang);
    await manifestComes();
    expect(names()).toEqual(["orc_s_idle.png?v=7"]);
    await arrive();
    off();
    expect(rang).toHaveBeenCalled();
    expect(getStance("orc", 0.5)).toMatchObject({ sx: 320, cell: 80, ax: 40, ay: 72 });
  });

  it("takes one picture each, all of them before anybody's other ones", async () => {
    preloadStances(IDS);
    fetchFirst(["rogue"]);
    IDS.forEach((id) => getStance(id, 0));
    await manifestComes();
    expect(names()).toEqual(IDS.map((id) => `${id}_s_idle.png?v=7`).sort());
    await arrive((src) => !src.includes("ranger"));
    expect(names()).toEqual(["ranger_s_idle.png?v=7"]);
    expect([hasStance("orc"), hasStance("ranger")]).toEqual([true, false]);
    await arrive();
    // Then the rest: the warband's first, and what is here is not fetched again.
    expect(names()).toContain("rogue_n_attack.png?v=7");
    expect(names()).not.toContain("rogue_s_idle.png?v=7");
    expect(new Set(names().map((n) => n.split("_")[0])).size).toBe(2);
  });

  it("is told of once for a page full of units", async () => {
    const rang = vi.fn();
    const off = subscribeSpriteLoad(rang);
    preloadStances(IDS);
    await manifestComes();
    await arrive();
    off();
    expect(rang).toHaveBeenCalledTimes(1);
  });
});

describe("a unit whose pictures are not all here", () => {
  const name = (f: ReturnType<typeof getPixelFrame>) => f?.img.src.replace(/^.*\//, "").replace("?v=7", "");
  /** Lets the waits between two goes at a picture go by. */
  const wait = (ms: number) => vi.advanceTimersByTimeAsync(ms);
  const lose = async (which: (src: string) => boolean) => {
    for (const img of asked.splice(0)) which(img.src) ? img.onerror?.() : asked.push(img);
    await vi.advanceTimersByTimeAsync(0);
  };
  const come = async (which: (src: string) => boolean = () => true) => {
    for (const img of asked.splice(0)) which(img.src) ? img.onload?.() : asked.push(img);
    await vi.advanceTimersByTimeAsync(0);
  };
  const manifestIn = async () => {
    sendManifest({ ok: true, json: async () => Object.fromEntries(IDS.map((id) => [id, unit(id)])) });
    await vi.advanceTimersByTimeAsync(0);
  };
  beforeEach(() => void vi.useFakeTimers());
  afterEach(() => void vi.useRealTimers());

  it("is seen from its first picture on, whatever it does", async () => {
    preloadEverybody();
    await manifestIn();
    expect(names()).toEqual(IDS.map((id) => `${id}_s_idle.png?v=7`).sort());
    await come();
    for (const state of ["idle", "walk", "attack", "walk_attack", "dead"] as const)
      for (let dir = 0; dir < 8; dir++) expect(name(getPixelFrame("orc", dir, state, 0.4)), `${state} ${dir}`).toBe("orc_s_idle.png");
  });

  it("stands turned the right way before it hits out the wrong way", async () => {
    getPixelFrame("orc", 0, "walk", 0);
    await manifestIn();
    await come((src) => /orc_e\.png|orc_s_attack|orc_w_walk/.test(src));
    expect(name(getPixelFrame("orc", 2, "attack", 0))).toBe("orc_e.png");
    expect(name(getPixelFrame("orc", 2, "idle", 0))).toBe("orc_e.png");
    expect(name(getPixelFrame("orc", 0, "attack", 0))).toBe("orc_s_attack.png");
    expect(name(getPixelFrame("orc", 6, "walk", 0))).toBe("orc_w_walk.png");
  });

  it("is not lost with one picture, and only that one is asked for again", async () => {
    getPixelFrame("orc", 0, "walk", 0);
    await manifestIn();
    await come((src) => !src.includes("orc_n_attack"));
    for (const ms of [300, 900, 2000]) {
      await lose(() => true);
      await wait(ms);
      expect(names()).toEqual(["orc_n_attack.png?v=7"]);
    }
    await lose(() => true);
    expect(name(getPixelFrame("orc", 0, "attack", 0))).toBe("orc_s_attack.png");
    expect(name(getPixelFrame("orc", 4, "attack", 0))).toBe("orc_n.png");
    // Given up on for now; whoever draws it later has it asked for once more.
    expect(names()).toEqual([]);
    await wait(4000);
    getPixelFrame("orc", 4, "attack", 0);
    expect(names()).toEqual(["orc_n_attack.png?v=7"]);
    await come();
    expect(name(getPixelFrame("orc", 4, "attack", 0))).toBe("orc_n_attack.png");
  });

  it("holds up a battle only until that first picture is here", async () => {
    expect(canBeSeen("orc")).toBe(false);
    await manifestIn();
    expect([canBeSeen("orc"), canBeSeen("nobody")]).toEqual([false, true]);
    // Lost for good, it is asked for afresh a while later.
    for (const ms of [300, 900, 2000, 4000]) {
      await lose(() => true);
      expect(canBeSeen("orc")).toBe(false);
      await wait(ms);
    }
    expect(canBeSeen("orc")).toBe(false);
    expect(names()).toContain("orc_s_idle.png?v=7");
    await come();
    expect(canBeSeen("orc")).toBe(true);
  });

  it("tells whoever painted it early when the rest is here", async () => {
    preloadStances(["orc"]);
    await manifestIn();
    await come();
    getPixelFrame("orc", 2, "walk", 0);
    const rang = vi.fn();
    const off = subscribeSpriteLoad(rang);
    await come();
    off();
    expect(rang).toHaveBeenCalled();
    expect(name(getPixelFrame("orc", 2, "walk", 0))).toBe("orc_e_walk.png");
  });
});

describe("the real pictures", () => {
  // The loading screen knows a stance by its name (boot/plan STANCE).
  it("have everybody standing and facing us under the name the gate looks for", () => {
    const manifest = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8")) as Record<string, { idle?: { s?: { file: string } } }>;
    for (const [id, m] of Object.entries(manifest)) expect(m.idle?.s?.file ?? "", id).toMatch(STANCE);
    for (const d of Object.values(DUNGEONS)) for (const id of dungeonBestiaryIds(d)) expect(manifest[id], id).toBeDefined();
    for (const id of Object.keys(UNITS)) expect(manifest[id === "mirror_image" ? "archmage" : id], id).toBeDefined();
  });
});

describe("a picture asked for on every frame", () => {
  it("is fetched once, and once more after it would not come", async () => {
    vi.useFakeTimers();
    const get = shelf((n: string) => `fx/${n}.png`);
    for (let i = 0; i < 5; i++) expect(get("lid")).toBeNull();
    for (const ms of [300, 900, 2000, 4000]) {
      expect(asked).toHaveLength(1);
      asked.splice(0).forEach((img) => img.onerror?.());
      await vi.advanceTimersByTimeAsync(ms);
    }
    expect(get("lid")).toBeNull();
    asked.splice(0).forEach((img) => img.onload?.());
    await vi.advanceTimersByTimeAsync(0);
    expect(get("lid")).toMatchObject({ src: "fx/lid.png" });
    vi.useRealTimers();
  });
});
