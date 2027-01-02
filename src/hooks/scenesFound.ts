// ============================================================================
// How the survivors beyond The Depths are found (data/survivors): the stagings.
// Each ends with everybody on their marks, and a fight follows.
// ============================================================================

import type { Unit, Vec2 } from "@/types";
import type { FoundHow, SceneLine } from "@/data/survivors";
import type { Prop, SceneShow } from "@/engine/SceneFx";
import { clock } from "@/engine/Clock";
import { shakeRoom } from "@/engine/MotionFx";
import { playSfx } from "@/audio/sfx";
import { pose, TalkScene, type Stage } from "./TalkScene";

type Cue = NonNullable<SceneLine["cue"]>;
const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));
/** Out of the middle of the room a little, so that the band has room before them. */
const SPOT: Vec2 = { x: 240, y: 236 };

abstract class Found extends TalkScene {
  /** (Whoever hides by nature is to be seen while this lasts.) */
  private readonly hides: Unit["effects"];
  constructor(stage: Stage, protected readonly them: Unit, protected readonly rest: Unit[], lines: SceneLine[], onOver: () => void, at: Vec2, r: number, wide = 0.56) {
    super(stage, [them, ...rest], lines, true, onOver);
    them.pos = { ...at };
    this.hides = them.effects.filter((e) => e.type === "stealth");
    them.effects = them.effects.filter((e) => e.type !== "stealth");
    this.look(them, { x: at.x, y: at.y + 60 });
    this.walkIn(rest, this.arc(at, r, rest.length, wide).map((p) => ({ x: clamp(p.x, 46, 434), y: p.y })));
  }
  protected begins(): boolean {
    return this.there();
  }
  protected closes(): void {
    this.them.effects.push(...this.hides);
    this.undone();
  }
  /** Found again they have only one line: what should have happened meanwhile happens now. */
  protected undone(): void {}
  protected cue(cue: Cue): void {
    if (cue === "to_arms") playSfx("snarl", 0.75);
  }
  /** The first of the warband goes up to them and strikes: in `lands` ms it is done. */
  protected hits(at: Vec2, done: () => void): void {
    const hero = this.unit("hero");
    const away = hero ? Math.sign(hero.pos.x - at.x) || 1 : 1;
    const near = { x: at.x + away * 40, y: at.y + 20 };
    const far = hero ? Math.hypot(hero.pos.x - near.x, hero.pos.y - near.y) : 0;
    const shoots = hero && hero.range > 80;
    const walks = shoots ? 0 : (far / 125) * 1000 + 60;
    if (hero && !shoots) this.walk(hero, near);
    this.in(walks, () => {
      if (!hero) return;
      this.look(hero, at);
      this.strike(hero, 900, 420, this.now() + 760);
    });
    this.in(walks + 420, done);
    this.hold(walks + 950);
  }
  protected now(): number {
    return this.clock;
  }
  /** Seconds since something happened. */
  protected since(at: number | null): number | undefined {
    return at === null ? undefined : (this.total - at) / 1000;
  }
  /** (The scene's own clock starts again when the talking is over.) */
  protected total = 0;
  step(dt: number): void {
    this.total += dt;
    super.step(dt);
  }
}

/** The Holy Knight buries the dead, and they get up again. */
class Graves extends Found {
  private static readonly UP = 1600;
  private readonly dead: Unit[];
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, SPOT, 122);
    this.dead = [[-46, 12, 200], [48, 8, 1300]].map(([x, y, at]) => this.enters("skeleton", "grave", { x: SPOT.x + x, y: SPOT.y + y }, at, Graves.UP));
    this.dead.forEach((foe, i) => {
      const up = [200, 1300][i] + Graves.UP;
      this.in(up - 420, () => this.look(them, foe.pos));
      this.in(up - 300, () => this.strike(them, 1000, 520, this.now() + 900));
      this.in(up + 220, () => {
        this.falls(foe);
        playSfx("hitBig");
      });
    });
  }
  protected begins(): boolean {
    return this.there() && this.dead.every((u) => u.state === "dead") && this.total > 3900;
  }
}

