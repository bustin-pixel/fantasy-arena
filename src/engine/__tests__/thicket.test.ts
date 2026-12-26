import { describe, expect, it } from "vitest";
import type { ArenaTile, ArenaTree } from "@/assets/arenaArt";
import { Thicket } from "../Thicket";

/** A tile that says whose it is: the tree's number, and which piece. */
const piece = (tree: number, n: number): ArenaTile => [tree * 40, 0, 20, 60, tree, n];
const tree = (i: number, x: number, row: number): ArenaTree => ({
  at: "n",
  x,
  row,
  body: [0, 1, 2, 3].map((n) => piece(i, n)),
  fill: [11, 12, 13].map((n) => piece(i, n)),
});
const wood = () => new Thicket([tree(0, 100, 80), tree(1, 104, 100), tree(2, 300, 100)], () => [[60, 110, 80]]);

/** What is drawn over the still picture at `now`, as [tree, piece]. */
function drawn(t: Thicket, now: number): [number, number][] {
  const out: [number, number][] = [];
  t.draw(now, false, (q) => q && out.push([q[4], q[5]]));
  return out;
}

describe("trees one pushes through", () => {
  it("leaves the room as it was painted while nobody is there", () => {
    expect(drawn(wood(), 1)).toEqual([]);
  });

  it("shakes only the trees that are touched, and they come to rest", () => {
    const t = wood();
    const seen = new Set<number>();
    for (let i = 0; i < 20; i++) {
      t.brush(102, 90, 5 + i * 0.05, 1);
      for (const [who] of drawn(t, 5 + i * 0.05)) seen.add(who);
    }
    expect([...seen].sort()).toEqual([0, 1]);
    expect(drawn(t, 7)).toEqual([]);
  });

  it("puts the nearer trees in front of whoever is between them", () => {
    const t = wood();
    const front = (from: number, to: number) => {
      const out: number[] = [];
      t.front("n", from, to, (q) => q && out.push(q[4]));
      return out;
    };
    expect(front(90, Infinity)).toEqual([1, 2]);
    expect(front(70, 90)).toEqual([0]);
    expect(front(101, Infinity)).toEqual([]);
    expect(t.guards("n")).toBe(true);
    expect(t.guards("w")).toBe(false);
  });
});
