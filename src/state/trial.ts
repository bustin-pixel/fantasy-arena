// ============================================================================
// Trying out promotions before anybody can earn one (docs/unit-promotions-plan.md): the
// dev panel sets a unit's quality here, on this computer only. In the finished game there
// is no dev panel and this is always empty; once promotions are earned, the save takes its place.
// The Burning Rift can be thrown open here in the same way (state/persistence riftOpen).
// ============================================================================
import type { Qualities } from "@/data/promotions";
import type { Quality } from "@/types";

const KEY = "fantasy-arena/trial-quality";

function read(): Qualities {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "{}");
  } catch {
    return {};
  }
}
export const trialQualities: Qualities = import.meta.env.DEV ? read() : {};

const RIFT_KEY = "fantasy-arena/trial-rift";
export const trialRift: boolean = import.meta.env.DEV && ((): boolean => {
  try {
    return localStorage.getItem(RIFT_KEY) === "open";
  } catch {
    return false;
  }
})();
/** Open, whatever has been won so far, or as the save says. The page starts afresh with it. */
export function tryRift(open: boolean): void {
  localStorage.setItem(RIFT_KEY, open ? "open" : "");
  location.reload();
}

/** `null`: as it was born. The page starts afresh with it. */
export function tryQuality(defId: string, to: Quality | null): void {
  const { [defId]: _, ...rest } = read();
  localStorage.setItem(KEY, JSON.stringify(to ? { ...rest, [defId]: to } : rest));
  location.reload();
}
