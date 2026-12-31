// ============================================================================
// SpellFx — presentation-only spell effects: heals, casting wind-ups, spells
// in flight, ground slams, shield bubbles and stun stars. Picked from the
// spell-effects mockup (docs/spell-effects-mockups.md): all four sets, minus
// the lifesteal wisps (lifesteal stays a bare green number).
//
// Like MotionFx it READS snapshots and never writes them. It diffs consecutive
// snapshots for presentation tags the sim leaves (Vfx.look, FloatingText.tick),
// cast bars ending, shields breaking and stuns starting, then plays each one on
// the wall clock. Nothing here feeds the sim, so determinism is untouched and a
// headless replay never runs it.
//
// Unlike MotionFx it also DRAWS — it is Renderer-side code, like Renderer.ts,
// and only ever touches the context it is handed:
//   drawSpellGround   — marks on the floor, under every unit
//   drawUnitBack/Front — per-unit layers (stun stars behind / bubble + stars in front)
//   drawSpellOverlay  — light, sparkles and particles in front of the units
// (What flies is engine/ShotFx.)
// All positions are world px; time is wall-clock seconds.
// ============================================================================

import { bigness } from "@/assets/bodies";
import { getUnitDef, VISAGE_IDS } from "@/data/units";
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { TICK_RATE } from "@/utils/constants";
import { prefersReducedMotion } from "@/utils/motion";
import { around, type Area } from "@/engine/PixelPass";

type Ctx = CanvasRenderingContext2D;

// --- geometry (world px, before boss scale) ---------------------------------
/** Body centre -> feet (the sprite's shadow line). Feet never move with scale. */
const FEET = 26;
/** Body centre -> where stun stars orbit (just above the head). */
const HEAD = 29;
const BUBBLE_R = 23;

// --- tuning (seconds / world px) --------------------------------------------
const RIBBON_SEC = 0.14;
const HEAL_SEC = 1.3;
const CROSS_SEC = 0.95;
/** The cross stands this far over the feet of somebody of ordinary size. */
const CROSS_UP = 78;
/** The miracle's ring: px a second, and for how long. */
const RING_SPEED = 520;
const RING_SEC = 0.55;
const TICK_SEC = 0.85;
const CAST_LIFT = 5;
const RELEASE_SEC = 0.3;
const FIZZLE_SEC = 0.2;
const IMPACT_SEC = 1.3;
const SCORCH_SEC = 3;
const FROST_PATCH_SEC = 2.5;
const SLAM_SEC = 2.2;
const SLAM_HOP_SEC = 0.32;
const SLAM_HOP_PX = 9;
const SHIELD_IN = 0.18;
const SHIELD_OUT = 0.2;
const SHATTER_SEC = 0.85;
const STUN_IN = 0.12;
const STUN_OUT = 0.2;
/** A caster has raised its staff after this long, or after most of a short cast. */
const RAISE_SEC = 0.4;

const PI2 = Math.PI * 2;
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => t * t * (3 - 2 * t);
const easeOut = (t: number) => 1 - (1 - t) * (1 - t);
/** Fixed per-particle scatter — presentation only, never the sim's RNG. */
const rnd = (i: number, k = 0) => {
  const x = Math.sin(i * 127.1 + k * 311.7 + 0.5) * 43758.5453;
  return x - Math.floor(x);
};

// --- memo ---------------------------------------------------------------------

interface HealFx {
  at: number;
  uid: string;
  fromUid?: string;
  rgb: string;
  hot: boolean;
  grace?: "mercy" | "miracle";
  /** Seconds till it gets there, if not as long as the ribbon takes. */
  wait?: number;
  /** Where it landed, for when the target is gone. */
  x: number;
  y: number;
}
interface TickFx {
  at: number;
  uid: string;
}
interface ImpactFx {
  at: number;
  frost: boolean;
  /** Body centre of the unit struck; its feet are FEET below. */
  x: number;
  y: number;
}
interface SlamFx {
  at: number;
  x: number;
  y: number;
  uid?: string;
}
interface CastTrack {
  p: number;
  at: number;
  /** How long it takes to raise the staff. */
  raise: number;
  hex: string;
  rgb: string;
}
interface CastEnd {
  at: number;
  uid: string;
  x: number;
  y: number;
  hex: string;
  rgb: string;
  released: boolean;
}
interface ShieldTrack {
  since: number;
  hitAt: number;
  /** Angle from the unit toward whoever struck the bubble. */
  hitAng: number;
}
interface ShieldEnd {
  at: number;
  uid: string;
  x: number;
  cy: number;
  r: number;
  floor: number;
  broke: boolean;
}

const heals: HealFx[] = [];
const ticks: TickFx[] = [];
const impacts: ImpactFx[] = [];
const slams: SlamFx[] = [];
const casts = new Map<string, CastTrack>();
const castEnds: CastEnd[] = [];
/** The Mage's ghosts that have been seen. */
const ghosts = new Set<string>();
const shields = new Map<string, ShieldTrack>();
const shieldEnds: ShieldEnd[] = [];
const stuns = new Map<string, number>();
const stunEnds = new Map<string, number>();
/** hitFlash at the last sim tick seen, to spot a fresh hit on a bubble. */
const flashes = new Map<string, number>();
const seenVfx = new Set<string>();
const seenTexts = new Set<string>();
let units = new Map<string, Unit>();
let lastTick = -1;
let lastWall = -Infinity;
/** True for the first frame after a reset: what is on the field is just there. */
let baseline = true;
/** prefers-reduced-motion, read once per frame: casters and slam victims stay grounded. */
let reduced = false;

export function resetSpells(): void {
  heals.length = 0;
  ticks.length = 0;
  impacts.length = 0;
  slams.length = 0;
  casts.clear();
  castEnds.length = 0;
  ghosts.clear();
  shields.clear();
  shieldEnds.length = 0;
  stuns.clear();
  stunEnds.clear();
  flashes.clear();
  seenVfx.clear();
  seenTexts.clear();
  units = new Map();
  lastTick = -1;
  baseline = true;
}

// --- helpers ------------------------------------------------------------------

