// ============================================================================
// Units as they stand about in the menus: the battle's own sprites, one art
// pixel to one of ours, breathing on the shared clock.
// ============================================================================

import { inLight } from "@/assets/glow";
import { auraOf, getPixelFrame, getStance, hasAura, hasStance, type PixelFrame } from "@/assets/imageSprites";
import { wornBody } from "@/assets/wardrobe";
import { DRAWN_AS, VISAGE_IDS } from "@/data/units";
import { inViolet } from "@/engine/RuneFx";
import type { Ctx } from "@/components/pixel/kit";

/** A sheet turned to stone: the padlocked, and those who can't take a place. */
const stone = new WeakMap<HTMLImageElement, HTMLCanvasElement>();
const RAMP = [[17, 17, 24], [28, 28, 37], [42, 42, 53], [61, 62, 74], [86, 88, 101]];
function greyed(img: HTMLImageElement): HTMLCanvasElement {
  const done = stone.get(img);
  if (done) return done;
  const c = document.createElement("canvas");
  c.width = img.width;
  c.height = img.height;
  const g = c.getContext("2d")!;
  g.drawImage(img, 0, 0);
  const all = g.getImageData(0, 0, c.width, c.height);
  const d = all.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 128) {
      d[i + 3] = 0;
      continue;
    }
    const l = d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11;
    const tone = RAMP[l < 26 ? 0 : l < 60 ? 1 : l < 105 ? 2 : l < 160 ? 3 : 4];
    d.set(tone, i);
    d[i + 3] = 255;
  }
  g.putImageData(all, 0, 0);
  stone.set(img, c);
  return c;
}

let cut: HTMLCanvasElement | null = null;
/** The one frame, filled with a single colour. */
function shape(src: CanvasImageSource, sx: number, cell: number, colour: string): HTMLCanvasElement {
  cut ??= document.createElement("canvas");
  cut.width = cell;
  cut.height = cell;
  const g = cut.getContext("2d")!;
  g.drawImage(src, sx, 0, cell, cell, 0, 0, cell, cell);
  g.globalCompositeOperation = "source-in";
  g.fillStyle = colour;
  g.fillRect(0, 0, cell, cell);
  g.globalCompositeOperation = "source-over";
  return cut;
}

/** Whoever has become too big for the boxes of the menus has a smaller picture of the same look for
 *  them (never the big one squeezed: its pixels would tear). On a pedestal, in the alcove of its own
 *  page and in a fight it stands as big as it is. */
const IN_A_BOX: Record<string, string> = { ogre_epic: "ogre_epic_box", ogre_legendary: "ogre_legendary_box", trickster_legendary: "trickster_legendary_box" };
export const boxOf = (body: string): string => IN_A_BOX[body] ?? body;
/** The picture it stands in a box of the menus with. */
export const boxedBody = (id: string): string => boxOf(wornBody(id));

/** Where a unit stands still, the lightning round it does too: in the picture where it runs round
 *  him and not across him. */
const STILL = 10 * 40;
/** What plays round it (assets/imageSprites auraOf), under or over it. */
function around(g: Ctx, f: PixelFrame, which: "under" | "over", X: number, Y: number, t: number): void {
  for (const a of auraOf(f, t ? t * 1000 : STILL)?.[which] ?? []) g.drawImage(a.img, a.sx, 0, a.cell, a.cell, X - a.ax, Y - a.ay, a.cell, a.cell);
}
/** The body with the light on it that what plays round it gives. */
function inItsLight(f: PixelFrame, t: number): PixelFrame {
  const glow = auraOf(f, t ? t * 1000 : STILL)?.glow;
  return glow ? inLight(f, glow) : f;
}
/** How often a picture with these in it is painted: `fps`, or as often as what plays round one of them needs. */
export const paceOf = (fps: number, ids: readonly (string | null | undefined)[]): number => (fps && ids.some((id) => id && hasAura(wornBody(id))) ? Math.max(fps, 21) : fps);

