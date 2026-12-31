// ============================================================================
// RuneFx — what the Rune Golem's big moves look like (kits/runeGolem does them,
// engine/BossFx shows them with everybody else's).
//
//   Rune Slam      runes lighting up along every spoke, from him out to the walls,
//                  and the fire that comes up out of them when his fists land.
//   Runic Plating  the cracks that run out through the floor he will clear, and the
//                  stone that flies.
//   Shifting Ward  the ring of runes that goes round him, blue against magic and
//                  orange against weapons; his own runes burn in the same colour. It
//                  flares where it turns a blow aside.
//   Reforge        the pieces of a plate: thrown out, lying there alight, called up
//                  and home again.
//
// All in whole sprite pixels. What does not move is painted once and kept.
// ============================================================================
import type { BossMove, FloorMark, MarkShape, Unit, Vec2 } from "@/types";
import type { PixelFrame } from "@/assets/imageSprites";
import { getUnitDef } from "@/data/units";
import { MARK_DEPTH } from "@/engine/BossMoves";
import { canvas, clamp01, dust, ease, grit, hash, inPixels, picture, seedOf, shadow, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { CALL_HOME, CALL_LIFTS, PIECE_DOWN, PIECES_LIE, PLATE_BURSTS, SLAM_FALLS } from "@/engine/kits/runeGolemBeats";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { disc, pixelLine } from "@/engine/pixels";
import { FIELD_HEIGHT } from "@/utils/constants";

const FEET = 26;
const TICK = 50;

/** The light in him: its dark edge, its body, its heart. */
interface Light {
  wall: string;
  body: string;
  heart: string;
  hot: string;
}
const BLUE: Light = { wall: "#17324d", body: "#38bdf8", heart: "#d6f4ff", hot: "#ffffff" };
const ORANGE: Light = { wall: "#4d2410", body: "#f8883a", heart: "#ffe6c4", hot: "#ffffff" };
const SLATE: Rgb[] = [[142, 155, 176], [74, 85, 104], [195, 204, 217]];
const SPARKS: Rgb[] = [[56, 189, 248], [214, 244, 255], [134, 220, 255]];
const FLOOR_DUST: Rgb = [120, 126, 142];

// --- which picture of his ---------------------------------------------------------

const turn = (t: number, each: number, a: number, n: number): number => a + (Math.floor(t / each) % n);

export function golemClip({ id, t }: BossMove): [clip: string, frame: number] {
  if (id === "rune_slam") {
    const s = t - SLAM_FALLS;
    if (s < 0) return ["slam", t < 4 ? 0 : t < 8 ? 1 : turn(t, 3, 2, 2)];
    return ["slam", s < 3 ? 4 : s < 10 ? 5 : s < 14 ? 6 : 7];
  }
  if (id === "plate_breaks") {
    const s = t - PLATE_BURSTS;
    if (s < 0) return ["crack", t < 4 ? 0 : t < 8 ? 1 : turn(t, 2, 2, 2)];
    return ["crack", s < 3 ? 4 : s < 8 ? 5 : 6];
  }
  if (t < CALL_LIFTS) return ["call", t < 4 ? 0 : turn(t, 3, 1, 3)];
  const s = t - CALL_HOME;
  return ["call", s < -4 ? turn(t, 2, 2, 2) : s < 0 ? 4 : s < 6 ? 5 : 6];
}

/** How many plates he is seen to wear: what has flown back on shows once it is most of one. */
export const platesSeen = (u: Unit): number => (u.plates === undefined ? 3 : Math.round(u.plates));

// --- his runes, in the ward's colour -------------------------------------------------

type Inks = Readonly<Record<string, Rgb>>;
const RECOLOUR: Inks = {
  "56,189,248": [248, 136, 58],
  "31,111,159": [168, 78, 26],
  "23,50,77": [77, 36, 16],
  "214,244,255": [255, 230, 196],
  "27,75,112": [120, 54, 20],
  "134,220,255": [255, 196, 120],
  "43,134,184": [196, 96, 36],
};
/** The cells last drawn that way: there are hundreds, and a fight needs a few. */
const KEEP = 120;
const burning = new Map<string, HTMLCanvasElement>();
const strips = new WeakMap<object, number>();
let named = 0;
const nameOf = (o: object): number => {
  if (!strips.has(o)) strips.set(o, named++);
  return strips.get(o)!;
};

/** The same picture with every rune in it orange. (Nothing but the runes is that blue.) */
export const inOrange = (f: PixelFrame): PixelFrame => repainted(f, RECOLOUR, (r, _g, b) => b - r >= 38);
/** The same picture with some of its colours changed: only those `maybe` lets through are
 *  looked up. */
export function repainted(f: PixelFrame, inks: Inks, maybe: (r: number, g: number, b: number) => boolean = () => true): PixelFrame {
  const img = kept(String(nameOf(inks)), f, f.cell, (c) => {
    c.drawImage(f.img, f.sx, 0, f.cell, f.cell, 0, 0, f.cell, f.cell);
    const px = c.getImageData(0, 0, f.cell, f.cell);
    const d = px.data;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] === 0 || !maybe(d[i], d[i + 1], d[i + 2])) continue;
      const to = inks[`${d[i]},${d[i + 1]},${d[i + 2]}`];
      if (to) [d[i], d[i + 1], d[i + 2]] = to;
    }
    c.putImageData(px, 0, 0);
  });
  return { ...f, img, sx: 0 };
}

