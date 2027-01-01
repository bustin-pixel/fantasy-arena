// ============================================================================
// The Compendium in the pixel look: the Archivist at his desk with the four
// reference books set in its front, and under him the vault where the nine
// dungeon tomes stand, chained until their dungeon opens. He stays put while
// the vault scrolls, unless the window is too short for both. On the desk beside him
// lies the oldest book of all, black and locked nine times (compendium/blackBook).
// CompendiumScreen owns what a tap does.
// ============================================================================

import { useEffect, useMemo, useRef, useState } from "react";
import type { BookDef } from "@/components/compendium/books";
import { dither, rect, speech, wrapText, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle, Tap, type Place } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, paintRoom, usePicture, useRoom, type RoomArt } from "./art";
import { useClock, useMotion } from "./clock";
import { libraryLayout, W } from "./fit";
import { bookMark } from "./marks";
import { Lane, usePage } from "./parts";
import { ARCHIVIST, PINNED, TOMES, type Tome } from "./sheets";
import { NINE_DESK } from "./ninePages";
import { caption, plaque, stud } from "./ui";

interface Props {
  books: BookDef[];
  /** The black one on the desk, and whether there is something new in it. */
  black: BookDef;
  calls: boolean;
  /** …and that is the lamp, which nobody has taken yet. */
  lamp: boolean;
  /** The last boss is dead, and he wants to hear it (meta/seals roundOver). */
  over: boolean;
  onOver: () => void;
  onOpen: (book: BookDef) => void;
  /** A chained one was tapped. */
  onRattle: (book: BookDef, el: HTMLElement) => void;
  notice: string;
  /** Something begins as soon as the player stands here. */
  onArrive?: () => void;
}

type Pinned = keyof typeof PINNED;
const isPinned = (id: string): id is Pinned => id in PINNED;
/** The names of the four in the desk, broken to fit between its posts. */
const SHORT: Record<Pinned, string[]> = {
  heroes: ["Heroes of", "the Arena"],
  tendencies: ["The Book of", "Tendencies"],
  boons: ["The Book", "of Boons"],
  items: ["Arms &", "Relics"],
};
/** The row of the desk picture their names start on. */
const SHORT_AT = 191;
const DESK_ROWS = 209;

