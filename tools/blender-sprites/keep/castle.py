"""The demon castle that comes up out of the Burning Rift, for lands.py: horned, a gate like a mouth, and fire all round it."""
from keng import *
FIRES = 6                                                                                  # pictures of its fire, round and round


class Sunk:
    """a scene in which everything stands `dz` lower; the ground hides what is under it"""
    def __init__(n, sc, dz): n.sc, n.d = sc, np.array([0.0, 0.0, dz])
    def __getattr__(n, k): return getattr(n.sc, k)
    def lit(n, d): return dict(d, lp=d["lp"] + n.d) if "lp" in d else d
    def add(n, geo, mat, grp="room", name="", smooth=False, paint=None, rest=None, **k):
        V = np.array(geo[0], float); n.sc.add((V + n.d, geo[1]), mat, grp, name, smooth, (lambda R, N, P: n.lit(paint(R, N, P - n.d))) if paint else None, V if rest is None else rest, **k); return n


def tongue(sc, x, y, z, w, h, sd, ph, grp, mat="flame", hot=.34, sway=.8, fall=.58):
    """one tongue of fire: it leans and stretches in a round of FIRES pictures, the bend running up it"""
    q = 2 * math.pi * ph / FIRES; a, b = float(h1(sd * 3.7)) * 6.28, float(h1(sd * 5.9)) * 6.28; hh = h * (1 + .13 * math.sin(q + a) + .05 * math.sin(2 * q + b)); lean = lambda t: w * sway * t * math.sin(5.2 * t - q + b); wide = lambda t: w * max(.06, (1 - t) ** .72 * (.72 + .62 * math.sin(math.pi * min(1, t * 1.55 + .12)))); T = np.linspace(0, 1, 9)
    def fn(R, N, P): t = np.clip((R[:, 2] - z) / hh, 0, 1); off = np.abs(R[:, 0] - x - np.interp(t, T, [lean(v) for v in T])) / np.interp(t, T, [wide(v) for v in T]); return dict(add=np.clip(hot - t * fall - off ** 1.6 * .30, -.48, .34))
    sc.add(loft([(z + hh * t, wide(t), wide(t) * .8, x + lean(t), y, 2) for t in T], 10), mat, grp, "flame", True, fn, cast=False, line=.4)


def claw(sc, P, r, mat, grp, name, boost=.05):
    sc.add(tube(P, lambda t: r * (1 - t) ** .75 + .12, 8), mat, grp, name, True, ink=True, line=.4, boost=boost)


def spire(sc, x, y, z, r, h, lean, grp, name):
    """a roof like a thorn"""
    sc.add(loft([(z, r * 1.45, r * 1.45, x, y, 2), (z + h * .10, r * 1.05, r * 1.05, x, y, 2), (z + h * .38, r * .58, r * .58, x + lean * .10, y, 2), (z + h * .70, r * .26, r * .26, x + lean * .44, y, 2), (z + h, .1, .1, x + lean, y, 2)], 12), "obsid", grp, name, False, lambda R, N, P: dict(add=np.where(np.mod(np.floor((R[:, 2] - z) / 3.2), 2) == 0, .05, -.07)), ink=True, boost=.02)


def keep_tower(sc, x, y, z, r, h, sd, grp, roof, lean, claws=5):
    """round, wider at its head, claws round the rim, fire behind its slits"""
    G, R = drum(x, y, r * 1.12, z, z + h, 24, r1=r * .92); sc.add(G, "obsid", grp, f"t{sd}", False, drum_lit(5.4, 6.4, sd, x, y, r, mat="obsid"), R, ink=True)
    sc.add(lathe(x, y, z + h - 4, [(r * .92, 0), (r * 1.42, 4.2), (r * 1.42, 7.4), (r * 1.1, 7.6)], 20), "obsid", grp, f"rim{sd}", False, lambda R_, N, P: dict(add=np.where(np.mod(np.floor((np.arctan2(R_[:, 1] - y, R_[:, 0] - x) + 9) * 7 / math.pi), 2) == 0, .07, -.05)), ink=True, boost=.07, line=.5)
    for i in range(claws):
        a = math.pi * (1 + i / (claws - 1)) - .35 * (1 - 2 * i); c, d = math.cos(a), math.sin(a); f = lambda k, up: (x + c * r * k, y + d * r * k, z + h + up); claw(sc, [f(1.25, 1), f(1.85, 3.6), f(1.75, 8.6)], 1.15, "obsid", grp, f"cl{sd}{i}", .10)
    spire(sc, x, y, z + h + 3.4, r, roof, lean, grp, f"sp{sd}")
    for i, zz in enumerate((.46, .74)): sc.add(box(x - .95, x + .95, y - r * 1.16, y - r * .8, z + h * zz, z + h * zz + 5.4), "hot", grp, f"slit{sd}{i}", False, cast=False, line=.3)


