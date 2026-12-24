"""Orc -- a Blender-built, Blender-animated unit drawn as hard pixel art in the
language of the game's pixel roster (public/sprites/pixel). Same pipeline as
../necromancer/necromancer.py (see its STYLE-NOTES.md); the character is new.

  blender -b --factory-startup -P tools/blender-sprites/orc/orc.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is
posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH,
K x K rays a pixel) into region / normal / depth buffers, and the picture is
then DECIDED per pixel -- which material, which of its tones, outline, overlap
line, rim -- straight in palette colours.

The orc: a hunched, scarred veteran. Heavy brow, underbite and tusks, torn
ear, a black mane down the spine; crossed straps over a clawed back, a crude
iron pauldron with a bone spike on the right shoulder, iron bracers, a hide
loincloth, a belt of teeth with a skull for a buckle and another hung behind
the hip, and a chipped bearded war axe carried upright in one fist (both for
the chop). The accent green is war paint and the lifesteal flash.

Small marks (straps, scars, paint, the furrow of the spine) are not geometry:
they are painted in the model's REST space (decals(), below) and are looked up
per ray, so they sit still on the body however it moves.

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255,
lowest pixel row 72 (anchor (40, 72)), no ground shadow; orc_<dir>.png,
orc_<dir>_{idle,walk,attack,death}.png (8 frames), orc_corpse_<dir>.png; dirs
s se e ne n rendered, sw w nw mirrored. Plus compare.png, lineup.png,
preview.gif and sheets in out/_views.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip preview.gif             --blend  also save out/orc.blend
  --no-cast        no cast shadows              --out <dir>   --elev 30   --scale <px/unit>
(--dirs, --anims and --quick skip the roster-palette report and the gif.)

Model axes: X = side (+X is the orc's LEFT), -Y = front, Z = up. The axe is
carried in one fist; which fist swaps with the view (GRIP), the way the
roster's own sprites swap hands, so the axe head stays clear of the body on
the picture's right. sw / w / nw are mirror images of se / e / ne.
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
NECRO = os.path.abspath(os.path.join(HERE, "..", "necromancer", "out", "necromancer_se.png"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "orc"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 27, 72  # the current orc's skull top (its ear tip is on 28) and feet in the se still (outline rows)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180)]
MIRROR = {"sw": "se", "w": "e", "nw": "ne"}
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if not arg("--anims") or a in arg("--anims").split(",")]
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
# (all taken from the union of the existing stills) unless marked NEW.
OUTLINE = "2c301c"       # the roster's rule: the darkest shade of the unit's own hue (the current orc's dark green)
RAMPS = {  # shadow, base, light, highlight
    "skin":   ("3d5a35", "557d4a", "829c6b", "bdcba0"),     # 557d4a = units.ts body (NEW); 3d5a35 its shadow (NEW)
    "hide":   ("241f2e", "3a2718", "5b3f26", "7d5a36"),
    "strap":  ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "sole":   ("17141f", "241f2e", "241f2e", "241f2e"),
    "hem":    ("17141f", "241f2e", "3a2718", "3a2718"),
    "scar":   ("557d4a", "829c6b", "bdcba0", "bdcba0"),
    "furrow": ("2c301c", "3d5a35", "3d5a35", "3d5a35"),
    "iron":   ("332c3f", "4a4f5c", "667080", "8d97a6"),
    "blade":  ("4a4f5c", "667080", "8d97a6", "b4bdc9"),
    "edge":   ("8d97a6", "b4bdc9", "dde3ec", "dde3ec"),
    "bone":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4"),
    "hair":   ("17141f", "241f2e", "332c3f", "332c3f"),
    "socket": ("17141f", "17141f", "17141f", "17141f"),
    "inside": ("17141f", "17141f", "17141f", "17141f"),
    "wood":   ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "boot":   ("17141f", "241f2e", "3a2718", "5b3f26"),
    "paint":  ("008623", "22c55e", "22c55e", "22c55e"),     # 22c55e = units.ts accent (NEW)
}
FX = {"dark": "008623", "mid": "22c55e", "core": "dde3ec"}
NEW_COLOURS = {"557d4a", "3d5a35", "22c55e"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_SOCKET = ci("ff6832"), ci("17141f")

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("skin",    "skin",   1.0,  0.18, 0.78, 0.970, 2, True),
    ("hide",    "hide",   1.0, -0.05, 0.72, 9.0, 2, True),
    ("strap",   "strap",  1.3,  0.00, 0.62, 9.0, -1, False),
    ("sole",    "sole",   1.0,  0.0, 9.0, 9.0, -1, False),
    ("hem",     "hem",    1.0, -0.05, 0.80, 9.0, -1, True),
    ("scar",    "scar",   1.5,  0.10, 0.74, 9.0, -1, True),
    ("furrow",  "furrow", 1.3,  0.10, 9.0, 9.0, -1, True),
    ("iron",    "iron",   1.2,  0.22, 0.74, 0.95, 2, False),
    ("blade",   "blade",  1.3,  0.00, 0.45, 0.88, -1, False),
    ("edge",    "edge",   1.5, -0.30, 0.50, 9.0, -1, False),
    ("bone",    "bone",   2.2, -0.10, 0.45, 9.0, -1, False),
    ("hair",    "hair",   1.1,  0.10, 0.70, 9.0, 2, False),
    ("socket",  "socket", 1.4, 0, 9, 9, -1, False),
    ("inside",  "inside", 0.8, 0, 9, 9, -1, False),
    ("wood",    "wood",   1.5,  0.00, 0.60, 9.0, -1, False),
    ("boot",    "boot",   1.0,  0.00, 0.62, 9.0, 2, False),
    ("paint",   "paint",  1.4, -0.05, 9.0, 9.0, -1, False),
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
FLAT = np.array([r[1] in ("socket", "inside") for r in REGIONS])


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


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb (region per tri: front / back face), group, smooth, caster, m)
GROUPS = ["", "pelvis", "torso", "head", "jaw", "tusk", "hair", "pauldron",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "axe"]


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


# --- proportions: the roster's build (a big head, about three heads tall), pushed
# towards the bruiser: a barrel of a torso hunched over short bent legs, arms
# that hang to the knee, no neck.
Z_HIP, Z_WAIST = 0.33, 0.40
HUNCH = 9.0                               # degrees the torso leans forward at rest
NECK = np.array([0.0, -0.050, 0.730])     # the head's pivot, torso space
SHO = np.array([0.243, -0.005, 0.650])    # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.105, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.040                              # everything above the legs stands this much higher than it was first drawn
UA, FA, FIST = 0.185, 0.175, 0.035        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.185, 0.185                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.075])     # the ankle, in the foot's own frame

# ---- torso: a barrel, widest at the chest; the hump of the upper back
TORSO = [(0.34, 0.156, 0.130, 0.0, 0.000), (0.42, 0.172, 0.144, 0.0, -0.004), (0.52, 0.220, 0.174, 0.0, -0.016),
         (0.605, 0.246, 0.182, 0.0, -0.010), (0.675, 0.212, 0.164, 0.0, 0.008), (0.730, 0.115, 0.100, 0.0, 0.012)]
_TZ = [s[0] for s in TORSO]


def torso_pt(a, z, k=1.0):
    """Point on the torso's rest surface at angle a (0 = front, + towards the left) and height z, pushed out k times."""
    rx, ry, cy = (float(np.interp(z, _TZ, [s[i] for s in TORSO])) for i in (1, 2, 4))
    e = 2.0 / 2.3
    return np.array([k * rx * _pw(math.sin(a), e), cy - k * ry * _pw(math.cos(a), e), z])


