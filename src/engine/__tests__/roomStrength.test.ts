// The plain rooms have a strength of their own on top of the dungeon's (data/dungeons `rooms`): the
// boss's room, the rare's and a cursed one do not take part in it, and Normal has none.
import { afterEach, describe, expect, it } from "vitest";
import "@/engine/CombatSystem"; // (first: the kits load in its order)
import { WaveController } from "@/engine/WaveController";
import { DUNGEONS, DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { TIER_IDS, type TierId } from "@/data/tiers";
import { battleState } from "./helpers";

/** Life and blow of everybody who comes in, the boss and the rare included. */
function comeIn(id: string, tier: TierId, room: "normal" | "cursed" | "rare_spawn" | "boss", key = 0): [string, number, number][] {
  const s = battleState(1);
  const waves = new WaveController(7, getDungeon(id), 4, room === "boss" ? "normal" : room, room === "boss", true, tier, key);
  const seen = new Map<string, [string, number, number]>();
  for (let i = 0; i < 3000; i++) {
    waves.step(s);
    s.tick++;
    for (const u of [...s.units, ...s.arrivals.map((a) => a.unit)]) {
      if (!seen.has(u.uid)) seen.set(u.uid, [u.defId, u.maxHp, u.damage]);
      u.state = "dead";
    }
    s.arrivals = [];
  }
  return [...seen.values()];
}

describe("the strength of the plain rooms", () => {
  const d = DUNGEONS.deep_forge;
  const was = d.rooms;
  afterEach(() => void (d.rooms = was));

  it("is on every monster of a plain room, life and blow alike, at a key too", () => {
    for (const key of [0, 6]) {
      d.rooms = undefined;
      const plain = comeIn("deep_forge", "elite", "normal", key);
      d.rooms = { elite: 1.5 };
      const strong = comeIn("deep_forge", "elite", "normal", key);
      expect(plain.length).toBeGreaterThan(3);
      expect(strong.map((u) => u[0])).toEqual(plain.map((u) => u[0]));
      plain.forEach(([, hp, dmg], i) => {
        expect(Math.abs(strong[i][1] / hp - 1.5)).toBeLessThan(0.02);
        expect(Math.abs(strong[i][2] - dmg * 1.5)).toBeLessThan(1.5);
      });
    }
  });

  it("leaves the boss's room, the rare's and a cursed one as they are", () => {
    for (const room of ["boss", "rare_spawn", "cursed"] as const) {
      d.rooms = undefined;
      const plain = comeIn("deep_forge", "elite", room);
      d.rooms = { elite: 1.5 };
      expect(plain.length).toBeGreaterThan(1);
      expect(comeIn("deep_forge", "elite", room), room).toEqual(plain);
    }
  });

  it("starts at the Deep Forge on Hard, and every dungeon has it on Elite", () => {
    const late = new Set(["deep_forge", "eclipse_spire", "fallen_cathedral", "rogues_den"]);
    for (const id of DUNGEON_IDS) {
      const has = TIER_IDS.map((t) => (getDungeon(id).rooms?.[t] ?? 1) > 1);
      expect(has, id).toEqual([false, late.has(id), true]);
    }
  });
});
