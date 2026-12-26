"""Abomination -- the boss of The Bonefields: a towering patchwork of corpses sewn together.

Started as a copy of ../bloater/bloater.py (the first dungeon's boss; the pipeline is its own:
procedural parts -> posed per frame -> ray-cast at KxK into square cells -> hard tone steps, overlap
lines, one outline). The geometry helpers, the ray caster, the 2D helpers and the image i/o are the
bloater's code unchanged; the figure, the palette, the poses, the effects and the death are new.
Nothing here reads or writes ../bloater.

WHO IT IS
  Not a second Bloater (a round gas-filled belly on stubby legs). This one is TALL and top-heavy:
  a wedge of a torso with a hump over the right shoulder, hunched forward over long legs that do not
  match (the left thick and grey-green, the right thinner, livid, in a leg iron). Its RIGHT arm is
  huge and long, another corpse's, pale, sewn on with its whole shoulder (a stapled seam from the neck
  to the armpit); the fist hangs to its shin, a shackle and a length of broken chain on the wrist.
  Its LEFT arm is a man's arm, tan, wrapped in rags, ending in an iron cap and a butcher's hook.
  A sagging belly panel of two tan hides is stitched on in front, split low on its right where a rope of
  gut pushes out; the left of its chest is open to the ribs. Two heads: a small one, set left of
  centre and tilted, with one violet eye still lit (the Bonefields' grave magic), a slack jaw and a pale scalp sewn on; and
  a smaller dead one sewn on to the left shoulder, lolling. Down its back: the knobs of a spine, a
  seam, a meat hook sunk in the left shoulder blade with a chain hanging from it. A rotten leather
  apron about the hips. Cell 160 px, foot anchor (80, 152).

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle    heaving breath (the chest rises and swells), the dead head lolls over and back, the chain
          stirs, a drop of rot lets go of the gut and falls.
  walk    a heavy uneven lurch: it heaves itself up over the good left leg and stamps it down, then
          drops on to the bad right leg, which it drags; the big arm swings a beat behind.
  attack  an overhand smash with the big RIGHT arm: 1-2 it twists away and the fist goes up above
          and behind its head; 3 it unwinds and drops, the fist hits the ground in front of its feet,
          dust; 4 held; 5-6 it heaves itself up; 7 the still. The feet never move.
  death   it comes apart at the seams: 1 struck, the seams gape; 2-3 the big arm and the dead head
          let go and drop, the legs give; 4-5 everything comes down in a heap in a spreading pool;
          6-7 the heap, still. The corpse is frame 7.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/abomination/abomination.py --
    [--quick | --dirs se,ne | --anims attack | --ss 3 | --height N | --no-gif | --margins]
Writes abomination/out: the 48 game files and the review sheets (compare.png, eight.png, lineup.png,
corpses.png, all.gif, _views/). Nothing is copied into the game. check.cjs (node) is an independent
check of the files.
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
UNIT = "abomination"
BOSS = True
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = 160                           # a boss: a 160 px square cell, anchor (cell / 2, cell - 8)
FRAMES = 8
AX = CELL / 2.0                      # the figure's centre line
BOT_ROW = CELL - 8                   # the feet
HEIGHT = int(arg("--height", 106))   # px, outline to outline, standing, facing south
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
# Every colour is named here; nothing else can reach a cell. units.ts: colour #6f7a58 (grey-green
# stitched flesh), accent #b7c48a. Four corpses' worth of skin, so that the patches read as patches.
OUTLINE = "1c2018"
F1, F2, F3, F4 = "3a4431", "566048", "6f7a58", "929c72"     # grey-green: the trunk, the big head, the left leg
P1, P2, P3, P4 = "48524f", "6c7a76", "94a295", "bdc8b2"     # pale, drowned: the big arm and its shoulder
H1, H2c, H3 = "4a3b2b", "6e593d", "947b53"                  # tan hide: the belly panel, the small arm, the dead head
L1, L2, L3 = "3b2f3f", "5a4a5c", "776a72"                   # livid: the right leg, blood pooled under the skin
RAMPS = {  # shadow, base, light, highlight
    "flesh":  (F1, F2, F3, F4),
    "pale":   (P1, P2, P3, P4),
    "scalp":  (P1, P2, P3, P3),
    "hide":   (H1, H2c, H3, H3),
    "livid":  (L1, L2, L3, L3),
    "wound":  ("2b1216", "5c2020", "8c3a2c", "8c3a2c"),  # raw meat
    "gash":   ("2b1216", "2b1216", "2b1216", "2b1216"),  # the deep of a split
    "bone":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4"),
    "iron":   ("24262e", "4d525e", "868c98", "868c98"),
    "link":   ("24262e", "24262e", "4d525e", "4d525e"),  # the dark links of a chain
    "stitch": ("17141f", "17141f", "17141f", "17141f"),  # black thread
    "staple": ("868c98", "868c98", "868c98", "868c98"),
    "rot":    (F3, "b7c48a", "b7c48a", "b7c48a"),
    "crease": (OUTLINE, F1, F1, F1),
    "sole":   (F1, F2, F2, F2),
    "cloth":  ("2e2620", "4b3f33", "6b5c48", "6b5c48"),  # a rotten leather apron; rags
    "hem":    ("2e2620", "2e2620", "4b3f33", "4b3f33"),
    "inside": ("2e2620", "2e2620", "2e2620", "2e2620"),
    "socket": ("17141f", "17141f", "17141f", "17141f"),
    "pool":   (L1, L1, L1, L1),
    "poolhi": (L2, L2, L2, L2),
    "pooldk": ("2b1216", "2b1216", "2b1216", "2b1216"),
    "gore":   ("5c2020", "5c2020", "5c2020", "5c2020"),
}
FXC = {"rot": "b7c48a", "rotdk": F3, "gore": "5c2020", "dust": "ded4b4", "dim": "a89e7f", "chip": "6f6a55"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FXC.items()}
C_EYE = ci("a78bfa")                 # the Bonefields' violet (the Skeleton's and the Necromancer's eyes)

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("flesh",   "flesh",  1.0,  0.20, 0.72, 0.955, 2, True),
    ("pale",    "pale",   1.0,  0.18, 0.68, 0.945, 2, True),
    ("hide",    "hide",   1.0,  0.20, 0.74, 9.0, 2, True),
    ("scalp",   "scalp",  1.0,  0.18, 0.68, 9.0, 2, True),
    ("lskin",   "livid",  1.0,  0.20, 0.74, 9.0, 2, True),      # livid skin (the right leg)
    ("livid",   "livid",  1.0,  0.24, 0.80, 9.0, -1, True),     # a blotch
    ("wound",   "wound",  1.3,  0.05, 0.62, 9.0, -1, False),
    ("gash",    "gash",   1.3, 0, 9, 9, -1, False),
    ("raw",     "wound",  1.0,  0.30, 0.86, 9.0, -1, False),
    ("rot",     "rot",    1.6, -0.10, 0.55, 9.0, -1, False),
    ("crease",  "crease", 1.2,  0.10, 9.0, 9.0, -1, True),
    ("sole",    "sole",   1.0,  0.0, 9.0, 9.0, -1, False),
    ("nail",    "bone",   1.7, -0.10, 0.45, 9.0, -1, False),
    ("bone",    "bone",   1.8, -0.10, 0.45, 9.0, -1, False),
    ("iron",    "iron",   1.5, -0.05, 0.60, 9.0, -1, False),
    ("link",    "link",   1.5, -0.05, 0.60, 9.0, -1, False),
    ("stitch",  "stitch", 1.7, 0, 9, 9, -1, False),
    ("staple",  "staple", 2.0, 0, 9, 9, -1, False),
    ("cloth",   "cloth",  1.0, -0.05, 0.66, 9.0, -1, True),
    ("hem",     "hem",    1.0, -0.05, 0.80, 9.0, -1, True),
    ("inside",  "inside", 0.8, 0, 9, 9, -1, False),
    ("socket",  "socket", 1.4, 0, 9, 9, -1, False),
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
FLAT = np.array([r[1] in ("socket", "inside", "poolhi", "pooldk", "gore", "pool", "gash", "stitch", "staple") for r in REGIONS])
SKIN = np.array([r[0] in ("flesh", "pale", "hide", "lskin") for r in REGIONS])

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
GROUPS = ["", "pelvis", "torso", "head", "jaw", "head2", "jaw2",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "gear", "guts", "pool"]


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


# --- proportions (+X is ITS LEFT, -Y is forward, Z is up; the big arm is on -X).
# Tall and top-heavy: long legs that do not match, a wedge of a torso hunched forward, a hump over the
# right shoulder, a huge right arm whose fist hangs to the shin, a man's arm on the left.
DZ = 0.060                                # the trunk is built with its waist at 0.62 and carried this much higher (longer legs)
Z_HIP, Z_WAIST, Z_WAIST_R = 0.50 + DZ, 0.62 + DZ, 0.62
HUNCH = float(arg("--hunch", 13.0))        # degrees the torso leans forward at rest
HEAD_UP = float(arg("--head-up", -5.0))   # the face is lifted a little to look out from under the hump
NECK = np.array([0.080, -0.120, 1.160])   # the big head: left of centre
HS = float(arg("--hs", 1.02))
H_ROLL0 = -7.0                            # ... and tilted
JAW0 = 25.0                               # its jaw hangs slack
NECK2 = np.array([0.335, -0.060, 1.110])  # the dead head, sewn on to the left shoulder
HS2 = 0.86
H2_REST = (16.0, -14.0, 30.0)             # yaw, pitch, roll: it hangs back and outward, face to the sky
JAW2_0 = 32.0
SHO_R = np.array([-0.455, 0.010, 1.075])
SHO_L = np.array([0.400, 0.020, 1.010])
HIP_L, HIP_R = np.array([0.170, 0.0, Z_HIP]), np.array([-0.165, 0.0, Z_HIP])
UA_R, FA_R, FIST_R, R_R = 0.400, 0.360, 0.125, 0.118      # the big arm
UA_L, FA_L, TIP_L, R_L = 0.270, 0.220, 0.050, 0.072       # the small one (TIP: the iron cap the hook is set in)
TH, SH = 0.280, 0.255
R_LEG = {"l": 0.122, "r": 0.098}
FOOT = (0.190, 0.300, 0.105)
FSC = {"l": 1.0, "r": 0.90}
FEET0 = ((0.200, -0.185, 0.0, 14.0, 0.0), (-0.210, 0.065, 0.0, -20.0, 0.0))     # left (+X, forward), right
HR0 = np.array([-0.600, -0.100, 0.275])   # the big fist at rest, torso space
HL0 = np.array([0.500, -0.150, 0.560])    # the hook's cap at rest
TORSO = [(0.500, 0.130, 0.110, 0.0, -0.020), (0.545, 0.225, 0.180, 0.0, -0.008), (0.600, 0.265, 0.215, 0.0, 0.005), (0.720, 0.305, 0.235, -0.010, 0.000),
         (0.860, 0.365, 0.262, -0.020, 0.000), (0.990, 0.415, 0.280, -0.030, 0.008), (1.090, 0.400, 0.262, -0.030, 0.018),
         (1.160, 0.290, 0.205, -0.020, 0.028), (1.205, 0.130, 0.110, 0.000, 0.030)]
CHEST_C = np.array([0.0, 0.0, 0.95])      # the chest swells about here
PA_C, PA_S = np.array([0.015, -0.165, 0.725]), np.array([0.50, 0.44, 0.37])      # the belly panel
GUT_AZ, GUT_EL = -40.0, -31.0             # where it has split and the gut pushes out
ROOT_Y = 0.060                            # it is drawn this far back: its feet, not its hips, stand on the anchor
SZ = 1.0
ANKLE = np.array([0.0, 0.14 * FOOT[1], 0.64 * FOOT[2]])
CH_L = 0.240                              # the broken chain on the wrist
POOL_RX, POOL_RY = 0.66, 0.74
_TZ = np.array([s[0] for s in TORSO]); _TRX = np.array([s[1] for s in TORSO]); _TRY = np.array([s[2] for s in TORSO])
_TCX = np.array([s[3] for s in TORSO]); _TCY = np.array([s[4] for s in TORSO])


def torso_q(x, y, z):
    """< 1 inside the trunk's own surface, > 1 outside it (rest space)."""
    rx, ry = np.interp(z, _TZ, _TRX), np.interp(z, _TZ, _TRY)
    return (np.abs(x - np.interp(z, _TZ, _TCX)) / rx) ** 2.3 + (np.abs(y - np.interp(z, _TZ, _TCY)) / ry) ** 2.3


