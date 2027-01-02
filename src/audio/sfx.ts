// ============================================================================
// SFX
// Procedural unit sound effects — synthesized Web Audio, no asset files, same
// approach as music.ts. The palette was A/B auditioned with the user
// (2026-07-04): all "A" variants plus Heal B (rising shimmer) and Frost B (icy
// shatter); Deploy A without the chain tick. Everything runs through a small
// echo bus (the "dungeon reverb" that keeps the 8-bit voices from being harsh).
//
// Strategy: ~20 archetype sounds shared by unit family, with a per-defId
// pitch-rate table so units within a family still sound distinct (the Ogre
// slams deeper than the Orc, the Assassin is sharper than the Rogue).
//
// Events come from SfxObserver, which diffs consecutive BattleSnapshots on the
// render side — deaths, deploys, casts, melee swings, projectile launches,
// vfx impacts, heals, traps. Presentation-only: the simulation knows nothing
// about any of this.
// ============================================================================

import { clock } from "@/engine/Clock";
import { GIVES, kingDownFor, KNEELS } from "@/engine/DemonFx";
import { bannerShown } from "@/engine/KingWakes";
import { SKULL_AT } from "@/engine/RiftFx";
import { SLIPS } from "@/engine/KingDrops";
import { CATCHES, CLAWS, LANDS as HE_LANDS, LEFT_HAND, LETS_GO as HE_LETS_GO, RIGHT_HAND, STONE_BREAKS } from "@/engine/KingClings";
import { EYES_LIT, FIRE_LIT, GRIPS, KING_UP, KING_RISES } from "@/engine/EntranceRift";
import { TURN_TICKS } from "@/engine/kits/warrior";
import { unstoppable } from "@/engine/StatusEffectSystem";
import { climbTicks } from "@/engine/kits/calledBeats";
import { BRANDS, CALLS, DIVES, DIVE_TICKS, WHISPERS } from "@/engine/kits/demonKingBeats";
import { BOMB_LANDS, BOMB_LEAVES, HEAL_BEGINS, HOP_STANDS, HOP_THERE } from "@/engine/kits/rares/princeBeats";
import { DEAL_ASKS, FIST_HANGS, FIST_SHUTS, FIST_UP, GIANT_CALLS, SQUEEZE_EVERY as FIST_SQUEEZES, SCREAMS, SWEEP_GOES, SWEEP_LIES } from "@/engine/kits/demonGiantBeats";
import { CLOAK_BEATS, OUT_BEATS } from "@/engine/EntranceHand";
import { CLOUD_BEATS, DROP_BEATS, FLAME_BEATS, PORTAL_BEATS, WALL_BEATS } from "@/engine/EntrancePrince";
import { BRUTE_BEATS, CLIMB_BEATS, CRAWLS_BEATS, POOL_BEATS, SPARKS_BEATS } from "@/engine/EntranceGiant";
import type { BattleSnapshot, BossMove, BossMoveId, Brambles, EntranceKind, RareMoveId, Unit, VfxLook } from "@/types";
import { rareBeats, rareHeard, type MoveBeats } from "@/audio/rareBeats";
import { demonOf, SUMMONED_UNIT_IDS } from "@/data/units";
import { DEMON, DEMON_FALL_SEC } from "@/engine/kits/trickster";
import { MOST_PILES } from "@/engine/kits/rogue";
import { CHAIN_LANDS, CORE_IN, CRATE_LANDS, MELT_OUT, MELT_ROARS, MELT_TEARS, PARTS, SCRAP_LANDS, SCRAP_STIRS } from "@/engine/EntranceForge";
import { ARROW_HITS, BEAM_FULL, BLOOMS, SUN_LIT, TOUCH, WARDEN_UP, WRAITH_UP } from "@/engine/EntranceSpire";
import { BEATS_WINGS, DOORS, GLIDE_LANDS, HALO_CRACKS, HALO_LIT, PLUNGED, TOUCHES, WAILS } from "@/engine/EntranceCathedral";
import { BLADES_LIT, DROPPED, GUARD_DOWN, KICKED, KING_LAUGHS, KING_OUT, KING_STABS, LETS_GO, THUMP } from "@/engine/EntranceDen";
import { LANDS } from "@/engine/EntranceVault";
import { PASSES, RIPS, ROARS } from "@/engine/EntranceStreak";
import { CAGE_SHUTS, SOW_BURSTS, SQUEEZE_EVERY } from "@/engine/kits/elderTreantBeats";
import { CALL_HOME, CALL_LIFTS, PLATE_BURSTS, SLAM_FALLS } from "@/engine/kits/runeGolemBeats";
import { BLAST_AT, BREATH_BLOWS, BREATH_ENDS, HEAT_RISES, VENTS_OPEN } from "@/engine/kits/forgeGolemBeats";
import { ARROW_EVERY, ARROW_LANDS, ARROWS_LEAVE, eclipseNow, HALVES_PART, LIGHT_ARRIVES, LIGHT_LEAVES, SKY_SPLITS } from "@/engine/kits/eclipseWardenBeats";
import { ALOFT, BEAM_STOPS, CHOIR_CALLS, CRASHES, flownAt, LANE_COUNT, OVER_MIDDLE, PILLAR_STRIKES, PRAYER_HEARD, PRAYER_KNEELS, SINGS_AT, SONG_ENDS, WINGS_BEAT } from "@/engine/kits/fallenSeraphBeats";
import { BAG_LANDS, BAG_THROWN, FIRST_GULP, GRABS, GULP_EVERY, GULPS, HOLDS, KNIFE_FLIGHT, KNIVES_FLY, LINES_LIT, SHOVES, WHISTLES } from "@/engine/kits/banditKingBeats";
import { brambleStep } from "@/engine/Brambles";
import { DARK_GOES, FAST_GOES, FAST_HALTS, FAST_PASSES, FAST_SKIDS, JAWS_SPRINGS, LANE_LIT, LANES, passAt, SHAKE_EVERY } from "@/engine/kits/direAlphaBeats";
import { secToTicks, TICK_MS } from "@/utils/constants";
import {
  getAudioContext,
  getNoiseBuffer,
  installAudioUnlockListener,
  isAudioUnlocked,
} from "@/audio/context";
import { getSettings, subscribeSettings } from "@/state/settings";

// ---------------------------------------------------------------------------
// Bus + primitives
// ---------------------------------------------------------------------------

const SFX_VOL = 0.5; // ceiling; the settings sfxVol slider scales under it

let out: GainNode | null = null; // dry bus
let echoSend: GainNode | null = null;

// Follow the settings sfxVol slider live.
subscribeSettings((s) => {
  if (out) out.gain.value = SFX_VOL * s.sfxVol;
});

function ensureBus(): AudioContext | null {
  const ctx = getAudioContext();
  if (!ctx) return null;
  if (!out) {
    out = ctx.createGain();
    out.gain.value = SFX_VOL * getSettings().sfxVol;
    out.connect(ctx.destination);
    // Dungeon echo: delay -> lowpass -> feedback, mixed back into the dry bus.
    const delay = ctx.createDelay(0.5);
    delay.delayTime.value = 0.11;
    const lp = ctx.createBiquadFilter();
    lp.type = "lowpass";
    lp.frequency.value = 2200;
    const fb = ctx.createGain();
    fb.gain.value = 0.3;
    echoSend = ctx.createGain();
    echoSend.gain.value = 0.22;
    echoSend.connect(delay);
    delay.connect(lp);
    lp.connect(fb);
    fb.connect(delay);
    lp.connect(out);
  }
  return ctx;
}

/** While true, voices skip the echo send — UI/meta sounds are dry (a menu tap
 *  repeating through the dungeon delay reads as a bug). Set around the SOUNDS
 *  dispatch in playSfx; safe because every recipe builds its graph
 *  synchronously. */
let dryOnly = false;

/** While set, voices go through it instead: something heard from behind a gate. */
let muffler: AudioNode | null = null;
let gate: BiquadFilterNode | null = null;

function route(g: GainNode): void {
  if (muffler) {
    g.connect(muffler);
    return;
  }
  g.connect(out!);
  if (!dryOnly) g.connect(echoSend!);
}

/** Oscillator blip with a pitch ramp. All frequencies scale by `r` (the
 *  per-unit rate) so one design serves a whole family. */
function blip(
  r: number, at: number, f0: number, f1: number, dur: number,
  type: OscillatorType, vol: number, attack = 0.006
): void {
  const ctx = getAudioContext()!;
  const t = ctx.currentTime + at;
  const o = ctx.createOscillator();
  o.type = type;
  o.frequency.setValueAtTime(f0 * r, t);
  o.frequency.exponentialRampToValueAtTime(Math.max(20, f1 * r), t + dur);
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + attack);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g);
  route(g);
  o.start(t);
  o.stop(t + dur + 0.05);
}

/** Filtered noise burst with a filter sweep. */
function burst(
  r: number, at: number, dur: number, vol: number,
  fType: BiquadFilterType, f0: number, f1: number
): void {
  const ctx = getAudioContext()!;
  const t = ctx.currentTime + at;
  const src = ctx.createBufferSource();
  src.buffer = getNoiseBuffer()!;
  src.loop = true;
  const f = ctx.createBiquadFilter();
  f.type = fType;
  f.frequency.setValueAtTime(f0 * r, t);
  f.frequency.exponentialRampToValueAtTime(Math.max(40, f1 * r), t + dur);
  const g = ctx.createGain();
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  src.connect(f);
  f.connect(g);
  route(g);
  src.start(t);
  src.stop(t + dur + 0.03);
}

/** A few decaying sine partials — metallic rings, gongs, bells. */
function ring(r: number, at: number, freqs: number[], dur: number, vol: number): void {
  const ctx = getAudioContext()!;
  const t = ctx.currentTime + at;
  freqs.forEach((fr, i) => {
    const o = ctx.createOscillator();
    o.type = "sine";
    o.frequency.value = fr * r;
    const g = ctx.createGain();
    g.gain.setValueAtTime(vol / (i + 1), t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur * (1 - i * 0.15));
    o.connect(g);
    route(g);
    o.start(t);
    o.stop(t + dur + 0.05);
  });
}

// ---------------------------------------------------------------------------
// The palette (user's A/B picks)
// ---------------------------------------------------------------------------

export type SfxKey =
  | "sword" | "slam" | "dagger" | "bow" | "mysticShot" | "bolt" | "fireWhoosh"
  | "fireBoom" | "frostShatter" | "zap" | "arcaneWarp" | "curse" | "heal"
  | "summon" | "roar" | "shieldGong" | "slimeSquish" | "boneRattle" | "death"
  | "deploy" | "trapSet" | "trapSnap" | "chestCreak" | "chestOpen" | "polymorph"
  | "anvil" | "itemReveal" | "coinSpend" | "quench" | "bellows" | "forgeFail" | "forgeBreak"
  // UI/meta family (soundboard-auditioned 2026-07-11: Glasswork sine base with
  // the Woodwork triangle tap + equip pair)
  | "uiTap" | "uiOpen" | "uiClose" | "uiSelect" | "uiConfirm" | "uiDeny"
  | "uiEquip" | "uiUnequip" | "deckAdd" | "deckRemove" | "deckShuffle"
  | "compendiumReveal"
  // library compendium (book ceremony, mockup-auditioned 2026-07-11)
  | "bookOpen" | "pageFlip" | "bookClose" | "chainRattle"
  // the Nine Seals: a lock of the black book gives; a seal shows itself in the floor,
  // cracks, breaks in two, and its light goes into the hero; the stranger's stone
  | "lockSpring" | "sealRise" | "sealCrack" | "sealBreak" | "sealLight" | "stoneToss"
  // battle-flow
  | "countTick" | "countGo" | "waveHorn" | "bossAlarm" | "boonChime"
  | "boonPick" | "retireBank"
  // reward/economy
  | "coinTick" | "unlockFanfare" | "questSting" | "chestShine" | "coinShower"
  // Grubbins' gibberish barks (Warm timbre)
  | "grubbinsGreet" | "grubbinsHappy" | "grubbinsSad" | "grubbinsNeutral"
  // The smith's gibberish barks (same syllable engine, dropped to gravel)
  | "smithGreet" | "smithHappy" | "smithGruff"
  // combat hit layer (Crunchy knock)
  | "hitSoft" | "hitBig"
  // a boss's big moves (engine/BossMoves)
  | "leap" | "chomp" | "gulp" | "swell" | "splatter"
  | "chainWhirl" | "hookBite" | "threads" | "ripOff" | "fallApart"
  // the Dire Alpha on his way in
  | "rushBy" | "clawRip"
  | "falconCries" | "falconStrikes"
  // the Electric Mage's Thundercloud: it draws together, and every bolt out of it
  | "thunderRolls" | "skyBolt"
  // the Fire Mage burns down, and out of the ashes again
  | "burnsDown" | "flaresUp"
  // the Ice Mage: ice grows round it; a gust of its Blizzard
  | "iceGrows" | "snowGust"
  | "timeWarps"
  // the Assassin is gone again; the crossed cut
  | "slipsAway" | "crossedCut"
  // the Priest: a shield before it is needed; a chord of the Hymn
  | "prayerShield" | "hymnSings"
  // the Trickster's shadow stands up and roars, and falls in on itself
  | "shadowRoars" | "shadowSinks"
  // the Holy Knight: fire and poison washed off; light gathers, and goes into the floor
  | "washedOff" | "lightGathers" | "groundHallowed"
  // the Rogue: a cork, the flask on the floor and what comes out of it, a wound that can take no more poison
  | "vialOpens" | "gasSpreads" | "poisonDeep"
  // the Warrior's Bladestorm: the wind gets up, and every turn of the blade
  | "stormRises" | "stormTurns"
  // the Orc's Execute: the light grows out of his axe, and comes down
  | "axeRises" | "axeFalls"
  // the Ogre's: his club goes round, and the floor breaks under him
  | "clubSweeps" | "floorBreaks"
  // the Warlock's: an imp burnt for him
  | "impBurns"
  // …and in the fight: teeth bared, something shaken in them
  | "snarl" | "worry"
  // the player's taps: one more pull, loose, up and away (engine/Taps)
  | "tugs" | "pullsFree" | "springs"
  // the Elder Treant: old wood, roots, and what he grows
  | "woodGroan" | "rootsCreep" | "rootsShoot" | "cageTight" | "cageBreaks" | "sprouting" | "treeFalls" | "brambles"
  // the Rune Golem: his lines of runes, his plates, his ward
  | "grateGlows" | "fireRoars" | "grateShuts" | "ventsCrack" | "lavaSpouts" | "heatRises" | "heatHiss" | "meltBlows" | "steamOut"
  | "lightDrawn" | "lightLoosed" | "arrowFalls" | "sunRises" | "floorParts" | "halfLights" | "halfBurns" | "himParts" | "himInTwo" | "lightFlows" | "bothInOne"
  | "runesLight" | "runesBlast" | "plateCracks" | "plateBursts" | "pieceBreaks" | "wardTurns" | "piecesCalled" | "plateMended"
  // Seraphiel: his beam, his prayer, his choir, his last flight
  | "beamCalled" | "beamStops" | "goldenPillar" | "prayerBegins" | "prayerFills" | "prayerCracks" | "prayerHeard" | "prayerBreaks"
  | "choirCalled" | "gravesOpen" | "deadSong" | "voiceStops" | "nothingBites" | "takesWing" | "laneLights" | "fireLane" | "divesDown" | "angelFalls"
  // the Bandit King: his knives, his whistle, his bottle, his gold, whoever he holds
  | "knivesDrawn" | "knivesFly" | "knivesStick" | "kingWhistles" | "corkPops" | "bottleKnocked" | "bottleBreaks"
  | "bagThrown" | "goldLands" | "posterUp" | "posterTorn" | "kingSeizes" | "kingLaughs" | "bladeNearer" | "kingGrunts"
  // the Fallen King: his whisper, his mark, his Fiend, the floor that breaks under him
  | "whispered" | "kingSpeaks" | "chainsHaul" | "chainBreaks" | "kingDrums" | "brandLit" | "brandLands" | "brandBlows" | "fiendCries" | "floorGives" | "kingFalls" | "kingGrabs" | "kingStrains" | "edgeBreaks" | "kingClaws" | "kingLetsGo" | "kingLands"
  // the Chained Giant: a hand on the edge, the edge gone, up he comes; his arm over the floor, his fist, his offer
  | "handSlams" | "giantHauls" | "giantRoars" | "armDrags" | "fistShuts" | "squeezes" | "offers" | "takesDeal" | "giantLives" | "giantFades" | "skullRolls"
  // his demons: dry hands on a floor, a scream, a gob of fire
  | "crawls" | "ankleHeld" | "soulScreams" | "lavaSpits"
  // The Fallen Prince and his court.
  | "mercy" | "miracle" | "fuseLit" | "jesterLaughs" | "bloodFlung" | "princeFalls"
  // Dungeon Atlas map-room ambience (noise-based — no square leads, no drones)
  | "mapRustle" | "torchCrackle" | "mapWhisper";

/** Keys that skip the dungeon-echo bus. Battle sounds (hits, horns) stay wet;
 *  everything the player clicks in menus is dry. */
const DRY_KEYS: Set<SfxKey> = new Set([
  "uiTap", "uiOpen", "uiClose", "uiSelect", "uiConfirm", "uiDeny",
  "uiEquip", "uiUnequip", "deckAdd", "deckRemove", "deckShuffle",
  "compendiumReveal", "bookOpen", "pageFlip", "bookClose", "chainRattle",
  "lockSpring", "stoneToss", "countTick", "countGo", "boonChime", "boonPick",
  "retireBank", "coinTick", "unlockFanfare", "questSting", "chestShine",
  "coinShower", "grubbinsGreet", "grubbinsHappy", "grubbinsSad",
  "grubbinsNeutral", "smithGreet", "smithHappy", "smithGruff",
  "quench", "bellows", "forgeFail", "forgeBreak",
  "mapRustle", "torchCrackle", "mapWhisper",
]);

// --- NPC voices: Animal-Crossing-style gibberish ----------------------------
// One syllable = a triangle "glottal" blip + a bandpass formant puff; a bark
// is 2–4 syllables walked along a pitch contour (mood). Warm timbre picked on
// the 2026-07-11 soundboard. `durMul` scales the whole syllable rate — the
// sad bark's 1.4 was auditioned as-is, so it stays even though it also lifts
// the formant register. `base` is the speaker's register: Grubbins chirps at
// 140 Hz; the smith rumbles at 95.
const GRUB_BASE = 140;
const SMITH_BASE = 95;
function syllable(r: number, at: number, f: number): void {
  blip(r, at, f, f * 0.9, 0.08, "triangle", 0.13, 0.02);
  burst(r, at, 0.04, 0.025, "bandpass", f * 5, f * 4);
}
function mumble(
  r: number,
  contour: number[],
  step: number,
  durMul: number,
  base = GRUB_BASE
): void {
  contour.forEach((c, i) => syllable(r * durMul, i * step, base * c));
}

