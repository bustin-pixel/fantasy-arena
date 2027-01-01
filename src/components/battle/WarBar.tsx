// ============================================================================
// The iron bar over the field: the way out, how many each side has standing,
// the clock (or the wave), and the sound. It stands above the field, never over
// it, so a unit walking along the top is never covered.
// ============================================================================

import { useRef } from "react";
import type { BattleMode, BattleUiState } from "@/hooks/useBattleEngine";
import { nails, rect, text } from "@/components/pixel/kit";
import { Box } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { wornPlate } from "@/components/keep/ui";
import { textWidth } from "@/components/pixel/font";
import { Leave, Sound } from "./controls";
import { BAR, WAR_W } from "./fit";
import { useSize } from "./parts";

const clock = (sec: number) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;
/** Endless shows the wave: its clock only ends a wave nobody can win. */
export const timeOf = (ui: BattleUiState, mode: BattleMode): string => (mode === "endless" && ui.waveNumber != null ? `Wave ${ui.waveNumber}` : clock(ui.clockSec));
const ROW = 149;
/** One side's box, and what stands in it. "Wave 54" is twice as wide as a clock and a horde is counted in two
 *  figures: in Endless the boxes make room for it, and both do without their dot. */
export function tagsOf(foes: number, ours: number, now: string, wave: boolean): { w: number; foes: string; ours: string } {
  const dot = wave ? " " : " \u00b7 ";
  return { w: wave ? Math.min(52, Math.max(47, (ROW - textWidth(now, "bold") - 4) >> 1)) : 52, foes: `Enemy${dot}${foes}`, ours: `You${dot}${ours}` };
}

export function WarBar({ ui, mode, onExit }: { ui: BattleUiState; mode: BattleMode; onExit: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const { cols, view } = useSize(ref);
  const mid = (view - WAR_W) >> 1;
  const now = timeOf(ui, mode);
  const { w: tag, foes, ours } = tagsOf(ui.enemyActive, ui.playerActive, now, mode === "endless");
  return (
    <div className="war-bar" ref={ref} style={{ height: `calc(${BAR} * var(--u))` }}>
      <Box x={0} y={0} w={cols} h={BAR}>
        <PixelCanvas
          w={cols} h={BAR} deps={[]}
          draw={(g) => {
            wornPlate(g, -1, -1, cols + 2, BAR + 1);
            nails(g, 4, 3, cols - 6, 24);
          }}
        />
      </Box>
      <Leave x={mid + 3} y={2} onExit={onExit} />
      <Box className="px-label" x={mid + 23} y={3} w={ROW} h={16}>
        <PixelCanvas
          w={ROW} h={16} deps={[foes, ours, now]}
          draw={(g) => {
            const well = (x: number, w: number) => {
              rect(g, x, 1, w, 14, "k");
              rect(g, x + 1, 2, w - 2, 12, "1");
              rect(g, x + 1, 2, w - 2, 1, "K");
              rect(g, x + 1, 13, w - 2, 1, "c");
            };
            well(0, tag);
            text(g, foes, tag >> 1, 5, "f", { align: "center", shadow: "K" });
            well(ROW - tag, tag);
            text(g, ours, ROW - (tag >> 1), 5, "l", { align: "center", shadow: "K" });
            text(g, now, 75, 5, "H", { face: "bold", align: "center", shadow: "k" });
          }}
        />
        <span className="px-sr">{`Enemy ${ui.enemyActive}, ${now}, You ${ui.playerActive}`}</span>
      </Box>
      <Sound x={mid + WAR_W - 20} y={2} />
    </div>
  );
}