/** Another picture made out of this one (`how` says which), kept while it is in use. */
export function kept(how: string, f: PixelFrame, size: number, make: (c: Ctx) => void): PixelFrame["img"] {
  const key = `${how}:${nameOf(f.img)}:${f.sx}`;
  let cv = burning.get(key);
  if (cv) burning.delete(key);
  else {
    const made = canvas(size, size);
    cv = made.cv;
    make(made.c);
    if (burning.size >= KEEP) burning.delete(burning.keys().next().value!);
  }
  burning.set(key, cv);
  return cv as unknown as HTMLImageElement;
}
/** From the darkest of a ghost to its lightest. */
const GHOST: readonly Rgb[] = [[26, 10, 60], [66, 32, 146], [126, 84, 232], [196, 170, 255], [250, 246, 255]];
/** Most of a unit is dark: its middle tones are brought up, and drawn apart. Steel and white
 *  cloth are light enough as they are, and would come out white altogether. */
const DARK = { most: 0.45, bend: 0.62 };
const PALE = { most: 1, bend: 1.05 };
const PALE_ONES: ReadonlySet<string> = new Set(["visage_knight", "visage_cleric"]);
/** The same picture as a ghost has it: light and dark as they were, all of it violet. */
export function inViolet(f: PixelFrame, who: string): PixelFrame {
  const { most, bend } = PALE_ONES.has(who) ? PALE : DARK;
  const img = kept("ghost", f, f.cell, (c) => {
    c.drawImage(f.img, f.sx, 0, f.cell, f.cell, 0, 0, f.cell, f.cell);
    const px = c.getImageData(0, 0, f.cell, f.cell);
    const d = px.data;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] === 0) continue;
      const lum = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / 255;
      const light = Math.max(0, Math.min(1, (lum - 0.02) / most)) ** bend * (GHOST.length - 1);
      const n = Math.min(GHOST.length - 2, Math.floor(light));
      for (let j = 0; j < 3; j++) d[i + j] = Math.round(GHOST[n][j] + (GHOST[n + 1][j] - GHOST[n][j]) * (light - n));
    }
    c.putImageData(px, 0, 0);
  });
  return { ...f, img, sx: 0 };
}
export const burnsOrange = (u: Unit): boolean => u.ward?.against === "weapons" && u.ward.t >= 0 && u.state !== "dead";

// --- runes -------------------------------------------------------------------------------

/** The strokes of the runes on his stone, in a box of -1 to 1 (y up). */
const GLYPHS: [number, number][][][] = [
  [[[0, 1], [0, -1]], [[0, 1], [0.72, 0.36], [0, -0.28], [-0.72, 0.36], [0, 1]], [[-0.72, -0.92], [0, -0.44], [0.72, -0.92]]],
  [[[0, 1], [0, -1]], [[-0.9, 0.9], [0, 0.05], [0.9, 0.9]]],
  [[[-0.8, -1], [0.8, 0.25], [0, 1], [-0.8, 0.25], [0.8, -1]]],
  [[[0, 1], [0, -1]], [[-0.85, 0.45], [0.85, 0.45]], [[-0.55, -0.35], [0.55, -0.35]]],
  [[[0, 1], [0, -1]], [[-0.85, 0.42], [0.85, -0.18]]],
  [[[0, 0.95], [0.95, 0], [0, -0.95], [-0.95, 0], [0, 0.95]]],
  [[[0, 1], [0, -1]], [[-0.9, 0.15], [0, 1], [0.9, 0.15]]],
  [[[0, 1], [0, -0.1]], [[-0.9, -0.95], [0, -0.1], [0.9, -0.95]]],
];
const glyphs = new Map<string, HTMLCanvasElement>();
/** One rune, `w` by `h` from its middle. `bright` 0: burnt out, 1: dim, 2: lit, 3: blazing. */
function glyph(kind: number, w: number, h: number, bright: 0 | 1 | 2 | 3, light: Light, thick = 2): HTMLCanvasElement {
  const key = [kind, w, h, bright, light.body, thick].join("/");
  let cv = glyphs.get(key);
  if (cv) return cv;
  const made = canvas(w * 2 + 8, h * 2 + 8);
  cv = made.cv;
  const c = made.c;
  c.translate(w + 4, h + 4);
  const stroke = (ink: string, by: number, dx = 0) => {
    c.fillStyle = ink;
    for (const line of GLYPHS[kind]) pixelLine(c, line.map(([x, y]) => [x * w - by / 2 + dx, -y * h - by / 2 + dx]), by, true);
  };
  if (bright === 0) stroke("#0c0f16", thick);
  else {
    stroke(bright === 3 ? light.body : light.wall, thick + 2);
    stroke(bright === 1 ? light.wall : bright === 2 ? light.body : light.heart, thick);
    if (bright > 1 && thick > 1) stroke(bright === 3 ? light.hot : light.heart, 1);
  }
  glyphs.set(key, cv);
  return cv;
}
const put = (c: Ctx, cv: HTMLCanvasElement, x: number, y: number): void => c.drawImage(cv, Math.round(x - cv.width / 2), Math.round(y - cv.height / 2));

