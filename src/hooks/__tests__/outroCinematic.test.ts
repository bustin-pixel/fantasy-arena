// ============================================================================
// Outro cinematic specs — the post-victory gather, tested headlessly.
//
// This is a pure lerper (deliberately NOT MovementSystem), so the property that
// matters is assertable without a canvas: NOBODY TELEPORTS. A hero must never
// move further in one step than a step's worth of walking.
//
// That's the bug these pin. `finish()` snaps everyone to their exact slot, so
// any hero who stopped short of their mark popped that distance the moment the
// slowest one landed — the whole band hitching into place together. The arrive
// deadzone is what left them short.
// ============================================================================

import { describe, expect, it } from "vitest";
import { dismissSummons, OutroCinematic, settleField, warband } from "@/hooks/OutroCinematic";
import { LAST_DOWN_MS } from "@/hooks/ceremony";
import { battleState, place } from "@/engine/__tests__/helpers";

const WALK_SPEED = 120; // field px/s — mirrors OutroCinematic's constant
const FRAME = 16; // ms, ~60fps
/** The furthest a hero can legitimately travel in one frame, plus a hair for
 *  floating-point slop. Anything beyond this is a snap, not a walk. */
const MAX_STEP = (WALK_SPEED * FRAME) / 1000 + 0.01;

/** A scene with a warband scattered far from the chest, so they all have a real
 *  walk ahead of them and arrive at DIFFERENT times (the case that pops). */
function scene() {
  const s = battleState(1);
  place(s, "knight", "player", 60, 700);
  place(s, "archer", "player", 420, 690);
  place(s, "warrior", "player", 240, 710);
  place(s, "mage", "player", 100, 660);
  return s;
}

/** Drive the gather to completion, returning the largest single-frame jump any
 *  hero made. */
function largestJump(run: (o: OutroCinematic) => void): number {
  const s = scene();
  const outro = new OutroCinematic(s);
  const players = s.units.filter((u) => u.team === "player");
  run(outro);

  let worst = 0;
  let settled = false;
  for (let i = 0; i < 600 && !settled; i++) {
    const before = players.map((u) => ({ x: u.pos.x, y: u.pos.y }));
    outro.step(FRAME);
    players.forEach((u, j) => {
      const d = Math.hypot(u.pos.x - before[j].x, u.pos.y - before[j].y);
      if (d > worst) worst = d;
    });
    // Settled once nobody is moving any more.
    settled = players.every(
      (u, j) => u.pos.x === before[j].x && u.pos.y === before[j].y
    );
  }
  return worst;
}

describe("the gather never teleports anyone", () => {
  it("walking to the reward chest: every frame is a step, not a snap", () => {
    const worst = largestJump((o) => o.gatherAtChest("wooden", () => {}));
    expect(worst).toBeLessThanOrEqual(MAX_STEP);
  });

  it("walking to the campfire: same", () => {
    const worst = largestJump((o) => o.gatherAtCamp(() => {}));
    expect(worst).toBeLessThanOrEqual(MAX_STEP);
  });

  it("the band actually arrives (the gather settles and calls back)", () => {
    const s = scene();
    const outro = new OutroCinematic(s);
    let settled = false;
    outro.gatherAtChest("wooden", () => {
      settled = true;
    });
    for (let i = 0; i < 600 && !settled; i++) outro.step(FRAME);
    expect(settled).toBe(true);
  });

  it("an explicit finish() is still allowed to snap", () => {
    // finish() is the deliberate escape hatch — it SHOULD place everyone at
    // once. The specs above prove the normal walk never reaches it mid-stride.
    const s = scene();
    const outro = new OutroCinematic(s);
    let settled = false;
    outro.gatherAtChest("wooden", () => {
      settled = true;
    });
    outro.finish();
    expect(settled).toBe(true);
  });
});

