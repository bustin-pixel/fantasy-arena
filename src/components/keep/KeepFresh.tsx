// ============================================================================
// Everybody starts afresh once (state/persistence BEFORE): a player who had a save from before
// is told why, over Home and before anything else there. Only its button puts it away, so a
// stray tap cannot; until then it comes back with every visit.
// ============================================================================

import { useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { button } from "@/components/pixel/kit";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { freshStartTold, freshStartUntold } from "@/state/persistence";
import { FRESH, freshPlan } from "./freshPlan";
import { Overlay } from "./Overlay";
import { heading, lines } from "./panelArt";
import { Paper, usePage } from "./parts";
import { iron } from "./sheetArt";

const { w: W, pad: PAD } = FRESH;
const IN = W - PAD * 2;
const stay = () => {};

export function KeepFresh() {
  const [owed, setOwed] = useState(freshStartUntold);
  return owed ? <Plate onDone={() => { playSfx("uiClose"); freshStartTold(); setOwed(false); }} /> : null;
}

function Plate({ onDone }: { onDone: () => void }) {
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const { paras, actY, h } = freshPlan();
  return (
    <Overlay pageRef={pageRef} className="fresh-overlay" onClose={stay}>
      <Paper w={W} h={h} page={page} label="A fresh start" onClose={stay}>
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[h]}
            draw={(g) => {
              g.save();
              g.translate(1, 1);
              iron(g, 0, 0, W, h);
              heading(g, FRESH.title, PAD, 9, IN);
              for (const p of paras) lines(g, p.L, PAD + 2, p.y, "D");
              g.restore();
            }}
          />
          <p className="px-sr">{FRESH.words.join(" ")}</p>
        </Box>
        <Tap className="keep-act fresh-done" x={PAD} y={actY} w={IN} h={FRESH.button} label="Begin" onTap={onDone}>
          <PixelCanvas w={IN} h={FRESH.button} deps={[]} draw={(g) => button(g, 0, 0, IN, FRESH.button - 1, FRESH.act, "gold")} />
        </Tap>
      </Paper>
    </Overlay>
  );
}
