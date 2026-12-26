// SummonFx — the presentation-only summon entrances (skeletons rising from
// graves, imps through rifts, wolves out of leaves, ...).
//
// Like the MotionFx / SpellFx specs it drives the memo with hand-built
// snapshots and explicit wall-clock times; the draw passes run against a
// recording fake context (node has no canvas). One spec runs the real sim to
// check kits stamp `spawnedBy`, the tag SummonFx reads.

import { beforeEach, describe, expect, it } from "vitest";
import { MatchController } from "@/engine/MatchController";
import { observeMotion, resetMotion, unitMotion } from "@/engine/MotionFx";
import {
  drawSummonBack,
  drawSummonGround,
  drawSummonOverlay,
  entranceOf,
  observeSummons,
  resetSummons,
  unitSummon,
  type Entrance,
} from "@/engine/SummonFx";
import { createUnit } from "@/entities/createUnit";
import type { BattleSnapshot, Unit } from "@/types";

function snap(
  tick: number,
  units: Unit[],
  phase: BattleSnapshot["phase"] = "battle"
): BattleSnapshot {
  return {
    tick,
    phase,
    units,
    projectiles: [],
    floatingTexts: [],
    vfx: [],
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

const T = 100; // wall clock, seconds

/** `maker` is on the field; one frame later `defId` appears beside it, made by it. */
function arrive(makerId: string, defId: string, dx = 30, dy = 20) {
  const maker = createUnit(makerId, "player", { x: 300, y: 400 });
  observeSummons(snap(1, [maker]), T);
  const spawn = createUnit(defId, "player", { x: 300 + dx, y: 400 + dy });
  spawn.spawnedBy = maker.uid;
  observeSummons(snap(2, [maker, spawn]), T + 0.05);
  return { maker, spawn, at: T + 0.05 };
}

describe("SummonFx", () => {
  beforeEach(() => {
    resetSummons();
    resetMotion();
  });

  it("each summon has its entrance; a wave's dire wolves and dryads do not", () => {
    const kinds: [string, Entrance][] = [
      ["skeleton", "grave"],
      ["void_imp", "rift"],
      ["wolf", "spirit"],
      ["boar", "charge"],
      ["turret", "crate"],
      ["slime_clone", "goo"],
      ["bloatling", "goo"],
      ["slime_squire", "goo"],
      ["mirror_image", "split"],
    ];
    for (const [id, kind] of kinds) {
      const u = createUnit(id, "player", { x: 200, y: 300 });
      expect(entranceOf(u, "battle")).toBe(kind);
      // Placed before the fight (a boon's pre-battle summon), it just drops in.
      expect(entranceOf(u, "deployment")).toBeNull();
    }
    for (const [id, kind] of [
      ["dire_wolf", "lope"],
      ["dryad", "bloom"],
    ] as const) {
      const u = createUnit(id, "enemy", { x: 200, y: 300 });
      expect(entranceOf(u, "battle")).toBeNull(); // arrived with a wave
      u.spawnedBy = "u_x";
      expect(entranceOf(u, "battle")).toBe(kind); // a howl / a Wildheart's death
    }
    expect(entranceOf(createUnit("knight", "player", { x: 0, y: 0 }), "battle")).toBeNull();
  });

  it("what is on the field when it starts just stands there", () => {
    const skel = createUnit("skeleton", "player", { x: 200, y: 300 });
    observeSummons(snap(1, [skel]), T);
    const f = unitSummon(skel, T + 0.01, false);
    expect(f.hidden).toBe(false);
    expect(f.sink).toBe(0);
    expect(f.bars).toBe(true);
  });

  it("a skeleton claws up out of the ground, then stands clear", () => {
    const { spawn, at } = arrive("necromancer", "skeleton", 0, -24);
    expect(unitSummon(spawn, at, false).hidden).toBe(true);
    const rising = unitSummon(spawn, at + 0.2, false);
    expect(rising.hidden).toBe(false);
    expect(rising.sink).toBeGreaterThan(5);
    expect(rising.bars).toBe(false);
    expect(rising.tints.length).toBe(1);
    const up = unitSummon(spawn, at + 0.7, false);
    expect(up.sink).toBe(0);
    expect(up.tints).toEqual([]);
    expect(up.bars).toBe(true);
  });

  it("an imp grows out of its rift — but pixel art is never scaled", () => {
    const { spawn, at } = arrive("warlock", "void_imp", 34, 22);
    expect(unitSummon(spawn, at + 0.04, false).hidden).toBe(true);
    const out = unitSummon(spawn, at + 0.15, false);
    expect(out.scale).toBeGreaterThan(0.4);
    expect(out.scale).toBeLessThan(1);
    expect(out.tints[0]?.color).toBe("#1a0505"); // still dark from the void
    expect(unitSummon(spawn, at + 0.15, true).scale).toBe(1);
    expect(unitSummon(spawn, at + 1, false).scale).toBe(1);
  });

  it("a boar charges in from behind the Hunter and skids to a stop", () => {
    // The player's Hunter puts its boar 30px behind it (to the left).
    const { spawn, at } = arrive("hunter", "boar", -30, 12);
    const running = unitSummon(spawn, at + 0.05, false);
    expect(running.dx).toBeLessThan(-10); // still coming in from the left
    const skid = unitSummon(spawn, at + 0.35, false);
    expect(skid.dx).toBe(0);
    expect(skid.sx).toBeGreaterThan(1);
    expect(unitSummon(spawn, at + 1, false).sx).toBe(1);
  });

  it("a split blob flies out of its parent and lands with a squash", () => {
    const { spawn, at } = arrive("slime", "slime_clone", 30, 20);
    const launch = unitSummon(spawn, at, false);
    // It starts where the parent is.
    expect(launch.dx).toBeCloseTo(-30);
    expect(launch.dy).toBeCloseTo(-20);
    const mid = unitSummon(spawn, at + 0.15, false);
    expect(mid.lift).toBeGreaterThan(20);
    const landed = unitSummon(spawn, at + 0.32, false);
    expect(landed.dx).toBe(0);
    expect(landed.sx).toBeGreaterThan(1.2);
    expect(landed.sy).toBeLessThan(0.8);
  });

  it("a crate hides the turret until it bursts; a flower hides the dryad", () => {
    const { spawn, at } = arrive("engineer", "turret", 40, 0);
    expect(unitSummon(spawn, at + 0.1, false).hidden).toBe(true);
    expect(unitSummon(spawn, at + 0.3, false).hidden).toBe(false);
    const dryad = createUnit("dryad", "enemy", { x: 500, y: 300 });
    const heart = createUnit("wildheart", "enemy", { x: 474, y: 286 });
    observeSummons(snap(3, [spawn, heart]), at + 0.05);
    dryad.spawnedBy = heart.uid;
    observeSummons(snap(4, [spawn, heart, dryad]), at + 0.1);
    expect(unitSummon(dryad, at + 0.2, false).hidden).toBe(true);
    expect(unitSummon(dryad, at + 0.5, false).sink).toBeGreaterThan(0);
    expect(unitSummon(dryad, at + 1, false).sink).toBe(0);
  });

  it("a summon killed mid-entrance gets no entrance on its body", () => {
    const { spawn, at } = arrive("necromancer", "skeleton", 0, -24);
    spawn.state = "dead";
    const f = unitSummon(spawn, at + 0.2, false);
    expect(f.hidden).toBe(false);
    expect(f.sink).toBe(0);
  });

  it("a new match or a long gap forgets every entrance", () => {
    const { spawn, at } = arrive("necromancer", "skeleton", 0, -24);
    observeSummons(snap(1, [spawn]), at + 0.1); // the tick ran backwards
    expect(unitSummon(spawn, at + 0.2, false).sink).toBe(0);
  });

  it("MotionFx leaves these arrivals alone; other arrivals still drop in", () => {
    const necro = createUnit("necromancer", "player", { x: 300, y: 400 });
    observeMotion(snap(1, [necro]), T);
    const skel = createUnit("skeleton", "player", { x: 300, y: 376 });
    skel.spawnedBy = necro.uid;
    // A dire wolf arriving with a wave: no spawnedBy.
    const wolf = createUnit("dire_wolf", "enemy", { x: 600, y: 200 });
    observeMotion(snap(2, [necro, skel, wolf]), T + 0.05);
    expect(unitMotion(skel, 0, 0, false, T + 0.1).lift).toBe(0);
    expect(unitMotion(wolf, 0, 0, false, T + 0.1).lift).toBeGreaterThan(20);
  });

  it("every entrance draws through its whole run with balanced save/restore", () => {
    const pairs: [string, string, number, number][] = [
      ["necromancer", "skeleton", 0, -24],
      ["warlock", "void_imp", 34, 22],
      ["summoner", "wolf", 36, 24],
      ["hunter", "boar", -30, 12],
      ["engineer", "turret", 40, 0],
      ["slime", "slime_clone", 30, 20],
      ["archmage", "mirror_image", 0, -24],
      ["dire_alpha", "dire_wolf", 34, 18],
      ["wildheart", "dryad", 26, 14],
    ];
    const makers: Unit[] = [];
    const spawns: Unit[] = [];
    pairs.forEach(([m, s, dx, dy], i) => {
      const maker = createUnit(m, "player", {
        x: 120 + i * 90,
        y: 400,
      });
      const spawn = createUnit(s, "player", { x: maker.pos.x + dx, y: 400 + dy });
      spawn.spawnedBy = maker.uid;
      makers.push(maker);
      spawns.push(spawn);
    });
    observeSummons(snap(1, makers), T);
    observeSummons(snap(2, [...makers, ...spawns]), T + 0.05);
    const { ctx, calls } = fakeCtx();
    let tick = 3;
    for (let s = 0; s <= 2.1; s += 0.02) {
      const now = T + 0.05 + s;
      observeSummons(snap(tick++, [...makers, ...spawns]), now);
      drawSummonGround(ctx, now);
      for (const u of spawns) {
        drawSummonBack(ctx, u, now);
        unitSummon(u, now, false);
      }
      drawSummonOverlay(ctx, now);
    }
    expect(calls.length).toBeGreaterThan(500);
    expect(calls.filter((c) => c === "save").length).toBe(
      calls.filter((c) => c === "restore").length
    );
    // Once every entrance has run out, nothing is left to draw.
    const after = fakeCtx();
    observeSummons(snap(tick, [...makers, ...spawns]), T + 2.2);
    drawSummonGround(after.ctx, T + 2.2);
    drawSummonOverlay(after.ctx, T + 2.2);
    expect(after.calls).toEqual([]);
  });

  it("observing and drawing never mutate the snapshot", () => {
    const { maker, spawn, at } = arrive("necromancer", "skeleton", 0, -24);
    const s = snap(3, [maker, spawn]);
    const before = JSON.stringify(s);
    observeSummons(s, at + 0.1);
    const { ctx } = fakeCtx();
    drawSummonGround(ctx, at + 0.1);
    drawSummonBack(ctx, spawn, at + 0.1);
    unitSummon(spawn, at + 0.1, false);
    drawSummonOverlay(ctx, at + 0.1);
    expect(JSON.stringify(s)).toBe(before);
  });
});

describe("spawnedBy (the sim's tag)", () => {
  it("kits stamp who made each summon, in a real match", () => {
    const mc = new MatchController(
      7,
      ["necromancer", "warlock", "hunter", "knight"],
      ["engineer", "orc", "knight", "archer"]
    );
    const defOf = new Map<string, string>();
    const made: Unit[] = [];
    for (let i = 0; i < 1400 && mc.phase !== "victory" && mc.phase !== "defeat"; i++) {
      mc.tick();
      for (const u of mc.state.units) {
        if (defOf.has(u.uid)) continue;
        defOf.set(u.uid, u.defId);
        if (["skeleton", "void_imp", "boar", "turret"].includes(u.defId)) made.push(u);
      }
    }
    expect(made.length).toBeGreaterThan(0);
    const makerOf: Record<string, string[]> = {
      skeleton: ["necromancer"],
      void_imp: ["warlock"],
      boar: ["hunter"],
      turret: ["engineer"],
    };
    for (const u of made) {
      expect(u.spawnedBy).toBeDefined();
      expect(makerOf[u.defId]).toContain(defOf.get(u.spawnedBy!));
    }
  });
});
