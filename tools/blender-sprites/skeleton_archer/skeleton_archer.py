"""Skeleton Archer -- ranged fodder of The Bonefields (unit id skeleton_archer). A copy of the approved
Skeleton's builder (../skeleton/skeleton.py) with the sword and shield taken away: THE SAME BODY at the
same size (same bones, same proportions, same wide bow-legged stance, same rattle, 45 px tall), so the two
read as one army. Its own: a short recurve BOW of dark old wood with bone tips in its LEFT hand, a quiver
on its back (cold blue fletching over the right shoulder), a ragged grave-violet cowl scrap round the neck
and shoulders, a leather bracer on the bow arm. The bow, the string, the arrow, the draw and the walking
shot are done the way the roster's archers do them (../archers/archer.py).

  blender -b --factory-startup -P tools/blender-sprites/skeleton_archer/skeleton_archer.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender,
ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region /
normal / depth buffers, and the picture is then DECIDED per pixel -- which material, which of
its tones, outline, overlap line -- straight in palette colours.

TRUE HANDS, EIGHT REAL VIEWS: one body in every view -- the bow in its LEFT hand, the RIGHT hand draws;
only the camera turns. All eight directions are ray-cast (s se e ne n nw w sw); nothing is mirrored.
ONE HOLD: the carry (BOW_G0 ...), the stance (FEET0) and the head are set once in body space. The bow is a
thin stave in a plane: seen along that plane it is edge-on.

The attack (the game fires its own arrow on frame 3; the feet are planted): 0 the carry | 1 the bow comes
up, an arrow on the string, half drawn, the ribcage turning side-on | 2 full draw, the string hand under
the jaw | 3 THE RELEASE: the arrow is gone, the string straight, the string hand flicked back, the bow
kicks, the jaw clacks | 4, 5 the follow-through held, the bow rocking forward | 6 coming down | 7 the carry.
The aim is given in MODEL space: the arrow lies on its facing line (x = 0) in every view, so facing the
camera or away from it the arrow runs straight down / up the centre line of the picture.

The walking shot (walk_attack): from the hips up it IS the attack, frame for frame; under it the legs walk
one whole, shortened cycle. See THE WALKING SHOT below.

Death: it comes apart like the Skeleton does, into the same heap -- pelvis and ribcage on the ground, long
bones across each other, the skull last, on top; the bow flat on the ground in front, the quiver behind
(HEAP: one heap in body space, seen from eight cameras) -- and lies still (6 = 7 = the corpse).

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72 (anchor
(40, 72)), no ground shadow; skeleton_archer_<dir>.png, skeleton_archer_<dir>_{idle,walk,attack,death,
walk_attack}.png (8 frames), skeleton_archer_corpse_<dir>.png for all eight dirs. Plus compare.png (the
game's Skeleton / this, se and ne), eight.png, lineup.png (beside the game's Knight, Skeleton, Necromancer
and Ogre), corpses.png, walk_attack_compare.png, all.gif, walk_attack.gif and review sheets in out/_views.

Options (after `--`):
  --dirs se,ne   only these directions     --anims idle,walk   --quick  stills only
  --ss 4   rays per pixel, each way        --no-gif
  --out <dir>   --elev 30   --scale <px/unit>   --key "x,y,z"
(--dirs, --anims and --quick skip the roster-palette report, the sheets of all eight and the gifs.)

Model axes: X = side (+X is the skeleton's LEFT), -Y = front, Z = up.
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
HANDS = "true"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
GAME = os.path.join(PIX, "blender")                   # the game's reworked sprites: what it stands beside
LINEUP_L, LINEUP_R = ("knight", "skeleton"), ("necromancer", "ogre")
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "skeleton_archer"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 29, 72  # the base skeleton's skull top (outline row) and feet, se still: 45 px
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}                # all eight are rendered: a mirrored view would swap its hands
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if not arg("--anims") or a in arg("--anims").split(",")]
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
# Every colour is named here; nothing else can reach a cell. All but one are roster colours (the
# union of the existing stills), most of them the base skeleton's own; the one outside it is the
# Necromancer's accent (src/data/units.ts), for the glint in the sockets.
OUTLINE = "392925"       # the roster's rule: the darkest shade of the unit's own hue (the base skeleton's brown)
RAMPS = {  # shadow, base, light, highlight, rim
    "bone":    ("6f6a55", "a89e7f", "cbc4b0", "ded4b4", "ded4b4"),     # aged, yellowed: the pale top tone only where it faces the key
    "limb":    ("6f6a55", "a89e7f", "cbc4b0", "cbc4b0", "cbc4b0"),
    "spine":   ("655d47", "6f6a55", "6f6a55", "a89e7f", "a89e7f"),     # what sits back in the body: a tone under the rest
    "gap":     ("241f2e", "241f2e", "241f2e", "241f2e", "241f2e"),     # between the ribs, the hollow of the pelvis
    "socket":  ("17141f", "17141f", "17141f", "17141f", "17141f"),
    "wood":    ("3a2718", "5d3b2e", "7a5248", "7a5248", "7a5248"),     # the bow's stave: dark old wood (the Skeleton's shield)
    "bowgrip": ("312748", "4b3175", "4b3175", "4b3175", "4b3175"),     # ... wrapped with a strip of the same rag
    "tip":     ("a89e7f", "cbc4b0", "cbc4b0", "cbc4b0", "cbc4b0"),     # ... its tips are bone
    "quiver":  ("3a2718", "5d3b2e", "7a5248", "7a5248", "7a5248"),
    "bracer":  ("5d3b2e", "97602b", "97602b", "97602b", "97602b"),     # tan leather, warmer than the bow's wood: they often lie side by side
    "fletch":  ("667080", "9bd0ff", "9bd0ff", "9bd0ff", "9bd0ff"),     # cold blue feathers: the unit's accent
    "shaft":   ("7a5248", "7a5248", "7a5248", "7a5248", "7a5248"),     # the arrow on the string (stamped: one tone)
    "head":    ("b4bdc9", "b4bdc9", "b4bdc9", "b4bdc9", "b4bdc9"),
    "cloth":   ("312748", "3b2a52", "4b3175", "704698", "704698"),     # the cowl scrap: grave violet, the Necromancer's cloth gone ragged
    "clothin": ("241f2e", "312748", "312748", "312748", "312748"),     # ... its inside
}
STRING = "b4bdc9"
NEW_COLOURS = {"a78bfa", "9bd0ff", "3b2a52"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_LINE = ci("322d25")     # the line where one bone stands in front of another: the base skeleton's own inner dark
C_STRING = ci(STRING)

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("bone",    "bone",    1.0,  0.24, 0.52, 0.92, -1, True),
    ("limb",    "limb",    1.0,  0.18, 0.50, 9.0, -1, False),
    ("spine",   "spine",   0.9,  0.00, 0.55, 9.0, -1, False),
    ("gap",     "gap",     1.25, 9.0, 9.0, 9.0, -1, False),
    ("socket",  "socket",  1.5,  9.0, 9.0, 9.0, -1, False),
    ("wood",    "wood",    1.6, -0.25, 0.45, 9.0, -1, False),
    ("bowgrip", "bowgrip", 1.6, -0.25, 9.0, 9.0, -1, False),
    ("tip",     "tip",     1.6, -0.25, 9.0, 9.0, -1, False),
    ("quiver",  "quiver",  1.2,  0.00, 0.70, 9.0, -1, False),
    ("bracer",  "bracer",  1.3,  0.00, 0.60, 9.0, -1, False),
    ("fletch",  "fletch",  1.5, -0.20, 9.0, 9.0, -1, False),
    ("shaft",   "shaft",   1.5,  9.0, 9.0, 9.0, -1, False),
    ("head",    "head",    1.6,  9.0, 9.0, 9.0, -1, False),
    ("cloth",   "cloth",   1.1,  0.00, 0.45, 0.86, -1, True),
    ("clothin", "clothin", 1.0,  0.10, 9.0, 9.0, -1, False),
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
# every bone is lighter at its top and darker at its foot: how much the height within its own part (0 foot .. 1 top) adds to N.L
REG_GRAD = np.array([0.22 if r[0] == "bone" else 0.0 for r in REGIONS])
REG_EXPO = np.array([0.0 for r in REGIONS])
VIEW_EXPO = {d: 0.0 for _, d in ALL_DIRS}
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
C_SEAM = C_LINE
C_DEEP = C_LINE
DEEP, SEAM_GAP = 9.0, 9.0
PLATE = np.array([False for r in REGIONS])                # (the knight's plate seams and deep tone: unused)
FLAT = np.array([r[0] in ("gap", "socket", "shaft", "head") for r in REGIONS])
C_EYE = ci("a78bfa")      # the cold glint in each socket: the Necromancer's accent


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
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "bow", "quiver", "arrow", "mantle"]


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


# --- proportions: the base skeleton's -- a big round skull on a slight body, about three and a half
# heads tall, the legs bowed. FEW, BOLD bones: every long bone is two to three pixels thick with a knob
# at each end, the ribcage is one solid mass.
Z_HIP, Z_WAIST = 0.385, 0.460
HUNCH = 5.0                               # degrees the ribcage leans forward at rest
NECK = np.array([0.0, 0.004, 0.762])     # the skull's pivot, torso space
SHO = np.array([0.172, 0.000, 0.676])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.074, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.150, 0.140, 0.030        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.192, 0.192                     # thigh, shin
ANKLE = np.array([0.0, 0.022, 0.050])     # the ankle, in the foot's own frame

# ---- the ribcage: one mass, narrow below, broad at the chest; the gaps between the ribs are painted (decals())
RIB_Z0, RIB_Z1 = 0.548, 0.714
RIBS = [(RIB_Z0, 0.066, 0.050, 0.0, -0.004), (0.582, 0.108, 0.082, 0.0, -0.010), (0.632, 0.122, 0.094, 0.0, -0.012),
        (0.682, 0.104, 0.082, 0.0, -0.004), (RIB_Z1, 0.050, 0.048, 0.0, 0.000)]
part("ribs", tube([s + (2.2,) for s in RIBS], seg=28), "bone", group="torso", m="B", caster=False)
part("clav", superellipsoid(0.356, 0.074, 0.050, 0.7, 0.8, U=14, V=8, c=(0.0, -0.004, 0.694)), "bone", group="torso", m="B",
     caster=False)
part("lumbar", tube([(0.400, 0.027, 0.027, 0.0, 0.016), (0.565, 0.027, 0.027, 0.0, 0.016)], seg=10, sub=1), "spine", group="torso",
     m="B", caster=False)
part("neck", tube([(0.700, 0.032, 0.032, 0.0, 0.006), (0.800, 0.030, 0.030, 0.0, 0.006)], seg=10, sub=1), "spine", group="torso",
     m="B", caster=False)
RIB_PITCH, RIB_GAP, RIB_G0, RIB_SLOPE = 0.0753, 0.030, 0.6105, 0.20     # three px a rib and its gap; the first gap's middle; ribs fall to the front

# ---- the pelvis: a bowl, wide at the crest, with a dark hollow in the middle
part("pelvis", tube([(0.345, 0.036, 0.036), (0.372, 0.070, 0.052), (0.412, 0.104, 0.064), (0.440, 0.092, 0.052)], seg=20, sub=2),
     "bone", group="pelvis", m="P", caster=False)

# ---- the skull (origin = the neck pivot): a round cranium, a narrower face under it, a jaw that moves
SK_C, SK_S = np.array([0.0, -0.012, 0.125]), (0.250, 0.236, 0.172)
part("skull", superellipsoid(SK_S[0], SK_S[1], SK_S[2], 0.95, 0.95, U=24, V=14, c=tuple(SK_C)), "bone", group="head", m="H")
MZ_C, MZ_S = np.array([0.0, -0.058, 0.040]), (0.170, 0.150, 0.090)
part("muzzle", superellipsoid(MZ_S[0], MZ_S[1], MZ_S[2], 0.55, 0.70, U=16, V=8, c=tuple(MZ_C)), "bone", group="head", m="H",
     caster=False)
JW_C, JW_S = np.array([0.0, -0.058, -0.012]), (0.124, 0.126, 0.080)
part("jaw", superellipsoid(JW_S[0], JW_S[1], JW_S[2], 0.55, 0.70, U=16, V=8, c=tuple(JW_C)), "bone", group="jaw", m="J",
     caster=False)
SOCK_X, SOCK_HW, SOCK_Z = 0.057, 0.032, (0.084, 0.134)      # the sockets: where, half as wide, from where to where
EYES = [np.array([sx * SOCK_X, SK_C[1] - SK_S[1] / 2 + 0.004, 0.5 * (SOCK_Z[0] + SOCK_Z[1])]) for sx in (-1.0, 1.0)]
MOUTH_Z = -0.026                     # the top of the jaw above this is the dark line of the mouth

# ---- arms (built hanging down -Z from the joint): a knob at the shoulder and the elbow, a clump of a hand
_ua = tube([(0.012, 0.028, 0.028), (0.000, 0.036, 0.036), (-0.030, 0.022, 0.022), (-UA + 0.030, 0.021, 0.021), (-UA, 0.028, 0.028)],
           seg=12)
_fa = tube([(0.012, 0.026, 0.026), (0.000, 0.032, 0.032), (-0.030, 0.021, 0.021), (-FA + 0.024, 0.020, 0.020), (-FA, 0.026, 0.026)],
           seg=12)
_fist = superellipsoid(0.074, 0.080, 0.074, 0.8, 0.8, U=10, V=6, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "limb", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "limb", group=f"arm_{_n}f", caster=False)
    part(f"fist_{_n}", _fist, "limb", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: femur and tibia, a knob at the hip, the knee and the ankle; a long bony foot
_th = tube([(0.012, 0.030, 0.030), (0.000, 0.040, 0.040), (-0.040, 0.024, 0.024), (-TH + 0.034, 0.023, 0.023), (-TH, 0.034, 0.034)],
           seg=12)
_sh = tube([(0.014, 0.030, 0.030), (0.000, 0.038, 0.038), (-0.040, 0.023, 0.023), (-SH + 0.030, 0.022, 0.022), (-SH, 0.030, 0.030)],
           seg=12)
_boot = superellipsoid(0.078, 0.170, 0.050, 0.75, 0.85, U=12, V=6, c=(0.0, -0.036, 0.028))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "limb", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "limb", group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _boot, "limb", group=f"foot_{_n}", caster=False)

# ---- the leather bracer on the bow arm (its LEFT forearm, where the string would slap bare bone)
part("bracer", tube([(-0.034, 0.030, 0.030), (-0.070, 0.032, 0.032), (-0.104, 0.030, 0.030)], seg=12, sub=1), "bracer",
     group="arm_lf", caster=False, m="fa_l")

# ---- the cowl scrap: what is left of a hood, a short ragged collar of grave cloth round the neck and over the
# shoulders, longer behind, torn into teeth; one strip of it hangs down the back on the bow side
MA_TOP = 0.724
MA_DROP, MA_BACK, MA_FRONT, MA_RAG, MA_TEETH = 0.052, 0.020, 0.034, 0.038, 9
MA_R = (0.214, 0.114)
MA_NU, MA_NV = 72, 6


def _ang(a):
    return (math.degrees(a) + 180.0) % 360.0 - 180.0


def mantle_drop(a):
    d = _ang(a)                                   # 0 = in front, +90 = over its left shoulder, 180 = behind
    back = math.exp(-(((180.0 - abs(d)) / 62.0) ** 2))
    front = math.exp(-((d / 34.0) ** 2))
    k = int(((d + 180.0) / 360.0) * MA_TEETH + 0.5)
    tooth = abs((((d + 180.0) / 360.0) * MA_TEETH + 0.5) % 1.0 - 0.5) * 2.0
    rag = MA_RAG * (1.0 - tooth) * (0.4 + 0.6 * hash1(k + 3))
    tail = 0.055 * math.exp(-(((d - 128.0) / 15.0) ** 2))
    return max((MA_DROP + MA_BACK * back) * (1.0 - 0.80 * front) + MA_FRONT * front - rag + tail, 0.02)


def mantle_fn(u, v):
    a = 2 * math.pi * u
    dr = mantle_drop(a)
    z = MA_TOP - dr * v ** 1.25
    s_ = math.sin(min(v, 1.0) * math.pi / 2) ** 0.8 * min(dr / MA_DROP, 1.0) ** 0.7
    rx = 0.042 + (MA_R[0] - 0.042) * s_
    ry = 0.042 + (MA_R[1] - 0.042) * s_
    return (rx * math.sin(a), -ry * math.cos(a) + 0.006, z)


part("mantle", band(mantle_fn, MA_NU, MA_NV), "cloth", "clothin", group="mantle", center=axis_center, m="B", caster=True)

# ---- THE BOW (its own space: origin = the grip, +Z up the stave, the belly towards -Y, the string towards +Y; it lies
# in its YZ plane). A short recurve: the limbs sweep back and the tips flick forward again. The stave is a swept tube
# whose vertices are recomputed every frame (bow_shape): drawn, the limbs bend back and the tips come together.
BOW_L = 0.345                                  # half the bow's length
BOW_PROFILE = [(0.0, 0.0), (0.30, 0.030), (0.60, 0.082), (0.84, 0.112), (1.0, 0.092)]      # (share of the limb, how far BACK of the grip)
BOW_FLEX, BOW_R, BOW_FLATNESS = 0.058, (0.025, 0.016), 0.85
BOW_NS = 21                                    # sections a limb
BOW_SEG = 8
DRAW_LEN = 0.345                               # grip -> the string hand at full draw
ARROW_UP = 0.022                               # the arrow lies on the bow hand: this far above the grip's centre
ARROW_LEN = DRAW_LEN + 0.075
ARROW_HEAD_PX, ARROW_FLETCH_PX = 2.5, (1.0, 4.0)
BOW_T = np.array([-1.0 + i / BOW_NS for i in range(2 * BOW_NS + 1)])      # -1 (lower tip) .. 0 (grip) .. 1 (upper tip)


def _bow_axis(draw=0.0):
    """The stave's centre line -> (n, 3) points, bow space."""
    t = np.abs(BOW_T)
    prof = np.array(BOW_PROFILE, dtype=float)
    back = np.interp(t, prof[:, 0], prof[:, 1])
    back = back + draw * BOW_FLEX * np.clip((t - 0.12) / 0.88, 0.0, 1.0) ** 1.6
    z = np.sign(BOW_T) * BOW_L * t * (1.0 - draw * 0.070 * t)
    return np.stack([np.zeros(len(t)), back, z], 1)


