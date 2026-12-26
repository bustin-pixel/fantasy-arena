"""The Black Keep screens' engine: the forge's (../forge/feng.py) plus night sky, banners, books, torches, towers.
Scenes are rendered in bands so several Blenders can share one picture (keep.sh)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "forge"))
import feng, eng
from feng import *
from forges import arch, embers, pile, sword
from rooms import candle, skull, bottle, books, lantern, stack, item_in
import rooms, goods
OUT = os.path.join(HERE, "out"); PH = [0]


def mats(new, glow=()):
    eng.M.update(new); eng.NAMES[:] = list(eng.M); eng.MI.update({n: i for i, n in enumerate(eng.NAMES)})
    eng.COLS = np.zeros((len(eng.NAMES), 2, 6, 3), np.uint8)
    for n, (w, c) in eng.M.items():
        eng.COLS[MI[n], 0] = [rgb(q) for q in w.split()]; eng.COLS[MI[n], 1] = [rgb(q) for q in (c or w).split()]
    eng.SELF = tuple(eng.SELF) + tuple(glow)


def ladder(h, warm=1.0):
    """six steps, dark to light, round one colour"""
    c = np.array(rgb(h), float); out = []
    for k, m in ((.24, (10, 9, 14)), (.52, (10, 9, 14)), (.80, (10, 9, 14)), (1.0, None), (1.32, None), (1.74, None)):
        q = c * k if m is None else c * k + np.array(m) * (1 - k)
        if k > 1: q = q + (np.array([18, 12, 2]) if warm else np.array([4, 9, 18])) * (k - 1) * 1.4
        out.append("%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in q))
    return " ".join(out)


def cool(h):
    c = np.array(rgb(h), float); g = c.mean(); return "%02x%02x%02x" % tuple(int(v) for v in np.clip((c * .62 + g * .38) * np.array([.78, .86, 1.04]), 0, 255))


mats({
    "sky":    ("05060b 080a12 0c101c 121829 1a2339 25314b", None),
    "moon":   ("3a4258 8b90a0 c9c7bd e8e2cf f6f1de fffdf0", None),
    "crag":   ("06070c 090b12 0d1019 121623 181e2f 20283d", None),
    "navy":   ("0a0d18 121a30 1d2c50 2c4474 47669a 7896c0", "090c16 101829 1a2744 273b62 3d577f 6480a4"),
    "scarlet": ("1c0709 430f12 7a191b a92a22 cc4830 e67a50", "150812 2f101c 531a29 772635 9a3f47 b96767"),
    "soul":   ("130a26 2a1757 4f3398 8059d6 b592ff eadcff", None),
    "lead":   ("0c0b10 17171e 25262f 383a45 52555f 777a80", "0b0b11 14161f 212531 323848 495163 697489"),
}, ("sky", "moon", "crag", "soul"))

BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
bay = lambda c, r: BAY[np.mod(np.floor(r).astype(int), 4), np.mod(np.floor(c).astype(int), 4)]
tone = lambda t: (np.clip(t, 0, 5) - 3) / 6.0                                              # for a self-lit material: which of its six steps


def vnoise(x, y, seed=0.0):
    i, j = np.floor(x), np.floor(y); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); h = lambda a, b: h1(a * 3.17 + b * 7.31 + seed)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def night(sc, y=330, moon=(-32, 46, 8.5), hills=((78, 9, 1.0), (92, 7, 2.0)), x0=-420, x1=420):
    """the sky, painted on a board far behind: rows and columns are the picture's own"""
    z = lambda row: (sc.R0 - row - y * sc.se) / sc.ce
    def fn(R, N, P):
        c, r = np.floor(P[:, 0]), np.floor(sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce)); d = np.hypot(c - moon[0], r - moon[1]); b = bay(c, r)
        cl = vnoise(c / 26.0, r / 7.0, 3) * .6 + vnoise(c / 11.0, r / 3.6, 8) * .4; band = np.clip(1 - np.abs(r - 52) / 34, 0, 1)
        v = .9 + r / 95.0 * 2.0 + np.clip(1 - d / 46, 0, 1) ** 1.6 * 2.3 + np.where(cl > .56, (cl - .56) * 7 * band, 0) - np.where(cl < .36, .5 * band, 0)
        t = np.floor(v + b); m = np.full(len(c), MI["sky"]); a = tone(t)
        star = (h1(c * 5.31 + r * 9.77) > .9935) & (r < 74) & (d > 20); a = np.where(star, tone(np.full(len(c), 5.0)), a)
        for row, amp, sd in hills:
            edge = row - amp * (vnoise(c / 23.0, c * 0, sd) * 1.5 + vnoise(c / 7.0, c * 0, sd + 5) * .5 + vnoise(c / 2.6, c * 0, sd + 9) * .22 - .8); on = r >= edge
            m = np.where(on, MI["crag"], m); a = np.where(on, tone(np.where(r < edge + 1.2, 3.4 - sd * .6, 2.6 - sd * .7) + np.where(b > .8, .6, 0)), a)
        on = d <= moon[2]; sh = (c - moon[0] - 2.4) ** 2 + (r - moon[1] - 1.6) ** 2 > (moon[2] - .6) ** 2; cr = np.minimum(np.hypot(c - moon[0] + 2, r - moon[1] - 2), np.hypot(c - moon[0] - 3, r - moon[1] + 3) + .8) < 1.9
        m = np.where(on, MI["moon"], m); a = np.where(on, tone(np.where(cr, 2, np.where(sh, 4, 3))), a); halo = (d > moon[2]) & (d < moon[2] + 1.2); a = np.where(halo & ~on, tone(np.full(len(c), 5.0)), a)
        return dict(mat=m, add=a)
    V = [(x0, y, z(220)), (x1, y, z(220)), (x1, y, z(-40)), (x0, y, z(-40))]; sc.add((V, [(0, 1, 2), (0, 2, 3)]), "sky", "sky", "sky", False, fn, cast=False)


