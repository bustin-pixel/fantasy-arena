"""The ways out of a dungeon's arena: north, west and east, each shut (F.open 0) or open (1) or on its way.
Behind the north way a passage runs off into the dark; the side ways are gaps in the side walls, whose inner faces stand just inside a phone's edges.
In a wide window the rooms beyond the side walls are dimmed (sc.dim), so the fight's own room is the lit one."""
from akit import *
G0, G1 = 300, 372                                                                           # the side ways, rows on a phone
way = lambda d: F.open.get(d, 0.0)
ease = lambda t, a=0.0, b=1.0: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0), 1))
CW = lambda: 181 + F.dx
SIDES = ((-1, "w"), (1, "e"))
QUAD = [(0, 1, 2), (0, 2, 3)]


def begin(sc, x=0, hw=27, soft=False):
    """call first: leaves the floor open behind the north way, and dims what lies beyond the side walls"""
    w = CW() + 18
    fade = lambda P: np.clip((np.abs(P[:, 0]) - CW() - 8) / 64 + (bay(np.floor(P[:, 0]), np.floor(P[:, 1] * SE + P[:, 2] * CE)) - .5) * .34, 0, 1)
    if F.half > w + 30: sc.dim = (lambda P: 1 - .54 * fade(P)) if soft else lambda P: np.where(np.abs(P[:, 0]) > w, .46, 1.0)     # soft: no wall to hide the edge
def passage(sc, x, hw, mat, deep=96, drop=4.6, step=11, dark=1.0, end=True, fn=None, y0=0.0, top=110, glow=None):
    """the floor behind the north way: stairs going down into the dark (drop: how far a step falls), or level ground with fn's paint. glow = what its light colours the first steps"""
    w = hw + 9; sc.slope = drop / step; F.gap = (x - w, x + w, y0)
    for i in range(int(deep / step) + 1):
        a, b = y0 + i * step, y0 + (i + 1) * step; z = -i * drop
        def fl(R, N, P, a=a, i=i):
            d = (P[:, 1] - y0) / deep; lip = P[:, 1] - a < 1.7; r = dict(mat=np.full(len(P), MI[glow if glow and i < 5 else mat]), add=np.where(lip, .36, -.08) + (h1(np.floor((P[:, 0] - x) / 7 + i * 3.3) * 3.1 + i * 7.7) - .5) * .08 - d * 1.05 * dark); return fn(P, d, r) if fn else r
        sc.add(([(x - w, a, z), (x + w, a, z), (x + w, b, z), (x - w, b, z)], QUAD), mat, f"pass{x}", f"st{i}", False, fl, cast=False, line=9)
        if drop: sc.add(([(x - w, b, z - drop), (x + w, b, z - drop), (x + w, b, z), (x - w, b, z)], QUAD), "hole", f"pass{x}", f"ri{i}", False, cast=False)
    if end: back(sc, x - w - 4, x + w + 4, -90, top, "hole", y0 + deep)
    for q in (-1, 1): sc.add(([(x + q * w, y0 + 2, -90), (x + q * w, y0 + deep, -90), (x + q * w, y0 + deep, top), (x + q * w, y0 + 2, top)], QUAD), "hole", f"pass{x}", f"sd{q}", False, cast=False)


