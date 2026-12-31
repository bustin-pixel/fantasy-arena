// ============================================================================
// Pixel UI kit — the dark-keep look: forged iron plates, riveted trim, dressed
// stone, rarity frames, purses and buttons, all stamped as whole art pixels.
// Pure drawing on a 2D context at 1 unit = 1 art pixel; `PixelCanvas` scales
// the result up. Nothing here is ever anti-aliased, blurred or rotated.
//
// The look was approved as a mockup, so every number below is a picked one.
// ============================================================================

import { glyph, textWidth, wrapText, type Face } from "./font";

export type Ctx = CanvasRenderingContext2D;

/** The whole palette, one key a colour. */
const C = {
  K: "#08080c", k: "#111118", 1: "#1c1c25", 2: "#2a2a35", 3: "#3d3e4a", 4: "#565865", 5: "#767a86", 6: "#a0a5ae",
  a: "#1a2230", b: "#2b3648", c: "#435066", d: "#6a7a92",
  w: "#20150f", x: "#382417", y: "#543822", z: "#7a5632", R: "#8f4b26",
  o: "#330d12", p: "#5a151b", q: "#872126", Q: "#b5392f",
  m: "#1a2946", M: "#2c426b",
  h: "#7a5e22", G: "#b8913a", H: "#e6c868",
  B: "#8a826f", C: "#c6bca1", D: "#efe8d2",
  e: "#7c2410", f: "#cc4a1a", E: "#f39128", F: "#ffd978",
  U: "#27507a", u: "#4f8cc4", V: "#4a2f78", v: "#9164cc",
  j: "#1b2a1c", L: "#2e4424", J: "#46622c", l: "#7fae45", t: "#63cfc8",
} as const;
export type Ink = `${keyof typeof C}`;

// --- primitives -------------------------------------------------------------

export function rect(g: Ctx, x: number, y: number, w: number, h: number, c: Ink): void {
  if (w <= 0 || h <= 0) return;
  g.fillStyle = C[c];
  g.fillRect(x | 0, y | 0, w | 0, h | 0);
}
export const dot = (g: Ctx, x: number, y: number, c: Ink): void => rect(g, x, y, 1, 1, c);

/** Ordered dither: 1 solid, 2 half, 4 a quarter, 8 an eighth. */
type Dither = 1 | 2 | 4 | 8;
function on(i: number, j: number, p: Dither): boolean {
  if (p === 1) return true;
  if (p === 2) return ((i + j) & 1) === 0;
  if (p === 4) return (j & 1) === 0 && ((i + (j & 2 ? 1 : 0)) & 1) === 0;
  return ((i & 3) === 0 && (j & 3) === 0) || ((i & 3) === 2 && (j & 3) === 2);
}
export function dither(g: Ctx, x: number, y: number, w: number, h: number, c: Ink, p: Dither): void {
  g.fillStyle = C[c];
  for (let j = y; j < y + h; j++) {
    for (let i = x; i < x + w; i++) if (on(i, j, p)) g.fillRect(i, j, 1, 1);
  }
}
export function ellipse(g: Ctx, cx: number, cy: number, rx: number, ry: number, c: Ink, p: Dither): void {
  g.fillStyle = C[c];
  for (let dy = -ry; dy <= ry; dy++) {
    const hw = Math.floor(rx * Math.sqrt(Math.max(0, 1 - (dy * dy) / (ry * ry + 0.01))) + 0.5);
    for (let i = cx - hw; i <= cx + hw; i++) if (on(i, cy + dy, p)) g.fillRect(i, cy + dy, 1, 1);
  }
}
export function clipped(g: Ctx, x: number, y: number, w: number, h: number, draw: () => void): void {
  g.save();
  g.beginPath();
  g.rect(x, y, w, h);
  g.clip();
  draw();
  g.restore();
}
/** Seeded noise for stonework and sparks. Presentation only, never the match RNG. */
export function noise(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
/** Greys and darkens what is already drawn: sold goods, a button you can't press. */
export function dim(g: Ctx, x: number, y: number, w: number, h: number, light = 0.6, colour = 0.25): void {
  const img = g.getImageData(x, y, w, h);
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    const grey = d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11;
    for (let k = 0; k < 3; k++) d[i + k] = (grey + (d[i + k] - grey) * colour) * light;
  }
  g.putImageData(img, x, y);
}

// --- text -------------------------------------------------------------------

