"""Other rooms of the last five dungeons: <dungeon>2, 3 and 4 (4 is where its boss waits). Always drawn with their ways out."""
from props import *
QM = lambda m: (lambda q: q.m == MI[m])
def lozenge(w, a, b, joint="mortar", line=None, la=.0, seed=2.0, sy=1.0):
    """tiles laid cornerwise, two stones by turns"""
    def f(q):
        x, y = q.x, (q.y - Y(334)) * sy; u, v = (x + y) / w, (x - y) / w; i, j = np.floor(u), np.floor(v); fu, fv = u - i, v - j; t = h1(i * 13.7 + j * 31.3 + seed); dk = np.mod(i + j, 2) == 0; q.m = np.where(dk, MI[a], MI[b]); q.a = q.a + np.where(t < .3, -.07, np.where(t > .8, .07, 0)); e = np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) * w; q.a = np.where((np.minimum(1 - fu, fv) * w < 3) & (e >= 1.3), q.a + .07, q.a); jt = e < 1.3; q.m = np.where(jt, MI[line or joint], q.m); q.a = np.where(jt, la if line else 0, q.a); q.lp = np.column_stack([(i + j + 1) * w / 2, (i - j) * w / 2 / sy + Y(334), np.zeros(q.n)])
    return f
def molten(q, segs, w=5.0, rim="iron"):
    """narrow runs of hot metal let into the floor"""
    D = np.min([np.where(strip(q, a, b, w), 0, np.where(strip(q, a, b, w + 3.4), 1, 2)) for a, b in segs], axis=0); f = n2(q.x / 5, q.y / 9, 5); over(q, D == 1, rim, -.04, 0); over(q, D == 0, "lava", np.where(f > .60, .20, np.where(f < .38, -.24, 0)), 0)


# ================================================================== The Sealed Vault
RUNEL = lambda R, N, P: (lambda x, z: dict(mat=np.where((np.abs(np.hypot(x - 13, (z - 36)) - 9) < 1.4) | ((np.abs(x - 13) < 1.1) & (z > 14) & (z < 58)), MI["rune"], np.where((x < 3) | (z < 4), MI["gold"], MI["steelb"])), add=np.where((np.abs(np.hypot(x - 13, z - 36) - 9) < 1.4) | ((np.abs(x - 13) < 1.1) & (z > 14) & (z < 58)), -.10, -.06)))(R[:, 0], R[:, 2])
SIDEL = lambda R, N, P: dict(mat=np.where(np.abs(np.hypot(R[:, 0] - 32, R[:, 2] - 17) - 9) < 1.5, MI["rune"], np.where((R[:, 2] > 30) | (R[:, 2] < 3), MI["gold"], MI["steelb"])), add=np.where(np.abs(np.hypot(R[:, 0] - 32, R[:, 2] - 17) - 9) < 1.5, -.05, -.08))
def orbs(sc, mat="rune"):
    for sd, d in SIDES: sc.add(ball(sd * (CW() + 8), Y(G0), 51, 4.6, 4.6, 6.2), mat, f"orb{d}", "orb", True, ink=True, cast=False); sc.lamp((sd * (CW() - 10), Y(G0) - 26, 30), .45, 44, False, False)
