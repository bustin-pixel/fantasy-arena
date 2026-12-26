// ============================================================================
// Is the hub on the page yet?  Mounting it is not enough: its rooms and units
// come in as pictures, and until they have it is a black page with signs on it.
// ============================================================================

import { stancesComing } from "@/assets/imageSprites";
import { picturesComing } from "@/components/pixel/pictures";

/** The game asks for its pictures a moment after it mounts, and paints them a
 *  moment after they come: so many frames in a row with nothing on its way. */
const QUIET = 3;
/** After this long it is shown as it is: nobody is locked out. */
const MOST_MS = 8000;

const coming = () => picturesComing() + stancesComing();
const frame = () => new Promise<void>((r) => requestAnimationFrame(() => r()));

/** Resolves once the hub is drawn, and says on the way how much of it is here. */
export async function drawn(onShare: (share: number) => void = () => {}, left = coming, next = frame, now = () => performance.now()): Promise<void> {
  const began = now();
  let [quiet, most] = [0, 0];
  while (quiet < QUIET && now() - began < MOST_MS) {
    await next();
    const n = left();
    quiet = n ? 0 : quiet + 1;
    most = Math.max(most, n);
    if (most) onShare(1 - n / most);
  }
}
