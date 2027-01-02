// ============================================================================
// OutroCinematic — the post-victory "continue deeper" campfire scene. Once a
// Depths match resolves, MatchController.tick() is a no-op but the rAF loop
// keeps painting snapshots, and snapshot() shares LIVE unit references — so
// this little lerper runs the whole scene purely client-side:
//
// The warband is whoever the player fielded (`warband`): what they summoned
// goes as soon as the room is won (`dismissSummons`).
//
//   1. gatherAtCamp — the warband (INCLUDING fallen heroes, picked back up:
//      un-faded, set to 1 HP) walks into a ring around the campfire at the
//      arena's center, and everyone heals up while the fire burns.
//   2. walkOff — on the player's arrow pick, the band files off-screen in
//      that direction, each hero keeping their lane.
//
// The same lerper also runs two mid-descent beats while the sim is held:
//   • walkIn — the floor-ENTRY march-in: the warband, fielded on the previous
//     floor's marks, files in from the bottom edge (the other half of walkOff).
//   • braceToRow — the boss BRACE: survivors pull back into a centered row to
//     face an incoming boss, then the fight resumes from that formation.
//
// Deliberately NOT MovementSystem: that tick assumes live-combat invariants
// (targeting, separation, aggro) and would fight a scripted stroll. And
// determinism is moot here — the outcome is decided and the rewards were
// granted at resolution; nothing downstream reads these positions or the
// cosmetic revive/heal.
//
// It also advances animTime/animState itself (AnimationSystem lives inside
// the now-dormant tick), so the walk cycle actually plays.
// ============================================================================

import type { Unit, Vec2 } from "@/types";
import { FIELD_HEIGHT, FIELD_WIDTH, TICK_MS } from "@/utils/constants";
import type { ChestTier } from "@/meta/economy";
import type { FloorChest } from "@/engine/Renderer";
import { stepThrown } from "@/engine/BossMoves";
import { OPEN_AT, RATTLE_MS } from "@/assets/chestPixels";
import { dir8Index } from "@/assets/imageSprites";
import { BORN_LEGENDARY } from "@/data/feuds";

/** Presentational stroll speed (field px/s) — unhurried victors. */
const WALK_SPEED = 120;
/** How close counts as "on your mark". Kept sub-pixel because `finish()` SNAPS
 *  everyone to their exact slot: any hero who stopped short of it pops that far
 *  the instant the slowest one lands, and the whole band visibly hitches
 *  together. Overshoot isn't a risk to guard against — the step below clamps to
 *  1, so a hero closer than one frame of travel lands exactly on the mark. */
const ARRIVE_DIST = 0.5;
/** If someone gets stuck (shouldn't happen — nothing collides), end anyway. */
const FAILSAFE_MS = 4500;
/** Campfire healing: wounds close over ~2.2s at the fire. */
const HEAL_MS = 2200;

export type OutroDir = "up" | "left" | "right";

/** Where the campfire burns, in 480×720 field coords. */
export const CAMP_POINT: Vec2 = { x: FIELD_WIDTH / 2, y: FIELD_HEIGHT * 0.55 };
/** Where the reward chest sits — up-field, ABOVE the campfire, so the band
 *  gathers in front of it (nearer the camera) then walks down to the fire. */
export const CHEST_POINT: Vec2 = { x: FIELD_WIDTH / 2, y: FIELD_HEIGHT * 0.44 };
/** How far past the field edge a hero must walk to be "gone". */
const OFFSCREEN = 80;
/** Leaving through a way of the pixel arena: a little brisker than the stroll,
 *  one after the other, setting off just before it is fully open. */
const LEAVE_SPEED = 140;
const LEAVE_APART_MS = 230;
const LEAVE_AFTER_MS = 450;
/** The room goes dark over the last of it. */
const LEAVE_DARK_MS = 280;
const LEAVE_FAILSAFE_MS = 9000;

/** The path through a way for somebody in `lane` (−1 or 1): to its mouth, then
 *  on until out of sight. From engine/ArenaStage. */
export type WayPath = (lane: number) => { mouth: Vec2; beyond: Vec2 };

