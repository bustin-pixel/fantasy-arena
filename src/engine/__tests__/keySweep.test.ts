// How hard a key is (data/keys): the share of rooms and of boss fights won at it, with and
// without somebody tapping. A tool, skipped in a normal run:
//
//   KEYS=1,3,5,8 KEY_IN=wilds,depths npx vitest run keySweep
//   KEY_LEAD=3   levels the band is over the monsters, as far as 99 goes
//   KEY_SEEDS=4  fights per band       KEY_WEARS=epic3 (what a band has after Elite; leg1, leg3)
//   KEY_ONLY=raging  that twist alone, whatever the key would bring ("none": none)
import { describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import * as keys from "@/data/keys";
import { MatchController } from "@/engine/MatchController";
import { LEVEL_CAP } from "@/meta/leveling";
import { gearFor, type GearTier } from "./sweepKit";
import { tapper } from "./tapper";

declare const process: { env: Record<string, string | undefined> };
const { KEYS, KEY_IN, KEY_LEAD = "3", KEY_SEEDS = "4", KEY_WEARS = "epic3", KEY_ONLY } = process.env;

const BANDS = [
  ["knight", "fire_mage", "berserker", "healer"],
  ["knight", "archer", "rogue", "orc"],
  ["warrior", "necromancer", "priest", "ice_mage"],
  ["ogre", "ranger", "engineer", "healer"],
  ["holy_knight", "electric_mage", "assassin", "warlock"],
];

function play(id: string, key: number, floor: number, isBoss: boolean, tapped: boolean): { won: number; whole: number; secs: number; most: number } {
  const level = Math.min(LEVEL_CAP, keys.keyLevel(key) + Number(KEY_LEAD));
  let [won, whole, ticks, most] = [0, 0, 0, 0];
  for (const band of BANDS) {
    const itemLoadouts = gearFor(band, KEY_WEARS as GearTier);
    const unitLevels = Object.fromEntries(band.map((u) => [u, level]));
    for (let seed = 1; seed <= Number(KEY_SEEDS); seed++) {
      const mc = new MatchController(seed * 97 + floor, band, [], { mode: "depths", dungeonId: id, floor, isBoss, suppressQuestRare: true, tier: "elite", key, unitLevels, itemLoadouts });
      if (KEY_ONLY) mc.state.twists = KEY_ONLY === "none" ? [] : [KEY_ONLY as keys.TwistId];
      band.forEach((u, i) => mc.deploy("player", u, { x: 90 + i * 100, y: 620 }));
      const finger = tapped ? tapper() : null;
      let t = 0;
      while (!["victory", "defeat", "draw"].includes(mc.phase) && t++ < 14000) {
        finger?.look(mc);
        mc.tick();
        if (t % 20 === 0) most = Math.max(most, mc.state.units.filter((u) => u.team === "enemy" && u.state !== "dead").length);
      }
      if (mc.phase !== "victory") continue;
      won++;
      ticks += t;
      if (!mc.bandFell()) whole++;
    }
  }
  const n = BANDS.length * Number(KEY_SEEDS);
  return { won: Math.round((won / n) * 100), whole: Math.round((whole / n) * 100), secs: Math.round(ticks / Math.max(1, won) / 20), most };
}

(KEYS ? describe : describe.skip)("key sweep", () => {
  it.each(KEY_IN?.split(",") ?? [...DUNGEON_IDS])("%s", (id) => {
    for (const key of KEYS!.split(",").map(Number)) {
      const rooms = [2, 4, 6].map((f) => play(id, key, f, false, false));
      const [idle, tapped] = [false, true].map((tap) => play(id, key, 6, true, tap));
      const twists = KEY_ONLY ?? (keys.twistsOf(getDungeon(id), key).join("+") || "-");
      console.log(`${id} +${key} (${keys.keyLevel(key)}) ${twists}: rooms ${rooms.map((r) => r.won).join(" ")} (whole ${rooms.map((r) => r.whole).join(" ")}; ${rooms[1].secs} s, ${Math.max(...rooms.map((r) => r.most))} up), boss ${idle.won} idle ${tapped.won} tapped (whole ${tapped.whole}; ${tapped.secs} s)`);
    }
    expect(true).toBe(true);
  }, 900_000);
});
