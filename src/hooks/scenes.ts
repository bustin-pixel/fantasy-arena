// ============================================================================
// Where and how each survivor is found (data/survivors): the stagings. A scene
// with a fight to follow ends with everybody on their marks.
// ============================================================================

import type { Unit, Vec2 } from "@/types";
import { farewell, survivorOf, type FoundHow, type SceneLine } from "@/data/survivors";
import { showUnit } from "@/entities/createUnit";
import type { SceneShow } from "@/engine/SceneFx";
import { clock } from "@/engine/Clock";
import { shakeRoom } from "@/engine/MotionFx";
import { playSfx } from "@/audio/sfx";
import { CAMP_POINT, warband } from "./OutroCinematic";
import { BEYOND, StillFrozen } from "./scenesFound";
import { TalkScene, type Stage } from "./TalkScene";

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

/** The Warrior: back to the door, and the last three of a horde round him. He cuts them down as the band comes in. */
class LastStand extends TalkScene {
  private static readonly DOOR: Vec2 = { x: 240, y: 158 };
  private static readonly BLOWS = [900, 1900, 2900];
  private felled = 0;
  constructor(stage: Stage, private readonly them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, [them, ...rest], lines, true, onOver);
    const { DOOR, BLOWS } = LastStand;
    them.pos = { ...DOOR };
    this.walkIn(rest, this.arc(DOOR, 132, rest.length, 0.5));
    for (const [i, [x, y]] of [[-40, 22], [42, 20], [2, 46]].entries()) {
      const foe = showUnit("zombie_shambler", "enemy", { x: DOOR.x + x, y: DOOR.y + y }, `scene${i}`);
      this.actors.push(foe);
      this.look(foe, DOOR);
      this.strike(foe, 1300, 300 + i * 350, BLOWS[i]);
    }
    this.look(them, this.actors[0].pos);
    this.strike(them, 1000, BLOWS[0], BLOWS[2] + 520);
  }
  protected moves(): void {
    const foe = this.actors[this.felled];
    if (!foe || this.clock < LastStand.BLOWS[this.felled]) return;
    foe.hp = 0;
    foe.state = "dead";
    this.felled++;
  }
  /** He turns to the next one in time for the blow. */
  step(dt: number): void {
    super.step(dt);
    const next = this.actors[this.felled];
    if (next && this.clock > (LastStand.BLOWS[this.felled - 1] ?? 0) + 420) this.look(this.them, next.pos);
  }
  protected begins(): boolean {
    return this.clock > LastStand.BLOWS[2] + 700 && this.there();
  }
  protected cue(cue: NonNullable<SceneLine["cue"]>): void {
    if (cue === "to_arms") playSfx("snarl", 0.75);
  }
}

/** The Fire Mage: the last light in a dark room, and eyes all round it. */
class LastFire extends TalkScene {
  private static readonly LIGHT = 128;
  private static readonly LOW = 92;
  private light = LastFire.LIGHT;
  private towards = LastFire.LIGHT;
  private flared: number | null = null;
  constructor(stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, [them, ...rest], lines, true, onOver);
    them.pos = { x: CAMP_POINT.x, y: CAMP_POINT.y - 46 };
    this.look(them, { x: them.pos.x, y: them.pos.y + 50 });
    this.walkIn(rest, this.arc(CAMP_POINT, 64, rest.length, 0.72));
  }
  protected begins(): boolean {
    return this.there();
  }
  protected cue(cue: NonNullable<SceneLine["cue"]>): void {
    if (cue === "fire_sinks") {
      this.towards = LastFire.LOW;
      playSfx("snarl", 0.7);
    }
    if (cue === "fire_flares") this.flare();
  }
  private flare(): void {
    if (this.flared !== null) return;
    this.flared = 0;
    playSfx("flaresUp");
  }
  next(): void {
    super.next();
    // (Found again: nobody has the time for all of it.)
    if (!this.talk()) this.flare();
  }
  protected moves(dt: number): void {
    if (this.flared !== null) this.light += (this.flared += dt) * dt * 0.0011;
    else this.light += clamp(this.towards - this.light, -0.03 * dt, 0.03 * dt);
  }
  show(): SceneShow {
    const out = this.light > 820;
    return {
      fire: { x: CAMP_POINT.x, y: CAMP_POINT.y, doused: out },
      dark: out ? null : { x: CAMP_POINT.x, y: CAMP_POINT.y, r: this.light, eyes: this.flared === null ? "watch" : "gone" },
    };
  }
}