const SOUNDS: Record<SfxKey, (r: number) => void> = {
  // metallic clang (A)
  sword(r) { ring(r, 0, [2000, 3050, 4600], 0.16, 0.1); burst(r, 0, 0.04, 0.22, "highpass", 4000, 7000); },
  // deep quake (A)
  slam(r) { blip(r, 0, 90, 28, 0.3, "triangle", 0.55); burst(r, 0.01, 0.3, 0.3, "lowpass", 600, 110); },
  // five knives out of the belt, one after the other
  knivesDrawn(r) { [0, 0.055, 0.11, 0.165, 0.22].forEach((at, i) => { burst(r, at, 0.035, 0.15, "highpass", 4600 + i * 500, 7600); ring(r, at + 0.01, [3300 + i * 420], 0.13, 0.055); }); },
  // …and through the air all at once
  knivesFly(r) { burst(r, 0, 0.24, 0.3, "bandpass", 1200, 4600); [0, 0.02, 0.045].forEach((at, i) => blip(r, at, 2300 - i * 240, 3400 - i * 300, 0.14, "sine", 0.05, 0.01)); burst(r, 0, 0.05, 0.2, "highpass", 5000, 7600); },
  // into the wood: thunk, and the steel sings on
  knivesStick(r) { [0, 0.03, 0.05, 0.09, 0.12].forEach((at, i) => { blip(r, at, 250 - i * 14, 110, 0.07, "triangle", 0.26); burst(r, at, 0.03, 0.2, "bandpass", 1300 + i * 160, 700); }); ring(r, 0.03, [1870, 2440], 0.34, 0.05); },
  // two fingers in his mouth
// The Fallen King. A voice with no breath in it, close to somebody's ear …
  whispered(r) { [[0, 0.11, 3300], [0.15, 0.07, 4700], [0.25, 0.16, 2700], [0.48, 0.08, 5200], [0.6, 0.2, 3000], [0.86, 0.12, 4200]].forEach(([at, d, f]) => { burst(r, at, d, 0.17, "bandpass", f, f * 0.72); burst(r, at + 0.02, d, 0.05, "highpass", 6000, 5200); }); blip(r, 0, 311, 294, 1.1, "sine", 0.06, 0.4); blip(r, 0.1, 330, 317, 1, "sine", 0.045, 0.4); },
  // … and when he talks out loud: an old deep voice, half of it breath …
  kingSpeaks(r) { [[0, 1], [0.17, 0.92], [0.31, 1.06], [0.5, 0.84]].forEach(([at, f]) => { blip(r, at, 96 * f, 84 * f, 0.15, "sine", 0.3, 0.03); blip(r, at, 192 * f, 166 * f, 0.13, "triangle", 0.1, 0.03); burst(r, at, 0.1, 0.1, "bandpass", 620 * f, 430 * f); }); burst(r, 0.02, 0.6, 0.05, "bandpass", 2600, 1700); },
  // … the drums under it as he takes his sword, faster and louder up to the moment he stands …
  kingDrums(r) { for (let i = 0, at = 0; at < 1.26; i++) { const k = at / 1.26; blip(r, at, 128, 54, 0.16, "triangle", 0.1 + 0.34 * k); burst(r, at, 0.06, 0.05 + 0.13 * k, "lowpass", 900, 260); at += 0.15 - 0.085 * k; } burst(r, 0, 1.28, 0.14, "bandpass", 300, 2600); },
  // … his sign catches fire in his palm, and lands on somebody …
  brandLit(r) { burst(r, 0, 0.6, 0.11, "highpass", 2400, 5200); [220, 262, 311].forEach((f, i) => blip(r, 0.06 + i * 0.13, f, f * 1.02, 0.5, "sine", 0.1, 0.08)); },
  brandLands(r) { blip(r, 0, 240, 96, 0.2, "triangle", 0.42); burst(r, 0, 0.28, 0.24, "bandpass", 2000, 520); burst(r, 0.06, 0.7, 0.09, "highpass", 4800, 2200); ring(r, 0.02, [466, 494], 0.7, 0.07); },
  // … and goes off.
  brandBlows(r) { blip(r, 0, 180, 52, 0.34, "triangle", 0.5); burst(r, 0, 0.1, 0.32, "highpass", 1700, 800); burst(r, 0.01, 0.85, 0.36, "lowpass", 1900, 240); burst(r, 0.12, 0.7, 0.1, "bandpass", 700, 2100); },
  fiendCries(r) { burst(r, 0, 0.42, 0.16, "bandpass", 1100, 2700); blip(r, 0, 520, 1180, 0.16, "triangle", 0.17, 0.02); blip(r, 0.15, 1180, 430, 0.36, "triangle", 0.15, 0.01); burst(r, 0.18, 0.34, 0.1, "bandpass", 2300, 800); },
  // The floor of the throne room goes from under him: stone after stone, and the fire below.
  floorGives(r) { blip(r, 0, 170, 48, 0.5, "triangle", 0.55); burst(r, 0, 1.5, 0.42, "lowpass", 1100, 170); for (let i = 0; i < 14; i++) { const at = 0.05 + i * 0.085 + (i % 3) * 0.02; burst(r, at, 0.07, 0.24 - i * 0.01, "bandpass", 900 - (i % 4) * 160, 380); blip(r, at, 190 - (i % 5) * 18, 90, 0.08, "triangle", 0.2); } burst(r, 0.5, 1.6, 0.12, "bandpass", 420, 1500); },
  // An iron hand on the edge of it; he hauls; the stone breaks out; his fingers on the floor; nothing; far below.
  // He goes over: a shout that drops away with him.
  kingFalls(r) { blip(r, 0, 262, 330, 0.14, "triangle", 0.24, 0.02); blip(r, 0.13, 330, 110, 0.62, "triangle", 0.26, 0.02); burst(r, 0, 0.75, 0.2, "bandpass", 1150, 330); ring(r, 0.12, [1244, 1661], 0.5, 0.05); },
  kingGrabs(r) { blip(r, 0, 210, 84, 0.16, "triangle", 0.42); burst(r, 0, 0.06, 0.3, "bandpass", 1900, 900); ring(r, 0.005, [742, 1130], 0.22, 0.05); burst(r, 0.05, 0.3, 0.1, "bandpass", 1300, 500); },
  kingStrains(r) { [[0, 0.55, 131], [0.62, 0.5, 139]].forEach(([at, d, f]) => { blip(r, at, f, f * 1.16, d, "triangle", 0.2, 0.09); burst(r, at, d, 0.13, "bandpass", 520, 880); }); },
  edgeBreaks(r) { burst(r, 0, 0.05, 0.34, "highpass", 1500, 800); blip(r, 0, 260, 92, 0.18, "triangle", 0.4); for (let i = 0; i < 6; i++) burst(r, 0.07 + i * 0.075, 0.05, 0.2 - i * 0.025, "bandpass", 1000 - (i % 3) * 210, 420); },
  kingClaws(r) { [0, 0.19].forEach((at) => { burst(r, at, 0.17, 0.15, "bandpass", 3300, 2300); ring(r, at, [1480, 1590], 0.16, 0.03); }); },
  /** Far down in the hole a chain goes tight, link by link, and the stone groans with it. */
  chainsHaul(r) {
    for (let i = 0; i < 11; i++) { const at = 0.5 + i * 0.15 - i * i * 0.004; burst(r, at, 0.07, 0.1 + i * 0.008, "bandpass", 900 + (i % 3) * 260, 620); ring(r, at, [612 + (i % 3) * 71, 1037 + (i % 2) * 96], 0.3, 0.05); }
    blip(r, 2.1, 82, 61, 1.5, "sine", 0.34, 0.1); burst(r, 2.1, 1.4, 0.16, "bandpass", 210, 130); ring(r, 2.1, [466, 622, 831], 1.2, 0.05);
  },
  // A link as thick as an arm gives way: the crack, the iron ringing after it, and what is left of the chain running out over stone.
  chainBreaks(r) {
    burst(r, 0, 0.05, 0.42, "bandpass", 2600, 900); blip(r, 0, 210, 74, 0.3, "triangle", 0.5); ring(r, 0.01, [523, 871, 1390, 2110], 1.1, 0.12);
    for (let i = 0; i < 9; i++) { const at = 0.16 + i * 0.075 + i * i * 0.006; burst(r, at, 0.05, 0.15 - i * 0.012, "bandpass", 1500 - i * 90, 700); ring(r, at, [760 - i * 31, 1240 - i * 40], 0.12, 0.05); }
  },
  kingLetsGo(r) { blip(r, 0, 233, 98, 0.95, "triangle", 0.22, 0.04); burst(r, 0, 1, 0.16, "bandpass", 1100, 260); },
  kingLands(r) { blip(r, 0, 150, 46, 0.5, "sine", 0.42); burst(r, 0, 1.1, 0.24, "lowpass", 640, 150); burst(r, 0.1, 1.2, 0.1, "bandpass", 500, 1700); },
  // A hand as big as a cart comes down on stone.
  handSlams(r) { blip(r, 0, 190, 52, 0.34, "triangle", 0.55); burst(r, 0, 0.08, 0.34, "bandpass", 1500, 600); burst(r, 0.02, 0.7, 0.26, "lowpass", 900, 190); ring(r, 0.03, [612, 934], 0.34, 0.05); for (let i = 0; i < 5; i++) burst(r, 0.14 + i * 0.08, 0.05, 0.14 - i * 0.02, "bandpass", 900 - (i % 3) * 180, 400); },
  // He hauls himself up: iron links over an edge, and breath.
  giantHauls(r) { for (let i = 0; i < 7; i++) { ring(r, i * 0.09, [980 + (i % 3) * 170, 1510 + (i % 2) * 230], 0.09, 0.05); burst(r, i * 0.09, 0.04, 0.12, "bandpass", 1500 - (i % 3) * 200, 800); } blip(r, 0, 118, 146, 0.7, "triangle", 0.24, 0.12); burst(r, 0.05, 0.7, 0.16, "bandpass", 420, 760); },
  giantRoars(r) { blip(r, 0, 146, 196, 0.22, "triangle", 0.3, 0.04); blip(r, 0.2, 196, 88, 1.25, "triangle", 0.34, 0.03); blip(r, 0.22, 293, 131, 1.1, "triangle", 0.16, 0.03); burst(r, 0, 1.5, 0.36, "bandpass", 720, 260); burst(r, 0.12, 1.2, 0.15, "bandpass", 1700, 620); burst(r, 0.3, 1.2, 0.09, "highpass", 3200, 1900); },
  // Flesh and iron over stone, from one side to the other.
  armDrags(r) { burst(r, 0, 1.05, 0.34, "bandpass", 420, 1050); burst(r, 0.05, 0.95, 0.2, "lowpass", 700, 260); for (let i = 0; i < 11; i++) burst(r, 0.05 + i * 0.088, 0.045, 0.2, "bandpass", 1300 - (i % 4) * 210, 600); ring(r, 0.1, [820, 1240], 0.6, 0.035); },
  fistShuts(r) { blip(r, 0, 230, 70, 0.2, "triangle", 0.5); burst(r, 0, 0.14, 0.32, "lowpass", 1500, 320); burst(r, 0.03, 0.1, 0.18, "bandpass", 2300, 1100); },
  squeezes(r) { [0, 0.05, 0.11].forEach((at, i) => burst(r, at, 0.035, 0.2, "bandpass", 1900 - i * 300, 1000)); blip(r, 0, 175, 118, 0.2, "triangle", 0.22, 0.02); burst(r, 0.02, 0.2, 0.12, "bandpass", 640, 380); },
  // He does not raise his voice.
  offers(r) { [[0, 0.5, 116], [0.42, 0.36, 98], [0.74, 0.7, 123]].forEach(([at, d, f]) => { blip(r, at, f, f * 0.84, d, "sine", 0.34, 0.08); blip(r, at, f * 2, f * 1.7, d, "triangle", 0.07, 0.08); burst(r, at, d, 0.13, "bandpass", 680, 340); }); burst(r, 0, 1.4, 0.05, "highpass", 3800, 2600); },
  takesDeal(r) { blip(r, 0, 392, 98, 0.8, "triangle", 0.24, 0.02); burst(r, 0, 0.6, 0.2, "bandpass", 2600, 420); ring(r, 0.05, [466, 659], 0.9, 0.06); burst(r, 0.5, 0.5, 0.12, "lowpass", 700, 200); },
  giantLives(r) { blip(r, 0, 98, 196, 0.9, "triangle", 0.26, 0.1); burst(r, 0, 1, 0.22, "bandpass", 420, 2100); [0.3, 0.5, 0.7].forEach((at) => burst(r, at, 0.05, 0.1, "bandpass", 1900, 1200)); },
  // Ash runs down; iron drops into the depth.
  giantFades(r) { burst(r, 0, 2.4, 0.2, "bandpass", 3200, 700); burst(r, 0.4, 2, 0.16, "lowpass", 900, 200); [0.9, 1.25, 1.7].forEach((at, i) => { ring(r, at, [700 - i * 90, 1090 - i * 120], 0.4, 0.06); blip(r, at, 170 - i * 20, 70, 0.2, "triangle", 0.24); }); },
  skullRolls(r) { [0, 0.24, 0.47, 0.72, 1.02, 1.4].forEach((at, i) => { blip(r, at, 210 - i * 14, 96, 0.1, "triangle", 0.4 - i * 0.05); burst(r, at, 0.05, 0.2 - i * 0.025, "bandpass", 1250 - i * 90, 620); }); },
  crawls(r) { [0, 0.13, 0.24].forEach((at, i) => { burst(r, at, 0.09, 0.16, "bandpass", 2300 - i * 260, 1200); blip(r, at, 240 - i * 20, 150, 0.05, "triangle", 0.12); }); },
  ankleHeld(r) { burst(r, 0, 0.05, 0.26, "bandpass", 1700, 900); blip(r, 0, 250, 120, 0.12, "triangle", 0.3); burst(r, 0.08, 0.3, 0.1, "bandpass", 900, 1700); },
  // A fuse, spitting. A laugh too high for whoever is laughing. A handful of something wet. His sword and
  // his crown on the stones, and the fire going out.
  fuseLit(r) { burst(r, 0, 0.5, 0.07, "highpass", 3800, 5200); [0.08, 0.2, 0.31, 0.43].forEach((at) => burst(r, at, 0.03, 0.1, "bandpass", 5200, 3600)); },
  jesterLaughs(r) { [1.32, 1.18, 1.32, 1.12, 1.24].forEach((f, i) => { blip(r, i * 0.09, 430 * f, 360 * f, 0.07, "triangle", 0.15, 0.01); burst(r, i * 0.09, 0.05, 0.08, "bandpass", 1500 * f, 1100 * f); }); [0.05, 0.26, 0.4].forEach((at, i) => ring(r, at, [2350 + i * 260], 0.12, 0.045)); },
  bloodFlung(r) { burst(r, 0, 0.16, 0.16, "bandpass", 700, 1500); burst(r, 0.05, 0.1, 0.1, "lowpass", 900, 300); },
  princeFalls(r) { burst(r, 0, 1.5, 0.18, "bandpass", 2800, 500); blip(r, 0.05, 210, 88, 0.34, "triangle", 0.24); [0.5, 0.68, 0.79, 0.87].forEach((at, i) => ring(r, at, [1480 - i * 70, 2210 - i * 90], 0.3 - i * 0.05, 0.08 - i * 0.012)); burst(r, 0.5, 0.12, 0.2, "bandpass", 900, 400); },
  soulScreams(r) { blip(r, 0, 640, 1320, 0.3, "triangle", 0.13, 0.05); blip(r, 0.28, 1320, 720, 0.62, "triangle", 0.12, 0.02); blip(r, 0.05, 965, 1500, 0.7, "sine", 0.05, 0.08); burst(r, 0, 0.95, 0.14, "bandpass", 1600, 3300); },
  lavaSpits(r) { blip(r, 0, 150, 330, 0.12, "sine", 0.26, 0.02); burst(r, 0.02, 0.18, 0.22, "bandpass", 520, 1500); burst(r, 0.1, 0.25, 0.08, "highpass", 2600, 3800); },
  kingWhistles(r) { blip(r, 0, 1500, 2350, 0.11, "sine", 0.24, 0.02); blip(r, 0.1, 2350, 2250, 0.2, "sine", 0.28, 0.01); blip(r, 0.34, 1700, 2700, 0.12, "sine", 0.25, 0.02); blip(r, 0.45, 2700, 1900, 0.3, "sine", 0.25, 0.01); burst(r, 0, 0.7, 0.035, "highpass", 3200, 4200); },
  // the cork
  corkPops(r) { blip(r, 0, 260, 760, 0.06, "sine", 0.3, 0.005); burst(r, 0, 0.03, 0.16, "bandpass", 1300, 2300); ring(r, 0.13, [1960, 3120], 0.16, 0.035); },
  // struck with it at his lips
  bottleKnocked(r) { ring(r, 0, [1760, 2630], 0.18, 0.13); burst(r, 0.02, 0.16, 0.3, "bandpass", 1100, 500); },
  // on the floor, in pieces
  bottleBreaks(r) { burst(r, 0, 0.09, 0.32, "highpass", 3000, 5600); [2950, 2300, 3600, 1900, 2700].forEach((f, i) => ring(r, 0.02 + i * 0.045, [f, f * 1.41], 0.13, 0.06 - i * 0.007)); burst(r, 0.04, 0.3, 0.2, "lowpass", 1500, 300); blip(r, 0, 190, 80, 0.1, "triangle", 0.2); },
  bagThrown(r) { burst(r, 0, 0.26, 0.55, "bandpass", 500, 1500); [0.05, 0.13, 0.2].forEach((at, i) => ring(r, at, [2600 + i * 380], 0.08, 0.1)); },
  // a sack full of it
  goldLands(r) { blip(r, 0, 165, 58, 0.16, "triangle", 0.42); burst(r, 0, 0.1, 0.24, "lowpass", 900, 260); for (let i = 0; i < 12; i++) ring(r, 0.03 + i * 0.042 + (i % 3) * 0.011, [2300 + ((i * 733) % 2300)], 0.1, 0.06 - i * 0.003); },
  // paper, shaken open
  posterUp(r) { burst(r, 0, 0.05, 0.5, "bandpass", 2300, 3600); burst(r, 0.07, 0.13, 0.36, "bandpass", 3300, 1500); blip(r, 0.02, 240, 130, 0.06, "triangle", 0.28); },
  posterTorn(r) { for (let i = 0; i < 7; i++) burst(r, i * 0.034, 0.035, 0.4 + 0.05 * (i % 3), "bandpass", 1700 + i * 330, 2600 + i * 330); },
  // he is there, and has it
  kingSeizes(r) { blip(r, 0, 150, 64, 0.16, "triangle", 0.42); burst(r, 0, 0.12, 0.24, "lowpass", 1100, 300); burst(r, 0.12, 0.24, 0.14, "highpass", 4200, 7200); ring(r, 0.2, [2480, 3700], 0.42, 0.06); },
  kingLaughs(r) { [1.25, 1.1, 1.18, 1, 1.06, 0.88].forEach((f, i) => { blip(r, i * 0.135, 128 * f, 104 * f, 0.1, "triangle", 0.3, 0.02); burst(r, i * 0.135, 0.07, 0.2, "bandpass", 640 * f, 480 * f); }); },
  // (Quicker and higher the nearer it is.)
  bladeNearer(r) { ring(r, 0, [2100, 3180], 0.26, 0.055); blip(r, 0, 118, 82, 0.1, "triangle", 0.26); },
  kingGrunts(r) { blip(r, 0, 175, 78, 0.24, "triangle", 0.38, 0.02); burst(r, 0, 0.18, 0.17, "bandpass", 620, 300); blip(r, 0.02, 262, 120, 0.18, "sine", 0.12, 0.02); },
  // whisper shink (A)
  dagger(r) { burst(r, 0, 0.04, 0.26, "highpass", 5500, 8500); ring(r, 0.01, [6200], 0.05, 0.03); },
  // longbow twang + arrow whistle (A)
  bow(r) { blip(r, 0, 140, 60, 0.07, "square", 0.2); blip(r, 0.03, 1200, 2400, 0.16, "sine", 0.045); burst(r, 0.02, 0.1, 0.1, "bandpass", 1500, 3000); },
  // bow pluck with a shimmer tail (round-1 keeper)
  mysticShot(r) { blip(r, 0, 220, 90, 0.05, "square", 0.16); [1800, 2400, 3200].forEach((f, i) => blip(r, 0.04 + i * 0.035, f, f * 0.9, 0.09, "sine", 0.05)); },
  // generic magic bolt launch (caster basic attacks)
  bolt(r) { blip(r, 0, 700, 380, 0.08, "sine", 0.12); burst(r, 0, 0.05, 0.06, "bandpass", 1800, 2600); },
  // fireball launch whoosh (impact is fireBoom, on the burn_burst vfx)
  fireWhoosh(r) { burst(r, 0, 0.2, 0.16, "bandpass", 300, 1500); },
  // grand boom + crackle (A)
  fireBoom(r) { burst(r, 0, 0.42, 0.45, "lowpass", 800, 140); blip(r, 0, 100, 30, 0.38, "triangle", 0.45); [0.08, 0.18, 0.29].forEach((at) => burst(r, at, 0.05, 0.06, "highpass", 3000, 2200)); },
  // icy shatter (B)
  frostShatter(r) { burst(r, 0, 0.14, 0.18, "highpass", 4500, 7000); [3000, 2300, 1700, 1250].forEach((f, i) => burst(r, 0.03 + i * 0.04, 0.03, 0.14, "bandpass", f, f * 0.85)); },
  // buzzy crackle (A)
  zap(r) { for (let i = 0; i < 6; i++) blip(r, i * 0.028, 2200 - i * 300, 600 - i * 60, 0.03, "sawtooth", 0.13); burst(r, 0, 0.16, 0.09, "highpass", 5000, 8000); },
  // warp up-down (A) — also the generic cast wind-up
  arcaneWarp(r) { blip(r, 0, 300, 900, 0.12, "sine", 0.12); blip(r, 0.11, 900, 250, 0.16, "sine", 0.12); blip(r, 0.05, 1800, 2600, 0.12, "sine", 0.035); },
  // low moan + breath (A)
  curse(r) { blip(r, 0, 140, 60, 0.55, "sawtooth", 0.1, 0.06); blip(r, 0.01, 144, 62, 0.55, "sawtooth", 0.07, 0.06); burst(r, 0, 0.5, 0.08, "lowpass", 700, 160); },
  // rising shimmer (B)
  heal(r) { [1047, 1319, 1568, 1976, 2093].forEach((f, i) => blip(r, i * 0.04, f, f, 0.18, "sine", 0.04, 0.01)); },
  // the Cleric's Mercy: two bells, one after the other
  mercy(r) { ring(r, 0, [784, 1568, 2349], 0.7, 0.07); ring(r, 0.1, [1175, 2349, 3520], 0.9, 0.06); },
  // ... and his Miracle: a chord that swells, and bells over it
  miracle(r) {
    [262, 392, 523, 659].forEach((f, i) => blip(r, i * 0.05, f, f, 1.5, "sine", 0.075, 0.3));
    [0.18, 0.34, 0.5, 0.7].forEach((at, i) => ring(r, at, [[1047, 2093], [1319, 2637], [1568, 3136], [2093, 4186]][i], 1.0, 0.05));
  },
  // summon poof (round-1 keeper)
  summon(r) { burst(r, 0, 0.28, 0.12, "bandpass", 300, 2600); blip(r, 0.26, 500, 950, 0.07, "sine", 0.14); blip(r, 0.3, 700, 1200, 0.06, "sine", 0.09); },
  // big beast bellow (A)
  roar(r) { blip(r, 0, 160, 90, 0.1, "sawtooth", 0.18); blip(r, 0.06, 95, 58, 0.55, "sawtooth", 0.2, 0.05); blip(r, 0.06, 99, 61, 0.55, "sawtooth", 0.14, 0.05); burst(r, 0.08, 0.45, 0.14, "lowpass", 500, 150); },
  // shield gong (round-1 keeper)
  shieldGong(r) { ring(r, 0, [220, 505, 830, 1190], 0.7, 0.12); burst(r, 0, 0.05, 0.08, "highpass", 2500, 4000); },
  // slime squish (round-1 keeper)
  slimeSquish(r) { blip(r, 0, 220, 60, 0.16, "sine", 0.26); blip(r, 0.07, 160, 50, 0.14, "sine", 0.18); burst(r, 0, 0.18, 0.2, "lowpass", 420, 130); },
  // bone rattle (round-1 keeper)
  boneRattle(r) { [0, 0.05, 0.11, 0.16].forEach((at, i) => burst(r, at, 0.03, 0.24, "bandpass", 1500 + i * 180, 1200)); },
  // fading sweep (A)
  death(r) { blip(r, 0, 500, 70, 0.32, "triangle", 0.15); burst(r, 0, 0.28, 0.14, "lowpass", 1000, 140); },
  // stone thud, no chain tick (A, per user)
  deploy(r) { blip(r, 0, 120, 45, 0.13, "triangle", 0.3); burst(r, 0.01, 0.09, 0.09, "lowpass", 500, 180); },
  // trap armed: quiet mechanical tick
  trapSet(r) { blip(r, 0, 1600, 1100, 0.03, "square", 0.08); ring(r, 0.02, [2200], 0.05, 0.03); },
  // trap sprung (round-1 keeper)
  trapSnap(r) { blip(r, 0, 2400, 900, 0.03, "square", 0.18); ring(r, 0.02, [1900], 0.09, 0.09); burst(r, 0.035, 0.06, 0.14, "highpass", 3000, 5000); },
  // a great weight leaving the floor: one breath of air
  leap(r) { burst(r, 0, 0.34, 0.16, "bandpass", 260, 1300); blip(r, 0, 130, 230, 0.2, "triangle", 0.16, 0.03); },
  // wet jaws closing
  chomp(r) { burst(r, 0, 0.07, 0.24, "bandpass", 850, 420); blip(r, 0, 240, 110, 0.09, "triangle", 0.2); burst(r, 0.06, 0.1, 0.1, "lowpass", 500, 200); },
  // and down it goes
  gulp(r) { blip(r, 0, 150, 340, 0.12, "sine", 0.2, 0.02); blip(r, 0.13, 330, 85, 0.24, "sine", 0.22, 0.02); burst(r, 0.12, 0.16, 0.08, "lowpass", 480, 160); },
  // three seconds of skin stretching, faster and higher to the end
  swell(r) { for (let i = 0, at = 0; i < 13; i++, at += 0.34 - i * 0.018) { blip(r, at, 125 + i * 17, 150 + i * 25, 0.26, "sine", 0.09 + i * 0.006, 0.05); burst(r, at + 0.05, 0.12, 0.05 + i * 0.004, "bandpass", 420 + i * 60, 700 + i * 90); } },
  // …and it gives: a wet boom, and the bits coming down
  splatter(r) { burst(r, 0, 0.55, 0.5, "lowpass", 1100, 120); blip(r, 0, 130, 34, 0.42, "triangle", 0.45); [0.24, 0.35, 0.44, 0.56, 0.7, 0.83].forEach((at, i) => { blip(r, at, 300 - i * 22, 80, 0.09, "sine", 0.14 - i * 0.015); burst(r, at, 0.08, 0.12 - i * 0.014, "lowpass", 700, 200); }); },
  // the Abomination: a hook whirled on its chain, faster and faster
  chainWhirl(r) { [0, 0.4, 0.78].forEach((at, i) => { burst(r, at, 0.32, 0.1 + i * 0.04, "bandpass", 340 + i * 90, 900 + i * 260); [0.04, 0.13, 0.22].forEach((d, j) => blip(r, at + d, 2300 + j * 350, 2050 + j * 320, 0.04, "triangle", 0.024)); }); },
  // …it lands, and holds
  hookBite(r) { ring(r, 0, [1240, 1890], 0.16, 0.08); burst(r, 0, 0.09, 0.26, "lowpass", 900, 220); blip(r, 0.01, 190, 80, 0.12, "triangle", 0.26); [0.12, 0.2, 0.29, 0.38, 0.47].forEach((at, i) => blip(r, at, 2100 + (i % 2) * 520, 1900 + (i % 2) * 480, 0.045, "triangle", 0.03)); },
  // sinew drawn tight, creaking
  threads(r) { [0, 0.19, 0.36, 0.5, 0.66].forEach((at, i) => { blip(r, at, 410 + i * 65, 560 + i * 85, 0.15, "triangle", 0.045, 0.03); burst(r, at, 0.13, 0.05, "bandpass", 1500 + i * 180, 2300 + i * 200); }); },
  // a joint gives
  ripOff(r) { burst(r, 0, 0.2, 0.24, "bandpass", 1500, 520); [0, 0.035, 0.07, 0.1].forEach((at, i) => burst(r, at, 0.025, 0.16, "highpass", 2600 - i * 260, 1500)); blip(r, 0.1, 260, 90, 0.14, "triangle", 0.24); },
  // every seam at once, and the pieces come down one after another
  fallApart(r) { [0, 0.05, 0.11, 0.16, 0.22].forEach((at, i) => burst(r, at, 0.05, 0.15, "highpass", 2500 - i * 220, 1300)); burst(r, 0.06, 0.34, 0.24, "bandpass", 900, 260); blip(r, 0.52, 120, 46, 0.24, "triangle", 0.42); burst(r, 0.52, 0.16, 0.24, "lowpass", 700, 160); [0.86, 0.95, 1.02, 1.12].forEach((at, i) => { blip(r, at, 210 - i * 22, 80, 0.1, "triangle", 0.18); burst(r, at, 0.06, 0.1, "lowpass", 900, 260); }); },
  // something big goes past too fast to see: air, and nothing else
  rushBy(r) { burst(r, 0, 0.13, 0.2, "bandpass", 420, 2300); burst(r, 0.09, 0.2, 0.15, "bandpass", 2100, 380); },
  // four claws through a stone floor, one a hair after the other
  clawRip(r) { [0, 0.016, 0.034, 0.055].forEach((at, i) => burst(r, at, 0.15 - i * 0.015, 0.1, "bandpass", 3300 - i * 430, 1250 - i * 130)); burst(r, 0.02, 0.18, 0.18, "lowpass", 620, 180); },
  // an imp goes up in flames, and what it had runs over to him
  impBurns(r) { burst(r, 0, 0.3, 0.26, "bandpass", 420, 1700); blip(r, 0, 900, 300, 0.22, "triangle", 0.09); burst(r, 0.26, 0.4, 0.12, "bandpass", 1800, 600); blip(r, 0.34, 330, 520, 0.36, "sine", 0.09, 0.08); },
  // the Warrior's storm: air that is drawn in faster and faster, and the blade rings as it goes
  stormRises(r) { burst(r, 0, 0.55, 0.2, "bandpass", 260, 1500); burst(r, 0.3, 0.35, 0.16, "bandpass", 900, 2600); ring(r, 0.05, [1450, 2210, 3320], 0.4, 0.06); },
  // …one turn of it
  stormTurns(r) { burst(r, 0, 0.2, 0.13, "bandpass", 700, 2300); burst(r, 0.03, 0.05, 0.06, "highpass", 4200, 6800); },
  // the Orc's axe of light: it takes fire and swells…
  axeRises(r) { burst(r, 0, 0.55, 0.2, "bandpass", 300, 1900); ring(r, 0.12, [523, 784, 1175], 0.45, 0.07); },
  // …and comes down: air torn open, a stroke of iron, and the floor under it gives
  axeFalls(r) { burst(r, 0, 0.09, 0.26, "bandpass", 2600, 700); blip(r, 0.05, 96, 30, 0.42, "sine", 0.6); burst(r, 0.05, 0.32, 0.34, "lowpass", 900, 120); ring(r, 0.05, [392, 587, 932], 0.35, 0.09); burst(r, 0.2, 0.4, 0.07, "highpass", 3200, 5200); },
  // the Ogre's club goes round: a lot of air, slowly
  clubSweeps(r) { burst(r, 0, 0.3, 0.26, "bandpass", 240, 900); burst(r, 0.12, 0.18, 0.12, "bandpass", 900, 380); blip(r, 0.1, 120, 62, 0.2, "sine", 0.3); },
  // …and he comes down on the floor, and it breaks: a stroke, slabs that fall back, grit
  floorBreaks(r) { blip(r, 0, 88, 26, 0.6, "sine", 0.75); burst(r, 0, 0.5, 0.4, "lowpass", 760, 90); burst(r, 0.02, 0.09, 0.22, "bandpass", 1900, 500); for (const [at, f] of [[0.2, 300], [0.29, 240], [0.36, 350], [0.47, 260]] as const) burst(r, at, 0.09, 0.15, "bandpass", f * 2, f); burst(r, 0.3, 0.55, 0.05, "highpass", 2600, 4200); },
  // the Archer's falcon has seen somebody: one hoarse cry high up, falling, and the air it falls through
  falconCries(r) { burst(r, 0, 0.42, 0.075, "bandpass", 3500, 2050); blip(r, 0, 2350, 1500, 0.4, "triangle", 0.05, 0.03); burst(r, 0.28, 0.3, 0.13, "bandpass", 500, 2300); },
  // …and there it is: talons, and one hard beat of its wings
  falconStrikes(r) { [0, 0.02, 0.042].forEach((at, i) => burst(r, at, 0.1, 0.13, "bandpass", 3000 - i * 500, 1200)); burst(r, 0, 0.09, 0.24, "lowpass", 800, 200); burst(r, 0.12, 0.2, 0.15, "bandpass", 420, 950); burst(r, 0.34, 0.18, 0.08, "bandpass", 460, 900); },
  // a cloud draws together overhead: thunder a long way off, that rolls over and dies away
  thunderRolls(r) { for (const [at, dur, vol, f] of [[0, 0.5, 0.2, 420], [0.16, 0.7, 0.3, 300], [0.5, 0.6, 0.22, 240], [0.86, 0.8, 0.14, 180]] as const) burst(r, at, dur, vol, "lowpass", f, f * 0.4); burst(r, 0, 0.9, 0.05, "bandpass", 500, 900); },
  // …a bolt out of it: the crack, dry and close, and the thunder on its heels
  skyBolt(r) { burst(r, 0, 0.05, 0.24, "highpass", 6200, 2600); [0.02, 0.045, 0.08].forEach((at, i) => burst(r, at, 0.05, 0.16 - i * 0.03, "bandpass", 3600 - i * 900, 1100)); burst(r, 0.05, 0.42, 0.26, "lowpass", 620, 130); },
  // it falls in on itself: the flames go down, and embers tick in the ash
  burnsDown(r) { burst(r, 0, 0.55, 0.28, "bandpass", 1500, 220); blip(r, 0, 150, 48, 0.45, "sine", 0.35); [0.3, 0.38, 0.49, 0.56].forEach((at) => burst(r, at, 0.03, 0.09, "highpass", 3400, 2400)); },
  // …and up again: the air goes in, and all of it catches at once
  flaresUp(r) { burst(r, 0, 0.3, 0.2, "bandpass", 260, 2200); burst(r, 0.2, 0.7, 0.42, "lowpass", 1500, 220); blip(r, 0.2, 110, 34, 0.5, "sine", 0.5); ring(r, 0.24, [587, 880, 1175], 0.8, 0.05); [0.42, 0.55, 0.7].forEach((at) => burst(r, at, 0.05, 0.06, "highpass", 3000, 2200)); },
  // ice creaks up round it, plate by plate, and rings when it closes
  iceGrows(r) { [1250, 1600, 2050, 2600, 3300].forEach((f, i) => burst(r, i * 0.05, 0.04, 0.13, "bandpass", f, f * 1.12)); burst(r, 0.05, 0.3, 0.06, "highpass", 5200, 7600); ring(r, 0.26, [1760, 2637, 3951], 0.55, 0.045); },
  // wind with snow in it: it comes up, bends over and lets go
  snowGust(r) { burst(r, 0, 0.7, 0.15, "bandpass", 380, 1150); burst(r, 0.5, 0.9, 0.15, "bandpass", 1200, 420); burst(r, 0.1, 1.2, 0.035, "highpass", 5200, 7400); },
  // everything is drawn back for a moment, and runs on faster: a clock that gets ahead of itself
  timeWarps(r) { blip(r, 0, 880, 220, 0.42, "sine", 0.1, 0.05); blip(r, 0.4, 220, 1320, 0.36, "sine", 0.1, 0.04); [0, 0.2, 0.37, 0.51, 0.62, 0.71, 0.78, 0.84].forEach((at, i) => burst(r, at, 0.016, 0.12, "bandpass", i % 2 ? 2300 : 3000, 1800)); ring(r, 0.76, [1319, 1976], 0.6, 0.045); },
  // a cloak pulled round, and nobody there
  slipsAway(r) { burst(r, 0, 0.12, 0.12, "bandpass", 1700, 800); burst(r, 0.08, 0.4, 0.13, "lowpass", 1100, 180); blip(r, 0.06, 420, 150, 0.32, "sine", 0.07, 0.04); },
  // two blades one after the other through the same spot
  crossedCut(r) { for (const at of [0, 0.075]) { burst(r, at, 0.08, 0.26, "highpass", 2600, 6200); ring(r, at + 0.015, at ? [1890, 2960] : [2240, 3420], 0.22, 0.06); } burst(r, 0.1, 0.2, 0.26, "lowpass", 900, 160); blip(r, 0.1, 120, 45, 0.25, "sine", 0.4); },
  // a small bell, and light that closes round somebody
  prayerShield(r) { ring(r, 0, [587, 1175, 1760], 0.75, 0.06); burst(r, 0.02, 0.32, 0.04, "highpass", 4200, 6400); ring(r, 0.13, [880, 1760], 0.7, 0.05); },
  // voices on one chord, coming in softly
  hymnSings(r) { [294, 440, 587, 740].forEach((f, i) => { blip(r, i * 0.03, f, f, 1.25, "sine", 0.06, 0.28); blip(r, i * 0.03, f * 1.004, f * 0.998, 1.2, "triangle", 0.018, 0.3); }); },
  // something tears itself up off the floor, and has a voice
  shadowRoars(r) { burst(r, 0, 0.3, 0.2, "bandpass", 300, 1900); for (let i = 0; i < 17; i++) burst(r, 0.3 + i * 0.042, 0.04, 0.17 - i * 0.007, "bandpass", 900 - i * 24, 480 - i * 10); blip(r, 0.28, 430, 190, 0.75, "triangle", 0.13, 0.04); blip(r, 0.3, 646, 262, 0.62, "triangle", 0.05, 0.05); burst(r, 0.32, 0.7, 0.05, "highpass", 3200, 1500); },
  // …and there is only a floor again
  shadowSinks(r) { burst(r, 0, 0.45, 0.17, "bandpass", 1900, 240); blip(r, 0.04, 390, 125, 0.4, "sine", 0.08, 0.03); },
  // a hand of clear water, and two small bells
  washedOff(r) { burst(r, 0, 0.32, 0.07, "highpass", 2600, 7200); ring(r, 0.05, [1319, 2637], 0.45, 0.05); ring(r, 0.15, [1760, 3520], 0.5, 0.045); },
  // it lifts its weapon, and light runs together in it
  lightGathers(r) { [440, 587, 740].forEach((f, i) => blip(r, i * 0.14, f, f * 1.01, 0.62, "sine", 0.05, 0.22)); burst(r, 0, 0.62, 0.05, "bandpass", 900, 5200); },
  // iron into stone, and the stone answers with a chord
  groundHallowed(r) { burst(r, 0, 0.05, 0.3, "highpass", 2400, 1200); burst(r, 0, 0.2, 0.32, "lowpass", 900, 170); blip(r, 0, 170, 62, 0.22, "triangle", 0.34); ring(r, 0.03, [587, 880, 1175, 1760], 1.3, 0.06); [294, 440].forEach((f) => blip(r, 0.05, f, f, 1.4, "sine", 0.08, 0.1)); },
  // a cork out of a small bottle, and it gurgles once
  vialOpens(r) { burst(r, 0, 0.03, 0.16, "bandpass", 700, 1500); blip(r, 0, 320, 620, 0.05, "sine", 0.2, 0.004); [0.12, 0.2, 0.27].forEach((at, i) => blip(r, at, 260 + i * 50, 390 + i * 60, 0.07, "sine", 0.09, 0.012)); },
  // glass on stone, and a long breath of gas
  gasSpreads(r) { burst(r, 0, 0.04, 0.24, "highpass", 3200, 1700); ring(r, 0.01, [2350, 3140], 0.15, 0.045); burst(r, 0.05, 1.2, 0.15, "bandpass", 3000, 700); burst(r, 0.1, 0.9, 0.08, "highpass", 5200, 2600); for (let i = 0; i < 6; i++) blip(r, 0.22 + i * 0.13, 230 + (i % 3) * 60, 360 + (i % 3) * 80, 0.07, "sine", 0.055, 0.015); },
  // three thick bubbles, going down
  poisonDeep(r) { [420, 330, 250].forEach((f, i) => blip(r, i * 0.07, f, f * 1.5, 0.08, "sine", 0.13, 0.012)); burst(r, 0.04, 0.24, 0.05, "bandpass", 1600, 500); },
  // teeth bared: breath rattling in the throat, tighter and tighter
  snarl(r) { for (let i = 0; i < 15; i++) burst(r, i * 0.052, 0.045, 0.05 + i * 0.006, "bandpass", 360 + i * 26, 250 + i * 12); blip(r, 0.05, 190, 250, 0.7, "triangle", 0.05, 0.2); },
  // the head goes round with something in it
  worry(r) { burst(r, 0, 0.16, 0.2, "bandpass", 1050, 330); blip(r, 0.02, 230, 130, 0.12, "triangle", 0.16); burst(r, 0.13, 0.12, 0.12, "bandpass", 420, 900); },
  // one more pull at whatever holds it: leather, and a little higher every time
  tugs(r) { burst(r, 0, 0.05, 0.2, "bandpass", 900, 1500); blip(r, 0, 250, 340, 0.06, "triangle", 0.2, 0.005); },
  // and it is out: a snap, and a breath of air
  pullsFree(r) { burst(r, 0, 0.06, 0.28, "bandpass", 2200, 900); ring(r, 0, [990, 1480], 0.24, 0.07); burst(r, 0.05, 0.2, 0.16, "bandpass", 500, 2100); },
  // two feet off the floor
  springs(r) { burst(r, 0, 0.16, 0.17, "bandpass", 480, 2000); blip(r, 0, 210, 420, 0.1, "triangle", 0.15, 0.01); },
  // old wood bending: it gives in jerks, and every jerk is a little higher
  woodGroan(r) { [0, 0.11, 0.2, 0.33, 0.42, 0.56, 0.72].forEach((at, i) => { blip(r, at, 205 + i * 14 - (i % 2) * 40, 250 + i * 16 - (i % 2) * 40, 0.13, "triangle", 0.11, 0.03); burst(r, at, 0.06, 0.07, "bandpass", 700 + i * 60, 420); }); burst(r, 0.05, 0.7, 0.05, "bandpass", 1900, 2600); },
  // roots feeling their way under a floor, closer and closer
  rootsCreep(r) { for (let i = 0; i < 9; i++) { const at = 0.13 * i - 0.004 * i * i; burst(r, at, 0.09, 0.07 + i * 0.012, "bandpass", 520 + (i % 3) * 170, 300 + (i % 3) * 60); burst(r, at + 0.05, 0.02, 0.06 + i * 0.01, "highpass", 2300 + (i % 2) * 500, 1500); } blip(r, 0.1, 150, 230, 0.85, "triangle", 0.06, 0.3); },
  // …up through it all round, and shut
  rootsShoot(r) { burst(r, 0, 0.16, 0.3, "lowpass", 900, 200); blip(r, 0, 130, 60, 0.16, "triangle", 0.34); [0.02, 0.06, 0.1, 0.14, 0.18].forEach((at, i) => { burst(r, at, 0.05, 0.16, "bandpass", 900 + i * 260, 1500 + i * 300); blip(r, at, 210 + i * 45, 330 + i * 60, 0.07, "triangle", 0.12); }); burst(r, 0.26, 0.05, 0.22, "bandpass", 1300, 700); blip(r, 0.26, 260, 130, 0.09, "triangle", 0.24); [0.36, 0.44, 0.55].forEach((at) => burst(r, at, 0.04, 0.07, "lowpass", 1100, 400)); },
  // the cage draws in by a hand's breadth
  cageTight(r) { [0, 0.07, 0.15].forEach((at, i) => { blip(r, at, 270 + i * 45, 330 + i * 55, 0.09, "triangle", 0.09, 0.02); burst(r, at, 0.05, 0.06, "bandpass", 1300 + i * 250, 800); }); },
  // hacked through: one great crack, and the staves go down
  cageBreaks(r) { burst(r, 0, 0.05, 0.3, "highpass", 1900, 900); burst(r, 0.01, 0.14, 0.24, "bandpass", 1100, 380); blip(r, 0, 320, 110, 0.12, "triangle", 0.26); [0.16, 0.24, 0.31, 0.4, 0.5, 0.58].forEach((at, i) => { blip(r, at, 330 - (i % 3) * 70, 190 - (i % 3) * 40, 0.06, "triangle", 0.15 - i * 0.012); burst(r, at, 0.04, 0.1 - i * 0.008, "bandpass", 1000 - (i % 2) * 300, 500); }); },
  // three of them, one after the other: the floor gives, and leaves shake open
  sprouting(r) { [0, 0.11, 0.24].forEach((at, i) => { blip(r, at, 125 + i * 15, 55, 0.13, "triangle", 0.28); burst(r, at, 0.1, 0.2, "lowpass", 950, 250); blip(r, at + 0.06, 200 + i * 30, 420 + i * 60, 0.3, "triangle", 0.07, 0.05); }); [0.34, 0.41, 0.49, 0.56, 0.65].forEach((at, i) => burst(r, at, 0.08, 0.07 - i * 0.008, "highpass", 3200 + (i % 2) * 900, 4600)); },
  // a young tree cut through: it cracks, leans, and its crown comes down
  treeFalls(r) { [0, 0.05, 0.09].forEach((at, i) => burst(r, at, 0.03, 0.2 - i * 0.04, "highpass", 2100 - i * 300, 1200)); blip(r, 0.08, 300, 170, 0.26, "triangle", 0.12, 0.04); burst(r, 0.34, 0.24, 0.16, "bandpass", 3000, 1300); blip(r, 0.36, 130, 60, 0.12, "triangle", 0.2); },
  // the floor taken, from all the walls at once: dry, and full of thorns
  brambles(r) { burst(r, 0, 0.75, 0.13, "bandpass", 700, 2300); for (let i = 0; i < 12; i++) burst(r, 0.03 + i * 0.05 + (i % 3) * 0.012, 0.035, 0.13 - i * 0.006, "bandpass", 1500 + ((i * 7) % 5) * 330, 900); blip(r, 0, 120, 70, 0.3, "triangle", 0.24); [0.2, 0.38, 0.55].forEach((at, i) => blip(r, at, 240 + i * 30, 300 + i * 40, 0.12, "triangle", 0.07, 0.03)); },
  // one rune after another, farther and farther out: glass, softly, going up
  runesLight(r) { [294, 349, 392, 440, 523, 587, 698, 784].forEach((f, i) => { blip(r, i * 0.1, f, f * 1.01, 0.26, "sine", 0.055 + i * 0.006, 0.02); blip(r, i * 0.1, f * 2.01, f * 2, 0.12, "sine", 0.022, 0.01); }); burst(r, 0, 0.95, 0.045, "bandpass", 900, 3400); },
  // two stone fists, and every line goes up from him to the walls
  runesBlast(r) { blip(r, 0, 150, 52, 0.22, "triangle", 0.42); burst(r, 0, 0.3, 0.34, "lowpass", 1100, 170); [0.03, 0.07, 0.11, 0.15, 0.19, 0.23].forEach((at, i) => burst(r, at, 0.09, 0.17 - i * 0.014, "bandpass", 1000 + i * 380, 500 + i * 160)); [1568, 1175, 880, 587].forEach((f, i) => blip(r, 0.05 + i * 0.07, f, f * 0.7, 0.2, "sine", 0.05, 0.01)); [0.42, 0.52, 0.6, 0.71].forEach((at, i) => burst(r, at, 0.05, 0.09 - i * 0.015, "bandpass", 1500 - i * 220, 700)); },
  // stone under more than it can bear: ticks, closer and closer, and light coming up through it
  plateCracks(r) { let at = 0; for (let i = 0; i < 13; i++) { burst(r, at, 0.022, 0.1 + i * 0.011, "highpass", 1700 + (i % 3) * 450, 1100); if (i % 3 === 0) blip(r, at, 330 - (i % 2) * 60, 190, 0.05, "triangle", 0.12); at += 0.15 - i * 0.0095; } blip(r, 0.1, 220, 440, 0.95, "sine", 0.07, 0.4); },
  // …and it goes: a crack, the blow of it, and what comes down
  plateBursts(r) { burst(r, 0, 0.05, 0.32, "highpass", 2300, 900); blip(r, 0.005, 170, 56, 0.2, "triangle", 0.4); burst(r, 0.01, 0.26, 0.28, "lowpass", 1300, 220); [0.3, 0.38, 0.45, 0.55, 0.64].forEach((at, i) => { blip(r, at, 230 - (i % 3) * 40, 110, 0.07, "triangle", 0.19 - i * 0.02); burst(r, at, 0.05, 0.13 - i * 0.016, "bandpass", 1200 - (i % 2) * 400, 450); }); },
  // one piece of it, smashed on the floor: its light goes out like a glass
  pieceBreaks(r) { burst(r, 0, 0.04, 0.24, "highpass", 2600, 1300); blip(r, 0, 240, 95, 0.11, "triangle", 0.26); burst(r, 0.01, 0.12, 0.17, "bandpass", 1000, 380); ring(r, 0.02, [2090, 2790], 0.16, 0.05); [0.13, 0.2, 0.26].forEach((at, i) => burst(r, at, 0.03, 0.09 - i * 0.02, "bandpass", 1700, 900)); },
  // the ring round him changes hands (a third lower for weapons)
  wardTurns(r) { [392, 587].forEach((f, i) => { blip(r, i * 0.09, f, f * 1.5, 0.34, "sine", 0.085, 0.05); blip(r, i * 0.09 + 0.01, f * 2, f * 3, 0.2, "sine", 0.03, 0.03); }); burst(r, 0, 0.4, 0.05, "bandpass", 1200, 3000); },
  // stone that stirs on the floor, and a pull that will not let go
  piecesCalled(r) { blip(r, 0, 196, 392, 1.25, "sine", 0.1, 0.35); blip(r, 0.2, 294, 588, 1.05, "sine", 0.055, 0.35); for (let i = 0; i < 12; i++) { const at = 0.08 + i * 0.098; burst(r, at, 0.03, 0.05 + i * 0.007, "bandpass", 620 + (i % 4) * 190, 420); } },
  // it flies home, and fits
  plateMended(r) { [0, 0.06, 0.13].forEach((at, i) => { blip(r, at, 190 - i * 18, 78, 0.1, "triangle", 0.3); burst(r, at, 0.05, 0.18, "bandpass", 1500 - i * 260, 600); }); ring(r, 0.14, [784, 1175, 1760], 0.4, 0.08); },
  // The Forge Golem. The fire draws breath behind the bars …
  grateGlows(r) { burst(r, 0, 0.5, 0.114, "bandpass", 320, 620); burst(r, 0.4, 0.95, 0.247, "bandpass", 380, 1500); [0.1, 0.33, 0.5, 0.71, 0.84, 0.98, 1.08, 1.2].forEach((at, i) => burst(r, at, 0.03, 0.095 + i * 0.008, "bandpass", 2100 - (i % 3) * 420, 1300)); blip(r, 0.5, 150, 250, 0.8, "triangle", 0.171, 0.3); },
  // … the grate drops open, and it all comes out …
  fireRoars(r) { ring(r, 0, [620, 1040], 0.16, 0.08); blip(r, 0, 180, 74, 0.2, "triangle", 0.34); burst(r, 0.01, 0.95, 0.3, "lowpass", 1500, 520); burst(r, 0.03, 0.85, 0.15, "bandpass", 700, 1500); [0.12, 0.2, 0.31, 0.38, 0.5, 0.57, 0.7, 0.79, 0.9, 1.0].forEach((at, i) => burst(r, at, 0.035, 0.12 - i * 0.008, "bandpass", 1500 + ((i * 7) % 4) * 380, 1000)); },
  // … and claps to.
  grateShuts(r) { ring(r, 0, [540, 910, 1480], 0.22, 0.09); blip(r, 0, 210, 90, 0.1, "triangle", 0.24); burst(r, 0, 0.05, 0.13, "bandpass", 1700, 800); },
  // The floor gives, and what is under it comes up.
  ventsCrack(r) { let at = 0; for (let i = 0; i < 11; i++) { burst(r, at, 0.05, 0.192 + i * 0.01, "bandpass", 950 - (i % 3) * 190, 420); if (i % 2 === 0) blip(r, at, 210 - (i % 4) * 22, 105, 0.07, "triangle", 0.24); at += 0.16 - i * 0.009; } burst(r, 0.3, 0.9, 0.112, "bandpass", 420, 1100); },
  lavaSpouts(r) { blip(r, 0, 170, 62, 0.24, "triangle", 0.4); burst(r, 0, 0.4, 0.3, "lowpass", 1300, 260); burst(r, 0.05, 0.6, 0.09, "highpass", 3800, 1700); [0.3, 0.41, 0.5, 0.63, 0.76, 0.93].forEach((at, i) => { blip(r, at, 150 + (i % 3) * 40, 290 + (i % 3) * 70, 0.07, "sine", 0.15 - i * 0.016); burst(r, at + 0.05, 0.04, 0.08 - i * 0.008, "bandpass", 900, 500); }); },
  // Every step hotter he groans and hisses more; every blow lets a little out.
  heatRises(r) { blip(r, 0, 165, 262, 0.6, "triangle", 0.2, 0.12); burst(r, 0, 0.62, 0.15, "bandpass", 520, 1900); [0.12, 0.3, 0.44].forEach((at) => burst(r, at, 0.03, 0.1, "bandpass", 1900, 1200)); },
  heatHiss(r) { burst(r, 0, 0.2, 0.075, "highpass", 4600, 2000); burst(r, 0, 0.05, 0.05, "bandpass", 1200, 700); },
  meltBlows(r) { blip(r, 0, 190, 48, 0.36, "triangle", 0.5); burst(r, 0, 0.12, 0.34, "highpass", 1600, 700); burst(r, 0.01, 1.25, 0.4, "lowpass", 1500, 190); burst(r, 0.1, 1.1, 0.14, "bandpass", 520, 1700); [0.3, 0.42, 0.5, 0.64, 0.75, 0.9, 1.05, 1.2].forEach((at, i) => { burst(r, at, 0.045, 0.14 - i * 0.012, "bandpass", 1300 + ((i * 5) % 4) * 300, 700); if (i % 2) blip(r, at, 250 - i * 12, 130, 0.06, "triangle", 0.1); }); },
  // All the heat goes up in steam, and the iron ticks as it cools.
  steamOut(r) { burst(r, 0, 1.35, 0.13, "highpass", 3600, 1300); burst(r, 0.04, 0.9, 0.08, "bandpass", 1500, 600); blip(r, 0.02, 230, 120, 0.5, "triangle", 0.12, 0.05); [0.55, 0.78, 0.94, 1.18, 1.32].forEach((at, i) => ring(r, at, [1240 - (i % 3) * 150], 0.09, 0.05 - i * 0.006)); },
  // The Eclipse Warden. The string creaks back, and light runs together on it …
  lightDrawn(r) { [0, 0.09, 0.19, 0.3].forEach((at, i) => burst(r, at, 0.035, 0.2, "bandpass", 700 + i * 170, 420)); [392, 494, 587, 740, 880].forEach((f, i) => { blip(r, 0.16 + i * 0.13, f, f * 1.015, 0.42, "sine", 0.1 + i * 0.014, 0.06); blip(r, 0.16 + i * 0.13, f * 2, f * 2.02, 0.2, "sine", 0.035, 0.02); }); },
  // … three go up …
  lightLoosed(r) { [0, 0.05, 0.1].forEach((at, i) => { blip(r, at, 330 - i * 20, 150, 0.09, "triangle", 0.26); burst(r, at, 0.32, 0.12, "bandpass", 1300 + i * 260, 4300); }); blip(r, 0.02, 740, 1760, 0.4, "sine", 0.05, 0.03); },
  // … and each comes down: a breath of warning, the blow, and the shaft of it ringing.
  arrowFalls(r) { blip(r, 0, 2100, 620, 0.16, "sine", 0.06, 0.03); burst(r, 0, 0.16, 0.12, "bandpass", 3600, 1400); blip(r, 0.15, 178, 58, 0.2, "triangle", 0.42); burst(r, 0.15, 0.2, 0.28, "lowpass", 1700, 260); ring(r, 0.16, [830, 1245, 1890], 0.34, 0.06); [0.3, 0.38, 0.47].forEach((at, i) => burst(r, at, 0.03, 0.06, "highpass", 2300 - i * 260, 1500)); },
  // He holds up his staff, and light comes down out of the roof and stays …
  beamCalled(r) { [587, 880, 1175].forEach((f, i) => blip(r, i * 0.05, f, f * 1.01, 1.5 - i * 0.05, "sine", 0.11 - i * 0.025, 0.3)); burst(r, 0.12, 0.3, 0.2, "bandpass", 4200, 1300); burst(r, 0.4, 1.1, 0.1, "bandpass", 1500, 2600); blip(r, 0.4, 210, 130, 0.16, "triangle", 0.2); },
  // … it has found its spot: the chord goes out, and one bell counts, faster and faster.
  beamStops(r) { burst(r, 0, 0.2, 0.15, "bandpass", 2400, 800); [0, 0.36, 0.64, 0.84, 0.97, 1.06].forEach((at, i) => ring(r, at, [784 + i * 26, 1568 + i * 52], 0.26, 0.1 + i * 0.014)); blip(r, 0.1, 220, 440, 1.05, "sine", 0.09, 0.8); },
  // The pillar of golden fire.
  goldenPillar(r) { blip(r, 0, 168, 46, 0.36, "triangle", 0.55); burst(r, 0, 0.62, 0.42, "lowpass", 2600, 260); burst(r, 0.02, 0.5, 0.2, "bandpass", 700, 2600); ring(r, 0.02, [587, 880, 1175, 1760], 0.7, 0.12); [0.3, 0.41, 0.55, 0.68, 0.84].forEach((at, i) => burst(r, at, 0.03, 0.08, "highpass", 3100 - i * 220, 1800)); },
  // On his knees: two voices, low and still.
  prayerBegins(r) { blip(r, 0, 150, 70, 0.16, "triangle", 0.26); burst(r, 0, 0.18, 0.12, "lowpass", 900, 300); [[294, 0.1], [440, 0.2]].forEach(([f, at]) => blip(r, at, f, f, 1.3, "sine", 0.11, 0.4)); },
  // The ring fills: a bell for every part of it, each a little higher.
  prayerFills(r) { ring(r, 0, [523, 1046, 1569], 0.5, 0.11); blip(r, 0, 262, 264, 0.42, "sine", 0.08, 0.05); },
  // It gives where they hit him.
  prayerCracks(r) { burst(r, 0, 0.03, 0.24, "highpass", 3300, 1900); ring(r, 0, [2350, 3140], 0.12, 0.07); [0.05, 0.09].forEach((at, i) => burst(r, at, 0.025, 0.12, "highpass", 2700 - i * 500, 1500)); },
  // He is heard …
  prayerHeard(r) { [523, 659, 784, 1046].forEach((f, i) => blip(r, i * 0.05, f, f * 1.01, 0.95, "sine", 0.12 - i * 0.015, 0.05)); ring(r, 0.2, [1568, 2093], 0.7, 0.06); burst(r, 0, 0.7, 0.13, "bandpass", 900, 4200); },
  // … or it flies to pieces, and the notes with it.
  prayerBreaks(r) { blip(r, 0, 210, 62, 0.22, "triangle", 0.42); burst(r, 0, 0.07, 0.34, "highpass", 2600, 1200); [2640, 2100, 3300, 1760, 2350].forEach((f, i) => ring(r, 0.02 + i * 0.05, [f, f * 1.34], 0.2, 0.08 - i * 0.008)); [[523, 262], [659, 311]].forEach(([a, b]) => blip(r, 0.03, a, b, 0.5, "sine", 0.1, 0.02)); [0.32, 0.43, 0.56].forEach((at, i) => burst(r, at, 0.03, 0.09 - i * 0.02, "highpass", 3000, 1900)); },
  // Light runs out over the floor from him …
  choirCalled(r) { [220, 262].forEach((f, i) => blip(r, i * 0.15, f, f * 1.5, 1 - i * 0.15, "sine", 0.13, 0.4)); for (let i = 0; i < 9; i++) burst(r, 0.12 + i * 0.09, 0.03, 0.06 + i * 0.013, "bandpass", 1500 + i * 210, 1100); },
  // … the floor splits, and stones slide off somebody.
  gravesOpen(r) { blip(r, 0, 150, 60, 0.2, "triangle", 0.38); burst(r, 0, 0.05, 0.28, "highpass", 1900, 800); [0.12, 0.24, 0.33, 0.47, 0.62, 0.8].forEach((at, i) => burst(r, at, 0.09, 0.17 - i * 0.015, "bandpass", 800 + (i % 3) * 260, 330)); burst(r, 0.1, 0.9, 0.1, "lowpass", 900, 300); },
  // One of the dead, on an "ah": two throats that do not quite agree.
  deadSong(r) { [[440, 0], [444.5, 0], [523, 0.95], [528, 0.95]].forEach(([f, at]) => { blip(r, at, f * 0.985, f, 1.02, "sine", 0.075, 0.2); blip(r, at, f * 1.97, f * 2, 0.9, "sine", 0.022, 0.24); }); [0, 0.95].forEach((at) => burst(r, at + 0.05, 0.85, 0.035, "bandpass", 1050, 900)); },
  // Its breath goes, and the thread to him snaps.
  voiceStops(r) { blip(r, 0, 494, 185, 0.32, "sine", 0.17, 0.02); blip(r, 0, 503, 175, 0.3, "sine", 0.09, 0.02); burst(r, 0, 0.26, 0.15, "bandpass", 1500, 500); burst(r, 0.03, 0.03, 0.2, "highpass", 3400, 2200); [0.2, 0.28, 0.37].forEach((at, i) => burst(r, at, 0.05, 0.12, "bandpass", 900 - i * 160, 420)); },
  // Whatever hits him now slides off.
  nothingBites(r) { ring(r, 0, [1318, 1976, 2637], 0.3, 0.11); burst(r, 0, 0.09, 0.07, "bandpass", 3200, 2200); },
  // Great wings, once down, hard.
  takesWing(r) { burst(r, 0, 0.3, 0.36, "bandpass", 1100, 260); blip(r, 0, 135, 58, 0.24, "triangle", 0.34); [0.34, 0.6, 0.86].forEach((at, i) => { burst(r, at, 0.17, 0.2 - i * 0.04, "bandpass", 900, 300); }); burst(r, 0.05, 0.6, 0.1, "lowpass", 1500, 400); },
  // The next way he will come.
  laneLights(r) { [659, 988].forEach((f, i) => blip(r, i * 0.09, f, f * 1.01, 0.42, "sine", 0.19 - i * 0.05, 0.03)); burst(r, 0, 0.3, 0.08, "bandpass", 1500, 2900); },
  // Past overhead, and everything under him burns.
  fireLane(r) { burst(r, 0, 0.95, 0.5, "bandpass", 480, 1700); burst(r, 0.1, 1.05, 0.46, "lowpass", 1500, 380); [0.12, 0.42, 0.72].forEach((at) => burst(r, at, 0.15, 0.28, "bandpass", 850, 280)); for (let i = 0; i < 7; i++) burst(r, 0.2 + i * 0.13, 0.025, 0.12, "highpass", 2700 + (i % 3) * 400, 1700); },
  divesDown(r) { burst(r, 0, 0.36, 0.24, "bandpass", 3000, 700); blip(r, 0, 990, 260, 0.36, "sine", 0.09, 0.05); },
  // Down he comes, out of tune.
  angelFalls(r) { burst(r, 0, 0.7, 0.36, "lowpass", 1700, 200); ring(r, 0.02, [392, 554, 831], 0.8, 0.12); [0.14, 0.23, 0.31, 0.44, 0.58, 0.77].forEach((at, i) => burst(r, at, 0.05, 0.16 - i * 0.02, "bandpass", 1300 - i * 120, 500)); },
  // A light one and a dark one, a half step apart, till they rub against each other …
  sunRises(r) { [[220, 0], [233, 0.12], [330, 0.3], [349, 0.42]].forEach(([f, at]) => blip(r, at, f, f * 1.01, 1.05 - at, "sine", 0.16, 0.3)); burst(r, 0.2, 0.85, 0.12, "bandpass", 420, 1500); },
  // … and the floor goes in two between them, from the far wall to the near one.
  floorParts(r) { blip(r, 0, 172, 56, 0.24, "triangle", 0.42); burst(r, 0, 0.06, 0.26, "highpass", 2400, 1000); for (let i = 0; i < 8; i++) burst(r, 0.03 + i * 0.035, 0.04, 0.17 - i * 0.012, "bandpass", 1900 - i * 130, 600); [523, 784].forEach((f) => blip(r, 0.05, f, f * 1.01, 0.5, "sine", 0.05, 0.02)); [196, 233].forEach((f) => blip(r, 0.05, f, f * 0.98, 0.5, "sine", 0.08, 0.02)); },
  // This half next (higher for the gold one, lower for the violet): three calls, each nearer.
  halfLights(r) { [0, 0.62, 1.12].forEach((at, i) => { blip(r, at, 392, 523, 0.3, "sine", 0.18 + i * 0.03, 0.03); blip(r, at + 0.02, 784, 1046, 0.22, "sine", 0.05, 0.03); }); burst(r, 0.1, 1.35, 0.09, "bandpass", 480, 1700); },
  // It burns, and flares each time it bites.
  halfBurns(r) { blip(r, 0, 210, 96, 0.22, "triangle", 0.32); burst(r, 0, 0.34, 0.36, "bandpass", 620, 2100); burst(r, 0.12, 1.62, 0.24, "lowpass", 1250, 520); [0.45, 0.9, 1.35].forEach((at) => burst(r, at, 0.24, 0.12, "bandpass", 900, 2300)); for (let i = 0; i < 9; i++) burst(r, 0.2 + i * 0.17, 0.022, 0.07, "highpass", 2600 + (i % 3) * 500, 1700); },
  // A line of light down the middle of him …
  himParts(r) { blip(r, 0, 294, 588, 0.95, "sine", 0.1, 0.25); blip(r, 0, 277, 392, 0.95, "sine", 0.07, 0.25); for (let i = 0; i < 9; i++) burst(r, 0.1 + i * 0.095, 0.05, 0.06 + i * 0.012, "highpass", 2200 + i * 210, 1500); },
  // … and he is two: the one note goes up, the other goes down.
  himInTwo(r) { burst(r, 0, 0.07, 0.3, "highpass", 2700, 1100); blip(r, 0, 184, 60, 0.24, "triangle", 0.42); ring(r, 0.01, [740, 1110, 1660], 0.4, 0.09); blip(r, 0.04, 440, 880, 0.55, "sine", 0.1, 0.03); blip(r, 0.04, 440, 220, 0.6, "sine", 0.13, 0.03); burst(r, 0.05, 0.5, 0.12, "bandpass", 700, 2600); },
  // What was in the other comes over, mote by mote …
  lightFlows(r) { [523, 587, 698, 784, 880, 1047, 1175, 1397].forEach((f, i) => blip(r, i * 0.11, f, f * 1.02, 0.24, "sine", 0.1 + i * 0.006, 0.03)); burst(r, 0, 1, 0.11, "bandpass", 900, 3200); },
  // … and both are in him.
  bothInOne(r) { blip(r, 0, 180, 62, 0.28, "triangle", 0.44); burst(r, 0, 0.4, 0.26, "lowpass", 1700, 300); [[220, 0.13], [330, 0.1], [440, 0.09], [554, 0.07], [880, 0.05]].forEach(([f, v]) => blip(r, 0.02, f, f * 1.005, 1.05, "sine", v, 0.04)); ring(r, 0.03, [1108, 1660, 2217], 0.5, 0.06); burst(r, 0.05, 0.6, 0.1, "bandpass", 900, 3400); },
  // chest lid: latch click + stick-slip hinge squeaks (reward ceremony)
  chestCreak(r) { blip(r, 0, 950, 1400, 0.035, "square", 0.11); [0.07, 0.17, 0.28].forEach((at, i) => blip(r, at, 330 - i * 45, 235 - i * 45, 0.1, "sawtooth", 0.06, 0.025)); burst(r, 0.06, 0.28, 0.045, "bandpass", 950, 480); },
  // chest reveal: lid thump + rising sparkle + coin jingle
  chestOpen(r) { blip(r, 0, 130, 55, 0.13, "triangle", 0.24); [1319, 1568, 2093, 2637].forEach((f, i) => blip(r, 0.05 + i * 0.05, f, f * 1.03, 0.15, "sine", 0.05, 0.008)); [0.14, 0.22, 0.3, 0.39].forEach((at, i) => ring(r, at, [3140 + i * 230, 4250 + i * 270], 0.09, 0.045)); },
  // polymorph lands: sparkle rise, comic pop, confused double baa (variant B,
  // widget-auditioned 2026-07-05; the bleat is the zap-style rapid-blip wobble)
  polymorph(r) { [900, 1300, 1900].forEach((f, i) => blip(r, i * 0.05, f, f * 1.2, 0.08, "sine", 0.05)); blip(r, 0.16, 1400, 300, 0.05, "square", 0.12); for (let i = 0; i < 3; i++) blip(r, 0.26 + i * 0.04, 660 - i * 20, 600 - i * 20, 0.045, "sawtooth", 0.08, 0.008); for (let i = 0; i < 3; i++) blip(r, 0.47 + i * 0.045, 520 - i * 15, 470 - i * 15, 0.05, "sawtooth", 0.07, 0.01); },
  // item combine: hammer-on-anvil clash (metallic ring over a low thud)
  anvil(r) { blip(r, 0, 110, 45, 0.14, "triangle", 0.4); ring(r, 0.01, [1720, 2610, 3900], 0.32, 0.12); burst(r, 0, 0.05, 0.2, "highpass", 3500, 6500); },
  // item reveal: rising shimmer arpeggio (the merged result pops into view)
  itemReveal(r) { [1047, 1319, 1568, 2093].forEach((f, i) => blip(r, i * 0.06, f, f * 1.04, 0.16, "sine", 0.06, 0.008)); ring(r, 0.22, [3140, 4230], 0.14, 0.05); },
  // shop purchase: coins clinking into Grubbins' palm (quick metallic double
  // tap + a couple of stray pouch jingles). First UI/meta sound — kept gentle.
  coinSpend(r) { ring(r, 0, [2520, 3810], 0.1, 0.07); ring(r, 0.07, [2930, 4420], 0.12, 0.06); [0.16, 0.23].forEach((at, i) => ring(r, at, [3350 + i * 420], 0.08, 0.035)); burst(r, 0, 0.03, 0.08, "highpass", 5200, 8200); },
  // forge quench: hot metal into the barrel — steam hiss + a low water bloop
  quench(r) { burst(r, 0, 0.45, 0.12, "highpass", 5200, 1600); burst(r, 0.05, 0.3, 0.05, "bandpass", 900, 380); blip(r, 0.02, 190, 70, 0.18, "sine", 0.07); },
  // forge bellows: one round air push (scene beat, never spammed)
  bellows(r) { burst(r, 0, 0.35, 0.09, "lowpass", 900, 260); },
  // a forge gone wrong: a dead clunk that doesn't ring, then the heat hissing out
  forgeFail(r) { blip(r, 0, 210, 120, 0.16, "triangle", 0.2); ring(r, 0.01, [410, 437], 0.12, 0.06); burst(r, 0.06, 0.55, 0.07, "highpass", 3800, 1200); blip(r, 0.2, 180, 110, 0.3, "sine", 0.09, 0.03); },
  // …and a piece breaking over it: one sharp crack, bits scattering
  forgeBreak(r) { burst(r, 0, 0.05, 0.22, "highpass", 2600, 5200); blip(r, 0, 320, 90, 0.09, "triangle", 0.2); [0.09, 0.15, 0.23, 0.33].forEach((at, i) => ring(r, at, [1900 + i * 330, 2750 + i * 410], 0.07, 0.035)); },

  // ----- UI/meta family (all dry; quiet by design — vol ≤ .08) -------------
  // warm wood tap (nav, chips, retire-arm, deploy-zone ack)
  uiTap(r) { blip(r, 0, 820, 760, 0.04, "triangle", 0.06); },
  // rising glass pair (sheet/panel opens)
  uiOpen(r) { blip(r, 0, 1100, 1250, 0.055, "sine", 0.05); blip(r, 0.055, 1500, 1650, 0.055, "sine", 0.05); },
  // mirrored falling pair (sheet/panel closes)
  uiClose(r) { blip(r, 0, 1650, 1500, 0.055, "sine", 0.05); blip(r, 0.055, 1250, 1100, 0.055, "sine", 0.05); },
  // tiny glass tick (picking an option: floor, avatar, speed)
  uiSelect(r) { blip(r, 0, 1900, 1750, 0.025, "sine", 0.045); },
  // two-note up + faint ring (committing: Descend, save)
  uiConfirm(r) { blip(r, 0, 1320, 1320, 0.06, "sine", 0.05); blip(r, 0.07, 1760, 1760, 0.09, "sine", 0.05); ring(r, 0.13, [2640], 0.12, 0.03); },
  // dull low double-thunk (blocked: can't afford, deck full)
  uiDeny(r) { blip(r, 0, 240, 200, 0.06, "triangle", 0.07); blip(r, 0.09, 240, 200, 0.06, "triangle", 0.07); },
  // wood-warm buckle snick (item onto unit)
  uiEquip(r) { ring(r, 0, [1800, 2700], 0.07, 0.05); burst(r, 0, 0.025, 0.06, "lowpass", 1400, 700); },
  // reverse snick (item off)
  uiUnequip(r) { burst(r, 0, 0.025, 0.06, "lowpass", 1400, 700); blip(r, 0.025, 1400, 1000, 0.06, "triangle", 0.05); },
  // rising third (unit into deck)
  deckAdd(r) { blip(r, 0, 1320, 1320, 0.05, "sine", 0.05); blip(r, 0.05, 1660, 1660, 0.07, "sine", 0.05); },
  // falling third (unit out)
  deckRemove(r) { blip(r, 0, 1660, 1660, 0.05, "sine", 0.05); blip(r, 0.05, 1320, 1320, 0.07, "sine", 0.05); },
  // card riffle (two warband units swap places)
  deckShuffle(r) { for (let i = 0; i < 5; i++) burst(r, i * 0.04, 0.03, 0.06, "bandpass", 1200, 900); },
  // page-turn + faint ring (opening a revealed bestiary entry)
  compendiumReveal(r) { burst(r, 0, 0.12, 0.06, "bandpass", 900, 2000); ring(r, 0.1, [2800], 0.1, 0.03); },
  // leather creak rising into a soft cover thump (library book opens)
  bookOpen(r) { burst(r, 0, 0.42, 0.05, "bandpass", 420, 950); burst(r, 0.08, 0.3, 0.035, "bandpass", 600, 1400); blip(r, 0.34, 95, 58, 0.22, "sine", 0.1); burst(r, 0.34, 0.12, 0.06, "lowpass", 300, 120); },
  // dry paper flick (spread turn; drier/quicker than compendiumReveal)
  pageFlip(r) { burst(r, 0, 0.09, 0.06, "highpass", 1400, 2600); burst(r, 0.05, 0.07, 0.045, "bandpass", 2400, 1200); },
  // muffled clap (cover falls shut)
  bookClose(r) { burst(r, 0, 0.1, 0.09, "lowpass", 700, 200); blip(r, 0, 110, 60, 0.14, "sine", 0.09); },
  // chain links jangle over a low deny (tapping a gated dungeon's book)
  chainRattle(r) { [0, 0.06, 0.13, 0.22].forEach((at, i) => { blip(r, at, 2400 + i * 420, 2100 + i * 380, 0.05, "triangle", 0.028); burst(r, at, 0.04, 0.02, "highpass", 3000, 4200); }); blip(r, 0.05, 160, 120, 0.16, "sine", 0.05); },

  lockSpring(r) { burst(r, 0, 0.03, 0.14, "highpass", 2600, 4200); blip(r, 0, 420, 190, 0.07, "triangle", 0.14); ring(r, 0.03, [1244, 1865, 2489], 0.4, 0.06); burst(r, 0.12, 0.05, 0.05, "highpass", 3200, 2200); },
  sealRise(r) { ring(r, 0, [196, 294], 0.9, 0.07); ring(r, 0.22, [392, 587], 0.8, 0.05); burst(r, 0, 0.7, 0.05, "bandpass", 500, 1500); },
  sealCrack(r) { [0, 0.07, 0.11].forEach((at, i) => { burst(r, at, 0.05, 0.16 - i * 0.03, "bandpass", 1500 + i * 500, 700); blip(r, at, 260 - i * 30, 120, 0.05, "triangle", 0.1); }); },
  sealBreak(r) { blip(r, 0, 150, 78, 0.34, "triangle", 0.24); burst(r, 0, 0.32, 0.22, "lowpass", 1400, 260); burst(r, 0.02, 0.1, 0.14, "bandpass", 1900, 700); ring(r, 0.06, [659, 988, 1319], 0.7, 0.07); },
  sealLight(r) { [659, 784, 988, 1319].forEach((f, i) => blip(r, i * 0.06, f, f * 1.01, 0.16, "sine", 0.05, 0.01)); ring(r, 0.26, [1319, 1976], 0.6, 0.06); },
  stoneToss(r) { burst(r, 0, 0.03, 0.04, "bandpass", 1800, 1200); blip(r, 0.01, 620, 540, 0.04, "triangle", 0.05); },

  // ----- battle-flow --------------------------------------------------------
  // woodblock tick (3-2-1; caller raises rate per step so the count climbs)
  countTick(r) { blip(r, 0, 880, 860, 0.05, "triangle", 0.12); ring(r, 0.01, [1760], 0.05, 0.03); },
  // bright "Fight!" hit
  countGo(r) { blip(r, 0, 1046, 1046, 0.1, "sine", 0.12); ring(r, 0.04, [1568, 2093], 0.25, 0.08); burst(r, 0, 0.04, 0.06, "highpass", 3500, 5000); },
  // three ascending horn stabs (Endless: new wave) — wet
  waveHorn(r) { [147, 165, 196].forEach((f, i) => { blip(r, i * 0.15, f, f * 0.96, 0.18, "sawtooth", 0.1, 0.03); blip(r, i * 0.15, f * 1.02, f * 0.98, 0.18, "sawtooth", 0.07, 0.03); }); },
  // dread drop + low ring (boss telegraph; rare-spawn plays at rate 1.3) — wet
  bossAlarm(r) { blip(r, 0, 130, 75, 0.6, "triangle", 0.22, 0.06); ring(r, 0.05, [220, 262], 0.5, 0.09); burst(r, 0, 0.5, 0.1, "lowpass", 400, 120); },
  // harp gliss (Endless intermission opens)
  boonChime(r) { [523, 659, 784, 1047, 1319].forEach((f, i) => blip(r, i * 0.035, f, f * 1.02, 0.12, "sine", 0.04, 0.008)); },
  // confirm + sparkle (boon chosen)
  boonPick(r) { blip(r, 0, 1320, 1320, 0.06, "sine", 0.05); blip(r, 0.07, 1760, 1760, 0.09, "sine", 0.05); ring(r, 0.13, [3140], 0.12, 0.04); },
  // big payout: ascending coin rings + shimmer (banking Endless gold)
  retireBank(r) { ring(r, 0, [2520, 2930], 0.1, 0.06); ring(r, 0.08, [3350, 3810], 0.1, 0.055); ring(r, 0.16, [4200, 4700], 0.12, 0.05); [1568, 2093].forEach((f, i) => blip(r, 0.24 + i * 0.05, f, f * 1.03, 0.12, "sine", 0.04, 0.008)); },

  // ----- reward/economy -----------------------------------------------------
  // one tiny coin ring (gold count-up; caller jitters rate + throttles)
  coinTick(r) { ring(r, 0, [3800], 0.05, 0.04); },
  // heraldic triangle stabs (new unit/item unlocked; end ping cut per user)
  unlockFanfare(r) { [[440, 554, 659], [440, 554, 659], [554, 659, 880]].forEach((chord, i) => chord.forEach((f) => blip(r, i * 0.18, f, f, i === 2 ? 0.3 : 0.12, "triangle", 0.05, 0.01))); },
  // deep bell + rising whisper (hidden quest discovered — mysterious)
  questSting(r) { ring(r, 0, [294, 588, 882], 0.6, 0.09); blip(r, 0.15, 800, 1600, 0.3, "sine", 0.03, 0.05); },
  // frosty sparkle (silver-tier chest flourish)
  chestShine(r) { [2600, 3300, 4100].forEach((f, i) => ring(r, i * 0.07, [f], 0.12, 0.05)); burst(r, 0, 0.06, 0.04, "highpass", 6000, 8000); },
  // coin scatter + low thump (gold-tier chest flourish)
  coinShower(r) { for (let i = 0; i < 8; i++) ring(r, i * 0.05, [2400 + ((i * 733) % 2200)], 0.07, 0.045); blip(r, 0.02, 120, 60, 0.1, "triangle", 0.12); burst(r, 0, 0.04, 0.06, "highpass", 5000, 7500); },

  // ----- Grubbins' barks (ShopScreen say() adds a little rate jitter) -------
  grubbinsGreet(r) { mumble(r, [1.0, 1.12, 1.28], 0.11, 1); },
  grubbinsHappy(r) { mumble(r, [1.15, 1.35, 1.45, 1.2], 0.09, 0.9); },
  grubbinsSad(r) { mumble(r, [1.0, 0.78], 0.16, 1.4); },
  grubbinsNeutral(r) { mumble(r, [1.0, 1.06, 0.97], 0.11, 1); },

  // ----- the smith's barks (BlacksmithScreen; slower, an octave-ish down) ---
  smithGreet(r) { mumble(r, [1.0, 0.94, 1.08], 0.13, 1, SMITH_BASE); },
  smithHappy(r) { mumble(r, [1.05, 1.22, 1.12], 0.11, 0.95, SMITH_BASE); },
  smithGruff(r) { mumble(r, [1.0, 0.82], 0.15, 1.15, SMITH_BASE); },

  // ----- hit layer (quiet texture under the combat palette) — wet -----------
  hitSoft(r) { burst(r, 0, 0.035, 0.1, "bandpass", 900, 350); blip(r, 0, 300, 120, 0.04, "triangle", 0.05); },
  hitBig(r) { burst(r, 0, 0.06, 0.16, "bandpass", 700, 250); blip(r, 0, 220, 80, 0.07, "triangle", 0.12); ring(r, 0.01, [95], 0.1, 0.05); },

  // --- Dungeon Atlas map-room ambience (quiet, all noise/sine — no leads) ---
  // Parchment unrolled: two dry paper scuffs, the second lighter and higher.
  mapRustle(r) {
    burst(r, 0, 0.1, 0.12, "highpass", 2400, 5200);
    burst(r, 0.08, 0.13, 0.08, "highpass", 1800, 4400);
    burst(r, 0.18, 0.07, 0.05, "highpass", 3200, 6000);
  },
  // A distant torch settles: three tiny band-filtered pops. Callers vary the
  // rate slightly so repeats don't machine-gun the same three pops.
  torchCrackle(r) {
    burst(r, 0, 0.03, 0.055, "bandpass", 1500, 900);
    burst(r, 0.07, 0.025, 0.04, "bandpass", 2100, 1200);
    burst(r, 0.16, 0.035, 0.05, "bandpass", 1100, 700);
  },
  // A breath over the current node: a soft band-noise swell, nothing tonal.
  mapWhisper(r) {
    burst(r, 0, 0.3, 0.045, "bandpass", 900, 1700);
    burst(r, 0.08, 0.22, 0.035, "highpass", 3000, 2200);
  },
};

