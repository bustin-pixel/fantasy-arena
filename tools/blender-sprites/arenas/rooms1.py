"""Other rooms of the first four dungeons: <dungeon>2, 3 and 4 (4 is where its boss waits). Always drawn with their ways out."""
from props import *
import arenas
from arenas import oak, LEAFY, mossy
QM = lambda m: (lambda q: q.m == MI[m])


# ================================================================== The Depths
def depths2(sc):
    """the cistern: water runs off under iron grating"""
    key(sc, .18, .40); HX = rep([-128, 128]); stone_room(sc, "stone", holes=[(x, 19, 30, 44) for x in HX], seed=9)
    for x in HX:
        back(sc, x - 32, x + 32, 10, 95, y=16); sc.add(tube([(x, 8, H(35)), (x, -7, H(33)), (x, -13, H(17)), (x, -15, 0)], lambda t: 8 + 2.5 * t, 14), "water", f"spout{x}", "w", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 2.6, P[:, 2] / 19, 4) > .60, .16, np.where(n2(P[:, 0] / 2.6, P[:, 2] / 19, 4) < .38, -.14, 0))), ink=True, cast=False, line=9, boost=-.06); sc.lamp((x, -34, 26), .34, 46, False, False)
        [sc.add(box(x - 19, x + 19, -3, 3, z, z + 2.2), "iron", f"gr{x}", "h", False, ink=True) for z in (H(46), H(58))]
    for i, x in enumerate(rep([-64, 64])): wtorch(sc, x, 64, .95, 64, i * 2)
    def canal(q):
        for c in [133 + F.dx] + [c + F.dx for c in (300, 480, 660) if F.half > 230]:
            a = np.abs(np.abs(q.c) - c); br = (q.r > M(304)) & (q.r < M(368)); on = (a < 15) & ~br & (q.r > F.foot + 1); over(q, (a < 19) & (q.r > F.foot + 1), "lead", np.where(np.abs(q.c) < c, .06, -.08), 0); v = n2(q.c / 5, q.r / 15, 6); over(q, on, "tarn", tone(np.where(v > .66, 2.6, np.where(v < .4, .8, 1.5))), 0); bar = on & ((np.mod(q.r, 8) < 2) | (a < 1)); over(q, bar, "lead", .02, 0); over(q, on & (np.mod(q.r, 8) == 2), None, -.2, 1); over(q, (a < 19) & br & (np.mod(q.r, 16) < 1), "hole", 0, 0)
    def basin(q, d, a):
        over(q, d < 70, None, -.10); ringstones(q, d, a, 44, 64, 22, "slab", .06); ringstones(q, d, a, 28, 44, 14, "slab", -.04, seed=5); over(q, d < 28, "mossy", -.04, .3); over(q, (d < 28) & (d > 25), "hole", 0, 0); over(q, d < 10, "hole", 0, 0); over(q, (d < 10) & (np.mod(q.x + 2, 5) < 1.6), "lead", .1, 0)
    Ground(sc, "slab")(slabs(17, 30, seed=21, rough=.09, crack=.1), blotch(40, .62, -.09, 14), blotch(26, .60, .0, 12, "mossy", where=lambda q: np.abs(q.c) > 70), speck(.02, -.12), ell(basin), canal, pool(-52, 206, 30, 9, "tarn", 3), pool(60, 470, 34, 10, "tarn", 6), pool(-40, 584, 26, 8, "tarn", 9), shade()).done()
    for c, r in ((-172, 150), (172, 440)): barrel_(sc, C(c, r), r, f"k{c}")
    rubble(sc, 168, 130, 5, 4); rubble(sc, -172, 470, 5, 9); rubble(sc, 40, 652, 6, 14, w=6); rubble(sc, -96, 656, 5, 17, w=6); skull1(sc, -78, 440, 1.0, 20); bone1(sc, 92, 214, 30); bone1(sc, -86, 528, -20)
    for c, r, n in aisle((212, 390, 570, 750), 132): post(sc, c, r, 13, 60, seed=n)
    for c, r, n in more(120, .45, 3): rubble(sc, c, r, 5, n, w=5)


def depths3(sc):
    """the guardroom the keep forgot: two hearths, a worn rug, arms still on the wall"""
    key(sc, .20, .42); HX = rep([-122, 122]); stone_room(sc, "stone", holes=[(x, 24, 0, 20) for x in HX], seed=13, shut="wood", side="wood")
    for x in HX:
        back(sc, x - 30, x + 30, 0, 50, "fire", 12, lambda R, N, P: dict(add=np.clip(.30 - P[:, 2] * .017 / F.k + (n2(P[:, 0] / 5, P[:, 2] / 6, 3) - .5) * .5, -.5, .34))); sc.lamp((x, -26, 20), 1.0, 66, True, False); sc.add(box(x - 33, x + 33, -8, 1, H(50), H(50) + 6), "wood", f"mant{x}", "m", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.06); [boulder(sc, Real(x + k * 9), 96, 4.4, k + 5, "wood", .6) for k in (-1, 0, 1)]
        shield(sc, x, H(76), "scarlet", "linen", f"shd{x}", 1.0 if F.k == 1 else .7)
    for i, x in enumerate(rep([-62, 62])): crossed(sc, x, H(66), f"arms{x}", 1.0 if F.k == 1 else .6)
    for i, x in enumerate(rep([-176, 176])): hang(sc, x - 12, x + 12, -4, H(26), H(92), "scarlet", f"ban{x}", tail=3, rag=9, seed=i)
    def rug(q):
        u, v = np.abs(q.c + .5), np.abs(q.r - F.mid); fr = (n2(q.x / 7, q.y / 7, 5) - .5) * 5; tear = n2(q.x / 17, q.y / 19, 8) > .73; on = (u < 66 + fr * .4) & (v < 96 + fr * .4) & ~tear; over(q, (u < 69) & (v < 99) & ~tear, None, -.12); over(q, on, "rug", np.where(np.mod(q.r, 4) == 0, -.12, -.06), 0); b = on & (((u > 54) & (u < 57)) | ((v > 84) & (v < 87))) & (u < 57) & (v < 87); over(q, b, "gold", .02, 0); k = np.abs(np.mod(q.r - F.mid + 21, 42) - 21) + np.abs(np.mod(q.c + 18, 36) - 18) * 1.1; over(q, on & (u < 50) & (v < 80) & (k > 10) & (k < 13), "gold", -.04, 0); over(q, on & ((u > 62) | (v > 92)) & (np.mod(q.c + q.r, 3) < 1), None, -.2, 1)
    Ground(sc, "cobbles")(crazy(17, 17, 4, .10, w=.9, bevel=.07), blotch(44, .60, -.09, 3), blotch(30, .66, .06, 8), rug, speck(.012, -.14), shade()).done()
    for i, (c, r) in enumerate(((-166, 124), (-146, 128), (-157, 142))): barrel_(sc, C(c, r), r, f"kg{i}")
    rack(sc, 156, 120); crate(sc, 150, 452, 11, 16, 8, sd=3); crate(sc, 168, 474, 9, 13, -14, sd=5); crate(sc, 151, 452, 8, 11, 24, 16, 7); bale(sc, *at(-160, 470), 20, "b1", 13, 11); bale(sc, *at(-150, 556), -30, "b2", 13, 11); barrel_(sc, C(164, 578), 578, "kg9")
    for c, r, w in ((-84, 654, 11), (60, 650, 10), (104, 656, 12)): crate(sc, c, r, w, 15, c % 17 - 8, sd=c)
    skull1(sc, 88, 196, 1.0, 20); bone1(sc, -92, 214, 40); bone1(sc, 96, 560, -30)
    for c, r, n in aisle((250, 440, 630, 820), 132): post(sc, c, r, 13, 64, seed=n)
    for c, r, n in more(84, .7, 6, row=.8): (crate(sc, c, r, 11, 16, n * 37 % 50 - 25, sd=n) if n % 3 == 0 else barrel_(sc, c, r, f"m{n}") if n % 3 == 1 else bale(sc, *at(c, r), n * 40, f"mb{n}", 13, 11))


