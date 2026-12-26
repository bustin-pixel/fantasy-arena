"""The engine of three figures of the Rogue's Den (../den_silencer, ../den_cutpurse, ../den_guard; the file is the same in all three folders).
Copied from ../spire_acolyte/raycore.py; only the floors of the review sheets are this dungeon's.
It is the pipeline of the approved Vault Cultist (../cultist/cultist.py) and Seraph (../seraph/seraph.py), lifted out of the unit
scripts so that a unit file holds only its body, poses and stamps: the same camera (30 degrees above the horizon, it never moves,
the figure turns under it), the same key light from the upper left, the same K x K ray cast of the posed model through the
sprite's own pixel grid (Blender's BVH), the same per-pixel DECISION in palette colours (region, one of four tones, pale edges,
overlap lines, a one pixel outline), the same held state from frame to frame that keeps cloth from crawling, and the same exact
RGBA export. Nothing goes through EEVEE or Cycles.

Model axes: X = side (+X is the creature's LEFT), -Y = its front, Z = up.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


FRAMES = 8
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)
UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
COMPASS = [d for d, _ in ALL_DIRS]
FLOORS = ("404030", "503020", "805020", "404040", "201030", "702030")      # the floors of the den, as the brief samples them


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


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
        t /= max(np.linalg.norm(t), 1e-9)
        side = np.cross(t, np.array(up, dtype=float))
        side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-6 else np.array([1.0, 0, 0])
        nrm = np.cross(side, t)
        r = radius(i / (n - 1)) if callable(radius) else radius
        rings.append([tuple(p + side * (r * flat * math.cos(2 * math.pi * k / seg)) + nrm * (r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    return loft(rings)


def merge(*geos):
    V, F = [], []
    for g in geos:
        off = len(V)
        V += [tuple(v) for v in g[0]]
        F += [tuple(i + off for i in f) for f in g[1]]
    return V, F


def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], [tuple(reversed(f)) for f in geo[1]]


# 4x4 helpers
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


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


def axis_center(p):
    return (0.0, 0.0, p[2])


def seg_center(*segs):
    """-> f(p): the nearest point to p on any of the segments (p0, p1): 'outward' for a thing made of sticks."""
    S = [(np.array(a, dtype=float), np.array(b, dtype=float)) for a, b in segs]

    def f(p):
        p = np.asarray(p, dtype=float)
        best, bd = None, 1e9
        for a, b in S:
            ab = b - a
            t = min(max(float((p - a) @ ab) / max(float(ab @ ab), 1e-12), 0.0), 1.0)
            q = a + ab * t
            d = float(((p - q) ** 2).sum())
            if d < bd:
                best, bd = q, d
        return best
    return f


def path_center(*paths):
    return seg_center(*[(p[i], p[i + 1]) for p in paths for i in range(len(p) - 1)])


# ------------------------------------------------------------------ camera ----
class Cam:
    """The sprite's own pixel grid: a square cell, the figure's centre line, the row of z = 0, pixels per model unit."""

    def __init__(self, s, ay, cell=80):
        self.s, self.ay, self.cell, self.ax = s, ay, cell, cell / 2.0
        self.pxz = 1.0 / (s * math.cos(ELEV))      # one sprite pixel of height, in model units

    def project(self, P):
        P = np.asarray(P, dtype=float)
        return np.stack([self.ax + self.s * P[..., 0], self.ay - self.s * (P @ UPV)], -1)


# ------------------------------------------------------------------ the rig ---
class Rig:
    def __init__(self, outline, ramps, regions, groups):
        """ramps: name -> five colours (shadow, base, light, lit, pale edge). regions: (name, ramp, vote weight, t0, t1, t2 (tone
        thresholds on N.L), edge kind: 0 none, 1 pale edge on the lit side and a quiet one on the far side, 2 pale all round, cloth?)"""
        self.pal = []
        self.outline = self.ci(outline)
        self.groups, self.gi = groups, groups.index
        self.regions = regions
        self.ri = {r[0]: i for i, r in enumerate(regions)}
        self.nreg = len(regions)
        self.w = np.array([r[2] for r in regions])
        self.t = np.array([r[3:6] for r in regions], dtype=float)
        self.edge = np.array([r[6] for r in regions])
        self.cloth = np.array([r[7] for r in regions])
        self.col = np.array([[self.ci(c) for c in ramps[r[1]]] for r in regions])
        self.flat = np.array([len(set(ramps[r[1]])) == 1 for r in regions])
        self.parts, self.pn = [], {}
        self.gap = np.full((len(groups), len(groups)), 0.050)

    def ci(self, h):
        if h not in self.pal:
            self.pal.append(h)
        return self.pal.index(h)

    def set_gap(self, far, near, v, both=False):
        for a in ([far] if isinstance(far, str) else far):
            for b in ([near] if isinstance(near, str) else near):
                self.gap[self.gi(a), self.gi(b)] = v
                if both:
                    self.gap[self.gi(b), self.gi(a)] = v

    def part(self, name, geo, front, back=None, group="", smooth=True, caster=True, center=None, rest=None):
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
        if center != "keep":          # outward winding: away from `center` (a point, a function, or None = the part's centroid)
            c = np.array([center(p) for p in fc]) if callable(center) else V.mean(0) if center is None else np.array(center, dtype=float)
            flip = (n * (fc - c)).sum(1) < 0
            F[flip] = F[flip][:, ::-1]
        rf = np.full(len(F), self.ri[front])
        rb = rf.copy() if back is None else np.full(len(F), self.ri[back])
        p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=self.gi(group), smooth=smooth, caster=caster, R=V.copy() if rest is None else np.array(rest, dtype=float))
        self.pn[name] = len(self.parts)
        self.parts.append(p)
        return p

    def freeze(self):
        off, tris, tf, tb, tp = 0, [], [], [], []
        for i, p in enumerate(self.parts):
            p["off"] = off
            p["sl"] = slice(off, off + len(p["V"]))
            tris.append(p["F"] + off)
            tf.append(p["rf"])
            tb.append(p["rb"])
            tp.append(np.full(len(p["F"]), i))
            off += len(p["V"])
        self.nv = off
        self.tris = np.concatenate(tris)
        self.tf, self.tb, self.tp = np.concatenate(tf), np.concatenate(tb), np.concatenate(tp)
        self.tgroup = np.array([self.parts[i]["group"] for i in self.tp])
        self.tsmooth = np.array([self.parts[i]["smooth"] for i in self.tp])
        self.tris_list = [tuple(t) for t in self.tris.tolist()]
        cs = np.nonzero(np.array([self.parts[i]["caster"] for i in self.tp]))[0]
        self.cast_list = [tuple(t) for t in self.tris[cs].tolist()]
        self.rest = np.concatenate([p["R"] for p in self.parts])

    # -------------------------------------------------------- the ray caster --
    def cast(self, W, cam, decals=None, clip=None, clip_part=None):
        """World vertices -> per-pixel buffers over the whole cell. clip: what is lower than this height is in the floor."""
        TR, CELL, S_PX, AX, AY = self.tris, cam.cell, cam.s, cam.ax, cam.ay
        bvh = BVHTree.FromPolygons(W.tolist(), self.tris_list, all_triangles=True)
        sh_bvh = BVHTree.FromPolygons(W.tolist(), self.cast_list, all_triangles=True)
        scr = cam.project(W)
        x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
        y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
        h, w = (y1 - y0) * K, (x1 - x0) * K
        d_, key_ = tuple((-VIEW).tolist()), tuple(KEY.tolist())
        xs = [((x0 + (i + 0.5) / K) - AX) / S_PX for i in range(w)]
        idx = np.full(h * w, -1, dtype=np.int64)
        dist = np.zeros(h * w)
        rc, n = bvh.ray_cast, 0
        for j in range(h):
            t = (AY - (y0 + (j + 0.5) / K)) / S_PX
            oy, oz = UPV[1] * t + VIEW[1] * 6.0, UPV[2] * t + VIEW[2] * 6.0
            for i in range(w):
                hit = rc((xs[i], oy, oz), d_)
                if hit[0] is not None:
                    idx[n] = hit[2]
                    dist[n] = hit[3]
                n += 1
        hi = np.nonzero(idx >= 0)[0]
        jj, ii = hi // w, hi % w
        tt = (AY - (y0 + (jj + 0.5) / K)) / S_PX
        org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
        loc = org - VIEW * dist[hi][:, None]
        if clip is not None:
            ok = loc[:, 2] >= clip
            hi, loc = hi[ok], loc[ok]
        tri = TR[idx[hi]]
        P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
        gn = np.cross(P1 - P0, P2 - P0)
        gn = gn / np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
        fn_all = np.cross(W[TR[:, 1]] - W[TR[:, 0]], W[TR[:, 2]] - W[TR[:, 0]])
        vn = np.zeros((self.nv, 3))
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
        sn = np.where(self.tsmooth[idx[hi]][:, None], sn, gn)
        backf = (gn @ VIEW) < 0
        sn = np.where(((sn @ VIEW) < 0)[:, None] & ~backf[:, None], sn - 2 * (sn @ VIEW)[:, None] * VIEW * 0.5, sn)
        sn[backf] *= -1
        reg = np.where(backf, self.tb[idx[hi]], self.tf[idx[hi]])
        if decals is not None:
            R = self.rest
            reg = decals(self.tp[idx[hi]], R[tri[:, 0]] * b0[:, None] + R[tri[:, 1]] * b1[:, None] + R[tri[:, 2]] * b2[:, None], reg, backf)
        gnf = np.where(backf[:, None], -gn, gn)
        so = loc + gnf * 0.006 + KEY * 0.004
        src, shadow = sh_bvh.ray_cast, np.zeros(len(hi), dtype=bool)
        for q, o in enumerate(so.tolist()):
            shadow[q] = src(o, key_, 2.5)[0] is not None

        def full(vals, fill, dtype, tail=()):
            a = np.full((h * w,) + tail, fill, dtype=dtype)
            a[hi] = vals
            return a.reshape((y1 - y0, K, x1 - x0, K) + tail).swapaxes(1, 2).reshape((y1 - y0, x1 - x0, K * K) + tail)

        Rg = full(reg, -1, np.int64)
        counts = np.stack([(Rg == r).sum(-1) for r in range(self.nreg)], -1)
        cov = (Rg >= 0).mean(-1)
        win = (counts * self.w).argmax(-1)
        sel = Rg == win[..., None]
        ns = np.maximum(sel.sum(-1), 1)
        nrm = (full(sn, 0.0, np.float64, (3,)) * sel[..., None]).sum(2)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
        dep = (full(dist[hi], 0.0, np.float64) * sel).sum(-1) / ns
        pos = (full(loc, 0.0, np.float64, (3,)) * sel[..., None]).sum(2) / ns[..., None]
        shad = (full(shadow, False, bool) * sel).sum(-1) / ns
        grp = full(self.tgroup[idx[hi]], 0, np.int64)
        gsel = np.where(sel, grp, -1).max(-1)

        def place(a, fill, dtype, tail=()):
            o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
            o[y0:y1, x0:x1] = a
            return o

        return dict(cov=place(cov, 0.0, np.float64), reg=place(np.where(cov > 0, win, -1), -1, np.int64),
                    counts=place(counts, 0, np.int64, (self.nreg,)), nrm=place(nrm, 0.0, np.float64, (3,)),
                    dep=place(np.where(cov > 0, dep, 99.0), 99.0, np.float64), pos=place(pos, 0.0, np.float64, (3,)),
                    shad=place(shad, 0.0, np.float64), grp=place(np.maximum(gsel, 0), 0, np.int64))

    # -------------------------------------------------------------- the shader --
    def shade(self, B, prev=None, rigid=(), glow=None, darker=(), thin=(), a_cut=0.50, hyst=(0.08, 0.07)):
        """Buffers of one frame -> dict(img (index image, -1 = transparent, no outline yet), solid, reg, tone, line, edge).
        rigid: groups that are moved in whole pixels and so need no holding. glow: (world place, strength, reach) of a light.
        darker: groups shown one tone down (the far wing). thin: groups of sticks (claws, horns) that fill a pixel sooner, so they never break into dots."""
        cov, reg, g = B["cov"], B["reg"].copy(), B["grp"]
        cell = cov.shape[0]
        A_HYST, T_HYST = hyst
        held = ~np.isin(g, [self.gi(n) for n in rigid])
        if thin:
            a_cut = np.where(np.isin(g, [self.gi(n) for n in thin]), 0.34, a_cut)
        if prev is None:
            solid = cov >= a_cut
        else:
            solid = np.where(held, np.where(prev["solid"], cov >= a_cut - A_HYST, cov >= a_cut + A_HYST), cov >= a_cut)
            pr = prev["reg"]                  # a pixel keeps the region it showed while that region still holds most of the vote
            cnt = B["counts"] * self.w
            keep = held & (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
            reg = np.where(keep, pr, reg)
        for _ in range(2):                    # no orphan pixels, no pinholes
            nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
            solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
        solid &= reg >= 0
        r = np.maximum(reg, 0)
        v = B["nrm"] @ KEY
        lit = np.where((B["shad"] > 0.5) & self.cloth[r], -9.0, v)
        T_ = self.t[r]
        tone = (lit[..., None] > T_).sum(-1)
        if prev is not None:
            pt = prev["tone"]
            same = held & prev["solid"] & (prev["reg"] == reg)
            lo_ = np.where(pt > 0, np.take_along_axis(T_, np.maximum(pt - 1, 0)[..., None], -1)[..., 0], -99.0)
            hi_ = np.where(pt < 3, np.take_along_axis(T_, np.minimum(pt, 2)[..., None], -1)[..., 0], 99.0)
            tone = np.where(same & (lit > lo_ - T_HYST) & (lit < hi_ + T_HYST), pt, tone)
        raw = tone.copy()                     # what the next frame holds on to
        near = np.zeros(solid.shape, dtype=bool)
        if glow is not None and glow[1] > 0:
            d = np.asarray(glow[0]) - B["pos"]
            dist = np.linalg.norm(d, axis=-1)
            nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
            e = glow[1] * np.clip(nl, 0, 1) / (1.0 + (dist / glow[2]) ** 2)
            tone = np.where(solid & (e > 0.22) & ~self.flat[r], np.minimum(tone + 1, 3), tone)
            near = solid & (e > 0.42)
        if darker:
            tone = np.where(np.isin(g, [self.gi(n) for n in darker]), np.maximum(tone - 1, 0), tone)
        tone = np.where(self.flat[r], 1, tone)
        for _ in range(2):                    # tone islands of one pixel join their neighbours
            same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (4,), dtype=int)
            for dy, dx in N4:
                sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
                ok = ss & (self.col[np.maximum(sr, 0), 1] == self.col[r, 1])
                same_n += ok & (st == tone)
                for k in range(4):
                    votes[..., k] += ok & (st == k)
            lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~self.flat[r]
            tone = np.where(lone, votes.argmax(-1), tone)
        img = np.full((cell, cell), -1, dtype=np.int64)
        img[solid] = self.col[r[solid], tone[solid]]
        # the pale edges: on the key's side the contour is the ramp's palest tone, on the far side a quieter one (kind 1) or the lit tone (2)
        nx = B["nrm"][..., 0]
        open_r, open_u, open_l = ~shifted(solid, 0, -1, False), ~shifted(solid, 1, 0, False), ~shifted(solid, 0, 1, False)
        ek = np.where(solid, self.edge[r], 0)
        far_e = (ek > 0) & ((open_r & (nx > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
        lit_e = (ek > 0) & (open_l | open_u) & ~(open_r & (nx > -0.1)) & (nx < 0.35)
        far_e &= ~lit_e
        img[far_e] = self.col[r[far_e], np.where(ek[far_e] == 1, 2, 3)]
        img[lit_e] = self.col[r[lit_e], 4]
        if darker:
            q = lit_e & np.isin(g, [self.gi(n) for n in darker])
            img[q] = self.col[r[q], 3]
        # overlap lines: where another part stands clearly in front, the farther pixel is line
        line = np.zeros(solid.shape, dtype=bool)
        hold = 1.0 if prev is None else np.where(prev["line"] & held, 0.6, 1.0)
        for dy, dx in N4:
            ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
            line |= solid & ns & (ng != g) & (B["dep"] - nd > self.gap[g, ng] * hold)
        line &= ~self.flat[r]
        img[line] = self.outline
        return dict(img=img, solid=solid, reg=np.where(solid, reg, -1), tone=raw, line=line, near=near, lit_e=lit_e, far_e=far_e, g=g)


# --------------------------------------------------------------- 2D helpers ---
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def shifted(a, dy, dx, fill=0):
    """out[y, x] = a[y - dy, x - dx]."""
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def grow(m, nb=N4):
    out = m.copy()
    for dy, dx in nb:
        out |= shifted(m, dy, dx, False)
    return out


# ---------------------------------------------------------------- image i/o ---
def save_rgba(path, arr):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, _ = arr.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def to_rgba(idx, pal):
    p = np.array([hex_rgb(h) + (255,) for h in pal] + [(0, 0, 0, 0)], dtype=np.uint8)
    return p[np.where(idx < 0, len(pal), idx)]


def flat(c, bg):
    a = c[..., 3:4] > 0
    rgb = np.where(a, c[..., :3], np.array(hex_rgb(bg), np.uint8))
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.uint8)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def review(out, unit, cells, pal, anims, enter=()):
    """The review sheets: eight.png, floors.png, corpses.png, out/_views/<clip>.png (3x, on the deep blue) and <clip>_1x.png (all floors)."""
    views = os.path.join(out, "_views")
    im = lambda d, a, f: to_rgba(cells[(d, a, f)], pal)
    ds = [d for d in COMPASS if (d, "idle", 0) in cells]
    H = np.concatenate
    if len(ds) == 8:
        save_rgba(os.path.join(out, "eight.png"), H([H([big(flat(im(d, "idle", 0), FLOORS[0]), 4) for d in h_], 1) for h_ in (ds[:4], ds[4:])], 0))
        save_rgba(os.path.join(out, "floors.png"), H([H([big(flat(im(d, "idle", 0), bg), 2) for d in ds], 1) for bg in FLOORS], 0))
        save_rgba(os.path.join(views, "floors_1x.png"), H([H([flat(im(d, "idle", 0), bg) for d in ds], 1) for bg in FLOORS], 0))
        if (ds[0], "death", FRAMES - 1) in cells:
            save_rgba(os.path.join(out, "corpses.png"), H([H([big(flat(im(d, "death", FRAMES - 1), bg), 4) for d in h_], 1)
                                                          for h_, bg in ((ds[:4], FLOORS[0]), (ds[4:], FLOORS[2]))], 0))
    for a in anims:
        if (ds[0], a, FRAMES - 1) not in cells:
            continue
        st = {d: H([im(d, a, f) for f in range(FRAMES)], 1) for d in ds}
        for i, part_ in enumerate((ds[:4], ds[4:])):
            if part_:
                save_rgba(os.path.join(views, f"{a}_{'ab'[i]}.png"), H([big(flat(st[d], FLOORS[0]), 3) for d in part_], 0))
        save_rgba(os.path.join(views, f"{a}_1x.png"), H([H([flat(st[d], bg) for d in ds], 0) for bg in FLOORS[:3]], 1))


def flicker(cells, refs, d, a):
    """Per frame step: pixels changed / pixels changed although what is under them (and under all eight neighbours) did not move."""
    pairs = [(t, (t + 1) % FRAMES) for t in range(FRAMES if a in ("idle", "walk", "walk_attack") else FRAMES - 1)]
    ch = un = 0
    for p, q in pairs:
        df = cells[(d, a, p)] != cells[(d, a, q)]
        still = np.abs(refs[(d, a, p)] - refs[(d, a, q)]).max(-1) < 0.012
        ch += int(df.sum())
        un += int((df & ~grow(~still, N8)).sum())
    return ch / len(pairs), un / len(pairs)