def torch(sc, x, y, z, ph=0, s=1.0, lit=1.0, r=40, tag=""):
    """an iron sconce on a wall whose face is y; z = where the flame starts"""
    k = dict(grp=f"torch{x:.0f}{tag}", ink=True); fy = y - 8 * s; jx, jh = ((0, 1.0), (.8, 1.16), (-.7, .9), (.3, 1.1))[ph % 4]
    sc.add(box(x - 2.2 * s, x + 2.2 * s, y - 1.6, y, z - 13 * s, z - 3 * s), "black", name="plate", boost=.14, **k)
    sc.add(tube([(x, y - 1, z - 10 * s), (x, fy, z - 8 * s), (x, fy, z - 3 * s)], 1.0 * s, 7), "black", name="arm", boost=.2, **k)
    sc.add(lathe(x, fy, z - 5 * s, [(1.2 * s, 0), (3.3 * s, 1.6 * s), (3.9 * s, 4.6 * s), (2.6 * s, 4.7 * s)], 12), "black", name="cup", boost=.16, cast=False, **k)
    H = 11.5 * s * jh
    sc.add(tube([(x, fy, z - 1), (x - .8 - jx, fy, z + H * .42), (x + .6 + jx * 2.4, fy, z + H)], lambda t: 3.7 * s * (1 - t) ** .75 * (1 + .5 * math.sin(math.pi * min(t * 1.7, 1))) + .25, 10), "flame", name="flame", smooth=True, cast=False,
           paint=lambda R, N, P: dict(add=np.clip(.40 - np.hypot(R[:, 0] - x, (R[:, 2] - z - H * .22) * .48) * .15 / s, -.5, .34)), **k)
    if lit: sc.lamp((x, fy - 9, z + 7), lit, r)


def drum(cx, cy, r, z0, z1, seg=40, r1=None, a0=0):
    """an upright cylinder whose rest coordinates are unrolled, so coursed stone wraps round it"""
    V, F, R = [], [], []; r1 = r if r1 is None else r1
    for z, q in ((z0, r), (z1, r1)):
        for k in range(seg + 1): a = 2 * math.pi * k / seg - math.pi / 2; V.append((cx + q * math.cos(a), cy + q * math.sin(a), z)); R.append(((a + math.pi / 2) * r + a0, 0, z))
    n = seg + 1
    for k in range(seg): F += [(k, k + 1, k + 1 + n), (k, k + 1 + n, k + n)]
    o = len(V); V.append((cx, cy, z1)); R.append((0, 0, z1))
    for k in range(seg): F.append((o, n + k, n + k + 1))
    return (V, F), R


def drum_lit(ch, bw, seed, cx, cy, r, **k):
    """coursed stone on a drum: like bricks(), but a block is lit where it really is"""
    base = bricks(ch, bw, seed=seed, **k)
    def fn(R, N, P):
        d = base(R, N, R.copy()); u = d["lp"][:, 0]; a = u / r - math.pi / 2; q = np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a), d["lp"][:, 2]]); d["lp"] = np.where((np.abs(R[:, 2] - d["lp"][:, 2]) < ch)[:, None], q, P); return d
    return fn