// --- Rune Slam ------------------------------------------------------------------------------

const EDGE = "#e4502e";
/** Between two runes of a line, and the first of them, in sprite pixels. */
const APART = 34;
const FIRST = 58;

interface Wheel {
  key: string;
  /** The floor that will go up, and the line round it. */
  fill: HTMLCanvasElement;
  edge: HTMLCanvasElement;
  /** Where he is in them. */
  x: number;
  y: number;
  /** The farthest of the runes, and each of them (from him), how far out it is. */
  far: number;
  runes: { x: number; y: number; far: number; kind: number; late: number }[];
}
const wheels = new Map<string, Wheel>();
/** The floor of the room, on the field. */
interface Room {
  x0: number;
  y0: number;
  x1: number;
}
/** To the wall itself: the field ends before it on a wide screen, and the floor goes
 *  on under the edge of a tall one. */
function toWall(m: MarkShape, room: Room): Vec2 {
  const [dx, dy] = [m.to!.x - m.pos.x, m.to!.y - m.pos.y];
  const far = (d: number, lo: number, hi: number) => (Math.abs(d) < 1e-6 ? Infinity : (d > 0 ? hi : lo) / d);
  const q = Math.min(far(dx, room.x0 + 3 - m.pos.x, room.x1 - 3 - m.pos.x), far(dy, room.y0 + 4 - FEET - m.pos.y, FIELD_HEIGHT + 40 - m.pos.y));
  return { x: m.pos.x + dx * Math.max(q, 0.2), y: m.pos.y + dy * Math.max(q, 0.2) };
}

/** Every row of a lane, as wide as it is there, made `over` wider all round. */
function lane(c: Ctx, m: MarkShape, ratio: number, over: number, row: (x: number, y: number, w: number) => void): void {
  const [dx, dy] = [(m.to!.x - m.pos.x) * ratio, (m.to!.y - m.pos.y) * ratio];
  const len = Math.hypot(dx, dy / MARK_DEPTH) || 1;
  const R = m.r * ratio + over;
  // Across it, on a floor seen at a slant.
  const [nx, ny] = [(-dy / MARK_DEPTH / len) * R, (dx / len) * R * MARK_DEPTH];
  const quad = [[nx, ny], [dx + nx, dy + ny], [dx - nx, dy - ny], [-nx, -ny]] as const;
  const ys = quad.map((q) => q[1]);
  for (let y = Math.ceil(Math.min(...ys)); y <= Math.max(...ys); y++) {
    let [a, b] = [Infinity, -Infinity];
    quad.forEach((p, i) => {
      const q = quad[(i + 1) % 4];
      if (p[1] === q[1] || y < Math.min(p[1], q[1]) || y > Math.max(p[1], q[1])) return;
      const x = p[0] + ((q[0] - p[0]) * (y - p[1])) / (q[1] - p[1]);
      [a, b] = [Math.min(a, x), Math.max(b, x)];
    });
    if (b > a) row(Math.round(a), y, Math.round(b) - Math.round(a) + 1);
  }
}

