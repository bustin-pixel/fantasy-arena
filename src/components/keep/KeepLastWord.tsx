// ============================================================================
// The last boss of a difficulty is dead, and the end of the story is read: the Archivist has
// the last word, and with it the next round of the quest begins (meta/seals endRound).
// ============================================================================

import { useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { LAST_WORD } from "@/data/sealStory";
import { useGameState } from "@/state/GameStateContext";
import { button, rect, wrapText } from "@/components/pixel/kit";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, paintRoom, usePicture, useRoom } from "./art";
import { useClock, useMotion } from "./clock";
import { Overlay } from "./Overlay";
import { heading, LINE, lines } from "./panelArt";
import { Paper, usePage } from "./parts";
import { iron } from "./sheetArt";
import { ARCHIVIST } from "./sheets";

const W = 175;
const PAD = 8;
const IN = W - PAD * 2;
/** The window onto him: a piece of his own room, from this column and row of it on. */
const SHOW = { x: PAD, y: 9, w: IN, h: 84 };
const FROM = { x: ARCHIVIST.x + (ARCHIVIST.w >> 1) - (IN >> 1), y: ARCHIVIST.y - 1 };
const TALK_Y = SHOW.y + SHOW.h + 6;
const BUTTON = 19;

export function KeepLastWord({ onClose }: { onClose: () => void }) {
  const { save, endRound } = useGameState();
  const [words] = useState(() => LAST_WORD[save.seals.round]);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const L = wrapText(words, IN - 4);
  const wordsY = TALK_Y + 12;
  const actY = wordsY + L.length * LINE + 6;
  const h = actY + BUTTON + 6;
  const done = () => {
    playSfx("uiClose");
    endRound();
    onClose();
  };
  return (
    <Overlay pageRef={pageRef} className="word-overlay" onClose={done}>
      <Paper w={W} h={h} page={page} label="The Archivist" onClose={done}>
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[words, h]}
            draw={(g) => {
              g.save();
              g.translate(1, 1);
              iron(g, 0, 0, W, h);
              rect(g, SHOW.x - 1, SHOW.y - 1, SHOW.w + 2, SHOW.h + 2, "k");
              heading(g, "THE ARCHIVIST", PAD, TALK_Y, IN);
              lines(g, L, PAD + 2, wordsY, "D");
              g.restore();
            }}
          />
          <p className="px-sr">{words}</p>
        </Box>
        <Him />
        <Tap className="keep-act word-done" x={PAD} y={actY} w={IN} h={BUTTON} label="Done" onTap={done}>
          <PixelCanvas w={IN} h={BUTTON} deps={[]} draw={(g) => button(g, 0, 0, IN, BUTTON - 1, "DONE", "gold")} />
        </Tap>
      </Paper>
    </Overlay>
  );
}

/** Him at his desk. */
function Him() {
  const ref = useRef<HTMLCanvasElement>(null);
  const room = useRoom("desk", IN);
  const him = usePicture("archivist");
  const { life, weather } = useMotion();
  useClock(
    ref, life ? FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !room || !him) return;
      paintRoom(g, "desk", room, { cols: SHOW.w, rows: SHOW.h, mid: -FROM.x, top: FROM.y }, weather ? t : 0);
      const { x, y, w, h, frames } = ARCHIVIST;
      const f = Math.floor(t * FPS + 0.01) % frames;
      g.drawImage(him, (f % 8) * w, (f >> 3) * h, w, h, x - FROM.x, y - FROM.y, w, h);
    },
    [room, him, weather]
  );
  return <Box className="px-label" {...SHOW}><canvas ref={ref} width={SHOW.w} height={SHOW.h} className="px-canvas" aria-hidden /></Box>;
}
