/**
 * Unit art registry: every unit's strips, the PNGs the manifest names, and which
 * cell of them to draw (`sprites.ts` draws it).
 *
 * Nobody waits for their whole set to be seen: a unit is drawn from whatever of
 * it is here, at the least standing and facing us. That one picture of everybody
 * is fetched at the gate (boot/plan), and a battle waits for it (useBattleEngine).
 * The pictures come in packs, a file for each unit and one with everybody
 * standing (./pack, build/packs.ts).
 *
 * The generation recipe and the palette/anchor contract live in
 * `docs/pixel-sprite-style.md`. Cell geometry is PUBLISHED IN THE MANIFEST and
 * rides on each PixelFrame, so it cannot drift from the art it describes.
 *
 * Coverage is deliberately uneven and the drawing code has to cope:
 *   - the first conversions (ogre, knight) carry stills + idle/walk/attack in
 *     all 8 directions; units converted since ship only the 4 diagonals
 *     (se/ne generated, sw/nw mirrored at export)
 *   - death + corpse only for the facings that have been generated
 * A facing with no art snaps to the nearest one that has some
 * (`nearestFacingWithArt`), and a missing piece falls back one level rather
 * than drawing nothing — a unit with no idle clip draws its still, which is
 * what every unit did before idle clips existed.
 */

import type { Glow } from "./glow";
import { AGAIN_MS, insist } from "./loadImage";
import { fromPack, imageOf, openPack } from "./pack";

/**
 * FALLBACK cell geometry, used only until the manifest loads.
 *
 * ⚠ The real values come from the manifest and ride on each `PixelFrame` —
 * these are not the source of truth. The cell is the CANVAS, not the character:
 * it was widened 64 -> 80 to give a punch room to extend without being cropped
 * or scaled down, and the body did not change size at all (the pixelizer sizes
 * bodies by its own TARGET_BODY, independent of the cell).
 *
 * Reading it per frame also means two units may ship different cell sizes,
 * which is what lets a future oversized unit grow without touching this file.
 *
 * Authored small on purpose either way: integer UPscaling of pixel art is
 * lossless, integer downscaling is not.
 */
export const CELL = 80;
/** The foot point inside the cell. Every facing and every animation frame is
 *  anchored here by the pixelizer, so a unit does not jitter between frames.
 *  This is what the blit aligns to the ground line. */
export const ANCHOR_X = 40;
export const ANCHOR_Y = 72;

/** The 8 facings, in the order `dir8Index` returns. */
export const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"] as const;
export type Dir8 = (typeof DIRS)[number];

interface StripEntry {
  file: string;
  frames: number;
  /** Attacks only: index of the frame where the blow lands. */
  hit?: number;
  /** One of a giant's moves: cut down to what is on it, so many px broad and high, the foot point there. */
  box?: [w: number, h: number, ax: number, ay: number];
}
interface UnitManifest {
  /** Cell geometry for THIS unit. Absent on manifests written before the cell
   *  became publishable, which then fall back to the module constants. */
  cell?: number;
  anchor?: [number, number];
  /**
   * How many times the STANDARD size this art was painted at. Absent = 1.
   *
   * A boss is normally standard-size art that the battlefield enlarges
   * (`UnitDef.battleScale`), which doubles its pixels. A boss painted at its
   * battlefield size instead — same pixel density as the units around it —
   * says so here (2), and the blit then does not enlarge it a second time.
   * See blitPixelFrame.
   */
  authoredScale?: number;
  /** Export stamp, appended to the address of this unit's pack as a cache key. */
  version?: number;
  still: Partial<Record<Dir8, string>>;
  /** Optional: manifests exported before idle clips existed have no key. */
  idle?: Partial<Record<Dir8, StripEntry>>;
  walk: Partial<Record<Dir8, StripEntry>>;
  /** Optional: who fights hand to hand runs over long ways (engine/Gait), on the
   *  stride of its walk. Whoever has no such strip walks. */
  run?: Partial<Record<Dir8, StripEntry>>;
  attack: Partial<Record<Dir8, StripEntry>>;
  /** Optional: fire-while-moving strip for ranged units. Only units whose
   *  art has been generated carry the key; everyone else falls back to
   *  `attack` in getPixelFrame, so coverage can grow one unit at a time. */
  walk_attack?: Partial<Record<Dir8, StripEntry>>;
  /** Optional: further attack clips this unit ROTATES through, one per swing,
   *  after `attack` (swing 1 plays `attack`, swing 2 the first of these, and
   *  so on round again). Each is a full set shaped like `attack`. A unit
   *  without the key plays `attack` every swing. See getPixelFrame. */
  attack_alts?: Partial<Record<Dir8, StripEntry>>[];
  /** Optional: the same attacks on the move, in the same order. */
  walk_attack_alts?: Partial<Record<Dir8, StripEntry>>[];
  death: Partial<Record<Dir8, StripEntry>>;
  corpse: Partial<Record<Dir8, string>>;
  /** Optional: a boss's own moves (engine/BossFx), in a larger cell than the rest
   *  of it. See getMoveFrame. */
  moves?: { cell: number; anchor: [number, number]; clips: Record<string, Partial<Record<Dir8, StripEntry>>> };
  /** Optional: what plays round it without a rest. See auraOf. */
  aura?: AuraEntry;
}

