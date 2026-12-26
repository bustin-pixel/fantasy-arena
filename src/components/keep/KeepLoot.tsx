// ============================================================================
// A reward claimed in the pixel look: the chest to tap, then what was in it.
// Everything here was granted before the chest was shown, so closing it early
// loses nothing. Same words as components/ChestLoot.
// ============================================================================

import { useContext } from "react";
import type { ChestContent } from "@/meta/rewards";
import { ITEM_LINES, makeItemKey, type ItemKey } from "@/data/items";
import type { Rarity } from "@/types";
import { getUnitDef } from "@/data/units";
import { useCountUp } from "@/hooks/useCountUp";
import { CHEST_CELL } from "@/assets/chestPixels";
import { ChestSprite } from "@/components/ChestSprite";
import { usePieces } from "@/components/forge/art";
import { icon, ICONS, RARITY_INK, stars, text, textWidth, wrapText } from "@/components/pixel/kit";
import { Box, boxStyle } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import type { Ceremony } from "@/components/quests/useQuestBoard";
import { CHEST_LABEL } from "@/components/RewardPanel";
import { cardName } from "@/components/shop/goods";
import { boxed, LINE } from "./panelArt";
import { KeepScale } from "./parts";
import { iron } from "./sheetArt";

const W = 172;
const TILE = { w: 52, h: 66 };

export interface LootPlan {
  items: { key: ItemKey; x: number; y: number }[];
  /** Lines of words, centred. */
  said: { s: string; ink: Rarity | "note" | "shards"; y: number }[];
  gold: { n: number; y: number } | null;
  h: number;
}
/** What was in it, set out in `width` columns from row `y` down. */
export function lootPlan(contents: readonly ChestContent[], extraGold: number, y: number, width = W): LootPlan {
  const items = contents.flatMap((c) => (c.kind === "item" ? [makeItemKey(c.lineId, c.quality, 1)] : []));
  const per = Math.max(1, Math.min(3, items.length, Math.floor((width + 3) / (TILE.w + 3))));
  const x0 = (width - per * TILE.w - (per - 1) * 3) >> 1;
  const plan: LootPlan = { items: items.map((key, i) => ({ key, x: x0 + (i % per) * (TILE.w + 3), y: y + Math.floor(i / per) * (TILE.h + 3) })), said: [], gold: null, h: 0 };
  y += Math.ceil(items.length / per) * (TILE.h + 3);
  const say = (s: string, ink: LootPlan["said"][number]["ink"]) => {
    for (const l of wrapText(s, width - (width === W ? 16 : 4))) {
      plan.said.push({ s: l, ink, y });
      y += LINE;
    }
  };
  for (const c of contents) {
    if (c.kind === "item_choice") {
      say("A relic of your choosing", c.quality);
      say("waiting on the quest board", "note");
      y += 3;
    }
    if (c.kind === "unit") {
      const u = getUnitDef(c.unitId);
      say(`${u.name} unlocked!`, u.rarity);
      y += 3;
    }
    if (c.kind === "duplicate") {
      const u = getUnitDef(c.unitId);
      say(u.name, u.rarity);
      say("owned \u2014 traded for gold", "note");
      y += 3;
    }
  }
  // One sum of gold, wherever it came from.
  const gold = contents.reduce((n, c) => n + (c.kind === "gold" ? c.amount : c.kind === "duplicate" ? c.gold : 0), extraGold);
  if (gold > 0) {
    plan.gold = { n: gold, y };
    y += 12;
  }
  const shards = contents.reduce((n, c) => n + (c.kind === "shards" ? c.amount : 0), 0);
  if (shards > 0) say(`+${shards} Soul Shards`, "shards");
  plan.h = y;
  return plan;
}

