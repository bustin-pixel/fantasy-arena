import { useEffect, useRef, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import { ProfilePlate } from "@/components/ProfilePlate";
import { ProfileSheet } from "@/components/ProfileSheet";
import { CommanderSheet } from "@/components/CommanderSheet";
import { titleLabel } from "@/meta/bestiaryRewards";
import type { BattleMode } from "@/hooks/useBattleEngine";
import { playSfx } from "@/audio/sfx";
import { useHomeStatus } from "@/screens/useHomeStatus";
import { HIT, useShellFrame, type HotKey } from "@/components/gatehouse/layout";
import { setGatehouseHot } from "@/components/gatehouse/hot";
import { KeepHome } from "@/components/keep/KeepHome";
import { usePixelArt } from "@/hooks/usePixelArt";

interface Props {
  onBattle: (mode: BattleMode, floor?: number, dungeonId?: string) => void;
  /** Open the Blacksmith's forge — the items home (a full-screen App view). */
  onOpenBlacksmith: () => void;
  /** Open Grubbins' shop (a full-screen App view). */
  onOpenShop: () => void;
  /** Open the quest bulletin board (rendered by AppShell as an overlay). */
  onOpenQuests: () => void;
  /** Open the Dungeon Atlas (rendered by AppShell as an overlay). */
  onOpenAtlas: () => void;
  /** Open Settings. The pixel Home draws its own cog; the hand-drawn one's
   *  belongs to AppShell. */
  onOpenSettings: () => void;
}

const NEED_WARBAND = "Build a warband first: swipe to Collection";
const NO_WARBAND_HINT = "← Swipe to Collection to build your warband";
const TOAST_MS = 2200;

interface Spot {
  key: HotKey;
  label: string;
  /** Can't be used right now: the tap explains why instead. */
  blocked?: string;
  go: () => void;
}

/**
 * The Gatehouse — Home as a place. Tap the gate to descend (the Dungeon
 * Atlas), the red banner for an Arena battle, the board for quests; Grubbins'
 * stall, the forge and the Endless pit stand on the floor. The art is drawn in
 * AppShell's hall (gatehouse/GatehouseScene); this screen lays invisible
 * buttons over it, plus the title and the profile plate with the Commander.
 */
export function HomeScreen({
  onBattle,
  onOpenBlacksmith,
  onOpenShop,
  onOpenQuests,
  onOpenAtlas,
  onOpenSettings,
}: Props) {
  const pixelArt = usePixelArt();
  const { save } = useGameState();
  const st = useHomeStatus();
  const [editingProfile, setEditingProfile] = useState(false);
  const [showCommander, setShowCommander] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<number | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);
  const frame = useShellFrame(rootRef);

  useEffect(
    () => () => {
      if (toastTimer.current !== null) clearTimeout(toastTimer.current);
      setGatehouseHot(null);
    },
    []
  );

  const say = (msg: string) => {
    setToast(msg);
    if (toastTimer.current !== null) clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), TOAST_MS);
  };

  const spots: Spot[] = [
    {
      key: "gate",
      label: "Dungeons: open the Dungeon Atlas",
      blocked: st.ready ? undefined : NEED_WARBAND,
      go: () => {
        playSfx("uiOpen");
        onOpenAtlas();
      },
    },
    {
      key: "quests",
      label: st.questAlert ? "Open Quests (new)" : "Open Quests",
      go: onOpenQuests,
    },
    {
      key: "arena",
      label: "Arena: battle a rival warband",
      blocked: st.ready ? undefined : NEED_WARBAND,
      go: () => {
        playSfx("uiConfirm");
        onBattle("solo");
      },
    },
    {
      key: "shop",
      label: st.newStock ? "Open Shop (new stock)" : "Open Shop",
      go: () => {
        playSfx("uiOpen");
        onOpenShop();
      },
    },
    {
      key: "forge",
      label:
        st.forgeable > 0
          ? `Open the Forge (${st.forgeable} ready to merge)`
          : "Open the Forge",
      go: () => {
        playSfx("uiOpen");
        onOpenBlacksmith();
      },
    },
    {
      key: "endless",
      label: !st.endlessUnlocked
        ? "Endless: clear Depths floor 5 to unlock"
        : st.bestWave > 0
          ? `Endless: best wave ${st.bestWave}`
          : "Endless: survive the endless horde",
      blocked: !st.ready
        ? NEED_WARBAND
        : !st.endlessUnlocked
          ? "Clear Depths floor 5 to unlock Endless"
          : undefined,
      go: () => {
        playSfx("uiConfirm");
        onBattle("endless");
      },
    },
  ];

  const tap = (spot: Spot) => {
    setGatehouseHot(null);
    if (spot.blocked) {
      playSfx("uiDeny");
      say(spot.blocked);
      return;
    }
    spot.go();
  };

  // Light the prop under the pointer (mouse hover, or a finger while pressed).
  const enter = (k: HotKey) => () => setGatehouseHot(k);
  const leave = () => setGatehouseHot(null);

  const openProfile = () => {
    playSfx("uiOpen");
    setEditingProfile(true);
  };
  const openCommander = () => {
    playSfx("uiOpen");
    setShowCommander(true);
  };
  const sheets = (
    <>
      {editingProfile && <ProfileSheet onClose={() => setEditingProfile(false)} />}
      {showCommander && <CommanderSheet onClose={() => setShowCommander(false)} />}
    </>
  );

  if (pixelArt) {
    const alerts: Partial<Record<HotKey, string>> = {
      quests: st.questAlert ? "!" : undefined,
      shop: st.newStock ? "!" : undefined,
      forge: st.forgeable > 0 ? String(st.forgeable) : undefined,
    };
    const title = titleLabel(save.title);
    return (
      <>
        <KeepHome
          places={spots.map((s) => ({ key: s.key, label: s.label, blocked: !!s.blocked, alert: alerts[s.key], go: () => tap(s) }))}
          name={save.username}
          avatarId={save.avatarId}
          wins={save.wins}
          plateLabel={`${save.username}${title ? `, ${title}` : ""}: ${save.wins} wins, ${save.losses} losses. Edit profile`}
          commander={{ level: st.commanderLevel, freePoints: st.freePoints }}
          gold={save.gold}
          shards={save.soulShards}
          endless={{ open: st.endlessUnlocked, best: st.bestWave }}
          notice={toast ?? (st.ready ? "" : NO_WARBAND_HINT)}
          onProfile={openProfile}
          onCommander={openCommander}
          onSettings={onOpenSettings}
        />
        {sheets}
      </>
    );
  }

  return (
    <div className="screen gatehouse" ref={rootRef}>
      <h1 className="title gatehouse-title">Fantasy Arena</h1>

      <ProfilePlate
        compact
        name={save.username}
        avatarId={save.avatarId}
        wins={save.wins}
        losses={save.losses}
        title={titleLabel(save.title)}
        onEdit={openProfile}
        commander={{
          level: st.commanderLevel,
          freePoints: st.freePoints,
          onOpen: openCommander,
        }}
      />

      {!st.ready && (
        <p className="gatehouse-hint">{NO_WARBAND_HINT}</p>
      )}

      {/* Invisible buttons over the art in the hall (same mapping). */}
      <div className="gatehouse-hits">
        {frame &&
          spots.map((spot) => {
            const [x, y, w, h] = HIT[spot.key];
            return (
              <button
                key={spot.key}
                type="button"
                className={`gatehouse-hit ${spot.key}`}
                aria-label={spot.label}
                aria-disabled={spot.blocked ? true : undefined}
                style={{
                  left: frame.ox + x * frame.s,
                  top: frame.oy + y * frame.s,
                  width: w * frame.s,
                  height: h * frame.s,
                }}
                onPointerEnter={enter(spot.key)}
                onPointerLeave={leave}
                onPointerCancel={leave}
                onFocus={(e) => {
                  if (e.currentTarget.matches(":focus-visible")) setGatehouseHot(spot.key);
                }}
                onBlur={() => setGatehouseHot(null)}
                onClick={() => tap(spot)}
              />
            );
          })}
      </div>

      <div className={`gatehouse-toast${toast ? " show" : ""}`} role="status" aria-live="polite">
        {toast}
      </div>

      {sheets}
    </div>
  );
}
