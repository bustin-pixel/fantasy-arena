"""Necromancer -- a Blender-built, Blender-animated unit drawn as hard pixel art
in the language of the game's pixel roster (public/sprites/pixel).

  blender -b --factory-startup -P tools/blender-sprites/necromancer/necromancer.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is
posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH,
K x K rays a pixel) into region / normal / depth buffers, and the picture is
then DECIDED per pixel -- which material, which of its three tones, outline,
overlap line, rim -- straight in palette colours. That is what keeps it crisp:
there is never a gradient to quantise. See STYLE-NOTES.md for the roster rules
this follows.

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255,
lowest pixel row 72 (anchor (40, 72)), no ground shadow; necromancer_<dir>.png,
necromancer_<dir>_{idle,walk,attack,death,walk_attack}.png (8 frames), necromancer_corpse_
<dir>.png; all eight dirs are rendered (s se e ne n nw w sw): nothing is
mirrored, so the staff is in his right hand in every view. Plus compare.png,
lineup.png, eight.png (the eight stills), left_compare.png (the old mirrored
left views against the true ones), walk_attack_compare.png (the cast above the
walking cast), preview.gif, preview_left.gif and sheets in out/_views.

The walking cast (walk_attack: the game draws it in place of the attack while he
casts ON THE MOVE, at the same frame index, and may swap the two at any frame):
the cast from the belt up, frame for frame, over the walk's skirt and feet. The
upper body is the attack's own picture, lowered by the walk's bob in whole
pixels. See THE WALKING CAST below.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip preview.gif             --blend  also save out/necromancer.blend
  --robe grim|bright|grim2   the robe's ramp    --mantle same|dark|mid
  --no-cast        no cast shadows on cloth     --out <dir>   --elev 30   --scale <px/unit>
(--dirs, --anims and --quick skip the roster-palette and body-height reports.)
  --no-face-pin   leave the cowl's mouth as each frame rasterises it (see "the pinned face")
  --face-slack 1  how far (px) the face may sit from the mouth's own projected move to stay on the drawn dome

Model axes: X = side, -Y = front, Z = up; the staff is in the RIGHT hand (-X).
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
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 26, 72  # the current necromancer's hood top and feet (outline rows)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
# all eight are rendered: a mirrored view would put the staff in his LEFT hand
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if not arg("--anims") or a in arg("--anims").split(",")]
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
# Every colour is named here; nothing else can reach a cell. Roster colours
# first (all taken from the union of the existing stills), new ones marked.
OUTLINE = "1b1531"       # the roster's rule: the darkest shade of the unit's own hue (the current necromancer's)
ROBE = {"bright": ("312748", "4b3175", "704698", "8158ab"), "grim": ("241f2e", "3b2a52", "4b3175", "8158ab"),
        "grim2": ("241f2e", "3b2a52", "553a84", "8158ab")}[arg("--robe", "grim")]
MANTLE = {"same": ROBE, "dark": ("1b1531", "312748", "4b3175", "8158ab"),
          "mid": ("241c40", "3d2a63", "5a3c88", "8158ab")}[arg("--mantle", "same")]
RAMPS = {  # shadow, base, light, rim / glow
    "robe":    ROBE,
    "mantle":  MANTLE,
    "void":    ("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
    "inside":  ("17141f", "17141f", "17141f", "17141f"),
    "bone":    ("6f6a55", "a89e7f", "ded4b4", "dde3ec"),
    "wood":    ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "leather": ("3a2718", "5b3f26", "7d5a36", "a37c4c"),
    "page":    ("6f6a55", "a89e7f", "ded4b4", "ded4b4"),
    "boot":    ("17141f", "241f2e", "2a2636", "2a2636"),
}
FX = {"halo": "4f2d79", "outer": "8752ae", "mid": "a78bfa", "core": "dde3ec"}   # a78bfa = units.ts accent (NEW)
NEW_COLOURS = {"a78bfa", "3b2a52"}     # both are the unit's own colours in src/data/units.ts (accent, body)
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_EYE_HOT, C_SOCKET = ci("a78bfa"), ci("dde3ec"), ci("17141f")

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, -0.20, 0.84, True),
    ("sleeve", "robe", 1.0, -0.20, 0.84, True),
    ("mantle", "mantle", 1.0, -0.20, 0.84, True),
    ("hood", "mantle", 1.0, -0.20, 0.84, True),
    ("lip", "mantle", 1.2, -0.30, 0.55, False),
    ("void", "void", 0.9, 0, 9, False),
    ("inside", "inside", 0.8, 0, 9, False),
    ("hand", "bone", 1.5, -0.55, 0.45, False),
    ("clasp", "bone", 1.6, -0.30, 0.45, False),
    ("skull", "bone", 1.4, -0.02, 0.55, False),
    ("wood", "wood", 1.4, 0.00, 0.60, False),
    ("belt", "leather", 1.1, 0.00, 0.62, False),
    ("tome", "leather", 1.2, 0.00, 0.60, False),
    ("page", "page", 1.2, -0.10, 0.55, False),
    ("boot", "boot", 1.0, 0.05, 0.70, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("void", "inside") for r in REGIONS])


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


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb (region per tri: front / back face), group, smooth, caster)
GROUPS = ["", "skirt", "torso", "mantle", "hood", "arm_r", "arm_l", "hand_r", "hand_l", "staff", "skull", "tome",
          "foot_l", "foot_r", "clasp"]


def part(name, geo, front, back=None, group="torso", smooth=True, caster=True, center=None):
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
    rf = np.full(len(F), RI[front]) if isinstance(front, str) else np.asarray(front)
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster)
    PARTS.append(p)
    return p


def axis_center(p):
    return (0.0, 0.0, p[2])


# --- proportions: the roster's build -- a head well over a third of the height,
# a body as wide as the head and a half, no neck, no visible legs, hunched.
Z_WAIST = 0.42
NECK = np.array([0.0, -0.015, 0.66])
SHO = np.array([0.215, 0.0, 0.615])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.215
STAFF_BELOW, STAFF_ABOVE = 0.57, 0.60  # grip -> foot, grip -> the skull's centre
SKULL_W = 0.235
HUNCH = 8.0                            # degrees the torso leans forward at rest

# ---- skirt: a bell of heavy cloth with deep folds and a hem in tatters
SK_NU, SK_NV = 96, 14
_NOTCH = [(-78, 9, 0.060), (-52, 7, 0.040), (-30, 10, 0.085), (-8, 6, 0.035), (12, 9, 0.075), (36, 7, 0.045),
          (58, 10, 0.090), (84, 7, 0.050), (112, 10, 0.070), (140, 8, 0.045), (168, 11, 0.085), (-160, 8, 0.050),
          (-132, 10, 0.075), (-104, 7, 0.040)]


def hem_z(a):
    d = math.degrees(a)
    d = (d + 180) % 360 - 180
    z = 0.006 + 0.010 * hash1(int((d + 180) / 9)) + 0.050 * math.exp(-((d / 50.0) ** 2))   # shorter in front: boots show
    for c, w, dep in _NOTCH:
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, dep * max(0.0, 1.0 - dd / w))
    return z


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.200 + 0.114 * v ** 0.85
    ry = 0.172 + 0.102 * v ** 0.85
    fold = 1.0 + (0.010 + 0.080 * v) * math.cos(7 * a + 0.6) + 0.028 * v * math.cos(12 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


_sk = band(skirt_fn, SK_NU, SK_NV)
P_SKIRT = part("skirt", _sk, "robe", "inside", group="skirt", center=axis_center)
SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])

# ---- hood: a deep cowl lofted back to front, with a real lip and a real hollow
HOOD_SEG = 32
_HOOD = [  # y, rx, rz, cz, shear (top forward); the first three are the tail that droops down the back
    (0.335, 0.010, 0.010, 0.700, 0.0), (0.315, 0.052, 0.046, 0.762, 0.0), (0.262, 0.102, 0.088, 0.850, 0.0),
    (0.150, 0.152, 0.140, 0.890, 0.0),
    (0.045, 0.192, 0.190, 0.838, 0.0), (-0.050, 0.206, 0.206, 0.810, 0.0), (-0.130, 0.202, 0.202, 0.798, -0.06),
    (-0.182, 0.192, 0.190, 0.790, -0.10),   # the lip's outer edge
    (-0.186, 0.166, 0.166, 0.786, -0.10),   # ... its inner edge: the band that catches the light
]
_HOLLOW = [(-0.186, 0.166, 0.166, 0.786, -0.10), (-0.110, 0.158, 0.158, 0.792, 0.0), (0.040, 0.110, 0.110, 0.805, 0.0)]


def _hood_ring(y, rx, rz, cz, sh):
    out = []
    for i in range(HOOD_SEG):
        a = 2 * math.pi * i / HOOD_SEG
        x, z = rx * math.sin(a), rz * math.cos(a)
        if z < 0:
            z *= 0.90
        out.append((x, y - sh * z, cz + z))
    return out


P_HOOD = part("hood", loft([_hood_ring(*r) for r in _HOOD], caps=(True, False)), "hood", "void", group="hood",
              center=lambda p: (0.0, p[1], float(np.interp(p[1], [r[0] for r in _HOOD][::-1], [r[3] for r in _HOOD][::-1]))))
_lip = (P_HOOD["F"].min(1) // HOOD_SEG) == len(_HOOD) - 2
_V, _F = P_HOOD["V"], P_HOOD["F"]
_n = np.cross(_V[_F[:, 1]] - _V[_F[:, 0]], _V[_F[:, 2]] - _V[_F[:, 0]])
_flip = _lip & (_n[:, 1] > 0)
_F[_flip] = _F[_flip][:, ::-1]
P_HOOD["rf"][_lip] = RI["lip"]
part("hollow", loft([_hood_ring(*r) for r in _HOLLOW], caps=(False, True)), "void", "void", group="hood")

_hs = catmull([(0.0, r[0], r[3] + r[2] * (1.0 if i > 2 else 0.6) + 0.004) for i, r in enumerate(_HOOD[:6])], 8)
SEAM = np.array(_hs[4:-6])        # the seam down the back of the cowl, from the crown to the tail

# ---- torso, belt, buckle
part("torso", tube([(0.36, 0.200, 0.172), (0.45, 0.208, 0.176), (0.56, 0.212, 0.176), (0.625, 0.186, 0.156),
                    (0.650, 0.110, 0.100)], seg=28), "robe", group="torso")
part("belt", tube([(0.352, 0.222, 0.193), (0.374, 0.236, 0.206), (0.396, 0.222, 0.193)], seg=28, sub=1,
                  caps=(False, False)), "belt", group="torso", center=axis_center)

# ---- mantle: a short ragged shoulder cape, longer down the back
MA_NU, MA_NV = 72, 9


def _mrag(a):
    d = (math.degrees(a) + 180) % 360 - 180
    r = 0.10 * hash1(int((d + 180) / 12) + 31)
    for c, w, dep in ((-115, 13, 0.34), (-62, 10, 0.24), (-20, 9, 0.20), (28, 11, 0.30), (75, 10, 0.26), (128, 12, 0.36),
                      (165, 9, 0.22), (-160, 10, 0.26)):
        dd = abs((d - c + 180) % 360 - 180)
        r = max(r, dep * max(0.0, 1.0 - dd / w))
    return r


def mantle_fn(u, v):
    a = 2 * math.pi * u
    vv = v * (1.0 - _mrag(a) * 0.55)
    back = math.exp(-(((a - math.pi) / 0.75) ** 2))
    z = 0.715 - (0.215 + 0.100 * back) * vv ** 1.45
    s = math.sin(min(vv * (1.0 + 0.10 * back), 1.0) * math.pi / 2) ** 0.80
    rx = 0.130 + (0.282 - 0.130) * s
    ry = 0.118 + (0.222 - 0.118) * s
    fold = 1.0 + 0.045 * vv * math.cos(6 * a + 1.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.008, z)


P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "void", group="mantle", center=axis_center)
MA_V = np.array([j / MA_NV for j in range(MA_NV + 1) for _ in range(MA_NU)])
MA_A = np.array([2 * math.pi * (i / MA_NU) for _ in range(MA_NV + 1) for i in range(MA_NU)])


def _mantle_front(z, a):
    """Point on the mantle's rest surface at height z, angle a (0 = front)."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if mantle_fn(a / (2 * math.pi) % 1.0, mid)[2] > z:
            lo = mid
        else:
            hi = mid
    return np.array(mantle_fn(a / (2 * math.pi) % 1.0, 0.5 * (lo + hi)))


