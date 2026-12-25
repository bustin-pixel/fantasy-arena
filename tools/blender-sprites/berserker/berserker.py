"""Berserker -- the game's pixel berserker (public/sprites/pixel/berserker_*.png) reworked: built
and posed in Blender, drawn as hard pixel art in the language of the pixel roster.

  blender -b --factory-startup -P tools/blender-sprites/berserker/berserker.py

The pipeline is the true orc's (a copy of ../orc/true/orc_true.py, which this file never touches
or runs): the model is posed, ray-cast through the sprite's own pixel grid (Blender's BVH, K x K
rays a pixel) into region / normal / depth buffers, and the picture is DECIDED per pixel -- which
material, which of its tones, outline, overlap line, rim -- straight in palette colours.

The berserker: the same brute as the current sprite -- dark blood-red plate over black, heavy
pauldrons trimmed in steel, a dark steel helm with a pointed visor, two pale horns and a red
glint in the sight, a leather belt with a pale skull for a buckle, a red tabard front and back,
and a long-hafted war axe with a broad steel bit, a back spike and a top spike. Hunched and
wide-stanced.

ONE BODY, EIGHT REAL VIEWS: all eight directions are ray-cast (s se e ne n nw w sw); nothing is
mirrored. The axe is in his RIGHT hand in every view and clip. The carry (CARRIES; 1 is the
chosen one) is ONE pose in body space: the axe held upright at his right side, the fist at hip
height, the butt just off the ground, the head beside his shoulder and helm, the bit pointing the
way he faces -- so s and n see the head edge-on (thin) and the side and diagonal views see its
face (EDGE_ON leaves it turned a few degrees in s and n so a sliver still shows, as the orc's).

The attack (ATT) is a two-handed chop in the plane he faces along: 1 the fist comes up and in
and the left hand reaches for the haft; 2 the top -- the axe lifted back over the right shoulder,
head still UP (tipped back about 35 degrees, never swung round or turned over); 3 THE BLOW, down
the middle in front of him as he drops behind it; 4, 5 held low, braced, the head low in front;
6 he hauls it back upright and the left hand lets go; 7 the carry. The feet never move. BLOW
(per view) is how steeply the blow ends: a view sees the same chop, but the cell is 80 px and
the axe is long, so facing the camera it ends flatter (the cell's bottom is the limit) and side
on steeper (its side is).

Death: he drops to his knees, pitches forward on to his face and lies across the picture (TURN:
he twists as he goes down, so that no view sees him end-on); the axe falls beside him on his
right.

Model axes: X = side (+X is his LEFT), -Y = front, Z = up. The pose channels are written for the
axe hand on +X and then mirrored whole (GRIP is -1 in every view), so in channels() "+X" is his
RIGHT.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, feet on row 72 (anchor
(40, 72)), no ground shadow; berserker_<dir>.png, berserker_<dir>_{idle,walk,attack,death}.png
(8 frames), berserker_corpse_<dir>.png for all eight dirs. Plus compare.png (current / new, se
and ne), eight.png, lineup.png (beside the reworked warrior, knight, orc and ogre), corpses.png,
all.gif and review sheets in out/_views.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --carry 1        which carry to build         --cg "gx,gy,gz,ax,ay"  try another carry
  --blow "0:8;45:20"   try another BLOW          --walky as the orc's
  --no-cast        no cast shadows              --out <dir>   --elev 30   --dbg   --no-gif
  --size 1.13      the whole figure's size against the first fit (SIZE; 1.0 = the size he was first shipped at)
(--dirs, --anims and --quick skip the roster-palette report and the gifs.)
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
LINEUP = [os.path.join(PIX, "blender", f"{n_}_se.png") for n_ in ("warrior", "knight", "orc", "ogre")]   # read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "berserker"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 33, 72  # the current berserker's helm top (its horn tips are on 31) and feet in the se still (outline rows)
SIZE = float(arg("--size", 1.13))   # THE SIZE: the whole figure against the first fit (1.0 = helm top on TOP_ROW + 1 in the se still), feet kept on BOT_ROW
AXE_ROW = 77              # the axe alone may dip under his feet in a blow, never past this row (78 is its outline, 79 stays empty)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}                # TRUE LEFT: sw / w / nw are rendered, not mirrored (they were mirrors of se / e / ne)
LEFT = (225, 270, 315)     # the views in which he faces the picture's left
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
OUTLINE = "2b1210"       # the roster's rule: the darkest shade of the unit's own hue (the current berserker's own outline)
RAMPS = {  # shadow, base, light, highlight
    "plate":  ("3a1114", "5e1a1c", "7f1d1d", "a35357"),     # 7f1d1d = units.ts body; 3a1114 and 5e1a1c its shadows (NEW)
    "cloth":  ("3a1114", "4d1518", "6a2c2c", "6a2c2c"),     # the tabard: the current sprite's own red, a tone under the plate
    "stripe": ("5e1a1c", "7f1d1d", "a35357", "a35357"),     # the pale line down the tabard and the breastplate
    "mail":   ("0d0b12", "17141f", "241f2e", "2a2636"),     # the black under the plate
    "steel":  ("332c3f", "4a4f5c", "667080", "8d97a6"),     # helm, trims, knees
    "visor":  ("4a4f5c", "4a4f5c", "667080", "8d97a6"),     # the face of the helm: never so dark that the sight is lost in it
    "blade":  ("4a4f5c", "667080", "8d97a6", "b4bdc9"),
    "edge":   ("8d97a6", "b4bdc9", "dde3ec", "dde3ec"),
    "horn":   ("a89e7f", "d1c2a6", "ded4b4", "ded4b4"),
    "strap":  ("3a2718", "5b3f26", "7d5a36", "7d5a36"),
    "leather": ("17141f", "3a2718", "5b3f26", "5b3f26"),
    "wood":   ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "sole":   ("17141f", "241f2e", "241f2e", "241f2e"),
    "sight":  ("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
    "inside": ("17141f", "17141f", "17141f", "17141f"),
    "seam":   ("3a1114", "3a1114", "5e1a1c", "5e1a1c"),     # the line between two lames of plate
}
FX = {"dark": "be3735", "mid": "ef4444", "core": "dde3ec"}       # ef4444 = units.ts accent (NEW)
NEW_COLOURS = {"3a1114", "5e1a1c", "4d1518", "7f1d1d", "ef4444", "be3735"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_EYE_HOT, C_SOCKET = ci("be3735"), ci("ef4444"), ci("0d0b12")
C_BONE = [ci(c) for c in ("a89e7f", "d1c2a6", "ded4b4")]

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("plate",   "plate",  1.0,  0.05, 0.66, 0.965, 2, True),
    ("cloth",   "cloth",  1.0, -0.05, 0.62, 9.0, -1, True),
    ("stripe",  "stripe", 1.6, -0.05, 0.62, 9.0, -1, True),
    ("mail",    "mail",   0.9,  0.00, 0.60, 9.0, -1, False),
    ("steel",   "steel",  1.2,  0.18, 0.66, 0.93, 3, False),
    ("visor",   "visor",  1.2,  0.18, 0.55, 0.93, -1, False),
    ("blade",   "blade",  1.3,  0.00, 0.45, 0.88, -1, False),
    ("edge",    "edge",   1.5, -0.30, 0.50, 9.0, -1, False),
    ("horn",    "horn",   2.0, -0.05, 0.50, 9.0, -1, False),
    ("strap",   "strap",  1.3,  0.00, 0.62, 9.0, -1, False),
    ("leather", "leather", 1.1, -0.05, 0.55, 9.0, -1, False),
    ("wood",    "wood",   1.5,  0.00, 0.60, 9.0, -1, False),
    ("sole",    "sole",   1.0,  0.0, 9.0, 9.0, -1, False),
    ("sight",   "sight",  1.5, 0, 9, 9, -1, False),
    ("inside",  "inside", 0.8, 0, 9, 9, -1, False),
    ("seam",    "seam",   1.25, 0.05, 0.80, 9.0, -1, True),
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
FLAT = np.array([r[1] in ("sight", "inside") for r in REGIONS])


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
GROUPS = ["", "pelvis", "torso", "head", "horn", "pauld_r", "pauld_l", "cloth",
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


# --- proportions: the roster's build (about three heads tall), pushed towards the brute of the
# current sprite: a barrel of a cuirass hunched over short bent legs set wide, pauldrons that
# make him three quarters as broad as he is tall, a small helmed head sunk between them.
Z_HIP, Z_WAIST = 0.33, 0.40
HUNCH = 9.0                               # degrees the torso leans forward at rest
NECK = np.array([0.0, -0.030, 0.756])     # the head's pivot, torso space
SHO = np.array([0.222, -0.005, 0.648])    # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.104, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.080                              # everything above the legs stands this much higher than it was first drawn
UA, FA, FIST = 0.180, 0.165, 0.035        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.185, 0.185                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.075])     # the ankle, in the foot's own frame

# ---- the cuirass: a barrel, widest at the chest
TORSO = [(0.35, 0.132, 0.116, 0.0, 0.000), (0.43, 0.138, 0.124, 0.0, -0.004), (0.52, 0.192, 0.160, 0.0, -0.016),
         (0.605, 0.212, 0.168, 0.0, -0.010), (0.675, 0.190, 0.152, 0.0, 0.008), (0.735, 0.112, 0.100, 0.0, 0.012)]
_TZ = [s[0] for s in TORSO]
part("cuirass", tube([s + (2.3,) for s in TORSO], seg=32), "plate", group="torso", m="B")
part("hump", superellipsoid(0.28, 0.15, 0.12, c=(0.0, 0.060, 0.660)), "plate", group="torso", m="B")
part("gorget", tube([(0.700, 0.120, 0.112), (0.735, 0.104, 0.100), (0.768, 0.110, 0.106)], seg=20, sub=2), "mail", group="torso",
     m="B", caster=False)

# ---- pauldrons: a heavy shell on each shoulder, its lip trimmed in steel
PA_L = SHO + (0.024, 0.0, 0.040)
PA_R = PA_L * (-1, 1, 1)
PA_S = (0.232, 0.250, 0.176)
for _n, _c in (("l", PA_L), ("r", PA_R)):
    part(f"pauldron_{_n}", superellipsoid(PA_S[0], PA_S[1], PA_S[2], 0.72, 0.80, U=18, V=12, c=tuple(_c)), "plate",
         group=f"pauld_{_n}", m="B")

# ---- hips: black under a leather belt, a tasset on each hip, a tabard hung front and back
part("hips", superellipsoid(0.31, 0.24, 0.17, c=(0.0, 0.010, 0.335)), "mail", group="pelvis", m="P")
part("belt", tube([(0.382, 0.182, 0.158), (0.408, 0.192, 0.166), (0.434, 0.182, 0.158)], seg=28, sub=1,
                  caps=(False, False)), "strap", group="pelvis", center=axis_center, m="P")
for _sx, _n in ((1.0, "l"), (-1.0, "r")):
    part(f"tasset_{_n}", superellipsoid(0.095, 0.190, 0.130, 0.70, 0.80, U=14, V=8, c=(_sx * 0.168, 0.005, 0.330)), "plate",
         group="pelvis", m="P", caster=False)
KI_NU, KI_NV = 72, 8
KI_TOP = 0.400


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    front = max(0.0, 1.0 - (abs(d) / 36.0) ** 4)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 38.0) ** 4)
    return 0.330 - 0.175 * front - 0.125 * back + 0.008 * hash1(int((d + 180) / 12))


def kilt_fn(u, v):
    a = 2 * math.pi * u
    z = KI_TOP - (KI_TOP - hem_z(a)) * v
    rx = 0.172 + 0.026 * v ** 0.8
    ry = 0.152 + 0.054 * v ** 0.8
    fold = 1.0 + 0.030 * v * math.cos(6 * a + 0.6)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


P_KILT = part("kilt", band(kilt_fn, KI_NU, KI_NV), "cloth", "inside", group="cloth", center=axis_center, m="P")
KI_A = np.array([2 * math.pi * (i / KI_NU) for _ in range(KI_NV + 1) for i in range(KI_NU)])
KI_V = np.array([j / KI_NV for j in range(KI_NV + 1) for _ in range(KI_NU)])

# ---- the helm (origin = the neck pivot): a low steel dome, a visor that comes to a point, a dark sight; two horns
HELM_C = np.array([0.0, -0.030, 0.088])
part("helm", superellipsoid(0.232, 0.240, 0.210, 0.85, 0.90, U=24, V=14, c=tuple(HELM_C)), "steel", group="head", m="H")
part("visor", superellipsoid(0.150, 0.110, 0.160, 0.55, 0.60, U=16, V=8, c=(0.0, -0.122, 0.036)), "visor", group="head", m="H",
     caster=False)
SIGHT_Z = (0.050, 0.080)
for _s, _n in ((1, "l"), (-1, "r")):
    part(f"horn_{_n}", sweep(catmull([(_s * 0.080, -0.022, 0.092), (_s * 0.150, -0.026, 0.108), (_s * 0.190, -0.030, 0.165),
                                      (_s * 0.186, -0.030, 0.232), (_s * 0.156, -0.026, 0.280)], 3),
                             lambda t: 0.038 * (1 - t) ** 0.8 + 0.008, seg=8), "horn", group="horn", m="H", caster=False)
EYE_L, EYE_R = np.array([0.040, -0.172, 0.066]), np.array([-0.040, -0.172, 0.066])

# ---- arms (built hanging down -Z from the joint): plate over black, a steel couter, a leather fist
_ua = tube([(0.040, 0.042, 0.042), (0.0, 0.082, 0.084), (-0.070, 0.078, 0.081), (-0.130, 0.066, 0.069), (-UA, 0.056, 0.059)],
           seg=16)
_fa = tube([(0.020, 0.052, 0.054), (-0.035, 0.068, 0.071), (-0.090, 0.070, 0.073), (-0.140, 0.060, 0.063), (-FA, 0.052, 0.054)],
           seg=16)
_couter = superellipsoid(0.112, 0.118, 0.088, 0.8, 0.8, U=12, V=8, c=(0.0, 0.012, 0.0))
_fist = superellipsoid(0.112, 0.118, 0.112, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "mail", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "plate", group=f"arm_{_n}f", caster=False)
    part(f"couter_{_n}", _couter, "steel", group=f"arm_{_n}f", caster=False, m=f"fa_{_n}")
    part(f"fist_{_n}", _fist, "leather", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: cuisse, a steel poleyn, greave, a heavy leather boot
_th = tube([(0.030, 0.066, 0.068), (0.0, 0.090, 0.094), (-0.080, 0.084, 0.088), (-TH, 0.066, 0.068)], seg=16)
_sh = tube([(0.025, 0.058, 0.060), (-0.030, 0.076, 0.080), (-0.100, 0.068, 0.072), (-SH, 0.060, 0.062)], seg=16)
_poleyn = superellipsoid(0.112, 0.108, 0.094, 0.8, 0.8, U=12, V=8, c=(0.0, -0.040, 0.004))
_boot = superellipsoid(0.134, 0.228, 0.094, 0.75, 0.85, U=12, V=6, c=(0.0, -0.035, 0.047))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "plate", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "plate", group=f"shin_{_n}", caster=False)
    part(f"poleyn_{_n}", _poleyn, "steel", group=f"shin_{_n}", caster=False, m=f"sh_{_n}")
    part(f"foot_{_n}", _boot, "leather", group=f"foot_{_n}", caster=False)

# ---- the war axe (origin = the carrying hand's grip, +Z up the haft, the bit towards -Y)
HAFT_BUTT, HAFT_TOP, HEAD_Z = (float(v) for v in arg("--axe", "-0.240,0.520,0.400").split(","))
BIT_R = 0.236                                  # how far the cutting edge stands from the haft


def _bp(y, z):
    return (y, HEAD_Z + z)


_BIT = [_bp(*p) for p in [(-0.022, 0.070), (-0.085, 0.092), (-0.160, 0.150), (-0.200, 0.168),      # the top, out to the upper horn
                          (-0.224, 0.100), (-BIT_R, 0.030), (-BIT_R, -0.040), (-0.224, -0.110),    # the edge
                          (-0.198, -0.178),                                                        # the beard
                          (-0.160, -0.150), (-0.085, -0.085), (-0.022, -0.060)]]                   # its underside
_BC = np.array(_bp(-0.130, 0.0))
_BIT_IN = [tuple(np.array(p) + unitv(_BC - np.array(p)) * (0.034 if 3 <= i <= 8 else 0.0)) for i, p in enumerate(_BIT)]
EDGE_PT = np.array([0.0, -BIT_R, HEAD_Z])                   # the middle of the cutting edge: where the blow lands
part("haft", sweep([(0.0, 0.0, HAFT_BUTT), (0.0, 0.0, -0.06), (0.0, 0.0, 0.14), (0.0, 0.0, 0.34), (0.0, 0.0, HAFT_TOP)],
                   0.0225, seg=8), "wood", group="axe", caster=False, m="axe")
part("butt", sweep([(0.0, 0.0, HAFT_BUTT + 0.01), (0.0, 0.0, HAFT_BUTT - 0.045)], lambda t: 0.032 * (1 - t) + 0.012, seg=6),
     "steel", group="axe", caster=False, m="axe")
part("eye", superellipsoid(0.060, 0.066, 0.190, 0.4, 0.5, U=10, V=6, c=(0.0, 0.0, HEAD_Z + 0.004)), "steel", group="axe",
     caster=False, m="axe")
part("topspike", sweep([(0.0, 0.0, HAFT_TOP - 0.02), (0.0, 0.0, HAFT_TOP + 0.075)], lambda t: 0.024 * (1 - t) + 0.004, seg=6),
     "blade", group="axe", caster=False, m="axe")
part("bit_edge", plate(_BIT, 0.026, _BC), "edge", group="axe", smooth=False, caster=False, m="axe")
part("bit", plate(_BIT_IN, 0.042, _BC), "blade", group="axe", smooth=False, caster=False, m="axe")
part("backspike", plate([_bp(0.022, 0.058), _bp(0.100, 0.092), _bp(0.150, 0.030), _bp(0.150, -0.030), _bp(0.100, -0.092),
                         _bp(0.022, -0.058)], 0.034, _bp(0.070, 0.0)), "blade",
     group="axe", smooth=False, caster=False, m="axe")
PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("helm",)
BODY_GROUPS = np.array([g != "axe" for g in GROUPS])
LEG_GROUPS = ("shin_r", "foot_r", "shin_l", "foot_l")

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
BODYV = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] != "axe") for p in PARTS])    # every vertex but the axe's
TP_NAME = [p["name"] for p in PARTS]


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    ax = np.abs(x)
    names = np.array(TP_NAME)[pidx]
    plate_ = reg == RI["plate"]
    # the breastplate and the backplate: a pale ridge down the middle
    cu = plate_ & ((names == "cuirass") | (names == "hump"))
    reg[cu & (ax < 0.015) & (np.abs(y) > 0.04) & (z > 0.490) & (z < 0.665)] = RI["stripe"]
    reg[cu & (z > 0.440) & (z < 0.468)] = RI["mail"]                                  # the black between breastplate and belt
    reg[cu & (reg == RI["plate"]) & (np.abs(z - 0.545) < 0.0065)] = RI["seam"]          # the breastplate's lower lame
    # the pauldrons: a steel lip round the lower edge, black under it
    for n_, c_ in (("l", PA_L), ("r", PA_R)):
        pa = names == f"pauldron_{n_}"
        dz = z - c_[2]
        reg[pa & (dz < 0.036) & (dz > -0.012)] = RI["steel"]
        reg[pa & (dz <= -0.012)] = RI["mail"]
        reg[plate_ & (names == f"ua_{n_}") & (z < -UA + 0.040)] = RI["mail"]          # black in the crook of the elbow
        reg[plate_ & (names == f"fa_{n_}") & (z < -FA + 0.034)] = RI["steel"]         # a steel cuff at the wrist
        reg[plate_ & (names == f"th_{n_}") & (z > -0.040)] = RI["mail"]               # black between the tasset and the cuisse
        foot = names == f"foot_{n_}"
        reg[foot & (z < 0.020)] = RI["sole"]
        reg[foot & (np.abs(y + 0.045) < 0.016) & (z > 0.020)] = RI["strap"]
        ta = names == f"tasset_{n_}"
        reg[ta & (z < 0.288)] = RI["steel"]                                           # the tasset's lower lip
    # the helm: a dark sight across the visor, a breath slot down from its middle
    hd = (names == "helm") | (names == "visor")
    reg[hd & (y < -0.085) & (z > SIGHT_Z[0]) & (z < SIGHT_Z[1]) & (ax < 0.070)] = RI["sight"]
    reg[hd & (y < -0.120) & (z > -0.030) & (z <= SIGHT_Z[0]) & (ax < 0.011)] = RI["sight"]
    # the tabard: a pale line down the middle, front and back
    ki = (names == "kilt") & (reg == RI["cloth"])
    reg[ki & (ax < 0.020)] = RI["stripe"]
    # the haft: wraps where the hands close
    haft = names == "haft"
    reg[haft & (((z > -0.170) & (z < -0.130)) | ((z > 0.030) & (z < 0.070)) | ((z > 0.250) & (z < 0.285)))] = RI["strap"]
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


# The axe is in his RIGHT hand in every view: the channels are written with the axe hand on +X and
# mirrored whole.
GRIP = {d: -1 for _, d in ALL_DIRS}
# death: he pitches forward, and twists as he goes down (degrees about the vertical, + = to his left) so
# that he comes to lie ACROSS the picture in every view, never end-on to the camera
TURN = {0: 62.0, 45: 28.0, 90: 0.0, 135: -28.0, 180: -62.0, 225: 28.0, 270: 0.0, 315: -28.0}
if arg("--turn"):
    for it_ in arg("--turn").split(";"):
        TURN[int(it_.split(":")[0])] = float(it_.split(":")[1])
# from behind the head must still clear the shoulders
HUNCH_V = {0: HUNCH, 45: HUNCH, 90: HUNCH, 135: 4.0, 180: 4.0, 225: 4.0, 270: HUNCH, 315: HUNCH}
# the head turns a little into the picture (towards the camera: to his right in the east views, to his left in the west)
HEAD_YAW = {0: 0.0, 45: -20.0, 90: -14.0, 135: -12.0, 180: 0.0, 225: 12.0, 270: 14.0, 315: 20.0}
# ---- THE CARRY. Channel space is written for the hand that holds the axe on +X and is then
# mirrored whole (GRIP is -1 everywhere), so below "+X" is his RIGHT. One 3D pose, the
# same in every view; only the camera turns.
#   G  the carrying fist            A  the haft's direction (butt -> head)
#   gs where on the haft the fist closes (axe-local z; 0 = the grip the axe was built with)
#   E  the bit: "fwd" = the way he faces, or a direction
#   off 1 = the left hand is on the haft too, s2 along the haft from the right fist
CARRIES = {
    # CHOSEN (the owner's correction: it was held 0.12 further out and leant 21 degrees back, which read as held away
    # and behind). Close at his right side: the fist between hip and waist just outside the thigh, the elbow by his
    # ribs, the haft all but upright (4 degrees, the head tipping outward: it has to clear the pauldron), the butt by
    # his right foot, the head beside the helm. Nothing of it is behind his back.
    1: dict(name="upright at his side", G=(0.325, -0.070, 0.345), A=(0.070, -0.020, 1.0), gs=0.0, E="fwd", off=0.0, s2=-0.085,
            off_at=(-0.320, -0.080, 0.330)),
    2: dict(name="forearm raised", G=(0.370, -0.170, 0.540), A=(0.050, 0.020, 1.0), gs=0.0, E="fwd", off=0.0, s2=-0.085,
            off_at=(-0.320, -0.080, 0.330)),
}
if arg("--cg"):      # try another carry: "gx,gy,gz,ax,ay"
    _v = [float(x_) for x_ in arg("--cg").split(",")]
    CARRIES[1].update(G=tuple(_v[:3]), A=(_v[3], _v[4], 1.0))
CARRY = int(arg("--carry", 1))
G0 = A0 = OFF0 = None
S2 = GS = OFF_ON = 0.0
E0 = "fwd"


def set_carry(n):
    global CARRY, G0, A0, S2, GS, OFF_ON, OFF0, E0
    c = CARRIES[n]
    CARRY = n
    G0, A0 = np.array(c["G"], dtype=float), unitv(c["A"])
    S2, GS, OFF_ON = c["s2"], c["gs"], c["off"]
    OFF0 = np.array(c["off_at"], dtype=float)
    E0 = c["E"]


set_carry(CARRY)
BASE_YAW = 6.0                                       # (mirrored: he is turned 6 degrees to his own right)
# x, y, z, toe-out, pitch (axe side, other side): after the mirror the LEFT foot stands forward, as a right-hander's does
FEET0 = ((0.155, 0.015, 0.0, 20.0, 0.0), (-0.155, -0.075, 0.0, -20.0, 0.0))
FREE_R, FREE_L = np.array([-0.330, -0.060, 0.330]), np.array([0.330, -0.060, 0.330])


def carry_E(A, view_deg, grip):
    """The bit's direction for the carried axe. It is the same in the model in every view, save
    that in the two views along his own facing (EDGE_ON) it is turned a few degrees so that a
    sliver of the flat still shows."""
    A_ = unitv(A)
    e = np.array([0.0, -1.0, 0.0]) if isinstance(E0, str) else np.array(E0, dtype=float)
    e = unitv(e - A_ * float(e @ A_))
    if view_deg in EDGE_ON:
        out = np.cross(A_, e)
        if out @ right_dir(view_deg, grip) < 0:
            out = -out
        a_ = math.radians(EDGE_ON[view_deg])
        e = e * math.cos(a_) + out * math.sin(a_)
    return e


# In the two views along his own facing (s, n) the carried axe's bit points the way he faces: the
# head is then seen edge-on, thin, as a real axe would be. The value is how many degrees it is
# left turned towards the picture's right, so that a sliver of the flat still shows and the head
# keeps a little body (the approved orc's own figure).
EDGE_ON = {0: 8.0, 180: 8.0}


def cam_dir(view_deg, grip):
    """Towards the camera, in the space the channels are written in (model space, before the mirror)."""
    return (rot("z", -view_deg) @ VIEW) * (grip, 1, 1)


def right_dir(view_deg, grip):
    """The picture's right, in the same space."""
    return (rot("z", -view_deg) @ np.array([1.0, 0.0, 0.0])) * (grip, 1, 1)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=BASE_YAW, pitch=0.0, roll=0.0,                 # torso, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head, on top of the torso
        G=G0.copy(), A=A0.copy(), E=None, main=1, gs=GS,             # axe: grip, haft direction, bit direction
        off=OFF_ON, off_at=OFF0.copy(), s2=S2,                       # the other hand: 0 hangs at off_at, 1 on the haft
        feet=FEET0, sway=(0.0, 0.0), flut=(0.004, 0.0), flap=0.0,    # tabard
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, kneel=0.0, turn=0.0, ride=0.0, yaw0=BASE_YAW,
        knee_down=0.0, flash=0, blink=0, trail=0, hot=0, low=0)


