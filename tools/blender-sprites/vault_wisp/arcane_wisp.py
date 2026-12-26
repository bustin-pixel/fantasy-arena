"""Arcane Wisp -- a mote of loosed magic, the smallest thing in the Sealed Vault. No face, no limbs, not an animal.

Started as a copy of ../void_imp/void_imp.py (which, unchanged, redraws the game's Void Imp byte for byte: 48 files of 48);
the camera, the light, the scale, the ray caster, the hard steps, the one outline and the export are that script's. The body
is new, and nothing of the imp is in it.

WHAT IT IS  a jagged star of violet light, nine spikes in 3D round a WHITE-HOT core that is set forward of the middle; two or
three short crackling arcs round it; a tail of torn light streaming off behind; one broken rune shard of dull gold circling
it on a tilted ring, once a loop, behind the star for half of the way.
WHICH WAY IT FACES  the core leads, the tail trails: one pose in body space (forward = -Y), seen by eight cameras. From the
front the core is large and the tail goes up behind it; from behind the tail comes down towards the viewer and only a small
heart of the core shows through.
HOVERING  the anchor (40, 72) is the ground beneath it; the middle of the star is 24 px above it. No shadow, no soft glow
(alpha is 0 or 255; the game adds the glow).

CLIPS  8 frames each; frame 0 of idle and attack is the still.
  idle    the spikes swell and shrink in turn, the tail waves, the arcs crackle (each arc grows, stands, fades: two frames
          each), the shard goes round once, the body rides up and down a pixel.
  walk    flying: leaning into it, the spikes raked back, the tail longer.
  attack  1, 2 it draws in, small and tight and hard bright; 3 it flares FORWARD (nothing leaves it: the game draws the bolt);
          4 held; 5, 6 it ebbs; 7 the still. The middle never leaves x = 40.
  death   1, 2 it swells; 3 bursts; 4, 5 gutters to a few sparks while the shard drops and breaks; 6, 7 the pieces lie there:
          that is the corpse.
  enter   arcane_wisp_s_gather.png, 12 frames of 80 x 80, anchor (40, 72): see ENTER.

RUN (from the game's root; about 8 s):  vault_wisp/run.sh [--quick | --dirs se,ne | --anims attack | --enter | --no-gif | --out DIR]
Writes vault_wisp/out: 48 game files, enter/ and the review gif. view.sh makes the enlarged sheets. Nothing goes into the game.
"""

import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
os.makedirs(OUT, exist_ok=True)
UNIT = "arcane_wisp"

# ------------------------------------------------------- the sprite contract --
CELL, FRAMES, AX, GROUND_ROW = 80, 8, 40.0, 72
MID_PX = 24.0                                   # the star's middle, px above the ground row
K = int(arg("--ss", 4))
S_PX, AY = 25.118365245130892, GROUND_ROW - 0.0  # the approved imp's scale
ELEV = math.radians(30.0)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
QUICK = "--quick" in ARGV
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # upper left, a little in front; locked to the screen
PXZ = 1.0 / (S_PX * math.cos(ELEV))             # one pixel of height in model units
MID_Z = MID_PX * PXZ


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci("130a2b")                            # near-black, the darkest shade of its own violet
LIGHT = [ci(c) for c in ("4c1d95", "6236d6", "7c5cff", "a08aff", "c4b5fd", "f5f0ff")]    # the points ... the core
C_WHITE, C_ARC, C_ARC_DIM = LIGHT[5], LIGHT[4], LIGHT[2]
GOLD = {"L": ci("f0d892"), "G": ci("d6b25e"), "S": ci("8f6d30"), "D": ci("4d3614")}
C_DEAD = ci("35166b")                           # a spark on its way out

