"""The Eclipse Spire's, the Fallen Cathedral's and the Rogue's Den's other rooms (4 is where the boss waits)."""
from props import *
from rooms2 import lozenge
QM = lambda m: (lambda q: q.m == MI[m])
DISC = lambda m, trim: (lambda R, N, P: (lambda d: dict(mat=np.where(d < 7, MI["hole"], np.where(d < 10, MI[trim], np.where((R[:, 2] > 30) | (R[:, 2] < 3), MI[trim], MI[m]))), add=np.where(d < 7, 0, np.where(d < 10, .05, -.08))))(np.hypot(R[:, 0] - 32, R[:, 2] - 17)))
def stars(c, r, p=.985, s=2): return h1(np.floor(c / s) * 5.31 + np.floor(r / s) * 9.77) > p
def lantern(sc, x, y, z, i=.6, rad=54): g = f"lan{x:.0f}_{y:.0f}"; sc.add(box(x - 3.4, x + 3.4, y - 3, y + 3, z - 6, z + 4), "black", g, "f", False, ink=True, boost=.2, line=.4); sc.add(box(x - 2, x + 2, y - 3.8, y - 3, z - 4, z + 2), "flame", g, "flame", False, ink=False, cast=False); sc.lamp((x, y - 14, z), i, rad, True, False)
def pew(sc, c, r, a, L=21, brk=False):
    f = Fig(sc, at(c, r), rot("z", a), f"pew{c}_{float(r):.0f}"); f.add(box(-L, L, -5, 5, 9, 11.5), "wood", "seat", False, planks(5, "y", "x", 3, 1, "wood", 60), boost=-.06, line=.6); f.add(box(-L, L, 4, 6, 9, 25), "wood", "back", False, planks(7, "z", "x", 5, CE, "wood", 60), boost=-.04, line=.6); [f.add(box(q * L - 1.6, q * L + 1.6, -6, 7, 0, 27 if not brk or q > 0 else 12), "wood", f"end{q}", False, line=.6, boost=.02) for q in (-1, 1)]
def sack(sc, c, r, s, sd, mat="canvas"): p = at(c, r); g = f"sack{c}_{r}"; sc.add(ball(p[0], p[1], 6 * s, 8 * s, 6 * s, 7 * s, .9, 14, 9), mat, g, "b", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 4, P[:, 2] / 4, sd) > .6, .06, -.10)), ink=True); sc.add(ball(p[0] + 1, p[1], 13.4 * s, 2.8 * s, 2.6 * s, 2.6 * s, U=8, Vn=5), mat, g, "k", True, ink=True, boost=-.04)


# ================================================================== The Eclipse Spire
def eclipse_spire2(sc):
    """the observatory: all midnight, the wall open to the stars and their paths laid in the floor"""
    key(sc, .19, .40); WX = rep([-168, -118, -68, 68, 118, 168]); k = 1 if F.k == 1 else .62
    stone_room(sc, "night", hw=27, sp=50, holes=[(x, 19, 24, 60) for x in WX], shut="slide", lm="night", lp=lambda R, N, q: (lambda x, z: (lambda d, e: dict(mat=np.where((d < 15) & (e > 12), MI["silver"], np.where(np.abs(x) < 1.4, MI["hole"], np.where((np.abs(d - 20) < 1.2) | (z < 4), MI["silver"], MI["starfl"]))), add=np.where((d < 15) & (e > 12), .10, np.where(stars(x, z, .97), .3, -.04))))(np.hypot(x, z - 44), np.hypot(x - 6, z - 46)))(R[:, 0], R[:, 2]), side="plate", sm="starfl", sp_=DISC("starfl", "silver"), tmat="night", seed=6, ch=14, bw=28, rough=.8, fl="starfl", torches=False, glow="g_blue", warm=False)
    [bowl(sc, (sd * (CW() + 7), Y(G0), 31), .6, "bluefire", .34, 46, False, ph=sd) for sd, d in SIDES]
    def out(x):
        def f(R, N, P): c, r = P[:, 0], 90 - P[:, 2] * CE; d = np.hypot(c + 118, r - 34); e = np.hypot(c + 112, r - 32); mn = (d < 13) & (e > 9) & (F.k == 1); st = stars(c, r, .972) ; mw = n2((c + r * 1.6) / 34, (r - c * .3) / 12, 4) > .60; return dict(mat=np.where(mn, MI["soul"], np.where(st, MI["soul"], MI["sky"])), add=np.where(mn, .18, np.where(st, .1 + .2 * h1(np.floor(c / 2) * 3.1), tone(np.where(mw, 3.2, 1.6 + r * .010)))))
        return f
    for x in WX: back(sc, x - 24, x + 24, 14, 100, "sky", 9, out(x)); sc.add(box(x - 21, x + 21, -5, 5, H(24) - 4, H(24)), "silver", f"sill{x}", "s", False, ink=True, boost=-.16); sc.lamp((x, -26, 36), .28, 40, False, False)
    for x in rep([-93, 93, -143, 143, -43, 43, -193, 193]): column(sc, x, 94, 6.5, 150, "night", 5)
    def scope(x, f):                                                                        # the great brass glass, trained on the window
        g = f"scope{x}"; a, b = np.array([x + f * 26, -34, 24.0]) , np.array([x - f * 20, -20, 24 + 44 * k]); u = lambda v: tuple(a + (b - a) * v); post(sc, x, 108, 12, 5, "night", 40, 3, name=g + "p", cap=False)
        [sc.add(tube([(x + q * 13, -30 + abs(q) * 6 - 10 * (q == 0), 4), (x + 1, -27, 40 * k + 4)], 1.8, 7, bend=False), "wood2", g, f"l{q}", False, ink=True, boost=.05) for q in (-1, 0, 1)]
        sc.add(tube([u(0), u(.36)], 4.4 * k + .6, 14, bend=False), "brass", g, "t1", True, ink=True); sc.add(tube([u(.34), u(1)], 7.4 * k + .6, 16, bend=False), "brass", g, "t2", True, lambda R, N, P: dict(add=np.where(np.abs(np.mod((P[:, 0] - x) * .8 + P[:, 2], 26) - 3) < 1.2, .2, -.02)), ink=True, boost=.04); sc.add(tube([u(.97), u(1.06)], 9.2 * k + .6, 16, bend=False), "gold", g, "t3", True, ink=True); sc.add(ball(*u(1.07), 6.4 * k, 4 * k, 6.4 * k, U=12, Vn=8), "rune", g, "lens", True, ink=True, cast=False)
    scope(136, 1)
    def globe(c, r, s): p = at(c, r); g = f"glb{c}"; sc.add(lathe(p[0], p[1], 0, [(7 * s, 0), (6 * s, 2 * s), (1.6 * s, 5 * s), (1.6 * s, 9 * s)], 14), "brass", g, "ft", True, ink=True); sc.add(ball(p[0], p[1], 17 * s, 8 * s, 8 * s, 8 * s, 1, 18, 12), "starfl", g, "b", True, lambda R, N, P: dict(mat=np.where(n2((P[:, 0] - p[0]) / 4, P[:, 2] / 4, 3) > .56, MI["silver"], MI["starfl"]), add=np.where(n2((P[:, 0] - p[0]) / 4, P[:, 2] / 4, 3) > .56, -.14, .06)), ink=True); sc.add(ring((p[0], p[1], 17 * s), 11 * s, 1.1, "y", 26), "gold", g, "r1", False, ink=True, line=.5); sc.add(move(ring((0, 0, 0), 11 * s, 1.0, "z", 26), p[0], p[1], 17 * s, R=rot("y", 24)), "gold", g, "r2", False, ink=True, line=.5)
    globe(-150, 176, 1.15)
    CON = [[(-154, 214), (-116, 228), (-92, 204), (-60, 226), (-30, 208)], [(66, 176), (98, 206), (142, 214), (120, 244), (98, 206)], [(-150, 452), (-118, 474), (-124, 512), (-84, 530), (-54, 504), (-84, 474), (-118, 474)], [(52, 446), (92, 468), (132, 456), (156, 486), (128, 522), (92, 468)], [(-40, 588), (4, 566), (46, 590), (96, 574), (132, 600)]]
    def chart(q):
        for L in CON:
            for a, b in zip(L, L[1:]): over(q, strip(q, a, b, 1.1), "silver", -.20, 0)
            for i, (c, r) in enumerate(L): dx, dy = np.abs(q.c - round(C(c, r))), np.abs(q.r - round(float(M(r)))); over(q, (dx + dy < 6), "starfl", -.10, 0); over(q, (dx * dy == 0) & (dx + dy < 4 + i % 2 * 2) | (dx + dy < 2), "soul", .06 if i % 2 else -.08, 0)
    def dial(q, d, a):
        over(q, d < 116, None, -.06); over(q, d < 108, "starfl", np.where(stars(q.c, q.r, .988), .3, -.10), 0)
        for r0, r1, v in ((104, 109, -.06), (84, 87, -.14), (52, 55, -.12)): over(q, (d >= r0) & (d < r1), "silver", v, 0)
        k_ = np.mod(a * 12 / math.pi, 1); over(q, (d > 88) & (d < 103) & (k_ < .09), "silver", -.10, 0); k8 = np.mod(a * 4 / math.pi + .5, 1) - .5; ray = (d < 82) & (np.abs(k8) * d < (82 - d) * .16); k4 = np.mod(a * 2 / math.pi + .5, 1) - .5; big = (d < 100) & (np.abs(k4) * d < (100 - d) * .13); over(q, ray & (d > 16), "silver", np.where(k8 > 0, -.26, -.14), 0); over(q, big & (d > 16), "gold", np.where(k4 > 0, -.12, .02), 0)
        for r0, an, w, m in ((53, .9, 7, "gold"), (85, 2.5, 9, "rune"), (85, 5.2, 6, "ochre")): e = np.hypot(q.x - r0 * math.cos(an), q.y - Y(334) - r0 * math.sin(an)); over(q, e < w + 2.4, "starfl", -.2, 0); over(q, e < w, m, np.where(e < w * .5, .08, -.06), 0)
        over(q, d < 16, "soul", np.where(d < 9, .14, -.08), 0)
    Ground(sc, "starfl")(slabs(34, 46, seed=8, rough=.07, crack=.08, merge=1), blotch(44, .64, -.08, 3), speck(.004, .24), chart, ell(dial), speck(.012, -.12), shade()).done(); sc.lamp(at(0, 334, 24), .26, 70, False, False)
    def books(c, r, n, a): f = Fig(sc, at(c, r), rot("z", a), f"bk{c}"); [f.add(box(-8 + i % 2, 8 - i % 3, -5.4, 5.4, i * 3.4, i * 3.4 + 3.1), ("crimson", "blue", "leather", "ochre")[(i + n) % 4], f"b{i}", False, line=.5, boost=-.04) for i in range(n)]
    books(-166, 440, 4, 12); books(164, 560, 3, -16); books(-140, 432, 2, -20); candles(sc, 160, 178, (12, 8), "bluefire", .34, 34, False); candles(sc, -162, 572, (9, 14, 7), "bluefire", .34, 34, False)
    for i, x in enumerate(rep([-165, -55, 55, 165])): column(sc, Real(x), 660, 12, 34, "night", 9 + i, True)
    for c, r, n in aisle((250, 400, 550, 700, 850), 118): column(sc, c, r, 12, 30 + 50 * RD(n * 1.7), "night", n, n % 3 == 0)
    for c, r, n in more(120, .5, 4, row=.8): globe(c, r, 1.5) if n % 2 else books(c, r, 4, n * 31 % 90)