def _bow_radius(t):
    t = abs(t)
    return (BOW_R[0] + (BOW_R[1] - BOW_R[0]) * t ** 0.9) * (1.0 + 0.22 * max(0.0, 1.0 - t / 0.11))


def bow_shape(draw=0.0):
    ax = _bow_axis(draw)
    V_, n = [], len(ax)
    for i in range(n):
        tg = ax[min(i + 1, n - 1)] - ax[max(i - 1, 0)]
        tg = tg / np.linalg.norm(tg)
        nb = np.array([0.0, tg[2], -tg[1]])                 # in the bow's plane, across the stave
        r = _bow_radius(BOW_T[i])
        for k in range(BOW_SEG):
            a = 2 * math.pi * k / BOW_SEG
            V_.append(ax[i] + np.array([1.0, 0, 0]) * (r * BOW_FLATNESS * math.cos(a)) + nb * (r * math.sin(a)))
    V_.append(ax[0])
    V_.append(ax[-1])
    return np.array(V_)


def _bow_faces():
    n = 2 * BOW_NS + 1
    F = []
    for j in range(n - 1):
        for i in range(BOW_SEG):
            a, b = j * BOW_SEG + i, j * BOW_SEG + (i + 1) % BOW_SEG
            F.append((a, b, b + BOW_SEG, a + BOW_SEG))
    c0, c1 = n * BOW_SEG, n * BOW_SEG + 1
    for i in range(BOW_SEG):
        F.append((c0, (i + 1) % BOW_SEG, i))
        F.append((c1, (n - 1) * BOW_SEG + i, (n - 1) * BOW_SEG + (i + 1) % BOW_SEG))
    return F


