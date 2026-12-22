// Slime Knight behavior (kits/slimeKnight.ts) — Divide & Reconvene:
//   1. On death it flings a shrinking squad of Slime Blobs (3 at stage 0), into open
//      field so a wall-hugging corpse can't clamp one straight onto the grave.
//   2. A blob that oozes back to the corpse reincarnates the knight at half HP,
//      one rebirth-stage higher, and dissolves the rest of the squad.
//   3. At the final stage (3) it's terminal — no blobs, stays dead.
//   4. Blobs ignore combat entirely (homeAnchor suppresses their targeting).
// Exercises the new seam: the spawnUnit `init` stamp, the homeAnchor movement +
// targeting suppression, and the onTick reincarnation.
import { describe, it, expect } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { MatchController } from "@/engine/MatchController";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import type { ItemCarry } from "@/entities/createUnit";
import { getUnitDef } from "@/data/units";
import { resolveLoadoutMods } from "@/data/items";
import { endlessBoonDefenseScale } from "@/data/endless";
import { battleState, place, makeDummy } from "./helpers";
import type { Unit } from "@/types";

/** Place a stationary one-shot killer next to a corpse-point. Melee, huge HP, so
 *  it kills the knight but can't chase the blobs that scatter 110px away. */
function killerAt(s: ReturnType<typeof battleState>, x: number, y: number): Unit {
  const k = place(s, "skeleton", "player", x, y);
  k.damage = 9999;
  k.hp = k.maxHp = 1_000_000;
  k.moveSpeed = 0;
  return k;
}

describe("Slime Knight — Divide (flings blobs on death)", () => {
  it("flings 3 blobs into open field — even against a wall, never onto the corpse", () => {
    const s = battleState(1);
    // Knight jammed against the TOP wall — the failure case: an offset straight up
    // would clamp the blob back down onto the grave and instantly reincarnate. The
    // fling must reflect off the wall into open field instead.
    const knight = place(s, "slime_knight", "enemy", 240, 40);
    knight.moveSpeed = 0;
    killerAt(s, 240, 96); // in melee reach, just below the knight

    for (let i = 0; i < 60; i++) {
      stepSimulation(s);
      if (knight.state === "dead") break;
    }

    expect(knight.state).toBe("dead");
    const blobs = s.units.filter((u) => u.defId === "slime_squire");
    expect(blobs.length).toBe(3); // was 4
    expect(blobs.every((b) => b.state !== "dead")).toBe(true);
    expect(blobs.every((b) => b.rebornStage === 1)).toBe(true);
    expect(blobs.every((b) => b.homeAnchor != null)).toBe(true);
    // Every blob spawned well clear of the grave (no auto-reform) and on the field.
    for (const b of blobs) {
      expect(Math.hypot(b.pos.x - 240, b.pos.y - 40)).toBeGreaterThan(60);
      expect(b.pos.x).toBeGreaterThanOrEqual(32);
      expect(b.pos.x).toBeLessThanOrEqual(448);
      expect(b.pos.y).toBeGreaterThanOrEqual(32);
      expect(b.pos.y).toBeLessThanOrEqual(688);
    }
  });
});

describe("Slime Knight — Reconvene (reincarnates from a returning blob)", () => {
  it("reincarnates at half HP, stage +1, when a blob reaches the corpse", () => {
    const s = battleState(2);
    const knight = place(s, "slime_knight", "enemy", 240, 300);
    knight.moveSpeed = 0;
    const killer = killerAt(s, 240, 348); // kills the knight from the south

    // Kill the knight...
    for (let i = 0; i < 60; i++) {
      stepSimulation(s);
      if (knight.state === "dead") break;
    }
    expect(knight.state).toBe("dead");
    // ...then defang the interceptor so this isolates "a blob reaching home
    // reincarnates it" from the (separately-tuned) interception race. It stays alive
    // so the player isn't wiped, but can't kill the blobs oozing back.
    killer.damage = 0;

    let reborn: Unit | undefined;
    for (let i = 0; i < 300; i++) {
      stepSimulation(s);
      reborn = s.units.find(
        (u) => u.defId === "slime_knight" && u.uid !== knight.uid
      );
      if (reborn) break;
    }

    expect(reborn).toBeDefined();
    expect(reborn!.rebornStage).toBe(1);
    // Half HP (rounded), and a real, living unit.
    expect(reborn!.hp).toBe(Math.round(reborn!.maxHp * 0.5));
    expect(reborn!.state).not.toBe("dead");
    // The squad dissolved into the rebirth — no living blobs remain.
    const liveBlobs = s.units.filter(
      (u) => u.defId === "slime_squire" && u.state !== "dead"
    );
    expect(liveBlobs.length).toBe(0);
  });
});