/** How many more there are than a warband (whoever was found on the way): they take more room. */
const more = (n: number): number => Math.max(0, n - 4);

/** Mimics AnimationSystem's pose bookkeeping for one presentational unit. */
function setPose(u: Unit, state: "idle" | "moving", dtMs: number): void {
  u.state = state;
  if (u.animState !== state) {
    u.animState = state;
    u.animTime = 0;
  }
  u.animTime += dtMs / 1000;
}

/** The slice of SimState the cinematic owns after resolution. Structural —
 *  pass the controller's state; only these fields are touched. */
export interface OutroScene {
  units: Unit[];
  floatingTexts: { life: number }[];
  projectiles: unknown[];
  vfx: { life: number }[];
}

/** A swing still under way when the fight ended is finished within this. */
const LAST_SWING_MS = 450;

/** Won in this room, and on the way to the keep: back the way the band came in (data/feuds: `fire`). */
const goesHome = (u: Unit): boolean => !!u.survivor && BORN_LEGENDARY.has(u.defId);

/** The moments between the last blow and whatever comes next. The sim has
 *  stopped, so without this the standing freeze mid-swing under numbers that
 *  hang in the air. Once a frame; `sinceMs` counts from the end of the fight. */
export function settleField(scene: OutroScene, dtMs: number, sinceMs: number): void {
  const ticks = dtMs / TICK_MS;
  for (const list of [scene.floatingTexts, scene.vfx]) {
    for (const x of list) x.life -= ticks;
    for (let i = list.length - 1; i >= 0; i--) if (list[i].life <= 0) list.splice(i, 1);
  }
  scene.projectiles.length = 0;
  const king = scene.units.find((u) => u.defId === "demon_king" && u.state === "dead");
  for (const u of scene.units) {
    if (u.state === "dead") continue;
    // Whoever is in the air comes down.
    if (u.thrown) stepThrown(u, ticks);
    if (u.animState === "attacking" && sinceMs < LAST_SWING_MS && u.attackCooldown > ticks) {
      u.attackCooldown -= ticks;
      u.animTime += dtMs / 1000;
    } else if (!backsOff(u, king, dtMs, sinceMs)) {
      setPose(u, "idle", dtMs);
    }
  }
}

/** The floor is about to give way under the Fallen King (engine/DemonFx): whoever stands where
 *  the hole will be, or his hands on its edge, gets out of there while he kneels. */
const HOLE = { x: 150, y: 172, from: 700, speed: 80 };
function backsOff(u: Unit, king: Unit | undefined, dtMs: number, sinceMs: number): boolean {
  if (!king || u.thrown || sinceMs < HOLE.from) return false;
  const out = { x: (u.pos.x - king.pos.x) / HOLE.x, y: (u.pos.y - king.pos.y) / HOLE.y };
  if (Math.hypot(out.x, out.y) >= 1) return false;
  // The shortest way out; from right in front of him, straight back.
  const way = { x: out.x / HOLE.x, y: (out.y || 0.01) / HOLE.y };
  const far = Math.hypot(way.x, way.y);
  const step = (HOLE.speed * dtMs) / 1000 / far;
  u.pos = { x: Math.min(FIELD_WIDTH - 40, Math.max(40, u.pos.x + way.x * step)), y: u.pos.y + way.y * step };
  setPose(u, "moving", dtMs);
  return true;
}

/** Who the player fielded, each in the body they have now: the Slime Knight
 *  comes back as a new unit, spawned like any summon, and leaves the old body
 *  behind. */
export function warband(units: readonly Unit[]): Unit[] {
  const mine = units.filter((u) => u.team === "player");
  const band = mine.filter((u) => !u.spawnedBy);
  for (const u of mine) {
    if (!u.spawnedBy) continue;
    const i = band.findIndex((b) => b.defId === u.defId && b.state === "dead");
    if (i >= 0) band[i] = u;
  }
  return band;
}

/** Their summons stand a moment longer than the last enemy, then fade: gone
 *  before the result card or the chest shows (ceremony, LAST_DOWN_MS). */
