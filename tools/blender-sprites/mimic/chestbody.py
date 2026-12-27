"""The room's chest, shut: model and paint copied from ../chests/tiers.py. Run with TIER already set (see suit() in mimic.py)."""
import math
import numpy as np
from geo import box, shell, ball, tube, h1, rgb

PX = 40.0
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
    "coin": ("551520", "94805a", "c48d30", "ecbf58", "efe3b8"), "scoin": ("3e4553", "6a7483", "99a4b2", "c9d2dc", "ffffff"),
    "g_red": ("4e0f1a", "8f1d2c", "c8323f", "f06a63", "ffc2b0"), "g_blue": ("123250", "1f5c8c", "3e93c9", "86cdf0", "e2f8ff"),
    "g_vio": ("2f1a66", "5a35b4", "8a62ea", "bda0ff", "f3ebff"), "g_grn": ("0f3d2c", "1f7350", "3fae78", "8fe0ae", "e2ffe9"),
    "skin": ("30242b", "594852", "86727a", "b0a0a0", "d8ccc6"), "digit": ("30242b", "594852", "86727a", "b0a0a0", "d8ccc6"),   # the limbs, the fingers
    "nail": ("1a1118", "1a1118", "30242b", "30242b", "594852"), "fang": ("94805a", "94805a", "cdbb86", "efe3b8", "efe3b8"),
    "tongue": ("551520", "862632", "b04a48", "d97a70", "d8ccc6"),
    "g_pnk": ("5a1c50", "9a3a86", "d868b8", "ffb3f0", "fff0fc"),
}
RAMP["inner"] = ("0e0b12", "2b0c15", "551520", "862632", "b04a48")         # not wood: the inside of a mouth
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
    backside()
    teeth()


def backside():
    """What the room never shows: the straps go on round, two hinges, an iron lip on the ends. All of it hidden from the south."""
    yb = -YF
    for s in (-1, 1):
        x0, x1 = sorted((s * X(11), s * X(15)))
        add(box(x0, x1, yb - 0.01, yb + E, 0.0, HB), BAND, name="bstrap")
        add(box(x0 - X(1), x1 + X(1), yb, yb + 2 * E, HB - Z(4), HB), BAND, name="hinge")
        add(box(x0 - X(1), x1 + X(1), yb, yb + 2 * E, HB, HB + Z(3)), BAND, True, "hinge")
        x0, x1 = sorted((s * X(18), s * X(21)))
        add(box(x0, x1, yb - 0.10, yb + E, 0.0, HB), BAND, name="bcorner")
        x0, x1 = sorted((s * X(20), s * X(21)))
        add(box(x0, x1, YF + 0.02, yb - 0.02, HB, HB + Z(2)), BAND, True, "elip")
        add(box(x0, x1, YF + 0.02, yb - 0.02, HB - Z(2), HB), BAND, name="erim")
    add(box(-X(21), X(21), yb - 0.02, yb + E, HB, HB + Z(2)), BAND, True, "blip")
    add(box(-X(20), X(20), yb - 0.01, yb + E * 0.5, HB - Z(2), HB), BAND, name="brim")


# the teeth: (column, length in rows, half width). Upper ones on the lid, lower ones on the box; long, uneven, some crooked
UP_OUT = [(-17.0, 5.0, 1.4, 0.5), (-11.8, 8.0, 1.8, -0.4), (11.6, 6.5, 1.6, 0.5), (17.0, 7.5, 1.7, -0.6)]           # over the lip: seen even when it is shut
UP_IN = [(-3.8, 10.0, 2.0, 0.6), (0.4, 5.0, 1.4, -0.4), (3.9, 8.5, 1.9, -0.5)]        # none before the eyes (columns 6 to 9)
LOW_IN = [(-15.8, 6.5, 1.6, 0.4), (-11.8, 9.0, 1.9, 0.3), (-7.4, 3.2, 1.3, 0.3), (-4.2, 7.0, 1.7, -0.5), (0.0, 4.0, 1.5, 0.3), (4.0, 7.5, 1.7, 0.5), (7.6, 3.0, 1.3, 0.0), (11.4, 9.0, 1.9, -0.4), (15.4, 6.0, 1.6, 0.2)]
SIDE = [(-0.12, 6.5, 1.7), (0.02, 5.5, 1.5)]


def fang(x, y, z, L, w, lean, up, curl=0.0):
    s = 1 if up else -1
    pts = [(x - 0.0, y, z - s * 0.02), (x + X(lean * 0.3), y - curl * 0.4, z + s * Z(L * 0.5)), (x + X(lean), y + curl * 0.2, z + s * Z(L))]
    return tube(pts, lambda q: X(w) * (1.0 - 0.86 * q ** 1.4), 7)


def teeth():
    for x, L, w, l in UP_OUT:
        if TIER == "dragon" and abs(x) < 15: continue                       # its talons are there
        if TIER == "dragon": x = math.copysign(18.8, x)
        add(fang(X(x), YF - E - 0.012, HB + Z(1.0), L, w, l, False, 0.02), "fang", True, "tooth", True)
    for x, L, w, l in UP_IN: add(fang(X(x), YF + 0.045, HB + Z(0.5), L, w, l, False, 0.03), "fang", True, "tooth", True)
    for x, L, w, l in LOW_IN: add(fang(X(x), YF + 0.055, HB - Z(0.5), L, w, l, True, 0.03), "fang", False, "tooth", True)
    for s in (-1, 1):
        for i, (y, L, w) in enumerate(SIDE):
            add(fang(s * X(18.6), y, HB + Z(0.5), L * 0.9, w, 0, False), "fang", True, "tooth", True)
            add(fang(s * X(18.0), y + 0.05, HB - Z(0.5), L, w, 0, True), "fang", False, "tooth", True)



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
    if nm in ("bstrap", "bcorner"):
        zr = np.floor(R[:, 2] * PX * C30 + 1e-3); c = 12 if nm == "bstrap" else 19; face = R[:, 1] > -YF + E - 0.004
        rows = (4, 10) if nm == "bstrap" else (6, 12)
        fix[face & np.isin(zr, rows) & (m == c)] = 4; fix[face & np.isin(zr + 1, rows) & (m == c)] = 1
    if TIER == "dragon" and nm in ("back", "side", "lid"):                    # the scales go all the way round
        zr = np.floor(R[:, 2] * PX * C30 + 1e-3); a = np.floor(R[:, 0] * PX + 1e-4) if nm != "side" else np.floor(R[:, 1] * PX + 1e-4)
        if nm == "lid":
            zr = np.floor(np.arctan2(R[:, 2] - HB, R[:, 1]) * 10.5 + 1e-3)
        k = np.floor(zr / 4); ty = 3 - (zr - 4 * k); tx = (a + 60 + 3 * (k % 2)) % 6
        dark = ((ty == 3) & (tx > 0) & (tx < 5)) | ((ty == 2) & ((tx == 0) | (tx == 5)))
        rest_ = ~front if nm == "lid" else np.ones(n, bool)
        add_ += np.where(dark, -0.72, 0) * rest_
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
    return reg, add_, fix
