import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import type { FormationMark, ItemLoadouts } from "@/types";
import { useBattleEngine, type BattleMode, type RoomSurvivors } from "@/hooks/useBattleEngine";
import { CHEST_POINT, type OutroDir } from "@/hooks/OutroCinematic";
import { GIANT_GONE } from "@/engine/RiftFx";
import { NINTH_SIGN, sealBeats, sealSec } from "@/engine/SealFx";
import { BOSS_LINES, STRANGER } from "@/data/sealStory";
import { getUnitDef } from "@/data/units";
import { lootOwed, sealAtStake, sealNews, wonOn, type SealNews } from "@/meta/seals";
import { KING_ON_HIS_SON, kingRise, RIFT, riftWay } from "@/data/rift";
import { kingLast, kingSays } from "@/data/kingStory";
import { YARD } from "@/data/yard";
import { ExitChoiceOverlay } from "@/components/ExitChoiceOverlay";
import { preloadPathSigns } from "@/assets/arenaArt";
import { DelveGuide } from "@/components/guide/DelveGuide";
import { getSettings, lowGraphics } from "@/state/settings";
import { useWakeLock } from "@/hooks/useWakeLock";
import { WAR_MARK } from "@/components/battle/art";
import { useWarFit, WarScale } from "@/components/battle/parts";
import { ownsGear, WarBagButton, WarBagSheet } from "@/components/battle/WarBag";
import { KeepUnit } from "@/components/keep/KeepUnit";
import { KeepKept } from "@/components/keep/KeepKept";
import { RiseOver } from "@/components/keep/KeepRise";
import { amount } from "@/components/pixel/page";
import { addPieces, filledBy, type HeartSave } from "@/meta/promotion";
import { KeepScale } from "@/components/keep/parts";
import { WarBar } from "@/components/battle/WarBar";
import { WarBoons } from "@/components/battle/WarBoons";
import { WarFloorLoot } from "@/components/battle/WarFloorLoot";
import { WarHud, WarLair, WarNews, WarWords } from "@/components/battle/WarHud";
import { WarAsk } from "@/components/battle/WarAsk";
import { WarDeal } from "@/components/battle/WarDeal";
import { WarKing } from "@/components/battle/WarKing";
import { WarTalk } from "@/components/battle/WarTalk";
import { FEUD_CHANCE, FEUDS, wonBy } from "@/data/feuds";
import { givesIn, metAs, rivalOf, type RivalId } from "@/data/rivals";
import { raceWon } from "@/engine/KillRace";
import { survivorOf, underBoss } from "@/data/survivors";
import { WarResult, type WayOn } from "@/components/battle/WarResult";
import { WarTip } from "@/components/battle/WarTip";
import { WarSides } from "@/components/battle/WarSides";
import { WarTray } from "@/components/battle/WarTray";
import {
  FIELD_HEIGHT,
  FIELD_WIDTH,
  PLAYER_ZONE,
  fieldTransform,
} from "@/utils/constants";
import { clamp } from "@/utils/math";
import { useGameState } from "@/state/GameStateContext";
import {
  endlessBestWave,
  highestClearedFloorOf,
  isTierCleared,
  speedsOpen,
} from "@/state/persistence";
import { keyAfterLoss } from "@/data/keys";
import { TIER_LABEL, type TierId } from "@/data/tiers";
import { resultWords } from "@/meta/resultWords";
import {
  computeBattleRewards,
  computeTreasureRewards,
  sackChest,
  type BattleRewards,
  type ChestResult,
} from "@/meta/rewards";
import {
  assignOmens,
  isHoard,
  showcaseOmens,
  withMap,
  type EncounterKind,
  type OmenArrow,
} from "@/data/encounters";
import { roomSecret, type RoomSecret } from "@/data/roomSecrets";
import type { GuestFate } from "@/engine/RoomGuests";
import type { BossNear } from "@/engine/ClawMarks";
import { bossStirs } from "@/audio/behindTheGate";
import { DELVE, firstHoardOwed, firstItemOwed, firstPathsOwed } from "@/meta/guides";
import { ITEM_PITY_THRESHOLD } from "@/meta/economy";
import {
  ceremonyStep,
  type CeremonyCtx,
  type CeremonyEffect,
  type CeremonyEvent,
  type CeremonyStage,
} from "@/hooks/ceremony";
import { getDungeon } from "@/data/dungeons";
import { averageDeckLevel, levelFromXp } from "@/meta/leveling";
import { payUnits } from "@/meta/stones";
import { paysDouble } from "@/meta/battleGrant";
import { buildSlayerBonusTable } from "@/meta/slayer";
import { arenaQualities, type Qualities } from "@/data/promotions";
import { useWardrobe } from "@/hooks/useWardrobe";
import {
  addCommanderXp,
  commanderInBattle,
  type CommanderMods,
} from "@/meta/commander";
import { generateSeed } from "@/utils/rng";
import { monthIndexLocal, weekIndexLocal } from "@/meta/shop";
import { playStinger, setMusicTrack } from "@/audio/music";
import { playSfx, type SfxKey } from "@/audio/sfx";

/** The least a finger covers, CSS pixels across. */
const FINGER_PX = 48;
const NOBODY: readonly string[] = [];
/** A long press: so long, and the finger no farther from where it came down. */
const HOLD_MS = 420;
const HOLD_SLIP_PX = 14;

interface Props {
  deck: string[];
  onExit: () => void;
  /** Solo allows fast-forward; PVP hides it and locks the sim to 1×. */
  mode?: BattleMode;
  /** Depths floor being descended (ignored outside "depths"). */
  floor?: number;
  /** Which dungeon is being descended (ignored outside "depths"). */
  dungeonId?: string;
  /** This floor's encounter flavor, from the omen the player picked leaving the
   *  previous floor ("normal" for a plain launch). Ignored outside "depths". */
  encounter?: EncounterKind;
  /** Whether THIS floor is the boss lair (the RNG "hunt for the boss" descent).
   *  Drives the boss wave, the boss reward, and the Dungeon-Cleared beat. */
  isBoss?: boolean;
  /** Whether the NEXT floor is the boss lair — the exit choice collapses to a
   *  single "Enter the Lair" telegraph instead of the three omen paths. */
  nextIsBoss?: boolean;
  /** The run already met its fusion-quest rare on a rare-quarry encounter: the
   *  boss floor skips its rare roll, and no further rare quarry is offered. */
  suppressQuestRare?: boolean;
  /** Difficulty tier this dungeon run is fought at (Normal/Hard/Elite) — a
   *  match input frozen for the whole run, like the level map. Shifts monster
   *  levels + grades the rewards. Ignored outside "depths". */
  tier?: TierId;
  /** The key the run is at, on top of Elite (data/keys), 0 = none; and whether anybody of the
   *  warband has fallen on an earlier floor of it. */
  keystone?: number;
  bandHurt?: boolean;
  /** This floor's march-in marks — the previous floor's deploy positions, so
   *  the warband auto-fields on entry (depths floors 2+). Absent = floor 1 /
   *  manual placement. Frozen at mount, a match input like unitLevels. */
  formation?: FormationMark[];
  /** Which way round this descent goes through the dungeon's rooms. */
  roomTurn?: number;
  /** How many treasure rooms this run has come to, this one with them: the more, the
   *  likelier one of the chests is none (data/roomSecrets). */
  roomsSeen?: number;
  /** An earlier room of this run had a mimic: no path leads to a treasure room any more. */
  mimicMet?: boolean;
  /** How near the run's boss is (data/dungeonRun: bossNearness). */
  bossNear?: BossNear;
  /** Who has been found on the way down and walks along (data/survivors), and who is found in this room. */
  along?: readonly string[];
  found?: string | null;
  /** …but cannot be helped; who lies in wait in it instead (data/rivals), beaten how often before. */
  stuck?: boolean;
  facing?: RivalId | null;
  /** The rare one of this dungeon has company (data/feuds). */
  feud?: boolean;
  before?: number;
  /** Post-victory "continue deeper" (depths, non-boss floor): the warband
   *  gathers, the player picks an exit archway (its OMEN sets the next floor's
   *  encounter) or enters the lair, the band walks out, and App advances the
   *  run to the next floor IN PLACE (no atlas). Absent = plain Return to Hub.
   *  `formation` is this floor's deploy marks, carried forward for the march-in;
   *  `map`: the goblin's map was won here, so a boss who was next waits a floor;
   *  `mimic`: there was one here, so this run has had its last treasure room;
   *  `fell`: somebody of the warband fell here; `outdone`: who was met here does not come along after
   *  all (the Orc had more kills). */
  onContinueDeeper?: (
    dungeonId: string,
    way: OmenArrow,
    formation: FormationMark[] | null,
    map: boolean,
    mimic: boolean,
    fell: boolean,
    outdone: boolean
  ) => void;
  /** The boss on THIS floor was defeated — the dungeon is cleared. Shown after
   *  the Dungeon-Cleared beat; App ends the run and returns to the atlas. */
  onDungeonCleared?: (dungeonId: string) => void;
}

