"""Zombie Shambler -- the fodder of the first dungeon (The Depths). There is no pixel sprite of it yet: its look comes
from the hand-drawn drawZombieShambler() in src/assets/sprites.ts (the hunched reacher: rags, ribs through a tear, one
arm limp and one reaching) and its entry in src/data/units.ts (rot green 7a8f6a, pallid c9d1c0, undead, very slow, a
slow heavy bite). Built and posed in Blender, drawn as hard pixel art in the language of the pixel roster. Started as a
copy of the approved Skeleton (../skeleton/skeleton.py): the same pipeline (ray caster, shading, review sheets, output
naming); the character, its poses and its death are new.

  blender -b --factory-startup -P tools/blender-sprites/zombie_shambler/zombie_shambler.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender, ray-cast through the
sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region / normal / depth buffers, and the picture is
then DECIDED per pixel -- which material, which of its tones, outline, overlap line -- straight in palette colours.

The zombie: a human-sized corpse gone slack. A round back, the neck stuck out in front of the chest, the head lolled
over on to its left shoulder with the jaw hanging; the rags of a red-brown shirt, torn off the left shoulder and torn
open down the right side where two ribs show in a dark hole; trousers torn off at the shins, bare grimy feet. Its
RIGHT arm reaches out in front of it, its LEFT arm hangs dead nearly to the knee, and its LEFT foot is left behind,
turned out: the one it drags. Small marks (the hole and its ribs, the sockets, the mouth, the hair, the torn edges) are
not geometry: they are painted in the model's REST space (decals(), below) and looked up per ray, so they sit still on
the body and never depend on the frame.

EIGHT REAL VIEWS, ONE POSE: all eight directions are ray-cast (s se e ne n nw w sw); nothing is mirrored, and nothing
is placed per view but a small turn of the head into the picture (HEAD_YAW, as the knight and the skeleton have).

Idle: the chest slumps a pixel over to its dead side and heaves back, the head goes with it a frame late, the reaching
hand sinks and lifts, the dead arm swings, the jaw twitches: whole pixels, held states. The head never turns in the idle
or the walk (it is carried about by whole pixels), so the face is one drawing in every frame.
Walk: a step and a drag -- the right foot steps, the left one is hauled up behind without ever leaving the ground; the
body drops on to the step and leans over it, the head and the dead arm follow a frame late.
Attack: the bite. Both hands come up and out, it rears (1, 2), the back whips over and the HEAD goes in between the
hands, the jaw shuts (3, the blow); it worries what it has (4, 5), lets go (6), the still (7). The feet never move.
Death: struck (1), the knees go (2), on them (3), it pitches over (4), hits the ground (5) and lies on its face
(6 = 7 = the corpse), the reaching arm still out ahead of it.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72 (anchor (40, 72)), no
ground shadow; zombie_shambler_<dir>.png, zombie_shambler_<dir>_{idle,walk,attack,death}.png (8 frames),
zombie_shambler_corpse_<dir>.png for all eight dirs. Plus compare.png (the current side is empty: there is no current
pixel sprite), eight.png (the eight stills in compass order), lineup.png (beside the Outlaw, the Skeleton and the Ogre),
corpses.png, all.gif (a row a direction) and review sheets in out/_views.

Options (after `--`):
  --dirs se,ne   only these directions     --anims idle,walk   --quick  stills only
  --ss 4   rays per pixel, each way        --no-gif            --blend  also save zombie_shambler.blend
  --out <dir>   --elev 30   --scale <px/unit>   --key "x,y,z"
(--dirs, --anims and --quick skip the sheets of all eight and the gif.)

Model axes: X = side (+X is the zombie's LEFT), -Y = front, Z = up.
"""