def sealed_vault2(sc):
    """the treasury: what the seal was guarding"""
    key(sc, .19, .42); HX = rep([-118, 118]); stone_room(sc, "marble", hw=27, sp=48, holes=[(x, 32, 0, 26) for x in HX], shut="plate", lm="steelb", lp=RUNEL, side="plate", sm="steelb", sp_=SIDEL, tmat="stonegold", seed=6, ch=15, bw=30, rough=.7, torches=False, glow="g_blue"); orbs(sc)
    for x in HX: back(sc, x - 44, x + 44, 0, 74, "hole", 40); sc.add(ball(x, 22, 0, 34, 14, H(38), 1, 26, 10), "coin", f"hoard{x}", "h", True, coins(3, 4), ink=True, boost=-.08); [sc.add(ball(x + (RD(i * 3.3 + x) - .5) * 44, 9, H(6 + 16 * RD(i * 5.1)), 2.4, 2, 2.4, U=6, Vn=4), ("gemr", "rune", "shard")[i % 3], f"hoard{x}", f"g{i}", False, ink=True, line=.3) for i in range(7)]; bars(sc, x, 32, 58, 7, 0, (16, 40)); sc.lamp((x, -14, 34), .8, 50, True, False)
    for x in rep([-62, 62, -174, 174]): post(sc, x, 92, 8, 150, "marble", 20, 5, name=f"pil{x}", cap=False); sc.add(box(x - 9, x + 9, Y(92) - 9, Y(92) + 9, H(66), H(66) + 5), "gold", f"pil{x}", "band", False, ink=True, line=.5)
    def crest(q, d, a):
        over(q, d < 88, None, -.06); over(q, (d >= 78) & (d < 88), "gold", -.04, 0); over(q, (d >= 80) & (d < 86) & (np.mod(a * 14 / math.pi, 1) < .3), "steelb", -.1, 0); over(q, d < 78, "steelb", -.12, 0); dx, dy = q.x, q.y - Y(334)
        kx, ky = np.abs(dx), dy; bow = (np.hypot(kx, ky - 34) < 22) & ~(np.hypot(kx, ky - 34) < 12); shaft = (kx < 5) & (ky < 16) & (ky > -56); teeth = (dx > 0) & (dx < 20) & (((ky > -56) & (ky < -46)) | ((ky > -40) & (ky < -30))); over(q, bow | shaft | teeth, "gold", np.where(dx < 0, .10, -.02), 0); over(q, (np.abs(d - 72) < 1), "gold", -.1, 0)
    Ground(sc, "marble")(lozenge(56, "marble", "steelb", line="stonegold", la=-.10), blotch(44, .64, -.08, 3), speck(.008, .16), ell(crest), shade()).done()
    for i, (c, r, w, h) in enumerate(((-160, 126, 24, 13), (160, 126, 26, 14), (-166, 452, 16, 9), (164, 560, 18, 10), (166, 206, 13, 7))): heap(sc, c, r, w, h, i + 3, 4); sc.lamp(at(c, r, 22), .16, 34, True, False)
    coffer(sc, -150, 190, 1.25, 12); coffer(sc, 150, 452, 1.25, -14, "wood2"); coffer(sc, -152, 566, 1.2, 8, "wood", "iron", False); coffer(sc, 138, 176, 1.1, -20, "wood2", "iron")
    def urn(c, r, s, m): p = at(c, r); sc.add(lathe(p[0], p[1], 0, [(4 * s, 0), (8 * s, 7 * s), (8.4 * s, 12 * s), (4 * s, 18 * s), (5.4 * s, 21 * s), (.2, 21 * s)], 18), m, f"urn{c}_{r}", "u", True, lambda R, N, P: dict(add=np.where(np.abs(P[:, 2] - 11 * s) < 1.6, -.2, 0)), ink=True)
    urn(-172, 218, 1.0, "blue"); urn(172, 474, 1.0, "brass"); urn(-140, 470, .9, "brass")
    for i, x in enumerate(spread(58)): heap(sc, x, 664 + i % 2 * 6, 30, 17, i, 5)
    for c, r, n in aisle((262, 440, 618, 796), 150): post(sc, c, r, 11, 60, "marble", 20, n)
    for c, r, n in more(80, .75, 5, row=.8, c0=230): heap(sc, c, r, 20 + 8 * RD(n), 12, n, 4) if n % 3 else coffer(sc, c, r, 1.3, n * 37 % 40 - 20)


def sealed_vault3(sc):
    """the hall of wardens: stone knights that were told to keep watching"""
    key(sc, .18, .40); NXS = rep([-138, -78, 78, 138]); GLY = lambda R, N, P: (lambda x, z: (lambda on: dict(mat=np.where(on, MI["rune"], MI["marble"]), add=np.where(on, -.06, np.where((x < 2) | (z < 3), .10, -.02))))(((np.abs(x - 13) < 1.2) & (z > 12) & (z < 56)) | (np.abs(np.abs(x - 13) + np.abs(z - 34) * .7 - 9) < 1.2) | ((np.abs(z - 18) < 1.4) & (np.abs(x - 13) < 6))))(R[:, 0], R[:, 2])
    stone_room(sc, "marble", hw=27, sp=50, holes=[(x, 20, 0, 58) for x in NXS], shut="slab", lm="marble", lp=GLY, side="plate", sm="steelb", sp_=SIDEL, seed=16, ch=19, bw=36, rough=.6, torches=False, glow="g_blue", warm=False); orbs(sc)
    for i, x in enumerate(NXS): back(sc, x - 26, x + 26, 0, 96, "hole", 11); post(sc, x, 89, 13, 6, "steelb", 40, 2, name=f"pl{x}", cap=False); statue(sc, x, 1, 7, H(78) if F.k == 1 else 38, "granite", f"ward{x}", "sword", "rune"); sc.lamp((x, -26, 34), .36, 40, False, False)
    for x in rep([-46, 46]): bowl(sc, at(x, 100), 1.05 if F.k == 1 else .9, "bluefire", .5, 54, False, ph=x)
    def path(q):
        e = np.abs(q.c + .5); on = (e < 33) & (q.r > F.foot - 2); over(q, (e < 36) & (q.r > F.foot), None, -.10); over(q, on, "steelb", -.14 + (h1(np.floor((q.r - F.mid) / 34) * 3.7) - .5) * .06, 0); over(q, on & (np.abs(e - 29) < 1.1), "gold", -.04, 0); k = np.floor((q.r - F.mid + 17) / 34); lz = (q.r - F.mid + 17) - k * 34 - 17; g = lambda s: h1(k * 3.1 + s); lx = q.c + .5; over(q, on & (np.abs(lz + 17) < 1), "hole", 0, 0)
        gl = ((np.abs(lx - (g(1) - .5) * 14) < 1.3) & (np.abs(lz) < 9)) | ((np.abs(lz - (g(2) - .5) * 12) < 1.1) & (np.abs(lx) < 8)) | ((np.abs(np.abs(lx) + np.abs(lz) * 1.2 - 11) < 1.3) & (g(3) > .4)) | ((np.abs(lx + lz * .6 - 5) < 1.4) & (np.abs(lz) < 9) & (g(4) > .5)); over(q, on & gl & (np.abs(lx) < 16), "rune", np.where(np.abs(k) < 1, .0, -.16 - .02 * np.abs(k)), 0)
    Ground(sc, "marble")(slabs(38, 38, seed=9, rough=.07, merge=2, crack=.05, bevel=.07, mats_=("marble", "marble", "obsid")), blotch(44, .64, -.08, 3), path, speck(.008, .16), shade()).done()
    for r in (200, 334, 500): sc.lamp(at(0, r, 20), .20, 60, False, False)
    for i, (c, r) in enumerate(((-156, 178), (156, 178), (-156, 480), (156, 480))): post(sc, c, r, 10, 14, "marble", 40, 3, name=f"ped{c}_{r}"); bowl(sc, at(c, r, 19), .7, "bluefire", .34, 40, False, ph=i)
    def fallen(c, r, a): f = Fig(sc, at(c, r), rot("z", a), f"fal{c}"); f.add(ball(0, 0, 5, 15, 7, 6, 1, 16, 9), "granite", "b", True, worn(3)); f.add(ball(-18, 1, 5, 5, 5, 5), "granite", "h", True, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 1] - 1) < 3) & (np.abs(R[:, 0] + 20) < 1.4), MI["hole"], MI["granite"]))); f.add(box(6, 34, -9, -6.6, 1, 3), "granite", "s", False, boost=.08)
    fallen(-150, 572, 16); rubble(sc, -128, 590, 4, 6, "granite"); rubble(sc, 158, 584, 5, 9, "granite")
    for i, x in enumerate(rep([-150, -50, 50, 150])): post(sc, Real(x), 664, 14, 10, "steelb", 40, 2, name=f"bp{x}", cap=False); statue(sc, x, Y(664), 11, 58, "granite", f"back{x}", "sword")
    for c, r, n in aisle((250, 420, 590, 760), 132): post(sc, c, r, 13, 9, "steelb", 40, n, cap=False); statue(sc, c + 0.0, Y(r), 9, 62, "granite", f"st{c}_{float(r):.0f}", "sword", "rune" if n % 3 == 0 else None)


