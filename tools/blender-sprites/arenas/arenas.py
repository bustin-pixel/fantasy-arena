"""The eighteen battlefields in the Black Keep's look. PICTURES FOR THE USER TO JUDGE, nothing in the game yet.
RUN  bash arena.sh <name>... [@1280x544]   then node mock.cjs
Rules: the middle stays calm and mid-dark so units stand out; nothing taller than about 30 rows stands where units walk, and only near the sides;
tall things go on the far wall (rows 0..95), below the last feet (rows 620 on) or beyond the phone's columns."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *
from exits import *
mats({"heath": under("5f5838", c=(.93, .95, .92), s=.92), "trod": under("6b5040", c=(1.0, .92, .86), s=.95), "ringgrass": under("4a7048", c=(.88, 1.0, .92)), "g_green": under("3d5a4c", c=(.80, 1.02, .92)), "g_blue": under("40587a"), "g_teal": under("2f6460", c=(.84, 1, 1)), "g_red": under("7a4a34", c=(1.05, .86, .80)), "g_violet": under("50427e"), "g_gild": under("4a7030", c=(.9, 1.05, .8))})
LEAFY = lambda sc, mat, y=70, dark=.0: sc.add(([(-F.half - 60, y, -60), (F.half + 60, y, -60), (F.half + 60, y, 400), (-F.half - 60, y, 400)], [(0, 1, 2), (0, 2, 3)]), mat, "deep", "leaves", False, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 9, P[:, 2] / 8, 3) > .60, -.16, np.where(n2(P[:, 0] / 9, P[:, 2] / 8, 3) > .47, -.30, -.44)) - dark), cast=False)
def oak(sc, c, r, n, mat, w=11):
    """a whole tree for the sides of a wide window: trunk, roots and a crown"""
    trunk(sc, c, r, w, 62, n, "bark", 5, 2.2); p = at(c, r); g = f"oak{c}{float(r):.0f}"; leaf = lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 5 + P[:, 1] / 7, P[:, 2] / 5, 3) > .60, .10, np.where(n2(P[:, 0] / 5 + P[:, 1] / 7, P[:, 2] / 5, 3) < .40, -.14, 0)))
    for i, (x, y, z, q) in enumerate(((0, 0, 82, 27), (-20, -6, 68, 19), (21, -5, 70, 20), (-9, -14, 62, 16), (11, -14, 60, 15), (3, 8, 100, 17))): k = .9 + .25 * float(h1(n * 3.1 + i)); sc.add(ball(p[0] + x, p[1] + y, z, q * k, q * k * .9, q * k * .8, 1, 16, 10), mat, g, f"c{i}", True, leaf, ink=True, line=.35)
def lighter(q, on, a, mat=None): over(q, on, mat, a, 0)
def mossy(sides=158, mat="moss", seed=9): return blotch(15, .58, .02, seed, mat, where=lambda q: (np.abs(q.c) > F.half - 195 + sides + 26 * h1(np.floor(q.r / 40))) | (q.r < F.foot + 17))


def depths(sc):
    """under the keep: barred cells, wet flags, an iron drain"""
    key(sc); HX = rep([-128, 0, 128]); hw = lambda x: 27 if x % 390 == 0 else 21; wall(sc, [(x, hw(x), 0, 52 if hw(x) == 27 else 48) for x in HX], seed=5)
    if F.ways: begin(sc); passage(sc, 0, 27, "slab"); t = way("n"); portcullis(sc, 0, 27, arch_(27, 52) + 27, ease(t)); sc.lamp((0, 34, 46), .18 + .5 * t, 52, True, False); sidewalls(sc, "stone"); side_leaves(sc, "bars"); jamb_torches(sc)
    for x in [x for x in HX if x or not F.ways]: back(sc, x - 40, x + 40, 0, 95, y=16); bars(sc, x, hw(x), 79 if hw(x) == 27 else 69, 6 if hw(x) == 27 else 5)
    sc.stamps += [(["ok...ok", "yk...yk"], 125, F.foot - 42, dict(y="ffd84a", o="c8501c", k="120c0d"))]
    for i, x in enumerate(rep([-64, 64])): wtorch(sc, x, 64, 1.15, 70, i * 2)
    for x in rep([-92, 92]) if F.k > .8 else []: l = 40 if x < 0 else 56; links(sc, (x, -3, 150), (x, -3, 150 - l), 2.6, .9, grp=f"hang{x}"); sc.add(tube([(x, -3, 150 - l), (x, -3, 143 - l), (x + 5, -3, 139 - l), (x + 7, -3, 145 - l)], 1.2, 7), "iron", f"hang{x}", "hook", ink=True)
    def drain(q, d, a):
        over(q, d < 47, None, -.10); over(q, (d >= 40) & (d < 46), "lead", .10); over(q, (d >= 38) & (d < 40), "hole", 0); g = d < 38; dy = q.y - Y(334); over(q, g, "hole", 0); over(q, g & ((np.mod(q.x + 3, 12) < 5) | (np.abs(dy) < 3.5)), "lead", .06); over(q, g & (np.mod(q.x + 3, 12) < 1.1), "lead", .20)
        over(q, (d >= 41) & (d < 45) & (np.abs(np.mod(a * 5 / math.pi, 1) - .5) < .07), "lead", .34)
    Ground(sc, "slab")(slabs(46, 62, seed=3), blotch(46, .66, -.09, 4), speck(.02, -.12), ell(drain), pool(-118, 424, 30, 9, "tarn", 3), pool(122, 236, 22, 7, "tarn", 5), pool(74, 560, 26, 8, "tarn", 8), mossy(), shade()).done()
    rubble(sc, -172, 122, 6, 4); rubble(sc, 172, 264 if F.ways else 330, 5, 9); rubble(sc, -178, 636, 6, 14, w=6); rubble(sc, 168, 650, 6, 19, w=6)
    for c, r, a in ((-150, 300, 30), (98, 452, -40), (-52, 520, 15), (150, 140, 70), (-96, 170, -20)): bone1(sc, c, r, a)
    skull1(sc, 61, 356, 1.1, 25); skull1(sc, -168, 540, 1.0, -30)
    for c, r, n in aisle((250, 440, 630, 820), 132): post(sc, c, r, 14, 70, seed=n)
    for c, r, n in aisle((345, 725), 264, 216): bowl(sc, at(c, r), 1.15, "flame", .8, 62, True, ph=n)
    for c, r, n in more(130, .5, 3): rubble(sc, c, r, 5, n, w=5)


def bonefields(sc):
    """a barrow among sunken graves, corpse-candles burning green"""
    key(sc, .19, .42); g = "crypt"; sky(sc, moon=(-150, 22, 13), hill=(66, 78))
    if F.ways:
        begin(sc, 0, 26, True); t = way("n"); top = 20; zz = -110 * SE / CE; dome = [(124 * math.cos(math.pi * a / 24), 74 * math.sin(math.pi * a / 24)) for a in range(25)]
        sc.add(move(slab(dome, 2), 0, 110, zz), "graveyard", "mound", "mound", False, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 14, P[:, 2] / 9, 3) > .60, .08, np.where(n2(P[:, 0] / 14, P[:, 2] / 9, 3) < .38, -.12, 0)) - .10 + np.clip((P[:, 2] - zz - 40) / 200, -.12, .12) - P[:, 0] / 900), ink=True)
        passage(sc, 0, 26, "granite", glow="g_green", top=-12); [sc.lamp((0, y, 14), (.10 + .5 * t), 44, False, False) for y in (22, 60)]; north_leaves(sc, 0, 26, 46, ease(t), "slab", mat="granite", top=arch_top(26, top), paint=lambda q: (lambda R, N, P: dict(mat=np.where((np.abs(np.abs(R[:, 0] - 13) - 0) < 1.6) & (R[:, 2] > 10) & (R[:, 2] < 34) | (np.abs(R[:, 2] - 25) < 1.6) & (np.abs(R[:, 0] - 13) < 6), MI["hole"], MI["granite"]), add=(h1(np.floor(R[:, 0] / 3) * 3.3 + np.floor(R[:, 2] / 3) * 7.1) > .86) * -.12 + np.where((R[:, 0] < 2) | (R[:, 2] < 3), .10, -.05))))
        for sd, d in SIDES:
            for y0, y1 in ((Y(G0) - 4, -8), (Y(705), Y(G1) + 4)): n = int((y1 - y0) / 60) + 1; [leaf(sc, sd * (CW() + 5), y0 + (y1 - y0) * i / n, 90, (y1 - y0) / n, 32, "fence", f"rail{d}{i}{y0:.0f}") for i in range(n)]
            for r in (G0, G1): post(sc, Real(sd * (CW() + 6)), r, 8, 42, "granite", 12, 6, name=f"jamb{d}{r}"); skull1(sc, Real(sd * (CW() + 6)), r, 1.2, 0, 47, f"jamb{d}{r}")
        side_leaves(sc, "fence", 32)
    else: sc.add(ball(0, 46, -10, 124, 60, 84, 1, 30, 12), "graveyard", "mound", "mound", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 14, P[:, 2] / 9, 3) > .60, .08, np.where(n2(P[:, 0] / 14, P[:, 2] / 9, 3) < .38, -.12, 0)) - .08), ink=True)
    wall_with(sc, 0, -46, 46, 0, 62, [(0, 26, 0, 20) if F.ways else (0, 17, 0, 32)], bricks(12, 22, seed=7, mat="granite", ce=CE), trim=6, step=2.0, mat="granite", grp=g); sc.add(box(-52, 52, -6, 14, 60, 70), "granite", g, "lintel", False, worn(4), ink=True, boost=.10)
    for q in (-1, 1): post(sc, q * 46, 93, 8, 74, "granite", 13, 4, name=g + str(q))
    if not F.ways: back(sc, -20, 20, 0, 50, "teal", 6, lambda R, N, P: dict(add=np.clip(.10 - np.hypot(P[:, 0] * .9, P[:, 2] - 8) * .014, -.5, .2))); sc.lamp((0, -24, 16), .6, 40, False, False)
    skull1(sc, 0, 90, 2.1, 0, 72, "bigskull")
    for a, b in ((-F.half - 8, -60), (60, F.half + 8)): fence(sc, a, b, 92, 36, 9.2, f"fence{a}")
    for i, x in enumerate(rep([-150, 142, -200])): dead(sc, at(x, 74 + i % 3 * 3), 2.3 + .3 * (i % 3), 5 + i * 3)
    graves = [(-120, 214, 0), (112, 180, 1), (-104, 402, 1), (126, 456, 0), (-138, 560, 0), (52, 588, 1), (30, 236, 0)]
    def dug(q):
        for c, r, open_ in graves:
            u, v = np.abs(q.c - C(c, r)), q.r - M(r); w = n2(q.x / 5, q.y / 5, 2) * 7; v = v + (u * u) * .012; on = (np.hypot(u / 15, v / 15) + w * .05 - .12 < 1) & (u < 13 + w * .4); over(q, on, "earth", .02 if not open_ else -.16, .2); over(q, on & (v < -9), None, -.12, 1); over(q, on & (v > 11), None, .10, 1); over(q, on & (h1(q.c * 3.3 + q.r * 7.1) > .93), None, .12, 1)
    Ground(sc, "graveyard")(blotch(60, .60, .07, 2), blotch(30, .66, -.08, 5), dug, speck(.03, -.12), speck(.02, .13, 2, 5), pebbles(.35), tufts(.5, 3, hi=.15), aura([(-86, 196), (150, 446), (-164, 480), (72, 104), (-72, 104), (0, 100)], "g_green", 40, lambda q: q.m == MI["graveyard"]), soft(), shade()).done()
    for i, (c, r, _) in enumerate(graves): gravestone(sc, c, r - 17, 2.1, 40 + i)
    for i, (c, r, s) in enumerate(((-176, 150, 2.2), (166 if F.ways else 178, 256 if F.ways else 262, 2.3), (-172 if F.ways else -182, 412 if F.ways else 330, 2.0), (170 if F.ways else 180, 424 if F.ways else 372, 2.1), (-176, 470, 2.2), (182, 566, 2.2), (-60, 650, 2.4), (92, 654, 2.3), (-170, 648, 2.4), (166, 660, 2.4), (18, 662, 2.1))): gravestone(sc, c, r, s, 60 + i)
    for c, r, h in ((-86, 196, (8, 13, 6)), (150, 446, (11, 7)), (-164, 480, (7, 12)), (72, 100, (12, 8, 14)), (-72, 100, (9, 14))): candles(sc, c, r, h, "ghostfire", .30, 26, False)
    for c, r, a in ((66, 300, 20), (-40, 500, -35), (120, 312, 60)): bone1(sc, c, r, a)
    skull1(sc, -30, 448, 1.0, 20)
    for c, r, n in more(46, .62, 2): gravestone(sc, c, r, 2.0 + n % 4 * .15, 100 + n) if h1(n * 5.7) > .10 else dead(sc, at(c, r), 2.4, n)


def wilds(sc):
    """the pack's ground: pines, painted stones, a trampled trail"""
    key(sc, .19, .46); sky(sc, moon=(96, 20, 11), hill=(48, 62), crag="needle")
    if F.ways:
        begin(sc, 0, 24, True); passage(sc, 0, 24, "trod", drop=0, step=96, fn=lambda P, d, r: dict(mat=np.where(np.abs(P[:, 0] + (n2(P[:, 1] / 9, P[:, 1] * 0, 4) - .5) * 14) < 22 - d * 9, MI["trod"], MI["heath"]), add=-.02 - d * .55 + (bay(np.floor(P[:, 0]), np.floor(P[:, 1] * SE)) - .5) * .08), end=False, top=40, deep=95)                  # every way here is trees: they never move, whoever comes through shakes them (bake.py, RUSTLE)
        for c, r, s in ((-13, 34, 3.4), (12, 37, 3.3), (0, 26, 3.6)): pine(sc, at(c, r), s, 300 + c)
        for c, r, s in ((-15, 85, 3.0), (17, 86, 3.1), (1, 80, 3.3), (-8, 66, 3.4), (22, 64, 3.3)): pine(sc, at(c, r), s, 320 + c)
        for sd, d in SIDES:
            for i, r in enumerate(range(112, 650, 27)): pine(sc, at(Real(sd * (CW() + 9 + (i % 2) * 5)), stay(r)), 2.5 + float(h1(i * 3.1 + sd)) * .7, 400 + i * 2 + sd)
    grove(sc, [x for x in spread(33) if x or not F.ways], 62, lambda c, r, i: pine(sc, at(c, r), 3.5 + i % 3 * .4, 10 + i)); grove(sc, [x + 15 for x in spread(38) if abs(x + 15) > 34], 82, lambda c, r, i: pine(sc, at(c, r), 2.9 + i % 3 * .35, 60 + i))
    def claws(q):
        for c, r, t in ((-92, 252, .5), (96, 392, -.45), (-70, 520, .4)):
            u, v = q.c - C(c, r), (q.r - M(r)) / SE; w = u * math.cos(t) + v * math.sin(t); z = -u * math.sin(t) + v * math.cos(t)
            for k in (-1, 0, 1): a = np.abs(w - k * 11 - z * z * .004); L = 34 - abs(k) * 7; on = (a < 2.6 * (1 - (z / L) ** 2)) & (np.abs(z) < L); over(q, on, "earth", -.16, 0); over(q, (a >= 2.6 * (1 - (z / L) ** 2)) & (a < 1.2 + 2.6 * (1 - (z / L) ** 2)) & (np.abs(z) < L) & (w > k * 11), None, .13, 1)
    Ground(sc, "heath")(blotch(54, .58, .08, 2), blotch(40, .60, -.09, 6), trail([(16, 60), (-14, 180), (44, 330), (-30, 480), (10, 720)], 27, "trod", -.02), *([trail([(-230 - F.dx, 338), (-120, 330), (-20, 345), (110, 328), (230 + F.dx, 338)], 17, "trod", -.02)] + ([trail([(q * (F.half + 40), 326), (q * (F.half + 230 + F.dx) / 2, 344), (q * (222 + F.dx), 338)], 16, "trod", -.02) for q in (-1, 1)] if F.half > 230 else []) if F.ways else []), claws, tufts(.8, 3, hi=.17, where=lambda q: q.m != MI["trod"]), pebbles(.35), speck(.02, -.13), soft(), shade()).done()
    def stone(c, r, h, n):
        p = at(c, r); g = f"men{c:.0f}_{float(r):.0f}"; art_ = [["..o...o..", "...o.o...", "....o....", "oooooo...", ".oooooo..", ".o..o.o..", ".o..o.o.."], ["....o....", "...ooo...", "..o.o.o..", "....o....", "...o.o...", "..o...o.."]][n % 2]
        def fn(R, N, P):
            d = dict(add=np.where(h1(np.floor(P[:, 0] / 3) * 3.3 + np.floor(P[:, 2] / 3) * 9.1) > .87, -.13, 0)); i, j = np.floor((P[:, 0] - p[0]) + 5).astype(int), np.floor((h * .80 - P[:, 2]) * .8).astype(int); on = np.array([0 <= b < len(art_) and 0 <= a < len(art_[b]) and art_[b][a] == "o" for a, b in zip(i, j)]) & (N[:, 1] < -.4); return dict(mat=np.where(on, MI["ochre"], MI["granite"]), add=np.where(on, .05, d["add"]))
        sc.add(move(loft([(-1, 9.5, 6, 0, 0, 3), (h * .7, 8.5, 5.4, .6, 0, 3), (h, 5.0, 3.6, 1.6, 0, 2.6)], 14), *p, R=rot("y", (n % 3 - 1) * 5)), "granite", g, "s", False, fn, ink=True, boost=-.05)
    for i, (c, r, h) in enumerate(((-160, 176, 32), (160, 262, 34), (-162, 424, 30), (160, 548, 34)) if F.ways else ((-172, 176, 32), (176, 268, 34), (-178, 420, 30), (174, 548, 34))): stone(c, r, h, i)
    def totem(c, r, h=30):
        p = at(c, r); g = f"tot{c:.0f}_{float(r):.0f}"; sc.add(tube([p, p + [0, 0, h]], 1.5, 7, bend=False), "wood", g, "p", False, ink=True, boost=-.02); skull1(sc, c, r, .95, 0, h - 3, g)
        for q in (-1, 1): sc.add(tube([p + [q * 3, 1, h + 5], p + [q * 9, 1, h + 9], p + [q * 11, 1, h + 17]], lambda t: 1.1 * (1 - t * .7), 6), "bone", g, f"an{q}", True, ink=True, boost=-.12); sc.add(tube([p + [q * 9, 1, h + 9], p + [q * 14, 1, h + 12]], .7, 5, bend=False), "bone", g, f"ti{q}", True, ink=True, boost=-.12)
    totem(-34, 98, 40); totem(36, 98, 40); [totem(sd * (CW() - 13) if F.dx == 0 else sd * 168, r, 26) for sd in (-1, 1) for r in (292, 384)] if F.ways else (totem(166, 408, 22), totem(-170, 298, 22))
    for c, r, w, i in ((150, 118, 9, 1), (-150, 122, 8, 2), (182, 470, 7, 3), (-180, 574, 8, 4)): boulder(sc, c, r, w, i, "peak")
    grove(sc, spread(36), 700, lambda c, r, i: pine(sc, at(c, r), 2.7 + i % 3 * .3, 120 + i))
    for c, r, n in more(38, .8, 5, row=.8): pine(sc, at(c, r), 2.8 + n % 4 * .3, 200 + n) if n % 8 else boulder(sc, c, r, 10, n, "peak")


