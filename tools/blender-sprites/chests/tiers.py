"""The six reward chests, facing SOUTH (square to the camera, like the game's current ones), as 3D objects
ray-cast to hard pixels: same camera height, key light, flat tones and one-pixel outline as the units.

  wooden  oak, iron straps, a brass padlock          arcane     violet, glowing runes that breathe
  silver  riveted steel, engraved lid                dragon     red scales, horns, claws; the lock is an eye
  gold    engraved scrolls                           legendary  ivory and gold, a crown, a star for a lock

RUN  blender -b --factory-startup -P tools/blender-sprites/chests/tiers.py -- --tier dragon
Writes chests/out/tier_<tier>.png, 29 cells of 80x80:  0-7 shut (idle loop)  8-11 rattle  12-20 the lid
swings (its overshoot included)  21-28 open (idle loop). tiers.cjs adds the light and sparks. MOCKUP ONLY.

Detail is painted in the shut chest's own SCREEN pixels: sx = columns from the centre line, sy = rows up from
the ground line of the front face. It is carried by the rest pose, so it turns with the lid.
"""
import math, os, sys, time
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chests import box, shell, ball, tube, png, h1, rotx, rgb, fan

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TIERS = ["wooden", "silver", "gold", "arcane", "dragon", "legendary"]
TIER = ARGV[ARGV.index("--tier") + 1]
QUICK = "--quick" in ARGV
EMPTY = "--empty" in ARGV       # open, with nothing in it: out/tier_<tier>_empty.png, 8 cells (the treasure goblin was here)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
T0 = time.time()
CELL, BOT, K, PX = 80, 71, 4, 40.0
C30, S30 = math.cos(math.radians(30)), 0.5
UP, VIEW = np.array([0, S30, C30]), np.array([0, -C30, S30])
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)
X = lambda n: n / PX                          # n columns
Z = lambda n: n / (PX * C30)                  # n rows up a front face
D, E = 0.50, 0.05                             # depth of the box; how proud the metal stands (one row nearer)
HB, LH = Z(16), 0.235                         # 16 rows of box; the lid's rise
YF = -D / 2                                   # the front face

RAMP = {
    "oak": ("24161a", "40271f", "5f3d28", "825735", "a57848"), "iron": ("16141d", "262733", "3d414f", "626a79", "9aa3b0"),
    "brass": ("33211a", "5a3f22", "836430", "ae8c48", "dcc27e"),
    "steel": ("252a36", "454e5e", "727d8e", "a3aebc", "dde5ec"), "band_s": ("161b27", "283142", "414d61", "64728a", "98a6bb"),
    "gold": ("4a2a14", "85551c", "b8842c", "dfb248", "fae392"), "band_g": ("2c1812", "4e2f19", "775223", "a27a36", "d2ad62"),
    "violet": ("130e1d", "221937", "352853", "4d3c7c", "6c57a4"), "band_a": ("211739", "3d2d70", "5e47a8", "876cd6", "bda6f6"),
    "red": ("1c0a10", "3c1115", "661d1d", "90312a", "bb513a"), "copper": ("33150f", "642a17", "9a4a1f", "cd7429", "f3ad56"),
    "pale": ("3f3363", "6d5c9c", "9d8cca", "cabcee", "f4eeff"), "horn": ("2b1a1a", "57403a", "8b7360", "bda788", "e6d8b8"),
    "ivory": ("574848", "8f7e6e", "c3b49b", "e6dabd", "fdf7e4"),
    "rune": ("3d2d70", "7655d6", "a585ff", "d3c0ff", "ffffff"), "eye": ("8f3312", "d9691c", "ffb52e", "ffe27a", "fffbe0"),
    "star": ("b98a2e", "ffe08a", "fff2c4", "ffffff", "ffffff"), "hole": ("0e0b12",) * 5,
    "coin": ("5e3a18", "8f6022", "c48d30", "ecbf58", "ffeaa6"), "scoin": ("3e4553", "6a7483", "99a4b2", "c9d2dc", "ffffff"),
    "g_red": ("4e0f1a", "8f1d2c", "c8323f", "f06a63", "ffc2b0"), "g_blue": ("123250", "1f5c8c", "3e93c9", "86cdf0", "e2f8ff"),
    "g_vio": ("2f1a66", "5a35b4", "8a62ea", "bda0ff", "f3ebff"), "g_grn": ("0f3d2c", "1f7350", "3fae78", "8fe0ae", "e2ffe9"),
    "g_pnk": ("5a1c50", "9a3a86", "d868b8", "ffb3f0", "fff0fc"),
}
INNER = {"wooden": ("120d14", "1f151a", "33211e", "4d3122", "6b4527"), "silver": ("10121a", "1a1f2b", "2a3242", "3f4b60", "5d6d86"),
         "gold": ("150d10", "28181a", "452a1c", "6b4420", "96642a"), "arcane": ("0e0a17", "1a1230", "2c1f52", "46337e", "6a50b0"),
         "dragon": ("140709", "2a0d10", "4b1815", "7a2c1a", "b04f22"), "legendary": ("1b1216", "3a2620", "6b4a28", "a87c38", "e2b95c")}
