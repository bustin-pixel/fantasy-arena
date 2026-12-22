// Kit-owned timers honour cooldown reduction and cast-time reduction.
//
// Regression: the Chrono Amulet (itemMods.cooldownMult), the commander's Keen
// Focus (teamMods.abilityCooldownMult) and Swift Incantation
// (teamMods.castTimeMult) were only applied at the engine's own cast seam. Kits
// that keep their own timers stamped the RAW cooldown / cast time, so the
// reduction silently did nothing for: Priest Renew, Druid Rejuvenation,
// Necromancer Curse + Terrify, Seraph Divine Light + Sanctuary + Resurrection.
// They now go through ctx.cooldownTicks / ctx.castTicks — the same formula as
// the engine seam: round(base × itemMult × teamMult), cast time floored at 1.
import { describe, it, expect } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { abilityCastTimeTicks, abilityCooldownTicks } from "@/engine/AbilitySystem";
import { resolveLoadoutMods } from "@/data/items";
import type { ItemCarry } from "@/entities/createUnit";
import type { Unit } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

const KEEN_FOCUS_R3 = 1 - 0.03 * 3; // 0.91
const SWIFT_INCANTATION_R2 = 1 - 0.1 * 2; // 0.8
const CHRONO = 0.76; // legendary 3★ Chrono Amulet

function chrono(defId: string): ItemCarry {
  const mods = resolveLoadoutMods({ trinket: "chrono_amulet:legendary:3" })!;
  return { mods, owner: defId };
}

type CdField =
  | "abilityCooldown"
  | "renewCooldown"
  | "rejuvCooldown"
  | "curseCooldown"
  | "sanctuaryCooldown";

interface RigOpts {
  item?: boolean; // wear the Chrono Amulet
  teamCd?: number; // teamMods.player.abilityCooldownMult
  teamCast?: number; // teamMods.player.castTimeMult
  enemyNear?: boolean; // inside Terrify reach
  corpse?: boolean; // a fallen hero for the Seraph to raise
  sec?: number;
}

/** Run `defId` for `sec` seconds with everyone kept alive and one ally hurt.
 *  Returns the largest value each cooldown field was ever SET to (they only
 *  count down between sets, so the max is the stamped value) and the cast bar
 *  each wind-up began with — keyed "targeted" (Curse / Resurrection: a
 *  castTargetUid is set) or "untargeted" (Terrify / Divine Light). */
function rig(defId: string, o: RigOpts = {}) {
  const s: SimState = battleState(4);
  s.teamMods.player.abilityCooldownMult = o.teamCd ?? 1;
  s.teamMods.player.castTimeMult = o.teamCast ?? 1;
  const caster = place(s, defId, "player", 240, 600, 1, o.item ? chrono(defId) : undefined);
  caster.moveSpeed = 0;
  caster.damage = 0;
  const ally = makeDummy(place(s, "skeleton", "player", 270, 610));
  makeDummy(place(s, "skeleton", "enemy", 240, o.enemyNear ? 480 : 300));
  if (o.corpse) {
    const hero: Unit = place(s, "archer", "player", 300, 560); // a deckable hero
    hero.hp = 0;
    hero.state = "dead";
    hero.animState = "dead";
  }
  const cd: Record<CdField, number> = {
    abilityCooldown: 0,
    renewCooldown: 0,
    rejuvCooldown: 0,
    curseCooldown: 0,
    sanctuaryCooldown: 0,
  };
  const cast: { targeted: number[]; untargeted: number[] } = { targeted: [], untargeted: [] };
  let prevCast = 0;
  for (let i = 0; i < (o.sec ?? 30) * 20; i++) {
    ally.hp = ally.maxHp - 500; // always someone to heal
    caster.hp = caster.maxHp - 1; // (Seraph: "someone on the team is hurt")
    stepSimulation(s);
    for (const f of Object.keys(cd) as CdField[]) cd[f] = Math.max(cd[f], caster[f]);
    if (caster.castTicks > 0 && prevCast === 0) {
      (caster.castTargetUid ? cast.targeted : cast.untargeted).push(caster.castTicksMax);
    }
    prevCast = caster.castTicks;
  }
  return { cd, cast, caster };
}

const BOTH: RigOpts = { item: true, teamCd: KEEN_FOCUS_R3 };

