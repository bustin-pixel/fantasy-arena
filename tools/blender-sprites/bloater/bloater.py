"""Bloater and Bloatling -- the boss of The Depths and the gobbet it sheds: one body, two variants.

Started as a copy of ../ogre/ogre.py (the roster's heavy body; the pipeline is its own: procedural
parts -> posed per frame -> ray-cast at KxK into square cells -> hard tone steps, overlap lines, one
outline). The geometry helpers, the ray caster, the 2D helpers and the image i/o are the ogre's code
unchanged; the figure, the palette, the poses, the effects and the sheets are new. Nothing here reads
or writes ../ogre.

WHO THEY ARE
  bloater    a swollen corpse-giant. A huge, taut, gas-filled belly, paler than the rest of him, with
             split, weeping skin (dark red tears with a livid rim, pus running from their lower ends),
             pustules, livid blotches; a small skull-faced head sunk between sloping shoulders, slack
             jaw; long thick arms that hang past his knees; stubby bent legs under the mass; a rotten
             rag of a loincloth. He leans BACK to carry the gut. Bigger than the ogre by a long way:
             he does not fit an 80 px cell, so his cell is 160 px (foot anchor 80, 152).
  bloatling  the same flesh, sloughed off: a round rubbery ball of belly on two small feet, nub arms,
             a lump of a head with a wide mouth on its top front. Waist high on a man. 80 px cell.

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle    bloater: laboured breathing, the belly swelling and sinking, bubbles of gas pushing up
          under the skin, a bead of pus that lets go of a split and falls. bloatling: it quivers,
          squash and stretch.
  walk    a waddle: weight thrown from foot to foot, the belly swinging a beat behind.
  attack  bloater: an overhand ground slam with the RIGHT arm; 1-2 he twists away and the fist comes
          up above his head, he leans back; 3 he unwinds and drops: the fist hits the ground in front
          of his right foot and the belly comes down beside it and flattens, dust; 4 held; 5-6 he
          heaves himself up; 7 the still. The feet never move.
          bloatling: a bite: it rears back with its mouth open (2) and snaps forward and shut (3).
  death   Putrid Burst (the kit: it ruptures when it dies). 1 struck, 2 it swells and the splits
          gape, 3 it bursts (the belly is gone, an open torn bowl of raw flesh in its place, the
          flaps and gobbets thrown out). bloater: 4-5 what is left goes over on its back in a
          spreading pool of pus, 6-7 lies still. bloatling: the emptied skin sinks into its puddle.
          The corpse is frame 7.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/bloater/bloater.py -- --unit bloater|bloatling
    [--quick | --dirs se,ne | --anims attack | --ss 3 | --height N | --no-gif]
Writes bloater/out/<unit>: the 48 game files and the review sheets (compare.png, eight.png,
lineup.png, corpses.png, all.gif, _views/). Nothing is copied into the game.
Run the bloatling first: the bloater's lineup.png puts it beside him. check.cjs (node) is an
independent check of the files. (This file is put together by scratch/assemble.cjs from
scratch/template.py and the ogre's shared code; edit the template, then assemble.)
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
UNIT = arg("--unit", "bloater")
assert UNIT in ("bloater", "bloatling"), UNIT
BOSS = UNIT == "bloater"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", UNIT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = 160 if BOSS else 80           # the boss does not fit 80: a bigger square cell, anchor (cell / 2, cell - 8)
FRAMES = 8
AX = CELL / 2.0                      # the figure's centre line
BOT_ROW = CELL - 8                   # the feet
HEIGHT = int(arg("--height", 106 if BOSS else 30))      # px, outline to outline, standing, facing south
TOP_ROW = BOT_ROW - HEIGHT + 1
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. units.ts: colour #8a9a3b (pus green),
# accent #d4e157. The ogre's olive is more saturated and darker; this is a paler, sicker ramp.
OUTLINE = "262a12"
G1, G2, G3, G4, G5 = "4d5630", "6d7838", "8a9a3b", "b2b860", "d9d996"
RAMPS = {  # shadow, base, light, highlight
    "flesh":  (G1, G2, G3, G4),                          # limbs, back, head: rotten, a step darker than the belly
    "taut":   (G2, G3, G4, G5),                          # the belly: skin stretched thin and pale
    "livid":  ("3b2f3f", "5a4a5c", "776a72", "776a72"),  # blood pooled under the skin
    "wound":  ("2b1216", "5c2020", "8c3a2c", "8c3a2c"),  # the splits; the inside of the burst belly
    "gash":   ("2b1216", "2b1216", "2b1216", "2b1216"),  # the deep of a split
    "pus":    (G4, "d4e157", "d4e157", "f2f7ae"),
    "crease": (OUTLINE, G1, G1, G1),
    "sole":   (G1, G2, G2, G2),
    "bone":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4"),
    "cloth":  ("2e2620", "4b3f33", "6b5c48", "6b5c48"),  # a rotten rag
    "hem":    ("2e2620", "2e2620", "4b3f33", "4b3f33"),
    "inside": ("2e2620", "2e2620", "2e2620", "2e2620"),
    "socket": ("17141f", "17141f", "17141f", "17141f"),
    "pool":   (G2, G4, G4, G4),
    "poolhi": ("d4e157", "d4e157", "d4e157", "d4e157"),
    "pooldk": (G2, G2, G2, G2),
    "gore":   ("5c2020", "5c2020", "5c2020", "5c2020"),
}
FXC = {"pus": "d4e157", "puslt": "f2f7ae", "pusdk": G4, "gore": "5c2020", "dust": "ded4b4", "dim": "a89e7f", "chip": "6f6a55"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FXC.items()}
C_EYE = ci("d4e157")

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("flesh",   "flesh",  1.0,  0.24, 0.78, 0.972, 2, True),
    ("taut",    "taut",   1.0,  0.16, 0.66, 0.940, 2, True),
    ("livid",   "livid",  1.0,  0.24, 0.80, 9.0, -1, True),
    ("wound",   "wound",  1.3,  0.05, 0.62, 9.0, -1, False),
    ("gash",    "gash",   1.3, 0, 9, 9, -1, False),
    ("gobp",    "pus",    1.0,  0.20, 0.97, 9.0, -1, False),
    ("vein",    "livid",  1.5,  0.24, 0.80, 9.0, -1, True),
    ("pus",     "pus",    1.6, -0.10, 0.55, 0.92, -1, False),
    ("crease",  "crease", 1.2,  0.10, 9.0, 9.0, -1, True),
    ("sole",    "sole",   1.0,  0.0, 9.0, 9.0, -1, False),
    ("nail",    "bone",   1.7, -0.10, 0.45, 9.0, -1, False),
    ("bone",    "bone",   2.2, -0.10, 0.45, 9.0, -1, False),
    ("cloth",   "cloth",  1.0, -0.05, 0.66, 9.0, -1, True),
    ("hem",     "hem",    1.0, -0.05, 0.80, 9.0, -1, True),
    ("inside",  "inside", 0.8, 0, 9, 9, -1, False),
    ("socket",  "socket", 1.4, 0, 9, 9, -1, False),
    ("raw",     "wound",  1.0,  0.30, 0.86, 9.0, -1, False),
    ("pool",    "pool",   1.0, -9.0, 9.0, 9.0, -1, False),
    ("poolhi",  "poolhi", 1.0, 0, 9, 9, -1, False),
    ("pooldk",  "pooldk", 1.0, 0, 9, 9, -1, False),
    ("gore",    "gore",   1.0, 0, 9, 9, -1, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_T2 = np.array([r[5] for r in REGIONS])
REG_RIM = np.array([r[6] for r in REGIONS])
REG_CAST = np.array([r[7] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("socket", "inside", "poolhi", "pooldk", "gore", "pool", "gash") for r in REGIONS])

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


def plate(poly, thick, centre):
    """A flat plate in the YZ plane from an outline (y, z) that is star-shaped about `centre`."""
    n = len(poly)
    V = ([(thick / 2, y, z) for y, z in poly] + [(-thick / 2, y, z) for y, z in poly]
         + [(thick / 2,) + tuple(centre), (-thick / 2,) + tuple(centre)])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(2 * n, i, j), (2 * n + 1, j + n, i + n), (i, i + n, j + n, j)]
    return V, F


def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], geo[1]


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


def unitv_rows(V):
    V = np.array(V, dtype=float)
    return V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9)


def S4(sx, sy, sz):
    M = np.eye(4)
    M[0, 0], M[1, 1], M[2, 2] = sx, sy, sz
    return M


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb (region per tri: front / back face), group, smooth, caster, m)
GROUPS = ["", "pelvis", "torso", "belly", "head", "jaw", "pust",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "burst", "pool"]


def part(name, geo, front, back=None, group="torso", smooth=True, caster=True, center=None, m=None):
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    # outward winding: away from `center` (a point, or None = the part's centroid)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fc = V[F].mean(1)
    if callable(center):
        c = np.array([center(p) for p in fc])
    else:
        c = V.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front]) if isinstance(front, str) else np.array([RI[x] for x in front])
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name)
    PARTS.append(p)
    return p


def axis_center(p):
    return (0.0, 0.0, p[2])


# --- proportions. One body plan, two sets of numbers.
if BOSS:
    # a mountain of gas on short bent legs. He leans back to carry it; the head is craned forward
    # and sunk between the shoulders; the arms hang past the knees.
    Z_HIP, Z_WAIST = 0.30, 0.42
    HUNCH = float(arg("--hunch", -5.0))       # degrees the torso leans forward at rest (negative: back)
    HEAD_UP = float(arg("--head-up", -9.0))   # the face is lifted to look out from between the shoulders
    NECK = np.array([0.0, -0.125, 1.005])
    SHO = np.array([0.385, 0.030, 0.900])     # left shoulder (+X), torso space; the right one is mirrored
    HIP = np.array([0.185, 0.0, Z_HIP])
    UA, FA, FIST = 0.325, 0.300, 0.060
    TH, SH = 0.150, 0.140
    R_ARM, R_LEG = 0.116, 0.125
    FOOT = (0.200, 0.300, 0.110)
    TORSO = [(0.300, 0.250, 0.210, 0.0, 0.010), (0.400, 0.340, 0.290, 0.0, 0.000), (0.520, 0.385, 0.320, 0.0, -0.005),
             (0.660, 0.395, 0.320, 0.0, -0.005), (0.800, 0.380, 0.295, 0.0, 0.000), (0.900, 0.335, 0.250, 0.0, 0.012),
             (0.965, 0.230, 0.180, 0.0, 0.015), (1.015, 0.110, 0.100, 0.0, 0.000)]
    BEL_C, BEL_S = np.array([0.0, -0.215, 0.575]), np.array([0.92, 0.86, 0.78])
    HS, JW = float(arg("--hs", 1.12)), 1.0
    JAW0 = 15.0                               # the jaw hangs slack
    FEET0 = ((0.245, -0.105, 0.0, 22.0, 0.0), (-0.245, -0.045, 0.0, -22.0, 0.0))     # left (+X, forward), right
    HAND0 = np.array([0.480, -0.050, 0.400])  # the left fist at rest, torso space; the right one is mirrored
    SPLITS = [(-16.0, 34.0, -8.0, 2.6, 5.0), (50.0, 30.0, 2.0, 2.0, -4.0), (128.0, 28.0, -6.0, 2.4, 4.0), (-118.0, 32.0, 0.0, 2.2, -5.0)]
    RIMW, WEEP, WEEPW = 1.6, 15.0, 1.1
    # wandering trunks with a short side branch or two (not forks: a fork reads as a drawn letter)
    VEINS = [(-66, 48, -58, 34), (-58, 34, -50, 26), (-50, 26, -53, 12), (-53, 12, -46, 0), (-58, 34, -69, 28), (-53, 12, -61, 7),
             (20, 58, 27, 44), (27, 44, 24, 32), (24, 32, 31, 20), (31, 20, 29, 8), (27, 44, 37, 41), (31, 20, 39, 15),
             (102, 44, 96, 28), (96, 28, 101, 14), (101, 14, 94, 0), (96, 28, 87, 23),
             (-152, 44, -143, 28), (-143, 28, -149, 12), (-149, 12, -141, 0), (-143, 28, -133, 23),
             (174, 30, 166, 14), (166, 14, 170, 0), (-90, 48, -84, 32), (-84, 32, -92, 18), (-92, 18, -86, 6)]
    VEINW = 0.75
    BUR_C, BUR_R, BUR_D = np.array([0.0, -0.300, 0.575]), 0.350, 0.150
    POOL_RX, POOL_RY = 0.60, 0.70
    SZ = 1.0
    SAG, LUMP = 1.0, 1.0
    MOUTH_Z = 0.030
    ROOT_Y = 0.070                            # he is drawn this far back: his feet, not his hips, stand on the anchor
else:
    Z_HIP, Z_WAIST = 0.125, 0.170
    HUNCH = float(arg("--hunch", 3.0))
    HEAD_UP = 0.0
    NECK = np.array([0.0, -0.140, 0.470])
    SHO = np.array([0.235, 0.000, 0.370])
    HIP = np.array([0.105, 0.0, Z_HIP])
    UA, FA, FIST = 0.095, 0.090, 0.035
    TH, SH = 0.065, 0.060
    R_ARM, R_LEG = 0.055, 0.066
    FOOT = (0.120, 0.180, 0.064)
    TORSO = [(0.110, 0.140, 0.130), (0.200, 0.220, 0.200), (0.320, 0.250, 0.220), (0.420, 0.220, 0.190),
             (0.500, 0.130, 0.120), (0.540, 0.060, 0.060)]
    BEL_C, BEL_S = np.array([0.0, -0.030, 0.330]), np.array([0.60, 0.58, 0.50])
    HS, JW = float(arg("--hs", 1.30)), 1.15
    JAW0 = 12.0
    FEET0 = ((0.130, -0.070, 0.0, 24.0, 0.0), (-0.130, -0.020, 0.0, -24.0, 0.0))
    HAND0 = np.array([0.285, -0.030, 0.205])
    SPLITS = [(-28.0, 34.0, -10.0, 6.0, 6.0), (140.0, 32.0, -6.0, 5.5, -5.0)]
    RIMW, WEEP, WEEPW = 4.0, 22.0, 3.0
    VEINS = []
    VEINW = 2.0
    BUR_C, BUR_R, BUR_D = np.array([0.0, -0.190, 0.330]), 0.270, 0.110
    POOL_RX, POOL_RY = 0.52, 0.50
    SZ = 0.5
    SAG, LUMP = 0.5, 0.6
    ROOT_Y = 0.045
    MOUTH_Z = 0.018
ANKLE = np.array([0.0, 0.14 * FOOT[1], 0.64 * FOOT[2]])
BEL_PIV = np.array([0.0, BEL_C[1] + 0.20 * BEL_S[1], BEL_C[2] - (0.0 if BOSS else 0.40 * BEL_S[2])])   # the belly swells away from here
HIDE = np.array([0.0, 0.02, BEL_C[2]])       # inside the torso: where a part that is not there is put


def belly_shape(U):
    """Unit directions (N, 3) -> the belly's surface in its own unit space: it sags (heavy below, drawn in
    above) and it is lumpy (gas under the skin), so its tones break up instead of ringing like a ball's."""
    U = np.array(U, dtype=float)
    dz = U[:, 2]
    kxy = 1.0 + SAG * (0.11 * np.clip(-dz, 0, 1) - 0.07 * np.clip(dz, 0, 1))
    V = U * np.stack([kxy, kxy, np.ones(len(U))], 1)
    lump = 1.0 + LUMP * (0.060 * (noise3(U + 5.0, 0.55) - 0.5) + 0.030 * (noise3(U + 9.0, 0.24) - 0.5))
    return V * lump[:, None]


