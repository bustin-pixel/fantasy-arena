// ============================================================================
// The reserves under the field: whoever is still to be placed, each standing
// whole in a frame of their rarity. Tap one to have them placed next. The tray
// is sized for the whole warband, placed or not, so the field never moves. On a
// computer it is a strip of faces and names, a third as tall.
// ============================================================================

import { useContext, useRef, type CSSProperties } from "react";
import type { HandCard } from "@/hooks/useBattleEngine";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { getUnitDef } from "@/data/units";
import type { Face } from "@/components/pixel/font";
import { dim, ellipse, icon, plate, rarityFrame, rect, RARITY_INK, text } from "@/components/pixel/kit";
import { Box, boxStyle } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { glow, tag, tagWidth, wornPlate } from "@/components/keep/ui";
import { drawFace, drawUnit, reachOf, UNDER_PLUME } from "@/components/keep/sprites";
import { WAR_MARK } from "./art";
import { FACE, NEXT, RESERVE_H, reservesFit, reserveSpots, reserveWidth, SLIM_H, SLIM_TRAY, slimWidth, STAND, TRAY, type Reach } from "./fit";
import { useSize, WarScale } from "./parts";

export function WarTray({ hand, deck, slim, canDeploy, onSelect }: { hand: HandCard[]; deck: readonly string[]; slim: boolean; canDeploy: boolean; onSelect: (index: number) => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const k = useContext(WarScale);
  const full = useSize(ref);
  const epoch = useSpriteEpoch();
  const far = (id: string): Reach => reachOf(id) ?? [16, 16];
  const widthOf = (id: string) => (face: Face) => (slim ? slimWidth(id, face) : reserveWidth(id, far(id), face));
  const { face, times } = reservesFit(deck.map(widthOf), full.view);
  const rows = slim ? SLIM_TRAY : TRAY;
  const { cols, view } = useSize(ref, times);
  const wide = hand.map((c) => widthOf(c.defId)(face));
  const at = reserveSpots(wide, view);
  return (
    <div className="war-tray" ref={ref} style={{ "--u": `${k * times}px`, height: `${rows * k * times}px` } as CSSProperties}>
      <Box x={0} y={0} w={cols} h={rows}>
        <PixelCanvas
          w={cols} h={rows} deps={[hand.length === 0]}
          draw={(g) => {
            wornPlate(g, -1, 0, cols + 2, rows + 1);
            // A seam of gold, a stone in the middle of it.
            rect(g, 0, 1, cols, 1, "h");
            rect(g, Math.round(cols / 4), 1, cols >> 1, 1, "G");
            const m = view >> 1;
            rect(g, m - 4, 0, 9, 4, "k");
            icon(g, WAR_MARK.gem, m - 2, 0);
            if (hand.length === 0) text(g, "No reserves left", m, (rows >> 1) - 2, "6", { align: "center", shadow: "K" });
          }}
        />
        {hand.length === 0 && <span className="px-sr">No reserves left</span>}
      </Box>
      {hand.map((c, i) => {
        const def = getUnitDef(c.defId);
        const w = wide[i];
        if (slim) return <Plate key={c.index} card={c} x={at[i] - 2} y={0} w={w} h={SLIM_TRAY} face={face} canDeploy={canDeploy} epoch={epoch} onTap={() => onSelect(c.index)} />;
        const [left, right] = far(c.defId);
        // Off the middle just as far as a long staff on one side needs.
        const foot = Math.round((w + left - right) / 2);
        const [W, H] = [w + 4, RESERVE_H + 7];
        return (
          <button
            key={c.index} type="button" className="px-tap war-reserve" style={boxStyle({ x: at[i] - 2, y: 3, w: W, h: H })} aria-pressed={c.selected}
            aria-label={`${def.name}${c.selected ? ", next in" : ""}`} onClick={() => onSelect(c.index)}
          >
            <PixelCanvas
              w={W} h={H} deps={[c.defId, c.selected, canDeploy, epoch, w, foot, face]}
              draw={(g) => {
                const [x, y] = [2, 4];
                if (c.selected) glow(g, x, y, w, RESERVE_H);
                rarityFrame(g, x, y, w, RESERVE_H, def.rarity);
                ellipse(g, x + foot, y + STAND - 1, 12, 3, "K", 2);
                drawUnit(g, c.defId, x + foot, y + STAND, 0);
                const under = y + RESERVE_H - 13;
                rect(g, x + 1, under, w - 2, 12, "k");
                rect(g, x + 1, under + 1, w - 2, 10, "a");
                rect(g, x + 1, under + 1, w - 2, 1, RARITY_INK[def.rarity].d);
                text(g, def.name, x + (w >> 1), under + 3, c.selected ? "F" : "D", { face, align: "center", shadow: "K" });
                if (!canDeploy) dim(g, x, y - 1, w, RESERVE_H + 1, 0.66, 0.6);
                if (c.selected) tag(g, x + (w >> 1) - (tagWidth("NEXT") >> 1), 0, "NEXT", "F", "E");
              }}
            />
          </button>
        );
      })}
    </div>
  );
}

/** A face and a name, on the strip or in the panel at the arena's side. The
 *  plate stands two columns in from `x` and at the foot of the `h` rows that
 *  take its taps. */
export function Plate({ card: c, x, y, w, h, face, canDeploy, epoch, onTap }: { card: HandCard; x: number; y: number; w: number; h: number; face: Face; canDeploy: boolean; epoch: number; onTap: () => void }) {
  const def = getUnitDef(c.defId);
  const ink = RARITY_INK[def.rarity];
  return (
    <button
      type="button" className="px-tap war-reserve" style={boxStyle({ x, y, w: w + 4, h })} aria-pressed={c.selected}
      aria-label={`${def.name}${c.selected ? ", next in" : ""}`} onClick={onTap}
    >
      <PixelCanvas
        w={w + 4} h={h} deps={[c.defId, c.selected, canDeploy, epoch, w, face]}
        draw={(g) => {
          const [x, y] = [2, h - SLIM_H - 2];
          if (c.selected) glow(g, x, y, w, SLIM_H);
          plate(g, x, y, w, SLIM_H, "a", ink.c, ink.d);
          rect(g, x + 1, y + 1, FACE + 2, SLIM_H - 2, "1");
          rect(g, x + FACE + 3, y + 1, 1, SLIM_H - 2, ink.d);
          drawFace(g, c.defId, x + 2, y + 2, FACE, UNDER_PLUME);
          text(g, def.name, x + FACE + 7, y + (c.selected ? 3 : 8), c.selected ? "F" : "D", { face, shadow: "K" });
          if (c.selected) text(g, NEXT, x + FACE + 7, y + 12, "E", { face, shadow: "K" });
          if (!canDeploy) dim(g, x, y - 1, w, SLIM_H + 1, 0.66, 0.6);
        }}
      />
    </button>
  );
}