describe("kit-owned cooldowns shrink with the Chrono Amulet and Keen Focus", () => {
  it("the rig carries 24% (Chrono legendary 3★) × 9% (Keen Focus r3)", () => {
    const { caster } = rig("priest", { ...BOTH, sec: 1 });
    expect(caster.itemMods!.cooldownMult).toBeCloseTo(CHRONO, 10);
    expect(CHRONO * KEEN_FOCUS_R3).toBeCloseTo(0.6916, 10);
  });

  it("base ability timings (so the expectations below are real numbers)", () => {
    expect(abilityCooldownTicks("renew")).toBe(120);
    expect(abilityCooldownTicks("rejuvenation")).toBe(320);
    expect(abilityCooldownTicks("curse")).toBe(280);
    expect(abilityCooldownTicks("fear_aura")).toBe(140);
    expect(abilityCooldownTicks("divine_light")).toBe(200);
    expect(abilityCooldownTicks("sanctuary")).toBe(220);
    expect(abilityCastTimeTicks("curse")).toBe(30);
    expect(abilityCastTimeTicks("fear_aura")).toBe(24);
    expect(abilityCastTimeTicks("divine_light")).toBe(30);
    expect(abilityCastTimeTicks("resurrection")).toBe(20);
  });

  it("Priest — Renew: 120 → 91 (item) / 109 (talent) / 83 (both), like Flash Heal's 60 → 41", () => {
    expect(rig("priest").cd).toMatchObject({ renewCooldown: 120, abilityCooldown: 60 });
    expect(rig("priest", { item: true }).cd.renewCooldown).toBe(91); // round(120 × 0.76)
    expect(rig("priest", { teamCd: KEEN_FOCUS_R3 }).cd.renewCooldown).toBe(109); // round(120 × 0.91)
    const both = rig("priest", BOTH).cd;
    expect(both.renewCooldown).toBe(83); // round(120 × 0.6916) — was 120
    expect(both.abilityCooldown).toBe(41); // the engine-owned twin, same factor
  });

  it("Druid — Rejuvenation: 320 → 243 / 291 / 221, like Summon Wolves' 200 → 138", () => {
    expect(rig("summoner").cd).toMatchObject({ rejuvCooldown: 320, abilityCooldown: 200 });
    expect(rig("summoner", { item: true }).cd.rejuvCooldown).toBe(243);
    expect(rig("summoner", { teamCd: KEEN_FOCUS_R3 }).cd.rejuvCooldown).toBe(291);
    const both = rig("summoner", BOTH).cd;
    expect(both.rejuvCooldown).toBe(221); // round(320 × 0.6916) — was 320
    expect(both.abilityCooldown).toBe(138);
  });

  it("Necromancer — Curse 280 → 213 / 255 / 194 and Terrify 140 → 106 / 127 / 97", () => {
    const run = (o: RigOpts) => rig("necromancer", { ...o, enemyNear: true, sec: 40 }).cd;
    expect(run({})).toMatchObject({ curseCooldown: 280, abilityCooldown: 140 });
    expect(run({ item: true })).toMatchObject({ curseCooldown: 213, abilityCooldown: 106 });
    expect(run({ teamCd: KEEN_FOCUS_R3 })).toMatchObject({
      curseCooldown: 255,
      abilityCooldown: 127,
    });
    expect(run(BOTH)).toMatchObject({ curseCooldown: 194, abilityCooldown: 97 }); // were 280 / 140
  });

  it("Seraph — Divine Light 200 → 152 / 182 / 138 and Sanctuary 220 → 167 / 200 / 152", () => {
    expect(rig("seraph").cd).toMatchObject({ abilityCooldown: 200, sanctuaryCooldown: 220 });
    expect(rig("seraph", { item: true }).cd).toMatchObject({
      abilityCooldown: 152,
      sanctuaryCooldown: 167,
    });
    expect(rig("seraph", { teamCd: KEEN_FOCUS_R3 }).cd).toMatchObject({
      abilityCooldown: 182,
      sanctuaryCooldown: 200,
    });
    expect(rig("seraph", BOTH).cd).toMatchObject({
      abilityCooldown: 138, // were 200 / 220
      sanctuaryCooldown: 152,
    });
  });

  it("net effect: with CDR a Seraph and a Necromancer begin more casts in 60s", () => {
    const casts = (defId: string, o: RigOpts): number => {
      const { cast } = rig(defId, { ...o, enemyNear: true, sec: 60 });
      return cast.targeted.length + cast.untargeted.length;
    };
    for (const id of ["seraph", "necromancer", "priest"]) {
      expect(casts(id, {})).toBeGreaterThan(2);
      expect(casts(id, BOTH)).toBeGreaterThan(casts(id, {}));
    }
  });
});

describe("kit-owned wind-ups shrink with Swift Incantation", () => {
  const all = (xs: number[], v: number): void => {
    expect(xs.length).toBeGreaterThan(0);
    expect(new Set(xs)).toEqual(new Set([v]));
  };

  it("Necromancer — Curse 30 → 24 ticks, Terrify 24 → 19", () => {
    const base = rig("necromancer", { enemyNear: true, sec: 40 }).cast;
    all(base.targeted, 30);
    all(base.untargeted, 24);
    const swift = rig("necromancer", {
      enemyNear: true,
      sec: 40,
      teamCast: SWIFT_INCANTATION_R2,
    }).cast;
    all(swift.targeted, 24); // round(30 × 0.8)
    all(swift.untargeted, 19); // round(24 × 0.8)
  });

  it("Seraph — Divine Light 30 → 24 ticks, Resurrection 20 → 16", () => {
    const base = rig("seraph", { corpse: true }).cast;
    all(base.targeted, 20); // the once-per-battle rez
    expect(base.targeted).toHaveLength(1);
    all(base.untargeted, 30);
    const swift = rig("seraph", { corpse: true, teamCast: SWIFT_INCANTATION_R2 }).cast;
    all(swift.targeted, 16);
    expect(swift.targeted).toHaveLength(1);
    all(swift.untargeted, 24);
  });

  it("a wind-up never collapses below 1 tick (it stays a cast, not an instant)", () => {
    const necro = rig("necromancer", { enemyNear: true, sec: 40, teamCast: 0.001 }).cast;
    all(necro.targeted, 1);
    all(necro.untargeted, 1);
    const seraph = rig("seraph", { corpse: true, teamCast: 0.001 }).cast;
    all(seraph.targeted, 1);
    all(seraph.untargeted, 1);
  });

  it("cast-time reduction leaves the cooldowns alone, and vice versa", () => {
    const swift = rig("necromancer", {
      enemyNear: true,
      sec: 40,
      teamCast: SWIFT_INCANTATION_R2,
    });
    expect(swift.cd).toMatchObject({ curseCooldown: 280, abilityCooldown: 140 });
    const cdr = rig("necromancer", { ...BOTH, enemyNear: true, sec: 40 });
    all(cdr.cast.targeted, 30);
    all(cdr.cast.untargeted, 24);
  });
});
