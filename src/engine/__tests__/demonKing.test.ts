// The Fallen King (kits/demonKing), whom he turns (engine/Turned), whom he brands, and the
// demons he calls (kits/demons, kits/wingedFiend). He is in no dungeon yet: data/rift.
import { describe, expect, it } from "vitest";
import { stepSimulation, type SimState } from "@/engine/CombatSystem";
import { stepArrivals } from "@/engine/Arrivals";
import { inMark, isAirborne, marksOf, NOTICE } from "@/engine/BossMoves";
import { gripOn, tapUse, TAPS_TO_FREE } from "@/engine/Taps";
import { applyEffect, makeEffect } from "@/engine/StatusEffectSystem";
import { itsOwn } from "@/engine/Turned";
import { MatchController } from "@/engine/MatchController";
import { MOST_DEMONS } from "@/engine/kits/demonKing";
import { BRANDS, BRAND_BURNS, BRAND_R, BRAND_TICKS, CALLS, CARRIES, DIVES, DIVE_TICKS, TURNED_TICKS, WHISPERS } from "@/engine/kits/demonKingBeats";
import { DUNGEON_IDS, getDungeon } from "@/data/dungeons";
import { SLAYER_MONSTER_IDS, DECKABLE_UNIT_IDS, RIFT_IDS } from "@/data/units";
import type { BossMoveId, Unit } from "@/types";
import { dist } from "@/utils/math";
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
const king = (s: SimState): Unit => {
  const b = place(s, "demon_king", "enemy", 240, 214);
  b.hp = b.maxHp = 50000;
  b.moveSpeed = 0;
  b.damage = 40;
  b.attackCooldown = 1e9;
  b.abilityCooldown = 0;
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
/** Next he makes this one. */
const next = (b: Unit, move: BossMoveId) => {
  b.abilityCooldown = 0;
  b.marks = [{ at: 1, move }];
};
const demons = (s: SimState) => s.units.filter((u) => u.master && u.state !== "dead");

describe("Whisper", () => {
  const turned = () => {
    const s = battleState(3);
    const b = king(s);
    const strong = post(s, 200, 420, "berserker");
    const other = post(s, 260, 420);
    next(b, "whisper");
    until(s, () => !!b.bossMove);
    until(s, () => !!strong.turned || !!other.turned);
    const [one, friend] = strong.turned ? [strong, other] : [other, strong];
    return { s, b, one, friend };
  };

  it("turns one of them on its own, for so long and no longer", () => {
    const { s, b, one, friend } = turned();
    expect(b.bossMove!.t).toBe(WHISPERS + 1);
    one.attackCooldown = 0;
    one.damage = 100;
    const had = friend.hp;
    const n = until(s, () => !one.turned);
    expect(n).toBeGreaterThanOrEqual(TURNED_TICKS - 1);
    expect(n).toBeLessThanOrEqual(TURNED_TICKS + 1);
    expect(friend.hp).toBeLessThan(had);
    // It stayed on its own side all along.
    expect(one.team).toBe("player");
  });

  it("nobody goes for whoever is turned, and it is tapped awake", () => {
    const { s, b, one } = turned();
    b.marks = undefined;
    b.abilityCooldown = 1e9;
    until(s, () => !b.bossMove);
    b.targetUid = one.uid;
    step(s);
    expect(b.targetUid).not.toBe(one.uid);
    expect(gripOn(one, new Map(s.units.map((u) => [u.uid, u])))?.kind).toBe("turned");
    for (let i = 0; i < TAPS_TO_FREE; i++) {
      s.pendingTaps.push(one.uid);
      step(s);
    }
    expect(one.turned).toBeUndefined();
  });

  it("has nobody to turn when there is only one left", () => {
    const s = battleState(4);
    const b = king(s);
    const only = post(s, 240, 420);
    next(b, "whisper");
    until(s, () => !!b.bossMove);
    expect(b.bossMove!.id).not.toBe("whisper");
    expect(itsOwn(only, s.units)).toHaveLength(0);
  });

  it("is over when he falls", () => {
    const { s, b, one } = turned();
    b.marks = undefined;
    b.hp = 1;
    const friend = s.units.find((u) => u.team === "player" && u !== one)!;
    friend.damage = 50;
    friend.attackCooldown = 0;
    friend.pos = { x: b.pos.x, y: b.pos.y + 60 };
    until(s, () => b.state === "dead");
    step(s);
    expect(one.turned).toBeUndefined();
  });
});

describe("The Brand", () => {
  const branded = () => {
    const s = battleState(5);
    const b = king(s);
    const band = [post(s, 200, 430), post(s, 240, 440), post(s, 280, 430)];
    next(b, "brand");
    until(s, () => !!b.demon?.brand);
    b.marks = undefined;
    b.abilityCooldown = 1e9;
    const one = band.find((u) => u.branded)!;
    return { s, b, band, one };
  };

  it("goes about with whoever wears it, and goes off after four seconds", () => {
    const { s, b, band, one } = branded();
    expect(b.bossMove!.t).toBe(BRANDS + 1);
    one.pos = { x: 60, y: 600 };
    step(s);
    const mark = marksOf(s.units).find((m) => m.kind === "brand")!;
    expect(dist(mark.pos, one.pos)).toBeLessThan(0.01);
    expect(mark.follows).toBe(one.uid);
    one.pos = { x: 248, y: 440 };
    const had = band.map((u) => u.hp);
    const n = until(s, () => !b.demon!.brand);
    expect(n).toBe(BRAND_BURNS - 1);
    // Itself a little, and whoever is near a lot.
    const lost = (u: Unit): number => had[band.indexOf(u)] - u.hp;
    expect(lost(one)).toBeGreaterThan(0);
    expect(Math.max(...band.filter((u) => u !== one).map(lost))).toBeGreaterThan(lost(one) * 2);
    expect(one.branded).toBeUndefined();
    expect(BRAND_TICKS).toBeLessThan(BRAND_BURNS);
  });

  it("tapped, it carries the mark clear of the others", () => {
    const { s, b, band, one } = branded();
    one.moveSpeed = 90;
    expect(tapUse(one, marksOf(s.units), new Map(s.units.map((u) => [u.uid, u])))).toBe("leap");
    s.pendingTaps.push(one.uid);
    step(s);
    expect(one.thrown?.leap).toBe(true);
    // Once is enough.
    expect(tapUse(one, marksOf(s.units), new Map(s.units.map((u) => [u.uid, u])))).toBeNull();
    const rest = band.filter((u) => u !== one);
    const had = rest.map((u) => u.hp);
    until(s, () => !b.demon!.brand);
    for (const u of rest) expect(inMark({ pos: one.pos, r: BRAND_R }, u.pos)).toBe(false);
    rest.forEach((u, i) => expect(u.hp).toBe(had[i]));
    expect(one.post).toBeUndefined();
  });

  it("whoever stands next to it does not see it before a finger can", () => {
    const { s } = branded();
    const m = marksOf(s.units).find((k) => k.kind === "brand")!;
    expect(m.notice).toBeGreaterThan(NOTICE.elite * 2);
  });
});

describe("his demons", () => {
  it("come when he roars, never more than the floor holds, and go out with him", () => {
    const s = battleState(6);
    const b = king(s);
    post(s, 200, 560);
    post(s, 280, 560);
    for (const id of ["calls_hounds", "calls_imps", "calls_fiend"] as const) {
      next(b, id);
      until(s, () => b.bossMove?.id === id && b.bossMove.t > CALLS);
      until(s, () => !b.bossMove);
    }
    until(s, () => s.arrivals.length === 0);
    expect(demons(s).map((u) => u.defId).sort()).toEqual([...Array(3).fill("hellhound"), ...Array(4).fill("rift_imp"), "winged_fiend"].sort());
    expect(demons(s)).toHaveLength(MOST_DEMONS);
    // There is no room for more.
    next(b, "calls_hounds");
    for (let i = 0; i < 200; i++) {
      step(s);
      expect(demons(s).length).toBeLessThanOrEqual(MOST_DEMONS);
    }
    b.marks = undefined;
    b.hp = 1;
    const u = s.units.find((o) => o.team === "player")!;
    u.pos = { x: b.pos.x, y: b.pos.y + 60 };
    u.targetUid = b.uid;
    u.hunts = b.uid;
    u.damage = 50;
    u.attackCooldown = 0;
    until(s, () => b.state === "dead");
    until(s, () => demons(s).length === 0, 3);
    // Nobody struck them down: no number stands over them.
    expect(s.floatingTexts.filter((t) => t.kind === "damage" && Number(t.value) < -1500)).toEqual([]);
  });

  it("a hound runs past the front line at the healer, but a Taunt turns it round", () => {
    const s = battleState(7);
    const b = king(s);
    b.abilityCooldown = 1e9;
    const front = post(s, 240, 360, "knight");
    const healer = post(s, 240, 600, "healer");
    const hound = place(s, "hellhound", "enemy", 240, 300);
    hound.master = b.uid;
    step(s);
    step(s);
    expect(hound.targetUid).toBe(healer.uid);
    hound.tauntedByUid = front.uid;
    applyEffect(hound, makeEffect("taunt", { source: front.uid, durationSec: 3 }));
    step(s);
    expect(hound.targetUid).toBe(front.uid);
  });
});

describe("Carry Off", () => {
  const caught = () => {
    const s = battleState(8);
    const b = king(s);
    b.abilityCooldown = 1e9;
    const band = [post(s, 200, 520, "archer"), post(s, 300, 480)];
    const f = place(s, "winged_fiend", "enemy", 240, 300);
    f.hp = f.maxHp = 3000;
    f.master = b.uid;
    f.abilityCooldown = 0;
    until(s, () => !!f.bossMove?.preyUid);
    return { s, f, prey: band.find((u) => u.uid === f.bossMove!.preyUid)!, band };
  };

  it("dives on somebody, flies off with it, and lets it fall", () => {
    const { s, f, prey } = caught();
    expect(f.bossMove!.t).toBe(DIVES + DIVE_TICKS);
    expect(prey.heldBy).toBe(f.uid);
    expect(isAirborne(f)).toBe(true);
    const from = { ...prey.pos };
    const had = prey.hp;
    const n = until(s, () => !prey.heldBy);
    expect(n).toBe(CARRIES);
    expect(dist(from, prey.pos)).toBeGreaterThan(20);
    expect(prey.hp).toBeLessThan(had);
    until(s, () => !f.bossMove);
    until(s, () => !prey.thrown);
  });

  it("is torn loose by taps, and by blows", () => {
    const one = caught();
    const had = one.prey.hp;
    for (let i = 0; i < TAPS_TO_FREE + 1; i++) {
      one.s.pendingTaps.push(one.prey.uid);
      step(one.s);
    }
    expect(one.prey.heldBy).toBeUndefined();
    expect(one.prey.hp).toBe(had);
    const two = caught();
    two.f.hp -= two.f.maxHp * 0.31;
    step(two.s);
    expect(two.prey.heldBy).toBeUndefined();
  });

  it("struck down in the air it lets go", () => {
    const { s, f, prey, band } = caught();
    f.hp = 1;
    const u = band.find((o) => o !== prey)!;
    u.range = 900;
    u.damage = 50;
    u.targetUid = f.uid;
    u.hunts = f.uid;
    u.attackCooldown = 0;
    until(s, () => f.state === "dead");
    expect(prey.heldBy).toBeUndefined();
  });
});

describe("the rift", () => {
  it("is nowhere in the game yet, and can be played", () => {
    expect(DUNGEON_IDS).not.toContain("rift");
    for (const id of RIFT_IDS) {
      expect(DECKABLE_UNIT_IDS).not.toContain(id);
      expect(SLAYER_MONSTER_IDS.has(id)).toBe(false);
    }
    expect(getDungeon("rift").levels.elite).toBe(85);
    const deck = ["knight", "fire_mage", "berserker", "healer"];
    const play = () => {
      const mc = new MatchController(11, deck, [], { mode: "depths", dungeonId: "rift", floor: 1, isBoss: true, tier: "elite", unitLevels: Object.fromEntries(deck.map((id) => [id, 88])) });
      deck.forEach((id, i) => mc.deploy("player", id, { x: 90 + i * 100, y: 620 }));
      const seen = new Set<string>();
      for (let t = 0; t < 6000 && !["victory", "defeat", "draw"].includes(mc.phase); t++) {
        mc.tick();
        const k = mc.state.units.find((u) => u.defId === "demon_king");
        if (k?.bossMove) seen.add(k.bossMove.id);
      }
      return { mc, seen };
    };
    const [a, b] = [play(), play()];
    expect(a.seen.size).toBeGreaterThanOrEqual(3);
    expect(digest(a.mc.state)).toBe(digest(b.mc.state));
  });
});