W_BOB = [-2, -1, 0, -1, -2, -1, 0, -1]                # px: he drops onto each step and heaves up over it
STRIDE, DUTY = 0.250, 0.625


WALK_Y = {0: 0.0, 45: 0.02, 90: 0.0, 135: -0.04, 180: 0.0, 225: -0.04, 270: 0.0, 315: 0.02}
if arg("--walky"):
    for it_ in arg("--walky").split(";"):
        WALK_Y[int(it_.split(":")[0])] = float(it_.split(":")[1])     # the cycle stands a little back or forward per view, to land near where the still stands


def foot_path(p, x, toe, y0=0.0):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up high and stamped down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + STRIDE / 2 - STRIDE * ease(t), 0.085 * math.sin(math.pi * t) ** 0.8, toe, 22.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


def swing(phi, lean=0.0):
    """The axe turned phi degrees about his side-to-side axis from upright (+ = forward and down), in the
    plane he faces along, leant `lean` towards his right -> A (the haft, butt -> head), E (the bit)."""
    p_ = math.radians(phi)
    return unitv((lean, -math.sin(p_), math.cos(p_))), np.array([0.0, -math.cos(p_), -math.sin(p_)])


# ---- the chop, frame by frame (channel space: the axe hand on +X; the whole is then mirrored).
# phi: the axe's angle from upright in the plane he faces along (negative = tipped back over the shoulder;
# "blow" = 90 + this view's BLOW). The right fist stays the upper hand; the left closes just under it.
# BLOW: how many degrees under the level the blow ends, per view. It is one chop; but the axe is long and
# the cell is 80 px: side on, its side is the limit, so the blow ends steep, the head by the ground close
# in front of him; facing the camera its bottom is (there are six rows under his feet), so it ends level.
BLOW = {0: -8.0, 45: 14.0, 90: 45.0, 135: 30.0, 180: 0.0, 225: 30.0, 270: 45.0, 315: 14.0}
if arg("--blow"):
    for it_ in arg("--blow").split(";"):
        BLOW[int(it_.split(":")[0])] = float(it_.split(":")[1])
