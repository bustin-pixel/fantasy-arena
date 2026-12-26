"""The forge mockups' engine: the shop's (../grubbins/eng.py) plus forge materials, limbs and hammers."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grubbins"))
import eng
from eng import *

eng.M.update({
    "flesh":  ("1c0d10 3b1b17 673426 95553a c08258 e8b487", "15111a 2a212c 473a43 6b5960 94807e bda9a0"),
    "sooty":  ("170b0e 311715 572b20 7e4530 a86b48 d39b70", "120f17 241d28 3d333d 5c4d55 806f6f a69590"),
    "beard":  ("1d1819 3a3131 645654 938279 c0ae9c ebdfc8", "191a22 30323e 4f5360 747986 9ca1aa c9ccce"),
    "shirt":  ("100e15 1f1d28 383645 58545f 7f7474 ab9a8a", "0d0e16 191d2a 2b3244 434d62 616d83 8592a4"),
    "hide":   ("120a0a 28160f 47291a 6b4125 94613a bd8a5a", "0f0b11 1e181e 33292e 4c4042 685a59 867771"),
    "black":  ("0a090d 16151b 27262e 3d3c45 5c5a60 8b8480", "0a0b10 13151d 1f232e 303644 475060 657084"),
    "brass":  ("190e0d 38210f 634116 93682a c49b4c ecd08c", "15111a 2a232a 473d3a 6c604c 948867 beb48f"),
    "brick":  ("12090b 28120f 48201a 6e3426 995238 c67f56", "0f0b12 1d161f 31252f 483a43 63545a 807174"),
    "ash":    ("0d0b0e 1c181b 332c2e 504544 74665e 9d8b7b", "0b0b10 17181f 272932 3c3f4a 565b67 747a86"),
    "water":  ("081018 10202c 1d3a48 326070 5b96a0 b9e2dc", "081018 101f30 1c3850 2f5a7a 5b8cab b4d8e4"),
    "hot":    ("9c2c0c d9540f f58a1e ffc04a ffe58e fffbe2", None),
    "lava":   ("7a1f0c b8380e e8691a ffa632 ffd76a fff4c4", None),
    "fire":   ("5a1a0c 9c3510 dc6418 f79a2c ffcf62 fff3c0", None),
})
eng.NAMES[:] = list(eng.M)
eng.MI.update({n: i for i, n in enumerate(eng.NAMES)})
eng.COLS = np.zeros((len(eng.NAMES), 2, 6, 3), np.uint8)
for _n, (_w, _c) in eng.M.items():
    eng.COLS[MI[_n], 0] = [rgb(c) for c in _w.split()]; eng.COLS[MI[_n], 1] = [rgb(c) for c in (_c or _w).split()]
eng.SELF = ("flame", "ember", "hot", "lava", "fire")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
v3 = lambda *p: np.array(p[0] if len(p) == 1 else p, float)
unit = lambda v: v3(v) / max(np.linalg.norm(v), 1e-9)


class Fig:
    """A frame to hang parts on: where it is, which way it is turned."""
    def __init__(s, sc, at=(0, 0, 0), R=None, grp="smith"): s.sc, s.at, s.R, s.grp = sc, v3(at), np.eye(3) if R is None else R, grp
    def sub(s, at, R=None): return Fig(s.sc, s.w(at), s.R if R is None else s.R @ R, s.grp)
    def w(s, *p): return s.at + s.R @ v3(*p)
    def add(s, geo, mat, name, smooth=True, paint=None, **k):
        k.setdefault("ink", True); s.sc.add(move(geo, *s.at, R=s.R), mat, k.pop("grp", s.grp), name, smooth, paint, k.pop("rest", geo[0]), **k)


def ik(S, H, a, b, pole):
    """shoulder, hand, two bone lengths -> the elbow, bent towards pole; the hand is pulled in if it is out of reach"""
    S, H = v3(S), v3(H); d = H - S; L = np.linalg.norm(d); m = a + b - .3
    if L > m: d *= m / L; H = S + d; L = m
    u = d / L; p = v3(pole) - u * (v3(pole) @ u); p = unit(p); c = (a * a + L * L - b * b) / (2 * a * L); c = max(-1, min(1, c))
    return S + u * a * c + p * a * math.sqrt(1 - c * c), H


def basis(u, s):
    """columns: across, strike, along. u = along the haft towards the head, s = the way the face points"""
    u = unit(u); s = v3(s); s = unit(s - u * (s @ u)); return np.column_stack([np.cross(s, u), s, u])


def fist(sc, p, u, mat="flesh", r=4.4, grp="smith", tag="", n=None):
    """a hand closed round a haft that runs along u; the fingers lie on the side we see"""
    u = unit(u); n = sc.VIEW if n is None else v3(n); n = unit(n - u * (n @ u)); w = Fig(sc, p, np.column_stack([np.cross(n, u), n, u]), grp)
    w.add(ball(0, -.4, 0, r, r * .92, r * 1.12), mat, f"palm{tag}", line=1.0)
    for i in range(4): w.add(tube([(-r * .92, r * .15, (i - 1.5) * r * .50), (-r * .15, r * 1.02, (i - 1.5) * r * .52), (r * .72, r * .62, (i - 1.5) * r * .50)], r * .30, 7), mat, f"fing{tag}{i}", line=.3, boost=.05)


def limb(sc, S, E, H, r, mats, grp="smith", tag="", paint=(None, None), line=1.6):
    """upper arm and forearm; r = (shoulder, elbow, forearm, wrist)"""
    S, E, H = map(v3, (S, E, H)); f = Fig(sc, grp=grp)
    f.add(tube([S, S * .5 + E * .5 + (E - S) * 0, E], lambda t: r[0] + (r[1] - r[0]) * t + math.sin(math.pi * t) * r[0] * .12, 14, bend=False), mats[0], f"uarm{tag}", paint=paint[0], line=line)
    f.add(ball(*E, r[1] * 1.02, r[1] * 1.02, r[1] * 1.02), mats[1], f"elbow{tag}", line=3)
    f.add(tube([E, E * .68 + H * .32, E * .3 + H * .7, H], lambda t: np.interp(t, [0, .32, .7, 1], [r[1], r[2], (r[2] + r[3]) / 2, r[3]]), 14, bend=False), mats[1], f"farm{tag}", paint=paint[1], line=line)


def strands(w=1.7, wob=1.2, amt=.17, seed=0.0, ax=0):
    """hair: locks running down, each its own tone"""
    def fn(R, N, P):
        x = R[:, ax] + np.sin(R[:, 2] * .38 + seed) * wob * .6; k = np.floor(x / w + 50); t = h1(k * 5.31 + seed); q = h1(k * 2.9 + np.floor((R[:, 2] + h1(k) * 9) / 7.0) * 7.7 + seed)
        return dict(add=np.where(t > .68, amt, np.where(t < .3, -amt, 0.0)) + np.where(q > .8, .10, np.where(q < .18, -.10, 0.0)))
    return fn


def grime(amt=.13, size=2.4, at=.80, seed=1.0):
    def fn(R, N, P):
        t = h1(np.floor(R[:, 0] / size) * 3.7 + np.floor(R[:, 2] / size) * 8.9 + np.floor(R[:, 1] / size) * 5.3 + seed); return dict(add=np.where(t > at, -amt, 0.0))
    return fn


def worn(seed=1.0, amt=.12):
    """beaten iron: flat hammer marks and a few bright nicks"""
    def fn(R, N, P):
        a = h1(np.floor(R[:, 0] / 3.1) * 3.1 + np.floor(R[:, 1] / 3.1) * 5.9 + np.floor(R[:, 2] / 3.1) * 9.7 + seed); return dict(add=np.where(a > .90, amt, np.where(a < .14, -amt * .9, 0.0)))
    return fn


def lerp_keys(keys, t):
    """keys: [(time, ease, {name: value})]; ease: 's' smooth, 'i' speeding up, 'o' slowing down, 'l' straight, 'c' carried through (a run of them never stops at a key)"""
    i = max(j for j, k in enumerate(keys) if k[0] <= t + 1e-9); a = keys[i]
    if i == len(keys) - 1: return {k: (v3(v) if isinstance(v, (tuple, list)) else v) for k, v in a[2].items()}
    b = keys[i + 1]
    if b[1] == "c":                                                                          # a curve through the keys: it leaves each at the speed it came
        val = lambda j, n: v3(keys[j][2][n]) if isinstance(keys[j][2][n], (tuple, list)) else keys[j][2][n]
        run = lambda j: 0 < j < len(keys) - 1 and keys[j][1] == "c" and keys[j + 1][1] == "c"
        speed = lambda j, n: (val(j + 1, n) - val(j - 1, n)) / (keys[j + 1][0] - keys[j - 1][0]) if run(j) else val(j, n) * 0.0
        d = b[0] - a[0]; k = min(max((t - a[0]) / d, 0.0), 1.0); w = (2 * k ** 3 - 3 * k * k + 1, k ** 3 - 2 * k * k + k, 3 * k * k - 2 * k ** 3, k ** 3 - k * k)
        return {n: val(i, n) * w[0] + speed(i, n) * d * w[1] + val(i + 1, n) * w[2] + speed(i + 1, n) * d * w[3] for n in b[2]}
    k = min(max((t - a[0]) / (b[0] - a[0]), 0.0), 1.0); e = {"s": k * k * (3 - 2 * k), "i": k ** 1.9, "o": 1 - (1 - k) ** 1.9, "l": k}[b[1]]; out = {}
    for n in b[2]:
        p, q = a[2][n], b[2][n]
        out[n] = (v3(p) * (1 - e) + v3(q) * e) if isinstance(p, (tuple, list)) else p + (q - p) * e if not isinstance(p, str) else (p if k < .5 else q)
    return out


def anvil(sc, at, s=1.0, grp="anvil", flip=1, stump=0.0, R=None, mat="iron"):
    f = Fig(sc, at, np.eye(3) if R is None else R, grp); g = lambda geo: move(geo, s=s); x = lambda a, b: (min(a * flip, b * flip), max(a * flip, b * flip))
    top = lambda R, N, P: dict(mat=np.where(R[:, 2] > -.6 * s, MI["steel"], MI[mat]), add=np.where(R[:, 2] > -.6 * s, .02, 0) + worn(3)(R, N, P)["add"])
    f.add(g(box(*x(-13, 18), -6.5, 6.5, -7.5, 0)), mat, "face", False, top, boost=.05)
    f.add(g(tube([(-12.5 * flip, 0, -4.2), (-19 * flip, 0, -3.8), (-26 * flip, 0, -2.6), (-31 * flip, 0, -1.2)], lambda t: 5.4 * (1 - t) ** .62 + .5, 12, bend=False)), mat, "horn", True, worn(5), boost=.09, line=.5)
    f.add(g(loft([(-20, 11, 6.2, 0, 0, 3.2), (-16, 8.0, 4.8, 0, 0, 3.0), (-11, 8.4, 5.0, 0, 0, 3.0), (-7.4, 12.5, 6.0, 1 * flip, 0, 3.4)])), mat, "waist", True, worn(7), line=.7)
    f.add(g(box(-15, 15, -8, 8, -25, -19.6, 0)), mat, "foot", False, worn(9), line=.6, boost=.02)
    if stump:
        def rings(R, N, P):
            top = R[:, 2] > -25 * s - .3; r = np.hypot(R[:, 0], R[:, 1]); return dict(add=np.where(top, np.where(np.mod(r, 3.2) < 1, -.12, .10), np.where(h1(np.floor(np.arctan2(R[:, 1], R[:, 0]) * 9)) > .7, -.13, 0.0)))
        f.add(g(loft([(-25 - stump, 20, 14, 0, 0, 2.2), (-25, 18.5, 13, 0, 0, 2.2)])), "wood2", "stump", False, rings, line=.5, boost=.04)
        f.add(g(loft([(-25 - stump * .72, 20.4, 14.4, 0, 0, 2.2), (-25 - stump * .46, 20.0, 14.0, 0, 0, 2.2)])), "iron", "hoop", False, line=.5)
    return f


def hammer(sc, hold, u, s, back=4.0, L=20.0, head=(5.2, 7.4, 4.6), grp="hammer", hmat="black", r=1.5, band=True):
    """hold = where the (upper) hand grips. head = (half width, half length along the strike, half height along the haft). Returns the middle of the head."""
    f = Fig(sc, hold, basis(u, s), grp); a, b, c = head
    f.add(tube([(0, 0, -back), (0, 0, L + c * .4)], r, 9, bend=False), "wood", "haft", paint=lambda R, N, P: dict(add=np.where(np.mod(R[:, 2] + 40, 5.2) < 1.0, -.16, .04)))
    f.add(ball(0, 0, -back, r * 1.45, r * 1.45, r * 1.2, U=10, Vn=8), "iron", "butt")
    f.add(box(-a, a, -b * .62, b * .62, L - c, L + c), hmat, "hhead", False, worn(11), boost=.10)
    for q in (-1, 1): f.add(move(loft([(0, a * 1.16, c * 1.18, 0, 0, 3.4), (b * .40, a * 1.16, c * 1.18, 0, 0, 3.4)], 20), 0, q * b * .60 if q < 0 else b * .60 + b * .40, L, R=rot("x", 90)) if q > 0 else move(loft([(0, a * 1.16, c * 1.18, 0, 0, 3.4), (b * .40, a * 1.16, c * 1.18, 0, 0, 3.4)], 20), 0, -b * .60, L, R=rot("x", 90)), "iron", f"hface{q}", False, worn(13 + q), line=.5, boost=.10)
    if band: f.add(box(-a - .5, a + .5, -1.2, 1.2, L - c - .5, L + c + .5), "brass", "hband", False, line=.4, boost=.04)
    return f.w(0, 0, L)


def billet(sc, at, R=None, L=9.0, heat=1.0, grp="billet"):
    f = Fig(sc, at, np.eye(3) if R is None else R, grp)
    f.add(box(-L, L, -2.6, 2.6, 0, 3.2), "hot", "billet", False, lambda R, N, P: dict(add=np.clip(.36 * heat - np.abs(R[:, 0]) / L * .42 + np.where(N[:, 2] > .5, .06, -.16), -.5, .34)), cast=False)
