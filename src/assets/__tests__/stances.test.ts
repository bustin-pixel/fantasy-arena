// The Collection's cards are painted once, off screen, while the player is still
// at Home. Whatever they ask for then has to come by itself, and soon.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { OTHER_BODIES } from "@/assets/bodies";
import { canBeSeen, fetchFirst, getPixelFrame, getStance, hasStance, preloadEverybody, preloadStances, resetPixelSprites, subscribeSpriteLoad } from "@/assets/imageSprites";
import { shelf } from "@/assets/loadImage";
import { DUNGEONS, dungeonBestiaryIds } from "@/data/dungeons";
import { DRAWN_AS, UNITS } from "@/data/units";

const { readFileSync } = await import("node:fs" as string);

const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const strips = (id: string, kind: string) => Object.fromEntries(DIRS.map((d) => [d, { file: `${id}_${d}_${kind}.png`, frames: 8 }]));
const unit = (id: string) => ({
  cell: 80, anchor: [40, 72], version: 7, still: Object.fromEntries(DIRS.map((d) => [d, `${id}_${d}.png`])),
  idle: strips(id, "idle"), walk: strips(id, "walk"), attack: strips(id, "attack"), death: {}, corpse: {},
});
const IDS = ["orc", "knight", "rogue", "ranger"];