def bsurf(az, el, k=1.0):
    """A point on (k = 1) or under (k < 1) the belly's surface: az from his front (+ = his left), el up."""
    a, e = math.radians(az), math.radians(el)
    u = np.array([[math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)]])
    return BEL_C + k * 0.5 * BEL_S * belly_shape(u)[0]


TORSO_N = ("torso", "hump", "neckroll", "pec_l", "pec_r", "flank_l", "flank_r", "backroll", "backroll2", "hips", "blade_l", "blade_r")
part("torso", tube([tuple(s) + (0.0, 0.0)[len(s) - 3:] + (2.3,) for s in TORSO], seg=32), "flesh", group="torso", m="B")
if BOSS:
    part("hump", superellipsoid(0.62, 0.34, 0.24, c=(0.0, 0.100, 0.915)), "flesh", group="torso", m="B")
    part("neckroll", superellipsoid(0.38, 0.27, 0.12, c=(0.0, 0.020, 0.990)), "flesh", group="torso", m="B", caster=False)
    for _s, _n in ((1, "l"), (-1, "r")):
        part(f"pec_{_n}", superellipsoid(0.30, 0.22, 0.18, c=(_s * 0.215, -0.140, 0.880)), "flesh", group="torso", m="B", caster=False)
        part(f"flank_{_n}", superellipsoid(0.20, 0.34, 0.16, c=(_s * 0.335, 0.050, 0.500)), "flesh", group="torso", m="B", caster=False)
    part("backroll", superellipsoid(0.62, 0.20, 0.14, c=(0.0, 0.245, 0.520)), "flesh", group="torso", m="B", caster=False)
    part("backroll2", superellipsoid(0.56, 0.18, 0.12, c=(0.0, 0.255, 0.690)), "flesh", group="torso", m="B", caster=False)
    part("hips", superellipsoid(0.66, 0.50, 0.26, c=(0.0, 0.020, 0.310)), "flesh", group="pelvis", m="P")
    for _k, (_z, _y) in enumerate(((0.580, 0.318), (0.650, 0.322), (0.720, 0.318), (0.790, 0.305), (0.855, 0.285))):   # the knobs of his spine
        part(f"vert_{_k}", superellipsoid(0.060, 0.050, 0.050, U=8, V=6, c=(0.0, _y, _z)), "flesh", group="torso", m="B", caster=False)
    for _s, _n in ((1, "l"), (-1, "r")):                                                                              # shoulder blades
        part(f"blade_{_n}", superellipsoid(0.22, 0.10, 0.24, c=(_s * 0.200, 0.262, 0.800)), "flesh", group="torso", m="B", caster=False)
else:
    part("hips", superellipsoid(0.36, 0.32, 0.15, c=(0.0, 0.000, 0.135)), "flesh", group="pelvis", m="P")
# the belly: it has its own matrix (it swells, lags, swings), and is its own group (it is a thing in front of him)
_bg = superellipsoid(2.0, 2.0, 2.0, 0.96, 0.96, U=48, V=24)
part("belly", ((BEL_C + 0.5 * BEL_S * belly_shape(unitv_rows(_bg[0]))).tolist(), _bg[1]), "taut", group="belly", m="BELLY",
     center=tuple(BEL_C))

# pustules: fat yellow boils (real lumps, so they keep their place from frame to frame)
if BOSS:
    _PUST = [("B", (0.300, 0.110, 0.975), 0.030), ("B", (0.250, 0.170, 0.960), 0.022), ("B", (-0.230, 0.180, 0.985), 0.028),
             ("B", (0.110, 0.310, 0.800), 0.030), ("B", (-0.260, 0.275, 0.640), 0.028), ("B", (-0.200, 0.300, 0.600), 0.020),
             ("BELLY", tuple(bsurf(78.0, 26.0, 0.985)), 0.030), ("BELLY", tuple(bsurf(86.0, 17.0, 0.985)), 0.021),
             ("BELLY", tuple(bsurf(-70.0, 12.0, 0.985)), 0.030), ("BELLY", tuple(bsurf(-62.0, 3.0, 0.985)), 0.022),
             ("BELLY", tuple(bsurf(18.0, 46.0, 0.985)), 0.026), ("BELLY", tuple(bsurf(168.0, 30.0, 0.985)), 0.028)]
else:
    _PUST = [("BELLY", tuple(bsurf(72.0, 30.0, 0.97)), 0.034), ("BELLY", tuple(bsurf(-100.0, 22.0, 0.97)), 0.034),
             ("BELLY", tuple(bsurf(175.0, 34.0, 0.97)), 0.034), ("BELLY", tuple(bsurf(20.0, -2.0, 0.97)), 0.030)]
for _k, (_m, _c, _r) in enumerate(_PUST):
    _c = np.array(_c, dtype=float)
    _o = unitv(_c - (BEL_C if _m == "BELLY" else np.array([0.0, 0.0, _c[2]])))       # outwards
    part(f"boil_{_k}", superellipsoid(3.4 * _r, 3.4 * _r, 3.4 * _r, U=8, V=6, c=tuple(_c - _o * 1.25 * _r)), "livid", group="pust", m=_m, caster=False)
    part(f"pust_{_k}", superellipsoid(2 * _r, 2 * _r, 2 * _r, U=8, V=6, c=tuple(_c + _o * 0.35 * _r)), "pus", group="pust", m=_m, caster=False)

