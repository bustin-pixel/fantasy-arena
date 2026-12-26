"""Gargoyle -- waking stone, off the roof of the Fallen Cathedral: a Blender-built, Blender-animated monster drawn as hard pixel
art in the language of the game's pixel roster (public/sprites/pixel/blender).

  blender -b --factory-startup -P tools/blender-sprites/cathedral_gargoyle/gargoyle.py        (or ./run.sh)

This file began as a copy of the approved Imp (../vault_imp/imp.py), which it redrew byte for byte (48 of 48) before anything was
changed; nothing of the Imp's body is left. The camera, the light, the ray cast through the sprite's own pixel grid, the outline and
the export are the roster's (raycore.py); the way stone is cut and toned (hewn blocks, one tone a face) is the Rune Golem's.

WHO IT IS  It walks crouched on its hind feet and its knuckles. A broad slab of a chest, long heavy arms, short bent hind legs, a thin
  tail with a spade, a flat snarling face under a heavy brow, short horns, long ears, cold eyes; stone wings half folded on its back,
  a piece broken out of the right one. Warm weathered granite, two deep cracks, moss in the folds, bird lime down the left shoulder.

WHAT KEEPS IT STILL  A face of stone has one tone, and changes it only when the light on it has clearly changed. The idle moves by whole
  pixels. Cracks, moss, lime, mouth and eyes are strokes that ride on the block they are cut into; which of them a view shows is decided
  once, from its still.

CLIPS  8 frames each. idle: a statue that breathes, the eyes dim and brighten, once a loop the head turns. walk: one limb at a time.
  attack: 1, 2 it rears up and the wings snap open; 3 the RIGHT claw has come down and across and ends level; 4, 5 held; 7 the still.
  death: the eyes go out, cracks run, it comes apart: lumps of stone, the horned head on top.
  out/enter/gargoyle_shadow.png (8 frames of 64) and gargoyle_s_land.png (14 frames of 112, anchor (56, 104)).

Options (after --):  --quick (stills only)   --dirs se,ne   --anims idle,walk   --enter-only   --no-gif   --out <dir>
Model axes: X = side (+X is its LEFT), -Y = front, Z = up. 0.02 is one pixel.
"""

import math
import os
import subprocess
import sys
import time
from itertools import combinations

import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import raycore                 # noqa: E402
from raycore import *          # noqa: E402,F401,F403

raycore.FLOORS = FLOORS = ("202030", "304050", "301020", "304030", "504030")      # the cathedral's floors, as the brief samples them
T0 = time.time()
UNIT = "gargoyle"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV
ALL_ANIMS = ["idle", "walk", "attack", "death"]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ALL_ANIMS if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
CELL, GROUND = 80, 72
S_PX = float(arg("--scale", 47.5))

# ------------------------------------------------------------------ palette ---
RAMPS = {  # five tones, dark to light
    "stone": ("37322d", "57534e", "746d63", "8f877c", "c7bda9"),
    "web":   ("2b2825", "3f3a35", "57534e", "746d63", "8f877c"),        # the skin of the wings: a step darker than the body before it
    "bone":  ("3f3a35", "57534e", "746d63", "8f877c", "c7bda9"),
    "claw":  ("57534e", "8f877c", "c7bda9", "e6dfcf", "e6dfcf"),
    "core":  ("1d1916",) * 5,
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_JOINT, C_DEEP = ci("120f0d"), ci("1d1916"), ci("2b2825")
C_MOSS = (ci("3d4c30"), ci("5f7a4a"), ci("86a066"))
C_LIME = (ci("a9a195"), ci("e6dfcf"))
C_TOOTH = ci("e6dfcf")
C_EYE = {0: (C_JOINT, C_JOINT), 1: (ci("5d6b94"), ci("5d6b94")), 2: (ci("9db4f0"), ci("c9d8ff")), 3: (ci("c9d8ff"), ci("ffffff"))}      # out, dim, as they stand, blazing: (rim, heart)
REGIONS = [("stone", 1.0), ("web", 0.9), ("bone", 1.35), ("claw", 1.7), ("core", 0.8)]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
REG_W = np.array([r[1] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[0]]] for r in REGIONS])
TONES = np.array([0.02, 0.36, 0.66, 0.91])      # N.L where one tone of stone becomes the next
T_HYST = 0.08
SHADE = 0.38                                    # how much darker a cast shadow makes the light on a face


# ------------------------------------------------------------- hewn blocks ----
def rnd(seed, k):
    return hash1(seed * 57.13 + k * 7.77 + 3.0)


def clip_solid(polys, n, d):
    """Cut a convex solid (a list of face loops, outward) by the plane n.x <= d; the cut becomes a face."""
    out, cap = [], []
    for loop in polys:
        s = loop @ n - d
        keep = []
        for i in range(len(loop)):
            j = (i + 1) % len(loop)
            if s[i] <= 1e-9:
                keep.append(loop[i])
            if (s[i] < -1e-9 and s[j] > 1e-9) or (s[i] > 1e-9 and s[j] < -1e-9):
                p = loop[i] + (loop[j] - loop[i]) * (s[i] / (s[i] - s[j]))
                keep.append(p)
                cap.append(p)
            elif abs(s[i]) <= 1e-9:
                cap.append(loop[i])
        if len(keep) >= 3:
            out.append(np.array(keep))
    if len(cap) >= 3:
        cap = np.array(cap)
        c = cap.mean(0)
        u = unitv(np.cross(n, (0.31, 0.77, 0.55)))
        w = np.cross(n, u)
        o = cap[np.argsort(np.arctan2((cap - c) @ w, (cap - c) @ u))]
        good = [o[0]]
        for p in o[1:]:
            if np.linalg.norm(p - good[-1]) > 1e-5:
                good.append(p)
        if len(good) > 3 and np.linalg.norm(good[-1] - good[0]) < 1e-5:
            good.pop()
        if len(good) >= 3:
            out.append(np.array(good))
    return out


