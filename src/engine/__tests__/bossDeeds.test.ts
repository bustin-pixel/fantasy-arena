// A boss counts for the whole warband once he is dead: "Bosses beaten" (data/milestones).
import { describe, expect, it } from "vitest";
import { battleDeeds, bossFell } from "@/engine/Deeds";
import type { Unit } from "@/types";
import { battleState, place } from "./helpers";

const DECK = ["knight", "ogre", "ranger", "healer"];
/** The band and the foes on the floor; those named are dead. */
function floor(foes: string[], dead: string[]): Unit[] {
  const s = battleState(3);
  DECK.forEach((id, i) => place(s, id, "player", 90 + i * 100, 600));
  foes.forEach((id, i) => place(s, id, "enemy", 120 + i * 120, 200));
  for (const u of s.units) if (dead.includes(u.defId)) u.state = "dead";
  return s.units;
}
const bosses = (units: Unit[], won: boolean, boss = true, deck = DECK) =>
  deck.map((id) => battleDeeds({}, units, deck, { won, boss })[id]?.bosses ?? 0);

describe("Bosses beaten", () => {
  it("counts for whoever fell on the way as for whoever still stands", () => {
    const units = floor(["bloater"], ["bloater", "knight", "ogre"]);
    expect(bosses(units, true)).toEqual([1, 1, 1, 1]);
    const d = battleDeeds({}, units, DECK, { won: true, boss: true });
    expect(d.ogre.wins).toBeUndefined(); // a win still takes somebody on their feet
    expect(d.ranger).toEqual({ wins: 1, bosses: 1 });
  });

  it("counts even if the fight is lost after the boss is dead, and not if he lives", () => {
    expect(bosses(floor(["bloater", "zombie_shambler"], ["bloater", ...DECK]), false)).toEqual([1, 1, 1, 1]);
    expect(bosses(floor(["bloater", "zombie_shambler"], ["zombie_shambler", ...DECK]), false)).toEqual([0, 0, 0, 0]);
  });

  it("counts for a unit that had not been put on the floor yet", () => {
    expect(bosses(floor(["bloater"], ["bloater"]), true, true, [...DECK, "mage"])).toEqual([1, 1, 1, 1, 1]);
  });

  it("only in the boss's own room", () => {
    expect(bosses(floor(["bloater"], ["bloater"]), true, false)).toEqual([0, 0, 0, 0]);
  });

  it("the Fallen King is not beaten until the giant is", () => {
    expect(bossFell(floor(["demon_king"], ["demon_king"]))).toBe(false);
    expect(bossFell(floor(["demon_king", "demon_giant"], ["demon_king"]))).toBe(false);
    expect(bossFell(floor(["demon_king", "demon_giant"], ["demon_king", "demon_giant"]))).toBe(true);
  });

  it("both Wardens have to fall", () => {
    const units = floor(["eclipse_warden", "eclipse_warden"], ["eclipse_warden"]);
    expect(bossFell(units)).toBe(true);
    units.find((u) => u.defId === "eclipse_warden")!.state = "idle";
    expect(bossFell(units)).toBe(false);
  });
});
