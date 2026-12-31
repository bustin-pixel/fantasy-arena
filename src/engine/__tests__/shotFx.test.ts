// ShotFx — arrows, fireballs and the rest of what flies (presentation only).
//
// The flight is driven with hand-built snapshots and explicit times and drawn into a
// recording stand-in for a canvas; the pictures themselves are plain numbers and are
// looked at as they are.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { bodyOf } from "@/assets/bodies";
import { LOOKS, paintShot, SHOT_OF, WAYS, type LookId } from "@/assets/shots";
import { tipOf } from "@/assets/shotTips";
import { demonOf, UNIT_IDS, UNITS } from "@/data/units";
import { stepSimulation } from "@/engine/CombatSystem";
import { boltStart, lookOf, resetShots, shotsInAir, type Bodies } from "@/engine/ShotFx";
import { createUnit } from "@/entities/createUnit";
import type { BattleSnapshot, Projectile, Unit, Vec2 } from "@/types";
import { battleState, makeDummy, place } from "./helpers";

const { readFileSync } = await import("node:fs" as string);
const SPEED = 400; // 20 to a tick
// (The Court Jester lobs bombs: a move, drawn by rareFx/prince, not a shot.)
const shooters = UNIT_IDS.filter((id) => UNITS[id].range > 80 && demonOf(id) !== "court_jester");
const bodies: Bodies = {
  tip: (u) => ({ x: u.pos.x + 10, y: u.pos.y - 30 }),
  heart: (u) => ({ x: u.pos.x, y: u.pos.y - 26 }),
};

function shot(by: Unit, at: Unit, more: Partial<Projectile> = {}): Projectile {
  return {
    id: "p1", pos: { ...by.pos }, target: { ...at.pos }, targetUid: at.uid, speed: SPEED, damage: 5, team: by.team,
    sourceUid: by.uid, ability: "lifesteal", color: "#fff", angle: 0, alive: true, ...more,
  };
}
function snap(tick: number, units: Unit[], projectiles: Projectile[], phase: BattleSnapshot["phase"] = "battle"): BattleSnapshot {
  return { tick, phase, units, projectiles, floatingTexts: [], vfx: [], traps: [], clockTicks: 0, waveBanner: null };
}

/** What was drawn: where the middle of each picture came to lie, and each loose pixel. */
interface Seen {
  shots: Vec2[];
  dots: Vec2[];
  shadows: Vec2[];
}
function look(s: BattleSnapshot, frac = 0, now = s.tick / 20): Seen {
  const seen: Seen = { shots: [], dots: [], shadows: [] };
  let at = { x: 0, y: 0 };
  let into = seen.shadows;
  const ctx = {
    getTransform: () => ({ a: 1, d: 1, e: 0, f: 0 }),
    save() {},
    restore() {},
    setTransform: (_a: number, _b: number, _c: number, _d: number, x: number, y: number) => void (at = { x, y }),
    fillRect: (x: number, y: number) => void into.push({ x: at.x + x, y: at.y + y }),
    drawImage: (_i: unknown, _x: number, _y: number, w: number, _h: number, x: number, y: number) =>
      void seen.shots.push({ x: at.x + x + (w - 1) / 2, y: at.y + y + (w - 1) / 2 }),
  } as unknown as CanvasRenderingContext2D;
  const list = shotsInAir(ctx, 1, 1, s, bodies, frac, now);
  into = seen.dots;
  for (const d of list) d.draw();
  return seen;
}

