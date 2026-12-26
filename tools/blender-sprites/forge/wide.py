"""The Smithy, built out for windows wider or taller than a phone: the same room1 with more forge either side and above.
RUN  bash wide.sh   (blender -b --factory-startup -P wide.py -- <what> <part>/<parts>)   -> out/_w_<what>_<part>.png, then wide.cjs
what: s = with him in it, e = empty, fs / fe = the same two lit by a blow, L1-4 / C1-4 = empty under another picture of the lanterns / the candles
The middle 195 columns from row 0 down must stay pixel for pixel forges.py's room1 (his frames are pasted over it): the new lamps
fade out before they reach it, and wide.cjs refuses to pack if it changed."""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forges
from forges import *

HALF, UP, ROWS = 270, 60, 178                                      # columns added each side, rows added above, rows of room1
WY = 66; FL = -36; E = 98 + HALF + 12


class Wide(Scene):
    """Side lamps only count out here, so the approved middle keeps its light."""
    def __init__(s, elev=25.0): super().__init__(elev); s.side = []
    def light(s, P, N, back=None):
        L, share = super().light(P, N, back); warm = L * share; cold = L - warm; off = P + N * .25
        far = np.clip((np.abs(P[:, 0]) - 117) / 20, 0, 1)
        for p, I, r, w, shd in s.side:
            v = p - P; d = np.linalg.norm(v, axis=1); u = v / np.maximum(d, 1e-6)[:, None]
            c = np.maximum((N * u).sum(1) * .8 + .2, 0) * I / (1 + (d / r) ** 2) * far
            if shd:
                for i in np.nonzero(c > .03)[0]:
                    if s.stree.ray_cast(tuple(off[i]), tuple(u[i]), max(d[i] - 3, .1))[2] is not None: c[i] *= .22
            if w: warm += c
            else: cold += c
        return cold + warm, warm / np.maximum(cold + warm, 1e-6)


def quad(x0, x1, z0, z1, y): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)]
disc = lambda r, n=18, cx=0, cz=0: [(cx + r * math.sin(2 * math.pi * k / n), cz + r * math.cos(2 * math.pi * k / n)) for k in range(n)]


def lan(sc, x):
    keep = rooms.JIT; l = LIGHTS[LIGHT[1]]; rooms.JIT = [l[0][1 + (x < 0) * 0]] * 4; lantern(sc, x, 30, 80, 26); rooms.JIT = keep
    sc.side.append((np.array((x, 24, 78.0)), .66 * l[2], 62, True, True))


def can(sc, x, y, z, h, grp):
    keep = rooms.JIT; c = LIGHTS[LIGHT[0]]; rooms.JIT = [c[0][abs(int(x)) % 3]] * 4; candle(sc, x, y, z, h, grp); rooms.JIT = keep
    sc.side.append((np.array((x, y - 5, z + h + 4.0)), .34 * c[1], 18, True, False))


def post(sc, x):
    sc.add(box(x - 6, x + 6, WY - 9, WY, FL, 122), "wood", f"post{x}", "post", False, planks(12.5, "x", "z", 3 + x, 1, "wood", 64, False), ink=True)
    sc.add(box(x - 9, x + 9, WY - 11, WY, 112, 122), "wood", f"post{x}", "corbel", False, planks(20, "z", "x", 5 + x, .9, "wood", 60, False), ink=True, boost=.03)
    for z in (12, 82): sc.add(box(x - 6.8, x + 6.8, WY - 10, WY, z, z + 5), "black", f"post{x}", f"band{z}", False, lambda R, N, P: dict(add=np.where((np.abs(np.abs(R[:, 0] - x) - 4) < .9) & (np.abs(R[:, 2] - z - 2.5) < 1), .3, 0)), ink=True, boost=.10)


