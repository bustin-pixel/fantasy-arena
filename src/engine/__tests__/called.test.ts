// Three at a time for every unit, its own three (engine/Called; the user, 2027-01-01).
import { describe, expect, it } from "vitest";
import { CALLED_LIFE, CALLED_MAX, calledBy, calledLife } from "@/engine/Called";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { MatchController } from "@/engine/MatchController";
import { CALLED_DEMONS, DECKABLE_UNIT_IDS, SUMMONED_UNIT_IDS, UNITS } from "@/data/units";
import type { Team } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, makeDummy, place } from "./helpers";

const up = (s: SimState, team: Team, defId: string): number => s.units.filter((u) => u.team === team && u.defId === defId && u.state !== "dead").length;
/** Somebody to fight who neither falls nor hurts. */
function sack(s: SimState, team: Team, y: number): void {
  const foe = makeDummy(place(s, "orc", team, 240, y));
  foe.maxHp = foe.hp = 1e7;
}

describe("whom a unit calls", () => {
  it.each(["player", "enemy"] as Team[])("each of them has three places of its own (%s)", (team) => {
    const s = battleState(4), [at, away] = team === "player" ? [600, 330] : [200, 470];
    const four = ["necromancer", "summoner", "engineer", "warlock"].map((id, i) => place(s, id, team, 90 + i * 100, at));
    sack(s, team === "player" ? "enemy" : "player", away);
    for (let t = 0; t < secToTicks(60); t++) stepSimulation(s);
    for (const u of four) expect(calledBy(u.uid, s.units), u.defId).toBe(CALLED_MAX);
    expect(up(s, team, "wolf")).toBe(3);
    expect(up(s, team, "turret")).toBe(3);
  });

  it("who has no place left does not begin to call", () => {
    const s = battleState(4), druid = place(s, "summoner", "player", 240, 600);
    sack(s, "enemy", 470);
    for (let t = 0; t < secToTicks(50); t++) stepSimulation(s);
    expect(up(s, "player", "wolf")).toBe(3);
    for (let t = 0; t < secToTicks(15); t++) {
      stepSimulation(s);
      expect(druid.state).not.toBe("casting");
    }
    const wolf = s.units.find((u) => u.defId === "wolf" && u.state !== "dead")!;
    wolf.hp = 0;
    wolf.state = "dead";
    for (let t = 0; t < secToTicks(2); t++) stepSimulation(s);
    expect(up(s, "player", "wolf")).toBe(3);
  });

  it("the Slime Knight comes back however many there are", () => {
    const s = battleState(4);
    ["necromancer", "summoner", "engineer"].forEach((id, i) => place(s, id, "player", 90 + i * 130, 640));
    sack(s, "enemy", 330);
    for (let t = 0; t < secToTicks(40); t++) stepSimulation(s);
    const knight = place(s, "slime_knight", "player", 240, 560);
    stepSimulation(s);
    knight.hp = 1;
    const foe = place(s, "orc", "enemy", 240, 520);
    foe.damage = 500;
    for (let t = 0; t < secToTicks(5) && up(s, "player", "slime_squire") === 0; t++) stepSimulation(s);
    expect(up(s, "player", "slime_squire")).toBe(3);
    foe.hp = 0;
    foe.state = "dead";
    for (let t = 0; t < secToTicks(12) && up(s, "player", "slime_knight") === 0; t++) stepSimulation(s);
    expect(up(s, "player", "slime_knight")).toBe(1);
  });

  // (The Legendary ones too: ghosts, demons and shadows are counted like everybody else.)
  it("nobody ever has four", () => {
    const callers = DECKABLE_UNIT_IDS.filter((id) => ["mage", "trickster", "warlock", "necromancer", "summoner", "engineer", "hunter", "slime_knight", "archmage"].includes(id));
    expect(callers.length).toBe(9);
    const most = new Map<string, number>();
    for (let i = 0; i < callers.length; i += 2) for (const seed of [3, 11]) {
      const deck = [callers[i], callers[(i + 1) % callers.length], callers[(i + 3) % callers.length], "healer"];
      const mc = new MatchController(seed, deck, [], {
        mode: "depths", floor: 3, dungeonId: "depths",
        unitLevels: Object.fromEntries(deck.map((id) => [id, 20])), unitQuality: Object.fromEntries(deck.map((id) => [id, "legendary" as const])),
      });
      deck.forEach((id, k) => mc.deploy("player", id, { x: 90 + k * 100, y: 620 }));
      for (let t = 0; t < secToTicks(90) && mc.phase !== "victory" && mc.phase !== "defeat"; t++) {
        mc.tick();
        for (const u of mc.state.units) if (u.team === "player" && !SUMMONED_UNIT_IDS.has(u.defId)) most.set(u.defId, Math.max(most.get(u.defId) ?? 0, calledBy(u.uid, mc.state.units)));
      }
    }
    expect(Math.max(...most.values()), JSON.stringify([...most])).toBe(CALLED_MAX);
    for (const id of ["mage", "trickster", "warlock"]) expect(most.get(id), id).toBe(CALLED_MAX);
  });

  // (The user, the same day: "make them more fragile except for the warlocks legendary rift summons".)
  it("has three quarters of its life, but not the demons of the rift", () => {
    const s = battleState(4);
    ["necromancer", "summoner", "engineer", "warlock"].forEach((id, i) => place(s, id, "player", 90 + i * 100, 600));
    sack(s, "enemy", 330);
    for (let t = 0; t < secToTicks(30); t++) stepSimulation(s);
    for (const id of ["skeleton", "raised_archer", "wolf", "turret", "void_imp"]) expect(s.units.find((u) => u.defId === id)!.maxHp, id).toBe(Math.round(UNITS[id].hp * CALLED_LIFE));
    for (const id of Object.keys(CALLED_DEMONS)) expect(calledLife(id), id).toBe(1);
    expect([calledLife("slime_squire"), calledLife("slime_knight")]).toEqual([1, 1]);
  });
  it("…and not what a monster builds: the Ancient Automaton's turret", () => {
    const s = battleState(4);
    s.activeCaps = { player: 4, enemy: 7 };
    place(s, "ancient_automaton", "enemy", 240, 200);
    sack(s, "player", 420);
    for (let t = 0; t < secToTicks(40) && !s.units.some((u) => u.defId === "turret"); t++) stepSimulation(s);
    expect(s.units.find((u) => u.defId === "turret")!.maxHp).toBe(UNITS.turret.hp);
  });

  it("what a horde's monsters call shares the room of their side, as before", () => {
    const s = battleState(4);
    s.activeCaps = { player: 4, enemy: 7 };
    for (let i = 0; i < 4; i++) place(s, "bonecaller", "enemy", 90 + i * 100, 200);
    sack(s, "player", 640);
    let most = 0;
    for (let t = 0; t < secToTicks(60); t++) { stepSimulation(s); most = Math.max(most, s.units.filter((u) => u.team === "enemy" && u.state !== "dead").length); }
    expect(most).toBe(10);
  });
});