describe("Slime Knight — decay is terminal", () => {
  it("a stage-3 knight flings no blobs and stays dead", () => {
    const s = battleState(3);
    const knight = place(s, "slime_knight", "enemy", 240, 300);
    knight.rebornStage = 3; // reborn the maximum number of times (3 → 2 → 1 → 0)
    knight.moveSpeed = 0;
    killerAt(s, 240, 348);

    for (let i = 0; i < 120; i++) stepSimulation(s);

    expect(knight.state).toBe("dead");
    expect(s.units.some((u) => u.defId === "slime_squire")).toBe(false);
    // No reincarnation: the only slime_knight is the original, and it's dead.
    const knights = s.units.filter((u) => u.defId === "slime_knight");
    expect(knights.length).toBe(1);
    expect(knights[0].state).toBe("dead");
  });
});

describe("Slime Blob — ignores combat, races home", () => {
  it("never targets or attacks an adjacent enemy; oozes toward its anchor", () => {
    const s = battleState(4);
    const blob = place(s, "slime_squire", "enemy", 240, 300);
    blob.homeAnchor = { x: 240, y: 120 }; // 180px north — well outside reform range
    const foe = makeDummy(place(s, "skeleton", "player", 240, 348));

    for (let i = 0; i < 5; i++) stepSimulation(s);

    expect(blob.targetUid).toBeNull(); // aggro suppressed
    expect(foe.hp).toBe(foe.maxHp); // never attacked
    expect(blob.pos.y).toBeLessThan(300); // moved toward home (north)
    expect(blob.state).not.toBe("dead");
  });
});

describe("Slime Knight — Caustic Aura (acid beat on nearby enemies)", () => {
  it("ticks a fraction of its damage to enemies in radius; none beyond it", () => {
    const s = battleState(11);
    const knight = place(s, "slime_knight", "player", 240, 300);
    knight.moveSpeed = 0;
    // A NON-skeleton dummy (skeletons get the bone-melt beat instead), inside
    // the aura (dist 88 ≤ 90) but outside melee reach (range 48 + the two
    // bodies' radius slop ≈ 76) — any HP it loses is aura damage, in whole
    // per-beat multiples.
    const near = makeDummy(place(s, "dire_wolf", "enemy", 240, 388));
    // Well outside the aura (dist 180) — the control, must stay untouched.
    const far = makeDummy(place(s, "skeleton", "enemy", 240, 480));

    for (let i = 0; i < 45; i++) stepSimulation(s); // ≥ 2 one-second beats

    const perBeat = Math.max(1, Math.round(knight.damage * 0.3));
    const lost = near.maxHp - near.hp;
    expect(lost).toBeGreaterThanOrEqual(perBeat * 2);
    expect(lost % perBeat).toBe(0);
    expect(far.hp).toBe(far.maxHp);
  });

  it("melts a skeleton for 90% of its REMAINING hp per beat", () => {
    const s = battleState(16);
    const knight = place(s, "slime_knight", "player", 240, 300);
    knight.moveSpeed = 0;
    const bones = place(s, "skeleton", "enemy", 240, 388); // in aura, out of reach
    bones.moveSpeed = 0;
    bones.hp = bones.maxHp = 1000; // tanky, so exactly one beat is measurable

    let guard = 0;
    while (bones.hp === 1000 && guard < 45) {
      stepSimulation(s);
      guard++;
    }

    // One beat = round(1000 × 0.9) = 900 gone, 100 left.
    expect(bones.hp).toBe(100);
    expect(bones.state).not.toBe("dead");
  });

  it("goes silent while the knight is stunned", () => {
    const s = battleState(12);
    const knight = place(s, "slime_knight", "player", 240, 300);
    knight.moveSpeed = 0;
    applyEffect(knight, makeEffect("stun", { durationSec: 5, source: knight.uid }));
    const near = makeDummy(place(s, "skeleton", "enemy", 240, 388));

    for (let i = 0; i < 45; i++) stepSimulation(s);

    expect(near.hp).toBe(near.maxHp);
  });
});