const bsOf = bigness;
/** A boss sprite grows UP from fixed feet, so its body centre rises. */
function bodyYOf(u: Unit): number {
  return u.pos.y - FEET * (bsOf(u) - 1);
}
function handOf(u: Unit, lift: number): { x: number; y: number } {
  const bs = bsOf(u);
  return { x: u.pos.x + 9 * (u.facing || 1) * bs, y: bodyYOf(u) - 10 * bs - lift };
}
/** "#rgb" / "#rrggbb" -> "r,g,b" for building rgba() strings. */
export function rgbOf(hex: string): string {
  let h = hex.replace("#", "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h.slice(0, 6), 16);
  if (!Number.isFinite(n)) return "255,255,255";
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
}
function castHex(u: Unit): string {
  return getUnitDef(u.defId).accent;
}
function isShielded(u: Unit): boolean {
  return u.shieldHp > 0 || u.effects.some((e) => e.type === "shield");
}
/** How full the shield is, 0..1 — a nearly spent bubble is fainter. */
function shieldFill(u: Unit): number {
  if (u.shieldHp > 0 && u.shieldHpMax > 0) return clamp01(u.shieldHp / u.shieldHpMax);
  return 1;
}
function incapacitated(u: Unit): boolean {
  return u.effects.some((e) => e.type === "stun" || e.type === "fear" || e.type === "polymorph");
}
function castLift(p: number, now: number): number {
  return CAST_LIFT * ease(clamp01(p / 0.35)) + 0.8 * Math.sin(now * 6) * clamp01((p - 0.35) / 0.2);
}

/** How far through the pictures of its attack a caster is: they go with the spell, and not
 *  with its last blow. The later half of them leads up to the moment it lets go, and it
 *  waits in the last of those till the spell is ready; then come the first. Null for
 *  whoever is not casting. */
export function castPhase(u: Unit, now: number): number | null {
  const c = casts.get(u.uid);
  if (c) return 0.5 + 0.499 * clamp01((now - c.at) / c.raise);
  const e = castEnds.find((q) => q.uid === u.uid && q.released);
  return e && now >= e.at && now - e.at < RELEASE_SEC ? ((now - e.at) / RELEASE_SEC) * 0.4 : null;
}

// --- where it is all going on ---------------------------------------------------

/** The part of the field any spell is drawn on right now; null when none is.
 *  (For the pixel look, which draws them through a small canvas.) */
export function spellArea(): Area | null {
  let a: Area | null = null;
  const on = (uid: string, x: number, y: number, side: number, up: number, down: number) => {
    const u = units.get(uid);
    a = u ? around(a, u.pos.x, u.pos.y, side * bsOf(u), up * bsOf(u), down) : around(a, x, y, side, up, down);
  };
  for (const [uid] of casts) on(uid, 0, 0, 54, 70, 52);
  for (const e of castEnds) on(e.uid, e.x, e.y, 64, 74, 56);
  for (const h of heals) {
    on(h.uid, h.x, h.y, 40, 110, 46);
    const src = h.fromUid ? units.get(h.fromUid) : undefined;
    if (src) a = around(a, src.pos.x, src.pos.y, 60, 90, 40);
  }
  for (const t of ticks) on(t.uid, 0, 0, 40, 80, 46);
  for (const i of impacts) a = around(a, i.x, i.y, 66, 76, 66);
  for (const s of slams) a = around(a, s.x, s.y, 80, 70, 76);
  for (const e of shieldEnds) if (e.broke) a = around(a, e.x, e.cy, 60, 60, 80);
  return a;
}
/** Is anything drawn on this unit itself (its shield, the stars of a stun)? */
export function wearsSpell(u: Unit, now: number): boolean {
  return shields.has(u.uid) || shieldEnds.some((e) => e.uid === u.uid) || stunAlpha(u, now) > 0;
}

// --- observe ------------------------------------------------------------------

/** Advance the memo to this snapshot. Call once per frame, before drawing. */
export function observeSpells(snap: BattleSnapshot, now: number): void {
  // A new match (the tick ran backwards) or a long gap (another screen, a
  // backgrounded tab) restarts the memo, so nothing replays on return.
  if (snap.tick < lastTick || now - lastWall > 1) resetSpells();
  lastWall = now;
  const advanced = snap.tick !== lastTick;
  lastTick = snap.tick;
  reduced = prefersReducedMotion();
  units = new Map(snap.units.map((u) => [u.uid, u]));
  const fighting = snap.phase === "battle";

  for (const v of snap.vfx) {
    if (seenVfx.has(v.id)) continue;
    seenVfx.add(v.id);
    if (baseline || !v.look) continue;
    switch (v.look) {
      case "heal":
      case "heal_hot":
      case "mercy":
      case "miracle":
        if (v.uid) {
          const grace = v.look === "mercy" || v.look === "miracle" ? v.look : undefined;
          const by = v.fromUid ? units.get(v.fromUid) : undefined;
          // (Mercy has no cast: he is seen to call it all the same.)
          if (grace === "mercy" && by && !casts.has(by.uid) && !(by.castTicks > 0)) {
            castEnds.push({ at: now, uid: by.uid, x: by.pos.x, y: by.pos.y, hex: castHex(by), rgb: rgbOf(castHex(by)), released: true });
          }
          heals.push({
            at: now,
            uid: v.uid,
            fromUid: v.fromUid,
            rgb: rgbOf(v.color),
            hot: v.look === "heal_hot",
            grace,
            // The miracle gets to everybody as its ring does.
            wait: grace === "miracle" && by ? Math.min(0.6, Math.hypot(v.pos.x - by.pos.x, v.pos.y + 4 - by.pos.y) / RING_SPEED) : undefined,
            x: v.pos.x,
            y: v.pos.y + 4,
          });
        }
        break;
      case "fireball":
      case "frost_blast":
        impacts.push({ at: now, frost: v.look === "frost_blast", x: v.pos.x, y: v.pos.y });
        break;
      case "ground_slam":
        slams.push({ at: now, x: v.pos.x, y: v.pos.y, uid: v.uid });
        break;
    }
  }

  for (const ft of snap.floatingTexts) {
    if (seenTexts.has(ft.id)) continue;
    seenTexts.add(ft.id);
    if (!baseline && ft.tick && ft.kind === "heal" && ft.uid) ticks.push({ at: now, uid: ft.uid });
  }

  for (const u of snap.units) {
    const alive = u.state !== "dead";

    // A Mage's ghost has come: that was him, and he is seen to call it.
    if (VISAGE_IDS.has(u.defId) && !ghosts.has(u.uid)) {
      ghosts.add(u.uid);
      const by = u.spawnedBy ? units.get(u.spawnedBy) : undefined;
      if (by && !baseline && !casts.has(by.uid) && !incapacitated(by)) castEnds.push({ at: now, uid: by.uid, x: by.pos.x, y: by.pos.y, hex: getUnitDef(u.defId).accent, rgb: rgbOf(getUnitDef(u.defId).accent), released: true });
    }

    // Cast bars: track the charge; when one ends, it either went off (the
    // caster is still free to act) or fizzled (stunned, feared, polymorphed,
    // or dead).
    const c = casts.get(u.uid);
    // (A boss winding up a big move is on its feet: engine/BossFx. And once the fight
    // is over the clock stands still, so whatever is still charging goes out.)
    // (An Orc roars, or lifts his axe: that is no spell. engine/CryFx, engine/AxeFx.)
    const charging = u.castTicks > 0 && u.castTicksMax > 0 && u.raised?.casts !== "war_cry" && u.raised?.casts !== "execute" && u.raised?.casts !== "death_blow" && u.raised?.casts !== "toxic_cloud" && u.raised?.casts !== "holy_ground";
    if (alive && !u.bossMove && charging && fighting) {
      const p = clamp01(1 - u.castTicks / u.castTicksMax);
      if (c) c.p = p;
      else {
        const hex = castHex(u);
        casts.set(u.uid, { p, at: now, raise: Math.min(RAISE_SEC, (u.castTicksMax / TICK_RATE) * 0.6), hex, rgb: rgbOf(hex) });
      }
    } else if (c) {
      casts.delete(u.uid);
      castEnds.push({
        at: now,
        uid: u.uid,
        x: u.pos.x,
        y: u.pos.y,
        hex: c.hex,
        rgb: c.rgb,
        released: alive && !incapacitated(u) && (fighting || !charging),
      });
    }

    // A fresh hit this tick (hitFlash re-armed), for the bubble's ripple and
    // to tell a broken bubble from one that simply ran out.
    const known = flashes.has(u.uid);
    const hit = advanced && known && alive && u.hitFlash > 0 && u.hitFlash >= (flashes.get(u.uid) ?? 0);
    if (advanced || !known) flashes.set(u.uid, u.hitFlash);

    // Shields: the absorb pool (shieldHp — Taunting Roar, Blessing, Sanctuary,
    // Bulwark…) and the older one-hit "shield" status both show as the bubble.
    const sh = shields.get(u.uid);
    if (alive && isShielded(u)) {
      if (!sh) shields.set(u.uid, { since: baseline ? -Infinity : now, hitAt: -Infinity, hitAng: 0 });
      else if (hit) {
        sh.hitAt = now;
        const src = u.attackedByUid ? units.get(u.attackedByUid) : undefined;
        sh.hitAng = src ? Math.atan2(src.pos.y - u.pos.y, src.pos.x - u.pos.x) : u.facing > 0 ? 0 : Math.PI;
      }
    } else if (sh) {
      shields.delete(u.uid);
      const bs = bsOf(u);
      shieldEnds.push({
        at: now,
        uid: u.uid,
        x: u.pos.x,
        cy: bodyYOf(u) - 3 * bs,
        r: BUBBLE_R * bs,
        floor: u.pos.y + FEET,
        broke: hit,
      });
    }

    // (Whoever is in chains wears those instead: engine/rareFx/hand.)
    if (alive && u.effects.some((e) => e.type === "stun" && !e.chains)) {
      if (!stuns.has(u.uid)) stuns.set(u.uid, baseline ? -Infinity : now);
      stunEnds.delete(u.uid);
    } else if (stuns.has(u.uid)) {
      stuns.delete(u.uid);
      if (alive) stunEnds.set(u.uid, now);
    }
  }

  // Prune.
  const old = <T extends { at: number }>(list: T[], sec: number) => {
    for (let i = list.length - 1; i >= 0; i--) if (now - list[i].at > sec) list.splice(i, 1);
  };
  old(heals, HEAL_SEC + 0.6);
  old(ticks, TICK_SEC);
  old(impacts, SCORCH_SEC);
  old(slams, SLAM_SEC);
  old(castEnds, RELEASE_SEC);
  old(shieldEnds, SHATTER_SEC);
  for (const [uid, at] of stunEnds) if (now - at > STUN_OUT) stunEnds.delete(uid);
  for (const map of [casts, shields, stuns, flashes] as Map<string, unknown>[]) {
    for (const uid of map.keys()) if (!units.has(uid)) map.delete(uid);
  }
  for (const set of [seenVfx, seenTexts]) {
    if (set.size > 600) {
      const live = new Set([...snap.vfx.map((v) => v.id), ...snap.floatingTexts.map((f) => f.id)]);
      for (const id of set) if (!live.has(id)) set.delete(id);
    }
  }
  baseline = false;
}

// --- per unit -----------------------------------------------------------------

export interface UnitSpellFrame {
  /** Extra rise off the ground (a caster floating, a slam's bounce). */
  lift: number;
  /** Colour washes over the sprite's own pixels, strongest last. */
  tints: { color: string; a: number }[];
}

export function unitSpell(u: Unit, now: number): UnitSpellFrame {
  const out: UnitSpellFrame = { lift: 0, tints: [] };
  if (u.state === "dead") return out;
  let lift = 0;

  if (u.effects.some((e) => e.type === "slow" && (e.cold || !e.pin))) out.tints.push({ color: "#bae6fd", a: 0.26 });

  const c = casts.get(u.uid);
  if (c) {
    lift += castLift(c.p, now);
    out.tints.push({ color: c.hex, a: 0.12 * c.p });
  }
  for (const e of castEnds) {
    if (e.uid !== u.uid || !e.released) continue;
    const age = now - e.at;
    if (age < 0 || age >= RELEASE_SEC) continue;
    lift += CAST_LIFT * (1 - ease(clamp01(age / 0.16)));
    out.tints.push({ color: e.hex, a: 0.65 * (1 - age / RELEASE_SEC) });
  }
  for (const s of slams) {
    if (s.uid !== u.uid) continue;
    const age = now - s.at;
    if (age >= 0 && age < SLAM_HOP_SEC) lift += SLAM_HOP_PX * Math.sin((Math.PI * age) / SLAM_HOP_SEC);
  }
  for (const h of heals) {
    if (h.uid !== u.uid) continue;
    const age = now - h.at - comesAfter(h);
    if (age < 0) continue;
    if (h.hot) {
      if (age < 0.4) out.tints.push({ color: "#86efac", a: 0.35 * (1 - age / 0.4) });
    } else if (age < 0.6) {
      out.tints.push({ color: `rgb(${h.rgb})`, a: 0.5 * (1 - age / 0.6) });
    }
  }
  for (const t of ticks) {
    if (t.uid !== u.uid) continue;
    const age = now - t.at;
    if (age >= 0 && age < 0.4) out.tints.push({ color: "#86efac", a: 0.35 * (1 - age / 0.4) });
  }
  out.lift = reduced ? 0 : lift;
  return out;
}

/** Behind the body (call with the body's lift already applied): the stun stars
 *  on the far side of the head. */
export function drawUnitBack(ctx: Ctx, u: Unit, now: number): void {
  const a = stunAlpha(u, now);
  if (a > 0) stunStars(ctx, u, now, a, false);
}

/** In front of the body (lift applied): the shield bubble and the near stars. */
export function drawUnitFront(ctx: Ctx, u: Unit, now: number): void {
  if (u.state === "dead") return;
  const bs = bsOf(u);
  const cx = u.pos.x;
  const cy = bodyYOf(u) - 3 * bs;
  const sh = shields.get(u.uid);
  if (sh) {
    const age = now - sh.since;
    const grow = 0.55 + 0.45 * easeOut(clamp01(age / 0.25));
    const r = BUBBLE_R * bs * grow;
    const a = ease(clamp01(age / SHIELD_IN)) * (0.45 + 0.55 * shieldFill(u));
    bubble(ctx, cx, cy, r, a, now - sh.hitAt, sh.hitAng);
    if (age < 0.25) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      ctx.strokeStyle = `rgba(230,240,255,${1 - age / 0.25})`;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, PI2);
      ctx.stroke();
      ctx.restore();
    }
  } else {
    // Ran out (not broken): fade away instead of shattering.
    for (const e of shieldEnds) {
      if (e.uid !== u.uid || e.broke) continue;
      const k = 1 - (now - e.at) / SHIELD_OUT;
      if (k > 0) bubble(ctx, cx, cy, BUBBLE_R * bs, k, Infinity, 0);
    }
  }
  const a = stunAlpha(u, now);
  if (a > 0) stunStars(ctx, u, now, a, true);
}

