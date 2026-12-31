// ============================================================================
// Settings
// Player preferences, persisted separately from the save (wiping progress
// shouldn't reset your volume). Plain TS with a tiny subscribe mechanism so
// non-React consumers (the audio modules, the renderer) can react to changes
// live without a context.
// ============================================================================

/** How fast a battle can be watched. */
export const SPEEDS = [1, 1.5, 2.5] as const;
export type Speed = (typeof SPEEDS)[number];
/** 1.5x is there from the start (the user, 2026-12-31); 2.5x in a dungeon only once it
 *  has been beaten on that difficulty (persistence `speedsOpen`). */
export const speedOpen = (speed: number, beaten: boolean): boolean => beaten || speed <= 1.5;

export interface GameSettings {
  /** Music volume 0..1 (scales the track master gain). */
  musicVol: number;
  /** Sound-effects volume 0..1 (scales the SFX bus gain). */
  sfxVol: number;
  /** Mutes ALL audio (music + SFX). */
  muted: boolean;
  /** Battle speed each match starts at (PVP always runs 1×). */
  defaultSpeed: Speed;
  /** How much the game draws. "low" is for phones that struggle: no ambient
   *  battlefield animation (embers, fireflies, glyphs — this replaced the old
   *  `ambientFx` toggle), a 1x battle canvas painted 30 times a second, and a
   *  quieter Home (no dust or sparks, still mist and torchlight). Never
   *  changes a fight: the simulation runs at its own fixed rate. */
  graphics: "high" | "low";
  /** Stop ambient and decorative motion, in the game itself (the device's own
   *  reduced-motion setting is always honoured too): see `utils/motion.ts`. */
  reduceMotion: boolean;
  /** Shake the battlefield on kills and crits. */
  screenShake: boolean;
  /** Floating damage / heal numbers over units in a battle. */
  damageNumbers: boolean;
  /** Ask the device not to dim or lock the screen during a battle. */
  keepAwake: boolean;
  /** The one-time "running slowly? try Low graphics" offer has been answered
   *  (either way), so it is never shown again. */
  lowGfxOffered: boolean;
}

const DEFAULTS: GameSettings = {
  musicVol: 0.8,
  sfxVol: 0.8,
  muted: false,
  defaultSpeed: 1,
  graphics: "high",
  reduceMotion: false,
  screenShake: true,
  damageNumbers: true,
  keepAwake: true,
  lowGfxOffered: false,
};

const KEY = "fantasy-arena/settings/v1";
/** Pre-settings-panel mute toggle key, migrated on first load. */
const LEGACY_MUTE_KEY = "fantasy-arena/music-muted";

let settings: GameSettings | null = null;
const listeners: Array<(s: GameSettings) => void> = [];

function load(): GameSettings {
  if (settings) return settings;
  let loaded: Partial<GameSettings> = {};
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) loaded = JSON.parse(raw) as Partial<GameSettings>;
    else if (localStorage.getItem(LEGACY_MUTE_KEY) === "1") loaded = { muted: true };
  } catch {
    /* corrupt/unavailable storage — fall back to defaults */
  }
  const clamp01 = (v: unknown, dflt: number) =>
    typeof v === "number" && isFinite(v) ? Math.max(0, Math.min(1, v)) : dflt;
  const bool = (v: unknown, dflt: boolean) => (typeof v === "boolean" ? v : dflt);
  settings = {
    musicVol: clamp01(loaded.musicVol, DEFAULTS.musicVol),
    sfxVol: clamp01(loaded.sfxVol, DEFAULTS.sfxVol),
    muted: typeof loaded.muted === "boolean" ? loaded.muted : DEFAULTS.muted,
    // (There were 2x and 3x until 2.5x took their place.)
    defaultSpeed: [2, 3].includes(loaded.defaultSpeed as number) ? 2.5 : SPEEDS.find((s) => s === loaded.defaultSpeed) ?? 1,
    graphics: loaded.graphics === "low" ? "low" : "high",
    reduceMotion: bool(loaded.reduceMotion, DEFAULTS.reduceMotion),
    screenShake: bool(loaded.screenShake, DEFAULTS.screenShake),
    damageNumbers: bool(loaded.damageNumbers, DEFAULTS.damageNumbers),
    keepAwake: bool(loaded.keepAwake, DEFAULTS.keepAwake),
    lowGfxOffered: bool(loaded.lowGfxOffered, DEFAULTS.lowGfxOffered),
  };

  applyRootClasses(settings);
  return settings;
}

/** The one setting CSS reads, as a class on <html> (styles.css:
 *  `html.reduce-motion`). No-op outside a browser. */
function applyRootClasses(s: GameSettings): void {
  if (typeof document === "undefined") return;
  document.documentElement.classList.toggle("reduce-motion", s.reduceMotion);
}

/** True while the player has picked Low graphics. */
export function lowGraphics(): boolean {
  return load().graphics === "low";
}

export function getSettings(): GameSettings {
  return load();
}

export function updateSettings(patch: Partial<GameSettings>): GameSettings {
  settings = { ...load(), ...patch };
  try {
    localStorage.setItem(KEY, JSON.stringify(settings));
  } catch {
    /* private mode — settings still apply for this session */
  }
  applyRootClasses(settings);
  for (const cb of listeners) cb(settings);
  return settings;
}

/** Listen for changes (audio gains, renderer). Returns an unsubscribe. */
export function subscribeSettings(cb: (s: GameSettings) => void): () => void {
  listeners.push(cb);
  return () => {
    const i = listeners.indexOf(cb);
    if (i >= 0) listeners.splice(i, 1);
  };
}