def logs(sc, x, y, rows, grp, r=5.6, seed=1.0):
    """split wood stacked against the wall, sawn ends to the front"""
    for j, n in enumerate(rows):
        for i in range(n):
            q = float(h1(i * 5.7 + j * 11.3 + seed)); rr = r * (.88 + .2 * q); cx = x + (i - (n - 1) / 2) * r * 2.02 + (q - .5) * .8; cz = FL + r + j * r * 1.76; dy = (q - .5) * 5
            def ends(R, N, P, rr=rr, q=q):
                d = np.hypot(R[:, 0], R[:, 2]); a = np.arctan2(R[:, 0], R[:, 2]); crack = np.abs(np.mod(a + q * 6, 2.1) - 1) < .16
                return dict(mat=np.where(d > rr - 1.15, MI["seam"], MI["wood"]), add=np.where(d > rr - 1.15, .10, np.where(crack & (d < rr * .8), -.22, np.where(np.mod(d + q * 2, 2.1) < .8, .02, .17))))
            sc.add(move(slab(disc(rr, 14), 24), cx, y + dy, cz), "wood", grp, f"log{j}{i}", False, ends, disc3(rr), ink=True, line=.4, boost=.04 + (q - .5) * .16)


def disc3(rr): return slab(disc(rr, 14), 24)[0]


def barrel(sc, x, y, s, grp, seed=0):
    stave = lambda R, N, P: dict(add=np.where(np.mod(np.degrees(np.arctan2(R[:, 1] - y, R[:, 0] - x)) + 360, 20) < 2.8, -.26, (h1(np.floor((np.degrees(np.arctan2(R[:, 1] - y, R[:, 0] - x)) + 360) / 20) + seed) - .5) * .16))
    sc.add(loft([(FL, 12.5 * s, 10.4 * s, x, y, 2), (FL + 14 * s, 15 * s, 12.4 * s, x, y, 2), (FL + 29 * s, 12.8 * s, 10.6 * s, x, y, 2), (FL + 29.01 * s, 11.2 * s, 9.2 * s, x, y, 2), (FL + 27.6 * s, 11 * s, 9 * s, x, y, 2)], 32), "wood", grp, "staves", False, stave, ink=True)
    for z, r in ((3, 13.4), (8.6, 14.7), (20, 14.8), (25.4, 13.7)): sc.add(loft([(FL + z * s, r * s + .3, r * .826 * s + .3, x, y, 2), (FL + (z + 2.4) * s, r * s + .4, r * .826 * s + .4, x, y, 2)], 32), "black", grp, f"hoop{z}", False, line=.5, boost=.16)


def crate(sc, x, y, z, w, h, grp, a=0, seed=5):
    f = Fig(sc, (x, y, z), rot("z", a), grp); f.add(box(-w, w, -w * .7, w * .7, 0, h), "wood", "crate", False, planks(h / 3, "z", "x", seed, .9, "wood", 60), line=.6)
    for sx in (-1, 1): f.add(box(sx * w - 2, sx * w + 2, -w * .7 - .8, -w * .7, 0, h), "wood2", f"batten{sx}", False, line=.5, boost=.14)
    return f


def ingots(sc, x, y, z, n, mat, grp):
    k = 0
    for j in range(n, 0, -1):
        for i in range(j): sc.add(move(loft([(0, 4.9, 8.4, 0, 0, 7), (4.6, 3.8, 7.4, 0, 0, 7)], 24), x + (i - (j - 1) / 2) * 10.4, y, z + (n - j) * 4.7), mat, grp, f"in{k}", False, ink=True, line=.5, boost=.08); k += 1


def helm(sc, x, y, z, s, grp, mat="steel", R=None):
    f = Fig(sc, (x, y, z), (np.eye(3) if R is None else R) * s, grp)
    f.add(loft([(0, 6.6, 7.2, 0, 0, 2.2), (6, 6.8, 7.4, 0, 0, 2.1), (10.4, 5.2, 5.8, 0, 0, 2), (12.8, 2.0, 2.4, 0, 0, 2), (13.2, .3, .3, 0, 0, 2)], 24), mat, "dome", True, line=.6)
    f.add(loft([(4.4, 7.2, 7.8, 0, 0, 2.2), (6.4, 7.2, 7.8, 0, 0, 2.2)], 24), "brass", "brow", False, line=.5); f.add(box(-1, 1, -8.6, -7, .2, 6), "brass", "nasal", False, line=.4)
    for sx in (-1, 1): f.add(box(sx * 3.4 - 1.7, sx * 3.4 + 1.7, -7.6, -7.0, 2.2, 4.3), "hole", f"eye{sx}", False, line=.4)


