// ============================================================================
// The ten who are born Legendary, each in the middle of it with the rare one of its
// dungeon (data/feuds). They have been at it for a while, and do not stop because
// somebody walks in: they go on through the talk and through the count, and then the
// fight takes over from there.
// ============================================================================

import type { Unit, Vec2 } from "@/types";
import { FEUDS, type Feud } from "@/data/feuds";
import type { SceneLine } from "@/data/survivors";
import { clock } from "@/engine/Clock";
import type { Prop, SceneShow } from "@/engine/SceneFx";
import { shakeRoom, strikeForShow } from "@/engine/MotionFx";
import { makeEffect } from "@/engine/StatusEffectSystem";
import { showUnit } from "@/entities/createUnit";
import { playSfx } from "@/audio/sfx";
import { TICK_MS } from "@/utils/constants";
import { warband } from "./OutroCinematic";
import { pose, TalkScene, type Stage } from "./TalkScene";

type Cue = NonNullable<SceneLine["cue"]>;
const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));
const mix = (a: Vec2, b: Vec2, p: number): Vec2 => ({ x: a.x + (b.x - a.x) * p, y: a.y + (b.y - a.y) * p });
const LIGHT = "#fcd34d";
const DARK = "#7c3aed";

interface Cast {
  stage: Stage;
  them: Unit;
  foe: Unit;
  rest: Unit[];
  lines: readonly SceneLine[];
  onOver: () => void;
}

/** The two of them, and the warband comes in on it. */
abstract class Feuding extends TalkScene {
  protected readonly them: Unit;
  protected readonly foe: Unit;
  private readonly hides: [Unit, Unit["effects"]][];
  /** (The scene's own clock starts again when the talking is over.) */
  protected total = 0;
  private done = false;

  /** The band stops short of it: between them there is room for what is said, so that the two can be seen all the time. */
  private static readonly ROW: readonly Vec2[] = [{ x: 104, y: 432 }, { x: 196, y: 446 }, { x: 288, y: 446 }, { x: 380, y: 432 }];
  constructor({ stage, them, foe, rest, lines, onOver }: Cast) {
    super(stage, [them, ...rest, foe], lines, true, onOver);
    this.them = them;
    this.foe = foe;
    // (Whoever hides by nature is to be seen while there is talk.)
    this.hides = [them, foe].map((u) => [u, u.effects.filter((e) => e.type === "stealth")]);
    for (const u of [them, foe]) u.effects = u.effects.filter((e) => e.type !== "stealth");
    this.faces();
    this.walkIn(rest, rest.map((_, i) => Feuding.ROW[i % 4]));
  }
  protected sees(who: Unit): boolean {
    return who !== this.foe;
  }
  /** Nobody speaks before there has been something to see. */
  protected readonly seen: number = 1500;
  protected begins(): boolean {
    return this.there() && this.clock > this.seen;
  }
  step(dt: number): void {
    this.total += dt;
    super.step(dt);
  }
  protected moves(_dt: number): void {
    this.faces();
  }
  protected faces(): void {
    for (const [u, o] of [[this.them, this.foe], [this.foe, this.them]]) if (this.atIt.has(u)) this.look(u, o.pos);
  }
  /** At it, until the fight is the warband's too. */
  protected fights(u: Unit, every: number, first: number): void {
    this.atIt.add(u);
    this.stays(u); // (Nobody waits for it to get anywhere.)
    this.strike(u, every, first, Infinity);
  }
  /** Has stopped, and listens. */
  protected rests(u: Unit): void {
    this.atIt.delete(u);
    this.stops(u);
  }
  /** It is seen to have been struck, and no more than that. */
  protected hit(u: Unit, by: Unit): void {
    strikeForShow(u, by, clock());
  }
  protected other(u: Unit): Unit {
    return u === this.them ? this.foe : this.them;
  }
  /** What a line should have done happens once, whoever says it, or when all has been said. */
  protected abstract turns(): void;
  protected cue(_cue: Cue): void {
    this.once();
  }
  protected once(): void {
    if (this.done) return;
    this.done = true;
    this.turns();
  }
  protected closes(): void {
    this.once();
    for (const [u, e] of this.hides) u.effects.push(...e);
  }
}