def sealed_vault4(sc):
    """the broken seal: what was under it is climbing out as crystal, and the Rune Golem stands over the hole"""
    key(sc, .17, .39); HX = rep([-140, 140]); PL = lambda R, N, q: dict(mat=np.where(np.abs(np.abs(R[:, 0]) - 13) < 1.3, MI["arcane"], np.where((R[:, 2] < 4) | (np.abs(R[:, 0]) < 2), MI["gold"], MI["steelb"])), add=np.where(np.abs(np.abs(R[:, 0]) - 13) < 1.3, -.08, np.where((np.mod(R[:, 2], 19) < 1.2), -.2, -.04)))
    stone_room(sc, "marble", hw=27, sp=50, holes=[(x, 24, 0, 40) for x in HX], shut="slide", lm="steelb", lp=PL, side="plate", sm="steelb", sp_=SIDEL, seed=26, ch=15, bw=30, torches=False, glow="g_violet", warm=False); orbs(sc, "arcane"); k = 1 if F.k == 1 else .62
    for x in HX: back(sc, x - 32, x + 32, 0, 74, "hole", 20); crystal(sc, x, 90, 1.5 * k, int(abs(x)), "arcane", 0, .7, 62); crystal(sc, x + (24 if x < 0 else -24), 97, .9 * k, 7, "shard")
    for i, x in enumerate(rep([-88, 90, -182, 180])): crystal(sc, x, 97, (.9 + .3 * RD(i)) * k, 20 + i, "shard" if i % 2 else "arcane", 0, .34, 40)
    CR = lambda R, N, P: None
    def seal(q, d, a):
        k = np.mod(a / (2 * math.pi) * 7 + .3, 7); s = np.floor(k); off = (h1(s * 3.7) - .3) * 15; ang = h1(s * 5.1) * .12; d2 = d - off; a2 = a + ang; w = np.minimum(k - s, 1 - k + s) * 2 * math.pi / 7 * d; gap = 4 + 7 * h1(s * 7.7) - d * .02; crk = (w < gap * .5 + (n2(q.x / 8, q.y / 8, 5) - .5) * 5) & (d < 150) | (d < 30 + (n2(q.x / 11, q.y / 11, 6) - .5) * 14); on = (d2 < 102) & ~crk
        over(q, d < 126, None, -.10); over(q, on, "steelb", -.14 + (h1(s * 2.3) - .5) * .10, 0); over(q, on & (d2 >= 92) & (d2 < 100), "steelb", .04, 0); over(q, on & (np.abs(d2 - 89) < 1.2), "gold", -.04, 0); gl = on & (d2 >= 64) & (d2 < 80) & (np.mod(a2 * 11 / math.pi, 1) < .16 + .30 * h1(np.floor(a2 * 11 / math.pi) * 3.7 + np.floor(d2 / 4))); over(q, gl, "gold", -.04, 0); over(q, on & ((np.abs(d2 - 61) < 1.1) | (np.abs(d2 - 83) < 1.1)), "gold", -.12, 0); over(q, on & (w < gap * .5 + 3.5), None, .16, 1)
        v = n2(q.x / 9, q.y / 9, 9); over(q, crk, "arcane", np.where(d < 14, .22, np.where(v > .56, -.04, np.where(d > 104, -.34, -.18))), 0); over(q, crk & (w > gap * .34) & (d > 34), "hole", 0, 0)
    Ground(sc, "marble")(slabs(58, 70, seed=33, rough=.08, merge=2, crack=.5, bevel=.06), blotch(40, .60, -.09, 5), speck(.008, .16), aura([(-140, 108), (140, 108), (0, 334), (-156, 214), (154, 470)], "g_violet", 62, QM("marble")), ell(seal), shade()).done()
    sc.lamp(at(0, 334, 30), .55, 84, False, False)
    for q, v, r, L in ((-1, -1, 176, .62), (1, -1, 176, .34), (-1, 1, 508, .40), (1, 1, 508, .66)): a, b = at(q * 172, r, 3), at(q * 74, 334 + v * 36, 3); links(sc, a, a + (b - a) * L, 4.4, 1.35, "silver", f"ch{q}{v}", -.24)
    def pylon(c, r, h=24, lean=0): post(sc, c, r, 9, h, "marble", 40, 3, name=f"pyl{c}_{r}", broken=True)
    for q in (-1, 1): pylon(q * 164, 172, 20); pylon(q * 164, 520, 14); rubble(sc, q * 150, 184 if q > 0 else 532, 4, q + 5, "marble")
    for i, (c, r, s) in enumerate(((-156, 214, .8), (154, 470, .85), (160, 250, .5), (-158, 440, .55), (-150, 590, .7), (156, 600, .6))): crystal(sc, c, r, s, 40 + i, "shard" if i % 2 else "arcane", 0, .34, 40)
    def drift(c, r, h, s, sd): p = at(c, r); sc.add(move(ball(0, 0, 0, 7 * s, 5 * s, 4 * s, .8, 7, 4), p[0], p[1], h, R=rot("y", sd * 40) @ rot("z", sd * 60)), "steelb", f"dr{sd}", "d", False, ink=True, boost=.06)
    for i, (c, r, h, s) in enumerate(((-34, 296, 20, 1.0), (40, 306, 26, .8), (22, 372, 16, 1.1), (-46, 366, 24, .7), (4, 270, 32, .7))): drift(c, r, h, s, i)
    for i, x in enumerate(spread(52)): crystal(sc, x, 666, .8 + .7 * RD(i * 3.3), 70 + i, "shard" if i % 3 else "arcane", 0, .30, 40)
    for c, r, n in more(78, .8, 5, row=.8): crystal(sc, c, r, .8 + .6 * RD(n), n, "shard") if n % 4 else post(sc, c, r, 11, 26, "marble", 20, n, broken=True)


