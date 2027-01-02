// ============================================================================
// A scripted scene on the field: people walk, somebody says something, a tap
// leads on. The simulation stands still meanwhile (the march-in hold, or the
// fight is over), so this moves the live units about as OutroCinematic does and
// puts them where they belong before it lets go: the fight that follows is the
// same whether anybody listened or not.
//
// What a scene needs beyond that (somebody to be cut down, a fire, the dark) it
// brings along: `actors`, `vfx`, `show`. Each staging is its own small class
// (hooks/scenes), the words are data (data/survivors).
// ============================================================================

import type { Arrival, EntranceKind, MatchPhase, Projectile, Unit, Vec2, Vfx } from "@/types";
import type { SceneLine } from "@/data/survivors";
import { BRIEF_SEC, type Brief, type SceneShow } from "@/engine/SceneFx";
import { bigness } from "@/assets/bodies";
import { dir8Index } from "@/assets/imageSprites";
import { playSfx } from "@/audio/sfx";
import { stepThrown } from "@/engine/BossMoves";
import { PUFF_SEC, SWAP_SEC } from "@/engine/SheepFx";
import { showUnit } from "@/entities/createUnit";
import { FIELD_HEIGHT, TICK_MS } from "@/utils/constants";

const WALK = 125;
/** Nobody is waited for longer than this. */
const WALK_MOST_MS = 5200;
const OFFSCREEN = 80;

/** What is being said, and where whoever says it stands. */
export interface Talk {
  id: string;
  who: string;
  says: string;
  at: Vec2;
  /** Better under whoever says it: the others stand over them. */
  under?: boolean;
  /** How high over that the bubble has to hang, for somebody taller than the rest. */
  high?: number;
}
export interface Stage {
  units: Unit[];
  vfx: Vfx[];
  phase?: MatchPhase;
}

export const pose = (u: Unit, state: "idle" | "moving", dt: number): void => {
  u.state = state;
  if (u.animState !== state) {
    u.animState = state;
    u.animTime = 0;
  }
  u.animTime += dt / 1000;
};
/** What a scene may have its way with, and the fight must find as it was. */
const KEPT = ["attackCooldown", "swingEvery", "animState", "state", "facing", "mysticForm", "transformed", "bossMove", "heldBy", "thrown", "posed"] as const;
type Kept = Pick<Unit, (typeof KEPT)[number]>;

export abstract class TalkScene {
  protected clock = 0;
  /** For show only: not one of them is known to the fight. */
  readonly actors: Unit[] = [];
  readonly vfx: Vfx[] = [];
  /** What flies, for show (`shoot`). */
  readonly shots: Projectile[] = [];
  /** On their way in, as monsters come in (engine/Arrivals): then they are actors like the others. */
  readonly arrivals: Arrival[] = [];
  /** Which way everybody looks, by uid. */
  readonly headings = new Map<string, number>();
  private readonly walks = new Map<Unit, { to: Vec2; at: number; then?: Vec2 }>();
  private walkedFor = 0;
  private readonly strikes = new Map<Unit, { every: number; until: number }>();
  /** Who does not wait for the count to go on with the fight: they strike until it has begun. */
  protected readonly atIt = new Set<Unit>();
  /** Whom the scene moves itself, every frame (`moves`). */
  protected readonly led = new Set<Unit>();
  protected readonly marks: Map<Unit, Vec2>;
  private readonly kept: Map<Unit, Kept>;
  private line = -1;
  private part: "before" | "talks" | "after" | "over" = "before";

  /** `band`: who is directed. `goesBack`: it ends with everybody where they were (a fight is to follow). */
  constructor(
    protected readonly stage: Stage,
    protected readonly band: Unit[],
    private readonly lines: readonly SceneLine[],
    private readonly goesBack: boolean,
    private readonly onOver: () => void
  ) {
    this.marks = new Map(band.map((u) => [u, { ...u.pos }]));
    this.kept = new Map(band.map((u) => [u, Object.fromEntries(KEPT.map((k) => [k, u[k]])) as unknown as Kept]));
  }

  /** Up to the first word: true as soon as it can be said. */
  protected abstract begins(): boolean;
  /** Something happens as a line is said. */
  protected cue(_cue: NonNullable<SceneLine["cue"]>): void {}
  /** Where what it says should stand (true: under it), if the scene knows better. */
  protected sees(_who: Unit): boolean | undefined {
    return undefined;
  }
  /** All has been said: whatever is still undone is done now (found again, they have only one line). */
  protected closes(): void {}
  /** Nobody can tap on before this is over, and nobody goes back to their marks. */
  protected hold(ms: number): void {
    this.until = this.clock + ms;
  }
  private until = 0;
  /** Every frame, whatever is going on. */
  protected moves(_dt: number): void {}
  show(): SceneShow | null {
    return this.brief.length ? { props: this.brief } : null;
  }

