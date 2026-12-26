"""Three shops for Grubbins, 195 art pixels wide (a phone at 2x). MOCKUP ONLY, nothing goes in the game.
RUN  blender -b --factory-startup -P rooms.py -- <1|2|3> [bg|f]     bg: the whole room   f: his frames, same camera and lamps
Writes out/room<n>.png and out/room<n>_f.png (a strip: 0 rest 1 breath 2 blink 3 ear 4 tap 5 tap 6 glad 7 glad+breath)."""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *
from gob import goblin, with_face, tufts
import goods

PH = 0                                                                                      # which flame frame
JIT = [(0, 1.0), (.55, 1.14), (-.45, .92), (.15, 1.08)]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); W = 195
FR = [dict(), dict(breath=1.1), dict(face="blink"), dict(ear=1.3), dict(tap=1), dict(tap=3), dict(face="glad", ear=1.8, hand=2), dict(face="glad", ear=1.8, hand=2, breath=1.1)]


def lantern(sc, x, y, z, chain=40, lit=True):
    """z = the flame. Never casts: the lamp stands in the same place."""
    k = dict(grp=f"lan{x}", ink=True, cast=False)
    sc.add(lathe(x, y, z - 8, [(5.6, 0), (6.0, 1.6), (5.0, 2.4), (4.6, 2.5)]), "iron", name="foot", **k)
    jx, jh = JIT[(PH + int(x > 0)) % 4]
    sc.add(ball(x, y, z, 4.2, 4.2, 6.2), "flame", name="glass", smooth=True, paint=lambda R, N, P: dict(add=np.clip(0.36 * jh - np.hypot(R[:, 0] - x - jx * 1.4, (R[:, 2] - z + 1 - (jh - 1) * 8) * .7) * 0.13, -0.5, 0.34)), **k)
    sc.add(lathe(x, y, z + 5.6, [(5.2, 0), (6.4, 1.0), (4.6, 3.6), (1.6, 5.4), (1.6, 7)]), "iron", name="cap", **k)
    for a in (35, 145, 215, 325): sc.add(tube([(x + 5 * math.cos(math.radians(a)), y + 5 * math.sin(math.radians(a)), z - 6), (x + 5 * math.cos(math.radians(a)), y + 5 * math.sin(math.radians(a)), z + 6)], .55, 6, bend=False), "iron", name=f"bar{a}", **k)
    for i in range(int(chain / 3.4)): sc.add(ring((x, y, z + 15 + i * 3.4), 1.7, .62, "y" if i % 2 else "x", 10), "iron", name=f"link{i % 2}", **k)


def candle(sc, x, y, z, h=7, grp="candle"):
    k = dict(grp=grp, ink=True)
    sc.add(lathe(x, y, z, [(2.0, 0), (1.8, h), (.2, h + .2)], 10), "bone", name=f"wax{x}", smooth=False, boost=.05, **k)
    jx, jh = JIT[(PH + int(x) % 3) % 4]
    sc.add(ball(x + jx * .8, y, z + h + 3.0 * jh, 1.35, 1.35, 2.7 * jh, U=8, Vn=6), "flame", name=f"fl{x}", cast=False, grp=grp, ink=True, paint=lambda R, N, P: dict(add=np.clip(.36 - np.abs(R[:, 2] - z - h - 2.2) * .12, -.3, .33)))


def stack(sc, x, y, z, n, r=4.4, grp="coins"):
    for i in range(n):
        o = (h1(x * 3 + i * 7.7) - .5) * 1.3
        sc.add(lathe(x + o, y, z + i * 1.75, [(r, 0), (r, 1.6), (.1, 1.65)], 14), "coin", grp, f"st{x}{i % 2}", False, ink=True, line=.6, boost=.05 if i % 2 else -.04)


def skull(sc, x, y, z, s=1.0, grp="skull"):
    f = lambda R, N, P: dict(mat=np.where((np.hypot(np.abs(R[:, 0]) - 2.1, R[:, 2] - 4.4) < 1.35) | ((np.abs(R[:, 0]) < .6) & (np.abs(R[:, 2] - 2.0) < .8)), MI["hole"], MI["bone"]))
    g = ball(0, 0, 5, 5.2, 5.0, 4.8); sc.add(move(g, x, y, z, s=s), "bone", grp, "sk", True, f, g[0], ink=True)
    g = box(-2.8, 2.8, -4.4, 0, -1.4, 1.8); sc.add(move(g, x, y, z + 1.4, s=s), "bone", grp, "jaw", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 20), 2) == 0, -.3, 0)), g[0], ink=True)