/** Strips that run under and over a body on a clock of their own, whatever it is doing
 *  meanwhile. Each hangs on a point of the body. */
interface AuraEntry {
  /** How long each picture shows, and how many there are. */
  ms: number;
  frames: number;
  /** Which picture each step of the loop shows; without it they come one after another. */
  play?: number[];
  /** For each step how much light is round the body itself, 0 to 3 (assets/glow). */
  glow?: { tones: [string, string]; at: number[] };
  /** `dir`: it is there only while the body faces that way. */
  layers: { file: string; cell: number; anchor: [number, number]; pin: "feet" | "chest" | "head" | "staff"; under?: boolean; dir?: Dir8 }[];
  /** Where those points are: for each clip and facing six letters a picture, two each for chest,
   *  head and staff. The first is so many columns right of the feet + 80, the second 40 - rows
   *  under them; blank where it is hidden. */
  pins: Record<string, Partial<Record<Dir8, string>>>;
}

/** A decoded strip: the image plus how many cells sit along it. */
export interface Strip {
  img: HTMLImageElement;
  frames: number;
  /** Attacks only: index of the frame where the blow lands. See getPixelFrame. */
  hit?: number;
  box?: StripEntry["box"];
}

interface LoadedUnit {
  cell: number;
  ax: number;
  ay: number;
  authoredScale: number;
  /** Rows from the ground to the top of the head in each view, for boss-size
   *  art; empty for everybody of ordinary size. */
  tall: Partial<Record<Dir8, number>>;
  /** The same, of everybody. */
  stands: Partial<Record<Dir8, number>>;
  still: Partial<Record<Dir8, HTMLImageElement>>;
  idle: Partial<Record<Dir8, Strip>>;
  walk: Partial<Record<Dir8, Strip>>;
  run: Partial<Record<Dir8, Strip>>;
  attack: Partial<Record<Dir8, Strip>>;
  walk_attack: Partial<Record<Dir8, Strip>>;
  /** Extra attack clips rotated through per swing; empty for most units. */
  attack_alts: Partial<Record<Dir8, Strip>>[];
  walk_attack_alts: Partial<Record<Dir8, Strip>>[];
  death: Partial<Record<Dir8, Strip>>;
  corpse: Partial<Record<Dir8, HTMLImageElement>>;
  moves: Record<string, Partial<Record<Dir8, Strip>>>;
  /** In the order of `AuraEntry.layers`; a gap where one is still to come. */
  aura: HTMLImageElement[];
}

/** `base` is relative ("./") so the built bundle works from a domain root or a
 *  subpath — see the `base` comment in vite.config.ts. */
const ROOT = `${import.meta.env.BASE_URL}sprites/pixel/`;

let manifest: Record<string, UnitManifest> | null = null;
let manifestState: "idle" | "loading" | "done" | "failed" = "idle";
/** Units with every picture here; null = the game has none of it. */
const loaded = new Map<string, LoadedUnit | null>();
const started = new Set<string>();
/** Units with some of theirs, filled as they come. */
const partly = new Map<string, LoadedUnit>();
/** Asked for before the manifest was here; begun the moment it is. */
const early = new Set<string>();
/** Shown before their whole set was here, so whoever painted them must hear of it. */
const missed = new Set<string>();

/**
 * Map a direction vector to one of the 8 facings.
 *
 * Screen space: +x is right, +y is DOWN, so "south" (toward the camera) is +y.
 * Index order matches `DIRS`, walking counter-clockwise on screen from south.
 * A zero-length vector has no meaningful direction and falls back to south.
 */
export function dir8Index(dx: number, dy: number): number {
  if (dx === 0 && dy === 0) return 0;
  // atan2(-dy, dx) puts 0 at east and increases counter-clockwise on screen;
  // rotating by +90deg puts 0 at south, matching DIRS[0].
  const a = Math.atan2(-dy, dx) + Math.PI / 2;
  const i = Math.round(a / ((Math.PI * 2) / 8));
  return ((i % 8) + 8) % 8;
}

/**
 * Resolve a requested facing to the nearest one that actually has art.
 *
 * Units converted under the diagonal-4 scheme ship only se/ne (+ mirrored
 * sw/nw), and death/corpse have always been a subset — every lookup therefore
 * goes through this instead of assuming its exact facing exists. Exact matches
 * resolve to themselves, so full 8-facing units are untouched.
 *
 * Ties (a cardinal between two diagonals) break toward the camera-facing
 * candidate — the southern view is the one the player actually reads — then by
 * `DIRS` index so the pick is deterministic.
 */