def leaf(sc, hx, hy, ang, L, h, kind, grp, z0=0.0, mat=None, paint=None, top=None):
    """one hinged leaf: built along +x from its hinge, then turned"""
    P_ = np.array([hx, hy, z0]); Rz = rot("z", ang); put = lambda g, m, n, fn=None, b=0.0, ln=.4, sm=False: sc.add(move(g, *P_, R=Rz), m, grp, n, sm, fn, g[0], ink=True, line=ln, boost=b)
    if kind in ("bars", "fence"):
        n = max(3, int(L / (7.5 if kind == "bars" else 6.2)))
        for i in range(n + 1):
            x = 1.4 + (L - 2.8) * i / n; hh = h + (3.5 * math.sin(math.pi * i / n) if kind == "fence" else 0); put(tube([(x, 0, 1), (x, 0, hh)], 1.35 if kind == "bars" else 1.05, 6, bend=False), "iron", "b", b=.06)
            if kind == "fence": put(lathe(x, 0, hh, [(2.0, 0), (.1, 5.5)], 6), "iron", "sp", b=.12, ln=.3)
        for z in ((h * .16, h * .55, h * .94) if kind == "bars" else (h * .18, h * .8)): put(box(0, L, -1.4, 1.4, z - 1.3, z + 1.3), "iron", "r", b=.08)
    elif kind == "stakes":
        n = max(3, round(L / 8.6))
        for i in range(n): x = (i + .5) * L / n; q = float(h1(i * 3.7 + abs(hx))); hh = h * (.86 + .16 * q); put(loft([(0, 4.4, 4.4, x, 0, 2), (hh, 4.1, 4.1, x, 0, 2), (hh + 10, .2, .2, x, 0, 2)], 9), "wood", f"s{i % 3}", lambda R, N, P, i=i: dict(add=np.where(h1(np.floor(R[:, 0] / 2) * 3.1 + np.floor(R[:, 2] / 9) * 7.7 + i) > .8, -.12, 0) + (float(h1(i * 5.1)) - .5) * .12), ln=.3)
        put(box(0, L, -6, -3.6, h * .45, h * .45 + 5), "wood", "rl", planks(20, "z", "x", 5, CE, "wood", 70), b=.06); put(box(0, L, 3.6, 6, h * .45, h * .45 + 5), "wood", "rl2", planks(20, "z", "x", 5, CE, "wood", 70), b=.06)
    else:                                                                                   # a solid leaf: planks and straps, plate, or whatever paint says
        poly = [(0, 0), (L, 0)] + (top or [(L, h), (0, h)]); m = mat or "wood"; put(slab(poly, 4), m, "leaf", paint or (planks(8, "x", "z", 4, 1, m, 90) if kind == "wood" else None), b=.02)
        for s in (-1, 1):
            if kind == "wood": [put(box(1, L - 1.5, *sorted((s * 2.0, s * 3.4)), z, z + 4), "iron", f"st{z:.0f}{s}", b=.08) for z in (h * .16, h * .58)]; put(ring((L - 5, s * 4, h * .42), 2.8, .9, "y", 10), "brass", "ring", b=.1)
            if kind == "plate": [put(ball(x, s * 2.4, z, 1.5, .8, 1.5, U=6, Vn=4), "steel", "rv", b=.05) for x in (4, L - 4) for z in np.arange(6, h, 11)]


arch_top = lambda hw, sp: [(hw - hw * math.sin(math.pi / 16 * a), sp + hw * math.cos(math.pi / 16 * a)) for a in range(9)]
def north_leaves(sc, x, hw, h, t, kind, y=5, mat=None, paint=None, top=None, deg=86):
    for q in (-1, 1): leaf(sc, x + q * hw, y, (0 if q < 0 else 180) - q * t * deg, hw, h, kind, f"nleaf{q}", mat=mat, paint=paint and paint(q), top=top)
def portcullis(sc, x, hw, top, t, n=6, y=4, mat="iron"):
    z0 = t * (top + 10); g = f"port{x}"
    for i in range(n): u = x - hw + (i + .5) * 2 * hw / n; h = top - hw + math.sqrt(max(hw * hw - (u - x) ** 2, 0)); sc.add(tube([(u, y, z0 + 3), (u, y, z0 + h)], 1.7, 6, bend=False), mat, g, "b", False, ink=True, boost=.05, line=.4); sc.add(lathe(u, y, z0 - 2, [(.2, 0), (2.3, 5)], 6), mat, g, "tip", False, ink=True, boost=.1, line=.3)
    for z in np.arange(12, top - 4, 17): sc.add(box(x - hw, x + hw, y - 1.6, y + 1.6, z0 + z, z0 + z + 2.8), mat, g, "h", False, ink=True, boost=.03, line=.4)