export interface TextOpts {
  face?: Face;
  align?: "left" | "center" | "right";
  /** One-pixel drop shadow. */
  shadow?: Ink;
  /** A line all the way round, for words over a picture. */
  outline?: Ink;
}
export function text(g: Ctx, s: string, x: number, y: number, c: Ink, o: TextOpts = {}): number {
  const face = o.face ?? "body";
  const w = textWidth(s, face);
  if (o.align === "center") x -= w >> 1;
  else if (o.align === "right") x -= w;
  const pass = (dx: number, dy: number, ink: Ink) => {
    g.fillStyle = C[ink];
    let cx = x + dx;
    for (const ch of s) {
      const gl = glyph(ch, face);
      for (const [px, py] of gl.px) g.fillRect(cx + px, y + dy + py, 1, 1);
      cx += gl.w + 1;
    }
  };
  if (o.outline) for (let i = 0; i < 9; i++) if (i !== 4) pass((i % 3) - 1, Math.floor(i / 3) - 1, o.outline);
  if (o.shadow) pass(1, 1, o.shadow);
  pass(0, 0, c);
  return w;
}

// --- icons (string art) -----------------------------------------------------

export const ICONS = {
  gold: ["..kkkkk..", ".kHHHGGk.", "kHHGGGGhk", "kHGGhGGhk", "kHGGhGGhk", "kHGGhGGhk", "kGGGGGhhk", ".kGhhhhk.", "..kkkkk.."],
  gem: ["...k...", "..kDk..", ".kDttk.", "kDtttUk", "kDtttUk", "kttttUk", ".kttUk.", "..kUk..", "...k..."],
  anvil: ["kkkkkkkkk.", "kddddcccbk", ".kkdccbkk.", "...kcbk...", "..kdccbk..", ".kdcccbbk.", ".kkkkkkkk."],
  /** Starmetal: a dark lump off a fallen star, still white-hot at its heart. */
  star: ["..kkkk...", ".k54F4kk.", "k554F443k", "k44FDF43k", "kFFDDDFFk", "k43FDF32k", ".k33F322k", "..k3F22k.", "...kkkk.."],
  lock: ["..kkk..", ".kdddk.", "kdk.kck", "kdk.kck", "kkkkkkk", "kHGGGhk", "kGGkGhk", "kGGkhhk", "kkkkkkk"],
} as const;
export function icon(g: Ctx, art: readonly string[], x: number, y: number): void {
  art.forEach((row, j) =>
    [...row].forEach((ch, i) => {
      if (ch !== ".") dot(g, x + i, y + j, ch as Ink);
    })
  );
}

// --- materials --------------------------------------------------------------

/** A clean iron plate: black outline, lit top-left, shaded bottom-right. */
export function plate(g: Ctx, x: number, y: number, w: number, h: number, face: Ink = "b", hi: Ink = "c", lo: Ink = "a"): void {
  rect(g, x, y, w, h, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, face);
  rect(g, x + 1, y + 1, w - 2, 1, hi);
  rect(g, x + 1, y + 1, 1, h - 2, hi);
  rect(g, x + 1, y + h - 2, w - 2, 1, lo);
  rect(g, x + w - 2, y + 1, 1, h - 2, lo);
}
export function nails(g: Ctx, x: number, y: number, w: number, step: number): void {
  for (let i = x; i < x + w; i += step) {
    dot(g, i, y, "d");
    dot(g, i + 1, y, "k");
    dot(g, i, y + 1, "k");
  }
}
const STONE: Ink[] = ["K", "k", "1", "2", "3", "4", "5", "6"];
/** The quiet dressed-stone backdrop behind menu panels. */
export function stoneWall(g: Ctx, x: number, y: number, w: number, h: number, seed: number): void {
  const CH = 12;
  const BASE = 2;
  const r = noise(seed);
  const tone = (n: number) => STONE[Math.max(0, Math.min(7, n))];
  clipped(g, x, y, w, h, () => {
    rect(g, x, y, w, h, tone(BASE - 2));
    for (let row = 0, yy = y; yy < y + h; row++, yy += CH) {
      let xx = x - (row & 1 ? 5 + Math.floor(r() * 5) : Math.floor(r() * 4));
      while (xx < x + w) {
        const bw = 20 + Math.floor(r() * 14);
        const face = BASE + (r() < 0.45 ? -1 : 0);
        const hi = tone(face + 1);
        const lo = tone(face - 1);
        const gap = tone(BASE - 2);
        rect(g, xx - 1, yy - 1, bw + 1, CH + 1, gap);
        rect(g, xx, yy, bw - 1, CH - 1, tone(face));
        rect(g, xx, yy, Math.min(bw - 1, 2 + ((xx * 7 + yy * 3) % 6)), 1, hi);
        if ((xx + yy) % 5 === 0) rect(g, xx, yy, 1, 2, hi);
        for (let n = Math.floor(r() * 3); n > 0; n--) {
          const px = xx + 2 + Math.floor(r() * (bw - 5));
          const py = yy + 2 + Math.floor(r() * (CH - 4));
          dot(g, px, py, lo);
          if (r() < 0.4) dot(g, px + 1, py + 1, hi);
        }
        if (r() < 0.07) {
          let cx = xx + 2 + Math.floor(r() * (bw - 5));
          for (let i = 1; i < CH - 1; i++) {
            dot(g, cx, yy + i, gap);
            if (r() < 0.5) cx += r() < 0.5 ? -1 : 1;
          }
        }
        xx += bw;
      }
    }
  });
}

