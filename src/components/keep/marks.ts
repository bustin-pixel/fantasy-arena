// ============================================================================
// The mark stamped on each book of the Compendium: A in the book's own bright
// ink, a in its shade, k an eye or a hollow.
// ============================================================================

import { dot, type Ctx } from "@/components/pixel/kit";

const MARKS: Record<string, readonly string[]> = {
  depths: [
    "...........",
    "..aa.......",
    ".aAAa.aaa..",
    ".AAAAAAAAa.",
    "AAkAAAAAAAa",
    "AAAAAAAAAAA",
    ".aAAAAAAAaA",
    "..AaaaAAa.A",
    "..a.a..a..A",
    ".........A.",
    "...........",
  ],
  nine: [
    "...AAAA...",
    "..AA..AA..",
    "..AA..AA..",
    ".AAAAAAAA.",
    "AAAAAAAAAA",
    "AAAAkkAAAA",
    "AAAAkkAAAA",
    "aAAAAAAAAa",
    ".aaaaaaaa.",
  ],
  bonefields: [
    "..AAAAAAA..",
    ".AAAAAAAAA.",
    ".AAAAAAAAA.",
    ".AkkAAAkkA.",
    ".AkkAAAkkA.",
    ".AAAAkAAAA.",
    "..AAkkkAA..",
    "..aAAAAAa..",
    "...AkAkA...",
    "...aAaAa...",
  ],
  wilds: [
    "...AA.AA...",
    "...AA.AA...",
    ".AA.....AA.",
    ".AA.AAA.AA.",
    "...AAAAA...",
    "..AAAAAAA..",
    "..AAAAAAA..",
    "..AAa.aAA..",
  ],
  overgrowth: [
    ".........AA",
    "......AAAA.",
    "....AAAAaA.",
    "...AAAAaAA.",
    "..AAAAaAAA.",
    "..AAAaAAA..",
    "..AAaAAAA..",
    "..AaAAAA...",
    "..aAAA.....",
    ".a.........",
    "a..........",
  ],
  sealed_vault: [
    ".....A.....",
    ".....A.....",
    "....AAA....",
    "....AAA....",
    "..AAAaAAA..",
    "AAAAaaaAAAA",
    "..AAAaAAA..",
    "....AAA....",
    "....AAA....",
    ".....A.....",
    ".....A.....",
  ],
  deep_forge: [
    "....AAA....",
    ".AA.AAA.AA.",
    ".AAAAAAAAA.",
    "..AAAAAAA..",
    "AAAA...AAAA",
    "AAAA...AAAA",
    "AAAA...AAAA",
    "..AAAAAAA..",
    ".AAAAAAAAA.",
    ".AA.AAA.AA.",
    "....AAA....",
  ],
  eclipse_spire: [
    "...AAAA....",
    "..AAAa.....",
    ".AAAa......",
    "AAAAa......",
    "AAAAa.....A",
    "AAAAa.....A",
    "AAAAAa...aA",
    ".AAAAAaaAA.",
    "..AAAAAAA..",
    "...AAAAA...",
  ],
  fallen_cathedral: [
    ".....A.....",
    "....AAA....",
    ".....A.....",
    "....AAA....",
    "...AAAAA...",
    "..AAA.AAA..",
    ".AAAA.AAAA.",
    ".AA.AAA.AA.",
    ".AA.A.A.AA.",
    ".AAAA.AAAA.",
    ".AAAA.AAAA.",
  ],
  rogues_den: [
    ".....A.....",
    "....AAa....",
    "....AAa....",
    "....AAa....",
    "....AAa....",
    "....AAa....",
    "..AAAAAAA..",
    ".....a.....",
    ".....a.....",
    "....AAA....",
  ],
  heroes: [
    "A.........A",
    "AA.......AA",
    ".AA.....AA.",
    "..AA...AA..",
    "...AA.AA...",
    "....AAA....",
    "a..AA.AA..a",
    ".aAA...AAa.",
    "..aa...aa..",
    ".a.aa.aa.a.",
    "a.........a",
  ],
  tendencies: [
    "...AAAAA...",
    ".AAA...AAA.",
    "AA..AAA..AA",
    "A..AAaAA..A",
    "A..AaaaA..A",
    "AA..AaA..AA",
    ".AAA...AAA.",
    "...AAAAA...",
  ],
  boons: [
    ".AAA...AAA.",
    "AAAAA.AAAAA",
    "AA..AAA..AA",
    "AA...A...AA",
    "AA..AAA..AA",
    "AAAAA.AAAAA",
    ".AAA...AAA.",
  ],
  items: [
    "..AAAAAAA..",
    ".AAaAAAaAA.",
    "AAaAAAAAaAA",
    "aaaaaaaaaaa",
    ".AAAAaAAAA.",
    "..AAAaAAA..",
    "...AAaAA...",
    "....AaA....",
    ".....A.....",
  ],
};

/** `c` (#rrggbb) at k of its light. */
const lit = (c: string, k: number): string =>
  `rgb(${[1, 3, 5].map((i) => Math.round(parseInt(c.slice(i, i + 2), 16) * k)).join(",")})`;

/** Centred on (cx, cy), with a shadow pressed into the leather. */
export function bookMark(g: Ctx, id: string, cx: number, cy: number, accent: string): void {
  const rows = MARKS[id];
  if (!rows) return;
  const x0 = cx - (rows[0].length >> 1);
  const y0 = cy - (rows.length >> 1);
  const each = (f: (x: number, y: number, ch: string) => void) =>
    rows.forEach((r, j) => [...r].forEach((ch, i) => ch !== "." && f(x0 + i, y0 + j, ch)));
  g.fillStyle = "rgba(8,8,12,0.75)";
  each((x, y) => g.fillRect(x + 1, y + 1, 1, 1));
  each((x, y, ch) => {
    if (ch === "k") return dot(g, x, y, "k");
    g.fillStyle = lit(accent, ch === "A" ? 1 : 0.62);
    g.fillRect(x, y, 1, 1);
  });
}

/** Every book has one (the specs check). */
export const hasMark = (id: string): boolean => id in MARKS;