def bottle(sc, x, y, z, mat, h=13, r=3.4, grp=None):
    grp = grp or f"b{x}{y}"
    sc.add(lathe(x, y, z, [(r * .9, 0), (r, 1), (r, h * .5), (r * .42, h * .68), (r * .42, h * .9), (r * .6, h * .92), (r * .6, h)]), mat, grp, "glass", True, lambda R, N, P: dict(add=np.where(np.abs(R[:, 0] - x + r * .45) < .6, .38, 0.0)), ink=True)


def books(sc, x, y, z, n=4, seed=1, lean=0):
    pal = ("red", "blue", "leather", "cloak", "velvet", "fur")
    for i in range(n):
        w = (4, 3, 5, 4, 3)[(seed + i) % 5]; hh = (13, 11, 14.5, 10, 12.5)[(seed * 2 + i * 3) % 5]; m = pal[(seed + i * 5) % 6] if i % 2 else pal[(seed * 3 + i) % 6]
        def cover(R, N, P, m=m, hh=hh):
            b = (np.abs(R[:, 2] - 3) < .55) | (np.abs(R[:, 2] - hh + 3) < .55); return dict(mat=np.where(b, MI["gold"], MI[m]), add=np.where(b, -.12, np.where(R[:, 0] < 1, .10, 0)))
        g = box(0, w, -4, 4, 0, hh); R = rot("y", lean if i == n - 1 else 0)
        sc.add(move(g, x + (1.2 if i == n - 1 and lean else 0), y, z, R=R), m, f"bk{x}{i}", f"bk{i}", False, cover, g[0], ink=True); x += w + 1


def item_in(sc, fn, x, y, z, grp, s=1.0, R=None):
    """a goods.py thing, set down in the room"""
    t = Scene(); fn(t)
    for p in t.parts:
        V = p["V"] * s
        if R is not None: V = V @ np.array(R).T
        sc.parts.append(dict(p, V=V + [x, y, z], grp=grp, ink=True))


def arch_wall(sc, y, x0, x1, z0, z1, hw, spring, paint, step=2.0):
    V, F = [], []; nx, nz = int((x1 - x0) / step), int((z1 - z0) / step)
    ins = lambda x, z: abs(x) < hw and (z < spring or math.hypot(x, z - spring) < hw)
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = x0 + i * step, x0 + (i + 1) * step, z0 + j * step, z0 + (j + 1) * step
            if ins((a + b) / 2, (c + d) / 2): continue
            o = len(V); V += [(a, y, c), (b, y, c), (b, y, d), (a, y, d)]; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    sc.add((V, F), "stone", "wall", "wall", False, paint)
    # dressed stones round the arch, and its underside
    V, F = [], []; pts = [(-hw, z0), (-hw, spring)] + [(-hw * math.cos(math.pi * t / 28), spring + hw * math.sin(math.pi * t / 28)) for t in range(1, 28)] + [(hw, spring), (hw, z0)]
    for px, pz in pts:
        r = max(math.hypot(px, max(pz - spring, 0)), 1e-6); ux, uz = (px / abs(px), 0) if pz <= spring else (px / r, (pz - spring) / r)
        V += [(px, y + 26, pz), (px, y - 3, pz), (px + ux * 8, y - 3, pz + uz * 8), (px + ux * 8, y, pz + uz * 8)]
    for i in range(len(pts) - 1):
        for k in range(3): a, b = i * 4 + k, i * 4 + k + 1; F += [(a, b, b + 4), (a, b + 4, a + 4)]
    def vous(R, N, P):
        ang = np.where(R[:, 2] < spring, (R[:, 2] - spring) / 13.0, np.arctan2(R[:, 2] - spring, np.abs(R[:, 0])) * hw / 12.0); k = np.floor(ang); f = ang - k
        t = h1(k * 7.7 + np.sign(R[:, 0]) * 3); return dict(mat=np.where(f < .10, MI["mortar"], MI["stone"]), add=np.where(f > .88, .12, 0) + (t - .5) * .18 + .06)
    sc.add((V, F), "stone", "arch", "arch", False, vous, line=3)