def tower(sc, cx, cy, r, z0, z1, seed, name, slit=None, flag=None):
    g, R = drum(cx, cy, r, z0, z1); sc.add(g, "stone", name, "shaft", False, drum_lit(9.4, 15, seed, cx, cy, r), R, ink=True)
    for a, b, q in ((z1 - 10, z1 - 7, r + 1.6), (z1 - 7, z1 - 3, r + 3.4), (z1 - 3, z1 + 3, r + 4.6)):
        g, R = drum(cx, cy, q, a, b); sc.add(g, "stone", name, f"corb{a:.0f}", False, drum_lit(12, 9, seed + a, cx, cy, q, rough=.8), R, ink=True, line=.6, boost=.04)
    n = 12
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n; g = move(box(-(r + 4.6) * .19, (r + 4.6) * .19, -4, 1, 0, 11), cx + (r + 3.4) * math.cos(a), cy + (r + 3.4) * math.sin(a), z1 + 3, R=rot("z", math.degrees(a) + 90)); sc.add(g, "stone", name, f"mer{i}", False, lambda R, N, P: dict(add=np.where(N[:, 2] > .7, .10, 0) + (h1(np.floor(R[:, 2] / 5.5) * 3.1 + 2) - .5) * .1), ink=True, line=.7)
    if slit:
        x, z = slit; sc.add(box(x - 2.4, x + 2.4, cy - r - 1.4, cy - r + 3, z - 8, z + 8), "stone", name, "slitf", False, ink=True, boost=.1, line=.4); sc.add(box(x - 1.1, x + 1.1, cy - r - 1.6, cy - r, z - 6, z + 6), "flame", name, "slit", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 2] - z) < 3, .0, -.3)), cast=False, line=.4)
    if flag:
        m, d = flag; k = dict(grp=name + "f", ink=True); sc.add(tube([(cx, cy, z1), (cx, cy, z1 + 44)], .8, 7, bend=False), "wood", name="pole", boost=.1, **k); V, F = [], []
        for i in range(9): t = i / 8; w = 7.0 * (1 - t * .72); yy = 1.5 * math.sin(t * 7); V += [(cx + d * (1 + t * 21), cy + yy, z1 + 42 - 2.4 * math.sin(t * 5) - w * .1), (cx + d * (1 + t * 21), cy + yy, z1 + 42 - 2.4 * math.sin(t * 5) - w * 1.5)]
        for i in range(8): a = i * 2; F += [(a, a + 2, a + 3), (a, a + 3, a + 1)]
        sc.add((V, F), m, name="cloth", paint=lambda R, N, P: dict(add=np.where(np.sin((R[:, 0] - cx) * .8) > .3, .12, -.06)), boost=.08, **k)


def decal(art, x0, z1, pal, base, ce=.9063):
    """string art painted on an upright cloth: left edge x0, top edge z1; pal: char -> (material, add)"""
    H, W = len(art), max(map(len, art))
    def fn(R, N, P):
        d = base(R, N, P) if base else {}; m = d.get("mat", np.full(len(R), -1)); a = np.array(np.broadcast_to(d.get("add", 0.0), len(R)), float); i, j = np.floor(R[:, 0] - x0).astype(int), np.floor((z1 - R[:, 2]) * ce).astype(int)
        ok = (i >= 0) & (i < W) & (j >= 0) & (j < H); m = np.array(m)
        for q in np.nonzero(ok)[0]:
            row = art[j[q]]; ch = row[i[q]] if i[q] < len(row) else "."
            if ch in pal: m[q] = MI[pal[ch][0]]; a[q] = pal[ch][1]
        d["mat"] = m; d["add"] = a; return d
    return fn


def hang(sc, x0, x1, y, z0, z1, mat, name, paint=None, tail=6, wave=1.1, folds=2.0, rag=0.0, seed=1.0, rod=True):
    """a banner: cloth with folds, cut to a point (tail > 0) or ragged along the foot"""
    V, F = [], []; n = 26; m = 16
    for i in range(n + 1):
        t = i / n; x = x0 + (x1 - x0) * t; foot = z0 - tail * (1 - abs(2 * t - 1)) + rag * float(h1(i * 1.7 + seed))
        for j in range(m + 1): u = j / m; V.append((x, y + wave * math.sin(t * math.pi * 2 * folds + seed) * (.3 + u), z1 + (foot - z1) * u))
    for i in range(n):
        for j in range(m): a, b = i * (m + 1) + j, (i + 1) * (m + 1) + j; F += [(a, a + 1, b + 1), (a, b + 1, b)]
    w = x1 - x0
    def fn(R, N, P):
        f = np.sin((R[:, 0] - x0) / w * math.pi * 2 * folds + seed + .9); d = dict(mat=np.full(len(R), MI[mat]), add=np.where(f > .5, .11, np.where(f < -.6, -.12, 0.0)))
        return d
    p = paint(fn) if paint else fn
    sc.add((V, F), mat, name, "cloth", True, p, ink=True, boost=.04)
    if rod:
        sc.add(tube([(x0 - 3, y - .5, z1 + .6), (x1 + 3, y - .5, z1 + .6)], 1.3, 8, bend=False), "wood", name, "rod", ink=True, boost=.08)
        for x in (x0 - 3, x1 + 3): sc.add(ball(x, y - .5, z1 + .6, 1.9, 1.9, 1.9, U=10, Vn=8), "gold", name, f"knob{x}", ink=True)


