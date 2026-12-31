// ============================================================================
// EntranceFx — how a monster on its way in (engine/Arrivals) LOOKS.
//
//   north / west / east   walks in through a way of the pixel arena
//   grave                 breaks the floor open and climbs out of it
//   puddle                the Slime: puddles seep up, run together, stand up
//   squeeze               the Bloater: too fat for the gate, takes it with him
//   gather                the Abomination: comes up in pieces and puts itself on
//   bones                 the Bonecaller: old bones rise and circle, he is in them
//   rite                  the Lich: a circle burns itself into the ground, he rises
//   leap roar charge      the Wilds' beasts (engine/EntranceWilds): out of the
//   wake                  trees, rearing, skidding, and one asleep
//   streak                the Dire Alpha (engine/EntranceStreak): too fast to see
//   roll sprout grow      the Overgrowth (engine/EntranceGrove): a ball of
//   heart weave           thorns, plants that shoot up, a heart, a mat of roots
//   sparks portal shade   the Sealed Vault (engine/EntranceVault): sparks, blue
//   images crash          fire, an empty shadow, wrong Archmages, a fallen giant
//   chain crate scrap     the Deep Forge (engine/EntranceForge): let down, dropped,
//   core melt             thrown in; parts that are called; a gate that melts
//   beam smoke pray       the Eclipse Spire (engine/EntranceSpire): sunbeam, smoke
//   halves arrows         under the gate, a prayer, two halves, arrows of light
//   storm wail glide      the Fallen Cathedral (engine/EntranceCathedral): through
//   plunge descend        the doors, up through the floor, out of the sky
//   rooftop rope kick     the Rogue's Den (engine/EntranceDen): over the wall, down
//   behind retinue        a rope, a kicked gate, behind a guard, with two guards
//
// Presentation only: it reads `Arrival.age` and draws. It needs a pixel arena
// (engine/ArenaStage); without one the monsters simply drop in when they join,
// as they always did (MotionFx, SummonFx).
//
// Everything is made of the same pixels the units are: shapes are laid out in
// whole sprite pixels round a point on the ground, then drawn at the units' own
// enlargement. The Bloater's gate scene belongs to the wall instead, so that
// one is drawn at the picture's.
// ============================================================================
import type { Arrival, Unit, Vec2 } from "@/types";
import { bodyOf } from "@/assets/bodies";
import { dir8Index, getAttackFrame, getPixelFrame } from "@/assets/imageSprites";
import type { GateDir } from "@/assets/arenaArt";
import type { ArenaStage, Passing } from "@/engine/ArenaStage";
import { GATHER, GATHER_FEET, GATHER_CELL, gatherAt, boneRite, darkRite } from "@/engine/EntranceBones";
import { LOPE, LURK, PACK, cell, eyes as eyePair, furrow, gallop, leap, roar, wake } from "@/engine/EntranceWilds";
import { BOLTS, GLARES, HALTS, ROARS, ROLLS, RUNG, dashAt, drawDash, drawRip, ringing, ripsOf, roundOf, shaken, spray, stance, type Rip } from "@/engine/EntranceStreak";
import { grow, heart, rootNet, sprout, tumble, unroll, weave, type RootNet } from "@/engine/EntranceGrove";
import { crash, craterArt, craterAt, images, portal, shade, sparks } from "@/engine/EntranceVault";
import { SCRAP_LANDS, CORE_AT, CORE_IN, GateMelt, PARTS, STANDS_AT, STRIDES, THROWN, chain, core, corePart, crate, crateArt, crateOpen, goldTrail, golem, golemAt, scrap, thrown } from "@/engine/EntranceForge";
import { HALF_FROM, HALF_GAP, MET, PRAYED, PRAY_FROM, arrows, beam, half, halves, pray, smoke } from "@/engine/EntranceSpire";
import { COAL_FIRE, prints, swoop, wakes } from "@/engine/EntranceRift";
import { PRINCE_FLICKS } from "@/assets/princePoints";
import { cloaked, outOfRift } from "@/engine/EntranceHand";
import { batCloud, bloodDrop, fireWall, hellPortal, tallFlame } from "@/engine/EntrancePrince";
import { giantClimbs, lavaPool, overEdge, riftSparks, twoFists } from "@/engine/EntranceGiant";
import { fireBefore, onTheLip, overEdgeNow, part } from "@/engine/RiftFx";
import { DOORS, descend, glide, plunge, slammed, storm, wail } from "@/engine/EntranceCathedral";
import { BRUISER_WALKS, Doorway, GUARD_AHEAD, GUARD_FROM, GUARD_STOPS, KICKED, KING_AHEAD, KING_STANDS, KING_STEPS, KING_TALL, THUMP, behind, bruiserFrame, guardArt, guardAt, guardLies, guardWalk, kicked, king, kingAt, kingLooms, rooftop, ropeDown } from "@/engine/EntranceDen";
import { canvas, clamp01, css, dust, ease, grit, hash, inPixels, lit, picture, seedOf, shadow, slab, TAU, type Ctx, type Rgb } from "@/engine/EntrancePixels";

const FEET = 26;
const FIELD_WIDTH = 480;
const TICK = 50;
/** How high the far way is, in art pixels: whoever is taller has to duck. */
const LINTEL = 62;
// Earth under the floor.
/** Where the way is trees, they stir this long before anybody comes out. */
const RUSTLE = 460;
const EARTH: Rgb = [90, 68, 50];
const EARTH_DK: Rgb = [58, 42, 30];
const EARTH_LT: Rgb = [107, 86, 64];
const PIT: Rgb = [12, 9, 11];

const ENTRANCES = [
  "zombie_shambler_climb",
  "skeleton_climb",
  "skeleton_archer_climb",
  "ghoul_climb",
  "bloater_squeeze",
  "bloater_squeeze_y",
  "abomination_gather",
  "dire_wolf_e_leap",
  "dire_wolf_w_leap",
  "grizzly_s_rear",
  "razorback_s_charge",
  "razorback_e_charge",
  "razorback_w_charge",
  "dire_alpha_e_dash",
  "dire_alpha_w_dash",
  "dire_alpha_se_dash",
  "dire_alpha_sw_dash",
  "dire_alpha_s_roar",
  "apex_beast_s_wake",
  "thornbeast_s_roll",
  "thornbeast_e_roll",
  "thornbeast_w_roll",
  "spore_pod_s_sprout",
  "dryad_s_grow",
  "wildheart_s_heart",
  "elder_treant_s_weave",
  // (What he grows in the fight: engine/TreantFx.)
  "elder_treant_sapling_grow",
  "elder_treant_sapling_idle",
  "elder_treant_sapling_fall",
  "arcane_wisp_s_gather",
  "imp_s_portal",
  "cultist_s_rise",
  "rune_golem_s_crash",
  // (The pieces of his plates: engine/RuneFx.)
  "rune_plate_0_idle",
  "rune_plate_1_idle",
  "rune_plate_2_idle",
  "rune_plate_0_fly",
  "rune_plate_1_fly",
  "rune_plate_2_fly",
  "clockwork_spider_s_chain",
  "sentry_s_crate",
  "sentry_crate_open",
  "animated_armor_s_scrap",
  "ancient_automaton_parts",
  "ancient_automaton_fist",
  "ancient_automaton_s_core",
  "forge_golem_s_gate",
  "forge_golem_s_gate_in",
  "light_wisp_s_gather",
  "shadow_wraith_s_smoke",
  "eclipse_acolyte_s_pray",
  "eclipse_herald_light",
  "eclipse_herald_dark",
  "eclipse_herald_s_merge",
  "eclipse_warden_arrow",
  "eclipse_warden_s_kneel",
  "heretic_zealot_s_run",
  "heretic_zealot_e_run",
  "heretic_zealot_w_run",
  "grave_chorister_s_rise",
  "gargoyle_shadow",
  "gargoyle_s_land",
  "penitent_s_fall",
  "fallen_seraph_s_sink",
  "cutpurse_s_drop",
  "knife_thrower_s_rope",
  "den_bruiser_s_kick",
  "silencer_s_reveal",
  "den_guard_s",
  "den_guard_e",
  "den_guard_w",
  "den_guard_s_walk",
  "den_guard_n_walk",
  "den_guard_e_walk",
  "den_guard_w_walk",
  "den_guard_s_fall",
  "bandit_king_s_door",
  "bandit_king_s_door_in",
];
/** The Fallen King's and his demons': only fetched by whoever goes there (data/rift). */
/** The far end of a room of the rift: what nobody called comes from deeper down. */
const WAY_DOWN = { x: FIELD_WIDTH / 2, y: 30 };
const HEADINGS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const RIFT = ["demon_king_s_throne", "demon_king_throne", "demon_king_s_cling", "demon_king_sword_fall", "rift_imp_s_portal", "hellhound_print", "hellhound_s_enter", "hellhound_se_enter", "hellhound_sw_enter", "ash_crawler_s_enter", "lost_soul_s_enter", "lost_soul_burst", "pit_brute_s_enter", "pit_brute_hole", "lava_spitter_s_enter", "lava_spitter_pool"];
/** …and the Fallen Prince's and his court's. */
const PRINCE = ["demon_prince_s_rise", "prince_portal", "prince_portal_front", "prince_portal_fire", "prince_portal_fire_front", "blood_priestess_s_enter", "shield_bearer_s_enter", "blood_bat_s_enter", "court_jester_s_enter", "father_shadow", "flame_a", "flame_b", "flame_c", "champion_crown", "crown_flies", "crown_piece", "jester_bomb", "jester_blast"];
/** …and what the King's Hand does (engine/rareFx/hand). */
const HAND = ["hand_shadow", "hand_mark", "hand_rift", "hand_chains_back", "hand_chains", "hand_ring_back", "hand_ring_front", "seal_ninth", "seal_fly", "seal_light", "seal_in"];
/** Fetch the pictures a dungeon's entrances need before they are needed. */
export const preloadEntrances = (): void => ENTRANCES.forEach(picture);
/** Are those of these monsters here? (The Bandit King comes with his guards.) */
export const entrancesHere = (ids: readonly string[]): boolean =>
  (!ids.includes("demon_king") || RIFT.map(picture).every((p) => p !== null)) &&
  (!ids.includes("kings_hand") || HAND.map(picture).every((p) => p !== null)) &&
  (!ids.includes("demon_prince") || PRINCE.map(picture).every((p) => p !== null)) &&
  ENTRANCES.every((n) => !ids.some((id) => n.startsWith(id) || (id === "bandit_king" && n.startsWith("den_guard"))) || picture(n) !== null);

// -- broken floor -----------------------------------------------------------

const HOLE_W = 76;
const HOLE_H = 52;
/** The floor broken open, `q` 0..1 of the way: the cracks, the pit and the
 *  slabs behind it, or (`front`) only the slabs that stand before the body.
 *  `size` makes a wider hole of the same slabs, not one of bigger pixels. */
