// ============================================================================
// What stands over the field while a fight is set up and fought: the countdown,
// the bands that announce a wave, a boss or a rare foe, what the Endless engine
// boons have built up, the word on whom to place next, the speeds and the
// commander's spell. Only the buttons take taps; the rest lets them through.
// ============================================================================

import { useRef } from "react";
import type { BattleMode, BattleUiState } from "@/hooks/useBattleEngine";
import { wornRarity } from "@/assets/wardrobe";
import { getUnitDef } from "@/data/units";
import { useCountdownSound } from "@/hooks/useCountdownSound";
import { button, icon, rect, RARITY_INK, text, textWidth, wrapText } from "@/components/pixel/kit";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { SHEET_MARK } from "@/components/keep/sheetArt";
import { band, cast, EMBER, GOLD, greatWidth, slab } from "./art";
import { Regroup, REGROUP_W, Speeds, SPEEDS_W, Spell, spellWidth } from "./controls";
import { SIDE_W, WAR_W, type Sides } from "./fit";
import { CHAIN, ENGINE_STEP, SCORE_H } from "./WarSides";
import { useSize } from "./parts";

interface Props {
  ui: BattleUiState;
  mode: BattleMode;
  /** On a computer, where the panels at the arena's sides hang (WarSides). */
  sides: Sides | null;
  speed: number;
  /** Whether 2.5x may be used here; if not, a tap on it is `onSpeedShut`. */
  fast: boolean;
  onSpeed: (s: number) => void;
  onSpeedShut: () => void;
  onRegroup: () => void;
  onCastSpell: () => void;
}

export function WarHud({ ui, mode, sides, speed, fast, onSpeed, onSpeedShut, onRegroup, onCastSpell }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const quiet = useCountdownSound(ui.startCountdownSec);
  const mid = (view - WAR_W) >> 1;
  const next = ui.phase === "deployment" && ui.canDeploy && ui.playerNext ? getUnitDef(ui.playerNext) : null;
  const spell = ui.commanderSpell;
  // The row of buttons along the bottom.
  const foot = rows - (sides ? 28 : 22);
  return (
    <div className="war-hud" ref={ref}>
      {ui.phase === "deployment" && ui.startCountdownSec != null && <Count n={ui.startCountdownSec} mid={view >> 1} y={Math.round(rows * 0.36)} />}
      {mode === "endless" && ui.phase === "battle" && <Engines momentum={ui.momentumStacks} rhythm={ui.rhythmBonus} view={view} sides={sides} />}
      {ui.race && <Race {...ui.race} view={view} />}
      {/* (The Chained Giant roars while his is up: under the band, and not over his face.) */}
      {ui.phase === "battle" && ui.banner && <Banner {...ui.banner} view={view} y={Math.round(rows * (ui.banner.quiet || ui.banner.low ? 0.66 : 0.3))} />}

      {ui.phase === "deployment" && ui.canRegroup && (
        <Regroup
          x={sides ? sides.right + ((SIDE_W - REGROUP_W) >> 1) : (view - REGROUP_W) >> 1} y={foot - (next && !sides ? 24 : 0)}
          onTap={() => {
            quiet();
            onRegroup();
          }}
        />
      )}
      {next && !sides && <Orders name={next.name} rarity={wornRarity(next.id)} left={ui.deploySecLeft} x={mid + 3} y={rows - 24} />}

      {/* PVP runs at the server's own pace. */}
      {ui.phase === "battle" && mode !== "pvp" && <Speeds x={sides ? sides.right + ((SIDE_W - SPEEDS_W) >> 1) : mid + WAR_W - 3 - SPEEDS_W} y={foot} speed={speed} fast={fast} onSpeed={onSpeed} onShut={onSpeedShut} />}
      {ui.phase === "battle" && spell && <Spell x={sides ? sides.left + ((SIDE_W - spellWidth(spell.spell)) >> 1) : mid + 3} y={foot} spell={spell} onCast={onCastSpell} />}
    </div>
  );
}