export function KeepLibrary({ books, black, calls, lamp, over, onOver, onOpen, onRattle, notice, onArrive }: Props) {
  const rootRef = useRef<HTMLDivElement>(null);
  const page = usePage(rootRef);
  const { cols, view, tall, mid } = page;
  const at = libraryLayout(page);
  const tomes: Record<string, Tome> = TOMES[at.vault];
  const art = useRoom(at.vault, cols);
  const talking = useGreeting(rootRef);
  useArrival(rootRef, onArrive);
  // Here before a book is opened, so its first page never waits for its scene.
  usePicture("scenes");
  const byId = new Map(books.map((b) => [b.id, b]));
  const pinned = (Object.keys(PINNED) as Pinned[]).flatMap((id) => byId.get(id) ?? []);

  return (
    <div className="screen px-screen keep-page keep-library" ref={rootRef}>
      <h1 className="px-sr">Compendium</h1>
      <div className="keep-wall"><Box className="athenaeum px-label" x={0} y={0} w={cols} h={tall} /></div>

      <section className={`keep-stage${at.pinned ? " pinned" : ""}`} style={{ height: `calc(${at.desk} * var(--u))` }} aria-label="Reference books">
        <Desk cols={cols} mid={mid} crop={at.crop} rows={at.desk} books={pinned} says={over ? OVER_LINES : lamp ? LAMP_LINES : talking ? LINES : null} wants={over} nine={calls ? "calls" : black.locked ? "shut" : "open"} locks={black.locks} />
        <Box className="px-label" x={0} y={at.desk} w={cols} h={5}>
          <PixelCanvas w={cols} h={5} deps={[]} draw={(g) => { dither(g, 0, 0, cols, 5, "K", 2); rect(g, 0, 0, cols, 2, "K"); }} />
        </Box>
        <Box className="athenaeum-hint px-label" x={mid + BUBBLE_X} y={bubbleY(at.crop) - at.crop} w={W - BUBBLE_X} h={70}><p className="px-sr">{over ? OVER_LINES.join(" ") : lamp ? LAMP_LINES.join(" ") : WORDS}</p></Box>
        {over && <Tap className="athenaeum-over keep-act" x={mid + ARCHIVIST.x + 8} y={ARCHIVIST.y - at.crop} w={W - ARCHIVIST.x - 10} h={66} label="Tell the Archivist" onTap={onOver}>{null}</Tap>}
        <div className="athenaeum-row">
          {pinned.map((book) => {
            const id = book.id as Pinned;
            return <Book key={id} book={book} box={PINNED[id]} x={mid} y={-at.crop} pad={8} names={SHORT[id]} namesAt={SHORT_AT} painted onTap={() => onOpen(book)} />;
          })}
        </div>
        <Book
          book={black} box={NINE_DESK.cover} x={mid} y={-at.crop} pad={3} names={[]} namesAt={NINE_DESK.cover[3]} painted
          onTap={(el) => (black.locked ? onRattle(black, el) : onOpen(black))}
        />
      </section>

      {/* The dungeons come second on the page but first in the row of books,
          and the guides look for them as the first row. */}
      <section className="keep-under" style={{ height: `calc(${at.under} * var(--u))` }} aria-label="Dungeon books">
        <div className="athenaeum-row">
          <Box className="athenaeum-books" x={mid + SPAN[at.vault][0]} y={8} w={SPAN[at.vault][1]} h={80}>{null}</Box>
          <Vault vault={at.vault} art={art} cols={cols} mid={mid} rows={at.under} open={books.filter((b) => !b.locked && !isPinned(b.id)).map((b) => b.id)} />
          {books.map((book) => {
            const tome = tomes[book.id];
            if (!tome) return null;
            return (
              <Book
                key={book.id} book={book} box={tome.box} x={mid} y={0} pad={13} names={wrapText(book.title, 62)} namesAt={tome.box[3] + 2}
                chained={book.locked ? art : null} onTap={(el) => (book.locked ? onRattle(book, el) : onOpen(book))}
              />
            );
          })}
        </div>
        <span hidden />
      </section>
      <Lane cols={cols} view={view}>{notice}</Lane>
    </div>
  );
}
/** The first shelf of each vault, from its first column: x and width. */
const SPAN = { vault3: [4, 188], vault5: [-60, 316], vault9: [-190, 576] } as const;

// --- the Archivist ----------------------------------------------------------

/** Everything on the desk is painted into this one picture, the words too: laid
 *  over it as canvases of their own, iPhones left them out (seen 2026-12-26). */
function Desk({ cols, mid, crop, rows, books, says, wants, nine, locks = [] }: { cols: number; mid: number; crop: number; rows: number; books: BookDef[]; says: string[] | null; wants: boolean; nine: "shut" | "calls" | "open"; locks?: readonly boolean[] }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const told = books.map((b) => `${b.id} ${countOf(b)}`).join();
  const words = useMemo(() => {
    const all = document.createElement("canvas");
    [all.width, all.height] = [W, DESK_ROWS];
    const g = all.getContext("2d");
    if (g) for (const b of books) bookWords(g, b, PINNED[b.id as Pinned], SHORT[b.id as Pinned], SHORT_AT);
    return all;
    // `told` is all of `books` that is written here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [told]);
  const art = useRoom("desk", cols);
  const him = usePicture("archivist");
  const black = usePicture("nine");
  const { life, weather } = useMotion();
  useClock(
    ref, life ? FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art || !him || !black) return;
      paintRoom(g, "desk", art, { cols, rows, mid, top: crop }, weather ? t : 0);
      const { x, y, w, h, frames } = ARCHIVIST;
      const f = Math.floor(t * FPS + 0.01) % frames;
      g.drawImage(him, (f % 8) * w, (f >> 3) * h, w, h, mid + x, y - crop, w, h);
      g.drawImage(words, mid, -crop);
      const { x: nx, y: ny, w: nw, h: nh, cover, sheet, rows: states } = NINE_DESK;
      const { row, frames: n } = states[nine];
      g.drawImage(black, (Math.floor(t * 5 + 0.01) % n) * nw, sheet + row * nh, nw, nh, mid + nx, ny - crop, nw, nh);
      // Those that have sprung hang open.
      const [lw, lh] = NINE_DESK.lock;
      NINE_DESK.locks.forEach(([lx, ly], i) => locks[i] && g.drawImage(black, lx, sheet + states.broken.row * nh + ly, lw, lh, mid + nx + lx, ny - crop + ly, lw, lh));
      if (nine === "calls") stud(g, mid + cover[2] - 5, cover[1] - 5 - crop, "!");
      if (says) bubble(g, mid + BUBBLE_X, bubbleY(crop) - crop, says);
      if (wants) stud(g, mid + ARCHIVIST.x + ARCHIVIST.w - 22, ARCHIVIST.y + 6 - crop, "!");
    },
    [art, him, black, nine, locks.join(), cols, rows, mid, crop, weather, words, says, wants]
  );
  return <Box x={0} y={0} w={cols} h={rows}><canvas ref={ref} width={cols} height={rows} className="px-canvas" aria-hidden /></Box>;
}

