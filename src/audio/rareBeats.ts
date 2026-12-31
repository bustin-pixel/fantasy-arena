// What the big moves of the nine rares sound like (engine/kits/rares): by the tick of the
// move, and, where nobody knows beforehand when it comes, by how often it has happened.
import type { BossMove, RareMoveId, Unit } from "@/types";
import type { SfxKey } from "@/audio/sfx";
import {
  ACID_EVERY, BEAM_FIRES, BEAM_SWEEPS, CHAINS_CATCH, CLOCK_STRIKES, CRY_HEARD, DISCS_FLY, DISCS_OUT, DISCS_WAIT, FALL_LANDS, FALL_RISES, FEATHERS_FLY, FEATHERS_HOME, FEATHERS_OUT,
  FIST_BACK, FIST_FIRES, FIST_OUT, GULP_LEAPS, HANDS_GRAB, HEART_BEAT, HEART_BEATS, HEART_OPENS, HUSH_HITS, HUSH_THROWS, METEOR_APART, METEOR_FIRST, METEOR_LIT, METEORS, MOON_RISES,
  PLACES_SWAP, QUAKE_SLAMS, RAGE_ROARS, RING_RISES, RINGS_GO, RITES_HEARD, SAP_TAKES, SHADES_STAB, SMOKE_BURSTS, SOUL_FLIES, SOUL_LANDS, SPLITS, STEAM_TICKS, SWIPE_AT, THREAD_CUTS,
  ARMS_BURST, COINS_FLY, CRAWL_DROPS, CRAWL_LANDS, CRAWL_LEAPS, POP_AT, POP_HOPS, POP_LANDS, SHUT_BURSTS, SHUT_CLOSES, TONGUE_BITES, TONGUE_GOES, TONGUE_OUT, WAKE_AT, WAKE_BITES,
  WAVE_GOES, WELL_BURSTS, WELL_OPENS, WISPS_COME,
} from "@/engine/kits/rares/beats";
import {
  CALLS_AT, CROWN_LANDS, CROWN_LEAVES, DUEL_ENDS, DUEL_SHUTS, FLICKS, KNEEL_SAYS, LUNGES, LUNGE_LIT, OATH_SWORN, SACRIFICE_STABS, SHADOW_GROWS, SHADOW_STRIKES, STEPS_GO,
  TORRENT_AIMS, TORRENT_POURS,
} from "@/engine/kits/rares/princeBeats";

import {
  CUTS, CUTS_GO, CUT_EACH, RIFT_OPENS, SEAL_HELD, SHADOW_RISES, SHADOW_STABS, SHADOW_THERE, SINK_TICKS, TWO_LANDS, TWO_THROWS, WHIRL_ENDS, WHIRL_GOES,
} from "@/engine/kits/rares/handBeats";

export type MoveBeats = readonly (readonly [tick: number, sound: SfxKey])[];