def psurf(az, el, k=1.0):
    """A point on (k = 1) the belly panel: az from its front (+ = its left), el up."""
    a, e = math.radians(az), math.radians(el)
    return PA_C + k * 0.5 * PA_S * np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])


TORSO_N = ("torso", "hump", "hump2", "pec_l", "pec_r", "backroll", "blade_l", "blade_r") + tuple(f"vert_{k}" for k in range(6))
part("torso", tube([tuple(s) + (2.3,) for s in TORSO], seg=32), "flesh", group="torso", m="B")
part("hump", superellipsoid(0.50, 0.38, 0.30, c=(-0.170, 0.115, 1.150)), "flesh", group="torso", m="B")
part("hump2", superellipsoid(0.30, 0.26, 0.20, c=(0.110, 0.130, 1.135)), "flesh", group="torso", m="B", caster=False)
part("pec_r", superellipsoid(0.34, 0.20, 0.22, c=(-0.220, -0.185, 1.000)), "flesh", group="torso", m="B", caster=False)
part("pec_l", superellipsoid(0.28, 0.16, 0.16, c=(0.190, -0.175, 1.045)), "flesh", group="torso", m="B", caster=False)
part("backroll", superellipsoid(0.54, 0.18, 0.14, c=(0.0, 0.205, 0.690)), "flesh", group="torso", m="B", caster=False)
for _s, _n in ((1, "l"), (-1, "r")):                                                                              # shoulder blades
    part(f"blade_{_n}", superellipsoid(0.24, 0.10, 0.26, c=(_s * 0.200 - 0.02, 0.250, 0.990)), "flesh", group="torso", m="B", caster=False)
for _k, (_z, _y) in enumerate(((0.740, 0.238), (0.810, 0.256), (0.880, 0.270), (0.950, 0.282), (1.020, 0.290), (1.085, 0.288))):   # the knobs of its spine
    part(f"vert_{_k}", superellipsoid(0.066, 0.056, 0.052, U=8, V=6, c=(-0.015, _y, _z)), "flesh", group="torso", m="B", caster=False)
part("paunch", superellipsoid(PA_S[0], PA_S[1], PA_S[2], 0.95, 0.95, U=32, V=16, c=tuple(PA_C)), "hide", group="torso", m="B")
part("hips", superellipsoid(0.54, 0.42, 0.26, c=(0.0, 0.010, Z_HIP)), "flesh", group="pelvis", m="P")
# the shoulders: the big arm's is a mass of its own (it goes with the arm when the seam lets go)
part("sho_r", superellipsoid(0.35, 0.35, 0.31, c=tuple(SHO_R + (0.030, 0.0, 0.0))), "pale", group="arm_ru", m="sho_r")
part("sho_l", superellipsoid(0.24, 0.24, 0.22, c=tuple(SHO_L + (-0.020, 0.0, 0.0))), "hide", group="arm_lu", m="B", caster=False)
part("stump_r", superellipsoid(0.17, 0.30, 0.28, c=tuple(SHO_R + (0.090, 0.0, 0.0))), "raw", group="guts", m="SR", caster=False)   # what the arm leaves
part("stump_b", sweep([tuple(SHO_R + _v) for _v in ((0.040, 0.030, -0.050), (-0.010, 0.000, 0.020), (-0.035, -0.050, 0.110), (-0.030, -0.080, 0.150))],
                      lambda t: 0.036 - 0.026 * t, seg=8), "bone", group="guts", m="SR", caster=False)
# the gut: a knot of it pushed out through the split in the belly panel
_g0 = psurf(GUT_AZ, GUT_EL, 0.97)


def split_el(az):
    """The line of the split: how low it runs, across the panel."""
    return GUT_EL + 0.16 * (az - GUT_AZ)


