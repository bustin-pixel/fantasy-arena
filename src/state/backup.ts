// ============================================================================
// Save backup (Settings → Save backup)
// The save lives only in this browser's storage: clearing site data or moving
// to another phone loses it. A backup is the save as one line of text the
// player can copy somewhere safe and paste back in later.
//
// Pure (no storage, no DOM): the panel reads and writes the save itself. A
// pasted code goes through migrateSave, the same path every load takes, so an
// old backup is brought up to date and a damaged one cannot break the game.
// One from before everybody started afresh (persistence FRESH_START) is refused.
// ============================================================================

import { DEFAULT_SAVE, FRESH_START, migrateSave, type PlayerSave } from "./persistence";

/** Marks a Fantasy Arena backup (and its format, should that ever change). */
const PREFIX = "FA1:";

function toBase64(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  // In chunks: String.fromCharCode(...bytes) overflows the stack on a big save.
  for (let i = 0; i < bytes.length; i += 0x8000) {
    bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(bin);
}

function fromBase64(b64: string): string {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
}

/** The save as a backup code. */
export function encodeBackup(save: PlayerSave): string {
  return PREFIX + toBase64(JSON.stringify(save));
}

export type BackupResult =
  | { ok: true; save: PlayerSave }
  | { ok: false; error: string };

/** A pasted backup code → a valid current save, or why it can't be used. */
export function decodeBackup(code: string): BackupResult {
  // Messaging apps and notes wrap long lines: drop every space and line break.
  const text = code.replace(/\s+/g, "");
  if (!text) return { ok: false, error: "Paste a backup code first." };
  if (!text.startsWith(PREFIX)) {
    return { ok: false, error: "That isn't a Fantasy Arena backup code." };
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(fromBase64(text.slice(PREFIX.length)));
  } catch {
    return { ok: false, error: "That code is damaged or incomplete." };
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { ok: false, error: "That code is damaged or incomplete." };
  }
  const version = (parsed as { version?: unknown }).version;
  if (typeof version !== "number") {
    return { ok: false, error: "That code is damaged or incomplete." };
  }
  if (version < FRESH_START) {
    return {
      ok: false,
      error: "That backup is from before everyone started afresh. It can't be used any more.",
    };
  }
  if (version > DEFAULT_SAVE.version) {
    return {
      ok: false,
      error: "That backup is from a newer version of the game. Update first.",
    };
  }
  return { ok: true, save: migrateSave(parsed as Partial<PlayerSave>) };
}
