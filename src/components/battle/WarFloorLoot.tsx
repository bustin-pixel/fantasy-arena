// ============================================================================
// What was in a chest on the arena floor, risen over its open lid. It goes by
// itself after a moment, or at a tap. All of it was granted already.
// ============================================================================

import { useEffect, useRef } from "react";
import type { ChestContent } from "@/meta/rewards";
import { FIELD_WIDTH, fieldTransform } from "@/utils/constants";
import { text } from "@/components/pixel/kit";
import { Box, boxStyle } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { Loot, lootPlan } from "@/components/keep/KeepLoot";
import { useSize } from "./parts";

/** Rows an open lid stands over the point it is given. */
const LID = 9;

interface Props {
  contents: ChestContent[];
  /** The point of the field it floats over. */
  anchor: { x: number; y: number };
  bufW: number;
  bufH: number;
  /** One of three side by side: each keeps to its own third. */
  shared?: boolean;
  onDismiss: () => void;
}
export function WarFloorLoot({ contents, anchor, bufW, bufH, shared, onDismiss }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  // Once, on mount: the battle draws itself again six times a second, which
  // would start the wait over each time.
  const done = useRef(onDismiss);
  done.current = onDismiss;
  useEffect(() => {
    const t = window.setTimeout(() => done.current(), 2800);
    return () => clearTimeout(t);
  }, []);
  const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
  const w = shared ? Math.max(56, Math.min(120, Math.floor((FIELD_WIDTH * scale * view) / bufW / 3.4))) : 150;
  const plan = lootPlan(contents, 0, 0, w);
  // Three at once have no room to say so, and go by themselves.
  const foot = shared ? 3 : 12;
  const h = plan.h + foot;
  const x = Math.round(Math.max(2, Math.min(view - w - 2, ((offsetX + anchor.x * scale) / bufW) * view - w / 2)));
  const y = Math.round(Math.max(3, ((offsetY + anchor.y * scale) / bufH) * rows - h - LID));
  return (
    <div className="war-hud war-over" ref={ref}>
      <button type="button" className="px-tap war-loot" style={boxStyle({ x, y, w, h })} aria-label="Continue" onClick={onDismiss}>
        <Loot plan={plan} w={w} h={plan.h} bare />
        {!shared && (
          <Box className="px-label" x={0} y={h - 11} w={w} h={11}>
            <PixelCanvas w={w} h={11} deps={[]} draw={(g) => text(g, "tap to continue", w >> 1, 2, "C", { align: "center", outline: "k" })} />
          </Box>
        )}
      </button>
    </div>
  );
}