P_BOW = part("bow", (bow_shape().tolist(), _bow_faces()), "wood", group="bow", m="bow", caster=False,
             center=lambda p: tuple(_bow_axis()[int(np.argmin(np.abs(_bow_axis()[:, 2] - p[2])))]))
BOW_BRACE = float(_bow_axis(0.0)[-2][1])       # how far behind the grip the string stands, undrawn
BOW_NOCKS = (2 * BOW_NS - 1, 1)                # the stave's sections the string is tied to (upper, lower)

# ---- the quiver: on its back, slanted, its mouth above the RIGHT shoulder (-X) where the string hand reaches it.
# It has a matrix of its own ("quiver"): the ribcage's, until it all comes apart.
_qa, _qb = np.array([0.064, 0.126, 0.500]), np.array([-0.186, 0.134, 0.748])
_qd = unitv(_qb - _qa)
_qM = T(_qa) @ R4(aim((0, 0, 1), (0, 1, 0), _qd, (0, 1, 0)))
_ql = float(np.linalg.norm(_qb - _qa))
_qr = 0.046
QUIVER_C = 0.5 * (_qa + _qb)
part("quiver", moved(tube([(0.0, _qr * 0.80, _qr * 0.70), (_ql * 0.5, _qr * 0.95, _qr * 0.80), (_ql, _qr, _qr * 0.86)], seg=12, sub=2),
                     M=_qM[:3, :3], x=_qa[0], y=_qa[1], z=_qa[2]), "quiver", group="quiver", m="quiver", caster=False)
for _i, (_dx, _dy, _dl) in enumerate(((-0.020, 0.010, 0.060), (0.022, 0.000, 0.050), (0.000, -0.018, 0.085))):
    _f = superellipsoid(0.036, 0.032, 0.064, 0.7, 0.7, U=8, V=6, c=(_dx, _dy, _ql + _dl - 0.020))
    part(f"qfletch{_i}", moved(_f, M=_qM[:3, :3], x=_qa[0], y=_qa[1], z=_qa[2]), "fletch", group="quiver", m="quiver", caster=False)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("skull",)
G_BOW, G_ARROW = GROUPS.index("bow"), GROUPS.index("arrow")
G_HEAD, G_JAW = GROUPS.index("head"), GROUPS.index("jaw")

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
BOW_SL = slice(P_BOW["off"], P_BOW["off"] + len(P_BOW["V"]))
BODY_V = np.ones(NV_ALL, dtype=bool)
BODY_V[BOW_SL] = False                         # everything but the bow: what the figure is measured and seated by


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = np.array(TP_NAME)[pidx]
    ax = np.abs(x)
    # the ribcage: dark gaps between three bold ribs; they stop at the breastbone in front and at the spine behind
    rb = names == "ribs"
    zr = z - RIB_SLOPE * y
    ph = np.mod(zr - (RIB_G0 - RIB_GAP / 2), RIB_PITCH)
    gap = rb & (ph < RIB_GAP) & (zr < RIB_G0 + RIB_PITCH + RIB_GAP) & (ax > 0.021)
    reg[gap] = RI["gap"]
    reg[rb & (y < 0) & (z < 0.588) & (ax < (0.588 - z) * 1.2)] = RI["gap"]           # the arch under the breastbone
    reg[rb & (y > 0) & (ax < 0.021)] = RI["spine"]                                  # the spine, down the back
    # the pelvis: its hollow
    reg[(names == "pelvis") & (ax < 0.032) & (z > 0.368) & (z < 0.420)] = RI["gap"]
    # the skull: two sockets, the nose, the line of the mouth
    face = ((names == "skull") | (names == "muzzle")) & (y < -0.030)
    reg[face & (np.abs(ax - SOCK_X) < SOCK_HW) & (z > SOCK_Z[0]) & (z < SOCK_Z[1])] = RI["socket"]
    reg[face & (y < -0.060) & (ax < 0.014) & (z > 0.042) & (z < 0.074)] = RI["socket"]
    reg[(names == "jaw") & (z > MOUTH_Z) & (z < -0.004)] = RI["socket"]
    # the bow: a wrapped grip, bone tips
    bw = names == "bow"
    reg[bw & (np.abs(z) < 0.036)] = RI["bowgrip"]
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




# ------------------------------------------------------------------ the hands --
def _orth(U, F):
    """-> unit U, and F made square to it."""
    U = unitv(U)
    F = np.array(F, dtype=float)
    return U, unitv(F - U * float(F @ U))


def _tilt(U, F, deg):
    """The bow rocked in its own plane: + tips the upper limb towards the belly's side (forward)."""
    a = math.radians(deg)
    return U * math.cos(a) + F * math.sin(a), F * math.cos(a) - U * math.sin(a)


def _slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    if w < 1e-6:
        return a
    return (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


# All channels below are written for ONE arrangement, the Skeleton's own (so that the body, the stance and the gait
# are the Skeleton's to the letter): the STRING hand is the +X hand (where the Skeleton has its sword), the BOW hand the
# -X one (where it has its shield), forward -y. Every view shows the mirror image of that (mirror()): the bow is in its
# LEFT hand and the right hand draws in all eight views. Only the camera turns; nothing is mirrored in the picture.
GRIP = {d: -1 for _, d in ALL_DIRS}
# ONE HOLD, set once in body space and used by all eight views (there is no per-view table):
#   the bow: low in front of the bow hip, upright, its upper limb tipped forward and a little out, the belly turned
#   half out (--carry gx,gy,gz, ux,uy,uz, fx,fy,fz); the string hand: hanging free at its side (--hand x,y,z).
_CA = [float(v) for v in arg("--carry", "-0.262,-0.165,0.470,-0.10,-0.30,0.95,-0.72,-0.69,0.0").split(",")]
BOW_G0 = np.array(_CA[:3])
BOW_U0, BOW_F0 = _orth(_CA[3:6], _CA[6:9])
STR_G0 = np.array([float(v) for v in arg("--hand", "0.272,-0.030,0.408").split(",")])
TORSO_YAW = 8.0                                     # the bow side stands a little forward
HEAD_DOWN = float(arg("--headdown", -10.0))                                     # the skull looks a little down, from under its brow
# the stance: wide and bow-legged, the toes out, the bow-side foot half a step forward (x, y, z, toe-out, pitch)
FEET0 = ((0.152, 0.024, 0.0, 22.0, 0.0), (-0.152, -0.030, 0.0, -22.0, 0.0))
# Like the knight's helm, the skull turns a little into the picture (true space, + is to its left): it looks at whoever is
# looking at it. This is the head only; the hold and the stance are the same in every view.
HEAD_YAW = {0: 0.0, 45: -24.0, 90: -26.0, 135: -12.0, 180: 0.0, 225: 12.0, 270: 26.0, 315: 24.0}
KNEE = (0.90, -0.70, 0.0)                           # where the knees point: out, and forward (times the side)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=TORSO_YAW, pitch=0.0, roll=0.0,                # ribcage, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0, jaw=0.0,       # skull, on top of the spine; the jaw's drop in px
        BG=BOW_G0.copy(), BU=BOW_U0.copy(), BF=BOW_F0.copy(),        # the bow: grip, the stave's direction, the belly's direction
        RG=STR_G0.copy(),                                            # the string hand -- unless `nock` puts it on the string
        draw=0.0, nock=0, arrow=0, pole_r=None, head_lock=0,
        feet=FEET0, heap=0.0, ground=0)