/** The boss of The Depths is down, and something is still moving in there. */
class Belly extends TalkScene {
  private static readonly HEAVES = [500, 1050, 1500];
  private static readonly OUT = 1950;
  private readonly body: Unit | undefined;
  private readonly at: Vec2;
  private readonly lands: Vec2;
  private heaved = 0;
  private leapt = false;
  constructor(stage: Stage, private readonly freed: string, band: Unit[], along: string[], onOver: () => void) {
    super(stage, band, farewell("depths", freed, along), false, onOver);
    this.body = [...stage.units].reverse().find((u) => u.team === "enemy" && u.defId === "bloater");
    this.at = { ...(this.body?.pos ?? { x: 240, y: 250 }) };
    this.lands = { x: clamp(this.at.x + (this.at.x < 240 ? 50 : -50), 90, 390), y: clamp(this.at.y + 78, 240, 560) };
  }
  protected begins(): boolean {
    return this.leapt && this.clock > Belly.OUT + 1250 && this.there();
  }
  protected moves(): void {
    const { HEAVES, OUT } = Belly;
    if (this.heaved < HEAVES.length && this.clock >= HEAVES[this.heaved]) {
      this.heaved++;
      playSfx("slimeSquish", 0.8 + this.heaved * 0.12);
      for (const u of this.band) if (u.state !== "dead") this.look(u, this.at);
    }
    const since = this.clock - (HEAVES[this.heaved - 1] ?? Infinity);
    if (this.body) this.body.pos = { x: this.at.x + (since >= 0 && since < 260 ? [3, -3, 2, -1][Math.floor(since / 65)] : 0), y: this.at.y - (since >= 0 && since < 130 ? 2 : 0) };
    if (!this.leapt && this.clock >= OUT) this.leap();
    const out = this.band.find((u) => u.defId === this.freed);
    if (this.leapt && out && !out.thrown && this.clock > OUT + 560 && this.clock < OUT + 620) {
      playSfx("roar");
      this.strike(out, 900, 30, OUT + 1100);
      // Room for him, and a look at what came out.
      const near = this.band.filter((u) => u !== out && u.state !== "dead");
      const spots = this.arc(this.lands, 76, near.length, near.length > 3 ? 0.9 : 0.6);
      near.sort((a, b) => a.pos.x - b.pos.x).forEach((u, i) => this.walk(u, { x: clamp(spots[i].x, 44, 436), y: clamp(spots[i].y, 200, 640) }));
    }
  }
  private leap(): void {
    this.leapt = true;
    playSfx("splatter");
    shakeRoom(clock(), 6);
    this.vfx.push({ id: "scene-burst", kind: "slam", pos: { ...this.at }, life: 30, maxLife: 30, color: "#a8c434", look: "boss_burst", r: 44 });
    const out = showUnit(this.freed, "player", this.at, `scene-${this.freed}`);
    out.survivor = true;
    this.stage.units.push(out);
    // (Whoever he had eaten of the others comes along.)
    const all = [out, ...this.band.filter((u) => u.survivor && u.eaten)];
    this.band.push(out);
    all.forEach((u, i) => {
      u.eaten = undefined;
      u.deathFade = 0;
      u.hp = Math.max(1, u.hp);
      u.state = u.animState = "idle";
      u.pos = { ...this.at };
      const to = { x: clamp(this.lands.x + [0, 64, -64][i % 3], 60, 420), y: this.lands.y + (i ? 24 : 0) };
      u.thrown = { from: { ...this.at }, to, t: 0, ticks: 11, leap: true };
      this.look(u, to);
    });
  }
}

/** Nobody came out of anybody: whoever walked along has something to say. */
class Farewell extends TalkScene {
  constructor(stage: Stage, band: Unit[], lines: SceneLine[], onOver: () => void) {
    super(stage, band, lines, false, onOver);
  }
  protected begins(): boolean {
    return this.clock > 500;
  }
}

const STAGINGS: Record<Exclude<FoundHow, "belly">, new (stage: Stage, them: Unit, rest: Unit[], lines: SceneLine[], onOver: () => void) => TalkScene> = {
  last_stand: LastStand,
  last_fire: LastFire,
  ...BEYOND,
};

/** Somebody is found in this room. `met`: for the second time; `stuck`: and cannot be helped. */
export function foundScene(stage: Stage, found: string, met: boolean, stuck: boolean, onOver: () => void): TalkScene | null {
  const who = survivorOf(found);
  const band = warband(stage.units);
  if (stuck && who?.needs) return new StillFrozen(stage, found, band, met ? [{ who: "hero", says: who.needs.again }] : who.needs.stuck, onOver);
  const them = band.find((u) => u.survivor && u.defId === found);
  if (!who || who.how === "belly" || !them) return null;
  const rest = band.filter((u) => u !== them);
  const along = rest.filter((u) => u.survivor).map((u) => u.defId);
  const lines = met ? [{ who: found, says: who.again ?? "" }] : who.tells?.(along) ?? [];
  return new STAGINGS[who.how](stage, them, rest, lines, onOver);
}

/** The boss is down. `freed`: who comes to light with that. */
export function lastScene(stage: Stage, dungeonId: string, freed: string | null, onOver: () => void): TalkScene | null {
  const band = warband(stage.units);
  const along = band.filter((u) => u.survivor);
  if (!freed && along.length === 0) return null;
  // Whoever of them fell gets up again: this is as far as they had to come.
  for (const u of along) {
    if (u.state !== "dead" || u.eaten) continue;
    u.deathFade = 0;
    u.hp = Math.max(1, u.hp);
    u.state = u.animState = "idle";
  }
  const names = along.map((u) => u.defId);
  return freed ? new Belly(stage, freed, band, names, onOver) : new Farewell(stage, band, farewell(dungeonId, null, names), onOver);
}
