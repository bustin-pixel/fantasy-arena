// ============================================================================
// CompendiumScreen — the Archivist's desk and the vault of books behind it
// (components/keep/KeepLibrary). Tapping a book opens it (KeepBook); a gated
// dungeon's stays chained shut and rattles with the gate hint instead. books.ts
// builds the shelf.
// ============================================================================

import { useMemo, useRef, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import { buildBooks, type BookDef } from "@/components/compendium/books";
import { playSfx } from "@/audio/sfx";
import { KeepBook } from "@/components/keep/KeepBook";
import { KeepLibrary } from "@/components/keep/KeepLibrary";
import { KeepUnit } from "@/components/keep/KeepUnit";

export function CompendiumScreen() {
  const { save } = useGameState();
  const [openBookId, setOpenBookId] = useState<string | null>(null);
  const [openUnitId, setOpenUnitId] = useState<string | null>(null);
  const [gateToast, setGateToast] = useState<string | null>(null);
  const toastTimer = useRef<number | undefined>(undefined);

  const books = useMemo(() => buildBooks(save), [save]);
  const openBook = openBookId ? books.find((b) => b.id === openBookId) : undefined;

  const handleOpen = (book: BookDef) => {
    playSfx("uiSelect");
    setOpenBookId(book.id);
  };
  const handleRattle = (book: BookDef, el: HTMLElement) => {
    playSfx("chainRattle");
    // Restart the shake even on rapid re-taps.
    el.classList.remove("rattling");
    void el.offsetWidth;
    el.classList.add("rattling");
    setGateToast(book.gateHint ?? "Locked");
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setGateToast(null), 1900);
  };

  return (
    <>
      <KeepLibrary books={books} onOpen={handleOpen} onRattle={handleRattle} notice={gateToast ?? ""} />
      {openBook && (
        <KeepBook
          book={openBook}
          save={save}
          keysSuspended={!!openUnitId}
          onOpenUnit={setOpenUnitId}
          onClose={() => setOpenBookId(null)}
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