const BEATS: Record<RareMoveId, MoveBeats | ((mv: BossMove) => MoveBeats)> = {
  swallow: [[0, "slimeSquish"], [GULP_LEAPS, "leap"]],
  big_bounce: ({ air }) => [[0, "slimeSquish"], [air![0], "leap"], [air![1], "slam"], [air![1] + 1, "splatter"]],
  pull_together: [[2, "swell"]],
  ring_of_dead: [[1, "boneRattle"], [RING_RISES, "gravesOpen"], [RING_RISES + 2, "chainRattle"]],
  grave_hands: [[2, "rootsCreep"], [HANDS_GRAB, "gravesOpen"], [HANDS_GRAB + 2, "boneRattle"]],
  soul_jar: [[0, "fallApart"], [SOUL_FLIES, "arcaneWarp"], [SOUL_LANDS, "bottleKnocked"]],
  soul_returns: [[0, "arcaneWarp"], [10, "boneRattle"], [22, "roar"]],
  blood_rage: [[1, "snarl"], [RAGE_ROARS - 6, "roar"]],
  quake: [[2, "snarl"], [QUAKE_SLAMS, "slam"], [QUAKE_SLAMS + 1, "meltBlows"]],
  three_swipes: [[0, "snarl"], ...SWIPE_AT.map((at) => [at, "clawRip"] as const)],
  open_heart: [[0, "woodGroan"], [HEART_OPENS, "sprouting"], ...Array.from({ length: HEART_BEATS }, (_, i) => [HEART_OPENS + HEART_BEAT * (i + 1), "heal"] as const)],
  bramble_wave: [[2, "rootsCreep"], [WAVE_GOES, "brambles"], [WAVE_GOES + 8, "rootsShoot"]],
  sapping_roots: [[0, "woodGroan"], [6, "rootsCreep"], [SAP_TAKES, "rootsShoot"]],
  call_wisps: [[2, "arcaneWarp"], [WISPS_COME, "zap"]],
  gravity_well: [[2, "arcaneWarp"], [WELL_OPENS, "curse"], [WELL_OPENS + 25, "curse"], [WELL_BURSTS, "meltBlows"]],
  time_stop: [...[5, 12, 19, 26, 33].map((at) => [at, "countTick"] as const), [CLOCK_STRIKES, "shieldGong"], [CLOCK_STRIKES + 1, "frostShatter"]],
  // (Each is heard before it is down.)
  meteor_rain: [[1, "pageFlip"], [8, "pageFlip"], ...Array.from({ length: METEORS }, (_, i) => METEOR_FIRST + METEOR_LIT + METEOR_APART * i).flatMap((at) => [[at - 3, "arrowFalls"], [at, "fireBoom"]] as const)],
  four_of_him: [[2, "arcaneWarp"], [SPLITS, "himInTwo"]],
  sweeping_beam: [[2, "beamCalled"], [BEAM_FIRES, "fireRoars"], [BEAM_FIRES + 26, "fireRoars"], [BEAM_FIRES + BEAM_SWEEPS, "grateShuts"]],
  overclock: ({ hop, air }) => [...(hop === 0 ? ([[0, "steamOut"]] as const) : []), [hop === 0 ? STEAM_TICKS : 0, "chainWhirl"], [air![0], "rushBy"]],
  overheats: [[0, "steamOut"], [18, "heatHiss"], [34, "heatHiss"]],
  rocket_fist: [[2, "grateGlows"], [FIST_FIRES, "fireWhoosh"], [FIST_FIRES + FIST_OUT + FIST_BACK, "grateShuts"]],
  sun_and_moon: [[2, "lightDrawn"], [DISCS_FLY, "lightLoosed"], [DISCS_FLY + DISCS_OUT + DISCS_WAIT, "rushBy"]],
  trading_places: [[1, "himParts"], [PLACES_SWAP, "bothInOne"]],
  dark_moon: [[1, "curse"], [MOON_RISES, "floorParts"]],
  ring_of_twilight: [[1, "lightDrawn"], [RINGS_GO, "fireLane"]],
  call_the_fallen: [[1, "choirCalled"], [CRY_HEARD, "prayerHeard"]],
  ash_feathers: [[2, "takesWing"], [FEATHERS_FLY, "knivesFly"], [FEATHERS_FLY + FEATHERS_OUT, "knivesStick"], [FEATHERS_HOME, "knivesFly"]],
  last_rites: [[2, "prayerBegins"], [RITES_HEARD, "gravesOpen"]],
  chains_of_guilt: [[2, "chainWhirl"], [CHAINS_CATCH, "hookBite"], [CHAINS_CATCH + 4, "chainRattle"]],
  the_fall: [[FALL_RISES, "takesWing"], [FALL_LANDS - 7, "divesDown"], [FALL_LANDS, "slam"], [FALL_LANDS + 1, "angelFalls"]],
  red_thread: [[2, "threads"], [Math.round(THREAD_CUTS * 0.55), "threads"], [THREAD_CUTS, "rushBy"], [THREAD_CUTS + 1, "clawRip"]],
  smoke_bomb: [[4, "bagThrown"], [SMOKE_BURSTS, "steamOut"]],
  shadow_doubles: [[1, "curse"], [SHADES_STAB, "clawRip"]],
  hush: [[2, "knivesDrawn"], [HUSH_THROWS, "rushBy"], [HUSH_HITS, "voiceStops"]],
  // The mimic: old hinges, wet teeth, and wood that groans as it stands up.
  mimic_wakes: [[WAKE_AT[1], "chestCreak"], [WAKE_AT[2], "chestOpen"], [WAKE_BITES, "chomp"], [WAKE_AT[4], "boneRattle"], [WAKE_AT[6], "woodGroan"], [WAKE_AT[8], "boneRattle"], [WAKE_AT[10], "roar"]],
  tongue_lash: (mv) => [[1, "snarl"], [TONGUE_GOES, "rushBy"], ...(mv.preyUid ? ([[TONGUE_GOES + TONGUE_OUT, "hookBite"], [TONGUE_BITES, "chomp"]] as const) : [])],
  snap_shut: [[SHUT_CLOSES - 1, "trapSnap"], [14, "boneRattle"], [30, "boneRattle"], [SHUT_BURSTS, "chomp"], [SHUT_BURSTS + 1, "chestOpen"], [SHUT_BURSTS + 14, "steamOut"]],
  coin_spit: [[2, "swell"], [COINS_FLY - 1, "goldLands"], [COINS_FLY, "knivesFly"]],
  spider_crawl: [[0, "woodGroan"], ...Array.from({ length: 6 }, (_, i) => [CRAWL_DROPS + 2 + i * 8, "boneRattle"] as const), [CRAWL_LEAPS - 8, "snarl"], [CRAWL_LEAPS, "leap"], [CRAWL_LANDS, "chomp"]],
  too_many_arms: [[1, "woodGroan"], [ARMS_BURST - 8, "threads"], [ARMS_BURST, "ripOff"], [ARMS_BURST + 2, "hookBite"]],
  // The Fallen Prince: his father's fire, and a lighter blade.
  kneel: [[2, "heatRises"], [KNEEL_SAYS, "shieldGong"], [KNEEL_SAYS + 1, "slam"]],
  fathers_shadow: [[1, "curse"], [SHADOW_GROWS, "heatRises"], [SHADOW_STRIKES - 4, "rushBy"], [SHADOW_STRIKES, "slam"], [SHADOW_STRIKES + 1, "fireBoom"]],
  duel: (mv) => [[2, "sword"], ...(mv.over && mv.t < DUEL_SHUTS ? [] : ([[DUEL_SHUTS, "fireRoars"]] as const)), ...(mv.over ? [] : LUNGES.map((n) => [n + LUNGE_LIT, "rushBy"] as const)), ...(mv.over ? [] : ([[DUEL_ENDS, "steamOut"]] as const))],
  burning_step: [[1, "heatRises"], ...STEPS_GO.map((n) => [n, "fireLane"] as const)],
  torrent: [[1, "sword"], [TORRENT_AIMS, "brandLit"], [TORRENT_POURS, "fireRoars"], [TORRENT_POURS + 14, "fireRoars"]],
  blood_oath: [[2, "whispered"], [OATH_SWORN, "curse"]],
  sacrifice: [[1, "sword"], [SACRIFICE_STABS, "clawRip"], [SACRIFICE_STABS + 3, "roar"]],
  crown_champion: [[2, "heatRises"], [CROWN_LEAVES, "fireWhoosh"], [CROWN_LANDS, "brandLands"]],
  calls_shields: [[2, "heatRises"], [CALLS_AT, "fireLane"]],
  calls_bats: [[2, "sword"], [FLICKS, "splatter"]],
  calls_jester: [[2, "heatRises"], [CALLS_AT, "fireWhoosh"]],
  // The King's Hand: thin blades, a cloak, and a chain.
  blur: [[0, "rushBy"]],
  cuts: [[1, "knivesDrawn"], ...Array.from({ length: CUTS }, (_, i) => [CUTS_GO + i * CUT_EACH, "rushBy"] as const), ...Array.from({ length: CUTS }, (_, i) => [CUTS_GO + i * CUT_EACH + 3, "dagger"] as const)].sort((a, b) => (a[0] as number) - (b[0] as number)) as unknown as MoveBeats,
  through_shadow: [[1, "whispered"], [SINK_TICKS, "voiceStops"], [SHADOW_THERE, "curse"], [SHADOW_RISES, "heatRises"], [SHADOW_STABS - 2, "rushBy"]],
  two_of_them: [[3, "chainWhirl"], [TWO_THROWS, "chainRattle"], [TWO_THROWS + 1, "fireWhoosh"], [TWO_LANDS, "hookBite"], [TWO_LANDS + 1, "chainRattle"]],
  cracked_seal: [[3, "lightDrawn"], [SEAL_HELD, "sealRise"], [RIFT_OPENS, "sealCrack"], [RIFT_OPENS + 4, "fireRoars"]],
  cloak_of_fire: [[2, "heatRises"], ...Array.from({ length: Math.ceil((WHIRL_ENDS - WHIRL_GOES) / 16) }, (_, i) => [WHIRL_GOES + i * 16, i % 2 ? "chainWhirl" : "fireRoars"] as const), [WHIRL_ENDS, "steamOut"]],
  // The goblin: gold under him, a voice not unlike his cousin's, and feet.
  goblin_pops: [[2, "coinTick"], [POP_AT[2], "coinShower"], [POP_AT[4], "grubbinsHappy"], [POP_HOPS, "leap"], [POP_LANDS, "bagThrown"]],
  goblin_runs: (mv) => [...Array.from({ length: Math.min(40, 1 + Math.floor(mv.t / 7)) }, (_, i) => [i * 7, "coinTick"] as const)],
};
const isTheirs = (id: BossMove["id"]): id is RareMoveId => id in BEATS;
/** The sounds of a rare's move, or null for a boss's. */
export function rareBeats(mv: BossMove): MoveBeats | null {
  if (!isTheirs(mv.id)) return null;
  const b = BEATS[mv.id];
  return typeof b === "function" ? b(mv) : b;
}