function stunAlpha(u: Unit, now: number): number {
  const since = stuns.get(u.uid);
  if (since !== undefined) return clamp01((now - since) / STUN_IN);
  const end = stunEnds.get(u.uid);
  if (end !== undefined) return 1 - clamp01((now - end) / STUN_OUT);
  return 0;
}

// --- ground pass -------------------------------------------------------------

/** Marks on the floor, drawn under every unit. */
export function drawSpellGround(ctx: Ctx, now: number): void {
  // Rune circles under casters: drawing themselves while the spell charges,
  // flaring out when it goes off, fading if it fizzles.
  for (const [uid, c] of casts) {
    const u = units.get(uid);
    if (u) runeCircle(ctx, u.pos.x, u.pos.y + FEET, c.p, now, c.rgb, -1, 1, bsOf(u));
  }
  for (const e of castEnds) {
    const age = now - e.at;
    const u = units.get(e.uid);
    const bs = u ? bsOf(u) : 1;
    if (e.released) runeCircle(ctx, e.x, e.y + FEET, 1, now, e.rgb, age, 1, bs);
    else if (age < FIZZLE_SEC) runeCircle(ctx, e.x, e.y + FEET, 1, now, e.rgb, -1, 1 - age / FIZZLE_SEC, bs);
  }

  for (const h of heals) {
    const t = units.get(h.uid);
    const x = t ? t.pos.x : h.x;
    const feet = (t ? t.pos.y : h.y) + FEET;
    const age = now - h.at - comesAfter(h);
    if (h.hot) hotRing(ctx, x, feet, age);
    else lightPool(ctx, x, feet, shaftEnv(age), h.rgb);
    if (h.grace === "miracle" && h.uid === h.fromUid) graceRing(ctx, x, feet, now - h.at, h.rgb);
  }
  for (const t of ticks) {
    const u = units.get(t.uid);
    if (u) hotRing(ctx, u.pos.x, u.pos.y + FEET, now - t.at);
  }

  for (const i of impacts) {
    const age = now - i.at;
    const floor = i.y + FEET;
    if (i.frost) {
      frostPatch(ctx, i.x, floor, age);
      if (age < 0.35) {
        onGround(ctx, i.x, floor, true, (c) => {
          c.strokeStyle = `rgba(186,230,253,${1 - age / 0.35})`;
          c.lineWidth = 2.5;
          c.beginPath();
          c.arc(0, 0, 6 + easeOut(age / 0.35) * 28, 0, PI2);
          c.stroke();
        });
      }
    } else {
      scorch(ctx, i.x, floor, age);
      if (age < 0.4) {
        onGround(ctx, i.x, floor, true, (c) => {
          c.strokeStyle = `rgba(251,146,60,${1 - age / 0.4})`;
          c.lineWidth = 3;
          c.beginPath();
          c.arc(0, 0, 8 + easeOut(age / 0.4) * 34, 0, PI2);
          c.stroke();
        });
      }
    }
  }

  for (const s of slams) {
    const age = now - s.at;
    const floor = s.y + FEET;
    cracks(ctx, s.x, floor, age);
    shockwave(ctx, s.x, floor, age);
  }
}

