// ============================================================================
// What each ranged unit shoots, painted pixel by pixel in the colours of its own
// attack pictures: the arrow that lay on that string, the flame that stood on that
// staff. No canvas in here, only pixels; engine/ShotFx puts them on the field.
// ============================================================================

const TAU = Math.PI * 2;
/** "#rrggbb" as one number, the way a canvas keeps a pixel. */
const inkOf = (hex: string): number => {
  const n = parseInt(hex.slice(1), 16);
  return (0xff000000 | ((n & 255) << 16) | (n & 0xff00) | (n >> 16)) >>> 0;
};
type Test = (u: number, v: number) => boolean;

/** A picture in the making. `u` runs the way the shot flies and `v` to its right, in
 *  sprite pixels from the point that flies (an arrow's nose, a ball's middle). */
export class Paint {
  readonly half: number;
  readonly angle: number;
  readonly side: number;
  readonly px: Uint32Array;
  private readonly c: number;
  private readonly s: number;
  constructor(half: number, angle: number) {
    this.half = half;
    this.angle = angle;
    this.side = half * 2 + 1;
    this.px = new Uint32Array(this.side * this.side);
    this.c = Math.cos(angle);
    this.s = Math.sin(angle);
  }
  /** One pixel, counted across the screen from the middle, whichever way it flies. */
  at(x: number, y: number, ink: string): void {
    const X = Math.round(x) + this.half;
    const Y = Math.round(y) + this.half;
    if (X >= 0 && Y >= 0 && X < this.side && Y < this.side) this.px[Y * this.side + X] = inkOf(ink);
  }
  /** A line one pixel wide. */
  line(u0: number, v0: number, u1: number, v1: number, ink: string): void {
    const [x0, y0] = [u0 * this.c - v0 * this.s, u0 * this.s + v0 * this.c];
    const [x1, y1] = [u1 * this.c - v1 * this.s, u1 * this.s + v1 * this.c];
    const n = Math.max(1, Math.round(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
    for (let i = 0; i <= n; i++) this.at(x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, ink);
  }
  /** Every pixel whose middle passes. */
  fill(test: Test, ink: string): void {
    const n = inkOf(ink);
    for (let Y = 0, i = 0; Y < this.side; Y++) {
      for (let X = 0; X < this.side; X++, i++) {
        const x = X - this.half;
        const y = Y - this.half;
        if (test(x * this.c + y * this.s, y * this.c - x * this.s)) this.px[i] = n;
      }
    }
  }
  /** Of the two sides of it, the one the light falls on (it comes from the upper left). */
  lit(v: number): boolean {
    return v * (this.s * 0.5 - this.c * 0.87) > 0;
  }
  /** Rows of letters, upright whichever way it flies, `cx`, `cy` of them in the middle. */
  rows(rows: readonly string[], inks: Readonly<Record<string, string>>, cx: number, cy: number): void {
    rows.forEach((row, y) => [...row].forEach((l, x) => inks[l] && this.at(x - cx, y - cy, inks[l])));
  }
  /** A rim round everything that is there. */
  edge(ink: string): void {
    const n = inkOf(ink);
    const { side, px } = this;
    const was = px.slice();
    for (let y = 0, i = 0; y < side; y++) {
      for (let x = 0; x < side; x++, i++) {
        if (was[i]) continue;
        if ((x > 0 && was[i - 1]) || (x < side - 1 && was[i + 1]) || (y > 0 && was[i - side]) || (y < side - 1 && was[i + side])) px[i] = n;
      }
    }
  }
}

export interface Look {
  /** Pixels its picture needs to every side of the point that flies. */
  half: number;
  /** Pictures it goes through on its way, and how long each stays (ms). */
  frames: number;
  ms: number;
  /** Painted for the way it flies; what is round is the same from every side. */
  turns: boolean;
  /** It tumbles on its way: how often it turns over in 100 pixels (and it lands point first). */
  tumble?: number;
  /** How far it curves up, as a part of its way; on anybody nearer than `flat` it flies
   *  dead straight. */
  arc: number;
  flat?: number;
  /** What it leaves behind it and breaks into, hottest first… */
  bits: readonly string[];
  /** …how many pieces on every 20 steps of its way (0 = nothing to be seen behind it)… */
  trail: number;
  /** …and where they go: up like embers, down like snow, or nowhere. */
  drift: number;
  /** How wide the trail and the burst are. */
  wide: number;
  paint(p: Paint, frame: number): void;
}

// --- shapes ----------------------------------------------------------------------

const round = (r: number, at = 0): Test => (u, v) => (u - at) ** 2 + v ** 2 <= r * r + r * 0.4;
/** Inside a shape given by its corners. */
const within = (corners: readonly (readonly [number, number])[]): Test => (u, v) => {
  let inside = false;
  for (let i = 0, j = corners.length - 1; i < corners.length; j = i++) {
    const [a, b] = corners[i];
    const [c, d] = corners[j];
    if (b > v !== d > v && u < ((c - a) * (v - b)) / (d - b) + a) inside = !inside;
  }
  return inside;
};
const kite = (nose: number, tail: number, wide: number, at = 0): Test => within([[nose, 0], [at, wide], [-tail, 0], [at, -wide]]);

/** Seen from above at a slant, what flies towards you or away looks shorter. */
const shortened = (p: Paint, by = 0.3): number => 1 - by * Math.abs(Math.sin(p.angle));

const still = { frames: 1, ms: 1000, turns: true, trail: 0, drift: 0 } as const;

/** [rim, shaft, head, feathers] */
type ArrowInks = readonly [string, string, string, string];
const arrow = (inks: ArrowInks, bits: readonly string[], trail = 0): Look => ({
  ...still,
  half: 25,
  arc: 0.06,
  flat: 100,
  bits,
  trail,
  wide: 2,
  paint(p) {
    const [rim, shaft, head, feathers] = inks;
    const L = 20 * shortened(p, 0.2);
    // Two feathers swept back, with a notch between them for the string.
    p.fill((u, v) => Math.abs(v) <= 2.4 && Math.abs(v) >= 0.5 && u <= -L + 5 - Math.abs(v) * 1.6 && u >= -L + 0.6 - Math.abs(v) * 1.2, feathers);
    p.line(-L, 0, 0, 0, shaft);
    p.fill(within([[1, 0], [-5, 2.6], [-5, -2.6]]), head);
    p.line(-4, 0, 0, 0, head);
    p.edge(rim);
  },
});
/** The Eclipse Warden's: twice as long and three pixels thick. [rim, gold, light, shade] */
const greatArrow = (inks: ArrowInks): Look => ({
  ...still,
  half: 46,
  arc: 0.05,
  flat: 100,
  bits: [inks[2], inks[1], inks[3]],
  trail: 5,
  wide: 3,
  paint(p) {
    const [rim, gold, light, shade] = inks;
    const L = 40 * shortened(p);
    const shaft: Test = (u, v) => u >= -L && u <= -5 && Math.abs(v) <= 1.5;
    p.fill(shaft, shade);
    p.fill((u, v) => shaft(u, v) && (p.lit(v) || Math.abs(v) <= 0.5), gold);
    p.line(-L + 5, 0, -6, 0, light);
    const vane: Test = (u, v) => u >= -L - 3 && u <= -L + 9 && Math.abs(v) <= 4.2 && Math.abs(v) >= (-L - u) * 1.3 && Math.abs(v) <= (-L + 10 - u) * 0.8;
    p.fill(vane, shade);
    p.fill((u, v) => vane(u, v) && p.lit(v), gold);
    p.line(-L + 1, 0, -L + 9, 0, light);
    // Barbed, like the ones he sends down from the sky (arenas/fx/eclipse_warden_arrow).
    const head = within([[1, 0], [-9.5, 4.8], [-6.5, 1], [-6.5, -1], [-9.5, -4.8]]);
    p.fill(head, shade);
    p.fill((u, v) => head(u, v) && p.lit(v), gold);
    p.line(-7, 0, 0, 0, light);
    p.edge(rim);
  },
});

/** Fire with its tongues streaming out behind it. [rim, outside, inside, heart] */
type FireInks = readonly [string, string, string, string];
const tongues = (r: number, long: number, frame: number): Test => (u, v) => {
  if (u > 0) return u * u + v * v <= r * r + r * 0.4;
  const t = -u / long;
  if (t > 1) return false;
  // Two tongues and the gap between them, never the same twice running.
  const beat = Math.sin(t * 8 - frame * 2.1 + (v > 0 ? 1.9 : 0));
  return Math.abs(v) <= (r + 0.2) * (1 - t) ** 0.75 * (1 + (0.3 * beat - 0.18) * Math.min(1, t * 3));
};
const flame = (r: number, long: number, inks: FireInks, more: Partial<Look> = {}): Look => ({
  half: Math.ceil(long + 3),
  frames: 3,
  ms: 70,
  turns: true,
  arc: 0.06,
  bits: [inks[3], inks[2], inks[1], inks[0]],
  trail: Math.round(4 + r),
  drift: -14,
  wide: r,
  paint(p, frame) {
    const [rim, outside, inside, heart] = inks;
    p.fill(tongues(r, long, frame), outside);
    p.fill((u, v) => tongues(r * 0.7, long * 0.62, frame + 1)(u - r * 0.1, v), inside);
    p.fill(round(r * 0.42, r * 0.22), heart);
    p.edge(rim);
  },
  ...more,
});

/** Ice: a crystal with one side in the light. [rim, shade, light, glint] */
const shard = (nose: number, wide: number, inks: FireInks, more: Partial<Look> = {}): Look => ({
  ...still,
  half: Math.ceil(nose + 5),
  arc: 0.06,
  bits: [inks[3], inks[2], inks[1]],
  trail: 5,
  drift: 16,
  wide,
  paint(p) {
    const [rim, shade, light, glint] = inks;
    const whole = kite(nose, nose, wide, nose * 0.2);
    p.fill(whole, shade);
    p.fill((u, v) => p.lit(v) && whole(u, v), light);
    p.line(-nose * 0.55, 0, nose * 0.7, 0, glint);
    p.edge(rim);
  },
  ...more,
});

/** A ball of light with rays that go round. [rim, rays, ball, heart] */
const sun = (r: number, ray: number, inks: FireInks, more: Partial<Look> = {}, rays = 8): Look => ({
  half: Math.ceil(r + ray + 2),
  frames: 4,
  ms: 60,
  turns: false,
  arc: 0.06,
  bits: [inks[3], inks[2], inks[1]],
  trail: 5,
  drift: 0,
  wide: r,
  paint(p, frame) {
    const [rim, ink, ball, heart] = inks;
    for (let i = 0; i < rays; i++) {
      const a = ((i + frame / 4) / rays) * TAU;
      const long = r + (i % 2 ? ray * 0.6 : ray);
      p.line(0, 0, Math.cos(a) * long, Math.sin(a) * long, ink);
    }
    p.fill(round(r), ball);
    p.fill(round(r * 0.6), heart);
    p.edge(rim);
  },
  ...more,
});

/** What a gun spits out: a hot slug with its streak. [rim, streak, metal, glow] */
const slug = (long: number, thick: number, inks: FireInks): Look => ({
  ...still,
  half: long + 13,
  arc: 0,
  bits: [inks[3], inks[2], inks[1]],
  trail: 0,
  wide: 2,
  paint(p) {
    const [rim, streak, metal, glow] = inks;
    p.fill((u, v) => u <= 0 && u >= -long && Math.abs(v) <= thick / 2 && !(u > -1 && Math.abs(v) > thick / 2 - 0.8), metal);
    p.line(-long + 1, 0, 0, 0, glow);
    p.edge(rim);
    for (let i = 0; i < 9; i += i > 4 ? 2 : 1) p.line(-long - 2 - i, 0, -long - 2 - i, 0, i < 3 ? glow : streak);
  },
});

/** A leaf, point first, that flutters. [rim, dark side, light side, rib] */
const leaf = (long: number, wide: number, inks: FireInks, lobes = 0): Look => ({
  half: Math.ceil(long / 2 + 5),
  frames: 4,
  ms: 70,
  turns: true,
  arc: 0.1,
  bits: [inks[2], inks[3], inks[1]],
  trail: 4,
  drift: 10,
  wide: 3,
  paint(p, frame) {
    const [rim, dark, light, rib] = inks;
    const sway = [0, 0.24, 0, -0.24][frame];
    const turn = (test: Test): Test => (u, v) => test(u * Math.cos(sway) + v * Math.sin(sway), v * Math.cos(sway) - u * Math.sin(sway));
    const whole = turn((u, v) => {
      const s = u / long + 0.5;
      if (s < 0 || s > 1) return false;
      return Math.abs(v) <= wide * Math.sin(Math.PI * s ** 0.8) * (1 + lobes * Math.cos(s * TAU * 2.5)) + 0.2;
    });
    p.fill(whole, dark);
    p.fill((u, v) => p.lit(v) && whole(u, v), light);
    const [c, s] = [Math.cos(sway), Math.sin(sway)];
    p.line((-long / 2 - 2) * c, (-long / 2 - 2) * s, long * 0.3 * c, long * 0.3 * s, rib);
    p.edge(rim);
  },
});

const SKULL = [
  ".wwwww.",
  "wwwwwww",
  "wwwwwww",
  "wddwddw",
  "wddwddw",
  "gwwdwwg",
  ".gwwwg.",
  ".wdwdw.",
];
/** Light in the shape of a cross. */
const CROSS = [
  "...eee...",
  "...eye...",
  "..eywye..",
  "eeeywyeee",
  "eyywwwyye",
  "eeeywyeee",
  "..eywye..",
  "..eywye..",
  "..eywye..",
  "..eywye..",
  "...eye...",
  "...eee...",
];

const LIGHTNING: readonly (readonly (readonly [number, number])[])[] = [
  [[10, 0], [5, -3], [4, 2], [-1, -2], [-3, 3], [-7, -1], [-11, 1]],
  [[10, 0], [6, 3], [3, -2], [0, 3], [-4, -2], [-6, 2], [-11, -1]],
  [[10, 0], [5, 2], [4, -3], [-1, 1], [-3, -3], [-7, 2], [-11, 0]],
];
const bolt = (inks: readonly [string, string, string]): Look => ({
  half: 14,
  frames: 3,
  ms: 60,
  turns: true,
  arc: 0,
  bits: [inks[2], inks[1], inks[0]],
  trail: 4,
  drift: 0,
  wide: 4,
  paint(p, frame) {
    const [rim, yellow, white] = inks;
    const way = LIGHTNING[frame];
    for (let i = 1; i < way.length; i++) for (const d of [0, 1]) p.line(way[i - 1][0], way[i - 1][1] + d, way[i][0], way[i][1] + d, yellow);
    for (let i = 1; i < way.length; i++) p.line(way[i - 1][0], way[i - 1][1], way[i][0], way[i][1], white);
    p.edge(rim);
  },
});

/** The star on the Archmage's staff. [rim, ring, sky, gold, heart] */
const magesStar = (r: number, ring: string, sky: string, gold: string, heart: string, rim: string): Look => ({
  half: Math.ceil(r + 3),
  frames: 4,
  ms: 60,
  turns: false,
  arc: 0.06,
  bits: [heart, gold, sky, ring],
  trail: 7,
  drift: 0,
  wide: r * 0.8,
  paint(p, frame) {
    p.fill(round(r), ring);
    p.fill(round(r - 1.2), sky);
    for (let i = 0; i < 4; i++) {
      const a = ((i + frame / 4) / 4) * TAU;
      const [c, s] = [Math.cos(a), Math.sin(a)];
      p.fill((u, v) => {
        const along = u * c + v * s;
        return along >= 0 && along <= r && Math.abs(v * c - u * s) <= 0.42 * (r - along) * 0.75;
      }, gold);
    }
    p.fill(round(r * 0.26), heart);
    p.edge(rim);
  },
});

/** The black sun, with its light round it. [rim, gold, light, dark] */
const eclipse = (r: number, ray: number, inks: FireInks, more: Partial<Look> = {}): Look => ({
  half: Math.ceil(r + ray + 3),
  frames: 4,
  ms: 60,
  turns: false,
  arc: 0.06,
  bits: [inks[2], inks[1], inks[3]],
  trail: 5,
  drift: 0,
  wide: r,
  paint(p, frame) {
    const [rim, gold, light, dark] = inks;
    for (let i = 0; i < 8; i++) {
      const a = ((i + frame / 4) / 8) * TAU;
      const long = r + (i % 2 ? ray * 0.55 : ray);
      p.line(0, 0, Math.cos(a) * long, Math.sin(a) * long, gold);
    }
    p.fill(round(r), gold);
    p.fill(round(r - 0.9), light);
    p.fill(round(r - 1.7), dark);
    p.edge(rim);
  },
  ...more,
});

const FIRE: FireInks = ["#9f3600", "#e86509", "#fb923c", "#fff0c4"];
const ICE: FireInks = ["#1b3f86", "#4a9be0", "#a9e2ff", "#ffffff"];
const GOLD_ARROW: ArrowInks = ["#0a0818", "#fcd34d", "#fff6d0", "#c98f24"];
const DUSK_ARROW: ArrowInks = ["#12082a", "#a855f7", "#ecd9ff", "#6d28d9"];
const VIOLET = ["#f5f0ff", "#a78bfa", "#7c3aed"] as const;
const GOLDEN = ["#fffbe6", "#fcd34d", "#c7943b"] as const;

const KNIFE: Look = {
  ...still, half: 11, tumble: 1.25, arc: 0.08, bits: ["#ffffff", "#a7b4c4", "#66758a"], wide: 2,
  paint(p) {
    p.fill((u, v) => u >= -7 && u <= -2 && Math.abs(v) <= 0.9, "#7a553b");
    p.fill((u, v) => u > -8.6 && u < -6.4 && Math.abs(v) <= 1.1, "#a3e635");
    const blade = within([[7.5, 0], [4, 1.7], [-2, 1.7], [-2, -1.7], [4, -1.7]]);
    p.fill(blade, "#a7b4c4");
    p.fill((u, v) => blade(u, v) && p.lit(v), "#ffffff");
    p.fill((u, v) => Math.abs(u + 2) <= 0.6 && Math.abs(v) <= 2.4, "#475467");
    p.edge("#0a0c12");
  },
};

/** The Cleric's: it shines, it does not spin, and the long rays stay upright. [rim, glow, light, tips, middle] */
const holyStar = ([rim, glow, light, tips, middle]: readonly [string, string, string, string, string]): Look => ({
  ...sun(2.2, 4.6, [rim, glow, light, middle], {}, 4),
  frames: 2, ms: 90,
  paint(p: Paint, frame: number) {
    for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (let i = 0; i <= 6 - frame; i++) {
      p.at(x * i, y * i, i > 3 ? tips : light);
      if (i < 3) for (const d of [-1, 1]) p.at(x * i + y * d, y * i + x * d, light);
    }
    if (frame) for (const [x, y] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) p.at(x * 2, y * 2, tips);
    p.fill(round(1.4), middle);
    p.edge(rim);
  },
});

/** Everything there is to shoot. */
export const LOOKS = {
  // Bows. Each arrow is the one that lay on the string a moment ago.
  arrow_archer: arrow(["#3e2a00", "#ded4b4", "#ffe08a", "#d3a236"], ["#ded4b4", "#e8bf4c", "#8a5a42"]),
  // (The one that pins a leg: red feathers, to be told from the others in the air.)
  arrow_pin: arrow(["#3a0d06", "#ded4b4", "#ffd9c0", "#d8452e"], ["#ffb29c", "#d8452e", "#8a2414"], 3),
  // (As sharp as they get, on the same foe for a while: a white head and a long bright trail.)
  arrow_true: arrow(["#4a2f08", "#ffe9b0", "#ffffff", "#f0b429"], ["#ffffff", "#ffe08a", "#d3a236"], 8),
  arrow_ghost: arrow(["#28144e", "#a78bfa", "#f6f0ff", "#7c4ff0"], VIOLET, 6),
  arrow_ranger: arrow(["#291508", "#c59361", "#f4d6b4", "#b87f52"], ["#e0b48c", "#c59361", "#63350a"]),
  // (The Phantom's, off a string that glows: a dark one with a burning point, and one that is all light.)
  arrow_phantom: arrow(["#0a100e", "#565b69", "#8ff0b0", "#2c9460"], ["#dcffe4", "#55c98a", "#1c6a45"], 3),
  arrow_spirit: arrow(["#0d2a1d", "#55c98a", "#dcffe4", "#2c9460"], ["#dcffe4", "#55c98a", "#2c9460"], 7),
  // (His, off one foe and on to the next: brighter still, and quick to be seen.)
  arrow_glance: arrow(["#0d2a1d", "#8ff0b0", "#ffffff", "#55c98a"], ["#ffffff", "#8ff0b0", "#2c9460"], 8),
  arrow_hunter: arrow(["#1e1b0b", "#a89e7f", "#f4ecd2", "#94875f"], ["#ded4b4", "#a89e7f", "#5b3f26"]),
  arrow_skeleton: arrow(["#392925", "#b58f74", "#dbe2ec", "#7fb8ee"], ["#cbc4b0", "#9bd0ff", "#7a5248"]),
  arrow_light: arrow(["#4a2f08", "#ffe9b0", "#fff6d0", "#f0b429"], GOLDEN, 5),
  arrow_dark: arrow(["#1d1433", "#c4b5fd", "#eadcff", "#7c4ff0"], VIOLET, 5),
  arrow_sun: greatArrow(GOLD_ARROW),
  arrow_dusk: greatArrow(DUSK_ARROW),

  // Fire.
  fire: flame(3.6, 11, FIRE),
  fire_hot: flame(4.8, 15, FIRE),
  fireball: flame(7.2, 22, FIRE, { trail: 16, arc: 0.08 }),
  hellfire: flame(3.8, 12, ["#4a0502", "#d10002", "#ff6832", "#ffd9c0"]),
  imp_flame: flame(2.6, 9, ["#9f3600", "#f97316", "#ffaf7c", "#fff0c4"]),
  imp_coal: flame(2.6, 9, ["#2a1614", "#c24a10", "#f5821f", "#fff0c4"], { bits: ["#141014", "#f5821f"] }),
  lava_gob: flame(4.6, 11, ["#4a1208", "#c44210", "#f5821f", "#ffd76a"], { bits: ["#2a1614", "#f5821f", "#c44210"], drift: 9 }),
  // A handful of it, in one long drop.
  blood_gob: flame(3.6, 10, ["#4a090f", "#7a0f18", "#c01f2a", "#f0545a"], { bits: ["#7a0f18", "#c01f2a", "#4a090f"], drift: 11 }),
  imp_blue: flame(2.6, 9, ["#1d4ed8", "#38bdf8", "#a5f3fc", "#ffffff"]),
  soul: flame(5, 17, ["#3a0057", "#8700bf", "#e03edd", "#fdf0ff"], { drift: -8 }),
  ash_light: flame(4.4, 14, ["#3f4f94", "#7f9cf0", "#c3d3ff", "#ffffff"], { bits: ["#eef4ff", "#9db8ff", "#6e5850", "#d2622a"], drift: 10 }),
  spark: flame(2.8, 10, ["#2a1764", "#7c5cff", "#c4b5fd", "#ffffff"], { drift: 0 }),

  // Ice, and what is cut like it.
  ice: shard(7, 2.8, ICE),
  ice_hard: shard(9, 3.6, ICE, { trail: 8 }),
  frost_blast: {
    ...shard(13, 5, ICE, { trail: 14, half: 19 }),
    paint(p: Paint) {
      const [rim, shade, light, glint] = ICE;
      for (const side of [-1, 1]) {
        const small = within([[3, side * 6.4], [-3, side * 3], [-12, side * 5.6], [-5, side * 7.6]]);
        p.fill(small, side * (p.lit(1) ? 1 : -1) > 0 ? light : shade);
      }
      p.edge(rim);
      const whole = kite(13, 14, 5, 3);
      const core = new Paint(p.half, p.angle);
      core.fill(whole, shade);
      core.fill((u, v) => p.lit(v) && whole(u, v), light);
      core.line(-7, 0, 9, 0, glint);
      core.edge(rim);
      core.px.forEach((n, i) => n && (p.px[i] = n));
    },
  },
  arcane: shard(6, 3, ["#38195d", "#a32fd6", "#d9b3ff", "#ffffff"], { drift: 0 }),
  arcane_missile: {
    ...shard(7.5, 3.8, ["#38195d", "#c026d3", "#f0b8ff", "#ffffff"], { drift: 0, trail: 9, half: 18 }),
    paint(p: Paint) {
      const [rim, shade, light, glint] = ["#38195d", "#c026d3", "#f0b8ff", "#ffffff"];
      const whole = kite(7.5, 7.5, 3.8, 1.5);
      p.fill(whole, shade);
      p.fill((u, v) => p.lit(v) && whole(u, v), light);
      p.line(-4, 0, 5, 0, glint);
      p.edge(rim);
      for (let i = 0; i < 7; i++) if (i % 3 !== 2) p.line(-10 - i, 0, -10 - i, 0, i < 3 ? light : shade);
    },
  },

  // Lightning.
  bolt: bolt(["#6b5600", "#fde047", "#fffbe0"]),

  // Light.
  mage_star: {
    half: 8, frames: 2, ms: 90, turns: false, arc: 0.06, bits: ["#ffffff", "#c4b5fd", "#8b6fd0"], trail: 5, drift: 0, wide: 4,
    // The four points upright, then aslant and shorter: it twinkles.
    paint(p: Paint, frame: number) {
      const long = frame ? 5.2 : 6;
      p.fill((u, v) => {
        const [a, b] = frame ? [(u + v) * Math.SQRT1_2, (v - u) * Math.SQRT1_2] : [u, v];
        return Math.sqrt(Math.abs(a)) + Math.sqrt(Math.abs(b)) <= Math.sqrt(long) + 0.12;
      }, "#c4b5fd");
      p.fill(round(1.9), "#ffffff");
      p.edge("#4f2d79");
    },
  },
  holy_star: holyStar(["#8a5a1a", "#ffd76a", "#fde68a", "#ebc483", "#ffffff"]),
  holy_star_ghost: holyStar(["#4f2d79", "#a78bfa", "#c4b5fd", "#a78bfa", "#ffffff"]),
  holy_cross: {
    half: 8, frames: 2, ms: 90, turns: false, arc: 0.06, bits: ["#ffffff", "#ffe08a", "#e3c06f"], trail: 5, drift: 0, wide: 3,
    paint(p: Paint, frame: number) {
      p.rows(CROSS, { e: "#a8782c", y: "#ffe08a", w: "#ffffff" }, 4, 5);
      for (const [x, y] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) p.at(x * (3 + frame), y * (3 + frame) - 1, "#ffe08a");
    },
  },
  sunlet: sun(3.4, 3.4, ["#8a5f0a", "#ffc53a", "#ffd76a", "#ffffff"]),
  sun: sun(5.2, 4.6, ["#8a5a10", "#fde68a", "#ffe9a0", "#ffffff"]),
  burning_star: sun(6, 5.4, ["#7a3206", "#f0a040", "#ffdc8a", "#ffffff"], { trail: 12, drift: -14, bits: ["#ffffff", "#ffdc8a", "#f0a040", "#c2410c"] }),
  sunbeam: {
    ...still, half: 16, arc: 0, bits: ["#fffbeb", "#fde68a", "#f59e0b"], trail: 5, wide: 2,
    paint(p: Paint) {
      p.fill(within([[5, 0], [1, 2.4], [-12, 0.6], [-12, -0.6], [1, -2.4]]), "#fcd34d");
      p.fill(within([[4, 0], [1, 1.5], [-8, 0.4], [-8, -0.4], [1, -1.5]]), "#fffbeb");
      p.edge("#b45309");
    },
  },

  // Dark magic.
  skull: {
    ...flame(5, 15, ["#2a1650", "#6d3fb0", "#a78bfa", "#ded4ff"]),
    half: 19,
    bits: ["#ded4ff", "#a78bfa", "#6d3fb0"],
    paint(p: Paint, frame: number) {
      p.fill(tongues(6, 15, frame), "#6d3fb0");
      p.fill((u, v) => tongues(5, 10, frame + 1)(u, v), "#a78bfa");
      p.edge("#2a1650");
      p.rows(SKULL, { w: "#f1f4fa", g: "#b9bfd0", d: "#1b1531" }, 3, 4);
    },
  },
  bone: {
    ...still, half: 9, tumble: 2.2, arc: 0.12, bits: ["#ded4b4", "#c4b5fd", "#8158ab"], trail: 6, wide: 3,
    paint(p: Paint) {
      p.fill((u, v) => Math.abs(u) <= 5 && Math.abs(v) <= 1.1, "#b5ab8a");
      p.fill((u, v) => Math.abs(u) <= 5 && Math.abs(v) <= 1.1 && (p.lit(v) || Math.abs(v) < 0.4), "#ded4b4");
      for (const u of [-5.5, 5.5]) for (const v of [-1.7, 1.7]) p.fill((a, b) => (a - u) ** 2 + (b - v) ** 2 <= 2.3, p.lit(v) ? "#efe6cb" : "#c9bf9d");
      p.edge("#1b1531");
    },
  },
  rune: {
    half: 9, frames: 4, ms: 60, turns: false, arc: 0.04, bits: ["#f5f0ff", "#c4b5fd", "#5b3fb0"], trail: 5, drift: 0, wide: 4,
    paint(p: Paint, frame: number) {
      p.fill(round(5.4), "#5b3fb0");
      p.fill(round(4.3), "#1a0c3c");
      const corner = (i: number): [number, number] => {
        const a = ((i + frame / 4) / 3) * TAU - Math.PI / 2;
        return [Math.cos(a) * 4, Math.sin(a) * 4];
      };
      for (let i = 0; i < 3; i++) p.line(...corner(i), ...corner(i + 1), "#d6caff");
      for (let i = 0; i < 3; i++) p.line(...corner(i), ...corner(i), "#ffffff");
      p.edge("#2a1459");
    },
  },
  black_sun: eclipse(4, 3.2, ["#5e4308", "#fcd34d", "#fff3b0", "#07050f"]),
  eclipse: eclipse(6.2, 4.4, ["#5e4308", "#fcb823", "#fffbe6", "#14102e"], { trail: 8 }),
  wail: {
    half: 15, frames: 3, ms: 70, turns: true, arc: 0, bits: ["#eef3ff", "#c3cce0", "#8b93a7"], trail: 0, drift: 0, wide: 5,
    paint(p: Paint, frame: number) {
      const RINGS = [["#eef3ff", 4, 7.5], ["#c3cce0", -1.5, 5.6], ["#8b93a7", -6, 3.8]] as const;
      for (const [ink, at, wide] of RINGS) {
        const u0 = at + frame - 1;
        // Each a piece of a ring that opens out forwards.
        p.fill((u, v) => {
          const d = Math.hypot(u - (u0 - wide), v);
          return u > u0 - wide * 0.55 && Math.abs(d - wide) <= 0.85;
        }, ink);
      }
      p.edge("#2b3245");
    },
  },

  // The Archmage's, and the one of the vault, who is half again as big.
  mage_wheel: magesStar(5.6, "#4760d9", "#93c5fd", "#fcd34d", "#ffffff", "#1a2466"),
  mage_wheel_big: magesStar(8, "#4760d9", "#93c5fd", "#fcd34d", "#ffffff", "#1a2466"),

  // Leaves.
  leaf: leaf(13, 3, ["#25400a", "#5f9128", "#a3e635", "#d9f99d"]),
  leaf_mint: leaf(13, 3.4, ["#1f4d36", "#5fc493", "#d5ffe4", "#ffffff"], 0.28),

  // Iron.
  slug: slug(5, 3, ["#3d2405", "#c98a2a", "#f0b84a", "#fff0c4"]),
  hot_bolt: slug(9, 3, ["#6b2f02", "#f59e0b", "#ffc04a", "#fff6d0"]),
  cannonball: {
    ...still, turns: false, half: 7, arc: 0.1, bits: ["#fff0c4", "#f59e0b", "#8d97a6"], trail: 6, drift: -8, wide: 2,
    paint(p: Paint) {
      p.fill(round(3), "#4a4f5c");
      p.fill((u, v) => round(3)(u, v) && u + v < -0.8, "#747c8c");
      p.at(-1, -1, "#dfe5ee");
      p.edge("#14110f");
    },
  },
  knife: KNIFE,
  knife_poison: { ...KNIFE, bits: ["#d9f99d", "#a3e635", "#4d7c0f"], trail: 7, drift: 14 },
} satisfies Record<string, Look>;

export type LookId = keyof typeof LOOKS;

/** What each of them shoots; those with two forms have one for each. */
export const SHOT_OF: Readonly<Record<string, LookId | { light: LookId; dark: LookId }>> = {
  archer: "arrow_archer",
  ranger: "arrow_ranger",
  visage_ranger: "arrow_ghost",
  visage_cleric: "holy_star_ghost",
  hunter: "arrow_hunter",
  skeleton_archer: "arrow_skeleton",
  raised_archer: "arrow_skeleton",
  mystic_archer: { light: "arrow_light", dark: "arrow_dark" },
  eclipse_warden: { light: "arrow_sun", dark: "arrow_dusk" },
  dusk_warden: { light: "arrow_sun", dark: "arrow_dusk" },
  fire_mage: "fire",
  ice_mage: "ice",
  electric_mage: "bolt",
  arcane_mage: "arcane",
  mage: "mage_star",
  warlock: "hellfire",
  necromancer: "skull",
  archmage: "mage_wheel",
  mirror_image: "mage_wheel",
  healer: "holy_star",
  priest: "holy_cross",
  summoner: "leaf",
  seraph: "sunlet",
  engineer: "slug",
  turret: "cannonball",
  void_imp: "imp_flame",
  rift_imp: "imp_coal",
  lava_spitter: "lava_gob",
  blood_priestess: "blood_gob",
  imp: "imp_blue",
  bonecaller: "bone",
  lich: "soul",
  dryad: "leaf_mint",
  arcane_wisp: "spark",
  cultist: "rune",
  sentry: "hot_bolt",
  light_wisp: "sunbeam",
  eclipse_acolyte: "black_sun",
  eclipse_herald: { light: "sun", dark: "eclipse" },
  grave_chorister: "wail",
  penitent: "ash_light",
  fallen_seraph: "burning_star",
  knife_thrower: "knife",
};
/** …and what flies off the bow that a promotion puts in its hand, by its new body (data/promotions). */
export const RAISED_SHOT: Readonly<Record<string, LookId | undefined>> = { ranger_epic: "arrow_phantom", ranger_legendary: "arrow_spirit" };
/** The same when it carries something: a burn, a frost, poison, or pins a leg. */
export const LOADED: Readonly<Record<string, LookId>> = { archer: "arrow_pin", fire_mage: "fire_hot", ice_mage: "ice_hard", knife_thrower: "knife_poison" };
/** The same when it hits as hard as it can (Steady Aim). */
export const SHARP: Readonly<Record<string, LookId>> = { archer: "arrow_true" };
/** What a spell throws, whoever casts it. */
export const SPELL_SHOT: Readonly<Record<string, LookId>> = { fireball: "fireball", frost_blast: "frost_blast", arcane_barrage: "arcane_missile" };

/** In how many directions a shot is painted. */
export const WAYS = 48;
/** The painting of it, flying that way (`way` of WAYS, clockwise from the right). */
export function paintShot(id: LookId, way: number, frame: number): Paint {
  const look: Look = LOOKS[id];
  const p = new Paint(look.half, look.turns || look.tumble ? (way / WAYS) * TAU : 0);
  look.paint(p, frame);
  return p;
}
