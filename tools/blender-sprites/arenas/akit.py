"""The arenas' kit: the Keep's engine (../keep/keng.py) looking down on a battlefield, ground painted in layers, and props at the units' size.
One unit = one art pixel = one pixel of a unit's sprite, so a man is about 49 rows tall. x right, y away (the far wall's foot is y = 0), z up.
Everything is placed by a PHONE's columns and rows: -195..194, 0..667, the wall's foot on row 90, units' feet on rows 95..615, the middle on row 334.
Another window has its own rows for those (F); M() turns a phone's row into that window's, and beyond the phone's columns more() and rep() fill the sides."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "keep"))
import keng
from keng import *
import lands
from lands import ladder, mild, pine, bush, dead, tomb, rock, mushroom, shard, mount, fire, door
keng.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
ELEV = 40.0
class F: foot, mid, low, rows, half, k, dx, open, ways, gap = 90, 334, 615, 668, 195, 1.0, 0, {}, False, None          # dx: how much further out the field's sides are than a phone's
def C(c, r=334):
    """a phone's column in this window: the middle stays, what stands at the sides moves out with the field, so nobody walks through it"""
    return c if not F.dx or isinstance(r, Real) or r <= 100 or abs(c) <= 60 else math.copysign(abs(c) + F.dx * min((abs(c) - 60) / 110, 1), c)
class Real(float): pass                                                                     # a row of this very window, not a phone's
def H(z): return z * F.k                                                                    # a height on the far wall: a short window has a lower wall, whole, not a tall one cut off
def arch_(hw, sp): return sp if F.k == 1 else max(min(sp * F.k, 53 - hw), 4)
def window(w, h):
    """the field in a window w x h art pixels: what fieldTransform does, the wall's foot at world row 60, feet as low as 706"""
    s = min(w / 480, h / 720); o = (h - 720 * s) / 2; F.half, F.rows = w // 2, h; F.foot, F.mid, F.low = (int(round(o + v * s)) for v in (60, 360, 706)); F.k = min(1.0, max(.45, F.foot * .0122)); F.dx = max(0, int(round(240 * s - 195)))
def aisle(cs, gap, r0=150):
    """rows of pillars beyond the phone's columns: (column, REAL row, a number)"""
    return [(sd * (c + F.dx), Real(F.foot + r0 - 90 + j * gap), 1 + j * 7 + i * 3 + (sd > 0)) for sd in (-1, 1) for i, c in enumerate(cs) if F.half > 230 and c + F.dx < F.half + 30 for j in range(int((F.rows + 60 - F.foot - r0 + 90) / gap) + 1) if clear(c + F.dx, F.foot + r0 - 90 + j * gap)]
def clear(c, r): return not F.ways or abs(c) > 181 + F.dx + 120 or not M(300) - 26 < r < M(372) + 22   # nothing stands just outside a side way
def M(r): return F.foot + r - 90 if r <= 90 else F.foot + (r - 90) * (F.mid - F.foot) / 244 if r <= 334 else F.mid + (r - 334) * (F.low - F.mid) / 281 if r <= 615 else F.low + r - 615
def rep(xs, period=390, lo=205):
    """the same things again and again either side, as far as the window goes"""
    n = int(F.half / period) + 1; return [x + k * period for k in range(-n, n + 1) for x in xs if k == 0 or lo < abs(x + k * period) < F.half + 60]
def more(gap, dens, seed=1.0, r0=108, r1=None, c0=212, row=.62):
    """spots beyond the phone's columns, loosely gridded: (column, REAL row, a number)"""
    out = []; n = 0
    if F.half < 230: return out
    for sd in (-1, 1):
        c = c0 + F.dx
        while c < F.half + 30:
            r = F.foot + r0 - 90
            while r < (r1 or F.rows + 30): n += 1; g = lambda k: float(h1(n * 3.17 + k * 7.77 + seed)); (g(1) < dens and clear(c + g(2) * gap * .7, r + g(3) * gap * row * .7)) and out.append((round(sd * (c + g(2) * gap * .7)), Real(r + g(3) * gap * row * .7), n)); r += gap * row
            c += gap
    return out
