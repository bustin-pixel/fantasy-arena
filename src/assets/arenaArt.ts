/**
 * Pixel arenas — which picture a battle is fought in, and loading it.
 *
 * Every arena is one indexed PNG per window shape, with a small JSON beside it
 * (both made by tools/blender-sprites/arenas: bake.sh, then pack.cjs). The room
 * is at the top of the picture; under it lie the pieces that can be laid over
 * it: its flames in three more phases, its ways opening in seven steps, and
 * what stands in FRONT of somebody walking through a way. engine/ArenaStage
 * puts them together.
 *
 * One that will not load is asked for again after a while; until then the battle
 * goes on over a plain dark floor (engine/Renderer).
 */
import type { ArenaThemeId } from "@/assets/arenaThemes";
import { AGAIN_MS, insist, loadImage } from "@/assets/loadImage";
import { OMEN_META } from "@/data/encounters";

/** `tall` is a phone held upright; `w1`..`w3` are wider windows, each made for a
 *  different number of picture pixels to a step on the field. */
export type ArenaSize = "tall" | "w1" | "w2" | "w3";
/** A way out of (or into) a room: the far gate and the two at the sides. */
export type GateDir = "n" | "w" | "e";

/** A piece: where it lies in the room, its size, where it is in the PNG. */
export type ArenaTile = [x: number, y: number, w: number, h: number, sx: number, sy: number];

/** A tree by a way that is trees (engine/Thicket): a piece of its own. */
export interface ArenaTree {
  at: GateDir;
  /** Its trunk's column, and the row it stands on. */
  x: number;
  row: number;
  /** Standing still, then in three shaken poses: the whole tree, black line and all. */
  body: (ArenaTile | null)[];
  /** Brambles along a way are cut into strips, each with its own row, so that they are in
   *  front of a walker only where they are nearer. The strip all of them move with. */
  as?: number;
}

export interface ArenaMeta {
  w: number;
  h: number;
  /** Row of the far wall's foot, and the middle row of the side ways. */
  foot: number;
  mid: number;
  /** Far way's middle, and the side ways' distance, from the room's middle. */
  nx: number;
  cw: number;
  /** How far behind (−: in front of) the wall's foot the far way starts. */
  y0: number;
  /** Rows climbed per step going into the far way (its floor may slope). */
  rise: number;
  /** What is through the far way, when it is not a dark passage. */
  sky?: "trees" | "open";
  /** Per fire, its three other phases. */
  flames: (ArenaTile | null)[][];
  /** Absent in the arenas that have no ways (solo battles). */
  gates?: Partial<Record<GateDir, (ArenaTile | null)[]>>;
  /** What stands in front of whoever is in a way; at the sides, the nearer leaf. */
  covers?: Partial<Record<GateDir, (ArenaTile | null)[]>>;
  /** The farther leaf of a side way: in front of whoever stands behind it. */
  backs?: Partial<Record<GateDir, (ArenaTile | null)[]>>;
  /** The rows the side ways' leaves stand on, the farther and the nearer. */
  leaf?: [number, number];
  /** Ways that never open, because they are trees: one pushes through. */
  trees?: ArenaTree[];
  /** The room without those trees, where they stand; they go on top in the order they are listed. */
  clear?: Partial<Record<GateDir, ArenaTile>>;
}

export interface ArenaPicture {
  meta: ArenaMeta;
  img: HTMLImageElement;
}

/** The dungeon arenas' picture names, by backdrop theme. */
const DUNGEON_ROOMS: Partial<Record<ArenaThemeId, string>> = {
  dungeon: "depths",
  bonefields: "bonefields",
  huntingGrounds: "wilds",
  overgrowth: "overgrowth",
  sealedVault: "sealed_vault",
  deepForge: "deep_forge",
  eclipseSpire: "eclipse_spire",
  fallenCathedral: "fallen_cathedral",
  shadowPit: "shadow_pit",
  rift: "rift",
  yard: "yard",
};
const OTHER_ROOMS: Partial<Record<ArenaThemeId, string>> = {
  grassField: "greenfield",
  colosseum: "colosseum",
  glade: "glade",
  sanctum: "sanctum",
  forge: "emberdeep",
  frostveil: "frostveil",
  mire: "mire",
  feyCourt: "fey_court",
  hollow: "crystal_hollow",
};

