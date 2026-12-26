"""Elder Treant -- the boss of The Overgrowth: an ancient, half-dead walking tree.

Started as a copy of ../abomination/abomination.py (the pipeline is its own: procedural parts -> posed per
frame -> ray-cast at KxK into square cells -> hard tone steps, overlap lines, one outline). The geometry
helpers, the ray caster, the 2D helpers and the image i/o are that builder's code; the figure, the palette,
the poses, the effects, the death and the entrance strip are new. Nothing here writes outside this folder.

WHO IT IS
  A thick, twisted trunk, its bark in long furrowed plates that wind round it, ash-grey where the light
  falls. It walks on two root legs that end in root claws. Its RIGHT arm (-X) is the heavy one, held
  half raised, the twig claws spread; its LEFT hangs almost to the ground. The face is carved in the bark: a heavy brow,
  two deep hollows with amber eyes, a snag of a nose, a cracked maw, a beard of hanging moss. The crown is
  lopsided and half dead: ragged slabs of dark leaves over its left shoulder, bare antler boughs over its
  right. Shelf fungus up its left flank and its back, old axe scars, and a rusted axe nobody came back for.
  Cell 160 px, foot anchor (80, 152).

HOW IT DOES NOT BOIL
  Every slab of leaves is one rigid picture: it never turns, and it only ever moves by WHOLE pixels on the
  screen (see `pad_shift`), so its leaves are the same pixels in every frame. The boughs are blended
  between the trunk and the slab they carry. The breath lifts the trunk by whole pixels too.

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle    a slow breath, the crown a beat behind it, the claws closing and opening, one leaf falling.
  walk    a ponderous lurch: a root leg drags forward and plants; the crown sways late.
  attack  the right arm goes up and back, smashes straight down in front (3), held, the twigs splayed.
  death   the eyes gutter out, it leans, the trunk splits, the top crashes down beside its stump.
  weave   (facing s only, 18 frames, out/enter/) roots climb, twist together and close into the treant.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/elder_treant/elder_treant.py --
    [--quick | --dirs se,ne | --anims attack | --ss 3 | --height N | --no-gif | --margins | --weave | --no-weave]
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
UNIT = "elder_treant"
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
HEIGHT = int(arg("--height", 120))   # px, outline to outline, standing, facing south
TOP_ROW = BOT_ROW - HEIGHT + 1
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims")) or "--weave" in ARGV
BG_SAND, BG_DARK = "4b3020", "2c3b30"       # the boss room's heartwood floor; moss

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. units.ts: bark #5b4327, canopy #4d7c0f. The floor it
# fights on is #4b3020, so the lit half of the bark is ash, two and three tones above it.
OUTLINE = "120e0b"
W0, W1, W2, W3, W4 = "20170f", "3b2b1c", "5f4a30", "8f8068", "bdb397"      # bark: furrow, shadow, base, ash light, highlight
G1, G2, G3, G4 = "162110", "2b4119", "4f6e22", "98aa4c"                      # leaves: the deep of them .. the lit edge
D1, D2, D3 = "3a2c12", "6e5a26", "a08a45"                                    # dying leaves
M1, M2, M3 = "36452f", "68805a", "a3b58c"                                    # hanging moss (lichen, pale)
S1, S2, S3 = "5e3a28", "a97f56", "dcc79a"                                    # shelf fungus; raw wood in the axe scars
RAMPS = {  # shadow, base, light, highlight
    "bark":   (W1, W2, W3, W4),
    "limb":   (W1, W2, W3, W4),
    "furrow": (W0, W0, W1, W1),
    "root":   (W1, W2, W3, W4),
    "crack":  (W0, W0, W0, W0),
    "socket": (OUTLINE, OUTLINE, OUTLINE, OUTLINE),
    "leaf":   (G1, G2, G3, G4),
    "leafdk": (G1, G1, G1, G1),
    "dying":  (D1, D2, D3, D3),
    "moss":   (M1, M2, M3, M3),
    "fungus": (S1, S2, S3, S3),
    "gill":   (S1, S1, S1, S1),
    "fungrim": (S2, S2, S2, S2),
    "scar":   (S2, S2, S3, S3),
    "raw":    (S1, S2, S3, S3),
    "iron":   ("2b2a2c", "57534f", "8c8a84", "8c8a84"),
    "rust":   ("2b2a2c", S1, "78482f", "78482f"),
}
EYE_C, EMBER_C = "fde68a", "d98a2b"
FXC = {"leaf": G3, "leafdk": G2, "dead": D2, "deadlt": D3, "chip": W3, "chipdk": W2, "dust": "a89a80", "raw": S2}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FXC.items()}
C_EYE, C_EMBER = ci(EYE_C), ci(EMBER_C)

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("bark",    "bark",   1.0,  0.16, 0.53, 0.84, 2, True),
    ("limb",    "limb",   1.0,  0.14, 0.52, 0.87, 2, True),
    ("arm",     "limb",   1.0,  0.06, 0.40, 0.85, 2, True),       # lighter than the trunk it passes in front of
    ("root",    "root",   1.0,  0.14, 0.54, 0.86, 2, True),
    ("furrow",  "furrow", 1.15, 0.10, 0.66, 9.0, -1, True),
    ("crack",   "crack",  1.3,  0, 9, 9, -1, False),
    ("socket",  "socket", 1.4,  0, 9, 9, -1, False),
    ("leaf",    "leaf",   1.0,  0.26, 0.74, 0.955, 2, False),
    ("leafdk",  "leafdk", 0.8,  0, 9, 9, -1, False),
    ("dying",   "dying",  1.0,  0.26, 0.80, 9.0, 1, False),
    ("moss",    "moss",   1.4,  0.02, 0.56, 9.0, -1, False),
    ("fungus",  "fungus", 1.3,  0.10, 0.70, 9.0, -1, False),
    ("fungrim", "fungrim", 1.2, 0, 9, 9, -1, False),
    ("gill",    "gill",   1.2,  0, 9, 9, -1, False),
    ("scar",    "scar",   1.5,  0.0, 0.40, 9.0, -1, False),
    ("raw",     "raw",    1.2,  0.10, 0.62, 9.0, -1, False),
    ("iron",    "iron",   1.5,  0.0, 0.55, 9.0, -1, False),
    ("rust",    "rust",   1.3,  0.0, 0.62, 9.0, -1, False),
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
FLAT = np.array([r[1] in ("socket", "crack", "leafdk", "gill", "fungrim") for r in REGIONS])
LEAFY = np.array([r[0] in ("leaf", "leafdk", "dying") for r in REGIONS])     # these pictures are never blended with the frame before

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
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb (region per tri: front / back face), group, smooth, caster, m, at, ...)
NPAD, NANT, NCOL, NSTR = 6, 3, 13, 17          # slabs, dead boughs, roots of the entrance's column, all its roots
GROUPS = (["", "trunk", "face", "skirt", "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
           "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "bough", "antler", "fung", "axe", "moss"]
          + [f"pad{_k}" for _k in range(NPAD)] + [f"str{_k}" for _k in range(NSTR)])


def part(name, geo, front, back=None, group="trunk", smooth=True, caster=True, center=None, m="B", at="m", **kw):
    """at: how it is carried -- "m" rigidly by the matrix m; "skin" blended between the hips and the upper trunk by height;
    "bough" blended (kw w, per vertex) between the trunk and slab kw k; "pad" with slab kw k, by whole pixels;
    "strand" rebuilt every frame of the entrance."""
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    if center != "asis":          # outward winding: away from `center` (a function, a point, or None = the part's centroid)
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
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m, at=at, **kw)
    PARTS.append(p)
    return p


# --- proportions (+X is ITS LEFT, -Y is forward, Z is up; the heavy arm is on -X)
Z_HIP, Z_WAIST = 0.42, 0.52
SHO_R, SHO_L = np.array([-0.315, 0.020, 1.040]), np.array([0.305, 0.030, 1.020])
HIP_R, HIP_L = np.array([-0.165, 0.0, Z_HIP]), np.array([0.165, 0.0, Z_HIP])
UA_R, FA_R, UA_L, FA_L = 0.370, 0.350, 0.350, 0.330
TH, SH = 0.215, 0.205
ANKLE = np.array([0.0, 0.0, 0.135])
FEET0 = ((0.215, -0.120, 0.0, 6.0, 0.0), (-0.225, 0.090, 0.0, -8.0, 0.0))     # left (+X, forward), right: x, y, z, toe, pitch
HR0 = np.array([-0.755, -0.180, 0.730])   # the heavy claw at rest: half raised
HL0 = np.array([0.560, -0.130, 0.430])    # the left one hangs
ROOT_Y = 0.020
BRK = 0.585                               # where the trunk will split (rest z)
S_REF = 68.0

# (z, rx, ry, cx, cy): a flared foot, a narrower waist, wide shoulders, a broken crown; it leans a little to one side
TRUNK = catmull([(0.255, 0.150, 0.135, 0.0, 0.0), (0.320, 0.245, 0.215, 0.0, 0.0), (0.420, 0.285, 0.250, -0.005, 0.0), (0.550, 0.268, 0.236, 0.006, -0.004),
                 (0.680, 0.268, 0.238, 0.016, -0.012), (0.820, 0.290, 0.252, 0.014, -0.022), (0.950, 0.318, 0.268, 0.000, -0.024),
                 (1.060, 0.338, 0.274, -0.012, -0.008), (1.150, 0.305, 0.250, -0.014, 0.022), (1.215, 0.225, 0.195, -0.012, 0.050), (1.250, 0.110, 0.100, -0.010, 0.060)], 6)
_TA = np.array(TRUNK)
Z_TOP, Z_BOT = float(_TA[-1, 0]), float(_TA[0, 0])


def tprof(z):
    return [np.interp(z, _TA[:, 0], _TA[:, k]) for k in (1, 2, 3, 4)]


def tsurf(az, z, k=1.0, dz=0.0):
    """A point on (k = 1) the trunk: az in degrees from its front, + = its left."""
    rx, ry, cx, cy = tprof(z)
    a = math.radians(az)
    return np.array([cx + rx * k * math.sin(a), cy - ry * k * math.cos(a), z + dz])


def bark(a, s, n, tw, seed):
    """The furrows of the bark: a = angle, s = along the limb -> (signed distance to the nearest furrow in plate widths,
    how deep that furrow is here, which plate edge it is). They wind round (tw), wander and break off."""
    ph = n * a / (2 * np.pi) + tw * s + 0.26 * np.sin(s * 9.0 + seed) + 0.20 * np.sin(2 * a + seed * 1.7 + s * 5.0)
    k = np.round(ph)
    kk = np.mod(k, n)
    st = 0.55 + 0.45 * np.sin(kk * 2.4 + seed + s * (11.0 + 2.0 * np.mod(kk * 1.7, 3.0)))
    return ph - k, st, kk


def relief(f, st, amp):
    return amp * (0.55 * (1 - 4 * f * f) - (0.35 + 0.65 * st) * np.exp(-(f / 0.15) ** 2))


BT = dict(n=13, tw=3.1, seed=1.3)          # the trunk's bark
AMP_T = 0.030


def trunk_geo(z0, z1, nv, nu=117):
    """The trunk between two heights (numbers, or functions of the angle)."""
    f0 = z0 if callable(z0) else (lambda a: z0)
    f1 = z1 if callable(z1) else (lambda a: z1)
    V = []
    for j in range(nv + 1):
        for i in range(nu):
            a = 2 * math.pi * i / nu
            if a > math.pi:
                a -= 2 * math.pi
            z = f0(a) + (f1(a) - f0(a)) * j / nv
            rx, ry, cx, cy = tprof(z)
            f, st, _ = bark(a, z, **BT)
            fade = min(1.0, max(0.0, (Z_TOP - z) / 0.08))
            r = 1.0 + relief(f, st, AMP_T * fade) / 0.28
            V.append((cx + rx * r * math.sin(a), cy - ry * r * math.cos(a), z))
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
    return V, F


def trunk_center(p):
    rx, ry, cx, cy = tprof(p[2])
    return (cx, cy, p[2])


def brk_z(a):
    """The jagged line it will split along."""
    return BRK + 0.045 * math.sin(3 * a + 0.8) + 0.030 * math.sin(7 * a + 2.0) + 0.016 * math.sin(13 * a)


part("trunk", trunk_geo(Z_BOT, Z_TOP, 62), "bark", center=trunk_center, at="skin")
part("trunk_lo", trunk_geo(Z_BOT, brk_z, 26), "bark", center=trunk_center, m="LO")            # the two halves of it, once it has split
part("trunk_hi", trunk_geo(brk_z, Z_TOP, 44), "bark", center=trunk_center, m="HI")
for _nm, _m, _s in (("splint_lo", "LO", 1.0), ("splint_hi", "HI", -1.0)):                         # raw wood standing up out of the break
    _g = []
    for _i in range(11):
        _a = 2 * math.pi * (_i + 0.4 * hash1(_i + 60)) / 11
        _k = 0.74 if _i % 2 else 0.45
        _p = tsurf(math.degrees(_a), BRK, _k)
        _h = (0.10 + 0.12 * hash1(_i + 71 + int(_s))) * _s
        _g.append(sweep([tuple(_p + (0, 0, -0.07 * _s)), tuple(_p + (0, 0, 0.02 * _s)), tuple(_p + (0.02 * math.sin(_a), -0.02 * math.cos(_a), _h))],
                        lambda t: 0.050 * (1 - t) + 0.006, seg=6, up=(1, 0, 0)))
    _g.append(superellipsoid(0.44, 0.38, 0.09, c=(0.0, 0.0, BRK - 0.035 * _s)))
    part(_nm, merge(*_g), "raw", m=_m, smooth=False)


def limb_geo(L, secs, n, tw, seed, amp, nu=36, nv=20):
    """A gnarled limb hanging down -Z from its joint: secs = (t, radius) along it."""
    ts, rs = [s[0] for s in secs], [s[1] for s in secs]
    V = []
    for j in range(nv + 1):
        t = -0.09 + 1.12 * j / nv
        tc = min(max(t, 0.0), 1.0)
        r0 = float(np.interp(tc, ts, rs))
        if t < 0:
            r0 *= math.sqrt(max(0.05, 1 - (t / 0.10) ** 2))
        s = -t * L
        for i in range(nu):
            a = 2 * math.pi * i / nu
            a = a - 2 * math.pi if a > math.pi else a
            f, st, _ = bark(a, s, n, tw, seed)
            r = r0 + relief(f, st, amp)
            V.append((r * math.sin(a), -r * math.cos(a), s))
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
    c0, c1 = len(V), len(V) + 1
    V += [(0, 0, 0.09 * L), (0, 0, -1.03 * L)]
    for i in range(nu):
        F += [(c0, i, (i + 1) % nu), (c1, nv * nu + (i + 1) % nu, nv * nu + i)]
    return V, F


LIMB = {}       # name -> (n, tw, seed): the decals draw the same furrows the shape has


def limb(name, L, secs, n, tw, seed, amp, group, m):
    LIMB[name] = (n, tw, seed)
    part(name, limb_geo(L, secs, n, tw, seed, amp), "arm" if name[:2] in ("ua", "fa") else "limb", group=group, m=m, center=axis_center, caster=name[:2] in ("ua", "fa"))


def axis_center(p):
    return (0.0, 0.0, p[2])


# ---- the face: carved in the bark of the upper trunk
FZ = -0.012
for _s, _n in ((1, "l"), (-1, "r")):
    _up = 0.012 if _s < 0 else 0.0                                # one brow sits higher: it is lopsided
    part(f"brow_{_n}", sweep(catmull([tuple(tsurf(_s * 60, 1.065 + _up, 1.00)), tuple(tsurf(_s * 38, 1.070 + _up, 1.09)), tuple(tsurf(_s * 17, 1.020 + _up, 1.17)),
                                       tuple(tsurf(_s * 3, 0.970, 1.13))], 4), lambda t: 0.026 + 0.034 * math.sin(math.pi * min(1.0, 0.15 + 0.8 * t)), seg=10), "limb", group="face", caster=True)
    part(f"socket_{_n}", superellipsoid(0.142, 0.100, 0.098, 0.8, 0.8, U=14, V=8, c=tuple(tsurf(_s * 23, 0.905, 0.98))), "socket", group="face", caster=False)
    part(f"cheek_{_n}", sweep(catmull([tuple(tsurf(_s * 43, 0.900, 1.00)), tuple(tsurf(_s * 45, 0.820, 1.07)), tuple(tsurf(_s * 43, 0.710, 1.08)), tuple(tsurf(_s * 30, 0.610, 1.04))], 4),
                              lambda t: 0.014 + 0.022 * math.sin(math.pi * t), seg=8), "limb", group="face", caster=False)
part("nose", sweep([tuple(tsurf(0, 0.945, 1.00)), (0.004, -0.330, 0.905), (0.012, -0.365, 0.862), (0.016, -0.378, 0.842)], lambda t: 0.044 - 0.010 * t, seg=8, up=(1, 0, 0)),
     "limb", group="face", caster=False)
for _s, _n in ((1, "l"), (-1, "r")):
    part(f"lid_{_n}", sweep(catmull([tuple(tsurf(_s * 9, 0.838, 1.00)), tuple(tsurf(_s * 23, 0.835, 1.09)), tuple(tsurf(_s * 41, 0.868, 1.04))], 4),
                            lambda t: 0.013 + 0.011 * math.sin(math.pi * t), seg=7), "limb", group="face", caster=False)
EYES = [np.array(tsurf(_s * 21, 0.905, 1.18)) + (0.0, 0.0, -0.012) for _s in (-1, 1)]       # its right, its left
EYES_SIDE = [np.array(tsurf(_s * 34, 0.905, 1.06)) + (0.0, 0.0, -0.012) for _s in (-1, 1)]       # ... where the one that shows sits in profile
MZ, MW = 0.725, 0.180                      # the maw: its height at the middle, half its width
part("lip", sweep(catmull([tuple(tsurf(-34, 0.632, 0.98)), tuple(tsurf(-14, 0.622, 1.08)), tuple(tsurf(12, 0.618, 1.09)), tuple(tsurf(34, 0.632, 0.98))], 4),
                  lambda t: 0.016 + 0.020 * math.sin(math.pi * t), seg=8), "limb", group="face", caster=False, m="LIP")

# ---- buttress roots: they run down the foot of the trunk and hang over the tops of the legs
for _i, (_a, _z0, _z1) in enumerate(((-158, 0.60, 0.17), (-118, 0.66, 0.20), (-74, 0.58, 0.22), (-34, 0.62, 0.21), (4, 0.56, 0.13), (38, 0.64, 0.22), (80, 0.60, 0.19),
                                     (122, 0.62, 0.23), (164, 0.66, 0.14))):
    _t = 16 if _i % 2 else -9
    part(f"skirt_{_i}", sweep(catmull([tuple(tsurf(_a - 14, _z0, 0.94)), tuple(tsurf(_a - 4, 0.45, 1.05)), tuple(tsurf(_a + _t * 0.4, 0.34, 1.12)), tuple(tsurf(_a + _t, 0.27, 1.02, _z1 - 0.27))], 4),
                              lambda t: 0.018 + 0.030 * math.sin(math.pi * min(1.0, 0.1 + 0.85 * t)) * (1 - 0.35 * t) - 0.006 * t, seg=8), "root", group="skirt", at="skin", caster=False)

# ---- arms: branches. The right one is the heavier
R_UR, R_UL = 0.112, 0.092
part("sho_r", superellipsoid(0.290, 0.300, 0.270, 0.9, 0.9, c=tuple(SHO_R + (0.045, 0.0, 0.010))), "arm", group="arm_ru")
part("sho_l", superellipsoid(0.240, 0.250, 0.230, 0.9, 0.9, c=tuple(SHO_L + (-0.035, 0.0, 0.005))), "arm", group="arm_lu")
limb("ua_r", UA_R, ((0, R_UR), (0.35, R_UR * 0.98), (0.7, R_UR * 0.80), (1, R_UR * 0.84)), 6, 5.0, 2.1, 0.015, "arm_ru", "ua_r")
limb("fa_r", FA_R, ((0, R_UR * 0.86), (0.25, R_UR * 0.96), (0.7, R_UR * 0.74), (1, R_UR * 0.66)), 6, -5.0, 4.4, 0.014, "arm_rf", "fa_r")
limb("ua_l", UA_L, ((0, R_UL), (0.35, R_UL * 0.98), (0.7, R_UL * 0.80), (1, R_UL * 0.86)), 5, 5.0, 0.6, 0.013, "arm_lu", "ua_l")
limb("fa_l", FA_L, ((0, R_UL * 0.88), (0.25, R_UL * 0.96), (0.7, R_UL * 0.76), (1, R_UL * 0.70)), 5, -5.0, 3.2, 0.012, "arm_lf", "fa_l")
for _n, _k, _sd in (("r", 1.0, -1), ("l", 0.84, 1)):          # knots at the elbows, a broken-off branch, twigs
    part(f"knot_{_n}", merge(superellipsoid(0.205 * _k, 0.205 * _k, 0.170 * _k, c=(0.0, 0.012, -0.010)),
                             sweep([(0.0, 0.04, 0.0), (_sd * 0.030, 0.110 * _k, 0.045), (_sd * 0.040, 0.165 * _k, 0.105)], lambda t: 0.036 * _k * (1 - 0.70 * t), seg=7, up=(1, 0, 0))),
         "limb", group=f"arm_{_n}f", m=f"fa_{_n}", caster=False)
    part(f"twig_{_n}", merge(sweep([(_sd * 0.05, 0.02, -0.16), (_sd * 0.120 * _k, 0.045, -0.135), (_sd * 0.165 * _k, 0.050, -0.080)], lambda t: 0.024 * (1 - 0.70 * t), seg=6),
                             sweep([(-_sd * 0.03, 0.05, -0.20), (-_sd * 0.050, 0.120 * _k, -0.205), (-_sd * 0.045, 0.150 * _k, -0.170)], lambda t: 0.020 * (1 - 0.65 * t), seg=6)),
         "limb", group=f"arm_{_n}f", m=f"fa_{_n}", caster=False)

# ---- hands: a knot of wood and four long hooked twigs, each on its own joint. Hand space: -Z along the hand, -Y the palm
HAND_K = {"r": 1.10, "l": 0.92}
FING = [(-0.048, -30.0, 0.205, 0.0), (-0.008, -6.0, 0.250, 0.0), (0.036, 18.0, 0.225, 0.0), (0.058, 62.0, 0.165, 16.0)]      # base x, spread, length, extra curl (the last is the thumb)
for _n in ("r", "l"):
    _k, _m = HAND_K[_n], (-1.0 if _n == "r" else 1.0)
    part(f"palm_{_n}", merge(superellipsoid(0.150 * _k, 0.115 * _k, 0.150 * _k, 0.8, 0.8, U=12, V=8, c=(0.0, 0.0, -0.050 * _k)),
                             superellipsoid(0.060, 0.060, 0.060, U=8, V=6, c=(-_m * 0.045 * _k, 0.030, -0.030))), "limb", group=f"hand_{_n}", m=f"hand_{_n}", caster=False)
    for _i, (_bx, _sp, _L, _cu) in enumerate(FING):
        _L *= _k
        # built along -Z from its own joint, hooking towards the palm (-Y)
        part(f"fing_{_n}{_i}", sweep(catmull([(0, 0, 0.035), (0, 0.016, -0.30 * _L), (0, 0.004, -0.62 * _L), (0, -0.045 * _k, -0.88 * _L), (0, -0.100 * _k, -1.00 * _L)], 3),
                                     lambda t: 0.036 * _k * (1 - 0.30 * t - 0.52 * t * t) + 0.004 * math.sin(9 * t), seg=7, up=(1, 0, 0)), "limb", group=f"hand_{_n}", m=f"fing_{_n}{_i}", caster=False)

# ---- legs: two bundles of root, each foot five root claws
for _n, _k, _sd in (("r", 1.0, 5.2), ("l", 1.0, 7.9)):
    limb(f"th_{_n}", TH, ((0, 0.130 * _k), (0.5, 0.125 * _k), (1, 0.108 * _k)), 6, 5.0, _sd, 0.014, f"thigh_{_n}", f"th_{_n}")
    limb(f"sh_{_n}", SH, ((0, 0.108 * _k), (0.45, 0.094 * _k), (0.8, 0.094 * _k), (1, 0.108 * _k)), 6, -5.0, _sd + 2, 0.013, f"shin_{_n}", f"sh_{_n}")
CLAWS = {"l": ((-26, 0.235), (12, 0.280), (52, 0.265), (104, 0.225), (172, 0.225)), "r": ((24, 0.230), (-14, 0.280), (-54, 0.260), (-108, 0.230), (-168, 0.235))}
for _n in ("r", "l"):
    _g = [superellipsoid(0.215, 0.215, 0.150, 0.9, 0.9, U=14, V=8, c=(0.0, 0.0, 0.105))]
    for _i, (_a, _L) in enumerate(CLAWS[_n]):
        _d = np.array([math.sin(math.radians(_a)), -math.cos(math.radians(_a)), 0.0])
        _q = np.array([_d[1], -_d[0], 0.0]) * (0.030 if _i % 2 else -0.026)
        _g.append(sweep(catmull([(0.0, 0.0, 0.150), tuple(_d * 0.34 * _L + (0, 0, 0.118)), tuple(_d * 0.66 * _L + _q + (0, 0, 0.066)), tuple(_d * _L + (0, 0, 0.010))], 4),
                        lambda t: 0.054 * (1 - 0.30 * t - 0.52 * t * t), seg=8))
    part(f"foot_{_n}", merge(*_g), "root", group=f"foot_{_n}", m=f"foot_{_n}", caster=False, center="asis")

# ---- the crown. Slabs of leaves, each one rigid picture; the boughs that carry them; the bare dead ones
# slab: centre, size, seed, how thickly leaved, how much of it is dying, how far it lags the trunk (radians of the clip)
PADS = [
    dict(c=(0.410, 0.040, 1.300), s=(0.600, 0.330, 0.150), seed=11, n=160, dying=0.06, lag=0.9, nl=8),
    dict(c=(0.050, 0.110, 1.720), s=(0.480, 0.290, 0.125), seed=23, n=115, dying=0.04, lag=1.3, nl=7),
    dict(c=(-0.240, 0.220, 1.420), s=(0.300, 0.220, 0.100), seed=37, n=60, dying=0.75, lag=1.0, nl=5),
    dict(c=(0.590, 0.060, 1.580), s=(0.320, 0.210, 0.105), seed=41, n=56, dying=0.10, lag=1.2, nl=5),
    dict(c=(0.100, 0.300, 1.400), s=(0.380, 0.210, 0.115), seed=59, n=75, dying=0.10, lag=0.8, nl=5),
    dict(c=(-0.440, -0.040, 1.520), s=(0.190, 0.180, 0.085), seed=67, n=34, dying=0.65, lag=0.6, nl=3),
]


def pad_geo(c, s, seed, n, dying, nl, **_):
    """A ragged slab: a few dark lumps, shingled with single leaves that lie outwards and hang at the rim."""
    rs = np.random.RandomState(seed)
    c, s = np.array(c), np.array(s)
    lumps = [(c, s * (0.64, 0.64, 0.80))]
    for i in range(nl):
        a = 2 * math.pi * (i + 0.7 * rs.rand()) / nl
        rr = 0.28 + 0.13 * rs.rand()
        cc = c + (s[0] * rr * math.cos(a), s[1] * rr * math.sin(a), s[2] * (0.62 * rs.rand() - 0.42))
        lumps.append((cc, s * (0.34 + 0.20 * rs.rand(), 0.34 + 0.20 * rs.rand(), 0.42 + 0.30 * rs.rand())))
    geos, regs = [], []
    for cc, ss in lumps:
        g = superellipsoid(*(ss * 0.90), U=10, V=7, c=tuple(cc))
        geos.append(g)
        regs += ["leafdk"] * sum(1 if len(f) == 3 else 2 for f in g[1])
    area = np.array([ss[0] * ss[1] + ss[0] * ss[2] + ss[1] * ss[2] for _, ss in lumps])
    cnt = np.maximum(4, (n * 1.7 * area / area.sum()).astype(int))
    for (cc, ss), m in zip(lumps, cnt):
        off = rs.rand() * 6.28
        for i in range(m):
            zz = 1 - 2 * (i + 0.5) / m
            if zz < -0.75:
                continue
            a = off + i * 2.39996
            u = np.array([math.sqrt(1 - zz * zz) * math.cos(a), math.sqrt(1 - zz * zz) * math.sin(a), zz])
            p = cc + u * ss / 2
            if any((((p - c2) / (s2 / 2)) ** 2).sum() < 0.80 for c2, s2 in lumps if c2 is not cc):
                continue
            nrm = unitv(u / ss)
            out = p - c
            out = unitv((out[0], out[1], 0.0))
            nl_ = unitv(0.85 * nrm + (0, 0, 0.30) + 0.33 * (rs.rand(3) - 0.5) * 2)
            d = 0.75 * out + np.array([0, 0, -0.75]) + 0.65 * (rs.rand(3) - 0.5) * 2
            d = unitv(d - nl_ * float(d @ nl_))
            w = np.cross(d, nl_)
            L, hw = 0.102 + 0.040 * rs.rand(), 0.036 + 0.012 * rs.rand()
            if -0.45 < zz < 0.35:                         # the torn rim: longer, narrower, thrown further out
                L, hw, p = L * 1.30, hw * 0.90, p + out * 0.020 * rs.rand()
            q = p + nrm * (0.004 + 0.018 * rs.rand())
            k = len(geos)
            geos.append(([tuple(q - d * 0.35 * L), tuple(q + w * hw), tuple(q + d * 0.65 * L), tuple(q - w * hw)], [(0, 1, 2), (0, 2, 3)]))
            reg = "dying" if rs.rand() < dying else "leaf"
            regs += [reg, reg]
    return merge(*geos), regs


for _k, _p in enumerate(PADS):
    _p["c"] = np.array(_p["c"])
    _g, _r = pad_geo(**_p)
    part(f"pad{_k}", _g, _r, group=f"pad{_k}", at="pad", k=_k, smooth=False, caster=True, center=tuple(_p["c"]))

# what hangs on the slabs and the limbs: moss, in tapering tails
def tails(rows):
    g = []
    for x, y, z, L, r in rows:
        g.append(sweep([(x, y, z + 0.02), (x + 0.006, y, z - 0.35 * L), (x - 0.004, y, z - 0.75 * L), (x + 0.004, y, z - L)], lambda t, r=r: r * (1.0 - 0.80 * t * t), seg=6, up=(0, 1, 0)))
    return merge(*g)


part("padmoss0", tails([(0.55, -0.03, 1.26, 0.17, 0.020), (0.600, 0.01, 1.27, 0.25, 0.022), (0.645, 0.06, 1.26, 0.14, 0.018), (0.46, 0.18, 1.25, 0.20, 0.022), (0.40, 0.19, 1.25, 0.13, 0.018)]),
     "moss", group="moss", at="pad", k=0, caster=False, center="asis")
part("padmoss2", tails([(-0.31, 0.25, 1.38, 0.16, 0.020), (-0.26, 0.29, 1.37, 0.23, 0.022), (-0.20, 0.30, 1.38, 0.14, 0.018)]), "moss", group="moss", at="pad", k=2, caster=False, center="asis")
HANGS = [          # name, the matrix it hangs on, where, its tails
    ("beard", "LIP", (0.0, 0.0, 0.0), [(x, float(tsurf(math.degrees(math.asin(max(-1, min(1, x / 0.27)))), 0.605, 1.05)[1]) - 0.004, 0.602, L, r)
                                       for x, L, r in ((-0.110, 0.095, 0.020), (-0.068, 0.165, 0.023), (-0.022, 0.225, 0.025), (0.026, 0.180, 0.024), (0.070, 0.200, 0.022), (0.112, 0.105, 0.019))]),
    ("moss_ur", "ua_r", (0.0, 0.0, -0.215), [(-0.040, 0.00, -0.07, 0.115, 0.020), (0.000, -0.03, -0.075, 0.185, 0.022), (0.036, 0.01, -0.07, 0.130, 0.019)]),
    ("moss_fl", "fa_l", (0.0, 0.0, -0.055), [(-0.030, -0.03, -0.060, 0.120, 0.019), (0.012, 0.00, -0.065, 0.190, 0.022), (0.046, 0.03, -0.06, 0.110, 0.018)]),
]
for _nm, _m, _p, _rows in HANGS:
    part(_nm, tails(_rows), "moss", group="moss", m="hang_" + _nm, caster=False, center="asis")


def bough(name, path, r0, r1, k, reg="limb", group="bough", forks=(), at="bough", w_full=1.0):
    """A bough from the trunk's crown; w = how much each point goes with what the bough carries."""
    P = [tuple(p) for p in path]
    g = [sweep(catmull(P, 5), lambda t: r0 + (r1 - r0) * t + 0.10 * r0 * math.sin(11 * t), seg=9)]
    L = np.linalg.norm(np.array(P[-1]) - np.array(P[0]))
    w = [np.clip(np.linalg.norm(np.array(g[0][0]) - np.array(P[0]), axis=1) / (L * w_full), 0, 1)]
    for fp, fr in forks:
        gg = sweep(catmull([tuple(p) for p in fp], 4), lambda t, fr=fr: fr * (1 - 0.72 * t), seg=7)
        g.append(gg)
        w.append(np.clip(np.linalg.norm(np.array(gg[0]) - np.array(P[0]), axis=1) / (L * w_full), 0, 1))
    w = np.concatenate(w)
    part(name, merge(*g), reg, group=group, at="bough", k=k, w=w * w * (3 - 2 * w), caster=False, center="asis")


