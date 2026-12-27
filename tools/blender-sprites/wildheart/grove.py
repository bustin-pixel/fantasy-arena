"""grove.py (the same file as dryad/grove.py) -- the approved sprite pipeline (druid.py / ogre.py: same camera, key light, ray caster, hard tone steps,
hysteresis, overlap lines, one-pixel outline, 8 real facings) as a module, so that a tree spirit's script holds only the
creature. Used by dryad.py; wildheart/ has its own copy.

What is kept unchanged: ELEV 30, KEY / RIM, K x K rays a pixel, the vote for a pixel's region, the hysteresis, the
outline, alpha 0 / 255. What is added: a part can be hidden for a frame (entrance strips), lights that lift the tone of
what faces them, and a line colour per pair of groups (leaf on leaf is a darker leaf, not black).
"""

import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


FRAMES = 8
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right
CELL, AX, BOT_ROW, S_PX, AY = 80, 40.0, 72, 48.0, 66.0


def configure(cell, scale):
    global CELL, AX, BOT_ROW, S_PX, PXZ
    CELL, AX, BOT_ROW, S_PX = cell, cell / 2.0, cell - 8, scale
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


def seat(ay):
    global AY
    AY = ay


def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n / (S_PX * math.cos(ELEV))


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ----------------------------------------------------------------- geometry ---
def _pw(v, n):
    return math.copysign(abs(v) ** n, v)


def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def ring(z, rx, ry, cx=0.0, cy=0.0, n=2.0, seg=24):
    e = 2.0 / n
    return [(cx + rx * _pw(math.cos(2 * math.pi * i / seg), e), cy + ry * _pw(math.sin(2 * math.pi * i / seg), e), z)
            for i in range(seg)]


def loft(rings, caps=(True, True)):
    seg = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    for end, r in ((0, rings[0]), (1, rings[-1])):
        if not caps[end]:
            continue
        c = len(verts)
        verts.append(tuple(sum(p[k] for p in r) / seg for k in range(3)))
        base = 0 if end == 0 else (len(rings) - 1) * seg
        for i in range(seg):
            a, b = base + i, base + (i + 1) % seg
            faces.append((c, b, a) if end == 0 else (c, a, b))
    return verts, faces


def catmull(rows, sub):
    if sub <= 1:
        return [tuple(r) for r in rows]
    out, n = [], len(rows)
    for i in range(n - 1):
        p0, p1, p2, p3 = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(rows[-1]))
    return out


def tube(secs, seg=24, sub=3, caps=(True, True)):
    """Loft along Z through sections (z, rx, ry[, cx, cy[, n]])."""
    rows = [tuple(s) + (0.0, 0.0, 2.0)[len(s) - 3:] for s in secs]
    rows = catmull(rows, sub)
    return loft([ring(z, max(rx, 5e-4), max(ry, 5e-4), cx, cy, n, seg) for z, rx, ry, cx, cy, n in rows], caps)


def superellipsoid(sx, sy, sz, n1=1.0, n2=1.0, U=20, V=10, c=(0, 0, 0)):
    verts, faces = [], []
    for j in range(1, V):
        v = -math.pi / 2 + math.pi * j / V
        cv, sv = _pw(math.cos(v), n1), _pw(math.sin(v), n1)
        for i in range(U):
            u = 2 * math.pi * i / U
            verts.append((c[0] + 0.5 * sx * cv * _pw(math.cos(u), n2), c[1] + 0.5 * sy * cv * _pw(math.sin(u), n2),
                          c[2] + 0.5 * sz * sv))
    bot, top = len(verts), len(verts) + 1
    verts += [(c[0], c[1], c[2] - 0.5 * sz), (c[0], c[1], c[2] + 0.5 * sz)]
    for j in range(V - 2):
        for i in range(U):
            a, b = j * U + i, j * U + (i + 1) % U
            faces.append((a, b, b + U, a + U))
    last = (V - 2) * U
    for i in range(U):
        faces.append((bot, (i + 1) % U, i))
        faces.append((top, last + i, last + (i + 1) % U))
    return verts, faces