for _k, (_a, _dz, _s, _r) in enumerate(((-68, 0.000, 0.066, "raw"), (-56, -0.022, 0.082, "livid"), (-43, -0.010, 0.094, "raw"), (-40, -0.066, 0.078, "raw"),
                                        (-28, -0.030, 0.082, "livid"), (-16, -0.006, 0.068, "raw"))):
    part(f"gut_{_k}", superellipsoid(_s * 1.15, _s, _s, U=10, V=6, c=tuple(psurf(_a, split_el(_a), 0.98) + (0.0, 0.0, _dz))), _r, group="guts", m="B", caster=False)
GUT_DRIP = psurf(-40, split_el(-40), 0.98) + np.array([0.0, -0.030, -0.110])

# ---- gear: a meat hook sunk in the left shoulder blade, a chain hanging from it down the back
part("bhook", sweep([(0.200, 0.235, 0.985), (0.200, 0.300, 0.990), (0.200, 0.345, 0.960), (0.200, 0.350, 0.900)],
                    lambda t: 0.024, seg=8, up=(1, 0, 0)), "iron", group="gear", m="B", caster=False)
part("bchain", tube([(0.910, 0.021, 0.021, 0.200, 0.350), (0.560, 0.021, 0.021, 0.205, 0.345)], seg=8, sub=1), "iron", group="gear", m="B", caster=False)

# ---- a rotten leather apron about the hips
KI_NU, KI_NV = 72, 8
KI_TOP = 0.600 + DZ


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    front = max(0.0, 1.0 - (abs(d) / 44.0) ** 4)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 40.0) ** 4)
    z = 0.445 + DZ - 0.200 * front - 0.070 * back + 0.020 * hash1(int((d + 180) / 9))
    for c, w, dep in ((-14, 7, 0.050), (10, 6, 0.040), (26, 5, 0.030), (172, 8, 0.05), (-165, 7, 0.04), (-150, 6, 0.03), (150, 6, 0.03),
                      (70, 6, 0.03), (-80, 6, 0.03)):
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, min(0.465 + DZ, z + dep * max(0.0, 1.0 - dd / w)))
    return z


HEM_TAB = np.array([hem_z(math.radians(d_)) for d_ in range(360)])


def kilt_fn(u, v):
    a = 2 * math.pi * u
    z = KI_TOP - (KI_TOP - hem_z(a)) * v
    rx = 0.282 + 0.030 * v ** 0.8
    ry = 0.226 + 0.052 * v ** 0.8
    fold = 1.0 + 0.035 * v * math.cos(6 * a + 0.6)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


part("kilt", band(kilt_fn, KI_NU, KI_NV), "cloth", "inside", group="pelvis", center=axis_center, m="P")
KI_A = np.array([2 * math.pi * (i / KI_NU) for _ in range(KI_NV + 1) for i in range(KI_NU)])
KI_V = np.array([j / KI_NV for j in range(KI_NV + 1) for _ in range(KI_NU)])


# ---- the heads (origin = the neck pivot): small skulls of heads; no nose; each jaw has its own hinge
def build_head(pre, hs, mh, mj, gh, gj, skin, sockets):
    def hp(name, geo, front, group=gh, m=mh, **kw):
        return part(pre + name, moved(geo, M=np.eye(3) * hs), front, group=group, m=m, **kw)

    hp("cranium", superellipsoid(0.208, 0.225, 0.196, 1.0, 1.0, c=(0.0, -0.030, 0.100)), skin)
    hp("brow", superellipsoid(0.186, 0.066, 0.036, 0.8, 0.9, U=16, V=8, c=(0.0, -0.112, 0.121)), skin, caster=False)
    for s_, n_ in ((1, "l"), (-1, "r")):
        if n_ in sockets:
            hp(f"socket_{n_}", superellipsoid(0.062, 0.044, 0.050, 0.6, 0.6, U=10, V=6, c=(s_ * 0.052, -0.126, 0.086)), "socket", caster=False)
    # the upper jaw: the mouth is the gap between it and the lower jaw as that hangs
    hp("maxilla", superellipsoid(0.186, 0.120, 0.064, 0.6, 0.7, U=14, V=6, c=(0.0, -0.112, 0.034)), skin, caster=False)
    hp("jaw", superellipsoid(0.216, 0.200, 0.120, 0.7, 0.85, U=18, V=8, c=(0.0, -0.075, -0.010)), skin, group=gj, m=mj)
    hp("stump", superellipsoid(0.150, 0.150, 0.110, U=10, V=6, c=(0.0, 0.020, -0.035)), "raw", group="guts", m=mh + "S", caster=False)


build_head("", HS, "H", "J", "head", "jaw", "flesh", ("r",))            # one eye left, its right; the other lid is sewn shut
build_head("h2_", HS2, "H2", "J2", "head2", "jaw2", "hide", ("l", "r"))
JAW_HINGE = np.array([0.0, 0.020, 0.030])
EYE_R = np.array([-0.052, -0.150, 0.086]) * HS

# ---- arms (built hanging down -Z from the joint)
def arm_geo(UA, FA, r, fore):
    ua = tube([(0.050, r * 0.50, r * 0.50), (0.0, r * 1.02, r * 1.04), (-0.35 * UA, r * 1.06, r * 1.08),
               (-0.70 * UA, r * 0.94, r * 0.96), (-UA, r * 0.84, r * 0.86), (-UA - 0.030, r * 0.58, r * 0.60)], seg=16)
    f = r * fore
    fa = tube([(0.030, f * 0.60, f * 0.62), (0.0, f * 0.86, f * 0.88), (-0.30 * FA, f * 1.00, f * 1.04),
               (-0.65 * FA, f * 0.88, f * 0.92), (-FA, f * 0.70, f * 0.72)], seg=16)
    return ua, fa


_ua, _fa = arm_geo(UA_R, FA_R, R_R, 1.16)
part("ua_r", _ua, "pale", group="arm_ru", caster=False)
part("fa_r", _fa, "pale", group="arm_rf", caster=False)
part("fist_r", merge(superellipsoid(0.270, 0.300, 0.270, 0.7, 0.7, U=14, V=8, c=(0.0, 0.0, -FA_R - FIST_R)),
                     superellipsoid(0.235, 0.130, 0.120, 0.6, 0.6, U=10, V=6, c=(0.0, -0.090, -FA_R - FIST_R - 0.065))),
     "pale", group="hand_r", caster=False, m="fa_r")
part("shackle", tube([(-0.70 * FA_R, 0.128, 0.132), (-0.90 * FA_R, 0.118, 0.122)], seg=16, sub=1), "iron", group="arm_rf", caster=False, m="fa_r")
part("chain", tube([(0.0, 0.021, 0.021), (-CH_L, 0.021, 0.021)], seg=8, sub=1), "iron", group="gear", caster=False, m="CHAIN")
_ua, _fa = arm_geo(UA_L, FA_L, R_L, 1.0)
part("ua_l", _ua, "hide", group="arm_lu", caster=False)
part("fa_l", _fa, "hide", group="arm_lf", caster=False)
part("cap_l", tube([(-FA_L + 0.035, 0.060, 0.062), (-FA_L - TIP_L, 0.056, 0.058)], seg=12, sub=1), "iron", group="hand_l", caster=False, m="fa_l")
part("hook_l", sweep([(0, 0.0, -FA_L - 0.030), (0, 0.012, -FA_L - 0.110), (0, -0.016, -FA_L - 0.170), (0, -0.072, -FA_L - 0.196),
                      (0, -0.124, -FA_L - 0.166), (0, -0.142, -FA_L - 0.105)], lambda t: 0.026 - 0.016 * t, seg=8, up=(1, 0, 0)),
     "iron", group="hand_l", caster=False, m="fa_l")

# ---- legs: they do not match. Broad bare feet with three toes and cracked nails
for _n in ("r", "l"):
    _R, _k = R_LEG[_n], FSC[_n]
    _th = tube([(0.030, _R * 0.72, _R * 0.72), (0.0, _R, _R * 1.03), (-0.45 * TH, _R * 0.96, _R * 0.99), (-TH, _R * 0.78, _R * 0.82)], seg=16)
    _sh = tube([(0.025, _R * 0.68, _R * 0.72), (-0.20 * SH, _R * 0.88, _R * 0.92), (-0.55 * SH, _R * 0.78, _R * 0.82),
                (-SH, _R * 0.64, _R * 0.68)], seg=16)
    _foot = merge(superellipsoid(FOOT[0] * _k, FOOT[1] * _k, FOOT[2], 0.75, 0.85, U=12, V=6, c=(0.0, -0.12 * FOOT[1] * _k, 0.5 * FOOT[2])),
                  *[superellipsoid(0.36 * FOOT[0] * _k, 0.34 * FOOT[1] * _k, 0.61 * FOOT[2], 0.8, 0.8, U=8, V=6,
                                   c=(_x * _k, (-0.66 * FOOT[1] + 0.23 * abs(_x)) * _k, 0.316 * FOOT[2]))
                    for _x in (-0.33 * FOOT[0], 0.0, 0.33 * FOOT[0])])
    _skin = "flesh" if _n == "l" else "lskin"
    part(f"th_{_n}", _th, _skin, group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, _skin, group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _foot, _skin, group=f"foot_{_n}", caster=False)
