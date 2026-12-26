// Written by tools/blender-sprites/forge/export.cjs with the pictures it packs.
// Where each patch sits in the room (room.png) or the built-out room (wide.png).

export const SMITH = { x: 53, y: 43, w: 84, h: 111 };
/** His frames, 8 to a row on smith.png. */
export const POSE = { rest: 66, breath: 62, blink: 61, look: 65, glad: 63, gladup: 64 } as const;
/** His head, from looking down at the work, through rest, to beaming. One step
 *  a frame, so it turns instead of jumping. */
export const HEAD: readonly number[] = [65, 56, 57, 58, 66, 59, 60, 63];
/** Shaking it over a failure, from looking down and back. */
export const SHAKE: readonly number[] = [65, 67, 68, 67, 65, 69, 70, 69];
/** Three blows on the anvil and back to rest, 20 frames a second, with a longer
 *  draw before the last (smith.ts says how much of that is played). */
export const STRIKE: readonly number[] = [
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17,
  18, 19, 20, 21, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
  21, 7, 8, 9, 10, 22, 23, 24, 25, 26, 27, 28, 29, 30, 12, 13, 14, 15,
  16, 17, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46,
  47, 48, 49, 50, 51, 52, 53, 54, 55,
];
/** The hearth: 20 phases, 10 to a row on fire.png. */
export const FIRE = { x: 16, y: 89, w: 40, h: 27 };
/** Four other pictures of each flame, one under the other. The flames only: the
 *  light they throw stays still (see export.cjs). */
export const LAMPS = { x: 115, y: 38, w: 8, h: 10 };
export const CANDLES = { x: 17, y: 62, w: 11, h: 9 };
export const WIDE_LAMPS = { x: 0, y: 98, w: 735, h: 10 };
export const WIDE_CANDLES = { x: 0, y: 82, w: 735, h: 87 };
/** The pieces across items.png: the shop's nineteen, then the dungeons' relics. */
export const PIECES: readonly string[] = [
  "soldiers_blade", "bloodletter_axe", "stormpiercer", "hexblade",
  "twinfang_daggers", "windlash_saber", "squires_plate", "bulwark_shield",
  "wanderers_cloak", "golem_core", "phasecloak", "ember_charm",
  "frostbite_locket", "venom_fang", "quicksilver_band", "chrono_amulet",
  "giant_slayer_idol", "summoners_sigil", "lucky_coin", "gravewhisper_blade",
  "forgemasters_hammer", "guildmasters_dirk", "alphas_pelt", "heartwood_bark",
  "runeward_talisman", "eclipse_pendant", "fallen_halo",
];
