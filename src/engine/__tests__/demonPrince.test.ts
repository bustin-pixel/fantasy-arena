// The Fallen Prince (kits/rares/prince), his court (kits/princeCourt), the ring he duels in
// (engine/Duel), and what his father starts without once he has fallen (data/rift).
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { stepArrivals } from "@/engine/Arrivals";
import { inMark, marksOf } from "@/engine/BossMoves";
import { DUEL_ENDS, DUEL_R, HEAL_TICKS, KNEEL_SEC, SHADOW_STRIKES } from "@/engine/kits/rares/princeBeats";
import { COURT } from "@/engine/kits/rares/prince";
import { ringOn } from "@/engine/Duel";
import { sendAsRare } from "@/engine/kits/rares";
import { MatchController } from "@/engine/MatchController";
import { CROWN_TAKES, KING_ON_HIS_SON } from "@/data/rift";
import { DECKABLE_UNIT_IDS, RIFT_IDS } from "@/data/units";
import type { BossMoveId, Unit } from "@/types";
import { battleState, digest, place } from "./helpers";

const step = (s: SimState) => {
  stepArrivals(s);
  stepSimulation(s);
};
const until = (s: SimState, done: () => boolean, most = 900) => {
  let n = 0;
  while (!done() && n < most) {
    step(s);
    n++;
  }
  expect(done()).toBe(true);
  return n;
};
const prince = (s: SimState, x = 240, y = 230): Unit => {
  const b = place(s, "demon_prince", "enemy", x, y);
  sendAsRare(b, "elite");
  b.hp = b.maxHp = 50000;
  b.moveSpeed = 0;
  b.attackCooldown = 1e9;
  b.marks = [];
  return b;
};
/** Stands where it is put, and does nothing. */
const post = (s: SimState, x: number, y: number, id = "warrior"): Unit => {
  const u = place(s, id, "player", x, y);
  u.attackCooldown = u.abilityCooldown = 1e9;
  u.moveSpeed = 0.001;
  u.hp = u.maxHp = 100000;
  return u;
};
/** Goes for him, whatever stands in between, and one blow is enough for anybody. */
const hunts = (s: SimState, one: Unit, b: Unit, done: () => boolean) =>
  until(s, () => {
    one.moveSpeed = 200;
    one.damage = 1e7;
    one.effects = [];
    one.targetUid = b.uid;
    one.attackCooldown = Math.min(one.attackCooldown, 4);
    return done();
  }, 1500);
/** Until he makes this one (`others`: he may make what he likes until then). */
const makes = (s: SimState, b: Unit, id: BossMoveId) => until(s, () => b.bossMove?.id === id, 4000);
const court = (s: SimState, b: Unit, id?: string) => s.units.filter((u) => u.master === b.uid && u.state !== "dead" && (!id || u.defId === id));
const stunned = (u: Unit) => u.effects.some((e) => e.type === "stun");

describe("Kneel!", () => {
  it("stuns everybody, and one tap has each of them up again", () => {
    const s = battleState(5);
    const b = prince(s);
    const all = [post(s, 160, 420), post(s, 240, 420), post(s, 320, 420)];
    makes(s, b, "kneel");
    until(s, () => all.every(stunned), 60);
    s.pendingTaps.push(all[0].uid);
    step(s);
    step(s);
    expect(stunned(all[0])).toBe(false);
    expect(stunned(all[1])).toBe(true);
    const n = until(s, () => !stunned(all[1]), 200);
    expect(n).toBeGreaterThan(KNEEL_SEC * 20 - 6);
  });
});

describe("Father's Shadow", () => {
  it("shows the strip first, and strikes whoever is still in it", () => {
    const s = battleState(6);
    const b = prince(s);
    const [one, out] = [post(s, 300, 420), post(s, 120, 420)];
    makes(s, b, "fathers_shadow");
    const m = b.bossMove!.mark!;
    const [inside, beside] = inMark(m, one.pos) ? [one, out] : [out, one];
    expect(inMark(m, inside.pos)).toBe(true);
    const had = [inside.hp, beside.hp];
    until(s, () => b.bossMove!.t >= SHADOW_STRIKES - 1);
    expect(inside.hp).toBe(had[0]);
    until(s, () => inside.hp < had[0], 5);
    expect(beside.hp).toBe(had[1]);
  });
});

