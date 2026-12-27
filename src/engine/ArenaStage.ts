// ============================================================================
// ArenaStage — puts one pixel arena (assets/arenaArt) on the battle canvas.
//
// Presentation only. It owns three things:
//   • the FIT: which of the room's four pictures suits the window, and how many
//     screen pixels one of its pixels covers, so the art stays crisp and the
//     field's own 480×720 lies where it should on it;
//   • what MOVES in the room: the fires (and nothing but the fires), and the
//     three ways, which open and close a step at a time for whoever needs them
//     (or, where a way is trees, shake as somebody pushes through: Thicket);
//   • the GEOMETRY of the ways, for everybody who walks through one (the band
//     leaving, monsters coming in): the path, and how dark it is in there.
//
// Everything here is measured in the picture's own pixels ("art") and handed
// out in field units. The far wall's foot stands at field y = 60.
// ============================================================================
import type { Vec2 } from "@/types";
import {
  arenaPicture,
  type ArenaPicture,
  type ArenaSize,
  type ArenaTile,
  type ArenaTree,
  type GateDir,
} from "@/assets/arenaArt";
import type { BossNear } from "@/engine/ClawMarks";
import { lit, type Rgb } from "@/engine/EntrancePixels";
import { Thicket } from "@/engine/Thicket";
import { FIELD_WIDTH, fieldTransform } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;

const WALL_FOOT_Y = 60;
/** A unit's feet, below its position. */
const FEET = 26;
/** sin of the angle the rooms are seen from: rows per step across the floor. */
const SE = Math.sin((40 * Math.PI) / 180);
const STEPS = 7;
const DARK = "#0b090d";
/** Art pixels per field unit each picture was drawn for. */
const DENSITY: Record<ArenaSize, number> = { tall: 0.8125, w1: 0.8125, w2: 1, w3: 1.25 };
/** How far the side walls stand from the room's middle in each, in art pixels, and
 *  how thick their gateposts are. (`cw` in the picture's JSON; needed here before
 *  any picture is loaded. `arenaDoors.test.ts` compares them.) */
export const WALL_AT: Record<ArenaSize, number> = { tall: 181, w1: 181, w2: 226, w3: 286 };
const POST = 17;
/** As much of a post may be past the edge as on a narrow phone: field units. */
const SLIVER = 4;
/** Half the width of the phones' picture. */
const TALL_HALF = 215;
const DIRS: GateDir[] = ["n", "w", "e"];

interface Fit {
  bufW: number;
  bufH: number;
  /** Field units → buffer pixels. */
  scale: number;
  /** Art pixels → buffer pixels, and where the picture's corner is. */
  k: number;
  x: number;
  y: number;
  /** Where the scenery is carried on past the picture's ends. */
  more: Copy[];
}

/** One more stretch of the scenery at the picture's end: every other one is
 *  mirrored, so each carries straight on from the last. An art column `a` is at
 *  buffer x = ox ± a·k; the stretch covers art columns from..to. */
interface Copy {
  ox: number;
  flip: boolean;
  from: number;
  to: number;
}

interface Gate {
  step: number;
  target: number;
  ms: number;
  at: number;
  until: number;
}

/** How somebody inside a way is drawn. */
export interface Passing {
  dir: GateDir;
  /** 0 = in the light, 1 = lost in the dark. */
  dark: number;
  alpha: number;
}

/** The picture for a battle canvas of that many pixels, and how many of them one
 *  art pixel covers. */
export function pickSize(bufW: number, bufH: number): { size: ArenaSize; k: number } {
  const { scale } = fieldTransform(bufW, bufH);
  // Narrower than the field: the picture is as wide as the field needs, so the
  // side ways stay on the screen whatever the phone.
  if (bufW * 3 < bufH * 2) return { size: "tall", k: scale / DENSITY.tall };
  const wide = pickWide(scale);
  if ((WALL_AT[wide.size] + POST) * wide.k <= bufW / 2 + SLIVER * scale) return wide;
  // A little wider than the field (a big phone): enlarged by whole pixels, a wide
  // window's room can put its side walls and their ways past the screen's edge.
  const k = scale / DENSITY.tall;
  if (TALL_HALF * k >= bufW / 2) return { size: "tall", k };
  return { size: wide.size, k: scale / DENSITY[wide.size] };
}

