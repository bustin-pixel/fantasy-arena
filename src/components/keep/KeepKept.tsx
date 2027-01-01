// ============================================================================
// The chest of the King's Hand: what he took from every warband that came for the ninth
// seal, and the player takes one piece of it, Legendary, one star (meta/seals takeLoot). The
// open chest before the gate, the card's words, and everything in it, by slot; then the
// piece in its light. It comes up where he fell, or on Home while the chest stands there.
// ============================================================================

import { useRef, useState } from "react";
import { playStinger } from "@/audio/music";
import { playSfx } from "@/audio/sfx";
import { ITEM_LINES, ITEM_SLOTS, makeItemKey, parseItemKey, type ItemKey } from "@/data/items";
import { CHEST_FOOT, CHEST_X, drawPixelChest, OPEN_AT } from "@/assets/chestPixels";
import { LOOT, LOOT_TAKEN } from "@/data/sealStory";
import { useGameState } from "@/state/GameStateContext";
import type { ItemSlot } from "@/types";
import { usePieces } from "@/components/forge/art";
import { button, dim, ellipse, rect, stars, text, textWidth, wrapText, type ButtonKind } from "@/components/pixel/kit";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, paintRoom, useRoom } from "./art";
import { useClock, useMotion } from "./clock";
import { Overlay } from "./Overlay";
import { boxed, heading, LINE, lines } from "./panelArt";
import { Paper, usePage } from "./parts";
import { PieceList, pieceRows } from "./PieceList";
import { iron } from "./sheetArt";
import { AT_THE_GATE } from "./stranger";

const W = 175;
const PAD = 8;
const IN = W - PAD * 2;
/** The window onto it: a piece of Home's own picture, the chest where he stood in it. */
const SHOW = { x: PAD, y: 9, w: IN, h: 84 };
const STANDS = { x: IN >> 1, y: 76 };
const TALK_Y = SHOW.y + SHOW.h + 6;
const BUTTON = 19;
const TABS = { h: 16, gap: 3 };
const TAB_SAYS: Record<ItemSlot, string> = { weapon: "WEAPONS", armor: "ARMOR", trinket: "TRINKETS" };
const STOCK = Object.fromEntries(ITEM_SLOTS.map((slot) => [slot, Object.values(ITEM_LINES).filter((l) => l.slot === slot).map((l) => makeItemKey(l.id, "legendary", 1))])) as Record<ItemSlot, ItemKey[]>;

