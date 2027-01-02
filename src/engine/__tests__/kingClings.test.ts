import { describe, expect, it } from "vitest";
import { GIVES, KING_GONE } from "@/engine/DemonFx";
import { DROPPED, drops, opened, SLIPS } from "@/engine/KingDrops";
import { bite, CATCHES, CLAWS, clinging, HELD_ON, JOLTS, LANDS, LEFT_HAND, LETS_GO, RIGHT_HAND, STONE_BREAKS } from "@/engine/KingClings";

const { readFileSync } = await import("node:fs" as string);

describe("the Fallen King loses his footing and falls", () => {
  it("lurches first, then drops faster and faster, a new picture all the way, till nothing is left of him", () => {
    expect(drops(SLIPS - 0.01)).toBeNull();
    expect(drops(SLIPS + 0.01)).toEqual({ frame: 0, sink: 0, gone: false });
    const way = [...Array(110).keys()].map((i) => drops(i / 100)!);
    expect(new Set(way.map((d) => d.frame))).toEqual(new Set([2, 3, 4, 5, 6, 7]));
    way.forEach((d, i) => i && expect(d.sink).toBeGreaterThanOrEqual(way[i - 1].sink));
    expect(way[60].sink - way[40].sink).toBeGreaterThan(way[40].sink - way[20].sink);
    expect(drops(DROPPED - 0.01)!.gone).toBe(false);
    expect(drops(DROPPED)!.gone).toBe(true);
    // His hand comes over the edge right after.
    expect(LEFT_HAND - DROPPED).toBeGreaterThan(0);
    expect(LEFT_HAND - DROPPED).toBeLessThan(0.2);
  });

  it("a piece of the floor goes from under his knee before the rest of it does", () => {
    expect(opened(SLIPS - 0.01)).toBe(0);
    expect(opened(-0.1)).toBeCloseTo(0.36);
    expect(opened(0.2)).toBe(1);
  });

  it("has his fall drawn from all eight sides", () => {
    const man = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    const { fall } = man.demon_king.moves.clips;
    expect(Object.keys(fall)).toHaveLength(8);
    for (const row of Object.values(fall) as { frames: number }[]) expect(row.frames).toBe(8);
  });
});

describe("the Fallen King holds on to the edge before he falls", () => {
  it("one hand, the other, the stone breaks, he catches hold again, claws, lets go, and is down there", () => {
    const beats = [LEFT_HAND, RIGHT_HAND, STONE_BREAKS, CATCHES, CLAWS, LETS_GO, HELD_ON, LANDS];
    expect(beats).toEqual([...beats].sort((a, b) => a - b));
    expect(clinging(LEFT_HAND - 0.01)).toBeNull();
    expect([LEFT_HAND, RIGHT_HAND, STONE_BREAKS, CATCHES, CLAWS, LETS_GO].map((s) => clinging(s + 0.01))).toEqual([0, 2, 7, 10, 11, 14]);
    expect(clinging(HELD_ON)).toBeNull();
  });

  it("shows every picture there is of it, long enough to be seen", () => {
    const seen = new Map<number, number>();
    for (let s = 0; s < HELD_ON; s += 0.01) {
      const f = clinging(s);
      if (f !== null) seen.set(f, (seen.get(f) ?? 0) + 0.01);
    }
    expect([...seen.keys()].sort((a, b) => a - b)).toEqual([...Array(15).keys()]);
    for (const [f, sec] of seen) expect(sec, `picture ${f}`).toBeGreaterThan(0.1);
  });

  it("the chest waits for all of it, and the room shakes in time", () => {
    expect(KING_GONE).toBeGreaterThan(GIVES + LANDS);
    expect(JOLTS.map(([s]) => s)).toEqual([...JOLTS.map(([s]) => s)].sort((a, b) => a - b));
    expect(bite(-47, STONE_BREAKS - 0.01)).toBe(0);
    expect(bite(-47, STONE_BREAKS + 0.01)).toBeGreaterThan(3);
    expect(bite(38, STONE_BREAKS + 0.01)).toBe(0);
  });

  it("is a strip of sixteen pictures", () => {
    const b = readFileSync("public/arenas/fx/demon_king_s_cling.png");
    expect([b.readUInt32BE(16), b.readUInt32BE(20)]).toEqual([16 * 320, 320]);
  });
});