/** The same for a window with room to spare beside the field. */
function pickWide(scale: number): { size: ArenaSize; k: number } {
  const k = Math.max(1, Math.round(scale));
  const r = scale / k;
  // A short window (a small laptop, a phone on its side): the field is smaller
  // than the art's own size, so the room shrinks with it and its ways stay put.
  if (r < 0.75) return { size: "w1", k: scale / DENSITY.w1 };
  for (const size of ["w1", "w2", "w3"] as const) {
    if (r * 0.955 <= DENSITY[size]) return { size, k };
  }
  return { size: "w3", k: scale / DENSITY.w3 };
}

/** How many rows at the top of a picture were left black, and whether the first
 *  real one is plain (a night sky) rather than wall. */
function topOf(img: HTMLImageElement, w: number, most: number): { rows: number; plain: boolean } {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = most;
  const c = cv.getContext("2d", { willReadFrequently: true })!;
  c.drawImage(img, 0, 0, w, most, 0, 0, w, most);
  const px = c.getImageData(0, 0, w, most).data;
  let rows = 0;
  while (rows < most - 1 && px[(rows * w + 4) * 4] + px[(rows * w + 4) * 4 + 1] + px[(rows * w + 4) * 4 + 2] === 0) rows++;
  const seen = new Map<number, number>();
  for (let x = 0; x < w; x++) {
    const i = (rows * w + x) * 4;
    const rgb = (px[i] << 16) | (px[i + 1] << 8) | px[i + 2];
    seen.set(rgb, (seen.get(rgb) ?? 0) + 1);
  }
  const [rgb, n] = [...seen].sort((a, b) => b[1] - a[1])[0];
  const bright = (rgb >> 16) + ((rgb >> 8) & 255) + (rgb & 255);
  return { rows, plain: bright < 42 || n > w * 0.75 };
}

export class ArenaStage {
  private pic: ArenaPicture | null = null;
  private picSize: ArenaSize | null = null;
  private fit: Fit | null = null;
  private base: HTMLCanvasElement | null = null;
  /** What is above the window's top edge (`drawLoft`), once somebody asked. */
  private loft: HTMLCanvasElement | null = null;
  /** The loose pieces, enlarged, when an art pixel is not a whole number of
   *  screen pixels (straight from the PNG they would come out uneven). */
  private big: { cv: HTMLCanvasElement; n: number } | null = null;
  private gates: Record<GateDir, Gate> = {
    n: { step: 0, target: 0, ms: 100, at: 0, until: 0 },
    w: { step: 0, target: 0, ms: 100, at: 0, until: 0 },
    e: { step: 0, target: 0, ms: 100, at: 0, until: 0 },
  };
  private thicket: Thicket | null = null;
  /** There is no picture: it would not load, and is being asked for again. */
  failed = false;
  /** When the room was first shown, and when it began to go dark (seconds). */
  private shownAt: number | null = null;
  private darkAt: number | null = null;

  /** How near the boss of this run is: what it has done to the floor (ClawMarks). */
  boss: BossNear = 0;

  constructor(readonly room: string) {}

  /** Start loading this room for a window this size, without drawing it. */
  static preload(room: string, bufW: number, bufH: number): void {
    if (bufW > 0 && bufH > 0) arenaPicture(room, pickSize(bufW, bufH).size);
  }

  /** Is there a room to be seen? (`prepare` fetches it.) */
  get ready(): boolean {
    return !!this.pic;
  }

  /** True once there is a picture to draw; fits it to the buffer. Every frame. */
  prepare(bufW: number, bufH: number): boolean {
    const { size, k } = pickSize(bufW, bufH);
    if (this.picSize !== size) {
      const got = arenaPicture(this.room, size);
      if (got === "failed") {
        this.failed = !this.pic;
      } else if (got !== "loading") {
        this.failed = false;
        this.pic = got;
        this.picSize = size;
        this.fit = null;
        this.thicket = got.meta.trees ? new Thicket(got.meta.trees, got.meta.clear ?? {}, (t) => leafTones(got.img, t)) : null;
      }
    }
    if (!this.pic) return false;
    if (!this.fit || this.fit.bufW !== bufW || this.fit.bufH !== bufH) {
      // Turned or resized: until the picture for the new shape is in, the one
      // there is gets stretched to fit.
      const own = this.picSize === size;
      this.compose(bufW, bufH, own ? k : fieldTransform(bufW, bufH).scale / DENSITY[this.picSize!]);
    }
    return true;
  }

