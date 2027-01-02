// ============================================================================
// CompendiumScreen — the Archivist's desk and the vault of books behind it
// (components/keep/KeepLibrary). Tapping a book opens it (KeepBook); a gated
// dungeon's stays chained shut and rattles with the gate hint instead. books.ts
// builds the shelf, blackBook.ts the one on the desk, which tells the quest for the
// Nine Seals and is where the lamp is given.
// ============================================================================

import { useCallback, useMemo, useRef, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import { buildBooks, type BookDef } from "@/components/compendium/books";
import { BLACK_BOOK, blackBook } from "@/components/compendium/blackBook";
import { bookCalls, chooseHero as chosen, lampWaits, lastWordWaits, newsIn, roundOver, taleOwed } from "@/meta/seals";
import { DUNGEON_IDS } from "@/data/dungeons";
import type { Quality } from "@/types";
import { playStinger } from "@/audio/music";
import { playSfx } from "@/audio/sfx";
import type { Spot } from "@/components/keep/bookInk";
import { KeepBook } from "@/components/keep/KeepBook";
import { KeepLastWord } from "@/components/keep/KeepLastWord";
import { KeepLibrary } from "@/components/keep/KeepLibrary";
import { LampPick, LockPlay } from "@/components/keep/KeepNine";
import { RiseOver } from "@/components/keep/KeepRise";
import { KeepSeal } from "@/components/keep/KeepSeal";
import { KeepUnit } from "@/components/keep/KeepUnit";

export function CompendiumScreen() {
  const { save, chooseHero, readBook } = useGameState();
  const [openBookId, setOpenBookId] = useState<string | null>(null);
  const [openUnitId, setOpenUnitId] = useState<string | null>(null);
  // He has the last word once the end of the story has been read: the next round begins with it.
  const [ending, setEnding] = useState(false);
  const [gateToast, setGateToast] = useState<string | null>(null);
  const toastTimer = useRef<number | undefined>(undefined);

  const books = useMemo(() => buildBooks(save), [save]);
  // What was new in the black book when it was opened stays new until it is shut.
  const [news, setNews] = useState<readonly string[] | null>(null);
  const black = useMemo(() => blackBook(save, news ?? undefined), [save, news]);
  // The first seal in front of him: it begins by itself, as soon as the player stands at his desk.
  const [found, setFound] = useState(false);
  const owed = taleOwed(save);
  // What was in that seal has gone into whoever took the lamp.
  const [rose, setRose] = useState<{ hero: string; from: Quality | null; to: Quality } | null>(null);
  const openBook = openBookId === BLACK_BOOK ? black : openBookId ? books.find((b) => b.id === openBookId) : undefined;
  const own = useCallback(
    (spot: Spot) => {
      const [what, id] = (spot.own ?? "").split(" ");
      const seal = what === "lock" && black.spreads.find((s) => s.left.seal?.id === id)?.left.seal;
      if (seal) return <LockPlay spot={spot} seal={seal} />;
      return (
        <LampPick
          spot={spot} save={save}
          onChoose={(hero) => {
            const to = chosen(save, hero).unitQuality[hero];
            const from = save.unitQuality[hero] ?? null;
            chooseHero(hero);
            // The seals that are broken already spring open now, as their pages are turned to.
            setNews((was) => [...(was ?? []), ...DUNGEON_IDS]);
            if (to && to !== from) window.setTimeout(() => setRose({ hero, from, to }), 700);
            playStinger("levelup");
          }}
        />
      );
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [black, save]
  );

  const handleOpen = (book: BookDef) => {
    playSfx("uiSelect");
    if (book.id === BLACK_BOOK && owed) return setFound(true);
    if (book.id === BLACK_BOOK) setNews(newsIn(save));
    setOpenBookId(book.id);
  };
  const handleClose = () => {
    setOpenBookId(null);
    if (openBookId !== BLACK_BOOK) return;
    setNews(null);
    readBook();
    if (roundOver(save.seals)) setEnding(true);
  };
  const handleOver = () => {
    if (!lastWordWaits(save)) return handleOpen(black);
    playSfx("uiOpen");
    setEnding(true);
  };
  const handleRattle = (book: BookDef, el: HTMLElement) => {
    playSfx("chainRattle");
    // Restart the shake even on rapid re-taps.
    el.classList.remove("rattling");
    void el.offsetWidth;
    el.classList.add("rattling");
    setGateToast(book.gateHint ?? "Locked");
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setGateToast(null), book.id === BLACK_BOOK ? 4200 : 1900);
  };

  return (
    <>
      <KeepLibrary onArrive={owed && !openBookId ? () => setFound(true) : undefined} books={books} black={black} calls={bookCalls(save)} lamp={lampWaits(save)} over={roundOver(save.seals)} onOver={handleOver} onOpen={handleOpen} onRattle={handleRattle} notice={gateToast ?? ""} />
      {openBook && (
        <KeepBook
          book={openBook}
          save={save}
          keysSuspended={!!openUnitId}
          onOpenUnit={setOpenUnitId}
          onClose={handleClose}
          own={own}
        />
      )}

      {found && (
        <KeepSeal
          onDone={() => {
            setFound(false);
            setNews(newsIn(save));
            setOpenBookId(BLACK_BOOK);
          }}
        />
      )}
      {rose && <RiseOver defId={rose.hero} from={rose.from} to={rose.to} totalXp={save.unitXp[rose.hero] ?? 0} loadout={save.loadouts[rose.hero]} onClose={() => setRose(null)} />}
      {ending && <KeepLastWord onClose={() => setEnding(false)} />}

      {openUnitId && (
        <KeepUnit
          defId={openUnitId}
          deck={save.deck}
          onToggle={() => {}}
          onClose={() => {
            playSfx("uiClose");
            setOpenUnitId(null);
          }}
          readonly
        />
      )}
    </>
  );
}