SE, CE = math.sin(math.radians(ELEV)), math.cos(math.radians(ELEV)); PX = 1 / SE
Y = lambda r: (F.foot - (float(r) if isinstance(r, Real) else M(r))) / SE                   # the ground's y at a row
at = lambda c, r, z=0.0: np.array([C(c, r), Y(r), z], float)
def both(h, w=1.0): return (ladder(h), ladder(mild(h), 0))
def tint(h, m, s=1.0): c = np.array(rgb(h), float); g = c.mean(); return "%02x%02x%02x" % tuple(int(v) for v in np.clip((g + (c - g) * s) * np.array(m), 0, 255))
def under(h, w=(1.06, .90, .66), c=(.86, .92, 1.02), s=.86): return (ladder(tint(h, w)), ladder(tint(h, c, s), 0))     # ground: amber by a fire, its own colour gone quiet away from one
mats({"slab": under("494b51"), "graveyard": under("504d45"), "turf": under("4a5836"), "moss": under("45583a"), "mossy": under("3a5444"), "jungle": under("3a5230"), "marble": under("3c4549"), "plate": under("54504f"), "day": under("74674e", w=(1.10, .96, .76)), "night": under("42415f"),
      "tileA": under("5a5860"), "tileB": under("403e48"), "sand": under("6c583e", w=(1.08, .88, .70)), "sandst": under("76634a", w=(1.10, .94, .76)), "sandred": both("8a5238"), "obsid": under("40385c"), "basalt": under("54464a"), "ice": ("0e1926 1b2d3f 2c455c 466780 7da0b8 cfe5ee", None), "deepice": ("08121f 112438 1d3a54 315876 5c87a6 a0c6da", None),
      "mud": under("4c4c38"), "bog": ("0a120e 14231a 21382a 33543c 5a7d58 98b588", None), "fey": under("564662"), "feygrass": under("3f6468"), "amethyst": under("4a4260"), "blood": ("1a0709 330d10 4d1416 6b1d1c 8a2c26 b0483a", None), "earth": under("4c3c2e"), "track2": under("64523e"),
      "pinkcap": ("3a1030 6a1f50 a83878 d862a0 f49cc8 ffe0f0", None), "tealcap": ("0c3038 14545c 1f8488 3cb8b0 86e6d6 defff6", None), "ghostfire": ("0f5a48 1c8f70 38c89c 7cf0c4 c4ffe4 f4fffa", None), "bluefire": ("16407c 2468b8 3f9ce8 7cc8ff c0e8ff f6fdff", None), "redfire": ("5a0c10 9c1a18 d8341f f56a34 ffb070 fff0d0", None), "arcane": ("2a1460 47269a 6f48cc 9a78ee c4acff f0e8ff", None),
      "thorn": both("4a5a30"), "hides": both("7a5c40"), "ochre": both("a85a2c"), "fern": both("3c7050"), "vinewood": both("4c4030"), "brickr": both("6a4438")}, ("ghostfire", "bluefire", "redfire", "arcane", "bog"))


# ------------------------------------------------------------------ the ground: layers over one flat tone
class Q: pass
class Ground:
    def __init__(s, sc, mat, base=-.10): s.sc, s.mat, s.base, s.L = sc, mat, base, []
    def __call__(s, *fs): s.L += fs; return s
    def done(s, x=1200, r1=1000, far=60):
        def paint(R, N, P):
            q = Q(); q.c = np.floor(P[:, 0]); q.r = np.floor(F.foot - P[:, 1] * SE); q.x, q.y = q.c + .5, (F.foot - q.r - .5) / SE; q.n = len(R); q.m = np.full(q.n, MI[s.mat]); q.a = np.zeros(q.n); q.lp = np.column_stack([q.x, q.y, np.zeros(q.n)]); q.flat = np.zeros(q.n, bool)
            for f in s.L: f(q)
            return dict(mat=q.m, add=q.a, lp=q.lp)
        g = F.gap; box_ = [(-x, -1700, x, far)] if not g else [(-x, -1700, x, 0), (-x, 0, g[0], far), (g[1], 0, x, far)] if not g[2] else [(-x, -1700, x, g[2]), (-x, g[2], g[0], far), (g[1], g[2], x, far)]       # the north way has a floor of its own
        for i, (a, b, c, d) in enumerate(box_): s.sc.add(([(a, b, 0), (c, b, 0), (c, d, 0), (a, d, 0)], [(0, 1, 2), (0, 2, 3)]), s.mat, "ground", "floor", False, paint, boost=s.base)


def n2(x, y, seed=0.0): return vnoise(x, y, seed) * .65 + vnoise(x * 2.3 + 9.1, y * 2.3 + 3.7, seed + 5) * .35
def blotch(size, at_, add, seed=1.0, mat=None, sy=1.0, where=None):
    """broad patches a step lighter or darker (or of something else)"""
    def f(q):
        v = n2(q.x / size, q.y / (size * sy), seed); on = v > at_
        if where: on &= where(q)
        q.a = np.where(on, q.a + add, q.a)
        if mat: q.m = np.where(on, MI[mat], q.m)
    return f
def speck(p, add, w=2, seed=1.0):
    def f(q): q.a = np.where(h1(np.floor(q.c / w) * 3.13 + np.floor(q.r / 2) * 7.71 + seed) < p, q.a + add, q.a)
    return f
def art(arts, gx, gy, dens, seed, pal, where=None):
    """little pictures strewn on a loose grid. pal: char -> (material or None, how much lighter)"""
    H = max(len(a) for a in arts); W = max(len(w) for a in arts for w in a); keys = list(pal); T = np.zeros((len(arts), H, W), int)
    for i, a in enumerate(arts):
        for j, w in enumerate(a):
            for k, ch in enumerate(w):
                if ch in pal: T[i, j, k] = keys.index(ch) + 1
    def f(q):
        j = np.floor(q.r / gy); i = np.floor((q.c + np.mod(j, 2) * gx / 2) / gx); g = lambda k: h1(i * 3.17 + j * 11.3 + k * 5.7 + seed)
        lx = q.c + np.mod(j, 2) * gx / 2 - i * gx - np.floor(g(1) * max(gx - W, 1)); ly = q.r - j * gy - np.floor(g(2) * max(gy - H, 1)); n = np.floor(g(3) * len(arts)).astype(int); on = (g(4) < dens) & (lx >= 0) & (lx < W) & (ly >= 0) & (ly < H)
        if where: on &= where(q)
        t = np.zeros(q.n, int); t[on] = T[n[on], ly[on].astype(int), lx[on].astype(int)]
        for k, ch in enumerate(keys):
            m, a = pal[ch]; o = t == k + 1; q.a = np.where(o, q.a + a, q.a)
            if m: q.m = np.where(o, MI[m], q.m)
    return f