def depths4(sc):
    """the charnel pit, where the Bloater feeds"""
    key(sc, .16, .37); HX = rep([-124, 124]); stone_room(sc, "stone", holes=[(x, 22, 0, 30) for x in HX], seed=17, glow="g_gild", warm=False)
    for x in HX: back(sc, x - 34, x + 34, 0, 70, "hole", 14); bars(sc, x, 22, 52, 5, 3, (30, 44)); sc.add(ball(x, 4, 0, 20, 14, 13, 1, 20, 9), "slime", f"ooze{x}", "o", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 5, P[:, 2] / 4, 3) > .62, .14, -.10)), ink=True, cast=False); sc.lamp((x, -26, 14), .55, 52, False, False)
    if F.k == 1: [cage(sc, x, 52 - (x > 0) * 9, f"cage{x}") for x in rep([-70, 72])]
    for x in rep([-40, 40]): wtorch(sc, x, 62, .62, 50, 1)
    def well(q, d, a):
        over(q, d < 76, None, -.10); ringstones(q, d, a, 56, 72, 26, "slab", .02); on = d < 56; v = n2(q.x / 15, q.y / 15, 6); over(q, on, "slime", tone(np.where(v > .62, 2.4, np.where(v < .4, .9, 1.7))), 0); b = on & ((np.mod(q.x + 4, 16) < 4.5) | (np.abs(q.y - Y(334)) < 3) | (d > 52)); over(q, b, "lead", -.02, 0); over(q, on & (np.mod(q.x + 4, 16) < 1.2), "lead", .16, 0)
    def smear(q):
        for c, r, s in ((-70, 214, 18), (84, 452, 22), (-60, 548, 16)): d = np.hypot(q.c - C(c, r), (q.r - M(r)) * 1.5) + (n2(q.x / 7, q.y / 7, 8) - .5) * s * 1.5; over(q, d < s * .8, "blood", np.where(d < s * .35, -.02, .05), 0)
    Ground(sc, "slab")(slabs(24, 25, seed=31, rough=.10, crack=.10, merge=.8), blotch(42, .60, -.09, 4), blotch(30, .60, .0, 15, "mossy"), smear, ell(well), pool(-128, 118, 40, 9, "slime", 3), pool(128, 118, 40, 9, "slime", 5), pool(-134, 432, 34, 11, "slime", 7), pool(112, 214, 30, 9, "slime", 8), pool(104, 588, 36, 11, "slime", 9), speck(.02, -.12), aura([(-134, 432), (112, 214), (104, 588), (0, 334)], "g_gild", 62, QM("slab")), shade()).done()
    for c, r, i in ((-134, 432, .3), (112, 214, .3), (104, 588, .3), (0, 334, .42)): sc.lamp(at(c, r, 16), i, 46, False, False)
    def corpse(c, r, a):                                                                    # wrapped and tied
        f = Fig(sc, at(c, r), rot("z", a), f"dead{c}_{r}"); w = lambda R, N, P: dict(add=np.where(np.mod(R[:, 0], 7) < 1.3, -.24, -.10)); f.add(ball(0, 0, 4, 18, 6, 5, 1, 20, 10), "linen", "b", True, w, boost=-.08); f.add(ball(-17, 0, 4.4, 4.6, 4.4, 4.6), "linen", "h", True, w, boost=-.06)
    corpse(-164, 170, 12); corpse(-156, 188, -6); corpse(168, 428, 80); corpse(-160, 552, 30); corpse(150, 262, -14)
    for i, (c, r, z) in enumerate(((160, 132, 0), (172, 134, 0), (166, 128, 8), (-170, 480, 0), (-158, 484, 0))): skull1(sc, c, r, 1.1, i * 37 % 60 - 30, z, f"pile{c > 0}")
    for c, r, a in ((-34, 180, 30), (48, 528, -40), (-96, 262, 70), (92, 330, 10)): bone1(sc, c, r, a)
    rubble(sc, -100, 652, 6, 14, w=6); rubble(sc, 120, 654, 6, 19, w=6); corpse(10, 654, 6)
    for c, r, n in aisle((230, 420, 610, 800), 132): post(sc, c, r, 14, 66, seed=n)
    for c, r, n in more(100, .6, 3): corpse(c, r, n * 47 % 180) if n % 2 else rubble(sc, c, r, 5, n, w=5)


# ================================================================== The Bonefields
CROSS = lambda R, N, P: dict(mat=np.where((np.abs(R[:, 0] - 13) < 1.6) & (R[:, 2] > 10) & (R[:, 2] < 34) | (np.abs(R[:, 2] - 25) < 1.6) & (np.abs(R[:, 0] - 13) < 6), MI["hole"], MI["granite"]), add=(h1(np.floor(R[:, 0] / 3) * 3.3 + np.floor(R[:, 2] / 3) * 7.1) > .86) * -.12 + np.where((R[:, 0] < 2) | (R[:, 2] < 3), .10, -.05))
def bonefields2(sc):
    """inside the barrow: a wall laid of skulls, the old dead in stone along either side"""
    key(sc, .17, .38); NX_ = rep([-116, 116]); stone_room(sc, "bone", hw=26, sp=44, holes=[(x, 20, 0, 40) for x in NX_], paint=skulls, tmat="granite", shut="slab", lm="granite", lp=CROSS, side="bars", wm="granite", fl="granite", glow="g_green", warm=False, torches=False)
    for x in rep([-46, 46, -84, 84, -148, 148, -180, 180]): post(sc, x, 93, 6.5, 150, "granite", 15, 4, name=f"pil{x}", cap=False)
    sc.add(box(-F.half - 40, F.half + 40, -8, 2, H(92), H(92) + 7), "granite", "corn", "c", False, bricks(20, 34, seed=3, mat="granite"), ink=True, boost=.08)
    for x in NX_:
        back(sc, x - 28, x + 28, 0, 80, "teal", 12, lambda R, N, P, x=x: dict(add=np.clip(.02 - np.hypot(P[:, 0] - x, P[:, 2] - 14) * .013, -.5, .2)))
        for i in range(4): [sc.add(tube([(x - 17 + k * 7, 3, 2 + i * 6), (x - 17 + k * 7, -6, 2 + i * 6)], 2.4, 8, bend=False), "bone", f"stk{x}", f"b{i % 2}{k % 2}", False, ink=True, boost=-.12, line=.4) for k in range(6)]
        sc.lamp((x, -26, 30), .55, 52, False, False); skull1(sc, Real(x), 92, 1.5, 0, 25, f"stk{x}s")
    def mosaic(q, d, a):
        dx, dy = q.x, q.y - Y(334); over(q, d < 92, None, -.08); ringstones(q, d, a, 82, 92, 44, "bone", -.24); over(q, d < 82, "granite", np.where(h1(np.floor(q.x / 5) * 3.1 + np.floor(q.y / 7) * 7.7) > .5, -.10, -.05), 0); jt = (d < 82) & ((np.mod(q.x, 5) < .9) | (np.mod(q.y, 7) < 1.4)); sk = (np.hypot(dx / 44, (dy - 10) / 46) < 1) | ((np.abs(dx) < 25) & (dy < -20) & (dy > -58)); ey = np.hypot(np.abs(dx) - 18, dy - 6) < 11; no = (np.abs(dx) < 5 - (dy + 26) * .28) & (dy > -26) & (dy < -10); te = (np.abs(dx) < 25) & (dy < -38) & (np.mod(dx + 40, 10) < 1.8); over(q, sk & ~ey & ~no & ~te, "bone", -.24 + np.where(h1(np.floor(q.x / 5) * 5.1 + np.floor(q.y / 7) * 3.3) > .6, .05, 0), 0); over(q, (sk & (ey | no | te)), "hole", 0, 0); over(q, jt & ~(sk & (ey | no | te)), None, -.10, 1); over(q, ey & (np.hypot(np.abs(dx) - 18, dy - 6) < 3.4), "ghostfire", -.30, 0)
    Ground(sc, "granite")(slabs(34, 44, seed=12, rough=.08, crack=.26), blotch(44, .62, -.09, 4), blotch(28, .64, .0, 9, "graveyard"), ell(mosaic), speck(.014, .16), speck(.02, -.12), aura([(-116, 104), (116, 104), (-150, 246), (152, 440), (-150, 604), (0, 100)], "g_green", 46, QM("granite")), shade()).done()
    sc.lamp(at(0, 330, 24), .22, 50, False, False)
    for i, (c, r, sl) in enumerate(((-150, 188, 0), (150, 188, .35), (-150, 456, .4), (150, 502, 0), (-150, 566, 0))): sarc(sc, c, r, 0, slid=sl)
    for c, r, h in ((-128, 246, (8, 13, 6)), (152, 440, (11, 7)), (-126, 604, (7, 12)), (60, 100, (12, 8, 14)), (-60, 100, (9, 14))): candles(sc, c, r, h, "ghostfire", .32, 28, False)
    for i, (c, r, z) in enumerate(((120, 566, 0), (131, 570, 0), (142, 566, 0), (125, 563, 8), (136, 564, 8), (131, 560, 15))): skull1(sc, c, r, 1.1, i * 37 % 60 - 30, z, "pile")
    for c, r, a in ((-88, 232, 20), (94, 262, 60), (-92, 520, -30), (70, 590, 10)): bone1(sc, c, r, a)
    for c in (-130, -78, 82, 134): sarc(sc, c, 664, 90 + c % 9, L=17, figure=False)
    for c, r, n in aisle((262, 400, 538, 676, 814), 84, 170): sarc(sc, c, r, 0, slid=.35 * (n % 3 == 0)) if n % 5 else candles(sc, c, r, (9, 14, 7), "ghostfire", .4, 34, False)


