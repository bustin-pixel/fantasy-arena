// ============================================================================
// The Archer's falcon (kits/archer, from Legendary on). It is no unit: nobody can hit it.
// While he fights it circles high over the field, its shadow on the floor; when the
// simulation sends it at a foe (`raised.dive`) it folds its wings, comes down on that one's
// head as the blow lands, and climbs back. It comes over the top of the screen, and
// leaves that way when he falls or the fight is over.
//
// Presentation only: it goes by the simulation's clock, so it is never late.
// ============================================================================
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { dir8Index, getMoveFrame, type PixelFrame } from "@/assets/imageSprites";
import { DIVE_SEC, MISSED_SEC } from "@/engine/kits/archer";
import { clamp01, hash } from "@/engine/EntrancePixels";
import { inSpritePixels } from "@/engine/PixelPass";
import { disc, pixelLine } from "@/engine/pixels";
import { FIELD_WIDTH, SEC_PER_TICK, TICK_RATE, secToTicks } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
/** Whose strips it is on. */
export const FALCON = "falcon";
/** The middle of its body over the ground point of its pictures, in sprite pixels. */
const MIDDLE = 33;
const FEET = 26;

/** Once round takes so long, this far out from the middle of the field and this high up. */
const ROUND_SEC = 9;
const RING = { x: FIELD_WIDTH / 2, y: 330, rx: 140, ry: 92, up: 96 };
/** From here up it is over the top of every screen. */
const AWAY = 700;
const COMES_SEC = 1.7;
const GOES_SEC = 1.6;
/** Its three pictures of the blow; then it is back up in so long. */
const STRIKE_SEC = 0.15;
const CLIMB_SEC = 1.4;
/** It beats its wings for a while, and glides for a while. */
const BEATS_SEC = 1.25;
const GLIDES_SEC = 2.6;
const FEATHERS_SEC = 0.8;

/** A point on the floor, and how high over it. */
interface Spot extends Vec2 {
  up: number;
}
interface Bird {
  came: number;
  at: Spot;
  /** Where it heads on the screen, and the eighth of a turn it shows. */
  heads: Vec2;
  look: number;
  clip: "idle" | "walk" | "attack";
  i: number;
  dive: { t: number; from: Spot; foe: string; aim: Spot } | null;
  /** It has struck, or found nobody there any more. */
  over: { t: number; at: Spot; hit: boolean } | null;
  leaves: { wall: number; from: Spot } | null;
}

const birds = new Map<string, Bird>();
let lastTick = -1;
let lastWall = -Infinity;

const mix = (a: Spot, b: Spot, k: number): Spot => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, up: a.up + (b.up - a.up) * k });
const easeOut = (k: number): number => 1 - (1 - k) ** 3;
const smooth = (k: number): number => k * k * (3 - 2 * k);

function ring(t: number, foe: boolean): Spot {
  const a = (t / ROUND_SEC) * TAU * (foe ? -1 : 1) + (foe ? 0 : Math.PI);
  return { x: RING.x + Math.cos(a) * RING.rx, y: RING.y + Math.sin(a) * RING.ry, up: RING.up + 5 * Math.sin(t * 0.8) };
}

const flying = (u: Unit): boolean => u.state !== "dead" && u.raised?.to === "legendary" && u.raised.waits.legendary !== undefined;