# ---- the clasp: a little skull of bone pins the mantle at the throat (a stamp, see shade())
CLASP = _mantle_front(0.585, -0.22) + (0.0, -0.012, 0.0)
TROPHY = np.array([-0.105, 0.212, 0.262])      # a skull hung from the belt, behind the staff-side hip
SPINE = [_mantle_front(0.690 - 0.006 * i, math.pi) + (0.0, 0.010, 0.0) for i in range(48)]    # down the back

# ---- sleeves (built hanging down -Z from the shoulder) and bone hands
_sleeve = tube([(0.040, 0.070, 0.070), (-0.010, 0.104, 0.104), (-0.090, 0.102, 0.104), (-0.150, 0.114, 0.120),
                (-0.215, 0.140, 0.150)], seg=20, caps=(True, False))
part("arm_r", _sleeve, "sleeve", "inside", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "inside", group="arm_l", center=axis_center, caster=False)
_hand = superellipsoid(0.105, 0.105, 0.115, 0.85, 0.85, U=12, V=8)
part("hand_r", _hand, "hand", group="hand_r", caster=False)
part("hand_l", _hand, "hand", group="hand_l", caster=False)

# ---- staff (origin at the grip, +Z up the shaft): gnarled wood, a cradle, a skull
_shaft = [(0.010, 0.0, -STAFF_BELOW), (0.0, 0.0, -0.42), (-0.012, 0.004, -0.28), (0.006, 0.0, -0.14), (0.0, 0.0, 0.0),
          (0.010, -0.004, 0.12), (-0.006, 0.0, 0.24), (0.004, 0.0, 0.36), (0.0, 0.0, STAFF_ABOVE - 0.13)]
_shaft = catmull(_shaft, 4)


def _shaft_r(t):
    return 0.0255 * (1.0 + 0.14 * math.sin(t * 23.0) * math.sin(t * 7.0)) * (0.94 + 0.12 * t)


part("shaft", merge(sweep(_shaft, _shaft_r, seg=8),
                    tube([(STAFF_ABOVE - 0.215, 0.032, 0.032), (STAFF_ABOVE - 0.165, 0.060, 0.060),
                          (STAFF_ABOVE - 0.130, 0.046, 0.046)], seg=10, sub=1)),
     "wood", group="staff", caster=False)
_skull = merge(superellipsoid(SKULL_W, SKULL_W * 1.12, SKULL_W * 0.90, 0.95, 0.95, U=16, V=10),
               superellipsoid(SKULL_W * 0.60, SKULL_W * 0.55, SKULL_W * 0.50, 0.6, 0.7, U=12, V=6,
                              c=(0.0, -SKULL_W * 0.30, -SKULL_W * 0.52)))
part("skull", _skull, "skull", group="skull", caster=False)

# ---- tome: hangs from the belt on the front-left hip (hang point = origin)
_tome = superellipsoid(0.150, 0.066, 0.170, 0.30, 0.30, U=16, V=8, c=(0.0, -0.034, -0.125))
P_TOME = part("tome", merge(_tome, sweep([(0.0, -0.01, 0.0), (0.0, -0.03, -0.04)], 0.016, seg=6)), "tome", group="tome",
              caster=False)
_tn = np.cross(P_TOME["V"][P_TOME["F"][:, 1]] - P_TOME["V"][P_TOME["F"][:, 0]],
               P_TOME["V"][P_TOME["F"][:, 2]] - P_TOME["V"][P_TOME["F"][:, 0]])
_tn /= np.maximum(np.linalg.norm(_tn, axis=1, keepdims=True), 1e-9)
P_TOME["rf"][(np.abs(_tn[:, 2]) > 0.7) | (_tn[:, 0] > 0.7)] = RI["page"]    # top, bottom and fore-edge show the pages
TOME_HANG = np.array([0.140, -0.186, 0.372])

# ---- boots
_boot = superellipsoid(0.125, 0.215, 0.095, 0.8, 0.9, U=12, V=6, c=(0.0, -0.02, 0.047))
part("foot_l", _boot, "boot", group="foot_l", caster=False)
part("foot_r", _boot, "boot", group="foot_r", caster=False)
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

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 42.0, 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