describe("Slime Knight — Absorb Bones (slurps enemy skeletons dying in the aura)", () => {
  it("heals 20 when its own acid melts a skeleton", () => {
    const s = battleState(13);
    const knight = place(s, "slime_knight", "player", 240, 300);
    knight.moveSpeed = 0;
    knight.hp = knight.maxHp - 50;
    const skel = place(s, "skeleton", "enemy", 240, 360); // inside the aura
    skel.moveSpeed = 0;
    skel.hp = 1; // the first acid beat kills it

    let guard = 0;
    while (skel.state !== "dead" && guard < 60) {
      stepSimulation(s);
      guard++;
    }

    expect(skel.state).toBe("dead");
    expect(knight.hp).toBe(knight.maxHp - 50 + 20);
  });

  it("absorbs a skeleton an ALLY killed inside the aura (any killer counts)", () => {
    const s = battleState(14);
    const knight = place(s, "slime_knight", "player", 240, 300);
    knight.moveSpeed = 0;
    knight.hp = knight.maxHp - 50;
    // Tanky enough that the aura can't kill it before the archer's shot lands.
    const skel = place(s, "skeleton", "enemy", 240, 360);
    skel.moveSpeed = 0;
    skel.hp = skel.maxHp = 1000;
    const archer = place(s, "archer", "player", 240, 470); // in bow range of skel
    archer.moveSpeed = 0;
    archer.damage = 999; // one-shot

    let guard = 0;
    while (skel.state !== "dead" && guard < 120) {
      stepSimulation(s);
      guard++;
    }

    expect(skel.state).toBe("dead");
    expect(knight.hp).toBe(knight.maxHp - 50 + 20);
  });

  it("does NOT absorb non-skeleton undead (a ghoul melts unslurped)", () => {
    const s = battleState(15);
    const knight = place(s, "slime_knight", "player", 240, 300);
    knight.moveSpeed = 0;
    knight.hp = knight.maxHp - 50;
    const ghoul = place(s, "ghoul", "enemy", 240, 360);
    ghoul.moveSpeed = 0;
    ghoul.hp = 1;

    let guard = 0;
    while (ghoul.state !== "dead" && guard < 60) {
      stepSimulation(s);
      guard++;
    }

    expect(ghoul.state).toBe("dead");
    expect(knight.hp).toBe(knight.maxHp - 50); // no heal
  });
});

describe("creature tags (UnitDef.tags) — the undead roster", () => {
  it("skeletons carry both tags; the rest of the roster is undead only", () => {
    expect(getUnitDef("skeleton").tags).toEqual(["undead", "skeleton"]);
    expect(getUnitDef("skeleton_archer").tags).toEqual(["undead", "skeleton"]);
    for (const id of ["zombie_shambler", "ghoul", "bonecaller", "abomination", "lich"]) {
      expect(getUnitDef(id).tags).toContain("undead");
      expect(getUnitDef(id).tags).not.toContain("skeleton");
    }
  });
});

