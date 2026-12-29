// ============================================================================
// Units above the quality they were born with (docs/unit-promotions-plan.md): each step
// up, to Epic and to Legendary, brings one more move and another look, and no more health
// or damage. A unit keeps the moves of the steps below it.
//
// So far only the Knight has his, and nobody can earn them yet: they are tried out
// with the switch in the dev panel (state/trial).
// ============================================================================
import type { AbilityId, Quality } from "@/types";

/** Whom of a warband has been promoted, and how far. */
export type Qualities = Readonly<Record<string, Quality>>;

interface Step {
  move: AbilityId;
  /** Whose strips it is drawn from now on (public/sprites/pixel/manifest.json). */
  body: string;
}
export const PROMOTIONS: Readonly<Record<string, Partial<Record<Quality, Step>>>> = {
  knight: {
    epic: { move: "intercept", body: "knight_epic" },
    legendary: { move: "oathkeeper", body: "knight_legendary" },
  },
};
const STEPS: readonly Quality[] = ["epic", "legendary"];

const taken = (defId: string, to: Quality | null | undefined): Step[] =>
  to ? STEPS.slice(0, STEPS.indexOf(to) + 1).flatMap((q) => PROMOTIONS[defId]?.[q] ?? []) : [];

/** The moves it has on top of those it was born with, the first first. */
export const movesOf = (defId: string, to: Quality | null | undefined): AbilityId[] => taken(defId, to).map((s) => s.move);
/** Whose strips it is on at that quality. */
export const lookOf = (defId: string, to: Quality | null | undefined): string => taken(defId, to).slice(-1)[0]?.body ?? defId;

/** Everybody's other looks: nobody waits for them who has none of them. */
export const RAISED_BODIES: ReadonlySet<string> = new Set(Object.values(PROMOTIONS).flatMap((p) => Object.values(p).map((s) => s.body)));

/** In the arena only the first of a warband keeps what it was promoted to; the others
 *  fight, and look, as they were born (the user, 2026-12-28). */
export const arenaQualities = (deck: readonly string[], all: Qualities): Qualities =>
  all[deck[0]] ? { [deck[0]]: all[deck[0]] } : {};