def sliding(sc, x, hw, h, t, mat, paint=None, y=13):
    """two leaves that run back into the wall"""
    for q in (-1, 1): g = box(*sorted((0, q * (hw + 1))), -2, 2, 0, h); sc.add(move(g, x + q * t * (hw + 3), y, 0), mat, f"slide{q}", "leaf", False, paint and (lambda R, N, P, q=q: paint(R, N, q)), g[0], ink=True, line=.4)


def capped(mat, ch=11, bw=22, seed=4, joint=26):
    """stone for a side wall: coping stones along its top, courses on its end"""
    end = bricks(ch, bw, seed=seed, mat=mat, ce=CE)
    def fn(R, N, P):
        d = end(R, N, P); up = N[:, 2] > .5; v = P[:, 1]; k = np.floor(v / joint); lz = v - k * joint; a = (h1(k * 5.3 + seed) - .5) * .16 + np.where(lz > joint - 1.6, .10, np.where(lz < 3.2, -.10, 0)); m = d.get("mat", np.full(len(R), MI[mat])); return dict(mat=np.where(up, np.where(lz < 1.6, MI["mortar"], MI[mat]), m), add=np.where(up, np.where(lz < 1.6, 0, a), d.get("add", 0)))
    return fn
def sidewalls(sc, mat, h=30, w=17, boost=.0, paint=None, posts=True, ph=12, pmat=None, to=-1500, mats2=None):
    for sd, d in SIDES:
        a, b = sorted((sd * CW(), sd * (CW() + w)))
        for n, (y0, y1) in enumerate(((Y(G0) + 6, 0), (to, Y(G1) - 6))): m = mats2[n] if mats2 else mat; sc.add(box(a, b, y0, y1, 0, h), m, f"side{d}", f"s{n}", False, paint or capped(m), ink=True, boost=boost)
        if posts:
            for n, r in enumerate((G0, G1)): post(sc, Real(sd * (CW() + 8)), Real(M(r)), 9, h + ph, (mats2[n] if mats2 else pmat or mat), 11, 5 + n, name=f"jamb{d}{n}")
def side_leaves(sc, kind, h=34, mat=None, paint=None, dirs="we", inset=10):
    """two leaves a side, swinging in towards the fight so they are seen face-on when open"""
    for sd, d in SIDES:
        if d not in dirs: continue
        t = way(d); ya, yb = Y(G0) - inset, Y(G1) + inset; L = (ya - yb) / 2 - .5
        for n, (y, s) in enumerate(((ya, -1), (yb, 1))): to = s * 180 if sd > 0 else 0; leaf(sc, sd * (CW() + 5), y, s * 90 + (to - s * 90) * t * .97, L, h, kind, f"leaf{d}{n}", mat=mat, paint=paint)
def jamb_torches(sc, lit=.34, z=34, r=44, fuel=None):
    for sd, d in SIDES: torch(sc, sd * (CW() + 5), Y(G0) - 11, z, PH[0] + (sd > 0) * 2, 1.0, 0); sc.lamp((sd * (CW() - 8), Y(G0) - 34, z), lit, r, True, False)
def lane(c, r, half=40, rc=336):
    """something growing where a side path runs: it steps north or south out of it as the way opens"""
    t = ease(way("w" if c < 0 else "e")); rr = float(r) if isinstance(r, Real) else M(r); m = M(rc); e = rr - m
    return Real(m + (1 if e >= 0 else -1) * (abs(e) + (half - abs(e)) * t)) if abs(e) < half else r
def stay(r):
    """a side tree's row. Told as a row of this very window, so its column is not moved out a second time in a wide one: the trees line the field's edge everywhere"""
    return Real(M(r)) if F.dx else r
def threshold(q, mat=None, add=.05, w=26, r0=310, r1=362):
    """worn ground in front of the side ways"""
    d = CW() + 10 - np.abs(q.c); on = (d < w + n2(q.x / 7, q.y / 7, 3) * 14) & (q.r > M(r0) + n2(q.x / 9, q.y / 9, 5) * 8) & (q.r < M(r1) - n2(q.x / 9, q.y / 9, 7) * 8); over(q, on, mat, None); q.a = np.where(on, q.a + add, q.a)
