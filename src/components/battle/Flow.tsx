// ============================================================================
// Blocks one under the other in a panel, each saying how many rows it takes, so
// that what is drawn and what can be tapped never disagree about where it is.
// ============================================================================

import type { ReactNode } from "react";
import type { BoonTally } from "@/engine/EndlessController";
import { boonRankLabel, type BoonRarity } from "@/data/boons";
import type { Face } from "@/components/pixel/font";
import { rect, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { LINE } from "@/components/keep/panelArt";

export class Flow {
  y: number;
  readonly out: ReactNode[] = [];
  constructor(readonly w: number, top = 0) {
    this.y = top;
  }
  gap(n: number): this {
    this.y += n;
    return this;
  }
  /** Something of its own, `h` rows tall. */
  put(h: number, node: (y: number) => ReactNode): this {
    this.out.push(node(this.y));
    this.y += h;
    return this;
  }
  /** A picture, with what it says for screen readers. */
  draw(key: string, h: number, deps: readonly unknown[], paint: (g: Ctx) => void, said?: string): this {
    return this.put(h, (y) => (
      <Box key={key} className="px-label" x={0} y={y} w={this.w} h={h}>
        <PixelCanvas w={this.w} h={h} deps={[key, this.w, ...deps]} draw={paint} />
        {said && <span className="px-sr">{said}</span>}
      </Box>
    ));
  }
  /** Words in the middle, over as many lines as they need. */
  say(key: string, s: string, ink: Ink, { face = "body", room = this.w, left = false }: { face?: Face; room?: number; left?: boolean } = {}): this {
    const lines = wrapText(s, room, face);
    return this.draw(key, lines.length * LINE, [s, ink, face], (g) =>
      lines.forEach((l, i) => text(g, l, left ? 0 : this.w >> 1, i * LINE, ink, { face, align: left ? "left" : "center", shadow: "K" })), s);
  }
  rule(key: string): this {
    return this.draw(key, 7, [], (g) => {
      rect(g, 0, 3, this.w, 1, "3");
      rect(g, 0, 4, this.w, 1, "K");
    });
  }
}

/** Lays things `widths` wide in rows, each row in the middle. */
export function rowsOf(widths: readonly number[], max: number, gap: number): { x: number; row: number }[] {
  const rows: number[][] = [[]];
  let used = 0;
  widths.forEach((w, i) => {
    if (used && used + gap + w > max) {
      rows.push([]);
      used = 0;
    }
    used += (used ? gap : 0) + w;
    rows[rows.length - 1].push(i);
  });
  const at: { x: number; row: number }[] = [];
  rows.forEach((r, row) => {
    let x = (max - r.reduce((n, i) => n + widths[i] + gap, -gap)) >> 1;
    for (const i of r) {
      at[i] = { x, row };
      x += widths[i] + gap;
    }
  });
  return at;
}

// --- boons ------------------------------------------------------------------

/** Light and dark of a boon's quality. Mythic is the one that isn't warm. */
export const BOON_INK: Record<BoonRarity, readonly [light: Ink, dark: Ink]> = {
  common: ["6", "4"],
  rare: ["u", "U"],
  epic: ["v", "V"],
  legendary: ["H", "h"],
  mythic: ["t", "U"],
};
export const BOON_CHIP = 13;
export const boonChip = (b: BoonTally, ranks: boolean): string =>
  ranks && b.maxRank > 1 ? `${b.name} ${boonRankLabel(b.count)}/${boonRankLabel(b.maxRank)}` : b.count > 1 ? `${b.name} \u00d7${b.count}` : b.name;
export const boonChipWidth = (s: string) => textWidth(s, "narrow") + 9;
export function drawBoonChip(g: Ctx, x: number, y: number, s: string, rarity: BoonRarity, on = false): void {
  const [light, dark] = BOON_INK[rarity];
  const w = boonChipWidth(s);
  rect(g, x + 1, y, w - 2, 13, "k");
  rect(g, x, y + 1, w, 11, "k");
  rect(g, x + 1, y + 1, w - 2, 11, on ? light : dark);
  rect(g, x + 2, y + 2, w - 4, 9, on ? "b" : "1");
  text(g, s, x + 5, y + 3, on ? "F" : "D", { face: "narrow", shadow: "K" });
}
