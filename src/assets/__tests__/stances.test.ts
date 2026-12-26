// The Collection's cards are painted once, off screen, while the player is still
// at Home. Whatever they ask for then has to come by itself, and soon.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fetchFirst, getPixelFrame, getStance, hasStance, preloadStances, resetPixelSprites, subscribeSpriteLoad } from "@/assets/imageSprites";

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

  it("never stands in for a unit that walks or turns", async () => {
    preloadStances(["orc"]);
    await manifestComes();
    await arrive();
    expect(getPixelFrame("orc", 0, "idle", 0)).not.toBeNull();
    expect(getPixelFrame("orc", 2, "idle", 0)).toBeNull();
    expect(getPixelFrame("orc", 0, "walk", 0)).toBeNull();
  });
});
