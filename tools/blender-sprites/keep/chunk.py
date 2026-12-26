"""The Keep's scenes in big pixels, the way a 16-bit game would show them: one pixel is B x B units, one flat colour straight off a
material's ladder of six, with one-pixel outlines and nothing woven or blended. Each pixel is judged from many rays, so it takes the
colour of what fills it. Used by plates.py for the paintings in the Compendium's books."""
import keng
from keng import *
import feng, forges, rooms
B, S = 2, 3                                                                                 # units to a pixel, samples to a unit (each way)
A = B * S
LINE = .45 * B                                                                              # half of a joint between stones or boards: it must fill a pixel


def ss(v, a, b): t = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sp(x, y, seed=0.0):
    """smooth blotches, 0 to 1, about a unit across"""
    n = vnoise(x, y, seed) * .62 + vnoise(x * 2.3 + 9.1, y * 2.3 + 3.7, seed + 5) * .38; return np.clip((n - .5) * 1.75 + .5, 0, 1)
def stars(c, r, p, seed=0.0):
    i, j = np.floor(c), np.floor(r); d = np.hypot(c - i - .5, r - j - .5); q = h1(i * 5.31 + j * 9.77 + seed); return (q > 1 - p) * np.clip(1.25 - d * (2.6 + 2.4 * h1(i * 3.3 + j * 7.1)), 0, 1)
bay = lambda c, r: np.zeros(len(c))


# ---- surfaces: the pixel versions chip stone and iron in little squares
def bricks(ch=9.0, bw=17.0, axis="x", seed=3.0, ce=0.9, rough=1.0, mat="stone", up=None):
    def fn(R, N, P):
        u = R[:, 0] if axis == "x" else R[:, 1]; v = np.where(np.abs(N[:, 2]) > .8, R[:, 1], R[:, 2]) if up is None else R[:, 1]; u0, v0 = u, v
        row = np.floor(v / ch); jit = h1(row * 7.3 + seed) * bw; k = np.floor((u + jit) / bw); lx = (u + jit) - k * bw; merge = h1(np.floor(k / 2) * 5.3 + row * 11.1 + seed) > 0.62
        lx = np.where(merge, lx + np.mod(k, 2) * bw, lx); ww = np.where(merge, 2 * bw, bw); kk = np.where(merge, np.floor(k / 2) * 2 + 0.5, k); lz = v - row * ch; e = np.minimum(np.minimum(lx, ww - lx), np.minimum(lz, ch - lz))
        t = h1(kk * 13.7 + row * 31.3 + seed); add = (t - .5) * .30 * rough + np.where((ch - lz < LINE + B) & (e >= LINE), .10, 0); return dict(mat=np.where(e < LINE, MI["mortar"], MI[mat]), add=add)
    return fn


def worn(seed=1.0, amt=.12):
    def fn(R, N, P):
        a = sp(R[:, 0] / 2.4 + R[:, 1] * .3, R[:, 2] / 2.4 + R[:, 1] * .3, seed); return dict(add=(a - .5) * amt * .5)
    return fn


def grime(amt=.13, size=2.4, at=.80, seed=1.0): return lambda R, N, P: dict(add=-ss(sp(R[:, 0] / size + R[:, 1] * .3, R[:, 2] / size, seed), at - .12, at + .1) * amt)
def embers(R, N, P):
    t = sp(R[:, 0] / 2.2 + R[:, 1] / 3.0, R[:, 2] / 2.0 + R[:, 1] / 2.6, 4); return dict(mat=np.where(t > .40, MI["ember"], MI["hole"]), add=-.30 + (t - .4) * 1.05)


def planks(w=9.0, axis="z", run="x", seed=1.0, ce=0.9, mat="wood", L=70.0, nails=True):
    ai, ri = "xyz".index(axis), "xyz".index(run)
    def fn(R, N, P):
        v, u = R[:, ai], R[:, ri]; k = np.floor(v / w); lz = v - k * w; off = h1(k * 5.1 + seed) * L; j = np.floor((u + off) / L); lu = (u + off) - j * L; e = np.minimum(np.minimum(lz, w - lz), np.minimum(lu, L - lu))
        g = vnoise((u + k * 31) / 9.0, v * 2.2, seed + 2) * .6 + vnoise((u + k * 17) / 4.0, v * 4.6, seed + 6) * .4; add = (g - .5) * .42 + (h1(k * 3.7 + j * 9.1 + seed) - .5) * .16 
        return dict(mat=np.where(e < LINE * .9, MI["seam"], MI[mat]), add=add)
    return fn


