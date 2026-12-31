// ============================================================================
// Many small pictures as one file. A unit is about fifty of them, all of them
// about four thousand, and a site that is asked for so many at once stops
// answering (Netlify, 2026-12-26). They stay separate files in public/, where
// they are drawn and installed; only the finished game gets packs, made afresh
// by every build (the dev server makes them on the fly).
//
// A pack: "FAPK", the length of its list, the list ([name, bytes][] as JSON),
// then the files end to end, as they are. src/assets/pack.ts reads it.
// ============================================================================

import fs from "fs";
import path from "path";

const UNITS = "sprites/pixel/";
const FX = "arenas/fx/";
const MAGIC = "FAPK";

interface Sheet {
  file: string;
}
interface Unit {
  version?: number;
  still: Record<string, string>;
  idle?: Record<string, Sheet>;
  aura?: { layers: (Sheet & { dir?: string })[] };
}
/** One pack to be made. */
export interface Pack {
  /** Where the game finds it, under public/ if it were there. */
  path: string;
  /** Whose it is, if it is one unit's; and what its address ends in. */
  unit?: string;
  stamp: string;
  /** What the game calls each file, and where it lies under public/. */
  files: { name: string; from: string }[];
}

/** Every picture a unit's manifest names. Older drawings may lie beside them. */
const sheets = (v: unknown): string[] =>
  typeof v === "string" ? (v.endsWith(".png") ? [v] : []) : v && typeof v === "object" ? Object.values(v).flatMap(sheets) : [];

/** All of them. `version` marks the ones that belong to no single unit. */
export function packsOf(root: string, version: string): Pack[] {
  const units = Object.entries(JSON.parse(fs.readFileSync(path.join(root, UNITS, "manifest.json"), "utf8")) as Record<string, Unit>);
  const ofUnit = (name: string) => ({ name, from: UNITS + name });
  const fx = fs.readdirSync(path.join(root, FX)).filter((f) => f.endsWith(".png")).sort();
  return [
    // Everybody once, standing and facing us: what the menus show, and what a
    // battle draws of somebody whose own pack is still on its way.
    { path: `${UNITS}stances.pack`, stamp: `?v=${version}`, files: units.flatMap(([, u]) => [u.idle?.s?.file ?? u.still.s, ...(u.aura?.layers ?? []).filter((l) => !l.dir || l.dir === "s").map((l) => l.file)].map(ofUnit)) },
    ...units.map(([id, u]) => ({ path: `${UNITS}${id}.pack`, unit: id, stamp: u.version ? `?v=${u.version}` : "", files: [...new Set(sheets(u))].map(ofUnit) })),
    { path: "arenas/fx.pack", stamp: `?v=${version}`, files: fx.map((name) => ({ name, from: FX + name })) },
  ];
}

function head(root: string, { files }: Pack): Buffer {
  const list = Buffer.from(JSON.stringify(files.map((f) => [f.name, fs.statSync(path.join(root, f.from)).size])));
  const start = Buffer.alloc(8);
  start.write(MAGIC, 0, "latin1");
  start.writeUInt32LE(list.length, 4);
  return Buffer.concat([start, list]);
}
export const packSize = (root: string, pack: Pack): number =>
  pack.files.reduce((sum, f) => sum + fs.statSync(path.join(root, f.from)).size, head(root, pack).length);
export const packBytes = (root: string, pack: Pack): Buffer =>
  Buffer.concat([head(root, pack), ...pack.files.map((f) => fs.readFileSync(path.join(root, f.from)))]);
