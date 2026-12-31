// The promoted moves of the Trickster and the Holy Knight (their kits), and what they wear.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { applyEffect, hasEffect, isStealthed, makeEffect } from "@/engine/StatusEffectSystem";
import { CLONE, DEMON, DEMON_SEC, MOST_CLONES } from "@/engine/kits/trickster";
import { petsOf, timersOf } from "@/components/battle/party";
import { bodyOf } from "@/assets/bodies";
import { broughtBy, lookOf, mirrorQualities, RAISED_BODIES, stepOpen } from "@/data/promotions";
import { DECKABLE_UNIT_IDS, EXTRA_IDS, SUMMONED_UNIT_IDS } from "@/data/units";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, digest, makeDummy, place, raise } from "./helpers";

const { existsSync, readFileSync } = await import("node:fs" as string);

const run = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
const until = (s: SimState, yes: () => boolean, most = 900): boolean => {
  for (let n = 0; n < most && !yes(); n++) stepSimulation(s);
  return yes();
};
function scene(id: string, to: Quality | null, foes: readonly [number, number][]) {
  const s = battleState(1);
  const unit = place(s, id, "player", 240, 500);
  if (to) raise(unit, to);
  const them = foes.map(([x, y]) => {
    const foe: Unit = makeDummy(place(s, "skeleton", "enemy", x, y));
    foe.hp = foe.maxHp = 5000;
    return foe;
  });
  return { s, unit, them };
}

describe("Trickster", () => {
  it("Decoy: when it hides again its shadow stands there as a demon, foes go for that, and it is gone after three seconds", () => {
    const { s, unit, them } = scene("trickster", "epic", [[240, 440]]);
    unit.abilityCooldown = unit.shadowCooldown = 1e9;
    unit.attackSpeed = 4;
    const demon = () => s.units.find((u) => u.defId === DEMON);
    expect(until(s, () => !!demon())).toBe(true);
    expect(isStealthed(unit)).toBe(true);
    run(s, 3);
    expect(them[0].targetUid).toBe(demon()!.uid);
    const it = demon()!;
    run(s, secToTicks(3));
    expect(it.state).toBe("dead");
  });
  it("Decoy: the demon can be slain, but not once it is falling in on itself", () => {
    for (const [after, slain] of [[1, true], [2.55, false]] as const) {
      const { s, unit, them } = scene("trickster", "epic", [[240, 440]]);
      unit.abilityCooldown = unit.shadowCooldown = 1e9;
      unit.attackSpeed = 4;
      them[0].damage = 0;
      them[0].attackSpeed = 0.1;
      expect(until(s, () => s.units.some((u) => u.defId === DEMON))).toBe(true);
      const demon = s.units.find((u) => u.defId === DEMON)!;
      run(s, secToTicks(after));
      expect(demon.state).not.toBe("dead");
      // (One that has run its time out is taken off the board; nobody has slain it.)
      them[0].damage = 500;
      run(s, secToTicks(DEMON_SEC));
      expect([demon.state, !demon.eaten], `after ${after}s`).toEqual(["dead", slain]);
      expect(demon.hp).toBe(0);
    }
  });
  it("Shadow Clones: a strike out of hiding leaves one, three at the most", () => {
    const { s, unit } = scene("trickster", "legendary", [[240, 430]]);
    unit.attackSpeed = 2.4;
    unit.attackCooldown = 0;
    let most = 0;
    run(s, secToTicks(40), () => {
      unit.attackSpeed = 2.4;
      most = Math.max(most, s.units.filter((u) => u.defId === CLONE && u.state !== "dead").length);
    });
    expect(most).toBe(MOST_CLONES);
    const clone = s.units.find((u) => u.defId === CLONE)!;
    expect(clone.maxHp).toBeLessThan(unit.maxHp / 3);
    expect(clone.attackCount).toBeGreaterThan(0);
  });
  it("Shadow Clones: more than one of them comes as well when all foes are after somebody else", () => {
    const { s, unit, them } = scene("trickster", "legendary", [[240, 430]]);
    const tank = place(s, "knight", "player", 200, 400);
    let most = 0;
    run(s, secToTicks(30), () => {
      them[0].targetUid = tank.uid;
      unit.hp = unit.maxHp;
      most = Math.max(most, s.units.filter((u) => u.defId === CLONE && u.state !== "dead").length);
    });
    expect(most).toBeGreaterThan(1);
  });
});

