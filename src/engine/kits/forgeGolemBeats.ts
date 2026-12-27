// When things happen in the Forge Golem's big moves, in ticks since one began. By
// themselves, so that the pictures and the sounds can keep his time without
// bringing in the fight (kits/forgeGolem).
import { secToTicks } from "@/utils/constants";

// --- Furnace Breath ---
/** The grate swings open and the fire comes; it reaches the far end of the cone in
 *  so many ticks, and pours till BREATH_ENDS. */
export const BREATH_BLOWS = secToTicks(1.5);
export const BREATH_FRONT = 5;
export const BREATH_ENDS = BREATH_BLOWS + secToTicks(0.9);
export const BREATH_TICKS = BREATH_ENDS + secToTicks(0.5);

// --- Molten Floor ---
/** The first time this long after he joins, and then every so often. */
export const FLOOR_FIRST = secToTicks(5);
export const FLOOR_EVERY = secToTicks(11);
/** His fists are down, and the vents crack open. */
export const VENTS_OPEN = secToTicks(1.3);
export const FLOOR_TICKS = VENTS_OPEN + secToTicks(0.7);
/** How often lava burns whoever stands in it. */
export const LAVA_BURNS = secToTicks(0.5);

/** Half as wide as each pool. */
export const LAVA_R = 38;

// --- Meltdown ---
/** He locks up and begins to heat. */
export const HEAT_RISES = secToTicks(0.8);
/** Long enough: he heats faster and faster, so that one or the other always comes first. */
export const MELT_TICKS = secToTicks(40);
/** The blast: how far it runs across the floor in a tick, and how long he is spent. */
export const BLAST_AT = 4;
export const BLAST_SPEED = 22;
export const BLAST_TICKS = secToTicks(3);
/** Cooled in time: he stands there steaming. */
export const COOL_TICKS = secToTicks(3.5);
