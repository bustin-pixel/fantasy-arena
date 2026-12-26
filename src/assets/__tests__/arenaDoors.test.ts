// The doors at the sides of a dungeon room swing into it and stand there. Drawn
// as part of the floor they looked walked over, so every open leaf has to be a
// piece of its own, reaching from its foot up past the walkers' feet.
import { describe, expect, it } from "vitest";
import type { ArenaMeta, ArenaSize } from "@/assets/arenaArt";
import { pickSize, WALL_AT } from "@/engine/ArenaStage";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";

// Node typings are not installed here, so the name is kept from the checker.
const { readdirSync, readFileSync } = await import("node:fs" as string);

const DIR = "public/arenas";
/** Ribs, boulders and a drawbridge: no leaves that stand in the room. */
const NO_LEAVES = ["bonefields4 w", "bonefields4 e", "wilds4 w", "wilds4 e", "deep_forge e"];

const rooms = (readdirSync(DIR) as string[])
  .filter((f) => f.endsWith(".json"))
  .map((f) => ({
    name: f.replace(/_(tall|w\d)\.json$/, ""),
    file: f,
    meta: JSON.parse(readFileSync(`${DIR}/${f}`, "utf8")) as ArenaMeta,
  }))
  .filter((r) => r.meta.gates?.e);

describe("the doors at a room's sides", () => {
  it("are there to check", () => {
    expect(rooms.length).toBe(128);
  });

  it("stand in front of the legs of whoever walks through, and behind the farther one", () => {
    for (const { name, file, meta } of rooms) {
      const [far, near] = meta.leaf!;
      const walk = meta.mid + 5;
      expect(far, file).toBeLessThan(walk - 7);
      expect(near, file).toBeGreaterThan(walk + 7);
      for (const d of ["w", "e"] as const) {
        if (NO_LEAVES.includes(`${name} ${d}`)) continue;
        const front = meta.covers![d]![6]!;
        const back = meta.backs![d]![6]!;
        // Down to the floor (the wall beyond may go on further), and a door's height up.
        expect(front[1] + front[3], `${file} ${d} near foot`).toBeGreaterThanOrEqual(near - 2);
        expect(near - front[1], `${file} ${d} near top`).toBeGreaterThan(14);
        expect(back[1] + back[3], `${file} ${d} far foot`).toBeGreaterThanOrEqual(far - 2);
        expect(back[1] + back[3], `${file} ${d} far foot`).toBeLessThan(walk);
        // They reach out into the room, not just along the wall.
        const inner = d === "e" ? front[0] : meta.w - front[0] - front[2];
        expect(inner - meta.w / 2, `${file} ${d} reach`).toBeLessThan(meta.cw - 25);
      }
    }
  });

  it("are on the screen, whatever the window", () => {
    // Where the pictures have them, first.
    for (const { file, meta } of rooms) {
      const size = file.match(/_(tall|w\d)\.json$/)![1] as ArenaSize;
      expect(meta.cw, file).toBe(WALL_AT[size]);
    }
    const half: Record<ArenaSize, number> = { tall: 215, w1: 700, w2: 800, w3: 960 };
    for (const dpr of [1, 2]) {
      for (let w = 320; w <= 1400; w += 5) {
        for (let h = 280; h <= 1300; h += 5) {
          const [bw, bh] = [w * dpr, h * dpr];
          const { size, k } = pickSize(bw, bh);
          const scale = Math.min(bw / FIELD_WIDTH, bh / FIELD_HEIGHT);
          // A side way's posts are 17 thick; a narrow phone loses a sliver of them.
          const past = ((WALL_AT[size] + 17) * k - bw / 2) / scale;
          if (past > 4.001) expect.fail(`${w}x${h}@${dpr}: ${size}, ${past.toFixed(1)} past the edge`);
          // The phones' picture is only as wide as a phone.
          if (size === "tall" && half.tall * k < bw / 2) expect.fail(`${w}x${h}@${dpr}: bare at the sides`);
        }
      }
    }
  });
});
