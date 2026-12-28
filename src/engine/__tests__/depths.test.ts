// The Depths (PvE) — slice 1: the seeded WaveController + the first monsters.
// Covers the mode's core contract: deterministic waves, the horde honoring the
// enemy concurrent cap, victory only once the whole queue is spent, and the
// two new monster mechanics (Numbing Bite, Putrid Burst).
import { describe, expect, it } from "vitest";
import { MatchController, battleEnemyLedger } from "@/engine/MatchController";
import { WaveController } from "@/engine/WaveController";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { createSimState } from "@/engine/CombatSystem";
import {
  tierForFloor,
  isBossFloor,
  floorStatMultipliers,
  rareSpawnQuestForFloor,
} from "@/data/depths";
import { getDungeon, isBossFloorIn, monsterLevelFor } from "@/data/dungeons";
import { getUnitDef } from "@/data/units";
import { STRENGTH } from "@/engine/BossStrength";
import { levelStatMultipliers } from "@/meta/leveling";
import { DEPTHS_ENEMY_ACTIVE, DEPTHS_MATCH_TIME_SEC, secToTicks } from "@/utils/constants";
import { battleState, digest, place, makeDummy } from "./helpers";

/** Run a full Depths floor with a scripted player deployment. Returns the
 *  controller plus the peak simultaneous enemy count seen across the match. */
function runDepths(
  seed: number,
  floor: number,
  deck: string[],
  dungeonId: string = "depths"
): { mc: MatchController; peakEnemies: number } {
  const mc = new MatchController(seed, deck, [], { mode: "depths", dungeonId, floor });
  deck.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
  let peakEnemies = 0;
  let guard = 0;
  // Guard covers the full Depths clock (300s = 6000 ticks) plus deployment.
  while (
    mc.phase !== "victory" &&
    mc.phase !== "defeat" &&
    mc.phase !== "draw" &&
    guard < 8000
  ) {
    mc.tick();
    peakEnemies = Math.max(peakEnemies, mc.countActive("enemy"));
    guard++;
  }
  return { mc, peakEnemies };
}

/** Drain a WaveController's queue with an unlimited-cap dummy state. */
function drainQueue(seed: number, floor: number): string[] {
  const wc = new WaveController(seed, getDungeon("depths"), floor);
  const s: SimState = createSimState(seed, 120);
  s.activeCaps = { player: 4, enemy: 999 };
  const out: string[] = [];
  let guard = 0;
  while (wc.remaining > 0 && guard < 8000) {
    const before = s.units.length;
    wc.step(s);
    // Two may finish their entrances on the same tick.
    for (const u of s.units.slice(before)) {
      out.push(u.defId);
      // Clear the field so a boss floor's gated sub-waves advance.
      u.state = "dead";
    }
    guard++;
  }
  return out;
}

describe("battleEnemyLedger — slay-quest kill tally", () => {
  it("counts each slain enemy individually (multiset), dedupes seen", () => {
    const s = battleState(1);
    // Three Spore Pods die; a fourth enemy lives; a player unit is ignored.
    const corpses = [
      place(s, "spore_pod", "enemy", 80, 80),
      place(s, "spore_pod", "enemy", 120, 80),
      place(s, "spore_pod", "enemy", 160, 80),
    ];
    place(s, "thornbeast", "enemy", 200, 80); // still alive → not slain
    place(s, "knight", "player", 100, 400); // player corpses never count
    for (const u of corpses) u.state = "dead";

    const { seen, slain } = battleEnemyLedger(s.units);
    // The reported bug returned 1 here (Set-deduped) instead of 3, so a
    // "Slay 18× Spore Pod" bounty ticked +1 per run rather than +1 per kill.
    expect(slain.filter((id) => id === "spore_pod").length).toBe(3);
    expect([...seen].sort()).toEqual(["spore_pod", "thornbeast"]);
  });

  it("a slain player corpse is never counted (enemies only)", () => {
    const s = battleState(2);
    const foe = place(s, "spore_pod", "enemy", 90, 90);
    const ally = place(s, "knight", "player", 100, 400);
    foe.state = "dead";
    ally.state = "dead";
    const { slain } = battleEnemyLedger(s.units);
    expect(slain).toEqual(["spore_pod"]);
  });
});