def drum_lit(ch, bw, seed, cx, cy, r, **k):
    base = bricks(ch, bw, seed=seed, **k)
    def fn(R, N, P):
        d = base(R, N * [1, 1, 0], P); q = np.hypot(P[:, 0] - cx, P[:, 1] - cy); a = np.arctan2(P[:, 1] - cy, P[:, 0] - cx); flat = N[:, 2] > .8; w = np.abs(np.mod(a / .42 + seed, 1) - .5) * .42 * q; cut = flat & ((w > .21 * q - LINE) & (q > r * .45) | (np.abs(q - r * .45) < LINE)); d["mat"] = np.where(flat, np.where(cut, MI["mortar"], MI[k.get("mat", "stone")]), d["mat"]); d["add"] = np.where(flat, (sp(P[:, 0] / 2.4, P[:, 1] / 2.0, seed) - .5) * .22 + (h1(np.floor(a / .42 + seed) * 3.1 + (q > r * .45)) - .5) * .12, d["add"]); return d
    return fn


def cloth(ax=0, n=6, amt=.12, seed=0.0):
    """folds: broad soft ridges that wander and never repeat"""
    def fn(R, N, P):
        u = R[:, ax] / 26 * n; v = R[:, 2]; q = vnoise(u * 1.5 + vnoise(u, v / 22, seed + 4) * 1.1, v / 34, seed) ; g = vnoise(R[:, 0] * 3, v * 3, seed + 8); return dict(add=(q - .5) * amt * 3.4 + (g - .5) * .05)
    return fn


def strands(w=1.7, z=1.2, amt=.17, sd=0.0, ax=0):
    """hair, bark and folds: fine uneven lines along the piece instead of stripes"""
    def fn(R, N, P):
        a, b = R[:, ax] + R[:, 1 - ax] * .7, R[:, 2]; q = vnoise(a / w * 1.3 + vnoise(a / 6, b / 6, sd) * 2, b / (w * 4.5), sd) * .26 + vnoise(a / w * 4.2, b / (w * 4), sd + 3) * .40 + vnoise(a / w * 8, b / (w * 3), sd + 7) * .34; return dict(add=(q - .5) * amt * 3.2)
    return fn


def hang(sc, x0, x1, y, z0, z1, mat, name, paint=None, tail=6, wave=1.1, folds=2.0, rag=0.0, seed=1.0, rod=True, old=keng.hang):
    n = len(sc.parts); old(sc, x0, x1, y, z0, z1, mat, name, (lambda f_: (paint or (lambda g: g))(lambda R, N, P: dict(mat=np.full(len(R), MI[mat]), add=np.sin((R[:, 0] - x0) / (x1 - x0) * math.pi * 2 * folds + seed + .9) * .10 + (vnoise(R[:, 0] * 2.4, R[:, 2] * 2.4, seed) - .5) * .07))), tail, wave, folds, rag, seed, rod)


for m_ in (keng, feng, forges, rooms): m_.drum_lit, m_.strands, m_.cloth, m_.hang = drum_lit, strands, cloth, hang
for m_ in (keng, feng, forges, rooms): m_.bricks, m_.worn, m_.grime, m_.planks, m_.bay = bricks, worn, grime, planks, bay
forges.embers = keng.embers = embers
eng.ball.__defaults__ = (1.0, 40, 24); eng.tube.__defaults__ = (18, 1.0, True); eng.curve.__defaults__ = (10,); eng.loft.__defaults__ = (52,); eng.lathe.__defaults__ = (36,); eng.ring.__defaults__ = ("y", 44, 0.0)