ATT = [
    None,
    # 1 the lift begins: the fist comes up and in, the axe tips back a little, the left hand reaches across
    dict(bz=-1, by=0.010, pitch=-3, yaw=8, roll=2, h_pitch=0, h_yaw=-3, G=(0.320, -0.090, 0.620), phi=-27, lean=0.12,
         off=0.45, gs=-0.02, lift=0.0),
    # 2 the top: up on his legs, leaning back and twisted away; both fists by his right ear, the axe tipped
    # back over the right shoulder, its head still up
    dict(bz=1, by=0.025, pitch=-9, yaw=13, roll=2, h_pitch=-5, h_yaw=-6, G=(0.115, -0.115, 0.800), phi=-38, lean=0.18,
         off=1.0, gs=-0.06, lift=0.0, hot=1),
    # 3 THE BLOW: down the middle in front of him; he drops behind it, knees bent, back rounded
    dict(bz=-2, by=-0.020, pitch=17, yaw=-6, roll=-1, h_pitch=2, h_yaw=3, G=(0.070, -0.290, 0.540), phi="blow", lean=0.03,
         off=1.0, gs=-0.08, lift=0.0, flash=1, hot=1, trail=1),
    # 4 held: braced low behind it, the head of the axe low in front
    dict(bz=-4, by=-0.020, pitch=23, yaw=-9, roll=-2, h_pitch=4, h_yaw=4, G=(0.060, -0.290, 0.490), phi="blow+8", lean=0.02,
         off=1.0, gs=-0.08, lift=0.0, hot=1),
    # 5 he starts to haul it up
    dict(bz=-3, by=-0.015, pitch=13, yaw=-3, roll=-1, h_pitch=2, G=(0.190, -0.230, 0.520), phi=44, lean=0.05,
         off=0.85, gs=-0.06, lift=0.0, hot=1),
    # 6 upright again in front of his right side, the left hand lets go
    dict(bz=-1, by=-0.005, pitch=3, yaw=3, roll=1, h_pitch=-2, G=(0.390, -0.030, 0.500), phi=-8, lean=0.07,
         off=0.30, gs=-0.02, lift=0.0),
    None,     # 7 = the carry, exactly
]


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % FRAMES
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    grip = GRIP[view_deg]
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # heavy breathing: the chest and shoulders heave up a pixel
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... the head follows a frame late
        heft = [0, 0, 0, 0.6, 1, 1, 0.6, 0][f]                 # ... and the head of the axe shifts as his grip takes the breath
        C.update(t_up=up, h_up=head - up, pitch=-1.4 * math.sin(ph - 0.6), h_pitch=1.5 * math.sin(ph - 1.4),
                 b=(0.006 * math.sin(ph - 0.4), 0.0, 0.0), p_roll=0.7 * math.sin(ph - 0.4), roll=-0.7 * math.sin(ph - 0.4),
                 A=unitv(A0 + np.array([0.050, -0.055, 0.0]) * heft), off_at=OFF0 + (0.0, 0.0, px_up(up) * 0.6),
                 sway=(0.005 * math.sin(ph - 1.0), 0.0), flut=(0.004, ph), hot=[0, 0, 0, 1, 1, 1, 0, 0][f])
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, 0.105, 14.0, WALK_Y[view_deg])     # the right foot lands on 0, the left on 4
        fr = foot_path(f / FRAMES + 0.5, -0.105, -14.0, WALK_Y[view_deg])
        # a fast stalk, leaning into it; the axe is held steady: it rides the hips, its head lagging a frame
        Aw = unitv(A0 + np.array([0.012 * s, 0.050 + 0.020 * math.cos(2 * ph - 1.1), 0.0]))
        C.update(b=(0.018 * math.sin(ph + 0.5), -0.030, px_up(bob)), p_yaw=-8.0 * c, p_roll=-2.5 * math.sin(ph + 0.5),
                 yaw=BASE_YAW + 6.0 * c, pitch=6.0 + 2.5 * math.cos(2 * ph), roll=4.0 * math.sin(ph + 0.5),
                 h_yaw=2.0 * c, h_pitch=-4.0 + 2.0 * math.cos(2 * ph - 0.8), h_up=lag - bob, h_roll=-2.0 * math.sin(ph + 0.5),
                 G=G0 + (0.0, -0.045, px_up(lag)), A=Aw,
                 off_at=OFF0 + (0.0, -0.100 * c - 0.02, 0.02 + px_up(lag) - 0.02 * abs(c)),
                 feet=(fl, fr), sway=(-0.012 * math.sin(ph - 0.7), 0.014), flut=(0.009, 2 * ph),
                 flap=0.036 * math.cos(2 * ph - 0.9))
    elif anim == "attack":
        i = f
        if i in (0, FRAMES - 1):       # it starts and ends in the carry itself
            return channels("idle", 0, view_deg)
        k = ATT[i]
        phi = k["phi"]
        if isinstance(phi, str):
            phi = 90.0 + BLOW[view_deg] + (float(phi[4:]) if len(phi) > 4 else 0.0)
        Ak, Ek = swing(phi, k["lean"])
        C.update(b=(0.0, k["by"], px_up(k["bz"])), pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"],
                 h_pitch=k.get("h_pitch", 0.0), h_yaw=k.get("h_yaw", 0.0), G=np.array(k["G"], dtype=float), A=Ak, E=Ek,
                 gs=k["gs"], trail=k.get("trail", 0), off=k["off"], flash=k.get("flash", 0), hot=k.get("hot", 0), low=1,
                 sway=(0.0, 0.02 * k["pitch"] / 25.0), flut=(0.006, ph * 2), flap=-0.03 * k["pitch"] / 25.0)
    elif anim == "death":
        # struck (1), his knees go (2), he is on them (3) and pitches forward (4), hits the ground (5), lies still (6, 7)
        i = f
        if i == 0:
            return channels("idle", 0, view_deg)
        kn = [0, 0.15, 0.62, 1.0, 1.0, 1.0, 1.0, 1.0][i]
        fall = [0, 0, 0, 0.0, 0.50, 1.03, 1.0, 1.0][i]
        k_, lie = ease(kn), ease(min(fall, 1.0))
        feet = tuple((x_, y_ + KNEEL_FOOT * k_ + LIE_FOOT * lie, 0.105 * k_, toe_ * (1 - 0.6 * k_), 58.0 * k_ + 24.0 * lie)
                     for x_, y_, _, toe_, _ in FEET0)
        C.update(fall=fall, kneel=kn, turn=TURN[view_deg] * ease((kn + min(fall, 1.0)) / 2.0),
                 b=(0.0, [0, 0.03, 0.0, 0, 0, 0, 0, 0][i] - 0.050 * k_, px_up([0, 1, 0, 0, 0, 0, 0, 0][i]) - KNEEL_DROP * k_),
                 pitch=[0, -10, -5, 8, 6, 0, 0, 0][i] - HUNCH * 0.6 * lie, roll=[0, 3, -3, -2, 0, 0, 0, 0][i],
                 yaw=BASE_YAW * (1 - lie), h_pitch=[0, -14, 4, 18, 8, 0, 0, 0][i], h_yaw=40.0 * lie, h_roll=6.0 * lie,
                 free=[0, 0.3, 0.7, 1, 1, 1, 1, 1][i],
                 free_r=lerp((-0.345, -0.050, 0.330), (-0.430, -0.115, 0.760), lie),
                 free_l=lerp((0.345, -0.050, 0.330), (0.415, -0.115, 0.560), lie),
                 drop=[0, 0.0, 0.14, 0.42, 0.82, 1.0, 1.0, 1.0][i], feet=feet, knee_down=k_,
                 flut=(0.006 if i < 6 else 0.0, ph * 2 if i < 6 else 0.0), blink=1 if i >= 4 else 0)   # 6 and 7: he lies still
    if C["E"] is None:
        C["E"] = carry_E(C["A"], view_deg, grip)
    return C


