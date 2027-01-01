import { useEffect, useRef, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import { titleLabel } from "@/meta/bestiaryRewards";
import type { BattleMode } from "@/hooks/useBattleEngine";
import { playSfx } from "@/audio/sfx";
import { useHomeStatus } from "@/screens/useHomeStatus";
import { KeepCommander } from "@/components/keep/KeepCommander";
import { KeepHome, type HotKey } from "@/components/keep/KeepHome";
import { KeepProfile } from "@/components/keep/KeepProfile";
import { KeepKept } from "@/components/keep/KeepKept";
import { KeepStranger } from "@/components/keep/KeepStranger";
import { lootOwed, nextSeal, strangerDeals, strangerWaits } from "@/meta/seals";
import { getDungeon } from "@/data/dungeons";

interface Props {
  onBattle: (mode: BattleMode, floor?: number, dungeonId?: string) => void;
  /** Fight the stranger beside the gate for the ninth seal (data/yard). */
  onFightStranger: () => void;
  /** Open the Blacksmith's forge — the items home (a full-screen App view). */
  onOpenBlacksmith: () => void;
  /** Open Grubbins' shop (a full-screen App view). */
  onOpenShop: () => void;
  /** Open the quest bulletin board (rendered by AppShell as an overlay). */
  onOpenQuests: () => void;
  /** Open the Dungeon Atlas (rendered by AppShell as an overlay). */
  onOpenAtlas: () => void;
  /** Open Settings. */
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
 * stall, the forge and the Endless pit stand on the floor. KeepHome draws it;
 * this screen decides what each place does, and when it can't be used.
 */
export function HomeScreen({
  onBattle,
  onFightStranger,
  onOpenBlacksmith,
  onOpenShop,
  onOpenQuests,
  onOpenAtlas,
  onOpenSettings,
}: Props) {
  const { save } = useGameState();
  const st = useHomeStatus();
  const seal = nextSeal(save.seals);
  const [editingProfile, setEditingProfile] = useState(false);
  const [showCommander, setShowCommander] = useState(false);
  const [talking, setTalking] = useState(false);
  const [looting, setLooting] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<number | null>(null);

  useEffect(
    () => () => {
      if (toastTimer.current !== null) clearTimeout(toastTimer.current);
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
  // (He leans there until the last word is said: paid, he is out of the save at once.)
  if (strangerWaits(save.seals) || talking) {
    spots.push({
      key: "stranger",
      label: "Talk to the stranger beside the gate",
      go: () => {
        playSfx("uiOpen");
        setTalking(true);
      },
    });
  } else if (lootOwed(save.seals)) {
    // Nobody leans there any more: his chest stands there until something is taken out of it.
    spots.push({
      key: "loot",
      label: "Open the chest beside the gate",
      go: () => {
        playSfx("chestOpen");
        setLooting(true);
      },
    });
  }

  const tap = (spot: Spot) => {
    if (spot.blocked) {
      playSfx("uiDeny");
      say(spot.blocked);
      return;
    }
    spot.go();
  };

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
      {editingProfile && <KeepProfile onClose={() => setEditingProfile(false)} />}
      {showCommander && <KeepCommander onClose={() => setShowCommander(false)} />}
      {talking && (
        <KeepStranger
          onFight={onFightStranger}
          onRift={() => {
            setTalking(false);
            onOpenAtlas();
          }}
          onLoot={() => {
            playSfx("chestOpen");
            setTalking(false);
            setLooting(true);
          }}
          onClose={() => setTalking(false)}
        />
      )}
      {looting && <KeepKept onClose={() => setLooting(false)} />}
    </>
  );

  const alerts: Partial<Record<HotKey, string>> = {
    quests: st.questAlert ? "!" : undefined,
    shop: st.newStock ? "!" : undefined,
    forge: st.forgeable > 0 ? String(st.forgeable) : undefined,
    stranger: strangerDeals(save.seals) ? "!" : undefined,
    loot: "!",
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
        nextSeal={seal ? getDungeon(seal).name.replace(/^The /, "") : undefined}
        notice={toast ?? (st.ready ? "" : NO_WARBAND_HINT)}
        onProfile={openProfile}
        onCommander={openCommander}
        onSettings={onOpenSettings}
      />
      {sheets}
    </>
  );
}