def stand(sc, x, y, grp, body):
    sc.add(tube([(x, y, FL + 1), (x, y, FL + 46)], 1.7, 8, bend=False), "wood", grp, "pole", ink=True)
    for a in (20, 110, 200, 290): sc.add(tube([(x, y, FL + 7), (x + 10 * math.cos(math.radians(a)), y + 8 * math.sin(math.radians(a)), FL + 1)], 1.6, 8, bend=False), "wood", grp, f"foot{a}", ink=True)
    body()


def grindstone(sc, x, y):
    z = FL + 21; f = Fig(sc, (x, y, z), grp="grind")
    grit = lambda R, N, P: dict(add=np.where(np.hypot(R[:, 0], R[:, 2]) > 13.2, .12, 0) + np.where(np.abs(np.hypot(R[:, 0], R[:, 2]) - 9) < .7, -.12, 0) + worn(4, .10)(R, N, P)["add"])
    f.add(slab(disc(15.4, 28), 6), "granite", "stone", False, grit, line=.8, boost=.10)
    for q, dy in (("b", 6), ("f", -6)):
        for sx in (-1, 1): f.add(tube([(0, dy, 1), (sx * 17, dy * 1.5, -20.6)], 1.9, 8, bend=False), "wood", f"leg{q}{sx}", False, line=.6, boost=.05)
    f.add(box(-14, 14, -9.6, -7.6, -14.6, -11.2), "wood", "tie", False, planks(9, "z", "x", 3, .9, "wood", 60), line=.6, boost=.06); f.add(tube([(0, -9, 0), (0, 9, 0)], 2.0, 10, bend=False), "black", "axle", False, line=.4, boost=.25)
    f.add(tube([(0, -9.4, 0), (7.4, -9.8, 4.6), (7.8, -13.6, 4.8)], 1.2, 8), "black", "crank", boost=.28, line=.4); f.add(ball(7.8, -14, 4.8, 1.9, 2.4, 1.9), "wood", "knob", line=.4, boost=.12)


