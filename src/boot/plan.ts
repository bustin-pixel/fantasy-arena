// ============================================================================
// Who needs which pictures. The menus, the units, the solo arenas and the first
// dungeon are waited for at the gate, and one picture of everybody there is
// (stances.pack, build/packs.ts), so that nobody ever fights something that is
// not there. The other dungeons' own rooms
// and the rest of their monsters come afterwards, while the player is already
// inside (dungeonArt); the Burning Rift last of all.
// ============================================================================

import { dungeonRooms, type ArenaSize } from "@/assets/arenaArt";
import { CALLED_BODIES, OTHER_BODIES, RICH_SUITS } from "@/assets/bodies";
import { DUNGEONS, dungeonBestiaryIds } from "@/data/dungeons";
import { RAISED_BODIES } from "@/data/promotions";
import { RIFT } from "@/data/rift";
import { YARD } from "@/data/yard";
import { DECKABLE_UNIT_IDS, RIFT_IDS } from "@/data/units";
import type { ArtFile } from "./loadArt";

type Sizes = Record<string, number>;
/** Everybody's first dungeon: it is ready when the gate opens. */
const AT_THE_GATE = "depths";
/** art.json (build/artList.ts). */
export interface ArtList {
  /** Folder → file → bytes. */
  folders: Record<string, Sizes>;
  /** Unit → its pack, as the game asks for it (`?v=` and all) → bytes. */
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
  const ready = new Set<string>([...DECKABLE_UNIT_IDS, ...CALLED_BODIES, ...dungeonRooms(first.theme), ...dungeonBestiaryIds(first)]);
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
  const pack = (id: string): ArtFile[] => Object.entries(units[id] ?? {}).map(([name, bytes]) => ({ path: `sprites/pixel/${name}`, bytes }));

  const later = new Set<string>();
  const dungeons = Object.values(DUNGEONS).filter((d) => d !== first).map((d) => {
    const names = dungeonRooms(d.theme);
    // (Whoever may sit in a chest is anywhere, but the richer ones are not in the first
    // dungeon: that would be a longer wait for something nobody meets there.)
    const monsters = [...dungeonBestiaryIds(d).flatMap((id) => [id, ...(OTHER_BODIES[id] ?? [])]), ...RICH_SUITS].filter((id) => !ready.has(id));
    [...names, ...monsters].forEach((n) => later.add(n));
    return { id: d.id, files: [...names.flatMap((n) => rooms[n] ?? []), ...monsters.flatMap(pack)] };
  });
  // The yard first: that fight is before the rift, and what fights there is in the rift too.
  const seen = new Set<string>();
  for (const [place, who] of [[YARD, ["kings_hand", ...(OTHER_BODIES.kings_hand ?? [])]], [RIFT, [...RIFT_IDS]]] as const) {
    const names = dungeonRooms(place.theme);
    const monsters = who.filter((id) => !seen.has(id));
    for (const n of [...names, ...monsters]) [later, seen].forEach((s) => s.add(n));
    dungeons.push({ id: place.id, files: [...names.flatMap((n) => rooms[n] ?? []), ...monsters.flatMap(pack)] });
  }
  // (A promoted unit's look is fetched before it fights: assets/imageSprites fetchFirst.)
  for (const id of Object.keys(units)) if (!later.has(id) && !RAISED_BODIES.has(id)) hub.push(...pack(id));
  for (const [name, files] of Object.entries(rooms)) if (!later.has(name)) hub.push(...files);
  return { hub, dungeons };
}
