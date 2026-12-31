// ============================================================================
// PixelMarks — what the battle shows over and under its units, drawn by hand in
// sprite pixels: health bars with their level, the marks of what ails a unit,
// the numbers that fly off a hit, the Hunter's trap, the Forge Golem's vents and
// the band's campfire.
// ============================================================================

import type { StatusEffectType, Unit } from "@/types";
import { glyph, textWidth } from "@/components/pixel/font";
import { dither, dot, ellipse, icon, noise, rect, type Ink } from "@/components/pixel/kit";
import { inSpritePixels } from "./PixelPass";

type Ctx = CanvasRenderingContext2D;

const small = (w: number, h: number, draw: (g: Ctx) => void): HTMLCanvasElement => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d");
  if (g) draw(g);
  return c;
};

// --- health bars ------------------------------------------------------------

/** Figures 3 x 5: the smallest that read. */
const FIGURES: Record<string, readonly string[]> = {
  0: ["###", "#.#", "#.#", "#.#", "###"], 1: [".#.", "##.", ".#.", ".#.", "###"], 2: ["###", "..#", "###", "#..", "###"],
  3: ["###", "..#", ".##", "..#", "###"], 4: ["#.#", "#.#", "###", "..#", "..#"], 5: ["###", "#..", "###", "..#", "###"],
  6: ["###", "#..", "###", "#.#", "###"], 7: ["###", "..#", ".#.", ".#.", ".#."], 8: ["###", "#.#", "###", "#.#", "###"],
  9: ["###", "#.#", "###", "..#", "###"],
};
const levels = new Map<number, HTMLCanvasElement>();
/** The level on its little brass plate, 9 rows tall. */
export function levelPlate(level: number): HTMLCanvasElement {
  let c = levels.get(level);
  if (c) return c;
  const s = String(level);
  const w = s.length * 4 + 3;
  c = small(w, 9, (g) => {
    rect(g, 0, 0, w, 9, "k");
    rect(g, 1, 1, w - 2, 7, "x");
    rect(g, 1, 1, w - 2, 1, "h");
    [...s].forEach((ch, i) => FIGURES[ch]?.forEach((row, j) => [...row].forEach((p, q) => p === "#" && dot(g, 2 + i * 4 + q, 2 + j, "F"))));
  });
  levels.set(level, c);
  return c;
}

const HP: Record<Unit["team"], readonly [light: Ink, body: Ink, dark: Ink]> = {
  player: ["l", "J", "L"],
  enemy: ["f", "Q", "q"],
};
function filled(g: Ctx, x: number, y: number, w: number, h: number, [light, body, dark]: readonly [Ink, Ink, Ink]): void {
  rect(g, x, y, w, h, body);
  rect(g, x, y, w, 1, light);
  if (h > 2) rect(g, x, y + h - 1, w, 1, dark);
}

/** `width` and the height that goes with it are in field units; `ratio` is
 *  sprite pixels to a field unit. */