def room_wide(sc):
    room1(sc); y = WY - 6; br = bricks(9.6, 18, seed=5)
    # the same wall, floor, beam and chimney, carried on; a barred window at the far left
    for a, b in ((-E, -354), (-290, -98), (98, E)): sc.add(quad(a, b, FL, 124, WY), "stone", "wall", f"w{a}", False, br)
    arch(sc, WY, 14, -354, -290, FL, 124, -322, 15, 76, br, sill=44, trim=5.5); sc.add(box(-338, -306, WY + 13, WY + 14, 40, 96), "water", "sky2", "sky", False, boost=.30)
    for x in (-331, -322, -313): sc.add(box(x - .9, x + .9, WY + 5, WY + 7, 40, 96), "black", "bars", f"xb{x}", False, ink=True)
    sc.add(box(-339, -305, WY + 5, WY + 7, 62, 64), "black", "bars", "xbar", False, ink=True); sc.side.append((np.array((-322, 20, 84.0)), .40, 44, False, False))
    sc.add(quad(-E, E, 124, 206, WY), "stone", "wall", "wup", False, br, boost=-.06)
    fl = bricks(12, 21, up="y", seed=6, mat="cobble", ce=1.0, rough=.8); pb = planks(20, "z", "x", 7, .9, "wood", 88)
    for a, b in ((-E, -110), (110, E)): sc.add(box(a, b, -90, WY, FL - 1, FL), "cobble", "floor", "floor", False, fl, boost=-.02); sc.add(box(a, b, 26, 35, 119, 128), "wood", "beam", "beam", False, pb, ink=True, boost=.10)
    for s in (-1, 1):
        for x in (s * 132, s * 232, s * 326): sc.add(box(x - 3, x + 3, 25, 36, 118, 129), "black", "beam", f"bs{x}", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 2] - 123.5) < 1.1, .3, 0)), ink=True, line=.6, boost=.1)
    HX = -62; sc.add(loft([(123.9, 20, 8.5, HX, WY - 6.5, 14), (210, 17, 7.6, HX, WY - 5.8, 14)], 40), "stone", "hood", "flue", False, bricks(8.4, 15, seed=14), ink=True)
    sc.add(loft([(136, 21.2, 9.0, HX, WY - 6.6, 12), (139.4, 20.4, 9.0, HX, WY - 6.6, 12)], 40), "black", "hood", "strap136", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0]), 9) < 2, .24, 0)), line=.8, boost=.05)
    for x in (-372, -172, 172, 372): post(sc, x)
    for x in (-272, -188, 188, 272): lan(sc, x)
    for x in (-230, 230): sc.side.append((np.array((x, -80, 44.0)), .40, 104, True, False)); sc.side.append((np.array((x * 1.45, -70, 40.0)), .26, 80, False, False))
    for x in (-136, 136): sc.side.append((np.array((x, -60, 40.0)), .30, 60, True, False))
    # --- left of the hearth: split logs, crossed axes over them
    logs(sc, -136, 46, (5, 4, 3), "logs"); logs(sc, -112, 30, (1,), "logs", seed=4)
    for s in (-1, 1): item_in(sc, items.axe, -139 + s * 1.0, y + 2, 38, f"wax{s}", 1.02, rot("y", 0) if s > 0 else np.diag([-1.0, 1, 1]))
    item_in(sc, lambda s: goods.shield(s), -139, y - 5, 42, "wsh", .86)
    # the rack of arms, and the grindstone under it
    sc.add(box(-262, -186, WY - 2.6, WY, 24, 92), "wood2", "rack", "rack", False, planks(13, "x", "z", 11, 1, "wood2", 90), ink=True)
    for z in (28, 78): sc.add(box(-264, -184, WY - 6, WY, z, z + 5), "wood", "rack", f"rl{z}", False, planks(9, "z", "x", z, .9, "wood", 70), ink=True, boost=.05)
    down = rot("y", 180)
    for i, (x, s) in enumerate(((-254, 1.24), (-240, 1.30), (-196, 1.22))): sword(sc, (x, WY - 8, 88), down @ rot("y", (i - 1) * 2), f"rk{i}", s)
    hammer(sc, (-226, WY - 8, 84), (0, .02, -1), (1, -.2, 0), back=5, L=36, head=(5.0, 8.0, 5.2), grp="rkh", r=1.6); hammer(sc, (-209, WY - 8, 84), (0, .02, -1), (1, -.25, 0), back=5, L=30, head=(4.0, 7.0, 4.2), grp="rkh2", r=1.4, band=False)
    grindstone(sc, -222, 16); f = Fig(sc, (-196, 4, FL), rot("z", 10), "pail2"); f.add(loft([(0, 5.6, 5.6, 0, 0, 2), (10, 7.4, 7.4, 0, 0, 2), (10.01, 6.4, 6.4, 0, 0, 2), (8, 6.2, 6.2, 0, 0, 2)], 24), "wood", "pail", False, line=.6); f.add(loft([(7.8, 6.2, 6.2, 0, 0, 2), (8.2, 6.2, 6.2, 0, 0, 2)], 20), "water", "wet", False, line=.5, boost=.1); f.add(tube([(-7, 0, 9), (-5, -2, 16), (0, -3, 18), (5, -2, 16), (7, 0, 9)], .7, 7), "black", "bail", boost=.2, line=.4)
    # under the far window: a barrel, crates, a sack
    barrel(sc, -298, 34, 1.0, "br1"); f = crate(sc, -334, 34, FL, 17, 20, "cr1", 5); crate(sc, -336, 34, FL + 20, 13, 15, "cr2", -8, 9); can(sc, -341, 32, FL + 35, 6, "cr2"); item_in(sc, lambda s: goods.sack(s, 11), -306, 4, FL, "sk1", 1.05); helm(sc, -299, 33, FL + 28.6, 1.05, "br1h", "iron")
    # --- right of him: the tool rail runs on over a bench
    sc.add(box(97, 163, WY - 3, WY, 60, 65), "wood", "rail", "rail2", False, planks(20, "z", "x", 3, 1, "wood", 70), ink=True, boost=.05)
    for x in (108, 121, 136, 151): sc.add(tube([(x, WY - 3, 62), (x, WY - 6, 62), (x, WY - 6.4, 64)], .8, 6), "black", "rail", f"hook{x}", boost=.2)
    f = Fig(sc, (108, WY - 6, 57), grp="tool4")                                                    # round-jawed tongs
    for k in (-1, 1): f.add(tube([(k * 1.0, 0, -27), (k * 3.0, 0, -23), (k * 1.0, 0, -18), (-k * 1.4, 0, -9), (-k * 1.8, 0, 0), (-k * .8, 0, 3)], .95, 7), "black", f"t{k}", boost=.22, line=.4)
    sc.add(ring((121, WY - 6, 53), 6.0, 1.5, "y", 20), "iron", "tool5", "coil", ink=True, boost=.05); sc.add(ring((122, WY - 8, 50), 6.2, 1.4, "y", 20), "iron", "tool5", "coil2", ink=True, boost=.12, line=.5)
    hammer(sc, (136, WY - 6, 57), (0, .02, -1), (1, -.25, 0), back=4, L=16, head=(3.2, 6.6, 3.0), grp="tool6", r=1.2)
    f = Fig(sc, (151, WY - 6, 56), grp="tool7"); f.add(slab([(-3.6, 0), (3.6, 0), (2.4, -24), (-1.4, -24)], 1.0), "steel", "saw", False, lambda R, N, P: dict(add=np.where((R[:, 0] < -2.4 + (-R[:, 2]) * .09) & (np.mod(R[:, 2], 2.4) < 1.1), -.4, .02)), line=.4); f.add(box(-4.2, 4.2, -1.2, 1.2, -1, 5), "wood", "sawgrip", False, line=.5, boost=.06)
    sc.add(box(112, 166, 34, 62, -10, -6), "wood", "bench", "btop", False, planks(9, "y", "x", 6, 1, "wood", 70), ink=True, line=.6, boost=.04); sc.add(box(114, 164, 36, 38, -17, -10), "wood2", "bench", "apron", False, planks(9, "z", "x", 2, 1, "wood2", 80, False), ink=True, line=.6)
    for x in (117, 161): sc.add(box(x - 3, x + 3, 35, 41, FL, -10), "wood", "bench", f"leg{x}", False, planks(9, "x", "z", x, 1, "wood", 70, False), ink=True, line=.6)
    sc.add(box(114, 164, 40, 58, FL + 7, FL + 9.4), "wood2", "bench", "shelf", False, planks(9, "y", "x", 4, 1, "wood2", 60), ink=True, line=.6); ingots(sc, 138, 46, FL + 9.4, 2, "iron", "ing1"); crate(sc, 122, 47, FL + 9.4, 7, 9, "bx1", 0, 3)
    f = Fig(sc, (124, 38, -6), grp="vice"); f.add(box(-5, 5, -3, 6, 0, 4), "iron", "vb", False, worn(3), line=.5); f.add(box(-6.4, 6.4, -4.4, -1.4, 3, 11), "iron", "jaw1", False, worn(4), line=.5, boost=.12); f.add(box(-6.4, 6.4, 1.4, 4.4, 3, 11), "iron", "jaw2", False, worn(5), line=.5); f.add(tube([(0, -4, 5), (0, -9, 5)], 1.5, 8, bend=False), "black", "screw", boost=.2, line=.4); f.add(tube([(-5, -9, 3.6), (5, -9, 6.6)], .8, 7, bend=False), "steel", "bar", line=.4)
    helm(sc, 144, 46, -6, 1.0, "hm1"); can(sc, 158, 46, -6, 6, "bca"); sc.add(slab([(-6, 0), (6, 0), (6, 1.4), (-6, 1.4)], 6)[0:2] if False else box(130, 137, 40, 46, -6, -4.4), "steel", "blank", "blank", False, ink=True, line=.4)
    # a banner with a hammer on it, two suits standing under it
    def cloth_(R, N, P):
        x, z = R[:, 0], R[:, 2]; edge = (np.abs(x) > 15.6) | (z > 74); ham = ((np.abs(x) < 9.2) & (np.abs(z - 57) < 5.6)) | ((np.abs(x) < 2.0) & (z > 30) & (z < 57)); fold = np.sin(x * .55 + 1) * .10
        return dict(mat=np.where(edge | ham, MI["brass"], MI["velvet"]), add=fold + np.where(ham, .06, np.where(edge, -.04, 0)))
    ban = slab([(-18, 78), (-18, 20), (-9, 26), (0, 14), (9, 26), (18, 20), (18, 78)], 1.2); sc.add(move(ban, 227, WY - 4, 18), "velvet", "banner", "cloth", False, cloth_, ban[0], ink=True, boost=.05); sc.add(tube([(205, WY - 5, 97), (249, WY - 5, 97)], 1.5, 8, bend=False), "wood", "banner", "rod", False, ink=True, boost=.05)
    for sx in (205, 249): sc.add(ball(sx, WY - 5, 97, 2.5, 2.5, 2.5, U=10, Vn=8), "brass", "banner", f"knob{sx}", ink=True)
    stand(sc, 205, 26, "st1", lambda: (item_in(sc, items.cuirass, 205, 26, FL + 14, "st1b", 1.12), helm(sc, 205, 25, FL + 48, 1.0, "st1h")))
    stand(sc, 248, 30, "st2", lambda: (item_in(sc, items.cloak, 248, 30, FL + 8, "st2b", 1.16),))
    item_in(sc, lambda s: goods.shield(s), 227, 8, FL, "st3", .86, rot("x", -14)); ingots(sc, 258, 2, FL, 2, "brass", "ing3")
    # the far wall: shelves of stock, a barrel of blades under them
    for zi, z in enumerate((20, 46, 72)):
        sc.add(box(290, 354, WY - 13, WY, z - 2.4, z), "wood", "shelf", f"xs{z}", False, planks(20, "y", "x", 3 + zi, 1, "wood", 60, False), ink=True)
        for bx in (298, 346): sc.add(box(bx - 1, bx + 1, WY - 10, WY, z - 7, z - 2.4), "black", "shelf", f"br{bx}{z}", False, ink=True, boost=.1)
    ingots(sc, 304, y, 20, 2, "brass", "sh1"); ingots(sc, 336, y, 20, 2, "iron", "sh2"); helm(sc, 303, y, 46, .95, "sh3", "iron"); helm(sc, 322, y, 46, .95, "sh4"); bottle(sc, 337, y, 46, "glassr", 12, 3.2); bottle(sc, 346, y, 46, "glassg", 14, 3.6)
    skull(sc, 300, y, 72, .95, "sh5"); can(sc, 313, y, 72, 7, "sh6"); books(sc, 322, y, 72, 5, 4, 12)
    barrel(sc, 306, 30, 1.0, "br2"); crate(sc, 338, 34, FL, 16, 18, "cr3", -6, 7); item_in(sc, lambda s: goods.chest(s), 338, 33, FL + 18, "ch1", .8)
    for i, (x, a, g) in enumerate(((299, -9, 0), (307, 2, 0), (314, 11, 0))): sword(sc, (x, 30, FL + 50), rot("y", 180 + a), f"bb{i}", 1.0)


