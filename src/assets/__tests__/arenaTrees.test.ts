// The ways that are trees (engine/Thicket). Whoever goes through has the pieces nearer than
// they are drawn over them again, so what the room's picture shows BEHIND something must also
// stand farther back, or it jumps in front of it as they pass (the user, 2026-12-27).
import { describe, expect, it } from "vitest";
import type { ArenaMeta, ArenaTile } from "@/assets/arenaArt";

// Node typings are not installed here, so the name is kept from the checker.
const { readdirSync, readFileSync } = await import("node:fs" as string);

const DIR = "public/arenas";
const rooms = (readdirSync(DIR) as string[])
  .filter((f) => f.endsWith(".json"))
  .map((f) => ({ file: f, trees: (JSON.parse(readFileSync(`${DIR}/${f}`, "utf8")) as ArenaMeta).trees ?? [] }))
  .filter((r) => r.trees.length);

const meet = (a: ArenaTile | null, b: ArenaTile | null) =>
  !!a && !!b && a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];

describe("the trees one pushes through", () => {
  it("are there to check: four rooms at four sizes", () => {
    expect(rooms.length).toBe(16);
  });

  it("never stand nearer than what is painted in front of them", () => {
    for (const { file, trees } of rooms) {
      trees.forEach((back, i) => {
        for (const front of trees.slice(i + 1)) {
          if (front.at !== back.at || !back.body.some((b, p) => meet(b, front.body[p]))) continue;
          expect(back.row, `${file}: ${i} behind ${trees.indexOf(front)}`).toBeLessThanOrEqual(front.row);
        }
      });
    }
  });

  it("follow a strip of the same way that can be seen while it stands still", () => {
    let strips = 0;
    for (const { file, trees } of rooms) {
      for (const t of trees) {
        if (t.as === undefined) continue;
        strips++;
        const lead = trees[t.as];
        expect(lead.at, file).toBe(t.at);
        expect(lead.as, file).toBe(t.as);
        expect(lead.body[0], file).not.toBeNull();
      }
    }
    expect(strips).toBeGreaterThan(60);
  });
});
