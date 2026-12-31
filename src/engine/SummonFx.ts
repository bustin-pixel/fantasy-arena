// ============================================================================
// SummonFx — presentation-only summon entrances.
//
// Each summon (and two kit-spawned arrivals that are not summons: the Dire
// Alpha's howl wolves and the Wildheart's dryads) gets its own way of arriving
// in place of MotionFx's generic pop / drop-in. Picked from the summon-
// entrances mockup (docs/summon-entrances-mockups.md) — all nine were built:
//   grave  — a Skeleton claws up out of cracked, violet-lit earth
//   rift   — a Void Imp steps out of a ring of fire, growing into its colour
//   spirit — a Spirit Wolf forms from spiralling leaves as a glowing spirit
//   charge — the Hunter's Boar barrels in from behind and skids to a stop
//   crate  — a Turret's crate drops, bursts, and the turret ratchets up
//   forged — an Engineer's: the Deep Forge's own crate, and a sentry in it
//   goo    — a slime split arcs out of its parent and lands with a splat
//   split  — a Mirror Image slides out of the Archmage with a shimmer
//   visage — violet light flies out of the Mage's staff, and winds up into a ghost
//   lope   — the Dire Alpha howls and its wolves run in from either side
//   bloom  — the Wildheart's dryads rise out of flowers
//
// Summons fight from the tick they exist, so every BODY motion finishes in
// about half a second; ground marks and particles linger after. The sim only
// stamps `Unit.spawnedBy` on what a kit spawns, which nothing in the sim
// reads, so match outcomes and determinism are untouched.
//
// Same contract as SpellFx: it reads snapshots and never writes them, runs on
// the wall clock, and only draws into the context it is handed:
//   drawSummonGround  — holes, rift glow, skid marks, puddles, petals (under units)
//   drawSummonBack    — per unit, before its body: the rift, the crate, the sprout
//   unitSummon        — how the body itself is drawn this frame
//   drawSummonOverlay — dirt, embers, leaves, sparks, goo, sparkles (over units)
// All positions are world px; time is wall-clock seconds.
// ============================================================================

import { bigness } from "@/assets/bodies";
import { SPLITS } from "@/engine/kits/rares/beats";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import type { BattleSnapshot, MatchPhase, Unit } from "@/types";
import { prefersReducedMotion } from "@/utils/motion";
import { fetchFirst } from "@/assets/imageSprites";
import { QUICK_CRATE, quickBoards, quickCrate } from "@/engine/EntranceForge";
import { inPixels, picture } from "@/engine/EntrancePixels";
import { fireLight, fireRing, fireSparks, RED_FIRE } from "@/engine/FireRing";
import { around, type Area } from "@/engine/PixelPass";

type Ctx = CanvasRenderingContext2D;

export type Entrance =
  | "grave"
  | "rift"
  | "spirit"
  | "charge"
  | "crate"
  | "forged"
  | "goo"
  | "flung"
  | "split"
  | "lope"
  | "bloom"
  | "visage"
  /** There all at once: whoever calls it draws how (engine/rareFx/archmage). */
  | "called";

const ENTRANCE_BY_ID: Record<string, Entrance> = {
  skeleton: "grave",
  void_imp: "rift",
  wolf: "spirit",
  boar: "charge",
  turret: "crate",
  slime_clone: "goo",
  bloatling: "goo",
  slime_squire: "goo",
  sewn_limb: "flung",
  mirror_image: "split",
  visage_ranger: "visage",
  visage_knight: "visage",
  visage_cleric: "visage",
  dire_wolf: "lope",
  dryad: "bloom",
  arcane_wisp: "called",
  archmage_double: "called",
};

// --- geometry + timing (world px / seconds) ----------------------------------
/** Body centre -> feet (the sprite's shadow line). */
const FEET = 26;
const TAU = Math.PI * 2;
/** An arrival is forgotten this long after it starts (its longest tail). */
const LIFE_SEC = 2;

const GRAVE_START = 0.04;
const GRAVE_RISE = 0.5;
const GRAVE_DEPTH = 52;
const IMP_START = 0.08;
const IMP_GROW = 0.3;
const SPIRIT_START = 0.1;
const SPIRIT_GATHER = 0.24;
const CHARGE = { dist: 56, dur: 0.3 };
const LOPE = { dist: 60, dur: 0.34 };
const CRATE_LAND = 0.2;
const CRATE_OPEN = 0.28;
const CRATE_DROP = 72;
const TURRET_RISE = 0.24;
const TURRET_DEPTH = 32;
const GOO_FLY = 0.3;
const GOO_ARC = 26;
/** A piece of the Abomination: off his shoulders, over, and down. */
const FLUNG_FLY = 0.5;
const FLUNG_FROM = 40;
const FLUNG_ARC = 46;
const SPLIT_SLIDE = 0.3;
/** The Mage's light is there; the ghost it makes stands. */
const VISAGE = { there: 0.26, done: 0.62 };
const BLOOM = 0.24;
const BLOOM_RISE = 0.34;
const BLOOM_DEPTH = 48;

/** The body has settled: the health bar and status icons show from here. */
const SETTLE: Record<Entrance, number> = {
  grave: 0.5,
  rift: 0.38,
  spirit: 0.3,
  charge: 0.3,
  crate: 0.5,
  forged: QUICK_CRATE.out / 1000,
  goo: 0.3,
  flung: 0.5,
  split: 0.2,
  lope: 0.34,
  bloom: 0.58,
  called: 0.32,
  visage: 0.55,
};
/** Until the light out of which one of his pictures steps has flown there. */
const DOUBLE_THERE = 0.24;

// --- colours ("r,g,b") ---------------------------------------------------------
const VIOLET = "167,139,250";
const LILAC = "196,181,253";
const CRACK = "20,15,11";
const HOLE = "14,10,8";
const RIM = "90,70,50";
const DIRT_DK = "74,58,42";
const DIRT = "107,86,64";
const DIRT_LT = "138,116,88";
const DUST = "185,170,145";
const SKID = "42,32,24";
const GOLD_LT = "253,230,138";
const SCORCH = "26,11,7";
const LIME = "163,230,53";
const LIME_LT = "190,242,100";
const MOTE = "217,249,157";
const SPIRIT_WHITE = "247,254,231";
const LEAVES = ["101,163,13", "132,204,22", "77,124,15", "163,230,53"];
const WOOD = "139,90,43";
const WOOD_LT = "161,108,55";
const WOOD_DK = "92,58,26";
const STEEL = "156,163,175";
const AMBER = "245,158,11";
const SPARK = "251,191,36";
const SNORT = "245,245,244";
const ARCANE = "147,197,253";
const ARCANE_LT = "191,219,254";
const ARCANE_WHITE = "239,246,255";
const HOWL = "252,165,165";
const SAP = "250,204,21";
const PETAL = "249,168,212";
const PETAL_LT = "251,207,232";
const BUD = "134,239,172";
const STEM = "77,124,15";