export function pixelBar(ctx: Ctx, k: number, ratio: number, u: Unit, cx: number, top: number, width: number): void {
  const w = Math.max(16, Math.round(width * ratio));
  const h = Math.max(2, Math.round(3.4 * ratio));
  inSpritePixels(ctx, k, cx, top, (g) => {
    const x = -(w >> 1);
    const under = (part: number, inks: readonly [Ink, Ink, Ink]) => {
      rect(g, x - 1, h + 1, w + 2, 3, "k");
      rect(g, x, h + 1, w, 2, "1");
      filled(g, x, h + 1, Math.round(w * Math.max(0, Math.min(1, part))), 2, inks);
    };
    rect(g, x - 1, -1, w + 2, h + 2, "k");
    rect(g, x, 0, w, h, "1");
    const part = Math.max(0, u.hp / u.maxHp);
    // Whoever still stands has a sliver left.
    const f = part > 0 ? Math.max(1, Math.round(w * part)) : 0;
    filled(g, x, 0, f, h, HP[u.team]);
    const s = Math.min(w - f, Math.round(w * Math.min(1, u.shieldHp / u.maxHp)));
    if (s > 0) filled(g, x + f, 0, s, h, ["D", "6", "5"]);
    // A notch for each move he still has to show: he cannot be hurt past it (BossStrength).
    for (const m of u.marks ?? []) {
      const at = x + Math.max(1, Math.round(w * m.at));
      rect(g, at - 1, -2, 3, h + 4, "k");
      rect(g, at, -1, 1, h + 2, m === u.marks![0] && m.waited !== undefined ? "D" : "F");
    }
    if (u.castTicks > 0 && u.castTicksMax > 0) under(1 - u.castTicks / u.castTicksMax, ["F", "H", "G"]);
    else if ((u.ultChargeMax ?? 0) > 0) {
      const spree = (u.spreeTicks ?? 0) > 0;
      under(spree ? 1 : u.ultCharge / u.ultChargeMax, spree ? ["E", "f", "e"] : ["H", "G", "h"]);
    }
    if (u.level > 1) {
      const plate = levelPlate(u.level);
      g.drawImage(plate, x - plate.width, -1 - ((9 - (h + 2)) >> 1));
    }
  });
}

// --- what ails them ---------------------------------------------------------

export type Ail = StatusEffectType | "bleed" | "skin1" | "skin2" | "skin3" | "skin4" | "pin" | "aim1" | "aim2" | "aim3";
const AILS: Partial<Record<Ail, readonly string[]>> = {
  burn: ["....E....", "...EE....", "..EEE.E..", "..EFE.EE.", ".EEFFEEE.", ".EFFFFEE.", ".fFFDFFf.", "..fFDFf..", "...fff..."],
  slow: ["....t....", ".t..t..t.", "..t.t.t..", "...tDt...", "tttDDDttt", "...tDt...", "..t.t.t..", ".t..t..t.", "....t...."],
  // (Slowed by an arrow in the leg, not by the cold.)
  pin: ["DQ.....QD", "QDQ...QDQ", ".QDQ.QDQ.", "....H....", "....H....", "....H....", ".6..6..6.", "..66666..", "...666..."],
  stun: ["....F....", "....F....", "...FHF...", "..FHDHF..", "FFHDDDHFF", "..FHDHF..", "...FHF...", "....F....", "....F...."],
  shield: ["666666666", "6DDDuddd6", "6DDDuddd6", "6uuuuuuu6", "6DDDuddd6", ".6DDudd6.", ".6DDudd6.", "..6Dud6..", "...666..."],
  haste: ["....F....", "...FHF...", "..FH.HF..", ".FH...HF.", "....F....", "...FHF...", "..FH.HF..", ".FH...HF.", "........."],
  poison: ["....l....", "....l....", "...lll...", "..lDlll..", "..Dllll..", ".lDllllJ.", ".lllllJJ.", "..lllJJ..", "...JJJ..."],
  bleed: ["....Q....", "....Q....", "...QQQ...", "..QDQQQ..", "..DQQQQ..", ".QDQQQQq.", ".QQQQQqq.", "..QQQqq..", "...qqq..."],
  curse: [".vvvvvvv.", "vvvvvvvvv", "vkkkvkkkv", "vkEkvkEkv", "vvvvkvvvv", ".vvvvvvv.", "..vkvkv..", "..vkvkv..", "..V.V.V.."],
  regen: ["...lll...", "...lDl...", "...lDl...", "lllllllll", "lDDDDDDlJ", "llllllllJ", "...lDJ...", "...llJ...", "...JJJ..."],
  // (A double axe: an Orc has roared.)
  war_cry: ["DE..H..ED", "DEE.H.EED", "DEEEHEEED", "DEEEHEEED", "DEE.H.EED", "DE..H..ED", "....G....", "....G....", "....G...."],
  // (A clock: a Time Warp.)
  time_warp: ["..vvvvv..", ".vDDDDDv.", "vDDDkDDDv", "vDDDkDDDv", "vDDDkkkDv", "vDDDDDDDv", "vDDDDDDDv", ".vDDDDDv.", "..vvvvv.."],
  silence: ["..DDDDD..", ".DDDDDDD.", "QDDDDDDDQ", "DQDDDDDQD", "DDQDDDQDD", "DDDQDQDDD", ".DDDQDDD.", "..DQDQD..", ".DQ...Q.."],
  stealth: [".........", "..66666..", ".6.....6.", "6..ddd..6", "6..dkd..6", ".6.....6.", "..66666..", ".6..6..6.", "........."],
  death_immune: ["...HHH...", "..HF.HH..", "..H...H..", "..HH.HH..", ".HHHHHHH.", ".hhHHHhh.", "...HH....", "...HH....", "...hh...."],
  taunt: ["..fffff..", "..fEEEf..", "..fEEEf..", "..fEEEf..", "...fEf...", "...fff...", ".........", "...fEf...", "...fff..."],
  // (An Archer has his eye on it: the target lights up from the outside in.)
  aim1: ["..DDDDD..", ".D66666D.", "D6.....6D", "D6.666.6D", "D6.6.6.6D", "D6.666.6D", "D6.....6D", ".D66666D.", "..DDDDD.."],
  aim2: ["..DDDDD..", ".DEEEEED.", "DE.....ED", "DE.DDD.ED", "DE.D6D.ED", "DE.DDD.ED", "DE.....ED", ".DEEEEED.", "..DDDDD.."],
  aim3: ["..HHHHH..", ".HEEEEEH.", "HEDDDDDEH", "HEDEEEDEH", "HEDEHEDEH", "HEDEEEDEH", "HEDDDDDEH", ".HEEEEEH.", "..HHHHH.."],
  fear: ["..66666..", ".6DDDDD6.", "6DkkDkkD6", "6DkkDkkD6", "6DDDDDDD6", "6DDkkkDD6", "6DDkkkDD6", ".6DkkkD6.", "..66666.."],
};
/** Side of a mark with its black line, and how far apart they stand. */
const AIL = 11;
// His skin, four plates of it: as many are up as there are foes about him.
for (const n of [1, 2, 3, 4] as const)
  AILS[`skin${n}`] = Array.from({ length: 9 }, (_, y) => Array.from({ length: 9 }, (_, x) => {
    if (x === 4 || y === 4 || (y > 6 && (x < y - 6 || 8 - x < y - 6))) return ".";
    const up = n > (y > 4 ? 0 : 2) + (x > 4 ? 1 : 0);
    return up ? (y % 5 === 0 ? "H" : "G") : "x";
  }).join(""));
