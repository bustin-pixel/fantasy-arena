// ============================================================================
// The Bulletin Board in the pixel look: a board of old planks with every notice
// a sheet of parchment on a nail. Same rules as the hand-drawn sheet
// (components/quests/useQuestBoard); the guides find the pieces by the names
// that sheet gave them.
// ============================================================================

import { memo, useRef } from "react";
import { playSfx } from "@/audio/sfx";
import { ITEM_LINES, makeItemKey } from "@/data/items";
import { sweepEarned } from "@/meta/questCycles";
import type { QuestBoardProps } from "@/components/QuestBoardSheet";
import { TAB_LABEL, useQuestBoard, type BoardTab } from "@/components/quests/useQuestBoard";
import { usePieces } from "@/components/forge/art";
import { cardName } from "@/components/shop/goods";
import { button, dim, icon, ICONS, plate, purseWidth, RARITY_INK, rect, stars, text, textWidth, wrapText, type Ctx } from "@/components/pixel/kit";
import { amount, Box, boxStyle, Purse, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePicture } from "./art";
import { BOARD } from "./atlasSheets";
import { KeepClaim } from "./KeepLoot";
import { Overlay, Scroll } from "./Overlay";
import { boxed, LINE, MARK } from "./panelArt";
import { usePage } from "./parts";
import {
  acceptedSheet, BARE, boardFit, BUTTON_H, contractSheet, FOOT, hang, offerSheet, PAD, RELIC, relicPlan, sagaSheet, spoken, SURE, sweepSheet, TAB_W,
  type Act, type BoardFit, type SheetDef, type SheetPlan,
} from "./questPlan";
import { gauge, inked, paper, SHEET_MARK, stamp, stampWidth } from "./sheetArt";
import { knob } from "./ui";

const TABS: BoardTab[] = ["daily", "weekly", "monthly"];