// ---------------------------------------------------------------------------
// Per-unit character
// ---------------------------------------------------------------------------

/** Pitch-rate per defId (1 = as designed; lower = bigger/deeper). */
const RATE: Record<string, number> = {
  ogre: 0.8, bloater: 0.75, orc: 0.9, zombie_shambler: 0.85, berserker: 0.85,
  knight: 1.0, warrior: 1.05, holy_knight: 0.95, aegis_knight: 0.9,
  assassin: 1.15, rogue: 1.05, trickster: 1.2, shadow_clone: 1.35, wolf: 1.1, giant_rat: 1.4,
  skeleton: 1.25, raised_archer: 1.25, slime: 1.0, slime_clone: 1.3, boar: 1.0, bloatling: 1.05,
  slime_knight: 0.95, slime_squire: 1.3,
  archer: 1.0, ranger: 1.05, visage_ranger: 1.3, visage_knight: 1.25, visage_cleric: 1.35, hunter: 0.95, mystic_archer: 1.1, turret: 1.35,
  mage: 1.0, fire_mage: 0.95, ice_mage: 1.1, electric_mage: 1.15,
  arcane_mage: 1.0, necromancer: 0.8, healer: 1.1, summoner: 0.9, engineer: 1.0,
  demon_prince: 1.05, kings_hand: 1.12, blood_priestess: 1.1, shield_bearer: 0.9, blood_bat: 1.5, court_jester: 1.2,
  priest: 1.15, rift_imp: 1.35, demon_king: 0.82, hellhound: 0.95, winged_fiend: 0.95,
  demon_giant: 1, ash_crawler: 1, lost_soul: 1, pit_brute: 0.9, lava_spitter: 0.95,
};