W_BOB = [-1, -1, 0, 0, -1, -1, 0, 0]                  # px: it drops onto each step and heaves up over it
STRIDE, DUTY = 0.170, 0.625
WALK_X, WALK_TOE = 0.136, 16.0


def foot_path(p, x, toe, y0=0.0):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and set down flat."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + STRIDE / 2 - STRIDE * ease(t), 0.064 * math.sin(math.pi * t) ** 0.8, toe, 20.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- THE ATTACK: raise, nock, draw, RELEASE on frame 3, follow through, recover. The feet are planted (FEET0) the
# whole time and the body's centre stays where it is: the reach is the turn of the ribcage and the two arms.
#   0 the carry | 1 the bow comes up, an arrow on the string, half drawn | 2 full draw, the string hand under the jaw
#   3 THE RELEASE (the game's hit frame): no arrow, the string straight, the string hand flicked back, the bow kicks
#   4, 5 the follow-through held, the bow rocking forward | 6 coming down | 7 the carry
# The aim is written in MODEL space (-Y is its facing line, whatever the view): the grip and the arrow lie in the
# plane x = 0, so the arrow is on its facing line exactly, and straight down / up the picture in s / n.
_AM = [float(v) for v in arg("--aim", "0.0,-0.430,0.655,0.342,0.0,0.940").split(",")]
AIM_G = np.array(_AM[:3])
AIM_U, AIM_F = _orth(_AM[3:6], (0.0, -1.0, 0.0))     # the bow canted, its upper limb to the string hand's side
# Body, per frame: (drop px, lean back (model units), ribcage pitch, twist, roll, jaw px). The twist is the whole turn
# of the shoulders (+ = the BOW shoulder comes forward: it stands side-on to the target); the skull stays on the
# target, and keeps the still's own face (pose(): head_lock).
ATK_BODY = {
    1: (0, 0.004, -1.0, 34.0, 0.0, 0),
    2: (-1, 0.010, -4.0, 58.0, 1.0, 0),
    3: (-1, 0.008, -3.0, 60.0, 1.0, 1),
    4: (-1, 0.006, -2.0, 58.0, 0.5, 1),
    5: (0, 0.004, -1.0, 46.0, 0.0, 0),
    6: (0, 0.000, 0.0, 24.0, 0.0, 0),
}
HIP_TWIST = 0.30           # how much of the twist the hips take over the planted feet
# The bow, per frame: (how far from the carry to the aim, the draw 0..1, degrees the bow rocks forward in the hand,
# px the bow hand kicks up). The string hand, per frame: ("nock", 0) = on the string; ("back", (x, y, z)) = let go,
# this far from where it held the string; ("carry", t) = on its way back to its side.
ATK_BOW = {1: (0.80, 0.42, 0.0, 0), 2: (1.00, 1.00, 0.0, 0), 3: (1.00, 0.0, 6.0, 1), 4: (1.00, 0.0, 12.0, 0),
           5: (0.94, 0.0, 10.0, 0), 6: (0.46, 0.0, 4.0, 0)}
ATK_HAND = {1: ("nock", 0), 2: ("nock", 0), 3: ("back", (0.012, 0.075, 0.016)), 4: ("back", (0.020, 0.095, 0.006)),
            5: ("carry", 0.30), 6: ("carry", 0.72)}
POLE_DRAW = np.array([0.50, 0.40, 0.76])             # the string arm's elbow at the draw: high, behind the arrow


# ---- THE WALKING SHOT (walk_attack). The game draws this strip in place of the attack while it shoots and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the hips up it IS the attack, frame for
# frame -- the same channels -- and under it the walk's legs take one whole cycle (the string-side foot lands on 0,
# the other on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the feet, and the row nothing may fall below); the finished picture is then
#     moved down by the bob. So the rays meet the upper body exactly as they do in the attack, and it comes out as
#     the attack's own pixels, one row lower on the frames the walk dips.
#   * One clip serves advancing and backing away (it keeps facing its target either way), so the step is the walk's
#     but shorter and lower, about the middle of its shooting stance, the feet as wide apart as they stand. Nothing is
#     reseated: the figure stands where the attack stands, and the centre stays on the anchor.
#   * The pelvis keeps the attack's turn (no hip swing, no sway): the ribcage stands on it, and it must not move.
WA_STRIDE = float(arg("--wastride", 0.100))
WA_Y = 0.5 * (FEET0[0][1] + FEET0[1][1])
WA_LIFT = 0.052
W_TOP = max(W_BOB)


def wa_foot(p, x, toe, up):
    """foot_path with the walking shot's own stride, about the stance's middle, on a ground `up` px higher."""
    p = p % 1.0
    z0 = px_up(up)
    if p <= DUTY + 1e-9:
        return (x, WA_Y - WA_STRIDE / 2 + WA_STRIDE * p / DUTY, z0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WA_Y + WA_STRIDE / 2 - WA_STRIDE * ease(t), z0 + WA_LIFT * math.sin(math.pi * t) ** 0.8, toe,
            20.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


def walk_under(C, f):
    """An attack frame's channels -> the same with the walk's legs under them."""
    i = int(f) % FRAMES
    up = W_TOP - W_BOB[i]                              # px the body is down on this frame = px the ground is raised as it is cast
    C = dict(C)
    C.update(ground=up, feet=(wa_foot(i / FRAMES, FEET0[0][0], FEET0[0][3], up), wa_foot(i / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], up)))
    return C


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # nothing breathes: it stands and RATTLES, in whole pixels (thin bones crawl if they move by less).
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # the ribcage heaves up a pixel on the spine
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... the skull follows a frame late
        heft = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and so does the string hand
        bow = [0, 0, 0, 0, 1, 1, 1, 0][f]                      # ... the bow settles last
        cock = [0, 0, 0, 0, 1, 1, 0, 0][f]                     # the skull cocks to one side and back: a twitch
        jaw = [0, 0, 0, 0, 0, 1, 0, 1][f]                      # the jaw chatters twice
        C.update(t_up=up, h_up=head - up, h_roll=7.0 * cock, h_yaw=-6.0 * cock, jaw=jaw,
                 RG=STR_G0 + (0.0, 0.0, px_up(heft)), BG=BOW_G0 + (0.0, 0.0, px_up(bow)))
    elif anim == "walk":
        # a loose, jerky gait: the ribcage SNAPS from side to side over each step (held, not eased), the skull lolls a
        # frame behind it, the jaw clacks on each footfall, the free arm swings against its leg, the bow bounces a frame late.
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        rat = [1, 1, 0, -1, -1, -1, 0, 1][f]
        rat1 = [1, 1, 1, 0, -1, -1, -1, 0][f]
        fl = foot_path(f / FRAMES, WALK_X, WALK_TOE)           # the string-side foot lands on 0, the other on 4
        fr = foot_path(f / FRAMES + 0.5, -WALK_X, -WALK_TOE)
        Uw, Fw = _tilt(BOW_U0, BOW_F0, 3.0 * rat1)
        C.update(b=(0.012 * rat, -0.010, px_up(bob)), p_yaw=-6.0 * c, p_roll=-2.0 * rat,
                 yaw=TORSO_YAW + 5.0 * c, pitch=4.0, roll=3.5 * rat,
                 h_yaw=2.0 * c, h_up=lag - bob, h_roll=-6.0 * rat1, jaw=[0, 1, 0, 0, 0, 1, 0, 0][f],
                 RG=STR_G0 + (0.0, 0.050 * c, px_up(lag) + 0.008 * abs(c)),
                 BG=BOW_G0 + (0.0, -0.010 * c, px_up(lag)), BU=Uw, BF=Fw,
                 feet=(fl, fr))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):      # the carry itself (the picture of the still is used for these frames)
            return channels("idle", 0, view_deg)
        bz, back, pitch, tw, roll, jaw = ATK_BODY[i]
        p_yaw, yaw = HIP_TWIST * (tw - TORSO_YAW), TORSO_YAW + (1.0 - HIP_TWIST) * (tw - TORSO_YAW)
        k_, draw, rock, kick = ATK_BOW[i]
        Gm = lerp(BOW_G0, AIM_G, ease(k_)) + (0.0, 0.0, px_up(kick))
        Um, Fm = _orth(_slerp(BOW_U0, AIM_U, ease(k_)), _slerp(BOW_F0, AIM_F, ease(k_)))
        Um, Fm = _tilt(Um, Fm, rock)
        C.update(b=(0.0, back, px_up(bz)), p_yaw=p_yaw, yaw=yaw, pitch=pitch, roll=roll,
                 jaw=jaw, head_lock=1, BG=Gm, BU=Um, BF=Fm)
        how, val = ATK_HAND[i]
        anchor = AIM_G - AIM_F * DRAW_LEN + AIM_U * ARROW_UP                     # where the string hand holds the full draw
        if how == "nock":
            C.update(nock=1, arrow=1, draw=draw, pole_r=POLE_DRAW)
        elif how == "back":
            C.update(RG=anchor + np.array(val), pole_r=POLE_DRAW)
        else:
            C.update(RG=lerp(anchor + np.array(ATK_HAND[4][1]), STR_G0, ease(val)))
    elif anim == "death":
        # struck (1): it rocks back, the jaw drops; the knees go (2) and it comes apart: the bones fall one after another
        # (3, 4) into a heap, the skull last (5); it lies still (6, 7). HEAP has where each bone ends up.
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        on = [0, 1, 1, 1, 1, 1, 1, 1][i]
        C.update(heap=[0, 0, 0.20, 0.48, 0.78, 0.96, 1.0, 1.0][i],
                 b=(0.0, [0, 0.026, 0.018, 0, 0, 0, 0, 0][i], px_up([0, 1, -2, -2, -2, -2, -2, -2][i])),
                 pitch=[0, -13, -6, 0, 0, 0, 0, 0][i], roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -20, -8, 0, 0, 0, 0, 0][i], h_roll=[0, -6, 6, 0, 0, 0, 0, 0][i], jaw=[0, 1, 1, 1, 1, 1, 1, 1][i],
                 RG=STR_G0 + np.array([0.050, 0.040, 0.110]) * on,
                 BG=BOW_G0 + np.array([-0.050, 0.030, 0.070]) * on,
                 BU=unitv(BOW_U0 + np.array([-0.22, 0.12, 0.0]) * on))
    return C