part("torso", tube([s + (2.3,) for s in TORSO], seg=32), "skin", group="torso", m="B")
part("hump", superellipsoid(0.41, 0.22, 0.15, c=(0.0, 0.072, 0.664)), "skin", group="torso", m="B")

# ---- the right shoulder: a crude iron pauldron with a bone spike
_PA = SHO * (-1, 1, 1) + (-0.022, 0.0, 0.040)
part("pauldron", superellipsoid(0.246, 0.250, 0.172, 0.72, 0.80, U=18, V=10, c=tuple(_PA)), "iron", group="pauldron", m="B")
part("spike", sweep([tuple(_PA + (-0.030, 0.0, 0.060)), tuple(_PA + (-0.058, 0.0, 0.130)), tuple(_PA + (-0.085, 0.0, 0.200))],
                    lambda t: 0.036 * (1 - t) + 0.006, seg=6), "bone", group="pauldron", m="B", caster=False)

# ---- hips, belt, loincloth
part("hips", superellipsoid(0.37, 0.27, 0.17, c=(0.0, 0.010, 0.335)), "skin", group="pelvis", m="P")
part("belt", tube([(0.382, 0.214, 0.174), (0.408, 0.226, 0.184), (0.434, 0.214, 0.174)], seg=28, sub=1,
                  caps=(False, False)), "strap", group="pelvis", center=axis_center, m="P")
KI_NU, KI_NV = 72, 8
KI_TOP = 0.405


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    front = max(0.0, 1.0 - (abs(d) / 30.0) ** 4)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 32.0) ** 4)
    z = 0.305 - 0.150 * front - 0.105 * back + 0.014 * hash1(int((d + 180) / 10))
    for c, w, dep in ((-12, 7, 0.045), (16, 6, 0.035), (170, 8, 0.05), (-165, 7, 0.04), (-150, 6, 0.03), (150, 6, 0.03)):
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, min(0.305, z + dep * max(0.0, 1.0 - dd / w)))
    return z


def kilt_fn(u, v):
    a = 2 * math.pi * u
    z = KI_TOP - (KI_TOP - hem_z(a)) * v
    rx = 0.204 + 0.030 * v ** 0.8
    ry = 0.168 + 0.050 * v ** 0.8
    fold = 1.0 + 0.035 * v * math.cos(6 * a + 0.6)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


P_KILT = part("kilt", band(kilt_fn, KI_NU, KI_NV), "hide", "inside", group="pelvis", center=axis_center, m="P")
KI_A = np.array([2 * math.pi * (i / KI_NU) for _ in range(KI_NV + 1) for i in range(KI_NU)])
KI_V = np.array([j / KI_NV for j in range(KI_NV + 1) for _ in range(KI_NU)])

# ---- the head (origin = the neck pivot): low skull, a shelf of a brow, a jaw that juts past the face
HS = 0.84


def hpart(name, geo, front, group="head", **kw):
    return part(name, moved(geo, M=np.eye(3) * HS), front, group=group, m="H", **kw)


hpart("cranium", superellipsoid(0.250, 0.250, 0.200, 0.9, 0.9, c=(0.0, -0.045, 0.075)), "skin")
hpart("brow", superellipsoid(0.256, 0.090, 0.058, 0.5, 0.6, U=16, V=8, c=(0.0, -0.150, 0.100)), "skin", caster=False)
hpart("socket", superellipsoid(0.210, 0.040, 0.050, 0.3, 0.3, U=12, V=6, c=(0.0, -0.166, 0.058)), "socket", caster=False)
hpart("nose", superellipsoid(0.072, 0.060, 0.052, 0.7, 0.7, U=10, V=6, c=(0.0, -0.180, 0.030)), "skin", caster=False)
hpart("jaw", superellipsoid(0.254, 0.200, 0.116, 0.55, 0.7, U=18, V=8, c=(0.0, -0.128, -0.022)), "skin", group="jaw")
for _s, _n in ((1, "l"), (-1, "r")):
    hpart(f"tusk_{_n}", sweep([(_s * 0.082, -0.200, -0.030), (_s * 0.096, -0.218, 0.008), (_s * 0.106, -0.216, 0.046)],
                              lambda t: 0.028 * (1 - t) + 0.010, seg=6), "bone", group="tusk", caster=False)
hpart("ear_l", sweep([(0.100, 0.000, 0.080), (0.190, 0.040, 0.118), (0.285, 0.085, 0.165)],
                     lambda t: 0.050 * (1 - t) + 0.008, seg=8, flat=0.5), "skin", caster=False)
hpart("ear_r", sweep([(-0.100, 0.000, 0.080), (-0.175, 0.034, 0.112), (-0.225, 0.058, 0.132)],     # torn short
                     lambda t: 0.050 * (1 - t) + 0.024, seg=8, flat=0.5), "skin", caster=False)
_HAIR = catmull([(0.0, -0.125, 0.152), (0.0, -0.060, 0.182), (0.0, 0.030, 0.174), (0.0, 0.100, 0.120), (0.0, 0.134, 0.030),
                 (0.0, 0.150, -0.050)], 3)
hpart("hair", sweep(_HAIR, lambda t: 0.034 + 0.022 * math.sin(math.pi * min(t * 1.4, 1.0)), seg=8, up=(1, 0, 0)), "hair",
      group="hair", caster=False)
# ... and it runs on down the spine as a bristling mane (torso space), bound once with a ring of bone
_MANE = catmull([(0.0, 0.110, 0.752), (0.0, 0.172, 0.712), (0.0, 0.198, 0.650), (0.0, 0.196, 0.585), (0.0, 0.180, 0.520),
                 (0.0, 0.166, 0.468)], 3)