def floor(sc, x0, x1, y0, y1, z, paint, hole=None, step=3.0, mat="cobble", name="floor", boost=0.0):
    """flags on the ground, with a round hole if asked: (x, y, r)"""
    V, F = [], []; nx, ny = int((x1 - x0) / step), int((y1 - y0) / step)
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + i * step, x0 + (i + 1) * step, y0 + j * step, y0 + (j + 1) * step
            if hole and math.hypot((a + b) / 2 - hole[0], (c + d) / 2 - hole[1]) < hole[2]: continue
            o = len(V); V += [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    sc.add((V, F), mat, "ground", name, False, paint, boost=boost)


def chain(sc, a, b, sag, grp, n=None, r=1.5, w=.55, mat="black", boost=.2):
    a, b = v3(a), v3(b); L = np.linalg.norm(b - a); n = n or max(3, int(L / (r * 2.05)))
    for i in range(n):
        t = (i + .5) / n; p = a + (b - a) * t; p[2] -= sag * 4 * t * (1 - t); sc.add(ring(tuple(p), r, w, "y" if i % 2 else "x", 9), mat, grp, f"ln{i % 2}", ink=True, boost=boost, line=.5)


def bands(fn, W, H, X0, name, elev=25.0, y0=0):
    """-- name k/of  -> out/_<name>_<k>.png, that band of the picture; keep.sh joins them"""
    A = sys.argv[sys.argv.index("--") + 1:]; k, of = map(int, A[1].split("/")) if len(A) > 1 and "/" in A[1] else (0, 1); sc = Scene(elev)
    for q in A:
        if q[0] == "~": PH[0] = int(q[1:])
    fn(sc, ph=PH[0])
    a, b = y0 + (H - y0) * k // of, y0 + (H - y0) * (k + 1) // of; img = sc.render(X0, a - 2, X0 + W, b + 2)[2:-2]
    for art, x, y, pal in getattr(sc, "stamps", []): stamp(img, art, x - X0, y - a, pal)
    png(os.path.join(OUT, f"_{name}_{k:02d}.png"), img)
    if "mask" in A:
        OW = sc.idx[0]; g = np.array([p["grp"] for p in sc.parts] + [""]); G_ = g[OW]; m = np.zeros(G_.shape + (4,), np.uint8); m[..., 3] = 255; ink = sc.ink_px
        fire = np.array([p["name"] == "flame" or p["name"].startswith(("fl", "kflame")) and p["grp"] != "ladder" for p in sc.parts] + [False])[OW]; live = fire | np.isin(G_, getattr(sc, "live", []))          # what is allowed to move
        m[..., 0] = np.where((G_ == "deep") & ~ink, 255, 0) if not hasattr(sc, "live") else np.where(live, 255, 0); m[..., 1] = np.where((G_ == "ground") & ~ink, 255, 0); lk = np.char.startswith(G_, "ch_") | np.char.startswith(G_, "pl_"); near = np.zeros_like(lk)
        for a_, b_ in (((slice(1, None),), (slice(None, -1),)), ((slice(None, -1),), (slice(1, None),)), ((slice(None), slice(1, None)), (slice(None), slice(None, -1))), ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))): near[a_] |= lk[b_]
        m[..., 2] = np.where(lk | (ink & near), 255, 0); png(os.path.join(OUT, f"_{name}_mask_{k:02d}.png"), m[2:-2])
    if False: png("", img); return sc


