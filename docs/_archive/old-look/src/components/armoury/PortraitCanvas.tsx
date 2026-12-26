import { useEffect, useRef } from "react";
import { renderPortrait } from "@/engine/Renderer";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";

interface Props {
  defId: string;
  /** CSS size in px (square). Drawn at device resolution (max 2x). */
  size: number;
  /** Transparent: the sprite stands on whatever is behind it (pedestals). */
  transparent?: boolean;
  className?: string;
}

/** A unit sprite on a small canvas. Repaints on defId / size / sprite-epoch
 *  changes only — the element itself stays mounted, so CSS loops on it (the
 *  pedestal idle bob) never restart on a re-render. */
export function PortraitCanvas({ defId, size, transparent, className }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const spriteEpoch = useSpriteEpoch();
  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const px = Math.round(size * Math.min(2, window.devicePixelRatio || 1));
    if (canvas.width !== px) {
      canvas.width = px;
      canvas.height = px;
    }
    renderPortrait(ctx, defId, px, transparent ? { transparent: true } : undefined);
  }, [defId, size, transparent, spriteEpoch]);
  return (
    <canvas
      ref={ref}
      className={className}
      style={{ width: size, height: size }}
      aria-hidden
    />
  );
}