  private compose(bufW: number, bufH: number, k: number): void {
    const { meta, img } = this.pic!;
    const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
    const x = Math.round(offsetX + (FIELD_WIDTH / 2) * scale - (meta.w / 2) * k);
    const y = Math.round(offsetY + WALL_FOOT_Y * scale - meta.foot * k);
    const more = this.carryOn(bufW, scale, k, x);
    this.fit = { bufW, bufH, scale, k, x, y, more };
    this.loft = null;

    const base = document.createElement("canvas");
    base.width = bufW;
    base.height = bufH;
    const c = base.getContext("2d")!;
    c.fillStyle = DARK;
    c.fillRect(0, 0, bufW, bufH);
    this.big = null;
    if (Number.isInteger(k)) {
      c.imageSmoothingEnabled = false;
      this.paint(c, img, meta.w, meta.h);
    } else {
      // Enlarge by whole pixels, then shrink smoothly to the size: every art
      // pixel ends up the same width, with a soft edge instead of an uneven one.
      const n = Math.ceil(k);
      const room = enlarge(img, 0, meta.h, n);
      c.imageSmoothingEnabled = true;
      c.imageSmoothingQuality = "high";
      this.paint(c, room, meta.w * n, meta.h * n);
      if (img.height > meta.h) {
        this.big = { cv: enlarge(img, meta.h, img.height - meta.h, n), n };
      }
    }
    this.carryUpAndDown(c);
    this.base = base;
  }

  /** A window wider than the picture: the scenery beyond the room's walls, as
   *  often as it takes to reach the window's edges. Farthest first. */
  private carryOn(bufW: number, scale: number, k: number, x: number): Copy[] {
    const { w } = this.pic!.meta;
    const m = Math.floor(w / 2 - (290 * scale) / k);
    const out: Copy[] = [];
    if (m < 40) return out;
    for (let i = 0; x - i * m * k > 0 || x + (w + i * m) * k < bufW; i++) {
      const flip = i % 2 === 0;
      out.unshift(
        { ox: x - (flip ? i : i + 1) * m * k, flip, from: 0, to: m },
        { ox: x + (flip ? 2 * w + i * m : (i + 1) * m) * k, flip, from: w - m, to: w }
      );
    }
    return out;
  }

  /** The picture (sw × sh of `src`), over its carried-on ends. */
  private paint(c: Ctx, src: CanvasImageSource, sw: number, sh: number): void {
    const { meta } = this.pic!;
    const { k, x, y, more, bufH } = this.fit!;
    for (const { ox, flip, from, to } of more) {
      c.save();
      c.translate(ox, 0);
      if (flip) c.scale(-1, 1);
      // A pixel over at both ends, so no gap shows where two stretches meet.
      c.beginPath();
      const over = Math.min(0, y);
      c.rect(from * k - 1, over, (to - from) * k + 2, bufH - over);
      c.clip();
      c.drawImage(src, 0, 0, sw, sh, 0, y, meta.w * k, meta.h * k);
      c.restore();
    }
    c.drawImage(src, 0, 0, sw, sh, x, y, meta.w * k, meta.h * k);
  }