  over(): boolean {
    return this.part === "over";
  }
  /** Somebody who speaks: by defId, or the first of the warband; an actor by its own name. */
  protected unit(who: string): Unit | undefined {
    const actor = this.actors.find((u) => u.uid === who);
    if (actor) return actor.state === "dead" ? undefined : actor;
    const here = [...this.band, ...this.stage.units.filter((u) => u.survivor || u.rival)];
    return who === "hero" ? here.find((u) => !u.survivor && !u.rival && u.state !== "dead") ?? here.find((u) => !u.rival && u.state !== "dead") : here.find((u) => u.defId === who);
  }

  talk(): Talk | null {
    const line = this.part === "talks" ? this.lines[this.line] : undefined;
    const u = line && this.unit(line.who);
    if (!line || !u) return null;
    // Whoever it is said to must not vanish behind the words; the rest, if it can be helped.
    const other = [this.lines[this.line - 1], this.lines[this.line + 1]].map((l) => l && this.unit(l.who));
    const hidden = (up: 1 | -1) =>
      [...new Set([...this.band, ...this.stage.units.filter((o) => o.survivor)])].reduce((n, o) => {
        const off = (u.pos.y - o.pos.y) * up;
        return o === u || o.state === "dead" || Math.abs(o.pos.x - u.pos.x) > 130 || off < 8 || off > 130 ? n : n + (other.includes(o) ? 5 : 1);
      }, 0);
    return { id: `${this.line}`, who: u.defId, says: line.says, at: this.mouth(u), under: this.sees(u) ?? hidden(1) > hidden(-1), ...this.high(u) };
  }
  /** Where the bubble points. (Whoever does not stand still is not to shake it.) */
  protected mouth(u: Unit): Vec2 {
    return { ...u.pos };
  }
  protected high(u: Unit): Pick<Talk, "high"> {
    const big = bigness(u);
    return big > 1.2 ? { high: Math.round(66 * big - 26) } : {};
  }
  /** It has been read. */
  next(): void {
    if (this.part === "talks" && this.clock >= this.until) this.say(this.line + 1);
  }
  private say(i: number): void {
    while (i < this.lines.length && !this.unit(this.lines[i].who)) i++;
    this.line = i;
    const line = this.lines[i];
    if (line) {
      this.part = "talks";
      const u = this.unit(line.who)!;
      // Everybody looks at whoever speaks; whoever speaks looks at them.
      // (But whoever is still at it has eyes for nobody else.)
      for (const o of this.band) if (o !== u && o.state !== "dead" && !this.atIt.has(o)) this.look(o, u.pos);
      const others = this.band.filter((o) => o !== u && o.state !== "dead");
      const to = line.who === "hero" || others.length === 0 ? this.unit(this.lines[i - 1]?.who ?? "") : this.unit("hero");
      if (to && to !== u && !this.atIt.has(u)) this.look(u, to.pos);
      if (line.cue) this.cue(line.cue);
      return;
    }
    this.part = "after";
    this.clock = this.until = 0;
    for (const [u, s] of this.strikes) if (!this.atIt.has(u)) s.until = 0;
    this.closes();
    if (this.goesBack) for (const u of this.band) if (!this.atIt.has(u)) this.walk(u, this.marks.get(u)!, this.until);
  }

