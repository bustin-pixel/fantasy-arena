// ============================================================================
// QuestBoardSheet — the bulletin board. An overlay sheet (the DungeonMapSheet
// pattern: .detail-overlay backdrop, Escape close, body scroll freeze —
// automatically exempt from the pager swipe).
//
// Offers are always DERIVED from (day, refreshes) via meta/quests (never
// stored); accepted quests live in the save and tick from battle results.
// Claiming follows grant-then-reveal: the chest is rolled and the save fold
// committed FIRST, then the ceremony plays — closing mid-animation loses
// nothing.
// ============================================================================

import { useEffect } from "react";
import { usePixelArt } from "@/hooks/usePixelArt";
import {
  describeQuest,
  WELCOME_QUEST_ID,
  WELCOME_QUEST_TITLE,
  questLocation,
  type QuestNotice,
} from "@/meta/quests";
import { describeWeekly, isFinalStage, sweepEarned } from "@/meta/questCycles";
import { QUEST_ACTIVE_MAX, WEEKLY_SWEEP_CHEST_TIER } from "@/meta/economy";
import { ITEM_LINES, makeItemKey } from "@/data/items";
import { ItemIcon } from "@/components/ItemIcon";
import { ChestLoot } from "@/components/ChestLoot";
import { RARITIES } from "@/data/rarities";
import { ChestSprite } from "@/components/ChestSprite";
import { CHEST_LABEL } from "@/components/RewardPanel";
import { GameIcon } from "@/components/icons/GameIcon";
import { KeepQuests } from "@/components/keep/KeepQuests";
import { DIFFICULTY_LABEL, KIND_TITLE, TAB_LABEL, useQuestBoard, WEEKLY_TITLE, type BoardTab, type Ceremony } from "@/components/quests/useQuestBoard";
import { playSfx } from "@/audio/sfx";

export interface QuestBoardProps {
  onClose: () => void;
}

/** The pixel notice board, or (with Pixel sprites off) the hand-drawn sheet. */
export function QuestBoardSheet(props: QuestBoardProps) {
  return usePixelArt() ? <KeepQuests {...props} /> : <DrawnQuestBoard {...props} />;
}

