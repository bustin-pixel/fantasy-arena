// ============================================================================
// A tapped unit's card in the fight: who it is, how much is left of it, how
// hard it hits, what it can do and what ails it. It stands over the unit, or
// under one near the top, and always wholly on the field.
// ============================================================================

import { useRef, useState } from "react";
import type { InspectedUnit } from "@/hooks/useBattleEngine";
import { FIELD_HEIGHT, fieldTransform } from "@/utils/constants";
import { textWidth } from "@/components/pixel/font";
import { icon, RARITY_INK, rect, text, wrapText } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { frame, levelTag, LINE, MARK, tag } from "@/components/keep/panelArt";
import { fitted } from "@/components/keep/ui";
import { useSize } from "./parts";

const W = 128;
const STAR = ["..H..", ".HHH.", "HHFHH", ".HHH.", "..H.."];
const STUD = ["..6..", ".6.6.", "6...6", ".6.6.", "..6.."];

const EFFECT_LABELS: Record<string, string> = {
  burn: "Burning",
  slow: "Slowed",
  stun: "Stunned",
  shield: "Shielded",
  haste: "Hastened",
  poison: "Poisoned",
  bleed: "Bleeding",
  war_cry: "War Cry",
  time_warp: "Time Warp",
  silence: "Silenced",
  stealth: "Hidden",
  death_immune: "Undying",
  taunt: "Taunted",
  fear: "Feared",
};

export function WarTip({ unit: u, bufW, bufH, onClose }: { unit: InspectedUnit; bufW: number; bufH: number; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const ours = u.team === "player";
  const name = fitted(u.name, W - 24);
  const skills = [{ s: u.abilityName, art: STAR, ink: "H" as const }, ...u.traits.map((s) => ({ s, art: STUD, ink: "C" as const }))].filter(({ s }) => s)
    .flatMap(({ s, art, ink }) => wrapText(s, W - 22).map((l, i) => ({ l, art: i ? null : art, ink })));
  const ails = u.effects.length > 0 ? wrapText(u.effects.map((e) => EFFECT_LABELS[e] ?? e).join(" \u00b7 "), W - 14) : [];
  const h = 62 + skills.length * LINE + (ails.length ? ails.length * LINE + 3 : 0);
  const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
  const px = ((offsetX + u.pos.x * scale) / bufW) * view;
  const py = ((offsetY + u.pos.y * scale) / bufH) * rows;
  // It stays on the side it opened on, or it would jump as its unit walks.
  const [below] = useState(u.pos.y < FIELD_HEIGHT * 0.34);
  const off = (34 * scale * rows) / bufH;
  const x = Math.round(Math.max(3, Math.min(view - W - 3, px - W / 2)));
  const y = Math.round(Math.max(3, Math.min(rows - h - 3, below ? py + off * 0.7 : py - off - h - 8)));
  const f = Math.max(0, Math.min(1, u.hp / u.maxHp));
  return (
    <div className="war-hud war-over" ref={ref}>
      <div className="px-box war-tip" style={boxStyle({ x, y, w: W, h })} onClick={(e) => e.stopPropagation()}>
        <Box x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2}
            deps={[u.uid, u.hp, u.maxHp, u.damage, u.attackSpeed, h, ails.join()]}
            draw={(g) => {
              frame(g, 1, 1, W, h, u.rarity);
              g.translate(1, 1);
              text(g, name.s, 7, 7, RARITY_INK[u.rarity].c, { face: name.face, shadow: "k" });
              const at = u.level > 1 ? 10 + levelTag(g, 7, 17, u.level) : 7;
              // The health needs its room: "HP" goes first, then the label (the bar's colour says whose it is).
              const side = ours ? "You" : "Enemy";
              const room = W - 9 - at - (textWidth(side, "narrow") + 6);
              const bare = `${u.hp} / ${u.maxHp}`;
              const life = textWidth(`${bare} HP`, "narrow") > room && textWidth(bare, "narrow") <= room ? bare : `${bare} HP`;
              if (textWidth(life, "narrow") <= room)
                tag(g, at, 17, side, ours ? "L" : "o", ours ? "J" : "f", ours ? "l" : "E");
              rect(g, 7, 30, W - 14, 7, "k");
              rect(g, 8, 31, W - 16, 5, "1");
              const n = Math.max(f > 0 ? 1 : 0, Math.round((W - 16) * f));
              rect(g, 8, 31, n, 5, ours ? "J" : "Q");
              rect(g, 8, 31, n, 1, ours ? "l" : "f");
              rect(g, 8, 35, n, 1, ours ? "L" : "q");
              text(g, life, W - 7, 18, "D", { face: "narrow", align: "right", shadow: "K" });
              // How hard, how often, from how far.
              let sx = 7;
              for (const [art, s] of [[MARK.dmg, String(u.damage)], [MARK.atk, `${u.attackSpeed.toFixed(1)}s`], [MARK.range, u.range <= 80 ? "Melee" : "Ranged"]] as const) {
                icon(g, art, sx, 41);
                sx += 10 + text(g, s, sx + 10, 41, "D", { shadow: "K" }) + 6;
              }
              rect(g, 7, 52, W - 14, 1, "3");
              skills.forEach(({ l, art, ink }, i) => {
                if (art) icon(g, art, 7, 57 + i * LINE);
                text(g, l, 16, 56 + i * LINE, ink, { shadow: "K" });
              });
              ails.forEach((l, i) => text(g, l, 7, 59 + (skills.length + i) * LINE, "E", { shadow: "K" }));
              g.setTransform(1, 0, 0, 1, 0, 0);
            }}
          />
          <span className="px-sr">
            {`${u.name}, level ${u.level}, ${ours ? "yours" : "enemy"}. ${u.hp} of ${u.maxHp} HP. Damage ${u.damage}, an attack every ${u.attackSpeed.toFixed(1)} seconds. ${[u.abilityName, ...u.traits, ...ails].join(", ")}`}
          </span>
        </Box>
        <Tap className="war-small war-press" x={W - 15} y={4} w={11} h={11} label="Close" onTap={onClose}>
          <PixelCanvas w={11} h={11} deps={[]} draw={(g) => icon(g, MARK.close, 2, 2)} />
        </Tap>
      </div>
    </div>
  );
}