function wheelOf(on: readonly MarkShape[], ratio: number, room: Room): Wheel {
  const marks = on.map((m) => ({ ...m, to: toWall(m, room) }));
  const key = marks.map((m) => `${Math.round(m.to.x)},${Math.round(m.to.y)}`).join(";") + `@${Math.round(marks[0].pos.x)},${Math.round(marks[0].pos.y)},${ratio}`;
  let w = wheels.get(key);
  if (w) return w;
  const ends = marks.map((m) => ({ x: (m.to!.x - m.pos.x) * ratio, y: (m.to!.y - m.pos.y) * ratio }));
  const pad = Math.ceil(marks[0].r * ratio) + 4;
  const [x0, x1] = [Math.floor(Math.min(0, ...ends.map((e) => e.x))) - pad, Math.ceil(Math.max(0, ...ends.map((e) => e.x))) + pad];
  const [y0, y1] = [Math.floor(Math.min(0, ...ends.map((e) => e.y))) - pad, Math.ceil(Math.max(0, ...ends.map((e) => e.y))) + pad];
  const [fill, edge] = [canvas(x1 - x0, y1 - y0), canvas(x1 - x0, y1 - y0)];
  for (const { c } of [fill, edge]) c.translate(-x0, -y0);
  fill.c.fillStyle = BLUE.body;
  for (const m of marks) lane(fill.c, m, ratio, 0, (x, y, n) => fill.c.fillRect(x, y, n, 1));
  // The line round all of them together: they run into one another at his feet.
  for (const [ink, over] of [["rgba(20,8,12,0.75)", 1], [EDGE, 0]] as const) {
    edge.c.fillStyle = ink;
    for (const m of marks) lane(edge.c, m, ratio, over, (x, y, n) => edge.c.clearRect(x, y, n, 1));
    for (const m of marks) lane(edge.c, m, ratio, over, (x, y, n) => edge.c.fillRect(x, y, n, 1));
  }
  for (const m of marks) lane(edge.c, m, ratio, -2, (x, y, n) => edge.c.clearRect(x, y, n, 1));
  // (None of it is on the walls.)
  for (const { c } of [fill, edge]) {
    c.clearRect(x0, y0, (room.x0 - marks[0].pos.x) * ratio - x0, y1 - y0);
    c.clearRect((room.x1 - marks[0].pos.x) * ratio, y0, x1, y1 - y0);
    c.clearRect(x0, y0, x1 - x0, (room.y0 - FEET - marks[0].pos.y) * ratio - y0);
  }
  const runes: Wheel["runes"] = [];
  let far = 1;
  ends.forEach((e, i) => {
    const len = Math.hypot(e.x, e.y / MARK_DEPTH);
    far = Math.max(far, len);
    for (let d = FIRST; d < len - 8; d += APART) runes.push({ x: (e.x * d) / len, y: (e.y * d) / len, far: d, kind: (i * 3 + Math.round(d / APART) * 5) % GLYPHS.length, late: hash(i * 9 + d) });
  });
  w = { key, fill: fill.cv, edge: edge.cv, x: x0, y: y0, far, runes };
  if (wheels.size > 5) wheels.clear();
  wheels.set(key, w);
  return w;
}

/** The lines before they go off: each rune is lit as the light gets to it. */
function drawWheel(c: Ctx, w: Wheel, t: number): void {
  const out = clamp01(t / (SLAM_FALLS * 0.68)) * (w.far + APART);
  const last = clamp01((t - SLAM_FALLS + 6) / 5);
  c.globalAlpha = clamp01(t / 3) * 0.1;
  c.drawImage(w.fill, w.x, w.y);
  c.globalAlpha = 0.17 + 0.22 * last;
  c.save();
  c.beginPath();
  c.ellipse(0, 0, out, out * MARK_DEPTH, 0, 0, TAU);
  c.clip();
  c.drawImage(w.fill, w.x, w.y);
  c.restore();
  c.globalAlpha = clamp01(t / 3);
  c.drawImage(w.edge, w.x, w.y);
  for (const r of w.runes) {
    const past = out - r.far;
    put(c, glyph(r.kind, 12, 9, past < 0 ? 1 : past < 26 || last > 0 ? 3 : 2, BLUE), r.x, r.y);
  }
  c.globalAlpha = 1;
}

