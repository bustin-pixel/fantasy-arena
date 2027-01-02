// ============================================================================
// The Fallen King on his throne, and on the edge of the hole at the end, for
// everything round the fight that has to know how far he is: the bubbles he
// talks in, the music, the band that names him. Read off a snapshot; the
// simulation knows nothing of it. While he talks the simulation is not moved on
// (useBattleEngine), so the fight that follows is the same whether anybody
// listened or not.
// ============================================================================

import { getUnitDef } from "@/data/units";
import { TICK_RATE } from "@/utils/constants";
import type { BattleSnapshot, Unit, WaveBanner } from "@/types";
import { GIVES } from "./DemonFx";
import { SLAMS } from "./EntranceGiant";
import { EYES_LIT, GRIPS, KING_RISES, KING_UP, LOOKS_UP } from "./EntranceRift";
import { FINGERTIPS, HAULED_UP, LETS_GO, RIGHT_HAND, type Hold } from "./KingClings";

type Seen = Pick<BattleSnapshot, "arrivals" | "units" | "waveBanner">;
const isKing = (u: Unit) => u.defId === "demon_king";

/** How far he has woken, in ms; null if he is not about to. */
export function kingWakes(snap: Pick<BattleSnapshot, "arrivals">): number | null {
  const a = snap.arrivals?.find((x) => isKing(x.unit));
  return a ? Math.max(0, ((a.age - (a.ticks - a.shown)) / TICK_RATE) * 1000) : null;
}

/** He has lifted his head and looks at the band: here he says what he has to say. */
export const KING_TELLS_AT = LOOKS_UP + 400;

/** With one line only, he goes on waking under it: from the first spark in his eyes until he rises. */
export const kingMutters = (snap: Seen): boolean => {
  const t = kingWakes(snap);
  return t !== null && t >= EYES_LIT && t < KING_RISES;
};

/** Seconds since his last blow, as long as somebody is still to come up after him; null if not. */
export function kingDown(snap: Pick<BattleSnapshot, "arrivals">): number | null {
  const next = snap.arrivals?.find((a) => a.unit.defId === "demon_giant");
  return next ? next.age / TICK_RATE : null;
}
/** Where he holds on and talks, one after the other, in seconds since his last blow. */
export const KING_HOLDS: readonly (readonly [Hold, number])[] = [["edge", GIVES + HAULED_UP], ["tips", GIVES + FINGERTIPS]];
/** With one line only he cries it out as he hangs there, and nothing waits for it. */
export const kingCries = (snap: Pick<BattleSnapshot, "arrivals">): boolean => {
  const t = kingDown(snap);
  return t !== null && t >= GIVES + RIGHT_HAND + 0.2 && t < GIVES + LETS_GO;
};

/** The band across the screen that names a boss. His comes as he gets up, and what he has to
 *  say about his son is in the bubble. */
export function bannerShown(snap: Seen): WaveBanner | null {
  const t = kingWakes(snap);
  if (t === null) return snap.waveBanner;
  return t < KING_RISES ? null : { kind: "boss", name: getUnitDef("demon_king").name, ticks: 1 };
}

/** What is to be heard in the throne room; undefined: whatever plays already. */
export type KingScore = "throne" | "silence" | "king" | "giant" | undefined;
/** `pleads`: he hangs on the edge, and is being heard out. */
export function kingScore(snap: Seen, pleads = false): KingScore {
  const t = kingWakes(snap);
  // (Between the two there is only the roll of the drums: audio/sfx.)
  if (t !== null) return t < GRIPS ? "throne" : t < KING_UP ? "silence" : "king";
  // (It is quiet over the hole for a while before a hand comes down on the edge: on that it begins.)
  const climbs = snap.arrivals?.find((a) => a.unit.defId === "demon_giant");
  if (climbs) return ((climbs.age - (climbs.ticks - climbs.shown)) / TICK_RATE) * 1000 >= SLAMS[0] ? "giant" : pleads ? "throne" : "silence";
  const giant = snap.units.find((u) => u.defId === "demon_giant");
  if (giant) return giant.state === "dead" ? "silence" : "giant";
  const king = snap.units.find(isKing);
  return king ? (king.state === "dead" ? "silence" : "king") : undefined;
}