part("mane", sweep(_MANE, lambda t: 0.050 * (1.0 - 0.75 * t ** 1.5), seg=8, up=(1, 0, 0), flat=0.7), "hair", group="hair", m="B",
     caster=False)
part("mane_ring", sweep([(0.0, 0.204, 0.640), (0.0, 0.204, 0.604)], 0.047, seg=8, up=(1, 0, 0), flat=0.8), "bone", group="hair",
     m="B", caster=False)
EYE_L, EYE_R = np.array([0.056, -0.188, 0.060]) * HS, np.array([-0.056, -0.188, 0.060]) * HS

# ---- arms (built hanging down -Z from the joint): slabs of muscle, iron bracers, fists
_ua = tube([(0.045, 0.045, 0.045), (0.0, 0.096, 0.098), (-0.070, 0.090, 0.093), (-0.130, 0.073, 0.076), (-UA, 0.060, 0.063)],
           seg=16)
_fa = tube([(0.020, 0.054, 0.056), (-0.035, 0.071, 0.074), (-0.090, 0.073, 0.076), (-0.145, 0.060, 0.063), (-FA, 0.052, 0.054)],
           seg=16)
_bracer = tube([(-0.058, 0.087, 0.090), (-0.100, 0.085, 0.088), (-0.152, 0.074, 0.077)], seg=16, sub=2)
_fist = superellipsoid(0.118, 0.124, 0.118, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "skin", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "skin", group=f"arm_{_n}f", caster=False)
    part(f"bracer_{_n}", _bracer, "iron", group=f"arm_{_n}f", caster=False, m=f"fa_{_n}")
    part(f"fist_{_n}", _fist, "skin", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: bare thighs, shins bound in hide with a fur cuff, blunt boots
_th = tube([(0.030, 0.070, 0.070), (0.0, 0.094, 0.097), (-0.080, 0.087, 0.090), (-TH, 0.068, 0.070)], seg=16)
_sh = tube([(0.025, 0.060, 0.062), (-0.030, 0.078, 0.082), (-0.100, 0.068, 0.072), (-SH, 0.060, 0.062)], seg=16)
_cuff = tube([(-0.062, 0.082, 0.086), (-0.110, 0.074, 0.078), (-SH - 0.01, 0.068, 0.070)], seg=16, sub=1)
_boot = superellipsoid(0.130, 0.225, 0.092, 0.75, 0.85, U=12, V=6, c=(0.0, -0.035, 0.046))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "skin", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "skin", group=f"shin_{_n}", caster=False)
    part(f"cuff_{_n}", _cuff, "hide", group=f"shin_{_n}", caster=False, m=f"sh_{_n}")
    part(f"foot_{_n}", _boot, "boot", group=f"foot_{_n}", caster=False)

# ---- the war axe (origin = the carrying hand's grip, +Z up the haft, the bit towards -Y)
HAFT_BUTT, HAFT_TOP, HEAD_Z = -0.215, 0.520, 0.420
BS = 0.80                                      # the bit's size against the first draft


def _bp(y, z):
    return (y * BS, HEAD_Z + (z - 0.585) * BS)


_BIT = [_bp(*p) for p in [(-0.028, 0.672), (-0.100, 0.708), (-0.200, 0.748), (-0.256, 0.728),      # the top, out to the upper horn
                          (-0.276, 0.662), (-0.286, 0.604), (-0.252, 0.578), (-0.288, 0.550),      # the edge, a chip out of it
                          (-0.282, 0.492), (-0.264, 0.436), (-0.236, 0.394),                       # down to the beard
                          (-0.166, 0.452), (-0.090, 0.500), (-0.028, 0.512)]]                      # the beard's underside
_BC = np.array(_bp(-0.150, 0.585))
_BIT_IN = [tuple(np.array(p) + unitv(_BC - np.array(p)) * (0.036 if 3 <= i <= 10 else 0.0)) for i, p in enumerate(_BIT)]
EDGE_PT = np.array([0.0, -0.285 * BS, HEAD_Z - 0.02])       # the middle of the cutting edge: where the blow lands
part("haft", sweep(catmull([(0.0, 0.0, HAFT_BUTT), (0.004, 0.0, -0.06), (-0.004, 0.003, 0.14), (0.0, 0.0, 0.34),
                            (0.0, 0.0, HAFT_TOP)], 3), 0.0235, seg=8), "wood", group="axe", caster=False, m="axe")
part("butt", sweep([(0.0, 0.0, HAFT_BUTT + 0.01), (0.0, 0.0, HAFT_BUTT - 0.065)], lambda t: 0.030 * (1 - t) + 0.005, seg=6),
     "iron", group="axe", caster=False, m="axe")
part("wrap", tube([(0.270, 0.031, 0.031), (0.320, 0.031, 0.031)], seg=8, sub=1), "strap", group="axe", caster=False, m="axe")
part("eye", superellipsoid(0.066, 0.072, 0.160, 0.4, 0.5, U=10, V=6, c=(0.0, 0.0, HEAD_Z + 0.004)), "iron", group="axe",
     caster=False, m="axe")
part("bit_edge", plate(_BIT, 0.026, _BC), "edge", group="axe", smooth=False, caster=False, m="axe")
part("bit", plate(_BIT_IN, 0.042, _BC), "blade", group="axe", smooth=False, caster=False, m="axe")
part("backspike", plate([_bp(0.028, 0.640), _bp(0.128, 0.592), _bp(0.028, 0.540)], 0.034, _bp(0.055, 0.592)), "iron",
     group="axe", smooth=False, caster=False, m="axe")
PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("cranium", "brow", "hair")
BODY_GROUPS = np.array([g != "axe" for g in GROUPS])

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
TP_NAME = [p["name"] for p in PARTS]


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    skin = reg == RI["skin"]
    names = np.array(TP_NAME)[pidx]
    body = skin & ((names == "torso") | (names == "hump"))
    # two straps crossed over chest and back
    for sg in (1.0, -1.0):
        d = z + sg * 0.80 * x - 0.580
        reg[body & (np.abs(d) < 0.030) & (z > 0.40)] = RI["strap"]
    strap = reg == RI["strap"]
    back = body & ~strap & (y > 0.04)
    # the furrow of the spine, and the shoulder blades
    reg[back & (np.abs(x) < 0.011) & (z > 0.44) & (z < 0.66)] = RI["furrow"]
    # claws across the lower back, an old cut over the ribs, one down the belly
    for k in (-1, 0, 1):
        reg[back & (np.abs((z - 0.580) - 0.5 * (x - 0.110) - 0.028 * k) < 0.0080) & (x > 0.045 + 0.01 * k) & (x < 0.170)] = RI["scar"]
    reg[back & (np.abs((z - 0.470) + 0.6 * (x + 0.10)) < 0.0080) & (x > -0.17) & (x < -0.04)] = RI["scar"]
    front = body & ~strap & (y < -0.04)
    reg[front & (np.abs((z - 0.480) - 1.1 * (x - 0.02)) < 0.0075) & (x > -0.05) & (x < 0.08)] = RI["scar"]
    # war paint: a band round each upper arm, a stripe down over the left eye
    arm = skin & ((names == "ua_r") | (names == "ua_l"))
    reg[arm & (z < -0.092) & (z > -0.124)] = RI["paint"]
    face = skin & ((names == "cranium") | (names == "brow"))
    reg[face & (np.abs(x - 0.050) < 0.014) & (y < -0.06) & (z > 0.045)] = RI["paint"]
    # a notch cut in the left arm, wraps on the haft
    reg[skin & (names == "ua_l") & (np.abs(z + 0.055 - 0.6 * x) < 0.007) & (y < 0.02)] = RI["scar"]
    for n_ in ("l", "r"):
        fist = skin & (names == f"fist_{n_}")
        reg[fist & (np.abs(z + FA + FIST - 0.012) < 0.026)] = RI["strap"]       # knuckles bound in hide
        cuff = names == f"cuff_{n_}"
        reg[cuff & (np.mod(-z * 22.0 + 0.15, 1.0) < 0.30)] = RI["strap"]
        foot = names == f"foot_{n_}"
        reg[foot & (z < 0.022)] = RI["sole"]
        reg[foot & (np.abs(y + 0.045) < 0.016) & (z > 0.022)] = RI["strap"]
    reg[(names == "kilt") & (reg == RI["hide"]) & (z < 0.212)] = RI["hem"]
    pa = names == "pauldron"
    reg[pa & (np.abs((z - _PA[2] - 0.020) - 0.9 * (y - _PA[1])) < 0.0085) & (x < _PA[0] - 0.02) & (np.abs(y - _PA[1]) < 0.07)] = RI["blade"]
    haft = names == "haft"
    reg[haft & (((z > -0.150) & (z < -0.105)) | ((z > 0.085) & (z < 0.125)))] = RI["strap"]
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


# Which hand CARRIES the axe, per view: +1 the left, -1 the right (the pose is then the
# mirror image). Chosen the way the roster's own sprites choose: the weapon stands on the
# right of the picture, clear of the body, in se and in ne alike.
GRIP = {0: 1, 45: 1, 90: 1, 135: -1, 180: -1}
FALL = {0: -1, 45: -1, 90: -1, 135: 1, 180: 1}      # death: -1 falls on its back, +1 on its face; always away from the camera
SLIDE = {0: 0.0, 45: 0.20, 90: 0.30, 135: -0.20, 180: 0.0}         # the corpse is brought back under the anchor (world x)
HUNCH_V = {0: HUNCH, 45: HUNCH, 90: HUNCH, 135: 3.0, 180: 3.0}     # from behind the head must still clear the shoulders
HEAD_YAW = {0: 0.0, 45: -22.0, 90: -16.0, 135: -24.0, 180: 0.0}      # the head turns a little into the picture
G0 = np.array([0.262, -0.228, 0.500])               # the carry: the axe upright in the left fist, out in front of the hip
A0 = unitv((0.26, -0.26, 0.93))
S2 = -0.140                                         # where the other hand takes the haft for the chop (below the first)
OFF0 = np.array([-0.365, -0.100, 0.310])            # ... and where it hangs otherwise: a fist by the right thigh
FEET0 = ((0.140, -0.085, 0.0, 18.0, 0.0), (-0.140, 0.010, 0.0, -18.0, 0.0))   # x, y, z, toe-out, pitch (left, right)
FREE_R, FREE_L = np.array([-0.330, -0.060, 0.330]), np.array([0.330, -0.060, 0.330])


# In the two views along his own facing (s, n) the carried axe is turned in the fist so that the
# bit points the way he walks: the head is then seen edge-on, thin, as a real axe would be.
# The value is how many degrees it is left turned towards the picture's right, so that a sliver
# of the flat still shows and the head keeps a little body.
EDGE_ON = {0: 8.0, 180: 8.0}


def cam_dir(view_deg, grip):
    """Towards the camera, in the space the channels are written in (model space, before the mirror)."""
    return (rot("z", -view_deg) @ VIEW) * (grip, 1, 1)


def right_dir(view_deg, grip):
    """The picture's right, in the same space."""
    return (rot("z", -view_deg) @ np.array([1.0, 0.0, 0.0])) * (grip, 1, 1)


def edge_for(A, cam, toward):
    """Bit direction that shows the blade's flat to the camera, on the side of `toward`."""
    A = unitv(A)
    n = unitv(cam - A * float(cam @ A))
    E = np.cross(A, n)
    return E if E @ toward > 0 else -E


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=-6.0, pitch=0.0, roll=0.0,                     # torso, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head, on top of the torso
        G=G0.copy(), A=A0.copy(), E=None, main=1,                    # axe: grip, haft direction, bit direction
        off=0.0, off_at=OFF0.copy(), s2=S2,                          # the other hand: 0 hangs at off_at, 1 on the haft
        feet=FEET0, sway=(0.0, 0.0), flut=(0.004, 0.0), flap=0.0,    # loincloth
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, slide=0.0,
        flash=0, motes=0.0, blink=0, trail=0)


W_BOB = [-2, -1, 0, -1, -2, -1, 0, -1]                # px: it drops onto each step and heaves up over it
STRIDE, DUTY = 0.200, 0.625


WALK_Y = {0: 0.0, 45: 0.02, 90: 0.0, 135: -0.04, 180: 0.0}     # the cycle stands a little back or forward per view, to land near where the still stands