// Pixel sprites have eight facings, and in a fight they look at their target. On
// a victory walk that target is a corpse (or nothing), so the band used to spin
// as it passed the body, or walk sideways locked facing up-field. The scene says
// where everyone looks instead.
describe("the band faces the way it walks", () => {
  const [S, , E, , N, , W] = [0, 1, 2, 3, 4, 5, 6]; // index into DIRS

  /** Every facing each hero shows from the first frame to the last. */
  function facingsDuring(run: (o: OutroCinematic, done: () => void) => void) {
    const s = scene();
    // The stale target that caused it: a dead enemy in the middle of the field.
    const foe = place(s, "skeleton", "enemy", 240, 300);
    foe.state = "dead";
    const players = s.units.filter((u) => u.team === "player");
    for (const u of players) u.targetUid = foe.uid;
    const outro = new OutroCinematic(s);
    const seen = players.map(() => new Set<number | undefined>());
    let done = false;
    run(outro, () => (done = true));
    for (let i = 0; i < 600 && !done; i++) {
      players.forEach((u, j) => seen[j].add(outro.facings().get(u.uid)));
      outro.step(FRAME);
    }
    expect(done).toBe(true);
    return { outro, players, seen };
  }

  it.each([
    ["up", N],
    ["left", W],
    ["right", E],
  ] as const)("walking off %s holds one facing the whole way", (dir, facing) => {
    const { outro, players, seen } = facingsDuring((o, done) => o.walkOff(dir, done));
    for (const s of seen) expect([...s]).toEqual([facing]);
    for (const u of players) expect(outro.facings().get(u.uid)).toBe(facing);
  });

  it("walking off after the campfire drops the look at the fire", () => {
    const s = scene();
    const outro = new OutroCinematic(s);
    let settled = false;
    outro.gatherAtCamp(() => (settled = true));
    for (let i = 0; i < 600 && !settled; i++) outro.step(FRAME);
    outro.walkOff("left", () => {});
    outro.step(FRAME);
    for (const u of s.units) expect(outro.facings().get(u.uid)).toBe(W);
  });

  it("settles looking at the chest", () => {
    const { outro, players } = facingsDuring((o, done) => o.gatherAtChest("wooden", done));
    for (const u of players) {
      // They stand in an arc south of it, so it is up-field of every one of them.
      const f = outro.facings().get(u.uid)!;
      expect([N - 2, N - 1, N, N + 1, N + 2]).toContain(f);
      expect(f).not.toBe(S);
    }
  });

  it("marches in from the bottom edge facing up-field", () => {
    const { seen } = facingsDuring((o, done) => o.walkIn(done));
    for (const s of seen) expect([...s]).toEqual([N]);
  });

  it("leaves the boss brace alone: they back away watching the entrance", () => {
    const s = scene();
    const outro = new OutroCinematic(s);
    outro.braceToRow(s.units.map((u, i) => ({ uid: u.uid, pos: { x: 100 + i * 80, y: 400 } })), () => {});
    outro.step(FRAME);
    expect(outro.facings().size).toBe(0);
  });
});

describe("whoever was won in the room", () => {
  it("goes ahead to the keep: out at the bottom, while the band takes its path", () => {
    const s = scene();
    const won = place(s, "seraph", "player", 200, 400);
    won.survivor = true;
    const outro = new OutroCinematic(s);
    let out = false;
    outro.walkOff("up", () => (out = true));
    for (let i = 0; i < 900 && !out; i++) outro.step(FRAME);
    expect(out).toBe(true);
    expect(won.pos.y).toBeGreaterThan(720);
    for (const u of s.units.filter((o) => o !== won)) expect(u.pos.y, u.defId).toBeLessThan(0);
  });
});

describe("settleField — between the last blow and what comes next", () => {
  it("the numbers run out, shots are gone, and the standing end their swing at ease", () => {
    const s = scene();
    const [knight, archer, warrior] = s.units;
    knight.animState = "attacking";
    knight.attackCooldown = 30;
    archer.animState = "moving";
    warrior.state = "dead";
    s.floatingTexts.push({ id: "n", pos: { x: 0, y: 0 }, value: "-9", kind: "damage", life: 10, maxLife: 20 });
    settleField(s, 100, 100);
    expect(knight.animState).toBe("attacking");
    expect(knight.attackCooldown).toBe(28);
    expect(archer.animState).toBe("idle");
    expect(s.floatingTexts).toHaveLength(1);
    for (let t = 200; t <= 1000; t += 100) settleField(s, 100, t);
    expect(knight.animState).toBe("idle");
    expect(s.floatingTexts).toHaveLength(0);
    expect(warrior.state).toBe("dead");
  });
});

