// Gait — who runs, and when (presentation only) — and the pictures it needs.
import { describe, expect, it } from "vitest";
import { createUnit } from "@/entities/createUnit";
import { dir8Index } from "@/assets/imageSprites";
import { stepSimulation } from "@/engine/CombatSystem";
import { facingOf } from "@/engine/Renderer";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { gaitOf, RUN_FROM, WALK_FROM, type Gait } from "@/engine/Gait";
import type { Unit } from "@/types";
import { digest, battleState, makeDummy, place } from "./helpers";

const { existsSync, readFileSync } = await import("node:fs" as string);

/** The Knight on his way, with `toGo` left until he can strike. */
function onHisWay(toGo: number) {
  const u = createUnit("knight", "player", { x: 240, y: 600 });
  u.animState = "moving";
  return { u, foe: { x: 240, y: 600 - (u.range + u.radius * 0.5 + toGo) } };
}

/** As it is after having gone like that for a good while. */
const been = (u: Unit, running: boolean): Gait => ({ running, since: -100, seen: { ...u.pos }, at: 0, held: false });

describe("running", () => {
  it("starts well away from the enemy, and comes down to a walk for the last steps", () => {
    for (const [toGo, was, want] of [[RUN_FROM + 5, false, true], [RUN_FROM - 5, false, false], [RUN_FROM - 5, true, true], [WALK_FROM - 5, true, false]] as const) {
      const { u, foe } = onHisWay(toGo);
      expect(gaitOf(u, foe, 1, been(u, was)).running, `${toGo} to go, ${was ? "at a run" : "at a walk"}`).toBe(want);
    }
    const { u, foe } = onHisWay(300);
    expect(gaitOf(u, foe, 1).running, "just come in").toBe(true);
  });

  it("only on the way to somebody, or out of danger, or in a charge", () => {
    const { u, foe } = onHisWay(300);
    expect(gaitOf(u, undefined, 1, been(u, true)).running).toBe(false);
    u.runTo = { x: 0, y: 0, from: "x" };
    expect(gaitOf(u, undefined, 1, been(u, false)).running).toBe(true);
    u.runTo = undefined;
    u.chargeTicks = 5;
    expect(gaitOf(u, undefined, 1, { ...been(u, false), since: 0, held: true }).running).toBe(true);
    u.chargeTicks = 0;
    for (const s of ["idle", "attacking", "casting", "stunned"] as const) {
      u.animState = s;
      expect(gaitOf(u, foe, 1, been(u, true)).running, s).toBe(false);
    }
  });

  it("nobody slowed runs, scared or not", () => {
    const { u, foe } = onHisWay(300);
    u.effects.push(makeEffect("slow", { source: "x", durationSec: 2 }));
    expect(gaitOf(u, foe, 1, been(u, true)).running).toBe(false);
    u.effects.push(makeEffect("fear", { source: "x", durationSec: 2 }));
    expect(gaitOf(u, foe, 1, been(u, true)).running).toBe(false);
  });

  it("in fear it turns its back on what scares it and runs, and turns round again after", () => {
    const s = battleState(1);
    const u = place(s, "knight", "player", 240, 500);
    const ghost = makeDummy(place(s, "skeleton", "enemy", 240, 440));
    ghost.damage = 0;
    applyEffect(u, makeEffect("fear", { source: ghost.uid, durationSec: 1 }));
    const look = () => facingOf(u, new Map(s.units.map((o) => [o.uid, o.pos])));
    stepSimulation(s);
    const y = u.pos.y;
    let g: Gait | undefined;
    for (let i = 0; i < 10; i++) {
      stepSimulation(s);
      g = gaitOf(u, ghost.pos, s.tick, g);
      expect([look(), g.running]).toEqual([0, true]);
    }
    expect(u.pos.y).toBeGreaterThan(y + 10);
    // Scared out of a charge it looks away as well.
    u.chargeTargetUid = ghost.uid;
    u.chargeTicks = 5;
    expect(look()).toBe(0);
    u.chargeTicks = 0;
    for (let i = 0; i < 15; i++) stepSimulation(s);
    expect(look()).toBe(4);
  });

  it("held up in a crowd it does not run on the spot, and runs again once it gets on", () => {
    const { u, foe } = onHisWay(900);
    let g: Gait | undefined;
    let tick = 0;
    const go = (ticks: number, share: number) => {
      for (let i = 0; i < ticks; i++) {
        g = gaitOf(u, foe, tick++, g);
        u.pos = { x: u.pos.x, y: u.pos.y - (share * u.moveSpeed) / 20 };
      }
      return g!.running;
    };
    expect(go(1, 1)).toBe(true);
    expect(go(30, 1)).toBe(true);
    expect(go(30, 0.1)).toBe(false);
    // Half its speed neither starts it nor stops it.
    expect(go(30, 0.5)).toBe(false);
    expect(go(30, 1)).toBe(true);
    expect(go(30, 0.5)).toBe(true);
    // A stopped clock changes nothing.
    expect(gaitOf(u, foe, tick - 1, g)).toEqual(g);
  });

  it("with its next enemy close by it does not change step twice in one breath", () => {
    const { u, foe } = onHisWay(300);
    const near = { x: u.pos.x, y: u.pos.y - 40 };
    let g = gaitOf(u, foe, 0);
    const seen = [near, foe, near, foe].map((at, i) => (g = gaitOf(u, at, i + 1, g)).running);
    expect(seen).toEqual([true, true, true, true]);
    expect(gaitOf(u, near, 12, g).running).toBe(false);
  });

  it("in a fight he runs up, walks the rest and does not change step in between; the fight never hears of it", () => {
    const fight = (look: boolean) => {
      const s = battleState(1);
      const u = place(s, "knight", "player", 240, 660);
      const foe = makeDummy(place(s, "ogre", "enemy", 240, 260));
      let g: Gait | undefined;
      let [changes, ran] = [0, 0];
      for (let i = 0; i < 400; i++) {
        stepSimulation(s);
        if (!look) continue;
        const next = gaitOf(u, foe.pos, s.tick, g);
        if (next.running !== (g?.running ?? false)) changes++;
        if (next.running) ran++;
        g = next;
      }
      return { changes, ran, end: digest(s) };
    };
    const seen = fight(true);
    expect(seen.ran).toBeGreaterThan(40);
    expect(seen.changes).toBe(2);
    expect(fight(false).end).toBe(seen.end);
  });

  it("a boar that charges for its Hunter looks where it goes, not at whoever it was fighting", () => {
    const s = battleState(1);
    const hunter = place(s, "hunter", "player", 100, 600);
    const boar = place(s, "boar", "player", 240, 400);
    const near = makeDummy(place(s, "ogre", "enemy", 240, 340));
    const far = makeDummy(place(s, "ogre", "enemy", 100, 560));
    for (const o of [near, far]) o.damage = 0;
    boar.targetUid = near.uid;
    hunter.attackedByUid = far.uid;
    const where = () => new Map(s.units.map((u) => [u.uid, u.pos]));
    expect(facingOf(boar, where())).toBe(4);
    const from = { ...boar.pos };
    stepSimulation(s);
    expect(boar.chargeTargetUid).toBe(far.uid);
    expect(facingOf(boar, where())).toBe(dir8Index(boar.pos.x - from.x, boar.pos.y - from.y));
  });

  it("the pictures are there: a run on the stride of the walk, for whoever has one", () => {
    type Set8 = Record<string, { file: string; frames: number }>;
    const manifest: Record<string, { walk: Set8; run?: Set8 }> = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    const who = Object.keys(manifest).filter((id) => manifest[id].run);
    expect(who.sort()).toEqual(
      ["aegis_knight", "assassin", "assassin_epic", "assassin_legendary", "berserker", "berserker_epic", "berserker_legendary", "boar", "holy_knight", "holy_knight_epic", "holy_knight_legendary", "knight", "knight_epic", "knight_legendary", "ogre", "ogre_epic", "ogre_legendary", "ogre_rare", "orc", "orc_epic", "orc_legendary", "outlaw", "rogue", "rogue_epic", "rogue_legendary", "skeleton", "slime_knight", "slime_squire", "summoner_bear", "trickster", "trickster_epic", "trickster_legendary", "warrior", "warrior_epic", "warrior_legendary", "wolf"]
    );
    for (const id of who) {
      const { run, walk } = manifest[id];
      expect(Object.keys(run!).sort(), id).toEqual(Object.keys(walk).sort());
      for (const [d, s] of Object.entries(run!)) {
        expect(s.frames, `${id} ${d}`).toBe(walk[d].frames);
        expect(existsSync(`public/sprites/pixel/${s.file}`), s.file).toBe(true);
      }
    }
  });
});