/** An arena with no ways out: solo battles and PVP. */
export function soloRoom(theme: ArenaThemeId): string | null {
  const room = DUNGEON_ROOMS[theme] ?? OTHER_ROOMS[theme];
  return room ? `solo_${room}` : null;
}

/**
 * The room for one floor of a descent. The first floor is always the dungeon's
 * entrance and the boss always has his lair; the floors between go round the
 * other three, one way or the other by `turn`, so no two in a row are the same.
 */
export function dungeonRoom(
  theme: ArenaThemeId,
  floor: number,
  isBoss: boolean,
  turn: number
): string | null {
  const room = DUNGEON_ROOMS[theme];
  if (!room) return null;
  // (One room, and he is in it.)
  if (theme === "yard") return room;
  if (isBoss) return `${room}4`;
  if (theme === "rift") return RIFT_WAY[Math.min(floor, RIFT_WAY.length) - 1];
  if (floor <= 1) return room;
  const n = (turn % 2 ? [3, 2, 1] : [2, 3, 1])[(floor - 2) % 3];
  return n === 1 ? room : `${room}${n}`;
}

/** The rift's, always in this order (data/rift): the Burning Pass, the Nine Cells, the Fallen
 *  Heroes and the Prince's hall. The throne room is `rift4`. */
const RIFT_WAY = ["rift", "rift2", "rift5", "rift3"];

/** Every room of a dungeon. */
export function dungeonRooms(theme: ArenaThemeId): string[] {
  const room = DUNGEON_ROOMS[theme];
  if (theme === "rift") return [...RIFT_WAY, "rift4"];
  if (theme === "yard") return ["yard"];
  return room ? [room, `${room}2`, `${room}3`, `${room}4`] : [];
}

/** The treasure goblin's hideout: one room, the same under every dungeon. */
export const HIDEOUT = "hideout";

const ROOT = `${import.meta.env.BASE_URL}arenas/`;

/** The wooden sign for a path: what its omen is, which way it points. */
export function pathSignSrc(omen: string, dir: GateDir, lit = false): string {
  return `${ROOT}signs/${omen}_${dir}${lit ? "_lit" : ""}.png`;
}

const signs = new Map<string, HTMLImageElement>();
/** Fetches every sign and holds on to it. A run stops at them, so they must not
 *  depend on the line still being up once the fight is won. One that failed is
 *  asked for again. */
export function preloadPathSigns(): void {
  for (const omen of Object.keys(OMEN_META))
    for (const dir of ["n", "w", "e"] as const)
      for (const lit of [false, true]) {
        const src = pathSignSrc(omen, dir, lit);
        const have = signs.get(src);
        if (have && !(have.complete && have.naturalWidth === 0)) continue;
        const img = new Image();
        img.src = src;
        signs.set(src, img);
      }
}

const pictures = new Map<string, ArenaPicture | "loading" | "failed">();

async function load(key: string): Promise<void> {
  try {
    const [meta, img] = await Promise.all([
      insist(() =>
        fetch(`${ROOT}${key}.json`).then((r) =>
          r.ok ? (r.json() as Promise<ArenaMeta>) : Promise.reject(new Error("no arena"))
        )
      ),
      loadImage(`${ROOT}${key}.png`),
    ]);
    pictures.set(key, { meta, img });
  } catch {
    pictures.set(key, "failed");
    setTimeout(() => pictures.delete(key), AGAIN_MS);
  }
}

/** The picture, or where it has got to. Asking for it starts it loading. */
export function arenaPicture(room: string, size: ArenaSize): ArenaPicture | "loading" | "failed" {
  const key = `${room}_${size}`;
  const have = pictures.get(key);
  if (have) return have;
  pictures.set(key, "loading");
  void load(key);
  return "loading";
}