/** The Depths: he is in there. Every blow of his can be seen from the outside. */
class FromTheInside extends Feuding {
  private out = false;
  constructor(cast: Cast) {
    super(cast);
    const { them, foe } = this;
    them.pos = { ...foe.pos };
    them.heldBy = foe.uid;
    foe.bossMove = { id: "swallow", t: 90, ticks: 1e6, stopBefore: 0, from: { ...foe.pos }, aim: { x: foe.pos.x, y: foe.pos.y + 60 }, preyUid: them.uid, caughtAt: 20 };
    this.fights(them, 1500, 700);
  }
  protected struck(u: Unit): void {
    if (u === this.them) {
      this.hit(this.foe, u);
      if (!this.out) playSfx("slimeSquish", 0.7);
    } else this.hit(this.them, u);
  }
  protected faces(): void {
    super.faces();
    this.look(this.foe, { x: this.foe.pos.x, y: this.foe.pos.y + 60 });
  }
  protected moves(dt: number): void {
    const { foe, them } = this;
    if (foe.bossMove) foe.bossMove.t += dt / TICK_MS;
    if (!this.out) them.pos = { ...foe.pos };
    super.moves(dt);
  }
  protected mouth(u: Unit): Vec2 {
    return u === this.them && !this.out ? { ...this.foe.pos } : super.mouth(u);
  }
  protected sees(who: Unit): boolean {
    return super.sees(who) && (who !== this.them || this.out);
  }
  protected high(u: Unit) {
    return super.high(u === this.them ? this.foe : u);
  }
  protected turns(): void {
    const { foe, them } = this;
    this.out = true;
    this.rests(them);
    foe.bossMove!.over = { t: foe.bossMove!.t, how: "flung" };
    them.heldBy = undefined;
    const to = this.marks.get(them)!;
    them.pos = mix(foe.pos, to, 0.3);
    them.thrown = { from: { ...them.pos }, to: { ...to }, t: 0, ticks: 11 };
    playSfx("splatter");
    shakeRoom(clock(), 4);
    this.in(620, () => (foe.bossMove = undefined));
    this.in(700, () => this.fights(foe, 1500, 500));
    this.hold(1100);
  }
}

/** The Bonefields: both pull at the same dead, and the dead go to and fro. */
class TugOfWar extends Feuding {
  private static readonly PULLS = 1250;
  private down = false;
  constructor(cast: Cast) {
    super(cast);
    const { them, foe } = this;
    for (const [i, p] of [0.3, 0.44, 0.58, 0.72].entries()) {
      const at = mix(them.pos, foe.pos, p);
      this.actor("skeleton", "enemy", { x: at.x + (i % 2 ? 10 : -4), y: at.y + (i % 2 ? 20 : -14) });
    }
    this.fights(them, 2 * TugOfWar.PULLS, 100);
    this.fights(foe, 2 * TugOfWar.PULLS, 100 + TugOfWar.PULLS);
  }
  protected moves(dt: number): void {
    super.moves(dt);
    if (this.down) return;
    const { them, foe } = this;
    const mine = Math.floor((this.total - 100) / TugOfWar.PULLS) % 2 === 0;
    const far = Math.hypot(foe.pos.x - them.pos.x, foe.pos.y - them.pos.y);
    const to = { x: ((them.pos.x - foe.pos.x) / far) * (mine ? 1 : -1), y: ((them.pos.y - foe.pos.y) / far) * (mine ? 1 : -1) };
    // Each of them a little late, as it is with somebody who is called away again.
    this.actors.forEach((u, i) => {
      const since = (this.total - 100) % TugOfWar.PULLS;
      const back = since < i * 90;
      const v = (back ? -1 : 1) * 30 * (dt / 1000);
      u.pos = { x: u.pos.x + to.x * v, y: u.pos.y + to.y * v };
      this.look(u, { x: u.pos.x + to.x * (back ? -20 : 20), y: u.pos.y + to.y * (back ? -20 : 20) });
      pose(u, "moving", dt);
    });
  }
  protected struck(u: Unit): void {
    if (!this.down) playSfx("boneRattle", 0.6);
    else this.shoot(u, this.other(u), { speed: 300 }, () => this.hit(this.other(u), u));
  }
  protected turns(): void {
    this.down = true;
    for (const [i, u] of this.actors.entries()) this.in(i * 90, () => this.falls(u));
    playSfx("fallApart");
    this.hold(900);
  }
}