const ails = new Map<Ail, HTMLCanvasElement>();
export function ailMark(type: Ail): HTMLCanvasElement | null {
  const art = AILS[type];
  if (!art) return null;
  let c = ails.get(type);
  if (c) return c;
  c = small(AIL, AIL, (g) => {
    art.forEach((row, j) => [...row].forEach((ch, i) => {
      if (ch === ".") return;
      rect(g, i, j + 1, 3, 1, "k");
      rect(g, i + 1, j, 1, 3, "k");
    }));
    icon(g, art, 1, 1);
  });
  ails.set(type, c);
  return c;
}
/** A row of them, its foot on `foot`, centred on the unit. */
export function pixelAils(ctx: Ctx, k: number, types: readonly Ail[], cx: number, foot: number): void {
  const marks = types.map(ailMark).filter((m) => m !== null);
  if (marks.length === 0) return;
  inSpritePixels(ctx, k, cx, foot, (g) => {
    marks.forEach((m, i) => g.drawImage(m, i * AIL - ((marks.length * AIL) >> 1), -AIL));
  });
}

// --- numbers ----------------------------------------------------------------

const TEXT_INK: Record<string, string> = { heal: "#9be05a", crit: "#ffd978", damage: "#ff9a86" };
const words = new Map<string, HTMLCanvasElement>();
function word(value: string, kind: string): HTMLCanvasElement {
  const key = `${kind}:${value}`;
  let c = words.get(key);
  if (c) return c;
  if (words.size > 400) words.clear();
  const w = textWidth(value, "bold") + 2;
  c = small(w, 10, (g) => {
    const pass = (dx: number, dy: number, ink: string) => {
      g.fillStyle = ink;
      let x = 1 + dx;
      for (const ch of value) {
        const l = glyph(ch, "bold");
        for (const [px, py] of l.px) g.fillRect(x + px, 1 + dy + py, 1, 1);
        x += l.w + 1;
      }
    };
    for (let i = 0; i < 9; i++) pass((i % 3) - 1, Math.floor(i / 3) - 1, "#111118");
    pass(0, 1, "#111118");
    pass(0, 0, TEXT_INK[kind] ?? TEXT_INK.damage);
  });
  words.set(key, c);
  return c;
}
/** `t` 0..1 of its life. It stays solid, then goes in two steps. */
export function pixelNumber(ctx: Ctx, k: number, value: string, kind: string, x: number, y: number, t: number): void {
  const c = word(value, kind);
  inSpritePixels(ctx, k, x, y - t * 22, (g) => {
    g.globalAlpha = t < 0.6 ? 1 : t < 0.82 ? 0.66 : 0.33;
    g.drawImage(c, -(c.width >> 1), -8);
  });
}