// --- controls ---------------------------------------------------------------

const BUTTONS = {
  iron: { top: "c", foot: "b", hi: "d", edge: "d", lo: "a", ink: "D", shadow: "k" },
  ember: { top: "q", foot: "p", hi: "E", edge: "f", lo: "o", ink: "F", shadow: "o" },
  gold: { top: "G", foot: "h", hi: "H", edge: "H", lo: "x", ink: "k", shadow: undefined },
  off: { top: "2", foot: "2", hi: "3", edge: "3", lo: "1", ink: "5", shadow: undefined },
} as const satisfies Record<string, { top: Ink; foot: Ink; hi: Ink; edge: Ink; lo: Ink; ink: Ink; shadow: Ink | undefined }>;
export type ButtonKind = keyof typeof BUTTONS;

/** A forged button, `h` tall plus one row of shadow under it. The label may be
 *  followed by a price in coins. */
export function button(g: Ctx, x: number, y: number, w: number, h: number, label: string, kind: ButtonKind, coins?: string): void {
  const k = BUTTONS[kind];
  rect(g, x + 1, y, w - 2, h, "k");
  rect(g, x, y + 1, w, h - 2, "k");
  rect(g, x + 1, y + h, w - 2, 1, "K");
  const half = (h - 2) >> 1;
  rect(g, x + 1, y + 1, w - 2, half, k.top);
  rect(g, x + 1, y + 1 + half, w - 2, h - 2 - half, k.foot);
  if (kind !== "off") dither(g, x + 1, y + half, w - 2, 2, k.foot, 2);
  rect(g, x + 2, y + 1, w - 4, 1, k.hi);
  rect(g, x + 1, y + 2, 1, h - 4, k.edge);
  rect(g, x + 2, y + h - 2, w - 4, 1, k.lo);
  rect(g, x + w - 2, y + 2, 1, h - 4, k.lo);
  if (kind === "ember") {
    dot(g, x + 2, y + 2, "F");
    dot(g, x + w - 3, y + 2, "E");
  }
  if (kind !== "off" && w > 24) {
    dot(g, x + 3, y + h - 3, k.lo);
    dot(g, x + w - 4, y + h - 3, k.lo);
  }
  const lw = textWidth(label, "bold") + (coins ? 5 + 11 + textWidth(coins, "bold") : 0);
  const tx = x + ((w - lw) >> 1);
  const ty = y + ((h - 7) >> 1);
  const o: TextOpts = { face: "bold", shadow: k.shadow };
  text(g, label, tx, ty, k.ink, o);
  if (coins) {
    const cx = tx + textWidth(label, "bold") + 5;
    icon(g, ICONS.gold, cx, ty - 1);
    text(g, coins, cx + 11, ty, k.ink, o);
  }
}