  step(dt: number): void {
    if (this.part === "over") return this.goesOn(dt);
    this.clock += dt;
    this.stepWalks(dt);
    for (const u of [...this.band, ...this.actors]) if (u.thrown) stepThrown(u, dt / TICK_MS);
    this.stepArrivals();
    this.stepShow(dt);
    this.moves(dt);
    if (this.part === "before" && this.begins()) this.say(0);
    if (this.part === "after" && this.there() && this.clock >= this.until) this.ends();
  }
  private stepShow(dt: number): void {
    this.stepStrikes(dt);
    this.stepShots(dt);
    for (let i = this.vfx.length - 1; i >= 0; i--) if ((this.vfx[i].life -= dt / TICK_MS) <= 0) this.vfx.splice(i, 1);
    for (let i = this.brief.length - 1; i >= 0; i--) if ((this.brief[i].age += dt / 1000) > BRIEF_SEC) this.brief.splice(i, 1);
    for (let i = this.later.length - 1; i >= 0; i--) if ((this.later[i].left -= dt) <= 0) this.later.splice(i, 1)[0].what();
  }
  /** Three, two, one: they have been at it all the time, and do not stop for that. */
  private goesOn(dt: number): void {
    if (this.atIt.size === 0) return;
    this.clock += dt;
    if (this.stage.phase !== "deployment") return this.settles();
    this.stepShow(dt);
    for (const u of this.atIt) if (!this.strikes.has(u)) pose(u, "idle", dt);
    this.keeps(dt);
  }
  /** What whoever is still at it goes on with through the count, every frame. */
  protected keeps(_dt: number): void {}
  /** The fight is on: from here on they are the simulation's. (Before its first tick: the loop sees to that.) */
  settles(): void {
    if (this.part !== "over" || this.atIt.size === 0) return;
    for (const u of this.atIt) this.back(u);
    this.strikes.clear();
    this.atIt.clear();
    this.headings.clear();
    this.shots.length = this.vfx.length = this.later.length = 0;
  }
  /** As the fight knows it. */
  private back(u: Unit): void {
    u.pos = { ...this.marks.get(u)! };
    Object.assign(u, this.kept.get(u), u.rival || u.team === "enemy" ? {} : { facing: -1 });
    u.animTime = 0;
  }
  private ends(): void {
    this.part = "over";
    for (const u of this.band) {
      if (!this.goesBack || this.atIt.has(u)) continue;
      this.back(u);
      this.headings.delete(u.uid);
    }
    this.onOver();
  }

  // -- Walking ----------------------------------------------------------------
  protected walk(u: Unit, to: Vec2, after = 0): void {
    if (this.walks.size === 0) this.walkedFor = 0;
    if (after === 0) this.strikes.delete(u);
    this.walks.set(u, { to, at: this.clock + after });
  }
  /** …or not. (At the end everybody is back on their mark anyway.) */
  protected stays(u: Unit): void {
    this.walks.delete(u);
  }
  protected there(): boolean {
    return this.walks.size === 0;
  }
  /** In from the bottom of the room to `spots`, one after the other. */
  protected walkIn(who: readonly Unit[], spots: readonly Vec2[]): void {
    who.forEach((u, i) => {
      u.pos = { x: spots[i].x, y: FIELD_HEIGHT + OFFSCREEN + i * 20 };
      this.walk(u, spots[i]);
    });
  }
  private stepWalks(dt: number): void {
    if ([...this.walks.values()].some((w) => this.clock >= w.at)) this.walkedFor += dt;
    for (const u of [...this.band, ...this.actors]) {
      const w = this.walks.get(u);
      // (Whoever is only here for show is moved by the scene, unless it is sent somewhere.)
      if (!w && !this.band.includes(u)) continue;
      if (u.state === "dead" || this.strikes.has(u) || u.thrown || this.led.has(u)) continue;
      if (!w || this.clock < w.at) {
        pose(u, "idle", dt);
        continue;
      }
      const dx = w.to.x - u.pos.x, dy = w.to.y - u.pos.y, far = Math.hypot(dx, dy), step = (WALK * dt) / 1000;
      if (far <= step || this.walkedFor > WALK_MOST_MS) {
        u.pos = { ...w.to };
        this.walks.delete(u);
        pose(u, "idle", dt);
        continue;
      }
      if (far > 4) this.headings.set(u.uid, dir8Index(dx, dy));
      u.pos = { x: u.pos.x + (dx / far) * step, y: u.pos.y + (dy / far) * step };
      pose(u, "moving", dt);
    }
  }