const SUMMONS_STAY_MS = 200;
const SUMMONS_FADE_MS = 500;

/** The room is won and its summons go. Once a frame, `sinceMs` from the end of
 *  the fight: how much of each still shows (by uid), and off the field with them
 *  once it is nothing. Null when there are none. */
export function dismissSummons(scene: { units: Unit[] }, sinceMs: number): ReadonlyMap<string, number> | null {
  const band = new Set(warband(scene.units));
  const going = scene.units.filter((u) => u.team === "player" && u.state !== "dead" && !band.has(u));
  if (going.length === 0) return null;
  const alpha = 1 - Math.max(0, sinceMs - SUMMONS_STAY_MS) / SUMMONS_FADE_MS;
  if (alpha > 0) return new Map(going.map((u) => [u.uid, Math.min(1, alpha)]));
  for (const u of going) scene.units.splice(scene.units.indexOf(u), 1);
  return null;
}

/** One reward chest on the floor (the reward beat fields one; a treasure room
 *  fields three). Each opens on its own tap and advances its own lid clock. */
interface ChestState {
  point: Vec2;
  tier: ChestTier;
  opened: boolean;
  clock: number; // ms since this chest's open tap
  /** Free-running since the chest was fielded — unlike `clock` it advances while
   *  the chest is still shut, which is what drives the legendary idle aura. */
  ambient: number;
  revealed: boolean;
  onReveal: (() => void) | null;
  /** This one hides something (data/roomSecrets): it is let out so many ms after the
   *  tap. A mimic's chest is no longer there then: that WAS the mimic. */
  springs?: { at: number; vanishes: boolean };
  gone?: boolean;
  /** Somebody made off with what was in it. */
  empty?: boolean;
}
function makeChestState(point: Vec2, tier: ChestTier): ChestState {
  return {
    point,
    tier,
    opened: false,
    clock: 0,
    ambient: 0,
    revealed: false,
    onReveal: null,
  };
}

export class OutroCinematic {
  private units: Unit[];
  private fallenFoes: Unit[];
  private scene: OutroScene;
  private targets = new Map<string, Vec2>();
  private onDone: (() => void) | null = null;
  private elapsed = 0;
  /** While true, step() closes everyone's wounds toward full HP. */
  private healing = false;
  /** Campfire lifecycle: unlit → burning (rest/heal) → doused (charred logs +
   *  smoke, as the band breaks camp and marches out). */
  private fire: "out" | "lit" | "doused" = "out";
  /** Where settled units turn to look (the chest, then the fire). Null during
   *  walk-off so they keep facing their exit. */
  private facePoint: Vec2 | null = CAMP_POINT;
  /** Which of the 8 pixel-sprite facings each walker shows, by uid. The match is
   *  over, so `targetUid` is stale (it names a corpse, or nothing) and the
   *  Renderer's usual "look at your target" would spin or lock the band. */
  private headings = new Map<string, number>();

  // -- On-floor reward chest(s): one for the reward beat, three in a treasure
  //    room. Empty until a gather-at-chest(s) call. --
  private chestList: ChestState[] = [];

  /** Captures the player's WHOLE warband — survivors and the fallen alike
   *  (the fallen get picked back up at the campfire). */
  constructor(scene: OutroScene) {
    this.scene = scene;
    this.units = scene.units.filter((u) => u.team === "player");
    this.fallenFoes = scene.units.filter((u) => u.team === "enemy");
  }

  /** Walk the warband into an arc IN FRONT of a reward chest that materializes
   *  up-field, all facing it. No heal yet — the fire does that. `onSettled`
   *  fires once the band has gathered at the chest.
   *
   *  `reviveFallen` (default true): the fallen are picked back up and join the
   *  gather, since the campfire heals everyone next. The boss's Dungeon-Cleared
   *  chest passes false — there's no fire, the run is over, so the fallen stay
   *  down where they lie and only the survivors walk up to the chest. */
  gatherAtChest(tier: ChestTier, onSettled: () => void, reviveFallen = true): void {
    this.bandOnly();
    this.sweepStaleVfx();
    if (reviveFallen) this.reviveFallen();
    const spot = this.chestSpot();
    this.chestList = [makeChestState(spot, tier)];
    this.facePoint = spot;
    // Only the living walk when the fallen stay down; the arc spreads over them.
    const movers = reviveFallen
      ? this.units
      : this.units.filter((u) => u.state !== "dead");
    this.begin(this.arcBefore(spot, 46 + more(movers.length) * 15, movers), onSettled, movers);
  }