/** Melee swing sound per defId (ranged/caster attacks sound on projectile
 *  launch instead). Anything unlisted falls back to "sword". */
const MELEE_SOUND: Record<string, SfxKey> = {
  knight: "sword", visage_knight: "sword", warrior: "sword", holy_knight: "sword", aegis_knight: "sword",
  berserker: "sword", orc: "sword", skeleton: "sword", slime_knight: "sword",
  ogre: "slam", bloater: "slam", zombie_shambler: "slam", boar: "slam", summoner: "slam",
  assassin: "dagger", rogue: "dagger", trickster: "dagger", shadow_clone: "dagger", wolf: "dagger", giant_rat: "dagger",
  slime: "slimeSquish", slime_clone: "slimeSquish", bloatling: "slimeSquish",
  demon_prince: "sword", kings_hand: "dagger", shield_bearer: "anvil", blood_bat: "chomp",
  hellhound: "chomp", winged_fiend: "clawRip",
  demon_giant: "handSlams", pit_brute: "slam", ash_crawler: "clawRip", lost_soul: "chomp",
};

/** Projectile-launch sound by the shooter's defId. */
const SHOT_SOUND: Record<string, SfxKey> = {
  archer: "bow", ranger: "bow", visage_ranger: "bow", raised_archer: "bow", hunter: "bow", turret: "bow",
  mystic_archer: "mysticShot",
  fire_mage: "fireWhoosh",
  rift_imp: "fireWhoosh", lava_spitter: "lavaSpits", blood_priestess: "bloodFlung",
};