# ================================================================== The Deep Forge
def deep_forge2(sc):
    """the old workings: rails, timber and a seam nobody finished digging"""
    key(sc, .18, .40); t = ease(way("n")); begin(sc, 0, 27)
    def seam(R, N, P):
        q = h1(np.floor(P[:, 0] / 9 + np.floor(P[:, 2] / 12) * .5) * 3.1 + np.floor(P[:, 2] / 12) * 7.7); v = np.abs(n2(P[:, 0] / 40, P[:, 2] / 26, 6) - .5) < .030; g = h1(np.floor(P[:, 0] / 2) * 3.3 + np.floor(P[:, 2] / 2.4) * 7.1); on = v & (g > .42); return dict(mat=np.where(on, MI["coin"], MI["basalt"]), add=np.where(on, -.04 + (g - .5) * .3, np.where(q < .26, -.14, np.where(q > .78, .09, 0))))
    cliff(sc, "basalt", 31, 38, amp=20, seed=9, paint=seam, step=12); RL = lambda P, d, r: (lambda u: dict(mat=np.where(np.abs(np.abs(u) - 11) < 1.6, MI["steel"], np.where((np.mod(P[:, 1], 15) < 6) & (np.abs(u) < 18), MI["wood"], MI["earth"])), add=np.where(np.abs(np.abs(u) - 11) < 1.6, -.10, -.06) - d * 1.0))(P[:, 0])
    passage(sc, 0, 27, "earth", drop=0, step=96, dark=.95, top=90, fn=RL); [sc.lamp((0, y, 34), .14 + .5 * t, 46, True, False) for y in (24, 64)]; top = H(66) if F.k == 1 else 42
    for q in (-1, 1): sc.add(box(q * 34 - 5, q * 34 + 5, -12, -2, 0, top), "wood", "prop", f"p{q}", False, planks(20, "x", "z", 7, 1, "wood", 60, False), ink=True, boost=.06); sc.add(tube([(q * 30, -7, top - 18), (q * 16, -7, top)], 3, 7, bend=False), "wood", "prop", f"br{q}", False, ink=True, boost=.04)
    sc.add(box(-46, 46, -14, -1, top, top + 9), "wood", "prop", "beam", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.10); north_leaves(sc, 0, 29, top, t, "wood", y=-2)
    for x in rep([-120, 124]): [sc.add(box(x + q * 26 - 3.4, x + q * 26 + 3.4, -16, -9, 0, H(88)), "wood", f"set{x}", f"p{q}", False, planks(20, "x", "z", 7, 1, "wood", 60, False), ink=True, boost=.02) for q in (-1, 1)]; sc.add(box(x - 36, x + 36, -17, -8, H(88), H(88) + 7), "wood", f"set{x}", "b", False, planks(20, "z", "x", 5, CE, "wood", 70), ink=True, boost=.07)
    def lampp(x, y, z, i=.7): sc.add(box(x - 3.4, x + 3.4, y - 3, y + 3, z - 6, z + 4), "black", f"lan{x:.0f}{y:.0f}", "f", False, ink=True, boost=.2, line=.4); sc.add(box(x - 2, x + 2, y - 3.8, y - 3, z - 4, z + 2), "flame", f"lan{x:.0f}{y:.0f}", "flame", False, ink=False, cast=False); sc.lamp((x, y - 14, z), i, 58, True, False)
    for x in rep([-120, 124]): lampp(x, -18, H(76))
    lampp(-34, -18, top - 14, .5); lampp(34, -18, top - 14, .5)
    def rails(q):
        dx, dy = q.c + .5, (q.r - M(336)) * 1.0; d0 = np.hypot(dx, dy * 1.5)
        for u, v, lim in ((dy * 1.3, q.c, (np.abs(q.c) > 30)), (dx, q.r, (d0 > 34))): sl = (np.mod(v, 14) < 6) & (np.abs(u) < 19) & lim; over(q, (np.abs(u) < 22) & lim, "earth", -.10, 0); over(q, sl, "wood", np.where(np.mod(v, 14) < 1, .10, -.08), 0); [over(q, (np.abs(u - e) < 1.9) & lim, "steel", np.where(u - e < -.6, .06, -.22), 0) for e in (-11, 11)]
        over(q, d0 < 40, "hole", 0, 0); over(q, d0 < 37, "iron", np.where(d0 > 34, .14, -.04 + (np.mod(np.arctan2(dy, dx) * 4 / math.pi, 1) < .06) * -.14), 0); [over(q, (np.abs(dx - e) < 1.9) & (d0 < 34), "steel", -.02, 0) for e in (-11, 11)]; over(q, (np.abs(d0 - 28) < 1) , "hole", 0, 0)
    Ground(sc, "basalt")(crazy(44, 46, 8, .08, w=1.1, bevel=.06), blotch(46, .56, .0, 3, "earth"), blotch(40, .62, -.09, 7), rails, art([["..x.", ".xm.", "xmo.", ".o.."], [".x", "xo"]], 40, 30, .30, 5, {"x": ("coin", -.04), "m": ("coin", -.22), "o": (None, -.16)}, lambda q: np.abs(q.c) > 60), pebbles(.55), speck(.02, -.13), shade()).done()
    edge(sc, lambda c, r, i, sd: boulder(sc, Real(float(c) + sd * 3), r if not isinstance(r, Real) else r, 13 + 5 * RD(i * 3.3), i + 3, "basalt", 1.2, boost=.05), 23, 108, 660, 10, 6) if False else None
    for sd, d in SIDES:
        for i, r in enumerate(range(108, 690, 23)): (290 < r < 384) or boulder(sc, Real(sd * (CW() + 12 + 6 * RD(i * 3.1))), r, 14 + 5 * RD(i * 3.3 + sd), i * 2 + (sd > 0), "basalt", 1.2, boost=.05)
        for r in (G0, G1): post(sc, Real(sd * (CW() + 7)), Real(M(r)), 6, 46, "wood", 40, 5, name=f"jamb{d}{r}")
        lampp(sd * (CW() + 2), Y(G0) - 9, 38, .4)
    side_leaves(sc, "wood", 34)
    def cart(c, r, a, full=True):
        f = Fig(sc, at(c, r), rot("z", a), f"cart{c}"); f.add(loft([(6, 11, 8, 0, 0, 6), (19, 15, 11, 0, 0, 6), (19.2, 13.4, 9.6, 0, 0, 6), (15, 12.6, 8.8, 0, 0, 6)], 28), "iron", "b", False, worn(4), boost=.05); [f.add(move(ring((0, 0, 0), 3.8, 1.5, "y", 14), x, y, 4), "steel", f"w{x}{y}", False, line=.4, boost=-.05) for x in (-8, 8) for y in (-8.5, 8.5)]
        if full: [f.add(ball((RD(i * 3.1 + c) - .5) * 18, (RD(i * 5.3 + c) - .5) * 11, 18 + 4 * RD(i), 4.6, 4.2, 4, .9, 7, 5), "coin" if i % 3 == 0 else "basalt", f"o{i}", False, line=.5, boost=.02) for i in range(9)]
    cart(-84, 334, 0); cart(4, 556, 86); cart(150, 186, 24)
    for i, (c, r) in enumerate(((-152, 194), (152, 470), (-148, 548))): rubble(sc, c, r, 6, i * 7 + 3, "basalt", 6)
    f = Fig(sc, at(-124, 446), rot("z", 30), "pick"); f.add(tube([(-15, 0, 2), (15, 0, 2)], 1.3, 7, bend=False), "wood", "h"); f.add(tube([(13, -11, 2), (16, 0, 2.6), (13, 11, 2)], lambda v: 2.0 * math.sin(math.pi * min(max(v, .1), .9)) + .3, 8), "steel", "hd", boost=-.08)
    for i, x in enumerate(spread(50)): boulder(sc, Real(x), 668, 14 + 5 * RD(i), i + 30, "basalt", 1.1, boost=.05)
    for c, r, n in more(64, .8, 5, row=.8): boulder(sc, c, r, 12 + 9 * RD(n), n, "basalt", 1.2, boost=.05) if n % 4 else cart(c, r, n * 31 % 60)