  /** A window taller than the picture (a treasure room on a tall phone): the
   *  wall or the sky goes on upward and is lost in the dark, the floor goes on
   *  below. */
  private carryUpAndDown(c: CanvasRenderingContext2D): void {
    const { meta, img } = this.pic!;
    const { k, y, bufW, bufH } = this.fit!;
    const base = c.canvas;
    const fade = (from: number, to: number, dark: number) => {
      const g = c.createLinearGradient(0, from, 0, to);
      g.addColorStop(0, "rgba(11,9,13,0)");
      g.addColorStop(1, `rgba(11,9,13,${dark})`);
      c.fillStyle = g;
      c.fillRect(0, Math.min(from, to), bufW, Math.abs(to - from));
    };
    if (y + 40 * k > 0) {
      const { rows, plain } = topOf(img, meta.w, 60);
      const top = Math.ceil(y + rows * k);
      if (top > 0) {
        c.save();
        c.imageSmoothingEnabled = false;
        if (plain) {
          c.drawImage(base, 0, top + 1, bufW, 1, 0, 0, bufW, top);
        } else {
          c.translate(0, top);
          c.scale(1, -1);
          c.drawImage(base, 0, top, bufW, top, 0, 0, bufW, top);
        }
        c.restore();
        fade(top + 12 * k, Math.max(0, top - 70 * k), 1);
        if (top > 70 * k) {
          c.fillStyle = DARK;
          c.fillRect(0, 0, bufW, Math.ceil(top - 70 * k));
        }
      }
    }
    const end = Math.floor(y + meta.h * k);
    const gap = bufH - end;
    if (gap > 0) {
      c.save();
      c.translate(0, end);
      c.scale(1, -1);
      c.drawImage(base, 0, end - gap, bufW, gap, 0, -gap, bufW, gap);
      c.restore();
      fade(end - 12 * k, bufH, 0.85);
    }
  }

  /** For a view tilted up: `up` rows of the screen above the window's top edge.
   *  The wall runs on upward and is lost in the dark, so the room's first row has
   *  to be plain wall (upright planks, say). */
  drawLoft(ctx: Ctx, up: number): void {
    const { meta, img } = this.pic!;
    const { k, y, bufW } = this.fit!;
    if (!this.loft || this.loft.height < up) {
      const h = Math.ceil(Math.max(up, 96 * k));
      const cv = document.createElement("canvas");
      cv.width = bufW;
      cv.height = h;
      const c = cv.getContext("2d")!;
      c.fillStyle = DARK;
      c.fillRect(0, 0, bufW, h);
      const whole = Number.isInteger(k);
      const n = whole ? 1 : Math.ceil(k);
      c.imageSmoothingEnabled = !whole;
      c.save();
      c.translate(0, h);
      this.paint(c, whole ? img : enlarge(img, 0, meta.h, n), meta.w * n, meta.h * n);
      c.restore();
      const top = Math.ceil(h + y);
      if (top > 0) c.drawImage(cv, 0, top + 1, bufW, 1, 0, 0, bufW, top + 1);
      const g = c.createLinearGradient(0, h, 0, 0);
      g.addColorStop(0, "rgba(11,9,13,0)");
      g.addColorStop(1, "rgba(11,9,13,0.92)");
      c.fillStyle = g;
      c.fillRect(0, 0, bufW, h);
      this.loft = cv;
    }
    ctx.drawImage(this.loft, 0, -this.loft.height);
  }

  private tile(ctx: Ctx, t: ArenaTile | null, x = this.fit!.x): void {
    if (!t) return;
    const { k, y } = this.fit!;
    const [tx, ty, w, h, sx, sy] = t;
    const { meta, img } = this.pic!;
    if (this.big) {
      const n = this.big.n;
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(this.big.cv, sx * n, (sy - meta.h) * n, w * n, h * n, x + tx * k, y + ty * k, w * k, h * k);
    } else {
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(img, sx, sy, w, h, x + tx * k, y + ty * k, w * k, h * k);
    }
  }

  /** The room, its open ways and its fires. Buffer space (no transform but the
   *  screen shake's). `still` holds the fires on one phase. */
  drawRoom(ctx: Ctx, now: number, still: boolean): void {
    ctx.drawImage(this.base!, 0, 0);
    const { flames, gates } = this.pic!.meta;
    ctx.save();
    this.stepGates(now);
    if (gates) {
      for (const d of DIRS) {
        const s = this.gates[d].step;
        if (s > 0) this.tile(ctx, gates[d]?.[s - 1] ?? null);
      }
    }
    this.thicket?.draw(now, !still, (t) => this.tile(ctx, t));
    if (!still) {
      for (let i = 0; i < flames.length; i++) {
        // Each at its own pace, so a row of torches never beats together.
        const p = Math.floor(now * (6.4 + (i % 3) * 0.7) + i * 1.7) % 4;
        const t = p > 0 ? flames[i][p - 1] : null;
        if (!t) continue;
        this.tile(ctx, t);
        for (const { ox, flip, from, to } of this.fit!.more) {
          if (t[0] < from || t[0] + t[2] > to) continue;
          ctx.save();
          ctx.translate(ox, 0);
          if (flip) ctx.scale(-1, 1);
          this.tile(ctx, t, 0);
          ctx.restore();
        }
      }
    }
    ctx.restore();
  }

