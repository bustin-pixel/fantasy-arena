"""Every base item Grubbins can sell, as sprites on clear 40x40 cells (foot on row 34), one row -> out/items.png.
RUN  blender -b --factory-startup -P items.py [-- name ...]   The order is the game's: src/components/shop/goods.ts copies ORDER."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *
from goods import S, scene, put, blade, shield, charm

mt = lambda c, a, b: np.where(c, MI[a], MI[b])


def axe(sc):
    R = rot("y", 34) @ rot("z", 10); at = (-10.5, 0, 1.5)
    put(sc, tube([(0, 0, 0), (0.5, 0, 15), (0, 0, 33)], 1.45, 8), "leather", "haft", R, at, paint=lambda r, N, P: dict(add=np.where((np.mod(r[:, 2], 2.4) < 1.0) & (r[:, 2] < 12), -0.25, 0.08)))
    for sx in (-1, 1):
        p = [(1, 28.5), (5, 30.5), (9.5, 33.5), (11.8, 28), (12.2, 23), (10.8, 17), (8.8, 13.5), (5.5, 18.5), (1, 20.5)]
        put(sc, slab([(sx * x, z) for x, z in (p if sx > 0 else p[::-1])], 2.0), "iron", f"bit{sx}", R, at, False, boost=0.10 if sx < 0 else 0.0, paint=lambda r, N, P: dict(
            mat=mt(np.hypot(np.abs(r[:, 0]) + 9, r[:, 2] - 23.5) > 18.4, "red", "iron"), add=np.where(np.hypot(np.abs(r[:, 0]) + 9, r[:, 2] - 23.5) > 20.2, 0.30, 0.04)))
    put(sc, box(-2.3, 2.3, -2.0, 2.0, 20.5, 28.5), "gold", "eye", R, at, False)
    put(sc, loft([(33, 1.7, 1.7, 0, 0, 2), (36.5, .2, .2, 0, 0, 2)], 8), "iron", "spike", R, at, boost=0.1)
    put(sc, ball(0, 0, -0.4, 2.2, 2.0, 2.0, U=10, Vn=8), "red", "pommel", R, at)


def spear(sc):
    R = rot("y", 45) @ rot("z", 14); at = (-14.0, 0, 0.8)
    put(sc, tube([(0, 0, 0), (0, 0, 28)], 1.25, 8, bend=False), "wood2", "shaft", R, at, boost=0.12, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 9) < 1.2, 0.35, 0.0)))
    poly = [(-1.6, 27), (-5.0, 30.0), (-3.6, 34), (0, 43.5), (3.6, 34), (5.0, 30.0), (1.6, 27)]
    zig = lambda r: np.abs(r[:, 0] - np.where(np.mod(r[:, 2], 5) < 2.5, 0.9, -0.9)) < 0.85
    put(sc, slab(poly, 2.0), "steelb", "head", R, at, False, paint=lambda r, N, P: dict(mat=np.where(zig(r) & (r[:, 2] < 40), MI["glassb"], MI["steel"]), add=np.where(zig(r), 0.45, np.where(r[:, 0] < 0, 0.12, -0.12))))
    put(sc, loft([(23.5, 1.9, 1.9, 0, 0, 2), (26, 2.3, 2.3, 0, 0, 2), (28, 1.5, 1.5, 0, 0, 2)], 8), "gold", "socket", R, at)
    put(sc, loft([(-2.2, .3, .3, 0, 0, 2), (1.2, 1.7, 1.7, 0, 0, 2)], 8), "iron", "butt", R, at)
    for x, z in ((3.2, 23.8), (-3.4, 21.8)): put(sc, slab([(x - .4, z - 3.4), (x + 1.5, z - .2), (x + .3, z), (x + .9, z + 3), (x - 1.4, z - .4), (x - .2, z - .6)], 1.2), "glassb", f"spark{x}", R, at, False, boost=0.5)


def daggers(sc):
    for k, sx in enumerate((-1, 1)):
        R = rot("y", sx * 38); at = (-sx * 9.0, (-1.5 if k else 1.5), 4.0)
        poly = [(-2.2, 9), (-2.9, 15), (-2.5, 21), (-0.6, 27), (2.6, 32), (2.5, 25), (2.6, 17), (2.2, 9)]
        put(sc, slab([(sx * x, z) for x, z in (poly if sx > 0 else poly[::-1])], 1.6), "steel", f"blade{k}", R, at, False, paint=lambda r, N, P: dict(add=np.where(np.abs(r[:, 0]) < .6, -0.30, np.where(r[:, 0] < 0, 0.16, -0.08))))
        put(sc, tube([(-5.4, 0, 9.6), (0, 0, 8.2), (5.4, 0, 9.6)], 1.5, 8), "coin", f"guard{k}", R, at)
        put(sc, tube([(0, 0, 1), (0, 0, 7.6)], 1.55, 8, bend=False), "red", f"grip{k}", R, at, boost=0.1, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 2.2) < 0.9, -0.25, 0.10)))
        put(sc, ball(0, 0, -0.4, 2.1, 2.0, 2.1, U=10, Vn=8), "coin", f"pommel{k}", R, at)


def saber(sc):
    R = rot("y", 40) @ rot("z", 10); at = (-10.5, 0, 2.5); n = 14; L, Q = [], []
    for i in range(n + 1):
        t = i / n; z = 8.5 + 30 * t; b = -7.5 * math.sin(math.pi * t * .92); w = 2.5 * (1 - t ** 3) + 0.2
        L.append((b - w, z)); Q.append((b + w, z))
    mid = lambda r: -7.5 * np.sin(np.pi * np.clip((r[:, 2] - 8.5) / 30, 0, 1) * .92)
    put(sc, slab(L + Q[::-1], 1.5), "steel", "blade", R, at, False, paint=lambda r, N, P: dict(mat=np.where(r[:, 0] > mid(r) + 0.7, MI["glassg"], MI["steel"]), add=np.where(r[:, 0] > mid(r) + 0.7, 0.10, 0.14)))
    put(sc, tube([(-5.2, 0, 9.2), (0, 0, 8.0), (4.6, 0, 8.8)], 1.5, 8), "gold", "guard", R, at)
    put(sc, tube([(4.6, 0, 8.8), (6.0, 0, 4.0), (2.2, 0, -0.8)], 1.0, 8), "gold", "bow", R, at)
    put(sc, tube([(0, 0, 0), (0, 0, 7.4)], 1.6, 8, bend=False), "clothg", "grip", R, at, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 2.2) < 0.9, -0.2, 0.08)))
    put(sc, ball(0.4, 0, -0.8, 2.3, 2.1, 2.1, U=10, Vn=8), "gold", "pommel", R, at)


def cuirass(sc):
    R = rot("z", 12)
    body = [(3, 8.0, 6.0, 0, 0, 2.3), (8, 7.8, 6.2, 0, 0, 2.3), (14, 10.0, 7.6, 0, -.6, 2.3), (20, 12.2, 8.6, 0, -.8, 2.3), (25, 12.0, 7.6, 0, -.2, 2.4), (29, 9.0, 5.8, 0, .4, 2.4)]
    put(sc, loft(body, 32), "steel", "chest", R, paint=lambda r, N, P: dict(add=np.where((np.abs(r[:, 0]) < 0.7) & (r[:, 1] < 0), 0.30, np.where((np.abs(r[:, 0]) < 1.8) & (r[:, 0] > 0) & (r[:, 1] < 0), -0.22, 0.0)) - np.where(np.abs(r[:, 2] - 13.2 - .035 * r[:, 0] ** 2) < 0.7, 0.28, 0.0)))
    put(sc, loft([(28.4, 6.6, 4.6, 0, -.4, 2.2), (30.6, 6.0, 4.2, 0, 0, 2.2)], 20), "hole", "neck", R)
    put(sc, ring((0, -.4, 29.4), 6.6, 1.1, "z"), "gold", "collar", R)
    for sx in (-1, 1):
        put(sc, ball(sx * 12.6, 0, 25.5, 4.6, 5.2, 4.6, U=14, Vn=10), "steel", f"pauld{sx}", R, boost=0.06)
        put(sc, ring((sx * 12.8, 0, 23.0), 4.5, 0.8, "z"), "gold", f"rim{sx}", R)
    put(sc, loft([(5.4, 8.8, 6.9, 0, 0, 2.3), (8.2, 8.6, 6.8, 0, 0, 2.3)], 28), "leather", "belt", R)
    put(sc, box(-2, 2, -8.0, -6.0, 5.2, 8.6), "gold", "buckle", R, smooth=False)
    for i, x in enumerate((-6, 0, 6)): put(sc, slab([(x - 3.1, 0.2 + abs(x) * .16), (x - 2.9, 5.6), (x + 2.9, 5.6), (x + 3.1, 0.2 + abs(x) * .16)], 1.6), "steel", f"tas{i}", R, (0, -5.4 + abs(x) * .32, 0), False, boost=-0.04)


def cape(sc, mat, lining, ragged=False):
    R = rot("z", 10); n = 30; rows = [(26, 7.0, 5.0), (22, 10.6, 6.6), (15, 11.8, 7.2), (8, 13.2, 7.8), (0, 15.4, 8.8)]; V, F = [], []
    # an open mantle: sweeps round the back, the front left open on the dark lining
    for j, (z, rx, ry) in enumerate(rows):
        for k in range(n + 1):
            a = math.radians(-62 + 304 * k / n); fold = 1 + (0.02 + 0.026 * j) * math.sin(k * 1.9)
            zz = z + ((2.6 * math.sin(k * 2.7) + 2.2) * (1.6 if ragged and k % 3 == 0 else .55 if not ragged else 1) if j == len(rows) - 1 else 0)
            V.append((rx * math.cos(a) * fold, ry * math.sin(a) * fold, zz))
    m = n + 1
    for j in range(len(rows) - 1):
        for k in range(n): F += [(j * m + k, (j + 1) * m + k, (j + 1) * m + k + 1), (j * m + k, (j + 1) * m + k + 1, j * m + k + 1)]
    put(sc, (V, F), mat, "cape", R, (0, 0, 1.5), paint=lambda r, N, P: dict(add=np.where(np.sin(r[:, 0] * 1.25 + r[:, 2] * .06) > .5, 0.13, np.where(np.sin(r[:, 0] * 1.25 + r[:, 2] * .06) < -.6, -0.16, 0.0))))
    put(sc, loft([(2, 9.8, 4.2, 0, 1.0, 2), (22, 6.6, 3.6, 0, 1.0, 2), (26, 4, 3, 0, 1, 2)], 20), lining, "lining", R, (0, 0, 1.5), boost=-0.18, paint=cloth(0, 5, 0.10))
    put(sc, ball(0, 0.4, 29.0, 7.6, 7.0, 7.4, U=22, Vn=14), mat, "hood", R, boost=0.04)
    put(sc, ball(0, -4.6, 28.0, 4.9, 3.6, 5.3, U=16, Vn=10), "hole", "dark", R)


def cloak(sc):
    cape(sc, "clothg", "leather")
    put(sc, tube([(-6.6, -5.0, 24.2), (0, -7.6, 22.6), (6.6, -5.0, 24.2)], 1.5, 8), "leather", "strap", rot("z", 10), boost=0.10)
    put(sc, ball(0, -8.0, 22.8, 2.6, 1.6, 2.6, U=12, Vn=8), "gold", "clasp", rot("z", 10), boost=0.12)


def phase(sc):
    cape(sc, "clothi", "clothi", True)
    for x in (-2.0, 2.0): put(sc, ball(x, -8.0, 28.2, 0.95, .6, 1.15, U=8, Vn=6), "silver", f"eye{x}", rot("z", 10), boost=0.8)
    put(sc, ball(0, -7.0, 21.6, 2.3, 1.5, 2.3, U=6, Vn=4), "shard", "clasp", rot("z", 10), smooth=False, boost=0.25)
    for i, (x, z) in enumerate(((-15.5, 7), (15.8, 11), (14.8, 19), (-14.6, 15))): put(sc, ball(x, -2, z, .9, .6, .9, U=4, Vn=2), "clothi", f"mote{i}", smooth=False, boost=0.45)


def core(sc):
    def crack(r):                                                                              # five jagged splits running out from the heart
        x, z = r[:, 0], r[:, 2] - 16; q = np.hypot(x, z); a = np.arctan2(x, z) + 0.16 * np.sign(np.sin(q * 1.5)); d = np.abs((a / (2 * np.pi) * 5 + .15) % 1 - .5) * 2 * np.pi / 5
        return (r[:, 1] < 0) & (q > 6) & (q < 12.6) & (d * q < 0.95)
    put(sc, ball(0, 0, 16, 14.0, 12, 14.0, 0.92, 26, 16), "granite", "rock", rot("z", 8), paint=lambda r, N, P: dict(
        mat=mt(crack(r), "ember", "granite"), add=np.where(crack(r), 0.16 - np.hypot(r[:, 0], r[:, 2] - 16) * 0.03, (h1(np.floor(r[:, 0] / 5) * 7 + np.floor(r[:, 2] / 5) * 13) - .5) * .28)))
    put(sc, ring((0, -10.4, 16), 6.4, 2.0, "y", 10), "granite", "socket", smooth=False, boost=0.12)
    put(sc, ball(0, -10.0, 16, 5.2, 3.6, 5.2, U=16, Vn=10), "ember", "heart", paint=lambda r, N, P: dict(add=np.clip(0.34 - np.hypot(r[:, 0] + 1, r[:, 2] - 17) * 0.13, -0.4, .33)))
    for i, a in enumerate((45, 135, 225, 315)):
        x, z = 13.6 * math.cos(math.radians(a)), 16 + 13.2 * math.sin(math.radians(a)); put(sc, box(-3, 3, -3, 3, -3, 3, .6), "granite", f"stud{i}", rot("y", a), (x, -3, z), False, boost=0.10)


def chain(sc, mat="gold", top=26, r=9.0):
    ch = [(math.sin(math.radians(a)) * (r if abs(a) < 95 else r - (abs(a) - 95) * 0.105), 0, top + math.cos(math.radians(a)) * 9.0 - (max(abs(a) - 95, 0)) * 0.055) for a in range(-165, 166, 15)]
    for i, p in enumerate(ch): put(sc, ball(*p, 1.6, 1.3, 1.6 if i % 2 else 1.25, U=8, Vn=6), mat, f"c{i % 2}", boost=0.10 if i % 2 else -0.10)


def locket(sc):
    chain(sc, "silver")
    put(sc, ball(0, 0, 9.0, 8.4, 3.4, 9.0, 1.0, 24, 14), "silver", "case", boost=-0.06)
    ice = lambda r: np.min([np.abs(r[:, 0] * math.cos(a) + (r[:, 2] - 9.0) * math.sin(a)) for a in (0, math.pi / 3, -math.pi / 3)], axis=0)
    put(sc, ball(0, -2.0, 9.0, 6.2, 2.6, 6.8, 1.0, 20, 12), "glassb", "ice", paint=lambda r, N, P: dict(mat=np.where((ice(r) < 0.75) & (np.hypot(r[:, 0], r[:, 2] - 9) < 5.4), MI["silver"], MI["glassb"]), add=np.where(ice(r) < 0.75, 0.55, -0.12)))
    for i, x in enumerate((-4, 0.4, 4.4)): put(sc, loft([(-3.2 - (i == 1) * 1.6, .2, .2, x, -1, 2), (2.6, 1.3, 1.1, x, -1, 2)], 8), "glassb", f"icicle{i}", at=(0, 0, .8), boost=0.2)


def fang(sc):
    chain(sc, "leather", 25, 10)
    path = [(-1.5, 0, 19.5), (-3.8, 0, 13.0), (-2.0, 0, 6.0), (4.4, 0, 0.6)]
    put(sc, tube(path, lambda t: 6.8 * (1 - t) ** .66 + .5, 16), "bone", "tooth", boost=0.24, paint=lambda r, N, P: dict(mat=mt(r[:, 2] < 4.6 + 1.1 * np.sin(r[:, 0] * 1.4), "venom", "bone"), add=np.where(np.abs(np.mod(r[:, 2] - r[:, 0] * .4, 5)) < .8, -0.10, 0.0)))
    put(sc, loft([(18.4, 6.6, 6.4, -1.5, 0, 2), (20.4, 6.8, 6.4, -1.5, 0, 2), (22.6, 3.0, 3.0, -.8, 0, 2)], 16), "gold", "cap")
    put(sc, ball(8.4, -1.5, 0.2, 1.7, 1.5, 2.0, U=10, Vn=8), "venom", "drop", boost=0.18)


def band(sc):
    R = rot("z", 26) @ rot("x", 8)
    put(sc, ring((0, 0, 14), 11.6, 3.0, "y", 30), "silver", "band", R, paint=lambda r, N, P: dict(add=np.where(np.sin(np.arctan2(r[:, 2] - 14, r[:, 0]) * 5 + 1.0) > .55, 0.24, np.where(np.sin(np.arctan2(r[:, 2] - 14, r[:, 0]) * 5 + 1.0) < -.6, -0.24, 0.0))))
    put(sc, loft([(25.2, 5.2, 4.8, 0, 0, 2.6), (28.2, 5.8, 5.2, 0, 0, 2.6)], 16), "silver", "seat", R, boost=-0.08)
    put(sc, ball(0, 0, 30.0, 4.4, 4.2, 3.8, U=16, Vn=10), "silver", "bead", R, boost=0.24)
    for i, (x, z, q) in enumerate(((9.4, 1.6, 1.7), (13.2, .6, 1.1))): put(sc, ball(x, -7, z, q, q, q * .8, U=10, Vn=6), "silver", f"drip{i}", boost=0.2)


def glass(sc):
    for z, w in ((0, 9.6), (29, 9.6)): put(sc, loft([(z, w, w * .62, 0, 0, 2.2), (z + 1.6, w, w * .62, 0, 0, 2.2), (z + 2.0, w * .82, w * .5, 0, 0, 2.2), (z + 3.4, w * .82, w * .5, 0, 0, 2.2)] if z == 0 else [(z - 1.4, w * .82, w * .5, 0, 0, 2.2), (z, w * .82, w * .5, 0, 0, 2.2), (z + .4, w, w * .62, 0, 0, 2.2), (z + 2.0, w, w * .62, 0, 0, 2.2)], 24), "gold", f"cap{z}")
    prof = [(3.4, 6.4), (7, 7.0), (11, 5.4), (14.6, 1.7), (17.0, 1.7), (20.6, 5.4), (24.6, 7.0), (28, 6.4)]
    sand = lambda r: ((r[:, 2] < 9.4 - np.abs(r[:, 0]) * .34) | ((r[:, 2] > 16) & (r[:, 2] < 22.4 + np.abs(r[:, 0]) * .12)) | (np.abs(r[:, 0]) < .6) & (r[:, 2] < 17))
    put(sc, loft([(z, w, w * .7, 0, 0, 2) for z, w in prof], 22), "glassb", "bulb", paint=lambda r, N, P: dict(mat=mt(sand(r), "shard", "steelb"), add=np.where(sand(r), 0.14, -0.10) + np.where((r[:, 0] < -2.4) & (r[:, 0] > -4.4) & (np.mod(r[:, 2], 14) > 4), 0.34, 0)))
    for sx in (-1, 1): put(sc, tube([(sx * 7.9, -1.5, 2), (sx * 7.9, -1.5, 30)], 1.05, 8, bend=False), "gold", f"post{sx}", boost=0.04)
    put(sc, ring((0, 0, 33.4), 2.4, .8, "y", 12), "gold", "loop")


def idol(sc):
    R = rot("z", 14); g = "granite"
    put(sc, loft([(0, 9.4, 7.4, 0, 0, 3), (3, 9.4, 7.4, 0, 0, 3), (3.4, 8.2, 6.4, 0, 0, 3)], 24), g, "base", R, smooth=False, boost=-0.08)
    put(sc, loft([(3, 6.8, 5.4, 0, 0, 2.6), (9, 7.6, 5.8, 0, 0, 2.6), (15, 7.0, 5.4, 0, 0, 2.6)], 20), g, "belly", R, paint=lambda r, N, P: dict(add=np.where(np.abs(np.mod(r[:, 2], 4) - 2) < .45, -0.2, 0)))
    put(sc, loft([(14.4, 8.0, 6.4, 0, -.4, 3), (20, 8.8, 6.8, 0, -.4, 3), (26.4, 7.8, 6.0, 0, 0, 3), (28, 5.0, 4.0, 0, 0, 3)], 24), g, "head", R, smooth=False, boost=0.06, paint=lambda r, N, P: dict(
        mat=np.where((r[:, 1] < -2) & (np.abs(r[:, 2] - 16.6) < 1.5) & (np.abs(r[:, 0]) < 4.6), np.where(np.mod(np.floor(r[:, 0] + 20), 2) == 0, MI["bone"], MI["hole"]), MI[g])))
    put(sc, box(-7.4, 7.4, -8.4, -5.0, 22.6, 24.8), g, "brow", R, smooth=False, boost=0.12)
    put(sc, box(-1.3, 1.3, -8.8, -5.6, 18.4, 23), g, "nose", R, smooth=False, boost=0.08)
    for sx in (-1, 1):
        put(sc, ball(sx * 3.9, -6.8, 20.8, 1.7, 1.3, 1.5, U=10, Vn=8), "ember", f"eye{sx}", R, boost=-0.02)
        put(sc, tube([(sx * 7.0, -1, 13), (sx * 9.8, -3, 9.4), (sx * 5.0, -6.4, 8.4)], 2.0, 8), g, f"arm{sx}", R)
        put(sc, loft([(26, 2.4, 2.2, sx * 5.4, 0, 2), (32.5, .3, .3, sx * 8.0, 0, 2)], 8), "red", f"horn{sx}", R, boost=0.08)


def sigil(sc):
    R = rot("z", 12); c = 16.0
    def rune(r):
        x, z = r[:, 0], r[:, 2] - c; q = np.hypot(x, z); a = np.arctan2(x, z)
        rays = np.zeros(len(x), bool); P5 = [(9.0 * math.sin(2 * math.pi * k * 2 / 5), 9.0 * math.cos(2 * math.pi * k * 2 / 5)) for k in range(6)]
        for (ax, az), (bx, bz) in zip(P5, P5[1:]):
            dx, dz = bx - ax, bz - az; L = math.hypot(dx, dz); t = np.clip(((x - ax) * dx + (z - az) * dz) / L ** 2, 0, 1); rays |= np.hypot(x - ax - t * dx, z - az - t * dz) < 0.72
        return rays | (np.abs(q - 10.2) < .75)
    put(sc, slab([(14.6 * math.sin(2 * math.pi * k / 24), c + 14.6 * math.cos(2 * math.pi * k / 24)) for k in range(24)], 4.0), "granite", "disc", R, smooth=False, paint=lambda r, N, P: dict(
        mat=mt(rune(r), "shard", "granite"), add=np.where(rune(r), 0.06, -0.14 + 0.10 * (np.hypot(r[:, 0], r[:, 2] - c) > 12.2))))
    put(sc, ring((0, -.6, c), 14.2, 1.3, "y", 28), "iron", "rim", R, boost=0.10)
    for i in range(5):
        a = 2 * math.pi * i / 5; put(sc, ball(14.0 * math.sin(a), -2, c + 14.0 * math.cos(a), 2.1, 1.7, 2.1, U=6, Vn=4), "shard", f"gem{i}", R, smooth=False, boost=0.25)


def coin(sc):
    R = rot("z", 16) @ rot("y", -10); c = 16.0
    disc = lambda r, n=30: [(r * math.sin(2 * math.pi * k / n), c + r * math.cos(2 * math.pi * k / n)) for k in range(n)]
    crown = lambda r: ((np.abs(r[:, 0]) < 6.2) & (r[:, 2] - c > -5.2) & (r[:, 2] - c < -2.4)) | ((np.abs(r[:, 0]) < 6.2) & (r[:, 2] - c >= -1.4) & (r[:, 2] - c < 0.4 + 4.6 * np.abs(np.abs(np.mod(r[:, 0] + 6.2, 4.13) - 2.07) / 2.07 - 0) * 0 + 4.8 * (1 - np.abs(np.mod(r[:, 0] + 6.2, 4.13) - 2.07) / 2.07)))
    put(sc, slab(disc(14.6), 4.4), "coin", "edge", R, smooth=False, paint=lambda r, N, P: dict(add=np.where(np.abs(N[:, 1]) < .5, np.where(np.mod(np.floor(np.arctan2(r[:, 0], r[:, 2] - c) * 12), 2) == 0, -0.22, 0.08), 0.12)))
    put(sc, slab(disc(11.6), 4.4), "coin", "face", R, (0, -.5, 0), False, boost=-0.16, line=0.3, paint=lambda r, N, P: dict(add=np.where(crown(r), 0.60, np.where(np.hypot(r[:, 0], r[:, 2] - c) > 10.6, -0.2, 0.0))))


ITEMS = dict(soldiers_blade=lambda s: blade(s), bloodletter_axe=axe, stormpiercer=spear, hexblade=lambda s: blade(s, True), twinfang_daggers=daggers, windlash_saber=saber,
             squires_plate=cuirass, bulwark_shield=shield, wanderers_cloak=cloak, golem_core=core, phasecloak=phase,
             ember_charm=charm, frostbite_locket=locket, venom_fang=fang, quicksilver_band=band, chrono_amulet=glass, giant_slayer_idol=idol, summoners_sigil=sigil, lucky_coin=coin)

FIT = dict(wanderers_cloak=.93, phasecloak=.92, frostbite_locket=.88, venom_fang=.94, chrono_amulet=.87, giant_slayer_idol=.95, squires_plate=.95, bloodletter_axe=.97, quicksilver_band=.97)   # so nothing leaves the card's window

if __name__ == "__main__":
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for i, n in enumerate(ITEMS):                                                             # "a/b" = this run's share of them
        if a and "/" in a[0]:
            k, of = map(int, a[0].split("/"))
            if i % of != k: continue
        elif a and n not in a: continue
        sc = scene(); ITEMS[n](sc)
        for p in sc.parts: p["V"] = np.array(p["V"]) * FIT.get(n, 1)
        png(os.path.join(here, f"_it_{n}.png"), sc.render(-S // 2, 0, S // 2, S, alpha=True))
    print("ok", a)