RAMP["inner"] = INNER[TIER]
OUTLINE = dict(wooden="150f14", silver="12141c", gold="1c1010", arcane="0f0a18", dragon="16080c", legendary="241712")[TIER]
SKIN = dict(wooden="oak", silver="steel", gold="gold", arcane="violet", dragon="red", legendary="ivory")[TIER]
BAND = dict(wooden="iron", silver="band_s", gold="band_g", arcane="band_a", dragon="copper", legendary="gold")[TIER]
RN = list(RAMP); RI = {n: i for i, n in enumerate(RN)}
COL = np.array([[rgb(c) for c in RAMP[n]] for n in RN])
METAL = np.array([n in ("iron", "steel", "band_s", "gold", "band_g", "band_a", "copper", "brass", "pale", "ivory", "horn", "red") for n in RN])
GLOWS = [RI[n] for n in ("rune", "eye", "star")]
LOOT = [RI[n] for n in ("coin", "scoin", "g_red", "g_blue", "g_vio", "g_grn", "g_pnk")]


# ------------------------------------------------------------------ the parts ---
PARTS = []


def add(geo, reg, lid=False, name="", smooth=False):
    PARTS.append(dict(V=np.array(geo[0], float), F=geo[1], reg=RI[reg], lid=lid, name=name, smooth=smooth))


def lifted(geo): return [(x, y, z + HB) for x, y, z in geo[0]], geo[1]


def barrel(e=0.0, n=18):
    return [(-(D / 2 + e) * math.cos(math.pi * i / n), (LH + e * 0.8) * max(math.sin(math.pi * i / n), 0) ** 0.80) for i in range(n + 1)]


def crown(cz):
    """A real crown: a ring that rises and falls in five points round the front."""
    rx, ry, n = X(7.5), 0.125, 60
    V, F = [], []
    for i in range(n):
        a = 2 * math.pi * i / n; t = (i / n * 10) % 1; pt = 1 - abs(2 * t - 1)
        V += [(rx * math.cos(a), ry * math.sin(a), cz), (rx * 1.10 * math.cos(a), ry * 1.10 * math.sin(a), cz + Z(3.2) + Z(5.0) * pt ** 1.3)]
    for i in range(n):
        a, b = 2 * i, 2 * ((i + 1) % n); F += [(a, b, b + 1), (a, b + 1, a + 1)]
    return V, F


