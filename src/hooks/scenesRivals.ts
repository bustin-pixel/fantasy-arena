// ============================================================================
// How the rivals come, and what they say when they have lost (data/rivals).
// Before the fight everybody ends on their marks; after it, whoever gives in gets up
// as one of the warband, and whoever does not is gone.
// ============================================================================

import type { Unit, Vec2 } from "@/types";
import type { SceneLine } from "@/data/survivors";
import { RIVALS, type RivalId } from "@/data/rivals";
import { clock } from "@/engine/Clock";
import { shakeRoom } from "@/engine/MotionFx";
import { facingOf } from "@/engine/Renderer";
import { makeEffect } from "@/engine/StatusEffectSystem";
import { showUnit } from "@/entities/createUnit";
import { playSfx } from "@/audio/sfx";
import { warband } from "./OutroCinematic";
import { FIELD_HEIGHT } from "@/utils/constants";
import { pose, TalkScene, type Stage } from "./TalkScene";

type Cue = NonNullable<SceneLine["cue"]>;
const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));
const NOWHERE: Vec2 = { x: 240, y: -400 };
const SPOT: Vec2 = { x: 240, y: 236 };

abstract class Comes extends TalkScene {
  /** (Whoever hides by nature is to be seen while there is talk.) */
  private readonly hides: Unit["effects"];
  protected readonly waits: Vec2;
  constructor(stage: Stage, protected readonly foe: Unit, band: Unit[], lines: readonly SceneLine[], onOver: () => void, r: number) {
    super(stage, [foe, ...band], lines, true, onOver);
    this.waits = { ...foe.pos };
    this.hides = foe.effects.filter((e) => e.type === "stealth");
    foe.effects = foe.effects.filter((e) => e.type !== "stealth");
    foe.pos = { ...NOWHERE };
    this.walkIn(band, this.arc(SPOT, r, band.length, 0.5).map((p) => ({ x: clamp(p.x, 46, 434), y: p.y })));
  }
  protected arrives(at: Vec2): void {
    this.foe.pos = { ...at };
    this.look(this.foe, { x: at.x, y: at.y + 60 });
    for (const u of this.band) if (u !== this.foe && u.state !== "dead") this.look(u, at);
  }
  protected closes(): void {
    this.foe.effects.push(...this.hides);
  }
}

/** Nobody there. And then there is. */
class Ambush extends Comes {
  private stood: number | null = null;
  private out: number | null = null;
  constructor(stage: Stage, foe: Unit, band: Unit[], lines: readonly SceneLine[], onOver: () => void) {
    super(stage, foe, band, lines, onOver, 138);
  }
  protected moves(): void {
    if (this.stood === null && this.there()) this.stood = this.clock;
    if (this.stood !== null && this.out === null && this.clock > this.stood + 700) {
      this.out = this.clock;
      this.smoke(SPOT, () => this.arrives(SPOT));
    }
  }
  protected begins(): boolean {
    return this.out !== null && this.clock > this.out + 850;
  }
  protected closes(): void {
    this.smoke(this.foe.pos, () => {
      // (Out of sight, not just a step away: the fight finds it where it waits.)
      super.closes();
      this.foe.pos = { ...NOWHERE };
      this.stays(this.foe);
    });
    this.hold(Ambush.SMOKE);
  }
}

/** Sent in through the front gate, and sorry about it. */
class Sent extends Comes {
  private static readonly IN = 2100;
  private here = false;
  constructor(stage: Stage, foe: Unit, band: Unit[], lines: readonly SceneLine[], onOver: () => void) {
    super(stage, foe, band, lines, onOver, 138);
    this.enters(foe.defId, "north", { x: SPOT.x, y: 150 }, 500, Sent.IN, "n");
  }
  protected moves(): void {
    if (this.here || this.actors.length === 0) return;
    // (Whoever came in was for show: from here on it is the one who fights.)
    this.here = true;
    const { pos } = this.actors.splice(0, 1)[0];
    this.arrives(pos);
    this.walk(this.foe, SPOT);
  }
  protected begins(): boolean {
    return this.here && this.there();
  }
}