const WORDS = "Face a creature to sight it; slay one to record its lore.";
const LINES = ["Face a", "creature to", "sight it;", "slay one to", "record its", "lore."];
/** …until he has something better to say. */
const OVER_LINES = ["You did it.", "Come here.", "I want to", "hear all", "of it."];
/** …or somebody to send. */
const LAMP_LINES = ["Somebody", "has to take", "the lamp.", "It's in the", "black book."];
/** How long he speaks when the page comes up. */
const TALK_MS = 6000;

/** True for a while each time the page comes on screen, and for as long as a
 *  guide is up (one of them points at what he says). */
function useGreeting(ref: React.RefObject<HTMLElement>): boolean {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let timer = 0;
    const hush = () => {
      if (document.body.classList.contains("guide-on")) timer = window.setTimeout(hush, 1000);
      else setOn(false);
    };
    const eye = new IntersectionObserver(
      ([e]) => {
        window.clearTimeout(timer);
        setOn(e.isIntersecting);
        if (e.isIntersecting) timer = window.setTimeout(hush, TALK_MS);
      },
      { threshold: 0.6 }
    );
    eye.observe(el);
    return () => {
      window.clearTimeout(timer);
      eye.disconnect();
    };
  }, [ref]);
  return on;
}

/** `go`, once the page has come to rest on the screen. */
function useArrival(ref: React.RefObject<HTMLElement>, go?: () => void): void {
  const now = useRef(go);
  now.current = go;
  const waits = !!go;
  useEffect(() => {
    const el = ref.current;
    if (!el || !waits) return;
    let timer = 0;
    const eye = new IntersectionObserver(
      ([e]) => {
        window.clearTimeout(timer);
        if (e.isIntersecting) timer = window.setTimeout(() => now.current?.(), ARRIVED_MS);
      },
      { threshold: 0.95 }
    );
    eye.observe(el);
    return () => {
      window.clearTimeout(timer);
      eye.disconnect();
    };
  }, [ref, waits]);
}
const ARRIVED_MS = 450;

/** Beside his head; lower where the top of the picture is trimmed away. */
const BUBBLE_X = 119;
const bubbleY = (crop: number) => Math.max(20, crop);
function bubble(g: Ctx, x: number, y: number, says: string[]) {
  const [bx, by] = [x + 8, y + 2];
  speech(g, bx, by, says, bx + 6, by + 62);
  for (let i = 0; i < 7; i++) {
    rect(g, bx - i, by + 40 + i, 2, 8 - i, "k");
    if (i < 6) rect(g, bx - i, by + 41 + i, 2, Math.max(1, 6 - i), "C");
  }
}

// --- the vault --------------------------------------------------------------

function Vault({ vault, art, cols, mid, rows, open }: { vault: keyof typeof TOMES; art: RoomArt | null; cols: number; mid: number; rows: number; open: string[] }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const unchained = usePicture(`${vault}_open`);
  const { weather } = useMotion();
  useClock(
    ref, weather ? FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art || !unchained) return;
      paintRoom(g, vault, art, { cols, rows, mid, top: 0 }, t);
      const tomes: Record<string, Tome> = TOMES[vault];
      for (const id of open) {
        if (!tomes[id]) continue;
        const [x, y, w, h, from] = tomes[id].open;
        g.drawImage(unchained, from, 0, w, h, mid + x, y, w, h);
      }
    },
    [art, unchained, vault, cols, rows, mid, open.join()]
  );
  return <Box className="px-label" x={0} y={0} w={cols} h={rows}><canvas ref={ref} width={cols} height={rows} className="px-canvas" aria-hidden /></Box>;
}