def overgrowth(sc):
    """the blighted grove: an old heart beating in the trunk, its veins under the ground"""
    key(sc, .17, .42); LEAFY(sc, "jungle", dark=.02); trunk(sc, 0, 80, 44, 170, 3, "bark", 7, 2.3, hollow=(26, 30) if F.ways else None); p = at(0, 80)
    if F.ways:
        t = ease(way("n")); begin(sc, soft=True); passage(sc, 0, 26, "moss", drop=0, step=96, y0=-34, dark=.9, fn=lambda P, d, r: dict(mat=np.where(np.abs(np.mod(P[:, 0] + np.sin(P[:, 1] / 7) * 4, 15) - 7) < 2, MI["bark"], MI["g_gild"]), add=.10 - d * 1.0 + (bay(np.floor(P[:, 0]), np.floor(P[:, 1] * SE)) - .5) * .10)); [sc.lamp((0, y, 26), .16 + .5 * way("n"), 44, False, False) for y in (-14, 22)]
        for q in (-1, 1):                                                                   # roots hang across the hollow and draw back like a curtain
            for i in range(5):
                x = 2.5 + i * 5.6; x1 = x + (31 + i * 1.5 - x) * t; f = lambda u, z: p[1] - math.sqrt(max((41 + (6 - z * .1 if z < 20 else 0)) ** 2 - u * u, 60)); sway = math.sin(i * 2.1 + q) * 2.4
                sc.add(tube([(q * (x1 * 1.12 + 3 * t), f(x1, 0) - 9 - i % 2 * 3, -1), (q * x1 + sway, f(x1, 14) - 5, 14), (q * (x1 * .97) - sway, f(x1, 34) - 3, 34), (q * (x1 * .86), f(x1 * .86, 58) - 1, 60 - x * .5)], lambda v, i=i: 3.7 - v * 1.3 + (i % 2) * .5, 9), "bark", f"root{q}{i}", "r", True, lambda R, N, P, i=i: dict(add=np.where(np.sin(P[:, 2] * .45 + i) > .55, .10, 0)), ink=True, line=.4, boost=.0)
        for sd, d in SIDES:
            for i, r in enumerate(range(116, 660, 25)): bush(sc, at(Real(sd * (CW() + 5 + 10 * float(h1(i * 7.7 + sd)))), stay(r)), 2.3 + float(h1(i * 3.1 + sd)) * .7, 400 + i * 2 + sd, "jungle" if i % 3 else "leaf")
            u = ease(way(d))
            for n, (r, s) in enumerate(((G0 - 4, -1), (G1 + 2, 1))):                        # thorns across the way, drawing back into either side
                for k in range(4): b = at(Real(sd * (CW() - 2 + k * 4)), Real(M(r))); L = 62 * (1 - u) + 5; e = [b + [math.sin(j * 1.9 + k) * 5 * (1 - u * .5), s * L * j / 4 * (1 if k % 2 else .86), (5 + 21 * math.sin(math.pi * min(j / 3.6, 1)) * (.7 + .1 * k)) * (1 - u * .35)] for j in range(5)]; sc.add(tube(e, lambda v: 2.5 * (1 - v * .7), 7), "thorn", f"way{d}{n}", f"b{k}", True, ink=True, line=.4); [sc.add(tube([w_, w_ + [2 * (j % 3 - 1), -1, 5]], lambda v: 1.2 * (1 - v) + .1, 5, bend=False), "bone", f"way{d}{n}", "th", False, ink=True, boost=-.2, line=.3) for j, w_ in enumerate(curve(e, 3)[1:-1])]
    hz = (78 if F.ways else 46) if F.k == 1 else 60 if F.ways else 22; sc.add(ball(0, p[1] - 33, hz, 15, 9, 22 if F.k == 1 else 17, 1, 20, 14), "toxic", "trunk0_80", "heart", True, lambda R, N, P: dict(add=np.clip(.30 - np.hypot(P[:, 0], (P[:, 2] - hz) * .7) * .034 + np.where(np.sin(P[:, 2] * .5 + P[:, 0] * .3) > .6, .1, 0), -.4, .36)), cast=False); sc.lamp((0, p[1] - 56, 40), .62, 52, False, False)
    for i, x in enumerate(rep([-158, 150, -96, 98])): trunk(sc, x, 70 + i % 2 * 7, 20 + i % 3 * 4, 170, 5 + i, "bark", 5, 2.2, (i % 3 - 1) * 8, -.05)
    veins = [trail_ for trail_ in []]
    def vein(q, d, a):
        w = a + (n2(d / 26, a * 0, 4) - .5) * 1.1; k = np.abs(np.mod(w * 7 / (2 * math.pi), 1) - .5) * 2 * math.pi / 7 * d; t = 6.4 - d * .015; on = (k < t) & (d > 20); over(q, (k < t + 2.5) & (d > 20), None, -.14); over(q, on, "bark", -.02, 0); over(q, on & (k < t * .32), "bark", .14, 0); lit = on & (np.mod(d * .06 + a, 3) < .5) & (k < 1.3); over(q, lit, "toxic", -.12, 0)
        r = 27 + 5 * np.sin(a * 5 + 1) + 3 * np.sin(a * 9); over(q, d < r + 4, None, -.16); over(q, d < r, "bark", np.where(np.sin(d * .9 + np.sin(a * 6)) > .3, .08, -.08), 0); over(q, d < 9, "toxic", -.10, 0); over(q, d < 5, "toxic", .10, 0)
    Ground(sc, "jungle")(blotch(48, .57, .08, 2), blotch(30, .60, -.10, 6), cracks(34, .022, .10, 8), ell(vein), tufts(.85, 3, hi=.17, where=lambda q: q.m == MI["jungle"]), speck(.03, -.13), aura([(0, 128), (-60, 106), (76, 108), (178, 208), (-180, 400), (178, 484)], "g_gild", 44, lambda q: q.m == MI["jungle"]), soft(), shade()).done()
    for i, (c, r, s, m) in enumerate(((-168, 172, 1.5, "red"), (-150, 184, .95, "red"), (162 if F.ways else 172, 424 if F.ways else 372, 1.5, "dusk"), (146 if F.ways else 156, 436 if F.ways else 386, .9, "dusk"), (-176, 548, 1.6, "red"), (170, 590, 1.2, "red"), (-158, 562, .9, "dusk"))): toad(sc, c, r, s, i, m)
    def pod(c, r, s):
        q = at(c, r); g = f"pod{c:.0f}_{float(r):.0f}"; sc.add(tube([q, q + [2 * s, 0, 8 * s], q + [0, 0, 15 * s]], lambda t: (2.0 - .6 * t) * s, 7), "thorn", g, "st", True, ink=True); sc.add(ball(q[0], q[1], q[2] + 19 * s, 6.6 * s, 6.6 * s, 7.4 * s), "toxic", g, "pod", True, lambda R, N, P: dict(add=np.clip(.22 - np.hypot(P[:, 0] - q[0] + 2, P[:, 2] - q[2] - 21 * s) * .06, -.35, .3)), ink=True, cast=False); sc.lamp((q[0], q[1] - 14, 16), .40, 26, False, False)
    pod(-60, 104, 1.0); pod(76, 106, 1.1); pod(164 if F.ways else 178, 206, 1.1); pod(-166 if F.ways else -180, 412 if F.ways else 398, 1.1); pod(166 if F.ways else 178, 496 if F.ways else 482, 1.0)
    def bramble(c, r, sd, L=70, h=26):
        g = f"bram{c:.0f}_{float(r):.0f}"; q = at(c, r)
        for k in range(3):
            t = [q + [(-.5 + j / 4) * L, (float(h1(sd + k * 3 + j)) - .5) * 14 + k * 5, 0 if j in (0, 4) else h * (.5 + .5 * float(h1(sd * 2 + k + j * 5)))] for j in range(5)]; sc.add(tube(t, 2.3 - k * .3, 7), "thorn", g, f"b{k}", True, ink=True, boost=.0)
            for j, e in enumerate(curve(t, 4)[1:-1]): sc.add(tube([e, e + [2 * (j % 3 - 1), -2, 5]], lambda u: 1.2 * (1 - u) + .1, 5, bend=False), "bone", g, "th", False, ink=True, boost=-.2, line=.3)
    for i, x in enumerate(spread(62)): bramble(x, 648 + i % 2 * 9, 5 + i, 78, 24 + i % 3 * 4)
    for c, r, n in more(56, .8, 5, row=.7): (oak(sc, c, r, n, "jungle") if n % 4 == 0 else toad(sc, c, r, 1.6, n, ("red", "dusk")[n % 2]) if n % 4 == 1 else pod(c, r, 1.2) if n % 8 == 2 else bush(sc, at(c, r), 2.6, n))


