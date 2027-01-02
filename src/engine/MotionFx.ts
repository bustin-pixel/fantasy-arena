// ============================================================================
// MotionFx — presentation-only battle motion: hit impact + depth.
//
// Watches consecutive snapshots for hits, kills and arrivals and turns them
// into per-unit sprite motion — hit-stop, white hit flash, knockback, hit
// hops, toppling deaths, drop-in landings — plus scene
// effects: hit sparks, dust puffs and a screen shake on kills and crits.
// (Summons with an entrance of their own are left to engine/SummonFx.)
// Picked from the "1 — Impact" + "2 — Depth" mockups (docs/sprite-motion-
// mockups.md); "3 — Flair" was left out.
//
// Like the Renderer's swing/position memos, this READS snapshots and never
// writes them. Nothing here feeds the sim, so determinism is untouched and a
// headless replay never runs it. Time is the wall clock in seconds — the same
// clock everything else in the renderer animates on.
// ============================================================================

import { bigness } from "@/assets/bodies";
import { getUnitDef, GROUND_GIVEN, holdsGround, standsFirm, SUMMONED_UNIT_IDS } from "@/data/units";
import { entranceOf } from "@/engine/SummonFx";
import type { BattleSnapshot, Unit } from "@/types";

// --- tuning (seconds / world px) --------------------------------------------
/** Hit-stop: the struck unit (and a melee attacker) hold their pose. */
const HOLD_HIT = 0.065;
const HOLD_KILL = 0.14;
/** A melee attacker this close freezes with its victim; ranged ones don't. */
const MELEE_HOLD_DIST = 80;
const KNOCK_PX = 5;
const KNOCK_KILL_PX = 9;
const KNOCK_OUT = 0.09;
const KNOCK_BACK = 0.36;
const HOP_SEC = 0.24;
const HOP_PX = 6;
const HOP_KILL_PX = 10;
const FLASH_FULL = 0.07;
const FLASH_FADE = 0.07;
/** A DoT tick flashes softer and never knocks, hops or sparks. */
const FLASH_HIT = 0.9;
const FLASH_DOT = 0.45;
const SPARK_SEC = 0.16;
const DUST_SEC = 0.5;
const TOPPLE_SEC = 0.32;
/** A fallen body stays down this long, then fades and leaves the floor clear. */
const DEATH_LINGER = 2.1;
const DEATH_FADE = 0.4;
/** How long the pixel death clip takes; a boss is a lot to bring down. */
const FALL_SEC = 0.6;
const BIG_FALL_SEC = 1.5;
const BIG_LINGER = 3.6;
const DROP_SEC = 0.38;
const DROP_PX = 64;
const POP_SEC = 0.3;
const POP_PX = 14;
const SHAKE_SEC = 0.22;
const SHAKE_KILL = 3.2;
const SHAKE_CRIT = 1.6;
/** Kills in a brawl would otherwise shake without pause. */
const SHAKE_GAP = 0.4;

const SPAWN_NONE = 0;
const SPAWN_DROP = 1;
const SPAWN_POP = 2;

interface Track {
  /** hitFlash at the last sim tick seen. */
  flash: number;
  /** Latest direct hit (or kill): when, how hard, and which way it pushes. */
  hitAt: number;
  kill: boolean;
  hold: number;
  kx: number;
  ky: number;
  /** So much of the push, and of the hop, it takes: a boss none, a knight on his feet a part. */
  gives: number;
  /** Latest flash of any kind, and its strength. */
  flashAt: number;
  flashPeak: number;
  /** Hit-stop window and the pose it holds (NaN until captured). */
  holdUntil: number;
  holdPhase: number;
  /** Wall time first seen dead; -Infinity if it was already dead when first
   *  seen (nothing to replay); null while alive. */
  deadAt: number | null;
  spawnAt: number;
  spawnKind: number;
}

const tracks = new Map<string, Track>();
let lastTick = -1;
let lastWall = -Infinity;
/** True for the first frame after a reset: what is on the field is just there. */
let baseline = true;
let shakeAt = -Infinity;
let shakeAmp = 0;
const seenTexts = new Set<string>();

interface Burst {
  x: number;
  y: number;
  at: number;
}
const sparks: Burst[] = [];
const dusts: Burst[] = [];

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (v: number) => v * v * (3 - 2 * v);

function reset(): void {
  tracks.clear();
  seenTexts.clear();
  sparks.length = 0;
  dusts.length = 0;
  lastTick = -1;
  baseline = true;
  shakeAt = -Infinity;
}

function addShake(now: number, amp: number): void {
  const left = now - shakeAt;
  if (left < SHAKE_GAP && amp <= shakeAmp) return;
  shakeAt = now;
  shakeAmp = amp;
}

