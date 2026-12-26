// ============================================================================
// RewardPanel — the results-screen reward ceremony.
// Pure presentation: by the time this renders, everything in `rewards` has
// already been granted and persisted (grant-then-reveal). Closing the screen
// mid-animation loses nothing; the chest tap is theater, not a transaction.
// ============================================================================

import { useEffect, useRef, useState } from "react";
import type { BattleRewards } from "@/meta/rewards";
import { bestiaryLines } from "@/meta/resultWords";
import { type ChestTier } from "@/meta/economy";
import { TIER_LABEL, type TierId } from "@/data/tiers";
import {
  LEVEL_CAP,
  levelFromXp,
  levelStatMultipliers,
  xpForNext,
  xpIntoLevel,
} from "@/meta/leveling";
import {
  COMMANDER_LEVEL_CAP,
  commanderLevelFromXp,
  commanderXpForNext,
  commanderXpIntoLevel,
} from "@/meta/commander";
import { getUnitDef } from "@/data/units";
import { ChestLoot } from "@/components/ChestLoot";
import { ChestSprite } from "@/components/ChestSprite";
import { renderPortrait } from "@/engine/Renderer";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { GameIcon } from "@/components/icons/GameIcon";
import { useCountUp } from "@/hooks/useCountUp";
import { giftsOf, useRewardStings, useXpReveal, type ChestPhase } from "@/hooks/useRewardReveal";

/** One deck unit's XP movement this battle (both values pre-clamped by the
 *  same addXp the grant used, so the animation ends exactly on the saved value). */
export interface XpGain {
  defId: string;
  before: number;
  after: number;
}

interface Props {
  rewards: BattleRewards;
  /** Depths floor the battle was fought on (drives the milestone callout). */
  floor: number;
  mode: string;
  /** Which dungeon — the gift callout is per-dungeon (defaults to the Depths). */
  dungeonId?: string;
  /** Difficulty tier the run was fought at. Gifts are announced only for
   *  Normal clears (Hard/Elite first clears re-run a dungeon whose recruits
   *  are already owned); the first-clear badge names the tier. */
  tier?: TierId;
  /** Per-deck-unit XP gains for the bar ceremony (omit to hide the section). */
  xpGains?: XpGain[];
  /** The commander pool's movement this battle (same pre-clamped contract as
   *  xpGains — the panel animates exactly what persisted). Omit to hide. */
  commanderGain?: { before: number; after: number };
  /** Suppress the pop-up chest + contents (the Depths continue-deeper flow
   *  opens the chest ON the arena floor instead, so it isn't revealed twice). */
  hideChest?: boolean;
}

export const CHEST_LABEL: Record<ChestTier, string> = {
  wooden: "Wooden Chest",
  silver: "Silver Chest",
  gold: "Golden Chest",
  arcane: "Arcane Chest",
  dragon: "Dragon's Hoard",
  legendary: "Legendary Reliquary",
};

