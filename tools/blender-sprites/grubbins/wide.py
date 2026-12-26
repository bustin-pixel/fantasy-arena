"""The Counter, built out for windows wider or taller than a phone: the same room1 with more shop either side and above.
RUN  bash wide.sh   (blender -b --factory-startup -P wide.py -- <part>/<parts> [~phase])   -> out/_w<part>.png, then wide.cjs
The middle 195 columns from row 12 down must stay pixel for pixel rooms.py's room1 (his frames are pasted over it): the new
lamps fade out before they reach it, and wide.cjs refuses to pack if one pixel differs."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *
import rooms, goods, items
from rooms import lantern, candle, stack, skull, bottle, books, item_in
from gob import with_face

HALF, UP, ROWS = 270, 60, 170                                       # columns added each side, rows added above, rows of room1
WY = 62; E = 98 + HALF + 12


class Wide(Scene):
    """Side lamps only count out here, so the approved middle keeps its light."""
    def __init__(s, elev=25.0): super().__init__(elev); s.side = []
    def light(s, P, N, back=None):
        L, share = super().light(P, N, back); warm = L * share; cold = L - warm; off = P + N * .25
        far = np.clip((np.abs(P[:, 0]) - 104) / 30, 0, 1)
        for p, I, r in s.side:
            v = p - P; d = np.linalg.norm(v, axis=1); u = v / np.maximum(d, 1e-6)[:, None]
            c = np.maximum((N * u).sum(1) * .8 + .2, 0) * I / (1 + (d / r) ** 2) * far
            for i in np.nonzero(c > .03)[0]:
                if s.stree.ray_cast(tuple(off[i]), tuple(u[i]), max(d[i] - 3, .1))[2] is not None: c[i] *= .22
            warm += c
        return cold + warm, warm / np.maximum(cold + warm, 1e-6)


def quad(x0, x1, z0, z1, y): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)]


def flat_books(sc, x, y, n, seed, grp):
    z = 0
    for i in range(n):
        m = ("red", "blue", "leather", "velvet", "cloak")[(seed + i * 3) % 5]; w = 10 - i * .7 + h1(seed + i) * 2; o = (h1(seed * 3 + i) - .5) * 3
        sc.add(box(x + o - w, x + o + w, y - 7, y + 6, z, z + 3.6), m, grp, f"fb{i}", False, lambda R, N, P: dict(mat=np.where((R[:, 1] < -99), MI["gold"], -1) if False else np.full(len(R), MI[m])), ink=True)
        sc.add(box(x + o - w + 1, x + o + w - .4, y - 7.3, y - 7, z + .9, z + 2.8), "paper", grp, f"pg{i}", False, ink=True, boost=-.12); z += 3.6
    return z


def shelf(sc, a, b, z, k, seed, cast=True):
    sc.add(box(a, b, WY - 13, WY, z - 2.4, z), "wood", "shelf", f"xs{k}{z}", False, planks(20, "y", "x", seed, 1, "wood", 60, False), ink=True, cast=cast)


def bracket(sc, x, z): sc.add(box(x - 1, x + 1, WY - 10, WY, z - 7, z - 2.4), "iron", "shelf", f"xb{x}{z}", False, ink=True)


def post(sc, x):
    sc.add(box(x - 6, x + 6, WY - 9, WY, -44, 122), "wood", f"post{x}", "post", False, planks(12.5, "x", "z", 3 + x, 1, "wood", 64, False), ink=True)
    sc.add(box(x - 9, x + 9, WY - 11, WY, 112, 122), "wood", f"post{x}", "corbel", False, planks(20, "z", "x", 5 + x, .9, "wood", 60, False), ink=True, boost=.03)
    for z in (30, 88): sc.add(box(x - 6.8, x + 6.8, WY - 10, WY, z, z + 5), "iron", f"post{x}", f"band{z}", False, lambda R, N, P: dict(add=np.where((np.abs(np.abs(R[:, 0] - x) - 4) < .9) & (np.abs(R[:, 2] - z - 2.5) < 1), .3, 0)), ink=True, boost=.04)


def room_wide(sc):
    rooms.room1(sc); y = WY - 6
    # the same wall, counter and shelves, carried on
    br = bricks(9.6, 18, seed=5)
    for a, b in ((-E, -98), (98, E)): sc.add(quad(a, b, -44, 132, WY), "stone", "wall", f"w{a}", False, br)
    sc.add(quad(-E, E, 132, 200, WY), "stone", "wall", "wup", False, br, boost=-.10)
    sc.add(box(-E, E, WY - 9, WY, 122, 138), "wood", "beam", "beam", False, planks(16.2, "z", "x", 9, .9, "wood", 96), ink=True, cast=False, boost=-.03)
    for a, b in ((-E, -110), (110, E)):
        sc.add(box(a, b, -17, 14, -3.2, 0), "wood", "counter", "top", False, planks(10.4, "y", "x", 4, 1, "wood", 74), ink=True, line=.4, boost=.02)
        sc.add(box(a, b, -13.5, 12, -60, -3.2), "wood2", "counter", "front", False, planks(13, "x", "z", 7, 1, "wood2", 200, False), ink=True)
    for i in range(6):
        for x in (-138 - i * 52, 138 + i * 52):
            sc.add(box(x - 3.4, x + 3.4, -15.2, -13, -60, -3.4), "iron", "counter", f"st{x}", False, lambda R, N, P, x=x: dict(add=np.where((np.abs(np.mod(R[:, 2] + 60, 12) - 6) < 1.1) & (np.abs(R[:, 0] - x) < 1.1), .34, 0)), ink=True)
    for zi, z in enumerate((22, 47, 73)):
        for k, (a, b) in enumerate(((-134, -99), (99, 134), (-354, -290), (290, 354))):
            if k < 2:                                                    # nothing new may shade the approved middle's last stones
                e = -117 if k == 0 else 117; shelf(sc, min(e, a if k else b), max(e, a if k else b), z, f"{k}n", 3 + zi, False); shelf(sc, min(e, b if k else a), max(e, b if k else a), z, k, 3 + zi)
            else: shelf(sc, a, b, z, k, 3 + zi)
            for bx in ((a + 8, b - 8) if k > 1 else ((a + 8,) if k == 0 else (b - 8,))): bracket(sc, bx, z)
    for x in (-172, 172, -368, 368): post(sc, x)
    for i in range(13, 36): sc.add(ring((-50, 4, 89 + i * 3.4), 1.7, .62, "y" if i % 2 else "x", 10), "iron", f"lan-50", f"link{i % 2}", ink=True, cast=False)
    for x in (-150, 150, -276, 276): lantern(sc, x, 4, 74, 122); sc.side.append((np.array((x, 2, 76.0)), 1.2 if abs(x) < 200 else 1.3, 60))
    # --- his right hand side (left of the picture)
    skull(sc, -108, y, 22, .95, "wsk1"); bottle(sc, -119, y, 22, "glassg", 12, 3.2); bottle(sc, -128, y, 22, "shard", 14, 3.4)
    books(sc, -131, y, 47, 5, 3, 0); sc.add(lathe(-104, y, 47, [(4.6, 0), (5.4, 4), (4.8, 8), (2.6, 10), (3.4, 11.4)]), "cobble", "wjar", "wjar", True, ink=True)
    sc.add(lathe(-126, y, 73, [(4, 0), (4, 1), (1.2, 2.4), (1.2, 6), (4, 8.5), (5, 13), (4, 13.1), (.2, 9)]), "gold", "wcup", "wcup", True, ink=True); bottle(sc, -114, y, 73, "glassr", 14, 3.6); bottle(sc, -104, y, 73, "glassb", 11, 3.0)
    # the rack of arms
    sc.add(box(-262, -182, WY - 3, WY, 12, 104), "wood2", "rack", "rack", False, planks(13, "x", "z", 11, 1, "wood2", 90), ink=True)
    for z in (14, 58, 101): sc.add(box(-264, -180, WY - 5, WY, z, z + 4), "wood", "rack", f"rail{z}", False, planks(9, "z", "x", z, .9, "wood", 70), ink=True)
    item_in(sc, items.cuirass, -242, y - 4, 20, "rk1", 1.0); item_in(sc, lambda s: goods.shield(s), -202, y - 1, 19, "rk2", 1.05)
    item_in(sc, items.axe, -242, y, 63, "rk3", 1.0); item_in(sc, items.saber, -202, y, 63, "rk4", 1.0)
    # the far shelves
    books(sc, -350, y, 22, 6, 4, 12); skull(sc, -306, y, 22, 1.0, "wsk2"); bottle(sc, -296, y, 22, "glassb", 13)
    bottle(sc, -347, y, 47, "glassr", 13); bottle(sc, -337, y, 47, "glassg", 15, 3.8); item_in(sc, goods.fistful, -322, y, 47, "wcr", .62); books(sc, -311, y, 47, 4, 8, 0)
    item_in(sc, goods.purse, -340, y, 73, "wpu", .72); books(sc, -326, y, 73, 4, 1, 12); candle(sc, -298, y, 73, 8, "wca")
    # on the counter
    item_in(sc, lambda s: goods.chest(s, inside="coin"), -126, 0, 0, "wch", .95); stack(sc, -103, -8, 0, 2, grp="wst0"); stack(sc, -107, 1, 0, 5, grp="wst0"); stack(sc, -148, -9, 0, 1, grp="wst1"); stack(sc, -149, 2, 0, 3, grp="wst1")
    item_in(sc, lambda s: goods.sack(s, 11), -176, 1, 0, "wsa", .95); item_in(sc, lambda s: goods.sack(s, 10), -194, -4, 0, "wsb", .85)
    z = flat_books(sc, -226, 0, 4, 2, "wfb"); candle(sc, -227, 0, z, 6, "wfb"); stack(sc, -250, 2, 0, 6, grp="wst2"); stack(sc, -260, -5, 0, 3, grp="wst2"); stack(sc, -242, -9, 0, 1, grp="wst2")
    item_in(sc, goods.pouch, -290, 0, 0, "wpo", .8); item_in(sc, items.core, -320, 0, 0, "wco", .72); stack(sc, -345, 0, 0, 4, grp="wst3"); stack(sc, -354, -7, 0, 2, grp="wst3")
    # --- his left hand side (right of the picture)
    skull(sc, 113, y, 22, 1.0, "esk1"); bottle(sc, 126, y, 22, "glassb", 13)
    bottle(sc, 103, y, 47, "glassr", 12, 3.0); books(sc, 110, y, 47, 4, 6, 12)
    sc.add(lathe(106, y, 73, [(4.6, 0), (5.6, 4), (5.0, 9), (2.6, 11), (3.6, 12.6)]), "cobble", "ejar", "ejar", True, ink=True); bottle(sc, 117, y, 73, "glassg", 14, 3.6); bottle(sc, 127, y, 73, "shard", 12, 3.2)
    # cloaks on pegs, curios above
    sc.add(box(182, 262, WY - 3, WY, 60, 68), "wood", "pegs", "pegs", False, planks(9, "z", "x", 21, .9, "wood", 70), ink=True)
    for k, (a, b) in enumerate(((182, 262),)): shelf(sc, a, b, 77, 8, 5); bracket(sc, a + 8, 77); bracket(sc, b - 8, 77)
    item_in(sc, items.cloak, 202, y - 5, 24, "pg1", 1.0); item_in(sc, items.phase, 242, y - 5, 24, "pg2", 1.0)
    for x in (202, 242): sc.add(ball(x, WY - 6, 64, 2.0, 3.4, 2.0, U=10, Vn=8), "iron", f"peg{x}", "peg", True, ink=True)
    item_in(sc, items.idol, 199, y, 77, "cu1", .74); item_in(sc, items.sigil, 222, y, 77, "cu2", .72); item_in(sc, items.glass, 246, y, 77, "cu3", .74)
    books(sc, 294, y, 22, 6, 7, 0); bottle(sc, 332, y, 22, "glassg", 14, 3.8); skull(sc, 345, y, 22, .95, "esk2")
    skull(sc, 300, y, 47, .9, "esk3"); bottle(sc, 312, y, 47, "shard", 14); bottle(sc, 321, y, 47, "glassr", 11, 3.0); books(sc, 330, y, 47, 4, 3, 12)
    candle(sc, 298, y, 73, 7, "eca"); books(sc, 306, y, 73, 5, 10, 12); sc.add(lathe(343, y, 73, [(4, 0), (4, 1), (1.2, 2.4), (1.2, 6), (4, 8.5), (5, 13), (4, 13.1), (.2, 9)]), "gold", "ecup", "ecup", True, ink=True)
    z = flat_books(sc, 114, 1, 3, 4, "efb"); skull(sc, 114, 1, z, .8, "efb")
    item_in(sc, lambda s: goods.chest(s, "wood2", "gold", 13, "shard"), 145, 0, 0, "ech", .95); item_in(sc, goods.purse, 178, 0, 0, "epu", .9); stack(sc, 199, -3, 0, 4, grp="est1"); stack(sc, 209, 2, 0, 6, grp="est1"); stack(sc, 208, -10, 0, 1, grp="est1")
    candle(sc, 226, 4, 0, 9, "eca2"); candle(sc, 231, 7, 0, 6, "eca2"); item_in(sc, items.coin, 252, 3, 0, "elc", .62)
    item_in(sc, lambda s: goods.sack(s, 11), 288, 1, 0, "esa", .95); item_in(sc, lambda s: goods.sack(s, 10), 306, -4, 0, "esb", .8); z = flat_books(sc, 338, 0, 4, 7, "efb2"); stack(sc, 338, 0, z, 2, 3.4, "efb2")


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; k, of = map(int, A[0].split("/")); t0 = time.time(); ph = [int(a[1:]) for a in A if a[0] == "~"]
    X0, X1 = -98 - HALF, 97 + HALF; rooms.PH = ph[0] if ph else 0; M = 2
    cut = [X0 + round((X1 - X0) * i / of) for i in range(of + 1)]; a, b = cut[k], cut[k + 1]
    sc = Wide(25); room_wide(sc); y0 = -UP
    img = with_face(sc, a - M, y0 - M, b + M, ROWS + M)
    png(os.path.join(rooms.OUT, f"_w{k}{'p%d' % ph[0] if ph else ''}.png"), img[M:-M, M:-M]); print("ok wide", A, round(time.time() - t0, 1), "s")