# bubbles of gas that push up under the belly's skin and sink again (idle): each has its own matrix
GUR = {}
if BOSS:
    for _nm, _az, _el in (("gur_a", -58.0, -2.0), ("gur_b", 150.0, 18.0), ("gur_c", 60.0, 8.0)):
        GUR[_nm] = bsurf(_az, _el, 0.865)
        part(_nm, superellipsoid(0.26, 0.26, 0.20, U=12, V=8), "taut", group="belly", m=_nm, caster=False)

# ---- a rotten rag about the hips (the boss only)
if BOSS:
    KI_NU, KI_NV = 72, 8
    KI_TOP = 0.400

    def hem_z(a):
        d = (math.degrees(a) + 180) % 360 - 180
        front = max(0.0, 1.0 - (abs(d) / 46.0) ** 4)
        back = max(0.0, 1.0 - ((180 - abs(d)) / 36.0) ** 4)
        z = 0.250 - 0.120 * front - 0.080 * back + 0.020 * hash1(int((d + 180) / 9))
        for c, w, dep in ((-14, 7, 0.050), (10, 6, 0.040), (26, 5, 0.030), (172, 8, 0.05), (-165, 7, 0.04), (-150, 6, 0.03), (150, 6, 0.03),
                          (70, 6, 0.03), (-80, 6, 0.03)):
            dd = abs((d - c + 180) % 360 - 180)
            z = max(z, min(0.270, z + dep * max(0.0, 1.0 - dd / w)))
        return z

    HEM_TAB = np.array([hem_z(math.radians(d_)) for d_ in range(360)])

    def kilt_fn(u, v):
        a = 2 * math.pi * u
        z = KI_TOP - (KI_TOP - hem_z(a)) * v
        rx = 0.318 + 0.034 * v ** 0.8
        ry = 0.262 + 0.056 * v ** 0.8
        fold = 1.0 + 0.035 * v * math.cos(6 * a + 0.6)
        return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)

    part("kilt", band(kilt_fn, KI_NU, KI_NV), "cloth", "inside", group="pelvis", center=axis_center, m="P")
    KI_A = np.array([2 * math.pi * (i / KI_NU) for _ in range(KI_NV + 1) for i in range(KI_NU)])
    KI_V = np.array([j / KI_NV for j in range(KI_NV + 1) for _ in range(KI_NU)])

# ---- the head (origin = the neck pivot): a small skull of a head; no nose; the jaw has its own hinge
JAW_HINGE = np.array([0.0, 0.020, 0.030]) * HS


def hpart(name, geo, front, group="head", m="H", **kw):
    return part(name, moved(geo, M=np.eye(3) * HS), front, group=group, m=m, **kw)


hpart("cranium", superellipsoid(0.200, 0.215, 0.180, 0.9, 0.9, c=(0.0, -0.035, 0.095)), "flesh")
hpart("brow", superellipsoid(0.212, 0.070, 0.040, 0.5, 0.6, U=16, V=8, c=(0.0, -0.116, 0.124)), "flesh", caster=False)
for _s, _n in ((1, "l"), (-1, "r")):
    hpart(f"socket_{_n}", superellipsoid(0.062, 0.044, 0.050, 0.6, 0.6, U=10, V=6, c=(_s * 0.052, -0.126, 0.086)), "socket", caster=False)
# the upper jaw: the mouth is the gap between it and the lower jaw as that hangs
hpart("maxilla", superellipsoid(0.186 * JW, 0.120, 0.064, 0.6, 0.7, U=14, V=6, c=(0.0, -0.112, 0.034)), "flesh", caster=False)
hpart("jaw", superellipsoid(0.230 * JW, 0.200, 0.120, 0.6, 0.75, U=18, V=8, c=(0.0, -0.075, -0.010)), "flesh", group="jaw", m="J")
for _x, _r in (() if BOSS else ((0.052 * JW, 0.017), (-0.040 * JW, 0.013))):          # the bloatling: two snaggle teeth in the lower jaw
    hpart(f"tooth_{'l' if _x > 0 else 'r'}", superellipsoid(2 * _r, 2 * _r, 2.6 * _r, U=8, V=6, c=(_x, -0.158, 0.058)), "bone",
          group="jaw", m="J", caster=False)
for _s, _n in ((1, "l"), (-1, "r")):
    hpart(f"ear_{_n}", sweep([(_s * 0.085, 0.005, 0.080), (_s * 0.122, 0.020, 0.092), (_s * 0.146, 0.032, 0.108)],
                             lambda t: 0.036 * (1 - t) + 0.014, seg=8, flat=0.5), "flesh", caster=False)
EYE_L, EYE_R = np.array([0.052, -0.150, 0.086]) * HS, np.array([-0.052, -0.150, 0.086]) * HS

# ---- arms (built hanging down -Z from the joint): long, thick, soft; fists like stones
_ua = tube([(0.060 * SZ, R_ARM * 0.50, R_ARM * 0.50), (0.0, R_ARM * 1.02, R_ARM * 1.04), (-0.35 * UA, R_ARM * 1.04, R_ARM * 1.06),
            (-0.70 * UA, R_ARM * 0.92, R_ARM * 0.94), (-UA, R_ARM * 0.80, R_ARM * 0.82), (-UA - 0.030 * SZ, R_ARM * 0.55, R_ARM * 0.57)], seg=16)
_fa = tube([(0.030 * SZ, R_ARM * 0.56, R_ARM * 0.58), (0.0, R_ARM * 0.80, R_ARM * 0.82), (-0.30 * FA, R_ARM * 0.84, R_ARM * 0.88),
            (-0.65 * FA, R_ARM * 0.76, R_ARM * 0.80), (-FA, R_ARM * 0.64, R_ARM * 0.66)], seg=16)
_fist = merge(superellipsoid(R_ARM * 1.75, R_ARM * 1.90, R_ARM * 1.70, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST)),
              superellipsoid(R_ARM * 1.50, R_ARM * 0.90, R_ARM * 0.80, 0.6, 0.6, U=10, V=6, c=(0.0, -R_ARM * 0.62, -FA - FIST - R_ARM * 0.45)))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "flesh", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "flesh", group=f"arm_{_n}f", caster=False)
    part(f"fist_{_n}", _fist, "flesh", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: short and thick; broad bare feet with three toes and cracked nails
_th = tube([(0.030 * SZ, R_LEG * 0.72, R_LEG * 0.72), (0.0, R_LEG, R_LEG * 1.03), (-0.45 * TH, R_LEG * 0.94, R_LEG * 0.97),
            (-TH, R_LEG * 0.76, R_LEG * 0.80)], seg=16)
_sh = tube([(0.025 * SZ, R_LEG * 0.66, R_LEG * 0.70), (-0.20 * SH, R_LEG * 0.82, R_LEG * 0.87), (-0.55 * SH, R_LEG * 0.74, R_LEG * 0.78),
            (-SH, R_LEG * 0.64, R_LEG * 0.68)], seg=16)
_foot = merge(superellipsoid(FOOT[0], FOOT[1], FOOT[2], 0.75, 0.85, U=12, V=6, c=(0.0, -0.12 * FOOT[1], 0.5 * FOOT[2])),
              *[superellipsoid(0.36 * FOOT[0], 0.34 * FOOT[1], 0.61 * FOOT[2], 0.8, 0.8, U=8, V=6,
                               c=(_x, -0.66 * FOOT[1] + 0.23 * abs(_x), 0.316 * FOOT[2]))
                for _x in (-0.33 * FOOT[0], 0.0, 0.33 * FOOT[0])])
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "flesh", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "flesh", group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _foot, "flesh", group=f"foot_{_n}", caster=False)


# ---- what is left of the belly once it has burst: an open, torn bowl of raw flesh, pale skin outside,
# its rim in ragged flaps (origin = BUR_C on the torso's front; it opens forward, -Y)
def burst_fn(u, v):
    a = 2 * math.pi * u
    rag = 1.0 + 0.15 * math.sin(4 * a + 0.7) + 0.11 * math.sin(7 * a + 2.1) + 0.07 * math.sin(13 * a + 0.4)
    r = BUR_R * (v ** 0.7) * (1.0 + (rag - 1.0) * v * v)
    y = -BUR_D * (v ** 1.7) * (0.35 + 0.65 * rag + 0.5 * (rag - 1.0)) + 0.02 * SZ
    return (r * math.sin(a), y, 0.94 * r * math.cos(a))


part("burst", band(burst_fn, 52, 8), "raw", "taut", group="burst", center=(0.0, 5.0, 0.0), m="BURST", caster=False)
for _k, (_c, _s) in enumerate((((0.07, -0.035, -0.04), (0.20, 0.10, 0.17)), ((-0.10, -0.030, 0.06), (0.16, 0.09, 0.13)),
                               ((0.00, -0.025, 0.13), (0.13, 0.08, 0.10)))):
    part(f"gut_{_k}", superellipsoid(_s[0] * BUR_R / 0.4, _s[1] * BUR_R / 0.4, _s[2] * BUR_R / 0.4, U=10, V=6,
                                     c=tuple(np.array(_c) * BUR_R / 0.4)), "livid" if _k == 1 else "raw", group="burst", m="BURST", caster=False)

# ---- the pool it leaves: a fan on the ground, built in the picture's own frame (x across, y into the
# picture); rest z = 0 at the middle, 1 at the rim (the paint reads it); posed flat on the ground
_PN = 32
_pv = [(0.0, 0.0, 0.0)]
for _i in range(_PN):
    _a = 2 * math.pi * _i / _PN
    _rr = 1.0 + (0.16 if BOSS else 0.06) * math.sin(3 * _a + 1.0) + 0.09 * math.sin(7 * _a + 0.5) + 0.06 * math.sin(11 * _a + 2.0)
    _pv.append((_rr * math.cos(_a), _rr * math.sin(_a), 1.0))
part("pool", (_pv, [(0, 1 + _i, 1 + (_i + 1) % _PN) for _i in range(_PN)]), "pool", group="pool", center=None, m="POOL",
     caster=False, smooth=False)

