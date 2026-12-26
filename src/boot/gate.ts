// ============================================================================
// The loading screen: the Black Keep's gate at night under the game's name, and
// the hub beyond it. The portcullis IS the progress bar: it hangs as high as the
// share of the files that are here, and its two weights come down as it goes up.
//
// tools/blender-sprites/loading draws it (scenes.py, then pack.cjs), at one art
// pixel to a pixel. It loads before everything else, so it stays small: two
// pictures, 58 KB.
// ============================================================================

import { drawWide } from "@/components/pixel/pictures";
import { text, type Ctx } from "@/components/pixel/kit";

/** The picture: columns, rows, and the row that is its scene's row 0. */
const W = 640;
const H = 480;
const SKY = 50;
const MID = W / 2;
/** A phone's share of its columns. */
const PHONE = 195;
/** Rows from over the name to under the words: every window shows these. */
const LEAST = 330;

type Piece = readonly [x: number, y: number, w: number, h: number];
/** On parts.png. */
const BARS: Piece = [0, 0, 140, 270];
const OPENING: Piece = [140, 0, 140, 270];
const WEIGHT: Piece = [280, 0, 40, 250];
/** A brazier, whole: four of them, one under the other. */
export const FIRE: Piece = [320, 0, 40, 55];
const NAME: Piece = [0, 270, 200, 36];

/** The flames in the hub: where they are (columns from the gate's middle), and
 *  three more pictures of each at `at`, one under the other (pack.cjs says). */
const HUB_FIRE = [200, 270] as const;
const HUB_STEP = 10;
const HUB_FLAMES = [[-27, 192, 6, 10, 0], [19, 192, 6, 10, 6], [-28, 248, 10, 5, 12], [30, 244, 13, 6, 22]] as const;
/** The row a brazier's feet stand on. */
const FEET = 358;
/** Rows the bars and the weights travel. */
const LIFT = 198;
const DROP = 146;
/** Where the chains leave their wheels: a weight shows only below. */
const WHEEL = 118;
const FLAMES = [0, 1, 2, 3, 1, 0, 3, 2];
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const clamp = (v: number) => Math.max(0, Math.min(1, v));

const picture = (name: string) =>
  new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`no ${name}`));
    img.src = `${import.meta.env.BASE_URL}boot/${name}.png`;
  });

function sheet(w: number, h: number): Ctx {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  return c.getContext("2d")!;
}

export interface Gate {
  /** Resolves once it is on the page (or its pictures are not coming). */
  up: Promise<void>;
  /** How much is here, 0..1. */
  progress: (share: number) => void;
  /** Resolves once the bars have caught up and stand open. */
  lift: () => Promise<void>;
  /** Melts away from the opening outwards, and is gone. */
  leave: () => Promise<void>;
  /** The game itself could not be fetched. */
  stuck: () => void;
}

/** How fast the bars follow what is here (a share of the way per second, and at
 *  least so much), and how long it takes to melt. */
const SLOW = { follow: 6, least: 0.05, melt: 0.7 };
/** For somebody who was here before: it is all but loaded. */
const QUICK = { follow: 8, least: 0.4, melt: 0.5 };
/** Its pictures get this long before it goes on without them. */
const UP_MS = 400;

