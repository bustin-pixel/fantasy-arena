// ============================================================================
// The one-time "running slowly?" question in the pixel look: a plate over the
// tab bar. components/PerfOffer decides when to ask and what an answer does.
// ============================================================================

import { useRef, type CSSProperties } from "react";
import { button, icon, text, wrapText } from "@/components/pixel/kit";
import { Box, boxStyle, Tap, useFit } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { fitKeep, TABS } from "./fit";
import { LINE, lines } from "./panelArt";
import { iron, SHEET_MARK } from "./sheetArt";

const W = 187;
const SAY = "The game seems to be running slowly on this device. Low graphics is smoother. You can change it any time in Settings.";

export function KeepOffer({ onAnswer }: { onAnswer: (low: boolean) => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const { k } = useFit(ref, fitKeep);
  const { innerWidth, innerHeight } = window;
  const L = wrapText(SAY, W - 34);
  const h = L.length * LINE + 37;
  const x = Math.floor((innerWidth / k - W) / 2);
  const y = Math.floor(innerHeight / k) - TABS - h - 5;
  return (
    <div className="px-screen keep-page keep-offer perf-offer" ref={ref} style={{ "--u": `${k}px` } as CSSProperties}>
      <div className="px-box" role="dialog" aria-label="Graphics suggestion" style={boxStyle({ x, y, w: W, h })}>
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[]}
            draw={(g) => {
              iron(g, 1, 1, W, h);
              icon(g, SHEET_MARK.cog, 11, 11);
              lines(g, L, 25, 10, "D");
            }}
          />
          <p className="px-sr">{SAY}</p>
        </Box>
        {[{ s: "Keep High", low: false, w: 68 }, { s: "Switch to Low", low: true, w: 92 }].map(({ s, low, w }, i) => (
          <Tap key={s} className="keep-small" x={i ? W - w - 9 : 9} y={h - 26} w={w} h={18} label={s} onTap={() => onAnswer(low)}>
            <PixelCanvas
              w={w} h={18} deps={[]}
              draw={(g) => {
                button(g, 0, 0, w, 17, "", low ? "ember" : "iron");
                text(g, s, w >> 1, 5, low ? "F" : "D", { align: "center", shadow: low ? "o" : "k" });
              }}
            />
          </Tap>
        ))}
      </div>
    </div>
  );
}