KNEEL_DROP, KNEEL_FOOT, LIE_FOOT = 0.150, 0.215, 0.130     # how far the hips sink on to his knees; how far the feet go back
FALL_PIV, FALL_BACK = -0.210, 0.170                         # he pitches over about this line ahead of him; and settles this far back


def mirror(C):
    """The same pose with left and right exchanged."""
    D = dict(C)
    mx = lambda v: np.array(v, dtype=float) * (-1, 1, 1)
    D["b"] = tuple(mx(C["b"]))
    for k in ("p_yaw", "p_roll", "yaw", "roll", "h_yaw", "h_roll", "yaw0"):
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
DEATH_FIX = {}          # view -> (world x, world y) that seats the fallen body and its axe in the middle of the cell, on the ground row


def death_fix(view_deg):
    if view_deg not in DEATH_FIX:
        g0 = float((pose("idle", 0, view_deg)["W"][BODYV] @ UPV).min())
        W = pose("death", FRAMES - 1, view_deg, raw=True)["W"]
        xs = W[:, 0]
        DEATH_FIX[view_deg] = (-(float(xs.min()) + float(xs.max())) / 2.0, 0.0)
    return DEATH_FIX[view_deg]


def pose(anim, f, view_deg, raw=False):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    if GRIP[view_deg] < 0:
        C = mirror(C)
    dead = C["kneel"] > 0 or C["fall"] > 0
    ROOT = R4(rot("z", view_deg + C["turn"]))
    if dead and not raw:
        fx_, fy_ = death_fix(view_deg)
        w_ = ease((C["kneel"] + 2.0 * min(C["fall"], 1.0)) / 3.0)
        ROOT = T((fx_ * w_, fy_ * w_, 0.0)) @ ROOT
    hunch = HUNCH_V[view_deg]
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    if C["fall"] > 0:        # he goes over on to his face, about a line on the ground ahead of his knees
        t_ = ease(min(C["fall"], 1.0))
        piv = np.array([0.0, FALL_PIV, 0.0])
        Pm = T(piv + (0.0, FALL_BACK * t_, 0.0)) @ R4(rot("x", 90.0 * t_ + (3.0 if C["fall"] > 1.0 else 0.0))) @ T(-piv) @ Pm
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + hunch, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + HEAD_YAW[view_deg] * (1.0 - min(C["fall"], 1.0)), C["h_pitch"] - hunch + 5.0, C["h_roll"])))
    M = {"B": B, "P": Pm, "H": H}

    # ---- the axe, and the hands on it
    G, A, E = np.array(C["G"], dtype=float) + (0, 0, LIFT), unitv(C["A"]), np.array(C["E"], dtype=float)
    mn, of = ("l", "r") if C["main"] > 0 else ("r", "l")
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    LMAX = UA + FA + FIST - 0.004
    for _ in range(4):       # the haft comes to the hands: pull it in until the arms reach
        if C["free"] > 0:
            break
        fix = np.zeros(3)
        for n_, pt, w_ in ((mn, G, 1.0), (of, G + A * C["s2"], 1.0 if C["off"] > 0.9 else 0.0)):
            d = pt - sho[n_]
            L = float(np.linalg.norm(d))
            if L > LMAX:
                fix -= w_ * d / L * (L - LMAX)
        if np.linalg.norm(fix) < 1e-5:
            break
        if np.linalg.norm(fix) > 0.02 and (anim, f, view_deg) not in REACH_WARN:
            REACH_WARN.append((anim, f, view_deg))
            print(f"[berserker] note: {anim} {f} view {view_deg}: the axe was pulled in {np.linalg.norm(fix):.3f} to reach")
        G = G + fix
    hand = {mn: G, of: lerp(xform(Pm, np.array(C["off_at"])), G + A * C["s2"], ease(C["off"]))}
    O = G - A * C["gs"]      # the axe's own origin: the fist closes at gs along the haft
    if C["drop"] > 0:        # the axe leaves his hand, tips over forward and lies beside him on his right, its head by his
        t = ease(C["drop"])
        rs = -1.0 if mn == "r" else 1.0             # his right, in the model
        Gd = np.array([rs * 0.560, -0.250, 0.030])
        Ad = unitv((rs * 0.16, -1.0, 0.0))
        Ed = unitv((rs * 1.0, 0.16, 0.0))
        O = lerp(O, Gd, t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ad, t ** 1.2))
        E = unitv(lerp(E, Ed, t))
    M["axe"] = T(O) @ R4(aim((0, 0, 1), (0, -1, 0), A, E))
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    on_haft = {}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = B[:3, :3] @ np.array([sgn * 0.75, 0.55, -0.35])
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd, ref=A if (n_ == mn or C["off"] > 0.5) and C["free"] < 0.5 else (0, -1, 0.3))
        t_ = min(max(float((Hd - O) @ A), HAFT_BUTT - 0.06), HAFT_TOP)     # the fist's centre against the haft
        on_haft[n_] = float(np.linalg.norm(Hd - (O + A * t_))) < 0.030
    # ---- legs
    kd = C["knee_down"]
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(Pm, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * 0.45 * (1 - 0.5 * kd), -1.0, 0.15 - 1.2 * kd))
        if kd > 0:           # the foot stays on the end of the shin
            Fm = T(An - ank) @ Fm
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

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
        if dead or not isbody:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.005)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
        body[p["off"]:p["off"] + len(p["V"])] = isbody
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if dead and not raw:     # a body lies where it fell: it is moved whole on to the ground row, never squashed
        lo = float(over.min())      # (both ways: he is on the ground in every frame of it)
        if True:
            W[:, 1] -= lo / math.sin(ELEV)
            ROOT = T((0.0, -lo / math.sin(ELEV), 0.0)) @ ROOT
            over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    if C["low"]:             # in a blow the axe alone may dip under his feet, as far as AXE_ROW
        over = np.where(body, over, (AXE_ROW - 0.05 - AY) / S_PX + W @ UPV)
    if not raw:
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
    AXM = ROOT @ M["axe"]
    trail = []
    if C["trail"]:           # where the edge has just been: from the top of the swing down to the blow
        C2 = channels(anim, f - 1, view_deg)
        if GRIP[view_deg] < 0:
            C2 = mirror(C2)
        for t in np.linspace(0.30, 0.94, 17):
            At = unitv(lerp(unitv(C2["A"]), unitv(C["A"]), t) + np.array([0.0, -0.9, 0.9]) * math.sin(math.pi * t))
            Gt = (lerp(C2["G"], C["G"], t) + (0, 0, LIFT) + (0.0, 0.0, 0.10 * math.sin(math.pi * t))
                  - At * float(lerp(C2["gs"], C["gs"], t)))
            Et = unitv(lerp(C2["E"], C["E"], t))
            trail.append(xform(ROOT @ T(Gt) @ R4(aim((0, 0, 1), (0, -1, 0), At, Et)), EDGE_PT + (0.0, 0.0, 0.03)))
    return dict(view=view_deg, trail=trail, W=W, C=C, HB=HB, BB=BB, PB=PB, AXM=AXM, M={k: ROOT @ v for k, v in M.items()}, on_haft=on_haft,
                eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]), edge=xform(AXM, EDGE_PT + (0.0, -0.030, 0.0)),
                chest=xform(BB, (0.0, -0.20, 0.58)))