def deep_forge3(sc):
    """the foundry: two crucibles always pouring, the floor cut to carry it"""
    key(sc, .17, .38); HX = rep([-116, 116]); SH = lambda R, N, q: dict(mat=np.where(R[:, 2] < 4, MI["brass"], MI["iron"]), add=np.where((np.abs(np.mod(R[:, 0] + 34, 12) - 6) < 1.1) & (np.abs(np.mod(R[:, 2], 14) - 7) < 1.1), .22, np.where(np.mod(R[:, 2], 14) < 1.2, -.2, .02)))
    stone_room(sc, "brickd", hw=27, sp=48, holes=[(x, 38, 0, 30) for x in HX], shut="slide", lm="iron", lp=SH, side="plate", sm="iron", tmat="iron", seed=12, ch=9, bw=18, fl="plate"); k = 1 if F.k == 1 else .60
    for x in HX:
        back(sc, x - 48, x + 48, 0, 84, "fire", 30, lambda R, N, P: dict(add=np.clip(.16 - (P[:, 2] - 8) * .012 / F.k + (n2(P[:, 0] / 6, P[:, 2] / 7, 3) - .5) * .4, -.5, .30))); sc.lamp((x, -36, 30), 1.0, 74, True, False); z = 40 * k; g = f"cruc{x}"
        sc.add(move(lathe(0, 0, 0, [(9 * k, -13 * k), (15 * k, -5 * k), (17 * k, 9 * k), (15 * k, 9 * k), (13 * k, 5 * k), (.2, 5 * k)], 24), x, 6, z, R=rot("x", 24)), "iron", g, "pot", True, worn(4), ink=True, boost=.06); sc.add(move(lathe(0, 0, 0, [(14 * k, 6.4 * k), (.2, 6.6 * k)], 20), x, 6, z, R=rot("x", 24)), "lava", g, "melt", True, lambda R, N, P: dict(add=np.full(len(R), .16)), cast=False); [links(sc, (x + q * 17 * k, 6, z + 6 * k), (x + q * 17 * k, 6, H(120)), 3, 1, "iron", f"cc{x}{q}", .04) for q in (-1, 1)]
        sc.add(tube([(x, -8 * k, z + 2), (x, -14 * k, z - 6), (x, -17 * k, z * .4), (x, -18 * k, 0)], lambda v: (4.4 - 1.0 * v) * k + .6, 10), "lava", f"pour{x}", "f", True, lambda R, N, P: dict(add=np.where(n2(P[:, 0] / 2, P[:, 2] / 9, 4) > .55, .28, .06)), ink=True, cast=False, line=9)
    for i, x in enumerate(rep([-62, 62])): gear(sc, x, -4, H(76), 15 if F.k == 1 else 8, 10, "iron", f"g{x}", .1 * i + t_(sc)); gear(sc, x + (19 if x < 0 else -19) * (.7 if F.k < 1 else 1), -3, H(100), 9 if F.k == 1 else 6, 8, "brass", f"h{x}", .3 - t_(sc))
    X = 116; sg = [((-X, 92), (-X, 196)), ((X, 92), (X, 196)), ((-X, 196), (-58, 262)), ((X, 196), (58, 262)), ((-58, 406), (-X, 470)), ((58, 406), (X, 470)), ((-X, 470), (-X, 720)), ((X, 470), (X, 720))]
    def works(q): molten(q, sg, 5.4)
    def heart(q, d, a):
        over(q, d < 104, None, -.08); r0 = 92; on = (d >= r0 - 5) & (d < r0 + 5); ri = (d >= r0 - 9) & (d < r0 + 9) & ~on; over(q, ri, "iron", np.where(q.y > Y(334), .06, -.10), 0); f = n2(q.x / 6, q.y / 6, 5); over(q, on, "lava", np.where(f > .60, .20, np.where(f < .38, -.24, 0)), 0); over(q, d < r0 - 9, "iron", -.08, 0); jt = (d < r0 - 9) & ((np.abs(np.mod(a * 4 / math.pi, 1) - .5) * d < 1.6) | (np.abs(d - 54) < 1.1) | (np.abs(d - 24) < 1.1)); over(q, jt, "hole", 0, 0); bolt = (d > 60) & (d < 66) & (np.abs(np.mod(a * 8 / math.pi, 1) - .5) < .07); over(q, bolt, "steel", .1, 0)
        dx, dy = q.x, q.y - Y(334); an = ((np.abs(dx) < 24) & (dy > 8) & (dy < 20)) | ((np.abs(dx) < 11) & (dy > -12) & (dy < 9)) | ((np.abs(dx) < 19) & (dy > -24) & (dy < -11)) | ((dx < -22) & (dx > -36) & (np.abs(dy - 15) < 5 * (1 - (-dx - 22) / 16))); over(q, an & (d < 50), "brass", np.where(dy > 16, .10, -.10), 0)
    Ground(sc, "brickd")(slabs(20, 34, seed=17, rough=.09, crack=.06, merge=2), blotch(44, .62, -.09, 3), blotch(30, .66, -.06, 8), works, ell(heart), speck(.014, -.13), shade()).done()
    for a, b in ((-X, 150), (X, 150), (-84, 230), (84, 230), (-X, 560), (X, 560), (-60, 280), (60, 280), (-60, 390), (60, 390)): sc.lamp(at(a, b, 12), .34, 34, True, False)
    def moulds(c, r, sd): f = Fig(sc, at(c, r), rot("z", sd * 9 - 14), f"mld{c}"); f.add(box(-15, 15, -9, 9, 0, 6), "stone", "b", False, worn(sd)); [f.add(box(x - 3.6, x + 3.6, -6, 6, 5.6, 6.6), "lava" if (i + sd) % 3 else "steel", f"i{i}", False, lambda R, N, P: dict(add=np.full(len(R), -.16)), line=.4, cast=False) for i, x in enumerate((-9.6, 0, 9.6))]
    moulds(-160, 214, 1); moulds(160, 452, 2); moulds(156, 226, 3)
    def ingots(c, r, sd): [sc.add(move(loft([(0, 8, 3.6, 0, 0, 6), (4.4, 6.6, 2.4, 0, 0, 6)], 16), *at(c, r) + [x, y, z]), ("brass", "steel")[sd % 2], f"ing{c}", f"i{z}{x}", False, ink=True, line=.4, boost=-.02) for x, y, z in ((-9, 0, 0), (9, 0, 0), (0, 0, 4.4), (-9, 9, 0), (9, 9, 0))]
    ingots(-158, 446, 1); ingots(158, 580, 2); ingots(-160, 570, 3); barrel_(sc, C(164, 178), 178, "qb")
    for x in rep([-150, 150]): post(sc, x, 660, 16, 34, "brickd", 9, 5, name=f"fp{x}")
    for i, x in enumerate(rep([-60, 60])): bowl(sc, at(x, 660), 1.2, "flame", .5, 56, True, ph=i)
    for c, r, n in aisle((300, 470, 640, 810), 150): post(sc, c, r, 13, 70, "brickd", 9, n)
    for c, r, n in aisle((385, 725), 150, 225): bowl(sc, at(c, r), 1.3, "flame", .5, 62, True, ph=n)
