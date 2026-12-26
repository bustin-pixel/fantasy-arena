"""Bonecaller -- the ranged caster of The Bonefields, a Blender-built, Blender-animated monster drawn as
hard pixel art in the language of the game's pixel roster (public/sprites/pixel/blender).

  blender -b --factory-startup -P tools/blender-sprites/bonecaller/bonecaller.py

The pipeline is the Warlock's (../warlock/warlock.py, copied here and reshaped; that folder is not
touched): the model is posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH,
K x K rays a pixel) into region / normal / depth buffers, and the picture is then DECIDED per pixel --
which material, which of its three tones, outline, overlap line, rim -- straight in palette colours.
Nothing is rendered through EEVEE / Cycles and no window opens.

The Bonecaller: an undead grave-priest that hangs back and claws skeletons up out of the ground. Gaunt
where the Necromancer is stocky, dusty grey-violet where he is deep purple, and a bare SKULL in the cowl
where he has a black void. Tattered grave-robes with a slit, ragged hem; a deep cowl with a tail hanging
down the back; a string of vertebrae round the neck with a tooth for a pendant; a rope belt with finger
bones hanging from it; bone feet. In the RIGHT hand (every view, every clip) a gnarled staff with a
bundle of three long bones lashed round its head and a small, steady grave-light caught between them.
The LEFT arm is bare bone from the elbow and is held up, the clawed hand beckoning. It dies as its
skeletons do: the light goes out, the robe empties and drops onto a heap of bones, the skull in the
cowl on top, the clawed hand lying out of it.

Small marks (the necklace's beads, the rope's twist, the skull's sockets on the corpse) are not
geometry: they are painted in the model's REST space (decals(), below) and looked up per ray, so they
sit still on what carries them. The skull's face (sockets, eye glints, nose) is a rigid stamp whose
shape is decided ONCE per view from the still and then only moved in whole pixels with the head.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72 (anchor
(40, 72)), no ground shadow; bonecaller_<dir>.png, bonecaller_<dir>_{idle,walk,attack,death,walk_attack}.png
(8 frames), bonecaller_corpse_<dir>.png; all eight dirs (s se e ne n nw w sw) are rendered for real:
nothing is mirrored, a mirror image would move the staff to the left hand. Plus compare.png (the side
of the current sprite is empty: this monster has none), eight.png, corpses.png, lineup.png (beside the
game's Knight, Skeleton, Necromancer and Ogre), walk_attack_compare.png, all.gif, walk_attack.gif and
sheets in out/_views.

The walking cast (walk_attack: the game draws it in place of the attack while it casts ON THE MOVE, at
the same frame index, and may swap the two at any frame): the cast from the belt up, frame for frame,
over the walk's skirt and feet. The upper body is the attack's own picture, lowered by the walk's bob
in whole pixels. See THE WALKING CAST below.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip the gifs                --blend  also save out/bonecaller.blend
  --no-cast        no cast shadows on cloth     --out <dir>   --elev 30   --scale <px/unit>
(--dirs, --anims and --quick skip the roster-palette report and the gifs.)

Model axes: X = side (+X is its LEFT), -Y = front, Z = up. The staff is in the RIGHT hand (-X) in every
view and every clip: one body, only the camera turns. In sw, w and nw that hand is on the far side of
the body, so VIEW_TWEAK carries the staff a little forward or out to keep it clear of the robe and cowl. In e the
raised claw is on the far side, behind the cowl; there VIEW_TWEAK holds it lower so that no fingertip shows over it.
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
TOP_ROW, BOT_ROW = 25, 72  # the cowl's peak and the feet in the S still (outline rows): 48 px, the roster's human height
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
# all eight are rendered for real: a mirrored view would put the staff in his LEFT hand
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
OUTLINE = "1b1531"       # the roster's rule: the darkest shade of the unit's own hue (the Necromancer's line colour)
ROBE = ("312748", "4b3f6b", "62548a", "9086b8")     # dusty grave violet: 4b3f6b is units.ts' colour; the two above it are NEW too
BONE = ("6f6a55", "a89e7f", "ded4b4", "ded4b4")     # the Skeleton's bone
RAMPS = {  # shadow, base, light, rim / glow
    "robe":    ROBE,
    "mantle":  ROBE,
    "void":    ("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
    "inside":  ("241f2e", "241f2e", "241f2e", "241f2e"),     # the lining, seen through the slits of the hem
    "bone":    BONE,
    "socket":  ("17141f", "17141f", "17141f", "17141f"),
    "wood":    ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "cord":    ("3a2718", "5b3f26", "7d5a36", "7d5a36"),
    "thread":  ("3a2718", "3a2718", "3a2718", "3a2718"),
}
FX = {"halo": "4f2d79", "outer": "8158ab", "mid": "c4b5fd", "core": "dde3ec"}
ACCENT = "c4b5fd"                      # units.ts accent: the eye glints and the grave-light
NEW_COLOURS = {"4b3f6b", "62548a", "9086b8"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_EYE_HOT, C_SOCKET, C_WHITE = ci("a78bfa"), ci("dde3ec"), ci("17141f"), ci("dde3ec")

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, -0.20, 0.80, True),
    ("sleeve", "robe", 1.0, -0.20, 0.80, True),
    ("mantle", "mantle", 1.0, -0.20, 0.80, True),
    ("hood", "mantle", 1.0, -0.20, 0.80, True),
    ("lip", "mantle", 1.2, -0.30, 0.50, False),
    ("void", "void", 0.9, 0, 9, False),
    ("inside", "inside", 0.8, 0, 9, False),
    ("skull", "bone", 1.3, -0.25, 0.45, False),
    ("socket", "socket", 1.3, 0, 9, False),
    ("bone", "bone", 1.6, -0.25, 0.45, False),
    ("wood", "wood", 1.5, -0.05, 0.50, False),
    ("cord", "cord", 1.3, -0.10, 0.55, False),
    ("bead", "bone", 1.5, -0.25, 0.55, False),
    ("thread", "thread", 1.2, 0, 9, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("void", "inside", "socket", "thread") for r in REGIONS])
CLOTH = np.array([r[0] in ("robe", "sleeve", "mantle", "hood") for r in REGIONS])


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
GROUPS = ["", "skirt", "torso", "mantle", "hood", "skull", "arm_r", "arm_l", "fore_l", "hand_r", "hand_l", "staff", "crown",
          "charm", "foot_l", "foot_r", "pile"]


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


# --- proportions: a gaunt figure, not the casters' stocky one -- a small skull deep in the cowl, narrow
# shoulders, a long robe. It stoops a little and the head cranes forward.
Z_WAIST = 0.455
NECK = np.array([0.0, -0.010, 0.790])
SHO = np.array([0.160, 0.0, 0.745])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.215
UP_L, FORE_L = 0.200, 0.205            # the left arm: shoulder -> elbow (sleeve), elbow -> wrist (bare bone)
STAFF_BELOW, STAFF_ABOVE = 0.510, 0.425  # grip -> foot, grip -> where the bones are lashed on
SA = STAFF_ABOVE
HUNCH = 5.0                            # degrees the torso leans forward at rest

# ---- skirt: a narrow A-line of old cloth, its hem rotted into slits and tatters
SK_NU, SK_NV = 96, 14
_NOTCH = [(-84, 11, 0.180), (-58, 9, 0.060), (-24, 13, 0.170), (0, 8, 0.050), (22, 14, 0.215),
          (52, 11, 0.120), (80, 10, 0.200), (106, 10, 0.090), (134, 12, 0.190), (163, 10, 0.110), (-166, 12, 0.200),
          (-138, 10, 0.100), (-110, 10, 0.150)]


def hem_z(a):
    d = math.degrees(a)
    d = (d + 180) % 360 - 180
    z = 0.006 + 0.012 * hash1(int((d + 180) / 9)) + 0.040 * math.exp(-((d / 50.0) ** 2))   # shorter in front: the feet show
    for c, w, dep in _NOTCH:
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, dep * max(0.0, 1.0 - dd / w))
    return z


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.152 + 0.112 * v ** 1.05
    ry = 0.132 + 0.098 * v ** 1.05
    fold = 1.0 + (0.008 + 0.070 * v) * math.cos(7 * a + 0.6) + 0.028 * v * math.cos(12 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


_sk = band(skirt_fn, SK_NU, SK_NV)
P_SKIRT = part("skirt", _sk, "robe", "inside", group="skirt", center=axis_center)
SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])

# ---- hood: a deep cowl lofted back to front, with a low peak and a tail that hangs down behind the neck
HOOD_SEG = 32
_HOOD = [  # y, rx, rz, cz, shear, peak, scoop (the lip is cut back at the cheeks, so the skull shows in profile)
    (0.215, 0.026, 0.026, 0.862, 0.0, 0.000, 0.0),    # the nape
    (0.190, 0.078, 0.074, 0.884, 0.0, 0.010, 0.0),
    (0.125, 0.122, 0.118, 0.900, 0.0, 0.034, 0.0),
    (0.060, 0.139, 0.134, 0.905, 0.0, 0.080, 0.0),
    (0.010, 0.142, 0.137, 0.904, 0.0, 0.128, 0.0),    # the peak, drawn up over the crown: far enough forward to show from behind
    (-0.075, 0.141, 0.136, 0.901, -0.04, 0.022, 0.010),
    (-0.125, 0.137, 0.133, 0.899, -0.08, 0.006, 0.035),
    (-0.158, 0.130, 0.130, 0.898, -0.10, 0.002, 0.055),   # the lip's outer edge
    (-0.161, 0.108, 0.113, 0.896, -0.10, 0.010, 0.055),   # ... its inner edge: the band that catches the light
]
_HOLLOW = [(-0.161, 0.108, 0.113, 0.896, -0.10, 0.010, 0.055), (-0.090, 0.106, 0.112, 0.900, 0.0, 0.008, 0.0),
           (0.050, 0.080, 0.082, 0.905, 0.0, 0.0, 0.0)]


def _hood_ring(y, rx, rz, cz, sh, pk, sc):
    out = []
    for i in range(HOOD_SEG):
        a = 2 * math.pi * i / HOOD_SEG
        x, z = rx * math.sin(a), rz * math.cos(a)
        if z < 0:
            z *= 0.90
        else:
            z += pk * (1.0 - abs(math.sin(a))) ** 2.1       # a tip drawn up out of the arch: the ridge of the peak
        out.append((x, y - sh * z + sc * math.sin(a) ** 2, cz + z))
    return out


P_HOOD = part("hood", loft([_hood_ring(*r) for r in _HOOD], caps=(True, False)), "hood", "void", group="hood",
              center=lambda p: (0.0, min(p[1], 0.205), float(np.interp(p[1], [r[0] for r in _HOOD][::-1], [r[3] for r in _HOOD][::-1]))))
_lip = (P_HOOD["F"].min(1) // HOOD_SEG) == len(_HOOD) - 2
_V, _F = P_HOOD["V"], P_HOOD["F"]
_n = np.cross(_V[_F[:, 1]] - _V[_F[:, 0]], _V[_F[:, 2]] - _V[_F[:, 0]])
_flip = _lip & (_n[:, 1] > 0)
_F[_flip] = _F[_flip][:, ::-1]
P_HOOD["rf"][_lip] = RI["lip"]
part("hollow", loft([_hood_ring(*r) for r in _HOLLOW], caps=(False, True)), "void", "void", group="hood")

# ---- the skull in the cowl: a cranium and a narrower jaw (hood space)
SKULL_C = np.array([0.0, -0.058, 0.914])
part("skull", superellipsoid(0.172, 0.172, 0.152, 0.9, 0.9, U=16, V=10, c=tuple(SKULL_C)), "skull", group="skull", caster=False)
part("jaw", superellipsoid(0.120, 0.100, 0.090, 0.75, 0.8, U=12, V=8, c=(0.0, -0.095, 0.828)), "skull", group="skull", caster=False)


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


def long_bone(p0, p1, r=0.017, k0=0.026, k1=0.026, seg=8):
    """A long bone from p0 to p1: a shaft a little waisted in the middle, a knob at either end (k = its radius, 0 = none)."""
    p0, p1 = np.array(p0, dtype=float), np.array(p1, dtype=float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    Rm = aim((0, 0, 1), (0, -1, 0), d, (0.02, -1, 0.03))
    geos = [tube([(0.0, r, r), (L * 0.5, r * 0.80, r * 0.80), (L, r, r)], seg=seg, sub=2)]
    for z, k in ((0.0, k0), (L, k1)):
        if k > 0:
            geos.append(superellipsoid(2 * k, 2 * k, 1.8 * k, U=8, V=6, c=(0, 0, z)))
    return moved(merge(*geos), *p0, M=Rm)


# ---- torso, rope belt
part("torso", tube([(0.395, 0.150, 0.130), (0.520, 0.152, 0.128), (0.640, 0.158, 0.124), (0.725, 0.146, 0.112),
                    (0.778, 0.074, 0.068)], seg=28), "robe", group="torso")
part("belt", tube([(0.432, 0.166, 0.144), (0.452, 0.178, 0.156), (0.472, 0.166, 0.144)], seg=28, sub=1,
                  caps=(False, False)), "cord", group="torso", center=axis_center)

# ---- mantle: the cowl's own short cape, its edge frayed
MA_NU, MA_NV = 72, 9


def _rag(a):
    """0 where the edge hangs longest, towards 1 where it is torn short."""
    return (0.5 + 0.5 * math.sin(7 * a + 0.8)) * (0.55 + 0.45 * math.sin(3 * a + 2.1)) ** 2


def mantle_fn(u, v):
    a = 2 * math.pi * u
    back = math.exp(-(((a - math.pi) / 0.70) ** 2))
    front = math.exp(-((min(a, 2 * math.pi - a) / 0.55) ** 2))
    vv = v * (1.0 - 0.34 * _rag(a))
    z = 0.806 - (0.120 + 0.105 * back + 0.050 * front) * vv ** 1.30
    s = math.sin(min(vv * (1.0 + 0.10 * back), 1.0) * math.pi / 2) ** 0.80
    rx = 0.086 + (0.214 - 0.086) * s
    ry = 0.080 + (0.170 - 0.080) * s
    fold = 1.0 + 0.030 * vv * math.cos(8 * a)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.006, z)


P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "inside", group="mantle", center=axis_center)
MA_V = np.array([j / MA_NV for j in range(MA_NV + 1) for _ in range(MA_NU)])
MA_A = np.array([2 * math.pi * (i / MA_NU) for _ in range(MA_NV + 1) for i in range(MA_NU)])

# ---- the right arm: a bell sleeve down to the fist on the staff (built hanging down -Z from the shoulder)
part("arm_r", tube([(0.035, 0.050, 0.050), (-0.010, 0.068, 0.068), (-0.090, 0.066, 0.068), (-0.150, 0.080, 0.084),
                    (-0.215, 0.104, 0.112)], seg=20, caps=(True, False)),
     "sleeve", "inside", group="arm_r", center=axis_center, caster=False)
part("hand_r", superellipsoid(0.078, 0.078, 0.088, 0.85, 0.85, U=12, V=8), "bone", group="hand_r", caster=False)

# ---- the left arm: the sleeve has slid back to the elbow, the forearm is bare bone and ends in a claw
part("arm_l", tube([(0.035, 0.050, 0.050), (-0.010, 0.066, 0.066), (-0.100, 0.064, 0.066), (-0.160, 0.074, 0.078),
                    (-UP_L - 0.012, 0.080, 0.088), (-UP_L - 0.034, 0.050, 0.056)], seg=20, caps=(True, True)),      # bunched at the elbow: no hole
     "sleeve", "inside", group="arm_l", center=axis_center, caster=False)
# forearm: origin at the elbow, +Z to the wrist
part("fore_l", long_bone((0, 0, -0.030), (0, 0, FORE_L), r=0.020, k0=0.0, k1=0.024), "bone", group="fore_l", caster=False,
     center=seg_center(((0, 0, -0.03), (0, 0, FORE_L))))
# hand: origin at the wrist, +Z on along the forearm, the palm faces -Y; three fingers and a thumb, hooked
_FING = [((-0.020, 0.0, 0.050), (-0.052, -0.004, 0.102), (-0.068, -0.040, 0.138)),
         ((0.000, 0.0, 0.056), (0.000, 0.004, 0.114), (0.000, -0.044, 0.152)),
         ((0.020, 0.0, 0.050), (0.052, -0.004, 0.102), (0.068, -0.040, 0.138)),
         ((-0.022, -0.010, 0.015), (-0.054, -0.058, 0.030), (-0.058, -0.086, 0.066))]     # the thumb, set against them: a claw from the side too
_hand_geo = [superellipsoid(0.066, 0.036, 0.066, 0.8, 0.8, U=10, V=6, c=(0.0, 0.0, 0.030))]
_hand_segs = [((0, 0, 0.005), (0, 0, 0.055))]
for _f in _FING:
    _hand_geo.append(sweep(catmull(list(_f), 3), lambda t: 0.0165 - 0.004 * t, seg=6, up=(1, 0, 0)))
    _hand_segs += [(_f[0], _f[1]), (_f[1], _f[2])]
part("hand_l", merge(*_hand_geo), "bone", group="hand_l", caster=False, center=seg_center(*_hand_segs))

# ---- staff (origin at the grip, +Z up the shaft): a gnarled grave-stake; three long bones are lashed round
# its head with cord and splay out above it. Three-fold round the shaft, so it is one thing from every side.
_shaft = catmull([(0.004, 0.0, -STAFF_BELOW + 0.030), (-0.008, 0.004, -0.38), (0.008, -0.004, -0.22),
                  (-0.006, 0.002, -0.08), (0.0, 0.0, 0.0), (0.006, -0.003, 0.12), (-0.006, 0.002, 0.26),
                  (0.0, 0.0, SA + 0.020)], 4)


def _shaft_r(t):
    return 0.0225 * (1.0 + 0.10 * math.sin(t * 40.0)) * (1.0 - 0.25 * max(0.0, t - 0.85) / 0.15)


part("shaft", merge(sweep(_shaft, _shaft_r, seg=8, up=(0, 1, 0)),
                    tube([(-STAFF_BELOW, 0.005, 0.005), (-STAFF_BELOW + 0.040, 0.022, 0.022)], seg=8, sub=1)),
     "wood", group="staff", caster=False)
part("bind", tube([(SA - 0.085, 0.036, 0.036), (SA - 0.055, 0.044, 0.044), (SA - 0.025, 0.036, 0.036)], seg=10, sub=1),
     "cord", group="staff", caster=False)
CROWN = []      # (foot, tip) of each bone, staff space
for _k, (_deg, _len, _out) in enumerate(((270, 1.00, 1.00), (30, 0.84, 1.10), (150, 1.12, 0.92))):
    _c, _s = math.cos(math.radians(_deg)), math.sin(math.radians(_deg))
    _p0 = (0.030 * _c, 0.030 * _s, SA - 0.125)
    _p1 = (0.108 * _out * _c, 0.108 * _out * _s, SA - 0.125 + 0.270 * _len)
    CROWN.append((_p0, _p1))
    part(f"crown{_k}", long_bone(_p0, _p1, r=0.0175, k0=0.022, k1=0.036), "bone", group="crown", caster=False,
         center=seg_center((_p0, _p1)))
LIGHT = np.array([0.0, 0.0, SA + 0.105])      # the grave-light hangs between the three

# ---- feet: bone
_foot = merge(superellipsoid(0.085, 0.175, 0.066, 0.8, 0.9, U=12, V=6, c=(0.0, -0.025, 0.033)),      # ... and a shin, seen through the slits
              long_bone((0.0, 0.030, 0.045), (0.0, 0.045, 0.300), r=0.022, k0=0.028, k1=0.0))
_fcen = seg_center(((0.0, -0.08, 0.033), (0.0, 0.03, 0.033)), ((0.0, 0.030, 0.045), (0.0, 0.045, 0.300)))
part("foot_l", _foot, "bone", group="foot_l", caster=False, center=_fcen)
part("foot_r", _foot, "bone", group="foot_r", caster=False, center=_fcen)

# ---- finger bones hanging from the belt (each built hanging down -Z from where it is tied on)
CHARMS = []     # (name, attach point in torso space, belt angle in degrees: 0 = front, + = its left)
for _k, (_deg, _len) in enumerate(((20, 0.105), (46, 0.074), (76, 0.094), (-128, 0.086))):
    _a = math.radians(_deg)
    CHARMS.append((f"ch{_k}", np.array([0.186 * math.sin(_a), -0.164 * math.cos(_a), 0.440]), _deg))
    part(f"ch{_k}", long_bone((0, 0, 0.0), (0, 0, -_len), r=0.0165, k0=0.0, k1=0.022), "bone", group="charm", caster=False,
         center=seg_center(((0, 0, 0), (0, 0, -_len))))

# ---- the heap it leaves: long bones that slide out from under the robe as it empties (root space, on the ground)
PILE = []
for _k, (_p0, _p1) in enumerate((((-0.40, 0.02, 0.026), (-0.19, -0.11, 0.026)),
                                 ((0.16, -0.17, 0.026), (0.38, -0.05, 0.030)),
                                 ((0.24, 0.16, 0.026), (0.40, 0.03, 0.050)),
                                 ((-0.30, 0.20, 0.026), (-0.12, 0.26, 0.026)),
                                 ((-0.06, -0.24, 0.026), (0.10, -0.25, 0.026)))):
    PILE.append(f"pb{_k}")
    part(f"pb{_k}", long_bone(_p0, _p1, r=0.019, k0=0.028, k1=0.028), "bone", group="pile", caster=False,
         center=seg_center((_p0, _p1)))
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


def rest_vertex(name, pt):
    """Global index of the vertex of a part that is nearest to a rest-space point."""
    p = PARTS[PN[name]]
    return p["off"] + int(np.argmin(((p["V"] - np.asarray(pt, dtype=float)) ** 2).sum(1)))



# ---- decals: marks painted in rest space (region overrides for the hit points of one frame)
NK_Z, NK_DIP, NK_N = 0.744, 0.058, 16      # the string of vertebrae: its height on the mantle, how far it hangs in front, beads
EYE_L, EYE_R = np.array([0.040, -0.142, 0.930]), np.array([-0.040, -0.142, 0.930])     # hood space
NOSE = np.array([0.0, -0.146, 0.888])
SOCK_ON = False   # the corpse: the skull's sockets are painted on the bone itself (upright, the face is a stamp)


def ahash(i):
    v = np.sin(np.asarray(i, dtype=float) * 12.9898 + 4.1414) * 43758.5453
    return v - np.floor(v)


def decals(pidx, rest, reg):
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    a = np.arctan2(x, -y)                        # 0 = front, + = its left
    # the belt is a rope: a dark turn every so often
    reg[(pidx == PN["belt"]) & (np.mod(a * (16 / (2 * math.pi)) + z * 22.0, 1.0) < 0.30)] = RI["thread"]
    # the string of vertebrae: bone beads on a dark thread, dipping to a tooth on the chest
    mn = (pidx == PN["mantle"]) & (reg == RI["mantle"])
    zn = NK_Z - NK_DIP * np.exp(-((a / 0.80) ** 2))
    on = mn & (np.abs(z - zn) < 0.0230) & (np.abs(a) < 1.40)       # it goes under the cowl behind the shoulders
    bead = np.mod(a * (NK_N / (2 * math.pi)) + 0.5, 1.0) < 0.64
    reg[on & bead] = RI["bead"]
    reg[on & ~bead] = RI["thread"]
    reg[mn & (np.abs(a) < 0.17) & (z < zn) & (z > zn - 0.052)] = RI["bead"]
    if SOCK_ON:
        sk = pidx == PN["skull"]
        for e in (EYE_L, EYE_R):
            reg[sk & (y < -0.08) & (((x - e[0]) / 0.026) ** 2 + ((z - e[2]) / 0.024) ** 2 < 1.0)] = RI["socket"]
        reg[sk & (y < -0.08) & ((x / 0.012) ** 2 + ((z - NOSE[2]) / 0.016) ** 2 < 1.0)] = RI["socket"]
    return reg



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


G_REST = np.array([-0.340, -0.030, 0.520])
A_REST = unitv((-0.04, -0.02, 1.0))
LH_REST = np.array([0.405, 0.000, 0.795])     # the left wrist (torso space): the claw is held up beside the cowl
EL_REST = np.array([0.345, -0.015, 0.605])     # ... over its elbow: the forearm stands almost upright, well out from the body
LH_DEAD = np.array([0.400, -0.090, 0.058])     # where they come to lie (root space)
EL_DEAD = np.array([0.240, -0.020, 0.050])
BECK_REST = 14.0                               # degrees the claw is bent at the wrist at rest
HEAD_DOWN = 0.0                                # degrees the head cranes forward of the level cowl
# per view: the head turns a little towards the picture plane, and the staff arm
# reaches less where it would otherwise stand in front of the body
VIEW_TWEAK = {0: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0), 45: dict(h_yaw=-14.0, palm=0.50, reach=1.0, gy=0.0, raise_=1.0),
              90: dict(h_yaw=-24.0, reach=0.62, gy=-0.33, raise_=1.0, claw=-0.260), 135: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              180: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              # the true left-facing views: the head-turn signs flip; the staff is still in the RIGHT hand, which
              # is now on the far side of the body, so it stands higher in the picture (it is planted farther away)
              # claw: from the e side the raised hand is behind the cowl, so it is a little lower: no stray fingertip over it
              # swing: in the death the staff comes round the sinking cowl on its way down, not through it
              225: dict(h_yaw=0.0, reach=1.0, gy=0.10, raise_=1.0),
              270: dict(h_yaw=24.0, reach=0.45, gy=-0.30, raise_=1.0, swing=0.20),
              315: dict(h_yaw=14.0, reach=0.92, gy=-0.12, raise_=1.0, swing=0.20)}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # hood, on top of the torso (h_up in px)
        G=G_REST.copy(), A=A_REST.copy(),                            # staff: grip point, shaft direction (root space)
        lh=LH_REST.copy(), el=EL_REST.copy(), beck=0.0,              # left wrist and elbow (torso space); the claw's rock at the wrist
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.006, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.004, 0.0), m_lift=0.0,           # mantle
        feet=((0.075, -0.120, 0.0, 10.0), (-0.075, -0.120, 0.0, -10.0)),   # x, y, z, toe-out (left, right)
        ch=(0.0, 0.0),                                               # the belt's finger bones: swing (deg), phase
        flame=1.0, burst=0.0, burst_r=0.0, sparks=0.0, glow=0.0, eyes=0, wisps=0,
        collapse=0.0, fall=0.0)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame         0     1      2      3      4      5      6     7
# the staff is lifted and drawn back (1, 2), driven forward and down at the target (3: the bolt leaves),
# held there (4, 5) and brought home (6); 0 and 7 are the still. The claw is drawn in, then flung open.
A_BZ = [0, 0, 1, -1, -1, 0, 0, 0]                      # px
A_PITCH = [0, -4, -7, 9, 8, 5, 1, 0]                   # rears back, then drives the spell forward
A_YAW = [0, -5, -9, 9, 8, 5, 1, 0]                     # the staff shoulder goes back, then through
A_ROLL = [0, 1, 2, -2, -2, -1, 0, 0]
A_HPITCH = [0, -5, -8, 6, 5, 3, 0, 0]
A_G = [None, (-0.336, 0.000, 0.590), (-0.326, 0.030, 0.680), (-0.335, -0.210, 0.505), (-0.336, -0.204, 0.508),
       (-0.355, -0.110, 0.530), (-0.345, -0.050, 0.525), None]
A_A = [None, (-0.03, 0.10, 1.0), (-0.01, 0.22, 1.0), (-0.09, -1.12, 1.0), (-0.09, -1.06, 1.0), (-0.20, -0.34, 1.0),
       (-0.09, -0.10, 1.0), None]
A_CLAWY = [0, -0.02, -0.04, -0.17, -0.17, -0.12, -0.04, 0]   # e only (VIEW_TWEAK claw): the hand stays behind the cowl as the body turns
A_GYK = [1, 1, 1, 0.20, 0.22, 0.70, 0.95, 1]           # the side views' own reach (VIEW_TWEAK gy) gives way to the thrust
A_LH = [None, (0.410, 0.020, 0.812), (0.412, 0.040, 0.835), (0.415, 0.055, 0.860), (0.415, 0.052, 0.856),
        (0.411, 0.035, 0.830), (0.407, 0.010, 0.803), None]
A_EL = [None, (0.346, 0.000, 0.615), (0.346, 0.015, 0.628), (0.350, 0.020, 0.655), (0.350, 0.018, 0.652),
        (0.348, 0.008, 0.630), (0.346, -0.008, 0.610), None]
A_BECK = [0, -10, -20, -4, -4, -2, 0, 0]
A_FLARE = [0, -0.02, -0.03, 0.10, 0.08, 0.04, -0.01, 0]
A_MLIFT = [0, 0.2, 0.5, 0.9, 0.7, 0.3, -0.1, 0]
A_FLAME = [1.0, 1.0, 1.6, 1.0, 1.6, 1.0, 1.0, 1.0]     # the light swells on the wind-up, bursts on 3, settles
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [0, 0, 0, 6.3, 7.5, 9.5, 0, 0]          # the burst's radius, then the ring of motes it leaves
A_SPARKS = [0, 0, 0, 0, 1.0, 2.0, 0, 0]
A_GLOW = [0, 0, 0.5, 1.0, 0.7, 0.4, 0, 0]
A_EYES = [0, 0, 1, 2, 2, 1, 0, 0]

W_BOB = [0, -1, -1, 0, 0, -1, -1, 0]                   # px: a glide -- it sinks a pixel onto each step


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes (out of habit): the shoulders rise a pixel
        C.update(b=(0, 0, px_up(up)),       # the cowl rides with them, whole pixels only: its opening and the skull keep one shape
                 sway=(0.014 * math.sin(ph - 0.8), 0.007 * math.sin(ph - 1.6)), flut=(0.012, ph),
                 m_flut=(0.005, ph - 0.7), lh=LH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)),
                 beck=11.0 * math.sin(ph - 0.4), ch=(7.0, ph))
    elif anim == "walk":
        bob = W_BOB[f]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.075, -0.085 * c - 0.04, 0.040 * max(0.0, -s), 10.0)
        fr = (-0.075, 0.085 * c - 0.04, 0.040 * max(0.0, s), -10.0)
        # the staff is planted at 0, the body walks past it, then it is lifted and swung on 4..7
        if f < 4:
            foot = np.array([G_REST[0] + 0.020, -0.085 + 0.080 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([G_REST[0] + 0.020, -0.005 - 0.080 * ease(t), 0.050 * math.sin(math.pi * t)])
        G = np.array([G_REST[0], -0.070 + 0.014 * c, G_REST[2] + px_up(bob) + (0.012 if f >= 4 else 0.0)])
        # it glides: the body is carried level and only sinks and rises, in whole pixels, so the skull, the cowl's
        # opening and the beads keep one shape; the hem, the mantle's edge, the charms, the claw and the staff do the moving
        C.update(b=(0.0, -0.008, px_up(bob)), pitch=3.0, h_pitch=-1.5,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.020 * c, 0.008 * math.cos(2 * ph)), beck=8.0 * s,
                 sway=(-0.020 * math.sin(ph - 0.7), 0.030 + 0.014 * math.cos(2 * ph - 0.6)),
                 knee=(0.050 * max(0.0, math.cos(ph - 0.5)), 0.050 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.018, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.008 * math.sin(ph - 0.9), 0.014 + 0.006 * math.cos(2 * ph - 0.9)), m_flut=(0.007, 2 * ph - 0.6),
                 m_lift=0.25 + 0.20 * math.cos(2 * ph - 1.4), feet=(fl, fr), ch=(13.0, ph - 0.6))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):      # the cast opens and closes on the still
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], roll=A_ROLL[i], h_pitch=A_HPITCH[i],
                 G=G_REST if A_G[i] is None else np.array(A_G[i]), A=A_REST if A_A[i] is None else unitv(A_A[i]),
                 lh=LH_REST if A_LH[i] is None else np.array(A_LH[i]),
                 el=EL_REST if A_EL[i] is None else np.array(A_EL[i]), beck=A_BECK[i],
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.008 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 m_lift=A_MLIFT[i], m_flut=(0.006 + 0.008 * A_MLIFT[i], ph * 2), ch=(10.0, ph * 2),
                 gyk=A_GYK[i], clawy=A_CLAWY[i], flame=A_FLAME[i], burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i],
                 glow=A_GLOW[i], eyes=A_EYES[i])
    elif anim == "death":
        # struck: it jerks back and the claw flies up (1); the light and the eyes go out and it sags (2); the
        # robe empties and drops, the staff topples, the bones slide out from under it (3-5); still (6);
        # 7 is the corpse and equals 6
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        C.update(collapse=[0, 0, 0.20, 0.52, 0.84, 1.04, 1.0, 1.0][i], fall=[0, 0.04, 0.26, 0.60, 0.92, 1.0, 1.0, 1.0][i],
                 b=(0, 0.02 if i == 1 else 0.0, px_up([0, 1, 0, 0, 0, 0, 0, 0][i])),
                 pitch=[0, -12, 6, 10, 6, 0, 0, 0][i], roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -16, 10, 0, 0, 0, 0, 0][i],
                 lh=LH_REST + [(0, 0, 0), (0.04, -0.02, 0.08), (0.03, 0.0, -0.03), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
                               (0, 0, 0)][i], beck=[0, -25, 12, 0, 0, 0, 0, 0][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0, 0][i],
                 flut=(0.006, ph * 2), ch=(14.0, ph * 2), flame=[1, 1.0, 0, 0, 0, 0, 0, 0][i],
                 eyes=[0, 2, -1, -1, -1, -1, -1, -1][i], wisps=[0, 0, 1, 2, 3, 4, 0, 0][i])
    return C


# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while it casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the belt up it IS the attack, frame for
# frame -- the same channels, staff, light, burst, claw and eyes -- and under it the walk takes one whole cycle
# (the left foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides a bob in WHOLE pixels: one pixel down on frames 1 and 5 (never on 0, 7 or the hit, 3). The
#     frame is cast with the body where the attack has it and the GROUND raised by the bob instead (the feet, the
#     hem, and the row nothing may fall below); the finished picture is then moved down by the bob. So the rays
#     meet the upper body exactly as they do in the attack, the shading carries from frame to frame exactly as the
#     attack's does (frames 0 and 7 from what the idle's frame 0 was shaded from), and it all comes out as the
#     attack's own pixels, a row lower on the frames the walk dips.
#   * One clip serves advancing and backing away (it keeps facing its target either way), so the step is the walk's
#     but shorter and it stays under the robe where the cast stands; the robe's trail to the rear is cut down.
#   * Nothing is reseated: the figure stands where the attack stands, on the attack's ground row.
#   * The staff is the attack's: where the bob would push its foot under the ground row, the foot is simply cut there.
#   * Something always stands on the ground row, as in the attack: on a frame where the step leaves the whole figure
#     a fraction of a pixel short of it (the near foot is in the air, or planted a little further back than the cast
#     stands), whatever comes nearest -- a foot or the hem -- is set down on it (WA_PRESS logs each one).
WA_STEP = 0.040          # the feet go this far either side of WA_Y (the walk: 0.085)
WA_Y = -0.115            # the middle of the step (the cast stands with both feet at -0.120; the walk's middle is -0.040)
WA_LIFT = 0.030          # how high a free foot swings (the walk: 0.040)
WA_TRAIL = 0.3           # the share of the walk's rearward trail the hem keeps
WA_SWAY = 1.0            # the share of the walk's sway (side to side, and the hem's swing)
WA_KNEE = 0.8            # the share of the knee's push on the cloth
WA_UP = [0, 1, 0, 0, 0, 1, 0, 0]     # px the body is down on each frame = px the ground is raised as it is cast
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
             feet=((0.075, WA_Y - WA_STEP * c, z0 + WA_LIFT * max(0.0, -s), 10.0),
                   (-0.075, WA_Y + WA_STEP * c, z0 + WA_LIFT * max(0.0, s), -10.0)),
             sway=(sx - WA_SWAY * 0.020 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.030 + WA_SWAY * 0.014 * math.cos(2 * ph - 0.6)),
             knee=(WA_KNEE * 0.050 * max(0.0, math.cos(ph - 0.5)), WA_KNEE * 0.050 * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(amp, 0.014), fph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


SINKS = {"skirt", "torso", "belt", "mantle"}
VANISH = {"arm_r", "hand_r", "foot_l", "foot_r"} | {c_[0] for c_ in CHARMS}
BODY_PARTS = {"skirt", "torso", "belt", "mantle", "hood", "hollow", "skull", "jaw", "arm_r", "arm_l", "fore_l", "hand_r",
              "hand_l", "foot_l", "foot_r"} | {c_[0] for c_ in CHARMS} | set(PILE)
_TOP = ["hood"]


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack, with the walk's feet and hem laid under it (THE WALKING CAST)
        C = walk_under(channels("attack", f, view_deg), f)
    else:
        C = channels(anim, f, view_deg)
    gpx = C.get("ground", 0)     # the walking cast: the ground is this many px higher as the frame is cast
    tw = VIEW_TWEAK[view_deg]
    ROOT = R4(rot("z", view_deg))
    B = T(C["b"]) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + tw["h_yaw"], C["h_pitch"] - HUNCH + HEAD_DOWN, C["h_roll"])) @ T(-NECK))
    col = C["collapse"]
    cc = min(col, 1.0)
    if col > 0:      # the cowl drops onto the heap with the skull in it and rolls back, the face to the sky
        c0 = np.array([0.0, -0.02, 0.905])
        H = T((0.04 * cc, -0.02 * cc, -0.745 * col)) @ T(c0) @ R4(ypr(-12.0 * cc, -34.0 * cc, 20.0 * cc)) @ T(-c0) @ H
    M = {}
    for n in ("torso", "belt"):
        M[n] = B
    M["hood"] = M["hollow"] = M["skull"] = M["jaw"] = H
    # the staff arm: aimed from the shoulder at the grip, stretched to reach it
    G = np.array(C["G"], dtype=float) * (tw["reach"], 1, 1) + (0, tw["gy"] * C.get("gyk", 1.0), 0)
    G[2] = G_REST[2] + (G[2] - G_REST[2]) * (tw["raise_"] if G[2] > G_REST[2] else 1.0)
    A = unitv(C["A"])
    if C["fall"] > 0:    # the staff topples to its own side of the picture and lies just behind the ground line
        Ri = ROOT[:3, :3].T
        gw = ROOT[:3, :3] @ G
        side = -1.0 if gw[0] < 0 else 1.0
        t = ease(C["fall"])
        G = lerp(G, Ri @ np.array([side * 0.10, -0.10, 0.060]), t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ri @ unitv((side * 0.93, 0.26, 0.11)), t ** 1.5) + (0, 0, 0.35 * math.sin(math.pi * t)))
        if tw.get("swing"):   # from the far side it swings out round the sinking cowl, not through it
            G = G + Ri @ np.array([side * tw["swing"] * math.sin(math.pi * t), 0.0, 0.0])
    s_r, s_l = xform(B, SHO * (-1, 1, 1)), xform(B, SHO)
    lh, el = xform(B, C["lh"] + (np.array([0, C.get("clawy", 0.0), tw["claw"]]) if "claw" in tw else 0.0)), xform(B, C["el"])
    palm = B[:3, :3] @ np.array([tw.get("palm", -0.17), 1.0, 0.0])      # the palm is turned to itself: it beckons
    if col > 0:      # the shoulders go down with the robe; the bare arm drops and lies out of the heap, palm down
        s_r[2] *= 1.0 - 0.78 * col
        s_l[2] *= 1.0 - 0.78 * col
        t = ease((col - 0.10) / 0.75)
        lh = lerp(lh, LH_DEAD, t) + (0, 0, 0.05 * math.sin(math.pi * t))
        el = lerp(el, EL_DEAD, t) + (0, 0, 0.03 * math.sin(math.pi * t))
        palm = lerp(palm, (0.0, -0.25, -1.0), t)
    d = G - s_r
    Rm = aim((0, 0, -1), (0, -1, 0), d, (0, -1, 0.3))
    M["arm_r"] = T(s_r) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((float(np.linalg.norm(d)) - 0.045) / ARM_L0, 0.50), 1.8), 1.0])
    M["hand_r"] = T(G) @ R4(Rm)
    # the claw arm: a sleeve to the elbow, bare bone from there to the wrist, the hand rocking at the wrist
    du, df = el - s_l, lh - el
    M["arm_l"] = T(s_l) @ R4(aim((0, 0, -1), (0, -1, 0), du, (0, -1, 0.3))) @ np.diag([1.0, 1.0, float(np.linalg.norm(du)) / UP_L, 1.0])
    Rf = aim((0, 0, 1), (0, -1, 0), df, palm)
    M["fore_l"] = T(el) @ R4(Rf) @ np.diag([1.0, 1.0, min(max(float(np.linalg.norm(df)) / FORE_L, 0.6), 1.4), 1.0])
    M["hand_l"] = T(lh) @ R4(Rf) @ R4(rot("x", C["beck"] + BECK_REST))
    # the staff's foot never sinks into the ground, nor below the cell's ground row
    foot = xform(ROOT, G - A * STAFF_BELOW)
    need = max(-foot[2], ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV), 0.0)
    G = G + (0, 0, need)
    Rs = aim((0, 0, 1), (0, -1, 0), A, (0, -1, 0))
    MS = T(G) @ R4(Rs)
    for n in ("shaft", "bind", "crown0", "crown1", "crown2"):
        M[n] = MS
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe))
    amp, cph = C["ch"]
    for k, (name, at, deg) in enumerate(CHARMS):     # each hangs off the belt, stands a little off the cloth, and swings along it
        M[name] = B @ T(at) @ R4(rot("z", deg) @ rot("y", amp * math.sin(cph + 1.7 * k)) @ rot("x", -9.0 + 0.3 * amp * math.cos(cph + 1.7 * k)))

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
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.22) / 0.15) ** 2)
                P[:, 1] -= k * bump
                P[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            P[:, 2] += low * back * C["lift"] * 0.030
            P[:, 2] = np.maximum(P[:, 2], 0.004 + px_up(gpx) if gpx else 0.004)
            Vr = P
        elif n == "mantle":
            V = p["V"].copy()
            e = np.clip((MA_V - 0.45) / 0.55, 0.0, 1.0) ** 1.5          # only the edge flutters: the beads above it lie still
            amp, fph = C["m_flut"]
            V[:, 0] += e * (C["m_lag"][0] + amp * np.sin(4 * MA_A + fph))
            V[:, 1] += e * (C["m_lag"][1] + amp * np.cos(3 * MA_A + fph))
            V[:, 2] += e * (C["m_lift"] * 0.030 + amp * 0.8 * np.sin(5 * MA_A + fph + 1.0))
            V[:, :2] *= (1.0 + e * C["m_lift"] * 0.10)[:, None]
            Vr = xform(B, V)
        elif n in PILE:          # nothing while it stands; then each bone slides out from under the sinking cloth
            V = p["V"]
            c0 = V.mean(0)
            k = 0.12 + 0.88 * ease((col - 0.30) / 0.62)
            Vr = np.array([c0[0] * k, c0[1] * k, c0[2]]) + (V - c0) * ease(col / 0.30)
        else:
            Vr = xform(M[n], p["V"])
        if col > 0 and n in SINKS:           # the robe empties: the cloth sinks and spreads
            Vr = Vr.copy()
            Vr[:, :2] *= 1.0 + 0.22 * cc * np.clip(1.1 - Vr[:, 2:3] * 1.6, 0.2, 1)
            Vr[:, 2] = Vr[:, 2] * (1.0 - 0.78 * col) + 0.012 * cc * np.sin(Vr[:, 0] * 31.0 + Vr[:, 1] * 23.0)
        elif col > 0 and n in VANISH:        # ... and what it hung on is under it
            k = 1.0 - ease((col - 0.15) / 0.6)
            c0 = Vr.mean(0)
            Vr = c0 * (1, 1, 1.0 - 0.78 * cc) + (Vr - c0) * k
        Vw = xform(ROOT, Vr)
        if col > 0 and n in BODY_PARTS:
            Vw[:, 1] += 0.075 * cc    # the heap spreads away from the ground line, not over it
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
    HB = ROOT @ H
    MSW = ROOT @ MS
    RB = ROOT @ B
    bl = PARTS[PN["belt"]]
    return dict(W=W, C=C, view=view_deg, belt_top=float(project(W[bl["off"]:bl["off"] + len(bl["V"])])[:, 1].min()),
                eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=RB[:3, :3] @ np.array([0, -1.0, 0]), fire=xform(MSW, LIGHT),
                heap=xform(ROOT, (0.0, 0.075 * cc, 0.0)))


# ---- the fit: in the S still the cowl's peak lands on row TOP_ROW + 1 and the lowest point of the
# figure on row BOT_ROW - 1 (the outline takes a row each way)
def _top_of(W):
    return max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in _TOP)


def _fit():
    global S_PX, AY, PXZ
    for _ in range(3):      # the pose itself leans on the scale (the ground-row clamp), so settle it
        W = pose("idle", 0, 0)["W"]
        top = _top_of(W)
        bot = (W @ UPV).min()
        S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
        AY = TOP_ROW + 1 + 0.35 + S_PX * top
        PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[bonecaller] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index
for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("fore_l", "hand_l"), ("staff", "crown"), ("staff", "hand_r"),
               ("skull", "hood"), ("pile", "skirt"), ("pile", "torso"), ("pile", "mantle")):
    GAP[_gi(_a), _gi(_b)] = GAP[_gi(_b), _gi(_a)] = 9.0
for _far in ("torso", "skirt", "arm_r", "arm_l"):
    GAP[_gi(_far), _gi("mantle")] = 0.014     # the mantle's frayed edge always draws
GAP[_gi("mantle"), _gi("hood")] = 0.030
GAP[_gi("skirt"), _gi("arm_l")] = GAP[_gi("skirt"), _gi("arm_r")] = 0.035
GAP[_gi("torso"), _gi("arm_l")] = GAP[_gi("torso"), _gi("arm_r")] = 0.035
for _far in ("torso", "skirt", "mantle", "hood", "arm_l", "arm_r"):      # bone lying on cloth always gets its line
    for _near in ("fore_l", "hand_l", "charm"):
        GAP[_gi(_far), _gi(_near)] = 0.012
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5

# the grave-light: ONE shape (a small cross with a pale heart), moved in whole pixels with the staff head. It
# never flickers: the idle, the walk and the ends of the cast all show LIGHT_STD; LIGHT_BIG is the swell
# on the wind-up of the cast and after the burst.   (dx, dy, tone: 1 outer, 2 mid, 3 core)
LIGHT_STD = ((0, 0, 3), (1, 0, 2), (-1, 0, 2), (0, 1, 2), (0, -1, 2))
LIGHT_BIG = LIGHT_STD + ((2, 0, 1), (-2, 0, 1), (0, 2, 1), (0, -2, 1), (1, 1, 2), (-1, 1, 2), (1, -1, 2), (-1, -1, 2))
# death wisps: (stage born, x offset from the heap, height above the ground when born)
_WISPS = ((1, -6, 16), (1, 5, 24), (2, -1, 28), (2, 8, 14), (2, -9, 20), (3, 2, 18), (3, -5, 10), (3, 9, 22),
          (4, -1, 13), (4, -8, 8), (4, 6, 10))


def light_layer(P, at):
    """The grave-light at the staff head (its pixel is `at`), the cast's burst and the motes it leaves, the wisps of
    the death. -> (light, motes): int8 maps, 0 nothing, 1 outer, 2 mid, 3 core, 4 dying."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    motes = np.zeros((CELL, CELL), dtype=np.int8)
    cx, cy = at

    def put(m, x, y, t):
        if 3 <= x < CELL - 3 and 3 <= y < CELL - 3:
            m[y, x] = max(m[y, x], t)

    if C["flame"] > 0:
        for dx, dy, t in (LIGHT_BIG if C["flame"] > 1.3 else LIGHT_STD):
            put(out, cx + dx, cy + dy, t)
    if C["burst"] > 0:       # the bolt leaves: a hard four-pointed flash on the staff head
        dx, dy = _XC - (cx + 0.5), _YC - (cy + 0.5)
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        R = C["burst_r"] * (0.42 + 0.58 * np.abs(np.cos(2.0 * th)) ** 2.6)
        ok = (_XX >= 3) & (_XX < CELL - 3) & (_YY >= 3) & (_YY < CELL - 3)
        out[(r < R) & ok] = np.maximum(out[(r < R) & ok], 1)
        out[(r < R * 0.66) & ok] = np.maximum(out[(r < R * 0.66) & ok], 2)
        out[(r < R * 0.36) & ok] = 3
    if C["sparks"] > 0:      # what the burst leaves: motes flung outwards, each a small hard cross, then a dot
        late = C["sparks"] > 1.5
        rad = C["burst_r"]
        for k in range(6):
            if late and k % 2:
                continue
            a = 0.52 + k * 2 * math.pi / 6
            sx, sy = int(round(cx + rad * math.cos(a))), int(round(cy - rad * math.sin(a) * 0.92 - (2 if late else 0)))
            shape = ((0, 0, 1), (0, -1, 4)) if late else ((0, 0, 2), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1))
            for dx_, dy_, tone_ in shape:
                put(motes, sx + dx_, sy + dy_, tone_)
    if C["wisps"] > 0:       # the death: what animated it leaves the heap, a pale mote at a time
        st = int(C["wisps"])
        hx, hy = project(P["heap"])
        for born, ox, h0 in _WISPS:
            age = st - born
            if 0 <= age < 3:
                mx_, my_ = int(round(hx)) + ox + (age if ox > 0 else -age) // 2, int(BOT_ROW - h0 - 5 * age)
                put(motes, mx_, my_, (2, 1, 4)[age])
                if age == 0:
                    put(motes, mx_, my_ + 1, 1)
    return out, motes