// --- a book -----------------------------------------------------------------

/** Where a book's cover is on the screen, in art pixels of the window (`k`
 *  screen pixels each): an open one comes from there and goes back. */
export function coverOnShelf(id: string, k: number): Place | null {
  const el = document.querySelector<HTMLElement>(`.shelf-book[data-book="${id}"]`);
  if (!el?.dataset.cover) return null;
  const [x, y, w, h] = el.dataset.cover.split(",").map(Number);
  const r = el.getBoundingClientRect();
  return { x: r.left / k + x, y: r.top / k + y, w, h };
}

type Cover = readonly [x0: number, y0: number, x1: number, y1: number];
const countOf = ({ locked, progress: p }: BookDef) => (p && !locked ? `${p.done}/${p.total}` : "");

/** Its emblem, count and name, where the picture has its cover. */
function bookWords(g: Ctx, book: BookDef, [x0, y0, x1, y1]: Cover, names: string[], namesAt: number) {
  const cx = (x0 + x1) >> 1;
  const count = countOf(book);
  if (!book.locked) bookMark(g, book.id, cx, y1 - Math.round((y1 - y0) * 0.53) - 1, book.accent);
  if (count) plaque(g, cx, y1 - (isPinned(book.id) ? 11 : 12), count);
  caption(g, names, cx, namesAt, isPinned(book.id) ? "narrow" : "body", book.locked ? "B" : "D");
}

interface BookProps {
  book: BookDef;
  /** Its cover, in the picture's own columns and rows. */
  box: Cover;
  /** Where the picture's column and row 0 stand on the page. */
  x: number;
  y: number;
  /** Columns either side of the cover for its name. */
  pad: number;
  names: string[];
  namesAt: number;
  /** The vault it hangs chained in: that piece of it shakes when tried. */
  chained?: RoomArt | null;
  /** Its words are in the picture under it already. */
  painted?: boolean;
  onTap: (el: HTMLElement) => void;
}
function Book({ book, box, x, y, pad, names, namesAt, chained, painted, onTap }: BookProps) {
  const [x0, y0, x1, y1] = box;
  const [w, h] = [x1 - x0 + pad * 2, namesAt + names.length * 9 + 1 - y0 + 3];
  const top = 3;
  const cover = y1 - y0;
  const p = book.locked ? undefined : book.progress;
  const [dx, dy] = [pad - x0, top - y0];
  return (
    <button
      type="button" className={`px-tap shelf-book${book.locked ? " locked" : ""}`} style={boxStyle({ x: x + x0 - pad, y: y + y0 - top, w, h })}
      aria-label={book.locked ? `${book.title}, locked. ${book.gateHint}` : `${book.title}: open the book${p ? `, ${p.done} of ${p.total} recorded` : ""}`}
      data-book={book.id} data-cover={[pad, top, x1 - x0, cover].join()} onClick={(e) => onTap(e.currentTarget)}
    >
      {chained && (
        <span className="keep-chained">
          <PixelCanvas
            w={w} h={h} deps={[chained]}
            draw={(g) => g.drawImage(chained.still, x0 + chained.side - 1, y0 - 1, x1 - x0 + 2, cover + 2, pad - 1, top - 1, x1 - x0 + 2, cover + 2)}
          />
        </span>
      )}
      {!painted && (
        <Box className="px-label" x={0} y={0} w={w} h={h}>
          <PixelCanvas
            w={w} h={h} deps={[book.id, book.locked, countOf(book), names.join()]}
            draw={(g) => bookWords(g, book, [x0 + dx, y0 + dy, x1 + dx, y1 + dy], names, namesAt + dy)}
          />
        </Box>
      )}
      <Box className="keep-edge px-label" x={0} y={0} w={w} h={h}>
        <PixelCanvas
          w={w} h={h} deps={[book.locked]}
          draw={(g) => {
            const [l, r, b] = [pad - 1, pad + x1 - x0, top + cover];
            const ink = book.locked ? "6" : "H";
            rect(g, l, top - 1, r - l + 1, 1, ink);
            rect(g, l, b, r - l + 1, 1, ink);
            rect(g, l, top - 1, 1, cover + 1, ink);
            rect(g, r, top - 1, 1, cover + 1, ink);
          }}
        />
      </Box>
    </button>
  );
}