def eclipse_spire3(sc):
    """the sun terrace: a balcony at the top of the world, the hour laid out in brass"""
    key(sc, .23, .48, (-.55, -.30, .60)); SX, SY, SR = (-112, 38, 17) if F.k == 1 else (-112, 58, 11); t = ease(way("n")); begin(sc, 0, 26, True)
    def dusk(c, r): b = np.clip(.3 + (r + 6) / 21, 0, 3.6); cl = n2(c / 46, r / 7, 4); b = np.where(cl > .58, b - 1.0, np.where(cl < .40, b + .7, b)); sea = r > 62 + (n2(c / 22, c * 0, 6) - .5) * 9; b = np.where(sea, 2.0 + n2(c / 26, r / 5, 9) * 2.4 - (r - 62) * .03, b); d = np.hypot(c - SX, r - SY); b = np.where(d < SR + 9, np.maximum(b, 3.6), b); return np.full(len(c), MI["skyg"]), np.where(d < SR, np.where(np.hypot(c - SX - SR * .62, r - SY + SR * .42) < SR * .8, .4, 5), b)
    heaven(sc, dusk, "skyg"); passage(sc, 0, 26, "noonfl", drop=0, step=17, dark=.35, top=-20); [sc.lamp((0, y, 30), .10 + .4 * t, 44, True, False) for y in (20, 60)]
    top = H(70) if F.k == 1 else 44
    for q in (-1, 1): sc.add(box(q * 35 - 8, q * 35 + 8, -9, 7, 0, top), "day", "gate", f"p{q}", False, bricks(14, 40, seed=3, mat="day"), ink=True, boost=.04); sc.add(box(q * 35 - 10, q * 35 + 10, -11, 9, top, top + 5), "day", "gate", f"c{q}", False, ink=True, boost=.12); sc.add(ball(q * 35, -1, top + 12, 7, 7, 7, 1, 16, 11), "gold", "gate", f"o{q}", True, ink=True, boost=.06)
    lf = lambda q: (lambda R, N, P: (lambda x, z: (lambda d, a: dict(mat=np.where((d < 10) | (z < 3) | (x < 2) | ((d < 19) & (np.mod(a * 6 / math.pi, 1) < .34)), MI["gold"], MI["bronze"] if "bronze" in MI else MI["brass"]), add=np.where(d < 10, .10, np.where((d < 19) & (np.mod(a * 6 / math.pi, 1) < .34), .0, -.16))))(np.hypot(x - 26, z - 26), np.arctan2(z - 26, x - 26) + 7))(R[:, 0], R[:, 2])); north_leaves(sc, 0, 27, min(top - 8, 50), t, "plate", y=0, mat="brass", paint=lf)
    def rail(x0, x1):
        z = H(34) if F.k == 1 else 22; sc.add(box(x0, x1, -5, 5, 0, 5), "day", "bal", "b", False, bricks(14, 34, seed=5, mat="day"), ink=True); sc.add(box(x0, x1, -5, 5, z, z + 5), "day", "bal", "t", False, bricks(14, 34, seed=8, mat="day"), ink=True, boost=.10)
        for i, x in enumerate(np.arange(x0 + 7, x1 - 3, 11.5)): sc.add(lathe(x, 0, 5, [(2.0, 0), (3.6, z * .24), (3.4, z * .34), (1.7, z * .62), (2.6, z - 5)], 9), "day", f"blu{x0:.0f}", f"l{i % 2}", True, ink=True, line=.4, boost=.04)
    rail(-F.half - 20, -44); rail(44, F.half + 20)
    for x in rep([-100, 100, -170, 170]): post(sc, x, 90, 9, H(44) if F.k == 1 else 28, "day", 14, 4, name=f"bp{x}"); p = (x, 0, (H(44) if F.k == 1 else 28) + 4); sc.add(lathe(p[0], p[1], p[2], [(3, 0), (7, 3), (8.6, 8), (7.4, 9)], 14), "brass", f"urn{x}", "u", True, ink=True); [sc.add(tube([(x, 0, p[2] + 7), (x + 8 * math.sin(i * 2.4), -3 * math.cos(i * 1.7), p[2] + 16 + i % 3 * 3)], lambda v: 1.3 - v, 5), "ochre", f"urn{x}", f"g{i % 2}", False, ink=True, line=.4) for i in range(7)]
    sidewalls(sc, "day", 22, 14); side_leaves(sc, "plate", 24, mat="brass", paint=DISC("brass", "gold")); jamb_torches(sc, z=30)
    def dial(q, d, a):
        over(q, d < 122, None, -.07); over(q, d < 114, "day", -.02 + (h1(np.floor(a * 12 / math.pi + 30) * 3.7) - .5) * .07, 0); k = np.mod(a * 12 / math.pi, 1); over(q, (d < 114) & (d > 34) & (k * d * math.pi / 12 < 1.2), "mortar", 0, 0)
        for r0, r1, v in ((110, 115, .04), (86, 88.4, -.06), (31, 35, .04)): over(q, (d >= r0) & (d < r1), "gold", v, 0); over(q, (d >= r1) & (d < r1 + 1.6), None, -.12)
        h = np.mod(a * 6 / math.pi + .5, 1) - .5; wd = np.abs(h) * d * math.pi / 6; n = np.mod(np.round(a * 6 / math.pi), 3); over(q, (d > 91) & (d < 107) & (wd < np.where(n == 0, 5.0, 2.2) * (1 - (107 - d) / 26)), "gold", .0, 0); ry = np.mod(a * 4 / math.pi, 1) - .5; over(q, (d > 36) & (d < 82) & (np.abs(ry) * d * math.pi / 4 < (82 - d) * .24), "ochre", np.where(ry > 0, .0, .10), 0)
        over(q, d < 31, "gold", np.where(np.hypot(q.x - 7, q.y - Y(334) - 7) < 21, -.28, .06), 0)
        an, w = math.radians(-34), np.hypot(q.x, q.y - Y(334)); u = q.x * math.cos(an) + (q.y - Y(334)) * math.sin(an); v = -q.x * math.sin(an) + (q.y - Y(334)) * math.cos(an); over(q, (u > 0) & (u < 104) & (np.abs(v) < 7 * (1 - u / 104) + .8) & (w > 0), None, -.26, 1)
    Ground(sc, "noonfl")(slabs(36, 52, seed=12, rough=.07, crack=.16), blotch(46, .62, -.07, 3), blotch(34, .60, .06, 9), ell(dial), speck(.012, -.12), speck(.01, .12, 2, 5), shade()).done(far=4); sc.lamp((SX, -60, 60), .55, 150, True, False); sc.lamp(at(0, 330, 34), .20, 90, True, False)
    def pot(c, r, s, i): p = at(c, r); g = f"pot{c}_{float(r):.0f}"; sc.add(lathe(p[0], p[1], 0, [(5 * s, 0), (7.6 * s, 9 * s), (8.6 * s, 10 * s), (8 * s, 12 * s), (.2, 11 * s)], 16), "day", g, "p", True, lambda R, N, P: dict(add=np.where(np.abs(P[:, 2] - 6 * s) < 1, -.18, 0)), ink=True, boost=.04); bush(sc, p + [0, 0, 10 * s], 1.3 * s, i, "ochre")
    pot(-158, 170, 1.0, 1); pot(158, 170, 1.0, 2); pot(-160, 452, 1.0, 3); pot(160, 520, 1.0, 4); column(sc, 158, 440, 11, 18, "day", 5, True); column(sc, -160, 566, 11, 22, "day", 8, True); rubble(sc, 136, 452, 4, 5, "day"); rubble(sc, -138, 580, 4, 7, "day")
    for i, x in enumerate(spread(64)): column(sc, x, 660, 11, 20 + 18 * RD(i * 3.3), "day", 9 + i, i % 2 == 0) if i % 2 else pot(x, 662, 1.4, 20 + i)
    for c, r, n in aisle((250, 400, 550, 700, 850), 118): column(sc, c, r, 12, 26 + 44 * RD(n * 1.7), "day", n, n % 3 != 0)
    for c, r, n in more(120, .55, 4, row=.8): pot(c, r, 1.5, n)


