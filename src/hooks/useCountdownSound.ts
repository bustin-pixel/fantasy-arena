import { useEffect, useRef } from "react";
import { playSfx } from "@/audio/sfx";

/** Ticks with the pre-battle countdown and calls the start of the fight.
 *  Returns what to call when the count is scrapped (a regroup): without it the
 *  sudden end would sound like the start. */
export function useCountdownSound(sec: number | null): () => void {
  // The throttled ui snapshot (~6/s) is plenty for a 1s cadence. Nothing sounds
  // on mount, and "go" only follows a count that was seen.
  const prevCount = useRef<number | null | undefined>(undefined);
  useEffect(() => {
    const prev = prevCount.current;
    prevCount.current = sec;
    if (prev === undefined || sec === prev) return;
    if (sec != null && sec > 0) playSfx("countTick", 1 + (3 - Math.min(sec, 3)) * 0.06);
    // "Fight!": the 0 frame, or straight to null if the throttled sync skipped it.
    else if (prev != null && prev > 0) playSfx("countGo");
  }, [sec]);
  return () => {
    prevCount.current = null;
  };
}