/** The Wilds: it only has eyes for the Hunter. The boar has eyes for it. */
class BigGame extends Feuding {
  private static readonly RUNS = 330;
  private boar: Unit | null;
  private flung = false;
  constructor(cast: Cast) {
    super(cast);
    this.boar = this.actor("boar", "player", { x: 470, y: 236 });
    this.fights(this.them, 1100, 500);
    this.atIt.add(this.foe);
  }
  protected begins(): boolean {
    return super.begins() && !this.boar;
  }
  protected faces(): void {
    super.faces();
    if (this.boar && !this.flung) this.look(this.foe, this.boar.pos);
  }
  protected moves(dt: number): void {
    super.moves(dt);
    const { boar, foe } = this;
    if (!boar) return;
    if (this.flung) {
      if (!boar.thrown) {
        this.actors.splice(this.actors.indexOf(boar), 1);
        this.boar = null;
        this.fights(foe, 1700, 900);
      }
      return;
    }
    if (this.clock < 900) return pose(boar, "idle", dt);
    const to = { x: foe.pos.x + 62, y: foe.pos.y + 8 };
    const far = Math.hypot(to.x - boar.pos.x, to.y - boar.pos.y), step = (BigGame.RUNS * dt) / 1000;
    this.look(boar, foe.pos);
    pose(boar, "moving", dt);
    if (far < 110 && foe.animState !== "attacking") this.strike(foe, 1700, 240, this.clock + 800);
    if (far > step) {
      boar.pos = mix(boar.pos, to, step / far);
      return;
    }
    this.flung = true;
    boar.thrown = { from: { ...boar.pos }, to: { x: 118, y: -110 }, t: 0, ticks: 17 };
    this.hit(boar, foe);
    playSfx("clawRip");
    shakeRoom(clock(), 4);
  }
  protected struck(u: Unit): void {
    if (u === this.them) this.shoot(u, this.foe, { speed: 420 }, () => this.hit(this.foe, u));
  }
  protected turns(): void {}
}

/** The Overgrowth: two of them, and nobody can tell which is which. Until one talks. */
class TwoBeasts extends Feuding {
  private static readonly NEAR: Vec2 = { x: 296, y: 232 };
  private bear = true;
  constructor(cast: Cast) {
    super(cast);
    const { them, foe } = this;
    them.transformed = true;
    them.pos = { ...TwoBeasts.NEAR };
    this.fights(them, 1300, 600);
    this.fights(foe, 1500, 1250);
  }
  /** They push each other about. */
  protected moves(dt: number): void {
    if (this.bear) {
      const p = 9 * Math.sin(this.total / 420) + 4 * Math.sin(this.total / 170);
      const home = this.marks.get(this.foe)!;
      this.foe.pos = { x: home.x + p, y: home.y + p * 0.4 };
      this.them.pos = { x: TwoBeasts.NEAR.x + p, y: TwoBeasts.NEAR.y + p * 0.4 };
    }
    super.moves(dt);
  }
  protected mouth(u: Unit): Vec2 {
    return this.bear && u === this.them ? { ...TwoBeasts.NEAR } : super.mouth(u);
  }
  protected struck(u: Unit): void {
    if (this.bear) this.hit(this.other(u), u);
    else if (u === this.them) this.shoot(u, this.foe, {}, () => this.hit(this.foe, u));
  }
  protected turns(): void {
    const { them, foe } = this;
    this.bear = false;
    them.transformed = false;
    foe.pos = { ...this.marks.get(foe)! };
    this.rests(them);
    this.burst({ kind: "shield_pop", pos: { x: them.pos.x, y: them.pos.y - 4 }, life: 12, color: "#a3e635" });
    playSfx("lightGathers");
    this.walk(them, this.marks.get(them)!);
  }
  protected closes(): void {
    super.closes();
    this.hold(900);
    this.in(1000, () => this.fights(this.them, 1400, 400));
  }
}