export function nearestFacingWithArt(
  arts: Partial<Record<Dir8, unknown>>,
  dir: number
): Dir8 | null {
  const d = ((dir % 8) + 8) % 8;
  if (arts[DIRS[d]] !== undefined) return DIRS[d];
  let best: Dir8 | null = null;
  let bestScore = Infinity;
  for (let i = 0; i < 8; i++) {
    if (arts[DIRS[i]] === undefined) continue;
    const ring = Math.min((i - d + 8) % 8, (d - i + 8) % 8);
    const fromSouth = Math.min(i, 8 - i);
    // Ring distance dominates, then southernness, then index — strictly
    // ordered so no two candidates ever score equal.
    const score = ring * 100 + fromSouth * 10 + i;
    if (score < bestScore) {
      bestScore = score;
      best = DIRS[i];
    }
  }
  return best;
}

/** True once the manifest is here; asking for it starts it loading. */
function haveManifest(): boolean {
  if (manifestState === "idle") {
    manifestState = "loading";
    // ⚠ `no-cache` REVALIDATES (it does not skip the cache). The sprite
    // filenames are stable across exports, so this tiny JSON is the only thing
    // that can tell the client its images went stale — serving it from cache
    // would hide a geometry change behind old art. See the version note below.
    void insist(() =>
      fetch(`${ROOT}manifest.json`, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : Promise.reject(new Error("no manifest"))))
    )
      .then((m) => {
        manifest = m;
        manifestState = "done";
        // ⚠ Whoever asked before now was turned away, and a canvas that is
        // painted once does not ask twice: the Collection used to stand empty
        // until it was opened.
        stancesWanted.forEach(askStance);
        stancesWanted.clear();
        if (everybody) preloadEverybody();
        early.forEach(ensureLoaded);
        early.clear();
        goOn();
      })
      .catch(() => {
        // No manifest = no units anywhere. Asked for again by whoever draws next.
        manifestState = "failed";
        setTimeout(() => {
          if (manifestState === "failed") manifestState = "idle";
          notifyLoad();
        }, AGAIN_MS);
      });
  }
  return manifestState === "done" && !!manifest;
}

/** Kick off manifest + asset loading. Safe to call every frame. */
function ensureLoaded(defId: string): LoadedUnit | null {
  if (!haveManifest() || !manifest) {
    early.add(defId);
    return null;
  }

  const cached = loaded.get(defId);
  if (cached !== undefined) return cached;
  if (!manifest[defId]) {
    loaded.set(defId, null);
    return null;
  }
  if (!started.has(defId)) {
    started.add(defId);
    void loadUnit(defId, manifest[defId]);
  }
  return null;
}

// ---------------------------------------------------------------------------
// How a unit stands in the menus: facing us, breathing. That is ONE picture of
// its fifty, so everybody's is in a pack that comes first, and a page full of
// units is ready at once. The other pictures follow by themselves, a few units
// at a time, so that a battle finds them here.
// ---------------------------------------------------------------------------
const stances = new Map<string, LoadedUnit>();
const stancesAsked = new Set<string>();
const stancesWanted = new Set<string>();
const openStances = () => fromPack(`${ROOT}stances.pack?v=${__ART_VERSION__}`);
let stancePicture = openStances();
let stancesDue = 0;
/** Whose other pictures are still to come, in order. */
let queue: string[] = [];
let busy = 0;
const AT_ONCE = 2;
/** Everybody's stance was asked for before the manifest was here. */
let everybody = false;
/** Goes up when everything is forgotten: what was on its way then is not counted. */
let era = 0;

function goOn(): void {
  // After every stance, or they would have to share the line.
  while (manifest && stancesDue === 0 && busy < AT_ONCE && queue.length > 0) {
    const id = queue.shift()!;
    if (loaded.has(id) || started.has(id) || !manifest[id]) continue;
    started.add(id);
    busy++;
    const mine = era;
    void loadUnit(id, manifest[id]).then(() => {
      if (mine !== era) return;
      busy--;
      goOn();
    });
  }
}

const geometry = (m: UnitManifest): LoadedUnit => ({
  cell: m.cell ?? CELL,
  ax: m.anchor?.[0] ?? ANCHOR_X,
  ay: m.anchor?.[1] ?? ANCHOR_Y,
  authoredScale: m.authoredScale ?? 1,
  tall: {},
  stands: {},
  still: {}, idle: {}, walk: {}, run: {}, attack: {}, walk_attack: {}, death: {},
  attack_alts: (m.attack_alts ?? []).map(() => ({})),
  walk_attack_alts: (m.walk_attack_alts ?? []).map(() => ({})),
  corpse: {},
  moves: Object.fromEntries(Object.keys(m.moves?.clips ?? {}).map((clip) => [clip, {}])),
  aura: [],
});

