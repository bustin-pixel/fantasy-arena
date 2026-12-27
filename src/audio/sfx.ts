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

import type { BattleSnapshot, BossMove, BossMoveId, Brambles, EntranceKind, Unit, VfxLook } from "@/types";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { CHAIN_LANDS, CORE_IN, CRATE_LANDS, MELT_OUT, MELT_ROARS, MELT_TEARS, PARTS, SCRAP_LANDS, SCRAP_STIRS } from "@/engine/EntranceForge";
import { ARROW_HITS, BEAM_FULL, BLOOMS, SUN_LIT, TOUCH, WARDEN_UP, WRAITH_UP } from "@/engine/EntranceSpire";
import { BEATS_WINGS, DOORS, GLIDE_LANDS, HALO_CRACKS, HALO_LIT, PLUNGED, TOUCHES, WAILS } from "@/engine/EntranceCathedral";
import { BLADES_LIT, DROPPED, GUARD_DOWN, KICKED, KING_LAUGHS, KING_OUT, KING_STABS, LETS_GO, THUMP } from "@/engine/EntranceDen";
import { LANDS } from "@/engine/EntranceVault";
import { PASSES, RIPS, ROARS } from "@/engine/EntranceStreak";
import { CAGE_SHUTS, SOW_BURSTS, SQUEEZE_EVERY } from "@/engine/kits/elderTreantBeats";
import { CALL_HOME, CALL_LIFTS, PLATE_BURSTS, SLAM_FALLS } from "@/engine/kits/runeGolemBeats";
import { BLAST_AT, BREATH_BLOWS, BREATH_ENDS, HEAT_RISES, VENTS_OPEN } from "@/engine/kits/forgeGolemBeats";
import { brambleStep } from "@/engine/Brambles";
import { DARK_GOES, FAST_GOES, FAST_HALTS, FAST_PASSES, FAST_SKIDS, JAWS_SPRINGS, LANE_LIT, LANES, passAt, SHAKE_EVERY } from "@/engine/kits/direAlphaBeats";
import { TICK_MS } from "@/utils/constants";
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