// --- overlay pass ------------------------------------------------------------

/** Light, sparkles and particles, drawn in front of every unit. `tip`: where a caster's
 *  staff ends on the field, or null for one that has none. */
export function drawSpellOverlay(ctx: Ctx, now: number, tip: (u: Unit) => Vec2 | null = () => null): void {
  for (const h of heals) {
    const t = units.get(h.uid);
    const tx = t ? t.pos.x : h.x;
    const ty = t ? t.pos.y : h.y;
    const age = now - h.at;
    const src = h.fromUid && h.fromUid !== h.uid ? units.get(h.fromUid) : undefined;
    const arrive = comesAfter(h);
    if (h.grace !== "miracle") {
      if (src) {
        const p = age / RIBBON_SEC;
        ribbon(ctx, tip(src) ?? handOf(src, 0), { x: tx, y: (t ? bodyYOf(t) : ty) - 2 }, clamp01(p - 0.5), clamp01(p),
          1 - clamp01((age - RIBBON_SEC) / 0.4), h.rgb, now);
      }
    }
    const a2 = age - arrive;
    const feet = ty + FEET;
    if (h.hot) hotMotes(ctx, tx, feet, a2);
    else {
      lightShaft(ctx, tx, feet, shaftEnv(a2), h.rgb);
      sparkles(ctx, tx, feet, a2, h.rgb);
      // (His own stands over the word he says.)
      if (h.grace) graceCross(ctx, tx, feet - (t ? CROSS_UP * bsOf(t) : CROSS_UP) - (h.uid === h.fromUid ? 14 : 0), a2, h.rgb);
    }
  }
  for (const t of ticks) {
    const u = units.get(t.uid);
    if (u) hotMotes(ctx, u.pos.x, u.pos.y + FEET, now - t.at);
  }

  // Casters: energy spiralling into the staff, then the release flash.
  for (const [uid, c] of casts) {
    const u = units.get(uid);
    if (!u) continue;
    const hand = tip(u) ?? handOf(u, reduced ? 0 : castLift(c.p, now));
    spiral(ctx, hand.x, hand.y, c.p, now, c.rgb);
  }
  for (const e of castEnds) {
    if (!e.released) continue;
    const u = units.get(e.uid);
    const hand = u ? tip(u) ?? handOf(u, 0) : { x: e.x + 9, y: e.y - 10 };
    releaseFlash(ctx, hand.x, hand.y, now - e.at, e.rgb);
  }

  for (const i of impacts) {
    const age = now - i.at;
    if (i.frost) frostImpact(ctx, i.x, i.y, age);
    else fireImpact(ctx, i.x, i.y, age);
  }

  for (const s of slams) {
    const age = now - s.at;
    const floor = s.y + FEET;
    dustRing(ctx, s.x, floor, age);
    debris(ctx, s.x, floor, age);
    if (age < 0.12) {
      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      glow(ctx, s.x, s.y, 14, "251,146,60", 0.9 * (1 - age / 0.12));
      ctx.restore();
    }
  }

  for (const e of shieldEnds) if (e.broke) bubbleShatter(ctx, e.x, e.cy, e.r, e.floor, now - e.at);
}

