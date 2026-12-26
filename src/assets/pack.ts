// ============================================================================
// Reads the files most pictures come in: one for each unit, one with everybody
// standing, one for the monsters' entrances (build/packs.ts makes them, and says
// why). The pictures in them are the PNGs as they were drawn.
// ============================================================================

import { insist, onePicture } from "./loadImage";

/** What is in it, by name. */
export type Pack = Map<string, Blob>;

export function unpack(all: ArrayBuffer): Pack {
  const start = new DataView(all, 0, Math.min(8, all.byteLength));
  // A server that has no such file may answer with a page instead.
  if (all.byteLength < 8 || start.getUint32(0) !== 0x4641504b) throw new Error("not a pack");
  let at = 8 + start.getUint32(4, true);
  const list = JSON.parse(new TextDecoder().decode(new Uint8Array(all, 8, at - 8))) as [string, number][];
  const pack: Pack = new Map();
  for (const [name, bytes] of list) {
    if (at + bytes > all.byteLength) throw new Error("half a pack");
    pack.set(name, new Blob([new Uint8Array(all, at, bytes)], { type: "image/png" }));
    at += bytes;
  }
  return pack;
}

/** `afresh`: past the browser's cache, for what came out of it was no good. */
export function openPack(src: string, afresh = false): Promise<Pack> {
  let cache: RequestCache = afresh ? "reload" : "default";
  return insist(async () => {
    const asked = fetch(src, { cache });
    cache = "reload";
    const r = await asked;
    if (!r.ok) throw new Error(`pack failed: ${src}`);
    return unpack(await r.arrayBuffer());
  });
}

export async function imageOf(pack: Pack, name: string): Promise<HTMLImageElement> {
  const blob = pack.get(name);
  if (!blob) throw new Error(`not in the pack: ${name}`);
  const src = URL.createObjectURL(blob);
  try {
    return await onePicture(src);
  } finally {
    URL.revokeObjectURL(src);
  }
}

/** Single pictures out of a pack that many ask for: opened once, and again
 *  after it would not come. */
export function fromPack(src: string): (name: string) => Promise<HTMLImageElement> {
  let pack: Promise<Pack> | null = null;
  let failed = false;
  return async (name) => {
    pack ??= openPack(src, failed);
    const mine = pack;
    try {
      return await imageOf(await mine, name);
    } catch (e) {
      if (pack === mine) pack = null;
      failed = true;
      throw e;
    }
  };
}
