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
// clock the procedural sprites already animate on.
// ============================================================================

import type { SpriteMotion } from "@/assets/sprites";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { entranceOf } from "@/engine/SummonFx";
import type { BattleSnapshot, Unit } from "@/types";
import { prefersReducedMotion } from "@/utils/motion";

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
const TOPPLE_BOUNCE = 0.2;
/** A fallen body stays down this long, then fades and leaves the floor clear. */
const DEATH_LINGER = 2.1;
const DEATH_FADE = 0.4;
/** How long the pixel death clip takes; a boss is a lot to bring down. */
const FALL_SEC = 0.6;
const BIG_FALL_SEC = 1.5;
const BIG_LINGER = 3.6;
const DROP_SEC = 0.38;
const DROP_PX = 64;
const LAND_SEC = 0.2;
const POP_SEC = 0.3;
const POP_PX = 14;
const CROUCH_SEC = 0.14;
const STRETCH_SEC = 0.12;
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
  /** Latest flash of any kind, and its strength. */
  flashAt: number;
  flashPeak: number;
  /** Hit-stop window and the pose it holds (NaN until captured). */
  holdUntil: number;
  holdAnim: number;
  holdPhase: number;
  /** Wall time first seen dead; -Infinity if it was already dead when first
   *  seen (nothing to replay); null while alive. */
  deadAt: number | null;
  spawnAt: number;
  spawnKind: number;
  /** attackCooldown at the last tick, the last blow, and the predicted next. */
  cd: number;
  strikeAt: number;
  blowAt: number;
}

const tracks = new Map<string, Track>();
let lastTick = -1;
let lastWall = -Infinity;
let lastTickWall = -Infinity;
/** Wall seconds per sim tick, learned — it follows the 1×/2×/3× speed. */
let tickSec = 0.05;
/** True for the first frame after a reset: what is on the field is just there. */
let baseline = true;
let shakeAt = -Infinity;
let shakeAmp = 0;
/** prefers-reduced-motion, read once per frame: no shake, hops or drop-ins. */
let reduced = false;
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
  lastTickWall = -Infinity;
  baseline = true;
  shakeAt = -Infinity;
}

function addShake(now: number, amp: number): void {
  if (reduced) return;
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
    kx: 0,
    ky: 0,
    flashAt: -Infinity,
    flashPeak: 0,
    holdUntil: -Infinity,
    holdAnim: NaN,
    holdPhase: NaN,
    deadAt: u.state === "dead" ? -Infinity : null,
    spawnAt: -Infinity,
    spawnKind: SPAWN_NONE,
    cd: u.attackCooldown,
    strikeAt: -Infinity,
    blowAt: Infinity,
  };
}

