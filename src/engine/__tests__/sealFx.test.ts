// What lies under a boss (engine/SealFx): when it shows, and that every seal there is has its
// picture, its words and its sounds inside the time it takes.

import { describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { TIER_IDS } from "@/data/tiers";
import { BOSS_LINES, CHAPTERS, NINTH, STRANGER } from "@/data/sealStory";
import { NINTH_SIGN, sealBeats, sealIn, sealSec } from "@/engine/SealFx";
import { battleState, place } from "./helpers";

const { existsSync } = await import("node:fs" as string);

const SIGNS = [...DUNGEON_IDS.filter((id) => id !== NINTH), null, NINTH_SIGN];

describe("a seal in the floor", () => {
  it("is heard only while there is something to be seen of it", () => {
    for (const sign of SIGNS) {
      const beats = sealBeats(sign);
      // With nobody to fly to it is over sooner, and its light is not heard.
      if (sign && sign !== NINTH_SIGN) {
        expect(sealSec(sign, false)).toBeLessThan(sealSec(sign));
        expect(sealBeats(sign, false)).toEqual(beats.filter(([, sound]) => sound !== "sealLight"));
      }
      expect(beats.length, `${sign}`).toBeGreaterThan(0);
      for (const [sec, sound] of beats) {
        expect(sec).toBeGreaterThanOrEqual(0);
        expect(sec, sound).toBeLessThan(sealSec(sign));
      }
      expect(beats.map(([sec]) => sec)).toEqual(beats.map(([sec]) => sec).sort((a, b) => a - b));
    }
  });

  it("waits until its boss is down, and has faded away", () => {
    const boss = getDungeon("depths").tiers.slice(-1)[0].boss;
    const seal = { boss, sign: "depths", hero: "knight" };
    const state = battleState(1);
    expect(sealIn(state.units, seal, 100)).toBeNull();
    const he = place(state, boss, "enemy", 240, 200);
    expect(sealIn(state.units, seal, 100)).toBeNull();
    he.state = "dead";
    const wait = sealIn(state.units, seal, 100);
    expect(wait).toBeGreaterThanOrEqual(0.5);
    // The ninth is in his hand, and falls with him.
    expect(sealIn(state.units, { ...seal, sign: NINTH_SIGN }, 100)).toBeLessThan(wait!);
  });

  it("has a picture for every boss who sits on one, and a line for him before and after", () => {
    for (const id of DUNGEON_IDS) {
      for (const tier of TIER_IDS) expect(BOSS_LINES[tier][id].meets && BOSS_LINES[tier][id].falls, `${id} ${tier}`).toBeTruthy();
      expect(existsSync(`public/arenas/fx/seal_${id}.png`), id).toBe(id !== NINTH);
    }
    for (const tier of TIER_IDS) expect(STRANGER[tier].meets && STRANGER[tier].falls).toBeTruthy();
    expect(Object.keys(CHAPTERS)).toContain("stranger");
  });
});
