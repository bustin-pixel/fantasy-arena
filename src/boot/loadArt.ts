// ============================================================================
// Fetches pictures into the browser's own cache. The game then asks for the same
// addresses as ever and finds them there (netlify.toml keeps them; `no-cache`
// below brings changed ones up to date and costs a word each for the rest).
// ============================================================================

export interface ArtFile {
  path: string;
  bytes: number;
}

/** Many small files: the more on their way at once, the less waiting. */
const LANES = 32;
/** Waits before the second, third and last go at a file. */
const AGAIN = [1000, 2000, 4000];

export type Fetch = (path: string, priority: RequestPriority) => Promise<{ ok: boolean; arrayBuffer: () => Promise<unknown> }>;
const fromNet: Fetch = (path, priority) => fetch(import.meta.env.BASE_URL + path, { cache: "no-cache", priority, signal: AbortSignal.timeout?.(60_000) });

interface Options {
  lanes?: number;
  priority?: RequestPriority;
  /** Each file as it is done with, here or not. */
  onFile?: (f: ArtFile) => void;
  get?: Fetch;
  pause?: (ms: number) => Promise<void>;
}

/** Fetches whatever `take` hands out until it has no more; true if every file is
 *  here (or is not there to be had). Never rejects and never hangs: whatever
 *  will not come, the game asks for again itself when it needs it. */
export async function fetchAll(
  take: () => ArtFile | undefined,
  { lanes = LANES, priority = "auto", onFile, get = fromNet, pause = (ms) => new Promise((r) => setTimeout(r, ms)) }: Options = {}
): Promise<boolean> {
  let complete = true;
  // As many given up on in a row as there are lanes: no connection worth
  // waiting for.
  let lostInARow = 0;
  const one = async ({ path }: ArtFile): Promise<void> => {
    for (let go = 0; lostInARow < lanes; go++) {
      try {
        const r = await get(path, priority);
        // The server answered: a file it hasn't got won't come of asking again.
        if (r.ok) await r.arrayBuffer();
        lostInARow = 0;
        return;
      } catch {
        if (go >= AGAIN.length) break;
        await pause(AGAIN[go]);
      }
    }
    lostInARow++;
    complete = false;
  };
  const lane = async (): Promise<void> => {
    while (lostInARow < lanes) {
      const f = take();
      if (!f) return;
      await one(f);
      onFile?.(f);
    }
  };
  await Promise.all(Array.from({ length: lanes }, lane));
  return complete;
}

/** The same for a list, saying how much of it is here (0..1, in bytes). */
export function loadArt(files: readonly ArtFile[], onProgress: (share: number) => void, options: Options = {}): Promise<boolean> {
  const total = files.reduce((sum, f) => sum + f.bytes, 0) || 1;
  let [next, here] = [0, 0];
  return fetchAll(() => files[next++], { ...options, onFile: (f) => onProgress((here += f.bytes) / total) });
}
