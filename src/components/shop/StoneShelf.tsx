// ============================================================================
// Grubbins' XP Stones: a shelf of their own under the day's, always full. Four
// upright cards side by side on a phone, so their sizes stand in a row; lying
// ones like the shelf's in a wide window. ShopScreen owns the buying.
// ============================================================================

import { icon, ICONS, plate, text, textWidth, type Ctx } from "@/components/pixel/kit";
import { amount, Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { tag } from "@/components/keep/panelArt";
import { XP_STONES, type StoneId } from "@/meta/economy";
import { STONE_ORDER, stoneLevel, stoneWords } from "@/meta/stones";
import type { PlayerSave } from "@/state/persistence";
import { DetailPanel } from "./DetailPanel";
import { cardName } from "./goods";
import { spread } from "./layout";
import { stoneBox, stoneGives, stoneInk, useStoneArt, type StoneArt } from "./stones";

export const STONE_NOTE = "They bring your other units up.";

interface Props {
  save: PlayerSave;
  /** The section's first column and width, and its rows: the heading's, the cards'. */
  x: number;
  w: number;
  y: number;
  cardsY: number;
  /** Lying cards. */
  wide: boolean;
  onInspect: (id: StoneId) => void;
}
export function StoneShelf({ save, x, w, y, cardsY, wide, onInspect }: Props) {
  const art = useStoneArt();
  const cards = spread(STONE_ORDER.length, w - 6, 1, wide ? 94 : 45);
  const h = wide ? 44 : 64;
  return (
    <>
      <Box className="px-label" x={x} y={y} w={w} h={24}>
        <PixelCanvas w={w} h={24} deps={[]} draw={(g) => {
          text(g, "XP STONES", 5, 4, "H", { face: "bold", shadow: "k" });
          text(g, STONE_NOTE, 5, 15, "B", { shadow: "k" });
        }} />
        <h2 className="px-sr">XP Stones</h2>
        <p className="px-sr">{STONE_NOTE}</p>
      </Box>
      <Box className="shop-stones" x={x + 3} y={cardsY} w={w - 6} h={h}>
        {STONE_ORDER.map((id, i) => {
          const { name, price } = XP_STONES[id];
          const own = save.stones[id] ?? 0;
          const cant = save.gold < price;
          return (
            <Tap key={id} className="shop-stone" x={cards.at(i)} y={0} w={cards.w} h={h} label={`View ${name}, ${price} gold${own ? `, ${own} owned` : ""}`} onTap={() => onInspect(id)}>
              <PixelCanvas w={cards.w} h={h} deps={[art, own, cant]} draw={(g) => (wide ? lying : upright)(g, cards.w, art, id, own, cant)} />
            </Tap>
          );
        })}
      </Box>
    </>
  );
}

function priceAt(g: Ctx, id: StoneId, x: number, y: number, cant: boolean): void {
  icon(g, ICONS.gold, x, y - 1);
  text(g, amount(XP_STONES[id].price), x + 11, y, cant ? "Q" : "H", { shadow: "k" });
}
function owned(g: Ctx, right: number, y: number, n: number): void {
  if (n > 0) tag(g, right - textWidth(`x${n}`, "narrow") - 6, y, `x${n}`, "a", "c", "D");
}
function upright(g: Ctx, w: number, art: StoneArt | null, id: StoneId, own: number, cant: boolean): void {
  plate(g, 0, 0, w, 64, "a", "c", "K");
  stoneBox(g, art, id, 2, 2, w - 4, 40, 34);
  owned(g, w - 3, 3, own);
  text(g, stoneGives(id, true), w >> 1, 44, stoneInk(id).c, { align: "center", shadow: "K" });
  priceAt(g, id, (w - 11 - textWidth(amount(XP_STONES[id].price))) >> 1, 54, cant);
}
function lying(g: Ctx, w: number, art: StoneArt | null, id: StoneId, own: number, cant: boolean): void {
  plate(g, 0, 0, w, 44, "a", "c", "K");
  stoneBox(g, art, id, 3, 3, 40, 38, 33);
  owned(g, 42, 4, own);
  const { lines, face } = cardName(XP_STONES[id].name, w - 47);
  const x = Math.min(46, w - 2 - Math.max(...lines.map((l) => textWidth(l, face))));
  lines.forEach((l, i) => text(g, l, x, 5 + i * 9, "D", { face, shadow: "K" }));
  text(g, stoneGives(id), x, 24, stoneInk(id).c, { shadow: "K" });
  priceAt(g, id, x, 33, cant);
}

/** One of them up close. It stays open after a sale: they are bought by the handful. */
export function StoneDetails({ save, id, k, onClose, onBuy }: { save: PlayerSave; id: StoneId; k: number; onClose: () => void; onBuy: (id: StoneId) => void }) {
  const art = useStoneArt();
  const { name, price } = XP_STONES[id];
  const own = save.stones[id] ?? 0;
  const { lore, does } = stoneWords(id, stoneLevel(save.unitXp));
  return (
    <DetailPanel
      name={name} ink={stoneInk(id).c} k={k} onClose={onClose} deps={[art]}
      picture={(g) => stoneBox(g, art, id, 8, 9, 48, 46, 39)}
      facts={[stoneGives(id), own > 0 ? `Owned \u00d7${own}` : "Not owned yet"]} desc={lore} does={does}
      buy={{ label: "BUY", say: `Buy for ${price} gold`, kind: save.gold < price ? "off" : "gold", coins: amount(price), go: () => onBuy(id) }}
    />
  );
}
