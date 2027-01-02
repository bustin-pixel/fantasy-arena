// ============================================================================
// Between two waves of Endless: the wave just cleared, the boons on offer, a
// reroll or a rest instead, everything taken so far, and the way out with the
// winnings. The fight is frozen under it. Skipping and retiring
// ask twice.
// ============================================================================

import { useRef, useState } from "react";
import type { BoonOffer, BoonTally } from "@/engine/EndlessController";
import { boonRankLabel, BOONS, boonStackSummary } from "@/data/boons";
import { playSfx } from "@/audio/sfx";
import { button, dither, icon, plate, rect, text, textWidth, wrapText, type ButtonKind } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { capital, LINE, lines, tag } from "@/components/keep/panelArt";
import { Scroll } from "@/components/keep/Overlay";
import { iron } from "@/components/keep/sheetArt";
import { fitted } from "@/components/keep/ui";
import { halo, WAR_MARK } from "./art";
import { BOON_CHIP, BOON_INK, boonChip, boonChipWidth, drawBoonChip, Flow, rowsOf } from "./Flow";
import { useSize } from "./parts";

const NARROW = 184;
const CARD = 118;
const PAD = 9;

interface BoonPickProps {
  wave: number;
  offers: BoonOffer[];
  /** What the next wave brings that is new. */
  ahead: string[];
  boonsPicked: BoonTally[];
  onPick: (index: number) => void;
  /** Rerolls still banked this run (0 disables the button). */
  rerollsLeft: number;
  /** Spend a reroll for a fresh set of offers; stays in the intermission. */
  onReroll: () => void;
  /** Decline the offers for extra healing instead. */
  onSkip: () => void;
  /** Retire the run here — bank the rewards for the waves already cleared. */
  onRetire: () => void;
  /** True at the single intermission after the capstone wave fell. */
  atFinalWaveChoice: boolean;
  /** Bank the run as a completed conquest (capstone only). */
  onFinish: () => void;
  /** Whether this run has spent its one legendary / one mythic pick. Told to the
   *  player explicitly, because otherwise the gold cards simply stop appearing
   *  and that reads as a bug rather than a rule. */
  legendarySlotUsed: boolean;
  mythicSlotUsed: boolean;
}

/** Columns of the panel: the offers beside each other, if the window has the room. */
export const boonsWide = (view: number, n: number): number => (sideBySide(view, n) ? Math.max(NARROW, n * (CARD + 4) - 4 + PAD * 2) : NARROW);
const sideBySide = (view: number, n: number): boolean => view >= n * (CARD + 4) + PAD * 2 + 8 && n > 1;