// --- the Hunter's trap ------------------------------------------------------

const TRAP = [
  "...6..6...6..6...",
  "..66d66d.d66d66..",
  ".6ddkkkkkkkkkdd6.",
  "6dkk..zzzzz..kkd6",
  "6dk..zyyyyyx..kd6",
  "6dkk..xxxxx..kkd6",
  ".ddcckkkkkkkccdd.",
  "..cc6cc6c6cc6cc..",
  "....6..6.6..6....",
];
export function pixelTrap(ctx: Ctx, k: number, x: number, y: number): void {
  inSpritePixels(ctx, k, x, y, (g) => {
    ellipse(g, 0, 3, 9, 3, "K", 2);
    icon(g, TRAP, -8, -5);
  });
}

/** An arrow in somebody's leg (the Archer's Pinning Arrow), its feathers up and to the
 *  right; `turned`: to the left; `low`: down. Its point is at (x, y). */
const PIN = [
  "......kkkk",
  ".....kQQHk",
  "....kQQHQk",
  "....kQHQQk",
  "...kHGkkk.",
  "..kHGk....",
  ".kHGk.....",
  "kHGk......",
  ".kk.......",
];
export function pixelPin(ctx: Ctx, k: number, x: number, y: number, turned: boolean, low: boolean): void {
  inSpritePixels(ctx, k, x, y, (g) => {
    g.scale(turned ? -1 : 1, low ? -1 : 1);
    icon(g, PIN, 0, -8);
  });
}

/** The Forge Golem's vent: the floor split open over the fire. */
const VENT = [
  "...........kkk....",
  "..kkk....kkfqkkk..",
  ".kqffkkkkfEEfkfqk.",
  "kqfEEfffEFFEfkkkk.",
  ".kkfEFFFFEffk.....",
  "...kffEEffkfqk....",
  "..kqkkfffkkkkfk...",
  "..kk..kqfk...kk...",
  ".......kk.........",
];
export function pixelVent(ctx: Ctx, k: number, x: number, y: number, t: number): void {
  inSpritePixels(ctx, k, x, y, (g) => {
    g.globalAlpha = 0.3 + 0.05 * [0, 1, 2, 1][Math.floor(t * 6) & 3];
    ellipse(g, 0, 1, 15, 7, "f", 2);
    g.globalAlpha = 1;
    icon(g, VENT, -9, -4);
    // Embers go up out of it.
    for (let i = 0; i < 5; i++) {
      const s = (t * 1.1 + i * 0.37) % 1;
      if (s < 0.85) dot(g, Math.round(-6 + ((i * 7) % 13) + Math.sin(s * 5 + i)), Math.round(-1 - 17 * s), s < 0.35 ? "F" : s < 0.6 ? "E" : "f");
    }
  });
}

// --- the campfire -----------------------------------------------------------

