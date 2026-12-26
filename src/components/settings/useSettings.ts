// ============================================================================
// The Settings' state, apart from how they look: every switch writes straight
// through to state/settings; the backup, the restore and the reset ask twice.
// The hand-drawn panel (components/SettingsPanel) and the pixel one
// (components/keep/KeepSettings) both stand on this.
// ============================================================================

import { useEffect, useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { decodeBackup, encodeBackup } from "@/state/backup";
import { useGameState } from "@/state/GameStateContext";
import { resetSave, writeSave } from "@/state/persistence";
import { getSettings, updateSettings, type GameSettings } from "@/state/settings";
import { BUILD_LABEL } from "@/utils/buildInfo";

export const BACKUP_NOTE = "Your progress is stored only in this browser. Keep a backup code somewhere safe to move it to another device or get it back.";
export const GUIDES_NOTE = "A guide plays the next time you open its place.";
export const RESTORE_SURE = "Tap again to confirm \u2014 replaces this save";
export const RESET_SURE = "Tap again to confirm \u2014 wipes everything";
export const VERSION = `Fantasy Arena v0.1.0${BUILD_LABEL ? ` \u00b7 ${BUILD_LABEL}` : ""}`;

export function useSettings(onClose: () => void) {
  const [s, setS] = useState<GameSettings>(getSettings());
  const close = () => { playSfx("uiClose"); onClose(); };
  // Two-step reset guard; arms for 3 seconds, then relaxes.
  const [resetArmed, setResetArmed] = useState(false);
  const disarmTimer = useRef<number>(0);
  useEffect(() => () => clearTimeout(disarmTimer.current), []);

  const set = (patch: Partial<GameSettings>) => setS(updateSettings(patch));
  const { save, replayGuide } = useGameState();

  // ---- save backup ---------------------------------------------------------
  const backupCode = encodeBackup(save);
  // "manual": the clipboard was refused, so the code is shown to copy by hand.
  const [copied, setCopied] = useState<"no" | "yes" | "manual">("no");
  const [restoring, setRestoring] = useState(false);
  const [restoreText, setRestoreText] = useState("");
  const [restoreError, setRestoreError] = useState("");
  const [restoreArmed, setRestoreArmed] = useState(false);
  const copyBackup = () => {
    playSfx("uiSelect");
    const done = () => setCopied("yes");
    const byHand = () => setCopied("manual");
    try {
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(backupCode).then(done, byHand);
      else byHand();
    } catch {
      byHand();
    }
  };
  const restoreBackup = () => {
    const result = decodeBackup(restoreText);
    if (!result.ok) {
      playSfx("uiTap");
      setRestoreError(result.error);
      setRestoreArmed(false);
      return;
    }
    // Two taps, like the reset below: it replaces everything.
    if (!restoreArmed) {
      playSfx("uiTap");
      setRestoreArmed(true);
      return;
    }
    // Written and reloaded in one go, so the running game cannot write its
    // own save back over the restored one.
    writeSave(result.save);
    window.location.reload();
  };
  const toggleRestoring = () => {
    playSfx("uiSelect");
    setRestoring((r) => !r);
    setRestoreError("");
    setRestoreArmed(false);
  };
  const typeRestore = (code: string) => {
    setRestoreText(code);
    setRestoreError("");
    setRestoreArmed(false);
  };
  const reset = () => {
    if (!resetArmed) {
      playSfx("uiTap");
      setResetArmed(true);
      clearTimeout(disarmTimer.current);
      disarmTimer.current = window.setTimeout(() => setResetArmed(false), 3000);
      return;
    }
    resetSave();
    window.location.reload();
  };

  return {
    s, set, close, save, replayGuide,
    backupCode, copied, copyBackup, restoring, toggleRestoring, restoreText, typeRestore, restoreError, restoreArmed, restoreBackup,
    resetArmed, reset,
  };
}