import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
LINEUP = [os.path.join(PIX, "blender", f"{n_}_se.png") for n_ in ("outlaw", "skeleton", "ogre")]      # read only: the game's own files
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "zombie_shambler"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
# Size: the roster's human yardstick is the Rogue / Outlaw, 53 px standing (hood and all). The hand-drawn zombie is
# drawn 0.92 of the hand-drawn knight (a 20 x 22 body against 22 x 24, the head a unit lower): 0.92 x 53 = 49 px.
TOP_ROW, BOT_ROW = 24, 72  # the top of the head (outline row) and the feet: 49 px
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}                # all eight are rendered: a mirrored view would swap its hands
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([float(v) for v in arg("--key", "-0.60,-0.35,0.72").split(",")]); KEY /= np.linalg.norm(KEY)   # key: upper left, in front


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. The flesh is the unit's own rot green (src/data/units.ts:
# colour 7a8f6a, accent c9d1c0, the pallid top tone); the rags, the bone, the darks and the dried blood are roster colours.
OUTLINE = "1b2218"       # the roster's rule: the darkest shade of the unit's own hue
RAMPS = {  # shadow, base, light, highlight, rim
    "flesh":   ("46553f", "7a8f6a", "9fb08c", "c9d1c0", "c9d1c0"),     # rot green, pallid where the light catches it
    "dim":     ("33402f", "46553f", "7a8f6a", "9fb08c", "9fb08c"),     # the same flesh a step down: grimy feet, the neck in the collar
    "shirt":   ("3a2718", "5d3b2e", "7a5248", "8a5a42", "8a5a42"),     # what is left of a shirt: a dull red-brown rag
    "inside":  ("2a1c14", "2a1c14", "2a1c14", "2a1c14", "2a1c14"),     # ... its inside, under the torn hem
    "trouser": ("241f2e", "332c3f", "453f52", "453f52", "453f52"),     # trousers gone to rags at the shins: the roster's darks
    "hair":    ("17141f", "241f2e", "332c3f", "332c3f", "332c3f"),     # lank, matted
    "gap":     ("3a1114", "3a1114", "3a1114", "3a1114", "3a1114"),     # the hole in its side, the tear down its back: old blood
    "gore":    ("5e1a1c", "5e1a1c", "5e1a1c", "5e1a1c", "5e1a1c"),     # round the mouth
    "rib":     ("6f6a55", "a89e7f", "ded4b4", "ded4b4", "ded4b4"),     # bone through the tear
    "socket":  ("17141f", "17141f", "17141f", "17141f", "17141f"),     # the sunken eyes, the open mouth
}
NEW_COLOURS = {"7a8f6a", "c9d1c0", "46553f", "9fb08c", "33402f", "1b2218", "263022", "2a1c14"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_LINE = ci("263022")     # the line where one part stands in front of another: a step above the outline
C_LINE_CLOTH = ci("2a1c14")   # ... the same line inside the rags and the trousers

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("flesh",   "flesh",   1.0,  0.12, 0.50, 0.90, -1, True),
    ("limb",    "flesh",   1.0,  0.05, 0.50, 9.0, -1, False),
    ("hand",    "flesh",   1.2, -0.10, 0.25, 0.78, -1, False),      # the hands are a tone paler: they are what reaches
    ("dim",     "dim",     1.0,  0.15, 0.55, 0.95, -1, True),
    ("shirt",   "shirt",   1.0,  0.10, 0.52, 0.93, -1, True),
    ("inside",  "inside",  0.8,  9.0, 9.0, 9.0, -1, False),
    ("trouser", "trouser", 1.0, -0.12, 0.42, 9.0, -1, False),
    ("hair",    "hair",    1.1,  0.10, 0.70, 9.0, -1, False),
    ("gap",     "gap",     1.2,  9.0, 9.0, 9.0, -1, False),
    ("gore",    "gore",    1.2,  0.00, 0.55, 9.0, -1, False),
    ("rib",     "rib",     2.0, -0.30, 0.86, 9.0, -1, False),
    ("socket",  "socket",  1.5,  9.0, 9.0, 9.0, -1, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_T2 = np.array([r[5] for r in REGIONS])
REG_RIM = np.array([r[6] for r in REGIONS])
REG_CAST = np.array([r[7] for r in REGIONS])
REG_SPEC = np.array([9.0 for r in REGIONS])              # (the knight's glints on plate: nothing here is polished)
# how much the height within its own part (0 foot .. 1 top) adds to N.L: a body is lighter at its top, darker at its foot
REG_GRAD = np.array([{"shirt": 0.20, "trouser": 0.15}.get(r[0], 0.0) for r in REGIONS])
REG_EXPO = np.array([0.0 for r in REGIONS])
VIEW_EXPO = {d: 0.0 for _, d in ALL_DIRS}
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
C_SEAM = C_LINE
C_DEEP = C_LINE
DEEP, SEAM_GAP = 9.0, 9.0
PLATE = np.array([False for r in REGIONS])                # (the knight's plate seams and deep tone: unused)
FLAT = np.array([r[0] in ("gap", "socket", "inside", "gore") for r in REGIONS])
CLOTH = np.array([r[0] in ("shirt", "inside", "trouser", "hair") for r in REGIONS])
C_EYE = ci("dde3ec")      # the dead pale eye in each socket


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
GROUPS = ["", "pelvis", "torso", "head", "jaw",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l"]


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


# --- proportions: the roster's stocky human -- a big head on a short body, about three and a half heads tall -- gone
# slack: the back rounded, the neck stuck out in front of the chest, arms a hand too long, the knees never straight.
Z_HIP, Z_WAIST = 0.385, 0.455
HUNCH = 17.0                              # degrees the chest hangs forward at rest
NECK = np.array([0.0, -0.036, 0.712])     # the head's pivot, torso space: in front of the shoulders, not on top of them
SHO = np.array([0.166, -0.006, 0.650])    # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.078, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.165, 0.150, 0.042        # upper arm, forearm, wrist -> the hand's centre
TH, SH = 0.188, 0.188                     # thigh, shin
ANKLE = np.array([0.0, 0.022, 0.052])     # the ankle, in the foot's own frame

# ---- the trunk: narrow at the waist, a slack belly, a round back (the hump is behind the shoulders); the rags of a shirt
TORSO = [(0.432, 0.116, 0.092, 0.0, 0.000), (0.500, 0.126, 0.104, 0.0, -0.008), (0.580, 0.150, 0.110, 0.0, 0.004),
         (0.648, 0.160, 0.110, 0.0, 0.018), (0.698, 0.118, 0.090, 0.0, 0.016), (0.728, 0.052, 0.052, 0.0, 0.000)]
part("torso", tube([s + (2.3,) for s in TORSO], seg=28), "shirt", group="torso", m="B")
part("neck", tube([(0.670, 0.046, 0.046, 0.0, -0.014), (0.760, 0.042, 0.042, 0.0, -0.040)], seg=10, sub=1), "dim", group="torso",
     m="B", caster=False)

# ---- the shirt's hem: it hangs over the trousers, torn into points all the way round
HEM_NU, HEM_NV, HEM_TOP = 40, 3, 0.462
_HEM_PTS = [0.378, 0.420, 0.366, 0.412, 0.384, 0.430, 0.372, 0.408, 0.360, 0.424]      # the hem's height, point by point round the body


def hem_z(u):
    k = u * len(_HEM_PTS)
    i, t = int(k) % len(_HEM_PTS), k - int(k)
    return _HEM_PTS[i] * (1 - t) + _HEM_PTS[(i + 1) % len(_HEM_PTS)] * t


def hem_fn(u, v):
    a = 2 * math.pi * u
    z = HEM_TOP * (1 - v) + hem_z(u) * v
    k = 1.0 + 0.10 * v
    return (0.122 * k * _pw(math.cos(a), 2.0 / 2.3), 0.098 * k * _pw(math.sin(a), 2.0 / 2.3) - 0.004, z)


part("hem", band(hem_fn, HEM_NU, HEM_NV), "shirt", "inside", group="torso", center=axis_center, m="P", caster=False)

# ---- the hips: trousers
part("pelvis", tube([(0.318, 0.066, 0.064), (0.350, 0.112, 0.090), (0.410, 0.118, 0.092), (0.462, 0.112, 0.088)], seg=20, sub=2),
     "trouser", group="pelvis", m="P", caster=False)

# ---- the head (origin = the neck pivot): a heavy round skull under thin skin, sunken sockets, a slack jaw hung askew
SK_C, SK_S = np.array([0.0, -0.020, 0.118]), (0.238, 0.242, 0.200)
part("cranium", superellipsoid(SK_S[0], SK_S[1], SK_S[2], 0.92, 0.92, U=24, V=14, c=tuple(SK_C)), "flesh", group="head", m="H")
MZ_C, MZ_S = np.array([0.0, -0.074, 0.050]), (0.166, 0.136, 0.100)
part("muzzle", superellipsoid(MZ_S[0], MZ_S[1], MZ_S[2], 0.60, 0.72, U=16, V=8, c=tuple(MZ_C)), "flesh", group="head", m="H",
     caster=False)
JW_C, JW_S = np.array([0.010, -0.070, -0.016]), (0.132, 0.122, 0.078)
part("jaw", superellipsoid(JW_S[0], JW_S[1], JW_S[2], 0.60, 0.72, U=16, V=8, c=tuple(JW_C)), "flesh", group="jaw", m="J",
     caster=False)
SOCK_X, SOCK_HW, SOCK_Z = 0.056, 0.033, (0.088, 0.138)      # the sockets: where, half as wide, from where to where
EYES = [np.array([sx * SOCK_X, SK_C[1] - 0.106 - 0.004, 0.5 * (SOCK_Z[0] + SOCK_Z[1])]) for sx in (-1.0, 1.0)]
MOUTH_Z = -0.012                     # the top of the jaw above this is the dark of the open mouth

# ---- arms (built hanging down -Z from the joint): slack flesh, a big pale hand
_ua = tube([(0.016, 0.036, 0.036), (0.000, 0.047, 0.047), (-UA * 0.5, 0.040, 0.040), (-UA, 0.036, 0.036)], seg=12)
_fa = tube([(0.012, 0.035, 0.035), (-FA * 0.35, 0.036, 0.034), (-FA, 0.028, 0.026)], seg=12)
# the hand: a broad palm and three crooked fingers, spread (the fingers hang down -Z, curled a little to the front)
def _finger(x0, splay, ln=0.058, r=0.0165):
    a_ = math.radians(splay)
    p0 = np.array([x0, -0.004, -FA - FIST - 0.020])
    d_ = np.array([math.sin(a_), -0.30, -math.cos(a_)])
    return sweep([p0, p0 + d_ * ln * 0.55, p0 + (d_ + (0.0, -0.45, 0.10)) * ln], lambda t: r * (1.0 - 0.25 * t), seg=6, up=(0, -1, 0))


_hand = merge(superellipsoid(0.082, 0.062, 0.078, 0.8, 0.8, U=10, V=6, c=(0.0, 0.0, -FA - FIST + 0.006)),
              _finger(-0.028, -24.0), _finger(0.0, 0.0, 0.064), _finger(0.028, 24.0))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "limb", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "limb", group=f"arm_{_n}f", caster=False)
    part(f"hand_{_n}", _hand, "hand", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: trousers to the shin, torn off there; bare grimy feet
_th = tube([(0.020, 0.056, 0.056), (0.000, 0.062, 0.062), (-TH * 0.6, 0.053, 0.053), (-TH, 0.047, 0.047)], seg=12)
_sh = tube([(0.014, 0.047, 0.047), (-SH * 0.4, 0.045, 0.047), (-SH + 0.034, 0.035, 0.035), (-SH, 0.032, 0.032)], seg=12)
_foot = superellipsoid(0.086, 0.172, 0.058, 0.75, 0.85, U=12, V=6, c=(0.0, -0.036, 0.031))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "trouser", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "trouser", group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _foot, "dim", group=f"foot_{_n}", caster=False)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("cranium",)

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
FAMILY = np.array([PN[p["name"]] for p in PARTS])
PART_Z0 = np.array([p["V"][:, 2].min() for p in PARTS])
PART_ZR = np.array([max(p["V"][:, 2].max() - p["V"][:, 2].min(), 1e-6) for p in PARTS])

# ---- the marks (rest space; +X is its LEFT, -Y its front)
RIB_PITCH, RIB_W, RIB_Z0, RIB_SLOPE = 0.058, 0.027, 0.508, 0.30      # three px a rib and its gap; the ribs fall to the front
TEAR_X, TEAR_Z = (-0.170, -0.012), (0.492, 0.626)                    # the hole in its right side: from the breastbone round to the flank
SPINE_Z, SPINE_PITCH = (0.520, 0.690), 0.056                         # the tear down its back: the knobs of the spine
SLEEVE_L, CUFF_R, CUFF_L = -0.108, -0.060, -0.118                    # what is left of a sleeve; where each trouser leg is torn off


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = np.array(TP_NAME)[pidx]
    ax = np.abs(x)
    wob = 0.012 * np.sin(x * 70.0) + 0.008 * np.sin(z * 90.0)
    # ---- the trunk
    tr = names == "torso"
    # the hole in its right side: dark, and the ribs in it
    hole = (tr & (y < 0.045) & (x > TEAR_X[0]) & (x < TEAR_X[1] + 0.5 * wob) & (z > TEAR_Z[0] + wob) & (z < TEAR_Z[1] + wob))
    reg[hole] = RI["gap"]
    zr = z - RIB_SLOPE * y
    reg[hole & (np.mod(zr - RIB_Z0, RIB_PITCH) < RIB_W) & (x < TEAR_X[1] - 0.022) & (z < TEAR_Z[1] - 0.012)] = RI["rib"]
    # the shirt is torn off its right shoulder: skin
    reg[tr & (x < -0.050) & (z > 0.640 - 0.9 * (-x - 0.050) + wob) & (y < 0.060)] = RI["flesh"]
    reg[tr & (z > 0.700)] = RI["dim"]                                                  # the collar: the neck goes in
    # the tear down its back: old blood, the knobs of the spine
    bk = tr & (y > 0.040) & (ax < 0.050 + 0.6 * wob) & (z > SPINE_Z[0]) & (z < SPINE_Z[1])
    reg[bk] = RI["gap"]
    reg[bk & (ax < 0.023) & (np.mod(z - SPINE_Z[0] - 0.012, SPINE_PITCH) < 0.032) & (z < SPINE_Z[1] - 0.012)] = RI["rib"]
    # ---- the head: sunken sockets, the open mouth, blood down the chin, lank hair behind
    face = ((names == "cranium") | (names == "muzzle")) & (y < -0.030)
    reg[face & (np.abs(ax - SOCK_X) < SOCK_HW) & (z > SOCK_Z[0]) & (z < SOCK_Z[1])] = RI["socket"]
    reg[(names == "muzzle") & (z < 0.030) & (y < -0.040)] = RI["socket"]
    jw = names == "jaw"
    reg[jw & (z > MOUTH_Z)] = RI["socket"]
    reg[jw & (z <= MOUTH_Z) & (y < -0.060) & (np.abs(x - JW_C[0]) < 0.034)] = RI["gore"]
    cr = names == "cranium"
    reg[cr & (y - 0.30 * (z - 0.118) > 0.004 + 0.022 * np.sin(x * 55.0)) & (z > 0.046 + 0.026 * np.sin(x * 80.0 + 1.0))] = RI["hair"]
    # ---- the arms: the left sleeve hangs in a rag from the shoulder; the right one is gone
    reg[(names == "ua_l") & (z > SLEEVE_L + 1.6 * wob)] = RI["shirt"]
    # ---- the legs: torn off below the knee on its right, lower on its left
    reg[(names == "sh_r") & (z < CUFF_R + 1.4 * wob)] = RI["dim"]
    reg[(names == "sh_l") & (z < CUFF_L + 1.4 * wob)] = RI["dim"]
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




# ------------------------------------------------------------------ the pose ---
# Everything below is written in the body's own space (+X its LEFT, -Y its front) and is the same in all eight views:
# only the camera turns, nothing is mirrored and nothing is placed per view. Its RIGHT arm reaches; its LEFT arm hangs dead;
# its LEFT foot is the one it drags.
TORSO_YAW = 9.0                                     # the reaching shoulder stands a little forward
TORSO_ROLL = 5.0                                    # the dead-arm shoulder hangs lower
HEAD_DOWN = float(arg("--headdown", -2.0))          # (the head's pitch against the level, after the hunch is taken out)
HEAD_ROLL = float(arg("--headroll", 23.0))          # the head lolls over on to its left shoulder
CROUCH = 0.022                                      # the knees are never straight
# the stance: the right foot under it, the left one left behind and turned out (x, y, z, toe-out, pitch)
FEET0 = ((0.104, 0.036, 0.0, 34.0, 0.0), (-0.096, -0.068, 0.0, -6.0, 0.0))
# The head turns a little into the picture (+ is to its left), as the knight's and the skeleton's do: this is the head
# only; everything else is one pose.
HEAD_YAW = {0: 0.0, 45: -14.0, 90: -16.0, 135: -8.0, 180: 0.0, 225: 8.0, 270: 16.0, 315: 14.0}
KNEE = (0.42, -1.0, 0.0)                            # where the knees point: forward, a little out (times the side)
# the hands, from their own shoulders, in the body's heading frame (x to its left, -y ahead, z up):
REACH_R = np.array([0.050, -0.240, -0.215])         # the right hand: held out in front at chest height, the elbow slack
HANG_L = np.array([0.026, -0.050, -0.338])          # the left hand: hangs, nearly at the knee
# where the hands go when they are placed on the body instead (torso space; the death uses these)
FREE_R, FREE_L = np.array([-0.230, -0.090, 0.330]), np.array([0.230, -0.080, 0.330])


def base_pose():
    return dict(
        b=(0.0, 0.0, -CROUCH), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,   # pelvis (and all above it)
        t_up=0.0, yaw=TORSO_YAW, pitch=0.0, roll=TORSO_ROLL,         # chest, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=HEAD_ROLL, h_up=0.0, h_fwd=0.0, jaw=0.0,    # head; the jaw's drop in px
        rh=REACH_R.copy(), lh=HANG_L.copy(), pole_r=(-0.55, 0.35, -0.75), pole_l=(0.75, 0.55, -0.20),
        feet=FEET0, free=0.0, free_r=FREE_R, free_l=FREE_L, dead=0.0, knee_down=0.0, look=1.0, snap=0, slide=0.0)


# ---- the shamble: a step and a drag. The right foot steps (lands on 0); the left one never leaves the ground: it is
# hauled up behind, turned out, on its toes. Both stand for the same share of the cycle and go back at the same speed
# while they stand, so neither slides; the left foot's whole path lies behind the right one's.
STRIDE, DUTY = 0.120, 0.625
STEP_Y, DRAG_Y = -0.064, 0.042
W_BOB = [-2, -2, -1, 0, 0, 0, -1, -1]                 # px: it drops on to the step, heaves up as the dead leg comes along


def foot_path(p, x, toe, y0=0.0, lift=0.058, drag=False):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and carried back at a
    constant speed (no sliding); then picked up and set down flat -- or, the dragged one, hauled forward on its toes."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    if drag:
        s_ = math.sin(math.pi * t)
        return (x, y0 + STRIDE / 2 - STRIDE * ease(t), 0.020 * s_, toe + 8.0 * s_, 26.0 * s_)
    return (x, y0 + STRIDE / 2 - STRIDE * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, 18.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the bite: it gets both hands on what is in front of it and puts its HEAD in. The feet never move; the hips give a
# little and the back does the rest. Wind-up (1, 2): both hands come up and out, the body rears, the head goes back and
# the jaw drops open. The bite (3): the back whips over, the head goes in and down between the hands, the jaw shuts, the
# elbows fold as it drags the thing to its mouth. Held, and worried from side to side (4, 5). Let go (6), the still (7).
# One motion in body space, straight ahead of it; the same in every view.
# per frame: (drop px, shift forward, chest pitch, chest yaw, chest roll, head yaw, head pitch, head roll, head out, jaw px)
BITE_BODY = {
    1: (0, -0.008, -5.0, 6.0, 3.0, 0.0, -8.0, 12.0, 0.000, 1),
    2: (1, -0.016, -13.0, 2.0, 1.0, 0.0, -18.0, 5.0, 0.000, 2),
    3: (-2, 0.050, 16.0, 0.0, 0.0, 0.0, -10.0, 4.0, 0.050, 0),
    4: (-2, 0.054, 19.0, -3.0, -2.0, 0.0, -8.0, -9.0, 0.050, 0),
    5: (-2, 0.046, 13.0, 3.0, 2.0, 0.0, -10.0, 12.0, 0.044, 0),
    6: (-1, 0.016, 5.0, 7.0, 4.0, 0.0, 0.0, 17.0, 0.010, 1),
}
# the hands, from their own shoulders (heading frame): right, left
BITE_ARMS = {
    1: ((0.060, -0.270, -0.070), (-0.020, -0.180, -0.210)),
    2: ((0.074, -0.300, 0.000), (-0.074, -0.290, -0.030)),      # both up and out: the grab
    3: ((0.080, -0.270, -0.150), (-0.080, -0.270, -0.160)),     # dragged down and in as the head goes in over them
    4: ((0.078, -0.262, -0.160), (-0.084, -0.262, -0.170)),
    5: ((0.084, -0.250, -0.150), (-0.078, -0.250, -0.156)),
    6: ((0.064, -0.250, -0.150), (-0.020, -0.130, -0.270)),
}

# ---- the death: it goes down the way it walked -- forward. Struck (1) it rocks back; the knees go (2) and it is on them
# (3), the arms hanging; it pitches over (4), hits the ground (5) and lies there on its face (6 = 7 = the corpse), the
# reaching arm still out ahead of it, the dead one bent at its side, the head turned.
KNEEL_DROP, KNEEL_FOOT = 0.142, 0.150               # how far the hips sink on to its knees; how far the feet go back
LIE_HIP = np.array([0.0, -0.250, 0.098])            # the hips, when it lies
LIE_R, LIE_L = np.array([-0.225, -0.086, 0.952]), np.array([0.318, -0.086, 0.560])      # the hands then (torso space)


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # it stands and sags, as slowly as a thing with nothing in its head. Everything moves in WHOLE pixels and in held
        # states (a body that drifts by less than a pixel crawls along every edge): the chest slumps a pixel and over to
        # its dead side and heaves back; the head goes with it a frame late; the reaching hand sinks; the dead arm
        # swings out; the jaw twitches. THE HEAD NEVER TURNS in the idle or the walk: it is carried about by whole
        # pixels (pose(): snap), so the face is one drawing in every frame -- a head that rolled a few degrees redrew
        # its mouth a pixel thicker or thinner each time, and that is the flicker this roster does not have.
        sag = [0, 0, -1, -1, -1, -1, 0, 0][f]
        late = [0, 0, 0, -1, -1, -1, -1, 0][f]                 # the same slump, a frame late: what the head and the dead arm do
        C.update(t_up=sag, roll=TORSO_ROLL + 2.5 * (1 if sag else 0), h_up=late - sag, h_late=(TORSO_ROLL + 2.5 * (1 if late else 0), late),
                 jaw=[0, 0, 0, 0, 0, 1, 1, 0][f],
                 rh=REACH_R + (0.0, 0.0, px_up([0, 0, 0, 0, -1, -1, 0, 0][f])),
                 lh=HANG_L + (px_up([0, 0, 0, 1, 1, 1, 1, 0][f]), 0.0, 0.0), snap=1)
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fr = foot_path(f / FRAMES, FEET0[1][0], FEET0[1][3], STEP_Y)                           # the right foot steps: lands on 0
        fl = foot_path(f / FRAMES + 0.5, FEET0[0][0], FEET0[0][3], DRAG_Y, drag=True)          # the left one is dragged: 1..4
        lean = math.cos(ph - 2 * math.pi * 2 / FRAMES)                                         # +1: over the right foot (frame 2)
        lean1 = math.cos(ph - 2 * math.pi * 3 / FRAMES)                                        # ... the head, a frame late
        C.update(b=(-0.016 * lean, -0.012, -CROUCH + px_up(bob)), p_yaw=4.0 * c, p_roll=-2.0 * lean,
                 yaw=TORSO_YAW - 3.0 * c, pitch=[7, 6, 3, 1, 0, 0, 1, 4][f], roll=TORSO_ROLL - 1.0 - 5.0 * lean,
                 h_up=lag - bob, snap=1,      # the head rides the body a frame late, by whole pixels; it never turns (see the idle)
                 jaw=[1, 1, 0, 0, 0, 0, 0, 0][f],
                 rh=REACH_R + (0.0, 0.012 * math.cos(ph - 0.8), px_up(lag - bob) + 0.010 * math.cos(ph - 0.8)),
                 lh=HANG_L + (0.012 * lean1, 0.046 * math.sin(ph - 1.4), 0.0),
                 feet=(fl, fr))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0 or i == FRAMES - 1:      # (7: the picture of the still is used for this frame)
            return channels("idle", 0, view_deg)
        bz, sh, pitch, yaw, roll, hy, hp, hr, hf, jaw = BITE_BODY[i]
        rh, lh = BITE_ARMS[i]
        grab = 1.0 if i in (2, 3, 4, 5) else 0.5
        C.update(b=(0.0, -sh, -CROUCH + px_up(bz)), pitch=pitch, yaw=yaw, roll=roll, h_yaw=hy, h_pitch=hp, h_roll=hr, h_fwd=hf,
                 jaw=jaw, rh=np.array(rh), lh=np.array(lh),
                 pole_r=lerp(C["pole_r"], (-1.0, 0.30, -0.45), grab), pole_l=lerp(C["pole_l"], (1.0, 0.30, -0.45), grab),
                 look=0.0 if i in (2, 3, 4, 5) else 0.5)
    elif anim == "death":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        kn = [0, 0.15, 0.62, 1.0, 1.0, 1.0, 1.0, 1.0][i]
        fall = [0, 0, 0, 0.0, 0.38, 1.0, 1.0, 1.0][i]              # it goes over slowly, then all at once
        k_, t_ = ease(kn), ease(fall)
        hip0 = np.array([0.0, [0, 0.026, 0.006, 0, 0, 0, 0, 0][i] - 0.050 * k_, Z_HIP - CROUCH - KNEEL_DROP * k_ + px_up([0, 1, 0, 0, 0, 0, 0, 0][i])])
        hip = lerp(hip0, LIE_HIP, t_) + (0.0, 0.0, 0.050 * math.sin(math.pi * t_))
        lf, rf = FEET0
        # the feet go back under it as the knees come down, and lie behind it at the end: the left leg bent out, the right one straight
        feet = ((lf[0] + 0.060 * t_, lf[1] + KNEEL_FOOT * k_ - 0.120 * t_, 0.052 * k_ - 0.010 * t_, lf[3] * (1 - 0.5 * k_) + 30.0 * t_, 56.0 * k_ + 20.0 * t_),
                (rf[0] - 0.010 * t_, rf[1] + (KNEEL_FOOT + 0.090) * k_ - 0.130 * t_, 0.052 * k_ - 0.010 * t_, rf[3] * (1 - 0.5 * k_), 56.0 * k_ + 20.0 * t_))
        C.update(dead=max(kn * 0.5, 0.5 + 0.5 * fall) if kn >= 1.0 else kn * 0.5, knee_down=k_, slide=(kn + 2.0 * fall) / 3.0,
                 b=tuple(hip - (0.0, 0.0, Z_HIP)), p_pitch=90.0 * t_ + (4.0 if i == 5 else 0.0), p_roll=[0, 0, -3, -4, -3, 0, 0, 0][i],
                 pitch=[0, -12, -2, 12, 8, -HUNCH - 6.0, -HUNCH - 3.0, -HUNCH - 3.0][i], roll=TORSO_ROLL * (1 - t_) + [0, 3, -4, -3, 0, 0, 0, 0][i],
                 yaw=TORSO_YAW * (1 - t_),
                 h_pitch=[0, -20, 6, 26, 14, -6, 0, 0][i], h_roll=HEAD_ROLL * (1 - t_) + [0, -8, 6, 4, 0, 0, 0, 0][i] + 10.0 * t_,
                 h_yaw=62.0 * t_, jaw=[0, 2, 1, 1, 1, 1, 1, 1][i], look=1.0 - max(k_, t_),
                 free=[0, 0.35, 0.8, 1, 1, 1, 1, 1][i],
                 free_r=lerp(FREE_R, LIE_R, t_), free_l=lerp(FREE_L, LIE_L, t_),
                 pole_r=lerp(C["pole_r"], (-1.0, 0.25, -0.10), t_), pole_l=lerp(C["pole_l"], (1.0, 0.25, -0.30), t_),
                 feet=feet)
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


DEAD_SLIDE = {}
NECK0 = xform(T((0.0, 0.0, -CROUCH)) @ T((0, 0, Z_WAIST)) @ R4(ypr(TORSO_YAW, HUNCH, TORSO_ROLL)) @ T((0, 0, -Z_WAIST)), NECK)     # the neck of the still


def pose(anim, f, view_deg, _measure=False):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg))
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    # the head: it looks where it is going, not where the chest points (look = 1: its attitude is set in the world, and
    # the chest only carries it about); in the bite and the fall the chest takes it over (look -> 0).
    R_att = B[:3, :3] @ ypr(C["h_yaw"], C["h_pitch"] + HEAD_DOWN, C["h_roll"])
    R_free = ypr(C["h_yaw"] + HEAD_YAW[view_deg], C["h_pitch"] + HEAD_DOWN, C["h_roll"])
    q_ = Matrix(R_att.tolist()).to_quaternion().slerp(Matrix(R_free.tolist()).to_quaternion(), min(max(C["look"], 0.0), 1.0))
    neck = xform(B, NECK + (0, -C["h_fwd"], 0.0))
    if C.get("h_late"):      # (idle) the head is where the chest was a frame ago
        roll_, up_ = C["h_late"]
        neck = xform(Pm @ T((0, 0, Z_WAIST + px_up(up_))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, roll_)) @ T((0, 0, -Z_WAIST)), NECK) - (0.0, 0.0, px_up(C["h_up"]))
    if C["snap"]:            # idle and walk: the head is set down a WHOLE number of pixels from where the still has it, in
        nw_, rw_ = xform(ROOT, neck), xform(ROOT, NECK0)       # the picture, so the face is the same drawing in every frame
        d_ = project(nw_) - project(rw_)
        dd_ = np.round(d_) - d_
        neck = xform(R4(rot("z", -view_deg)), nw_ + np.array([dd_[0] / S_PX, 0.0, 0.0]) - UPV * (dd_[1] / S_PX))
    H = T(neck + (0.0, 0.0, px_up(C["h_up"]))) @ R4(np.array(q_.to_matrix()))
    M = {"B": B, "P": Pm, "H": H}

    # ---- the arms: each hand is put where it belongs from its own shoulder, in the frame of the body's heading
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    HD = rot("z", C["p_yaw"] + 0.5 * (C["yaw"] - TORSO_YAW))
    hand = {"r": sho["r"] + HD @ np.array(C["rh"], dtype=float), "l": sho["l"] + HD @ np.array(C["lh"], dtype=float)}
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    for n_ in ("r", "l"):
        pole = B[:3, :3] @ np.array(C[f"pole_{n_}"], dtype=float)
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd)
    # ---- legs
    kd = C["knee_down"]
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(Pm, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * KNEE[0] * (1 + 1.5 * kd * (1 if sgn > 0 else 0.2)), KNEE[1], KNEE[2] - 0.9 * kd))
        if kd > 0:           # the foot stays on the end of the shin
            Fm = T(An - ank) @ Fm
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

    g = C["dead"]
    M["J"] = M["H"] @ T((0.0, 0.0, -px_up(C["jaw"])))
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        Vr = xform(M[p["m"]], p["V"])
        Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if g > 0:                # a body lies where it fell: it is moved whole on to the ground row, never squashed
        if not _measure:
            if view_deg not in DEAD_SLIDE:      # ... and so that its middle lies under the anchor
                xs_ = pose("death", FRAMES - 1, view_deg, _measure=True)["W"][:, 0]
                DEAD_SLIDE[view_deg] = -0.5 * float(xs_.min() + xs_.max())
            W[:, 0] += DEAD_SLIDE[view_deg] * ease(C["slide"])
        lo = float(over.min())
        W[:, 1] -= lo / math.sin(ELEV)
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    HB, BB, PB = ROOT @ M["H"], ROOT @ M["B"], ROOT @ M["P"]
    return dict(view=view_deg, trail=[], W=W, C=C, HB=HB, BB=BB, PB=PB, M={k: ROOT @ v for k, v in M.items()},
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]), body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]))