def build():
    t = X(2)
    for s in ("front", "back"):
        y0 = YF if s == "front" else -YF - t
        add(box(-X(20), X(20), y0, y0 + t, 0.0, HB), SKIN, name=s)
    for s in (-1, 1):
        add(box(min(s * X(20), s * X(18)), max(s * X(20), s * X(18)), YF + t, -YF - t, 0.0, HB), SKIN, name="side")
    add(box(-X(18), X(18), YF + t, -YF - t, 0.02, HB - 0.30), "hole", name="floor")
    add(lifted(shell(-X(20), X(20), barrel(), 0.05, True)), SKIN, True, "lid", True)
    # the metal every tier has: a foot, two straps over the lid and down the front, trimmed corners
    add(box(-X(21), X(21), YF - E, -YF + E, 0.0, Z(2)), BAND, name="base")
    claws = TIER == "dragon"
    for s in (-1, 1):
        x0, x1 = sorted((s * X(12), s * X(15))) if TIER == "legendary" else sorted((s * X(11), s * X(15)))
        add(lifted(shell(x0, x1, barrel(E * 0.6), 0.045)), BAND, True, "strap", True)
        if not claws:
            add(box(x0, x1, YF - E, YF + 0.01, 0.0, HB), BAND, name="strap")
        x0, x1 = sorted((s * X(18), s * X(21)))
        add(box(x0, x1, YF - E, YF + 0.10, 0.0, HB), BAND, name="corner")
        add(lifted(shell(x0, x1, barrel(E * 0.6), 0.045)), BAND, True, "corner", True)
        if claws:                                              # talons: over the lip, closing on the front
            for k, cx in enumerate((10.0, 13.0, 16.0)):
                L = (6.6, 8.6, 6.6)[k]
                add(tube([(s * X(cx), YF - 0.02, HB + Z(1.0)), (s * X(cx), YF - 0.075, HB - Z(1.5)), (s * X(cx), YF - 0.080, HB - Z(L * .6)), (s * X(cx + 0.35), YF - 0.05, HB - Z(L))],
                         lambda q: X(1.05) * (1 - 0.50 * q ** 3)), "horn", True, "talon", True)
            hv, hf = tube([(s * X(14.5), 0.02, HB + LH - 0.03), (s * X(17.0), 0.02, HB + LH + 0.10), (s * X(20.0), 0.0, HB + LH + 0.20), (s * X(20.6), -0.03, HB + LH + 0.31)],
                     lambda q: X(2.6) * (1 - 0.80 * q), 10)
            add(([(x, y, max(z, HB + LH - 0.025)) for x, y, z in hv], hf), "horn", True, "horn", True)
    add(box(-X(21), X(21), YF - E, YF + 0.02, HB, HB + Z(2)), BAND, True, "lip")
    if TIER in ("silver", "gold", "legendary", "arcane"):
        add(box(-X(20), X(20), YF - E * 0.5, YF + 0.01, HB - Z(2), HB), BAND, name="rim")
    # the lock
    if TIER == "wooden":
        add(box(-X(3), X(3), YF - 2 * E, YF, HB - Z(2), HB + Z(4)), "iron", True, "hasp")
        add(box(-X(4), X(4), YF - 3 * E, YF - E, Z(5), HB - Z(2)), "brass", name="lock")
    elif TIER in ("silver", "gold", "arcane"):
        m = {"silver": "steel", "gold": "gold", "arcane": "pale"}[TIER]
        add(box(-X(3), X(3), YF - 2 * E, YF, HB - Z(1), HB + Z(4)), m, True, "hasp")
        add(box(-X(5), X(5), YF - 2 * E, YF, Z(4), HB - Z(1)), m, name="lock")
    elif TIER == "dragon":
        add(ball(0, YF - 0.01, Z(9.5), X(8), 0.095, Z(6), 1.0, 20, 10), "red", name="eye", smooth=True)
    else:
        add(ball(0, YF - 0.01, Z(8.5), X(5.6), 0.085, Z(5.6), 1.0, 24, 12), "gold", name="starlock", smooth=True)
        add(crown(HB + LH - 0.012), "gold", True, "crown")
        vv, vf = ball(0, 0, HB + LH + 0.03, X(5.6), 0.10, Z(3.4))
        add(([(x, y, max(z, HB + LH - 0.012)) for x, y, z in vv], vf), "g_red", True, "velvet", True)
    # the loot
    if EMPTY: return
    c = "scoin" if TIER == "silver" else "coin"
    add(ball(0, 0.0, HB - 0.10, X(17.5), 0.215, 0.135), c, name="coins", smooth=True)
    G = {"wooden": [(6, "g_red")], "silver": [(-7, "g_blue"), (8, "coin")], "gold": [(-8, "g_grn"), (1, "g_red"), (9, "g_blue")],
         "arcane": [(-9, "g_vio"), (-2, "g_vio"), (7, "g_vio"), (11, "g_blue")], "dragon": [(-9, "g_red"), (4, "g_red"), (10, "eye")],
         "legendary": [(-11, "g_blue"), (-5, "g_pnk"), (2, "star"), (7, "g_grn"), (12, "g_vio")]}[TIER]
    for gx, gr in G:
        big = TIER == "arcane"
        zc = HB - 0.005 - 0.09 * (gx / 17.5) ** 2
        if big: add(tube([(X(gx), -0.05, zc - 0.05), (X(gx * 1.04), -0.045, zc + 0.07), (X(gx * 1.08), -0.04, zc + 0.15)], lambda q: X(2.0) * (1.10 - q ** 2), 6), gr, name="gem")
        else: add(ball(X(gx), -0.06, zc, X(1.9), 0.045, Z(1.9), 0.8, 8, 6), gr, name="gem", smooth=True)