bough("bough0", [(0.130, 0.020, 1.080), (0.240, 0.010, 1.190), (0.420, 0.040, 1.270)], 0.080, 0.036, 0)
bough("bough1", [(0.020, 0.060, 1.140), (-0.045, 0.070, 1.360), (0.015, 0.090, 1.520), (0.050, 0.110, 1.690)], 0.084, 0.034, 1)
bough("bough2", [(-0.090, 0.090, 1.120), (-0.170, 0.170, 1.270), (-0.240, 0.220, 1.390)], 0.060, 0.028, 2)
bough("bough3", [(0.070, 0.030, 1.130), (0.190, 0.010, 1.330), (0.370, 0.020, 1.450), (0.590, 0.050, 1.550)], 0.066, 0.024, 3)
bough("bough4", [(0.050, 0.140, 1.120), (0.090, 0.230, 1.250), (0.100, 0.300, 1.370)], 0.058, 0.028, 4)
bough("bough5", [(-0.180, -0.020, 1.150), (-0.330, -0.040, 1.340), (-0.440, -0.040, 1.500)], 0.040, 0.020, 5)
# bare and dead: like antlers
ANTS = [dict(c=np.array([-0.310, -0.020, 1.560]), lag=0.7), dict(c=np.array([0.340, 0.020, 1.700]), lag=1.1), dict(c=np.array([-0.060, 0.120, 1.640]), lag=0.9)]
bough("antler0", [(-0.150, -0.010, 1.100), (-0.255, -0.030, 1.270), (-0.350, -0.030, 1.440), (-0.345, 0.000, 1.620), (-0.300, 0.020, 1.780)], 0.066, 0.013, NPAD + 0, group="antler", w_full=0.55,
      forks=(([(-0.350, -0.030, 1.430), (-0.455, -0.050, 1.500), (-0.500, -0.050, 1.620)], 0.030), ([(-0.347, -0.005, 1.590), (-0.425, 0.010, 1.670), (-0.430, 0.020, 1.750)], 0.022),
             ([(-0.300, -0.030, 1.350), (-0.215, -0.060, 1.450), (-0.205, -0.050, 1.540)], 0.026)))
