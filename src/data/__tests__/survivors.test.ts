// Who is lost in the dungeons (data/survivors): everybody can be found on any way down,
// nobody twice, and whoever is found joins with the dungeon's first clear.
import { describe, expect, it } from "vitest";
import { goDeeper, isBossDepth, makeRun, type DungeonRun } from "@/data/dungeonRun";
import { getDungeon, milestoneUnlocksFor } from "@/data/dungeons";
import { NOBODY_THERE } from "@/data/rivals";
import { isHoard, omenFor, type EncounterKind } from "@/data/encounters";
import { canBeHelped, farewell, lostIn, stillLost, SURVIVORS, survivorsOf, underBoss } from "@/data/survivors";
import { DECKABLE_UNIT_IDS } from "@/data/units";
import { STARTER_UNIT_IDS } from "@/meta/economy";
import { RNG } from "@/utils/rng";

const starters = [...STARTER_UNIT_IDS];
const depths = getDungeon("depths");
const KINDS: EncounterKind[] = ["normal", "treasure_vault", "cursed", "rare_spawn", "treasure_room", "hideout"];

/** A way down by chance, to the boss's door. */
function wander(seed: number, owned: readonly string[] | null): DungeonRun[] {
  const rng = new RNG(seed);
  const rooms = [makeRun("depths", depths, seed, "normal", 0, { ...NOBODY_THERE, lost: owned ? stillLost("depths", owned) : [] })];
  while (!isBossDepth(rooms[rooms.length - 1])) {
    const run = rooms[rooms.length - 1];
    const kinds = KINDS.filter((k) => k !== "rare_spawn" || !run.rareSpawned);
    const kind = kinds[rng.int(0, kinds.length - 1)];
    rooms.push(goDeeper(run, { kind, omen: omenFor(kind) }, { map: rng.next() < 0.1 }));
    if (rooms.length > 40) throw new Error("no boss");
  }
  return rooms;
}

describe("the lost", () => {
  it("are units the dungeon gives with its first clear, so nobody can be missed", () => {
    for (const id of Object.keys(SURVIVORS)) {
      const gifts = Object.values(milestoneUnlocksFor(id));
      for (const s of survivorsOf(id)) {
        // (The one in the ice is a find of its own.)
        if (!s.needs) expect(gifts, s.unit).toContain(s.unit);
        expect(DECKABLE_UNIT_IDS).toContain(s.unit);
        expect(lostIn(s.unit)).toBe(id);
      }
    }
  });

  it("are all found before the boss, in rooms with a fight, whatever way is taken", () => {
    for (let seed = 1; seed <= 600; seed++) {
      const rooms = wander(seed, starters);
      expect(rooms.flatMap((r) => r.found ?? []), `seed ${seed}`).toEqual(["warrior", "fire_mage"]);
      for (const r of rooms) {
        if (!r.found) continue;
        expect(r.depth).toBeGreaterThan(1);
        expect(isBossDepth(r) || isHoard(r.encounter) || r.encounter === "rare_spawn").toBe(false);
        expect(r.along).not.toContain(r.found);
      }
      const last = rooms[rooms.length - 1];
      expect([last.lost, last.along, last.found]).toEqual([[], ["warrior", "fire_mage"], null]);
    }
  });

  it("are nobody the player has already; and without them the way is as it was", () => {
    for (let seed = 1; seed <= 200; seed++) {
      const [all, none] = [wander(seed, [...starters, "warrior", "fire_mage", "berserker"]), wander(seed, null)];
      expect(all.flatMap((r) => [r.found, ...r.along]).filter(Boolean)).toEqual([]);
      expect(all.map((r) => [r.depth, r.encounter, r.bossDepth])).toEqual(none.map((r) => [r.depth, r.encounter, r.bossDepth]));
      expect(wander(seed, [...starters, "warrior"]).flatMap((r) => r.found ?? [])).toEqual(["fire_mage"]);
    }
    expect(stillLost("depths", starters)).toEqual(["warrior", "fire_mage"]);
    expect(underBoss("depths", starters)).toBe("berserker");
    expect(underBoss("depths", ["berserker"])).toBeNull();
  });

  it("speak in lines that fit a bubble, only of whom is there, and never of seals", () => {
    const some = [[], ["warrior"], ["fire_mage"], ["warrior", "fire_mage"]];
    const lines = some.flatMap((along) => [
      ...survivorsOf("depths").flatMap((s) => [...(s.tells?.(along.filter((a) => a !== s.unit)) ?? []).map((l) => ({ ...l, there: [...along, s.unit] })), ...[s.again, s.fire].flatMap((says) => (says ? [{ who: s.unit, says, there: [s.unit] }] : []))]),
      ...[null, "berserker"].flatMap((freed) => farewell("depths", freed, along).map((l) => ({ ...l, there: [...along, ...(freed ? [freed] : [])] }))),
    ]);
    expect(lines.length).toBeGreaterThan(20);
    for (const l of lines) {
      expect(l.says.length, l.says).toBeLessThanOrEqual(110);
      expect(l.says).not.toMatch(/\bseals?\b|legendary/i);
      if (l.who !== "hero") expect(l.there, l.says).toContain(l.who);
    }
  });

  it("have a word for every ear in every other dungeon too, and the lamp is no secret any more", () => {
    for (const id of Object.keys(SURVIVORS).filter((d) => d !== "depths")) for (const s of survivorsOf(id)) {
      const others = survivorsOf(id).map((x) => x.unit).filter((u) => u !== s.unit);
      for (const along of [[], others]) {
        const lines = [...(s.tells?.(along) ?? []), ...(s.last ?? []), ...farewell(id, null, [...along, s.unit]), ...[s.again, s.fire, s.needs?.stuck, s.needs?.again].filter(Boolean).map((l) => (typeof l === "string" ? { who: s.unit, says: l } : l!))].flat() as { who: string; says: string }[];
        expect(lines.length, s.unit).toBeGreaterThan(3);
        for (const l of lines) {
          expect(l.says.length, l.says).toBeLessThanOrEqual(110);
          expect(l.says).not.toMatch(/legendary/i);
          // (Whoever is only there for the scene has a say too: a copy, a bandit.)
          if (l.who !== "hero" && !/^(copy_[a-z]|scene\d)$/.test(l.who)) expect([s.unit, ...along, s.needs?.unit], l.says).toContain(l.who);
        }
      }
    }
  });

  it("stay where they are without the help they need, on any difficulty", () => {
    expect(stillLost("sealed_vault", starters)).toEqual(["arcane_mage", "ice_mage"]);
    expect(stillLost("sealed_vault", starters, false)).toEqual(["ice_mage"]);
    expect(stillLost("sealed_vault", [...starters, "ice_mage"], false)).toEqual([]);
    expect(stillLost("wilds", starters, false)).toEqual([]);
    expect([canBeHelped("ice_mage", ["knight", "mage"]), canBeHelped("ice_mage", ["knight", "fire_mage"]), canBeHelped("ogre", [])]).toEqual([false, true, true]);
  });
});