def foot_path(p, x, toe, y0=0.0):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up high and stamped down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + STRIDE / 2 - STRIDE * ease(t), 0.070 * math.sin(math.pi * t) ** 0.8, toe, 22.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the chop, frame by frame (written for GRIP +1; the other grip is its mirror image)
REACH = {0: 1.0, 45: 0.92, 90: 0.50, 135: 1.0, 180: 1.0}       # side on, the chop is drawn shorter to stay in the cell
STAMP = {0: 0, 45: 0, 90: 0, 135: 1, 180: 1}       # the foot that stamps: the one farther from the camera
ATT = [
    None,
    # 1 gathers: sinks, twists away, the axe goes back over the shoulder and the other hand comes across to it
    dict(bz=-2, by=0.02, pitch=-3, yaw=14, roll=3, h_pitch=3, h_yaw=-8, G=(0.215, -0.150, 0.640), A=(0.22, 0.30, 0.93),
         E=(0.1, -0.95, 0.25), off=0.55, lift=0.0),
    # 2 the top: up on its toes, arched back, both fists over the head and the axe behind it
    dict(bz=1, by=0.03, pitch=-13, yaw=6, roll=1, h_pitch=-6, h_yaw=-4, G=(0.060, -0.100, 0.810), A=(0.10, 0.80, 0.59),
         E=(0.0, -0.59, 0.80), off=1.0, lift=1.0),
    # 3 THE HIT: everything comes down at once, the front foot stamps
    dict(bz=-3, by=-0.045, pitch=17, yaw=-10, roll=-2, h_pitch=6, h_yaw=4, G=(0.050, -0.300, 0.520), A=(0.10, -0.97, -0.08),
         E=(0.0, -0.1, -1.0), off=1.0, lift=-1.0, flash=1),
    # 4 follows through: the head of the axe bites, the body folds over it
    dict(bz=-4, by=-0.050, pitch=23, yaw=-13, roll=-3, h_pitch=6, h_yaw=6, G=(0.035, -0.290, 0.470), A=(0.06, -0.95, -0.24),
         E=(0.0, -0.25, -0.97), off=1.0, lift=-1.0, motes=1.0),
    # 5 wrenches it free
    dict(bz=-2, by=-0.030, pitch=14, yaw=-9, roll=-1, h_pitch=2, G=(0.120, -0.215, 0.465), A=(0.20, -0.84, 0.50),
         E=(0.0, -0.5, -0.85), off=1.0, lift=-0.6, motes=2.0),
    # 6 heaves it back up to the ready
    dict(bz=-1, by=-0.010, pitch=4, yaw=-7, roll=1, h_pitch=-2, G=(0.205, -0.225, 0.490), A=(0.26, -0.44, 0.86),
         E=None, off=0.45, lift=-0.2),
    # 7 settles
    dict(bz=0, by=0.0, pitch=-2, yaw=-6, roll=0, h_pitch=-1, G=(0.262, -0.228, 0.508), A=(0.25, -0.22, 0.94), E=None, off=0.0,
         lift=0.0),
]


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    grip = GRIP[view_deg]
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the chest and shoulders heave up a pixel
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... the head follows a frame late
        heft = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and so does the axe, hefted in the fist
        C.update(t_up=up, h_up=head - up, pitch=-1.2 * math.sin(ph - 0.6), h_pitch=1.5 * math.sin(ph - 1.4),
                 b=(0.007 * math.sin(ph - 0.4), 0.0, 0.0), p_roll=0.8 * math.sin(ph - 0.4), roll=-0.8 * math.sin(ph - 0.4),
                 G=G0 + (0.0, 0.0, px_up(heft)), A=unitv(A0 + (0.030 * math.sin(ph - 1.9), -0.030 * math.sin(ph - 1.9), 0.0)),
                 off_at=OFF0 + (0.0, 0.0, px_up(up) * 0.6),
                 sway=(0.006 * math.sin(ph - 1.0), 0.0), flut=(0.004, ph))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, 0.085, 14.0, WALK_Y[view_deg])     # the left foot lands on 0, the right on 4
        fr = foot_path(f / FRAMES + 0.5, -0.085, -14.0, WALK_Y[view_deg])
        C.update(b=(0.020 * math.sin(ph + 0.5), -0.012, px_up(bob)), p_yaw=-7.0 * c, p_roll=-2.5 * math.sin(ph + 0.5),
                 yaw=-6.0 + 5.0 * c, pitch=5.0 + 2.5 * math.cos(2 * ph), roll=4.5 * math.sin(ph + 0.5),
                 h_yaw=2.0 * c, h_pitch=-2.0 + 2.0 * math.cos(2 * ph - 0.8), h_up=lag - bob, h_roll=-2.5 * math.sin(ph + 0.5),
                 G=G0 + (0.010 * math.sin(ph + 0.5), -0.012 + 0.022 * c, px_up(lag)),
                 A=unitv(A0 + (-0.035, 0.050 * math.cos(ph - 0.6), 0.0) + (0.028 * math.cos(2 * ph - 1.4), -0.028 * math.cos(2 * ph - 1.4), 0.0)),
                 off_at=OFF0 + (0.0, -0.085 * c, 0.02 + px_up(lag) - 0.02 * abs(c)),
                 feet=(fl, fr), sway=(-0.012 * math.sin(ph - 0.7), 0.010), flut=(0.008, 2 * ph),
                 flap=0.030 * math.cos(2 * ph - 0.9))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        k = ATT[i]
        ft = list(FEET0)
        x_, y_, z_, toe_, pit_ = ft[STAMP[view_deg]]
        lf = k["lift"]            # > 0: the foot is picked up; < 0: it has come down a little ahead of where it stood
        ft[STAMP[view_deg]] = (x_, y_ - 0.030 * max(lf, 0.0) + 0.045 * min(lf, 0.0), 0.045 * max(lf, 0.0), toe_, -12.0 * max(lf, 0.0))
        rch = REACH[view_deg]
        Gk, Ak = np.array(k["G"], dtype=float), np.array(k["A"], dtype=float)
        if Ak[1] < 0:                # only the forward part of the swing is shortened
            Gk[1] = G0[1] + (Gk[1] - G0[1]) * rch
            Ak[1] *= rch
            Ak[2] -= 1.1 * (1.0 - rch)
        C.update(b=(0.0, k["by"], px_up(k["bz"])), pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"],
                 h_pitch=k.get("h_pitch", 0.0), h_yaw=k.get("h_yaw", 0.0), G=Gk, A=unitv(Ak), trail=1 if i == 3 else 0,
                 E=None if k["E"] is None else np.array(k["E"], dtype=float), off=k["off"], feet=tuple(ft),
                 flash=k.get("flash", 0), motes=k.get("motes", 0.0),
                 sway=(0.0, 0.02 * k["pitch"] / 25.0), flut=(0.006, ph * 2), flap=-0.03 * k["pitch"] / 25.0)
    elif anim == "death":
        # struck (1), the knees go (2), it topples (3, 4), hits the ground (5), lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        fd = FALL[view_deg]                                     # -1: onto its back, +1: onto its face
        fall = [0, 0, 0.14, 0.46, 0.86, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        if fd < 0:
            fr_, fl_ = np.array([-0.470, 0.090, 0.560]), np.array([0.400, 0.090, 0.760])
            feet = ((0.150, -0.020 - 0.03 * lie, 0.0, 30.0 * lie + 14, 0.0), (-0.130, -0.015 - 0.10 * lie, 0.10 * lie, -14.0, 0.0))
        else:
            fr_, fl_ = np.array([-0.330, -0.230, 0.840]), np.array([0.420, -0.150, 0.560])
            feet = ((0.150, 0.000, 0.0, 34.0 * lie + 14, 0.0), (-0.135, 0.020, 0.0, -14.0 - 20 * lie, 0.0))
        C.update(fall=fall * fd, slide=SLIDE[view_deg],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -3, -3, 0, 0, 0, 0][i])),
                 pitch=[0, 12, 6, 0, 0, 0, 0, 0][i] * fd - HUNCH * lie * (1.0 if fd < 0 else 0.5),
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i], yaw=-6.0 * (1 - lie),
                 h_pitch=[0, 18, 10, 6, 0, 0, 0, 0][i] * fd + (-12.0 * lie if fd < 0 else 0.0),
                 h_yaw=(26.0 if fd < 0 else 48.0) * lie, h_roll=8.0 * lie,
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet, flut=(0.006, ph * 2), blink=1 if i >= 3 else 0)
    if C["E"] is None:
        if view_deg in EDGE_ON:      # facing the camera or away: the bit points the way he faces, so it is seen edge-on
            A_ = unitv(C["A"])
            fwd = np.array([0.0, -1.0, 0.0])
            fwd = unitv(fwd - A_ * float(fwd @ A_))
            out = np.cross(A_, fwd)
            if out @ right_dir(view_deg, grip) < 0:
                out = -out
            a_ = math.radians(EDGE_ON[view_deg])
            C["E"] = fwd * math.cos(a_) + out * math.sin(a_)
        else:
            C["E"] = edge_for(C["A"], cam_dir(view_deg, grip), right_dir(view_deg, grip) + np.array([0.0, 0.0, -0.35]))
    return C


