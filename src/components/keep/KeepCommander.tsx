// ============================================================================
// The War Table: the Commander's level, the three branches of
// talents and the battle spell, under (or beside) a table with its map and
// candles. Its rules are components/commander/useWarTable.
// ============================================================================

import { useRef } from "react";
import { pointsWords, SHUT_WORDS, talentsOf, useWarTable } from "@/components/commander/useWarTable";
import { BRANCH_IDS, canBuyTalent, COMMANDER_LEVEL_CAP, pointsSpentInBranch, SPELLS, TIER_GATES, type BranchId } from "@/meta/commander";
import { button, dim, plate, rect, stoneWall } from "@/components/pixel/kit";
import { amount, Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePicture } from "./art";
import { TABLE } from "./atlasSheets";
import { Overlay, Scroll } from "./Overlay";
import { lines, MARK } from "./panelArt";
import { usePage } from "./parts";
import { head, iron } from "./sheetArt";
import {
  BRANCHES_H, branchLabel, branchWidth, detailPlan, EDGES, FOOT_H, PAGE, pairFit, PLATE_H, RESPEC, RESPEC_COINS, RESPEC_SURE, RESPEC_W, spellPlan, TABLE_PIC,
} from "./sheetFit";
import { headPlate, TalentDetail, TalentTree, type Cloth } from "./talents";
import { chip, knob } from "./ui";

/** Each branch's cloth, and its emblem. */
const CLOTH: Record<BranchId, Cloth> = { warlord: ["o", "p", "Q"], guardian: ["m", "M", "u"], arcanist: ["1", "V", "v"] };
const EMBLEM: Record<BranchId, readonly string[]> = {
  warlord: ["....66.", "...666.", "..666..", "z666...", ".z6....", "zGz....", "z......"],
  guardian: ["6666666", "6uuuuu6", "6uu6uu6", "6u666u6", "6uu6uu6", ".6uuu6.", "..666.."],
  arcanist: ["...v...", "...D...", ".v.D.v.", "vDDFDDv", ".v.D.v.", "...D...", "...v..."],
};

export function KeepCommander({ onClose }: { onClose: () => void }) {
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
  const spells = t.shut ? spellPlan([], sw, `${SHUT_WORDS}.`) : spellPlan(t.unlockedSpells, sw);

  // Down the left (or only) page, in rows of what scrolls.
  const from = two ? 6 : 3;
  const detailAt = from + (two ? 0 : BRANCHES_H + 1);
  const spellsAt = detailAt + (detail ? detail.h + 5 : two ? 0 : 3);
  const tall = spellsAt + spells.h + 3;

  const tree = (x: number, y: number) => (
    <TalentTree
      x={x} y={y} w={treeW} names="cmd" picked={t.selected?.id ?? null} onPick={t.select}
      branches={BRANCH_IDS.map((id) => {
        const spent = pointsSpentInBranch(t.talents, id);
        const { s, face } = branchLabel(id, branchWidth(treeW));
        return {
          id, label: s, lines: [s], face, emblem: EMBLEM[id], cloth: CLOTH[id], spent, shut: t.shut,
          talents: talentsOf(id).map((d) => ({ ...d, ranks: t.talents[d.id] ?? 0, open: !t.shut && spent >= TIER_GATES[d.tier], buyable: !t.shut && canBuyTalent(t.talents, d.id, t.totalPoints) })),
        };
      })}
    />
  );
  const said = pointsWords(t.free, t.totalPoints, t.shut);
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
            draw={(g) => headPlate(g, PAGE, PLATE_H, { title: "The War Table", level: t.level, max, into: t.xpInto, goal: t.xpNeed, xp, free: t.free, said, shut: t.shut })}
          />
          <h2 className="px-sr">The War Table</h2>
          <p className="px-sr">Level {t.level}. {xp}. {said}</p>
        </Box>

        <Scroll x={EDGES} y={bodyAt} w={PAGE} h={(two ? fit.h - EDGES : fit.foot) - bodyAt} tall={tall} show={detail && !two ? [detailAt - 2, detailAt + detail.h + 2] : null}>
          {!two && tree(2, from)}
          {detail && t.selected && t.offer && (
            <TalentDetail x={two ? 4 : 3} y={detailAt} w={dw} names="cmd" cloth={CLOTH[t.selected.branch]} talent={t.selected} offer={t.offer} onLearn={t.buySelected} />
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