  /** What stands in front of whoever is in the far way: its arch. Buffer space;
   *  draw it after them. (The side ways: `doors`.) */
  drawCover(ctx: Ctx, dir: GateDir): void {
    const s = this.gates[dir].step;
    const { covers } = this.pic!.meta;
    if (!covers || s === 0 || (dir === "n" && this.ruined)) return;
    ctx.save();
    this.tile(ctx, covers[dir]?.[s - 1] ?? null);
    ctx.restore();
  }

  /** The side ways' leaves swing into the room and stand there. They go among the
   *  bodies by `y`, as if they were somebody: nobody walks over a door. Buffer
   *  space. */
  doors(): { y: number; draw: (ctx: Ctx) => void }[] {
    const { covers, backs, leaf } = this.pic!.meta;
    const out: { y: number; draw: (ctx: Ctx) => void }[] = [];
    if (!leaf) return out;
    for (const d of ["w", "e"] as const) {
      const s = this.gates[d].step;
      if (s === 0) continue;
      [backs, covers].forEach((set, i) => {
        const t = set?.[d]?.[s - 1];
        if (t) out.push({ y: this.toField(0, leaf[i]).y - FEET, draw: (ctx) => this.tile(ctx, t) });
      });
    }
    return out;
  }

  // -- the ways that are trees --------------------------------------------------

  /** Is this way trees to push through, rather than something that opens? */
  grown(dir: GateDir): boolean {
    return !!this.thicket?.guards(dir);
  }

  /** The trees that stand in front of somebody at `y` in this way, but behind
   *  whoever is next, at `next`. Buffer space, drawn between the two. */
  drawTrees(ctx: Ctx, dir: GateDir, y: number, next: number): void {
    const row = (v: number) => (Number.isFinite(v) ? this.fromField(0, v + FEET).row : v);
    ctx.save();
    this.thicket?.front(dir, row(y), row(next), (t) => this.tile(ctx, t));
    ctx.restore();
  }

  /** Somebody with their feet at `p` is among the trees there: they shake. */
  brush(p: Vec2, now: number, force: number): void {
    if (!this.thicket) return;
    const { dx, row } = this.fromField(p.x, p.y);
    this.thicket.brush(this.pic!.meta.w / 2 + dx, row, now, force);
  }

  /** The middle of a way's trees, on the field: where they stir first. */
  hedge(dir: GateDir): Vec2 {
    const { meta } = this.pic!;
    if (dir === "n") return this.toField(meta.nx, meta.foot - 12);
    return this.toField((dir === "w" ? -1 : 1) * (meta.cw + 10), meta.mid + 5);
  }

  /** Leaves in the air: buffer space, over everybody. */
  drawLeaves(ctx: Ctx, now: number): void {
    const { x, y, k } = this.fit!;
    this.thicket?.drawLeaves(ctx, now, x, y, k);
  }

  /** The band has left: let the room go dark. */
  goDark(now: number): void {
    this.darkAt ??= now;
  }

  drawFade(ctx: Ctx, now: number): void {
    this.shownAt ??= now;
    const a = Math.max(1 - (now - this.shownAt) / 0.3, this.darkAt === null ? 0 : (now - this.darkAt) / 0.28);
    if (a <= 0) return;
    ctx.save();
    ctx.globalAlpha = Math.min(1, a);
    ctx.fillStyle = DARK;
    ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    ctx.restore();
  }

  // -- the ways -------------------------------------------------------------

  hasWays(): boolean {
    return !!this.pic?.meta.gates;
  }

