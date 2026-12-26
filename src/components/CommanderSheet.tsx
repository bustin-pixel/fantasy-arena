// ============================================================================
// CommanderSheet — "The War Table", the Commander's talent tree. Opens from
// the Home banner under the profile plate (the detail-overlay modal pattern,
// like the ProfileSheet). Three archetype branches; tapping a node SELECTS it (its
// description and Buy button land in the footer — mobile has no hover), a
// second tap on Buy spends the point via GameStateContext (the tree rules
// live in meta/commander). Respec is a two-tap confirm that costs gold.
// ============================================================================

import { useEffect } from "react";
import { usePixelArt } from "@/hooks/usePixelArt";
import {
  BRANCH_IDS,
  BRANCHES,
  canBuyTalent,
  COMMANDER_LEVEL_CAP,
  pointsSpentInBranch,
  RESPEC_GOLD,
  SPELL_UNLOCK_POINTS,
  SPELLS,
  TIER_GATES,
} from "@/meta/commander";
import { pointsWords, talentsOf, useWarTable } from "@/components/commander/useWarTable";
import { KeepCommander } from "@/components/keep/KeepCommander";

export interface CommanderProps {
  onClose: () => void;
}

/** The pixel War Table, or (with Pixel sprites off) the hand-drawn sheet. */
export function CommanderSheet(props: CommanderProps) {
  return usePixelArt() ? <KeepCommander {...props} /> : <DrawnCommander {...props} />;
}

function DrawnCommander({ onClose }: CommanderProps) {
  const {
    talents, equippedSpell, level, totalPoints, free, xpInto, xpNeed, unlockedSpells, selected, offer, confirmRespec, canRespec,
    close, select, buySelected, respec, pickSpell,
  } = useWarTable(onClose);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("keydown", onKey);
    document.body.classList.add("modal-open");
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.classList.remove("modal-open");
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="detail-overlay" onClick={close}>
      <div
        className="detail-modal commander-sheet"
        role="dialog"
        aria-label="The War Table — Commander talents"
        onClick={(e) => e.stopPropagation()}
      >
        <button className="detail-close" onClick={close} aria-label="Close">
          ✕
        </button>
        <h3 className="profile-sheet-title">The War Table</h3>

        {/* Level + XP into the current level (every battle feeds the pool). */}
        <div className="cmd-head">
          <span
            className={`cmd-level-chip${level >= COMMANDER_LEVEL_CAP ? " max" : ""}`}
          >
            Lv {level}
          </span>
          <div className="cmd-xp-bar" aria-hidden="true">
            <div
              className="cmd-xp-fill"
              style={{
                width: `${xpNeed === null ? 100 : (xpInto / xpNeed) * 100}%`,
              }}
            />
          </div>
          <span className="cmd-xp-label">
            {xpNeed === null ? "MAX" : `${xpInto} / ${xpNeed} XP`}
          </span>
        </div>
        <div className={`cmd-points${free > 0 ? " has-free" : ""}`}>
          {pointsWords(free, totalPoints)}
        </div>

        {/* The three branches. */}
        <div className="cmd-branches">
          {BRANCH_IDS.map((branchId) => {
            const branch = BRANCHES[branchId];
            const inBranch = pointsSpentInBranch(talents, branchId);
            const nodes = talentsOf(branchId);
            return (
              <div
                key={branchId}
                className="cmd-branch"
                style={{ ["--branch" as string]: branch.color }}
              >
                <div className="cmd-branch-name">{branch.label}</div>
                <div className="cmd-branch-pts">{inBranch} pts</div>
                {nodes.map((t) => {
                  const ranks = talents[t.id] ?? 0;
                  const gateMet = inBranch >= TIER_GATES[t.tier];
                  const buyable = canBuyTalent(talents, t.id, totalPoints);
                  return (
                    <button
                      key={t.id}
                      type="button"
                      className={[
                        "cmd-node",
                        t.keystone ? "keystone" : "",
                        ranks >= t.maxRanks ? "maxed" : "",
                        !gateMet ? "gated" : "",
                        buyable ? "buyable" : "",
                        selected?.id === t.id ? "selected" : "",
                      ]
                        .filter(Boolean)
                        .join(" ")}
                      onClick={() => select(t.id)}
                      aria-label={`${t.name}, rank ${ranks} of ${t.maxRanks}`}
                    >
                      <span className="cmd-node-name">{t.name}</span>
                      <span className="cmd-node-ranks" aria-hidden="true">
                        {t.maxRanks > 1
                          ? "●".repeat(ranks) + "○".repeat(t.maxRanks - ranks)
                          : ranks > 0
                            ? "★"
                            : "☆"}
                      </span>
                    </button>
                  );
                })}
              </div>
            );
          })}
        </div>

        {/* Selected-node detail + buy (the mobile "tooltip"). */}
        {selected && offer && (
          <div className="cmd-detail">
            <div className="cmd-detail-name">
              {selected.keystone && (
                <span className="cmd-keystone-tag">KEYSTONE</span>
              )}
              {selected.name}{" "}
              <span className="cmd-detail-ranks">
                {offer.ranks}/{selected.maxRanks}
              </span>
            </div>
            <div className="cmd-detail-desc">{selected.description}</div>
            {offer.gate ? (
              <div className="cmd-detail-gate">{offer.gate}</div>
            ) : (
              <button
                type="button"
                className="btn btn-gold cmd-buy"
                disabled={!offer.buyable}
                onClick={buySelected}
              >
                {offer.label}
              </button>
            )}
          </div>
        )}

        {/* Commander spell: pick among the branches invested deep enough. */}
        <span className="profile-field-label">Commander Spell</span>
        {unlockedSpells.length === 0 ? (
          <p className="profile-title-empty">
            Invest {SPELL_UNLOCK_POINTS} points in a branch to unlock its
            battle spell.
          </p>
        ) : (
          <div className="title-grid" role="listbox" aria-label="Choose a spell">
            {unlockedSpells.map((id) => (
              <button
                key={id}
                type="button"
                role="option"
                aria-selected={equippedSpell === id}
                className={`title-cell${equippedSpell === id ? " selected" : ""}`}
                onClick={() => pickSpell(id)}
                title={SPELLS[id].description}
              >
                {SPELLS[id].name}
              </button>
            ))}
          </div>
        )}

        <div className="detail-footer cmd-footer">
          <button
            type="button"
            className="btn cmd-respec"
            disabled={!canRespec}
            onClick={respec}
          >
            {confirmRespec
              ? "Confirm respec?"
              : `Respec (${RESPEC_GOLD}g)`}
          </button>
          <button className="btn btn-gold" onClick={close}>
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