# ============================================================ 1  the counter ===
def room1(sc, **pose):
    sc.R0 = 131; sc.amb, sc.key_i = 0.12, 0.13
    sc.lamp((-50, 2, 76), 1.35, 64); sc.lamp((44, -6, 24), 0.55, 36); sc.lamp((10, -95, 6), 0.46, 70, True, False); sc.lamp((70, 10, 60), .22, 40, True, False)
    sc.figure = ("gob", (8, 62, -38), 44, 70, 1)
    WY = 62; arch_wall(sc, WY, -98, 98, -44, 132, 37, 40, bricks(9.6, 18, seed=5))
    # the vault behind him: a round iron door in the dark
    sc.add(box(-60, 60, WY + 25, WY + 27, -44, 100), "stone", "wall", "recess", False, bricks(9.6, 16, seed=9, rough=.35), boost=0.22)
    k = dict(grp="vault", ink=True); dy, dz = WY + 18, 46
    disc = lambda r, y0, y1: move(loft([(0, r, r, 0, 0, 2), (y1 - y0, r, r, 0, 0, 2)], 44), 0, y1, dz, R=rot("x", 90))
    sc.add(disc(33, dy, dy + 6), "iron", name="door", boost=-.04, **k); sc.add(ring((0, dy, dz), 31.4, 1.8, "y", 44), "iron", name="lip", smooth=True, boost=.10, **k); sc.add(ring((0, dy, dz), 22.5, 1.3, "y", 40), "gold", name="inlay", smooth=True, boost=-.06, **k)
    for i in range(16):
        a = math.radians(i * 22.5 + 11.25); sc.add(ball(27 * math.cos(a), dy - .5, dz + 27 * math.sin(a), 1.7, 1.4, 1.7, U=8, Vn=6), "gold", name="bolt", smooth=True, boost=.05, **k)
    for i in range(3):
        a = math.radians(i * 60 + 30); c, q = math.cos(a), math.sin(a); sc.add(tube([(-15 * c, dy - 4, dz + 6 - 15 * q), (15 * c, dy - 4, dz + 6 + 15 * q)], 1.5, 8, bend=False), "iron", name=f"spoke{i}", smooth=True, boost=.16, **k)
        for e in (-1, 1): sc.add(ball(e * 15.5 * c, dy - 4, dz + 6 + e * 15.5 * q, 2.4, 2.4, 2.4, U=10, Vn=8), "gold", name="knob", smooth=True, boost=.08, **k)
    # shelves let into the wall, either side
    r = 0
    for sx in (-1, 1):
        for zi, z in enumerate((22, 47, 73)):
            a, b = (-99, -47) if sx < 0 else (47, 99)
            sc.add(box(a, b, WY - 13, WY, z - 2.4, z), "wood", "shelf", f"sh{sx}{zi}", False, planks(20, "y", "x", 3 + zi, 1, "wood", 60, False), ink=True)
            for bx in (a + 8, b - 8): sc.add(slab([(0, 0), (0, -7), (1.6, -7), (1.6, 0)], 9), "iron", "shelf", f"br{sx}{zi}{bx}", False, ink=True) if False else sc.add(box(bx - 1, bx + 1, WY - 10, WY, z - 7, z - 2.4), "iron", "shelf", f"br{sx}{zi}{bx}", False, ink=True)
    y = WY - 6
    books(sc, -96, y, 22, 5, 2, 14); skull(sc, -66, y, 22); bottle(sc, -54, y, 22, "glassr", 14)
    bottle(sc, -92, y, 47, "glassg", 15, 4); bottle(sc, -82, y, 47, "glassb", 12); sc.add(lathe(-69, y, 47, [(4, 0), (4, 1), (1.2, 2.4), (1.2, 6), (4, 8.5), (5, 13), (4, 13.1), (.2, 9)]), "gold", "cup", "cup", True, ink=True); bottle(sc, -56, y, 47, "glassg", 10, 2.6)
    item_in(sc, goods.purse, -85, y, 73, "ch1", .72); books(sc, -66, y, 73, 4, 5, 12)
    sc.add(lathe(56, y, 22, [(5, 0), (6, 4), (6.4, 9), (4, 13), (3, 14), (3.8, 15.5)]), "cobble", "urn", "urn", True, ink=True); skull(sc, 72, y, 22, .9, "sk2"); books(sc, 82, y, 22, 5, 9, 10)
    item_in(sc, lambda s: goods.shield(s), 57, y + 2, 47, "sh_s", .58); bottle(sc, 72, y, 47, "shard", 13); item_in(sc, goods.fistful, 87, y, 47, "crys", .62)
    sc.add(lathe(56, y, 73, [(3, 0), (1.1, 1.4), (1.1, 7), (3, 8), (3.2, 9)]), "gold", "cs", "cs", True, ink=True); candle(sc, 56, y, 82, 5, "cs"); books(sc, 66, y, 73, 4, 13, 12); bottle(sc, 90, y, 73, "glassr", 13, 3.8)
    lantern(sc, -50, 4, 74, 46)
    # the counter
    sc.add(box(-110, 110, -17, 14, -3.2, 0), "wood", "counter", "top", False, planks(10.4, "y", "x", 4, 1, "wood", 74), ink=True, line=.4, boost=.02)
    sc.add(box(-110, 110, -13.5, 12, -60, -3.2), "wood2", "counter", "front", False, planks(13, "x", "z", 7, 1, "wood2", 200, False), ink=True)
    for x in (-86, -34, 34, 86):
        sc.add(box(x - 3.4, x + 3.4, -15.2, -13, -60, -3.4), "iron", "counter", f"st{x}", False, lambda R, N, P, x=x: dict(add=np.where((np.abs(np.mod(R[:, 2] + 60, 12) - 6) < 1.1) & (np.abs(R[:, 0] - x) < 1.1), .34, 0)), ink=True)
    # a runner of worn velvet over the front, his mark on it
    def runner(R, N, P):
        d = np.hypot(R[:, 0], R[:, 2] + 19); star = (np.abs(d - 8.2) < 1.0) | ((np.abs(R[:, 0]) + np.abs(R[:, 2] + 19)) < 4.4)
        edge = (np.abs(R[:, 0]) > 20.0) & (np.abs(R[:, 0]) < 21.6)
        return dict(mat=np.where(star | edge, MI["gold"], MI["velvet"]), add=np.where(star | edge, -.02, np.where(np.sin(R[:, 0] * .55) > .6, .08, 0)))
    sc.add(box(-23, 23, -17.6, -17, -34, .5), "velvet", "runner", "runner", False, runner, ink=True, boost=.06); sc.add(box(-23, 23, -17.6, 10, 0, .5), "velvet", "runner", "runnertop", False, runner, ink=True, line=.2)
    for i in range(12): sc.add(tube([(-21 + i * 3.82, -17.6, -34), (-21 + i * 3.82, -17.6, -38.5)], lambda t: 1.0 + .5 * t, 6, bend=False), "gold", "runner", f"fr{i}", ink=True, boost=.05)
    # on it: money on his right, the scale on his left
    for x, yy, n in ((-84, 2, 7), (-74, -4, 5), (-64, 3, 8), (-55, -5, 3), (-93, -5, 4)): stack(sc, x, yy, 0, n)
    for x, yy in ((-46, -10), (-79, -12), (-66, -11), (44, -11)): stack(sc, x, yy, 0, 1)
    k = dict(grp="scale", ink=True)
    sc.add(lathe(66, 2, 0, [(8, 0), (8.4, 1.6), (5, 3), (1.7, 5), (1.4, 26), (2.4, 28), (1.0, 32), (.2, 34)]), "gold", name="post", smooth=True, **k)
    sc.add(tube([(48, 2, 29), (57, 2, 27.4), (66, 2, 28), (75, 2, 26.0), (84, 2, 24.6)], 1.0, 8), "gold", name="beam", smooth=True, boost=.08, **k)
    for x, z in ((48, 29), (84, 24.6)):
        for a in (-1, 1): sc.add(tube([(x, 2, z), (x + a * 6.4, 2, z - 15)], .42, 5, bend=False), "gold", name=f"str{x}{a}", boost=-.05, **k)
        sc.add(lathe(x, 2, z - 19, [(1.5, 0), (5.6, 1.4), (7.6, 4), (6.8, 4.1), (.2, 2.4)]), "gold", name=f"pan{x}", smooth=True, **k)
    stack(sc, 82, 2, 8.2, 3, 3.0, "scale2"); item_in(sc, goods.fistful, 48, 2, 12, "scale3", .36)
    candle(sc, 38, 6, 0, 9); candle(sc, 33.5, 8.5, 0, 6)
    goblin(sc, (0, 25, 7), "baron", pose="counter", **pose)


