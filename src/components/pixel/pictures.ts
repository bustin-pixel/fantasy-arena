// ============================================================================
// Sets of pictures for the pixel screens, loaded once and kept for the session.
// ============================================================================

import { useEffect, useReducer } from "react";

export interface Pictures<N extends string> {
  loaded: Record<N, HTMLImageElement> | null;
  load: () => Promise<Record<N, HTMLImageElement>>;
}
let coming = 0;
/** How many sets are on their way (boot/drawn waits for them). */
export const picturesComing = (): number => coming;

export function pictures<N extends string>(dir: string, names: readonly N[]): Pictures<N> {
  type Set = Record<N, HTMLImageElement>;
  let pending: Promise<Set> | null = null;
  const set: Pictures<N> = {
    loaded: null,
    load: () => {
      if (pending) return pending;
      coming++;
      pending = Promise.all(
        names.map(
          (name) =>
            new Promise<[string, HTMLImageElement]>((resolve, reject) => {
              const img = new Image();
              img.onload = () => resolve([name, img]);
              img.onerror = () => reject(new Error(`failed to load ${dir}${name}.png`));
              img.src = `${dir}${name}.png`;
            })
        )
      ).then(
        (all) => (set.loaded = Object.fromEntries(all) as Set),
        (e) => {
          pending = null; // a dropped connection may do better on the next visit
          throw e;
        }
      ).finally(() => coming--);
      return pending;
    },
  };
  return set;
}

/** The set, or null until it is here; fetched once it is `wanted`. Always the
 *  pictures of the set asked for: a resize can swap one set for another. */
export function usePictures<N extends string>(set: Pictures<N>, wanted = true): Record<N, HTMLImageElement> | null {
  const [, arrived] = useReducer((n: number) => n + 1, 0);
  useEffect(() => {
    if (set.loaded || !wanted) return;
    let live = true;
    set.load().then(
      () => live && arrived(),
      (e) => console.error("Pictures:", e)
    );
    return () => {
      live = false;
    };
  }, [set, wanted]);
  return set.loaded;
}

/** One strip of a built-out picture, with its ends mirrored outwards for a
 *  window wider still. */
export function drawWide(g: CanvasRenderingContext2D, img: HTMLImageElement | HTMLCanvasElement, sy: number, h: number, x: number, y: number, cols: number, band = img.width): void {
  const w = img.width;
  g.drawImage(img, 0, sy, w, h, x, y, w, h);
  // Each end's own `band` columns, turned over and over until the window is full.
  const more = (sx: number, at: number, flip: boolean) => {
    g.save();
    if (flip) g.setTransform(-1, 0, 0, 1, 2 * at + band, 0);
    g.drawImage(img, sx, sy, band, h, at, y, band, h);
    g.restore();
  };
  for (let at = x - band, flip = true; at + band > 0; at -= band, flip = !flip) more(0, at, flip);
  for (let at = x + w, flip = true; at < cols; at += band, flip = !flip) more(w - band, at, flip);
}
