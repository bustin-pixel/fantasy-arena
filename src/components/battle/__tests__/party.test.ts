// The party boxes at a computer's left side: what they read off a fight, and that they fit.
import { describe, expect, it } from "vitest";
import { battleState, digest, place, raise } from "@/engine/__tests__/helpers";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { ABILITIES } from "@/data/abilities";
import { CALLED_DEMONS, DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { PROMOTIONS, STEPS } from "@/data/promotions";
import type { Quality } from "@/types";
import { getKit } from "@/engine/kits/UnitKit";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { textWidth } from "@/components/pixel/font";
import { SIDE_W, sidesOf } from "../fit";
import { casts, LOOSE, PartyWatch, petsOf, timersOf, type PartyMember } from "../party";
import { WAR_MARK } from "../art";
import { BESIDE, boxRows, partyRows } from "../WarParty";
import { CHAIN, ENGINE_STEP, SCORE_H } from "../WarSides";

const seeing = (s: SimState, w: PartyWatch) => w.see(s.units, s.tick).members;
/** A fight of `id` and a hurt friend against two who live long; what its box showed. */
function fight(id: string, ticks = 700, to?: Quality): { seen: PartyMember[]; state: SimState } {
  const s = battleState(3);
  const u = place(s, id, "player", 240, 420);
  if (to) raise(u, to);
  const friend = place(s, "knight", "player", 200, 380);
  if (id === "hunter") place(s, "boar", "player", 270, 400);
  getKit(id)?.onSpawn?.(u);
  for (const x of [200, 280]) {
    const e = place(s, "fire_mage", "enemy", x, 300);
    e.hp = e.maxHp = 1e6;
    e.damage = 4;
  }
  for (const x of [u, friend]) x.maxHp = 1e6;
  u.hp = friend.hp = 9e5;
  const w = new PartyWatch([id]);
  const seen: PartyMember[] = [];
  for (let i = 0; i < ticks; i++) {
    stepSimulation(s);
    for (const b of s.units) if (b.defId === "boar") b.hp = Math.min(b.hp, b.maxHp / 2);
    if (id === "healer" && i === 100) friend.hp = 5e4; // (for his Mercy, and the Miracle)
    if (id === "warlock" && i === 200) u.hp = 2e5; // (for his Dark Pact)
    if (i === 120) for (const b of s.units) if (CALLED_DEMONS[b.defId]) [b.state, b.hp] = ["dead", 0]; // (and more demons)
    seen.push(...seeing(s, w));
  }
  return { seen, state: s };
}

/** As far up as there is something to it. */
const top = (id: string): Quality | undefined => STEPS.filter((q) => PROMOTIONS[id]?.[q]).pop();

describe("the party boxes", () => {
  it("whoever has an ability with a cooldown has it in his box", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const a = ABILITIES[getUnitDef(id).ability];
      if (getKit(id)?.fireAbility && a.cooldown > 0) expect([id, timersOf(id).map((t) => t.name)]).toEqual([id, expect.arrayContaining([a.name])]);
    }
  });

  it.each(DECKABLE_UNIT_IDS.filter((id) => timersOf(id, top(id)).some((t) => t.left)))("%s: each ability is used up, counts down and comes back full", (id) => {
    const { seen } = fight(id, id === "outlaw" ? 260 : 700, top(id));
    // (Nobody leaps, blinks, steps or loses a boar unless something makes him; and here nobody is ever
    // near enough to death for the Orc's axe or the Assassin's: engine/__tests__/rangerOrcMoves, fiveMoves.)
    const forced = ["Execute", "Death Blow", "Kiting Leap", "Intercept", "Blink", "Shadow Step", "Call Boar"];
    timersOf(id, top(id)).forEach((t, i) => {
      if (t.spent || forced.includes(t.name)) return;
      const was = seen.map((m) => m.timers[i]);
      const cool = was.filter((x) => x.state === "cooling");
      expect([t.name, cool.length > 0]).toEqual([t.name, true]);
      for (const x of was) expect(x.part >= 0 && x.part <= 1).toBe(true);
      // It fills up: never backwards but when it is used.
      for (let k = 1; k < was.length; k++) if (was[k].left < was[k - 1].left && was[k].state === "cooling") expect(was[k].part).toBeGreaterThan(was[k - 1].part);
    });
  });

  it("whoever winds up a spell shows which, and how far it is", () => {
    for (const id of ["fire_mage", "necromancer", "priest", "seraph", "electric_mage"]) {
      const spells = fight(id).seen.flatMap((m) => (m.cast ? [m.cast] : []));
      expect([id, spells.length > 0]).toEqual([id, true]);
      expect(casts(id)).toBe(true);
      for (const c of spells) expect(c.part >= 0 && c.part < 1).toBe(true);
      expect(timersOf(id).map((t) => t.name)).toEqual(expect.arrayContaining([...new Set(spells.map((c) => c.name))]));
    }
    expect(new Set(fight("healer", 300, "legendary").seen.flatMap((m) => (m.cast ? [m.cast.name] : [])))).toEqual(new Set(["Mend", "Miracle"]));
    expect(new Set(fight("necromancer").seen.flatMap((m) => (m.cast ? [m.cast.name] : [])))).toContain("Curse");
  });

  it("looking on changes nothing in the fight", () => {
    const run = (watch: boolean) => {
      const s = battleState(5);
      const ids = ["knight", "necromancer", "hunter", "priest"];
      ids.forEach((id, i) => place(s, id, "player", 140 + i * 60, 460));
      ["orc", "fire_mage", "trickster", "berserker"].forEach((id, i) => place(s, id, "enemy", 140 + i * 60, 240));
      const w = new PartyWatch(ids);
      for (let i = 0; i < 600; i++) {
        stepSimulation(s);
        if (watch) seeing(s, w);
      }
      return digest(s);
    };
    expect(run(true)).toEqual(run(false));
  });

  it("only the player's own, in the order of the warband; the fallen stay, and are told so", () => {
    const s = battleState(1);
    const w = new PartyWatch(["priest", "hunter", "knight"]);
    const k = place(s, "knight", "player", 200, 400);
    place(s, "hunter", "player", 260, 400);
    place(s, "boar", "player", 280, 380);
    place(s, "priest", "enemy", 240, 100);
    applyEffect(k, makeEffect("stun", { source: "x", durationSec: 1 }));
    k.shieldHp = 40;
    let [hunter, knight, ...more] = seeing(s, w);
    expect([hunter.defId, knight.defId, more.length]).toEqual(["hunter", "knight", 0]);
    expect([knight.ails, knight.shield, knight.dead]).toEqual([["stun"], 40, false]);
    k.state = "dead";
    k.hp = 0;
    knight = seeing(s, w)[1];
    expect([knight.dead, knight.hp, knight.ails, knight.shield]).toEqual([true, 0, [], 0]);
    s.units = s.units.filter((u) => u !== k);
    expect(seeing(s, w)[1]).toMatchObject({ defId: "knight", dead: true, hp: 0 });
  });

  it("whoever calls something up has it in his box, and nobody else has", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      if (id === "outlaw") continue;
      for (const to of id === "mage" || id === "berserker" ? [undefined, top(id)] : [undefined]) {
        const most = Math.max(...fight(id, 700, to).seen.map((m) => m.pets.length));
        expect([id, to, most > 0]).toEqual([id, to, petsOf(id, to) != null]);
        if (petsOf(id, to) === "one") expect(most).toBe(1);
      }
    }
  });

  it("whoever helps out without being of the warband has its pets in its own box", () => {
    const s = battleState(1);
    const h = place(s, "hunter", "player", 200, 400);
    h.survivor = true;
    place(s, "boar", "player", 220, 380).spawnedBy = h.uid;
    const { members, loose } = new PartyWatch(["knight"]).see(s.units, s.tick);
    expect(members.map((m) => [m.defId, m.pets.map((p) => p.defId)])).toEqual([["hunter", ["boar"]]]);
    expect(loose).toEqual([]);
  });

  it("a pet is its owner's, dead or alive, and gone when it falls; a boon's is nobody's", () => {
    const s = battleState(1);
    const w = new PartyWatch(["hunter", "warlock"]);
    const h = place(s, "hunter", "player", 200, 400);
    place(s, "warlock", "player", 260, 400);
    const boar = place(s, "boar", "player", 220, 380);
    boar.spawnedBy = h.uid;
    boar.hp = boar.maxHp / 2;
    const wolf = place(s, "wolf", "player", 300, 380);
    const foe = place(s, "skeleton", "enemy", 300, 100);
    foe.spawnedBy = "x";
    const see = () => w.see(s.units, s.tick);
    expect(see().members.map((m) => m.pets)).toEqual([[{ defId: "boar", part: 0.5 }], []]);
    expect(see().loose).toEqual([{ defId: "wolf", part: 1 }]);
    s.units = s.units.filter((u) => u !== h);
    expect(see().members[0]).toMatchObject({ dead: true, pets: [{ defId: "boar", part: 0.5 }] });
    boar.state = wolf.state = "dead";
    expect([see().members[0].pets, see().loose]).toEqual([[], []]);
  });

  it("an Engineer's turret has the face it is drawn with", () => {
    const s = battleState(1);
    const w = new PartyWatch(["engineer"]);
    const e = place(s, "engineer", "player", 200, 400);
    const t = place(s, "turret", "player", 240, 400);
    t.spawnedBy = e.uid;
    expect(w.see(s.units, s.tick).members[0].pets).toEqual([{ defId: "sentry", part: 1 }]);
  });

  it("the Slime Knight in pieces is not a fallen one", () => {
    const s = battleState(1);
    const w = new PartyWatch(["slime_knight"]);
    const k = place(s, "slime_knight", "player", 200, 400);
    k.state = "dead";
    const blobs = [180, 240].map((x) => place(s, "slime_squire", "player", x, 380));
    expect(seeing(s, w)[0]).toMatchObject({ dead: false, face: "slime_squire", hp: blobs[0].hp * 2 });
    for (const b of blobs) b.state = "dead";
    expect(seeing(s, w)[0]).toMatchObject({ dead: true, face: "slime_knight", hp: 0 });
  });

  it("what comes once a fight is spent once it has been", () => {
    const s = battleState(1);
    const w = new PartyWatch(["berserker"]);
    const b = place(s, "berserker", "player", 200, 400);
    expect(seeing(s, w)[0].timers).toEqual([]);
    raise(b, "epic");
    expect(seeing(s, w)[0].timers).toMatchObject([{ name: "Last Stand", state: "ready" }]);
    b.lastStandUsed = true;
    expect(seeing(s, w)[0].timers).toMatchObject([{ state: "spent" }]);
  });

  it("an ability's name and its seconds fit side by side", () => {
    for (const id of DECKABLE_UNIT_IDS) for (const t of timersOf(id, top(id))) expect([t.name, textWidth(t.name, "narrow") + textWidth("60s", "narrow") + 6 <= SIDE_W - 11]).toEqual([t.name, true]);
  });

  it("at the fire every name has room beside the bag", () => {
    for (const id of DECKABLE_UNIT_IDS) expect(textWidth(getUnitDef(id).name, "narrow"), id).toBeLessThanOrEqual(BESIDE.w - WAR_MARK.bag[0].length - 2);
  });

  it("four of the tallest stand under the clock and over the spell on a computer's window as they are", () => {
    const tall = [...DECKABLE_UNIT_IDS].sort((a, b) => boxRows(b) - boxRows(a));
    // (One legendary to a warband.)
    const four = [tall.find((id) => getUnitDef(id).rarity === "legendary")!, ...tall.filter((id) => getUnitDef(id).rarity !== "legendary").slice(0, 3)];
    const room = 400 - (CHAIN + SCORE_H + 1) - 32;
    expect(partyRows(four)).toBeLessThanOrEqual(room);
    // An Endless run with everything on it makes them a little smaller, on the lowest window.
    expect((room - (2 * ENGINE_STEP + 4)) / partyRows([...four, LOOSE])).toBeGreaterThan(0.75);
    expect(sidesOf(1366, 768, 1.92, true)).not.toBeNull();
    // Phones and tablets have no sides to hang them on.
    expect(sidesOf(1366, 1024, 2, false)).toBeNull();
  });
});