/** One tongue of the fire: how high it is at `q` of its life. */
const TONGUES = 6;
const tongues = new Map<number, HTMLCanvasElement>();
function tongue(kind: number, step: number): HTMLCanvasElement {
  const key = kind * 10 + step;
  let cv = tongues.get(key);
  if (cv) return cv;
  const made = canvas(34, 64);
  cv = made.cv;
  const c = made.c;
  const h = [22, 50, 56, 44, 28, 12][step];
  const wide = [13, 12, 10, 8, 6, 4][step];
  const from = [0, 0, 0, 0.12, 0.3, 0.45][step];
  for (const [ink, k] of [["#123a5e", 1], ["#1f86c4", 0.82], [BLUE.body, 0.62], [BLUE.heart, 0.36], [BLUE.hot, step < 2 ? 0.2 : 0]] as const) {
    c.fillStyle = ink;
    for (let y = Math.round(h * from); y < h * (0.5 + 0.5 * k); y++) {
      const u = y / h;
      // Each side licks up by itself.
      const side = (s: number) => wide * k * (1 - u ** 1.35) * (0.86 + 0.24 * Math.sin(u * 9 + kind * 1.9 + s + step * 1.7));
      const lean = Math.sin(kind * 2.1 + u * 4 + step) * 4 * u;
      const [l, r] = [Math.round(17 + lean - side(0)), Math.round(17 + lean + side(2.4))];
      if (r > l) c.fillRect(l, 61 - y, r - l, 1);
    }
  }
  tongues.set(key, cv);
  return cv;
}

interface Blast {
  pos: Vec2;
  marks: MarkShape[];
  wheel: Wheel | null;
  at: number;
}
const BLAST_SEC = 1.9;
/** The fire runs outward: so long to the farthest rune. */
const RUN_MS = 190;
const TONGUE_MS = 52;

function drawScorch(c: Ctx, b: Blast, ms: number): void {
  const w = b.wheel!;
  if (ms < 150) {
    c.globalAlpha = ms < 60 ? 0.62 : 0.34;
    c.drawImage(w.fill, w.x, w.y);
  }
  for (const r of w.runes) {
    const s = ms - (r.far / w.far) * RUN_MS;
    if (s < 0) {
      c.globalAlpha = 1;
      put(c, glyph(r.kind, 12, 9, 3, BLUE), r.x, r.y);
      continue;
    }
    // Burnt into the floor; then even that is gone.
    const gone = clamp01((ms - 900 - 500 * r.late) / 480);
    if (gone >= 1) continue;
    c.globalAlpha = Math.ceil((1 - gone) * 4) / 4;
    disc(c, r.x, r.y, 15, 8, "rgba(10,12,18,0.42)");
    put(c, glyph(r.kind, 12, 9, 0, BLUE), r.x, r.y);
    if (s < 620 + 240 * r.late) put(c, glyph(r.kind, 12, 9, s < 380 ? 2 : 1, BLUE), r.x, r.y);
  }
  c.globalAlpha = 1;
}
function drawBlast(c: Ctx, b: Blast, ms: number): void {
  const w = b.wheel!;
  for (const r of [...w.runes].sort((p, q) => p.y - q.y)) {
    const s = ms - (r.far / w.far) * RUN_MS;
    if (s < 0) continue;
    const step = Math.floor(s / TONGUE_MS);
    if (step < TONGUES) c.drawImage(tongue(r.kind % 5, step), Math.round(r.x) - 17, Math.round(r.y) - 58);
    grit(c, s, { at: 0, x: r.x, y: r.y, n: 5, colors: r.kind % 2 ? SLATE : SPARKS, vx: 44, vy: 130, seed: r.far + r.kind * 3, spread: 8, lie: 260 });
  }
}

// --- a plate -----------------------------------------------------------------------------------

/** The floor splits from under him, and there is light in it. */
function drawCracks(c: Ctx, m: FloorMark, t: number, ratio: number): void {
  const p = clamp01(t / (PLATE_BURSTS * 0.8));
  const seed = Math.round(m.pos.x + m.pos.y);
  const hot = t > PLATE_BURSTS - 6;
  for (let i = 0; i < 11; i++) {
    const a = (TAU * (i + 0.5 * hash(seed + i))) / 11;
    const R = m.r * ratio * (0.72 + 0.24 * hash(seed + i * 3));
    const pts: [number, number][] = [];
    for (let d = 0.16; d <= p + 0.02; d += 0.12) {
      const b = a + (hash(seed + i * 7 + Math.round(d * 50)) - 0.5) * 0.36;
      pts.push([Math.cos(b) * R * d, Math.sin(b) * R * d * MARK_DEPTH]);
    }
    if (pts.length < 2) continue;
    for (const [ink, w] of [["#0a0d13", 5], [hot ? BLUE.body : "#1f6f9f", 3], [hot ? BLUE.hot : BLUE.body, 1]] as const) {
      c.fillStyle = ink;
      pixelLine(c, pts.map(([x, y]) => [x - w / 2, y - w / 2]), w, true);
    }
  }
}

// --- the pieces of it ------------------------------------------------------------------------------

const PIECE = 72;
const IDLE_FOOT = 52;
const SMASHED_MS = 760;
/** How high over his feet they come off him, and go back on. */
const SHOULDER = 74;
const kindAt = (p: Vec2): number => (Math.round(p.x) * 3 + Math.round(p.y) * 5) % 3;

