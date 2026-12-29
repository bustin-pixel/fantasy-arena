// ============================================================================
// Which of its two attacks the Mystic Archer shows. Its third mark on an enemy
// sets that enemy off, and that shot has a bow raised overhead of its own (asked
// for on 2026-12-28). The marks sit on the enemy, not on the Archer: shot by shot
// it is every third one for as long as it stays on one target, and when that one
// falls the count starts over with the next.
//
// Presentation only. The arm goes up before the shot is made, so this looks ahead:
// what the arrows still in the air will do, and then what the next one will. Once
// the arm is on its way up it stays with what it began (no jump from one picture
// to the other), so when a target falls at that very moment it can be wrong.
// ============================================================================
import type { BattleSnapshot, Unit } from "@/types";
import { CHAIN_RADIUS, MARKS } from "@/engine/kits/mysticArcher";
import { dist } from "@/utils/math";

/** 0 its ordinary attack, 1 the second: of the shot it has just made, and of the next. */
export interface Turn {
  landed: number;
  next: number;
}
interface Seen extends Turn {
  shots: number;
  /** Its arm is going up for the next one. */
  raised: boolean;
}
const seen = new Map<string, Seen>();

/** Will its next shot set somebody off? */
export function nextBursts(u: Unit, snap: Pick<BattleSnapshot, "units" | "projectiles">): boolean {
  let form = u.mysticForm;
  const marks = new Map<Unit, { light: number; dark: number }>();
  const on = (e: Unit) => {
    let m = marks.get(e);
    if (!m) marks.set(e, (m = { light: e.lightStacks, dark: e.darkStacks }));
    return m;
  };
  /** One arrow comes down (kits/mysticArcher: onProjectileHit). */
  const hit = (uid: string | null): boolean => {
    const at = snap.units.find((e) => e.uid === uid);
    if (!at || at.state === "dead") return false;
    if (form === "light") {
      if (++on(at).light < MARKS) return false;
      on(at).light = 0;
      form = "dark";
      return true;
    }
    let burst = false;
    for (const e of snap.units) {
      if (e.team === u.team || e.state === "dead" || dist(at.pos, e.pos) > CHAIN_RADIUS) continue;
      if (++on(e).dark < MARKS) continue;
      on(e).dark = 0;
      burst = true;
    }
    if (burst) form = "light";
    return burst;
  };
  for (const p of snap.projectiles) if (p.sourceUid === u.uid && p.ability === "mystic_shift") hit(p.targetUid);
  return hit(u.targetUid);
}

/** Every frame, before anybody is drawn. */
export function observeMystic(snap: BattleSnapshot): void {
  const here = new Set<string>();
  for (const u of snap.units) {
    if (u.defId !== "mystic_archer") continue;
    here.add(u.uid);
    let s = seen.get(u.uid);
    if (!s || u.attackCount < s.shots) seen.set(u.uid, (s = { shots: u.attackCount, landed: 0, next: 0, raised: false }));
    if (u.attackCount > s.shots) [s.shots, s.landed, s.raised] = [u.attackCount, s.next, false];
    if (!s.raised) s.next = nextBursts(u, snap) ? 1 : 0;
  }
  for (const uid of seen.keys()) if (!here.has(uid)) seen.delete(uid);
}

/** Null for everybody else: they take their attacks in turn. `raised`: its arm is going up now. */
export function mysticTurn(u: Unit, raised?: boolean): Turn | null {
  const s = seen.get(u.uid);
  if (!s || u.defId !== "mystic_archer") return null;
  if (raised !== undefined) s.raised = raised;
  return s;
}