# ---- gobbets thrown out when it bursts: real lumps (so they are outlined and hidden like everything else);
# placed in the picture's frame, frame by frame; not there the rest of the time
NGOB = 14
GOBS = []
for _i in range(NGOB):
    _a = 2 * math.pi * (_i + 0.6 * hash1(_i + 21)) / NGOB
    GOBS.append(dict(a=_a, d=0.5 * BEL_S[0] * 1.24 * (1.0 + 0.38 * hash1(_i + 33)), vz=SZ * (0.06 + 0.15 * hash1(_i + 47)),
                     r=SZ * (0.016 + 0.026 * hash1(_i + 59) ** 1.5) * (1.0 if BOSS else 1.5)))
    _g = merge(superellipsoid(2.0, 1.5, 1.3, 0.8, 0.8, U=8, V=6), superellipsoid(1.3, 1.2, 1.1, U=8, V=6, c=(0.75 * (hash1(_i + 3) - 0.5) * 2, 0.4, 0.45)))
    part(f"gob_{_i}", moved(_g, M=rot("z", 360.0 * hash1(_i + 77)) @ rot("x", 60.0 * hash1(_i + 81))), ("gobp", "raw", "taut", "gobp", "raw", "livid")[_i % 6],
         group="pool", m="GOB", caster=False)

PN = {p["name"]: i for i, p in enumerate(PARTS)}

# the combined index space
_off, _tris, _treg_f, _treg_b, _tpart = 0, [], [], [], []
for _i, _p in enumerate(PARTS):
    _p["off"] = _off
    _tris.append(_p["F"] + _off)
    _treg_f.append(_p["rf"])
    _treg_b.append(_p["rb"])
    _tpart.append(np.full(len(_p["F"]), _i))
    _off += len(_p["V"])
TRIS = np.concatenate(_tris)
TREG_F, TREG_B, TPART = np.concatenate(_treg_f), np.concatenate(_treg_b), np.concatenate(_tpart)
TGROUP = np.array([PARTS[i]["group"] for i in TPART])
TSMOOTH = np.array([PARTS[i]["smooth"] for i in TPART])
TRIS_LIST = [tuple(t) for t in TRIS.tolist()]
_cast_tris = np.nonzero(np.array([PARTS[i]["caster"] for i in TPART]))[0]
CAST_TRIS_LIST = [tuple(t) for t in TRIS[_cast_tris].tolist()]
NV_ALL = _off
REST = np.concatenate([p["V"] for p in PARTS])
POOLV = np.concatenate([np.full(len(p["V"]), p["name"] == "pool") for p in PARTS])
GOBV = np.concatenate([np.full(len(p["V"]), p["name"].startswith("gob_")) for p in PARTS])
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith("foot_")) for p in PARTS])
TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)
TP_SEED = np.array([hash1(7 + 3 * i) * 40.0 for i in range(len(PARTS))])       # so that no two limbs wear the same blotches
TP_TORSO = np.array([n in TORSO_N for n in TP_NAME])
PLAIN = ("jaw", "brow", "cranium", "maxilla", "fist_r", "fist_l", "foot_r", "foot_l", "ear_l", "ear_r")


BLOTCH_CELL, BLOTCH_AT = float(arg("--blotch-cell", 0.15 if BOSS else 0.11)), float(arg("--blotch", 0.70 if BOSS else 0.74))
TEAR = 0.0          # how far the belly's splits have gaped (the death sets it, frame by frame)


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    flesh = reg == RI["flesh"]
    names = TP_ARR[pidx]
    torso = TP_TORSO[pidx]
    # livid blotches, everywhere but the face, the fists and the feet (the torso's parts share one field)
    seed = np.where(torso, 0.0, TP_SEED[pidx])
    nz = noise3(rest + seed[:, None], BLOTCH_CELL)
    reg[flesh & ~np.isin(names, PLAIN) & (nz > BLOTCH_AT)] = RI["livid"]
    if BOSS:
        # a split in his back, over the left flank, weeping like the belly's
        bk = torso & (y > 0.10)
        tb = (0.830 - z) / 0.200
        dv = np.abs(x - (0.175 + 0.022 * np.sin(tb * 7.8)))
        wb = 0.016 * (0.30 + 0.70 * np.sin(np.pi * np.clip(tb, 0.0, 1.0)) ** 0.7)
        reg[bk & (tb > -0.08) & (tb < 1.08) & (dv < wb + 0.016)] = RI["livid"]
        reg[bk & (tb > 0.0) & (tb < 1.0) & (dv < wb)] = RI["wound"]
        reg[bk & (tb > 0.15) & (tb < 0.85) & (dv < 0.40 * wb)] = RI["gash"]
        reg[bk & (z < 0.640) & (z > 0.540) & (np.abs(x - (0.175 + 0.022 * math.sin(7.8)) - 0.006 * np.sin(z * 90.0)) < 0.011)] = RI["pus"]
    # ---- the belly: blood pooled in its underside, splits with a livid rim, pus weeping from their lower ends
    bel = names == "belly"
    if bel.any():
        d = (rest - BEL_C) / (BEL_S / 2)
        az = np.degrees(np.arctan2(d[:, 0], -d[:, 1]))
        el = np.degrees(np.arcsin(np.clip(d[:, 2] / np.maximum(np.linalg.norm(d, axis=1), 1e-9), -1.0, 1.0)))
        ce = np.cos(np.radians(el))
        nb = noise3(rest + 7.3, BLOTCH_CELL * 1.3)
        reg[bel & (el < -40.0 + 30.0 * nb)] = RI["livid"]
        reg[bel & (nb > 0.80) & (el < 25.0)] = RI["livid"]
        tautm = bel & (reg == RI["taut"])
        azc_, elc_ = az * ce, el
        for (a1, e1v, a2, e2v) in VEINS:       # veins under the stretched skin: thin livid lines
            c1 = math.cos(math.radians((e1v + e2v) / 2))
            p1, p2 = np.array([a1 * c1, e1v]), np.array([a2 * c1, e2v])
            q = np.stack([((az - a1 + 180.0) % 360.0 - 180.0 + a1) * c1, el], 1)
            ab = p2 - p1
            tt = np.clip(((q - p1) @ ab) / float(ab @ ab), 0.0, 1.0)
            dist = np.linalg.norm(q - (p1 + tt[:, None] * ab), axis=1)
            reg[tautm & (dist < VEINW)] = RI["vein"]
        if BOSS:       # the navel: a dark knot, pushed out
            reg[bel & (np.abs(az) * ce < 3.2) & (np.abs(el + 16.0) < 3.2)] = RI["crease"]
        for az0, e1, e0, hw, zig in SPLITS:
            e1_, e0_ = e1 + 7.0 * TEAR, e0 - 7.0 * TEAR
            t = (e1_ - el) / (e1_ - e0_)
            azc = az0 + zig * np.sin(t * 7.8)
            dev = np.abs((az - azc + 180.0) % 360.0 - 180.0) * ce
            w = hw * (0.30 + 0.70 * np.sin(np.pi * np.clip(t, 0.0, 1.0)) ** 0.7) * (1.0 + 1.8 * TEAR)
            reg[bel & (t > -0.08) & (t < 1.08) & (dev < w + RIMW)] = RI["livid"]
            reg[bel & (t > 0.0) & (t < 1.0) & (dev < w)] = RI["wound"]
            reg[bel & (t > 0.12) & (t < 0.88) & (dev < 0.42 * w)] = RI["gash"]
            aze = az0 + zig * math.sin(7.8)
            reg[bel & (el < e0_ + 3.0) & (el > e0_ - WEEP) & (np.abs((az - aze + 180.0) % 360.0 - 180.0) * ce < WEEPW)] = RI["pus"]
    # ---- the mouth: the top of the lower jaw is dark (it shows as the jaw drops)
    xh, yh, zh = x / HS, y / HS, z / HS
    reg[(names == "jaw") & (np.abs(xh) < 0.088 * JW) & (yh < -0.098) & (zh > MOUTH_Z - 1.2 * xh * xh)] = RI["socket"]
    if BOSS:
        # a dribble from the corner of his mouth
        reg[(names == "jaw") & (np.abs(xh - 0.050) < 0.011) & (yh < -0.135) & (zh < 0.022) & (zh > -0.050)] = RI["pus"]
    for n_ in ("l", "r"):
        foot = names == f"foot_{n_}"
        reg[foot & (z < 0.18 * FOOT[2])] = RI["sole"]
        reg[foot & (y < -0.776 * FOOT[1] + 0.21 * np.abs(x)) & (z > 0.35 * FOOT[2])] = RI["nail"]
    if BOSS:
        # the rag: a darker ragged edge
        kilt = (names == "kilt") & (reg == RI["cloth"])
        hz = HEM_TAB[(np.degrees(np.arctan2(x, -y)).astype(int)) % 360]
        reg[kilt & (z < hz + 0.026)] = RI["hem"]
    # ---- the burst belly: raw inside, the torn skin pale at its rim
    bur = names == "burst"
    if bur.any():
        rho = np.sqrt(x * x + z * z) / BUR_R
        ab_ = np.arctan2(x, z)
        edge = 0.80 + 0.06 * np.sin(6 * ab_ + 1.3)
        reg[bur & (reg == RI["raw"]) & (rho > edge)] = RI["taut"]
        reg[bur & (reg == RI["raw"]) & (rho > edge - 0.10) & (rho <= edge)] = RI["wound"]
    # ---- the pool: a dark rim, brighter patches, flecks of gore
    pool = names == "pool"
    if pool.any():
        npz = noise3(np.stack([x, y, np.zeros(len(x))], 1) + 3.1, 0.34)
        reg[pool & (npz > 0.58) & (z < 0.78)] = RI["poolhi"]
        reg[pool & (noise3(np.stack([x, y, np.zeros(len(x))], 1) + 11.7, 0.22) > 0.80) & (z < 0.70)] = RI["gore"]
        reg[pool & (z > 0.84)] = RI["pooldk"]
    return reg


# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 48.0, 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# He always goes over backwards (the burst throws him), and as he goes he turns (at most a quarter turn)
# so that he comes to lie ACROSS the picture, never end-on to the camera.
TURN = {0: 90.0, 45: 45.0, 90: 0.0, 135: -45.0, 180: 90.0, 225: 45.0, 270: 0.0, 315: -45.0}
SLIDE = {}                   # world x that centres the fallen body in the cell: measured, once the model can be posed
POOL_C = {}                  # where the pool lies (the burst belly's place in the last frame), per view
BURST_O = {}                 # where the belly was when it burst, per view
DRIP_OF = {}                 # which split weeps in this view: decided once, from the still
EYES_ON = {}                 # whether the face shows in this view: decided once, from the still
# the head turns a little into the picture (towards the camera: to his right in the east views, to his left in the west)
HEAD_YAW = {0: 0.0, 45: -16.0, 90: -10.0, 135: -8.0, 180: 0.0, 225: 8.0, 270: 10.0, 315: 16.0}
HR0, HL0 = HAND0 * (-1, 1, 1), HAND0.copy()
GURS = [0.40, 0.40, 0.56, 0.74, 0.86, 0.76, 0.58, 0.40]        # a bubble's size through the idle (0.40: sunk out of sight)
GUR_STILL = {"gur_a": GURS[0], "gur_b": GURS[3], "gur_c": GURS[5]}   # where the still (idle 0) has them: every other clip keeps that


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=0.0, pitch=0.0, roll=0.0,                      # torso, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0, jaw=JAW0,      # head, on top of the torso
        belly=(0.0, 0.0, 0.0), bscale=(1.0, 1.0, 1.0),               # the belly against the torso: x, y (units), z (px); its swelling
        gur={k: GUR_STILL[k] for k in GUR},
        hr=HR0.copy(), hl=HL0.copy(), hr_w=None, hl_w=None,          # the fists: torso space, or (_w) his own ground space
        elbow=0.25, pole_r=None, pole_l=None,
        feet=FEET0, sway=(0.0, 0.0), flut=(0.0, 0.0), flap=0.0,      # the rag
        fall=0.0, slump=0.0, turn=0.0, slide=0.0, burst=0.0, bury=1.0, deflate=0.0, pool=0.0, tear=0.0, fxb=0, dust=0, drip=None, blink=0)


# ---- the walk: a waddle. The left foot comes down in front on frame 0 (where the still has it), the right on 4.
DUTY = 0.625
STRIDE = (FEET0[1][1] - FEET0[0][1]) / 0.8          # so that the planted feet of frame 0 are the still's
WALK_Y0 = FEET0[0][1] + STRIDE / 2
W_BOB = [0, 1, 2, 0, 0, 1, 2, 0] if BOSS else [0, 1, 1, 0, 0, 1, 1, 0]     # px: heaved up over each step, and dropped on to it
W_BELLY = [0, -1, -1, 1, 0, -1, -1, 1] if BOSS else [0, 0, -1, 1, 0, 0, -1, 1]   # px: the belly a frame behind the body
STEP_UP = 0.050 if BOSS else 0.034


def foot_path(p, x, toe):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and stamped down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), STEP_UP * math.sin(math.pi * t) ** 0.8, toe, 14.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the attack, frame by frame. bz px, by units (+ = the hips sit back), belly = (y units, z px), bs = the belly's
# scale; hr / hl = the fists in torso space, hr_w = the right fist in his own ground space (it stays where the blow landed).
if BOSS:
    # an overhand smash with the RIGHT arm, his whole weight behind it. He winds up twisted away, the fist above
    # his head; then he unwinds and DROPS: the fist comes over and down on to the ground in front of his right
    # foot, and the belly comes down with it and flattens on the ground. Held, a wobble; he heaves himself up.
    # The feet never move. (A blow further out in front is not possible: the cell ends a fist past his belly.)
    SLAM_AT = np.array([-0.400, -0.500, 0.130])      # where the fist lands, his own ground space
    ATT = [
        None,
        # 1 the arm comes out and up, he starts to lean back and turn his right shoulder away
        dict(bz=-1, by=0.010, pitch=-4, yaw=-12, roll=1, h_pitch=-2, hr=(-0.640, 0.100, 0.760), pole_r=(1.0, 0.6, -0.2),
             hl=(0.470, -0.110, 0.420), belly=(0.0, 0), bs=(1.0, 1.0, 1.0)),
        # 2 the top of it: up on his legs, leaning back, twisted away, the fist above and behind his head, the elbow out
        dict(bz=2, by=0.025, pitch=-10, yaw=-20, roll=2, h_pitch=-6, hr=(-0.500, 0.100, 1.230), pole_r=(1.0, 0.5, 0.1),
             hl=(0.440, -0.240, 0.500), belly=(0.010, 1), bs=(0.98, 0.98, 1.04)),
        # 3 THE BLOW: he unwinds and drops; the fist hits the ground, the belly hits it beside the fist and flattens
        dict(bz=-10, by=0.020, pitch=22, yaw=18, roll=-6, h_pitch=12, hr_w=SLAM_AT, pole_r=(1.0, 0.6, 0.3),
             hl=(0.560, 0.200, 0.560), belly=(-0.010, -1), bs=(1.08, 1.06, 0.89), dust=1),
        # 4 held: he settles a pixel, the belly rebounds
        dict(bz=-11, by=0.025, pitch=23, yaw=19, roll=-6, h_pitch=14, hr_w=SLAM_AT, pole_r=(1.0, 0.6, 0.3),
             hl=(0.560, 0.230, 0.530), belly=(-0.010, 1), bs=(1.02, 1.02, 0.96), dust=2),
        # 5 he heaves himself up, the fist comes off the ground
        dict(bz=-6, by=0.020, pitch=13, yaw=10, roll=-3, h_pitch=6, hr=(-0.520, -0.250, 0.400), pole_r=(0.8, 0.4, 0.0),
             hl=(0.510, 0.090, 0.440), belly=(-0.005, -1), bs=(1.03, 1.02, 0.97), dust=3),
        # 6 nearly there
        dict(bz=-2, by=0.010, pitch=4, yaw=3, roll=-1, h_pitch=1, hr=(-0.490, -0.120, 0.410),
             hl=(0.485, -0.020, 0.410), belly=(0.0, 1), bs=(0.99, 0.99, 1.02)),
        None,     # 7 = the still, exactly
    ]
    FLUNG = (np.array([-0.540, 0.060, 0.860]), np.array([0.540, 0.060, 0.860]))     # the arms thrown out as it swells
    LYING = (np.array([-0.640, 0.100, 0.700]), np.array([0.600, 0.100, 0.880]))     # ... and where they lie
else:
    # a bite: it rears back with its mouth open, snaps forward and shut. The feet never move.
    _h = lambda dy, dz: (tuple(HR0 + (0.0, dy, dz)), tuple(HL0 + (0.0, dy, dz)))
    ATT = [
        None,
        dict(bz=-1, by=0.012, pitch=-9, h_pitch=-5, jaw=14, bs=(1.03, 1.03, 0.96), belly=(0.0, 0), hands=_h(0.02, 0.01)),
        dict(bz=1, by=0.022, pitch=-19, h_pitch=-10, jaw=38, bs=(0.97, 0.97, 1.06), belly=(0.0, 0), hands=_h(0.05, 0.04)),
        dict(bz=-1, by=-0.022, pitch=8, h_pitch=-1, jaw=5, bs=(1.05, 1.06, 0.94), belly=(0.0, 0), hands=_h(-0.07, 0.03)),
        dict(bz=-2, by=-0.026, pitch=10, h_pitch=0, jaw=3, bs=(1.07, 1.06, 0.92), belly=(0.0, 0), hands=_h(-0.08, 0.02)),
        dict(bz=-1, by=-0.012, pitch=5, h_pitch=0, jaw=8, bs=(0.98, 0.98, 1.03), belly=(0.0, 0), hands=_h(-0.03, 0.01)),
        dict(bz=0, by=0.0, pitch=4, h_pitch=0, jaw=JAW0, bs=(1.0, 1.0, 1.0), belly=(0.0, 0), hands=_h(0.01, 0.0)),
        None,
    ]
    FLUNG = (np.array([-0.330, 0.020, 0.360]), np.array([0.330, 0.020, 0.360]))
    LYING = (np.array([-0.340, 0.050, 0.300]), np.array([0.330, 0.050, 0.380]))
