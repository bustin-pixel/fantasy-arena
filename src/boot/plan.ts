// ============================================================================
// Who needs which pictures. The menus, the units, the solo arenas and the first
// dungeon are waited for at the gate, and one picture of every monster, so that
// nobody ever fights something that is not there. The other dungeons' own rooms
// and the rest of their monsters come afterwards, while the player is already
// inside (dungeonArt).
// ============================================================================

import { dungeonRooms, type ArenaSize } from "@/assets/arenaArt";
import { DUNGEONS, dungeonBestiaryIds } from "@/data/dungeons";
import { DECKABLE_UNIT_IDS } from "@/data/units";
import type { ArtFile } from "./loadArt";

type Sizes = Record<string, number>;
/** The picture of a unit standing and facing us (assets/imageSprites `askStance`). */
export const STANCE = /_s_idle\.png(\?|$)/;
/** Everybody's first dungeon: it is ready when the gate opens. */
const AT_THE_GATE = "depths";
/** art.json (build/artList.ts). */
export interface ArtList {
  /** Folder → file → bytes. */
  folders: Record<string, Sizes>;
  /** Unit → its sheets, as the game asks for them (`?v=` and all) → bytes. */
  units: Record<string, Sizes>;
}
export interface ArtPlan {
  hub: ArtFile[];
  /** All but the first one. May name a file twice, where two share a monster. */
  dungeons: { id: string; files: ArtFile[] }[];
}

/** For a window whose battles are fought in `shape` arenas; the built-out rooms
 *  only where there is space for them. */
export function planArt({ folders, units }: ArtList, shape: ArenaSize, phone: boolean): ArtPlan {
  const first = DUNGEONS[AT_THE_GATE];
  const ready = new Set<string>([...DECKABLE_UNIT_IDS, ...dungeonRooms(first.theme), ...dungeonBestiaryIds(first)]);
  const hub: ArtFile[] = [];
  const rooms: Record<string, ArtFile[]> = {};
  for (const [dir, files] of Object.entries(folders)) {
    for (const [name, bytes] of Object.entries(files)) {
      const file = { path: dir + name, bytes };
      const arena = dir === "arenas/" ? /^(.+)_(tall|w1|w2|w3)\./.exec(name) : null;
      if (arena) {
        if (arena[2] === shape) (rooms[arena[1]] ??= []).push(file);
      } else if (!phone || !/(^|_)wide[_.]/.test(name)) hub.push(file);
    }
  }
  const sheets = (id: string): ArtFile[] => Object.entries(units[id] ?? {}).map(([name, bytes]) => ({ path: `sprites/pixel/${name}`, bytes }));

  const later = new Set<string>();
  const dungeons = Object.values(DUNGEONS).filter((d) => d !== first).map((d) => {
    const names = dungeonRooms(d.theme);
    const monsters = dungeonBestiaryIds(d).filter((id) => !ready.has(id));
    [...names, ...monsters].forEach((n) => later.add(n));
    return { id: d.id, files: [...names.flatMap((n) => rooms[n] ?? []), ...monsters.flatMap(sheets).filter((f) => !STANCE.test(f.path))] };
  });
  for (const id of Object.keys(units)) hub.push(...(later.has(id) ? sheets(id).filter((f) => STANCE.test(f.path)) : sheets(id)));
  for (const [name, files] of Object.entries(rooms)) if (!later.has(name)) hub.push(...files);
  return { hub, dungeons };
}
