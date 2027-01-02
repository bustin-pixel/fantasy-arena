// ============================================================================
// Called - how many a unit may have called up at a time.
//
// Three, whoever it is and wherever it fights (the user, 2027-01-01: "allow each unit to have a
// maximum of three units at a time everywhere"). Each has its own three places: before, the whole side
// shared three, and a second summoner called into the void. Everything it calls is counted, its ghosts,
// demons and shadows too; not what a boon of Endless sends along, which is nobody's.
// A horde's monsters are not meant: what they call in shares the room their side has (flushSpawns).
// ============================================================================
import { CALLED_DEMONS, DECKABLE_UNIT_IDS } from "@/data/units";
import type { Unit } from "@/types";

export const CALLED_MAX = 3;

/** What somebody called has of the life in its row (the user, 2027-01-01: "scale down summons a bit make them more fragile
 *  except for the warlocks legendary rift summons"). Not in the rows themselves: the Ancient Automaton builds the same turret,
 *  the rare Archmage splits into the same image, the Lich raises the same bones. The Slime Knight's blobs are himself. */
export const CALLED_LIFE = 0.75;
const WHOLE = new Set([...Object.keys(CALLED_DEMONS), "slime_squire", ...DECKABLE_UNIT_IDS]);
export const calledLife = (defId: string): number => (WHOLE.has(defId) ? 1 : CALLED_LIFE);

export const calledBy = (uid: string, units: readonly Unit[]): number => units.filter((u) => u.spawnedBy === uid && u.state !== "dead" && !u.boonPet).length;
/** Whether one more finds a place. Who has none does not begin to call: it fights on. */
export const hasPlace = (unit: Unit, allies: readonly Unit[]): boolean => calledBy(unit.uid, allies) < CALLED_MAX;
