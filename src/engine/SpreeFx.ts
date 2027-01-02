// ============================================================================
// SpreeFx — a Killing Spree as it is seen (the Outlaw's and the Silencer's).
// Presentation only: it reads snapshots and nothing feeds the sim, which puts
// him next to the next one every half second and strikes (CombatSystem).
//
// He goes in a puff of smoke and comes out of another beside whoever is next,
// already striking. The smoke he leaves by begins a little before he does, so
// that he is gone in the thick of it; the one he comes out of is behind him.
// ============================================================================

import { bigness } from "@/assets/bodies";
import { dir8Index } from "@/assets/imageSprites";
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { CLOUD, cloudArea, drawCloud, PUFF_SEC, SWAP_SEC } from "@/engine/SheepFx";
import { pixelPass } from "@/engine/PixelPass";
import { secToTicks } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;

/** From one of them to the next, in ticks (as CombatSystem counts them). */
export const HOP_TICKS = secToTicks(0.5) + 1;
/** So long before he goes the smoke begins, in ticks: a little more than it takes to be thick. */
const AHEAD = 4;
/** No smoke for one who stays where he is: there is nobody else left. */
const FAR = 46;
/** He stands short of whoever he strikes (about two bodies). */
const SHORT = 40;
/** Enough to hide him, and no more of the fight than that. */
const sizeOf = (u: Unit): number => CLOUD * 0.9 * bigness(u);
/** (Whoever is drawn larger stands on the same spot: his middle is higher up.) */
const middle = (u: Unit): Vec2 => ({ x: u.pos.x, y: u.pos.y - 24 * (bigness(u) - 1) });

interface Seen {
  pos: Vec2;
  mid: Vec2;
  hops: number;
  /** The smoke he goes in is there already. */
  going: boolean;
  faces: number | null;
}
const seen = new Map<string, Seen>();
/** `feet`: whose it is stands there. */
let clouds: { at: Vec2; feet: number; size: number; born: number; before: boolean }[] = [];
let lastTick = -1;

export function resetSpree(): void {
  seen.clear();
  clouds = [];
  lastTick = -1;
}

const far = (a: Vec2, b: Vec2): number => Math.hypot(a.x - b.x, a.y - b.y);
/** Ticks until he is beside the next one. */
const left = (u: Unit, frac: number): number => u.spreeJumpTimer + 1 - frac;

/** Once a frame, before anybody is drawn. `frac`: the part of the next tick that is over. */
export function observeSpree(snap: BattleSnapshot, now: number, frac: number): void {
  if (snap.tick < lastTick) resetSpree();
  lastTick = snap.tick;
  clouds = clouds.filter((c) => now - c.born < PUFF_SEC);
  for (const u of snap.units) {
    // (Whoever can have one at all.)
    if (!u.ultChargeMax) continue;
    const s = seen.get(u.uid) ?? { pos: { ...u.pos }, mid: middle(u), hops: u.spreeIndex, going: false, faces: null };
    seen.set(u.uid, s);
    if (u.spreeTicks <= 0 || u.state === "dead") {
      Object.assign(s, { pos: { ...u.pos }, mid: middle(u), hops: u.spreeIndex, going: false, faces: null });
      continue;
    }
    const foes = snap.units.filter((e) => e.team !== u.team);
    const puff = (before: boolean, age: number, pos = u.pos, at = middle(u)) => clouds.push({ at, feet: pos.y, size: sizeOf(u) * (before ? 1 : 0.72), born: now - age, before });
    if (u.spreeIndex !== s.hops) {
      if (far(s.pos, u.pos) > FAR) {
        // (The first time nobody knew he would.)
        if (!s.going) puff(true, SWAP_SEC, s.pos, s.mid);
        puff(false, SWAP_SEC);
      }
      // Whoever it was for, dead or alive: nobody is nearer.
      const struck = foes.reduce<Unit | null>((n, e) => (!n || far(e.pos, u.pos) < far(n.pos, u.pos) ? e : n), null);
      Object.assign(s, { hops: u.spreeIndex, going: false, faces: struck && dir8Index(struck.pos.x - u.pos.x, struck.pos.y - u.pos.y) });
    } else if (!s.going && left(u, frac) <= AHEAD && u.spreeTicks > u.spreeJumpTimer) {
      const up = foes.filter((e) => e.state !== "dead").sort((a, b) => (a.uid < b.uid ? -1 : 1));
      const next = up[u.spreeIndex % Math.max(1, up.length)];
      if (next && far(next.pos, u.pos) > FAR + SHORT) {
        puff(true, 0);
        s.going = true;
      }
    }
    s.pos = { ...u.pos };
    s.mid = middle(u);
  }
}

/** The way he looks in it, or null: at whoever he has just struck. */
export const spreeFaces = (u: Unit): number | null => (u.spreeTicks > 0 ? seen.get(u.uid)?.faces ?? null : null);
/** Ticks to the next blow: it lands as he gets there. */
export const spreeLeft = (u: Unit, frac: number): number => Math.max(0, left(u, frac));

/** The smoke, to be sorted in with everybody else. */
export const spreeSmoke = (ctx: Ctx, k: number, now: number): { y: number; draw: () => void }[] =>
  clouds.map((c) => ({ y: c.feet + (c.before ? 0.06 : -0.06), draw: () => pixelPass(ctx, k, cloudArea(c.at, c.size), (g) => drawCloud(g, c.at, c.size, now - c.born)) }));