FACE_PLAN = {}      # per view: the skull's face as a stamp, decided once from the still


def face_plan(P):
    """What of the skull's face this view shows, as pixel offsets from the stamp's corner:
    's' socket / nose (dark), 'g' the glint in a socket. None: the camera is behind the head."""
    if float(P["head_fwd"] @ VIEW) < 0.15:
        return None
    (lx, _), (rx_, _) = project(P["eyes"][0]), project(P["eyes"][1])
    sp = abs(lx - rx_)
    right = P["head_fwd"][0] > 0          # it looks towards the picture's right
    sock = lambda x_: [(x_, 0, "s"), (x_ + 1, 0, "s"), (x_, 1, "s"), (x_ + 1, 1, "s")]
    if sp >= 3.2:       # full face: two sockets two wide, a pixel of bone between them, the nose under it
        return dict(w=5, px=sock(0) + sock(3) + [(1, 1, "g"), (3, 1, "g"), (2, 3, "s")])
    if sp >= 1.7:       # three-quarter: the near socket two wide, the far one a single column
        if right:
            return dict(w=4, px=sock(0) + [(3, 0, "s"), (3, 1, "s"), (1, 1, "g"), (3, 1, "g"), (2, 3, "s")])
        return dict(w=4, px=sock(2) + [(0, 0, "s"), (0, 1, "s"), (2, 1, "g"), (0, 1, "g"), (1, 3, "s")])
    # profile: the one socket the camera sees, a pixel in from the brow's edge, so it lies on bone and not in the dark
    return dict(w=2, px=sock(-1 if right else 1) + [(0 if right else 1, 1, "g")])


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    # what is carried rigidly (cowl, skull, mantle, torso) moves in whole pixels in the idle and the walk, so it comes
    # out the same picture by itself; holding it to the last frame's pixels would only bend it. The rest is held.
    held = ~np.isin(B["grp"], [GROUPS.index(n_) for n_ in ("hood", "skull", "mantle", "torso")])
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(held, np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST), cov >= A_CUT)
        # a pixel keeps the region it showed while that region still holds most of the vote
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = held & (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep, pr, reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)

    # ---- tone: three hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & CLOTH[r] & CAST_ON, -9.0, v)      # only cloth takes cast shadows
    t0, t1 = REG_T0[r], REG_T1[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1)
    if prev is not None:
        pt = prev["tone"]
        same = held & prev["solid"] & (prev["reg"] == reg)
        keep = same & (((pt == 0) & (lit < t0 + T_HYST)) | ((pt == 1) & (lit > t0 - T_HYST) & (lit < t1 + T_HYST))
                       | ((pt == 2) & (lit > t1 - T_HYST)))
        tone = np.where(keep, pt, tone)
    # the cast lights what faces the staff head
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["fire"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.55) ** 2)
        stf = (B["grp"] == GROUPS.index("staff")) | (B["grp"] == GROUPS.index("crown"))
        lift = solid & (e > 0.20) & ~stf
        glow = solid & (e > 0.55) & REG_RIM[r]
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

    # ---- rim: a cold back-light, one pixel inside the outline on the far side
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
    hold = 1.0 if prev is None else np.where(prev["line"] & held, 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = REG_COL[r[line], 0]
    img[line & ~CLOTH[r]] = C_OUT

    # ---- the skull's face: a rigid stamp, its shape decided once per view (FACE_PLAN), moved in whole pixels
    # with the head and only when the head has really moved. Drawn on the skull (and the dark beside it) only.
    eye_at = None
    plan = FACE_PLAN.get(P["view"])
    if plan and C["collapse"] < 0.3:
        (lx, ly), (rx_, ry_) = project(P["eyes"][0]), project(P["eyes"][1])
        fx_, fy_ = 0.5 * (lx + rx_), 0.5 * (ly + ry_)
        x0, iy = int(round(fx_ - 0.5 * plan["w"])), int(round(fy_ - 1.0))
        if prev is not None and prev.get("eye"):
            px0, piy, pfx, pfy = prev["eye"]
            if abs(fx_ - pfx) < 0.6:
                x0, fx_ = px0, pfx
            if abs(fy_ - pfy) < 0.6:
                iy, fy_ = piy, pfy
        eye_at = (x0, iy, fx_, fy_)
        for dx, dy, kind in plan["px"]:
            x_, y_ = x0 + dx, iy + dy
            if not (0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] in (RI["skull"], RI["void"])):
                continue
            if kind == "s" or C["eyes"] < 0:
                img[y_, x_] = C_SOCKET
            else:
                img[y_, x_] = (C_EYE, C_FX["mid"], C_FX["mid"])[int(C["eyes"])]      # never paler: on bone it would be lost

    # ---- the grave-light, in front of the staff head and behind whatever stands nearer than it; its hard halo; the outline
    lx_, ly_ = project(P["fire"])
    lat = (int(math.floor(lx_)), int(math.floor(ly_)))
    if prev is not None and prev.get("light"):     # it holds its pixel until the staff head has really moved
        pax, pay, pfx, pfy = prev["light"]
        lat = (pax if abs(lx_ - pfx) < 0.75 else lat[0], pay if abs(ly_ - pfy) < 0.75 else lat[1])
        lx_, ly_ = (pfx if lat[0] == pax else lx_), (pfy if lat[1] == pay else ly_)
    light_at = lat + (lx_, ly_)
    fl, motes = light_layer(P, lat)
    crown = (B["grp"] == GROUPS.index("crown")) | (B["grp"] == GROUPS.index("staff"))
    ldep = 6.0 - float(P["fire"] @ VIEW)
    front = solid & ~crown & (B["dep"] > ldep + 0.05)  # what the light hangs in front of (the staff thrust past the body)
    fl[solid & ~crown & ~front] = 0
    motes[solid] = 0
    ringm = ~solid & grow(solid)
    ringc = ~solid & grow(solid & ~crown & ~front)     # the outline of what the light is BEHIND
    fl[ringc & ~grow(solid & crown)] = 0
    halo = (fl == 0) & grow(fl > 0) & ~solid & ~ringm
    if C["burst"] >= 1.0:
        halo2 = (fl == 0) & ~halo & grow(halo) & ~solid & ~ringm
    else:
        halo2 = np.zeros_like(halo)
    fx_col = {1: C_FX["outer"], 2: C_FX["mid"], 3: C_FX["core"], 4: C_FX["halo"]}
    img[halo2] = C_OUT
    img[halo] = C_FX["halo"]
    img[ringm] = C_OUT
    if C["burst"] >= 1.0:                              # over the body the flash keeps its dark rim
        img[(fl == 0) & grow(fl > 0) & front] = C_FX["halo"]
    for k, col in fx_col.items():
        img[fl == k] = col
        img[(motes == k) & ~solid & (fl == 0) & ~ringm] = col
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 5.0,
                          motes[..., None] / 5.0, (halo | halo2)[..., None] * 1.0,
                          np.full(solid.shape + (1,), C["glow"] + C["eyes"])], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, eye=eye_at, light=light_at), ref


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
stats = []
AY_FIT, AY_VIEW = AY, {}
IDLE0 = {}
SEED0 = {}      # what the idle's frame 0 was shaded FROM (the walking cast's frames 0 and 7 start there too)
belt_row = {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = AY_FIT
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    FACE_PLAN[deg] = face_plan(pose("idle", 0, deg))      # the skull's face in this view: decided here, once, from the still
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            SOCK_ON = P["C"]["collapse"] >= 0.3      # the fallen skull carries its sockets on the bone
            bufs[f] = (cast(P["W"]), P)
            belt_row[(dname, anim, f)] = int(math.floor(P["belt_top"]))
        SOCK_ON = False
        state, start = None, 0
        if anim in ("attack", "death") and dname in IDLE0:      # no pop: these open on the idle's own first frame
            cells[(dname, anim, 0)], refs[(dname, anim, 0)], state = IDLE0[dname]
            start = 1
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs[start:]:
                if anim == "idle" and _pass == 1 and f == 0:
                    SEED0[dname] = state
                if anim == "walk_attack" and f in (0, FRAMES - 1) and dname in SEED0:
                    state = SEED0[dname]
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                if anim == "idle" and f == 0 and _pass == 1:
                    IDLE0[dname] = (img, ref, state)
        if anim == "attack" and dname in IDLE0 and not QUICK:   # ... and the cast closes on the still as well
            cells[(dname, anim, FRAMES - 1)] = IDLE0[dname][0].copy()
            refs[(dname, anim, FRAMES - 1)] = IDLE0[dname][1]
        if anim == "death" and not QUICK:           # the last two frames are settled: the corpse
            cells[(dname, anim, FRAMES - 1)] = cells[(dname, anim, FRAMES - 2)].copy()
            refs[(dname, anim, FRAMES - 1)] = refs[(dname, anim, FRAMES - 2)]
    for f in range(FRAMES):      # the walking cast was cast with the ground raised by the bob: now the picture goes down by it
        if (dname, "walk_attack", f) in cells and WA_UP[f]:
            cells[(dname, "walk_attack", f)] = shifted(cells[(dname, "walk_attack", f)], WA_UP[f], 0, -1)
            refs[(dname, "walk_attack", f)] = shifted(refs[(dname, "walk_attack", f)], WA_UP[f], 0, 0.0)
    print(f"[bonecaller] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[bonecaller] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[bonecaller] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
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
    print(f"[bonecaller] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[bonecaller] alpha values in the cells: {alphas}")
for d_, deg_ in DIRS:
    if (d_, "idle", 0) not in cells:
        continue
    new_ = cells[(d_, "idle", 0)]
    AY = AY_VIEW[d_]
    Wp_ = pose("idle", 0, deg_)["W"]
    top_ = int(math.floor(AY - S_PX * _top_of(Wp_))) - 1
    ny_, nx_ = np.nonzero(new_ >= 0)
    sh_ = PARTS[PN["shaft"]]
    sx_ = project(Wp_[sh_["off"]:sh_["off"] + len(sh_["V"])])[:, 0].mean()
    base_ = ""
    hr_ = PARTS[PN["hand_r"]]
    grip_ = lambda a_, f_: project(pose(a_, f_, deg_)["W"][hr_["off"]:hr_["off"] + len(hr_["V"])].mean(0))
    if not QUICK:      # the carry: where the staff hand is at the ends of each clip, and the largest step inside the loops
        ends_ = "  ".join(f"{a_} {grip_(a_, 0)[0]:.1f},{grip_(a_, 0)[1]:.1f} -> {grip_(a_, FRAMES - 1)[0]:.1f},{grip_(a_, FRAMES - 1)[1]:.1f}"
                          for a_ in ("idle", "walk", "attack"))
        step_ = {a_: max(float(np.abs(grip_(a_, f_) - grip_(a_, (f_ + 1) % FRAMES)).max()) for f_ in range(FRAMES))
                 for a_ in ("idle", "walk", "attack")}
        print(f"[bonecaller] {d_:>2} carry (staff hand, px; frame 0 -> 7): {ends_}; largest step idle {step_['idle']:.1f} "
              f"walk {step_['walk']:.1f} attack {step_['attack']:.1f}")
    print(f"[bonecaller] {d_:>2} still: rows {ny_.min()}..{ny_.max()} cols {nx_.min()}..{nx_.max()}; cowl top row {top_}, "
          f"feet row {ny_.max()} -> body {ny_.max() - top_ + 1} px{base_}; staff at column {sx_:.0f} "
          f"({'left' if sx_ < 39.5 else 'right'} of the picture)")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (int(m), dname, f)
    if m < 2 or ys.max() > BOT_ROW:
        print(f"[bonecaller] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for d_, _ in DIRS:      # per view: the tightest frame of the cast and of the death
    for a_ in ("attack", "death"):
        ms_ = []
        for f_ in range(FRAMES):
            if (d_, a_, f_) in cells:
                ys_, xs_ = np.nonzero(cells[(d_, a_, f_)] >= 0)
                ms_.append((int(min(xs_.min(), ys_.min(), CELL - 1 - xs_.max(), CELL - 1 - ys_.max())), f_))
        if ms_:
            print(f"[bonecaller] {d_:>2} {a_} margin: {min(ms_)[0]} px (frame {min(ms_)[1]})" + (
                f"; last two frames identical: {bool((cells[(d_, a_, FRAMES - 1)] == cells[(d_, a_, FRAMES - 2)]).all())}"
                if a_ == "death" and len(ms_) == FRAMES else ""))
for d_, _ in DIRS:      # rule: the cast starts and ends on the idle's staff and arm pose
    if (d_, "attack", 0) in cells and (d_, "idle", 0) in cells:
        a0 = int((cells[(d_, "attack", 0)] != cells[(d_, "idle", 0)]).sum())
        a7 = int((cells[(d_, "attack", FRAMES - 1)] != cells[(d_, "idle", 0)]).sum())
        print(f"[bonecaller] {d_:>2} no pop: attack frame 0 vs idle frame 0: {a0} px differ; attack frame 7 vs idle frame 0: {a7} px differ")
print("[bonecaller] smallest cell margin: " + "  ".join(f"{a} {m} px ({d} frame {f})" for a, (m, d, f) in worst.items()))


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
    dbg[mark] = (0, 255, 0, 255)
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:72], BG_DARK), 6))
for dname, _ in DIRS:   # the walking cast against the attack: above the belt it must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        out_ = []
        for f in range(FRAMES):
            up, mid = WA_UP[f], belt_row[(dname, "attack", f)]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            ys = np.nonzero(b_ >= 0)[0]
            out_.append(f"{f}:{int((a_[:mid + up] != b_[:mid + up]).sum())}/{int((a_[mid + up:] != b_[mid + up:]).sum())} B{ys.max()}")
        print(f"[bonecaller] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below the belt's top row "
              f"({belt_row[(dname, 'attack', 0)]} in the still), and the lowest row: " + "  ".join(out_))
