// ============================================================================
// The Fallen King talks (data/kingStory): a bubble beside his head, or on a
// phone, where there is no room beside the throne, under it. When he hangs on
// the edge of the hole the throne is empty, and on a phone it is over him. His
// story waits for the player: a tap ends the writing, the next one turns to what
// he says next. One line on its own waits for nobody.
// ============================================================================

import { useEffect, useRef, useState } from "react";
import { FIELD_WIDTH, fieldTransform } from "@/utils/constants";
import { prefersReducedMotion } from "@/utils/motion";
import { playSfx } from "@/audio/sfx";
import { CHAIN_BREAKS, CHAIN_PULLS } from "@/data/kingStory";
import { rect, text, wrapText, type Ctx } from "@/components/pixel/kit";
import { Box } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { useSize } from "./parts";
import type { Hold } from "@/engine/KingClings";
import type { Sides } from "./fit";

/** On the field: how high his mouth is, how far his throne reaches to either side, and where there is room under it, or over him. */
const THRONE = 98;
type Spot = { mouth: number } & ({ under: number } | { over: number });
const SPOTS: Record<"throne" | Hold, Spot> = {
  throne: { mouth: 94, under: 244 },
  edge: { mouth: 264, over: 212 },
  tips: { mouth: 297, over: 246 },
};
const BESIDE = { least: 118, most: 190 };
const BELOW_W = 184;
const PAD = 8;
const HEAD = 19;
const LINE = 10;
/** How long the point of the bubble is. */
const TAIL = 9;
const LETTERS = 2;
const EVERY_MS = 34;

interface Props {
  says: readonly string[];
  /** Where he is. */
  on: keyof typeof SPOTS;
  /** He waits to be heard out. */
  waits: boolean;
  /** On a computer, the panels at the arena's sides. */
  sides: Sides | null;
  bufW: number;
  bufH: number;
  onHeard: () => void;
}
export function WarKing({ says, on, waits, sides, bufW, bufH, onHeard }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const [at, setAt] = useState(0);
  const say = says[at] ?? "";
  const [shown, setShown] = useState(() => (prefersReducedMotion() ? say.length : 0));
  useEffect(() => {
    playSfx("kingSpeaks");
    if (say === CHAIN_PULLS) playSfx("chainsHaul");
    if (say === CHAIN_BREAKS) playSfx("chainBreaks");
    if (prefersReducedMotion()) return setShown(say.length);
    setShown(0);
    const timer = window.setInterval(() => setShown((n) => {
      if (n + LETTERS >= say.length) clearInterval(timer);
      return Math.min(say.length, n + LETTERS);
    }), EVERY_MS);
    return () => clearInterval(timer);
  }, [say]);
  const all = shown >= say.length;
  // (Whoever was still tapping the count along has not read anything yet.)
  const since = useRef(performance.now());
  const go = () => {
    if (!waits || performance.now() - since.current < 350) return;
    since.current = performance.now() - 200;
    if (!all) setShown(say.length);
    else if (at + 1 < says.length) setAt(at + 1);
    else onHeard();
  };

  const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
  const px = (x: number) => ((offsetX + x * scale) / bufW) * view;
  const py = (y: number) => ((offsetY + y * scale) / bufH) * rows;
  const from = Math.ceil(px(FIELD_WIDTH / 2 + THRONE)) + TAIL;
  const room = (sides ? sides.right : view) - 5 - from;
  const beside = room >= BESIDE.least;
  const w = beside ? Math.min(BESIDE.most, room) : Math.min(BELOW_W, view - 10);
  const lines = wrapText(say, w - PAD * 2);
  const h = HEAD + lines.length * LINE + (waits ? 12 : 4);
  const x = beside ? from : Math.round((view - w) / 2);
  const spot = SPOTS[on];
  const low = "over" in spot;
  // (Beside the hole it keeps off the floor, where the band stands.)
  const y = Math.max(4, Math.round(beside ? py(spot.mouth) - (low ? h - 12 : 20) : low ? py(spot.over) - TAIL - h : py(spot.under) + TAIL));
  const tail = beside ? { x: 0, y: Math.round(py(spot.mouth)) - y } : { x: Math.round(px(FIELD_WIDTH / 2)) - x, y: 0 };

  let left = shown;
  const written = lines.map((l) => {
    const part = l.slice(0, Math.max(0, left));
    left -= l.length + 1;
    return part;
  });
  return (
    <div className={waits ? "war-king waits" : "war-king"} ref={ref} onClick={go} role={waits ? "dialog" : "status"} aria-label="The Fallen King">
      <Box className="px-label" key={at} x={x - TAIL} y={y - TAIL} w={w + TAIL * 2} h={h + TAIL * 2}>
        <PixelCanvas
          w={w + TAIL * 2} h={h + TAIL * 2} deps={[w, h, tail.x, tail.y, shown]}
          draw={(g) => {
            g.save();
            g.translate(TAIL, TAIL);
            bubble(g, w, h, beside ? "left" : low ? "down" : "up", beside ? tail.y : tail.x);
            text(g, "The Fallen King", PAD, 6, "E", { shadow: "K" });
            written.forEach((l, i) => text(g, l, PAD, HEAD + i * LINE, "D", { shadow: "K" }));
            g.restore();
          }}
        />
      </Box>
      {waits && all && (
        <Box className="px-label war-blink" x={x + w - 15} y={y + h - 9} w={9} h={6}>
          <PixelCanvas w={9} h={6} deps={[]} draw={(g) => [9, 7, 5, 3, 1].forEach((n, i) => rect(g, i, i, n, 1, i ? "E" : "F"))} />
        </Box>
      )}
      <span className="px-sr" aria-live="polite">{say}</span>
      {waits && <button type="button" className="px-sr" autoFocus aria-label="Go on" />}
    </div>
  );
}

/** Dark iron with an edge that glows, and a point towards whoever talks. */
function bubble(g: Ctx, w: number, h: number, to: "left" | "up" | "down", at: number): void {
  const layer = (out: number, ink: "K" | "f" | "k") => {
    rect(g, 2 - out, -out, w - 4 + out * 2, h + out * 2, ink);
    rect(g, 1 - out, 1 - out, w - 2 + out * 2, h - 2 + out * 2, ink);
    rect(g, -out, 2 - out, w + out * 2, h - 4 + out * 2, ink);
    // (The inside of the point begins inside the bubble: no line between the two.)
    for (let i = out < 0 ? -1 : 0; i < TAIL + out - 1; i++) {
      const n = Math.max(1, Math.round(((TAIL - 1 - i) * 6) / TAIL) + out);
      if (to === "left") rect(g, -i - 1, at - n + 1, 1, n * 2 - 1, ink);
      else rect(g, at - n + 1, to === "up" ? -i - 1 : h + i, n * 2 - 1, 1, ink);
    }
  };
  layer(1, "K");
  layer(0, "f");
  layer(-1, "k");
  rect(g, 3, 2, w - 6, 1, "1");
  rect(g, 8, 15, w - 16, 1, "o");
}