export interface Stance {
  /** It stands in a box: a card, a page of a book, a frame. */
  boxed?: boolean;
  /** Frames it runs ahead of the clock, so a row of them doesn't breathe as one. */
  lag?: number;
  grey?: boolean;
  /** A line of light round it: it is the chosen one. */
  lit?: boolean;
}
/** Stands `id` on (x, foot) as it is at `t`. False until its art is here. */
export function drawUnit(g: Ctx, id: string, x: number, foot: number, t: number, { lag = 0, grey, lit, boxed }: Stance = {}): boolean {
  const f = getStance(boxed ? boxedBody(id) : wornBody(id), grey ? 0 : ((t * 7 + 0.01 + lag) / 8) % 1);
  if (!f) return false;
  const src = grey ? greyed(f.img) : f.img;
  const [X, Y] = [Math.round(x) - f.ax, Math.round(foot) - f.ay];
  if (lit) {
    const edge = shape(src, f.sx, f.cell, "#ffd978");
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) g.drawImage(edge, X + dx, Y + dy);
  }
  if (!grey) around(g, f, "under", X + f.ax, Y + f.ay, t);
  const b = grey ? f : inItsLight(f, t);
  g.drawImage(grey ? src : b.img, b.sx, 0, b.cell, b.cell, X + f.ax - b.ax, Y + f.ay - b.ay, b.cell, b.cell);
  if (!grey) around(g, f, "over", X + f.ax, Y + f.ay, t);
  return true;
}

/** One look of a unit, whatever it wears now (data/promotions lookOf). `white`: how much of
 *  it is light, 0 to 1. */
export function drawBody(g: Ctx, body: string, x: number, foot: number, t: number, white = 0): boolean {
  const f = getStance(body, ((t * 7 + 0.01) / 8) % 1);
  if (!f) return false;
  const [X, Y] = [Math.round(x) - f.ax, Math.round(foot) - f.ay];
  around(g, f, "under", X + f.ax, Y + f.ay, t);
  const b = inItsLight(f, t);
  g.drawImage(b.img, b.sx, 0, b.cell, b.cell, X + f.ax - b.ax, Y + f.ay - b.ay, b.cell, b.cell);
  around(g, f, "over", X + f.ax, Y + f.ay, t);
  if (white > 0) {
    g.save();
    g.globalAlpha = white;
    g.drawImage(shape(f.img, f.sx, f.cell, "#fff6dc"), X, Y);
    g.restore();
  }
  return true;
}

let limp: HTMLCanvasElement | null = null;
/** In the hand at (x, y), which has it `grip` rows under the top of its head (by the
 *  collar): its legs kick (its own walk, in a hurry), and it wriggles, more and more
 *  away from the hand. `lean`: columns its feet trail behind as it is carried about;
 *  `still`: it hangs there quietly. Each row of it is pushed
 *  aside by whole pixels, so none is ever torn or blurred. */
export function drawHeld(g: Ctx, id: string, x: number, y: number, t: number, lean = 0, still = false, grip = GRIP): boolean {
  const f = (!still && hasStance(wornBody(id)) && getPixelFrame(wornBody(id), 0, "walk", (t * 2.1) % 1)) || getStance(wornBody(id), 0);
  if (!f) return false;
  const tall = Math.max(1, heightOf(id));
  const pad = SWING + 1;
  limp ??= document.createElement("canvas");
  limp.width = f.cell + 2;
  limp.height = f.cell + 2;
  const c = limp.getContext("2d")!;
  const edge = shape(f.img, f.sx, f.cell, "#ffd978");
  around(c, f, "under", 1 + f.ax, 1 + f.ay, t);
  for (const [dx, dy] of [[0, 1], [2, 1], [1, 0], [1, 2]]) c.drawImage(edge, dx, dy);
  c.drawImage(f.img, f.sx, 0, f.cell, f.cell, 1, 1, f.cell, f.cell);
  around(c, f, "over", 1 + f.ax, 1 + f.ay, t);
  const collar = f.ay - tall + grip;
  for (let j = 0; j < limp.height; j++) {
    const down = (j - 1 - collar) / tall;
    const push = down < 0 ? -down * 0.6 : down;
    const kick = still ? 0 : Math.sin(t * 15 - down * 2.6) * 4.6 * push + Math.sin(t * 6.3) * 2.2 * down;
    const aside = Math.max(-pad, Math.min(pad, Math.round(kick - lean * down * Math.abs(down))));
    g.drawImage(limp, 0, j, limp.width, 1, Math.round(x) - f.ax - 1 + aside, Math.round(y) - collar - 1 + j, limp.width, 1);
  }
  return true;
}
/** Rows under the top of its head to its collar, and the farthest a row swings. */
export const GRIP = 9;
export const SWING = 17;