function askStance(defId: string): void {
  if (stancesAsked.has(defId)) return;
  if (!haveManifest() || !manifest) {
    stancesWanted.add(defId);
    return;
  }
  stancesAsked.add(defId);
  const m = manifest[defId];
  if (!m || loaded.has(defId)) return;
  const di = nearestFacingWithArt(m.idle ?? {}, 0);
  const ds = nearestFacingWithArt(m.still, 0);
  const strip = di ? m.idle![di] : undefined;
  const file = strip?.file ?? (ds ? m.still[ds] : undefined);
  if (!file) return;
  stancesDue++;
  const mine = era;
  // (What plays round it comes along; without that it can still be seen.)
  const round = Promise.all((m.aura?.layers ?? []).map((l) => (l.dir && l.dir !== (di ?? ds) ? null : stancePicture(l.file).catch(() => null))));
  Promise.all([stancePicture(file), round])
    .then(
      ([img, aura]) => {
        if (mine !== era) return;
        const out = geometry(m);
        aura.forEach((p, k) => p && (out.aura[k] = p));
        hang(m, out, img, "idle", di ?? ds!);
        if (di && strip) out.idle[di] = { img, frames: strip.frames };
        else if (ds) out.still[ds] = img;
        measure(defId, out, [["s", img]]);
        stances.set(defId, out);
      },
      () => {
        if (mine === era) setTimeout(() => mine === era && stancesAsked.delete(defId), AGAIN_MS);
      }
    )
    .finally(() => {
      if (mine !== era) return;
      stancesDue--;
      notifyLoad();
      goOn();
    });
}

/** Have these stand ready before any page shows them. */
export function preloadStances(ids: readonly string[]): void {
  ids.forEach(askStance);
}

/** One picture of everybody there is, monsters too: whoever comes in to a battle
 *  can be seen from the first moment. */
export function preloadEverybody(): void {
  everybody = true;
  if (haveManifest() && manifest) Object.keys(manifest).forEach(askStance);
}

/** These are off to battle next: the rest of their pictures come first. */
export function fetchFirst(ids: readonly string[]): void {
  queue = [...ids, ...queue.filter((id) => !ids.includes(id))];
  goOn();
}

/** `defId` as it stands in the menus, `phase` through its breath. Null until
 *  that one picture is here. */
export function getStance(defId: string, phase: number): PixelFrame | null {
  const all = loaded.get(defId);
  if (all) return getPixelFrame(defId, 0, "idle", phase);
  askStance(defId);
  if (all === undefined && !started.has(defId) && !queue.includes(defId)) {
    queue.push(defId);
    goOn();
  }
  const unit = stances.get(defId);
  return unit ? standing(unit, 0, phase) : null;
}

/** How many of them are on their way (boot/drawn waits for them). */
export const stancesComing = (): number => (manifestState === "failed" ? 0 : stancesDue + stancesWanted.size);

/** Is there anything of it to draw in a battle? (Asks for it.) */
export function canBeSeen(defId: string): boolean {
  askStance(defId);
  return !!soFar(defId) || loaded.has(defId) || (!!manifest && !manifest[defId]);
}

/** True once `getStance` has something to show. */
export const hasStance = (defId: string): boolean => !!loaded.get(defId) || stances.has(defId);
/** Every picture of it is here; asked for on the spot if nobody has yet. */
export const allHere = (defId: string): boolean => ensureLoaded(defId) !== null;

/** The health bar's usual place clears anybody up to this tall (the Orc is 62). */
const NORMAL_TALL = 64;
/** Not that tall, but on a big screen, where the art is drawn larger, the usual bar
 *  would cross their head, or what is over it: a halo, the tips of a crown. */
const REACHES_UP = new Set(["eclipse_herald", "ancient_automaton", "shadow_wraith", "penitent", "den_bruiser", "silencer"]);
/** Whose blade stands far over its head from some sides: how tall it is itself. The bar stays
 *  over the helmet, and does not jump with the blade as it turns. (The Orc's stays where it
 *  has always been: the point of the new axe is a hand higher than the old one's.) */
const ITSELF: Record<string, number> = { warrior_epic: 50, warrior_legendary: 50, orc_epic: 64, orc_legendary: 64, ogre_rare: 64, ogre_epic: 65, ogre_legendary: 72 };

/** The first row of a picture with anything on it. */
function firstRow(img: HTMLImageElement): number {
  const cv = document.createElement("canvas");
  cv.width = img.naturalWidth;
  cv.height = img.naturalHeight;
  const c = cv.getContext("2d", { willReadFrequently: true })!;
  c.drawImage(img, 0, 0);
  const px = c.getImageData(0, 0, cv.width, cv.height).data;
  for (let i = 3; i < px.length; i += 4) if (px[i] > 60) return Math.floor(i / 4 / cv.width);
  return cv.height;
}

/** How tall the big ones stand, so that a health bar clears their heads. */
function measure(defId: string, out: LoadedUnit, views: [Dir8, HTMLImageElement][]): void {
  const special = out.authoredScale > 1 || REACHES_UP.has(defId);
  // One picture is too few to tell a tall one of ordinary make by.
  if (!special && views.length < 2) return;
  try {
    const high = views.map(([d, img]) => [d, Math.min(out.ay - firstRow(img), ITSELF[defId] ?? Infinity)] as const);
    out.stands = Object.fromEntries(high);
    if (special || high.some(([, rows]) => rows > NORMAL_TALL)) out.tall = Object.fromEntries(high);
  } catch {
    // No canvas to spare: the bar sits where everybody's does.
  }
}