TUFT = [["..x...", "x.x.x.", ".xxx..", "..o..."], [".x..x.", ".x.x..", "..xx..", "..oo.."], ["x...", ".x.x", ".xx.", ".oo."]]
PEBB = [[".xx.", "xxmo", ".oo."], [".x.", "xmo", ".o."], [".xxx.", "xxmmo", "xmmoo", ".ooo."]]
def tufts(d=.6, seed=1.0, gx=22, gy=13, hi=.18, where=None, mat=None): return art(TUFT, gx, gy, d, seed, {"x": (mat, hi), "o": (mat, -.14)}, where)
def pebbles(d=.3, seed=2.0, gx=34, gy=22, mat=None, where=None): return art(PEBB, gx, gy, d, seed, {"x": (mat, .17), "m": (mat, .05), "o": (mat, -.20)}, where)
def slabs(ch, bw, seed=1.0, rough=.09, bevel=.08, merge=.62, crack=.22, joint="mortar", mats_=None, y0=0.0):
    """dressed flags in courses; each takes the light in one flat tone"""
    def f(q):
        v = q.y - y0; row = np.floor(v / ch); jit = h1(row * 7.3 + seed) * bw; k = np.floor((q.x + jit) / bw); lx = q.x + jit - k * bw; mg = h1(np.floor(k / 2) * 5.3 + row * 11.1 + seed) > merge
        lx = np.where(mg, lx + np.mod(k, 2) * bw, lx); ww = np.where(mg, 2 * bw, bw); kk = np.where(mg, np.floor(k / 2) * 2 + .5, k); lz = v - row * ch; i = kk * 13.7 + row * 31.3 + seed; t = h1(i)
        q.a = q.a + np.where(t < .28, -rough, np.where(t > .78, rough, 0)); q.a = np.where(lz > ch - PX * 1.01, q.a + bevel, np.where((lx >= 1) & (lx < 2), q.a + bevel * .7, np.where(lz < 2.02 * PX, q.a - bevel, q.a)))
        s = h1(i * 1.9 + 3); line = np.abs(lx - ww * (.25 + .5 * s) - (vnoise(v / 7, i * 0 + 3, 7) - .5) * 26 - (lz - ch / 2) * (s - .5)) < .75; q.a = np.where(line & (h1(i * 2.7 + 1) < crack) & (lz > ch * .25 * h1(i * 4.1)), q.a - .20, q.a)
        n = h1(i * 3.3 + 2); cut = (n < .30) & (np.where(n < .15, lx, ww - lx) + np.where(h1(i * 6.1) < .5, lz, ch - lz) * SE < 2 + 16 * n); jt = (lx < 1) | (lz < PX * 1.01) | cut; q.a = np.where(jt, q.a * .4, q.a); q.m = np.where(jt, MI[joint], q.m if mats_ is None else np.array([MI[z] for z in mats_])[np.floor(h1(i * 1.3 + 9) * len(mats_)).astype(int)])
        q.lp = np.column_stack([q.x - lx + ww / 2, (row + .5) * ch + y0, np.zeros(q.n)]); q.id = i; q.lx, q.lz, q.ww = lx, lz, ww
    return f
def crazy(sx, sy, seed=1.0, rough=.09, joint="mortar", w=1.6, bevel=.08, jit=.8, lit=True):
    """stones of no shape fitted together: rough ground, ice, the floor of a cave"""
    def f(q):
        i, j = np.floor(q.x / sx), np.floor(q.y / sy); D = []
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): u, v = i + a, j + b; cx, cy = (u + .5 + (h1(u * 3.1 + v * 7.7 + seed) - .5) * jit) * sx, (v + .5 + (h1(u * 5.3 + v * 1.9 + seed + 3) - .5) * jit) * sy; D.append((np.hypot(q.x - cx, q.y - cy), cx, cy, u * 13.7 + v * 31.3))
        d = np.array([z[0] for z in D]); o = np.argsort(d, axis=0); g = lambda n, k: np.array([z[n] for z in D])[o[k], np.arange(q.n)]; e = (g(0, 1) - g(0, 0)) / 2; t = h1(g(3, 0) + seed); q.a = q.a + np.where(t < .3, -rough, np.where(t > .76, rough, 0))
        up = (g(2, 1) > g(2, 0)) | (g(1, 1) < g(1, 0)); q.a = np.where((e < w + 1.3) & (e >= w), q.a + np.where(up, bevel, -bevel), q.a); jt = e < w; q.m = np.where(jt, MI[joint], q.m); q.a = np.where(jt, q.a * .3, q.a); q.e = e
        if lit: q.lp = np.column_stack([g(1, 0), g(2, 0), np.zeros(q.n)])
    return f
def soft(w=.07):
    """the edge between two tones broken up, for ground that is not in slabs"""
    def f(q): q.a = q.a + (bay(q.c, q.r) - .5) * w
    return f
def aura(spots, mat, rad=30, where=None):
    """the colour a cold fire lends the ground round it: spots (column, row)"""
    def f(q):
        d = np.min([np.hypot(q.c - C(c, r), (q.r - (float(r) if isinstance(r, Real) else M(r))) * 1.5) for c, r in spots], axis=0) / rad; on = d < .62 + bay(q.c, q.r) * .4
        if where: on &= where(q)
        q.m = np.where(on, MI[mat], q.m)
    return f