# ---- the fit: in the se still the top of the head lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    W = pose("idle", 0, 45)["W"]
    top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
    feet = np.concatenate([W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] for n in ("foot_l", "foot_r")])
    bot = (feet @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)))
    AY = TOP_ROW + 0.60 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


AY = -1e5
_fit()
_fit()       # (the pose's pixel offsets depend on the scale: once more)
print(f"[zombie] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
    restp = REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None]
    reg0 = reg
    reg = decals(TPART[idx[hi]], restp, reg)
    hgt = (restp[:, 2] - PART_Z0[TPART[idx[hi]]]) / PART_ZR[TPART[idx[hi]]]          # height within its own part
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
    Rg0 = full(reg0, -1, np.int64)
    base = np.stack([(Rg0 == r).sum(-1) for r in range(NREG)], -1).argmax(-1)      # what the pixel is under its marks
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
    hb = (full(hgt, 0.0, np.float64) * sel).sum(-1) / ns
    grp = full(TGROUP[idx[hi]], 0, np.int64)
    gsel = np.where(sel, grp, -1).max(-1)                      # the group of the winning region's samples
    prt = full(TPART[idx[hi]], 0, np.int64)
    # the part most of the winning samples belong to (a plate keeps its own edge)
    pcnt = np.stack([((prt == q) & sel).sum(-1) for q in range(len(PARTS))], -1)
    psel = pcnt.argmax(-1)

    def place(a, fill, dtype, tail=()):
        o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    return dict(cov=place(cov, 0.0, np.float64), reg=place(np.where(cov > 0, win, -1), -1, np.int64),
                counts=place(counts, 0, np.int64, (NREG,)),
                nrm=place(nrm, 0.0, np.float64, (3,)), dep=place(np.where(cov > 0, dep, 99.0), 99.0, np.float64),
                pos=place(pos, 0.0, np.float64, (3,)), shad=place(shad, 0.0, np.float64), hb=place(hb, 0.5, np.float64),
                grp=place(np.maximum(gsel, 0), 0, np.int64), part=place(psel, 0, np.int64), base=place(base, 0, np.int64))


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