def eclipse_spire4(sc):
    """totality: the sky gone black round a black sun, and the Warden under it"""
    key(sc, .16, .36, (0, -.30, .72)); t = ease(way("n")); begin(sc, 0, 28, True); cy, R_ = (34, 58) if F.k == 1 else (88, 46)
    def total(c, r):
        d = np.hypot(c, r - cy); a = np.arctan2(r - cy, c); st = .55 + 1.5 * n2(np.cos(a) * 2.6 + 9, np.sin(a) * 2.6 + 9, 4) + .5 * (np.sin(a * 11 + 1) > .6); b = 5.4 - np.maximum(d - R_, 0) / (R_ * .13 * st); cor = (d >= R_) & (b > .15); s_ = stars(c, r, .984); return np.where(cor, MI["corona"], np.where(d < R_, MI["hole"], np.where(s_, MI["soul"], MI["voids"]))), np.where(cor, b, np.where(d < R_, 0, np.where(s_, 2.6, 1.2 + n2(c / 40, r / 14, 7) * 1.6)))
    heaven(sc, total, "voids"); passage(sc, 0, 28, "voidfl", drop=0, step=17, dark=.8, top=-20, glow="day"); [sc.lamp((0, y, 30), .16 + .55 * t, 48, True, False) for y in (16, 58)]; top = 62 if F.k == 1 else 40
    for q in (-1, 1):
        x = q * 39; sc.add(loft([(0, 11, 10, x, 0, 9), (top * .8, 8, 7.4, x, 0, 9), (top * 1.2, 7, 6.6, x, 0, 9), (top * 1.2 + 11, .3, .3, x, 0, 9)], 20), "night", "gate", f"ob{q}", False, lambda R, N, P: (lambda z: dict(mat=np.where((np.abs(np.abs(P[:, 0] - x) - 3) < 1) & (np.mod(z, 13) < 9) & (z < top) & (z > 6), MI["corona"], np.where(z > top * 1.2, MI["gold"], MI["night"])), add=np.where((np.abs(np.abs(P[:, 0] - x) - 3) < 1) & (np.mod(z, 13) < 9) & (z < top) & (z > 6), -.16, 0)))(P[:, 2]), ink=True, boost=.08)
    lf = lambda q: (lambda R, N, P: (lambda x, z: (lambda d: dict(mat=np.where(d < 13, MI["hole"], np.where(d < 16.5, MI["corona"], np.where((z < 3) | (x < 2.4), MI["gold"], MI["night"]))), add=np.where(d < 13, 0, np.where(d < 16.5, .06, np.where(z < 3, -.10, .02)))))(np.hypot(x - 28, z - 25)))(R[:, 0], R[:, 2])); north_leaves(sc, 0, 29, 46 if F.k == 1 else 36, t, "plate", y=0, mat="night", paint=lf)
    for a, b in ((-F.half - 30, -52), (52, F.half + 30)):                                      # what is left of the wall
        for i, x in enumerate(np.arange(a, b - 8, 22)): h = (18 + 34 * RD(i * 3.7 + a)) * (1 if F.k == 1 else .55); sc.add(box(x, x + 21.4, -8, 8, 0, h), "night", f"rn{a:.0f}", f"b{i % 2}", False, bricks(12, 22, seed=i, mat="night"), ink=True, boost=.05)
    sidewalls(sc, "night", 26, 15); side_leaves(sc, "plate", 28, mat="night", paint=DISC("night", "gold")); [bowl(sc, (sd * (CW() + 7), Y(r), 27), .55, "flame", .28, 40, True, ph=r) for sd, d in SIDES for r in (G0,)]
    def rays(q): dx, dy = q.c + .5, (q.r - F.foot + 60) * 1.35; a = np.arctan2(dx, dy); d = np.hypot(dx, dy); w = n2(a * 9 + 7, a * 0 + 3, 5); on = w > .555; f = np.clip(1.15 - d / 640, 0, 1); q.a = np.where(on & (bay(q.c, q.r) < f), q.a + .10, q.a); q.a = np.where(on & (d < 210), q.a + .05, q.a)
    def seal(q, d, a):
        a3 = a + .2; over(q, d < 118, None, -.10); on = d < 110; over(q, on, "night", -.12 + (h1(np.floor(a3 * 8 / math.pi + 30) * 3.7) - .5) * .06, 0); over(q, on & (d > 72) & (np.mod(a3 * 8 / math.pi, 1) * d < 5), "hole", 0, 0); ln = .55 + n2(np.cos(a) * 3 + 9, np.sin(a) * 3 + 9, 4) * .9; b = 5.2 - (d - 48) / (7.4 * ln); cor = (d >= 48) & (b > .5); q.m = np.where(cor, MI["corona"], q.m); q.a = np.where(cor, tone(np.clip(np.floor(b + bay(q.c, q.r)), 0, 5)) - .02, q.a); over(q, d < 48, "hole", 0, 0); over(q, d < 45, "voids", tone(np.where(stars(q.x, q.y, .975), 4, .4)), 0); over(q, (d >= 106) & (d < 110), "gold", -.06, 0)
    def split(q):
        for i in range(8): an = i * math.pi / 4 + .35 + (RD(i * 3.1) - .5) * .3; ln = 180 + 130 * RD(i * 5.7); u = q.x * math.cos(an) + (q.y - Y(334)) * math.sin(an); v = -q.x * math.sin(an) + (q.y - Y(334)) * math.cos(an) + (n2(u / 24, u * 0 + i, 3) - .5) * 34 * np.clip((u - 100) / 80, 0, 1); w = 4.6 * (1 - u / ln); on = (u > 112) & (u < ln) & (np.abs(v) < w); over(q, (u > 112) & (u < ln) & (np.abs(v) < w + 1.6), "hole", 0, 0); over(q, on & (np.abs(v) < w * .55), "corona", np.where(u < 160, .0, -.16), 0)
    Ground(sc, "voidfl")(slabs(42, 56, seed=23, rough=.09, crack=.4), blotch(44, .62, -.08, 3), rays, split, ell(seal), speck(.014, -.12), shade()).done(far=4); sc.lamp(at(0, 334, 26), .60, 92, True, False); sc.lamp((0, -40, 30), .55, 110, True, False)
    for i, (c, r, h) in enumerate(((-156, 170, 26), (156, 170, 18), (-158, 470, 16), (158, 540, 24))): column(sc, c, r, 11, h, "night", 7 + i, True)
    rubble(sc, 134, 186, 4, 5, "night"); rubble(sc, -136, 486, 5, 8, "night"); rubble(sc, 150, 452, 4, 12, "night")
    for i, (c, r, z, s) in enumerate(((-92, 172, 26, .9), (98, 214, 32, .7), (-118, 226, 38, .6), (110, 566, 24, .8), (-96, 588, 30, .7))): p = at(c, r); sc.add(move(ball(0, 0, 0, 8 * s, 6 * s, 5 * s, .8, 7, 4), p[0], p[1], z, R=rot("y", i * 40) @ rot("z", i * 60)), "night", f"fl{i}", "d", False, ink=True, boost=.10)
    for i, x in enumerate(spread(46)): column(sc, x, 662, 11, 14 + 26 * RD(i * 3.3), "night", 9 + i, True)
    for c, r, n in aisle((250, 400, 550, 700, 850), 118): column(sc, c, r, 12, 20 + 60 * RD(n * 1.7), "night", n, True)
    for c, r, n in more(96, .6, 4, row=.8): rubble(sc, c, r, 5, n, "night", 6)


