// Arrivals — monsters on their way in (engine/Arrivals): in nobody's reach until
// they join, never forgotten by the win check, and no sooner in the fight than
// walking from the old spawn line would have put them there.
import { describe, expect, it } from "vitest";
import { MatchController } from "@/engine/MatchController";
import { SPAWN_Y, entersOnTelegraph, sendIn, stepArrivals } from "@/engine/Arrivals";
import { createSimState } from "@/engine/CombatSystem";
import { createUnit } from "@/entities/createUnit";
import { getUnitDef } from "@/data/units";
import { DUNGEONS, DUNGEON_IDS } from "@/data/dungeons";
import { BOSS_TELEGRAPH_SEC } from "@/data/depths";
import { DEPTHS_ENEMY_ACTIVE, FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { digest } from "./helpers";

const DECK = ["aegis_knight", "berserker", "holy_knight", "warrior"];
const terminal = (p: string) => p === "victory" || p === "defeat" || p === "draw";

function start(seed: number, floor: number, dungeonId = "depths", deck = DECK) {
  const mc = new MatchController(seed, deck, [], { mode: "depths", floor, dungeonId });
  deck.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
  return mc;
}

function send(defId: string, roll: number) {
  const s = createSimState(1, 100);
  sendIn(s, createUnit(defId, "enemy", { x: roll, y: SPAWN_Y }), roll);
  return s;
}

describe("arrivals — how each one comes in", () => {
  it("zombies and skeletons climb out of the ground, rats use the gates", () => {
    expect(send("zombie_shambler", 200).arrivals[0].kind).toBe("grave");
    expect(send("skeleton", 300).arrivals[0].kind).toBe("grave");
    expect(send("giant_rat", 240).arrivals[0].kind).toBe("north");
    expect(send("giant_rat", 70).arrivals[0].kind).toBe("west");
    expect(send("giant_rat", 410).arrivals[0].kind).toBe("east");
  });

  it("the Bonefields come up through the ground, each in its own way", () => {
    expect(send("skeleton_archer", 200).arrivals[0].kind).toBe("grave");
    expect(send("ghoul", 200).arrivals[0].kind).toBe("grave");
    expect(send("bonecaller", 200).arrivals[0].kind).toBe("bones");
    expect(send("abomination", 200).arrivals[0].kind).toBe("gather");
    expect(send("lich", 200).arrivals[0].kind).toBe("rite");
  });

  it("the Wilds' beasts leap, roar, charge, streak and wake", () => {
    const from = (id: string, roll: number) => {
      const [a] = send(id, roll).arrivals;
      return [a.kind, a.from];
    };
    expect(from("dire_wolf", 90)).toEqual(["leap", "w"]);
    expect(from("dire_wolf", 300)).toEqual(["leap", "e"]);
    expect(from("grizzly", 240)).toEqual(["roar", "n"]);
    expect(from("razorback", 240)).toEqual(["charge", "n"]);
    expect(from("razorback", 70)).toEqual(["charge", "w"]);
    expect(from("razorback", 410)).toEqual(["charge", "e"]);
    expect(from("dire_alpha", 240)[0]).toBe("streak");
    expect(from("apex_beast", 240)[0]).toBe("wake");
  });

  it("the Overgrowth rolls, sprouts, shoots up, beats and weaves itself together", () => {
    const from = (id: string, roll: number) => {
      const [a] = send(id, roll).arrivals;
      return [a.kind, a.from];
    };
    expect(from("thornbeast", 240)).toEqual(["roll", "n"]);
    expect(from("thornbeast", 70)).toEqual(["roll", "w"]);
    expect(from("thornbeast", 410)).toEqual(["roll", "e"]);
    expect(from("spore_pod", 240)[0]).toBe("sprout");
    expect(from("dryad", 240)[0]).toBe("grow");
    expect(from("wildheart", 240)[0]).toBe("heart");
    expect(from("elder_treant", 240)[0]).toBe("weave");
  });

  it("the Sealed Vault sparks, burns, slides, misses and crashes in", () => {
    const from = (id: string, roll: number) => {
      const [a] = send(id, roll).arrivals;
      return [a.kind, a.from];
    };
    expect(from("arcane_wisp", 240)[0]).toBe("sparks");
    expect(from("imp", 70)[0]).toBe("portal");
    expect(from("cultist", 90)).toEqual(["shade", "w"]);
    expect(from("cultist", 300)).toEqual(["shade", "e"]);
    expect(from("archmage", 240)[0]).toBe("images");
    expect(from("rune_golem", 240)[0]).toBe("crash");
  });

  it("the Deep Forge is let down, dropped, thrown in, called and melts its gate", () => {
    const kind = (id: string) => send(id, 240).arrivals[0].kind;
    expect(kind("clockwork_spider")).toBe("chain");
    expect(kind("sentry")).toBe("crate");
    expect(kind("animated_armor")).toBe("scrap");
    expect(kind("ancient_automaton")).toBe("core");
    expect(kind("forge_golem")).toBe("melt");
    // The rare keeps clear of the middle, where the boss comes to stand.
    for (let roll = 60; roll <= 420; roll += 15)
      expect(Math.abs(send("ancient_automaton", roll).arrivals[0].unit.pos.x - 240)).toBeGreaterThan(90);
  });

  it("the Eclipse Spire: a sunbeam, smoke, a prayer, two halves, three arrows", () => {
    const from = (id: string, roll: number) => {
      const [a] = send(id, roll).arrivals;
      return [a.kind, a.from];
    };
    expect(from("light_wisp", 240)[0]).toBe("beam");
    expect(from("shadow_wraith", 70)[0]).toBe("smoke");
    for (const roll of [70, 240, 410]) expect(from("eclipse_acolyte", roll)).toEqual(["pray", "n"]);
    expect(from("eclipse_herald", 240)[0]).toBe("halves");
    expect(from("eclipse_warden", 240)[0]).toBe("arrows");
  });

  it("the Fallen Cathedral storms, wails, glides, falls and sinks in", () => {
    const from = (id: string, roll: number) => {
      const [a] = send(id, roll).arrivals;
      return [a.kind, a.from];
    };
    expect(from("heretic_zealot", 240)).toEqual(["storm", "n"]);
    expect(from("heretic_zealot", 70)).toEqual(["storm", "w"]);
    expect(from("heretic_zealot", 410)).toEqual(["storm", "e"]);
    expect(from("grave_chorister", 240)[0]).toBe("wail");
    expect(from("gargoyle", 240)[0]).toBe("glide");
    expect(from("penitent", 240)[0]).toBe("plunge");
    expect(from("fallen_seraph", 240)[0]).toBe("descend");
  });

  it("the Rogue's Den: over the wall, down a rope, through a kicked gate, behind a guard, with two", () => {
    const from = (id: string, roll: number) => {
      const [a] = send(id, roll).arrivals;
      return [a.kind, a.from];
    };
    expect(from("cutpurse", 70)[0]).toBe("rooftop");
    expect(from("knife_thrower", 410)[0]).toBe("rope");
    for (const roll of [70, 240, 410]) expect(from("den_bruiser", roll)).toEqual(["kick", "n"]);
    expect(from("silencer", 240)[0]).toBe("behind");
    expect(from("bandit_king", 240)[0]).toBe("retinue");
  });

  it("everybody who lives in a dungeon has a way in: nobody drops out of thin air", () => {
    for (const id of DUNGEON_IDS)
      for (const tier of DUNGEONS[id].tiers)
        for (const m of [...Object.keys(tier.monsters), tier.boss])
          for (const roll of [60, 240, 420]) expect(send(m, roll).arrivals, m).toHaveLength(1);
  });

  it("a pack does not land on one spot", () => {
    const s = createSimState(1, 100);
    for (const roll of [100, 104, 108]) sendIn(s, createUnit("dire_wolf", "enemy", { x: roll, y: SPAWN_Y }), roll);
    const [a, b, c] = s.arrivals.map((x) => x.unit.pos.y);
    expect(Math.min(Math.abs(a - b), Math.abs(b - c), Math.abs(a - c))).toBeGreaterThan(20);
  });

  it("the Slime and the Bloater have their own", () => {
    expect(send("slime", 200).arrivals[0].kind).toBe("puddle");
    expect(send("bloater", 200).arrivals[0].kind).toBe("squeeze");
  });

  it("nobody joins sooner than walking there would have taken", () => {
    const fodder = new Set(
      DUNGEON_IDS.flatMap((id) => DUNGEONS[id].tiers.flatMap((t) => Object.keys(t.monsters)))
    );
    for (const id of fodder) {
      for (let roll = 60; roll <= 420; roll += 15) {
        const [a] = send(id, roll).arrivals;
        const { x, y } = a.unit.pos;
        const walk = (y - SPAWN_Y) / getUnitDef(id).moveSpeed;
        // Rounding, and the slowest being let a step past the gate's mouth.
        expect(a.ticks).toBeGreaterThanOrEqual(Math.min(secToTicks(1.5), secToTicks(walk)) - 1);
        expect(a.shown).toBeLessThanOrEqual(a.ticks);
        expect(x).toBeGreaterThanOrEqual(32);
        expect(x).toBeLessThanOrEqual(FIELD_WIDTH - 32);
        expect(y).toBeLessThan(FIELD_HEIGHT / 2);
      }
    }
  });

  it("a boss that enters on its banner joins no sooner than banner and walk together", () => {
    for (const id of ["slime", "bloater", "abomination", "lich", "dire_alpha", "apex_beast", "wildheart", "elder_treant", "archmage", "rune_golem", "ancient_automaton", "forge_golem", "eclipse_herald", "eclipse_warden", "penitent", "fallen_seraph", "silencer", "bandit_king", "demon_prince"]) {
      expect(entersOnTelegraph(id)).toBe(true);
      const [a] = send(id, 240).arrivals;
      const walk = (a.unit.pos.y - SPAWN_Y) / getUnitDef(id).moveSpeed;
      expect(a.ticks).toBeGreaterThanOrEqual(secToTicks(BOSS_TELEGRAPH_SEC + walk) - 1);
      expect(a.shown).toBeLessThanOrEqual(a.ticks);
    }
  });

  it("a hole does not open under somebody's feet when there is room elsewhere", () => {
    const s = createSimState(1, 100);
    const free = send("skeleton", 200).arrivals[0].unit.pos;
    s.units.push(createUnit("knight", "player", { ...free }));
    sendIn(s, createUnit("skeleton", "enemy", { x: 200, y: SPAWN_Y }), 200);
    const p = s.arrivals[0].unit.pos;
    expect(Math.hypot(p.x - free.x, p.y - free.y)).toBeGreaterThan(20);
  });

  it("joins on its last tick, exactly where it was sent", () => {
    const s = send("giant_rat", 240);
    const { unit, ticks } = s.arrivals[0];
    const at = { ...unit.pos };
    for (let i = 0; i < ticks - 1; i++) stepArrivals(s);
    expect(s.units).toHaveLength(0);
    stepArrivals(s);
    expect(s.units[0]).toBe(unit);
    expect(unit.pos).toEqual(at);
    expect(s.arrivals).toHaveLength(0);
  });
});

describe("arrivals — the floor around them", () => {
  it("is never won while somebody is still on the way, and never over the cap", () => {
    for (const id of DUNGEON_IDS) {
      const mc = start(11, 2, id);
      for (let i = 0; i < 7000 && !terminal(mc.phase); i++) {
        mc.tick();
        if ((mc.phase as string) === "victory") expect(mc.state.arrivals).toHaveLength(0);
        if (mc.phase === "battle") {
          const sent = mc.state.units.filter((u) => u.entered && u.state !== "dead").length;
          expect(sent + mc.state.arrivals.length).toBeLessThanOrEqual(DEPTHS_ENEMY_ACTIVE);
        }
      }
      expect(terminal(mc.phase)).toBe(true);
    }
  });

  it("the Bloater sets off with his banner and holds still through the brace", () => {
    const mc = start(77, 5);
    let sawFrozen = false;
    for (let i = 0; i < 8000 && !terminal(mc.phase); i++) {
      const held = mc.isBraceHeld();
      const before = mc.state.arrivals.find((a) => a.kind === "squeeze")?.age;
      mc.tick();
      const now = mc.state.arrivals.find((a) => a.kind === "squeeze");
      if (held && mc.isBraceHeld() && now) {
        sawFrozen = true;
        expect(now.age).toBe(before);
      }
    }
    expect(sawFrozen).toBe(true);
    expect(mc.state.units.filter((u) => u.defId === "bloater")).toHaveLength(1);
  });

  it("same seed + inputs => byte-identical end state", () => {
    const run = () => {
      const mc = start(2024, 5);
      for (let i = 0; i < 8000 && !terminal(mc.phase); i++) mc.tick();
      return digest(mc.state);
    };
    expect(run()).toBe(run());
  });
});