export function openGate(quick = false): Gate {
  const pace = quick ? QUICK : SLOW;
  const el = document.createElement("canvas");
  el.setAttribute("role", "progressbar");
  el.setAttribute("aria-label", "Loading Fantasy Arena");
  el.style.cssText = "position:fixed;inset:0;margin:auto;z-index:2147483647;image-rendering:pixelated;touch-action:none";
  document.body.append(el);
  const g = el.getContext("2d")!;
  const room = sheet(W, H);
  const bars = sheet(BARS[2], BARS[3]);

  let art: { still: HTMLImageElement; parts: HTMLImageElement } | null = null;
  // Without its picture it is a dark page with the words on it: still true.
  Promise.all([picture("gate"), picture("parts")]).then(
    ([still, parts]) => (art = { still, parts }),
    (e) => console.error("Loading:", e)
  );

  let [cols, rows] = [0, 0];
  const fit = () => {
    const [w, h] = [innerWidth, innerHeight];
    // A phone sees the middle, as wide as it is; anything bigger whole pixels.
    const wish = w < 700 ? w / PHONE : Math.max(1, Math.ceil(h / H));
    const k = Math.max(Math.min(wish, h / LEAST), h / H);
    cols = el.width = Math.ceil(w / k);
    rows = el.height = Math.min(H, Math.ceil(h / k));
    el.style.width = `${cols * k}px`;
    el.style.height = `${rows * k}px`;
    // Centred even where it is a pixel wider than the window.
    el.style.left = `${Math.floor((w - cols * k) / 2)}px`;
    el.style.right = "auto";
  };
  fit();
  addEventListener("resize", fit);

  let goal = 0;
  let shown = 0;
  /** 0..1 as it melts away. */
  let gone = 0;
  let note = "";
  let [lifted, left, isUp] = [() => {}, () => {}, () => {}];
  const up = new Promise<void>((resolve) => (isUp = resolve));
  setTimeout(() => isUp(), UP_MS);
  let leaving = false;
  let last = performance.now();
  const began = last;

  const paint = (t: number) => {
    /** The room's own row at the top of the window: the foot of the gate (row
     *  300) and the words under it are always on it. */
    const top = Math.max(-SKY, Math.min(H - SKY - rows, Math.round(322 - rows * 0.95)));
    const pct = Math.floor(shown * 100 + 1e-6);
    if (art) {
      const { still, parts } = art;
      const c = room;
      const put = ([x, y, w, h]: Piece, X: number, Y: number) => c.drawImage(parts, x, y, w, h, X, Y + SKY, w, h);
      const flame = (lag: number) => FLAMES[Math.floor((t + lag) * 7) % FLAMES.length];
      c.drawImage(still, 0, 0);
      const n = flame(0.4);
      if (n) for (const [x, y, w, h, at] of HUB_FLAMES) put([HUB_FIRE[0] + at, HUB_FIRE[1] + (n - 1) * HUB_STEP, w, h], MID + x, y);
      // The bars show only through the opening.
      const b = bars;
      b.globalCompositeOperation = "source-over";
      b.clearRect(0, 0, BARS[2], BARS[3]);
      b.drawImage(parts, ...BARS, 0, -Math.round(shown * LIFT), BARS[2], BARS[3]);
      b.globalCompositeOperation = "destination-in";
      b.drawImage(parts, ...OPENING, 0, 0, BARS[2], BARS[3]);
      c.drawImage(b.canvas, MID - 70, 60 + SKY);
      c.save();
      c.beginPath();
      c.rect(0, WHEEL + SKY, W, H);
      c.clip();
      for (const s of [-1, 1]) put(WEIGHT, MID + s * 82 - 20, 80 - Math.round((1 - shown) * DROP));
      c.restore();
      for (const s of [-1, 1]) put([FIRE[0], FIRE[3] * flame(1 + s * 0.3), FIRE[2], FIRE[3]], MID + s * 84 - 20, FEET - FIRE[3]);
      put(NAME, MID - NAME[2] / 2, 13);
      drawWide(g, c.canvas as HTMLCanvasElement, 0, H, (cols >> 1) - MID, -top - SKY, cols);
    } else {
      g.fillStyle = "#07070b";
      g.fillRect(0, 0, cols, rows);
    }
    // Not the words by themselves, for the blink before the picture is here.
    if (art || note || t * 1000 > UP_MS) text(g, note || `Loading ${pct}%`, cols >> 1, Math.min(rows - 14, 322 - top), "D", { align: "center", outline: "K" });
    el.setAttribute("aria-valuenow", String(pct));
    if (gone > 0) {
      const [mx, my] = [cols / 2, 230 - top];
      const far = Math.hypot(mx, Math.max(my, rows - my));
      for (let y = 0; y < rows; y += 2) {
        for (let x = 0; x < cols; x += 2) {
          const wait = (Math.hypot(x - mx, y - my) / far) * 0.7 + ((BAYER[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] + 0.5) / 16) * 0.3;
          if (wait < gone) g.clearRect(x, y, 2, 2);
        }
      }
    }
  };

  const frame = (now: number) => {
    if (gone >= 1) {
      removeEventListener("resize", fit);
      el.remove();
      left();
      return;
    }
    requestAnimationFrame(frame);
    if (now - last < 32) return;
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    // It only ever goes up, and never past what is really here.
    shown = Math.min(goal, shown + Math.max((goal - shown) * dt * pace.follow, dt * pace.least));
    if (shown >= 1) lifted();
    if (leaving) gone = Math.min(1, gone + dt / pace.melt);
    paint((now - began) / 1000);
    // The frame it was painted for has to be over.
    if (art) setTimeout(() => isUp(), 0);
  };
  requestAnimationFrame(frame);

  return {
    up,
    progress: (share) => (goal = Math.max(goal, clamp(share))),
    lift: () =>
      new Promise((resolve) => {
        lifted = resolve;
        goal = 1;
      }),
    leave: () =>
      new Promise((resolve) => {
        left = resolve;
        leaving = true;
      }),
    stuck: () => {
      note = "Couldn't load. Tap to try again.";
      el.addEventListener("click", () => location.reload());
    },
  };
}