const PRICE_GAP = 8;
export interface Price {
  n: string;
  kind: "gold" | "gem" | "star";
}
const PRICE_INK = { gold: "H", gem: "t", star: "F" } as const;
/** A forged button with two lines: what it does, and what that costs. */
export function tallButton(g: Ctx, x: number, y: number, w: number, h: number, label: string, kind: ButtonKind, price: Price | readonly Price[] | string, art?: readonly string[]): void {
  button(g, x, y, w, h, "", kind);
  const k = BUTTONS[kind];
  const lw = textWidth(label, "bold") + (art ? 12 : 0);
  let lx = x + ((w - lw) >> 1);
  const ty = y + ((h - 17) >> 1) + 1;
  if (art) {
    icon(g, art, lx, ty - 2 + ((9 - art.length) >> 1) + 1);
    lx += 12;
  }
  text(g, label, lx, ty, k.ink, { face: "bold", shadow: k.shadow });
  if (typeof price === "string") {
    text(g, price, x + (w >> 1), ty + 10, k.ink, { align: "center", shadow: k.shadow });
    return;
  }
  // (What is paid in two coins has both side by side.)
  const all = "kind" in price ? [price] : price;
  const wide = (p: Price) => ICONS[p.kind][0].length + 2 + textWidth(p.n);
  let px = x + ((w - all.reduce((n, p) => n + wide(p), PRICE_GAP * (all.length - 1))) >> 1);
  for (const p of all) {
    const pic = ICONS[p.kind];
    icon(g, pic, px, ty + 9);
    text(g, p.n, px + pic[0].length + 2, ty + 10, kind === "off" ? k.ink : PRICE_INK[p.kind], { shadow: kind === "off" ? undefined : "k" });
    px += wide(p) + PRICE_GAP;
  }
}

/** Width of a purse showing `s` (coins are wider than shards). */
export const purseWidth = (s: string, kind: Price["kind"]): number => textWidth(s) + (kind === "gem" ? 11 : 13);
/** The recessed socket that shows what the player carries. Drawn from x = 2 so
 *  the coin can overhang its left edge. */
export function purse(g: Ctx, s: string, kind: Price["kind"]): void {
  const w = purseWidth(s, kind);
  const x = 2;
  rect(g, x + 1, 0, w - 2, 11, "k");
  rect(g, x, 1, w, 9, "k");
  rect(g, x + 1, 1, w - 2, 9, "a");
  rect(g, x + 1, 1, w - 2, 1, "K");
  rect(g, x + 1, 9, w - 2, 1, "c");
  icon(g, ICONS[kind], kind === "gem" ? x - 1 : x - 2, 1);
  text(g, s, x + w - 3, 2, "D", { align: "right" });
}

// --- rarity -----------------------------------------------------------------

/** (Units go from Rare up; gear has a green one below it.) */
export const RARITY_INK = {
  uncommon: { c: "l", d: "J", glow: "L", name: "UNCOMMON" },
  rare: { c: "u", d: "U", glow: "m", name: "RARE" },
  epic: { c: "v", d: "V", glow: "V", name: "EPIC" },
  legendary: { c: "H", d: "h", glow: "x", name: "LEGENDARY" },
} as const satisfies Record<string, { c: Ink; d: Ink; glow: Ink; name: string }>;

/** The alcove of a piece nobody has found yet: bare stone, no light in it. */
export function darkFrame(g: Ctx, x: number, y: number, w: number, h: number): void {
  rect(g, x, y, w, h, "k");
  dither(g, x + 2, y + 2, w - 4, h - 4, "1", 4);
  rect(g, x + 1, y + 1, w - 2, 1, "3");
  rect(g, x + 1, y + 1, 1, h - 2, "3");
  rect(g, x + 1, y + h - 2, w - 2, 1, "2");
  rect(g, x + w - 2, y + 1, 1, h - 2, "2");
}

/** The alcove a piece stands in. The furniture differs as well as the colour,
 *  so the rarity still reads without colour. A legendary's crest stands one row
 *  above `y`. */