def bonefields3(sc):
    """gallows hill: dead grass, a drystone wall, the crows gone home"""
    key(sc, .19, .44); sky(sc, moon=(126, 20, 15), hill=(58, 72)); dry_ = crazy(10, 9, 4, .10, w=.7, bevel=.05, lit=False); t = ease(way("n")); begin(sc, 0, 25, True)
    lh = 10 if F.k == 1 else 0; passage(sc, 0, 25, "trod", deep=58, drop=0, step=16, dark=.8, top=-20, fn=lambda P, d, r: dict(mat=np.where(np.abs(P[:, 0]) < 17, MI["trod"], MI["dry"]), add=-.06 - d * .8)); [sc.lamp((0, y, 26), .14 + .4 * t, 40, True, False) for y in (20, 58)]
    def stones(R, N, P):
        up = N[:, 2] > .5; ew = np.abs(N[:, 1]) > .5; u = np.where(up, np.where(np.abs(P[:, 0]) > CW() - 2, P[:, 1], P[:, 0]), np.where(ew, P[:, 0], P[:, 1])); v = np.where(up, np.where(np.abs(P[:, 0]) > CW() - 2, P[:, 0], P[:, 1]) + 200, P[:, 2]); j = np.floor(v / 7); k = np.floor((u + h1(j * 3.3) * 12) / 12); lx, lz = np.mod(u + h1(j * 3.3) * 12, 12), np.mod(v, 7); g = h1(k * 3.7 + j * 9.1); jt = (lx < 1.1) | (lz < 1.2); return dict(mat=np.where(jt, MI["mortar"], MI["granite"]), add=np.where(jt, 0, (g - .5) * .24 + np.where(lz > 5.6, .08, 0)))
    for a, b in ((-F.half - 20, -44), (44, F.half + 20)): sc.add(box(a, b, -6, 6, 0, 24), "granite", "dryst", "w", False, stones, ink=True)
    for q in (-1, 1): sc.add(box(q * 35 - 4.5, q * 35 + 4.5, -8, 4, 0, 60 + lh), "wood", "lych", f"p{q}", False, planks(20, "x", "z", 7, 1, "wood", 60, False), ink=True, boost=.05); sc.add(tube([(q * 35, -4, 38 + lh), (q * 14, -4, 58 + lh)], 2.2, 7, bend=False), "wood", "lych", f"br{q}", False, ink=True, boost=.04)
    for i, (x0, x1, a, b) in enumerate(((-52, 0, 54 + lh, 82 + lh), (0, 52, 82 + lh, 54 + lh))): sc.add(([(x0, -18, a), (x1, -18, b), (x1, 14, b), (x0, 14, a), (x0, -18, a - 4), (x1, -18, b - 4)], [(0, 1, 2), (0, 2, 3), (4, 5, 1), (4, 1, 0)]), "shingle", "lych", f"rf{i}", False, lambda R, N, P: dict(add=np.where(np.mod(np.abs(P[:, 0]), 8) < 1.3, -.18, (h1(np.floor(np.abs(P[:, 0]) / 8) * 3.1 + np.floor(P[:, 1] / 7) * 7.7 + i) - .5) * .2)), ink=True, boost=.08)
    sc.add(slab([(-46, 56 + lh), (46, 56 + lh), (0, 78 + lh)], 2), "wood", "lych", "gab", False, planks(8, "x", "z", 4, 1, "wood", 90), ink=True, boost=-.06); north_leaves(sc, 0, 30, 46 + lh, t, "wood", y=2)
    def gallows(x, f, rope=True):
        g = f"gal{x}"; s = 1 if F.k == 1 else .62; sc.add(box(x - 3, x + 3, -13, -7, 0, 92 * s), "wood", g, "p", False, planks(20, "x", "z", 7, 1, "wood", 60, False), ink=True, boost=.02); sc.add(box(*sorted((x - f * 6, x + f * 40)), -13, -7, 88 * s, 94 * s), "wood", g, "b", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.06); sc.add(tube([(x, -10, 66 * s), (x + f * 20, -10, 89 * s)], 2, 7, bend=False), "wood", g, "br", False, ink=True)
        X = x + f * 32; sc.add(tube([(X, -10, 88 * s), (X, -10, 60 * s)], .9, 6, bend=False), "linen", g + "r", "r", False, ink=True, boost=-.1); sc.add(ring((X, -10, 60 * s - 6), 5, 1.0, "y", 14), "linen", g + "r", "n", False, ink=True, boost=-.1)
    gallows(-146, 1); gallows(150, -1); [gallows(x, 1) for x in rep([-146, 150]) if abs(x) > 200]
    for i, x in enumerate(rep([-104, 74])): dead(sc, at(x, 66), 4.0, 5 + i * 3)
    for x, z in ((-128, 95), (-108, 95), (136, 95)): sc.stamps.append((["..kk...", ".kkkko.", "kkkk...", "..k...."], x, F.foot - round(z * (1 if F.k == 1 else .62) * CE) + 1, dict(k="0b090d", o="8a6a3a")))
    def pyre(q, d, a): e = d + (n2(q.x / 9, q.y / 9, 5) - .5) * 26; over(q, e < 66, None, -.12); over(q, e < 52, "ash", np.where(n2(q.x / 6, q.y / 6, 8) > .6, -.10, -.24), 0); over(q, (e < 30) & (n2(q.x / 5, q.y / 5, 3) > .55), "black", -.1, 0); over(q, (e < 34) & (h1(np.floor(q.c / 2) * 3.3 + np.floor(q.r / 2) * 7.1) > .975), "ember", -.2, 0)
    Ground(sc, "dry")(blotch(56, .58, .07, 2), blotch(38, .60, -.09, 6), blotch(30, .62, -.02, 11, "earth"), trail([(0, 60), (-10, 170), (6, 334), (-14, 500), (6, 720)], 21, "trod", -.03), trail([(-230 - F.dx, 338), (-110, 344), (0, 336), (120, 330), (230 + F.dx, 338)], 15, "trod", -.03), ell(pyre), tufts(.95, 3, 18, 12, hi=.15, where=QM("dry")), pebbles(.35), speck(.02, -.13), soft(), shade()).done()
    sidewalls(sc, "granite", 22, 14, paint=stones, posts=False); [post(sc, Real(sd * (CW() + 7)), Real(M(r)), 6, 38, "wood", 40, 5, name=f"jamb{d}{r}") for sd, d in SIDES for r in (G0, G1)]; side_leaves(sc, "wood", 24)
    def cairn(c, r): [boulder(sc, c + x, r + y, w, i + r, "granite", z=z, grp=f"cairn{c}_{r}") for i, (x, y, w, z) in enumerate(((-9, 2, 7, 0), (8, 3, 7, 0), (0, 6, 7.5, 0), (-4, 1, 6, 8), (5, 1, 5.4, 8), (0, 0, 4.4, 15)))]
    cairn(-154, 190); cairn(156, 452); [gravestone(sc, c, r, s, 40 + i, True) for i, (c, r, s) in enumerate(((150, 168, 2.3), (170, 184, 2.0), (-164, 432, 2.2), (-146, 448, 2.0), (-160, 574, 2.4), (160, 590, 2.1)))]
    p = at(-138, 510); R_ = rot("x", 72); w_ = "wheel"; sc.add(move(ring((0, 0, 0), 17, 2.0, "z", 24), p[0], p[1], 5, R=rot("x", 16)), "wood", w_, "rim", False, ink=True); [sc.add(tube([p + [0, 0, 5], p + [16 * math.cos(a), 16 * math.sin(a), 5 + 4.4 * math.sin(a)]], 1.2, 6, bend=False), "wood", w_, "sp", False, ink=True, line=.4) for a in (.3, 1.3, 2.4, 3.4, 4.5)]
    bone1(sc, 86, 236, 30); bone1(sc, -60, 566, -50); skull1(sc, 78, 440, 1.0, -20)
    for i, x in enumerate(spread(64)): dead(sc, at(x, 690), 2.6 + i % 3 * .4, 80 + i) if i % 2 else gravestone(sc, x, 660, 2.2, 90 + i, True)
    for c, r, n in more(62, .55, 4, row=.8): dead(sc, at(c, r), 3.0 + n % 3 * .3, 200 + n) if n % 3 else gravestone(sc, c, r, 2.2, 300 + n, True)