describe("Duel", () => {
  const dueling = () => {
    const s = battleState(7);
    const b = prince(s);
    const [one, two] = [post(s, 240, 300), post(s, 330, 420)];
    makes(s, b, "duel");
    until(s, () => ringOn(b.bossMove), 60);
    const inside = [one, two].find((u) => u.duels)!;
    return { s, b, inside, outside: inside === one ? two : one };
  };
  it("nobody but the one gets at him, and nobody else gets in", () => {
    const { s, b, inside, outside } = dueling();
    const c = b.bossMove!.caught!;
    outside.attackCooldown = 0;
    outside.moveSpeed = 90;
    outside.damage = 500;
    const had = b.hp;
    while (ringOn(b.bossMove)) {
      expect(outside.targetUid).not.toBe(b.uid);
      expect(inMark({ pos: c, r: DUEL_R - 8 }, outside.pos)).toBe(false);
      expect(inMark({ pos: c, r: DUEL_R + 2 }, inside.pos)).toBe(true);
      step(s);
    }
    expect(b.hp).toBe(had);
    step(s);
    // And then it is over for the one too.
    expect(inside.duels).toBeUndefined();
  });
  it("ends sooner if the one falls", () => {
    const { s, b, inside } = dueling();
    inside.hp = inside.maxHp = 1;
    until(s, () => inside.state === "dead", DUEL_ENDS);
    until(s, () => !ringOn(b.bossMove), 3);
  });
});

describe("Burning Step", () => {
  it("three times, with fire where he went", () => {
    const s = battleState(8);
    const b = prince(s);
    post(s, 140, 430);
    post(s, 340, 430);
    makes(s, b, "burning_step");
    const from = { ...b.pos };
    until(s, () => b.bossMove?.id !== "burning_step");
    expect(Math.hypot(b.pos.x - from.x, b.pos.y - from.y)).toBeGreaterThan(10);
    expect(s.fires?.length ?? 0).toBeGreaterThanOrEqual(5);
  });
});

describe("Torrent", () => {
  it("points first; whoever stays in the line burns", () => {
    const s = battleState(9);
    const b = prince(s);
    const one = post(s, 240, 440);
    makes(s, b, "torrent");
    const had = one.hp;
    expect(marksOf(s.units).some((m) => m.ownerUid === b.uid && m.to)).toBe(true);
    until(s, () => one.hp < had, 60);
    step(s);
    expect(one.effects.some((e) => e.type === "burn")).toBe(true);
  });
});

describe("the Blood Oath", () => {
  it("he cannot die while she lives; without her he can", () => {
    const s = battleState(10);
    const b = prince(s);
    const one = post(s, 240, 296);
    b.hp = b.maxHp * 0.7;
    makes(s, b, "blood_oath");
    until(s, () => court(s, b, "blood_priestess").length === 1, 200);
    hunts(s, one, b, () => b.hp <= 1);
    for (let i = 0; i < 10; i++) step(s);
    expect(b.state).not.toBe("dead");
    const nun = court(s, b, "blood_priestess")[0];
    hunts(s, one, nun, () => nun.state === "dead");
    hunts(s, one, b, () => b.state === "dead");
  });
  it("she sends him blood, and is worth so much of his life herself", () => {
    const s = battleState(11);
    const b = prince(s);
    post(s, 240, 520);
    b.hp = b.maxHp * 0.5;
    until(s, () => court(s, b, "blood_priestess").length === 1, 900);
    const nun = court(s, b, "blood_priestess")[0];
    expect(nun.maxHp).toBe(Math.round(b.maxHp * COURT.blood_priestess.life));
    until(s, () => nun.bossMove?.id === "blood_heal", 400);
    const had = b.hp;
    for (let i = 0; i < HEAL_TICKS; i++) step(s);
    expect(b.hp).toBeGreaterThan(had);
    expect(b.hp - had).toBeLessThan(b.maxHp * 0.04);
  });
});