def rifts(sx, sy, add, seed=1.0, w=.8, keep=.42, shift=.05):
    """long straight splits, as ice has them"""
    g = crazy(sx, sy, seed, shift, w=-9, bevel=0, lit=False)
    def f(q): m = q.m.copy(); g(q); q.m = m; on = (q.e < w) & (n2(q.x / 30, q.y / 30, seed + 4) > keep); q.a = np.where(on, q.a + add, q.a); q.a = np.where((q.e < w + 1.2) & ~on & (n2(q.x / 30, q.y / 30, seed + 4) > keep + .12), q.a - .10, q.a)
    return f
def cracks(size, w, add, seed=1.0, mat=None, where=None):
    def f(q):
        v = np.abs(n2(q.x / size, q.y / size, seed) - .5); on = v < w
        if where: on &= where(q)
        q.a = np.where(on, q.a + add, q.a)
        if mat: q.m = np.where(on, MI[mat], q.m)
    return f
def trail(pts, w, mat, add=.0, edge=-.12, seed=3.0):
    A = lands.road([(a, Y(b)) for a, b in pts], 20)
    def f(q):
        d = np.min(np.hypot(q.x[:, None] - A[None, :, 0], q.y[:, None] - A[None, :, 1]), axis=1) + (n2(q.x / 9, q.y / 9, seed) - .5) * w * .9; m0 = q.m; q.m = np.where(d < w, MI[mat], q.m); q.a = np.where(d < w, q.a * .5 + add, np.where((d < w + 4) & (m0 != MI[mat]), q.a + edge, q.a))
    return f
def pool(c, r, a, b, mat, seed=1.0, rim=-.18, hi=1.0, deep=1.6):
    """standing water (or worse): a, b its half width and half height in pixels"""
    c = C(c, r)
    def f(q):
        v = 1 - np.hypot((q.c - c) / a, (q.r - (float(r) if isinstance(r, Real) else M(r))) / b) + (n2(q.x / 13, q.y / 13, seed) - .5) * .5; k = v * min(a, b); on = k > 0; rp = vnoise(q.x / 11, q.r / 1.7, seed + 9); q.a = np.where((k > -3) & ~on, q.a + rim, q.a); q.m = np.where(on, MI[mat], q.m)
        q.a = np.where(on, tone(np.where(k < 1.4, 3.2 * hi, np.where(rp > .74, 3.0 * hi, np.where(rp < .34, deep - .8, deep)))), q.a); q.lp = np.where(on[:, None], q.lp, q.lp)
    return f
def ell(fn):
    """a pattern round the middle of the field: fn(q, d, a) with d its distance and a its angle, on the ground"""
    def f(q): dx, dy = q.x, q.y - Y(334); fn(q, np.hypot(dx, dy), np.arctan2(dy, dx))
    return f
def over(q, on, mat=None, add=None, keep=.5):
    if mat: q.m = np.where(on, MI[mat], q.m)
    if add is not None: q.a = np.where(on, q.a * keep + add, q.a)
def shade(sides=.10, foot=.10, wall=.16):
    """darker towards the edges, in a broken line, and under the far wall"""
    def f(q):
        b = bay(q.c, q.r); e = F.half - 75; s = np.clip((np.abs(q.c) - e) / 90, 0, 1); d = np.clip((q.r - F.rows + 108) / 110, 0, 1); q.a = q.a - np.where(s + b * .55 > .78, sides, 0) - np.where(d + b * .5 > .85, foot, 0) - np.where((q.r < F.foot + 3 + b * 5) & (not F.gap or (q.x < F.gap[0]) | (q.x > F.gap[1])), wall, 0)
    return f


# ------------------------------------------------------------------ walls and things to stand about
def wall(sc, holes=(), ch=13, bw=25, seed=5, mat="stone", x=None, z1=150, trim=6, rough=1.0, tmat=None, paint=None): x = x or F.half + 36; holes = [(a, b, H(c), arch_(b, d)) for a, b, c, d in holes]; wall_with(sc, 0, -x, x, 0, z1, holes, paint or bricks(ch, bw, seed=seed, mat=mat, rough=rough, ce=CE), trim=trim, step=2.0, mat=mat, tmat=tmat)
def back(sc, x0, x1, z0, z1, mat="hole", y=12, paint=None, cast=False): sc.add(([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)]), mat, "deep", f"bk{x0}{z0}", False, paint, cast=cast)
def bars(sc, cx, hw, top, n=5, y=3, cross=(24, 46)):
    top = arch_(hw, top - hw) + hw; cross = [H(z) for z in cross]
    for i in range(n): x = cx - hw + (i + .5) * 2 * hw / n; h = top - hw + math.sqrt(max(hw * hw - (x - cx) ** 2, 0)); sc.add(tube([(x, y, 0), (x, y, h)], 1.5, 6, bend=False), "iron", f"bars{cx}", "b", False, ink=True, boost=.05, line=.4)
    for z in cross: sc.add(box(cx - hw, cx + hw, y - 1.4, y + 1.4, z - 1.3, z + 1.3), "iron", f"bars{cx}", "h", False, ink=True, boost=.03, line=.4)