/** Cast wind-up sound per defId (castTicks starting to count down). */
const CAST_SOUND: Record<string, SfxKey> = {
  necromancer: "curse", summoner: "summon", engineer: "trapSet",
  // (By the move, where that is none of its unit's usual magic.)
  death_blow: "dagger", holy_ground: "lightGathers", toxic_cloud: "vialOpens",
};

/** Death sound overrides (default is the fading sweep). */
const DEATH_SOUND: Record<string, SfxKey> = {
  demon_prince: "princeFalls", kings_hand: "princeFalls", blood_priestess: "splatter", shield_bearer: "fallApart", blood_bat: "splatter", court_jester: "steamOut",
  rift_imp: "heatHiss", hellhound: "steamOut", winged_fiend: "fiendCries",
  demon_giant: "giantFades", ash_crawler: "steamOut", lost_soul: "boneRattle", pit_brute: "slam", lava_spitter: "heatHiss",
  skeleton: "boneRattle", raised_archer: "boneRattle", slime: "slimeSquish", slime_clone: "slimeSquish",
  bloater: "slimeSquish", bloatling: "slimeSquish",
  slime_knight: "slimeSquish", slime_squire: "slimeSquish",
  soul_jar: "bottleBreaks", archmage_double: "frostShatter",
  root_cage: "cageBreaks", sapling: "treeFalls", rune_plate: "pieceBreaks", choir_singer: "voiceStops",
  shadow_demon: "shadowSinks", shadow_clone: "slipsAway",
};