/** The Vault: everything he has, against one shield. */
class HoldTheDoor extends Feuding {
  constructor(cast: Cast) {
    super(cast);
    this.atIt.add(this.them);
    this.fights(this.foe, 950, 500);
  }
  protected struck(u: Unit): void {
    const { them } = this;
    if (u === this.foe)
      this.shoot(u, { x: them.pos.x, y: them.pos.y - 12 }, { speed: 360 }, () => {
        this.burst({ kind: "shield_pop", pos: { x: them.pos.x, y: them.pos.y - 12 }, life: 7, color: "#93c5fd" });
        playSfx("shieldGong", 0.45);
      });
  }
  protected turns(): void {
    playSfx("wardTurns");
  }
}

/** The Deep Forge: it sleeps, he has its chest open, and there is one part left. */
class OnePartLeft extends Feuding {
  /** One turn of his wrench, in ms a picture. */
  private static readonly TURN = 125;
  private woken = false;
  private at = 0;
  protected readonly seen = 2300;
  constructor(cast: Cast) {
    super(cast);
    const { them, foe } = this;
    them.pos = { x: foe.pos.x - 47, y: foe.pos.y + 9 };
    for (const u of [them, foe]) this.atIt.add(u);
    this.works(0);
  }
  /** (It nods in its sleep, and where he turns something there are sparks.) */
  private works(dt: number): void {
    const { them, foe } = this;
    const pic = (at: number) => Math.floor(at / OnePartLeft.TURN);
    const was = pic(this.at);
    this.at += dt;
    them.posed = { clip: "tinker", frame: pic(this.at) % 8 };
    foe.posed = { clip: "overheat", frame: 1 + (Math.floor(this.at / 1100) % 2) };
    if (pic(this.at) === was || ![2, 6].includes(pic(this.at) % 8)) return;
    this.shows({ kind: "sparks", at: { ...them.pos }, x: 24 + (pic(this.at) % 3), up: 23, age: 0 });
    playSfx("dagger", 0.3);
  }
  protected moves(dt: number): void {
    if (!this.woken) this.works(dt);
    super.moves(dt);
  }
  protected faces(): void {
    super.faces();
    if (this.foe.posed) this.look(this.foe, { x: this.foe.pos.x, y: this.foe.pos.y + 60 });
  }
  /** (Not where he is flying just now.) */
  protected mouth(u: Unit): Vec2 {
    return u === this.them && this.woken ? { ...this.marks.get(u)! } : super.mouth(u);
  }
  protected turns(): void {
    const { foe, them } = this;
    const at = { x: foe.pos.x - 16, y: foe.pos.y + 6 };
    this.woken = true;
    this.shows({ kind: "bang", at, age: 0 });
    this.burst({ kind: "burn_burst", look: "blast", pos: at, life: 14, r: 44, color: "#f59e0b" });
    shakeRoom(clock(), 6);
    playSfx("fireBoom");
    playSfx("steamOut", 0.8);
    them.posed = undefined;
    them.thrown = { from: { ...them.pos }, to: { ...this.marks.get(them)! }, t: 0, ticks: 10 };
    foe.posed = { clip: "overheat", frame: 0 };
    this.in(350, () => playSfx("heatRises"));
    this.in(800, () => (foe.posed = { clip: "overheat", frame: 3 }));
    this.in(1100, () => {
      foe.posed = undefined;
      shakeRoom(clock(), 5);
      playSfx("roar", 0.8);
      this.fights(foe, 1800, 900);
      this.fights(them, 1600, 500);
    });
  }
  protected closes(): void {
    const sleeps = !this.woken;
    super.closes();
    if (sleeps) this.hold(1400);
  }
  protected struck(u: Unit): void {
    if (u === this.them) this.shoot(u, this.foe, {}, () => this.hit(this.foe, u));
  }
}