EYE_L, EYE_R = np.array([0.060, -0.160, 0.770]), np.array([-0.060, -0.160, 0.770])
G_REST = np.array([-0.500, 0.000, 0.565])
A_REST = unitv((-0.04, 0.0, 1.0))
LH_REST = np.array([0.300, -0.215, 0.385])
# per view: the head turns a little towards the picture plane, and the staff arm
# reaches less where it would otherwise stand in front of the body.
# The three left-facing views (225, 270, 315) have the staff hand on the FAR side
# of the body. True perspective draws a far staff higher up the cell, so there the
# grip is brought in towards the body's mid-plane (reach) and carried a little
# ahead of him (sw, w) or behind him (nw), which keeps the shaft clear of the body
# and the flame inside the cell. Their extra keys (the other five views have none,
# so their pictures cannot change):
#   thrust  how much of the cast's forward thrust is kept (forward is up the cell in nw, left in w)
#   late    the falling staff stays behind the body until this much of the fall is done
#   back    ... and first swings this far behind his mid-plane, so it never shows through the cowl's mouth
#   swing   how much of the walking staff's fore-aft swing is kept (w: its foot stays clear of the near hand)
# sink: the staff stands this much lower (its foot is out of sight behind the robe). nw carries the staff AHEAD of him, on
# the far side of the body; it used to be held behind his shoulder there, which the owner saw as "too far back" (2026-12-24)
VIEW_TWEAK = {0: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.55), 45: dict(h_yaw=-14.0, reach=1.0, gy=0.0, raise_=1.0),
              90: dict(h_yaw=-16.0, reach=0.56, gy=-0.40, raise_=1.0), 135: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              180: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.25),
              225: dict(h_yaw=0.0, reach=1.0, gy=-0.05, sink=0.13, raise_=0.0, thrust=0.4, late=0.6),
              270: dict(h_yaw=16.0, reach=0.14, gy=-0.44, raise_=0.05, thrust=0.5, late=0.6, back=0.24, swing=0.6),
              315: dict(h_yaw=14.0, reach=0.66, gy=-0.24, raise_=0.40, thrust=0.7, late=0.6, back=0.24)}
SKULL_YAW = {0: 0.0, 45: 30.0, 90: 36.0, 135: 28.0, 180: 0.0, 225: -28.0, 270: -36.0, 315: -30.0}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # hood, on top of the torso (h_up in px)
        G=G_REST.copy(), A=A_REST.copy(),                            # staff: grip point, shaft direction (root space)
        lh=LH_REST.copy(),                                           # left hand target (torso space)
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.006, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.004, 0.0), m_lift=0.0,           # mantle
        tome=(0.0, 0.0),                                             # tome swing (deg about x, about y)
        feet=((0.100, -0.130, 0.0, 8.0), (-0.100, -0.130, 0.0, -8.0)),   # x, y, z, toe-out (left, right)
        flame=1.0, f_lean=0.0, f_ph=0.0, burst=0.0, burst_r=0.0, sparks=0.0, glow=0.22, eyes=0,
        collapse=0.0, fall=0.0, skull_roll=0.0, wisp=None)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame         0     1      2      3      4      5      6     7
A_BZ = [0, -2, 1, 2, 2, 1, -1, 0]                      # px
A_PITCH = [0, 9, -4, -10, -8, -3, 3, 0]
A_YAW = [0, 9, 2, -7, -6, -3, 1, 0]
A_ROLL = [0, -3, 1, 3, 3, 1, -1, 0]
A_HPITCH = [0, 9, -5, -11, -8, -4, 3, 0]
A_HUP = [0, 0, -1, 0, 0, 0, 1, 0]
A_G = [None, (-0.440, -0.030, 0.530), (-0.470, -0.080, 0.740), (-0.450, -0.110, 0.840), (-0.455, -0.105, 0.825),
       (-0.480, -0.060, 0.720), (-0.500, 0.000, 0.545), None]
A_A = [None, (0.07, 0.20, 1.0), (-0.06, -0.02, 1.0), (-0.12, -0.16, 1.0), (-0.11, -0.14, 1.0), (-0.07, -0.05, 1.0),
       (-0.04, 0.02, 1.0), None]
A_LH = [None, (0.230, -0.190, 0.470), (0.330, -0.220, 0.590), (0.320, -0.300, 0.700), (0.325, -0.295, 0.690),
        (0.325, -0.240, 0.540), (0.315, -0.185, 0.380), None]
A_FLARE = [0, -0.03, 0.03, 0.13, 0.10, 0.05, -0.02, 0]
A_MLIFT = [0, -0.2, 0.4, 1.0, 0.8, 0.4, -0.1, 0]
A_FLAME = [1.0, 0.70, 1.35, 1.0, 1.30, 1.25, 1.10, 1.0]
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [0, 0, 0, 10.5, 12.0, 14.0, 0, 0]       # the burst's radius, then the ring of motes it leaves
A_SPARKS = [0, 0, 0, 0, 1.0, 2.0, 0, 0]
A_GLOW = [0.22, 0.15, 0.55, 1.0, 0.80, 0.50, 0.30, 0.22]
A_EYES = [0, 0, 1, 2, 2, 1, 0, 0]

W_BOB = [-1, -2, -1, 0, -1, -2, -1, 0]                 # px: sinks onto each step, rises over it


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    fwd = rot("z", view_deg) @ np.array([0.0, -1.0, 0.0])       # where it is walking, on screen
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the shoulders rise a pixel
        hood = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and the cowl follows a frame late
        C.update(b=(0, 0, px_up(up)), h_up=hood - up, h_pitch=1.2 * math.sin(ph - 1.2),
                 sway=(0.022 * math.sin(ph - 0.8), 0.010 * math.sin(ph - 1.6)), flut=(0.013, ph),
                 m_flut=(0.006, ph - 0.7), lh=LH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)),
                 flame=1.0, f_ph=ph)
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.100, -0.110 * c - 0.04, 0.050 * max(0.0, -s), 8.0)
        fr = (-0.100, 0.110 * c - 0.04, 0.050 * max(0.0, s), -8.0)
        # the staff is a walking staff: planted at 0, the body walks past it, lifted and swung on 4..7
        if f < 4:
            foot = np.array([-0.500, -0.100 + 0.180 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([-0.500, 0.080 - 0.180 * ease(t), 0.075 * math.sin(math.pi * t)])
        G = np.array([-0.500, -0.030 + 0.020 * c, 0.560 + px_up(bob)])
        C.update(b=(0.012 * s, -0.008, px_up(bob)), pitch=6.0 + 2.0 * math.cos(2 * ph), yaw=6.0 * s, roll=2.8 * s,
                 h_yaw=-4.0 * s, h_pitch=-3.0 + 1.5 * math.cos(2 * ph), h_up=lag - bob, h_roll=-1.5 * s,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.075 * c, 0.02 + 0.02 * math.cos(2 * ph)),
                 sway=(-0.022 * math.sin(ph - 0.7), 0.022 + 0.014 * math.cos(2 * ph - 0.6)),
                 knee=(0.060 * max(0.0, math.cos(ph - 0.5)), 0.060 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.016, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.010 * math.sin(ph - 0.9), 0.014 + 0.008 * math.cos(2 * ph - 0.9)), m_flut=(0.008, 2 * ph - 0.6),
                 m_lift=0.25 + 0.25 * math.cos(2 * ph - 1.4),
                 tome=(9.0 * math.sin(2 * ph - 1.2), 5.0 * math.sin(ph - 0.8)), feet=(fl, fr),
                 flame=1.0, f_ph=ph, f_lean=-2.6 * fwd[0])
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], roll=A_ROLL[i],
                 h_pitch=A_HPITCH[i], h_up=A_HUP[i],
                 G=G_REST if A_G[i] is None else np.array(A_G[i]), A=A_REST if A_A[i] is None else unitv(A_A[i]),
                 lh=LH_REST if A_LH[i] is None else np.array(A_LH[i]),
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.008 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 m_lift=A_MLIFT[i], m_flut=(0.006 + 0.008 * A_MLIFT[i], ph * 2),
                 tome=(-14.0 * A_MLIFT[i], 0.0),
                 flame=A_FLAME[i], f_ph=ph, burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i],
                 glow=A_GLOW[i], eyes=A_EYES[i])
    elif anim == "death":
        # struck (1), sags (2), the robe empties and sinks (3-5), settles (6); 7 is the corpse
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        C.update(collapse=[0, 0, 0.22, 0.55, 0.86, 1.05, 0.97, 1.0][i], fall=[0, 0.04, 0.28, 0.62, 0.93, 1.0, 1.0, 1.0][i],
                 b=(0, 0.02 if i == 1 else 0.0, px_up([0, 1, 0, 0, 0, 0, 0, 0][i])),
                 pitch=[0, -11, 7, 10, 6, 0, 0, 0][i], roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -15, 9, 0, 0, 0, 0, 0][i],
                 lh=LH_REST + [(0, 0, 0), (0.04, -0.03, 0.17), (0.03, 0.0, 0.05), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
                               (0, 0, 0)][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0, 0][i],
                 flut=(0.006, ph * 2), flame=[1, 0.85, 0.55, 0.32, 0, 0, 0, 0][i], f_ph=ph,
                 glow=[0.22, 0.3, 0.1, 0, 0, 0, 0, 0][i], eyes=[0, 2, 0, -1, -1, -1, -1, -1][i],
                 skull_roll=[0, 0, 10, 30, 55, 70, 70, 70][i],
                 wisp=[None, None, None, None, None, (0.55, 0.10), (0.42, 0.30), None][i])
    return C


# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while he casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the belt up it IS the attack, frame for
# frame -- the same channels, staff, flame, burst and eyes -- and under it the walk takes one whole cycle (the left
# foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the feet, the hem, and the row nothing may fall below); the finished picture
#     is then moved down by the bob. So the rays meet the upper body exactly as they do in the attack, the shading
#     carries from frame to frame exactly as the attack's does, the face is pinned exactly as the attack's is, and it
#     all comes out as the attack's own pixels, a row or two lower on the frames the walk dips.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but shorter and it stays under the robe where the cast stands; the robe's trail to the rear is cut down.
#   * Nothing is reseated: the figure stands where the attack stands, on the attack's ground row.
#   * The staff is the attack's: where the bob would push its foot under the ground row, the foot is simply cut there.
#   * Something always stands on the ground row, as in every other clip: on a frame where the step leaves the whole
#     figure a fraction of a pixel short of it (the near foot is in the air, or planted a little further back than the
#     cast stands), whatever comes nearest -- a foot or the hem -- is set down on it (WA_PRESS logs each one).
WA_STEP = 0.045          # the feet go this far either side of WA_Y (the walk: 0.110)
WA_Y = -0.125            # the middle of the step (the cast stands with both feet at -0.130; the walk's middle is -0.040)
WA_LIFT = 0.035          # how high a free foot swings (the walk: 0.050)
WA_TRAIL = 0.3           # the share of the walk's rearward trail the hem keeps
WA_SWAY = 1.0            # the share of the walk's sway (side to side, and the hem's swing)
WA_KNEE = 0.8            # the share of the knee's push on the cloth
W_TOP = max(W_BOB)
WA_UP = [W_TOP - b_ for b_ in W_BOB]     # px the body is down on each frame = px the ground is raised as it is cast
WA_PRESS = []