LINE_GAP = 0.050
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Parts that join never draw a line between them.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _s in ("r", "l"):
    _gap(f"arm_{_s}f", f"hand_{_s}", 9.0)
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 9.0)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 9.0)
    _gap("pelvis", f"thigh_{_s}", 9.0)
    _gap("torso", f"arm_{_s}u", 0.032)
    _gap("torso", f"arm_{_s}f", 0.040)
    _gap("torso", f"hand_{_s}", 0.035)
    _gap("torso", f"thigh_{_s}", 9.0)
_gap("torso", "pelvis", 9.0)
_gap("head", "jaw", 9.0)
_gap("torso", "head", 0.035)
_gap("torso", "jaw", 0.035)
DEAD_LINES = float(arg("--deadlines", 0.60))
A_CUT, A_HYST, T_HYST = float(arg("--acut", 0.45)), 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
CAST_DROP = float(arg("--castdrop", 0.30))


def fx_layer(P):
    """(Nothing: a bite makes no light.) -> int8 map of zeros."""
    return np.zeros((CELL, CELL), dtype=np.int8)


# ---- marks never flicker. A mark (the blood on the chin, the ribs, the dark of a tear) that is only just in view comes and
# goes by the pixel as the body moves; so whether a view shows a mark at all is decided ONCE, from that view's still, and
# holds for its idle and its walk (shade(hide=...)). In the bite and the fall, where the body really turns, a mark shows
# only while at least MARK_MIN pixels of it do. And no mark is ever one lone pixel.
MARKS = ("gore", "rib", "gap")
MARK_MIN = {"gore": 3, "rib": 7, "gap": 12}
# the eyes each view shows (0 = its right eye, 1 = its left): decided here, once, not by what a frame happens to uncover
EYE_VIEWS = {0: (0, 1), 45: (0, 1), 315: (0, 1), 90: (0,), 270: (1,), 135: (), 180: (), 225: ()}


