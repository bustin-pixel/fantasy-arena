import { useInsertionEffect, useState } from "react";
import { wearHere } from "@/assets/wardrobe";
import type { Qualities } from "@/data/promotions";

/** While this screen is up its units wear these (in the arena only the first of the band
 *  keeps what it was promoted to), whatever the save says meanwhile. In time for the first
 *  pictures of whatever stands in it. Must be a stable object. */
export function useWardrobe(here: Qualities): void {
  useState(() => wearHere(here));
  useInsertionEffect(() => {
    wearHere(here);
    return () => wearHere(null);
  }, [here]);
}