if WA_PRESS:
    _dn = {deg_: d_ for d_, deg_ in ALL_DIRS}
    print("[bonecaller] walk_attack, set down on the ground row (view frame part: px it was short): " +
          "  ".join(f"{_dn[v_]} {f_} {n_}: {d_}" for v_, f_, n_, d_ in sorted(set(WA_PRESS))))
if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
UNIT = "bonecaller"
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: 2 rows of 4, 4x, on dark
        fr = [to_rgba(cells[(dname, a, f)])[4:78, 4:76] for f in range(FRAMES)]
        sheet_ = np.concatenate([np.concatenate([big(flat(c, BG_DARK), 4) for c in fr[:4]], 1),
                                 np.concatenate([big(flat(c, BG_DARK), 4) for c in fr[4:]], 1)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet_)
for a in done_anims:       # one sheet an animation: a row a direction, all eight frames, 2x; and the same at 1x on dark and on sand
    rows_, rows1 = [], []
    for dname in [d for d, _ in ALL_DIRS if (d, a, 0) in cells]:
        fr, fr1 = [], []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("se", "s", "n", "w") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[6:78, 4:76])
            fr1.append(np.concatenate([flat(to_rgba(cells[(dname, a, f)]), bg_)[10:76, 8:72] for bg_ in (BG_DARK, BG_SAND)], 0))
        rows_.append(np.concatenate(fr, 1))
        rows1.append(np.concatenate(fr1, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 2))
        save_rgba(os.path.join(VIEWS, f"sheet1x_{a}.png"), np.concatenate(rows1, 0))

