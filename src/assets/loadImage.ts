// ============================================================================
// How every picture of a battle is fetched. A phone's connection drops one now
// and then, so nothing is given up on after a single go: a picture that is not
// here is somebody the player cannot see.
// ============================================================================

/** Waits before the second, third and last go. */
const WAITS = [300, 900, 2000];
/** How long what still would not come is left alone. */
export const AGAIN_MS = 4000;

/** Tries again a few times before it says no. */
export async function insist<T>(get: () => Promise<T>): Promise<T> {
  for (let go = 0; ; go++) {
    try {
      return await get();
    } catch (e) {
      if (go >= WAITS.length) throw e;
      await new Promise((r) => setTimeout(r, WAITS[go]));
    }
  }
}

export const onePicture = (src: string): Promise<HTMLImageElement> =>
  new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`picture failed: ${src}`));
    img.src = src;
  });
export const loadImage = (src: string): Promise<HTMLImageElement> => insist(() => onePicture(src));

/** Pictures that are asked for by name on every frame: null until one is here,
 *  and asking fetches it. */
export function shelf<N extends string>(get: (name: N) => Promise<HTMLImageElement>): (name: N) => HTMLImageElement | null {
  const have = new Map<N, HTMLImageElement | null>();
  return (name) => {
    const img = have.get(name);
    if (img !== undefined) return img;
    have.set(name, null);
    get(name).then(
      (got) => have.set(name, got),
      () => setTimeout(() => have.delete(name), AGAIN_MS)
    );
    return null;
  };
}
