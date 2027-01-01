// ============================================================================
// The first seal (meta/seals taleOwed): the player has carried it home without knowing what
// it is, and puts it down in front of the Archivist. He had not expected ever to see one again.
// A few lines of his, one tap each, and then the black book opens (data/sealStory FOUND).
// ============================================================================

import { useEffect, useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { button, ellipse, rect, wrapText } from "@/components/pixel/kit";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FOUND } from "@/data/sealStory";
import { prefersReducedMotion } from "@/utils/motion";
import { FPS, paintRoom, usePicture, useRoom } from "./art";
import { useClock, useMotion } from "./clock";
import { Overlay } from "./Overlay";
import { heading, LINE, lines } from "./panelArt";
import { Paper, usePage } from "./parts";
import { iron } from "./sheetArt";
import { ARCHIVIST } from "./sheets";
import { stud } from "./ui";

const W = 175;
const PAD = 8;
const IN = W - PAD * 2;
const BUTTON = 19;
/** As many lines as the longest of them takes: the panel never changes its height. */
const ROWS = Math.max(...FOUND.map((s) => wrapText(s, IN - 4).length));
const UNDER = 6 + 12 + ROWS * LINE + 5 + BUTTON + 6;
/** Him over his desk, and the stone on it in front of us. */
const SHOW = { x: PAD, y: 9, w: IN, most: 126, least: 84 };
const FROM = { x: ARCHIVIST.x + (ARCHIVIST.w >> 1) - (IN >> 1), y: ARCHIVIST.y - 2 };
/** It comes down hard: how long it takes, and how long the desk shakes after it. */
const DROPS = 0.24;
const SHAKES = 0.34;
/** A tap sooner than this after the last one was meant for that one. */
const AGAIN_MS = 300;

export function KeepSeal({ onDone }: { onDone: () => void }) {
  const [at, setAt] = useState(0);
  const since = useRef(0);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const show = Math.max(SHOW.least, Math.min(SHOW.most, page.rows - UNDER - SHOW.y - 8));
  const h = SHOW.y + show + UNDER;
  const talkY = SHOW.y + show + 6;
  const last = at === FOUND.length - 1;
  const says = last ? "OPEN THE BOOK" : "NEXT";

  useEffect(() => {
    since.current = performance.now();
    if (at) return;
    const t = window.setTimeout(() => playSfx("slam"), prefersReducedMotion() ? 0 : DROPS * 1000);
    return () => window.clearTimeout(t);
  }, [at]);
  const next = () => {
    const now = performance.now();
    if (now - since.current < AGAIN_MS) return;
    since.current = now;
    playSfx(last ? "uiOpen" : "uiTap");
    if (last) onDone();
    else setAt(at + 1);
  };

  return (
    // (A tap beside it is a tap on it: there is no way round him.)
    <Overlay pageRef={pageRef} className="seal-overlay" onClose={next}>
      <Paper w={W} h={h} page={page} label="The Archivist and the seal" onClose={next}>
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[at, h]}
            draw={(g) => {
              g.save();
              g.translate(1, 1);
              iron(g, 0, 0, W, h);
              rect(g, SHOW.x - 1, SHOW.y - 1, SHOW.w + 2, show + 2, "k");
              heading(g, "THE ARCHIVIST", PAD, talkY, IN);
              lines(g, wrapText(FOUND[at], IN - 4), PAD + 2, talkY + 12, "D");
              g.restore();
            }}
          />
          <p className="px-sr" aria-live="polite">{FOUND[at]}</p>
        </Box>
        <Desk rows={show} startled={at < 2} />
        <Tap className="seal-on" x={0} y={0} w={W} h={h} label={says.toLowerCase()} onTap={next}>{null}</Tap>
        <Box className="px-label" x={PAD} y={h - BUTTON - 6} w={IN} h={BUTTON}>
          <PixelCanvas w={IN} h={BUTTON} deps={[says]} draw={(g) => button(g, 0, 0, IN, BUTTON - 1, says, last ? "gold" : "iron")} />
        </Box>
      </Paper>
    </Overlay>
  );
}

/** Him, and the broken stone as it lands in front of him. */
function Desk({ rows, startled }: { rows: number; startled: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const room = useRoom("desk", IN);
  const him = usePicture("archivist");
  const seal = usePicture("seal_found");
  const { life, weather } = useMotion();
  const start = useRef<number | null>(null);
  useClock(
    ref, life ? 20 : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !room || !him || !seal) return;
      const a = life ? t - (start.current ??= t) : 99;
      const jolt = a > DROPS && a < DROPS + SHAKES ? (Math.floor(a * 20) % 2 ? 1 : -1) : 0;
      g.save();
      g.translate(0, jolt);
      paintRoom(g, "desk", room, { cols: SHOW.w, rows, mid: -FROM.x, top: FROM.y }, weather ? t : 0);
      const { x, y, w, h, frames } = ARCHIVIST;
      const f = Math.floor(t * FPS + 0.01) % frames;
      g.drawImage(him, (f % 8) * w, (f >> 3) * h, w, h, x - FROM.x, y - FROM.y, w, h);
      g.restore();
      // It lies nearer to us than he does, over the edge of his own book.
      const fall = a < DROPS ? Math.round((1 - (a / DROPS) ** 2) * -70) : 0;
      const top = rows - seal.height - 2;
      if (a >= DROPS) ellipse(g, SHOW.w >> 1, top + seal.height - 22, (seal.width >> 1) + 3, 24, "K", 2);
      g.drawImage(seal, (SHOW.w - seal.width) >> 1, top + fall);
      if (startled && a >= DROPS) stud(g, (SHOW.w >> 1) + 25, 12, "!");
    },
    [room, him, seal, rows, startled, life, weather]
  );
  return <Box className="px-label" x={SHOW.x} y={SHOW.y} w={SHOW.w} h={rows}><canvas ref={ref} width={SHOW.w} height={rows} className="px-canvas" aria-hidden /></Box>;
}