def bonefields4(sc):
    """the great carcass: the way on is down its throat, and the Abomination dens between its ribs"""
    key(sc, .17, .40); sky(sc, moon=None, hill=(50, 66), cloud=1.05); begin(sc, 0, 27, True); t = ease(way("n")); s, J, ez = (1, 64, 66) if F.k == 1 else (.60, 37, 57); dz = J - 33 * s; bs = -.10
    passage(sc, 0, 27, "earth", drop=0, step=14, dark=.9, top=J + 8, glow="g_green"); [sc.lamp((0, y, 20), .14 + .55 * t, 44, False, False) for y in (12, 56)]
    def face(R, N, P):
        x, z = np.abs(P[:, 0]) / s, (P[:, 2] - dz) / s; ey = np.hypot((x - 27) / 14, (z - ez - (x - 27) * .22) / 11) < 1; no = (np.hypot((x - 7) / 5, (z - 49) / 8) < 1); gl = np.hypot(x - 26, z - ez + 1) < 4; cr = (np.abs(x - 12 - np.sin(z * .3) * 3) < .8) & (z > 78); return dict(mat=np.where(gl, MI["ghostfire"], np.where(ey | no, MI["hole"], MI["bone"])), add=np.where(gl, .1, np.where(cr, -.25, np.where(h1(np.floor(P[:, 0] / 3) * 3.3 + np.floor(P[:, 2] / 3) * 7.1) > .9, -.10, 0))))
    g = "carcass"; V, Fc = ball(0, 34, 66 * s + dz, 58 * s, 40, 42 * s, 1, 40, 26); V = np.array(V); keep = [f for f in Fc if not (V[list(f)][:, 2].mean() < 35 * s + dz)]; sc.add(([tuple(v) for v in V], keep), "bone", g, "cran", True, face, ink=True, boost=bs)
    sc.add(box(-46 * s, 46 * s, -6, 20, 33 * s + dz, 41 * s + dz), "bone", g, "jaw", False, worn(3), ink=True, boost=bs + .03)
    for q in (-1, 1): sc.add(tube([(q * 47 * s, 4, 60 * s + dz), (q * 54 * s, -2, 36 * s + dz * .8), (q * 46 * s, -6, 14 * s + dz * .3), (q * 38 * s, -8, -2)], lambda v: (9 - 2 * v) * s + 1, 10), "bone", g, f"cheek{q}", True, worn(5), ink=True, boost=bs + .02); sc.add(tube([(q * 46 * s, 24, 88 * s + dz), (q * 72 * s, 20, 90 * s + dz), (q * 94 * s, 10, 70 * s + dz), (q * 99 * s, 2, 42 * s + dz)], lambda v: (10 * (1 - v) + .6) * s, 10), "bone", g, f"horn{q}", True, lambda R, N, P: dict(add=np.where(np.mod(P[:, 0] * .5 + P[:, 2] * .3, 5) < 1, -.2, -.08)), ink=True, boost=bs)
    for i in range(8):                                                                      # its fangs are the gate: they draw up and sink away
        x = (-26.5 + i * 7.6) * (1 if s == 1 else .94); L = J * .60 + (5 * (i in (1, 6)) - 3 * (i in (3, 4))) * s; z = J + 2 + (L + 2) * t; sc.add(lathe(x, 7, z - L, [(.2, 0), (2.2, L * .4), (3.9, L)], 8), "bone", "fangs", f"u{i % 2}", True, ink=True, boost=bs + .10, line=.3); l = J * .40; sc.add(lathe(x + 3.8, -4, -1 - (l + 2) * t, [(3.6, 0), (2.4, l * .5), (.2, l)], 8), "bone", "fangs2", f"l{i % 2}", True, ink=True, boost=bs + .08, line=.3)
    for a, b in ((-F.half - 8, -92), (92, F.half + 8)): [boulder(sc, Real(x), 88 + 5 * RD(x * 1.3), 11 + 7 * RD(x), int(abs(x)), "granite", .9) for x in np.arange(a, b, 19)]
    for i, x in enumerate(rep([-150, 154])): dead(sc, at(x, 76), 3.4, 5 + i * 3)
    def rib(c, r, i, sd): p = np.array([float(c) if F.dx else float(c), Y(r), 0.0]); L = 50 + 10 * math.sin(i * .9); sc.add(tube([p + [sd * 4, 4, -4], p + [sd * 9, 0, L * .42], p + [sd * 3, -3, L * .8], p + [-sd * 11, -5, L]], lambda v: 6.6 * (1 - v * .72), 9), "bone", f"rib{sd}{i}", "r", True, lambda R, N, P: dict(add=np.where(h1(np.floor(P[:, 2] / 3) * 3.3 + np.floor(P[:, 0] / 3)) > .88, -.14, 0)), ink=True, boost=bs)
    edge(sc, rib, 34, 118, 650, 9, 0); edge(sc, lambda c, r, i, sd: boulder(sc, Real(float(c) + sd * 9), r, 9, i + 70, "graveyard", .5), 34, 134, 660, 9, 0)
    def spine(q):
        k = np.floor((q.r - F.foot) / 31); lz = (q.r - F.foot) - k * 31 - 15; u = np.abs(q.c + .5 + np.sin(k * .8) * 5); far = (q.r > F.foot + 28) & (q.r < F.low + 20); body = (np.hypot(u / 13, lz / 10.5) < 1); wing_ = (u < 27 - np.abs(lz) * 2.6) & (np.abs(lz) < 4.6); on = (body | wing_) & far; gone = n2(q.x / 22, q.y / 22, 7) > .66; over(q, (np.hypot(u / 17, lz / 14) < 1) & far & ~gone, None, -.12); over(q, on & ~gone, "bone", np.where(lz < -4, .04, np.where(lz > 6, -.20, -.07)), 0); over(q, on & ~gone & (u < 3.4) & (np.abs(lz) < 6), "bone", .06, 0)
        for sd in (-1, 1): z = (q.r - F.foot) - k * 31 - 15 - (u - 20) * .16 - ((u - 20) / 40) ** 2 * 4; f2 = (u > 32) & (u < 84 + 24 * h1(k * 3.1 + sd)) & (np.sign(q.c) == sd) & (np.abs(z) < 3.4 - u * .014) & far & (n2(q.x / 19, q.y / 19, 12) < .57); over(q, f2, "bone", np.where(z < -1, .0, -.16), 0)
    Ground(sc, "ashdust")(blotch(54, .58, .06, 2), blotch(36, .60, -.10, 6), blotch(34, .60, .0, 13, "graveyard"), spine, speck(.03, -.12), speck(.02, .14, 2, 5), pebbles(.45), tufts(.3, 3, hi=.12), aura([(-150, 212), (150, 452), (-150, 590), (0, 104), (-60, 104), (60, 104)], "g_green", 46, QM("ashdust")), soft(), shade()).done()
    for c, r, h in ((-150, 212, (8, 13, 6)), (150, 452, (11, 7, 9)), (-150, 590, (7, 12))): candles(sc, c, r, h, "ghostfire", .34, 30, False)
    for i, (c, r) in enumerate(((-128, 178), (124, 204), (-116, 470), (128, 540), (64, 610), (-70, 640))): skull1(sc, c, r, 1.15, i * 41 % 70 - 35); bone1(sc, c + 16, r + 6, i * 50)
    for i, x in enumerate(spread(46)): boulder(sc, Real(x), 664, 13, i + 9, "granite")
    for c, r, n in more(54, .7, 4, row=.8): (gravestone(sc, c, r, 2.2, 300 + n) if n % 3 else dead(sc, at(c, r), 3.0, 200 + n)) if n % 4 else rib(Real(c), r, n, 1 if c > 0 else -1)


# ================================================================== The Hunting Grounds
def wilds2(sc):
    """the ford: the stream comes off the crag and has to be crossed"""
    key(sc, .20, .46); sky(sc, moon=(-20, 14, 10), hill=(20, 34), crag="needle"); begin(sc, 0, 24, True); t = ease(way("n")); u = way("n")
    passage(sc, 0, 24, "trod", drop=0, step=96, fn=lambda P, d, r: dict(mat=np.where(np.abs(P[:, 0]) < 22 - d * 9, MI["trod"], MI["glen"]), add=-.02 - d * .6 + (bay(np.floor(P[:, 0]), np.floor(P[:, 1] * SE)) - .5) * .08), end=False)
    [cliff(sc, "cragr", x0=a, x1=b, z1=H(92), seed=n, amp=20, grp=f"cliff{n}") for n, (a, b) in enumerate(((-F.half - 50, -30), (30, F.half + 50)), 3)]
    for q in (-1, 1): sc.add(([(q * 31, 0, 0), (q * 31, 70, 0), (q * 31, 70, H(92)), (q * 31, 0, H(92))], QUAD), "cragr", f"cut{q}", "c", False, lambda R, N, P: dict(add=-.10 - P[:, 1] * .006 - (h1(np.floor(P[:, 1] / 9) * 3.1 + np.floor(P[:, 2] / 11) * 7.7) > .7) * .1))
    zt = H(92); grove(sc, [x for x in spread(30) if abs(x) > 34], 90, lambda c, r, i: pine(sc, v3(c, 22 + 14 * RD(i * 3.1), zt - 4), 2.4 + i % 3 * .4, 10 + i))
    for c, r, s in ((-13, 34, 3.4), (12, 37, 3.3), (0, 26, 3.6)): pine(sc, at(c, r), s, 300 + c)
    for c, r, to, s in ((-15, 88, -50, 2.7), (15, 88, 50, 2.8), (0, 80, 46, 3.2), (-9, 66, -48, 3.3), (18, 64, 50, 3.2)): pine(sc, at(c + (to - c) * t, r), s, 320 + c)
    for x in rep([-118]): sc.add(tube([(x, 14, zt + 2), (x, -8, zt - 6), (x + 2, -13, zt * .5), (x, -18, 0)], lambda v: 11 + 5 * v, 14), "water", f"fall{x}", "w", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 2.6, P[:, 2] / 21, 4) > .58, .20, np.where(n2(P[:, 0] / 2.6, P[:, 2] / 21, 4) < .38, -.12, 0))), ink=True, cast=False, line=9); sc.lamp((x, -44, 34), .30, 50, False, False)
    pts = [(-118, 96), (-104, 150), (-62, 196), (0, 214), (74, 206), (140, 214), (230 + F.dx, 200)]; far = [(230 + F.dx, 200), (F.half + 80, 214)] if F.half > 260 else []
    A = lands.road([(C(a, b), Y(b)) for a, b in pts + far[1:]], 24)
    def stream(q):
        d = np.min(np.hypot(q.x[:, None] - A[None, :, 0], q.y[:, None] - A[None, :, 1]), axis=1) + (n2(q.x / 11, q.y / 11, 3) - .5) * 16; over(q, d < 33, "earth", -.04, .3); on = d < 25; v = n2(q.x / 15, q.r / 2.2, 9); over(q, on, "tarn", tone(np.where(d > 22.6, 3.1, np.where(v > .70, 2.8, np.where(v < .36, 1.0, 1.7)))), 0)
        for i, (c, w) in enumerate(((-15, 9), (7, 10), (-9, 9), (12, 9), (-6, 10))): e = np.hypot((q.c - c) / w, (q.r - M(190 + i * 12)) / (w * .52)) + (n2(q.x / 4, q.y / 4, i) - .5) * .4; over(q, e < 1.25, "tarn", tone(np.full(q.n, .9)), 0); over(q, e < 1, "peak", np.where(e < .55, .04, -.10), 0)
    Ground(sc, "glen")(blotch(54, .58, .08, 2), blotch(40, .60, -.09, 6), trail([(0, 60), (4, 180), (0, 250), (-10, 340), (30, 480), (0, 720)], 19, "trod", -.03), trail([(-230 - F.dx, 338), (-120, 344), (-10, 336), (110, 344), (230 + F.dx, 338)], 15, "trod", -.03), stream, tufts(.85, 3, hi=.17, where=QM("glen")), pebbles(.45), speck(.02, -.13), soft(), shade()).done()
    def side(c, r, i, sd):
        if sd > 0 and 176 < float(r) - F.foot + 90 < 236: return
        pine(sc, at(c, r), 2.5 + RD(i * 3.1) * .7, 400 + i) if i % 5 else boulder(sc, c, r, 11, i, "peak", 1.0)
    edge(sc, side)
    for i, (c, r, w) in enumerate(((-140, 178, 9), (-66, 158, 6), (52, 178, 6), (112, 240, 8), (-36, 246, 6), (150, 182, 7), (-158, 440, 9), (152, 520, 10), (138, 536, 6))): boulder(sc, c, r, w, i, "peak")
    def reed(c, r, sd): [sc.add(tube([at(c, r) + [(RD(sd + k * 7.7) - .5) * 20, RD(sd + k * 3.3) * 8, 0], at(c, r) + [(RD(sd + k * 7.7) - .5) * 30, 0, 15 + 9 * RD(k + sd)]], lambda v: 1.1 - .6 * v, 5, bend=False), "thorn", f"reed{c}_{r}", f"r{k % 2}", False, ink=True, line=.3, boost=.05) for k in range(6)]
    for i, (c, r) in enumerate(((-88, 206), (36, 232), (-150, 148), (160, 236), (100, 186))): reed(c, r, i * 5)
    boulder(sc, -92, 566, 8, 4, "peak"); [arenas_claw(sc)] if False else None
    grove(sc, spread(36), 700, lambda c, r, i: pine(sc, at(c, r), 2.7 + i % 3 * .3, 120 + i))
    for c, r, n in more(38, .8, 5, row=.8): abs(float(r) - M(208)) > 26 and (pine(sc, at(c, r), 2.8 + n % 4 * .3, 200 + n) if n % 8 else boulder(sc, c, r, 10, n, "peak"))


