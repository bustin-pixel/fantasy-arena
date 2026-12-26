"""The goods on Grubbins' shelf and the Premium Vault's packs, as sprites on clear cells. MOCKUP.
RUN  blender -b --factory-startup -P goods.py    -> out/goods.png: 40x40 cells, one row
0 blade 1 hexblade 2 shield 3 ember charm | 4 fistful 5 pouch 6 casket of shards | 7 purse 8 chest 9 hoard | 10 coin flip x4 (10-13)"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *

S = 40


def scene(cx=0, base=6, elev=25):
    sc = Scene(elev); sc.R0 = S - base; sc.amb, sc.key_i = 0.30, 0.0
    sc.lamp((-45, -60, 70), 1.05, 70); sc.lamp((50, -30, 30), 0.28, 60, False, False)
    return sc


def put(sc, geo, mat, name, R=None, at=(0, 0, 0), smooth=True, **k):
    sc.add(move(geo, *at, R=R), mat, "item", name, smooth, ink=True, rest=k.pop("rest", geo[0]), **k)


def blade(sc, hexed=False):
    R = rot("y", 45) @ rot("z", 12); at = (-10.5, 0, 3.5)                                   # point up and to the right
    if not hexed:
        poly = [(-2.7, 9), (-2.7, 31), (0, 36), (2.7, 31), (2.7, 9)]
        put(sc, slab(poly, 1.6), "steel", "blade", R, at, False, paint=lambda r, N, P: dict(mat=np.where(np.abs(r[:, 0]) < 0.55, MI["iron"], MI["steel"]), add=np.where(r[:, 0] < -0.5, 0.20, np.where(r[:, 0] > .5, -0.10, 0.0))))
        put(sc, tube([(-7.2, 0, 7.4), (0, 0, 8.6), (7.2, 0, 7.4)], 1.7, 8), "gold", "guard", R, at)
        put(sc, tube([(0, 0, 1.0), (0, 0, 7.5)], 1.55, 8, bend=False), "leather", "grip", R, at, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 2.2) < 0.9, -0.25, 0.06)))
        put(sc, ball(0, 0, -0.6, 2.4, 2.2, 2.4, U=12, Vn=8), "gold", "pommel", R, at); return
    poly = [(-2.4, 9), (-4.8, 13.5), (-2.8, 15.5), (-5.0, 20.5), (-2.8, 22.0), (-4.2, 27.5), (-1.6, 29), (1.2, 37), (2.6, 29.5), (4.6, 25), (2.8, 23.5), (5.0, 18), (2.8, 16.5), (4.4, 12), (2.4, 9)]
    put(sc, slab(poly, 1.8), "hex", "blade", R, at, False, paint=lambda r, N, P: dict(
        mat=np.where((np.abs(r[:, 0] - 0.3 * np.sin(r[:, 2] * .8)) < 0.8) & (r[:, 2] < 31) & (np.mod(r[:, 2], 5) < 3.6), MI["shard"], MI["hex"]),
        add=np.where((np.abs(r[:, 0] - 0.3 * np.sin(r[:, 2] * .8)) < 0.8) & (r[:, 2] < 31), 0.45, np.where(r[:, 0] < -1, 0.14, -0.16))))
    for sx in (-1, 1): put(sc, tube([(0, 0, 8.2), (sx * 4, 0, 8.0), (sx * 7.4, 0, 11.4)], lambda t: 1.8 - 1.2 * t, 8), "iron", f"guard{sx}", R, at, boost=0.05)
    put(sc, tube([(0, 0, 1.0), (0, 0, 7.5)], 1.6, 8, bend=False), "velvet", "grip", R, at, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 2.2) < 0.9, -0.2, 0.06)))
    put(sc, ball(0, 0, -0.8, 2.5, 2.3, 2.6, U=6, Vn=4), "shard", "pommel", R, at, False, boost=0.2)


def shield(sc):
    pts = [(-12.5, 30), (-6, 31.2), (0, 32.4), (6, 31.2), (12.5, 30), (12.8, 21), (11.0, 12.5), (6.5, 5.5), (0, 0.5), (-6.5, 5.5), (-11.0, 12.5), (-12.8, 21)]
    R = rot("z", 14); c = np.array([0, 17.0])
    inn = [tuple(c + (np.array(p) - c) * 0.80) for p in pts]
    put(sc, slab(pts, 2.4), "steel", "rim", R, (0, 0, 2), False, paint=lambda r, N, P: dict(add=np.where(np.mod(np.floor(np.arctan2(r[:, 2] - 17, r[:, 0]) * 6), 3) == 0, 0.22, 0.0)))
    put(sc, slab(inn, 2.4), "steelb", "field", R, (0, -1.0, 2), False, paint=lambda r, N, P: dict(
        mat=np.where((np.abs(r[:, 0]) < 1.5) | (np.abs(r[:, 2] - 20) < 1.7), MI["steel"], MI["steelb"]), add=np.where((np.abs(r[:, 0]) < 1.5) | (np.abs(r[:, 2] - 20) < 1.7), 0.05, np.where(r[:, 0] < 0, 0.10, -0.12))))
    put(sc, ball(0, -3.0, 22.0, 4.4, 3.2, 4.4), "gold", "boss", R)


def charm(sc):
    ch = [(math.sin(math.radians(a)) * (9.0 if abs(a) < 95 else 9.0 - (abs(a) - 95) * 0.105), 0, 26 + math.cos(math.radians(a)) * 9.0 - (max(abs(a) - 95, 0)) * 0.055) for a in range(-165, 166, 15)]
    for i, p in enumerate(ch): put(sc, ball(*p, 1.6, 1.3, 1.6 if i % 2 else 1.25, U=8, Vn=6), "gold", f"c{i % 2}", boost=0.10 if i % 2 else -0.10)
    put(sc, loft([(2, 0.4, 0.4, 0, 0, 2), (6, 5.0, 3.0, 0, 0, 2), (10, 6.6, 3.6, 0, 0, 2), (13.5, 4.4, 2.6, 0, 0, 2), (17, 0.8, .8, 0, 0, 2)], 8), "gold", "mount")
    put(sc, loft([(3.6, 0.4, 0.4, 0, -2.2, 2), (6.6, 3.6, 2.6, 0, -2.2, 2), (9.8, 4.6, 3.2, 0, -2.2, 2), (13, 2.6, 2.0, 0, -2.2, 2), (15, 0.5, .5, 0, -2.2, 2)], 8), "ember", "stone", paint=lambda r, N, P: dict(add=np.clip(0.34 - np.hypot(r[:, 0] + 1.0, r[:, 2] - 8.6) * 0.115, -0.45, 0.33)))


def crystal(sc, x, y, h, r, tilt=0, turn=0, z=0):
    geo = loft([(0, r * .72, r * .72, 0, 0, 2), (h * .62, r, r, 0, 0, 2), (h, 0.25, 0.25, 0, 0, 2)], 6)
    put(sc, geo, "shard", f"cr{x}{h}", rot("y", tilt) @ rot("z", 18 + turn), (x, y, z), False, boost=0.06, line=0.6)


def fistful(sc): crystal(sc, -5, 0, 17, 3.6, -20); crystal(sc, 6, 1, 15, 3.4, 24, 20); crystal(sc, 0.5, -4, 23, 4.4, 3, 10)


def sack(sc, w=11.0, mat="leather"):
    put(sc, loft([(0, w * .82, w * .66, 0, 0, 2.2), (3, w, w * .8, 0, 0, 2.2), (9, w * .98, w * .78, 0, 0, 2.1), (14, w * .62, w * .5, 0, 0, 2), (16, w * .42, w * .36, 0, 0, 2), (19, w * .62, w * .5, 0, 0, 2)]), mat, "sack", paint=cloth(0, 6, 0.14))
    put(sc, ring((0, 0, 15.8), w * .44, 1.0, "z"), "gold", "tie")


def pouch(sc):
    crystal(sc, -4, 1, 14, 3.0, -16, 0, 14); crystal(sc, 4, 1, 12, 2.8, 20, 10, 14); crystal(sc, 0, -1, 18, 3.4, 2, 5, 13); sack(sc, 11.5)


def chest(sc, wood="wood", metal="iron", W=15.0, inside=None):
    D, Hh = 9.0, 11.0
    put(sc, box(-W, W, -D, D, 0, Hh), wood, "body", smooth=False, paint=planks(5.4, "z", "x", 2.0, 0.9, wood, 60, False))
    for x in (-W + 2.2, W - 2.2): put(sc, box(x - 1.7, x + 1.7, -D - .9, D, 0, Hh), metal, f"strap{x}", smooth=False)
    put(sc, box(-W - .8, W + .8, -D - .9, D, -0.2, 2.0), metal, "foot", smooth=False)
    # the lid thrown back
    prof = [(math.cos(math.radians(a)) * D, math.sin(math.radians(a)) * 7.0) for a in range(0, 181, 15)]; V, F = [], []
    for x in (-W, W): V += [(x, p, q) for p, q in prof]
    n = len(prof)
    for i in range(n - 1): F += [(i, i + n, i + 1), (i + 1, i + n, i + 1 + n)]
    for o in (0, n): F += [(o, o + i, o + i + 1) for i in range(1, n - 1)]
    RL = rot("x", -78); hin = (0, D, Hh)
    put(sc, move((V, F), 0, -D, 0), wood, "lid", RL, hin, False, paint=lambda r, N, P: dict(mat=np.where(np.abs(np.abs(r[:, 0]) - W + 2.2) < 1.7, MI[metal], MI[wood]), add=np.where(np.mod(r[:, 1] + 30, 3.4) < 1, -0.12, 0.0) - 0.08))
    put(sc, box(-2.4, 2.4, -D - 1.6, -D, Hh - 5, Hh + 0.6), "gold", "lock", smooth=False)
    if inside == "coin": put(sc, ball(0, 0, Hh - 1.5, W - 1.2, D - 1.2, 6.5), "coin", "loot", paint=coins(), boost=0.12)
    if inside == "shard":
        for i, (x, y, h) in enumerate([(-9, 0, 13), (9, 0, 12), (-4.5, -3, 16), (5, -3, 15), (0, 1, 21)]): crystal(sc, x, y, h, 3.0, x * 2.2, i * 9, Hh - 4)


def purse(sc):
    put(sc, ball(0, -1, 17.5, 5.4, 4.6, 4.0), "coin", "top", paint=coins(2.6), boost=0.12); sack(sc, 11.5, "velvet")
    for x, y in ((-9, -9), (-4, -11), (8, -9)): put(sc, lathe(x, y, 0, [(2.8, 0), (2.8, 1.4), (0.1, 1.5)], 10), "coin", f"c{x}", smooth=False, boost=0.12)


def heap(sc):
    put(sc, ball(0, 0, 0, 17.5, 11, 17.5, 1.05, 28, 12), "coin", "heap", paint=coins(), boost=0.06)
    put(sc, lathe(-9, -6, 8, [(3, 0), (1.0, 1.4), (1.0, 5), (3.4, 7.5), (4.2, 11.5), (3.2, 11.6), (.2, 9)]), "gold", "cup", rot("y", -14), boost=0.08)
    put(sc, ball(8, -7, 9, 4.6, 4.2, 4.6), "bone", "skull", paint=lambda r, N, P: dict(mat=np.where((np.hypot(np.abs(r[:, 0] - 8) - 1.9, r[:, 2] - 8.6) < 1.25) | ((np.abs(r[:, 0] - 8) < .5) & (np.abs(r[:, 2] - 6.4) < .7)), MI["hole"], MI["bone"])))
    crystal(sc, 1.5, -4, 13, 2.6, 8, 0, 13); put(sc, ball(-1, -10.5, 5, 2.4, 2, 2.4, U=8, Vn=6), "glassr", "ruby", boost=0.25); put(sc, ball(13, -7, 3, 2.2, 2, 2.2, U=8, Vn=6), "glassg", "em", boost=0.25)


def coin(sc, turn):
    w = abs(math.cos(math.radians(turn)))
    put(sc, move(loft([(-.8, 4.2, 4.2, 0, 0, 2), (.8, 4.2, 4.2, 0, 0, 2)], 16), 0, 0, 0, R=rot("z", turn) @ rot("x", 90)), "coin", "coin", at=(0, 0, 10), smooth=False, boost=0.14)


if __name__ == "__main__":
    fn = [lambda s: blade(s), lambda s: blade(s, True), shield, charm, fistful, pouch, lambda s: chest(s, "wood2", "gold", 13, "shard"), purse, lambda s: chest(s, inside="coin"), heap] + [lambda s, t=t: coin(s, t) for t in (0, 50, 82, 130)]
    fn += fn[4:10]                                                                       # 14-19: the packs again, small
    sheet = np.zeros((S, S * len(fn), 4), np.uint8)
    for i, f in enumerate(fn):
        sc = scene(); f(sc)
        if i > 13:
            for p in sc.parts: p["V"] = np.array(p["V"]) * 0.74
        sheet[:, i * S:(i + 1) * S] = sc.render(-S // 2, 0, S // 2, S, alpha=True)
    png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "goods.png"), sheet); print("ok goods")
