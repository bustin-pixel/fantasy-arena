// ============================================================================
// A tree of talents as the keep draws one: branches side by side, each under its
// banner, and the box that says what the picked talent does. The War Table and
// the smith's page (forge/SmithTalents) are both made of it.
// ============================================================================

import { button, dot, icon, ICONS, plate, rect, text, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { lines, tag } from "./panelArt";
import { branchWidth, detailPlan, NODE_H, talentName, type Offer, type TalentWords } from "./sheetFit";
import { gauge, SHEET_MARK } from "./sheetArt";
import { glow, wornPlate } from "./ui";

/** A branch's cloth. */
export type Cloth = readonly [dark: Ink, mid: Ink, light: Ink];
export interface Branch {
  id: string;
  /** Its name for a screen reader, and as its banner has it: one line or two. */
  label: string;
  lines: string[];
  face: "body" | "narrow";
  emblem: readonly string[];
  cloth: Cloth;
  spent: number;
  /** Under lock and key: a padlock on its banner, and every talent dark, whatever was put in it. */
  shut?: boolean;
  talents: (TalentWords & { id: string; ranks: number; open: boolean; buyable: boolean })[];
}
/** Whose tree it is, the level, how far to the next, and the points left. */
export function headPlate(g: Ctx, w: number, h: number, p: { title: string; level: number; max: boolean; into: number; goal: number | null; xp: string; free: number; said: string; shut?: boolean }): void {
  wornPlate(g, 0, 0, w, h, true);
  text(g, p.title, 7, 6, "D", { shadow: "k" });
  const lv = `Lv ${p.level}`;
  const lw = textWidth(lv) + 8;
  rect(g, w - 6 - lw, 3, lw, 12, "k");
  rect(g, w - 5 - lw, 4, lw - 2, 10, p.max ? "h" : "x");
  rect(g, w - 5 - lw, 4, lw - 2, 1, p.max ? "H" : "G");
  text(g, lv, w - 2 - lw, 6, "F", { shadow: p.max ? "x" : undefined });
  gauge(g, 7, 18, w - 14 - textWidth(p.xp) - 5, p.goal === null ? 1 : p.into, p.goal ?? 1, undefined, "1");
  text(g, p.xp, w - 6, 18, "C", { align: "right", shadow: "k" });
  if (p.shut) icon(g, ICONS.lock, 7, 28);
  else if (p.free > 0) icon(g, SHEET_MARK.point, 7, 30);
  text(g, p.said, p.shut ? 18 : p.free > 0 ? 15 : 7, 29, p.free > 0 ? "F" : "B", { shadow: "k" });
}

/** Rows of a banner with `n` lines of name, and what a tree of such branches needs. */
export const bannerH = (n: number) => 14 + n * 8;
export const treeH = (n: number, talents: number) => bannerH(n) + 2 + talents * (NODE_H + 2);

/** `names` starts the class names, for the guides to point at. */
export function TalentTree({ x, y, w, names, branches, picked, onPick }: { x: number; y: number; w: number; names: string; branches: Branch[]; picked: string | null; onPick: (id: string) => void }) {
  const cw = branchWidth(w);
  const top = bannerH(Math.max(...branches.map((b) => b.lines.length)));
  const h = Math.max(...branches.map((b) => b.talents.length)) * (NODE_H + 2) + top;
  return (
    <div className={`px-box ${names}-branches`} style={boxStyle({ x, y, w: cw * 3 + 6, h })}>
      {branches.map((b, i) => (
        <div key={b.id} className={`px-box ${names}-branch`} role="group" aria-label={`${b.label}, ${b.spent} points`} style={boxStyle({ x: i * (cw + 3), y: 0, w: cw, h })}>
          <Box x={0} y={0} w={cw} h={top}>
            <PixelCanvas
              w={cw} h={top} deps={[b.id, b.spent, b.shut]}
              draw={(g) => {
                const [dark, , light] = b.cloth;
                rect(g, 0, 0, cw, top, "k");
                rect(g, 1, 1, cw - 2, top - 2, dark);
                rect(g, 1, 1, cw - 2, 2, light);
                if (b.shut) icon(g, ICONS.lock, 4, (top >> 1) - 4);
                else icon(g, b.emblem, 4, (top >> 1) - 3);
                b.lines.forEach((l, j) => text(g, l, 14, 5 + j * 8, "D", { face: b.face, shadow: "K" }));
                text(g, `${b.spent} pts`, 14, top - 9, b.spent ? "F" : "B", { face: "narrow", shadow: "K" });
              }}
            />
          </Box>
          {b.talents.map((t, j) => {
            const { ranks, open, buyable } = t;
            const on = picked === t.id;
            const cls = [`${names}-node`, t.keystone && "keystone", ranks >= t.maxRanks && "maxed", !open && "gated", buyable && "buyable", on && "selected"].filter(Boolean).join(" ");
            return (
              <Tap key={t.id} className={cls} x={0} y={top + 2 + j * (NODE_H + 2)} w={cw} h={NODE_H} pressed={on} label={`${t.name}, rank ${ranks} of ${t.maxRanks}${open ? "" : ", not open yet"}`} onTap={() => onPick(t.id)}>
                <Box className="px-label" x={-2} y={-2} w={cw + 4} h={NODE_H + 4}>
                  <PixelCanvas w={cw + 4} h={NODE_H + 4} deps={[t.id, ranks, open, buyable, on, b.shut]} draw={(g) => drawNode(g, cw, t, b.cloth, { ranks, open, buyable, on, lit: ranks > 0 && !b.shut })} />
                </Box>
              </Tap>
            );
          })}
        </div>
      ))}
    </div>
  );
}

const STAR = ["...#...", "..###..", "#######", ".#####.", ".##.##."];
/** One talent, two pixels in from the edges for the line round a picked one. */
function drawNode(g: Ctx, w: number, t: TalentWords, [dark, mid, light]: Cloth, { ranks, open, buyable, on, lit }: { ranks: number; open: boolean; buyable: boolean; on: boolean; lit: boolean }): void {
  const [x, y] = [2, 2];
  if (on) glow(g, x, y, w, NODE_H);
  rect(g, x, y, w, NODE_H, "k");
  rect(g, x + 1, y + 1, w - 2, NODE_H - 2, lit ? mid : open ? "1" : "k");
  rect(g, x + 1, y + 1, w - 2, 1, lit ? light : open ? "3" : "2");
  rect(g, x + 1, y + NODE_H - 2, w - 2, 1, lit ? dark : "K");
  if (t.keystone) for (const [i, j] of [[1, 1], [w - 4, 1], [1, NODE_H - 4], [w - 4, NODE_H - 4]]) rect(g, x + i, y + j, 3, 3, open ? "G" : "3");
  const L = talentName(t.name, w);
  // A keystone's star needs the rows under a name of two lines.
  const up = t.keystone && L.length > 1 ? 1 : 0;
  L.forEach((l, i) => text(g, l, x + (w >> 1) + 1, y + (L.length > 1 ? 2 : 6) - up + i * 8, lit ? "D" : open ? "C" : "5", { face: "narrow", align: "center", shadow: "K" }));
  if (t.keystone) {
    STAR.forEach((r, j) => [...r].forEach((c, i) => c === "#" && dot(g, x + (w >> 1) - 3 + i, y + 17 + up + j, ranks ? "F" : buyable ? "H" : "4")));
    return;
  }
  for (let i = 0; i < t.maxRanks; i++) {
    const px = x + (w >> 1) - ((t.maxRanks * 8 - 2) >> 1) + i * 8;
    rect(g, px, y + 18, 6, 5, "k");
    rect(g, px + 1, y + 19, 4, 3, i < ranks ? "F" : buyable ? "3" : "2");
    if (i < ranks) rect(g, px + 1, y + 21, 4, 1, "G");
  }
}

export function TalentDetail({ x, y, w, least = 0, names, cloth, talent, offer, onLearn }: { x: number; y: number; w: number; /** Never shorter than this. */ least?: number; names: string; cloth: Cloth; talent: TalentWords & { id: string }; offer: Offer; onLearn: () => void }) {
  const p = detailPlan(talent, offer, w);
  const h = Math.max(p.h, least);
  return (
    <div className={`px-box ${names}-detail`} style={boxStyle({ x, y, w, h })}>
      <PixelCanvas
        w={w} h={h} deps={[talent.id, p.ranks, p.gate.join()]}
        draw={(g) => {
          plate(g, 0, 0, w, h, "1", "3", "K");
          rect(g, 1, 1, 2, h - 2, cloth[2]);
          const n = text(g, talent.name, 8, p.name, "D", { shadow: "K" });
          const m = text(g, p.ranks, 8 + n + 6, p.name, "F", { shadow: "K" });
          if (p.tag !== "none") tag(g, p.tag === "over" ? 7 : 8 + n + 6 + m + 6, 4, "KEYSTONE", "x", "G", "H");
          lines(g, p.text, 8, p.textAt, "C");
          lines(g, p.gate, 8, p.h - 3 - p.gate.length * 9, "E");
        }}
      />
      <p className="px-sr" role="status">{talent.keystone ? "Keystone. " : ""}{talent.name}, {p.ranks}. {talent.description} {offer.gate}</p>
      {p.button !== null && (
        <Tap className={`${names}-buy keep-act`} x={7} y={p.button} w={w - 14} h={17} disabled={!offer.buyable} label={offer.label} onTap={onLearn}>
          <PixelCanvas w={w - 14} h={17} deps={[offer.label, offer.buyable]} draw={(g) => button(g, 0, 0, w - 14, 16, offer.label.toUpperCase(), offer.buyable ? "gold" : "off")} />
        </Tap>
      )}
    </div>
  );
}