def mark_counts(B):
    return {m: int(((B["reg"] == RI[m]) & (B["cov"] >= A_CUT)).sum()) for m in MARKS}


def shade(B, P, state=None, hide=None, eyes_ok=None):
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
    if hide is None:         # (the bite, the fall) a mark shows only while enough of it does
        hide = [m for m in MARKS if int(((reg == RI[m]) & solid).sum()) < MARK_MIN[m]]
    if "gap" in hide and "rib" not in hide:
        hide = list(hide) + ["rib"]
    for m in ("rib", "gap", "gore"):
        if m in hide:
            mk = reg == RI[m]
            reg[mk] = RI["gap"] if (m == "rib" and "gap" not in hide) else B["base"][mk]
    for m in MARKS:          # no mark is one lone pixel
        mk = solid & (reg == RI[m])
        nb = sum(shifted(mk, dy, dx, False).astype(int) for dy, dx in N8)
        lone = mk & (nb == 0)
        if m == "rib":       # (a rib's lone pixel goes back into the dark of its hole)
            near_gap = sum(shifted(solid & (reg == RI["gap"]), dy, dx, False).astype(int) for dy, dx in N4) > 0
            reg[lone & near_gap] = RI["gap"]
            lone &= ~near_gap
        reg[lone] = B["base"][lone]
    r = np.maximum(reg, 0)

    # ---- tone: hard steps of N.L; a cast shadow takes the plate down to its shade tone, never to black
    v = B["nrm"] @ KEY
    vg = v + REG_GRAD[np.maximum(reg, 0)] * (B["hb"] - 0.55) + REG_EXPO[np.maximum(reg, 0)] * VIEW_EXPO[P["view"]]
    t0, t1, t2 = REG_T0[r], REG_T1[r], REG_T2[r]
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r] & CAST_ON, vg - CAST_DROP, vg)      # a cast shadow dims the plate; its form stays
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

    # ---- rim: the cold back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rimt = REG_RIM[r]
    rim = solid & (rimt > tone) & open_r & (B["nrm"][..., 0] > 0.25)
    img[rim] = REG_COL[r[rim], rimt[rim]]
    # ---- glints: the hard little highlights of polished plate, where it looks straight at the key
    spec = solid & (vg > REG_SPEC[r]) & ~((B["shad"] > 0.5) & CAST_ON)
    if prev is not None:
        spec |= solid & prev["spec"] & (prev["reg"] == reg) & (vg > REG_SPEC[r] - 0.02)
    img[spec] = REG_COL[r[spec], 4]
    # ---- the deep of the plate: what is turned right away from the key, the dark the base knight has between his bright plates
    deep = solid & PLATE[r] & (lit < t0 - DEEP) & ~rim
    if prev is not None:
        deep |= solid & PLATE[r] & prev["deep"] & (prev["reg"] == reg) & (lit < t0 - DEEP + T_HYST) & ~rim
    img[deep] = C_DEEP

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    gapk = DEAD_LINES if C.get("dead", 0.0) > 0.6 else 1.0      # on the ground the limbs lie close: a smaller step still draws the line between two of them
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold * gapk)
    line &= ~FLAT[r]
    line &= (reg != RI["rib"])                         # (the ribs are too thin to give up pixels)
    seam = np.zeros(solid.shape, dtype=bool)
    img[line & ~CLOTH[r]] = C_LINE
    img[line & CLOTH[r]] = C_LINE_CLOTH
    # ---- the dead pale eye in each socket: one pixel, only where the socket itself shows
    eyes = []
    sock = solid & (reg == RI["socket"]) & (g == GROUPS.index("head"))
    eyes_k = []
    for k_ in (EYE_VIEWS[P["view"]] if eyes_ok is None else [k for k in EYE_VIEWS[P["view"]] if k in eyes_ok]):      # the socket pixel nearest to where the eye is (never farther than a pixel and a half)
        px_, py_ = project(xform(P["HB"], EYES[k_]))
        best = None
        for yy in range(int(math.floor(py_)) - 2, int(math.floor(py_)) + 3):
            for xx in range(int(math.floor(px_)) - 2, int(math.floor(px_)) + 3):
                if 0 < xx < CELL - 1 and 0 < yy < CELL - 1 and sock[yy, xx] and (xx, yy) not in eyes:
                    d2 = (xx + 0.5 - px_) ** 2 + (yy + 0.5 - py_) ** 2
                    if d2 <= 1.6 ** 2 and (best is None or d2 < best[0] - 1e-9):
                        best = (d2, xx, yy)
        if best:
            eyes.append((best[1], best[2]))
            eyes_k.append(k_)
    if len(eyes) == 2 and abs(eyes[0][0] - eyes[1][0]) <= 1 and abs(eyes[0][1] - eyes[1][1]) <= 1:      # never two eyes touching
        eyes = eyes[:1]
    if C.get("dead", 0.0) > 0.45:     # they close as it goes down
        eyes = []
    for ex_, ey_ in eyes:
        img[ey_, ex_] = C_EYE

    # ---- the outline over everything
    fl = fx_layer(P)
    ringm = ~solid & grow(solid)
    sm = np.zeros(solid.shape, dtype=np.int8)
    img[ringm] = C_OUT
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, sm[..., None] / 4.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, spec=spec, seam=seam, deep=deep, eyes=set(eyes_k)), ref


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
S_FIT = S_PX
S_VIEW = {}