def walk_under(C, f):
    """An attack frame's channels -> the same with the walk's feet and hem under them."""
    i = int(f) % FRAMES
    ph = 2 * math.pi * i / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    z0 = px_up(WA_UP[i])
    sx, sy = C["sway"]
    amp, fph = C["flut"]
    C.update(clip="walk_attack", ground=WA_UP[i],
             feet=((0.100, WA_Y - WA_STEP * c, z0 + WA_LIFT * max(0.0, -s), 8.0),
                   (-0.100, WA_Y + WA_STEP * c, z0 + WA_LIFT * max(0.0, s), -8.0)),
             sway=(sx - WA_SWAY * 0.022 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.022 + WA_SWAY * 0.014 * math.cos(2 * ph - 0.6)),
             knee=(WA_KNEE * 0.060 * max(0.0, math.cos(ph - 0.5)), WA_KNEE * 0.060 * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(amp, 0.012), fph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


SINKS = {"skirt", "torso", "belt", "mantle"}
VANISH = {"arm_r", "arm_l", "hand_r", "hand_l", "tome", "foot_l", "foot_r"}
BODY_PARTS = {"skirt", "torso", "belt", "mantle", "hood", "hollow", "arm_r", "arm_l", "hand_r", "hand_l",
              "tome", "foot_l", "foot_r"}


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack, with the walk's feet and hem laid under it (THE WALKING CAST)
        anim = "attack"
        C = walk_under(channels("attack", f, view_deg), f)
    else:
        C = channels(anim, f, view_deg)
    gpx = C.get("ground", 0)     # the walking cast: the ground is this many px higher as the frame is cast
    tw = VIEW_TWEAK[view_deg]
    ROOT = R4(rot("z", view_deg))
    B = T(C["b"]) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + tw["h_yaw"], C["h_pitch"] - HUNCH - 5.0, C["h_roll"])) @ T(-NECK))
    col = C["collapse"]
    if col > 0:      # the empty cowl drops onto the heap and tips back, gaping at the sky
        cc = min(col, 1.0)
        c0 = np.array([0.0, -0.02, 0.80])
        H = T((0.0, -0.04 * cc, -0.585 * col)) @ T(c0) @ R4(ypr(0.0, -30.0 * cc, 14.0 * cc)) @ T(-c0) @ H
    M = {}
    for n in ("torso", "belt"):
        M[n] = B
    M["hood"] = M["hollow"] = H
    # arms: aimed from the shoulder at the hand, stretched to reach it
    G = np.array(C["G"], dtype=float) * (tw["reach"], 1, 1) + (0, tw["gy"], 0)
    G[2] = G_REST[2] + (G[2] - G_REST[2]) * (tw["raise_"] if G[2] > G_REST[2] else 1.0)
    A = unitv(C["A"])
    if anim == "attack" and "thrust" in tw:      # far-side views: less of the cast's forward thrust (it reads as height there)
        G[1] = tw["gy"] + (G[1] - tw["gy"]) * tw["thrust"]
        A = unitv(A * (1.0, tw["thrust"], 1.0))
    if anim == "walk" and "swing" in tw:         # ... and less of the walking staff's fore-aft swing
        A = unitv(A * (1.0, tw["swing"], 1.0))
    if C["fall"] > 0:    # the staff topples to its own side of the picture and lies just behind the ground line
        Ri = ROOT[:3, :3].T
        gw = ROOT[:3, :3] @ G
        side = -1.0 if gw[0] < 0 else 1.0
        t = ease(C["fall"])
        g_end = np.array([side * 0.02, -0.10, 0.050])
        if "late" in tw:     # a far-side staff stays BEHIND the body until the robe is down, then comes to lie in front
            gl = lerp(gw, g_end, t)
            far = lerp(gw[1], max(gw[1], tw.get("back", gw[1])), ease(C["fall"] / 0.4))
            gl[1] = lerp(far, g_end[1], ease((C["fall"] - tw["late"]) / (1.0 - tw["late"])))
            G = Ri @ gl + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        else:
            G = lerp(G, Ri @ g_end, t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ri @ unitv((side * 0.93, 0.26, 0.045)), t ** 1.5) + (0, 0, 0.35 * math.sin(math.pi * t)))
    sink = tw.get("sink", 0.0) * (1.0 - ease(C["fall"]))
    G[2] -= sink
    lh = xform(B, C["lh"])
    for name, sho, tgt, hand in (("arm_r", SHO * (-1, 1, 1), G, "hand_r"), ("arm_l", SHO, lh, "hand_l")):
        s0 = xform(B, sho)
        d = tgt - s0
        L = float(np.linalg.norm(d))
        Rm = aim((0, 0, -1), (0, -1, 0), d, (0, -1, 0.3))
        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((L - 0.055) / ARM_L0, 0.50), 1.8), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
    # the staff's foot never sinks into the ground, nor below the cell's ground row
    foot = xform(ROOT, G - A * STAFF_BELOW)
    need = max(-foot[2] - sink, ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV), 0.0)
    G = G + (0, 0, need)
    Rs = aim((0, 0, 1), (0, -1, 0), A, (0, -1, 0))
    M["shaft"] = T(G) @ R4(Rs)
    # the skull keeps looking out of the picture, whatever the necromancer does (a sprite artist's cheat)
    tilt = aim((0, 0, 1), (0, -1, 0), unitv(A * 0.6 + np.array([0, 0, 0.4])), (0, -1, 0))
    skull_c = G + A * STAFF_ABOVE
    if C["fall"] > 0.5:
        skull_c = skull_c + (0, 0, max(0.0, SKULL_W * 0.42 - skull_c[2]))     # it comes to rest ON the ground
    M["skull"] = (T(skull_c) @ R4(tilt) @ R4(rot("z", SKULL_YAW[view_deg] - view_deg)) @ R4(rot("x", 8.0))
                  @ R4(rot("y", C["skull_roll"])))
    M["tome"] = B @ T(TOME_HANG) @ R4(rot("z", -30.0)) @ R4(rot("x", C["tome"][0])) @ R4(rot("y", C["tome"][1]))
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe))

    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n == "skirt":
            V = p["V"]
            w = np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1) ** 1.3         # 1 at the belt, 0 on the ground
            low = (1.0 - np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
            P = V + w[:, None] * (xform(B, V) - V)
            if gpx:
                P[:, 2] += (1.0 - w) * px_up(gpx)
            amp, fph = C["flut"]
            P[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            P[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph * 1.0 + 0.8))
            P[:, :2] *= (1.0 + low * C["flare"])[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):   # a knee pushes the cloth out in front
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.20) / 0.14) ** 2)
                P[:, 1] -= k * bump
                P[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            P[:, 2] += low * back * C["lift"] * 0.030
            P[:, 2] = np.maximum(P[:, 2], 0.004 + px_up(gpx) if gpx else 0.004)
            Vr = P
        elif n == "mantle":
            V = p["V"].copy()
            e = MA_V ** 2
            amp, fph = C["m_flut"]
            V[:, 0] += e * (C["m_lag"][0] + amp * np.sin(4 * MA_A + fph))
            V[:, 1] += e * (C["m_lag"][1] + amp * np.cos(3 * MA_A + fph))
            V[:, 2] += e * (C["m_lift"] * 0.035 + amp * 0.8 * np.sin(5 * MA_A + fph + 1.0))
            V[:, :2] *= (1.0 + e * C["m_lift"] * 0.10)[:, None]
            Vr = xform(B, V)
        else:
            Vr = xform(M[n], p["V"])
        if col > 0 and n in SINKS:           # the robe empties: the cloth sinks and spreads
            Vr = Vr.copy()
            Vr[:, :2] *= 1.0 + 0.24 * min(col, 1.0) * np.clip(1.1 - Vr[:, 2:3] * 1.6, 0.2, 1)
            Vr[:, 2] = Vr[:, 2] * (1.0 - 0.70 * col) + 0.012 * min(col, 1.0) * np.sin(Vr[:, 0] * 31.0 + Vr[:, 1] * 23.0)
        elif col > 0 and n in VANISH:        # ... and what was inside it is gone
            k = 1.0 - ease((col - 0.15) / 0.6)
            c0 = Vr.mean(0)
            Vr = c0 * (1, 1, 1.0 - 0.70 * min(col, 1.0)) + (Vr - c0) * k
        Vw = xform(ROOT, Vr)
        if col > 0 and n in BODY_PARTS:
            Vw[:, 1] += 0.075 * min(col, 1.0)    # the heap spreads away from the ground line, not over it
        over = (BOT_ROW - 0.05 - AY) / S_PX + Vw @ UPV          # < 0: this vertex would fall below the ground row
        if gpx:
            over = over - gpx / S_PX
        Vw[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
        W[p["off"]:p["off"] + len(p["V"])] = Vw
    if C.get("clip") == "walk_attack":      # the walking cast: something always stands on the ground row (see WA_PRESS)
        hgt = W @ UPV
        lo, m = float(hgt.min()), (AY - BOT_ROW + 0.1 + gpx) / S_PX      # m: where the still's lowest point stands
        if lo > m + 0.02 / S_PX:
            k = int(hgt.argmin())
            p = [q for q in PARTS if q["off"] <= k < q["off"] + len(q["V"])][0]
            if p["name"] in ("foot_l", "foot_r", "skirt"):
                sl = slice(p["off"], p["off"] + len(p["V"]))
                d = (lo - m) * S_PX + 0.3       # px: down to the row, and a little on to it
                wgt = 1.0
                if p["name"] == "skirt":
                    low = (1.0 - np.clip(p["V"][:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
                    wgt = low / max(float(low[k - p["off"]]), 0.2)
                W[sl, 2] -= wgt * d / S_PX / math.cos(ELEV)
                over = (BOT_ROW - 0.05 - AY - gpx) / S_PX + W[sl] @ UPV
                W[sl, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
            WA_PRESS.append((view_deg, int(f), p["name"], round((lo - m) * S_PX, 2)))
    Mk = ROOT @ M["skull"]
    HB = ROOT @ H
    return dict(W=W, C=C, belt_top=float(project(W[PARTS[PN["belt"]]["off"]:PARTS[PN["belt"]]["off"] + len(PARTS[PN["belt"]]["V"])])[:, 1].min()), eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                seam=xform(HB, SEAM), clasp=xform(ROOT @ B, CLASP), trophy=xform(ROOT @ B, TROPHY) + (0, 0, 0.0), spine=xform(ROOT @ B, np.array(SPINE)), body_fwd=(ROOT @ B)[:3, :3] @ np.array([0, -1.0, 0]),
                hood_c=xform(HB, (0.0, -0.05, 0.80)), mouth=xform(HB, (0.0, -0.186, 0.786)), skull=xform(ROOT, skull_c), skull_top=xform(Mk, (0, 0, SKULL_W * 0.40)), skull_R=Mk[:3, :3])


# ---- the fit: in the se still the hood's top lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    W = pose("idle", 0, 45)["W"]
    hood = PARTS[PN["hood"]]
    top = (W[hood["off"]:hood["off"] + len(hood["V"])] @ UPV).max()
    bot = (W @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[necro] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index
for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("arm_l", "hand_l"), ("staff", "skull"), ("clasp", "mantle"),
               ("clasp", "torso"), ("staff", "hand_r")):
    GAP[_gi(_a), _gi(_b)] = GAP[_gi(_b), _gi(_a)] = 9.0
for _far in ("torso", "skirt", "arm_r", "arm_l"):
    GAP[_gi(_far), _gi("mantle")] = 0.014     # the mantle's ragged edge always draws
GAP[_gi("mantle"), _gi("hood")] = 0.030
GAP[_gi("skirt"), _gi("arm_l")] = GAP[_gi("skirt"), _gi("arm_r")] = 0.035
GAP[_gi("torso"), _gi("arm_l")] = GAP[_gi("torso"), _gi("arm_r")] = 0.035
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV


def flame_layer(P, f):
    """The soul-flame and the cast's burst, drawn straight on the pixel grid.
    -> int8 map: 0 nothing, 1 outer, 2 mid, 3 core."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    ax, ay = project(P["skull_top"])
    if C["wisp"] is not None:        # the last of it leaves the empty cowl
        ax, ay = project(P["hood_c"] + (0, 0, C["wisp"][1]))
        C = dict(C, flame=C["wisp"][0])
    cx, by = float(round(ax)), float(round(ay)) + 1.0
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    xc, yc = xx + 0.5, yy + 0.5
    size, ph = C["flame"], C["f_ph"]
    if size > 0:
        Ht = size * (10.0 + 1.0 * math.sin(ph) + 0.6 * math.sin(2 * ph + 1.0))
        W0 = size ** 0.7 * 4.1
        hgt = by - yc
        t = np.clip(hgt / Ht, 0, 1)
        wdt = W0 * (1 - t) ** 0.72 * (1 + 0.20 * np.sin(t * 5.0 + ph))
        wdt = np.where(hgt < 0, np.sqrt(np.maximum(W0 ** 2 - (hgt * 1.3) ** 2, 0)), wdt)
        cen = cx + C["f_lean"] * t ** 1.6 + 1.05 * size * np.sin(t * 4.4 - ph) * t
        F = 1 - np.abs(xc - cen) / np.maximum(wdt, 1e-6)
        ok = (hgt < Ht) & (wdt > 0.3)
        out[ok & (F > 0)] = 1
        out[ok & (F > 0.28) & (t < 0.74)] = 2
        out[ok & (F > 0.62) & (t < 0.42) & (hgt > -1)] = 3
    if C["burst"] > 0:
        bx_, by_ = project(P["skull"])
        dx, dy = xc - round(bx_), yc - round(by_)
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        R = C["burst_r"] * (0.66 + 0.34 * np.abs(np.cos(4 * th + 0.4)) ** 2.5)
        if True:
            out[r < R] = np.maximum(out[r < R], 1)
            out[r < R * 0.80] = np.maximum(out[r < R * 0.80], 2)
            out[r < R * 0.62] = 3
    if C["sparks"] > 0:      # what the burst leaves: motes flung outwards, each a small hard cross, then a dash
        bx_, by_ = project(P["skull"])
        late = C["sparks"] > 1.5
        rad = C["burst_r"]
        for k in range(8):
            if late and k % 2:
                continue
            a = 0.39 + k * 2 * math.pi / 8
            sx, sy = int(round(bx_ + rad * math.cos(a))), int(round(by_ - 1 - rad * math.sin(a) * 0.92 - (2 if late else 0)))
            shape = ((0, 0, 2), (0, -1, 1)) if late else ((0, 0, 3), (1, 0, 2), (-1, 0, 2), (0, 1, 2), (0, -1, 2))
            for dx_, dy_, tone_ in shape:
                x_, y_ = sx + dx_, sy + dy_
                if 5 <= x_ < CELL - 5 and 5 <= y_ < CELL - 5 and 5 <= sy - 1:
                    out[y_, x_] = max(out[y_, x_], tone_)
    return out


SOCKETS = {  # skull face stamps, offsets (dx, dy) from the skull's projected centre; '#' socket, 'v' glow
    "front": {"sock": [(-3, -1), (-2, -1), (-3, 0), (-2, 0), (1, -1), (2, -1), (1, 0), (2, 0), (-1, 2), (0, 2)],
              "glow": [(-2, 0), (1, 0)], "teeth": [(-2, 4), (0, 4), (2, 4)]},
    "three": {"sock": [(-2, -1), (-2, 0), (-1, 0), (-1, -1), (2, -1), (3, -1), (2, 0), (3, 0), (1, 2)],
              "glow": [(-1, 0), (2, 0)], "teeth": [(-1, 4), (1, 4), (3, 4)]},
}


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

    # ---- tone: three hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_RIM[r] & CAST_ON, -9.0, v)      # only cloth takes cast shadows
    t0, t1 = REG_T0[r], REG_T1[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        keep = same & (((pt == 0) & (lit < t0 + T_HYST)) | ((pt == 1) & (lit > t0 - T_HYST) & (lit < t1 + T_HYST))
                       | ((pt == 2) & (lit > t1 - T_HYST)))
        tone = np.where(keep, pt, tone)
    # the flame lights what faces it
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["skull_top"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.60) ** 2)
        lift = solid & (e > 0.18) & (B["grp"] != GROUPS.index("skull")) & (B["grp"] != GROUPS.index("staff"))
        glow = solid & (e > 0.42) & REG_RIM[r]
        tone = np.where(lift, np.minimum(tone + 1, 2), tone)
    tone = np.where(FLAT[r], 1, tone)
    # tone islands of one pixel join their neighbours
    for _ in range(2):
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (3,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(3):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~FLAT[r]
        tone = np.where(lone, votes.argmax(-1), tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    img[glow] = REG_COL[r[glow], 3]
    if C["burst"] >= 1.0:        # the hit: the skull itself goes white-hot
        hot = solid & (reg == RI["skull"])
        img[hot] = np.where(tone[hot] == 0, REG_COL[RI["skull"], 2], REG_COL[RI["skull"], 3])

    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], 3]
    # ... and on the key's side the contour never falls below the light tone, so the
    # dark cloth keeps an edge on a dark floor
    open_l = ~shifted(solid, 0, 1, False)
    edge_l = solid & REG_RIM[r] & open_l & ~rim & (B["nrm"][..., 0] < 0.1)
    img[edge_l] = REG_COL[r[edge_l], 2]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = C_OUT

    # ---- stamps: the eyes in the cowl, the skull's face
    eyes_px = []
    if P["head_fwd"] @ VIEW > 0.15 and C["eyes"] >= 0:
        # a rigid pair on one pixel row: the eyes never drift against each other
        (lx, ly), (rx_, ry_) = project(P["eyes"][0]), project(P["eyes"][1])
        sp = max(3, int(round(abs(lx - rx_))))
        x0, iy = int(round(0.5 * (lx + rx_) - 0.5 * sp - 0.5)), int(math.floor(0.5 * (ly + ry_)))
        isvoid = lambda x_, y_: 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and FLAT[reg[y_, x_]]
        for sh in (0, 1, -1):        # both eyes or neither: nudge the pair a pixel if the cowl's edge covers one
            if isvoid(x0 + sh, iy) and isvoid(x0 + sh + sp, iy):
                eyes_px = [(x0 + sh, iy), (x0 + sh + sp, iy)]
                break
        for ix, iy in eyes_px:
            if C["eyes"] >= 1:
                for dy, dx in N4:
                    if solid[iy + dy, ix + dx] and FLAT[reg[iy + dy, ix + dx]]:
                        img[iy + dy, ix + dx] = C_FX["halo"] if C["eyes"] == 1 else C_FX["outer"]
        for ix, iy in eyes_px:
            img[iy, ix] = C_EYE if C["eyes"] == 0 else C_EYE_HOT
            if C["eyes"] == 0 and isvoid(ix, iy + 1) and isvoid(ix, iy + 2):
                img[iy + 1, ix] = C_FX["halo"]          # each pinpoint burns with a short dim tail
    if P["body_fwd"] @ VIEW > 0.2 and C["collapse"] < 0.3:      # the clasp: a 3 x 4 skull of bone
        kx, ky = project(P["clasp"])
        ix, iy = int(math.floor(kx)), int(math.floor(ky))
        kd = 6.0 - P["clasp"] @ VIEW
        if 2 < ix < CELL - 3 and 2 < iy < CELL - 4 and solid[iy, ix] and kd < B["dep"][iy, ix] + 0.05:
            bl, bb, bd = REG_COL[RI["clasp"], 2], REG_COL[RI["clasp"], 1], REG_COL[RI["clasp"], 0]
            for dx, dy, col in ((-1, -1, bl), (0, -1, bl), (1, -1, bb), (-1, 0, C_SOCKET), (0, 0, bl), (1, 0, C_SOCKET),
                                (-1, 1, bb), (0, 1, bb), (1, 1, bd), (0, 2, bd)):
                if solid[iy + dy, ix + dx] and kd < B["dep"][iy + dy, ix + dx] + 0.08:
                    img[iy + dy, ix + dx] = col
    # the back trim shows by how the STILL stands in this view, not frame by frame: a wind-up that twists him
    # a little further round must not flash the spine and the belt skull on for one frame (death keeps its own)
    if P.get("rest_body", P["body_fwd"] @ VIEW) < -0.2 and C["collapse"] < 0.3:     # bone trim: a spine stitched down the mantle's back
        pts = project(P["spine"])
        deps = 6.0 - P["spine"] @ VIEW
        seen, first = set(), None
        bl, bb = REG_COL[RI["clasp"], 2], REG_COL[RI["clasp"], 1]
        for (sx_, sy_), kd in zip(pts, deps):
            ix, iy = int(math.floor(sx_)), int(math.floor(sy_))
            if iy in seen or not (2 < ix < CELL - 2 and 2 < iy < CELL - 2):
                continue
            seen.add(iy)
            first = iy if first is None else first
            if (iy - first) % 2 == 0 and solid[iy, ix] and reg[iy, ix] == RI["mantle"] and kd < B["dep"][iy, ix] + 0.05:
                img[iy, ix] = bl
        # ... and a skull hung from the belt
        tx, ty = project(P["trophy"])
        ix, iy = int(round(tx)), int(math.floor(ty))
        kd = 6.0 - P["trophy"] @ VIEW
        bd, cord = REG_COL[RI["clasp"], 0], REG_COL[RI["belt"], 1]
        tpl = [".LLL.", "LLLLB", "LDLDB", "LLLBB", ".BDB."]
        if 4 < ix < CELL - 4 and 4 < iy < CELL - 4 and solid[iy, ix] and kd < B["dep"][iy, ix] + 0.06:
            okp = lambda x_, y_: solid[y_, x_] and kd < B["dep"][y_, x_] + 0.10
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    inside = 0 <= dy + 2 < 5 and 0 <= dx + 2 < 5 and tpl[dy + 2][dx + 2] != "."
                    near = any(0 <= dy + 2 + a < 5 and 0 <= dx + 2 + b < 5 and tpl[dy + 2 + a][dx + 2 + b] != "."
                               for a, b in N4)
                    if okp(ix + dx, iy + dy) and (inside or near):
                        ch = tpl[dy + 2][dx + 2] if inside else "o"
                        img[iy + dy, ix + dx] = {"L": bl, "B": bb, "D": C_SOCKET, "o": C_OUT}[ch]
            for dy in (-4, -5):
                if okp(ix, iy + dy) and reg[iy + dy, ix] != RI["belt"]:
                    img[iy + dy, ix] = cord
    if P["head_fwd"] @ VIEW < -0.1 and C["collapse"] < 0.3:     # the cowl's back seam
        pts, deps = project(P["seam"]), 6.0 - P["seam"] @ VIEW
        seen = set()
        for (sx_, sy_), kd in zip(pts, deps):
            ix, iy = int(math.floor(sx_)), int(math.floor(sy_))
            if (ix, iy) in seen or not (2 < ix < CELL - 2 and 2 < iy < CELL - 2):
                continue
            seen.add((ix, iy))
            if solid[iy, ix] and reg[iy, ix] == RI["hood"] and kd < B["dep"][iy, ix] + 0.04 and not rim[iy, ix]:
                img[iy, ix] = REG_COL[RI["hood"], max(int(tone[iy, ix]) - 1, 0)] if tone[iy, ix] > 0 else C_OUT
    face = P["skull_R"] @ np.array([0, -1.0, 0])
    if face @ VIEW > 0.2:
        sx, sy = project(P["skull"])
        cx_, cy_ = int(round(sx)), int(math.floor(sy))
        tpl = SOCKETS["front"] if abs(face[0]) < 0.25 else SOCKETS["three"]
        sgn = 1 if face[0] >= 0 else -1
        skull_px = solid & (reg == RI["skull"])

        def put(lst, col):
            for dx, dy in lst:
                x_, y_ = cx_ + (dx if sgn > 0 else -1 - dx), cy_ + dy
                if 0 <= x_ < CELL and 0 <= y_ < CELL and skull_px[y_, x_]:
                    img[y_, x_] = col

        put(tpl["sock"], C_SOCKET)
        put(tpl["teeth"], REG_COL[RI["skull"], 0])
        if C["glow"] > 0:      # the sockets burn while the flame does
            put(tpl["glow"], C_EYE if C["glow"] < 0.5 else C_EYE_HOT)

    # ---- the flame, behind the figure; its hard halo; then the outline over everything
    fl = flame_layer(P, int(round(C["f_ph"] / (2 * math.pi) * FRAMES)) % FRAMES)
    fl[solid] = 0
    ringm = ~solid & grow(solid)
    halo = (fl == 0) & grow(fl > 0) & ~solid & ~ringm
    if C["burst"] >= 1.0 or C["glow"] > 0.7:
        halo2 = (fl == 0) & ~halo & grow(halo) & ~solid & ~ringm
    else:
        halo2 = np.zeros_like(halo)
    for k, name in ((1, "outer"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    img[halo] = C_FX["halo"]
    img[halo2] = ci("38195d")
    img[ringm] = C_OUT
    # the outline stays dark against the flame but must not eat a lone flame pixel's neighbours
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0,
                          (halo | halo2)[..., None] * 1.0, np.full(solid.shape + (1,), C["glow"] + C["eyes"])], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, eyes_px=list(eyes_px)), ref


# ------------------------------------------------------------ the pinned face --
# The cowl's mouth is drawn ONCE per view, as the still shows it -- the black
# opening, the two eyes and their dim tails, the one-pixel rim round it -- and in
# every frame of idle, walk and attack that one picture rides on the hood in whole
# pixels. Without this the opening is re-rasterised every frame: the collar slides
# up into it whenever the hood lags the shoulders by a pixel, its edge crawls as
# the head sways by fractions of a pixel, and the eyes (stamped only where both
# land on black) drop out. Only the face is touched. What really stands in front
# of it (a hand, the staff, its skull, the near sleeve) stays in front; the collar
# and the FAR sleeve do not: they pass behind it. The death is left alone (there
# the cowl really empties and falls).
FACE_ANIMS = ("idle", "walk", "attack", "walk_attack")     # (walk_attack is pinned as cast, before it is moved down)
FACE_FAR_ARM = {45: "arm_l", 90: "arm_l", 135: "arm_l", 225: "arm_r", 270: "arm_r", 315: "arm_r"}
FACE_LOG = []
FACE_SLACK = int(arg("--face-slack", 1))


def face_info(B, P, state, view_deg):
    solid, reg = state["solid"], state["reg"]
    behind = np.array([g in ("hood", "mantle", "torso", FACE_FAR_ARM.get(view_deg)) for g in GROUPS])
    hx, hy = project(P["mouth"])
    return dict(solid=solid, void=solid & (reg == RI["void"]), lip=solid & (reg == RI["lip"]),
                hood=solid & (B["grp"] == GROUPS.index("hood")), cloth=solid & behind[B["grp"]],
                fore=solid & ~behind[B["grp"]], at=(float(hx), float(hy)),
                eyes_px=state["eyes_px"], eyes=P["C"]["eyes"])


def face_offset(ref, cur):
    """Whole pixels the hood has moved since the still. Measured on the picture, not
    on the model, so the face steps exactly when the drawn outline does: the still's
    dome (the hood from its crown down to the eye line, where no collar reaches) is
    laid over this frame's, and the shift with the fewest pixels out of place wins.
    Pixels hidden by a hand or the staff in either picture do not vote. Ties: nearest
    the head's own projected move, then the smaller shift."""
    rows = np.arange(CELL)[:, None]
    ycut = int(np.median(np.nonzero(ref["void"])[0]))
    dome = ref["hood"] & (rows <= ycut)
    px, py = int(round(cur["at"][0] - ref["at"][0])), int(round(cur["at"][1] - ref["at"][1]))
    best = None
    for dy in range(py - FACE_SLACK, py + FACE_SLACK + 1):
        for dx in range(px - FACE_SLACK, px + FACE_SLACK + 1):
            valid = ~(cur["fore"] | shifted(ref["fore"], dy, dx, False))
            cost = int(((shifted(dome, dy, dx, False) ^ (cur["hood"] & (rows <= ycut + dy))) & valid).sum())
            key = (cost, abs(dx - px) + abs(dy - py), abs(dx) + abs(dy), dy, dx)
            if best is None or key < best[0]:
                best = (key, dx, dy)
    return best[1], best[2]


def pin_face(img, ref_img, ref, cur, tag):
    if not ref["void"].any():
        return img                                     # a view that shows no face
    dx, dy = face_offset(ref, cur)
    opening = shifted(ref["void"], dy, dx, False)
    patch = shifted(grow(ref["void"], N8), dy, dx, False)
    src = shifted(ref_img, dy, dx, -1)
    src_ok = shifted(ref["cloth"], dy, dx, False)      # the still has cowl, collar or the opening itself here
    free = ~cur["fore"]
    out = img.copy()
    # inside the figure: the still's mouth replaces this frame's own
    area = (patch | cur["void"] | cur["lip"]) & cur["solid"] & free
    out[area & src_ok] = src[area & src_ok]
    stray = area & ~src_ok & (cur["void"] | cur["lip"])    # this frame's own mouth where the still has nothing to give
    out[stray] = REG_COL[RI["hood"], 0]
    # where the opening reaches past this frame's outline, the outline steps out with it
    ext = opening & ~cur["solid"] & free
    out[ext] = src[ext]
    out[~(cur["solid"] | ext) & grow(ext)] = C_OUT
    shown = opening & free
    if cur["eyes"] >= 1:                               # the cast: the same two eyes flare
        eyes = [(x + dx, y + dy) for x, y in ref["eyes_px"]]
        for ix, iy in eyes:
            for ey, ex in N4:
                if shown[iy + ey, ix + ex]:
                    out[iy + ey, ix + ex] = C_FX["halo"] if cur["eyes"] == 1 else C_FX["outer"]
        for ix, iy in eyes:
            if shown[iy, ix]:
                out[iy, ix] = C_EYE_HOT
    out[:1, :] = -1
    out[-1:, :] = -1
    FACE_LOG.append(dict(tag=tag, d=(dx, dy), pred=(int(round(cur["at"][0] - ref["at"][0])), int(round(cur["at"][1] - ref["at"][1]))),
                         n=int(ref["void"].sum()), shown=int(shown.sum()), stray=int(stray.sum()), ext=int(ext.sum()),
                         changed=int((out != img).sum())))
    return out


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
cells, refs = {}, {}
belt_row = {}
stats = []
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = AY_FIT
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    face = {}
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            if anim != "death":
                P["rest_body"] = float(pose("idle", 0, deg)["body_fwd"] @ VIEW)
            bufs[f] = (cast(P["W"]), P)
            belt_row[(dname, anim, f)] = int(math.floor(P["belt_top"]))
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                face[(anim, f)] = face_info(bufs[f][0], bufs[f][1], state, deg)
    if ("idle", 0) in face and "--no-face-pin" not in ARGV:      # the still's face, carried by the hood (see pin_face)
        ref_img = cells[(dname, "idle", 0)].copy()
        for (anim, f), info in face.items():
            if anim in FACE_ANIMS:
                cells[(dname, anim, f)] = pin_face(cells[(dname, anim, f)], ref_img, face[("idle", 0)], info, (dname, anim, f))
    for f in range(FRAMES):      # the walking cast was cast with the ground raised by the bob: now the picture goes down by it
        if (dname, "walk_attack", f) in cells and WA_UP[f]:
            cells[(dname, "walk_attack", f)] = shifted(cells[(dname, "walk_attack", f)], WA_UP[f], 0, -1)
            refs[(dname, "walk_attack", f)] = shifted(refs[(dname, "walk_attack", f)], WA_UP[f], 0, 0.0)
    print(f"[necro] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[necro] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[necro] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
if not PARTIAL:      # the roster's master palette = the union of every still's colours
    master = set()
    n_st = 0
    for fn_ in sorted(os.listdir(PIX)):
        if fn_.endswith(".png") and not any(fn_.endswith(s_) for s_ in ("_idle.png", "_walk.png", "_attack.png", "_death.png")):
            im_ = load_rgba(os.path.join(PIX, fn_))
            if im_.shape[:2] == (CELL, CELL):
                n_st += 1
                master |= {"%02x%02x%02x" % tuple(c_) for c_ in np.unique(im_[im_[..., 3] > 0][:, :3], axis=0).tolist()}
    out_ = [c_ for c_ in used if c_ not in master]
    print(f"[necro] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[necro] alpha values in the cells: {alphas}")
    for d_ in ("se", "ne"):
        cur_ = load_rgba(os.path.join(PIX, f"necromancer_{d_}.png"))
        cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
        robe_ = np.nonzero((cur_[..., :3] == np.array(hex_rgb("4b3175"), np.uint8)).all(-1).sum(1) >= 4)[0]
        print(f"[necro] {d_}: current sprite's robe colour spans rows {robe_.min()}..{robe_.max()}, so its body with "
              f"the outline is rows {robe_.min() - 1}..{cy_.max()} = {cy_.max() - robe_.min() + 2} px")
        new_ = cells[(d_, "idle", 0)]
        hood_ = [(p_["off"], p_["off"] + len(p_["V"])) for p_ in PARTS if p_["name"] == "hood"][0]
        AY = AY_VIEW[d_]
        top_ = int(math.floor(project(pose("idle", 0, dict(ALL_DIRS)[d_])["W"][hood_[0]:hood_[1]])[:, 1].min())) - 1
        ny_, nx_ = np.nonzero(new_ >= 0)
        print(f"[necro] {d_}: current sprite rows {cy_.min()}..{cy_.max()} (staff included); new: hood outline top row {top_}, "
              f"feet row {ny_.max()} -> body {ny_.max() - top_ + 1} px; with staff and flame rows {ny_.min()}..{ny_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        hood = np.nonzero((im >= 0).any(1))[0]
        print(f"[necro] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if m < 2 or ys.max() > BOT_ROW:
        print(f"[necro] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk", "walk_attack") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK and ("se", "idle", 0) in cells:      # where does the idle change without cause? (red, over frame 0)
    mark = np.zeros((CELL, CELL), dtype=bool)
    for a in range(FRAMES):
        b = (a + 1) % FRAMES
        d = cells[("se", "idle", a)] != cells[("se", "idle", b)]
        still = np.abs(refs[("se", "idle", a)] - refs[("se", "idle", b)]).max(-1) < 0.012
        mark |= d & ~grow(~still, N8)
    dbg = to_rgba(cells[("se", "idle", 0)])
    dbg[mark] = (255, 0, 0, 255)
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:72], BG_DARK), 6))
for _d, _ in DIRS:
    for _a in FACE_ANIMS:
        _l = [r for r in FACE_LOG if r["tag"][0] == _d and r["tag"][1] == _a]
        if _l:
            print(f"[face] {_d:>2} {_a:6s} opening {_l[0]['n']} px; hood moved " + " ".join("%+d,%+d" % r["d"] for r in _l) +
                  " (model says " + " ".join("%+d,%+d" % r["pred"] for r in _l) + ") | shown " + " ".join(str(r["shown"]) for r in _l) +
                  " | stray " + " ".join(str(r["stray"]) for r in _l) + " | past the outline " + " ".join(str(r["ext"]) for r in _l) +
                  " | px changed " + " ".join(str(r["changed"]) for r in _l))
for dname, _ in DIRS:   # the walking cast against the attack: above the belt it must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        out_ = []
        for f in range(FRAMES):
            up, mid = WA_UP[f], belt_row[(dname, "attack", f)]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            ys = np.nonzero(b_ >= 0)[0]
            out_.append(f"{f}:{int((a_[:mid + up] != b_[:mid + up]).sum())}/{int((a_[mid + up:] != b_[mid + up:]).sum())} B{ys.max()}")
        print(f"[necro] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below the belt's top row "
              f"({belt_row[(dname, 'attack', 0)]} in the still), and the lowest row: " + "  ".join(out_))
if WA_PRESS:
    _dn = {deg_: d_ for d_, deg_ in ALL_DIRS}
    print("[necro] walk_attack, set down on the ground row (view frame part: px it was short): " +
          "  ".join(f"{_dn[v_]} {f_} {n_}: {d_}" for v_, f_, n_, d_ in sorted(set(WA_PRESS))))
if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    outs = {dname: (lambda im: im)}
    for west, east in MIRROR.items():
        if east == dname:
            outs[west] = np.fliplr
    for dn, fn in outs.items():
        save_rgba(os.path.join(OUT, f"necromancer_{dn}.png"), fn(to_rgba(cells[(dname, "idle", 0)])))
        for a in done_anims:
            save_rgba(os.path.join(OUT, f"necromancer_{dn}_{a}.png"),
                      np.concatenate([fn(to_rgba(cells[(dname, a, f)])) for f in range(FRAMES)], 1))
        if "death" in done_anims:
            save_rgba(os.path.join(OUT, f"necromancer_corpse_{dn}.png"), fn(to_rgba(cells[(dname, "death", FRAMES - 1)])))
    for a in done_anims:   # review sheets: 2 rows of 4, 4x, on dark and on sand
        fr = [to_rgba(cells[(dname, a, f)])[6:78, 6:74] for f in range(FRAMES)]
        sheet = np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in fr[:4]], 1) for bg in (BG_DARK,)] +
                               [np.concatenate([big(flat(c, bg), 4) for c in fr[4:]], 1) for bg in (BG_DARK,)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet)

if all((d, "idle", 0) in cells for d, _ in ALL_DIRS):      # the eight stills in compass order, on dark and on sand
    order = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
    st = {d: to_rgba(cells[(d, "idle", 0)]) for d in order}
    save_rgba(os.path.join(OUT, "eight.png"),
              np.concatenate([np.concatenate([big(flat(st[d], bg), 4) for d in order[r:r + 4]], 1)
                              for bg in (BG_DARK, BG_SAND) for r in (0, 4)], 0))
    if all((d, a, FRAMES - 1) in cells for d, _ in ALL_DIRS for a in ("idle", "walk", "attack", "death")):
        # what the left views were (the right views mirrored: staff in the wrong hand, on a red-tinted
        # ground) against what they are now (green-tinted): idle 0, walk 2, attack 3, the corpse
        rows = []
        for a, f in (("idle", 0), ("walk", 2), ("attack", 3), ("death", FRAMES - 1)):
            row = []
            for west, east in (("sw", "se"), ("w", "e"), ("nw", "ne")):
                row.append(big(flat(np.fliplr(to_rgba(cells[(east, a, f)])), "443434"), 3))
                row.append(big(flat(to_rgba(cells[(west, a, f)]), "2c3a34"), 3))
            rows.append(np.concatenate(row, 1))
        save_rgba(os.path.join(OUT, "left_compare.png"), np.concatenate(rows, 0))

if all((d, a, FRAMES - 1) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):
    # the cast directly above the walking cast, 3x on dark: s, se, e, n, w
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), BG_DARK), 3)
                              for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))

