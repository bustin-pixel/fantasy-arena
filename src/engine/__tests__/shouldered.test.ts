// The Engineer's gun: up while he goes on firing, down when there has been nobody for a while.
import { beforeEach, describe, expect, it } from "vitest";
import { gunClip, observeGuns, resetGuns } from "@/engine/Shouldered";
import { createUnit } from "@/entities/createUnit";
import type { BattleSnapshot, Unit } from "@/types";

const { readFileSync, existsSync } = await import("node:fs" as string);
const snap = (units: Unit[], phase = "battle") => ({ tick: 1, units, phase }) as unknown as BattleSnapshot;
const his = (u: Unit, fires = false, walks = false, phase = 0) => gunClip(u, phase, fires, walks);

describe("the Engineer's gun", () => {
  beforeEach(resetGuns);
  const two = (away: number) => [createUnit("engineer", "player", { x: 200, y: 400 }), createUnit("warrior", "enemy", { x: 200, y: 400 - away })] as const;
  /** From `t` on, `sec` seconds in frames of a screen. */
  const runs = (units: readonly Unit[], t: number, sec: number, phase?: string): number => {
    for (const end = t + sec; t < end; t += 1 / 60) observeGuns(snap([...units], phase), t);
    return t;
  };

  it("hangs at the carry while nobody is near", () => {
    const [he, foe] = two(400);
    runs([he, foe], 1, 2);
    expect(his(he)).toBeNull();
  });

  it("comes up as somebody gets near, and stays up between the shots, on the move and with nobody there for a moment", () => {
    const [he, foe] = two(120);
    let t = runs([he, foe], 1, 0.15);
    expect(his(he)?.clip).toBe("raise");
    expect(his(he, false, true)?.clip).toBe("walk_raise");
    t = runs([he, foe], t, 0.3);
    he.animState = "attacking";
    for (let shot = 0; shot < 4; shot++) {
      // It goes off, he settles, and he stands and waits for the next.
      expect(his(he, true)).toEqual({ clip: "fire", frame: 3 });
      t = runs([he, foe], t, 1.2);
      expect(his(he, true, false, 0.99)).toEqual({ clip: "fire", frame: 2 });
      expect(his(he)).toEqual({ clip: "aim", frame: 0 });
      t = runs([he, foe], t, 0.4);
    }
    expect(his(he, true, true)).toEqual({ clip: "walk_fire", frame: 3 });
    Object.assign(foe, { hp: 0, state: "dead" });
    he.animState = "moving";
    t = runs([he, foe], t, 0.8);
    expect(his(he, false, true, 0.5)).toEqual({ clip: "walk_aim", frame: 4 });
    t = runs([he, foe], t, 0.6);
    expect(his(he, false, true)?.clip).toBe("walk_raise");
    runs([he, foe], t, 1);
    expect(his(he)).toBeNull();
  });

  it("is there at once for a shot that comes as a surprise, and not for one who is stunned, dead or has no such gun", () => {
    const [he, foe] = two(400);
    runs([he, foe], 1, 0.1);
    he.animState = "attacking";
    runs([he, foe], 1.2, 0.03);
    expect(his(he, true)).toEqual({ clip: "fire", frame: 3 });
    he.state = "dead";
    expect(his(he, true)).toBeNull();
    const archer = createUnit("archer", "player", { x: 200, y: 400 });
    archer.animState = "attacking";
    runs([archer, foe], 3, 1);
    expect(his(archer, true)).toBeNull();
  });

  it("is drawn from all eight sides, and he has no other shot", () => {
    const row = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8")).engineer;
    for (const clip of ["raise", "aim", "fire", "walk_raise", "walk_aim", "walk_fire"]) {
      const sides = Object.entries(row.moves.clips[clip] as Record<string, { file: string; frames: number }>);
      expect(sides.map(([d]) => d).sort(), clip).toEqual(["e", "n", "ne", "nw", "s", "se", "sw", "w"]);
      for (const [d, s] of sides) expect([s.frames, existsSync(`public/sprites/pixel/${s.file}`)], `${clip} ${d}`).toEqual([8, true]);
    }
    expect([row.attack_alts, row.walk_attack_alts]).toEqual([undefined, undefined]);
  });
});
