"""Barrels, bales, a rack of arms."""
from akit import *
mats({"straw": ("160f0c 33230f 5f451c 8f6d2e bb9548 dcbf74", "11111a 24222a 423d3a 655d4c 8c8263 b0a785")})
def bale(sc, x, y, z, a, grp, w=9, h=7.5):
    g = box(-w, w, -6, 6, 0, h); st = lambda R, N, P: dict(add=np.where(np.abs(np.abs(R[:, 0]) - w * .45) < .8, -.30, (h1(np.floor(R[:, 0] / 2.2) * 3.1 + np.floor(R[:, 2] / 1.3) * 7.7 + np.floor(R[:, 1] / 2) * 1.9) - .5) * .26))
    sc.add(move(g, x, y, z, R=rot("z", a)), "straw", grp, "bale", False, st, g[0], ink=True, line=.5, boost=-.10)
def barrel_(sc, c, r, grp, s=1.0):
    q = at(c, r); sc.add(loft([(0, 8 * s, 8 * s, *q[:2], 2), (11 * s, 10.4 * s, 10.4 * s, *q[:2], 2), (22 * s, 8.4 * s, 8.4 * s, *q[:2], 2)], 24), "wood", grp, "st", False, lambda R, N, P: dict(add=np.where(np.mod(np.arctan2(P[:, 1] - q[1], P[:, 0] - q[0]) * 8 / math.pi, 1) < .16, -.2, 0)), ink=True); [sc.add(loft([(z * s, w * s, w * s, *q[:2], 2), ((z + 2.6) * s, w * s, w * s, *q[:2], 2)], 24), "black", grp, f"h{z}", False, ink=True, line=.5, boost=.15) for z, w in ((3, 9.6), (16, 10.2))]
def rack(sc, c, r):
    p = at(c, r); g = "rack"; [sc.add(tube([p + [q * 17, 0, 0], p + [q * 17, 0, 30]], 1.8, 7, bend=False), "wood", g, f"p{q}", False, ink=True) for q in (-1, 1)]; sc.add(tube([p + [-19, 0, 26], p + [19, 0, 26]], 1.6, 7, bend=False), "wood", g, "r", False, ink=True, boost=.06)
    for i, x in enumerate((-10, 0, 10)): sc.add(tube([p + [x, -5, 0], p + [x + 1, 1, 44]], 1.1, 6, bend=False), "wood", g + str(i), "sh", False, ink=True, boost=.05); sc.add(slab([(x - 2.6, 44), (x + 1, 56), (x + 4.4, 44)], 1.4) if False else move(slab([(-2.8, 0), (0, 12), (2.8, 0)], 1.4), p[0] + x + 1, p[1] + 1, 43), "steel", g + str(i), "hd", False, ink=True, boost=-.05)
