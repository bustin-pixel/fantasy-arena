// ============================================================================
// The Knight's oath (kits/knight, Oathkeeper): his shield, twice the size, stands before
// the one who would have died. Presentation only, in sprite pixels like the units.
// ============================================================================
import { inSpritePixels } from "./PixelPass";

type Ctx = CanvasRenderingContext2D;

const TALL = 29;
/** Columns either side of the middle in row `j`. */
const half = (j: number): number => (j < 14 ? 11 : Math.round(11 * (1 - ((j - 13) / (TALL - 12)) ** 1.9)));
const EDGE = "#1f2f55";
const RIM = ["#edbb70", "#c28a2e", "#7f5205"];
const BLUE = ["#3a74cc", "#285bab", "#20338f"];

let art: { shield: HTMLCanvasElement; white: HTMLCanvasElement } | null = null;
function shield(): NonNullable<typeof art> {
  if (art) return art;
  const make = (ink: (i: number, j: number, h: number) => string): HTMLCanvasElement => {
    const c = document.createElement("canvas");
    [c.width, c.height] = [27, TALL + 2];
    const g = c.getContext("2d")!;
    for (let j = -1; j <= TALL; j++) {
      for (let i = -13; i <= 13; i++) {
        const h = j < 0 || j >= TALL ? -1 : half(j);
        const inside = Math.abs(i) <= h;
        const near = Math.abs(i) <= Math.max(h + 1, j < 0 ? 11 : -1, j > 0 ? half(Math.min(j, TALL) - 1) : -1);
        if (!inside && !near) continue;
        g.fillStyle = inside ? ink(i, j, h) : EDGE;
        g.fillRect(i + 13, j + 1, 1, 1);
      }
    }
    return c;
  };
  return (art = {
    white: make(() => "#fff6d8"),
    shield: make((i, j, h) => {
      const rim = j < 2 || Math.abs(i) > h - 2 || (j >= 14 && Math.abs(i) > half(Math.min(j + 2, TALL)));
      const side = i < -4 ? 0 : i > 5 ? 2 : 1;
      if (rim) return RIM[j < 1 ? 0 : side];
      const cross = (Math.abs(i) <= 1 && j >= 5 && j <= 21) || (Math.abs(i) <= 6 && j >= 9 && j <= 11);
      return cross ? (i <= -1 || j === 9 ? RIM[0] : RIM[1]) : BLUE[side];
    }),
  });
}

/** `t` seconds in, of `all`; (x, y) is where the one behind it stands. */
export function drawOath(ctx: Ctx, k: number, x: number, y: number, t: number, all: number): void {
  const { shield: s, white } = shield();
  // It drops in, rings, stands, and goes.
  const up = t < 0.12 ? Math.round((1 - t / 0.12) * 14) : t < 0.2 ? -1 : 0;
  const gone = Math.max(0, Math.min(1, (t - (all - 0.35)) / 0.35));
  inSpritePixels(ctx, k, x, y, (g) => {
    g.globalAlpha = Math.round((1 - gone) * 5) / 5;
    g.drawImage(t < 0.07 || (t > 0.12 && t < 0.2) ? white : s, -13, -17 - up);
  });
}