function DrawnQuestBoard({ onClose }: QuestBoardProps) {
  const {
    save, offers, active, weekly, saga, theme, stage, pendingPick, slotsFree, tabAlert, cost, canRefresh,
    tab, setTab, confirmAbandon, setConfirmAbandon, ceremony, setCeremony,
    accept, refresh, abandonQuest, claim, claimWeekly, claimSweep, claimStage, resolveRelicPick,
  } = useQuestBoard();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    document.body.classList.add("modal-open");
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.classList.remove("modal-open");
    };
  }, [onClose]);

  return (
    <div className="detail-overlay" onClick={onClose}>
      <div
        className="detail-modal quest-board"
        role="dialog"
        aria-label="Quest Board"
        onClick={(e) => e.stopPropagation()}
      >
        <button className="detail-close" onClick={onClose} aria-label="Close">
          ✕
        </button>
        <div className="quest-board-head">
          <span className="quest-board-title">Bulletin Board</span>
          <span className="quest-board-gold">
            <GameIcon name="gold" /> {save.gold.toLocaleString()}
          </span>
        </div>

        {/* Pinned ABOVE the tabs, not inside one: an unresolved relic is a
            reward already paid for, and burying it behind a tab would make it
            easier to forget than it was as a stacked section. */}
        {pendingPick && (
          <div className="quest-board-pinned">
            <div className="quest-card saga">
              <div className="quest-card-top">
                <span className="quest-card-title">Choose Your Relic</span>
              </div>
              <div className="quest-card-ask">
                The Reliquary is open. Keep one:
              </div>
              <div className="relic-pick-row">
                {pendingPick.options.map((lineId) => {
                  const line = ITEM_LINES[lineId];
                  return (
                    <button
                      key={lineId}
                      type="button"
                      className="relic-pick"
                      onClick={() => {
                        playSfx("unlockFanfare");
                        resolveRelicPick(lineId);
                      }}
                    >
                      {/* You're choosing between three relics — show what
                          they look like, not just what they're called. */}
                      <ItemIcon
                        itemKey={makeItemKey(lineId, pendingPick.quality, 1)}
                        size={44}
                        hideStars
                      />
                      <span
                        className="relic-pick-name"
                        style={{ color: RARITIES[pendingPick.quality].color }}
                      >
                        {line?.name ?? lineId}
                      </span>
                      <span className="relic-pick-sub">
                        {pendingPick.quality} ★1
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        <div className="quest-tabs" role="tablist" aria-label="Quest cadence">
          {(["daily", "weekly", "monthly"] as BoardTab[]).map((t) => (
            <button
              key={t}
              type="button"
              role="tab"
              aria-selected={tab === t}
              className={`quest-tab${tab === t ? " active" : ""}`}
              onClick={() => {
                if (t === tab) return;
                playSfx("uiTap");
                setTab(t);
              }}
            >
              {TAB_LABEL[t]}
              {tabAlert[t] && <span className="quest-tab-dot" />}
            </button>
          ))}
        </div>

        {/* key={tab} remounts the scroller so a switch always lands at the top
            rather than inheriting the previous tab's scroll offset. */}
        <div className="quest-board-body" key={tab}>
          {tab === "daily" && active.length > 0 && (
            <section>
              <h3 className="quest-section-title">
                Accepted ({active.length}/{QUEST_ACTIVE_MAX})
              </h3>
              {active.map((q) => {
                const done = q.progress >= q.goal;
                const frac = Math.min(1, q.progress / q.goal);
                return (
                  <div
                    key={q.id}
                    className={`quest-card active${done ? " complete" : ""}`}
                  >
                    <div className="quest-card-top">
                      <span className="quest-card-title">
                        {q.id === WELCOME_QUEST_ID
                          ? WELCOME_QUEST_TITLE
                          : KIND_TITLE[q.kind]}
                      </span>
                      <span className={`quest-stamp ${q.difficulty}`}>
                        {done ? "COMPLETE" : DIFFICULTY_LABEL[q.difficulty]}
                      </span>
                    </div>
                    <div className="quest-card-ask">{describeQuest(q)}</div>
                    <WhereLine notice={q} />
                    <div className="quest-progress">
                      <div className="quest-progress-bar">
                        <div
                          className="quest-progress-fill"
                          style={{ width: `${frac * 100}%` }}
                        />
                      </div>
                      <span className="quest-progress-num">
                        {Math.min(q.progress, q.goal)} / {q.goal}
                      </span>
                    </div>
                    <RewardLine notice={q} />
                    <div className="quest-card-actions">
                      {done ? (
                        <button
                          type="button"
                          className="quest-btn claim"
                          onClick={() => claim(q)}
                        >
                          Claim
                        </button>
                      ) : confirmAbandon === q.id ? (
                        <>
                          <span className="quest-abandon-ask">Abandon?</span>
                          <button
                            type="button"
                            className="quest-btn danger"
                            onClick={() => {
                              playSfx("uiDeny");
                              setConfirmAbandon(null);
                              abandonQuest(q.id);
                            }}
                          >
                            Yes
                          </button>
                          <button
                            type="button"
                            className="quest-btn"
                            onClick={() => {
                              playSfx("uiTap");
                              setConfirmAbandon(null);
                            }}
                          >
                            No
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          className="quest-btn subtle"
                          onClick={() => {
                            playSfx("uiTap");
                            setConfirmAbandon(q.id);
                          }}
                        >
                          Abandon
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </section>
          )}

          {tab === "daily" && (
          <section>
            <div className="quest-offers-head">
              <h3 className="quest-section-title">Notices</h3>
              <button
                type="button"
                className="quest-btn refresh"
                disabled={!canRefresh}
                onClick={refresh}
                title="Replace the pinned notices"
              >
                Refresh{" "}
                {cost > 0 ? (
                  <>
                    (<GameIcon name="gold" /> {cost})
                  </>
                ) : (
                  "(Free)"
                )}
              </button>
            </div>
            {offers.length === 0 && (
              <p className="quest-empty">
                The board is bare — new notices are pinned each day.
              </p>
            )}
            {offers.map((n) => (
              <div key={n.id} className="quest-card">
                <div className="quest-card-top">
                  <span className="quest-card-title">{KIND_TITLE[n.kind]}</span>
                  <span className={`quest-stamp ${n.difficulty}`}>
                    {DIFFICULTY_LABEL[n.difficulty]}
                  </span>
                </div>
                <div className="quest-card-ask">{describeQuest(n)}</div>
                <WhereLine notice={n} />
                <RewardLine notice={n} />
                <div className="quest-card-actions">
                  <button
                    type="button"
                    className="quest-btn accept"
                    disabled={!slotsFree}
                    onClick={() => accept(n)}
                  >
                    {slotsFree ? "Accept" : "Slots full"}
                  </button>
                </div>
              </div>
            ))}
          </section>
          )}

          {tab === "weekly" && (
          <section>
            <h3 className="quest-section-title">
              Contracts <span className="quest-section-note">resets Monday</span>
            </h3>
            {weekly.quests.map((q) => {
              const claimed = weekly.claimed.includes(q.id);
              const done = q.progress >= q.goal;
              const frac = Math.min(1, q.progress / q.goal);
              return (
                <div
                  key={q.id}
                  className={`quest-card weekly${done ? " complete" : ""}${
                    claimed ? " collected" : ""
                  }`}
                >
                  <div className="quest-card-top">
                    <span className="quest-card-title">
                      {WEEKLY_TITLE[q.kind]}
                    </span>
                    <span className="quest-stamp weekly">
                      {claimed ? "COLLECTED" : done ? "COMPLETE" : "Weekly"}
                    </span>
                  </div>
                  <div className="quest-card-ask">{describeWeekly(q)}</div>
                  <div className="quest-progress">
                    <div className="quest-progress-bar">
                      <div
                        className="quest-progress-fill"
                        style={{ width: `${frac * 100}%` }}
                      />
                    </div>
                    <span className="quest-progress-num">
                      {Math.min(q.progress, q.goal).toLocaleString()} /{" "}
                      {q.goal.toLocaleString()}
                    </span>
                  </div>
                  <div className="quest-reward-line">
                    <span className="quest-reward-gold">
                      <GameIcon name="gold" /> {q.gold}
                    </span>
                    <span className={`quest-reward-chest tier-${q.chestTier}`}>
                      {CHEST_LABEL[q.chestTier]}
                    </span>
                  </div>
                  {done && !claimed && (
                    <div className="quest-card-actions">
                      <button
                        type="button"
                        className="quest-btn claim"
                        onClick={() => claimWeekly(q)}
                      >
                        Claim
                      </button>
                    </div>
                  )}
                </div>
              );
            })}

            {/* The sweep: all contracts cleared pays a Dragon's Hoard. */}
            <div
              className={`quest-card sweep${
                weekly.sweepClaimed ? " collected" : ""
              }`}
            >
              <div className="quest-card-top">
                <span className="quest-card-title">Weekly Sweep</span>
                <span className="quest-stamp sweep">
                  {weekly.sweepClaimed ? "COLLECTED" : "Bonus"}
                </span>
              </div>
              <div className="quest-card-ask">
                Complete every contract this week
              </div>
              <div className="quest-sweep-pips">
                {weekly.quests.map((q) => (
                  <span
                    key={q.id}
                    className={`quest-sweep-pip${
                      weekly.claimed.includes(q.id) ? " lit" : ""
                    }`}
                  />
                ))}
              </div>
              <div className="quest-reward-line">
                <span
                  className={`quest-reward-chest tier-${WEEKLY_SWEEP_CHEST_TIER}`}
                >
                  {CHEST_LABEL[WEEKLY_SWEEP_CHEST_TIER]}
                </span>
              </div>
              {sweepEarned(weekly) && (
                <div className="quest-card-actions">
                  <button
                    type="button"
                    className="quest-btn claim"
                    onClick={claimSweep}
                  >
                    Claim
                  </button>
                </div>
              )}
            </div>
          </section>
          )}

          {tab === "monthly" && (
          <section>
            <h3 className="quest-section-title">
              Saga of the Month{" "}
              <span className="quest-section-note">resets on the 1st</span>
            </h3>
            <div className="quest-card saga">
              <div className="quest-card-top">
                <span className="quest-card-title">{theme.title}</span>
                <span className="quest-saga-dots">
                  {theme.stages.map((_, i) => (
                    <span
                      key={i}
                      className={`quest-saga-dot${
                        i < saga.stage ? " done" : i === saga.stage ? " live" : ""
                      }`}
                    />
                  ))}
                </span>
              </div>
              <div className="quest-card-where">{theme.flavor}</div>
              {stage ? (
                <>
                  <div className="quest-card-ask">
                    Stage {saga.stage + 1} of {theme.stages.length} — {stage.desc}
                  </div>
                  <div className="quest-progress">
                    <div className="quest-progress-bar">
                      <div
                        className="quest-progress-fill"
                        style={{
                          width: `${
                            Math.min(1, saga.progress / stage.goal) * 100
                          }%`,
                        }}
                      />
                    </div>
                    <span className="quest-progress-num">
                      {Math.min(saga.progress, stage.goal).toLocaleString()} /{" "}
                      {stage.goal.toLocaleString()}
                    </span>
                  </div>
                  <div className="quest-reward-line">
                    {isFinalStage(saga) ? (
                      <span className="quest-reward-chest tier-legendary">
                        {CHEST_LABEL.legendary}
                      </span>
                    ) : (
                      <>
                        <span className="quest-reward-gold">
                          <GameIcon name="gold" /> {stage.gold}
                        </span>
                        {stage.shards > 0 && (
                          <span className="quest-reward-shards">
                            {stage.shards} Soul Shards
                          </span>
                        )}
                      </>
                    )}
                  </div>
                  {saga.progress >= stage.goal && (
                    <div className="quest-card-actions">
                      <button
                        type="button"
                        className="quest-btn claim"
                        onClick={claimStage}
                      >
                        Claim
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <div className="quest-card-ask">
                  Saga complete — a new tale begins on the 1st.
                </div>
              )}
            </div>
          </section>
          )}
        </div>

        {ceremony && (
          <ClaimCeremony
            ceremony={ceremony}
            onPhase={(phase) => setCeremony((c) => (c ? { ...c, phase } : c))}
            onDone={() => setCeremony(null)}
          />
        )}
      </div>
    </div>
  );
}

/** The pay line on a card: flat gold + the chest tier it awards. */
/** "Found in …" under a slay bounty's ask. A bounty names a monster, so the
 *  card should also say where to hunt it — otherwise the only way to find out
 *  is to guess a dungeon. Renders nothing for the kinds that name a mode
 *  rather than a monster. */
function WhereLine({ notice }: { notice: QuestNotice }) {
  const where = questLocation(notice);
  if (!where) return null;
  return <div className="quest-card-where">Found in {where}</div>;
}

function RewardLine({ notice }: { notice: QuestNotice }) {
  return (
    <div className="quest-reward-line">
      <span className="quest-reward-gold">
        <GameIcon name="gold" /> {notice.gold}
      </span>
      <span className={`quest-reward-chest tier-${notice.chestTier}`}>
        {CHEST_LABEL[notice.chestTier]}
      </span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Claim ceremony — gold line + the tap-to-open chest, over the board. Pure
// presentation: everything was granted before this mounted.
// ---------------------------------------------------------------------------

function ClaimCeremony({
  ceremony,
  onPhase,
  onDone,
}: {
  ceremony: Ceremony;
  onPhase: (phase: Ceremony["phase"]) => void;
  onDone: () => void;
}) {
  const { title, gold, chestTier, contents, phase } = ceremony;
  return (
    // Everything was granted before the veil went up, so dismissing at any
    // point (except mid lid-swing) is loss-free.
    <div
      className="quest-ceremony"
      onClick={() => phase !== "opening" && onDone()}
    >
      <div
        className="quest-ceremony-inner"
        onClick={(e) => {
          // Once the loot is up, a tap ANYWHERE dismisses — including on the
          // panel itself, which otherwise swallows the backdrop's handler.
          // Before that the tap belongs to the chest, so it must not close.
          e.stopPropagation();
          if (phase === "open") onDone();
        }}
      >
        <div className="quest-ceremony-title">{title}</div>
        {/* Once the lid lands the chest gives way to its loot, standing where
            the chest stood — the floor's reveal, minus the overlap a panel
            would suffer from floating it upward. */}
        {phase !== "open" && (
          <button
            type="button"
            className={`reward-chest${phase === "closed" ? "" : " opened"}`}
            onClick={() => phase === "closed" && onPhase("opening")}
            aria-label={`Open ${CHEST_LABEL[chestTier]}`}
          >
            <ChestSprite
              tier={chestTier}
              opening={phase !== "closed"}
              onOpened={() => onPhase("open")}
            />
            <span className="reward-chest-label">
              {phase === "closed"
                ? `Open ${CHEST_LABEL[chestTier]}`
                : CHEST_LABEL[chestTier]}
            </span>
          </button>
        )}
        {phase === "open" && (
          <>
            {/* The flat contract gold rides INSIDE the reveal's single total,
                so the ceremony never shows two gold figures. */}
            <ChestLoot contents={contents} iconSize={48} extraGold={gold} />
            <div className="chest-loot-hint">tap to continue</div>
          </>
        )}
      </div>
    </div>
  );
}