bough("antler1", [(0.130, 0.060, 1.160), (0.230, 0.040, 1.400), (0.345, 0.020, 1.620), (0.375, 0.010, 1.810)], 0.048, 0.012, NPAD + 1, group="antler", w_full=0.6,
      forks=(([(0.330, 0.020, 1.590), (0.450, 0.010, 1.680), (0.470, 0.010, 1.780)], 0.024), ([(0.255, 0.035, 1.440), (0.190, 0.000, 1.530), (0.210, -0.010, 1.600)], 0.020)))
bough("antler2", [(-0.030, 0.110, 1.180), (-0.075, 0.120, 1.420), (-0.050, 0.120, 1.640), (-0.110, 0.130, 1.810)], 0.046, 0.012, NPAD + 2, group="antler", w_full=0.6,
      forks=(([(-0.055, 0.120, 1.600), (0.000, 0.090, 1.700), (0.010, 0.080, 1.800)], 0.020),))
for _i, (_a, _h, _k) in enumerate(((-74, 0.20, 0.82), (-46, 0.13, 0.90), (-14, 0.22, 0.84), (12, 0.12, 0.92), (40, 0.19, 0.86), (92, 0.14, 0.86), (150, 0.21, 0.84), (180, 0.12, 0.90), (-150, 0.20, 0.84), (-112, 0.13, 0.88))):       # the broken rim of the crown
    _p = tsurf(_a, 1.150, _k)
    part(f"rim_{_i}", sweep([tuple(_p + (0, 0, -0.06)), tuple(_p + (0, 0, 0.03)), tuple(_p * (1.04, 1.04, 1.0) + (0, 0, _h))], lambda t: 0.064 * (1 - t) + 0.006, seg=7, up=(1, 0, 0)), "bark", caster=False)