function route(g: GainNode): void {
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
  // …and in the fight: teeth bared, something shaken in them
  | "snarl" | "worry"
  // the Elder Treant: old wood, roots, and what he grows
  | "woodGroan" | "rootsCreep" | "rootsShoot" | "cageTight" | "cageBreaks" | "sprouting" | "treeFalls" | "brambles"
  // the Rune Golem: his lines of runes, his plates, his ward
  | "grateGlows" | "fireRoars" | "grateShuts" | "ventsCrack" | "lavaSpouts" | "heatRises" | "heatHiss" | "meltBlows" | "steamOut"
  | "runesLight" | "runesBlast" | "plateCracks" | "plateBursts" | "pieceBreaks" | "wardTurns" | "piecesCalled" | "plateMended"
  // Dungeon Atlas map-room ambience (noise-based — no square leads, no drones)
  | "mapRustle" | "torchCrackle" | "mapWhisper";

/** Keys that skip the dungeon-echo bus. Battle sounds (hits, horns) stay wet;
 *  everything the player clicks in menus is dry. */
const DRY_KEYS: Set<SfxKey> = new Set([
  "uiTap", "uiOpen", "uiClose", "uiSelect", "uiConfirm", "uiDeny",
  "uiEquip", "uiUnequip", "deckAdd", "deckRemove", "deckShuffle",
  "compendiumReveal", "bookOpen", "pageFlip", "bookClose", "chainRattle",
  "countTick", "countGo", "boonChime", "boonPick",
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
  // teeth bared: breath rattling in the throat, tighter and tighter
  snarl(r) { for (let i = 0; i < 15; i++) burst(r, i * 0.052, 0.045, 0.05 + i * 0.006, "bandpass", 360 + i * 26, 250 + i * 12); blip(r, 0.05, 190, 250, 0.7, "triangle", 0.05, 0.2); },
  // the head goes round with something in it
  worry(r) { burst(r, 0, 0.16, 0.2, "bandpass", 1050, 330); blip(r, 0.02, 230, 130, 0.12, "triangle", 0.16); burst(r, 0.13, 0.12, 0.12, "bandpass", 420, 900); },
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
  assassin: 1.15, rogue: 1.05, trickster: 1.2, wolf: 1.1, giant_rat: 1.4,
  skeleton: 1.25, slime: 1.0, slime_clone: 1.3, boar: 1.0, bloatling: 1.05,
  slime_knight: 0.95, slime_squire: 1.3,
  archer: 1.0, ranger: 1.05, hunter: 0.95, mystic_archer: 1.1, turret: 1.35,
  mage: 1.0, fire_mage: 0.95, ice_mage: 1.1, electric_mage: 1.15,
  arcane_mage: 1.0, necromancer: 0.8, healer: 1.1, summoner: 0.9, engineer: 1.0,
  priest: 1.15,
};

/** Melee swing sound per defId (ranged/caster attacks sound on projectile
 *  launch instead). Anything unlisted falls back to "sword". */
const MELEE_SOUND: Record<string, SfxKey> = {
  knight: "sword", warrior: "sword", holy_knight: "sword", aegis_knight: "sword",
  berserker: "sword", orc: "sword", skeleton: "sword", slime_knight: "sword",
  ogre: "slam", bloater: "slam", zombie_shambler: "slam", boar: "slam", summoner: "slam",
  assassin: "dagger", rogue: "dagger", trickster: "dagger", wolf: "dagger", giant_rat: "dagger",
  slime: "slimeSquish", slime_clone: "slimeSquish", bloatling: "slimeSquish",
};

/** Projectile-launch sound by the shooter's defId. */
const SHOT_SOUND: Record<string, SfxKey> = {
  archer: "bow", ranger: "bow", hunter: "bow", turret: "bow",
  mystic_archer: "mysticShot",
  fire_mage: "fireWhoosh",
};

/** Cast wind-up sound per defId (castTicks starting to count down). */
const CAST_SOUND: Record<string, SfxKey> = {
  necromancer: "curse", summoner: "summon", engineer: "trapSet",
};

/** Death sound overrides (default is the fading sweep). */
const DEATH_SOUND: Record<string, SfxKey> = {
  skeleton: "boneRattle", slime: "slimeSquish", slime_clone: "slimeSquish",
  bloater: "slimeSquish", bloatling: "slimeSquish",
  slime_knight: "slimeSquish", slime_squire: "slimeSquish",
  root_cage: "cageBreaks", sapling: "treeFalls", rune_plate: "pieceBreaks",
};

/** Units whose mid-battle arrival is a summon poof, not a deploy thud. */
const SUMMONED = SUMMONED_UNIT_IDS;

/** Big monsters announce themselves (Depths bosses emerging). */
const ROARS_ON_SPAWN = new Set(["bloater"]);

const rateFor = (defId: string): number => RATE[defId] ?? 1;

/** What an entrance sounds like, and when (ms into it). Whoever falls is heard
 *  when it lands, not when it sets off. */
type Beats = readonly (readonly [ms: number, sound: SfxKey])[];
const STEPS_IN: Beats = [[0, "deploy"]];
const RISES: Beats = [[0, "summon"]];
const CALLED: ReadonlySet<EntranceKind> = new Set<EntranceKind>([
  "grave", "bones", "rite", "gather", "wake", "sprout", "grow", "heart", "weave", "sparks", "portal", "shade", "images",
]);
const BEATS: Partial<Record<EntranceKind, Beats>> = {
  crash: [[LANDS, "slam"]],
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
const MOVE_BEATS: Record<BossMoveId, readonly (readonly [tick: number, sound: SfxKey])[]> = {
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
  into_the_dark: [[0, "snarl"], [DARK_GOES, "rushBy"], ...LANES.flatMap((at) => [[at + 2, "snarl"], [at + LANE_LIT, "rushBy"], [at + LANE_LIT + 2, "clawRip"]] as const)],
  too_fast: [[2, "roar"], [FAST_GOES, "rushBy"], ...Array.from({ length: FAST_PASSES }, (_, i) => [[passAt(i), "rushBy"], [passAt(i) + 2, "clawRip"]] as const).flat(), [FAST_SKIDS + 2, "clawRip"], [FAST_HALTS + 2, "roar"]],
};
const LANDS_LIKE: Partial<Record<VfxLook, SfxKey>> = { belly_flop: "slimeSquish", boss_burst: "splatter" };

/** In the Dire Alpha's teeth: the bite is 1, every shake after it one more. */
const jawBeat = (mv: BossMove): number => (mv.caughtAt === undefined || mv.over ? 0 : 1 + Math.floor((mv.t - mv.caughtAt) / SHAKE_EVERY));

/** The brambles: odd while the floor they will take is lit, even once they have it. */
const brambleBeat = (b: Brambles): number => {
  const { step, lit } = brambleStep(b);
  return step * 2 + (lit ? 1 : 0);
};

/** Currently a harmless sheep (mirrors the renderer's polymorph check). */
const sheeped = (u: Unit): boolean =>
  u.effects?.some((e) => e.type === "polymorph") ?? false;

// ---------------------------------------------------------------------------
// Playback with throttling
// ---------------------------------------------------------------------------

/** Per-key minimum gap (ms) so a 4v4 brawl stays crunchy, not white noise. */
const MIN_GAP_MS: Partial<Record<SfxKey, number>> = {
  heal: 450, sword: 90, dagger: 90, slam: 120, bow: 70, bolt: 80,
  death: 120, deploy: 100, zap: 140, fireBoom: 150, frostShatter: 140,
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

export class SfxObserver {
  private baselined = false;
  private units = new Map<string, UnitMemo>();
  /** How many of its sounds each arrival has made. */
  private entrances = new Map<string, number>();
  /** The big move each boss is in, how far, and how many of its sounds are out. */
  private moves = new Map<string, { id: BossMoveId; t: number; done: number; shakes: number; heat: number; hitAt: number | undefined }>();
  /** How often each cage has drawn tight, and how far each boss's brambles are. */
  private grown = new Map<string, number>();
  /** What each ward was up against when it was last heard. */
  private wards = new Map<string, string>();
  private projectiles = new Set<string>();
  private vfx = new Set<string>();
  private texts = new Set<string>();
  private traps = new Set<string>();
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

    // --- units: deploys/summons, deaths, melee swings, cast wind-ups ------
    for (const u of snap.units) {
      const memo = this.units.get(u.uid);
      const r = rateFor(u.defId);
      if (!memo) {
        if (!first && u.state !== "dead") {
          if (ROARS_ON_SPAWN.has(u.defId)) play("roar", r);
          else if (u.entered || u.growth) {
            // Voiced when its entrance began, or by the move that grew it (below).
          }
          else if (snap.phase === "battle" && SUMMONED.has(u.defId)) play("summon", r);
          else play("deploy", r);
        }
      } else {
        if (u.state === "dead" && memo.state !== "dead") {
          // (Nobody cut it down: it goes back where it came from.)
          // The pieces of a plate go home without a sound of their own.
          if (!u.eaten || u.growth?.kind !== "plate") play(u.eaten && u.growth?.kind === "cage" ? "rootsCreep" : DEATH_SOUND[u.defId] ?? "death", r);
        }
        // Melee swing: the first blow of a short-range unit that has come walking
        // (ranged/caster attacks are voiced by their projectile instead).
        if (u.attackCooldown > memo.cooldown && memo.owed && u.range <= 60 && u.state !== "dead") {
          play(MELEE_SOUND[u.defId] ?? "sword", r);
        }
        const casting = u.castTicks > 0 && !u.bossMove;
        if (casting && !memo.casting) {
          play(CAST_SOUND[u.defId] ?? "arcaneWarp", r);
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

    // --- what a boss has grown ------------------------------------------------
    for (const u of snap.units) {
      if (u.state === "dead") continue;
      const beat = u.brambles ? brambleBeat(u.brambles) : u.growth?.kind === "cage" ? Math.floor(u.growth.t / SQUEEZE_EVERY) : 0;
      const was = this.grown.get(u.uid) ?? 0;
      if (beat <= was) continue;
      this.grown.set(u.uid, beat);
      if (!first) play(!u.brambles ? "cageTight" : beat % 2 ? "rootsCreep" : "brambles");
    }

    // --- a ward that has turned -----------------------------------------------
    for (const u of snap.units) {
      if (!u.ward || u.ward.t < 0 || this.wards.get(u.uid) === u.ward.against) continue;
      this.wards.set(u.uid, u.ward.against);
      if (!first && u.state !== "dead") play("wardTurns", u.ward.against === "magic" ? 1 : 0.8);
    }

    // --- bosses' big moves --------------------------------------------------
    for (const u of snap.units) {
      const mv = u.state === "dead" ? undefined : u.bossMove;
      if (!mv) {
        this.moves.delete(u.uid);
        continue;
      }
      let m = this.moves.get(u.uid);
      if (!m || m.id !== mv.id || mv.t < m.t) this.moves.set(u.uid, (m = { id: mv.id, t: 0, done: 0, shakes: 0, heat: 0, hitAt: undefined }));
      const shakes = jawBeat(mv);
      if (shakes > m.shakes) play((m.shakes = shakes) === 1 ? "chomp" : "worry", rateFor(u.defId));
      const heat = mv.heat === undefined || mv.t < HEAT_RISES ? 0 : Math.ceil(mv.heat * 5);
      if (heat > m.heat) play("heatRises", 0.8 + heat * 0.06);
      m.heat = heat;
      if (mv.hitAt !== m.hitAt) play("heatHiss");
      m.hitAt = mv.hitAt;
      m.t = mv.t;
      const beats = MOVE_BEATS[mv.id];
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
      const defId = src?.defId ?? "";
      play(SHOT_SOUND[defId] ?? "bolt", rateFor(defId));
    }

    // --- vfx impacts --------------------------------------------------------
    for (const v of snap.vfx) {
      if (this.vfx.has(v.id)) continue;
      this.vfx.add(v.id);
      if (first) continue;
      switch (v.kind) {
        case "slam": {
          play("slam", v.look && LANDS_LIKE[v.look] ? 0.75 : 1);
          const wet = v.look && LANDS_LIKE[v.look];
          if (wet) play(wet);
          break;
        }
        case "frost": play("frostShatter"); break;
        case "burn_burst": play("fireBoom"); break;
        case "lightning": play("zap"); break;
        case "shield_pop": play("shieldGong"); break;
        // "death" vfx is skipped — the unit state transition already voices it.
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
    const b = snap.waveBanner;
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
