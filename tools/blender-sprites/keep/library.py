"""Three Compendiums, 195 wide. The thirteen books are real objects; their names and marks are drawn over them by the page. MOCKUP.
RUN  bash keep.sh library case | covers | scribe      (out/<picture>.json says where each book is, in rows and columns)"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *
W, H, X0 = 195, 392, -98
WHERE = {}
JAW = 0.0                                                                                     # how far the Archivist's jaw hangs open (../guides/busts.py: he talks)
def spot(sc, n, x0, x1, y, z0, z1): a, b = sc.at((x0, y, z1)), sc.at((x1, y, z0)); WHERE[n] = [round(a[0] + 98), round(a[1]), round(b[0] + 98), round(b[1])]


# =================================================== 1  the great case: spines ===
def case(sc, ph=0):
    sc.R0 = 372; sc.amb, sc.key_i = .15, .10; rooms.PH = ph
    Z = lambda row: (sc.R0 - row) / sc.ce                                                  # a row of the picture -> height on the case's front (y = 0)
    sc.add(box(-110, 110, 30, 32, -40, 420), "stone", "wall", "wall", False, bricks(10, 18, seed=5), boost=-.05)
    side = planks(20, "x", "z", 3, 1, "wood", 70, False); shelves = [Z(134), Z(249), Z(364)]
    sc.add(box(-92, 92, 17, 19, Z(376), Z(30)), "wood2", "case", "back", False, planks(13, "x", "z", 7, 1, "wood2", 90, False), boost=-.05)
    for x in (-93, 93): sc.add(box(x - 5, x + 5, -3, 20, Z(392), Z(28)), "wood", "case", f"side{x}", False, side, ink=True, boost=.02)
    for x in (-93, 93):
        for r in (60, 134, 190, 249, 304, 364): sc.add(box(x - 5.6, x + 5.6, -4, 2, Z(r) - 4, Z(r) + 4), "black", "case", f"iron{x}{r}", False, lambda R, N, P, r=r, x=x: dict(add=np.where((np.abs(np.abs(R[:, 0] - x) - 3) < .8) & (np.abs(R[:, 2] - Z(r)) < 1), .34, 0)), ink=True, boost=.14, line=.5)
    # the carved head of it: a beam, a row of teeth, a skull between two candles
    sc.add(box(-99, 99, -8, 20, Z(34), Z(26)), "wood", "head", "head", False, planks(20, "z", "x", 3, .9, "wood", 74), ink=True, boost=.05); sc.add(box(-96, 96, -5, 20, Z(39), Z(34)), "wood2", "head", "teeth", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 200), 8) < 3, -.3, .10)), ink=True)
    for i, z in enumerate(shelves):
        sc.add(box(-88, 88, -4, 18, z - 6, z), "wood", "case", f"shelf{i}", False, planks(20, "z", "x", 9 + i, .9, "wood", 66), ink=True, boost=.07, line=.6)
        for x in (-60, 0, 60): sc.add(box(x - 2, x + 2, -5, -3.6, z - 6.4, z + .4), "black", "case", f"clip{i}{x}", False, ink=True, boost=.2, line=.4)
    hs = (99, 92, 103, 95, 100, 97, 104, 93, 99, 101, 95, 103, 98); rows = (BOOKS[:5], BOOKS[5:9], BOOKS[9:]); q = 0
    for i, row in enumerate(rows):
        w = 34.6 if i == 0 else 32.6; x = -86.6 if i == 0 else (-87 if i == 1 else -44)
        for n, _, _ in row:
            spine(sc, n, x + w / 2 + .2, 1.0, shelves[i], w - 1.6, hs[q] * 1.02, q); x += w + (0 if i == 0 else .6); q += 1
    # what stands in the gaps
    z = shelves[1]; skull(sc, 60, 4, z, 1.15, "sk1"); candle(sc, 60, 4, z + 10.6, 6, "sk1"); candle(sc, 76, 6, z, 15, "c2"); candle(sc, 82, 2, z, 9, "c2"); bottle(sc, 72, -1, z, "glassg", 9, 2.6)
    z = shelves[2]; candle(sc, -80, 4, z, 20, "c3"); candle(sc, -73, 0, z, 13, "c3"); candle(sc, -84, -1, z, 8, "c3")
    f = Fig(sc, (-61, 4, z), grp="glass"); f.add(lathe(0, 0, 0, [(8, 0), (8, 2), (5, 3), (1, 3.1)]), "gold", "gf"); f.add(lathe(0, 0, 25, [(1, 0), (5, .2), (8, 1.4), (8, 3)]), "gold", "gt")
    f.add(lathe(0, 0, 3, [(5.4, 0), (6, 4), (.8, 7.4)]), "coin", "sand1", boost=-.04); f.add(lathe(0, 0, 3, [(1.0, 11), (3.6, 14), (4.8, 16)]), "coin", "sand2", boost=-.08)
    f.add(lathe(0, 0, 3, [(5.2, 5.0), (3.0, 8.6), (1.0, 11)]), "iron", "glass1", boost=-.05, line=.4); f.add(lathe(0, 0, 3, [(4.8, 16), (6, 18), (5.4, 22)]), "iron", "glass2", boost=-.05, line=.4)
    for s in (-1, 1): f.add(tube([(s * 7.2, 0, 2), (s * 7.2, 0, 26)], .8, 7, bend=False), "gold", f"post{s}")
    for x, y, r, i in ((68, -26, 214, 1.0), (-72, -28, 318, 1.1)): sc.lamp((x, y, Z(r)), i, 62)
    sc.lamp((-30, -70, Z(70)), .72, 84, True, False); sc.lamp((40, -80, Z(330)), .55, 80, True, False); sc.lamp((-40, -80, Z(210)), .40, 80, True, False)


def spine(sc, n, cx, y, z, w, h, seed):
    """a book standing on its foot, back to us: a rounded spine with raised bands"""
    k = dict(grp=f"bk_{n}", ink=True); lea, acc = f"lea_{n}", f"acc_{n}"; lk = n not in OPEN; wl = worn_leather(seed)
    def pt(R, N, P):
        z_ = R[:, 2]; b = np.zeros(len(R), bool)
        for q in (.05, .225, .80, .95): b |= np.abs(z_ - h * q) < .75
        e = np.abs(R[:, 0]) > w / 2 - 1.2; return dict(mat=np.where(b, MI[acc], MI[lea]), add=np.where(b, -.02, wl(R, N, P)) - np.where(e, .10, 0) - (.13 if lk else .09 if n == "heroes" else 0))
    g = loft([(0, w / 2, 8, 0, 8, 4.2), (h, w / 2, 8, 0, 8, 4.2)], 36); sc.add(move(g, cx, y, z), lea, name="spine", paint=pt, rest=g[0], **k)
    for q in (.05, .225, .80, .95): g = loft([(h * q - 1.9, w / 2 + .7, 8.8, 0, 8, 4.2), (h * q + 1.9, w / 2 + .7, 8.8, 0, 8, 4.2)], 36); sc.add(move(g, cx, y, z), lea, name=f"band{q}", paint=lambda R, N, P, q=q: dict(mat=np.where(np.abs(R[:, 2] - h * q) < .7, MI[acc], MI[lea]), add=np.where(np.abs(R[:, 2] - h * q) < .7, 0, .07) - (.13 if lk else 0)), rest=g[0], line=.5, **k)
    sc.add(move(box(-w / 2 + 2, w / 2 - 2, 5, 15, h - .5, h + .3), cx, y, z), "paper", name="pages", boost=-.1, **k)
    if lk:
        for a, b in (((-w / 2, h * .085), (w / 2, h * .195)), ((-w / 2, h * .195), (w / 2, h * .085))): chain(sc, (cx + a[0], y - 2.0, z + a[1]), (cx + b[0], y - 2.0, z + b[1]), 0, f"ch_{n}", r=1.9, w=.72, boost=.30, mat="iron")
        padlock(sc, cx, y - 4.4, z + h * .145, f"pl_{n}", 1.15)
    spot(sc, n, cx - w / 2, cx + w / 2, y, z, z + h)


# =============================================== 2  the vault of covers ===
def covers(sc, ph=0):
    sc.R0 = 372; sc.amb, sc.key_i = .15, .14; rooms.PH = ph; Z = lambda row: (sc.R0 - row) / sc.ce
    big = [(-65, 24.5), (0, 24.5), (65, 24.5)]; feet = (88, 170, 252); holes = []
    for r in feet: holes += [(x, hw, Z(r), Z(r - 38)) for x, hw in big]
    lows = (-73.5, -24.5, 24.5, 73.5); fr = 339; holes += [(x, 19.5, Z(fr), Z(fr - 38)) for x in lows]
    wall_with(sc, 0, -99, 99, Z(392), Z(18), holes, bricks(8.8, 16, seed=5), dep=15, trim=4.4)
    sc.add(box(-99, 99, 15, 16, Z(392), Z(10)), "stone", "wall", "nback", False, bricks(8.4, 13, seed=15, rough=.6), boost=-.14)
    for r in feet: sc.add(box(-99, 99, -7, 15, Z(r) - 4.6, Z(r)), "stone", f"sill{r}", "sill", False, bricks(30, 33, seed=r, rough=.6), ink=True, boost=.06, line=.6)
    sc.add(box(-99, 99, -10, 15, Z(fr) - 7, Z(fr)), "wood", "sillw", "sill", False, planks(20, "z", "x", 9, .9, "wood", 66), ink=True, boost=.06, line=.6)
    for i, (n, _, _) in enumerate(BOOKS):
        if i < 9: x, r, w, h = big[i % 3][0], feet[i // 3], 37, 55
        else: x, r, w, h = lows[i - 9], fr, 31, 48
        cover(sc, n, x, Z(r), w, h, i)
    for i, x in enumerate((-32.5, 32.5)):
        for r in feet[:3:2]: torch(sc, x, 0, Z(r - 44), ph + i, .78, .95, 44, tag=str(r))
        candle(sc, x - 2, -2, Z(feet[1]), 9, f"c{x}"); candle(sc, x + 3, -4, Z(feet[1]), 5, f"c{x}"); sc.lamp((x, -20, Z(feet[1] - 22)), .60, 40, True, False)
    for x in (-49, 0, 49): candle(sc, x, -5, Z(fr), 7, f"d{x}"); sc.lamp((x, -22, Z(fr - 18)), .55, 34, True, False)


def cover(sc, n, cx, z, w, h, seed, y=0):
    """a tome stood up face on, leaning back a little: corners, a frame, a boss in the middle for its mark"""
    k = dict(grp=f"bk_{n}", ink=True); lea, acc = f"lea_{n}", f"acc_{n}"; lk = n not in OPEN; dk = .13 if lk else 0; wl = worn_leather(seed); RX = rot("x", -7); at = (cx, y + 1.5, z + .4); hw = w / 2
    def put(g, m, nm, paint=None, **q): sc.add(move(g, *at, R=RX), m, name=nm, paint=paint, rest=g[0], **{**k, **q})
    def face(R, N, P):
        d = np.minimum(hw - np.abs(R[:, 0]), np.minimum(R[:, 2], h - R[:, 2])); fr = (d > 3.4) & (d < 4.6); hinge = np.abs(R[:, 0] + hw - 3) < .8
        disc = np.hypot(R[:, 0], (R[:, 2] - h * .53)); ringy = (disc > 9.6) & (disc < 10.9); inn = disc <= 9.6
        return dict(mat=np.where(fr | ringy, MI[acc], MI[lea]), add=np.where(fr | ringy, -.04, np.where(inn, -.16, wl(R, N, P))) + np.where((N[:, 1] < -.5) & (d < 1.1), .12, 0) - np.where(hinge, .16, 0) - dk)
    put(box(-hw + 1.4, hw - 1.0, 1.4, 8.4, .8, h - .8), "paper", "pages", lambda R, N, P: dict(add=np.where(np.mod(R[:, 1], 1.6) < .7, -.16, 0) - dk)); put(box(-hw, hw, -1.6, 1.4, 0, h), lea, "front", face, line=.5); put(box(-hw, hw, 8.4, 10.6, 0, h), lea, "backb", line=.5)
    for sx in (-1, 1):
        for sz in (0, 1):
            c = [(sx * hw, h * sz), (sx * (hw - 8), h * sz), (sx * (hw - 5.2), h * sz + (1 - 2 * sz) * 5.2), (sx * hw, h * sz + (1 - 2 * sz) * 8)]; V, F = slab(c, 1.2); put((([(x, y - 2.0, q) for x, y, q in V]), F), "gold" if not lk else "iron", f"corner{sx}{sz}", lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0]) * 3 + np.floor(R[:, 2]) * 7) > .8, .1, -.04)), line=.4, boost=.04)
    for q in (.30, .74): put(box(hw - 7, hw + 1.0, -2.6, 8, h * q - 1.7, h * q + 1.7), "gold" if not lk else "iron", f"clasp{q}", line=.4, boost=-.02)
    if lk:
        f = lambda x, zz: tuple(v3(at) + RX @ v3(x, -4.0, zz))
        for a, b in (((-hw - .5, h * .16), (hw + .5, h * .90)), ((-hw - .5, h * .90), (hw + .5, h * .16))): chain(sc, f(*a), f(*b), 0, f"ch_{n}", r=1.9, w=.72, boost=.30, mat="iron")
        p = f(0, h * .53); padlock(sc, p[0], p[1] - 2, p[2], f"pl_{n}", 1.35)
    spot(sc, n, cx - hw, cx + hw, y + 1.5, z, z + h)


# ================================================= 3  the scribe on his pile ===
PILE = 164; TH = 16.0                                                                       # the row the pile starts on, rows to a book
def scribe(sc, ph=0, who=True, **pose):
    sc.R0 = 164; sc.amb, sc.key_i = .13, .10; rooms.PH = ph; Zf = lambda row, y: (sc.R0 - row - y * sc.se) / sc.ce
    # behind him: a round window with the moon in it, and cases full of old spines
    WY = 58; wall_with(sc, WY, -99, 99, -60, 172, [(0, 27, 62, 92)], bricks(9.6, 18, seed=5), dep=14, trim=6, step=2.0)
    night(sc, 300, moon=(9, 42, 7.5), hills=((92, 5, 1.0),), x0=-120, x1=120)
    for x in (-13.5, 0, 13.5): sc.add(box(x - 1, x + 1, WY + 5, WY + 7, 60, 122), "black", "bars", f"wv{x}", False, ink=True, boost=.05)
    for z in (76, 96): sc.add(box(-28, 28, WY + 4.6, WY + 6.6, z, z + 2), "black", "bars", f"wh{z}", False, ink=True, boost=.05)
    for sx in (-1, 1):
        a, b = (-102, -38) if sx < 0 else (38, 102); sc.add(box(a, b, WY - 3, WY, -30, 140), "wood2", f"cs{sx}", "back", False, boost=-.10)
        for x in (a if sx > 0 else b,): sc.add(box(x - 3, x + 3, WY - 20, WY, -30, 146), "wood", f"cs{sx}", "post", False, planks(20, "x", "z", 3, 1, "wood", 60, False), ink=True)
        for j, z in enumerate((8, 38, 68, 98, 128)):
            sc.add(box(a, b, WY - 19, WY, z - 3, z), "wood", f"cs{sx}", f"sh{j}", False, planks(20, "z", "x", j + 2, .9, "wood", 60), ink=True, boost=.02, line=.6)
            if j < 4:
                x = a + 4 if sx < 0 else a + 5; i = 0
                while x < b - 8:
                    w = 4.2 + 3.4 * float(h1(x * 1.3 + j * 7 + sx)); hh = 15 + 9 * float(h1(x * 2.1 + j * 3)); m = ("velvet2", "cloak", "leather", "lea_heroes", "lea_overgrowth", "lea_boons", "fur")[int(h1(x * 5.1 + j) * 6.99)]; ln = rot("y", 10) if h1(x * 9.7 + j) > .86 else np.eye(3)
                    g = box(0, w, -13, 0, 0, hh); sc.add(move(g, x, WY - 3, z, R=ln), m, f"old{sx}{j}{i}", "b", False, lambda R, N, P, hh=hh: dict(add=np.where((np.abs(R[:, 2] - 3.2) < .6) | (np.abs(R[:, 2] - hh + 3.2) < .6), .2, 0) - np.where(R[:, 0] < .9, -.08, 0)), g[0], ink=True, boost=-.05); x += w + .7; i += 1
    # the board he writes on, laid over the pile
    y0 = -30; top = 0
    sc.add(box(-96, 96, y0 - 2, 16, -4, top), "wood", "desk", "desk", False, planks(11, "y", "x", 4, 1, "wood", 74), ink=True, boost=.05, line=.5)
    for x in (-88, 88): sc.add(box(x - 4, x + 4, y0 - 3, 16, -4.6, .6), "black", "desk", f"ds{x}", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 1] + 100, 9) < 1.6, .3, 0)), ink=True, boost=.14, line=.4)
    # the thirteen, one on another, spines to us
    for i, (n, _, _) in enumerate(BOOKS):
        r = PILE + 14 + i * TH; o = (float(h1(i * 5.3 + 1)) - .5) * 5; w = 91 - float(h1(i * 2.7)) * 4; flat(sc, n, o, y0 - 1, Zf(r + TH - .6, y0 - 1), w, (TH - 1.0) / sc.ce, i, r)
    sc.add(box(-110, 110, 10, 12, -330, -4), "stone", "under", "under", False, bricks(10, 18, seed=8), boost=-.16)
    # on the board
    for x, y, h_ in ((-80, -6, 17), (-73, -14, 10), (-86, -16, 7)): candle(sc, x, y, 0, h_, "cl")
    skull(sc, 77, -6, 0, 1.0, "sk"); candle(sc, 77, -6, 9.6, 6, "sk"); bottle(sc, 58, -14, 0, "hex", 9, 4.0, "ink"); books(sc, 40, 4, 0, 0)
    sc.lamp((-74, -22, 34), 1.5, 62); sc.lamp((70, -22, 30), .9, 46); sc.lamp((0, -50, 26), .55, 50, True, False); sc.lamp((0, -110, -60), .62, 90, True, False); sc.lamp((-20, -110, -170), .58, 90, True, False); sc.lamp((0, 20, 100), .40, 50, False, False)
    if who: keeper(sc, **pose)


def flat(sc, n, cx, y, z, w, h, seed, row):
    k = dict(grp=f"bk_{n}", ink=True); lea, acc = f"lea_{n}", f"acc_{n}"; lk = n not in OPEN; dk = .10 if lk else 0; wl = worn_leather(seed, .08); R_ = rot("z", (float(h1(seed * 3.7)) - .5) * 2.2)
    V, F = [], []; m = 12                                                                     # the back of a book on its side: round towards us
    for i in range(m + 1):
        a = -math.pi / 2 + math.pi * i / m; yy, zz = -4.6 * math.cos(a) ** .55 if 0 < i < m else 0.0, h / 2 + h / 2 * math.sin(a)
        for x in (-w, w): V.append((x, yy, zz))
    for i in range(m): F += [(i * 2, i * 2 + 1, i * 2 + 3), (i * 2, i * 2 + 3, i * 2 + 2)]
    def pt(R, N, P): b = np.zeros(len(R), bool); x = np.abs(R[:, 0]); b |= np.abs(x - w + 5) < .8; b |= np.abs(x - w + 20) < .8; return dict(mat=np.where(b, MI[acc], MI[lea]), add=np.where(b, 0, wl(R, N, P)) + np.where(R[:, 2] > h * .86, .10, np.where(R[:, 2] < h * .16, -.14, 0)) - dk, lp=np.column_stack([P[:, 0] * 0 + np.floor(P[:, 0] / 12) * 12 + 6, P[:, 1], P[:, 2]]))
    sc.add(move((V, F), cx, y, z, R=R_), lea, name="spine", paint=pt, rest=V, boost=.06, **k); g = box(-w + 1, w - 1, 0, 34, h - .6, h); sc.add(move(g, cx, y, z, R=R_), lea, name="topb", rest=g[0], **k)
    for x in (-w + 12.5, w - 12.5): g = tube([(x, .5, 0), (x, -3.6, h * .14), (x, -5.2, h * .5), (x, -3.6, h * .86), (x, .5, h)], 1.5, 7); sc.add(move(g, cx, y, z, R=R_), lea, name=f"rib{x > 0}", rest=g[0], line=.4, boost=.16 - dk, **k)
    if lk:
        for x in (-w + 19, w - 19): chain(sc, (cx + x, y - 6.2, z + h + .8), (cx + x, y - 6.2, z - .4), 0, f"ch_{n}{x > 0}", r=1.8, w=.70, boost=.26, mat="iron")
        padlock(sc, cx + w - 19, y - 8.0, z + h * .46, f"pl_{n}", 1.0)
    WHERE[n] = [round(cx - w) + 98, round(row), round(cx + w) + 98, round(row + TH - 1)]


def keeper(sc, look=0.0, dip=0.0, breath=0.0, wx=0.0):
    """the Archivist: a long-dead scribe in a hood, spectacles on, his own candle burnt down on his skull, still writing"""
    G = "keeper"; f = Fig(sc, (0, 12, 0), grp=G); robe = lambda s=0: (lambda R, N, P: dict(add=cloth(0, 8, .11, s)(R, N, P)["add"] + grime(.09, 2.4, .88, s + 3)(R, N, P)["add"]))
    b = breath
    f.add(loft([(-6, 33, 15, 0, 2, 2.4), (10, 31, 15, 0, 2, 2.4), (28, 27, 14, 0, 2, 2.3), (40 + b, 20, 12, 0, 2, 2.2), (47 + b, 11, 9, 0, 1, 2.0)], 40), "cloak", "torso", paint=robe(1), line=1.4)
    f.add(slab([(-6, -4), (-9, 40 + b), (-4, 46 + b), (4, 46 + b), (9, 40 + b), (6, -4)], 1.6), "velvet2", "stole", False, lambda R, N, P: dict(mat=np.where((np.abs(np.abs(R[:, 0]) - 5) < .7), MI["gold"], MI["velvet2"]), add=np.where(np.abs(np.abs(R[:, 0]) - 5) < .7, -.1, .04)), line=.5) if False else None
    head = Fig(sc, f.w(0, -4, 47 + b), rot("x", 15) @ rot("z", look), G)
    # the hood: a cowl behind the skull and a roll of cloth at the neck
    head.add(ball(0, 6.5, 13, 17.0, 14, 19, 1.0, 26, 16), "cloak", "hoodback", paint=robe(4), line=1.2)
    g = tube([(-13, -6, 1), (-16.0, -4.4, 12), (-12.6, -1, 23), (0, 1.6, 28.4), (12.6, -1, 23), (16.0, -4.4, 12), (13, -6, 1)], 3.5, 10); head.add(g, "cloak", "hoodrim", paint=lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 2] / 4) * 3.3) > .7, .09, 0)), boost=.09, line=1.0)
    f.add(tube([(-18, -9, 40 + b), (-10, -15, 35 + b), (0, -17, 33 + b), (10, -15, 35 + b), (18, -9, 40 + b)], 4.6, 10), "cloak2", "collar", paint=robe(7), line=.9, boost=.03)
    # the skull
    def bone(R, N, P):
        x, z = np.abs(R[:, 0]), R[:, 2]; eye = np.hypot((x - 4.9) / 1.04, z - 12.0) < 3.5; nose = (x < 1.7 - (z - 6.0) * .34) & (z > 5.2) & (z < 9.6) & (N[:, 1] < -.2); crack = (np.abs(R[:, 0] - 5.4 - np.sin(z * 1.3) * .8) < .5) & (z > 18.4); glow = np.hypot(x - 4.9, z - 11.8) < 1.25
        return dict(mat=np.where(glow & (N[:, 1] < 0), MI["soul"], np.where((eye | nose) & (N[:, 1] < 0), MI["hole"], MI["bone"])), add=np.where(glow, .33, np.where(crack, -.30, np.where((z < 8) & (x > 6.6), -.16, 0))))
    head.add(ball(0, -4.5, 14.0, 11.2, 10.4, 11.4, 1.0, 26, 18), "bone", "cran", paint=bone, line=1); head.add(box(-7.6, 7.6, -14.4, -6, 3.2, 9.4, 1.2), "bone", "maxil", False, bone, line=2.5)
    teeth = lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 40.5), 2) == 0, -.34, .06)); head.add(box(-5.4, 5.4, -15.0, -8, 1.2, 4.0), "bone", "teeth", False, teeth, line=.6); head.add(loft([(-3.6 - JAW, 5.6, 5, 0, -8.6, 3), (1.4 - JAW, 7.6, 6.2, 0, -8.2, 3)], 24), "bone", "jaw", False, lambda R, N, P: dict(add=np.where((R[:, 2] > -.4 - JAW) & (np.mod(np.floor(R[:, 0] + 40.5), 2) == 0) & (np.abs(R[:, 0]) < 5), -.34, -.04)), line=.7)
    if JAW: head.add(box(-5.0, 5.0, -13.2, -8, -JAW - .5, 1.6), "hole", "maw", False, line=.4)
    for s in (-1, 1): head.add(ring((s * 4.9, -15.0, 11.8), 4.5, .72, "y", 22), "coin", f"spec{s}", boost=.12, line=.3); head.add(tube([(s * 9.3, -14.6, 12.4), (s * 11.6, -8, 13)], .6, 6, bend=False), "coin", f"arm{s}", line=.3)
    head.add(tube([(-1.0, -15.4, 12.6), (0, -15.8, 13.2), (1.0, -15.4, 12.6)], .6, 6), "coin", "bridge", boost=.1, line=.3)
    # the candle on it, and its wax
    head.add(lathe(0, -5, 24.4, [(4.6, -1.0), (3.7, .5), (2.7, 1.4), (2.6, 11), (.2, 11.1)], 14), "bone", "wax", False, boost=.10, line=.6)
    for x, y, L in ((-3.0, -8.6, 3.4), (2.4, -9.6, 5.6)): head.add(tube([(x * .8, y + 2.4, 24.6), (x, y - .6, 23.6), (x * 1.08, y - 3.0, 23.6 - L)], lambda t: 1.1 + .5 * t, 7), "bone", f"drip{x}", boost=.14, line=.4)
    p = head.w(0, -5, 36); jx, jh = rooms.JIT[(rooms.PH + 1) % 4]; sc.add(ball(p[0] + jx, p[1], p[2] + 3.4 * jh, 1.9, 1.9, 4.2 * jh, U=10, Vn=8), "flame", G, "kflame", cast=False, paint=lambda R, N, P: dict(add=np.clip(.40 - np.abs(R[:, 2] - p[2] - 2.6) * .09, -.3, .34))); sc.lamp(p + v3(0, -9, 5 - b), .95, 34)
    # keys on a chain round his neck: the books are his to lock
    chain(sc, f.w(-15, -12, 36 + b), f.w(15, -12, 36 + b), 11, "keych", n=17, r=1.7, w=.62, mat="coin", boost=.05)
    kx = f.w(0, -16, 20 + b); sc.add(ring(tuple(kx), 3.4, .8, "y", 16), "coin", "keys", "kr", True, ink=True, boost=.05)
    for i, a in enumerate((-46, 2, 44)): g = Fig(sc, kx + v3(0, -1 - i * .4, -2.6), rot("y", a), "keys"); g.add(tube([(0, 0, 0), (0, 0, -9)], .75, 6, bend=False), "gold", f"ks{i}", boost=.05, line=.3); g.add(box(0, 3.0, -.6, .6, -9.4, -6.6), "gold", f"kb{i}", False, line=.3, boost=.05)
    # the open book, and his hands on it
    o = Fig(sc, (-3, -13, 1.0), rot("x", 9), "openbk"); o.add(box(-27, 27, -13, 12, 0, 1.4), "lea_items", "bd", False, line=.5)
    def page(R, N, P): x = np.abs(R[:, 0]); ln = (np.mod(np.floor(R[:, 1] / 1.0 + 40), 5) < 1.4) & (x > 4) & (x < 21 - h1(np.floor((R[:, 1] + 40) / 5) + np.sign(R[:, 0])) * 7) & (np.abs(R[:, 1]) < 10); return dict(add=np.where(ln, -.36, .04) - np.where(x < 1.6, .3, 0))
    for s in (-1, 1): V = [(s * 25 * t, y, 1.4 + 3.0 * math.sin(math.pi * min(t * 1.0, 1) * .92 + .12)) for t in np.linspace(0, 1, 9) for y in (-12, 11)]; o.add((V, [q for i in range(8) for q in ((i * 2, i * 2 + 1, i * 2 + 3), (i * 2, i * 2 + 3, i * 2 + 2))]), "paper", f"pg{s}", True, page, line=.4)
    def arm(s, hand, pole):
        S = f.w(s * 21, -2, 36 + b); E, Hn = ik(S, hand, 25, 24, pole); mid = E * .4 + Hn * .6; sc.add(tube([S, S * .45 + E * .55, E, mid, Hn * .86 + E * .14], lambda t: 8.0 - 1.4 * t + 2.4 * max(t - .62, 0) * 2, 14), "cloak", G, f"sleeve{s}", True, robe(9 + s), ink=True, line=1.2, boost=.03)
        d = unit(Hn - E); sc.add(tube([Hn * .86 + E * .14, Hn], 1.5, 7, bend=False), "bone", f"hand{s}", f"wrist{s}", True, ink=True)
        return Hn, d
    Hn, d = arm(-1, v3(-24, -20, 8), (-.45, -.25, -1)); sc.add(ball(*Hn, 3.0, 3.4, 2.2), "bone", "hand-1", "palm-1", True, ink=True)
    for i in range(4): a = v3(-1.6 + i * 1.7, -2.0, .6); sc.add(tube([Hn + a, Hn + a + v3(.4, -3.4, 1.0), Hn + a + v3(.7, -6.4, -1.6)], .78, 6), "bone", "hand-1", f"fg-1{i}", True, ink=True, line=.3, boost=.05)
    Hn, d = arm(1, v3(21 + wx, -18, 11 + dip), (.45, -.25, -1)); sc.add(ball(*Hn, 3.0, 3.2, 2.6), "bone", "hand1", "palm1", True, ink=True)
    for i in range(3): a = v3(-2.0 + i * 1.5, -2.0, .4 - i * .4); sc.add(tube([Hn + a, Hn + a + v3(-1.2, -3.0, .6), Hn + a + v3(-2.6, -4.2, -2.4)], .78, 6), "bone", "hand1", f"fg1{i}", True, ink=True, line=.3, boost=.05)
    q0 = Hn + v3(-4.6, -5.4, -7.4); q1 = Hn + v3(7, 2, 22); sc.add(tube([q0, q1], .6, 6, bend=False), "bone", "quill", "shaft", True, ink=True, boost=.1)
    V = []; F = []; u = unit(q1 - q0); L = np.linalg.norm(q1 - q0); side = unit(np.cross(u, sc.VIEW))
    for i in range(9): t = .42 + .62 * i / 8; w = 3.6 * math.sin(math.pi * min(max((i + .4) / 8.6, 0), 1)) ** .7; c = q0 + u * L * t; V += [tuple(c - side * w), tuple(c + side * w * .8)]
    for i in range(8): F += [(i * 2, i * 2 + 1, i * 2 + 3), (i * 2, i * 2 + 3, i * 2 + 2)]
    sc.add((V, F), "scarlet", "quill", "vane", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor((R[:, 0] + R[:, 2]) * 1.1), 3) == 0, -.12, .08)), ink=True, boost=.05)


if __name__ == "__main__":
    n = sys.argv[sys.argv.index("--") + 1]; bands(dict(case=case, covers=covers, scribe=scribe)[n], W, H, X0, n); json.dump(WHERE, open(os.path.join(OUT, n + ".json"), "w"))
