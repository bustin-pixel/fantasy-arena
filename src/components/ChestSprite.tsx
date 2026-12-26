// ============================================================================
// ChestSprite — the React reward-ceremony chest (results-screen pop-up). The
// drawing itself lives in assets/chestArt.ts (shared with the on-floor chest in
// Renderer.ts), or in assets/chestPixels.ts with Pixel sprites on; this component
// owns the canvas, the opening timeline, and the SFX voiced at the matching
// visual beats.
// ============================================================================

import { useEffect, useRef } from "react";
import type { ChestTier } from "@/meta/economy";
import {
  drawChest,
  spawnSparkles,
  OPEN_AT,
  SPARKLE_MS,
  VIEW_W,
  VIEW_H,
  type Sparkle,
} from "@/assets/chestArt";
import { CHEST_CELL, CHEST_REST, drawPixelChest } from "@/assets/chestPixels";
import { usePixelArt } from "@/hooks/usePixelArt";
import { playSfx } from "@/audio/sfx";
import { prefersReducedMotion } from "@/utils/motion";

interface Props {
  tier: ChestTier;
  /** Flips false→true exactly once; starts the opening animation. */
  opening: boolean;
  /** Fired once, the moment the lid lands fully open (reveal beat). */
  onOpened?: () => void;
  /** CSS pixel width; height follows the sprite's aspect. */
  width?: number;
}

/** Creak pitch per tier (dragon is a heavier lid). */
const CREAK_RATE: Record<ChestTier, number> = {
  wooden: 1, silver: 1.08, gold: 1.15, arcane: 1.2, dragon: 0.85,
  legendary: 0.78, // the heaviest lid of all
};

/** Tiers whose closed state is ANIMATED. Everything else draws one static frame
 *  and stops (a plain chest just sits there); the legendary chest has a living
 *  aura, so it needs a rAF loop even before it's tapped. */
const AMBIENT_TIERS: ReadonlySet<ChestTier> = new Set<ChestTier>(["legendary"]);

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

  // The pixel chest is square and one art pixel to a canvas pixel. Drawn as wide
  // as the old one, its box is the wider of the two by a hair.
  const pixel = usePixelArt();
  const height = pixel ? width : Math.round((width * VIEW_H) / VIEW_W);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = pixel ? CHEST_CELL : Math.round(width * dpr);
    canvas.height = pixel ? CHEST_CELL : Math.round(height * dpr);
    const scale = (width * dpr) / VIEW_W;

    /** `t` is ms since the tap, `clock` runs on by itself. */
    const paint = (t: number, sparkles: Sparkle[], clock: number): boolean => {
      if (pixel) {
        ctx.clearRect(0, 0, CHEST_CELL, CHEST_CELL);
        return drawPixelChest(ctx, tier, t, clock);
      }
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      ctx.clearRect(0, 0, VIEW_W, VIEW_H);
      drawChest(ctx, tier, t, sparkles, clock);
      return true;
    };
    // Every pixel chest breathes, at a pace that suits it.
    const alive = pixel ? !prefersReducedMotion() : AMBIENT_TIERS.has(tier);
    const beat = (ms: number) => Math.floor(ms / (pixel ? 66 : 1));

    if (!opening) {
      openedRef.current = false;
      // Ambient tiers idle-animate until tapped; the rest are drawn once (as
      // soon as the picture is here).
      const idleStart = performance.now();
      let idleRaf = 0;
      let drawn = -1;
      const idleFrame = (now: number) => {
        const t = Math.max(0, now - idleStart);
        if (beat(t) !== drawn && paint(0, [], alive ? t : 0)) drawn = beat(t);
        if (alive || drawn < 0) idleRaf = requestAnimationFrame(idleFrame);
      };
      idleRaf = requestAnimationFrame(idleFrame);
      return () => cancelAnimationFrame(idleRaf);
    }

    // --- opening timeline ---------------------------------------------------
    playSfx("chestCreak", CREAK_RATE[tier]);
    const start = performance.now();
    let revealPlayed = false;
    let sparkles: Sparkle[] = [];
    let raf = 0;

    const frame = (now: number) => {
      const t = now - start;

      if (!revealPlayed && t >= OPEN_AT) {
        revealPlayed = true;
        playSfx("chestOpen", CREAK_RATE[tier]);
        REVEAL_EXTRA[tier]?.();
        sparkles = spawnSparkles(tier, t);
        if (!openedRef.current) {
          openedRef.current = true;
          onOpenedRef.current?.();
        }
      }

      paint(Math.max(1, t), sparkles, now - start);

      // Keep animating through the sparkle tail, then rest on the final frame —
      // except the ambient tiers, whose aura never stops turning.
      if (t < OPEN_AT + (pixel ? CHEST_REST : SPARKLE_MS) || alive) {
        raf = requestAnimationFrame(frame);
      }
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, [tier, opening, width, height, pixel]);

  return (
    <canvas
      ref={canvasRef}
      className={`chest-sprite${pixel ? " px-canvas" : ""}`}
      style={{ width, height }}
      aria-hidden
    />
  );
}
