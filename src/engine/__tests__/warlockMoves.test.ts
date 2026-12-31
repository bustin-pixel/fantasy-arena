// The Warlock's two great moves (kits/warlock): Dark Pact (Epic) and the Call of the Rift (Legendary), with the demons it brings (kits/calledDemons).
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { tapFight, tappable } from "@/engine/Taps";
import { cameLooking } from "@/engine/GateFx";
import { facingOf } from "@/engine/Renderer";
import { CALLS, climbTicks, comesOut, isAhead, RIFT_X, RIFT_Y, riftFor } from "@/engine/kits/calledBeats";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { bodyOf } from "@/assets/bodies";
import { PartyWatch, petsOf, timersOf } from "@/components/battle/party";
import { broughtBy, lookOf, mirrorQualities, stepOpen } from "@/data/promotions";
import { tipOf } from "@/assets/shotTips";
import { dir8Index } from "@/assets/imageSprites";
import { CALLED_DEMONS, CALLED_STRENGTH, EXTRA_IDS, UNITS, VISAGE_IDS } from "@/data/units";
import type { Quality, Unit } from "@/types";
import { battleState, digest, makeDummy, place, raise, runMatch } from "./helpers";

const steps = (s: SimState, n: number, each?: () => void) => {
  for (let i = 0; i < n; i++) {
    stepSimulation(s);
    each?.();
  }
};
const living = (s: SimState, id: string): Unit[] => s.units.filter((u) => u.defId === id && u.state !== "dead");
const called = (s: SimState): Unit[] => s.units.filter((u) => !!CALLED_DEMONS[u.defId] && u.state !== "dead");
function scene(to: Quality | null, imps = 2) {
  const s = battleState(1);
  const unit = place(s, "warlock", "player", 240, 580);
  if (to) raise(unit, to);
  unit.abilityCooldown = 1e9;
  const own = Array.from({ length: imps }, (_, i) => {
    const imp = makeDummy(place(s, "void_imp", "player", 180 + i * 120, 600));
    Object.assign(imp, { spawnedBy: unit.uid, maxHp: 100, hp: 40 + i * 30 });
    return imp;
  });
  const foe = makeDummy(place(s, "skeleton", "enemy", 240, 300));
  foe.hp = foe.maxHp = 1e6;
  return { s, unit, own, foe };
}

describe("Dark Pact (Epic)", () => {
  it("nearly dead, the imp with least goes and a third of the health comes back; again after 12 s", () => {
    const { s, unit, own } = scene("epic");
    unit.hp = unit.maxHp = 300;
    steps(s, 100);
    expect(living(s, "void_imp")).toHaveLength(2);
    unit.hp = 80;
    steps(s, 1);
    expect(living(s, "void_imp").map((u) => u.uid)).toEqual([own[1].uid]);
    expect(own[0].eaten).toBe(true);
    expect(unit.hp).toBe(180);
    unit.hp = 80;
    let n = 1;
    while (living(s, "void_imp").length > 0 && n < 1000) {
      steps(s, 1);
      n++;
    }
    expect(n / 20).toBeCloseTo(12, 0);
  });

  it("works in the first second of a fight, without a pause in what it does", () => {
    const { s, unit } = scene("epic");
    unit.hp = Math.round(unit.maxHp * 0.2);
    steps(s, 2);
    expect(unit.hp).toBeGreaterThan(unit.maxHp * 0.5);
    expect(unit.castTicks).toBe(0);
  });

  it("only its own imps, only from Epic on, and not under a black moon", () => {
    for (const [to, by] of [["rare", true], ["epic", false]] as const) {
      const { s, unit, own } = scene(to);
      if (!by) for (const i of own) i.spawnedBy = "somebody";
      unit.hp = 10;
      steps(s, 40);
      expect(living(s, "void_imp"), `${to}`).toHaveLength(2);
    }
    const { s, unit, foe } = scene("epic");
    unit.hp = 10;
    foe.rare = { moon: 1 } as unknown as Unit["rare"];
    steps(s, 10);
    expect(living(s, "void_imp")).toHaveLength(2);
  });
});

