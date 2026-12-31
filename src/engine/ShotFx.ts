// ============================================================================
// ShotFx — what flies: arrows, fireballs, bones, knives.
//
// Everybody shoots what its own pictures show (assets/shots). It leaves the tip of the
// staff or the string (assets/shotTips) in the picture that lets go of it (`hit` in the
// sprites' manifest), and it is there when the blow lands. Presentation only: the
// simulation's shot slides over the floor from middle to middle, and all that is taken
// from it is how much of its way is left.
// ============================================================================

import { demonOf } from "@/data/units";
import type { BattleSnapshot, Projectile, Unit, Vec2 } from "@/types";
import { bodyOf, isVaultMage } from "@/assets/bodies";
import { LOADED, LOOKS, paintShot, RAISED_SHOT, SHARP, SHOT_OF, SPELL_SHOT, WAYS, type Look, type LookId } from "@/assets/shots";
import { clamp01, hash } from "@/engine/EntrancePixels";
import { inSpritePixels } from "@/engine/PixelPass";
import { inCrate } from "@/engine/SummonFx";
import { disc } from "@/engine/pixels";
import { TICK_RATE } from "@/utils/constants";
import { prefersReducedMotion } from "@/utils/motion";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;

/** How long what it leaves behind is to be seen at most, and what it breaks into (s). */
const BIT_SEC = 0.24;
const CRUMB_SEC = 0.24;
/** No shot curves higher than this over the straight way (field units). */
const HIGHEST = 16;
/** Two at once on the same way fly this far apart. */
const APART = 5;
const FEET = 26;

/** What the picture of a unit knows about it, on the field. */
export interface Bodies {
  /** Where its shot leaves it, or its spell; null for whoever has no such place. */
  tip(u: Unit, spell?: boolean): Vec2 | null;
  /** The middle of its body, where shots go. */
  heart(u: Unit): Vec2;
}

interface Shot {
  id: LookId;
  seed: number;
  /** Whose it is and whom it is for, and the tick it was first seen in. */
  way: string;
  born: number;
  /** Where it left, where it goes, and how deep in the room both are. */
  from: Vec2;
  y0: number;
  aim: Vec2;
  y1: number;
  /** How far beside its mark it goes (two at once fly side by side). */
  off: Vec2;
  /** How high it curves. */
  high: number;
  /** How far it had to go when it was first seen, how far it goes in a tick, and how long
   *  all of it takes (s). */
  far: number;
  step: number;
  sec: number;
  /** How much of its way is behind it, 0..1. */
  k: number;
  /** Which of its painted directions it shows. */
  turn: number;
  /** The last tick it was seen in, and how far it had to go then. */
  tick: number;
  left: number;
  /** When it got there; null while it flies. */
  over: number | null;
  /** Is there still somebody to hit? */
  lands: boolean;
}

const shots = new Map<string, Shot>();
/** Shots of somebody who is not out of his crate yet. */
const kept = new Set<string>();
let lastTick = -1;
let lastWall = -Infinity;
let count = 0;

export function resetShots(): void {
  shots.clear();
  kept.clear();
  lastTick = -1;
}

const mix = (a: number, b: number, k: number): number => a + (b - a) * k;

/** Which of the pictures (assets/shots) this one is. */
export function lookOf(p: Projectile, by: Unit | undefined): LookId {
  const spell = SPELL_SHOT[p.ability];
  if (spell) return spell;
  if (p.glanced) return "arrow_glance";
  if (!by) return "spark";
  if (isVaultMage(by)) return "mage_wheel_big";
  const own = (p.rider && LOADED[by.defId]) || ((p.sharp ?? 0) > 0.45 && SHARP[by.defId]) || RAISED_SHOT[bodyOf(by)] || SHOT_OF[by.forged ? "sentry" : demonOf(by.defId)];
  if (typeof own !== "object") return own ?? "spark";
  // (A shot of light or dark keeps the colour of the moment it was fired in.)
  const light = p.ability === "mystic_shift" ? p.color === "#fcd34d" : by.mysticForm !== "dark";
  return light ? own.light : own.dark;
}

// --- its way ---------------------------------------------------------------------------