// ============================================================================
// Drawing pieces (ported from the mockup)
// ============================================================================

function glow(ctx: Ctx, x: number, y: number, r: number, rgb: string, a: number, core = "255,255,255"): void {
  if (a <= 0 || r <= 0) return;
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, `rgba(${core},${a})`);
  g.addColorStop(0.35, `rgba(${rgb},${0.7 * a})`);
  g.addColorStop(1, `rgba(${rgb},0)`);
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, PI2);
  ctx.fill();
}

/** Draw in a space squashed onto the floor, so circles lie flat on the ground. */
function onGround(ctx: Ctx, x: number, y: number, additive: boolean, draw: (c: Ctx) => void): void {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(1, 0.36);
  if (additive) ctx.globalCompositeOperation = "lighter";
  draw(ctx);
  ctx.restore();
}

/** One bounce, then rest on the floor. */
function fling(
  x0: number, y0: number, vx: number, vy: number, g: number, t: number, floor: number, bounce: number
): { x: number; y: number } {
  const a = 0.5 * g;
  const disc = vy * vy - 4 * a * (y0 - floor);
  const th = disc >= 0 ? (-vy + Math.sqrt(disc)) / (2 * a) : Infinity;
  if (t <= th) return { x: x0 + vx * t, y: y0 + vy * t + a * t * t };
  const xh = x0 + vx * th;
  const vy2 = -(vy + g * th) * bounce;
  const t2 = t - th;
  const vx2 = vx * 0.5;
  const th2 = (-2 * vy2) / g;
  if (t2 <= th2) return { x: xh + vx2 * t2, y: floor + vy2 * t2 + a * t2 * t2 };
  return { x: xh + vx2 * th2, y: floor };
}

function shard(ctx: Ctx, x: number, y: number, rot: number, len: number, w: number, fill: string, stroke: string, a: number): void {
  if (a <= 0) return;
  ctx.save();
  ctx.globalAlpha = a;
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.beginPath();
  ctx.moveTo(len, 0);
  ctx.lineTo(-len * 0.6, w);
  ctx.lineTo(-len * 0.6, -w);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.strokeStyle = stroke;
  ctx.lineWidth = 0.6;
  ctx.stroke();
  ctx.restore();
}

function quadPt(p0: { x: number; y: number }, p1: { x: number; y: number }, p2: { x: number; y: number }, t: number) {
  const a = 1 - t;
  return { x: a * a * p0.x + 2 * a * t * p1.x + t * t * p2.x, y: a * a * p0.y + 2 * a * t * p1.y + t * t * p2.y };
}