describe("WaveController — wave composition", () => {
  it("same seed + floor => identical wave, deterministic across runs", () => {
    expect(drainQueue(42, 1)).toEqual(drainQueue(42, 1));
    expect(drainQueue(42, 3)).toEqual(drainQueue(42, 3));
  });

  it("only spawns monsters from the floor's tier (plus its boss + rare spawn)", () => {
    for (const floor of [1, 2, 5]) {
      const tier = tierForFloor(floor);
      const rare = rareSpawnQuestForFloor(floor)?.spawnId;
      const legal = new Set([
        ...Object.keys(tier.monsters),
        tier.boss,
        ...(rare ? [rare] : []),
      ]);
      for (const id of drainQueue(7, floor)) {
        expect(legal.has(id)).toBe(true);
      }
    }
  });

  it("boss floors end with the boss; normal floors have none", () => {
    const floor5 = drainQueue(9, 5);
    expect(isBossFloor(5)).toBe(true);
    expect(floor5[floor5.length - 1]).toBe("bloater");
    expect(drainQueue(9, 1)).not.toContain("bloater");
  });

  it("floor 5 can roll the rare Slime, before the boss (boss stays last)", () => {
    const quest = rareSpawnQuestForFloor(5)!;
    expect(quest.spawnId).toBe("slime");
    // Scan seeds for a run where the rare spawn rolled in (~15% each).
    let withSlime: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withSlime; seed++) {
      const q = drainQueue(seed, 5);
      if (q.includes("slime")) withSlime = q;
    }
    expect(withSlime).not.toBeNull();
    // The Bloater is still the finale, and the Slime emerges just before it.
    expect(withSlime![withSlime!.length - 1]).toBe("bloater");
    expect(withSlime!.indexOf("slime")).toBe(withSlime!.length - 2);
  });

  it("floor 1 spawns at bestiary stats; deeper floors spawn pre-scaled", () => {
    const spawnOne = (floor: number) => {
      const wc = new WaveController(31, getDungeon("depths"), floor);
      const s: SimState = createSimState(31, 120);
      s.activeCaps = { player: 4, enemy: 999 };
      let guard = 0;
      while (s.units.length === 0 && guard < 100) {
        wc.step(s);
        guard++;
      }
      return s.units[0];
    };

    const shallow = spawnOne(1);
    const shallowDef = getUnitDef(shallow.defId);
    expect(shallow.maxHp).toBe(shallowDef.hp);
    expect(shallow.damage).toBe(shallowDef.damage);

    const deep = spawnOne(5);
    const deepDef = getUnitDef(deep.defId);
    const mult = floorStatMultipliers(5);
    expect(deep.maxHp).toBe(Math.round(deepDef.hp * mult.hp));
    expect(deep.hp).toBe(deep.maxHp);
    expect(deep.damage).toBe(Math.round(deepDef.damage * mult.dmg));
    expect(deep.maxHp).toBeGreaterThan(deepDef.hp);
  });

  it("the boss scales with floor depth AND its elite level", () => {
    // Floor 5's Bloater carries the floor multiplier layered over its elite
    // level bake (the dungeon's level + 1 — nested rounding, see NOTES §8), and his own
    // strength on top (BossStrength).
    const wc = new WaveController(9, getDungeon("depths"), 5);
    const s: SimState = createSimState(9, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Clear everything BUT the boss so the gated sub-waves advance while the
      // Bloater survives on the field for the assertion below.
      for (const u of s.units.slice(before)) {
        if (u.defId !== "bloater") u.state = "dead";
      }
      guard++;
    }
    const boss = s.units.find((u) => u.defId === "bloater")!;
    const bossLevel = monsterLevelFor(getDungeon("depths"), "boss");
    expect(bossLevel).toBe(2); // Depths fodder is Lv 1; elites run +1
    expect(boss.level).toBe(bossLevel);
    const lvl = levelStatMultipliers(bossLevel);
    const mult = floorStatMultipliers(5);
    const { life, blow } = STRENGTH.bloater;
    expect(boss.maxHp).toBe(
      Math.round(Math.round(Math.round(getUnitDef("bloater").hp * lvl.hp) * mult.hp) * life[0])
    );
    expect(boss.damage).toBe(
      Math.round(Math.round(Math.round(getUnitDef("bloater").damage * lvl.dmg) * mult.dmg) * blow[0])
    );
  });

  it("deeper floors roll bigger waves", () => {
    // Compare total budget spent via queue length proxy across several seeds
    // (composition is random, so assert on the average).
    const avg = (floor: number) => {
      let total = 0;
      for (let seed = 1; seed <= 10; seed++) total += drainQueue(seed, floor).length;
      return total / 10;
    };
    expect(avg(4)).toBeGreaterThan(avg(1));
  });
});