def mirror(C):
    """The same pose with left and right exchanged."""
    D = dict(C)
    mx = lambda v: np.array(v, dtype=float) * (-1, 1, 1)
    D["b"] = tuple(mx(C["b"]))
    for k in ("p_yaw", "p_roll", "yaw", "roll", "h_yaw", "h_roll"):
        D[k] = -C[k]
    for k in ("BG", "BU", "BF", "RG"):
        D[k] = mx(C[k])
    if C["pole_r"] is not None:
        D["pole_r"] = mx(C["pole_r"])
    fl, fr = C["feet"]
    D["feet"] = ((-fr[0], fr[1], fr[2], -fr[3], fr[4]), (-fl[0], fl[1], fl[2], -fl[3], fl[4]))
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

# ---- the heap: where every piece ends up when it has come apart. ONE heap, in the body's own space (+x its left, -y its
# front), seen from eight cameras like everything else. key: (the piece's own middle, where that comes to rest, how it
# lies (3x3), when it lets go and when it has landed (0..1 of the fall), how high it hops on the way)
def _lie(d):
    """A long bone (built hanging down -Z) lying along d."""
    return aim((0, 0, -1), (0, -1, 0), unitv(d), (0, 0, 1))


_HB = lambda L: (0.0, 0.0, -L / 2)
HEAP = {
    "P":      ((0.0, 0.0, 0.395), (0.000, 0.050, 0.052), ypr(20.0, 14.0, 10.0), 0.00, 0.55, 0.0),
    "B":      ((0.0, 0.0, 0.630), (-0.040, 0.105, 0.100), aim((0, 0, 1), (0, -1, 0), unitv((-0.60, 0.75, 0.25)), (0.15, 0.0, 1.0)), 0.10, 0.75, 0.0),
    "H":      ((0.0, -0.020, 0.085), (0.030, -0.040, 0.205), ypr(-22.0, 4.0, 15.0), 0.25, 1.00, 0.03),
    "th_l":   (_HB(TH), (0.215, -0.030, 0.036), _lie((1.00, -0.25, 0.0)), 0.00, 0.60, 0.0),
    "sh_l":   (_HB(SH), (0.200, -0.165, 0.034), _lie((0.70, 0.70, 0.0)), 0.00, 0.62, 0.0),
    "th_r":   (_HB(TH), (-0.205, -0.080, 0.036), _lie((-0.95, -0.30, 0.0)), 0.05, 0.65, 0.0),
    "sh_r":   (_HB(SH), (-0.140, -0.195, 0.034), _lie((-0.90, 0.45, 0.0)), 0.08, 0.70, 0.0),
    "ua_l":   (_HB(UA), (0.175, 0.170, 0.032), _lie((0.75, 0.66, 0.0)), 0.15, 0.80, 0.02),
    "fa_l":   (_HB(FA), (0.020, -0.215, 0.030), _lie((1.00, 0.18, 0.0)), 0.10, 0.80, 0.02),
    "ua_r":   (_HB(UA), (-0.200, 0.095, 0.062), _lie((-0.85, 0.35, 0.35)), 0.20, 0.85, 0.02),
    "fa_r":   (_HB(FA), (-0.020, 0.255, 0.030), _lie((0.20, 1.00, 0.0)), 0.15, 0.85, 0.02),
    "foot_l": ((0.0, -0.036, 0.028), (0.300, -0.150, 0.028), rot("z", 60.0), 0.25, 0.75, 0.0),
    "foot_r": ((0.0, -0.036, 0.028), (-0.290, 0.030, 0.028), rot("z", -150.0), 0.30, 0.80, 0.0),
    # the bow flat on the ground across the front of the heap; the quiver behind, on its right, where the Skeleton's sword lies
    "bow":    ((0.0, 0.0, 0.0), (0.040, -0.300, 0.028), aim((0, 0, 1), (0, -1, 0), unitv((0.97, 0.24, 0.0)), (0.24, -0.97, 0.0)), 0.00, 0.70, 0.06),
    "quiver": (tuple(QUIVER_C), (-0.215, 0.185, 0.048), aim(_qd, (0, 1, 0), unitv((-0.80, 0.60, 0.0)), (0, 0, 1)), 0.12, 0.78, 0.03),
}
HEAP_SLIDE = {}


def heap_blend(M, g):
    """The standing rig's matrices, each piece as far towards its place in the heap as the fall has got (g: 0..1)."""
    out = dict(M)
    for k, (c, pos, R1, t0, t1, hop) in HEAP.items():
        t = min(max((g - t0) / (t1 - t0), 0.0), 1.0)
        if t <= 0.0:
            continue
        c = np.array(c, dtype=float)
        M0 = M[k]
        c0 = xform(M0, c)
        pos = np.array(pos, dtype=float)
        te = ease(t)
        p = np.array([c0[0] + (pos[0] - c0[0]) * te, c0[1] + (pos[1] - c0[1]) * te, c0[2] + (pos[2] - c0[2]) * t * t])
        p[2] += hop * math.sin(math.pi * t) * (1.0 - t)
        q0, q1 = Matrix(M0[:3, :3].tolist()).to_quaternion(), Matrix(np.array(R1).tolist()).to_quaternion()
        Rt = np.array(q0.slerp(q1, te).to_matrix())
        out[k] = T(p) @ R4(Rt) @ T(-c)
    return out


LMAX = UA + FA + FIST - 0.004
BOW_LOW = {}
HEAD_REST = {}


def body_mats(C, view_deg):
    """-> pelvis, ribcage and skull matrices (true space) of a set of mirrored channels."""
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] - C["yaw"] - C["p_yaw"] * 0.5 + HEAD_YAW[view_deg], C["h_pitch"] - HUNCH + HEAD_DOWN, C["h_roll"])))      # the skull looks where it is going, not where the ribs point
    return Pm, B, H


