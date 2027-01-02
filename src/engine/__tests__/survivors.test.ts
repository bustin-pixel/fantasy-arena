// Whoever was found on the way down walks along (data/survivors): a match input like the band.
import { describe, expect, it } from "vitest";
import { madeUp, WOUNDED } from "@/data/survivors";
import { MatchController, type MatchOptions } from "@/engine/MatchController";
import { createUnit } from "@/entities/createUnit";
import { digest, runMatch } from "./helpers";

const BAND = ["knight", "healer", "archer", "mage"];
const depths = (survivors?: string[], more: MatchOptions = {}): MatchOptions => ({
  mode: "depths", dungeonId: "depths", floor: 3, tier: "normal", unitLevels: Object.fromEntries(BAND.map((u) => [u, 3])), isBoss: false, encounter: "normal", ...(survivors && { survivors }), ...more,
});
const both = ["warrior", "fire_mage"];

describe("survivors along", () => {
  it("leave a fight without them byte for byte as it was", () => {
    for (const seed of [3, 77, 4242]) expect(digest(runMatch(seed, BAND, [], depths([])).state)).toBe(digest(runMatch(seed, BAND, [], depths()).state));
  });

  it("make the same fight twice from the same seed", () => {
    for (const seed of [3, 77, 4242]) expect(digest(runMatch(seed, BAND, [], depths(both)).state)).toBe(digest(runMatch(seed, BAND, [], depths(both)).state));
  });

  it("stand there wounded, at the band's level, and take nobody's place", () => {
    const mc = new MatchController(9, BAND, [], depths(both));
    const mine = mc.state.units.filter((u) => u.survivor);
    expect(mine.map((u) => u.defId)).toEqual(both);
    for (const u of mine) {
      const whole = createUnit(u.defId, "player", { x: 0, y: 0 }, 3);
      expect(u.level).toBe(3);
      expect(u.maxHp).toBe(Math.round(whole.maxHp * WOUNDED.life));
      expect(u.hp).toBe(u.maxHp);
    }
    for (let i = 0; i < 400 && mc.phase !== "battle"; i++) mc.tick();
    expect(mc.countActive("player")).toBe(BAND.length);
    const spots = mc.state.units.filter((u) => u.team === "player").map((u) => u.pos);
    for (const a of spots) for (const b of spots) if (a !== b) expect(Math.hypot(a.x - b.x, a.y - b.y)).toBeGreaterThan(20);
  });

  it("are made up for on the other side, for each of them", () => {
    for (const [n, who] of [[0, []], [1, ["warrior"]], [2, both]] as const) {
      const { enemy, player } = new MatchController(9, BAND, [], depths([...who])).state.teamMods;
      expect(enemy.damageTakenMult).toBeCloseTo(1 / (1 + madeUp("depths", "normal").life * n));
      expect(enemy.dmgMult).toBeCloseTo(1 + madeUp("depths", "normal").blow * n);
      expect([player.damageTakenMult, player.dmgMult]).toEqual([1, 1]);
    }
  });

  it("are only there in a dungeon, and are written into the replay", () => {
    expect(new MatchController(9, BAND, BAND, { survivors: both }).state.units.some((u) => u.survivor)).toBe(false);
    const mc = runMatch(9, BAND, [], depths(both));
    expect(mc.getReplay().survivors).toEqual(both);
    expect("survivors" in runMatch(9, BAND, [], depths()).getReplay()).toBe(false);
  });
});