async function loadUnit(defId: string, m: UnitManifest): Promise<void> {
  // ⚠ Cache key. The pack's name never changes between exports, so without
  // this a returning player pairs CACHED IMAGES with a FRESH manifest — and
  // the manifest is what says how big a cell is. When the cell went 64 -> 80
  // that combination read the old 512x64 strips at 80px offsets: garbage
  // frames, some of them completely blank. Hit during verification, and it
  // would have shipped silently.
  // (build/packs.ts writes the same stamp: the first loading must fetch this
  // very address.)
  const v = m.version ? `?v=${m.version}` : "";
  // What came the last time stays: only what is missing is asked for again.
  const before = partly.get(defId);
  const out = before ?? geometry(m);
  partly.set(defId, out);
  const pack = openPack(`${ROOT}${defId}.pack${v}`, !!before);
  const picture = async (file: string) => imageOf(await pack, file);
  const jobs: Promise<void>[] = [];
  const ones = (files: Partial<Record<Dir8, string>>, into: Partial<Record<Dir8, HTMLImageElement>>) => {
    for (const [d, file] of Object.entries(files) as [Dir8, string][])
      if (!into[d]) jobs.push(picture(file).then((img) => void (into[d] = img)));
  };
  const strips = (set: Partial<Record<Dir8, StripEntry>> | undefined, into: Partial<Record<Dir8, Strip>>, clip: string) => {
    // `?? {}` covers a manifest exported before that motion existed.
    for (const [d, { file, frames, hit, box }] of Object.entries(set ?? {}) as [Dir8, StripEntry][])
      if (!into[d]) jobs.push(picture(file).then((img) => (hang(m, out, img, clip, d), void (into[d] = { img, frames, hit, box }))));
  };
  ones(m.still, out.still);
  const stills = [...jobs];
  ones(m.corpse, out.corpse);
  for (const kind of ["idle", "walk", "run", "attack", "walk_attack", "death"] as const) strips(m[kind], out[kind], kind);
  for (const kind of ["attack_alts", "walk_attack_alts"] as const) (m[kind] ?? []).forEach((set, k) => strips(set, out[kind][k], `${kind === "attack_alts" ? "attack" : "walk_attack"}${k + 2}`));
  for (const [clip, set] of Object.entries(m.moves?.clips ?? {})) strips(set, out.moves[clip], clip);
  m.aura?.layers.forEach(({ file }, k) => void (out.aura[k] ?? jobs.push(picture(file).then((img) => void (out.aura[k] = img)))));

  const mine = era;
  void Promise.allSettled(stills).then(() => measure(defId, out, Object.entries(out.still) as [Dir8, HTMLImageElement][]));
  const lost = (await Promise.allSettled(jobs)).some((r) => r.status === "rejected");
  if (mine !== era) return;
  if (lost) {
    // It is drawn from what did come. The rest is asked for again in a while.
    setTimeout(() => {
      if (mine !== era) return;
      started.delete(defId);
      stancesAsked.delete(defId);
      notifyLoad();
    }, AGAIN_MS);
  } else {
    loaded.set(defId, out);
    partly.delete(defId);
  }
  // The menus have its stance already, and look no different for the rest.
  if (missed.delete(defId) || !stances.has(defId)) notifyLoad();
}

// ---------------------------------------------------------------------------
// Load notifications.
//
// ⚠ WHY: art decodes ASYNCHRONOUSLY. `getPixelFrame` returns null until a
// unit has a picture, so anything that paints a canvas ONCE — the collection
// cards, the warband pedestals, the reward panel — can paint nobody
// and then keep it that way, because nothing tells React the art has arrived.
// The battle canvas never showed this: it repaints every rAF, so it picks the
// art up on the next frame regardless.
//
// Listeners fire when a unit finishes loading (successfully or not): through
// `useSpriteEpoch`, this is what lets a one-shot canvas know it must repaint.
// ---------------------------------------------------------------------------
const loadListeners = new Set<() => void>();

/** While stances are still coming they are told of together: every ring
 *  repaints every card. */
const RING_MS = 150;
let bell: ReturnType<typeof setTimeout> | null = null;
function notifyLoad(): void {
  if (stancesDue > 0) {
    bell ??= setTimeout(ring, RING_MS);
    return;
  }
  ring();
}
function ring(): void {
  if (bell !== null) clearTimeout(bell);
  bell = null;
  for (const cb of [...loadListeners]) cb();
}

/** Subscribe to "a unit's pixel art finished loading". Returns an unsubscribe. */
export function subscribeSpriteLoad(cb: () => void): () => void {
  loadListeners.add(cb);
  return () => loadListeners.delete(cb);
}

/** What to draw this frame: a source image plus which cell of it to take. */
export interface PixelFrame {
  img: HTMLImageElement;
  /** Left edge of the cell within `img`, in sprite pixels. */
  sx: number;
  /**
   * This unit's cell geometry, straight from the manifest.
   *
   * Carried per frame rather than read from the module constants so the two can
   * never drift: the pixelizer decides the cell size and anchor, publishes them
   * in the manifest, and the blit uses exactly what it was given. Widening the
   * cell then needs no code change here at all, and two units may legitimately
   * ship different sizes.
   */
  cell: number;
  /** Not as high as it is broad (`StripEntry.box`). */
  high?: number;
  /** Foot point inside the cell — what the blit aligns to the ground line. */
  ax: number;
  ay: number;
  /** The manifest's `authoredScale` (1 for standard-size art). */
  authoredScale: number;
}