export function rarityFrame(g: Ctx, x: number, y: number, w: number, h: number, rarity: keyof typeof RARITY_INK): void {
  const q = RARITY_INK[rarity];
  rect(g, x, y, w, h, "k");
  const [mx, my] = [x + (w >> 1), y + (h >> 1)];
  // The quality's glow, over the whole box: thinning out, but right to the edges.
  dither(g, x + 2, y + 2, w - 4, h - 4, q.glow, 4);
  ellipse(g, mx, my, Math.round(w * 0.38), Math.round(h * 0.38), q.glow, 2);
  ellipse(g, mx, my, Math.round(w * 0.24), Math.round(h * 0.24), q.glow, 1);
  rect(g, x + 1, y + 1, w - 2, 1, q.c);
  rect(g, x + 1, y + 1, 1, h - 2, q.c);
  rect(g, x + 1, y + h - 2, w - 2, 1, q.d);
  rect(g, x + w - 2, y + 1, 1, h - 2, q.d);
  // The plainest of them: not even rivets.
  if (rarity === "uncommon") return;
  if (rarity === "rare") {
    for (const [cx, cy] of [[x + 1, y + 1], [x + w - 3, y + 1], [x + 1, y + h - 3], [x + w - 3, y + h - 3]]) {
      rect(g, cx, cy, 2, 2, "d");
      dot(g, cx, cy, "6");
    }
    return;
  }
  if (rarity === "legendary") {
    rect(g, x + 2, y + 2, w - 4, 1, "h");
    rect(g, x + 2, y + 2, 1, h - 4, "h");
    rect(g, x + 2, y + h - 3, w - 4, 1, "x");
    rect(g, x + w - 3, y + 2, 1, h - 4, "x");
    for (const [cx, cy, fx, fy] of [[x, y, 1, 1], [x + w - 1, y, -1, 1], [x, y + h - 1, 1, -1], [x + w - 1, y + h - 1, -1, -1]]) {
      for (let i = 0; i < 5; i++) {
        dot(g, cx + fx * i, cy, "k");
        dot(g, cx, cy + fy * i, "k");
      }
      for (let i = 1; i < 5; i++) {
        dot(g, cx + fx * i, cy + fy, "H");
        dot(g, cx + fx, cy + fy * i, "H");
      }
      dot(g, cx + fx * 2, cy + fy * 2, "G");
      dot(g, cx + fx * 3, cy + fy * 2, "h");
      dot(g, cx + fx * 2, cy + fy * 3, "h");
    }
    rect(g, mx - 3, y - 1, 7, 4, "k");
    rect(g, mx - 2, y, 5, 2, "H");
    dot(g, mx, y - 1, "k");
    rect(g, mx - 1, y, 3, 2, "E");
    dot(g, mx, y, "F");
    dot(g, mx, y + 2, "G");
    return;
  }
  rect(g, x + 2, y + 2, w - 4, 1, q.d);
  rect(g, x + 2, y + 2, 1, h - 4, q.d);
  for (const [cx, cy] of [[x, y], [x + w - 3, y], [x, y + h - 3], [x + w - 3, y + h - 3]]) {
    rect(g, cx, cy, 3, 3, "k");
    dot(g, cx + 1, cy + 1, q.c);
  }
  rect(g, mx - 2, y, 5, 3, "k");
  rect(g, mx - 1, y + 1, 3, 1, q.c);
  dot(g, mx, y + 2, q.c);
  dot(g, mx, y + 1, "D");
}

const STAR = ["..H..", "HHHHH", ".HHH.", ".H.H."];
/** `n` stars in a row centred on cx, outlined so they read on anything. */
export function stars(g: Ctx, cx: number, y: number, n: number): void {
  const x0 = cx - ((n * 6 - 1) >> 1);
  const lit = (dx: number, dy: number, c: Ink) => {
    for (let i = 0; i < n; i++) {
      STAR.forEach((row, j) => [...row].forEach((ch, q) => ch === "H" && dot(g, x0 + i * 6 + q + dx, y + j + dy, c)));
    }
  };
  for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1], [1, 1], [-1, 1]]) lit(dx, dy, "k");
  lit(0, 0, "H");
}

// --- speech -----------------------------------------------------------------

export const BUBBLE_LINE = 10;
export const bubbleSize = (lines: string[]) => ({
  w: Math.max(...lines.map((l) => textWidth(l))) + 10,
  h: lines.length * BUBBLE_LINE + 5,
});
/** A parchment bubble at (x, y) with its tail running down to (tx, ty). */
export function speech(g: Ctx, x: number, y: number, lines: string[], tx: number, ty: number): void {
  const { w, h } = bubbleSize(lines);
  const n = Math.max(1, ty - (y + h));
  const root = Math.max(x + 6, Math.min(x + w - 12, tx + (tx < x ? 8 : 0)));
  const at = (i: number) => ({ cx: Math.round(root + ((tx - root) * i) / n), hw: Math.round((1 - i / n) * 4) });
  for (let i = 0; i <= n; i++) {
    const { cx, hw } = at(i);
    rect(g, cx - 1, y + h - 1 + i, hw + 3, 1, "k");
  }
  rect(g, x + 1, y, w - 2, h, "k");
  rect(g, x, y + 1, w, h - 2, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, "C");
  rect(g, x + 1, y + 1, w - 2, 1, "D");
  rect(g, x + 1, y + h - 2, w - 2, 1, "B");
  for (let i = 0; i <= n - 2; i++) {
    const { cx, hw } = at(i);
    rect(g, cx, y + h - 1 + i, hw + 1, 1, "C");
  }
  lines.forEach((l, i) => text(g, l, x + 5, y + 4 + i * BUBBLE_LINE, "k"));
}

export { textWidth, wrapText };