// --- state ---------------------------------------------------------------------

interface Arrival {
  uid: string;
  kind: Entrance;
  at: number;
  /** Where it appeared (its feet are at y + FEET). */
  x: number;
  y: number;
  /** Whoever spawned it, where it stood then; null when the sim didn't say.
   *  (A howl's source keeps following the Dire Alpha — see observeSummons.) */
  src: { x: number; y: number } | null;
  srcUid: string | null;
  srcFacing: number;
  /** The spawner's on-field size (the Dire Alpha's howl comes from its head). */
  srcSize: number;
  /** Run-ins: the side it comes in from, -1 left / 1 right. */
  side: number;
  facing: number;
  /** Its own colours, "r,g,b" (a split's goo matches the slime it came from). */
  body: string;
  accent: string;
  seed: number;
}

const arrivals = new Map<string, Arrival>();
const seen = new Set<string>();
let lastTick = -1;
let lastWall = -Infinity;
/** True for the first frame after a reset: what is on the field is just there. */
let baseline = true;
/** prefers-reduced-motion, read once per frame: summons simply appear. */
let reduced = false;

/** The part of the field any summon is arriving on; null when none is. (For the
 *  pixel look, which draws them through a small canvas.) */
export function summonArea(): Area | null {
  let a: Area | null = null;
  for (const s of arrivals.values()) {
    a = around(a, s.x, s.y, 110, 120, 70);
    if (s.src) a = around(a, s.src.x, s.src.y, 70, 110, 50);
  }
  return a;
}
export const isArriving = (uid: string): boolean => arrivals.has(uid);

export function resetSummons(): void {
  arrivals.clear();
  seen.clear();
  lastTick = -1;
  baseline = true;
}

