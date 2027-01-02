// ============================================================================
// useBattleEngine
// Bridges the framework-free engine to React WITHOUT putting the simulation in
// React state. The MatchController and the render loop live in refs; the only
// React state we expose is a lightweight "uiState" (phase + clock + counts)
// that updates a few times per second so HUD text stays current. The canvas is
// painted every animation frame directly from the snapshot — zero re-renders
// in the hot path.
//
// Two independent loops:
//   • Simulation: a fixed-timestep accumulator advancing at TICK_RATE (20/s).
//   • Render: requestAnimationFrame, painting the latest snapshot.
// ============================================================================

import { useCallback, useEffect, useRef, useState } from "react";
import type {
  FormationMark,
  ItemLoadouts,
  MatchPhase,
  Rarity,
  StatusEffectType,
  Team,
  Vec2,
  WaveBanner,
  BattleSnapshot,
} from "@/types";
import { battleDeeds, type BattleEnd, type DeedLog } from "@/engine/Deeds";
import { MatchController, battleEnemyLedger } from "@/engine/MatchController";
import type { BoonSum } from "@/engine/BoonSums";
import type { BoonOffer, BoonTally } from "@/engine/EndlessController";
import type { Feud } from "@/data/feuds";
import { foundScene, lastScene } from "@/hooks/scenes";
import { feudScene, settledScene } from "@/hooks/scenesFeuds";
import { beatenScene, countedScene, raceScene, rivalScene } from "@/hooks/scenesRivals";
import { givesIn, metAs, RIVALS, type RivalId } from "@/data/rivals";
import type { KillRace } from "@/engine/KillRace";
import type { Talk, TalkScene } from "@/hooks/TalkScene";
import { CHEST_POINT, dismissSummons, OutroCinematic, settleField, type OutroDir } from "@/hooks/OutroCinematic";
import { renderBattle } from "@/engine/Renderer";
import { shownAs } from "@/engine/StatusEffectSystem";
import { shownAt } from "@/engine/BossFx";
import { tapFight, tappable } from "@/engine/Taps";
import { clock, standStill } from "@/engine/Clock";
import { dealOpen, type DealAnswer } from "@/engine/Deal";
import { climbing } from "@/engine/RiftFx";
import { bannerShown, KING_HOLDS, KING_TELLS_AT, kingCries, kingDown, kingMutters, kingWakes } from "@/engine/KingWakes";
import { kingForgets, kingHangs, type Hold } from "@/engine/KingClings";
import { kingHushed, kingTells } from "@/engine/EntranceRift";
import { RiftScore } from "@/audio/riftScore";
import { sealIn, type Seal, type SealShow } from "@/engine/SealFx";
import type { DealShown } from "@/components/battle/WarDeal";
import type { ChestTier } from "@/meta/economy";
import { isHoard, type EncounterKind } from "@/data/encounters";
import { preloadClimb } from "@/engine/GateFx";
import { broughtBy, lookOf, movesOf, type Qualities } from "@/data/promotions";
import { wornBody } from "@/assets/wardrobe";
import type { RoomSecret } from "@/data/roomSecrets";
import { hoardTiers } from "@/meta/rewards";
import type { GuestFate } from "@/engine/RoomGuests";
import type { BossNear } from "@/engine/ClawMarks";
import { SfxObserver } from "@/audio/sfx";
import { pickArenaTheme, type ArenaThemeId } from "@/assets/arenaThemes";
import { dungeonRoom, HIDEOUT, soloRoom, type GateDir } from "@/assets/arenaArt";
import { bodiesOf, guestBodies, isVaultMage } from "@/assets/bodies";
import { preloadMimic } from "@/engine/rareFx/mimic";
import { POP_AT } from "@/engine/kits/rares/beats";
import { fetchFirst } from "@/assets/imageSprites";
import { allInSight, FirstSight } from "@/hooks/firstSight";
import { EndlessRooms, endlessRoom } from "@/hooks/endlessRooms";
import { ArenaStage } from "@/engine/ArenaStage";
import { isGiant, onHim } from "@/engine/Rift";
import { EntranceFx, preloadEntrances } from "@/engine/EntranceFx";
import { dungeonBestiaryIds, getDungeon } from "@/data/dungeons";
import { ENDLESS_REROLLS_START } from "@/data/endless";
import type { TierId } from "@/data/tiers";
import { generateEnemyDeck, rivalBudget } from "@/engine/AIDeck";
import { getUnitDef, VAULT_MAGE_MOVES } from "@/data/units";
import { ABILITIES } from "@/data/abilities";
import { FIELD_WIDTH, DEPLOY_TIME_SEC, TICK_MS, TICK_RATE, UNIT_RADIUS } from "@/utils/constants";
import { generateSeed } from "@/utils/rng";
import { LOOSE, PartyWatch, type Party } from "@/components/battle/party";
import { getSettings, lowGraphics, speedOpen } from "@/state/settings";
import type {
  CommanderMods,
  SpellId as CommanderSpellId,
} from "@/meta/commander";

/** Low graphics: the least time between two paints of the battlefield. A
 *  little under 1000/30 so a 60Hz frame that lands a hair early still counts. */
const LOW_PAINT_MS = 1000 / 30 - 4;
/** How near a tap has to come (engine/Taps), field units: to whoever stands in a mark, and
 *  to whoever is held, who has a ring round it. */
const TAP_REACH = UNIT_RADIUS + 12;
const HELD_REACH = 74;
/** Taps that come after the last one that did something belong to it, for so long. */
const SPARE_TAP_MS = 600;
const SPARE_TAP_REACH = 90;

/** A mimic goes all the way down and lies there, and so does a goblin with his sack
 *  beside him; one who got away leaves a moment to be cross in. */
const FALLEN_MS = 1700;
const GONE_MS = 500;

/** The boxes there are to be. The one for loose pets stays once it has come: they do not
 *  last a wave, and the panel is not to come and go with them. */
/** What the Chained Giant asks for, in what the window says. */
function dealShown(c: MatchController): DealShown | null {
  const deal = c.phase === "battle" ? dealOpen(c.state.units) : null;
  return deal && { defId: deal.prey.defId, heals: Math.round((deal.gain / deal.by.maxHp) * 100) };
}

function boxesOf({ members, loose }: Party, had: { current: boolean }): string {
  had.current ||= loose.length > 0;
  return [...members.map((m) => m.defId), ...(had.current ? [LOOSE] : [])].join();
}

/** Battle mode. Solo allows client-side fast-forward; PVP is server-paced at 1×
 *  (a real-time match can't let one client run the sim faster than the other).
 *  Depths is the PvE descent; Endless is the survival wave loop with between-wave
 *  boon picks — both field the whole warband and run a wave director. */
export type BattleMode = "solo" | "pvp" | "depths" | "endless";

/** The arena's way for each path the band can take. */
const GATE_OF: Record<OutroDir, GateDir> = { up: "n", left: "w", right: "e" };

/** Where the path signs stand: their upper left corners as fractions of the
 *  field box, and the width of one of the picture's pixels there. */
export type SignSpots = Record<OutroDir, { x: number; y: number }> & { px: number };

export interface HandCard {
  index: number;
  defId: string;
  selected: boolean;
}

/** Whoever was found on the way through a dungeon (data/survivors), or lies in wait there
 *  (data/rivals), for one room. */
export interface RoomSurvivors {
  along: readonly string[];
  found: string | null;
  /** …who cannot be helped by this warband. */
  stuck: boolean;
  met: boolean;
  /** Who comes to light with the boss's fall. */
  freed: string | null;
  /** Who lies in wait, and how often it has been beaten before. */
  facing: RivalId | null;
  before: number;
  /** Who is fighting the rare one of this room already. */
  feud: Feud | null;
  /** Found, and heard out. */
  onFound: (who: string) => void;
}