export function WarBoons(p: BoonPickProps) {
  const { wave, offers, boonsPicked } = p;
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const [infoId, setInfoId] = useState<string | null>(null);
  const [asking, setAsking] = useState<"skip" | "retire" | null>(null);
  const tap = (f: () => void) => () => {
    playSfx("uiTap");
    f();
  };

  // Side by side where they fit, one under the other on a phone.
  const n = Math.max(1, offers.length);
  const beside = sideBySide(view, n);
  const W = boonsWide(view, n);
  const IN = W - PAD * 2;
  const f = new Flow(IN, 8);
  const press = (key: string, x: number, w: number, label: string, kind: ButtonKind, go: () => void, extra: { art?: readonly string[]; off?: boolean; cls?: string } = {}) => (
    <Tap key={key} className={`war-press ${extra.cls ?? ""}`} x={x} y={0} w={w} h={18} label={label} disabled={extra.off} onTap={go}>
      <PixelCanvas
        w={w} h={18} deps={[label, kind, extra.off, w]}
        draw={(g) => {
          button(g, 0, 0, w, 17, "", extra.off ? "off" : kind);
          const { s, face } = fitted(label, w - 8 - (extra.art ? 10 : 0));
          const lw = textWidth(s, face) + (extra.art ? 10 : 0);
          if (extra.art) extra.art.forEach((r, j) => [...r].forEach((c, i) => c !== "." && rect(g, ((w - lw) >> 1) + i, 5 + j, 1, 1, extra.off ? "5" : "D")));
          text(g, s, ((w - lw) >> 1) + (extra.art ? 10 : 0), 5, extra.off ? "5" : kind === "gold" ? "k" : "D", { face, shadow: extra.off || kind === "gold" ? undefined : "k" });
        }}
      />
    </Tap>
  );
  const wide = (label: string, art = false) => textWidth(label) + 16 + (art ? 10 : 0);
  /** Buttons in a row, in the middle; under each other if they don't fit. */
  const buttons = (key: string, list: Parameters<typeof press>[]) => {
    const at = rowsOf(list.map((b) => b[2]), IN, 4);
    f.put((at[at.length - 1].row + 1) * 20, (y) => (
      <Box key={key} x={0} y={y} w={IN} h={(at[at.length - 1].row + 1) * 20}>
        {list.map((b, i) => (
          <Box key={b[0]} x={at[i].x} y={at[i].row * 20} w={b[2]} h={18}>{press(b[0], 0, ...(b.slice(2) as [number, string, ButtonKind, () => void]))}</Box>
        ))}
      </Box>
    ));
  };

  if (p.atFinalWaveChoice) {
    f.draw("crown", 10, [], (g) => icon(g, WAR_MARK.crown, (IN - 9) >> 1, 0));
    f.say("wave", `Wave ${wave} \u2014 the summit`, "H").say("title", "Endless Conquered", "F", { face: "bold" }).gap(2);
    f.say("sub", "A Legendary Reliquary is yours. Bank it now, or press on \u2014 the horde does not stop, and neither does the curve.", "C").gap(3);
    buttons("claim", [["claim", 0, wide("Claim your Reliquary"), "Claim your Reliquary", "gold", () => {
      playSfx("unlockFanfare");
      p.onFinish();
    }]]);
    // Taking any boon below opens the next wave, which is what pressing on means.
    f.say("on", "\u2026or take a boon below and see how far this goes.", "B");
  } else {
    f.say("wave", `Wave ${wave} cleared`, "H").gap(1).say("title", "Choose a Boon", "F", { face: "bold" }).gap(1);
    if (p.ahead.length === 0) f.say("sub", "Your warband recovers between waves.", "B", { face: "narrow" });
    p.ahead.forEach((s, i) => f.say(`ahead${i}`, s, i ? "C" : "E", i ? { face: "narrow" } : {}));
  }
  if (p.legendarySlotUsed) f.gap(2).say("leg", "Legendary claimed \u2014 one per run", BOON_INK.legendary[0], { face: "narrow" });
  if (p.mythicSlotUsed) f.gap(2).say("myth", "Mythic claimed \u2014 one per run", BOON_INK.mythic[0], { face: "narrow" });
  f.gap(5);

  if (offers.length === 0) {
    // Everything caps: an ending, not a fault.
    f.say("none", "Nothing left to learn", "H").gap(1);
    f.say("nonesub", "Your warband has taken every blessing it can hold. From here it is what you have made it \u2014 rest, and go on.", "C").gap(4);
  }
  const cw = beside ? CARD : IN;
  const plans = offers.map((o) => wrapText(o.description, cw - 14));
  const high = 29 + Math.max(...plans.map((l) => l.length), 1) * LINE;
  offers.forEach((o, i) => {
    const h = beside ? high : 29 + plans[i].length * LINE;
    const y = f.y;
    f.out.push(<Offer key={`${o.id}-${i}`} offer={o} text={plans[i]} x={beside ? i * (CARD + 4) : 0} y={y} w={cw} h={h} onTap={() => p.onPick(i)} />);
    if (!beside || i === offers.length - 1) f.gap(h + 4);
  });
  f.gap(2);

  const left = p.rerollsLeft;
  const again: Parameters<typeof press>[] = [["again", 0, wide(`Reroll${left > 0 ? ` (${left})` : ""}`, true), `Reroll${left > 0 ? ` (${left})` : ""}`, "iron", () => {
    playSfx("uiSelect");
    p.onReroll();
  }, { art: WAR_MARK.again, off: left <= 0 }]];
  const rest: Parameters<typeof press>[] = asking === "skip"
    ? [["heal", 0, wide("Skip for healing"), "Skip for healing", "ember", () => {
      setAsking(null);
      p.onSkip();
    }], ["no", 0, wide("Cancel"), "Cancel", "iron", tap(() => setAsking(null))]]
    : [["skip", 0, wide("Skip \u2014 heal instead"), "Skip \u2014 heal instead", "iron", tap(() => setAsking("skip"))]];
  buttons("acts", [...again, ...rest]);

  const info = boonsPicked.find((b) => b.id === infoId);
  if (boonsPicked.length > 0) {
    f.gap(3).say("yours", "Your boons \u2014 tap for details", "B", { face: "narrow" }).gap(2);
    const chips = boonsPicked.map((b) => boonChip(b, true));
    const at = rowsOf(chips.map(boonChipWidth), IN, 3);
    const h = (at[at.length - 1].row + 1) * (BOON_CHIP + 3);
    f.put(h, (y) => (
      <Box key="tally" x={0} y={y} w={IN} h={h}>
        {boonsPicked.map((b, i) => (
          <Tap
            key={b.id} className="war-chip" x={at[i].x} y={at[i].row * (BOON_CHIP + 3)} w={boonChipWidth(chips[i])} h={BOON_CHIP} label={`${chips[i]}: details`} pressed={infoId === b.id}
            onTap={() => {
              playSfx("uiSelect");
              setInfoId((was) => (was === b.id ? null : b.id));
            }}
          >
            <PixelCanvas w={boonChipWidth(chips[i])} h={BOON_CHIP} deps={[chips[i], infoId === b.id]} draw={(g) => drawBoonChip(g, 0, 0, chips[i], b.rarity, infoId === b.id)} />
          </Tap>
        ))}
      </Box>
    ));
    if (info) {
      const [light, dark] = BOON_INK[info.rarity];
      const what = wrapText(BOONS[info.id].description, IN - 14);
      // The next wave's numbers: that is the one this pick opens.
      const sums = boonStackSummary(info.id, info.count).map((s) => wrapText(s, IN - 22));
      const ih = 22 + (what.length + sums.reduce((m, l) => m + l.length, 0)) * LINE;
      f.gap(1).draw("info", ih, [info.id, info.count, wave], (g) => {
        plate(g, 0, 0, IN, ih, "1", light, dark);
        const x = 8 + tag(g, 6, 5, capital(info.rarity), "a", dark, light);
        text(g, info.name, x + 2, 6, "D", { shadow: "K" });
        lines(g, what, 7, 18, "C");
        let y = 18 + what.length * LINE;
        for (const l of sums) {
          rect(g, 7, y + 2, 3, 3, light);
          lines(g, l, 14, y, light);
          y += l.length * LINE;
        }
      }, [info.name, BOONS[info.id].description, ...sums.flat()].join(" "));
    }
  }

  f.rule("rule");
  if (asking === "retire") {
    f.say("ask", "Bank your reward and end the run?", "D").gap(3);
    buttons("sure", [["yes", 0, wide("Retire"), "Retire", "gold", p.onRetire], ["stay", 0, wide("Keep fighting"), "Keep fighting", "iron", tap(() => setAsking(null))]]);
  } else {
    const s = `Retire \u2014 bank ${wave} ${wave === 1 ? "wave" : "waves"} of rewards`;
    buttons("retire", [["retire", 0, Math.min(IN, wide(s)), s, "iron", tap(() => setAsking("retire"))]]);
  }

  const tall = f.y + 5;
  const h = Math.min(rows - 6, tall + 6);
  return (
    <div className="war-cover boon-pick" ref={ref} role="dialog" aria-label="Choose a boon">
      <div className="px-box war-panel" style={boxStyle({ x: (view - W) >> 1, y: (rows - h) >> 1, w: W, h })}>
        <Box className="px-label" x={-2} y={-2} w={W + 4} h={h + 4}>
          <PixelCanvas w={W + 4} h={h + 4} deps={[W, h]} draw={(g) => {
            iron(g, 2, 2, W, h);
            halo(g, 2 + (W >> 1), 20, 74, 26, "e", 6, 46);
          }} />
        </Box>
        <Scroll x={PAD - 3} y={3} w={IN + 9} h={h - 6} tall={tall} bar={1}>
          <Box x={3} y={0} w={IN} h={tall}>{f.out}</Box>
        </Scroll>
      </div>
    </div>
  );
}

