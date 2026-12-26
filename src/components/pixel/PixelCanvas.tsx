// ============================================================================
// PixelCanvas — one still piece of pixel UI. Draws at one canvas pixel per art
// pixel and lets CSS scale it up with hard edges, so the backing store stays
// tiny (a whole card is 94 x 44) and nothing is repainted until `deps` change.
// ============================================================================

import { useLayoutEffect, useRef, type DependencyList } from "react";
import type { Ctx } from "./kit";

interface Props {
  /** Size in art pixels. The parent's box decides the size on screen. */
  w: number;
  h: number;
  draw: (g: Ctx) => void;
  /** Everything `draw` reads. */
  deps: DependencyList;
}

export function PixelCanvas({ w, h, draw, deps }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const g = ref.current?.getContext("2d");
    if (!g) return;
    g.clearRect(0, 0, w, h);
    draw(g);
    // `draw` is a fresh closure every render; `deps` is the caller's contract.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [w, h, ...deps]);
  return <canvas ref={ref} width={w} height={h} className="px-canvas" aria-hidden />;
}
