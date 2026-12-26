// ============================================================================
// The pixel UI's own typeface: a 5x7 body face (glyph by glyph), its bold, and
// a narrow cut for names that have to fit a small card. Hard pixels only; the
// text is stamped onto canvases by `text()` in kit.ts.
// ============================================================================

/** One glyph a line: the character, then its rows top to bottom. */
const SRC = `
A .XXX. X...X X...X XXXXX X...X X...X X...X
B XXXX. X...X X...X XXXX. X...X X...X XXXX.
C .XXX. X...X X.... X.... X.... X...X .XXX.
D XXXX. X...X X...X X...X X...X X...X XXXX.
E XXXXX X.... X.... XXXX. X.... X.... XXXXX
F XXXXX X.... X.... XXXX. X.... X.... X....
G .XXX. X...X X.... X.XXX X...X X...X .XXXX
H X...X X...X X...X XXXXX X...X X...X X...X
I XXX .X. .X. .X. .X. .X. XXX
J ..XXX ...X. ...X. ...X. ...X. X..X. .XX..
K X...X X..X. X.X.. XX... X.X.. X..X. X...X
L X.... X.... X.... X.... X.... X.... XXXXX
M X...X XX.XX X.X.X X.X.X X...X X...X X...X
N X...X XX..X X.X.X X..XX X...X X...X X...X
O .XXX. X...X X...X X...X X...X X...X .XXX.
P XXXX. X...X X...X XXXX. X.... X.... X....
Q .XXX. X...X X...X X...X X.X.X X..X. .XX.X
R XXXX. X...X X...X XXXX. X.X.. X..X. X...X
S .XXXX X.... X.... .XXX. ....X ....X XXXX.
T XXXXX ..X.. ..X.. ..X.. ..X.. ..X.. ..X..
U X...X X...X X...X X...X X...X X...X .XXX.
V X...X X...X X...X X...X X...X .X.X. ..X..
W X...X X...X X...X X.X.X X.X.X XX.XX X...X
X X...X X...X .X.X. ..X.. .X.X. X...X X...X
Y X...X X...X .X.X. ..X.. ..X.. ..X.. ..X..
Z XXXXX ....X ...X. ..X.. .X... X.... XXXXX
0 .XXX. X...X X..XX X.X.X XX..X X...X .XXX.
1 ..X.. .XX.. ..X.. ..X.. ..X.. ..X.. .XXX.
2 .XXX. X...X ....X ...X. ..X.. .X... XXXXX
3 XXXX. ....X ....X .XXX. ....X ....X XXXX.
4 ...X. ..XX. .X.X. X..X. XXXXX ...X. ...X.
5 XXXXX X.... XXXX. ....X ....X X...X .XXX.
6 .XXX. X.... X.... XXXX. X...X X...X .XXX.
7 XXXXX ....X ...X. ..X.. ..X.. ..X.. ..X..
8 .XXX. X...X X...X .XXX. X...X X...X .XXX.
9 .XXX. X...X X...X .XXXX ....X ....X .XXX.
a ..... ..... .XXX. ....X .XXXX X...X .XXXX
b X.... X.... XXXX. X...X X...X X...X XXXX.
c .... .... .XXX X... X... X... .XXX
d ....X ....X .XXXX X...X X...X X...X .XXXX
e ..... ..... .XXX. X...X XXXXX X.... .XXX.
f ..XX .X.. XXX. .X.. .X.. .X.. .X..
g ..... ..... .XXXX X...X X...X X...X .XXXX ....X .XXX.
h X.... X.... XXXX. X...X X...X X...X X...X
i X . X X X X X
j ..X ... ..X ..X ..X ..X ..X X.X .X.
k X... X... X..X X.X. XX.. X.X. X..X
l X. X. X. X. X. X. .X
m ..... ..... XX.X. X.X.X X.X.X X.X.X X.X.X
n ..... ..... XXXX. X...X X...X X...X X...X
o ..... ..... .XXX. X...X X...X X...X .XXX.
p ..... ..... XXXX. X...X X...X X...X XXXX. X.... X....
q ..... ..... .XXXX X...X X...X X...X .XXXX ....X ....X
r .... .... X.XX XX.. X... X... X...
s .... .... .XXX X... .XX. ...X XXX.
t .X.. .X.. XXX. .X.. .X.. .X.. ..XX
u ..... ..... X...X X...X X...X X...X .XXXX
v ..... ..... X...X X...X X...X .X.X. ..X..
w ..... ..... X...X X.X.X X.X.X X.X.X .X.X.
x ..... ..... X...X .X.X. ..X.. .X.X. X...X
y ..... ..... X...X X...X X...X X...X .XXXX ....X .XXX.
z ..... ..... XXXXX ...X. ..X.. .X... XXXXX
. . . . . . . X
, .. .. .. .. .. .X .X X.
: . . X . . X .
; .. .. .X .. .. .X .X X.
! X X X X X . X
? .XXX. X...X ....X ...X. ..X.. ..... ..X..
' X X . . . . .
" X.X X.X ... ... ... ... ...
- ... ... ... XXX ... ... ...
+ ... ... .X. XXX .X. ... ...
/ ..X ..X .X. .X. .X. X.. X..
( .X X. X. X. X. X. .X
) X. .X .X .X .X .X X.
% XX..X XX..X ...X. ..X.. .X... X..XX X..XX
= ... ... XXX ... XXX ... ...
& .XX.. X..X. X.X.. .X... X.X.X X..X. .XX.X
> ... X.. .X. ..X .X. X.. ...
< ... ..X .X. X.. .X. ..X ...
# .X.X. .X.X. XXXXX .X.X. XXXXX .X.X. .X.X.
_ .... .... .... .... .... .... XXXX
~ ..... ..... .X..X X.XX. ..... ..... .....
`;

