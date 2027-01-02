// ============================================================================
// Somebody speaks in a scripted scene (hooks/TalkScene): a bubble over whoever
// it is, or under them where there is no room above. It waits for the player as
// the Fallen King does (WarKing): a tap ends the writing, the next one leads on.
// What is only said, at the fire, waits for nobody.
// ============================================================================

import { useEffect, useRef, useState } from "react";
import { fieldTransform } from "@/utils/constants";
import { getUnitDef } from "@/data/units";
import type { Talk } from "@/hooks/TalkScene";
import { rect, text, textWidth, wrapText } from "@/components/pixel/kit";
import { Box } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { useSize } from "./parts";
import { bubble, TAIL } from "./WarKing";
import type { Sides } from "./fit";

const WIDE = 176;
const PAD = 8;
const HEAD = 19;
const LINE = 10;
const LETTERS = 2;
const EVERY_MS = 30;
/** From the feet of somebody to over the head, and to under the feet, on the field. */
const OVER = 40;
const UNDER = 10;
/** What the top of the screen is kept free for: the bar there, where there is one. */
const TOP = 22;

interface Props extends Talk {
  waits: boolean;
  /** On a computer, the panels at the arena's sides. */
  sides: Sides | null;
  bufW: number;
  bufH: number;
  onNext: () => void;
}
export function WarTalk({ who, says, at, under, high = OVER, waits, sides, bufW, bufH, onNext }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const timer = window.setInterval(() => setShown((n) => {
      if (n + LETTERS >= says.length) clearInterval(timer);
      return Math.min(says.length, n + LETTERS);
    }), EVERY_MS);
    return () => clearInterval(timer);
  }, [says]);
  const all = shown >= says.length;
  const since = useRef(performance.now());
  const go = () => {
    if (!waits || performance.now() - since.current < 250) return;
    since.current = performance.now() - 100;
    if (!all) setShown(says.length);
    else onNext();
  };

  const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
  const px = (x: number) => ((offsetX + x * scale) / bufW) * view;
  const py = (y: number) => ((offsetY + y * scale) / bufH) * rows;
  const [lo, hi] = sides ? [sides.left + 4, sides.right - 4] : [5, view - 5];
  const lines = wrapText(says, Math.min(WIDE, hi - lo) - PAD * 2);
  const { name } = getUnitDef(who);
  // (No wider than what is said: whoever it is said to stands right there.)
  const w = Math.max(textWidth(name) + PAD * 2 + 20, ...lines.map((l) => textWidth(l) + PAD * 2 + (lines.length < 2 && waits ? 10 : 0)));
  const h = HEAD + lines.length * LINE + (waits ? 12 : 4);
  const mouth = Math.round(px(at.x));
  const x = Math.round(Math.min(hi - w, Math.max(lo, mouth - w / 2)));
  const above = Math.round(py(at.y - high)) - TAIL - h;
  const over = !under && above >= (sides ? 2 : TOP);
  const y = over ? above : Math.round(py(at.y + UNDER)) + TAIL;
  const tail = Math.min(w - 14, Math.max(14, mouth - x));

  let left = shown;
  const written = lines.map((l) => {
    const part = l.slice(0, Math.max(0, left));
    left -= l.length + 1;
    return part;
  });
  return (
    <div className={waits ? "war-king waits" : "war-king"} ref={ref} onClick={go} role={waits ? "dialog" : "status"} aria-label={name}>
      {view > 0 && (
        <Box className="px-label" x={x - TAIL} y={y - TAIL} w={w + TAIL * 2} h={h + TAIL * 2}>
          <PixelCanvas
            w={w + TAIL * 2} h={h + TAIL * 2} deps={[w, h, over, tail, shown]}
            draw={(g) => {
              g.save();
              g.translate(TAIL, TAIL);
              bubble(g, w, h, over ? "down" : "up", tail);
              text(g, name, PAD, 6, "E", { shadow: "K" });
              written.forEach((l, i) => text(g, l, PAD, HEAD + i * LINE, "D", { shadow: "K" }));
              g.restore();
            }}
          />
        </Box>
      )}
      {waits && all && (
        <Box className="px-label war-blink" x={x + w - 15} y={y + h - 9} w={9} h={6}>
          <PixelCanvas w={9} h={6} deps={[]} draw={(g) => [9, 7, 5, 3, 1].forEach((n, i) => rect(g, i, i, n, 1, i ? "E" : "F"))} />
        </Box>
      )}
      <span className="px-sr" aria-live="polite">{says}</span>
      {waits && <button type="button" className="px-sr" autoFocus aria-label="Go on" />}
    </div>
  );
}
