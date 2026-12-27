// ============================================================================
// Thicket — the ways of a pixel arena that are trees, not gates.
//
// Nothing opens there. Every tree near such a way is a piece of its own, drawn
// standing still and in three shaken poses, so whoever comes through pushes
// BETWEEN them: the trees they touch rock and drop leaves, those further back
// stay behind them and those nearer stay in front.
//
// Presentation only (engine/ArenaStage owns one per room). Everything is in the
// picture's own pixels: x from its left edge, rows from its top.
// ============================================================================
import type { ArenaMeta, ArenaTile, ArenaTree, GateDir } from "@/assets/arenaArt";
import { css, hash, type Ctx, type Rgb } from "@/engine/EntrancePixels";

/** How near one has to pass to touch a tree, and how far the touch carries. */
const TOUCH = 12;
const CARRY = 32;
/** How long a tree goes on shaking after the last touch (seconds). */
const SETTLE = 0.5;
/** Poses in turn: pushed over hard, or only just stirring. */
const HARD = [1, 3, 2, 3];
const SOFT = [1, 0, 2, 0];
const MOST_LEAVES = 170;

interface Tree {
  art: ArenaTree;
  /** The one it moves with: itself, or the strip that leads its brambles. */
  lead: Tree;
  seed: number;
  heat: number;
  at: number;
  burstAt: number;
  tick: number;
  pose: number;
  tones: Rgb[];
}

interface Leaf {
  born: number;
  x: number;
  y: number;
  vx: number;
  /** Thrown up at first; from the top of that it only sinks. */
  up: number;
  floor: number;
  seed: number;
  tone: Rgb;
}

const SINK = 30;
const GRAVITY = 150;
const LIES = 0.7;

export class Thicket {
  private trees: Tree[];
  private leaves: Leaf[] = [];
  private count = 0;

  /** `tones`: the leaf colours of a tree, light to dark. */
  constructor(art: ArenaTree[], private clear: NonNullable<ArenaMeta["clear"]>, tones: (t: ArenaTree) => Rgb[]) {
    this.trees = art.map((a, i) => {
      const t: Omit<Tree, "lead"> = {
        art: a,
        seed: i * 3.7 + 1,
        heat: 0,
        at: -9,
        burstAt: -9,
        tick: -1,
        pose: 0,
        tones: tones(a),
      };
      return Object.assign(t, { lead: t as Tree });
    });
    for (const t of this.trees) if (t.art.as !== undefined) t.lead = this.trees[t.art.as];
  }

  /** Is this way trees? */
  guards(dir: GateDir): boolean {
    return this.trees.some((t) => t.art.at === dir);
  }

  /** Something pushes at the trees round this spot, `force` 0..1. */
  brush(x: number, row: number, now: number, force: number): void {
    for (const t of this.trees) {
      const far = Math.hypot(t.art.x - x, (t.art.row - row) * 1.4);
      const f = force * (1 - Math.max(0, far - TOUCH) / CARRY);
      if (f <= 0) continue;
      const { lead } = t;
      if (f >= this.heat(lead, now)) {
        lead.heat = f;
        lead.at = now;
      }
      if (f > 0.75 && now - lead.burstAt > 0.7) {
        lead.burstAt = now;
        this.shed(lead, now, 13, true);
      }
    }
  }

  private heat(t: Tree, now: number): number {
    return t.heat * Math.max(0, 1 - (now - t.at) / SETTLE);
  }