function holeArt(tone: Rgb, q: number, seed: number, front: boolean, size = 1): HTMLCanvasElement {
  const [W, H] = [2 * Math.ceil((HOLE_W / 2) * size), 2 * Math.ceil((HOLE_H / 2) * size)];
  const { cv, c } = canvas(W, H);
  c.translate(W / 2, H / 2);
  const slabs = Math.round(13 * Math.max(0.7, size));
  const px = (x: number, y: number, w = 1) => c.fillRect(Math.floor(x), Math.floor(y), w, 1);
  const r = clamp01((q - 0.4) / 0.6);
  if (!front) {
    for (let i = 0; i < 7; i++) {
      const a = (TAU * (i + 0.5 * hash(seed + i))) / 7;
      const len = (12 + 13 * hash(seed + i * 2.3)) * clamp01(q * 2) * size;
      let x = 0;
      let y = 0;
      for (let k = 0; k < len; k++) {
        const w = a + Math.sin(k * 0.9 + i * 2) * 0.7;
        x += Math.cos(w);
        y += Math.sin(w) * 0.6;
        c.fillStyle = "rgba(0,0,0,0.62)";
        px(x, y);
        if (k < len * 0.5) {
          c.fillStyle = "rgba(0,0,0,0.4)";
          px(x + 1, y);
        }
      }
    }
    if (r > 0) {
      const rx = 17 * r * size;
      const ry = 8.5 * r * size;
      for (let y = Math.floor(-ry - 1); y <= ry + 1; y++) {
        for (let x = Math.floor(-rx - 2); x <= rx + 2; x++) {
          const w = 1 + 0.1 * Math.sin(Math.atan2(y * 2, x) * 5 + seed);
          if (Math.hypot(x / rx, y / ry) / w >= 1) continue;
          const top = y < 0 ? Math.hypot(x / rx, (y + 3.2) / ry) / w : 0;
          c.fillStyle = css(top > 1 ? (top > 1.22 ? EARTH : EARTH_DK) : PIT);
          px(x, y);
        }
      }
    }
  }
  if (r <= 0) return cv;
  for (let i = 0; i < slabs; i++) {
    const a = (TAU * (i + 0.8 * hash(seed + i * 4.4))) / slabs;
    if (Math.sin(a) > 0.12 !== front) continue;
    const far = 1 + 0.34 * hash(seed + i);
    const x0 = Math.round(Math.cos(a) * 18 * r * far * size);
    const y0 = Math.round(Math.sin(a) * 9.4 * r * far * size);
    const big = hash(seed + i * 6.1);
    const w = 2.2 + 3.6 * big;
    const h = 1.4 + 2.1 * big * hash(seed + i * 2.9) + 0.5;
    const n = 3 + Math.floor(hash(seed + i * 9.2) * 3);
    const turn = hash(seed + i * 5.5) * 6.28;
    slab(c, x0, y0, w, h, n, turn, big > 0.45 ? 2 : 1, tone, seed + i * 3);
  }
  return cv;
}

/** What the floor is made of, whatever light happens to lie on it. */
function stone([r, g, b]: Rgb): Rgb {
  const grey = 0.3 * r + 0.55 * g + 0.15 * b;
  const spread = Math.max(r, g, b) - Math.min(r, g, b);
  const keep = spread > 26 ? 26 / spread : 1;
  return [r, g, b].map((v) => Math.round(grey + (v - grey) * keep)) as [number, number, number];
}

// -- the ones that climb out ------------------------------------------------

interface Climb {
  strip: string;
  /** Row of the ground in the strip's cell, ms per frame, and how far the body
   *  has come forward out of the hole in each. */
  ground: number;
  frames: number[];
  out: number[];
  /** How far in front of the hole it ends up (11 when not said: a step), how
   *  high it is off the ground in each frame, and how long the ground stirs. */
  far?: number;
  up?: number[];
  stir?: number;
}
const STEP_OUT = 11;
const CLIMBS: Record<string, Climb> = {
  zombie_shambler: {
    strip: "zombie_shambler_climb",
    ground: 67,
    frames: [190, 150, 220, 140, 150, 150, 130, 120, 110],
    out: [0, 0, 0, 0, 0, 1, 4, 8, 11],
  },
  skeleton: {
    strip: "skeleton_climb",
    ground: 69,
    frames: [190, 150, 190, 130, 130, 130, 120, 110],
    out: [0, 0, 0, 0, 0, 2, 7, 11],
  },
  // His bow comes first, and he leans on it to get out.
  skeleton_archer: {
    strip: "skeleton_archer_climb",
    ground: 69,
    frames: [200, 160, 200, 140, 140, 140, 130, 120],
    out: [0, 0, 0, 0, 0, 2, 7, 11],
  },
  // Both claws, one heave, and it leaps clear and lands on all fours.
  ghoul: {
    strip: "ghoul_climb",
    ground: 70,
    frames: [170, 130, 150, 130, 100, 110, 130, 110],
    out: [0, 0, 0, 0, 9, 21, 28, 28],
    up: [0, 0, 0, 0, 12, 13, 0, 0],
    far: 28,
    stir: 300,
  },
};
/** The ground stirs this long before the first hand comes through. */
const STIR_MS = 420;
/** An empty hole stays open a while, then the floor settles. */
const HOLE_STAY = 9;
const HOLE_FADE = 1.2;
const MAX_HOLES = 10;
/** How much of the Pit Brute's hole is still to be seen, picture by picture, as it closes. */
const SETTLES = [1, 1, 1, 0.8, 0.45, 0.6];

interface Hole {
  /** Middle of the hole, on the field. */
  p: Vec2;
  size: number;
  art: typeof holeArt;
  seed: number;
  tone: Rgb;
  key: number;
  back: HTMLCanvasElement | null;
  front: HTMLCanvasElement | null;
  /** When whoever dug it had left it; null while it is in use. */
  leftAt: number | null;
}

// -- the Slime --------------------------------------------------------------

const SLIME = { rim: [4, 31, 13], body: [15, 130, 59], low: [10, 97, 48], high: [22, 163, 74], shine: "#c4f5a6" } as const;
/** Puddles round where it will stand: across, down, size (sprite pixels). */
const PUDDLES = [
  [-86, -30, 25],
  [94, -24, 27],
  [-54, 40, 22],
  [82, 34, 22],
  [-8, -60, 20],
  [14, 54, 23],
  [2, 4, 14],
];
const SEEP = 800;
const MERGE = SEEP + 1250;
/** Its own collapse, played backwards: frame, ms. */
const STAND = [
  [7, 230],
  [4, 110],
  [3, 120],
  [2, 150],
  [1, 140],
  [0, 120],
];
const STOOD = MERGE + STAND.reduce((a, b) => a + b[1], 0);
const POOL_W = 264;
const POOL_H = 176;
const POOL_X = 128;
const POOL_Y = 92;

// -- the Bloater ------------------------------------------------------------

const SQ_CELL = 240;
const SQ_GROUND = 159;
/** The way opens first. Then: strip frame, ms (he strains at 3, 5, 6 and 8). */
const SQ_LEAD = 350;
const SQUEEZE = [
  [0, 300],
  [1, 280],
  [2, 260],
  [3, 480],
  [4, 280],
  [5, 230],
  [6, 230],
  [5, 190],
  [6, 190],
  [7, 460],
  [8, 640],
  [9, 130],
  [10, 180],
  [11, 180],
  [12, 220],
];
const sqAt = (frame: number) => {
  let t = SQ_LEAD;
  for (const [f, d] of SQUEEZE) {
    if (f === frame) return t;
    t += d;
  }
  return t;
};
const STRAINS = [sqAt(3), sqAt(5), sqAt(6), sqAt(8)];
const BURST = sqAt(9);
const LAND = sqAt(10);
const CRACKS = [
  [[-27, -36], [-38, -43], [-44, -54], [-57, -60]],
  [[27, -30], [37, -41], [50, -44], [58, -56]],
  [[-14, -55], [-18, -66], [-12, -74], [-17, -86]],
  [[17, -54], [24, -66], [21, -76], [30, -85]],
  [[-27, -14], [-37, -19], [-46, -15]],
  [[27, -12], [38, -14], [45, -22]],
];
const CRACK_AT = [STRAINS[0], STRAINS[0] + 250, STRAINS[1], STRAINS[2], STRAINS[3], STRAINS[3] + 250];
const BRICKS = [
  [-20, -56, 9, 6],
  [-4, -62, 10, 6],
  [13, -58, 9, 6],
  [-30, -44, 7, 6],
  [25, -46, 8, 6],
];
/** The scene round the gate, in art pixels: its size, and the gate's foot. */
const SC_W = 360;
const SC_H = 280;
const SC_X = 180;
const SC_Y = 160;

// ---------------------------------------------------------------------------

/** Something to draw among the bodies, by its field y. Whoever is still inside
 *  a way is drawn apart, before that way's cover. */
export interface EntranceBody {
  y: number;
  way: GateDir | null;
  draw: (ctx: Ctx) => void;
}

export interface EntranceLayers {
  /** Under every body: broken floor, puddles, rubble. */
  ground: ((ctx: Ctx) => void)[];
  bodies: EntranceBody[];
  /** The Bloater shaking the room, in art pixels. */
  shake: Vec2;
  /** How far the view is tilted up, in rows of the screen: a short window (a
   *  computer's) ends just over the gate, and a boss can be taller than that. */
  tilt: number;
}

/** The Renderer's own unit drawing, for a stand-in walking its way in. */
export type DrawStandIn = (ctx: Ctx, u: Unit, dir8: number, pass: Passing | null) => void;

export class EntranceFx {
  private holes = new Map<string, Hole>();
  private pool = canvas(POOL_W, POOL_H);
  private poolAt = -1;
  private scene: { cv: HTMLCanvasElement; c: Ctx } | null = null;
  private squeezed = new Map<number, HTMLCanvasElement>();
  /** The gate as the Bloater left it. */
  private scars: HTMLCanvasElement | null = null;
  private wall: Rgb | null = null;
  /** The floor's colour where each one comes in (reading it is not cheap). */
  private tones = new Map<string, Rgb>();
  private now = 0;
  /** The roots on the floor, while the Elder Treant comes together. */
  private nets = new Map<string, RootNet>();
  /** The far gate, once the Forge Golem has had his hands on it. */
  private melt: GateMelt | null = null;
  /** The far doorway with the Bandit King still behind it. */
  private doorway: Doorway | null = null;
  /** The Dire Alpha's claw marks, as far as he has got with them. */
  private rips = new Map<string, { list: Rip[]; tones: Rgb[]; t: number; leftAt: number; at: Vec2 }>();
  /** What the Pit Brute and the Lava Spitters came out of. */
  /** Where the Fallen Prince's portal has shut: the floor is black there for a while. */
  private scorched: { p: Vec2; at: number } | null = null;
  private closes = new Map<string, { strip: string; p: Vec2; foot: number; leftAt: number }>();
  /** Bruisers who found the gate open: nothing to kick. */
  private openFor = new Map<string, boolean>();

  constructor(private stage: ArenaStage) {}

