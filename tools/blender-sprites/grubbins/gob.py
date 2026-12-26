"""Grubbins himself: one goblin, three outfits (baron, pedlar, king). MOCKUP.
Origin = the middle of his seat/hips, on the ground line of whatever he stands or sits behind. Units are art pixels.
RUN  blender -b --factory-startup -P gob.py      -> out/gob_test.png (the three, three times: rest, breath, pleased)"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *

GP = {"k": "0b090d", "d": "171f12", "s": "47591f", "S": "6b7c2b", "l": "949c3d", "L": "c4c266", "y": "d9691c", "Y": "ffc24a", "W": "fff0b8",
      "g": "6f4a1f", "G": "d9ab48", "H": "fbe392", "w": "f6ecd0", "c": "bda788", "m": "2a0d12", "r": "6a1c22", "b": "24404e", "B": "86b8c4"}
# his eyes: heavy lids, an amber iris, a slit of a pupil. (left eye of the picture; the right one is flipped)
EYE = {"open": ["kkkkk..", "kSSSkk.", "kYWkYyk", ".kYkyk.", "..kkk.."],
       "blink": ["......", "kkkkk..", "kSSSSkk", ".kkkkk.", "......."],
       "glad": [".kkkk..", "kSSSSk.", "kkkkkkk", "kWYYyk.", ".kkkk.."]}
# the R forms are for the right eye of the picture, whose art is drawn flipped: both pupils go the same way
EYE.update({"side": ["kkkkk..", "kSSSkk.", "kYkWYyk", ".kkYyk.", "..kkk.."], "sideR": ["kkkkk..", "kSSSkk.", "kYWYkyk", ".kYykk.", "..kkk.."],
            "up": ["kkkkk..", "kYkYkk.", "kYkWYyk", ".kYYyk.", "..kkk.."], "upR": ["kkkkk..", "kSYkYk.", "kYWYkyk", ".kYYyk.", "..kkk.."]})
MONO = ["..gGGg..", ".GHk.kG.", "GH.....g", "G......g", "G......g", ".G....g.", "..gggg.."]
GRIN = ["k.............k", "kkk.........kkk", ".kwkkkkkkkkkwk.", "..kwkwkwkGkwk..", "...kkkkkkkkk..."]
GRIN2 = ["kk...........kk", "kkkkkkkkkkkkkkk", ".kwkwkwkwkGkwk.", ".kmmmmmmmmmmmk.", "..kwkwkwkwkwk..", "...kkkkkkkkk..."]


# ---- the coin flip, in seconds: a dip, a flick of the thumb, the coin up and over, an open palm, a snatch, and back to showing it off
HOLD = [[(-1.5, -2, 2), (-3.4, -4.6, 4.0), (-1.6, -7.0, 6.0)], [(1.5, -2.4, 2.4), (0.4, -5.6, 4.2), (1.2, -7.4, 6.2)], [(3.5, -2.2, 1.6), (4.2, -5.0, 3.4), (4.2, -6.8, 5.4)], [(4.0, 0, 0.6), (6.4, -2.0, 2.8), (6.4, -5.0, 6.2)]]
FIST = [[(-3.4, -2.6, 1.8), (-3.8, -6.2, 0.8), (-3.2, -5.0, -2.2)], [(-0.4, -3.0, 2.0), (-0.6, -7.0, 0.8), (-0.4, -5.6, -2.4)], [(2.6, -2.6, 1.8), (2.8, -6.4, 0.6), (2.6, -5.2, -2.2)], [(4.2, -0.6, 2.0), (3.2, -3.0, 4.6), (-0.4, -4.4, 4.4)]]
FLICK = FIST[:3] + [[(4.0, -0.6, 2.0), (3.4, -2.4, 6.0), (1.8, -3.2, 10.2)]]
OPEN = [[(-3.0, -2.2, 1.0), (-6.2, -4.6, 1.8), (-8.4, -6.0, 4.2)], [(-1.0, -3.2, 1.0), (-2.8, -7.4, 1.0), (-3.6, -10.0, 2.8)], [(1.8, -3.2, 1.0), (2.0, -7.6, 1.0), (2.2, -10.0, 2.8)], [(4.0, -0.6, 1.0), (7.2, -2.6, 2.2), (8.8, -4.0, 5.0)]]
SHOW, THUMB, PALM = ((1.0, -5.6, 9.2), 8), ((0.6, -4.4, 6.8), 62), ((0.0, -5.0, 4.6), 70); IN = ((0.4, -3.6, 3.4), 40)     # the coin in the hand: where, how far tipped back
UP, DOWN, CATCH = 0.36, 1.20, 1.24                                                      # leaves the thumb, meets the palm, is closed in
FLIP_T = 1.80
#        time   z     fingers      nod turn  lift
KEYS = [(0.00, 0.0, HOLD, 16, 0, 0.0), (0.16, -2.2, FIST, 19, -7, -0.3), (0.31, -5.0, FIST, 20, -8, -0.8), (0.40, 4.6, FLICK, 15, -8, 0.8), (0.50, 5.6, FLICK, 9, -8, 0.9),
        (0.72, 1.6, OPEN, 5, -8, 0.4), (0.95, -0.6, OPEN, 7, -8, 0.0), (1.10, 0.6, OPEN, 13, -8, 0.0), (1.19, 2.6, OPEN, 17, -8, 0.3), (1.27, -3.6, FIST, 20, -8, -0.6), (1.34, -4.8, FIST, 19, -7, -0.8),
        (1.50, -2.0, FIST, 17, -4, 0.0), (1.70, 0.8, HOLD, 16, -1, 0.0), (1.80, 0.0, HOLD, 16, 0, 0.0)]


def flip_at(u):
    i = max(j for j, k in enumerate(KEYS[:-1]) if k[0] <= u + 1e-9); a, b = KEYS[i], KEYS[i + 1]; k = min((u - a[0]) / (b[0] - a[0]), 1); e = k * k if i == 2 else k * k * (3 - 2 * k)
    m = lambda n: a[n] + (b[n] - a[n]) * e
    return dict(z=m(1), fingers=(np.array(a[2]) + (np.array(b[2]) - np.array(a[2])) * e).tolist(), pitch=m(3), yaw=m(4), breath=m(5))


def coin3(sc, p, tip, spin=0.0):
    geo = loft([(-.8, 4.2, 4.2, 0, 0, 2), (.8, 4.2, 4.2, 0, 0, 2)], 18)
    sc.add(move(geo, *p, R=rot("x", 90 - tip - spin)), "coin", "coinf", "coinf", False, rest=geo[0], ink=True, cast=False, boost=0.0,
           paint=lambda R, N, P: dict(add=np.where(np.abs(np.hypot(R[:, 0], R[:, 1]) - 3.0) < 0.45, -0.20, 0.0)))


def goblin(sc, at, look="baron", breath=0.0, ear=0.0, pitch=16.0, yaw=0.0, pose="counter", face="open", hand=0.0, tap=0, flip=None):
    fl = None
    if flip is not None:
        fl = flip_at(flip); pitch, yaw, breath, hand = fl["pitch"], fl["yaw"], fl["breath"], fl["z"]
        face = "side" if flip < 0.40 else "up" if flip < 1.02 else "side" if flip < 1.24 else "glad"
        if flip < 0.06: face = "open"
    O = np.array(at, float); B = O + [0, 0, breath]
    g = "gob"
    def add(geo, mat, name, smooth=True, o=B, **k): sc.add(move(geo, *o), mat, g, name, smooth, ink=True, rest=k.pop("rest", geo[0]), **k)

    # ------------------------------------------------------------- the body
    coat = {"baron": "velvet", "pedlar": "cloak", "king": "velvet"}[look]
    cp = {"baron": cloth(0, 9, 0.08), "pedlar": patches("cloak", "cloak2"), "king": cloth(0, 9, 0.08)}[look]
    add(loft([(-18, 21, 15, 0, 0, 2.3), (-6, 22.5, 16.5, 0, -1, 2.3), (6, 22, 15.5, 0, -1, 2.3), (15, 21, 13, 0, 0, 2.2), (22, 17.5, 11, 0, 0, 2.1), (27, 10, 8, 0, -1, 2)]), coat, "coat", paint=cp, boost=-0.02)
    for sx in (-1, 1): add(ball(sx * 17.5, 0, 17.5, 8.5, 8.5, 7.5), coat, "shoulder", paint=cp)

    if look == "baron":
        # waistcoat, shirt front, lapels, buttons
        add(loft([(-18, 11, 6, 0, -12.0, 2.6), (4, 11.5, 6, 0, -12.2, 2.6), (14, 9.5, 5, 0, -9.0, 2.4), (22, 5, 4, 0, -6.5, 2)]), "velvet2", "vest", paint=lambda R, N, P: dict(
            mat=np.where((np.abs(R[:, 0]) < 1.2) & (np.mod(R[:, 2] + 16, 6.4) < 2.2), MI["gold"], MI["velvet2"]), add=np.where(np.mod(R[:, 0] + 100, 4) < 1, -0.12, 0.05)))
        add(ball(0, -9.5, 20.0, 6.0, 5.0, 5.0), "linen", "cravat", paint=cloth(0, 4, 0.2)); add(ball(0, -13.5, 14.5, 4.0, 2.5, 5.0), "linen", "cravat2", paint=cloth(0, 3.4, 0.2))
        for sx in (-1, 1):
            add(tube([(sx * 9.5, -8, 25), (sx * 15, -11.0, 16), (sx * 14.0, -15.5, 4), (sx * 11.5, -17.0, -10)], lambda t: 4.6 - 2.2 * t, flat=0.5), "velvet", "lapel", boost=0.10, line=0.8)
            add(tube([(sx * 7.0, -9.5, 24), (sx * 11.4, -14.4, 14), (sx * 11.0, -17.8, 3), (sx * 9.6, -18.4, -10)], 0.85, 6), "gold", "trim", boost=0.0)
            add(tube([(sx * 5, -9, 23), (sx * 12, -4, 25.5), (sx * 12.5, 4, 27)], lambda t: 4.4, 10, flat=0.7), "velvet", "collar", boost=0.12, line=0.8)
    if look == "pedlar":
        add(tube([(-13, -9, 23), (-4, -14.5, 14), (8, -17.5, 3), (15, -15, -10)], 2.2, flat=0.5), "leather", "strap", boost=0.05)
        add(box(2, 7, -19.5, -16.5, 4, 9), "gold", "buckle", False)
        add(ball(-9, -17, -5, 5, 3.5, 5.5), "leather", "pouch"); add(ring((-9, -20.2, -2), 1.6, .7), "gold", "pouchring")
    if look in ("baron", "king"):                                                            # the chain and its great medal
        ch = curve([(-13, -9.5, 22), (-9, -15.5, 11), (0, -19.0, 5), (9, -15.5, 11), (13, -9.5, 22)], 6)
        edge = lambda z: 99.0
        if look == "baron":                                                                  # it lies on the waistcoat and slips in under the gold-edged lapels
            ch = curve([(-15, -7.0, 21), (-10.5, -12.0, 14.5), (-5.2, -16.6, 8.0), (0, -19.0, 5), (5.2, -16.6, 8.0), (10.5, -12.0, 14.5), (15, -7.0, 21)], 4)
            edge = lambda z: float(np.interp(z, [3, 14, 24], [11.0, 11.4, 7.0]))              # where the trim runs
        for i, p in enumerate(ch):
            over = abs(p[0]) - edge(p[2])
            if over > 0.4: continue                                                          # under the cloth: nothing to draw
            add(ball(p[0], p[1] - .6, p[2], 1.7, 1.4, 1.5 if i % 2 else 1.2, U=8, Vn=6), "gold", f"chain{i % 2}", boost=((0.10 if i % 2 else -0.16) if look == "baron" else (0.08 if i % 2 else -0.08)) - (0.10 if over > -1.3 else 0), line=0.5 if look == "baron" else 1.2)
        add(ball(0, -19.8, 1.0, 5.2, 1.8, 5.4), "gold", "medal", paint=lambda R, N, P: dict(mat=np.where(np.hypot(R[:, 0], R[:, 2] - 1) < 2.0, MI["red"], MI["gold"]), add=np.where(np.abs(np.hypot(R[:, 0], R[:, 2] - 1) - 3.1) < 0.6, -0.3, 0.05)))
    if look == "king":
        add(loft([(-18, 11, 6, 0, -12.0, 2.6), (4, 11.5, 6, 0, -12.2, 2.6), (14, 9.5, 5, 0, -9.0, 2.4)]), "velvet2", "vest")
        for i in range(9):                                                                   # the fur mantle, in shaggy locks
            a = math.radians(200 + i * 17.5); add(ball(20 * math.cos(a), 3 + 13.5 * math.sin(a), 19.5 - abs(i - 4) * -0.2, 7.2, 6.0, 6.8), "fur", f"mantle{i}", paint=tufts(i), line=0.6)
        for sx in (-1, 1): add(ball(sx * 21, 2, 17, 8, 8.5, 8.0), "fur", f"mantle_s{sx}", paint=tufts(sx), line=0.6)

    # ------------------------------------------------------------- the head
    A = rot("z", yaw) @ rot("x", -pitch); HO = B + [0, -7.5, 25.0]                          # head pivot: the root of the jaw
    def H(geo, mat, name, smooth=True, **k): sc.add(move(geo, *HO, R=A), mat, g, name, smooth, ink=True, rest=geo[0], **k)
    deep = -0.30 if look == "pedlar" else 0.0                                               # the hood's shadow, down to his eyes
    freck = lambda R, N, P: dict(add=deep * np.clip((R[:, 2] - 9) / 7, 0, 1) + np.where(h1(np.floor(R[:, 0] / 2) * 3.7 + np.floor(R[:, 2] / 2) * 8.3 + 5) > 0.93, -0.16, 0.0) + np.where(R[:, 2] < 4, -0.06, 0.0))
    H(ball(0, 1, 14.5, 14.8, 14.0, 13.0, 0.95, 28, 16), "skin", "skull", paint=freck)
    H(ball(0, -3.5, 5.5, 13.2, 11.5, 8.0, 0.92, 24, 12), "skin", "jaw", paint=freck, line=2.5)
    H(ball(0, -10.5, 0.5, 5.2, 4.5, 3.8), "skin", "chin", line=2.5)
    for sx in (-1, 1):
        H(ball(sx * 8.6, -9.5, 8.6, 4.6, 4.0, 3.6), "skin", "cheek", line=2.5, boost=0.03)
        H(tube([(sx * 1.6, -13.4, 17.0), (sx * 6.5, -13.0, 19.4), (sx * 12.2, -8.4, 19.6)], lambda t: 2.5 - 0.7 * t, 8), "skin", "brow", line=2.2, boost=0.02)
        # ears: long, notched, cupped; the tip lifts with `ear`
        n = 13; top, bot = [], []
        for i in range(n + 1):
            t = i / n; w = (6.6 * (1 - t) ** 0.75 + 0.35) * (0.82 + 0.45 * math.sin(math.pi * min(t * 1.5, 1)))
            cx, cz = 11 + 25 * t, 12.5 + 7.5 * t + 3.2 * math.sin(math.pi * t) * 0 - 3.0 * t * t + ear * t * t * 5
            if sx > 0 and 6 <= i <= 7 and look != "king": w *= 0.62                         # an old notch
            top.append((sx * cx, 1 + 3.0 * t, cz + w * 0.92)); bot.append((sx * cx, 0.0 + 3.0 * t, cz - w * 0.95))
        V, F, R = [], [], []; J = 6
        for i in range(n + 1):
            for j in range(J + 1):
                v = j / J; p = np.array(top[i]) * (1 - v) + np.array(bot[i]) * v; cup = math.sin(math.pi * v) * 2.6 * (1 - i / n)
                V.append(tuple(p + [0, cup, 0])); R.append((i / n, v, sx))
        for i in range(n + 1):
            for j in range(J + 1):
                v = j / J; p = np.array(top[i]) * (1 - v) + np.array(bot[i]) * v
                V.append(tuple(p + [0, 2.6 + math.sin(math.pi * v) * 2.6 * (1 - i / n), 0])); R.append((i / n, v, sx))
        m0 = (n + 1) * (J + 1)
        for i in range(n):
            for j in range(J):
                a, b, c, d = i * (J + 1) + j, i * (J + 1) + j + 1, (i + 1) * (J + 1) + j + 1, (i + 1) * (J + 1) + j
                F += [(a, b, c), (a, c, d), (a + m0, c + m0, b + m0), (a + m0, d + m0, c + m0)]
            for j in (0, J):
                a, d = i * (J + 1) + j, (i + 1) * (J + 1) + j; F += [(a, d, d + m0), (a, d + m0, a + m0)]
        def inner(R, N, P):
            inn = (R[:, 1] > 0.24) & (R[:, 1] < 0.74) & (R[:, 0] < 0.70) & (R[:, 0] > 0.03); vein = inn & (np.abs(R[:, 1] - 0.5) < 0.07)
            return dict(mat=np.where(inn, MI["skinin"], MI["skin"]), add=np.where(vein, 0.14, np.where(R[:, 1] < 0.2, 0.08, 0.0)))
        sc.add(move((V, F), *HO, R=A), "skin", g, f"ear{sx}", True, inner, np.array(R), ink=True, line=1.6)
        if sx < 0 or look == "king": H(ring((sx * 15.5, -1.6, 5.4), 2.0, 0.8), "gold", "earring", boost=0.12)
    H(tube([(0, -12.6, 17.0), (0, -18.4, 14.6), (0, -22.4, 9.6), (0, -21.6, 4.6)], lambda t: 2.0 + 1.9 * t if t < 0.75 else 3.4 - 5 * (t - .75), 12), "skin", "nose", line=0.8, boost=0.07)
    for sx in (-1, 1): H(ball(sx * 2.9, -16.8, 7.0, 2.3, 2.3, 1.9), "skin", "nostril", line=1.0, boost=0.02)

    if look == "pedlar":                                                                    # a deep hood, ears out through the slits
        V, F = [], []; U_, W_ = 30, 16
        prof = [(-13.5, 12.6), (-15.2, 14.2), (-14.6, 16.6), (-11.0, 18.8), (-5.0, 19.6), (3.0, 18.8), (10.0, 15.0), (15.0, 8.0), (17.0, 0.5)]   # (y, radius), from the lip back
        pr = curve([(y, r, 0) for y, r in prof], 2)
        W_ = len(pr) - 1
        for i in range(U_ + 1):
            q = math.radians(-140 + 280 * i / U_); up = max(math.cos(q), 0)
            for j in range(W_ + 1):
                y, r = pr[j][0], pr[j][1]
                V.append((math.sin(q) * r * 1.02, y + 3.0 * (1 - up) * (j < 4), 12.0 + math.cos(q) * r * (1.0 + 0.16 * up ** 3)))
        for i in range(U_):
            for j in range(W_):
                a, b, c, d = i * (W_ + 1) + j, i * (W_ + 1) + j + 1, (i + 1) * (W_ + 1) + j + 1, (i + 1) * (W_ + 1) + j
                F += [(a, b, c), (a, c, d)]
        H((V, F), "cloak", "hood", paint=hoodfold, line=3.0, boost=0.03)
        H(tube([(0, -2, 31), (5, 1, 38), (13, 3, 39.5), (19, 3, 34.5)], lambda t: 8.0 * (1 - t) ** 0.8 + 1.0, 12), "cloak", "hoodtip", line=2.0, paint=patches("cloak", "cloak2", 9, .8, 3))
        for i in range(8):
            a = math.radians(196 + i * 21.5); add(ball(15 * math.cos(a), 0 + 11.5 * math.sin(a), 21.5, 6.5, 5.2, 4.6), "cloak", f"cowl{i}", paint=patches("cloak", "cloak2", 9, .9, i), line=0.8, boost=0.04)
    if look == "king":                                                                      # somebody else's crown
        C = rot("y", 9); q = lambda geo: move(geo, 1.5, 1.0, 24.0, R=C)
        H(q(loft([(0, 12.0, 11.0, 0, 0, 2), (5.0, 12.6, 11.6, 0, 0, 2)])), "gold", "crown", line=0.8, boost=0.05)
        H(q(loft([(1.6, 12.6, 11.6, 0, 0, 2), (3.0, 12.9, 11.9, 0, 0, 2)])), "gold", "crownband", boost=-0.22)
        for i in range(7):
            a = math.radians(180 + i * 30); x, y = 12.2 * math.cos(a), 11.2 * math.sin(a); hgt = 6.5 if i % 2 else 9.5
            H(q(tube([(x, y, 4.0), (x * 1.06, y * 1.06, 4 + hgt)], lambda t: 2.7 * (1 - t) + 0.5, 8, bend=False)), "gold", f"spike{i}", line=0.8, boost=0.05)
            H(q(ball(x * 1.08, y * 1.08, 4.6 + hgt, 1.4, 1.4, 1.4, U=8, Vn=6)), "gold", "bead", boost=0.2)
            if i % 2: H(q(ball(x * 1.05, y * 1.07, 2.4, 1.7, 1.7, 1.9, U=8, Vn=6)), "glassr" if i != 3 else "glassb", "gem", boost=0.25)

    # ------------------------------------------------------------- arms and hands
    sleeve = coat
    def arm(sx, el, ha, fingers, cuff=True):
        s0 = np.array((sx * 19.0, -1, 17.0)); el, ha = np.array(el, float), np.array(ha, float)
        add(tube([s0, el, el * 0.35 + ha * 0.65], lambda t: 6.6 - 1.4 * t, 12), sleeve, f"arm{sx}", paint=cp, line=1.6)
        d = (ha - el) / np.linalg.norm(ha - el); w = ha - d * 4.0
        if look == "pedlar": add(tube([w - d * 3, w + d * 1.0], 4.0, 10, bend=False), "leather", "glove", boost=0.05)
        else: add(tube([w - d * 2.5, w + d * 1.0], 5.6, 12, bend=False), "linen" if look == "baron" else "fur", "cuff", boost=0.02, paint=None if look == "baron" else tufts(3))
        add(ball(*ha, 4.6, 4.4, 3.4), "skin", f"palm{sx}", line=1.0)
        for f in fingers: add(tube([ha + np.array(p) for p in f], lambda t: 1.75 - 0.35 * t, 7), "skin", f"fing{sx}{f[0][0]}", line=0.35, boost=0.04)
    down = lambda sx, lift=-1: [[(sx * (-3.6 + 2.5 * i), -2.2, 0.6), (sx * (-4.2 + 2.8 * i), -5.6, 0.9 + (2.0 if i == lift else 0)), (sx * (-4.4 + 2.9 * i), -8.2, -2.2 + (3.2 if i == lift else 0))] for i in range(4)]
    if pose == "counter":
        zc = -breath - O[2]                                                                  # the hands stay on the wood (z = 0) while he breathes
        arm(1, (27, -9, 4), (18, -21, 3.6 + zc), down(1, tap - 1))
        up = np.array((-31.0, -15.0, 21.0 + hand - (breath if fl else 0)))
        arm(-1, (-29 - max(-hand, 0) * .3, -7, 5 + hand * .35), up, fl["fingers"] if fl else HOLD)
        u, hd = flip or 0.0, B + up; put = lambda q: coin3(sc, hd + np.array(q[0]), q[1])
        mix = lambda p, q, k: (np.array(p[0]) * (1 - k) + np.array(q[0]) * k, p[1] * (1 - k) + q[1] * k)
        if u < UP: put(mix(SHOW, THUMB, min(u / 0.16, 1)))
        elif u < DOWN:
            f0, f1 = flip_at(UP), flip_at(DOWN); k = (u - UP) / (DOWN - UP); w = lambda f, q: O + [-31, -15, 21 + f["z"]] + np.array(q[0])
            p = w(f0, THUMB) * (1 - k) + w(f1, PALM) * k + [0, 0, 4 * 43.0 * k * (1 - k)]; coin3(sc, p, THUMB[1], 1088 * k)
        elif u < CATCH: put(PALM)
        elif u >= 1.54: put(mix(IN, SHOW, min((u - 1.54) / 0.18, 1)))                         # between the two it is shut in his fist
        if look != "pedlar": add(ring((18 + 1.2, -21 - 5.4, 3.9 + zc), 1.9, 0.9, "y"), "gold", "ringR", boost=0.2)
        sc.hold = B + up + SHOW[0]
    elif pose == "lean":                                                                    # both hands flat on the plank, shoulders up
        zc = -breath - O[2]
        arm(1, (28, -9, 5), (22, -21, 3.6 + zc), down(1, tap - 1)); arm(-1, (-28, -9, 5), (-22, -21, 3.6 + zc), down(-1))
        sc.hold = B + [0, 0, 60]
    elif pose == "seat":
        # sat on his gold: boots out in front, one hand on a goblet, the other on his knee
        for sx in (-1, 1):
            add(tube([(sx * 9, -4, -12), (sx * 16, -21, -7.5)], lambda t: 7.8 - 1.2 * t, 12, bend=False), "cloak2", f"thigh{sx}", o=O, line=1.6)
            add(tube([(sx * 16, -21, -7.5), (sx * 16.5, -23.5, -22)], lambda t: 6.4 - 1.0 * t, 12, bend=False), "leather", f"shin{sx}", o=O, line=1.6)
            add(tube([(sx * 16.5, -22.5, -13.5), (sx * 16.5, -22.6, -16)], 6.9, 12, bend=False), "fur", f"boottop{sx}", o=O, paint=tufts(2))
            add(ball(sx * 17, -28.5, -23.5, 5.6, 9.0, 4.4, 0.85), "leather", f"boot{sx}", o=O, line=1.6, boost=0.04)
            add(ball(sx * 17, -36.0, -22.0, 2.4, 2.6, 2.6), "leather", f"toe{sx}", o=O, boost=0.1)
        arm(1, (28, -9, 3), (19, -22, 1.0 - breath), down(1, tap - 1))
        up = np.array((-31.0, -16.0, 14.0 + hand))
        arm(-1, (-29, -7, 2), up, [[(2 - i * 0.2, -3.0, 2.2 - i * 2.0), (-1.5, -6.6, 2.4 - i * 2.0), (-5.0, -5.0, 2.4 - i * 2.0)] for i in range(4)])
        add(lathe(up[0] - 1.6, up[1] - 3.0, up[2] - 5.5, [(3.4, 0), (3.6, 1), (1.3, 2.4), (1.2, 6.5), (3.6, 9), (4.9, 12), (5.2, 16.5), (4.4, 16.6), (3.6, 13.5), (0.2, 13.2)]), "gold", "goblet", line=0.8, boost=0.06)
        add(ball(up[0] - 1.6, up[1] - 7.6, up[2] + 8, 1.3, 1.0, 1.5, U=8, Vn=6), "glassr", "gobletgem", boost=0.25)
        add(ring((19 + 1.4, -22 - 5.2, 1.4 - breath), 1.9, 0.9, "y"), "gold", "ringR", boost=0.2)
        sc.hold = B + up + [0, 0, 16]
    # ------------------------------------------------------------- where the painted features go
    def spot(x, y, z):
        p = HO + A @ np.array([x, y, z], float); c, r = sc.at(p); return c, r
    sc.face = dict(eyeL=spot(-6.8, -13.2, 14.2), eyeR=spot(6.8, -13.2, 14.2), mouth=spot(0, -14.0, 2.6), kind=face, look=look)
    return sc


def hoodfold(R, N, P):
    a = np.arctan2(R[:, 0], R[:, 2] - 12.0); f = np.sin(a * 5.0 + R[:, 1] * 0.10); i, j = np.floor(R[:, 0] / 9), np.floor(R[:, 2] / 9)
    lip = R[:, 1] < -14.4
    return dict(add=np.where(f > 0.7, 0.09, np.where(f < -0.6, -0.13, 0.0)) + np.where(lip, 0.12, 0.0) + np.where(R[:, 1] > -4, -0.08, 0.0))


def tufts(seed=0.0):
    """Fur: short locks, light at the tip."""
    def fn(R, N, P):
        x = R[:, 0] - R[:, 1] * 0.3; row = np.floor((R[:, 2] + 40) / 2.4); k = np.floor((x + h1(row * 3.1 + seed) * 5) / 2.6)
        t = h1(k * 5.3 + row * 9.7 + seed); return dict(add=np.where(t > 0.72, 0.20, np.where(t < 0.30, -0.22, 0.0)))
    return fn


def paint_face(sc, img, x0, y0):
    f = sc.face; look, kind = f["look"], f["kind"]
    (lx, ly), (rx, ry), (mx, my) = f["eyeL"], f["eyeR"], f["mouth"]
    r = lambda v: int(math.floor(v + 0.5))
    e = EYE[kind]
    stamp(img, e, r(lx) - 3 - x0, r(ly) - 2 - y0, GP); stamp(img, EYE.get(kind + "R", e), r(rx) - 3 - x0, r(ry) - 2 - y0, GP, True)
    if look == "baron": stamp(img, MONO, r(rx) - 4 - x0, r(ry) - 3 - y0, GP)
    m = GRIN2 if kind == "glad" else GRIN
    stamp(img, m, r(mx) - 7 - x0, r(my) - 2 - y0, GP)
    # the nose hangs over the grin: put back what it covers
    OW, _, _ = sc.idx; keep = sc.nose_px if hasattr(sc, "nose_px") else None
    return img


def with_face(sc, x0, y0, x1, y1, **k):
    """render, then paint the face on, the nose kept in front of it"""
    img = sc.render(x0, y0, x1, y1, **k); base = img.copy(); OW = sc.idx[0]
    ids = [i for i, p in enumerate(sc.parts) if p["name"] in ("nose", "nostril") or p["name"].startswith(("palm", "fing", "ring", "coinf"))]
    over = np.isin(OW, ids); paint_face(sc, img, x0, y0); img[over] = base[over]
    return img


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); os.makedirs(out, exist_ok=True)
    ARG = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["baron"]
    look = ARG[0]; fr = [dict(), dict(breath=1.1, face="blink", ear=0.5), dict(face="glad", ear=1.6, hand=2.0)]
    W, Hh = 96, 104; sheet = np.zeros((Hh, W * len(fr), 4), np.uint8)
    for i, k in enumerate(fr):
        sc = Scene(25); sc.R0 = 82; sc.amb, sc.key_i = 0.22, 0.30; sc.lamp((-38, -50, 78), 0.95, 60)
        goblin(sc, (0, 0, 14 if look != "king" else 16), look, pose={"baron": "counter", "pedlar": "lean", "king": "seat"}[look], **k)
        sheet[:, i * W:(i + 1) * W] = with_face(sc, -W // 2, 0, W // 2, Hh, alpha=True)
    png(os.path.join(out, f"gob_{look}.png"), sheet); print("ok", look)