/** Only the shape of it, in one colour: a creature not met yet. */
export function shadowOf(g: Ctx, id: string, x: number, foot: number, colour: string): boolean {
  const f = getStance(boxedBody(id), 0);
  if (!f) return false;
  g.drawImage(shape(f.img, f.sx, f.cell, colour), Math.round(x) - f.ax, Math.round(foot) - f.ay);
  return true;
}

interface Reach {
  sides: [left: number, right: number];
  up: number;
}
const reaches = new WeakMap<HTMLImageElement, Reach>();
/** How far `id` reaches either side of its feet as it breathes: a long staff
 *  or a wing. Null until its art is here. */
export const reachOf = (id: string, boxed = false): [left: number, right: number] | null => measure(id, boxed)?.sides ?? null;
/** The Chained Giant fits no alcove: it is his skull and shoulders that fill it, and so many rows of
 *  him, hands and all, are below its floor. */
export const sunk = (id: string): number => (id === "demon_giant" ? 40 : 0);
/** Rows from its feet to its highest point. */
export const heightOf = (id: string, boxed = false): number => measure(id, boxed)?.up ?? 0;
function measure(id: string, boxed: boolean): Reach | null {
  const f = getStance(boxed ? boxedBody(id) : wornBody(id), 0);
  if (!f) return null;
  const done = reaches.get(f.img);
  if (done) return done;
  const c = document.createElement("canvas");
  c.width = f.img.width;
  c.height = f.img.height;
  const g = c.getContext("2d")!;
  g.drawImage(f.img, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height).data;
  const at: [number, number] = [0, 0];
  let up = 0;
  for (let i = 3, n = 0; i < d.length; i += 4, n++) {
    if (d[i] === 0) continue;
    const x = ((n % c.width) % f.cell) - f.ax;
    at[0] = Math.max(at[0], -x);
    at[1] = Math.max(at[1], x);
    up = Math.max(up, f.ay - Math.floor(n / c.width));
  }
  const reach = { sides: at, up };
  reaches.set(f.img, reach);
  return reach;
}

/** The middle of the face, level with the eyes: rows above the feet, columns
 *  right of them. Every playable unit has its own, for a tall hat or a crest
 *  would fill a small square and push the face out of it; so do the monsters who
 *  do not carry theirs on top (four legs, a hump). The dungeon card's "boss" and
 *  "rare" tags hide the top four rows of a box, so eyes go under that.
 *  `check/faces.cjs` with PICK=1 lays the heads out under a ruler. */
export const FACES: Record<string, { up: number; x?: number }> = {
  archer: { up: 37, x: -1 },
  ranger: { up: 36, x: -2 },
  hunter: { up: 36, x: -2 },
  mystic_archer: { up: 36, x: -2 },
  knight: { up: 29 },
  warrior: { up: 30 },
  aegis_knight: { up: 33 },
  holy_knight: { up: 31 },
  slime_knight: { up: 35 },
  berserker: { up: 32, x: -1 },
  ogre: { up: 32, x: -1 },
  ogre_rare: { up: 35, x: -1 },
  ogre_epic: { up: 38, x: -1 },
  ogre_legendary: { up: 43, x: -1 },
  orc: { up: 32, x: -1 },
  mage: { up: 29 },
  arcane_mage: { up: 29 },
  fire_mage: { up: 29 },
  ice_mage: { up: 29 },
  electric_mage: { up: 29 },
  archmage: { up: 27 },
  necromancer: { up: 29 },
  warlock: { up: 29 },
  summoner: { up: 28 },
  healer: { up: 32 },
  priest: { up: 30 },
  seraph: { up: 26 },
  penitent: { up: 58 },
  silencer: { up: 55 },
  assassin: { up: 34 },
  outlaw: { up: 35 },
  rogue: { up: 34 },
  trickster: { up: 34 },
  shadow_clone: { up: 34 },
  shadow_demon: { up: 29 },
  engineer: { up: 33, x: -1 },
  // What they call up.
  boar: { up: 10, x: -1 },
  wolf: { up: 28, x: -1 },
  void_imp: { up: 21 },
  turret: { up: 38 },
  // Monsters.
  grizzly: { up: 23 },
  razorback: { up: 16 },
  slime: { up: 38, x: -1 },
  slime_clone: { up: 14 }, // (small frames show it for the big one, LENDS)
  lich: { up: 58 },
  apex_beast: { up: 28 },
  dire_alpha: { up: 41 },
  abomination: { up: 82, x: 5 },
  rune_golem: { up: 86 },
  thornbeast: { up: 14 },
  spore_pod: { up: 16 },
  dryad: { up: 38 },
  wildheart: { up: 68 },
  elder_treant: { up: 47 },
  arcane_wisp: { up: 24, x: 2 },
  ancient_automaton: { up: 67 },
  forge_golem: { up: 68 },
  eclipse_herald: { up: 71 },
  eclipse_warden: { up: 88 },
  fallen_seraph: { up: 82 },
  bandit_king: { up: 91, x: 1 },
  hellhound: { up: 23 },
  pit_brute: { up: 61 },
  demon_king: { up: 142 },
  // A Warlock's, in the little squares under his name: eyes and mouth, no more fits.
  pact_hound: { up: 20 },
  pact_imp: { up: 21 },
  pact_fiend: { up: 70 },
  pact_soul: { up: 32 },
  pact_brute: { up: 54 },
  pact_spitter: { up: 25 },
  pact_priestess: { up: 45 },
  pact_bearer: { up: 51 },
  pact_bat: { up: 38 },
  pact_jester: { up: 34 },
};
/** Columns across at which the head of anybody else starts: the skull, not what
 *  stands up from it. */
