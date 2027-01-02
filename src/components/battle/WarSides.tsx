// ============================================================================
// On a computer the arena takes the whole height, and what stands over and
// under it elsewhere hangs at its sides, where the dungeon goes on but nobody
// walks: the clock, the counts and the way out on the left with the party under
// them (WarParty), the reserves on the right, and in Endless what the boons of
// the run come to, all together (BoonBox). fit.ts says which windows have the
// room (sidesOf) and where they hang.
// ============================================================================

import { useMemo } from "react";
import type { BattleMode, BattleUiState, HandCard } from "@/hooks/useBattleEngine";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import type { BoonSum } from "@/engine/BoonSums";
import { dot, rect, text, textWidth, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { iron } from "@/components/keep/sheetArt";
import { cast, GOLD, greatWidth } from "./art";
import { Leave, Sound } from "./controls";
import { SIDE_W, sideHand, SLIM_H, type Sides } from "./fit";
import type { Party } from "./party";
import { timeOf } from "./WarBar";
import { boonsWide } from "./WarBoons";
import { WarParty } from "./WarParty";
import { Plate } from "./WarTray";

/** Rows of chain a panel hangs on. */
export const CHAIN = 9;
export const SCORE_H = 63;
/** Rows over the first of the reserves. */
export const RESERVES_HEAD = 29;
export const PLATE_ROWS = SLIM_H + 3;

/** What an Endless run's boons have built up, one under the other here (WarHud). */
export const ENGINE_STEP = 16;
export const enginesOf = (ui: BattleUiState): number[] => [ui.momentumStacks, ui.rhythmBonus].filter((n) => n != null);

/** Rows of a line in the boons' box, of a heading, and over the first of them. */
const [SUM, SUM_HEAD, SUM_TOP] = [10, 13, 18];
/** Columns left free at either side of its lines. */
export const SUM_AIR = 6;
export const sumRows = (sums: readonly BoonSum[]): number => SUM_TOP + sums.length * SUM + new Set(sums.map((s) => s.group)).size * SUM_HEAD + 3;
/** Where it hangs, in columns: at the reserves' place, and while a boon is picked clear of the cards. `over`: it stands
 *  in full light there; where there is no room beside the cards it stays under them, in the dark with the rest. */
export function sumsAt(sides: Sides, offers: number): { x: number; over: boolean } {
  const view = sides.left + sides.right + SIDE_W;
  const clear = Math.max(sides.right, ((view + boonsWide(view, offers)) >> 1) + 4);
  const over = offers > 0 && clear + SIDE_W + 2 <= view;
  return { x: over ? clear : sides.right, over };
}

interface Props {
  ui: BattleUiState;
  mode: BattleMode;
  sides: Sides;
  /** Rows of the whole window. */
  rows: number;
  partyNow: () => Party;
  /** A treasure room has nobody to place. */
  hand: HandCard[];
  onSelect: (index: number) => void;
  onExit: () => void;
  /** At the fire: a unit's box opens its Info. */
  onOpenUnit?: (defId: string) => void;
}
export function WarSides({ ui, mode, sides, rows, partyNow, hand, onSelect, onExit, onOpenUnit }: Props) {
  const ids = useMemo(() => ui.party.split(",").filter(Boolean), [ui.party]);
  // Under what the Endless boons have built up, and over the commander's spell.
  const engines = mode === "endless" && ui.phase === "battle" ? enginesOf(ui).length : 0;
  const under = CHAIN + SCORE_H + 1 + (engines ? engines * ENGINE_STEP + 4 : 0);
  const foot = ui.commanderSpell ? 32 : 4;
  // The boons' box hangs under the reserves, if anybody still waits there, and over the speeds.
  const waits = hand.length ? CHAIN + RESERVES_HEAD + hand.length * PLATE_ROWS + 6 : 0;
  return (
    <>
      <Score ui={ui} mode={mode} x={sides.left} onExit={onExit} />
      {ids.length > 0 && <WarParty ids={ids} now={partyNow} x={sides.left} y={under} room={rows - under - foot} onOpen={onOpenUnit} />}
      {hand.length > 0 && <Reserves ui={ui} x={sides.right} hand={hand} onSelect={onSelect} />}
      {ui.phase === "battle" && ui.boonSums.length > 0 && <BoonBox sums={ui.boonSums} {...sumsAt(sides, ui.intermission?.offers.length ?? 0)} y={waits} room={rows - waits - 32} />}
    </>
  );
}

/** An iron panel on two chains. It keeps taps from the field behind it. */
function hung(g: Ctx, h: number): void {
  for (const x of [14, SIDE_W - 11]) {
    for (let y = 0; y < CHAIN; y++) {
      const link = y % 4;
      rect(g, x - 2, y, 5, 1, "k");
      if (link === 3) dot(g, x, y, "5");
      else if (link === 1) for (const i of [-1, 1]) dot(g, x + i, y, i < 0 ? "5" : "3");
      else rect(g, x - 1, y, 3, 1, "4");
    }
  }
  iron(g, 1, CHAIN + 1, SIDE_W, h);
}

function Score({ ui, mode, x, onExit }: { ui: BattleUiState; mode: BattleMode; x: number; onExit: () => void }) {
  const now = timeOf(ui, mode);
  const great = greatWidth(now, 1) <= SIDE_W - 54;
  const sides = [
    { s: "Enemy", n: ui.enemyActive, ink: "f" },
    { s: "You", n: ui.playerActive, ink: "l" },
  ] as const;
  return (
    <div className="px-box war-side war-score" style={boxStyle({ x: x - 1, y: 0, w: SIDE_W + 2, h: CHAIN + SCORE_H + 2 })}>
      <Box className="px-label" x={0} y={0} w={SIDE_W + 2} h={CHAIN + SCORE_H + 2}>
        <PixelCanvas
          w={SIDE_W + 2} h={CHAIN + SCORE_H + 2} deps={[now, ui.enemyActive, ui.playerActive]}
          draw={(g) => {
            hung(g, SCORE_H);
            const [mid, top] = [(SIDE_W + 2) >> 1, CHAIN + 1];
            if (great) cast(g, now, mid, top + 8, 1, GOLD);
            else text(g, now, mid, top + 12, "H", { face: "bold", align: "center", shadow: "k" });
            sides.forEach(({ s, n, ink }, i) => {
              const y = top + 28 + i * 15;
              rect(g, 8, y, SIDE_W - 14, 14, "k");
              rect(g, 9, y + 1, SIDE_W - 16, 12, "1");
              rect(g, 9, y + 1, SIDE_W - 16, 1, "K");
              rect(g, 9, y + 12, SIDE_W - 16, 1, "c");
              text(g, s, 14, y + 4, ink, { shadow: "K" });
              text(g, String(n), SIDE_W - 12, y + 4, ink, { face: "bold", align: "right", shadow: "K" });
            });
          }}
        />
        <span className="px-sr">{`Enemy ${ui.enemyActive}, ${now}, You ${ui.playerActive}`}</span>
      </Box>
      <Leave x={8} y={CHAIN + 7} onExit={onExit} />
      <Sound x={SIDE_W - 23} y={CHAIN + 7} />
    </div>
  );
}

/** What the run's boons come to. While the next one is picked it stands in full light beside the cards. */
function BoonBox({ sums, x, y, room, over }: { sums: BoonSum[]; x: number; y: number; room: number; over: boolean }) {
  const h = CHAIN + sumRows(sums) + 2;
  const w = SIDE_W + 2;
  // On a low window all of it is a little smaller.
  const times = Math.min(1, room / h);
  return (
    <div className={`px-box px-label war-side war-sums${over ? " over" : ""}`} style={boxStyle({ x: x - 1 + ((w * (1 - times)) >> 1), y, w: w * times, h: h * times })}>
      <PixelCanvas
        w={w} h={h} deps={[sums.map((s) => s.label + s.value).join()]}
        draw={(g) => {
          hung(g, h - CHAIN - 2);
          let at = CHAIN + 7;
          text(g, "Your boons", w >> 1, at, "H", { align: "center", shadow: "K" });
          at += SUM_TOP - 6;
          sums.forEach((s, i) => {
            if (s.group !== sums[i - 1]?.group) {
              rect(g, SUM_AIR, at + 1, w - SUM_AIR * 2, 1, "k");
              rect(g, SUM_AIR, at + 2, w - SUM_AIR * 2, 1, "c");
              text(g, s.group, SUM_AIR + 1, at + 4, "D", { face: "narrow", shadow: "K" });
              at += SUM_HEAD;
            }
            text(g, s.label, SUM_AIR + 1, at, "C", { shadow: "K" });
            text(g, s.value, w - SUM_AIR - 1, at, "l", { align: "right", shadow: "K" });
            at += SUM;
          });
        }}
      />
      <span className="px-sr">{`Your boons. ${sums.map((s) => `${s.label} ${s.value}`).join(", ")}`}</span>
    </div>
  );
}

function Reserves({ ui, x, hand, onSelect }: { ui: BattleUiState; x: number; hand: HandCard[]; onSelect: (index: number) => void }) {
  const epoch = useSpriteEpoch();
  const h = RESERVES_HEAD + hand.length * PLATE_ROWS + 4;
  const placing = ui.phase === "deployment" && ui.canDeploy && ui.playerNext != null;
  const left = placing ? ui.deploySecLeft : null;
  const time = left != null ? `${left}s` : "";
  const say = placing ? ["Tap your", "zone to deploy"] : ["Reserves"];
  const { w, face } = sideHand(hand.map((c) => c.defId));
  return (
    <div className="px-box war-side war-reserves" style={boxStyle({ x: x - 1, y: 0, w: SIDE_W + 2, h: CHAIN + h + 2 })}>
      <Box className="px-label deploy-orders" x={0} y={0} w={SIDE_W + 2} h={CHAIN + h + 2}>
        <PixelCanvas
          w={SIDE_W + 2} h={CHAIN + h + 2} deps={[h, say.join(), time]}
          draw={(g) => {
            hung(g, h);
            const top = CHAIN + 1;
            const mid = (SIDE_W + 2) >> 1;
            if (placing) say.forEach((s, i) => text(g, s, 9, top + 7 + i * 10, "D", { shadow: "K" }));
            else text(g, say[0], mid, top + 11, "C", { align: "center", shadow: "K" });
            if (!time) return;
            const hot = left! <= 5;
            const tw = textWidth(time) + 8;
            rect(g, SIDE_W - 7 - tw, top + 5, tw, 11, "k");
            rect(g, SIDE_W - 6 - tw, top + 6, tw - 2, 9, hot ? "o" : "1");
            rect(g, SIDE_W - 6 - tw, top + 6, tw - 2, 1, hot ? "f" : "3");
            text(g, time, SIDE_W - 7 - (tw >> 1), top + 7, hot ? "E" : "H", { align: "center", shadow: "K" });
          }}
        />
        <span className="px-sr">{say.join(" ")}</span>
      </Box>
      {hand.map((c, i) => (
        <Plate
          key={c.index} card={c} x={(SIDE_W + 2 - w) >> 1} y={CHAIN + RESERVES_HEAD + i * PLATE_ROWS} w={w} h={SLIM_H + 4} face={face} canDeploy={ui.canDeploy} epoch={epoch}
          onTap={() => onSelect(c.index)}
        />
      ))}
    </div>
  );
}