/** True when this tick's damage came from a burn/poison tick, not a blow:
 *  the DoT countdown re-arms to its interval the tick it deals damage. One tick
 *  of slack covers a frame that saw the snapshot a tick late. */
function isDotTick(u: Unit): boolean {
  return u.effects.some(
    (e) =>
      e.damagePerTick != null &&
      e.tickInterval != null &&
      e.tickCountdown != null &&
      e.tickCountdown >= e.tickInterval - 1
  );
}

function newTrack(u: Unit): Track {
  return {
    flash: u.hitFlash,
    hitAt: -Infinity,
    kill: false,
    hold: 0,
    gives: 1,
    kx: 0,
    ky: 0,
    flashAt: -Infinity,
    flashPeak: 0,
    holdUntil: -Infinity,
    holdPhase: NaN,
    deadAt: u.state === "dead" ? -Infinity : null,
    spawnAt: -Infinity,
    spawnKind: SPAWN_NONE,
  };
}

function startHold(t: Track, now: number, hold: number): void {
  if (now >= t.holdUntil) t.holdPhase = NaN;
  t.holdUntil = Math.max(t.holdUntil, now + hold);
}

function registerHit(
  u: Unit,
  t: Track,
  byUid: Map<string, Unit>,
  now: number,
  kill: boolean
): void {
  const dot = isDotTick(u);
  t.flashAt = now;
  t.flashPeak = dot ? FLASH_DOT : FLASH_HIT;
  if (dot) return;

  const src = u.attackedByUid ? byUid.get(u.attackedByUid) : undefined;
  // Self-inflicted (an expiring illusion) or source unknown: it still falls,
  // but nothing struck it, so no push, spark, freeze or shake.
  if (!src || src.uid === u.uid) return;

  const vx = u.pos.x - src.pos.x;
  const vy = u.pos.y - src.pos.y;
  const len = Math.hypot(vx, vy);
  t.kx = len > 0.5 ? vx / len : -u.facing;
  t.ky = len > 0.5 ? vy / len : 0;
  t.hitAt = now;
  t.kill = kill;
  t.hold = kill ? HOLD_KILL : HOLD_HIT;
  startHold(t, now, t.hold);

  // A melee attacker freezes with its victim — that shared beat is the
  // "crunch". A ranged shooter is elsewhere mid-animation; leave it alone.
  if (len <= MELEE_HOLD_DIST) {
    const st = tracks.get(src.uid);
    if (st) startHold(st, now, t.hold);
  }

  // Spark on the side that was struck, at chest height.
  sparks.push({ x: u.pos.x - t.kx * 10, y: u.pos.y - 4 - t.ky * 6, at: now });
  // A boss takes it standing (no slide, no hop), a knight who holds his ground half of it, for as long as he lives.
  t.gives = standsFirm(u) ? 0 : holdsGround(u) && !kill ? GROUND_GIVEN : 1;
  t.kx *= t.gives;
  t.ky *= t.gives;
  if (kill) addShake(now, SHAKE_KILL);
}

/** Struck for show, in a scene before the fight: nothing in the simulation knows of it. */
export function strikeForShow(u: Unit, by: Unit, now: number): void {
  const t = tracks.get(u.uid);
  if (!t || u.state === "dead") return;
  registerHit({ ...u, attackedByUid: by.uid }, t, new Map([[by.uid, by]]), now, false);
  t.flashPeak = FLASH_DOT; // (Somebody is reading.)
}

/**
 * Advance the memo to this snapshot. Call once per frame, before drawing.
 * `entrances`: monsters that made their own way in were SEEN doing so
 * (engine/EntranceFx), so they do not drop in on top of that.
 */