  /** Up-field in the middle; where the floor broke under the Fallen King, clear of the hole. */
  private chestSpot(): Vec2 {
    const king = this.scene.units.find((u) => u.defId === "demon_king" && u.state === "dead");
    return { x: CHEST_POINT.x, y: king ? Math.min(FIELD_HEIGHT * 0.7, Math.max(CHEST_POINT.y, king.pos.y + 142)) : CHEST_POINT.y };
  }

  /** Treasure room: materialize N chests spread across the up-field and gather
   *  the band in an arc in front of the whole hoard (no heal — no fire yet). */
  gatherAtChests(tiers: ChestTier[], onSettled: () => void): void {
    this.reviveAndClear();
    const n = tiers.length;
    const spacing = 112;
    this.chestList = tiers.map((tier, i) => {
      const x = CHEST_POINT.x + (i - (n - 1) / 2) * spacing;
      // Shallow arc: outer chests sit a touch lower (nearer the camera).
      const y = CHEST_POINT.y + Math.abs(i - (n - 1) / 2) * 12;
      return makeChestState({ x, y }, tier);
    });
    this.facePoint = CHEST_POINT;
    this.begin(this.beforeHoard(), onSettled);
  }

  /** From here on it is the warband's scene: no summon walks along, and none
   *  that fell is picked back up. */
  private bandOnly(): void {
    dismissSummons(this.scene, Infinity);
    // Whoever was in the air or in somebody's grip as it ended is on the floor by now.
    for (const u of this.units) {
      if (u.thrown && u.state !== "dead") u.pos = { ...u.thrown.to };
      u.thrown = u.heldBy = undefined;
    }
    this.units = warband(this.scene.units);
  }

  /** Sweep the battlefield of stale damage floats, frozen projectiles and vfx
   *  (the sim tick that ages them is a post-victory no-op). */
  private sweepStaleVfx(): void {
    this.scene.floatingTexts.length = 0;
    this.scene.projectiles.length = 0;
    this.scene.vfx.length = 0;
  }

  /** Pick the fallen back up (cosmetic): back on their feet at a sliver of HP,
   *  the fire does the rest. Skipped on the boss's Dungeon-Cleared chest — with
   *  no campfire the fallen simply stay down. */
  private reviveFallen(): void {
    for (const u of this.units) {
      if (u.state === "dead") {
        u.deathFade = 0;
        u.hp = Math.max(1, u.hp);
        setPose(u, "idle", 0);
      }
    }
  }

  /** Sweep stale vfx and pick the fallen back up — the chest gathers' default
   *  and the treasure-room hoard. */
  private reviveAndClear(): void {
    this.bandOnly();
    this.sweepStaleVfx();
    this.reviveFallen();
  }

  /** The player tapped the (single) chest — Phase-1 convenience for openChestAt(0). */
  openChest(onReveal: () => void): void {
    this.openChestAt(0, onReveal);
  }

  /** Start chest `index`'s lid animation. `onReveal` fires once at the reveal
   *  beat (lid fully open). Idempotent — extra taps mid-open are ignored. */
  openChestAt(index: number, onReveal: () => void): void {
    const c = this.chestList[index];
    if (!c || c.opened) return;
    c.opened = true;
    c.clock = 0;
    c.revealed = false;
    c.onReveal = onReveal;
  }

  /** The same for the chest that hides something: `onOut` fires when it is to be let
   *  out — a mimic at the end of the rattle, the goblin once the lid is up. */
  springChestAt(index: number, kind: "mimic" | "goblin", onOut: () => void): void {
    const c = this.chestList[index];
    if (!c || c.opened) return;
    this.openChestAt(index, onOut);
    c.springs = kind === "mimic" ? { at: RATTLE_MS, vanishes: true } : { at: OPEN_AT, vanishes: false };
  }