# ================================================================== The Fallen Cathedral
def fallen_cathedral2(sc):
    """the cloister: a square of grass the monks used to walk round"""
    key(sc, .20, .45); AX = rep([-172, -122, -72, 72, 122, 172]); stone_room(sc, "stone", hw=27, sp=46, holes=[(x, 19, 0, 40) for x in AX], shut="port", side="bars", seed=11, ch=12, bw=24, fl="tileA", torches=False, warm=False); jamb_torches(sc)
    for i, x in enumerate(AX):
        back(sc, x - 26, x + 26, 0, 74, "stone", 44, lambda R, N, P, x=x: (lambda b: dict(mat=b["mat"] if "mat" in b else np.full(len(P), MI["stone"]), add=np.asarray(b.get("add", 0)) - .34 + np.clip((P[:, 0] - x) * .004, -.1, .1)))(bricks(12, 24, seed=4, mat="stone")(R, N, P)) if False else dict(add=-.36 + np.where(np.mod(P[:, 2], 12) < 1, -.1, 0) + np.clip((P[:, 0] - x) * .005, -.1, .1)))
        sc.add(box(x - 26, x + 26, 0, 44, -4, -.4), "tileA", f"wk{x}", "w", False, lambda R, N, P: dict(add=-.16 - P[:, 1] * .004), cast=False)
        if i % 3 == 1: candles(sc, x, 82, (9, 13, 7), "flame", .36, 34)
        else: sc.lamp((x, 20, 40), .22, 34, False, False)
    for x in rep([-97, 97, -147, 147, -47, 47, -196, 196]): column(sc, x, 95, 6, H(40) + 18, "stone", 3)
    for i, x in enumerate(spread(19)): abs(x) > 34 and RD(i * 3.1 + 2) > .52 and vines(sc, x, H(112 - 44 * RD(i * 5.3)), 124 if F.k == 1 else H(124), i, -8)
    def paths(q):
        for ax, w in ((0, 25), (1, 19)):
            u, v = (q.c + .5, q.r - F.mid) if ax == 0 else (q.r - F.mid - 2, q.c); e = np.abs(u) + (n2(q.x / 6, q.y / 6, 3) - .5) * 3; L = 15 if ax == 0 else 24; k = np.floor(v / L); hf = np.mod(k, 2) == 0; j2 = np.where(hf, np.abs(u) < .7, np.abs(np.abs(u) - w * .5) < .7); g = h1(k * 3.7 + np.floor(np.where(hf, u, u + w * .5) / w) * 7.1 + ax); on = (e < w) & (q.r > F.foot - 2); gone = g > .90; over(q, (e < w + 3) & (q.r > F.foot) & ~gone, None, -.14); over(q, on & ~gone, "tileA", (g - .5) * .16 - .02, 0); over(q, on & ~gone & ((np.mod(v, L) < 1) | j2), "mortar", 0, 0)
    def basin(q, d, a):
        over(q, d < 84, None, -.10); over(q, d < 78, "tileA", -.10 + (h1(np.floor(a * 9 / math.pi + 30) * 3.7) - .5) * .12, 0); over(q, (d < 78) & (np.mod(a * 9 / math.pi, 1) * d < 6), "mortar", 0, 0); ringstones(q, d, a, 44, 58, 16, "stone", .16); over(q, d < 44, "tileB", np.where(q.y > Y(334) + 18, -.24, -.12), 0); over(q, (d < 44) & (n2(q.x / 12, q.y / 12, 5) > .55), "leafm", -.08, 0); ringstones(q, d, a, 11, 19, 8, "stone", .12, seed=5); over(q, d < 11, "hole", 0, 0)
    def petals(q): over(q, (h1(np.floor(q.c / 2) * 3.13 + np.floor(q.r / 2) * 7.71 + 4) < .012 + .07 * np.clip(n2(q.x / 30, q.y / 30, 6) - .52, 0, 1) * 4) & (q.m == MI["cloist"]), "crimson", .0, 0)
    Ground(sc, "cloist")(blotch(50, .58, .07, 2), blotch(36, .60, -.09, 6), paths, ell(basin), petals, tufts(.85, 3, hi=.17, where=QM("cloist")), speck(.02, -.13), soft(), shade()).done()
    def rose(c, r, s, i): p = at(c, r); bush(sc, p, 1.5 * s, i, "thorn"); [sc.add(ball(p[0] + (RD(i + j * 3.3) - .5) * 24 * s, p[1] - 7 * s, (5 + 13 * RD(i + j * 5.1)) * s, 2.5, 2, 2.4, U=8, Vn=5), "crimson", f"rs{c}_{float(r):.0f}", f"r{j % 2}", True, ink=True, line=.4, boost=.10) for j in range(6)]
    for i, (c, r, s) in enumerate(((-152, 178, 1.1), (-126, 190, .8), (154, 182, 1.1), (-154, 446, 1.0), (152, 474, 1.1), (128, 462, .8), (-148, 574, 1.1), (156, 594, .9))): rose(c, r, s, i * 7 + 3)
    for x, r in ((-160, 220), (160, 432)): post(sc, x, r, 10, 6, "stone", 40, 3, name=f"pd{x}", cap=False); statue(sc, x, Y(r), 7, 34, "stone", f"mk{x}", "pray", boost=.04)
    for i, x in enumerate(spread(50)): rose(x, 666, 1.7, 40 + i) if i % 3 else column(sc, x, 660, 13, 30, "stone", 9 + i, True)
    for c, r, n in aisle((250, 420, 590, 760, 930), 126): column(sc, c, r, 12, 70, "stone", n, n % 3 == 0)
    for c, r, n in more(74, .6, 5, c0=300, row=.8): rose(c, r, 1.6, n) if n % 3 else gravestone(sc, c, r, 2.3, n, True)


