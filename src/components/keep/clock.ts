// ============================================================================
// One clock for everything that moves in the Black Keep's menus. Each canvas
// asks for its own frame rate and is only painted while it is on screen, and
// everything holds still while the pages slide. Frames come
// from the time itself, so nothing starts over when it is drawn again.
// ============================================================================

import { useEffect, useRef, useState, type RefObject } from "react";
import { getSettings, subscribeSettings } from "@/state/settings";
import { prefersReducedMotion } from "@/utils/motion";

interface Watcher {
  fps: number;
  paint: (t: number) => void;
  onScreen: boolean;
  frame: number;
}
const watchers = new Map<Element, Watcher>();
let raf = 0;
let held = false;

const now = () => performance.now() / 1000;

function loop(): void {
  raf = 0;
  if (held) return;
  const t = now();
  let any = false;
  for (const w of watchers.values()) {
    if (!w.onScreen) continue;
    any = true;
    const frame = Math.floor(t * w.fps);
    if (frame === w.frame) continue;
    w.frame = frame;
    w.paint(frame / w.fps);
  }
  if (any) raf = requestAnimationFrame(loop);
}
const wake = () => {
  if (!raf && !held && watchers.size > 0) raf = requestAnimationFrame(loop);
};

/** Stop everything (a page is sliding), or let it run again. */
export function holdClock(on: boolean): void {
  held = on;
  wake();
}

let eye: IntersectionObserver | null = null;
function watch(el: Element, fps: number, paint: (t: number) => void): () => void {
  const w: Watcher = { fps, paint, onScreen: false, frame: -1 };
  watchers.set(el, w);
  // The margin: the next tab's page touches the edge of this one, and touching
  // would count as seen.
  eye ??= new IntersectionObserver(
    (seen) => {
      for (const e of seen) {
        const hit = watchers.get(e.target);
        if (hit) hit.onScreen = e.isIntersecting;
      }
      wake();
    },
    { rootMargin: "-1px" }
  );
  eye.observe(el);
  return () => {
    eye?.unobserve(el);
    watchers.delete(el);
  };
}

/** Paints now, then `fps` times a second while `ref` is on screen. With no
 *  `fps` it is painted once and stays. `deps` is everything `paint` reads. */
export function useClock(ref: RefObject<Element>, fps: number, paint: (t: number) => void, deps: readonly unknown[]): void {
  const live = useRef(paint);
  live.current = paint;
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    live.current(fps ? Math.floor(now() * fps) / fps : 0);
    return fps ? watch(el, fps, (t) => live.current(t)) : undefined;
    // `paint` is a fresh closure every render; `deps` is the caller's contract.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ref, fps, ...deps]);
}

/** What may move: nothing with reduced motion; with Low graphics the units and
 *  the Archivist, but not the mist or the flames. */
export interface Motion {
  life: boolean;
  weather: boolean;
}
const motionNow = (): Motion => {
  const life = !prefersReducedMotion();
  return { life, weather: life && getSettings().graphics !== "low" };
};
export function useMotion(): Motion {
  const [m, setM] = useState(motionNow);
  useEffect(
    () =>
      subscribeSettings(() =>
        setM((cur) => {
          const next = motionNow();
          return next.life === cur.life && next.weather === cur.weather ? cur : next;
        })
      ),
    []
  );
  return m;
}