# ------------------------------------------------------------------ helpers ---
def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unitv(v):
    v = np.array(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-9)


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def shifted(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def grow(m):
    out = m.copy()
    for dy, dx in N4:
        out |= shifted(m, dy, dx, False)
    return out


# --------------------------------------------------------------- the figure ---
# The spikes: angle round the facing line (0 = up, + = towards its left), rake (degrees back from square; - = forward),
# length, half-width at the root, phase of its pulse. Model units; the star is about 16 px across.
SPIKES = [
    (-12, 6, 0.400, 0.090, 0.0), (52, -18, 0.455, 0.094, 2.1), (118, 20, 0.350, 0.086, 4.0), (166, -10, 0.455, 0.090, 1.1), (236, 14, 0.375, 0.088, 3.0),
    (292, -8, 0.480, 0.096, 5.2),
    (20, 50, 0.320, 0.066, 5.0), (86, 42, 0.280, 0.062, 0.7), (205, 46, 0.300, 0.066, 2.7), (262, 40, 0.250, 0.060, 4.6), (326, 48, 0.310, 0.066, 1.8),
]
STAR = 0.90                                     # all the spikes together: the star is about 17 px across from the front
CORE_Y = -0.115                                 # the core sits this far forward of the middle
HEART_R = 0.150                                 # the knot of light the spikes stand on
SHARD_R, SHARD_TILT, SHARD_PH = 0.470, -24.0, -48.0      # the shard's ring: radius, tilt (down on its left), where it is in the still


def spike(theta, rake, L, w):
    """A four-sided spike from the middle -> verts, tris, t (0 at the middle, 1 at the point)."""
    a, r = math.radians(theta), math.radians(rake)
    d = np.array([math.sin(a) * math.cos(r), math.sin(r), math.cos(a) * math.cos(r)])
    s1 = unitv(np.cross(d, (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)))
    s2 = np.cross(d, s1)
    base = d * 0.05
    V = [base + s1 * w, base + s2 * w, base - s1 * w, base - s2 * w, d * L]
    F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return np.array(V), F, np.array([0.12, 0.12, 0.12, 0.12, 1.0])


def octa(c, r):
    V = np.array(c) + r * np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], dtype=float)
    F = [(a, b, e) for a in (0, 1) for b in (2, 3) for e in (4, 5)]
    return V, F, np.zeros(6)


def star_mesh(C):
    """World-space triangles of the star (before the view turn), and each vertex's place along its spike."""
    Vs, Fs, Ts, off = [], [], [], 0
    parts = [octa((0, 0, 0), HEART_R * C["heart"])]
    for k, (th, rk, L, w, ph) in enumerate(SPIKES):
        pulse = 1.0 + 0.13 * math.sin(C["ph"] + ph)
        parts.append(spike(th, rk * C["rake_k"] + C["rake"], STAR * L * C["size"] * pulse, w * C["fat"]))
    if C["lance"] > 0:                          # the flare: a point of light straight ahead
        parts.append(spike(0, -89.0, C["lance"], 0.125))
    for V, F, t in parts:
        Vs.append(V); Fs += [(a + off, b + off, c + off) for a, b, c in F]; Ts.append(t); off += len(V)
    V = np.concatenate(Vs) @ rot("x", C["lean"]).T
    return V, np.array(Fs), np.concatenate(Ts)


def base_pose():
    return dict(z=0.0, size=1.0, fat=1.0, heart=1.0, rake=0.0, rake_k=1.0, lean=0.0, ph=0.0, core=5, hot=0, lance=0.0, point=0,
                tail=0.62, tail_w=1.0, wave=0.0, sway=0.050, bits=0,
                arcs=None, arc_r=1.0, shard=SHARD_PH, shard_r=1.0, star=True, sparks=None, gold=None)


BOB = [0, 0, 1, 1, 1, 1, 0, 0]
# the arcs, on the picture: where each starts (degrees, 0 = right, 90 = up) and how far round it goes. Each lives six frames
# (grows, stands, fades: two frames each) and they start two frames apart, so three are up at any time.
ARCS = [(14, 58), (190, 62), (104, 60), (284, 58)]


