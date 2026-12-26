// ============================================================================
// ProfilePlate — the player's identity card: avatar, name, battle record.
// Presentational and reusable on purpose: it reads nothing from context, so a
// future Arena pre-battle screen can render the AI opponent's plate ("Champion
// vs. Gravebane") by passing different props. With onEdit it renders as a
// tappable button (the Home plate); without, as a static card.
// ============================================================================

import { useEffect, useRef } from "react";
import { renderPortrait } from "@/engine/Renderer";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { DEFAULT_AVATAR_ID, getAvatar } from "@/meta/avatars";
import { GameIcon } from "@/components/icons/GameIcon";

/** Round canvas-rendered profile icon. Unknown ids fall back to the default
 *  face rather than a blank circle (belt-and-braces — migrateSave should have
 *  sanitized already). */
export function AvatarPortrait({
  avatarId,
  size = 52,
}: {
  avatarId: string;
  size?: number;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const avatar = getAvatar(avatarId) ?? getAvatar(DEFAULT_AVATAR_ID)!;

  const spriteEpoch = useSpriteEpoch();
  useEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (ctx) renderPortrait(ctx, avatar.portraitDefId, size);
  }, [avatar.portraitDefId, size, spriteEpoch]);

  return (
    <span
      className="avatar-frame"
      style={{ width: size, height: size }}
      aria-hidden="true"
    >
      <canvas ref={ref} width={size} height={size} className="avatar-canvas" />
    </span>
  );
}

interface Props {
  name: string;
  avatarId: string;
  wins: number;
  losses: number;
  /** Equipped cosmetic title LABEL (already resolved — meta/bestiaryRewards
   *  titleLabel), or null to show none. Earned by boss first-kills and a
   *  complete bestiary. */
  title?: string | null;
  /** Present = this is the player's own editable plate (adds the pencil hint,
   *  chevron, and button semantics). */
  onEdit?: () => void;
  /** The small one-line plate (the Gatehouse's): a smaller face and the
   *  record as "W wins · L losses". */
  compact?: boolean;
  /** Adds the Commander crest — "Lv N", plus a pip while talent points wait
   *  — as its own button at the plate's right end (opens the War Table). */
  commander?: CommanderCrest;
}

export interface CommanderCrest {
  level: number;
  /** Unspent talent points; > 0 shows the pip. */
  freePoints: number;
  onOpen: () => void;
}

function Crest({ level, freePoints, onOpen }: CommanderCrest) {
  return (
    <button
      type="button"
      className="profile-crest"
      onClick={onOpen}
      aria-label={
        freePoints > 0
          ? `Commander, level ${level}, ${freePoints} talent point${freePoints === 1 ? "" : "s"} to spend`
          : `Commander, level ${level}`
      }
    >
      <span className="profile-crest-icon" aria-hidden="true">
        <GameIcon name="commander" />
      </span>
      <span className="profile-crest-lv">Lv {level}</span>
      {freePoints > 0 && (
        <span className="profile-crest-pip" aria-hidden="true">
          {freePoints}
        </span>
      )}
    </button>
  );
}

export function ProfilePlate({
  name,
  avatarId,
  wins,
  losses,
  title,
  onEdit,
  compact,
  commander,
}: Props) {
  const total = wins + losses;
  const winRate = total === 0 ? 0 : Math.round((wins / total) * 100);

  if (compact) {
    const main = (
      <>
        <AvatarPortrait avatarId={avatarId} size={36} />
        <span className="profile-plate-main">
          <span className="profile-name-row">
            <span className="profile-name">{name}</span>
            {onEdit && (
              <span className="profile-edit-hint" aria-hidden="true">
                ✎
              </span>
            )}
          </span>
          <span className="profile-record">
            {title && <span className="profile-title">{title} · </span>}
            {wins} {wins === 1 ? "win" : "wins"} · {losses} {losses === 1 ? "loss" : "losses"}
          </span>
        </span>
      </>
    );
    return (
      <div className={`profile-plate compact${onEdit ? " editable" : ""}`}>
        {onEdit ? (
          <button
            type="button"
            className="profile-plate-edit"
            onClick={onEdit}
            aria-label={`Edit profile — ${name}`}
          >
            {main}
          </button>
        ) : (
          <span className="profile-plate-edit">{main}</span>
        )}
        {commander && <Crest {...commander} />}
      </div>
    );
  }

  const body = (
    <>
      <AvatarPortrait avatarId={avatarId} />
      <span className="profile-plate-main">
        <span className="profile-name-row">
          <span className="profile-name">{name}</span>
          {onEdit && (
            <span className="profile-edit-hint" aria-hidden="true">
              ✎
            </span>
          )}
        </span>
        {title && <span className="profile-title">{title}</span>}
        <span className="profile-stats">
          <span className="profile-stat">
            <b>{wins}</b> wins
          </span>
          <span className="profile-stat">
            <b>{losses}</b> losses
          </span>
          <span className="profile-stat">
            <b>{winRate}%</b> win rate
          </span>
        </span>
      </span>
      {onEdit && (
        <span className="profile-chevron" aria-hidden="true">
          ›
        </span>
      )}
    </>
  );

  if (!onEdit) return <div className="profile-plate">{body}</div>;
  return (
    <button
      type="button"
      className="profile-plate editable"
      onClick={onEdit}
      aria-label={`Edit profile — ${name}`}
    >
      {body}
    </button>
  );
}