/**
 * Pick the sprite cell for a unit's current direction and animation state.
 *
 * `null` means there is not one picture of it yet. While only some are here, it
 * walks and fights in the views it has and stands still in the others.
 *
 * `phase` is 0..1 through the current animation; the caller owns timing so this
 * stays a pure lookup.
 *
 * `swings` is how many basic attacks the unit has made so far (the sim's
 * `attackCount`, read only). It matters only to a unit with `attack_alts`,
 * which plays a different attack clip on each swing in turn. Whoever does not
 * take them in turn says which clip the last swing had and which the next one
 * has (0 the main one).
 */
export function getPixelFrame(
  defId: string,
  dir: number,
  state: "idle" | "walk" | "run" | "attack" | "walk_attack" | "dead",
  phase: number,
  swings: number | { landed: number; next: number } = 0
): PixelFrame | null {
  const whole = ensureLoaded(defId);
  const unit = whole ?? soFar(defId);
  if (!whole) missed.add(defId);
  if (!unit) return null;
  const m = manifest?.[defId];
  // Spread onto every frame this function returns, so the blit never has to
  // guess the geometry or read a module constant that may not match the asset.
  const geom = geomOf(unit);

  if (state === "dead") {
    // Death runs ONCE and holds on its last frame, which is the corpse pose —
    // the corpse sprite is cut from it, so there is nothing to cross-fade.
    // It fell, so any view of it falling beats one of it on its feet.
    const dd = nearestFacingWithArt(unit.death, dir);
    const strip = dd ? unit.death[dd] : undefined;
    if (strip) {
      const i = Math.min(strip.frames - 1, Math.floor(phase * strip.frames));
      return { img: strip.img, sx: i * unit.cell, ...geom };
    }
    const dc = nearestFacingWithArt(unit.corpse, dir);
    const corpse = dc ? unit.corpse[dc] : undefined;
    if (corpse) return { img: corpse, sx: 0, ...geom };
    // No death art at all — fall through to the standing still rather than
    // drawing nothing.
  }

  if (state === "attack" || state === "walk_attack") {
    // Fire-while-moving (ranged kiting/advancing) is attack-timed, so all of
    // this applies to it identically; a unit without walk_attack art plays the
    // plain attack — coverage is per-unit.
    const kind = state === "walk_attack" && facing(m?.walk_attack, unit.walk_attack, dir) ? state : "attack";
    const alts = `${kind}_alts` as const;
    // A unit with `attack_alts` rotates clips, one per swing. The blow that
    // just landed is swing number `swings`, and its clip owns the frames from
    // the hit to the end (the recovery). The frames before the hit are the
    // wind-up for the NEXT swing, so they come from the next clip in the
    // rotation: otherwise a slash would wind up and a stab would land. Every
    // clip starts and ends on the same carry pose, so the hand-over is clean.
    const sets = unit[alts].length ? [unit[kind], ...unit[alts]] : null;
    const [landed, next] = typeof swings === "number" ? [swings - 1, swings] : [swings.landed, swings.next];
    const pick = (swing: number): Strip | undefined => {
      const n = sets ? Math.max(0, swing) % sets.length : 0;
      const set = sets ? sets[n] : unit[kind];
      const d = facing(n ? m?.[alts]?.[n - 1] : m?.[kind], set, dir);
      // A facing missing from an alternate falls back to the main clip.
      if (d) return set[d];
      const d0 = facing(m?.[kind], unit[kind], dir);
      return d0 ? unit[kind][d0] : undefined;
    };
    const strip = pick(landed);
    if (strip) {
      // ⚠ Phase 0 is the moment the blow LANDS — the sim deals damage the tick
      // the attack cooldown re-arms, and the renderer derives phase from that
      // cooldown. So the strike frame is rotated onto phase 0 rather than the
      // clip simply starting there.
      //
      // Playing 0..n from the hit would show wind-up AFTER the damage number,
      // which reads as the ogre reacting to its own hit. Rotating means the
      // blow is on frame `hit` exactly when damage applies, recovery follows,
      // and the wind-up plays out the tail of the interval leading into the
      // NEXT swing — which is what the wind-up is for.
      //
      // The two clips need not strike in the same picture (a staff that glows
      // up lets go later than a hand that throws). The time before and after
      // the blow is the main clip's (`afterBlow`: a slow unit stands in
      // between), so each picture of the one's recovery and of the other's
      // wind-up gets its share of that.
      const winds = (sets && pick(next)) || strip;
      const after = strip.frames - (strip.hit ?? 0);
      const split = 1 - (pick(0)?.hit ?? 0) / strip.frames;
      const share = (part: number, of: number) => Math.max(0, Math.min(of - 1, Math.floor(part * of + 1e-9)));
      const at =
        phase < split || !winds.hit
          ? { img: strip.img, sx: ((strip.hit ?? 0) + share(phase / split, after)) * unit.cell }
          : { img: winds.img, sx: share((phase - split) / (1 - split), winds.hit) * unit.cell };
      return { ...at, ...geom };
    }
  }

  if (state === "walk" || state === "run") {
    const dr = state === "run" && m?.run ? facing(m.run, unit.run, dir) : null;
    const dw = facing(m?.walk, unit.walk, dir);
    const strip = dr ? unit.run[dr] : dw ? unit.walk[dw] : undefined;
    if (strip) {
      // A walk LOOPS, so wrap rather than clamping to the last frame the way a
      // one-shot attack or death does.
      const i = Math.floor(phase * strip.frames) % strip.frames;
      return { img: strip.img, sx: i * unit.cell, ...geom };
    }
  }

  return standing(unit, dir, state === "idle" ? phase : null, !whole);
}