  /** The goblin has climbed out with what was in his. */
  clearOut(): void {
    for (const c of this.chestList) if (c.springs && !c.springs.vanishes) c.empty = true;
  }

  /** The warband has something to fight or to chase: from here on the simulation moves
   *  it, and this scene only keeps the chests. */
  handOver(): void {
    this.onDone = null;
    this.targets.clear();
    this.headings.clear();
    this.away = true;
  }
  handedOver(): boolean {
    return this.away;
  }
  private away = false;

  /** Over: whoever fell is picked up, and they gather at the hoard again. */
  takeBack(): void {
    this.away = false;
    this.reviveAndClear();
    this.facePoint = CHEST_POINT;
    this.begin(this.beforeHoard(), () => {});
  }
  private beforeHoard(): Vec2[] {
    return this.arcBefore({ x: CHEST_POINT.x, y: CHEST_POINT.y + 20 }, 60 + more(this.units.length) * 8);
  }

  /** Chest world points + open state, for tap hit-testing. (None can be opened while
   *  there is a fight.) */
  chestPoints(): { index: number; point: Vec2; opened: boolean }[] {
    return this.chestList.map((c, index) => ({
      index,
      point: c.point,
      opened: c.opened || this.away,
    }));
  }

  /** True once every gathered chest has been opened (treasure-room gate). */
  allChestsOpened(): boolean {
    return this.chestList.length > 0 && this.chestList.every((c) => c.opened);
  }

  /** The chests' render state (null until gathered). Advanced by step(); the
   *  render loop passes it to renderBattle, which y-sorts each body with the
   *  units. An array so a treasure room fields three. */
  chests(): FloorChest[] | null {
    if (this.chestList.length === 0) return null;
    return this.chestList.filter((c) => !c.gone).map((c) => ({
      x: c.point.x,
      y: c.point.y,
      tier: c.tier,
      t: c.opened ? c.clock : 0,
      opening: c.opened,
      clock: c.ambient,
      empty: c.empty,
    }));
  }

  /** Pick up the fallen, walk everyone into a ring around the campfire, and
   *  start the heal-up. `onDone` fires when the band has settled at the fire
   *  (healing keeps ticking afterwards, while the arrows are up). */
  gatherAtCamp(onDone: () => void): void {
    this.bandOnly();
    // Sweep the battlefield: stale damage floats, frozen projectiles and vfx
    // would otherwise hang mid-air forever (the sim tick that ages them is a
    // post-victory no-op). Enemy corpses melt away in step() instead.
    this.scene.floatingTexts.length = 0;
    this.scene.projectiles.length = 0;
    this.scene.vfx.length = 0;
    for (const u of this.units) {
      if (u.state === "dead") {
        // Picked up by their comrades: back on their feet at a sliver of HP
        // (the fire does the rest). Purely cosmetic — the match is over.
        u.deathFade = 0;
        u.hp = Math.max(1, u.hp);
        setPose(u, "idle", 0);
      }
    }
    this.healing = true;
    this.fire = "lit";
    this.facePoint = CAMP_POINT;
    this.begin(this.ringAround(CAMP_POINT, 38 + more(this.units.length) * 7), onDone);
  }

  /** Pixel-sprite facings for the units this scene is directing: the way they
   *  walk, then the chest or fire once settled. The render loop passes it to
   *  renderBattle; a unit not in here faces its target as usual. */
  facings(): ReadonlyMap<string, number> {
    return this.headings;
  }

  /** Turn a settled unit's pixel sprite to the current focus, if there is one
   *  (a walk-off has none: they keep facing their exit). */
  private faceFocus(u: Unit): void {
    const fp = this.facePoint;
    if (fp) this.headings.set(u.uid, dir8Index(fp.x - u.pos.x, fp.y - u.pos.y));
  }