def pose(anim, f, view_deg, _measure=False):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack with the walk's legs laid under it (THE WALKING SHOT)
        C = walk_under(channels("attack", f, view_deg), f)
    else:
        C = channels(anim, f, view_deg)
    C = mirror(C)                # from here on: true space, +X is its LEFT
    ROOT = R4(rot("z", view_deg))
    Pm, B, H = body_mats(C, view_deg)
    if C["head_lock"]:
        # THE SKULL HOLDS ITS FACE through the shot: it is the still's own skull, turned exactly as it is there (its
        # eyes on the target while the ribcage turns side-on under it), and it goes where the neck goes in WHOLE
        # pixels of the picture. So the rays meet it as they do in the still, and sockets, glints, nose and mouth
        # come out as the still's own pixels in every frame of the attack: nothing in the face can flicker.
        if view_deg not in HEAD_REST:
            HEAD_REST[view_deg] = body_mats(mirror(channels("idle", 0, view_deg)), view_deg)[2]
        H0 = HEAD_REST[view_deg]
        dw = ROOT[:3, :3] @ (H[:3, 3] - H0[:3, 3])            # where the neck has gone, as the camera has it
        sx, sy = S_PX * dw[0], S_PX * float(dw @ UPV)          # ... in pixels: to the right, and up
        dw = dw + np.array([1.0, 0.0, 0.0]) * ((round(sx) - sx) / S_PX) + UPV * ((round(sy) - sy) / S_PX)
        H = H0.copy()
        H[:3, 3] = H0[:3, 3] + ROOT[:3, :3].T @ dw
    M = {"B": B, "P": Pm, "H": H, "quiver": B}

    # ---- the bow in the bow hand (its LEFT), the string hand (its RIGHT) on the string or where the pose puts it
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    G = np.array(C["BG"], dtype=float) + (0, 0, LIFT)
    U, F = _orth(C["BU"], C["BF"])
    d = G - sho["l"]                     # the bow comes to the hand: pulled in until the arm reaches
    L = float(np.linalg.norm(d))
    if L > LMAX:
        if L - LMAX > 0.012 and (anim, f, "l") not in REACH_WARN:
            REACH_WARN.append((anim, f, "l"))
            print(f"[skarcher] note: {anim} {f}: the bow was pulled in {L - LMAX:.3f} to reach")
        G = G - d / L * (L - LMAX)
    bowm = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), U, F))
    M["bow"] = bowm
    draw = float(C["draw"])
    hand = {"l": G}
    nock = arrow = None
    if C["nock"]:
        nock = xform(bowm, (0.0, BOW_BRACE + draw * (DRAW_LEN - BOW_BRACE), ARROW_UP))
        hand["r"] = nock - F * 0.014 + U * 0.006
        if C["arrow"]:
            arrow = (nock, nock + F * ARROW_LEN)
    else:
        hand["r"] = np.array(C["RG"], dtype=float) + (0, 0, LIFT)
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        if n_ == "r":                    # the string arm: the elbow out and back; high behind the arrow at the draw
            pole = np.asarray(C["pole_r"], dtype=float) if C["pole_r"] is not None else B[:3, :3] @ np.array([sgn * 0.75, 0.55, -0.35])
        else:                            # the bow arm: the elbow back and down
            pole = B[:3, :3] @ np.array([sgn * 0.30, 1.0, -0.45])
        dh = hand[n_] - sho[n_]
        Lh = float(np.linalg.norm(dh))
        if Lh > LMAX + 0.012 and n_ == "r" and (anim, f, "r") not in REACH_WARN:
            REACH_WARN.append((anim, f, "r"))
            print(f"[skarcher] note: {anim} {f}: the string hand is {Lh - LMAX:.3f} out of reach")
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd)
    # ---- legs
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(Pm, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * KNEE[0], KNEE[1], KNEE[2]))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

    g = C["heap"]
    if g > 0:                # it comes apart: every piece on its own way to the heap
        M = heap_blend(M, g)
    M["J"] = M["H"] @ T((0.0, 0.0, -px_up(C["jaw"])))
    W = np.zeros((NV_ALL, 3))
    bow_now = bow_shape(draw)
    for p in PARTS:
        Vr = xform(M[p["m"]], bow_now if p["name"] == "bow" else p["V"])
        Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if g > 0:                # the heap lies where it fell: it is moved whole on to the ground row, never squashed
        if not _measure:
            if view_deg not in HEAP_SLIDE:      # ... and so that its middle lies under the anchor
                xs_ = pose("death", FRAMES - 1, view_deg, _measure=True)["W"][:, 0]
                HEAP_SLIDE[view_deg] = -0.5 * float(xs_.min() + xs_.max())
            W[:, 0] += HEAP_SLIDE[view_deg] * ease(min(g / 0.8, 1.0))
        lo = float(over.min())
        W[:, 1] -= (lo if lo < 0 else lo * ease(min(g / 0.5, 1.0))) / math.sin(ELEV)
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    if C["ground"]:          # the walking shot: the ground is this many px higher as the frame is cast
        over = over - C["ground"] / S_PX
    if g == 0 and AY > 0:    # (for the log) how far a bow lowered towards the camera would have drawn below the feet
        BOW_LOW[(anim, int(f), view_deg)] = float(over[BOW_SL].min()) * S_PX
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    HB, BB, PB = ROOT @ M["H"], ROOT @ M["B"], ROOT @ M["P"]
    ringc = lambda i_: W[BOW_SL][i_ * BOW_SEG:(i_ + 1) * BOW_SEG].mean(0)      # the string is tied where the stave has come to (heap and all)
    wp = lambda p_: xform(ROOT, p_)
    return dict(anim=anim, view=view_deg, W=W, C=C, HB=HB, BB=BB, PB=PB, M={k: ROOT @ v for k, v in M.items()},
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]), body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]),
                tip_u=ringc(BOW_NOCKS[0]), tip_d=ringc(BOW_NOCKS[1]), nock=wp(nock) if nock is not None else None,
                arrow=(wp(arrow[0]), wp(arrow[1])) if arrow else None)


# ---- the fit: in the se still the top of the helm lands on row TOP_ROW + 1 and the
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


_fit()
print(f"[skarcher] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}; "
      f"hands: {HANDS}")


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
                grp=place(np.maximum(gsel, 0), 0, np.int64), part=place(psel, 0, np.int64))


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



LINE_GAP = 0.045
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Bones that join never draw a line between them: they are too thin to give up pixels.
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
    _gap("torso", f"arm_{_s}u", 0.050)
    _gap("torso", f"arm_{_s}f", 0.035)
_gap("torso", "pelvis", 9.0)
_gap("head", "jaw", 9.0)
_gap("torso", "head", 0.030)
_gap("torso", "jaw", 0.030)
# The bow, the arrow, the cowl and the quiver are dark against bone as they are: they need no line of their own, and
# bones two pixels thick have none to give up. Only cloth and leather against each other, both dark, take one.
for _g in ("bow", "arrow", "mantle", "quiver"):
    GAP[:, _gi(_g)] = 9.0
    GAP[_gi(_g), :] = 9.0
_gap("mantle", "quiver", 0.012, both=False)
_gap("mantle", "head", 0.030, both=False)
_gap("mantle", "jaw", 0.030, both=False)
HEAP_LINES = float(arg("--heaplines", 0.45))
A_CUT, A_HYST, T_HYST = float(arg("--acut", 0.45)), 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
CAST_DROP = float(arg("--castdrop", 0.30))


def line_px(a, b):
    """The pixels of a hard 1 px line between two screen points (x, y floats) -> [(x, y, t)], t = 0 at a .. 1 at b."""
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(math.floor(x1) - math.floor(x0)), abs(math.floor(y1) - math.floor(y0)), 1))
    out, seen = [], set()
    for i in range(n + 1):
        t = i / n
        p = (int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t)))
        if p not in seen:
            seen.add(p)
            out.append((p[0], p[1], t))
    return out


def cam_depth(pw):
    """The depth the ray caster would give a world point (smaller = nearer the camera)."""
    return 6.0 - float(np.asarray(pw) @ VIEW)


def stamp_arrow(B, P):
    """The arrow on the string is too thin for the rays: it is drawn straight into the buffers as hard pixels (a
    1 px shaft, a head, a fletching), wherever it is nearer than what the rays found. The shading and the outline
    then treat it like any other part."""
    B["pin"] = np.zeros((CELL, CELL), dtype=bool)
    if P["arrow"] is None:
        return
    tail, head = P["arrow"]
    a, b = project(tail), project(head)
    da, db = cam_depth(tail), cam_depth(head)
    nrm = unitv(KEY + VIEW)
    L = float(np.linalg.norm(b - a))
    pts = line_px(a, b)
    fl0, fl1 = ARROW_FLETCH_PX
    todo = []
    for x, y, t in pts:
        r_ = RI["head"] if (1.0 - t) * L < ARROW_HEAD_PX + 0.5 else RI["shaft"]
        if fl0 <= t * L <= fl1 and L > 7.0:
            r_ = RI["fletch"]
        todo.append((x, y, da + (db - da) * t, r_))
    if L <= 3.0:                 # end-on to the camera: a head and no shaft
        todo = [(x, y, d_, RI["head"]) for x, y, d_, _ in todo]
    inside = lambda x, y: 3 <= x < CELL - 3 and 3 <= y <= BOT_ROW
    hidden = lambda x, y, d_: B["cov"][y, x] >= 0.3 and B["dep"][y, x] < d_ - 0.012 and B["grp"][y, x] not in (G_BOW, GROUPS.index("hand_l"))
    todo = [q for q in todo if inside(q[0], q[1]) and not hidden(*q[:3])]
    if len(todo) <= 2:           # a pixel or two of it over the skull (n) is a speck, not an arrow
        todo = []
    for x, y, d_, r_ in todo:
        B["cov"][y, x] = 1.0
        B["reg"][y, x] = r_
        B["counts"][y, x] = 0
        B["counts"][y, x, r_] = K * K
        B["nrm"][y, x] = nrm
        B["dep"][y, x] = min(d_, B["dep"][y, x]) - 0.004
        B["shad"][y, x] = 0.0
        B["grp"][y, x] = G_ARROW
        B["pin"][y, x] = True


def bits(m, nb=N8):
    """The connected pieces of a mask -> [[(y, x), ...], ...]."""
    left, out = set(zip(*[a.tolist() for a in np.nonzero(m)])), []
    while left:
        todo, piece = [left.pop()], []
        while todo:
            y, x = todo.pop()
            piece.append((y, x))
            for dy, dx in nb:
                q = (y + dy, x + dx)
                if q in left:
                    left.remove(q)
                    todo.append(q)
        out.append(piece)
    return out


