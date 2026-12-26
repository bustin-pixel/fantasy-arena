"""Grubbins' shop, MOCKUP renderer: whole rooms ray-cast to hard pixels in the units' style (flat tones, one-pixel
outline, high camera), but with lamps in the room. One world unit = one art pixel across. x right, y away, z up.
Tones come off a ladder per material; a lamp-lit pixel uses the warm ladder, the rest the cold one."""
import math, struct, zlib
import numpy as np
from mathutils.bvhtree import BVHTree

rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
K = 3
# material: (warm ladder, cold ladder or None), dark to light, six steps
M = {
    "stone":  ("0d0c12 1b1a22 2e2b33 48414a 6b5d58 9a8468", "0c0c13 171822 252733 363a49 4d5364 6b7386"),
    "mortar": ("08080c 100f15 1a181e 28242a 3b3433 554a40", "08080c 0e0f15 151620 1f212c 2c303d 3d4353"),
    "wood":   ("120c0d 24161a 40271f 5f3d28 825735 a57848", "0f0c12 1a151d 2b232c 40363c 5a4d50 776a68"),
    "wood2":  ("0e090b 1b1114 301d1a 4a2e21 67442b 8a6239", "0c0a10 15111a 221c26 332b34 483e45 60555a"),
    "seam":   ("0a0709 110b0d 1b1114 291917 3a241c 4b3022", "09080d 0f0c13 16121a 211b24 2e262e 3d3439"),
    "iron":   ("0c0b10 191a22 2b2d37 454953 6b7079 a3a49f", "0b0b11 161922 262b38 3b4353 576275 8290a4"),
    "gold":   ("1c1010 3f2614 6f4a1f a5772c d9ab48 fbe392", "17101a 30222a 54423a 7f6a4c ad9968 dccf9c"),
    "coin":   ("2a170f 5a3617 8f6022 c48d30 ecbf58 ffeaa6", "1d1420 3b2c2e 65523f 957d50 c4ab6c ecdca4"),
    "skin":   ("171f12 2b3a18 47591f 6b7c2b 949c3d c4c266", "141c1a 22302a 384a38 536848 74875a 9cab78"),
    "skinin": ("170f10 2c1b17 4b3020 6b4a2c 8d6a3c b08f55", "130f14 211a20 382c2c 52443c 6f604f 8e7f68"),
    "velvet": ("12070c 270c14 45121b 6a1c22 95302a c2563c", "100911 1e1019 351823 50242f 71373f 965454"),
    "velvet2": ("0e060a 1c0910 310e16 4c161c 6d2423 90402f", "0d0810 170d15 27131c 3c1c26 552a32 704145"),
    "linen":  ("231a1e 463a38 756556 a8957a d6c6a2 f6ecd0", "1c1a24 353541 585a68 82858f aeb0b0 d8d8cf"),
    "cloak":  ("0d0d10 191b1e 2b2f2f 43473f 636450 8a8463", "0b0d13 141a24 212b38 32404e 485a68 667a86"),
    "cloak2": ("120c0c 251816 3f2a22 5d4232 7f6046 a68360", "0f0d13 1c1a24 2e2c38 454350 5f5e69 7d7c84"),
    "fur":    ("1e1614 3d2e27 64503f 8f765a bda27b e6d2a6", "1a171d 312d36 504c54 767276 a09c98 ccc8bc"),
    "leather": ("110b0b 23150f 3c2415 5a381f 7d5430 a57a4a", "0f0b10 1b151b 2d242a 43373b 5c4e50 796a68"),
    "awn_a":  ("160709 300c10 541419 7f2222 ad3c2c d6694a", "110a13 20121d 381a27 542836 743b47 985c60"),
    "awn_b":  ("1d1615 3a2e29 625041 8f785d bfa57e e5d0a3", "18161e 2c2b36 484955 6a6d78 9093989 b9bcb9".replace("9093989", "909398")),
    "cobble": ("0c0b10 191820 2a2730 3f3a41 5a5051 7c6d62", "0b0c13 151823 222734 323a4b 475264 616e82"),
    "bone":   ("241b1c 4a3d3a 7a6a5a ab9b7e d6c9a6 f4ecd2", "1e1b24 39363f 5e5b62 87858a b1afab d9d7cc"),
    "glassr": ("23070d 4e0f1a 8f1d2c c8323f f06a63 ffc2b0", None),
    "glassg": ("0b1f18 0f3d2c 1f7350 3fae78 8fe0ae e2ffe9", None),
    "glassb": ("0b1a2a 123250 1f5c8c 3e93c9 86cdf0 e2f8ff", None),
    "shard":  ("170d2e 2f1a66 5a35b4 8a62ea bda0ff f3ebff", None),
    "steel":  ("14161e 2a303c 4a5464 77828f a9b3ba e6ebe6", "12151f 252d3d 414d61 64728a 94a2b6 cdd8e4"),
    "steelb": ("0e1220 1a2946 2c426b 42648f 6b8db0 a8c2d4", None),
    "hex":    ("120a1c 241640 40286c 6b46a4 9d78d8 d8c2ff", None),
    "ember":  ("5a1c0c 9c3510 dc6418 f79a2c ffcf62 fff3c0", None),
    "flame":  ("9c3510 dc6418 f39128 ffc24a ffe48a fffbe0", None),
    "red":    ("1c0a10 3c1115 661d1d 90312a bb513a e08a62", None),
    "blue":   ("0c1222 172344 26396a 3c5a94 6286bd a0bfe0", None),
    "hole":   ("08070b 08070b 0b0a0f 0e0c12 120f15 17131a", None),
    "paper":  ("2b2220 57483c 8a765c bca67e e2d1a4 f8efcf", "24222a 45454f 6c6f78 979a9c c0c2ba e4e4d6"),
    "clothg": ("0c1512 15291f 22463a 326a51 4f9470 8cc79a", None),
    "clothi": ("0e0d1c 1b1a3a 2e2c60 484690 706fc0 a9abea", None),
    "granite": ("121118 25242c 3f3d45 5d5a5e 827d7b b0a99f", None),
    "venom":  ("0c2412 184a1f 2f7d2c 5cb53a 9fe05c e4ffad", None),
    "silver": ("1a1c26 3a404e 667083 98a4b2 cdd6dc ffffff", None),
}
NAMES = list(M)
MI = {n: i for i, n in enumerate(NAMES)}
COLS = np.zeros((len(NAMES), 2, 6, 3), np.uint8)
for _n, (_w, _c) in M.items():
    COLS[MI[_n], 0] = [rgb(c) for c in _w.split()]
    COLS[MI[_n], 1] = [rgb(c) for c in (_c or _w).split()]