def sealed_vault(sc):
    """black marble, the great seal set in the floor, chains drawn tight to its corners"""
    key(sc, .19, .42); wall(sc, [(x, 15, 0, 60) for x in rep([-146, 146])] + ([(0, 27, 0, 36)] if F.ways else []), 15, 30, 6, "marble", rough=.7); g = "vdoor"
    for x in rep([-146, 146]): back(sc, x - 20, x + 20, 0, 90, "hole", 9); post(sc, x, 88, 7, H(34) if F.k == 1 else 10, "steelb", 40, 2, name=f"plinth{x}"); crystal(sc, x, 88, .72 if F.k == 1 else .6, 4 + abs(int(x)), "rune", 38 if F.k == 1 else 14, .45, 40)
    ks, zc = (1, 54) if F.k == 1 else (.52, 29); roll = 0; t = way("n") if F.ways else 0
    if F.ways:
        ks, zc = (.88, 42) if F.k == 1 else (.62, 29); roll = ease(t, .25, 1); begin(sc, 0, 27); passage(sc, 0, 27, "marble", glow="g_blue"); [sc.lamp((0, y, 30), .10 + .55 * t, 46, False, False) for y in (24, 64)]
        sidewalls(sc, "marble"); side_leaves(sc, "plate", mat="steelb", paint=lambda R, N, P: dict(mat=np.where(np.abs(np.hypot(R[:, 0] - 32, R[:, 2] - 17) - 9) < 1.5, MI["rune"], np.where((R[:, 2] > 30) | (R[:, 2] < 3), MI["gold"], MI["steelb"])), add=np.where(np.abs(np.hypot(R[:, 0] - 32, R[:, 2] - 17) - 9) < 1.5, -.05, -.08)))
        for sd, d in SIDES: sc.add(ball(sd * (CW() + 8), Y(G0), 51, 4.6, 4.6, 6.2), "rune", f"orb{d}", "orb", True, ink=True, cast=False); sc.lamp((sd * (CW() - 10), Y(G0) - 26, 30), .5, 44, False, False)
    RX = roll * 74 * ks / .88
    def door_(R, N, P):
        u, v = (P[:, 0] - RX) / ks, (P[:, 2] - zc) / ks; d, a = np.hypot(u, v), np.arctan2(v, u) + 9 + RX / 46 / ks; spoke = (np.abs(np.mod(a * 4 / math.pi, 1) - .5) < .10) & (d > 12) & (d < 30); m = np.where(d < 9, MI["gold"], np.where((d > 31) & (d < 37) & (np.mod(a * 10 / math.pi, 1) < .62), MI["rune"], np.where(d > 41, MI["brass"], np.where(spoke, MI["silver"], MI["steelb"])))); return dict(mat=m, add=np.where(d < 4, -.4, np.where((d > 31) & (d < 37), -.12, np.where(spoke, -.10, np.where(np.abs(d - 40) < 1, -.25, np.where((d > 41) & (np.abs(np.mod(a * 8 / math.pi, 1) - .5) < .08), .25, 0))))))
    disc = [(46 * math.cos(2 * math.pi * t / 48), 46 * math.sin(2 * math.pi * t / 48)) for t in range(48)]; sc.add(ring((0, 1, zc), 44 * ks, 5, "y", 40) if F.ways else move(slab([(x * 1.15, z * 1.15) for x, z in disc], 8), 0, -2, zc, s=ks), "marble", g, "rim", False, lambda R, N, P: dict(add=np.where(np.mod(np.arctan2(P[:, 2] - zc, P[:, 0]) * 14 / math.pi, 1) < .12, -.2, .04)), ink=True); sc.add(move(slab(disc, 8), RX, -6, zc, s=ks), "steelb", g, "door", False, door_, ink=True); sc.lamp((0, -34, 50), .5, 46, False, False)
    for q in (-1, 1):
        if t > .3: links(sc, (q * 60 * ks, -11, zc + 46 * ks), (q * 60 * ks, -11, zc + 46 * ks - 46 * ks), 3.6, 1.2, "silver", f"vx{q}", -.12)
        else: links(sc, (q * 60 * ks, -11, zc + 46 * ks), (-q * 60 * ks, -11, max(zc - 48 * ks, 2)), 4.2 if ks > .8 else 2.8, 1.3 if ks > .8 else .9, "silver", f"vx{q}", -.12)
    def seal(q, d, a):
        over(q, d < 104, None, -.10); over(q, (d >= 92) & (d < 100), "steelb", .0, 0); over(q, (d >= 100) & (d < 102), None, .16, 0); bolt = (d >= 93) & (d < 99) & (np.abs(np.mod(a * 8 / math.pi, 1) - .5) < .06); over(q, bolt, "gold", .05, 0); over(q, d < 92, "steelb", -.20, 0); over(q, (d >= 88) & (d < 90), "gold", -.10, 0)
        gl = (d >= 66) & (d < 80) & (np.mod(a * 11 / math.pi, 1) < .16 + .30 * h1(np.floor(a * 11 / math.pi) * 3.7 + np.floor(d / 4))); over(q, gl, "gold", -.10, 0); over(q, ((d >= 60) & (d < 62)) | ((d >= 82) & (d < 84)), "gold", -.18, 0); sp_ = (np.abs(np.mod(a * 3 / math.pi, 1) - .5) * math.pi / 3 * d < 3.2) & (d < 60) & (d > 26); over(q, sp_, "steelb", -.02, 0); over(q, (d >= 24) & (d < 28), "gold", -.02, 0); over(q, d < 24, "steelb", -.04, 0); dy = q.y - Y(334); over(q, (np.hypot(q.x, dy - 5) < 7) | ((np.abs(q.x) < 3) & (dy < 5) & (dy > -15)), "hole", 0)
        cr = (np.abs(q.x - 30 - (n2(q.y / 14, q.y * 0, 5) - .5) * 34) < 1.4) & (d > 28) & (d < 92) & (dy > 0); over(q, cr, "gold", .30, 0)
    def veins(q): v = np.abs(n2(q.x / 60, q.y / 44, 6) - .5); q.a = np.where((v < .010) & (q.m != MI["mortar"]), q.a + .17, q.a)
    Ground(sc, "marble")(slabs(58, 70, seed=11, rough=.07, merge=2, crack=.08, bevel=.06), veins, speck(.008, .16), ell(seal), shade()).done()
    for q in (-1, 1):
        for v, r in ((-1, 176), (1, 508)): a = at(q * 74, 334 + v * 36, 3); b = at(q * 172, r, 3); links(sc, a, b, 4.4, 1.35, "silver", f"ch{q}{v}", -.24)
    def pylon(c, r, h=24): post(sc, c, r, 9, h, "marble", 40, 3, name=f"pyl{c:.0f}_{float(r):.0f}"); p = at(c, r); sc.add(ball(p[0], p[1], h + 11, 4.6, 4.6, 6.2), "rune", f"pyl{c:.0f}_{float(r):.0f}", "orb", True, lambda R, N, P: dict(add=np.clip(.2 - np.hypot(P[:, 0] - p[0] + 1.5, P[:, 2] - h - 13) * .08, -.3, .3)), ink=True, cast=False); sc.lamp((p[0], p[1] - 16, 20), .42, 30, False, False)
    o = 12 if F.ways else 0
    for q in (-1, 1): pylon(q * (176 - o), 172); pylon(q * (176 - o), 520); crystal(sc, q * (178 - o), 420 if F.ways else 344, .5, 20 + q, "shard"); crystal(sc, q * 150, 656, .9, 30 + q, "shard", 0, .35, 36)
    crystal(sc, -40, 668, .8, 41, "shard"); crystal(sc, 60, 664, .7, 42, "shard")
    for c, r, n in aisle((262, 440, 618, 796), 150): pylon(c, r, 46)
    for c, r, n in aisle((350, 706), 150, 225): crystal(sc, c, r, .8 + .3 * float(h1(n)), n, "shard", 0, .3, 40)


