// ============================================================================
// TapFx — what can be tapped, shown (engine/Taps says what it does).
//
//   Held            a ring of brass round it, one piece to a tap; it lights up piece by
//                   piece and flies apart when the last one is in.
//   The rift        the same ring round it (out of the ninth seal: ten taps shut it).
//   Stabbed from    a brass ring at its feet and a shield over its head: turn round.
//   behind
//   In the wrong    a brass ring at its feet and two arrows over its head: up and away.
//   place
//
// Presentation only: it reads snapshots, in the units' own pixels.
// ============================================================================
import type { Unit, Vec2 } from "@/types";
import { glyph, textWidth } from "@/components/pixel/font";
import { MIDDLE } from "@/assets/sprites";
import { canvas, clamp01, inPixels, type Ctx } from "@/engine/EntrancePixels";
import { shownAt } from "@/engine/BossFx";
import { TAPS_TO_FREE, tappable } from "@/engine/Taps";

const FEET = 26;
const [INK, IRON, RIM, BRASS, LIGHT, GLOW] = ["#0b080c", "#26252f", "#565865", "#b8913a", "#ffd978", "#fff6d8"];

/** The ring: how far out it lies, and how thick it is, sprite pixels. */
const R = 35;
const THICK = 6;
const BURST_SEC = 0.32;
const HIT_SEC = 0.12;

/** One piece of it, on its own, lit or not. */
const pieces = new Map<string, HTMLCanvasElement>();
const HALF = R + 3;
function piece(i: number, of: number, look: "dim" | "lit" | "hot"): HTMLCanvasElement {
  const key = `${i}/${of}/${look}`;
  let cv = pieces.get(key);
  if (cv) return cv;
  const made = canvas(HALF * 2 + 1, HALF * 2 + 1);
  cv = made.cv;
  const gap = 2.2;
  const inside = (x: number, y: number, more: number): boolean => {
    const d = Math.hypot(x, y);
    if (d > R + more || d < R - THICK - more) return false;
    // (From the top, with the clock.)
    const a = (Math.atan2(x, -y) + Math.PI * 2) % (Math.PI * 2);
    const from = (i / of) * Math.PI * 2;
    const to = ((i + 1) / of) * Math.PI * 2;
    const g = (gap - more) / d;
    return a >= from + g && a <= to - g;
  };
  const [body, edge] = { dim: [IRON, RIM], lit: [BRASS, LIGHT], hot: [LIGHT, GLOW] }[look];
  for (let y = -HALF; y <= HALF; y++) {
    for (let x = -HALF; x <= HALF; x++) {
      if (!inside(x, y, 1)) continue;
      const d = Math.hypot(x, y);
      made.c.fillStyle = !inside(x, y, 0) ? INK : d > R - 2 || (look !== "dim" && d > R - 4) ? edge : body;
      made.c.fillRect(x + HALF, y + HALF, 1, 1);
    }
  }
  pieces.set(key, cv);
  return cv;
}

/** TAP, in letters two pixels thick. */
let word: HTMLCanvasElement | null = null;
function tapWord(): HTMLCanvasElement {
  if (word) return word;
  const text = "TAP";
  const made = canvas(textWidth(text) * 2 + 2, 16);
  for (const [ink, spread] of [[INK, 1], [LIGHT, 0]] as const) {
    made.c.fillStyle = ink;
    let x = 1;
    for (const ch of text) {
      const g = glyph(ch, "body");
      for (const [px, py] of g.px) made.c.fillRect(x + px * 2 - spread, 1 + py * 2 - spread, 2 + spread * 2, 2 + spread * 2);
      x += (g.w + 1) * 2;
    }
  }
  return (word = made.cv);
}

const ARROW = ["....#....", "...###...", "..#####..", ".###.###.", "###...###", "##.....##"];
/** A shield: it turns round and blocks. */
const SHIELD = ["#####.#####", "##...#...##", "##...#...##", "##...#...##", "###########", "##...#...##", ".##..#..##.", "..##.#.##..", "...#####...", ".....#....."];
const signs = new Map<readonly string[], HTMLCanvasElement>();
function sign(rows: readonly string[]): HTMLCanvasElement {
  let arrow = signs.get(rows);
  if (arrow) return arrow;
  const made = canvas(rows[0].length * 2 + 2, rows.length * 2 + 2);
  for (const [ink, spread] of [[INK, 1], [LIGHT, 0]] as const) {
    rows.forEach((row, y) => [...row].forEach((ch, x) => {
      if (ch !== "#") return;
      made.c.fillStyle = ink === LIGHT && y > rows.length / 2 ? BRASS : ink;
      made.c.fillRect(1 + x * 2 - spread, 1 + y * 2 - spread, 2 + spread * 2, 2 + spread * 2);
    }));
  }
  signs.set(rows, (arrow = made.cv));
  return arrow;
}