def fallen_cathedral3(sc):
    """the organ loft: every pipe still standing, and nobody has played it in a hundred years"""
    key(sc, .19, .41); stone_room(sc, "stone", hw=27, sp=30 if F.k == 1 else 28, shut="wood", side="wood", seed=21, fl="tileA")
    def bank(x0, x1, sd):
        g = f"org{x0:.0f}"; n = int((x1 - x0) / 8.4); w = (x1 - x0) / n; b = H(26); sc.add(box(x0 - 3, x1 + 3, -13, 0, 0, b), "wood", g, "case", False, lambda R, N, P: (lambda u, z: dict(add=np.where((np.minimum(np.mod(u, 26), 26 - np.mod(u, 26)) < 1.6) | (z > b - 3) | (z < 4), .10, np.where((np.abs(np.mod(u, 26) - 13) < 8) & (z > 6) & (z < b - 6), -.12, -.02))))(P[:, 0] - x0, P[:, 2]), ink=True); sc.add(box(x0 - 5, x1 + 5, -16, 0, b, b + 4), "gold", g, "sill", False, ink=True, line=.6, boost=-.10)
        for i in range(n):
            x = x0 + (i + .5) * w; v = abs((i + .5) / n * 3 % 1 - .5) * 2; h = b + 4 + H(40 + 44 * v); rr = w * .43; sc.add(lathe(x, -8, b + 4, [(rr * .4, 0), (rr, H(9)), (rr, h - b - 4), (rr * .8, h - b - 3.8)], 12), "silver" if int((i + .5) / n * 3) % 2 else "brass", g, f"p{i % 3}", True, lambda R, N, P, x=x: dict(mat=np.where((np.abs(P[:, 0] - x) < rr * .62) & (P[:, 2] > b + 4 + H(9)) & (P[:, 2] < b + 4 + H(14)), MI["hole"], -1) if False else np.where((np.abs(P[:, 0] - x) < rr * .62) & (P[:, 2] > b + 4 + H(9)) & (P[:, 2] < b + 4 + H(14)), MI["hole"], MI["silver"] if int((i + .5) / n * 3) % 2 else MI["brass"]), add=np.where((P[:, 0] - x) < -rr * .35, .10, 0)), ink=True, line=.6, boost=-.06)
        for j in (0, 1, 2, 3): X = x0 + (x1 - x0) * j / 3; sc.add(box(X - 3, X + 3, -15, -4, b, H(112)), "wood", g, f"up{j}", False, ink=True, boost=.04); sc.add(ball(X, -9, H(112) + 3, 4, 4, 4, U=10, Vn=7), "gold", g, f"kn{j}", True, ink=True)
    for i in range(1 if F.half < 230 else 3):
        for q in (-1, 1): a = 47 + i * 172; bank(*sorted((q * a, q * (a + 134 if F.half > 195 or i else a + 134))), q)
    for x in (-40, 40): wtorch(sc, x, 62, .8, 52, 1) if F.k == 1 else None
    def rosette(q, d, a):
        over(q, d < 112, None, -.08); over(q, d < 106, "tileB", -.04, 0); [over(q, (d >= r0) & (d < r1), "gold", v, 0) for r0, r1, v in ((101, 106, -.02), (36, 38.4, -.06))]; k = np.mod(a * 4 / math.pi + .5, 1) - .5; s1 = np.abs(k) * d * math.pi / 4 < (98 - d) * .30; k2 = np.mod(a * 4 / math.pi, 1) - .5; s2 = np.abs(k2) * d * math.pi / 4 < (78 - d) * .30; over(q, s2 & (d > 38) & (d < 78), "crimson", np.where(k2 > 0, -.12, -.02), 0); over(q, s1 & (d > 38) & (d < 98), "tileA", np.where(k > 0, -.10, .10), 0); over(q, s1 & (d > 38) & (np.abs(k) * d < 1.1), "hole", 0, 0); over(q, d < 36, "crimson", -.10, 0)
        dx, dy = q.x, q.y - Y(334); nt = (np.hypot((dx + 9) / 9, (dy + 14) / 6.6) < 1) | (np.hypot((dx - 11) / 9, (dy + 10) / 6.6) < 1) | ((np.abs(dx + 1.6) < 1.8) & (dy > -14) & (dy < 20)) | ((np.abs(dx - 18.4) < 1.8) & (dy > -10) & (dy < 24)) | ((dx > -3) & (dx < 20) & (np.abs(dy - 20 - dx * .2) < 4)); over(q, nt & (d < 33), "gold", .02, 0)
    def pages(q): pass
    Ground(sc, "tileA")(lozenge(52, "tileA", "tileB"), cracks(80, .007, -.20, 4), blotch(44, .64, -.08, 3), ell(rosette), art([["www.", "wmww", ".www"], [".ww", "wmw", "ww."]], 46, 34, .16, 5, {"w": ("linen", .06), "m": ("linen", -.16)}, lambda q: np.abs(q.c) > 52), speck(.012, -.12), shade()).done()
    def stall(sd, r0, r1, i):
        r = (r0 + r1) / 2; L = (Y(M(r0) if False else r0) - Y(r1)) / 2; p = at(sd * 163, r); f = Fig(sc, p, rot("z", 90 * sd), f"stall{sd}{i}"); f.add(box(-L, L, -6, 7, 0, 10), "wood", "seat", False, planks(20, "x", "y", 5, 1, "wood", 14, False), line=.6, boost=-.02); f.add(box(-L, L, -9 if sd > 0 else -9, -6, 0, 4), "wood", "ft", False, line=.6); f.add(box(-L, L, 6, 9, 0, 28), "wood", "back", False, planks(13, "x", "z", 7, 1, "wood", 60, False), line=.6, boost=.04); [f.add(box(x - 1.5, x + 1.5, -7, 8, 0, 18), "wood", f"a{x:.0f}", False, line=.5, boost=.07) for x in np.linspace(-L, L, max(int(L / 13), 2) + 1)]
    for sd in (-1, 1): stall(sd, 138, 238, 0); stall(sd, 432, 520, 1); stall(sd, 540, 622, 2)
    def lectern(c, r, a): f = Fig(sc, at(c, r), rot("z", a), f"lec{c}"); f.add(box(-1.6, 1.6, -1.6, 1.6, 0, 20), "brass", "p", False); f.add(box(-6, 6, -5, 5, 0, 2), "brass", "b", False); f.add(move(box(-9, 9, -1, 1, -6, 6), 0, 0, 23, R=rot("x", -50)), "wood", "t", False, line=.5, boost=.06); f.add(move(box(-7.4, 7.4, -2, -1, -4.6, 4.8), 0, 0, 23, R=rot("x", -50)), "linen", "pg", False, lambda R, N, P: dict(add=np.where((np.mod(R[:, 2], 2.6) < 1) & (np.abs(R[:, 0]) > 1), -.24, 0)), line=.5)
    lectern(-118, 172, 0); lectern(120, 452, 0)
    for c, r, h in ((-44, 104, (13, 9)), (44, 104, (10, 14)), (124, 176, (9, 14, 7)), (-122, 560, (12, 8))): candles(sc, c, r, h, "flame", .30, 34)
    for i, x in enumerate(spread(60)): pew(sc, x, 660, (RD(i) - .5) * 8, 24)
    for c, r, n in aisle((240, 450, 660, 870), 140): column(sc, c, r, 14, 90, seed=n)
    for c, r, n in aisle((315, 375, 525, 585, 735, 795), 47, 140): RD(n * 2.3) > .18 and pew(sc, c, r, (RD(n * 3.1) - .5) * 8, 21, RD(n * 5.3) > .85)


def fallen_cathedral4(sc):
    """where the Seraph came down: the hole is still full of light"""
    key(sc, .17, .39); WX = rep([-150, 150]); stone_room(sc, "stone", hw=27, sp=42, holes=[(x, 20, 18, 62) for x in WX], shut="wood", side="wood", seed=31, fl="tileB", light=1.1); k = 1 if F.k == 1 else .55
    gl = lambda x: (lambda R, N, P: (lambda i, j, ld: dict(mat=np.where(ld, MI["black"], np.array([MI[z] for z in ("glassr", "glassr", "crimson", "gold", "glassr", "hole")])[np.floor(h1(i * 3.7 + j * 9.1 + x) * 6).astype(int)]), add=np.where(ld, -.2, .08)))(np.floor((P[:, 0] - x + 40) / 8), np.floor(P[:, 2] / 11), (np.mod(P[:, 0] - x + 40, 8) < 1.1) | (np.mod(P[:, 2], 11) < 1.3)))
    for x in WX: back(sc, x - 24, x + 24, 10, 96, "glassr", 9, gl(x)); sc.lamp((x, -26, 40), .42, 50, True, False)
    for x in rep([-86, 86]): post(sc, x, 94, 17, H(18), "stone", 9, 4, name=f"pl{x}"); statue(sc, x, -6, H(18) + 4, 66 * k + 4, "tileA", f"ang{x}", "sword" if x < 0 else "pray", boost=.02); pinions(sc, x, -3, H(18) + 4 + 47 * k, .92 * k + .06, "tileA", f"angw{x}", 1.05, -.04)
    for x in rep([-116, 116, -184, 184]): column(sc, x, 95, 8, 150, seed=5 + x)
    def crater(q, d, a):
        e = d + (n2(q.x / 13, q.y / 13, 5) - .5) * 26; over(q, d < 118, None, -.08); over(q, e < 84, "mortar", np.where(n2(q.x / 7, q.y / 7, 3) > .56, .10, -.10), 0); lip = (e >= 58) & (e < 72); over(q, lip, "tileB", np.where(q.y > Y(334), .14, -.02), 0); over(q, (e < 58) & (e >= 50), "hole", 0, 0); b = 5.3 - (e - 4) / 11.5; on = e < 50; q.m = np.where(on, MI["holy"], q.m); q.a = np.where(on, tone(np.clip(np.floor(b + bay(q.c, q.r)), 1, 5)), q.a)
    def cr(q):
        for i in range(9): an = i * math.pi * 2 / 9 + .25 + (RD(i * 3.1) - .5) * .4; ln = 130 + 130 * RD(i * 5.7); u = q.x * math.cos(an) + (q.y - Y(334)) * math.sin(an); v = -q.x * math.sin(an) + (q.y - Y(334)) * math.cos(an) + (n2(u / 22, u * 0 + i, 3) - .5) * 40 * np.clip((u - 50) / 80, 0, 1); w = 5.4 * (1 - u / ln); on = (u > 46) & (u < ln); over(q, on & (np.abs(v) < w + 1.8), "hole", 0, 0); over(q, on & (np.abs(v) < w * .6), "holy", np.where(u < 110, .02, -.14), 0)
    FE = [["..w", ".ww", "wm.", "w.."], ["ww..", ".mww", "...w"], ["w..", "ww.", ".mw"]]
    Ground(sc, "tileB")(slabs(40, 40, seed=9, rough=.08, crack=.4, merge=1, mats_=("tileB", "tileB", "tileB", "tileA")), blotch(44, .62, -.08, 3), aura([(0, 334)], "day", 128, QM("tileB")), cr, ell(crater), art(FE, 34, 26, .30, 5, {"w": ("linen", .10), "m": ("linen", -.10)}, lambda q: q.m != MI["holy"]), speck(.014, -.12), shade()).done(); sc.lamp(at(0, 334, 30), .85, 104, True, False)
    for i in range(9): a = i * .7 + .3; rubble(sc, 76 * math.cos(a), 334 + 50 * math.sin(a) * .98, 2, i + 40, "stone", 4)
    pew(sc, -156, 190, 14, 19, True); pew(sc, 156, 222, -10, 19, True); pew(sc, 156, 470, 8, 19, True); pew(sc, -154, 548, -12, 19, True)
    for c, r, h in ((-44, 106, (12, 8, 16)), (44, 106, (15, 9)), (160, 170, (9, 13, 7)), (-160, 444, (12, 8, 15)), (162, 562, (8, 13)), (-164, 232, (7, 11))): candles(sc, c, r, h, "redfire", .34, 34)
    for i, x in enumerate(rep([-150, -50, 50, 150])): column(sc, Real(x), 656, 14, 26 + 18 * RD(i), seed=9 + i, broken=True)
    rubble(sc, -98, 660, 5, 31, w=7); rubble(sc, 98, 658, 5, 35, w=6); candles(sc, 0, 654, (10, 15, 8), "redfire", .30, 34)
    for c, r, n in aisle((240, 450, 660, 870), 140): column(sc, c, r, 14, 40 + 60 * RD(n * 1.7), seed=n, broken=True)
    for c, r, n in aisle((315, 375, 525, 585, 735, 795), 47, 140): RD(n * 2.3) > .4 and pew(sc, c, r, (RD(n * 3.1) - .5) * 40, 21, RD(n * 5.3) > .5)