const COUNT_W = 170;
function Count({ n, mid, y }: { n: number; mid: number; y: number }) {
  const s = n > 0 ? String(n) : "FIGHT!";
  return (
    <Box key={s} className="px-label war-count" x={mid - (COUNT_W >> 1)} y={y} w={COUNT_W} h={52}>
      <PixelCanvas
        w={COUNT_W} h={52} deps={[s]}
        draw={(g) => {
          cast(g, s, COUNT_W >> 1, 3, 2, n > 0 ? GOLD : EMBER);
          text(g, "Battle starts", COUNT_W >> 1, 40, "D", { align: "center", outline: "k" });
        }}
      />
      <span className="px-sr" role="status">{n > 0 ? `Battle starts in ${n}` : "Fight!"}</span>
    </Box>
  );
}

/** What Momentum and Rhythm have built up, so their climb is seen. */
function Engines({ momentum, rhythm, view, sides }: { momentum: number | null; rhythm: number | null; view: number; sides: Sides | null }) {
  const said = [
    momentum != null ? ({ s: `Momentum \u00d7${momentum}`, edge: "f", ink: "E" } as const) : null,
    rhythm != null ? ({ s: `Rhythm +${Math.round(rhythm * 100)}%`, edge: "U", ink: "t" } as const) : null,
  ].filter((c) => c !== null);
  if (said.length === 0) return null;
  const wide = said.map((c) => textWidth(c.s) + 10);
  // Side by side over the field; at its side, one under the other.
  const w = sides ? SIDE_W : wide.reduce((n, v) => n + v + 3, -3);
  const h = sides ? said.length * ENGINE_STEP - 3 : 13;
  return (
    <Box className="px-label" x={sides ? sides.left : (view - w) >> 1} y={sides ? CHAIN + SCORE_H + 7 : 4} w={w} h={h}>
      <PixelCanvas
        w={w} h={h} deps={said.map((c) => c.s)}
        draw={(g) => {
          let x = 0;
          said.forEach((c, i) => {
            g.save();
            if (sides) g.translate((w - wide[i]) >> 1, i * ENGINE_STEP);
            else g.translate(x, 0);
            slab(g, wide[i], 13, c.edge);
            text(g, c.s, 5, 3, c.ink, { shadow: "K" });
            g.restore();
            x += wide[i] + 3;
          });
        }}
      />
      <span className="px-sr">{said.map((c) => c.s).join(", ")}</span>
    </Box>
  );
}

/** The Orc's contest: so many for the warband, so many for him. */
const RACE_H = 21;
function Race({ ours, his, view }: { ours: number; his: number; view: number }) {
  const [you, him] = ["You", "Orc"];
  // (Room for two figures on either side, so that nothing moves as they climb.)
  const side = 47;
  const w = side * 2 + 21;
  return (
    <Box className="px-label" x={(view - w) >> 1} y={4} w={w} h={RACE_H}>
      <PixelCanvas
        w={w} h={RACE_H} deps={[ours, his]}
        draw={(g) => {
          slab(g, w, RACE_H, "c", "a");
          icon(g, SHEET_MARK.skull, (w - SHEET_MARK.skull[0].length) >> 1, (RACE_H - SHEET_MARK.skull.length) >> 1);
          text(g, you, 7, 7, "l", { shadow: "K" });
          text(g, String(ours), side - 3, 7, "l", { face: "bold", align: "right", shadow: "K" });
          text(g, String(his), w - side + 3, 7, "f", { face: "bold", shadow: "K" });
          text(g, him, w - 7, 7, "f", { align: "right", shadow: "K" });
        }}
      />
      <span className="px-sr" role="status">{`Kills. ${you}: ${ours}, ${him}: ${his}`}</span>
    </Box>
  );
}