  /** Ask for a way to be open to `step` now and for `holdMs` more; call it as
   *  long as it is needed. It moves one step every `ms`, and shuts by itself. */
  open(dir: GateDir, now: number, step = STEPS, ms = 100, holdMs = 1200): void {
    if (this.grown(dir)) return;
    const g = this.gates[dir];
    if (now > g.until) g.target = 0;
    g.target = Math.max(g.target, step);
    g.ms = ms;
    g.until = now + holdMs / 1000;
  }

  /** How far a way is open, 0..1. */
  opened(dir: GateDir): number {
    return this.gates[dir].step / STEPS;
  }

  private stepGates(now: number): void {
    for (const d of DIRS) {
      const g = this.gates[d];
      const want = now <= g.until ? g.target : 0;
      if (g.step === want) {
        g.at = now;
        continue;
      }
      const ms = want > g.step ? g.ms : 90;
      const n = Math.floor(((now - g.at) * 1000) / ms);
      if (n <= 0) continue;
      g.step += Math.sign(want - g.step) * Math.min(n, Math.abs(want - g.step));
      g.at = now;
    }
  }

  // -- geometry -------------------------------------------------------------

  /** Screen pixels to one of the picture's, and to one step on the field. */
  get pixel(): number {
    return this.fit?.k ?? 1;
  }
  get scale(): number {
    return this.fit?.scale ?? 1;
  }

  /** How many of the screen's rows there are above a point of the field. */
  rowsAbove(y: number): number {
    const { bufW, bufH, scale } = this.fit!;
    return fieldTransform(bufW, bufH).offsetY + y * scale;
  }

  /** The foot of the far way, on the field. */
  farFoot(): Vec2 {
    const { meta } = this.pic!;
    return this.toField(meta.nx, meta.foot);
  }

  /** A point given from the room's middle and top, in art pixels → the field. */
  toField(dx: number, row: number): Vec2 {
    const { scale, k } = this.fit!;
    const { foot } = this.pic!.meta;
    return { x: FIELD_WIDTH / 2 + (dx * k) / scale, y: WALL_FOOT_Y + ((row - foot) * k) / scale };
  }

  private fromField(x: number, y: number): { dx: number; row: number } {
    const { scale, k } = this.fit!;
    const { foot } = this.pic!.meta;
    return { dx: ((x - FIELD_WIDTH / 2) * scale) / k, row: foot + ((y - WALL_FOOT_Y) * scale) / k };
  }

  /** Is there room to be seen beyond the side ways? (Not on a phone.) */
  private roomBeyond(): boolean {
    const { bufW, k } = this.fit!;
    return bufW / k > this.pic!.meta.cw * 2 + 80;
  }

  /**
   * The way through `dir`, as unit positions: its `mouth` in the room and the
   * point `beyond` where one is out of sight. `lane` −1..1 keeps two abreast
   * apart. Walked outward by the band, inward by monsters (`near`: only as far
   * back as the dark hides somebody who is about to come out).
   */
  way(dir: GateDir, lane: number, near = false): { mouth: Vec2; beyond: Vec2 } {
    const { meta } = this.pic!;
    const pos = (dx: number, row: number): Vec2 => {
      const p = this.toField(dx, row);
      return { x: p.x, y: p.y - FEET };
    };
    if (dir === "n") {
      const x = meta.nx + lane * 7;
      const line = meta.foot - meta.y0 * SE;
      return {
        mouth: pos(x, line + 26 * SE),
        beyond: pos(x, line - (near ? 58 : 98) * meta.rise),
      };
    }
    const sd = dir === "w" ? -1 : 1;
    const row = meta.mid + 5 + lane * 7;
    const { bufW, k } = this.fit!;
    const out = this.roomBeyond() ? meta.cw + (near ? 62 : 130) : bufW / k / 2 + 30;
    return { mouth: pos(sd * (meta.cw - 44), row), beyond: pos(sd * out, row) };
  }

  /** Where the room ends at one side, level with `y` on the field: just inside
   *  whatever grows or stands there, and always on the screen. */
  edge(side: -1 | 1, y: number): Vec2 {
    const { bufW, k } = this.fit!;
    const dx = side * Math.min(this.pic!.meta.cw + 16, bufW / k / 2 - 6);
    return { x: this.toField(dx, 0).x, y };
  }

