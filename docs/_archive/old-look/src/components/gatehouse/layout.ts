// ============================================================================
// Gatehouse layout — the scene is drawn in the mockup's 360x720 phone space
// and fitted to the shell like SVG's `xMidYMax meet`: as large as fits,
// centred, standing on the bottom edge. The art lives in AppShell's hall (so it
// pans with the wall); the tap targets live in HomeScreen. Both use this one
// mapping, so every invisible button sits exactly over its piece of art.
// ============================================================================

import { useEffect, useState, type RefObject } from "react";

export const GH_W = 360;
export const GH_H = 720;
/** The SVG attribute pair that gives the same mapping as gatehouseFrame. */
export const GH_VIEWBOX = `0 0 ${GH_W} ${GH_H}`;
export const GH_ASPECT = "xMidYMax meet";

export interface GatehouseFrame {
  /** Screen px per scene unit. */
  s: number;
  /** Where scene (0, 0) lands, in shell px. */
  ox: number;
  oy: number;
}

/** `xMidYMax meet` for a w x h shell. */
export function gatehouseFrame(w: number, h: number): GatehouseFrame {
  const s = Math.max(0, Math.min(w / GH_W, h / GH_H));
  return { s, ox: (w - GH_W * s) / 2, oy: h - GH_H * s };
}

/** What can be tapped on the Home screen. */
export type HotKey = "gate" | "quests" | "arena" | "shop" | "forge" | "endless";

/** Tap rectangles in scene units [x, y, w, h], drawn around each prop and its
 *  label (from the mockup's prop transforms). None overlap. */
export const HIT: Record<HotKey, readonly [number, number, number, number]> = {
  // Stops where the stall's awning and the forge's chimney begin.
  gate: [85, 142, 190, 410],
  quests: [2, 250, 82, 102],
  arena: [287, 230, 60, 118],
  shop: [2, 553, 100, 117],
  forge: [262, 552, 94, 118],
  // As wide as its label with the longest suffix ("Best: Wave 100").
  endless: [106, 576, 148, 92],
};

/** The shell's size (the hall the art is drawn in), tracked live. */
export function useShellFrame(
  anchor: RefObject<HTMLElement | null>
): GatehouseFrame | null {
  const [frame, setFrame] = useState<GatehouseFrame | null>(null);
  useEffect(() => {
    const shell = anchor.current?.closest<HTMLElement>(".app-shell");
    if (!shell) return;
    const measure = () => {
      const next = gatehouseFrame(shell.clientWidth, shell.clientHeight);
      setFrame((f) =>
        f && f.s === next.s && f.ox === next.ox && f.oy === next.oy ? f : next
      );
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(shell);
    return () => ro.disconnect();
  }, [anchor]);
  return frame;
}