function startHold(t: Track, now: number, hold: number): void {
  if (now >= t.holdUntil) {
    t.holdAnim = NaN;
    t.holdPhase = NaN;
  }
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
  // A boss takes it standing: no slide (and no hop, in unitMotion).
  if (isFirm(u)) t.kx = t.ky = 0;
  if (kill) addShake(now, SHAKE_KILL);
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
  if (advanced) {
    if (lastTick >= 0 && Number.isFinite(lastTickWall)) {
      const sample = (now - lastTickWall) / Math.max(1, snap.tick - lastTick);
      tickSec = tickSec * 0.8 + Math.max(0.01, Math.min(0.2, sample)) * 0.2;
    }
    lastTick = snap.tick;
    lastTickWall = now;
  }

  reduced = prefersReducedMotion();
  const byUid = new Map<string, Unit>();
  for (const u of snap.units) byUid.set(u.uid, u);

  for (const u of snap.units) {
    let t = tracks.get(u.uid);
    if (!t) {
      t = newTrack(u);
      tracks.set(u.uid, t);
      // Units with an entrance of their own (engine/SummonFx: skeletons rising,
      // imps through a rift, ...) arrive that way instead.
      const seenIn = entrances && u.entered;
      if (!baseline && u.state !== "dead" && !reduced && !seenIn && !entranceOf(u, snap.phase)) {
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
      // The cooldown re-arms the tick a blow lands; from what is left of it,
      // predict the next one so the crouch can lead into it.
      if (u.attackCooldown > t.cd) t.strikeAt = now;
      t.cd = u.attackCooldown;
      t.blowAt = now + u.attackCooldown * tickSec;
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
  sprite: SpriteMotion;
  /** Knockback slide, world px — moves the body AND its shadow. */
  dx: number;
  dy: number;
  /** Body raised off the ground (already inside `sprite`); for overlays. */
  lift: number;
  /** 0..1 white hit-flash strength. */
  white: number;
  /** Body opacity (a fallen body fading out). */
  alpha: number;
  /** Fully faded — draw nothing. */
  hidden: boolean;
  dir8: number;
  animPhase: number;
  /** Held `animTime` during a hit-stop (procedural sprites), else null. */
  animTime: number | null;
}

/**
 * Per-unit motion for this frame. `pixel` says whether the unit is drawn from
 * pixel art (vector-only effects are skipped for it); `dir8`/`animPhase` are
 * the Renderer's own values, returned possibly overridden by a hold. A turn is
 * an instant flip, as it always was (the paper-flip turn was tried and removed).
 */
export function unitMotion(
  u: Unit,
  dir8: number,
  animPhase: number,
  pixel: boolean,
  now: number
): UnitMotionFrame {
  const t = tracks.get(u.uid);
  const out: UnitMotionFrame = {
    sprite: {},
    dx: 0,
    dy: 0,
    lift: 0,
    white: 0,
    alpha: 1,
    hidden: false,
    dir8,
    animPhase,
    animTime: null,
  };
  if (!t) return out;
  const dead = u.state === "dead";

  // Hit-stop: hold the pose captured on the first frame of the window.
  if (now < t.holdUntil) {
    if (Number.isNaN(t.holdPhase)) {
      t.holdPhase = animPhase;
      t.holdAnim = u.animTime;
    }
    // Killed while still frozen from the blow before: that pose was a step of its
    // swing, and the same step of its fall is the body on the ground.
    if (!dead) out.animPhase = t.holdPhase;
    out.animTime = t.holdAnim;
  }

  // Knockback + hop, both starting once the freeze ends.
  let lift = 0;
  let sx = 1;
  let sy = 1;
  const k = now - t.hitAt - t.hold;
  if (k >= 0) {
    let push = 0;
    if (t.kill) push = KNOCK_KILL_PX * ease(clamp01(k / 0.12));
    else if (k < KNOCK_OUT) push = KNOCK_PX * ease(k / KNOCK_OUT);
    else if (k < KNOCK_OUT + KNOCK_BACK) push = KNOCK_PX * (1 - ease((k - KNOCK_OUT) / KNOCK_BACK));
    out.dx = t.kx * push;
    out.dy = t.ky * push;
    if (k < HOP_SEC && !reduced && !isFirm(u)) {
      lift += (t.kill ? HOP_KILL_PX : HOP_PX) * Math.sin((Math.PI * k) / HOP_SEC);
    }
  }

  const fl = now - t.flashAt;
  if (fl < FLASH_FULL) out.white = t.flashPeak;
  else if (fl < FLASH_FULL + FLASH_FADE) out.white = t.flashPeak * (1 - (fl - FLASH_FULL) / FLASH_FADE);

  if (dead) {
    const d = t.deadAt === null ? Infinity : now - t.deadAt;
    const linger = lingerOf(u);
    if (d >= linger + DEATH_FADE) out.hidden = true;
    out.alpha = 1 - clamp01((d - linger) / DEATH_FADE);
    const f = d - HOLD_KILL;
    if (!pixel) {
      // Topple backward, land, one small bounce.
      out.sprite.topple = (Math.PI / 2) * clamp01(f / TOPPLE_SEC) ** 2;
      if (f > TOPPLE_SEC && f < TOPPLE_SEC + TOPPLE_BOUNCE) {
        lift += 3 * Math.sin((Math.PI * (f - TOPPLE_SEC)) / TOPPLE_BOUNCE);
      }
    } else {
      // The pixel death clip does the falling; add the bounce as it lands.
      const land = (isBig(u) ? BIG_FALL_SEC : FALL_SEC) * 0.7;
      if (f > land && f < land + 0.18) lift += 2 * Math.sin((Math.PI * (f - land)) / 0.18);
    }
  } else if (t.spawnKind !== SPAWN_NONE) {
    const s = now - t.spawnAt;
    if (t.spawnKind === SPAWN_DROP) {
      if (s < DROP_SEC) lift += DROP_PX * (1 - (s / DROP_SEC) ** 2);
      else if (!pixel && s < DROP_SEC + LAND_SEC) {
        const q = 1 - (s - DROP_SEC) / LAND_SEC;
        sy *= 1 - 0.14 * q;
        sx *= 1 + 0.1 * q;
      }
    } else if (s < POP_SEC) {
      lift += POP_PX * Math.sin((Math.PI * s) / POP_SEC);
    }
    if (s > DROP_SEC + LAND_SEC) t.spawnKind = SPAWN_NONE;
  }

  // Crouch into each blow, stretch out of it (vector art only).
  if (!pixel && !dead && u.animState === "attacking") {
    const dn = t.blowAt - now;
    if (dn > 0 && dn < CROUCH_SEC) {
      const q = ease(1 - dn / CROUCH_SEC);
      sy *= 1 - 0.07 * q;
      sx *= 1 + 0.05 * q;
    }
    const du = now - t.strikeAt;
    if (du >= 0 && du < STRETCH_SEC) {
      const q = 1 - du / STRETCH_SEC;
      sy *= 1 + 0.05 * q;
      sx *= 1 - 0.03 * q;
    }
  }

  out.lift = lift;
  if (lift !== 0) out.sprite.lift = lift;
  if (sx !== 1) out.sprite.sx = sx;
  if (sy !== 1) out.sprite.sy = sy;
  return out;
}

const isBig = (u: Unit): boolean => (getUnitDef(u.defId).battleScale ?? 1) > 1;
const isFirm = (u: Unit): boolean => getUnitDef(u.defId).immovable === true;
const lingerOf = (u: Unit): number => (isBig(u) ? BIG_LINGER : DEATH_LINGER);

/** How far through its fall a dead unit is, 0..1. On the wall clock and not the
 *  sim's `deathFade`: the sim stops on the killing blow that ends a fight, and
 *  whoever took it (the boss, always) would stand there dead on his feet. */
export function fallPhase(u: Unit, now: number): number {
  const t = tracks.get(u.uid);
  if (!t || t.deadAt === null) return clamp01(u.deathFade);
  return clamp01((now - t.deadAt - HOLD_KILL) / (isBig(u) ? BIG_FALL_SEC : FALL_SEC));
}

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
