// Keeps the screen on while `active` (Settings → Keep screen awake): a battle
// plays itself, so a phone would otherwise dim and lock halfway through one.
// Uses the Screen Wake Lock API where the browser has it and does nothing
// where it doesn't. The browser drops the lock whenever the page is hidden,
// so it is asked for again each time the page comes back.
import { useEffect } from "react";

interface Sentinel {
  release(): Promise<void>;
}
interface WakeLockApi {
  request(type: "screen"): Promise<Sentinel>;
}

export function useWakeLock(active: boolean): void {
  useEffect(() => {
    if (!active || typeof navigator === "undefined") return;
    const api = (navigator as Navigator & { wakeLock?: WakeLockApi }).wakeLock;
    if (!api) return;
    let lock: Sentinel | null = null;
    let done = false;
    const acquire = () => {
      if (done || document.visibilityState !== "visible") return;
      api
        .request("screen")
        .then((l) => {
          if (done) void l.release().catch(() => {});
          else lock = l;
        })
        // Refused (low battery, no permission): the game plays on regardless.
        .catch(() => {});
    };
    acquire();
    document.addEventListener("visibilitychange", acquire);
    return () => {
      done = true;
      document.removeEventListener("visibilitychange", acquire);
      void lock?.release().catch(() => {});
    };
  }, [active]);
}