SELF = ("flame", "ember")                                   # light sources: never shaded


# ---------------------------------------------------------------- geometry ---
def fan(V, F, loop):
    c = len(V); V.append(tuple(np.mean([V[i] for i in loop], axis=0)))
    for i in range(len(loop)): F.append((c, loop[i], loop[(i + 1) % len(loop)]))


def box(x0, x1, y0, y1, z0, z1, taper=0.0):
    V = [(x, y, z) for z, t in ((z0, taper), (z1, 0.0)) for x, y in
         ((x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t))]
    F = []
    for l in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): fan(V, F, l)
    return V, F


def ball(cx, cy, cz, sx, sy, sz, n=1.0, U=20, Vn=12):
    pw = lambda v: math.copysign(abs(v) ** n, v)
    V, F = [], []
    for j in range(Vn + 1):
        v = -math.pi / 2 + math.pi * j / Vn
        for i in range(U):
            u = 2 * math.pi * i / U
            V.append((cx + sx * pw(math.cos(v)) * pw(math.cos(u)), cy + sy * pw(math.cos(v)) * pw(math.sin(u)), cz + sz * pw(math.sin(v))))
    for j in range(Vn):
        for i in range(U):
            a, b = j * U + i, j * U + (i + 1) % U
            F += [(a, b, b + U), (a, b + U, a + U)]
    return V, F