describe("Depths match — full-floor invariants", () => {
  const DECK = ["knight", "archer", "fire_mage", "ogre"];

  it("same seed + inputs => byte-identical end state (determinism)", () => {
    const a = digest(runDepths(20260701, 1, DECK).mc.state);
    const b = digest(runDepths(20260701, 1, DECK).mc.state);
    expect(b).toBe(a);
  });

  it("resolves to a terminal phase and never exceeds the enemy cap", () => {
    const { mc, peakEnemies } = runDepths(123, 2, DECK);
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
    expect(peakEnemies).toBeLessThanOrEqual(DEPTHS_ENEMY_ACTIVE);
    // The horde must actually use the raised cap — more than Arena's 2.
    expect(peakEnemies).toBeGreaterThan(2);
  });

  it("clearing the whole horde is a victory (queue counts as reserves)", () => {
    // A strong warband vs floor 1 fodder should always clear it.
    const { mc } = runDepths(55, 1, ["aegis_knight", "berserker", "holy_knight", "warrior"]);
    expect(mc.phase).toBe("victory");
    expect(mc.state.enemyReserves).toBe(0);
  });

  it("boss floor 5 completes and fields the Bloater", () => {
    const { mc } = runDepths(77, 5, ["aegis_knight", "berserker", "holy_knight", "warrior"]);
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
    expect(mc.state.units.some((u) => u.defId === "bloater")).toBe(true);
  });

  it("depths matches run on the long PvE clock", () => {
    const mc = new MatchController(5, DECK, [], { mode: "depths", floor: 1 });
    expect(mc.state.clockTicks).toBe(secToTicks(DEPTHS_MATCH_TIME_SEC));
  });

  it("monsters make an entrance before they join the fight", () => {
    const mc = new MatchController(3, ["knight", "archer"], [], {
      mode: "depths",
      floor: 1,
    });
    mc.deploy("player", "knight", { x: 200, y: 620 });
    mc.deploy("player", "archer", { x: 280, y: 640 });
    let guard = 0;
    while (mc.state.arrivals.length === 0 && guard < 400) {
      mc.tick();
      guard++;
    }
    // On its way: made, counted as still to come, but not on the field.
    const first = mc.state.arrivals[0];
    expect(first).toBeDefined();
    expect(mc.countActive("enemy")).toBe(0);
    expect(mc.state.enemyReserves).toBeGreaterThan(0);
    while (mc.countActive("enemy") === 0 && guard < 800) {
      mc.tick();
      guard++;
    }
    const joined = mc.state.units.find((u) => u.team === "enemy")!;
    expect(joined.entered).toBe(true);
    // Everybody comes in above the band's half.
    expect(joined.pos.y).toBeLessThan(360);
  });
});

describe("Zombie Shambler — Numbing Bite", () => {
  it("its melee hit applies a 30% slow", () => {
    const s = battleState(11);
    place(s, "zombie_shambler", "enemy", 240, 520);
    const dummy = makeDummy(place(s, "skeleton", "player", 240, 560)); // in reach

    for (let i = 0; i < 10; i++) stepSimulation(s);

    const slow = dummy.effects.find((e) => e.type === "slow");
    expect(slow).toBeDefined();
    expect(slow!.magnitude).toBe(0.3);
  });
});

