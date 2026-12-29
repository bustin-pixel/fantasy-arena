import { useInsertionEffect, useState } from "react";
import { wear } from "@/assets/wardrobe";
import type { Qualities } from "@/data/promotions";

/** While this screen is up its units wear these, and afterwards `everyday` again (in the
 *  arena only the first of the band keeps what it was promoted to). In time for the
 *  first pictures of whatever stands in it. Both must be stable objects. */
export function useWardrobe(here: Qualities, everyday: Qualities): void {
  useState(() => wear(here));
  useInsertionEffect(() => {
    wear(here);
    return () => wear(everyday);
  }, [here, everyday]);
}