/** The Orc is in the middle of it already (engine/KillRace): everybody else stands still while he talks. */
class Barges extends TalkScene {
  constructor(stage: Stage, foe: Unit, lines: readonly SceneLine[], onOver: () => void) {
    super(stage, [foe], lines, true, onOver);
    const near = warband(stage.units).filter((u) => u !== foe && u.state !== "dead");
    near.sort((p, q) => Math.hypot(p.pos.x - foe.pos.x, p.pos.y - foe.pos.y) - Math.hypot(q.pos.x - foe.pos.x, q.pos.y - foe.pos.y));
    this.look(foe, near[0]?.pos ?? SPOT);
    playSfx("roar");
    shakeRoom(clock(), 5);
    this.strike(foe, 900, 300, 680);
  }
  protected begins(): boolean {
    return this.clock > 1000;
  }
}
/** He has stormed in. `met`: he has done so before. */
export function raceScene(stage: Stage, met: boolean, onOver: () => void): TalkScene | null {
  const foe = stage.units.find((u) => u.rival && u.defId === "orc");
  const { meets, again } = RIVALS.orc;
  return foe ? new Barges(stage, foe, met ? [{ who: "orc", says: again }] : meets[0], onOver) : null;
}

const COMING: Record<Exclude<RivalId, "orc">, new (stage: Stage, foe: Unit, band: Unit[], lines: readonly SceneLine[], onOver: () => void) => TalkScene> = {
  assassin: Ambush,
  warlock: Sent,
};

/** Somebody has been waiting here. `met`: it says what it says when it has won before. */
export function rivalScene(stage: Stage, unit: RivalId, before: number, met: boolean, onOver: () => void): TalkScene | null {
  const foe = stage.units.find((u) => u.rival && u.defId === unit);
  if (!foe || unit === "orc") return null;
  const { meets, again } = RIVALS[unit];
  const lines = met ? [{ who: unit, says: again }] : meets[Math.min(before, meets.length - 1)];
  return new COMING[unit](stage, foe, warband(stage.units), lines, onOver);
}

/** How it goes on for somebody who has had enough: it comes along, or is gone, in smoke or on its own feet. */
type Ends = "joins" | "smoke" | "runs";