  /** This frame's entrances. `frac` is how far the clock is into the next tick
   *  (0 while the fight is held), `k` the units' own enlargement. */
  layers(arrivals: readonly Arrival[], now: number, frac: number, k: number, drawUnit: DrawStandIn): EntranceLayers {
    const out: EntranceLayers = { ground: [], bodies: [], shake: { x: 0, y: 0 }, tilt: 0 };
    const busy = new Set<string>();
    this.now = now;
    for (const a of arrivals) {
      // Its own pictures load when first asked for: ask now, not when it joins.
      getPixelFrame(a.unit.defId, 0, "idle", 0);
      const t = (a.age - (a.ticks - a.shown) + frac) * TICK;
      if (t < 0) continue;
      const total = a.shown * TICK;
      busy.add(a.unit.uid);
      switch (a.kind) {
        case "grave":
          this.climb(out, a, t, now, k);
          break;
        case "puddle":
          this.puddle(out, a, t, k, drawUnit);
          break;
        case "squeeze":
          this.squeeze(out, a, t, now);
          break;
        case "gather":
          this.gather(out, a, t, now, k);
          break;
        case "bones":
        case "rite": {
          const feet = { x: a.unit.pos.x, y: a.unit.pos.y + FEET };
          const { under, body, over } = (a.kind === "bones" ? boneRite : darkRite)(t, seedOf(a.unit.uid));
          out.ground.push((ctx) => inPixels(ctx, feet, k, under));
          out.bodies.push({
            y: a.unit.pos.y,
            way: null,
            draw: (ctx) =>
              inPixels(ctx, feet, k, (c) => {
                body(c);
                over(c);
              }),
          });
          break;
        }
        case "leap":
        case "roar":
        case "charge":
        case "streak":
        case "wake":
        case "throne":
        case "prints":
        case "roll":
        case "sprout":
        case "grow":
        case "heart":
        case "weave":
        case "sparks":
        case "portal":
        case "shade":
        case "images":
        case "crash":
        case "chain":
        case "crate":
        case "scrap":
        case "core":
        case "melt":
        case "beam":
        case "smoke":
        case "pray":
        case "halves":
        case "arrows":
        case "storm":
        case "wail":
        case "glide":
        case "plunge":
        case "descend":
        case "rooftop":
        case "rope":
        case "kick":
        case "behind":
        case "retinue":
        case "climb":
        case "over_edge":
        case "rift_sparks":
        case "two_fists":
        case "lava_pool":
        case "hell_portal":
        case "bat_cloud":
        case "fire_wall":
        case "blood_drop":
        case "tall_flame":
        case "cloaked":
        case "out_of_rift":
          this.beast(out, a, t, total, now, k, drawUnit);
          break;
        default:
          this.walk(out, a, t, total, now, k, drawUnit);
      }
    }
    this.oldHoles(out, busy, now, k);
    this.oldRips(out, now, k);
    this.closing(out, busy, now, k);
    // The Bloater is out: the wall stays as he left it, and the way open.
    if (this.wall && !this.scars && !arrivals.some((a) => a.kind === "squeeze")) this.keepScars();
    if (this.scars) out.ground.unshift((ctx) => this.blitScene(ctx, this.scars!));
    if (this.melt && !arrivals.some((a) => a.kind === "melt" && a.age >= a.ticks - a.shown)) out.ground.unshift((ctx) => this.melt!.drawLeft(ctx, now, k));
    return out;
  }

  // -- too fast to see ----------------------------------------------------------

  private streak(out: EntranceLayers, a: Arrival, t: number, now: number, k: number, tone: Rgb, seed: number): void {
    const st = this.stage;
    const at = a.unit.pos;
    const px = k / st.scale;
    if (t > ROLLS) st.open("n", now, 7, 60, 1600);
    if (t > GLARES && t < BOLTS + 40) {
      const foot = st.farFoot();
      const p = { x: foot.x, y: foot.y - (22 * st.pixel) / st.scale };
      out.bodies.push({ y: p.y - 80, way: "n", draw: (ctx) => inPixels(ctx, p, k, (c) => eyePair(c, t, 0, 0, 3, [239, 58, 48], 11, 2)) });
    }
    // His nose at the wall, wherever the wall is in this window.
    const side = st.edge(1, at.y).x - FIELD_WIDTH / 2;
    const round = roundOf(st.way("n", 0, true), at, Math.max(90, side - 92 * px), seed % 2 ? 1 : -1);
    let marks = this.rips.get(a.unit.uid);
    if (!marks) {
      const floor = (p: Vec2) => st.toneAt({ x: p.x, y: p.y + FEET });
      marks = { list: ripsOf(round, floor, px, seed), tones: round.turns.concat(at).map(floor), t: 0, leftAt: now, at: { ...at } };
      this.rips.set(a.unit.uid, marks);
    }
    const { tones } = marks;
    marks.t = t;
    marks.leftAt = now;
    out.shake = shaken(t);
    if (t < HALTS) {
      const dash = dashAt(t, round);
      if (dash) {
        const lintel = st.farFoot().y;
        const art = st.pixel / st.scale;
        const draw = (inside: boolean) => (ctx: Ctx) =>
          drawDash(t, round, px, (p, paint) => {
            const pass = st.passing("n", p);
            if (!!pass !== inside) return;
            const foot = p.y + FEET;
            ctx.save();
            // Still under the arch: what is over it is not to be seen on the wall.
            if (t < BOLTS + 260) {
              ctx.beginPath();
              ctx.rect(p.x - 400, foot - (LINTEL + Math.max(0, (foot - lintel) / art) * 2.4) * art, 800, 900);
              ctx.clip();
            }
            if (pass) ctx.globalAlpha *= pass.alpha;
            inPixels(ctx, { x: p.x, y: foot }, k, paint);
            ctx.restore();
          });
        out.bodies.push({ y: dash.pos.y, way: null, draw: draw(false) });
        if (t < BOLTS + 260) out.bodies.push({ y: Math.min(dash.pos.y, lintel - FEET - 1), way: "n", draw: draw(true) });
      }
    } else {
      const feet = { x: at.x, y: at.y + FEET };
      out.bodies.push({ y: at.y, way: null, draw: (ctx) => inPixels(ctx, feet, k, stance(t, tone)) });
    }
    round.turns.concat(at).forEach((p, i) => {
      const from = i ? round.turns[i - 1].x : at.x;
      const p2 = { x: p.x, y: p.y + FEET };
      out.bodies.push({ y: p.y + 2, way: null, draw: (ctx) => inPixels(ctx, p2, k, (c) => spray(c, t, i, p.x > from ? 1 : -1, tones[i], seed)) });
    });
  }

  /** What his claws did to the floor stays a while into the fight; his roar and
   *  the pack's answer run on into its first moment. */
  private oldRips(out: EntranceLayers, now: number, k: number): void {
    for (const [uid, m] of this.rips) {
      const fade = 1 - (now - m.leftAt - HOLE_STAY) / HOLE_FADE;
      if (fade <= 0) {
        this.rips.delete(uid);
        continue;
      }
      const t = m.t + (now - m.leftAt) * 1000;
      if (t > ROARS && t < RUNG) {
        out.ground.push((ctx) => inPixels(ctx, { x: m.at.x, y: m.at.y + FEET }, k, (c) => ringing(c, t, m.tones[m.tones.length - 1])));
        // The pack answers from the edge of the den.
        const since = t - ROARS - 200;
        PACK.forEach((e, i) => {
          if (since < e.at) return;
          const p = this.stage.edge(e.side as -1 | 1, m.at.y + e.y);
          out.ground.push((ctx) => inPixels(ctx, p, k, (c) => eyePair(c, since, 0, 0, i * 5, [246, 190, 74], 3)));
        });
      }
      out.ground.unshift((ctx) => {
        for (const rip of m.list)
          inPixels(ctx, { x: rip.from.x, y: rip.from.y + FEET }, k, (c) => {
            c.globalAlpha = Math.min(1, fade);
            drawRip(c, rip, m.t);
          });
      });
    }
  }

  // -- through a way ----------------------------------------------------------

  private walk(
    out: EntranceLayers,
    a: Arrival,
    t: number,
    total: number,
    now: number,
    k: number,
    drawUnit: DrawStandIn
  ): void {
    const dir: GateDir = a.kind === "north" ? "n" : a.kind === "west" ? "w" : "e";
    const rat = a.unit.defId === "giant_rat";
    // Rats go under a portcullis that has barely moved.
    const steps = rat && this.stage.room === "depths" ? (dir === "n" ? 2 : 4) : 7;
    this.stage.open(dir, now, steps, 40, 1100);
    const trees = this.stage.grown(dir);
    if (trees) this.stir(dir, t, now);
    const lead = trees ? RUSTLE : steps * 40 * 0.8;
    const seed = seedOf(a.unit.uid);
    const lane = (seed % 2 ? 1 : -1) * (0.4 + 0.6 * hash(seed));
    const { mouth, beyond } = this.stage.way(dir, lane, true);
    if (rat && t < lead + 260) this.eyes(out, dir, beyond, mouth, seed, t, k);
    if (t < lead) return;

    const end = a.unit.pos;
    const l1 = Math.hypot(mouth.x - beyond.x, mouth.y - beyond.y);
    const l2 = Math.hypot(end.x - mouth.x, end.y - mouth.y);
    const gone = clamp01((t - lead) / (total - lead));
    // Out of the trees with a rush, then on at a walk.
    const d = (trees ? 1 - (1 - gone) ** 1.7 : gone) * (l1 + l2);
    const [p, q, u] = d < l1 ? [beyond, mouth, d / l1] : [mouth, end, l2 > 0 ? (d - l1) / l2 : 1];
    const pos = { x: p.x + (q.x - p.x) * u, y: p.y + (q.y - p.y) * u };
    this.stage.brush({ x: pos.x, y: pos.y + FEET }, now, 1);
    const speed = (l1 + l2) / ((total - lead) / 1000);
    const hurry = Math.max(1, Math.min(1.7, speed / Math.max(30, a.unit.moveSpeed)));
    const pass = this.stage.passing(dir, pos);
    const fade = clamp01((t - lead) / 160);
    const body: Unit = {
      ...a.unit,
      pos,
      facing: q.x < p.x ? -1 : 1,
      state: "moving",
      animState: "moving",
      animTime: (t / 1000) * hurry + hash(seed),
    };
    const heading = dir8Index(q.x - p.x, q.y - p.y);
    out.bodies.push({
      y: pos.y,
      way: pass ? dir : null,
      draw: (ctx) => drawUnit(ctx, body, heading, pass ? { ...pass, alpha: pass.alpha * fade } : { dir, dark: 0, alpha: fade }),
    });
  }

  /** The trees of a way stir, harder and harder, before somebody breaks out. */
  private stir(dir: GateDir, t: number, now: number, until = RUSTLE): void {
    if (t < until) this.stage.brush(this.stage.hedge(dir), now, 0.3 + 0.42 * clamp01(t / until));
  }

  // -- the Wilds ----------------------------------------------------------------

  private toneOf(a: Arrival): Rgb {
    let tone = this.tones.get(a.unit.uid);
    if (!tone) this.tones.set(a.unit.uid, (tone = this.stage.toneAt({ x: a.unit.pos.x, y: a.unit.pos.y + FEET })));
    return tone;
  }