function piece(c: Ctx, kind: number, clip: "idle" | "fly", f: number, x: number, y: number): void {
  const img = picture(`rune_plate_${kind}_${clip}`);
  if (img) c.drawImage(img, f * PIECE, 0, PIECE, PIECE, Math.round(x) - PIECE / 2, Math.round(y) - (clip === "idle" ? IDLE_FOOT : PIECE / 2), PIECE, PIECE);
}
/** One on its way through the air: `q` 0 at `a`, 1 at `b`, both with how high they are. */
function flight(c: Ctx, kind: number, a: Vec2 & { up: number }, b: Vec2 & { up: number }, q: number, high: number, trail: number): void {
  const spot = (u: number) => ({ x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, up: a.up + (b.up - a.up) * u + high * 4 * u * (1 - u) });
  const now = spot(q);
  shadow(c, now.x, now.y, 13, 4);
  for (let i = 6; i > 0; i--) {
    const u = q - i * trail;
    if (u <= 0) continue;
    const s = spot(u);
    disc(c, s.x, s.y - s.up - 12, 5 - i * 0.6, 5 - i * 0.6, i > 3 ? "#1f6f9f" : BLUE.body);
  }
  piece(c, kind, "fly", Math.floor(q * 15) % 8, now.x, now.y - now.up - 14);
}

/** What of the pieces lies on the floor, under everybody: the light round each, and
 *  what runs from it to him while he calls. */
function drawPieceGround(c: Ctx, u: Unit, him: Unit | undefined, frac: number, ratio: number): void {
  const t = u.growth!.t + frac;
  if (t < PIECE_DOWN) return;
  const soon = clamp01((t - PIECES_LIE + 20) / 20);
  const beat = 0.5 + 0.5 * Math.sin(t * (0.42 + 0.4 * soon));
  c.globalAlpha = 0.2 + 0.12 * beat;
  disc(c, 0, 2, 27 + 3 * beat, 13 + beat, BLUE.body);
  c.globalAlpha = 1;
  const mv = him?.bossMove;
  if (!him || him.state === "dead" || mv?.id !== "reforge" || mv.t >= CALL_LIFTS) return;
  const [x, y] = [(him.pos.x - u.pos.x) * ratio, (him.pos.y - u.pos.y) * ratio];
  const len = Math.hypot(x, y) || 1;
  const reach = ease((mv.t + frac) / 9);
  for (let d = 22; d < len * reach - 16; d += 5) {
    const q = (((d / 40 - (mv.t + frac) * 0.16) % 1) + 1) % 1;
    const s = q < 0.3 ? 3 : 2;
    c.fillStyle = q < 0.3 ? BLUE.heart : q < 0.6 ? BLUE.body : "#1f6f9f";
    c.fillRect(Math.round((x * d) / len + 3 * Math.sin(d * 0.13)) - 1, Math.round((y * d) / len) - 1, s, s);
  }
}

/** One of them, lying there, or smashed. False: nothing left of it to see. */
export function drawPiece(ctx: Ctx, k: number, u: Unit, him: Unit | undefined, frac: number, now: number, ratio: number): boolean {
  const g = u.growth!;
  const gone = u.state === "dead" ? deadFor(u, now) * 1000 : -1;
  const called = u.eaten && him?.bossMove?.id === "reforge";
  if (called || gone > SMASHED_MS) return false;
  const kind = kindAt(u.pos);
  const seed = seedOf(u.uid);
  inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
    const t = g.t + frac;
    if (gone >= 0) {
      if (u.eaten) {
        // He is dead: the light goes out of it, and it is so much rubble.
        c.globalAlpha = gone < 260 ? 1 : gone < 420 ? 0.6 : 0.3;
        if (gone < 580) piece(c, kind, "idle", 0, 0, 0);
        c.globalAlpha = 1;
        return;
      }
      if (gone < 90) disc(c, 0, -12, 17 - gone / 9, 13 - gone / 10, gone < 45 ? BLUE.hot : BLUE.body);
      grit(c, gone, { at: 0, n: 22, y: -10, colors: SLATE, vx: 96, vy: 130, seed, spread: 12, lie: 260 });
      grit(c, gone, { at: 0, n: 12, y: -12, colors: SPARKS, vx: 120, vy: 170, g: 260, seed: seed + 40, spread: 8 });
      dust(c, gone, { at: 20, n: 10, r: 34, color: FLOOR_DUST, seed, life: 480 });
      return;
    }
    if (t < PIECE_DOWN && him) {
      const from = { x: (him.pos.x - u.pos.x) * ratio, y: (him.pos.y - u.pos.y) * ratio, up: SHOULDER };
      flight(c, kind, from, { x: 0, y: 0, up: 0 }, t / PIECE_DOWN, 44, 0.05);
      return;
    }
    const down = (t - PIECE_DOWN) * TICK;
    const mv = him?.bossMove;
    const call = mv?.id === "reforge" && him!.state !== "dead" ? clamp01((mv.t + frac) / CALL_LIFTS) : 0;
    const lift = Math.round(ease(call) * 9 + (call > 0.25 ? (g.t % 2) * 1.5 : 0));
    const dx = u.hitFlash > 0 ? (g.t % 2 ? 1 : -1) : 0;
    shadow(c, 0, 0, 20 - lift * 0.4, 6 - lift * 0.2);
    // It breathes with light, faster as he gets ready to call it.
    const each = call > 0 ? 2 : t > PIECES_LIE - 20 ? 3 : 5;
    piece(c, kind, "idle", call > 0.3 ? 2 : Math.floor(g.t / each) % 4, dx, -lift - (down < 90 ? Math.round(4 * Math.sin((down / 90) * Math.PI)) : 0));
    grit(c, down, { at: 0, n: 10, colors: SLATE, vx: 50, vy: 90, seed, spread: 14, lie: 300 });
    dust(c, down, { at: 0, n: 8, r: 28, color: FLOOR_DUST, seed, life: 420 });
  });
  return true;
}
/** How high one lies over the floor, in sprite pixels. */
export const PIECE_TOP = 44;

