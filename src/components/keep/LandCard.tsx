// ============================================================================
// A dungeon's card: its difficulties, who lives there, what
// its boss is worth and the way in. The words come from
// components/atlas/atlasRules.
// ============================================================================

import { useState } from "react";
import { playSfx } from "@/audio/sfx";
import { dungeonFacts, picksOf, type FoeFact, type Pick } from "@/components/atlas/atlasRules";
import type { Dungeon } from "@/data/dungeons";
import type { TierId } from "@/data/tiers";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { highestUnlockedTier, type PlayerSave } from "@/state/persistence";
import { button, icon, ICONS, rect, text, textWidth, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { CARD_PAD, CARD_W, cardPlan, whyFace } from "./atlasPlan";
import { lines, MARK } from "./panelArt";
import { foeBox, iron, SHEET_MARK } from "./sheetArt";
import { knob, nails } from "./ui";

/** It stays as tall as its longest difficulty needs, so nothing jumps between them. */
export const cardRows = (save: PlayerSave, dungeon: Dungeon, warbandLv: number): number =>
  Math.max(...picksOf(save, dungeon.id).map((t) => cardPlan(dungeonFacts(save, dungeon, t, warbandLv), warbandLv).h));

const KEY = ["..GGG..", ".GF.Gx.", ".G...x.", ".GF.Gx.", "..GGx..", "...G...", "...Gx..", "...G...", "...Gx.."];
const KIND_INK: Record<FoeFact["kind"], [edge: Ink, ink: Ink, tag: Ink]> = { fodder: ["3", "B", "B"], rare: ["G", "G", "F"], boss: ["Q", "Q", "E"] };

interface Props {
  x: number;
  y: number;
  dungeon: Dungeon;
  save: PlayerSave;
  warbandLv: number;
  onEnter: (tier: TierId, key: number) => void;
  onClose: () => void;
}
export function LandCard({ x, y, dungeon, save, warbandLv, onEnter, onClose }: Props) {
  // It opens on the hardest difficulty that stands open: on the key only for a band that is
  // near enough to it.
  const [tier, setTier] = useState<Pick>(() => {
    const key = dungeonFacts(save, dungeon, "key", warbandLv);
    return key.tiers.some((t) => t.id === "key" && t.open) && !key.underleveled ? "key" : highestUnlockedTier(save, dungeon.id);
  });
  // Why one of them is shut, once it has been tapped: in the place of the level, till another is.
  const [shut, setShut] = useState<string | null>(null);
  const epoch = useSpriteEpoch();
  const f = dungeonFacts(save, dungeon, tier, warbandLv);
  const p = cardPlan(f, warbandLv);
  const h = cardRows(save, dungeon, warbandLv);
  const [w, at, X] = [CARD_W, p.at, CARD_PAD];
  const inner = w - X * 2;
  let pillX = 0;
  const tight = f.tiers.length > 3;

  return (
    <div className="px-box atlas-info keep-dossier" role="dialog" aria-label={`${dungeon.name} details`} style={boxStyle({ x, y, w, h })}>
      <Box className="px-label" x={-1} y={-1} w={w + 2} h={h + 2}>
        <PixelCanvas
          w={w + 2} h={h + 2} deps={[h]}
          draw={(g) => {
            iron(g, 1, 1, w, h);
            nails(g, 6, 5, w - 28, 14);
          }}
        />
      </Box>
      <Tap className="detail-close keep-small" x={w - 18} y={3} w={15} h={16} label="Close dungeon details" onTap={onClose}>
        <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
      </Tap>
      <Box className="atlas-info-title" x={X} y={8} w={inner - 14} h={9}>
        <PixelCanvas
          w={inner - 14} h={9} deps={[dungeon.id, f.conquered]}
          draw={(g) => {
            if (f.conquered) icon(g, MARK.check, 0, 1);
            text(g, dungeon.name, f.conquered ? 11 : 0, 0, "D", { shadow: "K" });
          }}
        />
        <h3 className="px-sr">{f.conquered ? "Cleared: " : ""}{dungeon.name}</h3>
      </Box>

      {f.tiers.length > 0 && <div className="px-box atlas-tier-pills" role="group" aria-label="Difficulty" style={boxStyle({ x: X, y: at.tiers, w: inner, h: 15 })}>
        {f.tiers.map(({ id, label, open, done, why }) => {
          const on = id === tier;
          const mark = done ? MARK.check : !open ? ICONS.lock : id === "key" ? KEY : null;
          const pw = textWidth(label) + (mark ? 20 : 14) - (tight ? 2 : 0);
          const px = pillX;
          pillX += pw + 3;
          return (
            <Tap
              key={id} className="atlas-tier-pill keep-act" x={px} y={0} w={pw} h={15} pressed={on} title={why} label={`${id === "key" && open ? `Key ${label}` : label}${done ? ", cleared" : open ? "" : `, locked. ${why ?? ""}`}`}
              onTap={() => {
                setShut(why ?? null);
                if (!open) return playSfx("uiDeny");
                if (!on) playSfx("uiSelect");
                setTier(id);
              }}
            >
              <PixelCanvas
                w={pw} h={15} deps={[label, on, done, open]}
                draw={(g) => {
                  rect(g, 0, 0, pw, 15, "k");
                  rect(g, 1, 1, pw - 2, 13, on ? "p" : open ? "b" : "1");
                  rect(g, 1, 1, pw - 2, 1, on ? "E" : open ? "d" : "3");
                  if (mark) icon(g, mark, tight ? 3 : 4, done ? 5 : 3);
                  text(g, label, (mark ? 14 : 7) - (tight ? 1 : 0), 4, on ? "F" : open ? "D" : "5");
                }}
              />
            </Tap>
          );
        })}
      </div>}

      <Box className="atlas-info-sub" x={X} y={at.level} w={inner} h={p.level.length * 9}>
        <PixelCanvas
          w={inner} h={p.level.length * 9} deps={[p.level.join(), f.underleveled, shut]}
          draw={(g) => {
            if (shut) {
              icon(g, ICONS.lock, 0, 0);
              text(g, shut, 11, 0, "E", { face: whyFace(shut) });
              return;
            }
            if (f.underleveled) icon(g, SHEET_MARK.warn, 0, 0);
            lines(g, p.level, f.underleveled ? 11 : 0, 0, f.underleveled ? "E" : "C");
          }}
        />
        <p className="px-sr" aria-live="polite">{shut ?? p.level.join(" ")}</p>
      </Box>

      <div className="px-box atlas-enemies" role="list" style={boxStyle({ x: X, y: at.foes - 4, w: inner, h: Math.ceil(f.foes.length / p.abreast) * (p.foe + 14) })}>
        {f.foes.map((foe, i) => {
          const name = foe.known ? getUnitDef(foe.id).name : "Not met yet";
          const [edge, ink, tagInk] = KIND_INK[foe.kind];
          return (
            <div key={`${foe.id}${i}`} role="listitem" className="px-box" title={foe.known ? name : "???"} style={boxStyle({ x: (i % p.abreast) * (p.foe + 3) - 2, y: Math.floor(i / p.abreast) * (p.foe + 14), w: p.foe + 4, h: p.foe + 14 })}>
              <PixelCanvas
                w={p.foe + 4} h={p.foe + 14} deps={[foe.id, foe.known, foe.level, epoch]}
                draw={(g) => {
                  const s = p.foe;
                  foeBox(g, foe.id, foe.known, 2, 4, s, edge);
                  text(g, `Lv ${foe.level}`, (s >> 1) + 3, s + 6, ink, { face: "narrow", align: "center", shadow: "K" });
                  if (foe.kind === "fodder") return;
                  const tw = textWidth(foe.kind, "narrow") + 5;
                  const bx = 2 + ((s - tw) >> 1);
                  rect(g, bx, 0, tw, 10, "k");
                  text(g, foe.kind, bx + 3, 2, tagInk, { face: "narrow" });
                }}
              />
              <span className="px-sr">{name}{foe.kind === "fodder" ? "" : `, ${foe.kind}`}, level {foe.level}</span>
            </div>
          );
        })}
      </div>

      {p.twists.length > 0 && (
        <Box className="atlas-twists" x={X} y={at.twists} w={inner} h={p.twists.length * 8}>
          <PixelCanvas w={inner} h={p.twists.length * 8} deps={[p.twists.join()]} draw={(g) => lines(g, p.twists, 0, 0, "E", "narrow", 8)} />
          <p className="px-sr">{f.twists.join(". ")}</p>
        </Box>
      )}
      <Box className="atlas-rewards" x={X} y={at.reward} w={inner} h={(p.reward.length + p.bonus.length + p.gift.length) * 9}>
        <PixelCanvas
          w={inner} h={(p.reward.length + p.bonus.length + p.gift.length) * 9} deps={[p.reward.join(), p.bonus.join(), p.gift.join(), f.cleared]}
          draw={(g) => {
            if (f.cleared) icon(g, MARK.check, 0, 1);
            lines(g, p.reward, f.cleared ? 10 : 0, 0, "D");
            lines(g, p.bonus, 0, p.reward.length * 9, "H");
            lines(g, p.gift, 0, (p.reward.length + p.bonus.length) * 9, "l");
          }}
        />
        <p className="px-sr">{[f.reward, f.bonus, f.gift].filter(Boolean).join(". ")}</p>
      </Box>
      {f.secret && (
        <Box className="atlas-quest-hint" x={X} y={at.secret} w={inner} h={p.secret.length * 8}>
          <PixelCanvas w={inner} h={p.secret.length * 8} deps={[f.secret]} draw={(g) => lines(g, p.secret, 0, 0, "E", "narrow", 8)} />
          <p className="px-sr">{f.secret}</p>
        </Box>
      )}
      <Tap
        className="atlas-enter" x={6} y={h - 25} w={w - 12} h={20} label={f.enter}
        onTap={() => {
          playSfx("uiConfirm");
          onEnter(tier === "key" ? "elite" : tier, f.key);
        }}
      >
        <PixelCanvas w={w - 12} h={20} deps={[f.enter]} draw={(g) => button(g, 0, 0, w - 12, 19, f.enter.toUpperCase(), "gold")} />
      </Tap>
    </div>
  );
}