part("legiron", tube([(-0.50 * SH, R_LEG["r"] * 0.96, R_LEG["r"] * 1.00), (-0.74 * SH, R_LEG["r"] * 0.88, R_LEG["r"] * 0.92)], seg=12, sub=1),
     "iron", group="shin_r", caster=False, m="sh_r")

# ---- the pool it leaves: a fan on the ground, built in the picture's own frame (x across, y into the
# picture); rest z = 0 at the middle, 1 at the rim (the paint reads it); posed flat on the ground
_PN = 64
_pv = [(0.0, 0.0, 0.0)]
for _i in range(_PN):
    _a = 2 * math.pi * _i / _PN
    _rr = 1.0 + 0.10 * math.sin(3 * _a + 1.0) + 0.06 * math.sin(5 * _a + 0.5) + 0.035 * math.sin(9 * _a + 2.0)
    _pv.append((_rr * math.cos(_a), _rr * math.sin(_a), 1.0))
part("pool", (_pv, [(0, 1 + _i, 1 + (_i + 1) % _PN) for _i in range(_PN)]), "pool", group="pool", center=None, m="POOL",
     caster=False, smooth=False)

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
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith("foot_")) for p in PARTS])
TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)
TP_SEED = np.array([hash1(7 + 3 * i) * 40.0 for i in range(len(PARTS))])       # so that no two limbs wear the same blotches
TP_TORSO = np.array([n in TORSO_N for n in TP_NAME])
PLAIN = ("jaw", "brow", "cranium", "maxilla", "h2_jaw", "h2_brow", "h2_cranium", "h2_maxilla", "fist_r", "foot_r", "foot_l")
# the middle of everything that hangs on one matrix (rest space): what it turns about as it falls
CEN = {}
for _m in sorted({p["m"] for p in PARTS}):
    CEN[_m] = np.concatenate([p["V"] for p in PARTS if p["m"] == _m]).mean(0)

BLOTCH_CELL, BLOTCH_AT = float(arg("--blotch-cell", 0.15)), float(arg("--blotch", 0.72))
ARM_OFF = False     # whether the big arm has let go (likewise)
TEAR = 0.0          # how far the seams have gaped (the death sets it, frame by frame)
STW = 0.0075        # half the width of a seam's thread (model units)


def seam(reg, mask, d, s, tick=0.027, per=0.056, tw=0.0105, staples=0, gape=0.0):
    """A stitched seam: mask = where it may be drawn; d = the distance to its line; s = the position along it."""
    d = np.abs(d)
    if gape > 0:        # it has torn open: raw meat, and the deep of it down the middle
        reg[mask & (d < STW + 0.034 * gape)] = RI["wound"]
        reg[mask & (d < STW + 0.014 * gape)] = RI["gash"]
        return
    k = np.floor(s / per)
    tk = mask & (d < tick) & (np.abs(s - (k + 0.5) * per) < tw)
    reg[mask & (d < STW)] = RI["stitch"]
    if staples:
        st = (k % staples) == 0
        reg[tk & st] = RI["staple"]
        reg[tk & ~st] = RI["stitch"]
    else:
        reg[tk] = RI["stitch"]


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_ARR[pidx]
    torso = TP_TORSO[pidx]
    az = np.degrees(np.arctan2(x, -y))
    # ---- the big arm came with its shoulder and a slab of chest and back: pale, inside a seam from the neck to the armpit
    g = (x - (-0.105 - (1.18 - z) * 0.93)) / 1.366
    slab = torso & (z > 0.84)
    reg[slab & (g < 0)] = RI["pale"]
    # ---- livid blotches, everywhere but the faces, the fist and the feet (the trunk's parts share one field)
    seed = np.where(torso | (names == "paunch"), 0.0, TP_SEED[pidx])
    nz = noise3(rest + seed[:, None], BLOTCH_CELL)
    reg[SKIN[reg] & (reg != RI["lskin"]) & ~np.isin(names, PLAIN) & (nz > BLOTCH_AT)] = RI["livid"]
    seam(reg, slab & (z < 1.23), g, z * 1.366, staples=2, gape=TEAR)
    if ARM_OFF:         # what the arm leaves behind: ragged meat over the whole end of the shoulder
        rag = noise3(rest + 5.7, 0.070)
        far = np.sqrt(((rest - (SHO_R + (0.03, 0.0, 0.0))) ** 2).sum(1))
        end_ = (torso & (far < 0.200 + 0.110 * (rag - 0.5))) | (names == "stump_r")
        reg[end_] = RI["raw"]
        reg[end_ & (noise3(rest * (1.0, 1.0, 2.2) + 1.3, 0.075) > 0.60)] = RI["gash"]
    # ---- the autopsy cut: from the left shoulder to the breastbone, and down to the belly panel
    fr = torso & (y < 0.02)
    seam(reg, fr & (z > 0.945) & (z < 1.13) & (x > 0), (x - (z - 0.94) * 1.45) / 1.76, z * 1.76, gape=0.6 * TEAR)
    seam(reg, fr & (z > 0.80) & (z <= 0.95) & (np.abs(x) < 0.08), x - 0.010 * np.sin(z * 40.0), z, gape=0.6 * TEAR)
    # ---- the left of its chest is open to the ribs
    ea, ez = (az - 46.0) / 33.0, (z - 0.895) / 0.088
    rr = ea * ea + ez * ez
    ribs = torso & (az > 0) & (az < 100) & (rr < 1.0)
    reg[ribs] = RI["wound"]
    reg[ribs & (rr < 0.74)] = RI["gash"]
    zz = z + 0.0010 * (az - 46.0)
    reg[ribs & (rr < 0.86) & ((zz - 0.810) % 0.058 < 0.031)] = RI["bone"]
    # ---- a seam across the small of its back
    bk = torso & (y > 0.06)
    seam(reg, bk & (np.abs(x) < 0.30), z - (0.800 + 0.012 * np.sin(x * 30.0)), x)
    # ---- the belly panel: stitched on all round its edge; split low on its right, the gut pushed out
    pa = names == "paunch"
    if pa.any():
        q = torso_q(x, y, np.clip(z, _TZ[0], _TZ[-1]))
        d3 = (rest - PA_C) / (PA_S / 2)
        th = np.degrees(np.arctan2(d3[:, 2], d3[:, 0]))
        reg[pa & (q > 1.0) & (q < 1.10)] = RI["stitch"]
        reg[pa & (q > 1.0) & (q < 1.48) & ((th + 4.0) % 24.0 < 8.5)] = RI["stitch"]
        seam(reg, pa & (q > 1.0), (x - 0.070 - 1.0 * (z - 0.70)) / 1.41, z * 1.41, per=0.060)       # two hides made one
        pd = unitv_rows(d3)
        pz, pe = np.degrees(np.arctan2(pd[:, 0], -pd[:, 1])), np.degrees(np.arcsin(np.clip(pd[:, 2], -1, 1)))
        along = np.abs(pz - GUT_AZ) / 40.0
        wide = np.sqrt(np.clip(1.0 - along ** 2, 0.0, 1.0))
        off_ = np.abs(pe - split_el(pz))
        reg[pa & (off_ < 14.0 * wide)] = RI["wound"]
        reg[pa & (off_ < 8.0 * wide)] = RI["gash"]
    # ---- the limbs' seams, the rags, the chains
    m = names == "ua_r"
    seam(reg, m, z + 0.235, np.arctan2(y, x) * R_R, per=0.062)
    m = (names == "fist_r") & (y < -0.035) & (z < -FA_R - FIST_R + 0.020)       # the fingers of the big fist
    for xk in (-0.066, 0.0, 0.066):
        reg[m & (np.abs(x - xk) < 0.0085)] = RI["crease"]
    m = names == "th_l"
    seam(reg, m, z + 0.170, np.arctan2(y, x) * R_LEG["l"], per=0.064)
    m = (names == "fa_l") & (z < -0.015)
    reg[m] = np.where(np.floor((z[m] + 0.5 * np.arctan2(y[m], x[m]) * 0.012) / 0.040) % 2 == 0, RI["cloth"], RI["hem"])
    m = np.isin(names, ("chain", "bchain"))
    reg[m & (np.floor(z / 0.036) % 2 == 0)] = RI["link"]
    # ---- the mouths: the top of each lower jaw is dark (it shows as the jaw hangs)
    for nm, hs in (("jaw", HS), ("h2_jaw", HS2)):
        xh, yh, zh = x / hs, y / hs, z / hs
        reg[(names == nm) & (np.abs(xh) < 0.088) & (yh < -0.098) & (zh > 0.030 - 1.2 * xh * xh)] = RI["socket"]
    # the big head: a row of teeth in the upper jaw; its left lid sewn shut; a dribble from the corner of its mouth
    xh, yh, zh = x / HS, y / HS, z / HS
    reg[(names == "maxilla") & (yh < -0.150) & (zh < 0.026) & (np.abs(xh) < 0.075)] = RI["bone"]
    cr = names == "cranium"
    sc = xh - 0.012 - 0.35 * (yh + 0.03)            # < 0 its right side
    edge = np.minimum(-sc, zh - 0.128 + 1.7 * np.maximum(yh + 0.070, 0.0))      # > 0 inside the patch: down to the nape at the back
    reg[cr & (edge > 0)] = RI["scalp"]
    seam(reg, cr & (sc < 0.012), edge, yh * hs + xh, tick=0.020, per=0.048)
    reg[np.isin(names, ("cranium", "brow")) & (yh < -0.10) & (np.abs(xh - 0.052) < 0.030) & (np.abs(zh - 0.088) < 0.011)] = RI["stitch"]
    reg[(names == "jaw") & (np.abs(xh + 0.050) < 0.011) & (yh < -0.135) & (zh < 0.022) & (zh > -0.050)] = RI["rot"]
    for n_ in ("l", "r"):
        foot = names == f"foot_{n_}"
        k_ = FSC[n_]
        reg[foot & (z < 0.18 * FOOT[2])] = RI["sole"]
        reg[foot & (y < (-0.776 * FOOT[1] + 0.21 * np.abs(x) / k_) * k_) & (z > 0.35 * FOOT[2])] = RI["nail"]
    # the apron: a darker ragged edge
    kilt = (names == "kilt") & (reg == RI["cloth"])
    hz = HEM_TAB[(np.degrees(np.arctan2(x, -y)).astype(int)) % 360]
    reg[kilt & (z < hz + 0.028)] = RI["hem"]
    # ---- the pool: a dark rim, lighter patches, flecks of gore
    pool = names == "pool"
    if pool.any():
        npz = noise3(np.stack([x, y, np.zeros(len(x))], 1) + 3.1, 0.34)
        reg[pool & (npz > 0.60) & (z < 0.78)] = RI["poolhi"]
        reg[pool & (noise3(np.stack([x, y, np.zeros(len(x))], 1) + 11.7, 0.22) > 0.78) & (z < 0.70)] = RI["gore"]
        reg[pool & (z > 0.86)] = RI["pooldk"]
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