def deep_forge(sc):
    """the dwarves' floor: riveted plate, the master gear, a channel still running"""
    key(sc, .18, .40); HX = rep([-108, 40]); wall(sc, [(x, 25, 6, 38) for x in HX] + ([(-34, 24, 0, 30)] if F.ways else []), 11, 22, 8, "brickr", tmat="iron")
    for x in HX: back(sc, x - 30, x + 30, 0, 80, "fire", 12, lambda R, N, P: dict(add=np.clip(.34 - (P[:, 2] - 8) * .012 / F.k + (n2(P[:, 0] / 5, P[:, 2] / 7, 3) - .5) * .4, -.45, .34))); sc.lamp((x, -26, 26), 1.05, 62, True, False); [sc.add(tube([(x + k, 1, 4), (x + k, 1, 66 if F.k == 1 else 52)], 1.4, 6, bend=False), "black", f"fb{x}", "b", False, ink=True, boost=.1, line=.4) for k in (-15, -5, 5, 15)]
    tw = way("n") if F.ways else 0
    if F.ways:
        begin(sc, -34, 24); passage(sc, -34, 24, "plate"); [sc.lamp((-34, y, 30), .12 + .6 * tw, 44, True, False) for y in (24, 66)]; z0 = ease(tw) * 66
        for i in range(5): sc.add(box(-34 - 25, -34 + 25, 4, 7, z0 + i * 11.4, z0 + i * 11.4 + 10.4), "iron", "shut", f"s{i}", False, lambda R, N, P, i=i: dict(add=np.where((np.abs(np.mod(R[:, 0] + 34, 12) - 6) < 1.1) & (np.abs(R[:, 2] - z0 - i * 11.4 - 5) < 1.1), .22, 0) + np.where(R[:, 2] - z0 - i * 11.4 > 9, .12, 0)), ink=True, line=.4, boost=.08)
        sidewalls(sc, "brickr"); side_leaves(sc, "plate", mat="iron", dirs="w"); jamb_torches(sc)
        u = ease(way("e")); ang = 88 * (1 - u); x0 = CW() + 1; yb, yt = Y(G1) + 9, Y(G0) - 9; L = 34          # the east way is a drawbridge: up it is the gate, down it lies across the lava
        for i in range(6): a, b = yb + (yt - yb) * i / 6, yb + (yt - yb) * (i + 1) / 6 - .8; sc.add(move(box(-L, 0, a, b, 0, 3), x0, 0, 1.5, R=rot("y", ang)), "iron", "bridge", f"b{i % 2}", False, lambda R, N, P: dict(add=np.where((np.abs(np.mod(R[:, 0], 14) - 7) < 1.1), .16, 0) - .22 * u), box(-L, 0, a, b, 0, 3)[0], ink=True, line=.4, boost=.02)
        for y in (yb + 3, yt - 3): e = np.array([x0 - L * math.cos(math.radians(ang)), y, 2 + L * math.sin(math.radians(ang))]); links(sc, e, (x0 + 5, y, 36), 2.2, .8, "iron", f"brch{y:.0f}", .05)
    for i, x in enumerate(rep([-34, 118])): gear(sc, x, -4, H(86 if F.ways else 82), (17 if F.ways else 19) if F.k == 1 else 13, 11, "iron", f"g{x}", .1 * i + (tw * 2.6 if x == -34 else 0)); gear(sc, x + (25 if F.k == 1 else 18), -3, H(64 if F.ways else 58) - (F.k < 1) * 6, (9 if F.ways else 11) if F.k == 1 else 8, 8, "brass", f"h{x}", .3 - (tw * 4 if x == -34 else 0))
    for x in rep([-165, 172]) if not F.ways else rep([-150, 150]): sc.add(tube([(x, -5, 0), (x, -5, 150)], 5.5, 12, bend=False), "iron", f"pipe{x}", "p", True, ink=True, boost=.02); [sc.add(lathe(x, -5, z, [(7.4, 0), (7.4, 4)], 14), "brass", f"pipe{x}", f"c{z}", False, ink=True, line=.5) for z in (14, 62 if F.k == 1 else 40, 108)]
    def plate(q):
        w, h = 78, 66; j = np.floor(q.y / h); u = q.x + np.mod(j, 2) * w / 2; i = np.floor(u / w); lx, lz = u - i * w, q.y - j * h; t = h1(i * 13.7 + j * 31.3 + 4); q.a = q.a + np.where(t < .3, -.08, np.where(t > .78, .08, 0)); q.a = np.where(lz > h - 1.6, q.a + .10, np.where(lz < 3.2, q.a - .08, q.a)); ex, ez = np.minimum(lx, w - lx), np.minimum(lz, h - lz) * SE; q.a = np.where((np.abs(ex - 6) < 1.1) & (np.abs(ez - 5) < 1.1), q.a + .22, np.where((np.abs(ex - 6) < 2.1) & (np.abs(ez - 5) < 2.1), q.a - .12, q.a)); jt = (lx < 1) | (lz < 1.6); q.m = np.where(jt, MI["mortar"], q.m); q.a = np.where(jt, 0, q.a); q.lp = np.column_stack([q.x - lx + w / 2, (j + .5) * h, np.zeros(q.n)])
        sc_ = (np.abs(np.mod(q.x + q.y * .7, 190) - 90 - (vnoise(q.x / 20, q.y / 20, 3) - .5) * 20) < .6) & (h1(np.floor(q.y / 40) + i) > .5); q.a = np.where(sc_ & ~jt, q.a + .12, q.a)
    def master(q, d, a):
        k = np.abs(np.mod(a * 9 / math.pi, 1) - .5); R0 = np.where(k < .27, 84, 70); on = (d < R0) & ~((d > 32) & (d < 54) & (np.abs(np.mod(a * 3 / math.pi, 1) - .5) < .34)) & (d > 11); over(q, d < R0 + 2.5, None, -.16); over(q, on, "iron", -.05, 0); rim = on & ((d > R0 - 2) | (np.abs(d - 56) < 1) | (np.abs(d - 30) < 1)); over(q, rim & (q.y > Y(334) - 10), "iron", .14, 0); over(q, rim & (q.y <= Y(334) - 10), "iron", -.18, 0)
    def runoff(q):
        c0, w = 170 + F.dx, 11 + (n2(q.y / 30, q.y * 0, 3) - .5) * 3
        for c in rep([c0], 390 + 2 * F.dx, 205 + F.dx):
            d = np.abs(q.c - c); over(q, d < w + 7, "iron", np.where(q.c < c, .06, -.12), 0); over(q, d < w + 1.5, "hole", 0, 0); on = d < w; f = n2(q.x / 5, q.y / 17, 5); over(q, on, "lava", np.where(d > w - 2, -.30, np.where(f > .60, .20, np.where(f < .38, -.22, 0))), 0)
    def rails(q):
        for c in rep([-160 - F.dx], 390 + 2 * F.dx, 205 + F.dx): d = q.c - c; sl = (np.mod(q.r, 17) < 6) & (np.abs(d) < 21); over(q, sl, "wood", np.where(np.mod(q.r, 17) < 1, .10, -.10), 0); [over(q, np.abs(d - e) < 2, "steel", np.where(d - e < -.6, .0, -.26), 0) for e in (-13, 13)]
    Ground(sc, "plate")(plate, blotch(40, .66, -.09, 3), speck(.012, -.13), ell(master), rails, runoff, shade()).done()
    for r in range(130, 700, 90): sc.lamp((163 + F.dx, Y(Real(r)), 14), .62, 34, True, False)
    import feng; p = at(-108, 128); feng.anvil(sc, (p[0], p[1], 25), .95, "anvil", 1, 0)
    q = at(112, 118); sc.add(loft([(0, 10, 10, *q[:2], 2), (12, 12, 12, *q[:2], 2), (24, 10.6, 10.6, *q[:2], 2), (24.1, 9, 9, *q[:2], 2), (21, 9, 9, *q[:2], 2)], 24), "wood", "tub", "st", False, lambda R, N, P: dict(add=np.where(np.mod(np.arctan2(P[:, 1] - q[1], P[:, 0] - q[0]) * 9 / math.pi, 1) < .16, -.2, 0)), ink=True); sc.add(loft([(20.8, 9, 9, *q[:2], 2), (21.2, 9, 9, *q[:2], 2)], 20), "water", "tub", "w", False, ink=False); [sc.add(loft([(z, 12.2, 12.2, *q[:2], 2), (z + 3, 12.4, 12.4, *q[:2], 2)], 24), "black", "tub", f"h{z}", False, ink=True, line=.5, boost=.15) for z in (5, 15)]
    for c, r, s in ((-110, 646, 1), (52, 652, 2), (116, 640, 3)): pile_ = [boulder(sc, c + (float(h1(i * 3 + s)) - .5) * 34, r + (float(h1(i * 7 + s)) - .5) * 14, 6 + 3 * float(h1(i + s)), i + s * 20, "black", boost=.06) for i in range(8)]
    for c, r, n in aisle((300, 470, 690, 860), 150): post(sc, c, r, 13, 70, "brickr", 10, n)
    for c, r, n in more(96, .8, 5, row=.9): min(abs(c - x) for x in rep([170 + F.dx], 390 + 2 * F.dx, 205 + F.dx)) > 50 and ([boulder(sc, c + (float(h1(i * 3 + n)) - .5) * 50, Real(r + (float(h1(i * 7 + n)) - .5) * 20), 7 + 3 * float(h1(i + n)), i + n * 20, "black", boost=.06) for i in range(9)])


def eclipse_spire(sc):
    """half noon, half midnight, the orrery across the line between them"""
    key(sc, .20, .44); W_ = rep([-124, -66, 66, 124]); wall(sc, [(x, 19, 22, 62) for x in W_] + ([(0, 27, 0, 64)] if F.ways else []), 14, 26, 6, "day", rough=.9)
    for x in W_: back(sc, x - 24, x + 24, 10, 96, "moon", 10, lambda R, N, P, x=x: dict(add=tone(3.0 + (P[:, 2] - 30) / 60 - np.where(np.abs(np.mod(P[:, 2], 14) - 7) < .8, 3, 0) - np.where(np.abs(P[:, 0] - x) < 1, 3, 0)))); sc.lamp((x, -22, 40), .55, 44, True, False)
    for x in rep([-95, 95, -38, 38, -160, 160]): column(sc, x, 94, 8, 150, "day", 5)
    ks, zc = (1, 70) if F.k == 1 else (.7, 31)
    def crown(R, N, P): u, v = P[:, 0] / ks, (P[:, 2] - zc) / ks; d = np.hypot(u, v); a = np.arctan2(v, u); ray = 21 + 5 * (np.sin(a * 9) > .3) + 5 * (np.sin(a * 5 + 1) > .75); return dict(mat=np.where(d < 16, MI["hole"], np.where(d < ray, np.where(u < 0, MI["moon"], MI["soul"]), MI["day"])), add=np.where(d < 16, -.3, np.where(d < 18.4, .33, np.where(d < 21, .12, np.where(d < ray, -.05, -.16)))))
    if F.ways:
        t = ease(way("n")); begin(sc); passage(sc, 0, 27, "night", glow="day"); [sc.lamp((0, y, 34), .10 + .5 * way("n"), 46, y < 40, False) for y in (24, 64)]; top = arch_(27, 64) + 27; zc, ks = (56, .92) if F.k == 1 else (28, .62)
        def half(R, N, q): d = crown(R, N, R); e = (np.abs(R[:, 0]) < 1.4); d["add"] = np.where(e, -.3, d["add"]); d["mat"] = np.where((d["mat"] == MI["day"]) & (q > 0), MI["night"], d["mat"]); d["add"] = np.where((R[:, 2] < 5) & ~e, .12, d["add"]); return d
        sliding(sc, 0, 27, top + 2, t, "day", half); sidewalls(sc, "day", mats2=("day", "night")); side_leaves(sc, "plate", paint=lambda R, N, P: (lambda d: dict(mat=np.where(d < 7, MI["hole"], np.where(d < 10, MI["gold"], np.where((R[:, 2] > 30) | (R[:, 2] < 3), MI["gold"], MI["steelb"]))), add=np.where(d < 7, 0, np.where(d < 10, .05, -.10))))(np.hypot(R[:, 0] - 32, R[:, 2] - 17))); jamb_torches(sc)
    else: sc.add(box(-32 * ks, 32 * ks, -3, 0, zc - 36 * ks, zc + 36 * ks), "day", "sun", "disc", False, crown, ink=True)
    def split(q):
        n = q.r > F.mid + (n2(q.x / 17, q.y / 17, 4) - .5) * 7; q.nt = n; j = q.m == MI["mortar"]; q.m = np.where(j, q.m, np.where(n, MI["night"], MI["day"])); q.a = np.where(n, q.a + .02, q.a - .06); star = n & (h1(q.c * 5.31 + q.r * 9.77) > .9982); over(q, star, "soul", .30, 0)
    def inlay(q, d, a):
        up = ~q.nt; ray = (np.mod(a * 8 / math.pi, 1) < .16) & (d > 116) & (d < 200) & up & (a > 0); over(q, ray, "ochre", .06, .3)
        for r0, r1 in ((103, 109), (77, 81), (40, 44)): on = (d >= r0) & (d < r1); over(q, on & up, "gold", .13, .2); over(q, on & ~up, "silver", -.08, .2); lo = (d >= r1) & (d < r1 + 1.6); over(q, lo, None, -.10)
        over(q, d < 24, "hole", 0, 0); over(q, (d >= 24) & (d < 28), "gold", .13, .2); tick = (d > 85) & (d < 99) & (np.mod(a * 12 / math.pi, 1) < .10); over(q, tick & up, "gold", .05, .2); over(q, tick & ~up, "silver", -.14, .2)
    def moonface(q): d, e = np.hypot(q.c, (q.r - M(512)) * 1.55), np.hypot(q.c - 16, (q.r - M(508)) * 1.55); over(q, (d < 46) & (e > 38), "silver", .04, .3)
    Ground(sc, "day")(slabs(40, 60, seed=8, rough=.08, crack=.14), split, blotch(44, .64, -.09, 3), ell(inlay), moonface, speck(.015, -.12), shade()).done()
    for a, d, m, w in ((130, 106, "gold", 9), (-52, 106, "silver", 8), (20, 79, "rune", 5)): c, r = d * math.cos(math.radians(a)), F.mid - d * math.sin(math.radians(a)) * SE; sc.add(ball(c, Y(Real(r)), w, w, w, w), m, f"orb{a}", "o", True, ink=True, boost=.10)
    for c, r, b in ((-176, 158, 0), (176, 158, 1), (-172, 640, 1), (172, 640, 0)): column(sc, c, r, 11, 22 if r < 300 else 46, "day" if r < 334 else "night", 7 + c, True)
    rubble(sc, 150, 172, 4, 5, "day"); rubble(sc, -140, 652, 5, 8, "night"); rubble(sc, 40, 660, 4, 12, "night")
    for c, r, n in aisle((250, 400, 550, 700, 850), 118): column(sc, c, r, 12, 24 + 60 * float(h1(n * 1.7)), "day" if r < F.mid else "night", n, True)


