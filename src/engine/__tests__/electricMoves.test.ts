// The Electric Mage's promoted moves, Bouncing Bolt and Thundercloud (kits/electricMage), and
// the lightning round him, which goes on whatever he is doing (assets/imageSprites auraOf).
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { timersOf } from "@/components/battle/party";
import { tipOf } from "@/assets/shotTips";
import { lookOf, mirrorQualities, stepOpen } from "@/data/promotions";
import type { Quality, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";
import { battleState, makeDummy, place, raise } from "./helpers";

// (The project has no node types; the specs run on node all the same.)
const { existsSync, readFileSync } = await import("node:fs" as string);

const until = (s: SimState, yes: () => boolean, most = 900): boolean => {
  for (let n = 0; n < most && !yes(); n++) stepSimulation(s);
  return yes();
};
function scene(id: string, to: Quality, foes: readonly [number, number][]) {
  const s = battleState(1);
  const unit = place(s, id, "player", 240, 500);
  raise(unit, to);
  const them = foes.map(([x, y]) => {
    const foe = makeDummy(place(s, "skeleton", "enemy", x, y));
    foe.hp = foe.maxHp = 5000;
    return foe;
  });
  return { s, unit, them };
}
const lost = (u: Unit) => u.maxHp - u.hp;

describe("Electric Mage", () => {
  const strikes = (to: Quality, foes: [number, number][]) => {
    const { s, unit, them } = scene("electric_mage", to, foes);
    unit.damage = 0;
    unit.moveSpeed = 0;
    let n = 0;
    const seen = new Set<object>();
    until(s, () => {
      for (const v of s.vfx) if (v.kind === "lightning" && !seen.has(v)) (seen.add(v), n++);
      return s.tick > secToTicks(9) && !unit.raised!.bolt;
    });
    return { n, them, casts: Math.max(1, Math.round(n / (to === "rare" ? foes.length : 5))) };
  };
  it("Bouncing Bolt: with one foe or with two it still strikes five times", () => {
    for (const foes of [[[240, 380]], [[240, 380], [300, 360]]] as [number, number][][]) {
      const { n, casts } = strikes("epic", foes);
      expect(n).toBe(5 * casts);
      expect(strikes("rare", foes).n % 5).not.toBe(0);
    }
  });
  it("Thundercloud: hangs over them for eight seconds and strikes one of them every second", () => {
    const { s, unit, them } = scene("electric_mage", "legendary", [[240, 330], [290, 340]]);
    unit.damage = 0;
    unit.moveSpeed = 0;
    unit.abilityCooldown = 1e9;
    expect(until(s, () => unit.raised!.patch?.kind === "thundercloud")).toBe(true);
    unit.abilityCooldown = 1e9;
    const before = lost(them[0]) + lost(them[1]);
    expect(until(s, () => !unit.raised!.patch, 200)).toBe(true);
    expect(lost(them[0]) + lost(them[1]) - before).toBe(8 * 20);
  });
});

describe("the Living Storm", () => {
  const BODIES = ["electric_mage_epic", "electric_mage_legendary"];
  it("is what he goes up to, and a rival comes as one too", () => {
    expect([stepOpen("electric_mage", "epic"), stepOpen("electric_mage", "legendary")]).toEqual([true, true]);
    expect([lookOf("electric_mage", "rare"), lookOf("electric_mage", "epic"), lookOf("electric_mage", "legendary")]).toEqual(["electric_mage", ...BODIES]);
    expect(mirrorQualities(["knight"], ["electric_mage"], { knight: "legendary" })).toEqual({ electric_mage: "legendary" });
  });
  it("lets go of his bolts where the old staff did", () => {
    for (const body of BODIES) for (let d = 0; d < 8; d++) for (const which of [0, 1]) expect(tipOf(body, d, which), `${body}, view ${d}`).toEqual(tipOf("electric_mage", d, which));
  });
  it("has a timer for the cloud in the box at the side, and none for the bolt", () => {
    expect(timersOf("electric_mage", "epic").map((t) => t.name)).toEqual(["Chain Lightning"]);
    expect(timersOf("electric_mage", "legendary").map((t) => t.name)).toEqual(["Chain Lightning", "Thundercloud"]);
  });
  it("has lightning round him in every picture of everything he does, but for his fall", () => {
    type Set8 = Record<string, { file: string; frames: number }>;
    type Row = { idle: Set8; walk: Set8; attack: Set8; walk_attack: Set8; moves: { clips: Record<string, Set8> }; aura: { frames: number; layers: { file: string; cell: number }[]; pins: Record<string, Record<string, string>> } };
    const manifest: Record<string, Row> = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8"));
    for (const body of BODIES) {
      const { aura, moves } = manifest[body];
      expect(Object.keys(aura.pins).sort()).toEqual(["attack", "attack2", "idle", "walk", "walk_attack", "walk_attack2", ...Object.keys(moves.clips)].sort());
      // (Two letters each for the chest, the hat and the light of the staff, in each of eight pictures.)
      for (const [clip, views] of Object.entries(aura.pins)) expect(Object.values(views).map((v) => v.length), `${body} ${clip}`).toEqual(Array(8).fill(48));
      for (const { file, cell } of aura.layers) {
        expect(existsSync(`public/sprites/pixel/${file}`), file).toBe(true);
        const png = readFileSync(`public/sprites/pixel/${file}`);
        expect([png.readUInt32BE(16), png.readUInt32BE(20)], file).toEqual([cell * aura.frames, cell]);
      }
    }
  });
});