/** Once a frame, before anything is drawn. `top`: how high the head of a unit is over the middle of its body. */
export function observeFalcons(snap: BattleSnapshot, tickFrac: number, now: number, top: (u: Unit) => number): void {
  if (snap.tick < lastTick || now - lastWall > 1) birds.clear();
  [lastTick, lastWall] = [snap.tick, now];
  const t = (snap.tick + tickFrac) * SEC_PER_TICK;
  for (const u of snap.units) {
    if (u.defId !== "archer") continue;
    const here = flying(u) && snap.phase === "battle";
    let b = birds.get(u.uid);
    if (!b) {
      if (!here) continue;
      const at = ring(t, u.team === "enemy");
      // (Seen for the first time in the middle of a fight: it has been there all along.)
      b = { came: snap.tick > 2 * TICK_RATE ? -Infinity : t, at: { ...at, up: AWAY }, heads: { x: 1, y: 0 }, look: 2, clip: "idle", i: 0, dive: null, over: null, leaves: null };
      birds.set(u.uid, b);
    }
    if (!here) b.leaves ??= { wall: now, from: b.at };
    const was = b.at;
    fly(b, u, t, now, snap, top);
    turn(b, { x: b.at.x - was.x, y: b.at.y - b.at.up - (was.y - was.up) });
  }
  for (const [uid, b] of birds) if ((b.leaves && now - b.leaves.wall > GOES_SEC) || !snap.units.some((u) => u.uid === uid)) birds.delete(uid);
}

function fly(b: Bird, u: Unit, t: number, now: number, snap: BattleSnapshot, top: (u: Unit) => number): void {
  const beats = (s: number): void => void ([b.clip, b.i] = ["walk", Math.floor(s * 13) % 8]);
  if (b.leaves) {
    const s = now - b.leaves.wall;
    b.at = { ...b.leaves.from, up: b.leaves.from.up + (AWAY - b.leaves.from.up) * smooth(clamp01(s / GOES_SEC)) };
    b.dive = null;
    return beats(s);
  }
  const order = u.raised!.dive;
  if (order && b.dive?.foe !== order.uid) {
    b.over = null;
    b.dive = { t: t - Math.max(0, DIVE_SEC - order.left * SEC_PER_TICK), from: b.at, foe: order.uid, aim: b.at };
  }
  if (b.dive) {
    const foe = snap.units.find((x) => x.uid === b.dive!.foe);
    if (foe) b.dive.aim = { x: foe.pos.x, y: foe.pos.y + 1, up: top(foe) };
    if (order) {
      const q = clamp01((t - b.dive.t) / DIVE_SEC);
      b.at = mix(b.dive.from, b.dive.aim, q ** 1.9);
      [b.clip, b.i] = ["attack", q < 0.22 ? 0 : q < 0.6 ? 1 : 2];
      return;
    }
    // It is there when the blow lands, however far it came and however few pictures there were on the way.
    // (If its prey fell first there is no blow, and it is soon to try again.)
    const hit = (u.raised!.waits.legendary ?? 0) > secToTicks(MISSED_SEC);
    b.over = { t, at: { ...(hit ? b.dive.aim : b.at) }, hit };
    b.at = { ...b.over.at };
    b.dive = null;
  }
  const at = ring(t, u.team === "enemy");
  if (b.over) {
    const s = t - b.over.t;
    const struck = b.over.hit ? 3 * STRIKE_SEC : 0;
    if (s < struck) {
      b.at = { ...b.over.at, up: b.over.at.up + 5 * (s / struck) };
      [b.clip, b.i] = ["attack", 3 + Math.floor(s / STRIKE_SEC)];
      return;
    }
    const k = clamp01((s - struck) / CLIMB_SEC);
    b.at = mix({ ...b.over.at, up: b.over.at.up + (b.over.hit ? 5 : 0) }, at, smooth(k));
    if (s > Math.max(struck + CLIMB_SEC, FEATHERS_SEC)) b.over = null;
    if (k < 1) return beats(s);
  } else {
    const k = clamp01((t - b.came) / COMES_SEC);
    b.at = { ...at, up: at.up + (AWAY - at.up) * (1 - easeOut(k)) };
  }
  const s = t % (BEATS_SEC + GLIDES_SEC);
  if (s < BEATS_SEC) return beats(s);
  [b.clip, b.i] = ["idle", Math.floor((s - BEATS_SEC) * 6) % 6];
}

