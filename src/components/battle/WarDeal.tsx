// ============================================================================
// What the Chained Giant offers (engine/Deal): one of the band pays with half its
// life, or he heals. Nothing moves until one of the two is tapped. The window
// hangs low, so that he can be seen leaning over it.
// ============================================================================

import { useRef } from "react";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { icon, rarityFrame, rect, text, wrapText, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { LINE, lines } from "@/components/keep/panelArt";
import { iron } from "@/components/keep/sheetArt";
import { drawFace } from "@/components/keep/sprites";
import { wornRarity } from "@/assets/wardrobe";
import { useSize } from "./parts";

export interface DealShown {
  /** Who would pay, with half of its life. */
  defId: string;
  /** Per cent of his life that he would win back. */
  heals: number;
}

const W = 176;
const PAD = 9;
const HEAD = 34;
const BOX = 24;
const CARD_W = (W - PAD * 2 - 6) >> 1;
/** Rows of a card over what it says. */
const SAYS = 43;

interface Props {
  deal: DealShown;
  onAnswer: (answer: "blood" | "heal") => void;
}
export function WarDeal({ deal, onAnswer }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const epoch = useSpriteEpoch();
  const name = getUnitDef(deal.defId).name;
  const says = [
    { id: "blood", head: "Pay in blood", say: `${name} fights on with half its life.` },
    { id: "heal", head: "Refuse", say: `He wins back ${deal.heals}% of his life.` },
  ] as const;
  const card = SAYS + LINE * Math.max(...says.map((s) => wrapText(s.say, CARD_W - 8).length)) + 4;
  const h = HEAD + card + PAD;
  return (
    <div className="war-cover war-deal" ref={ref}>
      <div className="px-box war-panel war-ask" style={boxStyle({ x: (view - W) >> 1, y: Math.max(4, Math.round(rows * 0.94) - h), w: W, h })} role="alertdialog" aria-label="The Deal">
        <Box className="px-label" x={-2} y={-2} w={W + 4} h={h + 4}>
          <PixelCanvas
            w={W + 4} h={h + 4} deps={[h]}
            draw={(g) => {
              iron(g, 2, 2, W, h);
              text(g, "The Deal", 2 + (W >> 1), 9, "E", { align: "center", shadow: "K" });
              text(g, "\"One of us will bleed.\"", 2 + (W >> 1), 20, "C", { align: "center", shadow: "K" });
              rect(g, 5, HEAD - 3, W - 6, 1, "K");
              rect(g, 5, HEAD - 2, W - 6, 1, "c");
            }}
          />
        </Box>
        {says.map(({ id, head, say }, i) => (
          <Tap key={id} className="war-press" x={PAD + i * (CARD_W + 6)} y={HEAD} w={CARD_W} h={card} label={`${head}: ${say}`} onTap={() => onAnswer(id)}>
            <PixelCanvas
              w={CARD_W} h={card} deps={[say, epoch, card]}
              draw={(g) => {
                slate(g, CARD_W, card);
                const x = (CARD_W - BOX) >> 1;
                if (id === "blood") {
                  rarityFrame(g, x, 5, BOX, BOX, wornRarity(deal.defId));
                  drawFace(g, deal.defId, x + 2, 7, BOX - 4);
                } else icon(g, HEART, x + 1, 7);
                text(g, head, CARD_W >> 1, 32, "F", { align: "center", shadow: "K" });
                wrapText(say, CARD_W - 8).forEach((l, n) => text(g, l, CARD_W >> 1, SAYS + n * LINE, "C", { align: "center" }));
              }}
            />
          </Tap>
        ))}
      </div>
    </div>
  );
}

/** His: black round the edges, and burning. */
const HEART = [
  "...kkkkk.....kkkkk...",
  "..kpqqqpk...kpqqqpk..",
  ".kpqQfQqpk.kpqQQqqpk.",
  "kpqQfEfQqpkpqQfQQqqpk",
  "kqQfEFEfQqpqQfEfQQqpk",
  "kqQfEFFEfQqQfEfQQqqpk",
  "kqQQfEFFEfQQQfQQQqqpk",
  "kpqQQfEFFEfQQQQQqqppk",
  "kpqqQQfEFFEfQQQqqqppk",
  ".kpqqQQfEFEfQQqqqppk.",
  "..kpqqQQfEFEfqqqppk..",
  "...kpqqQQfEEfqqppk...",
  "....kpqqQQfEfqppk....",
  ".....kpqqQQffppk.....",
  "......kpqqQfppk......",
  ".......kpqqppk.......",
  "........kpppk........",
  ".........kpk.........",
  "..........k..........",
] as const;

/** A raised stone to press. */
function slate(g: Ctx, w: number, h: number): void {
  rect(g, 0, 0, w, h, "K");
  rect(g, 1, 1, w - 2, h - 3, "3");
  rect(g, 1, 1, w - 2, 1, "5");
  rect(g, 1, 1, 1, h - 3, "4");
  rect(g, 1, h - 3, w - 2, 1, "2");
}
