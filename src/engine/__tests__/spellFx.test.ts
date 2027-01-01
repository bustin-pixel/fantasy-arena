// SpellFx — the presentation-only spell effects (heals, casts, impacts, slams,
// shield bubbles, stun stars). What flies has its own: shotFx.test.
//
// The memo specs drive it with hand-built snapshots and explicit wall-clock
// times, like motionFx.test. The draw passes run against a recording fake
// context (node has no canvas). One spec runs the real sim to check the
// engine tags the effects SpellFx reads.

import { beforeEach, describe, expect, it } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import {
  drawSpellGround,
  drawSpellOverlay,
  drawUnitBack,
  drawUnitFront,
  observeSpells,
  resetSpells,
  castPhase,
  unitSpell,
} from "@/engine/SpellFx";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { createUnit } from "@/entities/createUnit";
import type { BattleSnapshot, FloatingText, Unit, Vfx } from "@/types";
import { battleState, makeDummy, place, raise } from "./helpers";

function snap(
  tick: number,
  units: Unit[],
  extra: Partial<Pick<BattleSnapshot, "vfx" | "floatingTexts">> = {}
): BattleSnapshot {
  return {
    tick,
    phase: "battle",
    units,
    projectiles: [],
    floatingTexts: extra.floatingTexts ?? [],
    vfx: extra.vfx ?? [],
    traps: [],
    clockTicks: 0,
    waveBanner: null,
  };
}

/** A canvas stand-in that records every method called on it. */
function fakeCtx() {
  const calls: string[] = [];
  const grad = { addColorStop() {} };
  const props: Record<string, unknown> = {};
  const ctx = new Proxy(props, {
    get(t, k: string) {
      if (k in t) return t[k];
      if (k === "createRadialGradient" || k === "createLinearGradient") return () => grad;
      return () => {
        calls.push(k);
      };
    },
    set(t, k: string, v) {
      t[k] = v;
      return true;
    },
  });
  return { ctx: ctx as unknown as CanvasRenderingContext2D, calls };
}

function healVfx(id: string, on: Unit, from: Unit | null, look: "heal" | "heal_hot"): Vfx {
  return {
    id,
    kind: "shield_pop",
    pos: { x: on.pos.x, y: on.pos.y - 4 },
    life: 10,
    maxLife: 10,
    color: "#fde68a",
    look,
    uid: on.uid,
    ...(from ? { fromUid: from.uid } : {}),
  };
}

function healText(id: string, on: Unit, tick: boolean): FloatingText {
  return {
    id,
    pos: { x: on.pos.x, y: on.pos.y - on.radius },
    value: "+5",
    kind: "heal",
    life: 18,
    maxLife: 18,
    uid: on.uid,
    ...(tick ? { tick: true } : {}),
  };
}

const T = 100; // wall clock, seconds