export interface BattleUiState {
  phase: MatchPhase;
  tick: number;
  clockSec: number;
  playerActive: number;
  enemyActive: number;
  playerNext: string | null;
  canDeploy: boolean;
  /** Remaining undeployed player cards, for the bottom tray. */
  hand: HandCard[];
  /** Seconds left on the pre-battle countdown, or null when not counting. */
  startCountdownSec: number | null;
  /** Seconds left to place units in deployment, or null when not applicable. */
  deploySecLeft: number | null;
  /** Descent march-in: whether the auto-line-up can be scrapped for manual
   *  placement (the "Regroup" affordance). False outside the depths march-in. */
  canRegroup: boolean;
  /** Boss-floor telegraph banner (rare catalyst / boss incoming), or null. */
  banner: WaveBanner | null;
  /** Endless: the current wave number, or null outside endless. */
  waveNumber: number | null;
  /** Endless: the live between-wave boon pick, or null when a wave is running. */
  intermission: { wave: number; offers: BoonOffer[]; ahead: string[] } | null;
  /** Endless: the boons picked so far this run (for the "your boons" strip). */
  boonsPicked: BoonTally[];
  /** Endless: what they come to, all together (the box at a computer's side). */
  boonSums: BoonSum[];
  /** Endless: Momentum stacks banked, or null when the boon isn't owned. */
  momentumStacks: number | null;
  /** Endless: Berserker's Rhythm's live attack-speed bonus, or null if unowned. */
  rhythmBonus: number | null;
  /** Endless: boon rerolls still banked this run. */
  rerollsLeft: number;
  /** Endless: the capstone wave has been cleared (latches for the run). */
  endlessCompleted: boolean;
  /** Endless: this is the one intermission where claim-or-continue is offered. */
  atFinalWaveChoice: boolean;
  /** Endless: exclusive deep-tier slots already spent this run (one legendary and
   *  one mythic, ever). Surfaced so the pick overlay can say so rather than
   *  leaving the player wondering why those cards stopped appearing. */
  legendarySlotUsed: boolean;
  mythicSlotUsed: boolean;
  /** The commander's equipped battle spell + charge state (one per battle), or
   *  null when no spell is equipped (no HUD button). */
  commanderSpell: { spell: CommanderSpellId; ready: boolean } | null;
  /** Who is about in this treasure room (data/roomSecrets), or null. */
  guest: RoomSecret["kind"] | null;
  /** There is somebody to tap (engine/Taps). */
  tapping: boolean;
  /** The Chained Giant waits for an answer (engine/Deal): nothing moves until he has it. */
  deal: DealShown | null;
  /** The Fallen King has something to say (data/kingStory): all of it, and nothing moves until he is
   *  heard out, or one line while he wakes. */
  king: "tells" | "mutters" | Hold | "cries" | null;
  /** Somebody speaks in a scripted scene (hooks/TalkScene): nothing goes on until it is read, or,
   *  at the fire, it is only said (`waits` false). */
  talk: (Talk & { waits: boolean }) | null;
  /** The Orc's contest (engine/KillRace): who has killed how many. */
  race: Pick<KillRace, "ours" | "his"> | null;
  /** Which of the player's own have come in, in the order of the warband, and LOOSE once
   *  there has been a pet that is none of theirs. */
  party: string;
}

/** Live snapshot of one combatant, for the in-battle stat tooltip. */
export interface InspectedUnit {
  uid: string;
  name: string;
  rarity: Rarity;
  role: string;
  team: Team;
  hp: number;
  maxHp: number;
  /** Unit level (stats below already include the level bake). */
  level: number;
  damage: number;
  attackSpeed: number;
  range: number;
  abilityName: string;
  /** Passive trait names (the unit's "second" mechanics). */
  traits: string[];
  effects: (StatusEffectType | "bleed")[];
  /** Live field position (so the tooltip can sit by the unit). */
  pos: Vec2;
}

export interface UseBattleEngine {
  canvasRef: React.RefObject<HTMLCanvasElement>;
  ui: BattleUiState;
  deployAt: (pos: Vec2) => void;
  /** What the player says to the Chained Giant. */
  answerDeal: (answer: DealAnswer) => void;
  /** The Fallen King has been heard out: he gets up; or on the edge, he slips. */
  heardKing: () => void;
  /** What was said in the scene has been read. */
  talkOn: () => void;
  /** The boss is down: whoever was found on the way, and `freed`, who comes to light now, have their
   *  scene before the chest. False: there is none. */
  startFarewell: (freed: string | null, onOver: () => void) => boolean;
  /** Whoever lay in wait has lost: it gets up, and has something to say. False: there is nobody. */
  startBeaten: (who: RivalId, before: number, onOver: () => void) => boolean;
  /** The rare one is down: whoever fought it all this time comes along. False: there is nobody. */
  startSettled: (feud: Feud, onOver: () => void) => boolean;
  /** The Orc's contest in this room (engine/KillRace), once he is there. */
  raceNow: () => Pick<KillRace, "ours" | "his"> | null;
  /** One of them says something, and nobody waits for it. */
  aside: (who: string, says: string, ms: number) => void;
  selectCard: (index: number) => void;
  speed: number;
  setSpeed: (s: number) => void;
  /** A tap on whoever is held or stands in the wrong place (engine/Taps), `finger` being
   *  half a finger's breadth on the field. False: there was nobody to tap there. */
  tapAt: (pos: Vec2, finger: number) => boolean;
  /** A fight with taps in it, or the count before it: a unit's card opens at a long press, not at a tap. */
  tapsNow: () => boolean;
  /** Tap the count before a battle along, one number at a time. False: nothing counts. */
  hurryStart: () => boolean;
  /** uid of the living unit nearest a field point (within tap radius), or null. */
  pickUnitAt: (pos: Vec2) => string | null;
  /** Live stats for a unit by uid, or null if it's gone/dead. */
  inspectUnit: (uid: string) => InspectedUnit | null;
  /** The player's own just now, for the boxes at a computer's side (WarParty). */
  partyNow: () => Party;
  /** The enemy roster this match actually fielded, for the Compendium: every
   *  enemy defId that appeared (`seen`) and the subset that died (`slain`). */
  enemyLedger: () => { seen: string[]; slain: string[] };
  /** What each of the band has done in it (engine/Deeds), now that it is over. */
  deedLedger: (end: BattleEnd) => DeedLog;
  /** Endless: apply the boon at `offerIndex` from the current intermission. */
  pickBoon: (offerIndex: number) => void;
  /** Endless: spend a banked reroll on a fresh set of offers. */
  rerollBoons: () => void;
  /** Endless: decline the offers for extra healing instead. */
  skipBoon: () => void;
  /** Endless: retire at an intermission, banking the cleared waves' rewards. */
  retireEndless: () => void;
  /** Endless: bank the run as a COMPLETION (legal only past the capstone wave). */
  finishEndless: () => void;
  /** The quest has something under this room's boss (engine/SealFx); call it at the start. */
  layOut: (seal: Seal | null) => void;
  /** The fight is won: it shows as soon as he is gone. In how many ms; null if nothing lies here. */
  breakSeal: () => number | null;
  /** Endless: waves fully cleared this run (0 outside endless). */
  wavesSurvived: () => number;
  /** Post-victory outro: materialize the reward chest up-field and gather the
   *  band in front of it (`onSettled` when they arrive). Precedes the campfire.
   *  `reviveFallen` (default true) picks the fallen back up to join the gather;
   *  the boss's Dungeon-Cleared chest passes false so they stay down (no fire). */
  startOutroChest: (
    tier: ChestTier,
    onSettled: () => void,
    reviveFallen?: boolean
  ) => void;
  /** Open chest `index` (0 = the single reward chest); `onReveal` fires at its
   *  reveal beat (lid fully open). A treasure room's hoard is stood up by the
   *  init effect above, not from the screen — see the StrictMode note there. */
  openOutroChestAt: (index: number, onReveal: () => void) => void;
  /** Open the chest that hides something: `onOut` when it comes out, `onOver` once it is
   *  dealt with and the band is back at the chests. */
  springOutroChest: (secret: RoomSecret, onOut: () => void, onOver: (fate: GuestFate, at: Vec2) => void) => void;
  /** Current chest world points + open state, for tap hit-testing. */
  outroChestPoints: () => {
    index: number;
    point: { x: number; y: number };
    opened: boolean;
  }[];
  /** Post-victory outro: pick up the fallen and gather the whole warband
   *  around the campfire to heal (presentational only — match is resolved). */
  startOutroCamp: (onDone: () => void) => void;
  /** Post-victory outro: file the band off-screen in the chosen direction. */
  outroWalkOff: (dir: OutroDir, onDone: () => void) => void;
  /** Where to put the path signs; null while there is no pixel arena to put
   *  them in. */
  signSpots: () => SignSpots | null;
  /** Post-victory: fetch the next floor's room so it is there at once. */
  preloadNextRoom: (nextIsBoss: boolean, hideoutToo?: boolean) => void;
  /** Descent march-in: scrap the auto-line-up and drop back to manual placement
   *  (clears the fielded warband, returns the hand, re-arms the placement timer). */
  regroup: () => void;
  /** The player's deploy-time marks this floor, to carry to the next floor — or
   *  null if nothing's been fielded. Read at the continue-deeper hand-off. */
  playerFormation: () => FormationMark[] | null;
  /** Has anybody of the warband fallen in this room, and not come back? */
  bandFell: () => boolean;
  /** Cast the commander's equipped battle spell (one charge per battle; the
   *  HUD button). A logged input like deployAt — no-op when not ready. */
  castCommanderSpell: () => void;
}

