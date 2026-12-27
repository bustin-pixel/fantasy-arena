"""The mimic: the treasure room's own chest, hung between two arms and two legs far too long for it.

  blender -b --factory-startup -P tools/blender-sprites/mimic/mimic.py -- [--suits silver,gold,arcane,dragon] [--dirs s,e]
      [--clips still,idle,walk,attack,death,wake,tongue,shut,spit,crawl,pounce,arms,hands] [--out DIR]

The chest is ../chests/tiers.py's model and paint (chestbody.py, copied), ray-cast on the very same pixel grid, so that shut on the
floor it IS that chest. The rest is built anew for every frame from a pose (poses.py): joints in sprite pixels, body space,
-y in front, +x its left, z up; the bones keep their length, the elbows and knees are solved. The figure turns under a camera
and a light that never move; nothing is mirrored.

HOW IT DOES NOT FLICKER  The chest only ever moves by whole pixels, and is held at one angle through idle and steps through few in the
walk; hands and feet that stand on the floor are the same geometry frame after frame; the eyes are stamped, one shape, on a fixed place.
"""
import json, math, os, sys, time
import numpy as np
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from geo import ball, png, rgb

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: ARGV[ARGV.index(n) + 1] if n in ARGV else d
ALL_DIRS = dict(s=0, se=45, e=90, ne=135, n=180, nw=225, w=270, sw=315)
K, PX = 4, 40.0
C30, S30 = math.cos(math.radians(30)), 0.5
UP, VIEW = np.array([0, S30, C30]), np.array([0, -C30, S30])
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)
SKIN_OUT, V3 = "1a1118", lambda *a: np.array(a, float)
EYE_C, EYE_H, EYE_D = "f4ffd6", "b6d987", "5d6f3f"
nz = lambda q: q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)


def rot(ax, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def ypr(y, p, r): return rot("z", y) @ rot("y", r) @ rot("x", p)          # +pitch leans forward, +roll towards its left


def suit(tier):
    """The chest of one suit: every part, laid out once."""
    src = open(os.path.join(HERE, "chestbody.py"), encoding="utf8").read()
    ns = {"TIER": tier, "__name__": "chest_" + tier}
    exec(compile(src, "chestbody.py", "exec"), ns)
    ns["build"]()
    P = ns["PARTS"]; off = 0; V, F, own = [], [], []
    for i, p in enumerate(P):
        V.append(p["V"] * PX); F.append(np.array(p["F"]) + off); own += [i] * len(p["F"]); off += len(p["V"])
    ns.update(V=np.vstack(V), F=np.vstack(F), own=np.array(own), vlid=np.concatenate([np.full(len(p["V"]), p["lid"]) for p in P]),
              vtooth=np.concatenate([np.full(len(p["V"]), p["name"] == "tooth") for p in P]), vfold=np.concatenate([np.full(len(p["V"]), p["name"] == "tooth" and p["V"][:, 1].min() > ns["YF"] - 0.02) for p in P]), HBp=ns["HB"] * PX, YFp=ns["YF"] * PX,
              vhorn=np.concatenate([np.full(len(p["V"]), p["name"] in ("horn", "talon")) for p in P]))
    return ns


# ---------------------------------------------------------------- the limbs ---
class Geo:
    """What is not the chest, in body space, sprite pixels. Each piece has a group (its line runs between groups) and a region."""
    def __init__(s): s.V, s.F, s.L, s.own, s.meta, s.n = [], [], [], [], [], 0

    def add(s, V, F, reg, grp, L=None, thin=False):
        V = np.asarray(V, float)
        s.V.append(V); s.F.append(np.asarray(F, int) + s.n); s.L.append(np.zeros((len(V), 3)) if L is None else L)
        s.own += [len(s.meta)] * len(F); s.meta.append((reg, grp, thin)); s.n += len(V)

    def sweep(s, path, r, reg, grp, seg=8, flat=1.0, side=None, thin=False, caps=True):
        """A tube along a path; r(q) half-widths, flat = thickness against width, side = which way is wide."""
        P = np.array(path, float); n = len(P); V, L = [], []
        T = nz(np.gradient(P, axis=0)); prev = None
        for i in range(n):
            t = T[i]; ref = np.array(side, float) if side is not None else (prev if prev is not None else (V3(1, 0, 0) if abs(t[0]) < 0.8 else V3(0, 1, 0)))
            a = nz(ref - t * (ref @ t)); prev = a; b = np.cross(t, a); q = i / (n - 1); rr = r(q) if callable(r) else r
            for k in range(seg):
                u = 2 * math.pi * k / seg; V.append(P[i] + rr * (math.cos(u) * a + flat * math.sin(u) * b)); L.append((q, math.cos(u), math.sin(u)))
        F = []
        for i in range(n - 1):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg; F += [(a, b, b + seg), (a, b + seg, a + seg)]
        if caps:
            for e, i in ((0, 0), (1, n - 1)):
                c = len(V); V.append(P[i] + T[i] * (r(e) if callable(r) else r) * (0.6 if e else -0.6)); L.append((e, 0, 0))
                for k in range(seg): F.append((c, i * seg + k, i * seg + (k + 1) % seg))
        s.add(V, F, reg, grp, np.array(L), thin)

    def knob(s, c, r, reg, grp, sc=(1, 1, 1), thin=False):
        V, F = ball(c[0], c[1], c[2], r * sc[0], r * sc[1], r * sc[2], 1.0, 10, 7); s.add(V, F, reg, grp, None, thin)


def curve(pts, n=5):
    """A smooth line through the points."""
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-2]])


