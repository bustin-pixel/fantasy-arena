// The Fallen King on his throne: what he says, when he says it, what is heard meanwhile, and that
// none of it touches the fight.
import { describe, expect, it } from "vitest";
import { MatchController } from "@/engine/MatchController";
import { bannerShown, KING_HOLDS, KING_TELLS_AT, kingCries, kingDown, kingMutters, kingScore, kingWakes } from "@/engine/KingWakes";
import { GIVES } from "@/engine/DemonFx";
import { SLAMS } from "@/engine/EntranceGiant";
import { CATCHES, CLAWS, clinging, FINGERTIPS, HAULED_UP, held, hungFor, kingForgets, kingHangs, LETS_GO, STONE_BREAKS } from "@/engine/KingClings";
import { GRIPS, KING_RISES, KING_UP, LOOKS_UP } from "@/engine/EntranceRift";
import { CHAIN_BREAKS, CHAIN_PULLS, KING_AGAIN, KING_LAST, KING_LAST_AGAIN, KING_TELLS, kingLast, kingSays } from "@/data/kingStory";
import { KING_ON_HIS_SON, RIFT } from "@/data/rift";
import { TIER_IDS } from "@/data/tiers";
import { QUIET } from "@/engine/kits/demonGiantBeats";
import { LEAD, RECORDINGS } from "@/audio/recordings";
import { TICK_RATE } from "@/utils/constants";
import { pickDungeonTrack } from "@/audio/music";

const DECK = ["knight", "healer", "archer", "mage"];
const enter = (opts: Partial<ConstructorParameters<typeof MatchController>[3]> = {}) => {
  const mc = new MatchController(11, DECK, [], { mode: "depths", dungeonId: RIFT.id, floor: RIFT.floors, isBoss: true, tier: "normal", unitLevels: Object.fromEntries(DECK.map((id) => [id, 88])), ...opts });
  DECK.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
  return mc;
};

describe("the Fallen King's words", () => {
  const LATER = ["hard", "elite"] as const;
  const all = [
    ...TIER_IDS.flatMap((t) => [...KING_TELLS[t], ...Object.values(KING_AGAIN[t])]),
    ...LATER.flatMap((t) => [...KING_LAST[t].edge, ...KING_LAST[t].tips, ...Object.values(KING_LAST_AGAIN[t])]),
  ];
  it("fit into a bubble, and none of them is said twice", () => {
    for (const line of all) expect(line.length, line).toBeLessThanOrEqual(116);
    // (Nobody waits for these: they have to be read while he wakes.)
    for (const t of TIER_IDS) for (const line of Object.values(KING_AGAIN[t])) expect(line.length, line).toBeLessThanOrEqual(56);
    // (And these in the three seconds he holds on.)
    for (const t of LATER) for (const line of Object.values(KING_LAST_AGAIN[t])) expect(line.length, line).toBeLessThanOrEqual(32);
    expect(new Set(all).size).toBe(all.length);
  });
  it("are the whole story once on each difficulty, and a line after that", () => {
    expect(kingSays("hard", false, false)).toEqual(KING_TELLS.hard);
    expect(kingSays("hard", true, false)).toEqual([KING_AGAIN.hard.unbeaten]);
    expect(kingSays("elite", true, true)).toEqual([KING_AGAIN.elite.beaten]);
  });
  it("are his last on the edge, on Hard and on Elite, and on Normal he goes without a word", () => {
    expect([kingLast("normal", false, false), kingLast("normal", true, true)]).toEqual([null, null]);
    for (const t of LATER) {
      expect(kingLast(t, false, false)).toBe(KING_LAST[t]);
      expect(KING_LAST[t].tips.length).toBeGreaterThan(0);
      expect(kingLast(t, true, false)).toEqual({ edge: [KING_LAST_AGAIN[t].unbeaten], tips: [] });
      expect(kingLast(t, true, true)).toEqual({ edge: [KING_LAST_AGAIN[t].beaten], tips: [] });
    }
    // (There is a sound that goes with each of these.)
    expect(KING_LAST.hard.edge).toContain(CHAIN_BREAKS);
    expect(KING_LAST.elite.edge).toContain(CHAIN_PULLS);
  });
  it("begin with his son, if the band comes with a piece of that crown", () => {
    expect(kingSays("normal", false, false, KING_ON_HIS_SON)).toEqual([KING_ON_HIS_SON, ...KING_TELLS.normal]);
    expect(kingSays("normal", true, false, KING_ON_HIS_SON)).toEqual([KING_ON_HIS_SON]);
  });
});