  /** The floor between the walls, on the field: from the far wall's foot down. */
  floor(): { x0: number; y0: number; x1: number } {
    const { bufW, k } = this.fit!;
    const { cw, foot } = this.pic!.meta;
    const half = Math.min(cw, bufW / k / 2);
    const near = this.toField(-half, foot);
    return { x0: near.x, y0: near.y, x1: this.toField(half, foot).x };
  }

  /** How to draw somebody at `pos` who is using `dir`; null while they are in
   *  the room like anybody else. */
  passing(dir: GateDir, pos: Vec2): Passing | null {
    const { meta } = this.pic!;
    const { dx, row } = this.fromField(pos.x, pos.y + FEET);
    if (dir === "n") {
      const deep = (meta.foot - meta.y0 * SE - row) / meta.rise;
      if (deep <= 0) return null;
      const d = deep / 96;
      // Between trunks that stay where they are: into their shade first.
      if (this.grown("n")) return { dir, dark: Math.min(0.8, d * 1.7), alpha: 1 - clamp01((d - 0.42) / 0.22) };
      if (meta.sky === "trees") return { dir, dark: clamp01(d * 0.95), alpha: 1 - clamp01((d - 0.26) / 0.34) };
      if (meta.sky === "open") return { dir, dark: clamp01(d * 0.4), alpha: 1 - clamp01((d - 0.3) / 0.55) };
      return { dir, dark: clamp01(d * 1.15), alpha: 1 };
    }
    const past = Math.abs(dx) - meta.cw;
    if (past < -40) return null;
    if (!this.roomBeyond() || past < 14) return { dir, dark: 0, alpha: 1 };
    return { dir, dark: Math.min(0.54, (past - 14) / 40), alpha: 1 - clamp01((past - 84) / 45) };
  }

  /** Where the three path signs stand, as corners and size in buffer pixels. */
  signSpots(): Record<GateDir, { x: number; y: number }> {
    const { meta } = this.pic!;
    const { x, y, k } = this.fit!;
    const at = (ax: number, ay: number) => ({ x: x + (meta.w / 2 + ax) * k, y: y + ay * k });
    return {
      n: at(meta.nx - 28, meta.foot + 14),
      w: at(-meta.cw + 8, meta.mid - 28),
      e: at(meta.cw - 72, meta.mid - 28),
    };
  }

  /** The floor's colour round a field point, for dust and broken ground. */
  toneAt(p: Vec2): [number, number, number] {
    const { meta, img } = this.pic!;
    const { dx, row } = this.fromField(p.x, p.y);
    const cv = document.createElement("canvas");
    cv.width = 44;
    cv.height = 22;
    const c = cv.getContext("2d", { willReadFrequently: true });
    if (!c) return [90, 84, 80];
    const sx = Math.max(0, Math.min(meta.w - 44, Math.round(meta.w / 2 + dx - 22)));
    const sy = Math.max(0, Math.min(meta.h - 22, Math.round(row - 11)));
    c.drawImage(img, sx, sy, 44, 22, 0, 0, 44, 22);
    const d = c.getImageData(0, 0, 44, 22).data;
    const out: number[] = [];
    for (let ch = 0; ch < 3; ch++) {
      const v: number[] = [];
      for (let i = ch; i < d.length; i += 8) v.push(d[i]);
      v.sort((a, b) => a - b);
      out.push(v[Math.floor(v.length * 0.6)]);
    }
    return out as [number, number, number];
  }