/** The Ogre on a chain, and two wolves round him. */
class Chained extends Found {
  private static readonly ROUND = { x: 84, y: 48 };
  private readonly wolves: Unit[];
  private loose: number | null = null;
  private smashed = false;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, SPOT, 158, 0.5);
    this.wolves = [0, Math.PI].map((a) => this.actor("dire_wolf", "enemy", { x: SPOT.x + Math.cos(a) * Chained.ROUND.x, y: SPOT.y + Math.sin(a) * Chained.ROUND.y }));
    this.in(700, () => playSfx("snarl"));
  }
  protected moves(dt: number): void {
    if (this.smashed) return;
    this.wolves.forEach((w, i) => {
      const a = i * Math.PI + this.total * 0.00115;
      w.pos = { x: SPOT.x + Math.cos(a) * Chained.ROUND.x, y: SPOT.y + Math.sin(a) * Chained.ROUND.y };
      this.look(w, { x: w.pos.x - Math.sin(a) * 40, y: w.pos.y + Math.cos(a) * 26 });
      pose(w, "moving", dt);
    });
  }
  private free(): void {
    if (this.loose !== null) return;
    this.loose = this.total;
    playSfx("chainBreaks");
    shakeRoom(clock(), 3);
  }
  private smash(): void {
    if (this.smashed) return;
    this.smashed = true;
    playSfx("roar", 0.9);
    for (const w of this.wolves) pose(w, "idle", 0);
    this.look(this.them, { x: SPOT.x, y: SPOT.y + 60 });
    this.strike(this.them, 1200, 640, this.now() + 1150);
    this.in(640, () => {
      playSfx("slam");
      shakeRoom(clock(), 7);
      this.burst({ kind: "slam", pos: { x: SPOT.x, y: SPOT.y + 10 }, life: 14, color: "#c9b28a", look: "ground_slam" });
      this.wolves.forEach((w) => this.falls(w));
    });
    this.hold(1250);
  }
  protected cue(cue: Cue): void {
    if (cue === "frees") this.hits(this.them.pos, () => this.free());
    if (cue === "smashes") this.smash();
  }
  protected undone(): void {
    this.free();
    this.smash();
  }
  show(): SceneShow {
    return { props: [{ kind: "chains", at: this.loose === null ? this.them.pos : SPOT, half: 21, high: 62, broke: this.since(this.loose) }] };
  }
}

/** The Ranger, and the forest round him like a fist. */
class Rooted extends Found {
  private readonly cage: Unit;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, SPOT, 122);
    this.cage = this.actor("root_cage", "enemy", { ...SPOT });
    this.cage.growth = { kind: "cage", by: "scene", t: 60, holds: them.uid };
  }
  private cut(): void {
    if (this.cage.state === "dead") return;
    this.falls(this.cage);
    playSfx("cageBreaks");
  }
  protected cue(cue: Cue): void {
    if (cue === "frees") this.hits(SPOT, () => this.cut());
    if (cue === "to_arms") playSfx("woodGroan");
  }
  protected undone(): void {
    this.cut();
  }
}

/** The Arcane Mage behind a line of runes that nobody should step over. */
class Circle extends Found {
  private static readonly R = 66;
  private lit = 1;
  private crossed: number | null = null;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, { x: SPOT.x, y: SPOT.y - 10 }, 128);
  }
  protected cue(cue: Cue): void {
    if (cue === "steps_over") {
      const hero = this.unit("hero");
      if (hero) this.walk(hero, { x: SPOT.x + (Math.sign(hero.pos.x - SPOT.x) || 1) * 34, y: SPOT.y + 20 });
      this.in(430, () => this.goesOut());
      this.hold(900);
    } else super.cue(cue);
  }
  private goesOut(): void {
    if (this.crossed !== null) return;
    this.crossed = this.total;
    playSfx("timeWarps", 0.8);
  }
  protected moves(): void {
    if (this.crossed !== null) this.lit = clamp(1 - (this.total - this.crossed) / 500, 0, 1);
  }
  protected undone(): void {
    this.goesOut();
  }
  show(): SceneShow {
    return { props: [{ kind: "circle", at: { x: SPOT.x, y: SPOT.y }, r: Circle.R, lit: this.lit }] };
  }
}