def t_(sc): return way("n") * 2.2


def deep_forge4(sc):
    """the throne the dwarves left: two carved kings, still burning behind the eyes"""
    key(sc, .19, .42); RL = lambda R, N, P: (lambda x, z: (lambda ham: dict(mat=np.where(ham | (x < 2.6) | (z < 4), MI["gold"], MI["iron"]), add=np.where(ham, .06, np.where(np.mod(z, 22) < 1.3, -.2, .0))))(((np.abs(x - 13) < 9) & (np.abs(z - 48) < 5)) | ((np.abs(x - 13) < 1.8) & (z > 16) & (z < 48))))(R[:, 0], R[:, 2])
    stone_room(sc, "kingfl", hw=27, sp=50, shut="plate", lm="iron", lp=RL, side="plate", sm="iron", sp_=lambda R, N, P: dict(mat=np.where((R[:, 2] > 30) | (R[:, 2] < 3) | (np.abs(R[:, 0] - 32) + np.abs(R[:, 2] - 17) < 8), MI["gold"], MI["iron"])), tmat="stonegold", seed=7, ch=22, bw=40, rough=.7); k = 1 if F.k == 1 else .56
    def king(x):
        g = f"king{x}"; p = lambda a, b, c: (x + a * k, b, c * k); st = lambda R, N, P: dict(add=np.where(h1(np.floor(P[:, 0] / 3) * 3.3 + np.floor(P[:, 2] / 3) * 7.1) > .9, -.10, 0)); braid = lambda R, N, P: (lambda u, z: dict(mat=np.where((np.abs(z - 20 * k) < 2.2 * k) | (np.abs(z - 9 * k) < 1.6 * k), MI["gold"], MI["stonegold"]), add=np.where(np.mod(u, 11) < 1.5, -.24, np.where(np.mod(z + np.abs(np.mod(u, 11) - 5.5) * .9, 7) < 1.6, -.10, .02))))((P[:, 0] - x) / k + 55, P[:, 2])
        sc.add(slab([(x + a * k, z * k) for a, z in ((-31, 52), (-27, 18), (-16, 4), (0, -1), (16, 4), (27, 18), (31, 52))], 26 * k), "stonegold", g, "beard", False, braid, ink=True); sc.add(ball(*p(0, -4, 64), 28 * k, 18 * k, 26 * k, 1.1, 24, 16), "kingfl", g, "head", True, st, ink=True, boost=.06); sc.add(ball(*p(0, -21, 60), 6.4 * k, 7 * k, 9 * k, 1, 12, 9), "kingfl", g, "nose", True, st, ink=True, boost=.10)
        [sc.add(tube([p(q * 2, -23, 50), p(q * 14, -22, 47), p(q * 25, -17, 38)], lambda v: (5.4 - 3.4 * v) * k, 9), "stonegold", g, f"mus{q}", True, ink=True, boost=.06) for q in (-1, 1)]; [sc.add(tube([p(q * 3, -20, 75), p(q * 13, -20, 79), p(q * 24, -14, 73)], 3.4 * k, 8), "stonegold", g, f"brow{q}", True, ink=True, boost=.08) for q in (-1, 1)]; [sc.add(ball(*p(q * 12, -19, 69), 5.2 * k, 3 * k, 3.6 * k, U=10, Vn=7), "fire", g, f"eye{q}", True, lambda R, N, P: dict(add=np.full(len(R), .16)), cast=False) for q in (-1, 1)]
        sc.add(ball(*p(0, -2, 84), 30 * k, 19 * k, 22 * k, 1.1, 24, 14), "iron", g, "helm", True, worn(3), ink=True, boost=.06); sc.add(loft([(82 * k, 31.5 * k, 20.5 * k, x, -2, 2.2), (89 * k, 31.5 * k, 20.5 * k, x, -2, 2.2)], 28), "gold", g, "band", False, ink=True, line=.5, boost=.02); sc.add(box(x - 3 * k, x + 3 * k, -25 * k, -12, 74 * k, 104 * k), "gold", g, "guard", False, ink=True, line=.6, boost=.04); sc.lamp((x, -46, 58 * k), .85, 64, True, False)
    [king(x) for x in rep([-116, 116])]
    for x in rep([-58, 58, -176, 176]): post(sc, x, 92, 10, 150, "kingfl", 24, 5, name=f"pil{x}", cap=False); [sc.add(box(x - 11, x + 11, Y(92) - 11, Y(92) + 11, z, z + 4), "gold", f"pil{x}", f"b{z}", False, ink=True, line=.5) for z in (H(30), H(84))]
    def knot(q, d, a):
        over(q, d < 106, None, -.10); over(q, d < 100, "basalt", -.06, 0); rn = lambda r, w=2.0: np.abs(d - r) < w; over(q, rn(99, 3.4), "gold", .02, 0); w1 = np.abs(d - (78 + 12 * np.sin(a * 8))) < 3.0; w2 = np.abs(d - (78 - 12 * np.sin(a * 8))) < 3.0; up = np.mod(a * 4 / math.pi, 1) < .5; over(q, w1 | w2, "gold", np.where(w1 == up, .06, -.12), 0); over(q, rn(57, 1.6), "gold", -.02, 0); dx, dy = q.x, q.y - Y(334); ham = ((np.abs(dx) < 34) & (np.abs(dy - 24) < 15)) | ((np.abs(dx) < 5) & (dy < 24) & (dy > -48)); ed_ = ((np.abs(dx) < 37) & (np.abs(dy - 24) < 18.5)) | ((np.abs(dx) < 8) & (dy < 24) & (dy > -51)); over(q, ed_ & (d < 55), "hole", 0, 0); over(q, ham & (d < 55), "gold", np.where(dy > 32, .12, np.where(np.abs(dx) > 25, -.08, .0)), 0)
    def border(q):
        for c in (150 + F.dx,): u = np.abs(np.abs(q.c + .5) - c); z = np.abs(np.mod(q.r, 26) - 13); over(q, u < 11, "basalt", -.06, 0); over(q, (np.abs(u - 10) < 1.1) | ((np.abs(u * 1.2 - z) < 1.6) & (u < 10)), "gold", -.08, 0)
    Ground(sc, "kingfl")(slabs(60, 60, seed=5, rough=.06, merge=2, crack=.16, bevel=.07), blotch(46, .64, -.08, 3), border, ell(knot), speck(.01, -.12), shade()).done()
    for i, (c, r) in enumerate(((-162, 142), (162, 142), (-162, 456), (162, 456))): post(sc, c, r, 10, 9, "kingfl", 40, 3, name=f"ped{c}_{r}"); bowl(sc, at(c, r, 14), 1.0, "flame", .62 if r < 200 else .4, 58, True, ph=i)
    f = Fig(sc, at(-146, 566), rot("z", 24), "axe"); f.add(tube([(-22, 0, 2), (22, 0, 2)], 1.6, 8, bend=False), "wood", "h"); f.add(slab([(10, 3), (20, 14), (26, 8), (27, 0), (26, -8), (20, -14), (10, -3)][::-1], 2.4, "xy") if False else move(slab([(-7, -2), (-13, 13), (0, 17), (13, 13), (7, -2)], 2.4), 16, 0, 2, R=rot("x", 90) @ rot("y", 90)), "steel", "bl", False, boost=-.06); shield_ = at(152, 580); sc.add(lathe(shield_[0], shield_[1], 0, [(14, 0), (14, 2), (12, 3.4), (4, 5.4), (.2, 6)], 24), "iron", "shl", "s", True, lambda R, N, P: (lambda d: dict(mat=np.where((d > 11.5) | (d < 3.4) | (np.abs(np.mod(np.arctan2(P[:, 1] - shield_[1], P[:, 0] - shield_[0]) * 2 / math.pi, 1) - .5) < .08), MI["gold"], MI["iron"])))(np.hypot(P[:, 0] - shield_[0], P[:, 1] - shield_[1])), ink=True)
    rubble(sc, 146, 566, 4, 7, "kingfl"); rubble(sc, -150, 600, 4, 9, "kingfl")
    for x in rep([-120, 0, 120]): post(sc, x, 662, 22, 16, "kingfl", 24, 4, name=f"st{x}")
    for x in rep([-60, 60]): bowl(sc, at(x, 660), 1.2, "flame", .5, 56, True, ph=x)
    for c, r, n in aisle((262, 440, 618, 796), 150): post(sc, c, r, 14, 80, "kingfl", 24, n); sc.add(box(c - 15.0, c + 15.0, Y(r) - 15, Y(r) + 15, 44, 48), "gold", f"post{c:.0f}_{float(r):.0f}", "band", False, ink=True, line=.5) if c == int(c) else None
    for c, r, n in aisle((350, 706), 150, 225): bowl(sc, at(c, r), 1.3, "flame", .5, 62, True, ph=n)


ALL2 = {k: v for k, v in list(globals().items()) if callable(v) and getattr(v, "__module__", "") == __name__ and k[-1] in "234"}