def rock(seed, a, b, c, U=44, Vn=26, cuts=13):
    """a stone broken off along flat faces"""
    g = ball(0, 0, 0, 1, 1, 1, 1.0, U, Vn); V = np.array(g[0]); L = np.maximum(np.linalg.norm(V, axis=1), 1e-9); D = V / L[:, None]; r = np.ones(len(V))
    for i in range(cuts):
        z = 2 * float(h1(i * 3.3 + seed)) - 1; t = 2 * math.pi * float(h1(i * 7.7 + seed)); n = np.array([math.sqrt(1 - z * z) * math.cos(t), math.sqrt(1 - z * z) * math.sin(t), z]); d = .70 + .22 * float(h1(i * 5.1 + seed)); k = D @ n; r = np.minimum(r, np.where(k > 1e-3, d / np.maximum(k, 1e-3), 9))
    r = r * (1 + (vnoise(D[:, 0] * 3 + D[:, 1] * 2, D[:, 2] * 3 - D[:, 1], seed) - .5) * .07); return D * r[:, None] * np.array([a, b, c]) * 1.12, g[1]


METAL = {"steel": 1.0, "gold": .9, "brass": .8, "silver": 1.0, "iron": .55, "black": .45, "coin": .8, "steelb": .6, "lead": .4, "glassr": 1.0, "glassg": 1.0, "glassb": 1.0, "shard": 1.0, "water": .7}
CEN = np.array([.0, .245, .425, .63, .86, 1.12])                                            # the light that shows each step of a ladder pure
sharp = lambda: np.array([METAL.get(n, 0.0) for n in eng.NAMES])


def light(s, P, N, gloss, rnd):
    n = len(P); off = P + N * .2; cast = s.stree.ray_cast; V = s.VIEW
    # how shut in it is: one short ray a sample, evened out over the pixel
    z = rnd(1); t = 2 * math.pi * rnd(2); q = np.sqrt(1 - z * z); H = np.column_stack([q * np.cos(t), q * np.sin(t), z]); H = H + N; H /= np.maximum(np.linalg.norm(H, axis=1, keepdims=True), 1e-6); ao = np.ones(n); far = 17.0
    O, HH = off.tolist(), H.tolist()
    for i in range(n):
        d = cast(O[i], HH[i], far)[3]
        if d is not None: ao[i] = (d / far) ** .6
    cold = s.amb * (.25 + .75 * ao); warm = np.zeros(n); shine = np.zeros(n)
    if s.key_i:
        J = s.key + np.column_stack([rnd(5) - .5, rnd(6) - .5, rnd(7) - .5]) * .16; nl = np.maximum(N @ s.key, 0); sh = np.ones(n); JJ = J.tolist()
        for i in np.nonzero(nl > .02)[0]:
            if cast(O[i], JJ[i], 500)[2] is not None: sh[i] = 0
        cold = cold + s.key_i * nl * sh * (.55 + .45 * ao)
    for k, (L, I, r, w, shd) in enumerate(s.lamps):
        rad = min(max(r * .085, 1.2), 9.0); LL = L + np.column_stack([rnd(10 + k * 3) - .5, rnd(11 + k * 3) - .5, rnd(12 + k * 3) - .5]) * 2 * rad; v = LL - P; dist = np.linalg.norm(v, axis=1); u = v / np.maximum(dist, 1e-6)[:, None]
        fall = I / (1 + (dist / r) ** 2); c = np.maximum((N * u).sum(1) * .8 + .2, 0) * fall
        if shd:
            m = np.nonzero(c > .02)[0]; UU = u.tolist(); vis = np.ones(n)
            for i in m:
                if cast(O[i], UU[i], max(dist[i] - 3.0, .1))[2] is not None: vis[i] = .16
            c = c * vis; fall = fall * vis
        h = u + V; h /= np.maximum(np.linalg.norm(h, axis=1, keepdims=True), 1e-6); shine += np.maximum((N * h).sum(1), 0) ** 26 * np.minimum(fall, 1.2) * gloss * .75; c = c * (.6 + .4 * ao)
        if w: warm += c
        else: cold = cold + c
    return cold + warm + shine, warm / np.maximum(cold + warm, 1e-6)


