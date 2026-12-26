// What the Black Keep's specs share: the windows it has to fit, and its pictures
// read straight off the disk.

import { fitPage, fitShell, TABS } from "../fit";

// Node's own, untyped here (the project has no Node types).
const { existsSync, readFileSync } = await import("node:fs" as string);
const { inflateSync } = await import("node:zlib" as string);
type Bytes = Uint8Array & { readUInt32BE: (at: number) => number; toString: (kind: "latin1", from: number, to: number) => string };

const PUBLIC = "public/sprites/";

/** Phones, short and tall; the same lying down; tablets, laptops, ultrawides. */
const WINDOWS: [w: number, h: number, dpr: number][] = [
  [320, 480, 2], [320, 568, 2], [360, 640, 3], [360, 800, 3], [375, 667, 2], [390, 760, 3], [390, 844, 3], [412, 915, 2.625], [430, 932, 3], [420, 1300, 1],
  [568, 320, 2], [667, 320, 2], [844, 390, 3], [932, 430, 3],
  [600, 960, 1.5], [768, 1024, 2], [820, 1180, 2], [1024, 768, 2], [900, 1500, 1.5],
  [1280, 720, 1.5], [1366, 768, 1], [1440, 900, 2], [1920, 1080, 1], [2560, 1440, 1], [3440, 1440, 1], [3840, 900, 1.5], [3840, 2160, 1],
];
export const pages = WINDOWS.map(([w, h, dpr]) => {
  const { k } = fitShell(w, h, dpr);
  return { name: `${w}x${h}`, w, h, k, dpr, page: fitPage(k, w, h - TABS * k) };
});

export const exists = (file: string): boolean => existsSync(PUBLIC + file);
/** Width and height of a picture. */
export function size(file: string): [w: number, h: number] {
  const b: Bytes = readFileSync(PUBLIC + file);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}

/** What of a picture under public/ is painted. */
export const painted = (file: string) => decode(readFileSync(`public/${file}`));

/** The strip of a unit's idle pictures facing us (for `painted`), and where its
 *  feet are in each. */
export function standing(id: string): { file: string; cell: number; anchor: [x: number, y: number] } {
  const { cell, anchor, idle } = JSON.parse(readFileSync(`${PUBLIC}pixel/manifest.json`, "utf8"))[id];
  return { file: `sprites/pixel/${idle.s.file}`, cell, anchor };
}

/** How far a unit's idle pictures, facing us, reach from its feet. */
export function reach(id: string): { up: number; left: number; right: number } {
  const { file, cell, anchor } = standing(id);
  const { w, h, alpha } = painted(file);
  const far = { up: 0, left: 0, right: 0 };
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (!alpha(x, y)) continue;
      far.up = Math.max(far.up, anchor[1] - (y % cell));
      far.left = Math.max(far.left, anchor[0] - (x % cell));
      far.right = Math.max(far.right, (x % cell) - anchor[0]);
    }
  }
  return far;
}

/** Just enough PNG for our sprites: 8 bits a channel or a palette, not interlaced. */
function decode(b: Bytes): { w: number; h: number; alpha: (x: number, y: number) => number } {
  const [w, h, depth, kind] = [b.readUInt32BE(16), b.readUInt32BE(20), b[24], b[25]];
  const data: number[] = [];
  let clear = new Uint8Array(0);
  for (let at = 8; at < b.length; ) {
    const n = b.readUInt32BE(at);
    const type = b.toString("latin1", at + 4, at + 8);
    if (type === "IDAT") for (const v of b.subarray(at + 8, at + 8 + n)) data.push(v);
    if (type === "tRNS") clear = b.slice(at + 8, at + 8 + n);
    at += n + 12;
  }
  const per = kind === 6 ? 4 : 1;
  if (b[28] !== 0 || (kind !== 6 && kind !== 3) || (kind === 6 && depth !== 8)) throw new Error(`PNG kind ${kind}, depth ${depth}`);
  const row = Math.ceil((w * per * depth) / 8);
  const raw: Uint8Array = inflateSync(new Uint8Array(data));
  const out = new Uint8Array(row * h);
  for (let y = 0; y < h; y++) {
    const filter = raw[y * (row + 1)];
    for (let i = 0; i < row; i++) {
      const a = i >= per ? out[y * row + i - per] : 0;
      const up = y ? out[(y - 1) * row + i] : 0;
      const c = y && i >= per ? out[(y - 1) * row + i - per] : 0;
      const p = a + up - c;
      const [pa, pb, pc] = [Math.abs(p - a), Math.abs(p - up), Math.abs(p - c)];
      const guess = [0, a, up, (a + up) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? up : c][filter];
      out[y * row + i] = raw[y * (row + 1) + 1 + i] + guess;
    }
  }
  const alpha = (x: number, y: number) => {
    if (kind === 6) return out[y * row + x * 4 + 3];
    const ink = (out[y * row + ((x * depth) >> 3)] >> (8 - depth - ((x * depth) & 7))) & ((1 << depth) - 1);
    return clear[ink] ?? 255;
  };
  return { w, h, alpha };
}
