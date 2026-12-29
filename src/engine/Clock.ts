// ============================================================================
// Clock — the time everything on the screen goes by, in seconds. It is the wall clock, less
// whatever it has stood still: while the Chained Giant waits for an answer (engine/Deal)
// nothing moves, no flame and no breath, and afterwards it all goes on from there.
// ============================================================================
let stood = 0;
let since: number | null = null;

/** Never stands still: for what goes on while everything else does. */
export const realClock = (): number => performance.now() / 1000;
export const clock = (): number => ((since ?? performance.now()) - stood) / 1000;

export function standStill(on: boolean): void {
  const at = performance.now();
  if (on) since ??= at;
  else if (since !== null) {
    stood += at - since;
    since = null;
  }
}