SCALE_BAND = float(arg("--band", 0.05))


def _fit_view(deg):
    global AY, S_PX, PXZ
    S_PX, AY = S_FIT, -1e5
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    W = pose("idle", 0, deg)["W"]
    top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
    bot = float((W @ UPV).min())
    return (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)


def seat(deg):
    """Every direction stands on the same ground row. Facing south it is TOP_ROW..BOT_ROW tall (the size the roster is
    measured at). A hunched body is a different height on screen from every side -- its head hangs out in front of its
    feet, so it draws lower from in front and higher from behind -- and a scale that made all eight the same height would
    make it a tenth broader from the front than from the back. So each view's scale may differ from the south one by
    SCALE_BAND at most; the rest of the difference is left in the picture as height (a pixel or two).
    Sets S_PX, PXZ and AY; returns AY."""
    global AY, S_PX, PXZ
    if deg not in S_VIEW:
        if 0 not in S_VIEW:
            S_VIEW[0] = float(arg("--scale", _fit_view(0)))
        if deg != 0:
            S_VIEW[deg] = float(arg("--scale", min(max(_fit_view(deg), S_VIEW[0] * (1 - SCALE_BAND)), S_VIEW[0])))
    S_PX = S_VIEW[deg]
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    return AY


if "--probe" in ARGV:      # where the parts land on screen in each still (rows and columns), for checking a pose by numbers
    for dname, deg in DIRS:
        seat(deg)
        Wp = pose("idle", 0, deg)["W"]
        for p in PARTS:
            sc = project(Wp[p["off"]:p["off"] + len(p["V"])])
            print(f"[probe] {dname:>2} {p['name']:<12} cols {sc[:, 0].min():5.1f}..{sc[:, 0].max():5.1f}  rows {sc[:, 1].min():5.1f}..{sc[:, 1].max():5.1f}")