function along(s: Shot, k: number): Vec2 {
  return { x: mix(s.from.x, s.aim.x, k), y: mix(s.from.y, s.aim.y, k) - 4 * s.high * k * (1 - k) };
}
const heading = (s: Shot, k: number): number => Math.atan2(s.aim.y - s.from.y - 4 * s.high * (1 - 2 * k), s.aim.x - s.from.x);

/** Turns it to the painted direction nearest to `angle`, but not to and fro between two. */
function face(s: Shot, angle: number): void {
  const at = ((((angle / TAU) * WAYS) % WAYS) + WAYS) % WAYS;
  let off = Math.abs(at - s.turn);
  off = Math.min(off, WAYS - off);
  if (s.turn < 0 || off > 0.7) s.turn = Math.round(at) % WAYS;
}

function launch(p: Projectile, snap: BattleSnapshot, by: Unit | undefined, at: Unit | undefined, left: number, bodies: Bodies, late: boolean): Shot {
  const id = lookOf(p, by);
  const look: Look = LOOKS[id];
  const heart = by ? bodies.heart(by) : { x: p.pos.x, y: p.pos.y };
  // (What has glanced off somebody leaves him, and no bow.)
  let from = (by && !p.glanced && bodies.tip(by, p.ability in SPELL_SHOT)) || heart;
  const aim = at ? bodies.heart(at) : { ...p.target };
  const [dx, dy] = [aim.x - heart.x, aim.y - heart.y];
  const gap = Math.hypot(dx, dy) || 1;
  // Whoever stands closer than the point of the arrow is hit from where there is room.
  const ahead = ((from.x - heart.x) * dx + (from.y - heart.y) * dy) / gap;
  if (ahead > gap - 10) {
    const back = clamp01((gap - 10) / ahead);
    from = { x: mix(heart.x, from.x, back), y: mix(heart.y, from.y, back) };
  }
  // Two in one breath fly side by side, and three missiles each on a curve of its own.
  const way = `${p.sourceUid}>${p.targetUid}`;
  const others = [...shots.values()].filter((s) => s.way === way && s.over === null);
  const twins = others.filter((s) => s.born === snap.tick).length;
  const side = (twins % 2 ? APART : -APART) * Math.ceil(twins / 2);
  const off = { x: (-dy / gap) * side, y: (dx / gap) * side };
  from = { x: from.x + off.x, y: from.y + off.y };
  const bend = id === "arcane_missile" ? [3.4, -2.2, 1][others.length % 3] : 1;
  const step = p.speed / TICK_RATE;
  // First seen in mid-air (the game was out of sight for a while): it has come this far already.
  const gone = by && !late ? Math.hypot(p.pos.x - by.pos.x, p.pos.y - by.pos.y) : 0;
  const far = Math.max(1, left + (gone > 3 * step ? gone : 0));
  return {
    id, way, from, off, far, step, left,
    aim: { x: aim.x + off.x, y: aim.y + off.y },
    seed: ++count * 17.3,
    born: snap.tick,
    y0: by?.pos.y ?? p.pos.y,
    y1: at?.pos.y ?? p.target.y,
    high: Math.min(HIGHEST, look.arc * Math.max(0, Math.hypot(aim.x - from.x, aim.y - from.y) - (look.flat ?? 0))) * bend,
    sec: far / p.speed,
    k: 0,
    turn: -1,
    tick: snap.tick,
    over: null,
    lands: false,
  };
}