have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
EMPTY = np.zeros((CELL, CELL, 4), dtype=np.uint8)      # there is no current pixel sprite of this monster: its side stays empty
if all((d, a, FRAMES - 1) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):
    # the cast directly above the walking cast, 3x on dark: s, se, e, n, w
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), BG_DARK), 3)
                              for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))
if have("se") and have("ne"):
    save_rgba(os.path.join(OUT, "compare.png"),
              sheet([EMPTY, still("se"), EMPTY, still("ne")], lambda c: c[10:78, 8:72], 4, (BG_SAND, BG_DARK)))
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
if all(have(d) for d in COMPASS):      # the eight stills in compass order, on dark and on sand; and at game size
    save_rgba(os.path.join(OUT, "eight.png"), sheet([still(d) for d in COMPASS], lambda c: c[10:78, 8:72], 4, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), sheet([still(d) for d in COMPASS], lambda c: c[10:78, 8:72], 1, (BG_DARK, BG_SAND)))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):      # the eight corpses
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], lambda c: c[36:78, 2:78], 4, (BG_DARK, BG_SAND)))
if have("se"):      # beside the game's Knight, Skeleton, Necromancer and Ogre (se stills), 3x, hard pixels, on the dark floor
    GAME = os.path.join(PIX, "blender")
    row = [load_rgba(os.path.join(GAME, "knight_se.png")), load_rgba(os.path.join(GAME, "skeleton_se.png")), still("se"),
           load_rgba(os.path.join(GAME, "necromancer_se.png")), load_rgba(os.path.join(GAME, "ogre_se.png"))]
    save_rgba(os.path.join(OUT, "lineup.png"), sheet(row, lambda c: c[8:78, 8:72], 3, (BG_DARK,)))
    save_rgba(os.path.join(VIEWS, "lineup_1x.png"), sheet(row, lambda c: c[8:78, 8:72], 1, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(VIEWS, "lineup_2x.png"), sheet(row, lambda c: c[8:78, 8:72], 2, (BG_DARK, BG_SAND)))
for d in [d for d, _ in DIRS]:
    z = still(d)[12:76, 10:72]
    save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if not PARTIAL and "--no-gif" not in ARGV:
    GIF_ALL = os.path.join(HERE, "..", "sheets", "gif-all.cjs")
    jobs = [["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
             "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT],
            # walk_attack.gif: the attack beside the walking cast, a row a direction
            ["node", GIF_ALL, os.path.join(OUT, "walk_attack.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
             "--bg=" + BG_DARK, "--anims=attack,walk_attack", "--dirs=" + ",".join(COMPASS), OUT]]
    for job in jobs:
        try:
            res = subprocess.run(job, capture_output=True, text=True, timeout=180)
            print("[bonecaller]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print("[bonecaller] gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "bonecaller.blend"))
    print("[bonecaller] wrote", os.path.join(OUT, "bonecaller.blend"))
print(f"[bonecaller] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