# ---- the death: Putrid Burst. struck (1), it swells and the splits gape (2), it bursts (3), what is left
# goes over on its back (4, 5) in a spreading pool, and lies still (6, 7)
D_SWELL = [0, 0.08, 0.24, 0, 0, 0, 0, 0] if BOSS else [0, 0.10, 0.30, 0, 0, 0, 0, 0]
D_TEAR = [0, 0.35, 1.0, 0, 0, 0, 0, 0]
D_FALL = [0, 0, 0, 0.12, 0.70, 1.03, 1.0, 1.0]
D_BURST = [0, 0, 0, 1.18, 1.04, 1.0, 1.0, 1.0]
D_DEFL = [0, 0, 0, 0.25, 0.70, 1.0, 1.0, 1.0]
D_POOL = [0, 0, 0, 0.0, 0.45, 0.85, 1.0, 1.0]
D_FXB = [0, 0, 0, 1, 2, 3, 0, 0]
D_FLING = [0, 0.4, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
D_LIE = [0, 0, 0, 0.15, 0.7, 1.0, 1.0, 1.0]
D_JAW = [JAW0, JAW0 + 6, 34, 38, 28, 22, 22, 22]
D_BURY = [0, 0, 0, 1.75, 1.15, 0.80, 0.75, 0.75]        # how far the torn flaps stand out: thrown forward as it bursts, then they flop
D_SLUMP = [0, 0, 0, 0.30, 0.78, 1.04, 1.0, 1.0]


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % FRAMES
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        if BOSS:
            # laboured breathing: the chest heaves up a pixel; the head and the belly follow a frame late; the belly
            # swells as he fills and sinks as he empties; gas pushes up under the skin; a bead of pus falls (3..6)
            up = [0, 0, 1, 1, 1, 1, 0, 0][f]
            late = [0, 0, 0, 1, 1, 1, 1, 0][f]
            sw = [0.0, 0.25, 0.65, 1.0, 1.0, 0.70, 0.30, 0.0][f]
            # (the head rides the chest and the jaw is still: the face must not change shape from frame to frame)
            C.update(t_up=up,
                     belly=(0.0, 0.0, late - up), bscale=(1 + 0.030 * sw, 1 + 0.045 * sw, 1 + 0.022 * sw),
                     gur={"gur_a": GURS[f], "gur_b": GURS[(f + 3) % 8], "gur_c": GURS[(f + 5) % 8]},
                     sway=(0.004 * s, 0.0), flut=(0.003 * (1 - c), ph), drip=f)
        else:
            # it quivers: stretch, squash
            sq = [0.0, 0.5, 1.0, 0.5, 0.0, -0.5, -1.0, -0.5][f]
            hu = [0, 1, 1, 1, 0, -1, -1, -1][f]
            C.update(t_up=hu, bscale=(1 - 0.045 * sq, 1 - 0.045 * sq, 1 + 0.075 * sq), jaw=JAW0 + 3.0 * max(sq, 0.0))
    elif anim == "walk":
        bob, lag = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3])              # the left foot lands on 0
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3])        # the right on 4
        sl = math.sin(ph - 0.7)                                           # the belly: a beat behind the body
        c2 = math.cos(2 * ph)
        if BOSS:
            C.update(b=(0.048 * s, 0.0, px_up(bob)), p_roll=4.0 * s, p_yaw=5.0 * s,
                     yaw=-3.0 * s, pitch=2.0 * (1 - c2) / 2, roll=-1.5 * s,
                     h_up=lag - bob, h_roll=-2.5 * s, h_pitch=1.5 * math.sin(2 * ph),
                     belly=(0.042 * sl, 0.0, W_BELLY[f]), bscale=(1 + 0.018 * c2, 1.0, 1 - 0.028 * c2),
                     hr=HR0 + (0.0, -0.065 * c, 0.012 * (1 + c)), hl=HL0 + (0.0, 0.065 * c, 0.012 * (1 - c)),
                     feet=(fl, fr), sway=(0.012 * s, 0.0), flut=(0.006 * (1 - c2) / 2, 2 * ph), flap=0.022 * math.sin(2 * ph))
        else:
            C.update(b=(0.030 * s, 0.0, px_up(bob)), p_roll=7.0 * s, p_yaw=6.0 * s, roll=2.0 * s,
                     belly=(0.012 * sl, 0.0, W_BELLY[f]), bscale=(1 + 0.045 * c2, 1 + 0.045 * c2, 1 - 0.065 * c2),
                     hr=HR0 + (0.0, -0.030 * c, 0.0), hl=HL0 + (0.0, 0.030 * c, 0.0), feet=(fl, fr))
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        k = ATT[f]
        C.update(b=(0.0, k["by"], px_up(k["bz"])), pitch=k["pitch"], yaw=k.get("yaw", 0.0), roll=k.get("roll", 0.0),
                 h_pitch=k.get("h_pitch", 0.0), h_yaw=-0.6 * k.get("yaw", 0.0), jaw=k.get("jaw", JAW0),
                 belly=(0.0, k["belly"][0], k["belly"][1]), bscale=k["bs"],
                 pole_r=k.get("pole_r"), sway=(0.0, 0.02 * k["pitch"] / 25.0), flut=(0.005, ph * 2), flap=-0.03 * k["pitch"] / 25.0)
        if "hands" in k:
            C.update(hr=np.array(k["hands"][0]), hl=np.array(k["hands"][1]))
        if "hr" in k:
            C["hr"] = np.array(k["hr"], dtype=float)
        if "hl" in k:
            C["hl"] = np.array(k["hl"], dtype=float)
        if "hr_w" in k:
            C["hr_w"] = np.array(k["hr_w"], dtype=float)
        C["dust"] = k.get("dust", 0)
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        i = f
        lie = ease(D_FALL[i]) if BOSS else 0.0
        ks = D_SWELL[i]
        fx_, fy_, toe_ = FEET0[0][0], FEET0[0][1], FEET0[0][3]
        feet = ((fx_ + 0.03 * SZ * lie, fy_ - 0.05 * SZ * lie, 0.0, toe_ + 24.0 * lie, 78.0 * lie),       # the feet drop flat, toes away from him
                (-fx_ - 0.02 * SZ * lie, FEET0[1][1] - 0.05 * SZ * lie, 0.0, -toe_ - 16.0 * lie, 70.0 * lie))
        C.update(fall=-D_FALL[i] if BOSS else 0.0, slump=0.0 if BOSS else D_SLUMP[i], slide=SLIDE.get(view_deg, 0.0), turn=TURN[view_deg],
                 b=(0.0, [0, 0.02, 0.03, 0.02, 0, 0, 0, 0][i] * SZ, px_up([0, -1, 2, -3, 0, 0, 0, 0][i])),
                 pitch=[0, -5, -11, -8, 0, 0, 0, 0][i] - HUNCH * lie, roll=[0, 2, -2, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -8, -18, -14, -6, 0, 0, 0][i], h_yaw=26.0 * lie, h_roll=8.0 * lie, jaw=D_JAW[i] if BOSS else [JAW0, JAW0 + 6, 34, 30, 16, 8, 8, 8][i],
                 bscale=(1 + 0.9 * ks, 1 + ks, 1 + 0.8 * ks), tear=D_TEAR[i], burst=D_BURST[i], deflate=D_DEFL[i],
                 pool=D_POOL[i], fxb=D_FXB[i], bury=D_BURY[i],
                 hr=lerp(lerp(HR0, FLUNG[0], ease(D_FLING[i])), LYING[0], ease(D_LIE[i])),
                 hl=lerp(lerp(HL0, FLUNG[1], ease(D_FLING[i])), LYING[1], ease(D_LIE[i])),
                 elbow=0.25 + 0.5 * ease(D_FLING[i]), feet=feet,
                 flut=(0.006 if i < 6 else 0.0, ph * 2 if i < 6 else 0.0), blink=1 if i >= 3 else 0)
    return C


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


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg)) @ T((0.0, ROOT_Y, 0.0))
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    Bw = Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]))
    de = C["deflate"]                     # the sack empties: thinner front to back, a little wider
    B0 = Bw @ T((0, 0, -Z_WAIST))
    B = Bw @ S4(1.0 + 0.08 * de, 1.0 - 0.40 * de, 1.0 - 0.05 * de) @ T((0, 0, -Z_WAIST))
    lying = min(abs(C["fall"]), 1.0)
    neck = xform(B, NECK + (0, 0, px_up(C["h_up"])))
    H = T(neck) @ R4(B0[:3, :3] @ ypr(C["h_yaw"] + HEAD_YAW[view_deg] * (1.0 - lying), C["h_pitch"] - HUNCH + HEAD_UP, C["h_roll"]))
    J = H @ T(JAW_HINGE) @ R4(rot("x", C["jaw"])) @ T(-JAW_HINGE)
    bl, bs = C["belly"], C["bscale"]
    tiny = S4(1e-3, 1e-3, 1e-3)
    if C["burst"] > 0:
        BELLY = B @ T(HIDE) @ tiny @ T(-BEL_C)
        BURST = B @ T(BUR_C) @ S4(C["burst"], C["burst"] * C["bury"], C["burst"])
    else:
        BELLY = B @ T((bl[0], bl[1], px_up(bl[2]))) @ T(BEL_PIV) @ S4(*bs) @ T(-BEL_PIV)
        BURST = B @ T(HIDE) @ tiny
    M = {"B": B, "P": Pm, "H": H, "J": J, "BELLY": BELLY, "BURST": BURST}
    for k_, c_ in GUR.items():
        g_ = C["gur"][k_]
        M[k_] = BELLY @ T(c_) @ S4(g_, g_, g_)

    # ---- arms
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    hand = {"r": xform(B0, C["hr"]) if C["hr_w"] is None else np.array(C["hr_w"], dtype=float),
            "l": xform(B0, C["hl"]) if C["hl_w"] is None else np.array(C["hl_w"], dtype=float)}
    reach = {}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pl = C["pole_" + n_]
        pole = B0[:3, :3] @ (np.array([sgn * C["elbow"], 0.55, -0.35]) if pl is None else np.array(pl, dtype=float) * (sgn, 1, 1))
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd)
        reach[n_] = Hd
    # ---- legs
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(Pm, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * 0.45, -1.0, 0.15))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

    fall = C["fall"]
    Fa = np.eye(4)
    if fall != 0:            # the whole body goes over, about its heels
        fd = 1.0 if fall > 0 else -1.0
        e_ = ease(min(abs(fall), 1.0))
        ang = 90.0 * e_ + (4.0 if abs(fall) > 1.0 else 0.0)
        piv = np.array([0.0, -0.20 if fd > 0 else 0.16, 0.0]) * SZ
        Fa = (R4(rot("z", C["turn"] * e_)) @ T(piv + (0, fd * 0.30 * SZ * e_, 0)) @ R4(rot("x", fd * ang)) @ T(-piv))
    slump = C["slump"]
    if slump:                # the emptied skin sinks into its own puddle
        Fa = S4(1.0 + 0.14 * slump, 1.0 + 0.14 * slump, 1.0 - 0.52 * slump)
    burc = xform(ROOT @ Fa @ B, BUR_C)                     # the burst belly's place, in the picture's frame
    pc = POOL_C.get(view_deg, burc) if BOSS else xform(ROOT, np.array([0.0, -0.01, 0.0]))
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        sl_ = slice(p["off"], p["off"] + len(p["V"]))
        if n == "pool":
            W[sl_] = (pc[0], pc[1], 0.004) + p["V"] * (POOL_RX, POOL_RY, 0.0)      # at its full size, to seat the body; shrunk below
            continue
        if n.startswith("gob_"):
            W[sl_] = 0.0           # placed below
            continue
        if n == "kilt":
            V = p["V"].copy()
            V[:, 2] = KI_TOP - (KI_TOP - V[:, 2]) * (1.0 - 0.80 * ease(lying))       # lying, the rag is rucked up about his hips
            low = KI_V ** 1.5
            amp, fph = C["flut"]
            front = np.clip(np.cos(KI_A), 0, 1) ** 2
            backw = np.clip(-np.cos(KI_A), 0, 1) ** 2
            V[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * KI_A + fph))
            V[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * KI_A + fph + 0.8) - C["flap"] * front + C["flap"] * backw)
            Vr = xform(Pm, V)
            if lying > 0.5:        # the rag is under him
                Vr = xform(Pm, np.array([0.0, 0.10, Z_HIP]) + (V - (0.0, 0.0, Z_HIP)) * 1e-3)
        else:
            Vr = xform(M[p["m"]], p["V"])
        if fall != 0 or slump:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        W[sl_] = xform(ROOT, Vr)
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    shift = np.zeros(3)
    if fall != 0:            # a body lies where it fell: it is moved whole on to the ground row, never squashed
        lo = float(over[~GOBV].min())
        shift[1] = -lo * ease(min(abs(fall), 1.0)) / math.sin(ELEV)
        shift[0] = C["slide"] * ease(abs(fall))
        W += shift
    ps = max(C["pool"], 1e-3)
    pool_c = np.array([pc[0], pc[1], 0.004]) + shift
    W[POOLV] = pool_c + (W[POOLV] - pool_c) * ps
    if C["pool"] <= 0:
        W[POOLV] = (0.0, 0.0, 0.004) + (W[POOLV] - pool_c) * 1e-3
    O = BURST_O.get(view_deg)
    for i_, g_ in enumerate(GOBS):
        p = PARTS[PN[f"gob_{i_}"]]
        sl_ = slice(p["off"], p["off"] + len(p["V"]))
        t = float(C["fxb"])
        pos = None
        if t > 0 and O is not None:
            d_ = g_["d"] * (0.74, 0.93, 1.0)[int(t) - 1]          # thrown out fast, and slowing
            pos = O + (d_ * math.cos(g_["a"]), d_ * math.sin(g_["a"]) * 1.4, g_["vz"] * t - SZ * 0.085 * t * t)
            if pos[2] < g_["r"] * 0.5:
                pos = None       # it has landed: the pool has it
        W[sl_] = (0.0, 0.0, 0.004) + p["V"] * 1e-3 if pos is None else pos + p["V"] * g_["r"] * (1.7, 1.25, 1.0)[int(t) - 1]
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Fw = ROOT @ Fa
    HB = Fw @ H
    Mw = {k: Fw @ v for k, v in M.items()}

    # ---- effects: points in the world, drawn as small clusters of hard pixels
    fx = []       # (point, colour key, shape)
    if C["fxb"]:
        O = BURST_O.get(view_deg)
        if O is not None:
            t = float(C["fxb"])
            RB = 0.5 * BEL_S[0] * (1.0 + D_SWELL[2])
            NG = 14
            for i in range(NG):    # the spray between the lumps: drops, thrown out and up, falling
                a = 2 * math.pi * (i + 0.6 * hash1(i + 121)) / NG
                d_ = 0.5 * BEL_S[0] * 1.24 * (0.95 + 0.42 * hash1(i + 133)) * (0.70, 0.92, 1.0)[int(t) - 1]
                vz = SZ * (0.10 + 0.14 * hash1(i + 147))
                p = O + (d_ * math.cos(a), d_ * math.sin(a) * 1.3, vz * t - SZ * 0.095 * t * t)
                if p[2] > 0.02 * SZ:
                    fx.append((p, ("pus", "puslt", "gore", "pus")[i % 4], 2))
    if C["dust"]:        # the slam: dust and grit on the ground about the fist and the belly's edge, and pus shaken out of him
        kd = C["dust"]
        c0 = xform(ROOT, np.array([reach["r"][0], reach["r"][1], 0.0]))
        c1 = xform(ROOT, np.array([0.05, -0.62, 0.0]))                      # under the front of the belly
        for cen, n_, r0 in ((c0, 10, 0.17), (c1, 12, 0.24)):
            for i in range(n_):
                if kd == 3 and i % 2:
                    continue
                a = 2 * math.pi * (i + 0.5 * hash1(i + 3 + n_)) / n_
                r = r0 * (0.75 + 0.45 * kd) * (0.9 + 0.3 * hash1(i + 17 + n_))
                z = (0.0, 0.03, 0.07)[kd - 1] * (1 + hash1(i + 29)) if i % 3 == 0 else 0.0
                fx.append((cen + (r * math.cos(a), r * math.sin(a) * 1.2, z), ("dust", "dust", "dim")[kd - 1] if i % 4 else "chip", 3 if kd < 3 and i % 2 else 2))
    drip = None
    if BOSS and C["drip"] is not None and view_deg in DRIP_OF and 3 <= C["drip"] <= 6:
        az0, e1, e0, hw, zig = SPLITS[DRIP_OF[view_deg]]
        aze = az0 + zig * math.sin(7.8)
        st = C["drip"] - 3
        top = xform(Mw["BELLY"], bsurf(aze, -58.0, 1.01))
        if st == 0:
            dp = xform(Mw["BELLY"], bsurf(aze, e0 - WEEP - 9.0, 1.01))
        elif st == 1:
            dp = xform(Mw["BELLY"], bsurf(aze, -50.0, 1.01))
        elif st == 2:
            dp = np.array([top[0], top[1], top[2] * 0.50])
        else:
            dp = np.array([top[0], top[1], 0.02])
        fx.append((dp, "pus", 1))
        fx.append((dp + UPV * (1.0 / S_PX), "puslt" if st < 3 else "pus", 1))
    return dict(view=view_deg, W=W, C=C, HB=HB, M=Mw, burc=burc, fx=fx, reach=reach,
                eyes=[xform(HB, EYE_R)] if BOSS else [xform(HB, EYE_L), xform(HB, EYE_R)],       # the boss: one eye still lit, his right
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                pelvis=xform(ROOT @ Pm, (0.0, 0.0, Z_HIP)))