export function KeepKept({ onClose }: { onClose: () => void }) {
  const { save, takeLoot } = useGameState();
  const { round } = save.seals;
  const [slot, setSlot] = useState<ItemSlot>("weapon");
  const [piece, setPiece] = useState<ItemKey | null>(null);
  const [taken, setTaken] = useState(false);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const named = piece ? parseItemKey(piece) : null;

  const words = taken ? LOOT_TAKEN : named ? `The ${named.line.name}? You can take only one.` : LOOT[round];
  const L = wrapText(words, IN - 4);
  const wordsY = TALK_Y + 12;
  const tabsY = wordsY + L.length * LINE + 4;
  const listY = tabsY + TABS.h + 3;
  const rows = pieceRows(STOCK[slot], IN);
  const listH = Math.min(rows.tall, Math.max(90, page.rows - listY - 34));
  const choosing = !piece;
  const actsY = choosing ? listY + listH + 5 : tabsY;
  const h = actsY + BUTTON + 6;
  const acts: { key: string; label: string; kind: ButtonKind; say: string; go: () => void }[] =
    taken ? [{ key: "done", label: "DONE", kind: "gold", say: "Done", go: () => { playSfx("uiClose"); onClose(); } }]
    : named ? [
        { key: "back", label: "NOT YET", kind: "iron", say: "Not yet", go: () => { playSfx("uiClose"); setPiece(null); } },
        { key: "yes", label: "TAKE IT", kind: "gold", say: `Take the ${named.line.name}`, go: () => { takeLoot(named.lineId); playStinger("levelup"); setTaken(true); } },
      ]
    : [{ key: "later", label: "LATER", kind: "iron", say: "Later", go: () => { playSfx("uiClose"); onClose(); } }];
  const tab = Math.floor((IN - TABS.gap * (ITEM_SLOTS.length - 1)) / ITEM_SLOTS.length);

  return (
    <Overlay pageRef={pageRef} className="loot-overlay" onClose={onClose}>
      <Paper w={W} h={h} page={page} label="What the King's Hand kept" onClose={onClose}>
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[words, h]}
            draw={(g) => {
              g.save();
              g.translate(1, 1);
              iron(g, 0, 0, W, h);
              rect(g, SHOW.x - 1, SHOW.y - 1, SHOW.w + 2, SHOW.h + 2, "k");
              heading(g, "WHAT HE KEPT", PAD, TALK_Y, IN);
              lines(g, L, PAD + 2, wordsY, named && !taken ? "C" : "D");
              g.restore();
            }}
          />
          <p className="px-sr" aria-live="polite">{words}</p>
        </Box>
        <Chest piece={piece} taken={taken} />
        {choosing && (
          <>
            <div role="tablist">
              {ITEM_SLOTS.map((s, i) => (
                <Tap key={s} className="keep-act loot-tab" x={PAD + i * (tab + TABS.gap)} y={tabsY} w={tab} h={TABS.h} label={TAB_SAYS[s].toLowerCase()} pressed={s === slot} onTap={() => { playSfx("uiSelect"); setSlot(s); }}>
                  <PixelCanvas
                    w={tab} h={TABS.h} deps={[s === slot]}
                    draw={(g) => {
                      const on = s === slot;
                      rect(g, 0, 0, tab, TABS.h, "k");
                      rect(g, 1, 1, tab - 2, TABS.h - 2, on ? "p" : "b");
                      rect(g, 1, 1, tab - 2, 1, on ? "E" : "d");
                      text(g, TAB_SAYS[s], tab >> 1, 4, on ? "F" : "D", { align: "center", face: textWidth(TAB_SAYS[s]) < tab - 6 ? "body" : "narrow", shadow: "K" });
                    }}
                  />
                </Tap>
              ))}
            </div>
            <PieceList key={slot} {...rows} x={PAD} y={listY} h={listH} act="TAKE" say="Look at the" onPick={(key) => { playSfx("uiSelect"); setPiece(key); }} />
          </>
        )}
        {acts.map((a, i) => {
          const each = acts.length === 1 ? IN : i ? IN - 62 : 58;
          return (
            <Tap key={a.key} className={`keep-act loot-${a.key}`} x={PAD + (i ? 62 : 0)} y={actsY} w={each} h={BUTTON} label={a.say} onTap={a.go}>
              <PixelCanvas w={each} h={BUTTON} deps={[a.label, a.kind]} draw={(g) => button(g, 0, 0, each, BUTTON - 1, a.label, a.kind)} />
            </Tap>
          );
        })}
      </Paper>
    </Overlay>
  );
}

/** The open chest; the piece in front of it, and once it is taken, light on it. */
function Chest({ piece, taken }: { piece: ItemKey | null; taken: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const room = useRoom("home", IN);
  const pieces = usePieces();
  const { life, weather } = useMotion();
  const since = useRef(-1);
  useClock(
    ref, life ? FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !room) return;
      paintRoom(g, "home", room, { cols: SHOW.w, rows: SHOW.h, mid: STANDS.x - AT_THE_GATE.x, top: AT_THE_GATE.y - STANDS.y }, weather ? t : 0);
      g.save();
      g.translate(STANDS.x - CHEST_X, STANDS.y - CHEST_FOOT);
      drawPixelChest(g, "legendary", life ? 1 + t * 1000 : OPEN_AT + 9000, life ? t * 1000 : 0);
      g.restore();
      if (!piece) return;
      dim(g, 0, 0, SHOW.w, SHOW.h, 0.4, 0.6);
      const [cx, cy] = [SHOW.w >> 1, SHOW.h >> 1];
      if (taken && since.current < 0) since.current = t;
      const lit = !taken ? 0 : life ? Math.min(1, 0.3 + (t - since.current) * 2) : 1;
      if (lit) for (const [r, p] of [[40, 4], [33, 2], [26, 1]] as const) ellipse(g, cx, cy, Math.round(r * lit), Math.round(r * lit), "F", p);
      boxed(g, pieces, piece, cx - 24, cy - 26, 48, 50, 38, "full");
      stars(g, cx, cy + 15, 1);
    },
    [room, pieces, piece, taken, life, weather]
  );
  return <Box className="px-label" {...SHOW}><canvas ref={ref} width={SHOW.w} height={SHOW.h} className="px-canvas" aria-hidden /></Box>;
}