describe("Bloater — Putrid Burst", () => {
  it("on death it damages and poisons nearby enemies", () => {
    const s = battleState(13);
    const bloater = place(s, "bloater", "enemy", 240, 520);
    const orc = place(s, "orc", "player", 240, 560); // survives the burst
    bloater.hp = 1; // next hit ruptures it

    let guard = 0;
    while (bloater.state !== "dead" && guard < 100) {
      stepSimulation(s);
      guard++;
    }
    expect(bloater.state).toBe("dead");
    expect(orc.effects.some((e) => e.type === "poison")).toBe(true);
    expect(orc.hp).toBeLessThan(orc.maxHp); // took the 30 burst
  });

  it("the burst does not hit its own team", () => {
    const s = battleState(17);
    const bloater = place(s, "bloater", "enemy", 240, 520);
    const rat = place(s, "giant_rat", "enemy", 260, 520);
    rat.moveSpeed = 0; // keep it inside the blast radius
    const orc = place(s, "orc", "player", 240, 560);
    void orc;
    bloater.hp = 1;

    let guard = 0;
    while (bloater.state !== "dead" && guard < 100) {
      stepSimulation(s);
      guard++;
    }
    expect(rat.effects.some((e) => e.type === "poison")).toBe(false);
  });
});

describe("WaveController — The Bonefields dungeon", () => {
  const bonefields = getDungeon("bonefields");

  /** Drain a Bonefields wave with an unlimited-cap dummy state. */
  const drainBonefields = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, bonefields, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        // Clear the field so a boss floor's gated sub-waves / catalyst / boss
        // advance (they only release once the prior batch is dead).
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainBonefields(3, 1)).toEqual(drainBonefields(3, 1));
    expect(drainBonefields(3, 3)).toEqual(drainBonefields(3, 3));
  });

  it("only spawns Bonefields monsters (+ its boss + the rare Lich)", () => {
    const tier = bonefields.tiers[0];
    const legal = new Set([
      ...Object.keys(tier.monsters),
      tier.boss,
      bonefields.quest!.spawnId,
    ]);
    for (const id of drainBonefields(5, 5)) expect(legal.has(id)).toBe(true);
  });

  it("floor 5 is the boss floor and ends with the Abomination", () => {
    expect(isBossFloorIn(bonefields, 5)).toBe(true);
    const q = drainBonefields(9, 5);
    expect(q[q.length - 1]).toBe("abomination");
    // Earlier floors are not boss floors — no Abomination.
    expect(drainBonefields(9, 1)).not.toContain("abomination");
  });

  it("floor 5 can roll the rare Lich, just before the boss", () => {
    let withLich: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withLich; seed++) {
      const q = drainBonefields(seed, 5);
      if (q.includes("lich")) withLich = q;
    }
    expect(withLich).not.toBeNull();
    // The Abomination is still the finale; the Lich emerges just before it.
    expect(withLich![withLich!.length - 1]).toBe("abomination");
    expect(withLich!.indexOf("lich")).toBe(withLich!.length - 2);
  });

  it("a full Bonefields boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      77,
      5,
      ["aegis_knight", "berserker", "holy_knight", "warrior"],
      "bonefields"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Wilds dungeon", () => {
  const wilds = getDungeon("wilds");

  /** Drain a Wilds wave with an unlimited-cap dummy state. */
  const drainWilds = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, wilds, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        // Clear the field so a boss floor's gated sub-waves / catalyst / boss
        // advance (they only release once the prior batch is dead).
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainWilds(4, 2)).toEqual(drainWilds(4, 2));
  });

  it("only spawns Wilds monsters (+ its boss + the rare Apex Beast)", () => {
    const tier = wilds.tiers[0];
    const legal = new Set([
      ...Object.keys(tier.monsters),
      tier.boss,
      wilds.quest!.spawnId,
    ]);
    for (const id of drainWilds(8, 5)) expect(legal.has(id)).toBe(true);
  });

  it("floor 5 is the boss floor and ends with the Dire Alpha", () => {
    expect(isBossFloorIn(wilds, 5)).toBe(true);
    const q = drainWilds(9, 5);
    expect(q[q.length - 1]).toBe("dire_alpha");
    expect(drainWilds(9, 1)).not.toContain("dire_alpha");
  });

  it("floor 5 can roll the rare Apex Beast, just before the boss", () => {
    let withApex: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withApex; seed++) {
      const q = drainWilds(seed, 5);
      if (q.includes("apex_beast")) withApex = q;
    }
    expect(withApex).not.toBeNull();
    expect(withApex![withApex!.length - 1]).toBe("dire_alpha");
    expect(withApex!.indexOf("apex_beast")).toBe(withApex!.length - 2);
  });

  it("a full Wilds boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      88,
      5,
      ["aegis_knight", "berserker", "holy_knight", "warrior"],
      "wilds"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Sealed Vault dungeon", () => {
  const vault = getDungeon("sealed_vault");

  /** Drain a Sealed Vault wave with an unlimited-cap dummy state. */
  const drainVault = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, vault, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        // Clear the field so a boss floor's gated sub-waves / catalyst / boss
        // advance (they only release once the prior batch is dead).
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainVault(6, 2)).toEqual(drainVault(6, 2));
  });

  it("floor 5 is the boss floor and ends with the Rune Golem", () => {
    expect(isBossFloorIn(vault, 5)).toBe(true);
    const q = drainVault(9, 5);
    expect(q[q.length - 1]).toBe("rune_golem");
    expect(drainVault(9, 1)).not.toContain("rune_golem");
  });

  it("floor 5 can roll the rare Archmage, just before the boss", () => {
    let withMage: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withMage; seed++) {
      const q = drainVault(seed, 5);
      if (q.includes("archmage")) withMage = q;
    }
    expect(withMage).not.toBeNull();
    expect(withMage![withMage!.length - 1]).toBe("rune_golem");
    expect(withMage!.indexOf("archmage")).toBe(withMage!.length - 2);
  });

  it("a full Sealed Vault boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      55,
      5,
      ["aegis_knight", "berserker", "holy_knight", "warrior"],
      "sealed_vault"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Overgrowth dungeon", () => {
  const grove = getDungeon("overgrowth");

  /** Drain an Overgrowth wave with an unlimited-cap dummy state. */
  const drainGrove = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, grove, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        // Clear the field so a boss floor's gated sub-waves / catalyst / boss
        // advance (they only release once the prior batch is dead).
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainGrove(7, 2)).toEqual(drainGrove(7, 2));
  });

  it("floor 5 is the boss floor and ends with the Elder Treant", () => {
    expect(isBossFloorIn(grove, 5)).toBe(true);
    const q = drainGrove(9, 5);
    expect(q[q.length - 1]).toBe("elder_treant");
    expect(drainGrove(9, 1)).not.toContain("elder_treant");
  });

  it("floor 5 can roll the rare Wildheart, just before the boss", () => {
    let withHeart: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withHeart; seed++) {
      const q = drainGrove(seed, 5);
      if (q.includes("wildheart")) withHeart = q;
    }
    expect(withHeart).not.toBeNull();
    expect(withHeart![withHeart!.length - 1]).toBe("elder_treant");
    expect(withHeart!.indexOf("wildheart")).toBe(withHeart!.length - 2);
  });

  it("a full Overgrowth boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      33,
      5,
      ["aegis_knight", "berserker", "holy_knight", "warrior"],
      "overgrowth"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Eclipse Spire dungeon", () => {
  const spire = getDungeon("eclipse_spire");

  /** Drain an Eclipse Spire wave with an unlimited-cap dummy state. */
  const drainSpire = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, spire, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        // Clear the field so a boss floor's gated sub-waves / catalyst / boss
        // advance (they only release once the prior batch is dead).
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainSpire(2, 2)).toEqual(drainSpire(2, 2));
  });

  it("floor 5 is the boss floor and ends with the Eclipse Warden", () => {
    expect(isBossFloorIn(spire, 5)).toBe(true);
    const q = drainSpire(9, 5);
    expect(q[q.length - 1]).toBe("eclipse_warden");
    expect(drainSpire(9, 1)).not.toContain("eclipse_warden");
  });

  it("floor 5 can roll the rare Eclipse Herald, just before the boss", () => {
    let withHerald: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withHerald; seed++) {
      const q = drainSpire(seed, 5);
      if (q.includes("eclipse_herald")) withHerald = q;
    }
    expect(withHerald).not.toBeNull();
    expect(withHerald![withHerald!.length - 1]).toBe("eclipse_warden");
    expect(withHerald!.indexOf("eclipse_herald")).toBe(withHerald!.length - 2);
  });

  it("a full Eclipse Spire boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      21,
      5,
      ["aegis_knight", "berserker", "holy_knight", "warrior"],
      "eclipse_spire"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Deep Forge dungeon", () => {
  const forge = getDungeon("deep_forge");

  /** Drain a Deep Forge wave with an unlimited-cap dummy state. */
  const drainForge = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, forge, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        // Clear the field so a boss floor's gated sub-waves / catalyst / boss
        // advance (they only release once the prior batch is dead).
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainForge(8, 2)).toEqual(drainForge(8, 2));
  });

  it("floor 5 is the boss floor and ends with the Forge Golem", () => {
    expect(isBossFloorIn(forge, 5)).toBe(true);
    const q = drainForge(9, 5);
    expect(q[q.length - 1]).toBe("forge_golem");
    expect(drainForge(9, 1)).not.toContain("forge_golem");
  });

  it("floor 5 can roll the rare Ancient Automaton, just before the boss", () => {
    let withRelic: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withRelic; seed++) {
      const q = drainForge(seed, 5);
      if (q.includes("ancient_automaton")) withRelic = q;
    }
    expect(withRelic).not.toBeNull();
    expect(withRelic![withRelic!.length - 1]).toBe("forge_golem");
    expect(withRelic!.indexOf("ancient_automaton")).toBe(withRelic!.length - 2);
  });

  it("a full Deep Forge boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      44,
      5,
      ["aegis_knight", "berserker", "holy_knight", "warrior"],
      "deep_forge"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Fallen Cathedral dungeon", () => {
  const cathedral = getDungeon("fallen_cathedral");

  /** Drain a Cathedral wave with an unlimited-cap dummy state. */
  const drainCathedral = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, cathedral, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainCathedral(8, 2)).toEqual(drainCathedral(8, 2));
  });

  it("floor 5 is the boss floor and ends with Seraphiel the Forsworn", () => {
    expect(isBossFloorIn(cathedral, 5)).toBe(true);
    const q = drainCathedral(9, 5);
    expect(q[q.length - 1]).toBe("fallen_seraph");
    expect(drainCathedral(9, 1)).not.toContain("fallen_seraph");
  });

  it("floor 5 can roll the rare Penitent, just before the boss", () => {
    let withAngel: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withAngel; seed++) {
      const q = drainCathedral(seed, 5);
      if (q.includes("penitent")) withAngel = q;
    }
    expect(withAngel).not.toBeNull();
    expect(withAngel![withAngel!.length - 1]).toBe("fallen_seraph");
    expect(withAngel!.indexOf("penitent")).toBe(withAngel!.length - 2);
  });

  it("a full Fallen Cathedral boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      44,
      5,
      ["knight", "priest", "berserker", "mystic_archer"],
      "fallen_cathedral"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — The Rogue's Den dungeon", () => {
  const den = getDungeon("rogues_den");

  /** Drain a Den wave with an unlimited-cap dummy state. */
  const drainDen = (seed: number, floor: number): string[] => {
    const wc = new WaveController(seed, den, floor);
    const s: SimState = createSimState(seed, 120);
    s.activeCaps = { player: 4, enemy: 999 };
    const out: string[] = [];
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      // Two can join on the same tick.
      for (const u of s.units.slice(before)) {
        out.push(u.defId);
        u.state = "dead";
      }
      guard++;
    }
    return out;
  };

  it("same seed + floor => identical wave (deterministic)", () => {
    expect(drainDen(8, 2)).toEqual(drainDen(8, 2));
  });

  it("floor 5 is the boss floor and ends with the Bandit King", () => {
    expect(isBossFloorIn(den, 5)).toBe(true);
    const q = drainDen(9, 5);
    expect(q[q.length - 1]).toBe("bandit_king");
    expect(drainDen(9, 1)).not.toContain("bandit_king");
  });

  it("floor 5 can roll the rare Silencer, just before the boss", () => {
    let withMask: string[] | null = null;
    for (let seed = 1; seed <= 500 && !withMask; seed++) {
      const q = drainDen(seed, 5);
      if (q.includes("silencer")) withMask = q;
    }
    expect(withMask).not.toBeNull();
    expect(withMask![withMask!.length - 1]).toBe("bandit_king");
    expect(withMask!.indexOf("silencer")).toBe(withMask!.length - 2);
  });

  it("a full Rogue's Den boss-floor descent resolves to a terminal phase", () => {
    const { mc } = runDepths(
      44,
      5,
      ["knight", "rogue", "assassin", "trickster"],
      "rogues_den"
    );
    expect(["victory", "defeat", "draw"]).toContain(mc.phase);
  });
});