describe("Slime Knight — split survives a ranged killing blow (regression)", () => {
  it("still flings blobs and doesn't insta-end the match when a projectile lands the kill", () => {
    const s = battleState(7);
    // The knight is the ONLY enemy unit, finished off from range: its onDeath runs
    // during projectile resolution — AFTER the main summon flush — so the blobs must
    // be flushed again before the win/loss check, or the enemy is declared out first
    // and the match ends before the knight ever splits.
    const knight = place(s, "slime_knight", "enemy", 240, 300);
    knight.hp = knight.maxHp = 10; // one big arrow punches through the Guard shield
    knight.moveSpeed = 0;
    const archer = place(s, "archer", "player", 240, 430); // in range, stationary
    archer.damage = 200;
    archer.hp = archer.maxHp = 100000;

    for (let i = 0; i < 120; i++) {
      stepSimulation(s);
      if (knight.state === "dead") break;
    }

    expect(knight.state).toBe("dead");
    // Blobs came out the SAME tick the projectile killed it...
    expect(s.units.filter((u) => u.defId === "slime_squire").length).toBe(3);
    // ...and the match did NOT end — the enemy still has the blobs on the board.
    expect(s.phase).toBe("battle");
  });
});

// Regression: the reformed knight used to be queued as an ordinary summon. So
// (a) the team summon ceiling could silently eat the rebirth — the blobs are
// consumed before the flush, leaving nothing to retry — and (b) an un-geared
// reformed knight collected the commander's summon stat bonus. The reform spawn
// is now marked `rebirth`: exempt from the cap and from the summon bonus.
describe("Slime Knight — a rebirth is not a summon (cap + summon bonus)", () => {
  const def = getUnitDef("slime_knight");

  /** Hand-built: a knight is killed by an executioner, its blobs ooze home, and
   *  we return the reincarnated unit (or undefined if it never reforms). */
  function rebirth(opts: { summonStatPct?: number; items?: ItemCarry; bystanders?: number }) {
    const s = battleState(3);
    s.teamMods.player.summonStatPct = opts.summonStatPct ?? 0;
    const first = place(s, "slime_knight", "player", 240, 500, 1, opts.items);
    const killer = place(s, "ghoul", "enemy", 240, 470);
    killer.hp = killer.maxHp = 100000;
    killer.damage = 99999;
    killer.moveSpeed = 0;
    // Far-off living allies that fill the board up to the summon ceiling.
    for (let i = 0; i < (opts.bystanders ?? 0); i++) {
      makeDummy(place(s, "skeleton", "player", 60 + i * 70, 800));
    }
    let reborn: Unit | undefined;
    let blobs: Unit[] = [];
    for (let i = 0; i < 600 && !reborn; i++) {
      if (first.state === "dead") killer.damage = 0;
      first.shieldHp = 0;
      stepSimulation(s);
      if (blobs.length === 0) blobs = s.units.filter((u) => u.defId === "slime_squire");
      reborn = s.units.find(
        (u) => u.defId === "slime_knight" && u !== first && u.state !== "dead"
      );
    }
    return { s, first, reborn, blobs };
  }

  it("reforms even when the board is at the summon cap", () => {
    // Arena caps: 2 active + 3 summon headroom = 5 living non-clone bodies.
    const { s, first, reborn, blobs } = rebirth({ bystanders: 5 });
    expect(s.activeCaps.player).toBe(2);
    expect(first.state).toBe("dead");
    // The blobs ARE still capped summons (clone ceiling 2 + 5 = 7 → only 2 fit).
    expect(blobs).toHaveLength(2);
    // …but the knight itself comes back regardless (it used to be dropped here).
    expect(reborn).toBeDefined();
    expect(reborn!.rebornStage).toBe(1);
    expect(reborn!.hp).toBe(Math.round(def.hp * 0.5));
    const living = s.units.filter((u) => u.team === "player" && u.state !== "dead");
    expect(living).toHaveLength(6); // 5 bystanders + the reformed knight (cap is 5)
  });

  it("Empowered Bindings (+20% summon stats) does not inflate a bare reformed knight", () => {
    const { first, reborn, blobs } = rebirth({ summonStatPct: 0.2 });
    expect(first.maxHp).toBe(def.hp); // the deployed knight got no bonus
    expect(reborn).toBeDefined();
    expect(reborn!.maxHp).toBe(def.hp); // was round(def.hp × 1.2)
    expect(reborn!.damage).toBe(def.damage); // was round(def.damage × 1.2)
    expect(reborn!.baseDamage).toBe(def.damage);
    expect(reborn!.hp).toBe(Math.round(def.hp * 0.5)); // half of the REAL max
    // Control: its blobs are genuine summons and still get the bonus.
    const blobDef = getUnitDef("slime_squire");
    expect(blobs).toHaveLength(3);
    for (const b of blobs) expect(b.maxHp).toBe(Math.round(blobDef.hp * 1.2));
  });

  it("a geared knight reforms with its own stats too (unchanged)", () => {
    const mods = resolveLoadoutMods({ trinket: "chrono_amulet:rare:1" })!;
    const { first, reborn } = rebirth({
      summonStatPct: 0.2,
      items: { mods, owner: "slime_knight" },
    });
    expect(reborn).toBeDefined();
    expect(reborn!.itemMods).toBeDefined();
    expect(reborn!.maxHp).toBe(first.maxHp);
    expect(reborn!.damage).toBe(first.damage);
  });
});