def mirror(C):
    """The same pose with left and right exchanged."""
    D = dict(C)
    mx = lambda v: np.array(v, dtype=float) * (-1, 1, 1)
    D["b"] = tuple(mx(C["b"]))
    for k in ("p_yaw", "p_roll", "yaw", "roll", "h_yaw", "h_roll"):
        D[k] = -C[k]
    D["G"], D["A"], D["E"] = mx(C["G"]), mx(C["A"]), mx(C["E"])
    D["main"] = -C["main"]
    D["off_at"] = mx(C["off_at"])
    fl, fr = C["feet"]
    D["feet"] = ((-fr[0], fr[1], fr[2], -fr[3], fr[4]), (-fl[0], fl[1], fl[2], -fl[3], fl[4]))
    D["free_r"], D["free_l"] = mx(C["free_l"]), mx(C["free_r"])
    D["sway"] = (-C["sway"][0], C["sway"][1])
    return D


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


REACH_WARN = []


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    if GRIP[view_deg] < 0:
        C = mirror(C)
    ROOT = R4(rot("z", view_deg))
    Ri = ROOT[:3, :3].T
    hunch = HUNCH_V[view_deg]
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + hunch, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + HEAD_YAW[view_deg] * (1.0 - abs(C["fall"])), C["h_pitch"] - hunch + 5.0, C["h_roll"])))
    M = {"B": B, "P": Pm, "H": H}

    # ---- the axe, and the hands on it
    G, A, E = np.array(C["G"], dtype=float) + (0, 0, LIFT), unitv(C["A"]), np.array(C["E"], dtype=float)
    mn, of = ("l", "r") if C["main"] > 0 else ("r", "l")
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    LMAX = UA + FA + FIST - 0.004
    for _ in range(4):       # the haft comes to the hands: pull it in until the arms reach
        fix = np.zeros(3)
        for n_, pt, w_ in ((mn, G, 1.0), (of, G + A * C["s2"], 1.0 if C["off"] > 0.9 else 0.0)):
            d = pt - sho[n_]
            L = float(np.linalg.norm(d))
            if L > LMAX:
                fix -= w_ * d / L * (L - LMAX)
        if np.linalg.norm(fix) < 1e-5:
            break
        if np.linalg.norm(fix) > 0.02 and C["free"] == 0 and (anim, f, view_deg) not in REACH_WARN:
            REACH_WARN.append((anim, f, view_deg))
            print(f"[orc] note: {anim} {f} view {view_deg}: the axe was pulled in {np.linalg.norm(fix):.3f} to reach")
        G = G + fix
    if C["drop"] > 0:        # the axe leaves the hand, turns over and lies beside the body
        t = ease(C["drop"])
        side = -1.0 if C["fall"] > 0 else 1.0       # it lies on the side the body does not
        Gd = Ri @ np.array([0.16 * side, 0.36, 0.030])
        Ad = Ri @ unitv((0.92 * side, -0.38, 0.02))
        Ed = Ri @ unitv((0.38 * side, 0.92, 0.0))
        G = lerp(G, Gd, t) + (0, 0, 0.16 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ad, t ** 1.3) + (0, 0, 0.30 * math.sin(math.pi * t)))
        E = unitv(lerp(E, Ed, t))
    M["axe"] = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), A, E))
    hand = {mn: G, of: lerp(xform(Pm, np.array(C["off_at"])), G + A * C["s2"], ease(C["off"]))}
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = B[:3, :3] @ np.array([sgn * 0.75, 0.55, -0.35])
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd, ref=A if (n_ == mn or C["off"] > 0.5) and C["free"] < 0.5 else (0, -1, 0.3))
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
    if fall != 0:            # the whole body goes over, about its heels (or its toes)
        fd = 1.0 if fall > 0 else -1.0
        ang = 90.0 * ease(min(abs(fall), 1.0)) + (4.0 if abs(fall) > 1.0 else 0.0)
        piv = np.array([0.0, -0.20 if fd > 0 else 0.16, 0.0])
        Fa = T(piv + (0, fd * 0.30 * ease(min(abs(fall), 1.0)), 0)) @ R4(rot("x", fd * ang)) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    body = np.zeros(NV_ALL, dtype=bool)
    for p in PARTS:
        n = p["name"]
        if n == "kilt":
            V = p["V"].copy()
            low = KI_V ** 1.5
            amp, fph = C["flut"]
            front = np.clip(np.cos(KI_A), 0, 1) ** 2
            backw = np.clip(-np.cos(KI_A), 0, 1) ** 2
            V[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * KI_A + fph))
            V[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * KI_A + fph + 0.8) - C["flap"] * front + C["flap"] * backw)
            Vr = xform(Pm, V)
        else:
            Vr = xform(M[p["m"]], p["V"])
        isbody = GROUPS[p["group"]] != "axe"
        if fall != 0 and isbody:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        elif not isbody:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
        body[p["off"]:p["off"] + len(p["V"])] = isbody
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if fall != 0:            # a body lies where it fell: it is moved whole on to the ground row, never squashed
        lo = float(over[body].min())
        W[body, 1] -= (lo if lo < 0 else lo * ease(abs(fall) / 0.5)) / math.sin(ELEV)
        W[body, 0] += C["slide"] * ease(abs(fall))
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    if fall != 0:
        Fw = ROOT @ Fa
        HB, BB, PB = Fw @ H, Fw @ B, Fw @ Pm
    else:
        HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
    AXM = ROOT @ M["axe"]
    trail = []
    if C["trail"]:           # where the edge has just been: from the top of the swing down to the blow
        C2 = channels(anim, f - 1, view_deg)
        if GRIP[view_deg] < 0:
            C2 = mirror(C2)
        for t in np.linspace(0.30, 0.94, 17):
            Gt = lerp(C2["G"], C["G"], t) + (0, 0, LIFT) + (0.0, 0.0, 0.10 * math.sin(math.pi * t))
            At = unitv(lerp(unitv(C2["A"]), unitv(C["A"]), t) + np.array([0.0, -0.9, 0.9]) * math.sin(math.pi * t))
            Et = unitv(lerp(C2["E"], C["E"], t))
            trail.append(xform(ROOT @ T(Gt) @ R4(aim((0, 0, 1), (0, -1, 0), At, Et)), EDGE_PT + (0.0, 0.0, 0.03)))
    return dict(trail=trail, W=W, C=C, HB=HB, BB=BB, PB=PB, AXM=AXM, M={k: ROOT @ v for k, v in M.items()},
                eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]), edge=xform(AXM, EDGE_PT + (0.0, -0.050, 0.0)),
                chest=xform(BB, (0.0, -0.20, 0.58)))