cur = {d: load_rgba(os.path.join(PIX, f"necromancer_{d}.png")) for d in ("se", "ne")}
have = lambda d: (d, "idle", 0) in cells
if have("se") and have("ne"):
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    row = [cur["se"], new["se"], cur["ne"], new["ne"]]
    crop = lambda c: c[10:78, 8:72]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("se"):
    names = ["warlock", "lich", "mage", None, "knight", "archer", "skeleton"]
    row = [to_rgba(cells[("se", "idle", 0)]) if n is None else load_rgba(os.path.join(PIX, f"{n}_se.png")) for n in names]
    crop = lambda c: c[8:78, 10:70]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
    for d in [d for d, _ in DIRS if d in ("se", "ne")]:
        z = to_rgba(cells[(d, "idle", 0)])[12:76, 10:72]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))
    stills =[to_rgba(cells[(d, "idle", 0)])[10:78, 8:72] for d, _ in DIRS]
    save_rgba(os.path.join(VIEWS, "stills.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            save_rgba(os.path.join(curdir, f"necromancer_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"necromancer_{d}_{a}.png")))
    try:
        res = subprocess.run(["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--cell={CELL}",
                              "--scale=3", "--bg=" + BG_DARK, curdir, OUT], capture_output=True, text=True, timeout=120)
        print("[necro]", (res.stdout or res.stderr).strip())
        # the left views: walk and cast; the row above them is the mirrored set they replace, if it was kept
        old = os.path.join(HERE, "out_before_trueleft")
        res = subprocess.run(["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview_left.gif"), f"--cell={CELL}",
                              "--scale=3", "--bg=" + BG_DARK, "--cols=sw:walk,w:walk,nw:walk,sw:attack,w:attack,nw:attack"]
                             + ([old] if os.path.isdir(old) else []) + [OUT], capture_output=True, text=True, timeout=120)
        print("[necro]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[necro] gif failed:", ex)

if "--blend" in ARGV:      # the model itself, posed as the s still, for anyone who wants to open it in Blender
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Wb = pose("idle", 0, 0)["W"]
    mats = {}
    for p in PARTS:
        me = bpy.data.meshes.new(p["name"])
        me.from_pydata(Wb[p["off"]:p["off"] + len(p["V"])].tolist(), [], p["F"].tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        ramp = REGIONS[int(p["rf"][0])][1]
        if ramp not in mats:
            m = bpy.data.materials.new(ramp)
            m.diffuse_color = tuple((v / 255.0) ** 2.2 for v in hex_rgb(RAMPS[ramp][1])) + (1.0,)
            mats[ramp] = m
        me.materials.append(mats[ramp])
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(p["name"], me))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "necromancer.blend"))
    print("[necro] wrote", os.path.join(OUT, "necromancer.blend"))
print(f"[necro] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