# ---- shelf fungus: half discs, their pale tops lit, rust under
for _i, (_a, _z, _r) in enumerate(((60, 0.612, 0.050), (70, 0.545, 0.066), (112, 0.760, 0.048), (120, 0.690, 0.062), (-154, 0.870, 0.050), (-166, 0.800, 0.074), (-152, 0.725, 0.058))):
    _p = tsurf(_a, _z, 1.03)
    _d = np.array([math.sin(math.radians(_a)), -math.cos(math.radians(_a)), 0.0])
    _g = superellipsoid(_r * 2, _r * 2, 0.040, 0.8, 1.0, U=14, V=6, c=tuple(_p + _d * 0.15 * _r))
    part(f"fung_{_i}", _g, "fungus", group="fung", at="skin", caster=False, foot=_p, rad=_r)

# ---- the axe nobody came back for: sunk in its back, on its left; the haft snapped
_ax = tsurf(146, 0.985, 0.98)
_f = R4(rot("z", 146.0 - 180.0 + 8.0) @ rot("x", 24.0))      # axe space: +Y out of the bark, X across
_AM = T(_ax) @ _f
_blade = [(-0.012, 0.0, 0.0)]
part("axehead", (xform(_AM, np.array([(-0.016, 0.115, 0.055), (0.016, 0.115, 0.055), (0.016, 0.115, -0.040), (-0.016, 0.115, -0.040),
                                      (-0.006, -0.040, 0.085), (0.006, -0.040, 0.085), (0.006, -0.040, -0.080), (-0.006, -0.040, -0.080)])).tolist(),
                 [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]), "iron", group="axe", smooth=False, caster=False)
part("axehaft", moved(sweep([(0.0, 0.090, 0.085), (0.0, 0.090, -0.060), (0.004, 0.092, -0.230), (0.010, 0.090, -0.300)], lambda t: 0.020, seg=7, up=(1, 0, 0)), M=np.eye(3)), "rust", group="axe", caster=False)
PARTS[-1]["V"] = xform(_AM, PARTS[-1]["V"])

# ---- the roots of the entrance: rebuilt every frame (see WEAVE)
STR_SEC, STR_SEG = 46, 8
for _k in range(NSTR):
    part(f"str{_k}", sweep([(0.0, 0.0, -0.01 * _j) for _j in range(STR_SEC)], 0.01, seg=STR_SEG, up=(1, 0, 0)), "root", group=f"str{_k}", at="strand", k=_k, caster=False, center=axis_center)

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
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith("foot_")) for p in PARTS])
TP_ARR = np.array([p["name"] for p in PARTS])
for _p in PARTS:
    if _p["at"] == "skin":
        _z = np.clip((_p["V"][:, 2] - 0.44) / 0.18, 0, 1)
        _p["w"] = _z * _z * (3 - 2 * _z)

TP_FUNG = np.array([p["name"].startswith("fung_") for p in PARTS])
TP_FZ = np.array([p["V"][:, 2].mean() for p in PARTS])
TP_FP, TP_FR = np.array([p.get("foot", (0.0, 0.0, 0.0)) for p in PARTS]), np.array([p.get("rad", 9.0) for p in PARTS])
STR_N = [f"str{_k}" for _k in range(NSTR)]
MAW = 0.0           # how far the maw is open (pose sets it, frame by frame)
TEAR = 0.0          # how far the trunk has split
GROW = 1.0          # the entrance: how much of the bark has closed
SHOS = {"sho_r": (SHO_R, 2.1), "sho_l": (SHO_L, 0.6)}


def zig(u):
    """A triangle wave, -1 .. 1, period 1."""
    return 4 * np.abs(u - np.floor(u) - 0.5) - 1


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_ARR[pidx]
    tr = np.isin(names, ("trunk", "trunk_lo", "trunk_hi"))
    if tr.any():
        rx, ry, cx, cy = tprof(z[tr])
        a = np.arctan2((x[tr] - cx) / rx, -(y[tr] - cy) / ry)
        zt, xt, yt = z[tr], x[tr], y[tr]
        r = reg[tr]
        f, st, kk = bark(a, zt, **BT)
        r[(np.abs(f) < 0.070 + 0.085 * st) & (st > 0.18)] = RI["furrow"]
        c = zt * 7.5 + np.mod(kk * 0.37, 1.0) * 5.0 + 0.8 * f            # short cracks across a plate
        ck = np.floor(c)
        r[(np.abs(c - ck - 0.5) < 0.075) & (_h3(kk, ck, 3.0) > 0.66)] = RI["furrow"]
        az = np.degrees(a)
        if GROW < 1.0:             # the entrance: only the dark inside of the weave yet, or bark with its gaps still closing
            r[:] = np.where(np.full(len(r), GROW < 0.7) | (np.abs(f) < 0.20), RI["furrow"], r)
        # ---- old axe scars: a pale lens of raw wood with the cut under it
        for a0, z0, tilt, hl in ((-40, 0.560, 0.30, 0.092), (-33, 0.510, 0.12, 0.070), (112, 0.850, -0.32, 0.085), (178, 0.565, 0.24, 0.090), (-112, 0.900, 0.25, 0.080)) if MAW >= 0 else ():
            u = (az - a0) * math.pi / 180 * 0.28
            v = zt - z0 - tilt * u
            h = 0.027 * np.sqrt(np.clip(1 - (u / hl) ** 2, 0, 1))
            m = np.abs(u) < hl
            r[m & (v < h) & (v > -h)] = RI["scar"]
            r[m & (v < -0.10 * h) & (v > -1.05 * h)] = RI["crack"]
        # ---- the maw: a crack with splintered edges, its corners dragged down
        fr = (yt < -0.05) & (np.abs(xt) < MW)
        k = np.sqrt(np.clip(1 - (xt / MW) ** 2, 0, 1))
        mid = MZ - 1.0 * xt * xt
        top = mid + (0.022 + 0.034 * MAW) * k + 0.018 * zig(xt / 0.082 + 0.15) * np.minimum(1, 2 * k)
        bot = mid - (0.026 + 0.085 * MAW) * k + 0.018 * zig(xt / 0.082 + 0.45) * np.minimum(1, 2 * k)
        if MAW >= 0:
            r[fr & (zt < top) & (zt > bot)] = RI["crack"]
        # ---- the split: it runs down through the face
        if TEAR > 0:
            ln = 0.045 + 0.030 * zig(zt / 0.21) + 0.012 * zig(zt / 0.07 + 0.3)
            for side in (yt < 0, yt >= 0):
                w = TEAR * 0.050 * np.clip((zt - 0.52) / 0.25, 0, 1)
                d = np.abs(xt - ln)
                r[side & (d < w + 0.012 * TEAR)] = RI["raw"]
                r[side & (d < 0.55 * w)] = RI["crack"]
        reg[tr] = r
    for nm, (n, tw, seed) in LIMB.items():
        m = names == nm
        if m.any():
            f, st, _ = bark(np.arctan2(x[m], -y[m]), z[m], n, tw, seed)
            r = reg[m]
            r[(np.abs(f) < 0.070 + 0.070 * st) & (st > 0.30)] = RI["furrow"]
            reg[m] = r
    for nm, (c_, seed) in SHOS.items():
        m = names == nm
        if m.any():
            f, st, _ = bark(np.arctan2(y[m] - c_[1], z[m] - c_[2]), x[m] * 1.0, 7, 3.0, seed)
            r = reg[m]
            r[(np.abs(f) < 0.055 + 0.060 * st) & (st > 0.35)] = RI["furrow"]
            reg[m] = r
    m = np.isin(names, STR_N)
    if m.any():                    # a groove or two winding along each root
        ph_ = 3 * np.arctan2(y[m], x[m]) / (2 * np.pi) + z[m] * 26.0
        r = reg[m]
        r[(np.abs(ph_ - np.round(ph_)) < 0.085) & (np.sin(z[m] * 70.0 + pidx[m]) > -0.45)] = RI["furrow"]
        reg[m] = r
    # the snapped end of the nose, the undersides of the shelves
    reg[(names == "nose") & (z < 0.850)] = RI["raw"]
    m = TP_FUNG[pidx]
    fr_ = np.hypot(x - TP_FP[pidx][:, 0], y - TP_FP[pidx][:, 1]) / TP_FR[pidx]
    reg[m & ((z < TP_FZ[pidx] + 0.002) | (fr_ < 0.30))] = RI["gill"]
    reg[m & (z >= TP_FZ[pidx] + 0.002) & (fr_ > 0.92)] = RI["fungrim"]
    # rust on the axe
    m = names == "axehead"
    reg[m & (noise3(rest + 2.0, 0.045) > 0.56)] = RI["rust"]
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
EYES_ON = {}                 # which eyes show in this view: decided once, from the still


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # the hips (and all above them)
        t_up=0, yaw=0.0, pitch=0.0, roll=0.0,                        # the upper trunk, about the waist (t_up in whole px)
        hr=HR0.copy(), hl=HL0.copy(), hr_w=None, hl_w=None,          # the wrists: trunk space, or (_w) its own ground space
        ax_r=(-0.30, -0.38, -0.88), pl_r=(0.40, 0.70, -0.30),        # the right hand: which way it points, which way its palm looks
        ax_l=(0.02, -0.22, -1.0), pl_l=(-0.35, 0.80, 0.0),
        curl_r=0.0, curl_l=0.0, spl_r=1.0, spl_l=1.0,                # its claws: closing (deg), how far they are spread
        pole_r=(-0.90, 0.30, 0.75), pole_l=(0.95, 0.40, 0.10),
        feet=FEET0, sway=[(0, 0, 0)] * (NPAD + NANT),                # each slab's own drift: across, forward, up (px)
        hang=(0.0, 0.0), maw=0.0, eyes="on", floor=0, fall=0.0, tear=0.0, squash=0.0,
        leaves=None, dust=0, dustc=None, chips=0, weave=None)


# ---- the walk: root legs drag forward and plant. The left foot comes down in front on frame 0 (where the still has it),
# the right one on 4. A plant jars the trunk down; the crown swings after it.
DUTY = 0.625
STRIDE = 0.400
WALK_Y0 = FEET0[0][1] + 0.105                       # (the feet swing about where they stand in the still)
W_BOB = [-1, 1, 3, 1, -1, 1, 3, 1]                   # px
STEP_UP = {"l": 0.105, "r": 0.090}


def foot_path(p, x, toe, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and put down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, 160.0 * lift * math.sin(math.pi * t) * (1 - 1.6 * t))


def lags(fn):
    return [fn(p["lag"], k) for k, p in enumerate(PADS)] + [fn(a["lag"], NPAD + k) for k, a in enumerate(ANTS)]


# ---- the attack: the heavy RIGHT arm goes up and back, then smashes straight down in front. The feet never move.
SLAM_AT = np.array([-0.085, -0.590, 0.110])
SLAM_FLOOR = 6                            # px below the feet's row that the blow may reach (the last row of the cell stays empty)
ATT = [
    None,
    # 1 the arm swings out and up, it begins to lean back
    dict(bz=0, by=0.010, pitch=-4, yaw=-9, roll=1, hr=(-0.860, 0.020, 1.080), ax_r=(-0.55, -0.30, 0.55), pl_r=(0.30, -0.50, -0.70), pole_r=(-0.7, 0.75, 0.0),
         hl=(0.570, -0.190, 0.460), sway=(1, -1, 0), curl_r=6),
    # 2 the top of it: reared back, the arm up and behind, the claws trailing
    dict(bz=1, by=0.022, pitch=-10, yaw=-17, roll=3, hr=(-0.660, 0.300, 1.530), ax_r=(0.05, 0.60, 0.78), pl_r=(0.10, -0.80, 0.55), pole_r=(-1.0, 0.5, 0.0),
         hl=(0.590, -0.250, 0.540), sway=(2, -2, -1), curl_r=14, maw=0.35),
    # 3 THE BLOW: straight down in front
    dict(bz=-8, by=-0.015, pitch=26, yaw=7, roll=-5, hr_w=SLAM_AT, ax_r=(0.02, -0.92, -0.36), pl_r=(0.0, -0.36, -0.92), pole_r=(-1.0, 0.25, 0.35),
         hl=(0.610, 0.090, 0.500), sway=(-1, 3, 1), curl_r=-10, spl=1.35, maw=0.6, dust=1, leaves=1),
    # 4 held: the crown comes down after it
    dict(bz=-9, by=-0.015, pitch=27, yaw=7, roll=-5, hr_w=SLAM_AT, ax_r=(0.02, -0.92, -0.36), pl_r=(0.0, -0.36, -0.92), pole_r=(-1.0, 0.25, 0.35),
         hl=(0.610, 0.110, 0.480), sway=(0, 0, -3), curl_r=-10, spl=1.35, maw=0.6, dust=2, leaves=2),
    # 5 it drags itself up
    dict(bz=-4, by=0.0, pitch=12, yaw=4, roll=-3, hr=(-0.440, -0.430, 0.450), ax_r=(-0.10, -0.60, -0.70), pl_r=(0.10, 0.40, -0.90), pole_r=(-1.0, 0.25, 0.40),
         hl=(0.580, 0.000, 0.470), sway=(0, -2, -1), curl_r=8, maw=0.2, dust=3, leaves=3),
    # 6 nearly there
    dict(bz=-1, by=0.0, pitch=4, yaw=1, roll=-1, hr=(-0.630, -0.260, 0.590), ax_r=(-0.24, -0.45, -0.82), pl_r=(0.30, 0.60, -0.50), pole_r=(-0.92, 0.28, 0.65),
         hl=(0.565, -0.090, 0.445), sway=(0, -1, 0), curl_r=8),
    None,     # 7 = the still, exactly
]