// --- helpers -------------------------------------------------------------------

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const easeOut = (t: number) => 1 - (1 - clamp01(t)) ** 3;
const easeIn = (t: number) => clamp01(t) ** 2;
function easeOutBack(t: number): number {
  const v = clamp01(t) - 1;
  return 1 + 2.70158 * v ** 3 + 1.70158 * v ** 2;
}
/** Stable 0..1 noise: each arrival's particles spread differently, never flicker. */
function rnd(n: number): number {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}
function seedOf(uid: string): number {
  let h = 0;
  for (let i = 0; i < uid.length; i++) h = (h * 31 + uid.charCodeAt(i)) | 0;
  return (Math.abs(h) % 997) * 13;
}
const rgba = (rgb: string, a: number) => `rgba(${rgb},${Math.max(0, Math.min(1, a))})`;
function rgbOf(hex: string): string {
  let h = hex.replace("#", "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h.slice(0, 6), 16);
  if (!Number.isFinite(n)) return "255,255,255";
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
}

/**
 * Which entrance a unit makes when it appears mid-battle, or null for the
 * generic arrival (MotionFx's pop / drop-in). Real summons get theirs however
 * they arrive (a kit, or an Endless boon's wave summon); the Dire Alpha's
 * wolves and the Wildheart's dryads only when a kit made them — the same
 * monsters arriving with a wave still drop in.
 */
export function entranceOf(u: Unit, phase: MatchPhase): Entrance | null {
  if (phase !== "battle") return null;
  const kind = ENTRANCE_BY_ID[u.defId];
  if (!kind) return null;
  if (u.forged) return "forged";
  return u.spawnedBy || SUMMONED_UNIT_IDS.has(u.defId) ? kind : null;
}

// --- observe -------------------------------------------------------------------

/** Advance the memo to this snapshot. Call once per frame, before drawing. */
export function observeSummons(snap: BattleSnapshot, now: number, entrances = false): void {
  // A new match (the tick ran backwards) or a long gap (another screen, a
  // backgrounded tab) restarts the memo, so nothing replays on return.
  if (snap.tick < lastTick || now - lastWall > 1) resetSummons();
  lastWall = now;
  lastTick = snap.tick;
  reduced = prefersReducedMotion();

  const byUid = new Map(snap.units.map((u) => [u.uid, u]));
  for (const u of snap.units) {
    // The vault's Archmage among his three pictures comes in just as they do: nobody
    // shall tell him by that.
    const splits = !!u.rare && u.bossMove?.id === "four_of_him" && u.bossMove.t >= SPLITS && !arrivals.has(u.uid);
    if (seen.has(u.uid) && !splits) continue;
    seen.add(u.uid);
    if (u.defId === "engineer") {
      // What he will send for is on its way before he does.
      fetchFirst(["sentry"]);
      QUICK_CRATE.pictures.forEach(picture);
    }
    if (baseline || reduced || u.state === "dead") continue;
    // Already seen climbing out or walking in (engine/EntranceFx).
    if (entrances && u.entered && !splits) continue;
    const kind = splits ? "called" : entranceOf(u, snap.phase);
    if (!kind) continue;
    const from = u.spawnedBy ? byUid.get(u.spawnedBy) : undefined;
    const src = from ? { x: from.pos.x, y: from.pos.y } : null;
    const away = src ? u.pos.x - src.x : 0;
    const def = getUnitDef(u.defId);
    arrivals.set(u.uid, {
      uid: u.uid,
      kind,
      at: now,
      x: u.pos.x,
      y: u.pos.y,
      src,
      srcUid: from?.uid ?? null,
      srcFacing: from?.facing || 1,
      srcSize: from
        ? bigness(from) * (from.defId === "dire_alpha" ? 1.2 : 1)
        : 1,
      // From the far side of whoever made it (a Hunter's boar comes from
      // behind the Hunter); with nobody to go by, from behind itself.
      side: Math.abs(away) > 1 ? Math.sign(away) : -(u.facing || 1),
      facing: u.facing || 1,
      body: rgbOf(def.color),
      accent: rgbOf(def.accent),
      seed: seedOf(u.uid),
    });
  }
  for (const [uid, a] of arrivals) {
    if (now - a.at > LIFE_SEC) {
      arrivals.delete(uid);
      continue;
    }
    // The howl rings come off the Dire Alpha's head wherever it now stands
    // and faces (it often turns right after howling). A fling or a slide
    // keeps the spot it started from.
    if (a.kind === "lope" && a.srcUid) {
      const from = byUid.get(a.srcUid);
      if (from && from.state !== "dead") {
        a.src = { x: from.pos.x, y: from.pos.y };
        a.srcFacing = from.facing || 1;
        // In the dark he does not howl: they just come.
        if (from.bossMove?.away) a.src = null;
      }
    }
  }
  baseline = false;
}

// --- the body --------------------------------------------------------------------

/** A tint on the body. `band` is a soft horizontal stripe at world `y`
 *  (half-height `h`) instead of a flat wash — the Mirror Image's shimmer. */
export interface SummonTint {
  color: string;
  a: number;
  band?: { y: number; h: number; rgb: string };
}

/** What the Renderer applies to one unit's body this frame. */
export interface UnitSummonFrame {
  /** Not visible yet (inside its crate, under its flower, behind the rift). */
  hidden: boolean;
  /** Offset from the unit's position, world px (a run-in, a fling, a slide). */
  dx: number;
  dy: number;
  /** Raised off the ground (a fling's arc, a spirit's float). */
  lift: number;
  /** Sunk below the ground line, world px; the body is clipped at its feet. */
  sink: number;
  alpha: number;
  tints: SummonTint[];
  /** Health bar + status icons: hidden until the body has settled. */
  bars: boolean;
}

function idleFrame(): UnitSummonFrame {
  return {
    hidden: false,
    dx: 0,
    dy: 0,
    lift: 0,
    sink: 0,
    alpha: 1,
    tints: [],
    bars: true,
  };
}

function srcOffset(a: Arrival): { x: number; y: number } {
  return a.src ? { x: a.src.x - a.x, y: a.src.y - a.y } : { x: 0, y: 0 };
}

/** Per-unit entrance for this frame. */
export function unitSummon(u: Unit, now: number): UnitSummonFrame {
  const out = idleFrame();
  const a = arrivals.get(u.uid);
  // A summon killed mid-entrance just falls, like anything else.
  if (!a || u.state === "dead") return out;
  const s = now - a.at;
  if (s < 0 || s >= LIFE_SEC) return out;
  out.bars = s >= SETTLE[a.kind];

  switch (a.kind) {
    case "grave": {
      if (s < GRAVE_START) {
        out.hidden = true;
        break;
      }
      const q = clamp01((s - GRAVE_START) / GRAVE_RISE);
      if (q >= 1) break;
      out.sink = GRAVE_DEPTH * (1 - easeOut(q));
      out.dx = Math.sin(s * 40) * 1.8 * (1 - q); // clambering
      out.tints.push({ color: "#a78bfa", a: 0.4 * (1 - q) });
      break;
    }
    case "rift": {
      if (s < IMP_START) {
        out.hidden = true;
        break;
      }
      const q = easeOut((s - IMP_START) / IMP_GROW);
      out.dy = -6 * (1 - q);
      const dark = 1 - easeOut((s - 0.14) / 0.32);
      if (dark > 0) out.tints.push({ color: "#1a0505", a: dark });
      break;
    }
    case "spirit": {
      if (s < SPIRIT_START) {
        out.hidden = true;
        break;
      }
      out.alpha = clamp01((s - SPIRIT_START) / 0.16);
      const spirit = 1 - easeOut((s - 0.22) / 0.42);
      if (spirit > 0) {
        out.lift = 4 * spirit;
        out.tints.push({ color: "#ecfccb", a: 0.95 * spirit });
      }
      break;
    }
    case "visage": {
      if (s < VISAGE.there) {
        out.hidden = true;
        break;
      }
      // White at first, and floating down onto its feet.
      const q = 1 - easeOut((s - VISAGE.there) / (VISAGE.done - VISAGE.there));
      out.alpha = clamp01((s - VISAGE.there) / 0.2);
      if (q > 0) {
        out.lift = 7 * q;
        out.tints.push({ color: "#f3e8ff", a: 0.95 * q });
      }
      break;
    }
    case "charge":
    case "lope": {
      const { dist, dur } = a.kind === "charge" ? CHARGE : LOPE;
      out.alpha = clamp01(s / 0.07);
      if (s < dur) {
        out.dx = a.side * dist * (1 - easeOut(s / dur));
        out.lift = Math.abs(Math.sin(s * 38)) * 2.6 * (1 - (s / dur) * 0.5); // gallop
      }
      break;
    }
    case "crate": {
      if (s < CRATE_OPEN) {
        out.hidden = true; // drawSummonBack draws the crate
        break;
      }
      const q = (s - CRATE_OPEN) / TURRET_RISE;
      // easeOutBack overshoots: the turret ratchets up a touch too far, settles.
      if (q < 1) out.sink = TURRET_DEPTH * (1 - easeOutBack(q));
      break;
    }
    case "forged":
      out.hidden = s * 1000 < QUICK_CRATE.out; // drawCrated draws it till then
      break;
    case "flung": {
      const off = srcOffset(a);
      if (s < FLUNG_FLY) {
        const q = s / FLUNG_FLY;
        out.dx = off.x * (1 - q);
        out.dy = off.y * (1 - q);
        out.lift = FLUNG_FROM * (1 - q) + FLUNG_ARC * 4 * q * (1 - q);
      } else {
        // It bounces once.
        out.lift = 5 * Math.sin(Math.PI * clamp01((s - FLUNG_FLY) / 0.16));
      }
      break;
    }
    case "goo": {
      const off = srcOffset(a);
      if (s < GOO_FLY) {
        const q = s / GOO_FLY;
        out.dx = off.x * (1 - q);
        out.dy = off.y * (1 - q);
        out.lift = GOO_ARC * Math.sin(Math.PI * q) + 4 * (1 - q);
      }
      break;
    }
    case "split": {
      const off = srcOffset(a);
      const q = easeOut(s / SPLIT_SLIDE);
      out.dx = off.x * (1 - q);
      out.dy = off.y * (1 - q);
      out.alpha = 0.3 + 0.7 * clamp01(s / 0.25);
      if (s < 0.16) out.tints.push({ color: "#bfdbfe", a: 0.55 * (1 - s / 0.16) });
      const b = (s - 0.08) / 0.4;
      if (b > 0 && b < 1) {
        out.tints.push({
          color: "#eff6ff",
          a: 0.95,
          band: { y: lerp(u.pos.y + FEET + 4, u.pos.y - 34, b), h: 9, rgb: ARCANE_WHITE },
        });
      }
      break;
    }
    case "called": {
      const from = u.defId === "arcane_wisp" ? 0.05 : DOUBLE_THERE;
      if (s < from) out.hidden = true;
      else if (s < from + 0.3) out.tints.push({ color: "#d8ecff", a: 0.85 * (1 - (s - from) / 0.3) });
      break;
    }
    case "bloom": {
      const q = (s - BLOOM - 0.02) / BLOOM_RISE;
      if (q <= 0) {
        out.hidden = true; // drawSummonBack draws the sprout and bud
        break;
      }
      if (q < 1) {
        out.sink = BLOOM_DEPTH * (1 - easeOut(q));
        out.tints.push({ color: "#fde68a", a: 0.55 * (1 - q) });
      }
      break;
    }
  }
  return out;
}

// --- draw: per unit, behind the body ---------------------------------------------

/** The rift, the falling crate, the sprout, the spirit's glow — drawn in the
 *  unit's depth slot, before its body. */
export function drawSummonBack(ctx: Ctx, u: Unit, now: number): void {
  const a = arrivals.get(u.uid);
  if (!a) return;
  const s = now - a.at;
  if (s < 0 || s >= LIFE_SEC) return;
  ctx.save();
  if (a.kind === "rift") onFeet(ctx, a, (c) => fireRing(c, s * 1000, riftOpen(s), RED_FIRE));
  else backOf(ctx, a, u, s);
  ctx.restore();
}

function backOf(ctx: Ctx, a: Arrival, u: Unit, s: number): void {
  switch (a.kind) {
    case "spirit": {
      if (s < SPIRIT_START || u.state === "dead") break;
      const spirit = 1 - easeOut((s - 0.22) / 0.42);
      glow(ctx, u.pos.x, u.pos.y + 4, 28, LIME_LT, 0.5 * spirit * clamp01((s - SPIRIT_START) / 0.16));
      break;
    }
    case "crate": {
      if (s >= CRATE_OPEN) break;
      let lift = 0;
      let sq = 1;
      if (s < CRATE_LAND) lift = CRATE_DROP * (1 - (s / CRATE_LAND) ** 2);
      else sq = 1 - 0.16 * Math.sin((Math.PI * (s - CRATE_LAND)) / (CRATE_OPEN - CRATE_LAND));
      crate(ctx, a.x, a.y + FEET, lift, sq);
      break;
    }
    case "bloom":
      if (s < BLOOM + 0.04) sprout(ctx, a.x, a.y + FEET, s);
      break;
  }
}

// --- draw: ground ------------------------------------------------------------------

/** An Engineer's crate and what climbs out of it. Whole pixels already, and it comes from
 *  out of sight: not one for the small canvas the others are drawn on. `px`: screen pixels to
 *  a sprite pixel; `ratio`: sprite pixels to one unit of the field; `top`: the field's y at the
 *  top of the screen. False if it is not one of those. */
export function drawCrated(ctx: Ctx, u: Unit, now: number, px: number, ratio: number, top: number): boolean {
  const a = arrivals.get(u.uid);
  if (a?.kind !== "forged") return false;
  const t = (now - a.at) * 1000;
  const feet = a.y + FEET;
  if (t >= 0 && u.state !== "dead") inPixels(ctx, { x: a.x, y: feet }, px, (c) => quickCrate(c, t, Math.max(200, (feet - top) * ratio + 60), a.seed));
  return true;
}
/** Still shut in its crate: what it shoots is not to be seen yet. */
export function inCrate(uid: string, now: number): boolean {
  const a = arrivals.get(uid);
  return a?.kind === "forged" && (now - a.at) * 1000 < QUICK_CRATE.open;
}

/** Marks on the floor, under every unit. */
export function drawSummonGround(ctx: Ctx, now: number): void {
  if (arrivals.size === 0) return;
  ctx.save();
  groundPass(ctx, now);
  ctx.restore();
}

function groundPass(ctx: Ctx, now: number): void {
  const glowed = new Set<string>();
  for (const a of arrivals.values()) {
    const s = now - a.at;
    if (s < 0) continue;
    const gx = a.x;
    const gy = a.y + FEET;
    switch (a.kind) {
      case "grave":
        graveGround(ctx, gx, gy, s, a.seed);
        break;
      case "rift": {
        onFeet(ctx, a, (c) => fireLight(c, riftOpen(s), RED_FIRE));
        const scorch = clamp01(s / 0.15) * (1 - clamp01((s - 0.7) / 0.8));
        if (scorch > 0) {
          ctx.fillStyle = rgba(SCORCH, 0.45 * scorch);
          ctx.beginPath();
          ctx.ellipse(gx, gy, 11, 3.6, 0, 0, TAU);
          ctx.fill();
        }
        break;
      }
      case "spirit":
        groundGlow(ctx, gx, gy, 22, 7.5, LIME, 0.45 * clamp01(s / 0.2) * (1 - clamp01((s - 0.4) / 0.6)));
        ring(ctx, gx, gy, (s - 0.22) / 0.55, 6, 34, LIME_LT, 1.5);
        break;
      case "visage": {
        const q = clamp01(s / VISAGE.there) * (1 - clamp01((s - 0.6) / 0.7));
        groundGlow(ctx, gx, gy, 20, 7, VIOLET, 0.5 * q);
        ring(ctx, gx, gy, (s - VISAGE.there) / 0.5, 5, 28, LILAC, 1.5);
        break;
      }
      case "charge":
        runGround(ctx, a, s, CHARGE.dist, CHARGE.dur);
        break;
      case "lope":
        runGround(ctx, a, s, LOPE.dist, LOPE.dur);
        break;
      case "crate":
        if (s < CRATE_OPEN) {
          const q = clamp01(s / CRATE_LAND);
          ctx.fillStyle = rgba("0,0,0", 0.12 + 0.2 * q);
          ctx.beginPath();
          ctx.ellipse(gx, gy, 5 + 8 * q, 2 + 2 * q, 0, 0, TAU);
          ctx.fill();
        }
        dust(ctx, gx, gy, (s - CRATE_LAND) / 0.5);
        break;
      case "forged":
        if (s * 1000 < QUICK_CRATE.empty) break;
        ctx.globalAlpha = 1 - clamp01((s - LIFE_SEC + 0.6) / 0.55);
        onFeet(ctx, a, quickBoards);
        ctx.globalAlpha = 1;
        break;
      case "goo":
        gooGround(ctx, a, s);
        break;
      case "flung":
        dust(ctx, gx, gy, (s - FLUNG_FLY) / 0.5);
        break;
      case "split":
        if (a.src) ring(ctx, a.src.x, a.src.y + FEET, s / 0.5, 6, 26, ARCANE);
        ring(ctx, gx, gy, (s - 0.26) / 0.5, 4, 18, ARCANE_LT);
        break;
      case "bloom": {
        // The fallen Wildheart's glow, once for the pair of dryads it leaves.
        if (a.src) {
          const key = a.srcUid ?? `${Math.round(a.src.x)},${Math.round(a.src.y)}`;
          if (!glowed.has(key)) {
            glowed.add(key);
            groundGlow(ctx, a.src.x, a.src.y + FEET, 30, 10, SAP, 0.45 * (1 - clamp01(s / 1.4)));
          }
        }
        bloomGround(ctx, gx, gy, s);
        break;
      }
    }
  }
}

// --- draw: overlay -----------------------------------------------------------------

/** Particles and light in front of the units. */
export function drawSummonOverlay(ctx: Ctx, now: number): void {
  if (arrivals.size === 0) return;
  ctx.save();
  overlayPass(ctx, now);
  ctx.restore();
}

function overlayPass(ctx: Ctx, now: number): void {
  const howled = new Set<string>();
  for (const a of arrivals.values()) {
    const s = now - a.at;
    if (s < 0) continue;
    const gx = a.x;
    const gy = a.y + FEET;
    const seed = a.seed;
    switch (a.kind) {
      case "grave": {
        bits(ctx, s, { x: gx, y: gy - 2, t0: 0.04, n: 6, seed, vx: [-60, 60], vy: [55, 125], g: 320, life: 0.6, colors: [DIRT_DK, DIRT], size: 1.9 });
        bits(ctx, s, { x: gx, y: gy - 2, t0: 0.12, n: 5, seed: seed + 40, vx: [-50, 50], vy: [45, 100], g: 320, life: 0.55, colors: [DIRT, DIRT_DK], size: 1.5 });
        for (let i = 0; i < 7; i++) {
          const t = s - (0.05 + i * 0.08);
          if (t < 0 || t > 0.85) continue;
          const v = t / 0.85;
          ctx.fillStyle = rgba(LILAC, (1 - v) * 0.85);
          ctx.beginPath();
          ctx.arc(gx + Math.sin(i * 2.3 + t * 6) * 7, gy - 3 - t * 40, 1.7 * (1 - v) + 0.5, 0, TAU);
          ctx.fill();
        }
        break;
      }
      case "rift":
        onFeet(ctx, a, (c) => fireSparks(c, s * 1000, RED_FIRE, a.seed, 40, 460, 470));
        break;
      case "spirit":
        spiritOverlay(ctx, a, s);
        break;
      case "visage":
        visageOverlay(ctx, a, s);
        break;
      case "charge":
        runSpray(ctx, a, s, CHARGE.dur);
        // Two snorts from the snout once it has stopped.
        for (const [t0, j] of [
          [0.4, 0],
          [0.64, 1],
        ]) {
          const p = (s - t0) / 0.55;
          if (p < 0 || p >= 1) continue;
          const x = gx + a.facing * (15 + 9 * p + j);
          const y = a.y + 3 - 5 * p;
          puff(ctx, x, y, p, 1.4, 5, SNORT, 0.5);
          puff(ctx, x + a.facing * 2, y + 1.5, p, 1, 3.5, SNORT, 0.35);
        }
        break;
      case "lope": {
        runSpray(ctx, a, s, LOPE.dur);
        if (!a.src) break;
        const key = a.srcUid ?? `${Math.round(a.src.x)},${Math.round(a.src.y)}`;
        if (howled.has(key)) break;
        howled.add(key);
        howl(ctx, a, s);
        break;
      }
      case "crate":
        crateOverlay(ctx, a, s);
        break;
      case "goo": {
        bits(ctx, s, { x: gx, y: gy - 3, t0: GOO_FLY, n: 10, seed, vx: [-75, 75], vy: [30, 95], g: 420, life: 0.42, colors: [a.body, a.body, a.accent], size: 2.2, round: true });
        if (a.src) {
          bits(ctx, s, { x: a.src.x, y: a.src.y + 8, t0: 0, n: 5, seed: seed + 200, vx: [-30, 30], vy: [30, 70], g: 420, life: 0.35, colors: [a.body, a.accent], size: 1.8, round: true, floor: 20 });
        }
        break;
      }
      case "split": {
        const off = srcOffset(a);
        for (let i = 0; i < 9; i++) {
          const t0 = 0.03 + i * 0.035;
          const t = s - t0;
          if (t < 0 || t > 0.38) continue;
          const along = 1 - easeOut(t0 / SPLIT_SLIDE);
          const px = gx + off.x * along + (rnd(seed + i + 9) - 0.5) * 34;
          const py = a.y + off.y * along + (rnd(seed + i) - 0.5) * 36 - 6;
          const k = Math.sin((Math.PI * t) / 0.38);
          glow(ctx, px, py, 5 * k, ARCANE, 0.5 * k);
          star(ctx, px, py, 3.4 * k, ARCANE_WHITE, 0.95);
        }
        break;
      }
      case "bloom":
        for (let i = 0; i < 9; i++) {
          const t = s - (BLOOM + i * 0.07);
          if (t < 0 || t > 0.9) continue;
          const v = t / 0.9;
          ctx.fillStyle = rgba(GOLD_LT, (1 - v) * 0.9);
          ctx.beginPath();
          ctx.arc(gx + (rnd(seed + i + 3) - 0.5) * 16 + Math.sin(t * 5 + i) * 3, gy - 4 - t * 38, 1.2 * (1 - v) + 0.4, 0, TAU);
          ctx.fill();
        }
        break;
    }
  }
}

// --- the pieces --------------------------------------------------------------------

function glow(ctx: Ctx, x: number, y: number, r: number, rgb: string, a: number): void {
  if (a <= 0.003 || r <= 0) return;
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgba(rgb, a));
  g.addColorStop(1, rgba(rgb, 0));
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, TAU);
  ctx.fill();
}

