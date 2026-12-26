// ============================================================================
// The pages of an open Compendium book: books.ts says what is in it, this lays
// it out for the size of the pages (more leaves on a phone, fewer on a wide
// screen; nothing is ever cut off) and writes and draws each one. Pictures stand
// at their full size, so a page takes as many as fit.
// ============================================================================

import { hasStance } from "@/assets/imageSprites";
import { ownsLine, type BookDef, type BookPage, type PageEntry } from "@/components/compendium/books";
import { piece, type Pieces } from "@/components/forge/art";
import type { Face } from "@/components/pixel/font";
import { clipped, dither, dot, ellipse, rarityFrame, RARITY_INK, rect, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { BOONS, boonMaxStacks } from "@/data/boons";
import { ITEM_LINES } from "@/data/items";
import { getUnitDef, SLAYER_MONSTER_IDS } from "@/data/units";
import { renderPortrait } from "@/engine/Renderer";
import { SLAYER_DMG_PER_LEVEL, SLAYER_LEVEL_CAP, slayerProgress } from "@/meta/slayer";
import type { PlayerSave } from "@/state/persistence";
import { sheet, type Picture } from "./bookArt";
import { sidestep } from "./fit";
import { bookMark } from "./marks";
import { drawScene } from "./scenes";
import { drawUnit, FACES, heightOf, reachOf, shadowOf } from "./sprites";

/** The pictures pages are printed with; one that is not here yet leaves its
 *  place dark until it is. */
export interface PageArt {
  pieces: Pieces | null;
  scenes: HTMLImageElement | null;
}
/** The writable part of a page. */
export interface Room {
  w: number;
  h: number;
}
/** Something on a page that is more than ink: the guides point at some of them,
 *  a tap opens others. The names are the hand-drawn book's. */
export interface Spot {
  cls: string;
  x: number;
  y: number;
  w: number;
  h: number;
  label?: string;
  /** What a tap opens. Without either it is only a place. */
  unit?: string;
  item?: string;
  /** A card there is nothing behind yet. */
  shut?: boolean;
  inside?: Spot[];
}
interface Block {
  h: number;
  /** Rows it can make use of, if the page has them to spare. */
  most?: number;
  /** Rows kept clear above it. */
  gap: number;
  draw: (g: Ctx, y: number, h: number, art: PageArt) => void;
  spots?: (y: number, h: number) => Spot[];
  /** Neighbours of one group share a box of this name. */
  group?: string;
}
export interface Leaf {
  /** Its name alone in the middle: the title page. */
  title?: string;
  blocks: { b: Block; y: number; h: number }[];
  /** The row its closing mark stands on. */
  end?: number;
  /** The heading it falls under, for finding the place again. */
  heading: string;
  /** Everything written on it, for screen readers. */
  words: string;
}

export type Tier = "undiscovered" | "encountered" | "defeated";
const tierIn = (save: PlayerSave, id: string, known = false): Tier => {
  const seen = save.bestiary[id];
  return seen?.defeated || (known && save.unlockedUnits.includes(id)) ? "defeated" : seen?.encountered ? "encountered" : "undiscovered";
};

// --- writing -----------------------------------------------------------------

const INK: Ink = "w";
const SOFT: Ink = "x";
const HEAD: Ink = "p";
const RULE: Ink = "y";
const GOOD: Ink = "L";

interface Words {
  L: string[];
  face: Face;
}
/** In the roomier letters if no word is wider than the page in them. */
export function lettered(s: string, w: number, faces: readonly Face[] = ["body", "narrow"]): Words {
  for (const face of faces) {
    const L = wrapText(s, w, face);
    if (face === faces[faces.length - 1] || L.every((l) => textWidth(l, face) <= w)) return { L, face };
  }
  return { L: [s], face: "narrow" };
}
const LINE = { body: 9, bold: 9, narrow: 8 } as const;
const rows = ({ L, face }: Words) => L.length * LINE[face];
function write(g: Ctx, { L, face }: Words, x: number, y: number, ink: Ink, align: "left" | "center" = "left"): void {
  L.forEach((l, i) => text(g, l, x, y + i * LINE[face], ink, { face, align }));
}

const titled = (s: string, w: number): Words =>
  textWidth(s) <= w ? { L: [s], face: "body" } : textWidth(s, "narrow") <= w ? { L: [s], face: "narrow" } : lettered(s, w);
/** `lines`: as tall as the longer heading of the page beside it. */
function headingBlock(s: string, w: number, lines = 1): Block {
  const words = titled(s, w);
  const n = Math.max(lines, words.L.length);
  const h = 7 + n * 9;
  return {
    h, gap: 0,
    draw: (g, y) => {
      write(g, words, w >> 1, y + (((n - words.L.length) * 9) >> 1), HEAD, "center");
      const [r, m] = [y + h - 6, w >> 1];
      rect(g, 4, r, w - 8, 1, RULE);
      dither(g, 0, r, 4, 1, RULE, 2);
      dither(g, w - 4, r, 4, 1, RULE, 2);
      for (const [a, b] of [[0, 2], [1, 1], [2, 0]]) {
        rect(g, m - a, r - b, a * 2 + 1, 1, HEAD);
        rect(g, m - a, r + b, a * 2 + 1, 1, HEAD);
      }
    },
  };
}
function wordsBlock(words: Words, w: number, ink: Ink, align: "left" | "center", gap: number, cls?: string): Block {
  const h = rows(words);
  return {
    h, gap,
    draw: (g, y) => write(g, words, align === "center" ? w >> 1 : 0, y, ink, align),
    spots: cls ? (y) => [{ cls, x: 0, y, w, h }] : undefined,
  };
}

// --- the paintings ---------------------------------------------------------------

/** The book's scene in a brass frame. */
function framed(g: Ctx, scenes: HTMLImageElement | null, id: string, x: number, y: number, w: number, h: number): void {
  rect(g, x, y, w, h, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, "h");
  rect(g, x + 1, y + 1, w - 2, 1, "H");
  rect(g, x + 1, y + 1, 1, h - 2, "G");
  rect(g, x + 2, y + 2, w - 4, h - 4, "x");
  rect(g, x + 3, y + 3, w - 6, h - 6, "k");
  if (scenes) drawScene(g, scenes, id, x + 4, y + 4, w - 8, h - 8);
  for (const [a, b] of [[x, y], [x + w - 5, y], [x, y + h - 5], [x + w - 5, y + h - 5]]) {
    rect(g, a, b, 5, 5, "k");
    rect(g, a + 1, b + 1, 3, 3, "G");
    dot(g, a + 1, b + 1, "F");
    dot(g, a + 3, b + 3, "h");
  }
}

// --- the creatures -----------------------------------------------------------------

function nearest(inks: readonly number[][], r: number, g: number, b: number): number {
  let [best, far] = [0, Infinity];
  for (let i = 0; i < inks.length; i++) {
    const c = inks[i];
    const d = (r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2;
    if (d < far) [best, far] = [i, d];
  }
  return best;
}
/** `n` colours that serve all of `px` best, judged on every seventh pixel. */
function fewColours(px: Float32Array, n: number): number[][] {
  const some: number[][] = [];
  for (let i = 0; i < px.length; i += 21) some.push([px[i], px[i + 1], px[i + 2]]);
  const inks = [some[some.length >> 1]];
  const off = (p: number[]) => Math.min(...inks.map((q) => (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2));
  while (inks.length < n) inks.push(some.reduce((a, p) => (off(p) > off(a) ? p : a)));
  for (let pass = 0; pass < 7; pass++) {
    const sum = inks.map(() => [0, 0, 0, 0]);
    for (const p of some) {
      const s = sum[nearest(inks, p[0], p[1], p[2])];
      for (let k = 0; k < 3; k++) s[k] += p[k];
      s[3]++;
    }
    sum.forEach((s, i) => s[3] && (inks[i] = [s[0] / s[3], s[1] / s[3], s[2] / s[3]]));
  }
  return inks.map((c) => c.map(Math.round));
}

/** Rows of a plate over its highest creature: under the feet, and over the head. */
const GROUND = 8;
const SKY = 4;
export const PLATE = 62;
/** Those who need a taller plate than the rest (the specs measure everyone), and
 *  the bosses too broad for one page of a phone's book. */
const TALL: Record<string, number> = { shadow_wraith: 71, den_bruiser: 74, silencer: 63, ogre: 71, orc: 73, fire_mage: 70, necromancer: 70, warlock: 64, slime_knight: 64, mystic_archer: 72, grizzly: 66, razorback: 69 };
export const plateFor = (id: string): number => TALL[id] ?? PLATE;
export const BROAD: Record<string, number> = { bloater: 112, abomination: 112, dire_alpha: 112, apex_beast: 84, elder_treant: 124, rune_golem: 134, forge_golem: 134, eclipse_warden: 128, fallen_seraph: 134, bandit_king: 134 };

const WASH = ["#6e5133", "#7e6040", "#957749"];
const FILL: Record<Exclude<Tier, "defeated">, string> = { undiscovered: "#5c4229", encountered: "#20150f" };

/** `size` square, of a creature still only drawn by hand: its portrait, as art
 *  pixels. */
const drawnOld = new Map<string, Picture>();
export function oldPortrait(id: string, size: number): Picture {
  const key = `${id} ${size}`;
  const done = drawnOld.get(key);
  if (done) return done;
  const S = 5;
  const big = sheet(size * S, size * S);
  renderPortrait(big.g, id, size * S, { transparent: true });
  const src = big.g.getImageData(0, 0, size * S, size * S).data;
  const out = sheet(size, size);
  const img = out.g.createImageData(size, size);
  const solid: number[] = [];
  const px: number[] = [];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const s = [0, 0, 0, 0];
      for (let j = 0; j < S; j++) {
        for (let i = 0; i < S; i++) {
          const q = ((y * S + j) * size * S + x * S + i) * 4;
          const a = src[q + 3];
          for (let k = 0; k < 3; k++) s[k] += src[q + k] * a;
          s[3] += a;
        }
      }
      if (s[3] < 255 * S * S * 0.42) continue;
      solid.push((y * size + x) * 4);
      px.push(s[0] / s[3], s[1] / s[3], s[2] / s[3]);
    }
  }
  if (px.length) {
    const inks = fewColours(Float32Array.from(px), 16);
    solid.forEach((at, n) => {
      const c = inks[nearest(inks, px[n * 3], px[n * 3 + 1], px[n * 3 + 2])];
      img.data.set([c[0], c[1], c[2], 255], at);
    });
  }
  out.g.putImageData(img, 0, 0);
  drawnOld.set(key, out.c);
  return out.c;
}
/** Only its shape, in one colour. */
function flat(src: Picture, colour: string): Picture {
  const s = sheet(src.width, src.height);
  s.g.drawImage(src, 0, 0);
  s.g.globalCompositeOperation = "source-in";
  s.g.fillStyle = colour;
  s.g.fillRect(0, 0, src.width, src.height);
  return s.c;
}

/** Too broad for a plate `w` across. */
export const isBust = (id: string, w: number): boolean => (BROAD[id] ?? 0) > w - 4;

/** A creature in its plate, washed in with thin ink: in full once slain, else
 *  the dark shape of it. */
function drawPlate(g: Ctx, id: string, tier: Tier, x: number, y: number, w: number, h: number, mastered: boolean): void {
  const rarity = RARITY_INK[getUnitDef(id).rarity];
  const known = tier === "defeated";
  // A boss on an ordinary creature's card (the Book of Tendencies names one) has
  // no room to stand: his portrait, from the crown down.
  const bust = isBust(id, w);
  const cx = x + (w >> 1) - (bust ? FACES[id]?.x ?? 0 : 0);
  const foot = bust ? y + 7 + heightOf(id) : y + h - GROUND;
  rect(g, x, y, w, h, "w");
  const wash = (rx: number, ry: number, c: string, half: boolean) => {
    g.fillStyle = c;
    for (let j = -ry; j <= ry; j++) {
      const k = Math.floor(rx * Math.sqrt(1 - (j * j) / (ry * ry + 0.01)));
      for (let i = -k; i <= k; i++) if (!half || (i + j) & 1) g.fillRect(cx + i, y + (h >> 1) - 2 + j, 1, 1);
    }
  };
  clipped(g, x + 2, y + 2, w - 4, h - 4, () => {
    g.fillStyle = WASH[0];
    g.fillRect(x, y, w, h);
    // Round, however wide the plate is.
    const R = Math.min(w >> 1, Math.round(h * 0.62));
    wash(R + 3, (h >> 1) - 1, WASH[1], true);
    wash(Math.round(R * 0.84), Math.round(h * 0.4), WASH[1], false);
    wash(Math.round(R * 0.76), Math.round(h * 0.36), WASH[2], true);
    wash(Math.round(R * 0.6), Math.round(h * 0.29), WASH[2], false);
    g.fillStyle = "#422c1c";
    for (let j = 0; j < GROUND; j++) {
      for (let i = x + 2; i < x + w - 2; i++) if ((i * 3 + j * 5) % (j < 2 ? 7 : 4) < 2) g.fillRect(i, foot - 1 + j, 1, 1);
    }
    const reach = reachOf(id);
    const at = reach && !bust ? cx + sidestep(w, reach) : cx;
    if (known) ellipse(g, at, foot, Math.min(18, Math.floor(w * 0.3)), 3, "w", 2);
    if (hasStance(id)) {
      if (known) drawUnit(g, id, at, foot, 0);
      else shadowOf(g, id, at, foot, FILL[tier]);
    } else {
      const size = Math.min(w - 6, h - 4, 96);
      const old = oldPortrait(id, size);
      g.drawImage(known ? old : flat(old, FILL[tier]), cx - (size >> 1), y + h - 3 - size);
    }
  });
  const edge: Ink = mastered ? "G" : known ? rarity.d : "y";
  rect(g, x + 1, y + 1, w - 2, 1, mastered ? "H" : edge);
  rect(g, x + 1, y + h - 2, w - 2, 1, edge);
  rect(g, x + 1, y + 1, 1, h - 2, mastered ? "H" : edge);
  rect(g, x + w - 2, y + 1, 1, h - 2, edge);
  for (const [a, b] of [[x, y], [x + w - 3, y], [x, y + h - 3], [x + w - 3, y + h - 3]]) {
    rect(g, a, b, 3, 3, "w");
    dot(g, a + 1, b + 1, mastered ? "F" : known ? rarity.c : "z");
  }
}

const ROMAN = ["", "I", "II", "III", "IV", "V"];
interface Track {
  title: string;
  bonus: string;
  /** How full its bar is. */
  full: number;
  L: string[];
  mastered: boolean;
}
/** How far the player's hunt for one kind has come; null if it isn't counted. */
export function slayerTrack(save: PlayerSave, id: string, w: number): Track | null {
  if (!SLAYER_MONSTER_IDS.has(id)) return null;
  const kills = save.monsterKills[id] ?? 0;
  const { level, into, needed } = slayerProgress(kills);
  const mastered = level >= SLAYER_LEVEL_CAP;
  const [slain, next] = [`${kills} slain`, mastered ? "Mastered" : `${needed} to next`];
  const one = `${slain} \u00b7 ${next}`;
  return {
    title: level > 0 ? `Slayer ${ROMAN[level]}` : "Slayer",
    bonus: level > 0 ? `+${Math.round(level * SLAYER_DMG_PER_LEVEL * 100)}%` : "",
    full: mastered ? 1 : into / (into + (needed ?? 1)),
    L: textWidth(one, "narrow") <= w ? [one] : [slain, next],
    mastered,
  };
}
const trackRows = (t: Track) => 16 + t.L.length * 8;
function drawTrack(g: Ctx, t: Track, x: number, y: number, w: number): void {
  text(g, t.title, x, y, INK, { face: "narrow" });
  if (t.bonus) text(g, t.bonus, x + w, y, GOOD, { face: "narrow", align: "right" });
  const full = Math.round((w - 2) * t.full);
  rect(g, x, y + 9, w, 5, "w");
  rect(g, x + 1, y + 10, w - 2, 3, SOFT);
  rect(g, x + 1, y + 10, full, 3, t.mastered ? "G" : "q");
  rect(g, x + 1, y + 10, full, 1, t.mastered ? "F" : "Q");
  t.L.forEach((l, i) => text(g, l, x, y + 16 + i * 8, SOFT, { face: "narrow" }));
}

const HIDDEN = { encountered: "Sighted", undiscovered: "Unknown" } as const;
interface Card {
  id: string;
  tier: Tier;
  name: Words;
  track: Track | null;
  /** Rows of all that stands under its picture. */
  under: number;
}
function card(save: PlayerSave, id: string, w: number, known: boolean): Card {
  const tier = tierIn(save, id, known);
  const name = lettered(tier === "undiscovered" ? "???" : getUnitDef(id).name, w);
  const track = tier === "defeated" ? slayerTrack(save, id, w) : null;
  return { id, tier, name, track, under: 3 + rows(name) + (tier !== "defeated" ? 8 : track ? 1 + trackRows(track) : 0) };
}
/** One row of creatures side by side, as many as `cols` columns hold. */
function creatureRow(save: PlayerSave, ids: string[], { cols, w: cell, gap, x0 }: Grid, known: boolean): Block {
  const cards = ids.map((id) => card(save, id, cell, known));
  const under = Math.max(...cards.map((c) => c.under));
  const plate = Math.max(...ids.map(plateFor));
  const at = (i: number) => x0 + i * (cell + gap) + (ids.length < cols ? ((cols - ids.length) * (cell + gap)) >> 1 : 0);
  return {
    h: plate + under, most: Math.max(plate, 92) + under, gap: 7, group: "book-cards",
    draw: (g, y, h) => cards.forEach(({ id, tier, name, track }, i) => {
      const [x, foot] = [at(i), y + h - under];
      drawPlate(g, id, tier, x, y, cell, h - under, !!track?.mastered);
      // A lone name stands under the middle; one with a track lines up with it.
      if (track) write(g, name, x, foot + 3, INK);
      else write(g, name, x + (cell >> 1), foot + 3, INK, "center");
      const next = foot + 3 + rows(name);
      if (track) drawTrack(g, track, x, next + 1, cell);
      else if (tier !== "defeated") text(g, HIDDEN[tier], x + (cell >> 1), next, SOFT, { face: "narrow", align: "center" });
    }),
    spots: (y, h) => cards.map(({ id, tier, name, track }, i): Spot => {
      const n = getUnitDef(id).name;
      return {
        cls: `comp-card book-card ${tier}`, x: at(i), y, w: cell, h, unit: tier === "defeated" ? id : undefined, shut: tier !== "defeated",
        label: tier === "defeated" ? `${n}, view lore` : tier === "encountered" ? `${n}, defeat one to unlock` : "Undiscovered",
        inside: track ? [{ cls: "book-slayer", x: 0, y: h - under + 4 + rows(name), w: cell, h: trackRows(track) }] : undefined,
      };
    }),
  };
}

// --- the armoury's catalog -----------------------------------------------------------

const BOX = 44;
const TICK = ["....#", "...##", "#.##.", "###..", ".#..."];
function itemRow(save: PlayerSave, ids: string[], { cols, w: cell, gap, x0 }: Grid): Block {
  const all = ids.map((id) => ({ line: ITEM_LINES[id], name: lettered(ITEM_LINES[id].name, cell), owned: ownsLine(save, id) }));
  const under = 3 + Math.max(...all.map((a) => rows(a.name))) + 8;
  const at = (i: number) => x0 + i * (cell + gap) + (ids.length < cols ? ((cols - ids.length) * (cell + gap)) >> 1 : 0);
  return {
    h: BOX + under, most: 70 + under, gap: 5, group: "book-cards",
    draw: (g, y, h, art) => all.forEach(({ line, name, owned }, i) => {
      const [x, box] = [at(i), h - under];
      rarityFrame(g, x, y, cell, box, line.dungeonId ? "legendary" : "rare");
      piece(g, art.pieces, line.id, x + (cell >> 1), y + (box >> 1) + 20);
      write(g, name, x + (cell >> 1), y + box + 3, INK, "center");
      const [word, r] = [owned ? "Owned" : "Unfound", y + box + 3 + rows(name)];
      text(g, word, x + (cell >> 1) - (owned ? 4 : 0), r, owned ? GOOD : SOFT, { face: "narrow", align: "center" });
      if (owned) {
        const tx = x + (cell >> 1) - 1 + (textWidth(word, "narrow") >> 1);
        TICK.forEach((row, j) => [...row].forEach((ch, q) => ch === "#" && dot(g, tx + q, r + 1 + j, GOOD)));
      }
    }),
    spots: (y, h) => all.map(({ line, owned }, i): Spot => ({
      cls: "comp-card book-card item defeated", x: at(i), y, w: cell, h, item: line.id, label: `${line.name}, ${owned ? "owned" : "unfound"}: view details`,
    })),
  };
}

// --- boons ----------------------------------------------------------------------------

export function boonTags(id: string): string {
  const b = BOONS[id];
  const deep = b.rarity === "legendary" || b.rarity === "mythic";
  const most = boonMaxStacks(b);
  return [
    // Taking one legendary shuts the whole tier for the run: that says it all.
    deep ? `one ${b.rarity} per run` : most === 1 ? "once per run" : `${most} ranks`,
    b.offerIf === "allyDead" && "offered when an ally has fallen",
    b.offerIf === "hasSpell" && "needs a battle spell",
    b.minWave != null && `from wave ${b.minWave}`,
  ].filter(Boolean).join(" \u00b7 ");
}
function boonBlock(id: string, w: number): Block {
  const b = BOONS[id];
  const name = lettered(b.name, w - 8);
  const tags: Words = { L: wrapText(boonTags(id), w - 8, "narrow"), face: "narrow" };
  const what: Words = { L: wrapText(b.description, w - 8, w > 120 ? "body" : "narrow"), face: w > 120 ? "body" : "narrow" };
  const h = 4 + rows(name) + rows(tags) + 2 + rows(what) + 2;
  const ink: Ink = b.rarity === "common" ? "y" : b.rarity === "mythic" ? "Q" : RARITY_INK[b.rarity].d;
  return {
    h, gap: 5,
    draw: (g, y) => {
      dither(g, 0, y, w, h, "z", 4);
      rect(g, 0, y, 3, h, "w");
      rect(g, 0, y + 1, 2, h - 2, ink);
      write(g, name, 6, y + 3, HEAD);
      write(g, tags, 6, y + 4 + rows(name), SOFT);
      write(g, what, 6, y + 6 + rows(name) + rows(tags), INK);
    },
    spots: (y) => [{ cls: "book-boon", x: 0, y, w, h }],
  };
}

// --- a boss, or the rare one ------------------------------------------------------------

const TOLD = { defeated: "Slain \u00b7 lore recorded", encountered: "Sighted", undiscovered: "Awaits below" } as const;
function bossSpot(save: PlayerSave, id: string, place: Omit<Spot, "cls">): Spot {
  const tier = tierIn(save, id);
  return { ...place, cls: `book-bossbox ${tier}`, unit: tier === "defeated" ? id : undefined, shut: tier !== "defeated", label: tier === "defeated" ? `${getUnitDef(id).name}, view lore` : "Not yet slain" };
}
function bossBlock(save: PlayerSave, id: string, w: number): Block {
  const c = card(save, id, Math.min(w, 116), false);
  const told = lettered(TOLD[c.tier], w, ["narrow"]);
  const under = 5 + rows(c.name) + rows(told) + 2 + (c.track ? trackRows(c.track) + 2 : 0);
  const [plate, tx] = [BROAD[id] ? BROAD[id] + GROUND : 78, (w - Math.min(w, 116)) >> 1];
  return {
    h: plate + under, most: plate + (BROAD[id] ? 24 : 38) + under, gap: 0,
    draw: (g, y, h) => {
      const foot = y + h - under;
      drawPlate(g, id, c.tier, 0, y, w, h - under, !!c.track?.mastered);
      write(g, c.name, w >> 1, foot + 5, INK, "center");
      write(g, told, w >> 1, foot + 5 + rows(c.name), SOFT, "center");
      if (c.track) drawTrack(g, c.track, tx, foot + 7 + rows(c.name) + rows(told), Math.min(w, 116));
    },
    spots: (y, h) => [bossSpot(save, id, {
      x: 0, y, w, h, inside: c.track ? [{ cls: "book-slayer", x: tx, y: h - trackRows(c.track) - 2, w: Math.min(w, 116), h: trackRows(c.track) }] : undefined,
    })],
  };
}
/** Half of a picture that runs across the fold: the left or the right page's. */
function halfBoss(save: PlayerSave, id: string, { w }: Room, fold: number, left: boolean): Block {
  const c = card(save, id, w, false);
  const told = lettered(TOLD[c.tier], w, ["narrow"]);
  const under = 7 + (left ? rows(told) : c.track ? trackRows(c.track) : 0);
  const whole = (w + fold) * 2;
  const h = BROAD[id] + 30 + under;
  return {
    h, gap: 0,
    draw: (g, y) => {
      drawPlate(g, id, c.tier, left ? 0 : -(w + fold * 2), y, whole, h - under, !!c.track?.mastered);
      if (left) write(g, told, w >> 1, y + h - under + 7, SOFT, "center");
      else if (c.track) drawTrack(g, c.track, 0, y + h - under + 7, w);
    },
    spots: (y) => [bossSpot(save, id, { x: 0, y, w, h, inside: !left && c.track ? [{ cls: "book-slayer", x: 0, y: h - trackRows(c.track), w, h: trackRows(c.track) }] : undefined })],
  };
}
/** What slaying it unlocks, on a small gilt label. */
function giftBlock(s: string, w: number): Block {
  const L = wrapText(s, w - 10, "narrow");
  const wide = Math.max(...L.map((l) => textWidth(l, "narrow"))) + 9;
  const h = L.length * 8 + 5;
  return {
    h, gap: 5,
    draw: (g, y) => {
      const x = (w - wide) >> 1;
      rect(g, x, y, wide, h, "k");
      rect(g, x + 1, y + 1, wide - 2, h - 2, "h");
      rect(g, x + 1, y + 1, wide - 2, 1, "H");
      L.forEach((l, i) => text(g, l, w >> 1, y + 3 + i * 8, "F", { face: "narrow", align: "center", shadow: "x" }));
    },
  };
}

// --- laying it all out -------------------------------------------------------------------

interface Grid {
  cols: number;
  w: number;
  gap: number;
  /** Columns left over at each side. */
  x0: number;
}
const grid = (room: number): Grid => {
  const gap = 7;
  const cols = Math.max(1, Math.floor((room + gap) / (70 + gap)));
  const w = Math.min(84, Math.floor((room - gap * (cols - 1)) / cols));
  return { cols, w, gap, x0: (room - cols * w - gap * (cols - 1)) >> 1 };
};
/** A painting any lower than this says nothing: the words move over a page. */
const PAINTING = { least: 84, narrow: 128, wide: 150 };

export function layBook(book: BookDef, save: PlayerSave, room: Room, fold: number): Leaf[] {
  const { w } = room;
  const small = w < 120;
  const cells = grid(w);
  const leaves: Leaf[] = [];
  let now: { heading: string; list: Block[]; used: number } | null = null;

  const blank = (heading: string): Leaf => ({ blocks: [], heading, words: "" });
  const finish = () => {
    if (!now) return;
    // What is left over goes to the pictures.
    let spare = room.h - now.used;
    const grown = now.list.map((b) => b.h);
    for (let more = true; more && spare > 0; ) {
      more = false;
      now.list.forEach((b, i) => {
        if (spare > 0 && grown[i] < (b.most ?? b.h)) {
          grown[i]++;
          spare--;
          more = true;
        }
      });
    }
    let y = 0;
    const blocks = now.list.map((b, i) => {
      y += i ? b.gap : 0;
      const placed = { b, y, h: grown[i] };
      y += grown[i];
      return placed;
    });
    leaves.push({ blocks, end: spare >= 34 ? Math.min(y + 22, room.h - 10) : undefined, heading: now.heading, words: "" });
    now = null;
  };
  const start = (heading: string, title = true, lines = 1) => {
    finish();
    now = { heading, list: [], used: 0 };
    if (title) put(headingBlock(heading, w, lines));
  };
  const fits = (h: number, gap: number) => !!now && now.used + (now.list.length ? gap : 0) + h <= room.h;
  function put(b: Block): void {
    now!.used += (now!.list.length ? b.gap : 0) + b.h;
    now!.list.push(b);
  }
  /** On this page if there is room, else at the head of the next. */
  const flow = (b: Block, heading: string) => {
    if (!fits(b.h, b.gap)) start(heading);
    put(b);
  };
  const note = (s: string, align: "left" | "center") => {
    const words: Words = { L: wrapText(s, w, small ? "narrow" : "body"), face: small ? "narrow" : "body" };
    const tight: Words = { L: wrapText(s, w, "narrow"), face: "narrow" };
    // The small letters only where they keep it on this page.
    const best = !fits(rows(words), 6) && fits(rows(tight), 6) ? tight : words;
    return { best, block: (L: string[], first: boolean) => wordsBlock({ ...best, L }, w, INK, align, first ? 6 : 0, "book-page-note") };
  };

  const lay = (p: BookPage) => {
    if (p.art) {
      const art = p.art;
      const most = Math.min(small ? PAINTING.narrow : PAINTING.wide, room.h - 40);
      const picture = (h: number, top: number): Block => ({ h, most: top, gap: 0, draw: (g, y, tall, { scenes }) => framed(g, scenes, art, 0, y, w, tall) });
      start(p.heading);
      const head = now!.used;
      const words = p.note ? { L: wrapText(p.note, w, "narrow"), face: "narrow" as const } : null;
      const roomy = p.note ? { L: wrapText(p.note, w), face: "body" as const } : null;
      const best = roomy && rows(roomy) + 8 + PAINTING.least + head <= room.h && !small ? roomy : words;
      if (!best || rows(best) + 8 + PAINTING.least + head <= room.h) {
        put(picture(PAINTING.least, most));
        if (best) put(wordsBlock(best, w, INK, "center", 8, "book-page-note"));
        return;
      }
      // Too much to say for one page: the painting has this one to itself.
      put(picture(PAINTING.least, Math.min(room.h - 60, 170)));
      const long = lettered(p.note!, w, ["narrow"]);
      const fit = Math.floor(room.h / LINE.narrow);
      for (let i = 0; i < long.L.length; i += fit) {
        start(p.heading, false);
        put(wordsBlock({ ...long, L: long.L.slice(i, i + fit) }, w, INK, "left", 0, "book-page-note"));
      }
      return;
    }
    if (p.boss) {
      const id = p.boss.defId;
      if (BROAD[id] > w - 4) {
        finish();
        if (leaves.length % 2) leaves.push(blank(p.heading));
        const name = tierIn(save, id) === "undiscovered" ? "???" : getUnitDef(id).name;
        const lines = Math.max(titled(p.heading, w).L.length, titled(name, w).L.length);
        start(p.heading, true, lines);
        put(halfBoss(save, id, room, fold, true));
        start(name, true, lines);
        now!.heading = p.heading;
        put(halfBoss(save, id, room, fold, false));
      } else {
        start(p.heading);
        put(bossBlock(save, id, w));
      }
      if (p.rareTag) flow(giftBlock(p.rareTag, w), p.heading);
      if (p.note) {
        const { best, block } = note(p.note, "center");
        flow(block(best.L, true), p.heading);
      }
      return;
    }
    const rowsOf = (list: PageEntry[]): Block[] => {
      if (list[0]?.kind === "boon") return list.map((e) => boonBlock((e as { boonId: string }).boonId, w));
      const out: Block[] = [];
      for (let i = 0; i < list.length; i += cells.cols) {
        const some = list.slice(i, i + cells.cols);
        out.push(some[0].kind === "item"
          ? itemRow(save, some.map((e) => (e as { lineId: string }).lineId), cells)
          : creatureRow(save, some.map((e) => (e as { defId: string }).defId), cells, !!p.knownReveal));
      }
      return out;
    };
    const all = rowsOf(p.entries);
    const sub = p.sub ? wordsBlock(lettered(p.sub, w, small ? ["narrow"] : ["body", "narrow"]), w, SOFT, "center", 0) : null;
    finish();
    const from = leaves.length;
    start(p.heading);
    if (sub) put(sub);
    for (const b of all) flow(b, p.heading);
    if (p.note) {
      const { best, block } = note(p.note, "left");
      if (fits(rows(best), 6)) put(block(best.L, true));
      else {
        finish();
        // On two pages, its words face its creatures.
        if (leaves.length - from === 1 && from % 2) leaves.splice(from, 0, blank(p.heading));
        for (let i = 0; i < best.L.length; ) {
          start(p.heading, leaves.length % 2 === 0);
          const fit = Math.floor((room.h - now!.used - 6) / LINE[best.face]);
          put(block(best.L.slice(i, i + fit), i === 0));
          i += fit;
        }
      }
    }
  };

  const written = book.spreads.flatMap((s) => [s.left, s.right]).filter((p) => p.heading);
  leaves.push(blank(""));
  for (const p of joined(written)) {
    const from = leaves.length;
    if (p.title) leaves.push({ title: p.heading, blocks: [], heading: p.heading, words: "" });
    else lay(p);
    finish();
    const first = leaves[from];
    if (first) first.words = spoken(p);
  }
  if (leaves.length % 2) leaves.push(blank(leaves[leaves.length - 1].heading));
  return leaves;
}

/** books.ts deals four to a page and numbers them (Denizens, Denizens II): put
 *  back together, so that each page here can take what it has room for. */
export function joined(pages: readonly BookPage[]): BookPage[] {
  const out: BookPage[] = [];
  for (const p of pages) {
    const last = out[out.length - 1];
    const plain = !p.title && !p.art && !p.boss && p.entries.length > 0;
    const base = p.heading.replace(/ (?:[IVX]+|\d+)$/, "");
    if (plain && last && !last.title && !last.art && !last.boss && last.heading === base && p.heading !== base && last.sub === p.sub) {
      out[out.length - 1] = { ...last, entries: [...last.entries, ...p.entries], note: p.note ?? last.note };
    } else out.push(p);
  }
  return out;
}

function spoken(p: BookPage): string {
  const boons = p.entries.flatMap((e) => (e.kind === "boon" ? [`${BOONS[e.boonId].name}, ${boonTags(e.boonId)}: ${BOONS[e.boonId].description}`] : []));
  return [p.heading, p.sub, ...boons, p.rareTag, p.note].filter(Boolean).join(". ");
}

// --- one page ------------------------------------------------------------------------------

/** Writes a leaf on its page; `mark` is the book whose stamp ends it. */
export function drawLeaf(g: Ctx, leaf: Leaf, room: Room, x: number, y: number, book: string, art: PageArt): void {
  g.save();
  g.translate(x, y);
  const m = room.w >> 1;
  const stamp = (r: number, colour: string) => {
    for (const [a, b] of [[m - 38, 28], [m + 10, 28]]) rect(g, a, r, b, 1, RULE);
    dither(g, m - 38, r, 6, 1, "y", 2);
    bookMark(g, book, m, r, colour);
  };
  if (leaf.title) {
    const name = lettered(leaf.title, room.w - 6);
    const top = Math.round(room.h * 0.42) - (rows(name) >> 1);
    for (const r of [top - 12, top + rows(name) + 9]) {
      rect(g, 8, r, room.w - 16, 1, RULE);
      dither(g, 2, r, 6, 1, RULE, 2);
      dither(g, room.w - 8, r, 6, 1, RULE, 2);
      for (const [a, b] of [[0, 2], [1, 1], [2, 0]]) {
        rect(g, m - a, r - b, a * 2 + 1, 1, HEAD);
        rect(g, m - a, r + b, a * 2 + 1, 1, HEAD);
      }
    }
    write(g, name, m, top, HEAD, "center");
    bookMark(g, book, m, top + rows(name) + 26, "#7c2420");
  } else {
    for (const { b, y: at, h } of leaf.blocks) b.draw(g, at, h, art);
    if (leaf.end !== undefined) stamp(leaf.end, "#7c2420");
    // Nothing on it: only the book's stamp, in the middle.
    else if (!leaf.blocks.length && leaf.heading) stamp(Math.round(room.h * 0.45), "#7c2420");
  }
  g.restore();
}

/** What can be tapped or pointed at on it, inside the writable part. */
export function spotsOf(leaf: Leaf): Spot[] {
  const out: Spot[] = [];
  let box: Spot | null = null;
  for (const { b, y, h } of leaf.blocks) {
    const spots = b.spots?.(y, h) ?? [];
    if (!b.group) {
      box = null;
      out.push(...spots);
      continue;
    }
    if (!box || box.cls !== b.group) out.push((box = { cls: b.group, x: 0, y, w: 0, h: 0, inside: [] }));
    for (const s of spots) {
      box.inside!.push({ ...s, y: s.y - box.y });
      box.w = Math.max(box.w, s.x + s.w);
      box.h = Math.max(box.h, s.y + s.h - box.y);
    }
  }
  return out;
}