cells, refs, bodyrows, idle0, helm = {}, {}, {}, {}, {}
HIDE = {}
HELD = (3, 4, 5)
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    AY_VIEW[dname] = seat(deg)
    print(f"[zombie] {dname}: scale {S_PX:.2f} px/unit ({100 * S_PX / S_VIEW[0] - 100:+.1f}% against s)")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"] @ UPV).min()) for f_ in range(FRAMES))
            AY = AY_VIEW[dname] - round(AY_VIEW[dname] - AY)       # ... by a whole number of pixels: the walk is the still's own drawing, moved
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"[zombie] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
        if dname not in HIDE:    # what this view shows of the marks is decided once, from its still
            mc_ = mark_counts(cast(pose("idle", 0, deg)["W"])) if AY != AY_VIEW[dname] else mark_counts(bufs[0][0])
            HIDE[dname] = [m for m in MARKS if mc_[m] < MARK_MIN[m]]
            print(f"[zombie] {dname}: marks in the still {mc_}; hidden in this view's idle and walk: {HIDE[dname] or 'none'}")
        held_hide, held_eyes = None, None
        if anim == "attack" and not QUICK:      # the bite is HELD on 3, 4, 5: what shows of the marks and the eyes there is one decision
            held_hide = [m for m in MARKS if min(mark_counts(bufs[f_][0])[m] for f_ in HELD) < MARK_MIN[m]]
            held_eyes = set.intersection(*[shade(bufs[f_][0], bufs[f_][1], None, hide=held_hide)[1]["eyes"] for f_ in HELD])
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if f == 0 and anim in ("attack", "death") and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # the very picture the idle shows: no pop going in
                elif f == FRAMES - 1 and anim == "attack" and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # ... and none coming out: the attack ends on the still
                elif f == FRAMES - 1 and anim == "death":
                    pass                                          # the last two frames are one picture: it lies still
                else:
                    if anim == "attack" and f in HELD:
                        img, state, ref = shade(bufs[f][0], bufs[f][1], state, hide=held_hide, eyes_ok=held_eyes)
                    else:
                        img, state, ref = shade(bufs[f][0], bufs[f][1], state, hide=HIDE[dname] if anim in ("idle", "walk") else None)
                if f == 0 and anim == "idle":
                    idle0[(dname, "idle")] = (img, state, ref)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                rows_ = np.nonzero(state["solid"].any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                gr_ = bufs[f][0]["grp"]
                hy_, hx_ = np.nonzero(state["solid"] & (gr_ == GROUPS.index("head")))
                helm[(dname, anim, f)] = (int(hy_.min()) - 1, float(hx_.mean())) if len(hy_) else (0, 0.0)
    print(f"[zombie] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[zombie] colours used: {len(used)} (limit 32): {' '.join(used)}")
if not PARTIAL:
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[zombie] alpha values in the cells: {alphas}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        print(f"[zombie] {dname:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()}")
for d_, _deg in DIRS:      # frame 0 = the still, the settled end of the death, the loop seams, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[zombie] {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
              f"attack 7 vs idle 0 = {df((d_, 'attack', 7), (d_, 'idle', 0))}, death 0 vs idle 0 = {df((d_, 'death', 0), (d_, 'idle', 0))}, "
              f"death 6 vs 7 = {df((d_, 'death', 6), (d_, 'death', 7))}, death 5 vs 6 = {df((d_, 'death', 5), (d_, 'death', 6))}, "
              f"idle 7 vs idle 0 = {df((d_, 'idle', 7), (d_, 'idle', 0))}, walk 7 vs walk 0 = {df((d_, 'walk', 7), (d_, 'walk', 0))}")
