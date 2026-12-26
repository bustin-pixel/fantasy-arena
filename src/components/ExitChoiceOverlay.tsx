// ============================================================================
// ExitChoiceOverlay — the post-victory "which way deeper?" moment. A wooden sign
// stands at each of the room's three ways (top, left, right), pointing through
// it and showing an OMEN of what lies there: a safe road, an ominous path (a
// tough encounter, richer loot), or glinting treasure. The pick sets the next
// floor's encounter; its sign lights up, that way opens, and the warband files
// out through it.
//
// The omen shown is the arrow's own `omen`, NOT a read of its `kind` — a rare
// quarry wears its host arrow's omen so it can never be spotted coming (see
// encounters.assignOmens). Deriving the sign from `kind` here would leak it.
// ============================================================================

import { useEffect, useState, type CSSProperties } from "react";
import { playSfx } from "@/audio/sfx";
import { WarNews } from "@/components/battle/WarHud";
import { button, type ButtonKind } from "@/components/pixel/kit";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { getSettings } from "@/state/settings";
import type { OutroDir } from "@/hooks/OutroCinematic";
import type { SignSpots } from "@/hooks/useBattleEngine";
import { pathSignSrc, type GateDir } from "@/assets/arenaArt";
import { OMEN_META, type Omen, type OmenArrow, type OmenDir } from "@/data/encounters";

interface Props {
  /** What each arrow shows + leads to (a rare quarry's omen is a disguise). */
  omens: Record<OmenDir, OmenArrow>;
  /** Where the arena wants its signs. Without one (pixel sprites off) they
   *  stand at the field's edges. */
  spots: () => SignSpots | null;
  onChoose: (dir: OutroDir) => void;
}

const HEADING: Record<OutroDir, string> = {
  up: "Head north",
  left: "Head west",
  right: "Head east",
};
const DIRS = ["up", "left", "right"] as const;
const SIDE: Record<OutroDir, GateDir> = { up: "n", left: "w", right: "e" };
/** What stands in for a sign whose picture can't be had: without one there would
 *  be no way on to see. */
export const PLAIN: Record<Omen, { say: string; kind: ButtonKind }> = {
  safe: { say: "SAFE", kind: "iron" },
  ominous: { say: "OMINOUS", kind: "ember" },
  treasure: { say: "TREASURE", kind: "gold" },
};
export const PLAIN_SIZE = { w: 64, h: 20 };
/** How long the chosen sign stands lit before the way opens. */
const LIT_MS = 260;

const REST = "The band rests… choose a path onward";

export function ExitChoiceOverlay({ omens, spots, onChoose }: Props) {
  const [chosen, setChosen] = useState<OutroDir | null>(null);
  const [lost, setLost] = useState<readonly OutroDir[]>([]);
  const choose = (dir: OutroDir) => {
    if (chosen) return;
    playSfx("uiConfirm");
    setChosen(dir);
  };
  useEffect(() => {
    if (!chosen) return;
    const t = window.setTimeout(() => onChoose(chosen), LIT_MS);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chosen]);

  // Asked again on every render: the battle's own ~6 a second keep the signs in
  // their ways when the window changes.
  const at = spots();
  return (
    <div className="exit-choice" role="dialog" aria-label="Choose your path">
      {!chosen && (getSettings().pixelArt ? <WarNews at={0.86}>{REST}</WarNews> : <div className="exit-choice-banner">{REST}</div>)}
      {DIRS.map((dir) => {
        if (chosen && chosen !== dir) return null;
        const omen = omens[dir].omen;
        const meta = OMEN_META[omen];
        const place: CSSProperties | undefined = at
          ? {
              left: `${at[dir].x * 100}%`,
              top: `${at[dir].y * 100}%`,
              width: `${at.px * (dir === "up" ? 56 : 64) * 100}%`,
            }
          : undefined;
        return (
          <button
            key={dir}
            type="button"
            className={`path-sign ${dir} omen-${omen}${at ? "" : " loose"}${chosen ? " chosen" : ""}`}
            style={place}
            aria-label={`${HEADING[dir]} — ${meta.label}`}
            title={meta.label}
            onClick={() => choose(dir)}
          >
            {lost.includes(dir) ? (
              <PixelCanvas
                {...PLAIN_SIZE} deps={[omen]}
                draw={(g) => button(g, 0, 0, PLAIN_SIZE.w, PLAIN_SIZE.h - 1, PLAIN[omen].say, PLAIN[omen].kind)}
              />
            ) : (
              <>
                <img src={pathSignSrc(omen, SIDE[dir])} alt="" draggable={false} onError={() => setLost((l) => [...l, dir])} />
                <img className="lit" src={pathSignSrc(omen, SIDE[dir], true)} alt="" draggable={false} />
              </>
            )}
          </button>
        );
      })}
    </div>
  );
}