/** Packs asked for and not yet here. A picture in one is, here, its own name. */
let asked: { src: string; how?: string; give: (r: unknown) => void; drop: () => void }[] = [];
/** Pictures that will not open. */
let broken = new Set<string>();
let sendManifest = (_: unknown) => {};
const text = new TextEncoder();
const packed = (files: string[]): ArrayBuffer => {
  const list = text.encode(JSON.stringify(files.map((n) => [n, n.length])));
  const all = new Uint8Array([...text.encode("FAPK"), list.length & 255, list.length >> 8, 0, 0, ...list, ...text.encode(files.join(""))]);
  return all.buffer;
};
const inside = (src: string): string[] => {
  const id = /([a-z]+)\.pack/.exec(src)![1];
  if (id === "stances") return IDS.map((i) => `${i}_s_idle.png`);
  return DIRS.flatMap((d) => ["", "_idle", "_walk", "_attack"].map((kind) => `${id}_${d}${kind}.png`));
};
const names = () => asked.map((i) => i.src.replace(/^.*\//, "").replace(/\?v=\w+$/, "")).sort();
const settle = () => new Promise((r) => setTimeout(r, 0));
/** Packs come in; `has` says with which of their pictures. */
const hand = (which: (src: string) => boolean = () => true, has: (file: string) => boolean = () => true) => {
  for (const a of asked.splice(0)) which(a.src) ? a.give({ ok: true, arrayBuffer: async () => packed(inside(a.src).filter(has)) }) : asked.push(a);
};
const arrive = async (which?: (src: string) => boolean) => {
  hand(which);
  await settle();
};
const everyUnit = { ok: true, json: async () => Object.fromEntries(IDS.map((id) => [id, unit(id)])) };
const manifestComes = async () => {
  sendManifest(everyUnit);
  await settle();
};

beforeEach(() => {
  resetPixelSprites();
  asked = [];
  broken = new Set();
  vi.stubGlobal("fetch", (src: string, how?: RequestInit) =>
    new Promise((give, drop) => (src.includes("manifest") ? (sendManifest = give) : asked.push({ src, how: how?.cache, give, drop: () => drop(new Error("dropped")) })))
  );
  vi.stubGlobal("Blob", class {
    constructor(public parts: Uint8Array[]) {}
  });
  vi.stubGlobal("URL", { createObjectURL: (b: { parts: Uint8Array[] }) => new TextDecoder().decode(b.parts[0]), revokeObjectURL: () => {} });
  vi.stubGlobal("Image", class {
    name = "";
    onload = () => {};
    onerror = () => {};
    get src() {
      return this.name;
    }
    set src(name: string) {
      this.name = name;
      queueMicrotask(() => (broken.has(name) ? this.onerror() : this.onload()));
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
    expect(names()).toEqual(["stances.pack"]);
    await arrive();
    off();
    expect(rang).toHaveBeenCalled();
    expect(getStance("orc", 0.5)).toMatchObject({ sx: 320, cell: 80, ax: 40, ay: 72 });
  });

  it("takes one pack for all of them, before anybody's other pictures", async () => {
    preloadStances(IDS);
    fetchFirst(["rogue"]);
    IDS.forEach((id) => getStance(id, 0));
    await manifestComes();
    expect(names()).toEqual(["stances.pack"]);
    expect(hasStance("orc")).toBe(false);
    await arrive();
    expect(IDS.map(hasStance)).toEqual([true, true, true, true]);
    // Then the rest, two at a time: the warband's first.
    expect(names()).toEqual(["orc.pack", "rogue.pack"]);
    await arrive((src) => src.includes("rogue"));
    expect(names()).toEqual(["knight.pack", "orc.pack"]);
    expect(asked.map((a) => a.src).join()).toContain("orc.pack?v=7");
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

describe("two attacks that do not strike in the same picture", () => {
  it("whoever has no run walks, and so does one whose run is not here yet", async () => {
    const orc = { ...unit("orc"), run: strips("orc", "run") };
    getPixelFrame("orc", 0, "run", 0);
    getPixelFrame("knight", 0, "run", 0);
    sendManifest({ ok: true, json: async () => ({ orc, knight: unit("knight") }) });
    await settle();
    await arrive((src) => src.includes("knight"));
    expect(getPixelFrame("knight", 2, "run", 0.3)!.img.src).toBe("knight_e_walk.png");
    hand(() => true);
    await settle();
    expect(getPixelFrame("orc", 2, "run", 0.3)!.img.src).toBe("orc_e_walk.png");
  });

  it("each shows its blow at the blow, and no tail of the last one once the next begins", async () => {
    const hit = (kind: string, h: number) => Object.fromEntries(Object.entries(strips("orc", kind)).map(([d, x]) => [d, { ...x, hit: h }]));
    const orc = { ...unit("orc"), attack: hit("attack", 4), attack_alts: [hit("walk", 3)] };
    getPixelFrame("orc", 0, "attack", 0);
    sendManifest({ ok: true, json: async () => ({ orc }) });
    await settle();
    for (let i = 0; i < 4; i++) await arrive();
    const seen = (landed: number, next: number) => {
      const out: string[] = [];
      for (let p = 0; p < 1; p += 1 / 64) {
        const f = getPixelFrame("orc", 0, "attack", p, { landed, next })!;
        const name = `${/attack|walk/.exec(f.img.src)![0]}${f.sx / 80}`;
        if (out[out.length - 1] !== name) out.push(name);
        // The time to the blow and from it is the main one's, whichever it is.
        expect(out.length > (landed ? 5 : 4), `at ${p}`).toBe(p >= 0.5);
      }
      return out.join(" ");
    };
    expect(seen(0, 0)).toBe("attack4 attack5 attack6 attack7 attack0 attack1 attack2 attack3");
    expect(seen(0, 1)).toBe("attack4 attack5 attack6 attack7 walk0 walk1 walk2");
    expect(seen(1, 0)).toBe("walk3 walk4 walk5 walk6 walk7 attack0 attack1 attack2 attack3");
  });
});

describe("a unit whose pictures are not all here", () => {
  const name = (f: ReturnType<typeof getPixelFrame>) => f?.img.src;
  /** Lets the waits between two goes at a pack go by. */
  const wait = (ms: number) => vi.advanceTimersByTimeAsync(ms);
  const lose = async () => {
    asked.splice(0).forEach((a) => a.drop());
    await wait(0);
  };
  const come = async (which?: (src: string) => boolean, has?: (file: string) => boolean) => {
    hand(which, has);
    await wait(0);
  };
  const manifestIn = async () => {
    sendManifest(everyUnit);
    await wait(0);
  };
  beforeEach(() => void vi.useFakeTimers());
  afterEach(() => void vi.useRealTimers());

  it("is seen from its first picture on, whatever it does", async () => {
    preloadEverybody();
    await manifestIn();
    expect(names()).toEqual(["stances.pack"]);
    await come();
    for (const state of ["idle", "walk", "attack", "walk_attack", "dead"] as const)
      for (let dir = 0; dir < 8; dir++) expect(name(getPixelFrame("orc", dir, state, 0.4)), `${state} ${dir}`).toBe("orc_s_idle.png");
  });

  it("stands turned the right way before it hits out the wrong way", async () => {
    getPixelFrame("orc", 0, "walk", 0);
    await manifestIn();
    await come((src) => src.includes("orc"), (file) => /orc_e\.png|orc_s_attack|orc_w_walk/.test(file));
    expect(name(getPixelFrame("orc", 2, "attack", 0))).toBe("orc_e.png");
    expect(name(getPixelFrame("orc", 2, "idle", 0))).toBe("orc_e.png");
    expect(name(getPixelFrame("orc", 0, "attack", 0))).toBe("orc_s_attack.png");
    expect(name(getPixelFrame("orc", 6, "walk", 0))).toBe("orc_w_walk.png");
  });

  it("is not lost with one picture, and is asked for again past the browser's cache", async () => {
    getPixelFrame("orc", 0, "walk", 0);
    await manifestIn();
    broken.add("orc_n_attack.png");
    expect(asked.map((a) => a.how)).toEqual(["default"]);
    await come();
    expect(name(getPixelFrame("orc", 0, "attack", 0))).toBe("orc_s_attack.png");
    expect(name(getPixelFrame("orc", 4, "attack", 0))).toBe("orc_n.png");
    expect(names()).toEqual([]);
    // A while later whoever draws it has it asked for once more.
    broken.clear();
    await wait(4000);
    getPixelFrame("orc", 4, "attack", 0);
    expect(asked.map((a) => [a.src.replace(/^.*\//, ""), a.how])).toEqual([["orc.pack?v=7", "reload"]]);
    await come();
    expect(name(getPixelFrame("orc", 4, "attack", 0))).toBe("orc_n_attack.png");
  });

  it("is asked for again when the line drops, or a page comes instead of the pack", async () => {
    getPixelFrame("orc", 0, "walk", 0);
    await manifestIn();
    for (const ms of [300, 900]) {
      expect(names()).toEqual(["orc.pack"]);
      await lose();
      await wait(ms);
    }
    asked.splice(0).forEach((a) => a.give({ ok: true, arrayBuffer: async () => text.encode("<!doctype html>").buffer }));
    await wait(2000);
    expect(names()).toEqual(["orc.pack"]);
    await come();
    expect(name(getPixelFrame("orc", 2, "walk", 0))).toBe("orc_e_walk.png");
  });

  it("holds up a battle only until that first picture is here", async () => {
    expect(canBeSeen("orc")).toBe(false);
    await manifestIn();
    expect([canBeSeen("orc"), canBeSeen("nobody")]).toEqual([false, true]);
    // Lost for good, it is asked for afresh a while later.
    for (const ms of [300, 900, 2000, 4000]) {
      await lose();
      expect(canBeSeen("orc")).toBe(false);
      await wait(ms);
    }
    expect(canBeSeen("orc")).toBe(false);
    expect(names()).toEqual(["stances.pack"]);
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
  it("have everybody that can turn up", () => {
    const manifest = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    for (const d of Object.values(DUNGEONS)) for (const id of dungeonBestiaryIds(d)) expect(manifest[id], id).toBeDefined();
    // (A sewn limb is always one of four; what the Elder Treant grows has no body, nor has a
    // piece of the Rune Golem's plates. Two sorts of picture of an Archmage are drawn as one, and
    // a Mage's ghost as who it was, a Warlock's brute as those of the rift.)
    const all = [...Object.keys(UNITS).filter((id) => !["sewn_limb", "root_cage", "sapling", "rune_plate", "dusk_warden", "choir_singer"].includes(id)), ...Object.values(OTHER_BODIES).flat()];
    for (const id of all) expect(manifest[{ mirror_image: "archmage", archmage_double: "archmage_rare", ...DRAWN_AS }[id] ?? id], id).toBeDefined();
  });
});

describe("a picture asked for on every frame", () => {
  it("is fetched once, and once more after it would not come", async () => {
    vi.useFakeTimers();
    let goes = 0;
    const get = shelf(async (n: string) => {
      if (++goes === 1) throw new Error("dropped");
      return { src: n } as HTMLImageElement;
    });
    for (let i = 0; i < 5; i++) expect(get("lid")).toBeNull();
    await vi.advanceTimersByTimeAsync(3900);
    expect(get("lid")).toBeNull();
    expect(goes).toBe(1);
    await vi.advanceTimersByTimeAsync(100);
    expect(get("lid")).toBeNull();
    await vi.advanceTimersByTimeAsync(0);
    expect(get("lid")).toMatchObject({ src: "lid" });
    expect(goes).toBe(2);
    vi.useRealTimers();
  });
});