def fallen_cathedral(sc):
    """a chequered nave open to the moon, the last window still whole"""
    key(sc, .19, .42); W_ = rep([-120, 120]); wall(sc, [(x, 20, 18, 66) for x in W_] + ([(0, 27, 0, 28)] if F.ways else []), 13, 24, 9)
    glass = lambda x, wd: (lambda R, N, P: (lambda i, j: dict(mat=np.where((np.mod(P[:, 0] - x + 40, 8) < 1.1) | (np.mod(P[:, 2], 11) < 1.3), MI["black"], np.array([MI[z] for z in ("glassr", "glassb", "gold", "glassb", "glassg", "hole")])[np.floor(h1(i * 3.7 + j * 9.1 + x) * 6).astype(int)]), add=np.where((np.mod(P[:, 0] - x + 40, 8) < 1.1) | (np.mod(P[:, 2], 11) < 1.3), -.2, .08)))(np.floor((P[:, 0] - x + 40) / 8), np.floor(P[:, 2] / 11)))
    for x in W_: back(sc, x - 24, x + 24, 10, 96, "glassb", 9, glass(x, 20)); sc.lamp((x, -26, 40), .30, 44, False, False)
    ks, zc = (1, 66) if F.k == 1 else (.64, 29)
    def rose(R, N, P):
        u, v = P[:, 0] / ks, (P[:, 2] - zc) / ks; d, a = np.hypot(u, v), np.arctan2(v, u) + 9; k = np.floor(a * 6 / math.pi); lead = (np.abs(np.mod(a * 6 / math.pi, 1)) < .13) & (d > 9) | (np.abs(d - 9) < 1.2) | (np.abs(d - 22) < 1.2); c = np.array([MI[z] for z in ("glassr", "gold", "glassb", "glassg")])[np.mod(k + (d > 22) * 2, 4).astype(int)]; return dict(mat=np.where(d > 33, MI["stone"], np.where(lead, MI["black"], np.where(d < 9, MI["gold"], c))), add=np.where(d > 33, .10 - np.where(np.mod(a * 11 / math.pi, 1) < .14, .25, 0), np.where(lead, -.2, .14)))
    if F.ways:
        t = ease(way("n")); begin(sc); passage(sc, 0, 27, "tileA", fn=lambda P, d, r: dict(mat=np.where(np.abs(P[:, 0]) < 19, MI["velvet"], r["mat"]), add=r["add"] - np.where(np.abs(P[:, 0]) < 19, .14, 0))); [sc.lamp((0, y, 34), .12 + .5 * way("n"), 46, True, False) for y in (24, 64)]; sp = arch_(27, 28); north_leaves(sc, 0, 27, sp + 27, t, "wood", top=arch_top(27, sp)); sidewalls(sc, "stone"); side_leaves(sc, "wood"); jamb_torches(sc); ks, zc = .70, 91
    if not F.ways or F.k == 1: sc.add(move(slab([(40 * math.cos(2 * math.pi * t / 40), 40 * math.sin(2 * math.pi * t / 40)) for t in range(40)], 6), 0, -2, zc, s=ks), "stone", "rose", "rose", False, rose, ink=True)
    sc.lamp((0, -30, 62), .40, 60, False, False)
    for x in rep([-66, 66, -176, 176]): column(sc, x, 94, 10, 150, seed=5 + x)
    def cheq(q):
        w = 40; i, j = np.floor(q.x / w + .5), np.floor((q.y - Y(334)) / w); lx, lz = q.x + w / 2 - i * w, q.y - Y(334) - j * w; dk = np.mod(i + j, 2) == 0; t = h1(i * 13.7 + j * 31.3 + 2); q.m = np.where(dk, MI["tileB"], MI["tileA"]); q.a = q.a + np.where(t < .3, -.07, np.where(t > .8, .07, 0)) + np.where(dk, .02, -.05); q.a = np.where(lz > w - 1.6, q.a + .08, np.where(lx < 2, q.a + .05, q.a)); jt = (lx < 1) | (lz < 1.6); q.m = np.where(jt | (t > .965), MI["mortar"], q.m); q.a = np.where(jt, 0, q.a); q.lp = np.column_stack([i * w, (j + .5) * w + Y(334), np.zeros(q.n)])
    def runner(q):
        e = 27 + (n2(q.y / 8, q.y * 0, 6) - .5) * 3; tear = n2(q.x / 19, q.y / 24, 8) > .70; on = (np.abs(q.c + .5) < e) & ~tear & (q.r > F.foot + (0 if F.ways else 5)); over(q, (np.abs(q.c + .5) < e + 2) & (q.r > F.foot + (0 if F.ways else 5)) & ~tear, None, -.14); over(q, on, "velvet", np.where(np.mod(q.r, 5) == 0, -.04, .02), 0); over(q, on & (np.abs(np.abs(q.c + .5) - 21) < 1.1), "gold", -.14, 0); dm = np.abs(np.mod(q.r - F.mid + 30, 60) - 30) + np.abs(q.c + .5) * .8; over(q, on & (dm < 9) & (dm > 6), "gold", -.16, 0)
    def fall(q):
        for x, w, mt in ((-66, 26, "glassb"), (74, 24, "glassr")):
            u = q.r - M(170); on = (np.abs(q.c - x - u * .20) < w) & (u > 0) & (u < 74) & (bay(q.c, q.r) > .5) & (np.mod(u, 25) > 1.5) & (np.mod(q.c - x - u * .2, 17) > 1.5); q.a = np.where(on, q.a + .13, q.a)
    Ground(sc, "tileA")(cheq, cracks(70, .008, -.22, 4), blotch(44, .64, -.08, 3), runner, fall, speck(.015, -.12), shade()).done()
    def pew(c, r, a, brk=False):
        f = Fig(sc, at(c, r), rot("z", a), f"pew{c:.0f}_{float(r):.0f}"); L = 21; f.add(box(-L, L, -5, 5, 9, 11.5), "wood", "seat", False, planks(5, "y", "x", 3, 1, "wood", 60), boost=-.06, line=.6); f.add(box(-L, L, 4, 6, 9, 25), "wood", "back", False, planks(7, "z", "x", 5, CE, "wood", 60), boost=-.04, line=.6); [f.add(box(q * L - 1.6, q * L + 1.6, -6, 7, 0, 27 if not brk or q > 0 else 12), "wood", f"end{q}", False, line=.6, boost=.02) for q in (-1, 1)]
    pew(-158, 226, 0); pew(-154 if F.ways else -164, 262, 7, True); pew(154 if F.ways else 160, 432, 0); pew(154 if F.ways else 166, 470, -9, True); pew(-154 if F.ways else -160, 560, 4)
    for c, r, b in ((-178, 142, 18), (178, 150, 24)): column(sc, c, r, 10, b, seed=c, broken=True)
    rubble(sc, 150, 164, 5, 5); rubble(sc, -146, 400 if F.ways else 330, 4, 9); rubble(sc, 176, 574, 5, 12)
    for q in (-1, 1): column(sc, q * 130, 650, 14, 40, seed=q + 9, broken=True)
    rubble(sc, -60, 656, 5, 31, w=7); rubble(sc, 58, 652, 4, 35, w=6)
    for c, r, h in ((-40, 104, (13, 19, 9)), (40, 104, (10, 17, 14)), (166 if F.ways else 178, 250 if F.ways else 296, (9, 14)), (-168 if F.ways else -180, 440, (12, 8))): candles(sc, c, r, h, "flame", .30, 34)
    for c, r, n in aisle((240, 450, 660, 870), 140): column(sc, c, r, 14, 40 + 60 * float(h1(n * 1.7)), seed=n, broken=True)
    for c, r, n in aisle((315, 375, 525, 585, 735, 795), 47, 140): h1(n * 2.3) > .18 and pew(c, r, (float(h1(n * 3.1)) - .5) * 8, h1(n * 5.3) > .85)