  /** The room's trees as they are now, over the picture of them standing still. A way where
   *  one of them moves is put together anew: the room without them, then every tree on it.
   *  ⚠ Their black lines lie on what is behind them. Changing only the trees that move left
   *  the old lines standing round them (the user, 2026-12-27). */
  draw(now: number, leaves: boolean, tile: (t: ArenaTile | null) => void): void {
    const stirs = new Set<GateDir>();
    for (const t of this.trees) {
      if (t.lead !== t) continue;
      const h = this.heat(t, now);
      const tick = Math.floor(now * (h > 0.45 ? 13 : 8) + t.seed);
      if (h <= 0.06) t.pose = 0;
      else if (tick !== t.tick) {
        t.pose = (h > 0.45 ? HARD : SOFT)[tick % 4];
        if (leaves && t.pose && hash(t.seed + tick * 1.3) < 0.25 + h * 0.6) this.shed(t, now, h > 0.45 ? 2 : 1, false);
      }
      t.tick = tick;
      if (t.pose) stirs.add(t.art.at);
    }
    for (const d of stirs) tile(this.clear[d] ?? null);
    for (const t of this.trees) if (stirs.has(t.art.at)) tile(t.art.body[t.lead.pose]);
    if (!leaves) this.leaves.length = 0;
  }

  /** The trees of `dir` that stand between two rows: in front of somebody at
   *  the first of them, behind whoever is at the second. */
  front(dir: GateDir, from: number, to: number, tile: (t: ArenaTile | null) => void): void {
    for (const t of this.trees) {
      if (t.art.at === dir && t.art.row > from && t.art.row <= to) tile(t.art.body[t.lead.pose]);
    }
  }

  private shed(t: Tree, now: number, n: number, thrown: boolean): void {
    const still = t.art.body[0];
    if (!still || !t.tones.length) return;
    const [x, y, w, h] = still;
    for (let i = 0; i < n && this.leaves.length < MOST_LEAVES; i++) {
      const s = ++this.count * 1.618;
      const v = 0.25 + 0.6 * hash(s);
      const side = hash(s + 0.3) - 0.5;
      this.leaves.push({
        born: now,
        x: x + w / 2 + side * w * (0.4 + 0.5 * v),
        y: y + h * v,
        vx: side * (thrown ? 74 : 14),
        up: thrown ? 26 + 38 * hash(s + 0.7) : 0,
        floor: Math.max(t.art.row, y + h * v) + hash(s + 0.9) * 13 - 2,
        seed: s,
        tone: t.tones[this.count % t.tones.length],
      });
    }
  }

  /** Leaves in the air and just fallen. `k` buffer pixels to one of the art's. */
  drawLeaves(ctx: Ctx, now: number, x0: number, y0: number, k: number): void {
    if (this.leaves.length === 0) return;
    ctx.save();
    this.leaves = this.leaves.filter((l) => {
      const s = now - l.born;
      if (s < 0) return false;
      // Up and over like anything thrown, then it only drifts down.
      const rise = l.up / GRAVITY;
      const y = s < rise ? l.y - l.up * s + (GRAVITY * s * s) / 2 : l.y - (l.up * rise) / 2 + SINK * (0.7 + 0.6 * hash(l.seed)) * (s - rise);
      const sunk = y >= l.floor;
      const flown = Math.min(s, 0.9);
      const drift = l.vx * flown * (1 - flown * 0.45);
      const sway = Math.sin(s * 5 + l.seed) * 2.2;
      if (sunk) {
        const lay = (y - l.floor) / SINK;
        if (lay > LIES) return false;
        ctx.globalAlpha = lay > LIES * 0.6 ? 0.45 : 0.85;
      } else ctx.globalAlpha = 1;
      const px = Math.round(l.x + drift + (sunk ? 0 : sway));
      const py = Math.round(Math.min(y, l.floor));
      const flat = sunk || Math.floor(s * 7 + l.seed) % 2 === 0;
      ctx.fillStyle = css(l.tone);
      const big = l.seed % 3 < 1;
      ctx.fillRect(Math.round(x0 + px * k), Math.round(y0 + py * k), Math.ceil(k * (flat ? 2 + +big : 1)), Math.ceil(k * (flat ? 1 : 2)));
      if (big && !sunk) ctx.fillRect(Math.round(x0 + (px + 1) * k), Math.round(y0 + (py + 1) * k), Math.ceil(k), Math.ceil(k));
      return true;
    });
    ctx.restore();
  }
}