function twinkle(ctx: Ctx, x: number, y: number, r: number): void {
  ctx.beginPath();
  ctx.moveTo(x, y - r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.quadraticCurveTo(x, y, x, y + r);
  ctx.quadraticCurveTo(x, y, x - r, y);
  ctx.quadraticCurveTo(x, y, x, y - r);
  ctx.fill();
}

// --- heals ---

/** How long after it was given a heal is there. */
const comesAfter = (h: HealFx): number => h.wait ?? (h.fromUid && h.fromUid !== h.uid ? RIBBON_SEC : 0);

/** The miracle runs out over the floor from him. */
function graceRing(ctx: Ctx, x: number, feet: number, u: number, rgb: string): void {
  const p = u / RING_SEC;
  if (p < 0 || p >= 1) return;
  onGround(ctx, x, feet, true, (c) => {
    for (const [behind, wide, a] of [[0, 4, 0.9], [14, 9, 0.35]]) {
      const r = u * RING_SPEED - behind;
      if (r <= 4) continue;
      c.strokeStyle = `rgba(${rgb},${a * (1 - p)})`;
      c.lineWidth = wide;
      c.beginPath();
      c.arc(0, 0, r, 0, PI2);
      c.stroke();
    }
  });
}

/** Mercy and Miracle: a cross of light stands over whoever is healed. */
function graceCross(ctx: Ctx, x: number, y: number, u: number, rgb: string): void {
  if (u < 0 || u >= CROSS_SEC) return;
  const grow = easeOut(clamp01(u / 0.14));
  const a = 1 - clamp01((u - 0.6) / (CROSS_SEC - 0.6));
  const at = y - 9 * easeOut(u / CROSS_SEC);
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  glow(ctx, x, at, 20 * grow, rgb, 0.55 * a);
  ctx.restore();
  ctx.save();
  ctx.globalAlpha = a;
  for (const [out, ink] of [[1.6, "#926500"], [0, "#fde68a"], [-1.5, "#fffbe6"]] as const) {
    const [h, w, t] = [11 * grow + out, 7.5 * grow + out, 2.2 + out];
    if (t <= 0) continue;
    ctx.fillStyle = ink;
    ctx.fillRect(x - t, at - h, t * 2, h * 2);
    ctx.fillRect(x - w, at - 4 * grow - t, w * 2, t * 2);
  }
  ctx.restore();
}

/** A ribbon of light from healer to target: the head races along an arc, the
 *  tail follows, then it fades. */
function ribbon(
  ctx: Ctx, p0: { x: number; y: number }, p2: { x: number; y: number },
  t0: number, t1: number, alpha: number, rgb: string, now: number
): void {
  if (alpha <= 0 || t1 <= t0) return;
  const p1 = { x: (p0.x + p2.x) / 2, y: Math.min(p0.y, p2.y) - 34 };
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (let pass = 0; pass < 2; pass++) {
    ctx.beginPath();
    for (let i = 0; i <= 24; i++) {
      const t = lerp(t0, t1, i / 24);
      const q = quadPt(p0, p1, p2, t);
      const w = Math.sin(t * 16 - now * 22) * 1.3 * (1 - t * 0.5);
      if (i) ctx.lineTo(q.x, q.y + w);
      else ctx.moveTo(q.x, q.y + w);
    }
    ctx.strokeStyle = pass ? `rgba(255,255,240,${0.9 * alpha})` : `rgba(${rgb},${0.45 * alpha})`;
    ctx.lineWidth = pass ? 1.2 : 5;
    ctx.stroke();
  }
  const h = quadPt(p0, p1, p2, t1);
  glow(ctx, h.x, h.y, 7, rgb, 0.9 * alpha);
  ctx.restore();
}

const shaftEnv = (u: number) => (u < 0 ? 0 : u < 0.06 ? u / 0.06 : Math.max(0, 1 - (u - 0.06) / 0.65));

/** A column of light falling on the target. */
function lightShaft(ctx: Ctx, x: number, feet: number, a: number, rgb: string): void {
  if (a <= 0) return;
  const top = feet - 110;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  const g = ctx.createLinearGradient(0, top, 0, feet);
  g.addColorStop(0, `rgba(${rgb},0)`);
  g.addColorStop(0.45, `rgba(${rgb},${0.16 * a})`);
  g.addColorStop(1, `rgba(255,252,230,${0.38 * a})`);
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(x - 15, top);
  ctx.lineTo(x + 15, top);
  ctx.lineTo(x + 11, feet);
  ctx.lineTo(x - 11, feet);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}
/** Where the shaft pools on the floor. */
function lightPool(ctx: Ctx, x: number, feet: number, a: number, rgb: string): void {
  if (a <= 0) return;
  onGround(ctx, x, feet, true, (c) => glow(c, 0, 0, 26, rgb, 0.55 * a, "255,250,225"));
}

/** Sparkles drifting up off the healed body. */
function sparkles(ctx: Ctx, x: number, feet: number, u: number, rgb: string): void {
  if (u < 0 || u > 1.3) return;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  for (let i = 0; i < 16; i++) {
    const uu = u - i * 0.03;
    if (uu < 0 || uu > 0.9) continue;
    const px = x + (rnd(i, 1) - 0.5) * 30 + Math.sin(uu * 6 + i) * 2;
    const py = feet - 6 - rnd(i, 2) * 34 - (24 + rnd(i, 3) * 28) * uu;
    const k = 1 - uu / 0.9;
    const r = (1.6 + rnd(i, 4) * 1.8) * (0.65 + 0.35 * Math.sin(uu * 20 + i));
    ctx.fillStyle = `rgba(${i % 3 ? rgb : "255,255,255"},${k})`;
    twinkle(ctx, px, py, r * 1.6);
  }
  ctx.restore();
}

/** A heal-over-time pulse: a soft green ring on the floor... */
function hotRing(ctx: Ctx, x: number, feet: number, u: number): void {
  if (u < 0 || u > 0.5) return;
  onGround(ctx, x, feet, true, (c) => {
    c.strokeStyle = `rgba(134,239,172,${0.55 * (1 - u / 0.5)})`;
    c.lineWidth = 2;
    c.beginPath();
    c.arc(0, 0, 8 + u * 30, 0, PI2);
    c.stroke();
  });
}
/** ...and little "+" motes rising off the body. */
function hotMotes(ctx: Ctx, x: number, feet: number, u: number): void {
  if (u < 0 || u > TICK_SEC) return;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  for (let i = 0; i < 6; i++) {
    const uu = u - i * 0.05;
    if (uu < 0 || uu > 0.7) continue;
    const px = x + (rnd(i, 7) - 0.5) * 28;
    const py = feet - 10 - rnd(i, 8) * 26 - uu * 26;
    const a = Math.sin(Math.PI * (uu / 0.7));
    ctx.fillStyle = `rgba(134,239,172,${a})`;
    ctx.fillRect(px - 2, py - 0.6, 4, 1.2);
    ctx.fillRect(px - 0.6, py - 2, 1.2, 4);
  }
  ctx.restore();
}

// --- casting ---

/** A rune circle that draws itself on the floor as the spell charges (p),
 *  then flares outward on release (burst >= 0). */
function runeCircle(
  ctx: Ctx, x: number, feet: number, p: number, now: number, rgb: string, burst: number, fade: number, bs: number
): void {
  let r = 21 * bs;
  let alpha = (0.3 + 0.6 * p) * fade;
  let drawn = Math.min(1, p * 1.7);
  if (burst >= 0) {
    r *= 1 + easeOut(clamp01(burst / RELEASE_SEC)) * 0.9;
    alpha = 0.95 * (1 - burst / RELEASE_SEC);
    drawn = 1;
  }
  if (alpha <= 0) return;
  onGround(ctx, x, feet, true, (c) => {
    glow(c, 0, 0, r * 1.15, rgb, 0.22 * alpha);
    c.rotate(now * 0.9);
    c.strokeStyle = `rgba(${rgb},${alpha})`;
    c.lineWidth = 1.6;
    c.beginPath();
    c.arc(0, 0, r, 0, PI2 * drawn);
    c.stroke();
    if (p > 0.25 || burst >= 0) {
      c.save();
      c.rotate(-now * 2.2);
      c.globalAlpha = burst >= 0 ? 1 : clamp01((p - 0.25) / 0.2);
      c.beginPath();
      c.arc(0, 0, r * 0.66, 0, PI2);
      c.stroke();
      for (let i = 0; i < 6; i++) {
        if (burst < 0 && p < 0.3 + i * 0.1) continue;
        const a = (i * PI2) / 6;
        const rr = r * 0.83;
        c.save();
        c.translate(Math.cos(a) * rr, Math.sin(a) * rr);
        c.rotate(a);
        c.beginPath();
        c.moveTo(-2.5, -2);
        c.lineTo(0, 2.5);
        c.lineTo(2.5, -2);
        c.stroke();
        c.restore();
      }
      c.restore();
    }
  });
}

/** Energy spiralling in to the caster's staff while it charges. */
function spiral(ctx: Ctx, cx: number, cy: number, p: number, now: number, rgb: string): void {
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  const on = clamp01(p * 4);
  for (let i = 0; i < 10; i++) {
    const q = (((now * 1.4 + i / 10) % 1) + 1) % 1;
    const r = 30 * (1 - q);
    const a = i * 0.7 + q * 5;
    ctx.fillStyle = `rgba(${rgb},${Math.sin(Math.PI * q) * on})`;
    ctx.beginPath();
    ctx.arc(cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.55, 1.7, 0, PI2);
    ctx.fill();
  }
  glow(ctx, cx, cy, 4 + 9 * p, rgb, 0.35 + 0.5 * p);
  ctx.restore();
}

/** The release: a ring and short rays bursting from the staff. */
function releaseFlash(ctx: Ctx, cx: number, cy: number, u: number, rgb: string): void {
  if (u < 0 || u > RELEASE_SEC) return;
  const k = 1 - u / RELEASE_SEC;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  glow(ctx, cx, cy, 10 + u * 50, rgb, 0.9 * k);
  ctx.strokeStyle = `rgba(${rgb},${k})`;
  ctx.lineWidth = 2.5 * k + 0.5;
  ctx.beginPath();
  ctx.arc(cx, cy, 3 + u * 75, 0, PI2);
  ctx.stroke();
  ctx.strokeStyle = `rgba(255,255,255,${k})`;
  ctx.lineWidth = 1.2;
  for (let i = 0; i < 8; i++) {
    const a = (i * PI2) / 8 + 0.2;
    const r0 = 4 + u * 40;
    const r1 = 9 + u * 80;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
    ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
    ctx.stroke();
  }
  ctx.restore();
}

// --- spells that land ---

/** Fireball impact: flash, embers flung out, smoke rising. */
function fireImpact(ctx: Ctx, x: number, y: number, u: number): void {
  if (u < 0 || u > IMPACT_SEC) return;
  const floor = y + FEET;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  if (u < 0.14) glow(ctx, x, y, 8 + u * 110, "251,146,60", 1 - u / 0.14, "255,250,220");
  if (u < 0.75) {
    for (let i = 0; i < 11; i++) {
      const p = fling(x, y, (rnd(i, 11) - 0.5) * 150, -(50 + rnd(i, 12) * 90), 330, u, floor + (rnd(i, 13) - 0.5) * 6, 0.25);
      ctx.fillStyle = `rgba(${i % 2 ? "253,224,71" : "251,146,60"},${1 - u / 0.75})`;
      ctx.fillRect(p.x - 0.9, p.y - 0.9, 1.8, 1.8);
    }
  }
  ctx.restore();
  for (let i = 0; i < 6; i++) {
    const uu = u - 0.06 - i * 0.05;
    if (uu < 0 || uu > 1.1) continue;
    ctx.fillStyle = `rgba(74,66,80,${0.5 * (1 - uu / 1.1)})`;
    ctx.beginPath();
    ctx.arc(x + (rnd(i, 14) - 0.5) * 16 + uu * (rnd(i, 15) - 0.5) * 10, y - 4 - uu * 28, 3 + uu * 9, 0, PI2);
    ctx.fill();
  }
}

/** The scorch mark a Fireball leaves on the floor. */
function scorch(ctx: Ctx, x: number, floor: number, u: number): void {
  if (u < 0.04 || u > SCORCH_SEC) return;
  const a = clamp01((u - 0.04) / 0.08) * (1 - clamp01((u - 1.4) / 1.6));
  onGround(ctx, x, floor + 2, false, (c) => {
    const g = c.createRadialGradient(0, 0, 0, 0, 0, 18);
    g.addColorStop(0, `rgba(12,7,4,${0.75 * a})`);
    g.addColorStop(0.7, `rgba(20,10,6,${0.45 * a})`);
    g.addColorStop(1, "rgba(20,10,6,0)");
    c.fillStyle = g;
    c.beginPath();
    c.arc(0, 0, 18, 0, PI2);
    c.fill();
  });
  if (u < 1) {
    onGround(ctx, x, floor + 2, true, (c) => {
      for (let i = 0; i < 6; i++) {
        const an = rnd(i, 21) * PI2;
        const r = 4 + rnd(i, 22) * 11;
        c.fillStyle = `rgba(251,146,60,${0.8 * (1 - u) * (0.5 + 0.5 * Math.sin(u * 30 + i))})`;
        c.fillRect(Math.cos(an) * r - 1, Math.sin(an) * r - 1, 2, 2);
      }
    });
  }
}

/** Frost Blast impact: a flash, then shards that fly out and bounce. */
function frostImpact(ctx: Ctx, x: number, y: number, u: number): void {
  if (u < 0 || u > 1) return;
  const floor = y + FEET;
  if (u < 0.1) {
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    glow(ctx, x, y, 6 + u * 90, "125,211,252", 1 - u / 0.1);
    ctx.restore();
  }
  for (let i = 0; i < 10; i++) {
    const p = fling(x, y - 2, (rnd(i, 31) - 0.5) * 140, -(30 + rnd(i, 32) * 70), 420, u, floor + (rnd(i, 33) - 0.5) * 8, 0.35);
    const rot = rnd(i, 34) * PI2 + u * (rnd(i, 35) - 0.5) * 18;
    shard(ctx, p.x, p.y, rot, 3.6 + rnd(i, 36) * 2, 1.5, "rgba(224,242,254,0.95)", "rgba(125,211,252,1)",
      1 - clamp01((u - 0.55) / 0.4));
  }
}

/** The frosty patch Frost Blast leaves on the floor. */
function frostPatch(ctx: Ctx, x: number, floor: number, u: number): void {
  if (u < 0 || u > FROST_PATCH_SEC) return;
  const a = clamp01(u / 0.1) * (1 - clamp01((u - 1.2) / 1.3));
  onGround(ctx, x, floor + 1, false, (c) => {
    const g = c.createRadialGradient(0, 0, 0, 0, 0, 19);
    g.addColorStop(0, `rgba(224,242,254,${0.32 * a})`);
    g.addColorStop(1, "rgba(186,230,253,0)");
    c.fillStyle = g;
    c.beginPath();
    c.arc(0, 0, 19, 0, PI2);
    c.fill();
    c.strokeStyle = `rgba(224,242,254,${0.6 * a})`;
    c.lineWidth = 1.2;
    for (let i = 0; i < 7; i++) {
      const an = (i * PI2) / 7 + rnd(i, 41) * 0.4;
      const r1 = 11 + rnd(i, 42) * 7;
      c.beginPath();
      c.moveTo(Math.cos(an) * 6, Math.sin(an) * 6);
      c.lineTo(Math.cos(an) * r1, Math.sin(an) * r1);
      c.stroke();
    }
  });
}

// --- slams, shields, stuns ---

function shockwave(ctx: Ctx, x: number, floor: number, u: number): void {
  const rings: [number, number, string][] = [
    [0, 50, "255,236,200"],
    [0.07, 34, "231,201,160"],
  ];
  for (const [d, r, rgb] of rings) {
    const uu = (u - d) / 0.45;
    if (uu < 0 || uu > 1) continue;
    onGround(ctx, x, floor, true, (c) => {
      c.strokeStyle = `rgba(${rgb},${0.9 * (1 - uu)})`;
      c.lineWidth = 5 * (1 - uu) + 1;
      c.beginPath();
      c.arc(0, 0, 6 + easeOut(uu) * r, 0, PI2);
      c.stroke();
    });
  }
}

function cracks(ctx: Ctx, x: number, floor: number, u: number): void {
  if (u < 0 || u > SLAM_SEC) return;
  const grow = clamp01(u / 0.09);
  const a = 0.8 * (1 - clamp01((u - 1.2) / 1.0));
  onGround(ctx, x, floor, false, (c) => {
    c.lineCap = "round";
    c.lineJoin = "round";
    c.fillStyle = `rgba(10,6,4,${0.5 * a})`;
    c.beginPath();
    c.arc(0, 0, 8 * grow, 0, PI2);
    c.fill();
    c.strokeStyle = `rgba(14,9,6,${a})`;
    c.lineWidth = 1.8;
    for (let i = 0; i < 8; i++) {
      const th = (i * PI2) / 8 + (rnd(i, 51) - 0.5) * 0.5;
      const len = (16 + rnd(i, 52) * 18) * grow;
      c.beginPath();
      c.moveTo(0, 0);
      for (let k = 1; k <= 3; k++) {
        const f = k / 3;
        const j = (rnd(i * 3 + k, 53) - 0.5) * 7;
        c.lineTo(Math.cos(th) * len * f - Math.sin(th) * j, Math.sin(th) * len * f + Math.cos(th) * j);
      }
      c.stroke();
    }
  });
}

function dustRing(ctx: Ctx, x: number, floor: number, u: number): void {
  if (u < 0 || u > 0.75) return;
  const k = u / 0.75;
  ctx.fillStyle = `rgba(190,175,150,${0.34 * (1 - k)})`;
  for (let i = 0; i < 11; i++) {
    const th = (i * PI2) / 11 + rnd(i, 61) * 0.4;
    const d = 8 + easeOut(k) * (28 + rnd(i, 62) * 14);
    ctx.beginPath();
    ctx.arc(x + Math.cos(th) * d, floor + Math.sin(th) * d * 0.36 - k * 7, 2.5 + k * 7, 0, PI2);
    ctx.fill();
  }
}

function debris(ctx: Ctx, x: number, floor: number, u: number): void {
  if (u < 0 || u > 0.95) return;
  ctx.fillStyle = `rgba(91,75,63,${1 - clamp01((u - 0.6) / 0.35)})`;
  for (let i = 0; i < 8; i++) {
    const p = fling(x, floor - 2, (rnd(i, 71) - 0.5) * 130, -(70 + rnd(i, 72) * 90), 430, u, floor + (rnd(i, 73) - 0.5) * 8, 0.3);
    ctx.fillRect(p.x - 1, p.y - 1, 2, 2);
  }
}

/** A glassy shield bubble: a shaded sphere with a highlight; it wobbles and
 *  lights up on the side it's struck (hitU = seconds since that hit). */
function bubble(ctx: Ctx, x: number, cy: number, r: number, a: number, hitU: number, hitAng: number): void {
  if (a <= 0) return;
  ctx.save();
  let sx = 1;
  let sy = 1;
  if (hitU >= 0 && hitU < 0.35) {
    const w = Math.sin(hitU * 40) * (1 - hitU / 0.35) * 0.07;
    sx = 1 + w;
    sy = 1 - w;
  }
  ctx.translate(x, cy);
  ctx.scale(sx, sy);
  const g = ctx.createRadialGradient(-r * 0.3, -r * 0.35, r * 0.1, 0, 0, r);
  g.addColorStop(0, `rgba(255,255,255,${0.12 * a})`);
  g.addColorStop(0.72, `rgba(190,215,255,${0.08 * a})`);
  g.addColorStop(1, `rgba(205,225,255,${0.42 * a})`);
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(0, 0, r, 0, PI2);
  ctx.fill();
  ctx.strokeStyle = `rgba(226,236,255,${0.6 * a})`;
  ctx.lineWidth = 1.2;
  ctx.stroke();
  ctx.lineCap = "round";
  ctx.strokeStyle = `rgba(255,255,255,${0.8 * a})`;
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.78, -2.55, -1.75);
  ctx.stroke();
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.78, -1.55, -1.4);
  ctx.stroke();
  if (hitU >= 0 && hitU < 0.4) {
    const k = 1 - hitU / 0.4;
    const spread = 0.35 + hitU * 4;
    ctx.globalCompositeOperation = "lighter";
    ctx.strokeStyle = `rgba(220,235,255,${0.95 * k})`;
    ctx.lineWidth = 2.4 * k + 0.6;
    ctx.beginPath();
    ctx.arc(0, 0, r, hitAng - spread, hitAng + spread);
    ctx.stroke();
    glow(ctx, Math.cos(hitAng) * r, Math.sin(hitAng) * r, 9, "200,220,255", 0.8 * k);
  }
  ctx.restore();
}