def solve(A, B, l1, l2, pole):
    """The joint between two bones of these lengths, bulging towards pole."""
    d = B - A; D = np.linalg.norm(d); u = d / max(D, 1e-6); D_ = min(max(D, abs(l1 - l2) + 0.5), l1 + l2 - 0.3)
    x = (D_ ** 2 + l1 ** 2 - l2 ** 2) / (2 * D_); h = math.sqrt(max(l1 ** 2 - x ** 2, 0)); p = np.array(pole, float); p = nz(p - u * (p @ u))
    return A + u * x * (D / D_) + p * h


LA, LB, LC, LT, LS = 30.0, 43.0, 40.0, 38.0, 38.0          # upper arm, the two forearms, thigh, shin


def bone(G, A, B, ra, rb, grp, mus=0.6, bow=0.03):
    """Skin over a long bone: a bowed line, a lean calf of muscle in its first half, nothing but bone after it."""
    u = nz(B - A); b = np.cross(u, V3(0, 1, 0.3)); L = np.linalg.norm(B - A)
    G.sweep([A + (B - A) * q + b * bow * L * math.sin(math.pi * q) for q in np.linspace(0, 1, 13)],
            lambda q: ra + (rb - ra) * q - 0.45 * math.sin(math.pi * q) + mus * math.exp(-((q - 0.30) / 0.15) ** 2), "skin", grp)


def joint(G, A, J, B, r, grp):
    """An elbow or a knee: two knobs of bone side by side, the point of it standing out."""
    u, v = nz(J - A), nz(B - J); o = u - v; o = nz(o) if np.linalg.norm(o) > 0.05 else V3(0, 1, 0)
    G.knob(J, r, "skin", grp); G.knob(J + o * r * 0.62, r * 0.66, "skin", grp); G.knob(J + v * r * 1.1, r * 0.86, "skin", grp)


def digit(G, pts, grp, r0=1.35, r1=0.95, nail=3.2):
    """One finger or toe through these points, the last of it a black nail."""
    C = curve(pts, 4); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); cut = L[-1] - nail
    i = max(1, int(np.searchsorted(L, cut))); t = (cut - L[i - 1]) / max(L[i] - L[i - 1], 1e-6); M = C[i - 1] + (C[i] - C[i - 1]) * t
    G.sweep(np.vstack([C[:i], M]), lambda q: r0 + (r1 - r0) * q, "digit", grp, 6, thin=True)
    G.sweep(np.vstack([M, C[i:]]) if len(C) - i > 1 else np.array([M, (M + C[-1]) / 2, C[-1]]), lambda q: 1.15 * (1 - 0.6 * q), "nail", grp, 6, thin=True)


FAN = [(-46, 13.0), (-20, 16.5), (4, 17.0), (28, 14.5)]    # fingers of a hand that stands on the floor: which way, how far


def hand(G, W, h, s, grp):
    """h = ("floor", yaw, tap) standing on its fingertips | ("free", way, back, spread, (three curls))"""
    if h[0] == "floor":
        yaw, tap = h[1], h[2] if len(h) > 2 else {}
        fl = h[3] if len(h) > 3 else 0.0                                   # how flat it lies
        k = V3(W[0], W[1], h[4] if len(h) > 4 else 0.0); top = W[2] - 3.0
        fwd = lambda a: rot("z", yaw * s + a * s) @ V3(0, -1, 0)
        c = V3(W[0], W[1], max(top - 2.5, k[2] + 3.0)) + fwd(0) * 1.6
        G.knob(c, 3.3, "skin", grp, (1.12, 1.12, 0.92))
        for i, (a, R) in enumerate(FAN):
            d, up = fwd(-a), tap.get(i, 0.0); zk = max(9.5 - fl * 6, 3.4)
            digit(G, [c + d * 2.0, k + d * R * 0.50 + V3(0, 0, zk), k + d * R * 0.84 + V3(0, 0, zk * 0.55 + up * 0.6), k + d * R + V3(0, 0, 0.8 + up)], f"{grp}f{i}")
        d = fwd(98); digit(G, [c + d * 1.8, k + d * 5.4 + V3(0, 0, max(7.0 - fl * 4, 3)), k + d * 8.6 + V3(0, 0, 0.8)], f"{grp}f4", 1.4, 1.0)
        return
    _, way, back, spread, curl = h[:5]; big = h[5] if len(h) > 5 else 1.0
    d, n = nz(V3(*way)), V3(*back); n = nz(n - d * (n @ d)); b = np.cross(d, n) * s                # b: towards the little finger ... thumb is at -b
    G.sweep([W - d * 0.5, W + d * 2.5 * big, W + d * 5.0 * big, W + d * 7.0 * big], lambda q: big * (2.0 + 1.9 * math.sin(math.pi * min(q * 0.75, 0.6))), "skin", grp, 8, 0.62, side=b)
    for i, (o, a, l) in enumerate(((-3.0, -20, 0.92), (-1.0, -6, 1.06), (1.1, 7, 1.0), (3.0, 21, 0.84))):
        p = W + d * 6.2 * big + b * o * big; f = nz(d * math.cos(math.radians(a * spread)) + b * math.sin(math.radians(a * spread))); q = [p]; ang = 0.0
        for c_, len_ in zip(curl, (6.4, 5.2, 4.6)):
            ang += math.radians(c_); q.append(q[-1] + (f * math.cos(ang) - n * math.sin(ang)) * len_ * l * big)
        digit(G, q, f"{grp}f{i}", 1.35 * max(1, big * .95), 0.95 * max(1, big * .95), 3.2 * big)
    f = nz(d * 0.55 - b * 0.85 * max(spread, 0.6)); p = W + d * 1.8 * big - b * 2.2 * big
    digit(G, [p, p + f * 5.0 * big - n * 0.6, p + nz(f + d * 0.6 - n * 0.02 * curl[1]) * 9.5 * big], f"{grp}f4", 1.4, 1.0, 3.0 * big)