/** Which way it looks: where it is going on the screen, and not to and fro between two. */
function turn(b: Bird, d: Vec2): void {
  // (When it strikes it looks the way it came.)
  if (Math.hypot(d.x, d.y) < 0.05 || (b.clip === "attack" && b.i >= 3)) return;
  const n = Math.hypot(d.x, d.y);
  const k = b.clip === "attack" ? 1 : 0.18;
  b.heads = { x: b.heads.x + (d.x / n - b.heads.x) * k, y: b.heads.y + (d.y / n - b.heads.y) * k };
  const next = dir8Index(b.heads.x, b.heads.y);
  if (next === b.look) return;
  const a = Math.atan2(-b.heads.y, b.heads.x) + Math.PI / 2;
  let off = Math.abs((((a / TAU) * 8 - b.look + 12) % 8) - 4);
  off = Math.min(off, 8 - off);
  if (off > 0.62) b.look = next;
}

/** On the floor, under everybody. */
export function drawFalconShadows(ctx: Ctx, k: number): void {
  for (const b of birds.values()) {
    const near = clamp01(1 - (b.at.up - 30) / 200);
    if (near <= 0) continue;
    inSpritePixels(ctx, k, b.at.x, b.at.y + FEET, (g) => {
      // (The higher it is, the smaller and paler.)
      disc(g, 0, 0, Math.round(6 + 5 * near), Math.round(2 + 2 * near), `rgba(6,5,12,${0.16 + 0.18 * near})`);
    });
  }
}

/** Over everybody's heads. */
export function drawFalcons(ctx: Ctx, k: number, tick: number, tickFrac: number): void {
  const t = (tick + tickFrac) * SEC_PER_TICK;
  for (const b of birds.values()) {
    const f = getMoveFrame(FALCON, b.look, b.clip, b.i);
    if (f && b.at.y - b.at.up > -80) inSpritePixels(ctx, k, b.at.x, b.at.y - b.at.up, (g) => put(g, f));
    if (b.over?.hit) struck(ctx, k, b.over.at, t - b.over.t);
  }
}
const put = (g: Ctx, f: PixelFrame): void => g.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, MIDDLE - f.ay, f.cell, f.cell);

/** Three claws across whoever it was, and a few feathers that come down slowly. */
function struck(ctx: Ctx, k: number, at: Spot, s: number): void {
  if (s > FEATHERS_SEC) return;
  inSpritePixels(ctx, k, at.x, at.y - at.up, (g) => {
    if (s < 0.24) {
      const long = Math.round(14 * easeOut(clamp01(s / 0.09)));
      const from = s < 0.13 ? 0 : Math.round(14 * clamp01((s - 0.13) / 0.11));
      for (const i of [-1, 0, 1]) {
        const [x, y] = [i * 6 + 5, -3 - Math.abs(i) * 2];
        const line = (thick: number, ink: string): void => {
          g.fillStyle = ink;
          pixelLine(g, [[x - from * 0.55, y + from], [x - long * 0.55, y + long]], thick);
        };
        line(3, "#5a1210");
        line(1, "#fff3d6");
      }
    }
    for (let i = 0; i < 6; i++) {
      const [a, far] = [hash(at.x + i * 7.3) * TAU, 9 + 12 * hash(at.y + i * 3.1)];
      const out = easeOut(clamp01(s / 0.3)) * far;
      const x = Math.round(Math.cos(a) * out + 3 * Math.sin(s * 9 + i));
      const y = Math.round(Math.sin(a) * out * 0.7 - 4 + 26 * s * s);
      if (s > FEATHERS_SEC - 0.05 * i) continue;
      g.fillStyle = i % 3 ? "#6d7a8c" : "#d9cfb8";
      g.fillRect(x - 1, y, 3, 1);
      g.fillStyle = "#2b3140";
      g.fillRect(x + (Math.sin(s * 9 + i) > 0 ? 2 : -2), y + 1, 1, 1);
    }
  });
}

/** Whom the Archers are keeping their eye on, and how sharp the next arrow is (Steady Aim), 0..1. */
export function aimedAt(units: readonly Unit[], most: number): Map<string, number> {
  const out = new Map<string, number>();
  for (const u of units) {
    const aim = u.state === "dead" ? undefined : u.raised?.aim;
    if (aim && aim.n > 0) out.set(aim.uid, Math.max(out.get(aim.uid) ?? 0, aim.n / most));
  }
  return out;
}
