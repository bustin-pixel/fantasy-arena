import { useEffect, useState } from "react";
import { GameStateProvider, useGameState } from "@/state/GameStateContext";
import { AppShell } from "@/screens/AppShell";
import { PerfOffer } from "@/components/PerfOffer";
import { BattleScreen } from "@/screens/BattleScreen";
import { ShopScreen } from "@/screens/ShopScreen";
import { BlacksmithScreen } from "@/screens/BlacksmithScreen";
import { DevPanel } from "@/components/DevPanel";
import { GuideLayer } from "@/components/guide/GuideLayer";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { pickDungeonTrack, riftMusic, setMusicTrack } from "@/audio/music";
import { RIFT } from "@/data/rift";
import type { BattleMode } from "@/hooks/useBattleEngine";
import { getDungeon } from "@/data/dungeons";
import { whoIsThere } from "@/data/rivals";
import { bossNearness, goDeeper, isBossDepth, makeRun, type DungeonRun } from "@/data/dungeonRun";
import type { TierId } from "@/data/tiers";
import { generateSeed } from "@/utils/rng";
import { dungeonFirst } from "@/boot/dungeonArt";

function Shell() {
  const [view, setView] = useState<"shell" | "battle" | "shop" | "blacksmith">(
    "shell"
  );
  const [battleMode, setBattleMode] = useState<BattleMode>("solo");
  // The active dungeon dive (the RNG "hunt for the boss" descent): floor number
  // + run seed + the rolled boss depth, carried seamlessly across floors WITHOUT
  // bouncing back to the atlas. Null outside a dungeon (arena/endless). The floor
  // number is hidden from the player; it only drives scaling.
  const [run, setRun] = useState<DungeonRun | null>(null);
  const { save, noteBattlePlayed } = useGameState();
  // Snapshot the deck at battle start so mid-battle edits can't mutate it.
  const [activeDeck, setActiveDeck] = useState<string[]>([]);
  // After a dungeon is CLEARED (boss defeated), open the atlas world map on
  // return so its unlock ceremony (a newly-revealed dungeon) plays.
  const [openAtlasWorld, setOpenAtlasWorld] = useState(false);

  const inDungeon = view === "battle" && battleMode === "depths" && run != null;
  const floor = inDungeon ? run.depth : 1;

  // Soundtrack follows the view: hub theme in the shell; battles get the
  // Arena groove or the dungeon's own floor/boss tracks; Grubbins gets his
  // den; the smith gets his forge.
  useEffect(() => {
    if (view === "battle") {
      setMusicTrack(
        battleMode === "depths"
          ? pickDungeonTrack(run?.dungeonId ?? "depths", floor)
          : // Endless borrows the Depths soundtrack for now (per-cycle track
            // rotation is a later polish pass); Arena keeps its groove.
            battleMode === "endless"
            ? pickDungeonTrack("depths", 1)
            : "blackblade"
      );
    } else if (view === "shop") {
      setMusicTrack("shopTheme");
    } else if (view === "blacksmith") {
      setMusicTrack("blacksmithTheme");
    } else {
      setMusicTrack("emberfall");
    }
  }, [view, battleMode, floor, run?.dungeonId]);

  const inRift = inDungeon && run.dungeonId === RIFT.id;
  useEffect(() => riftMusic(inRift), [inRift]);

  // Start a fresh dungeon run at floor 1, at the picked difficulty tier (the
  // atlas "Enter Dungeon" button). The tier is frozen into the run.
  // `key`: the key it is run at, on top of Elite (data/keys).
  const enterDungeon = (dungeonId: string, tier: TierId, key = 0) => {
    dungeonFirst(dungeonId);
    setActiveDeck(save.deck.slice(0, 4));
    setBattleMode("depths");
    // (With whoever is still to be found there, and whoever lies in wait.)
    setRun(makeRun(dungeonId, getDungeon(dungeonId), generateSeed(), tier, key, whoIsThere(save, dungeonId, tier, key)));
    setView("battle");
  };

  // Every return to Home from a battle (any mode, any result) counts once for
  // the new-player guides' pacing: one introduction per battle (meta/guides).
  const leaveBattle = () => {
    noteBattlePlayed();
    setRun(null);
    setView("shell");
  };

  return (
    <>
      {view === "battle" ? (
        battleMode === "depths" && run ? (
          <BattleScreen
            // Re-key per floor (and tier, belt-and-braces) so React mounts a
            // FRESH sim each descent — the seamless walk-off → next-arena
            // hand-off, with no atlas in between.
            key={`${run.dungeonId}:${run.tier}:${run.key}:${run.depth}`}
            deck={activeDeck}
            mode="depths"
            floor={run.depth}
            dungeonId={run.dungeonId}
            encounter={run.encounter}
            tier={run.tier}
            keystone={run.key}
            bandHurt={run.fallen}
            isBoss={isBossDepth(run)}
            nextIsBoss={isBossDepth(run, run.depth + 1)}
            // On the boss floor, skip the fusion-quest rare if the run already
            // met it on a rare-quarry encounter (mutual exclusivity).
            // (Nor if it has company: then it is in a room of its own, data/feuds.)
            suppressQuestRare={run.rareSpawned || (run.feud && isBossDepth(run))}
            feud={run.feud}
            // The previous floor's deploy marks — fields this floor's warband
            // automatically (the march-in). Undefined on floor 1 (manual).
            formation={run.formation}
            roomTurn={run.runSeed}
            roomsSeen={run.rooms}
            mimicMet={run.mimicMet}
            bossNear={bossNearness(run)}
            along={run.along}
            found={run.found}
            stuck={!!run.found && run.stuck.includes(run.found)}
            facing={run.facing}
            before={run.before}
            onContinueDeeper={(_dungeonId, way, formation, map, mimic, fell, outdone) =>
              // Advance in place (data/dungeonRun.goDeeper): the key change above
              // remounts the battle on the next floor.
              setRun((r) => (r ? goDeeper(r, way, { formation, map, mimic, fell, outdone }) : r))
            }
            onExit={leaveBattle}
            onDungeonCleared={() => {
              noteBattlePlayed();
              setRun(null);
              setOpenAtlasWorld(true);
              setView("shell");
            }}
          />
        ) : (
          <BattleScreen
            deck={activeDeck}
            mode={battleMode}
            onExit={leaveBattle}
          />
        )
      ) : view === "shop" ? (
        <ShopScreen onExit={() => setView("shell")} />
      ) : view === "blacksmith" ? (
        <BlacksmithScreen onExit={() => setView("shell")} />
      ) : (
        <AppShell
          onBattle={(mode) => {
            setActiveDeck(save.deck.slice(0, 4));
            setBattleMode(mode);
            setRun(null);
            setView("battle");
          }}
          onEnterDungeon={enterDungeon}
          onOpenShop={() => setView("shop")}
          onOpenBlacksmith={() => setView("blacksmith")}
          openAtlasWorld={openAtlasWorld}
          onAtlasConsumed={() => setOpenAtlasWorld(false)}
        />
      )}
      {/* New-player guides: one layer over every view, so it survives the
          shell / battle / shop / forge swaps (components/guide/GuideLayer). */}
      <GuideLayer />
      {/* Watches everywhere, asks only on the hub (components/PerfOffer). */}
      <PerfOffer show={view === "shell"} />
      {/* Local-only cheats. `import.meta.env.DEV` is a literal `false` in the
          production build, so this branch (and DevPanel) is dropped from the
          deployed bundle — it exists only while running `npm run dev`. */}
      {import.meta.env.DEV && <DevPanel />}
    </>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <GameStateProvider>
        <div className="app-root">
          <Shell />
        </div>
      </GameStateProvider>
    </ErrorBoundary>
  );
}