  /** The campfire's world position + state while the scene is playing (else
   *  null) — the render loop passes it to renderBattle, which y-sorts it with
   *  the units. `doused` swaps the flame for charred logs + a smoke wisp. */
  campfire(): { x: number; y: number; doused: boolean } | null {
    if (this.fire === "out") return null;
    return { x: CAMP_POINT.x, y: CAMP_POINT.y, doused: this.fire === "doused" };
  }

  /** File off-screen in the chosen direction, each hero keeping their lane.
   *  Douses the campfire first — the band breaks camp (charred logs + smoke
   *  remain), which also stops heroes crossing the center from appearing to
   *  walk through the flame. */
  walkOff(dir: OutroDir, onDone: () => void, path?: WayPath): void {
    this.fire = "doused";
    this.healing = false;
    this.facePoint = null;
    if (path) {
      this.leaveBy(dir, path, onDone);
      return;
    }
    const slots = this.units.map((u): Vec2 => {
      if (goesHome(u)) return { x: u.pos.x, y: FIELD_HEIGHT + OFFSCREEN };
      if (dir === "up") return { x: u.pos.x, y: -OFFSCREEN };
      if (dir === "left") return { x: -OFFSCREEN, y: u.pos.y };
      return { x: FIELD_WIDTH + OFFSCREEN, y: u.pos.y };
    });
    this.begin(slots, onDone);
  }

  /** The band's way out, once it has set off; the arena opens it. */
  private exit: { dir: OutroDir; clock: number; len: number; onDone: () => void } | null = null;
  private legs = new Map<string, { at: number; to: number; from: Vec2; dest: Vec2; dir8: number }[]>();

  /** Which way the band is leaving by (null: it is not, or there are no ways). */
  leaving(): OutroDir | null {
    return this.exit?.dir ?? null;
  }

  /** True for the last moment of the walk, while the room goes dark. */
  goingDark(): boolean {
    return !!this.exit && this.exit.clock > this.exit.len - LEAVE_DARK_MS;
  }

  /** File out through a way: nearest first, two abreast, a step apart. */
  private leaveBy(dir: OutroDir, path: WayPath, onDone: () => void): void {
    const near = (u: Unit) => (dir === "up" ? u.pos.y : dir === "left" ? u.pos.x : -u.pos.x);
    const order = this.units
      .filter((u) => u.state !== "dead" && !goesHome(u))
      .sort((a, b) => near(a) - near(b) || a.pos.x - b.pos.x);
    this.legs.clear();
    let len = 0;
    order.forEach((u, i) => {
      const { mouth, beyond } = path(i % 2 ? 1 : -1);
      len = Math.max(len, this.walks(u, [mouth, beyond], LEAVE_AFTER_MS + i * LEAVE_APART_MS));
    });
    // (Nobody waits for whoever goes the other way.)
    this.units.filter((u) => u.state !== "dead" && goesHome(u)).forEach((u, i) => {
      this.walks(u, [{ x: u.pos.x + (FIELD_WIDTH / 2 - u.pos.x) * 0.5, y: FIELD_HEIGHT - 120 }, { x: FIELD_WIDTH / 2 + (i ? 30 : -14), y: FIELD_HEIGHT + OFFSCREEN }], 120 + i * 500);
    });
    this.onDone = null;
    this.exit = { dir, clock: 0, len: Math.min(LEAVE_FAILSAFE_MS, len), onDone };
  }

  /** …by these two spots, from `at` on. When it will be there. */
  private walks(u: Unit, by: readonly [Vec2, Vec2], at: number): number {
    const pts = [{ ...u.pos }, ...by];
    this.legs.set(
      u.uid,
      [0, 1].map((k) => {
        const [from, dest] = [pts[k], pts[k + 1]];
        const to = at + (Math.hypot(dest.x - from.x, dest.y - from.y) / LEAVE_SPEED) * 1000;
        const leg = { at, to, from, dest, dir8: dir8Index(dest.x - from.x, dest.y - from.y) };
        at = to;
        return leg;
      })
    );
    this.headings.set(u.uid, this.legs.get(u.uid)![0].dir8);
    return at;
  }