def bowl(sc, p, s=1.0, fuel="flame", lit=1.0, r=60, warm=True, tag="", ph=0):
    """a brazier on three legs; fuel = the colour of its fire"""
    x, y, z = p; k = dict(grp=f"braz{x:.0f}{y:.0f}{tag}", ink=True); jx, jh = ((0, 1.0), (.8, 1.16), (-.7, .9), (.3, 1.1))[(PH[0] + ph) % 4]
    for a in (90, 210, 330): c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); sc.add(tube([(x + 7.4 * s * c, y + 7.4 * s * q, z), (x + 2 * s * c, y + 2 * s * q, z + 12 * s), (x + 6.4 * s * c, y + 6.4 * s * q, z + 22 * s)], 1.1 * s, 7), "black", name=f"leg{a}", boost=.18, line=.5, **k)
    sc.add(lathe(x, y, z + 17 * s, [(2, 0), (7.4 * s, 2.6 * s), (9.4 * s, 8 * s), (8.4 * s, 8.1 * s), (7.6 * s, 6 * s), (.1, 5.6 * s)], 18), "black", name="bowl", boost=.16, cast=False, **k); H = 17 * s * jh; z0 = z + 24 * s
    for n, (dx, q) in enumerate(((0, 1.0), (-4.2 * s, .62), (4.4 * s, .7))): sc.add(tube([(x + dx, y - n * .8, z0 - 1), (x + dx - .8 - jx, y - n * .8, z0 + H * q * .42), (x + dx + .6 + jx * 2.6, y - n * .8, z0 + H * q)], lambda t, q=q: 4.6 * s * q * (1 - t) ** .75 * (1 + .5 * math.sin(math.pi * min(t * 1.7, 1))) + .25, 10), fuel, name="flame", smooth=True, cast=False, paint=lambda R, N, P, dx=dx, q=q: dict(add=np.clip(.40 - np.hypot(R[:, 0] - x - dx, (R[:, 2] - z0 - H * q * .22) * .48) * .13 / s, -.5, .34)), **k)
    if lit: sc.lamp((x, y - 8, z0 + 10), lit, r, warm, False)
def wtorch(sc, x, z=66, lit=1.0, r=62, ph=0, s=1.25): z = H(z); s = s if F.k == 1 else 1.0; torch(sc, x, 0, z, PH[0] + ph, s, 0); sc.lamp((x, -26, z), lit, r, True, False)
def bone1(sc, c, r, a, s=1.0, grp=None):
    p = at(c, r, 1.6 * s); u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]) * 6.5 * s; g = grp or f"bone{c:.0f}_{float(r):.0f}"; v = np.array([-u[1], u[0], 0]) / (6.5 * s) * 1.7 * s; sc.add(tube([p - u, p + u], 1.15 * s, 7, bend=False), "bone", g, "sh", ink=True, boost=-.14)
    for q in (-1, 1):
        for w in (-1, 1): sc.add(ball(*(p + u * q + v * w), 1.9 * s, 1.9 * s, 1.7 * s, U=8, Vn=6), "bone", g, "kn", ink=True, boost=-.14, line=9)
def skull1(sc, c, r, s=1.1, turn=0, z=0.0, grp=None):
    g0 = ball(0, 0, 5, 5.2, 5.0, 4.8); f = lambda R, N, P: dict(mat=np.where((np.hypot(np.abs(R[:, 0]) - 2.1, R[:, 2] - 4.4) < 1.45) | ((np.abs(R[:, 0]) < .7) & (np.abs(R[:, 2] - 2.0) < .9)), MI["hole"], MI["bone"])); p = at(c, r, z); R_ = rot("z", turn) @ rot("x", -12); g = grp or f"skull{c:.0f}_{float(r):.0f}"
    sc.add(move(g0, *p, R=R_, s=s), "bone", g, "sk", True, f, g0[0], ink=True, boost=-.12); g1 = box(-2.8, 2.8, -4.4, 0, -.2, 2.4); sc.add(move(g1, *p, R=R_, s=s), "bone", g, "jaw", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 20), 2) == 0, -.3, 0)), g1[0], ink=True, boost=-.12)
def boulder(sc, c, r, w, sd, mat="stone", h=.8, z=0.0, boost=0.0, grp=None):
    g = ball(0, 0, 0, w * 1.25, w, w * h, 1.1, 9, 5); V = np.array(g[0]); V = V * (1 + (h1(np.arange(len(V)) * 1.7 + sd) - .5)[:, None] * .30); sc.add(move((V, g[1]), *at(c, r, z + w * h * .35), R=rot("z", sd * 50)), mat, grp or f"bd{c:.0f}_{float(r):.0f}_{sd}", "b", False, lambda R, N, P: dict(add=np.where(h1(np.floor(P[:, 0] / 3) * 3.1 + np.floor(P[:, 2] / 3) * 7.7 + sd) > .88, -.12, 0)), ink=True, boost=boost, line=.6)
def rubble(sc, c, r, n, sd, mat="stone", w=4.5, spread=16):
    for i in range(n): u, v, t = (float(h1(sd * 3.1 + i * 7.7 + k * 2.3)) for k in range(3)); boulder(sc, c + (u - .5) * 2 * spread, r + (v - .5) * spread, w * (.5 + t * .8), sd + i, mat)