/** The Electric Mage between two machines that live on it. */
class Battery extends Found {
  private readonly machines: Unit[];
  private blew: number | null = null;
  private nextArc = 300;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, { x: SPOT.x, y: SPOT.y - 4 }, 126);
    this.machines = [-1, 1].map((side) => {
      const u = this.actor("sentry", "enemy", { x: SPOT.x + side * 104, y: SPOT.y - 26 });
      this.look(u, { x: u.pos.x, y: u.pos.y + 60 });
      return u;
    });
  }
  private arc2(to: Unit, life: number): void {
    const { x, y } = this.them.pos;
    this.burst({ kind: "lightning", pos: { x, y: y - 14 }, to: { x: to.pos.x, y: to.pos.y - 6 }, life, color: "#7dd3fc" });
  }
  protected moves(): void {
    for (const m of this.machines) if (m.state !== "dead") pose(m, "idle", 16);
    if (this.blew !== null || this.total < this.nextArc) return;
    this.nextArc = this.total + 620 + ((this.total * 7) % 500);
    this.arc2(this.machines[Math.floor(this.total / 700) % 2], 4);
    playSfx("zap", 1.5);
  }
  private overload(): void {
    if (this.blew !== null) return;
    this.blew = this.total;
    this.strike(this.them, 900, 260, this.now() + 800);
    for (const at of [0, 110, 230, 340])
      this.in(at, () => {
        for (const m of this.machines) this.arc2(m, 6);
        playSfx("zap", 0.9 + at / 900);
      });
    this.in(380, () => {
      playSfx("thunderRolls");
      shakeRoom(clock(), 6);
      this.machines.forEach((m) => this.falls(m));
    });
    this.hold(1250);
  }
  protected cue(cue: Cue): void {
    if (cue === "overloads") this.overload();
    else super.cue(cue);
  }
  protected undone(): void {
    this.overload();
  }
  show(): SceneShow {
    const broke = this.blew === null ? undefined : Math.max(0, (this.total - this.blew - 380) / 1000) || undefined;
    return { props: this.machines.map((m): Prop => ({ kind: "cable", at: m.pos, to: SPOT, broke })) };
  }
}

/** The Trickster, three times. */
class Copies extends Found {
  private readonly copies: Unit[];
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, { x: SPOT.x - 76, y: SPOT.y }, 126);
    // (The band stands before all three of them.)
    const spots = this.arc({ x: SPOT.x, y: SPOT.y - 6 }, 138, rest.length, 0.6);
    this.walkIn(rest, spots);
    this.copies = [["copy_m", 0, -22], ["copy_r", 76, 0]].map(([uid, x, y]) => {
      const u = this.actor("trickster", "player", { x: SPOT.x + (x as number), y: SPOT.y + (y as number) }, uid as string);
      this.look(u, { x: u.pos.x, y: u.pos.y + 60 });
      return u;
    });
    for (const u of this.copies) Object.assign(u, { level: them.level, hp: them.hp, maxHp: them.maxHp });
    this.in(500, () => playSfx("jesterLaughs", 1.15));
  }
  private pop(u: Unit | undefined): void {
    const i = u ? this.actors.indexOf(u) : -1;
    if (!u || i < 0) return;
    this.actors.splice(i, 1);
    this.burst({ kind: "slam", pos: { ...u.pos }, life: 12, color: "#8f6be8", look: "rehide", uid: u.uid });
    playSfx("slipsAway");
  }
  protected moves(dt: number): void {
    for (const u of this.copies) pose(u, "idle", dt);
  }
  protected cue(cue: Cue): void {
    if (cue === "one_goes") {
      this.in(350, () => this.pop(this.copies[0]));
      this.hold(700);
    } else if (cue === "all_go") {
      this.in(350, () => this.pop(this.copies[1]));
      this.hold(700);
    } else if (cue === "to_arms") playSfx("jesterLaughs", 1.15);
  }
  protected undone(): void {
    this.copies.forEach((u, i) => this.in(i * 160, () => this.pop(u)));
  }
}