  /** The far gate itself, shut, cut out of the wall: art pixels, with its corner
   *  from the far way's foot. Null where nothing stands in that way. */
  farDoor(): { cv: HTMLCanvasElement; x: number; y: number } | null {
    const { meta, img } = this.pic!;
    const t = meta.gates?.n?.[STEPS - 1];
    if (!t || meta.sky || this.grown("n")) return null;
    const [tx, ty, w, , sx, sy] = t;
    const rows = meta.foot - ty;
    const read = (x: number, y: number) => {
      const cv = document.createElement("canvas");
      cv.width = w;
      cv.height = rows;
      const c = cv.getContext("2d", { willReadFrequently: true })!;
      c.drawImage(img, x, y, w, rows, 0, 0, w, rows);
      return c.getImageData(0, 0, w, rows);
    };
    const shut = read(tx, ty);
    const open = read(sx, sy).data;
    const box = [w, rows, 0, 0];
    const from = new Int16Array(rows).fill(w);
    const to = new Int16Array(rows).fill(-1);
    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        if (Math.abs(x + tx - meta.w / 2 - meta.nx) > 34 || !open[i + 3]) continue;
        // Dark behind, something else in front: that was the gate.
        if (open[i] + open[i + 1] + open[i + 2] > 120) continue;
        if ([0, 1, 2].reduce((n, j) => n + Math.abs(open[i + j] - shut.data[i + j]), 0) < 40) continue;
        from[y] = Math.min(from[y], x);
        to[y] = Math.max(to[y], x);
      }
      if (to[y] - from[y] < 8) continue;
      box[0] = Math.min(box[0], from[y]);
      box[1] = Math.min(box[1], y);
      box[2] = Math.max(box[2], to[y]);
      box[3] = Math.max(box[3], y);
    }
    if (box[2] - box[0] < 20 || box[3] - box[1] < 20) return null;
    const cv = document.createElement("canvas");
    cv.width = box[2] - box[0] + 1;
    cv.height = rows - box[1];
    const c = cv.getContext("2d", { willReadFrequently: true })!;
    for (let y = box[1]; y < rows; y++) {
      // Its foot stands in the light: as wide as the rows above it.
      const r = y > box[3] || to[y] - from[y] < 8 ? box[3] : y;
      c.drawImage(img, tx + from[r], ty + y, to[r] - from[r] + 1, 1, from[r] - box[0], y - box[1], to[r] - from[r] + 1, 1);
    }
    return { cv, x: tx + box[0] - meta.w / 2 - meta.nx, y: ty + box[1] - meta.foot };
  }

  /** The far way has no arch any more: nothing stands in front of it. */
  ruined = false;

  /** The art-pixel piece in front of the far way when it is wide open: cut out
   *  of whatever stands BEHIND the wall's face (the Bloater, half out). */
  farCover(ctx: Ctx, dx: number, dy: number): void {
    const { meta, img } = this.pic!;
    const t = meta.covers?.n?.[STEPS - 1];
    if (!t) return;
    ctx.drawImage(img, t[4], t[5], t[2], t[3], t[0] - meta.w / 2 - meta.nx + dx, t[1] - meta.foot + dy, t[2], t[3]);
  }
}

function enlarge(img: HTMLImageElement, sy: number, h: number, n: number): HTMLCanvasElement {
  const cv = document.createElement("canvas");
  cv.width = img.width * n;
  cv.height = h * n;
  const c = cv.getContext("2d")!;
  c.imageSmoothingEnabled = false;
  c.drawImage(img, 0, sy, img.width, h, 0, 0, cv.width, cv.height);
  return cv;
}

/** The colours of a tree's leaves, light to dark. */
function leafTones(img: HTMLImageElement, tree: ArenaTree): Rgb[] {
  if (!tree.body[0]) return []; // (a strip of brambles that is hidden while they stand still)
  const [, , w, h, sx, sy] = tree.body[0];
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  const c = cv.getContext("2d", { willReadFrequently: true })!;
  c.drawImage(img, sx, sy, w, h, 0, 0, w, h);
  const d = c.getImageData(0, 0, w, h).data;
  const seen: Rgb[] = [];
  // (The black line round it is no leaf.)
  for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 127 && d[i] + d[i + 1] + d[i + 2] > 36) seen.push([d[i], d[i + 1], d[i + 2]]);
  seen.sort((a, b) => b[0] + b[1] + b[2] - a[0] - a[1] - a[2]);
  // A shade lighter than on the tree, or nobody sees them fall in front of it.
  return [0.01, 0.06, 0.25].map((q) => lit(seen[Math.floor(seen.length * q)] ?? [70, 100, 70], 1.35));
}

function clamp01(v: number): number {
  return Math.max(0, Math.min(1, v));
}