export function useBattleEngine(
  playerDeck: string[],
  mode: BattleMode = "solo",
  seedOverride?: number,
  /** Depths floor to descend to (ignored outside "depths" mode). */
  floor: number = 1,
  /** Which dungeon to descend (ignored outside "depths" mode). */
  dungeonId: string = "depths",
  /** Player unit levels by defId (missing = 1). Callers must pass a STABLE
   *  object (frozen at mount) — it's a match input, like the seed. */
  unitLevels?: Record<string, number>,
  /** Player equipped item keys by defId (missing = bare). Same contract as
   *  unitLevels: a STABLE object frozen at mount — a match input. */
  itemLoadouts?: ItemLoadouts,
  /** Depths encounter flavor for this floor (default "normal"). A match input
   *  like floor/dungeonId — changing it re-inits the match. */
  encounter: EncounterKind = "normal",
  /** Whether this floor is the boss lair (RNG "hunt for the boss" descent). A
   *  match input; omitted, the WaveController falls back to isBossFloorIn. */
  isBoss?: boolean,
  /** On the boss floor, skip the fusion-quest rare roll (the run already met its
   *  rare on a rare-quarry encounter). A match input. */
  suppressQuestRare?: boolean,
  /** Difficulty tier (Normal/Hard/Elite — shifts monster levels only). A match
   *  input, frozen like the seed. Ignored outside "depths" mode. */
  tier: TierId = "normal",
  /** The previous floor's deploy-time marks (depths descent, floors 2+). When
   *  present, the warband is fielded on these spots and a walk-in cinematic plays
   *  before the countdown. A STABLE object frozen at mount, like unitLevels.
   *  Null/absent = manual placement (floor 1, or non-descent modes). */
  formation: FormationMark[] | null = null,
  /** Compendium slayer bonuses: enemy defId → damage multiplier, precomputed
   *  from lifetime monsterKills (meta/slayer.buildSlayerBonusTable). A STABLE
   *  object frozen at mount, like unitLevels — kills made this match pay out
   *  from the next one. PvE only: applied in depths/endless, ignored in
   *  arena (slayer never touches the fair-fight mode). Missing/empty =
   *  identity. */
  slayerBonuses?: Record<string, number>,
  /** The player's resolved commander talents (meta/commander
   *  resolveCommanderMods over the save's allocation). A STABLE object frozen
   *  at mount, like unitLevels — a match input in EVERY mode (arena mirrors
   *  the flat stat talents onto the AI side). Null/absent = identity. */
  commanderMods?: CommanderMods | null,
  /** The commander's equipped battle spell (save.equippedSpell), frozen at
   *  mount. Null/absent = no spell, no HUD button. */
  commanderSpell?: CommanderSpellId | null,
  /** Which way round this descent goes through the dungeon's rooms (any whole
   *  number; presentation only). */
  roomTurn = 0,
  /** What this treasure room is hiding (data/roomSecrets). Frozen at mount. */
  secret: RoomSecret | null = null,
  /** How near the run's boss is: 2 = two floors on, 1 = behind the next gate (the marks
   *  it has left in the room; engine/ClawMarks). Presentation only. */
  bossNear: BossNear = 0,
  /** The key it is fought at, on top of Elite (data/keys); 0 = none. A match input. */
  key = 0,
  /** Whether 2.5x may be used here (persistence speedsOpen); 1.5x always may. Frozen at mount. */
  fast = true,
  /** Whom of the band has been promoted (data/promotions). A STABLE object frozen at
   *  mount, like unitLevels — a match input. Missing = nobody. */
  unitQuality?: Qualities,
  /** Levels the boss is above his own (data/rift kingRise). Frozen at mount: a match input. */
  bossRise = 0,
  /** The Fallen King has his story to tell, and waits until he is heard out. Presentation only. */
  kingHasStory = false,
  /** And on the edge of the hole, before what comes up after him: his last words, and he hangs on for them. */
  kingHasLast = false,
  /** Who has been found on the way through the dungeon and walks along, and who is found in this
   *  room: for the second time (`met`), or the first. Frozen at mount: a match input. */
  survivors: RoomSurvivors | null = null
): UseBattleEngine {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const controllerRef = useRef<MatchController | null>(null);
  const sceneRef = useRef<TalkScene | null>(null);
  const asideRef = useRef<{ who: string; says: string; until: number } | null>(null);
  const rafRef = useRef<number>(0);
  const accRef = useRef<number>(0);
  const lastRef = useRef<number>(0);
  // Matches start at the player's preferred speed (PVP is server-paced, and a dungeon
  // not beaten on this difficulty yet is fought at 1×).
  const wanted = getSettings().defaultSpeed;
  const initialSpeed = mode === "pvp" || !speedOpen(wanted, fast) ? 1 : wanted;
  const speedRef = useRef<number>(initialSpeed);
  const lastTapRef = useRef<{ at: number; pos: Vec2 } | null>(null);
  // Backdrop for this match. Arena rotates through the fantasy themes (picked
  // from the seed, so replays match); Depths is always the torchlit dungeon;
  // PVP keeps the classic field.
  const themeRef = useRef<ArenaThemeId>("grassField");
  // The arena of this match, and the monsters' entrances into it.
  const stageRef = useRef<ArenaStage | null>(null);
  const entrancesRef = useRef<EntranceFx | null>(null);
  /** Endless goes from room to room. */
  const roomsRef = useRef<EndlessRooms | null>(null);
  // Turns snapshot diffs into unit sound effects (presentation-only).
  const sfxRef = useRef<SfxObserver>(new SfxObserver());
  const scoreRef = useRef<RiftScore>(new RiftScore());
  /** The Fallen King has been heard out. */
  const heardRef = useRef(false);
  const tellsNow = (state: Pick<BattleSnapshot, "arrivals">): boolean => kingHasStory && !heardRef.current && (kingWakes(state) ?? 0) >= KING_TELLS_AT;
  /** On the edge: how many of the places he talks in (KING_HOLDS) are behind him. */
  const hungRef = useRef(0);
  const hangsNow = (c: MatchController): Hold | null => {
    const next = KING_HOLDS[hungRef.current];
    return kingHasLast && next && c.phase === "battle" && (kingDown(c.state) ?? 0) >= next[1] ? next[0] : null;
  };
  /** The Orc has stormed in and been heard out; and what he has called out since. */
  const bargedRef = useRef(false);
  const calledRef = useRef(new Set<string>());
  const bargesNow = (c: MatchController): boolean => c.phase === "battle" && !bargedRef.current && !!c.state.race?.on;
  const callsOut = (c: MatchController): void => {
    const { race, units } = c.state;
    if (c.phase !== "battle" || !race || !units.some((u) => u.uid === race.who && u.state !== "dead")) return;
    const { counts, behind } = RIVALS.orc.race!;
    const says = race.his >= counts.at ? counts.says : race.ours - race.his >= behind.by ? behind.says : null;
    if (!says || calledRef.current.has(says) || performance.now() < (asideRef.current?.until ?? 0)) return;
    calledRef.current.add(says);
    asideRef.current = { who: "orc", says, until: performance.now() + 2600 };
  };
  const hushedRef = useRef(new Set<string>());
  /** From the first of them to the last. */
  const pleadsNow = (c: MatchController): boolean => kingHasLast && hungRef.current < KING_HOLDS.length && (hungRef.current > 0 || hangsNow(c) !== null);
  // Post-victory walk cinematic. Steps in the rAF loop; the sim tick is a
  // no-op once the match resolves, so the two never fight.
  const outroRef = useRef<OutroCinematic | null>(null);
  const sealRef = useRef<SealShow | null>(null);
  /** Whoever came out of a chest: how long it has been dealt with, and whom to tell. */
  const guestRef = useRef<{ overFor: number; onOver: (fate: GuestFate, at: Vec2) => void } | null>(null);
  // Floor-ENTRY march-in cinematic (the descent auto-line-up). Kept separate
  // from outroRef so the victory outro and a next-floor walk-in never collide.
  const introRef = useRef<OutroCinematic | null>(null);
  /** Holds the clock until the battle can be seen. */
  const sightRef = useRef<FirstSight | null>(null);
  // Boss-BRACE cinematic (survivors pull into a row when a boss telegraphs). Its
  // own ref — it fires mid-battle, unrelated to the deployment/victory beats.
  const braceRef = useRef<OutroCinematic | null>(null);

  const partyRef = useRef<PartyWatch | null>(null);
  const looseRef = useRef(false);
  const partyNow = useCallback((): Party => {
    const state = controllerRef.current?.state;
    return (state && partyRef.current?.see(state.units, state.tick)) || { members: [], loose: [] };
  }, []);

  const [ui, setUi] = useState<BattleUiState>(() => {
    // A march-in floor fields the warband at construction, so the reserve tray
    // must start EMPTY — otherwise the default (all 4 cards) flashes for one
    // throttle cycle before the first sync empties it. Regroup returns the cards.
    const marchIn = !!formation && formation.length > 0;
    return {
      phase: "deployment",
      tick: 0,
      clockSec: 120,
      playerActive: marchIn ? Math.min(playerDeck.length, 4) : 0,
      enemyActive: 0,
      playerNext: marchIn ? null : playerDeck[0] ?? null,
      canDeploy: !marchIn,
      hand: marchIn
        ? []
        : playerDeck.slice(0, 4).map((defId, index) => ({
            index,
            defId,
            selected: index === 0,
          })),
      startCountdownSec: null,
      deploySecLeft: marchIn ? null : DEPLOY_TIME_SEC,
      canRegroup: marchIn,
      banner: null,
      waveNumber: mode === "endless" ? 1 : null,
      intermission: null,
      boonsPicked: [],
      boonSums: [],
      momentumStacks: null,
      rhythmBonus: null,
      rerollsLeft: ENDLESS_REROLLS_START,
      endlessCompleted: false,
      atFinalWaveChoice: false,
      legendarySlotUsed: false,
      mythicSlotUsed: false,
      commanderSpell: null,
      guest: null,
      tapping: false,
      deal: null,
      king: null,
      talk: null,
      race: null,
      party: marchIn ? playerDeck.slice(0, 4).join() : "",
    };
  });
  const [speed, setSpeedState] = useState<number>(initialSpeed);

  const setSpeed = useCallback(
    (s: number) => {
      // In PVP the sim is server-paced; ignore client speed changes and stay 1×.
      if (mode === "pvp" || !speedOpen(s, fast)) return;
      speedRef.current = s;
      setSpeedState(s);
    },
    [mode, fast]
  );

  // (Re)initialize a match whenever the deck, seed or mode changes.
  useEffect(() => {
    const seed = seedOverride ?? generateSeed();
    if (mode === "depths" || mode === "endless") {
      // No enemy deck — the wave director inside the controller builds the horde
      // from the seed (a floor for Depths, an unbounded loop for Endless).
      controllerRef.current = new MatchController(seed, playerDeck.slice(0, 4), [], {
        mode,
        floor,
        dungeonId,
        unitLevels,
        unitQuality,
        itemLoadouts,
        encounter,
        isBoss,
        suppressQuestRare,
        tier,
        key,
        bossRise,
        // Depths floors 2+: field on the previous floor's marks (the march-in).
        formation: formation ?? undefined,
        survivors: survivors ? [...survivors.along, ...(survivors.found && !survivors.stuck ? [survivors.found] : [])] : undefined,
        rival: survivors?.facing,
        feud: !!survivors?.feud,
        slayerBonuses,
        commanderMods,
        commanderSpell,
        secret,
      });
    } else {
      const enemyDeck = generateEnemyDeck(seed, undefined, rivalBudget(playerDeck));
      controllerRef.current = new MatchController(
        seed,
        playerDeck.slice(0, 4),
        enemyDeck,
        // No slayerBonuses: slayer is a PvE-only system — arena neither earns
        // kills (battleGrant gates on mode) nor applies the bonus (a tabled
        // skeleton would otherwise boost hits on Necromancer summons here).
        // commanderMods DOES apply — the controller stat-mirrors it onto the
        // AI side, so arena stays a fair fight as the commander levels.
        { unitLevels, unitQuality, itemLoadouts, commanderMods, commanderSpell }
      );
    }
    partyRef.current = new PartyWatch(playerDeck.slice(0, 4));
    looseRef.current = false;
    themeRef.current =
      mode === "solo" ? pickArenaTheme(seed)
      : mode === "depths" ? getDungeon(dungeonId).theme
      : mode === "endless" ? "dungeon"
      : "grassField";
    // The dungeon's rooms have ways in and out; Endless begins in the Depths'
    // first one (hooks/endlessRooms). Solo battles are fought in the same places without any.
    const theme = themeRef.current;
    const room =
      mode === "depths" ? (encounter === "hideout" ? HIDEOUT : dungeonRoom(theme, floor, !!isBoss, roomTurn))
      : mode === "endless" ? endlessRoom(1)
      : soloRoom(theme);
    stageRef.current = room ? new ArenaStage(room) : null;
    if (stageRef.current && mode === "depths" && !isBoss && encounter !== "hideout") stageRef.current.boss = bossNear;
    entrancesRef.current = stageRef.current ? new EntranceFx(stageRef.current) : null;
    if (mode === "depths" || mode === "endless") preloadEntrances();
    const { enemyDeck: rivals, enemyQuality } = controllerRef.current;
    const foes = mode === "depths" ? dungeonBestiaryIds(getDungeon(dungeonId)) : rivals.map((id) => lookOf(id, enemyQuality[id]));
    // (In the pictures they wear here: hooks/useWardrobe.)
    const others = [...(survivors?.along ?? []), survivors?.found, survivors?.freed, survivors?.facing, survivors?.feud?.unit, survivors?.feud?.too].filter((id) => !!id) as string[];
    const band = [...playerDeck.slice(0, 4).map(wornBody), ...others];
    // The walks and blows of whoever fights here come before anybody else's, but
    // not before the room. (Anybody may turn into a sheep at any moment, and
    // nobody deploys it.)
    const bodies = mode === "depths" ? foes.flatMap((id) => bodiesOf(id, tier === "normal")) : [];
    // (And whoever might be sitting in one of the chests.)
    const guests = secret ? guestBodies(hoardTiers(encounter, tier)) : [];
    if (secret) preloadMimic();
    const along = [...playerDeck.slice(0, 4).flatMap((id) => broughtBy(id, unitQuality?.[id])), ...rivals.flatMap((id) => broughtBy(id, enemyQuality[id]))];
    if (along.includes("pit_brute")) preloadClimb();
    const moves = () => fetchFirst([...band, ...along, ...guests, ...foes, ...bodies, "sheep"]);
    // A match against somebody else runs on the server's clock.
    if (mode === "pvp") moves();
    sightRef.current = mode === "pvp" ? null : new FirstSight(() => allInSight({ stage: stageRef.current, band, foes, entrances: mode === "depths" }), moves);
    sfxRef.current = new SfxObserver();
    scoreRef.current = new RiftScore();
    roomsRef.current =
      mode !== "endless" ? null
      : new EndlessRooms(
          (next) => canvasRef.current && ArenaStage.preload(next, canvasRef.current.width, canvasRef.current.height),
          (next, cast) => {
            stageRef.current = new ArenaStage(next);
            entrancesRef.current = new EntranceFx(stageRef.current);
            scoreRef.current = new RiftScore();
            sightRef.current = new FirstSight(() => allInSight({ stage: stageRef.current, band: [], foes: cast, entrances: true }));
          }
        );
    heardRef.current = false;
    hungRef.current = 0;
    bargedRef.current = false;
    calledRef.current.clear();
    hushedRef.current.clear();
    kingHushed();
    kingForgets();
    outroRef.current = null;
    guestRef.current = null;
    introRef.current = null;
    braceRef.current = null;
    sceneRef.current = null;
    asideRef.current = null;
    // Treasure room: no fight — stand the hoard up RIGHT HERE, in lockstep with
    // the controller. Doing this in a separate BattleScreen effect raced the
    // init: StrictMode's double-mount re-ran this effect and nulled outroRef
    // AFTER the one-shot setup, orphaning the chests. Tiers are static, so the
    // reward roll (computeTreasureRewards) lines up chest-for-chest.
    if (mode === "depths" && isHoard(encounter) && controllerRef.current) {
      const outro = new OutroCinematic(controllerRef.current.state);
      outro.gatherAtChests(hoardTiers(encounter, tier), () => {});
      outroRef.current = outro;
    }
    // Descent march-in: the controller fielded the warband on the previous
    // floor's marks behind a hold (see MatchController.introHold). Play the
    // walk-in, then release the hold so the normal 3s countdown begins. Set up
    // here in lockstep with the controller (same StrictMode reasoning as the
    // treasure-room block above).
    const mc = controllerRef.current;
    // Somebody is found in this room: that is a scene of its own (hooks/scenes), and lets go of them too.
    if (mc?.isIntroHeld() && survivors?.found) {
      const { found, met, stuck, onFound } = survivors;
      sceneRef.current = foundScene(mc.state, found, met, stuck, () => {
        mc.releaseIntroHold();
        onFound(found);
      });
    }
    if (mc?.isIntroHeld() && survivors?.facing) {
      const { facing, before, met, onFound } = survivors;
      sceneRef.current = rivalScene(mc.state, facing, before, met, () => {
        mc.releaseIntroHold();
        onFound(metAs(facing, before));
      });
    }
    if (mc?.isIntroHeld() && survivors?.feud) {
      const { feud, met, onFound } = survivors;
      sceneRef.current = feudScene(mc.state, feud, met, () => {
        mc.releaseIntroHold();
        onFound(feud.unit);
      });
    }
    if (mc?.isIntroHeld() && !sceneRef.current) {
      const intro = new OutroCinematic(mc.state);
      intro.walkIn(() => {
        mc.releaseIntroHold();
        introRef.current = null;
      });
      introRef.current = intro;
    }
    accRef.current = 0;
    lastRef.current = performance.now();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playerDeck.join(","), seedOverride, mode, floor, dungeonId, encounter, isBoss, suppressQuestRare, tier, key]);

  // The combined loop.
  useEffect(() => {
    const ctrl = controllerRef.current;
    if (!ctrl) return;
    let uiThrottle = 0;
    let lastPaint = -Infinity;
    /** Real ms since this fight was decided. */
    let overFor = 0;

    const loop = (now: number) => {
      const c = controllerRef.current;
      if (!c) return;
      const real = Math.min(250, now - lastRef.current);
      lastRef.current = now;
      const run = c.endlessStatus();
      if (run) roomsRef.current?.look(run.wave, !!run.intermission);
      // Nothing moves until there is something to see.
      const dt = sightRef.current?.holds(real) ? 0 : real;
      // (The goblin is chased in his own time: at three times the speed there would be
      // nothing to see. Nor could a finger keep up while there is somebody to tap.)
      const slow = c.guestNow()?.kind === "goblin" || climbing(c.state) || kingWakes(c.state) !== null || (speedRef.current > 1 && c.phase === "battle" && tappable(c.state.units).length > 0);
      // (While somebody makes up their mind the pictures stand still too.)
      const waiting = c.phase === "battle" && !!dealOpen(c.state.units);
      standStill(waiting);
      accRef.current = waiting ? 0 : accRef.current + dt * (slow ? 1 : speedRef.current);

      // Fixed-timestep simulation.
      let steps = 0;
      while (accRef.current >= TICK_MS && steps < 8) {
        // (He has lifted his head: he talks, and only then goes on. The same when he hangs on the edge.)
        if (tellsNow(c.state) || hangsNow(c) || bargesNow(c)) {
          accRef.current = 0;
          break;
        }
        if (c.phase === "battle") sceneRef.current?.settles();
        c.tick();
        accRef.current -= TICK_MS;
        steps++;
      }

      // (The Orc has stormed in: first he says what this is about.)
      if (bargesNow(c) && (!sceneRef.current || sceneRef.current.over())) {
        sceneRef.current = raceScene(c.state, !!survivors?.met, () => {
          bargedRef.current = true;
          survivors?.onFound("orc");
        });
        if (!sceneRef.current) bargedRef.current = true;
      }
      if (bargedRef.current) callsOut(c);
      kingTells(tellsNow(c.state));
      kingHangs(hangsNow(c), clock());
      if (hangsNow(c)) for (const ft of c.state.floatingTexts) hushedRef.current.add(ft.id);

      // Presentational walk cinematics (real dt — not sim-paced): the post-
      // victory outro, and the floor-entry march-in. At most one is ever active.
      const over = c.phase === "victory" || c.phase === "defeat" || c.phase === "draw";
      overFor = over ? overFor + dt : 0;
      const scene = sceneRef.current;
      // (Whoever a scene directs is left to it.)
      const staged = !!scene && !scene.over();
      if (over && (!outroRef.current || outroRef.current.handedOver())) settleField(staged ? { ...c.state, units: [] } : c.state, dt, overFor);
      // A room won in a dungeon: the summons go before the chest comes.
      let fading =
        mode === "depths" && c.phase === "victory" && !outroRef.current
          ? dismissSummons(c.state, overFor)
          : null;
      // The goblin has seen to his way out beforehand: it opens as he sets off.
      if (c.guestNow()?.kind === "goblin") {
        if (!c.state.units.some((u) => u.bossMove?.id === "goblin_pops" && u.bossMove.t < POP_AT[5])) outroRef.current?.clearOut();
        const goblin = c.state.units.find((u) => u.bossMove?.id === "goblin_runs");
        if (goblin && goblin.state !== "dead") stageRef.current?.open(goblin.bossMove!.spots!.slice(-1)[0].x > FIELD_WIDTH / 2 ? "e" : "w", clock());
      }
      // Whoever came out of a chest is dealt with: seen to its end, and then the band goes
      // back to the others.
      const guest = c.guestNow();
      const waits = guestRef.current;
      if (guest?.fate && waits && !over) {
        waits.overFor += dt;
        settleField(c.state, dt, waits.overFor);
        fading = dismissSummons(c.state, waits.overFor);
        if (waits.overFor > (guest.fate === "fled" ? GONE_MS : FALLEN_MS)) {
          const at = c.state.units.find((u) => u.uid === guest.uid)?.pos ?? CHEST_POINT;
          guestRef.current = null;
          c.guestGone();
          outroRef.current?.takeBack();
          waits.onOver(guest.fate, { ...at });
        }
      }
      outroRef.current?.step(dt);
      introRef.current?.step(dt);
      scene?.step(dt);

      // Boss brace: when the engine freezes for a boss/rare entrance, stand up the
      // retreat cinematic. If the engine's
      // failsafe released before the lerp finished, drop the stale cinematic.
      if (c.isBraceHeld()) {
        if (!braceRef.current) {
          const cine = new OutroCinematic(c.state);
          cine.braceToRow(c.braceRowTargets(), () => {
            c.releaseBrace();
            braceRef.current = null;
          });
          braceRef.current = cine;
        }
      } else if (braceRef.current) {
        braceRef.current = null;
      }
      braceRef.current?.step(dt);

      // Render + sound. The SfxObserver diffs consecutive snapshots to voice
      // deaths/attacks/casts/deploys — render-side, never touching the sim.
      const canvas = canvasRef.current;
      const plain = c.snapshot();
      const frameSnap = scene && scene.actors.length + scene.vfx.length + scene.arrivals.length + scene.shots.length > 0
        ? { ...plain, ...(scene.shots.length > 0 && { staged: true as const, projectiles: [...plain.projectiles, ...scene.shots] }), units: [...plain.units, ...scene.actors], vfx: [...plain.vfx, ...scene.vfx], arrivals: [...(plain.arrivals ?? []), ...scene.arrivals] }
        : plain;
      const show = scene?.show() ?? null;
      // Low graphics paints 30 times a second (every other frame at 60Hz).
      // Only the painting: the simulation above and the sounds below keep
      // their own pace.
      const paint = !lowGraphics() || now - lastPaint >= LOW_PAINT_MS;
      if (paint) lastPaint = now;
      if (canvas && paint) {
        const ctx = canvas.getContext("2d");
        const leaving = outroRef.current?.leaving() ?? null;
        if (outroRef.current?.goingDark()) stageRef.current?.goDark(clock());
        if (ctx)
          renderBattle(ctx, frameSnap, {
            stage: stageRef.current,
            entrances: entrancesRef.current,
            // Held ticks (a brace, a boon pick) leave the entrances standing still.
            tickFrac:
              staged || (scene && c.phase === "deployment") || c.isBraceHeld() || c.endlessStatus()?.intermission
                ? 0
                : Math.min(1, accRef.current / TICK_MS),
            leaving: leaving ? GATE_OF[leaving] : null,
            fading,
            hushed: hushedRef.current,
            hero: playerDeck[0],
            seal: sealRef.current,
            placing: c.canDeploy("player") && !!c.nextCard("player"),
            campfire: outroRef.current?.campfire() ?? show?.fire ?? null,
            dark: show?.dark,
            props: show?.props,
            chests: outroRef.current?.chests() ?? null,
            facings: (outroRef.current ?? introRef.current)?.facings() ?? scene?.headings ?? null,
          });
      }
      sfxRef.current.observe(frameSnap);
      if (c.phase === "battle") scoreRef.current.observe(frameSnap, pleadsNow(c));

      // Throttled UI sync (~6/s).
      uiThrottle += real;
      if (uiThrottle >= 160) {
        uiThrottle = 0;
        const snap = c.snapshot();
        const est = c.endlessStatus();
        setUi({
          phase: snap.phase,
          tick: snap.tick,
          clockSec: Math.ceil(snap.clockTicks / TICK_RATE),
          playerActive: c.countActive("player"),
          enemyActive: c.countActive("enemy"),
          playerNext: c.nextCard("player"),
          canDeploy: c.canDeploy("player"),
          hand: c.playerHand(),
          startCountdownSec: c.startCountdownSec(),
          deploySecLeft: c.deploySecLeft(),
          canRegroup: c.canRegroup() && !staged,
          banner: bannerShown(snap),
          waveNumber: est ? est.wave : null,
          intermission: est?.intermission ?? null,
          boonsPicked: est?.boonsPicked ?? [],
          boonSums: c.boonSums(),
          momentumStacks: est?.momentumStacks ?? null,
          rhythmBonus: est?.rhythmBonus ?? null,
          rerollsLeft: est?.rerollsLeft ?? 0,
          endlessCompleted: est?.completedFinalWave ?? false,
          atFinalWaveChoice: est?.atFinalWaveChoice ?? false,
          legendarySlotUsed: est?.legendarySlotUsed ?? false,
          mythicSlotUsed: est?.mythicSlotUsed ?? false,
          commanderSpell: c.commanderSpellStatus(),
          guest: guest && !guest.fate ? guest.kind : null,
          tapping: c.phase === "battle" && tappable(c.state.units).length > 0,
          deal: dealShown(c),
          king: tellsNow(c.state) ? "tells" : hangsNow(c) ?? (c.phase !== "battle" ? null : !kingHasStory && kingMutters(c.state) ? "mutters" : !kingHasLast && kingCries(c.state) ? "cries" : null),
          talk: talkNow(c),
          race: c.phase === "battle" ? raceNow() : null,
          party: boxesOf(partyNow(), looseRef),
        });
      }

      rafRef.current = requestAnimationFrame(loop);
    };

    rafRef.current = requestAnimationFrame(loop);
    return () => {
      roomsRef.current?.leave();
      cancelAnimationFrame(rafRef.current);
      standStill(false);
      kingHushed();
      kingForgets();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playerDeck.join(","), seedOverride, mode, floor, dungeonId]);

  const raceNow = useCallback((): Pick<KillRace, "ours" | "his"> | null => {
    const race = controllerRef.current?.state.race;
    return race?.on ? { ours: race.ours, his: race.his } : null;
  }, []);
  const heardKing = useCallback(() => {
    if (controllerRef.current && hangsNow(controllerRef.current)) hungRef.current++;
    else heardRef.current = true;
    setUi((prev) => ({ ...prev, king: null }));
  }, []);
  const talkNow = (c: MatchController): BattleUiState["talk"] => {
    const said = sceneRef.current?.talk();
    if (said) return { ...said, waits: true };
    const one = asideRef.current;
    const at = one && performance.now() < one.until ? c.state.units.find((u) => u.team === "player" && u.defId === one.who)?.pos : undefined;
    return one && at ? { id: "aside", who: one.who, says: one.says, at: { ...at }, waits: false } : null;
  };
  const talkOn = useCallback(() => {
    sceneRef.current?.next();
    const c = controllerRef.current;
    if (c) setUi((prev) => ({ ...prev, talk: talkNow(c) }));
  }, []);
  const startFarewell = useCallback((freed: string | null, onOver: () => void): boolean => {
    const c = controllerRef.current;
    sceneRef.current = c ? lastScene(c.state, dungeonId, freed, onOver) : null;
    return !!sceneRef.current;
  }, [dungeonId]);
  const startBeaten = useCallback((who: RivalId, before: number, onOver: () => void): boolean => {
    const c = controllerRef.current;
    const race = who === "orc" && raceNow();
    sceneRef.current = !c ? null : race ? countedScene(c.state, race, onOver) : beatenScene(c.state, who, before, givesIn(who, before), onOver);
    return !!sceneRef.current;
  }, []);
  const startSettled = useCallback((feud: Feud, onOver: () => void): boolean => {
    const c = controllerRef.current;
    sceneRef.current = c ? settledScene(c.state, feud, onOver) : null;
    return !!sceneRef.current;
  }, []);
  const aside = useCallback((who: string, says: string, ms: number) => {
    asideRef.current = { who, says, until: performance.now() + ms };
  }, []);
  const answerDeal = useCallback((answer: DealAnswer) => {
    if (controllerRef.current?.answerDeal(answer)) setUi((prev) => ({ ...prev, deal: null }));
  }, []);

  const deployAt = useCallback((pos: Vec2) => {
    const c = controllerRef.current;
    if (!c) return;
    const card = c.nextCard("player");
    if (!card) return;
    c.deploy("player", card, pos);
  }, []);

  const selectCard = useCallback((index: number) => {
    const c = controllerRef.current;
    if (!c) return;
    c.selectCard(index);
    // Reflect the new selection immediately rather than waiting for the throttle.
    setUi((prev) => ({
      ...prev,
      playerNext: c.nextCard("player"),
      hand: c.playerHand(),
    }));
  }, []);

  const tapAt = useCallback((pos: Vec2, finger: number): boolean => {
    const c = controllerRef.current;
    if (!c) return false;
    const now = performance.now();
    let best: string | null = null;
    let bestD = Infinity;
    for (const { unit, use, at: spot } of c.phase === "battle" ? tappable(c.state.units) : []) {
      const at = spot ?? shownAt(unit, 0, clock());
      const d = Math.hypot(at.x - pos.x, at.y - pos.y);
      if (d <= Math.max(use === "free" || use === "shut" ? HELD_REACH : TAP_REACH, finger) && d < bestD) {
        bestD = d;
        best = unit.uid;
      }
    }
    if (best && c.tapUnit(best)) {
      lastTapRef.current = { at: now, pos };
      return true;
    }
    // One tap too many, now that it is free: it was not meant for anything else.
    const was = lastTapRef.current;
    return !!was && now - was.at < SPARE_TAP_MS && Math.hypot(was.pos.x - pos.x, was.pos.y - pos.y) < SPARE_TAP_REACH;
  }, []);

  /** A tap while the battle counts down brings on the next number. True if the tap was for
   *  that, one too many after it included. (Online the server counts.) */
  const hurriedRef = useRef(-Infinity);
  const hurryStart = useCallback((): boolean => {
    const c = controllerRef.current;
    if (!c || mode === "pvp") return false;
    const now = performance.now();
    if (!c.hurryStart()) return c.phase === "battle" && now - hurriedRef.current < SPARE_TAP_MS;
    hurriedRef.current = now;
    setUi((prev) => ({ ...prev, startCountdownSec: c.startCountdownSec() }));
    return true;
  }, [mode]);

  // (In his own room all the time, not only once he has come in.)
  const tapRoom = mode === "depths" && !!isBoss;
  const tapsNow = useCallback((): boolean => {
    const c = controllerRef.current;
    if (tapRoom || !c) return tapRoom;
    return c.phase === "deployment" ? c.startCountdownSec() !== null : c.phase === "battle" && tapFight(c.state.units);
  }, [tapRoom]);

  const pickUnitAt = useCallback((pos: Vec2): string | null => {
    const c = controllerRef.current;
    if (!c) return null;
    const hitR = UNIT_RADIUS + 10; // a little forgiving for touch
    let best: string | null = null;
    let bestD = hitR * hitR;
    for (const u of c.state.units) {
      if (u.state === "dead") continue;
      const dx = u.pos.x - pos.x;
      const dy = u.pos.y - pos.y;
      const d = dx * dx + dy * dy;
      if (d <= bestD) {
        bestD = d;
        best = u.uid;
      }
    }
    // The Giant is all over the top of the room: wherever nobody else stands, it is him.
    return best ?? c.state.units.find((u) => isGiant(u) && u.state !== "dead" && onHim(u, pos))?.uid ?? null;
  }, []);

  const inspectUnit = useCallback((uid: string): InspectedUnit | null => {
    const c = controllerRef.current;
    if (!c) return null;
    const tapped = c.state.units.find((x) => x.uid === uid);
    if (!tapped || tapped.state === "dead") return null;
    // (One of the Archmage's pictures of himself does not give itself away.)
    const u = c.state.units.find((x) => x.uid === tapped.pictureOf) ?? tapped;
    const def = getUnitDef(u.defId);
    const own = [...(def.traits?.map((t) => (t.only ? `${t.name} (${t.only})` : t.name)) ?? []), ...(def.nature ? [def.nature.name] : [])];
    return {
      uid: tapped.uid,
      name: def.name,
      rarity: u.raised?.to ?? def.rarity,
      role: def.role,
      team: u.team,
      hp: Math.ceil(u.hp),
      maxHp: u.maxHp,
      level: u.level,
      damage: u.damage,
      attackSpeed: u.attackSpeed,
      range: u.range,
      abilityName: u.limb || u.growth ? "" : ABILITIES[u.ability]?.name ?? "",
      traits: isVaultMage(u) ? [...own, ...VAULT_MAGE_MOVES] : [...movesOf(u.defId, u.raised?.to).map((id) => ABILITIES[id].name), ...own],
      effects: u.effects.map(shownAs),
      pos: { x: tapped.pos.x, y: tapped.pos.y },
    };
  }, []);

  const layOut = useCallback((seal: Seal | null) => {
    sealRef.current = seal && { ...seal, from: null };
  }, []);
  const breakSeal = useCallback((): number | null => {
    const c = controllerRef.current;
    const seal = sealRef.current;
    const wait = c && seal ? sealIn(c.state.units, seal, clock()) : null;
    if (!seal || wait === null) return null;
    sealRef.current = { ...seal, from: clock() + wait };
    return wait * 1000;
  }, []);

  const enemyLedger = useCallback((): { seen: string[]; slain: string[] } => {
    const c = controllerRef.current;
    // Endless prunes dead-enemy corpses between waves, so scanning the live unit
    // list would miss most of the roster — the controller keeps the run ledger.
    const endless = c?.endlessLedger();
    if (endless) return endless;
    // `slain` is a MULTISET (one entry per kill) so slay bounties count each
    // Spore Pod, not one per run — see battleEnemyLedger.
    return c ? battleEnemyLedger(c.state.units) : { seen: [], slain: [] };
  }, []);

  const deedLedger = useCallback((end: BattleEnd): DeedLog => {
    const c = controllerRef.current;
    return c ? battleDeeds(c.state.deeds, c.state.units, c.playerDeck, end) : {};
  }, []);

  /** Push the controller's post-action endless state into the UI immediately,
   *  rather than waiting for the throttled sync — the overlay has to close (or
   *  re-render new offers) on the same tap that caused it. */
  const syncEndless = useCallback(() => {
    const c = controllerRef.current;
    if (!c) return;
    const est = c.endlessStatus();
    setUi((prev) => ({
      ...prev,
      waveNumber: est ? est.wave : prev.waveNumber,
      intermission: est?.intermission ?? null,
      boonsPicked: est?.boonsPicked ?? prev.boonsPicked,
      boonSums: c.boonSums(),
      rerollsLeft: est?.rerollsLeft ?? prev.rerollsLeft,
      endlessCompleted: est?.completedFinalWave ?? prev.endlessCompleted,
      atFinalWaveChoice: est?.atFinalWaveChoice ?? false,
      legendarySlotUsed: est?.legendarySlotUsed ?? prev.legendarySlotUsed,
      mythicSlotUsed: est?.mythicSlotUsed ?? prev.mythicSlotUsed,
    }));
  }, []);

  const pickBoon = useCallback(
    (offerIndex: number) => {
      controllerRef.current?.pickBoon(offerIndex);
      syncEndless();
    },
    [syncEndless]
  );

  const rerollBoons = useCallback(() => {
    controllerRef.current?.rerollBoons();
    syncEndless();
  }, [syncEndless]);

  const skipBoon = useCallback(() => {
    controllerRef.current?.skipBoon();
    syncEndless();
  }, [syncEndless]);

  /** Bank the run as a COMPLETION (wave-100 capstone only). */
  const finishEndless = useCallback(() => {
    const c = controllerRef.current;
    if (!c) return;
    if (c.finishEndless()) {
      setUi((prev) => ({ ...prev, phase: "victory", intermission: null }));
    }
  }, []);

  const retireEndless = useCallback(() => {
    const c = controllerRef.current;
    if (!c) return;
    if (c.retireEndless()) {
      // Close the intermission overlay and surface the end-of-run immediately
      // rather than waiting for the throttled sync.
      setUi((prev) => ({ ...prev, phase: "defeat", intermission: null }));
    }
  }, []);

  const wavesSurvived = useCallback((): number => {
    return controllerRef.current?.wavesSurvived() ?? 0;
  }, []);

  const startOutroChest = useCallback(
    (tier: ChestTier, onSettled: () => void, reviveFallen = true) => {
      const c = controllerRef.current;
      if (!c) {
        onSettled();
        return;
      }
      outroRef.current = new OutroCinematic(c.state);
      outroRef.current.gatherAtChest(tier, onSettled, reviveFallen);
    },
    []
  );

  const openOutroChestAt = useCallback((index: number, onReveal: () => void) => {
    outroRef.current?.openChestAt(index, onReveal);
  }, []);

  const springOutroChest = useCallback(
    (hidden: RoomSecret, onOut: () => void, onOver: (fate: GuestFate, at: Vec2) => void) => {
      const o = outroRef.current;
      const c = controllerRef.current;
      if (!o || !c) return;
      const chests = o.chests() ?? [];
      o.springChestAt(hidden.chest, hidden.kind, () => {
        o.handOver();
        accRef.current = 0;
        guestRef.current = { overFor: 0, onOver };
        c.letOutGuest(chests.map(({ x, y }) => ({ x, y })), chests[hidden.chest].tier);
        onOut();
      });
    },
    []
  );

  const outroChestPoints = useCallback(() => {
    return outroRef.current?.chestPoints() ?? [];
  }, []);

  const startOutroCamp = useCallback((onDone: () => void) => {
    const c = controllerRef.current;
    if (!c) {
      onDone();
      return;
    }
    // Reuse the cinematic from the chest beat if one is already running, so the
    // opened chest lingers up-field as the band strolls down to the fire.
    if (!outroRef.current) outroRef.current = new OutroCinematic(c.state);
    outroRef.current.gatherAtCamp(onDone);
  }, []);

  const outroWalkOff = useCallback((dir: OutroDir, onDone: () => void) => {
    const o = outroRef.current;
    if (!o) {
      onDone();
      return;
    }
    const st = stageRef.current;
    const ways = !!st && st.hasWays();
    o.walkOff(dir, onDone, ways ? (lane) => st.way(GATE_OF[dir], lane) : undefined);
  }, []);

  const signSpots = useCallback((): SignSpots | null => {
    const st = stageRef.current;
    const cv = canvasRef.current;
    if (!st || !cv || !st.hasWays()) return null;
    const at = st.signSpots();
    const f = (p: { x: number; y: number }) => ({ x: p.x / cv.width, y: p.y / cv.height });
    return { up: f(at.n), left: f(at.w), right: f(at.e), px: st.pixel / cv.width };
  }, []);

  /** Fetch the next floor's room while the band rests, so it is there at once. */
  const preloadNextRoom = useCallback(
    (nextIsBoss: boolean, hideoutToo = false) => {
      const cv = canvasRef.current;
      const room = mode === "depths" ? dungeonRoom(themeRef.current, floor + 1, nextIsBoss, roomTurn) : null;
      if (cv && room) ArenaStage.preload(room, cv.width, cv.height);
      if (cv && hideoutToo) ArenaStage.preload(HIDEOUT, cv.width, cv.height);
    },
    [mode, floor, roomTurn]
  );

  const regroup = useCallback(() => {
    const c = controllerRef.current;
    if (!c) return;
    // Cancel a walk-in mid-stroll: dropping the ref abandons its pending
    // releaseIntroHold (regroup() clears the hold itself below).
    introRef.current = null;
    if (c.regroup()) {
      // Surface manual placement at once (don't wait for the ~6/s sync): the
      // tray returns, the timer re-arms, the countdown + Regroup button clear.
      setUi((prev) => ({
        ...prev,
        playerNext: c.nextCard("player"),
        canDeploy: c.canDeploy("player"),
        hand: c.playerHand(),
        deploySecLeft: c.deploySecLeft(),
        startCountdownSec: null,
        canRegroup: false,
      }));
    }
  }, []);

  const playerFormation = useCallback((): FormationMark[] | null => {
    const marks = controllerRef.current?.getPlayerFormation() ?? [];
    return marks.length ? marks : null;
  }, []);

  const bandFell = useCallback(() => controllerRef.current?.bandFell() ?? false, []);

  const castCommanderSpell = useCallback(() => {
    const c = controllerRef.current;
    if (!c) return;
    if (c.castCommanderSpell()) {
      // Reflect the spent charge immediately (don't wait for the ~6/s sync).
      setUi((prev) => ({
        ...prev,
        commanderSpell: c.commanderSpellStatus(),
      }));
    }
  }, []);

  return {
    canvasRef,
    ui,
    deployAt,
    answerDeal,
    heardKing,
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
    talkOn,
    startFarewell,
    startBeaten,
    startSettled,
    raceNow,
    aside,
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
    bandFell,
    castCommanderSpell,
  };
}

export { type Team };