/** The Priest sings, and as long as the song lasts they only listen. */
class Hymn extends Found {
  private readonly choir: Unit[];
  private readonly was: Unit["raised"];
  private smitten = false;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, { x: SPOT.x, y: SPOT.y - 34 }, 176, 0.42);
    this.was = them.raised;
    this.sings(true);
    this.choir = [[-78, 12, "heretic_zealot"], [-28, 30, "grave_chorister"], [30, 30, "heretic_zealot"], [80, 10, "grave_chorister"]].map(([x, y, id]) => {
      const u = this.actor(id as string, "enemy", { x: SPOT.x + (x as number), y: SPOT.y + (y as number) });
      this.look(u, them.pos);
      return u;
    });
    playSfx("hymnSings");
  }
  private sings(on: boolean): void {
    this.them.raised = on ? ({ ...(this.was ?? { waits: {} }), hymn: 1 } as Unit["raised"]) : this.was;
  }
  protected moves(dt: number): void {
    for (const u of this.choir) if (u.state !== "dead") pose(u, "idle", dt);
  }
  private smite(): void {
    if (this.smitten) return;
    this.smitten = true;
    this.sings(false);
    this.strike(this.them, 900, 380, this.now() + 800);
    playSfx("goldenPillar");
    this.in(360, () => {
      shakeRoom(clock(), 5);
      for (const u of this.choir) {
        this.burst({ kind: "grace", pos: { ...u.pos }, life: 16, color: "#fde68a", look: "cleansed", uid: u.uid });
      }
    });
    this.in(620, () => this.choir.forEach((u) => this.falls(u)));
    this.hold(1300);
  }
  protected cue(cue: Cue): void {
    if (cue === "hushes") {
      this.sings(false);
      playSfx("voiceStops");
      this.choir.forEach((u, i) => this.in(450 + i * 140, () => this.look(u, { x: u.pos.x, y: u.pos.y + 80 })));
      this.in(900, () => playSfx("snarl", 0.7));
      this.hold(1150);
    }
    if (cue === "smites") this.smite();
  }
  protected undone(): void {
    this.smite();
  }
}

/** The Rogue in chains, if you want to call it that. */
class Captive extends Found {
  private readonly guard: Unit;
  private loose: number | null = null;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, SPOT, 136);
    this.guard = this.actor("cutpurse", "enemy", { x: SPOT.x + 62, y: SPOT.y + 10 }, "scene0");
    this.look(this.guard, them.pos);
    this.look(them, this.guard.pos);
  }
  protected moves(dt: number): void {
    if (this.guard.state !== "dead" && this.guard.state !== "moving") pose(this.guard, "idle", dt);
    // (They have eyes only for each other.)
    if (this.guard.state !== "dead") this.look(this.them, this.guard.pos);
  }
  private stab(): void {
    if (this.guard.state === "dead") return;
    this.strike(this.them, 800, 260, this.now() + 620);
    this.in(120, () => {
      this.loose = this.total;
      playSfx("chainRattle");
    });
    this.in(260, () => {
      this.falls(this.guard);
      playSfx("dagger");
    });
    this.hold(950);
  }
  protected cue(cue: Cue): void {
    if (cue === "closer") {
      this.walk(this.guard, { x: SPOT.x + 36, y: SPOT.y + 6 });
      this.hold(450);
    } else if (cue === "stabs") this.stab();
    else super.cue(cue);
  }
  protected undone(): void {
    this.stab();
  }
  show(): SceneShow {
    return { props: [{ kind: "chains", at: SPOT, half: 13, high: 50, broke: this.since(this.loose) }] };
  }
}