  /** Where one is that comes through `dir` between `t0` and `t1`. */
  private along(a: Arrival, dir: GateDir, u: number, lane: number): { pos: Vec2; heading: Vec2; pass: Passing | null } {
    const { mouth, beyond } = this.stage.way(dir, lane, true);
    const end = a.unit.pos;
    const l1 = Math.hypot(mouth.x - beyond.x, mouth.y - beyond.y);
    const l2 = Math.hypot(end.x - mouth.x, end.y - mouth.y);
    const d = clamp01(u) * (l1 + l2);
    const [p, q, v] = d < l1 ? [beyond, mouth, d / l1] : [mouth, end, l2 > 0 ? (d - l1) / l2 : 1];
    const pos = { x: p.x + (q.x - p.x) * v, y: p.y + (q.y - p.y) * v };
    return { pos, heading: { x: q.x - p.x, y: q.y - p.y }, pass: this.stage.passing(dir, pos) };
  }

  /** Walks in through `dir`, there at `t1`. `ducks`: it is taller than the way,
   *  and straightens up as it comes out from under the lintel. */
  private stroll(out: EntranceLayers, a: Arrival, t: number, t0: number, t1: number, dir: GateDir, step: number, drawUnit: DrawStandIn, ducks = false): void {
    const { pos, heading, pass } = this.along(a, dir, (t - t0) / (t1 - t0), 0);
    this.stage.brush({ x: pos.x, y: pos.y + FEET }, this.now, 1);
    const fade = clamp01((t - t0) / 220);
    const body: Unit = { ...a.unit, pos, facing: heading.x < 0 ? -1 : 1, state: "moving", animState: "moving", animTime: (t / 1000) * step };
    const facing = dir8Index(heading.x, heading.y);
    out.bodies.push({
      y: pos.y,
      way: pass ? dir : null,
      draw: (ctx) => {
        ctx.save();
        if (ducks && !pass) {
          const st = this.stage;
          const art = st.pixel / st.scale;
          const foot = pos.y + FEET;
          const clear = (foot - st.farFoot().y) / art;
          ctx.beginPath();
          ctx.rect(pos.x - 300, foot - (LINTEL + Math.max(0, clear) * 2.4) * art, 600, 900);
          ctx.clip();
        }
        drawUnit(ctx, body, facing, pass ? { ...pass, alpha: pass.alpha * fade } : { dir, dark: 0, alpha: fade });
        ctx.restore();
      },
    });
  }

