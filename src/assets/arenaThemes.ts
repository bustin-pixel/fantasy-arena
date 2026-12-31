// ============================================================================
// Arena themes
// The places a battle can be fought in, and which one a match gets. What each
// looks like is a picture (assets/arenaArt). Nothing here touches simulation
// state: a theme is chosen per match from the seed and drawn under the units, so
// determinism is unaffected.
// ============================================================================

export type ArenaThemeId =
  | "grassField"
  | "colosseum"
  | "glade"
  | "sanctum"
  | "forge"
  | "dungeon"
  | "bonefields"
  | "huntingGrounds"
  | "sealedVault"
  | "overgrowth"
  | "eclipseSpire"
  | "deepForge"
  | "frostveil"
  | "mire"
  | "feyCourt"
  | "shadowPit"
  | "hollow"
  | "fallenCathedral"
  | "rift"
  | "yard";

/** The themes Arena mode rotates through (Depths pins `dungeon`; PVP keeps
 *  `grassField`). */
const ARENA_ROTATION: ArenaThemeId[] = [
  "colosseum",
  "glade",
  "sanctum",
  "forge",
  "dungeon",
  "bonefields",
  "huntingGrounds",
  "sealedVault",
  "overgrowth",
  "eclipseSpire",
  "deepForge",
  "frostveil",
  "mire",
  "feyCourt",
  "shadowPit",
  "hollow",
  "fallenCathedral",
];

/** Dev/testing override: set localStorage "fantasy-arena/arena-theme" to a
 *  theme id to pin the backdrop. Presentation-only, so this can't desync. */
const THEME_OVERRIDE_KEY = "fantasy-arena/arena-theme";

/** Pick the Arena backdrop for a match. Derived from the match seed so a
 *  replay of the same seed shows the same arena. */
export function pickArenaTheme(seed: number): ArenaThemeId {
  try {
    const override = localStorage.getItem(THEME_OVERRIDE_KEY);
    if (override && (override === "grassField" || ARENA_ROTATION.includes(override as ArenaThemeId))) return override as ArenaThemeId;
  } catch {
    // localStorage unavailable (SSR/tests) — fall through to seed pick.
  }
  return ARENA_ROTATION[Math.abs(seed) % ARENA_ROTATION.length];
}