def foot(G, A, yaw, pitch, s, grp):
    """A long bare foot; A = the ankle, 5 above the sole when it is flat. pitch: toes down."""
    M = rot("z", yaw * s) @ rot("x", pitch); at = lambda x, y, z: A + M @ V3(x * s, y, z)
    G.knob(at(0, 0, 0), 2.7, "skin", grp)
    G.sweep([at(0, 3.6, -2.9), at(0, 1.0, -2.2), at(0, -4.0, -2.5), at(0, -8.0, -3.1), at(0, -10.0, -3.3)], lambda q: 2.0 + 0.9 * q, "skin", grp, 8, 0.72, side=M @ V3(1, 0, 0))
    for i, (x, sp, l) in enumerate(((-2.4, -16, 7.0), (-0.8, -4, 7.4), (0.9, 7, 6.8), (2.4, 19, 5.8))):
        a = math.radians(sp); q = lambda t, z: at(x + math.sin(a) * t, -9.0 - math.cos(a) * t, z)
        digit(G, [q(0, -3.0), q(l * 0.5, -2.0), q(l, -4.2)], f"{grp}f{i}", 1.25, 0.95, 2.4)


def limbs(P, Mb):
    G = Geo(); inb = lambda x, y, z: Mb[:3, :3] @ V3(x, y, z) + Mb[:3, 3]
    for side, s in (("R", -1), ("L", 1)):
        a = P["arm" + side]
        if a:
            g = "arm" + side; m = V3(s, 1, 1); W = V3(*a["w"]) * m
            if a.get("mode") == "fingers":                                    # only what feels out from under the box
                for i, (dx, dy, l) in enumerate(a["f"]):
                    p = W + V3(0, dy, 0)
                    digit(G, [p, p + V3(s * l * .35, dx * .3, 2.6), p + V3(s * l * 0.72, dx * .8, 2.2), p + V3(s * l, dx, 0.8 - p[2])], f"{g}f{i}")
                continue
            S0, S = inb(s * 12, 1, -2.2), inb(s * a.get("sx", 24.5), a.get("sy", 1), a.get("sz", -1.8))
            if "e1" in a: E1, E2, W = V3(*a["e1"]), V3(*a["e2"]), V3(*a["w"])         # every joint told, in the room's own left and right
            else: E1 = S + nz(V3(*a["d1"]) * m) * LA; E2 = solve(E1, W, LB, LC, V3(*a["pole"]) * m)
            G.sweep([S0, (S0 + S) / 2, S], 2.4, "skin", g); G.knob(S, 3.2, "skin", g)
            bone(G, S, E1, 2.5, 2.2, g, 0.5, 0.04 * s); joint(G, S, E1, E2, 2.7, g)
            bone(G, E1, E2, 2.2, 1.9, g, 0.7, -0.05 * s); joint(G, E1, E2, W, 2.5, g)
            bone(G, E2, W, 2.0, 1.6, g, 0.5, 0.04 * s); G.knob(W, 2.1, "skin", g)
            hand(G, W, a["hand"], s, g)
    for side, s in (("R", -1), ("L", 1)):
        l = P["leg" + side]
        if l:
            g = "leg" + side; m = V3(s, 1, 1); A = V3(*l["a"]) * m; hx = l.get("hx", 9)
            H0, H = inb(s * min(6, hx), 3, -1.5), inb(s * hx, l.get("hy", 3), l.get("hz", -1.8))
            if "kn" in l: Kn, A = V3(*l["kn"]), V3(*l["a"])
            else: Kn = solve(H, A, LT, LS, V3(*l["pole"]) * m)
            G.sweep([H0, (H0 + H) / 2 + V3(0, 0, 0.01), H], 3.0, "skin", g); G.knob(H, 3.3, "skin", g)
            bone(G, H, Kn, 2.9, 2.3, g, 0.8, 0.05 * s); joint(G, H, Kn, A, 3.1, g)
            bone(G, Kn, A, 2.4, 1.7, g, 0.9, -0.05 * s)
            foot(G, A, l.get("yaw", 14), l.get("pitch", 0), s, g)
    if P.get("tongue"):
        t = P["tongue"]; w = P.get("tw", 5.4); C = curve([inb(*p) for p in t], 5)
        G.sweep(C, lambda q: w * (0.86 + 0.24 * math.sin(math.pi * min(q * 1.2, 1))) * (1 if q < 0.82 else max(math.sqrt(max(1 - ((q - 0.82) / 0.18) ** 2, 0)), 0.18)), "tongue", "tongue", 12, 0.46, side=Mb[:3, :3] @ V3(1, 0, 0))
    if P.get("coins"):
        for i in range(26):                                                  # a mouthful, pressed up against the teeth
            h_ = lambda k: (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1
            x, y, z = -17 + 34 * ((i + 0.5) / 26), -6.6 + 3.4 * h_(1), 17.0 + 7.0 * h_(2) * P["coins"]
            c = inb(x, y, z); G.knob(c, 2.7, "coin", f"coin{i}", (1, 0.7, 1))
    return G


# ---------------------------------------------------------------- the camera ---
def shoot(S, P, d, cell, vs, bright=0):
    """One frame: the pose P of the suit S from the side d. vs = how many rows this view is pushed down. -> picture, points"""
    ax, OR = cell / 2, cell - 14 + vs; Y = rot("z", ALL_DIRS[d] if isinstance(d, str) else d)
    HB, YF = S["HBp"], S["YFp"]
    Rb = ypr(*P["rot"]); c = V3(0, 0, 12.0); t = V3(*P["box"]) + c - Rb @ c
    w = Y @ (t + Rb @ V3(0, 0, 0)); col, row = w[0], w[1] * S30 + w[2] * C30              # the chest stands on whole pixels, always
    t = t + Y.T @ (V3(1, 0, 0) * (round(col) - col) + UP * (round(row) - row))
    Mb = np.eye(4); Mb[:3, :3] = Rb; Mb[:3, 3] = t
    hinge = V3(0, -YF, HB); Q = S["V"].copy(); lid = S["vlid"]; sw = P.get("swell", 0.0)
    if sw: Q = (Q - V3(0, 0, 12)) * V3(1 + sw, 1 + sw, 1 + sw * 0.8) + V3(0, 0, 12)
    LM = rot("x", -P["lid"])
    if P.get("lidoff"):                                                       # broken off: it lies by itself (place, turn), its own middle lip on the place
        pos, ang = P["lidoff"]; RL = ypr(*ang); lp = V3(*pos)
        w = Y @ (lp); lp = lp + Y.T @ (V3(1, 0, 0) * (round(w[0]) - w[0]) + UP * (round(w[1] * S30 + w[2] * C30) - w[1] * S30 - w[2] * C30))
        QL = (Q[lid] - V3(0, 0, HB)) @ RL.T + lp
    else:
        QL = ((Q[lid] - hinge) @ LM.T + hinge) @ Rb.T + t
    B = Q @ Rb.T + t; B[lid] = QL
    if P.get("lidoff"): h = S["vhorn"]; B[h, 2] = np.maximum(B[h, 2], 3.0)                   # the dragon lid lies on its horns: what would stick into the floor lies flat on it
    if not P.get("teeth", True): B[S["vtooth"]] = [0, 0, -4000]
    elif P["lid"] < 50 and not P.get("lidoff"):                               # the inner teeth lie back while the mouth is nearly shut: a dark slit, tips, two eyes
        k = 0.30 + 0.70 * min(max((P["lid"] - 16) / 34, 0), 1); z0 = HB
        for m, up in ((S["vfold"] & ~lid, True), (S["vfold"] & lid, False)):
            Z = Q[m].copy(); Z[:, 2] = z0 + (Z[:, 2] - z0) * k
            B[m] = Z @ Rb.T + t if up else ((Z - hinge) @ LM.T + hinge) @ Rb.T + t
    G = limbs(P, Mb)
    nc, fc = len(B), len(S["F"]); np_c = len(S["PARTS"])
    V = np.vstack([B] + G.V) @ Y.T / PX; RV = np.vstack([S["V"] / PX] + G.L)
    F = np.vstack([S["F"]] + [f + nc for f in G.F]); own = np.concatenate([S["own"], np.array(G.own, int) + np_c]) if G.own else S["own"]
    return cast(S, V, RV, F, own, G.meta, fc, P, ax, OR, cell, bright) + (Mb, Y, OR)


def cast(S, V, RV, F, own, meta, fc, P, ax, OR, cell, bright):
    RN, RI, COL, METAL, BAND = S["RN"], S["RI"], S["COL"], S["METAL"], S["RI"][S["BAND"]]
    parts, np_c = S["PARTS"], len(S["PARTS"]); np_ = np_c + len(meta)
    Fl = F.tolist(); tree = BVHTree.FromPolygons(V.tolist(), Fl); shade = BVHTree.FromPolygons(V.tolist(), Fl[:fc]) if fc else None
    def normals(Q):
        A = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); N = np.zeros_like(Q)
        for k in range(3): np.add.at(N, F[:, k], A)
        return nz(A), nz(N)
    TN, VN = normals(V); TR, VR = normals(RV)
    # where to look at all: near the corners of the triangles (the big faces of the chest: their boxes)
    pc, pr = ax + V[:, 0] * PX, OR - (V[:, 1] * S30 + V[:, 2] * C30) * PX; want = np.zeros((cell, cell), bool)
    a_, b_, c_ = F.T; lo = np.floor(np.stack([np.minimum.reduce([pc[a_], pc[b_], pc[c_]]), np.minimum.reduce([pr[a_], pr[b_], pr[c_]])], 1)).astype(int); hi = np.ceil(np.stack([np.maximum.reduce([pc[a_], pc[b_], pc[c_]]), np.maximum.reduce([pr[a_], pr[b_], pr[c_]])], 1)).astype(int)
    for (x0, y0), (x1, y1) in set(zip(map(tuple, lo.tolist()), map(tuple, hi.tolist()))):
        if y0 < cell and y1 >= 0: want[max(y0, 0):max(y1, 0) + 1, max(x0, 0):max(x1, 0) + 1] = True
    N = cell * K; hit = np.full((N, N), -1); dep = np.zeros((N, N)); pos = np.zeros((N, N, 3)); d = tuple(-VIEW)
    rr, qq = np.nonzero(np.repeat(np.repeat(want, K, 0), K, 1))
    O = ((qq + 0.5) / K - ax)[:, None] / PX * V3(1, 0, 0) + ((OR - (rr + 0.5) / K) / PX)[:, None] * UP + VIEW * 9
    rc = tree.ray_cast
    for r, q, o in zip(rr.tolist(), qq.tolist(), O.tolist()):
        loc, _, idx, dist = rc(o, d)
        if idx is not None: hit[r, q], dep[r, q], pos[r, q] = idx, dist, loc
    on = hit >= 0; idx, Pt = hit[on], pos[on]; o = own[idx]; tri = F[idx]; dd = dep[on]
    a, v0, v1 = V[tri[:, 0]], V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]; v2 = Pt - a
    d00, d01, d11, d20, d21 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1), (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-14); bv, bw = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    Bc = np.stack([1 - bv - bw, bv, bw], 1); lerp = lambda A: (Bc[:, :, None] * A[tri]).sum(1)
    name_, lid_ = np.array([p["name"] for p in parts] + ["x"] * len(meta)), np.array([p["lid"] for p in parts] + [False] * len(meta))
    smo, reg_ = np.array([p["smooth"] for p in parts] + [True] * len(meta)), np.array([p["reg"] for p in parts] + [RI[m[0]] for m in meta])
    grps = {g: i + 1 for i, g in enumerate(sorted({m[1] for m in meta}))}
    grp_ = np.array([0] * np_c + [grps[m[1]] for m in meta]); thin_ = np.array([False] * np_c + [m[2] for m in meta])
    rest = lerp(RV); sm = smo[o][:, None]; chest = o < np_c
    nn, rn = nz(np.where(sm, lerp(VN), TN[idx])), nz(np.where(sm, lerp(VR), TR[idx]))
    flip = (nn @ VIEW) < 0; nn[flip] *= -1; rn[flip] *= -1
    fl, fr_ = TN[idx].copy(), TR[idx].copy(); fk = (fl @ VIEW) < 0; fl[fk] *= -1; fr_[fk] *= -1
    HB, YF, D = S["HB"], S["YF"], S["D"]; X = S["X"]
    names, lidp = name_[o], lid_[o]; LID_ = np.isin(names, ("lid", "strap", "corner"))
    out_ = fr_[:, 1] * rest[:, 1] + fr_[:, 2] * (rest[:, 2] - HB)
    flat = LID_ & lidp & ((out_ < 0.02) | (np.abs(fr_[:, 0]) > 0.5)); nn[flat] = fl[flat]; rn[flat] = fr_[flat]
    # the limbs' and the teeth's normals always face us, whatever way their triangles were wound
    nl = nn @ KEY; sh = np.zeros(len(Pt), bool)
    if shade:
        for i in np.nonzero(nl > 0.05)[0]:
            sh[i] = shade.ray_cast(tuple(Pt[i] + nn[i] * 0.012 + KEY * 0.01), tuple(KEY), 3.0)[2] is not None
    reg = reg_[o].copy(); add_, fix = np.zeros(len(Pt)), np.full(len(Pt), -1)
    front = (rn @ VIEW) > 0.02
    for nm in set(names[chest].tolist()):
        m = names == nm; reg[m], add_[m], fix[m] = S["paint"](nm, rest[m], front[m], reg[m].copy(), P["ph"])
    inner = lidp & LID_ & ((rn[:, 1] * rest[:, 1] + rn[:, 2] * (rest[:, 2] - HB) < -0.01) | (rn[:, 0] * rest[:, 0] < -0.3))
    lipin = inner & (names != "lid"); inner &= ~lipin; reg[lipin] = BAND; add_[lipin] = -0.4; fix[lipin] = -1
    inside = np.isin(names, ("front", "back", "side")) & (np.abs(rest[:, 0]) < X(18.2)) & (np.abs(rest[:, 1]) < -YF - X(1.8)) & (rn[:, 2] < 0.5)
    pit = names == "floor"; mouth = inner | inside | pit
    dk = inner & ((np.abs(rest[:, 1]) + 0.05) % 0.110 < 1.1 / PX)                                            # the ridges of its palate
    reg[mouth] = RI["inner"]; add_[mouth] = 0.10; fix[mouth] = -1; add_[dk] = -0.75
    rim = lidp & np.isin(names, ("lid", "strap", "corner", "lip")) & (rn[:, 2] < -0.9) & (rest[:, 2] < HB + 0.004)
    reg[rim] = BAND; add_[rim] = 0; fix[rim] = 1
    if P["lid"] > 2 or P.get("lidoff"):                                                                     # a wet gum round the rims
        g2 = np.isin(names, ("back", "side", "erim", "brim")) & (rn[:, 2] > 0.9) & (np.abs(rest[:, 2] - HB) < 0.004) & (rest[:, 1] > YF + X(2.5)); reg[g2] = RI["inner"]; add_[g2] = 0; fix[g2] = 2
        g1 = lidp & np.isin(names, ("lid", "strap", "corner")) & (rn[:, 2] < -0.9) & (rest[:, 2] < HB + 0.004); reg[g1] = RI["inner"]; fix[g1] = 3
    add_[names == "tooth"] = 0.30
    t_ = reg == RI["tongue"]; add_[t_ & (np.abs(rest[:, 1]) < 0.13)] = -0.45; add_[t_ & (np.abs(rest[:, 1] + 0.5) < 0.2)] = 0.18
    e = nl + add_; tone = 1.0 + (e > 0.12) + (e > 0.665) + (e > np.where(METAL[reg], 0.845, 0.93)) - (e < -0.42)
    free = np.isin(reg, S["LOOT"]) | np.isin(names, ("base", "talon", "horn", "crown", "tooth"))
    tone = np.where(sh & ~free, np.minimum(tone, 1.0 + (nl > 0.5)), tone)
    tone = np.where(mouth & (P["lid"] > 40), np.maximum(tone, 1 + (rest[:, 2] > HB - 0.12)), tone); tone = np.where(dk, np.maximum(tone - 1, 0), tone); tone = np.where(pit, 0, tone)
    tone = np.clip(np.round(np.where(fix >= 0, fix, tone)), 0, 4).astype(int)
    # ---- from samples to pixels
    img = np.zeros((cell, cell, 4), np.uint8); Gx = -np.ones((N, N), int); Gx[on] = np.arange(len(Pt))
    PO, PR, PT, PD, PF = -np.ones((cell, cell), int), np.zeros((cell, cell), int), np.zeros((cell, cell), int), np.zeros((cell, cell)), np.zeros((cell, cell), bool)
    Wt = np.ones(len(RN)); Wt[S["GLOWS"]] = 1.5; Wt[RI["hole"]] = 1.2; Wt[RI["digit"]] = 1.5; Wt[RI["nail"]] = 1.6; Wt[RI["fang"]] = 1.35; Wt[RI["coin"]] = 1.2
    tn = thin_[o]; Bk = Gx.reshape(cell, K, cell, K).transpose(0, 2, 1, 3).reshape(cell, cell, K * K)
    for r, q in zip(*np.nonzero((Bk >= 0).sum(2) >= 6)):
        s = Bk[r, q]; s = s[s >= 0]
        if len(s) * 2 < K * K and tn[s].sum() < 6: continue
        w_ = np.bincount(reg[s], minlength=len(RN)) * Wt; g = int(w_.argmax()); ss = s[reg[s] == g]
        PR[r, q], PT[r, q] = g, int(np.bincount(tone[ss], minlength=5).argmax()); PO[r, q], PD[r, q] = np.bincount(o[ss]).argmax(), dd[ss].mean(); PF[r, q] = (fix[ss] >= 0).mean() > 0.5
        img[r, q, :3], img[r, q, 3] = COL[g, PT[r, q]], 255
    keep = set(S["LOOT"] + S["GLOWS"] + [RI["hole"], RI["nail"]]); so = rgb(SKIN_OUT); ch = lambda i: i < np_c
    ys, xs = np.nonzero(PO >= 0)
    for r, q in zip(ys.tolist(), xs.tolist()):
        me = PO[r, q]
        for dr, dq in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            r2, q2 = r + dr, q + dq
            if not (0 <= r2 < cell and 0 <= q2 < cell) or PO[r2, q2] < 0 or PO[r2, q2] == me: continue
            it = PO[r2, q2]; back = PD[r, q] - PD[r2, q2]
            if ch(me) and ch(it):
                if back > 0.018 and PR[r, q] not in keep and not PF[r, q]: img[r, q, :3] = COL[PR[r, q], max(PT[r, q] - 1, 0)]; break
            elif grp_[me] != grp_[it] and back > (0.012 if PR[r, q] == PR[r2, q2] else 0.03):         # a limb before something else: a full dark line round it
                if PR[r2, q2] in (RI["coin"], RI["tongue"]): img[r, q, :3] = COL[PR[r2, q2], 0]; break
                if PR[r2, q2] == RI["fang"]: img[r, q, :3] = COL[PR[r, q], 0]; break
                if ch(it): img[r, q, :3] = rgb(S["OUTLINE"]); break
                img[r, q, :3] = so; break
    op = img[:, :, 3] > 0; ol = np.zeros_like(op); near = -np.ones((cell, cell), int); nd = np.full((cell, cell), 1e9)
    for dr, dq in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        m = np.roll(np.roll(op, dr, 0), dq, 1) & ~op; ol |= m; D2 = np.roll(np.roll(PD, dr, 0), dq, 1); O2 = np.roll(np.roll(PO, dr, 0), dq, 1)
        b = m & (D2 < nd); nd[b] = D2[b]; near[b] = O2[b]
    img[ol] = [*so, 255]; img[ol & (near < np_c)] = [*rgb(S["OUTLINE"]), 255]
    dark = (PO >= 0) & (PO < np_c) & (PR == RI["inner"])
    return img, dark