EYE_SEEN = {}      # view -> which of the two sockets' glints the still shows: the same ones show in every clip


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    # The locked skull (pose(): head_lock) is the still's skull moved by whole pixels: it is shaded from its own buffers
    # alone, with no memory of the frame before (that memory is for parts that creep by less than a pixel), so its
    # face is the same picture in every frame of the shot.
    fresh = ((B["grp"] == G_HEAD) | (B["grp"] == G_JAW)) & (cov > 0) if C["head_lock"] else np.zeros(cov.shape, dtype=bool)
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"] & ~fresh, cov >= A_CUT - A_HYST, cov >= A_CUT + (0.0 if C["head_lock"] else A_HYST))
        solid = np.where(fresh, cov >= A_CUT, solid)
        # a pixel keeps the region it showed while that region still holds most of the vote
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep & ~fresh, pr, reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid |= B["pin"]                                  # (the stamped arrow is a 1 px line: it has no neighbours to lose)
    solid &= reg >= 0
    # a pixel or two of the quiver's feathers peeping over the skull is a speck that comes and goes: not drawn. In the
    # heap, a scrap of the quiver's mouth showing over the skull is not drawn either.
    fl_ = solid & (reg == RI["fletch"]) & ~B["pin"]
    for piece in bits(fl_):
        if len(piece) <= 2:
            for q in piece:
                solid[q] = False
    # a pixel or two of the cowl's rag by itself on a bare shoulder is a speck too: it is the bone it lies on
    rag = solid & ((reg == RI["cloth"]) | (reg == RI["clothin"]))
    for piece in bits(rag, N4):
        if len(piece) <= 2:
            near_ = [int(reg[y + dy, x + dx]) for y, x in piece for dy, dx in N8 if solid[y + dy, x + dx] and not rag[y + dy, x + dx]]
            near_ = [n_ for n_ in near_ if n_ in (RI["limb"], RI["bone"])]
            if near_:
                for q in piece:
                    reg[q] = max(sorted(set(near_)), key=near_.count)
    if C.get("heap", 0.0) > 0:
        for piece in bits(solid & ((reg == RI["quiver"]) | fl_)):
            if len(piece) <= 10 and any(fl_[q] for q in piece):
                for q in piece:
                    solid[q] = False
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
        keep = same & (lit > lo - T_HYST) & (lit < hi + T_HYST) & ~fresh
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
    gapk = HEAP_LINES if C.get("heap", 0.0) > 0.6 else 1.0      # in the heap the bones lie close: a smaller step still draws the line between two of them
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold * gapk)
    line &= ~FLAT[r]
    line &= ~((reg == RI["shaft"]) | (reg == RI["head"]) | (reg == RI["fletch"]) | (g == G_BOW))     # too thin to give up pixels
    # ---- seams: where a plate lies on another plate of the same assembly, the under one's edge pixel is dark
    seam = np.zeros(solid.shape, dtype=bool)
    pt_ = B["part"]
    holds = 1.0 if prev is None else np.where(prev["seam"], 0.5, 1.0)
    for dy, dx in N4:
        npt, nd, ns = shifted(pt_, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        seam |= solid & ns & (FAMILY[npt] != FAMILY[pt_]) & (B["dep"] - nd > SEAM_GAP * holds)
    seam &= PLATE[r] & ~grow(line)                     # one dark pixel is a line; two are a smudge
    img[seam] = C_SEAM
    img[line] = C_LINE
    # ---- the cold glint in each socket: one pixel, only where the socket itself shows
    # Which glints show is decided once per view, by the still; a glint whose own pixel has slid off its socket is put on
    # the nearest pixel of it (two at most), so no eye goes out for a frame.
    eyes, seen_ = [], []
    eye_row = int(math.floor(float(np.mean([project(xform(P["HB"], e_))[1] for e_ in EYES]))))      # both on one row
    is_sock = lambda x, y: 0 < x < CELL - 1 and 0 < y < CELL - 1 and solid[y, x] and reg[y, x] == RI["socket"] and not line[y, x]
    known = EYE_SEEN.get(P["view"])
    for ie_, e_ in enumerate(EYES):
        ex_, ey_ = int(math.floor(project(xform(P["HB"], e_))[0])), eye_row
        if known is not None and ie_ in known and not is_sock(ex_, ey_):
            near_ = sorted((abs(dx) + 1.5 * abs(dy), dy, dx) for dy in (-2, -1, 0, 1, 2) for dx in (-2, -1, 0, 1, 2) if is_sock(ex_ + dx, ey_ + dy))
            if near_:
                ex_, ey_ = ex_ + near_[0][2], ey_ + near_[0][1]
        if (known is None or ie_ in known) and is_sock(ex_, ey_) and (ex_, ey_) not in eyes:
            eyes.append((ex_, ey_))
            seen_.append(ie_)
    if len(eyes) == 2 and abs(eyes[0][0] - eyes[1][0]) == 1:      # never two eyes side by side: the farther one is not seen
        eyes = eyes[:1] if P["HB"][0, 1] > 0 else eyes[1:]
    if C.get("heap", 0.0) > 0.4:      # the light goes out of the sockets as it comes apart
        eyes = []
    for ex_, ey_ in eyes:
        img[ey_, ex_] = C_EYE

    # ---- the outline over everything; then the bowstring
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    # the string: a hard 1 px line from nock to nock (through the string hand while it draws), no outline of its own.
    # It is hidden where something nearer stands in front of it; an outline pixel belongs to the part that casts it.
    strm = np.zeros(solid.shape, dtype=bool)
    bowpx = solid & (B["grp"] == G_BOW)
    by_bow = grow(bowpx)                               # edge-on, the string lies along the stave: there it is not drawn at all (no dashes)
    segs = [(P["tip_u"], P["tip_d"])] if P["nock"] is None else [(P["tip_u"], P["nock"]), (P["nock"], P["tip_d"])]
    near_d = np.where(solid, B["dep"], 99.0)
    ring_d = np.minimum.reduce([shifted(near_d, dy, dx, 99.0) for dy, dx in N4])       # the depth of what an outline pixel outlines
    for pa, pb in segs:
        da, db = cam_depth(pa), cam_depth(pb)
        for x_, y_, t_ in line_px(project(pa), project(pb)):
            if not (3 <= x_ < CELL - 3 and 3 <= y_ <= BOT_ROW):
                continue
            d_ = da + (db - da) * t_
            if solid[y_, x_]:
                if B["dep"][y_, x_] < d_ - 0.010 or B["grp"][y_, x_] in (G_BOW, G_ARROW):
                    continue
            elif ringm[y_, x_] and ring_d[y_, x_] < d_ - 0.010:
                continue
            if by_bow[y_, x_]:
                continue
            strm[y_, x_] = True
    if P["anim"] in ("attack", "walk_attack", "death"):      # scraps of string that show for a frame between hand, arm and stave
        for piece in bits(strm):
            if len(piece) <= (2 if C.get("heap", 0.0) > 0 else 1):
                for q in piece:
                    strm[q] = False
    under = img.copy()                                 # (the picture without its string: unflicker_string())
    img[strm] = C_STRING
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], strm[..., None].astype(float)], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, spec=spec, seam=seam, deep=deep,
                     eyes=seen_, strm=strm, under=under), ref


def unflicker_string(sts):
    """In a loop, a lone pixel of string that is in neither neighbouring frame (give or take a pixel) goes. -> the pixels, per frame."""
    n = len(sts)
    drop = [[] for _ in sts]
    for f, st in enumerate(sts):
        by = grow(sts[(f - 1) % n]["strm"], N8) | grow(sts[(f + 1) % n]["strm"], N8)
        for piece in bits(st["strm"]):
            if len(piece) == 1 and not by[piece[0]]:
                drop[f].append(piece[0])
    return drop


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


def seat(deg):
    """Every direction stands on the same ground row AND is the same height: the feet sit at
    different depths from view to view (side by side they draw the figure ~2 px shorter than
    one before the other), so each view gets its own scale (within a few per cent) and its own
    origin row, fitted so that the helm tops out on TOP_ROW and the feet stand on BOT_ROW.
    Sets S_PX, PXZ and AY; returns AY."""
    global AY, S_PX, PXZ
    if deg not in S_VIEW:
        S_PX, AY = S_FIT, -1e5
        PXZ = 1.0 / (S_PX * math.cos(ELEV))
        W = pose("idle", 0, deg)["W"]
        top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
        bot = float((W[BODY_V] @ UPV).min())
        S_VIEW[deg] = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)))
    S_PX = S_VIEW[deg]
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][BODY_V] @ UPV).min())
    return AY


if "--probe" in ARGV:      # where the parts land on screen in each still (rows and columns), for checking a pose by numbers
    for dname, deg in DIRS:
        seat(deg)
        Wp = pose("idle", 0, deg)["W"]
        for p in PARTS:
            sc = project(Wp[p["off"]:p["off"] + len(p["V"])])
            print(f"[probe] {dname:>2} {p['name']:<12} cols {sc[:, 0].min():5.1f}..{sc[:, 0].max():5.1f}  rows {sc[:, 1].min():5.1f}..{sc[:, 1].max():5.1f}")