def even(L, own, N, dp, passes=((1, 2), (3, 2), (6, 1))):
    """spreads what the light says over neighbours on the same face (own, N, dp are pictures of the piece, the way it faces and how near it is)"""
    H, W = own.shape
    for e, m in passes:
        A_, w = L.copy(), np.ones((H, W))
        for dy in range(-m, m + 1):
            for dx in range(-m, m + 1):
                if not (dy or dx): continue
                a, b = dy * e, dx * e; ys, xs = slice(max(0, -a), H - max(0, a)), slice(max(0, -b), W - max(0, b)); yt, xt = slice(max(0, a), H - max(0, -a)), slice(max(0, b), W - max(0, -b)); same = (own[ys, xs] == own[yt, xt]) & (own[ys, xs] >= 0); k = same * np.clip((N[ys, xs] * N[yt, xt]).sum(-1) * 4 - 3, 0, 1) * (np.abs(dp[ys, xs] - dp[yt, xt]) < 2.5); A_[ys, xs] += L[yt, xt] * k[..., None]; w[ys, xs] += k
        L = A_ / w[..., None]
    return L


def render(s, x0, y0, x1, y1, outline="0b090d"):
    """columns x0..x1, rows y0..y1 (whole pixels) -> the picture, RGBA"""
    s.build(); W, H = (x1 - x0) * S, (y1 - y0) * S; d = tuple(-s.VIEW); far = s.VIEW * 700; hit = np.full((H, W), -1); pos = np.zeros((H, W, 3)); cast = s.tree.ray_cast
    for r in range(H):
        u = s.R0 - (y0 + (r + .5) / S); b = u * s.UP + far; by, bz = float(b[1]), float(b[2])
        for q in range(W):
            loc, _, idx, _ = cast((x0 + (q + .5) / S, by, bz), d)
            if idx is not None: hit[r, q] = idx; pos[r, q] = loc
    on = hit >= 0; ix = hit[on]; P = pos[on]; o = s.own[ix]; del pos
    a, b, c = (s.V[s.F[ix, k]] for k in range(3)); v0, v1, v2 = b - a, c - a, P - a; d00, d01, d11, d20, d21 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1), (v2 * v0).sum(1), (v2 * v1).sum(1); den = np.maximum(d00 * d11 - d01 * d01, 1e-12); bv, bw = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
    mix = lambda M_: bu[:, None] * M_[s.F[ix, 0]] + bv[:, None] * M_[s.F[ix, 1]] + bw[:, None] * M_[s.F[ix, 2]]
    rest = mix(s.R); sm = np.array([p["smooth"] for p in s.parts])[o]; N = np.where(sm[:, None], mix(s.VN), s.TN[ix]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); N = np.where(((N @ s.VIEW) < 0)[:, None], -N, N)
    mat = np.array([p["mat"] for p in s.parts])[o].copy(); add = np.array([p["boost"] for p in s.parts], float)[o].copy()
    mat2, other = np.zeros(len(P), int), np.zeros(len(P))                                    # a second colour laid over the first, so far (w2)
    for i in np.unique(o):
        fn = s.parts[i]["paint"]
        if fn:
            m = o == i; res = fn(rest[m], N[m], P[m])
            if "mat" in res: mat[m] = res["mat"]
            if "add" in res: add[m] += res["add"]
            if "mat2" in res: mat2[m] = res["mat2"]; other[m] = res["w2"]
    se = np.isin(mat, [MI[n] for n in eng.SELF]); mat = np.where(other > .5, mat2, mat)
    key = np.arange(len(P)) * 1.618 + y0 * 77.7; lum, w = np.zeros(len(P)), np.zeros(len(P)); m = ~se; lum[m], w[m] = light(s, P[m], N[m], sharp()[mat[m]], (lambda k, q=key[m]: h1(q * .7131 + k * 17.77)))
    g_ = lambda v, z=0.0: (lambda M_: (M_.__setitem__(on, v), M_)[1])(np.full((H, W) + np.shape(v)[1:], z)); E_ = even(g_(np.column_stack([lum, lum * w])), g_(np.where(se, -1, o * 1.0), -1.0), g_(N), g_(P @ s.VIEW)); lum = E_[on][:, 0]; w = E_[on][:, 1] / np.maximum(lum, 1e-6)
    t = np.where(se, np.clip(3 + add * 6, 0, 5), np.interp(np.where(se, 0, lum) + add, CEN, np.arange(6.0)))
    for fn, k in getattr(s, "shafts", []): t = np.where(se, t, np.minimum(t + fn(P[:, 0], s.R0 - (P[:, 1] * s.se + P[:, 2] * s.ce)) * k, 5))
    # each pixel: the thing that fills most of it (what glows counts for more), that thing's commonest stuff, and how light that is
    grp = np.array([p["grp"] for p in s.parts]); gi = {g: i for i, g in enumerate(dict.fromkeys(grp))}; go = np.array([gi[g] for g in grp])[o]; ink = np.array([p["ink"] for p in s.parts]); yy, xx = np.nonzero(on); cell = (yy // A) * (W // A) + xx // A; n = (H // A) * (W // A); wt = np.where(se, 1.9, 1.0) * np.where(np.array([p["grp"] == "sky" for p in s.parts])[o], .8, 1.0)
    def most(v, weight):
        """the value of v that weighs most in each pixel"""
        k = cell * 4096 + v; u, inv = np.unique(k, return_inverse=True); q = np.bincount(inv, weight); i = np.lexsort((q, u // 4096)); c = u[i] // 4096; last = np.r_[c[1:] != c[:-1], True]; res = np.full(n, -1); res[c[last]] = u[i][last] % 4096; return res
    G = most(go, wt); inG = (go == G[cell]) * 1.0; OW = most(o, wt * inG + 1e-9); M_ = most(mat, wt * inG + 1e-9); good = inG * (mat == M_[cell]) + 1e-9
    mean = lambda v, q: np.bincount(cell, v * q, n) / np.maximum(np.bincount(cell, q, n), 1e-12); T = np.clip(np.floor(mean(t, good) + .5), 0, 5).astype(int); warm = mean(w, good) > .33; D = mean(P @ s.VIEW, inG + 1e-9); C = eng.COLS.astype(float); img = np.where((warm | np.isin(M_, [MI[q] for q in eng.SELF]))[:, None], C[M_, 0, T], C[M_, 1, T])
    h_, w_ = H // A, W // A; img, G, OW, D = img.reshape(h_, w_, 3), G.reshape(h_, w_), OW.reshape(h_, w_), D.reshape(h_, w_); blk = np.zeros((h_, w_), bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): sh = lambda M_, f_: np.pad(M_, 1, constant_values=f_)[1 + dy:h_ + 1 + dy, 1 + dx:w_ + 1 + dx]; O2, D2, G2 = sh(OW, -1), sh(D, -1e9), sh(G, -1); blk |= (O2 >= 0) & (G2 != G) & ink[O2] & (D2 > D + 1.2)
    img = np.where(blk[..., None], np.array(rgb(outline), float) * .8 + img * .10, img)
    for art, sx, sy, pal in getattr(s, "stamps", []):
        if len(art) > 1: art, sx, sy = [art[1][1:2]], sx + 1, sy + 1                         # a twinkle is one pixel here
        for i, ch in enumerate(art[0]):
            if ch in ". " or (i == 1 and len(art[0]) == 2): continue
            j_, i_ = int((sy - y0) // B), int((sx - x0) // B) + (0, 1, 2, 2)[i]
            if 0 <= j_ < h_ and 0 <= i_ < w_: img[j_, i_] = rgb(pal[ch])
    return np.dstack([np.clip(img, 0, 255).round().astype(np.uint8), np.full((h_, w_), 255, np.uint8)])


def bands(fn, W, H, X0, name, elev=25.0):
    A_ = sys.argv[sys.argv.index("--") + 1:]; k, of = map(int, A_[1].split("/")) if len(A_) > 1 and "/" in A_[1] else (0, 1); sc = Scene(elev); fn(sc, ph=0); a, b = (H // B * i // of * B for i in (k, k + 1)); png(os.path.join(OUT, f"_{name}_{k:02d}.png"), render(sc, X0, a - B, X0 + W, b + B)[1:-1])