describe("Call of the Rift (Legendary)", () => {
  it("comes up on the side of the nearest foe, not at his back", () => {
    // (The last one stands right on him: then it opens before him, where there is room to climb out at that foe.)
    for (const [y, side] of [[-200, -98], [200, 50], [10, -98]] as const) {
      const { s, unit, foe } = scene("legendary");
      unit.pos = { x: 240, y: 360 };
      foe.pos = { x: 300, y: 360 + y };
      stepSimulation(s);
      expect(unit.raised!.gate!.y, String(y)).toBeCloseTo(360 + side, 0);
    }
  });

  it("a cast of its own, then they climb out before him and only then walk and strike", () => {
    const { s, unit, foe } = scene("legendary", 0);
    let n = 0;
    while (called(s).length === 0 && n++ < 200) {
      stepSimulation(s);
      if (unit.castTicks > 0) expect(unit.raised).toMatchObject({ casts: "rift_call", gate: { x: 240, y: 482 } });
    }
    expect(n / 20).toBeLessThan(2.5);
    const pack = called(s);
    expect(pack).toHaveLength(CALLS[pack[0].defId]);
    const where = pack.map((u) => ({ ...u.pos }));
    for (const u of pack) {
      expect(u).toMatchObject({ spawnedBy: unit.uid, team: "player", level: unit.level, defId: pack[0].defId });
      // On the far side of it, towards the foe.
      expect(Math.hypot(u.pos.x - 240, u.pos.y - 482)).toBeLessThan(45);
      expect(u.pos.y).toBeLessThan(482);
      expect(u.cameUp).toMatchObject({ looks: 4, rift: { x: 240, y: 482 } });
    }
    expect(unit.raised!.gate).toBeUndefined();
    steps(s, climbTicks(pack[0].defId) - 1);
    expect(pack.map((u) => u.pos)).toEqual(where);
    expect(foe.hp).toBe(1e6);
  });

  // One Warlock in the middle, one foe: every way round him, near and far.
  const ROUND: [number, number][] = [[0, 1], [0.7, 0.7], [1, 0], [0.7, -0.7], [0, -1], [-0.7, -0.7], [-1, 0], [-0.7, 0.7]];

  it("the rift opens towards the foe, wholly in the field, and not under his own feet", () => {
    for (const him of [{ x: 240, y: 380 }, { x: 60, y: 660 }, { x: 420, y: 90 }]) {
      for (const [x, y] of ROUND) {
        const foe = makeDummy(place(battleState(1), "skeleton", "enemy", him.x + x * 210, him.y + y * 210));
        const at = riftFor(him, [foe], -1);
        expect(at.x - RIFT_X).toBeGreaterThanOrEqual(0);
        expect(at.x + RIFT_X).toBeLessThanOrEqual(480);
        const [dx, dy] = [(at.x - him.x) / RIFT_X, (at.y - him.y) / RIFT_Y];
        expect(Math.hypot(dx, dy), `${him.x} ${x},${y}`).toBeGreaterThan(1);
        if (him.x === 240) expect((at.x - him.x) * x + (at.y - him.y) * y, `${x},${y}`).toBeGreaterThan(0);
      }
    }
  });

  it("comes up looking at its foe, whichever way that is, and never turns", () => {
    for (const id of Object.keys(CALLED_DEMONS)) {
      for (const [x, y] of ROUND) {
        const s = battleState(1);
        const him = makeDummy(place(s, "warlock", "player", 240 - x * 70, 380 - y * 70));
        const foe = makeDummy(place(s, "skeleton", "enemy", him.pos.x + x * 230, him.pos.y + y * 230));
        foe.hp = foe.maxHp = 1e6;
        const rift = riftFor(him.pos, [foe], -1);
        const { pos, over, looks } = comesOut(id, rift, 0, foe.pos, -1);
        const u = place(s, id, "player", pos.x, pos.y);
        Object.assign(u, { climbs: climbTicks(id), cameUp: { looks, over, rift, side: 0 }, targetUid: foe.uid });
        const what = `${id} ${x},${y}`;
        expect(isAhead(u.pos, looks, foe.pos), what).toBe(true);
        // Away from him who called it, too.
        expect((pos.x - him.pos.x) * x + (pos.y - him.pos.y) * y, what).toBeGreaterThan(0);
        let looked = looks;
        for (let i = 0; i < climbTicks(id) + 20; i++) {
          stepSimulation(s);
          expect(u.targetUid).toBe(foe.uid);
          if (u.climbs) expect(facingOf(u, new Map(s.units.map((o) => [o.uid, o.pos]))), `${what} at ${i}`).toBe(looks);
          looked = cameLooking(u, foe.pos, looked) ?? dir8Index(foe.pos.x - u.pos.x, foe.pos.y - u.pos.y);
          expect(looked, `${what} at ${i}`).toBe(looks);
        }
      }
    }
  });

  it("its foe falls while it climbs: it takes who stands before it, not one behind it", () => {
    const s = battleState(1);
    const u = place(s, "pact_brute", "player", 240, 380);
    Object.assign(u, { climbs: climbTicks("pact_brute"), cameUp: { looks: 4, over: 4, rift: { x: 240, y: 420 }, side: 0 } });
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 250));
    const behind = makeDummy(place(s, "skeleton", "enemy", 240, 520));
    const before = makeDummy(place(s, "skeleton", "enemy", 250, 160));
    behind.hp = behind.maxHp = before.hp = before.maxHp = 1e6;
    u.targetUid = foe.uid;
    foe.hp = 0;
    foe.state = "dead";
    steps(s, climbTicks("pact_brute"));
    expect(u.targetUid).toBe(before.uid);
    expect(cameLooking(u, before.pos, 4)).toBe(4);
    // Nobody before it at all: then it has to turn.
    before.hp = 0;
    before.state = "dead";
    steps(s, 2);
    expect(u.targetUid).toBe(behind.uid);
  });

  it("which demons come is chance: all eleven kinds do, and never the same twice running", () => {
    const { s, unit } = scene("legendary", 0);
    const came: string[] = [];
    for (let i = 0; i < 90; i++) {
      unit.raised!.waits.legendary = 0;
      s.clockTicks = 1e6;
      let n = 0;
      while (called(s).length === 0 && n++ < 200) stepSimulation(s);
      const pack = called(s);
      expect(pack).toHaveLength(CALLS[pack[0].defId]);
      came.push(pack[0].defId);
      s.units = s.units.filter((u) => !pack.includes(u));
    }
    expect(new Set(came)).toEqual(new Set(Object.keys(CALLED_DEMONS)));
    for (let i = 1; i < came.length; i++) expect(came[i]).not.toBe(came[i - 1]);
  });

  it("a little weaker than those of the rift, all of them", () => {
    for (const [id, of] of Object.entries(CALLED_DEMONS)) {
      expect(UNITS[id].hp / UNITS[of].hp, id).toBeCloseTo(CALLED_STRENGTH, 1);
      expect(UNITS[id].damage, id).toBeLessThan(UNITS[of].damage);
      expect(UNITS[id].name).toBe(UNITS[of].name);
      expect(CALLS[id], id).toBeGreaterThan(0);
    }
  });

  it("one call at a time, the next 25 s after the last of them has fallen, and they stay when he falls", () => {
    const { s, unit } = scene("legendary", 0);
    while (called(s).length === 0) steps(s, 1);
    const first = called(s);
    for (const u of first) Object.assign(u, { state: "dead", hp: 0 });
    let n = 0;
    while (called(s).length === 0 && n < 1000) {
      steps(s, 1);
      n++;
    }
    expect(n / 20).toBeCloseTo(26.5, 0);
    unit.state = "dead";
    unit.hp = 0;
    const now = called(s).length;
    steps(s, 25);
    expect(called(s)).toHaveLength(now);
  });

  it("stunned out of it, he begins again", () => {
    const { s, unit, foe } = scene("legendary", 0);
    while (unit.castTicks === 0) stepSimulation(s);
    steps(s, 10);
    applyEffect(unit, makeEffect("stun", { source: foe.uid, durationSec: 1 }));
    steps(s, 3);
    expect(unit.castTicks).toBe(0);
    let n = 0;
    while (called(s).length === 0 && n++ < 100) steps(s, 1);
    expect(n).toBeLessThan(70);
  });

  it("takes no place from the other summoners, wears the rift's pictures and is no ghost", () => {
    for (const [id, of] of Object.entries(CALLED_DEMONS)) {
      expect(EXTRA_IDS.has(id)).toBe(true);
      expect(VISAGE_IDS.has(id)).toBe(false);
      expect(bodyOf({ defId: id } as Unit)).toBe(of);
      expect(broughtBy("warlock", "legendary")).toContain(of);
    }
  });

  it("his box shows both clocks, and it as one of his", () => {
    expect(timersOf("warlock", "legendary").map((t) => t.name)).toEqual(["Summon Imps", "Dark Pact", "Call of the Rift"]);
    expect(petsOf("warlock", "legendary")).toBe("some");
    const { s, unit } = scene("legendary");
    steps(s, 80);
    const [his] = new PartyWatch(["warlock"]).see(s.units, s.tick).members;
    expect(his.pets.some((p) => !!CALLED_DEMONS[p.defId])).toBe(true);
    expect(his.timers.map((t) => t.state)).toEqual(["cooling", "ready", "ready"]);
    unit.raised!.waits.epic = 40;
  });

  it("he can go up to them, behind the skull from then on, and a rival comes with them too", () => {
    expect([stepOpen("warlock", "rare"), stepOpen("warlock", "epic"), stepOpen("warlock", "legendary")]).toEqual([true, true, true]);
    expect([lookOf("warlock", "rare"), lookOf("warlock", "epic"), lookOf("warlock", "legendary")]).toEqual(["warlock", "warlock_epic", "warlock_legendary"]);
    expect(mirrorQualities(["knight"], ["warlock"], { knight: "legendary" })).toEqual({ warlock: "legendary" });
  });

  it("the shots leave the same staff", () => {
    for (const body of ["warlock_epic", "warlock_legendary"]) for (let d = 0; d < 8; d++) for (const which of [0, 1]) expect(tipOf(body, d, which), `${body}, view ${d}`).toEqual(tipOf("warlock", d, which));
  });

  it("a fight with it runs the same twice", () => {
    const fight = () => digest(runMatch(77, ["warlock", "knight"], ["mage", "orc"], { unitQuality: { warlock: "legendary" } }).state);
    expect(fight()).toBe(fight());
  });
});