/** What has happened so far, `n` times: it is heard whenever there is one more. */
export type Heard = readonly [what: string, n: number, sound: SfxKey, pitch: number];
export function rareHeard(u: Unit): Heard[] {
  const mv = u.state === "dead" ? undefined : u.bossMove;
  const out: Heard[] = [["moon", u.state !== "dead" && u.rare?.moon ? 0 : 1, "voiceStops", 0.8]];
  if (!mv || !isTheirs(mv.id)) return out;
  const { id, over, t } = mv;
  if (id === "swallow" && mv.caughtAt !== undefined) {
    out.push(["shut", 1, "gulp", 0.8]);
    if (!over) out.push(["acid", Math.floor((t - mv.caughtAt) / ACID_EVERY), "heatHiss", 1.15]);
    else if (over.how !== "fed") out.push(["spat", 1, "splatter", 1]);
  }
  if (id === "pull_together") out.push(["home", mv.gain ?? 0, "gulp", 0.75 + 0.07 * (mv.gain ?? 0)]);
  if (id === "sapping_roots" && over) out.push(["loose", 1, "cageBreaks", 1.1]);
  if (id === "chains_of_guilt" && over) out.push(["loose", 1, "fallApart", 1.2]);
  if (id === "red_thread" && over) out.push(["snaps", 1, "trapSnap", 1.3]);
  if (id === "smoke_bomb") out.push(["stab", mv.struck?.length ?? 0, "clawRip", 1]);
  if (id === "cuts") out.push(["cut", (mv.hop ?? 0) * 8 + (mv.struck?.length ?? 0), "clawRip", 1.25]);
  if (id === "through_shadow") {
    out.push(["seen", mv.parried ? 1 : 0, "shieldGong", 1.3]);
    out.push(["stab", mv.struck?.length ?? 0, "clawRip", 0.85]);
    if (over) out.push(["blocked", 1, "anvil", 1.15]);
  }
  if (id === "cracked_seal" && over) out.push(["shut", 1, over.how === "hurt" ? "sealBreak" : "sealCrack", 1]);
  if (id === "duel") out.push(["cut", mv.struck?.length ?? 0, "clawRip", 0.9]);
  if (id === "overclock") out.push(["cut", mv.struck?.length ?? 0, "sword", 0.85]);
  if (id === "too_many_arms") {
    out.push(["bites", mv.struck?.length ?? 0, "chomp", 1.15]);
    if (over?.how === "hurt") out.push(["loose", 1, "roar", 1.3]);
  }
  if (id === "goblin_runs" && over) out.push(["laughs", 1, "grubbinsHappy", 1.15]);
  if (id === "rocket_fist") out.push(["hits", mv.struck?.length ?? 0, "anvil", 0.8]);
  return out;
}