export function KeepQuests({ onClose }: QuestBoardProps) {
  const b = useQuestBoard();
  const { save, tab, active, offers, weekly, saga, theme, slotsFree, cost, canRefresh, pendingPick, ceremony } = b;
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const fit = boardFit(page);
  const planks = usePicture(fit.wide ? "board_wide" : "board");
  const gold = amount(save.gold);

  const relic = pendingPick ? relicPlan(fit.colAt(fit.per - 1) + fit.sheet - fit.colAt(0)) : null;
  const hung = hang(fit, {
    tab,
    accepted: active.map((q) => acceptedSheet(q, b.confirmAbandon === q.id)),
    offers: offers.map((q) => offerSheet(q, slotsFree)),
    contracts: [
      ...weekly.quests.map((q) => contractSheet(q, weekly.claimed.includes(q.id))),
      sweepSheet(weekly.quests.map((q) => weekly.claimed.includes(q.id)), weekly.sweepClaimed, sweepEarned(weekly)),
    ],
    saga: sagaSheet(saga, theme),
  }, relic ? 6 + relic.h + 8 : 6);

  const act = (def: SheetDef, id: Act["id"]) => {
    if (id === "claim") {
      if (def.id === "sweep") return b.claimSweep();
      if (def.id === "saga") return b.claimStage();
      const mine = active.find((q) => q.id === def.id);
      if (mine) return b.claim(mine);
      const contract = weekly.quests.find((q) => q.id === def.id);
      return contract && b.claimWeekly(contract);
    }
    if (id === "accept") {
      const offer = offers.find((q) => q.id === def.id);
      return offer && b.accept(offer);
    }
    playSfx(id === "yes" ? "uiDeny" : "uiTap");
    b.setConfirmAbandon(id === "abandon" ? def.id : null);
    if (id === "yes") b.abandonQuest(def.id);
  };

  return (
    <Overlay pageRef={pageRef} className="keep-quests" onClose={onClose}>
      <div className="px-box quest-board" role="dialog" aria-label="Quest Board" style={boxStyle(fit)} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={0} y={0} w={fit.w} h={fit.h}>
          <PixelCanvas
            w={fit.w} h={fit.h} deps={[planks]}
            draw={(g) => {
              if (planks) drawPlanks(g, planks, fit);
              text(g, "Bulletin Board", fit.title.x, fit.title.y, "D", { shadow: "w" });
            }}
          />
          <h2 className="px-sr">Bulletin Board</h2>
        </Box>
        <Purse x={fit.purse - purseWidth(gold, "gold")} y={fit.title.y - 2} amount={gold} kind="gold" label={`${gold} gold`} />
        <Tap className="detail-close keep-small" x={fit.close.x} y={fit.close.y} w={15} h={16} label="Close" onTap={onClose}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
        <div className="px-box quest-tabs" role="tablist" aria-label="Quest cadence" style={boxStyle({ ...fit.tabs, w: TAB_W * 3 + 4, h: 18 })}>
          {TABS.map((t, i) => (
            <button
              key={t} type="button" role="tab" aria-selected={tab === t} aria-label={b.tabAlert[t] ? `${TAB_LABEL[t]}, something to claim` : TAB_LABEL[t]}
              className={`px-tap keep-act quest-tab${tab === t ? " active" : ""}`} style={boxStyle({ x: i * (TAB_W + 2), y: 0, w: TAB_W + 1, h: 18 })}
              onClick={() => {
                if (t === tab) return;
                playSfx("uiTap");
                b.setTab(t);
              }}
            >
              <PixelCanvas w={TAB_W + 1} h={18} deps={[t, tab === t, b.tabAlert[t]]} draw={(g) => drawTab(g, TAB_LABEL[t], tab === t, b.tabAlert[t])} />
            </button>
          ))}
        </div>

        <Scroll className="quest-board-body" {...fit.body} tall={hung.tall + 8} from={tab} bar={0}>
          {relic && pendingPick && (
            <Relics
              x={fit.colAt(0) + ((fit.colAt(fit.per - 1) + fit.sheet - fit.colAt(0) - relic.w) >> 1)} y={6} plan={relic} options={pendingPick.options} quality={pendingPick.quality}
              onPick={(line) => {
                playSfx("unlockFanfare");
                b.resolveRelicPick(line);
              }}
            />
          )}
          {hung.heads.map((h) => (
            <Box key={h.id} x={h.x} y={h.y} w={h.w} h={18}>
              <PixelCanvas
                w={h.w} h={18} deps={[h.s, h.note]}
                draw={(g) => {
                  const n = text(g, h.s, 0, 0, "D", { shadow: "K" });
                  if (!h.note) return;
                  const beside = n + 6 + textWidth(h.note) <= h.w;
                  text(g, h.note, beside ? n + 6 : 0, beside ? 0 : LINE, "C", { shadow: "K" });
                }}
              />
              <h3 className="px-sr">{h.s} {h.note}</h3>
              {h.refresh && <Refresh right={h.w} cost={cost} able={canRefresh} onTap={b.refresh} />}
            </Box>
          ))}
          {hung.bare && (
            <Box className="quest-empty" x={hung.bare.x} y={hung.bare.y} w={hung.bare.w} h={40}>
              <PixelCanvas
                w={hung.bare.w} h={40} deps={[]}
                draw={(g) => wrapText(BARE, hung.bare!.w).forEach((l, i) => text(g, l, 0, i * LINE, "C", { shadow: "K" }))}
              />
              <p className="px-sr">{BARE}</p>
            </Box>
          )}
          {hung.sheets.map(({ def, plan, x, y }) => <Sheet key={def.id} def={def} plan={plan} x={x} y={y} onAct={(id) => act(def, id)} />)}
        </Scroll>
        {ceremony && (
          <KeepClaim
            ceremony={ceremony} view={fit.w} rows={fit.h}
            onPhase={(phase) => b.setCeremony((c) => (c ? { ...c, phase } : c))} onDone={() => b.setCeremony(null)}
          />
        )}
      </div>
    </Overlay>
  );
}

