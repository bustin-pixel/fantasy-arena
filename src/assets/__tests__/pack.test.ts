// Most pictures reach the game in packs (build/packs.ts writes them, pack.ts
// reads them). What comes out must be what was drawn, and all of it.

import { afterEach, describe, expect, it, vi } from "vitest";
import { openPack, unpack } from "@/assets/pack";

const fs = await import("node:fs" as string);
const { packsOf, packBytes, packSize } = await import("../../../build/packs" as string);
interface Made {
  path: string;
  unit?: string;
  stamp: string;
  files: { name: string; from: string }[];
}
const made: Made[] = packsOf("public", "abc");
const buffer = (p: Made): ArrayBuffer => new Uint8Array(packBytes("public", p)).buffer;
const manifest = JSON.parse(fs.readFileSync("public/sprites/pixel/manifest.json", "utf8"));

describe("the packs", () => {
  it("give back every picture as it was drawn", async () => {
    for (const p of made) {
      const all = buffer(p);
      expect(all.byteLength, p.path).toBe(packSize("public", p));
      const pack = unpack(all);
      expect([...pack.keys()], p.path).toEqual(p.files.map((f) => f.name));
      for (const f of p.files) {
        const [out, drawn] = [new Uint8Array(await pack.get(f.name)!.arrayBuffer()), fs.readFileSync(`public/${f.from}`)];
        if (drawn.compare(out) !== 0) expect.fail(`${f.name} is not what was drawn`);
      }
    }
  });

  // A colour list instead of four bytes a pixel is a third of the size for the same picture. The installers do it
  // (tools/blender-sprites/check/install*.cjs); for one put here by hand: node tools/blender-sprites/check/squeeze.cjs <file>
  it("hold pictures that are stored small", () => {
    const all = [...new Set(made.flatMap((p) => p.files.map((f) => f.from)))];
    expect(all.filter((f) => fs.readFileSync(`public/${f}`)[25] !== 3)).toEqual([]);
  });

  it("are one for each unit, one with everybody standing, and one for the entrances", () => {
    expect(made.map((p) => p.path)).toEqual(["sprites/pixel/stances.pack", ...Object.keys(manifest).map((id) => `sprites/pixel/${id}.pack`), "arenas/fx.pack"]);
    // A unit may not take the name of the one they share.
    expect(manifest.stances).toBeUndefined();
    // (With what plays round them as they face us, for whoever has that.)
    type Stands = { idle: { s: { file: string } }; aura?: { layers: { file: string; dir?: string }[] } };
    expect(made[0].files.map((f) => f.name)).toEqual((Object.values(manifest) as unknown as Stands[]).flatMap((m) => [m.idle.s.file, ...(m.aura?.layers ?? []).filter((l) => !l.dir || l.dir === "s").map((l) => l.file)]));
    expect(made[0].stamp).toBe("?v=abc");
    for (const p of made) if (p.unit) expect(p.stamp, p.unit).toBe(`?v=${manifest[p.unit].version}`);
  });

  it("have every picture the game can ask for", () => {
    const drawn = (fs.readdirSync("public/sprites/pixel", { recursive: true }) as string[]).filter((f) => f.endsWith(".png")).map((f) => f.replace(/\\/g, "/"));
    expect([...new Set(made.filter((p) => p.unit).flatMap((p) => p.files.map((f) => f.name)))].sort()).toEqual(drawn.sort());
    expect(made[made.length - 1].files.map((f) => f.name)).toEqual(fs.readdirSync("public/arenas/fx").sort());
  });
});

describe("a pack that is not whole", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });
  const good = buffer(made[1]);

  it("is known for what it is", () => {
    expect(() => unpack(good.slice(0, good.byteLength - 1))).toThrow("half a pack");
    expect(() => unpack(new TextEncoder().encode("<!doctype html><html>").buffer as ArrayBuffer)).toThrow("not a pack");
    expect(() => unpack(new ArrayBuffer(0))).toThrow("not a pack");
  });

  it("is fetched again, and not out of the browser's cache", async () => {
    vi.useFakeTimers();
    const how: unknown[] = [];
    vi.stubGlobal("fetch", async (_: string, { cache }: RequestInit) => {
      how.push(cache);
      return { ok: true, arrayBuffer: async () => (how.length < 3 ? good.slice(0, 5000) : good) };
    });
    const pack = openPack("knight.pack");
    await vi.advanceTimersByTimeAsync(1500);
    expect((await pack).size).toBe(made[1].files.length);
    expect(how).toEqual(["default", "reload", "reload"]);
  });
});