# ---- the fit: in the se still the top of the helm lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    W = pose("idle", 0, 45)["W"]
    top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
    bot = (W[BODYV] @ UPV).min()
    S_PX = float(arg("--scale", SIZE * (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = BOT_ROW - 0.1 + S_PX * bot      # (seated on the feet: at SIZE 1 this is the helm top on TOP_ROW + 1)
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


AY = -1e5
_fit()
_fit()       # (the pose's pixel offsets depend on the scale: once more)
print(f"[berserker] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
    _gap(f"shin_{_s}", f"foot_{_s}", 0.030)
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.040)
    _gap(f"hand_{_s}", "axe", 9.0)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    _gap("cloth", f"thigh_{_s}", 0.030)
    _gap("torso", f"arm_{_s}u", 0.035)
    _gap("torso", f"arm_{_s}f", 0.035)
    _gap("torso", f"hand_{_s}", 0.028)        # the fist that holds the haft against the chest must still read as a fist
    _gap("torso", f"pauld_{_s}", 0.020)
    _gap(f"arm_{_s}u", f"pauld_{_s}", 0.020)
    _gap("head", f"pauld_{_s}", 0.030)
for _a, _b in (("torso", "pelvis"), ("head", "horn"), ("pelvis", "cloth")):
    _gap(_a, _b, 9.0)
_gap("torso", "head", 0.030)
_gap("torso", "horn", 0.030)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_AXE = GROUPS.index("axe")

def belt_pt(a, z=0.408, k=1.0):
    return np.array([0.192 * k * math.sin(a), -0.166 * k * math.cos(a), z])


BUCKLE = belt_pt(0.0, 0.404, 1.03)


def fx_layer(P):
    """A hard spark where the edge lands, on the frame of the blow.
    -> int8 map: 0 nothing, 1 dark, 2 mid, 3 core."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)

    def put(x, y, t):
        if 3 <= x < CELL - 3 and 3 <= y < AXE_ROW:
            out[y, x] = max(out[y, x], t)

    if C["flash"]:
        ex, ey = (int(round(v)) for v in project(P["edge"]))
        ey = min(ey, AXE_ROW - 3)
        ex = min(max(ex, 7), CELL - 8)
        for d in range(1, 4):
            for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                put(ex + sx * d, ey + sy * d, 2 if d < 3 else 1)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            put(ex + sx, ey + sy, 1)
        put(ex, ey, 3)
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
    line &= reg != RI["horn"]              # the horns are too small to give up pixels
    img[line] = C_OUT

    def seen(pt, tol=0.035):
        """Projected pixel of a world point, or None if something stands in front of it."""
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (3 < ix < CELL - 4 and 3 < iy < CELL - 4) or not solid[iy, ix]:
            return None
        return (ix, iy) if (6.0 - pt @ VIEW) < B["dep"][iy, ix] + tol else None

    # ---- the belt: a pale skull for a buckle
    bl, bb, bd = C_BONE[2], C_BONE[1], C_BONE[0]
    g_ok = (GROUPS.index("pelvis"), GROUPS.index("torso"), GROUPS.index("cloth"))
    at = seen(xform(P["PB"], BUCKLE), 0.05)
    if at is not None:
        ix, iy = at
        for dx, dy, col in ((-1, -1, bl), (0, -1, bl), (1, -1, bb), (-1, 0, C_SOCKET), (0, 0, bl), (1, 0, C_SOCKET),
                            (-1, 1, bb), (0, 1, bb), (1, 1, bd), (0, 2, bd)):
            if solid[iy + dy, ix + dx] and g[iy + dy, ix + dx] in g_ok:
                img[iy + dy, ix + dx] = col
    # ---- the eyes: two embers in the sight, a rigid pair on one row; they flare as he breathes in, and in the blow
    eyes_px = []
    if P["head_fwd"] @ VIEW > -0.05 and not C["blink"]:
        pts = project(np.array(P["eyes"]))
        iy = int(math.floor(pts[:, 1].mean()))
        for ex_, _ in pts:
            ix = int(math.floor(ex_))
            for dy, dx in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):   # (the diagonals: at SIZE 1.13 the slit can sit a pixel off both ways)
                x_, y_ = ix + dx, iy + dy
                if 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] == RI["sight"]:
                    if all(abs(x_ - q[0]) > 1 for q in eyes_px):
                        eyes_px.append((x_, y_))
                    break
        for x_, y_ in eyes_px:
            img[y_, x_] = C_EYE_HOT if C["hot"] else C_EYE

    # ---- the swing's smear behind the figure; the outline over everything; the lifesteal sparks on top
    fl = fx_layer(P)
    if C["flash"]:           # no spark through his own body: it shows only where the edge itself is in sight
        ex_, ey_ = (int(round(v_)) for v_ in project(P["edge"]))
        if 0 <= ex_ < CELL and 0 <= ey_ < CELL and solid[ey_, ex_] and (6.0 - P["edge"] @ VIEW) > B["dep"][ey_, ex_] + 0.08:
            fl[:] = 0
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
                    xi, yi = int(math.floor(x_)) + (w_ if P["view"] in LEFT else -w_), int(math.floor(y_))   # thicker behind the blade
                    if 3 <= xi < CELL - 3 and 3 <= yi < AXE_ROW:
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
cells, refs, bodyrows, hands, axe_xy, axe_box = {}, {}, {}, {}, {}, {}
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths
    # from view to view, so the origin row is re-seated per view
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][BODYV] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"][BODYV] @ UPV).min()) for f_ in range(FRAMES))
            print(f"[berserker] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            hands[(dname, anim, f)] = P["on_haft"]
            axe_xy[(dname, anim, f)] = project(xform(P["AXM"], (0.0, -0.10, HEAD_Z)))
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                rows_ = np.nonzero((state["solid"] & (bufs[f][0]["grp"] != G_AXE)).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                am_ = state["solid"] & (bufs[f][0]["grp"] == G_AXE)
                if am_.any():
                    ay_, ax_ = np.nonzero(am_)
                    axe_box[(dname, anim, f)] = (int(ax_.min()), int(ay_.min()), int(ax_.max()), int(ay_.max()))
                if "--dbg" in ARGV and anim == "idle" and f == 0:
                    g_ = bufs[f][0]["grp"]
                    d_ = to_rgba(cells[(dname, anim, f)]).copy()
                    for gn_, col_ in (("hand_r", (255, 0, 255, 255)), ("hand_l", (255, 255, 0, 255)), ("axe", (0, 255, 255, 255))):
                        d_[(g_ == GROUPS.index(gn_)) & state["solid"]] = col_
                    save_rgba(os.path.join(VIEWS, f"dbg_{dname}.png"), big(flat(d_, BG_DARK), 6))
    print(f"[berserker] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack begins and ends, and the death begins, in the carry: those frames are the idle's first frame
# itself, pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel).
if not QUICK:
    for dname, _ in DIRS:
        if (dname, "idle", 0) in cells:
            for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
                if (dname, anim, f) in cells:
                    cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                    refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[berserker] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[berserker] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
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
    print(f"[berserker] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[berserker] alpha values in the cells: {alphas}")
CURRENT_BODY = {"se": (31, 72), "ne": (29, 72)}     # the current sprite's body rows, horn tips to feet (measured)
for d_, _ in DIRS:
    if (d_, "idle", 0) not in cells:
        continue
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    ap_ = CURRENT_BODY.get(d_)
    print(f"[berserker] {d_:>2}: body (no axe) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px"
          + (f"; the current sprite's: {ap_[0]}..{ap_[1]} = {ap_[1] - ap_[0] + 1} px" if ap_ else ""))
# ---- handedness: which fist is closed on the haft, frame by frame (R right only, B both, L LEFT ONLY, - neither)
bad_hand = 0
for dname, _ in DIRS:
    for anim in ANIMS:
        if (dname, anim, 0) not in hands:
            continue
        row = ""
        for f in range(FRAMES):
            h_ = hands.get((dname, anim, f))
            if h_ is None:
                break
            ch = "B" if h_["r"] and h_["l"] else "R" if h_["r"] else "L" if h_["l"] else "-"
            bad_hand += ch == "L" or (ch == "-" and anim != "death")
            row += ch
        side = axe_xy[(dname, anim, 0)][0] - AX
        print(f"[hands] {dname:>2} {anim:6s} {row}   (the carried axe head is {abs(side):.0f} px to the picture's "
              f"{'RIGHT' if side > 0 else 'LEFT'} of the centre line)")
print(f"[hands] frames where the right fist is NOT on the haft outside the death: {bad_hand}")
# ---- no popping: how far (px) the axe head moves, at each clip's ends, loop seams and steps
for dname, _ in DIRS:
    k0 = (dname, "idle", 0)
    if k0 not in axe_xy or QUICK or ANIMS != ["idle", "walk", "attack", "death"]:
        continue
    d_ = lambda a, f: float(np.linalg.norm(axe_xy[(dname, a, f)] - axe_xy[k0])) if (dname, a, f) in axe_xy else float("nan")
    s_ = lambda a, f, g: float(np.linalg.norm(axe_xy[(dname, a, f)] - axe_xy[(dname, a, g)])) if (dname, a, f) in axe_xy else float("nan")
    print(f"[pop] {dname:>2}: axe head vs the idle's first frame, px: walk 0 {d_('walk', 0):.1f}, attack 0 {d_('attack', 0):.1f}, "
          f"attack 7 {d_('attack', 7):.1f}, death 0 {d_('death', 0):.1f}, death 1 {d_('death', 1):.1f}; "
          f"loop seams 7->0: idle {s_('idle', 7, 0):.1f}, walk {s_('walk', 7, 0):.1f}; largest step inside the idle "
          f"{max(s_('idle', f_, (f_ + 1) % FRAMES) for f_ in range(FRAMES)):.1f}, the walk "
          f"{max(s_('walk', f_, (f_ + 1) % FRAMES) for f_ in range(FRAMES)):.1f}; attack steps "
          + " ".join(f"{s_('attack', f_, f_ + 1):.0f}" for f_ in range(FRAMES - 1)))
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        print(f"[berserker] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; axe box (x0 y0 x1 y1) "
              f"{axe_box.get((dname, 'idle', 0))}")
worst, worst_d = (99, None), (99, None)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim == "attack" and m < worst[0]:
        worst = (int(m), f"{dname} frame {f}")
    if anim == "death" and m < worst_d[0]:
        worst_d = (int(m), f"{dname} frame {f}")
    lim = AXE_ROW + 1 if anim == "attack" else BOT_ROW
    if m < 3 or ys.max() > lim or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[berserker] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[berserker] {dname} {anim} margins  " + "  ".join(ms))
if worst[1]:
    print(f"[berserker] smallest cell margin (left, top, right) in the attack: {worst[0]} px ({worst[1]})")
if worst_d[1]:
    print(f"[berserker] smallest cell margin (left, top, right) in the death: {worst_d[0]} px ({worst_d[1]})")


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
for dname, _ in DIRS:
    if "idle" in done_anims or QUICK:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))

for a in done_anims:       # one sheet an animation: a row a direction, all eight frames, 2x (and at 1x on sand)
    rows_, rows1 = [], []
    for dname in [d for d, _ in ALL_DIRS if (d, a, 0) in cells]:
        fr, fr1 = [], []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("se", "s", "n", "w") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[4:79] if a in ("attack", "death") else c[10:79, 4:76])
            fr1.append(flat(to_rgba(cells[(dname, a, f)]), BG_SAND)[4:79])
        rows_.append(np.concatenate(fr, 1))
        rows1.append(np.concatenate(fr1, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 2))
        save_rgba(os.path.join(VIEWS, f"sheet1x_{a}.png"), np.concatenate(rows1, 0))
for a in done_anims:       # ... and each direction's strip enlarged, in two halves
    for dname in [d for d, _ in DIRS]:
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[2:80, 0:80] if a in ("attack", "death") else c[12:78, 8:72])
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}_{half}.png"), np.concatenate([big(c, 4) for c in sl], 1))

have = lambda d: (d, "idle", 0) in cells
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
cur = {d: load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")}
if have("se") and have("ne"):
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    row = [cur["se"], new["se"], cur["ne"], new["ne"]]
    save_rgba(os.path.join(OUT, "compare.png"), sheet(row, lambda c: c[12:78, 8:72], 4, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(VIEWS, "compare_1x.png"), sheet(row, lambda c: c[12:78, 8:72], 1, (BG_DARK, BG_SAND)))
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
if all(have(d) for d in COMPASS):      # the eight stills in compass order, on dark and on sand
    row = [to_rgba(cells[(d, "idle", 0)]) for d in COMPASS]
    save_rgba(os.path.join(OUT, "eight.png"), sheet(row, lambda c: c[8:78, 6:74], 4, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), sheet(row, lambda c: c[8:78, 6:74], 1, (BG_DARK, BG_SAND)))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):      # the eight corpses
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], lambda c: c[30:78, 2:78], 4, (BG_DARK, BG_SAND)))
if have("se"):
    row = [to_rgba(cells[("se", "idle", 0)])] + [load_rgba(n) for n in LINEUP if os.path.exists(n)]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([sheet(row, lambda c: c[6:78, 6:76], 4, (BG_SAND, BG_DARK)),
                              np.tile(sheet(row, lambda c: c[6:78, 6:76], 1, (BG_SAND, BG_DARK)), (1, 4, 1))], 0))
    for d in [d for d, _ in DIRS]:
        z = to_rgba(cells[(d, "idle", 0)])[8:78, 8:74]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    try:
        res = subprocess.run(["node", os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs")), os.path.join(OUT, "all.gif"),
                              f"--unit={UNIT}", f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT],
                             capture_output=True, text=True, timeout=180)
        print("[berserker] all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[berserker] all.gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "berserker.blend"))
    print("[berserker] wrote", os.path.join(OUT, "berserker.blend"))
print(f"[berserker] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