def shadow_pit(sc):
    """the guild's fighting pit: sand, sharpened stakes, red fire, eyes between the posts"""
    key(sc, .16, .36); back(sc, -F.half - 60, F.half + 60, -40, 400, "hole", 40); [stakes(sc, a, b, 84, H(84), 3, grp=f"stakes{a:.0f}") for a, b in (((-F.half - 10, -38), (39, F.half + 12)) if F.ways else ((-F.half - 10, F.half + 12),))]; [sc.add(box(a, b, -3, 2, H(40), H(40) + 5), "wood", "rail", "rail", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.02) for a, b in (((-F.half - 20, -34), (34, F.half + 20)) if F.ways else ((-F.half - 20, F.half + 20),))]
    if F.ways:
        t = ease(way("n")); begin(sc, 0, 26); passage(sc, 0, 26, "basalt", drop=0, step=13, dark=.75, top=40, fn=lambda P, d, r: dict(mat=np.where(n2(P[:, 0] / 9, P[:, 1] / 9, 3) > .5, MI["sand"], r["mat"]), add=r["add"])); [sc.lamp((0, y, 30), .10 + .55 * way("n"), 44, True, False) for y in (22, 62)]; top = 70 if F.k == 1 else 50
        north_leaves(sc, 0, 26, top - 14, t, "stakes", y=0)
        for q in (-1, 1): sc.add(tube([(q * 32, -4, 0), (q * 32, -4, top + 14)], 5.5, 10, bend=False), "bark", "gate", f"p{q}", True, ink=True, boost=.06); sc.add(lathe(q * 32, -4, top + 14, [(5.5, 0), (.1, 9)], 10), "bark", "gate", f"t{q}", False, ink=True, boost=.1)
        sc.add(box(-42, 42, -8, 0, top, top + 9), "wood", "gate", "beam", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.08); skull1(sc, 0, 95, 1.7, 0, top + 6, "gatesk")
        for sd, d in SIDES:
            for i, y in enumerate(np.arange(Y(705), -6, 9.4)):
                if Y(G1) - 2 < y < Y(G0) + 2: continue
                h = 34 + 5 * float(h1(i * 3.7 + sd)); sc.add(loft([(0, 4.6, 4.6, sd * (CW() + 6), y, 2), (h, 4.2, 4.2, sd * (CW() + 6), y, 2), (h + 11, .2, .2, sd * (CW() + 6), y, 2)], 9), "wood", f"pal{d}", f"s{i % 3}", False, lambda R, N, P, i=i: dict(add=np.where(h1(np.floor(P[:, 0] / 2) * 3.1 + np.floor(P[:, 2] / 9) * 7.7 + i) > .8, -.12, 0) + (float(h1(i * 5.1)) - .5) * .12), ink=True, line=.4)
            for r in (G0, G1): sc.add(tube([(sd * (CW() + 6), Y(r), 0), (sd * (CW() + 6), Y(r), 48)], 6, 10, bend=False), "bark", f"jamb{d}{r}", "p", True, ink=True, boost=.06); skull1(sc, Real(sd * (CW() + 6)), r, 1.2, 0, 47, f"jamb{d}{r}")
        side_leaves(sc, "stakes", 30)
    pal = dict(r="ff5a34", o="a81c14", k="0b090d")
    for c, r in rep([(-150)]) and [(x, y) for k in rep([0]) for x, y in ((k - 118, 9), (k + 40, 14), (k + 146, 6), (k - 34, 5))]: sc.stamps.append((["rr...rr", "or...ro"], c, F.foot - 90 + r if F.k == 1 else 1 + r // 5, pal))
    for x in [x for x in rep([-96, 0, 96]) if x or not F.ways]: sc.add(tube([(x - 8, -5, H(46)), (x, -7, H(46) - 10), (x + 8, -5, H(46))], 1, 6), "iron", f"hk{x}", "r", ink=True); skull1(sc, x, 95, 1.25, 0, H(46), f"hk{x}s")
    def pit(q):
        e = np.hypot(q.c / (166 + F.dx + 14 * np.sin(q.r / 30)), (q.r - F.mid - 10) / (F.low - F.mid - 26)) + (n2(q.x / 24, q.y / 24, 3) - .5) * .16; on = e < 1; q.sand = on; over(q, (e >= 1) & (e < 1.05), None, -.14); v = n2(q.x / 30, q.y / 20, 5); over(q, on, "sand", np.where(v > .60, .04, np.where(v < .38, -.10, -.03)) + (bay(q.c, q.r) - .5) * .09, 0); q.lp = np.where(on[:, None], np.column_stack([q.x, q.y, 0 * q.x]), q.lp); over(q, on & (h1(q.c * 3.1 + q.r * 7.7) > .955), None, -.12, 1); over(q, (e >= 1) & (e < 1.16) & (h1(np.floor(q.c / 2) * 5.1 + np.floor(q.r / 2) * 3.7) > .75), "sand", -.10, 0); q.lp = q.lp + np.where(on, (bay(q.c, q.r) - .5) * 26, 0)[:, None] * np.array([1, 1, 0]); rake = on & (np.abs(np.mod(e * 26, 1) - .5) < .05) & (v < .5) & (e > .55); over(q, rake, None, -.10, 1)
    def gore(q):
        for c, r, s in ((-48, 268, 20), (62, 414, 25), (-84, 498, 14)): d = np.hypot(q.c - C(c, r), (q.r - M(r)) * 1.5) + (n2(q.x / 7, q.y / 7, 8) - .5) * s * 1.5; over(q, d < s * .8, "blood", np.where(d < s * .35, -.02, .06), 0)
    Ground(sc, "basalt")(slabs(38, 48, seed=5, rough=.08, crack=.3), pit, gore, speck(.012, -.12), shade()).done()
    for c, r in ((-160, 128), (160, 128)) if F.ways else ((-172, 128), (172, 128)): bowl(sc, at(c, r), 1.15, "redfire", .62, 66, True, ph=c)
    for c, r in ((-162, 404), (162, 404)) if F.ways else ((-180, 388), (180, 388)): bowl(sc, at(c, r), .95, "redfire", .20, 60, True, ph=c)
    for i, (c, r, z) in enumerate(((160, 560, 0), (172, 562, 0), (182, 556, 0), (166, 552, 8), (177, 554, 8), (171, 548, 15))): skull1(sc, c - 16 * F.ways, r, 1.1, (i * 37) % 60 - 30, z, "pile")
    for c, r, a in ((-120, 330, 20), (34, 550, -30), (128, 300, 65)): bone1(sc, c, r, a)
    f = Fig(sc, at(-120, 440, 1), rot("z", 35) @ rot("x", 90), "swd"); f.add(slab([(-2.4, 0), (-2.4, 26), (0, 32), (2.4, 26), (2.4, 0)], 1.4), "steel", "bl", False, boost=-.16); f.add(tube([(-6, 0, 0), (6, 0, 0)], 1.4, 7, bend=False), "brass", "g", boost=-.1); f.add(tube([(0, 0, 0), (0, 0, -9)], 1.2, 7, bend=False), "leather", "h")
    stakes(sc, -F.half - 6, F.half + 12, 690, 52, 8, grp="stakes2", w=5, gap=10.5)
    for c, r, n in aisle((250, 430, 610, 790), 150): post(sc, c, r, 13, 56, "basalt", 12, n)
    for c, r, n in aisle((340, 700), 150, 225): bowl(sc, at(c, r), 1.3, "redfire", .6, 66, True, ph=n)


def greenfield(sc):
    """the muster ground: a timber stockade, trodden grass"""
    key(sc, .21, .48); sky(sc, moon=(-140, 18, 12), hill=(30, 40)); grove(sc, spread(27), 50, lambda c, r, i: pine(sc, at(c, r), 3.0 + i % 4 * .3, 10 + i))
    stakes(sc, -F.half - 10, F.half + 12, 88, max(H(58), 40), 3, w=5, gap=10); sc.add(box(-F.half - 20, F.half + 20, -4, 2, H(34), H(34) + 5), "wood", "rail", "rail", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.05)
    for q in (-1, 1): sc.add(box(q * 35 - 5, q * 35 + 5, -8, 4, 0, H(92)), "wood", "gate", f"p{q}", False, planks(20, "x", "z", 7, 1, "wood", 60, False), ink=True, boost=.02)
    sc.add(box(-46, 46, -10, 5, H(86) - 8, H(86)), "wood", "gate", "lint", False, planks(20, "z", "x", 4, CE, "wood", 70), ink=True, boost=.08); sc.add(box(-30, 30, -4, 1, 0, H(70)), "wood2", "gate", "leaf", False, planks(10, "x", "z", 4, 1, "wood2", 90), ink=True, boost=.04); [sc.add(box(-30, 30, -5.4, -4, z, z + 5), "iron", "gate", f"st{z}", False, ink=True, line=.5, boost=.04) for z in (H(14), H(52))]; sc.add(box(-1, 1, -5, -4, 0, H(70)), "hole", "gate", "split", False)
    for i, x in enumerate(rep([-92, 92])): hang(sc, x - 13, x + 13, -6, H(26), H(84), "navy" if x < 0 else "scarlet", f"ban{x}", tail=9, seed=i)
    for x in rep([-56, 56]): wtorch(sc, x, 56, .36, 48, 1)
    Ground(sc, "turf")(blotch(60, .56, .09, 2), blotch(38, .60, -.09, 6), blotch(34, .56, -.05, 12, "track2", where=lambda q: np.hypot(q.c / 1.0, (q.r - F.mid) / 1.9) < 104 + 30 * n2(q.x / 30, q.y / 30, 7)), trail([(0, 60), (6, 180), (-4, 300)], 17, "track2", -.03), tufts(.85, 3, hi=.17, where=lambda q: q.m == MI["turf"]), pebbles(.3), art([[".w.", "wyw", ".w."]], 58, 44, .30, 9, {"w": ("linen", -.10), "y": ("gold", .05)}, lambda q: (np.abs(q.c) > 96) & (q.m == MI["turf"])), speck(.02, -.13), soft(), shade(.08, .08)).done()
    from kwide_bits import bale, barrel_, rack
    bale(sc, *at(-160, 124), 12, "b1", 13, 11); bale(sc, *at(-172, 140), -20, "b2", 13, 11); barrel_(sc, 158, 120, "k1"); barrel_(sc, 178, 128, "k2"); rack(sc, 122, 112)
    for i, (c, r, w) in enumerate(((-178, 330, 7), (180, 420, 8), (-170, 520, 6), (150, 250, 5))): boulder(sc, c, r, w, i, "peak")
    c = -F.half - 10
    while c < F.half + 40: sc.add(tube([at(c, 660), at(c, 660, 30)], 3.2, 8, bend=False), "wood", "rfence", f"p{c}", False, ink=True); sc.add(tube([at(c, 660, 20), at(c + 48, 660, 22)], 2.2, 7, bend=False), "wood", "rfence", f"r{c}", False, ink=True, boost=.05); sc.add(tube([at(c, 660, 10), at(c + 48, 660, 9)], 2.2, 7, bend=False), "wood", "rfence", f"q{c}", False, ink=True, boost=.02); c += 48
    for c, r, n in more(66, .8, 5, row=.8): e = float(h1(n * 5.7)) + (abs(c) - 212 - F.dx) / 900; (pine(sc, at(c, r), 3.0 + n % 4 * .2, n) if e > .55 else boulder(sc, c, r, 8, n, "peak") if e > .22 else bale(sc, *at(c, r), n * 40, f"bb{n}", 13, 11))


def colosseum(sc):
    """the great ring at dusk: worn sandstone round a sun of tile"""
    key(sc, .20, .46); HX = rep([-130, 0, 130]); wall(sc, [(x, 25 if x % 390 == 0 else 20, 0, 34) for x in HX], 13, 27, 5, "sandst", z1=78 if F.k == 1 else 48)
    for x in HX: h = 25 if x % 390 == 0 else 20; back(sc, x - 40, x + 40, 0, 74 if F.k == 1 else 46, y=14); bars(sc, x, h, 34 + h, 5, cross=(18, 38))
    sc.add(box(-F.half - 40, F.half + 40, -6, 20, 76 if F.k == 1 else 46, 84 if F.k == 1 else 52), "sandst", "coping", "c", False, bricks(20, 30, seed=3, mat="sandst"), ink=True, boost=.10)
    def crowd(R, N, P):
        c, r = np.floor(P[:, 0]), np.floor(P[:, 2] * CE + P[:, 1] * SE); j = np.floor(r / 9); u = c + j * 4 + np.floor(h1(j) * 5); i = np.floor(u / 8); lx, ly = u - i * 8 - 3.5, r - j * 9; t = h1(i * 3.3 + j * 7.1); head = (np.hypot(lx, ly - 5.5) < 2.3) & (t > .12); bod = (np.abs(lx) < 3.2 - (ly > 2.5)) & (ly < 4) & (t > .12); k = np.floor(h1(i * 5.1 + j * 2.7) * 5).astype(int); return dict(mat=np.where(head, MI["leather"], np.where(bod, np.array([MI[z] for z in ("navy", "scarlet", "cloak", "linen", "cloak2")])[k], MI["hole"])), add=np.where(head, -.02, np.where(bod, -.16 - .12 * (k == 3), -.3)))
    w = F.half + 40; sc.add(([(-w, 14, 80 if F.k == 1 else 50), (w, 14, 80 if F.k == 1 else 50), (w, 110, 170), (-w, 110, 170)], [(0, 1, 2), (0, 2, 3)]), "hole", "stands", "crowd", False, crowd, cast=False)
    for i, x in enumerate(rep([-65, 65])): hang(sc, x - 15, x + 15, -4, H(22), H(76), "scarlet" if i % 2 else "navy", f"ban{x}", tail=10, seed=i, paint=lambda fn: fn)
    for x in rep([-98, 98]): wtorch(sc, x, 56, .8, 54, 1)
    def sun(q, d, a):
        over(q, d < 102, None, -.08); over(q, (d >= 92) & (d < 100), "brickr", .10, .3); over(q, ((d >= 100) & (d < 102)) | ((d >= 90) & (d < 92)), "mortar", 0, 0); k = np.mod(a * 6 / math.pi, 1); ray = (d > 36) & (d < 88 - np.abs(k - .5) * 88); over(q, ray, "gold", np.where(k < .5, .10, -.06), .2); over(q, (d >= 34) & (d < 37), "mortar", 0, 0); over(q, d < 34, "gold", .02, .3); over(q, (d > 24) & (d < 27), "ochre", .05, 0)
        j = ((np.mod(d, 9) < 1) | (np.mod(a * 24 / math.pi, 1) < .07)) & (d < 90) & (d > 8); q.a = np.where(j, q.a - .13, q.a)
    Ground(sc, "sandst")(slabs(48, 60, seed=6, rough=.08, crack=.22), blotch(50, .62, -.08, 4), blotch(30, .62, .0, 9, "sand"), ell(sun), speck(.02, -.12), pebbles(.15, mat="sandst"), shade()).done()
    for c, r, b in ((-176, 140, 20), (176, 140, 26), (-174, 648, 40), (174, 648, 30)): column(sc, c, r, 12, b, "sandst", 7 + c, True)
    rubble(sc, 148, 152, 5, 5, "sandst"); rubble(sc, -140, 656, 5, 8, "sandst"); rubble(sc, 176, 420, 4, 11, "sandst")
    for c, r, n in aisle((250, 420, 590, 760, 930), 132): column(sc, c, r, 14, 26 + 66 * float(h1(n * 1.7)), "sandst", n, True)
    for c, r, n in aisle((335, 675), 264, 216): bowl(sc, at(c, r), 1.3, "flame", .42, 60, ph=n)


def glade(sc):
    """old trees round a ring of mossed stones, blue-green caps for light"""
    key(sc, .18, .42); LEAFY(sc, "mossy", dark=.04)
    for i, x in enumerate(rep([-150, -52, 56, 156])): trunk(sc, x, 74 + (i * 7) % 12, 24 + (i * 5) % 9, 170, 3 + i, "bark", 6, 2.3, (i % 3 - 1) * 9)
    def stones(q, d, a):
        k = np.floor(a * 9 / math.pi); f = np.mod(a * 9 / math.pi, 1); on = (d > 66 + h1(k * 3.3) * 4) & (d < 84 - h1(k * 5.1) * 4) & (f > .10) & (f < .90) & (h1(k * 7.7) > .14); over(q, (d > 62) & (d < 88), None, -.08); over(q, on, "granite", np.where(h1(k * 2.2) > .5, .10, .0) + np.where(n2(q.x / 6, q.y / 6, 4) > .6, -.07, 0), 0); over(q, on & (n2(q.x / 8, q.y / 8, 9) > .55), "moss", .02, 0)
    Ground(sc, "mossy")(blotch(50, .57, .09, 2), blotch(34, .60, -.10, 6), ell(stones), tufts(.75, 3, hi=.17, where=lambda q: q.m != MI["granite"]), art([["f..f", ".ff.", "f..f"], ["l.", ".l"]], 40, 26, .4, 5, {"f": ("fern", .10), "l": ("ochre", -.06)}), speck(.02, -.13), aura([(-168, 186), (174, 260), (-178, 430), (168, 482), (-164, 600), (-8, 108), (106, 112)], "g_teal", 48, lambda q: q.m == MI["mossy"]), soft(), shade()).done()
    for i, (c, r, s) in enumerate(((-168, 176, 1.5), (-150, 190, .9), (174, 250, 1.4), (-178, 420, 1.3), (168, 470, 1.6), (184, 486, .9), (-164, 590, 1.4), (-8, 104, 1.0), (106, 108, 1.2))): toad(sc, c, r, s, i, "tealcap", .42, (i % 3 - 1) * .5, 34)
    def root(pts, w): sc.add(tube([at(c, r, z) for c, r, z in pts], lambda t: w * (1 - .7 * t), 9), "bark", f"root{pts[0][0]}{pts[0][1]}", "r", True, ink=True)
    root([(-215, 300, 8), (-178, 312, 8), (-150, 300, 3), (-128, 318, -2)], 8); root([(215, 372, 8), (180, 360, 7), (152, 376, 2), (134, 366, -2)], 7); root([(-215, 640, 14), (-120, 650, 12), (-40, 640, 6), (20, 658, -2)], 11); root([(215, 646, 14), (130, 640, 12), (70, 654, 4), (40, 648, -2)], 10)
    for c, r, n in more(66, .9, 5, row=.8): (oak(sc, c, r, n, "mossy", 13) if n % 3 == 0 else toad(sc, c, r, 1.8, n, "tealcap", .35, 0, 40) if n % 3 == 1 else bush(sc, at(c, r), 2.8, n))


def sanctum(sc):
    """an archmage's hall: obsidian, a summoning circle left burning low"""
    key(sc, .18, .40); HX = rep([-118, 0, 118]); wall(sc, [(x, 27, 0, 46) for x in HX], 14, 28, 6, "obsid", rough=.8)
    for x in HX:
        back(sc, x - 34, x + 34, 0, 84 if F.k == 1 else 56, "hole", 14)
        if x % 390 == 0: post(sc, x, 86, 13, 12, "obsid", 40, 3, name=f"alt{x}"); crystal(sc, x, 86, 1.15 if F.k == 1 else .72, 5, "arcane", 17, .8, 60)
        else:
            for k, z in enumerate((2, 25, 48) if F.k == 1 else (2, 26)):
                sc.add(box(x - 26, x + 26, 2, 13, z - 2, z), "wood", f"shelf{x}", f"s{k}", False, ink=True, boost=.05)
                if k < 2 or True: books(sc, x - (23 if k < 2 else 16), 7, z, 9 if k < 2 else 6, 3 + k + abs(int(x)))
    for i, x in enumerate(rep([-59, 59])): candles(sc, x, 94, (12, 20, 15), "arcane", .55, 44, False); hang(sc, x - 12, x + 12, -3, H(46), H(100) + 12 * (F.k == 1), "clothi", f"ban{x}", tail=8, seed=i)
    def circle(q, d, a):
        dx, dy = q.x, q.y - Y(334); L = lambda on, t=-.10: over(q, on, "arcane", t, 0); sq = lambda t, s: np.abs(np.maximum(np.abs(dx * math.cos(t) + dy * math.sin(t)), np.abs(-dx * math.sin(t) + dy * math.cos(t))) - s); over(q, d < 104, None, -.07); L(np.abs(d - 101) < 1.6); L(np.abs(d - 80) < 1.3, -.2); L((sq(.0, 56) < 1.4) & (d < 81), -.2); L((sq(math.pi / 4, 56) < 1.4) & (d < 81), -.2); L(np.abs(d - 28) < 1.4)
        k = np.floor(a * 12 / math.pi); f = np.mod(a * 12 / math.pi, 1); t = (d - 84) / 13; g = (d > 85) & (d < 96) & (f > .25) & (f < .75) & ((np.abs(f - .5) < .06) | (np.abs(t - h1(k * 3.3)) < .10) | ((np.abs(f - .3) < .05) & (h1(k * 5.1) > .5)) | ((np.abs(f - .7) < .05) & (h1(k * 7.1) > .5))); L(g, .06); L((d < 14) & (np.abs(np.abs(dx) + np.abs(dy) - 11) < 1.6), .10); L(d < 3, .3)
    Ground(sc, "obsid")(slabs(50, 58, seed=7, rough=.08, merge=2, crack=.14, bevel=.07), speck(.006, .22), blotch(44, .64, -.08, 3), aura([(c, r) for c in (-174, 174) for r in (168, 520)] + [(c, r) for c, r, n in aisle((350, 706), 150, 225)], "g_violet", 30, lambda q: q.m == MI["obsid"]), ell(circle), shade()).done()
    sc.lamp(at(0, 334, 26), .30, 80, False, False)
    def floaty(c, r, h=11): p = at(c, r); sc.add(move(loft([(0, .3, .3, 0, 0, 2), (11, 5.4, 5.4, 0, 0, 2), (26, .3, .3, 0, 0, 2)], 6), p[0], p[1], h, R=rot("z", 20)), "shard", f"fl{c:.0f}_{float(r):.0f}", "c", False, ink=True, boost=.05); sc.lamp((p[0], p[1] - 14, h + 8), .45, 34, False, False)
    for c, r in ((-174, 168), (174, 168), (-176, 520), (176, 520)): floaty(c, r)
    for q in (-1, 1): post(sc, q * 150, 650, 15, 26, "obsid", 40, q + 5); crystal(sc, q * 150, 650, .8, 9 + q, "arcane", 31, .5, 44)
    from grubb import tome; tome(sc, -40, 648, 1); tome(sc, 34, 654, 2); tome(sc, -168, 330, 3); tome(sc, 170, 372, 4)
    for c, r, n in aisle((262, 440, 618, 796), 150): post(sc, c, r, 14, 66, "obsid", 14, n)
    for c, r, n in aisle((350, 706), 150, 225): floaty(c, r, 16)


def emberdeep(sc):
    """bare rock split by fire"""
    key(sc, .17, .38); rk = lambda R, N, P: (lambda q: dict(add=np.where(q < .30, -.16, np.where(q > .74, .10, 0))))(h1(np.floor(P[:, 0] / 9 + np.floor(P[:, 2] / 13) * .5) * 3.1 + np.floor(P[:, 2] / 13) * 7.7)); w = F.half + 50; V, Fc = [], []; nx, nz = int(w * 2 / 13), 13
    for i in range(nx + 1):
        for j in range(nz + 1): V.append((-w + i * 13, 6 - 16 * float(n2(np.array([i * .55]), np.array([j * .5]), 3)[0]) + j * 1.2 - (j == 0) * 3, j * 13))
    for i in range(nx):
        for j in range(nz): a, b = i * (nz + 1) + j, (i + 1) * (nz + 1) + j; Fc += [(a, b, b + 1), (a, b + 1, a + 1)]
    sc.add((V, Fc), "basalt", "cliff", "rock", False, rk, ink=True)
    for x in rep([-104, 88]): sc.add(tube([(x, -7, 150), (x + 3, -9, 90), (x - 2, -11, 40), (x, -16, 2)], lambda t: 8 + 4 * t, 12), "lava", f"fallL{x}", "f", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 3, P[:, 2] / 17, 4) > .58, .20, np.where(n2(P[:, 0] / 3, P[:, 2] / 17, 4) < .38, -.2, 0))), ink=True, cast=False, line=9); sc.lamp((x, -40, 34), 1.0, 60, True, False)
    seams = lambda q: ((np.abs(q.c) > 96 + F.dx + 60 * n2(q.x / 40, q.y / 40, 2)) | (q.r < F.foot + 46) | (q.r > F.low - 20))
    def hot(q): on = (q.e < 2.3) & seams(q) & (n2(q.x / 26, q.y / 26, 6) > .44); near = (q.e < 5) & seams(q) & (n2(q.x / 26, q.y / 26, 6) > .44) & ~on; over(q, near, "brickr", .08, .4); over(q, on, "lava", np.where(q.e < 1.1, .16, -.14), 0)
    Ground(sc, "basalt")(crazy(58, 62, 4, .09, w=2.2), hot, blotch(40, .64, -.09, 3), pool(-104, 100, 36, 9, "lava", 3, deep=2.4), pool(88, 100, 34, 9, "lava", 5, deep=2.4), pool(-186, 604, 34, 17, "lava", 4, deep=2.4), pool(190, 420, 24, 14, "lava", 6, deep=2.4), pool(150, 668, 52, 14, "lava", 7, deep=2.4), speck(.02, -.12), pebbles(.3), shade(.06, .06)).done()
    for c, r, i in ((-170, 584, .6), (182, 410, .6), (150, 640, .6), (-140, 230, .3), (150, 250, .3)): sc.lamp(at(c, r, 16), i, 36, True, False)
    for i, (c, r, w_) in enumerate(((-176, 236, 10), (-160, 246, 6), (180, 210, 9), (178, 556, 11), (-184, 470, 9), (-60, 652, 13), (-30, 660, 9), (60, 662, 10))): boulder(sc, c, r, w_, i + 3, "basalt")
    for x in rep([-4]): links(sc, (x - 60, -14, 118), (x + 60, -14, 118), 4.2, 1.4, "iron", f"hc{x}", .02, 26)
    for c, r, n in more(92, .7, 5, row=.8): boulder(sc, c, r, 12 + 12 * float(h1(n)), n, "basalt", 1.1); n % 5 == 0 and sc.lamp((c, Y(r) - 30, 14), .3, 34, True, False)