describe("what the demons do on our side", () => {
  /** One of them, its Warlock behind it, and a foe that can take a lot. */
  function alone(id: string, y = 400) {
    const s = battleState(1);
    const warlock = makeDummy(place(s, "warlock", "player", 240, 600));
    const it0 = place(s, id, "player", 240, y);
    it0.spawnedBy = warlock.uid;
    const foe = makeDummy(place(s, "skeleton", "enemy", 240, 330));
    foe.hp = foe.maxHp = 1e6;
    return { s, warlock, it: it0, foe };
  }

  it("the brute's fists hit whoever stands beside the one they are for, and nobody is thrown", () => {
    const { s, foe } = alone("pact_brute");
    const near = makeDummy(place(s, "skeleton", "enemy", 304, 330));
    const far = makeDummy(place(s, "skeleton", "enemy", 430, 330));
    for (const f of [near, far]) f.hp = f.maxHp = 1e6;
    steps(s, 200);
    expect(foe.hp).toBeLessThan(1e6);
    expect(near.hp).toBeLessThan(1e6);
    expect(far.hp).toBe(1e6);
    expect(Math.hypot(foe.pos.x - 240, foe.pos.y - 330)).toBeLessThan(40);
  });

  it("the Priestess sends her blood to whoever is hurt most, and to nobody who is not", () => {
    const { s, warlock } = alone("pact_priestess", 480);
    const knight = makeDummy(place(s, "knight", "player", 120, 560));
    Object.assign(warlock, { maxHp: 1000, hp: 700 });
    Object.assign(knight, { maxHp: 1000, hp: 200 });
    steps(s, 90);
    expect(knight.hp).toBe(200 + 6 * 20);
    expect(warlock.hp).toBe(700);
    // Not the moment she is out: she goes for a foe first.
    const fresh = alone("pact_priestess", 480);
    Object.assign(fresh.warlock, { maxHp: 1000, hp: 200 });
    fresh.it.climbs = climbTicks("pact_priestess");
    steps(fresh.s, climbTicks("pact_priestess") + 40, () => expect(fresh.it.bossMove).toBeUndefined());
    steps(fresh.s, 100);
    expect(fresh.foe.hp).toBeLessThan(1e6);
    expect(fresh.warlock.hp).toBeGreaterThan(200);
    const calm = alone("pact_priestess", 480);
    steps(calm.s, 200);
    expect(calm.it.bossMove).toBeUndefined();
  });

  it("a Shield Bearer turns on whoever goes for him and takes a quarter of the blow; the bats bring him blood", () => {
    const { s, warlock, it: bearer, foe } = alone("pact_bearer", 540);
    const other = place(s, "skeleton", "enemy", 330, 600);
    Object.assign(other, { hp: 1e6, maxHp: 1e6, damage: 100, hunts: warlock.uid });
    Object.assign(warlock, { maxHp: 1e5, hp: 1e5 });
    Object.assign(bearer, { maxHp: 1e5, hp: 1e5 });
    steps(s, 60);
    expect(bearer.targetUid).toBe(other.uid);
    expect(bearer.hp).toBeLessThan(1e5);
    expect(1e5 - bearer.hp).toBeLessThan(1e5 - warlock.hp);
    expect(foe.hp).toBe(1e6);

    const b = alone("pact_bat");
    Object.assign(b.warlock, { maxHp: 1000, hp: 500 });
    const at = () => new Map(b.s.units.map((u) => [u.uid, u.pos]));
    let homewards = 0;
    steps(b.s, 200, () => {
      if (!b.it.comesHome || b.it.pos.y > 560) return;
      homewards++;
      expect(facingOf(b.it, at())).toBe(0); // (he stands below it)
    });
    expect(homewards).toBeGreaterThan(10);
    expect(b.warlock.hp).toBeGreaterThanOrEqual(550);
    b.warlock.state = "dead";
    const was = b.foe.hp;
    steps(b.s, 200);
    expect(b.it.state).not.toBe("dead");
    expect(b.foe.hp).toBeLessThan(was);
  });

  it("the Spitter's fire burns foes and none of ours, and a boss no more than anybody", () => {
    const { s, it: spitter, foe } = alone("pact_spitter", 480);
    const ours = makeDummy(place(s, "knight", "player", 262, 340));
    const hurt: number[] = [];
    let hp = foe.hp;
    steps(s, 160, () => {
      if (foe.hp < hp) hurt.push(hp - foe.hp);
      hp = foe.hp;
    });
    expect(s.fires.every((f) => f.team === "player")).toBe(true);
    expect(hurt.length).toBeGreaterThan(3);
    expect(Math.max(...hurt)).toBeLessThanOrEqual(spitter.damage * 2);
    expect(ours.hp).toBe(ours.maxHp);
  });

  it("a hound goes past the front line, a soul bursts, a crawler holds feet, the Jester comes up behind them", () => {
    const hound = alone("pact_hound", 420);
    const back = makeDummy(place(hound.s, "skeleton_archer", "enemy", 240, 160));
    back.hp = back.maxHp = 1e6;
    steps(hound.s, 100);
    expect(hound.it.targetUid).toBe(back.uid);

    const soul = alone("pact_soul", 440);
    steps(soul.s, 80);
    expect(soul.it.state).toBe("dead");
    expect(soul.foe.hp).toBeLessThan(1e6);
    // (What it does to itself is nobody's business: it would read as the foe's.)
    expect(soul.s.floatingTexts.some((t) => Math.abs(+t.value) > 100)).toBe(false);

    const crawler = alone("pact_crawler");
    crawler.foe.moveSpeed = 60;
    let held = false;
    steps(crawler.s, 160, () => (held ||= crawler.foe.tiedTo === crawler.it.uid));
    expect(held).toBe(true);

    const jester = alone("pact_jester", 480);
    steps(jester.s, 260);
    expect(jester.foe.hp).toBeLessThan(1e6);
    expect(jester.it.pos.y).toBeLessThan(330);
  });

  it("a rival's demons bring no taps and no ring to the arena", () => {
    const s = battleState(3);
    const [one, two] = [[180, 500], [320, 500]].map(([x, y]) => Object.assign(makeDummy(place(s, "archer", "player", x, y)), { hp: 1e6, maxHp: 1e6 }));
    for (const [id, x] of [["pact_fiend", 240], ["pact_jester", 120], ["pact_soul", 360], ["pact_crawler", 300]] as const) Object.assign(place(s, id, "enemy", x, 330), { hp: 1e6, maxHp: 1e6 });
    let troubled = false;
    steps(s, 200, () => {
      troubled ||= !!(one.heldBy || two.heldBy || one.tiedTo || two.tiedTo);
      expect(tapFight(s.units)).toBe(false);
      expect(tappable(s.units)).toEqual([]);
    });
    expect(troubled).toBe(true);
  });

  it("the Fiend carries off one of several, and nobody of theirs ever lays hands on a boss, a rare or the mimic", () => {
    const { s, it: fiend } = alone("pact_fiend");
    for (const [who, x, y] of [["skeleton_archer", 360, 200], ["zombie_shambler", 140, 260]] as const) {
      const more = makeDummy(place(s, who, "enemy", x, y));
      more.hp = more.maxHp = 1e6;
    }
    let had = "";
    steps(s, 300, () => (had ||= s.units.find((u) => u.heldBy === fiend.uid)?.uid ?? ""));
    expect(had).not.toBe("");
    for (const id of ["pact_fiend", "pact_crawler", "pact_soul", "pact_spitter", "pact_jester"]) {
      for (const big of ["bloater", "dire_alpha"]) {
        const b = battleState(2);
        const one = place(b, id, "player", 240, 420);
        Object.assign(one, { hp: 1e6, maxHp: 1e6 });
        const boss = makeDummy(place(b, big, "enemy", 240, 260));
        const adds = [makeDummy(place(b, "zombie_shambler", "enemy", 100, 200)), makeDummy(place(b, "zombie_shambler", "enemy", 380, 200))];
        for (const u of [boss, ...adds]) u.hp = u.maxHp = 1e6;
        steps(b, 300, () => {
          expect(boss.heldBy ?? boss.tiedTo ?? boss.thrown, `${id} ${big}`).toBeUndefined();
          expect(boss.runTo).toBeUndefined();
        });
      }
    }
  });
});
