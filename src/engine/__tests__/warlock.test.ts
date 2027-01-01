// Warlock behavior: its one mechanic — Summon Imp, a 0.5s cast on a 10s cooldown
// that calls void imps ONE AT A TIME — and the three he may have (engine/Called). Dummies are
// stationary/harmless skeletons (per helpers.ts: the Knight's shield and the Ogre's
// slam would both distort the board), so nothing kills the imps mid-count.
import { describe, it, expect } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { CALLED_MAX } from "@/engine/Called";
import { battleState, place, makeDummy } from "./helpers";

const CAST_TICKS = 10; // 0.5s wind-up @ 20 ticks/s
const COOLDOWN_TICKS = 200; // 10s, armed when the cast BEGINS

/** Living void imps on the board. */
function imps(s: SimState): number {
  return s.units.filter((u) => u.defId === "void_imp" && u.state !== "dead")
    .length;
}

function step(s: SimState, ticks: number): void {
  for (let i = 0; i < ticks; i++) stepSimulation(s);
}

describe("Warlock — Summon Imp", () => {
  it("summons exactly ONE imp on one cast, on its own team", () => {
    const s = battleState(1);
    const wl = place(s, "warlock", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 450)); // in range, harmless

    step(s, CAST_TICKS + 2); // just past the wind-up

    expect(imps(s)).toBe(1);
    const imp = s.units.find((u) => u.defId === "void_imp")!;
    expect([imp.team, imp.spawnedBy]).toEqual([wl.team, wl.uid]);
    expect(s.deeds.warlock?.helpers).toBe(1);
  });

  it("respects the 10s cooldown — one imp per 10s, not faster", () => {
    const s = battleState(2);
    place(s, "warlock", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 450));

    step(s, CAST_TICKS + 2);
    expect(imps(s)).toBe(1);

    step(s, COOLDOWN_TICKS - CAST_TICKS - 4); // out to just under 10s
    expect(imps(s)).toBe(1); // still only the first

    step(s, CAST_TICKS + 6); // past the cooldown + the next wind-up
    expect(imps(s)).toBe(2); // one more, and not inside the first
    const [a, b] = s.units.filter((u) => u.defId === "void_imp");
    expect(Math.hypot(a.pos.x - b.pos.x, a.pos.y - b.pos.y)).toBeGreaterThan(20);
  });

  it("has three at a time, and refills losses", () => {
    const s = battleState(3);
    place(s, "warlock", "player", 240, 600);
    makeDummy(place(s, "skeleton", "enemy", 240, 450));

    step(s, 900); // ~45s — five casts' worth
    expect(imps(s)).toBe(CALLED_MAX);

    // Kill an imp: the next cast refills the freed slot rather than overflowing.
    const victim = s.units.find(
      (u) => u.defId === "void_imp" && u.state !== "dead"
    )!;
    victim.hp = 0;
    victim.state = "dead";
    step(s, COOLDOWN_TICKS + CAST_TICKS + 6);
    expect(imps(s)).toBe(CALLED_MAX); // back to full, never past it
  });
});
