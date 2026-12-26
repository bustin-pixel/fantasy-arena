// ============================================================================
// The miniature on the map: the leftmost unit of the warband, breathing where
// it stands and walking the roads. It moves in whole art pixels and draws
// nothing but itself, so the map under it is never painted again.
// ============================================================================

import { useEffect, useRef } from "react";
import { dir8Index } from "@/assets/imageSprites";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import type { Vec2 } from "@/types";
import { ellipse } from "@/components/pixel/kit";
import { along, lengthOf } from "./atlasPlan";
import { useClock, useMotion } from "./clock";
import { drawMini } from "./miniature";

/** Its canvas, and where its feet are in it. */
const SIZE = 72;
const FOOT = { x: 36, y: 54 };
/** Art pixels a second, and the longest any walk may take. */
const PACE = 58;
const LONGEST = 1.8;

export interface Walk {
  line: Vec2[];
  done: () => void;
}
interface Props {
  id: string;
  /** Where it stands when it isn't walking. */
  at: Vec2;
  walk: Walk | null;
}
export function Mini({ id, at, walk }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const { life } = useMotion();
  const epoch = useSpriteEpoch();
  const paint = (x: number, y: number, dir: number, state: "idle" | "walk", phase: number) => {
    const c = ref.current;
    const g = c?.getContext("2d");
    if (!c || !g) return;
    g.clearRect(0, 0, SIZE, SIZE);
    // A ring of light at its feet: dark cloaks get lost on a dark hill.
    ellipse(g, FOOT.x, FOOT.y, 10, 4, "K", 2);
    ellipse(g, FOOT.x, FOOT.y, 9, 3, "H", 1);
    ellipse(g, FOOT.x, FOOT.y, 7, 2, "x", 1);
    drawMini(g, id, FOOT.x, FOOT.y, dir, state, phase);
    c.style.transform = `translate(calc(${Math.round(x) - FOOT.x} * var(--u)), calc(${Math.round(y) - FOOT.y} * var(--u)))`;
  };
  useClock(ref, life && !walk ? 7 : 0, (t) => {
    if (!walk) paint(at.x, at.y, 0, "idle", ((t * 7 + 0.01) / 8) % 1);
  }, [id, at.x, at.y, walk, life, epoch]);

  useEffect(() => {
    if (!walk) return;
    const long = lengthOf(walk.line);
    const time = Math.min(LONGEST, long / PACE);
    // Its feet keep up with the ground, but never blur.
    const steps = Math.max(1, Math.round(Math.min(long / 20, time * 2.6)));
    const from = performance.now();
    let dir = 0;
    let raf = requestAnimationFrame(function step(now) {
      const t = time > 0 ? Math.min(1, Math.max(0, now - from) / 1000 / time) : 1;
      const p = along(walk.line, t * long);
      // Looks a little ahead, so a bend turns it once.
      const q = along(walk.line, Math.min(long, t * long + 6));
      if (Math.hypot(q.x - p.x, q.y - p.y) > 2) dir = dir8Index(q.x - p.x, q.y - p.y);
      paint(p.x, p.y, dir, "walk", (t * steps) % 1);
      if (t < 1) raf = requestAnimationFrame(step);
      else walk.done();
    });
    return () => cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [walk]);

  return <canvas ref={ref} width={SIZE} height={SIZE} className="keep-mini" aria-hidden />;
}