  private beast(out: EntranceLayers, a: Arrival, t: number, total: number, now: number, k: number, drawUnit: DrawStandIn): void {
    const st = this.stage;
    const at = a.unit.pos;
    const feet = { x: at.x, y: at.y + FEET };
    const px = k / st.scale;
    const floor = this.toneOf(a);
    // Feet on grass throw up earth, not green smoke.
    const tone: Rgb = floor[1] > floor[0] ? [80, 66, 48] : floor;
    const seed = seedOf(a.unit.uid);
    const dir: GateDir = a.from ?? "n";
    const stand = (r: { under: (c: Ctx) => void; body: (c: Ctx) => void; shake: Vec2 }) => {
      out.ground.push((ctx) => inPixels(ctx, feet, k, r.under));
      out.bodies.push({ y: at.y, way: null, draw: (ctx) => inPixels(ctx, feet, k, r.body) });
      if (r.shake.x || r.shake.y) out.shake = r.shake;
    };
    switch (a.kind) {
      case "leap": {
        const from = st.edge(dir === "w" ? -1 : 1, feet.y - 10);
        const trees = st.grown(dir);
        const shot = leap(t, { x: (from.x - feet.x) / px, y: -10 / px }, floor, tone, seed, trees);
        // Where there are trees they shake first, and it comes out from between
        // them: the nearer ones stay in front of it until it is clear.
        const clear = 1 - Math.abs(shot.x * px) / Math.max(1, Math.abs(from.x - feet.x));
        if (trees && clear < 0.3) st.brush(from, now, t < LURK ? 0.3 + 0.42 * (t / LURK) : 1);
        out.bodies.push({ y: at.y + shot.y * px, way: trees && t >= LURK && clear < 0.3 ? dir : null, draw: (ctx) => inPixels(ctx, feet, k, shot.draw) });
        break;
      }
      case "roar":
        if (t < LOPE) {
          st.open("n", now, 7, 40, 1100);
          const trees = st.grown("n");
          if (trees) this.stir("n", t, now);
          const t0 = trees ? RUSTLE : 200;
          if (t > t0) this.stroll(out, a, t, t0, LOPE, "n", trees ? 1.6 : 1.35, drawUnit);
        } else stand(roar(t, tone, seed));
        break;
      case "charge": {
        st.open(dir, now, 7, 34, 1000);
        const trees = st.grown(dir);
        if (trees) this.stir(dir, t, now);
        const { u, f } = gallop(t, total, trees ? RUSTLE : undefined);
        if (u <= 0) break;
        const { pos, pass } = this.along(a, dir, u, (seed % 2 ? 1 : -1) * 0.5 * hash(seed));
        st.brush({ x: pos.x, y: pos.y + FEET }, now, 1);
        const strip = `razorback_${dir === "n" ? "s" : dir === "w" ? "e" : "w"}_charge`;
        const start = this.along(a, dir, 0.8, 0).pos;
        const back = { x: (start.x - at.x) / px, y: (start.y - at.y) / px };
        out.bodies.push({
          y: pos.y,
          way: pass ? dir : null,
          draw: (ctx) => {
            ctx.save();
            if (pass) ctx.globalAlpha *= pass.alpha;
            inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => {
              shadow(c, 0, -1, dir === "n" ? 13 : 20, 5);
              cell(c, strip, f, pass?.dark ?? 0);
              for (let i = 1; i < 4; i++)
                dust(c, t, { at: Math.floor(t / 130 - i) * 130 + 40, x: (back.x > 0 ? 1 : back.x < 0 ? -1 : 0) * (dir === "n" ? 0 : 9 + i * 7), y: dir === "n" ? -7 * i : -1, n: 4, r: 9, color: lit(tone, 1.7), seed: seed + i, life: 460 });
            });
            ctx.restore();
          },
        });
        out.bodies.push({ y: at.y + 1, way: null, draw: (ctx) => inPixels(ctx, feet, k, (c) => furrow(c, t, total, back, tone, seed)) });
        break;
      }
      case "streak":
        this.streak(out, a, t, now, k, floor, seed);
        break;
      case "wake":
        stand(wake(t, tone, seed));
        break;
      case "throne":
        stand(wakes(t, tone, seed));
        break;
      // What climbs out of the hole the King fell into, and his own (engine/EntranceGiant).
      case "climb": {
        const lip = onTheLip() ?? at;
        out.bodies.push({ y: at.y, way: null, draw: (ctx) => inPixels(ctx, { x: lip.x, y: lip.y + FEET }, k, (c) => part(c, "climb", giantClimbs(t))) });
        out.bodies.push({ y: at.y + (overEdgeNow("climb", giantClimbs(t)) ? -0.01 : 0.01), way: null, draw: (ctx) => fireBefore(ctx, k) });
        break;
      }
      case "over_edge":
        stand(overEdge(t, ((onTheLip()?.y ?? at.y) - at.y) / px));
        break;
      case "rift_sparks": {
        // (Where there is no rift in the floor they come in by the way that leads to it.)
        const lip = onTheLip() ?? (a.off ? at : WAY_DOWN);
        stand(riftSparks(t, { x: (lip.x + (hash(seed) - 0.5) * 120 - at.x) / px, y: (lip.y - at.y) / px - 14 }, seed));
        break;
      }
      case "two_fists":
        stand(twoFists(t, tone, seed));
        this.closes.set(a.unit.uid, { strip: "pit_brute_hole", p: feet, foot: 8, leftAt: now });
        break;
      case "lava_pool":
        stand(lavaPool(t));
        this.closes.set(a.unit.uid, { strip: "lava_spitter_pool", p: feet, foot: 4, leftAt: now });
        break;
      // The Fallen Prince and his court (engine/EntrancePrince).
      case "hell_portal":
        stand(hellPortal(t, tone, seed));
        this.scorched = { p: feet, at: now };
        break;
      case "bat_cloud":
        stand(batCloud(t));
        break;
      case "fire_wall": {
        // (Two of them come through one line of flames.)
        const half = a.off && at.x > a.off.x ? 1 : -1;
        stand(fireWall(t, half, 34 / px, seed));
        break;
      }
      case "blood_drop": {
        const by = a.off ?? at;
        const [bx, bh] = PRINCE_FLICKS[dir8Index(at.x - by.x, at.y - by.y)];
        stand(bloodDrop(t, total, { x: (by.x - at.x) / px + bx, y: (by.y - at.y) / px + bh }));
        break;
      }
      case "tall_flame":
        stand(tallFlame(t, seed));
        break;
      // The King's Hand, and what climbs out of his seal (engine/EntranceHand).
      case "cloaked":
        stand(cloaked(t, tone, seed));
        break;
      case "out_of_rift": {
        const rift = a.off ?? at;
        const o = outOfRift(t, total, rift, at);
        out.bodies.push({ y: o.pos.y, way: null, draw: (ctx) => {
          ctx.save();
          if (o.inside) {
            // Not over the edge of the rift, as long as it is in there.
            ctx.beginPath();
            ctx.ellipse(rift.x, rift.y + FEET - 22 * px, 21 * px, 34 * px, 0, 0, Math.PI * 2);
            ctx.clip();
          }
          drawUnit(ctx, { ...a.unit, pos: o.pos }, 0, { dir: "n", dark: o.dark, alpha: 1 });
          ctx.restore();
        } });
        break;
      }
      case "prints": {
        // From the foot of the throne, on the side it is going; or else out of the way ahead.
        const from = a.off ? { x: (240 + Math.sign(at.x - 240) * 46 - feet.x) / px, y: (190 - at.y) / px } : { x: (WAY_DOWN.x + Math.sign(at.x - 240) * 12 - feet.x) / px, y: (WAY_DOWN.y - at.y) / px };
        const r = prints(t, total, from, `hellhound_${HEADINGS[dir8Index(-from.x, -from.y)]}_enter`);
        const p = { x: feet.x + r.at.x * px, y: feet.y + r.at.y * px };
        out.ground.push((ctx) => inPixels(ctx, feet, k, r.under));
        out.bodies.push({ y: at.y + r.at.y * px, way: null, draw: (ctx) => inPixels(ctx, p, k, r.body) });
        break;
      }
      case "roll": {
        st.open(dir, now, 7, 34, 1000);
        const trees = st.grown(dir);
        if (trees) this.stir(dir, t, now);
        const lane = (seed % 2 ? 1 : -1) * 0.5 * hash(seed);
        const { mouth, beyond } = st.way(dir, lane, true);
        const far = (Math.hypot(mouth.x - beyond.x, mouth.y - beyond.y) + Math.hypot(at.x - mouth.x, at.y - mouth.y)) / px;
        const { u, f, hop, stop } = tumble(t, total, trees ? RUSTLE : 260, far);
        if (u <= 0) break;
        const { pos, heading, pass } = this.along(a, dir, u, lane);
        st.brush({ x: pos.x, y: pos.y + FEET }, now, 1);
        const strip = `thornbeast_${dir === "n" ? "s" : dir === "w" ? "e" : "w"}_roll`;
        const back = Math.hypot(heading.x, heading.y) || 1;
        out.bodies.push({
          y: pos.y,
          way: pass ? dir : null,
          draw: (ctx) => {
            ctx.save();
            if (pass) ctx.globalAlpha *= pass.alpha;
            inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => {
              shadow(c, 0, -1, f < 8 ? 13 - hop / 2 : 15, 4.5);
              // It throws up what it rolls over: behind it, never over it.
              if (t < stop)
                for (let i = 1; i < 4; i++)
                  dust(c, t, { at: Math.floor(t / 120 - i) * 120 + 30, x: (-heading.x / back) * (6 + i * 7), y: (-heading.y / back) * (4 + i * 6), n: 4, r: 8, color: lit(tone, 1.6), seed: seed + i, life: 420 });
              dust(c, t, { at: stop, n: 9, r: 24, color: lit(tone, 1.5), seed });
              cell(c, strip, f, pass?.dark ?? 0, 0, -hop);
              unroll(c, t, stop, tone, seed);
            });
            ctx.restore();
          },
        });
        break;
      }
      case "sprout":
        stand(sprout(t, floor, seed));
        break;
      case "grow":
        stand(grow(t, floor, seed));
        break;
      case "heart":
        stand(heart(t, floor, seed));
        break;
      case "weave": {
        let net = this.nets.get(a.unit.uid);
        if (!net) {
          const foot = st.farFoot();
          const from: Vec2[] = [
            ...[6, 124, 262].map((y) => st.edge(-1, feet.y + y)).map((p) => ({ x: p.x + 34, y: p.y })),
            ...[40, 176, 330].map((y) => st.edge(1, feet.y + y)).map((p) => ({ x: p.x - 34, y: p.y })),
            // Between the feet of the pillars there.
            ...[-147, -92, 96, 148].map((x) => ({ x: foot.x + x, y: foot.y + 9 })),
            ...[-96, 88].map((x) => ({ x: at.x + x, y: feet.y + 470 })),
          ];
          net = rootNet(from.map((p) => ({ x: (p.x - feet.x) / px, y: (p.y - feet.y) / px })), seed);
          this.nets.set(a.unit.uid, net);
        }
        stand(weave(t, net, tone, seed));
        break;
      }
      case "sparks":
        stand(sparks(t, seed));
        break;
      case "portal":
        stand(a.unit.defId === "rift_imp" ? portal(t, seed, COAL_FIRE, "rift_imp_s_portal") : portal(t, seed));
        break;
      case "shade": {
        const from = st.edge(dir === "w" ? -1 : 1, feet.y - 18);
        stand(shade(t, { x: (from.x - feet.x) / px, y: -18 / px }, seed));
        break;
      }
      case "images":
        for (const one of images(t, seed, (d, clip, phase) => (clip === "attack" ? getAttackFrame(bodyOf(a.unit), d, Math.floor(phase * 8)) : getPixelFrame(bodyOf(a.unit), d, clip, phase)))) {
          const p = { x: feet.x + one.x, y: feet.y + one.y };
          out.ground.push((ctx) => inPixels(ctx, p, k, one.under));
          out.bodies.push({ y: at.y + one.y, way: null, draw: (ctx) => inPixels(ctx, p, k, one.body) });
        }
        break;
      case "crash": {
        const h = this.holeFor(a.unit.uid, feet, 1, craterArt);
        const q = craterAt(t);
        if (q > 0) this.shape(h, q);
        h.leftAt = now;
        const fall = crash(t, h.tone, seed);
        stand({
          ...fall,
          under: (c) => {
            if (q > 0) this.blitHole(c, h, "back");
            fall.under(c);
          },
          body: (c) => {
            fall.body(c);
            if (q > 0) this.blitHole(c, h, "front");
          },
        });
        break;
      }
      case "chain":
        stand(chain(t, tone, seed));
        break;
      case "crate": {
        const fall = crate(t, tone, seed);
        // Its sides stay on the floor when it walks off.
        const lying = crateOpen(t) ? this.holeFor(a.unit.uid, feet, 1, crateArt) : null;
        if (lying) {
          this.shape(lying, 1);
          lying.leftAt = now;
        }
        stand({
          ...fall,
          under: (c) => {
            if (lying) this.blitHole(c, lying, "back");
            fall.under(c);
          },
        });
        break;
      }
      case "scrap": {
        st.open("n", now, 7, 34, 700);
        if (t < THROWN) break;
        const { u } = thrown(t);
        const { mouth, beyond } = st.way("n", (seed % 2 ? 1 : -1) * 0.5 * hash(seed), true);
        const from = { x: beyond.x + (mouth.x - beyond.x) * 0.45, y: beyond.y + (mouth.y - beyond.y) * 0.45 };
        const pos = { x: from.x + (at.x - from.x) * u, y: from.y + (at.y - from.y) * u };
        const pass = u < 1 ? st.passing("n", pos) : null;
        out.bodies.push({
          y: pos.y,
          way: pass ? "n" : null,
          draw: (ctx) => {
            ctx.save();
            if (pass) ctx.globalAlpha *= pass.alpha;
            inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => scrap(c, t, pass?.dark ?? 0, tone, seed));
            ctx.restore();
          },
        });
        if (t > SCRAP_LANDS && t < SCRAP_LANDS + 110) out.shake = { x: 0, y: Math.floor(t / 55) % 2 };
        break;
      }
      case "beam":
        stand(beam(t, seed));
        break;
      case "smoke": {
        const gate = st.farFoot();
        stand(smoke(t, { x: (gate.x - feet.x) / px, y: (gate.y - feet.y) / px }, seed));
        break;
      }
      case "pray": {
        st.open("n", now, 7, 44, 900);
        if (t < PRAY_FROM) break;
        const { pos, pass } = this.along(a, "n", (t - PRAY_FROM) / (PRAYED - PRAY_FROM), 0);
        const fade = clamp01((t - PRAY_FROM) / 220);
        out.bodies.push({
          y: pos.y,
          way: pass ? "n" : null,
          draw: (ctx) => {
            ctx.save();
            ctx.globalAlpha *= (pass?.alpha ?? 1) * fade;
            inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => pray(c, t, pass?.dark ?? 0, seed));
            ctx.restore();
          },
        });
        break;
      }
      case "halves":
        if (t >= MET) stand(halves(t, tone, seed));
        else
          for (const side of ["w", "e"] as const) {
            st.open(side, now, 7, 40, 900);
            if (t < HALF_FROM) continue;
            // In through its gate, then straight to its side of the spot.
            const { mouth, beyond } = st.way(side, 0, true);
            const to = { x: at.x + (side === "w" ? -1 : 1) * HALF_GAP * px, y: at.y };
            const [d0, d1] = [Math.abs(mouth.x - beyond.x), Math.hypot(to.x - mouth.x, to.y - mouth.y)];
            const v = clamp01((t - HALF_FROM) / (MET - HALF_FROM));
            const d = (v * (1.5 - 0.5 * v * v)) * (d0 + d1);
            const [p, q, u] = d < d0 ? [beyond, mouth, d / d0] : [mouth, to, (d - d0) / d1];
            const pos = { x: p.x + (q.x - p.x) * u, y: p.y + (q.y - p.y) * u };
            const pass = st.passing(side, pos);
            out.bodies.push({
              y: pos.y,
              way: pass ? side : null,
              draw: (ctx) => {
                ctx.save();
                ctx.globalAlpha *= (pass?.alpha ?? 1) * clamp01((t - HALF_FROM) / 200);
                inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => half(c, t, side, pass?.dark ?? 0, seed));
                ctx.restore();
              },
            });
          }
        break;
      case "arrows":
        stand(arrows(t, tone, seed));
        break;
      case "wail":
        stand(wail(t, seed));
        break;
      case "glide":
        if (a.unit.defId === "winged_fiend") stand(swoop(t, tone, seed, (clip, phase) => getPixelFrame("winged_fiend", 0, clip, phase)));
        else stand(glide(t, tone, seed));
        break;
      case "plunge":
        stand(plunge(t, tone, seed));
        break;
      case "descend":
        stand(descend(t, tone, seed));
        break;
      case "rope":
        stand(ropeDown(t, tone, seed));
        break;
      case "storm": {
        if (t > DOORS - 50) st.open(dir, now, 7, 8, 1100);
        const { u, f, stop } = storm(t, total);
        if (t < DOORS) break;
        const { pos, pass } = this.along(a, dir, u, (seed % 2 ? 1 : -1) * 0.5 * hash(seed));
        const strip = `heretic_zealot_${dir === "n" ? "s" : dir === "w" ? "e" : "w"}_run`;
        const back = dir === "n" ? 0 : dir === "w" ? -1 : 1;
        out.bodies.push({
          y: pos.y,
          way: pass ? dir : null,
          draw: (ctx) => {
            ctx.save();
            if (pass) ctx.globalAlpha *= pass.alpha;
            inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => {
              shadow(c, 0, -1, 12, 4);
              cell(c, strip, f, pass?.dark ?? 0);
              for (let i = 0; i < 4; i++) dust(c, t, { at: stop + i * 45, x: back * (4 + 8 * i), y: back ? 0 : -5 * i, n: 4, r: 10, color: lit(tone, 1.6), seed: seed + i, life: 420 });
            });
            ctx.restore();
          },
        });
        if (dir === "n") {
          const foot = st.farFoot();
          out.bodies.push({ y: foot.y - FEET + 1, way: null, draw: (ctx) => inPixels(ctx, foot, k, (c) => slammed(c, t, seed)) });
          if (t > DOORS && t < DOORS + 90) out.shake = { x: 0, y: Math.floor(t / 45) % 2 };
        }
        break;
      }
      case "rooftop": {
        const foot = st.farFoot();
        // Beside the gate, never on top of it.
        const off = at.x - foot.x;
        const x = Math.abs(off) < 58 ? foot.x + (off < 0 ? -58 : 58) : at.x;
        const r = rooftop(t, { x: (x - feet.x) / px, y: (foot.y - feet.y) / px - 70 }, tone, seed);
        out.ground.push((ctx) => inPixels(ctx, feet, k, r.under));
        out.bodies.push({ y: at.y + r.depth * px, way: null, draw: (ctx) => inPixels(ctx, feet, k, r.body) });
        break;
      }
      case "kick": {
        if (!this.openFor.has(a.unit.uid)) this.openFor.set(a.unit.uid, st.opened("n") > 0.4);
        if (this.openFor.get(a.unit.uid)) {
          st.open("n", now, 7, 40, 900);
          if (t > 300) this.stroll(out, a, t, 300, total, "n", 0.8, drawUnit);
          break;
        }
        if (t > THUMP && t < THUMP + 90) st.open("n", now, 1, 20, 20);
        if (t > KICKED - 30) st.open("n", now, 7, 6, 1100);
        const foot = st.farFoot();
        const sill = { x: foot.x, y: foot.y - FEET + 2 * px };
        if (t < BRUISER_WALKS) {
          if (t >= KICKED)
            out.bodies.push({
              y: sill.y,
              way: null,
              draw: (ctx) =>
                inPixels(ctx, { x: sill.x, y: sill.y + FEET }, k, (c) => {
                  shadow(c, 0, -1, 17, 5);
                  cell(c, "den_bruiser_s_kick", bruiserFrame(t));
                }),
            });
        } else {
          const u = clamp01((t - BRUISER_WALKS) / (total - BRUISER_WALKS));
          const pos = { x: sill.x + (at.x - sill.x) * u, y: sill.y + (at.y - sill.y) * u };
          const body: Unit = { ...a.unit, pos, facing: at.x < sill.x ? -1 : 1, state: "moving", animState: "moving", animTime: (t / 1000) * 0.9 };
          const facing = dir8Index(at.x - sill.x, at.y - sill.y);
          out.bodies.push({ y: pos.y, way: null, draw: (ctx) => drawUnit(ctx, body, facing, { dir: "n", dark: 0, alpha: 1 }) });
        }
        out.bodies.push({ y: sill.y + 1, way: null, draw: (ctx) => inPixels(ctx, foot, k, (c) => kicked(c, t, seed)) });
        if ((t > THUMP && t < THUMP + 70) || (t > KICKED && t < KICKED + 170)) out.shake = { x: 0, y: Math.floor(t / 45) % 2 ? 1 : -1 };
        break;
      }
      case "behind": {
        if (t < GUARD_STOPS) {
          st.open("n", now, 7, 40, 900);
          if (t < GUARD_FROM) break;
          const { pos, pass } = this.along(a, "n", (t - GUARD_FROM) / (GUARD_STOPS - GUARD_FROM), 0);
          const ahead = GUARD_AHEAD * px * clamp01((t - GUARD_FROM) / (GUARD_STOPS - GUARD_FROM));
          out.bodies.push({
            y: pos.y + ahead,
            way: pass ? "n" : null,
            draw: (ctx) => {
              ctx.save();
              ctx.globalAlpha *= (pass?.alpha ?? 1) * clamp01((t - GUARD_FROM) / 200);
              inPixels(ctx, { x: pos.x, y: pos.y + ahead + FEET }, k, (c) => {
                shadow(c, 0, -1, 12, 4);
                cell(c, "den_guard_s_walk", guardWalk(t), pass?.dark ?? 0);
              });
              ctx.restore();
            },
          });
          break;
        }
        const lying = guardLies(t) ? this.holeFor(a.unit.uid, feet, 1, guardArt) : null;
        if (lying) {
          this.shape(lying, 1);
          lying.leftAt = now;
        }
        const r = behind(t, tone, seed);
        stand({
          ...r,
          under: (c) => {
            if (lying) this.blitHole(c, lying, "back");
            r.under(c);
          },
        });
        break;
      }
      case "retinue": {
        const foot = st.farFoot();
        if (t < KING_STEPS + 1500) st.open("n", now, 7, 60, 500);
        const doorway = (this.doorway ??= new Doorway(st));
        out.bodies.push({ y: -1000, way: null, draw: (ctx) => doorway.draw(ctx, t, k) });
        for (const side of [-1, 1] as const) {
          const g = guardAt(t, side);
          if (!g) continue;
          const pos = { x: foot.x + g.x * px, y: foot.y - FEET + g.y * px };
          const pass = st.passing("n", pos);
          out.bodies.push({
            y: pos.y,
            way: pass ? "n" : null,
            draw: (ctx) => {
              ctx.save();
              ctx.globalAlpha *= pass?.alpha ?? 1;
              inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => {
                shadow(c, 0, -1, 12, 4);
                cell(c, g.strip, g.f, pass?.dark ?? 0);
              });
              ctx.restore();
            },
          });
        }
        const { f, shake } = kingAt(t);
        if (shake.x || shake.y) out.shake = shake;
        if (f < 0) break;
        const sill = { x: foot.x, y: foot.y - FEET + KING_AHEAD * px };
        const u = clamp01((t - KING_STEPS) / (KING_STANDS - KING_STEPS));
        // Room for his crown, wherever he stands by now.
        const feetAt = st.rowsAbove(sill.y + (at.y - sill.y) * u + FEET);
        out.tilt = Math.round(kingLooms(t) * Math.max(0, KING_TALL * k - feetAt));
        if (t >= KING_STEPS && t < KING_STANDS) {
          const pos = { x: sill.x + (at.x - sill.x) * u, y: sill.y + (at.y - sill.y) * u };
          const body: Unit = { ...a.unit, pos, facing: 1, state: "moving", animState: "moving", animTime: (t - KING_STEPS) / 1000 };
          out.bodies.push({ y: pos.y, way: null, draw: (ctx) => drawUnit(ctx, body, 0, { dir: "n", dark: 0, alpha: 1 }) });
        } else {
          const pos = t >= KING_STANDS ? at : f < 14 ? { x: foot.x, y: foot.y - FEET } : sill;
          out.bodies.push({ y: pos.y + 0.5, way: null, draw: (ctx) => inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => king(c, t, tone, seed)) });
        }
        break;
      }
      case "core":
        this.assemble(out, a, t, now, k, px);
        stand(core(t, tone, seed));
        break;
      case "melt": {
        this.melt ??= new GateMelt(st);
        if (!this.melt.ready()) {
          // No gate here to melt: he walks in, and roars where he stops.
          this.melt = null;
          st.open("n", now, 7, 60, 1600);
          if (t < STANDS_AT) this.stroll(out, a, t, 900, STANDS_AT, "n", 1, drawUnit, true);
          else stand({ under: () => {}, body: (c) => golem(c, t, tone, seed), shake: golemAt(t).shake });
          break;
        }
        st.open("n", now, 7, 1, 1e7);
        st.ruined = true;
        const melt = this.melt;
        const foot = st.farFoot();
        const from = { x: foot.x, y: foot.y - FEET };
        out.bodies.push({ y: -1000, way: null, draw: (ctx) => melt.draw(ctx, t, now, k) });
        out.shake = golemAt(t).shake;
        if (t >= STRIDES && t < STANDS_AT) {
          const u = (t - STRIDES) / (STANDS_AT - STRIDES);
          const pos = { x: from.x + (at.x - from.x) * u, y: from.y + 8 * px + (at.y - from.y - 8 * px) * u };
          const body: Unit = { ...a.unit, pos, facing: 1, state: "moving", animState: "moving", animTime: ((t - STRIDES) / 1000) * 1.35 };
          out.bodies.push({ y: pos.y, way: null, draw: (ctx) => drawUnit(ctx, body, 0, { dir: "n", dark: 0, alpha: 1 }) });
        } else {
          // Half in the gate his feet are on its line; then he is out of it.
          const pos = t >= STANDS_AT ? at : { x: from.x, y: from.y + (golemAt(t).f >= 7 ? 8 * px : 0) };
          out.bodies.push({ y: pos.y, way: null, draw: (ctx) => inPixels(ctx, { x: pos.x, y: pos.y + FEET }, k, (c) => golem(c, t, tone, seed)) });
        }
        break;
      }
    }
  }

  /** The Automaton's core, and then its parts, in by the side gates. */
  private assemble(out: EntranceLayers, a: Arrival, t: number, now: number, k: number, px: number): void {
    const st = this.stage;
    const at = a.unit.pos;
    const seed = seedOf(a.unit.uid);
    for (const side of ["w", "e"] as const) if (t < 3000) st.open(side, now, 7, 40, 500);
    const own: "w" | "e" = at.x < FIELD_WIDTH / 2 ? "w" : "e";
    const flying = [
      { row: 0, ...CORE_AT, ...CORE_IN, side: own },
      ...PARTS,
    ];
    for (const p of flying) {
      if (t < p.from || t >= p.to) continue;
      const { mouth, beyond } = st.way(p.side, (hash(seed + p.row) - 0.5) * 0.8, true);
      // Low through the gate, then up in a bow to where it belongs.
      const start = { x: beyond.x * 0.6 + mouth.x * 0.4, y: beyond.y };
      const end = { x: at.x + p.x * px, y: at.y };
      const up0 = 30;
      const where = (s: number) => {
        const u = p.row === 0 ? ease(s) : s * s * (1.9 - 0.9 * s);
        return {
          x: start.x + (end.x - start.x) * u,
          y: start.y + (end.y - start.y) * u,
          up: up0 + (-p.y - up0) * u + (p.row === 0 ? 15 : 39) * Math.sin(Math.PI * u),
        };
      };
      const s = clamp01((t - p.from) / (p.to - p.from));
      const w = where(s);
      const pass = st.passing(p.side, { x: w.x, y: start.y });
      const feet = { x: w.x, y: w.y + FEET };
      out.ground.push((ctx) => inPixels(ctx, feet, k, (c) => shadow(c, 0, -1, p.row === 0 ? 6 : 10, p.row === 0 ? 2.4 : 4)));
      out.bodies.push({
        y: w.y,
        way: null,
        draw: (ctx) => {
          inPixels(ctx, { x: at.x, y: at.y + FEET }, k, (c) =>
            goldTrail(c, t, p.from, p.to, seed + p.row * 9, (v) => {
              const q = where(v);
              return { x: (q.x - at.x) / px, y: (q.y - at.y) / px - q.up };
            })
          );
          ctx.save();
          if (pass) ctx.globalAlpha *= pass.alpha;
          inPixels(ctx, feet, k, (c) => {
            c.translate(0, -Math.round(w.up));
            corePart(c, p.row, t, s, pass?.dark ?? 0);
          });
          ctx.restore();
        },
      });
    }
  }

  /** Eyes in the dark, just before a rat comes out. */
  private eyes(out: EntranceLayers, dir: GateDir, from: Vec2, to: Vec2, seed: number, t: number, k: number): void {
    if ((Math.floor(t / 70) + seed) % 9 === 0) return;
    const u = 0.35;
    const p = { x: from.x + (to.x - from.x) * u, y: from.y + (to.y - from.y) * u + FEET };
    out.bodies.push({
      y: p.y - 60,
      way: dir,
      draw: (ctx) =>
        inPixels(ctx, p, k, (c) => {
          for (const x of [-2, 1]) {
            c.fillStyle = "#8a2a1c";
            c.fillRect(x, -9, 1, 1);
            c.fillStyle = "#ff6a48";
            c.fillRect(x, -8, 1, 1);
          }
        }),
    });
  }

  // -- out of the ground ------------------------------------------------------

  private holeFor(id: string, p: Vec2, size = 1, art = holeArt): Hole {
    const have = this.holes.get(id);
    if (have) return have;
    const hole: Hole = { p, size, art, seed: seedOf(id) % 97, tone: stone(this.stage.toneAt(p)), key: -1, back: null, front: null, leftAt: null };
    this.holes.set(id, hole);
    return hole;
  }

  private shape(h: Hole, q: number): void {
    const key = Math.round(q * 16);
    if (h.key === key) return;
    h.key = key;
    h.back = h.art(h.tone, key / 16, h.seed, false, h.size);
    h.front = h.art(h.tone, key / 16, h.seed, true, h.size);
  }

  private climb(out: EntranceLayers, a: Arrival, t: number, now: number, k: number): void {
    const C = CLIMBS[a.unit.defId] ?? CLIMBS.skeleton;
    const strip = picture(C.strip);
    const STIR = C.stir ?? STIR_MS;
    // The last frame stands on the unit's own feet line; the hole is behind it.
    const back_ = ((72 - C.ground + (C.far ?? STEP_OUT)) * k) / this.stage.scale;
    const h = this.holeFor(a.unit.uid, { x: a.unit.pos.x, y: a.unit.pos.y + FEET - back_ });
    this.shape(h, t < STIR ? 0.4 * (t / STIR) : t < STIR + 110 ? 0.75 : 1);
    h.leftAt = now;
    const stir = t < STIR && Math.floor(t / 60) % 2 ? 1 : 0;
    const { p, tone, seed } = h;
    const back = h.back!;
    const front = h.front!;
    out.ground.push((ctx) =>
      inPixels(ctx, p, k, (c) => {
        c.drawImage(back, -HOLE_W / 2 + stir, -HOLE_H / 2);
        if (t < STIR) {
          grit(c, t, { at: 90, n: 6, colors: [lit(tone, 1.4), EARTH], vx: 18, vy: 34, g: 300, seed, spread: 12, lie: 200 });
        }
      })
    );
    if (t < STIR) return;

    let u = t - STIR;
    let i = 0;
    while (i < C.frames.length - 1 && u >= C.frames[i]) u -= C.frames[i++];
    const shift = C.out[i];
    const up = C.up?.[i] ?? 0;
    const strain = i > 1 && i < 5 && !up && Math.floor(t / 60) % 2 ? 1 : 0;
    out.bodies.push({
      y: shift > 3 ? a.unit.pos.y : p.y - FEET + 2,
      way: null,
      draw: (ctx) =>
        inPixels(ctx, p, k, (c) => {
          const slabs = () => c.drawImage(front, -HOLE_W / 2, -HOLE_H / 2);
          if (shift > 3) {
            slabs();
            shadow(c, 0, shift + 3, up ? 10 : 13, up ? 3.5 : 4.5);
          }
          if (strip) c.drawImage(strip, i * 80, 0, 80, 80, -40 + strain, -C.ground + shift - up, 80, 80);
          if (shift <= 3) slabs();
          grit(c, t, { at: STIR, n: 16, colors: [lit(tone, 1.7), lit(tone, 1.2), EARTH, EARTH_LT], vx: 58, vy: 130, seed: seed + 9, spread: 9, lie: 500 });
          grit(c, t, { at: STIR + C.frames[0] + C.frames[1], n: 9, colors: [EARTH, lit(tone, 1.4)], vx: 46, vy: 80, seed: seed + 31, spread: 16, lie: 300 });
          dust(c, t, { at: STIR, r: 22, color: lit(tone, 1.5), seed });
        }),
    });
  }

  private blitHole(c: Ctx, h: Hole, side: "back" | "front", x = 0, y = 0): void {
    const art = h[side];
    if (art) c.drawImage(art, x - art.width / 2, y - art.height / 2);
  }

  /** The Abomination: a hole for each piece, the pieces, the grit they bring. */
  private gather(out: EntranceLayers, a: Arrival, t: number, now: number, k: number): void {
    const feet = { x: a.unit.pos.x, y: a.unit.pos.y + FEET };
    const px = k / this.stage.scale;
    const { frame, holes, shake } = gatherAt(t);
    const open = holes.map((o, i) => {
      const h = this.holeFor(`${a.unit.uid}:${i}`, { x: feet.x + o.x * px, y: feet.y + o.y * px }, o.size);
      if (o.q > 0) this.shape(h, o.q);
      h.leftAt = now;
      return { h, ...o };
    });
    const tone = open[0].h.tone;
    out.shake = shake;
    out.ground.push((ctx) =>
      inPixels(ctx, feet, k, (c) => {
        for (const o of open) if (o.q > 0) this.blitHole(c, o.h, "back", o.x + o.stir, o.y);
        for (const o of open) if (o.q > 0 && (!o.inside || o.clear)) this.blitHole(c, o.h, "front", o.x, o.y);
      })
    );
    const strip = picture("abomination_gather");
    out.bodies.push({
      y: a.unit.pos.y,
      way: null,
      draw: (ctx) =>
        inPixels(ctx, feet, k, (c) => {
          if (frame >= 6) shadow(c, 0, -3, 34, 10);
          if (strip && frame >= 0)
            c.drawImage(strip, frame * GATHER_CELL, 0, GATHER_CELL, GATHER_CELL, -GATHER_CELL / 2, -GATHER_FEET, GATHER_CELL, GATHER_CELL);
          for (const o of open) {
            if (o.q <= 0 || !o.inside) continue;
            c.save();
            if (o.clear) {
              c.beginPath();
              c.rect(o.clear[0], -HOLE_H, o.clear[1] - o.clear[0], 2 * HOLE_H);
              c.clip();
            }
            this.blitHole(c, o.h, "front", o.x, o.y);
            c.restore();
          }
          for (const g of GATHER.grit)
            grit(c, t, { ...g, colors: [lit(tone, 1.7), lit(tone, 1.2), EARTH, EARTH_LT] });
          for (const d of GATHER.dust) dust(c, t, { ...d, color: lit(tone, 1.45) });
        }),
    });
  }

  /** Holes nobody is in any more stay a while, then the floor settles. */
  /** The holes some leave behind have pictures of their own, in which they close. */
  private closing(out: EntranceLayers, busy: Set<string>, now: number, k: number): void {
    const old = this.scorched;
    if (old && now - old.at > 0.1) {
      const fade = 1 - (now - old.at - 6) / 3;
      if (fade <= 0) this.scorched = null;
      else out.ground.push((ctx) => inPixels(ctx, old.p, k, (c) => {
        const img = picture("prince_portal");
        c.globalAlpha = Math.min(1, fade);
        if (img) c.drawImage(img, 19 * 224, 0, 224, 112, -112, -60, 224, 112);
      }));
    }
    for (const [uid, h] of this.closes) {
      if (busy.has(uid)) continue;
      const f = Math.floor((now - h.leftAt - 0.7) / 0.28);
      const fade = f < 6 ? 1 : 1 - (now - h.leftAt - 0.7 - 6 * 0.28) / 0.9;
      if (fade <= 0) {
        this.closes.delete(uid);
        continue;
      }
      out.ground.push((ctx) =>
        inPixels(ctx, h.p, k, (c) => {
          // (The stones he has pushed up settle into the floor and take its colour.)
          c.globalAlpha = fade * (h.strip === "pit_brute_hole" ? SETTLES[Math.max(0, Math.min(5, f))] : 1);
          cell(c, h.strip, Math.max(0, Math.min(5, f)), 0, 0, h.foot);
        })
      );
    }
  }

  private oldHoles(out: EntranceLayers, busy: Set<string>, now: number, k: number): void {
    let over = this.holes.size - MAX_HOLES;
    const inUse = (id: string) => busy.has(id) || busy.has(id.split(":")[0]);
    for (const [uid, h] of this.holes) {
      if (inUse(uid) || h.leftAt === null) continue;
      if (over-- > 0) h.leftAt = Math.min(h.leftAt, now - HOLE_STAY);
      const fade = 1 - (now - h.leftAt - HOLE_STAY) / HOLE_FADE;
      if (fade <= 0) {
        this.holes.delete(uid);
        continue;
      }
      this.shape(h, 1);
      out.ground.push((ctx) =>
        inPixels(ctx, h.p, k, (c) => {
          c.globalAlpha = Math.min(1, fade);
          this.blitHole(c, h, "back");
          this.blitHole(c, h, "front");
        })
      );
    }
  }

  // -- out of puddles -----------------------------------------------------------

  private puddle(out: EntranceLayers, a: Arrival, t: number, k: number, drawUnit: DrawStandIn): void {
    const feet = { x: a.unit.pos.x, y: a.unit.pos.y + FEET };
    if (t < MERGE) {
      out.ground.push((ctx) => {
        this.paintPool(t);
        inPixels(ctx, feet, k, (c) => c.drawImage(this.pool.cv, -POOL_X, -POOL_Y - 11));
      });
      return;
    }
    if (t >= STOOD) {
      const body: Unit = { ...a.unit, state: "idle", animState: "idle", animTime: (t - STOOD) / 1000 };
      out.bodies.push({ y: a.unit.pos.y, way: null, draw: (ctx) => drawUnit(ctx, body, 0, { dir: "n", dark: 0, alpha: 1 }) });
    } else {
      let u = t - MERGE;
      let i = 0;
      while (i < STAND.length - 1 && u >= STAND[i][1]) u -= STAND[i++][1];
      const f = getPixelFrame("slime", 0, "dead", (STAND[i][0] + 0.5) / 8);
      out.bodies.push({
        y: a.unit.pos.y,
        way: null,
        draw: (ctx) =>
          inPixels(ctx, feet, k, (c) => {
            shadow(c, 0, -3, 36, 11);
            if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
          }),
      });
    }
    out.bodies.push({
      y: a.unit.pos.y + 1,
      way: null,
      draw: (ctx) =>
        inPixels(ctx, feet, k, (c) =>
          grit(c, t, { at: MERGE + 340, y: -11, n: 14, colors: [SLIME.body, SLIME.high, SLIME.low], vx: 84, vy: 120, seed: 5, spread: 25, lie: 250 })
        ),
    });
  }

  /** The puddles and what runs between them, as one slick with one edge. */
  private paintPool(t: number): void {
    const step = Math.floor(t / 40);
    if (step === this.poolAt) return;
    this.poolAt = step;
    const at = (time: number) =>
      PUDDLES.map(([x, y, r], i) => {
        const u = ease((time - SEEP - i * 70) / (MERGE - 120 - SEEP - i * 70)) ** 1.25;
        const grown = ease((time - i * 70) / 620);
        const arc = Math.sin(u * Math.PI);
        return { x: x * (1 - u) + arc * 8 * (i % 2 ? 1 : -1), y: y * (1 - u), r: r * grown * (1 - 0.22 * arc) * (1 - 0.32 * u), u };
      });
    const blobs = at(t);
    const all = blobs.map((b) => ({ x: b.x, y: b.y, r: b.r }));
    for (let k = 1; k < 4; k++) {
      at(t - k * 75).forEach((p, i) => {
        if (blobs[i].u > 0.05 && blobs[i].u < 0.98) all.push({ x: p.x, y: p.y, r: blobs[i].r * (0.62 - 0.13 * k) });
      });
    }
    const field = new Float32Array(POOL_W * POOL_H);
    for (const b of all) {
      if (b.r <= 0.6) continue;
      const reach = b.r * 4.5;
      const y0 = Math.max(0, Math.floor(POOL_Y + b.y - reach * 0.48));
      const y1 = Math.min(POOL_H - 1, Math.ceil(POOL_Y + b.y + reach * 0.48));
      const x0 = Math.max(0, Math.floor(POOL_X + b.x - reach));
      const x1 = Math.min(POOL_W - 1, Math.ceil(POOL_X + b.x + reach));
      for (let y = y0; y <= y1; y++) {
        for (let x = x0; x <= x1; x++) {
          const dx = x - POOL_X - b.x;
          const dy = y - POOL_Y - b.y;
          const wob = 1 + 0.13 * Math.sin(Math.atan2(dy * 2, dx) * 3 + b.r + t / 260);
          field[y * POOL_W + x] += (b.r * b.r * wob) / (dx * dx + (dy / 0.48) ** 2 + 1);
        }
      }
    }
    const c = this.pool.c;
    const im = c.createImageData(POOL_W, POOL_H);
    const on = (x: number, y: number) => x >= 0 && y >= 0 && x < POOL_W && y < POOL_H && field[y * POOL_W + x] > 1;
    const heap = ease((t - MERGE + 260) / 260) > 0.2;
    for (let y = 0; y < POOL_H; y++) {
      for (let x = 0; x < POOL_W; x++) {
        if (!on(x, y)) continue;
        const f = field[y * POOL_W + x];
        const edge = !on(x - 1, y) || !on(x + 1, y) || !on(x, y - 1) || !on(x, y + 1);
        const col = edge
          ? SLIME.rim
          : !on(x, y + 2) || (f > 3.2 && heap)
            ? SLIME.low
            : !on(x, y - 2) || !on(x - 3, y - 1)
              ? SLIME.high
              : SLIME.body;
        im.data.set([col[0], col[1], col[2], 255], (y * POOL_W + x) * 4);
      }
    }
    c.putImageData(im, 0, 0);
    blobs.forEach((b, i) => {
      if (b.r <= 4 || (b.u >= 0.72 && i !== 6)) return;
      const x = POOL_X + b.x;
      const y = POOL_Y + b.y;
      c.fillStyle = SLIME.shine;
      c.fillRect(Math.floor(x - b.r * 0.35), Math.floor(y - b.r * 0.2), 2, 1);
      const beat = Math.floor(t / 90 + i * 5) % 14;
      if (beat < 4 && b.u < 0.1) {
        const w = beat > 1 ? 2 : 1;
        c.fillStyle = css(beat === 3 ? SLIME.body : SLIME.high);
        const bx = Math.floor(x + b.r * 0.3);
        const by = Math.floor(y);
        for (const [dx, dy] of [[0, -1], [-w, 0], [w, 0], [0, 1]]) c.fillRect(bx + dx, by + dy, 1, 1);
      }
    });
  }

  // -- stuck in the gate ----------------------------------------------------------

  private blitScene(ctx: Ctx, cv: HTMLCanvasElement): void {
    const st = this.stage;
    const m = ctx.getTransform();
    const p = st.farFoot();
    const k = st.pixel;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(cv, Math.round(m.a * p.x + m.e - SC_X * k), Math.round(m.d * p.y + m.f - SC_Y * k), SC_W * k, SC_H * k);
    ctx.restore();
  }

  /** One frame of him: what is still behind the wall's face is dark, and cut off
   *  where the wall stands in front of it. */
  private sqFrame(f: number): HTMLCanvasElement | null {
    const have = this.squeezed.get(f);
    if (have) return have;
    const img = picture("bloater_squeeze");
    const deep = picture("bloater_squeeze_y");
    if (!img || !deep) return null;
    const N = SQ_CELL;
    const read = (src: HTMLImageElement) => {
      const { c } = canvas(N, N);
      c.drawImage(src, f * N, 0, N, N, 0, 0, N, N);
      return c.getImageData(0, 0, N, N);
    };
    const front = read(img);
    const y = read(deep).data;
    const back = new ImageData(new Uint8ClampedArray(front.data), N, N);
    const dim = f === 0 ? 0.5 : f === 1 ? 0.8 : 1;
    for (let i = 0; i < N * N; i++) {
      const d = y[i * 4] / 200;
      if (d <= 0.03) {
        back.data[i * 4 + 3] = 0;
        continue;
      }
      front.data[i * 4 + 3] = 0;
      const dk = Math.max(0.12, 1 - d * 1.15) * dim;
      for (let ch = 0; ch < 3; ch++) back.data[i * 4 + ch] *= dk;
    }
    const b = canvas(N, N);
    b.c.putImageData(back, 0, 0);
    b.c.globalCompositeOperation = "destination-out";
    this.stage.farCover(b.c, N / 2, SQ_GROUND);
    const o = canvas(N, N);
    o.c.drawImage(b.cv, 0, 0);
    const fr = canvas(N, N);
    fr.c.putImageData(front, 0, 0);
    o.c.drawImage(fr.cv, 0, 0);
    this.squeezed.set(f, o.cv);
    return o.cv;
  }

  private paintCracks(c: Ctx, t: number): void {
    CRACKS.forEach((pts, i) => {
      const g = clamp01((t - CRACK_AT[i]) / 260);
      if (g <= 0) return;
      const n = (pts.length - 1) * 12;
      for (let k = 0; k < n * g; k++) {
        const j = Math.floor(k / 12);
        const u = k / 12 - j;
        const x = Math.floor(pts[j][0] + (pts[j + 1][0] - pts[j][0]) * u + (k % 5 === 2 ? 1 : 0));
        const y = Math.floor(pts[j][1] + (pts[j + 1][1] - pts[j][1]) * u);
        c.fillStyle = "rgba(0,0,0,0.72)";
        c.fillRect(x, y, 1, 1);
        if (k < n * 0.6) {
          c.fillStyle = "rgba(0,0,0,0.5)";
          c.fillRect(x + 1, y, 1, 1);
        }
        c.fillStyle = "rgba(255,255,255,0.10)";
        c.fillRect(x - 1, y, 1, 1);
      }
    });
    if (t <= BURST) return;
    for (const [x, y, w, h] of BRICKS) {
      c.fillStyle = css(lit(this.wall!, 0.42));
      c.fillRect(x - Math.floor(w / 2), y, w, h);
      c.fillStyle = "rgb(14,12,16)";
      c.fillRect(x - Math.floor(w / 2), y, w, 1);
      c.fillRect(x - Math.floor(w / 2), y, 1, h);
    }
  }

  private paintStones(c: Ctx, t: number, lying: boolean): void {
    const wall = this.wall!;
    BRICKS.forEach(([x, y, w, h], i) => {
      const s = (t - BURST) / 1000;
      const vx = [-96, 64, 118, -128, 150][i];
      const flight = 0.6 + 0.05 * i;
      const q = Math.min(s, flight);
      const down = [62, 84, 50, 40, 34][i];
      if (s >= 0 && s >= flight === lying) {
        const px = Math.round(x + vx * q);
        const py = Math.round(y + (down - y) * (q / flight) - 150 * (q / flight) * (1 - q / flight));
        const turned = s < flight && Math.floor(t / 70) % 2;
        const a = turned ? h : w;
        const b = turned ? w : h;
        const x0 = px - Math.floor(a / 2);
        const y0 = py - b;
        c.fillStyle = "rgb(18,15,20)";
        c.fillRect(x0 - 1, y0, a + 2, b);
        c.fillRect(x0, y0 - 1, a, b + 2);
        c.fillStyle = css(lit(wall, 1.12));
        c.fillRect(x0, y0, a, b);
        c.fillStyle = css(lit(wall, 1.5));
        c.fillRect(x0, y0, a, 1);
        c.fillStyle = css(lit(wall, 0.7));
        c.fillRect(x0, y0 + b - 1, a, 1);
      }
      dust(c, t, { at: BURST + flight * 1000, x: x + vx * flight, y: down, n: 4, r: 8, color: lit(wall, 1.3), seed: i + 3, life: 360 });
    });
  }

  private keepScars(): void {
    const { cv, c } = canvas(SC_W, SC_H);
    c.translate(SC_X, SC_Y);
    this.paintCracks(c, 1e6);
    this.paintStones(c, 1e6, true);
    this.scars = cv;
  }

  private squeeze(out: EntranceLayers, a: Arrival, t: number, now: number): void {
    const st = this.stage;
    st.open("n", now, 7, 45, 1e7); // it will not shut again after this
    if (!this.wall) {
      const f = st.farFoot();
      this.wall = st.toneAt({ x: f.x - (40 * st.pixel) / st.scale, y: f.y - (40 * st.pixel) / st.scale });
    }
    if (!this.scene) this.scene = canvas(SC_W, SC_H);
    const { cv, c } = this.scene;

    let u = t - SQ_LEAD;
    let i = 0;
    while (i < SQUEEZE.length - 1 && u >= SQUEEZE[i][1]) u -= SQUEEZE[i++][1];
    const f = SQUEEZE[i][0];
    // He lands where the fight will find him, however the window is cut.
    const feet = ((a.unit.pos.y + FEET - st.farFoot().y) * st.scale) / st.pixel;
    const extra = Math.round((feet - 37) * clamp01((t - BURST) / (LAND + 120 - BURST)));

    const shakes = t > BURST && t < BURST + 110
      ? { x: 1, y: 2 }
      : t >= LAND && t < LAND + 240
        ? { x: 0, y: Math.floor(t / 60) % 2 ? 2 : -1 }
        : t > STRAINS[3] + 200 && t < BURST
          ? { x: Math.floor(t / 60) % 2, y: 0 }
          : { x: 0, y: 0 };
    out.shake = shakes;

    const wall = this.wall;
    out.bodies.push({
      y: t < BURST ? -1000 : a.unit.pos.y - 2,
      way: null,
      draw: (ctx) => {
        c.setTransform(1, 0, 0, 1, 0, 0);
        c.clearRect(0, 0, SC_W, SC_H);
        c.setTransform(1, 0, 0, 1, SC_X, SC_Y);
        this.paintCracks(c, t);
        if (t > BURST) this.paintStones(c, t, true);
        dust(c, t, { at: BURST, y: -30, n: 16, r: 66, color: lit(wall, 1.4), seed: 8, life: 700, up: 10 });
        if (t >= SQ_LEAD) {
          const body = this.sqFrame(f);
          const jolt = (f === 3 || f === 8) && Math.floor(t / 60) % 2 ? 1 : 0;
          if (f >= 9) shadow(c, 0, 37 + extra - 6 - (f === 9 ? 14 : 0), 44, 13);
          if (body) c.drawImage(body, -SQ_CELL / 2 + jolt, -SQ_GROUND + extra);
        }
        STRAINS.forEach((at, j) =>
          grit(c, t, { at: at + 60, x: j % 2 ? 20 : -20, y: -52, n: 7 + j, colors: [lit(wall, 1.3), lit(wall, 0.8)], vx: 14, vy: 8, g: 260, seed: j * 17 + 2, spread: 14, lie: 60 })
        );
        if (t > BURST) this.paintStones(c, t, false);
        dust(c, t, { at: LAND, y: 35 + extra, n: 12, r: 62, color: lit(wall, 1.3), seed: 21, life: 560 });
        this.blitScene(ctx, cv);
      },
    });
  }
}
