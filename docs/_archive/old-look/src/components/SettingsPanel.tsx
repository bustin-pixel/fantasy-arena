import { usePixelArt } from "@/hooks/usePixelArt";
import { REPLAYABLE_GUIDES } from "@/meta/guides";
import { GameIcon } from "@/components/icons/GameIcon";
import { KeepSettings } from "@/components/keep/KeepSettings";
import { BACKUP_NOTE, GUIDES_NOTE, RESET_SURE, RESTORE_SURE, useSettings, VERSION } from "@/components/settings/useSettings";
import { playSfx } from "@/audio/sfx";

/** The settings modal — same ironwork frame as the unit detail panel. Opened
 *  from the gear button beside the gold pill (shell only). */
export function SettingsPanel(props: SettingsProps) {
  return usePixelArt() ? <KeepSettings {...props} /> : <DrawnSettings {...props} />;
}

export interface SettingsProps {
  onClose: () => void;
}
function DrawnSettings({ onClose }: SettingsProps) {
  const {
    s, set, close, save, replayGuide,
    backupCode, copied, copyBackup, restoring, toggleRestoring, restoreText, typeRestore, restoreError, restoreArmed, restoreBackup,
    resetArmed, reset,
  } = useSettings(onClose);

  return (
    <div className="detail-overlay" onClick={close}>
      <div
        className="detail-modal settings-modal"
        role="dialog"
        aria-label="Settings"
        onClick={(e) => e.stopPropagation()}
      >
        <button className="detail-close" onClick={close} aria-label="Close settings">
          ✕
        </button>
        <div className="settings-body">
          <h2 className="settings-title">
            <GameIcon name="settings" /> Settings
          </h2>

          <div className="settings-section">Audio</div>
          <label className="settings-row">
            <span className="settings-label">Mute all</span>
            <input
              type="checkbox"
              checked={s.muted}
              onChange={(e) => { set({ muted: e.target.checked }); playSfx("uiSelect"); }}
            />
          </label>
          <label className="settings-row">
            <span className="settings-label">Music</span>
            <input
              type="range"
              min={0}
              max={100}
              value={Math.round(s.musicVol * 100)}
              disabled={s.muted}
              onChange={(e) => set({ musicVol: Number(e.target.value) / 100 })}
            />
          </label>
          <label className="settings-row">
            <span className="settings-label">Effects</span>
            <input
              type="range"
              min={0}
              max={100}
              value={Math.round(s.sfxVol * 100)}
              disabled={s.muted}
              onChange={(e) => set({ sfxVol: Number(e.target.value) / 100 })}
              onPointerUp={() => playSfx("sword")}
            />
          </label>

          <div className="settings-section">Battle</div>
          <div className="settings-row">
            <span className="settings-label">Default speed</span>
            <div className="settings-seg" role="group" aria-label="Default battle speed">
              {([1, 2, 3] as const).map((v) => (
                <button
                  key={v}
                  className={`settings-seg-btn${s.defaultSpeed === v ? " active" : ""}`}
                  onClick={() => { playSfx("uiSelect", 1 + (v - 1) * 0.1); set({ defaultSpeed: v }); }}
                >
                  {v}×
                </button>
              ))}
            </div>
          </div>

          <label className="settings-row">
            <span className="settings-label">
              Damage numbers
            </span>
            <input
              type="checkbox"
              checked={s.damageNumbers}
              onChange={(e) => { playSfx("uiSelect"); set({ damageNumbers: e.target.checked }); }}
            />
          </label>
          <label className="settings-row">
            <span className="settings-label">
              Screen shake <small>(on kills and crits)</small>
            </span>
            <input
              type="checkbox"
              checked={s.screenShake}
              onChange={(e) => { playSfx("uiSelect"); set({ screenShake: e.target.checked }); }}
            />
          </label>
          <label className="settings-row">
            <span className="settings-label">
              Keep screen awake <small>(during battles)</small>
            </span>
            <input
              type="checkbox"
              checked={s.keepAwake}
              onChange={(e) => { playSfx("uiSelect"); set({ keepAwake: e.target.checked }); }}
            />
          </label>

          <div className="settings-section">Visuals</div>
          <div className="settings-row">
            <span className="settings-label">
              Graphics <small>(Low runs smoother)</small>
            </span>
            <div className="settings-seg" role="group" aria-label="Graphics quality">
              {(["high", "low"] as const).map((v) => (
                <button
                  key={v}
                  type="button"
                  className={`settings-seg-btn${s.graphics === v ? " active" : ""}`}
                  aria-pressed={s.graphics === v}
                  // Choosing either one answers the "running slowly?" offer.
                  onClick={() => { playSfx("uiSelect"); set({ graphics: v, lowGfxOffered: true }); }}
                >
                  {v === "high" ? "High" : "Low"}
                </button>
              ))}
            </div>
          </div>
          <label className="settings-row">
            <span className="settings-label">
              Reduce motion <small>(stills the scenery)</small>
            </span>
            <input
              type="checkbox"
              checked={s.reduceMotion}
              onChange={(e) => { playSfx("uiSelect"); set({ reduceMotion: e.target.checked }); }}
            />
          </label>
          <label className="settings-row">
            <span className="settings-label">
              Pixel sprites <small>(off = original hand-drawn art)</small>
            </span>
            <input
              type="checkbox"
              checked={s.pixelArt}
              onChange={(e) => { playSfx("uiSelect"); set({ pixelArt: e.target.checked }); }}
            />
          </label>

          {/* The save lives only in this browser. A backup is the whole save
              as one line of text; restoring replaces the save and reloads. */}
          <div className="settings-section">Save backup</div>
          <p className="settings-note">
            {BACKUP_NOTE}
          </p>
          <div className="settings-backup-row">
            <button type="button" className="settings-guide-btn" onClick={copyBackup}>
              {copied === "yes" ? "Copied" : "Copy backup code"}
            </button>
            <button
              type="button"
              className="settings-guide-btn"
              onClick={toggleRestoring}
            >
              {restoring ? "Cancel" : "Restore from code"}
            </button>
          </div>
          {copied === "manual" && (
            <textarea
              className="settings-backup-box"
              readOnly
              value={backupCode}
              aria-label="Backup code"
              onFocus={(e) => e.currentTarget.select()}
            />
          )}
          {restoring && (
            <div className="settings-restore">
              <textarea
                className="settings-backup-box"
                value={restoreText}
                placeholder="Paste a backup code"
                aria-label="Backup code to restore"
                onChange={(e) => typeRestore(e.target.value)}
              />
              {restoreError && <p className="settings-error">{restoreError}</p>}
              <button
                type="button"
                className={`settings-reset${restoreArmed ? " armed" : ""}`}
                onClick={restoreBackup}
              >
                {restoreArmed ? RESTORE_SURE : "Restore this backup"}
              </button>
            </div>
          )}

          {/* New-player guides: replay any of them. A replay shows the guide
              again the next time its place is opened; it never re-gives a gift. */}
          <div className="settings-section">Guides</div>
          <details className="settings-guides">
            <summary>Replay a guide</summary>
            <p className="settings-guides-note">
              {GUIDES_NOTE}
            </p>
            {REPLAYABLE_GUIDES.map((g) => {
              const seen = save.guides.seen.includes(g.id);
              return (
                <div className="settings-row" key={g.id}>
                  <span className="settings-label">{g.title}</span>
                  <button
                    type="button"
                    className="settings-guide-btn"
                    disabled={!seen}
                    onClick={() => { playSfx("uiSelect"); replayGuide(g.id); }}
                  >
                    {seen ? "Replay" : "Ready"}
                  </button>
                </div>
              );
            })}
            <button
              type="button"
              className="settings-guide-btn settings-guides-all"
              onClick={() => { playSfx("uiSelect"); replayGuide("all"); }}
            >
              Replay all
            </button>
          </details>

          <div className="settings-section danger">Danger</div>
          <button
            className={`settings-reset${resetArmed ? " armed" : ""}`}
            onClick={reset}
          >
            {resetArmed ? RESET_SURE : "Reset all progress"}
          </button>

          <div className="settings-version">
            {VERSION}
          </div>
        </div>
      </div>
    </div>
  );
}