interface Props {
  ceremony: Ceremony;
  /** The page it covers. */
  view: number;
  rows: number;
  onPhase: (phase: Ceremony["phase"]) => void;
  onDone: () => void;
}
/** Over the board itself, in its own pixels. */
export function KeepClaim({ ceremony: { title, gold, chestTier, contents, phase }, view, rows, onPhase, onDone }: Props) {
  const k = useContext(KeepScale);
  const T = wrapText(title, W - 16);
  const top = 10 + T.length * LINE + 5;
  const loot = lootPlan(contents, gold, top);
  const h = Math.min(rows - 8, Math.max(134, loot.h + 18));
  const label = `${phase === "closed" ? "Open " : ""}${CHEST_LABEL[chestTier]}`;
  return (
    <div className="px-box quest-ceremony keep-claim" style={boxStyle({ x: 0, y: 0, w: view, h: rows })} onClick={() => phase !== "opening" && onDone()}>
      <div
        className="px-box quest-ceremony-inner" style={boxStyle({ x: (view - W) >> 1, y: (rows - h) >> 1, w: W, h })}
        onClick={(e) => {
          // Once the loot is up a tap anywhere is done with it; until then the
          // tap belongs to the chest.
          e.stopPropagation();
          if (phase === "open") onDone();
        }}
      >
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[title, phase === "open", h]}
            draw={(g) => {
              iron(g, 1, 1, W, h);
              T.forEach((l, i) => text(g, l, (W >> 1) + 1, 11 + i * LINE, "F", { align: "center", shadow: "K" }));
              if (phase === "open") text(g, "tap to continue", (W >> 1) + 1, h - 12, "B", { align: "center", shadow: "K" });
            }}
          />
          <h3 className="px-sr">{title}</h3>
        </Box>
        {phase !== "open" ? (
          <button
            type="button" className={`px-tap reward-chest${phase === "closed" ? "" : " opened"}`} aria-label={`Open ${CHEST_LABEL[chestTier]}`}
            style={boxStyle({ x: 20, y: top, w: W - 40, h: h - top - 8 })} onClick={() => phase === "closed" && onPhase("opening")}
          >
            <span className="keep-chest"><ChestSprite tier={chestTier} opening={phase !== "closed"} width={CHEST_CELL * k} onOpened={() => onPhase("open")} /></span>
            <Box x={0} y={h - top - 21} w={W - 40} h={LINE}>
              <PixelCanvas w={W - 40} h={LINE} deps={[label]} draw={(g) => text(g, label, (W - 40) >> 1, 0, "D", { align: "center", shadow: "K" })} />
            </Box>
          </button>
        ) : <Loot plan={loot} w={W} h={h - 14} />}
      </div>
    </div>
  );
}

const SAID_INK = { note: "B", shards: "t" } as const;
/** `bare`: over the arena itself, so every word is ringed in black. */
export function Loot({ plan, w, h, bare = false }: { plan: LootPlan; w: number; h: number; bare?: boolean }) {
  const pieces = usePieces();
  const shown = useCountUp(plan.gold?.n ?? 0, true);
  const said = [
    ...plan.items.map(({ key }) => ITEM_LINES[key.split(":")[0]]?.name ?? key),
    ...plan.said.map((l) => l.s), plan.gold ? `${plan.gold.n} gold` : "",
  ].filter(Boolean).join(". ");
  return (
    <div className="px-box chest-loot keep-loot" style={boxStyle({ x: 0, y: 0, w, h })}>
      <PixelCanvas
        w={w} h={h} deps={[plan.h, said, pieces, shown]}
        draw={(g) => {
          const ring = bare ? ({ outline: "k" } as const) : ({ shadow: "K" } as const);
          for (const { key, x, y } of plan.items) {
            const [line, quality] = key.split(":") as [string, Rarity];
            boxed(g, pieces, key, x + 6, y, 40, 42, 36, "small");
            stars(g, x + 26, y + 36, 1);
            const n = cardName(ITEM_LINES[line]?.name ?? line, TILE.w);
            n.lines.forEach((l, i) => text(g, l, x + 26, y + 46 + i * LINE, RARITY_INK[quality].c, { face: n.face, align: "center", ...ring }));
          }
          for (const { s, ink, y } of plan.said) text(g, s, w >> 1, y, ink === "note" && bare ? "D" : ink === "note" || ink === "shards" ? SAID_INK[ink] : RARITY_INK[ink].c, { align: "center", ...ring });
          if (!plan.gold) return;
          const s = `+${shown.toLocaleString("en-US")} gold`;
          const x = (w - 12 - textWidth(`+${plan.gold.n.toLocaleString("en-US")} gold`)) >> 1;
          icon(g, ICONS.gold, x, plan.gold.y - 1);
          text(g, s, x + 12, plan.gold.y, "F", ring);
        }}
      />
      <p className="px-sr">{said}</p>
    </div>
  );
}