export function observeMotion(snap: BattleSnapshot, now: number, entrances = false): void {
  // A new match (the tick ran backwards) or a long gap (another screen, a
  // backgrounded tab) restarts the memo, so nothing replays on return.
  if (snap.tick < lastTick || now - lastWall > 1) reset();
  lastWall = now;

  const advanced = snap.tick !== lastTick;
  lastTick = snap.tick;

  const byUid = new Map<string, Unit>();
  for (const u of snap.units) byUid.set(u.uid, u);

  for (const u of snap.units) {
    let t = tracks.get(u.uid);
    if (!t) {
      t = newTrack(u);
      tracks.set(u.uid, t);
      // Units with an entrance of their own (engine/SummonFx: skeletons rising,
      // imps through a rift, ...) arrive that way instead; what a boss grows comes
      // up as engine/TreantFx draws it, and the second Warden steps out of the first.
      const seenIn = entrances && u.entered;
      if (!baseline && u.state !== "dead" && !seenIn && !u.growth && !u.warden?.half && !entranceOf(u, snap.phase)) {
        t.spawnAt = now;
        // Any other summon appears beside its summoner with a small pop;
        // anything deployed (or a wave's arrival) drops in from above.
        const pop = snap.phase === "battle" && SUMMONED_UNIT_IDS.has(u.defId);
        t.spawnKind = pop ? SPAWN_POP : SPAWN_DROP;
        dusts.push({ x: u.pos.x, y: u.pos.y, at: pop ? now : now + DROP_SEC });
      }
      continue;
    }

    if (u.state === "dead") {
      if (t.deadAt === null) {
        // The killing blow zeroes hitFlash in the sim, so a kill is read off
        // the state change instead.
        t.deadAt = now;
        if (u.eaten) continue; // gone, and nobody struck it
        registerHit(u, t, byUid, now, true);
        dusts.push({ x: u.pos.x + t.kx * KNOCK_KILL_PX, y: u.pos.y, at: now + t.hold + TOPPLE_SEC });
      }
    } else if (t.deadAt !== null) {
      t.deadAt = null; // resurrected
      t.kill = false;
    }

    if (advanced) {
      if (u.state !== "dead" && u.hitFlash > 0 && u.hitFlash >= t.flash) {
        registerHit(u, t, byUid, now, false);
      }
      t.flash = u.hitFlash;
    }
  }

  // Big crits shake too.
  for (const ft of snap.floatingTexts) {
    if (seenTexts.has(ft.id)) continue;
    seenTexts.add(ft.id);
    if (!baseline && ft.kind === "crit") addShake(now, SHAKE_CRIT);
  }
  if (seenTexts.size > 400) {
    const live = new Set(snap.floatingTexts.map((f) => f.id));
    for (const id of seenTexts) if (!live.has(id)) seenTexts.delete(id);
  }

  for (const uid of tracks.keys()) if (!byUid.has(uid)) tracks.delete(uid);
  for (let i = sparks.length - 1; i >= 0; i--) if (now - sparks[i].at > SPARK_SEC) sparks.splice(i, 1);
  for (let i = dusts.length - 1; i >= 0; i--) if (now - dusts[i].at > DUST_SEC) dusts.splice(i, 1);
  baseline = false;
}

/** What the Renderer applies to one unit this frame. */
export interface UnitMotionFrame {
  /** Knockback slide, world px — moves the body AND its shadow. */
  dx: number;
  dy: number;
  /** Body raised off the ground, world px. */
  lift: number;
  /** 0..1 white hit-flash strength. */
  white: number;
  /** Body opacity (a fallen body fading out). */
  alpha: number;
  /** Fully faded — draw nothing. */
  hidden: boolean;
  dir8: number;
  animPhase: number;
}

/**
 * Per-unit motion for this frame. `dir8`/`animPhase` are the Renderer's own
 * values, returned possibly overridden by a hold. A turn is
 * an instant flip, as it always was (the paper-flip turn was tried and removed).
 */
