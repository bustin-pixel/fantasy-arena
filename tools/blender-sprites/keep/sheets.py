"""What Quests, the Commander, the Profile and the Settings stand on. MOCKUP.
RUN  bash keep.sh sheets board | board_w      the notice board: 195 x 422, 540 x 304
     bash keep.sh sheets table                the War Table, 195 x 104
     bash keep.sh sheets frame                the portrait's wall, 195 x 132; the opening is 60 x 66 at column 68, row 20
     bash keep.sh sheets works                the keep's clockwork, 195 x 74"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *
from panels import bands_clear
from plates import gear
mats({"chart": (ladder("b89a68"), ladder("a0906e", 0)), "inkm": ("0e0c0a 1c1512 2c211a 3c2e24 4c3b2e 5c4838", None), "shingle": (ladder("3d3a48"), ladder("38404e", 0)), "redp": (ladder("7e2824"), ladder("6c2a33", 0)), "bluep": (ladder("2c4c80"), ladder("2a4a80", 0)), "bronze": (ladder("6e452a"), ladder("5a4238", 0)), "thatch": (ladder("4a3427"), ladder("3d3436", 0)), "crow": ("07070b 0d0e14 161923 232836 3a4356 5b6a84", None)})


def board(W, H):
    """an oak notice board under a little shingled roof, a lantern at each end"""
    def fn(sc, ph=0):
        sc.R0 = H; sc.amb, sc.key_i = .10, .03; Z = lambda r: (H - r) / sc.ce; h = W / 2; e = h - 1; beam0, beam1 = Z(38), Z(57)
        sc.add(box(-h + 8, h - 8, 3, 6, Z(H + 4), beam1), "wood", "back", "boards", False, planks(13.4, "x", "z", 7, .9, "wood", 150), ink=False, boost=-.12)
        for q in (-1, 1):
            a, b = sorted((q * e, q * (h - 10))); sc.add(box(a, b, -6, 6, Z(H + 6), beam0 + 2), "wood", "frame", f"post{q}", False, planks(9, "x", "z", 3 + q, .9, "wood", 190), ink=True, boost=.05)
            n = 0; r = 96
            while r < H - 30: sc.add(box(q * (h - 5.5) - 5.4, q * (h - 5.5) + 5.4, -7.4, 6, Z(r + 7), Z(r)), "black", "frame", f"hoop{q}{n}", False, lambda R, N, P, r=r: dict(add=np.where((np.abs(R[:, 0] - q * (h - 5.5)) < 1.2) & (np.abs(R[:, 2] - Z(r + 3.5)) < 1.2), .34, 0)), ink=True, boost=.12, line=.5); r += 116; n += 1
        sc.add(box(-e, e, -8, 6, beam1, beam0), "wood", "frame", "beam", False, planks(20, "z", "x", 5, .9, "wood", 170), ink=True, boost=.12)
        sc.add(box(-e, e, -7, 6, Z(H + 6), Z(H - 9)), "wood", "frame", "foot", False, planks(12, "z", "x", 9, .9, "wood", 130), ink=True, boost=.06)
        # the roof: two slopes of shingles, a carved board along each edge
        top, eave = Z(4), Z(33); half = min(h, 97.5)
        if h < 98:
            sc.add(slab([(-half + 4, Z(41)), (-half + 4, eave - 2), (0, top - 6), (half - 4, eave - 2), (half - 4, Z(41))], 4), "thatch", "gable", "gable", False, planks(8, "z", "x", 3, .9, "thatch", 60), ink=True, boost=.02)
            for q in (-1, 1):
                for j in range(2, -1, -1):
                    for i in range(9):
                        t0, t1 = i / 9, (i + 1.02) / 9; x0, x1 = q * half * t0, q * half * t1; z0, z1 = top + (eave - top) * t0 - j * 4.6, top + (eave - top) * t1 - j * 4.6; p = [(x0, z0), (x1, z1), (x1, z1 - 5.6), (x0, z0 - 5.6)]; sc.add(move(slab(p if q > 0 else [p[1], p[0], p[3], p[2]], 4), 0, -4 - (2 - j) * 2.2, 0), "shingle", "roof", f"s{q}{j}{i}", False, lambda R, N, P, i=i, j=j, q=q: dict(add=np.full(len(R), (float(h1(i * 3.7 + j * 9.1 + q * 2.3)) - .5) * .34)), ink=True, boost=.12 - j * .05, line=.5)
            skull(sc, 0, -9, top - 17, 1.0, "crest")
        if h > 98:                                                                    # wide: one long straight eave
            for j in range(3):
                for i in range(int(W / 11) + 1): x = -h + i * 11 + (j % 2) * 5.5 - 6; sc.add(box(x, x + 10.6, -6 - j * 3.4, 4, Z(17 + j * 7), Z(8 + j * 7)), "shingle", "roof", f"s{j}{i % 2}", False, lambda R, N, P, i=i, j=j: dict(add=np.full(len(R), (float(h1(i * 3.7 + j * 9.1)) - .5) * .30 - j * .03)), ink=True, boost=.08, line=.5)
        # iron lanterns under the eaves
        for q in (-1, 1): x = q * (h - 11); lantern(sc, x, -15, Z(70), 12); sc.lamp((x - q * 6, -24, Z(72)), .82, 50); sc.lamp((x - q * 34, -46, Z(98)), .26, 84, False)
        sc.lamp((0, -120, Z(150)), .24, 230, True, False); sc.lamp((0, -120, Z(320)), .20, 230, True, False); sc.lamp((0, -60, Z(30)), .34, 90, True, False)
        if H > 520: sc.lamp((0, -120, Z(540)), .24, 200, True, False)
    return fn


def table(sc, ph=0):
    """the war table by candlelight: a chart of the lands, its pieces set out, a dagger stuck in the middle"""
    sc.R0 = 84; sc.amb, sc.key_i = .11, .08
    sc.add(box(-120, 120, -8, 190, -4, 0), "wood", "table", "top", False, planks(15, "y", "x", 6, 1.0, "wood", 120), boost=-.02); sc.add(box(-120, 120, -10, -7.8, -14, .8), "black", "table", "edge", False, lambda R, N, P: dict(add=np.where((np.mod(np.floor(R[:, 0] + 300), 14) < 2) & (np.abs(R[:, 2] + 3) < 1.1), .34, 0)), ink=True, boost=.12)
    # the chart
    def chart(R, N, P):
        x, y = R[:, 0], R[:, 1]; n = vnoise(x / 23, y / 21, 5) * .7 + vnoise(x / 8, y / 8, 15) * .3; coast = np.abs(n - .47) < .018; sea = n < .45; edge = (np.abs(x) > 56) | (y < 9) | (y > 105); m = np.where(coast, MI["inkm"], MI["chart"]); a = np.where(coast, 0, np.where(sea, -.10, .03)); wave = sea & (np.mod(np.floor(y / 4), 2) == 0) & (np.mod(x + np.floor(y / 4) * 5, 11) < 3); a = np.where(wave, -.24, a); a = np.where(edge, a - .16, a)
        p = 30 * np.sin(y / 24) - 6; rt = (np.abs(x - p) < 1.0) & (np.mod(np.floor(y / 3.4), 2) == 0) & (y > 14) & (y < 100); m = np.where(rt, MI["redp"], m); a = np.where(rt, .1, a); crease = np.abs(np.mod(x + 23, 46) - 23) < .5; a = np.where(crease, a - .12, a); return dict(mat=m, add=a)
    pts = []; 
    for t in range(64):
        u = t / 64 * 4; k = int(u); f = u - k; c = [(-60, 4), (60, 6), (59, 110), (-60, 108), (-60, 4)]; x = c[k][0] + (c[k + 1][0] - c[k][0]) * f; y = c[k][1] + (c[k + 1][1] - c[k][1]) * f; pts.append((x + (float(h1(t * 3.1)) - .5) * 3, y + (float(h1(t * 5.7)) - .5) * 3))
    g = slab(pts, 1.0); V = [(x, z, y * .5 + .6) for x, y, z in g[0]]; F = [(a, c, b) for a, b, c in g[1]]; sc.add((V, F), "chart", "chart", "sheet", False, chart, rest=np.array(V), ink=True)
    for q in (-1, 1): sc.add(tube([(q * 60, 3, 2.4), (q * 60, 109, 2.4)], 2.6, 10, bend=False), "chart", f"roll{q}", "roll", True, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 1]), 9) < 1, -.12, 0)), ink=True, boost=.04)
    # the pieces: turned wood, red for the foe, blue for us
    def pawn(x, y, mat, s=1.0, tag="p", crown=False):
        k = dict(grp=f"pw{tag}", ink=True); sc.add(lathe(x, y, 1, [(4.6 * s, 0), (4.6 * s, 2 * s), (2.6 * s, 3.6 * s), (1.9 * s, 9 * s), (3.0 * s, 10.4 * s), (1.6 * s, 11.6 * s)], 14), mat, name="body", smooth=True, boost=.10, **k); sc.add(ball(x, y, 1 + 13.4 * s, 2.7 * s, 2.7 * s, 2.8 * s, 1, 12, 8), mat, name="head", smooth=True, boost=.14, line=.4, **k)
        if crown:
            for i in range(5): a = 2 * math.pi * i / 5; sc.add(ball(x + 2.2 * math.cos(a) * s, y + 2.2 * math.sin(a) * s, 1 + 16.6 * s, .8, .8, 1.3, 1, 6, 4), "gold", name=f"c{i}", boost=.15, line=.2, **k)
    for i, (x, y, m, s, c) in enumerate(((-34, 22, "bluep", 1.1, True), (-46, 34, "bluep", .95, False), (-24, 38, "bluep", .95, False), (-40, 50, "bluep", .9, False), (28, 82, "redp", 1.1, True), (14, 92, "redp", .95, False), (42, 72, "redp", .95, False), (22, 66, "redp", .9, False))): pawn(x, y, m, s, i, c)
    sword(sc, (-3, 47, 25), rot("y", 12) @ rot("x", 6) @ rot("y", 180), "blade", .80)
    # candles, a skull with one on top, a goblet, coins
    def cand(x, y, z, h_, t, lit=1.0): candle(sc, x, y, z, h_, f"cnd{t}"); sc.lamp((x, y - 7, z + h_ + 9), lit, 50)
    skull(sc, -76, 36, 7, 1.25, "sk"); cand(-76, 38, 16, 7, 0, .72); cand(76, 34, 0, 13, 1, .72); cand(84, 44, 0, 8, 2, .2); cand(70, 48, 0, 6, 3, .1); cand(-78, 88, 0, 14, 4, .5); cand(78, 96, 0, 13, 5, .5)
    sc.add(lathe(-77, 9, 0, [(4.6, 0), (4.4, 1), (1.2, 2.4), (1.1, 6), (4.0, 8.4), (4.8, 13), (4.4, 14.4), (3.8, 14.2)], 16), "brass", "cup", "cup", True, ink=True, boost=.12)
    stack(sc, 82, 12, 0, 4, 4.2, "co1"); stack(sc, 73, 8, 0, 2, 4.2, "co2"); sc.lamp((0, -30, 60), .34, 120, True, False)


def frame(sc, ph=0):
    """a gilt frame on a velvet hanging between two torches; its opening is filled with a dusk the unit stands in"""
    T = 132  # eight rows more than the one the user was shown (out/approved_frame.png): the Orc stands 63 tall
    sc.R0 = T; sc.amb, sc.key_i = .12, .10; Z = lambda r: (T - r) / sc.ce; rooms.PH = ph
    sc.add(box(-99, 99, 0, 3, -6, 156), "stone", "wall", "wall", False, bricks(8.6, 16, seed=12), boost=-.02)
    hang(sc, -50, 50, -4, Z(T - 3), Z(3), "velvet", "drape", None, 0, 1.2, 3.5, 0, 2.0)
    x0, x1, z0, z1 = -30, 30, Z(T - 46), Z(20); B = 8
    def back(R, N, P): c, r = np.floor(P[:, 0]), np.floor(sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce)); v = 3.7 - np.hypot(c / 24, (r - 60) / 34) * 1.5 + (vnoise(c / 9, r / 7, 4) - .5) * 1.2; return dict(mat=np.full(len(R), MI["sky"]), add=tone(np.clip(np.floor(v + bay(c, r)), 0, 4)))
    sc.add(box(x0 - 2, x1 + 2, -7, -6, z0 - 2, z1 + 2), "sky", "pic", "back", False, back, cast=False)
    carve = lambda ax: (lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, ax] + 300), 6) < 2, .16, np.where(np.mod(np.floor(R[:, ax] + 300), 6) == 3, -.16, 0))))
    for a, b, c, d, ax, nm in ((x0 - B, x1 + B, z1, z1 + B, 0, "t"), (x0 - B, x1 + B, z0 - B, z0, 0, "b"), (x0 - B, x0, z0, z1, 2, "l"), (x1, x1 + B, z0, z1, 2, "r")):
        sc.add(box(a, b, -12, -7, c, d), "gold", "gilt", nm, False, carve(ax), ink=True, boost=-.02); m = 2.6; e = dict(t=(a + m, b - m, c + 2.6, d - m + .4), b=(a + m, b - m, c + m - .4, d - 2.6), l=(a + m - .4, b - 2.6, c - 2, d + 2), r=(a + 2.6, b - m + .4, c - 2, d + 2))[nm]; sc.add(box(e[0], e[1], -14, -12, e[2], e[3]), "gold", "gilt", nm + "2", False, boost=.10, line=.6)
    for q in (-1, 1):
        for zc in (z0 - 4, z1 + 4): sc.add(ball(q * 34, -14, zc, 6.2, 3, 6.4, 1, 14, 9), "gold", "gilt", f"cr{q}{zc:.0f}", True, lambda R, N, P: dict(add=np.where(np.mod(np.arctan2(R[:, 2], R[:, 0]) * 4 / math.pi, 1) < .3, -.2, 0)), ink=True, boost=.05); sc.add(ball(q * 34, -17, zc, 2.2, 1.6, 2.3, 1, 8, 6), "redp", "gilt", f"gem{q}{zc:.0f}", True, ink=True, boost=.2, line=.3)
    skull(sc, 0, -17, z1 + 1.5, 1.0, "gsk"); sc.lamp((0, -52, z1 + 12), .42, 34, True, False)
    for q in (-1, 1): torch(sc, q * 74, 0, 82, ph + (q > 0), 1.25, 1.1, 56); sc.lamp((q * 40, -44, 78), .30, 46, True, False)
    sc.lamp((0, -70, 46), .34, 74, True, False)


def works(sc, ph=0, wide=False):
    """brass wheels turning behind an iron plate"""
    sc.R0 = 74; sc.amb, sc.key_i = .12, .12
    sc.add(box(-275 if wide else -99, 275 if wide else 99, 12, 14, -6, 90), "black", "wall", "back", False, bricks(9, 17, seed=4, mat="black"), boost=-.10)
    G_ = ((-78, 52, 24, 14, "brass", 4, .1), (-41, 26, 16, 10, "iron", 2, .33), (-47, 66, 13, 9, "bronze", 6, .0), (-6, 47, 22, 13, "iron", 7, .2), (31, 24, 15, 10, "brass", 2, .12), (40, 62, 17, 11, "bronze", 5, .4), (76, 40, 25, 15, "brass", 3, .05), (-90, 12, 15, 10, "bronze", 1, .2), (6, 12, 12, 8, "brass", 0, .3), (92, 78, 12, 8, "iron", 6, .3))
    if wide: G_ += ((118, 18, 17, 11, "iron", 4, .1), (128, 58, 20, 12, "bronze", 1, .2), (166, 40, 24, 14, "brass", 5, .0), (200, 66, 15, 10, "iron", 2, .3), (206, 22, 20, 12, "bronze", 6, .1), (246, 46, 25, 15, "brass", 3, .2), (156, 8, 12, 8, "brass", 0, .2), (-122, 56, 19, 12, "iron", 5, .2), (-126, 16, 18, 11, "brass", 2, .1), (-162, 40, 22, 13, "bronze", 4, .3), (-198, 64, 16, 10, "brass", 1, .0), (-202, 22, 21, 13, "iron", 3, .2), (-244, 46, 26, 15, "brass", 6, .1), (-168, 78, 12, 8, "iron", 6, .3))
    for i, (x, z, r, n, m, y, t) in enumerate(G_): gear(sc, x, y, z, r, n, m, f"g{i}", t, 5, .06)
    chain(sc, (-62, -3, 92), (-62, -3, -4), 0, "ch1", r=2.2, w=.8, mat="black", boost=.3); chain(sc, (57, -3, 92), (57, -3, -4), 0, "ch2", r=2.2, w=.8, mat="black", boost=.3)
    for q in ((-3, -2, -1, 1, 2, 3) if wide else (-1, 1)): sc.lamp((q * 80 if wide else q * 70, -34, 60), .66 if abs(q) < 2 or abs(q) == 3 else .4, 56)
    sc.lamp((0, -30, 30), .55, 60)


if __name__ == "__main__":
    A = sys.argv
    if "board_w" in A: bands_clear(board(540, 500), 540, 500, -270, "board_w")
    elif "board" in A: bands_clear(board(195, 620), 195, 620, -97, "board")
    elif "works_w" in A: bands(lambda sc, ph=0: works(sc, ph, True), 500, 74, -250, "works_w")
    elif "table" in A: bands(table, 195, 88, -97, "table", 37.0)
    elif "frame" in A: bands(frame, 195, 132, -97, "frame")
    else: bands(works, 195, 74, -97, "works")