function bubbleShatter(ctx: Ctx, x: number, cy: number, r: number, floor: number, u: number): void {
  if (u < 0 || u > SHATTER_SEC) return;
  if (u < 0.2) {
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    ctx.strokeStyle = `rgba(220,235,255,${1 - u / 0.2})`;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(x, cy, r * (1 + u * 2.5), 0, PI2);
    ctx.stroke();
    ctx.restore();
  }
  for (let i = 0; i < 13; i++) {
    const th = (i * PI2) / 13 + rnd(i, 81) * 0.3;
    const p = fling(x + Math.cos(th) * r, cy + Math.sin(th) * r, Math.cos(th) * (50 + rnd(i, 82) * 60),
      Math.sin(th) * (40 + rnd(i, 83) * 40) - 55, 380, u, floor + (rnd(i, 84) - 0.5) * 8, 0.3);
    shard(ctx, p.x, p.y, th + u * (rnd(i, 85) - 0.5) * 16, 3.4 + rnd(i, 86) * 2.2, 1.6,
      "rgba(219,234,254,0.85)", "rgba(255,255,255,0.95)", 1 - clamp01((u - 0.4) / 0.4));
  }
}

function star5(ctx: Ctx, x: number, y: number, r: number): void {
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5;
    const rr = i % 2 ? r * 0.45 : r;
    const px = x + Math.cos(a) * rr;
    const py = y + Math.sin(a) * rr;
    if (i) ctx.lineTo(px, py);
    else ctx.moveTo(px, py);
  }
  ctx.closePath();
}

/** Stars circling the head: the far ones before the body, the near ones after. */
function stunStars(ctx: Ctx, u: Unit, now: number, a: number, front: boolean): void {
  const bs = bsOf(u);
  const cx = u.pos.x;
  const cy = bodyYOf(u) - HEAD * bs;
  for (let i = 0; i < 3; i++) {
    const ang = now * 5 + (i * PI2) / 3;
    const depth = Math.sin(ang);
    if (depth >= 0 !== front) continue;
    const x = cx + Math.cos(ang) * 12 * bs;
    const y = cy + depth * 3.5 * bs;
    const r = (3.3 + depth * 0.7) * Math.min(1.4, bs);
    ctx.save();
    ctx.globalAlpha = a * (0.7 + 0.3 * depth);
    star5(ctx, x, y, r);
    ctx.fillStyle = "#fde047";
    ctx.fill();
    ctx.lineWidth = 0.8;
    ctx.strokeStyle = "rgba(70,45,0,0.85)";
    ctx.stroke();
    ctx.fillStyle = "#fffbe6";
    ctx.beginPath();
    ctx.arc(x, y, r * 0.3, 0, PI2);
    ctx.fill();
    ctx.restore();
  }
}