# ---- the death: f -> how far over it is (deg), where the hinge of the split has got to (its own ground space)
D_ROLL = [0, 3, 13, 36, 72, 92, 92, 92]
D_TURN = [0, 0, -3, -12, -26, -34, -34, -34]                      # as it falls it rolls: the dead face looks up
HINGE0, HINGE1 = np.array([0.150, 0.0, BRK]), np.array([0.235, -0.030, 0.165])
D_HINGE = [0, 0, 0, 0.12, 0.62, 1.0, 1.0, 1.0]
D_DOWN = [0, -1, -3, -5, -8, -10, -10, -10]                         # px the stump sinks on its legs
D_PAD = [0, 0, 0, 0.10, 0.58, 1.0, 1.0, 1.0]                        # the slabs come down a beat late
PAD_HEAP = [(1.010, 0.130, 0.150), (1.120, -0.230, 0.110), (0.560, 0.490, 0.100), (0.800, -0.470, 0.080), (0.820, 0.430, 0.120), (0.420, -0.500, 0.060)]
ANT_FALL = 1.0


# ---- the entrance, frame by frame (18). See weave_strands for the roots themselves
WEAVE_N = 18


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # the trunk lifts by one whole pixel, the slabs after it, and they drift a pixel; the claws close and open
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        k = (1 - c) / 2
        drift = [[0, 0, 0, 1, 1, 1, 0, 0], [0, 0, 0, 0, 1, 1, 1, 0], [0, 0, 0, 0, 1, 1, 0, 0], [0, 0, 1, 1, 1, 0, 0, 0], [0, 0, 0, 1, 1, 1, 0, 0], [0, 0, 0, 0, 1, 1, 0, 0]]
        rise = [[0, 0, 0, 0, 1, 0, 0, 0], [0, 0, -1, 0, 0, 0, 1, 0], [0, 0, 0, 0, 0, 0, 1, 0], [0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 1, 0], [0] * 8]
        C.update(t_up=up, sway=[(drift[q][f], 0, rise[q][f]) for q in range(NPAD)] + [(0, 0, 0)] * NANT,
                 curl_r=13.0 * k, curl_l=9.0 * (1 - math.cos(ph - 0.9)) / 2 - 9.0 * (1 - math.cos(-0.9)) / 2, hang=(0.05 * s, 0.0), leaves=("idle", f))
    elif anim == "walk":
        bob = W_BOB[f]
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3], STEP_UP["l"])
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], STEP_UP["r"])
        lean = 6.0 * s
        C.update(b=(0.046 * s, 0.0, px_up(bob)), p_roll=lean, p_yaw=4.0 * s, yaw=-6.0 * s, roll=-1.5 * s, pitch=1.5 - 1.5 * math.cos(2 * ph),
                 hr=HR0 + (0.0, 0.090 * math.cos(ph - 0.5) - 0.090 * math.cos(-0.5), 0.030 * math.sin(ph - 0.6) - 0.030 * math.sin(-0.6)),
                 hl=HL0 + (0.0, -0.150 * math.cos(ph - 0.6) + 0.150 * math.cos(-0.6), 0.020 * (1 - c)),
                 curl_r=8.0 * (1 - math.cos(ph)) / 2, curl_l=8.0 * (1 - math.cos(ph)) / 2,
                 # the crown is still going the old way when the trunk has turned: it swings late, and it dips after each plant
                 sway=lags(lambda lg, k: (3.6 * (math.sin(ph - lg) - s), 1.6 * (math.cos(2 * ph - lg) - 0.6), 1.3 * math.cos(2 * ph - 0.6 - lg) - 0.4)),
                 hang=(0.16 * math.sin(ph - 1.2), 0.0), feet=(fl, fr))
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        k = ATT[f]
        sw = k["sway"]
        C.update(b=(0.0, k["by"], px_up(k["bz"])), pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"], ax_r=k["ax_r"], pl_r=k["pl_r"], pole_r=k["pole_r"],
                 curl_r=k["curl_r"], spl_r=k.get("spl", 1.0), maw=k.get("maw", 0.0), hl=np.array(k["hl"], dtype=float), floor=SLAM_FLOOR,
                 sway=lags(lambda lg, q: (sw[0], sw[1] * (0.6 + 0.4 * lg), sw[2] * (0.6 + 0.4 * lg))), dust=k.get("dust", 0),
                 hang=(0.0, [0, 0.05, 0.16, -0.30, -0.12, 0.06, 0.04][f]))
        if "leaves" in k:
            C["leaves"] = ("shake", k["leaves"])
        if "hr" in k:
            C["hr"] = np.array(k["hr"], dtype=float)
        if "hr_w" in k:
            C["hr_w"] = np.array(k["hr_w"], dtype=float)
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        i = f
        C.update(b=(0.0, [0, 0.02, 0.02, 0.0, 0.0, 0.0, 0.0, 0.0][i], px_up(D_DOWN[i])), p_roll=[0, 0, 2, -3, -7, -9, -9, -9][i],
                 pitch=[0, -7, -4, 0, 0, 0, 0, 0][i], roll=[0, 3, 11, 0, 0, 0, 0, 0][i], fall=float(f) if f >= 3 else 0.0,
                 eyes="dim" if f == 1 else "off", maw=[0, 0.5, 0.6, 0.5, 0.45, 0.4, 0.4, 0.4][i], tear=[0, 0.35, 0.75, 1, 1, 1, 1, 1][i],
                 hr=HR0 + [(0, 0, 0), (-0.06, 0.06, 0.12), (-0.04, 0.02, 0.02)][min(i, 2)], hl=HL0 + [(0, 0, 0), (0.05, 0.04, 0.08), (0.10, 0.02, 0.10)][min(i, 2)],
                 curl_r=[0, -8, 10, 20, 26, 30, 30, 30][i], curl_l=[0, -6, 6, 14, 20, 24, 24, 24][i],
                 sway=lags(lambda lg, q: ([0, -2, -3, 0, 0, 0, 0, 0][i], 0, [0, -1, 1, 0, 0, 0, 0, 0][i])),
                 squash=[0, 0, 0, 0, 0.0, 1.0, 1.0, 1.0][i], leaves=("fall", f) if f < 6 else ("lie", 6),
                 dust={4: 1, 5: 2}.get(f, 0), dustc=(0.55, -0.05), chips=f if f in (3, 4) else 0)
    elif anim == "weave":
        weave_channels(C, f)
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
    return T(np.asarray(S, dtype=float)) @ R4(aim((0, 0, -1), (0, -1, 0), np.asarray(E, dtype=float) - np.asarray(S, dtype=float), ref))


TINY = S4(1e-3, 1e-3, 1e-3)