# =========================================================== 2  the night cart ===
def room2(sc, **pose):
    sc.R0 = 148; sc.amb, sc.key_i = 0.15, 0.34
    sc.lamp((-66, -20, 66), 1.15, 62); sc.lamp((66, -20, 66), 0.85, 56); sc.lamp((-30, -92, -40), 0.62, 84, True, False); sc.lamp((10, -110, -190), 0.42, 96, False, False)
    # the keep's wall, far off in the cold
    sc.add(box(-110, 110, 120, 126, -60, 84), "stone", "keep", "keep", False, bricks(10, 19, seed=2), boost=-.16)
    for i in range(-5, 6): sc.add(box(i * 21 - 7, i * 21 + 7, 118, 126, 84, 95), "stone", "keep", f"merlon{i}", False, bricks(10, 19, seed=2 + i), ink=True, boost=-.12)
    sc.add(box(-120, 120, -60, 125, -270, -268), "cobble", "ground", "ground", False)
    # the cart: posts, a ragged awning
    for x in (-88, 88): sc.add(box(x - 3.4, x + 3.4, 8, 15, -4, 128), "wood", "cart", f"post{x}", False, planks(20, "x", "z", 3, 1, "wood", 70, False), ink=True)
    sc.add(box(-97, 97, 36, 40, -10, 34), "wood2", "cart", "backboard", False, planks(11, "z", "x", 5, .9, "wood2", 66), ink=True, boost=-.05)
    sc.add(box(-97, 97, 33, 40, 34, 38), "wood", "cart", "backrail", False, planks(9, "z", "x", 5, .9, "wood", 80), ink=True); sc.add(box(-97, 97, 21, 25, 94, 98), "wood", "cart", "ridge", False, planks(9, "z", "x", 2, .9, "wood", 80), ink=True)
    V, F = [], []; n = 66; J = 9
    zz = lambda t: 138 - 17 * t - 3 * math.sin(math.pi * t)
    for i in range(n + 1):
        x = -101 + 202 * i / n; sc_ = abs(math.sin(math.pi * i / 6)) ** .7; hem = -15.5 - 4.6 * sc_ + 3.4 * (h1(i // 6 * 3.3 + 2) > .78)
        for j in range(J + 1): V.append((x, 24 - 46 * j / J, zz(j / J) + .9 * math.sin(i * math.pi / 3)))
        V.append((x, -22.5, zz(1) + hem))
    for i in range(n):
        for j in range(J + 1): a, d = i * (J + 2) + j, (i + 1) * (J + 2) + j; F += [(a, a + 1, d + 1), (a, d + 1, d)]
    def stripes(R, N, P):
        on = np.mod(np.floor((R[:, 0] + 101) / 18.36), 2) == 0; hemz = R[:, 1] < -22.1
        st = h1(np.floor(R[:, 0] / 3) * 3.1 + np.floor(R[:, 1] / 3) * 7.7 + np.floor(R[:, 2] / 3)); fold = np.sin(R[:, 0] * math.pi / 9.18 * 2 + 1)
        return dict(mat=np.where(on, MI["awn_a"], MI["awn_b"]), add=np.where(st > .95, -.12, 0) + np.where(fold > .6, .10, np.where(fold < -.7, -.10, 0)) + np.where(hemz, .10, -.02) + np.where(np.abs(np.mod(R[:, 0] + 101, 18.36) - 9) > 8.4, -.10, 0))
    sc.add((V, F), "awn_a", "awning", "awning", False, stripes, ink=True, cast=False)
    # wares hung up behind and beside him
    item_in(sc, lambda s: goods.shield(s), -52, 31, 4, "wsh", .74); item_in(sc, lambda s: goods.blade(s), 44, 31, 32, "wbl", .8, rot("y", 88))
    for x, m, zt in ((-44, "glassg", 60), (43, "glassr", 62), (82, "glassb", 56), (-83, "glassr", 52)):
        sc.add(tube([(x, 23, 96), (x, 23, zt)], .5, 5, bend=False), "leather", f"cord{x}", f"cord{x}"); bottle(sc, x, 23, zt - 13, m, 14, 3.6)
    lantern(sc, -66, -16, 66, 26); lantern(sc, 66, -16, 66, 26)
    # the plank he leans on
    sc.add(box(-100, 100, -20, 14, -4.4, 0), "wood", "bench", "top", False, planks(11.4, "y", "x", 6, 1, "wood", 82), ink=True, boost=.03)
    stack(sc, -50, -8, 0, 5); stack(sc, -60, -3, 0, 8); stack(sc, -41, -12, 0, 2); stack(sc, -70, -9, 0, 3)
    skull(sc, 50, -6, 0, 1.0); candle(sc, 50, -6, 9.4, 4, "skull"); item_in(sc, lambda s: goods.sack(s, 9.5), 72, -2, 0, "sackw", .95)
    # the cabinet: header board, four lined boxes, a second board, six iron-bound drawers
    Z = lambda row: (sc.R0 - row + 18 * sc.se) / sc.ce                                       # a row of the screen -> height on the front face (y = -18)
    def bx(c0, c1, r0, r1, y, mat, name, paint=None, dep=8, **k): sc.add(box(c0 - 97.5, c1 - 97.5, y, y + dep, Z(r1), Z(r0)), mat, "cab", name, False, paint, ink=True, **k)
    bx(-3, 198, 158, 408, -10, "wood2", "carcase", planks(12, "z", "x", 8, .9, "wood2", 58), 20, boost=-.14)
    bx(-3, 198, 151, 171, -19, "wood", "head", planks(30, "z", "x", 2, .9, "wood", 90), 10, boost=.02)
    bx(-3, 198, 287, 307, -19, "wood", "head2", planks(30, "z", "x", 12, .9, "wood", 90), 10, boost=.02)
    for (a, b) in ((177, 228), (231, 282)):
        for c in (4, 99.5):
            bx(c, c + 91.5, a, b, -11, "velvet2", f"lining{a}{c}", lambda R, N, P: dict(add=np.where(np.abs(np.mod(R[:, 0] + R[:, 2] * .9, 12) - 6) < .75, .13, 0) + np.where(np.abs(np.mod(R[:, 0] - R[:, 2] * .9, 12) - 6) < .75, .13, 0), lp=np.tile([[-30.0, -12.0, Z(200)]], (len(P), 1))), 2, boost=-.10)
    for r0, r1 in ((173, 177), (228, 231.5), (282, 286)): bx(-3, 198, r0, r1, -17, "wood", f"rail{r0}", planks(9, "z", "x", 3, .9, "wood", 70, False), 9, boost=.03)
    for c0, c1 in ((-3, 4), (95.5, 99.5), (191, 198)): bx(c0, c1, 173, 286, -17, "wood", f"stile{c0}", planks(11, "x", "z", 3, 1, "wood", 60, False), 9, boost=.02)
    for i in range(3):
        for a, b in ((310, 356), (359, 405)):
            c0 = 3 + i * 63.4; c1 = c0 + 61
            bx(c0, c1, a, b, -17, "wood2", f"drw{i}{a}", planks(14, "z", "x", 9 + i + a, .9, "wood2", 66, False), 8, boost=.04)
            for q0, q1, p0, p1 in ((c0, c1, a, a + 2.6), (c0, c1, b - 2.6, b), (c0, c0 + 3, a, b), (c1 - 3, c1, a, b)): bx(q0, q1, p0, p1, -18, "iron", f"irn{i}{a}{q0}{p0}", lambda R, N, P: dict(add=np.where((np.mod(np.floor(R[:, 0]), 10) == 3) & (np.mod(np.floor(R[:, 2]), 9) < 2), .25, 0)), 2, line=.3)
    # wheels, half out of the picture
    for sx in (-1, 1):
        c = (sx * 99, -34, -294)
        sc.add(ring(c, 24, 3.6, "y", 28), "wood", f"wheel{sx}", "rim", True, ink=True); sc.add(ring((c[0], c[1] - 1, c[2]), 27.4, 1.3, "y", 28), "iron", f"wheel{sx}", "tyre", True, ink=True)
        for a in range(0, 360, 45): sc.add(tube([(c[0], c[1], c[2]), (c[0] + 23 * math.cos(math.radians(a + 11)), c[1], c[2] + 23 * math.sin(math.radians(a + 11)))], 1.8, 7, bend=False), "wood", f"wheel{sx}", f"sp{a}", True, ink=True)
        sc.add(ball(c[0], c[1] - 3, c[2], 5.6, 4, 5.6), "iron", f"wheel{sx}", "hub", True, ink=True)
    sc.parts = [p for p in sc.parts if p["name"] != "ground"]
    sc.add(box(-120, 120, -150, 90, -294, -292), "cobble", "ground", "ground", False, bricks(10, 15, up="y", seed=6, mat="cobble", ce=1.0))
    goblin(sc, (0, 24, 5), "pedlar", pose="lean", **pose)


# ============================================================== 3  the hoard ===
PED = [(-69, 6, 62), (69, 6, 62), (-66, -28, -24), (66, -28, -24)]                          # x, y, top height


def room3(sc, **pose):
    sc.R0 = 178; sc.amb, sc.key_i = 0.12, 0.10
    sc.lamp((-52, -52, 120), 1.10, 76); sc.lamp((74, -20, 104), 0.55, 52); sc.lamp((0, -80, 0), 0.50, 66, True, False); sc.lamp((-20, -150, -110), 0.62, 74, True, False)
    arch_wall(sc, 78, -98, 98, -90, 190, 60, 88, bricks(11, 21, seed=12), 2.5)
    sc.add(box(-80, 80, 103, 105, -60, 170), "stone", "wall", "recess", False, bricks(11, 18, seed=3), boost=-.09)
    # barred window high in the recess: a slit of cold light
    for x in range(-15, 16, 6): sc.add(box(x - 1, x + 1, 99, 102, 112, 140), "iron", "bars", f"bar{x}", False, ink=True)
    # torches on the arch
    for sx in (-1, 1):
        x = sx * 80; jx, jh = JIT[(PH + (sx > 0) * 2) % 4]; jh = 1 + (jh - 1) * 2
        sc.add(tube([(x, 74, 104), (x, 66, 112)], lambda t: 2.0 + 1.4 * t, 8, bend=False), "wood", f"torch{sx}", "shaft", ink=True); sc.add(ring((x, 66.6, 111.4), 3.8, 1.1, "z"), "iron", f"torch{sx}", "cup", True, ink=True, cast=False)
        sc.add(tube([(x, 66, 112), (x - 1 - jx * 2, 66, 119), (x + 1 + jx * 5, 66, 120 + 8 * jh)], lambda t: 4.4 * (1 - t) ** .7 + .3, 10), "flame", f"torch{sx}", "flame", True, lambda R, N, P, x=x: dict(add=np.clip(.36 - np.hypot(R[:, 0] - x, (R[:, 2] - 116) * .42) * .13, -.5, .34)), ink=True, cast=False)
        sc.lamp((x, 48, 122), .85, 34, True, False)
    # the hoard: mounds of coin
    m = dict(paint=coins(3.2), smooth=True)
    for i, (x, y, z, a, b, c) in enumerate(((0, 34, -30, 70, 40, 74), (-34, 14, -40, 48, 30, 56), (36, 12, -42, 50, 30, 58), (0, 2, -56, 62, 34, 52), (-60, 20, -60, 48, 34, 56), (62, 20, -60, 48, 34, 58), (0, -24, -74, 100, 30, 38), (-50, -30, -84, 60, 26, 40), (54, -30, -84, 60, 26, 38))):
        sc.add(ball(x, y, z, a, b, c, 1.0, 40, 20), "coin", "hoard", f"mound{i}", line=4, boost=-.03, **m)
    # things in it
    item_in(sc, lambda s: goods.blade(s), -30, 0, 14, "h1", .95, rot("y", -118)); item_in(sc, lambda s: goods.shield(s), 41, 6, 6, "h2", .72, rot("y", 24) @ rot("x", -18))
    sc.add(lathe(-29, -20, -17, [(3.4, 0), (3.6, 1), (1.3, 2.6), (1.3, 7), (4.2, 10), (5.4, 15), (4.4, 15.1), (.2, 11)]), "gold", "h3", "cup", True, ink=True, boost=.05)
    skull(sc, 30, -26, -28, 1.1, "h4"); item_in(sc, goods.fistful, 24, -40, -44, "h5", .75); item_in(sc, lambda s: goods.chest(s, inside="coin"), 0, -48, -49, "h6", 1.15); sc.add(ball(0, -58, -66, 34, 15, 20, 1.0, 40, 20), "coin", "hoard", "moundf", line=4, boost=-.03, **m)
    for i, (x, y, z, mt) in enumerate(((-16, -26, -26, "glassr"), (20, -36, -38, "glassg"), (-40, -30, -36, "glassb"), (44, -22, -26, "glassr"), (-22, -46, -47, "glassg"), (27, -50, -50, "glassb"))): sc.add(ball(x, y, z, 2.6, 2.4, 2.6, U=8, Vn=6), mt, f"gem{i}", "gem", False, ink=True, boost=.2)
    # his seat: a chest under the coins, a strip of velvet thrown over it
    sc.add(ball(0, 24, 22, 27, 18, 19, .8), "velvet2", "seat", "seat", True, cloth(0, 8, .12), ink=True)
    # four plinths
    for i, (x, y, z) in enumerate(PED):
        k = dict(grp=f"ped{i}", ink=True); st = bricks(13, 60, seed=20 + i, rough=.4)
        sc.add(loft([(z - 90, 15, 11, x, y, 5), (z - 7, 15, 11, x, y, 5)], 32), "stone", name="shaft", paint=lambda R, N, P, x=x: dict(add=np.where(np.mod(np.floor(R[:, 0] - x), 5) == 0, -.14, 0)), boost=.06, **k)
        sc.add(loft([(z - 7, 17, 13, x, y, 5), (z - 5, 21, 15, x, y, 5), (z, 21, 15, x, y, 5)], 32), "stone", name="cap", boost=.10, line=.6, **k)
    # the ledge the vault stands on, and six niches under it
    Z = lambda row: (sc.R0 - row + 78 * sc.se) / sc.ce
    def bx(c0, c1, r0, r1, y, mat, name, paint=None, dep=8, grp="ledge", **k): sc.add(box(c0 - 97.5, c1 - 97.5, y, y + dep, Z(r1), Z(r0)), mat, grp, name, False, paint, ink=True, **k)
    bx(-3, 198, 264, 430, -62, "stone", "back", bricks(11, 20, seed=8), 4, boost=-.24)
    bx(-3, 198, 263, 280, -78, "stone", "lintel", bricks(40, 34, seed=31, rough=.6), 20, boost=.05)
    bx(-3, 198, 280, 295, -80, "stone", "lintel2", bricks(40, 48, seed=77, rough=.5), 20, boost=-.02)
    sc.add(box(-110, 110, -84, -50, Z(264) - 2, Z(259)), "stone", "ledge", "lip", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 200), 41) == 0, -.2, 0), lp=np.tile([[0.0, -90.0, Z(259) + 9]], (len(P), 1))), ink=True, boost=.02)
    for r0, r1 in ((346, 349.5), (401, 430)): bx(-3, 198, r0, r1, -76, "stone", f"sill{r0}", bricks(40, 26, seed=r0, rough=.7), 18, boost=.04)
    for c0, c1 in ((-3, 4), (63.5, 67), (128, 131.5), (191, 198)): bx(c0, c1, 295, 403, -75, "stone", f"pier{c0}", bricks(15, 40, seed=c0 + 50), 18, boost=.03)