# -------------------------------------------------------- hand-placed pixels ---
def bits(s): return [r.strip() for r in s.strip().split("\n")]


TRI = bits("""
...#...
..#.#..
..#.#..
.#...#.
.#...#.
#######""")
EYE_R = bits("""
..###..
.#...#.
#..#..#
.#...#.
..###..""")
MOON = bits("""
..####..
.##.....
##......
##......
##......
.##...#.
..####..""")
SCROLL = bits("""
.###..
#...#.
#.#..#
#.##.#
.#...#
....#.
.###..""")
CURL = bits("""
.##.
#..#
#.##
#...
#...
#...
.#..
..##""")
STAR = bits("""
....w....
....w....
...yWy...
..yWWWy..
wwWWWWWww
..yWWWy..
...yWy...
....w....
....w....""")
EYES = {
    "c": """
....dddddd....
..ddyyyyyydd..
.dyyyyooyyyyd.
dyyYyoppoyyyyd
dyyyyoppoyyyyd
dyyyyoppoyyyyd
.dyyyyooyyyyd.
..ddyyyyyydd..
....dddddd....""",
    "h": """
..............
....dddddd....
..dddddddddd..
.ddddddddddd..
dyyyyoppoyyyyd
.dyyyoppoyyyd.
..ddyyooyydd..
....dddddd....
..............""",
    "x": """
..............
..............
...dddddddd...
.dddddddddddd.
dddddddddddddd
.kkkkkkkkkkkk.
...dddddddd...
..............
..............""",
}
EYES = {k: bits(v) for k, v in EYES.items()}


def look(rows, dx):                      # slide the iris and slit sideways
    out = []
    for r in rows:
        i = [j for j, c in enumerate(r) if c in "op"]
        if not i: out.append(r); continue
        base = ["y" if c in "op" else c for c in r]
        for j in i:
            if base[j + dx] != "d": base[j + dx] = r[j]
        out.append("".join(base))
    return out


EYES["l"], EYES["r"] = look(EYES["c"], -2), look(EYES["c"], 2)


def stamp(rows, left, top, sx, sy):
    """Which character of the picture lies on each sample ('' off it). left = its first column, top = its top row (sy)."""
    c, r = (sx - left).astype(int), (top - sy).astype(int)
    ok = (r >= 0) & (r < len(rows)) & (c >= 0) & (c < len(rows[0]))
    g = np.array([list(x) for x in rows])
    out = np.full(len(sx), ".")
    out[ok] = g[r[ok], c[ok]]
    return out