  // -- Everything else --------------------------------------------------------
  /** Somebody for show. */
  protected actor(defId: string, team: "player" | "enemy", pos: Vec2, uid = `scene${this.actors.length + this.arrivals.length}`): Unit {
    const u = showUnit(defId, team, pos, uid);
    u.entered = true; // (It stands there: nothing drops in.)
    this.actors.push(u);
    return u;
  }
  /** …who comes in the way its kind does, in `ms`, from `at` on. */
  protected enters(defId: string, kind: EntranceKind, pos: Vec2, at: number, ms: number, from?: Arrival["from"]): Unit {
    const u = showUnit(defId, "enemy", pos, `scene${this.actors.length + this.arrivals.length}`);
    u.entered = true;
    const ticks = Math.round(ms / TICK_MS);
    this.arrivals.push({ unit: u, kind, age: -at / TICK_MS, ticks, shown: ticks, from });
    return u;
  }
  private stepArrivals(): void {
    for (let i = this.arrivals.length - 1; i >= 0; i--) {
      const a = this.arrivals[i];
      if ((a.age = this.clock / TICK_MS - this.cameAt(a)) < a.ticks) continue;
      this.arrivals.splice(i, 1);
      this.actors.push(a.unit);
    }
  }
  private readonly starts = new Map<Arrival, number>();
  private cameAt(a: Arrival): number {
    if (!this.starts.has(a)) this.starts.set(a, this.clock / TICK_MS - a.age);
    return this.starts.get(a)!;
  }
  protected falls(u: Unit | undefined): void {
    if (!u || u.state === "dead") return;
    u.hp = 0;
    u.state = "dead";
    this.strikes.delete(u);
    this.walks.delete(u);
  }
  /** A puff of smoke, the one Polymorph makes, and `what` happens in the thick of it. */
  protected smoke(at: Vec2, what: () => void): void {
    this.shows({ kind: "smoke", at: { ...at }, age: 0 });
    playSfx("slipsAway");
    this.in(SWAP_SEC * 1000, what);
  }
  /** So long till it is gone. */
  protected static readonly SMOKE = PUFF_SEC * 1000;
  protected shows(what: Brief): void {
    this.brief.push(what);
  }
  protected readonly brief: Brief[] = [];
  /** Something happens in so many ms, whatever is being said by then. */
  protected in(ms: number, what: () => void): void {
    this.later.push({ left: ms, what });
  }
  private readonly later: { left: number; what: () => void }[] = [];
  protected burst(v: Omit<Vfx, "id" | "maxLife">): void {
    this.vfx.push({ ...v, id: `scene-v${this.bursts++}`, maxLife: v.life });
  }
  private bursts = 0;
  protected look(u: Unit, at: Vec2): void {
    if (Math.hypot(at.x - u.pos.x, at.y - u.pos.y) > 1) this.headings.set(u.uid, dir8Index(at.x - u.pos.x, at.y - u.pos.y));
  }
  /** Strikes every so many ms, the first time in `first`, until `until` (on the scene's clock). */
  protected strike(u: Unit, every: number, first: number, until: number): void {
    this.strikes.set(u, { every: every / TICK_MS, until });
    u.state = u.animState = "attacking";
    u.swingEvery = every / TICK_MS;
    u.attackCooldown = first / TICK_MS;
    u.animTime = 0;
  }
  protected stops(u: Unit): void {
    const s = this.strikes.get(u);
    if (s) s.until = 0;
  }
  private stepStrikes(dt: number): void {
    for (const [u, s] of this.strikes) {
      if (u.state === "dead" || this.clock >= s.until) {
        this.strikes.delete(u);
        if (u.state !== "dead") pose(u, "idle", 0);
        continue;
      }
      u.animTime += dt / 1000;
      u.attackCooldown -= dt / TICK_MS;
      if (u.attackCooldown <= 0) {
        u.attackCooldown += s.every;
        this.struck(u);
      }
    }
  }
  /** A blow of a `strike` has come down. */
  protected struck(_u: Unit): void {}
  /** …and for whoever shoots, something flies: at somebody, or at a spot. */
  protected shoot(by: Unit, at: Unit | Vec2, opts: { speed?: number; color?: string; ability?: Projectile["ability"] } = {}, there: () => void = () => {}): void {
    const who = "uid" in at ? at : null;
    const to = who ? who.pos : (at as Vec2);
    const id = `scene-p${this.bursts++}`;
    this.shots.push({
      id, pos: { ...by.pos }, target: { ...to }, targetUid: who?.uid ?? "", speed: opts.speed ?? 330, damage: 0, team: by.team, sourceUid: by.uid,
      ability: opts.ability ?? by.ability, color: opts.color ?? "#ffffff", angle: 0, alive: true, basic: true,
    });
    this.flies.set(id, { at, there });
  }
  private readonly flies = new Map<string, { at: Unit | Vec2; there: () => void }>();
  private stepShots(dt: number): void {
    for (let i = this.shots.length - 1; i >= 0; i--) {
      const p = this.shots[i], { at, there } = this.flies.get(p.id)!;
      const to = "uid" in at ? at.pos : at;
      const dx = to.x - p.pos.x, dy = to.y - p.pos.y, far = Math.hypot(dx, dy), step = (p.speed * dt) / 1000;
      p.target = { ...to };
      if (far > step) {
        p.pos = { x: p.pos.x + (dx / far) * step, y: p.pos.y + (dy / far) * step };
        continue;
      }
      this.shots.splice(i, 1);
      this.flies.delete(p.id);
      there();
    }
  }
  /** Spread on the near side of a point, and looking at it. */
  protected arc(round: Vec2, r: number, n: number, wide = 0.62): Vec2[] {
    return Array.from({ length: n }, (_, i) => {
      const a = Math.PI / 2 + (n > 1 ? i / (n - 1) - 0.5 : 0) * Math.PI * wide;
      return { x: round.x - Math.cos(a) * r * 1.15, y: round.y + Math.sin(a) * r };
    });
  }
}