/** Units whose mid-battle arrival is a summon poof, not a deploy thud. */
const SUMMONED = SUMMONED_UNIT_IDS;

/** …or something of its own. */
const CALLED_SOUND: Record<string, SfxKey> = { shadow_demon: "shadowRoars", shadow_clone: "slipsAway" };

/** Big monsters announce themselves (Depths bosses emerging). */
const ROARS_ON_SPAWN = new Set(["bloater"]);

const rateFor = (defId: string): number => RATE[demonOf(defId)] ?? 1;

/** What an entrance sounds like, and when (ms into it). Whoever falls is heard
 *  when it lands, not when it sets off. */
type Beats = readonly (readonly [ms: number, sound: SfxKey])[];
/** What comes up out of a Warlock's rift, in ticks. The brute: its fists are out, they grip the floor, it roars, it stands. */
const OUT_OF_THE_RIFT: Readonly<Record<string, readonly (readonly [ticks: number, sound: SfxKey])[]>> = {
  pact_brute: [[0, "slam"], [5, "handSlams"], [13, "roar"], [29, "slam"]],
  pact_hound: [[0, "fireWhoosh"], [15, "chomp"]],
  pact_imp: [[0, "fireWhoosh"]],
  pact_fiend: [[1, "takesWing"], [11, "fiendCries"]],
  pact_crawler: [[0, "ankleHeld"], [11, "crawls"]],
  pact_soul: [[2, "heatHiss"]],
  pact_spitter: [[1, "heatHiss"], [20, "slimeSquish"]],
  pact_priestess: [[1, "bloodFlung"], [10, "takesWing"]],
  pact_bearer: [[1, "fireWhoosh"], [20, "anvil"]],
  pact_bat: [[1, "takesWing"]],
  pact_jester: [[0, "fireWhoosh"], [7, "jesterLaughs"]],
};
const STEPS_IN: Beats = [[0, "deploy"]];
const RISES: Beats = [[0, "summon"]];
const CALLED: ReadonlySet<EntranceKind> = new Set<EntranceKind>([
  "grave", "bones", "rite", "gather", "wake", "sprout", "grow", "heart", "weave", "sparks", "portal", "shade", "images",
]);
const BEATS: Partial<Record<EntranceKind, Beats>> = {
  crash: [[LANDS, "slam"]],
  throne: [[EYES_LIT, "whispered"], [FIRE_LIT, "grateGlows"], [GRIPS, "fireWhoosh"], [GRIPS + 20, "kingDrums"], [KING_RISES, "slam"], [KING_UP, "slam"], [KING_UP + 260, "roar"]],
  climb: CLIMB_BEATS,
  over_edge: CRAWLS_BEATS,
  rift_sparks: SPARKS_BEATS,
  two_fists: BRUTE_BEATS,
  lava_pool: POOL_BEATS,
  hell_portal: PORTAL_BEATS,
  bat_cloud: CLOUD_BEATS,
  fire_wall: WALL_BEATS,
  blood_drop: DROP_BEATS,
  tall_flame: FLAME_BEATS,
  cloaked: CLOAK_BEATS,
  out_of_rift: OUT_BEATS,
  prints: [[0, "heatHiss"], [900, "fireWhoosh"], [1250, "snarl"]],
  streak: [...PASSES.map((at) => [at, "rushBy"] as const), ...RIPS.map((at) => [at, "clawRip"] as const), [ROARS, "roar"] as const].sort((a, b) => a[0] - b[0]),
  chain: [[60, "chainRattle"], [CHAIN_LANDS, "deploy"]],
  crate: [[CRATE_LANDS, "slam"]],
  scrap: [[SCRAP_LANDS, "anvil"], [SCRAP_STIRS, "summon"]],
  core: [[CORE_IN.from, "summon"], ...PARTS.filter((p, i) => i !== 1).map((p) => [p.to, "anvil"] as const)],
  beam: [[BEAM_FULL, "summon"]],
  smoke: [[WRAITH_UP, "summon"]],
  pray: [[0, "deploy"], [SUN_LIT, "summon"]],
  halves: [[0, "deploy"], [TOUCH, "summon"], [BLOOMS, "shieldGong"]],
  arrows: [[ARROW_HITS[0], "slam"], [ARROW_HITS[1], "slam"], [ARROW_HITS[2], "fireBoom"], [WARDEN_UP, "shieldGong"]],
  storm: [[DOORS, "slam"]],
  wail: [[0, "summon"], [WAILS, "arcaneWarp"]],
  glide: [[GLIDE_LANDS, "slam"]],
  plunge: [[PLUNGED, "slam"], [HALO_LIT, "summon"]],
  descend: [[500, "summon"], [TOUCHES, "shieldGong"], [HALO_CRACKS, "frostShatter"], [BEATS_WINGS, "fireBoom"]],
  rooftop: [[DROPPED, "deploy"]],
  rope: [[LETS_GO, "deploy"]],
  kick: [[THUMP, "slam"], [KICKED, "slam"]],
  behind: [[0, "deploy"], [GUARD_DOWN, "deploy"], [BLADES_LIT, "sword"]],
  retinue: [[0, "deploy"], [KING_STABS, "anvil"], [KING_OUT, "slam"], [KING_LAUGHS, "roar"]],
  melt: [[0, "fireBoom"], [MELT_TEARS, "slam"], [MELT_OUT, "slam"], [MELT_ROARS, "roar"]],
};