def paint(nm, R, front, reg, ph):
    """-> region, tone nudge, fixed tone (-1 = lit as usual)"""
    n = len(R); add_, fix = np.zeros(n), np.full(n, -1)
    sx = np.floor(R[:, 0] * PX + 1e-4)
    sy = np.floor(R[:, 2] * PX * C30 + (R[:, 1] - YF) * PX * S30 + 1e-3)
    m = np.where(sx >= 0, sx, -1 - sx)                                    # columns out from the centre line
    skin = nm in ("front", "side", "lid", "back")
    def put(mask, region=None, tone=None, nudge=None):
        mask = mask & front
        if region is not None: reg[mask] = RI[region]
        if tone is not None: fix[mask] = tone
        if nudge is not None: add_[mask] += nudge
    if skin and TIER == "wooden":
        row = sy if nm != "side" else np.floor(R[:, 2] * PX * C30)
        seam = np.isin(row, (5, 10, 21, 25, 29))
        add_ += np.where(seam, -0.75, 0)
        board = np.digitize(row, (5, 10, 16, 21, 25, 29)) * 7.0
        g = h1(np.floor((sx + h1(row + 3) * 23) / 7) + row * 5 + board)
        add_ += np.where(seam, 0, np.where(g > 0.82, 0.17, np.where(g < 0.18, -0.34, 0)))
    if skin and TIER == "silver":
        add_ += np.where((sx + sy) % 23 < 2, 0.42, np.where((sx + sy) % 23 == 3, 0.42, 0)) * front       # brushed glare
        if nm == "front": put(np.isin(sy, (4, 8, 12)) & (m == 16), "band_s", 0); put(np.isin(sy, (5, 9, 13)) & (m == 16), "steel", 4)
        if nm == "lid":
            r = np.hypot((sx + 0.5), (sy - 14) * 1.15); put((np.abs(r - 11.2) < 0.55) & (m < 10), None, 1); put((np.abs(r - 12.3) < 0.5) & (m < 10), None, 4)
    if skin and TIER == "gold":
        if nm == "front":
            for left, rows in ((-11, SCROLL), (5, [r[::-1] for r in SCROLL])):
                put(stamp(rows, left, 11, sx, sy) == "#", None, 1); hi = stamp(rows, left, 10, sx, sy) == "#"
                put(hi & (fix != 1), None, 4)
        if nm == "lid":
            r = np.hypot((sx + 0.5), (sy - 14) * 1.15); put((np.abs(r - 11.2) < 0.55) & (m < 10), None, 1); put((np.abs(r - 12.3) < 0.5) & (m < 10), None, 4)
            put((sy == 20) & (m % 3 == 1) & (m > 3), None, 4)
    if skin and TIER == "arcane":
        g = h1(np.floor((sx + sy * 0.6) / 4) + np.floor(sy / 3) * 7); add_ += np.where(g > 0.86, 0.22, np.where(g < 0.14, -0.3, 0))
        gl = ph["rune"]
        if nm == "front":
            on = (stamp(TRI, -12, 11, sx, sy) == "#") & (sx > -12) | (stamp(EYE_R, 5, 10, sx, sy) == "#") & (sx < 11)
            put(on, "rune", gl)
        if nm == "lid": put(stamp(MOON, -4, 28, sx, sy) == "#", "rune", gl)
    if skin and TIER == "dragon":
        k = np.floor(sy / 4); ty = 3 - (sy - 4 * k); tx = (sx + 60 + 3 * (k % 2)) % 6
        dark = ((ty == 3) & (tx > 0) & (tx < 5)) | ((ty == 2) & ((tx == 0) | (tx == 5)))
        lite = ((ty == 1) & ((tx == 1) | (tx == 2))) | ((ty == 2) & (tx == 1))
        add_ += np.where(dark, -0.72, np.where(lite, 0.30, 0)) * front
    if skin and TIER == "legendary":
        if nm == "front":                                                 # a curl of gold either side of the star
            add_ += 0.26
            put(stamp(CURL, 7, 11, m, sy) == "#", "gold", 2)
        if nm == "lid":
            put((np.abs(np.hypot(sx + 0.5 - np.sign(sx + 0.5) * 7, sy - 22) - 2.8) < 0.5) & (m < 11) & (m > 2), "gold", 2)
            put((m == 7) & (sy == 22), "g_blue", 3)
            put(m + np.abs(sy - 21) < 2.5, "g_red", 2); put((sx == -1) & (sy == 22), "g_red", 4)
    if nm in ("strap", "corner"):
        rv = np.isin(sy, (3, 9, 13, 20, 26)) if nm == "strap" else np.isin(sy, (6, 12, 23))
        c = 12 if nm == "strap" else 19
        put(rv & (m == c) , None, 4)
        put(np.isin(sy + 1, (3, 9, 13, 20, 26) if nm == "strap" else (6, 12, 23)) & (m == c), None, 1)
        if nm == "strap" and TIER != "wooden": put((m == 14) & (sx > 0) | (m == 14) & (sx < 0), None, None, -0.10)
    if nm == "lock":
        top = {"wooden": 8, "silver": 10, "gold": 10, "arcane": 10}[TIER]
        key = ((m < 1) & (sy <= top) & (sy > top - 5)) | ((m < 2) & np.isin(sy, (top, top - 1)))
        put(key, "rune" if TIER == "arcane" and ph["rune"] > 3 else "hole", 1 if TIER == "arcane" and ph["rune"] > 3 else 0)
    if nm == "eye":
        s = stamp(EYES[ph["eye"]], -7, 13, sx, sy)
        put(s == "d", "red", 0); put(s == "k", "hole", 0); put(s == "y", "eye", 2); put(s == "Y", "eye", 4); put(s == "o", "eye", 1); put(s == "p", "hole", 0)
    if nm == "starlock":
        s = stamp(STAR, -5, 12, sx, sy)
        s2 = stamp(STAR, -4, 12, sx, sy)                                  # an even box: the star's middle column is two wide
        for q in (s, s2):
            put(q == "y", "star", 0)
        for q in (s, s2):
            put(q == "w", "star", 1 + ph["star"]); put(q == "W", "star", 2)
        put((m < 1) & (np.abs(sy - 8) < 1), "star", 3)
    if nm == "crown":
        z = (R[:, 2] - HB - LH) * PX * C30
        add_ += 0.26
        for c, g in ((-5, "g_blue"), (-1, "g_pnk"), (0, "g_pnk"), (4, "g_grn")): put((sx == c) & (z > 0.6) & (z < 2.4), g, 3)
        put((z >= 2.6) & (z < 3.4), None, 1)
    if nm == "horn": add_ += 0.30
    if nm == "coins":
        g = h1(np.floor(sx / 2 + (np.floor(sy / 2) % 2) * 0.5) * 7 + np.floor(sy / 1.0) * 13)
        add_ += np.where(g > 0.76, 0.55, np.where(g < 0.22, -0.80, np.where(g < 0.48, -0.20, 0)))
    return reg, add_, fix


