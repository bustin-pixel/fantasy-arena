// Finds a dungeon's `might` (data/dungeons.ts): how strong its rooms have to be so that a
// band three levels over its monsters, in the gear of that stretch of the road, wins 93 of
// 100 rooms between the second and the seventh floor. A tool, skipped in a normal run:
//
//   MIGHT=wilds npx vitest run mightSweep             # search all three modes
//   MIGHT=wilds MIGHT_SHOW=1 npx vitest run mightSweep  # only play it as it stands
//   MIGHT_SEEDS=5 (fights per band and floor)  MIGHT_LEAD=3 (levels over the monsters)
//
// A new dungeon: write its levels, give it might 1 / 1 / 1, add a row to WEARS, search,
// and put the numbers on it. (These bands are all Uncommon. What better units are worth in the
// late rooms is `rooms`, found by src/__verify__/mine/room-tune.test.ts.)
import { describe, expect, it } from "vitest";
import { getDungeon } from "@/data/dungeons";
import { TIER_IDS, type TierId } from "@/data/tiers";
import { MatchController } from "@/engine/MatchController";
import { LEVEL_CAP } from "@/meta/leveling";
import { gearFor, type GearTier } from "./sweepKit";

declare const process: { env: Record<string, string | undefined> };
const ID = process.env.MIGHT;
const SEEDS = Number(process.env.MIGHT_SEEDS ?? 5);
const LEAD = Number(process.env.MIGHT_LEAD ?? 3);
const GOAL = 0.93;

/** Five different bands, so that no dungeon is measured by whom it suits. */
const BANDS = [
  ["knight", "fire_mage", "berserker", "healer"],
  ["knight", "archer", "rogue", "orc"],
  ["warrior", "necromancer", "priest", "ice_mage"],
  ["ogre", "ranger", "engineer", "healer"],
  ["holy_knight", "electric_mage", "assassin", "warlock"],
];
type Worn = [two: GearTier, theOthers: GearTier];
/** What a band wears by the time it gets there (the ladder: meta/economy). */
const WEARS: Record<string, Record<TierId, Worn>> = {
  depths: { normal: ["none", "none"], hard: ["epic1", "epic1"], elite: ["epic2", "epic2"] },
  bonefields: { normal: ["rare2", "none"], hard: ["epic1", "epic1"], elite: ["epic2", "epic2"] },
  wilds: { normal: ["rare2", "none"], hard: ["epic2", "epic1"], elite: ["epic3", "epic2"] },
  overgrowth: { normal: ["rare2", "rare2"], hard: ["epic2", "epic1"], elite: ["epic3", "epic2"] },
  sealed_vault: { normal: ["epic1", "rare2"], hard: ["epic2", "epic1"], elite: ["epic3", "epic2"] },
  deep_forge: { normal: ["epic1", "rare2"], hard: ["epic2", "epic2"], elite: ["epic3", "epic3"] },
  eclipse_spire: { normal: ["epic1", "epic1"], hard: ["epic2", "epic2"], elite: ["epic3", "epic3"] },
  fallen_cathedral: { normal: ["epic1", "epic1"], hard: ["epic2", "epic2"], elite: ["epic3", "epic3"] },
  rogues_den: { normal: ["epic1", "epic1"], hard: ["epic2", "epic2"], elite: ["epic3", "epic3"] },
};

/** The share of fights won on a floor, and how long those took. */
function play(id: string, tier: TierId, floor: number, isBoss: boolean): { won: number; secs: number } {
  const level = Math.min(LEVEL_CAP, getDungeon(id).levels[tier] + LEAD);
  let [won, ticks] = [0, 0];
  for (const band of BANDS) {
    const [two, rest] = WEARS[id][tier];
    const itemLoadouts = { ...gearFor(band.slice(0, 2), two), ...gearFor(band.slice(2), rest) };
    const unitLevels = Object.fromEntries(band.map((u) => [u, level]));
    for (let seed = 1; seed <= SEEDS; seed++) {
      const mc = new MatchController(seed * 97 + floor, band, [], { mode: "depths", dungeonId: id, floor, isBoss, suppressQuestRare: true, tier, unitLevels, itemLoadouts });
      band.forEach((u, i) => mc.deploy("player", u, { x: 90 + i * 100, y: 620 }));
      let t = 0;
      while (!["victory", "defeat", "draw"].includes(mc.phase) && t++ < 9000) mc.tick();
      if (mc.phase === "victory") { won++; ticks += t; }
    }
  }
  return { won: won / (BANDS.length * SEEDS), secs: Math.round(ticks / Math.max(1, won) / 20) };
}

(ID ? describe : describe.skip)("might sweep", () => {
  it.each(TIER_IDS)("%s", (tier) => {
    const might = getDungeon(ID!).might;
    const was = might[tier];
    if (!process.env.MIGHT_SHOW) {
      let [lo, hi] = [0.8, 3];
      for (let i = 0; i < 5; i++) {
        might[tier] = Math.sqrt(lo * hi);
        const mean = [2, 4, 5, 6, 7].reduce((s, f) => s + play(ID!, tier, f, false).won, 0) / 5;
        if (mean > GOAL) lo = might[tier];
        else hi = might[tier];
      }
      might[tier] = Math.round(Math.sqrt(lo * hi) * 20) / 20;
    }
    const rooms = [1, 2, 3, 4, 5, 6, 7, 8].map((f) => play(ID!, tier, f, false));
    const boss = play(ID!, tier, 6, true);
    console.log(`${ID} ${tier}: might ${might[tier]} (was ${was}), rooms ${rooms.map((r) => Math.round(r.won * 100)).join(" ")} (${rooms[3].secs} s), boss ${Math.round(boss.won * 100)} (${boss.secs} s)`);
    might[tier] = was;
    expect(rooms[0].won).toBeGreaterThan(0);
  }, 600_000);
});