def frostveil(sc):
    """a dead king's hall under ice, his guard still in it"""
    key(sc, .22, .46); W_ = rep([-126, -63, 63, 126]); wall(sc, [(x, 9, 20, 66) for x in W_], 15, 29, 6, "ice", rough=.8)
    for x in W_: back(sc, x - 12, x + 12, 10, 84, "deepice", 9, lambda R, N, P: dict(add=np.full(len(R), -.30)))
    for i, x in enumerate(spread(7)):
        L = 5 + 17 * float(h1(i * 3.7)); L = L if F.k == 1 else L * .6; sc.add(lathe(x, -4, H(104) - L, [(.1, 0), (2.4, L)], 6), "ice", "icicle", f"i{i % 2}", False, ink=True, boost=.18, line=.3)
    sc.add(box(-F.half - 40, F.half + 40, -8, 4, H(104), H(104) + 8), "snow", "cap", "cap", False, ink=True, boost=.08)
    gt = "gatei"; sc.add(box(-30, 30, -7, 0, 0, H(84)), "deepice", gt, "f", False, lambda R, N, P: dict(mat=np.where((np.abs(P[:, 0]) < 22) & (P[:, 2] < H(84) - 10), MI["deepice"], MI["ice"]), add=np.where((np.abs(P[:, 0]) < 22) & (P[:, 2] < H(84) - 10), np.where((np.abs(P[:, 0]) < 1) | (np.mod(P[:, 2], 25) < 1.6), -.24, -.05 + np.where(n2(P[:, 0] / 6 + P[:, 2] / 14, P[:, 2] / 9, 3) > .62, .2, 0)), .08)), ink=True)
    def frozen(q):
        for c, r, t in ((-84, 226, .3), (92, 300, -.4), (-58, 470, -.2), (104, 520, .5)):
            u, v = q.c - C(c, r), (q.r - M(r)) / SE; x, y = u * math.cos(t) + v * math.sin(t), -u * math.sin(t) + v * math.cos(t); on = (np.hypot(x, y + 36) < 8) | ((np.abs(x) < 12 - np.abs(y + 8) * .16) & (np.abs(y + 8) < 20)) | ((np.abs(np.abs(x) - 5.5) < 4) & (y > 8) & (y < 42)) | ((np.abs(x - 19) < 1.8) & (np.abs(y) < 34)) | ((np.abs(x - 19) < 7) & (np.abs(y - 10) < 1.8)); over(q, on, "deepice", np.where(bay(q.c, q.r) > .55, -.10, -.20), 0)
    fiss = lambda q: q
    def drift(q): e = np.minimum(F.half - np.abs(q.c), np.minimum((q.r - F.foot) * 1.5, (F.rows - q.r) * 1.2)) - 34 * n2(q.x / 34, q.y / 34, 5) ; on = e < 2; over(q, (e >= 2) & (e < 4), None, -.10); over(q, on, "snow", np.where(e > -1, -.16, np.where(n2(q.x / 22, q.y / 14, 8) > .55, .0, -.10)), 0)
    Ground(sc, "ice", -.14)(blotch(60, .58, .07, 2), blotch(40, .62, -.09, 6), frozen, rifts(92, 84, .24, 4), rifts(47, 40, .13, 9, .6, .56, .0), art([["....x", "..xx.", "xx..."], ["...x", ".xx.", "x..."]], 46, 30, .5, 5, {"x": (None, .16)}), drift, speck(.012, .20), soft(), shade(.0, .0)).done()
    for c, r, s, i in ((-176, 190, .75, 3), (180, 366, .7, 4), (-182, 420, .65, 5), (176, 590, .8, 6), (-150, 652, 1.2, 7), (120, 658, 1.1, 8), (10, 666, .9, 9)): crystal(sc, c, r, s, i, "glassb")
    for x in rep([-95, 95]): bowl(sc, at(x, 104), 1.05 if F.k == 1 else .9, "bluefire", .5, 60, False, ph=x)
    for c, r, n in aisle((262, 452, 642, 832), 140): column(sc, c, r, 13, 30 + 60 * float(h1(n * 1.7)), "ice", n, True)
    for c, r, n in more(90, .6, 5, row=.9, c0=300): min(abs(abs(c) - x) for x in (262 + F.dx, 452 + F.dx, 642 + F.dx, 832 + F.dx)) > 34 and crystal(sc, c, r, 1.1 + .4 * float(h1(n)), n, "glassb")