def raise_by(Mloc, name, ROOT, floor):
    """How far (model units, up) a foot or a hand must be raised as a whole so that nothing of it is drawn below the row
    it may reach: a part near the camera keeps its shape instead of being pressed flat on that row."""
    P = xform(ROOT, xform(Mloc, PARTS[PN[name]]["V"]))
    low = (BOT_ROW + floor - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


def pad_shift(d):
    """A displacement in the world, made whole pixels on the screen (its depth is kept as it is)."""
    nx, ny = round(S_PX * float(d[0])), round(S_PX * float(d @ UPV))
    return np.array([nx / S_PX, 0.0, 0.0]) + UPV * (ny / S_PX) + VIEW * float(d @ VIEW)


PAD_C = [p["c"] for p in PADS] + [a["c"] for a in ANTS]


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg)) @ T((0.0, ROOT_Y, 0.0))
    R3 = ROOT[:3, :3]
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T((0, 0, -Z_WAIST))
    fall = C["fall"]
    if fall > 0:              # the top half: it goes over about the hinge of the split, on its left, rolling as it goes
        i = int(fall)
        e = D_HINGE[i]
        hg = xform(Pm, HINGE0) * (1 - e) + HINGE1 * e
        B = T(hg) @ R4(rot("z", 8.0 * e) @ rot("y", D_ROLL[i])) @ T((0.150, 0, 0)) @ R4(rot("z", D_TURN[i])) @ T((-0.150, 0, 0)) @ T(-HINGE0)
    M = {"B": B, "P": Pm, "LO": Pm if fall else Pm @ T((0, 0, BRK)) @ TINY, "HI": B if fall else B @ T((0, 0, BRK)) @ TINY}
    M["LIP"] = B @ T((0.0, 0.0, -0.075 * max(C["maw"], 0.0)))

    # ---- arms and hands
    sho = {"r": xform(B, SHO_R), "l": xform(B, SHO_L)}
    if fall > 0:
        i = int(fall)
        t = [0, 0, 0, 0.25, 0.75, 1.0, 1.0, 1.0][i]
        hand = {"r": lerp(xform(Pm, HR0 + (-0.04, 0.02, 0.02)), (0.900, -0.560, 0.070), t), "l": lerp(xform(Pm, HL0 + (0.10, 0.02, 0.10)), (1.080, 0.480, 0.060), t)}
        axw = {"r": unitv(lerp((-0.10, -0.42, 0.90), (0.35, -0.90, 0.02), t)), "l": unitv(lerp((0.02, -0.22, -1.0), (0.80, 0.55, 0.02), t))}
        plw = {"r": lerp((0.10, -0.90, -0.30), (0.0, 0.05, 1.0), t), "l": lerp((-0.35, 0.80, 0.0), (0.0, 0.0, 1.0), t)}
        polw = {"r": (0.2, -0.3, 0.9), "l": (0.3, 0.9, 0.35)}
    else:
        hand = {n_: xform(B, C["h" + n_]) if C[f"h{n_}_w"] is None else np.array(C[f"h{n_}_w"], dtype=float) for n_ in ("r", "l")}
        inw = {n_: C[f"h{n_}_w"] is None for n_ in ("r", "l")}
        axw = {n_: (B[:3, :3] @ unitv(C["ax_" + n_])) if inw[n_] else unitv(C["ax_" + n_]) for n_ in ("r", "l")}
        plw = {n_: (B[:3, :3] @ unitv(C["pl_" + n_])) if inw[n_] else unitv(C["pl_" + n_]) for n_ in ("r", "l")}
        polw = {n_: B[:3, :3] @ np.array(C["pole_" + n_], dtype=float) for n_ in ("r", "l")}
    reach = {}
    for n_, l1, l2 in (("r", UA_R, FA_R), ("l", UA_L, FA_L)):
        tgt = hand[n_]
        for _try in range(2):
            El, Hd = ik2(sho[n_], tgt, l1, l2, polw[n_])
            Hm = T(Hd) @ R4(aim((0, 0, -1), (0, -1, 0), axw[n_], plw[n_]))
            fm = {}
            for q, (bx, sp, L_, cu) in enumerate(FING):
                m_ = -1.0 if n_ == "r" else 1.0
                k_ = HAND_K[n_]
                fm[q] = Hm @ T((m_ * bx * k_, -0.004 * (q == 3), -0.075 * k_ * (1.0 if q < 3 else 0.55))) @ R4(rot("y", -m_ * sp * C["spl_" + n_]) @ rot("x", -(C["curl_" + n_] + cu)))
            up_ = max(raise_by(Hm, f"palm_{n_}", ROOT, C["floor"]), max(raise_by(fm[q], f"fing_{n_}{q}", ROOT, C["floor"]) for q in fm)) if not fall else 0.0
            if up_ <= 0 or _try:
                break
            tgt = tgt + np.array([0.0, 0.0, up_])
        M[f"ua_{n_}"], M[f"fa_{n_}"], M[f"hand_{n_}"] = limb_m(sho[n_], El), limb_m(El, Hd), Hm
        for q in fm:
            M[f"fing_{n_}{q}"] = fm[q]
        reach[n_] = Hd
    # ---- legs
    for n_, sgn, ft, hipv in (("l", 1.0, C["feet"][0], HIP_L), ("r", -1.0, C["feet"][1], HIP_R)):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        Fm = T((0.0, 0.0, raise_by(Fm, f"foot_{n_}", ROOT, C["floor"]))) @ Fm
        hip = xform(Pm, hipv)
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * 0.80, -0.75, 0.10))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm
    # ---- moss hangs straight down from what it hangs on
    sh_ = np.eye(4)
    sh_[0, 2], sh_[1, 2] = -C["hang"][0], -C["hang"][1]
    for nm, m_, p_, _ in HANGS:
        if fall > 1 or m_ == "LIP" and abs(C["pitch"]) < 0.01 and abs(C["roll"]) < 0.01:
            M["hang_" + nm] = M[m_] @ T(p_) if m_ != "LIP" else M[m_] @ T((0, 0, 0.602)) @ sh_ @ T((0, 0, -0.602))
        elif m_ == "LIP":
            q0 = xform(M[m_], (0.0, -0.26, 0.602))
            M["hang_" + nm] = T(q0) @ R4(rot("z", C["yaw"] + C["p_yaw"])) @ sh_ @ T((0.0, 0.26, -0.602))
        else:
            M["hang_" + nm] = T(xform(M[m_], p_)) @ sh_
    wv = C["weave"]
    if wv:
        weave_matrices(M, wv)

    # ---- where each slab of the crown has got to: whole pixels on the screen
    W = np.zeros((NV_ALL, 3))
    shift = np.zeros(3)
    if fall > 0:
        e_ = ease(D_HINGE[int(fall)])
        shift = np.array([SLIDE.get(view_deg, 0.0) * e_, SINK.get(view_deg, 0.0) * e_, 0.0])
    pd, squ = [], C["squash"]
    for k in range(NPAD + NANT):
        c0 = PAD_C[k]
        d = xform(B, c0) - c0
        if fall > 0 and k < NPAD:
            t = D_PAD[int(fall)]
            st_ = xform(Pm, c0 + (0.16, 0.0, 0.0))
            p_ = st_ * (1 - t) + np.array(PAD_HEAP[k]) * t
            p_[2] = st_[2] + (PAD_HEAP[k][2] - st_[2]) * t * t
            d = p_ - c0
        sx, sy, sz = C["sway"][k]
        d = R3 @ (d + np.array([sx / S_PX, -sy / S_PX, px_up(sz)])) + shift
        pd.append(pad_shift(d))
    for p in PARTS:
        V, sl_ = p["V"], slice(p["off"], p["off"] + len(p["V"]))
        at = p["at"]
        if at == "strand":
            W[sl_] = xform(ROOT, weave_strand(p["k"], wv)) if wv else xform(ROOT, np.zeros((len(V), 3)) + (0.0, 0.0, 0.3))
            continue
        if at == "pad":
            k = p["k"]
            Vr = xform(ROOT, V)
            q = 1.0
            if squ and p["name"].startswith("pad"):
                c_ = xform(ROOT, PAD_C[k])
                Vr = c_ + (Vr - c_) * (1.06, 1.06, 0.80)
            if wv:
                q = wv["pads"][k] if k < NPAD else 1.0
                c_ = xform(ROOT, PAD_C[k])
                Vr = c_ + (Vr - c_) * max(q, 1e-3)
            W[sl_] = Vr + pd[k]
            continue
        if at == "bough":
            Vb = xform(ROOT, xform(B, V))
            if fall > 0:
                Vb = Vb + shift
            Vp = xform(ROOT, V) + pd[p["k"]]
            w = p["w"][:, None]
            if fall > 0 and p["k"] >= NPAD:       # the dead boughs go over with the trunk, stiff
                w = w * 0.0
            elif fall > 0:
                w = w * w
            Vr = Vb * (1 - w) + Vp * w
            if wv:
                q = wv["boughs"] if p["k"] < NPAD else wv["antlers"]
                base = xform(ROOT, xform(B, np.array([0.0, 0.05, 1.12])))
                Vr = base + (Vr - base) * max(q, 1e-3)
            W[sl_] = Vr
            continue
        if at == "skin" and not (fall and p["name"].startswith("trunk")):
            w = p["w"][:, None]
            if fall:
                w = (V[:, 2:3].mean() > BRK) * np.ones_like(w)
            Vr = xform(M["P"], V) * (1 - w) + xform(M["B"], V) * w
        elif at == "skin":
            Vr = xform(M["P"] @ T((0, 0, 0.35)) @ TINY, V)
        else:
            Vr = xform(M[p["m"]], V)
        if wv:
            Vr = weave_part(p, V, Vr, wv)
        if fall > 0:
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        W[sl_] = xform(ROOT, Vr) + shift
    over = (BOT_ROW + C["floor"] - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    lo = float(over.min())
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Mw = {k: ROOT @ v for k, v in M.items()}

    # ---- effects: points in the world, drawn as small clusters of hard pixels
    fx = []       # (point, colour key, shape)

    def dust(cen, n_, r0, kd):
        for i in range(n_):
            if kd == 3 and i % 2:
                continue
            a = 2 * math.pi * (i + 0.9 * hash1(i + 3 + n_)) / n_
            r = r0 * (0.70 + 0.42 * kd) * (0.30 + 1.05 * hash1(i + 17 + n_))
            z = (0.0, 0.03, 0.07)[kd - 1] * (1 + hash1(i + 29)) if i % 3 == 0 else 0.0
            fx.append((cen + (r * math.cos(a), r * math.sin(a) * 1.2, z), "dust" if i % 4 else "chipdk", (4 if i % 3 == 0 else 3) if kd < 3 and i % 4 and r < 1.0 * r0 else 2))

    if C["dust"]:
        if C["dustc"] is None:        # the blow: dust and grit on the ground about the claws
            dust(xform(ROOT, np.array([reach["r"][0], reach["r"][1] - 0.12, 0.0])), 30, 0.23, C["dust"])
        else:                         # the trunk coming down
            dust(xform(ROOT, np.array([C["dustc"][0], C["dustc"][1], 0.0])) + shift, 40, 0.50, C["dust"])
    if C["chips"]:                    # splinters thrown out of the break
        t = float(C["chips"]) - 2.0
        O = xform(ROOT @ Pm, np.array([0.0, 0.0, BRK]))
        for i in range(14):
            a = 2 * math.pi * (i + 0.6 * hash1(i + 121)) / 14
            d_ = (0.30 + 0.16 * hash1(i + 133)) * (0.55 + 0.45 * t)
            fx.append((O + (d_ * math.cos(a), d_ * math.sin(a), (0.16 + 0.20 * hash1(i + 147)) * t - 0.10 * t * t), ("chip", "raw", "chipdk")[i % 3], 2 if i % 3 else 1))
    lv = C["leaves"]
    if lv:
        fx += leaf_fx(lv, ROOT, pd, shift)
    return dict(view=view_deg, W=W, C=C, M=Mw, fx=fx, reach=reach, lo=lo,
                eyes=[xform(Mw["B"], e) + (shift if fall else 0.0) for e in (EYES if sum(q > 0 for q in EYES_ON.get(view_deg, (2, 2))) == 2 else EYES_SIDE)],
                face_n=[unitv(Mw["B"][:3, :3] @ np.array([_s * math.sin(math.radians(21)), -math.cos(math.radians(21)), 0.0])) for _s in (-1, 1)],
                pelvis=xform(ROOT @ Pm, (0.0, 0.0, Z_HIP)))


def leaf_fx(lv, ROOT, pd, shift):
    kind, f = lv
    out = []
    if kind == "idle":            # one leaf lets go of the big slab and swings down to its feet (1..6)
        if 1 <= f <= 6:
            t = (f - 1) / 5.0
            p = np.array([0.600, -0.260, 1.180 * (1 - t) + 0.02 * t]) + (0.050 * math.sin(f * 1.7), 0.0, 0.0)
            out.append((xform(ROOT, p), "leaf", 2 if f % 2 else 1))
            if f % 2 == 0:
                out.append((xform(ROOT, p) - UPV / S_PX, "leaf", 1))
    elif kind == "shake":         # the blow shakes a few loose
        for i in range(9):
            a = 2 * math.pi * hash1(i + 201)
            r = 0.20 + 0.30 * hash1(i + 211)
            z = 1.10 + 0.25 * hash1(i + 221) - (0.10 + 0.26 * hash1(i + 231)) * f ** 1.35
            if f == 3 and i % 3 == 0:
                continue
            out.append((xform(ROOT, np.array([0.22 + r * math.cos(a) * (1 + 0.18 * f), -0.20 + r * math.sin(a) * (1 + 0.18 * f), max(z, 0.02)])), ("leaf", "leafdk", "dead")[i % 3], 2))
    elif kind in ("fall", "lie"):
        for i in range(38):
            g0 = hash1(i + 301) * 1.6
            a = 2 * math.pi * hash1(i + 311)
            r = 0.15 + 0.42 * hash1(i + 321)
            t = f - g0
            if t < 0.6:
                continue
            q = min(1.0, t / 4.0)
            x = 0.20 + 0.62 * q + r * math.cos(a) * (0.7 + 0.5 * q)
            y = r * math.sin(a) * (0.8 + 0.7 * q)
            z = 1.35 * (1 - q * q) * (0.75 + 0.4 * hash1(i + 331))
            if kind == "lie" or z <= 0.02:
                x, y, z = 0.82 + r * math.cos(a) * 1.35, r * math.sin(a) * 1.7, 0.0
            out.append((xform(ROOT, np.array([x, y, z])) + shift, ("leaf", "leafdk", "dead", "leafdk", "deadlt")[i % 5], 2 if i % 2 else 3))
    elif kind == "roar":
        for i in range(12):
            a = 2 * math.pi * hash1(i + 401)
            t = (f + hash1(i + 411) * 3.0) % 3.0
            r = 0.34 + 0.12 * t + 0.16 * hash1(i + 421)
            out.append((xform(ROOT, np.array([0.12 + r * math.cos(a), r * math.sin(a) * 0.7, 1.52 - 0.13 * t * (1 + hash1(i + 431)) + 0.25 * hash1(i + 441)])), ("leaf", "leafdk", "dead")[i % 3], 2))
    return out


def seat_heap(view_deg):
    """Measure, for this view (AY is set), what centres the heap in the cell and puts its lowest point on the ground row."""
    SLIDE[view_deg] = SINK[view_deg] = 0.0
    P = pose("death", FRAMES - 1, view_deg)
    SLIDE[view_deg] = -float(P["W"][:, 0].min() + P["W"][:, 0].max()) / 2
    SINK[view_deg] = -P["lo"] / math.sin(ELEV)       # (lo: its lowest point against the ground row, before anything was held on it)


# ---- THE ENTRANCE (facing s). Thirteen roots creep in over the floor from every side, climb, twist round each other, and
# close into the trunk; two more pairs swing out and become the arms. h = how high they reach; rho = how wide the column
# stands (x the trunk's own outline); th = how thick the roots are; out = how far out on the floor they start; core / bark =
# how much of the trunk stands inside them; arm = how thick the arms have grown; hand, legs, bough, pads = likewise.
_W = [
    #  h     rho    th    out   core  arm   hand  legs  bough pads  n
    (0.30,  0.60,  1.05, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 4),       # 0 four thick ends arch up and grip each other
    (0.58,  0.52,  1.05, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 7),       # 1 more of them, coiling
    (0.94,  0.56,  1.00, 1.00, 0.34, 0.00, 0.00, 0.00, 0.00, 0.00, 13),      # 2 a twisting column
    (1.34,  0.62,  1.00, 1.00, 0.42, 0.00, 0.00, 0.00, 0.00, 0.00, 13),      # 3 taller than the trunk will be
    (1.38,  0.74,  1.00, 1.00, 0.52, 0.45, 0.00, 0.00, 0.00, 0.00, 13),      # 4 two bundles swing out
    (1.36,  0.86,  1.00, 1.00, 0.68, 0.62, 0.85, 0.00, 0.00, 0.00, 13),      # 5 the arms reach wide, the claws spread
    (1.30,  0.95,  0.78, 1.00, 0.93, 0.88, 1.00, 0.55, 0.00, 0.00, 13),      # 6 the gaps close
    (1.20,  0.93,  0.48, 0.66, 1.00, 1.00, 1.00, 0.85, 0.86, 0.00, 13),      # 7 bare boughs shoot out of the top
    (0.60,  0.90,  0.30, 0.42, 1.00, 1.00, 1.00, 1.00, 1.00, 0.58, 13),      # 8 leaves burst from them
] + [(0.0, 0.0, 0.0, 0.0, 1.00, 1.00, 1.00, 1.00, 1.00, p, 0) for p in (1.13, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0)]
_WK = ("h", "rho", "th", "out", "core", "arm", "hand", "legs", "bough", "pads", "n")
# the arms and the body: wrists (trunk space), which way the hands point, claws' curl and spread; pitch, roll, up (px)
_WP = {
    4: dict(hr=(-0.560, -0.040, 1.480), hl=(0.540, -0.040, 1.440), axr=(-0.5, 0, 0.8), axl=(0.5, 0, 0.8), curl=0, spl=1.0),
    5: dict(hr=(-0.840, -0.080, 1.320), hl=(0.800, -0.080, 1.270), axr=(-0.60, -0.2, 0.78), axl=(0.60, -0.2, 0.78), curl=-10, spl=1.45),
    6: dict(hr=(-0.860, -0.110, 1.190), hl=(0.810, -0.110, 1.140), axr=(-0.66, -0.25, 0.68), axl=(0.66, -0.25, 0.68), curl=-4, spl=1.35),
    7: dict(hr=(-0.870, -0.150, 1.000), hl=(0.790, -0.150, 0.930), axr=(-0.74, -0.30, 0.30), axl=(0.74, -0.30, 0.25), curl=4, spl=1.15, up=1),
    8: dict(hr=(-0.860, -0.170, 0.860), hl=(0.720, -0.160, 0.760), axr=(-0.70, -0.35, -0.30), axl=(0.55, -0.30, -0.55), curl=8, spl=1.0),
    9: dict(hr=(-0.820, -0.180, 0.800), hl=(0.650, -0.150, 0.620), axr=(-0.50, -0.38, -0.60), axl=(0.30, -0.25, -0.85), curl=10, spl=1.0, up=1),
    10: dict(hr=(-0.790, -0.170, 0.760), hl=(0.600, -0.140, 0.500), axr=(-0.40, -0.38, -0.78), axl=(0.15, -0.22, -0.95), curl=8, spl=1.0, pitch=2),
    11: dict(hr=(-0.790, -0.170, 0.770), hl=(0.600, -0.140, 0.500), axr=(-0.40, -0.38, -0.78), axl=(0.15, -0.22, -0.95), curl=12, spl=1.0, pitch=2),
    12: dict(hr=(-0.840, 0.000, 1.200), hl=(0.780, 0.000, 1.120), axr=(-0.55, -0.15, 0.80), axl=(0.55, -0.15, 0.80), curl=6, spl=1.2, pitch=-8, maw=0.35, up=1, sw=(0, -2, 0)),
    13: dict(hr=(-0.870, -0.100, 1.130), hl=(0.800, -0.100, 1.060), axr=(-0.62, -0.28, 0.72), axl=(0.62, -0.28, 0.72), curl=2, spl=1.45, pitch=1, maw=1.0),
    16: dict(hr=(-0.800, -0.160, 0.830), hl=(0.660, -0.140, 0.560), axr=(-0.45, -0.36, -0.55), axl=(0.25, -0.22, -0.88), curl=4, spl=1.05, pitch=1, maw=0.25, sw=(0, 0, -1)),
}
_WP[14] = dict(_WP[13], hr=(-0.870, -0.100, 1.148), hl=(0.800, -0.100, 1.042))
_WP[15] = dict(_WP[13], hr=(-0.855, -0.100, 1.130), hl=(0.785, -0.100, 1.060))
_SHAKE = [((1, 0, 0), (-1, 0, 0), (0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)),          # the roar: every slab shaken a whole pixel, each its own way
          ((-1, 0, 0), (0, 0, 1), (1, 0, 0), (0, 0, -1), (1, 0, 0), (0, 0, 1)),
          ((0, 0, 1), (1, 0, 0), (-1, 0, 0), (-1, 0, 0), (0, 0, 0), (1, 0, 0))]
W_FACE, W_TRIM = 10, 9                    # the frame the face has sunk in by; the shelves, the rim's moss and the axe


def weave_channels(C, f):
    if f == WEAVE_N - 1:
        return
    wv = dict(zip(_WK, _W[f]), f=f)
    wv["bark"], wv["boughs"], wv["antlers"] = wv["core"], wv["bough"], wv["bough"]
    wv["pads"] = [max(0.0, wv["pads"] * (1.0 if f != 8 else (0.85, 1.15, 0.7, 1.05, 0.9, 0.5)[k])) for k in range(NPAD)]
    C["weave"] = wv
    C["floor"] = 4
    C["maw"] = -1.0 if f < W_FACE else 0.0
    C["eyes"] = "on" if f >= 11 else "off"
    k = _WP.get(f)
    if k:
        C.update(hr=np.array(k["hr"]), hl=np.array(k["hl"]), ax_r=k["axr"], ax_l=k["axl"], curl_r=k["curl"], curl_l=k["curl"], spl_r=k["spl"], spl_l=k["spl"],
                 pitch=k.get("pitch", 0.0), t_up=k.get("up", 0))
        up_ = max(0.0, min(1.0, (k["hr"][2] - 0.70) / 0.35))          # a raised arm bends at a low elbow, palm to the front; a hanging one the other way
        C["pole_r"], C["pole_l"] = tuple(lerp((-0.90, 0.30, 0.75), (-0.55, 0.25, -0.75), up_)), tuple(lerp((0.95, 0.40, 0.10), (0.55, 0.25, -0.75), up_))
        C["pl_r"], C["pl_l"] = tuple(lerp((0.40, 0.70, -0.30), (0.15, -0.95, -0.15), up_)), tuple(lerp((-0.35, 0.80, 0.0), (-0.15, -0.95, -0.15), up_))
        if "maw" in k:
            C["maw"] = k["maw"]
        if "sw" in k:
            C["sway"] = lags(lambda lg, q: k["sw"])
    if 13 <= f <= 15:
        C["sway"] = list(_SHAKE[f - 13]) + [(0, 0, 0)] * NANT
        C["leaves"] = ("roar", f - 13)
    if f in (8, 9):
        C["leaves"] = ("roar", f - 8)


def weave_matrices(M, wv):
    g, gh, gl = max(wv["arm"], 1e-3), max(wv["hand"], 1e-3), max(wv["legs"], 1e-3)
    wv["bones"] = {n_: (M[f"ua_{n_}"][:3, 3].copy(), M[f"fa_{n_}"][:3, 3].copy(), M[f"hand_{n_}"][:3, 3].copy(), M[f"hand_{n_}"][:3, :3] @ np.array([0, 0, -1.0])) for n_ in ("r", "l")}
    for n_ in ("r", "l"):
        for q in ("ua_", "fa_"):
            M[q + n_] = M[q + n_] @ S4(g, g, 1.0 if wv["arm"] else 1e-3)
        M["hand_" + n_] = M["hand_" + n_] @ S4(gh, gh, gh)
        for q in range(len(FING)):
            M[f"fing_{n_}{q}"] = M[f"fing_{n_}{q}"] @ S4(gh, gh, gh)
        for q in ("th_", "sh_", "foot_"):
            M[q + n_] = M[q + n_] @ S4(gl, gl, gl)


W_AZ = [-100, 24, 158, 78, -42, -155, 118, -14, 52, -128, 6, -72, 100]          # where each root comes from, degrees from the front, + = its left; the order they climb in
W_TURN = [1, -1, 1, -1, 1, -1, 1, 1, -1, 1, 1, -1, -1]                        # and which way round it goes


def _smooth(P, n):
    for _ in range(n):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return P


def _resample(P, R, n):
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, P[:, c]) for c in range(3)], 1), np.interp(t, d, R)


