// The four who are not lost (data/rivals): who waits where, and when they have had enough.
import { describe, expect, it } from "vitest";
import { alongAfter, goDeeper, isBossDepth, makeRun, type DungeonRun } from "@/data/dungeonRun";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { isHoard, omenFor, type EncounterKind } from "@/data/encounters";
import { ALONE, AMBUSHES, beatenBefore, canBeMet, givesIn, heardOf, holdsUpBoss, metAs, NOBODY_THERE, RIVALS, whoIsThere, whoWaits, type RivalId, type RivalSlice } from "@/data/rivals";
import { lostIn } from "@/data/survivors";
import { DECKABLE_UNIT_IDS } from "@/data/units";
import { STARTER_UNIT_IDS } from "@/meta/economy";
import { RNG } from "@/utils/rng";

const starters = [...STARTER_UNIT_IDS];
const seals = (hero: string | null = "knight", round = "normal") => ({ round, hero });
const save = (more: Partial<RivalSlice> = {}): RivalSlice & { deck: string[] } => ({ unlockedUnits: starters, ambushes: [], seals: seals(), deck: starters, ...more });
const everything = [...DECKABLE_UNIT_IDS].filter((u) => !(u in RIVALS));

describe("rivals", () => {
  it("are units of their own, lost nowhere", () => {
    for (const [id, r] of Object.entries(RIVALS)) {
      expect(r.unit).toBe(id);
      expect(DECKABLE_UNIT_IDS).toContain(id);
      expect(lostIn(id)).toBeFalsy();
      expect(r.beaten.length).toBe(r.meets.length);
      expect(ALONE[r.unit].crowd).toBeGreaterThan(0);
    }
    expect(RIVALS.assassin.beaten.length).toBe(AMBUSHES);
  });

  it("speak in lines that fit a bubble, themselves or the hero", () => {
    for (const r of Object.values(RIVALS)) for (const l of [...r.meets.flat(), ...r.beaten.flat(), ...(r.race ? [...r.race.same, ...r.race.fewer, { who: r.unit, says: r.race.counts.says }, { who: r.unit, says: r.race.behind.says }] : []), { who: r.unit, says: r.again }, ...(r.fire ? [{ who: r.unit, says: r.fire }] : [])]) {
      expect(l.says.length, l.says).toBeLessThanOrEqual(110);
      expect(["hero", r.unit]).toContain(l.who);
      expect(l.says).not.toMatch(/legendary/i);
    }
  });

  it("the Orc hunts in The Wilds and nowhere else, until it has joined, whoever else is about", () => {
    for (const id of DUNGEON_IDS) for (const s of [save(), save({ seals: seals(null) }), save({ seals: seals("knight", "hard") })]) expect(whoWaits(s, id) === "orc").toBe(id === "wilds");
    expect(whoWaits(save({ unlockedUnits: [...starters, "orc"] }), "wilds")).toBeNull();
    for (const tier of ["normal", "hard", "elite"]) expect(whoIsThere(save({ unlockedUnits: [...starters, "ogre", "ranger"] }), "wilds", tier, 0).rival).toBe("orc");
    expect([RIVALS.orc.unit, RIVALS.assassin.unit, null].map(holdsUpBoss)).toEqual([true, false, false]);
  });

  it("the Warlock asks for its soul back in The Fallen Cathedral and nowhere else, once there is a lamp", () => {
    for (const id of DUNGEON_IDS) {
      for (const s of [save(), save({ seals: seals(null, "hard") }), save({ ambushes: ["overgrowth"] })]) expect(whoWaits(s, id) === "warlock").toBe(id === "fallen_cathedral");
      expect(whoWaits(save({ seals: seals(null) }), id)).not.toBe("warlock");
    }
    expect(whoWaits(save({ unlockedUnits: [...starters, "warlock"] }), "fallen_cathedral")).toBe("assassin");
    expect(givesIn("warlock", 0) && givesIn("orc", 0) && holdsUpBoss("warlock")).toBe(true);
  });

  it("the Assassin comes for the lamp: three dungeons, three times, and never in the first three or the rift", () => {
    const quiet = ["depths", "bonefields", "wilds", "rift", "yard"];
    const save = (more: Partial<RivalSlice> = {}): RivalSlice => ({ unlockedUnits: [...starters, "orc", "warlock"], ambushes: [], seals: seals(), ...more });
    for (const id of DUNGEON_IDS) {
      expect(whoWaits(save({ seals: seals(null) }), id)).toBeNull();
      expect(whoWaits(save(), id)).toBe(quiet.includes(id) ? null : "assassin");
      expect(whoWaits(save({ unlockedUnits: [...starters, "orc", "warlock", "assassin"] }), id)).toBeNull();
    }
    const ambushes: string[] = [];
    const joined = DUNGEON_IDS.filter((id) => {
      if (whoWaits(save({ ambushes }), id) !== "assassin" || ambushes.length >= AMBUSHES) return false;
      const before = beatenBefore("assassin", { ambushes });
      expect(before).toBe(ambushes.length);
      ambushes.push(id);
      expect(whoWaits(save({ ambushes }), id)).toBeNull();
      return givesIn("assassin", before);
    });
    expect([ambushes.length, joined.length]).toEqual([3, 1]);
  });

  it("nobody lies in wait on a key, nor where two are lost already", () => {
    expect(whoIsThere(save({ unlockedUnits: everything }), "wilds", "elite", 3)).toBe(NOBODY_THERE);
    expect(whoIsThere(save(), "sealed_vault", "normal", 0)).toEqual({ lost: ["arcane_mage", "ice_mage"], stuck: ["ice_mage"], rival: null, before: 0, feud: false });
    expect(whoIsThere(save({ ambushes: ["sealed_vault"] }), "overgrowth", "normal", 0)).toEqual({ lost: ["ranger"], stuck: [], rival: "assassin", before: 1, feud: false });
  });

  it("come after whoever is lost, in a room with a fight, at most once, and hold up no boss", () => {
    const KINDS: EncounterKind[] = ["normal", "treasure_vault", "cursed", "rare_spawn", "treasure_room", "hideout"];
    const walk = (seed: number, rival: RivalId | null, before: number): DungeonRun[] => {
      const rng = new RNG(seed), rooms = [makeRun("wilds", getDungeon("wilds"), seed, "normal", 0, { lost: ["ogre"], stuck: [], rival, before, feud: false })];
      while (!isBossDepth(rooms[rooms.length - 1])) {
        const run = rooms[rooms.length - 1], kinds = KINDS.filter((k) => k !== "rare_spawn" || !run.rareSpawned), kind = kinds[rng.int(0, kinds.length - 1)];
        rooms.push(goDeeper(run, { kind, omen: omenFor(kind) }, { map: rng.next() < 0.1 }));
      }
      return rooms;
    };
    let came = 0;
    for (let seed = 1; seed <= 400; seed++) {
      const [with3, without] = [walk(seed, "assassin", 2), walk(seed, null, 0)];
      expect(with3.map((r) => [r.depth, r.encounter, r.bossDepth, r.found])).toEqual(without.map((r) => [r.depth, r.encounter, r.bossDepth, r.found]));
      const at = with3.filter((r) => r.facing);
      expect(at.length).toBeLessThanOrEqual(1);
      came += at.length;
      for (const r of at) {
        expect(r.found).toBeNull();
        expect(r.along).toContain("ogre");
        expect(isBossDepth(r) || isHoard(r.encounter) || r.encounter === "rare_spawn").toBe(false);
        expect(alongAfter(r)).toEqual(["ogre", "assassin"]);
        expect(alongAfter({ ...r, before: 1 })).toEqual(["ogre"]);
      }
    }
    expect(came).toBeGreaterThan(150);

    // The Orc is nowhere else: the boss waits until he has come, and then no longer.
    for (let seed = 1; seed <= 400; seed++) {
      const rooms = walk(seed, "orc", 0), at = rooms.filter((r) => r.facing === "orc");
      expect(at.length).toBe(1);
      expect([at[0].found, at[0].along.includes("ogre"), isBossDepth(at[0]), isHoard(at[0].encounter)]).toEqual([null, true, false, false]);
      expect(alongAfter(at[0])).toEqual(["ogre", "orc"]);
      expect(alongAfter(at[0], true)).toEqual(["ogre"]);
      const next = (outdone: boolean): DungeonRun => goDeeper(at[0], { kind: "normal", omen: omenFor("normal") }, { outdone });
      expect([next(false).along, next(true).along, next(true).rival]).toEqual([["ogre", "orc"], ["ogre"], null]);
    }
  });

  it("are remembered by what they have said, and stand in the book once they have been heard of", () => {
    expect([0, 1, 2].map((n) => metAs("assassin", n))).toEqual(["assassin", "assassin:1", "assassin:2"]);
    expect(["assassin", "assassin:2", "orc", "ogre", "ice_mage"].every(canBeMet)).toBe(true);
    expect(["assassin:3", "knight", "", "ogre:1"].some(canBeMet)).toBe(false);
    expect(heardOf(save({ seals: seals(null) }))).toEqual(["orc"]);
    expect(heardOf(save())).toEqual(["orc", "assassin", "warlock"]);
  });
});