/** The Spire: every shot has its answer, half way. */
class EveryArrow extends Feuding {
  private static readonly EVERY = 1150;
  private lit = true;
  private lands = false;
  constructor(cast: Cast) {
    super(cast);
    this.fights(this.them, EveryArrow.EVERY, 500);
    this.fights(this.foe, EveryArrow.EVERY, 500);
  }
  protected struck(u: Unit): void {
    const { them, foe } = this;
    if (u === them) {
      them.mysticForm = this.lit ? "light" : "dark";
      foe.mysticForm = this.lit ? "dark" : "light";
      this.lit = !this.lit;
    }
    const color = u.mysticForm === "light" ? LIGHT : DARK;
    if (this.lands) return this.shoot(u, this.other(u), { speed: 340, color }, () => this.hit(this.other(u), u));
    const middle = mix(them.pos, foe.pos, 0.5);
    this.shoot(u, middle, { speed: 200, color }, () => {
      this.burst({ kind: "burn_burst", pos: { x: middle.x, y: middle.y - 8 }, life: 9, color });
      if (u === them) playSfx("mysticShot", 0.5);
    });
  }
  protected turns(): void {
    this.lands = true;
  }
}

/** The Cathedral: under the roof, past each other and back, and then neither lets go. */
class TwoAngels extends Feuding {
  private static readonly PASS = 1050;
  private static readonly PASSES = 3;
  private met = -1;
  private locked = false;
  protected readonly seen = TwoAngels.PASS * TwoAngels.PASSES + 500;
  constructor(cast: Cast) {
    super(cast);
    this.atIt.add(this.them);
    this.atIt.add(this.foe);
    for (const u of [this.them, this.foe]) this.led.add(u);
    this.passes(0);
  }
  private passes(at: number): void {
    const { them, foe } = this;
    const { PASS, PASSES } = TwoAngels;
    const n = Math.min(PASSES - 1, Math.floor(at / PASS));
    const p = clamp(at / PASS - n, 0, 1);
    const [l, r] = [{ x: 96, y: 236 }, { x: 384, y: 190 }];
    const ease = p * p * (3 - 2 * p);
    const dip = 22 * Math.sin(Math.PI * p);
    const [a, b] = n % 2 === 0 ? [r, l] : [l, r];
    // The last time they meet, and stay there.
    const last = n === PASSES - 1;
    const end = (u: Unit, to: Vec2): Vec2 => (last ? this.marks.get(u)! : to);
    const one = mix(a, end(them, b), ease), two = mix(b, end(foe, a), ease);
    them.pos = { x: one.x, y: one.y + dip * 0.5 };
    foe.pos = { x: two.x, y: two.y - dip * 0.5 };
    if (!last && p > 0.42 && this.met < n) {
      this.met = n;
      const at = mix(them.pos, foe.pos, 0.5);
      this.burst({ kind: "slam", pos: at, life: 8, color: LIGHT });
      this.hit(n % 2 ? them : foe, n % 2 ? foe : them);
      playSfx("sword", 0.8);
    }
  }
  protected moves(dt: number): void {
    const { them, foe } = this;
    const { PASS, PASSES } = TwoAngels;
    if (!this.locked) {
      this.passes(Math.min(this.total, PASS * PASSES));
      for (const u of [them, foe]) pose(u, "moving", dt);
      if (this.total >= PASS * PASSES) {
        this.locked = true;
        this.led.clear();
        for (const u of [them, foe]) u.pos = { ...this.marks.get(u)! };
        this.fights(them, 1700, 300);
        this.fights(foe, 1700, 1150);
      }
    }
    super.moves(dt);
  }
  protected struck(u: Unit): void {
    this.shoot(u, this.other(u), { speed: 260 }, () => this.hit(this.other(u), u));
  }
  protected turns(): void {
    playSfx("snarl", 0.6);
  }
}