SLIDE, SINK = {}, {}         # what centres the heap in the cell and seats it on the ground row: measured per view
DRIP_ON = {}                 # whether the gut shows in this view: decided once, from the still
EYES_ON = {}                 # whether the face shows in this view: decided once, from the still
# the head turns a little into the picture (towards the camera: to its right in the east views, to its left in the west)
HEAD_YAW = {0: 0.0, 45: -14.0, 90: -10.0, 135: -8.0, 180: 0.0, 225: 8.0, 270: 10.0, 315: 14.0}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=0.0, pitch=0.0, roll=0.0, chest=(1.0, 1.0, 1.0),   # torso, about the waist (t_up in px); its swelling
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0, jaw=JAW0,      # the big head, on top of the torso
        h2_yaw=0.0, h2_pitch=0.0, h2_roll=0.0, jaw2=JAW2_0,          # the dead head
        hr=HR0.copy(), hl=HL0.copy(), hr_w=None, hl_w=None,          # the fist and the hook: torso space, or (_w) its own ground space
        elbow=0.25, pole_r=None, pole_l=None, chain=(0.0, 0.0),
        feet=FEET0, sway=(0.0, 0.0), flut=(0.0, 0.0), flap=0.0,      # the apron
        floor=0, heap=0.0, tear=0.0, pool=0.0, dust=0, dustc=None, drip=None, blink=0, spray=0)


# ---- the walk: a heavy uneven lurch. The good left foot comes down in front on frame 0 (where the still has it)
# and is stamped; the bad right one lands on 4 and is dragged, barely lifted. It heaves itself UP over the left
# leg and DROPS on to the right, rolling towards the big arm.
DUTY = 0.625
STRIDE = (FEET0[1][1] - FEET0[0][1]) / 0.8          # so that the planted feet of frame 0 are the still's
WALK_Y0 = FEET0[0][1] + STRIDE / 2
W_BOB = [0, 2, 3, 1, -2, -4, -3, -1]                 # px
STEP_UP = {"l": 0.075, "r": 0.022}