describe("his court", () => {
  it("a crown makes one of them twice what it was; a stabbed one heals him, once", () => {
    const s = battleState(12);
    const b = prince(s);
    post(s, 240, 480);
    s.clockTicks = 1e6;
    b.hp = b.maxHp * 0.95;
    until(s, () => s.units.some((u) => u.crowned), 6000);
    const one = s.units.find((u) => u.crowned)!;
    expect(one.bulk).toBe(2);
    expect(one.maxHp).toBe(2 * Math.round(b.maxHp * COURT[one.defId as keyof typeof COURT].life));
    until(s, () => {
      b.hp = Math.min(b.hp, b.maxHp * 0.6);
      return b.bossMove?.id === "sacrifice";
    }, 6000);
    const [prey, had] = [s.units.find((u) => u.uid === b.bossMove!.preyUid)!, b.hp];
    // (He strides up to it; he does not shove it along in front of him.)
    const stood = { ...prey.pos };
    until(s, () => prey.state === "dead", 60);
    expect(Math.hypot(prey.pos.x - stood.x, prey.pos.y - stood.y)).toBeLessThan(2);
    expect(b.hp).toBeGreaterThan(had);
    expect(b.rare!.fury).toBeGreaterThan(0);
  });
  it("none of them stays when he falls", () => {
    const s = battleState(13);
    const b = prince(s);
    post(s, 240, 480);
    until(s, () => court(s, b).length > 1, 3000);
    const one = post(s, 240, 300);
    // (Before he has sworn: she is not here.)
    expect(court(s, b, "blood_priestess").length).toBe(0);
    hunts(s, one, b, () => {
      b.hp = Math.min(b.hp, 1);
      return b.state === "dead";
    });
    until(s, () => court(s, b).length === 0, 60);
  });
});

describe("the rift", () => {
  it("nobody plays him or them", () => {
    for (const id of ["demon_prince", "blood_priestess", "shield_bearer", "blood_bat", "court_jester"]) {
      expect(RIFT_IDS).toContain(id);
      expect(DECKABLE_UNIT_IDS).not.toContain(id);
    }
  });
  const DECK = ["knight", "healer", "archer", "mage"];
  const enter = (opts: Partial<ConstructorParameters<typeof MatchController>[3]>) => {
    const mc = new MatchController(11, DECK, [], { mode: "depths", dungeonId: "rift", floor: 1, isBoss: true, tier: "elite", unitLevels: Object.fromEntries(DECK.map((id) => [id, 88])), ...opts });
    DECK.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
    return mc;
  };
  const meets = (mc: MatchController, id: string): { unit: Unit; says?: string } => {
    let says: string | undefined;
    for (let t = 0; t < 1200; t++) {
      mc.tick();
      says ??= mc.state.waveBanner?.says;
      const unit = mc.state.units.find((u) => u.defId === id);
      if (unit) return { unit, says };
    }
    throw new Error(id + " never came");
  };
  it("he waits in the hall before the throne, alone, and the floor is won when he falls", () => {
    const mc = enter({ isBoss: false, encounter: "rare_spawn" });
    const { unit } = meets(mc, "demon_prince");
    expect(unit.rare).toBeDefined();
    for (const u of mc.state.units) if (u.team === "player") u.hp = u.maxHp = 1e6;
    unit.hp = 1;
    unit.marks = [];
    for (let t = 0; t < 900 && mc.phase !== "victory"; t++) mc.tick();
    expect(mc.phase).toBe("victory");
  });
  it("same seed, same fight", () => {
    const run = () => {
      const s = battleState(14);
      const b = place(s, "demon_prince", "enemy", 240, 230);
      sendAsRare(b, "elite");
      b.hp = b.maxHp = 9000;
      ["knight", "healer", "archer", "mage"].forEach((id, i) => {
        const u = place(s, id, "player", 150 + i * 60, 470);
        u.hp = u.maxHp = 4000;
        u.damage *= 6;
      });
      for (let i = 0; i < 1400; i++) step(s);
      return digest(s);
    };
    expect(run()).toEqual(run());
  });
  it("his father starts without a quarter of his life, and has a word to say", () => {
    const [plain, robbed] = [meets(enter({ suppressQuestRare: false }), "demon_king"), meets(enter({ suppressQuestRare: true }), "demon_king")];
    expect(plain.unit.hp).toBe(plain.unit.maxHp);
    expect(plain.says).toBeUndefined();
    expect(robbed.unit.maxHp).toBe(plain.unit.maxHp);
    expect(robbed.unit.hp).toBe(Math.round(plain.unit.maxHp * (1 - CROWN_TAKES)));
    expect(robbed.unit.marks!.length).toBeLessThan(plain.unit.marks!.length);
    expect(robbed.says).toBe(KING_ON_HIS_SON);
  });
});