/** It lies there, and gets up again. (The Orc may be on his feet still.) */
class Beaten extends TalkScene {
  /** Its body lies there, and then its death runs backwards: slowly the Warlock's, whom the King lets go of. */
  private static readonly LIES = 1000;
  private readonly rises: number;
  private foe: Unit | null = null;
  private readonly at: Vec2;
  private gone = false;
  private up = 0;
  /** Whoever leaves on foot goes the way the warband came, and does not stroll. */
  private static readonly RUNS = 260;
  private runs: Vec2 | null = null;
  constructor(stage: Stage, private readonly was: Unit, band: Unit[], lines: readonly SceneLine[], private readonly way: Ends, onOver: () => void) {
    super(stage, band, lines, false, onOver);
    // (Nobody listens as a sheep.)
    for (const u of band) u.effects = u.effects.filter((e) => e.type !== "polymorph");
    if (was.state === "dead") was.reforms = 0;
    this.rises = was.defId === "warlock" ? 1500 : 750;
    this.at = { x: clamp(was.pos.x, 110, 370), y: clamp(was.pos.y, 210, 440) };
    const near = band.filter((u) => u.state !== "dead");
    const spots = this.arc(this.at, 96, near.length, near.length > 3 ? 0.8 : 0.55);
    near.sort((a, b) => a.pos.x - b.pos.x).forEach((u, i) => this.walk(u, { x: clamp(spots[i].x, 44, 436), y: clamp(spots[i].y, 200, 640) }, 350));
  }
  protected moves(dt: number): void {
    const { was, stage, runs } = this;
    if (runs && this.foe) {
      const { pos } = this.foe, far = Math.hypot(runs.x - pos.x, runs.y - pos.y), step = (Beaten.RUNS * dt) / 1000;
      if (far > step) this.foe.pos = { x: pos.x + ((runs.x - pos.x) / far) * step, y: pos.y + ((runs.y - pos.y) / far) * step };
      pose(this.foe, "moving", dt);
      return;
    }
    if (this.foe || this.gone) return;
    if (was.reforms === undefined) return this.stands(was);
    if (was.defId === "warlock" && was.reforms === 0 && this.clock > Beaten.LIES) playSfx("prayerHeard");
    was.reforms = clamp((this.clock - Beaten.LIES) / this.rises, 0, 1);
    if (was.reforms < 1) return;
    const foe = showUnit(was.defId, "enemy", was.pos, `scene-${was.defId}`);
    Object.assign(foe, { team: was.team, rival: true, entered: true, level: was.level, maxHp: was.maxHp, hp: Math.max(1, Math.round(was.maxHp * 0.12)), raised: was.raised });
    if (was.team === "enemy") foe.effects = [makeEffect("stun", { source: foe.uid, durationSec: 600 })];
    stage.units.splice(stage.units.indexOf(was), 1, foe);
    this.stands(foe);
  }
  /** Out at the bottom, past the others with the most room. */
  private wayOut(from: Vec2): Vec2 {
    const others = this.band.filter((u) => u.state !== "dead");
    const room = (to: Vec2): number => {
      const [dx, dy] = [to.x - from.x, to.y - from.y];
      return Math.min(999, ...others.map(({ pos }) => {
        const t = Math.max(0, Math.min(1, ((pos.x - from.x) * dx + (pos.y - from.y) * dy) / (dx * dx + dy * dy)));
        return Math.hypot(from.x + dx * t - pos.x, from.y + dy * t - pos.y);
      }));
    };
    const ways = [40, 140, 240, 340, 440].map((x) => ({ x, y: FIELD_HEIGHT + 90 }));
    return ways.reduce((a, b) => (room(b) > room(a) + 1 ? b : a));
  }
  private stands(foe: Unit): void {
    this.foe = foe;
    this.band.push(foe);
    // (It looks the way it did, lying there.)
    this.headings.set(foe.uid, facingOf(this.was, new Map()));
    this.up = this.clock;
    if (Math.hypot(foe.pos.x - this.at.x, foe.pos.y - this.at.y) > 6) this.walk(foe, this.at);
  }
  protected begins(): boolean {
    return !!this.foe && this.clock > this.up + 900 && this.there();
  }
  private wakes(): void {
    if (this.foe) this.foe.effects = [];
  }
  protected cue(cue: Cue): void {
    if (cue === "comes_to") this.wakes();
  }
  protected closes(): void {
    const { foe, stage } = this;
    if (!foe) return;
    this.wakes();
    if (this.way === "joins") {
      foe.team = "player";
      foe.survivor = true;
      foe.rival = undefined;
      playSfx("unlockFanfare");
      this.hold(700);
      return;
    }
    this.gone = true;
    if (this.way === "runs") {
      playSfx("roar");
      this.band.splice(this.band.indexOf(foe), 1);
      this.runs = this.wayOut(foe.pos);
      this.look(foe, this.runs);
      foe.runsBack = 1;
      const ms = (Math.hypot(this.runs.x - foe.pos.x, this.runs.y - foe.pos.y) / Beaten.RUNS) * 1000;
      this.in(ms, () => stage.units.splice(stage.units.indexOf(foe), 1));
      this.hold(ms);
      return;
    }
    this.smoke(foe.pos, () => {
      this.band.splice(this.band.indexOf(foe), 1);
      stage.units.splice(stage.units.indexOf(foe), 1);
    });
    this.hold(Beaten.SMOKE);
  }
}

export function beatenScene(stage: Stage, unit: RivalId, before: number, joins: boolean, onOver: () => void): TalkScene | null {
  const was = stage.units.find((u) => u.rival && u.defId === unit);
  const { beaten } = RIVALS[unit];
  return was ? new Beaten(stage, was, warband(stage.units), beaten[Math.min(before, beaten.length - 1)], joins ? "joins" : "smoke", onOver) : null;
}

/** The room is empty, and the Orc has counted. */
export function countedScene(stage: Stage, { ours, his }: { ours: number; his: number }, onOver: () => void): TalkScene | null {
  const orc = stage.units.find((u) => u.rival && u.defId === "orc");
  const { race, beaten } = RIVALS.orc;
  const lines = ours > his ? beaten[0] : ours === his ? race!.same : race!.fewer;
  const told = lines.map((l) => ({ ...l, says: l.says.replace("{ours}", String(ours)).replace("{his}", String(his)) }));
  return orc ? new Beaten(stage, orc, warband(stage.units).filter((u) => u !== orc), told, ours >= his ? "joins" : "runs", onOver) : null;
}