  private stepExit(dtMs: number): void {
    const e = this.exit!;
    e.clock += dtMs;
    for (const u of this.units) {
      const legs = this.legs.get(u.uid);
      if (!legs) continue;
      const leg = legs.find((l) => e.clock >= l.at && e.clock < l.to);
      if (leg) {
        const f = (e.clock - leg.at) / (leg.to - leg.at);
        u.pos.x = leg.from.x + (leg.dest.x - leg.from.x) * f;
        u.pos.y = leg.from.y + (leg.dest.y - leg.from.y) * f;
        if (Math.abs(leg.dest.x - leg.from.x) > 2) u.facing = leg.dest.x < leg.from.x ? -1 : 1;
        this.headings.set(u.uid, leg.dir8);
        setPose(u, "moving", dtMs);
      } else if (e.clock >= legs[1].to) {
        u.pos.x = legs[1].dest.x;
        u.pos.y = legs[1].dest.y;
      } else setPose(u, "idle", dtMs);
    }
    // The way stays open and the room dark until the next floor takes over, so
    // `exit` is kept; only the callback is spent.
    if (e.clock >= e.len) {
      const cb = e.onDone;
      e.onDone = () => {};
      cb();
    }
  }

  /** Floor-entry march-in (the twin of walkOff): the warband files in from the
   *  bottom edge onto the marks they ALREADY occupy (fielded at construction).
   *  The sim is held until this resolves, so moving these live refs is invisible
   *  to combat; `onDone` releases that hold. Each hero keeps their column
   *  (target.x = start.x, so dx = 0 and the walk never flips `facing`, which
   *  four kits read for spawn-side offsets) and is normalized to the player
   *  default on arrival — battle-start state is byte-identical to a manual
   *  placement on the same marks. */
  walkIn(onDone: () => void): void {
    this.facePoint = null;
    const marks = this.units.map((u): Vec2 => ({ x: u.pos.x, y: u.pos.y }));
    // Drop each hero below the field edge (keeping their column), lightly
    // staggered so they file in rather than pop up in one rigid line.
    this.units.forEach((u, i) => {
      u.pos.y = FIELD_HEIGHT + OFFSCREEN + i * 24;
    });
    this.begin(marks, () => {
      for (const u of this.units) {
        u.facing = -1;
        setPose(u, "idle", 0);
      }
      onDone();
    });
  }

  /** Boss brace: the surviving warband pulls back into a centered row to face an
   *  incoming boss (or rare). Targets are the controller's DETERMINISTIC row slots
   *  (keyed by uid) — the engine re-snaps to them on release, so this is purely the
   *  visual lerp. Only the living move; corpses stay where they fell. */
  braceToRow(targets: { uid: string; pos: Vec2 }[], onDone: () => void): void {
    this.facePoint = null;
    const byUid = new Map(targets.map((t) => [t.uid, t.pos]));
    const movers = this.units.filter(
      (u) => u.state !== "dead" && byUid.has(u.uid)
    );
    const slots = movers.map((u) => byUid.get(u.uid)!);
    this.begin(slots, onDone, movers);
    // They back away with their eyes on the entrance, not on their marks: leave
    // the facing to the Renderer (no target = up-field, where the boss comes in).
    this.headings.clear();
  }