/** Where the Ice Mage stands frozen: out of the way, for the fight goes on round it if it has to stay. */
const ICY: Vec2 = { x: 112, y: 226 };
const BLOCK = { half: 20, high: 54 };

/** The Ice Mage, and the Fire Mage who has been looking forward to this. */
class Thaw extends Found {
  private melts: number | null = null;
  private melt = 0;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, them, rest, lines, onOver, ICY, 112, 0.5);
  }
  private thaw(): void {
    if (this.melts !== null) return;
    this.melts = this.total + 480;
    const fire = this.unit("fire_mage");
    if (fire) {
      this.look(fire, ICY);
      this.strike(fire, 1000, 460, this.now() + 900);
      for (const u of this.rest) if (u !== fire && u.state !== "dead") this.walk(u, { x: clamp(u.pos.x + 22, 46, 434), y: u.pos.y + 20 });
    }
    playSfx("fireWhoosh");
    this.in(480, () => {
      playSfx("fireBoom");
      this.burst({ kind: "burn_burst", pos: { ...ICY }, life: 16, color: "#f97316", look: "fireball" });
    });
    this.in(1100, () => playSfx("washedOff"));
    this.hold(2300);
  }
  protected moves(): void {
    if (this.melts !== null) this.melt = clamp((this.total - this.melts) / 1500, 0, 1);
    // (Nothing stirs in there.)
    if (this.melt < 0.7) this.them.animTime = 0;
  }
  protected cue(cue: Cue): void {
    if (cue === "thaws") this.thaw();
    else super.cue(cue);
  }
  protected sees(who: Unit): boolean | undefined {
    return who !== this.them; // (Nobody talks over the ice.)
  }
  protected undone(): void {
    this.thaw();
  }
  show(): SceneShow {
    return { props: [{ kind: "ice", at: ICY, ...BLOCK, melt: this.melt }] };
  }
}

/** …and nobody with a fire: it stays where it is, and so does the block, for as long as the room is there. */
export class StillFrozen extends TalkScene {
  private readonly block: Unit;
  constructor(stage: Stage, who: string, band: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, band, lines, true, onOver);
    this.block = this.actor(who, "player", { ...ICY });
    this.look(this.block, { x: ICY.x, y: ICY.y + 60 });
    this.walkIn(band, this.arc(ICY, 104, band.length, 0.5).map((p) => ({ x: clamp(p.x, 46, 434), y: p.y })));
  }
  protected begins(): boolean {
    return this.there();
  }
  protected moves(): void {
    this.block.animTime = 0;
  }
  protected sees(): boolean {
    return true;
  }
  protected cue(cue: Cue): void {
    if (cue !== "knocks") return;
    const hero = this.unit("hero");
    if (!hero) return;
    this.look(hero, ICY);
    this.strike(hero, 800, 420, this.clock + 700);
    this.in(420, () => playSfx("iceGrows", 1.3));
    this.hold(900);
  }
  show(): SceneShow {
    return { props: [{ kind: "ice", at: ICY, ...BLOCK, melt: 0 }] };
  }
}

export const BEYOND: Record<Exclude<FoundHow, "belly" | "last_stand" | "last_fire">, new (stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) => TalkScene> = {
  graves: Graves,
  chained: Chained,
  rooted: Rooted,
  circle: Circle,
  battery: Battery,
  copies: Copies,
  hymn: Hymn,
  captive: Captive,
  ice: Thaw,
};