const BAND = {
  boss: { edge: "Q", line: "o", metal: ["E", "f", "Q"] },
  rare: { edge: "H", line: "h", metal: GOLD },
  wave: { edge: "d", line: "b", metal: GOLD },
} as const;
function Banner({ kind, name, says, news, view, y }: { kind: "boss" | "rare" | "wave"; name: string; says?: string; news?: string; view: number; y: number }) {
  const { edge, line, metal } = BAND[kind];
  const w = Math.min(view, 300);
  const big = kind === "boss" ? "BOSS INCOMING" : name;
  const small = kind === "boss" ? name : kind === "wave" ? news ?? "The horde advances" : "A rare foe stirs";
  // Great letters if they fit, else the plain bold ones.
  const times = greatWidth(big, 1) <= w - 24 ? 1 : 0;
  const bw = greatWidth(big, times);
  const skulls = kind === "boss" && bw <= w - 52;
  const words = says ? wrapText(`"${says}"`, w - 24) : [];
  const h = 44 + (words.length ? words.length * 9 + 2 : 0);
  return (
    <div className="war-banner" role="alert">
      <Box className="px-label" x={(view - w) >> 1} y={y} w={w} h={h}>
        <PixelCanvas w={w} h={h} deps={[kind, h]} draw={(g) => band(g, w, h, edge, line)} />
      </Box>
      <Box className="px-label war-blink" x={(view - w) >> 1} y={y} w={w} h={29}>
        <PixelCanvas
          w={w} h={29} deps={[big, kind]}
          draw={(g) => {
            cast(g, big, w >> 1, times ? 9 : 13, times, metal);
            if (!skulls) return;
            icon(g, SHEET_MARK.skull, (w >> 1) - (bw >> 1) - 15, 13);
            icon(g, SHEET_MARK.skull, (w >> 1) + (bw >> 1) + 8, 13);
          }}
        />
      </Box>
      <Box className="px-label" x={(view - w) >> 1} y={y + 28} w={w} h={10}>
        <PixelCanvas w={w} h={10} deps={[small]} draw={(g) => text(g, small, w >> 1, 1, kind === "rare" ? "v" : "C", { align: "center", shadow: "K" })} />
        <span className="px-sr">{kind === "boss" ? `Boss incoming: ${name}` : `${name}. ${small}`}</span>
      </Box>
      {says && (
        <Box className="px-label" x={(view - w) >> 1} y={y + 41} w={w} h={words.length * 9}>
          <PixelCanvas w={w} h={words.length * 9} deps={[says]} draw={(g) => words.forEach((l, i) => text(g, l, w >> 1, i * 9, "F", { align: "center", shadow: "K" }))} />
          <span className="px-sr">{says}</span>
        </Box>
      )}
    </div>
  );
}

/** Whom the next tap places, and how long is left to do it. */
function Orders({ name, rarity, left, x, y }: { name: string; rarity: keyof typeof RARITY_INK; left: number | null; x: number; y: number }) {
  const W = WAR_W - 6;
  const time = left != null ? `${left}s` : "";
  const room = W - 12 - (time ? 30 : 0);
  const say = "Tap your zone to deploy";
  // On one line if name and all fit, else the name takes the second.
  const long = textWidth(`${say} ${name}`) > room;
  return (
    <Box className="px-label deploy-orders" x={x} y={y - (long ? 9 : 0)} w={W} h={long ? 30 : 21}>
      <PixelCanvas
        w={W} h={long ? 30 : 21} deps={[name, time]}
        draw={(g) => {
          slab(g, W, long ? 30 : 21, "c", "a");
          const at = 7 + text(g, say, 7, 7, "D", { shadow: "K" });
          text(g, name, long ? 7 : at + 4, long ? 16 : 7, RARITY_INK[rarity].c, { shadow: "K" });
          if (!time) return;
          const hot = left! <= 5;
          rect(g, W - 31, 4, 26, 13, "k");
          rect(g, W - 30, 5, 24, 11, hot ? "o" : "1");
          rect(g, W - 30, 5, 24, 1, hot ? "f" : "3");
          text(g, time, W - 18, 7, hot ? "E" : "H", { align: "center", shadow: "K" });
        }}
      />
      <span className="px-sr">{`${say} ${name}`}</span>
    </Box>
  );
}