def foot_path(p, x, toe, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and put down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, 200.0 * lift * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the attack, frame by frame: an overhand smash with the big RIGHT arm, its whole weight behind it. It winds up
# twisted away, the fist above and behind its head; then it unwinds and DROPS: the fist comes over and down on to
# the ground in front of it, close to its centre line. Held; it heaves itself up. The feet never move.
# bz px, by units (+ = the hips sit back); hr / hl = the fist / the hook in torso space; hr_w = the fist in its own
# ground space (it stays where the blow landed). h2 = the dead head (pitch, roll): it flops a beat behind.
SLAM_AT = np.array([-0.170, -0.360, 0.155])
SLAM_FLOOR = 6                            # px below the feet's row that the blow may reach (the last row of the cell stays empty)
ATT = [
    None,
    # 1 the arm comes out and up, it starts to lean back and turn its right shoulder away
    dict(bz=-1, by=0.010, pitch=-4, yaw=-10, roll=1, h_pitch=-2, hr=(-0.820, -0.040, 0.900), pole_r=(0.5, 0.2, -1.0),
         hl=(0.520, -0.220, 0.610), h2=(-4, 3), chain=(-14, 0)),
    # 2 the top of it: up on its legs, leaning back, twisted away, the fist above and behind its head, the elbow out
    dict(bz=2, by=0.022, pitch=-11, yaw=-18, roll=2, h_pitch=-6, hr=(-0.500, 0.170, 1.455), pole_r=(1.0, 0.5, 0.1),
         hl=(0.500, -0.300, 0.700), h2=(-12, 6), chain=(8, 0)),
    # 3 THE BLOW: it unwinds and drops; the fist hits the ground
    dict(bz=-8, by=0.010, pitch=24, yaw=7, roll=-6, h_pitch=12, hr_w=SLAM_AT, pole_r=(1.0, 0.7, 0.1),
         hl=(0.560, 0.100, 0.620), h2=(16, -6), dust=1),
    # 4 held: it settles a pixel
    dict(bz=-9, by=0.012, pitch=25, yaw=8, roll=-6, h_pitch=14, hr_w=SLAM_AT, pole_r=(1.0, 0.7, 0.1),
         hl=(0.560, 0.120, 0.600), h2=(22, -8), dust=2),
    # 5 it heaves itself up, the fist comes off the ground
    dict(bz=-4, by=0.008, pitch=13, yaw=4, roll=-3, h_pitch=6, hr=(-0.440, -0.330, 0.410), pole_r=(0.8, 0.4, 0.0),
         hl=(0.520, 0.030, 0.610), h2=(8, -2), dust=3, chain=(10, 0)),
    # 6 nearly there
    dict(bz=-1, by=0.004, pitch=4, yaw=3, roll=-1, h_pitch=1, hr=(-0.560, -0.190, 0.330),
         hl=(0.505, -0.100, 0.575), h2=(-3, 1), chain=(-5, 0)),
    None,     # 7 = the still, exactly
]

# ---- the death: it comes apart at the seams. Every piece has a place in the heap (its own ground space: the same
# heap from all eight cameras), a frame at which it lets go and a frame by which it is down.
def limb_m(S, E, ref=(0, -1, 0.3)):
    return T(np.asarray(S, dtype=float)) @ R4(aim((0, 0, -1), (0, -1, 0), np.asarray(E, dtype=float) - np.asarray(S, dtype=float), ref))


def _along(S, d, L):
    S = np.array(S, dtype=float)
    return S, S + unitv(d) * L


HEAP = {
    "B": T((0.040, 0.100, 0.230)) @ R4(ypr(-30.0, -76.0, 14.0)) @ T((0.0, 0.0, -0.860)),      # the trunk: over on its back
    "P": T((0.000, -0.320, 0.130)) @ R4(ypr(12.0, 78.0, 0.0)) @ T((0.0, 0.0, -Z_HIP)),       # the hips: tipped forward
    "sho_r": T((-0.500, 0.180, 0.170)) @ R4(ypr(30.0, 60.0, 0.0)) @ T(-SHO_R),
    "ua_r": limb_m(*_along((-0.500, 0.160, 0.150), (-0.35, -0.94, 0.0), UA_R), ref=(0, 0, 1)),
    "fa_r": limb_m(*_along((-0.640, -0.216, 0.150), (0.75, -0.66, 0.0), FA_R + FIST_R), ref=(0, 0, 1)),
    "ua_l": limb_m(*_along((0.400, 0.280, 0.100), (0.8, 0.6, 0.0), UA_L), ref=(0, 0, 1)),
    "fa_l": limb_m(*_along((0.616, 0.442, 0.090), (-0.25, 0.85, 0.46), FA_L + TIP_L), ref=(1, 0, 0)),
    "th_l": limb_m(*_along((0.200, -0.260, 0.125), (0.86, -0.50, 0.0), TH), ref=(0, 0, 1)),
    "sh_l": limb_m(*_along((0.415, -0.385, 0.115), (0.60, 0.80, 0.0), SH), ref=(0, 0, 1)),
    "foot_l": T((0.590, -0.110, 0.100)) @ R4(rot("z", -50.0) @ rot("y", 80.0)),
    "th_r": limb_m(*_along((-0.170, -0.330, 0.105), (-0.70, -0.70, 0.0), TH), ref=(0, 0, 1)),
    "sh_r": limb_m(*_along((-0.347, -0.507, 0.100), (-0.95, 0.30, 0.0), SH), ref=(0, 0, 1)),
    "foot_r": T((-0.660, -0.400, 0.095)) @ R4(rot("z", 70.0) @ rot("y", -75.0)),
    "H": T((0.300, -0.560, 0.095)) @ R4(ypr(-30.0, -35.0, 70.0)),
    "H2": T((-0.300, 0.620, 0.075)) @ R4(ypr(-150.0, -20.0, -75.0)),
}
HEAP_T = {
    "sho_r": (1.0, 3.6), "ua_r": (1.0, 3.6), "fa_r": (1.0, 3.8), "H2": (1.2, 3.8),
    "ua_l": (1.8, 4.4), "fa_l": (1.8, 4.6), "th_r": (1.8, 4.4), "sh_r": (1.8, 4.6), "foot_r": (2.0, 4.6),
    "B": (1.6, 4.6), "P": (2.0, 4.8), "th_l": (2.0, 4.6), "sh_l": (2.0, 4.8), "foot_l": (2.2, 4.8), "H": (1.8, 4.3),
}
D_POOL = [0, 0, 0, 0, 0.45, 0.80, 1.0, 1.0]
D_SAG = [0, 0, 0, 0, 0.5, 1.0, 1.0, 1.0]       # the trunk flattens as it lands


def rodrigues(axis, ang):
    a = unitv(axis)
    Kx = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * Kx + (1 - math.cos(ang)) * (Kx @ Kx)


def rot_between(R0, R1, t):
    Rr = R1 @ R0.T
    ang = math.acos(min(1.0, max(-1.0, (np.trace(Rr) - 1) / 2)))
    ax = np.array([Rr[2, 1] - Rr[1, 2], Rr[0, 2] - Rr[2, 0], Rr[1, 0] - Rr[0, 1]])
    if ang < 1e-6 or np.linalg.norm(ax) < 1e-6:
        return R1 if t > 0.5 else R0
    return rodrigues(ax, ang * t) @ R0


def fall_to(Ms, Mh, c, t):
    """A piece on its way from where it hung (Ms) to where it lies (Mh): it turns about its own middle (c, rest
    space), drifts across at a constant speed and FALLS (faster and faster)."""
    cs, ch = xform(Ms, c), xform(Mh, c)
    p = np.array([cs[0] + (ch[0] - cs[0]) * t, cs[1] + (ch[1] - cs[1]) * t, cs[2] + (ch[2] - cs[2]) * t * t])
    return T(p) @ R4(rot_between(Ms[:3, :3], Mh[:3, :3], t)) @ T(-np.asarray(c))


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % FRAMES
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # heaving breath: the chest heaves up a pixel and swells; the dead head lolls over and back; the chain
        # stirs; a drop of rot lets go of the gut and falls (3..6)
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        sw = [0.0, 0.25, 0.65, 1.0, 1.0, 0.70, 0.30, 0.0][f]
        lol = [0.0, 0.15, 0.50, 0.85, 1.0, 0.85, 0.50, 0.15][f]
        # (the big head rides the chest and its jaw is still: the face must not change shape from frame to frame)
        C.update(t_up=up, chest=(1 + 0.020 * sw, 1 + 0.040 * sw, 1.0),
                 h2_roll=11.0 * lol, h2_pitch=5.0 * lol, chain=(0.0, 4.0 * s),
                 hr=HR0 + (0.0, 0.0, -px_up(up)),
                 sway=(0.004 * s, 0.0), flut=(0.003 * (1 - c), ph), drip=f)
    elif anim == "walk":
        bob = W_BOB[f]
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3], STEP_UP["l"])              # the left foot lands on 0
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], STEP_UP["r"])        # the right on 4
        c2 = math.cos(2 * ph)
        lean = (4.0 if s > 0 else 8.0) * s
        sl = math.sin(ph - 0.8)
        C.update(b=(0.044 * s, 0.0, px_up(bob)), p_roll=lean, p_yaw=5.0 * s,
                 yaw=-4.0 * s, pitch=2.5 * (1 - c2) / 2 + 3.5 * max(-s, 0.0), roll=-1.0 * s,
                 h_up=max(-1, min(1, W_BOB[(f - 1) % FRAMES] - bob)), h_roll=-3.0 * s, h_pitch=2.0 * math.sin(2 * ph),
                 h2_roll=12.0 * math.sin(ph - 1.2), h2_pitch=9.0 * math.sin(2 * ph - 0.9),
                 hr=HR0 + (0.0, -0.105 * math.cos(ph - 0.8), 0.020 * (1 + math.cos(ph - 0.8)) + px_up(max(0, -bob))),
                 hl=HL0 + (0.0, 0.075 * c, 0.022 * (1 - c)),
                 chain=(11.0 * math.sin(ph - 1.6), 0.0),
                 feet=(fl, fr), sway=(0.012 * s, 0.0), flut=(0.006 * (1 - c2) / 2, 2 * ph), flap=0.022 * math.sin(2 * ph))
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        k = ATT[f]
        C.update(b=(0.0, k["by"], px_up(k["bz"])), pitch=k["pitch"], yaw=k.get("yaw", 0.0), roll=k.get("roll", 0.0),
                 h_pitch=k.get("h_pitch", 0.0), h_yaw=-0.6 * k.get("yaw", 0.0),
                 h2_pitch=k["h2"][0], h2_roll=k["h2"][1], chain=k.get("chain", (0.0, 0.0)),
                 pole_r=k.get("pole_r"), sway=(0.0, 0.02 * k["pitch"] / 25.0), flut=(0.005, ph * 2), flap=-0.03 * k["pitch"] / 25.0)
        if "hr" in k:
            C["hr"] = np.array(k["hr"], dtype=float)
        if "hl" in k:
            C["hl"] = np.array(k["hl"], dtype=float)
        if "hr_w" in k:
            C["hr_w"] = np.array(k["hr_w"], dtype=float)
        C["dust"] = k.get("dust", 0)
        C["floor"] = SLAM_FLOOR
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        i = min(f, 2)                  # 1 struck: jolted back, the seams gape; 2.. the pose the pieces let go from
        C.update(b=(0.0, [0, 0.015, 0.025][i], px_up([0, -1, -3][i])), pitch=[0, -5, -8][i], roll=[0, 2, -2][i],
                 h_pitch=[0, -9, -15][i], h2_pitch=[0, -10, 6][i], h2_roll=[0, 6, 14][i], jaw=[JAW0, JAW0 + 8, 34][i],
                 hr=HR0 + [(0, 0, 0), (-0.03, 0.03, 0.03), (-0.05, 0.05, 0.0)][i],
                 hl=HL0 + [(0, 0, 0), (0.04, 0.02, 0.06), (0.06, 0.05, 0.08)][i],
                 tear=[0, 0.5, 1.0][i], heap=float(f), pool=D_POOL[f], blink=1 if f >= 2 else 0,
                 spray=f if f in (2, 3) else 0, dust=(1 if f == 4 else 2 if f == 5 else 0), dustc=(0.04, 0.08))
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