worst = {a_: (99, None) for a_ in ("idle", "walk", "attack", "death")}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim in worst and m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[zombie] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[zombie] {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # how far the head goes in: its top row and its centre column, frame by frame
    if (dname, "attack", 0) in cells:
        print(f"[zombie] {dname:>2} attack, head top row / head centre column by frame: " +
              " ".join(f"{f}:{helm[(dname, 'attack', f)][0]}/{helm[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"[zombie] smallest cell margin (left, right, top) in the {a_}: {m_} px ({w_})")


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still_ = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still_, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    if "idle" in done_anims or QUICK:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: frames 0-3 and 4-7, enlarged, on dark (and the ground row marked)
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[10:78, 4:76])
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}_{half}.png"), np.concatenate([big(c, 5) for c in sl], 1))

for a in done_anims:       # one sheet an animation: a row a direction, all eight frames, 2x (and the same at 1x, on dark and on sand)
    rows_, rows1 = [], []
    for dname in [d for d, _ in ALL_DIRS if (d, a, 0) in cells]:
        fr, fr1 = [], []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("se", "s", "n") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[10:78, 4:76])
            fr1.append(np.concatenate([flat(to_rgba(cells[(dname, a, f)]), bg_)[14:76, 8:72] for bg_ in (BG_DARK, BG_SAND)], 0))
        rows_.append(np.concatenate(fr, 1))
        rows1.append(np.concatenate(fr1, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 2))
        save_rgba(os.path.join(VIEWS, f"sheet1x_{a}.png"), np.concatenate(rows1, 0))

have = lambda d: (d, "idle", 0) in cells
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
EMPTY = np.zeros((CELL, CELL, 4), dtype=np.uint8)      # there is no current pixel sprite of this unit: its side of the sheet stays empty
if have("se") and have("ne"):
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    save_rgba(os.path.join(OUT, "compare.png"),
              sheet([EMPTY, new["se"], EMPTY, new["ne"]], lambda c: c[16:78, 10:74], 4, (BG_SAND, BG_DARK)))
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
if all(have(d) for d in COMPASS):      # the eight stills in compass order, on dark and on sand; and at game size
    save_rgba(os.path.join(OUT, "eight.png"),
              sheet([to_rgba(cells[(d, "idle", 0)]) for d in COMPASS], lambda c: c[16:78, 8:72], 4, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"),
              sheet([to_rgba(cells[(d, "idle", 0)]) for d in COMPASS], lambda c: c[16:78, 8:72], 1, (BG_DARK, BG_SAND)))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):      # the eight corpses
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], lambda c: c[32:78, 2:78], 4, (BG_DARK, BG_SAND)))
if have("se"):      # beside the Outlaw, the Skeleton and the Ogre (the game's own files), 3x on the dark floor; and the same at 1x and 2x
    row = [load_rgba(LINEUP[0]), to_rgba(cells[("se", "idle", 0)])] + [load_rgba(n) for n in LINEUP[1:]]
    save_rgba(os.path.join(OUT, "lineup.png"), sheet(row, lambda c: c[8:78, 8:72], 3, (BG_DARK,)))
    save_rgba(os.path.join(VIEWS, "lineup_1x.png"), sheet(row, lambda c: c[8:78, 8:72], 1, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(VIEWS, "lineup_2x.png"), sheet(row, lambda c: c[8:78, 8:72], 2, (BG_DARK, BG_SAND)))
    for d in [d for d, _ in DIRS]:
        z = to_rgba(cells[(d, "idle", 0)])[16:76, 10:72]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print("[zombie]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[zombie] gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{UNIT}.blend"))
    print("[zombie] wrote", os.path.join(OUT, f"{UNIT}.blend"))
print(f"[zombie] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