// Endless drives a real run: MatchController + EndlessController, the horde kept
// topped up so a wave can't end while the blobs are still oozing home.
const ENDLESS_DECK = ["slime_knight", "ogre", "knight", "archer"];
type EndlessInternals = {
  warbandUids: Set<string>;
  summons: { defId: string; count: number }[];
  phoenixHpPct: number;
  momentumActive: boolean;
  momentumStacks: number;
  shieldPerWaveBase: number;
};
const internals = (mc: MatchController): EndlessInternals =>
  (mc as unknown as { endless: EndlessInternals }).endless;
const playersOf = (mc: MatchController): Unit[] =>
  mc.state.units.filter((u) => u.team === "player");
const liveKnights = (mc: MatchController): Unit[] =>
  playersOf(mc).filter((u) => u.defId === "slime_knight" && u.state !== "dead");

function startEndless(seed: number, pets?: { defId: string; count: number }[]): MatchController {
  const mc = new MatchController(seed, ENDLESS_DECK, [], { mode: "endless" });
  // Pre-ordered wave-1 pets = what Kennel Master / War Machine push into `summons`.
  if (pets) internals(mc).summons = pets;
  let guard = 0;
  while (mc.state.tick < 2 && guard++ < 4000) mc.tick();
  expect(mc.phase).toBe("battle");
  return mc;
}
function keepHordeAlive(mc: MatchController): void {
  for (const u of mc.state.units) {
    if (u.team === "enemy" && u.state !== "dead") u.hp = u.maxHp;
  }
}
/** Let the horde kill `victim` (everyone else topped up), then shepherd its
 *  blobs home for up to 20s. Returns the reformed knight, if one appears. */
function killAndReform(mc: MatchController, victim: Unit): Unit | undefined {
  const before = new Set(mc.state.units.map((u) => u.uid));
  let guard = 0;
  while (victim.state !== "dead" && guard++ < 6000) {
    for (const u of playersOf(mc)) {
      if (u === victim) {
        u.hp = 1;
        u.shieldHp = 0;
      } else if (u.state !== "dead") u.hp = u.maxHp;
    }
    keepHordeAlive(mc);
    mc.tick();
  }
  expect(victim.state).toBe("dead");
  let reborn: Unit | undefined;
  for (let i = 0; i < 400 && !reborn; i++) {
    for (const u of playersOf(mc)) if (u.state !== "dead") u.hp = u.maxHp;
    keepHordeAlive(mc);
    mc.tick();
    expect(mc.endlessStatus()!.intermission).toBeNull();
    reborn = playersOf(mc).find(
      (u) => u.defId === "slime_knight" && u.state !== "dead" && !before.has(u.uid)
    );
  }
  return reborn;
}
/** Disarm the horde and let the warband finish the wave. Returns per-uid HP
 *  immediately before and after the tick that enters the intermission. */