/** The board at any height: its foot closes it wherever it ends. */
function drawPlanks(g: Ctx, art: HTMLImageElement, { wide, w, h }: BoardFit): void {
  const all = wide ? BOARD.wide : BOARD.narrow;
  const put = (sy: number, n: number, y: number) => {
    if (w === all.w) return g.drawImage(art, 0, sy, w, n, 0, y, w, n);
    const half = w >> 1;
    g.drawImage(art, 0, sy, half, n, 0, y, half, n);
    g.drawImage(art, all.w - half, sy, half, n, half, y, half, n);
  };
  put(0, h - FOOT, 0);
  put(all.h - FOOT, FOOT, h - FOOT);
}

function drawTab(g: Ctx, label: string, on: boolean, alert: boolean): void {
  const w = TAB_W;
  rect(g, 1, 2, w - 2, 16, "k");
  rect(g, 0, 3, w, 14, "k");
  rect(g, 1, 3, w - 2, 14, on ? "p" : "a");
  rect(g, 1, 3, w - 2, 1, on ? "E" : "c");
  rect(g, 1, 16, w - 2, 1, on ? "o" : "K");
  text(g, label, (w >> 1) + 1, 7, on ? "F" : "C", { align: "center" });
  if (!alert) return;
  rect(g, w - 5, 0, 6, 6, "k");
  rect(g, w - 4, 1, 4, 4, "Q");
  rect(g, w - 4, 1, 1, 1, "F");
}

function Refresh({ right, cost, able, onTap }: { right: number; cost: number; able: boolean; onTap: () => void }) {
  const [label, coins] = cost > 0 ? ["REFRESH", amount(cost)] : ["REFRESH (FREE)", undefined];
  const w = textWidth(label, "bold") + 12 + (coins ? 16 + textWidth(coins, "bold") : 0);
  return (
    <Tap
      className="quest-btn refresh keep-act" x={right - w} y={-4} w={w} h={16} disabled={!able} title="Replace the pinned notices"
      label={`Refresh the notices, ${cost > 0 ? `${cost} gold` : "free"}`} onTap={onTap}
    >
      <PixelCanvas w={w} h={16} deps={[label, coins, able]} draw={(g) => button(g, 0, 0, w, BUTTON_H, label, able ? "iron" : "off", coins)} />
    </Tap>
  );
}

interface SheetProps {
  def: SheetDef;
  plan: SheetPlan;
  x: number;
  y: number;
  onAct: (id: Act["id"]) => void;
}
function Sheet({ def, plan, x, y, onAct }: SheetProps) {
  return (
    <div className={`px-box ${def.className}`} role="group" aria-label={def.title} style={boxStyle({ x, y, w: plan.w, h: plan.h })}>
      <Face json={JSON.stringify([def, plan])} w={plan.w} h={plan.h} />
      <p className="px-sr">{spoken(def)}</p>
      {plan.acts.map((a) => (
        <Tap
          key={a.id} className={`${a.className} keep-act`} x={a.x} y={plan.at.act} w={a.w} h={BUTTON_H + 1} disabled={a.disabled}
          label={a.id === "yes" || a.id === "no" ? `${SURE.words} ${a.label}` : `${a.label}: ${def.title}`} onTap={() => onAct(a.id)}
        >
          <PixelCanvas w={a.w} h={BUTTON_H + 1} deps={[a.label, a.kind]} draw={(g) => button(g, 0, 0, a.w, BUTTON_H, a.label, a.kind)} />
        </Tap>
      ))}
    </div>
  );
}
/** Drawn again only when what it says changes. */
const Face = memo(function Face({ json, w, h }: { json: string; w: number; h: number }) {
  return (
    <Box className="px-label" x={-1} y={-2} w={w + 4} h={h + 5}>
      <PixelCanvas
        w={w + 4} h={h + 5} deps={[json]}
        draw={(g) => {
          const [def, plan] = JSON.parse(json) as [SheetDef, SheetPlan];
          g.save();
          g.translate(1, 2);
          drawSheet(g, def, plan);
          g.restore();
        }}
      />
    </Box>
  );
});