def band(fn, nu, nv):
    """Closed-in-u surface fn(u, v) -> point; open at v = 0 and v = 1."""
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    return verts, faces


def sweep(path, radius, seg=8, up=(0, 0, 1), flat=1.0):
    path = [np.array(p, dtype=float) for p in path]
    rings, n = [], len(path)
    for i, p in enumerate(path):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        side = np.cross(t, np.array(up, dtype=float))
        side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-6 else np.array([1.0, 0, 0])
        nrm = np.cross(side, t)
        r = radius(i / (n - 1)) if callable(radius) else radius
        rings.append([tuple(p + side * (r * flat * math.cos(2 * math.pi * k / seg)) + nrm * (r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    return loft(rings)


def moved(geo, x=0.0, y=0.0, z=0.0, M=None):
    V = np.array(geo[0], dtype=float)
    if M is not None:
        V = V @ np.array(M).T
    return (V + np.array([x, y, z])).tolist(), geo[1]


def merge(*geos):
    V, F = [], []
    for g in geos:
        off = len(V)
        V += [tuple(v) for v in g[0]]
        F += [tuple(i + off for i in f) for f in g[1]]
    return V, F


# 4x4 helpers (numpy)
def T(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def R4(R3):
    M = np.eye(4)
    M[:3, :3] = R3
    return M


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ypr(yaw, pitch, roll):
    """+pitch leans FORWARD (-Y), +roll tips the top towards +X, +yaw turns left."""
    return rot("z", yaw) @ rot("y", roll) @ rot("x", pitch)


def unitv(v):
    v = np.array(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-9)


def frame3(axis, ref):
    a = unitv(axis)
    r = np.array(ref, dtype=float) - a * np.dot(ref, a)
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(a, [1.0, 0, 0])
    r = unitv(r)
    return np.stack([a, r, np.cross(a, r)], axis=1)


def aim(axis0, ref0, axis1, ref1):
    """3x3 rotation taking (axis0, ref0) of the rest pose onto (axis1, ref1)."""
    return frame3(axis1, ref1) @ frame3(axis0, ref0).T


def xform(M, P):
    P = np.asarray(P, dtype=float)
    return P @ M[:3, :3].T + M[:3, 3]



def grid(fn, nu, nv):
    """Open sheet fn(u, v) -> point."""
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    return verts, faces


def box(x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return V, F


def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], geo[1]


def ik2(S, Tg, l1, l2, pole):
    """Two-bone reach from S to Tg -> (middle joint, end actually reached)."""
    d = Tg - S
    L = float(np.linalg.norm(d))
    Lc = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = d / max(L, 1e-9)
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.array(pole, dtype=float)
    p = unitv(p - u * float(p @ u))
    return S + u * a + p * h, S + u * Lc


def limb_m(S, E, ref=(0, -1, 0.3)):
    return T(S) @ R4(aim((0, 0, -1), (0, -1, 0), E - S, ref))


def path_center(*paths):
    """Outward = away from the nearest point of these centre lines (for bent tubes)."""
    pts = np.array([q[:3] for path in paths for q in path], dtype=float)
    return lambda p: pts[np.argmin(((pts - np.asarray(p)) ** 2).sum(1))]


def axis_center(p):
    return (0.0, 0.0, p[2])


# ------------------------------------------------------------ palette, regions --
PAL, REGIONS, RI, GROUPS, PARTS, PN = [], [], {}, [""], [], {}


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


def define(outline, ramps, regions, groups):
    """ramps: name -> (shadow, base, light, highlight, line); regions: (name, ramp, vote weight, t0, t1, t2, rim tone or -1,
    takes cast shadow, kind) with kind "" | "flat" | "emit" (its own light: a halo instead of an outline)."""
    g = globals()
    g["C_OUT"] = ci(outline)
    g["RAMPS"] = ramps
    REGIONS.extend(regions)
    GROUPS.extend(groups)
    RI.update({r[0]: i for i, r in enumerate(REGIONS)})
    g["NREG"] = len(REGIONS)
    for k_, c_ in (("REG_W", 2), ("REG_T0", 3), ("REG_T1", 4), ("REG_T2", 5), ("REG_RIM", 6), ("REG_CAST", 7)):
        g[k_] = np.array([r[c_] for r in REGIONS])
    g["REG_COL"] = np.array([[ci(c) for c in ramps[r[1]][:4]] for r in REGIONS])
    g["REG_LINE"] = np.array([ci(ramps[r[1]][4]) for r in REGIONS])
    g["FLAT"] = np.array([r[8] == "flat" for r in REGIONS])
    g["EMIT"] = np.array([r[8] == "emit" for r in REGIONS])
    g["GAP"] = np.full((len(GROUPS), len(GROUPS)), 0.055)
    g["SOFT"] = np.zeros((len(GROUPS), len(GROUPS)), dtype=bool)


def gap(a, b, v, both=True, soft=None):
    """How much nearer `b` must be for the pixel of `a` beside it to become line (9 = never); soft: the line is a dark
    tone of the far thing itself instead of the outline's near-black."""
    A_ = [i for i, n in enumerate(GROUPS) if n == a or (a.endswith("*") and n.startswith(a[:-1]))]
    B_ = [i for i, n in enumerate(GROUPS) if n == b or (b.endswith("*") and n.startswith(b[:-1]))]
    for i in A_:
        for j in B_:
            for p, q in (((i, j), (j, i)) if both else ((i, j),)):
                GAP[p, q] = v
                if soft is not None:
                    SOFT[p, q] = soft


def part(name, geo, front, back=None, group="torso", smooth=True, caster=False, center=None, m=None, attr=None):
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fc = V[F].mean(1)
    if callable(center):
        c = np.array([center(p) for p in fc])
    else:
        c = V.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front])
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name,
             attr=np.full((len(V), 2), 9.0) if attr is None else np.asarray(attr, dtype=float))
    PN[name] = len(PARTS)
    PARTS.append(p)
    return p


def compile_parts():
    g = globals()
    off, tris, rf, rb, tp = 0, [], [], [], []
    for i, p in enumerate(PARTS):
        p["off"] = off
        tris.append(p["F"] + off)
        rf.append(p["rf"])
        rb.append(p["rb"])
        tp.append(np.full(len(p["F"]), i))
        off += len(p["V"])
    g["TRIS"] = np.concatenate(tris)
    g["TREG_F"], g["TREG_B"], g["TPART"] = np.concatenate(rf), np.concatenate(rb), np.concatenate(tp)
    g["TGROUP"] = np.array([PARTS[i]["group"] for i in TPART])
    g["TSMOOTH"] = np.array([PARTS[i]["smooth"] for i in TPART])
    g["TCAST"] = np.array([PARTS[i]["caster"] for i in TPART])
    g["NV_ALL"] = off
    g["REST"] = np.concatenate([p["V"] for p in PARTS])
    g["ATTR"] = np.concatenate([p["attr"] for p in PARTS])
    g["TP_NAME"] = np.array([p["name"] for p in PARTS])


def _h3(i, j, k):
    v = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


def noise3(P, cell):
    """Smooth value noise in [0, 1] over 3D points (a lattice of hashed values, blended)."""
    Q = P / cell
    I = np.floor(Q)
    Fr = Q - I
    Fr = Fr * Fr * (3 - 2 * Fr)
    out = np.zeros(len(P))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = ((Fr[:, 0] if dx else 1 - Fr[:, 0]) * (Fr[:, 1] if dy else 1 - Fr[:, 1]) * (Fr[:, 2] if dz else 1 - Fr[:, 2]))
                out += w * _h3(I[:, 0] + dx, I[:, 1] + dy, I[:, 2] + dz)
    return out


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())
DECALS = [None]      # fn(part names, rest points, region, attr) -> region
FLOOR = [None]       # fn(part names, world points) -> which of them are seen (what is stuck in the ground is not)


def cast(W, hide=()):
    """World vertices -> per-pixel buffers over the whole cell. hide: names of parts that are not there this frame."""
    if len(hide):
        keep = ~np.isin(TP_NAME[TPART], list(hide))
        tri_ids = np.nonzero(keep)[0]
    else:
        tri_ids = np.arange(len(TRIS))
    TR = TRIS[tri_ids]
    cast_ids = tri_ids[TCAST[tri_ids]]
    Wl = W.tolist()
    bvh = BVHTree.FromPolygons(Wl, [tuple(t) for t in TR.tolist()], all_triangles=True)
    sh_bvh = BVHTree.FromPolygons(Wl, [tuple(t) for t in TRIS[cast_ids].tolist()], all_triangles=True) if len(cast_ids) else None
    vis = np.unique(TR)
    scr = project(W[vis])
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    h, w = (y1 - y0) * K, (x1 - x0) * K
    xs = [((x0 + (i + 0.5) / K) - AX) / S_PX for i in range(w)]
    idx = np.full(h * w, -1, dtype=np.int64)
    dist = np.zeros(h * w)
    rc = bvh.ray_cast
    n = 0
    for j in range(h):
        t = (AY - (y0 + (j + 0.5) / K)) / S_PX
        oy, oz = UPV[1] * t + VIEW[1] * 6.0, UPV[2] * t + VIEW[2] * 6.0
        for i in range(w):
            hit = rc((xs[i], oy, oz), _DIR)
            if hit[0] is not None:
                idx[n] = hit[2]
                dist[n] = hit[3]
            n += 1
    hi = np.nonzero(idx >= 0)[0]
    tid = tri_ids[idx[hi]]
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / S_PX
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    if FLOOR[0] is not None:
        seen = FLOOR[0](TP_NAME[TPART[tid]], loc)
        hi, tid, loc = hi[seen], tid[seen], loc[seen]
    tri = TRIS[tid]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    gn = np.cross(P1 - P0, P2 - P0)
    gn = gn / np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    fn_all = np.cross(W[TR[:, 1]] - W[TR[:, 0]], W[TR[:, 2]] - W[TR[:, 0]])
    vn = np.zeros((NV_ALL, 3))
    for k in range(3):
        np.add.at(vn, TR[:, k], fn_all)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2
    sn = vn[tri[:, 0]] * b0[:, None] + vn[tri[:, 1]] * b1[:, None] + vn[tri[:, 2]] * b2[:, None]
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-12)
    sn = np.where(TSMOOTH[tid][:, None], sn, gn)
    backf = (gn @ VIEW) < 0
    sn = np.where(((sn @ VIEW) < 0)[:, None] & ~backf[:, None], sn - 2 * (sn @ VIEW)[:, None] * VIEW * 0.5, sn)
    sn[backf] *= -1
    reg = np.where(backf, TREG_B[tid], TREG_F[tid])
    if DECALS[0] is not None:
        reg = DECALS[0](TP_NAME[TPART[tid]], REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None],
                        reg.copy(), ATTR[tri[:, 0]] * b0[:, None] + ATTR[tri[:, 1]] * b1[:, None] + ATTR[tri[:, 2]] * b2[:, None])
    shadow = np.zeros(len(hi), dtype=bool)
    if sh_bvh is not None:
        so = loc + np.where(backf[:, None], -gn, gn) * 0.006 + KEY * 0.004
        src = sh_bvh.ray_cast
        for q, o in enumerate(so.tolist()):
            shadow[q] = src(o, _KEY, 2.5)[0] is not None

    def full(vals, fill, dtype, tail=()):
        a = np.full((h * w,) + tail, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape((y1 - y0, K, x1 - x0, K) + tail).swapaxes(1, 2).reshape((y1 - y0, x1 - x0, K * K) + tail)

    Rg = full(reg, -1, np.int64)
    counts = np.stack([(Rg == r).sum(-1) for r in range(NREG)], -1)
    cov = (Rg >= 0).mean(-1)
    win = (counts * REG_W).argmax(-1)
    sel = Rg == win[..., None]
    ns = np.maximum(sel.sum(-1), 1)
    nrm = (full(sn, 0.0, np.float64, (3,)) * sel[..., None]).sum(2)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
    dep = (full(dist[hi], 0.0, np.float64) * sel).sum(-1) / ns
    pos = (full(loc, 0.0, np.float64, (3,)) * sel[..., None]).sum(2) / ns[..., None]
    shad = (full(shadow, False, bool) * sel).sum(-1) / ns
    grp = full(TGROUP[tid], 0, np.int64)
    gsel = np.where(sel, grp, -1).max(-1)

    def place(a, fill, dtype, tail=()):
        o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    return dict(cov=place(cov, 0.0, np.float64), reg=place(np.where(cov > 0, win, -1), -1, np.int64),
                counts=place(counts, 0, np.int64, (NREG,)),
                nrm=place(nrm, 0.0, np.float64, (3,)), dep=place(np.where(cov > 0, dep, 99.0), 99.0, np.float64),
                pos=place(pos, 0.0, np.float64, (3,)), shad=place(shad, 0.0, np.float64),
                grp=place(np.maximum(gsel, 0), 0, np.int64))


# --------------------------------------------------------------- 2D helpers ---
def shifted(a, dy, dx, fill=0):
    """out[y, x] = a[y - dy, x - dx]."""
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def grow(m, nb=N4):
    out = m.copy()
    for dy, dx in nb:
        out |= shifted(m, dy, dx, False)
    return out


A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07


def shade(B, P, state=None, stamps=None, fx=None):
    """Buffers of one frame -> (index image (-1 = transparent), state).
    P["lights"]: (world point, strength, reach): what faces a light goes up a tone (two when close).
    P["halo"]: palette indices of the hard glow around regions of kind "emit": (first ring, second ring or None).
    P["halo_w"]: how many pixels wide the first ring is when there is a second (1 unless said).
    stamps(img, solid, reg, B, P): eyes and the like, drawn before the outline. fx(img, solid, ringm, B, P): on top."""
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST)
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep, pr, reg)
    for _ in range(2):       # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)
    g = B["grp"]

    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r], np.minimum(v - 0.62, 0.45), v)       # a cast shadow takes a step and a half, not the form
    t0, t1, t2 = REG_T0[r], REG_T1[r], REG_T2[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1) + (lit > t2)
    if prev is not None:
        pt = prev["tone0"]
        same = prev["solid"] & (prev["reg"] == reg)
        lo = np.choose(pt, [np.full(t0.shape, -99.0), t0, t1, t2])
        hi = np.choose(pt, [t0, t1, t2, np.full(t0.shape, 99.0)])
        keep = same & (lit > lo - T_HYST) & (lit < hi + T_HYST)
        tone = np.where(keep, pt, tone)
    tone0 = tone.copy()
    e = np.zeros(solid.shape)
    for lp, ls, lr in P.get("lights", ()):
        d = np.asarray(lp) - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = np.maximum(e, ls * np.clip(0.25 + 0.75 * nl, 0, 1) / (1.0 + (dist / lr) ** 2))
    cut1, cut2 = 0.30, 0.62
    if prev is not None:
        cut1, cut2 = np.where(prev["lift"] >= 1, 0.26, 0.33), np.where(prev["lift"] >= 2, 0.57, 0.66)
    lift = (e > cut1).astype(np.int64) + (e > cut2)
    tone = np.where(EMIT[r], tone, np.minimum(tone + lift, 3))
    tone = np.where(FLAT[r], 1, tone)
    for _ in range(2):       # tone islands of one pixel join their neighbours
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (4,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(4):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~FLAT[r]
        tone = np.where(lone, votes.argmax(-1), tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]

    # ---- rim: the back-light on the far side; and on the key's side the contour never falls below the light tone
    open_r = ~shifted(solid, 0, -1, False)
    open_u = ~shifted(solid, 1, 0, False)
    open_l = ~shifted(solid, 0, 1, False)
    rimt = REG_RIM[r]
    rim = solid & (rimt > tone) & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], rimt[rim]]
    edge_l = solid & (rimt >= 0) & (tone < 2) & open_l & ~rim & (B["nrm"][..., 0] < 0.1)
    img[edge_l] = REG_COL[r[edge_l], 2]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line, softl, eml = (np.zeros(solid.shape, dtype=bool) for _ in range(3))
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        l_ = solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
        line |= l_ & ~SOFT[g, ng]
        softl |= l_ & SOFT[g, ng]
        eml |= l_ & EMIT[r] & ~shifted(EMIT[r], dy, dx, False)       # a light half hidden behind something keeps an edge there
    line &= ~FLAT[r] & ~EMIT[r]
    softl &= ~FLAT[r] & ~line
    img[softl] = REG_LINE[r[softl]]
    img[line] = C_OUT
    if P.get("halo") is not None:
        img[eml] = P["halo"][2]

    if stamps is not None:
        stamps(img, solid, reg, B, P)

    # ---- the outline over everything; around what gives its own light it is light, not line
    ringm = ~solid & grow(solid)
    em = solid & EMIT[r]
    img[ringm] = C_OUT
    halo = P.get("halo")
    if halo is not None and em.any():
        em1 = em
        for _ in range(P.get("halo_w", 1) - 1 if halo[1] is not None else 0):
            em1 = grow(em1)
        dark_ = grow(solid & ~em)
        h1 = ~solid & grow(em1) & (grow(em) | ~ringm | ~dark_)
        img[h1] = halo[0]
        if halo[1] is not None:
            h2 = ~solid & ~h1 & grow(grow(em1, N8)) & (~ringm | ~dark_)
            img[h2] = halo[1]
        over = solid & ~em & grow(em) & ~FLAT[r]              # ... and where it stands in front of the body
        img[over & (B["dep"] - 0.02 > 0) & line] = halo[0]
    if fx is not None:
        fx(img, solid, ringm, B, P)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone0=tone0, line=line | softl, lift=lift)


