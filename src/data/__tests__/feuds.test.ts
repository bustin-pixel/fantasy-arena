// The ten born Legendary (data/feuds): where they are won, and that it is the only way.
import { describe, expect, it } from "vitest";
import { goDeeper, isBossDepth, makeRun } from "@/data/dungeonRun";
import { DUNGEON_IDS, getDungeon, milestoneUnlocksFor } from "@/data/dungeons";
import { assignOmens, omenFor } from "@/data/encounters";
import { BORN_LEGENDARY, FEUD_CHANCE, FEUDS, feudFor, feudWaits, openFeud, wonBy } from "@/data/feuds";
import { canBeMet, whoIsThere, type RivalSlice } from "@/data/rivals";
import { lostIn } from "@/data/survivors";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { STARTER_UNIT_IDS } from "@/meta/economy";

const starters = [...STARTER_UNIT_IDS];
const save = (more: Partial<RivalSlice> = {}): RivalSlice & { deck: string[] } => ({ unlockedUnits: starters, ambushes: [], seals: { round: "hard", hero: "knight" }, deck: starters, ...more });

describe("feuds", () => {
  it("are fought by everybody who is born Legendary, each in a dungeon of its own", () => {
    expect([...BORN_LEGENDARY].sort()).toEqual(DECKABLE_UNIT_IDS.filter((u) => getUnitDef(u).rarity === "legendary").sort());
    expect(Object.keys(FEUDS).sort()).toEqual(DUNGEON_IDS.filter((id) => id in FEUDS).sort());
    expect(Object.keys(FEUDS)).toHaveLength(9);
    for (const [id, feud] of Object.entries(FEUDS)) {
      expect(getDungeon(id).rare, id).toBeDefined();
      if (feud.too) expect(feud.too).toBe(getDungeon(id).rare!.spawnId);
      for (const u of wonBy(feud)) {
        expect(feudFor(u)).toBe(feud);
        expect(canBeMet(u)).toBe(true);
        // Nobody else gives them away.
        expect(lostIn(u)).toBeFalsy();
        expect(starters).not.toContain(u);
        for (const d of DUNGEON_IDS) expect(Object.values(milestoneUnlocksFor(d))).not.toContain(u);
      }
    }
  });

  it("speak in lines that fit a bubble, and every one of them can be there to say it", () => {
    for (const [id, f] of Object.entries(FEUDS)) {
      const foe = getDungeon(id).rare!.spawnId;
      for (const l of [...f.meets, ...f.beaten, { who: f.unit, says: f.again }, { who: f.unit, says: f.fire }]) {
        expect(l.says.length, l.says).toBeLessThanOrEqual(110);
        expect(l.says).not.toMatch(/legendary|\bseals?\b/i);
      }
      for (const l of f.meets) expect(["hero", f.unit, foe]).toContain(l.who);
      for (const l of f.beaten) expect(["hero", ...wonBy(f)]).toContain(l.who);
      expect(f.clue.length, f.clue).toBeLessThanOrEqual(110);
      expect(f.clue).toMatch(/Only on Hard\.$/);
    }
  });

  it("wait on Hard and nowhere else, as long as somebody is still to be won there", () => {
    for (const id of Object.keys(FEUDS)) {
      for (const tier of ["normal", "elite"]) expect(whoIsThere(save(), id, tier, 0).feud).toBe(false);
      expect(whoIsThere(save(), id, "elite", 3).feud).toBe(false);
      expect(whoIsThere(save(), id, "hard", 0).feud).toBe(true);
      const all = wonBy(FEUDS[id]);
      expect(feudWaits(id, [...starters, ...all], "hard", 0)).toBe(false);
      for (const u of all.slice(1)) expect(openFeud(id, [...starters, ...all.filter((o) => o !== u)])).toBe(FEUDS[id]);
    }
    for (const id of ["rift", "yard"]) expect(feudWaits(id, starters, "hard", 0)).toBe(false);
  });

  it("are met in about four descents in ten, as the rare one is elsewhere", () => {
    const dungeon = getDungeon("depths");
    let met = 0;
    const N = 3000;
    for (let seed = 1; seed <= N; seed++) {
      let run = makeRun("depths", dungeon, seed, "hard", 0, { lost: [], stuck: [], rival: null, before: 0, feud: true });
      expect(run.feud).toBe(true);
      while (!isBossDepth(run)) {
        const paths = Object.values(assignOmens(seed * 31 + run.depth, dungeon, run.depth + 1, run.depth + 1 === run.bossDepth, !run.rareSpawned, true, FEUD_CHANCE));
        const kind = paths[seed % paths.length].kind;
        run = goDeeper(run, { kind, omen: omenFor(kind) }, {});
        expect(run.feud).toBe(true);
      }
      if (run.rareSpawned) met++;
    }
    expect(met / N).toBeGreaterThan(0.33);
    expect(met / N).toBeLessThan(0.5);
  });
});