TINY = S4(1e-3, 1e-3, 1e-3)


def raise_by(Mloc, name, ROOT, floor):
    """How far (model units, up) a foot or the fist must be raised as a whole so that nothing of it is drawn below the row
    it may reach: a part near the camera keeps its shape instead of being pressed flat on that row."""
    P = xform(ROOT, xform(Mloc, PARTS[PN[name]]["V"]))
    low = (BOT_ROW + floor - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg)) @ T((0.0, ROOT_Y, 0.0))
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST_R))
    Bc = B @ T(CHEST_C) @ S4(*C["chest"]) @ T(-CHEST_C)
    neck = xform(Bc, NECK + (0, 0, px_up(C["h_up"])))
    H = T(neck) @ R4(B[:3, :3] @ ypr(C["h_yaw"] + HEAD_YAW[view_deg], C["h_pitch"] - HUNCH + HEAD_UP, C["h_roll"] + H_ROLL0))
    H2 = T(xform(Bc, NECK2)) @ R4(B[:3, :3] @ ypr(H2_REST[0] + C["h2_yaw"], H2_REST[1] + C["h2_pitch"], H2_REST[2] + C["h2_roll"]))
    M = {"B": Bc, "P": Pm, "H": H, "H2": H2, "sho_r": Bc}

    # ---- arms
    sho = {"r": xform(Bc, SHO_R), "l": xform(Bc, SHO_L)}
    hand = {"r": xform(B, C["hr"]) if C["hr_w"] is None else np.array(C["hr_w"], dtype=float),
            "l": xform(B, C["hl"]) if C["hl_w"] is None else np.array(C["hl_w"], dtype=float)}
    reach = {}
    for n_, sgn, l1, l2 in (("r", -1.0, UA_R, FA_R + FIST_R), ("l", 1.0, UA_L, FA_L + TIP_L)):
        pl = C["pole_" + n_]
        pole = B[:3, :3] @ (np.array([sgn * C["elbow"], 0.55, -0.35]) if pl is None else np.array(pl, dtype=float) * (sgn, 1, 1))
        El, Hd = ik2(sho[n_], hand[n_], l1, l2, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd)
        if n_ == "r" and C["heap"] == 0:
            up_ = raise_by(M["fa_r"], "fist_r", ROOT, C["floor"])
            if up_ > 0:
                El, Hd = ik2(sho[n_], hand[n_] + (0.0, 0.0, up_), l1, l2, pole)
                M["ua_r"], M["fa_r"] = limb_m(sho[n_], El), limb_m(El, Hd)
        reach[n_] = Hd
    # ---- legs
    for n_, sgn, ft, hipv in (("l", 1.0, C["feet"][0], HIP_L), ("r", -1.0, C["feet"][1], HIP_R)):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        Fm = T((0.0, 0.0, raise_by(Fm, f"foot_{n_}", ROOT, C["floor"]))) @ Fm
        hip = xform(Pm, hipv)
        ank = xform(Fm, ANKLE * (1, FSC[n_], 1))
        Kn, An = ik2(hip, ank, TH, SH, (sgn * 0.45, -1.0, 0.15))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

    # ---- the death: each piece, once it has let go, is on its way to its place in the heap
    hp = C["heap"]
    gone = {}
    if hp > 0:
        for k_, (a_, b_) in HEAP_T.items():
            t = min(max((hp - a_) / (b_ - a_), 0.0), 1.0)
            gone[k_] = t
            if t > 0:
                M[k_] = fall_to(M[k_], HEAP[k_], CEN[k_], t)
        sag = D_SAG[int(hp) % FRAMES]
        if sag:
            M["B"] = M["B"] @ T(CEN["B"]) @ S4(1.0 + 0.08 * sag, 1.0 - 0.30 * sag, 1.0) @ T(-CEN["B"])
    M["J"] = M["H"] @ T(JAW_HINGE * HS) @ R4(rot("x", C["jaw"])) @ T(-JAW_HINGE * HS)
    M["J2"] = M["H2"] @ T(JAW_HINGE * HS2) @ R4(rot("x", C["jaw2"])) @ T(-JAW_HINGE * HS2)
    M["SR"] = M["B"] if gone.get("sho_r", 0) > 0.5 else M["B"] @ T(SHO_R) @ TINY
    M["HS"] = M["H"] if gone.get("H", 0) > 0 else M["H"] @ TINY            # the stumps show only once a head is off
    M["H2S"] = M["H2"] if gone.get("H2", 0) > 0 else M["H2"] @ TINY
    # the broken chain on the wrist: it hangs straight down from the outside of the shackle, whatever the arm does
    wp = xform(M["fa_r"], (0.0, 0.0, -0.80 * FA_R))
    axis = xform(M["B"], (0.0, 0.0, 0.90))
    o_ = np.array([wp[0] - axis[0], wp[1] - axis[1], 0.0])
    o_ = unitv(o_) if np.linalg.norm(o_) > 1e-3 else np.array([-1.0, 0.0, 0.0])
    att = wp + o_ * 0.150
    kz = min(1.0, max(0.04, (att[2] - 0.02) / CH_L))
    M["CHAIN"] = T(att) @ R4(rot("x", C["chain"][0]) @ rot("y", C["chain"][1])) @ S4(1.0, 1.0, kz)

    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        sl_ = slice(p["off"], p["off"] + len(p["V"]))
        if n == "pool":
            continue               # placed below
        if n == "kilt":
            V = p["V"].copy()
            low = KI_V ** 1.5
            amp, fph = C["flut"]
            front = np.clip(np.cos(KI_A), 0, 1) ** 2
            backw = np.clip(-np.cos(KI_A), 0, 1) ** 2
            V[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * KI_A + fph))
            V[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * KI_A + fph + 0.8) - C["flap"] * front + C["flap"] * backw)
            Vr = xform(M["P"], V)
        else:
            Vr = xform(M[p["m"]], p["V"])
        if hp > 0:
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        W[sl_] = xform(ROOT, Vr)
    shift = np.zeros(3)
    if hp > 0:               # the heap is moved whole: centred in the cell, its lowest point on the ground row
        e_ = ease((hp - 1.5) / 3.5)
        shift = np.array([SLIDE.get(view_deg, 0.0) * e_, SINK.get(view_deg, 0.0) * e_, 0.0])
        W += shift
    pc = xform(ROOT, np.array([0.0, 0.02, 0.0])) + shift
    pc[2] = 0.004
    ps = C["pool"] if C["pool"] > 0 else 1e-3
    W[POOLV] = pc + PARTS[PN["pool"]]["V"] * (POOL_RX * ps, POOL_RY * ps, 0.0)
    over = (BOT_ROW + C["floor"] - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    lo = float(over.min())
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Mw = {k: ROOT @ v for k, v in M.items()}
    HB = Mw["H"]

    # ---- effects: points in the world, drawn as small clusters of hard pixels
    fx = []       # (point, colour key, shape)

    def dust(cen, n_, r0, kd):
        for i in range(n_):
            if kd == 3 and i % 2:
                continue
            a = 2 * math.pi * (i + 0.9 * hash1(i + 3 + n_)) / n_
            r = r0 * (0.75 + 0.40 * kd) * (0.62 + 0.66 * hash1(i + 17 + n_))
            z = (0.0, 0.03, 0.07)[kd - 1] * (1 + hash1(i + 29)) if i % 3 == 0 else 0.0
            fx.append((cen + (r * math.cos(a), r * math.sin(a) * 1.2, z), ("dust", "dust", "dim")[kd - 1] if i % 4 else "chip", (4 if i % 5 == 0 else 3) if kd < 3 and i % 2 == 0 else 2))

    if C["dust"]:
        if C["dustc"] is None:        # the slam: dust and grit on the ground about the fist
            dust(xform(ROOT, np.array([reach["r"][0], reach["r"][1], 0.0])), 20, 0.20, C["dust"])
        else:                         # the trunk coming down
            dust(xform(ROOT, np.array([C["dustc"][0], C["dustc"][1], 0.0])) + shift, 16, 0.42, C["dust"])
    if C["spray"]:                    # threads let go: flecks thrown from the shoulder seam
        t = float(C["spray"]) - 1.0
        O = xform(ROOT @ B, SHO_R + (0.05, 0.0, 0.05))
        for i in range(10):
            a = 2 * math.pi * (i + 0.6 * hash1(i + 121)) / 10
            d_ = 0.20 * (0.8 + 0.6 * hash1(i + 133)) * t
            p_ = O + (d_ * math.cos(a), d_ * math.sin(a), (0.10 + 0.10 * hash1(i + 147)) * t - 0.07 * t * t)
            fx.append((p_, ("gore", "rot", "gore", "rotdk")[i % 4], 1 if i % 3 else 2))
    if C["drip"] is not None and DRIP_ON.get(view_deg, False) and 3 <= C["drip"] <= 6:
        st = C["drip"] - 3
        top = xform(Mw["B"], GUT_DRIP)
        dp = np.array([top[0], top[1], (top[2], top[2] - 0.075, top[2] * 0.45, 0.012)[st]])
        fx.append((dp, "rot", 1))
        if st < 3:
            fx.append((dp + UPV * (1.0 / S_PX), "rot" if st else "rotdk", 1))
    return dict(view=view_deg, W=W, C=C, HB=HB, M=Mw, fx=fx, reach=reach, lo=lo,
                eyes=[xform(HB, EYE_R)],                                  # one eye still lit, its right
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                gut_out=Mw["B"][:3, :3] @ unitv(psurf(GUT_AZ, GUT_EL) - PA_C),
                pelvis=xform(ROOT @ Pm, (0.0, 0.0, Z_HIP)))


def seat_heap(view_deg):
    """Measure, for this view (AY is set), what centres the heap in the cell and puts its lowest point on the ground row."""
    SLIDE[view_deg] = SINK[view_deg] = 0.0
    P = pose("death", FRAMES - 1, view_deg)
    SLIDE[view_deg] = -float(P["W"][:, 0].min() + P["W"][:, 0].max()) / 2
    SINK[view_deg] = -P["lo"] / math.sin(ELEV)       # (lo: its lowest point against the ground row, before anything was held on it)


# ---- the fit: facing south, standing, the top of the figure lands on row TOP_ROW + 1 and its lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    W = pose("idle", 0, 0)["W"][~POOLV]
    top = (W @ UPV).max()
    bot = (W @ UPV).min()
    own = (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)
    S_PX = float(arg("--scale", own))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()                       # (the pose uses pixel offsets: fit again at the fitted scale)
for _d in HEAD_YAW:
    AY = -1e5
    _P = pose("idle", 0, _d)
    DRIP_ON[_d] = bool(_P["gut_out"] @ VIEW > 0.0)
    EYES_ON[_d] = _d != 270 and bool(_P["head_fwd"] @ VIEW > -0.05)     # (due west only its sewn left side shows)
_fit()
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); "
      f"scale {S_PX:.2f} px/unit, origin row {AY:.2f}; the gut drips in {[d for d in DRIP_ON if DRIP_ON[d]]}, "
      f"the eye shows in {[d for d in EYES_ON if EYES_ON[d]]}")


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
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _s in ("r", "l"):
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.085)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    _gap("torso", f"arm_{_s}u", 0.035)
    _gap("torso", f"arm_{_s}f", 0.035)
    _gap("torso", f"hand_{_s}", 0.028)