def eye(sc, x, y, z, w, h, side, grp, name):
    """a slanted window, bright: the two of them make a face of the wall"""
    sc.add(move(slab([(-w * .95, -h * .55), (w * .1, -h * .25), (w * .95, h * .95), (-w * .35, h * .30)] if side > 0 else [(w * .95, -h * .55), (-w * .1, -h * .25), (-w * .95, h * .95), (w * .35, h * .30)][::-1], 1.0), x, y, z), "hot", grp, name, False, cast=False, line=.3)


def castle(sc, x, y, z, u, ph):
    """x, y: the middle of its gate; u: how far it is up, 0..1"""
    if u <= 0: return
    s = Sunk(sc, -(1 - u) * 128); g = "dcastle"; crack = lambda k: (lambda R, N, P: (lambda w, zz: dict(mat=np.where(w < .034 * np.clip(1.15 - zz / 40, 0, 1), MI["lava"], MI["obsid"]), add=np.where(w < .034 * np.clip(1.15 - zz / 40, 0, 1), .10 - zz * .006, np.where(h1(np.floor(P[:, 0] / 3.4) * 3.3 + np.floor(P[:, 2] / 3) * 9.1 + k) > .82, -.12, np.where(h1(np.floor(P[:, 0] / 2.6) * 5.3 + np.floor(P[:, 2] / 2.4) * 2.9 + k) > .90, .12, 0)))))(np.abs(vnoise(P[:, 0] / 7, P[:, 2] / 8, 71 + k) * .7 + vnoise(P[:, 0] / 3, P[:, 2] / 4, 73) * .3 - .5), P[:, 2] - z))
    # the rock it stands on, torn up with it
    n = 26; V, F = [], []
    for j, (zz, k) in enumerate(((-30, 1.0), (0, 1.06), (6, .92), (9.5, .78))):
        for i in range(n): a = 2 * math.pi * i / n; q = k * (1 + .16 * (float(h1(i * 3.3 + 5)) - .5) + .05 * math.sin(i * 2.4)); V.append((x + 34 * q * math.cos(a), y + 17 + 19 * q * math.sin(a), z + zz + (2.6 * (float(h1(i * 5.1 + j)) - .5) if j else 0)))
    for j in range(3):
        for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]
    c = len(V); V.append((x, y + 17, z + 9.5)); F += [(3 * n + i, 3 * n + (i + 1) % n, c) for i in range(n)]
    s.add((V, F), "obsid", "dcrock", "rock", False, crack(1), ink=True, boost=.0); b0 = z + 8.5
    # the great tower in the middle: a horned head over everything
    ky = y + 25; s.add(loft([(b0, 14, 11, x, ky, 5), (b0 + 38, 11.4, 9, x, ky, 5), (b0 + 50, 10.4, 8.6, x, ky, 5), (b0 + 57, 14.4, 11, x, ky, 5), (b0 + 68, 14.4, 11, x, ky, 5), (b0 + 72, 11.0, 8.6, x, ky, 5)], 24), "obsid", g + "k", "keep", False, crack(4), ink=True, boost=.05)
    for q in (-1, 1):
        claw(s, [(x + q * 12.5, ky - 4, b0 + 64), (x + q * 25, ky - 5, b0 + 67), (x + q * 31, ky - 5, b0 + 82), (x + q * 25, ky - 5, b0 + 102)], 4.4, "hornb", g + "k", f"horn{q}", .06)
        eye(s, x + q * 6.4, ky - 11.6, b0 + 61, 5.0, 6.4, q, g + "k", f"eye{q}")
        for i, (a, h) in enumerate(((5.2, 9), (10.4, 7))): claw(s, [(x + q * a, ky - 6, b0 + 70), (x + q * a * 1.12, ky - 6, b0 + 71 + h)], 1.9, "obsid", g + "k", f"pin{q}{i}", .08)
    spire(s, x, ky, b0 + 70, 4.6, 27, 0, g + "k", "ksp")
    for i, (a, zz) in enumerate(((-4, 38), (4, 38), (0, 46))): s.add(box(x + a - .9, x + a + .9, ky - 11.4, ky - 8, b0 + zz, b0 + zz + 5), "hot", g + "k", f"kw{i}", False, cast=False, line=.3)
    # two behind, two before
    for q, h, sd in ((-1, 58, 3), (1, 51, 4)): keep_tower(s, x + q * 20.5, y + 27, b0, 4.8, h, sd, f"{g}b{q}", 25, q * 4, 0)
    # the wall and its mouth
    s.add(box(x - 25, x + 25, y + 5, y + 12, b0 - 2, b0 + 25), "obsid", g + "w", "wall", False, crack(7), ink=True, boost=.06)
    for i in range(-3, 4):
        if abs(i) > 1: s.add(loft([(b0 + 25, 2.2, 1.8, x + i * 6.6, y + 6.6, 4), (b0 + 28, 1.8, 1.5, x + i * 6.6, y + 6.6, 4), (b0 + 33, .1, .1, x + i * 6.6, y + 6.6, 2)], 8), "obsid", g + "w", f"mer{i % 2}", False, ink=True, line=.4, boost=.10)
    s.add(move(slab([(-12.4, 0), (-13, 26), (-10, 36), (-4, 40), (0, 47), (4, 40), (10, 36), (13, 26), (12.4, 0)], 6), x, y + 4.6, b0 - 2), "obsid", g + "g", "front", False, crack(9), ink=True, boost=.12)
    s.add(move(slab([(-7.6, 0), (-8.6, 11), (-5.6, 19), (0, 23), (5.6, 19), (8.6, 11), (7.6, 0)], 1.4), x, y + 1.0, b0 - 3), "hot", g + "g", "maw", False, lambda R, N, P: dict(add=np.clip(.36 - np.hypot(R[:, 0] - x, (P[:, 2] - b0 - 2) * .8) * .045, -.40, .34)), cast=False, line=.5)
    for i, (a, l, up) in enumerate(((-5.6, 9.4, 15.0), (-2.0, 6.2, 18.6), (2.0, 6.2, 18.6), (5.6, 9.4, 15.0))): s.add(loft([(b0 - 1 + up - l, .1, .1, x + a, y - .6, 2), (b0 - 1 + up, 1.35, 1.0, x + a, y - .6, 2)], 6), "bone", g + "g", f"fang{i}", False, cast=False, line=.4, boost=.12)
    for q in (-1, 1): claw(s, [(x + q * 10, y + 3, b0 + 31), (x + q * 17, y + 1, b0 + 34), (x + q * 18.6, y + 1, b0 + 46)], 2.6, "hornb", g + "g", f"ghorn{q}", .10)
    for q, h, sd in ((-1, 45, 5), (1, 50, 6)): keep_tower(s, x + q * 29, y + 9, b0 - 4, 6.0, h, sd, f"{g}f{q}", 33, q * 5, 2)
    # steps down to the road
    for i in range(3): s.add(box(x - 7 - i * 1.6, x + 7 + i * 1.6, y - 2.4 - i * 3.0, y + 1 - i * 3.0, z - 4, b0 - 2.6 - i * 2.6), "obsid", g + "s", f"st{i}", False, ink=True, line=.5, boost=.16 - i * .03)