/** Those he has called, on their way home to him. */
function drawHoming(c: Ctx, mv: BossMove, u: Unit, frac: number, ratio: number): void {
  const s = mv.t + frac - CALL_LIFTS;
  const ticks = CALL_HOME - CALL_LIFTS;
  if (s < 0 || !mv.spots) return;
  const at = { x: 0, y: 0, up: SHOULDER - 10 };
  mv.spots.forEach((p, i) => {
    const q = clamp01((s - i * 1.1) / (ticks - i * 1.1 - 0.4));
    if (q >= 1) return;
    flight(c, kindAt(p), { x: (p.x - u.pos.x) * ratio, y: (p.y - u.pos.y) * ratio, up: 9 }, at, q ** 1.8, 26, 0.06);
  });
  const after = (s - ticks) * TICK;
  if (after >= 0) {
    if (after < 240) {
      const r = 26 + after / 5;
      disc(c, 0, -at.up, r, r * 0.86, BLUE.body, 1 - 5 / r);
      if (after < 160) disc(c, 0, -at.up, r - 5, (r - 5) * 0.86, BLUE.heart, 1 - 3 / r);
    }
    grit(c, after, { at: 0, n: 18, y: -at.up, colors: SPARKS, vx: 150, vy: 90, g: 300, seed: 5, spread: 20 });
    grit(c, after, { at: 0, n: 10, y: -at.up, colors: SLATE, vx: 110, vy: 60, seed: 9, spread: 24, lie: 200 });
  }
}

// --- the ward ---------------------------------------------------------------------------------------

const RING = 9;
const RING_X = 80;
const RING_Y = 28;
const RING_UP = 46;
/** A turned blow is seen this long. */
const TURNED_MS = 210;
const lightOf = (u: Unit): Light => (u.ward!.against === "magic" ? BLUE : ORANGE);

/** Half of the ring round him: what is behind him, or what is before. */
export function drawWard(ctx: Ctx, k: number, u: Unit, near: boolean, frac: number, now: number): void {
  const w = u.ward;
  if (!w || w.t < 0 || u.state === "dead") return;
  const t = w.t + frac;
  const light = lightOf(u);
  inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
    // Up and down a little; round and round.
    const grown = 0.6 + 0.4 * ease(t / 6);
    const spin = now * (w.against === "magic" ? 0.8 : -0.8);
    const spot = (a: number) => ({ x: Math.cos(a) * RING_X * grown, y: Math.sin(a) * RING_Y * grown - RING_UP });
    const n = 120;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU;
      if (Math.sin(a) >= 0 !== near || i % 3 === 2) continue;
      const p = spot(a + spin * 0.35);
      if (Math.sin(a + spin * 0.35) >= 0 !== near) continue;
      c.fillStyle = near ? light.body : light.wall;
      c.fillRect(Math.round(p.x), Math.round(p.y), 2, 1);
    }
    for (let i = 0; i < RING; i++) {
      const a = (i / RING) * TAU + spin;
      if (Math.sin(a) >= 0 !== near) continue;
      const p = spot(a);
      // It turns one rune after another.
      const fresh = t < 9 && t > i * 0.7;
      if (t < 9 && !fresh) continue;
      // (Those behind him are fainter.)
      if (!near) c.globalAlpha = 0.5;
      put(c, glyph((i * 5) % GLYPHS.length, 6, 8, t < i * 0.7 + 3 ? 3 : 2, light), p.x, p.y);
      c.globalAlpha = 1;
    }
    if (!near) return;
    for (const d of turned) {
      const ms = (now - d.at) * 1000;
      if (d.uid !== u.uid || ms > TURNED_MS) continue;
      const step = Math.floor(ms / 70);
      for (const [ink, out, r] of [[light.wall, 0, 7], [light.body, 0, 5], [light.hot, 0, step < 2 ? 2 : 0]] as const) {
        if (r === 0) continue;
        c.fillStyle = ink;
        for (let a = -0.42; a <= 0.42; a += 0.03) {
          const wide = 58 + out + step * 5;
          if (step === 2 && Math.round(a * 20) % 3 === 0) continue;
          c.fillRect(Math.round(Math.cos(d.a + a) * wide) - (r >> 1), Math.round(Math.sin(d.a + a) * wide * 0.72) - 56 - (r >> 1), r, r + 1);
        }
      }
    }
  });
}