function groundGlow(ctx: Ctx, x: number, y: number, rx: number, ry: number, rgb: string, a: number): void {
  if (a <= 0.003) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(1, ry / rx);
  glow(ctx, 0, 0, rx, rgb, a);
  ctx.restore();
}

function ring(ctx: Ctx, x: number, y: number, p: number, r0: number, r1: number, rgb: string, w = 1.4): void {
  if (p < 0 || p >= 1) return;
  const r = lerp(r0, r1, easeOut(p));
  ctx.strokeStyle = rgba(rgb, 0.75 * (1 - p));
  ctx.lineWidth = w;
  ctx.beginPath();
  ctx.ellipse(x, y, r, r * 0.34, 0, 0, TAU);
  ctx.stroke();
}

function star(ctx: Ctx, x: number, y: number, r: number, rgb: string, a: number): void {
  if (r <= 0 || a <= 0) return;
  ctx.fillStyle = rgba(rgb, a);
  ctx.beginPath();
  ctx.moveTo(x, y - r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.quadraticCurveTo(x, y, x, y + r);
  ctx.quadraticCurveTo(x, y, x - r, y);
  ctx.quadraticCurveTo(x, y, x, y - r);
  ctx.fill();
}

function leaf(ctx: Ctx, x: number, y: number, rot: number, size: number, rgb: string, a: number): void {
  if (a <= 0 || size <= 0) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.fillStyle = rgba(rgb, a);
  ctx.beginPath();
  ctx.ellipse(0, 0, size, size * 0.45, 0, 0, TAU);
  ctx.fill();
  ctx.strokeStyle = rgba("20,40,10", 0.5 * a);
  ctx.lineWidth = 0.4;
  ctx.beginPath();
  ctx.moveTo(-size, 0);
  ctx.lineTo(size, 0);
  ctx.stroke();
  ctx.restore();
}

function puff(ctx: Ctx, x: number, y: number, p: number, r0: number, r1: number, rgb: string, a0: number): void {
  if (p < 0 || p >= 1) return;
  ctx.fillStyle = rgba(rgb, a0 * (1 - p));
  ctx.beginPath();
  ctx.arc(x, y, lerp(r0, r1, easeOut(p)), 0, TAU);
  ctx.fill();
}

/** The game's landing dust (Renderer's drawDust), at a feet line. */
function dust(ctx: Ctx, x: number, feetY: number, p: number): void {
  if (p < 0 || p >= 1) return;
  const y = feetY - 2;
  ctx.fillStyle = rgba(DUST, 0.3 * (1 - p));
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    const side = i % 2 ? 1 : -1;
    const px = x + side * (4 + i * 3 + p * 25);
    const py = y - p * 4 - (i % 3);
    const r = 2 + p * 5;
    ctx.moveTo(px + r, py);
    ctx.arc(px, py, r, 0, TAU);
  }
  ctx.fill();
}

