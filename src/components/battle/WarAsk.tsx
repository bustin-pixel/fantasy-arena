// ============================================================================
// One question over the battle, and two answers to it.
// ============================================================================

import { useRef } from "react";
import { button, rect, text, wrapText } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { LINE, lines } from "@/components/keep/panelArt";
import { iron } from "@/components/keep/sheetArt";
import { useSize } from "./parts";

const W = 156;
const PAD = 11;
const BUTTON = 20;

interface Props {
  title: string;
  say: string;
  /** What leaves everything as it is: the gold one. */
  stay: string;
  go: string;
  onStay: () => void;
  onGo: () => void;
}
export function WarAsk({ title, say, stay, go, onStay, onGo }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const L = wrapText(say, W - PAD * 2);
  const head = 22;
  const foot = head + 7 + L.length * LINE + 6;
  const h = foot + BUTTON + 8;
  const each = (W - PAD * 2 - 4) >> 1;
  return (
    <div className="war-cover" ref={ref}>
      <div className="px-box war-panel war-ask" style={boxStyle({ x: (view - W) >> 1, y: (rows - h) >> 1, w: W, h })} role="alertdialog" aria-label={title}>
        <Box className="px-label" x={-2} y={-2} w={W + 4} h={h + 4}>
          <PixelCanvas
            w={W + 4} h={h + 4} deps={[title, say]}
            draw={(g) => {
              iron(g, 2, 2, W, h);
              text(g, title, 2 + (W >> 1), 10, "D", { align: "center", shadow: "K" });
              rect(g, 5, head + 1, W - 6, 1, "K");
              rect(g, 5, head + 2, W - 6, 1, "c");
              lines(g, L, 2 + PAD, 2 + head + 7, "C");
            }}
          />
          <p className="px-sr">{say}</p>
        </Box>
        {([[go, onGo, "iron"], [stay, onStay, "gold"]] as const).map(([label, onTap, kind], i) => (
          <Tap key={label} className={`war-press ${kind === "gold" ? "btn-gold" : "way-back"}`} x={PAD + i * (each + 4)} y={foot} w={each} h={BUTTON} label={label} onTap={onTap}>
            <PixelCanvas w={each} h={BUTTON} deps={[label]} draw={(g) => button(g, 0, 0, each, BUTTON - 1, label.toUpperCase(), kind)} />
          </Tap>
        ))}
      </div>
    </div>
  );
}
