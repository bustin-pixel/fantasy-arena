// ============================================================================
// The War Table in the pixel look: the Commander's level, the three branches of
// talents and the battle spell, under (or beside) a table with its map and
// candles. Same rules as the hand-drawn sheet (components/commander/useWarTable).
// ============================================================================

import { useRef } from "react";
import type { CommanderProps } from "@/components/CommanderSheet";
import { pointsWords, talentsOf, useWarTable, type Offer } from "@/components/commander/useWarTable";
import { BRANCH_IDS, canBuyTalent, COMMANDER_LEVEL_CAP, pointsSpentInBranch, SPELLS, TIER_GATES, type BranchId, type TalentAllocation, type TalentDef } from "@/meta/commander";
import { button, dim, dot, icon, plate, rect, stoneWall, text, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { amount, Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePicture } from "./art";
import { TABLE } from "./atlasSheets";
import { Overlay, Scroll } from "./Overlay";
import { lines, MARK, tag } from "./panelArt";
import { usePage } from "./parts";
import { gauge, head, iron, SHEET_MARK } from "./sheetArt";
import {
  BRANCH_TOP, BRANCHES_H, branchLabel, branchWidth, detailPlan, EDGES, FOOT_H, NODE_H, PAGE, pairFit, PLATE_H, RESPEC, RESPEC_COINS, RESPEC_SURE, RESPEC_W, spellPlan, TABLE_PIC, talentName,
} from "./sheetFit";
import { chip, glow, knob, wornPlate } from "./ui";

/** Each branch's cloth, and its emblem. */
const CLOTH: Record<BranchId, [dark: Ink, mid: Ink, light: Ink]> = { warlord: ["o", "p", "Q"], guardian: ["m", "M", "u"], arcanist: ["1", "V", "v"] };
const EMBLEM: Record<BranchId, readonly string[]> = {
  warlord: ["....66.", "...666.", "..666..", "z666...", ".z6....", "zGz....", "z......"],
  guardian: ["6666666", "6uuuuu6", "6uu6uu6", "6u666u6", "6uu6uu6", ".6uuu6.", "..666.."],
  arcanist: ["...v...", "...D...", ".v.D.v.", "vDDFDDv", ".v.D.v.", "...D...", "...v..."],
};

export function KeepCommander({ onClose }: CommanderProps) {
  const t = useWarTable(onClose);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const table = usePicture("table");

  // One page's worth, so the panel keeps its height whatever is picked.
  const fit = pairFit(page, 424, TABLE_PIC, { h: 286, pic: TABLE.h });
  const { two, right } = fit;
  const plateAt = fit.under + 1;
  const bodyAt = plateAt + PLATE_H;
  const treeW = two ? right.w - 6 : PAGE - 4;
  const [dw, sw] = two ? [PAGE - 8, PAGE - 10] : [PAGE - 6, PAGE - 10];
  const detail = t.selected && t.offer ? detailPlan(t.selected, t.offer, dw) : null;
  const spells = spellPlan(t.unlockedSpells, sw);

  // Down the left (or only) page, in rows of what scrolls.
  const from = two ? 6 : 3;
  const detailAt = from + (two ? 0 : BRANCHES_H + 1);
  const spellsAt = detailAt + (detail ? detail.h + 5 : two ? 0 : 3);
  const tall = spellsAt + spells.h + 3;

  const tree = (x: number, y: number) => <Tree x={x} y={y} w={treeW} talents={t.talents} total={t.totalPoints} picked={t.selected?.id ?? null} onPick={t.select} />;
  const said = pointsWords(t.free, t.totalPoints);
  const xp = t.xpNeed === null ? "MAX" : `${amount(t.xpInto)} / ${amount(t.xpNeed)} XP`;
  const max = t.level >= COMMANDER_LEVEL_CAP;

  return (
    <Overlay pageRef={pageRef} className="keep-commander" onClose={t.close}>
      <div className="px-box commander-sheet" role="dialog" aria-label={"The War Table \u2014 Commander talents"} style={boxStyle(fit)} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={-1} y={-1} w={fit.w + 2} h={fit.h + 2}>
          <PixelCanvas
            w={fit.w + 2} h={fit.h + 2} deps={[table, two]}
            draw={(g) => {
              const [w, h] = [fit.w - EDGES * 2, fit.h - EDGES * 2];
              iron(g, 1, 1, fit.w, fit.h);
              g.save();
              g.translate(1, 1);
              rect(g, EDGES - 1, EDGES - 1, w + 2, h + 2, "k");
              stoneWall(g, EDGES, EDGES, w, h, 9);
              dim(g, EDGES, EDGES, w, h, 0.72, 1);
              // Its front edge stands on the plate, whatever has to go above it.
              if (table) g.drawImage(table, 7, TABLE.h - 2 - fit.pic + (two ? 2 : 0), PAGE, fit.pic, EDGES, EDGES, PAGE, fit.pic);
              rect(g, EDGES, fit.under, PAGE, 1, "k");
              if (two) rect(g, EDGES + PAGE, EDGES, 1, h, "k");
              g.restore();
            }}
          />
        </Box>
        <Box className="cmd-head" x={EDGES} y={plateAt} w={PAGE} h={PLATE_H}>
          <PixelCanvas
            w={PAGE} h={PLATE_H} deps={[t.level, xp, said]}
            draw={(g) => {
              const w = PAGE;
              wornPlate(g, 0, 0, w, PLATE_H, true);
              text(g, "The War Table", 7, 6, "D", { shadow: "k" });
              const lv = `Lv ${t.level}`;
              const lw = textWidth(lv) + 8;
              rect(g, w - 6 - lw, 3, lw, 12, "k");
              rect(g, w - 5 - lw, 4, lw - 2, 10, max ? "h" : "x");
              rect(g, w - 5 - lw, 4, lw - 2, 1, max ? "H" : "G");
              text(g, lv, w - 2 - lw, 6, "F", { shadow: max ? "x" : undefined });
              gauge(g, 7, 18, w - 14 - textWidth(xp) - 5, t.xpNeed === null ? 1 : t.xpInto, t.xpNeed ?? 1, undefined, "1");
              text(g, xp, w - 6, 18, "C", { align: "right", shadow: "k" });
              if (t.free > 0) icon(g, SHEET_MARK.point, 7, 30);
              text(g, said, t.free > 0 ? 15 : 7, 29, t.free > 0 ? "F" : "B", { shadow: "k" });
            }}
          />
          <h2 className="px-sr">The War Table</h2>
          <p className="px-sr">Level {t.level}. {xp}. {said}</p>
        </Box>

        <Scroll x={EDGES} y={bodyAt} w={PAGE} h={(two ? fit.h - EDGES : fit.foot) - bodyAt} tall={tall} show={detail && !two ? [detailAt - 2, detailAt + detail.h + 2] : null}>
          {!two && tree(2, from)}
          {detail && t.selected && t.offer && (
            <Detail x={two ? 4 : 3} y={detailAt} w={dw} talent={t.selected} offer={t.offer} onLearn={t.buySelected} />
          )}
          <Box className="keep-spells" x={5} y={spellsAt} w={sw} h={spells.h}>
            <PixelCanvas
              w={sw} h={spells.h} deps={[spells.none.length]}
              draw={(g) => {
                head(g, "Commander Spell", 0, 0, sw);
                lines(g, spells.none, 0, 11, "C");
              }}
            />
            <h3 className="px-sr">Commander Spell</h3>
            {spells.none.length > 0 && <p className="px-sr">{spells.none.join(" ")}</p>}
            {spells.chips.map(({ id, x, y, w }) => {
              const on = t.equippedSpell === id;
              return (
                <Tap key={id} className="title-cell keep-chip" x={x} y={y} w={w} h={13} pressed={on} title={SPELLS[id].description} label={`${SPELLS[id].name}. ${SPELLS[id].description}`} onTap={() => t.pickSpell(id)}>
                  <PixelCanvas w={w} h={13} deps={[id, on]} draw={(g) => chip(g, SPELLS[id].name, on)} />
                </Tap>
              );
            })}
          </Box>
        </Scroll>
        {two && tree(right.x + 3, 26 + EDGES)}

        <Tap className="detail-close keep-small" x={fit.w - EDGES - 17} y={EDGES + 2} w={15} h={16} label="Close" onTap={t.close}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
        <Box x={right.x} y={fit.foot} w={right.w} h={FOOT_H}>
          <PixelCanvas w={right.w} h={FOOT_H} deps={[]} draw={(g) => plate(g, 0, 0, right.w, FOOT_H, "b", "d", "a")} />
          <Tap className="cmd-respec" x={3} y={3} w={RESPEC_W} h={18} disabled={!t.canRespec} label={t.confirmRespec ? "Confirm respec?" : `Respec, ${RESPEC_COINS} gold`} onTap={t.respec}>
            <PixelCanvas
              w={RESPEC_W} h={18} deps={[t.confirmRespec, t.canRespec]}
              draw={(g) => button(g, 0, 0, RESPEC_W, 17, t.confirmRespec ? RESPEC_SURE : RESPEC, !t.canRespec ? "off" : t.confirmRespec ? "ember" : "iron", t.confirmRespec ? undefined : RESPEC_COINS)}
            />
          </Tap>
          <Tap className="keep-done" x={RESPEC_W + 6} y={3} w={right.w - RESPEC_W - 9} h={18} label="Done" onTap={t.close}>
            <PixelCanvas w={right.w - RESPEC_W - 9} h={18} deps={[]} draw={(g) => button(g, 0, 0, right.w - RESPEC_W - 9, 17, "DONE", "gold")} />
          </Tap>
        </Box>
      </div>
    </Overlay>
  );
}

interface TreeProps {
  x: number;
  y: number;
  w: number;
  talents: TalentAllocation;
  total: number;
  picked: string | null;
  onPick: (id: string) => void;
}
function Tree({ x, y, w, talents, total, picked, onPick }: TreeProps) {
  const cw = branchWidth(w);
  return (
    <div className="px-box cmd-branches" style={boxStyle({ x, y, w: cw * 3 + 6, h: BRANCHES_H - 2 })}>
      {BRANCH_IDS.map((id, i) => {
        const spent = pointsSpentInBranch(talents, id);
        const bx = i * (cw + 3);
        const { s, face } = branchLabel(id, cw);
        return (
          <div key={id} className="px-box cmd-branch" role="group" aria-label={`${s}, ${spent} points`} style={boxStyle({ x: bx, y: 0, w: cw, h: BRANCHES_H - 2 })}>
            <Box x={0} y={0} w={cw} h={22}>
              <PixelCanvas
                w={cw} h={22} deps={[id, spent]}
                draw={(g) => {
                  const [dark, , light] = CLOTH[id];
                  rect(g, 0, 0, cw, 22, "k");
                  rect(g, 1, 1, cw - 2, 20, dark);
                  rect(g, 1, 1, cw - 2, 2, light);
                  icon(g, EMBLEM[id], 4, 8);
                  text(g, s, 14, 5, "D", { face, shadow: "K" });
                  text(g, `${spent} pts`, 14, 13, spent ? "F" : "B", { face: "narrow", shadow: "K" });
                }}
              />
            </Box>
            {talentsOf(id).map((t, j) => {
              const ranks = talents[t.id] ?? 0;
              const open = spent >= TIER_GATES[t.tier];
              const buyable = canBuyTalent(talents, t.id, total);
              const on = picked === t.id;
              const names = ["cmd-node", t.keystone && "keystone", ranks >= t.maxRanks && "maxed", !open && "gated", buyable && "buyable", on && "selected"].filter(Boolean).join(" ");
              return (
                <Tap key={t.id} className={names} x={0} y={BRANCH_TOP + j * (NODE_H + 2)} w={cw} h={NODE_H} pressed={on} label={`${t.name}, rank ${ranks} of ${t.maxRanks}${open ? "" : ", not open yet"}`} onTap={() => onPick(t.id)}>
                  <Box className="px-label" x={-2} y={-2} w={cw + 4} h={NODE_H + 4}>
                    <PixelCanvas w={cw + 4} h={NODE_H + 4} deps={[t.id, ranks, open, buyable, on]} draw={(g) => drawNode(g, cw, t, { ranks, open, buyable, on })} />
                  </Box>
                </Tap>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

const STAR = ["...#...", "..###..", "#######", ".#####.", ".##.##."];
/** One talent, two pixels in from the edges for the line round a picked one. */
function drawNode(g: Ctx, w: number, t: TalentDef, { ranks, open, buyable, on }: { ranks: number; open: boolean; buyable: boolean; on: boolean }): void {
  const [dark, mid, light] = CLOTH[t.branch];
  const [x, y] = [2, 2];
  if (on) glow(g, x, y, w, NODE_H);
  rect(g, x, y, w, NODE_H, "k");
  rect(g, x + 1, y + 1, w - 2, NODE_H - 2, ranks ? mid : open ? "1" : "k");
  rect(g, x + 1, y + 1, w - 2, 1, ranks ? light : open ? "3" : "2");
  rect(g, x + 1, y + NODE_H - 2, w - 2, 1, ranks ? dark : "K");
  if (t.keystone) for (const [i, j] of [[1, 1], [w - 4, 1], [1, NODE_H - 4], [w - 4, NODE_H - 4]]) rect(g, x + i, y + j, 3, 3, open ? "G" : "3");
  const L = talentName(t.name, w);
  L.forEach((l, i) => text(g, l, x + (w >> 1) + 1, y + (L.length > 1 ? 2 : 6) + i * 8, ranks ? "D" : open ? "C" : "5", { face: "narrow", align: "center", shadow: "K" }));
  if (t.keystone) {
    STAR.forEach((r, j) => [...r].forEach((c, i) => c === "#" && dot(g, x + (w >> 1) - 3 + i, y + 17 + j, ranks ? "F" : buyable ? "H" : "4")));
    return;
  }
  for (let i = 0; i < t.maxRanks; i++) {
    const px = x + (w >> 1) - ((t.maxRanks * 8 - 2) >> 1) + i * 8;
    rect(g, px, y + 18, 6, 5, "k");
    rect(g, px + 1, y + 19, 4, 3, i < ranks ? "F" : buyable ? "3" : "2");
    if (i < ranks) rect(g, px + 1, y + 21, 4, 1, "G");
  }
}

function Detail({ x, y, w, talent, offer, onLearn }: { x: number; y: number; w: number; talent: TalentDef; offer: Offer; onLearn: () => void }) {
  const p = detailPlan(talent, offer, w);
  return (
    <div className="px-box cmd-detail" style={boxStyle({ x, y, w, h: p.h })}>
      <PixelCanvas
        w={w} h={p.h} deps={[talent.id, p.ranks, p.gate.join()]}
        draw={(g) => {
          plate(g, 0, 0, w, p.h, "1", "3", "K");
          rect(g, 1, 1, 2, p.h - 2, CLOTH[talent.branch][2]);
          const n = text(g, talent.name, 8, p.name, "D", { shadow: "K" });
          const m = text(g, p.ranks, 8 + n + 6, p.name, "F", { shadow: "K" });
          if (p.tag !== "none") tag(g, p.tag === "over" ? 7 : 8 + n + 6 + m + 6, 4, "KEYSTONE", "x", "G", "H");
          lines(g, p.text, 8, p.textAt, "C");
          lines(g, p.gate, 8, p.h - 3 - p.gate.length * 9, "E");
        }}
      />
      <p className="px-sr" role="status">{talent.keystone ? "Keystone. " : ""}{talent.name}, {p.ranks}. {talent.description} {offer.gate}</p>
      {p.button !== null && (
        <Tap className="cmd-buy keep-act" x={7} y={p.button} w={w - 14} h={17} disabled={!offer.buyable} label={offer.label} onTap={onLearn}>
          <PixelCanvas w={w - 14} h={17} deps={[offer.label, offer.buyable]} draw={(g) => button(g, 0, 0, w - 14, 16, offer.label.toUpperCase(), offer.buyable ? "gold" : "off")} />
        </Tap>
      )}
    </div>
  );
}