// --- all of it ------------------------------------------------------------------------------------------

const blasts: Blast[] = [];
const gone = new Set<string>();
const turned: { uid: string; at: number; a: number }[] = [];
const flashed = new Map<string, number>();

const isMagic = (u: Unit): boolean => getUnitDef(u.defId).school === "magic";

export function observeGolem(units: readonly Unit[], now: number, fresh: boolean): void {
  if (fresh) {
    blasts.length = 0;
    turned.length = 0;
    gone.clear();
    flashed.clear();
  }
  for (const u of units) {
    if (u.defId !== "rune_golem" || u.state === "dead") continue;
    const mv = u.bossMove;
    if (mv?.id !== "rune_slam") gone.delete(u.uid);
    else if (mv.t >= SLAM_FALLS && !gone.has(u.uid)) {
      gone.add(u.uid);
      if (!fresh) {
        blasts.push({ pos: { ...mv.from }, marks: mv.marks!, wheel: null, at: now });
        shakeRoom(now, 9);
      }
    }
    // A blow the ward has taken most of.
    const was = flashed.get(u.uid) ?? 0;
    flashed.set(u.uid, u.hitFlash);
    const by = u.hitFlash > was && u.ward && u.ward.t >= 0 ? units.find((o) => o.uid === u.attackedByUid) : undefined;
    if (by && isMagic(by) === (u.ward!.against === "magic")) turned.push({ uid: u.uid, at: now, a: Math.atan2(by.pos.y - u.pos.y, by.pos.x - u.pos.x) });
  }
  for (let i = blasts.length - 1; i >= 0; i--) if (now - blasts[i].at > BLAST_SEC) blasts.splice(i, 1);
  while (turned.length > 0 && now - turned[0].at > TURNED_MS / 1000) turned.shift();
}

/** On the floor, under everybody. */
export function drawGolemGround(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number, room: Room): void {
  for (const b of blasts) b.wheel = wheelOf(b.marks, ratio, room);
  for (const b of blasts) inPixels(ctx, { x: b.pos.x, y: b.pos.y + FEET }, k, (c) => drawScorch(c, b, (now - b.at) * 1000));
  for (const u of units) {
    if (u.state === "dead") continue;
    const mv = u.bossMove;
    if (mv?.id === "rune_slam" && mv.t < SLAM_FALLS) inPixels(ctx, { x: mv.from.x, y: mv.from.y + FEET }, k, (c) => drawWheel(c, wheelOf(mv.marks!, ratio, room), mv.t + frac));
    if (u.growth?.kind === "plate") {
      const him = units.find((o) => o.uid === u.growth!.by);
      inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => drawPieceGround(c, u, him, frac, ratio));
    }
  }
}
/** Over the mark round him. */
export function drawPlateMark(c: Ctx, m: FloorMark, frac: number, ratio: number): void {
  drawCracks(c, m, m.t + frac, ratio);
}
/** Over everybody. */
export function drawGolemOver(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number): void {
  for (const b of blasts) {
    const ms = (now - b.at) * 1000;
    if (ms < 1100 && b.wheel) inPixels(ctx, { x: b.pos.x, y: b.pos.y + FEET }, k, (c) => drawBlast(c, b, ms));
  }
  for (const u of units) {
    const mv = u.bossMove;
    if (u.state !== "dead" && mv?.id === "reforge" && mv.t >= CALL_LIFTS) inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => drawHoming(c, mv, u, frac, ratio));
  }
}