_gap("arm_rf", "hand_r", 9.0)                # the fist is the forearm's own
_gap("arm_lf", "hand_l", 0.020)              # the iron cap and the hook are not
_gap("pelvis", "torso", 0.030, both=False)
_gap("torso", "pelvis", 0.045, both=False)
for _h, _j in (("head", "jaw"), ("head2", "jaw2")):
    _gap(_h, _j, 0.016, both=False)          # the far side is the face: the line is the mouth
    _gap(_j, _h, 9.0, both=False)
    _gap("torso", _h, 0.030)
    _gap("torso", _j, 0.030)
    _gap("arm_lu", _h, 0.030)
    _gap("arm_lu", _j, 0.030)
for _g in GROUPS:                             # a chain is too thin to give up pixels to a line; the gut is the belly's own
    if _g != "gear":
        _gap("gear", _g, 9.0, both=False)
        _gap(_g, "gear", 0.030, both=False)
    if _g != "guts":
        _gap("guts", _g, 9.0)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
SHADE = float(arg("--shade", 0.45))       # how much darker a cast shadow makes the light on a surface
CAST_ON = "--no-cast" not in ARGV
SHAPES = {1: ((0, 0),), 2: ((0, 0), (0, 1)), 3: ((0, 0), (1, 0), (0, 1), (1, 1)), 4: ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (1, -1))}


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
                nbr = np.where((sr >= 0) & SKIN[np.maximum(sr, 0)], sr, nbr)
            r = np.where(alone, nbr, r)
        else:
            r = np.where(alone, RI[back_], r)

    # ---- tone: hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r] & CAST_ON, v - SHADE, v)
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
    line &= (reg != RI["bone"]) & (reg != RI["rot"]) & (reg != RI["stitch"]) & (reg != RI["staple"])       # ribs, teeth, thread: too small to give up pixels
    img[line] = C_OUT

    # ---- the eyes: small a violet point deep in the socket (it has one left).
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
            if 3 <= X < CELL - 3 and 3 <= Y <= BOT_ROW + C["floor"]:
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
    seat_heap(deg)
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            TEAR, ARM_OFF = P["C"]["tear"], P["C"]["heap"] >= 3
            bufs[f] = (cast(P["W"]), P)
            pelvis_x[(dname, anim, f)] = float(project(P["pelvis"])[0])
        TEAR, ARM_OFF = 0.0, False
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
    if m < 3 or ys.max() > BOT_ROW + (SLAM_FLOOR if anim == "attack" else 0) or (anim == "idle" and ys.max() != BOT_ROW):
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
ZOOM = 3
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
        sheet = np.concatenate([np.concatenate(fr[:4], 1), np.concatenate(fr[4:], 1)], 0)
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
        for half in (COMPASS[:4], COMPASS[4:]):
            bands.append(big(ground(np.concatenate([cellimg((d, "idle", 0), bg) for d in half], 1), bg), ZOOM))
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se") and have("ne"):
    # compare.png: there is no pixel sprite of this unit to compare with (the game draws it by hand): the new one
    # alone, se and ne, 4x, on dark and on sand
    bands = [big(ground(np.concatenate([cellimg((d, "idle", 0), bg) for d in ("se", "ne")], 1), bg), 4) for bg in (BG_DARK, BG_SAND)]
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 1))
if have("se"):
    # lineup.png: the se still beside the game's Knight, Skeleton, Necromancer, Ogre and Bloater (their se stills, read
    # only), feet on one line, 3x, hard pixels, on #3a3a40.
    def _load(p_):
        return load_rgba(p_) if os.path.exists(p_) else None

    line_ = [(n_, _load(os.path.join(PIX, "blender", f"{n_}_se.png"))) for n_ in ("knight", "skeleton", "necromancer", "ogre")]
    line_.append((UNIT, to_rgba(cells[("se", "idle", 0)])))
    line_.append(("bloater", _load(os.path.join(PIX, "blender", "bloater_se.png"))))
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
        for half in (COMPASS[:4], COMPASS[4:]):
            bands.append(big(ground(np.concatenate([cellimg((d, "death", FRAMES - 1), bg) for d in half], 1), bg), 2))
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=2",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