function clearWave(mc: MatchController): { pre: Map<string, number>; post: Map<string, number> } {
  let pre = new Map<string, number>();
  let guard = 0;
  while (!mc.endlessStatus()!.intermission && guard++ < 20000) {
    for (const u of mc.state.units) {
      if (u.team === "enemy" && u.state !== "dead") {
        u.damage = 0;
        u.hp = 1;
        u.shieldHp = 0;
      }
    }
    pre = new Map(playersOf(mc).map((u) => [u.uid, u.hp]));
    mc.tick();
  }
  expect(mc.endlessStatus()!.intermission).not.toBeNull();
  return { pre, post: new Map(playersOf(mc).map((u) => [u.uid, u.hp])) };
}

describe("Slime Knight — Endless: the rebirth beats a full board", () => {
  it("2 wolves + 2 turrets (both pet boons complete): the knight still comes back", () => {
    const mc = startEndless(21, [
      { defId: "wolf", count: 2 },
      { defId: "turret", count: 2 },
    ]);
    const knight = playersOf(mc).find((u) => u.defId === "slime_knight")!;
    const reborn = killAndReform(mc, knight);
    const others = playersOf(mc).filter(
      (u) => u.state !== "dead" && u.defId !== "slime_squire" && u !== reborn
    );
    // 3 heroes + 4 pets = 7 living = the non-clone ceiling (cap 4 + 3).
    expect(mc.state.activeCaps.player).toBe(4);
    expect(others).toHaveLength(7);
    expect(reborn).toBeDefined(); // it used to be silently, permanently dead
    expect(reborn!.rebornStage).toBe(1);
    expect(liveKnights(mc)).toHaveLength(1);
  });
});