function dustKick(ctx: Ctx, x: number, y: number, p: number): void {
  if (p < 0 || p >= 1) return;
  ctx.fillStyle = rgba(DUST, 0.32 * (1 - p));
  ctx.beginPath();
  for (let i = 0; i < 3; i++) {
    const px = x + (i - 1) * (2 + p * 5);
    const py = y - p * 5 - (i % 2) * 1.5;
    const r = 1.5 + p * 3.5;
    ctx.moveTo(px + r, py);
    ctx.arc(px, py, r, 0, TAU);
  }
  ctx.fill();
}

interface Bits {
  x: number;
  y: number;
  t0: number;
  n: number;
  seed: number;
  vx: [number, number];
  /** Launch speed upward, px/s. */
  vy: [number, number];
  g: number;
  life: number;
  colors: string[];
  size: number;
  round?: boolean;
  /** Stop drawing a bit once it has fallen this far below its start. */
  floor?: number;
}

/** Ballistic bits — dirt, goo, embers — launched together and falling. */
function bits(ctx: Ctx, s: number, b: Bits): void {
  const floor = b.floor ?? 5;
  for (let i = 0; i < b.n; i++) {
    const t = s - (b.t0 + rnd(b.seed + i) * 0.06);
    if (t < 0 || t > b.life) continue;
    const vx = lerp(b.vx[0], b.vx[1], rnd(b.seed + i + 31));
    const vy = -lerp(b.vy[0], b.vy[1], rnd(b.seed + i + 57));
    const px = b.x + vx * t;
    const py = b.y + vy * t + 0.5 * b.g * t * t;
    if (py > b.y + floor) continue;
    const r = b.size * (0.7 + 0.8 * rnd(b.seed + i + 83));
    ctx.fillStyle = rgba(b.colors[i % b.colors.length], 1 - t / b.life);
    if (b.round) {
      ctx.beginPath();
      ctx.arc(px, py, r * 0.75, 0, TAU);
      ctx.fill();
    } else {
      ctx.fillRect(px - r / 2, py - r / 2, r, r);
    }
  }
}