cells, refs, bodyrows, idle0, helm = {}, {}, {}, {}, {}
seed0 = {}                 # dir -> the shading state the idle's first frame was seeded with (the walking shot starts from it too)
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    AY_VIEW[dname] = seat(deg)
    print(f"[skarcher] {dname}: scale {S_PX:.2f} px/unit ({100 * S_PX / S_FIT - 100:+.1f}% against se)")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"][BODY_V] @ UPV).min()) for f_ in range(FRAMES))
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"[skarcher] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            stamp_arrow(bufs[f][0], P)
        state = None
        sts = {}
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if anim == "idle" and f == 0:
                    seed0[dname] = state
                if anim == "walk_attack":
                    # frames 0 and 7 are the still from the hips up: shaded from the very state the still was shaded from,
                    # so the upper body comes out as the still's own pixels; 1-6 follow on as the attack's do. Then the
                    # picture goes down by the bob (it was cast with the ground raised instead: walk_under).
                    if f in (0, FRAMES - 1):
                        state = seed0.get(dname)
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                    img = shifted(img, int(bufs[f][1]["C"]["ground"]), 0, -1)
                    ref = shifted(ref, int(bufs[f][1]["C"]["ground"]), 0, 0.0)
                elif f == 0 and anim in ("attack", "death") and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # the very picture the idle shows: no pop going in
                elif f == FRAMES - 1 and anim == "attack" and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # ... and none coming out: the attack ends on the still
                elif f == FRAMES - 1 and anim == "death":
                    pass                                          # the last two frames are one picture: he lies still
                else:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                if f == 0 and anim == "idle":
                    idle0[(dname, "idle")] = (img, state, ref)
                    EYE_SEEN[deg] = tuple(state["eyes"])
                sts[f] = state
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                gr_ = bufs[f][0]["grp"]
                rows_ = np.nonzero((state["solid"] & (gr_ != G_BOW) & (gr_ != G_ARROW)).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                hy_, hx_ = np.nonzero(state["solid"] & (gr_ == GROUPS.index("head")))
                helm[(dname, anim, f)] = (int(hy_.min()) - 1, float(hx_.mean())) if len(hy_) else (0, 0.0)
        if loop:
            for f, qs in enumerate(unflicker_string([sts[f_] for f_ in fs])):
                for q in qs:
                    cells[(dname, anim, f)][q] = sts[f]["under"][q]
    print(f"[skarcher] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[skarcher] colours used: {len(used)} (limit 32): {' '.join(used)}")
if not PARTIAL:      # the roster's master palette = the union of every still's colours
    master = set()
    n_st = 0
    for fn_ in sorted(os.listdir(PIX)):
        if fn_.endswith(".png") and not any(fn_.endswith(s_) for s_ in ("_idle.png", "_walk.png", "_attack.png", "_death.png", "_walk_attack.png")):
            im_ = load_rgba(os.path.join(PIX, fn_))
            if im_.shape[:2] == (CELL, CELL):
                n_st += 1
                master |= {"%02x%02x%02x" % tuple(c_) for c_ in np.unique(im_[im_[..., 3] > 0][:, :3], axis=0).tolist()}
    out_ = [c_ for c_ in used if c_ not in master]
    print(f"[skarcher] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[skarcher] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells:
        continue
    cur_ = load_rgba(os.path.join(GAME, f"skeleton_{d_}.png"))
    cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"[skarcher] {d_}: the game's Skeleton rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no bow) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; whole sprite rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        bt_, bb_ = bodyrows[(dname, "idle", 0)]
        print(f"[skarcher] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; body rows {bt_}..{bb_}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
        u_, n_ = np.unique(cells[(d_, "idle", 0)][cells[(d_, "idle", 0)] >= 0], return_counts=True)
        print(f"[skarcher] {d_} still, pixels a colour: " + " ".join(f"{PAL[i]}:{k}" for i, k in sorted(zip(u_.tolist(), n_.tolist()), key=lambda t: -t[1])))
for d_, _deg in DIRS:      # rule 3 and the settled end of the death, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[skarcher] {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
              f"attack 7 vs idle 0 = {df((d_, 'attack', 7), (d_, 'idle', 0))}, death 0 vs idle 0 = {df((d_, 'death', 0), (d_, 'idle', 0))}, "
              f"death 6 vs 7 = {df((d_, 'death', 6), (d_, 'death', 7))}, death 5 vs 6 = {df((d_, 'death', 5), (d_, 'death', 6))}, "
              f"walk 7 vs walk 0 = {df((d_, 'walk', 7), (d_, 'walk', 0))}")
worst = {"attack": (99, None), "death": (99, None), "walk_attack": (99, None)}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim in worst and m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[skarcher] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death", "walk_attack"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[skarcher] {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # how far he drops into the blow: the top of the helm and of the body, row by frame
    if (dname, "attack", 0) in cells:
        print(f"[skarcher] {dname:>2} attack, helm top row / helm centre column by frame: " +
              " ".join(f"{f}:{helm[(dname, 'attack', f)][0]}/{helm[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for dname, deg_ in DIRS:   # the walking shot against the attack: its upper half must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        mid = (bodyrows[(dname, "idle", 0)][0] + BOT_ROW) // 2 if (dname, "idle", 0) in bodyrows else (TOP_ROW + BOT_ROW) // 2
        out_ = []
        for f in range(FRAMES):
            up = W_TOP - W_BOB[f]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            ys, xs = np.nonzero(b_ >= 0)
            out_.append(f"{f}:{int((a_[:mid + up] != b_[:mid + up]).sum())}/{int((a_[mid + up:] != b_[mid + up:]).sum())} B{ys.max()}")
        print(f"[skarcher] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below row {mid} (+bob), "
              f"and the lowest row: " + "  ".join(out_))
_low = sorted((v_, k_) for k_, v_ in BOW_LOW.items() if v_ < -0.3)
if _low:
    print("[skarcher] note: the bow was held up off the ground row (px it would have drawn below it): " +
          "  ".join(f"{k_[0]} {k_[1]} view {k_[2]}: {-v_:.1f}" for v_, k_ in _low[:12]))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"[skarcher] smallest cell margin in the {a_}: {m_} px ({w_})")


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk", "walk_attack") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still_ = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still_, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK and ("se", "idle", 0) in cells and "idle" in ANIMS:      # where does the idle change without cause? (red, over frame 0)
    mark = np.zeros((CELL, CELL), dtype=bool)
    for a in range(FRAMES):
        b = (a + 1) % FRAMES
        d = cells[("se", "idle", a)] != cells[("se", "idle", b)]
        still_ = np.abs(refs[("se", "idle", a)] - refs[("se", "idle", b)]).max(-1) < 0.012
        mark |= d & ~grow(~still_, N8)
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
        if "idle" in done_anims or QUICK:
            save_rgba(os.path.join(OUT, f"{UNIT}_{dn}.png"), fn(to_rgba(cells[(dname, "idle", 0)])))
        for a in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_{dn}_{a}.png"),
                      np.concatenate([fn(to_rgba(cells[(dname, a, f)])) for f in range(FRAMES)], 1))
        if "death" in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dn}.png"), fn(to_rgba(cells[(dname, "death", FRAMES - 1)])))
    for a in done_anims:   # review sheets: frames 0-3 and 4-7, enlarged, on dark (and the ground row marked)
        wide = a in ("attack", "death", "walk_attack")
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[2:78, 0:80] if wide else c[12:78, 12:78])
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}_{half}.png"), np.concatenate([big(c, 4 if wide else 5) for c in sl], 1))

for a in done_anims:       # one sheet an animation: a row a direction, all eight frames, 2x
    rows_ = []
    for dname in [d for d, _ in ALL_DIRS if (d, a, 0) in cells]:
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("se", "s", "n") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[8:78] if a in ("attack", "death", "walk_attack") else c[14:78, 8:72])
        rows_.append(np.concatenate(fr, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 2))

cur = {d: load_rgba(os.path.join(GAME, f"skeleton_{d}.png")) for d in ("se", "ne")}      # (it has no pixel sprite of its own: beside the game's Skeleton)
have = lambda d: (d, "idle", 0) in cells
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
if have("se") and have("ne"):
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    save_rgba(os.path.join(OUT, "compare.png"),
              sheet([cur["se"], new["se"], cur["ne"], new["ne"]], lambda c: c[16:78, 10:74], 4, (BG_SAND, BG_DARK)))
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
if all(have(d) for d in COMPASS):      # the eight stills in compass order, on dark and on sand
    save_rgba(os.path.join(OUT, "eight.png"),
              sheet([to_rgba(cells[(d, "idle", 0)]) for d in COMPASS], lambda c: c[16:78, 8:72], 4, (BG_DARK, BG_SAND)))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):      # the eight corpses
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], lambda c: c[32:78, 2:78], 4, (BG_DARK, BG_SAND)))
if have("se"):
    row = ([load_rgba(os.path.join(GAME, f"{n}_se.png")) for n in LINEUP_L] + [to_rgba(cells[("se", "idle", 0)])]
           + [load_rgba(os.path.join(GAME, f"{n}_se.png")) for n in LINEUP_R])
    save_rgba(os.path.join(OUT, "lineup.png"), sheet(row, lambda c: c[12:78, 8:72], 3, (BG_DARK,)))
    for d in [d for d, _ in DIRS]:
        z = to_rgba(cells[(d, "idle", 0)])[18:76, 10:74]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if all((d, a, 0) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):      # the attack above the walking shot
    rows_ = []
    for d in ("s", "se", "e", "n", "w"):
        for a in ("attack", "walk_attack"):
            rows_.append(np.concatenate([flat(to_rgba(cells[(d, a, f)]), BG_DARK)[8:78] for f in range(FRAMES)], 1))
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"), big(np.concatenate(rows_, 0), 3))

if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    for gif_, anims_ in (("all.gif", "idle,walk,attack,death"), ("walk_attack.gif", "attack,walk_attack")):
        try:
            res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, gif_), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                                  "--anims=" + anims_, "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT],
                                 capture_output=True, text=True, timeout=180)
            print("[skarcher]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print("[skarcher] gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "skeleton_archer.blend"))
    print("[skarcher] wrote", os.path.join(OUT, "skeleton_archer.blend"))
print(f"[skarcher] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