# ---- the fit: facing south, standing, the top of the figure lands on row TOP_ROW + 1 and its lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    W = pose("idle", 0, 0)["W"][~(POOLV | GOBV)]
    top = (W @ UPV).max()
    bot = (W @ UPV).min()
    own = (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)
    S_PX = float(arg("--scale", own))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()                       # (the pose uses pixel offsets: fit again at the fitted scale)
for _d in TURN:
    AY = -1e5
    BURST_O[_d] = xform(pose("death", 2, _d)["M"]["BELLY"], BEL_C)
    POOL_C[_d] = pose("death", FRAMES - 1, _d)["burc"]
    SLIDE[_d] = 0.0
    _x = pose("death", FRAMES - 1, _d)["W"][~GOBV][:, 0]
    SLIDE[_d] = -float(_x.min() + _x.max()) / 2
    if BOSS:                 # the split that weeps in this view: the one whose lower end faces the camera most
        _P = pose("idle", 0, _d)
        _best = (-9.0, None)
        for _k, (_az0, _e1, _e0, _hw, _zig) in enumerate(SPLITS):
            _aze = _az0 + _zig * math.sin(7.8)
            _n = xform(_P["M"]["BELLY"], bsurf(_aze, _e0 - 8.0, 1.0)) - xform(_P["M"]["BELLY"], BEL_C)
            _dot = float(unitv(_n) @ VIEW)
            if _dot > _best[0]:
                _best = (_dot, _k)
        if _best[0] > 0.30:
            DRIP_OF[_d] = _best[1]
    EYES_ON[_d] = bool(pose("idle", 0, _d)["head_fwd"] @ VIEW > -0.05)
_fit()
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); "
      f"scale {S_PX:.2f} px/unit, origin row {AY:.2f}; weeping split per view {DRIP_OF}")


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def cast(W):
    """World vertices -> per-pixel buffers over the whole cell:
    cov, reg (winning region, -1 none), nrm, dep, pos, shad, grp."""
    bvh = BVHTree.FromPolygons(W.tolist(), TRIS_LIST, all_triangles=True)
    sh_bvh = BVHTree.FromPolygons(W.tolist(), CAST_TRIS_LIST, all_triangles=True)
    scr = project(W)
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
    hitm = idx >= 0
    hi = np.nonzero(hitm)[0]
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / S_PX
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    tri = TRIS[idx[hi]]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    gn = np.cross(P1 - P0, P2 - P0)
    gl = np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    gn = gn / gl
    # smooth vertex normals (area weighted, per part: parts do not share vertices)
    fn_all = np.cross(W[TRIS[:, 1]] - W[TRIS[:, 0]], W[TRIS[:, 2]] - W[TRIS[:, 0]])
    vn = np.zeros((NV_ALL, 3))
    for k in range(3):
        np.add.at(vn, TRIS[:, k], fn_all)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    # barycentric weights
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2
    sn = vn[tri[:, 0]] * b0[:, None] + vn[tri[:, 1]] * b1[:, None] + vn[tri[:, 2]] * b2[:, None]
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-12)
    sn = np.where(TSMOOTH[idx[hi]][:, None], sn, gn)
    backf = (gn @ VIEW) < 0
    sn = np.where(((sn @ VIEW) < 0)[:, None] & ~backf[:, None], sn - 2 * (sn @ VIEW)[:, None] * VIEW * 0.5, sn)
    sn[backf] *= -1
    reg = np.where(backf, TREG_B[idx[hi]], TREG_F[idx[hi]])
    reg = decals(TPART[idx[hi]], REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None], reg)
    # cast shadows of the big forms, towards the key
    gnf = np.where(backf[:, None], -gn, gn)
    so = loc + gnf * 0.006 + KEY * 0.004
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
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
    grp = full(TGROUP[idx[hi]], 0, np.int64)
    gsel = np.where(sel, grp, -1).max(-1)                      # the group of the winning region's samples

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


LINE_GAP = 0.055
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP * (1.0 if BOSS else 0.6))
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    v = v if v > 8 or BOSS else v * 0.6
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _s in ("r", "l"):
    _gap(f"arm_{_s}f", f"hand_{_s}", 9.0)
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.085)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    for _b in ("torso", "belly"):
        _gap(_b, f"arm_{_s}u", 0.035)
        _gap(_b, f"arm_{_s}f", 0.035)
        _gap(_b, f"hand_{_s}", 0.028)
    _gap("belly", f"thigh_{_s}", 0.040)
_gap("torso", "belly", 0.110)                # the belly is a ball in front of him: a line only where it stands well clear
_gap("pelvis", "belly", 0.030, both=False)   # the belly hangs over the rag: the line is its underside
_gap("belly", "pelvis", 0.045, both=False)
_gap("pelvis", "torso", 0.030, both=False)
_gap("torso", "pelvis", 0.045, both=False)
_gap("head", "jaw", 0.016, both=False)       # the far side is the face: the line is the mouth
_gap("jaw", "head", 9.0, both=False)
for _b in ("torso", "belly"):
    _gap(_b, "head", 0.030)
    _gap(_b, "jaw", 0.030)
for _g in GROUPS:                             # a pustule is too small to be ringed in line
    if _g != "pust":
        _gap("pust", _g, 9.0)