// grave --------------------------------------------------------------------------

function graveGround(ctx: Ctx, gx: number, gy: number, s: number, seed: number): void {
  const open = easeOut(s / 0.1);
  const fade = 1 - clamp01((s - 0.8) / 0.7);
  if (fade <= 0) return;
  ctx.strokeStyle = rgba(CRACK, 0.85 * fade);
  ctx.lineWidth = 1.1;
  ctx.lineCap = "round";
  ctx.beginPath();
  for (let i = 0; i < 7; i++) {
    const ang = (i / 7) * TAU + rnd(seed + i) * 0.6;
    const len = (14 + rnd(seed + i + 7) * 9) * open;
    ctx.moveTo(gx + Math.cos(ang) * 7, gy + Math.sin(ang) * 2.5);
    ctx.lineTo(gx + Math.cos(ang + 0.25) * len * 0.6, gy + Math.sin(ang + 0.25) * len * 0.23);
    ctx.lineTo(gx + Math.cos(ang) * len, gy + Math.sin(ang) * len * 0.38);
  }
  ctx.stroke();
  const k = open * fade;
  ctx.fillStyle = rgba(HOLE, 0.95 * k);
  ctx.beginPath();
  ctx.ellipse(gx, gy, 13 * open, 4.6 * open, 0, 0, TAU);
  ctx.fill();
  ctx.strokeStyle = rgba(RIM, 0.9 * k);
  ctx.lineWidth = 1.6;
  ctx.stroke();
  groundGlow(ctx, gx, gy, 18, 6.5, VIOLET, 0.6 * clamp01(s / 0.08) * (1 - clamp01((s - 0.45) / 0.6)));
}

// rift ---------------------------------------------------------------------------

/** The rift is the ring of fire the Sealed Vault's imps use too (engine/FireRing). */
const riftOpen = (s: number): number => (s < 0 ? 0 : s < 0.14 ? s / 0.14 : s < 0.4 ? 1 : 1 - (s - 0.4) / 0.14);
const onFeet = (ctx: Ctx, a: Arrival, draw: (c: Ctx) => void) => inPixels(ctx, { x: a.x, y: a.y + FEET }, 1, draw);

// spirit -------------------------------------------------------------------------

/** Nine lights out of the staff, one after the other; then they wind up round the ghost. */
function visageOverlay(ctx: Ctx, a: Arrival, s: number): void {
  const [gx, gy] = [a.x, a.y + FEET];
  for (let i = 0; i < 9; i++) {
    const t = s - i * 0.02;
    if (t < 0) continue;
    if (t < VISAGE.there) {
      if (!a.src) continue;
      const q = easeOut(t / VISAGE.there);
      const x = lerp(a.src.x, gx, q);
      const y = lerp(a.src.y - 30, gy - 4, q) - Math.sin(Math.PI * q) * (10 + 16 * rnd(a.seed + i));
      glow(ctx, x, y, 5, VIOLET, 0.55);
      star(ctx, x, y, 2.6, LILAC, 0.95);
      continue;
    }
    const up = (t - VISAGE.there) / 0.75;
    if (up > 1) continue;
    const th = (i / 9) * TAU + up * 7;
    const r = 17 * (1 - 0.45 * up);
    const [x, y] = [gx + Math.cos(th) * r, gy - 2 - up * 56 + Math.sin(th) * r * 0.35];
    glow(ctx, x, y, 4, VIOLET, 0.45 * (1 - up));
    star(ctx, x, y, 2.4 * (1 - up) + 0.6, LILAC, 0.9 * (1 - up));
  }
}