describe("the Fallen King wakes", () => {
  it("dark music while he sits, only drums as he takes his sword, his own from the moment he stands", () => {
    const mc = enter();
    const heard: [string, number | null][] = [];
    for (let t = 0; t < 1200 && !mc.state.units.some((u) => u.defId === "demon_king"); t++) {
      mc.tick();
      const plays = kingScore(mc.state);
      if (plays && plays !== heard[heard.length - 1]?.[0]) heard.push([plays, kingWakes(mc.state)]);
    }
    expect(heard.map(([p]) => p)).toEqual(["throne", "silence", "king"]);
    expect(Math.abs(heard[1][1]! - GRIPS)).toBeLessThanOrEqual(50);
    expect(Math.abs(heard[2][1]! - KING_UP)).toBeLessThanOrEqual(50);
    expect(kingScore(mc.state)).toBe("king");
  });
  it("is named only as he gets up, and what he says of his son is not in that band", () => {
    const mc = enter({ suppressQuestRare: true });
    let named: number | null = null;
    for (let t = 0; t < 1200 && !mc.state.units.some((u) => u.defId === "demon_king"); t++) {
      mc.tick();
      const at = kingWakes(mc.state);
      const band = bannerShown(mc.state);
      if (at === null) continue;
      if (band) named ??= at;
      expect(!!band).toBe(at >= KING_RISES);
      expect(band?.says).toBeUndefined();
      // His one line is off the screen by then: on a phone both would be in the same place.
      if (band) expect(kingMutters(mc.state)).toBe(false);
    }
    expect(named).not.toBeNull();
  });
  it("is silent when he falls, and the Giant's begins with the first hand over the edge", () => {
    const mc = enter({ tier: "hard" });
    const heard: string[] = [];
    let quiet = 0;
    for (let t = 0; t < 2400 && !mc.state.units.some((u) => u.defId === "demon_giant"); t++) {
      mc.tick();
      const king = mc.state.units.find((u) => u.defId === "demon_king");
      if (king && king.state !== "dead") king.hp = 1;
      // (Only the music is asked about here: nobody is to die of anything.)
      for (const u of mc.state.units) if (u.team === "player") u.hp = u.maxHp;
      const plays = kingScore(mc.state);
      if (plays && plays !== heard[heard.length - 1]) heard.push(plays);
      if (plays === "silence" && king?.state === "dead") quiet++;
    }
    expect(heard).toEqual(["throne", "silence", "king", "silence", "giant"]);
    expect(quiet).toBe(QUIET + Math.ceil((SLAMS[0] * TICK_RATE) / 1000));
  });
  it("leaves everybody else's band alone", () => {
    const mc = enter({ dungeonId: "depths", floor: 5, tier: "normal" });
    for (let t = 0; t < 2400; t++) {
      mc.tick();
      expect(bannerShown(mc.state)).toBe(mc.state.waveBanner);
      expect(kingScore(mc.state)).toBeUndefined();
    }
  });
  it("talks with his head up, before his hand is on the sword", () => {
    expect(KING_TELLS_AT).toBeGreaterThan(LOOKS_UP);
    expect(KING_TELLS_AT + 50).toBeLessThan(GRIPS);
  });
});