def links(sc, a, b, r=3.2, w=1.1, mat="iron", grp="chain", boost=-.02, sag=0):
    """a chain lying on the ground or hanging"""
    a, b = v3(a), v3(b); L = np.linalg.norm(b - a); n = max(3, int(L / (r * 1.75))); u = (b - a) / L; ang = math.degrees(math.atan2(u[1], u[0])); flat = abs(u[2]) < .5
    for i in range(n):
        p = a + (b - a) * (i + .5) / n; p[2] -= sag * 4 * (i + .5) / n * (1 - (i + .5) / n)
        if flat: g = ring((0, 0, 0), r, w, "z" if i % 2 else "y", 10); V = np.array(g[0]) * [1.35, 1, 1]; sc.add(move((V, g[1]), *p, R=rot("z", ang)), mat, grp, f"l{i % 2}", ink=True, boost=boost, line=.5)
        else: g = ring((0, 0, 0), r, w, "y" if i % 2 else "x", 10); V = np.array(g[0]) * [1, 1, 1.35]; sc.add(move((V, g[1]), *p), mat, grp, f"l{i % 2}", ink=True, boost=boost, line=.5)
def post(sc, c, r, w, h, mat="stone", ch=11, seed=3, cap=True, broken=False, name=None, d=None, z0=0):
    """a square pier"""
    x, y = C(c, r), Y(r); d = d or w; g = name or f"post{c:.0f}_{float(r):.0f}"; sc.add(box(x - w, x + w, y - d, y + d, z0, z0 + h), mat, g, "p", False, bricks(ch, w * 2 + 2, seed=seed, mat=mat, ce=CE), ink=True)
    if cap and not broken: sc.add(box(x - w - 2, x + w + 2, y - d - 2, y + d + 2, z0 + h, z0 + h + 5), mat, g, "cap", False, ink=True, boost=.08, line=.6)
    sc.add(box(x - w - 2, x + w + 2, y - d - 2, y + d + 2, z0, z0 + 6), mat, g, "ft", False, ink=True, boost=.05, line=.6)
def column(sc, c, r, w, h, mat="stone", seed=3, broken=False, z0=0, flute=True):
    x, y = C(c, r), Y(r); g = f"col{c:.0f}_{float(r):.0f}"; G_, R = drum(x, y, w, z0, z0 + h, 24); fl = drum_lit(16, 200, seed, x, y, w, mat=mat, rough=.6)
    def fn(R, N, P): d = fl(R, N, P); a = np.arctan2(P[:, 1] - y, P[:, 0] - x); d["add"] = d["add"] + (np.where(np.mod(a * 8 / math.pi, 1) < .3, -.12, 0) if flute else 0); return d
    sc.add(G_, mat, g, "sh", True, fn, R, ink=True); sc.add(box(x - w - 3, x + w + 3, y - w - 3, y + w + 3, z0, z0 + 5), mat, g, "ft", False, ink=True, boost=.06, line=.6); sc.add(lathe(x, y, z0 + 5, [(w + 2.4, 0), (w + 2.4, 2.4), (w, 3.6)], 24), mat, g, "torus", True, ink=True, boost=.06, line=.6)
    if broken:
        for i in range(8): a = 2 * math.pi * i / 8; q = 2 + 9 * float(h1(i * 3.7 + seed)); sc.add(move(box(-w * .36, w * .36, -w * .3, w * .3, 0, q), x + w * .68 * math.cos(a), y + w * .68 * math.sin(a), z0 + h, R=rot("z", math.degrees(a) + 90)), mat, g, f"br{i % 3}", False, ink=True, line=.4, boost=.02)
def trunk(sc, c, r, w, h, seed=1, mat="bark", roots=6, reach=2.6, lean=0.0, boost=0.0, hollow=None):
    """the foot of a great tree"""
    p = at(c, r); g = f"trunk{c}{float(r):.0f}"; skin = lambda R, N, P: dict(add=np.where(np.sin((P[:, 0] - p[0]) * .75 + np.sin(P[:, 2] * .11 + seed) * 2.2) > .55, .09, np.where(np.sin((P[:, 0] - p[0]) * .75 + np.sin(P[:, 2] * .11 + seed) * 2.2) < -.62, -.12, 0)))
    if hollow:                                                                              # the front cut open: (half width, where the curve starts)
        rs = [(-2, 1.35, 1.1), (h * .10, 1.05, .9), (h * .3, .86, .8), (h * .7, .82, .76), (h, .95, .8)]; zs = np.arange(-2, h, 2.0); V, Fc = loft([(z, w * np.interp(z, [q[0] for q in rs], [q[1] for q in rs]), w * np.interp(z, [q[0] for q in rs], [q[2] for q in rs]), *p[:2], 2) for z in zs], 110); V = np.array(V); mid = V[np.array([f[:3] for f in Fc])].mean(axis=1); hw, sp = hollow; cut = (mid[:, 1] < p[1]) & (np.abs(mid[:, 0] - p[0]) < hw) & ((mid[:, 2] < sp) | (np.hypot(mid[:, 0] - p[0], mid[:, 2] - sp) < hw)); sc.add(([tuple(v) for v in V], [f for f, c_ in zip(Fc, cut) if not c_]), mat, g, "t", True, skin, ink=True, boost=boost)
    else: sc.add(loft([(-2, w * 1.35, w * 1.1, *p[:2], 2), (h * .10, w * 1.05, w * .9, *p[:2], 2), (h * .3, w * .86, w * .8, p[0] + lean * .3, p[1], 2), (h * .7, w * .82, w * .76, p[0] + lean * .7, p[1], 2), (h, w * .95, w * .8, p[0] + lean, p[1], 2)], 26), mat, g, "t", True, skin, ink=True, boost=boost)
    for i in [i for i in range(roots) if not hollow or abs(-165 + 150 * (i + .5) / roots + 90) > 50]: a = math.radians(-165 + 150 * (i + .5) / roots + (float(h1(i * 3.3 + seed)) - .5) * 16); q = np.array([math.cos(a), math.sin(a), 0]); L = w * reach * (.75 + .5 * float(h1(i * 5.1 + seed))); side = np.array([-q[1], q[0], 0]) * (float(h1(i * 2.9 + seed)) - .5) * L * .5; sc.add(tube([p + q * w * .5 + [0, 0, w * .75], p + q * w * 1.25 + [0, 0, w * .32], p + q * L * .7 + side + [0, 0, w * .12], p + q * L + side * 1.6 + [0, 0, -1.5]], lambda t: w * (.36 - .30 * t), 9), mat, g, f"r{i}", True, ink=True, boost=boost + .02, line=.8)