describe("shots", () => {
  let archer: Unit;
  let orc: Unit;
  beforeEach(() => {
    resetShots();
    archer = createUnit("archer", "player", { x: 100, y: 500 });
    orc = createUnit("orc", "enemy", { x: 300, y: 500 });
    vi.stubGlobal("document", {
      documentElement: { classList: { toggle() {} } },
      createElement: () => ({
        getContext: () => ({
          canvas: {},
          createImageData: (w: number, h: number) => ({ data: new Uint8ClampedArray(w * h * 4) }),
          putImageData() {},
        }),
      }),
    });
  });
  afterEach(() => vi.unstubAllGlobals());

  it("leaves the tip of the bow, flies on a slight curve, and is there when the blow lands", () => {
    const p = shot(archer, orc);
    expect(look(snap(1, [archer, orc], [p])).shots).toEqual([bodies.tip(archer)]);
    p.pos.x = 200;
    const [mid] = look(snap(6, [archer, orc], [p])).shots;
    expect(mid.x).toBe(205);
    expect(mid.y).toBeLessThan(472); // the straight way is at 472
    expect(mid.y).toBeGreaterThan(456);
    p.pos.x = 280; // one step to go: it lands in the next tick
    expect(look(snap(10, [archer, orc], [p]), 0.999).shots).toEqual([bodies.heart(orc)]);
  });

  it("casts its shadow on the floor between the two", () => {
    const p = shot(archer, orc);
    look(snap(1, [archer, orc], [p]));
    p.pos.x = 200;
    const { shadows } = look(snap(6, [archer, orc], [p]));
    expect(shadows.length).toBeGreaterThan(0);
    for (const q of shadows) expect(Math.abs(q.y - 526)).toBeLessThanOrEqual(1);
  });

  it("follows whoever it is for, never turns back, and stays with the spot where they fell", () => {
    const p = shot(archer, orc);
    look(snap(1, [archer, orc], [p]));
    let x = -Infinity;
    for (let t = 2; t < 9; t++) {
      orc.pos.x += 12; // running from it
      p.pos.x += 20;
      const [q] = look(snap(t, [archer, orc], [p])).shots;
      expect(q.x).toBeGreaterThanOrEqual(x);
      x = q.x;
    }
    const end = bodies.heart(orc);
    orc.state = "dead";
    orc.pos.x += 40; // knocked away as it falls
    p.target = { x: end.x, y: 500 };
    p.pos.x = end.x - 1;
    expect(look(snap(9, [archer, orc], [p]), 0.9).shots).toEqual([end]);
  });

  it("breaks into crumbs where it hits, and is gone a moment later", () => {
    const p = shot(archer, orc);
    look(snap(1, [archer, orc], [p]));
    p.pos.x = 290;
    look(snap(10, [archer, orc], [p]));
    const hit = look(snap(11, [archer, orc], []));
    expect(hit.shots).toEqual([]);
    expect(hit.dots.length).toBeGreaterThan(0);
    expect(look(snap(20, [archer, orc], [])).dots).toEqual([]);
  });

  it("disappears without a trace when the field is swept", () => {
    const p = shot(archer, orc);
    look(snap(1, [archer, orc], [p]));
    p.pos.x = 140;
    look(snap(3, [archer, orc], [p]));
    const swept = look(snap(4, [archer, orc], []));
    expect([...swept.shots, ...swept.dots]).toEqual([]);
  });

  it("does not hang in the air when the fight is over and the clock stands still", () => {
    const p = shot(archer, orc);
    look(snap(1, [archer, orc], [p]));
    p.pos.x = 180;
    look(snap(5, [archer, orc], [p]));
    for (let i = 1; i <= 20; i++) look(snap(5, [archer, orc], [p], "victory"), 0, 0.25 + i / 60);
    const after = look(snap(5, [archer, orc], [p], "victory"), 0, 0.9);
    expect([...after.shots, ...after.dots]).toEqual([]);
  });

  it("two in the same breath fly side by side", () => {
    const seen = look(snap(1, [archer, orc], [shot(archer, orc), shot(archer, orc, { id: "p2" })]));
    expect(seen.shots).toHaveLength(2);
    expect(Math.abs(seen.shots[0].y - seen.shots[1].y)).toBe(5);
  });

  it("starts from where there is room when somebody stands closer than the point of the arrow", () => {
    orc.pos.x = 112;
    const [q] = look(snap(1, [archer, orc], [shot(archer, orc)])).shots;
    expect(q.x).toBeLessThanOrEqual(102);
  });

  it("everybody who shoots has something of its own to shoot, and a place it leaves from", () => {
    expect(shooters.length).toBeGreaterThan(35);
    for (const id of shooters) {
      const u = createUnit(id, "player", { x: 0, y: 0 });
      if (id !== "arcane_wisp") expect(lookOf(shot(u, orc), u), id).not.toBe("spark");
      for (let d = 0; d < 8; d++) expect(tipOf(bodyOf(u), d), `${id}, view ${d}`).not.toBeNull();
    }
    for (const id of Object.keys(SHOT_OF)) expect(shooters, id).toContain(id);
  });

  it("knows a burning shot, a spell, and light from dark", () => {
    const mage = createUnit("fire_mage", "player", { x: 0, y: 0 });
    const rider = { status: "burn" } as unknown as Projectile["rider"];
    expect(lookOf(shot(mage, orc), mage)).toBe("fire");
    expect(lookOf(shot(mage, orc, { rider }), mage)).toBe("fire_hot");
    expect(lookOf(shot(mage, orc, { ability: "fireball" }), mage)).toBe("fireball");
    const mystic = createUnit("mystic_archer", "player", { x: 0, y: 0 });
    expect(lookOf(shot(mystic, orc, { ability: "mystic_shift", color: "#fcd34d" }), mystic)).toBe("arrow_light");
    expect(lookOf(shot(mystic, orc, { ability: "mystic_shift", color: "#7c3aed" }), mystic)).toBe("arrow_dark");
  });

  it("lets go in the same picture whether it stands or walks", () => {
    type Strips = Record<string, { hit?: number }>;
    const manifest: Record<string, { attack?: Strips; walk_attack?: Strips }> = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    for (const id of shooters) {
      const row = manifest[bodyOf(createUnit(id, "player", { x: 0, y: 0 }))];
      if (!row) continue; // (drawn from another's pictures)
      const at = [...Object.values(row.attack ?? {}), ...Object.values(row.walk_attack ?? {})].map((s) => s.hit);
      expect(at.length, id).toBeGreaterThanOrEqual(8);
      expect(new Set(at).size, `${id}: ${at.join(" ")}`).toBe(1);
      expect(at[0], id).toBeGreaterThanOrEqual(3);
    }
  });

  it("a second attack lets go in one and the same picture from every side, and from a place of its own", () => {
    type Strips = Record<string, { hit?: number }>;
    type Row = { attack?: Strips; attack_alts?: Strips[]; walk_attack?: Strips; walk_attack_alts?: Strips[] };
    const manifest: Record<string, Row> = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    const two = shooters.filter((id) => manifest[id]?.attack_alts);
    expect(two).toEqual(expect.arrayContaining(["ranger", "mystic_archer", "healer"]));
    for (const id of two) {
      const row = manifest[id];
      expect(row.walk_attack_alts?.length ?? 0, id).toBe(Object.keys(row.walk_attack ?? {}).length ? row.attack_alts!.length : 0);
      // (Drawn to let go in the fourth, a caster's too, whose first attack glows up longer.)
      const at = [...row.attack_alts!, ...(row.walk_attack_alts ?? [])].flatMap((s) => Object.values(s).map((x) => x.hit));
      expect([...new Set(at)], `${id}: ${at.join(" ")}`).toEqual([3]);
      for (let d = 0; d < 8; d++) {
        expect(tipOf(id, d, 1), `${id}, view ${d}`).not.toBeNull();
        expect(tipOf(id, d, 1), `${id}, view ${d}`).not.toEqual(tipOf(id, d));
      }
    }
  });

  it("the Hunter goes down on a knee for his second one, but not when he walks", () => {
    for (let d = 0; d < 8; d++) {
      expect(tipOf("hunter", d, 1, true)![1], `view ${d}`).toBeLessThan(tipOf("hunter", d, 1)![1] - 5);
      expect(tipOf("hunter", d, 0, true)).toEqual(tipOf("hunter", d));
      expect(tipOf("healer", d, 1, true)).toEqual(tipOf("healer", d, 1));
    }
  });

  it("a mirror image takes its attacks in turn as the Archmage does, and lets go where he does", () => {
    const image = createUnit("mirror_image", "player", { x: 0, y: 0 });
    expect(bodyOf(image)).toBe("archmage");
    for (let d = 0; d < 8; d++) expect(tipOf(bodyOf(image), d, 1)).toEqual(tipOf("archmage", d, 1));
  });

  it("an Engineer's turret shoots what a sentry shoots", () => {
    const t = createUnit("turret", "player", { x: 0, y: 0 });
    expect(lookOf(shot(t, orc), t)).toBe("cannonball");
    t.forged = true;
    expect(lookOf(shot(t, orc), t)).toBe("hot_bolt");
  });

  it("every picture has something on it and nothing cut off at its edge", () => {
    for (const id of Object.keys(LOOKS) as LookId[]) {
      for (let way = 0; way < WAYS; way += 5) {
        for (let f = 0; f < LOOKS[id].frames; f++) {
          const { px, side } = paintShot(id, way, f);
          let ink = 0;
          let edge = 0;
          for (let i = 0; i < px.length; i++) {
            if (!px[i]) continue;
            ink++;
            const x = i % side;
            if (x === 0 || x === side - 1 || i < side || i >= side * (side - 1)) edge++;
          }
          expect(ink, `${id}, way ${way}, picture ${f}`).toBeGreaterThan(8);
          expect(edge, `${id}, way ${way}, picture ${f}`).toBe(0);
        }
      }
    }
  });

  it("lightning starts at the staff of whoever called it, and only its first bolt does", () => {
    const s = battleState(3);
    const mage = place(s, "electric_mage", "player", 200, 560);
    for (const x of [180, 240]) makeDummy(place(s, "skeleton", "enemy", x, 420));
    let bolts = s.vfx.filter((v) => v.kind === "lightning");
    for (let i = 0; i < 600 && bolts.length < 2; i++) {
      stepSimulation(s);
      bolts = s.vfx.filter((v) => v.kind === "lightning");
    }
    const from = bolts.filter((v) => v.fromUid === mage.uid);
    expect(bolts.length).toBeGreaterThanOrEqual(2);
    expect(from).toHaveLength(1);
    const tip = bodies.tip(mage);
    expect(boltStart(from[0], mage, bodies)).toEqual(tip);
    mage.pos.x += 30; // it stays where it was called
    expect(boltStart(from[0], mage, bodies)).toEqual(tip);
    const other = bolts.find((v) => !v.fromUid)!;
    expect(boltStart(other, undefined, bodies)).toEqual(other.pos);
  });
});