def weave_strand(k, wv):
    """The vertices of root k this frame (its own ground space)."""
    n = STR_SEC
    f = wv["f"]
    if k < NCOL:
        if k >= wv["n"]:
            return np.zeros((n * STR_SEG + 2, 3)) + (0.0, 0.0, 0.3)
        az, sg = math.radians(W_AZ[k]), W_TURN[k]
        front = max(0.0, math.cos(az))
        r_out = (0.660 - 0.330 * front ** 1.5) * (0.92 + 0.10 * hash1(k * 3 + 70)) * wv["out"]
        nf = 18
        t = np.linspace(0, 1, nf)
        r_in = 0.215 * (0.6 + 0.5 * wv["rho"])
        rr = r_out * (1 - t) + min(r_in, 0.9 * r_out) * t
        aa = az + 0.16 * np.sin(5.0 * t + k * 1.9) * (1 - t) * (1 if k % 2 else -1)
        th0 = 0.058 * wv["th"]
        Pf = np.stack([rr * np.sin(aa), -rr * np.cos(aa) - 0.10 * (1 - t), th0 * (0.25 + 0.35 * t) + 0.045 * np.sin(np.pi * t) ** 2 * wv["th"]], 1)
        h = wv["h"] * (0.82 + 0.24 * hash1(k * 5 + 3))
        nc = 40
        s = np.linspace(0.03, 1, nc)
        z = 0.07 + (h - 0.07) * s
        if f <= 1:             # not a column yet: they arch over and take hold of each other
            rho = r_in * (1 - (1.55 if f == 0 else 1.05) * s ** 1.8) + (0.02 if f else 0.0)
            turn = (0.9 if f == 0 else 2.0) * s
        else:
            prof = np.array([tprof(max(q, 0.30))[0] for q in z])
            top = np.clip((z - 1.10) / 0.45, 0, 1)
            rho = prof * wv["rho"] * (1 - 0.15 * top) + 0.055 * np.clip(0.30 - z, 0, 1) / 0.3
            rho = np.where(z > 1.10, np.interp(1.10, z, rho) * (1 - 0.72 * top) if f <= 3 else np.interp(1.10, z, rho) * (1 - 0.40 * top), rho)
            turn = (2.7 + 0.5 * hash1(k + 40)) * (z - 0.07) + 0.12 * np.sin(z * 9 + k)
        a = az + sg * turn
        Pc = np.stack([rho * np.sin(a), -rho * 0.88 * np.cos(a), z], 1)
        P = _smooth(np.concatenate([Pf, Pc]), 3)
        ss = np.concatenate([np.zeros(nf), s])
        R = wv["th"] * (0.058 - 0.034 * ss ** 1.5) * (0.92 + 0.16 * hash1(k + 9))
        R[-6:] *= np.linspace(1.0, 0.25, 6)
        R[:nf] *= 0.46 + 0.54 * np.linspace(0, 1, nf) ** 0.7           # they come in thin over the floor and swell as they rise
        R *= 1 + 0.10 * np.sin(np.arange(len(R)) * 0.9 + k)
    else:                      # a pair for each arm: out of the column, round the bones, past the wrist
        if not 4 <= f <= 6:
            return np.zeros((n * STR_SEG + 2, 3)) + (0.0, 0.0, 0.3)
        side = "r" if k < NCOL + 2 else "l"
        S, E, Wr, ax = wv["bones"][side]
        ph = math.pi * (k % 2)
        root = np.array([0.30 * S[0], 0.02, 0.62])
        tip = Wr + ax * (0.20 if f == 4 else 0.02)
        B_ = np.array(catmull([tuple(root), tuple(S * (0.8, 1, 1)), tuple(E), tuple(Wr), tuple(tip)], 11))
        B_ = _smooth(B_, 2)
        s = np.linspace(0, 1, len(B_))
        t_ = np.gradient(B_, axis=0)
        t_ /= np.maximum(np.linalg.norm(t_, axis=1, keepdims=True), 1e-9)
        sd = np.cross(t_, np.array([0.0, 1.0, 0.0]))
        sd /= np.maximum(np.linalg.norm(sd, axis=1, keepdims=True), 1e-9)
        nn = np.cross(sd, t_)
        a = ph + 7.5 * s
        off = {4: 0.058, 5: 0.066, 6: 0.070}[f] * (1 - 0.45 * s)
        P = B_ + sd * (off * np.cos(a))[:, None] + nn * (off * np.sin(a))[:, None]
        R = {4: 0.052, 5: 0.046, 6: 0.032}[f] * (1 - 0.50 * s)
        R[-5:] *= np.linspace(1.0, 0.3, 5)
    P, R = _resample(P, R, n)
    tn = np.gradient(P, axis=0)
    tn /= np.maximum(np.linalg.norm(tn, axis=1, keepdims=True), 1e-9)
    side_ = np.cross(tn[0], [0.0, 0.0, 1.0] if abs(tn[0][2]) < 0.9 else [0.0, 1.0, 0.0])
    out = []
    ca, sa = np.cos(2 * np.pi * np.arange(STR_SEG) / STR_SEG), np.sin(2 * np.pi * np.arange(STR_SEG) / STR_SEG)
    for i in range(n):
        side_ = unitv(side_ - tn[i] * float(side_ @ tn[i]))
        nr = np.cross(side_, tn[i])
        out.append(P[i] + R[i] * (np.outer(ca, side_) + np.outer(sa, nr)))
    return np.concatenate(out + [P[:1], P[-1:]])