describe("Holy Knight", () => {
  it("Cleansing: the Blessing takes fire, poison, slowness and fear off", () => {
    for (const to of ["rare", "epic"] as const) {
      const { s, unit } = scene("holy_knight", to, [[240, 430]]);
      const friend = place(s, "archer", "player", 220, 530);
      friend.hp = friend.maxHp = 900;
      const ill = () => {
        applyEffect(friend, makeEffect("burn", { source: "x", durationSec: 30, damagePerTick: 1, tickIntervalSec: 1 }));
        applyEffect(friend, makeEffect("slow", { source: "x", durationSec: 30, magnitude: 0.3 }));
      };
      ill();
      expect(until(s, () => friend.shieldHp > 0 || unit.shieldHp > 0)).toBe(true);
      run(s, 1);
      expect(hasEffect(friend, "burn")).toBe(to === "rare");
      expect(hasEffect(friend, "slow")).toBe(to === "rare");
    }
  });
  it("Holy Ground: friends on it heal, foes on it burn", () => {
    const { s, unit, them } = scene("holy_knight", "legendary", [[240, 430]]);
    unit.abilityCooldown = 1e9;
    const friend = place(s, "archer", "player", 220, 540);
    friend.moveSpeed = 0;
    friend.maxHp = 900;
    friend.hp = 100;
    expect(until(s, () => unit.raised!.patch?.kind === "holy_ground")).toBe(true);
    run(s, secToTicks(5));
    expect(friend.hp).toBeGreaterThanOrEqual(120);
    expect(hasEffect(them[0], "burn")).toBe(true);
    expect(until(s, () => !unit.raised!.patch, 100)).toBe(true);
  });
});

describe("both of them", () => {
  const WHO = ["trickster", "holy_knight"];
  it("run the same way twice, and get to the end of a fight", () => {
    for (const id of WHO) {
      const fight = () => {
        const s = battleState(11);
        raise(place(s, id, "player", 240, 520), "legendary");
        place(s, "warrior", "player", 200, 470);
        for (const [x, y] of [[180, 200], [240, 180], [300, 200]] as const) place(s, "orc", "enemy", x, y);
        run(s, secToTicks(40));
        return digest(s);
      };
      expect(fight(), id).toBe(fight());
    }
  });
  it("can go all the way up, each step in a look of its own, and a rival comes as one too", () => {
    for (const id of WHO) {
      expect([stepOpen(id, "epic"), stepOpen(id, "legendary")], id).toEqual([true, true]);
      expect([lookOf(id, "rare"), lookOf(id, "epic"), lookOf(id, "legendary")]).toEqual([id, `${id}_epic`, `${id}_legendary`]);
      expect(mirrorQualities(["knight"], [id], { knight: "legendary" })).toEqual({ [id]: "legendary" });
    }
  });
  it("have a timer in the box at the side for what takes time to come back", () => {
    expect(timersOf("trickster", "epic").map((t) => t.name)).toEqual(["Shadow Step", "Decoy"]);
    expect(timersOf("trickster", "legendary").map((t) => t.name)).toEqual(["Shadow Step", "Decoy"]);
    expect(timersOf("holy_knight", "epic").map((t) => t.name)).toEqual(["Blessing"]);
    expect(timersOf("holy_knight", "legendary").map((t) => t.name)).toEqual(["Blessing", "Holy Ground"]);
  });
  it("the demon and the clones are helpers, nobody's card, and in nobody's way", () => {
    for (const id of [DEMON, CLONE]) {
      expect(SUMMONED_UNIT_IDS.has(id), id).toBe(true);
      expect(EXTRA_IDS.has(id), id).toBe(true);
      expect(DECKABLE_UNIT_IDS).not.toContain(id);
    }
    expect(broughtBy("trickster", "epic")).toEqual([DEMON]);
    // (…and they have their place in its box at the side.)
    expect([petsOf("trickster", "rare"), petsOf("trickster", "epic"), petsOf("trickster", "legendary"), petsOf("holy_knight", "legendary")]).toEqual([null, "one", "some", null]);
    expect(RAISED_BODIES.has(DEMON)).toBe(true);
    const { s, unit } = scene("trickster", "legendary", [[240, 430]]);
    expect(until(s, () => s.units.some((u) => u.defId === CLONE))).toBe(true);
    expect(bodyOf(s.units.find((u) => u.defId === CLONE)!)).toBe(bodyOf(unit));
  });
  it("have the shadows and the light round them in every picture of all they do, but for their fall", () => {
    type Set8 = Record<string, { file: string; frames: number }>;
    type Row = { cell: number; moves?: { clips: Record<string, Set8> }; aura: { frames: number; play?: number[]; glow?: { at: number[] }; layers: { file: string; cell: number }[]; pins: Record<string, Record<string, string>> } };
    const manifest: Record<string, Row> = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    for (const body of WHO.flatMap((id) => [`${id}_epic`, `${id}_legendary`])) {
      const { aura, moves } = manifest[body];
      expect(Object.keys(aura.pins).sort(), body).toEqual(["attack", "attack2", "idle", "run", "walk", ...Object.keys(moves?.clips ?? {})].sort());
      for (const [clip, views] of Object.entries(aura.pins)) expect(Object.values(views).map((v) => v.length), `${body} ${clip}`).toEqual(Array(8).fill(48));
      expect(Math.max(...(aura.play ?? [0])), body).toBeLessThan(aura.frames);
      // (The user, 2026-12-31: no glowing outline round the Trickster, only the flames.)
      expect(!!aura.glow, body).toBe(body.startsWith("holy_knight"));
      if (aura.glow) expect(aura.glow.at.length, body).toBe(aura.play!.length);
      for (const { file, cell } of aura.layers) {
        expect(existsSync(`public/sprites/pixel/${file}`), file).toBe(true);
        const png = readFileSync(`public/sprites/pixel/${file}`);
        expect([png.readUInt32BE(16), png.readUInt32BE(20)], file).toEqual([cell * aura.frames, cell]);
      }
    }
  });
});