def hewn(size, seed, top=(1.0, 1.0), bot=(1.0, 1.0), lean=(0.0, 0.0), chip=0.15, edge=0.85, corner=0.70):
    """A box with its edges and corners knocked off by planes."""
    hx, hy, hz = (0.5 * s for s in size)
    P = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k, o = (top, lean) if sz > 0 else (bot, (0.0, 0.0))
                P[(sx, sy, sz)] = np.array([sx * hx * k[0] + o[0], sy * hy * k[1] + o[1], sz * hz])
    q = lambda *ks: np.array([P[k] for k in ks])
    polys = [q((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), q((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)),
             q((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), q((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)),
             q((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)), q((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))]
    small, planes, k = min(size), [], 0
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for sa in (-1, 1):
            for sb in (-1, 1):
                k += 1
                if rnd(seed, k) > edge:
                    continue
                n = np.zeros(3)
                t = math.radians(45 + 26 * (rnd(seed, k + 20) - 0.5))
                n[a], n[b] = sa * math.cos(t), sb * math.sin(t)
                n[3 - a - b] = 0.32 * (rnd(seed, k + 40) - 0.5)
                planes.append((unitv(n), small * chip * (0.45 + 1.0 * rnd(seed, k + 60))))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k += 1
                if rnd(seed, k) > corner:
                    continue
                n = unitv([sx * (0.7 + 0.6 * rnd(seed, k + 20)), sy * (0.7 + 0.6 * rnd(seed, k + 40)), sz * (0.7 + 0.6 * rnd(seed, k + 60))])
                planes.append((n, small * chip * 1.9 * (0.6 + 0.8 * rnd(seed, k + 80))))
    full = np.concatenate(polys)
    for n, d in planes:
        polys = clip_solid(polys, n, float((full @ n).max()) - d)
    return polys


def hull(points):
    """The convex solid round some points, as face loops (brute force: a handful of points)."""
    P = np.array(points, dtype=float)
    c, seen, out = P.mean(0), [], []
    for i, j, k in combinations(range(len(P)), 3):
        n = np.cross(P[j] - P[i], P[k] - P[i])
        if np.linalg.norm(n) < 1e-9:
            continue
        n = unitv(n)
        if n @ (P[i] - c) < 0:
            n = -n
        d = float(n @ P[i])
        if (P @ n > d + 1e-6).any() or any(np.linalg.norm(n - m) < 1e-4 and abs(d - e) < 1e-5 for m, e in seen):
            continue
        seen.append((n, d))
        on = P[np.abs(P @ n - d) < 1e-6]
        q = on.mean(0)
        u = unitv(on[0] - q)
        w = np.cross(n, u)
        out.append(on[np.argsort(np.arctan2((on - q) @ w, (on - q) @ u))])
    return out


def cone(path, radii, n=5, flat=1.0, up=(0, 1, 0)):
    """A bent spike or bone: convex pieces between rings of n points -> a list of solids."""
    path = [np.array(p, dtype=float) for p in path]
    rings = []
    for i, p in enumerate(path):
        t = unitv(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        s = unitv(np.cross(t, np.array(up, dtype=float)))
        m = np.cross(s, t)
        rings.append(np.array([p + s * radii[i] * flat * math.cos(2 * math.pi * (k + 0.5) / n) + m * radii[i] * math.sin(2 * math.pi * (k + 0.5) / n) for k in range(n)]))
    return [hull(np.concatenate([a, b])) for a, b in zip(rings[:-1], rings[1:])]


# ------------------------------------------------------------------- parts ----
PARTS, PN = [], {}       # dict(name, V local, F tris, f (its face per tri), m (its matrix), blk, reg, bias, caster, two)
F_PART, F_REGL, F_BIASL = [], [], []


def solid(name, polys, m, reg="stone", bias=0.0, caster=True, at=None, turn=None, blk=None):
    if m in ("H", "J"):
        polys = [np.asarray(l) * HEAD_K for l in polys]
        at = None if at is None else np.asarray(at) * HEAD_K
    R, o = np.eye(3) if turn is None else np.asarray(turn), np.zeros(3) if at is None else np.asarray(at, dtype=float)
    V, F, fid = [], [], []
    cc = np.concatenate(polys).mean(0) @ R.T + o
    for loop in polys:
        L = loop @ R.T + o
        n = sum(np.cross(L[i] - L[0], L[(i + 1) % len(L)] - L[0]) for i in range(len(L)))
        if 0.5 * np.linalg.norm(n) < 1e-7:
            continue
        if n @ (L.mean(0) - cc) < 0:
            L = L[::-1]
        base = len(V)
        V += list(L)
        for i in range(1, len(L) - 1):
            F.append((base, base + i, base + i + 1))
            fid.append(len(F_PART))
        F_PART.append(len(PARTS)), F_REGL.append(RI[reg]), F_BIASL.append(bias)
    PN[name] = len(PARTS)
    PARTS.append(dict(name=name, V=np.array(V), F=np.array(F, dtype=np.int64), f=np.array(fid), m=m, blk=blk or m, caster=caster, two=False))
    return PARTS[-1]


def block(name, m, size, at, seed, reg="stone", bias=0.0, caster=True, turn=None, blk=None, **kw):
    return solid(name, hewn(size, seed, **kw), m, reg, bias, caster, at, turn, blk)


def solids(name, lst, m, **kw):
    for i, s in enumerate(lst):
        solid(f"{name}{i}", s, m, **kw)


# --- proportions
WAIST = np.array([0.0, 0.120, 0.420])            # the trunk turns about it
NECK = np.array([0.0, -0.185, 0.725])
HEAD_K = 1.16                                    # the head is drawn this much larger than its blocks below
SHO = np.array([0.225, -0.060, 0.595])
HIP = np.array([0.120, 0.215, 0.300])
UA, FA = 0.285, 0.285
TH, SH = 0.210, 0.200
WRIST_Z = 0.125                                  # the wrist above the knuckles
ANKLE_Z = 0.070
WROOT = np.array([0.090, 0.085, 0.655])          # the left wing's root

block("pelvis", "P", (0.270, 0.230, 0.210), (0.0, 0.215, 0.325), 11, bias=-0.06, chip=0.18, bot=(0.80, 0.80))
block("belly", "B", (0.300, 0.300, 0.200), (0.0, 0.085, 0.430), 12, bias=-0.14, chip=0.14, turn=rot("x", 40.0), blk="P")
block("chest", "B", (0.430, 0.310, 0.330), (0.0, -0.035, 0.555), 13, chip=0.17, turn=rot("x", 32.0), bot=(0.78, 0.86), top=(0.92, 0.80), caster=True)
for _s in (-1, 1):       # two slabs for a breast
    block(f"pec{_s}", "B", (0.205, 0.070, 0.190), (_s * 0.104, -0.180, 0.525), 15 + _s, chip=0.20, turn=rot("x", 14.0) @ rot("z", _s * -7.0), bot=(0.72, 0.8), blk=f"pec{_s}", caster=False)
block("neck", "B", (0.200, 0.200, 0.150), (0.0, -0.130, 0.690), 18, bias=-0.14, chip=0.20, turn=rot("x", 40.0), top=(0.8, 0.8), caster=False, blk="neck")
for _k, (_y, _z) in enumerate(((0.110, 0.655), (0.285, 0.440))):      # the ridge of the back
    solid(f"spine{_k}", hull([(0.030, _y - 0.05, _z + 0.03), (-0.030, _y - 0.05, _z + 0.03), (0.030, _y - 0.01, _z - 0.05), (-0.030, _y - 0.01, _z - 0.05), (0, _y + 0.050, _z + 0.035)]),
          "B" if _k < 1 else "P", bias=0.10, caster=False, blk="B" if _k < 1 else "P")

# ---- the head (origin: the neck): flat face, heavy brow, underhung jaw, long ears, short horns
block("skull", "H", (0.240, 0.220, 0.190), (0.0, -0.075, 0.075), 31, chip=0.17, top=(0.80, 0.84), bot=(0.90, 0.9))
solid("brow", hull([(-0.140, -0.170, 0.128), (0.140, -0.170, 0.128), (-0.128, -0.120, 0.160), (0.128, -0.120, 0.160), (-0.128, -0.218, 0.098), (0.128, -0.218, 0.098),
                    (0.0, -0.245, 0.072), (0.0, -0.225, 0.118), (0.0, -0.13, 0.165), (-0.10, -0.08, 0.10), (0.10, -0.08, 0.10)]), "H", bias=0.10, blk="brow", caster=False)
solid("muzzle", hull([(-0.050, -0.185, 0.070), (0.050, -0.185, 0.070), (-0.092, -0.180, 0.000), (0.092, -0.180, 0.000), (-0.045, -0.235, 0.020), (0.045, -0.235, 0.020),
                      (-0.030, -0.232, 0.045), (0.030, -0.232, 0.045), (-0.090, -0.08, 0.0), (0.090, -0.08, 0.0)]), "H", bias=0.02, blk="muzzle", caster=False)
block("maw", "H", (0.180, 0.130, 0.050), (0.0, -0.145, -0.010), 33, reg="core", chip=0.05, caster=False, blk="maw")
solid("jaw", hull([(-0.102, -0.190, -0.030), (0.102, -0.190, -0.030), (-0.062, -0.248, -0.030), (0.062, -0.248, -0.030), (-0.112, -0.06, -0.020), (0.112, -0.06, -0.020),
                   (-0.046, -0.200, -0.085), (0.046, -0.200, -0.085), (-0.07, -0.05, -0.075), (0.07, -0.05, -0.075)]), "J", bias=0.22, blk="jaw", caster=False)
for _s in (-1, 1):
    solid(f"ear{_s}", hull([(_s * 0.105, -0.060, 0.120), (_s * 0.110, -0.075, 0.040), (_s * 0.110, 0.010, 0.080), (_s * 0.175, 0.010, 0.142), (_s * 0.185, -0.015, 0.085), (_s * 0.280, 0.125, 0.185)]),
          "H", bias=0.0, blk=f"ear{_s}", caster=False)
    solids(f"horn{_s}", cone([(_s * 0.074, -0.095, 0.130), (_s * 0.122, -0.090, 0.200), (_s * 0.130, -0.105, 0.258), (_s * 0.108, -0.130, 0.308)], [0.036, 0.030, 0.021, 0.006], 5), "H", reg="bone", bias=0.12, blk=f"horn{_s}", caster=False)

# ---- the arms, hanging along -Z: thin above, a boulder of a forearm, three thick fingers with claws
for _n, _s in (("r", -1), ("l", 1)):
    block(f"sho_{_n}", f"S{_n}", (0.215, 0.250, 0.215), (_s * 0.014, 0.005, 0.005), 40 + _s, bias=0.04, chip=0.20, top=(0.80, 0.80), caster=False)
    block(f"ua_{_n}", f"U{_n}", (0.145, 0.165, 0.270), (0.0, 0.0, -0.165), 43 + _s, bias=-0.04, chip=0.18)
    block(f"fa_{_n}", f"A{_n}", (0.205, 0.205, 0.300), (0.0, 0.0, -0.140), 46 + _s, bias=0.02, chip=0.20, top=(0.70, 0.72), bot=(1.0, 0.95))
    block(f"palm_{_n}", f"D{_n}", (0.200, 0.180, 0.090), (0.0, 0.010, -0.040), 49 + _s, bias=0.0, chip=0.16, caster=False)
    for _j in range(3):
        _x = (_j - 1) * 0.068
        solid(f"fin{_j}_{_n}", hewn((0.058, 0.120, 0.080), 60 + _j * 3 + _s, chip=0.16, corner=0.3), f"D{_n}", at=(_x, -0.030, -0.085), bias=0.02, blk=f"fin{_j}{_n}", caster=False)
        solid(f"claw{_j}_{_n}", hull([(_x - 0.023, 0.0, 0.020), (_x + 0.023, 0.0, 0.020), (_x - 0.021, 0.0, -0.022), (_x + 0.021, 0.0, -0.022), (_x, -0.090, -0.030), (_x, -0.05, 0.02)]),
              f"C{_n}", reg="claw", blk=f"claw{_n}", caster=False)
# ---- the hind legs: short, bent, a clawed foot
for _n, _s in (("r", -1), ("l", 1)):
    block(f"th_{_n}", f"T{_n}", (0.150, 0.175, 0.255), (0.0, 0.0, -0.105), 80 + _s, bias=-0.02, chip=0.20, bot=(0.80, 0.80))
    block(f"sh_{_n}", f"I{_n}", (0.095, 0.105, 0.225), (0.0, 0.0, -0.100), 83 + _s, bias=-0.05, chip=0.18)
    block(f"foot_{_n}", f"F{_n}", (0.140, 0.180, 0.075), (0.0, -0.040, 0.038), 86 + _s, bias=0.0, chip=0.18, top=(0.80, 0.80), caster=False)
    for _j in range(3):
        _x = (_j - 1) * 0.046
        solid(f"toe{_j}_{_n}", hull([(_x - 0.018, -0.115, 0.045), (_x + 0.018, -0.115, 0.045), (_x - 0.020, -0.115, 0.002), (_x + 0.020, -0.115, 0.002), (_x, -0.180, 0.003), (_x, -0.150, 0.030)]),
              f"F{_n}", reg="claw", blk=f"toe{_n}", caster=False)

for _i, _z in enumerate((0.085, 0.070, 0.075, 0.085, 0.075, 0.050)):          # small stuff, only there when it breaks
    block(f"rub{_i}", f"R{_i}", (_z * 1.15, _z, _z * 0.8), (0, 0, 0), 95 + _i, bias=0.04, chip=0.22, caster=False)

# ---- the wings and the tail bend: their corners are placed anew in every pose ("live" parts; V here only gives the count)
LIVE = {}


def live(name, nv, quads, faces, reg, blk, bias=0.0, two=False, caster=False):
    """quads: vertex loops (3 or 4); faces: per loop, the number of the stone face it belongs to."""
    F, fid, base = [], [], len(F_PART)
    for q, fc in zip(quads, faces):
        F.append((q[0], q[1], q[2])), fid.append(base + fc)
        if len(q) == 4:
            F.append((q[0], q[2], q[3])), fid.append(base + fc)
    for _ in range(max(faces) + 1):
        F_PART.append(len(PARTS)), F_REGL.append(RI[reg]), F_BIASL.append(bias)
    PN[name] = len(PARTS)
    PARTS.append(dict(name=name, V=np.zeros((nv, 3)), F=np.array(F, dtype=np.int64), f=np.array(fid), m="live", blk=blk, caster=caster, two=two))


BN = 5         # sides of a bone


def bone_quads(nr):
    q, f = [], []
    for i in range(nr - 1):
        for k in range(BN):
            a, b = i * BN + k, i * BN + (k + 1) % BN
            q.append((a, b, b + BN, a + BN))
            f.append(k)
    q += [tuple(range(3)), (0, 2, 3), (0, 3, 4)]
    f += [0, 0, 0]
    return q, f


def bone_verts(path, radii, up=(0, 1, 0)):
    path = [np.array(p, dtype=float) for p in path]
    out = []
    for i, p in enumerate(path):
        t = unitv(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        s = unitv(np.cross(t, np.array(up, dtype=float) + 1e-3))
        m = np.cross(s, t)
        out += [p + s * radii[i] * math.cos(2 * math.pi * k / BN) + m * radii[i] * math.sin(2 * math.pi * k / BN) for k in range(BN)]
    return np.array(out)


PU, PT = 4, 6        # a panel of the wing: PU steps out from the wrist, PT across; folded down its middle, so two faces
_pq, _pf = [], []
for _i in range(PU):
    for _j in range(PT):
        _a = _i * (PT + 1) + _j
        _pq.append((_a, _a + 1, _a + PT + 2, _a + PT + 1))
        _pf.append(0 if _j < PT // 2 else 1)
for _n in "lr":
    for _k in range(3):                      # leading finger - second - third - body
        live(f"web{_k}_{_n}", (PU + 1) * (PT + 1), _pq, _pf, "web", f"W{_n}", two=True, bias=-0.02 * _k)
    live(f"warm_{_n}", 3 * BN, *bone_quads(3), "bone", f"Wb{_n}", bias=0.04)
    for _k in range(3):
        live(f"wfin{_k}_{_n}", 3 * BN, *bone_quads(3), "bone", f"Wb{_n}", bias=0.02)
    live(f"wclaw_{_n}", 2 * BN, *bone_quads(2), "claw", f"Wb{_n}")
TAIL_N = 9
live("tail", TAIL_N * BN, *bone_quads(TAIL_N), "stone", "tail", bias=0.02)
live("spade", 5, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 1, 2, 3)], [0, 1, 2, 3, 4], "stone", "spade", bias=0.05, two=True)

F_PART, F_REG, F_BIAS = np.array(F_PART), np.array(F_REGL), np.array(F_BIASL)
_blks = sorted({p["blk"] for p in PARTS})
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
P_CORE = np.array([F_REG[p["f"][0]] == RI["core"] for p in PARTS])
_off = 0
for _p in PARTS:
    _p["sl"] = slice(_off, _off + len(_p["V"]))
    _p["o"] = _off
    _off += len(_p["V"])
NV = _off
TRIS = np.concatenate([p["F"] + p["o"] for p in PARTS])
TFACE = np.concatenate([p["f"] for p in PARTS])
F_TWO = np.array([PARTS[i]["two"] for i in F_PART])
TRIS_LIST = [tuple(t) for t in TRIS.tolist()]
CAST_LIST = [tuple(t) for t in np.concatenate([p["F"] + p["o"] for p in PARTS if p["caster"]]).tolist()]
FEET = [i for i, p in enumerate(PARTS) if p["m"] in ("Dr", "Dl", "Cr", "Cl", "Fr", "Fl")]
JAW_PIV = np.array([0.0, -0.050, -0.030]) * HEAD_K

# ---- the wings' shapes: the left wing's corners from its root (x out, y back, z up): elbow, wrist, three finger tips, the seam on the back
WINGS = {k: np.array(v) for k, v in dict(
    fold=[(0.150, 0.070, 0.065), (0.340, 0.130, 0.115), (0.465, 0.310, -0.200), (0.330, 0.400, -0.320), (0.160, 0.350, -0.330), (0.010, 0.100, -0.200)],
    half=[(0.165, 0.060, 0.090), (0.360, 0.110, 0.170), (0.515, 0.230, -0.120), (0.390, 0.310, -0.280), (0.200, 0.290, -0.320), (0.010, 0.095, -0.205)],
    snap=[(0.190, 0.040, 0.110), (0.390, 0.070, 0.225), (0.550, 0.130, -0.020), (0.445, 0.200, -0.250), (0.240, 0.210, -0.310), (0.010, 0.090, -0.210)],
    wide=[(0.240, 0.020, 0.130), (0.490, 0.020, 0.250), (0.875, 0.060, 0.020), (0.720, 0.130, -0.340), (0.370, 0.150, -0.420), (0.010, 0.080, -0.260)],
).items()}


def wing_verts(K_, side, billow=0.030, notch=False):
    """Corner points of one wing -> {part: vertices}, all from its root; side mirrors it."""
    E, W, T1, T2, T3, B = (np.array(p, dtype=float) for p in K_)
    R0 = np.zeros(3)
    out = {}
    nrm = unitv(np.cross(T1 - W, T3 - W))
    if nrm[1] < 0:
        nrm = -nrm                      # the hollow of the wing opens forward: its skin bellies to the rear
    tips = [(T1, T2), (T2, T3)]
    for k in range(3):
        V = []
        for i in range(PU + 1):
            s = i / PU
            for j in range(PT + 1):
                t = j / PT
                if k < 2:
                    a, b = tips[k]
                    sm = 1.0 - (0.30, 0.26)[k] * math.sin(math.pi * t) ** 0.8
                    if notch and k == 0 and j in (2, 3):
                        sm -= 0.24
                    p = W + (lerp(a, b, t) - W) * (s * sm)
                else:                   # from the arm of the wing down to the seam on the back
                    top = lerp(W, E, t * 2) if t < 0.5 else lerp(E, R0, t * 2 - 1)
                    low = lerp(T3, B, t)
                    sm = 1.0 - 0.20 * math.sin(math.pi * t) ** 0.8
                    p = top + (low - top) * (s * sm)
                p = p + nrm * billow * math.sin(math.pi * t) * (0.3 + 0.7 * s)
                V.append(p)
        out[f"web{k}"] = np.array(V)
    out["warm"] = bone_verts([R0, E, W], [0.040, 0.034, 0.028])
    for k, tip in enumerate((T1, T2, T3)):
        mid = lerp(W, tip, 0.5) + nrm * -0.012
        out[f"wfin{k}"] = bone_verts([W, mid, tip], [0.023, 0.019, 0.008])
    d = unitv(W - E)
    out["wclaw"] = bone_verts([W, W + 0.062 * unitv(d * 0.3 + np.array([0, -0.25, 1.0]))], [0.024, 0.005])
    m = np.array([side, 1.0, 1.0])
    return {n: v * m for n, v in out.items()}


TAIL = np.array([(0.000, 0.290, 0.330), (0.020, 0.380, 0.250), (0.080, 0.460, 0.185), (0.180, 0.495, 0.160), (0.290, 0.480, 0.190), (0.360, 0.440, 0.280)])


# -------------------------------------------------------------------- poses ---
def px(n):
    return n / (S_PX * math.cos(ELEV))


def ik2(S, Tg, l1, l2, pole):
    d = Tg - S
    L = float(np.linalg.norm(d))
    Lc = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = d / max(L, 1e-9)
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.array(pole, dtype=float)
    p = unitv(p - u * float(p @ u))
    return S + u * a + p * h, S + u * Lc


HAND0 = np.array([0.285, -0.255, WRIST_Z])       # the left wrist at rest
FOOT0 = np.array([0.185, 0.215, 0.0])


def base_pose():
    return dict(root=np.eye(4), p=(0.0, 0.0, 0.0), pr=(0.0, 0.0, 0.0), b=(0.0, 0.0, 0.0), br=(0.0, 0.0, 0.0), h=(0.0, 0.0, 0.0), jaw=0.0,
                wl=HAND0.copy(), wr=HAND0 * (-1, 1, 1), pl=(1.0, 0.55, 0.0), pr_=(-1.0, 0.55, 0.0),       # the wrists, where the elbows point
                dl=None, dr=None, curl_l=62.0, curl_r=62.0,                                               # the hands: None = on the knuckles, or (fingers, palm)
                fl=(0.0, 0.0, 0.0, 0.0), fr=(0.0, 0.0, 0.0, 0.0),                                        # the hind feet: x, y, z offsets, heel up (deg)
                wing=WINGS["fold"], wing_r=None, wrot=(0.0, 0.0, 0.0), billow=0.030, tail=(0.0, 0.0), eyes=2, dull=0.0, crack=0, fall=None)


def channels(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    if anim == "idle":
        up = [0, 0, 0, 1, 1, 1, 1, 0][f]
        C.update(b=(0, 0, px(up)), eyes=[2, 2, 1, 1, 2, 3, 3, 2][f], h=([0, 0, 0, 7, 14, 14, 7, 0][f], 0, 0))
    elif anim == "walk":
        # one limb at a time: left hind, left hand, right hind, right hand; each is in the air for two frames and pushes back for six
        def limb(q):
            q = (f - q) % 8
            if q < 2:
                t = (q + 0.5) / 2
                return 0.110 - 0.220 * ease(t), 0.075 * math.sin(math.pi * t)
            return -0.110 + 0.220 * (q - 1.5) / 6.0, 0.0
        for nm, q in (("fl", 0), ("fr", 4)):
            y, z = limb(q)
            C[nm] = (0.0, y * 0.75 - 0.030, z * 0.7, 26.0 if z > 0.02 else 0.0)
        for nm, q, sg in (("wl", 2, 1), ("wr", 6, -1)):
            y, z = limb(q)
            C[nm] = HAND0 * (sg, 1, 1) + np.array([0, y, z * 1.25])
        roll = [0.0, -2.5, -4.0, -2.5, 0.0, 2.5, 4.0, 2.5][f]
        dip = [0, 0, 1, 0, 0, 0, 1, 0][(f + 6) % 8]
        C.update(b=(0, 0, px(-dip)), p=(0, 0, 0), br=(1.4 * roll, 3.0, roll), pr=(-1.0 * roll, 0, -0.6 * roll), h=(-1.2 * roll, 2.0, 0), wrot=(0, 0, 1.6 * roll), tail=(0.05 * math.sin(ph), 0.075))
    elif anim == "attack":
        i = f % FRAMES
        if i in (0, 7):
            return channels("idle", 0)
        q = i - 1
        W = WINGS
        C.update(
            p=[(0, 0.01, 0.01), (0, 0.02, 0.035), (0, -0.02, -0.01), (0, -0.02, -0.015), (0, -0.015, -0.01), (0, -0.005, 0)][q],
            br=[(-4, -17, 0), (-6, -36, -4), (20, 7, 5), (21, 9, 5), (16, 7, 4), (6, 2, 1)][q],
            pr=[(0, -4, 0), (0, -10, 0), (4, 2, 0), (4, 2, 0), (3, 1, 0), (0, 0, 0)][q],
            h=[(4, 6, 0), (10, 16, 0), (-10, -2, 0), (-10, -2, 0), (-8, -1, 0), (-2, 0, 0)][q],
            wr=np.array([(-0.400, -0.270, 0.420), (-0.440, 0.120, 0.845), (0.090, -0.430, 0.375), (0.115, -0.420, 0.362), (0.075, -0.415, 0.350), (-0.200, -0.370, 0.230)][q]),
            pr_=[(-1, 0.6, 0), (-1, 0.4, -0.2), (-1.0, 0.1, 0.55), (-1.0, 0.1, 0.55), (-1.0, 0.1, 0.45), (-1, 0.3, 0.2)][q],
            dr=[((-0.15, -0.5, -0.8), (0.2, -0.8, 0.3)), ((-0.36, -0.10, 0.93), (0.2, -1.0, -0.1)), ((0.88, -0.48, -0.02), (0.35, 0.45, -0.8)), ((0.90, -0.43, -0.02), (0.35, 0.45, -0.8)), ((0.82, -0.55, -0.12), (0.35, 0.45, -0.8)), ((0.15, -0.65, -0.75), (0.2, -0.7, 0.5))][q],
            curl_r=[30, 16, 14, 14, 22, 45][q],
            wl=np.array([(0.330, -0.290, 0.260), (0.440, -0.230, 0.470), (0.300, -0.240, WRIST_Z), (0.300, -0.240, WRIST_Z), (0.300, -0.243, WRIST_Z), (0.292, -0.250, WRIST_Z)][q]),
            dl=[((0.1, -0.35, -0.9), (0, -0.9, 0.3)), ((0.35, -0.60, -0.60), (0, -0.7, 0.6)), None, None, None, None][q], curl_l=[45, 25, 62, 62, 62, 62][q],
            wing=[W["half"], W["snap"], lerp(W["snap"], W["half"], 0.25), lerp(W["snap"], W["half"], 0.45), lerp(W["half"], W["fold"], 0.15), lerp(W["half"], W["fold"], 0.7)][q],
            wing_r=[None, lerp(W["half"], W["fold"], 1.00), None, None, None, None][q],
            wrot=[(0, 10, 0), (0, 26, 2), (0, 2, 9), (0, 2, 9), (0, 2, 6), (0, 1, 2)][q],
            jaw=[8, 20, 16, 16, 10, 3][q], eyes=[2, 3, 3, 3, 2, 2][q], tail=[(0.03, 0.03), (0.06, 0.08), (-0.08, 0.02), (-0.08, 0.02), (-0.05, 0.01), (-0.02, 0)][q])
    elif anim == "death":
        i = f % FRAMES
        if i == 0:
            return channels("idle", 0)
        C.update(eyes=[2, 1, 0, 0, 0, 0, 0, 0][i], crack=1, jaw=[0, 12, 6, 0, 0, 0, 0, 0][i], br=[(0, 0, 0), (0, -9, -2), (3, 5, 4), (3, 8, 5), (3, 8, 5), (3, 8, 5), (3, 8, 5), (3, 8, 5)][i],
                 b=(0, 0, [0, 0.01, -0.02, -0.03, -0.03, -0.03, -0.03, -0.03][i]), p=(0, 0, [0, 0, -0.02, -0.03, -0.03, -0.03, -0.03, -0.03][i]), h=[(0, 0, 0), (0, -10, 4), (4, 14, -6), (4, 18, -8), (4, 18, -8), (4, 18, -8), (4, 18, -8), (4, 18, -8)][i],
                 fall=[None, None, None, 0.30, 0.74, 1.02, 1.0, 1.0][i])
    return C


# ---- the heap: each lump is some of the blocks moved as one
PILE = {  # leading block: (middle of the lump in that block's space, resting place, (yaw, pitch, roll) in the root's space, how late it falls, blocks that go with it)
    "P":  ((0.0, 0.215, 0.325), (0.060, 0.130, 0.100), (34, 40, 24), 0.00, ()),
    "B":  ((0.0, -0.035, 0.555), (-0.030, -0.010, 0.140), (-16, 58, -12), 0.05, ()),
    "H":  ((0.0, -0.090, 0.080), (0.000, -0.080, 0.335), (-14, 2, 15), 0.16, ("J",)),
    "Ur": ((0.0, 0.0, -0.165), (-0.345, 0.060, 0.080), (70, 84, 30), 0.02, ("Sr",)),
    "Ar": ((0.0, 0.0, -0.150), (-0.250, -0.215, 0.092), (72, -84, 10), 0.00, ("Dr", "Cr")),
    "Ul": ((0.0, 0.0, -0.165), (0.330, 0.150, 0.085), (-30, 80, 20), 0.04, ("Sl",)),
    "Al": ((0.0, 0.0, -0.150), (0.260, -0.190, 0.092), (118, -86, -8), 0.02, ("Dl", "Cl")),
    "Tl": ((0.0, 0.0, -0.105), (0.150, 0.250, 0.060), (60, 84, 0), 0.00, ("Il", "Fl")),
    "Tr": ((0.0, 0.0, -0.105), (-0.150, 0.230, 0.060), (-70, 80, 0), 0.00, ("Ir", "Fr")),
    "Wl": ((0.200, 0.200, -0.100), (0.240, 0.130, 0.190), (38, -66, -16), 0.06, ()),
    "Wr": ((-0.200, 0.200, -0.100), (-0.200, 0.120, 0.235), (-30, -14, 48), 0.03, ()),
}
RUBBLE = [((-0.10, -0.10, 0.50), (-0.060, -0.330, 0.030)), ((0.10, -0.12, 0.45), (0.090, -0.290, 0.024)), ((-0.16, 0.05, 0.40), (-0.420, -0.080, 0.026)), ((0.18, 0.02, 0.48), (0.430, -0.030, 0.030)), ((0.02, 0.20, 0.40), (-0.020, 0.300, 0.028)), ((0.00, -0.05, 0.55), (0.170, -0.350, 0.018))]


def topple(M, q):
    """The blocks let go of each other: every lump falls (gathering speed) and turns to where it comes to lie."""
    out = dict(M)
    for lead, (mid, at, turn, late, also) in PILE.items():
        t = min(max((q - late) / (1 - late), 0.0), 1.02)
        A = M[lead] @ T(mid)
        R0, R1 = Matrix(A[:3, :3].tolist()).to_quaternion(), Matrix(ypr(*turn).tolist()).to_quaternion()
        R = np.array(R0.slerp(R1, min(t, 1.0) ** 0.8).to_matrix())
        c = lerp(A[:3, 3], at, t)
        c[2] = A[2, 3] + (at[2] - A[2, 3]) * min(t, 1.0) ** 1.7 + (0.02 if q > 1.0 and lead in ("H", "Ar", "Wl") else 0.0)
        G = T(c) @ R4(R) @ np.linalg.inv(A)
        for m in (lead,) + tuple(also):
            out[m] = G @ M[m]
    for i, (a, b) in enumerate(RUBBLE):              # and small stuff out of the breaks: up, out and down
        t = min(max(q * 1.05, 0.0), 1.0)
        c = lerp(a, b, t)
        c[2] = a[2] * (1 - t) + b[2] * t + 0.35 * t * (1 - t) * (1 + 0.4 * (i % 3))
        out[f"R{i}"] = T(c) @ R4(ypr(70 * i + 200 * t, 90 * t + 30 * i, 0))
    return out


def finish(C):
    """Channels -> the matrices of all blocks, in the body's own space."""
    M = {}
    M["P"] = T(C["p"]) @ T(HIP * (0, 1, 1)) @ R4(ypr(*C["pr"])) @ T(-HIP * (0, 1, 1))
    B = T(C["p"]) @ T(C["b"]) @ T(WAIST) @ R4(ypr(*C["br"])) @ T(-WAIST)
    M["B"] = B
    H = T(xform(B, NECK)) @ R4(ypr(*(np.array(C["br"]) * 0.35))) @ R4(ypr(*C["h"]))        # the head keeps itself level
    M["H"] = H
    M["J"] = H @ T(JAW_PIV) @ R4(rot("x", -C["jaw"])) @ T(-JAW_PIV)
    for n, sg in (("l", 1), ("r", -1)):
        m = np.array([sg, 1, 1])
        S = xform(B, SHO * m)
        E, W = ik2(S, np.array(C["w" + n], dtype=float), UA, FA, C["pl" if n == "l" else "pr_"])
        M["S" + n] = T(S) @ R4(aim((0, 0, -1), (0, -1, 0), lerp(unitv(E - S), (0, 0, -1), 0.45), (0, -1, 0.2)))
        M["U" + n] = T(S) @ R4(aim((0, 0, -1), (0, -1, 0), E - S, (0, -1, 0.2)))
        M["A" + n] = T(E) @ R4(aim((0, 0, -1), (0, -1, 0), W - E, (0, -1, 0.2)))
        D = C["d" + n]
        M["D" + n] = T(W) @ (R4(rot("z", 8.0 * sg)) if D is None else R4(aim((0, 0, -1), (0, -1, 0), D[0], D[1])))
        cl = C["curl_" + n]
        op = min(max((62.0 - cl) / 48.0, 0.0), 1.0)          # 0 curled over the knuckles, 1 stretched out
        M["C" + n] = M["D" + n] @ T((0, -0.075 + 0.055 * op, -0.100 - 0.020 * op)) @ R4(rot("x", 78.0 * op)) @ np.diag([1 + 0.15 * op, 1 + 0.55 * op, 1 + 0.15 * op, 1])
        ft = C["f" + n]
        A = FOOT0 * m + np.array(ft[:3])
        M["F" + n] = T(A) @ R4(rot("z", 16.0 * sg)) @ T((0, -0.12, 0)) @ R4(rot("x", ft[3])) @ T((0, 0.12, 0))
        hp = xform(M["P"], HIP * m)
        an = xform(M["F" + n], (0, 0.020, ANKLE_Z))
        Kn, An = ik2(hp, an, TH, SH, (0.55 * sg, -1.0, 0.25))
        M["T" + n] = T(hp) @ R4(aim((0, 0, -1), (0, -1, 0), Kn - hp, (0, -1, 0.2)))
        M["I" + n] = T(Kn) @ R4(aim((0, 0, -1), (0, -1, 0), An - Kn, (0, -1, 0.2)))
        a, b, c_ = C["wrot"]
        M["W" + n] = B @ T(WROOT * m) @ R4(ypr(a * sg, b, c_))
    return topple(M, C["fall"]) if C["fall"] is not None else M


HEAP_Y = {}


def pose(anim, f, deg):
    C = anim if isinstance(anim, dict) else channels(anim, f)
    M = finish(C)
    ROOT = R4(rot("z", deg)) @ C["root"]
    L = {}
    for n, sg in (("l", 1.0), ("r", -1.0)):
        K_ = C["wing"] if n == "l" or C["wing_r"] is None else C["wing_r"]
        WM = M["W" + n] if C["fall"] is None else M["W" + n] @ np.diag([1 - 0.22 * min(C["fall"], 1.0)] * 3 + [1])      # broken, they lie shorter
        for nm, v in wing_verts(K_, sg, C["billow"], notch=n == "r").items():
            L[f"{nm}_{n}"] = xform(WM, v)
    sw, lift = C["tail"]
    pts = TAIL.copy() if C.get("tail_pts") is None else C["tail_pts"].copy()
    k = np.linspace(0, 1, len(pts))[:, None] ** 1.5
    pts = pts + k * np.array([sw, 0, lift])
    pts = np.array(catmull([tuple(p) for p in pts], 2))[:TAIL_N + 2]
    if C["fall"] is not None:                 # the tail breaks off and lies round the heap
        pts = lerp(xform(M["P"], pts), np.stack([0.12 + 0.28 * np.sin(np.linspace(0.1, 1.5, len(pts))), 0.27 - 0.16 * np.linspace(0, 1, len(pts)), np.full(len(pts), 0.030)], 1), min(C["fall"], 1.0))
    else:
        pts = xform(M["P"], pts)
    pts = pts[np.linspace(0, len(pts) - 1, TAIL_N).round().astype(int)]
    L["tail"] = bone_verts(pts, np.linspace(0.036, 0.014, TAIL_N), up=(0, 0, 1))
    d = unitv(pts[-1] - pts[-2])
    s = unitv(np.cross(d, (0.2, 0.4, 1.0)))
    e = pts[-1]
    L["spade"] = np.array([e - d * 0.02, e + d * 0.030 + s * 0.052, e + d * 0.115, e + d * 0.030 - s * 0.052, e + d * 0.035 + np.cross(d, s) * 0.02])
    W = np.zeros((NV, 3))
    for p in PARTS:
        if p["m"][0] == "R" and p["m"] not in M:
            W[p["sl"]] = xform(ROOT, (0.0, 0.05, 0.45))
            continue
        W[p["sl"]] = xform(ROOT, L[p["name"]] if p["m"] == "live" else xform(M[p["m"]], p["V"]))
    if C["fall"] is not None:                # the heap lies on the ground row or above it, in every view: up the picture along the floor
        dy = HEAP_Y.get(deg, 0.0) * min(1.6 * C["fall"], 1.0)
        W[:, 1] += dy
        ROOT = T((0, dy, 0)) @ ROOT
    return dict(W=W, C=C, M={k_: ROOT @ v for k_, v in M.items()}, deg=deg)


# ------------------------------------------------------------ the ray caster --
cam = Cam(S_PX, 66.0, CELL)


def cast(W):
    """World vertices -> per-pixel buffers over the whole cell. A pixel is the face most of its samples fall on."""
    CE, S, AX, AY = cam.cell, cam.s, cam.ax, cam.ay
    bvh, sh = BVHTree.FromPolygons(W.tolist(), TRIS_LIST, all_triangles=True), BVHTree.FromPolygons(W.tolist(), CAST_LIST, all_triangles=True)
    scr = cam.project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CE, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CE, int(scr[:, 1].max()) + 2)
    h, w = (y1 - y0) * K, (x1 - x0) * K
    d_, k_ = tuple((-VIEW).tolist()), tuple(KEY.tolist())
    xs = [((x0 + (i + 0.5) / K) - AX) / S for i in range(w)]
    idx, dist, rc, n = np.full(h * w, -1, dtype=np.int64), np.zeros(h * w), bvh.ray_cast, 0
    for j in range(h):
        t = (AY - (y0 + (j + 0.5) / K)) / S
        oy, oz = UPV[1] * t + VIEW[1] * 6.0, UPV[2] * t + VIEW[2] * 6.0
        for i in range(w):
            hit = rc((xs[i], oy, oz), d_)
            if hit[0] is not None:
                idx[n], dist[n] = hit[2], hit[3]
            n += 1
    hi = np.nonzero(idx >= 0)[0]
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / S
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    tri = TRIS[idx[hi]]
    gn = np.cross(W[tri[:, 1]] - W[tri[:, 0]], W[tri[:, 2]] - W[tri[:, 0]])
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    gn = np.where((gn @ VIEW < 0)[:, None], -gn, gn)
    fid = TFACE[idx[hi]]
    shadow, src = np.zeros(len(hi), dtype=bool), sh.ray_cast
    for q, o in enumerate((loc + gn * 0.010 + KEY * 0.006).tolist()):
        shadow[q] = src(o, k_, 2.5)[0] is not None

    def full(vals, fill, dtype):
        a = np.full(h * w, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape(y1 - y0, K, x1 - x0, K).swapaxes(1, 2).reshape(y1 - y0, x1 - x0, K * K)

    Fi = full(fid, -1, np.int64)
    votes = (Fi[..., :, None] == Fi[..., None, :]).sum(-1) * np.where(Fi >= 0, REG_W[F_REG[np.maximum(Fi, 0)]], 0.0)
    face = np.take_along_axis(Fi, votes.argmax(-1)[..., None], -1)[..., 0]
    same = Fi == face[..., None]
    ns = np.maximum(same.sum(-1), 1)
    cov = (Fi >= 0).mean(-1)

    def place(a, fill, dtype):
        o = np.full((CE, CE), fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    f_ = np.maximum(face, 0)
    return dict(cov=place(cov, 0.0, float), face=place(np.where(cov > 0, face, -1), -1, np.int64), part=place(np.where(cov > 0, F_PART[f_], -1), -1, np.int64),
                dep=place(np.where(cov > 0, (full(dist[hi], 0.0, float) * same).sum(-1) / ns, 99.0), 99.0, float),
                shad=place((full(shadow, False, bool) & same).sum(-1) / ns, 0.0, float))


# ------------------------------------------------------------------ the marks --
# strokes in the space of a block: (name, block's matrix, parts it may be drawn on, normal, points, kind)
MARKS = [
    ("crack1", "B", ("chest", "pec1", "pec-1", "belly"), (0, -1, 0.1), [(0.030, -0.21, 0.640), (0.065, -0.21, 0.590), (0.035, -0.21, 0.550), (0.080, -0.21, 0.500), (0.060, -0.19, 0.450)], "crack"),
    ("crack2", "Sr", ("sho_r", "ua_r"), (-0.8, -0.5, 0.4), [(-0.050, -0.115, 0.095), (-0.075, -0.115, 0.050), (-0.045, -0.125, 0.015), (-0.080, -0.110, -0.030), (-0.060, -0.10, -0.080)], "crack"),
    ("crack4", "Ar", ("fa_r",), (-0.5, -0.85, 0.1), [(-0.070, -0.10, -0.015), (-0.020, -0.11, -0.060), (-0.050, -0.11, -0.110), (0.000, -0.11, -0.160), (-0.020, -0.11, -0.200)], "crack"),
    ("crack6", "B", ("belly", "chest", "pelvis"), (0, 1, 0.3), [(0.020, 0.22, 0.590), (-0.020, 0.24, 0.550), (0.015, 0.25, 0.510), (-0.030, 0.26, 0.470), (-0.010, 0.26, 0.430)], "crack"),
    ("crack5", "B", ("chest", "neck", "belly"), (0, 0.6, 0.8), [(-0.150, 0.000, 0.720), (-0.100, 0.050, 0.700), (-0.125, 0.090, 0.670), (-0.080, 0.130, 0.630)], "crack"),
    ("crack3", "P", ("pelvis", "th_l"), (0.3, 1, 0.3), [(0.040, 0.32, 0.420), (0.075, 0.33, 0.380), (0.050, 0.335, 0.345), (0.090, 0.33, 0.300)], "crack"),
    ("x1", "B", ("chest", "pec1", "pec-1", "belly"), (0, -1, 0.1), [(-0.150, -0.21, 0.630), (-0.090, -0.21, 0.600), (-0.105, -0.21, 0.550), (-0.050, -0.21, 0.520), (-0.060, -0.2, 0.450)], "split"),
    ("x2", "H", ("skull", "brow", "muzzle"), (0.3, -0.8, 0.5), [(0.050, -0.160, 0.215), (0.075, -0.235, 0.180), (0.045, -0.265, 0.140), (0.085, -0.265, 0.090)], "split"),
    ("x3", "Al", ("fa_l",), (0.4, -0.8, 0.2), [(0.030, -0.100, -0.030), (-0.010, -0.100, -0.080), (0.030, -0.110, -0.130), (0.000, -0.110, -0.190), (0.020, -0.110, -0.250)], "split"),
    ("x4", "Ur", ("ua_r", "sho_r"), (-0.4, -0.8, 0.2), [(-0.030, -0.080, -0.030), (0.020, -0.080, -0.090), (-0.020, -0.090, -0.140), (0.020, -0.090, -0.200), (0.000, -0.090, -0.260)], "split"),
    ("x5", "B", ("chest", "belly", "spine0", "neck"), (0, 0.8, 0.5), [(0.130, 0.060, 0.700), (0.080, 0.110, 0.660), (0.110, 0.150, 0.600), (0.050, 0.190, 0.560), (0.080, 0.21, 0.500)], "split"),
    ("x6", "Tl", ("th_l",), (0.6, 0.6, 0.4), [(0.070, 0.04, 0.0), (0.060, 0.07, -0.05), (0.075, 0.05, -0.10), (0.05, 0.07, -0.16)], "split"),
    ("x7", "Tr", ("th_r",), (-0.6, 0.6, 0.4), [(-0.070, 0.04, 0.0), (-0.050, 0.07, -0.06), (-0.075, 0.05, -0.11), (-0.05, 0.07, -0.17)], "split"),
    ("lime1", "Sl", ("sho_l", "ua_l"), (0.4, -0.5, 0.8), [(0.040, -0.040, 0.115), (0.048, -0.100, 0.075), (0.050, -0.125, 0.020), (0.052, -0.120, -0.060)], "lime"),
    ("lime2", "Sl", ("sho_l", "ua_l"), (0.4, -0.5, 0.8), [(0.068, -0.030, 0.110), (0.078, -0.095, 0.070), (0.082, -0.110, 0.030)], "lime"),
    ("lime3", "Sl", ("sho_l", "ua_l"), (0.6, 0.6, 0.6), [(0.060, 0.060, 0.110), (0.080, 0.110, 0.060), (0.085, 0.125, 0.000), (0.085, 0.12, -0.05)], "lime"),
    ("moss1", "Sr", ("sho_r",), (-0.2, 0.0, 1.0), [(-0.030, 0.030, 0.110)], "moss"),
    ("moss2", "B", ("chest", "belly", "spine0"), (0.0, 0.7, 0.7), [(-0.085, 0.130, 0.660)], "moss"),
    ("moss3", "P", ("pelvis", "th_r", "th_l"), (0.0, 0.8, 0.5), [(-0.080, 0.300, 0.400)], "moss"),
    ("moss4", "Al", ("fa_l", "ua_l"), (0.3, -0.7, 0.6), [(0.010, -0.100, -0.010)], "moss"),
    ("moss5", "Tr", ("th_r",), (-0.7, -0.3, 0.5), [(-0.070, -0.030, -0.010)], "moss"),
]
CLUSTER = ((0, 0, 1), (1, 0, 2), (2, 0, 1), (-1, 1, 0), (0, 1, 1), (1, 1, 1), (2, 1, 0), (3, 1, 0), (0, 2, 0), (1, 2, 0))


def stroke(pts):
    """Whole pixels along a polyline of screen points, no corner steps."""
    out = []
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(bx - ax), abs(by - ay), 1) + 0.999)
        for i in range(n + 1):
            q = (int(math.floor(ax + (bx - ax) * i / n)), int(math.floor(ay + (by - ay) * i / n)))
            if not out or out[-1] != q:
                out.append(q)
    return out


MOUTH = [(-0.098, -0.120, 0.004), (-0.066, -0.200, -0.014), (0.0, -0.232, -0.014), (0.066, -0.200, -0.014), (0.098, -0.120, 0.004)]
TEETH = [((-0.060, -0.214, -0.020), -2), ((0.060, -0.214, -0.020), 2), ((-0.022, -0.232, -0.020), -1), ((0.022, -0.232, -0.020), 1)]      # two tusks up from the under jaw, two teeth between them
MARK_ON, EYE_PLAN = {}, {}
EYES = np.array([[-0.062, -0.196, 0.086], [0.062, -0.196, 0.086]]) * HEAD_K


def decide(P, fallen=False):
    """What a view shows of the marks and the face: once, from its still (and once more for the heap)."""
    deg = P["deg"]
    for nm, m, _p, n, _q, _k in MARKS:
        MARK_ON[(deg, nm, fallen)] = float(P["M"][m][:3, :3] @ unitv(n) @ VIEW) > 0.22
    fwd = P["M"]["H"][:3, :3] @ np.array([0, -1.0, 0])
    fv = float(fwd @ VIEW)
    if fv < -0.10:
        EYE_PLAN[(deg, fallen)] = None
        return
    side = float(fwd[0])
    EYE_PLAN[(deg, fallen)] = "front" if abs(side) < 0.3 else ("right" if side > 0 else "left") + ("3" if fv > 0.3 else "p")


def draw_marks(img, B, P, solid, line):
    C, deg = P["C"], P["deg"]
    part = np.where(solid, B["part"], -1)
    CE = cam.cell
    for nm, m, on, _n, pts, kind in MARKS:
        if not MARK_ON.get((deg, nm, C["fall"] is not None and C["fall"] > 0.5)) or (kind == "split" and not C["crack"]):
            continue
        ok = [PN[q] for q in on]
        sp = [tuple(cam.project(xform(P["M"][m], q))) for q in pts]
        if kind == "moss":
            x0, y0 = (int(math.floor(v)) for v in sp[0])
            px_ = [(x0 + dx, y0 + dy, C_MOSS[c]) for dx, dy, c in CLUSTER]
        elif kind == "lime":
            q = stroke(sp)
            px_ = [(x, y, C_LIME[1] if i < 0.7 * len(q) else C_LIME[0]) for i, (x, y) in enumerate(q)]
        else:
            px_ = [(x, y, C_JOINT) for x, y in stroke(sp)]
        for x, y, c in px_:
            if 0 <= x < CE and 0 <= y < CE and part[y, x] in ok and (kind == "crack" or not line[y, x]):
                img[y, x] = c


def draw_face(img, B, P, solid):
    plan = EYE_PLAN.get((P["deg"], P["C"]["fall"] is not None and P["C"]["fall"] > 0.5))
    if plan is None:
        return
    C, HM = P["C"], P["M"]["H"]
    head = [PN[n] for n in ("skull", "brow", "muzzle", "maw", "jaw")]
    part = np.where(solid, B["part"], -1)
    CE = cam.cell

    def put(x, y, c, anyway=False):
        if 0 <= x < CE and 0 <= y < CE and solid[y, x] and (anyway or part[y, x] in head):
            img[y, x] = c
    a, b = cam.project(xform(HM, EYES[0])), cam.project(xform(HM, EYES[1]))      # its right eye (left on the picture), its left
    rim, heart = C_EYE[C["eyes"]]
    fwd = HM[:3, :3] @ np.array([0, -1.0, 0])
    JM = P["M"]["J"]
    mouth = [tuple(cam.project(xform(HM if C["jaw"] < 8 else JM, np.array(q) * HEAD_K))) for q in MOUTH]
    if plan == "leftp":
        mouth = mouth[2:]
    elif plan == "rightp":
        mouth = mouth[:3]
    for x, y in stroke(mouth):
        put(x, y, C_JOINT)
    for q, side in TEETH:
        if (abs(side) == 1 and plan != "front") or (plan == "leftp" and side < 0) or (plan == "rightp" and side > 0):
            continue
        x, y = cam.project(xform(JM, np.array(q) * HEAD_K))
        put(int(math.floor(x)), int(math.floor(y)), C_TOOTH)
        if abs(side) > 1:
            put(int(math.floor(x)), int(math.floor(y)) - 1, C_TOOTH)
    if plan == "front":
        cx = int(math.floor((a[0] + b[0]) / 2 + 0.5))
        y = int(math.floor((a[1] + b[1]) / 2))
        for sg in (-1, 1):
            q = lambda k: cx + k if sg > 0 else cx - 1 - k          # k = 1 .. from the middle outwards
            for k in (1, 2, 3, 4):
                put(q(k), y - 1 + (0 if k > 2 else 1) - 1, C_JOINT)
            put(q(2), y, heart), put(q(3), y, rim), put(q(3), y - 1, rim), put(q(4), y - 1, rim)
            put(q(1), y, C_JOINT), put(q(4), y, C_JOINT)
    elif plan in ("right3", "left3"):
        sg = 1 if plan == "right3" else -1
        near, far = (a, b) if sg > 0 else (b, a)
        nx, ny = int(math.floor(near[0])), int(math.floor(near[1]))
        fx, fy = int(math.floor(far[0])), int(math.floor(far[1]))
        put(nx - sg, ny - 1, rim), put(nx, ny - 1, rim), put(nx, ny, rim), put(nx + sg, ny, heart), put(nx - sg, ny, C_JOINT)
        put(fx, fy, heart), put(fx, fy - 1, rim)
        for k in (-2, -1, 0, 1, 2):
            put(nx + k * sg, ny - 2 + (1 if k > 0 else 0), C_JOINT)
    else:
        sg = 1 if plan == "rightp" else -1
        e = a if sg > 0 else b
        x, y = int(math.floor(e[0])), int(math.floor(e[1]))
        put(x, y, heart), put(x - sg, y, rim), put(x - sg, y - 1, rim), put(x, y - 1, C_JOINT)


# --------------------------------------------------------------- the picture ---
JOIN, DEEP = 0.014, 0.060        # nearer than JOIN two blocks touch: one of them (always the same) gives the joint


def step(v, prev):
    t = (v[:, None] > TONES).sum(1)
    if prev is None:
        return t
    lo, hi = np.concatenate([[-99.0], TONES])[prev] - T_HYST, np.concatenate([TONES, [99.0]])[prev] + T_HYST
    return np.where((v > lo) & (v < hi), prev, t)


FAR = {45: "l", 90: "l", 135: "l", 225: "r", 270: "r", 315: "r"}      # the far wing: a tone darker


def paint(B, P, state=None):
    C, W = P["C"], P["W"]
    CE = cam.cell
    tn = np.cross(W[TRIS[:, 1]] - W[TRIS[:, 0]], W[TRIS[:, 2]] - W[TRIS[:, 0]])
    Nw = np.zeros((len(F_PART), 3))
    np.add.at(Nw, TFACE, tn)
    Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-12)
    Nw = np.where((F_TWO & (Nw @ VIEW < 0))[:, None], -Nw, Nw)
    v = Nw @ KEY + F_BIAS - C["dull"]
    st = (step(v, None if state is None else state[0]), step(v - SHADE, None if state is None else state[1]))
    solid = B["cov"] >= 0.46
    if state is not None and state[2].shape == solid.shape:
        solid = np.where(state[2], B["cov"] >= 0.40, B["cov"] >= 0.52)
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["face"] >= 0
    f = np.maximum(B["face"], 0)
    part = np.where(solid, B["part"], -1)
    p_ = np.maximum(part, 0)
    reg, core = F_REG[f], P_CORE[p_]
    tone = np.where(B["shad"] > 0.5, st[1][f], st[0][f])
    far = FAR.get(P["deg"])
    if far and C["fall"] is None:
        fm = np.isin(p_, [i for i, q in enumerate(PARTS) if q["name"].endswith("_" + far) and q["name"][0] == "w"])
        tone = np.where(fm, np.maximum(tone - 1, 0), tone)
    blk = np.where(solid, P_BLK[p_], -1)
    for _ in range(2):                 # specks of one pixel join what is round them
        same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (5,), dtype=int)
        for dy, dx in N4:
            sb, stn, sr = shifted(blk, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(reg, dy, dx, -1)
            ok = (sb == blk) & solid & (sr == reg)
            same_n += ok & (stn == tone)
            for k in range(5):
                votes[..., k] += ok & (stn == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~core
        tone = np.where(lone, votes.argmax(-1), tone)
    flat_tone = tone.copy()
    # worn edges: where a lighter face breaks over to a darker one (below it or to its right), its last pixel catches the light
    edge = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((-1, 0), (0, -1)):
        sb, sf, stn = shifted(blk, dy, dx, -1), shifted(B["face"], dy, dx, -1), shifted(flat_tone, dy, dx, 9)
        edge |= (sb == blk) & (sf != B["face"]) & (stn < flat_tone)
    edge &= solid & ~core & (B["shad"] <= 0.5) & (reg != RI["web"])
    tone = np.where(edge, np.minimum(tone + 1, 4), tone)
    # the contour: the upper left side is lit, the far side holds a quiet back-light
    open_l, open_u, open_r = ~shifted(solid, 0, 1, False), ~shifted(solid, 1, 0, False), ~shifted(solid, 0, -1, False)
    nz, nx = Nw[f][..., 2], Nw[f][..., 0]
    tone = np.where(solid & (open_l | open_u) & ~open_r & ~core & (nx < 0.45), np.minimum(tone + 1, 4), tone)
    tone = np.where(solid & open_r & ~core & (tone < 2), 2, tone)
    if far and C["fall"] is None:
        tone = np.where(fm, np.minimum(tone, np.where(reg == RI["claw"], 0, 2)), tone)
    img = np.full((CE, CE), -1, dtype=np.int64)
    img[solid] = REG_COL[reg[solid], tone[solid]]
    line, deep = np.zeros(solid.shape, dtype=bool), np.zeros(solid.shape, dtype=bool)
    for dy, dx in N4:                  # joints: where one block stands before another the farther pixel is line; where two touch, one of them gives it
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        other = solid & (nb_ >= 0) & (nb_ != blk)
        d = B["dep"] - nd
        line |= other & ((d > JOIN) | ((np.abs(d) <= JOIN) & (blk < nb_)))
        deep |= other & (d > DEEP)
    line &= ~core
    img[line] = C_DEEP
    img[line & deep] = C_JOINT
    draw_marks(img, B, P, solid, line)
    draw_face(img, B, P, solid)
    img[~solid & grow(solid)] = C_OUT
    img[:1], img[-1:] = -1, -1
    ref = np.stack([B["cov"], np.where(solid, v[f], 0), blk / 40.0, np.full(solid.shape, float(C["eyes"]))], -1)
    return img, (st[0], st[1], solid), ref


# -------------------------------------------------------------------- render --
cells, refs = {}, {}


def seat(deg):
    """In every view the lowest of its hands and feet stands on the ground row."""
    global cam
    P = pose("idle", 0, deg)
    low = min(float((P["W"][PARTS[i]["sl"]] @ UPV).min()) for i in FEET)
    cam = Cam(S_PX, GROUND - 0.1 + S_PX * low, CELL)
    decide(P)
    HEAP_Y.pop(deg, None)
    over = cam.ay - S_PX * float((pose("death", 6, deg)["W"] @ UPV).min()) - (GROUND - 0.1)
    HEAP_Y[deg] = max(over, 0.0) / S_PX / math.sin(ELEV)
    decide(pose("death", 6, deg), True)


for dname, deg in ([] if ENTER_ONLY else DIRS):
    seat(deg)
    st0 = None
    for anim in (["idle"] if QUICK else ANIMS):
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {f: (lambda P: (cast(P["W"]), P))(pose(anim, f, deg)) for f in fs}
        state = st0
        for _pass in range(2 if anim in ("idle", "walk") and not QUICK else 1):
            for f in fs:
                if (dname, "idle", 0) in cells and f == 0 and anim in ("attack", "death"):
                    cells[(dname, anim, 0)], refs[(dname, anim, 0)] = cells[(dname, "idle", 0)], refs[(dname, "idle", 0)]
                    continue
                cells[(dname, anim, f)], state, refs[(dname, anim, f)] = paint(bufs[f][0], bufs[f][1], state)
                if anim == "idle" and f == 0:
                    st0 = state
        if anim == "attack":
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = cells[(dname, "idle", 0)].copy(), refs[(dname, "idle", 0)]
        if anim == "death":
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = cells[(dname, anim, 6)].copy(), refs[(dname, anim, 6)]
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if a_ == "idle" and f_ == 0:
        hr = [PN[p["name"]] for p in PARTS if p["name"].startswith("horn")]
        print(f"[{UNIT}] {d_:>2} still: rows {ys.min()}..{ys.max()} ({GROUND - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > GROUND + 1:
        print(f"[{UNIT}] WARNING {d_} {a_} {f_}: L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
if not QUICK and not ENTER_ONLY:
    for a in ANIMS:
        fl = {d: flicker(cells, refs, d, a) for d, _ in DIRS}
        print(f"[flicker] {a:7s} changed/step | changed over a still picture: " + "  ".join(f"{d} {v[0]:.0f}|{v[1]:.1f}" for d, v in fl.items()))
for d, _ in ([] if ENTER_ONLY else DIRS):
    save_rgba(os.path.join(OUT, f"{UNIT}_{d}.png"), to_rgba(cells[(d, "idle", 0)], PAL))
    for a in ([] if QUICK else ANIMS):
        save_rgba(os.path.join(OUT, f"{UNIT}_{d}_{a}.png"), np.concatenate([to_rgba(cells[(d, a, f)], PAL) for f in range(FRAMES)], 1))
        if a == "death":
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{d}.png"), to_rgba(cells[(d, a, 7)], PAL))
if not ENTER_ONLY:
    review(OUT, UNIT, cells, PAL, [] if QUICK else ANIMS)
# ---- the way in: its shadow from straight above (8 frames of 64), and the landing (14 frames of 112, anchor (56, 104))
SHK = float(arg("--shk", 26.8))


def shadow_strip():
    C = base_pose()
    C.update(wing=np.array([(0.230, -0.060, 0.030), (0.500, -0.170, 0.040), (0.900, 0.150, 0.0), (0.680, 0.390, 0.0), (0.340, 0.400, 0.0), (0.010, 0.220, 0.0)]), wrot=(0, -40, 0),
             br=(0, 40, 0), p=(0, 0, 0), h=(0, -30, 0), billow=0.0, tail_pts=np.array([(0.0, 0.29, 0.33), (0.0, 0.40, 0.33), (0.02, 0.52, 0.33), (0.04, 0.64, 0.33), (0.04, 0.76, 0.33), (0.02, 0.86, 0.33)]), wl=np.array([0.200, -0.240, 0.330]), wr=np.array([-0.200, -0.240, 0.330]), fl=(-0.05, 0.24, 0.20, 0), fr=(0.05, 0.24, 0.20, 0))
    out = []
    for _d, deg in ALL_DIRS:
        P = pose(C, 0, deg)
        W = P["W"]
        xy = W[:, :2] - 0.0
        c = xform(R4(rot("z", deg)), (0.0, 0.10, 0.0))[:2]
        q = (xy - c) * np.array([SHK, -SHK * 0.6]) + 32.0
        ss = 8
        m = np.zeros((64 * ss, 64 * ss), dtype=bool)
        gx, gy = np.meshgrid((np.arange(64 * ss) + 0.5) / ss, (np.arange(64 * ss) + 0.5) / ss)
        for a, b, e in q[TRIS]:
            x0, x1 = int(max(min(a[0], b[0], e[0]) * ss - 1, 0)), int(min(max(a[0], b[0], e[0]) * ss + 2, 64 * ss))
            y0, y1 = int(max(min(a[1], b[1], e[1]) * ss - 1, 0)), int(min(max(a[1], b[1], e[1]) * ss + 2, 64 * ss))
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = gx[y0:y1, x0:x1], gy[y0:y1, x0:x1]
            s1 = (b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])
            s2 = (e[0] - b[0]) * (Y - b[1]) - (e[1] - b[1]) * (X - b[0])
            s3 = (a[0] - e[0]) * (Y - e[1]) - (a[1] - e[1]) * (X - e[0])
            m[y0:y1, x0:x1] |= ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))
        cov = m.reshape(64, ss, 64, ss).mean((1, 3))
        im = cov >= 0.34
        nb = sum(shifted(im, dy, dx, False).astype(int) for dy, dx in N4)
        im = (im & (nb >= 1)) | (nb == 4)
        ys, xs = np.nonzero(im)
        dx, dy = int(round(31.5 - (xs.min() + xs.max()) / 2)), int(round(31.5 - (ys.min() + ys.max()) / 2))
        im = shifted(im, dy, dx, False)
        o = np.zeros((64, 64, 4), dtype=np.uint8)
        o[im] = (0, 0, 0, 255)
        out.append(o)
        ys, xs = np.nonzero(im)
        print(f"[{UNIT}] shadow {_d}: {xs.max() - xs.min() + 1} x {ys.max() - ys.min() + 1}, rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
    return out


LAND = 14


def land_channels(i):
    """0, 1 in the air, coming at the viewer; 2 it brakes, hind feet first; 3 the impact on all fours; 4 pressed lower; 5 the wings come down over the floor; 6 the head lifts;
    7 it snarls; 8 the wings shake off the dust; 9 folded; 10 it pushes itself up; 11 a little too high; 12 nearly; 13 the still."""
    if i >= 13:
        return channels("idle", 0)
    C, W = base_pose(), WINGS
    floor = lambda sg, x=0.360, y=-0.275: np.array([sg * x, y, WRIST_Z])
    if i <= 1:
        up = i == 0
        z = 1.000 if up else 0.985
        C.update(p=(0, 0, 0.56), br=(0, 24, 0), pr=(0, 34, 0), h=(0, -30, 0), jaw=18, eyes=3, wing=W["wide"], wrot=(0, -26, -15 if up else 13), billow=0.060 if up else -0.02,
                 wl=np.array([0.330, -0.560, z]), wr=np.array([-0.300, -0.580, z - 0.03]), pl=(1.0, 0.3, 0.5), pr_=(-1.0, 0.3, 0.5), dl=((0.25, -0.80, -0.35), (0, -0.40, 0.9)), dr=((-0.25, -0.80, -0.35), (0, -0.40, 0.9)),
                 curl_l=14, curl_r=14, fl=(-0.05, 0.22, 0.62, 40), fr=(0.05, 0.22, 0.66, 40), tail=(0.0, 0.10))
    elif i == 2:
        C.update(p=(0, 0.04, 0.120), br=(0, -30, 0), pr=(0, -16, 0), h=(0, 20, 0), jaw=12, eyes=3, wing=np.array([(0.230, 0.120, 0.190), (0.440, 0.200, 0.330), (0.780, 0.300, 0.200), (0.640, 0.330, -0.130), (0.320, 0.280, -0.290), (0.010, 0.090, -0.210)]), wrot=(0, 0, -8), billow=0.07,
                 wl=np.array([0.560, -0.180, 0.660]), wr=np.array([-0.560, -0.180, 0.640]), pl=(0.6, 0.6, -0.6), pr_=(-0.6, 0.6, -0.6), dl=((0.40, -0.45, -0.55), (0, -0.8, 0.4)), dr=((-0.40, -0.45, -0.55), (0, -0.8, 0.4)), curl_l=14, curl_r=14,
                 fl=(0.03, -0.10, 0.0, -16), fr=(-0.03, -0.10, 0.0, -16), tail=(0.0, 0.10))
    elif i in (3, 4):
        lo = px(0 if i == 3 else -2)
        C.update(p=(0, 0, -0.135 + lo), b=(0, 0, -0.045), br=(0, 15, 0), h=(0, 24 if i == 3 else 32, 0), eyes=2, jaw=0, wing=np.array([(0.190, 0.040, 0.220), (0.370, 0.070, 0.420), (0.590, 0.140, 0.260 if i == 3 else 0.200), (0.500, 0.210, -0.020), (0.270, 0.210, -0.190), (0.010, 0.090, -0.170)]), billow=0.05,
                 wl=floor(1, 0.390, -0.275), wr=floor(-1, 0.390, -0.275), pl=(1.0, 0.7, 0.35), pr_=(-1.0, 0.7, 0.35), tail=(0.05, -0.05 if i == 4 else 0.0))
    elif i in (5, 6, 7):
        spread = np.array([(0.250, 0.130, -0.060), (0.500, 0.230, -0.200), (0.830, -0.020, -0.430), (0.800, 0.360, -0.440), (0.440, 0.560, -0.440), (0.010, 0.160, -0.240)])
        C.update(p=(0, 0, -0.135), b=(0, 0, -0.045), br=(0, 15 if i == 5 else 11, 0), h=(0, [28, -4, -14][i - 5], 0), jaw=[0, 4, 26][i - 5], eyes=[1, 3, 3][i - 5], wing=spread if i < 7 else lerp(spread, W["half"], 0.12), billow=0.05,
                 wl=floor(1, 0.390, -0.275), wr=floor(-1, 0.390, -0.275), pl=(1.0, 0.7, 0.35), pr_=(-1.0, 0.7, 0.35), tail=(0.05, 0.0))
    else:
        q = [0.0, 0.12, 0.60, 1.10, 1.04][i - 8]
        C.update(p=(0, 0, -0.135 * (1 - q)), b=(0, 0, -0.045 * (1 - q)), br=(0, 10 * (1 - q), 0), h=(0, [-6, -4, -2, -3, 0][i - 8], 0), jaw=[14, 5, 0, 0, 0][i - 8], eyes=[3, 3, 2, 2, 2][i - 8],
                 wing=[lerp(W["half"], W["wide"], 0.28), W["fold"], W["fold"], lerp(W["fold"], W["half"], 0.25), W["fold"]][i - 8], wrot=(0, 0, [-6, 5, 2, 0, 0][i - 8]),
                 wl=lerp(floor(1, 0.390, -0.275), HAND0, [0.1, 0.3, 0.8, 1, 1][i - 8]), wr=lerp(floor(-1, 0.390, -0.275), HAND0 * (-1, 1, 1), [0.1, 0.3, 0.8, 1, 1][i - 8]), pl=(1.0, 0.6, 0.2 * (1 - min(q, 1))), pr_=(-1.0, 0.6, 0.2 * (1 - min(q, 1))))
    return C


if ENTER_ONLY or not PARTIAL:
    sh = shadow_strip()
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_shadow.png"), np.concatenate(sh, 1))
    seat(0)
    cam = Cam(S_PX, cam.ay + 32, 112)
    land, state = [], None
    for f in range(LAND):
        P = pose(land_channels(f), f, 0)
        if f == LAND - 1:
            state = None
        im, state, _r = paint(cast(P["W"]), P, state)
        land.append(im)
        ys, xs = np.nonzero(im >= 0)
        print(f"[{UNIT}] land {f:2d}: rows {ys.min()}..{ys.max()} ({104 - ys.min() + 1} px above the ground row) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} wide)" + ("  WARNING" if min(xs.min(), ys.min(), 111 - xs.max()) < 3 or ys.max() > 104 else ""))
    if ("s", "idle", 0) in cells:
        last = np.full((112, 112), -1, dtype=np.int64)
        last[32:, 16:96] = cells[("s", "idle", 0)]
        print(f"[{UNIT}] land 13 against the still: {int((last != land[-1]).sum())} px differ (the still is put in)")
        land[-1] = last
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_land.png"), np.concatenate([to_rgba(im, PAL) for im in land], 1))
    H = np.concatenate
    row = [big(flat(to_rgba(im, PAL), FLOORS[0]), 3) for im in land]
    shr = H([big(flat(o, FLOORS[1]), 3) for o in sh], 1)
    sheet = H([H(row[:5], 1), H(row[5:10], 1), H(row[10:] + [np.zeros_like(row[0])], 1)], 0)
    pad = lambda a, w: H([a, np.zeros((a.shape[0], max(w - a.shape[1], 0), 4), dtype=np.uint8)], 1)
    w_ = max(sheet.shape[1], shr.shape[1])
    save_rgba(os.path.join(OUT, "enter", "enter_contact_3x.png"), H([pad(sheet, w_), pad(shr, w_)], 0))
    cam = Cam(S_PX, cam.ay - 32, CELL)
if not PARTIAL and not ENTER_ONLY and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=" + FLOORS[0], "--anims=" + ",".join(ALL_ANIMS), "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=240)
    print(f"[{UNIT}]", (res.stdout or res.stderr).strip()[-300:])
print(f"[{UNIT}] done in {time.time() - T0:.0f}s -> {OUT}")