function follow(snap: BattleSnapshot, bodies: Bodies, frac: number, now: number): void {
  // A new fight, or back from another screen: what was in the air is not any more.
  if (snap.tick < lastTick || now - lastWall > 1) shots.clear();
  const since = Math.min(0.1, Math.max(0, now - lastWall));
  lastTick = snap.tick;
  lastWall = now;
  const fighting = snap.phase === "battle";
  const units = new Map(snap.units.map((u) => [u.uid, u]));
  const here = new Set<string>();
  for (const p of snap.projectiles) {
    here.add(p.id);
    const who = units.get(p.targetUid);
    const at = who && who.state !== "dead" ? who : undefined;
    const goal = at?.pos ?? p.target;
    const left = Math.hypot(goal.x - p.pos.x, goal.y - p.pos.y);
    let s = shots.get(p.id);
    if (!s) {
      if (!fighting) continue;
      // It is shot while its crate is still falling: it leaves as the crate opens, and makes up the time.
      if (inCrate(p.sourceUid, now)) {
        kept.add(p.id);
        continue;
      }
      s = launch(p, snap, units.get(p.glanced ?? p.sourceUid), at, left, bodies, kept.delete(p.id));
      shots.set(p.id, s);
    } else if (at && s.lands) {
      const to = bodies.heart(at);
      s.aim = { x: to.x + s.off.x, y: to.y + s.off.y };
      s.y1 = at.pos.y;
    }
    s.lands = !!at;
    s.tick = snap.tick;
    s.left = left;
    // The fight is over, and with it the clock: what is in the air flies on by itself.
    s.k = fighting ? Math.max(s.k, clamp01(1 - (left - frac * s.step) / s.far)) : Math.min(1, s.k + since / s.sec);
  }
  for (const [id, s] of shots) {
    if (s.over !== null) {
      if (now - s.over > Math.max(BIT_SEC, CRUMB_SEC) && !here.has(id)) shots.delete(id);
    } else if (!here.has(id)) {
      // It is there, unless the whole field has been swept.
      if (s.left > (snap.tick - s.tick + 1) * s.step * 1.2 + 1) shots.delete(id);
      else [s.over, s.k] = [now, 1];
    } else if (!fighting && s.k >= 1) [s.over, s.lands] = [now, false];
  }
}

// --- pictures ----------------------------------------------------------------------------

interface Sheet {
  c: Ctx;
  cols: number;
  made: Set<number>;
}
/** One canvas for each kind of shot, painted as far as it has been needed. */
const sheets = new Map<LookId, Sheet>();
function picture(id: LookId, turn: number, frame: number): { img: HTMLCanvasElement; x: number; y: number; side: number } | null {
  const look: Look = LOOKS[id];
  const side = look.half * 2 + 1;
  let sheet = sheets.get(id);
  if (!sheet) {
    const all = look.frames * (look.turns || look.tumble ? WAYS : 1);
    const cols = Math.ceil(Math.sqrt(all));
    const cv = document.createElement("canvas");
    cv.width = cols * side;
    cv.height = Math.ceil(all / cols) * side;
    const c = cv.getContext("2d");
    if (!c) return null;
    sheet = { c, cols, made: new Set() };
    sheets.set(id, sheet);
  }
  const n = (look.turns || look.tumble ? turn : 0) * look.frames + frame;
  const [x, y] = [(n % sheet.cols) * side, Math.floor(n / sheet.cols) * side];
  if (!sheet.made.has(n)) {
    const img = sheet.c.createImageData(side, side);
    new Uint32Array(img.data.buffer).set(paintShot(id, turn, frame).px);
    sheet.c.putImageData(img, x, y);
    sheet.made.add(n);
  }
  return { img: sheet.c.canvas, x, y, side };
}

/** What it has left behind it: every piece stays where it came off. */
function drawTrail(g: Ctx, s: Shot, look: Look, ratio: number, now: number): void {
  if (!look.trail) return;
  const every = 20 / look.trail / s.far;
  const past = s.over === null ? 0 : now - s.over;
  for (let i = Math.floor(s.k / every); i >= 0; i--) {
    const [r, q] = [hash(s.seed + i * 3.1), hash(s.seed + i * 7.7)];
    const k = Math.max(0, i - 0.8 * hash(s.seed + i * 1.7)) * every;
    const age = (s.k - k) * s.sec + past;
    if (age > BIT_SEC) break;
    // Most of it is gone at once, and a little hangs on.
    const t = age / (BIT_SEC * (0.25 + 0.75 * q * q));
    if (t > 1) continue;
    const at = along(s, k);
    const dir = heading(s, k);
    const side = (r - 0.5) * look.wide * (1.2 + t);
    const x = (at.x - s.from.x) * ratio - Math.sin(dir) * side;
    const y = (at.y - s.from.y) * ratio + Math.cos(dir) * side + look.drift * age * (0.6 + 1.2 * r);
    const big = look.wide >= 6 ? (t < 0.3 ? 3 : t < 0.65 ? 2 : 1) : look.wide >= 3.4 && t < 0.4 ? 2 : 1;
    g.fillStyle = look.bits[Math.min(look.bits.length - 1, Math.floor(t * look.bits.length))];
    g.fillRect(Math.round(x), Math.round(y), big, big);
  }
}