function spiritOverlay(ctx: Ctx, a: Arrival, s: number): void {
  const cx = a.x;
  const cy = a.y + 4;
  for (let i = 0; i < 11; i++) {
    const base = (i / 11) * TAU;
    const col = LEAVES[i % LEAVES.length];
    if (s < SPIRIT_GATHER) {
      // Spiralling in to one point.
      const r = 34 * (1 - easeIn(s / SPIRIT_GATHER)) + 5;
      const th = base + s * 8;
      leaf(ctx, cx + Math.cos(th) * r, cy + Math.sin(th) * r * 0.6, th + 1.2, 2.8, col, clamp01(s / 0.08));
    } else {
      // Then scattering and drifting down.
      const t = s - SPIRIT_GATHER;
      if (t > 1.1) continue;
      const ang = base + rnd(a.seed + i) * 0.5;
      const out = 6 + 34 * easeOut(t / 0.35);
      const x = cx + Math.cos(ang) * out + Math.sin(t * 8 + i) * 3;
      const y = cy + Math.sin(ang) * out * 0.55 - 12 * easeOut(t / 0.3) + 26 * Math.max(0, t - 0.3) ** 1.2;
      leaf(ctx, x, y, t * 7 + i, 2.8, col, 1 - t / 1.1);
    }
  }
  if (s < SPIRIT_GATHER) {
    for (let i = 0; i < 8; i++) {
      const th = (i / 8) * TAU - s * 6 + 0.4;
      const r = 40 * (1 - easeIn(s / SPIRIT_GATHER));
      ctx.fillStyle = rgba(MOTE, 0.9 * clamp01(s / 0.06));
      ctx.beginPath();
      ctx.arc(cx + Math.cos(th) * r, cy + Math.sin(th) * r * 0.6, 1.3, 0, TAU);
      ctx.fill();
    }
  }
  const f = (s - 0.2) / 0.22;
  if (f > 0 && f < 1) glow(ctx, cx, cy, 10 + 20 * f, SPIRIT_WHITE, 0.8 * (1 - f));
}

// run-ins (charge / lope) --------------------------------------------------------

function runX(a: Arrival, s: number, dist: number, dur: number): number {
  return a.x + a.side * dist * (1 - easeOut(s / dur));
}

function runGround(ctx: Ctx, a: Arrival, s: number, dist: number, dur: number): void {
  const feet = a.y + FEET;
  for (let k = 0; k * 0.05 < dur; k++) {
    const tk = k * 0.05;
    dustKick(ctx, runX(a, tk, dist, dur), feet - 1, (s - tk) / 0.45);
  }
  // Skid marks over the last stretch, fading after.
  const m = clamp01((s - dur * 0.55) / (dur * 0.45));
  const fade = 1 - clamp01((s - 0.7) / 0.8);
  if (m > 0 && fade > 0) {
    const x0 = runX(a, dur * 0.55, dist, dur);
    const x1 = runX(a, Math.min(s, dur), dist, dur);
    ctx.strokeStyle = rgba(SKID, 0.5 * fade);
    ctx.lineWidth = 1.3;
    ctx.lineCap = "round";
    ctx.beginPath();
    for (const oy of [-2.2, 2.2]) {
      ctx.moveTo(x0, feet + oy);
      ctx.lineTo(x1, feet + oy);
    }
    ctx.stroke();
  }
  dust(ctx, a.x, feet, (s - dur + 0.02) / 0.5);
}

/** Dirt sprayed ahead as it skids to a stop. */
function runSpray(ctx: Ctx, a: Arrival, s: number, dur: number): void {
  const dir = -a.side;
  bits(ctx, s, {
    x: a.x + dir * 8,
    y: a.y + FEET - 2,
    t0: dur - 0.03,
    n: 8,
    seed: a.seed + 7,
    vx: dir > 0 ? [35, 95] : [-95, -35],
    vy: [25, 80],
    g: 380,
    life: 0.45,
    colors: [DIRT, DIRT_LT],
    size: 1.6,
  });
}

/** Sound rings off the Dire Alpha's head as its pack arrives. */
function howl(ctx: Ctx, a: Arrival, s: number): void {
  if (!a.src) return;
  const k = a.srcSize;
  const f = a.srcFacing >= 0 ? 1 : -1;
  const hx = a.src.x + f * 29 * k;
  const hy = a.src.y + FEET - 39 * k;
  // Opening up and forward, the way it faces.
  const a0 = f > 0 ? -Math.PI / 2 - 0.2 : Math.PI - 0.15;
  const a1 = f > 0 ? 0.15 : (3 * Math.PI) / 2 + 0.2;
  ctx.lineWidth = 1.5;
  for (let j = 0; j < 3; j++) {
    const p = (s - j * 0.12) / 0.6;
    if (p < 0 || p >= 1) continue;
    ctx.strokeStyle = rgba(HOWL, 0.6 * (1 - p));
    ctx.beginPath();
    ctx.arc(hx, hy, 6 + 30 * easeOut(p), a0, a1);
    ctx.stroke();
  }
}

// crate --------------------------------------------------------------------------

/** A wooden supply crate standing on `feetY`, raised by `lift`, squashed by `sq`. */
function crate(ctx: Ctx, x: number, feetY: number, lift: number, sq: number): void {
  const w = 20 * (1 + (1 - sq) * 0.6);
  const h = 17 * sq;
  const bx = x - w / 2;
  const by = feetY - h - lift;
  ctx.fillStyle = rgba(WOOD, 1);
  ctx.fillRect(bx, by, w, h);
  ctx.fillStyle = rgba(WOOD_LT, 1);
  ctx.fillRect(bx, by, w, 3 * sq);
  ctx.strokeStyle = rgba(WOOD_DK, 1);
  ctx.lineWidth = 1;
  ctx.strokeRect(bx + 0.5, by + 0.5, w - 1, h - 1);
  ctx.beginPath();
  ctx.moveTo(bx + 1, by + 3 * sq);
  ctx.lineTo(bx + w - 1, by + h - 1);
  ctx.moveTo(bx + w - 1, by + 3 * sq);
  ctx.lineTo(bx + 1, by + h - 1);
  ctx.stroke();
  ctx.fillStyle = rgba(STEEL, 1);
  for (const [cx, cy] of [
    [bx, by],
    [bx + w - 2.5, by],
    [bx, by + h - 2.5],
    [bx + w - 2.5, by + h - 2.5],
  ]) {
    ctx.fillRect(cx, cy, 2.5, 2.5);
  }
  ctx.fillStyle = rgba(AMBER, 1);
  ctx.beginPath();
  ctx.arc(x, by + h * 0.58, 1.8, 0, TAU);
  ctx.fill();
}