const PAY_ART = { gold: ICONS.gold, gem: ICONS.gem, chest: SHEET_MARK.chest } as const;
const PAY_UP = { gold: 1, gem: 1, chest: 0 } as const;
function drawSheet(g: Ctx, q: SheetDef, p: SheetPlan): void {
  const { w, h, at } = p;
  const max = w - PAD * 2;
  paper(g, 0, 0, w, h, q.seed, q.lit ? "H" : "k");
  inked(g, p.title, PAD, at.title, "p");
  if (q.stamp) stamp(g, w - PAD - stampWidth(q.stamp[0]) + 2, 4, ...q.stamp);
  q.dots?.forEach((d, i, all) => {
    const x = w - PAD - (all.length - i) * 8;
    rect(g, x, 6, 6, 6, "k");
    rect(g, x + 1, 7, 4, 4, d === 2 ? "l" : d === 1 ? "E" : "B");
  });
  inked(g, p.lore, PAD, at.lore, "y");
  inked(g, p.ask, PAD, at.ask);
  inked(g, p.where, PAD, at.where, "y");
  if (q.count) {
    const [n, goal] = q.count;
    const s = `${amount(Math.min(n, goal))} / ${amount(goal)}`;
    gauge(g, PAD, at.count + 1, max - textWidth(s) - 5, n, goal, n >= goal ? ["J", "l", "L"] : undefined);
    text(g, s, w - PAD, at.count + 1, "k", { align: "right" });
  }
  q.pips?.forEach((on, i) => {
    rect(g, PAD + i * 11, at.pips, 8, 8, "k");
    rect(g, PAD + 1 + i * 11, at.pips + 1, 6, 6, on ? "l" : "B");
    rect(g, PAD + 1 + i * 11, at.pips + 1, 6, 1, on ? "D" : "C");
  });
  for (const { kind, x, s } of p.pay) {
    icon(g, PAY_ART[kind], x, at.pay - PAY_UP[kind]);
    text(g, s, x + 12, at.pay, "k");
  }
  if (p.question) text(g, SURE.words, p.question.x, p.question.y, "p");
  if (q.faded) dim(g, 0, 0, w, h, 0.5, 0.5);
}

interface RelicsProps {
  x: number;
  y: number;
  plan: ReturnType<typeof relicPlan>;
  options: readonly string[];
  quality: Parameters<typeof makeItemKey>[1];
  onPick: (line: string) => void;
}
/** A relic already won, waiting for its owner to choose: first on every tab. */
function Relics({ x, y, plan, options, quality, onPick }: RelicsProps) {
  const pieces = usePieces();
  const { w, h, tile } = plan;
  return (
    <div className="px-box quest-card saga" role="group" aria-label={RELIC.title} style={boxStyle({ x, y, w, h })}>
      <Box className="px-label" x={-1} y={-2} w={w + 4} h={h + 5}>
        <PixelCanvas
          w={w + 4} h={h + 5} deps={[]}
          draw={(g) => {
            paper(g, 1, 2, w, h, 53, "H");
            text(g, RELIC.title, 1 + PAD, 8, "p");
            inked(g, plan.ask, 1 + PAD, 8 + LINE + 2);
          }}
        />
        <p className="px-sr">{RELIC.title}. {RELIC.ask}</p>
      </Box>
      {options.map((line, i) => {
        const name = ITEM_LINES[line]?.name ?? line;
        return (
          <Tap key={line} className="relic-pick" {...plan.at(i)} {...tile} label={`${name}, ${quality}, 1 star`} onTap={() => onPick(line)}>
            <PixelCanvas
              w={tile.w} h={tile.h} deps={[pieces, line, quality]}
              draw={(g) => {
                const cx = tile.w >> 1;
                plate(g, 0, 0, tile.w, tile.h, "w", "z", "K");
                boxed(g, pieces, makeItemKey(line, quality, 1), cx - 20, 3, 40, 40, 34, "small");
                stars(g, cx, 36, 1);
                const n = cardName(name, tile.w - 3);
                n.lines.forEach((l, j) => text(g, l, cx + 1, (n.lines.length > 1 ? 46 : 50) + j * LINE, RARITY_INK[quality].c, { face: n.face, align: "center", shadow: "K" }));
                text(g, quality, cx + 1, 65, "B", { face: "narrow", align: "center", shadow: "K" });
              }}
            />
          </Tap>
        );
      })}
    </div>
  );
}
