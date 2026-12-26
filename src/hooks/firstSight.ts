// ============================================================================
// A battle begins once there is something to see: its room, the pictures the
// monsters come in with, and at least one of everybody who can be in it. Nearly
// always they are here already and nothing is held up. On a poor connection the
// clock stands still for a moment, instead of the band fighting shadows in the
// dark; and never for longer than this, for nobody is locked out.
// ============================================================================

import { canBeSeen } from "@/assets/imageSprites";
import type { ArenaStage } from "@/engine/ArenaStage";
import { entrancesHere } from "@/engine/EntranceFx";

export const MOST_WAIT_MS = 8000;

/** What a battle still waits for. */
export interface Sights {
  stage: Pick<ArenaStage, "ready"> | null;
  band: readonly string[];
  /** The other side, as far as it is known, and whether it has its own ways in. */
  foes: readonly string[];
  entrances: boolean;
}
export const allInSight = ({ stage, band, foes, entrances }: Sights): boolean =>
  (!stage || stage.ready) && [...band, ...foes].map(canBeSeen).every(Boolean) && (!entrances || entrancesHere(foes));

/** Counts the wait: false from the moment the battle may run, and for good.
 *  `begin` is told of it, once. */
export class FirstSight {
  private waited = 0;
  private over = false;
  constructor(private ready: () => boolean, private begin = () => {}) {}
  holds(dt: number): boolean {
    if (this.over) return false;
    this.waited += dt;
    this.over = this.waited >= MOST_WAIT_MS || this.ready();
    if (this.over) this.begin();
    return !this.over;
  }
}