export interface Glyph {
  w: number;
  /** Set pixels as [x, y]. */
  px: [number, number][];
}
export type Face = "body" | "bold" | "narrow";

const rowsOf = new Map<string, string[]>();
for (const line of SRC.split("\n")) {
  if (line.length >= 3) rowsOf.set(line[0], line.slice(2).split(" "));
}
rowsOf.set(" ", Array(7).fill("..."));
rowsOf.set("\u00b7", [".", ".", ".", "X", ".", ".", "."]); // middle dot
rowsOf.set("\u00d7", ["...", "...", "X.X", ".X.", "X.X", "...", "..."]); // multiply
rowsOf.set("\u2014", [".....", ".....", ".....", "XXXXX", ".....", ".....", "....."]); // em dash
rowsOf.set("\u2026", [".....", ".....", ".....", ".....", ".....", ".....", "X.X.X"]); // ellipsis
rowsOf.set("\u2190", [".....", "..X..", ".X...", "XXXXX", ".X...", "..X..", "....."]); // left arrow
rowsOf.set("\u2192", [".....", "..X..", "...X.", "XXXXX", "...X.", "..X..", "....."]); // right arrow
rowsOf.set("\u2212", ["...", "...", "...", "XXX", "...", "...", "..."]); // minus
rowsOf.set("\u25c6", [".....", "..X..", ".XXX.", "XXXXX", ".XXX.", "..X..", "....."]); // a shard
rowsOf.set("\u2019", rowsOf.get("'")!);

/** Bold is each pixel smeared one to the right; these close up, so they are
 *  drawn by hand. */
const BOLD: Record<string, string[]> = {
  M: ["XX...XX", "XXX.XXX", "XXXXXXX", "XX.X.XX", "XX...XX", "XX...XX", "XX...XX"],
  W: ["XX...XX", "XX...XX", "XX...XX", "XX.X.XX", "XXXXXXX", "XXX.XXX", "XX...XX"],
  N: ["XX..XX", "XXX.XX", "XXX.XX", "XXXXXX", "XX.XXX", "XX.XXX", "XX..XX"],
  m: [".......", ".......", "XXXXXX.", "XX.X.XX", "XX.X.XX", "XX.X.XX", "XX.X.XX"],
  w: [".......", ".......", "XX...XX", "XX.X.XX", "XX.X.XX", "XXXXXXX", ".XX.XX."],
};
const bold = (ch: string, rows: string[]): string[] =>
  BOLD[ch] ??
  rows.map((r) => [...r, "."].map((c, i) => (c === "X" || r[i - 1] === "X" ? "X" : ".")).join(""));

/** The narrow cut drops one column where the letter survives it: the middle of
 *  the round letters, the right-hand arm of r, t, c and s. */
const DROP: Record<string, number> = { r: 2, t: 3, c: 2, s: 2 };
const narrow = (ch: string, rows: string[]): string[] => {
  if (ch === " ") return Array(7).fill(".");
  const at = DROP[ch] ?? ("ABCDEGHOPQRSUabdeghnopquy".includes(ch) ? 2 : -1);
  return at < 0 ? rows : rows.map((r) => r.slice(0, at) + r.slice(at + 1));
};

const cut = (fn: (ch: string, rows: string[]) => string[]): Map<string, Glyph> =>
  new Map(
    [...rowsOf].map(([ch, src]) => {
      const rows = fn(ch, src);
      const px: [number, number][] = [];
      rows.forEach((r, y) => [...r].forEach((c, x) => c === "X" && px.push([x, y])));
      return [ch, { w: rows[0].length, px }];
    })
  );

const FACES: Record<Face, Map<string, Glyph>> = {
  body: cut((_, rows) => rows),
  bold: cut(bold),
  narrow: cut(narrow),
};

/** True when the typeface can write every character (the specs use this so a
 *  new item or bark can never reach the screen as question marks). */
export const canWrite = (s: string): boolean => [...s].every((ch) => rowsOf.has(ch));

export const glyph = (ch: string, face: Face): Glyph =>
  FACES[face].get(ch) ?? FACES[face].get("?")!;

export function textWidth(s: string, face: Face = "body"): number {
  let w = 0;
  for (const ch of s) w += glyph(ch, face).w + 1;
  return Math.max(0, w - 1);
}

/** Greedy word wrap to `max` art pixels. */
export function wrapText(s: string, max: number, face: Face = "body"): string[] {
  const out: string[] = [];
  let line = "";
  for (const word of s.split(" ")) {
    const next = line ? `${line} ${word}` : word;
    if (line && textWidth(next, face) > max) {
      out.push(line);
      line = word;
    } else line = next;
  }
  if (line) out.push(line);
  return out;
}