def mouth_point(S, P, Mb, Y, k=1.0):
    """The middle of the open mouth: half-way between the middle of the lower rim and the middle of the lid's lip."""
    HB, YF = S["HBp"], S["YFp"]; hinge = V3(0, -YF, HB); lip = rot("x", -P["lid"]) @ (V3(0, YF, HB) - hinge) + hinge
    m = V3(0, YF, HB) * (1 - 0.5) + lip * 0.5; m = hinge * (1 - k) + m * k
    return Y @ (Mb[:3, :3] @ m + Mb[:3, 3])


def scr(w, cell, OR): return cell / 2 + w[0], OR - (w[1] * S30 + w[2] * C30)


def eyes(S, P, img, dark, Mb, Y, OR, d):
    """Two pale sick lights in the dark under the lid: one shape, fixed places in the mouth, whole or not at all."""
    if not P.get("eyes", True) or P["lid"] < 8 or P.get("lidoff"): return
    ax = Y @ Mb[:3, :3] @ V3(1, 0, 0); face = Y @ Mb[:3, :3] @ V3(0, -1, 0)
    if face[1] > -0.45: return                                                               # only where it looks at us; from the side the mouth is too narrow
    HB, YF = S["HBp"], S["YFp"]; cell = len(img); a = P["lid"]; hinge = V3(0, -YF, HB); wide = a > 40; LR = rot("x", -a)
    for s in (-1, 1):
        x = s * 7.6
        if wide: p = LR @ (V3(x, 5.0 if a < 70 else 2.0, HB + 5.0) - hinge) + hinge                                             # up under the lid, at the back
        else: p = V3(x, YF, HB) * 0.55 + (LR @ (V3(x, YF, HB) - hinge) + hinge) * 0.45      # nearly shut: in the gap
        c, r = scr(Y @ (Mb[:3, :3] @ p + Mb[:3, 3]), cell, OR); c, r = int(math.floor(c)), int(math.floor(r))
        if not wide:                                                                         # the middle of the dark there
            run = [q for q in range(r - 3, r + 4) if dark[q, c - 1:c + 2].sum() >= 2]
            if run: r = max(r - 1, min(r + 1, run[len(run) // 2 - (1 if len(run) > 3 else 0)]))   # a fang in front of it: it shines through where it is, it never goes out
        A = ["dhhd", "hcch", "hcch", "dhhd"] if wide else ["hcch", "hcch"] if a >= 17 else ["hcch"]
        if s > 0: c -= 1
        if abs(ax[0]) < 0.8: A = [q[1:] for q in A]
        y0, x0 = r - len(A) // 2 + (0 if wide else 1 if len(A) == 1 else 1), c - 1
        if wide and dark[y0:y0 + 4, x0:x0 + 4].mean() < 0.3: continue
        for i, row in enumerate(A):
            for j, ch in enumerate(row): img[y0 + i, x0 + j] = [*rgb({"c": EYE_C, "h": EYE_H, "d": EYE_D}[ch]), 255]


from poses import CLIPS, MOVES, WAKE, STILL, fill                                                 # noqa: E402

CELL = int(opt("--cell", "144")); MCELL = int(opt("--mcell", "176"))
NAMES = dict(silver="mimic", gold="mimic_gold", arcane="mimic_arcane", dragon="mimic_dragon")


# tones that are as good as one the chest already has: written as the chest's own, so a suit stays near 32 colours (never a tone of the shut chest itself)
SAME = dict(arcane={"3f3363": "3d2d70", "5d6f3f": "94805a"},
            dragon={"efe3b8": "e6d8b8", "cdbb86": "bda788", "94805a": "8b7360", "5d6f3f": "8b7360", "33150f": "3c1115", "2b1a1a": "3c1115", "2b0c15": "1c0a10",
                    "862632": "90312a", "b04a48": "bb513a", "c48d30": "cd7429", "ecbf58": "f3ad56"})


def merged(strip, name):
    im = np.concatenate(strip, axis=1).copy()
    for a, b in SAME.get(name, {}).items(): im[(im[:, :, :3] == np.array(rgb(a))).all(axis=2) & (im[:, :, 3] > 0), :3] = rgb(b)
    return im


# clips whose widest poses reach further down than the cell has room for: those frames move up a few pixels, together as long as the same hands and feet are down
ROOMY = dict(crawl=[range(8)], shut=[(0, 1, 2), (3, 4, 5)], arms=[(0,), (1, 2, 3, 4), (5,)], pounce=[(0,), (2, 3), (4,)])


def low(S, P, d, vs):
    """How far below the foot row the lowest pixel of this pose is."""
    im = shoot(S, P, d, 240, vs - 40)[0]; return int(np.nonzero(im[:, :, 3])[0].max()) - (232 - 40)


def hands(out):
    """The hands of the arms that burst out of the mouth: eight pictures each, the wrist in the middle of the cell, laid in the plane of
    the picture (the game draws the arm there), back of the hand to us; every one lit and rendered for itself."""
    S = suit("silver"); P = fill(dict(STILL, lid=0))
    for kind in ("open", "grip"):
        strip = []
        for i in range(8):
            a = math.radians(-90 + 45 * i); d = math.cos(a) * V3(1, 0, 0) + math.sin(a) * UP; b = np.cross(d, VIEW); G = Geo(); W = VIEW * 0
            if kind == "open": hand(G, W, ("free", tuple(d - VIEW * 0.05), tuple(VIEW), 1.75, (4, 14, 16), 0.76), 1, "h")
            else:
                G.sweep([W - d * 0.5, W + d * 1.5, W + d * 3.2, W + d * 4.6], lambda q: 1.6 + 1.9 * math.sin(math.pi * min(q * 0.75, 0.6)), "skin", "h", 8, 0.62, side=b)
                c = d * 8.2                                                      # what it holds, 18 px thick
                ring = lambda t, r, up: c + r * (-d * math.cos(math.radians(t)) + b * math.sin(math.radians(t))) + VIEW * up
                for j, (sg, w) in enumerate(((1, 9.7), (-1, 9.7))): digit(G, [d * 2.6 + b * sg * 2.6, ring(sg * 58, w, 1), ring(sg * 100, w, 2.5), ring(sg * 143, w * 0.97, 3)], f"hf{j}", 1.4, 1.05, 3.2)
                for j, (x0, x1, x2, l) in enumerate(((1.6, 4.4, 3.4, 14.6), (-1.6, -4.0, -2.6, 13.4))): digit(G, [d * 4.0 + b * x0 + VIEW, d * 7.0 + b * x1 + VIEW * 8, d * 11.0 + b * (x1 * 1.02) + VIEW * 10, d * l + b * x2 + VIEW * 8], f"hf{j + 2}", 1.4, 1.05, 3.2)
            V = np.vstack(G.V) / PX; F = np.vstack(G.F); own = np.array(G.own) + len(S["PARTS"])
            strip.append(cast(S, V, np.vstack(G.L), F, own, G.meta, 0, P, 20.5, 20.5, 40, 0)[0])
        png(os.path.join(out, f"mimic_hand_{kind}.png"), np.concatenate(strip, axis=1))


def main():
    plain = suit("silver")                                                                  # what stands on the floor is measured once, for all suits alike
    T0 = time.time(); out = os.path.join(HERE, opt("--out", "out")); os.makedirs(out, exist_ok=True)
    suits = opt("--suits", "silver,gold,arcane,dragon").split(","); dirs = opt("--dirs", ",".join(ALL_DIRS)).split(",")
    clips = opt("--clips", "still,idle,walk,attack,death,wake,tongue,shut,spit,crawl,pounce,arms").split(","); part = opt("--frames", None)
    VS = json.load(open(os.path.join(HERE, "rows.json"))) if os.path.exists(os.path.join(HERE, "rows.json")) and "--rows" not in ARGV else None
    if VS is None:                                                                          # each view stands with its lowest toe on the foot row
        VS = {}
        for d in ALL_DIRS:
            im = shoot(suit("silver"), fill(STILL), d, 200, -40)[0]; VS[d] = int(152 - np.nonzero(im[:, :, 3])[0].max())
        json.dump(VS, open(os.path.join(HERE, "rows.json"), "w")); print("[mimic] rows", VS, flush=True)
        if "--rows" in ARGV: return
    if "hands" in clips: hands(out); clips.remove("hands")
    for t in suits:
        S = suit(t); uid = NAMES[t]; pts = {}
        ph = dict(rune=2, eye="c", star=0)
        for clip in clips:
            for d in (dirs if clip != "wake" else ["s"]):
                cell = CELL if clip in CLIPS or clip in ("still", "wake") else MCELL
                fr = [STILL] if clip == "still" else WAKE if clip == "wake" else CLIPS.get(clip) or MOVES[clip]
                if part: fr = [fr[int(i)] for i in part.split(",")]
                strip, cache = [], {}; ups = [0] * len(fr)
                for g in ROOMY.get(clip, []) if not part else []:
                    up = min(0, 4 - max(low(plain, fill(fr[i]), d, VS[d]) for i in g))
                    for i in g: ups[i] = up
                if clip == "death":
                    for i, p in enumerate(fr): ups[i] = min(min(0, 4 - low(plain, fill(p), d, VS[d])), ups[i - 1] if i else 0)
                for i, p in enumerate(fr):
                    P = fill(p); P.setdefault("ph", ph); up = ups[i]; key = json.dumps([P, up], sort_keys=True, default=str)
                    if key not in cache:
                        vs = VS[d] + up if not P.get("ground") else VS[d] - low(plain, P, d, VS[d])
                        img, dark, Mb, Y, OR = shoot(S, P, d, cell, vs); eyes(S, P, img, dark, Mb, Y, OR, d)
                        x, y = scr(mouth_point(S, P, Mb, Y), cell, OR); op = np.nonzero(img[:, :, 3])
                        cache[key] = (img, [round(x - cell / 2), round(y - (cell - 8))], int(op[0].min()) - (cell - 8),
                                      (int(op[1].min()), int(op[0].min()), cell - 1 - int(op[1].max()), cell - 1 - int(op[0].max())))
                    img, mp, top, mar = cache[key]; strip.append(img)
                    q = pts.setdefault(clip, {}).setdefault(d, []); q.append(dict(mouth=mp, top=top, margin=mar))
                    if min(mar) < 3: print(f"[mimic] {uid} {d} {clip} f{i}: margins l,t,r,b {mar}", flush=True)
                png(os.path.join(out, f"{uid}_{d}.png" if clip == "still" else f"{uid}_{d}_{clip}.png"), merged(strip, t))
                if clip == "death" and not part: png(os.path.join(out, f"{uid}_corpse_{d}.png"), merged(strip[-1:], t))
            print(f"[mimic] {uid} {clip}: {time.time() - T0:.0f}s", flush=True)
        json.dump(pts, open(os.path.join(HERE, "scratch", f"pts_{uid}_{'-'.join(clips)[:40]}_{'-'.join(dirs)}.json"), "w"))


if __name__ == "__main__": main()