def stakes(sc, c0, c1, r, h, seed=1, mat="wood", w=4.6, gap=9.6, grp="stakes"):
    c = c0; i = 0
    while c < c1: q = float(h1(i * 3.7 + seed)); sc.add(move(loft([(0, w, w, 0, 0, 2), (h * (.80 + q * .18), w * .92, w * .92, 0, 0, 2), (h * (.80 + q * .18) + w * 2.4, .2, .2, 0, 0, 2)], 9), c, Y(r) + (q - .5) * 3, 0, R=rot("y", (q - .5) * 7)), mat, grp, f"s{i % 3}", False, lambda R, N, P, i=i: dict(add=np.where(h1(np.floor(P[:, 0] / 2) * 3.1 + np.floor(P[:, 2] / 9) * 7.7 + i) > .8, -.12, 0) + (float(h1(i * 5.1)) - .5) * .12), ink=True, line=.3); c += gap; i += 1
def sky(sc, low=95, moon=None, cloud=1.0, mat="sky", crag="crag", hill=(74, 60)):
    """the night behind an open edge: painted by the window's own columns, and rows counted up from the wall's foot"""
    y = 420; z = lambda row: (sc.R0 - row - y * sc.se) / sc.ce; o = F.foot - 90
    def fn(R, N, P):
        c, r = np.floor(P[:, 0]), np.floor(sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce)) - o; b = bay(c, r); cl = n2(c / 34, r / 8, 3) * cloud; v = 1.0 + np.clip(r / 95, -1, 1) * 1.5 + np.where(cl > .58, (cl - .58) * 6, 0); m = np.full(len(c), MI[mat]); a = tone(np.floor(v + b)); star = (h1(c * 5.31 + r * 9.77) > .994) & (r < 60); a = np.where(star, tone(np.full(len(c), 5.0)), a)
        for k, row in enumerate(hill): e = row - 13 * (vnoise(c / 27, c * 0, 3 + k * 5) + .35 * vnoise(c / 6, c * 0, 9 + k)) + 8 * k; on = r >= e; m = np.where(on, MI[crag], m); a = np.where(on, tone(np.where(r < e + 1.3, 3.0 - k * .5, 2.2 - k * .8)), a)
        if moon: d = np.hypot(c - moon[0], r - moon[1]); on = d <= moon[2]; cr = np.minimum(np.hypot(c - moon[0] + 3, r - moon[1] - 3), np.hypot(c - moon[0] - 5, r - moon[1] + 4) + 1.2) < 3; m = np.where(on, MI["moon"], m); a = np.where(on, tone(np.where(cr, 2, np.where(c - moon[0] + r - moon[1] < moon[2] * .8, 4, 3))), a)
        return dict(mat=m, add=a)
    w = F.half + 60; sc.add(([(-w, y, z(-400)), (w, y, z(-400)), (w, y, z(F.foot + 30)), (-w, y, z(F.foot + 30))], [(0, 1, 2), (0, 2, 3)]), mat, "sky", "sky", False, fn, cast=False)
def grove(sc, xs, r, fn): [fn(x + (float(h1(i * 3.1 + r)) - .5) * 9, r + (float(h1(i * 7.3 + r)) - .5) * 9, i) for i, x in enumerate(xs)]
def spread(gap): n = int((F.half + 40) / gap); return [i * gap for i in range(-n, n + 1)]
def crystal(sc, c, r, s, sd, mat="shard", z=0.0, lit=.0, rad=40):
    p = at(c, r, z)
    for i, (x, h, w, t, y) in enumerate(((0, 40, 6.6, 3, 0), (-9, 26, 5.0, -20, -2), (10, 29, 5.2, 22, -1), (-3, 15, 4.0, -34, -6), (6, 13, 3.6, 30, -7))): sc.add(move(loft([(-1, w * .72, w * .72, 0, 0, 2), (h * .66, w, w, 0, 0, 2), (h, .3, .3, 0, 0, 2)], 6), p[0] + x * s, p[1] + y * s, p[2], R=rot("y", t + (float(h1(sd + i)) - .5) * 12) @ rot("z", 18 + i * 25), s=s), mat, f"cr{c:.0f}_{float(r):.0f}", f"s{i}", False, ink=True, boost=.02, line=.5)
    if lit: sc.lamp((p[0], p[1] - 12, p[2] + 22 * s), lit, rad, False, False)
