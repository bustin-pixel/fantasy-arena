// Nothing holds a dungeon boss, a rare or the mimic (the user, 2026-12-27: "unstunnable and
// immune to all cc", "rares and mimic too"): BOSS_WARDS in data/units. What only hurts him still does, and a Taunt still turns him.
import { describe, expect, it } from "vitest";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { ABILITIES } from "@/data/abilities";
import { getUnitDef } from "@/data/units";
import { stepSimulation } from "@/engine/CombatSystem";
import { sendAsRare } from "@/engine/kits/rares";
import {
  applyEffect, attackDelayMultiplier, hasEffect, isIncapacitated, makeEffect, moveSpeedMultiplier,
} from "@/engine/StatusEffectSystem";
import type { SimState } from "@/engine/CombatSystem";
import type { StatusEffectType, Unit } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

const BOSSES = [...DUNGEON_IDS.flatMap((id) => getDungeon(id).tiers.flatMap((t) => t.boss ?? [])), "dusk_warden"];
const RARES = DUNGEON_IDS.map((id) => getDungeon(id).quest!.spawnId);
const ALL = [...BOSSES, ...RARES, "mimic"];
/** As it comes in the game: a rare is stamped by whoever sends it in. */
const send = (s: SimState, id: string): Unit => {
  const u = place(s, id, "enemy", 240, 200);
  if (RARES.includes(id)) sendAsRare(u, "normal");
  return u;
};
const CONTROL: StatusEffectType[] = ["stun", "slow", "snare", "silence", "fear", "polymorph"];
const put = (type: StatusEffectType, cold?: true) =>
  makeEffect(type, { source: "x", durationSec: 5, magnitude: 0.5, damagePerTick: 5, tickIntervalSec: 0.5, cold });

describe("nothing holds a boss, a rare or the mimic", () => {
  it.each(ALL)("%s: no stun, slow, snare, silence, fear or sheep, and frost does not slow it", (id) => {
    const b = send(battleState(1), id);
    for (const type of CONTROL) {
      applyEffect(b, put(type));
      expect([type, hasEffect(b, type)]).toEqual([type, false]);
    }
    // Frost comes as a slow or as a stun (the Ice Mage's freeze).
    applyEffect(b, put("slow", true));
    applyEffect(b, put("stun", true));
    expect(hasEffect(b, "stun")).toBe(false);
    expect(isIncapacitated(b)).toBe(false);
    expect(moveSpeedMultiplier(b)).toBe(1);
    expect(attackDelayMultiplier(b)).toBe(1);
  });

  it.each(ALL)("%s: a Taunt, fire, poison and a curse still take", (id) => {
    const b = send(battleState(1), id);
    for (const type of ["taunt", "burn", "poison", "curse"] as const) {
      applyEffect(b, put(type));
      expect([type, hasEffect(b, type)]).toEqual([type, true]);
    }
  });

  it("only the Forge Golem keeps the chill, and only the chill", () => {
    for (const id of [...ALL, "aegis_knight"]) {
      const u = send(battleState(1), id);
      applyEffect(u, put("slow", true));
      expect([id, u.effects.some((e) => e.cold)]).toEqual([id, id === "forge_golem"]);
    }
    for (const id of ALL) {
      const u = send(battleState(1), id);
      applyEffect(u, put("stun", true));
      expect([id, u.effects.map((e) => e.type)]).toEqual([id, id === "forge_golem" ? ["slow"] : []]);
    }
  });

  it("your own Archmage is held like anybody, but for the sheep; so is the treasure goblin", () => {
    for (const [id, not] of [["archmage", ["polymorph"]], ["treasure_goblin", []]] as const) {
      const u = place(battleState(1), id, id === "archmage" ? "player" : "enemy", 240, 200);
      for (const type of CONTROL) applyEffect(u, put(type));
      expect([id, CONTROL.filter((t) => !hasEffect(u, t))]).toEqual([id, not]);
    }
  });

  it("no text still tells anybody to stun one", () => {
    for (const id of ALL.filter((x) => x !== "archmage")) {
      const def = getUnitDef(id);
      const said = [ABILITIES[def.ability].description, ...(def.traits ?? []).map((t) => t.description)].join(" ");
      expect([id, /a stun |stun (it|him)|is stunned|stops (him|it)\b/i.test(said)]).toEqual([id, false]);
    }
  });
});

describe("nobody wastes a trick on a boss", () => {
  it("he walks over the Hunter's trap, and it still catches the next one", () => {
    const s = battleState(1);
    s.traps.push({ x: 240, y: 200, team: "player" } as (typeof s.traps)[number]);
    const b = makeDummy(place(s, "bloater", "enemy", 240, 200));
    b.abilityCooldown = 1e9;
    makeDummy(place(s, "skeleton", "player", 240, 600));
    stepSimulation(s);
    expect(s.traps).toHaveLength(1);
    const next = makeDummy(place(s, "skeleton", "enemy", 240, 200));
    next.pos = { x: s.traps[0].x, y: s.traps[0].y };
    stepSimulation(s);
    expect(s.traps).toHaveLength(0);
    expect(hasEffect(next, "stun")).toBe(true);
    expect(hasEffect(b, "stun")).toBe(false);
  });

  it("the Trickster keeps his kick for a caster it stops", () => {
    for (const [id, kicks] of [["bloater", false], ["bonecaller", true]] as const) {
      const s = battleState(1);
      const foe = makeDummy(place(s, id, "enemy", 240, 200));
      const t = makeDummy(place(s, "trickster", "player", 240, 560));
      foe.castTicks = foe.castTicksMax = 40;
      foe.abilityCooldown = 1e9;
      stepSimulation(s);
      expect([id, t.shadowCooldown > 0]).toEqual([id, kicks]);
    }
  });
});
