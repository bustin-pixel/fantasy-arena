import { useEffect, useState } from "react";
import { subscribeSpriteLoad } from "@/assets/imageSprites";

/**
 * A counter that changes whenever a unit's art has arrived.
 *
 * Any component that paints units to a canvas ONCE (in an effect) must put this
 * in its dependency array: loading is async, so a card painted during the first
 * frames has nobody on it, and would keep it that way.
 *
 * The battle canvas doesn't need this — it repaints every rAF.
 */
export function useSpriteEpoch(): number {
  const [epoch, setEpoch] = useState(0);
  useEffect(() => subscribeSpriteLoad(() => setEpoch((n) => n + 1)), []);
  return epoch;
}