def mire(sc):
    """black water, drowned trees, a ring of stones nobody visits"""
    key(sc, .17, .40); sky(sc, moon=(60, 22, 13), hill=(56, 70), crag="bog", cloud=1.06)
    for i, x in enumerate(rep([-172, -108, -30, 52, 118, 184])): dead(sc, at(x, 78 + (i * 5) % 14), 3.1 + (i * 7) % 5 * .25, 3 + i * 4)
    PO = [(-126, 214, 44, 16, 3), (116, 172, 40, 13, 4), (138, 398, 46, 18, 5), (-148, 470, 40, 16, 6), (40, 572, 54, 15, 7), (-60, 112, 60, 9, 8), (-150, 668, 60, 14, 9), (170, 610, 34, 14, 10)]
    more_ = [(c, r, 60, 22, n) for c, r, n in more(150, .8, 8, row=.6)]
    Ground(sc, "mud")(blotch(50, .57, .08, 2), blotch(36, .60, -.10, 6), *[pool(c, r, a, b, "bog", s, -.16, 1.0, 1.7) for c, r, a, b, s in PO + more_], tufts(.6, 3, hi=.17, where=lambda q: q.m == MI["mud"]), art([["g..", ".gg", "gg."], ["gg", "gg"]], 30, 20, .35, 8, {"g": ("moss", .10)}, lambda q: q.m == MI["bog"]), speck(.03, -.13), aura([(-146, 304), (150, 292), (-40, 512), (170, 524), (4, 120)], "g_green", 42, lambda q: q.m == MI["mud"]), soft(), shade()).done()
    def reeds(c, r, sd):
        for k in range(7):
            u, v = (float(h1(sd * 3.1 + k * 7.7 + j)) - .5 for j in range(2)); p = at(c, r) + [u * 26, v * 10, 0]; h = 17 + 13 * float(h1(sd + k * 5.1)); sc.add(tube([p, p + [u * 3, 0, h * .6], p + [u * 9, 0, h]], lambda t: 1.0 - .5 * t, 5), "thorn", f"reed{c:.0f}_{float(r):.0f}", f"r{k % 2}", False, ink=True, boost=.05, line=.3)
            if k % 2: sc.add(tube([p + [u * 7, 0, h * .84], p + [u * 10, 0, h * 1.1]], 1.7, 6, bend=False), "leather", f"reed{c:.0f}_{float(r):.0f}", "cat", True, ink=True, boost=.08)
    for i, (c, r) in enumerate(((-166, 206), (156, 166), (178, 392), (-184, 460), (-178, 480), (172, 600), (-60, 654), (30, 660), (116, 656), (-130, 660))): reeds(c, r, i)
    for i in range(9):                                                                     # the ring, half sunk: low enough to fight across
        a = 2 * math.pi * (i + .3) / 9; c, r = 92 * math.cos(a), F.mid - 92 * math.sin(a) * SE; h = 9 + 7 * float(h1(i * 3.7)) if i != 2 else 24; sc.add(move(loft([(-2, 8, 5, 0, 0, 3), (h * .7, 7, 4.6, 0, 0, 3), (h, 4.4, 3.4, 1, 0, 2.6)], 12), *at(c, Real(r)), R=rot("y", (float(h1(i * 5.1)) - .5) * 26)), "granite", f"ring{i}", "s", False, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 5, P[:, 2] / 5, 3) > .6, -.10, 0), mat=np.where(n2(P[:, 0] / 6, P[:, 2] / 5, 7) > .60, MI["moss"], MI["granite"])), ink=True, boost=-.10)
    def wisp(c, r, h=26): p = at(c, r, h); sc.add(ball(*p, 4.0, 4.0, 5.6), "ghostfire", f"wisp{c:.0f}", "flame", True, lambda R, N, P: dict(add=np.clip(.36 - np.hypot(P[:, 0] - p[0], P[:, 2] - p[2] + 1) * .13, -.3, .34)), ink=False, cast=False); sc.lamp((p[0], p[1] - 6, 14), .46, 34, False, False)
    for c, r in ((-146, 300), (150, 288), (-40, 508), (170, 520), (4, 116)): wisp(c, r)
    for c, r, n in more(70, .8, 5, row=.8): (dead(sc, at(c, r), 3.2, n) if n % 2 else reeds(c, r, n))


def fey_court(sc):
    """twilight under the great caps, the fairy ring waiting"""
    key(sc, .20, .42); LEAFY(sc, "fey", dark=.06); cap = ("pinkcap", "tealcap", "dusk")
    for i, x in enumerate(rep([-156, -70, 66, 150])): toad(sc, x, 84 + (i * 5) % 9, 3.6 + (i * 3) % 4 * .35, i, cap[i % 3], .32, (i % 3 - 1) * .6, 62)
    for i, x in enumerate(rep([-112, -20, 24, 110])): toad(sc, x, 97, 1.5 + i % 3 * .2, 20 + i, cap[(i + 1) % 3], .18, 0, 34)
    def ringg(q, d, a): over(q, d < 86, "ringgrass", np.where(n2(q.x / 18, q.y / 18, 5) > .56, .06, -.05), 0); over(q, (d > 84) & (d < 90), None, -.12)
    Ground(sc, "fey")(blotch(50, .57, .08, 2), blotch(34, .60, -.09, 6), ell(ringg), tufts(.8, 3, hi=.16), tufts(.9, 8, 13, 9, hi=.20, where=lambda q: q.m == MI["ringgrass"]), art([[".p.", "ppp", ".p."], ["p.", ".p"], [".t.", "tyt", ".t."]], 38, 28, .42, 7, {"p": ("pinkcap", .02), "t": ("tealcap", .08), "y": ("gold", .1)}), speck(.02, -.12), speck(.004, .3, 1, 9), soft(), shade()).done()
    for i in range(20): a = 2 * math.pi * i / 20; toad(sc, 88 * math.cos(a), Real(F.mid - 88 * math.sin(a) * SE), .42 + .16 * float(h1(i * 3.3)), 50 + i, "linen", 0)
    def bell(c, r, s, m):
        p = at(c, r); g = f"bell{c:.0f}_{float(r):.0f}"; sc.add(tube([p, p + [2 * s, 0, 14 * s], p + [9 * s, 0, 22 * s], p + [14 * s, 0, 19 * s]], 1.0 * s, 6), "thorn", g, "st", True, ink=True, boost=.1); sc.add(lathe(p[0] + 14 * s, p[1], 8 * s, [(5.6 * s, 0), (4.6 * s, 3 * s), (3.4 * s, 8 * s), (.4, 11 * s)], 12), m, g, "b", True, ink=True, boost=.06); [sc.add(tube([p, p + [q * 5 * s, 0, 5 * s], p + [q * 11 * s, 0, 3 * s]], lambda t: 1.8 * s * (1 - t) + .2, 6), "feygrass", g, f"l{q}", True, ink=True, boost=.1) for q in (-1, 1)]
    for c, r, s, m in ((-184, 196, 1.1, "tealcap"), (164, 236, 1.0, "pinkcap"), (-182, 404, 1.0, "pinkcap"), (166, 452, 1.1, "tealcap"), (-184, 590, 1.1, "dusk")): bell(c, r, s, m)
    for i, (c, r, s) in enumerate(((-172, 662, 2.5), (-110, 668, 1.7), (30, 672, 1.6), (150, 666, 2.6), (90, 670, 1.5))): toad(sc, c, r, s, 80 + i, cap[i % 3], .35, 0, 44)
    for c, r, n in more(86, .95, 5, row=.8): (toad(sc, c, r, 2.6 + n % 3 * .6, n, cap[n % 3], .4, 0, 54) if n % 3 else bell(c, r, 1.5, cap[n % 2]))


def crystal_hollow(sc):
    """inside the geode"""
    key(sc, .17, .38); w = F.half + 50; V, Fc = [], []; nx, nz = int(w * 2 / 15), 12
    for i in range(nx + 1):
        for j in range(nz + 1): V.append((-w + i * 15 + (j % 2) * 5, 8 - 20 * float(n2(np.array([i * .6]), np.array([j * .55]), 8)[0]) + j * 1.2, j * 14))
    for i in range(nx):
        for j in range(nz): a, b = i * (nz + 1) + j, (i + 1) * (nz + 1) + j; Fc += [(a, b, b + 1), (a, b + 1, a + 1)]
    sc.add((V, Fc), "amethyst", "cliff", "rock", False, lambda R, N, P: dict(add=np.where(h1(np.floor(P[:, 0] / 4) * 3.1 + np.floor(P[:, 2] / 4) * 7.7) > .93, .14, -.06)), ink=True)
    for i, x in enumerate(rep([-164, -96, -28, 44, 112, 176])): crystal(sc, x, 92 - i % 2 * 5, 1.35 + (i * 3) % 4 * .22, 3 + i, "shard" if i % 3 else "arcane", 0, .42, 56)
    for i, x in enumerate(rep([-130, 4, 82])): crystal(sc, x, 60, 1.0, 13 + i, "shard", 46)
    Ground(sc, "amethyst")(crazy(74, 70, 6, .08, w=1.0, bevel=.09), blotch(44, .62, -.09, 3), pool(66, 456, 62, 21, "rune", 5, -.16, .9, 1.2), pool(-120, 300, 34, 12, "rune", 7, -.16, .9, 1.2), art([["..x.", ".xm.", "xmo.", ".o.."], [".x", "xo"]], 36, 26, .34, 5, {"x": ("shard", .02), "m": ("shard", -.14), "o": (None, -.16)}), speck(.006, .3, 1), speck(.02, -.12), shade()).done()
    for i, (c, r, s) in enumerate(((-176, 176, .7), (178, 226, .75), (-180, 420, .65), (180, 392, .6), (-172, 576, .8), (178, 560, .7))): crystal(sc, c, r, s, 30 + i, "shard", 0, .42, 38)
    for i, x in enumerate(spread(39)): q = float(h1(i * 3.3)); (crystal(sc, x, 668, .8 + q * .6, 60 + i, "shard" if i % 4 else "arcane", 0, .3, 40) if i % 2 else sc.add(lathe(*at(x, 664)[:2], -2, [(13, 0), (8, 9), (4, 26), (.2, 36 + 10 * q)], 10), "amethyst", f"stal{i}", "s", False, ink=True))
    for c, r, n in more(88, .8, 5, row=.8): (crystal(sc, c, r, 1.3 + .5 * float(h1(n)), n, "shard", 0, .4, 50) if n % 2 else boulder(sc, c, r, 20, n, "amethyst", 1.2))


ALL = {k: v for k, v in list(globals().items()) if callable(v) and getattr(v, "__module__", "") == __name__}
if __name__ == "__main__": run(ALL)