/** The Rogue's Den: he stabs, and stabs, and every time there is nobody where the blade goes. */
class Missed extends Feuding {
  private static readonly EVERY = 1000;
  /** Out of the way and back, in ms a picture; the blade goes by in the fourth. */
  private static readonly PIC = 70;
  private static readonly BY = 3.4 * Missed.PIC;
  private static readonly WAYS = ["dodge_l", "dodge_r", "duck", "dodge_r", "dodge_l", "duck"] as const;
  private n = -1;
  private at = -1;
  private stood = 0;
  constructor(cast: Cast) {
    super(cast);
    this.atIt.add(this.them);
    this.led.add(this.them);
    this.fights(this.foe, Missed.EVERY, 420);
  }
  protected moves(dt: number): void {
    this.dodges(dt);
    pose(this.them, "idle", dt);
    super.moves(dt);
  }
  protected keeps(dt: number): void {
    this.dodges(dt);
  }
  /** He goes when the knife does, and a step is all he takes. */
  private dodges(dt: number): void {
    const { them, foe } = this;
    const { PIC, BY, WAYS } = Missed;
    const home = this.marks.get(them)!;
    const left = foe.attackCooldown * TICK_MS;
    if (this.at >= 0) this.at += dt;
    else if (left > 0 && left <= BY) {
      this.at = BY - left;
      this.n = (this.n + 1) % WAYS.length;
    }
    if (this.at >= 8 * PIC) this.at = -1;
    this.stood += dt;
    them.posed = this.at < 0 ? { clip: "idle", frame: Math.floor(this.stood / 400) } : { clip: WAYS[this.n], frame: Math.floor(this.at / PIC) };
    const side = this.at < 0 ? 0 : { dodge_l: 1, dodge_r: -1, duck: 0 }[WAYS[this.n]] * Math.sin((Math.PI * this.at) / (8 * PIC)) * 15;
    const far = Math.hypot(foe.pos.x - home.x, foe.pos.y - home.y) || 1;
    them.pos = { x: home.x + (side * (foe.pos.y - home.y)) / far, y: home.y - (side * (foe.pos.x - home.x)) / far };
  }
  protected struck(): void {
    playSfx("rushBy", 0.5);
  }
  protected mouth(u: Unit): Vec2 {
    return u === this.them ? { ...this.marks.get(u)! } : super.mouth(u);
  }
  protected turns(): void {
    playSfx("knivesDrawn");
  }
}

const STAGED: Record<string, new (cast: Cast) => TalkScene> = {
  depths: FromTheInside,
  bonefields: TugOfWar,
  wilds: BigGame,
  overgrowth: TwoBeasts,
  sealed_vault: HoldTheDoor,
  deep_forge: OnePartLeft,
  eclipse_spire: EveryArrow,
  fallen_cathedral: TwoAngels,
  rogues_den: Missed,
};

/** The warband comes in on it. `met`: it has before, and lost. */
export function feudScene(stage: Stage, feud: Feud, met: boolean, onOver: () => void): TalkScene | null {
  const where = Object.keys(FEUDS).find((id) => FEUDS[id] === feud);
  const them = stage.units.find((u) => u.survivor && u.defId === feud.unit);
  const foe = stage.units.find((u) => u.team === "enemy" && u.rare);
  if (!where || !them || !foe) return null;
  const rest = warband(stage.units).filter((u) => u !== them);
  return new STAGED[where]({ stage, them, foe, rest, lines: met ? [{ who: feud.unit, says: feud.again }] : feud.meets, onOver });
}