export function unitMotion(u: Unit, dir8: number, animPhase: number, now: number): UnitMotionFrame {
  const t = tracks.get(u.uid);
  const out: UnitMotionFrame = {
    dx: 0,
    dy: 0,
    lift: 0,
    white: 0,
    alpha: 1,
    hidden: false,
    dir8,
    animPhase,
  };
  if (!t) return out;
  const dead = u.state === "dead";

  // Hit-stop: hold the pose captured on the first frame of the window.
  if (now < t.holdUntil) {
    if (Number.isNaN(t.holdPhase)) t.holdPhase = animPhase;
    // Killed while still frozen from the blow before: that pose was a step of its
    // swing, and the same step of its fall is the body on the ground.
    if (!dead) out.animPhase = t.holdPhase;
  }

  // Knockback + hop, both starting once the freeze ends.
  let lift = 0;
  const k = now - t.hitAt - t.hold;
  if (k >= 0) {
    let push = 0;
    if (t.kill) push = KNOCK_KILL_PX * ease(clamp01(k / 0.12));
    else if (k < KNOCK_OUT) push = KNOCK_PX * ease(k / KNOCK_OUT);
    else if (k < KNOCK_OUT + KNOCK_BACK) push = KNOCK_PX * (1 - ease((k - KNOCK_OUT) / KNOCK_BACK));
    out.dx = t.kx * push;
    out.dy = t.ky * push;
    if (k < HOP_SEC && t.gives > 0) {
      lift += (t.kill ? HOP_KILL_PX : HOP_PX) * t.gives * Math.sin((Math.PI * k) / HOP_SEC);
    }
  }

  const fl = now - t.flashAt;
  if (fl < FLASH_FULL) out.white = t.flashPeak;
  else if (fl < FLASH_FULL + FLASH_FADE) out.white = t.flashPeak * (1 - (fl - FLASH_FULL) / FLASH_FADE);

  // (So much of him in white all the time would be all there is to see.)
  if (u.defId === "demon_king") out.white *= 0.4;
  if (u.defId === "demon_prince") out.white *= 0.5;
  if (u.defId === "kings_hand") out.white *= 0.3;
  if (u.defId === "demon_giant") out.white *= 0.12;

  if (dead) {
    const d = t.deadAt === null ? Infinity : now - t.deadAt;
    const linger = lingerOf(u);
    if (d >= linger + DEATH_FADE) out.hidden = true;
    out.alpha = 1 - clamp01((d - linger) / DEATH_FADE);
    const f = d - holdOf(u) + burstAt(u) * BIG_FALL_SEC;
    // The death clip does the falling; add the bounce as it lands.
    const land = (isBig(u) ? BIG_FALL_SEC : FALL_SEC) * 0.7;
    if (f > land && f < land + 0.18) lift += 2 * Math.sin((Math.PI * (f - land)) / 0.18);
  } else if (t.spawnKind !== SPAWN_NONE) {
    const s = now - t.spawnAt;
    if (t.spawnKind === SPAWN_DROP) {
      if (s < DROP_SEC) lift += DROP_PX * (1 - (s / DROP_SEC) ** 2);
    } else if (s < POP_SEC) {
      lift += POP_PX * Math.sin((Math.PI * s) / POP_SEC);
    }
    if (s > DROP_SEC) t.spawnKind = SPAWN_NONE;
  }

  out.lift = lift;
  return out;
}

const isBig = (u: Unit): boolean => bigness(u) > 1;
const lingerOf = (u: Unit): number => (u.rival || u.yields || stays !== null && u.defId === stays && u.team === "player" && !u.spawnedBy ? Infinity : isBig(u) ? BIG_LINGER : DEATH_LINGER);
let stays: string | null = null;
/** One of the band whose body does not fade (engine/SealFx). (Nor does a rival's: it gets up again, hooks/scenesRivals.) */
export const keepsLying = (defId: string | null): void => void (stays = defId);

/** How far through its fall a dead unit is, 0..1. On the wall clock and not the
 *  sim's `deathFade`: the sim stops on the killing blow that ends a fight, and
 *  whoever took it (the boss, always) would stand there dead on his feet. */
export function fallPhase(u: Unit, now: number): number {
  const t = tracks.get(u.uid);
  if (!t || t.deadAt === null) return clamp01(u.deathFade);
  return clamp01(burstAt(u) + (now - t.deadAt - holdOf(u)) / (isBig(u) ? BIG_FALL_SEC : FALL_SEC));
}
/** Whoever has swollen up until he burst (engine/BossMoves) goes straight to the
 *  part of his fall where he does. */
const burstAt = (u: Unit): number => (u.bossMove?.id === "bursting" ? 3 / 8 : 0);
const holdOf = (u: Unit): number => (burstAt(u) > 0 || u.bossMove?.id === "comes_apart" ? 0 : HOLD_KILL);

/** Seconds since a unit was first seen dead. */
export function deadFor(u: Unit, now: number): number {
  const at = tracks.get(u.uid)?.deadAt;
  return at === null || at === undefined ? Infinity : now - at;
}

/** Something heavy came down. */
export const shakeRoom = (now: number, amp: number): void => addShake(now, amp);

/** Screen-shake offset in world px (zero almost always). */
export function shakeOffset(now: number): { x: number; y: number } {
  const u = now - shakeAt;
  if (u < 0 || u >= SHAKE_SEC) return { x: 0, y: 0 };
  const a = shakeAmp * (1 - u / SHAKE_SEC);
  return { x: a * Math.sin(now * 90), y: a * 0.6 * Math.cos(now * 77) };
}

/** Live sparks and dust puffs, each with its 0..1 progress. */
export function motionParticles(now: number): {
  sparks: { x: number; y: number; p: number }[];
  dusts: { x: number; y: number; p: number }[];
} {
  const live = (list: Burst[], dur: number) =>
    list
      .filter((b) => now >= b.at && now - b.at < dur)
      .map((b) => ({ x: b.x, y: b.y, p: (now - b.at) / dur }));
  return { sparks: live(sparks, SPARK_SEC), dusts: live(dusts, DUST_SEC) };
}

/** Test/dev hook: forget everything. */
export function resetMotion(): void {
  reset();
  lastWall = -Infinity;
}