_gap("burst", "torso", 0.050)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
SHAPES = {1: ((0, 0),), 2: ((0, 0), (0, 1)), 3: ((0, 0), (1, 0), (0, 1), (1, 1))}


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST)
        # a pixel keeps the region it showed while that region still holds most of the vote
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep, pr, reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)
    # a blotch is a patch, not a speck: one alone goes back to the skin around it
    for lone_, back_ in (("livid", None), ("poolhi", "pool"), ("gore", "pool")):
        bl_ = r == RI[lone_]
        alone = bl_ & (sum(shifted(bl_, dy, dx, False).astype(int) for dy, dx in N4) == 0)
        if back_ is None:
            nbr = np.zeros(r.shape, dtype=np.int64) + RI["flesh"]
            for dy, dx in N4:
                sr = shifted(r, dy, dx, -1)
                nbr = np.where((sr == RI["taut"]), RI["taut"], nbr)
            r = np.where(alone, nbr, r)
        else:
            r = np.where(alone, RI[back_], r)

    # ---- tone: hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r] & CAST_ON, -9.0, v)
    t0, t1, t2 = REG_T0[r], REG_T1[r], REG_T2[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1) + (lit > t2)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        lo = np.choose(pt, [np.full(t0.shape, -99.0), t0, t1, t2])
        hi = np.choose(pt, [t0, t1, t2, np.full(t0.shape, 99.0)])
        keep = same & (lit > lo - T_HYST) & (lit < hi + T_HYST)
        tone = np.where(keep, pt, tone)
    tone = np.where(FLAT[r], 1, tone)
    # tone islands of one pixel join their neighbours
    for _ in range(2):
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

    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rimt = REG_RIM[r]
    rim = solid & (rimt > tone) & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], rimt[rim]]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    line &= (reg != RI["bone"]) & (reg != RI["pus"])       # teeth and boils are too small to give up pixels
    img[line] = C_OUT

    # ---- the eyes: small sick-yellow points deep in the sockets (a rigid pair on one row; the boss has one left).
    # Whether this view shows the face at all was decided once, from the still.
    eyes_px = []
    if EYES_ON.get(P["view"], False) and not C["blink"]:
        pts = project(np.array(P["eyes"]))
        iy = int(math.floor(pts[:, 1].mean()))
        for ex_, _ in pts:
            ix = int(math.floor(ex_))
            for dy, dx in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)):
                x_, y_ = ix + dx, iy + dy
                if 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] == RI["socket"]:
                    if all(abs(x_ - q[0]) > 1 for q in eyes_px):
                        eyes_px.append((x_, y_))
                    break
        for x_, y_ in eyes_px:
            img[y_, x_] = C_EYE

    # ---- the outline over everything; the effects on top (hidden by whatever stands in front of them)
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    fl = np.zeros(solid.shape, dtype=np.int8)
    for pt, col, shp in P["fx"]:
        pt = np.asarray(pt, dtype=float)
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (0 <= ix < CELL and 0 <= iy < CELL):
            continue
        if solid[iy, ix] and (6.0 - pt @ VIEW) > B["dep"][iy, ix] + 0.04:
            continue
        for dx, dy in SHAPES[shp]:
            X, Y = ix + dx, iy + dy
            if 3 <= X < CELL - 3 and 3 <= Y <= BOT_ROW:
                img[Y, X] = C_FX[col]
                fl[Y, X] = 1 + list(FXC).index(col)
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 4.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line), ref


# ---------------------------------------------------------------- image i/o ---
def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)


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


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg), np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


# -------------------------------------------------------------------- render --
cells, refs, bodyrows, bodycols, feetcols, pelvis_x = {}, {}, {}, {}, {}, {}
AY_VIEW = {}
_FEET_G = np.array([g in ("foot_r", "foot_l") for g in GROUPS])
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths
    # from view to view, so the origin row is re-seated per view. Every clip of a view
    # is seated like its still: the planted feet never leave where the still has them.
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    # (it is the FEET that stand on the ground row; anything of the still that would hang below it, the back of
    # the rag seen from behind, is held on that row like everything else)
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            TEAR = P["C"]["tear"]
            bufs[f] = (cast(P["W"]), P)
            pelvis_x[(dname, anim, f)] = float(project(P["pelvis"])[0])
        TEAR = 0.0
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                rows_ = np.nonzero(state["solid"].any(1))[0]
                cols_ = np.nonzero(state["solid"].any(0))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                bodycols[(dname, anim, f)] = (int(cols_.min()) - 1, int(cols_.max()) + 1)
                fc_ = np.nonzero((state["solid"] & _FEET_G[bufs[f][0]["grp"]]).any(0))[0]
                feetcols[(dname, anim, f)] = (int(fc_.min()), int(fc_.max())) if len(fc_) else (-1, -1)
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack ends, on the still: those frames ARE the idle's first
# frame, pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel).
raw_diff = {}
if not QUICK:
    for dname, _ in DIRS:
        if (dname, "idle", 0) in cells:
            for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
                if (dname, anim, f) in cells:
                    raw_diff[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
                    cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                    refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            raw_diff[(dname, "death", 7)] = int((cells[(dname, "death", FRAMES - 1)] != cells[(dname, "death", FRAMES - 2)]).sum())
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
print(f"{TAG} alpha values in the cells: {alphas}")
for d_, _ in DIRS:
    if (d_, "idle", 0) not in cells:
        continue
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    bl_, br_ = bodycols[(d_, "idle", 0)]
    print(f"{TAG} {d_:>2} still: rows {bt_}..{bb_} = {bb_ - bt_ + 1} px, cols {bl_}..{br_} = {br_ - bl_ + 1} px")
for dname, _ in DIRS:
    if (dname, "attack", 3) not in cells:
        continue
    print(f"[attack] {dname:>2}: feet cols (frame: left..right) " + " ".join(f"{f}:{feetcols[(dname, 'attack', f)][0]}..{feetcols[(dname, 'attack', f)][1]}" for f in range(FRAMES))
          + "; pelvis x, px from the centre line: " + " ".join(f"{pelvis_x[(dname, 'attack', f)] - AX:+.1f}" for f in range(FRAMES)))
for dname, _ in DIRS:
    if QUICK or (dname, "idle", 0) not in cells:
        continue
    print(f"[pop] {dname:>2}: pixels that differed from the still before they were made the still itself -- "
          + ", ".join(f"{a} {f}: {n}" for (d, a, f), n in raw_diff.items() if d == dname))
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = int(min(xs.min(), ys.min(), CELL - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
if "--margins" in ARGV:
    for dname, _ in DIRS:
        for anim in ANIMS:
            if (dname, anim, 0) in cells:
                ms = []
                for f in range(FRAMES):
                    ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                    ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
                print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
ZOOM = 3 if BOSS else 4
# one crop for every sheet: everything any cell of this run draws, and a little air
_any = np.zeros((CELL, CELL), dtype=bool)
for im in cells.values():
    _any |= im >= 0
_ys, _xs = np.nonzero(_any)
CR0, CR1 = max(0, int(_ys.min()) - 3), min(CELL, BOT_ROW + 4)
CC0, CC1 = max(0, int(_xs.min()) - 3), min(CELL, int(_xs.max()) + 4)


def crop(c):
    return c[CR0:CR1, CC0:CC1]


def ground(b_, bg):
    """One dotted ground line on a band of cells."""
    gl = BOT_ROW + 1 - CR0
    free_ = (b_[..., :3] == np.array(hex_rgb(bg), np.uint8)).all(-1)
    b_[gl, free_[gl], :3] = (90, 90, 100) if bg == BG_DARK else (140, 118, 82)
    return b_


def cellimg(key, bg):
    return crop(flat(to_rgba(cells[key]), bg))


for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: the eight frames, enlarged, on dark, the ground row marked
        fr = [ground(cellimg((dname, a, f), BG_DARK), BG_DARK) for f in range(FRAMES)]
        if BOSS:
            sheet = np.concatenate([np.concatenate(fr[:4], 1), np.concatenate(fr[4:], 1)], 0)
        else:
            sheet = np.concatenate(fr, 1)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), big(sheet, ZOOM))

have = lambda d: (d, "idle", 0) in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
for a in done_anims:       # every view of a clip at the size the game shows it: a row per direction
    rows_ = [np.concatenate([cellimg((d, a, f), BG_DARK) for f in range(FRAMES)], 1) for d in COMPASS if have(d)]
    save_rgba(os.path.join(VIEWS, f"all_1x_{a}.png"), np.concatenate(rows_, 0))
if all(have(d) for d in COMPASS):
    # eight.png: every still, in compass order, on dark and on sand, one ground line each
    bands = []
    for bg in (BG_DARK, BG_SAND):
        if BOSS:
            for half in (COMPASS[:4], COMPASS[4:]):
                bands.append(big(ground(np.concatenate([cellimg((d, "idle", 0), bg) for d in half], 1), bg), ZOOM))
        else:
            bands.append(big(ground(np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1), bg), ZOOM))
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se") and have("ne"):
    # compare.png: there is no pixel sprite of this unit to compare with (the game draws it by hand): the new one
    # alone, se and ne, 4x, on dark and on sand
    bands = [big(ground(np.concatenate([cellimg((d, "idle", 0), bg) for d in ("se", "ne")], 1), bg), 4) for bg in (BG_DARK, BG_SAND)]
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 1) if BOSS else np.concatenate(bands, 0))
if have("se"):
    # lineup.png: the se still beside the game's Outlaw, Skeleton and Ogre (their se stills, read only), feet on
    # one line, 3x, hard pixels, on #3a3a40. The Bloater's also shows the Bloatling (read from its own out folder).
    def _load(p_):
        return load_rgba(p_) if os.path.exists(p_) else None

    line_ = [(n_, _load(os.path.join(PIX, "blender", f"{n_}_se.png"))) for n_ in ("outlaw", "skeleton", "ogre")]
    line_.append((UNIT, to_rgba(cells[("se", "idle", 0)])))
    if BOSS:
        line_.append(("bloatling", _load(os.path.join(HERE, "out", "bloatling", "bloatling_se.png"))))
    line_ = [(n_, im_) for n_, im_ in line_ if im_ is not None]
    print(f"{TAG} lineup:", ", ".join(n_ for n_, _ in line_))
    Hh = max(im_.shape[0] for _, im_ in line_) - 4
    tiles = []
    for n_, im_ in line_:
        ys, xs = np.nonzero(im_[..., 3] > 0)
        c0, c1 = max(0, int(xs.min()) - 5), min(im_.shape[1], int(xs.max()) + 6)
        tile = np.zeros((Hh, c1 - c0, 4), np.uint8)
        gy = im_.shape[0] - 8                       # this sprite's ground row (cell - 8)
        top = max(0, gy + 4 - Hh)
        src = im_[top:gy + 4, c0:c1]
        tile[Hh - src.shape[0]:] = src
        tiles.append(tile)
    strip = flat(np.concatenate(tiles, 1), BG_DARK)
    save_rgba(os.path.join(OUT, "lineup.png"), big(strip, 3))
if "death" in done_anims and all(have(d) for d in COMPASS):
    bands = []
    for bg in (BG_DARK, BG_SAND):
        if BOSS:
            for half in (COMPASS[:4], COMPASS[4:]):
                bands.append(big(ground(np.concatenate([cellimg((d, "death", FRAMES - 1), bg) for d in half], 1), bg), 2))
        else:
            bands.append(big(ground(np.concatenate([cellimg((d, "death", FRAMES - 1), bg) for d in COMPASS], 1), bg), ZOOM))
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", f"--scale={2 if BOSS else 3}",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