export function RewardPanel({ rewards, mode, dungeonId = "depths", tier = "normal", xpGains, commanderGain, hideChest }: Props) {
  const [chestPhase, setChestPhase] = useState<ChestPhase>("closed");
  const shownGold = useCountUp(rewards.gold, true);

  const milestoneIds = giftsOf(rewards, mode, dungeonId, tier);
  useRewardStings(rewards, milestoneIds.length, chestPhase);

  return (
    <div className="reward-panel">
      {rewards.firstClear && (
        <div className="reward-badge">
          {mode === "endless"
            ? "New best!"
            : tier === "normal"
              ? "First clear!"
              : `First ${TIER_LABEL[tier]} clear!`}
        </div>
      )}

      <div className="reward-gold">
        <span className="coin" aria-hidden>
          <GameIcon name="gold" />
        </span>
        +{shownGold} gold
      </div>

      {rewards.shards > 0 && (
        <div className="reward-gold reward-shards">
          <span className="shard-gem" aria-hidden>
            <GameIcon name="shard" />
          </span>
          +{rewards.shards} Soul Shards
        </div>
      )}

      {(rewards.starmetal ?? 0) > 0 && (
        <div className="reward-gold reward-starmetal">
          <span aria-hidden>
            <GameIcon name="starmetal" />
          </span>
          +{rewards.starmetal} Starmetal
          <small>A Legendary forge that can’t fail</small>
        </div>
      )}

      {rewards.xp > 0 && xpGains && xpGains.length > 0 && (
        <XpCeremony xp={rewards.xp} gains={xpGains} />
      )}

      {commanderGain && commanderGain.after > commanderGain.before && (
        <CommanderXpRow gain={commanderGain} />
      )}

      {milestoneIds.map((id) => (
        <div className="reward-milestone" key={id}>
          New recruit: <strong>{getUnitDef(id).name}</strong>!
        </div>
      ))}

      {rewards.questUnlocks && rewards.questUnlocks.length > 0 && (
        <div className="reward-milestone reward-quest">
          <strong>
            {rewards.questUnlocks.map((id) => getUnitDef(id).name).join(" & ")}
          </strong>{" "}
          discovered — recruit {rewards.questUnlocks.length > 1 ? "them" : "it"}{" "}
          in your Collection!
        </div>
      )}

      {/* The Compendium's one-time payouts. Each line's gold and shards are
          already inside the headline totals: these only say WHERE they came
          from. */}
      {rewards.bestiary && (
        <div className="reward-bestiary">
          {bestiaryLines(rewards.bestiary).map((l) => (
            <div className={`reward-milestone reward-${l.kind === "boss" ? "discovery boss" : l.kind}`} key={l.key}>
              {l.lead}: <strong>{l.name}</strong> +{l.gold}g
              {l.shards > 0 && (
                <>
                  {" · +"}
                  {l.shards} <GameIcon name="shard" />
                </>
              )}
            </div>
          ))}
        </div>
      )}

      {/* The loot REPLACES the chest once the lid lands — the floor's motion
          (rise + glow, nothing boxed) without floating over the XP list above,
          which the arena floor never has to contend with. */}
      {rewards.chest && !hideChest && chestPhase !== "open" && (
        <button
          className={`reward-chest${chestPhase === "closed" ? "" : " opened"}`}
          onClick={() =>
            chestPhase === "closed" && setChestPhase("opening")
          }
          aria-label={`Open ${CHEST_LABEL[rewards.chest.tier]}`}
        >
          <ChestSprite
            tier={rewards.chest.tier}
            opening={chestPhase !== "closed"}
            onOpened={() => setChestPhase("open")}
          />
          <span className="reward-chest-label">
            {chestPhase === "closed"
              ? `Open ${CHEST_LABEL[rewards.chest.tier]}`
              : CHEST_LABEL[rewards.chest.tier]}
          </span>
        </button>
      )}

      {rewards.chest && !hideChest && chestPhase === "open" && (
        <ChestLoot contents={rewards.chest.contents} iconSize={48} />
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// XP ceremony — per-deck-unit bars filling from before → after. Presentation
// only (grant-then-reveal): the save already holds `after`. A bar that rolls
// past a threshold flashes LEVEL UP, chimes once per frame batch, and reveals
// the stat gains once the animation settles.
// ---------------------------------------------------------------------------

function XpCeremony({ xp, gains }: { xp: number; gains: XpGain[] }) {
  const shown = useXpReveal(gains);
  return (
    <div className="reward-xp">
      <div className="reward-xp-head">+{xp} XP each</div>
      {gains.map((g, i) => (
        <XpRow key={g.defId} gain={g} shownXp={shown[i]} />
      ))}
    </div>
  );
}

function XpRow({ gain, shownXp }: { gain: XpGain; shownXp: number }) {
  const def = getUnitDef(gain.defId);
  const level = levelFromXp(shownXp);
  const need = xpForNext(shownXp);
  const frac = need === null ? 1 : xpIntoLevel(shownXp) / need;
  const startLevel = levelFromXp(gain.before);
  const finalLevel = levelFromXp(gain.after);
  const settled = shownXp >= gain.after;
  const leveled = finalLevel > startLevel;

  const canvasRef = useRef<HTMLCanvasElement>(null);
  const spriteEpoch = useSpriteEpoch();
  useEffect(() => {
    const ctx = canvasRef.current?.getContext("2d");
    if (ctx) renderPortrait(ctx, gain.defId, 36);
  }, [gain.defId, spriteEpoch]);

  return (
    <div className={`xp-row${leveled && settled ? " leveled" : ""}`}>
      <canvas ref={canvasRef} width={36} height={36} className="xp-portrait" />
      <div className="xp-body">
        <div className="xp-name-line">
          <span className="xp-name">{def.name}</span>
          {leveled && settled ? (
            <span className="xp-levelup-tag">LEVEL UP!</span>
          ) : (
            need === null && <span className="xp-max-tag">MAX</span>
          )}
        </div>
        <div className="xp-bar">
          <div className="xp-fill" style={{ width: `${frac * 100}%` }} />
        </div>
        {leveled && settled && (
          <div className="xp-delta">
            HP {Math.round(def.hp * levelStatMultipliers(startLevel).hp)}
            {"→"}
            {Math.round(def.hp * levelStatMultipliers(finalLevel).hp)}
            {" · DMG "}
            {Math.round(def.damage * levelStatMultipliers(startLevel).dmg)}
            {"→"}
            {Math.round(def.damage * levelStatMultipliers(finalLevel).dmg)}
          </div>
        )}
      </div>
      <span className={`xp-level-chip${level >= LEVEL_CAP ? " max" : ""}`}>
        Lv {level}
      </span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Commander XP — one account-wide bar under the unit rows. Same reveal shape
// as useXpReveal but on the COMMANDER curve (its own cap and thresholds), so
// its LEVEL UP fires on commander levels, not unit ones. A fresh level means
// a talent point — the tag says so, pointing the player at the tree.
// ---------------------------------------------------------------------------
function CommanderXpRow({ gain }: { gain: { before: number; after: number } }) {
  // After the unit bars have started moving.
  const [shown] = useXpReveal([gain], 700, commanderLevelFromXp);
  const leveled = commanderLevelFromXp(shown) > commanderLevelFromXp(gain.before);

  const level = commanderLevelFromXp(shown);
  const need = commanderXpForNext(shown);
  const frac = need === null ? 1 : commanderXpIntoLevel(shown) / need;
  return (
    <div className={`xp-row cmd-xp-row${leveled ? " leveled" : ""}`}>
      <span className="cmd-xp-crest" aria-hidden="true">
        <GameIcon name="commander" />
      </span>
      <div className="xp-body">
        <div className="xp-name-line">
          <span className="xp-name">Commander</span>
          {leveled ? (
            <span className="xp-levelup-tag">TALENT POINT!</span>
          ) : (
            need === null && <span className="xp-max-tag">MAX</span>
          )}
        </div>
        <div className="xp-bar">
          <div className="xp-fill" style={{ width: `${frac * 100}%` }} />
        </div>
      </div>
      <span
        className={`xp-level-chip${level >= COMMANDER_LEVEL_CAP ? " max" : ""}`}
      >
        {level}
      </span>
    </div>
  );
}