def blaze(sc, x, y, z, u, ph):
    """what burns behind it, on it and round its foot; u as in castle"""
    k = .35 + .65 * u
    for i, (a, b, w, h, sd) in enumerate(((0, 52, 18, 84, 1), (-11, 52, 17, 83, 2), (12, 52, 17, 81, 3), (-24, 50, 18, 83, 4), (25, 50, 18, 80, 5), (-37, 46, 16, 76, 6), (37, 46, 16, 72, 7), (-47, 40, 11, 56, 8), (47, 40, 11, 52, 9))): tongue(sc, x + a, y + b, z, w * (.6 + .4 * u), h * k, 10 + sd, ph, f"blz{i}", "blaze", .30, .34, .50)
    for i, (a, b, w, h, sd) in enumerate(((-17, 45, 13, 78, 1), (18, 45, 13, 76, 2), (-6, 46, 12, 74, 3), (7, 46, 12, 72, 4), (-30, 42, 14, 72, 5), (30, 42, 14, 70, 6), (-42, 36, 10, 52, 7), (42, 36, 10, 48, 8), (-33, 17, 9, 74, 9), (34, 17, 9, 72, 10))): tongue(sc, x + a, y + b, z, w * (.6 + .4 * u), h * k, 20 + sd, ph, f"bly{i}", "flame", .24, .4)
    for i, (a, b, w, h) in enumerate(((-38, 14, 7.0, 44), (39, 14, 7.0, 41), (-32, 0, 5.8, 31), (32, 0, 5.8, 33), (-23, -4, 4.6, 24), (23, -4, 4.6, 22), (-15.4, -7, 3.2, 14), (15.8, -7, 3.2, 15), (-44, 23, 6, 48), (45, 23, 6, 45))): tongue(sc, x + a, y + b, z, w, h * (1.35 - .35 * u), 30 + i, ph, f"ring{i}")
    if u <= .3: return
    s = Sunk(sc, -(1 - u) * 128); b0 = z + 8.5
    for i, (a, b, zz, w, h) in enumerate(((-31, -4, 20, 4.4, 27), (31.4, -4, 22, 4.4, 27), (-15.5, 14, 30, 3.0, 20), (16, 14, 28, 3.0, 19), (-12.6, 15, 66, 3.4, 27), (12.8, 15, 66, 3.4, 25), (-19, 3.4, 20, 4.0, 24), (19, 3.4, 20, 4.0, 23), (-8, 12, 38, 3.4, 20), (8.4, 12, 38, 3.4, 22))): tongue(s, x + a, y + b, b0 + zz, w, h, 50 + i, ph, f"onit{i}")