# -------------------------------------------------------------------- render ---
def knock(img, dx, dy): return np.roll(np.roll(img, dx, 1), dy, 0)


def render(lid_deg=0, dx=0.0, roll=0.0, glow=0.0, ph=None):
    ph = ph or dict(rune=2, eye="c", star=0)
    hinge = np.array([0, -YF, HB]); LM = rotx(-math.radians(lid_deg))
    RM = np.array([[math.cos(roll), 0, math.sin(roll)], [0, 1, 0], [-math.sin(roll), 0, math.cos(roll)]])
    V, F, own, RV, off = [], [], [], [], 0
    for i, p in enumerate(PARTS):
        R = p["V"]; Q = (R - hinge) @ LM.T + hinge if p["lid"] else R
        V.append(Q @ RM.T + [dx / PX, 0, 0]); RV.append(R); F += [tuple(int(j) + off for j in f) for f in p["F"]]
        own += [i] * len(p["F"]); off += len(R)
    V, RV, own, F = np.vstack(V), np.vstack(RV), np.array(own), np.array(F)
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    def normals(P):
        A = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P)
        for k in range(3): np.add.at(N, F[:, k], A)
        nz = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
        return nz(A), nz(N)
    TN, VN = normals(V); TR, VR = normals(RV)
    base = YF * S30 - 1 / PX
    N = CELL * K; hit = np.full((N, N), -1); dep = np.zeros((N, N)); pos = np.zeros((N, N, 3)); d = tuple(-VIEW)
    for r in range(8 * K, 78 * K):
        u = (BOT + 1 - (r + 0.5) / K) / PX + base
        for q in range(12 * K, 68 * K):
            o = ((q + 0.5) / K - 40) / PX * np.array([1.0, 0, 0]) + u * UP + VIEW * 6
            loc, _, idx, dist = tree.ray_cast(tuple(o), d)
            if idx is not None: hit[r, q], dep[r, q], pos[r, q] = idx, dist, loc
    on = hit >= 0; idx, P = hit[on], pos[on]; o = own[idx]; tri = F[idx]
    a, v0, v1 = V[tri[:, 0]], V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]; v2 = P - a
    d00, d01, d11, d20, d21 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1), (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-14); bv, bw = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    B = np.stack([1 - bv - bw, bv, bw], 1); lerp = lambda A: (B[:, :, None] * A[tri]).sum(1)
    rest = lerp(RV); sm = np.array([p["smooth"] for p in PARTS])[o][:, None]
    nz = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    nn, rn = nz(np.where(sm, lerp(VN), TN[idx])), nz(np.where(sm, lerp(VR), TR[idx]))
    flip = (nn @ VIEW) < 0; nn[flip] *= -1; rn[flip] *= -1
    fl, fr_ = TN[idx].copy(), TR[idx].copy(); fk = (fl @ VIEW) < 0; fl[fk] *= -1; fr_[fk] *= -1          # the flat faces: what decides inside from outside
    out_ = fr_[:, 1] * rest[:, 1] + fr_[:, 2] * (rest[:, 2] - HB); LID_ = np.array([p["name"] in ("lid", "strap", "corner") for p in PARTS])[o]
    flat = LID_ & np.array([p["lid"] for p in PARTS])[o] & ((out_ < 0.02) | (np.abs(fr_[:, 0]) > 0.5)); nn[flat] = fl[flat]; rn[flat] = fr_[flat]
    nl = nn @ KEY
    sh = np.array([nl[i] > 0.05 and tree.ray_cast(tuple(P[i] + nn[i] * 0.012 + KEY * 0.01), tuple(KEY), 3.0)[2] is not None for i in range(len(P))])
    reg = np.array([p["reg"] for p in PARTS])[o].copy(); names = np.array([p["name"] for p in PARTS])[o]; lidp = np.array([p["lid"] for p in PARTS])[o]
    add_, fix = np.zeros(len(P)), np.full(len(P), -1)
    front = (rn @ VIEW) > 0.02
    for nm in set(names):
        m = names == nm; reg[m], add_[m], fix[m] = paint(nm, rest[m], front[m], reg[m].copy(), ph)
    inner = lidp & np.isin(names, ("lid", "strap", "corner")) & ((rn[:, 1] * rest[:, 1] + rn[:, 2] * (rest[:, 2] - HB) < -0.01) | (rn[:, 0] * rest[:, 0] < -0.3))
    inside = np.isin(names, ("front", "back", "side")) & (np.abs(rest[:, 0]) < X(18.2)) & (np.abs(rest[:, 1]) < -YF - X(1.8)) & (rn[:, 2] < 0.5)
    dk = inner & ((np.abs(rest[:, 1]) + 0.05) % 0.160 < 0.9 / PX)
    reg[inner | inside] = RI["inner"]; add_[inner | inside] = 0; fix[inner | inside] = -1
    rim = lidp & np.isin(names, ("lid", "strap", "corner", "lip")) & (rn[:, 2] < -0.9) & (rest[:, 2] < HB + 0.004)
    reg[rim] = RI[BAND]; add_[rim] = 0; fix[rim] = 1
    e = nl + add_; tone = 1.0 + (e > 0.12) + (e > 0.665) + (e > np.where(METAL[reg], 0.845, 0.93)) - (e < -0.42)
    loot = np.isin(reg, LOOT) | np.isin(names, ("base", "talon", "horn", "crown"))      # no cast shadow on these: it only makes blotches
    tone = np.where(sh & ~loot, np.minimum(tone, 1.0 + (nl > 0.5)), tone)
    if glow > 0:
        warm = np.where(inner, (rest[:, 1] > 0.05) * 1.0 + (rest[:, 1] > -0.11) * 1.0, 2.0)
        tone = np.where(inner | inside, 1 + warm * glow, tone); tone = np.where(dk, tone - 1, tone)
    tone = np.where(fix >= 0, fix, tone)
    tone = np.clip(np.round(tone), 0, 4).astype(int)
    img = np.zeros((CELL, CELL, 4), np.uint8); G = -np.ones((N, N), int); G[on] = np.arange(len(P))
    PO, PR, PT, PD, PF = -np.ones((CELL, CELL), int), np.zeros((CELL, CELL), int), np.zeros((CELL, CELL), int), np.zeros((CELL, CELL)), np.zeros((CELL, CELL), bool)
    dd = dep[on]
    for r in range(8, 78):
        for q in range(12, 68):
            s = G[r * K:r * K + K, q * K:q * K + K].ravel(); s = s[s >= 0]
            if len(s) * 2 < K * K: continue
            w = np.bincount(reg[s], minlength=len(RN)).astype(float); w[GLOWS] *= 1.5; w[RI["hole"]] *= 1.2
            g = int(w.argmax()); ss = s[reg[s] == g]; t = int(np.bincount(tone[ss], minlength=5).argmax())
            PR[r, q], PT[r, q], PO[r, q], PD[r, q] = g, t, np.bincount(o[ss]).argmax(), dd[ss].mean(); PF[r, q] = (fix[ss] >= 0).mean() > 0.5
            img[r, q, :3], img[r, q, 3] = COL[g, t], 255
    keep = set(LOOT + GLOWS + [RI["hole"]])
    for r in range(8, 78):
        for q in range(12, 68):
            if PO[r, q] < 0 or PR[r, q] in keep or PF[r, q]: continue
            for dr, dq in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                if PO[r + dr, q + dq] >= 0 and PO[r + dr, q + dq] != PO[r, q] and PD[r, q] - PD[r + dr, q + dq] > 0.018:
                    img[r, q, :3] = COL[PR[r, q], max(PT[r, q] - 1, 0)]; break
    op = img[:, :, 3] > 0; ol = np.zeros_like(op)
    ol[1:] |= op[:-1]; ol[:-1] |= op[1:]; ol[:, 1:] |= op[:, :-1]; ol[:, :-1] |= op[:, 1:]; ol &= ~op
    img[ol] = rgb(OUTLINE) + (255,)
    return img