/** One boon: its quality and rank, its name, what it does. */
function Offer({ offer: o, text: what, x, y, w, h, onTap }: { offer: BoonOffer; text: string[]; x: number; y: number; w: number; h: number; onTap: () => void }) {
  const [light, dark] = BOON_INK[o.rarity];
  // No rank on those taken once.
  const rank = o.maxRank > 1 ? `${boonRankLabel(o.rank)}/${boonRankLabel(o.maxRank)}` : "";
  return (
    <Tap className="war-press war-boon" x={x} y={y} w={w} h={h + 1} label={`${o.name}, ${o.rarity}${rank ? `, rank ${rank}` : ""}: ${o.description}`} onTap={onTap}>
      <PixelCanvas
        w={w} h={h + 1} deps={[o.id, o.rank, o.rarity, w, h]}
        draw={(g) => {
          rect(g, 1, 1, w - 1, h, "K");
          plate(g, 0, 0, w, h, "b", light, dark);
          rect(g, 2, 2, w - 4, 11, "a");
          dither(g, 2, 2, w - 4, 11, dark, 4);
          rect(g, 2, 13, w - 4, 1, dark);
          text(g, capital(o.rarity), 7, 4, light, { shadow: "K" });
          if (rank) text(g, rank, w - 7, 4, "D", { align: "right", shadow: "K" });
          text(g, o.name, 7, 17, "D", { shadow: "K" });
          lines(g, what, 7, 27, "C");
        }}
      />
    </Tap>
  );
}
