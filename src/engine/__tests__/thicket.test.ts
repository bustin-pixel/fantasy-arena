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
});
const wood = (more: ArenaTree[] = []) =>
  new Thicket([tree(0, 100, 80), tree(1, 104, 100), tree(2, 300, 100), ...more], { n: [0, 0, 400, 60, 9, 9], w: [0, 0, 40, 60, 8, 8] }, () => [[60, 110, 80]]);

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
      for (const [who, pose] of drawn(t, 5 + i * 0.05)) if (who < 9 && pose) seen.add(who);
    }
    expect([...seen].sort()).toEqual([0, 1]);
    expect(drawn(t, 7)).toEqual([]);
  });

  // The black line round a tree lies on what is behind it: change only the tree and the old
  // line stays (the user, 2026-12-27: "outline of tree rustle stays").
  it("puts a way where one moves together anew: the bare room first, then every tree of it whole", () => {
    const far = { ...tree(3, 10, 200), at: "w" as const };
    const t = wood([far]);
    let moved = 0;
    for (let i = 0; i < 20; i++) {
      t.brush(102, 90, 5 + i * 0.05, 1);
      const now = drawn(t, 5 + i * 0.05);
      if (!now.length) continue;
      moved++;
      expect(now[0]).toEqual([9, 9]);
      expect(now.slice(1).map(([who]) => who)).toEqual([0, 1, 2]);
    }
    expect(moved).toBeGreaterThan(10);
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

// Brambles grow from one tree to the next, so no one row fits them: whole, they jumped in
// front of the tree they grow behind as soon as somebody came by (the user, 2026-12-27).
describe("brambles between them", () => {
  /** Three strips of one bramble; the middle one leads, the farthest is hidden while still. */
  const strip = (i: number, row: number, shy = false): ArenaTree => {
    const t = tree(i, 102, row);
    return { ...t, as: 4, body: shy ? [null, ...t.body.slice(1)] : t.body };
  };
  const hedge = () => wood([strip(3, 84, true), strip(4, 90), strip(5, 96)]);

  it("move as one, whichever strip is touched", () => {
    const t = hedge();
    const poses = new Set<number>();
    for (let i = 0; i < 30; i++) {
      t.brush(102, 96, 5 + i * 0.05, 1);
      const now = drawn(t, 5 + i * 0.05).filter(([who]) => who >= 3 && who <= 5);
      // The shy one has no picture for the still pose; the others always agree.
      expect(new Set(now.map(([, pose]) => pose)).size).toBeLessThanOrEqual(1);
      if (now[0]?.[1]) {
        expect(now.map(([who]) => who)).toEqual([3, 4, 5]);
        poses.add(now[0][1]);
      }
    }
    expect([...poses].sort()).toEqual([1, 2, 3]);
  });

  it("cover a walker only with the strips that are nearer than they are", () => {
    const out: number[] = [];
    hedge().front("n", 88, 97, (q) => q && out.push(q[4]));
    expect(out).toEqual([4, 5]);
  });

  it("drop no leaves from a strip nobody can see", () => {
    const lone = new Thicket([{ ...tree(0, 100, 80), body: [null, piece(0, 1), piece(0, 2), piece(0, 3)] }], {}, () => []);
    for (let i = 0; i < 30; i++) {
      lone.brush(100, 80, 5 + i * 0.05, 1);
      expect(() => lone.draw(5 + i * 0.05, true, () => {})).not.toThrow();
    }
  });
});