build()
back = lambda t: 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2                 # the game's lid ease
RUNE = [1, 1, 2, 3, 3, 3, 2, 1]; LOOK = ["c", "c", "l", "l", "c", "r", "h", "x"]; STARS = [0, 0, 0, 1, 2, 1, 0, 0]
alive = TIER in ("arcane", "dragon", "legendary")
P_ = lambda i: dict(rune=RUNE[i], eye=LOOK[i], star=STARS[i])
HOT = dict(rune=4, eye="c", star=2)
if EMPTY:
    fr = [render(106, 0, 0, 0, dict(rune=max(1, RUNE[i] - 1), eye=LOOK[i], star=0)) for i in range(8)] if alive else [render(106)] * 8
elif QUICK:
    fr = [render(ph=P_(3)), render(lid_deg=60, glow=1, ph=HOT), render(lid_deg=106, glow=1, ph=HOT)]
else:
    fr = [render(ph=P_(i)) for i in range(8)] if alive else [render()] * 8
    fr += [knock(render(l, 0, 0, g, HOT), dx, dy) for l, dx, dy, g in ((0, -1, 0, 0), (5, 1, -1, 0.5), (0, 1, 0, 0), (9, 0, -2, 1))]
    fr += [render(106 * back(i / 9), 0, 0, min(1, i / 4), HOT) for i in range(1, 10)]
    fr += [render(106, 0, 0, 1, dict(rune=max(2, RUNE[i]), eye=LOOK[i], star=STARS[i])) for i in range(8)] if alive else [fr[-1]] * 8
os.makedirs(OUT, exist_ok=True)
png(os.path.join(OUT, f"tier_{TIER}{'_empty' if EMPTY else '_quick' if QUICK else ''}.png"), np.concatenate(fr, axis=1))
box_ = lambda f: "%dx%d top %d bottom %d" % (np.ptp(np.nonzero(f[:, :, 3])[1]) + 1, np.ptp(np.nonzero(f[:, :, 3])[0]) + 1, np.nonzero(f[:, :, 3])[0].min(), np.nonzero(f[:, :, 3])[0].max())
print(f"[tiers] {TIER}: shut {box_(fr[0])}; open {box_(fr[-1])}; {len({tuple(p) for f in fr for p in f[f[:, :, 3] > 0][:, :3].tolist()})} colours, {time.time() - T0:.0f}s", flush=True)
