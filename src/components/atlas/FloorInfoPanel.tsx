// ============================================================================
// FloorInfoPanel — the bottom sheet the atlas opens when you tap into a
// dungeon's descent trail. In the RNG "hunt for the boss" model there are no
// individually-entered floors, so this is a DUNGEON overview: the difficulty
// pills (Normal / Hard / Elite — the per-dungeon ladder), who you'll face at
// the picked tier (small canvas portraits, bestiary silhouettes for the
// unmet), what clearing it pays, the rare-spawn quest whisper, and the big
// Enter Dungeon button. Reward copy mirrors the reward fold's own sources
// (effectiveBossChestTier / milestoneUnlocksFor / TIER_REWARDS) so the
// preview can't drift from what actually drops.
// ============================================================================

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Dungeon } from "@/data/dungeons";
import type { TierId } from "@/data/tiers";
import { getUnitDef } from "@/data/units";
import { dungeonFacts } from "./atlasRules";
import { renderPortrait } from "@/engine/Renderer";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { GameIcon } from "@/components/icons/GameIcon";
import { playSfx } from "@/audio/sfx";
import { highestUnlockedTier, type PlayerSave } from "@/state/persistence";

const ART = 64;

/** A small enemy portrait; unmet enemies show as bestiary silhouettes. */
function EnemyPortrait({
  defId,
  known,
  level,
  tag,
}: {
  defId: string;
  known: boolean;
  level: number;
  tag: "fodder" | "rare" | "boss";
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const spriteEpoch = useSpriteEpoch();
  // Layout effect so the sheet never flashes blank canvases as it slides up
  // (same reason the compendium paints its cards pre-frame).
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!ctx) return;
    renderPortrait(
      ctx,
      defId,
      ART,
      known ? undefined : { silhouette: "#0d0b08" }
    );
  }, [defId, known, spriteEpoch]);
  const name = known ? getUnitDef(defId).name : "???";
  return (
    <div className={`atlas-enemy${tag === "fodder" ? "" : ` ${tag}`}`}>
      <canvas ref={ref} width={ART} height={ART} />
      <span className="atlas-enemy-name">{name}</span>
      <span className="atlas-enemy-sub">
        {tag === "boss" ? (
          <>
            <GameIcon name="bossSkull" /> Boss ·{" "}
          </>
        ) : tag === "rare" ? (
          "✦ Rare · "
        ) : (
          ""
        )}
        Lv {level}
      </span>
    </div>
  );
}

interface Props {
  dungeon: Dungeon;
  save: PlayerSave;
  /** The player's warband level (for the under-level warning). */
  warbandLv: number;
  onEnter: (tier: TierId) => void;
  onClose: () => void;
}

export function FloorInfoPanel({
  dungeon,
  save,
  warbandLv,
  onEnter,
  onClose,
}: Props) {
  // The per-dungeon difficulty ladder: default to the frontier (the highest
  // unlocked tier), re-derived if the sheet is retargeted at another dungeon.
  const [tier, setTier] = useState<TierId>(() =>
    highestUnlockedTier(save, dungeon.id)
  );
  useEffect(() => {
    setTier(highestUnlockedTier(save, dungeon.id));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dungeon.id]);

  const facts = dungeonFacts(save, dungeon, tier, warbandLv);

  return (
    <div className="atlas-info" role="dialog" aria-label={`${dungeon.name} details`}>
      <button
        className="detail-close"
        onClick={() => {
          playSfx("uiClose");
          onClose();
        }}
        aria-label="Close dungeon details"
      >
        ✕
      </button>
      <h4 className="atlas-info-title">
        {facts.conquered ? "✓ " : ""}
        {dungeon.name}
      </h4>

      <div className="atlas-tier-pills" role="group" aria-label="Difficulty">
        {facts.tiers.map(({ id: t, label, open: unlocked, done, why }) => {
          return (
            <button
              key={t}
              type="button"
              className={[
                "atlas-tier-pill",
                t,
                t === tier ? "selected" : "",
                unlocked ? "" : "locked",
                done ? "cleared" : "",
              ]
                .filter(Boolean)
                .join(" ")}
              aria-pressed={t === tier}
              title={why}
              onClick={() => {
                if (!unlocked) {
                  playSfx("uiDeny");
                  return;
                }
                if (t !== tier) playSfx("uiSelect");
                setTier(t);
              }}
            >
              {done ? "✓ " : !unlocked ? <GameIcon name="locked" /> : ""}
              {!unlocked && !done ? " " : ""}
              {label}
            </button>
          );
        })}
      </div>

      <p className="atlas-info-sub">
        Recommended: Lv {facts.recommended}+
        {facts.underleveled && (
          <span className="atlas-info-warn">
            {" "}
            · your warband is Lv {warbandLv} <GameIcon name="warning" />
          </span>
        )}
      </p>

      <div className="atlas-enemies">
        {facts.foes.map((f) => (
          <EnemyPortrait key={f.id} defId={f.id} known={f.known} level={f.level} tag={f.kind} />
        ))}
      </div>

      <div className="atlas-rewards">
        <span>{facts.cleared ? "✓ " : ""}{facts.reward}</span>
        {facts.bonus && <span className="atlas-tier-mult">{facts.bonus}</span>}
        {facts.gift && <span className="atlas-gift">{facts.gift}</span>}
      </div>

      {facts.secret && <p className="atlas-quest-hint">{facts.secret}</p>}

      <button
        className="btn btn-gold atlas-enter"
        onClick={() => {
          playSfx("uiConfirm");
          onEnter(tier);
        }}
      >
        {facts.enter}
      </button>
    </div>
  );
}
