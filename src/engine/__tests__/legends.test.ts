// Several Legendaries in one warband (the user, 2026-12-31): any number may go together, and if there
// is one at all, the plain monsters of a dungeon have a tenth more life and strike a tenth harder: not its boss.
import { describe, expect, it } from "vitest";
import { getDungeon } from "@/data/dungeons";
import { MatchController, type MatchOptions } from "@/engine/MatchController";
import { pressOf, type Qualities } from "@/data/promotions";
import { digest } from "./helpers";

const BORN = ["aegis_knight", "seraph", "archmage", "hunter"];
const PLAIN = ["knight", "healer", "archer", "mage"];
const raised = (n: number): Qualities => Object.fromEntries(PLAIN.slice(0, n).map((id) => [id, "legendary" as const]));

const fight = (deck: string[], opts: MatchOptions, until: (mc: MatchController) => boolean, most = 2400) => {
  const mc = new MatchController(77, deck, [], { mode: "depths", dungeonId: "wilds", floor: 5, isBoss: true, suppressQuestRare: true, unitLevels: Object.fromEntries(deck.map((id) => [id, 30])), ...opts });
  deck.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
  for (let t = 0; t < most && !until(mc); t++) mc.tick();
  return mc;
};
const boss = (mc: MatchController, id: string) => [...mc.state.units, ...mc.state.arrivals.map((a) => a.unit)].find((u) => u.defId === id);

describe("several Legendaries", () => {
  it("count whether born so or raised, and one is as good as four", () => {
    expect(pressOf(PLAIN, {})).toBe(1);
    expect(pressOf(PLAIN, { knight: "epic" })).toBe(1);
    expect(pressOf(PLAIN, { ogre: "legendary" })).toBe(1); // (not in the band)
    for (const n of [1, 2, 3, 4]) expect(pressOf(PLAIN, raised(n))).toBe(1.1);
    expect(pressOf(["knight", "seraph"], {})).toBe(1.1);
    expect(pressOf(BORN, {})).toBe(1.1);
  });

  it("make a dungeon's plain monsters stronger, in life and in blows alike, and leave its boss as he is", () => {
    const plain = Object.keys(getDungeon("wilds").tiers[0].monsters)[0];
    const both = (deck: string[], unitQuality: Qualities = {}) => {
      const seen: Record<string, number[]> = {};
      fight(deck, { unitQuality }, (mc) => {
        for (const id of [plain, "dire_alpha"]) { const u = boss(mc, id); if (u) seen[id] ??= [u.maxHp, u.damage]; }
        return !!seen[plain] && !!seen.dire_alpha;
      });
      return seen;
    };
    const his = both(PLAIN).dire_alpha;
    expect(his).toBeDefined();
    expect(both(PLAIN, raised(4)).dire_alpha).toEqual(his);
    expect(both(BORN).dire_alpha).toEqual(his);
    const at = (deck: string[], unitQuality: Qualities = {}) => both(deck, unitQuality)[plain];
    const none = at(PLAIN);
    for (const some of [at(PLAIN, raised(1)), at(PLAIN, raised(4)), at(BORN)]) {
      expect(Math.abs(some[0] / none[0] - 1.1)).toBeLessThan(0.02);
      expect(Math.abs(some[1] / none[1] - 1.1)).toBeLessThan(0.05);
    }
    expect(at(BORN)).toEqual(at(PLAIN, raised(1)));
  });

  it("change nothing in the arena and in Endless", () => {
    for (const mode of ["arena", "endless"] as const) expect(new MatchController(5, BORN, mode === "arena" ? PLAIN : [], { mode }).state.press).toBe(1);
  });

  it("fight the same fight twice", () => {
    const run = () => digest(fight(BORN, {}, (mc) => mc.phase === "victory" || mc.phase === "defeat", 900).state);
    expect(run()).toBe(run());
  });
});