describe("SpellFx", () => {
  beforeEach(() => resetSpells());

  it("a cast heal waits for its ribbon to arrive, then glows on the target", () => {
    const cleric = createUnit("healer", "player", { x: 120, y: 500 });
    const knight = createUnit("knight", "player", { x: 260, y: 460 });
    observeSpells(snap(1, [cleric, knight]), T);
    observeSpells(snap(2, [cleric, knight], { vfx: [healVfx("v1", knight, cleric, "heal")] }), T + 0.05);

    // Still in flight: the target is untouched.
    expect(unitSpell(knight, T + 0.1).tints).toHaveLength(0);
    // Landed: a warm wash over the sprite, strongest first.
    const landed = unitSpell(knight, T + 0.25).tints;
    expect(landed).toHaveLength(1);
    expect(landed[0].a).toBeGreaterThan(0.3);
    // The healer gets nothing.
    expect(unitSpell(cleric, T + 0.25).tints).toHaveLength(0);
    // Faded out well before the effect expires.
    expect(unitSpell(knight, T + 1).tints).toHaveLength(0);
  });

  it("a heal-over-time tick glows green; an untagged heal (lifesteal) does not", () => {
    const knight = createUnit("knight", "player", { x: 200, y: 400 });
    const orc = createUnit("orc", "enemy", { x: 200, y: 360 });
    observeSpells(snap(1, [knight, orc]), T);
    observeSpells(
      snap(2, [knight, orc], { floatingTexts: [healText("f1", knight, true), healText("f2", orc, false)] }),
      T + 0.05
    );
    const hot = unitSpell(knight, T + 0.1).tints;
    expect(hot).toEqual([{ color: "#86efac", a: expect.any(Number) }]);
    expect(unitSpell(orc, T + 0.1).tints).toHaveLength(0);
  });

  it("whatever is already on the field when it starts does not replay", () => {
    const knight = createUnit("knight", "player", { x: 200, y: 400 });
    observeSpells(snap(5, [knight], { vfx: [healVfx("v1", knight, null, "heal")] }), T);
    expect(unitSpell(knight, T + 0.05).tints).toHaveLength(0);
  });

  it("a caster floats while charging, then flashes on release", () => {
    const mage = createUnit("mage", "player", { x: 200, y: 500 });
    mage.castTicksMax = 20;
    mage.castTicks = 10;
    observeSpells(snap(1, [mage]), T);
    mage.castTicks = 5;
    observeSpells(snap(2, [mage]), T + 0.5);
    const charging = unitSpell(mage, T + 0.5);
    expect(charging.lift).toBeGreaterThan(3);
    expect(charging.tints[0].a).toBeCloseTo(0.12 * 0.75, 5);

    mage.castTicks = 0;
    mage.castTicksMax = 0;
    observeSpells(snap(3, [mage]), T + 0.55);
    const release = unitSpell(mage, T + 0.56);
    expect(release.tints[0].a).toBeGreaterThan(0.5);
    expect(release.lift).toBeGreaterThan(0); // dropping back down
    expect(unitSpell(mage, T + 0.9).tints).toHaveLength(0);
  });

  it("a cast broken by a stun fizzles: no release flash", () => {
    const mage = createUnit("mage", "player", { x: 200, y: 500 });
    mage.castTicksMax = 20;
    mage.castTicks = 10;
    observeSpells(snap(1, [mage]), T);
    mage.castTicks = 0;
    mage.castTicksMax = 0;
    applyEffect(mage, makeEffect("stun", { source: "x", durationSec: 1 }));
    observeSpells(snap(2, [mage]), T + 0.05);
    const s = unitSpell(mage, T + 0.06);
    expect(s.tints).toHaveLength(0);
    expect(s.lift).toBe(0);
  });

  it("a ground slam bounces the unit it lands on, and only that one", () => {
    const ogre = createUnit("ogre", "enemy", { x: 200, y: 360 });
    const knight = createUnit("knight", "player", { x: 200, y: 400 });
    observeSpells(snap(1, [ogre, knight]), T);
    const slam: Vfx = {
      id: "v9",
      kind: "slam",
      pos: { ...knight.pos },
      life: 8,
      maxLife: 8,
      color: "#c2410c",
      look: "ground_slam",
      uid: knight.uid,
      fromUid: ogre.uid,
    };
    observeSpells(snap(2, [ogre, knight], { vfx: [slam] }), T + 0.05);
    expect(unitSpell(knight, T + 0.05 + 0.16).lift).toBeCloseTo(9, 0);
    expect(unitSpell(ogre, T + 0.05 + 0.16).lift).toBe(0);
    expect(unitSpell(knight, T + 0.6).lift).toBe(0);
  });

  it("an absorb shield shows as a bubble that ripples when struck", () => {
    const knight = createUnit("knight", "player", { x: 200, y: 400 });
    const orc = createUnit("orc", "enemy", { x: 200, y: 360 });
    observeSpells(snap(1, [knight, orc]), T);
    const bare = fakeCtx();
    drawUnitFront(bare.ctx, knight, T);
    expect(bare.calls).not.toContain("arc");

    knight.shieldHp = knight.shieldHpMax = 45; // Taunting Roar
    observeSpells(snap(2, [knight, orc]), T + 0.05);
    knight.shieldHp = 30;
    knight.hitFlash = 4;
    knight.attackedByUid = orc.uid;
    observeSpells(snap(3, [knight, orc]), T + 0.1);
    const struck = fakeCtx();
    drawUnitFront(struck.ctx, knight, T + 0.15);
    // Sphere + rim, highlight arcs, and the ripple on the struck side.
    expect(struck.calls.filter((c) => c === "arc").length).toBeGreaterThanOrEqual(5);
  });

  it("a shield that is struck off shatters; one that runs out fades", () => {
    const broken = createUnit("knight", "player", { x: 150, y: 400 });
    const expired = createUnit("knight", "player", { x: 300, y: 400 });
    const orc = createUnit("orc", "enemy", { x: 150, y: 360 });
    broken.shieldHp = broken.shieldHpMax = 45;
    applyEffect(expired, makeEffect("shield", { source: expired.uid, durationSec: 4, charges: 1 }));
    observeSpells(snap(1, [broken, expired, orc]), T);

    broken.shieldHp = broken.shieldHpMax = 0;
    broken.hitFlash = 4;
    broken.attackedByUid = orc.uid;
    expired.effects = [];
    observeSpells(snap(2, [broken, expired, orc]), T + 0.05);

    // The struck bubble bursts into shards (overlay pass); the other doesn't.
    const { ctx, calls } = fakeCtx();
    drawSpellOverlay(ctx, T + 0.1);
    expect(calls.filter((c) => c === "closePath").length).toBeGreaterThanOrEqual(13);
    // The expired one fades in place on its own body (front layer).
    const f = fakeCtx();
    drawUnitFront(f.ctx, expired, T + 0.1);
    expect(f.calls).toContain("arc");
    const b = fakeCtx();
    drawUnitFront(b.ctx, broken, T + 0.1);
    expect(b.calls).not.toContain("arc");
  });

  it("stun stars circle the head, split in front of and behind the body", () => {
    const knight = createUnit("knight", "player", { x: 200, y: 400 });
    observeSpells(snap(1, [knight]), T);
    applyEffect(knight, makeEffect("stun", { source: "x", durationSec: 1.5 }));
    observeSpells(snap(2, [knight]), T + 0.05);
    const back = fakeCtx();
    const front = fakeCtx();
    drawUnitBack(back.ctx, knight, T + 0.5);
    drawUnitFront(front.ctx, knight, T + 0.5);
    const stars = (c: string[]) => c.filter((k) => k === "closePath").length;
    expect(stars(back.calls) + stars(front.calls)).toBe(3);

    // The fight is over, and nothing ticks any more: they go out all the same.
    const won = { ...snap(2, [knight]), phase: "victory" as const };
    observeSpells(won, T + 0.6);
    observeSpells(won, T + 1.5);
    const after = fakeCtx();
    drawUnitBack(after.ctx, knight, T + 1.5);
    drawUnitFront(after.ctx, knight, T + 1.5);
    expect(stars(after.calls)).toBe(0);
  });

  it("a caster's pictures go with the spell: up to the moment before it lets go, wait, and on", () => {
    const mage = createUnit("fire_mage", "player", { x: 200, y: 400 });
    expect(castPhase(mage, T)).toBeNull();
    mage.castTicksMax = 20;
    mage.castTicks = 20;
    observeSpells(snap(1, [mage]), T);
    expect(castPhase(mage, T)).toBeCloseTo(0.5, 5);
    mage.castTicks = 10;
    observeSpells(snap(11, [mage]), T + 0.5);
    // The last of the pictures that lead up to it, and no further till the spell is ready.
    expect(Math.floor((castPhase(mage, T + 0.5) ?? 0) * 8)).toBe(7);
    mage.castTicks = 2;
    observeSpells(snap(19, [mage]), T + 0.9);
    expect(Math.floor((castPhase(mage, T + 0.95) ?? 0) * 8)).toBe(7);
    mage.castTicks = 0;
    mage.castTicksMax = 0;
    observeSpells(snap(21, [mage]), T + 1);
    expect(castPhase(mage, T + 1)).toBeCloseTo(0, 5);
    expect(castPhase(mage, T + 1.29)).toBeGreaterThan(0.3);
    expect(castPhase(mage, T + 1.31)).toBeNull();
  });

  it("a spell that is still charging when the fight ends goes out, and nobody carries it from the room", () => {
    const mage = createUnit("fire_mage", "player", { x: 200, y: 400 });
    mage.castTicksMax = 20;
    mage.castTicks = 8;
    observeSpells(snap(1, [mage]), T);
    expect(castPhase(mage, T)).not.toBeNull();
    // The clock stands still from here on: his spell will never be ready.
    for (const at of [0.05, 0.1, 0.8]) {
      observeSpells({ ...snap(1, [mage]), phase: "victory" }, T + at);
      expect(castPhase(mage, T + at)).toBeNull();
    }
    // One that was ready with the last blow does go off.
    resetSpells();
    observeSpells(snap(1, [mage]), T);
    mage.castTicks = 0;
    mage.castTicksMax = 0;
    observeSpells({ ...snap(2, [mage]), phase: "victory" }, T + 0.05);
    expect(castPhase(mage, T + 0.05)).toBeCloseTo(0, 5);
  });

  it("never mutates the snapshot it reads, and every pass draws without throwing", () => {
    const cleric = createUnit("healer", "player", { x: 120, y: 500 });
    const knight = createUnit("knight", "player", { x: 260, y: 460 });
    knight.castTicksMax = 10;
    knight.castTicks = 4;
    applyEffect(knight, makeEffect("shield", { source: knight.uid, durationSec: 4, charges: 1 }));
    applyEffect(knight, makeEffect("stun", { source: "x", durationSec: 1 }));
    const s1 = snap(1, [cleric, knight]);
    observeSpells(s1, T);
    const s2 = snap(2, [cleric, knight], {
      vfx: [
        healVfx("v1", knight, cleric, "heal"),
        healVfx("v2", cleric, null, "heal_hot"),
        { id: "v3", kind: "burn_burst", pos: { x: 200, y: 300 }, life: 8, maxLife: 8, color: "#f00", look: "fireball" },
        { id: "v4", kind: "frost", pos: { x: 260, y: 300 }, life: 8, maxLife: 8, color: "#0ff", look: "frost_blast" },
      ],
      floatingTexts: [healText("f1", cleric, true)],
    });
    const before = JSON.stringify(s2);
    observeSpells(s2, T + 0.05);
    const { ctx, calls } = fakeCtx();
    for (const t of [T + 0.06, T + 0.3, T + 1, T + 2.5]) {
      drawSpellGround(ctx, t);
      for (const u of s2.units) {
        unitSpell(u, t);
        drawUnitBack(ctx, u, t);
        drawUnitFront(ctx, u, t);
      }
      drawSpellOverlay(ctx, t);
    }
    expect(calls.length).toBeGreaterThan(50);
    expect(JSON.stringify(s2)).toBe(before);
  });

  it("the sim tags heals for it: a cast heal from its healer, and HoT ticks", () => {
    const s = battleState(7);
    const priest = raise(place(s, "priest", "player", 200, 560), "rare");
    const ally = makeDummy(place(s, "skeleton", "player", 240, 560));
    ally.hp = 20000;
    makeDummy(place(s, "skeleton", "enemy", 200, 80));
    const looks = new Map<string, Vfx>();
    const ticks: FloatingText[] = [];
    for (let i = 0; i < 400; i++) {
      stepSimulation(s);
      for (const v of s.vfx) if (v.look) looks.set(v.id, v);
      for (const f of s.floatingTexts) if (f.tick) ticks.push(f);
    }
    const tagged = [...looks.values()];
    expect(tagged.some((v) => v.look === "heal" && v.uid === ally.uid && v.fromUid === priest.uid)).toBe(true);
    expect(tagged.some((v) => v.look === "heal_hot" && v.uid === ally.uid)).toBe(true);
    expect(ticks.some((f) => f.uid === ally.uid && f.kind === "heal")).toBe(true);
    // Kinds are unchanged, so their sounds still play.
    expect(tagged.every((v) => v.kind === "shield_pop")).toBe(true);
  });
});
