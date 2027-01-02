// ============================================================================
// Shouldered — who starts to fire keeps the gun at the shoulder for as long as
// it goes on. Asked for on 2027-01-02 for the Engineer, whose gun went down
// after every shot and came up again for the next.
//
// It comes up a moment before there is anybody to shoot at, stays there between
// the shots, on the move and from one foe to the next, and goes down when there
// has been nobody left for a while. Presentation only: when he fires, and at
// whom, the fight decides as it always did.
// ============================================================================
import type { BattleSnapshot, Unit } from "@/types";
import { bodyOf } from "@/assets/bodies";
import { bodyDist } from "@/engine/Reach";
import { isIncapacitated, isStealthed } from "@/engine/StatusEffectSystem";

/** Whose pictures have such a gun (the clips raise, aim, fire, and the same walking). */
const GUNMEN: ReadonlySet<string> = new Set(["engineer"]);
/** So much farther than it carries, in px, somebody is worth raising it for. */
const SOON = 60;
/** So long it stays up with nobody there, in seconds. */
const KEEPS = 1.2;
/** Up, and down again. */
const RAISE_SEC = 0.28;
const LOWER_SEC = 0.4;
/** The picture of `fire` in which it goes off. */
const GOES_OFF = 3;
const PICTURES = 8;

interface Gun {
  /** 0 at the carry, 1 at the shoulder. */
  up: number;
  /** Until when there is a reason for it. */
  till: number;
  at: number;
}
const guns = new Map<string, Gun>();

export const resetGuns = (): void => guns.clear();

/** Once a frame, before anybody is drawn. */
export function observeGuns(snap: BattleSnapshot, now: number): void {
  for (const u of snap.units) {
    if (!GUNMEN.has(bodyOf(u))) continue;
    let g = guns.get(u.uid);
    // (Another fight, or the same one from the start.)
    if (!g || now < g.at) guns.set(u.uid, (g = { up: 0, till: 0, at: now }));
    const dt = Math.min(0.1, now - g.at);
    g.at = now;
    if (u.state === "dead" || isIncapacitated(u)) g.till = 0;
    else if (u.animState === "attacking" || (snap.phase === "battle" && snap.units.some((e) => e.team !== u.team && e.state !== "dead" && !isStealthed(e) && bodyDist(u, e) <= u.range + u.radius + SOON))) g.till = now + KEEPS;
    g.up = now < g.till ? Math.min(1, g.up + dt / RAISE_SEC) : Math.max(0, g.up - dt / LOWER_SEC);
    // (A shot does not wait for it.)
    if (u.animState === "attacking" && g.till > now) g.up = 1;
  }
}

/** His picture with the gun up, or on its way there; null with it at the carry. `phase`: of the shot while he
 *  `fires` (0 as it goes off), otherwise of the walk or the breath. */
export function gunClip(u: Unit, phase: number, fires: boolean, walks: boolean): { clip: string; frame: number } | null {
  const up = guns.get(u.uid)?.up ?? 0;
  if (up <= 0 || u.state === "dead") return null;
  const at = Math.min(PICTURES - 1, Math.floor(phase * PICTURES));
  if (up < 1) return walks ? { clip: "walk_raise", frame: at } : { clip: "raise", frame: Math.round(up * (PICTURES - 1)) };
  if (fires) return { clip: walks ? "walk_fire" : "fire", frame: (at + GOES_OFF) % PICTURES };
  return { clip: walks ? "walk_aim" : "aim", frame: at };
}