/** What is left of it where it struck. (The Fireball and the Frost Blast have their own
 *  explosions: engine/SpellFx.) */
function drawCrumbs(g: Ctx, s: Shot, look: Look, ratio: number, now: number): void {
  const t = now - (s.over ?? now);
  if (!s.lands || t > CRUMB_SEC || s.id === "fireball" || s.id === "frost_blast") return;
  const [x0, y0] = [(s.aim.x - s.from.x) * ratio, (s.aim.y - s.from.y) * ratio];
  const back = heading(s, 1) + Math.PI;
  const n = 4 + Math.round(look.wide);
  for (let i = 0; i < n; i++) {
    // Most of it comes back the way it flew.
    const a = back + (hash(s.seed + i * 5.3) - 0.5) * 3.6;
    const v = 34 + 62 * hash(s.seed + i * 9.1);
    g.fillStyle = look.bits[Math.min(look.bits.length - 1, Math.floor((t / CRUMB_SEC) * look.bits.length))];
    const big = i % 2 === 0 && t < CRUMB_SEC * 0.55 ? 2 : 1;
    g.fillRect(Math.round(x0 + Math.cos(a) * (3 + v * t)), Math.round(y0 + Math.sin(a) * (3 + v * t) + 130 * t * t), big, big);
  }
}

/** All that is in the air: draws the shadows now, and gives back the rest to be sorted in
 *  among the bodies. `px`: screen pixels to a sprite pixel; `ratio`: sprite pixels to one
 *  unit of the field. */
export function shotsInAir(ctx: Ctx, px: number, ratio: number, snap: BattleSnapshot, bodies: Bodies, frac: number, now: number): { y: number; draw: () => void }[] {
  follow(snap, bodies, frac, now);
  const calm = prefersReducedMotion();
  const out: { y: number; draw: () => void }[] = [];
  for (const s of shots.values()) {
    const look: Look = LOOKS[s.id];
    const at = along(s, s.k);
    const deep = mix(s.y0, s.y1, s.k);
    if (s.over === null) {
      inSpritePixels(ctx, px, at.x, deep + FEET, (g) => disc(g, 0, 0, Math.max(3, Math.min(8, look.wide + 1.5)), 1, "rgba(0,0,0,0.3)"));
    }
    // Past those who stand nearer it goes behind them; whoever it is for is hit in plain view.
    const y = s.k > 0.7 ? Math.max(deep, s.y1) + 0.02 : deep + (s.y1 < s.y0 - 8 ? -0.02 : 0.02);
    out.push({
      y,
      draw: () =>
        inSpritePixels(ctx, px, s.from.x, s.from.y, (g) => {
          if (!calm) drawTrail(g, s, look, ratio, now);
          if (s.over !== null) {
            if (!calm) drawCrumbs(g, s, look, ratio, now);
            return;
          }
          let angle = heading(s, s.k);
          if (look.tumble && !calm) {
            const rest = (1 - s.k) * Math.hypot(s.aim.x - s.from.x, s.aim.y - s.from.y) * ratio;
            angle -= (s.aim.x < s.from.x ? -1 : 1) * (rest / 100) * look.tumble * TAU;
          }
          face(s, angle);
          const pic = picture(s.id, s.turn, Math.floor((now * 1000) / look.ms + s.seed) % look.frames);
          if (pic) g.drawImage(pic.img, pic.x, pic.y, pic.side, pic.side, Math.round((at.x - s.from.x) * ratio) - look.half, Math.round((at.y - s.from.y) * ratio) - look.half, pic.side, pic.side);
        }),
    });
  }
  return out;
}

// --- lightning ------------------------------------------------------------------------------

const starts = new Map<string, Vec2>();
/** Where a bolt of lightning starts: at the staff of whoever sent it, as it was that moment. */
export function boltStart(v: BattleSnapshot["vfx"][number], by: Unit | undefined, bodies: Bodies): Vec2 {
  if (!v.fromUid) return v.pos;
  let at = starts.get(v.id);
  if (!at) {
    if (starts.size > 40) starts.clear();
    at = (by && bodies.tip(by, true)) ?? v.pos;
    starts.set(v.id, at);
  }
  return at;
}
