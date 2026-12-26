// ============================================================================
// Fetches pictures into the browser's own cache. The game then asks for the same
// addresses as ever and finds them there (netlify.toml keeps them; `no-cache`
// below brings changed ones up to date and costs a word each for the rest).
// ============================================================================

export interface ArtFile {
  path: string;
  bytes: number;
}

/** So many on their way at once. Some are two megabytes: with more, a slow line
 *  would have a bit of everything for a long time and nothing whole. */
const LANES = 10;
/** Waits before the second, third and last go at a file. */
const AGAIN = [1000, 2000, 4000];
/** Nothing at all has come in for this long, for any of them: the line is dead. */
const SILENT_MS = 20_000;

/** Resolves once the server has answered, with the file or that it has none;
 *  rejects if it is worth asking again. `came` hears of the bytes as they come. */
export type Fetch = (path: string, priority: RequestPriority, came: (bytes: number) => void) => Promise<void>;

/** When a byte last came, for any file. The browser may well bring them one
 *  after the other, so a file that waits its turn is not lost. */
let heard = 0;
export const fromNet: Fetch = async (path, priority, came) => {
  const stop = new AbortController();
  let timer: ReturnType<typeof setTimeout>;
  const watch = (ms: number): void => {
    timer = setTimeout(() => {
      const left = heard + SILENT_MS - Date.now();
      if (left > 0) watch(left);
      else stop.abort();
    }, ms);
  };
  watch(SILENT_MS);
  try {
    const r = await fetch(import.meta.env.BASE_URL + path, { cache: "no-cache", priority, signal: stop.signal });
    if (r.status === 404) return;
    // A server that has had enough of us for now (403, 429, 503) may yet send it.
    if (!r.ok) throw new Error(`${r.status} ${path}`);
    const reader = r.body?.getReader();
    if (!reader) return void (await r.arrayBuffer());
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      heard = Date.now();
      came(value.length);
    }
  } finally {
    clearTimeout(timer!);
  }
};

interface Options {
  lanes?: number;
  priority?: RequestPriority;
  /** So many more bytes are done with, here or not: adds up to every file's size. */
  onBytes?: (bytes: number) => void;
  get?: Fetch;
  pause?: (ms: number) => Promise<void>;
}

/** Fetches whatever `take` hands out until it has no more; true if every file is
 *  here (or is not there to be had). Never rejects and never hangs: whatever
 *  will not come, the game asks for again itself when it needs it. */
export async function fetchAll(
  take: () => ArtFile | undefined,
  { lanes = LANES, priority = "auto", onBytes = () => {}, get = fromNet, pause = (ms) => new Promise((r) => setTimeout(r, ms)) }: Options = {}
): Promise<boolean> {
  let complete = true;
  // As many given up on in a row as there are lanes: no connection worth
  // waiting for.
  let lostInARow = 0;
  const one = async ({ path, bytes }: ArtFile): Promise<void> => {
    let told = 0;
    /** What came is told of once, however often the file is begun again. */
    const tell = (upTo: number): void => {
      const more = Math.min(upTo, bytes) - told;
      if (more <= 0) return;
      told += more;
      onBytes(more);
    };
    for (let go = 0; lostInARow < lanes; go++) {
      let here = 0;
      try {
        await get(path, priority, (n) => tell((here += n)));
        lostInARow = 0;
        return tell(bytes);
      } catch {
        if (go >= AGAIN.length) break;
        await pause(AGAIN[go]);
      }
    }
    lostInARow++;
    complete = false;
    tell(bytes);
  };
  const lane = async (): Promise<void> => {
    while (lostInARow < lanes) {
      const f = take();
      if (!f) return;
      await one(f);
    }
  };
  await Promise.all(Array.from({ length: lanes }, lane));
  return complete;
}

/** The same for a list, saying how much of it is here (0..1, in bytes). */
export function loadArt(files: readonly ArtFile[], onProgress: (share: number) => void, options: Options = {}): Promise<boolean> {
  const total = files.reduce((sum, f) => sum + f.bytes, 0) || 1;
  let [next, here] = [0, 0];
  return fetchAll(() => files[next++], { ...options, onBytes: (n) => onProgress((here += n) / total) });
}