def weave_part(p, V, Vr, wv):
    """What of the treant itself stands inside the roots this frame."""
    nm, f = p["name"], wv["f"]
    gone = np.zeros_like(Vr) + (0.0, 0.0, 0.45)
    if nm == "trunk":
        g = wv["core"]
        if g <= 0:
            return gone
        zs = min(1.0, max(0.3, (wv["h"] - 0.20) / 1.25)) if f <= 4 else 0.94 if f == 5 else 1.0
        return Vr * (g, g, zs)
    if nm.startswith("rim_"):
        return Vr if f >= 7 else gone
    if nm.startswith("skirt_"):
        return Vr if f >= 6 else gone
    if nm.startswith("sho_"):
        return Vr if f >= 7 else Vr * (0.80, 0.80, 1.0) if f == 6 else gone
    if nm in ("lip", "nose", "hang_beard", "beard") or nm[:4] in ("brow", "sock", "chee", "lid_"):
        return Vr if f >= W_FACE else gone
    if nm[:4] in ("fung", "axeh", "moss"):
        return Vr if f >= W_TRIM else gone
    return Vr


# ---- the fit: facing south, standing, the top of the figure lands on row TOP_ROW + 1 and its lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
_STR = np.concatenate([np.full(len(p["V"]), p["at"] == "strand") for p in PARTS])


def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    W = pose("idle", 0, 0)["W"][~_STR]
    top = (W @ UPV).max()
    bot = (W @ UPV).min()
    own = (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)
    S_PX = float(arg("--scale", own))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()                       # (the pose uses pixel offsets: fit again at the fitted scale)
for _, _d in ALL_DIRS:
    AY = -1e5
    _P = pose("idle", 0, _d)
    EYES_ON[_d] = [2 if n_ @ VIEW > 0.52 else 1 if n_ @ VIEW > 0.12 else 0 for n_ in _P["face_n"]]
    if sum(q_ > 0 for q_ in EYES_ON[_d]) == 1:
        EYES_ON[_d] = [3 if q_ else 0 for q_ in EYES_ON[_d]]
_fit()
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); "
      f"scale {S_PX:.2f} px/unit, origin row {AY:.2f}; eyes (right, left) show in {EYES_ON}")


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


_PADG = [f"pad{_k}" for _k in range(NPAD)]
_STRG = [f"str{_k}" for _k in range(NSTR)]
for _s in ("r", "l"):
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.045)
    _gap("skirt", f"thigh_{_s}", 0.025)
    _gap("skirt", f"shin_{_s}", 0.025)
    _gap("trunk", f"thigh_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.060)
    _gap(f"arm_{_s}f", f"hand_{_s}", 0.050)
    for _t in ("thigh", "shin", "foot"):
        for _q in ("r", "l"):
            _gap(f"{_t}_{_q}", f"arm_{_s}f", 0.030)
            _gap(f"{_t}_{_q}", f"hand_{_s}", 0.030)
    for _t in ("trunk", "face", "skirt"):
        _gap(_t, f"arm_{_s}u", 0.012, both=False)
        _gap(_t, f"arm_{_s}f", 0.010, both=False)
        _gap(_t, f"hand_{_s}", 0.012, both=False)
        _gap(f"arm_{_s}u", _t, 0.050, both=False)
_gap("trunk", "skirt", 0.026)
_gap("trunk", "face", 0.030)
_gap("trunk", "bough", 0.060)
_gap("trunk", "axe", 0.012)
_gap("trunk", "fung", 0.020)
for _a in _PADG:
    for _b in _PADG:
        if _a != _b:
            _gap(_a, _b, 0.050)
    for _b in ("bough", "antler", "trunk"):
        _gap(_a, _b, 0.040)
for _a in _STRG:
    for _b in _STRG:
        if _a != _b:
            _gap(_a, _b, 0.014)
for _g in GROUPS:                             # moss, the shelves and the axe are too thin to give up pixels to a line
    for _t in ("moss", "fung", "axe"):
        if _g != _t:
            _gap(_t, _g, 9.0, both=False)
    if _g != "moss":
        _gap(_g, "moss", 0.035, both=False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
SHADE = float(arg("--shade", 0.40))       # how much darker a cast shadow makes the light on a surface
CAST_ON = "--no-cast" not in ARGV
SHAPES = {1: ((0, 0),), 2: ((0, 0), (1, 0)), 3: ((0, 0), (1, 0), (0, 1), (1, 1)), 4: ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (1, -1))}
LEAFG = np.array([g.startswith("pad") for g in GROUPS])


EYE_STAMP = {     # (state, how wide the view shows it) -> pixels, x counted outwards from the nose
    ("on", 2): ((0, 0, C_EYE), (1, 0, C_EYE), (0, 1, C_EYE), (1, 1, C_EYE), (2, 0, C_EMBER), (-1, 1, C_EMBER)),
    ("on", 1): ((0, 0, C_EYE), (0, 1, C_EYE), (1, 0, C_EMBER)),
    ("on", 3): ((0, 0, C_EYE), (1, 0, C_EYE), (0, 1, C_EYE), (1, 1, C_EMBER), (2, 0, C_EMBER)),          # the one eye of a profile
    ("dim", 3): ((0, 0, C_EMBER), (1, 0, C_EMBER)),
    ("dim", 2): ((0, 0, C_EMBER), (1, 0, C_EMBER)),
    ("dim", 1): ((0, 0, C_EMBER),),
}


def no_specks(B, most=8):
    """A bough that pokes through a slab of leaves as a few loose pixels grows and shrinks as the slab breathes.
    Such a speck (at most `most` pixels, leaves all round it) becomes the leaf to its left."""
    sol, lf = B["cov"] >= A_CUT, LEAFG[B["grp"]]
    todo = {(int(a), int(b)) for a, b in np.argwhere(sol & ~lf)}
    B = dict(B)
    for k in ("cov", "reg", "grp", "nrm", "dep", "shad", "counts"):
        B[k] = B[k].copy()
    while todo:
        comp, stack, inside = [], [todo.pop()], True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                q = (y + dy, x + dx)
                if q in todo:
                    todo.discard(q)
                    stack.append(q)
                elif not (0 <= q[0] < CELL and 0 <= q[1] < CELL and sol[q]):
                    inside = False
        if inside and len(comp) <= most:
            for y, x in sorted(comp):                         # left to right, so each copies a pixel that is leaf by now
                for k in ("cov", "reg", "grp", "nrm", "dep", "shad", "counts"):
                    B[k][y, x] = B[k][y, x - 1]
    return B


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    B = no_specks(B)
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST)
        leafy = LEAFG[B["grp"]]                              # the slabs of leaves are rigid pictures: nothing is carried over into them
        solid = np.where(leafy, cov >= A_CUT, solid)
        # a pixel keeps the region it showed while that region still holds most of the vote
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0) & ~leafy & ~LEAFY[np.maximum(pr, 0)]
        reg = np.where(keep, pr, reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)

    # ---- tone: hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r] & CAST_ON, v - SHADE, v)
    t0, t1, t2 = REG_T0[r], REG_T1[r], REG_T2[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1) + (lit > t2)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg) & ~LEAFY[r]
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
    line &= (reg != RI["moss"]) & (reg != RI["fungus"]) & (reg != RI["scar"])       # too small to give up pixels
    img[line] = C_OUT

    # ---- the eyes: two amber points and their ember, one shape each, stuck to the hollows they sit in.
    # Which of them this view shows, and how wide, was decided once, from the still.
    if C["eyes"] != "off":
        for (pt, wide, out_) in zip(P["eyes"], EYES_ON.get(P["view"], (0, 0)), (-1, 1)):
            if not wide:
                continue
            ex_, ey_ = project(pt)
            ix, iy, dp_ = int(math.floor(ex_)), int(math.floor(ey_)), 6.0 - float(pt @ VIEW)
            for dx, dy, col in EYE_STAMP[(C["eyes"], wide)]:
                x_, y_ = ix + dx * out_ - (out_ < 0 and wide > 1), iy + dy
                if 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and B["dep"][y_, x_] > dp_ - (0.17 if wide == 3 else 0.09):
                    img[y_, x_] = col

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
WEAVE = "--weave" in ARGV or not (PARTIAL or "--no-weave" in ARGV)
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
    for anim in (["idle"] if QUICK else (["idle", "weave"] if "--weave" in ARGV else ANIMS + (["weave"] if WEAVE and dname == "s" else []))):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK or (anim == "idle" and "--weave" in ARGV) else list(range(WEAVE_N if anim == "weave" else FRAMES))
        if anim == "weave" and arg("--frames"):
            fs = [int(q) for q in arg("--frames").split(",")]
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            TEAR, MAW = P["C"]["tear"], P["C"]["maw"]
            GROW = P["C"]["weave"]["bark"] if P["C"]["weave"] else 1.0
            bufs[f] = (cast(P["W"]), P)
            pelvis_x[(dname, anim, f)] = float(project(P["pelvis"])[0])
        TEAR, MAW, GROW = 0.0, 0.0, 1.0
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
    if ("s", "weave", WEAVE_N - 1) in cells:
        print(f"[pop] weave: the last frame differed from the still by {int((cells[('s', 'weave', WEAVE_N - 1)] != cells[('s', 'idle', 0)]).sum())} px before it was made the still itself")
        cells[("s", "weave", WEAVE_N - 1)] = cells[("s", "idle", 0)].copy()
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
    if QUICK or (dname, "idle", 7) not in cells:
        continue
    print(f"[pop] {dname:>2}: pixels that differed from the still before they were made the still itself -- "
          + ", ".join(f"{a} {f}: {n}" for (d, a, f), n in raw_diff.items() if d == dname))
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = int(min(xs.min(), ys.min(), CELL - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW + (SLAM_FLOOR if anim == "attack" else 6 if anim == "weave" else 0) or (anim == "idle" and ys.max() != BOT_ROW):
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


if not QUICK and "--weave" not in ARGV:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK and "--weave" not in ARGV]
ZOOM = 3
os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
# one crop for every sheet: everything any cell of this run draws, and a little air
_any = np.zeros((CELL, CELL), dtype=bool)
for im in cells.values():
    _any |= im >= 0
_ys, _xs = np.nonzero(_any)
CR0, CR1 = max(0, int(_ys.min()) - 3), min(CELL, BOT_ROW + 4)
CC0, CC1 = max(0, int(_xs.min()) - 3), min(CELL, int(_xs.max()) + 4)


def crop(c):
    return c[CR0:CR1, CC0:CC1]


def ground(b_, bg, top=None):
    """One dotted ground line on a band of cells."""
    gl = BOT_ROW + 1 - (CR0 if top is None else top)
    free_ = (b_[..., :3] == np.array(hex_rgb(bg), np.uint8)).all(-1)
    b_[gl, free_[gl], :3] = (70, 88, 74) if bg == BG_DARK else (104, 74, 54)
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

wf_ = [f for f in range(WEAVE_N) if ("s", "weave", f) in cells]
if wf_:
    if len(wf_) == WEAVE_N:
        save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_weave.png"), np.concatenate([to_rgba(cells[("s", "weave", f)]) for f in wf_], 1))
    for nm_, bg in (("moss", BG_DARK), ("heartwood", BG_SAND)):
        fr = [ground(flat(to_rgba(cells[("s", "weave", f)]), bg)[:, 8:152], bg, 0) for f in wf_]
        fr += [np.zeros_like(fr[0]) + np.array([20, 20, 20, 255], np.uint8)] * (-len(fr) % 6)
        save_rgba(os.path.join(VIEWS, f"weave_{nm_}.png"), big(np.concatenate([np.concatenate(fr[i:i + 6], 1) for i in range(0, len(fr), 6)], 0), 2 if len(wf_) > 6 else 3))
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
    # lineup.png: the se still beside the game's Knight, Ogre and Abomination (their se stills, read
    # only), feet on one line, 3x, hard pixels, on #3a3a40.
    def _load(p_):
        return load_rgba(p_) if os.path.exists(p_) else None

    line_ = [(n_, _load(os.path.join(PIX, "blender", f"{n_}_se.png"))) for n_ in ("knight", "ogre")]
    line_.append((UNIT, to_rgba(cells[("se", "idle", 0)])))
    line_.append(("abomination", _load(os.path.join(PIX, "blender", "abomination_se.png"))))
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