# ================================================================== The Rogue's Den
def shadow_pit2(sc):
    """the smugglers' cellar: tuns in the wall, everything else in crates"""
    key(sc, .20, .42); TX = rep([-122, 122]); stone_room(sc, "brickd", hw=27, sp=44, holes=[(x, 36, 0, 32) for x in TX], shut="wood", side="wood", seed=8, ch=10, bw=20, torches=False, fl="boards"); k = 1 if F.k == 1 else .62
    def cask(x, z, r_, y0=-6, g=None):
        g = g or f"tun{x:.0f}_{z:.0f}"; sc.add(tube([(x, y0, z), (x, y0 + 40, z)], r_, 22, bend=False), "wood", g, "b", True, lambda R, N, P: (lambda d, u: dict(mat=np.where((d > r_ * .84) | (np.abs(np.hypot(P[:, 0] - x, P[:, 2] - z) - r_ * .60) < .9), MI["iron"], MI["wood"]), add=np.where(d > r_ * .84, .06, np.where(np.mod(u, 6.4) < 1.1, -.22, (h1(np.floor(u / 6.4) * 3.7) - .5) * .14 + .04))))(np.hypot(P[:, 0] - x, P[:, 2] - z), P[:, 0] + 400), ink=True); sc.add(box(x - 1.6, x + 1.6, y0 - 7, y0, z - r_ * .5 - 1.6, z - r_ * .5 + 1.6), "brass", g, "tap", False, ink=True, line=.5, boost=.1)
    for x in TX: back(sc, x - 42, x + 42, 0, 80, "hole", 40); cask(x, 31 * k + 3, 29 * k); [boulder(sc, Real(x + q * 20 * k), 96, 4, q + 5, "wood", .8) for q in (-1, 1)]; lantern(sc, x, -8, H(92), .8, 62)
    for x in rep([-66, 66]): lantern(sc, x, -8, H(70), .9, 60); sc.add(box(x - 1.4, x + 1.4, -9, 0, H(70) + 4, H(70) + 7), "iron", f"hk{x}", "h", False, ink=True)
    for x in rep([-172, 172]): [cask(x, 11 + j * 20 * k, 10 * k + 1, -14, f"stk{x}{j}") for j in range(2)]
    sc.add(box(-F.half - 30, F.half + 30, -10, 2, H(108), H(108) + 8), "wood", "beam", "b", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.06)
    for sd, d in SIDES: lantern(sc, sd * (CW() + 2), Y(G0) - 9, 38, .45, 46)
    def planking(q):
        w = 19; i = np.floor((q.c + .5) / w + .5); o = h1(i * 3.7) * 90; j = np.floor((q.r + o) / 92); lx, lr = (q.c + .5) + w / 2 - i * w, np.mod(q.r + o, 92); g = h1(i * 5.1 + j * 9.7); q.a = q.a + (g - .5) * .16 + np.where(lx < 2, .07, 0) + np.where(h1(np.floor(lx / 3) * 3.1 + i * 7 + np.floor(q.r / 11) * 1.7) > .84, -.09, 0); jt = (lx >= w - 1) | (lr < 1); nl = ((np.abs(lr - 4) < 1) | (np.abs(lr - 88) < 1)) & ((np.abs(lx - 4) < 1) | (np.abs(lx - w + 5) < 1)); q.m = np.where(jt, MI["hole"], np.where(nl, MI["black"], q.m)); q.a = np.where(jt, 0, q.a)
    def hatch(q):
        u, v = q.c + .5, q.r - F.mid; on = (np.abs(u) < 43) & (np.abs(v) < 33); over(q, (np.abs(u) < 47) & (np.abs(v) < 37), None, -.16); over(q, on, "wood", -.06 + (h1(np.floor((v + 40) / 11) * 3.7) - .5) * .16, 0); over(q, on & (np.mod(v + 40, 11) < 1), "hole", 0, 0); over(q, on & ((np.abs(u) > 41) | (np.abs(v) > 31)), "iron", .0, 0); st = on & (np.abs(np.abs(u) - 24) < 4); over(q, st, "iron", .04, 0); over(q, st & (np.mod(v + 40, 11) > 4) & (np.mod(v + 40, 11) < 7) & (np.abs(np.abs(u) - 24) < 1.4), "steel", .2, 0); rr = np.hypot(u, v * 1.4); over(q, (rr < 9.5) & (rr > 6) & on, "steel", np.where(v < 0, .10, -.14), 0)
    Ground(sc, "boards")(planking, blotch(44, .62, -.09, 3), blotch(24, .70, -.12, 9), hatch, pool(-96, 122, 26, 7, "blood", 3), speck(.014, -.12), shade()).done()
    def table(c, r):
        p = at(c, r); g = f"tab{c}"; sc.add(lathe(p[0], p[1], 0, [(8, 0), (3, 3), (3, 13)], 12), "wood", g, "l", True, ink=True); sc.add(lathe(p[0], p[1], 13, [(18, 0), (18, 2.6), (.2, 2.7)], 26), "wood2", g, "t", False, lambda R, N, P: dict(add=np.where(np.mod(P[:, 0] + 90, 6) < 1, -.14, .02)), ink=True); [sc.add(move(box(-2.4, 2.4, -3.4, 3.4, 0, .5), p[0] + x, p[1] + y, 15.8, R=rot("z", a)), "linen", g, f"c{i}", False, lambda R, N, P, i=i: dict(mat=np.where((np.abs(R[:, 0]) + np.abs(R[:, 1]) < 1.6), MI["crimson" if i % 2 else "black"], MI["linen"])), ink=True, line=.4, cast=False) for i, (x, y, a) in enumerate(((-9, -4, 20), (-4, 5, -30), (8, 4, 50), (7, -6, -10), (0, -1, 80)))]; sc.add(ball(p[0] + 1, p[1] + 9, 16.4, 4, 3, 2, U=10, Vn=6), "coin", g, "gold", True, coins(2, 3), ink=True); [sc.add(lathe(*at(c + x, r + y)[:2], 0, [(5, 0), (4, 2), (4, 9), (6, 10), (.2, 11)], 12), "wood", f"stool{c}{x}", "s", True, ink=True) for x, y in ((-25, 4), (24, -6), (8, 20))]
    table(-136, 196); lantern(sc, *at(-124, 189, 21)[:2], 22, .5, 48)
    for i, (c, r, w, h, a, z) in enumerate(((156, 150, 12, 17, 8, 0), (137, 138, 10, 15, -12, 0), (155, 150, 10, 13, 20, 17), (160, 452, 12, 17, -10, 0), (142, 470, 10, 14, 16, 0), (-160, 566, 12, 17, 12, 0), (-140, 582, 9, 13, -20, 0))): crate(sc, c, r, w, h, a, z, i + 3)
    for i, (c, r) in enumerate(((-166, 440), (-148, 452), (-164, 460), (164, 226))): barrel_(sc, C(c, r), r, f"q{i}")
    sack(sc, 156, 560, 1.1, 3); sack(sc, 170, 572, .9, 5); sack(sc, 138, 574, .8, 7); sack(sc, -128, 448, .9, 9)
    for i, x in enumerate(spread(33)): (barrel_(sc, x, 660 + i % 2 * 5, f"fb{i}") if i % 3 else crate(sc, x, 660, 13, 18, i * 17 % 30 - 15, sd=i))
    for c, r, n in aisle((250, 440, 630, 820), 132): post(sc, c, r, 9, 76, "wood", 80, n)
    for c, r, n in more(58, .75, 6, row=.8): (crate(sc, c, r, 13, 18, n * 37 % 50 - 25, sd=n) if n % 3 == 0 else barrel_(sc, c, r, f"m{n}") if n % 3 == 1 else sack(sc, c, r, 1.3, n))