// Regression: Endless tracks the warband by a uid set captured on the first
// step. A reformed knight is a NEW unit, so it used to fall out of the warband
// (no intermission heal, no wave-start boons) while its corpse kept reading as
// a fallen ally — Second Chance forced into every offer, a revive raised a
// second knight, and Momentum could never stack again. warbandUnits() now hands
// the corpse's slot to the reformed knight (adoptReborn).
describe("Slime Knight — Endless adopts the reformed knight into the warband", () => {
  it("gets the intermission heal; Second Chance is not offered; no second knight", () => {
    const mc = startEndless(21);
    const original = playersOf(mc).find((u) => u.defId === "slime_knight")!;
    const ogre = playersOf(mc).find((u) => u.defId === "ogre")!;
    expect(internals(mc).warbandUids.has(original.uid)).toBe(true);

    const reborn = killAndReform(mc, original)!;
    expect(reborn).toBeDefined();
    expect(reborn.uid).not.toBe(original.uid);
    expect(reborn.rebornStage).toBe(1);

    // Both hurt going into the intermission: the ogre and the reformed knight.
    ogre.hp = Math.round(ogre.maxHp * 0.5);
    reborn.hp = Math.round(reborn.maxHp * 0.5);
    const { pre, post } = clearWave(mc);

    // The warband slot moved from the corpse to the reformed knight.
    expect(internals(mc).warbandUids.has(reborn.uid)).toBe(true);
    expect(internals(mc).warbandUids.has(original.uid)).toBe(false);
    expect(internals(mc).warbandUids.size).toBe(4);

    // Both got the 30%-of-missing recovery.
    for (const u of [ogre, reborn]) {
      const before = pre.get(u.uid)!;
      expect(before).toBeLessThan(u.maxHp);
      expect(post.get(u.uid)).toBe(before + Math.round((u.maxHp - before) * 0.3));
    }

    // Nobody is actually dead: three real choices, no forced Second Chance.
    const offers = mc.endlessStatus()!.intermission!.offers.map((o) => o.id);
    expect(liveKnights(mc)).toHaveLength(1);
    expect(offers).toHaveLength(3);
    expect(offers).not.toContain("second_chance");

    expect(mc.pickBoon(0)).toBe(true);
    expect(liveKnights(mc).map((u) => u.uid)).toEqual([reborn.uid]);
    expect(original.state).toBe("dead"); // the stale corpse stays a corpse
  });

  it("gets the wave-start boons (Bulwark shield, Last Breath charge)", () => {
    const mc = startEndless(21);
    const original = playersOf(mc).find((u) => u.defId === "slime_knight")!;
    const reborn = killAndReform(mc, original)!;
    clearWave(mc);
    internals(mc).shieldPerWaveBase = 5000; // = owning a (huge) Bulwark
    mc.state.teamMods.player.lastBreath = true; // = owning Last Breath
    reborn.shieldHp = 0;
    expect(reborn.cheatDeathReady).toBe(false);

    expect(mc.skipBoon()).toBe(true); // opens wave 2 → wave-start boons
    const shield = Math.round(5000 * endlessBoonDefenseScale(2));
    expect(shield).toBeGreaterThan(0);
    expect(reborn.shieldHp).toBe(shield);
    expect(reborn.cheatDeathReady).toBe(true);
    const ogre = playersOf(mc).find((u) => u.defId === "ogre")!;
    expect(ogre.shieldHp).toBe(shield); // same as any other warband unit
  });

  it("Phoenix Pact cannot raise a second knight from the stale corpse: 1 → 1 → 1", () => {
    const mc = startEndless(21);
    internals(mc).phoenixHpPct = 0.5; // = owning Phoenix Pact
    let knight = playersOf(mc).find((u) => u.defId === "slime_knight")!;

    const counts: number[] = [liveKnights(mc).length];
    for (let wave = 0; wave < 2; wave++) {
      knight = killAndReform(mc, knight)!;
      expect(knight).toBeDefined();
      clearWave(mc); // Phoenix runs as the wave closes
      counts.push(liveKnights(mc).length);
      expect(mc.endlessStatus()!.intermission!.offers.map((o) => o.id)).not.toContain(
        "second_chance"
      );
      expect(mc.skipBoon()).toBe(true);
    }
    expect(counts).toEqual([1, 1, 1]); // was [1, 2, 3]
    expect(knight.rebornStage).toBe(2);
    // The one live knight is the tracked one; every earlier body is a plain corpse.
    expect(liveKnights(mc).map((u) => u.uid)).toEqual([knight.uid]);
    expect(internals(mc).warbandUids.has(knight.uid)).toBe(true);
    expect(internals(mc).warbandUids.size).toBe(4);
  });

  it("Momentum can stack again once the knight has reformed", () => {
    const mc = startEndless(21);
    const original = playersOf(mc).find((u) => u.defId === "slime_knight")!;
    const ec = internals(mc);
    ec.momentumActive = true; // = owning Momentum
    killAndReform(mc, original);
    clearWave(mc);
    const afterDeathWave = ec.momentumStacks;
    // The knight DIED this wave — reforming does not make the wave clean.
    expect(afterDeathWave).toBe(0);
    expect(mc.skipBoon()).toBe(true);

    // A wave in which nobody dies at all.
    for (const u of playersOf(mc)) if (u.state !== "dead") u.hp = u.maxHp;
    clearWave(mc);
    expect(liveKnights(mc)).toHaveLength(1);
    expect(ec.momentumStacks).toBe(afterDeathWave + 1); // used to stay 0 forever
  });

  // The wave can end while the blobs are still oozing home (the knight died
  // within a few seconds of the last enemy). The corpse is then mid-reform, not
  // fallen: a revive must leave it alone or the blobs build a SECOND knight.
  it("wave ends with the blobs still out: Phoenix Pact waits, one knight returns", () => {
    const mc = startEndless(21);
    const ec = internals(mc);
    ec.phoenixHpPct = 0.5; // = owning Phoenix Pact
    ec.momentumActive = true; // = owning Momentum
    const original = playersOf(mc).find((u) => u.defId === "slime_knight")!;

    // Kill the knight, then hold its blobs where they landed until the wave ends.
    let guard = 0;
    while (original.state !== "dead" && guard++ < 6000) {
      for (const u of playersOf(mc)) {
        if (u === original) {
          u.hp = 1;
          u.shieldHp = 0;
        } else if (u.state !== "dead") u.hp = u.maxHp;
      }
      keepHordeAlive(mc);
      mc.tick();
    }
    expect(original.state).toBe("dead");
    const blobs = playersOf(mc).filter((u) => u.defId === "slime_squire");
    expect(blobs.length).toBeGreaterThan(0);
    const held = new Map(blobs.map((b) => [b.uid, { x: b.pos.x, y: b.pos.y }]));
    guard = 0;
    while (!mc.endlessStatus()!.intermission && guard++ < 20000) {
      for (const u of mc.state.units) {
        if (u.team === "enemy" && u.state !== "dead") {
          u.damage = 0;
          u.hp = 1;
          u.shieldHp = 0;
        }
        const pin = held.get(u.uid);
        if (pin) {
          u.pos.x = pin.x;
          u.pos.y = pin.y;
          u.hp = u.maxHp;
        }
      }
      mc.tick();
    }
    expect(mc.endlessStatus()!.intermission).not.toBeNull();

    // Mid-reform, not fallen: no revive, no Second Chance, and it WAS a death.
    expect(original.state).toBe("dead");
    expect(liveKnights(mc)).toHaveLength(0);
    expect(blobs.some((b) => b.state !== "dead")).toBe(true);
    expect(mc.endlessStatus()!.intermission!.offers.map((o) => o.id)).not.toContain(
      "second_chance"
    );
    expect(ec.momentumStacks).toBe(0);

    // Next wave: the blobs get home and exactly one knight stands.
    expect(mc.skipBoon()).toBe(true);
    for (let i = 0; i < 400 && liveKnights(mc).length === 0; i++) {
      for (const u of playersOf(mc)) if (u.state !== "dead") u.hp = u.maxHp;
      keepHordeAlive(mc);
      mc.tick();
    }
    expect(liveKnights(mc)).toHaveLength(1);
    const reborn = liveKnights(mc)[0];
    expect(reborn.uid).not.toBe(original.uid);
    expect(original.state).toBe("dead");

    // Nobody dies in this wave: the late reform is not charged as a second
    // death, so Momentum stacks.
    for (const u of playersOf(mc)) if (u.state !== "dead") u.hp = u.maxHp;
    clearWave(mc);
    expect(liveKnights(mc)).toHaveLength(1);
    expect(ec.warbandUids.has(reborn.uid)).toBe(true);
    expect(ec.warbandUids.size).toBe(4);
    expect(ec.momentumStacks).toBe(1);
  });

  // A unit that is down for good is still fallen: revives and the Second
  // Chance offer work exactly as before for everything that does not reform.
  it("a plainly dead ally is still revived by Phoenix Pact", () => {
    const mc = startEndless(21);
    internals(mc).phoenixHpPct = 0.5;
    const ogre = playersOf(mc).find((u) => u.defId === "ogre")!;
    let guard = 0;
    while (ogre.state !== "dead" && guard++ < 6000) {
      for (const u of playersOf(mc)) {
        if (u === ogre) {
          u.hp = 1;
          u.shieldHp = 0;
        } else if (u.state !== "dead") u.hp = u.maxHp;
      }
      keepHordeAlive(mc);
      mc.tick();
    }
    expect(ogre.state).toBe("dead");
    clearWave(mc);
    expect(ogre.state).not.toBe("dead");
    expect(ogre.hp).toBeGreaterThan(0);
  });
});