// --- what has happened to it ----------------------------------------------------

const hits = new Map<string, { taps: number; at: number }>();
const bursts: { at: number; p: Vec2; of: number }[] = [];
let last = -Infinity;

function observe(units: readonly Unit[], now: number, middleOf: (u: Unit) => Vec2): void {
  // (Another fight.)
  if (now < last || now - last > 1) {
    hits.clear();
    bursts.length = 0;
  }
  last = now;
  for (const u of units) {
    const was = hits.get(u.uid);
    const taps = u.struggle?.taps ?? 0;
    if (taps > (was?.taps ?? 0)) hits.set(u.uid, { taps, at: now });
    else if (was && !u.struggle) {
      hits.delete(u.uid);
      // (The rift, tapped shut: where it was.)
      const rift = u.bossMove?.id === "cracked_seal" && u.bossMove.over?.how === "missed" && was.taps > 1 ? u.bossMove.spots![0] : null;
      if (rift || (u.thrown?.leap && u.state !== "dead")) bursts.push({ at: now, p: rift ?? middleOf(u), of: was.taps + 1 });
    }
  }
  while (bursts.length > 0 && now - bursts[0].at > BURST_SEC) bursts.shift();
}

// --- drawn ------------------------------------------------------------------------

/** Two pictures in turn, half a second each. */
const beat = (now: number): number => Math.floor(now * 4) % 2;

/** Over everybody, once a frame. `topOf`: where the bar over its head is. */
export function drawTaps(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number, ratio: number, topOf: (u: Unit) => number): void {
  const middleOf = (u: Unit): Vec2 => {
    const p = shownAt(u, frac, now);
    return { x: p.x, y: p.y + FEET - MIDDLE / ratio };
  };
  observe(units, now, middleOf);
  for (const b of bursts) {
    const p = clamp01((now - b.at) / BURST_SEC);
    inPixels(ctx, b.p, k, (c) => {
      c.globalAlpha *= p < 0.5 ? 1 : 2 - p * 2;
      for (let i = 0; i < b.of; i++) {
        const a = ((i + 0.5) / b.of) * Math.PI * 2;
        const out = 26 * (1 - (1 - p) ** 2);
        c.drawImage(piece(i, b.of, p < 0.3 ? "hot" : "lit"), Math.round(Math.sin(a) * out) - HALF, Math.round(-Math.cos(a) * out) - HALF);
      }
    });
  }
  for (const { unit: u, use, at: spot, need: often } of tappable(units)) {
    const at = spot ?? middleOf(u);
    if (use === "free" || use === "shut") {
      const { taps, need } = u.struggle ?? { taps: 0, need: often ?? TAPS_TO_FREE };
      const fresh = now - (hits.get(u.uid)?.at ?? -1) < HIT_SEC;
      inPixels(ctx, at, k, (c) => {
        for (let i = 0; i < need; i++) c.drawImage(piece(i, need, i >= taps ? "dim" : fresh && i === taps - 1 ? "hot" : "lit"), -HALF, -HALF);
        // (Under it: over it is what it has left of its life.)
        const w = tapWord();
        c.drawImage(w, -(w.width >> 1), HALF + 3 + (fresh ? 3 : beat(now) * 2));
      });
      continue;
    }
    const top = topOf(u);
    inPixels(ctx, { x: at.x, y: top }, k, (c) => {
      const [a, w] = [sign(use === "block" ? SHIELD : ARROW), tapWord()];
      const up = beat(now) * 3;
      c.drawImage(w, -(w.width >> 1), -21);
      c.drawImage(a, -(a.width >> 1), -21 - a.height - up);
    });
  }
}

/** At their feet, under everybody. */
export function drawTapFeet(ctx: Ctx, k: number, units: readonly Unit[], frac: number, now: number): void {
  for (const { unit: u, use } of tappable(units)) {
    if (use !== "leap" && use !== "block") continue;
    const p = shownAt(u, frac, now);
    inPixels(ctx, { x: p.x, y: p.y + FEET }, k, (c) => {
      const [rx, ry] = [25 + beat(now), 11 + beat(now)];
      for (const [ink, w] of [[INK, 4], [LIGHT, 2]] as const) {
        c.fillStyle = ink;
        for (let i = 0; i < 160; i++) {
          const a = (i / 160) * Math.PI * 2;
          c.fillRect(Math.round(Math.cos(a) * rx) - (w >> 1), Math.round(Math.sin(a) * ry) - (w >> 1), w, w);
        }
      }
    });
  }
}
