// ============================================================================
// Something of Grubbins' held up close: its picture, what it is, what it does,
// CLOSE and BUY. As tall as its words need.
// ============================================================================

import { button, nails, plate, rect, text, wrapText, type ButtonKind, type Ctx, type Ink } from "@/components/pixel/kit";
import { Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";

const PANEL_W = 183;
const TEXT_X = 62;

interface Props {
  name: string;
  /** The colour of its edge, and of the first of the facts. */
  ink: Ink;
  /** Its alcove, 48 by 46 from (8, 9). */
  picture: (g: Ctx) => void;
  facts: string[];
  desc: string;
  does: string[];
  buy: { label: string; say: string; kind: ButtonKind; coins?: string; disabled?: boolean; go: () => void };
  /** Repaint when any of these change. */
  deps: unknown[];
  k: number;
  onClose: () => void;
}
export function DetailPanel(p: Props) {
  const { ink, k, buy } = p;
  const side = PANEL_W - TEXT_X - 8;
  const name = wrapText(p.name, side, "bold");
  const facts = p.facts.filter(Boolean).flatMap((f) => wrapText(f, side));
  const desc = wrapText(p.desc, PANEL_W - 18);
  const does = p.does.map((e) => wrapText(e, PANEL_W - 28));
  const headH = Math.max(46, name.length * 10 + 3 + facts.length * 10);
  const descY = 9 + headH + 7;
  const doesY = descY + desc.length * 10 + 6;
  const buttonsY = doesY + does.reduce((n, l) => n + l.length * 10 + 2, 0) + 6;
  const h = buttonsY + 18 + 8;
  const buyW = PANEL_W - 16 - 58 - 5;
  return (
    <div className="shop-detail-overlay px-overlay" onClick={p.onClose}>
      <div
        className="px-panel" role="dialog" aria-label={`${p.name} details`} onClick={(e) => e.stopPropagation()}
        style={{ width: PANEL_W * k, height: h * k }}
      >
        <PixelCanvas
          w={PANEL_W} h={h} deps={[...p.deps, p.facts.join(), p.does.join()]}
          draw={(g) => {
            rect(g, 0, 0, PANEL_W, h, "k");
            rect(g, 1, 1, PANEL_W - 2, h - 2, ink);
            plate(g, 2, 2, PANEL_W - 4, h - 4, "a", "c", "K");
            nails(g, 6, 4, PANEL_W - 12, 12);
            p.picture(g);
            name.forEach((l, i) => text(g, l, TEXT_X, 11 + i * 10, "D", { face: "bold", shadow: "K" }));
            facts.forEach((l, i) => text(g, l, TEXT_X, 14 + (name.length + i) * 10, i === 0 ? ink : "B", { shadow: "K" }));
            desc.forEach((l, i) => text(g, l, 9, descY + i * 10, "C", { shadow: "K" }));
            let y = doesY;
            for (const l of does) {
              rect(g, 11, y + 2, 3, 3, "l");
              l.forEach((s, i) => text(g, s, 19, y + i * 10, "l", { shadow: "K" }));
              y += l.length * 10 + 2;
            }
          }}
        />
        <div className="px-sr">
          <p>{[p.name, ...p.facts.filter(Boolean)].join(". ")}</p>
          <p>{p.desc}</p>
          <ul>{p.does.map((e) => <li key={e}>{e}</li>)}</ul>
        </div>
        <Tap className="shop-detail-close" x={8} y={buttonsY} w={58} h={19} label="Close" onTap={p.onClose}>
          <PixelCanvas w={58} h={19} deps={[]} draw={(g) => button(g, 0, 0, 58, 18, "CLOSE", "iron")} />
        </Tap>
        <Tap className="shop-detail-buy" x={71} y={buttonsY} w={buyW} h={19} disabled={buy.disabled} label={buy.say} onTap={buy.go}>
          <PixelCanvas w={buyW} h={19} deps={[buy.label, buy.kind, buy.coins]} draw={(g) => button(g, 0, 0, buyW, 18, buy.label, buy.kind, buy.coins)} />
        </Tap>
      </div>
    </div>
  );
}