# ---------------------------------------------------------------- image i/o ---
def save_rgba(path, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def to_rgba(idx):
    pal = np.array([hex_rgb(h) + (255,) for h in PAL] + [(0, 0, 0, 0)], dtype=np.uint8)
    return pal[np.where(idx < 0, len(PAL), idx)]


# -------------------------------------------------------------------- render --
def render(unit, out, pose, stamps, fx, anims, w_ground=None, enter=None, enter_name=None):
    """All clips of all directions -> the game's files. pose(anim, f, deg) -> dict(W, hide, lights, halo, ...).
    w_ground(f): how many px the walk_attack frame f is lowered by after casting (its ground was raised by as much)."""
    only = arg("--dirs")
    dirs = [d for d in ALL_DIRS if not only or d[0] in only.split(",")]
    quick = "--quick" in ARGV
    if arg("--anims"):
        anims = [a for a in anims if a == "idle" or a in arg("--anims").split(",")]
        if "walk_attack" in anims and "attack" not in anims:
            anims.insert(1, "attack")
    if quick:
        anims = []
    os.makedirs(out, exist_ok=True)
    cells = {}
    for dn, deg in dirs:
        if "--enter-only" in ARGV:
            break
        seat(-1e5)
        P0 = pose("idle", 0, deg)
        seat(BOT_ROW - 0.1 + S_PX * float((P0["W"][P0["stand"]] @ UPV).min()))
        ast = {}
        for anim in (["idle"] if quick else anims):
            loop = anim in ("idle", "walk") and not quick
            fs = [0] if quick else list(range(FRAMES))
            bufs = {}
            for f in fs:
                P = pose(anim, f, deg)
                bufs[f] = (cast(P["W"], P.get("hide", ())), P)
            state = None
            for _pass in range(2 if loop else 1):
                for f in fs:
                    if anim == "idle" and f == 0:
                        seed0 = state
                    if anim == "walk_attack":
                        state = seed0 if f in (0, FRAMES - 1) else ast[f - 1]
                    elif anim in ("attack", "death") and f == 0:
                        state = seed0
                    img, st = shade(bufs[f][0], bufs[f][1], state, stamps, fx)
                    if anim == "attack":
                        ast[f] = st
                    state = st
                    if anim == "walk_attack":
                        img = shifted(img, w_ground(f), 0, -1)
                    cells[(dn, anim, f)] = img
        for anim, f, src in (("attack", 0, ("idle", 0)), ("attack", 7, ("idle", 0)), ("death", 0, ("idle", 0)), ("death", 7, ("death", 6))):
            if (dn, anim, f) in cells:
                cells[(dn, anim, f)] = cells[(dn,) + src].copy()
        save_rgba(os.path.join(out, f"{unit}_{dn}.png"), to_rgba(cells[(dn, "idle", 0)]))
        for a in (anims if not quick else []):
            save_rgba(os.path.join(out, f"{unit}_{dn}_{a}.png"), np.concatenate([to_rgba(cells[(dn, a, f)]) for f in range(FRAMES)], 1))
            if a == "death":
                save_rgba(os.path.join(out, f"{unit}_corpse_{dn}.png"), to_rgba(cells[(dn, a, 7)]))
        im = cells[(dn, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        msg = f"[{unit}] {dn:>2} still rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1})"
        for a in (anims if not quick else []):
            m = [min(int(np.nonzero(cells[(dn, a, f)] >= 0)[1].min()), int(np.nonzero(cells[(dn, a, f)] >= 0)[0].min()),
                     CELL - 1 - int(np.nonzero(cells[(dn, a, f)] >= 0)[1].max())) for f in range(FRAMES)]
            msg += f"  {a} margin {min(m)}"
        print(msg, flush=True)
    if enter is not None and ("--enter" in ARGV or "--enter-only" in ARGV or not (quick or arg("--dirs") or arg("--anims"))):
        seat(-1e5)
        P0 = pose("idle", 0, 0)
        seat(BOT_ROW - 0.1 + S_PX * float((P0["W"][P0["stand"]] @ UPV).min()))
        # the still, exactly as the clips have it: shaded after the whole idle loop
        st = None
        bufs = [(lambda P: (cast(P["W"], P.get("hide", ())), P))(pose("idle", f, 0)) for f in range(FRAMES)]
        for _ in range(2):
            for f in range(FRAMES):
                img, st2 = shade(bufs[f][0], bufs[f][1], st, stamps, fx)
                if f == 0:
                    still = img
                st = st2
        n, epose, breaks = enter
        st, frames = None, []
        for f in range(n):
            P = epose(f)
            if f in breaks:
                st = None
            if P is None:
                frames.append(still.copy())
                continue
            img, st = shade(cast(P["W"], P.get("hide", ())), P, st, stamps, fx)
            frames.append(img)
        os.makedirs(os.path.join(out, "enter"), exist_ok=True)
        save_rgba(os.path.join(out, "enter", enter_name), np.concatenate([to_rgba(im) for im in frames], 1))
        for f, im in enumerate(frames):
            ys, xs = np.nonzero(im >= 0)
            print(f"[{unit}] enter {f}: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()}")
        cells.update({("enter", "enter", f): im for f, im in enumerate(frames)})
    used = sorted({PAL[i] for v_ in cells.values() for i in np.unique(v_[v_ >= 0])})
    print(f"[{unit}] colours used: {len(used)}: {' '.join(used)}")
    print(f"[{unit}] done in {time.time() - T0:.0f}s -> {out}")
    return cells