describe("WaveController — boss-floor pacing (fodder pool → rare → boss)", () => {
  const dungeon = getDungeon("bonefields");
  const BOSS = "abomination";
  const RARE = "lich";

  /** Drive a boss floor, CLEARING the field each tick, and log the spawn order
   *  plus the telegraph banners in the order they first appeared. */
  function simulate(seed: number): { spawns: string[]; banners: string[] } {
    const wc = new WaveController(seed, dungeon, 5);
    const s: SimState = createSimState(seed, 300);
    s.activeCaps = { player: 4, enemy: 12 };
    const spawns: string[] = [];
    const banners: string[] = [];
    let lastBanner: unknown = null;
    let guard = 0;
    while (wc.remaining > 0 && guard < 8000) {
      const before = s.units.length;
      wc.step(s);
      if (s.waveBanner && s.waveBanner !== lastBanner) banners.push(s.waveBanner.kind);
      lastBanner = s.waveBanner;
      if (s.units.length > before) spawns.push(s.units[s.units.length - 1].defId);
      for (const u of s.units) if (u.team === "enemy") u.state = "dead"; // clear
      guard++;
    }
    return { spawns, banners };
  }

  it("gathers the boss-floor fodder into one gated pool (no sub-waves)", () => {
    const plan = new WaveController(1, dungeon, 5).planForTest();
    expect(plan).not.toBeNull();
    expect(plan!.boss).toBe(BOSS);
    expect(plan!.fodder.length).toBeGreaterThan(0);
    const legal = new Set(Object.keys(dungeon.tiers[0].monsters));
    for (const id of plan!.fodder) expect(legal.has(id)).toBe(true);
    // Non-boss floors have no phased plan.
    expect(new WaveController(1, dungeon, 1).planForTest()).toBeNull();
  });

  it("holds the boss off the field until the fodder is cleared", () => {
    // Step a long while WITHOUT clearing: only the first sub-wave spawns, the
    // boss never appears, and nothing is telegraphed while fodder still lives.
    const wc = new WaveController(3, dungeon, 5);
    const s: SimState = createSimState(3, 300);
    s.activeCaps = { player: 4, enemy: 12 };
    for (let i = 0; i < 800; i++) wc.step(s);
    expect(s.units.some((u) => u.defId === BOSS)).toBe(false);
    expect(s.waveBanner).toBeNull();
    expect(wc.remaining).toBeGreaterThan(0); // boss (+ later waves) still pending
  });

  it("telegraphs the boss, then spawns it, once the fodder is cleared", () => {
    // A seed WITHOUT a rare roll → the sequence is just fodder → boss.
    let seed = 1;
    while (new WaveController(seed, dungeon, 5).planForTest()!.catalyst) seed++;
    const { spawns, banners } = simulate(seed);
    expect(spawns[spawns.length - 1]).toBe(BOSS); // boss enters last
    expect(banners).toEqual(["boss"]); // one boss telegraph, no rare
  });

  it("gives the rare catalyst its own telegraph before the boss", () => {
    // A seed WHERE the rare rolled.
    let seed = 1;
    while (!new WaveController(seed, dungeon, 5).planForTest()!.catalyst) seed++;
    const { spawns, banners } = simulate(seed);
    expect(banners).toEqual(["rare", "boss"]); // rare telegraphed first, then boss
    expect(spawns[spawns.length - 1]).toBe(BOSS);
    expect(spawns[spawns.length - 2]).toBe(RARE); // rare enters just before the boss
  });
});