const LOGS = [
  "....kkk.........kkk....",
  "...kxyyk.......kyyxk...",
  "....kxyykk...kkyyxk....",
  ".....kkxyykkkyyxkk.....",
  "..55...kkxyyyxkk...45..",
  ".5665.kkkyyyyykkk.4554.",
  ".4553kxyyxkkkxyyxk3443.",
  "..33kxyxkk...kkxyxk33..",
  "....kkkk.45.54.kkkk....",
  "........3554453........",
  ".........33.33.........",
];
/** The fire's own pace: ten pictures a second. */
const beat = (t: number) => Math.floor(t * 10);
/** Logs in a ring of stones, and the light on the floor round them. */
export function pixelLogs(ctx: Ctx, k: number, x: number, y: number, t: number, doused: boolean): void {
  inSpritePixels(ctx, k, x, y, (g) => {
    if (!doused) {
      const wide = [0, 1, 0, 2][beat(t) & 3];
      g.globalAlpha = 0.3;
      ellipse(g, 0, 2, 38 + wide, 17, "f", 4);
      ellipse(g, 0, 2, 27 + wide, 12, "E", 2);
      g.globalAlpha = 0.45;
      ellipse(g, 0, 2, 17, 8, "E", 1);
      g.globalAlpha = 1;
    }
    ellipse(g, 0, 5, 13, 4, "K", 2);
    icon(g, LOGS, -11, -3);
    if (doused) {
      // Charred through, one ember still going.
      dither(g, -6, -2, 13, 7, "k", 2);
      if (Math.sin(t * 3) > -0.5) rect(g, -1, 2, 2, 1, "f");
      dot(g, 3, 3, Math.sin(t * 3 + 2) > 0 ? "f" : "e");
    } else {
      rect(g, -3, 1, 7, 2, "f");
      rect(g, -1, 1, 3, 1, "F");
    }
  });
}
export function pixelFlame(ctx: Ctx, k: number, x: number, y: number, t: number, doused: boolean): void {
  inSpritePixels(ctx, k, x, y, (g) => {
    if (doused) {
      for (let i = 0; i < 4; i++) {
        const p = (t * 0.32 + i / 4) % 1;
        const r = 1 + Math.round(p * 3);
        const at = Math.round(Math.sin(t * 1.3 + i * 1.7) * 5 * p);
        ellipse(g, at, 1 - Math.round(p * 34), r, r, p < 0.5 ? "4" : "3", p < 0.25 ? 1 : p < 0.7 ? 2 : 4);
      }
      return;
    }
    const r = noise(beat(t) * 7919 + 3);
    const tall = 19 + Math.floor(r() * 4);
    const lean = Math.round((r() - 0.5) * 3);
    const sides = Array.from({ length: tall }, () => (r() < 0.4 ? 1 : 0));
    const layer = (h: number, wide: number, c: Ink) => {
      for (let j = 0; j < h; j++) {
        const p = j / h;
        const w = Math.round(wide * Math.sin(Math.PI * (0.32 + p * 0.68)) * (1 - p * 0.35)) + (c === "e" || c === "f" ? sides[j] : 0);
        const cx = Math.round(lean * p * p + Math.sin(beat(t) * 0.9 + j * 0.45) * p * 1.6);
        if (w > 0) rect(g, cx - w, 2 - j, w * 2 + 1, 1, c);
      }
    };
    layer(tall, 7, "e");
    layer(tall - 2, 6, "f");
    layer(tall - 6, 5, "E");
    layer(tall - 11, 3, "F");
    layer(5, 1, "D");
    // Sparks going up.
    for (let i = 0; i < 4; i++) {
      const p = (t * 0.9 + i * 0.27) % 1;
      const s = noise(i * 31 + Math.floor(t * 0.9 + i * 0.27))();
      dot(g, Math.round((s - 0.5) * 14 + Math.sin(t * 5 + i) * 1.5), -8 - Math.round(p * 24), p < 0.5 ? "F" : p < 0.8 ? "E" : "f");
    }
  });
}
