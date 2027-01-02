// ============================================================================
// The last fight's music, by what happens in it: dark and slow while the King
// sits and talks, nothing but drums as his fist shuts round the sword, his own
// piece from the moment he stands. When he falls it stops. If he hangs on the
// edge and is heard out, the dark one comes back under his last words; then it
// is quiet, until the Chained Giant's first hand comes down on the edge.
// ============================================================================

import { kingDown, kingScore } from "@/engine/KingWakes";
import { readyTrack, setMusicTrack, type MusicTrackId } from "./music";
import { dropRecordings, fetchRecordings } from "./recordings";

type Seen = Parameters<typeof kingScore>[0];
const PLAYS: Record<NonNullable<ReturnType<typeof kingScore>>, MusicTrackId | null> = {
  throne: "throneBelow", silence: null, king: "noKingButMe", giant: "outOfThePit",
};
/** Is anybody going to come up after him? */
const notTheLast = (snap: Seen): boolean =>
  [...snap.units, ...(snap.arrivals ?? []).map((a) => a.unit)].some((u) => u.defId === "demon_king" && u.bossTier !== "normal");

export class RiftScore {
  private now: ReturnType<typeof kingScore>;

  /** Every frame, as long as the fight goes on. `pleads`: he is being heard out on the edge. */
  observe(snap: Seen, pleads: boolean): void {
    const plays = kingScore(snap, pleads);
    if (!plays || plays === this.now) return;
    this.now = plays;
    if (plays === "throne" && !pleads) readyTrack("noKingButMe");
    // (There is a whole fight to fetch it in, and his fall to get it ready.)
    if (plays === "king" && notTheLast(snap)) fetchRecordings(["outOfThePit"]);
    if (plays === "silence" && kingDown(snap) !== null) readyTrack("outOfThePit");
    if (plays === "giant") dropRecordings("outOfThePit");
    setMusicTrack(PLAYS[plays]);
  }
}