/** The rare one is down. Whoever fell on the way gets up, and in the Vault so does he. */
class Settled extends TalkScene {
  private static readonly LIES = 800;
  private static readonly RISES = 800;
  private readonly at: Vec2;
  private rising: Unit[];
  private upAt = 0;
  private master: Unit | null = null;
  /** His spell on himself: lights first, then he gets smaller, a little at a time. In ms. */
  private static readonly LIGHTS = 700;
  private static readonly SIZES = [1.38, 1.26, 1.13, 1];
  private static readonly STEP = 115;
  private spell = -1;
  private runes: Prop | null = null;
  constructor(stage: Stage, them: Unit, private readonly was: Unit | undefined, band: Unit[], lines: readonly SceneLine[], onOver: () => void) {
    super(stage, band, lines, false, onOver);
    // (Nobody listens as a sheep.)
    for (const u of band) Object.assign(u, { effects: [], heldBy: undefined, thrown: undefined, tiedTo: undefined });
    // (Nor does anything go on that the rare one had begun.)
    for (const u of stage.units) if (u.rare) u.bossMove = undefined;
    this.rising = [them, ...(was ? [was] : [])].filter((u) => u.state === "dead" && !u.eaten);
    for (const u of this.rising) u.reforms = 0;
    const middle = was ?? them;
    this.at = { x: clamp(middle.pos.x, 110, 370), y: clamp(middle.pos.y, 210, 440) };
    const near = band.filter((u) => u.state !== "dead" && u !== middle);
    const spots = this.arc(this.at, 96, near.length, near.length > 3 ? 0.8 : 0.55);
    near.sort((a, b) => a.pos.x - b.pos.x).forEach((u, i) => this.walk(u, { x: clamp(spots[i].x, 44, 436), y: clamp(spots[i].y, 200, 640) }, 350));
    // He always comes back.
    if (them.defId === "hunter") {
      const side = this.at.x < 240 ? 1 : -1;
      this.walk(this.actor("boar", "player", { x: side > 0 ? 520 : -40, y: this.at.y - 6 }), { x: this.at.x + side * 52, y: this.at.y - 6 }, 1200);
    }
  }
  protected moves(dt: number): void {
    this.conjures(dt);
    if (!this.rising.length) return;
    const p = clamp((this.clock - Settled.LIES) / Settled.RISES, 0, 1);
    for (const u of this.rising) u.reforms = p;
    if (p < 1) return;
    for (const u of this.rising) this.stands(u);
    this.rising = [];
    this.upAt = this.clock;
  }
  private stands(was: Unit): void {
    const { stage } = this;
    const u = showUnit(was.defId, "player", was.pos, `scene-${was.defId}`);
    Object.assign(u, { entered: true, level: was.level, maxHp: was.maxHp, hp: Math.max(1, Math.round(was.maxHp * 0.12)), raised: was.raised, rare: was.rare });
    if (was === this.was) {
      // (He has had enough, but he is not himself yet.)
      u.rival = true;
      u.effects = [makeEffect("stun", { source: u.uid, durationSec: 600 })];
      this.master = u;
    } else u.survivor = true;
    stage.units.splice(stage.units.indexOf(was), 1, u);
    const i = this.band.indexOf(was);
    if (i >= 0) this.band.splice(i, 1, u);
    else this.band.push(u);
    this.look(u, { x: u.pos.x, y: u.pos.y + 60 });
  }
  private conjures(dt: number): void {
    const { master } = this;
    if (!master || this.spell < 0) return;
    const { LIGHTS, SIZES, STEP } = Settled;
    const was = this.spell;
    const now = (this.spell += dt) - LIGHTS;
    const at = { ...master.pos };
    if (now < 0) {
      master.posed = { clip: "split", frame: 2 };
      this.runes = { kind: "circle", at, r: 40 * Math.min(1, this.spell / 260), lit: 1 };
      return;
    }
    if (was < LIGHTS) playSfx("timeWarps");
    const size = SIZES[Math.floor(now / STEP)];
    if (size === undefined) return this.small();
    master.posed = { clip: "split", frame: size > 1 ? 1 : 3 };
    master.shrunk = size;
    this.runes = { kind: "circle", at, r: 40 - 24 * (now / (SIZES.length * STEP)), lit: 1 };
  }
  /** …and that is how big he is. */
  private small(): void {
    const { master } = this;
    this.spell = -1;
    this.runes = null;
    if (master) master.rare = master.posed = master.shrunk = undefined;
  }
  show(): SceneShow | null {
    return this.runes ? { props: [this.runes, ...this.brief] } : super.show();
  }
  protected begins(): boolean {
    return !this.rising.length && this.there() && this.clock > Math.max(900, this.upAt + 700);
  }
  protected cue(cue: Cue): void {
    const { master } = this;
    if (!master) return;
    if (cue === "comes_to") master.effects = [];
    if (cue !== "shrinks") return;
    this.spell = 0;
    this.look(master, { x: master.pos.x, y: master.pos.y + 60 });
    this.shows({ kind: "motes", at: { ...master.pos }, age: 0 });
    playSfx("lightGathers");
    // (Nobody taps that away.)
    this.hold(Settled.LIGHTS + Settled.SIZES.length * Settled.STEP + 300);
  }
  protected closes(): void {
    const { master } = this;
    if (master) {
      this.small();
      master.effects = [];
      master.rival = undefined;
      master.survivor = true;
    }
    playSfx("unlockFanfare");
    this.hold(700);
  }
}

export function settledScene(stage: Stage, feud: Feud, onOver: () => void): TalkScene | null {
  const them = stage.units.find((u) => u.survivor && u.defId === feud.unit);
  const was = feud.too ? stage.units.find((u) => u.yields && u.defId === feud.too) : undefined;
  return them ? new Settled(stage, them, was, warband(stage.units), feud.beaten, onOver) : null;
}