def wilds3(sc):
    """the trappers' camp, leaves coming down"""
    key(sc, .21, .47); sky(sc, moon=(-120, 18, 10), hill=(34, 48), crag="crag"); t = ease(way("n")); begin(sc, 0, 26, True)
    def tree(c, r, i, s=1.0):
        trunk(sc, c, r, 7 * s, 46 * s, i, "bark", 4, 2.0); p = at(c, r); m = ("rust", "ochre", "rustd")[i % 3]; lf = lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 4 + P[:, 1] / 6, P[:, 2] / 4, 3) > .60, .10, np.where(n2(P[:, 0] / 4 + P[:, 1] / 6, P[:, 2] / 4, 3) < .40, -.14, 0)))
        for k, (x, y, z, w) in enumerate(((0, 0, 60, 19), (-14, -4, 50, 13), (15, -4, 52, 14), (2, 5, 74, 12))): sc.add(ball(p[0] + x * s, p[1] + y, z * s, w * s, w * s * .9, w * s * .8, 1, 14, 9), m, f"tree{c:.0f}_{float(r):.0f}", f"c{k}", True, lf, ink=True, line=.35, boost=-.04)
    grove(sc, [x for x in spread(41) if abs(x) > 30], 52, lambda c, r, i: tree(c, r, i, 1.15)); passage(sc, 0, 26, "trod", drop=0, step=14, dark=.8, top=44, fn=lambda P, d, r: dict(mat=np.where(np.abs(P[:, 0]) < 18, MI["trod"], MI["leafm"]), add=-.06 - d * .8)); [sc.lamp((0, y, 26), .16 + .4 * t, 40, True, False) for y in (20, 58)]
    for a, b in ((-F.half - 10, -40), (41, F.half + 12)): stakes(sc, a, b, 86, max(H(50), 34), 3, grp=f"stk{a:.0f}"); sc.add(box(a - 8, b, -4, 1, H(28), H(28) + 5), "wood", "rail", "rail", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.03)
    top = 66 if F.k == 1 else 46
    for q in (-1, 1): sc.add(tube([(q * 33, -4, 0), (q * 33, -4, top + 16)], 6, 10, bend=False), "bark", "gate", f"p{q}", True, ink=True, boost=.08); [sc.add(tube([(q * 33, -5, top + 14), (q * (33 + 10 * k), -5, top + 24), (q * (33 + 14 * k), -5, top + 38)], lambda v: 2.0 * (1 - v * .7), 7), "bone", "gate", f"an{q}{k}", True, ink=True, boost=-.12) for k in (1, -.5)] if F.k == 1 else None
    sc.add(tube([(-42, -6, top + 3), (42, -6, top + 6)], 4.4, 9, bend=False), "bark", "gate", "beam", True, ink=True, boost=.10); north_leaves(sc, 0, 27, top - 8, t, "stakes", y=0); skull1(sc, 0, 96, 1.5, 0, top + 2, "gatesk")
    for x in rep([-108, 112]): tent(sc, x, 100, 1.0 if F.k == 1 else .72, "hides", abs(int(x)) % 7)
    def litter(q): v = h1(np.floor(q.c / 2) * 3.13 + np.floor(q.r / 2) * 7.71 + 4); k = n2(q.x / 26, q.y / 26, 6); on = (v < .02 + .11 * np.clip(k - .42, 0, 1) * 4) & (q.m == MI["leafm"]); over(q, on, "ochre", np.where(v < .02, .02, -.10), 0); over(q, (v > .985) & (q.m == MI["leafm"]), "scarlet", -.06, 0)
    def ring_(q, d, a): e = d + (n2(q.x / 14, q.y / 14, 4) - .5) * 22; over(q, e < 84, "trod", np.where(n2(q.x / 20, q.y / 20, 8) > .58, .02, -.05), .3); over(q, (e > 84) & (e < 89), None, -.08)
    Ground(sc, "leafm")(blotch(54, .58, .07, 2), blotch(38, .60, -.09, 6), trail([(0, 60), (0, 330)], 19, "trod", -.03), trail([(-230 - F.dx, 338), (0, 336), (230 + F.dx, 338)], 16, "trod", -.03), trail([(0, 340), (-24, 500), (4, 720)], 15, "trod", -.03), ell(ring_), litter, tufts(.35, 3, hi=.14, where=QM("leafm")), pebbles(.25), speck(.02, -.13), soft(), shade()).done()
    for sd, d in SIDES:
        for i, y in enumerate(np.arange(Y(705), -6, 46)):
            if Y(G1) - 8 < y < Y(G0) + 8: continue
            sc.add(tube([(sd * (CW() + 6), y, 0), (sd * (CW() + 6), y, 30)], 3.6, 9, bend=False), "bark", f"pf{d}{i}", "p", True, ink=True, boost=.06); y1 = min(y + 46, -4); y1 = Y(G1) - 4 if y < Y(G1) < y1 else y1; [sc.add(tube([(sd * (CW() + 6), y, z), (sd * (CW() + 6), y1, z + 1)], 2.2, 7, bend=False), "wood", f"pr{d}", f"r{z}", False, ink=True, boost=.05) for z in (10, 21)]
        for r in (G0, G1): sc.add(tube([(sd * (CW() + 6), Y(r), 0), (sd * (CW() + 6), Y(r), 46)], 5.6, 10, bend=False), "bark", f"jamb{d}{r}", "p", True, ink=True, boost=.06); skull1(sc, Real(sd * (CW() + 6)), r, 1.2, 0, 45, f"jamb{d}{r}")
    side_leaves(sc, "stakes", 26)
    def hiderack(c, r, sd):
        p = at(c, r); g = f"hr{c}"; [sc.add(tube([p + [q * 21, 0, 0], p + [q * 18, 0, 38]], 1.7, 7, bend=False), "wood", g, f"p{q}", False, ink=True) for q in (-1, 1)]; sc.add(tube([p + [-23, 0, 35], p + [23, 0, 35]], 1.5, 7, bend=False), "wood", g, "r", False, ink=True, boost=.05); poly = [(-15, 32), (-8, 33), (0, 30), (8, 33), (15, 32), (12, 22), (15, 9), (9, 10), (5, 4), (-5, 4), (-9, 10), (-15, 9), (-12, 22)]; sc.add(move(slab(poly[::-1], 1.6), p[0], p[1] - 2, 0), "hides" if sd % 2 else "fur", g, "hide", False, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 5, P[:, 2] / 5, sd) > .6, .08, -.04)), ink=True)
    hiderack(-150, 214, 1); hiderack(152, 470, 2); crate(sc, 158, 180, 10, 15, 12, sd=3); barrel_(sc, C(140, 170), 170, "b1"); bale(sc, *at(-158, 452), 14, "bl", 13, 11)
    for i, (c, r, z) in enumerate(((-160, 560, 0), (-148, 562, 0), (-154, 558, 7), (156, 578, 0), (168, 580, 0))): sc.add(tube([at(c, r, 4 + z) + [0, -13, 0], at(c, r, 4 + z) + [0, 13, 0]], 5, 10, bend=False), "wood", f"log{c}{z}", "l", False, lambda R, N, P: dict(add=np.where(N[:, 1] < -.7, .16, np.where(np.mod(np.floor(P[:, 0]), 3) == 0, -.1, 0))), ink=True)
    for i, x in enumerate(spread(58)): (tree(x, 716, 60 + i, 1.0) if i % 2 else boulder(sc, Real(x), 664, 9, i, "peak"))
    for c, r, n in more(60, .8, 5, row=.8): tree(c, r, 200 + n, 1.15) if n % 5 else boulder(sc, c, r, 10, n, "peak")


