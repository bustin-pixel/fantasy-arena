// ============================================================================
// CounterScene — Grubbins behind his counter: the painted room, his frames, the
// lamps and a glint or two. One canvas on a 20-a-second clock that only repaints
// when something in the picture has changed. A window bigger than a phone gets
// the built-out room (wide.png), the same picture with more shop around it.
// ============================================================================

import { useEffect, useRef } from "react";
import { dot } from "@/components/pixel/kit";
import { drawWide } from "@/components/pixel/pictures";
import { prefersReducedMotion } from "@/utils/motion";
import type { ShopArt, WideArt } from "./art";
import { cheerStart, FPS, glintsAt, isPleased, lampPhase, poseAt } from "./grubbins";
import { UP, W, WING } from "./layout";

/** His frames cover this patch of the room. */
const HIM = { x: 40, y: 48, w: 116, h: 94 };

interface Props {
  art: ShopArt | null;
  /** The built-out room, when this window shows any of it and it has loaded. */
  wide: WideArt | null;
  /** Columns and rows on show, the column the middle of the room starts at, and
   *  the room's row at the top (below 0: built out upwards). */
  cols: number;
  rows: number;
  mid: number;
  top: number;
  /** Bump to make him pleased for a beat. */
  cheer: number;
}

export function CounterScene({ art, wide, cols, rows, mid, top, cheer }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const born = useRef(performance.now());
  const cheerFrom = useRef(-Infinity);
  const lastCheer = useRef(0);

  useEffect(() => {
    if (cheer === lastCheer.current) return;
    lastCheer.current = cheer;
    cheerFrom.current = cheerStart((performance.now() - born.current) / 1000, cheerFrom.current);
  }, [cheer]);

  useEffect(() => {
    const g = ref.current?.getContext("2d");
    if (!g || !art) return;
    const still = prefersReducedMotion();
    let raf = 0;
    let last = "";
    const paint = () => {
      raf = requestAnimationFrame(paint);
      const t = Math.floor(((performance.now() - born.current) / 1000) * FPS) / FPS + 0.001;
      let pose = poseAt(t, cheerFrom.current);
      // With motion reduced he stands still and only changes face.
      if (still) pose = { strip: "idle", frame: isPleased(pose) ? 6 : 0 };
      const lamp = still ? 0 : lampPhase(t);
      const glints = still ? [] : glintsAt(t);
      const key = `${pose.strip}${pose.frame}|${lamp}|${glints}`;
      if (key === last) return;
      last = key;
      if (wide) drawWide(g, wide.wide, 0, wide.wide.height, mid - WING, -top - UP, cols);
      else g.drawImage(art.room, mid, -top);
      const flip = pose.strip === "flip";
      const sx = (flip ? pose.frame % 6 : pose.frame) * HIM.w;
      const sy = flip ? Math.floor(pose.frame / 6) * HIM.h : 0;
      g.drawImage(flip ? art.flip : art.grubbins, sx, sy, HIM.w, HIM.h, mid + HIM.x, HIM.y - top, HIM.w, HIM.h);
      if (lamp && wide) drawWide(g, wide.wide_flames, (lamp - 1) * wide.wide.height, wide.wide.height, mid - WING, -top - UP, cols);
      else if (lamp) g.drawImage(art.flames, (lamp - 1) * W, 0, W, art.flames.height, mid, -top, W, art.flames.height);
      for (const [gx, gy, arm] of glints) {
        const x = mid + gx;
        const y = gy - top;
        dot(g, x, y, "D");
        for (let i = 1; i <= arm; i++) {
          const ink = i < arm ? "D" : "F";
          dot(g, x - i, y, ink);
          dot(g, x + i, y, ink);
          dot(g, x, y - i, ink);
          dot(g, x, y + i, ink);
        }
      }
    };
    paint();
    return () => cancelAnimationFrame(raf);
  }, [art, wide, cols, rows, mid, top]);

  return (
    <canvas
      ref={ref}
      width={cols}
      height={rows}
      className="px-canvas"
      role="img"
      aria-label="Grubbins the goblin pawnbroker, behind the counter of his shop, flipping a coin"
    />
  );
}