/** What a boss's big move sounds like, by the tick of it. Where it strikes there is
 *  a vfx, and that has its own (LANDS_LIKE). */
const MOVE_BEATS: Record<Exclude<BossMoveId, RareMoveId>, MoveBeats> = {
  belly_flop: [[0, "roar"], [22, "leap"]],
  feast: [[0, "slimeSquish"], [40, "leap"], [49, "chomp"], [53, "chomp"], [57, "gulp"]],
  bursting: [[0, "swell"]],
  hook_and_drag: [[1, "chainWhirl"], [19, "chainRattle"], [25, "hookBite"]],
  fresh_parts: [[3, "threads"], [20, "threads"], [35, "ripOff"], [48, "chomp"], [60, "roar"]],
  comes_apart: [[2, "fallApart"], [8, "slam"], [28, "threads"]],
  gets_up: [[0, "threads"], [14, "ripOff"], [28, "roar"]],
  // (The bite and the shakes come when they come: see jawBeat.)
  in_his_jaws: [[0, "snarl"], [JAWS_SPRINGS, "leap"]],
  root_cage: [[0, "woodGroan"], [10, "deploy"], [11, "rootsCreep"], [CAGE_SHUTS, "rootsShoot"]],
  saplings: [[0, "woodGroan"], [8, "rootsCreep"], [SOW_BURSTS, "sprouting"]],
  forest: [[0, "woodGroan"], [6, "roar"]],
  rune_slam: [[2, "runesLight"], [SLAM_FALLS, "slam"], [SLAM_FALLS + 1, "runesBlast"]],
  plate_breaks: [[0, "plateCracks"], [PLATE_BURSTS, "plateBursts"]],
  reforge: [[0, "piecesCalled"], [CALL_LIFTS, "rushBy"], [CALL_HOME, "plateMended"]],
  furnace_breath: [[2, "grateGlows"], [BREATH_BLOWS, "fireRoars"], [BREATH_ENDS, "grateShuts"]],
  // (He pounds it; then it opens.)
  molten_floor: [[2, "ventsCrack"], [VENTS_OPEN, "slam"], [VENTS_OPEN + 1, "lavaSpouts"]],
  // (How hot he is, and what cools him, is heard as it happens: see the big moves.)
  meltdown: [[0, "roar"]],
  boils_over: [[BLAST_AT, "meltBlows"], [BLAST_AT + 34, "steamOut"]],
  cools_off: [[0, "steamOut"]],
  // (Each arrow is heard three ticks before it is down.)
  three_arrows: [[1, "lightDrawn"], [ARROWS_LEAVE, "lightLoosed"], ...[0, 1, 2].map((i) => [ARROW_LANDS + ARROW_EVERY * i - 3, "arrowFalls"] as const)],
  // (The halves are heard as they light and burn: see the floor in two halves.)
  eclipse: [[1, "sunRises"], [SKY_SPLITS, "floorParts"]],
  two_wardens: [[1, "himParts"], [HALVES_PART, "himInTwo"]],
  last_light: [[LIGHT_LEAVES, "lightFlows"], [LIGHT_ARRIVES, "bothInOne"]],
  judgement: [[2, "beamCalled"], [BEAM_STOPS, "beamStops"], [PILLAR_STRIKES, "goldenPillar"]],
  // (How full the ring is, and how cracked, is heard as it happens: see the big moves.)
  prayer: [[2, "prayerBegins"], [PRAYER_HEARD, "prayerHeard"]],
  prayer_breaks: [[0, "prayerBreaks"]],
  choir: [[2, "choirCalled"], [CHOIR_CALLS, "gravesOpen"]],
  last_flight: [
    [WINGS_BEAT, "takesWing"],
    [ALOFT, "laneLights"],
    ...Array.from({ length: LANE_COUNT }, (_, i) => [[flownAt(i), "fireLane"], ...(i < LANE_COUNT - 1 ? [[flownAt(i) + 2, "laneLights"]] : [])] as [number, SfxKey][]).flat(),
    [OVER_MIDDLE - 1, "divesDown"],
    [CRASHES, "slam"],
    [CRASHES + 1, "angelFalls"],
  ],
  fan_of_knives: [[LINES_LIT, "knivesDrawn"], [KNIVES_FLY, "knivesFly"], [KNIVES_FLY + KNIFE_FLIGHT, "knivesStick"]],
  call_guards: [[WHISTLES - 2, "kingWhistles"]],
  drinks: [[SHOVES, "slam"], [12, "corkPops"], ...Array.from({ length: GULPS }, (_, i) => [FIRST_GULP + GULP_EVERY * i, "gulp"] as const)],
  bottle_drops: [[0, "bottleKnocked"], [1, "kingGrunts"], [9, "bottleBreaks"]],
  // (What the price does, and whoever he holds, is heard as it happens.)
  price: [[4, "coinTick"], [BAG_THROWN, "bagThrown"], [BAG_LANDS, "goldLands"], [BAG_LANDS + 3, "kingLaughs"]],
  hostage: [[1, "snarl"], [GRABS, "rushBy"]],
  whisper: [[4, "whispered"], [WHISPERS, "curse"]],
  brand: [[2, "brandLit"], [BRANDS + 4, "brandLands"]],
  calls_hounds: [[2, "heatRises"], [CALLS, "roar"]],
  calls_imps: [[2, "heatRises"], [CALLS, "roar"]],
  calls_fiend: [[2, "heatRises"], [CALLS, "roar"]],
  carry_off: [[1, "fiendCries"], [DIVES, "rushBy"], [DIVES + DIVE_TICKS, "hookBite"], [DIVES + DIVE_TICKS + 5, "takesWing"]],
  // (Each squeeze, and what he is told, is heard as it happens.)
  arm_sweep: [[1, "chainRattle"], [SWEEP_LIES - 2, "handSlams"], [SWEEP_LIES + 14, "giantHauls"], [SWEEP_GOES, "armDrags"]],
  crushing_fist: [[1, "chainRattle"], [FIST_HANGS, "rushBy"], [FIST_SHUTS, "fistShuts"]],
  the_deal: [[2, "giantHauls"], [DEAL_ASKS, "offers"]],
  calls_crawlers: [[2, "heatRises"], [GIANT_CALLS, "giantRoars"]],
  calls_souls: [[2, "heatRises"], [GIANT_CALLS, "giantRoars"]],
  calls_brute: [[2, "heatRises"], [GIANT_CALLS, "giantRoars"]],
  calls_spitters: [[2, "heatRises"], [GIANT_CALLS, "giantRoars"]],
  // The Fallen Prince's court.
  blood_heal: [[2, "whispered"], [HEAL_BEGINS, "heal"], [HEAL_BEGINS + 14, "heal"]],
  bomb_throw: [[1, "fuseLit"], [BOMB_LEAVES, "bagThrown"], [BOMB_LANDS, "fireBoom"]],
  jester_hops: [[1, "jesterLaughs"], [6, "fireWhoosh"], [HOP_THERE, "fireWhoosh"], [HOP_STANDS - 2, "jesterLaughs"]],
  holds_feet: [[0, "ankleHeld"]],
  soul_dive: [[0, "soulScreams"], [SCREAMS, "rushBy"]],
  into_the_dark: [[0, "snarl"], [DARK_GOES, "rushBy"], ...LANES.flatMap((at) => [[at + 2, "snarl"], [at + LANE_LIT, "rushBy"], [at + LANE_LIT + 2, "clawRip"]] as const)],
  too_fast: [[2, "roar"], [FAST_GOES, "rushBy"], ...Array.from({ length: FAST_PASSES }, (_, i) => [[passAt(i), "rushBy"], [passAt(i) + 2, "clawRip"]] as const).flat(), [FAST_SKIDS + 2, "clawRip"], [FAST_HALTS + 2, "roar"]],
};
const LANDS_LIKE: Partial<Record<VfxLook, SfxKey>> = { belly_flop: "slimeSquish", boss_burst: "splatter", last_stand: "roar", ground_breaker: "floorBreaks" };

/** In the Dire Alpha's teeth: the bite is 1, every shake after it one more. */
const jawBeat = (mv: BossMove): number => (mv.caughtAt === undefined || mv.over ? 0 : 1 + Math.floor((mv.t - mv.caughtAt) / SHAKE_EVERY));

/** The Bandit King with somebody in his arm: caught is 1, then the blade, five times,
 *  closer and closer together; let go is 9. */
const NEARER = [0.3, 0.55, 0.74, 0.87, 0.96];
const holdBeat = (mv: BossMove): number =>
  mv.id !== "hostage" || mv.caughtAt === undefined ? 0 : mv.over ? 9 : 1 + NEARER.filter((p) => mv.t - mv.caughtAt! >= p * HOLDS).length;

/** The brambles: odd while the floor they will take is lit, even once they have it. */
const brambleBeat = (b: Brambles): number => {
  const { step, lit } = brambleStep(b);
  return step * 2 + (lit ? 1 : 0);
};

/** One of the choir: a verse every two seconds, till the floor takes it back. */
const songBeat = (t: number): number => (t < SINGS_AT ? 0 : t >= SONG_ENDS ? 99 : 1 + Math.floor((t - SINGS_AT) / secToTicks(2)));

/** Currently a harmless sheep (mirrors the renderer's polymorph check). */
const sheeped = (u: Unit): boolean =>
  u.effects?.some((e) => e.type === "polymorph") ?? false;

// ---------------------------------------------------------------------------
// Playback with throttling
// ---------------------------------------------------------------------------

/** Per-key minimum gap (ms) so a 4v4 brawl stays crunchy, not white noise. */
const MIN_GAP_MS: Partial<Record<SfxKey, number>> = {
  heal: 450, sword: 90, dagger: 90, slam: 120, bow: 70, bolt: 80,
  death: 120, deploy: 100, zap: 140, thunderRolls: 900, skyBolt: 160, snowGust: 500, hymnSings: 500, poisonDeep: 400, prayerShield: 200, slipsAway: 150, washedOff: 250, shadowRoars: 300, fireBoom: 150, frostShatter: 140,
  slimeSquish: 120, shieldGong: 200,
  uiTap: 50, uiOpen: 120, uiClose: 120, uiSelect: 50, uiConfirm: 150,
  uiDeny: 200, uiEquip: 120, uiUnequip: 120, deckAdd: 80, deckRemove: 80,
  deckShuffle: 250, compendiumReveal: 200,
  bookOpen: 400, pageFlip: 150, bookClose: 300, chainRattle: 350,
  countTick: 300, countGo: 500, waveHorn: 1000, bossAlarm: 1000,
  boonChime: 400, boonPick: 300, retireBank: 500,
  coinTick: 40, unlockFanfare: 800, questSting: 800, chestShine: 300,
  coinShower: 500,
  grubbinsGreet: 300, grubbinsHappy: 300, grubbinsSad: 300, grubbinsNeutral: 300,
  smithGreet: 300, smithHappy: 300, smithGruff: 300, quench: 250, bellows: 400, forgeFail: 250, forgeBreak: 200,
  hitSoft: 140, hitBig: 260, heatHiss: 260, heatRises: 700,
  mapRustle: 600, torchCrackle: 900, mapWhisper: 700,
};
const DEFAULT_GAP_MS = 60;
/** Ticks from gust to gust of a Blizzard, and from chord to chord of the Great Hymn; the chords, the last one first. */
const GUST = 25;
const HYMN_BEAT = 20;
const HYMN = [1.5, 1.5, 1.335, 1.122, 1.189, 1] as const;
const MAX_PER_OBSERVE = 6;

const lastPlayed = new Map<SfxKey, number>();

/** Fire one sound (rate-adjusted), honoring mute + throttles. */
export function playSfx(key: SfxKey, rate = 1): void {
  installAudioUnlockListener();
  if (!isAudioUnlocked() || getSettings().muted) return;
  if (!ensureBus()) return;
  const now = performance.now();
  const last = lastPlayed.get(key) ?? -Infinity;
  if (now - last < (MIN_GAP_MS[key] ?? DEFAULT_GAP_MS)) return;
  lastPlayed.set(key, now);
  dryOnly = DRY_KEYS.has(key);
  SOUNDS[key](rate);
  dryOnly = false;
}

/** The same sound through a wall: its edge gone, quieter, and with the hall behind it. */
export function playMuffled(key: SfxKey, rate = 1): void {
  if (!isAudioUnlocked() || getSettings().muted) return;
  const ctx = ensureBus();
  if (!ctx) return;
  if (!gate) {
    gate = ctx.createBiquadFilter();
    gate.type = "lowpass";
    gate.frequency.value = 620;
    const quiet = ctx.createGain();
    quiet.gain.value = 0.7;
    gate.connect(quiet);
    quiet.connect(out!);
    quiet.connect(echoSend!);
  }
  muffler = gate;
  SOUNDS[key](rate);
  muffler = null;
}

// ---------------------------------------------------------------------------
// SfxObserver — turns snapshot diffs into sounds
// ---------------------------------------------------------------------------

interface UnitMemo {
  state: Unit["state"];
  casting: boolean;
  sheeped: boolean;
  cooldown: number;
  /** It has walked since its last swing was heard: the next one is. */
  owed: boolean;
}

/** Damage at/above this reads as a "big hit" (hitBig). Tunable — calibrated
 *  against mid-floor numbers; late-floor sweeps may want it higher. */
const BIG_HIT_DMG = 35;
/** Shared gate across hitSoft+hitBig so the layer stays a texture. */
const HIT_FAMILY_GAP_MS = 140;

/** The Fallen King's end, in seconds since his last blow: the floor goes from under him, and he holds on (engine/KingClings). */
const KING_FALLS: readonly (readonly [number, SfxKey])[] = [
  [KNEELS, "ventsCrack"], [GIVES + SLIPS, "edgeBreaks"], [GIVES, "floorGives"], [GIVES + 0.04, "kingFalls"], [GIVES + LEFT_HAND, "kingGrabs"], [GIVES + RIGHT_HAND, "kingGrabs"],
  [GIVES + RIGHT_HAND + 0.3, "kingStrains"], [GIVES + STONE_BREAKS, "edgeBreaks"], [GIVES + CATCHES, "kingGrabs"], [GIVES + CLAWS, "kingClaws"], [GIVES + HE_LETS_GO, "kingLetsGo"],
  [GIVES + HE_LANDS, "kingLands"],
];
/** Where he comes back from it, the last of his chain breaks down there, in the quiet before his first hand. */
const LAST_LINK = GIVES + HE_LANDS + 0.8;

export class SfxObserver {
  private baselined = false;
  private units = new Map<string, UnitMemo>();
  /** How many of its sounds each arrival has made. */
  private entrances = new Map<string, number>();
  /** The big move each boss is in, how far, and how many of its sounds are out. */
  private moves = new Map<string, { id: BossMoveId; t: number; done: number; shakes: number; heat: number; hitAt: number | undefined; full: number; cracks: number; held: number }>();
  /** How often each cage has drawn tight, and how far each boss's brambles are. */
  private grown = new Map<string, number>();
  /** How far each eclipse was when it was last heard. */
  private skies = new Map<string, number>();
  /** What each ward was up against when it was last heard. */
  private wards = new Map<string, string>();
  /** Who has the Bandit King's price on their head. */
  private priced = new Map<string, string>();
  /** Seraphiel, guarded: how lately a blow has slid off him. */
  private told = new Map<string, number>();
  /** When the Fallen King's mark last went off. */
  private burned = new Map<string, number>();
  /** What has happened in the middle of the rares' moves. */
  private rares = new Map<string, Map<string, number>>();
  private projectiles = new Set<string>();
  private vfx = new Set<string>();
  private texts = new Set<string>();
  private traps = new Set<string>();
  private tugged = new Map<string, number>();
  private leaping = new Set<string>();
  private readonly stoops = new Map<string, { left: number }>();
  private readonly storms = new Map<string, number>();
  private readonly clouds = new Set<string>();
  private readonly grounds = new Set<string>();
  private readonly sunk = new Set<string>();
  private readonly gassed = new Set<string>();
  private readonly steeped = new Set<string>();
  private readonly ashes = new Set<string>();
  private readonly gusts = new Map<string, number>();
  private readonly hymns = new Map<string, number>();
  private readonly axes = new Map<string, boolean>();
  private readonly aloft = new Set<string>();
  private readonly climbs = new Map<string, number>();
  /** How much of the Fallen King's fall has been heard (KING_FALLS); null as long as he stands. */
  private kingFell: number | null = null;
  private unchained = false;
  private banner: string | null = null;
  private lastHitMs = -Infinity;