/** Which of its attacks its last swing was, of those it takes in turn: 0 the main one. */
export const attackOf = (defId: string, swings: number): number =>
  Math.max(0, swings - 1) % (1 + (manifest?.[defId]?.attack_alts?.length ?? 0));

/** How much of the pictures of its attack come after the blow has landed, 0..1. */
export function afterBlow(defId: string): number {
  const s = manifest?.[defId]?.attack?.s;
  return s ? 1 - (s.hit ?? 0) / s.frames : 5 / 8;
}

/** Frame `i` of one of a boss's own moves; null if it has no such clip (yet). */
export function getMoveFrame(defId: string, dir: number, clip: string, i: number): PixelFrame | null {
  const unit = ensureLoaded(defId) ?? soFar(defId);
  const m = manifest?.[defId]?.moves;
  // (Its ordinary standing, running, or its attack, picture by picture.)
  if (unit && (clip === "idle" || clip === "walk" || clip === "attack" || (clip === "death" && !m?.clips.death))) {
    const own = facing(manifest?.[defId]?.[clip], unit[clip], dir);
    const strip = own ? unit[clip][own] : undefined;
    return strip ? { img: strip.img, sx: (clip === "death" ? Math.min(i, strip.frames - 1) : i % strip.frames) * unit.cell, ...geomOf(unit) } : null;
  }
  // (Its second attack, for one that has no move of that name.)
  if (unit && clip === "attack2" && !m?.clips.attack2) {
    const own = facing(manifest?.[defId]?.attack_alts?.[0], unit.attack_alts[0] ?? {}, dir);
    const strip = own ? unit.attack_alts[0][own] : undefined;
    return strip ? { img: strip.img, sx: Math.min(i, strip.frames - 1) * unit.cell, ...geomOf(unit) } : null;
  }
  if (!unit || !m) return null;
  const d = facing(m.clips[clip], unit.moves[clip] ?? {}, dir);
  const strip = d ? unit.moves[clip][d] : undefined;
  if (!strip) return null;
  const at = Math.max(0, Math.min(strip.frames - 1, i));
  if (strip.box) {
    const [w, h, ax, ay] = strip.box;
    return { img: strip.img, sx: at * w, cell: w, high: h, ax, ay, authoredScale: unit.authoredScale };
  }
  return { img: strip.img, sx: at * m.cell, cell: m.cell, ax: m.anchor[0], ay: m.anchor[1], authoredScale: unit.authoredScale };
}

const hung = new WeakMap<HTMLImageElement, { aura: AuraEntry; images: HTMLImageElement[]; at: string; d: Dir8 }>();
/** Each of its strips knows where on it those of its aura hang. */
function hang(m: UnitManifest, unit: LoadedUnit, img: HTMLImageElement, clip: string, d: Dir8): void {
  const at = m.aura?.pins[clip]?.[d];
  if (m.aura && at) hung.set(img, { aura: m.aura, images: unit.aura, at, d });
}
/** Something plays round it all the time, faster than it breathes. */
export const hasAura = (defId: string): boolean => !!manifest?.[defId]?.aura;
const PINS = { feet: -1, chest: 0, head: 2, staff: 4 } as const;
/** What plays round the body in this picture of it, at so many milliseconds: what goes under it
 *  and what goes over it, and the light on it. Null for one with nothing round it, and for one that has fallen. */
export function auraOf(frame: PixelFrame, ms: number): { under: PixelFrame[]; over: PixelFrame[]; glow: Glow | null } | null {
  const on = hung.get(frame.img);
  if (!on) return null;
  const { aura, images, at, d } = on;
  const step = Math.floor(ms / aura.ms) % (aura.play?.length ?? aura.frames);
  const now = aura.play?.[step] ?? step;
  const level = aura.glow?.at[step] ?? 0;
  const of = Math.round(frame.sx / frame.cell) * 6;
  const out: { under: PixelFrame[]; over: PixelFrame[]; glow: Glow | null } = { under: [], over: [], glow: level ? { level, tones: aura.glow!.tones } : null };
  aura.layers.forEach(({ cell, anchor, pin, under, dir }, k) => {
    const from = of + PINS[pin];
    if (!images[k] || (dir && dir !== d) || (pin !== "feet" && (at[from] ?? " ") === " ")) return;
    const [x, y] = pin === "feet" ? [0, 0] : [at.charCodeAt(from) - 80, 40 - at.charCodeAt(from + 1)];
    out[under ? "under" : "over"].push({ img: images[k], sx: now * cell, cell, ax: anchor[0] - x, ay: anchor[1] - y, authoredScale: frame.authoredScale });
  });
  return out;
}

