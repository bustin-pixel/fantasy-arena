// ============================================================================
// ChestSprite — the React reward-ceremony chest (results-screen pop-up). The
// drawing itself lives in assets/chestPixels.ts (shared with the on-floor chest in
// Renderer.ts); this component owns the canvas, the opening timeline, and the SFX
// voiced at the matching visual beats.
// ============================================================================

import { useEffect, useRef } from "react";
import type { ChestTier } from "@/meta/economy";
import { CHEST_CELL, CHEST_REST, drawPixelChest, OPEN_AT } from "@/assets/chestPixels";
import { playSfx } from "@/audio/sfx";
import { prefersReducedMotion } from "@/utils/motion";

interface Props {
  tier: ChestTier;
  /** Flips false→true exactly once; starts the opening animation. */
  opening: boolean;
  /** Fired once, the moment the lid lands fully open (reveal beat). */
  onOpened?: () => void;
  /** CSS pixels a side. */
  width?: number;
}

/** Creak pitch per tier (dragon is a heavier lid). */
const CREAK_RATE: Record<ChestTier, number> = {
  wooden: 1, silver: 1.08, gold: 1.15, arcane: 1.2, dragon: 0.85,
  legendary: 0.78, // the heaviest lid of all
};

/** Extra reveal flavor layered on the shared chestOpen jingle (wooden stays
 *  bare — the plain tier should feel plain). */
const REVEAL_EXTRA: Partial<Record<ChestTier, () => void>> = {
  silver: () => playSfx("chestShine"),
  gold: () => playSfx("coinShower"),
  arcane: () => playSfx("arcaneWarp"),
  dragon: () => playSfx("roar", 0.75),
  // Layered on purpose: the capstone should sound like three things at once.
  legendary: () => {
    playSfx("unlockFanfare");
    playSfx("chestShine", 1.25);
    playSfx("coinShower");
  },
};

export function ChestSprite({ tier, opening, onOpened, width = 104 }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const openedRef = useRef(false);
  const onOpenedRef = useRef(onOpened);
  onOpenedRef.current = onOpened;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    canvas.width = CHEST_CELL;
    canvas.height = CHEST_CELL;

    /** `t` is ms since the tap, `clock` runs on by itself. */
    const paint = (t: number, clock: number): boolean => {
      ctx.clearRect(0, 0, CHEST_CELL, CHEST_CELL);
      return drawPixelChest(ctx, tier, t, clock);
    };
    // Every chest breathes, at a pace that suits it.
    const alive = !prefersReducedMotion();
    const beat = (ms: number) => Math.floor(ms / 66);

    if (!opening) {
      openedRef.current = false;
      // It lives until tapped; held still, it is drawn once (as soon as the
      // picture is here).
      const idleStart = performance.now();
      let idleRaf = 0;
      let drawn = -1;
      const idleFrame = (now: number) => {
        const t = Math.max(0, now - idleStart);
        if (beat(t) !== drawn && paint(0, alive ? t : 0)) drawn = beat(t);
        if (alive || drawn < 0) idleRaf = requestAnimationFrame(idleFrame);
      };
      idleRaf = requestAnimationFrame(idleFrame);
      return () => cancelAnimationFrame(idleRaf);
    }

    // --- opening timeline ---------------------------------------------------
    playSfx("chestCreak", CREAK_RATE[tier]);
    const start = performance.now();
    let revealPlayed = false;
    let raf = 0;

    const frame = (now: number) => {
      const t = now - start;

      if (!revealPlayed && t >= OPEN_AT) {
        revealPlayed = true;
        playSfx("chestOpen", CREAK_RATE[tier]);
        REVEAL_EXTRA[tier]?.();
        if (!openedRef.current) {
          openedRef.current = true;
          onOpenedRef.current?.();
        }
      }

      paint(Math.max(1, t), now - start);

      // Keep animating through the last of the sparks, then rest on the final
      // frame, unless it breathes.
      if (t < OPEN_AT + CHEST_REST || alive) {
        raf = requestAnimationFrame(frame);
      }
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, [tier, opening]);

  return (
    <canvas
      ref={canvasRef}
      className="chest-sprite px-canvas"
      style={{ width, height: width }}
      aria-hidden
    />
  );
}