/** What a boss has to say: when he comes, under the band that names him and there a while
 *  longer; as he falls (`who`), lower down, clear of the fall itself. */
export function WarWords({ who, says }: { who?: string; says: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const w = Math.min(view, 300);
  const lines = wrapText(`"${says}"`, w - 40);
  const top = who ? 15 : 7;
  const h = lines.length * 9 + top + 6;
  return (
    <div className="war-hud war-words" ref={ref} role="status">
      <Box className="px-label" x={(view - w) >> 1} y={who ? Math.round(rows * 0.64) : Math.round(rows * 0.3) + 45} w={w} h={h}>
        <PixelCanvas
          w={w} h={h} deps={[says]}
          draw={(g) => {
            band(g, w, h, "Q", "o");
            if (who) text(g, who, w >> 1, 5, "E", { align: "center", face: "narrow", shadow: "K" });
            lines.forEach((l, i) => text(g, l, w >> 1, top + i * 9, "F", { align: "center", shadow: "K" }));
          }}
        />
      </Box>
      <span className="px-sr">{who ? `${who}: ${says}` : says}</span>
    </div>
  );
}

// --- between fights ---------------------------------------------------------

/** One line of news over the field, in the middle of it. */
export function WarNews({ children: s, at, mark }: { children: string; at: number; mark?: readonly string[] }) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const lines = wrapText(s, Math.min(view, 230) - 24 - (mark ? 26 : 0));
  const w = Math.max(...lines.map((l) => textWidth(l))) + 20 + (mark ? 26 : 0);
  const h = lines.length * 9 + 10;
  return (
    <div className="war-hud war-news" ref={ref} role="status">
      <Box className="px-label" x={(view - w) >> 1} y={Math.round(rows * at)} w={w} h={h}>
        <PixelCanvas
          w={w} h={h} deps={[s]}
          draw={(g) => {
            slab(g, w, h, mark ? "G" : "c", "a");
            lines.forEach((l, i) => text(g, l, w >> 1, 6 + i * 9, mark ? "F" : "D", { align: "center", shadow: "K" }));
            if (!mark) return;
            icon(g, mark, 7, (h - mark.length) >> 1);
            icon(g, mark, w - 7 - mark[0].length, (h - mark.length) >> 1);
          }}
        />
      </Box>
      <span className="px-sr">{s}</span>
    </div>
  );
}

/** The next floor is the boss's own: one way on. */
export function WarLair({ onEnter, deeper }: { onEnter: () => void; deeper?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  // (In the rift there is only the one way from any of its rooms.)
  const [say, go] = deeper ? ["The only way is further down\u2026", "Go Deeper"] : ["The boss\u2019s lair lies just ahead\u2026", "Enter the Lair"];
  const W = 178;
  const x = (view - W) >> 1;
  const y = Math.round(rows * 0.46);
  return (
    <div className="war-hud war-news" ref={ref} role="dialog" aria-label={deeper ? "The way down" : "The boss lair"}>
      <Box className="px-label" x={x} y={y} w={W} h={51}>
        <PixelCanvas
          w={W} h={51} deps={[say]}
          draw={(g) => {
            slab(g, W, 51, "Q", "1");
            if (!deeper) icon(g, SHEET_MARK.skull, 8, 9);
            text(g, say, deeper ? (W - textWidth(say)) >> 1 : 20, 9, "H", { shadow: "K" });
          }}
        />
        <span className="px-sr">{say}</span>
      </Box>
      <Tap className="war-press lair-enter" x={x + 34} y={y + 24} w={110} h={20} label={go} onTap={onEnter}>
        <PixelCanvas w={110} h={20} deps={[go]} draw={(g) => button(g, 0, 0, 110, 19, go.toUpperCase(), "ember")} />
      </Tap>
    </div>
  );
}