  /** Advance the scene. Called once per rAF frame with real (unscaled) dt. */
  step(dtMs: number): void {
    // Reward chest(s): advance each opened lid and fire its one-shot reveal the
    // instant it lands.
    for (const c of this.chestList) {
      c.ambient += dtMs; // always — an unopened legendary chest still glows
      if (!c.opened) continue;
      c.clock += dtMs;
      if (!c.revealed && c.clock >= (c.springs?.at ?? OPEN_AT)) {
        c.revealed = true;
        c.gone = c.springs?.vanishes;
        const cb = c.onReveal;
        c.onReveal = null;
        cb?.();
      }
    }
    if (this.healing) {
      for (const u of this.units) {
        if (u.state === "dead") continue;
        u.hp = Math.min(u.maxHp, u.hp + (u.maxHp * dtMs) / HEAL_MS);
      }
      // Enemy corpses finish fading out — the field clears around the camp.
      for (const foe of this.fallenFoes) {
        if (foe.state === "dead" && foe.deathFade < 1) {
          foe.deathFade = Math.min(1, foe.deathFade + dtMs / 700);
        }
      }
    }
    if (this.exit) {
      this.stepExit(dtMs);
      return;
    }
    if (!this.onDone) return;
    this.elapsed += dtMs;
    let allArrived = true;
    for (const u of this.units) {
      const t = this.targets.get(u.uid);
      if (!t || u.state === "dead") continue;
      const dx = t.x - u.pos.x;
      const dy = t.y - u.pos.y;
      const dist = Math.hypot(dx, dy);
      if (dist <= ARRIVE_DIST) {
        setPose(u, "idle", dtMs);
        // Settled: turn to face the current focus (the chest, then the fire).
        const fp = this.facePoint;
        if (fp && Math.abs(fp.x - u.pos.x) > 2) {
          u.facing = fp.x < u.pos.x ? -1 : 1;
        }
        this.faceFocus(u);
        continue;
      }
      allArrived = false;
      const step = Math.min(1, (WALK_SPEED * dtMs) / 1000 / dist);
      u.pos.x += dx * step;
      u.pos.y += dy * step;
      if (Math.abs(dx) > 2) u.facing = dx < 0 ? -1 : 1;
      setPose(u, "moving", dtMs);
    }
    if (allArrived || this.elapsed >= FAILSAFE_MS) this.finish();
  }

  /** Snap everyone to their marks and fire the pending callback (everybody is
   *  there, or the failsafe). Safe to call repeatedly. */
  finish(): void {
    const cb = this.onDone;
    if (!cb) return;
    this.onDone = null;
    for (const u of this.units) {
      const t = this.targets.get(u.uid);
      if (!t || u.state === "dead") continue;
      u.pos.x = t.x;
      u.pos.y = t.y;
      setPose(u, "idle", 0);
      this.faceFocus(u);
    }
    cb();
  }

  private begin(
    slots: Vec2[],
    onDone: () => void,
    movers: Unit[] = this.units
  ): void {
    this.targets.clear();
    movers.forEach((u, i) => {
      const t = slots[i];
      this.targets.set(u.uid, t);
      // The walk is a straight line, so one heading holds for all of it. Taken
      // once here rather than per frame so a path on the edge between two
      // facings can't flicker.
      const dx = t.x - u.pos.x;
      const dy = t.y - u.pos.y;
      if (Math.hypot(dx, dy) > ARRIVE_DIST) {
        this.headings.set(u.uid, dir8Index(dx, dy));
      }
    });
    this.elapsed = 0;
    this.onDone = onDone;
    // Nobody to walk: resolve immediately so the flow still advances.
    if (movers.length === 0) this.finish();
  }

  /** Evenly spread slots on a ring (single unit stands just south of it). */
  private ringAround(center: Vec2, radius: number): Vec2[] {
    const n = this.units.length;
    if (n <= 1) return [{ x: center.x, y: center.y + radius }];
    return this.units.map((_, i) => {
      const a = -Math.PI / 2 + (i * 2 * Math.PI) / n;
      return {
        x: center.x + Math.cos(a) * radius,
        y: center.y + Math.sin(a) * radius,
      };
    });
  }

  /** Fan the band across the near (south) side of a point, so everyone stands
   *  in FRONT of the chest (nobody behind it). A lone hero stands due south. */
  private arcBefore(center: Vec2, radius: number, movers: Unit[] = this.units): Vec2[] {
    const n = movers.length;
    if (n <= 1) return [{ x: center.x, y: center.y + radius }];
    const spread = Math.PI * (0.82 + 0.04 * more(n)); // arc width, centered on due south (+y)
    const start = Math.PI / 2 - spread / 2;
    return movers.map((_, i) => {
      const a = start + (i / (n - 1)) * spread;
      return {
        x: center.x + Math.cos(a) * radius,
        y: center.y + Math.sin(a) * radius,
      };
    });
  }
}