def paint(what, x0, y0, x1, y1):
    if what[0] in "LC": LIGHT[:] = [int(what[1]), 0] if what[0] == "C" else [0, int(what[1])]
    sc = Wide(25); room_wide(sc)
    if what[0] == "f": sc.lamp(v3(HOTSPOT[1]) + [0, -6, 10], 1.5, 40, True, False)
    if what in ("s", "fs"):
        SMITH[1][0](sc, idle="rest"); a = sc.render(x0, y0, x1, y1); m = actor(sc); a[m] = (255, 0, 255, 255); return a          # him: cut out here, filled in from the empty room
    return sc.render(x0, y0, x1, y1)


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; what = A[0]; t0 = time.time(); M = 2; X0_, X1_ = -98 - HALF, 97 + HALF
    if "/" in A[1]:
        k, of = map(int, A[1].split("/")); cut = [X0_ + round((X1_ - X0_) * i / of) for i in range(of + 1)]; a, b = cut[k], cut[k + 1]
        img = paint(what, a - M, -UP - M, b + M, ROWS + M); png(os.path.join(OUT, f"_w_{what}_{k}.png"), img[M:-M, M:-M])
    else: a, b = map(int, A[1:3]); png(os.path.join(OUT, f"_wq_{a}.png"), paint(what, a, -UP, b, ROWS))
    print("ok wide", A, round(time.time() - t0, 1), "s")