def curve(pts, n=5):
    """Catmull-Rom through the points."""
    P = [np.array(p, float) for p in pts]
    if len(P) < 3: return P
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def tube(path, r, seg=10, flat=1.0, bend=True):
    path = curve(path) if bend else [np.array(p, float) for p in path]
    V, F = [], []; n = len(path)
    for i, p in enumerate(path):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]; t = t / max(np.linalg.norm(t), 1e-9)
        s = np.cross(t, (0, 1, 0)); s = np.cross(t, (1, 0, 0)) if np.linalg.norm(s) < 1e-2 else s
        s /= np.linalg.norm(s); q = np.cross(t, s); rr = r(i / (n - 1)) if callable(r) else r
        V += [tuple(p + rr * (math.cos(2 * math.pi * k / seg) * s + flat * math.sin(2 * math.pi * k / seg) * q)) for k in range(seg)]
    for i in range(n - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            F += [(a, b, b + seg), (a, b + seg, a + seg)]
    fan(V, F, list(range(seg))); fan(V, F, [(n - 1) * seg + k for k in range(seg)])
    return V, F


def loft(rings, seg=28):
    """rings: (z, rx, ry, cx, cy, power)"""
    V, F = [], []
    for z, rx, ry, cx, cy, p in rings:
        for k in range(seg):
            a = 2 * math.pi * k / seg; c, s = math.cos(a), math.sin(a)
            V.append((cx + rx * math.copysign(abs(c) ** (2 / p), c), cy + ry * math.copysign(abs(s) ** (2 / p), s), z))
    for i in range(len(rings) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            F += [(a, b, b + seg), (a, b + seg, a + seg)]
    fan(V, F, list(range(seg))); fan(V, F, [(len(rings) - 1) * seg + k for k in range(seg)])
    return V, F


def lathe(cx, cy, cz, prof, seg=14):
    """prof: (radius, height) from the foot up"""
    return loft([(cz + h, max(r, 0.01), max(r, 0.01), cx, cy, 2.0) for r, h in prof], seg)


def ring(c, R, r, axis="y", seg=18, tilt=0.0):
    pts = []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        u, v = R * math.cos(a), R * math.sin(a)
        p = {"y": (u, 0, v), "z": (u, v, 0), "x": (0, u, v)}[axis]
        pts.append(p)
    g = tube(pts, r, 7, bend=False)
    V = np.array(g[0])
    if tilt: V = V @ rot("x", tilt).T
    return [tuple(v) for v in V + np.array(c, float)], g[1]


def slab(poly, th, plane="xz"):
    """A flat shape cut out of a board: poly in (x, z), th thick along y, centred on y = 0."""
    n = len(poly); V, F = [], []
    for y in (-th / 2, th / 2): V += [(x, y, z) for x, z in poly]
    c = [tuple(np.mean([V[i + o] for i in range(n)], axis=0)) for o in (0, n)]; V += c
    for i in range(n):
        j = (i + 1) % n
        F += [(2 * n, i, j), (2 * n + 1, n + j, n + i), (i, n + i, n + j), (i, n + j, j)]
    return V, F


def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def move(g, x=0, y=0, z=0, R=None, s=1.0):
    V = np.array(g[0], float) * s
    if R is not None: V = V @ np.array(R).T
    return [tuple(v) for v in V + [x, y, z]], g[1]


def h1(a):
    v = np.sin(np.asarray(a, float) * 12.9898 + 4.1414) * 43758.5453
    return v - np.floor(v)


# ------------------------------------------------------------------- scene ---
class Scene:
    def __init__(s, elev=25.0):
        s.parts, s.lamps, s.stamps = [], [], []
        e = math.radians(elev); s.ce, s.se = math.cos(e), math.sin(e)
        s.UP, s.VIEW = np.array([0, s.se, s.ce]), np.array([0, -s.ce, s.se])
        s.key = np.array([-0.55, -0.55, 0.65]); s.key /= np.linalg.norm(s.key)
        s.key_i, s.amb, s.R0 = 0.35, 0.16, 100.0
        s.steps = (0.16, 0.33, 0.52, 0.74, 0.98)
        s.figure = None                                                         # (group, throw, y, y of the shadow, its tone): see build()

    def add(s, geo, mat, grp="room", name="", smooth=False, paint=None, rest=None, ink=False, cast=True, line=1.2, boost=0.0):
        """grp: things in one group share an outline (ink=True) and get soft lines between their parts."""
        V = np.array(geo[0], float)
        s.parts.append(dict(V=V, F=geo[1], mat=MI[mat], grp=grp, name=name or grp, smooth=smooth, paint=paint,
                            R=V if rest is None else np.array(rest, float), ink=ink, cast=cast, line=line, boost=boost))
        return s

    def lamp(s, p, i, r, warm=True, shadow=True): s.lamps.append((np.array(p, float), i, r, warm, shadow))

    def at(s, p): return p[0], s.R0 - (p[1] * s.se + p[2] * s.ce)               # world -> screen col, row

    def build(s):
        V, F, own, R, off = [], [], [], [], 0
        for i, p in enumerate(s.parts):
            V.append(p["V"]); R.append(p["R"]); F += [(a + off, b + off, c + off) for a, b, c in p["F"]]
            own += [i] * len(p["F"]); off += len(p["V"])
        s.V, s.R, s.F, s.own = np.vstack(V), np.vstack(R), np.array(F), np.array(own)
        s.tree = BVHTree.FromPolygons(s.V.tolist(), s.F.tolist())
        cast = np.array([p["cast"] for p in s.parts])[s.own]
        s.stree = s.tree if cast.all() else BVHTree.FromPolygons(s.V.tolist(), s.F[cast].tolist())
        # A figure close to a lamp throws a huge, far-off shadow, and stone is lit a block at a time, so it blackens whole
        # blocks. With s.figure set, everything behind y ignores that; the figure instead drops its own outline there, pixel
        # by pixel, in one flat tone, shifted by "throw" (x, y, z from the figure to its shadow).
        s.btree = s.stree; s.back = s.fall = np.zeros(len(s.parts), bool)
        if s.figure:
            fig = np.array([p["grp"] == s.figure[0] for p in s.parts]); s.back = np.array([p["V"][:, 1].min() >= s.figure[2] for p in s.parts]) & ~fig
            s.fall = np.array([p["V"][:, 1].min() >= s.figure[3] for p in s.parts]) & ~fig
            s.btree = BVHTree.FromPolygons(s.V.tolist(), s.F[cast & ~fig[s.own]].tolist()); s.ftree = BVHTree.FromPolygons(s.V.tolist(), s.F[fig[s.own]].tolist())
        e1, e2 = s.V[s.F[:, 1]] - s.V[s.F[:, 0]], s.V[s.F[:, 2]] - s.V[s.F[:, 0]]
        A = np.cross(e1, e2); s.TN = A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9)
        VN = np.zeros_like(s.V)
        for k in range(3): np.add.at(VN, s.F[:, k], A)
        s.VN = VN / np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-9)

    def light(s, P, N, back=None):
        """returns total light and the lamps' share"""
        n = len(P); cold = np.full(n, s.amb); warm = np.zeros(n)
        tr = [s.stree] * n if back is None else [s.btree if b else s.stree for b in back]
        off = P + N * 0.25
        nl = np.maximum(N @ s.key, 0)
        if s.key_i:
            sh = np.zeros(n, bool); d = tuple(s.key)
            for i in np.nonzero(nl > 0.02)[0]: sh[i] = tr[i].ray_cast(tuple(off[i]), d, 500)[2] is not None
            cold += s.key_i * nl * ~sh
        for L, I, r, w, shd in s.lamps:
            v = L - P; dist = np.linalg.norm(v, axis=1); u = v / np.maximum(dist, 1e-6)[:, None]
            c = np.maximum((N * u).sum(1) * 0.8 + 0.2, 0) * I / (1 + (dist / r) ** 2)
            if shd:
                m = np.nonzero(c > 0.03)[0]
                for i in m:
                    if tr[i].ray_cast(tuple(off[i]), tuple(u[i]), max(dist[i] - 3.0, 0.1))[2] is not None: c[i] *= 0.22
            if w: warm += c
            else: cold += c
        return cold + warm, warm / np.maximum(cold + warm, 1e-6)

    def render(s, x0, y0, x1, y1, alpha=False, outline="0b090d"):
        """columns x0..x1, rows y0..y1 -> RGBA"""
        s.build()
        W, H = x1 - x0, y1 - y0; d = tuple(-s.VIEW)
        hit = np.full((H * K, W * K), -1); pos = np.zeros((H * K, W * K, 3)); far = s.VIEW * getattr(s, "FAR", 700)
        cast = s.tree.ray_cast
        for r in range(H * K):
            u = s.R0 - (y0 + (r + 0.5) / K); b = u * s.UP + far
            for q in range(W * K):
                loc, _, idx, _ = cast((x0 + (q + 0.5) / K, b[1], b[2]), d)
                if idx is not None: hit[r, q] = idx; pos[r, q] = loc
        on = hit >= 0; ix = hit[on]; P = pos[on]; o = s.own[ix]
        a, b, c = (s.V[s.F[ix, k]] for k in range(3))
        v0, v1, v2 = b - a, c - a, P - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1); den = np.maximum(d00 * d11 - d01 * d01, 1e-12)
        bv, bw = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
        mix = lambda A: bu[:, None] * A[s.F[ix, 0]] + bv[:, None] * A[s.F[ix, 1]] + bw[:, None] * A[s.F[ix, 2]]
        rest = mix(s.R); sm = np.array([p["smooth"] for p in s.parts])[o]
        N = np.where(sm[:, None], mix(s.VN), s.TN[ix]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        N = np.where(((N @ s.VIEW) < 0)[:, None], -N, N)
        mat = np.array([p["mat"] for p in s.parts])[o].copy(); add = np.array([p["boost"] for p in s.parts])[o].copy()
        LP, LN = P.copy(), N.copy()
        for i in np.unique(o):
            fn = s.parts[i]["paint"]
            if fn:
                m = o == i; res = fn(rest[m], N[m], P[m])
                if "mat" in res: mat[m] = res["mat"]
                if "add" in res: add[m] += res["add"]
                if "lp" in res: LP[m] = res["lp"]
        G = np.full((H * K, W * K), -1); G[on] = np.arange(len(P))
        rep = np.full((H, W), -1); half = K * K // 2
        order = sorted(range(K * K), key=lambda k: abs(k // K - 1) + abs(k % K - 1))
        for r in range(H):
            for q in range(W):
                g = G[r * K:r * K + K, q * K:q * K + K].ravel()[order]; g = g[g >= 0]
                if len(g) <= half and (alpha or not len(g)): continue
                k = o[g] * 100 + mat[g]; u, cnt = np.unique(k, return_counts=True)
                rep[r, q] = g[np.argmax(k == u[cnt.argmax()])]
        rr = rep[rep >= 0]
        bk = s.back[o[rr]]; L, w = s.light(LP[rr], LN[rr], bk); L = L + add[rr]
        if getattr(s, "dim", None): L = L * s.dim(P[rr])
        tone = np.digitize(L, s.steps)
        if s.figure:
            d = -np.array(s.figure[1], float); d /= np.linalg.norm(d)
            for i in np.nonzero(s.fall[o[rr]] & (tone > 0))[0]:
                if s.ftree.ray_cast(tuple(P[rr[i]] + N[rr[i]] * .25), tuple(d), 400)[2] is not None: tone[i] = min(tone[i], s.figure[4])
        se = np.isin(mat[rr], [MI[n] for n in SELF])
        tone = np.where(se, np.clip(np.round(3 + add[rr] * 6), 0, 5).astype(int), tone)
        T = np.zeros((H, W), int); C = np.zeros((H, W), int); MT = np.full((H, W), -1); OW = np.full((H, W), -1); DP = np.full((H, W), -1e9)
        q = rep >= 0
        T[q], C[q], MT[q], OW[q], DP[q] = tone, (w < 0.34).astype(int), mat[rr], o[rr], P[rr] @ s.VIEW
        grp = np.array([p["grp"] for p in s.parts]); gi = {g: i for i, g in enumerate(dict.fromkeys(grp))}
        GR = np.where(OW >= 0, np.array([gi[g] for g in grp])[OW], -1)
        ink = np.array([p["ink"] for p in s.parts]); line = np.array([p["line"] for p in s.parts])
        img = np.zeros((H, W, 4), np.uint8)
        T2, blk = T.copy(), np.zeros((H, W), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = lambda A, f: np.pad(A, 1, constant_values=f)[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]
            OW2, DP2, GR2 = sh(OW, -1), sh(DP, -1e9), sh(GR, -1)
            other = (OW2 >= 0) & (OW2 != OW)
            blk |= other & (GR2 != GR) & ink[OW2] & (DP2 > DP + 0.3)
            T2 = np.where(other & (GR2 == GR) & (DP2 > DP + line[OW]) & q, np.minimum(T2, np.maximum(T - 1, 0)), T2)
        img[q, :3] = COLS[MT[q], C[q], T2[q]]; img[q, 3] = 255
        img[blk & (q | alpha)] = rgb(outline) + (255,)
        s.idx = (OW, MT, T2); s.depth_px = DP; s.ink_px = blk; s.rest_px = np.zeros((H, W, 3)); s.rest_px[q] = rest[rr]
        return img


def png(path, a):
    h, w = a.shape[:2]; raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


def stamp(img, art, x, y, pal, flip=False):
    """string art over a render; '.' is nothing"""
    for j, row in enumerate(art):
        for i, ch in enumerate(row[::-1] if flip else row):
            if ch in ". ": continue
            r, q = int(y) + j, int(x) + i
            if 0 <= r < img.shape[0] and 0 <= q < img.shape[1]: img[r, q] = rgb(pal[ch]) + (255,)


# ------------------------------------------------------------- surface paint ---
def bricks(ch=9.0, bw=17.0, axis="x", seed=3.0, ce=0.9, rough=1.0, mat="stone", up=None):
    """Coursed stone on an upright face (axis: which way it runs) or, with up='y', flags on a floor. One flat tone a block."""
    def fn(R, N, P):
        u = R[:, 0] if axis == "x" else R[:, 1]; v = R[:, 2] if up is None else R[:, 1]
        row = np.floor(v / ch); jit = h1(row * 7.3 + seed) * bw
        k = np.floor((u + jit) / bw); wob = (h1(k * 3.1 + row * 17.7 + seed) - 0.5) * bw * 0.5; k2 = np.floor((u + jit + wob * 0) / bw)
        lx = (u + jit) - k2 * bw; edge = bw - 1 + 0 * wob
        merge = h1(np.floor(k2 / 2) * 5.3 + row * 11.1 + seed) > 0.62
        lx = np.where(merge, lx + (k2 % 2) * bw, lx); ww = np.where(merge, 2 * bw, bw); kk = np.where(merge, np.floor(k2 / 2) * 2 + 0.5, k2)
        lz = v - row * ch; px = 1.0 / ce
        mort = (lx > ww - 1.0) | (lz < px * 1.0)
        id_ = kk * 13.7 + row * 31.3 + seed
        t = h1(id_); add = np.where(t < 0.22, -0.13, np.where(t > 0.84, 0.10, 0.0)) * rough
        top = (lz > ch - px) & ~mort; left = (lx < 1.0) & ~mort
        add = np.where(top | left, add + 0.11, add); add = np.where((lz < 2 * px) & ~mort, add - 0.08, add)
        # chips and pits, two pixels at a time
        c = h1(np.floor(u / 2) * 3.3 + np.floor(v / (1.2 * px)) * 9.1 + seed); add = np.where((c > 0.965) & ~mort, add - 0.20, add)
        cen = P.copy(); cu = np.where(merge, (kk - 0.5) * bw + bw, (k2 + 0.5) * bw) - jit
        if axis == "x": cen[:, 0] = cu
        else: cen[:, 1] = cu
        if up is None: cen[:, 2] = P[:, 2] - R[:, 2] + (row + 0.5) * ch
        else: cen[:, 1] = P[:, 1] - R[:, 1] + (row + 0.5) * ch
        return dict(mat=np.where(mort, MI["mortar"], MI[mat]), add=add, lp=cen)
    return fn


def planks(w=9.0, axis="z", run="x", seed=1.0, ce=0.9, mat="wood", L=70.0, nails=True):
    """Boards laid across `axis`, grain along `run`."""
    ai, ri = "xyz".index(axis), "xyz".index(run)
    def fn(R, N, P):
        v, u = R[:, ai], R[:, ri]; px = 1.0 / ce if axis == "z" else 1.0
        k = np.floor(v / w); lz = v - k * w
        off = h1(k * 5.1 + seed) * L; j = np.floor((u + off) / L); lu = (u + off) - j * L
        seam = (lz < px) | (lu < 1.0)
        rowp = np.floor(v / px); g = h1(np.floor((u + h1(rowp + seed) * 30) / 9.0) * 2.7 + rowp * 5.9 + seed)
        add = np.where(g > 0.86, 0.09, np.where(g < 0.20, -0.13, 0.0)) + (h1(k * 3.7 + j * 9.1 + seed) - 0.5) * 0.16
        add = np.where((lz > w - px) & ~seam, add + 0.10, add)
        if nails:
            n = (np.abs(lu - 3.5) < 0.6) & (np.abs(lz - w / 2) < 0.6 * px); add = np.where(n, add - 0.3, add)
        lp = P.copy(); lp[:, ri] = np.floor(P[:, ri] / 6) * 6 + 3 + (h1(rowp * 1.7) - 0.5) * 6
        return dict(mat=np.where(seam, MI["seam"], MI[mat]), add=add, lp=lp)
    return fn


def coins(c=3.0, seed=2.0):
    def fn(R, N, P):
        a = R[:, 0] / c + 0.5 * np.floor((R[:, 2] * 0.9 + R[:, 1] * 0.42) / 2.0); b = np.floor((R[:, 2] * 0.9 + R[:, 1] * 0.42) / 2.0)
        g = h1(np.floor(a) * 7.0 + b * 13.0 + seed); fr = a - np.floor(a)
        add = np.where(g > 0.86, 0.22, np.where(g < 0.16, -0.22, np.where(g < 0.42, -0.09, 0.0)))
        return dict(add=np.where(fr < 0.33, add - 0.12, add))
    return fn


def cloth(axis=0, period=7.0, amt=0.14, seed=0.0):
    """Folds: a slow ripple of light down the cloth."""
    def fn(R, N, P):
        f = np.sin(R[:, axis] / period * 2 * np.pi + seed + R[:, 2] * 0.05); return dict(add=np.where(f > 0.55, amt, np.where(f < -0.6, -amt, 0.0)))
    return fn


def patches(base, other, size=11.0, at=0.80, seed=4.0):
    """Mended cloth: square patches with a stitched edge."""
    def fn(R, N, P):
        i, j = np.floor((R[:, 0] + 3) / size), np.floor((R[:, 2] + 2) / size); on = h1(i * 5.7 + j * 9.3 + seed) > at
        lx, lz = (R[:, 0] + 3) - i * size, (R[:, 2] + 2) - j * size
        inn = on & (lx > 1.5) & (lz > 1.5) & (lx < size - 1.5) & (lz < size - 1.5)
        edge = on & ~inn & (lx > .5) & (lz > .5) & (((np.floor(lx) + np.floor(lz)) % 2) == 0)
        f = np.sin(R[:, 0] / 8 * 2 * np.pi + seed); add = np.where(f > 0.6, 0.10, np.where(f < -0.6, -0.12, 0.0))
        return dict(mat=np.where(inn, MI[other], MI[base]), add=np.where(edge, 0.2, add))
    return fn