def wilds4(sc):
    """the Alpha's den: a cave under the crag, and everything it dragged home"""
    key(sc, .18, .45); sky(sc, moon=(108, 14, 13), hill=(10, 24), crag="needle"); t = ease(way("n")); begin(sc, 0, 28); passage(sc, 0, 28, "denrock", drop=0, fn=lambda P, d, r: dict(mat=r["mat"], add=-.10 - d * 1.0 + np.where(h1(np.floor(P[:, 0] / 8) * 3.1 + np.floor(P[:, 1] / 9) * 7.7) > .7, -.08, 0))); cliff(sc, "cragr", 29, 30, amp=24, z1=H(100), seed=5, step=12); [sc.lamp((0, y, 26), .16 + .4 * t, 44, False, False) for y in (18, 60)]
    zt = H(100); grove(sc, [x for x in spread(43) if abs(x) > 26], 90, lambda c, r, i: (dead if i % 2 else pine)(sc, v3(c, 26 + 14 * RD(i * 3.1), zt - 4), 2.4 + i % 3 * .5, 10 + i))
    s = 1 if F.k == 1 else .72; g = ball(0, 0, 0, 33 * s, 24, 33 * s, 1.05, 16, 10); V = np.array(g[0]) * (1 + (h1(np.arange(len(g[0])) * 1.7) - .5)[:, None] * .16); sc.add(move((V, g[1]), 74 * t * s, -14 - 5 * math.sin(math.pi * t), 29 * s, R=rot("y", 170 * t)), "granite", "plug", "b", False, lambda R, N, P: (lambda k: dict(add=np.where(k, -.20, np.where(h1(np.floor(R[:, 0] / 4) * 3.1 + np.floor(R[:, 2] / 4) * 7.7) > .85, -.10, 0))))((np.abs(np.mod(R[:, 0] + R[:, 2] * .35 + 40, 9) - 4) < .9) & (np.abs(R[:, 2]) < 14) & (np.abs(R[:, 0]) < 16)), V, ink=True, boost=-.03)
    for x in rep([-46, 48]): p = at(x, 98); sc.add(tube([p, p + [0, 0, 34 * s]], 1.5, 7, bend=False), "wood", f"tot{x}", "p", False, ink=True) if False else None
    def nest(q, d, a):
        e = d + (n2(q.x / 9, q.y / 9, 5) - .5) * 16; over(q, e < 92, None, -.10); over(q, e < 78, "earth", -.06, .3); k = np.mod(a * 15 / math.pi + d * .05 + n2(q.x / 6, q.y / 6, 2) * 2, 1); on = (e < 74) & (e > 40); over(q, on, "hides", np.where(k < .22, .06, np.where(k > .8, -.24, -.14)), 0); over(q, (e < 40), "fur", np.where(n2(q.x / 5, q.y / 5, 9) > .58, -.10, -.20), 0)
    def claws(q):
        for c, r, tt in ((-104, 226, .5), (98, 454, -.45), (-66, 556, .4), (84, 178, -.3)):
            u, v = q.c - C(c, r), (q.r - M(r)) / SE; w = u * math.cos(tt) + v * math.sin(tt); z = -u * math.sin(tt) + v * math.cos(tt)
            for k in (-1, 0, 1): L = 38 - abs(k) * 7; f = 1 - (z / L) ** 2; a = np.abs(w - k * 12 - z * z * .004); over(q, (a < 2.8 * f) & (np.abs(z) < L), "hole", 0, 0); over(q, (a >= 2.8 * f) & (a < 1.3 + 2.8 * f) & (np.abs(z) < L) & (w > k * 12), None, .13, 1)
    def gore(q):
        for c, r, s_ in ((52, 268, 22), (-48, 452, 26), (110, 590, 18), (0, 118, 24)): d = np.hypot(q.c - C(c, r), (q.r - M(r)) * 1.5) + (n2(q.x / 7, q.y / 7, 8) - .5) * s_ * 1.6; over(q, d < s_ * .8, "blood", np.where(d < s_ * .35, -.02, .05), 0)
    Ground(sc, "denrock")(crazy(50, 52, 6, .08, w=1.3, bevel=.07), blotch(50, .60, -.09, 3), blotch(36, .58, -.02, 9, "earth"), ell(nest), claws, gore, tufts(.25, 3, hi=.13), pebbles(.5), speck(.02, -.13), shade()).done()
    def side(c, r, i, sd): boulder(sc, c, r, 14 + 5 * RD(i * 3.3), i + 3, "peak", 1.25)
    edge(sc, side, 22, 108, 660, 10, 7)
    def ribs(c, r, f):                                                                      # what is left of something big
        for i in range(5): p = at(c + f * i * 8, r + i * 1.4); sc.add(tube([p + [0, 7, -1], p + [1, 9, 11], p + [1, 1, 17], p + [0, -8, 11]], lambda v: 1.7 * (1 - v * .5), 7), "bone", f"cr{c}", f"r{i}", True, ink=True, boost=-.12, line=.5)
        sc.add(tube([at(c - f * 7, r, 2) + [0, 8, 0], at(c + f * 40, r + 7, 2) + [0, 8, 0]], 2.0, 7, bend=False), "bone", f"cr{c}", "sp", True, ink=True, boost=-.16); skull1(sc, c - f * 15, r, 1.5, f * 30, 0, f"cr{c}")
    ribs(-150, 186, 1); ribs(156, 520, -1); ribs(140, 226, -1) if False else None
    for i, (c, r) in enumerate(((-86, 172), (92, 246), (-128, 440), (-108, 598), (64, 510), (40, 628), (122, 408), (-40, 236))): (bone1(sc, c, r, i * 47, 1.15) if i % 3 else skull1(sc, c, r, 1.1, i * 23 % 60 - 30))
    grove(sc, spread(42), 690, lambda c, r, i: boulder(sc, Real(c), 664, 15, i, "peak", 1.2))
    for c, r, n in more(44, .75, 5, row=.8): boulder(sc, c, r, 13 + 6 * RD(n), n, "peak", 1.2) if n % 3 else dead(sc, at(c, r), 3.2, n)