def toad(sc, c, r, s, sd, mat="red", glow=0.0, lean=0.0, rad=40):
    """a mushroom, big or small"""
    p = at(c, r); g = f"toad{c:.0f}_{float(r):.0f}"; sc.add(tube([p, p + [lean * 4 * s, 0, 9 * s], p + [lean * 6 * s, 0, 17 * s]], lambda t: (2.9 - 1.0 * t) * s, 10), "bone", g, "stem", True, lambda R, N, P: dict(add=np.where(np.mod(np.floor(P[:, 0]), 3) == 0, -.08, 0)), ink=True, boost=-.05); x, y, z = p + [lean * 6 * s, 0, 15 * s]
    spots = [(math.cos(a) * q, math.sin(a) * q, w) for a, q, w in ((.6, .35, .17), (2.0, .55, .13), (3.4, .45, .19), (4.5, .55, .15), (5.4, .65, .12), (4.0, .05, .14))]
    def cap(R, N, P): u, v = (P[:, 0] - x) / (11 * s), (P[:, 1] - y) / (11 * s); d = np.min([np.hypot(u - a, v - b) - w for a, b, w in spots], axis=0); return dict(mat=np.where(d < 0, MI["bone"], MI[mat]), add=np.where(d < 0, .06, 0))
    sc.add(lathe(x, y, z, [(7 * s, -.6 * s), (11 * s, 0), (10.6 * s, 3.4 * s), (7.6 * s, 7.6 * s), (3.4 * s, 9.6 * s), (.1, 10 * s)], 22), mat, g, "cap", True, cap, ink=True, boost=.02)
    if glow: sc.lamp((x, y - 10 * s, z - 4), glow, rad, False, False)
def gravestone(sc, c, r, s, sd, cross=None): tomb(sc, at(c, r), s, sd, cross)
def fence(sc, c0, c1, r, h=34, gap=9, grp="fence", mat="iron"):
    c = c0; i = 0
    while c <= c1: b = 0 if h1(i * 3.3 + c0) > .12 else 12; sc.add(tube([(c, Y(r), 0), (c + b * .3, Y(r), h - b)], 1.1, 6, bend=False), mat, grp, "u", False, ink=True, boost=.02, line=.3); sc.add(lathe(c + b * .3, Y(r), h - b, [(2.2, 0), (.1, 6)], 6), mat, grp, "sp", False, ink=True, boost=.08, line=.3); c += gap; i += 1
    for z in (8, h - 7): sc.add(box(c0 - 2, c1 + 2, Y(r) - .9, Y(r) + .9, z, z + 2), mat, grp, f"rl{z}", False, ink=True, boost=.04, line=.4)
def candles(sc, c, r, hs, fuel="flame", lit=.45, rad=26, warm=True):
    for i, h in enumerate(hs):
        x, y = C(c, r) + (i - (len(hs) - 1) / 2) * 6.4, Y(r) + (i % 2) * 5; k = dict(grp=f"cd{c:.0f}_{float(r):.0f}_{i}", ink=True); jx, jh = ((0, 1.0), (.8, 1.16), (-.7, .9), (.3, 1.1))[(PH[0] + i) % 4]; sc.add(lathe(x, y, 0, [(3.4, 0), (2.4, 1), (2.2, h), (.2, h + .2)], 10), "bone", name="wax", boost=-.06, **k); sc.add(ball(x + jx * .8, y, h + 4.0 * jh, 1.7, 1.7, 3.6 * jh, U=8, Vn=6), fuel, name="flame", cast=False, paint=lambda R, N, P, h=h: dict(add=np.clip(.36 - np.abs(R[:, 2] - h - 3) * .10, -.3, .33)), **k)
    if lit: sc.lamp((C(c, r), Y(r) - 10, 16), lit, rad, warm, False)
def gear(sc, x, y, z, r, teeth, mat, grp, turn=0.0, th=5.0, boost=.04, up=None):
    P_ = []
    for i in range(teeth):
        for u, q in ((-.27, r), (-.18, r * 1.17), (.18, r * 1.17), (.27, r)): a = 2 * math.pi * (i + u) / teeth + turn; P_.append((q * math.cos(a), q * math.sin(a)))
    g = slab(P_, th); sc.add(move(g, x, y, z), mat, grp, "gear", False, lambda R, N, P: (lambda d: dict(mat=np.where((d > r * .42) & (d < r * .74) & (np.abs(np.mod(np.arctan2(R[:, 2], R[:, 0]) / (math.pi / 3), 1) - .5) < .33), MI["hole"], MI[mat]), add=np.where(np.abs(d - r * .86) < .8, -.18, np.where(d < r * .2, .14, 0)) + worn(r)(R, N, P)["add"]))(np.hypot(R[:, 0], R[:, 2])), g[0], ink=True, boost=boost)
    g = ball(0, 0, 0, r * .2, 3.4, r * .2, U=12, Vn=8); sc.add(move(g, x, y - th / 2, z), "iron", grp, "hub", True, None, g[0], ink=True, boost=.12)
def key(sc, amb=.20, i=.44, d=(-.55, -.42, .72)): sc.amb, sc.key_i, sc.key = amb, i, unit(d); sc.R0 = F.foot; sc.FAR = 2600


def run(ALL):
    """-- <arena> k/of [~flame phase]  (arena.sh runs twelve of these for one picture)"""
    A = sys.argv[sys.argv.index("--") + 1:]; n = A[0]; q = [a for a in A if a[0] == "@"]
    if q: window(*map(int, q[0][1:].split("x")))
    bands(lambda sc, ph=0: ALL[n](sc), F.half * 2, F.rows, -F.half, n + (q[0].replace("@", "_") if q else ""), ELEV)