describe("the Fallen King on the edge", () => {
  it("talks up on both arms, then by his fingertips, and all of it is over before a hand comes up", () => {
    const [[edge, one], [tips, two]] = KING_HOLDS;
    expect([edge, tips]).toEqual(["edge", "tips"]);
    expect(one).toBeLessThan(GIVES + STONE_BREAKS);
    expect(two).toBeGreaterThan(GIVES + CATCHES);
    expect(two).toBeLessThan(GIVES + LETS_GO);
    expect(GIVES + LETS_GO).toBeLessThan(QUIET / TICK_RATE);
  });
  it("hangs there for as long as it takes, and then goes on from where he was", () => {
    kingForgets();
    expect(held(HAULED_UP - 0.1)).toBeCloseTo(HAULED_UP - 0.1);
    kingHangs("edge", 100);
    for (let s = 0; s < 20; s += 0.05) {
      expect(held(HAULED_UP + 0.03 + s)).toBeCloseTo(HAULED_UP);
      // Both his hands are on it all the while.
      expect([4, 5, 6]).toContain(clinging(HAULED_UP, 100 + s));
    }
    kingHangs(null, 120);
    expect(held(HAULED_UP + 20.5)).toBeCloseTo(HAULED_UP + 0.52, 1);
    kingHangs("tips", 121);
    expect(held(FINGERTIPS + 20.5)).toBeCloseTo(FINGERTIPS);
    for (let s = 0; s < 5; s += 0.05) expect([10, 11]).toContain(clinging(FINGERTIPS, 121 + s));
    kingHangs(null, 130);
    expect(held(FINGERTIPS + 30)).toBeCloseTo(FINGERTIPS + 9.5, 1);
    expect(hungFor()).toBeCloseTo(20.5, 1);
    // (Whoever is not on the screen yet has not fallen.)
    expect(held(Infinity)).toBe(Infinity);
    kingForgets();
    expect(held(CLAWS)).toBe(CLAWS);
  });
  it("is heard out to the dark music, and cries his one line only while he hangs there", () => {
    const mc = enter({ tier: "elite" });
    const cries: number[] = [];
    const pleads: string[] = [];
    for (let t = 0; t < 2400 && !mc.state.units.some((u) => u.defId === "demon_giant"); t++) {
      mc.tick();
      const king = mc.state.units.find((u) => u.defId === "demon_king");
      if (king && king.state !== "dead") king.hp = 1;
      for (const u of mc.state.units) if (u.team === "player") u.hp = u.maxHp;
      if (mc.state.units.some((u) => u.defId === "demon_giant")) break;
      const at = kingDown(mc.state);
      expect(at !== null).toBe(king?.state === "dead");
      if (at === null) continue;
      if (kingCries(mc.state)) cries.push(at);
      // Never into the Giant's: that one begins on the beat, whatever goes on.
      pleads.push(kingScore(mc.state, true)!);
    }
    expect(cries[0]).toBeGreaterThan(GIVES);
    expect(cries[cries.length - 1]).toBeLessThan(GIVES + LETS_GO);
    expect(cries.length / TICK_RATE).toBeGreaterThan(3);
    expect([...new Set(pleads)]).toEqual(["throne", "giant"]);
  });
});

describe("the last fight's music", () => {
  it("is in the throne room from the door on, and nowhere before it", () => {
    expect(pickDungeonTrack(RIFT.id, RIFT.floors)).toBe("throneBelow");
    for (let floor = 1; floor < RIFT.floors; floor++) expect(["hollowHymn", "votiveLight"]).toContain(pickDungeonTrack(RIFT.id, floor));
  });
  it("loops on a whole number of bars, and the files are there, with room to spare at both ends", async () => {
    // (Sixteen sixteenths a bar, at 56, 126 and 144 beats a minute.)
    expect(RECORDINGS.throneBelow.loop).toBeCloseTo((12 * 4 * 60) / 56, 4);
    expect(RECORDINGS.noKingButMe.loop).toBeCloseTo((28 * 4 * 60) / 126, 4);
    expect(RECORDINGS.outOfThePit.loop).toBeCloseTo((32 * 4 * 60) / 144, 4);
    const { readFileSync } = await import("node:fs" as string);
    for (const { file, loop } of Object.values(RECORDINGS)) {
      const b: { toString(enc: string, a: number, b: number): string; indexOf(s: string): number; readUInt32BE(at: number): number; length: number } = readFileSync(`public${file}`);
      expect(b.toString("latin1", 4, 8)).toBe("ftyp");
      // How long it is: in its media header, after the scale.
      const at = b.indexOf("mdhd") + 16;
      expect(b.readUInt32BE(at)).toBe(48000);
      expect(b.readUInt32BE(at + 4) / 48000).toBeGreaterThanOrEqual(loop + 2 * LEAD);
      expect(b.length).toBeLessThan(1_000_000);
    }
  });
});
