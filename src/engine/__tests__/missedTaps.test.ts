// A boss's or a rare's blow that a tap would have kept off somebody strikes harder, and no single
// blow of theirs kills from full life (engine/BossStrength `missed`, engine/BossMoves `dearer`).
import { describe, expect, it } from "vitest";
import { stepSimulation } from "@/engine/CombatSystem";
import { dearer } from "@/engine/BossMoves";
import { atMost, STRENGTH, strengthen, type Mode } from "@/engine/BossStrength";
import { BOSS_IDS, DUNGEONS, DUNGEON_IDS } from "@/data/dungeons";
import type { Unit } from "@/types";
import { battleState, place } from "./helpers";

const MODES: readonly Mode[] = ["normal", "hard", "elite"];

/** What somebody who cannot get away loses, tick by tick, before the Bloater. */
function losses(missed: number | undefined, ticks = 500): number[] {
  const s = battleState(3);
  const b = place(s, "bloater", "enemy", 240, 300, 20);
  strengthen(b, "normal");
  b.bossTier = "normal";
  b.missed = missed;
  const u = place(s, "berserker", "player", 240, 350, 20);
  u.maxHp = u.hp = 1e6;
  u.damage = 0;
  u.moveSpeed = 0.0001;
  const out: number[] = [];
  for (let i = 0; i < ticks; i++) {
    const was = u.hp;
    stepSimulation(s);
    out.push(was - u.hp);
  }
  return out;
}

describe("a tap that did not come", () => {
  it("costs what the table says, and a plain blow costs what it did", () => {
    const [once, thrice] = [losses(1), losses(3)];
    const ratio = once.map((n, i) => (n > 0 ? thrice[i] / n : 0));
    expect(ratio.some((r) => Math.abs(r - 3) < 0.05)).toBe(true);
    expect(ratio.filter((r) => r === 1).length).toBeGreaterThan(3);
    expect(ratio.every((r) => r >= 0 && r < 3.05)).toBe(true);
    expect(losses(undefined)).toEqual(once);
  });

  it("is asked of whoever is held or stands in a marked place, and of nobody else", () => {
    const s = battleState(1);
    const b = place(s, "rune_golem", "enemy", 240, 200, 20);
    const u = place(s, "knight", "player", 240, 300, 20);
    b.missed = 2;
    expect(dearer(u, 50, b)).toBe(50);
    b.bossMove = { id: "rune_slam", t: 30, ticks: 60, stopBefore: 20, mark: { kind: "slam", pos: { x: 240, y: 300 }, r: 60, at: 30 } } as unknown as Unit["bossMove"];
    expect(dearer(u, 50, b)).toBe(100);
    u.pos.x = 400;
    expect(dearer(u, 50, b)).toBe(50);
    u.heldBy = b.uid;
    expect(dearer(u, 50, b)).toBe(100);
    // His own are not struck harder, nor anybody by a boss without it (Endless, the rift).
    expect(dearer(b, 50, b)).toBe(50);
    b.missed = undefined;
    expect(dearer(u, 50, b)).toBe(50);
  });

  it("no blow of theirs kills from full life", () => {
    const s = battleState(3);
    const b = place(s, "bloater", "enemy", 240, 300, 20);
    strengthen(b, "elite");
    b.bossTier = "elite";
    b.missed = 3;
    b.damage = 1e6;
    const u = place(s, "mage", "player", 240, 350, 20);
    const full = u.maxHp;
    for (let i = 0; i < 400 && u.hp === full; i++) stepSimulation(s);
    expect(u.hp).toBeLessThan(full);
    expect(u.hp).toBeGreaterThanOrEqual(full * 0.2 - 1);
    expect(atMost(u, { ...b, missed: undefined }, 1e6)).toBe(1e6);
  });

  it("is set for the boss and the rare of every dungeon, and not for the rift's and the yard's", () => {
    const theirs = new Set<string>([...BOSS_IDS, ...DUNGEON_IDS.map((d) => DUNGEONS[d].quest!.spawnId)]);
    for (const [id, row] of Object.entries(STRENGTH)) {
      expect(!!row.missed, id).toBe(theirs.has(id));
      for (const [i] of MODES.entries()) if (row.missed) expect(row.missed[i], id).toBeGreaterThanOrEqual(1);
    }
  });
});
