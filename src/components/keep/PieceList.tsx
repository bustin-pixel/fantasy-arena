// ============================================================================
// Pieces of gear to tap one of, in a list that scrolls: what the Archivist gives away
// (KeepKept).
// ============================================================================

import type { ItemKey } from "@/data/items";
import { usePieces } from "@/components/forge/art";
import { button } from "@/components/pixel/kit";
import { Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { Scroll } from "./Overlay";
import { drawPick, PICK_BUTTON, pickPlan } from "./panelArt";

/** A row each, in a panel `width` columns wide. */
export function pieceRows(keys: readonly ItemKey[], width: number) {
  const w = width - 6;
  let at = 0;
  const plans = keys.map((key) => {
    const plan = pickPlan(key, w);
    at += plan.h + 3;
    return { plan, y: at - plan.h - 3 };
  });
  return { plans, tall: at, w };
}

interface Props extends ReturnType<typeof pieceRows> {
  x: number;
  y: number;
  h: number;
  /** On the button of each, and before its name for whoever cannot see it. */
  act: string;
  say: string;
  onPick: (key: ItemKey) => void;
}
export function PieceList({ plans, tall, w, x, y, h, act, say, onPick }: Props) {
  const art = usePieces();
  const b = PICK_BUTTON.equip;
  return (
    <Scroll x={x} y={y} w={w + 6} h={h} tall={tall}>
      {plans.map(({ plan, y }) => (
        <Tap key={plan.key} className="keep-act piece-row" x={0} y={y} w={w} h={plan.h} label={`${say} ${plan.name.L.join(" ")}. ${plan.effects.join(" ")}`} onTap={() => onPick(plan.key)}>
          <PixelCanvas
            w={w} h={plan.h} deps={[art, plan.key]}
            draw={(g) => {
              drawPick(g, art, w, plan, false);
              button(g, w - b.x, PICK_BUTTON.y, b.w, PICK_BUTTON.h - 1, act, "gold");
            }}
          />
        </Tap>
      ))}
    </Scroll>
  );
}