ROOMS = {1: (room1, 170, (40, 48, 156, 142)), 2: (room2, 422, (40, 58, 156, 158)), 3: (room3, 422, (40, 28, 156, 190))}

if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; n = int(A[0]); fn, H, (x0, y0, x1, y1) = ROOMS[n]; t0 = time.time()
    if "flip" in A:                                                                      # flip <first> <last>: 20 frames a second
        for i in range(int(A[2]), int(A[3])):
            sc = Scene(25); room1(sc, flip=i / 20); png(os.path.join(OUT, f"_flip{i:02d}.png"), with_face(sc, x0 - 98, y0, x1 - 98, y1))
        print("ok flip", A[2:], round(time.time() - t0, 1), "s"); sys.exit()
    ph = [a for a in A if a[0] == "~"]
    if ph:
        for a in ph:
            PH = int(a[1:]); sc = Scene(25); fn(sc)
            if n == 3: goblin(sc, (0, 14, 44), "king", pose="seat")
            png(os.path.join(OUT, f"_l{n}p{PH}.png"), with_face(sc, -98, 0, W - 98, H))
    elif "f" in A:
        ids = [int(a[1:]) for a in A if a[0] == "#"] or range(8)
        for i in ids:
            sc = Scene(25); fn(sc, **FR[i])
            if n == 3: goblin(sc, (0, 14, 44), "king", pose="seat", **FR[i])
            png(os.path.join(OUT, f"_r{n}f{i}.png"), with_face(sc, x0 - 98, y0, x1 - 98, y1))
    else:
        sc = Scene(25); fn(sc)
        if n == 3: goblin(sc, (0, 14, 44), "king", pose="seat")
        png(os.path.join(OUT, f"room{n}.png"), with_face(sc, -98, 0, W - 98, H))
    hold = sc.at(sc.hold); print("hold", n, round(hold[0] + 98, 1), round(hold[1], 1))
    print("ok room", n, A[1:], round(time.time() - t0, 1), "s")