def arcs_at(f):
    out = []
    for k in range(4):
        age = (f - 2 * k) % 8
        if age < 6:
            out.append((k, age // 2, 0))
    return out


# ---- the way in, seen from the front: loose sparks (the game's) snap together. 0 a white point; 1 two short arcs; 2, 3 the core
# swells; 4 it all sucks back to one hard dot; 5 it bursts open too big; 6, 7, 8 it settles; 9 the shard comes round from
# behind; 10 the tail streams out; 11 the still.
ENTER = [
    dict(star=False, point=3, shard=None),
    dict(star=False, point=3, shard=None, arcs=[(0, 0, 0), (1, 0, 0)], arc_r=0.55),
    dict(star=False, point=7, shard=None, arcs=[(0, 0, 0), (1, 0, 0)], arc_r=0.78),
    dict(star=False, point=10, shard=None, arcs=[(0, 1, 0), (1, 1, 0), (3, 1, 0)], arc_r=1.04),
    dict(star=False, point=5, shard=None),
    dict(size=1.42, fat=1.20, heart=1.3, core=8, hot=1, tail=0.0, shard=None, arcs=[(0, 1, 0), (1, 1, 0), (2, 1, 0), (3, 1, 0)], arc_r=1.26),
    dict(size=0.74, fat=0.92, core=5, tail=0.0, shard=None, arcs=[(0, 1, 0), (1, 1, 0)], arc_r=0.90, z=0),
    dict(size=1.16, fat=1.06, core=6, tail=0.0, shard=None, arcs=[(2, 1, 0), (3, 1, 0)], arc_r=1.08, z=1),
    dict(size=1.0, core=5, tail=0.0, shard=None, arcs=[(2, 1, 0), (3, 1, 0)], z=1),
    dict(size=0.97, core=5, tail=0.0, shard=162.0, arcs=[(2, 2, 0), (3, 1, 0)], z=0),
    dict(size=1.0, core=5, tail=0.88, shard=246.0, arcs=[(3, 1, 0), (0, 0, 0)], z=0),
]


def channels(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    if anim == "enter":
        C.update(ph=0.0 if f > 7 else 0.8 * f, wave=0.0)
        C.update(ENTER[f])
        return C
    if anim in ("attack",) and f in (0, FRAMES - 1) or anim == "death" and f == 0:
        return channels("idle", 0)
    if anim == "idle":
        C.update(z=BOB[f], ph=ph, wave=ph, arcs=arcs_at(f), shard=SHARD_PH + 45.0 * f, bits=f + 1)
    elif anim == "walk":
        C.update(z=BOB[f] - 0.0, ph=ph, wave=ph, arcs=arcs_at(f), shard=SHARD_PH + 45.0 * f, bits=f + 1,
                 lean=16.0, rake=16.0, tail=0.78, tail_w=1.12, sway=0.060, arc_r=0.97)
    elif anim == "attack":
        A = {1: dict(size=0.76, fat=0.95, core=5, tail=0.34, arc_r=0.84, arcs=[(1, 1, 0), (3, 1, 0)], shard_r=0.86),
             2: dict(size=0.50, fat=0.92, core=5, hot=2, tail=0.18, tail_w=0.8, arc_r=0.66, arcs=[(1, 1, 0), (3, 1, 0)], shard_r=0.68),
             3: dict(size=1.32, fat=1.12, heart=1.25, rake=-34.0, core=7, hot=1, lance=0.86, tail=0.30, arc_r=1.16, arcs=[(0, 1, 1), (1, 1, 1), (3, 1, 1)], shard_r=1.10),
             4: dict(size=1.20, fat=1.08, heart=1.15, rake=-26.0, core=6, hot=1, lance=0.66, tail=0.34, arc_r=1.16, arcs=[(0, 1, 1), (1, 1, 1), (3, 1, 1)], shard_r=1.10),
             5: dict(size=1.05, fat=1.0, rake=-10.0, core=5, lance=0.0, tail=0.42, arc_r=1.0, arcs=[(2, 1, 0), (0, 2, 0)], shard_r=1.04),
             6: dict(size=0.92, fat=1.0, core=5, tail=0.46, arc_r=1.0, arcs=[(2, 1, 0), (3, 0, 0)], shard_r=1.0)}[f]
        C.update(z=[0, 0, 0, 1, 1, 1, 0, 0][f], ph=ph, wave=ph, shard=SHARD_PH + 360.0 * f / 7.0, **A)
    elif anim == "death":
        A = {1: dict(size=1.12, fat=1.15, heart=1.15, core=6, hot=1, tail=0.30, arc_r=1.06, arcs=[(0, 1, 0), (1, 1, 0)], shard_r=1.05),
             2: dict(size=1.38, fat=1.45, heart=1.55, core=8, hot=1, tail=0.10, arc_r=1.20, arcs=[(0, 1, 1), (1, 1, 1), (2, 1, 1), (3, 1, 1)], shard_r=1.15),
             3: dict(star=False, sparks=0, shard=None, gold=0),
             4: dict(star=False, sparks=1, shard=None, gold=1),
             5: dict(star=False, sparks=2, shard=None, gold=2),
             6: dict(star=False, sparks=3, shard=None, gold=3),
             7: dict(star=False, sparks=3, shard=None, gold=3)}[f]
        C.update(z=[0, 1, 2, 2, 0, 0, 0, 0][f], ph=ph, wave=ph)
        C.update(shard=SHARD_PH + 30.0 * f)
        C.update(A)
    return C


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5


def cast(W, F, tv):
    """-> cov, t (place along the spike), nl (facet towards the key), dep: means over the hits of each pixel."""
    bvh = BVHTree.FromPolygons(W.tolist(), [tuple(q) for q in F.tolist()], all_triangles=True)
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    P0, P1, P2 = W[F[:, 0]], W[F[:, 1]], W[F[:, 2]]
    n = np.cross(P1 - P0, P2 - P0)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n = np.where(((n @ VIEW) < 0)[:, None], -n, n)
    nl = n @ KEY
    cov, tm, lm = (np.zeros((CELL, CELL)) for _ in range(3))
    dep = np.full((CELL, CELL), 99.0)
    for y in range(y0, y1):
        for x in range(x0, x1):
            c, ts, ls, ds = 0, 0.0, 0.0, 0.0
            for j in range(K):
                up = (AY - (y + (j + 0.5) / K)) / S_PX
                for i in range(K):
                    o = np.array([((x + (i + 0.5) / K) - AX) / S_PX, 0.0, 0.0]) + UPV * up + VIEW * 6.0
                    h = bvh.ray_cast(tuple(o), _DIR)
                    if h[0] is None:
                        continue
                    q = F[h[2]]
                    p = np.array(h[0])
                    a, b, d = W[q[0]], W[q[1]], W[q[2]]
                    ar = np.linalg.norm(np.cross(b - a, d - a)) + 1e-12
                    w0, w1 = np.linalg.norm(np.cross(b - p, d - p)) / ar, np.linalg.norm(np.cross(d - p, a - p)) / ar
                    ts += w0 * tv[q[0]] + w1 * tv[q[1]] + max(1 - w0 - w1, 0.0) * tv[q[2]]
                    ls += nl[h[2]]
                    ds += h[3]
                    c += 1
            if c:
                cov[y, x], tm[y, x], lm[y, x], dep[y, x] = c / (K * K), ts / c, ls / c, ds / c
    return cov, tm, lm, dep


# --------------------------------------------------------------- the picture ---
def disc(size):
    """The core's fixed shapes: rows of (dx0, dx1) about a pixel corner (even sizes) or a pixel (odd sizes)."""
    rows = {1: [1], 3: [1, 3, 1], 4: [2, 4, 4, 2], 5: [3, 5, 5, 5, 3], 6: [4, 6, 6, 6, 6, 4], 7: [3, 5, 7, 7, 7, 5, 3], 8: [4, 6, 8, 8, 8, 8, 6, 4],
            9: [5, 7, 9, 9, 9, 9, 9, 7, 5], 10: [4, 8, 8, 10, 10, 10, 10, 8, 8, 4]}[size]
    out = []
    for r_, w in enumerate(rows):
        for c_ in range(w):
            out.append((r_ - size // 2, c_ - w // 2))
    return out


def disc_mask(px, py, size):
    m = np.zeros((CELL, CELL), dtype=bool)
    ox, oy = (int(round(px)), int(round(py))) if size % 2 == 0 else (int(math.floor(px)), int(math.floor(py)))
    for dy, dx in disc(size):
        if 0 <= oy + dy < CELL and 0 <= ox + dx < CELL:
            m[oy + dy, ox + dx] = True
    return m


def tail_layer(C, M):
    """Three torn streamers behind the star: 3D paths, drawn as tapering strokes -> (level map (-1 = none))."""
    lv = np.full((CELL, CELL), -1, dtype=int)
    if C["tail"] <= 0.12:
        return lv, []
    sub = [((x + 0.5) / 3 + _XX, (y + 0.5) / 3 + _YY) for x in range(3) for y in range(3)]
    ends = []
    # (sideways, up at the root; length; px half-width; phase; spread)
    for n_, (ox, oz, ln, wd, p_, spr) in enumerate(((0.085, -0.050, 0.70, 1.25, 1.9, 0.100), (-0.085, -0.050, 0.62, 1.25, 4.1, -0.100), (0.0, 0.085, 0.74, 1.30, 3.0, 0.0), (0.0, 0.0, 1.0, 1.95, 0.0, 0.0))):
        L = C["tail"] * ln
        pts, ss = [], np.linspace(0, 1, 13)
        for s in ss:
            w_ = C["sway"] * s ** 1.2
            pts.append((ox * (1 - 0.4 * s) + spr * s + w_ * math.sin(C["wave"] + p_ - 3.6 * s), 0.10 + L * s,
                        oz * (1 + 0.6 * s) + 0.7 * w_ * math.cos(C["wave"] + p_ - 3.6 * s)))
        q = project(np.array(pts) @ M.T + (0, 0, MID_Z + C["z"] * PXZ))
        cnt = np.zeros((CELL, CELL))
        smin = np.zeros((CELL, CELL))
        for sx, sy in sub:
            best = np.full((CELL, CELL), -9.0)
            sb = np.zeros((CELL, CELL))
            for i in range(len(q) - 1):
                a, b = q[i], q[i + 1]
                d = b - a
                u = np.clip(((sx - a[0]) * d[0] + (sy - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
                s = (i + u) / (len(q) - 1)
                r = wd * C["tail_w"] * (1 - s) ** 0.75 * (1.0 + 0.28 * np.sin(11.0 * s - C["wave"] + 2 * p_)) + 0.22
                e = r - np.hypot(sx - (a[0] + u * d[0]), sy - (a[1] + u * d[1]))
                m = e > best
                best = np.where(m, e, best)
                sb = np.where(m, s, sb)
            cnt += best > 0
            smin += sb
        on = cnt >= 4
        s_ = smin / 9
        lvl = np.where(s_ < 0.22, 3, np.where(s_ < 0.50, 2, np.where(s_ < 0.78, 1, 0)))
        if n_ < 3:
            lvl = np.maximum(lvl - 1, 0)
        lv = np.where(grow(on) & ~on & (lv >= 0), 0, lv)          # a dark line between one streamer and the next
        lv = np.where(on, lvl, lv)
        ends.append((q[-1], q[-1] - q[-3]))
    return lv, ends


def arc_px(k, stage, big_, r_, cx, cy, turn):
    """One arc as pixels: a jagged line round the star, part of it while it grows or fades."""
    a0, span = ARCS[k]
    n = 5
    seq = list(range(n)) if stage == 1 else list(range(0, 3)) if stage == 0 else list(range(2, n))
    pts = []
    for i in seq:
        th = math.radians(a0 + turn + span * (0.0, 0.20, 0.42, 0.72, 1.0)[i])
        jag = (8.4, 11.4, 9.8, 12.6, 10.4)[i] + 1.2 * (hash1(k * 7 + i + 31 * stage) - 0.5)
        pts.append((cx + r_ * jag * math.cos(th), cy - r_ * jag * math.sin(th)))
    out = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        m = max(int(round(max(abs(xb - xa), abs(yb - ya)))), 1)
        for j in range(m + 1):
            out.append((int(math.floor(xa + (xb - xa) * j / m)), int(math.floor(ya + (yb - ya) * j / m))))
    seen, uniq = set(), []
    for q in out:
        if q not in seen:
            seen.add(q); uniq.append(q)
    return uniq


# the shard and what it breaks into: stamps, one shape each. L lit, G gold, S shadow, D the cut rune
SHARD = [".LG", "LLG", "LDG", "GDS", "GS.", "S.."]
PIECES = {"a": ["..LLG", "LLDGS", "GGS.."], "b": ["LLG", "GDS", ".S."], "d": ["LS"]}


def stamp(img, solid, rows, x, y, outline=True):
    h, w = len(rows), len(rows[0])
    x, y = int(round(x - w / 2)), int(round(y - h / 2))
    m = np.zeros((CELL, CELL), dtype=bool)
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != "." and 0 <= y + j < CELL and 0 <= x + i < CELL:
                m[y + j, x + i] = True
    if outline:
        img[grow(m) & ~m] = C_OUT
    for j, r in enumerate(rows):
        for i, c in enumerate(r):
            if c != "." and 0 <= y + j < CELL and 0 <= x + i < CELL:
                img[y + j, x + i] = GOLD[c]
    return m


def draw(C, deg):
    ROOT = rot("z", deg)
    M = ROOT @ rot("x", C["lean"])
    mid = np.array([0.0, 0.0, MID_Z + C["z"] * PXZ])
    img = np.full((CELL, CELL), -1, dtype=int)
    cx, cy = project(mid)
    back = -math.cos(math.radians(deg))              # > 0: we see it from behind (the tail is on our side)
    solid = np.zeros((CELL, CELL), dtype=bool)

    # ---- where the shard is on its ring, and on which side of the star
    shard = None
    if C["shard"] is not None:
        a = math.radians(C["shard"])
        p = SHARD_R * C["shard_r"] * np.array([math.cos(a), math.sin(a), 0.0])
        p = rot("y", -SHARD_TILT) @ p
        w = ROOT @ p + mid
        shard = (project(w), float((ROOT @ p) @ VIEW) > 0)
    if C["star"]:
        V, F, tv = star_mesh(C)
        cov, t, nl, dep = cast(V @ ROOT.T + mid, F, tv)
        star = cov >= 0.40
        for _ in range(2):                           # no orphans, no pinholes
            nb = sum(shifted(star, dy, dx, False).astype(int) for dy, dx in N4)
            star = (star & (nb >= 1)) | (~star & (nb == 4))
        lvl = np.where(t < 0.30, 3, np.where(t < 0.52, 2, np.where(t < 0.74, 1, 0))) + (nl > 0.45).astype(int) - (nl < 0.05).astype(int) + C["hot"]
        edge = star & (~shifted(star, 1, 0, False) | ~shifted(star, 0, 1, False))       # open above, or open to the left
        lvl = np.where(edge, np.maximum(lvl, 1) + (t < 0.6), lvl)
        lvl = np.clip(lvl, 0, 4)
        tail, ends = tail_layer(C, ROOT @ rot("x", 0.2 * C["lean"]))
        star_px, tail_px = star, tail >= 0
        c3 = M @ np.array([0.0, CORE_Y, 0.0]) + mid
        size = C["core"] - (1 if back > 0.1 and C["core"] >= 5 else 0)
        core = disc_mask(*project(c3), size)
        ringc = grow(core) & ~core
        solid = star_px | tail_px | core | ringc
        img[grow(solid) & ~solid] = C_OUT
        L = np.array(LIGHT)
        img[tail_px] = L[tail[tail_px]]
        img[grow(star_px) & tail_px & ~star_px] = LIGHT[0]       # the star stands clear of its tail
        img[star_px] = L[lvl[star_px]]                          # (over the tail from behind too: it must stay a star in every view)
        # ---- the core: one fixed disc, forward of the middle; from behind only its heart shows through
        img[ringc] = LIGHT[4]
        img[core] = C_WHITE
        if C["bits"]:                                # torn off the tail's end: a scrap that goes on and dies
            end, d = ends[-1]
            d = d / max(np.linalg.norm(d), 1e-6)
            for f0 in (0, 4):
                age = (C["bits"] - 1 - f0) % 8
                if age < 4:
                    q = end + d * (1.6 + 1.5 * age)
                    x, y = int(math.floor(q[0])), int(math.floor(q[1]))
                    for dx in ((0, 1) if age < 2 else (0,)):
                        if img[y, x + dx] < 0:
                            img[y, x + dx] = LIGHT[(3, 2, 1, 1)[age]]
    if C["point"]:                                   # the gathering: nothing yet but the core
        core = disc_mask(*project(M @ np.array([0.0, CORE_Y, 0.0]) + mid), C["point"])
        solid = grow(core) if C["point"] > 3 else core
        img[grow(solid) & ~solid] = C_OUT
        img[solid] = LIGHT[4]
        img[core] = C_WHITE
    # ---- the arcs: bare light, no outline, only where nothing solid is
    if C["arcs"]:
        for k, stage, big_ in C["arcs"]:
            px = arc_px(k, stage, big_, C["arc_r"], cx, cy, deg * 0.5)
            for i, (x, y) in enumerate(px):
                if 3 <= x < CELL - 3 and 3 <= y < CELL - 3 and not solid[y, x]:
                    img[y, x] = C_ARC_DIM if i in (0, len(px) - 1) else C_WHITE if i == len(px) // 2 else C_ARC
    if shard and shard[1]:
        stamp(img, solid, SHARD, *shard[0])
    elif shard:                                      # behind the star: what shows of it, unless that is only a crumb
        tmp = np.full((CELL, CELL), -1, dtype=int)
        gold_ = stamp(tmp, solid, SHARD, *shard[0])
        hid = grow(solid) if solid.any() else solid
        if (gold_ & ~hid).sum() >= 6:
            m = (tmp >= 0) & ~hid
            img[m] = tmp[m]
    if C["sparks"] is not None:
        dying(img, C, ROOT, mid)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img


BURST = [(0.9, 0.1, 0.5), (-0.8, -0.3, 0.6), (0.2, 0.7, 0.8), (-0.3, -0.8, -0.3), (0.7, -0.5, -0.4), (-0.7, 0.5, -0.2), (0.1, 0.2, -1.0), (0.0, -0.4, 1.0), (-1.0, 0.0, 0.1)]


def dying(img, C, ROOT, mid):
    """The burst, the sparks that are left of it, the shard's fall. Every scrap keeps its own way out from frame to frame."""
    s = C["sparks"]
    cx, cy = project(mid)

    def put(x, y, c):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 3 <= x < CELL - 3 and 3 <= y <= GROUND_ROW:
            img[y, x] = c

    if s == 0:                                      # the last of the core, torn open
        m = disc_mask(cx, cy, 6)
        img[grow(m) & ~m] = LIGHT[3]
        img[m] = C_WHITE
    for k, d in enumerate(BURST):
        d = unitv(ROOT @ np.array(d))
        v = np.array([d[0], -float(d @ UPV)])
        n_ = unitv(v)
        far = 11.5 + 3.5 * hash1(k + 9)
        side = np.array([-n_[1], n_[0]])
        if s == 0:                                  # the spikes torn loose and flung out: broad at the root, one point at the end
            r0 = 6.0 + 2.0 * hash1(k)
            for r in np.arange(r0, far + 1.0, 0.4):
                f_ = (r - r0) / (far + 1.0 - r0)
                for q in ((0, 1) if f_ < 0.55 else (0,)):
                    put(cx + n_[0] * r + side[0] * q, cy + n_[1] * r + side[1] * q, LIGHT[4 if f_ < 0.30 else 2 if f_ < 0.75 else 1])
        elif s == 1 and k not in (3, 6):            # scraps, sinking
            x, y = cx + n_[0] * (far + 0.5), cy + n_[1] * (far + 0.5) + 4
            for dx, dy_, c in ((-1, 0, 2), (1, 0, 2), (0, -1, 2), (0, 1, 2), (0, 0, 4)) if k % 2 else ((0, 0, 4), (1, 0, 3), (0, 1, 2), (1, 1, 1)):
                put(x + dx, y + dy_, LIGHT[c])
            put(x - n_[0] * 3, y - n_[1] * 3 - 1, LIGHT[1])
        elif s == 2 and k in (0, 1, 5, 7, 8):       # a few left
            x, y = cx + n_[0] * far, cy + n_[1] * far + 13
            put(x, y, LIGHT[3])
            put(x + 1, y, LIGHT[1])
            put(x, y - 1, LIGHT[1])

    # ---- the shard: it drops, breaks, and lies there
    at = lambda x, y, z: project(ROOT @ np.array([x, y, 0.0]) + np.array([0, 0, z * PXZ]))
    none = np.zeros((CELL, CELL), dtype=bool)
    lay = lambda t, ps: [stamp(t, none, PIECES[n_], *(np.array(at(x, y, z)) + (0, dy))) for n_, x, y, z in ps]
    if C["gold"] == 0:
        stamp(img, none, SHARD, *at(0.20, -0.26, 21.0))
    elif C["gold"] == 1:
        stamp(img, none, SHARD, *at(0.14, -0.16, 9.0))
    else:
        ps = [("d", 0.34, 0.12, 4.0), ("b", -0.24, 0.12, 5.0), ("a", 0.06, -0.02, 1.0)] if C["gold"] == 2 else [("d", 0.30, 0.14, 0.0), ("b", -0.19, 0.10, 0.0), ("a", 0.05, -0.04, 0.0)]
        ps.sort(key=lambda q: -(ROOT @ np.array([q[1], q[2], 0.0]))[1])          # the nearer piece over the farther
        t, dy = np.full((CELL, CELL), -1, dtype=int), -6
        lay(t, ps)
        dy += GROUND_ROW - int(np.nonzero((t >= 0).any(1))[0].max())             # the lowest piece rests on the ground row
        t[:] = -1
        lay(t, ps)
        img[t >= 0] = t[t >= 0]


# ---------------------------------------------------------------- image i/o ---
def save_rgba(path, arr):
    h, w, _ = arr.shape
    im = bpy.data.images.new("out", w, h, alpha=True)
    im.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def to_rgba(idx):
    pal = np.array([hex_rgb(h) + (255,) for h in PAL] + [(0, 0, 0, 0)], dtype=np.uint8)
    return pal[np.where(idx < 0, len(PAL), idx)]


# -------------------------------------------------------------------- render --
cells = {}
for dname, deg in DIRS:
    for anim in (["idle"] if QUICK else ANIMS):
        for f in ([0] if QUICK else range(FRAMES)):
            if anim == "attack" and f in (0, FRAMES - 1) or anim == "death" and f == 0:
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
            elif anim == "death" and f == FRAMES - 1:
                cells[(dname, anim, f)] = cells[(dname, anim, f - 1)].copy()
            else:
                cells[(dname, anim, f)] = draw(channels(anim, f), deg)
    print(f"[wisp] {dname} done ({time.time() - T0:.0f}s)", flush=True)

for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    if QUICK:
        continue
    for a in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))

if not PARTIAL or "--enter" in ARGV:
    strip = [draw(channels("enter", f), 0) for f in range(len(ENTER))] + [cells[("s", "idle", 0)]]
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_gather.png"), np.concatenate([to_rgba(im) for im in strip], 1))
    for f, im in enumerate(strip):
        ys, xs = np.nonzero(im >= 0)
        print(f"[enter] {f:2d}: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
        cells[("enter", "enter", f)] = im

used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[wisp] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > GROUND_ROW:
        print(f"[wisp] WARNING {d_} {a_} {f_}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
    if a_ == "idle" and f_ == 0:
        print(f"[wisp] {d_:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")

if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=283038", "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=180)
    print("[wisp] all.gif:", (res.stdout or res.stderr).strip())
print(f"[wisp] done in {time.time() - T0:.0f}s -> {OUT}")