// A room won with a Necromancer, a Druid and an Engineer used to end in a crowd:
// whoever they had summoned walked to the chest too, and the ones that had
// fallen in the fight were picked back up with the band.
describe("the summons of a room that is won", () => {
  const field = () => {
    const s = battleState(1);
    const necro = place(s, "necromancer", "player", 240, 600);
    const summon = (id: string, x: number, dead = false) => {
      const u = place(s, id, "player", x, 500);
      u.spawnedBy = necro.uid;
      if (dead) u.state = "dead";
      return u;
    };
    return { s, necro, knight: place(s, "knight", "player", 100, 600), summon };
  };

  it("fade and are off the field before the chest or the card shows", () => {
    const { s, necro, knight, summon } = field();
    const alive = summon("skeleton", 200);
    summon("wolf", 260, true);
    expect(dismissSummons(s, 0)?.get(alive.uid)).toBe(1);
    const half = dismissSummons(s, 450);
    expect(half?.get(alive.uid)).toBeCloseTo(0.5);
    expect(half?.size).toBe(1); // the fallen fade by themselves
    expect(half?.has(necro.uid) || half?.has(knight.uid)).toBe(false);
    expect(dismissSummons(s, LAST_DOWN_MS)).toBeNull();
    expect(s.units).not.toContain(alive);
    expect(s.units).toEqual(expect.arrayContaining([necro, knight]));
  });

  it.each(["gatherAtChest", "gatherAtCamp"] as const)("%s: nobody but the band comes, and no fallen summon gets up", (how) => {
    const { s, necro, knight, summon } = field();
    const alive = summon("skeleton", 200);
    const fallen = summon("wolf", 260, true);
    knight.state = "dead";
    const outro = new OutroCinematic(s);
    if (how === "gatherAtChest") outro.gatherAtChest("wooden", () => {});
    else outro.gatherAtCamp(() => {});
    outro.step(FRAME);
    expect(s.units).not.toContain(alive);
    expect(fallen.state).toBe("dead");
    expect([...outro.facings().keys()].sort()).toEqual([necro.uid, knight.uid].sort());
    expect(knight.state).not.toBe("dead");
  });

  it("the Slime Knight that came back is one of the band; his old bodies and his blobs are not", () => {
    const { s, necro, knight, summon } = field();
    const first = place(s, "slime_knight", "player", 300, 600);
    first.state = "dead";
    const second = summon("slime_knight", 310, true);
    const now = summon("slime_knight", 320);
    const blob = summon("slime_squire", 330);
    expect(warband(s.units)).toEqual([necro, knight, now]);
    dismissSummons(s, LAST_DOWN_MS);
    expect(s.units).toContain(now);
    expect(s.units).not.toContain(blob);
    // Fallen for good, or still in pieces: he gets up where he last fell.
    now.state = "dead";
    expect(warband(s.units)).toEqual([necro, knight, now]);
    expect([first.state, second.state]).toEqual(["dead", "dead"]);
  });
});

// A boss or the mimic can die with somebody in the air or in its grip: the fight stops at
// that tick, and they used to hang there, and went on hanging as the band walked away.
describe("whoever is in the air when the fight ends comes down", () => {
  const caught = () => {
    const s = battleState(1);
    const [flies, held] = [place(s, "knight", "player", 240, 400), place(s, "archer", "player", 200, 400)];
    flies.thrown = { from: { x: 240, y: 400 }, to: { x: 300, y: 440 }, t: 3, ticks: 11, high: 34 };
    held.heldBy = "gone";
    return { s, flies, held };
  };

  it("frame by frame, without a jump", () => {
    const { s, flies } = caught();
    let worst = 0;
    for (let ms = FRAME; ms < 700; ms += FRAME) {
      const was = { ...flies.pos };
      settleField(s, FRAME, ms);
      if (ms > FRAME) worst = Math.max(worst, Math.hypot(flies.pos.x - was.x, flies.pos.y - was.y));
    }
    expect(flies.thrown).toBeUndefined();
    expect(flies.pos).toEqual({ x: 300, y: 440 });
    expect(worst).toBeLessThan(3);
  });

  it("and is free to walk with the others", () => {
    const { s, flies, held } = caught();
    new OutroCinematic(s).gatherAtChest("wooden", () => {});
    expect(flies.thrown).toBeUndefined();
    expect(flies.pos).toEqual({ x: 300, y: 440 });
    expect(held.heldBy).toBeUndefined();
  });
});