  observe(snap: BattleSnapshot): void {
    const first = !this.baselined;
    this.baselined = true;
    let budget = first ? 0 : MAX_PER_OBSERVE;
    const play = (key: SfxKey, rate = 1) => {
      if (budget <= 0) return;
      budget--;
      playSfx(key, rate);
    };

    const byUid = new Map<string, Unit>();
    for (const u of snap.units) byUid.set(u.uid, u);

    if (this.kingFell !== null) {
      // (He may hang on the edge for as long as he talks.)
      const king = snap.units.find((u) => u.defId === "demon_king");
      const t = king ? kingDownFor(king, clock()) : Infinity;
      for (; Number.isFinite(t) && this.kingFell < KING_FALLS.length && t >= KING_FALLS[this.kingFell][0]; this.kingFell++)
        // (What is long past, on a screen that has just come back, is over.)
        if (t - KING_FALLS[this.kingFell][0] < 0.5) playSfx(KING_FALLS[this.kingFell][1]);
      if (king && king.bossTier !== "normal" && Number.isFinite(t) && t >= LAST_LINK && !this.unchained) {
        this.unchained = true;
        if (t - LAST_LINK < 0.5) playSfx("chainBreaks");
      }
    }

    // --- units: deploys/summons, deaths, melee swings, cast wind-ups ------
    for (const u of snap.units) {
      const memo = this.units.get(u.uid);
      const r = rateFor(u.defId);
      if (!memo) {
        if (!first && u.state !== "dead") {
          if (ROARS_ON_SPAWN.has(u.defId)) play("roar", r);
          else if (u.entered || u.growth || u.warden?.half) {
            // Voiced when its entrance began, or by the move that grew it (below).
          }
          else if (snap.phase === "battle" && SUMMONED.has(u.defId)) play(CALLED_SOUND[u.defId] ?? "summon", r);
          else play("deploy", r);
        }
      } else {
        if (u.state === "dead" && memo.state !== "dead") {
          if (u.defId === "demon_king" && !first) this.kingFell = 0;
          if (u.defId === "demon_giant" && !first) window.setTimeout(() => playSfx("skullRolls"), SKULL_AT * 1000);
          // (Nobody cut it down: it goes back where it came from.)
          // The pieces of a plate go home without a sound of their own.
          // (And the choir has been heard going down already.)
          // (A shadow whose time is up was heard as it began to sink.)
          if (!u.eaten || (u.growth?.kind !== "plate" && u.growth?.kind !== "singer" && u.defId !== DEMON)) play(u.eaten && u.growth?.kind === "cage" ? "rootsCreep" : DEATH_SOUND[demonOf(u.defId)] ?? "death", r);
        }
        // Melee swing: the first blow of a short-range unit that has come walking
        // (ranged/caster attacks are voiced by their projectile instead).
        if (u.attackCooldown > memo.cooldown && memo.owed && u.range <= 60 && u.state !== "dead") {
          play(MELEE_SOUND[demonOf(u.defId)] ?? "sword", r);
        }
        const casting = u.castTicks > 0 && !u.bossMove;
        if (casting && !memo.casting) {
          play(CAST_SOUND[u.raised?.casts ?? ""] ?? CAST_SOUND[u.defId] ?? "arcaneWarp", r);
        }
        // Polymorph landing: the effect appearing on the VICTIM voices the
        // sheep-poof, pitched by the victim's rate (an Ogre baas deeper).
        if (sheeped(u) && !memo.sheeped) {
          play("polymorph", r);
        }
      }
      this.units.set(u.uid, {
        state: u.state,
        casting: u.castTicks > 0 && !u.bossMove,
        sheeped: sheeped(u),
        cooldown: u.attackCooldown,
        owed: u.animState !== "attacking" || (!!memo?.owed && u.attackCooldown <= memo.cooldown),
      });
    }

    // --- an Archer's falcon ------
    for (const u of snap.units) {
      const down = u.state === "dead" ? undefined : u.raised?.dive;
      const was = this.stoops.get(u.uid);
      if (down && !was) play("falconCries");
      // (Whoever fell before it was there: nothing to hear.)
      else if (was && !down && was.left <= 4) play("falconStrikes");
      if (down) this.stoops.set(u.uid, { left: down.left });
      else this.stoops.delete(u.uid);
    }

    // --- an Electric Mage's thundercloud ------
    for (const u of snap.units) {
      if (u.raised?.patch?.kind !== "thundercloud") this.clouds.delete(u.uid);
      else if (!this.clouds.has(u.uid)) {
        this.clouds.add(u.uid);
        play("thunderRolls");
      }
    }

    // --- a Trickster's shadow sinks, a Holy Knight's ground ------
    for (const u of snap.units) {
      if (u.defId === DEMON && u.state !== "dead" && u.recloakTimer <= secToTicks(DEMON_FALL_SEC) && !this.sunk.has(u.uid)) {
        this.sunk.add(u.uid);
        play("shadowSinks");
      }
      if (u.raised?.patch?.kind !== "holy_ground") this.grounds.delete(u.uid);
      else if (!this.grounds.has(u.uid)) {
        this.grounds.add(u.uid);
        play("groundHallowed");
      }
    }

    // --- a Rogue's flask breaks, a wound is full of its poison ------
    for (const u of snap.units) {
      if (u.raised?.patch?.kind !== "toxic_cloud") this.gassed.delete(u.uid);
      else if (!this.gassed.has(u.uid)) {
        this.gassed.add(u.uid);
        play("gasSpreads");
      }
      if (u.state === "dead" || !u.effects.some((e) => (e.piles ?? 0) >= MOST_PILES)) this.steeped.delete(u.uid);
      else if (!this.steeped.has(u.uid)) {
        this.steeped.add(u.uid);
        play("poisonDeep");
      }
    }

    // --- a Fire Mage burnt down, a Blizzard, a Hymn ------
    for (const u of snap.units) {
      if (u.raised?.ashes === undefined) this.ashes.delete(u.uid);
      else if (!this.ashes.has(u.uid)) {
        this.ashes.add(u.uid);
        play("burnsDown");
      }
      // (One gust after the other, as long as it blows.)
      const snow = u.raised?.patch?.kind === "blizzard" ? Math.ceil(u.raised.patch.left / GUST) : 0;
      if (snow && snow !== this.gusts.get(u.uid)) play("snowGust");
      if (snow) this.gusts.set(u.uid, snow);
      else this.gusts.delete(u.uid);
      // (A chord a second, each its own; whoever is stunned out of it falls silent.)
      const verse = u.state !== "dead" && u.raised?.hymn ? Math.ceil(u.raised.hymn / HYMN_BEAT) : 0;
      if (verse && verse !== this.hymns.get(u.uid)) play("hymnSings", HYMN[verse % HYMN.length]);
      if (verse) this.hymns.set(u.uid, verse);
      else this.hymns.delete(u.uid);
    }

    // --- the rift a Warlock opens, and what climbs out of it ------
    for (const u of snap.units) {
      const was = this.climbs.get(u.uid);
      const opens = u.state !== "dead" && !!u.raised?.gate && u.castTicks > 0;
      const beats = OUT_OF_THE_RIFT[u.defId] ?? [];
      const beat = opens ? 0 : u.climbs && u.state !== "dead" ? beats.filter(([at]) => climbTicks(u.defId) - u.climbs! >= at).length : -1;
      if (beat < 0) this.climbs.delete(u.uid);
      else {
        if (opens && was === undefined) play("fireWhoosh");
        else if (!opens && beat > (was ?? 0)) play(beats[beat - 1][1], 1);
        this.climbs.set(u.uid, beat);
      }
    }

    // --- a Warrior's Bladestorm ------
    for (const u of snap.units) {
      const left = u.state === "dead" || snap.phase !== "battle" ? undefined : u.raised?.storm?.left;
      const was = this.storms.get(u.uid);
      if (left === undefined) this.storms.delete(u.uid);
      else {
        if (was === undefined) play("stormRises");
        else if (Math.floor(left / TURN_TICKS) < Math.floor(was / TURN_TICKS)) play("stormTurns");
        this.storms.set(u.uid, left);
      }
    }

    // --- the Orc's axe of light: lifted, and down ------
    for (const u of snap.units) {
      const axe = u.state === "dead" || snap.phase !== "battle" ? undefined : u.raised?.axe;
      if (!axe) this.axes.delete(u.uid);
      else {
        const down = axe.left > 0;
        if (this.axes.get(u.uid) !== down) play(down ? "axeFalls" : "axeRises");
        this.axes.set(u.uid, down);
      }
    }

    // --- the Ogre leaves the floor ------
    for (const u of snap.units) {
      const up = u.state !== "dead" && !!u.raised?.leap && unstoppable(u);
      if (up && !this.aloft.has(u.uid)) play("leap");
      if (up) this.aloft.add(u.uid);
      else this.aloft.delete(u.uid);
    }

    // --- the player's taps (engine/Taps) ------
    for (const u of snap.units) {
      const was = this.tugged.get(u.uid) ?? 0;
      const taps = u.struggle?.taps ?? 0;
      const leaps = !!u.thrown?.leap;
      if (leaps && !this.leaping.has(u.uid)) play(was > 0 ? "pullsFree" : "springs");
      else if (taps > was) play("tugs", 0.9 + taps * 0.07);
      this.tugged.set(u.uid, taps);
      if (leaps) this.leaping.add(u.uid);
      else this.leaping.delete(u.uid);
    }

    // --- what a boss has grown ------------------------------------------------
    for (const u of snap.units) {
      if (u.state === "dead") continue;
      const beat = u.brambles ? brambleBeat(u.brambles) : u.growth?.kind === "cage" ? Math.floor(u.growth.t / SQUEEZE_EVERY) : u.growth?.kind === "singer" ? songBeat(u.growth.t) : 0;
      const was = this.grown.get(u.uid) ?? 0;
      if (beat <= was) continue;
      this.grown.set(u.uid, beat);
      if (u.growth?.kind === "singer") {
        // (The two of them a third apart.)
        if (!first) play(beat === 99 ? "gravesOpen" : "deadSong", beat === 99 ? 0.85 : u.pos.x < (byUid.get(u.growth.by)?.pos.x ?? 0) ? 0.84 : 1);
        continue;
      }
      if (!first) play(!u.brambles ? "cageTight" : beat % 2 ? "rootsCreep" : "brambles");
    }

    // --- a ward that has turned -----------------------------------------------
    for (const u of snap.units) {
      if (!u.ward || u.ward.t < 0 || this.wards.get(u.uid) === u.ward.against) continue;
      this.wards.set(u.uid, u.ward.against);
      if (!first && u.state !== "dead") play("wardTurns", u.ward.against === "magic" ? 1 : 0.8);
    }

    // --- what does not get through to Seraphiel ---------------------------------
    for (const u of snap.units) {
      if (!u.seraph) continue;
      if (!first && u.seraph.told > (this.told.get(u.uid) ?? 0)) play("nothingBites");
      this.told.set(u.uid, u.seraph.told);
    }

    // --- the Bandit King's price ------------------------------------------------
    for (const u of snap.units) {
      if (!u.king) continue;
      const on = u.state === "dead" ? undefined : u.king.bounty?.uid;
      const was = this.priced.get(u.uid);
      if (on === was) continue;
      if (on) this.priced.set(u.uid, on);
      else this.priced.delete(u.uid);
      if (!first) play(on ? "posterUp" : "posterTorn");
    }

    // --- the Fallen King's mark; and his fall ------------------------------------
    for (const u of snap.units) {
      if (!u.demon) continue;
      const at = u.demon.burst?.tick ?? -1;
      if (at > (this.burned.get(u.uid) ?? -1) && !first) play("brandBlows");
      this.burned.set(u.uid, at);
    }

    // --- the floor in two halves ----------------------------------------------
    for (const u of snap.units) {
      const now = u.warden?.sky && u.state !== "dead" ? eclipseNow(u.warden.sky) : null;
      const beat = now ? now.turn * 2 + (now.burning ? 2 : 1) : 0;
      const was = this.skies.get(u.uid) ?? 0;
      this.skies.set(u.uid, beat);
      if (beat > was && !first) play(now!.burning ? "halfBurns" : "halfLights", now!.side === "left" ? 1.12 : 0.84);
    }

    // --- what happens in the middle of a rare's -------------------------------
    for (const u of snap.units) {
      if (!u.rare) continue;
      const was = this.rares.get(u.uid);
      const now = rareHeard(u);
      this.rares.set(u.uid, new Map(now.map(([what, n]) => [what, n])));
      if (was && !first) for (const [what, n, sound, pitch] of now) if (n > (was.get(what) ?? 0)) play(sound, pitch);
    }

    // --- bosses' big moves --------------------------------------------------
    for (const u of snap.units) {
      const mv = u.state === "dead" ? undefined : u.bossMove;
      if (!mv) {
        this.moves.delete(u.uid);
        continue;
      }
      let m = this.moves.get(u.uid);
      if (!m || m.id !== mv.id || mv.t < m.t) this.moves.set(u.uid, (m = { id: mv.id, t: 0, done: 0, shakes: 0, heat: 0, hitAt: undefined, full: 0, cracks: 0, held: 0 }));
      const shakes = jawBeat(mv);
      if (shakes > m.shakes) play((m.shakes = shakes) === 1 ? "chomp" : "worry", rateFor(u.defId));
      const heat = mv.heat === undefined || mv.t < HEAT_RISES ? 0 : Math.ceil(mv.heat * 5);
      if (heat > m.heat) play("heatRises", 0.8 + heat * 0.06);
      m.heat = heat;
      if (mv.hitAt !== m.hitAt && !u.rare) play("heatHiss");
      m.hitAt = mv.hitAt;
      const held = holdBeat(mv);
      if (held > m.held) play(held === 1 ? "kingSeizes" : held < 9 ? "bladeNearer" : mv.over!.how === "hurt" ? "kingGrunts" : "clawRip", held === 1 || held === 9 ? 1 : 0.86 + held * 0.06);
      m.held = held;
      if (mv.id === "drinks") {
        const spilt = Math.floor(mv.cracks! * 6);
        if (spilt > m.cracks && spilt < 6) play("bottleKnocked", 1.1 - spilt * 0.05);
        m.cracks = spilt;
      }
      if (mv.id === "prayer") {
        const full = Math.floor((6 * (mv.t - PRAYER_KNEELS)) / (PRAYER_HEARD - PRAYER_KNEELS));
        if (full > m.full && full < 6) play("prayerFills", 0.84 + full * 0.08);
        m.full = full;
        const cracks = Math.floor(mv.cracks! * 5);
        if (cracks > m.cracks && cracks < 5) play("prayerCracks", 1.1 - cracks * 0.06);
        m.cracks = cracks;
      }
      if (mv.id === "crushing_fist" && mv.preyUid && mv.t > FIST_UP && Math.floor((mv.t - FIST_SHUTS) / FIST_SQUEEZES) > Math.floor((m.t - FIST_SHUTS) / FIST_SQUEEZES)) play("squeezes", 1);
      m.t = mv.t;
      const beats = rareBeats(mv) ?? MOVE_BEATS[mv.id as Exclude<BossMoveId, RareMoveId>];
      if (m.done < beats.length && mv.t >= beats[m.done][0]) play(beats[m.done++][1], rateFor(u.defId));
    }

    // --- monsters setting off on their way in (engine/Arrivals) ------------
    for (const a of snap.arrivals ?? []) {
      const t = (a.age - (a.ticks - a.shown)) * TICK_MS;
      const beats = BEATS[a.kind] ?? (CALLED.has(a.kind) ? RISES : STEPS_IN);
      const done = this.entrances.get(a.unit.uid) ?? 0;
      if (done >= beats.length || t < beats[done][0]) continue;
      this.entrances.set(a.unit.uid, done + 1);
      if (!first) play(beats[done][1], rateFor(a.unit.defId));
    }

    // --- projectile launches ----------------------------------------------
    for (const p of snap.projectiles) {
      if (this.projectiles.has(p.id)) continue;
      this.projectiles.add(p.id);
      if (first) continue;
      const src = byUid.get(p.sourceUid);
      const defId = demonOf(src?.defId ?? "");
      play(SHOT_SOUND[defId] ?? "bolt", rateFor(defId));
    }

    // --- vfx impacts --------------------------------------------------------
    for (const v of snap.vfx) {
      if (this.vfx.has(v.id)) continue;
      this.vfx.add(v.id);
      if (first) continue;
      switch (v.kind) {
        case "slam": {
          if (v.look === "wide_swing" || v.look === "death_blow") {
            play(v.look === "wide_swing" ? "clubSweeps" : "crossedCut");
            break;
          }
          if (v.look === "spree") {
            play("slipsAway");
            play("dagger");
            break;
          }
          play("slam", v.look && LANDS_LIKE[v.look] ? 0.75 : 1);
          const wet = v.look && LANDS_LIKE[v.look];
          if (wet) play(wet);
          break;
        }
        case "pact": play("impBurns"); break;
        case "frost": play(v.look === "ice_shield" ? "iceGrows" : v.look === "warp" ? "timeWarps" : "frostShatter"); break;
        case "burn_burst": play(v.look === "rebirth" ? "flaresUp" : "fireBoom"); break;
        case "lightning": play(v.look === "sky_bolt" ? "skyBolt" : "zap"); break;
        case "shield_pop": case "oath": play(v.look === "prayer" ? "prayerShield" : v.look === "cleansed" ? "washedOff" : "shieldGong"); break;
        // (A miracle is heard once, not once for each of them.)
        case "grace": if (v.look === "mercy") play("mercy"); else if (v.uid === v.fromUid) play("miracle"); break;
        // Other "death" vfx are skipped — the unit state transition already voices them.
        case "death": if (v.look === "rehide") play("slipsAway"); break;
      }
    }

    // --- floating text: heals + the hit layer ------------------------------
    // Hits get their OWN budget (1/frame + family gate), outside play()'s
    // MAX_PER_OBSERVE pool, so a brawl's thud texture never starves deaths,
    // casts, or deploys — and vice versa.
    let hitBudget = first ? 0 : 1;
    for (const ft of snap.floatingTexts) {
      if (this.texts.has(ft.id)) continue;
      this.texts.add(ft.id);
      if (first) continue;
      if (ft.kind === "heal") {
        play("heal");
      } else {
        // damage | crit
        const now = performance.now();
        if (hitBudget > 0 && now - this.lastHitMs >= HIT_FAMILY_GAP_MS) {
          hitBudget--;
          this.lastHitMs = now;
          const amt = Number(ft.value.replace(/[^0-9]/g, "")) || 0;
          const big = ft.kind === "crit" || amt >= BIG_HIT_DMG;
          // Rate jitter is presentation-only (never touches the sim).
          playSfx(big ? "hitBig" : "hitSoft", big ? 0.9 : 1 + (Math.random() - 0.5) * 0.15);
        }
      }
    }

    // --- telegraph banners: boss/rare incoming, or a new Endless wave -------
    const b = bannerShown(snap);
    const bannerId = b ? `${b.kind}:${b.name}` : null;
    if (!first && b && bannerId !== this.banner) {
      if (b.kind === "wave") playSfx("waveHorn");
      else playSfx("bossAlarm", b.kind === "rare" ? 1.3 : 1);
    }
    this.banner = bannerId;

    // --- traps: armed / sprung ---------------------------------------------
    const nowTraps = new Set<string>();
    for (const t of snap.traps) nowTraps.add(`${t.x},${t.y},${t.team}`);
    if (!first) {
      for (const k of nowTraps) if (!this.traps.has(k)) play("trapSet");
      for (const k of this.traps) if (!nowTraps.has(k)) play("trapSnap");
    }
    this.traps = nowTraps;

    // Keep the seen-id sets from growing all match.
    if (this.projectiles.size > 600) this.prune(this.projectiles, snap.projectiles.map((p) => p.id));
    if (this.vfx.size > 600) this.prune(this.vfx, snap.vfx.map((v) => v.id));
    if (this.texts.size > 600) this.prune(this.texts, snap.floatingTexts.map((t) => t.id));
  }

  private prune(set: Set<string>, keep: string[]): void {
    set.clear();
    for (const id of keep) set.add(id);
  }
}