# ================================================================== The Overgrowth
def overgrowth2(sc):
    """the drowned shrine: a temple older than the forest standing on it"""
    LEAF = lambda R, N, P: (lambda x, z: dict(add=np.where((np.abs(np.hypot((x - 13) * 1.5, (z - 34) * .75) - 11) < 1.3) | ((np.abs(x - 13) < .9) & (z > 16) & (z < 44)) | ((np.abs(np.abs(x - 13) - (z - 26) * .5) < .9) & (z > 26) & (z < 38)), -.26, np.where((x < 2) | (z < 3), .10, -.03) + (h1(np.floor(x / 3) * 3.3 + np.floor(z / 3) * 7.1) > .86) * -.10), mat=np.where(n2(x / 6, z / 7, 5) > .62, MI["moss"], MI["ruinst"])))(R[:, 0], R[:, 2])
    key(sc, .19, .43); HX = rep([-118, 118]); stone_room(sc, "ruinst", hw=27, sp=46, holes=[(x, 21, 20, 56) for x in HX], shut="slab", lm="ruinst", lp=LEAF, side="slab", sm="ruinst", sp_=lambda R, N, P: dict(mat=np.where(n2(R[:, 0] / 6, R[:, 2] / 5, 5) > .6, MI["moss"], MI["ruinst"]), add=np.where((np.abs(np.hypot(R[:, 0] - 32, R[:, 2] - 17) - 9) < 1.4), -.24, -.02)), fl="ruinst", seed=6, ch=17, bw=31, torches=False, glow="g_gild", warm=False)
    for x in HX: back(sc, x - 28, x + 28, 10, 92, "jungle", 12, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 6, P[:, 2] / 6, 3) > .58, .0, -.24))); sc.lamp((x, -26, 40), .30, 46, False, False)
    for x in rep([-72, 72, -164, 164]): column(sc, x, 94, 9, 150, "ruinst", 5 + x)
    for i, x in enumerate(spread(17)): abs(x) > 30 and RD(i * 3.7) > .30 and vines(sc, x, H(112 - 62 * RD(i * 5.1)), 124 if F.k == 1 else H(124), i, -10 if i % 3 else -4)
    for q in (-1, 1): [sc.add(tube([(q * (30 + k * 26), -3, H(118)), (q * (36 + k * 22), -9, H(70)), (q * (31 + k * 30), -10, H(26)), (q * (44 + k * 26), -20, -2)], lambda v: 5.4 - 2.6 * v, 9), "bark", f"rt{q}{k}", "r", True, lambda R, N, P: dict(add=np.where(np.sin(P[:, 2] * .3 + P[:, 0]) > .6, .09, 0)), ink=True) for k in range(2)]
    def sun(q, d, a):
        over(q, d < 100, None, -.08); ringstones(q, d, a, 82, 98, 32, "ruinst", .06); ringstones(q, d, a, 24, 34, 12, "ruinst", .06, seed=4); k = np.mod(a * 5 / math.pi, 1); leafy = (d > 36) & (d < 80) & (np.abs(k - .5) < .42 * np.sin(np.clip((d - 36) / 44, 0, 1) * math.pi) ** .7); over(q, (d > 34) & (d < 82), "ruinst", -.12, 0); over(q, leafy, "gold", np.where(k < .5, .06, -.06), 0); over(q, leafy & (np.abs(k - .5) < .03), "hole", 0, 0); over(q, d < 24, "gold", np.where(np.mod(a * 4 / math.pi, 1) < .5, .06, -.06), 0); gone = (n2(q.x / 22, q.y / 22, 11) > .60) & (d < 100); over(q, gone, "jungle", np.where(n2(q.x / 9, q.y / 9, 3) > .55, .04, -.08), 0)
    Ground(sc, "ruinst")(slabs(46, 52, seed=14, rough=.09, crack=.3, joint="moss"), blotch(46, .60, -.08, 4), ell(sun), blotch(34, .575, .0, 9, "jungle"), tufts(.95, 3, 17, 12, hi=.17, where=QM("jungle")), speck(.02, -.13), aura([(-150, 206), (150, 458), (-146, 584)], "g_gild", 44, lambda q: (q.m == MI["jungle"]) | (q.m == MI["ruinst"])), shade()).done()
    [column(sc, c, r, 11, h, "ruinst", c, True) for c, r, h in ((-156, 160, 24), (156, 160, 20), (-158, 446, 18), (158, 560, 24))]; rubble(sc, 134, 182, 5, 5, "ruinst"); rubble(sc, -132, 462, 5, 8, "ruinst"); rubble(sc, 150, 474, 4, 11, "ruinst")
    def pod(c, r, s): q = at(c, r); g = f"pod{c}_{float(r):.0f}"; sc.add(tube([q, q + [2 * s, 0, 8 * s], q + [0, 0, 15 * s]], lambda t: (2.0 - .6 * t) * s, 7), "thorn", g, "st", True, ink=True); sc.add(ball(q[0], q[1], q[2] + 19 * s, 6.6 * s, 6.6 * s, 7.4 * s), "toxic", g, "pod", True, lambda R, N, P: dict(add=np.clip(.22 - np.hypot(P[:, 0] - q[0] + 2, P[:, 2] - q[2] - 21 * s) * .06, -.35, .3)), ink=True, cast=False); sc.lamp((q[0], q[1] - 14, 16), .40, 30, False, False)
    pod(-150, 206, 1.0); pod(150, 442, 1.0); pod(-146, 584, 1.1); p = at(-170, 660); 
    for i, x in enumerate(spread(54)): (bush(sc, at(x, 668), 2.8, 60 + i, "jungle") if i % 3 else column(sc, x, 660, 12, 30, "ruinst", 9 + i, True))
    for c, r, n in aisle((250, 420, 590, 760, 930), 126): column(sc, c, r, 13, 26 + 60 * RD(n * 1.7), "ruinst", n, True)
    for c, r, n in more(88, .6, 5, c0=300): bush(sc, at(c, r), 2.8, n, "jungle") if n % 4 else pod(c, r, 1.2)


def overgrowth3(sc):
    """the drinking garden: green pools, plants with mouths, a walk of old boards"""
    key(sc, .18, .42); LEAFY(sc, "jungle", dark=.04); begin(sc, 0, 25, True); t = ease(way("n")); passage(sc, 0, 25, "boards", drop=0, step=9, dark=.95, end=True, top=90)
    [sc.lamp((0, y, 26), .14 + .45 * t, 42, False, False) for y in (14, 54)]
    for i, x in enumerate(rep([-172, -126, -84, -44, 44, 86, 130, 176])): trunk(sc, x, 72 + (i * 7) % 13, 12 + (i * 5) % 7, 170, 3 + i, "bark", 5, 2.2, (i % 3 - 1) * 7, -.04)
    for q in (-1, 1):
        for i in range(6): x = 2 + i * 4.8; x1 = x + (29 + i * 1.6 - x) * t; sw = math.sin(i * 2.1 + q) * 2.4; sc.add(tube([(q * x1 * 1.05, 0 - i % 2 * 3, 0), (q * x1 + sw, 1, H(26)), (q * x1 * .97 - sw, 2, H(58)), (q * (x1 * .9 + 2), 4, H(104))], lambda v, i=i: 2.5 - v * .6 + (i % 2) * .5, 8), "bark" if i % 3 else "vinewood", f"cv{q}{i}", "r", True, ink=True, line=.4); [sc.add(ball(q * x1 + sw * .6 + (j % 2 * 2 - 1) * 2, -2, H(10 + (j * 27 + i * 41 + q * 13) % 94), 3.4, 1.8, 2.6, U=8, Vn=5), "leaf", f"cv{q}{i}", "l", True, ink=True, line=.4) for j in range(4)]
    def trap(c, r, s, sd, m="crimson"):                                                     # a flytrap: two lobes agape
        p = at(c, r); g = f"trap{c:.0f}_{float(r):.0f}"; sc.add(tube([p, p + [3 * s, 0, 13 * s], p + [0, 0, 25 * s]], lambda v: (3.0 - v) * s, 8), "thorn", g, "st", True, ink=True); z = 25 * s
        for q in (-1, 1): a = math.radians(38 if q > 0 else -8); gg = ball(0, 0, 0, 13 * s, 10 * s, 5 * s, 1, 16, 8); sc.add(move(gg, p[0] + (3 if q > 0 else 0), p[1] + (4 if q > 0 else -3), z + (8 * s if q > 0 else 0), R=rot("x", 48 if q > 0 else -6)), "thorn" if q < 0 else m, g, f"lo{q}", True, lambda R, N, P, q=q: dict(mat=np.where((R[:, 2] < 0) if q > 0 else (R[:, 2] > 1.2), MI[m], MI["thorn"]), add=np.where(np.mod(np.arctan2(R[:, 1], R[:, 0]) * 5, 1) < .16, -.12, 0)), gg[0], ink=True); [sc.add(tube([(p[0] + 12.4 * s * math.cos(b), p[1] - 3 - 9.6 * s * math.sin(b), z), (p[0] + 14 * s * math.cos(b), p[1] - 3 - 11 * s * math.sin(b), z + 7 * s)], lambda v: 1.0 * (1 - v) + .1, 5, bend=False), "bone", g, "th", False, ink=True, line=.3, boost=-.08) for b in np.linspace(.2, 2.9, 6)] if q < 0 else None
        [sc.add(tube([p, p + [q * 9 * s, -3, 7 * s], p + [q * 18 * s, -5, 2 * s]], lambda v: 2.8 * s * math.sin(math.pi * min(v + .12, 1)) + .3, 7, flat=.5), "leaf", g, f"lf{q}", True, ink=True, boost=.02) for q in (-1, 1)]
    k = 1 if F.k == 1 else .8
    for i, x in enumerate(rep([-150, -66, 68, 154])): trap(x, 98 + i % 2 * 4, (1.25 + i % 2 * .25) * k, i)
    PO = [(-126, 196, 50, 20, 3), (122, 206, 48, 21, 4), (128, 450, 52, 24, 5), (-130, 474, 48, 22, 6), (-112, 604, 42, 15, 7), (118, 600, 40, 14, 8)]
    def pads(q):
        for i, (c, r, a, b, s) in enumerate(PO):
            for j in range(4): x, y = C(c, r) + (RD(i * 3 + j * 7.7) - .5) * a * 1.2, M(r) + (RD(i * 5 + j * 3.3) - .5) * b * 1.1; u, v = (q.c - x) / 7.5, (q.r - y) / 4.4; d = np.hypot(u, v); on = (d < 1) & ~((np.abs(np.arctan2(v, u) - 1.0 - j) < .3)) & (q.m == MI["slime"]); over(q, on, "leaf", np.where(v < -.3, .06, -.06), 0); over(q, (d < .26) & (j % 3 == 0) & on, "pinkcap", -.04, 0)
    def walk(q):
        for ax, w in ((0, 21), (1, 15)):
            u, v = (q.c + .5, q.r) if ax == 0 else (q.r - F.mid - 2, q.c); e = np.abs(u) + (h1(np.floor(v / 9) * 3.3 + ax) - .5) * 5; on = (e < w) & ((q.r > F.foot - 2) if ax == 0 else (q.r > F.foot)); gone = h1(np.floor(v / 9) * 7.7 + ax * 5) > .93; lv = np.mod(v, 9); over(q, (e < w + 3) & ~gone, None, -.14); over(q, on & ~gone, "boards", (h1(np.floor(v / 9) * 5.1 + ax) - .5) * .16 + np.where(lv < 1, .10, np.where(h1(np.floor(u / 7) * 3.1 + np.floor(v / 2) * 1.7) > .84, -.12, 0)), 0); over(q, on & (lv >= 8), "hole", 0, 0); over(q, on & ~gone & (np.abs(e - w + 4) < 1) & (lv > 3) & (lv < 5), "black", 0, 0)
    more_ = [(c, r, 56, 22, n) for c, r, n in more(150, .8, 8, row=.6)]
    Ground(sc, "jungle")(blotch(46, .57, .08, 2), blotch(34, .60, -.10, 6), *[pool(c, r, a, b, "slime", s, -.16, 1.0, 1.7) for c, r, a, b, s in PO + more_], pads, walk, tufts(.85, 3, hi=.17, where=QM("jungle")), art([["g..", ".gg", "gg."], ["gg", "gg"]], 30, 20, .30, 8, {"g": ("moss", .10)}, QM("slime")), speck(.03, -.13), aura([(c, r) for c, r, *_ in PO[:4]], "g_gild", 74, QM("jungle")), soft(), shade()).done()
    for c, r, a, b, s in PO: sc.lamp(at(c, r, 14), .30, 44, False, False)
    edge(sc, lambda c, r, i, sd: bush(sc, at(c, r), 2.3 + RD(i * 3.1) * .7, 400 + i, "jungle" if i % 3 else "leaf"), 25, 116, 660, 6, 6)
    trap(-164, 250, .8, 5); trap(160, 262, .75, 6, "dusk"); trap(-158, 416, .8, 7, "dusk"); trap(162, 520, .85, 8); trap(-160, 548, .7, 9)
    for i, x in enumerate(spread(52)): trap(x, 668, 1.2, 30 + i, ("crimson", "dusk")[i % 2]) if i % 2 else bush(sc, at(x, 672), 2.8, 60 + i, "jungle")
    for c, r, n in more(56, .8, 5, row=.7): (oak(sc, c, r, n, "jungle") if n % 4 == 0 else trap(c, r, 1.2, n, ("crimson", "dusk")[n % 2]) if n % 4 == 1 else bush(sc, at(c, r), 2.8, n, "jungle"))


