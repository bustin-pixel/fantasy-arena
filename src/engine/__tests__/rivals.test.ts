// Somebody lies in wait in a room, or makes a contest of it (data/rivals): a match input like the band.
import { describe, expect, it } from "vitest";
import { ALONE, type RivalId } from "@/data/rivals";
import { battleEnemyLedger, MatchController, type MatchOptions } from "@/engine/MatchController";
import { raceWon } from "@/engine/KillRace";
import { digest, runMatch } from "./helpers";

const BAND = ["knight", "healer", "archer", "mage"];
const room = (rival?: RivalId | null): MatchOptions => ({
  mode: "depths", dungeonId: "wilds", floor: 4, tier: "normal", unitLevels: Object.fromEntries(BAND.map((u) => [u, 16])), isBoss: false, encounter: "normal", ...(rival !== undefined && { rival }),
});
const SEEDS = [3, 77, 4242];

describe("a rival in a room", () => {
  it("leaves a fight without one byte for byte as it was", () => {
    for (const seed of SEEDS) expect(digest(runMatch(seed, BAND, [], room(null)).state)).toBe(digest(runMatch(seed, BAND, [], room()).state));
  });

  it("makes the same fight twice from the same seed", () => {
    for (const who of ["assassin", "warlock"] as const) for (const seed of SEEDS) expect(digest(runMatch(seed, BAND, [], room(who)).state)).toBe(digest(runMatch(seed, BAND, [], room(who)).state));
  });

  it("is there once, with fewer monsters, and the room is not won while it stands", () => {
    for (const who of ["assassin", "warlock"] as const) for (const seed of SEEDS) {
      const count = (mc: MatchController): number => new Set(mc.state.units.filter((u) => u.team === "enemy" && !u.rival && !u.spawnedBy).map((u) => u.uid)).size;
      const mc = runMatch(seed, BAND, [], room(who)), plain = runMatch(seed, BAND, [], room());
      const its = mc.state.units.filter((u) => u.rival);
      expect(its.map((u) => [u.defId, u.team])).toEqual([[who, "enemy"]]);
      if (mc.phase === "victory") expect(its[0].state).toBe("dead");
      expect(ALONE[who].crowd).toBeLessThan(1);
      if (mc.phase === "victory" && plain.phase === "victory") expect(count(mc)).toBeLessThan(count(plain));
      expect(battleEnemyLedger(mc.state.units).seen.includes(who)).toBe(false);
      expect(mc.getReplay().rival).toBe(who);
      expect("rival" in plain.getReplay()).toBe(false);
    }
  });
});

describe("the Orc's contest in The Wilds", () => {
  const plainMonsters = (mc: MatchController): number => mc.state.units.filter((u) => u.team === "enemy" && !u.spawnedBy).length;

  it("makes the same fight and the same count twice from the same seed", () => {
    for (const seed of SEEDS) {
      const [a, b] = [1, 2].map(() => runMatch(seed, BAND, [], room("orc")));
      expect(digest(a.state)).toBe(digest(b.state));
      expect(a.state.race).toEqual(b.state.race);
      expect(a.getReplay().rival).toBe("orc");
    }
  });

  it("counts every monster that falls once he is there, for him or for the band, and only then", () => {
    for (const seed of SEEDS) {
      const mc = new MatchController(seed, BAND, [], room("orc"));
      const over = (): boolean => ["victory", "defeat", "draw"].includes(mc.phase);
      const down = (): number => mc.state.units.filter((u) => u.team === "enemy" && u.state === "dead").length;
      let before = -1;
      for (let i = 0; i < 8000 && !over(); i++) {
        mc.tick();
        const { race, units } = mc.state;
        if (!race!.on) expect([race!.ours, race!.his]).toEqual([0, 0]);
        else if (before < 0) {
          before = down() - race!.ours - race!.his;
          expect(units.filter((u) => u.rival).map((u) => [u.defId, u.team])).toEqual([["orc", "player"]]);
        }
      }
      const { race } = mc.state;
      expect(race!.on).toBe(true);
      expect(race!.ours + race!.his).toBe(down() - before);
      expect(race!.his).toBeGreaterThan(0);
    }
  });

  it("brings more monsters than the room would have", () => {
    for (const seed of SEEDS) {
      const [mc, plain] = [runMatch(seed, BAND, [], room("orc")), runMatch(seed, BAND, [], room())];
      if (mc.phase === "victory" && plain.phase === "victory") expect(plainMonsters(mc)).toBeGreaterThan(plainMonsters(plain));
    }
  });

  it("is none of the band: lost without it, whether he stands or not, and his kills are nobody's deeds", () => {
    const mc = new MatchController(77, BAND, [], room("orc"));
    for (let i = 0; i < 8000 && !mc.state.race!.his; i++) mc.tick();
    const orc = mc.state.units.find((u) => u.rival)!;
    expect(orc.state).not.toBe("dead");
    expect(mc.state.deeds.orc).toBeUndefined();
    for (const u of mc.state.units) if (u.team === "player" && u !== orc) Object.assign(u, { state: "dead", hp: 0 });
    mc.tick();
    expect(mc.phase).toBe("defeat");
  });

  it("is won with more kills, or as many", () => {
    expect([[3, 2], [2, 2], [2, 3]].map(([ours, his]) => raceWon({ ours, his }))).toEqual([true, true, false]);
  });
});