def wall_with(sc, y, x0, x1, z0, z1, holes, paint, dep=12, trim=5.0, step=1.5, mat="stone", grp="wall", tmat=None, name="w"):
    """an upright wall with any number of round-headed holes: (middle, half width, sill, where the curve starts), dressed stones round each"""
    V, F = [], []; nx, nz = int(round((x1 - x0) / step)), int(round((z1 - z0) / step))
    cut = lambda x, z: any(abs(x - c) < hw and z > sill and (z < sp or math.hypot(x - c, z - sp) < hw) for c, hw, sill, sp in holes)
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = x0 + i * step, x0 + (i + 1) * step, z0 + j * step, z0 + (j + 1) * step
            if cut((a + b) / 2, (c + d) / 2): continue
            o = len(V); V += [(a, y, c), (b, y, c), (b, y, d), (a, y, d)]; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    sc.add((V, F), mat, grp, name, False, paint)
    for n, (cx, hw, sill, sp) in enumerate(holes):
        V, F = [], []; pts = [(-hw, sill), (-hw, sp)] + [(-hw * math.cos(math.pi * t / 24), sp + hw * math.sin(math.pi * t / 24)) for t in range(1, 24)] + [(hw, sp), (hw, sill)]
        for px, pz in pts:
            r = max(math.hypot(px, max(pz - sp, 0)), 1e-6); ux, uz = (px / abs(px), 0) if pz <= sp else (px / r, (pz - sp) / r); V += [(cx + px, y + dep, pz), (cx + px, y - 1.8, pz), (cx + px + ux * trim, y - 1.8, pz + uz * trim), (cx + px + ux * trim, y, pz + uz * trim)]
        for i in range(len(pts) - 1):
            for k in range(3): a, b = i * 4 + k, i * 4 + k + 1; F += [(a, b, b + 4), (a, b + 4, a + 4)]
        def vous(R, N, P, cx=cx, hw=hw, sp=sp):
            x = R[:, 0] - cx; ang = np.where(R[:, 2] < sp, (R[:, 2] - sp) / 9.0, np.arctan2(R[:, 2] - sp, np.abs(x)) * hw / 8.0); k = np.floor(ang); f = ang - k
            return dict(mat=np.where(f < .13, MI["mortar"], MI[tmat or mat]), add=np.where(f > .86, .12, 0) + (h1(k * 7.7 + np.sign(x) * 3 + cx) - .5) * .18 + .06)
        sc.add((V, F), tmat or mat, grp, f"{name}trim{n}", False, vous, line=3)


# ---- the Compendium's thirteen books, in shelf order (src/components/compendium/books.ts)
BOOKS = [("depths", "2e4239", "9fd4bb"), ("bonefields", "4a4438", "e3d9b8"), ("wilds", "4d3a22", "e0b573"), ("overgrowth", "2f4a26", "a8e07f"), ("sealed_vault", "2b3350", "ffd873"), ("deep_forge", "402420", "ff9d4d"), ("eclipse_spire", "241a38", "c4aeff"), ("fallen_cathedral", "3d3244", "ffd76a"), ("rogues_den", "33261a", "e8b04b"),
         ("heroes", "243a5e", "f5b301"), ("tendencies", "4a2e1f", "e09c5f"), ("boons", "31214d", "c9a2ff"), ("items", "571f1f", "e8c06a")]
def _deep(h, k): c = np.array(rgb(h), float); g = c.mean(); c = g + (c - g) * 1.12; return "%02x%02x%02x" % tuple(int(v) for v in np.clip(c * k, 0, 255))
mats({**{f"lea_{n}": (ladder(_deep(l, 1.22)), ladder(cool(_deep(l, 1.18)), 0)) for n, l, a in BOOKS}, **{f"acc_{n}": (ladder(_deep(a, .62)), ladder(cool(_deep(a, .58)), 0)) for n, l, a in BOOKS}})
OPEN = ("depths", "bonefields", "wilds", "heroes", "tendencies", "boons", "items")            # the example save: three dungeons reached


def worn_leather(seed, amt=.10):
    def fn(R, N, P):
        a = h1(np.floor(R[:, 0] / 2.2) * 3.3 + np.floor(R[:, 2] / 3.4) * 7.9 + seed); return np.where(a > .93, amt, np.where(a < .07, -amt, 0.0))
    return fn


def padlock(sc, x, y, z, grp, s=1.0, mat="gold"):
    sc.add(ring((x, y + .8, z + 3.2 * s), 2.5 * s, .85 * s, "y", 14), "iron", grp, "bow", True, ink=True, boost=.14, line=.4)
    sc.add(box(x - 3.8 * s, x + 3.8 * s, y - 1.4, y + 1.4, z - 5 * s, z + 2.4 * s), mat, grp, "lock", False, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 0] - x) < .75 * s) & (R[:, 2] < z + .4 * s) & (R[:, 2] > z - 3 * s), MI["hole"], MI[mat]), add=np.where(R[:, 2] > z + 1.2 * s, .12, 0)), ink=True, boost=.05, line=.4)