def overgrowth4(sc):
    """inside the Elder Treant's own trunk: its rings for a floor, its sap for light"""
    key(sc, .17, .40)
    def inner(R, N, P):
        x, z = P[:, 0], P[:, 2]; g = x + np.sin(z * .06 + x * .021) * 7; f = np.mod(g, 13); k = np.floor(g / 13); sap = (np.abs(n2(x / 34, z / 52, 8) - .5) < .022) & (n2(x / 50, z / 40, 3) > .42); return dict(mat=np.where(sap, MI["toxic"], np.where(f < 1.6, MI["hole"], MI["bark"])), add=np.where(sap, -.06, (h1(k * 3.7) - .5) * .16 + np.where(f > 10.5, .10, np.where(np.mod(z + k * 7, 23) < 1.2, -.14, 0))))
    KX = rep([-122, 122]); hw, sp = 25, 50
    BK = lambda R, N, P: dict(add=np.where(np.mod(R[:, 0] + np.sin(R[:, 2] * .12) * 3, 7) < 1.3, -.22, np.where(h1(np.floor(R[:, 0] / 3) * 3.1 + np.floor(R[:, 2] / 9) * 5.5) > .8, .08, -.02)))
    top = stone_room(sc, "bark", hw=hw, sp=sp, holes=[(x, 15, 34, 48) for x in KX], paint=inner, tmat="vinewood", shut="slide", lm="bark", lp=lambda R, N, q: dict(mat=np.where(np.abs(np.abs(R[:, 0]) - 1.4 - np.sin(R[:, 2] * .2) * .6) < 1.1, MI["toxic"], MI["bark"]), add=np.where(np.abs(np.abs(R[:, 0]) - 1.4 - np.sin(R[:, 2] * .2) * .6) < 1.1, -.05, BK(R, N, R)["add"])), side="slab", sm="bark", sp_=BK, wm="bark", fl="heartw", glow="g_gild", torches=False, warm=False, h=34)
    for x in KX: back(sc, x - 22, x + 22, 20, 76, "toxic", 10, lambda R, N, P, x=x: dict(add=np.clip(.20 - np.hypot(P[:, 0] - x, P[:, 2] - H(46)) * .022, -.45, .3) + np.where(np.sin(np.hypot(P[:, 0] - x, P[:, 2] - H(46)) * 1.1) > .7, -.12, 0))); sc.lamp((x, -30, 40), .55, 56, False, False)
    for i, x in enumerate(rep([-176, -86, -44, 46, 84, 178])): sc.add(tube([(x, 0, 150), (x + 5 * (-1) ** i, -8, H(80)), (x - 4 * (-1) ** i, -10, H(34)), (x + (14 if x > 0 else -14), -26, -3)], lambda v: 7 + 3 * v, 11), "bark", f"root{x}", "r", True, lambda R, N, P: dict(add=np.where(np.sin(P[:, 0] * .9 + P[:, 2] * .1) > .55, .09, np.where(np.sin(P[:, 0] * .9 + P[:, 2] * .1) < -.6, -.12, 0))), ink=True)
    def rings(q):
        dx, dy = q.x - 6, q.y - Y(334) - 4; a = np.arctan2(dy, dx); d = np.hypot(dx, dy) * (1 + .05 * np.sin(a * 3 + 1) + .03 * np.sin(a * 7)) + (n2(q.x / 30, q.y / 30, 4) - .5) * 20; k = np.floor(d / 17); f = np.mod(d, 17); q.a = q.a + (h1(k * 3.7) - .5) * .13; q.a = np.where(f < 1.7, -.22, np.where(f > 13.5, q.a + .07, q.a)); g = h1(np.floor(a * d / 11) * 3.1 + k * 7.7); q.a = np.where((g > .93) & (f > 4), q.a - .10, q.a)
        cr = (np.abs(np.mod(a * 4.5 / math.pi + (n2(d / 30, a * 0, 6) - .5) * .34, 1) - .5) * d * math.pi / 4.5 < 3.4 - d * .008) & (d > 22) & (d < 60 + 190 * h1(np.floor(a * 4.5 / math.pi + 20) * 5.3)); over(q, cr, "hole", 0, 0); over(q, cr & (n2(q.x / 13, q.y / 13, 9) > .48) & (np.abs(np.mod(a * 4.5 / math.pi + (n2(d / 30, a * 0, 6) - .5) * .34, 1) - .5) * d * math.pi / 4.5 < 1.7), "toxic", -.10, 0); over(q, d < 24, "toxic", np.where(d < 9, .02, np.where(d < 17, -.16, -.30)), 0); over(q, (d >= 24) & (d < 28), "hole", 0, 0)
    Ground(sc, "heartw")(rings, blotch(48, .62, -.08, 3), blotch(30, .66, .0, 12, "moss", where=lambda q: np.abs(q.c) > 100), speck(.014, -.12), aura([(6, 332)], "g_gild", 60, QM("heartw")), soft(.05), shade()).done(); sc.lamp(at(4, 334, 24), .45, 66, False, False)
    def amber(c, r, s): p = at(c, r); g = f"amb{c:.0f}_{float(r):.0f}"; sc.add(ball(p[0], p[1], 6 * s, 9 * s, 7 * s, 9 * s, 1, 16, 10), "ochre", g, "a", True, lambda R, N, P: dict(add=np.clip(.26 - np.hypot(P[:, 0] - p[0] + 3 * s, P[:, 2] - 10 * s) * .05 / s, -.12, .3)), ink=True, boost=.06); sc.lamp((p[0], p[1] - 14, 14), .26, 30, True, False)
    amber(-156, 176, 1.1); amber(158, 214, .9); amber(150, 456, 1.0); amber(-158, 520, 1.2); amber(162, 588, .9)
    def arm(c, r, f, L, sd): p = at(c, r); sc.add(tube([p + [-f * 30, 6, 6], p + [0, 3, 9], p + [f * L * .5, -5, 5], p + [f * L, 2, -2]], lambda v: 7.5 * (1 - v * .8), 10), "bark", f"arm{c}{r}", "r", True, lambda R, N, P: dict(add=np.where(np.sin(P[:, 0] * .3 + P[:, 1] * .7) > .6, .09, 0)), ink=True)
    arm(-176, 238, 1, 46, 1); arm(176, 262, -1, 40, 2); arm(-176, 436, 1, 44, 3); arm(176, 520, -1, 48, 4); arm(-150, 650, 1, 110, 5); arm(160, 656, -1, 104, 6)
    for i, (c, r) in enumerate(((-128, 158), (134, 172), (-134, 460), (138, 574))): toad(sc, c, r, .9, i, "red" if i % 2 else "dusk")
    for c, r, n in more(74, .75, 5, row=.8): (amber(c, r, 1.5) if n % 3 == 0 else toad(sc, c, r, 1.6, n, ("red", "dusk")[n % 2]) if n % 3 == 1 else arm(float(c), Real(r), 1 if n % 2 else -1, 60, n))


ALL1 = {k: v for k, v in list(globals().items()) if callable(v) and getattr(v, "__module__", "") == __name__ and k[-1] in "234"}