def shadow_pit3(sc):
    """the black market: a crooked lane, lamps in the windows, no names given"""
    key(sc, .19, .42); sky(sc, moon=(52, 16, 9), hill=(30, 40)); t = ease(way("n")); begin(sc, 0, 27); passage(sc, 0, 27, "cobbles", drop=0, step=12, dark=.95, top=90); [sc.lamp((0, y, 34), .14 + .5 * t, 46, True, False) for y in (24, 64)]; kk = 1 if F.k == 1 else .56
    def house(x0, x1, eave, sd, stone):
        g = f"house{x0:.0f}"; w = x1 - x0; m = ("plaster", "brickd")[stone]; ez = eave * kk
        def face(R, N, P):
            x, z = P[:, 0] - x0, P[:, 2] / kk; b = bricks(8, 16, seed=sd, mat=m)(R, N, P) if stone else None; base = np.where(n2(x / 9, z / 9, sd) > .62, -.10, 0) + (h1(np.floor(x / 2) * 3.1 + np.floor(z / 2) * 7.7) > .93) * -.08; tm = (np.minimum(np.mod(x, w / 3), w / 3 - np.mod(x, w / 3)) < 2.4) | (np.abs(z - 44) < 2.4) | (z > eave - 5) | (np.abs(np.mod(x, w / 3) - (z - 44) * .62) < 1.8) & (z > 44) & (np.floor(x / (w / 3)) != 1)
            wx = np.abs(x - w * .5); win = (wx < 8.5) & (z > 53) & (z < 73); fr = (wx < 10.5) & (z > 51) & (z < 75) & ~win; mu = win & ((wx < .8) | (np.abs(z - 63) < .8)); mt = np.where(win & ~mu, MI["flame"], np.where(fr | mu, MI["wood"], np.where(tm & (not stone), MI["wood"], MI[m]))); ad = np.where(win & ~mu, -.06 + (h1(np.floor(x / 8) + np.floor(z / 10) * 3.3 + sd) - .5) * .16, np.where(fr | mu, .04, np.where(tm & (not stone), .02, base)))
            if stone: bm = b.get("mat"); keep = ~(win | fr); ad = np.where(keep, np.asarray(b.get("add", 0)), ad); mt = np.where(keep & (bm is not None), bm if bm is not None else mt, mt)
            return dict(mat=mt, add=ad)
        sc.add(box(x0, x1, -1, 60, 0, ez), m, g, "wall", False, face, ink=True); sc.add(([(x0 - 6, -16, ez - 7 * kk), (x1 + 6, -16, ez - 7 * kk), (x1 + 1, 34, ez + 44 * kk), (x0 - 1, 34, ez + 44 * kk)], QUAD), "shingle", g, "roof", False, lambda R, N, P: (lambda j, u: dict(add=np.where(np.mod(P[:, 2], 7 * kk) < 1.3, -.2, (h1(j * 3.3 + np.floor((u + np.mod(j, 2) * 5) / 10) * 7.1 + sd) - .5) * .20)))(np.floor(P[:, 2] / 7 / kk), P[:, 0]), ink=True, boost=.10); sc.lamp((x0 + w / 2, -34, 58 * kk), .75, 58, True, False)
    H_ = [(31, 112, 84, 1, 0), (112, 200, 78, 2, 1), (200, 290, 88, 3, 0), (290, 372, 80, 4, 1), (372, 470, 90, 5, 0), (470, 560, 80, 6, 1), (560, 660, 86, 7, 0), (660, 760, 80, 8, 1)]
    for q in (-1, 1): [house(*(sorted((q * a, q * b))), e + (4 if q < 0 else 0), sd + (q > 0) * 10, (s + (q < 0)) % 2) for a, b, e, sd, s in H_ if a < F.half + 30]
    top = 66 if F.k == 1 else 44
    for q in (-1, 1): post(sc, q * 32, 92, 6, top, "stone", 11, 4, name=f"gp{q}"); lantern(sc, q * 32, -12, top * .74, .5, 44)
    sc.add(tube([(-32, -2, top + 4), (0, -2, top + 13), (32, -2, top + 4)], 1.8, 8), "iron", "garch", "a", False, ink=True, boost=.05); links(sc, (0, -3, top + 11), (0, -3, top + 4), 2.4, .8, "iron", "garch"); sc.add(slab([(-9, top - 9), (9, top - 9), (9, top + 4), (-9, top + 4)], 2) if False else box(-10, 10, -5, -3, top - 8, top + 4), "wood", "garch", "sg", False, lambda R, N, P: (lambda x, z: dict(mat=np.where((np.hypot(np.abs(x) - 3.4, z - 1) < 2.2), MI["hole"], np.where((np.hypot(x / 8, z / 4.6) < 1), MI["crimson"], MI["wood"]))))(P[:, 0], P[:, 2] - top + 2), ink=True, line=.5); north_leaves(sc, 0, 27, top - 12, t, "bars", y=0)
    sidewalls(sc, "brickd", 30); side_leaves(sc, "bars"); [lantern(sc, sd * (CW() + 2), Y(G0) - 9, 38, .45, 46) for sd, d in SIDES]
    def gutter(q): u = np.abs(q.c + .5 + np.sin(q.r / 40) * 3); d0 = np.hypot(q.c, (q.r - F.mid) * 1.55); on = (u < 7) & (d0 > 40); over(q, (u < 11) & (d0 > 40), "stone", -.12 + (np.mod(q.r, 13) < 1) * -.14, 0); over(q, on, "hole", 0, 0); over(q, on & (n2(q.c / 4, q.r / 12, 4) > .48), "tarn", tone(np.where(n2(q.c / 3, q.r / 9, 6) > .62, 2.4, 1.2)), 0)
    def drain(q, d, a): ringstones(q, d, a, 32, 50, 14, "stone", .04); over(q, d < 32, "hole", 0, 0); over(q, (d < 32) & ((np.mod(q.x + 4, 9) < 3) | (np.abs(q.y - Y(334)) < 2.4) | (d > 29)), "lead", .04, 0)
    def glow_(q):
        for c, r in ((-72, 124), (74, 128), (-150, 120), (156, 124)): u, v = q.c - C(c, r), q.r - M(r); on = (np.abs(u - v * .15) < 10) & (np.abs(v) < 13) & (bay(q.c, q.r) > .4) & (np.abs(u - v * .15) > 1) & (np.abs(v) > 1); q.a = np.where(on, q.a + .14, q.a)
    Ground(sc, "cobbles")(crazy(15, 14, 9, .11, w=.9, bevel=.08), blotch(44, .60, -.09, 3), blotch(30, .66, .06, 8), gutter, ell(drain), pool(-96, 246, 34, 10, "tarn", 3), pool(102, 540, 30, 9, "tarn", 6), glow_, speck(.012, -.14), shade()).done()
    def stall(c, r, a, b, goods, sd, lit=True):
        p = at(c, r); x, y = p[0], p[1]; g = f"st{c}_{float(r):.0f}"; sc.add(box(x - 21, x + 21, y - 8, y + 4, 0, 13), "wood", g, "ct", False, planks(7, "x", "z", sd, 1, "wood", 60, False), ink=True); sc.add(box(x - 23, x + 23, y - 10, y + 6, 13, 15), "wood2", g, "tp", False, ink=True, line=.5)
        for i in range(6):
            gx, gy = x - 17 + i * 6.8, y - 3 + (i % 2) * 4 - 2
            if goods == "vials": sc.add(lathe(gx, gy, 15, [(2.4, 0), (2.8, 3), (1, 5), (1, 7)], 8), ("toxic", "arcane", "crimson", "blue")[i % 4], g, f"g{i}", True, ink=True, line=.4)
            elif goods == "blades": sc.add(move(slab([(-1, 0), (1, 0), (1, 9), (0, 12), (-1, 9)], .8), gx, gy - 5, 15.6, R=rot("z", 14 * (i % 3 - 1)) @ rot("x", -88)), "steel", g, f"g{i}", False, ink=True, line=.4)
            else: sc.add(ball(gx, gy, 16.4, 2.8, 2.4, 2.4, U=8, Vn=5), ("coin", "gemr", "silver", "rune")[i % 4], g, f"g{i}", True, ink=True, line=.4)
        awning(sc, x - 25, x + 25, y + 9, 41, a, b, g + "a", 6, 18, 9); lit and lantern(sc, x + 17, y - 8, 26, .42, 42)
    stall(-146, 196, "crimson", "canvas", "vials", 1); stall(148, 470, "blue", "canvas", "blades", 2); stall(-146, 572, "ochre", "shingle", "gems", 3)
    crate(sc, 160, 158, 11, 16, 10, sd=3); crate(sc, 142, 146, 9, 13, -14, sd=5); barrel_(sc, C(164, 184), 184, "a1"); sack(sc, 140, 178, .9, 3); barrel_(sc, C(-166, 438), 438, "a2"); crate(sc, -150, 450, 9, 13, 20, sd=8); sack(sc, 164, 574, 1.0, 4); crate(sc, 146, 588, 10, 14, -8, sd=9)
    for i, x in enumerate(spread(40)): (crate(sc, x, 660, 13, 18, i * 17 % 30 - 15, sd=i) if i % 3 == 0 else barrel_(sc, x, 662, f"fb{i}") if i % 3 == 1 else sack(sc, x, 664, 1.4, i))
    AC = [("crimson", "canvas"), ("blue", "canvas"), ("ochre", "shingle"), ("velvet", "canvas")]
    for c, r, n in more(92, .7, 6, row=.8): stall(c, r, *AC[n % 4], ("vials", "blades", "gems")[n % 3], n, n % 5 == 0) if n % 2 else (crate(sc, c, r, 13, 18, n * 37 % 50 - 25, sd=n), barrel_(sc, float(c) + 22, r, f"m{n}"))