/** Picture `i` of its ordinary attack; as long as that is not here, the unit as it stands. */
export const getAttackFrame = (defId: string, dir: number, i: number): PixelFrame | null =>
  getMoveFrame(defId, dir, "attack", i) ?? getPixelFrame(defId, dir, "idle", 0);

const reach = new WeakMap<HTMLImageElement, number>();
/** The most of it there is above the ground in one of its moves (a head thrown back, arms
 *  up), in sprite pixels; 0 if it has no such clip. */
export function moveHeight(defId: string, dir: number, clip: string): number {
  const f = getMoveFrame(defId, dir, clip, 0);
  if (!f) return 0;
  let high = reach.get(f.img);
  if (high === undefined) {
    try {
      high = f.ay - firstRow(f.img);
    } catch {
      high = 0;
    }
    reach.set(f.img, high);
  }
  return high;
}

/** What there is of a unit whose set is not complete. */
function soFar(defId: string): LoadedUnit | null {
  const some = partly.get(defId);
  if (some && (Object.keys(some.still).length || Object.keys(some.idle).length)) return some;
  return stances.get(defId) ?? null;
}

/** The view to draw a motion from: the one it would be with every picture here,
 *  or none. Better to stand still than to hit out at somebody behind you. */
function facing(all: Partial<Record<Dir8, unknown>> | undefined, here: Partial<Record<Dir8, unknown>>, dir: number): Dir8 | null {
  const d = nearestFacingWithArt(all ?? here, dir);
  return d && here[d] !== undefined ? d : null;
}

const geomOf = (unit: LoadedUnit) => ({
  cell: unit.cell,
  ax: unit.ax,
  ay: unit.ay,
  authoredScale: unit.authoredScale,
});

/** Its idle clip `phase` through, or (null, or no clip) its still. `late`: some of
 *  it is not here yet, and a still that is turned the right way beats a clip that
 *  is not. */
function standing(unit: LoadedUnit, dir: number, phase: number | null, late = false): PixelFrame | null {
  const geom = geomOf(unit);
  const di = nearestFacingWithArt(unit.idle, dir);
  const ds = nearestFacingWithArt(unit.still, dir);
  const strip = di ? unit.idle[di] : undefined;
  if (phase !== null && strip && !(late && di !== DIRS[dir] && ds === DIRS[dir])) {
    // Idle LOOPS, so wrap like the walk rather than clamping to the last
    // frame. The exporter drops the head of the clip so frame 0 and the last
    // frame agree, which is what stops the wrap from popping.
    const i = Math.floor(phase * strip.frames) % strip.frames;
    return { img: strip.img, sx: i * unit.cell, ...geom };
  }
  // Anything unmatched, and any facing with no clip for this state: the
  // nearest directional still. With none here yet, the clip's first frame.
  const img = (ds ? unit.still[ds] : undefined) ?? strip?.img;
  return img ? { img, sx: 0, ...geom } : null;
}

/** How many sprite pixels a boss painted at its own size, or a beast taller
 *  than any ordinary unit, stands above the ground in that view (index into
 *  `DIRS`); 0 for everybody else, and until its art is in. */
export function bigSpriteHeight(defId: string, dir = 0): number {
  const tall = (loaded.get(defId) ?? soFar(defId))?.tall;
  return tall?.[DIRS[dir]] ?? tall?.s ?? 0;
}

/** How many sprite pixels anybody stands above the ground in that view; 0 until its art is in. */
export function spriteHeight(defId: string, dir = 0): number {
  const rows = (loaded.get(defId) ?? soFar(defId))?.stands;
  return rows?.[DIRS[dir]] ?? rows?.s ?? 0;
}

/** The room a big body's pictures need round its feet, in sprite pixels: the larger of its
 *  own cell and its moves'. Null for everybody on an ordinary cell. */
export function roomOf(defId: string): { side: number; up: number; down: number } | null {
  const e = manifest?.[defId];
  if (!e) return null;
  const cells = [{ cell: e.cell ?? CELL, foot: e.anchor?.[1] ?? ANCHOR_Y }, ...(e.moves ? [{ cell: e.moves.cell, foot: e.moves.anchor[1] }] : [])];
  if (cells.every((c) => c.cell <= CELL)) return null;
  return {
    side: Math.max(...cells.map((c) => c.cell / 2)),
    up: Math.max(...cells.map((c) => c.foot)),
    down: Math.max(...cells.map((c) => c.cell - c.foot)),
  };
}

/** Test/dev hook: forget everything so a reload re-requests the assets. */
export function resetPixelSprites(): void {
  loaded.clear();
  started.clear();
  partly.clear();
  everybody = false;
  for (const s of [early, missed, stances, stancesAsked, stancesWanted]) s.clear();
  stancePicture = openStances();
  queue = [];
  busy = stancesDue = 0;
  era++;
  manifest = null;
  manifestState = "idle";
}