const BOARDS = [
  { vx: -60, vy: -70, w: 3, h: 15, r: -7, x: -8, yo: 0 },
  { vx: 62, vy: -66, w: 3, h: 15, r: 7, x: 8, yo: 0 },
  { vx: 12, vy: -120, w: 20, h: 3, r: 10, x: 0, yo: -10 },
  { vx: -24, vy: -45, w: 14, h: 3, r: -4, x: -2, yo: -2 },
];

function crateOverlay(ctx: Ctx, a: Arrival, s: number): void {
  const feet = a.y + FEET;
  const t = s - CRATE_OPEN;
  if (t >= 0 && t < 0.55) {
    // The crate's boards fly apart.
    for (const b of BOARDS) {
      ctx.save();
      ctx.translate(a.x + b.x + b.vx * t, feet - 8 + b.yo + b.vy * t + 230 * t * t);
      ctx.rotate(b.r * t);
      ctx.fillStyle = rgba(WOOD, 1 - t / 0.55);
      ctx.fillRect(-b.w / 2, -b.h / 2, b.w, b.h);
      ctx.strokeStyle = rgba(WOOD_DK, 1 - t / 0.55);
      ctx.lineWidth = 0.6;
      ctx.strokeRect(-b.w / 2, -b.h / 2, b.w, b.h);
      ctx.restore();
    }
    // Sparks.
    ctx.lineWidth = 1;
    for (let i = 0; i < 11; i++) {
      const tt = t - rnd(a.seed + i) * 0.05;
      if (tt < 0 || tt > 0.32) continue;
      const ang = -Math.PI * (0.08 + 0.84 * rnd(a.seed + i + 4));
      const v = 70 + rnd(a.seed + i + 8) * 75;
      const x = a.x + Math.cos(ang) * v * tt;
      const y = feet - 10 + Math.sin(ang) * v * tt + 200 * tt * tt;
      const vx = Math.cos(ang) * v;
      const vy = Math.sin(ang) * v + 400 * tt;
      ctx.strokeStyle = rgba(i % 2 ? SPARK : GOLD_LT, 1 - tt / 0.32);
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x - vx * 0.03, y - vy * 0.03);
      ctx.stroke();
    }
    glow(ctx, a.x, feet - 10, 16, SPARK, 0.6 * (1 - clamp01(t / 0.18)));
  }
  // A glint as it locks into place.
  const g = (s - 0.5) / 0.3;
  if (g > 0 && g < 1) star(ctx, a.x + 3, a.y - 8, 5 * Math.sin(Math.PI * g), "255,251,235", 0.95);
}

// goo ----------------------------------------------------------------------------

function gooGround(ctx: Ctx, a: Arrival, s: number): void {
  const feet = a.y + FEET;
  const fade = 1 - clamp01((s - 0.9) / 0.9);
  if (s >= GOO_FLY && fade > 0) {
    const rx = 5 + 11 * easeOut((s - GOO_FLY) / 0.12);
    ctx.fillStyle = rgba(a.body, 0.42 * fade);
    ctx.beginPath();
    ctx.ellipse(a.x, feet, rx, rx * 0.36, 0, 0, TAU);
    ctx.fill();
    ctx.fillStyle = rgba(a.accent, 0.3 * fade);
    ctx.beginPath();
    ctx.ellipse(a.x - rx * 0.3, feet - 1, rx * 0.35, rx * 0.12, 0, 0, TAU);
    ctx.fill();
  }
  // Drips along the way it flew.
  if (!a.src) return;
  for (let i = 1; i <= 3; i++) {
    const q = i / 4;
    const ts = q * GOO_FLY + 0.08;
    if (s < ts) continue;
    const f = 1 - clamp01((s - ts - 0.4) / 0.6);
    if (f <= 0) continue;
    ctx.fillStyle = rgba(a.body, 0.35 * f);
    ctx.beginPath();
    ctx.ellipse(lerp(a.src.x, a.x, q), lerp(a.src.y, a.y, q) + FEET, 1.8, 0.8, 0, 0, TAU);
    ctx.fill();
  }
}

// bloom --------------------------------------------------------------------------

function bloomGround(ctx: Ctx, gx: number, gy: number, s: number): void {
  const fade = 1 - clamp01((s - 0.9) / 0.7);
  if (fade <= 0) return;
  groundGlow(ctx, gx, gy, 16, 5.5, GOLD_LT, 0.4 * clamp01(s / 0.2) * fade);
  if (s < BLOOM) return;
  // Petals opening flat on the ground.
  const o = easeOutBack((s - BLOOM) / 0.14);
  for (let i = 0; i < 6; i++) {
    const ang = (i / 6) * TAU + 0.3;
    const len = 9 * o;
    ctx.save();
    ctx.translate(gx, gy);
    ctx.scale(1, 0.4);
    ctx.rotate(ang);
    ctx.translate(len * 0.55, 0);
    ctx.fillStyle = rgba(i % 2 ? PETAL_LT : PETAL, 0.95 * fade);
    ctx.beginPath();
    ctx.ellipse(0, 0, Math.max(0, len * 0.55), 3.2, 0, 0, TAU);
    ctx.fill();
    ctx.restore();
  }
  ctx.fillStyle = rgba(GOLD_LT, 0.9 * fade);
  ctx.beginPath();
  ctx.ellipse(gx, gy, 3, 1.3, 0, 0, TAU);
  ctx.fill();
}

/** A sprout pushing up with two leaves, a bud swelling on top. */
function sprout(ctx: Ctx, gx: number, gy: number, s: number): void {
  const h = 13 * easeOut(s / 0.14);
  const lf = clamp01(s / 0.1);
  ctx.strokeStyle = rgba(STEM, 1);
  ctx.lineWidth = 1.4;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(gx, gy);
  ctx.quadraticCurveTo(gx - 3, gy - h * 0.5, gx + 0.5, gy - h);
  ctx.stroke();
  leaf(ctx, gx - 2.5, gy - h * 0.45, -0.6, 2.4 * lf, LEAVES[0], 1);
  leaf(ctx, gx + 2.2, gy - h * 0.3, 0.7, 2.2 * lf, LEAVES[1], 1);
  const b = easeOut((s - 0.08) / 0.14);
  if (b <= 0) return;
  ctx.fillStyle = rgba(BUD, 1);
  ctx.beginPath();
  ctx.ellipse(gx + 0.5, gy - h - 2 * b, 2.6 * b, 3.6 * b, 0, 0, TAU);
  ctx.fill();
  ctx.fillStyle = rgba(PETAL, 1);
  ctx.beginPath();
  ctx.ellipse(gx + 0.5, gy - h - 4.5 * b, 1.4 * b, 1.6 * b, 0, 0, TAU);
  ctx.fill();
}