const HEAD = 9;

/** Its face, `size` square, for a small frame: in the middle where `FACES` says
 *  it is, else the top of the sprite, centred on the head. `more` columns either
 *  side of the square show the shoulders too. */
/** Too broad a face for any small square: its little one's, which is the same. And a
 *  mirror image has no other than the Archmage's; a ghost has that of who it is a ghost of. */
const LENDS: Record<string, string> = { slime: "slime_clone", mirror_image: "archmage", ...DRAWN_AS };

export function drawFace(g: Ctx, who: string, x: number, y: number, size: number, more = 0): boolean {
  const id = LENDS[who] ?? who;
  const own = getStance(wornBody(id), 0);
  if (!own) return false;
  const f = VISAGE_IDS.has(who) ? inViolet(own, who) : own;
  const face = FACES[wornBody(id)] ?? FACES[who] ?? FACES[id];
  const [left, top] = face ? [f.ax + (face.x ?? 0) - (size >> 1), f.ay - face.up - (size >> 1)] : headOf(f, size);
  g.save();
  g.beginPath();
  g.rect(x - more, y, size + 2 * more, size);
  g.clip();
  // The whole cell: a wide frame may look past its edge.
  g.drawImage(f.img, f.sx, 0, f.cell, f.cell, x - left, y - top, f.cell, f.cell);
  g.restore();
  return true;
}
/** Where a square with its head in it starts. */
function headOf(f: NonNullable<ReturnType<typeof getStance>>, size: number): [left: number, top: number] {
  const c = document.createElement("canvas");
  c.width = c.height = f.cell;
  const h = c.getContext("2d", { willReadFrequently: true })!;
  h.drawImage(f.img, f.sx, 0, f.cell, f.cell, 0, 0, f.cell, f.cell);
  const d = h.getImageData(0, 0, f.cell, f.cell).data;
  // The highest row with any body near the middle (a raised staff is thinner
  // and stands off to one side), then the middle of what is under it.
  const solid = (i: number, j: number) => d[(j * f.cell + i) * 4 + 3] > 128;
  const reach = 9;
  const body = (j: number) => {
    let n = 0;
    for (let i = f.ax - reach; i <= f.ax + reach; i++) if (solid(i, j)) n++;
    return n;
  };
  const from = (j: number) => {
    while (j < f.cell && body(j) < HEAD) j++;
    return j;
  };
  let top = from(0);
  // A halo hanging free over the head: where it would fill a small picture, the
  // face goes first.
  for (let j = top; j < top + size; j++) {
    if (j >= f.cell || body(j) > 0) continue;
    const head = from(j);
    if (head < f.cell && (head - top) * 2 > size) top = head;
    break;
  }
  let sum = 0;
  let count = 0;
  for (let j = top; j < Math.min(f.cell, top + size - 3); j++) {
    for (let i = f.ax - reach; i <= f.ax + reach; i++) {
      if (!solid(i, j)) continue;
      sum += i;
      count++;
    }
  }
  const mid = count ? Math.round(sum / count) : f.ax;
  return [mid - (size >> 1), Math.max(0, top - 1)];
}

