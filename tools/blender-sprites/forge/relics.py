"""The eight dungeon relics (one from each dungeon's last chest), drawn like Grubbins' nineteen: clear 40x40 cells, foot on row 34.
RUN  blender -b --factory-startup -P relics.py [-- name ...]   -> out/_it_<id>.png full size, out/_sm_<id>.png at .76 for the racks. Then node export.cjs"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feng import *
from goods import S, scene, put
from items import chain, mt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
near = lambda r, x, z, q: np.hypot(r[:, 0] - x, r[:, 2] - z) < q


def seg(r, a, b, w):
    """painted line from a to b on a front face"""
    ax, az = a; dx, dz = b[0] - ax, b[1] - az; t = np.clip(((r[:, 0] - ax) * dx + (r[:, 2] - az) * dz) / (dx * dx + dz * dz), 0, 1)
    return np.hypot(r[:, 0] - ax - t * dx, r[:, 2] - az - t * dz) < w


def gravewhisper(sc):
    # a reaper's blade: bone haft, a long green-edged hook, a small skull where they meet
    R = rot("y", 16); at = (-3.5, 0, 0)
    put(sc, tube([(0, 0, 0), (1.2, 0, 12), (-.4, 0, 24), (0, 0, 33)], 1.5, 8), "wood2", "haft", R, at, boost=.10, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 6.5) < 1.2, .30, 0)))
    n = 14; A, B = [], []
    for i in range(n + 1):
        t = i / n; A.append((-1 + 19.5 * t, 34.5 + 4.6 * math.sin(math.pi * min(t * 1.15, 1) * .72) - 15.5 * t ** 2.1)); B.append((-1 + 19.3 * t, 27.0 + 6.4 * math.sin(math.pi * t * .62) - 13.8 * t ** 2.0))
    edge = lambda r: np.min([np.hypot(r[:, 0] - x, r[:, 2] - z) for x, z in B], axis=0)
    put(sc, slab(A + B[::-1], 1.7), "steel", "blade", R, at, False, paint=lambda r, N, P: dict(mat=mt(edge(r) < 1.9, "venom", "steel"), add=np.where(edge(r) < 1.0, .42, np.where(edge(r) < 1.9, .16, -.04))))
    put(sc, ball(0, -1.6, 31.0, 3.7, 3.2, 3.6, U=16, Vn=12), "bone", "skull", R, at, boost=.10); put(sc, box(-2.0, 2.0, -4.4, -1.4, 26.4, 28.6), "bone", "jaw", R, at, False)
    for sx in (-1, 1): put(sc, ball(sx * 1.55, -4.2, 31.2, 1.05, .8, 1.15, U=8, Vn=6), "venom", f"eye{sx}", R, at, boost=.10)
    put(sc, loft([(-2.4, .3, .3, 0, 0, 2), (1.6, 1.9, 1.9, 0, 0, 2)], 8), "iron", "butt", R, at, boost=.1)
    for i, (x, z, q) in enumerate(((13.0, 10.5, 1.1), (9.6, 5.0, .8), (15.0, 3.4, .7))): put(sc, ball(x, -2, z, q, q, q * 1.5, U=6, Vn=4), "venom", f"wisp{i}", boost=.35)


def forgemaster(sc):
    # a smith's great hammer: black iron head bound in gold, the rune on its cheek still hot
    R = rot("y", 30) @ rot("z", -14); at = (-9.5, 0, .5)
    put(sc, tube([(0, 0, 0), (0, 0, 25)], 1.75, 9, bend=False), "leather", "haft", R, at, boost=.06, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 2], 2.6) < 1.0, -.22, .06)))
    put(sc, ball(0, 0, -.6, 2.7, 2.5, 2.4, U=12, Vn=8), "gold", "pommel", R, at)
    rune = lambda r: seg(r, (-3.4, 26), (0, 31.6), .95) | seg(r, (3.4, 26), (0, 31.6), .95) | seg(r, (-2.0, 28.0), (2.0, 28.0), .8)
    put(sc, box(-8.4, 8.4, -5.0, 5.0, 23.4, 34.4, .8), "iron", "head", R, at, False, boost=-.04, paint=lambda r, N, P: dict(mat=mt(rune(r) & (r[:, 1] < 0), "ember", "iron"), add=np.where(rune(r) & (r[:, 1] < 0), .10, 0) + worn(3, .08)(r, N, P)["add"]))
    for sx in (-1, 1): put(sc, box(min(sx * 8.4, sx * 12.4), max(sx * 8.4, sx * 12.4), -5.9, 5.9, 22.4, 35.4, .4), "gold", f"face{sx}", R, at, False, boost=.02 if sx < 0 else -.06, paint=lambda r, N, P: dict(add=np.where(np.abs(r[:, 2] - 28.9) < .7, -.16, 0)))
    put(sc, loft([(20.6, 2.6, 2.6, 0, 0, 2), (23.6, 3.4, 3.4, 0, 0, 2)], 10), "gold", "socket", R, at)


def dirk(sc):
    # the guildmaster's: a needle of a blade, a snake for a guard, a coin in the pommel
    R = rot("y", 42) @ rot("z", 10); at = (-11.5, 0, 2.5)
    put(sc, slab([(-2.0, 11), (-2.5, 15), (-1.7, 27), (0, 39.5), (1.7, 27), (2.5, 15), (2.0, 11)], 1.7), "steel", "blade", R, at, False, paint=lambda r, N, P: dict(mat=mt((np.abs(r[:, 0]) < .6) & (r[:, 2] < 31), "gold", "steel"), add=np.where(np.abs(r[:, 0]) < .6, -.06, np.where(r[:, 0] < 0, .20, -.10))))
    put(sc, tube([(-7.0, 0, 13.2), (-6.0, 0, 9.8), (-2.4, 0, 10.4), (2.4, 0, 9.4), (6.0, 0, 10.0), (7.2, 0, 6.8)], lambda t: 1.9 - .7 * abs(t - .5), 9), "coin", "snake", R, at)
    put(sc, ball(-7.0, 0, 13.6, 1.8, 1.5, 1.7, U=10, Vn=8), "coin", "snout", R, at, boost=.12)
    put(sc, tube([(0, 0, 1.6), (0, 0, 9)], 1.65, 8, bend=False), "velvet", "grip", R, at, boost=.06, paint=lambda r, N, P: dict(mat=mt(np.mod(r[:, 2] + r[:, 0] * .6, 2.8) < .8, "coin", "velvet")))
    put(sc, slab([(3.5 * math.sin(2 * math.pi * k / 16), -1.0 + 3.5 * math.cos(2 * math.pi * k / 16)) for k in range(16)], 2.6), "coin", "coin", R, at, False, paint=lambda r, N, P: dict(add=np.where(near(r, 0, -1, 1.3), -.34, np.where(near(r, 0, -1, 2.5), .10, -.12))))


def pelt(sc):
    # the alpha's hide: his head still on it, forelegs crossed over where a clasp holds them
    R = rot("z", 8); n = 26; V, F = [], []; rows = [(27, 8.0, 5.4), (22, 12.6, 7.2), (14, 13.4, 7.6), (7, 13.8, 7.8), (0, 13.0, 7.4)]
    for j, (z, rx, ry) in enumerate(rows):
        for k in range(n + 1):
            a = math.radians(-58 + 296 * k / n); f = 1 + .05 * math.sin(k * 2.3 + j); V.append((rx * math.cos(a) * f, ry * math.sin(a) * f, z + (3.4 * abs(math.sin(k * 1.9)) - .6 if j == len(rows) - 1 else .8 * math.sin(k * 2.1 + j * 2))))
    m = n + 1
    for j in range(len(rows) - 1):
        for k in range(n): F += [(j * m + k, (j + 1) * m + k, (j + 1) * m + k + 1), (j * m + k, (j + 1) * m + k + 1, j * m + k + 1)]
    tuft = lambda r, N, P: dict(add=np.where(h1(np.floor(r[:, 0] / 1.6 + np.sin(r[:, 2] * .9)) * 3.7 + np.floor(r[:, 2] / 3.4) * 7.9) > .72, .17, np.where(h1(np.floor(r[:, 0] / 1.6 + np.sin(r[:, 2] * .9)) * 3.7 + np.floor(r[:, 2] / 3.4) * 7.9) < .30, -.18, 0)))
    put(sc, (V, F), "fur", "hide", R, (0, 0, 1), paint=tuft); put(sc, loft([(2, 9.6, 4.0, 0, 1.4, 2), (24, 7.6, 3.6, 0, 1.4, 2)], 18), "leather", "back", R, (0, 0, 1), boost=-.16)
    for sx in (-1, 1): put(sc, tube([(sx * 9.0, -4.0, 23), (sx * 8.2, -8.6, 15), (sx * 6.6, -9.6, 6.4)], lambda t: 3.1 - .7 * t, 9), "fur", f"leg{sx}", R, (0, 0, 1), boost=.10, paint=tuft); put(sc, ball(sx * 6.4, -10.0, 5.2, 2.9, 2.6, 2.2, U=12, Vn=8), "fur", f"paw{sx}", R, (0, 0, 1), boost=.18)
    put(sc, tube([(-6.6, -8.4, 19.0), (0, -10.6, 17.4), (6.6, -8.4, 19.0)], 1.0, 8), "gold", "chain", R, (0, 0, 1), boost=.06)
    put(sc, ball(0, -1.4, 29.4, 7.0, 6.2, 5.6, U=20, Vn=14), "fur", "head", R, (0, 0, .4), boost=.07, paint=tuft); put(sc, ball(0, -7.8, 27.0, 3.2, 4.4, 2.8, U=14, Vn=10), "fur", "muzzle", R, (0, 0, .4), boost=.18); put(sc, ball(0, -12.0, 28.2, 1.4, .9, 1.1, U=8, Vn=6), "hole", "nose", R, (0, 0, .4))
    for sx in (-1, 1):
        put(sc, loft([(32, 2.5, 1.7, sx * 4.6, 0, 2), (38.4, .3, .3, sx * 6.2, .6, 2)], 8), "fur", f"ear{sx}", R, (0, 0, .4), boost=.05); put(sc, ball(sx * 3.0, -7.0, 30.2, 1.15, .8, .9, U=8, Vn=6), "ember", f"eye{sx}", R, (0, 0, .4)); put(sc, loft([(21.8, .2, .2, sx * 1.9, -10.6, 2), (24.8, .8, .8, sx * 1.9, -10.2, 2)], 6), "bone", f"fang{sx}", R, (0, 0, .4), boost=.3)


def heartwood(sc):
    # a breastplate that grew: ridged bark, green light in its heart, new leaves on the shoulders
    R = rot("z", 12); bark = lambda r, N, P: dict(mat=mt((np.abs(r[:, 0] + 1.3 * np.sin(r[:, 2] * .55)) < .75) & (r[:, 1] < 0) & (r[:, 2] < 13.5) & (r[:, 2] > 3), "venom", "wood"), add=np.where(np.mod(r[:, 0] + 1.5 * np.sin(r[:, 2] * .5 + np.floor(r[:, 0] / 3)), 3.0) < .95, -.24, np.where(h1(np.floor(r[:, 0] / 3) * 5 + np.floor(r[:, 2] / 5) * 3) > .7, .13, .02)))
    put(sc, loft([(1.5, 8.2, 6.0, 0, 0, 2.3), (7, 7.8, 6.2, 0, 0, 2.3), (14, 10.0, 7.6, 0, -.6, 2.3), (21, 12.2, 8.6, 0, -.8, 2.3), (26, 11.4, 7.4, 0, -.2, 2.4), (30, 8.4, 5.4, 0, .4, 2.4)], 32), "wood", "trunk", R, paint=bark, boost=.04)
    put(sc, loft([(29.4, 6.2, 4.4, 0, -.4, 2.2), (31.4, 5.6, 4.0, 0, 0, 2.2)], 20), "hole", "neck", R)
    for sx in (-1, 1): put(sc, ball(sx * 12.8, -1.0, 25.4, 5.4, 6.0, 5.2, U=12, Vn=9), "wood", f"knot{sx}", R, smooth=False, boost=.14, paint=lambda r, N, P: dict(add=np.where(np.mod(np.hypot(np.abs(r[:, 0]) - 12.8, r[:, 2] - 25.4), 2.6) < 1.0, -.22, .04)))
    put(sc, ball(0, -8.4, 18.6, 3.9, 2.4, 4.3, U=14, Vn=10), "venom", "heart", R, paint=lambda r, N, P: dict(add=np.clip(.52 - np.hypot(r[:, 0] + .8, r[:, 2] - 19.6) * .15, -.2, .5))); put(sc, ring((0, -8.0, 18.6), 4.6, 1.1, "y", 14), "wood2", "socket", R, smooth=False, boost=.16)
    leaf = [(0, 0), (2.2, 1.6), (3.0, 4.6), (0, 8.4), (-3.0, 4.6), (-2.2, 1.6)]
    for i, (x, z, a, s) in enumerate(((-13.6, 29.2, -30, .80), (-10.6, 29.6, 20, .62), (13.4, 29.2, 34, .78), (10.4, 29.4, -14, .60), (-7.6, 3.4, -150, .55), (7.8, 6.0, 128, .55))): put(sc, slab([(p * s, q * s) for p, q in leaf], 1.0), "venom" if i % 2 == 0 else "clothg", f"leaf{i}", R @ rot("y", a), tuple(R @ np.array((x, -3.4, z))), False, boost=.02 if i % 2 == 0 else .22, paint=lambda r, N, P: dict(add=np.where(np.abs(r[:, 0]) < .5, -.24, 0)))


def runeward(sc):
    # a slab of vault stone on a cord, its script lit blue
    chain(sc, "leather", 27, 8.4); R = rot("z", 10); c = 11.0; hexa = [(11.6 * math.sin(math.pi * k / 3 + math.pi / 6) * .92, c + 11.6 * math.cos(math.pi * k / 3 + math.pi / 6)) for k in range(6)]
    ln = lambda r: seg(r, (0, c - 6.6), (0, c + 6.6), .95) | seg(r, (0, c + 6.0), (4.6, c + 2.4), .9) | seg(r, (4.6, c + 2.4), (0, c - .8), .9) | seg(r, (0, c + 1.6), (-4.6, c - 2.4), .9) | seg(r, (-4.6, c - 2.4), (0, c - 5.6), .9)
    put(sc, slab(hexa, 4.4), "granite", "slab", R, smooth=False, paint=lambda r, N, P: dict(mat=mt(ln(r) & (r[:, 1] < 0), "glassb", "granite"), add=np.where(ln(r) & (r[:, 1] < 0), .46, -.10 + (h1(np.floor(r[:, 0] / 4) * 3 + np.floor(r[:, 2] / 4) * 7) - .5) * .18)))
    for k in range(6): a = math.pi * k / 3 + math.pi / 6; put(sc, ball(11.0 * .92 * math.sin(a), -1.2, c + 11.0 * math.cos(a), 2.1, 2.2, 2.1, U=6, Vn=4), "silver", f"stud{k}", R, smooth=False, boost=-.04)
    put(sc, box(-2.2, 2.2, -2, 2, 20.0, 24.0), "silver", "bail", R, smooth=False, boost=-.06)


def eclipse(sc):
    # a black sun: the disc eats the light, the crown of fire behind it does not
    chain(sc, "gold", 27, 8.6); R = rot("z", 8); c = 11.4; star = []
    for k in range(24): q = 12.6 if k % 2 == 0 and k % 4 == 0 else 10.8 if k % 2 == 0 else 8.6; a = 2 * math.pi * k / 24; star.append((q * math.sin(a), c + q * math.cos(a)))
    put(sc, slab(star, 2.0), "coin", "rays", R, (0, 1.6, 0), False, paint=lambda r, N, P: dict(add=np.clip(.38 - (np.hypot(r[:, 0], r[:, 2] - c) - 8) * .10, -.2, .36)))
    put(sc, slab([(8.0 * math.sin(2 * math.pi * k / 28), c + 8.0 * math.cos(2 * math.pi * k / 28)) for k in range(28)], 2.6), "hole", "moon", R, smooth=False, boost=.05, paint=lambda r, N, P: dict(mat=np.where(np.hypot(r[:, 0] - 2.0, r[:, 2] - c - 2.0) > 8.0, MI["ember"], np.where(near(r, -2.6, c - 2.4, 1.5) | near(r, 2.8, c + 1.6, 1.1), MI["cloak"], MI["hole"])), add=np.where(np.hypot(r[:, 0] - 2.0, r[:, 2] - c - 2.0) > 8.0, .30, -.06)))
    put(sc, box(-1.8, 1.8, -1.6, 2.4, 23.0, 26.4), "gold", "bail", R, smooth=False)


def halo(sc):
    # knocked askew, a piece of it gone, still shining
    R = rot("y", -15) @ rot("x", 22); V = v3(0, 0, 15.5)
    pts = [(13.2 * math.cos(math.radians(a)), 13.2 * math.sin(math.radians(a)), 0) for a in range(-52, 279, 11)]
    put(sc, tube(pts, 2.5, 12), "coin", "ring", R, tuple(V), boost=.10, paint=lambda r, N, P: dict(add=np.where(np.mod(np.degrees(np.arctan2(r[:, 1], r[:, 0])) + 360, 30) < 5, -.26, np.where(r[:, 2] > 1.2, .14, 0))))
    for i, (a, dz, q) in enumerate(((-66, -2.6, 12), (-73, -6.6, -24))): p = R @ v3(13.4 * math.cos(math.radians(a)), 13.4 * math.sin(math.radians(a)), dz); put(sc, box(-2.0 + i * .5, 2.0 - i * .5, -1.8, 1.8, -1.9 + i * .5, 1.9 - i * .5, .5), "coin", f"chip{i}", rot("y", q + 20), tuple(V + p), False, boost=.06)
    for i in range(8): a = math.radians(i * 45 + 14); put(sc, slab([(-.75, 0), (0, 5.4 if i % 2 else 3.6), (.75, 0)], .8), "coin", f"ray{i}", R @ rot("z", 0), tuple(V + R @ v3(12.6 * math.cos(a), 12.6 * math.sin(a), 3.2)), False, boost=.45) if math.sin(a) > -.55 or abs(math.cos(a)) > .7 else None
    for i, (x, z, q) in enumerate(((-13.5, 4.0, .9), (3.0, 1.8, .7), (12.4, 6.2, .8))): put(sc, ball(x, -3, z, q, q, q, U=6, Vn=4), "coin", f"mote{i}", boost=.5)


RELICS = dict(gravewhisper_blade=gravewhisper, forgemasters_hammer=forgemaster, guildmasters_dirk=dirk, alphas_pelt=pelt, heartwood_bark=heartwood, runeward_talisman=runeward, eclipse_pendant=eclipse, fallen_halo=halo)
FIT = dict(alphas_pelt=.86, heartwood_bark=.90, runeward_talisman=.92, eclipse_pendant=.90, forgemasters_hammer=.90, gravewhisper_blade=.92, guildmasters_dirk=.93)

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in RELICS:
        if a and n not in a: continue
        for tag, s in (("it", 1.0), ("sm", .76)):
            sc = scene(); RELICS[n](sc)
            for p in sc.parts: p["V"] = np.array(p["V"]) * FIT.get(n, 1) * s
            png(os.path.join(OUT, f"_{tag}_{n}.png"), sc.render(-S // 2, 0, S // 2, S, alpha=True))
    print("ok relics", a)
