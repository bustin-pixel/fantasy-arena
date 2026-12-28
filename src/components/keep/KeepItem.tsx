// ============================================================================
// A piece's own page out of Arms & Relics: what it is, how it climbs from
// Uncommon one star to Legendary three, where it drops, how many are in the bag.
// A piece never found is a dark shape without a name, and each quality keeps its
// numbers until the player has held one that good (the user, 2026-12-28).
// ============================================================================

import { useContext, useEffect, useRef, type CSSProperties } from "react";
import { createPortal } from "react-dom";
import { itemLadder, SLOT_LABEL } from "@/components/compendium/itemLadder";
import { usePieces, veiledPiece } from "@/components/forge/art";
import { darkFrame, icon, RARITY_INK, rect, text, textWidth, wrapText } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { getDungeon } from "@/data/dungeons";
import { ITEM_LINES, makeItemKey } from "@/data/items";
import type { PlayerSave } from "@/state/persistence";
import { Scroll } from "./Overlay";
import { boxed, frame, LINE, lines, MARK } from "./panelArt";
import { KeepScale, usePage } from "./parts";

const W = 186;
const IN = W - 22;
/** Where a step's gains start: past the longest quality's name and three stars. */
const LABEL = 9 + textWidth("Legendary", "narrow") + 3 * 6 + 4;

export function KeepItem({ lineId, save, onClose }: { lineId: string; save: PlayerSave; onClose: () => void }) {
  const k = useContext(KeepScale);
  const ref = useRef<HTMLDivElement>(null);
  const page = usePage(ref);
  const pieces = usePieces();
  const line = ITEM_LINES[lineId];
  const { ladder, owned, best } = itemLadder(lineId, save);

  const called = best ? line.name : "???";
  const name = wrapText(called, IN - 62);
  const from = line.dungeonId ? wrapText(`Signature of ${getDungeon(line.dungeonId).name}`, IN - 50) : [];
  // Nothing about a piece before it is found, and of each quality only once it was held.
  const said = best ? line.desc : "Find one to see what it does.";
  const desc = wrapText(said, IN);
  const steps = ladder.map((s) => ({ ...s, L: s.known ? s.lines.flatMap((l) => wrapText(l, IN - LABEL - 4)) : ["???"] }));
  const note = wrapText([
    line.dungeonId ? `Drops only from ${getDungeon(line.dungeonId).name}\u2019s boss chest${best ? "; its signature effect awakens at legendary" : ""}.` : "",
    best && best !== "legendary" ? "A better one shows what it does once you have had it." : "",
  ].filter(Boolean).join(" "), IN);
  const at = { head: 4, desc: 0, ladder: 0, note: 0, owned: 0 };
  at.desc = at.head + Math.max(46, (name.length + from.length + 1) * LINE + 8) + 4;
  at.ladder = at.desc + desc.length * LINE + 6;
  const ladderH = steps.reduce((n, s) => n + s.L.length * LINE + 5, 1);
  at.note = at.ladder + ladderH + 6;
  at.owned = at.note + (note.length ? note.length * LINE + 5 : 0);
  const tall = at.owned + LINE + 4;
  const h = Math.min(page.rows - 8, tall + 12);
  const have = owned > 0 ? `In your bag: \u00d7${owned}` : best ? "None in your bag now" : "Not yet found";

  useEffect(() => {
    ref.current?.focus();
  }, []);
  // Its taps end here: it opens over the book, and a tap beside it goes back to
  // the open page, not further.
  return createPortal(
    <div
      className="screen px-screen keep-page keep-over keep-item" style={{ "--u": `${k}px` } as CSSProperties}
      onClick={(e) => {
        e.stopPropagation();
        onClose();
      }}
      onPointerDown={(e) => e.stopPropagation()}
    >
      <div className="keep-over-page" ref={ref} tabIndex={-1}>
        <div className="px-box detail-modal" role="dialog" aria-label={best ? line.name : "A piece not found yet"} style={boxStyle({ x: (page.view - W) >> 1, y: (page.rows - h) >> 1, w: W, h })} onClick={(e) => e.stopPropagation()}>
          <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
            <PixelCanvas w={W + 2} h={h + 2} deps={[h]} draw={(g) => frame(g, 1, 1, W, h, "legendary")} />
          </Box>
          <Tap className="detail-close" x={W - 18} y={5} w={13} h={13} label="Close" onTap={onClose}>
            <PixelCanvas w={13} h={13} deps={[]} draw={(g) => icon(g, MARK.close, 3, 3)} />
          </Tap>
          <Scroll x={9} y={6} w={IN + 8} h={h - 12} tall={tall} from={lineId}>
            <Box className="px-label" x={2} y={0} w={IN} h={tall}>
              <PixelCanvas
                w={IN} h={tall} deps={[lineId, best, have, pieces]}
                draw={(g) => {
                  if (best) boxed(g, pieces, makeItemKey(lineId, best, 1), 0, at.head, 42, 46, 39, "full");
                  else {
                    darkFrame(g, 0, at.head, 42, 46);
                    veiledPiece(g, pieces, lineId, 21, at.head + 39);
                  }
                  lines(g, name, 49, at.head + 3, best ? RARITY_INK[best].c : "B");
                  const y = at.head + 6 + name.length * LINE;
                  text(g, SLOT_LABEL[line.slot], 49, y, "D", { shadow: "K" });
                  lines(g, from, 49, y + LINE, "v");
                  lines(g, desc, 0, at.desc, "C");
                  lines(g, note, 0, at.note, "B");
                  text(g, have, IN >> 1, at.owned, owned > 0 ? "l" : "5", { align: "center", shadow: "K" });
                }}
              />
              <p className="px-sr">{[best ? called : "Not found yet", SLOT_LABEL[line.slot], ...from, said, ...note, have].join(". ")}</p>
            </Box>
            <Box className="item-pane-ladder" x={2} y={at.ladder} w={IN} h={ladderH}>
              <PixelCanvas
                w={IN} h={ladderH} deps={[lineId, best]}
                draw={(g) => {
                  let y = 0;
                  for (const s of steps) {
                    const { c, d } = s.known ? RARITY_INK[s.quality] : DIM;
                    const sh = s.L.length * LINE + 4;
                    rect(g, 0, y, IN, sh, "k");
                    rect(g, 1, y + 1, IN - 2, sh - 2, "1");
                    rect(g, 1, y + 1, 2, sh - 2, c);
                    rect(g, 1, y + sh - 2, IN - 2, 1, d);
                    const w = text(g, s.name, 7, y + 3, c, { face: "narrow", shadow: "K" });
                    STARLET.forEach((r, j) => [...r].forEach((ch, i) => {
                      if (ch === "#") for (let n = 0; n < s.star; n++) rect(g, 9 + w + n * 6 + i, y + 4 + j, 1, 1, s.known ? "H" : "4");
                    }));
                    lines(g, s.L, LABEL, y + 3, s.known ? "D" : "5");
                    y += sh + 1;
                  }
                }}
              />
              <ul className="px-sr">{steps.map((s) => <li key={`${s.name}${s.star}`}>{`${s.name}, ${s.star} ${s.star > 1 ? "stars" : "star"}: ${s.known ? s.lines.join(", ") : "not found yet"}`}</li>)}</ul>
            </Box>
          </Scroll>
        </div>
      </div>
    </div>,
    document.body
  );
}
/** A quality nobody has shown the player yet. */
const DIM = { c: "5", d: "3" } as const;
const STARLET = ["..#..", "#####", ".###.", ".#.#."];
