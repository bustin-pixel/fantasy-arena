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
import { bookCalls, newsIn } from "@/meta/seals";
import { playStinger } from "@/audio/music";
import { playSfx } from "@/audio/sfx";
import type { Spot } from "@/components/keep/bookInk";
import { KeepBook } from "@/components/keep/KeepBook";
import { KeepLibrary } from "@/components/keep/KeepLibrary";
import { LampPick, LockPlay } from "@/components/keep/KeepNine";
import { KeepUnit } from "@/components/keep/KeepUnit";

export function CompendiumScreen() {
  const { save, chooseHero, readBook } = useGameState();
  const [openBookId, setOpenBookId] = useState<string | null>(null);
  const [openUnitId, setOpenUnitId] = useState<string | null>(null);
  const [gateToast, setGateToast] = useState<string | null>(null);
  const toastTimer = useRef<number | undefined>(undefined);

  const books = useMemo(() => buildBooks(save), [save]);
  // What was new in the black book when it was opened stays new until it is shut.
  const [news, setNews] = useState<readonly string[] | null>(null);
  const black = useMemo(() => blackBook(save, news ?? undefined), [save, news]);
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
            playStinger("levelup");
            chooseHero(hero);
          }}
        />
      );
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [black, save]
  );

  const handleOpen = (book: BookDef) => {
    playSfx("uiSelect");
    if (book.id === BLACK_BOOK) setNews(newsIn(save));
    setOpenBookId(book.id);
  };
  const handleClose = () => {
    setOpenBookId(null);
    if (openBookId !== BLACK_BOOK) return;
    setNews(null);
    readBook();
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
      <KeepLibrary books={books} black={black} calls={bookCalls(save)} onOpen={handleOpen} onRattle={handleRattle} notice={gateToast ?? ""} />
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
