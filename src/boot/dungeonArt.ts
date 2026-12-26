// ============================================================================
// The dungeons' pictures, fetched quietly while the game is being played: a few
// at a time, and the dungeon the player is looking at before the others. One
// entered before its turn still works: the battle asks for what it lacks.
// ============================================================================

import { fetchAll, type ArtFile, type Fetch } from "./loadArt";
import type { ArtPlan } from "./plan";

/** Few enough to leave the line to whatever the player is doing. */
const LANES = 10;

let waiting: ArtPlan["dungeons"] = [];

/** True once every one of them is here. */
export function loadDungeons(dungeons: ArtPlan["dungeons"], get?: Fetch): Promise<boolean> {
  waiting = dungeons.map(({ id, files }) => ({ id, files: [...files] }));
  const taken = new Set<string>();
  const take = (): ArtFile | undefined => {
    while (waiting.length) {
      const file = waiting[0].files.shift();
      if (!file) waiting.shift();
      else if (!taken.has(file.path)) {
        taken.add(file.path);
        return file;
      }
    }
    return undefined;
  };
  return fetchAll(take, { lanes: LANES, priority: "low", get });
}

/** The player has opened this one on the map: the rest can wait. */
export function dungeonFirst(id: string): void {
  const at = waiting.findIndex((d) => d.id === id);
  if (at > 0) waiting.unshift(...waiting.splice(at, 1));
}
