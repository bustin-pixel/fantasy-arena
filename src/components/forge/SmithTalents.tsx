// ============================================================================
// What the smith has learned: his level, his three branches of talents, and the
// little plate in the corner of his scene that says how far he is and opens this page. The rules
// are meta/smith's; the tree is drawn like the Commander's (keep/talents).
// ============================================================================

import { useState } from "react";
import { playSfx } from "@/audio/sfx";
import { button, icon, nails, plate, rect, text, textWidth, wrapText, type Ctx } from "@/components/pixel/kit";
import { amount, Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { gauge, SHEET_MARK } from "@/components/keep/sheetArt";
import { branchWidth, detailPlan, FOOT_H, RESPEC, RESPEC_COINS, RESPEC_SURE, RESPEC_W, type Offer } from "@/components/keep/sheetFit";
import { headPlate, TalentDetail, TalentTree, treeH, type Cloth } from "@/components/keep/talents";
import {
  canTeach, SMITH_BRANCH_IDS, SMITH_BRANCHES, SMITH_GATES, SMITH_LEVEL_CAP, SMITH_RESPEC_GOLD, SMITH_TALENTS, SMITH_TALENTS_BY_ID, smithLevel, smithPoints,
  smithPointsIn, smithPointsSpent, smithTalentsOf, smithXpInto, smithXpNeed, type SmithBranch, type SmithSave, type SmithTalent,
} from "@/meta/smith";

const CLOTH: Record<SmithBranch, Cloth> = { steady: ["o", "p", "Q"], soft: ["m", "M", "u"], master: ["w", "x", "G"] };
const EMBLEM: Record<SmithBranch, readonly string[]> = {
  // A hammer, a cushion under an anvil, a crown.
  steady: ["66666..", "666666.", "66666..", "..z....", "..z....", "..z....", "..z...."],
  soft: ["666666.", ".66666.", "..666..", ".66666.", ".......", "uuuuuuu", ".uuuuu."],
  master: [".......", "F..F..F", "FF.F.FF", "FFFFFFF", "HFFFFFH", "GGGGGGG", "......."],
};

const W = 187;
const IN = 5;
const TREE_W = W - IN * 2;
const HEAD_H = 40;
const TREE_AT = IN + HEAD_H + 3;
const LINE = 9;

const need = (t: SmithTalent) => `Needs ${SMITH_GATES[t.tier]} points in ${SMITH_BRANCHES[t.branch].label}`;
export function smithOffer(t: SmithTalent, smith: SmithSave): Offer {
  const points = smithPoints(smith.xp);
  const ranks = smith.talents[t.id] ?? 0;
  const buyable = canTeach(smith.talents, t.id, points);
  return {
    ranks, buyable,
    gate: !buyable && smithPointsIn(smith.talents, t.branch) < SMITH_GATES[t.tier] ? need(t) : null,
    label: ranks >= t.maxRanks ? "Maxed" : points - smithPointsSpent(smith.talents) <= 0 ? "No points" : "Teach (1 pt)",
  };
}
export function smithSays(free: number, level: number): string {
  if (free > 0) return `${free} point${free === 1 ? "" : "s"} to spend`;
  return level === 1 ? "He learns from every merge" : level >= SMITH_LEVEL_CAP ? "All points spent" : "A point for every new level";
}

/** The words before anything is picked. */
const FIRST = "Every merge teaches him, a failed one twice as much. Each level is a point to spend.";
const firstLines = [FIRST, ...SMITH_BRANCH_IDS.map((b) => `${SMITH_BRANCHES[b].label}: ${SMITH_BRANCHES[b].blurb}`)].map((s, i) => wrapText(s, TREE_W - (i ? 18 : 12)));
/** Rows for the box under the tree: as many as the longest of them needs, so the page
 *  keeps its height whatever is picked. */
export const DETAIL_H = Math.max(
  firstLines.reduce((n, l) => n + l.length * LINE + 2, 10),
  ...SMITH_TALENTS.flatMap((t) => [null, need(t)].map((gate) => detailPlan(t, { ranks: 0, gate, buyable: !gate, label: "Teach (1 pt)" }, TREE_W).h))
);
/** A branch's name on its banner: one word to a line, in the letters that fit all six. */
const banner = (b: SmithBranch) => SMITH_BRANCHES[b].label.split(" ");
const BANNER_FACE = SMITH_BRANCH_IDS.flatMap(banner).every((s) => textWidth(s) <= branchWidth(TREE_W) - 16) ? "body" : "narrow";
const DETAIL_AT = TREE_AT + treeH(2, Math.max(...SMITH_BRANCH_IDS.map((b) => smithTalentsOf(b).length))) + 1;
export const SMITH_PAGE = { w: W, h: DETAIL_AT + DETAIL_H + 4 + FOOT_H + 1 };

export function SmithTalents({ smith, gold, k, onTeach, onRespec, onClose }: {
  smith: SmithSave; gold: number; k: number; onTeach: (id: string) => void; onRespec: () => void; onClose: () => void;
}) {
  const [picked, setPicked] = useState<string | null>(null);
  const [sure, setSure] = useState(false);
  const level = smithLevel(smith.xp);
  const spent = smithPointsSpent(smith.talents);
  const free = smithPoints(smith.xp) - spent;
  const goal = smithXpNeed(smith.xp);
  const xp = goal === null ? "MAX" : `${amount(smithXpInto(smith.xp))} / ${amount(goal)} XP`;
  const said = smithSays(free, level);
  const talent = picked ? SMITH_TALENTS_BY_ID[picked] : null;
  const canRespec = spent > 0 && gold >= SMITH_RESPEC_GOLD;
  const { h } = SMITH_PAGE;
  const footAt = h - FOOT_H - 3;
  const inner = W - 4;

  return (
    <div className="smith-detail-overlay px-overlay" onClick={onClose}>
      <div className="px-panel smith-talents" role="dialog" aria-label="The smith's talents" onClick={(e) => e.stopPropagation()} style={{ width: W * k, height: h * k }}>
        <PixelCanvas
          w={W} h={h} deps={[]}
          draw={(g) => {
            rect(g, 0, 0, W, h, "k");
            rect(g, 1, 1, W - 2, h - 2, "f");
            plate(g, 2, 2, W - 4, h - 4, "a", "c", "K");
            nails(g, 6, 3, W - 12, 12);
          }}
        />
        <Box className="smith-talents-head" x={IN} y={IN} w={TREE_W} h={HEAD_H}>
          <PixelCanvas w={TREE_W} h={HEAD_H} deps={[level, xp, said]} draw={(g) => headPlate(g, TREE_W, HEAD_H, { title: "The Smith", level, max: goal === null, into: smithXpInto(smith.xp), goal, xp, free, said })} />
          <h2 className="px-sr">The Smith</h2>
          <p className="px-sr">Level {level}. {xp}. {said}</p>
        </Box>
        <TalentTree
          x={IN} y={TREE_AT} w={TREE_W} names="smith-talent" picked={picked}
          onPick={(id) => {
            playSfx("uiSelect");
            setPicked(id);
            setSure(false);
          }}
          branches={SMITH_BRANCH_IDS.map((b) => {
            const pts = smithPointsIn(smith.talents, b);
            return {
              id: b, label: SMITH_BRANCHES[b].label, lines: banner(b), face: BANNER_FACE, emblem: EMBLEM[b], cloth: CLOTH[b], spent: pts,
              talents: smithTalentsOf(b).map((t) => ({ ...t, ranks: smith.talents[t.id] ?? 0, open: pts >= SMITH_GATES[t.tier], buyable: canTeach(smith.talents, t.id, smithPoints(smith.xp)) })),
            };
          })}
        />
        {talent ? (
          <TalentDetail
            x={IN} y={DETAIL_AT} w={TREE_W} least={DETAIL_H} names="smith-talent" cloth={CLOTH[talent.branch]} talent={talent} offer={smithOffer(talent, smith)}
            onLearn={() => {
              playSfx("uiConfirm");
              onTeach(talent.id);
            }}
          />
        ) : (
          <Box className="smith-talent-first" x={IN} y={DETAIL_AT} w={TREE_W} h={DETAIL_H}>
            <PixelCanvas
              w={TREE_W} h={DETAIL_H} deps={[]}
              draw={(g) => {
                plate(g, 0, 0, TREE_W, DETAIL_H, "1", "3", "K");
                let y = 6;
                firstLines.forEach((l, i) => {
                  if (i) rect(g, 7, y + 2, 3, 3, CLOTH[SMITH_BRANCH_IDS[i - 1]][2]);
                  l.forEach((s, j) => text(g, s, i ? 14 : 6, y + j * LINE, i ? "D" : "C", { shadow: "K" }));
                  y += l.length * LINE + (i ? 2 : 4);
                });
              }}
            />
            <p className="px-sr">{firstLines.flat().join(" ")}</p>
          </Box>
        )}
        <Box x={2} y={footAt} w={inner} h={FOOT_H}>
          <Tap
            className="smith-respec" x={3} y={3} w={RESPEC_W} h={18} disabled={!canRespec} label={sure ? "Confirm respec?" : `Respec, ${RESPEC_COINS} gold`}
            onTap={() => {
              if (!sure) return setSure(true);
              playSfx("coinSpend");
              onRespec();
              setSure(false);
              setPicked(null);
            }}
          >
            <PixelCanvas
              w={RESPEC_W} h={18} deps={[sure, canRespec]}
              draw={(g) => button(g, 0, 0, RESPEC_W, 17, sure ? RESPEC_SURE : RESPEC, !canRespec ? "off" : sure ? "ember" : "iron", sure ? undefined : RESPEC_COINS)}
            />
          </Tap>
          <Tap className="smith-talents-done" x={RESPEC_W + 6} y={3} w={inner - RESPEC_W - 9} h={18} label="Done" onTap={onClose}>
            <PixelCanvas w={inner - RESPEC_W - 9} h={18} deps={[]} draw={(g) => button(g, 0, 0, inner - RESPEC_W - 9, 17, "DONE", "gold")} />
          </Tap>
        </Box>
      </div>
    </div>
  );
}

/** The plate in the bottom left corner of his scene (the user's place for it): his level and how far he is to the next. A gold mark once there
 *  is a point to spend. */
export const BADGE = { x: 3, h: 22, foot: 2 };
/** Its top row in a scene of so many rows. */
export const badgeAt = (scene: number): number => scene - BADGE.foot - BADGE.h;
export const BADGE_W = 47;
export function SmithBadge({ scene, w = BADGE_W, xp, free, disabled, onTap }: { scene: number; w?: number; xp: number; free: number; disabled: boolean; onTap: () => void }) {
  const level = smithLevel(xp);
  const goal = smithXpNeed(xp);
  return (
    <Tap className="smith-badge" x={BADGE.x} y={badgeAt(scene)} w={w} h={BADGE.h} disabled={disabled} label={`The smith's talents. Level ${level}${free > 0 ? `, ${free} to spend` : ""}`} onTap={onTap}>
      <PixelCanvas
        w={w} h={BADGE.h} deps={[w, level, xp, free > 0]}
        draw={(g: Ctx) => {
          plate(g, 0, 0, w, BADGE.h - 1, free > 0 ? "x" : "a", free > 0 ? "H" : "d", "K");
          text(g, "Smith", 4, 4, "D", { shadow: "K" });
          text(g, String(level), w - 4, 4, free > 0 ? "F" : "H", { align: "right", shadow: "K" });
          gauge(g, 4, 12, w - (free > 0 ? 16 : 8), goal === null ? 1 : smithXpInto(xp), goal ?? 1, undefined, "1");
          if (free > 0) icon(g, SHEET_MARK.point, w - 10, 12);
        }}
      />
    </Tap>
  );
}
