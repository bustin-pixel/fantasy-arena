// ============================================================================
// Where a run of Endless is fought: in the first room of the Depths, and in the rooms of the
// Burning Rift whenever its five waves lead through them (data/endless, endlessRiftFloor). The Fallen
// King needs his throne. The simulation has moved the band to its marks by
// then; here the room comes up out of the dark, and the clock waits until there is something to see.
// ============================================================================

import { dungeonRoom } from "@/assets/arenaArt";
import { bodiesOf } from "@/assets/bodies";
import { fetchFirst } from "@/assets/imageSprites";
import { pickDungeonTrack, riftMusic, setMusicTrack } from "@/audio/music";
import { ENDLESS_ROTATION_BASE, dungeonForCycle, endlessCycle, endlessFodder, endlessRiftFloor, endlessWaveKind, themedRareFor } from "@/data/endless";
import { RIFT } from "@/data/rift";
import { entrancesHere } from "@/engine/EntranceFx";

export function endlessRoom(wave: number): string | null {
  const floor = endlessRiftFloor(wave);
  return floor ? dungeonRoom("rift", floor, floor === RIFT.floors, 0) : dungeonRoom("dungeon", 1, false, 0);
}

/** Who is in a wave of the rift, with all they turn into; nobody is named for the others. */
export function endlessCast(wave: number): string[] {
  if (!endlessRiftFloor(wave)) return [];
  const dungeon = dungeonForCycle(ENDLESS_ROTATION_BASE, endlessCycle(wave));
  const kind = endlessWaveKind(wave);
  return kind === "fodder" ? Object.keys(endlessFodder(dungeon, wave)) : [kind === "boss" ? dungeon.tiers[0].boss : themedRareFor(dungeon, endlessCycle(wave))!];
}

/** So many waves before they come the demons' pictures are sent for. */
const AHEAD = 4;

export class EndlessRooms {
  private seen = 1;
  private sent = false;
  constructor(private preload: (room: string) => void, private show: (room: string, cast: readonly string[]) => void) {}

  /** Every frame, before the clock moves. `resting`: between `wave` and the next. */
  look(wave: number, resting: boolean): void {
    if (resting) {
      const next = endlessRoom(wave + 1);
      if (next && next !== endlessRoom(wave)) this.preload(next);
    }
    if (!this.sent && endlessRiftFloor(wave + AHEAD)) {
      this.sent = true;
      entrancesHere(["demon_king", "demon_prince", "kings_hand"]);
      const all = [1, 2, 3, 4, 5].flatMap((n) => endlessCast(wave + AHEAD + n - 1));
      fetchFirst([...new Set(all.flatMap((id) => [id, ...bodiesOf(id, false)]))]);
    }
    if (wave === this.seen) return;
    const [was, now] = [endlessRiftFloor(this.seen), endlessRiftFloor(wave)];
    this.seen = wave;
    if (was === now) return;
    if (!was || !now) riftMusic(now > 0);
    if (!was || !now || now === RIFT.floors) setMusicTrack(now ? pickDungeonTrack("rift", now) : pickDungeonTrack("depths", 1));
    this.show(endlessRoom(wave)!, endlessCast(wave));
  }

  /** The run is over, or given up. */
  leave(): void {
    if (endlessRiftFloor(this.seen)) riftMusic(false);
  }
}