# ---- the fit: in the se still the top of the head lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    W = pose("idle", 0, 45)["W"]
    top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
    bot = (W @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[orc] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
    _gap(f"arm_{_s}f", f"hand_{_s}", 9.0)
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.040)
    _gap(f"hand_{_s}", "axe", 9.0)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    _gap("torso", f"arm_{_s}u", 0.035)
    _gap("torso", f"arm_{_s}f", 0.035)
for _a, _b in (("torso", "pelvis"), ("head", "tusk"), ("jaw", "tusk"), ("head", "hair"), ):
    _gap(_a, _b, 9.0)
_gap("head", "jaw", 0.016, both=False)       # the far side is the face: the line is the mouth
_gap("jaw", "head", 9.0, both=False)
_gap("torso", "pauldron", 0.020)
_gap("arm_ru", "pauldron", 0.020)
_gap("torso", "head", 0.030)
_gap("torso", "jaw", 0.030)
_gap("torso", "hair", 0.020)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_AXE = GROUPS.index("axe")

SKULL5 = [".LLL.", "LLLLB", "LDLDB", "LLLBB", ".BDB."]
BELT_TEETH = [(math.radians(a), 0.383) for a in (-152, -124, -96, -68, -40, 40, 68, 96, 124, 152)]


def belt_pt(a, z=0.408, k=1.0):
    return np.array([0.226 * k * math.sin(a), -0.184 * k * math.cos(a), z])


TROPHY = belt_pt(math.radians(-128), 0.322, 1.10)       # a skull hung from the belt, behind the right hip
BUCKLE = belt_pt(0.0, 0.408, 1.02)


