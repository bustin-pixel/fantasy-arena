// Shapes in whole sprite pixels, for whatever is drawn inside inSpritePixels.

type Ctx = CanvasRenderingContext2D;

/** A filled ellipse in whole pixels, `hole` (an ellipse of the same shape) left out. */
export function disc(g: Ctx, cx: number, cy: number, rx: number, ry: number, ink: string, hole = 0): void {
  g.fillStyle = ink;
  const X = Math.round(cx);
  const Y = Math.round(cy);
  const H = Math.round(ry);
  for (let y = -H; y <= H; y++) {
    const w = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y / (ry + 0.5)) ** 2)));
    const in2 = hole > 0 ? 1 - (y / (ry * hole + 0.5)) ** 2 : 0;
    const h = in2 > 0 ? Math.round(rx * hole * Math.sqrt(in2)) : -1;
    if (h < 0) g.fillRect(X - w, Y + y, w * 2 + 1, 1);
    else if (w > h) {
      g.fillRect(X - w, Y + y, w - h, 1);
      g.fillRect(X + h + 1, Y + y, w - h, 1);
    }
  }
}

/** `even`: as thick all the way; without it, it thins out after its first stretch. */
export function pixelLine(g: Ctx, pts: readonly [number, number][], thick: number, even = false): void {
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1];
    const [x1, y1] = pts[i];
    const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    const w = even || i <= 2 ? thick : 1;
    for (let j = 0; j < n; j++) g.fillRect(Math.round(x0 + ((x1 - x0) * j) / n), Math.round(y0 + ((y1 - y0) * j) / n), w, w);
  }
}