export function BattleScreen({
  deck,
  onExit,
  mode = "solo",
  floor = 1,
  dungeonId = "depths",
  encounter = "normal",
  isBoss = false,
  nextIsBoss = false,
  suppressQuestRare = false,
  tier = "normal",
  keystone = 0,
  bandHurt = false,
  formation,
  roomTurn = 0,
  roomsSeen = 0,
  mimicMet = false,
  bossNear = 0,
  along = NOBODY,
  found = null,
  stuck = false,
  facing = null,
  feud = false,
  before = 0,
  onContinueDeeper,
  onDungeonCleared,
}: Props) {
  const { save, qualities, recordResult, grantBattleRewards, grantChest, markGuidesSeen, equipItem, unequipItem, spendStone, dropKey, hearKing, meet } = useGameState();
  // Frozen at mount (useState initializers): the pre-battle XP snapshot and
  // the level map the match runs at. MUST NOT re-derive from live `save` —
  // the post-battle XP grant would change them and re-create the match under
  // the results screen. xpAtStart also feeds the results screen's bars.
  // (Every unit's, not just the band's: the best of them sets where double XP stops.)
  const [xpAtStart] = useState(() => ({ unitXp: save.unitXp, xpBoost: save.xpBoost }));
  // Commander pool snapshot, frozen for the same reason as xpAtStart.
  const [commanderXpAtStart] = useState<number>(() => save.commanderXp);
  const [unitLevels] = useState<Record<string, number>>(() =>
    Object.fromEntries(deck.map((id) => [id, levelFromXp(save.unitXp[id] ?? 0)]))
  );
  // Who of them has been promoted, and is so here. (Its own rule for the arena is the
  // engine's too: MatchController.)
  const [unitQuality] = useState<Qualities>(() => (mode === "solo" ? arenaQualities(deck, qualities) : mode === "pvp" ? {} : qualities));
  useWardrobe(unitQuality);
  // What the Fallen King has to say, the first time on each difficulty: all of it. And on the edge, before what comes up after him.
  const [inThroneRoom] = useState(() => mode === "depths" && dungeonId === RIFT.id && floor === RIFT.floors);
  const [kingStory] = useState(() => inThroneRoom && !save.kingHeard.includes(tier));
  const [lastWords] = useState(() => (inThroneRoom ? kingLast(tier, save.kingLast.includes(tier), wonOn(save.dungeons, RIFT.id, tier)) : null));
  const [kingWords] = useState(() => kingSays(tier, !kingStory, wonOn(save.dungeons, RIFT.id, tier), suppressQuestRare ? KING_ON_HIS_SON : undefined));
  const [bossRise] = useState(() => (mode === "depths" && dungeonId === RIFT.id ? kingRise(save.hearts.won, tier) : 0));
  // Equipped items, frozen at mount like unitLevels — a match input. Only the
  // fielded deck's entries matter; the sim resolves + bakes them at deploy.
  const [itemLoadouts] = useState<ItemLoadouts>(() =>
    Object.fromEntries(
      deck.filter((id) => save.loadouts[id]).map((id) => [id, save.loadouts[id]])
    )
  );
  // The march-in marks for this floor, frozen at mount (a match input like the
  // levels/items above): null on floor 1, else the previous floor's deploy spots.
  const [formationAtMount] = useState<FormationMark[] | null>(
    () => formation ?? null
  );
  // Compendium slayer table, frozen at mount like unitLevels: this match's
  // kills land in the save at resolution and pay out from the NEXT match.
  const [slayerBonuses] = useState<Record<string, number>>(() =>
    buildSlayerBonusTable(save.monsterKills)
  );
  // Commander talents resolved once at mount (a match input like the levels —
  // XP earned this battle levels the commander for the NEXT one).
  const [commanderMods] = useState<CommanderMods | null>(() =>
    commanderInBattle(save).mods
  );
  // The equipped commander spell, frozen at mount (its cast is a logged input).
  const [commanderSpell] = useState(() => commanderInBattle(save).spell);
  // Omens for the three exit arrows — what each path leads to on the NEXT floor.
  // Seeded once (a meta stream), so re-renders can't reshuffle them; only
  // meaningful in the depths continue-deeper flow, harmless elsewhere. The goblin's
  // map, won in this room, puts a sign of its own up in place of one of them, and a
  // boss who would have been next waits a floor longer.
  const [omenSeed] = useState(generateSeed);
  // A new player's first choice of path shows one of each kind (the safe
  // road, a cursed floor, a treasure room), so every sign is met at once.
  const [showcase] = useState(() => mode === "depths" && floor === 1 && !nextIsBoss && firstPathsOwed(save));
  const [mapWon, setMapWon] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const lairNext = nextIsBoss && !mapWon;
  // What this treasure room is hiding, if anything: frozen at mount, a match input. A
  // player's first one is always honest.
  const [secret] = useState<RoomSecret | null>(() =>
    mode === "depths" && encounter === "treasure_room" && !firstHoardOwed(save)
      ? roomSecret(roomTurn, floor, roomsSeen)
      : null
  );
  // One mimic, and this run has seen its last treasure room. (Nobody gets to the signs of a
  // room before all of its chests are open, so one that hides here will have been met.)
  const mimicHad = mimicMet || secret?.kind === "mimic";
  // The rift has no paths to choose from.
  const inRift = mode === "depths" && dungeonId === RIFT.id;
  const omens = useMemo(() => {
    if (inRift) {
      const on = riftWay(omenSeed, floor + 1);
      return { up: on, left: on, right: on };
    }
    const plain = showcase
      ? showcaseOmens(omenSeed)
      // No further rare quarry once this run has already met its rare.
      : assignOmens(omenSeed, getDungeon(dungeonId), floor + 1, lairNext, !suppressQuestRare, !mimicHad, feud ? FEUD_CHANCE : undefined);
    return mapWon ? withMap(omenSeed, plain) : plain;
  }, [omenSeed, showcase, mapWon, lairNext, dungeonId, floor, suppressQuestRare, mimicHad, inRift]);
  // The Nine Seals: what this band would find under the boss of this room, and what he says.
  const [stake] = useState(() =>
    mode === "depths" ? sealAtStake(save, { dungeonId, tier, boss: isBoss, deck }) : null
  );
  const [spoken, setSpoken] = useState<{ who?: string; says: string } | null>(null);
  const [sealed, setSealed] = useState<SealNews | null>(null);
  /** His hero goes up to Legendary, right here. */
  // The ninth seal has made a Legendary of the hero: not looked at yet, now, or done.
  const [rising, setRising] = useState<"yet" | "now" | "done">("yet");
  // The King's Hand lies in the yard, and his chest is open: what he took from the warbands before.
  const [looting, setLooting] = useState(false);
  const loot = dungeonId === YARD.id && lootOwed(save.seals);
  const [filled, setFilled] = useState<ReturnType<typeof filledBy>>([]);
  const [hearts, setHearts] = useState<HeartSave | null>(null);
  // 2.5x: only where the dungeon has been beaten on this difficulty before.
  const [fast] = useState(() => speedsOpen(save, mode, dungeonId, tier));
  // Survivors (data/survivors): who walks along, who is found in this room, who comes to light with the boss's fall.
  const [survivors] = useState<RoomSurvivors | null>(() => {
    if (mode !== "depths") return null;
    const freed = isBoss && tier === "normal" ? underBoss(dungeonId, save.unlockedUnits) : null;
    const atIt = feud && encounter === "rare_spawn" ? FEUDS[dungeonId] ?? null : null;
    const known = found ?? (facing && metAs(facing, before)) ?? atIt?.unit;
    return along.length > 0 || known || freed ? { along, found, stuck, met: !!known && save.met.includes(known), freed, facing, before, feud: atIt, onFound: meet } : null;
  });
  // A battle plays itself: keep the phone from dimming or locking mid-fight.
  useWakeLock(getSettings().keepAwake);
  const {
    canvasRef,
    ui,
    deployAt,
    answerDeal,
    heardKing,
    talkOn,
    startFarewell,
    startBeaten,
    startSettled,
    raceNow,
    aside,
    selectCard,
    speed,
    setSpeed,
    tapAt,
    tapsNow,
    hurryStart,
    pickUnitAt,
    inspectUnit,
    partyNow,
    enemyLedger,
    deedLedger,
    layOut,
    breakSeal,
    pickBoon,
    rerollBoons,
    skipBoon,
    retireEndless,
    finishEndless,
    wavesSurvived,
    startOutroChest,
    openOutroChestAt,
    springOutroChest,
    outroChestPoints,
    startOutroCamp,
    outroWalkOff,
    signSpots,
    preloadNextRoom,
    regroup,
    playerFormation,
    castCommanderSpell,
    bandFell,
  } = useBattleEngine(
    deck,
    mode,
    undefined,
    floor,
    dungeonId,
    unitLevels,
    itemLoadouts,
    encounter,
    isBoss,
    suppressQuestRare,
    tier,
    formationAtMount,
    slayerBonuses,
    commanderMods,
    commanderSpell,
    roomTurn,
    secret,
    bossNear,
    keystone,
    fast,
    unitQuality,
    bossRise,
    kingStory,
    !!lastWords?.tips.length,
    survivors
  );
  const wrapRef = useRef<HTMLDivElement>(null);
  // How many screen pixels one of the panels' pixels takes.
  const rootRef = useRef<HTMLDivElement>(null);
  const { k, keep, rows, slim, sides } = useWarFit(rootRef);
  const recordedRef = useRef(false);
  // Timestamp of the last touch, to suppress the synthetic click a touchscreen
  // fires right after a tap (which would otherwise deploy a second unit).
  const lastTouchRef = useRef(0);
  const [showResult, setShowResult] = useState(false);
  // The reward bundle for the overlay. Set once, alongside the grant.
  const [rewards, setRewards] = useState<BattleRewards | null>(null);
  // Endless: waves cleared this run, captured for the results screen.
  const [endlessWaves, setEndlessWaves] = useState(0);
  // Endless: the pre-run best, frozen at mount — the post-battle grant updates
  // the save, so reading it live would always show this run as the best.
  const [bestAtStart] = useState(() => endlessBestWave(save));
  // Endless: the player chose to retire (bank + end) rather than fight on.
  // Ref for the record-once effect (stinger choice), state for the result copy.
  const retiredRef = useRef(false);
  const [retired, setRetired] = useState(false);
  // uid of the unit whose stat tooltip is open (tap a combatant to inspect).
  const [inspectedUid, setInspectedUid] = useState<string | null>(null);
  // At the fire: the bag on a phone or a tablet; on a computer whose Info is open.
  const [bagOpen, setBagOpen] = useState(false);
  const [infoId, setInfoId] = useState<string | null>(null);
  // Post-victory ceremony: open the reward chest on the floor → gather at the
  // campfire → pick an exit → walk out → App opens the Dungeon Atlas. The GRAPH
  // (which stage follows which, on every branch) lives in hooks/ceremony as a
  // pure machine with specs; this screen renders the stage it reports and
  // performs the effects it returns. "idle" = not playing.
  const [outroStage, setOutroStage] = useState<CeremonyStage>("idle");
  // The machine is driven from timers and cinematic callbacks, which close over
  // stale renders — so the dispatcher reads the live stage/ctx from refs.
  const stageRef = useRef<CeremonyStage>("idle");
  const ceremonyCtxRef = useRef<CeremonyCtx>({
    isBoss,
    isTreasureRoom: false,
    hasChest: false,
  });
  // The single reward chest's lid has landed and its loot is floating up.
  const [chestRevealed, setChestRevealed] = useState(false);
  // Treasure room or the goblin's hideout (no-combat 3-chest floor): the hoard's data,
  // which chests have popped their loot (each floats its own reveal), and the entry
  // banner.
  const isTreasureRoom = mode === "depths" && isHoard(encounter);
  const [treasureChests, setTreasureChests] = useState<ChestResult[] | null>(
    null
  );
  const [treasureRevealed, setTreasureRevealed] = useState<Set<number>>(
    () => new Set()
  );
  const [treasureBanner, setTreasureBanner] = useState(false);
  // What came out of a chest with somebody in it: a line about it, and his sack.
  const [news, setNews] = useState<{ say: string; mark?: readonly string[] } | null>(null);
  const [sack, setSack] = useState<{ chest: ChestResult; at: { x: number; y: number }; from: number } | null>(null);
  // One after the other: what was in his chest first, then what he had already.
  const sackShows = !!sack && !treasureRevealed.has(sack.from);
  useEffect(() => {
    if (sackShows) playSfx("itemReveal");
  }, [sackShows]);
  const [entryXp, setEntryXp] = useState(0);
  const paidRef = useRef(false);
  const treasureOpenedRef = useRef<Set<number>>(new Set());
  const treasureStartedRef = useRef(false);
  // Guards the continue-deeper handoff if the player exits mid-outro (the
  // top-bar Leave stays live as an escape hatch and unmounts this screen).
  const aliveRef = useRef(true);
  useEffect(() => {
    aliveRef.current = true;
    return () => {
      aliveRef.current = false;
    };
  }, []);

  // The reward bundle + treasure hoard, mirrored into refs so the effect
  // performer (driven from timers/callbacks) reads the landed values.
  const rewardsRef = useRef<BattleRewards | null>(null);

  /** Perform ONE effect the machine asked for. Every side effect the ceremony
   *  has — timers, SFX, OutroCinematic, the handoff — is performed here and
   *  nowhere else, so the graph itself stays pure. */
  const performCeremony = (fx: CeremonyEffect) => {
    switch (fx.kind) {
      case "startChest": {
        const tier = rewardsRef.current?.chest?.tier;
        if (!tier) return;
        const start = () => {
          if (!aliveRef.current) return;
          startOutroChest(
            // (His own is the best there is, whatever else lies in it.)
            dungeonId === YARD.id && stake ? "legendary" : tier,
            () => {
              /* band gathered at the chest; the tap opens it (handleTap). */
            },
            fx.reviveFallen
          );
        };
        if (fx.delayMs > 0) window.setTimeout(start, fx.delayMs);
        else start();
        break;
      }
      case "startCamp":
        startOutroCamp(() => {
          if (!aliveRef.current) return;
          playSfx("heal"); // the fire closes their wounds
          dispatchCeremony({ kind: "campSettled" });
        });
        break;
      case "walkOff":
        outroWalkOff(fx.dir, () => {
          if (!aliveRef.current) return;
          dispatchCeremony({ kind: "walkedOff", way: fx.way });
        });
        break;
      case "showResult":
        if (fx.delayMs > 0) {
          window.setTimeout(() => {
            if (aliveRef.current) setShowResult(true);
          }, fx.delayMs);
        } else setShowResult(true);
        break;
      case "handOff":
        // Carry this floor's deploy marks forward so the next floor's warband
        // marches in on the same spots. Single advance point → uniform capture
        // across every path (normal/cursed/vault/rare/treasure/lair).
        onContinueDeeper?.(dungeonId, fx.way, playerFormation(), mapWon, mimicHad, bandFell(), !!facing && !staysRef.current);
        break;
    }
  };

  const dispatchCeremony = (event: CeremonyEvent) => {
    const step = ceremonyStep(stageRef.current, event, ceremonyCtxRef.current);
    stageRef.current = step.stage;
    setOutroStage(step.stage);
    for (const fx of step.effects) performCeremony(fx);
  };

  const openLoot = () => {
    playSfx("itemReveal");
    setLooting(true);
  };

  const continueDeeper = () => {
    if (!onContinueDeeper) return;
    playSfx("uiConfirm");
    setShowResult(false);
    dispatchCeremony({ kind: "continueDeeper" });
  };

  // Player tapped chest `index`: play the open, float its loot at the reveal
  // beat. The single reward chest is index 0; a treasure room fields three.
  const openFloorChestAt = (index: number) => {
    playSfx("chestCreak");
    if (isTreasureRoom && secret?.chest === index) {
      springSecret(secret);
      return;
    }
    // Paid as it is opened, before anything of it is shown.
    if (isTreasureRoom && treasureChests) payChest(treasureChests[index].contents);
    openOutroChestAt(index, () => {
      if (!aliveRef.current) return;
      playSfx("chestOpen");
      playSfx("coinShower");
      const contents = isTreasureRoom
        ? treasureChests?.[index]?.contents
        : rewards?.chest?.contents;
      if (contents?.some((e) => e.kind === "item")) {
        playSfx("itemReveal");
      }
      if (isTreasureRoom) {
        setTreasureRevealed((prev) => new Set(prev).add(index));
      } else {
        setChestRevealed(true);
      }
    });
    if (isTreasureRoom) chestDone(index, 3400);
  };

  /** Another chest of the hoard dealt with. The last one: let it settle for `ms`, then to
   *  the campfire. */
  const chestDone = (index: number, ms: number) => {
    treasureOpenedRef.current.add(index);
    if (treasureOpenedRef.current.size < (treasureChests?.length ?? 3)) return;
    window.setTimeout(() => {
      if (aliveRef.current) dispatchCeremony({ kind: "treasureSettled" });
    }, ms);
  };

  /** One chest of the hoard, into the save. */
  const payChest = (contents: ChestResult["contents"]) => {
    grantChest(contents, { first: !paidRef.current, cycles: { week: weekIndexLocal(), month: monthIndexLocal() } });
    paidRef.current = true;
  };

  const tell = (say: string, mark?: readonly string[], ms = 2400) => {
    const line = { say, mark };
    setNews(line);
    window.setTimeout(() => {
      if (aliveRef.current) setNews((now) => (now === line ? null : now));
    }, ms);
  };

  /** A tap on 2.5x where it is still locked. (Short: one line on every phone.) */
  const sayShut = () => tell(`Beat this dungeon on ${TIER_LABEL[tier]} first`);

  /** The chest that was none, or had somebody in it (data/roomSecrets). */
  const springSecret = (hidden: RoomSecret) => {
    setTreasureBanner(false);
    const mimic = hidden.kind === "mimic";
    springOutroChest(
      hidden,
      () => {
        if (!aliveRef.current) return;
        if (!mimic) playSfx("chestOpen");
        window.setTimeout(() => {
          if (aliveRef.current) tell(mimic ? "Mimic!" : "Catch him!");
        }, mimic ? 2100 : 1900);
      },
      (fate: GuestFate, at) => {
        if (!aliveRef.current) return;
        if (fate === "slain") {
          tell("Nothing inside but teeth");
          chestDone(hidden.chest, 1900);
        } else if (fate === "fled") {
          playSfx("uiDeny");
          tell("Gone, and the gold with him");
          chestDone(hidden.chest, 1900);
        } else {
          // What he took, what he had, and the way to where he keeps the rest: his all at
          // once, shown one by one (sackGone goes on from here).
          const loot = treasureChests![hidden.chest].contents;
          const his = sackChest(treasureChests![0].seed, tier);
          payChest(loot);
          payChest(his.contents);
          playSfx("goldLands");
          setMapWon(true);
          preloadNextRoom(false, true);
          setTreasureRevealed((prev) => new Set(prev).add(hidden.chest));
          setSack({ chest: his, at, from: hidden.chest });
        }
      }
    );
  };
  const sackGone = () => {
    if (!sack) return;
    setSack(null);
    playSfx("posterUp");
    tell("He had a map on him", WAR_MARK.map, 3000);
    chestDone(sack.from, 2800);
  };

  const chooseExit = (dir: OutroDir) => {
    // The arrow's KIND decides what the next floor holds — which is not always
    // what its omen showed (a rare quarry hides behind another arrow's omen), and
    // it is the omen that brings the boss nearer.
    dispatchCeremony({ kind: "exitChosen", dir, way: omens[dir] });
  };

  // The path signs are at hand before the fight is over (and asked for again
  // once it is, should the line have dropped).
  useEffect(() => {
    if (mode === "depths") preloadPathSigns();
  }, [mode, ui.phase]);

  // While the band rests, the next room is fetched so it is there at once.
  useEffect(() => {
    if ((ui.phase === "victory" || isTreasureRoom) && onContinueDeeper && !isBoss) preloadNextRoom(lairNext);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ui.phase, isBoss, lairNext, preloadNextRoom]);

  const lair = stake ? getDungeon(dungeonId) : null;
  const lairBoss = lair?.tiers[lair.tiers.length - 1].boss ?? "";
  // (In front of the keep there is none in the floor: he has it in his pocket.)
  const [sign, lines] = dungeonId === YARD.id ? [NINTH_SIGN, STRANGER[tier]] : [stake?.broke ?? null, BOSS_LINES[tier][dungeonId]];
  useEffect(() => {
    layOut(stake && lairBoss ? { boss: lairBoss, sign, hero: stake.hero } : null);
  }, [layOut, stake, lairBoss, sign]);
  /** A line of his, for so long. */
  const speak = (line: { who?: string; says: string }, ms: number) => {
    setSpoken(line);
    window.setTimeout(() => {
      if (aliveRef.current) setSpoken((now) => (now === line ? null : now));
    }, ms);
  };
  const metRef = useRef(false);
  const arrives = ui.phase === "battle" && ui.banner?.kind === "boss";
  useEffect(() => {
    if (!stake || !arrives || metRef.current) return;
    metRef.current = true;
    speak({ says: lines.meets }, 4600);
  }, [stake, arrives, lines]);

  // It is behind the next gate, and can be heard through it: as they come in, and again
  // as they are about to go on.
  const stirs = bossNear === 1 && lairNext && (outroStage === "idle" ? "in" : outroStage === "choice" ? "on" : null);
  useEffect(() => {
    if (!stirs || mode !== "depths") return;
    const dungeon = getDungeon(dungeonId);
    let stop = () => {};
    const timer = window.setTimeout(() => void (stop = bossStirs(dungeon.tiers[dungeon.tiers.length - 1].boss ?? "")), stirs === "in" ? 2400 : 500);
    return () => {
      window.clearTimeout(timer);
      stop();
    };
  }, [stirs, mode, dungeonId]);

  // Whoever was found in this room, or has changed sides in it, has a word to say at the fire.
  const staysRef = useRef(false);
  const byFire = outroStage === "camp" || outroStage === "choice";
  useEffect(() => {
    if (!byFire || !survivors) return;
    const { found, met, stuck, facing, feud: atIt } = survivors;
    const who = found && !met && !stuck ? survivorOf(found) : facing && staysRef.current ? rivalOf(facing) : atIt ?? undefined;
    const word = who?.fire;
    if (!who || !word) return;
    // (In the Vault there are two of them, and the other one has an answer to that.)
    const then = who === atIt && atIt?.too && atIt.then ? [atIt.too, atIt.then] : null;
    const timers = [window.setTimeout(() => aside(who.unit, word, then ? 5000 : 7000), 1400)];
    if (then) timers.push(window.setTimeout(() => aside(then[0], then[1], 6000), 6800));
    return () => {
      timers.forEach((t) => window.clearTimeout(t));
      aside(then?.[0] ?? who.unit, "", 0); // the path is taken: nobody goes on talking on the way out
    };
  }, [byFire, survivors, aside]);

  // The campfire crackles while the band rests at it.
  useEffect(() => {
    if (outroStage !== "camp" && outroStage !== "choice") return;
    let timer = 0;
    const crackle = () => {
      playSfx("torchCrackle", 0.7 + Math.random() * 0.3);
      timer = window.setTimeout(crackle, 1400 + Math.random() * 1400);
    };
    timer = window.setTimeout(crackle, 500);
    return () => clearTimeout(timer);
  }, [outroStage]);

  // Re-read live every render (~6/s on the throttled ui sync) so HP/effects and
  // the unit's position stay current; clears itself when the unit dies.
  const inspected = inspectedUid ? inspectUnit(inspectedUid) : null;

  // Whether the reward chest opens ON the arena floor rather than as the result
  // card's pop-up — true for both the non-boss "continue deeper" chest and the
  // boss's Dungeon-Cleared chest (where there is a chest). When true, the
  // result card hides its own chest so the reward isn't shown twice.
  const chestOpenedOnFloor =
    mode === "depths" &&
    ui.phase === "victory" &&
    !!rewards?.chest &&
    (isBoss || !!onContinueDeeper);

  // Size the render buffer to the field box's ASPECT (not a fixed 480×720), so
  // the arena fills it edge-to-edge instead of leaving black letterbox bars.
  // The renderer re-centers the 480×720 world inside this buffer, and
  // handleTap/WarTip invert the same transform. See fieldTransform.
  //
  // The buffer is sized in DEVICE pixels, not a fixed 720-tall one. It used to
  // be fixed, which meant the browser resampled the whole arena by an arbitrary
  // fractional factor on its way to the screen — fatal for pixel sprites, whose 1px outlines average into grey. Matching
  // device pixels makes that resample 1:1 and lets blitPixelFrame land sprites
  // on whole pixels at a whole scale.
  //
  // This does NOT change the layout: the on-screen size of a world unit works
  // out to min(r.width/480, r.height/720) either way. Only resolution moves.
  //
  // DPR is floored (integer scales only) and capped at 2: a 3x phone would mean
  // ~8x the pixels of the old buffer every frame, and that cost lands
  // straight on the frame budget.
  useEffect(() => {
    const wrap = wrapRef.current;
    const canvas = canvasRef.current;
    if (!wrap || !canvas) return;
    const apply = () => {
      const r = wrap.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) return;
      // Low graphics paints the field at 1x: a quarter of the pixels on most
      // phones.
      const dpr = lowGraphics()
        ? 1
        : Math.min(2, Math.max(1, Math.floor(window.devicePixelRatio || 1)));
      const w = Math.max(1, Math.round(r.width * dpr));
      const h = Math.max(1, Math.round(r.height * dpr));
      // Assigning canvas.width clears the canvas, so only touch it on a real
      // change (the rAF loop repaints every frame regardless).
      if (canvas.width !== w) canvas.width = w;
      if (canvas.height !== h) canvas.height = h;
    };
    apply();
    const ro = new ResizeObserver(apply);
    ro.observe(wrap);
    return () => ro.disconnect();
  }, [canvasRef]);

  // Record win/loss + Compendium reveals + rewards once when the match
  // resolves. The bestiary and rewards read the final field from the meta
  // layer — the sim never knows. recordedRef makes this exactly-once (the
  // grant re-renders via save, and StrictMode re-runs effects in dev).
  useEffect(() => {
    const outcome =
      ui.phase === "victory" || ui.phase === "defeat" || ui.phase === "draw"
        ? ui.phase
        : null;
    if (outcome && !recordedRef.current) {
      recordedRef.current = true;
      const isEndless = mode === "endless";
      const survived = isEndless ? wavesSurvived() : 0;
      if (isEndless) setEndlessWaves(survived);
      // The battle track ends with the battle: victory/defeat play a one-shot
      // stinger over its fade-out; a draw just falls silent. The hub theme
      // returns via App's view effect when the player exits.
      // A retirement resolves as "defeat" in the sim but is a banked win to the
      // player — give it the victory fanfare.
      if (outcome === "victory" || (isEndless && retiredRef.current)) {
        playStinger("victory");
      } else if (outcome === "defeat") playStinger("defeat");
      else setMusicTrack(null);
      // Endless runs are a survival score, not a win/loss — don't touch the W/L
      // tally (every run "ends" in a wipe).
      if (!isEndless) {
        if (outcome === "victory") recordResult(true);
        else if (outcome === "defeat") recordResult(false);
      }
      const { seen, slain } = enemyLedger();
      // Whoever lay in wait here and has had enough, and whoever the boss's fall sets free besides the dungeon's own.
      // (The Orc comes along if he has been out-counted. Won before he was there, it was no contest.)
      const race = raceNow();
      const foe = outcome === "victory" && (survivors?.facing !== "orc" || race) ? survivors?.facing ?? null : null;
      const stays = !!foe && givesIn(foe, survivors!.before) && !(race && !raceWon(race));
      staysRef.current = stays;
      const ended = outcome === "victory" ? survivors?.feud ?? null : null;
      const recruits = [...(stays ? [foe] : []), ...(ended ? wonBy(ended) : []), ...(outcome === "victory" && mode === "depths" && isBoss ? along : [])].filter((id) => !save.unlockedUnits.includes(id));
      const deeds = isTreasureRoom ? {} : deedLedger({ won: outcome === "victory", boss: mode === "depths" && isBoss });
      setFilled(filledBy(save, deeds));
      // Grant-then-reveal: rewards are rolled (drop-time seed) and committed
      // to the save NOW; the overlay's chest ceremony is pure presentation,
      // so leaving early can't lose anything. The Compendium reveal rides the
      // grant fold too (not its own write), so a discovery and the gold it
      // pays land together.
      const bundle = computeBattleRewards({
        mode,
        floor,
        dungeonId,
        outcome,
        unlockedUnits: save.unlockedUnits,
        chestSeed: generateSeed(),
        deck,
        slain,
        // Bestiary payouts: the PRE-battle Compendium snapshots + this
        // battle's sightings (read pre-grant, so first-time flips register).
        seen,
        priorBestiary: save.bestiary,
        priorKills: save.monsterKills,
        wavesSurvived: survived,
        bestWave: endlessBestWave(save),
        itemLoadouts, // Lucky Coin: gold boost + seeded chest-tier upgrade
        // Dry-streak insurance: forces the item roll at the threshold. A new
        // player's chests always hold a piece until they own one.
        itemPity: firstItemOwed(save) ? ITEM_PITY_THRESHOLD : save.itemPity,
        encounter, // rich encounters bump the end-chest tier
        // RNG "hunt for the boss" model: rewards key off the boss-lair flag +
        // whether the dungeon is already cleared AT THIS TIER, not a per-floor
        // high-water mark (read pre-grant, so the first boss kill at each tier
        // reads as uncleared).
        isBoss,
        warbandLevel: averageDeckLevel(deck, unitLevels),
        bossCleared: isTierCleared(save, dungeonId, tier),
        tier,
        key: keystone,
        anyFell: bandHurt || bandFell(),
      });
      grantBattleRewards(bundle, {
        mode,
        floor,
        dungeonId,
        wavesSurvived: survived,
        deck,
        recruits,
        beaten: foe,
        // Quest-board progress facts (accepted quests tick in the grant fold).
        outcome,
        slain,
        deeds,
        // Compendium reveals fold here too (see the grant's bestiary branch).
        seen,
        tier,
        boss: isBoss,
        // Weekly/monthly cycle indices — the clock is read HERE (the impure
        // edge) so every fold downstream stays pure and testable.
        cycles: { week: weekIndexLocal(), month: monthIndexLocal() },
      });
      bundle.recruits = recruits;
      setRewards(bundle);
      setHearts(bundle.heartPieces ? addPieces(save.hearts, bundle.heartPieces, tier) : null);
      rewardsRef.current = bundle;
      const goOn = (heard: boolean) => {
        // His last words, and what he lay on: it shows when he is gone, and the chest waits.
        setSealed(mode === "depths" ? sealNews(save, { dungeonId, tier, boss: isBoss, won: outcome === "victory", deck }) : null);
        const showsIn = stake && outcome === "victory" ? breakSeal() : null;
        if (stake && showsIn !== null) {
          for (const [sec, sound] of sealBeats(sign, !!stake.hero)) window.setTimeout(() => aliveRef.current && playSfx(sound), showsIn + sec * 1000);
          window.setTimeout(() => aliveRef.current && speak({ who: getUnitDef(lairBoss).name, says: lines.falls }, Math.max(3800, showsIn + 400)), 500);
        }
        // Freeze the facts the ceremony branches on, THEN hand the resolution to
        // the machine: a won lair with a chest opens it ON the arena floor (the
        // band gathers, the player taps, the loot reveals, and only then does the
        // "Dungeon Cleared!" card appear). Everything else — a loss, a chestless
        // replay, an ordinary floor — routes to the result card.
        // The grant already happened, so leaving mid-cinematic is safe.
        // The Fallen Prince leaves a piece of his crown, and his father will feel it (data/rift).
        const sonDown = dungeonId === RIFT.id && outcome === "victory" && slain.includes("demon_prince");
        ceremonyCtxRef.current = {
          isBoss: mode === "depths" && outcome === "victory" && isBoss,
          // The Chained Giant burns to ash, and his skull has to have come to rest.
          bossDownMs:
            // (On Normal there is no Giant, and the King is gone before the room is won.)
            dungeonId === RIFT.id ? (tier === "normal" ? 700 : GIANT_GONE * 1000)
            : stake && showsIn !== null ? showsIn + sealSec(sign, !!stake.hero) * 1000
            : heard ? 400
            : undefined,
          lastDownMs: sonDown ? 4600 : undefined,
          isTreasureRoom,
          hasChest: !!bundle.chest,
        };
        if (sonDown) window.setTimeout(() => aliveRef.current && tell("A piece of his crown. The King will be weaker.", WAR_MARK.crown, 3300), 1300);
        // (Among the chests there is only one way for a fight to end the floor.)
        dispatchCeremony({ kind: isTreasureRoom ? "fell" : "resolved" });
      };
      // Whoever was found on the way down has a last scene first, and whoever comes to light now.
      const last = survivors && mode === "depths" && outcome === "victory" && isBoss ? survivors : null;
      if (foe)
        window.setTimeout(() => {
          if (!aliveRef.current) return;
          setInspectedUid(null);
          if (!startBeaten(foe, survivors!.before, () => goOn(true))) goOn(false);
        }, 900);
      else if (ended)
        window.setTimeout(() => {
          if (!aliveRef.current) return;
          setInspectedUid(null);
          if (!startSettled(ended, () => goOn(true))) goOn(false);
        }, 1100);
      else if (!last) goOn(false);
      else window.setTimeout(() => {
        if (!aliveRef.current) return;
        setInspectedUid(null);
        if (!startFarewell(last.freed, () => goOn(true))) goOn(false);
      }, 700);
    }
  }, [
    ui.phase,
    recordResult,
    enemyLedger,
    deedLedger,
    grantBattleRewards,
    wavesSurvived,
    mode,
    floor,
    dungeonId,
    tier,
    save,
  ]);

  // Treasure room: no fight. On mount, record the clear and its XP; each chest is
  // paid as it is opened (what one that hides a goblin or a mimic holds is not theirs
  // yet), then the campfire.
  useEffect(() => {
    if (!isTreasureRoom || treasureStartedRef.current) return;
    treasureStartedRef.current = true;
    const bundle = computeTreasureRewards({
      floor,
      highestClearedFloor: highestClearedFloorOf(save, dungeonId),
      chestSeed: generateSeed(),
      unlockedUnits: save.unlockedUnits,
      itemPity: firstItemOwed(save) ? ITEM_PITY_THRESHOLD : save.itemPity,
      tier,
      key: keystone,
      dungeonId,
      kind: encounter,
      mimic: secret?.kind === "mimic" ? secret.chest : undefined,
    });
    setTreasureChests(bundle.chests);
    setEntryXp(bundle.xp);
    if (encounter === "treasure_room") markGuidesSeen([DELVE.hoard]);
    // The floor clear + XP.
    grantBattleRewards(
      {
        gold: 0,
        xp: bundle.xp,
        chest: null,
        shards: 0,
        // A treasure room is mid-run loot, never the boss — it must not mark the
        // dungeon cleared (completion is the first boss kill only).
        firstClear: false,
      },
      // A treasure room reports mode "depths" + a victory, so it credits the
      // depths_clears / tier_wins contracts — consistent with the daily board,
      // which already counts treasure rooms the same way.
      {
        mode,
        floor,
        dungeonId,
        deck,
        outcome: "victory",
        hoard: true,
        tier,
        cycles: { week: weekIndexLocal(), month: monthIndexLocal() },
      }
    );
    playSfx("questSting");
    setTreasureBanner(true);
    window.setTimeout(() => {
      if (aliveRef.current) setTreasureBanner(false);
    }, 2400);
    // A treasure room has no fight to win, so the hoard's grant IS its
    // resolution — hand it to the ceremony machine to open the chest stage.
    ceremonyCtxRef.current = {
      isBoss: false,
      isTreasureRoom: true,
      hasChest: true,
    };
    dispatchCeremony({ kind: "treasureGranted" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /** A quick tap has something else to do just now, and a unit's card takes a long press:
   *  somebody may have to be pulled loose, or there are chests to open (and what jumps out
   *  of one: the goblin, the mimic). */
  const tapsBusy = () => tapsNow() || outroStage === "chest";

  /** Where on the field a finger is, and half its breadth there. */
  const fieldAt = (clientX: number, clientY: number) => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    // Screen → buffer → world: the buffer is wider than the 480×720 world (the
    // arena fills the margins), so undo the renderer's centering transform.
    // Taps in the side margins clamp onto the field edge.
    const { scale, offsetX, offsetY } = fieldTransform(canvas.width, canvas.height);
    const bx = ((clientX - rect.left) / rect.width) * canvas.width;
    const by = ((clientY - rect.top) / rect.height) * canvas.height;
    const fx = clamp((bx - offsetX) / scale, 0, FIELD_WIDTH);
    const fy = clamp((by - offsetY) / scale, 0, FIELD_HEIGHT);
    return { fx, fy, finger: (FINGER_PX / 2 / rect.width) * (canvas.width / scale) };
  };

  // A tap inspects a tapped unit (either team); on empty space it dismisses any
  // tooltip and deploys a reinforcement if a slot is open in the player zone.
  const handleTap = (clientX: number, clientY: number) => {
    const at = fieldAt(clientX, clientY);
    if (!at) return;
    const { fx, fy, finger } = at;

    // During the chest beat, a tap on a chest opens it (single reward chest, or
    // a treasure room's three). Takes priority over inspecting a gathered unit.
    if (outroStage === "chest") {
      for (const { index, point, opened } of outroChestPoints()) {
        if (opened) continue;
        const dx = Math.abs(fx - point.x);
        const dy = fy - point.y;
        if (dx <= 40 && dy >= -64 && dy <= 14) {
          openFloorChestAt(index);
          return;
        }
      }
    }

    // While the battle counts down a tap brings on the next number.
    if (hurryStart()) {
      setInspectedUid(null);
      return;
    }

    // Whoever a tap can help comes first.
    if (tapAt({ x: fx, y: fy }, finger)) {
      // (A card in the way would be in the way of the next one.)
      setInspectedUid(null);
      return;
    }

    const hitUid = pickUnitAt({ x: fx, y: fy });
    if (hitUid) {
      // Tapping the same unit again closes its tooltip; a different unit switches.
      // (Where taps pull units loose, one too early or beside it opens nothing: see press.)
      setInspectedUid((prev) => (prev === hitUid || tapsBusy() ? null : hitUid));
      return;
    }
    setInspectedUid(null);
    if (ui.canDeploy && fy >= PLAYER_ZONE.top) {
      // Tap ack only — the observer's deploy thud voices the actual placement.
      playSfx("uiTap");
      deployAt({ x: fx, y: fy });
    }
  };

  // Where a quick tap is for something else a unit's card opens at a long press.
  const holdRef = useRef<{ timer: number; x: number; y: number } | null>(null);
  const heldRef = useRef(false);
  const letUp = () => {
    if (holdRef.current) window.clearTimeout(holdRef.current.timer);
    holdRef.current = null;
  };
  const press = (x: number, y: number) => {
    letUp();
    heldRef.current = false;
    const at = tapsBusy() ? fieldAt(x, y) : null;
    const uid = at && pickUnitAt({ x: at.fx, y: at.fy });
    if (!uid) return;
    const timer = window.setTimeout(() => {
      holdRef.current = null;
      if (!tapsBusy()) return;
      heldRef.current = true;
      setInspectedUid(uid);
    }, HOLD_MS);
    holdRef.current = { timer, x, y };
  };
  const slip = (x: number, y: number) => {
    const from = holdRef.current;
    if (from && Math.hypot(x - from.x, y - from.y) > HOLD_SLIP_PX) letUp();
  };
  useEffect(() => letUp, []);
  // No card lies over somebody who has to be tapped, or over what jumps out of a chest.
  useEffect(() => {
    if (!ui.tapping && !ui.guest) return;
    letUp();
    setInspectedUid(null);
  }, [ui.tapping, ui.guest]);

  // Endless: chime when a new intermission (boon offer) opens.
  const prevIntermissionWave = useRef<number | null>(null);
  useEffect(() => {
    const wave = ui.intermission?.wave ?? null;
    if (wave != null && wave !== prevIntermissionWave.current) playSfx("boonChime");
    prevIntermissionWave.current = wave;
  }, [ui.intermission]);

  // --- the results screen ---
  const words = resultWords({ mode, phase: ui.phase, isBoss, waves: endlessWaves, best: bestAtStart, retired, key: rewards?.key, won: isBoss ? getDungeon(dungeonId).won?.[tier] : undefined });
  const rises = sealed?.risen && rising === "yet";
  const outcome = ui.phase === "victory" ? ui.phase : "defeat";
  const paid = payUnits(
    { ...xpAtStart, unitXp: payUnits(xpAtStart, deck, entryXp, false).unitXp },
    deck,
    rewards?.xp ?? 0,
    paysDouble({ mode, outcome })
  );
  const xpGains = deck.map((id) => ({
    defId: id,
    before: xpAtStart.unitXp[id] ?? 0,
    after: paid.unitXp[id] ?? 0,
    doubled: (paid.extra[id] ?? 0) > 0,
  }));
  const payout = {
    mode,
    dungeonId,
    tier,
    // The chest opens ON the arena floor (non-boss continue-deeper AND the
    // boss's Dungeon-Cleared beat), so the panel leaves its own out.
    hideChest: chestOpenedOnFloor,
    seal: sealed,
    filled,
    hearts,
    // Grant-then-reveal: the save already holds the new XP; the panel animates
    // the frozen pre-grant snapshot forward with the SAME payUnits, so the
    // preview matches what persisted.
    xpGains,
    commanderGain: {
      before: commanderXpAtStart,
      after: addCommanderXp(commanderXpAtStart, entryXp + (rewards?.xp ?? 0)),
    },
  };
  const wonFloor = mode === "depths" && ui.phase === "victory";
  const ways: WayOn[] =
    wonFloor && isBoss
      ? // The boss is down — the dungeon is cleared. One button ends the run;
        // App returns to the atlas (world map + unlock ceremony).
        // (After the King's end there is nothing new on it: home, where the book has something to say.)
        [
          ...(rises ? [{ label: "Rise to Legendary", main: true, go: () => { playSfx("uiConfirm"); setRising("now"); } }] : []),
          ...(loot ? [{ label: "See What He Kept", main: !rises, go: openLoot }] : []),
          { label: "Return Victorious", main: !rises && !loot, go: () => (onDungeonCleared && !sealed?.king ? onDungeonCleared(dungeonId) : onExit()) },
        ]
      : wonFloor && onContinueDeeper
        ? [
            { label: "Continue Deeper", main: true, go: continueDeeper },
            { label: "Return to Hub", go: leave },
          ]
        : [{ label: "Return to Hub", main: true, go: onExit }];
  // Walking out on a key turns it down, so it is asked about first. Not before the first
  // fight has begun, nor once the run is over: then it has turned already.
  const drops = keystone > 1 && !rewards?.key && (floor > 1 || ui.phase !== "deployment");
  function leave() {
    if (!drops) return onExit();
    playSfx("uiSelect");
    setLeaving(true);
  }
  // While the band sits at the fire its gear can be changed for the next room.
  const resting = outroStage === "choice";
  const openInfo = (defId: string) => {
    playSfx("uiSelect");
    setInfoId(defId);
  };
  const buffer = { bufW: canvasRef.current?.width ?? FIELD_WIDTH, bufH: canvasRef.current?.height ?? FIELD_HEIGHT };

  return (
    <WarScale.Provider value={k}>
    <div ref={rootRef} className="screen battle wide war" style={{ "--u": `${k}px` } as CSSProperties}>
      {/* Counter/timer bar sits ABOVE the field in normal flow so units at the
          map's top edge are never hidden under it. */}
      {!sides && <WarBar ui={ui} mode={mode} onExit={leave} />}
      <div className="field-wrap" ref={wrapRef}>
        <canvas
          ref={canvasRef}
          width={FIELD_WIDTH}
          height={FIELD_HEIGHT}
          className="field-canvas"
          onClick={(e) => {
            // Skip the synthetic click a touchscreen fires ~300ms after a tap,
            // so one tap deploys one unit (not two on the same spot).
            if (Date.now() - lastTouchRef.current < 600) return;
            // Nor the one that ends a long press.
            if (heldRef.current) return void (heldRef.current = false);
            handleTap(e.clientX, e.clientY);
          }}
          onMouseDown={(e) => {
            if (Date.now() - lastTouchRef.current >= 600) press(e.clientX, e.clientY);
          }}
          onMouseMove={(e) => slip(e.clientX, e.clientY)}
          onMouseUp={letUp}
          onMouseLeave={letUp}
          onTouchStart={(e) => {
            lastTouchRef.current = Date.now();
            // (Two thumbs in turn: each lands while the other is still down.)
            for (const t of Array.from(e.changedTouches)) {
              handleTap(t.clientX, t.clientY);
              press(t.clientX, t.clientY);
            }
          }}
          onTouchMove={(e) => slip(e.changedTouches[0].clientX, e.changedTouches[0].clientY)}
          onTouchEnd={() => {
            lastTouchRef.current = Date.now();
            letUp();
          }}
          onTouchCancel={letUp}
        />
        {(!isTreasureRoom || ui.guest === "mimic") && (
          <WarHud ui={ui} mode={mode} sides={sides} speed={speed} fast={fast} onSpeed={setSpeed} onSpeedShut={sayShut} onRegroup={regroup} onCastSpell={castCommanderSpell} />
        )}
        {/* Out of the way of what a chest opened early holds. */}
        {treasureBanner && treasureRevealed.size === 0 && <WarNews at={0.18} mark={WAR_MARK.chest}>{encounter === "hideout" ? "The goblin's hideout" : "Treasure Room"}</WarNews>}
        {spoken && <WarWords key={spoken.says} {...spoken} />}
        {news && <WarNews key={news.say} at={0.18} mark={news.mark}>{news.say}</WarNews>}
        {resting &&
          (lairNext || inRift ? (
            <WarLair onEnter={() => chooseExit("up")} deeper={!lairNext} />
          ) : (
            <ExitChoiceOverlay omens={omens} spots={signSpots} onChoose={chooseExit} />
          ))}
        {resting && !sides && ownsGear(save.items) && <WarBagButton onOpen={() => setBagOpen(true)} />}
        {outroStage === "chest" && chestRevealed && rewards?.chest && (
          <WarFloorLoot
            contents={rewards.chest.contents}
            anchor={{ x: CHEST_POINT.x, y: (outroChestPoints()[0]?.point.y ?? CHEST_POINT.y) - 34 }}
            {...buffer}
            onDismiss={() => {
              setChestRevealed(false);
              if (loot) return openLoot();
              // The lair ends the run ("Dungeon Cleared!"); an ordinary floor
              // walks on to the campfire. The machine owns which.
              dispatchCeremony({ kind: "revealDismissed" });
            }}
          />
        )}
        {isTreasureRoom &&
          treasureChests &&
          [...treasureRevealed].map((i) => {
            const pt = outroChestPoints().find((p) => p.index === i)?.point;
            if (!pt) return null;
            return (
              <WarFloorLoot
                key={i}
                contents={treasureChests[i].contents}
                anchor={{ x: pt.x, y: pt.y - 34 }}
                shared
                {...buffer}
                onDismiss={() =>
                  setTreasureRevealed((prev) => {
                    const n = new Set(prev);
                    n.delete(i);
                    return n;
                  })
                }
              />
            );
          })}
        {sack && sackShows && (
          <WarFloorLoot
            contents={sack.chest.contents}
            anchor={{ x: clamp(sack.at.x, 90, FIELD_WIDTH - 90), y: Math.max(CHEST_POINT.y + 90, sack.at.y) }}
            shared
            {...buffer}
            onDismiss={sackGone}
          />
        )}
        {inspected && (
          <WarTip
            key={inspected.uid}
            unit={inspected}
            {...buffer}
            onClose={() => setInspectedUid(null)}
          />
        )}
      </div>

      {sides && <WarSides ui={ui} mode={mode} sides={sides} rows={rows} partyNow={partyNow} hand={isTreasureRoom ? [] : ui.hand} onSelect={selectCard} onExit={leave} onOpenUnit={resting ? openInfo : undefined} />}
      {resting && sides && infoId && (
        <KeepScale.Provider value={keep}>
          <KeepUnit
            defId={infoId}
            deck={deck}
            onClose={() => {
              playSfx("uiClose");
              setInfoId(null);
            }}
            totalXp={save.unitXp[infoId] ?? 0}
            items={save.items}
            loadouts={save.loadouts}
            onEquip={(key) => equipItem(infoId, key)}
            onUnequip={(slot) => unequipItem(infoId, slot)}
            stones={{ bag: save.stones, unitXp: save.unitXp, boost: save.xpBoost, onUse: (id) => spendStone(id, infoId) }}
          />
        </KeepScale.Provider>
      )}
      {resting && !sides && bagOpen && <WarBagSheet deck={deck} onClose={() => setBagOpen(false)} />}
      {!isTreasureRoom && !sides && <WarTray slim={slim} deck={deck} hand={ui.hand} canDeploy={ui.canDeploy} onSelect={selectCard} />}

      {/* Endless: the between-wave boon pick. The sim is frozen behind it.
          The phase guard matters for retirement: the controller stays in its
          intermission after a retire, but the match has resolved. */}
      {mode === "endless" && ui.phase === "battle" && ui.intermission && (
        <WarBoons
          wave={ui.intermission.wave}
          offers={ui.intermission.offers}
          ahead={ui.intermission.ahead}
          boonsPicked={ui.boonsPicked}
          onPick={(i) => { playSfx("boonPick"); pickBoon(i); }}
          rerollsLeft={ui.rerollsLeft}
          onReroll={rerollBoons}
          onSkip={() => { playSfx("boonPick"); skipBoon(); }}
          atFinalWaveChoice={ui.atFinalWaveChoice}
          legendarySlotUsed={ui.legendarySlotUsed}
          mythicSlotUsed={ui.mythicSlotUsed}
          onFinish={() => {
            // A completion, not a retirement — the results card reads the
            // difference off endlessWaves, so nothing else needs flagging.
            retiredRef.current = true;
            setRetired(true);
            finishEndless();
          }}
          onRetire={() => {
            playSfx("retireBank");
            retiredRef.current = true;
            setRetired(true);
            retireEndless();
          }}
        />
      )}

      {showResult && (
        <WarResult
          words={words}
          boons={mode === "endless" ? ui.boonsPicked : []}
          rewards={rewards}
          ways={ways}
          {...payout}
        />
      )}
      {rising === "now" && sealed?.hero && (
        <KeepScale.Provider value={keep}>
          <RiseOver
            defId={sealed.hero} from={unitQuality[sealed.hero] ?? null} totalXp={save.unitXp[sealed.hero] ?? 0} loadout={save.loadouts[sealed.hero]}
            onClose={() => setRising("done")}
          />
        </KeepScale.Provider>
      )}
      {looting && (
        <KeepScale.Provider value={keep}>
          <KeepKept
            onClose={() => {
              setLooting(false);
              // (Out of the chest on the floor: on to the result card.)
              if (stageRef.current === "chest") dispatchCeremony({ kind: "revealDismissed" });
            }}
          />
        </KeepScale.Provider>
      )}
      {ui.king && (
        <WarKing
          key={ui.king}
          says={ui.king === "tells" || ui.king === "mutters" ? kingWords : (ui.king === "tips" ? lastWords?.tips : lastWords?.edge) ?? []}
          on={ui.king === "tells" || ui.king === "mutters" ? "throne" : ui.king === "tips" ? "tips" : "edge"}
          waits={ui.king !== "mutters" && ui.king !== "cries"}
          sides={sides}
          {...buffer}
          onHeard={() => {
            if (ui.king !== "edge") hearKing(tier, ui.king === "tips" ? "kingLast" : "kingHeard");
            heardKing();
          }}
        />
      )}
      {ui.talk && (
        <WarTalk key={ui.talk.id + ui.talk.says} {...ui.talk} sides={sides} {...buffer} onNext={talkOn} />
      )}
      {ui.deal && (
        <WarDeal
          deal={ui.deal}
          onAnswer={(answer) => {
            playSfx(answer === "blood" ? "takesDeal" : "giantLives");
            answerDeal(answer);
          }}
        />
      )}
      {leaving && drops && (
        <WarAsk
          title="Leave the run?"
          say={`Your +${keystone} key drops to +${keyAfterLoss(keystone)}.`}
          stay="Stay"
          go="Leave"
          onStay={() => {
            playSfx("uiClose");
            setLeaving(false);
          }}
          onGo={() => {
            dropKey(dungeonId, keystone);
            onExit();
          }}
        />
      )}
      {/* The new-player guides' between-floor cards, and the arrow over every
          reward chest (components/guide/DelveGuide). Never during a fight. */}
      <DelveGuide
        active={mode === "depths"}
        stage={outroStage}
        canContinue={
          showResult &&
          mode === "depths" &&
          ui.phase === "victory" &&
          !isBoss &&
          onContinueDeeper != null
        }
        nextIsBoss={lairNext}
        omens={omens}
        chestPoints={outroChestPoints}
        canvasRef={canvasRef}
      />
    </div>
    </WarScale.Provider>
  );
}