def shadow_pit4(sc):
    """the Bandit King's own hall: everything in it was somebody else's"""
    key(sc, .18, .40); PN = lambda R, N, P: (lambda u, z: (lambda e: dict(mat=np.where(z > H(100), MI["gold"], MI["wood"]) if False else np.full(len(R), MI["wood"]), add=np.where((z > H(98)) & (z < H(102)), .16, np.where((e < 2.2) | (np.abs(z - H(34)) < 2), .10, np.where((e > 6) & (e < 7.2), -.20, np.where(h1(np.floor(u / 3) * 3.1 + np.floor(z / 11) * 5.5) > .84, -.08, 0))))))(np.minimum(np.mod(u, 34), 34 - np.mod(u, 34))))(P[:, 0] + 17 * 41, P[:, 2])
    stone_room(sc, "basalt", hw=29, sp=46, shut="curtain", lm="velvet", side="wood", seed=8, paint=PN, tmat="stonegold", fl="voidfl", torches=False, wm="basalt")
    for x in rep([-100, 100]): hang(sc, x - 19, x + 19, -4, H(34), H(104), "crimson", f"ban{x}", tail=9, seed=int(x)); f = Fig(sc, (x, -7, H(74)), None, f"msk{x}"); s = 1 if F.k == 1 else .6; f.add(ball(0, 0, 0, 12 * s, 2.4, 8 * s, 1.1, 18, 10), "gold", "m", True, lambda R, N, P: dict(mat=np.where(np.hypot((np.abs(R[:, 0]) - 5 * s) / 3.6, (R[:, 2] - .8 * s - (np.abs(R[:, 0]) - 5 * s) * .3) / 1.9) < s, MI["hole"], MI["gold"])), line=.6)
    for x in rep([-58, 58]): bowl(sc, at(x, 100), 1.25 if F.k == 1 else .95, "redfire", .85, 74, True, ph=x)
    for i, x in enumerate(rep([-154, 154])): shield(sc, x, H(84), "blue" if i % 2 else "scarlet", "linen", f"shd{x}", .9 if F.k == 1 else .6); crossed(sc, x, H(54), f"arms{x}", .9 if F.k == 1 else .5)
    for x in rep([-134, 134]): heap(sc, x, 104, 38, 22 if F.k == 1 else 15, int(abs(x)) + (x > 0), 6); sc.lamp((x, -40, 26), .24, 46, True, False)
    coffer(sc, -98, 112, 1.25, 10); coffer(sc, 96, 112, 1.25, -12, "wood2")
    [bowl(sc, (sd * (CW() + 8), Y(G0), 31), .6, "redfire", .34, 44, True, ph=sd) for sd, d in SIDES]
    def carpet(q):
        u = np.abs(q.c + .5); e = 36 + (n2(q.y / 8, q.y * 0, 6) - .5) * 2; on = (u < e) & (q.r > F.foot - 1); over(q, (u < e + 3) & (q.r > F.foot), None, -.14); over(q, on, "crimson", np.where(np.mod(q.r, 4) == 0, -.20, -.13), 0); over(q, on & (np.abs(u - 30) < 1.2), "gold", -.08, 0); over(q, on & (np.abs(u - 26) < .8), "gold", -.18, 0); dm = np.abs(np.mod(q.r - F.mid + 26, 52) - 26) + u * .9; over(q, on & (dm < 15) & (dm > 12.4), "gold", -.14, 0); over(q, on & (dm < 5), "gold", -.10, 0)
    def crest(q, d, a):
        over(q, d < 104, None, -.10); over(q, d < 98, "basalt", -.04, 0); [over(q, (d >= r0) & (d < r1), "gold", v, 0) for r0, r1, v in ((92, 98, .0), (84, 86, -.12))]; dx, dy = q.x, q.y - Y(334)
        for s in (-1, 1):
            c_, s_ = math.cos(.82), math.sin(.82); u, v = dx * c_ * s + dy * s_, -dx * s_ * s + dy * c_; bl = (np.abs(v) < 5.4 * np.clip((80 - u) / 26, 0, 1)) & (u > -22) & (u < 80); gd = (np.abs(u + 26) < 4) & (np.abs(v) < 17); gp = (np.abs(v) < 3.6) & (u < -26) & (u > -58); pm = np.hypot(u + 62, v) < 6.4; over(q, (bl | gd | gp | pm) & (d < 84), "silver", np.where(gd | pm, -.04, np.where(v > 0, -.24, -.08)), 0); over(q, gp & (d < 84), "leather", .0, 0)
        mk = (np.hypot(dx / 47, (dy - 4) / (27 - 7 * (np.abs(dx) < 9))) < 1) & ~((dy < -8) & (np.abs(dx) < 11 + (dy + 8) * .5)); ey = np.hypot((np.abs(dx) - 20) / 13, (dy - 6 - (np.abs(dx) - 20) * .34) / 7) < 1; over(q, np.hypot(dx / 51, (dy - 4) / 31) < 1, "basalt", -.14, 0); over(q, mk, "gold", np.where(dy > 16, .10, np.where(dy < -8, -.14, -.02)), 0); over(q, mk & ey, "hole", 0, 0)
    Ground(sc, "voidfl")(slabs(38, 40, seed=15, rough=.08, crack=.16, merge=1.4), blotch(44, .62, -.08, 3), carpet, ell(crest), art([[".g", "gg"], ["g"], ["g.", ".g"]], 26, 18, .30, 7, {"g": ("coin", .04)}, lambda q: (np.abs(q.c) > 78) & (q.r < 260)), speck(.008, .10), speck(.012, -.12), shade()).done()
    for i, (c, r, w, h) in enumerate(((-160, 196, 18, 10), (162, 206, 15, 9), (160, 456, 20, 11), (-158, 566, 17, 10))): heap(sc, c, r, w, h, i + 3, 4)
    coffer(sc, 146, 176, 1.15, -18); coffer(sc, -152, 450, 1.2, 14, "wood", "iron"); coffer(sc, 154, 574, 1.15, -8, "wood2", "gold", False)
    def goblet(c, r, i): p = at(c, r); sc.add(lathe(p[0], p[1], 0, [(3.4, 0), (1, 2), (1, 5), (3.8, 8), (3.6, 12)], 12), "gold", f"gob{c}", "g", True, ink=True, line=.5)
    goblet(-138, 212, 1); goblet(138, 470, 2); goblet(-134, 578, 3); skull1(sc, -168, 230, 1.1, 20); skull1(sc, 172, 484, 1.1, -30)
    for x in rep([-60, 60]): bowl(sc, at(x, 658), 1.3, "redfire", .5, 62, True, ph=x)
    for i, x in enumerate(rep([-150, 0, 150])): heap(sc, Real(x), 666, 38, 20, i + 11, 6)
    for c, r, n in aisle((250, 430, 610, 790), 150): post(sc, c, r, 12, 76, "wood", 80, n)
    for c, r, n in aisle((340, 700), 150, 225): bowl(sc, at(c, r), 1.3, "redfire", .6, 66, True, ph=n)
    for c, r, n in more(74, .7, 6, row=.8, c0=300): heap(sc, c, r, 20 + 8 * RD(n), 12, n, 4) if n % 3 else coffer(sc, c, r, 1.3, n * 37 % 40 - 20)


ALL3 = {k: v for k, v in list(globals().items()) if callable(v) and getattr(v, "__module__", "") == __name__ and k[-1] in "234"}