def fx_layer(P):
    """The lifesteal: a hard flash where the edge lands, then motes drawn back into the orc.
    -> int8 map: 0 nothing, 1 dark, 2 mid, 3 core."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)

    def put(x, y, t):
        if 2 <= x < CELL - 2 and 2 <= y < CELL - 2:
            out[y, x] = max(out[y, x], t)

    ex, ey = (int(round(v)) for v in project(P["edge"]))
    cx, cy = (int(round(v)) for v in project(P["chest"]))
    ey = min(ey, BOT_ROW - 4)
    ex = min(ex, CELL - 8)
    if C["flash"]:
        for d in range(1, 5):
            for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                put(ex + sx * d, ey + sy * d, 2 if d < 4 else 1)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            put(ex + sx, ey + sy, 2)
            put(ex + 2 * sx, ey + 2 * sy, 1)
        put(ex, ey, 3), put(ex + 1, ey, 3), put(ex - 1, ey, 3), put(ex, ey - 1, 3), put(ex, ey + 1, 3)
    if C["motes"] > 0:
        late = C["motes"] > 1.5
        t = 0.72 if late else 0.34
        for k, (ox, oy) in enumerate(((0, -7), (5, -2), (-4, 3))):
            if late and k == 2:
                continue
            mx_ = int(round(ex + (cx - ex) * t + ox * (1 - t)))
            my_ = int(round(ey + (cy - ey) * t + oy * (1 - t))) - (2 if late else 0)
            put(mx_, my_, 2)
            if not late and k == 0:
                for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    put(mx_ + sx, my_ + sy, 1)
                put(mx_, my_, 3)
            else:
                put(mx_, my_ + 1, 1)
    return out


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
    line &= reg != RI["bone"]              # tusks and teeth are too small to give up pixels
    img[line] = C_OUT

    def seen(pt, tol=0.035):
        """Projected pixel of a world point, or None if something stands in front of it."""
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (3 < ix < CELL - 4 and 3 < iy < CELL - 4) or not solid[iy, ix]:
            return None
        return (ix, iy) if (6.0 - pt @ VIEW) < B["dep"][iy, ix] + tol else None

    # ---- the belt: teeth along it, a skull for a buckle, a skull hung behind the hip
    bl, bb, bd = REG_COL[RI["bone"], 2], REG_COL[RI["bone"], 1], REG_COL[RI["bone"], 0]
    g_pel = GROUPS.index("pelvis")
    for a, z in BELT_TEETH:
        at = seen(xform(P["PB"], belt_pt(a, z)), 0.03)
        if at is not None and g[at[1], at[0]] == g_pel:
            img[at[1], at[0]] = bl
            if solid[at[1] + 1, at[0]] and g[at[1] + 1, at[0]] == g_pel:
                img[at[1] + 1, at[0]] = bb
    at = seen(xform(P["PB"], BUCKLE), 0.03)
    if at is not None:
        ix, iy = at
        for dx, dy, col in ((-1, -1, bl), (0, -1, bl), (1, -1, bb), (-1, 0, C_SOCKET), (0, 0, bl), (1, 0, C_SOCKET),
                            (-1, 1, bb), (0, 1, bb), (1, 1, bd), (0, 2, bd)):
            if solid[iy + dy, ix + dx] and g[iy + dy, ix + dx] in (g_pel, GROUPS.index("torso")):
                img[iy + dy, ix + dx] = col
    tw_ = xform(P["PB"], TROPHY)
    at = seen(tw_, 0.06)
    if at is not None:
        ix, iy = at
        kd = 6.0 - tw_ @ VIEW
        okp = lambda x_, y_: solid[y_, x_] and kd < B["dep"][y_, x_] + 0.10
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                inside = 0 <= dy + 2 < 5 and 0 <= dx + 2 < 5 and SKULL5[dy + 2][dx + 2] != "."
                near = any(0 <= dy + 2 + a_ < 5 and 0 <= dx + 2 + b_ < 5 and SKULL5[dy + 2 + a_][dx + 2 + b_] != "."
                           for a_, b_ in N4)
                if okp(ix + dx, iy + dy) and (inside or near):
                    ch = SKULL5[dy + 2][dx + 2] if inside else "o"
                    img[iy + dy, ix + dx] = {"L": bl, "B": bb, "D": C_SOCKET, "o": C_OUT}[ch]
    # ---- the eyes: two embers under the brow, a rigid pair on one row
    eyes_px = []
    if P["head_fwd"] @ VIEW > -0.05 and not C["blink"]:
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

    # ---- the swing's smear behind the figure; the outline over everything; the lifesteal sparks on top
    fl = fx_layer(P)
    ringm = ~solid & grow(solid)
    sm = np.zeros(solid.shape, dtype=np.int8)
    if P["trail"]:
        pts = project(np.array(P["trail"]))
        n_ = len(pts)
        for i_ in range(n_ - 1):
            for u_ in np.linspace(0, 1, 6):
                x_, y_ = pts[i_] * (1 - u_) + pts[i_ + 1] * u_
                age = (i_ + u_) / (n_ - 1)             # 0 old ... 1 at the blade
                for w_ in range(3 if age > 0.70 else 2 if age > 0.35 else 1):
                    xi, yi = int(math.floor(x_)) - w_, int(math.floor(y_))
                    if 2 <= xi < CELL - 2 and 2 <= yi < BOT_ROW:
                        sm[yi, xi] = max(sm[yi, xi], 3 if age > 0.75 else 2 if age > 0.40 else 1)
        sm[solid | ringm] = 0
    for k_ in (1, 2, 3):
        img[sm == k_] = REG_COL[RI["blade"], k_]
    img[ringm] = C_OUT
    for k, name in ((1, "dark"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, sm[..., None] / 3.0], -1)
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
cells, refs, bodyrows = {}, {}, {}
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths
    # from view to view, so the origin row is re-seated per view
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"] @ UPV).min()) for f_ in range(FRAMES))
            print(f"[orc] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                rows_ = np.nonzero((state["solid"] & (bufs[f][0]["grp"] != G_AXE)).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
    print(f"[orc] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[orc] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[orc] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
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
    print(f"[orc] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[orc] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells:
        continue
    cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
    cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"[orc] {d_}: current sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no axe) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; with the axe rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        print(f"[orc] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
worst = (99, None)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim == "attack" and m < worst[0]:
        worst = (int(m), f"{dname} frame {f}")
    if m < 2 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[orc] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[orc] {dname} {anim} margins  " + "  ".join(ms))
if worst[1]:
    print(f"[orc] smallest cell margin in the attack: {worst[0]} px ({worst[1]})")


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


if not QUICK and ("se", "idle", 0) in cells:      # where does the idle change without cause? (red, over frame 0)
    mark = np.zeros((CELL, CELL), dtype=bool)
    for a in range(FRAMES):
        b = (a + 1) % FRAMES
        d = cells[("se", "idle", a)] != cells[("se", "idle", b)]
        still = np.abs(refs[("se", "idle", a)] - refs[("se", "idle", b)]).max(-1) < 0.012
        mark |= d & ~grow(~still, N8)
    dbg = to_rgba(cells[("se", "idle", 0)])
    dbg[mark] = (255, 0, 0, 255)
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:78], BG_DARK), 6))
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
        save_rgba(os.path.join(OUT, f"{UNIT}_{dn}.png"), fn(to_rgba(cells[(dname, "idle", 0)])))
        for a in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_{dn}_{a}.png"),
                      np.concatenate([fn(to_rgba(cells[(dname, a, f)])) for f in range(FRAMES)], 1))
        if "death" in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dn}.png"), fn(to_rgba(cells[(dname, "death", FRAMES - 1)])))
    for a in done_anims:   # review sheets: frames 0-3 and 4-7, enlarged, on dark (and the ground row marked)
        wide = a in ("attack", "death")
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[2:78, 0:80] if wide else c[12:78, 12:78])
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}_{half}.png"), np.concatenate([big(c, 4 if wide else 5) for c in sl], 1))

cur = {d: load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")}
have = lambda d: (d, "idle", 0) in cells
if have("se") and have("ne"):
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    row = [cur["se"], new["se"], cur["ne"], new["ne"]]
    crop = lambda c: c[16:78, 14:78]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("se"):
    names = ["ogre", "warrior", None, "knight", "archer", "skeleton", NECRO]
    row = [to_rgba(cells[("se", "idle", 0)]) if n is None else load_rgba(n if os.path.isabs(n) else os.path.join(PIX, f"{n}_se.png"))
           for n in names]
    crop = lambda c: c[14:78, 14:78]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
    for d in [d for d, _ in DIRS if d in ("se", "ne")]:
        z = to_rgba(cells[(d, "idle", 0)])[18:76, 14:78]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))
    stills = [to_rgba(cells[(d, "idle", 0)])[16:78, 12:78] for d, _ in DIRS]
    save_rgba(os.path.join(VIEWS, "stills.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))

_before = os.path.join(HERE, "out_before")
if have("s") and have("n") and os.path.exists(os.path.join(_before, f"{UNIT}_s.png")):
    # the s and n stills as they were (out_before) and as they are now
    row = [load_rgba(os.path.join(_before, f"{UNIT}_s.png")), to_rgba(cells[("s", "idle", 0)]),
           load_rgba(os.path.join(_before, f"{UNIT}_n.png")), to_rgba(cells[("n", "idle", 0)])]
    crop = lambda c: c[12:78, 10:76]
    save_rgba(os.path.join(OUT, "ns_compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_DARK, BG_SAND)], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            save_rgba(os.path.join(curdir, f"{UNIT}_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"{UNIT}_{d}_{a}.png")))
    try:
        res = subprocess.run(["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--cell={CELL}",
                              "--scale=3", "--bg=" + BG_DARK, curdir, OUT], capture_output=True, text=True, timeout=120)
        print("[orc]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[orc] gif failed:", ex)

if "--blend" in ARGV:      # the model itself, posed as the se still, for anyone who wants to open it in Blender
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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "orc.blend"))
    print("[orc] wrote", os.path.join(OUT, "orc.blend"))
print(f"[orc] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
