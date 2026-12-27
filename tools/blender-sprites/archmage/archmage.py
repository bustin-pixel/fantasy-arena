"""Archmage -- a Blender-built, Blender-animated unit drawn as hard pixel art in
the language of the game's pixel roster (public/sprites/pixel). Same pipeline
as ../necromancer/necromancer.py (see its STYLE-NOTES.md) with the rest-space
decals of ../orc/orc.py; the character is new.

  blender -b --factory-startup -P tools/blender-sprites/archmage/archmage.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is
posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH,
K x K rays a pixel) into region / normal / depth buffers, and the picture is
then DECIDED per pixel -- which material, which of its tones, outline, overlap
line, rim -- straight in palette colours.

The archmage: the old master of the ordinary mages. The same tall crooked hat
as the base sprite, grander: a gold band with a jewel, gold stars, a wide
weathered brim. A long pale beard with a gold ring, white hair down the back.
Deep royal blue robes with a gold hem, a dark gold-seamed stole down the
front, bell sleeves with gold cuffs, and a long gold-edged mantle with a star
embroidered on its back. A great gnarled staff in the RIGHT hand: a gold
crescent cradling a floating, slowly turning crystal. The Grand Grimoire
floats open beside the LEFT hand, its pages to the field: red leather, gold
corners, a page always turning. Three gold motes circle him.

True hands, true perspective: one body in every view, only the camera turns.
The crescent faces the way he faces, so from the side it is thin; the book
shows its pages from the front and its covers and spine from behind.

Small marks (gold trim, stars, the stole, the sigil) are not geometry: they
are painted in the model's REST space (decals(), below) and looked up per ray,
so they sit still on the cloth however it moves.

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255,
lowest pixel row 72 (anchor (40, 72)), no ground shadow; archmage_<dir>.png,
archmage_<dir>_{idle,walk,attack,death,walk_attack}.png (8 frames), archmage_corpse_
<dir>.png; all eight dirs rendered (s se e ne n, and nw w sw: a mirror image
would put the staff in his left hand). Plus compare.png, ns_views.png,
lineup.png, ghost.png, eight.png (the eight stills in compass order),
walk_attack_compare.png, walk_attack.gif (walk | attack | walk_attack),
left_compare.png (the old mirrored left views against the true ones),
preview.gif, all.gif and sheets in out/_views.

The walking cast (walk_attack: the game draws it in place of the attack while
he casts ON THE MOVE, at the same frame index, and may swap the two at any
frame): the attack from the hips up, frame for frame, over the walk's robe and
feet. The upper body is the attack's own picture, lowered by the walk's bob in
whole pixels. See THE WALKING CAST below. walk_attack_compare.png shows the
attack above it for s, se, e, n and w.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip preview.gif             --blend  also save out/archmage.blend
  --big 1.5        the rare one, the Archmage of the Sealed Vault: the same model rendered that much larger (cell 120, ground point (60, 112);
                   --cell to change it), as archmage_rare_* into out_big/; what is stamped or counted in whole pixels has its own larger version (SC below).
  --no-cast        no cast shadows on cloth     --out <dir>   --elev 30   --scale <px/unit>
  --tweak "270:gy=-0.3;bk=0,-0.1,0/225:fall=0.7,-0.7"   try-out: override VIEW_TWEAK / FALL_D entries of a view
  --wa-bob -1,-2,-1,0,-1,-2,-1,0   --wa-step 0.055   --wa-lift 0.035   --wa-trail 0.3   --wa-sway 1.0   try-out: the walking cast
(--dirs, --anims and --quick skip the roster-palette report and the gif; --anims must include idle.)

Model axes: X = side (+X is his LEFT), -Y = front, Z = up; the staff is in the
RIGHT hand (-X), the book by the LEFT (+X), the hat's tip droops to his left.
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
BASE = "archmage"


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
SC = float(arg("--big", 1))                  # 1: the Archmage as he was approved; 1.5: the rare, half again as big
UNIT = BASE if SC == 1 else BASE + "_rare"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out" if SC == 1 else "out_big")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV

# ------------------------------------------------------- the sprite contract --
CELL = 80 if SC == 1 else int(arg("--cell", 8 * math.ceil(80 * SC / 8)))
FRAMES = 8
AX = CELL / 2.0           # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = int(arg("--top", 22)), CELL - 8  # the hat's tip and the feet (outline rows); the base sprite's are 24 and 72
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
# All eight directions are rendered for real: a mirror image would put the staff in his LEFT hand.
FIT_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180)]     # these five set the scale (see _fit)
ALL_DIRS = FIT_DIRS + [("nw", 225), ("w", 270), ("sw", 315)]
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


def spx(v):
    """A count of whole pixels at this scale (halves go outwards: 1 -> 2, 2 -> 3 at 1.5)."""
    return v if SC == 1 else int(math.copysign(math.floor(abs(v) * SC + 0.5), v))


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. Roster colours
# (all in the union of the existing stills) unless marked NEW.
OUTLINE = "121832"       # the roster's rule: the darkest shade of the unit's own hue (the base archmage's)
BLUE = ("1b2d4d", "1e3a8a", "285bab", "285bab")     # shade (knight), base = units.ts colour (NEW), highlight and cool rim (knight)
GOLD = ("7b5600", "b88930", "e4be7c", "fcd34d")     # the base archmage's golds; fcd34d = units.ts accent (NEW)
RAMPS = {  # shadow, base, light, rim / glow
    "robe":    BLUE,
    "inner":   ("0c163d", "0c163d", "0c163d", "0c163d"),
    "inside":  ("0c163d", "0c163d", "0c163d", "0c163d"),
    "trim":    (GOLD[0], GOLD[1], GOLD[2], GOLD[3]),
    "gold":    (GOLD[0], GOLD[1], GOLD[3], "dde3ec"),
    "beard":   ("8d97a6", "b4bdc9", "dde3ec", "dde3ec"),
    "skin":    ("8a5a42", "b8825e", "e0b48c", "e0b48c"),
    "wood":    ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "cover":   ("43241c", "92422f", "cc7a5a", "cc7a5a"),
    "page":    ("a89e7f", "ded4b4", "dde3ec", "dde3ec"),
    "boot":    ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "crystal": ("4760d9", "93c5fd", "dde3ec", "dde3ec"),   # 93c5fd = the mirror image's accent in units.ts (NEW)
    "dead":    ("1b2d4d", "1e3a8a", "285bab", "285bab"),   # the crystal with its light gone out
}
FX = {"halo": "4760d9", "halo2": "1e3a8a", "blue": "93c5fd", "gold": "fcd34d", "gold2": "b88930", "core": "dde3ec"}
NEW_COLOURS = {"1e3a8a", "fcd34d", "93c5fd"}     # all three are the unit's own colours in src/data/units.ts
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_DEEP = ci("0c163d")       # the cloth's fourth tone: cast shadows and what faces right away from the key (ice mage's dark)
T_DEEP = float(arg("--deep", -0.34))
ROBE_T0 = float(arg("--t0", 0.40))      # more of the cloth sits in its shadow tone than a clean cartoon robe would
C_FX = {k: ci(v) for k, v in FX.items()}

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, ROBE_T0, 0.90, True),
    ("sleeve", "robe", 1.0, ROBE_T0, 0.90, True),
    ("mantle", "robe", 1.0, ROBE_T0, 0.90, True),
    ("hat", "robe", 1.0, ROBE_T0, 0.90, True),
    ("inner", "inner", 1.0, 0.30, 9.0, False),
    ("inside", "inside", 0.8, 0, 9, False),
    ("trim", "trim", 1.7, -0.10, 0.82, False),
    ("gold", "gold", 1.6, -0.25, 0.45, False),
    ("beard", "beard", 1.25, -0.18, 0.62, False),
    ("skin", "skin", 1.3, -0.30, 0.45, False),
    ("wood", "wood", 1.4, 0.00, 0.60, False),
    ("cover", "cover", 1.2, -0.55, 0.50, False),
    ("page", "page", 1.25, -0.30, 0.80, False),
    ("ink", "page", 2.2, 9.0, 9.0, False),
    ("boot", "boot", 1.0, 0.05, 0.70, False),
    ("crystal", "crystal", 1.5, -0.15, 0.50, False),
    ("gem", "crystal", 2.2, -0.60, 0.80, False),
    ("belt", "wood", 1.1, 0.00, 0.62, False),
]
if SC != 1:      # larger there is room for the folds of the robe: a line of the cloth's own shadow tone down each valley
    RAMPS["crease"] = (BLUE[0], BLUE[0], BLUE[2], BLUE[3])
    REGIONS.append(("crease", "crease", 1.25, ROBE_T0, 9.0, True))
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
DEAD_COL = np.array([ci(c) for c in RAMPS["dead"]])
FLAT = np.array([r[1] in ("inside",) for r in REGIONS])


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


def box(x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return V, F


def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], geo[1]


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest, F tris, rf, rb (region per tri: front / back face), group, smooth, caster, m, attr)
GROUPS = ["", "skirt", "torso", "mantle", "head", "beard", "hat", "crown", "arm_r", "arm_l", "hand_r", "hand_l", "staff",
          "crystal", "book", "leaf", "foot_l", "foot_r"]


def part(name, geo, front, back=None, group="torso", smooth=True, caster=True, center=None, m=None, attr=None):
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    # outward winding: away from `center` (a point, a function of the face centre, or None = the part's centroid)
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
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name,
             attr=np.zeros(len(V)) if attr is None else np.asarray(attr, dtype=float))
    PARTS.append(p)
    return p


def axis_center(p):
    return (0.0, 0.0, p[2])


def path_center(*paths):
    """Outward = away from the nearest point of these centre lines (for bent tubes)."""
    pts = np.array([q[:3] for path in paths for q in path], dtype=float)
    return lambda p: pts[np.argmin(((pts - np.asarray(p)) ** 2).sum(1))]


# --- proportions: the roster's build under a tall hat -- a short wide robe, no
# neck, no visible legs; the hat is a third of the figure, as on the base sprite.
Z_WAIST = 0.40
NECK = np.array([0.0, -0.010, 0.645])
SHO = np.array([0.232, 0.0, 0.600])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.205
HUNCH = 5.0                            # degrees the torso leans forward at rest: old, not bent
STAFF_BELOW = 0.50                     # grip -> foot
CRYSTAL_Z = 0.575                      # grip -> the crystal's centre
HAT_O = np.array([0.0, 0.010, 0.885])  # where the hat sits on the head (the brim's plane)
HAT_PITCH, HAT_ROLL = -4.0, 3.0       # pushed back off the face, a little askew

# ---- skirt: a bell of heavy cloth with deep folds; the hem is worn, not ragged
SK_NU, SK_NV = 96, 14
_NOTCH = [(-72, 6, 0.030), (96, 7, 0.040), (152, 5, 0.028), (-140, 6, 0.024)]


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    z = 0.004 + 0.006 * hash1(int((d + 180) / 12)) + 0.042 * math.exp(-((d / 46.0) ** 2))   # shorter in front: boots show
    for c, w, dep in _NOTCH:
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, dep * max(0.0, 1.0 - dd / w))
    return z


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.200 + 0.165 * v ** 0.9
    ry = 0.172 + 0.143 * v ** 0.9
    fold = 1.0 + (0.008 + 0.085 * v) * math.cos(7 * a + 0.6) + 0.022 * v * math.cos(12 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])
P_SKIRT = part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center, attr=SK_V)

# ---- torso and belt
part("torso", tube([(0.34, 0.200, 0.172), (0.44, 0.212, 0.178), (0.55, 0.224, 0.180), (0.615, 0.196, 0.160),
                    (0.648, 0.100, 0.090)], seg=28), "robe", group="torso")
part("belt", tube([(0.368, 0.218, 0.188), (0.392, 0.228, 0.198), (0.416, 0.218, 0.188)], seg=28, sub=1,
                  caps=(False, False)), "belt", group="torso", center=axis_center, m="torso")

# ---- mantle: a gold-edged shoulder cape that runs to a long point down the back
MA_NU, MA_NV = 72, 10


def mantle_fn(u, v):
    a = 2 * math.pi * u
    da = abs((a - math.pi + math.pi) % (2 * math.pi) - math.pi)
    back = max(0.0, 1.0 - da / 1.15) ** 1.25
    z = 0.700 - (0.178 + 0.030 * math.sin(a) ** 2 + 0.225 * back) * v ** 1.35
    s = math.sin(min(v * (1.0 + 0.25 * back), 1.0) * math.pi / 2) ** 0.80
    rx = 0.115 + (0.310 - 0.115) * s
    ry = 0.100 + (0.240 - 0.100) * s
    fold = 1.0 + 0.040 * v * math.cos(6 * a + 1.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.006, z)


MA_V = np.array([j / MA_NV for j in range(MA_NV + 1) for _ in range(MA_NU)])
MA_A = np.array([2 * math.pi * (i / MA_NU) for _ in range(MA_NV + 1) for i in range(MA_NU)])
P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "inside", group="mantle", center=axis_center, attr=MA_V)

# ---- sleeves (built hanging down -Z from the shoulder): bells with a gold cuff; hands
_sleeve = tube([(0.035, 0.064, 0.064), (-0.010, 0.096, 0.096), (-0.090, 0.096, 0.098), (-0.150, 0.112, 0.118),
                (-0.205, 0.142, 0.152)], seg=20, caps=(True, False))
part("arm_r", _sleeve, "sleeve", "inside", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "inside", group="arm_l", center=axis_center, caster=False)
_hand = superellipsoid(0.088, 0.088, 0.098, 0.85, 0.85, U=12, V=8)
part("hand_r", _hand, "skin", group="hand_r", caster=False)
part("hand_l", _hand, "skin", group="hand_l", caster=False)

# ---- head: an old face under the brim, white hair down the back, the long beard
HEAD_C = np.array([0.0, -0.020, 0.775])
part("face", superellipsoid(0.300, 0.310, 0.320, U=16, V=10, c=tuple(HEAD_C)), "skin", group="head", m="head", caster=False)
part("nose", superellipsoid(0.056, 0.080, 0.070, U=8, V=6, c=(0.0, -0.186, 0.752)), "skin", group="head", m="head", caster=False)
part("hair", superellipsoid(0.335, 0.250, 0.350, U=16, V=10, c=(0.0, 0.090, 0.765)), "beard", group="beard", m="head",
     caster=False)
part("hairfall", tube([(0.615, 0.070, 0.030, 0.0, 0.170), (0.632, 0.110, 0.050, 0.0, 0.160), (0.670, 0.140, 0.074, 0.0, 0.130),
                       (0.720, 0.162, 0.112, 0.0, 0.086)],
                      seg=16), "beard", group="beard", m="torso", caster=False)
P_BEARD = part("beard", tube([(0.330, 0.010, 0.010, 0.0, -0.200), (0.395, 0.056, 0.038, 0.0, -0.218),
                              (0.500, 0.102, 0.060, 0.0, -0.214), (0.600, 0.130, 0.075, 0.0, -0.188),
                              (0.670, 0.143, 0.086, 0.0, -0.140), (0.716, 0.128, 0.075, 0.0, -0.108)], seg=20),
               "beard", group="beard", m="head", caster=False)
part("stache_l", superellipsoid(0.115, 0.058, 0.050, U=10, V=6, c=(0.064, -0.180, 0.712)), "beard", group="beard", m="head",
     caster=False)
part("stache_r", superellipsoid(0.115, 0.058, 0.050, U=10, V=6, c=(-0.064, -0.180, 0.712)), "beard", group="beard", m="head",
     caster=False)
EYE_L, EYE_R = np.array([0.060, -0.166, 0.778]), np.array([-0.060, -0.166, 0.778])

# ---- the hat (origin = where it sits; +Z up the crown): a wide weathered brim, a tall crown that crooks over to his left
BR_NU, BR_NV = 56, 5


def brim_fn(u, v):
    a = 2 * math.pi * u
    d = (math.degrees(a) + 180) % 360 - 180
    r_in = 0.140
    tear = 1.0 - 0.20 * max(0.0, 1.0 - abs(d - 108) / 13.0) * v - 0.10 * max(0.0, 1.0 - abs(d + 150) / 9.0) * v
    rx = r_in + (0.300 * tear - r_in) * v
    ry = r_in + (0.300 * tear * (1.0 - 0.10 * max(0.0, -math.cos(a)) - 0.20 * max(0.0, math.cos(a)) ** 2) - r_in) * v
    z = (0.022 - 0.036 * v ** 1.6 + (0.020 * math.sin(3 * a + 0.5) + 0.011 * math.sin(5 * a + 2.0)) * v ** 2
         + 0.034 * max(0.0, math.cos(a)) ** 2 * v)               # the front is turned up off the face
    return (rx * math.sin(a), -ry * math.cos(a), z)


part("brim", band(brim_fn, BR_NU, BR_NV), "hat", "inside", group="hat", center=(0.0, 0.0, -2.0), m="hat", caster=True)
_CROWN = catmull([(0.000, 0.000, 0.000, 0.168), (0.002, 0.004, 0.075, 0.140), (0.010, 0.006, 0.150, 0.112),
                  (0.035, 0.004, 0.220, 0.084), (0.085, -0.004, 0.272, 0.060), (0.145, -0.012, 0.290, 0.042),
                  (0.195, -0.018, 0.266, 0.027), (0.226, -0.020, 0.216, 0.010)], 5)


def _crown_r(t):
    i = min(int(t * (len(_CROWN) - 1) + 0.5), len(_CROWN) - 1)
    return _CROWN[i][3] * (1.0 + 0.05 * math.sin(t * 31.0) * (0.3 + t))     # sagging, creased cloth


part("crown", sweep([c[:3] for c in _CROWN], _crown_r, seg=18, up=(0, -1, 0)), "hat", group="crown", m="hat", caster=True,
     center=path_center(_CROWN))
part("band", tube([(0.010, 0.177, 0.177), (0.032, 0.172, 0.172), (0.054, 0.162, 0.162)], seg=20, sub=1, caps=(False, False)),
     "trim", group="crown", center=axis_center, m="hat", caster=False)
part("jewel", superellipsoid(0.074, 0.044, 0.074, U=8, V=6, c=(0.0, -0.182, 0.034)), "gem", group="crown", m="hat", caster=False)
# gold stars sewn on the crown: (angle round the crown in degrees, 0 = front, + = his left; height)
_STARS = [(18, 0.125, 0.028), (-58, 0.165, 0.026), (80, 0.105, 0.026), (150, 0.150, 0.028), (-128, 0.110, 0.026),
          (-170, 0.205, 0.024), (40, 0.215, 0.024), (-95, 0.235, 0.022)]
STAR_PTS = []
for _a, _h, _r in _STARS:
    _c = min(_CROWN, key=lambda c: abs(c[2] - _h) + (0 if c[0] < 0.09 else 9))
    _rr = _c[3]
    STAR_PTS.append((_c[0] + _rr * math.sin(math.radians(_a)), _c[1] - _rr * math.cos(math.radians(_a)), _c[2], _r))

# ---- the staff (origin at the grip, +Z up the shaft; the crescent lies in the XZ plane, so it faces the way he faces)
_shaft = [(0.008, 0.0, -STAFF_BELOW), (0.0, 0.0, -0.40), (-0.010, 0.004, -0.27), (0.006, 0.0, -0.13), (0.0, 0.0, 0.0),
          (0.009, -0.004, 0.11), (-0.005, 0.0, 0.21), (0.003, 0.0, 0.30), (0.0, 0.0, 0.38)]
_shaft = catmull(_shaft, 4)


def _shaft_r(t):
    return 0.0235 * (1.0 + 0.14 * math.sin(t * 23.0) * math.sin(t * 7.0)) * (0.92 + 0.14 * t)


part("shaft", sweep(_shaft, _shaft_r, seg=8), "wood", group="staff", caster=False, m="staff", center=path_center(_shaft))
_horn = catmull([(0.000, 0.0, 0.428), (0.062, 0.0, 0.436), (0.112, 0.0, 0.478), (0.132, 0.0, 0.542), (0.118, 0.0, 0.610),
                 (0.082, 0.0, 0.662), (0.050, 0.0, 0.692)], 4)
_horn_r = lambda t: 0.030 * (1.0 - t) ** 0.7 + 0.007
part("head", merge(tube([(0.345, 0.028, 0.028), (0.380, 0.050, 0.050), (0.412, 0.040, 0.040), (0.442, 0.046, 0.046),
                         (0.462, 0.020, 0.020)], seg=10, sub=1),
                   sweep(_horn, _horn_r, seg=8, up=(0, 1, 0)), mirrored(sweep(_horn, _horn_r, seg=8, up=(0, 1, 0)))),
     "gold", group="staff", caster=False, m="staff",
     center=path_center(_horn, [(-q[0], q[1], q[2]) for q in _horn], [(0.0, 0.0, 0.35 + 0.01 * i) for i in range(12)]))
_CR_W, _CR_H = 0.056, 0.092
part("crystal", ([(0, 0, _CR_H), (0, 0, -_CR_H), (_CR_W, 0, 0.012), (0, _CR_W, 0.012), (-_CR_W, 0, 0.012), (0, -_CR_W, 0.012)],
                 [(0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 2), (1, 3, 2), (1, 4, 3), (1, 5, 4), (1, 2, 5)]),
     "crystal", group="crystal", smooth=False, caster=False)

# ---- the Grand Grimoire (origin = the middle of the spine; Z up the spine, the open pages face -Y, the halves lie to +-X)
BK_W, BK_H, BK_T, BK_P = 0.158, 0.225, 0.022, 0.030


def _half():
    cov = box(0.0, BK_W, 0.0, BK_T, -BK_H / 2, BK_H / 2)
    pag = box(0.004, BK_W - 0.028, -BK_P, 0.002, -BK_H / 2 + 0.026, BK_H / 2 - 0.026)
    V, F = merge(cov, pag)
    return (V, F), np.array([RI["cover"]] * 12 + [RI["page"]] * 12)


_hg, _hr = _half()
part("book_r", _hg, _hr, group="book", smooth=False, caster=False, center=(BK_W / 2, -0.004, 0.0))
part("book_l", mirrored(_hg), _hr, group="book", smooth=False, caster=False, center=(-BK_W / 2, -0.004, 0.0))
part("spine", tube([(-BK_H / 2, 0.020, 0.020, 0.0, 0.012), (BK_H / 2, 0.020, 0.020, 0.0, 0.012)], seg=8, sub=1), "cover",
     group="book", caster=False)
_LF_W, _LF_H = BK_W - 0.034, BK_H - 0.060
P_LEAF = part("leaf", grid(lambda u, v: (0.004 + _LF_W * u, -BK_P - 0.004, (v - 0.5) * _LF_H), 6, 2), "page", "page",
              group="leaf", caster=False, center=(BK_W / 2, 1.0, 0.0))

# ---- boots
_boot = superellipsoid(0.112, 0.195, 0.088, 0.8, 0.9, U=12, V=6, c=(0.0, -0.02, 0.044))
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
REST = np.concatenate([p["V"] for p in PARTS])
ATTR = np.concatenate([p["attr"] for p in PARTS])
TP_NAME = np.array([p["name"] for p in PARTS])
HATG = ("hat", "crown")
FELL_V = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] not in ("staff", "crystal", "book", "leaf"))
                         for p in PARTS])        # what goes over when he falls: the body and the hat


MANTLE_GOLD_Y = float(arg("--mgy", -0.02))        # the mantle's gold edge is kept to the back: gold with discipline


def decals(pidx, rest, attr, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_NAME[pidx]
    robe = reg == RI["robe"]
    sk, to = names == "skirt", names == "torso"
    # the stole: a dark panel down the front between two gold seams that part towards the hem
    w = 0.036 + 0.088 * np.clip(1.0 - z / 0.62, 0.0, 1.0)
    front = robe & (sk | to) & (y < 0)
    reg[front & (np.abs(x) < w)] = RI["trim"]
    reg[front & (np.abs(x) < w - 0.024)] = RI["inner"]
    # three small gold marks down the panel
    if "--marks" in ARGV:
        for zc in (0.300, 0.215, 0.130):
            reg[front & (np.abs(x) < 0.013) & (np.abs(z - zc) < 0.013)] = RI["trim"]
    if SC != 1:      # the skirt's valleys, from the knee down, each its own length
        a_ = np.arctan2(x, -y)
        k_ = np.round((7 * a_ + 0.6 - math.pi) / (2 * math.pi))
        off_ = np.abs((7 * a_ + 0.6 - math.pi) / (2 * math.pi) - k_) * 2 * math.pi / 7
        top_ = 0.46 + 0.13 * np.sin(k_ * 2.4 + 1.0)
        reg[sk & (reg == RI["robe"]) & (off_ < 0.034 * np.clip((attr - top_) / 0.16, 0.0, 1.0)) & (attr <= 0.90)] = RI["crease"]
    # gold hem
    reg[sk & (reg != RI["inside"]) & (attr > 0.900)] = RI["trim"]
    # the mantle: a gold edge, and a four-pointed star embroidered on the back with two small ones under it
    ma = (names == "mantle") & (reg == RI["mantle"])
    reg[ma & (attr > 0.865) & (y > MANTLE_GOLD_Y)] = RI["trim"]
    bk = ma & (y > 0.03) & (attr <= 0.865)
    dx, dz = np.abs(x), np.abs(z - 0.408)
    reg[bk & ((dx / 0.072) ** 0.62 + (dz / 0.088) ** 0.62 < 1.0)] = RI["trim"]
    # sleeve cuffs
    arm = ((names == "arm_r") | (names == "arm_l")) & (reg == RI["sleeve"])
    reg[arm & (z < -0.183)] = RI["trim"]
    # stars on the crown
    cr = names == "crown"
    for sx, sy, sz, sr in STAR_PTS:
        reg[cr & ((x - sx) ** 2 + (y - sy) ** 2 + (z - sz) ** 2 < sr * sr)] = RI["trim"]
    # a gold ring on the beard
    reg[(names == "beard") & (z > 0.398) & (z < 0.428)] = RI["trim"]
    # white hair over the crown and the back of the skull (the hat hides it until he lies dead)
    reg[(names == "face") & ((z > HEAD_C[2] + 0.055) | (y > 0.035))] = RI["beard"]
    # the turning page carries script too
    lf = names == "leaf"
    for zc in (0.040, -0.036):
        reg[lf & (np.abs(z - zc) < 0.013) & (x > 0.036) & (x < BK_W - 0.052)] = RI["ink"]
    # the staff: a wrapped grip, a gold band under the head
    sh = names == "shaft"
    reg[sh & (z > -0.050) & (z < 0.050)] = RI["belt"]
    reg[sh & (z > 0.255) & (z < 0.290)] = RI["gold"]
    # the grimoire: gold corners and a lozenge on each cover, lines of script on the pages
    for nm, sg in (("book_r", 1.0), ("book_l", -1.0)):
        b = names == nm
        bx = x * sg
        cov = b & (reg == RI["cover"]) & (y > BK_T * 0.5)
        reg[cov & (bx > BK_W - 0.056) & (np.abs(z) > BK_H / 2 - 0.058)] = RI["trim"]
        reg[cov & (np.abs(bx - BK_W * 0.50) / 0.040 + np.abs(z) / 0.056 < 1.0)] = RI["trim"]
        pg = b & (reg == RI["page"]) & (y < -BK_P + 0.004)
        for zc in (0.040, -0.036):
            reg[pg & (np.abs(z - zc) < 0.013) & (bx > 0.036) & (bx < BK_W - 0.052)] = RI["ink"]
        reg[pg & (bx < 0.017)] = RI["ink"]          # the gutter
    return reg


# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 39.0, 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


G_REST = np.array([-0.410, -0.030, 0.500])     # the staff's grip: upright in the right hand, close to the body
A_REST = unitv((-0.03, 0.0, 1.0))
LH_REST = np.array([0.420, -0.060, 0.430])     # the left hand, palm up under the book
BOOK_POS = np.array([0.560, -0.080, 0.560])    # the book floats out beyond the left hand (torso space)
BOOK_YAW, BOOK_TILT, BOOK_OPEN = -15.0, 18.0, 20.0   # turned a little towards him, leant back, each half folded forward
RH_LIMP, LH_LIMP = np.array([-0.270, -0.060, 0.380]), np.array([0.270, -0.060, 0.380])
# per view: the head turns a little towards the picture plane; the staff arm reaches less
# where it would otherwise stand in front of the body; the book drifts a little
VIEW_TWEAK = {0: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.85, bk=(-0.10, -0.12, 0.0)),
              45: dict(h_yaw=-12.0, reach=1.0, gy=0.0, raise_=1.0, bk=(0.0, 0.0, 0.0)),
              90: dict(h_yaw=float(arg("--eyaw", -24.0)), gz=float(arg("--egz", -0.08)), reach=0.56, gy=float(arg("--egy", -0.30)), raise_=1.0, bk=(-0.14, -0.42, -0.02), byaw=float(arg("--byaw", 28.0))),
              135: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0, bk=(0.16, 0.10, -0.06), byaw=22.0),
              180: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.85, bk=(-0.06, 0.0, 0.0)),
              # ---- the three left-facing views are true views too (they used to be mirror images, which put the staff
              # in his LEFT hand). His right hand is now on the FAR side of the body, so the staff stands a few pixels
              # higher in the picture (its foot is planted farther away); the cast lifts it less (raise_) so that the
              # burst keeps the same cell margins as the other views, and "thrust" (outward, forward) says how much of
              # the cast's sideways push a view keeps. "bk_land" (picture x, depth) is where the dropped book comes to
              # rest: on this side it floats nearer the camera than the ground row shows. "lie_x" nudges the fallen staff.
              # nw: the staff shows to the right of him, behind the shoulder; the head is turned a little to the right so
              #     that the hat's drooping tip (it droops to HIS left) is seen from the side, not end-on; the book's red
              #     cover is turned to us; the cast pushes the staff out to the side, not on (where the hat would hide it).
              225: dict(h_yaw=-30.0, reach=1.0, gy=0.0, raise_=0.15, thrust=(1.5, 0.0), bk=(0.0, 0.08, 0.04), byaw=-20.0, lie_x=-0.04),
              # w:  the right hand is straight behind the body. The staff is held well FORWARD (gy) and close in (reach), so
              #     the whole shaft and the hand on it stand clear in front of his face, the head level with the hat's tip.
              #     The book floats on the near side: low, in front of the robe (never the face), opened to us (byaw).
              270: dict(h_yaw=24.0, reach=0.45, gy=-0.33, raise_=0.40, bk=(0.0, -0.05, 0.0), byaw=70.0, bk_land=(0.10, 0.26)),
              # sw: the staff stands out to the picture's left, a little forward, so that hand and shaft show; the book
              #     floats out to the right, clear of the robe.
              315: dict(h_yaw=18.0, reach=1.04, gy=-0.10, raise_=0.50, thrust=(0.5, 0.5), bk=(0.10, 0.04, 0.08), byaw=15.0, bk_land=(0.0, 0.15))}
if SC != 1:      # larger, a crumb of the far hand would peep out past the staff in the side view
    VIEW_TWEAK[90]["lh"] = (0.0, 0.180, 0.0)
# death: the way his head goes (body frame). Chosen per view so that he lies ACROSS the picture, where a
# fallen figure reads: seen from the side, never down the length of the robe. The left views fall away from the
# staff: sw back and to his left, w straight back (both to the picture's right), nw forward and to his left (to
# the picture's left, on his face: the other way the hat, which droops to his left, lies end-on to the camera).
FALL_D = {0: (1.0, 0.0), 45: (-0.7071, 0.7071), 90: (0.0, 1.0), 135: (0.7071, 0.7071), 180: (1.0, 0.0),
          225: (0.7071, -0.7071), 270: (0.0, 1.0), 315: (0.7071, 0.7071)}
CORPSE_BACK = 5.0 * SC     # px the body lies behind the ground row, so the fallen staff lies clear in front of it
for _tw in (arg("--tweak") or "").split("/"):      # try-out only: --tweak "270:gy=-0.3;bk=-0.1,-0.3,0/225:fall=-0.7071,0.7071"
    if _tw:
        _deg, _kv = _tw.split(":")
        for _e in _kv.split(";"):
            _k, _v = _e.split("=")
            _v = [float(x) for x in _v.split(",")]
            if _k == "fall":
                FALL_D[int(_deg)] = tuple(_v)
            else:
                VIEW_TWEAK[int(_deg)][_k] = _v[0] if len(_v) == 1 else tuple(_v)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head and hat, on top of the torso (h_up in px)
        G=G_REST.copy(), A=A_REST.copy(),                            # staff: grip point, shaft direction (root space)
        lh=LH_REST.copy(),                                           # left hand target (torso space)
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.005, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.003, 0.0), m_lift=0.0,           # mantle
        beard=(0.0, 0.0),                                            # the beard's tip, sideways and fore-aft
        feet=((0.095, -0.145, 0.0, 8.0), (-0.095, -0.145, 0.0, -8.0)),   # x, y, z, toe-out (left, right)
        bk=(0.0, 0.0, 0.0), bk_tilt=BOOK_TILT, bk_open=BOOK_OPEN, leaf=0.0, bk_flare=0, bk_drop=0.0, bk_motes=-1,
        spin=0.0, c_bob=0, pulse=0, light=1.0, c_drop=0.0,           # the crystal
        burst=0.0, burst_r=0.0, sparks=0.0, glow=0.18, eyes=0, motes=0.0,
        sink=0.0, fall=0.0, slide=0.0, topple=0.0, limp=0.0, hat_off=0.0)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame         0     1      2      3      4      5      6     7
A_BZ = [0, -2, 0, 2, 2, 1, -1, 0]                      # px
A_PITCH = [0, 7, -3, -8, -6, -2, 2, 0]
A_YAW = [0, 8, 2, -6, -5, -2, 1, 0]
A_ROLL = [0, -2, 1, 2, 2, 1, -1, 0]
A_HPITCH = [0, 7, -6, -12, -9, -4, 2, 0]
A_HUP = [0, 0, -1, 0, 0, 0, 1, 0]
A_G = [None, (-0.390, -0.010, 0.470), (-0.420, -0.080, 0.690), (-0.430, -0.110, 0.810), (-0.430, -0.105, 0.800),
       (-0.425, -0.060, 0.690), (-0.410, -0.030, 0.490), None]
A_A = [None, (0.07, 0.20, 1.0), (-0.07, -0.02, 1.0), (-0.16, -0.12, 1.0), (-0.15, -0.11, 1.0), (-0.08, -0.05, 1.0),
       (-0.03, 0.02, 1.0), None]
A_LH = [None, (0.400, -0.040, 0.440), (0.430, -0.100, 0.500), (0.450, -0.160, 0.580), (0.450, -0.155, 0.570),
        (0.440, -0.110, 0.500), (0.420, -0.050, 0.420), None]
A_BK = [(0, 0, 0), (-0.020, 0.030, -0.020), (0.010, -0.020, 0.050), (0.020, -0.060, 0.110), (0.020, -0.055, 0.100),
        (0.010, -0.020, 0.050), (0.0, 0.0, -0.010), (0, 0, 0)]
A_BKOPEN = [BOOK_OPEN, 30, 14, 6, 8, 14, 22, BOOK_OPEN]
A_BKTILT = [BOOK_TILT, 22, 14, 8, 9, 14, 19, BOOK_TILT]
A_BKF = [0, 0, 1, 2, 2, 1, 0, 0]
A_LEAF = [0, 0, 0.28, 0.50, 0.74, 1.0, 0, 0]
A_FLARE = [0, -0.03, 0.03, 0.11, 0.09, 0.04, -0.02, 0]
A_MLIFT = [0, -0.2, 0.4, 1.0, 0.8, 0.4, -0.1, 0]
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [v * SC for v in (0, 0, 0, 9.5, 11.0, 13.0, 0, 0)]        # the burst's radius, then the ring of motes it leaves
A_SPARKS = [0, 0, 0, 0, 1.0, 2.0, 0, 0]
A_GLOW = [0.18, 0.12, 0.55, 1.0, 0.80, 0.50, 0.28, 0.18]
A_EYES = [0, 0, 1, 2, 2, 1, 0, 0]
A_PULSE = [0, 0, 1, 2, 2, 1, 0, 0]

W_BOB = [-1, -2, -1, 0, -1, -2, -1, 0]                 # px: sinks onto each step, rises over it
if SC != 1:                                            # larger: half again, still in whole pixels
    W_BOB = [-2, -3, -1, 0, -2, -3, -1, 0]
    A_BZ, A_HUP = [spx(v) for v in A_BZ], [spx(v) for v in A_HUP]

# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while he casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the hips up it IS the attack, frame for
# frame -- the same channels, staff, book, burst and motes -- and under it the robe and the boots take one whole walk
# cycle (the left foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the boots, the hem, and the row nothing may fall below); the finished picture
#     is then moved down by the bob. So the rays meet the upper body exactly as they do in the attack, and it comes
#     out as the attack's own pixels, a row or two lower on the frames the walk dips.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but shorter, and it reaches no farther forward than the boots stand in the cast. Nothing is reseated.
#   * The robe keeps the cast's flare and takes the walk's sway, knees and ripple on top of it; the walk's trail to
#     the rear (the hem swept back and lifted behind) is cut down, since he may as well be stepping back. The mantle
#     and the beard are upper body: they stay the cast's.
#   * The staff is the cast's. Where the cast has it planted (or less than the bob clear of the ground) it stays on
#     the ground and the hand slides down it; it comes down with the body by whole pixels only.
WA_BOB = [int(v) for v in arg("--wa-bob").split(",")] if arg("--wa-bob") else W_BOB
WA_TOP = max(WA_BOB)
WA_STEP = float(arg("--wa-step", 0.055))             # half the step's length (the walk's is 0.105)
WA_Y = -0.145 + WA_STEP                              # its middle: the leading boot comes down where the boots stand in the cast
WA_LIFT = float(arg("--wa-lift", 0.035))             # the free boot's lift (the walk's is 0.045)
WA_KNEE = 0.055 * WA_STEP / 0.105                    # the knee's push on the cloth, as the step is to the walk's
WA_TRAIL = float(arg("--wa-trail", 0.3))             # the share of the walk's rearward trail the robe keeps
WA_SWAY = float(arg("--wa-sway", 1.0))               # the share of the walk's sway (side to side, and the hem's swing)


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C.update(spin=90.0 * f / FRAMES, motes=ph / 3.0, f=int(f) % FRAMES)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the shoulders rise a pixel
        hat = [0, 0, 0, 1, 1, 1, 1, 0][f]                      # ... and the hat follows a frame late
        bkb = [0, 0, 0, 0, 1, 1, 1, 0][f]                      # the book floats on its own slow beat
        cb = [0, 1, 1, 1, 0, 0, 0, 0][f]
        if SC != 1:                                            # larger: two pixels, one at a time
            up, hat = [0, 1, 1, 2, 2, 1, 1, 0][f], [0, 0, 1, 1, 2, 2, 1, 1][f]
            bkb, cb = [0, 0, 0, 1, 2, 2, 1, 1][f], [0, 1, 2, 2, 1, 1, 0, 0][f]
        C.update(b=(0, 0, px_up(up)), h_up=hat - up, h_pitch=1.0 * math.sin((ph if SC == 1 else 0.0) - 1.2),
                 sway=(0.016 * math.sin(ph - 0.8), 0.008 * math.sin(ph - 1.6)), flut=(0.009, ph),
                 m_flut=(0.004, ph - 0.7), beard=(0.007 * math.sin(ph - 2.0), 0.0),
                 lh=LH_REST + (0, 0, px_up(bkb)), bk=(0, 0, px_up(bkb)), leaf=ease((f - 1.5) / 5.0), bk_motes=f,
                 rigid=SC != 1,                                    # (larger: head and hat go up and down as one picture)
                 c_bob=cb, pulse=([0, 0, 1, 2, 1, 0, 0, 0] if SC == 1 else [0, 0, 1, 2, 2, 1, 0, 0])[f])
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        bkb = [0, -1, -1, -1, 0, 0, 0, 0][f]
        cb = [0, 0, 1, 1, 0, 0, 1, 1][f]
        if SC != 1:
            bkb, cb = [0, -1, -2, -2, -1, 0, 0, 0][f], [0, 1, 2, 1, 0, 1, 2, 1][f]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.095, -0.105 * c - 0.05, 0.045 * max(0.0, -s), 8.0)
        fr = (-0.095, 0.105 * c - 0.05, 0.045 * max(0.0, s), -8.0)
        # the staff is a walking staff: planted at 0, the body walks past it, lifted and swung on 4..7
        gx = G_REST[0]
        if f < 4:
            foot = np.array([gx + 0.015, -0.085 + 0.120 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([gx + 0.015, 0.035 - 0.120 * ease(t), 0.060 * math.sin(math.pi * t)])
        G = np.array([gx, -0.030 + 0.018 * c, G_REST[2] + px_up(bob)])
        C.update(b=(0.010 * s, -0.006, px_up(bob)), pitch=4.0 + 1.5 * math.cos(2 * ph), yaw=5.0 * s, roll=2.2 * s,
                 h_yaw=-3.5 * s, h_pitch=-2.0 + 1.2 * math.cos(2 * ph), h_up=lag - bob, h_roll=-1.2 * s,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.020 * c, px_up(bkb)),
                 sway=(-0.020 * math.sin(ph - 0.7), 0.020 + 0.013 * math.cos(2 * ph - 0.6)),
                 knee=(0.055 * max(0.0, math.cos(ph - 0.5)), 0.055 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.014, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.009 * math.sin(ph - 0.9), 0.012 + 0.007 * math.cos(2 * ph - 0.9)), m_flut=(0.006, 2 * ph - 0.6),
                 m_lift=0.25 + 0.25 * math.cos(2 * ph - 1.4),
                 beard=(0.012 * math.sin(ph - 1.0), 0.010 * math.cos(2 * ph - 0.8)),
                 bk=(0.0, 0.015 * c, px_up(bkb)), feet=(fl, fr), c_bob=cb)
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], roll=A_ROLL[i],
                 h_pitch=A_HPITCH[i], h_up=A_HUP[i],
                 G=G_REST if A_G[i] is None else np.array(A_G[i]), A=A_REST if A_A[i] is None else unitv(A_A[i]),
                 lh=LH_REST if A_LH[i] is None else np.array(A_LH[i]),
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.006 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 m_lift=A_MLIFT[i], m_flut=(0.004 + 0.008 * A_MLIFT[i], ph * 2),
                 beard=(0.0, -0.030 * A_MLIFT[i]),
                 bk=A_BK[i], bk_open=A_BKOPEN[i], bk_tilt=A_BKTILT[i], bk_flare=A_BKF[i], leaf=A_LEAF[i],
                 burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i],
                 glow=A_GLOW[i], eyes=A_EYES[i], pulse=A_PULSE[i])
        thr = VIEW_TWEAK[view_deg].get("thrust")
        if thr is not None:  # (outward, forward): how much of the thrust this view keeps each way (the lift is raise_'s)
            C["G"] = G_REST + (np.array(C["G"]) - G_REST) * (thr[0], thr[1], 1.0)
            C["A"] = unitv(A_REST + (C["A"] - A_REST) * (thr[0], thr[1], 1.0))
    elif anim == "walk_attack":  # the cast, frame for frame, with the walk's robe and boots under it (THE WALKING CAST)
        i = int(f) % FRAMES
        C = channels("attack", i, view_deg)
        up = WA_TOP - WA_BOB[i]                         # px the body is down on this frame = px the ground is raised as it is cast
        z0 = px_up(up)
        sx, sy = C["sway"]
        C.update(ground=up,
                 feet=((0.095, WA_Y - WA_STEP * c, z0 + WA_LIFT * max(0.0, -s), 8.0),
                       (-0.095, WA_Y + WA_STEP * c, z0 + WA_LIFT * max(0.0, s), -8.0)),
                 sway=(sx - WA_SWAY * 0.020 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.020 + WA_SWAY * 0.013 * math.cos(2 * ph - 0.6)),
                 knee=(WA_KNEE * max(0.0, math.cos(ph - 0.5)), WA_KNEE * max(0.0, -math.cos(ph - 0.5))),
                 flut=(max(C["flut"][0], 0.012), 2 * ph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    elif anim == "death":
        # struck (1), the knees go (2), he topples (3, 4), hits the ground (5), lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        if i == 7:               # settled: the last two frames are one and the same
            return channels("death", 6, view_deg)
        fall = [0, 0, 0.10, 0.42, 0.84, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        C.update(fall=fall, sink=[0, 0.1, 0.75, 1, 1, 1, 1, 1][i],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i], px_up(spx([0, 1, 0, 0, 0, 0, 0, 0][i]))),
                 pitch=[0, -10, 4, 0, 0, 0, 0, 0][i] - HUNCH * lie, roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -14, 6, 4, 0, 0, 0, 0][i],
                 limp=[0, 0.3, 0.7, 1, 1, 1, 1, 1][i], topple=[0, 0.04, 0.28, 0.62, 0.93, 1.0, 1.0, 1.0][i],
                 hat_off=[0, 0, 0.10, 0.45, 0.85, 1.0, 1.0, 1.0][i],
                 lh=LH_REST + [(0, 0, 0), (0.04, -0.03, 0.14), (0.03, 0.0, 0.05), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
                               (0, 0, 0)][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0, 0][i], flut=(0.005, ph * 2),
                 light=[1, 1, 0.6, 0.3, 0, 0, 0, 0][i], pulse=[0, 2, 1, 0, 0, 0, 0, 0][i],
                 glow=[0.18, 0.4, 0.1, 0, 0, 0, 0, 0][i], c_drop=[0, 0, 0, 0.30, 0.80, 1.0, 1.0, 1.0][i],
                 spin=[0, 11, 22, 50, 95, 120, 120, 120][i],
                 bk=[(0, 0, 0), (0.02, 0.02, 0.04), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)][i],
                 bk_drop=[0, 0, 0.15, 0.55, 0.95, 1.0, 1.0, 1.0][i],
                 motes=None if i >= 2 else ph / 3.0, eyes=[0, 2, 0, -1, -1, -1, -1, -1][i])
    return C


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    tw = VIEW_TWEAK[view_deg]
    gnd = int(C.get("ground", 0))                       # the walking cast: the ground is this many px higher as the frame is cast
    ROOT = R4(rot("z", view_deg))
    Ri = ROOT[:3, :3].T
    sink = C["sink"]
    bz = C["b"][2] - 0.170 * ease(sink)                 # the knees go: the body drops inside the robe
    B = (T((C["b"][0], C["b"][1], bz)) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = ((B @ T(NECK + (0, 0, px_up(C["h_up"]))) if not C.get("rigid") else T((0, 0, px_up(C["h_up"]))) @ B @ T(NECK))
         @ R4(ypr(C["h_yaw"] + tw["h_yaw"] * (1.0 - min(abs(C["fall"]), 1.0)), C["h_pitch"] - HUNCH, C["h_roll"])) @ T(-NECK))
    # the hat is big and sits loose: when he nods it does not tip all the way with him (nor bare the back of his head)
    nod = 0.65 * (max(C["h_pitch"], 0.0) + max(C["pitch"], 0.0)) * (1.0 - min(C["fall"], 1.0))
    HATM = H @ T(HAT_O) @ R4(ypr(0.0, HAT_PITCH - nod - 9.0 * C["hat_off"], HAT_ROLL + 13.0 * C["hat_off"]))   # knocked askew
    M = {"torso": B, "head": H, "hat": HATM}
    # the staff
    G = np.array(C["G"], dtype=float) * (tw["reach"], 1, 1) + (0, tw["gy"], tw.get("gz", 0.0))
    G[2] = G_REST[2] + (G[2] - G_REST[2]) * (tw["raise_"] if G[2] > G_REST[2] else 1.0)
    A = unitv(C["A"])
    Gh = G.copy()                                       # where the right hand is
    if C["topple"] > 0:  # the staff topples to its own side of the picture and lies just behind the ground line
        gw = ROOT[:3, :3] @ G
        side = -1.0 if gw[0] < 0 else 1.0
        t = ease(C["topple"])
        G = lerp(G, Ri @ np.array([side * 0.02 + tw.get("lie_x", 0.0), -0.27, 0.050]), t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ri @ unitv((side * 0.93, 0.26, 0.045)), t ** 1.5) + (0, 0, 0.35 * math.sin(math.pi * t)))
    lh = xform(B, C["lh"] + np.array(tw["bk"]) + np.array(tw.get("lh", (0.0, 0.0, 0.0))))
    if C["limp"] > 0:
        Gh = lerp(Gh, xform(B, RH_LIMP), ease(C["limp"]))
        lh = lerp(lh, xform(B, LH_LIMP), ease(C["limp"]))
    for name, sho, tgt, hand in (("arm_r", SHO * (-1, 1, 1), Gh, "hand_r"), ("arm_l", SHO, lh, "hand_l")):
        s0 = xform(B, sho)
        d = tgt - s0
        L = float(np.linalg.norm(d))
        if L > 0.36:         # an arm is only so long: the hand stops short
            tgt, d, L = s0 + d * (0.36 / L), d * (0.36 / L), 0.36
        Rm = aim((0, 0, -1), (0, -1, 0), d, (0, -1, 0.3))
        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((L - 0.050) / ARM_L0, 0.50), 1.8), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
    # the staff's foot never sinks into the ground, nor below the cell's ground row
    foot = xform(ROOT, G - A * STAFF_BELOW)
    need = max(-foot[2], ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV), 0.0)
    G = G + (0, 0, need)
    if gnd:                  # ... nor into the raised one: it comes down with the body by whole pixels, as far as it is clear
        clear = need - max(-foot[2], ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV))
        G = G + (0, 0, px_up(gnd - min(int(clear / PXZ + 1e-6), gnd)))
    Rs = aim((0, 0, 1), (0, -1, 0), A, (0, -1, 0))
    M["staff"] = T(G) @ R4(Rs)
    # the crystal floats in the crescent and turns; when the light goes out it drops
    cpos = G + A * CRYSTAL_Z + (0, 0, px_up(C["c_bob"]))
    Rc = Rs @ rot("z", C["spin"])
    if C["c_drop"] > 0:
        t = ease(C["c_drop"])
        gpt = G + A * (CRYSTAL_Z + 0.16)
        gpt[2] = _CR_W * 0.75
        cpos = lerp(cpos, gpt, t) + (0, 0, 0.06 * math.sin(math.pi * t))
        Rc = rot("z", C["spin"]) @ rot("x", 90.0 * t) @ Rs
    M["crystal"] = T(cpos) @ R4(Rc)
    # the grimoire: floats by the left hand; in death it shuts and drops flat
    bd = ease(C["bk_drop"])
    bpos = xform(B, BOOK_POS) - (0, 0, bz) + np.array(C["bk"], dtype=float) + np.array(tw["bk"], dtype=float)
    if bd > 0:
        land = Ri @ np.array(tuple(tw.get("bk_land", (0.0, 0.0))) + (0.0,))     # picture space: where it comes to rest
        gpos = np.array([bpos[0] + land[0], bpos[1] + land[1], BK_P + BK_T + 0.006])
        bpos = lerp(bpos, gpos, bd) + (0, 0, 0.05 * math.sin(math.pi * bd) * (1 - bd))
    opn = C["bk_open"] + (88.0 - C["bk_open"]) * bd
    MB = (T(bpos) @ R4(rot("z", BOOK_YAW + tw.get("byaw", 0.0) * (1.0 - bd) + 55.0 * bd)) @ R4(rot("y", 90.0 * bd)) @ R4(rot("x", -C["bk_tilt"] * (1.0 - bd))))
    M["book_r"] = MB @ R4(rot("z", -opn))
    M["book_l"] = MB @ R4(rot("z", opn))
    M["spine"] = MB
    lf = -opn - (180.0 - 2 * opn) * C["leaf"] if bd == 0 else -90.0
    M["leaf"] = MB @ R4(rot("z", lf))
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe))

    fall = C["fall"]
    Fa = np.eye(4)
    lie = 0.0
    if fall != 0:            # the whole body goes over about the edge of its hem, and lies ACROSS the picture
        dv = np.array(FALL_D[view_deg] + (0.0,))
        lie = ease(min(fall, 1.0))
        ang = math.radians(90.0 * lie + (4.0 if fall > 1.0 else 0.0))
        k = np.cross([0.0, 0.0, 1.0], dv)
        Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Rf = np.eye(3) + math.sin(ang) * Kx + (1 - math.cos(ang)) * (Kx @ Kx)
        piv = dv * 0.20
        Fa = T(piv) @ R4(Rf) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n == "skirt":
            V = p["V"]
            w = np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1) ** 1.3         # 1 at the belt, 0 on the ground
            low = (1.0 - np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
            Pv = V + w[:, None] * (xform(T((0, 0, -px_up(gnd))) @ B if gnd else B, V) - V)    # (the body's dip, see below)
            amp, fph = C["flut"]
            Pv[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            Pv[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph * 1.0 + 0.8))
            Pv[:, :2] *= (1.0 + low * C["flare"] + 0.55 * ease(sink) * w * (1.0 - w))[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):   # a knee pushes the cloth out in front
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.19) / 0.13) ** 2)
                Pv[:, 1] -= k * bump
                Pv[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            Pv[:, 2] += low * back * C["lift"] * 0.028
            Pv[:, 2] = np.maximum(Pv[:, 2], 0.004)
            if gnd:          # the robe of a body that is gnd px down, on a ground that is gnd px up: its belt is the cast's
                Pv[:, 2] += px_up(gnd)
            Vr = Pv
        elif n == "mantle":
            V = p["V"].copy()
            e = MA_V ** 2
            amp, fph = C["m_flut"]
            V[:, 0] += e * (C["m_lag"][0] + amp * np.sin(4 * MA_A + fph))
            V[:, 1] += e * (C["m_lag"][1] + amp * np.cos(3 * MA_A + fph))
            V[:, 2] += e * (C["m_lift"] * 0.030 + amp * 0.8 * np.sin(5 * MA_A + fph + 1.0))
            V[:, :2] *= (1.0 + e * C["m_lift"] * 0.08)[:, None]
            Vr = xform(B, V)
        elif n == "beard":
            V = p["V"].copy()
            w = np.clip((0.700 - V[:, 2]) / 0.36, 0, 1) ** 1.5
            V[:, 0] += w * C["beard"][0]
            V[:, 1] += w * C["beard"][1]
            Vr = xform(H, V)
        elif n == "leaf":
            V = p["V"].copy()        # a turning page bellies out
            t = C["leaf"]
            V[:, 1] -= 0.030 * math.sin(math.pi * t) * np.sin(math.pi * np.clip(V[:, 0] / BK_W, 0, 1))
            Vr = xform(M["leaf"], V)
        else:
            Vr = xform(M[p["m"]], p["V"])
        g = GROUPS[p["group"]]
        if fall != 0 and g not in ("staff", "crystal", "book", "leaf"):
            Vr = xform(Fa, Vr)
            if g in HATG:            # the hat stays on, but it cannot lie flat: its brim props the crown up off the ground
                hc = xform(Fa @ H, HEAD_C)
                a2 = math.radians(-40.0 * lie)
                Vr = xform(T(hc) @ R4(np.eye(3) + math.sin(a2) * Kx + (1 - math.cos(a2)) * (Kx @ Kx)) @ T(-hc), Vr)
            else:                    # ... and the cloth settles: a lying robe is flatter than a standing one is wide
                Vr[:, 2] = np.maximum(Vr[:, 2] * (1.0 - (0.34 if n in ("skirt", "mantle") else 0.14) * lie), 0.006)
        elif g in ("book", "leaf", "crystal", "staff"):
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004 + px_up(gnd) if gnd else 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    if fall != 0:
        hs = slice(PARTS[PN["brim"]]["off"], PARTS[PN["jewel"]]["off"] + len(PARTS[PN["jewel"]]["V"]))
        W[hs, 2] += max(0.006 - float(W[hs, 2].min()), 0.0)
    fell = FELL_V
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if fall != 0:            # a body lies where it fell: moved whole (never squashed) to lie centred, a little behind the staff
        t = ease(min(fall / 0.6, 1.0))
        lo = float(over[fell].min()) - CORPSE_BACK * lie / S_PX
        W[fell, 1] -= (lo if lo < 0 else lo * t) / math.sin(ELEV)
        W[fell, 0] -= 0.5 * float(W[fell, 0].min() + W[fell, 0].max()) * t
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    if gnd:
        over = over - gnd / S_PX
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Fw = ROOT @ Fa
    HB, BB = Fw @ H, Fw @ B
    BKW = ROOT @ MB
    motes = []
    if C["motes"] is not None:      # three gold motes on one tilted orbit
        for k in range(3):
            a = C["motes"] + k * 2 * math.pi / 3
            motes.append(xform(ROOT, np.array([0.44 * math.cos(a), 0.36 * math.sin(a), 0.50 + 0.13 * math.sin(a + 0.9)])))
    belt = PARTS[PN["belt"]]
    return dict(W=W, C=C, belt_row=float(project(W[belt["off"]:belt["off"] + len(belt["V"])])[:, 1].max()),
                eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]), crystal=xform(ROOT, cpos),
                book=xform(BKW, np.zeros(3)), book_top=xform(BKW, (0.0, -0.06, BK_H / 2 + 0.02)),
                book_n=BKW[:3, :3] @ np.array([0, -1.0, 0]), motes=motes)


# ---- the fit: in the se still the hat's tip lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    ext, top = 0.0, 0.0
    for _, deg in FIT_DIRS:          # the tallest of the five right-hand views sets the scale (the left views were added later
        # and must not move it: s, se, e, ne and n stay byte for byte what they were)
        W = pose("idle", 0, deg)["W"]
        e_ = float((W @ UPV).max() - (W @ UPV).min())
        if e_ > ext:
            ext, top = e_, float((W @ UPV).max())
    S_PX = float(arg("--scale", (72 - 0.1 - (TOP_ROW + 1 + 0.35)) / ext)) * SC
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[{UNIT}] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
    reg = decals(TPART[idx[hi]], REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None],
                 ATTR[tri[:, 0]] * b0 + ATTR[tri[:, 1]] * b1 + ATTR[tri[:, 2]] * b2, reg)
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


def crumbs(m, solid, n):
    """The bits of m, joined over the corners, that are smaller than n pixels and touch no outline."""
    out, seen = np.zeros_like(m), np.zeros_like(m)
    for y0_, x0_ in zip(*np.nonzero(m)):
        if seen[y0_, x0_]:
            continue
        bit, todo = [], [(y0_, x0_)]
        seen[y0_, x0_] = True
        while todo:
            y_, x_ = todo.pop()
            bit.append((y_, x_))
            for dy, dx in N8:
                b_ = (y_ + dy, x_ + dx)
                if m[b_] and not seen[b_]:
                    seen[b_] = True
                    todo.append(b_)
        if len(bit) < n and all(solid[y_ + dy, x_ + dx] for y_, x_ in bit for dy, dx in N8):
            for b_ in bit:
                out[b_] = True
    return out


LINE_GAP = 0.055
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("arm_l", "hand_l"), ("staff", "hand_r"), ("staff", "crystal"),
               ("head", "beard"), ("book", "leaf")):
    _gap(_a, _b, 9.0)
for _far in ("torso", "skirt", "arm_r", "arm_l"):
    _gap(_far, "mantle", 0.014, both=False)     # the mantle's edge always draws
_gap("mantle", "beard", 0.030, both=False)
_gap("torso", "beard", 0.030, both=False)
_gap("skirt", "beard", 0.030, both=False)
_gap("head", "hat", 0.020, both=False)          # the brim's shadow on the face
_gap("beard", "hat", 0.030, both=False)
_gap("hat", "crown", 0.030, both=False)         # the crown stands clear of the brim behind it
_gap("crown", "hat", 9.0, both=False)
for _arm in ("arm_l", "arm_r"):
    _gap("skirt", _arm, 0.035, both=False)
    _gap("torso", _arm, 0.035, both=False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_CRYSTAL, G_STAFF, G_BOOK, G_LEAF, G_HEAD = _gi("crystal"), _gi("staff"), _gi("book"), _gi("leaf"), _gi("head")
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5


def fx_layer(P):
    """The light: the cast's burst and what it leaves, the runes that rise from the book.
    -> (glow, plain): palette-index maps (-1 nothing). `glow` gets a hard halo, `plain` does not."""
    C = P["C"]
    glow = np.full((CELL, CELL), -1, dtype=np.int64)
    plain = np.full((CELL, CELL), -1, dtype=np.int64)
    bx_, by_ = project(P["crystal"])
    cx, cy = math.floor(bx_) + 0.5, math.floor(by_) + 0.5
    if C["burst"] > 0:       # a four-rayed star of gold round a white heart, inside a ring of blue
        dx, dy = _XC - cx, _YC - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        R = C["burst_r"]
        star = R * np.maximum(0.46 + 0.54 * np.abs(np.cos(2 * th)) ** 7, 0.46 + 0.26 * np.abs(np.sin(2 * th)) ** 7)
        glow[np.abs(r - 0.80 * R) < 0.75 * SC] = C_FX["blue"]
        glow[r < star] = C_FX["gold"]
        glow[r < star * 0.60] = C_FX["core"]
    if C["sparks"] > 0:      # what the burst leaves: motes flung outwards, each a small hard cross, then a dash
        late = C["sparks"] > 1.5
        rad = C["burst_r"]
        for k in range(8):
            if late and k % 2:
                continue
            a = 0.39 + k * 2 * math.pi / 8
            sx, sy = int(math.floor(cx + rad * math.cos(a))), int(math.floor(cy - rad * math.sin(a) * 0.92 - (spx(2) if late else 0)))
            hot = C_FX["gold"] if k % 4 < 2 else C_FX["blue"]
            shape = ((0, 0, hot), (0, -1, hot)) if late else ((0, 0, C_FX["core"]), (1, 0, hot), (-1, 0, hot), (0, 1, hot), (0, -1, hot))
            if SC != 1:      # larger: a cross with a square heart, then a longer dash
                shape = (((0, 0, hot), (0, 1, hot), (0, -1, hot)) if late else
                         tuple((x_, y_, C_FX["core"]) for x_ in (0, 1) for y_ in (0, 1))
                         + tuple((x_, y_, hot) for x_, y_ in ((-1, 0), (-1, 1), (2, 0), (2, 1), (0, -1), (1, -1), (0, 2), (1, 2))))
            for dx_, dy_, col in shape:
                x_, y_ = sx + dx_, sy + dy_
                if 3 <= x_ < CELL - 3 and 3 <= y_ < CELL - 3:
                    (plain if late else glow)[y_, x_] = col
    tx, ty = (int(math.floor(v)) for v in project(P["book_top"]))
    put = lambda m, x_, y_, col: m.__setitem__((y_, x_), col) if (2 <= x_ < CELL - 2 and 2 <= y_ < CELL - 2) else None
    if C["bk_flare"] > 0:    # the page is ripped out: its runes fly up off the book
        f = C["f"]
        pts = {2: [(-1, -1, "blue"), (1, -2, "gold")],
               3: [(-3, -2, "gold"), (0, -4, "core"), (2, -2, "blue"), (-1, -6, "gold"), (3, -5, "blue")],
               4: [(-4, -4, "gold"), (0, -7, "gold"), (3, -4, "blue"), (-2, -9, "blue"), (4, -8, "gold")],
               5: [(-5, -7, "gold2"), (1, -10, "blue"), (4, -7, "halo")]}.get(f, [])
        for dx_, dy_, nm in pts:
            for k_ in (0,) if SC == 1 else (0, 1):               # larger: each rune is two pixels tall
                put(glow if f in (3, 4) and nm != "blue" else plain, tx + spx(dx_), ty + spx(dy_) + k_, C_FX[nm])
    if C["bk_motes"] >= 0:   # idle: two motes of the grimoire's light drift up off the pages, one after the other
        for k, nm in ((0, "blue"), (4, "gold")):
            g = (C["bk_motes"] + k) % FRAMES
            if SC != 1 and g < 6:                                # larger: a mote and its tail, higher up
                x_, y_ = tx + (-3 if k else 2) + [0, 0, 1, 1, 0, 0][g], ty - 2 - [0, 1, 3, 4, 6, 7][g]
                put(plain, x_, y_, C_FX[nm] if g < 5 else C_FX["halo"])
                if g < 5:
                    put(plain, x_, y_ + 1, C_FX[nm])
            elif g < 6:
                put(plain, tx + (-2 if k else 1) + [0, 0, 1, 1, 0, 0][g], ty - 1 - g, C_FX[nm] if g < 5 else C_FX["halo"])
    return glow, plain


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
        fresh = np.isin(B["grp"], (G_HEAD, _gi("hat"), _gi("crown"))) & bool(C.get("rigid"))
        if fresh.any():      # what moves in whole pixels is read afresh: then it is the still's own picture in every frame, the
            # stars on the hat and all. Held to the last frame's, which stands a pixel off, its tones would swim.
            solid, reg = np.where(fresh, cov >= A_CUT, solid), np.where(fresh, B["reg"], reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)
    g = B["grp"]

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
        tone = np.where(keep & ~fresh, pt, tone)
    # the crystal lights what faces it
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["crystal"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.60) ** 2)
        lift = solid & (e > 0.20) & (g != G_CRYSTAL)
        glow = solid & (e > 0.42) & REG_RIM[r]
        tone = np.where(lift, np.minimum(tone + 1, 2), tone)
    if C["bk_flare"] >= 2:       # the open pages blaze
        tone = np.where((reg == RI["page"]), 2, tone)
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

    # cloth has a fourth, deepest tone: in cast shadow where it also turns from the key, and where it faces right away
    dthr = T_DEEP if prev is None else np.where(fresh, T_DEEP, np.where(prev["deep"], T_DEEP + T_HYST, T_DEEP - T_HYST))
    deep = solid & REG_RIM[r] & ((v < dthr) | ((B["shad"] > 0.5) & (v < dthr + 0.70) & CAST_ON))
    deep &= sum(shifted(deep, dy, dx, False).astype(int) for dy, dx in N4) >= 1

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    img[deep] = C_DEEP
    img[glow] = REG_COL[r[glow], 3]
    cry = solid & (reg == RI["crystal"])
    lit_c = C["light"] >= 0.5
    if not lit_c:
        img[cry] = DEAD_COL[tone[cry]]
    if C["burst"] >= 1.0:        # the hit: the crystal itself goes white
        img[cry] = REG_COL[RI["crystal"], 3]
    if C["bk_flare"] >= 1:       # the script on the pages burns gold
        img[solid & (reg == RI["ink"])] = C_FX["gold"]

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
    hold = 1.0 if prev is None else np.where(prev["line"] & ~fresh, 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    if SC != 1:                  # a crumb of line where a sleeve's top just breaks through the mantle is no line
        line &= ~crumbs(line, solid, 4)
    img[line] = C_OUT

    # ---- stamps: the eyes under the brim (a rigid pair on one pixel row)
    if P["head_fwd"] @ VIEW > -0.3 and C["eyes"] >= 0:
        pe = [project(e) for e in P["eyes"]]
        iy = int(math.floor(0.5 * (pe[0][1] + pe[1][1])))
        if "--debug-eyes" in ARGV:
            ix_ = int(math.floor(0.5 * (pe[0][0] + pe[1][0])))
            print("eyes", [tuple(np.round(p_, 1)) for p_ in pe], "column", ix_, [(y_, REGIONS[reg[y_, ix_]][0] if solid[y_, ix_] else "-",
                  GROUPS[g[y_, ix_]], bool(line[y_, ix_])) for y_ in range(iy - 3, iy + 5)],
                  "eye cols", [(REGIONS[reg[iy, int(math.floor(p_[0]))]][0], round(float(B["dep"][iy, int(math.floor(p_[0]))]), 3),
                                round(float(6.0 - e_ @ VIEW), 3)) for p_, e_ in zip(pe, P["eyes"])])
        for e, (ex, _) in zip(P["eyes"], pe):
            ix = int(math.floor(ex))
            kd = 6.0 - e @ VIEW
            if 1 < ix < CELL - 1 and 1 < iy < CELL - 1 and solid[iy, ix] and reg[iy, ix] == RI["skin"] and g[iy, ix] == G_HEAD \
                    and kd < B["dep"][iy, ix] + 0.035:
                img[iy, ix] = C_OUT if C["eyes"] == 0 else (C_FX["blue"] if C["eyes"] == 1 else C_FX["core"])
                if SC != 1 and reg[iy + 1, ix] == RI["skin"]:       # larger: an eye is two pixels tall
                    img[iy + 1, ix] = img[iy, ix]

    # ---- the light, behind the figure; its hard halo; then the outline over everything
    fl, plain = fx_layer(P)
    fl[solid] = -1
    plain[solid] = -1
    ringm = ~solid & grow(solid)
    halo = (fl < 0) & grow(fl >= 0) & ~solid & ~ringm
    img[plain >= 0] = plain[plain >= 0]
    img[fl >= 0] = fl[fl >= 0]
    img[halo] = C_FX["halo"]
    img[ringm] = C_OUT
    # the crystal is its own lamp: its outline is light, not line; it swells on the pulse
    if lit_c:
        cring = ringm & grow(cry)
        img[cring] = C_FX["halo"]
        if C["pulse"] >= 1 or SC != 1:           # (larger: the glow is a ring wider)
            c2 = ~solid & ~ringm & grow(cring) & (img < 0)
            img[c2] = C_FX["halo2"]
            if C["pulse"] >= 1 and SC != 1:
                img[c2] = C_FX["halo"]
                img[~solid & ~ringm & grow(c2) & (img < 0)] = C_FX["halo2"]
        if C["pulse"] >= 2 and cry.any():        # ... and throws a four-pointed glint
            ys_, xs_ = np.nonzero(cry)
            my, mx = int(round(ys_.mean())), int(round(xs_.mean()))
            for dy, dx, n_ in ((-1, 0, my - ys_.min()), (1, 0, ys_.max() - my), (0, -1, mx - xs_.min()), (0, 1, xs_.max() - mx)):
                for k in (2, 3) if SC == 1 else (2, 3, 4):
                    y_, x_ = my + dy * (n_ + k), mx + dx * (n_ + k)
                    if 1 <= y_ < CELL - 1 and 1 <= x_ < CELL - 1 and not solid[y_, x_] and (k == 2 or not ringm[y_, x_]):
                        img[y_, x_] = C_FX["blue"] if k == 2 or k == 3 and SC != 1 else C_FX["halo"]
    # the motes that circle him: a gold point in a cross of blue, in front of him or behind
    for m in P["motes"]:
        mx, my = (int(math.floor(v)) for v in project(m))
        kd = 6.0 - m @ VIEW
        cross = ((0, 0, C_FX["gold"]), (-1, 0, C_FX["halo"]), (1, 0, C_FX["halo"]), (0, -1, C_FX["halo"]), (0, 1, C_FX["halo"]))
        if SC != 1:          # larger: a square heart of four
            cross = tuple((y_, x_, C_FX["gold"]) for y_ in (0, 1) for x_ in (0, 1)) + tuple(
                (y_, x_, C_FX["halo"]) for y_, x_ in ((-1, 0), (-1, 1), (2, 0), (2, 1), (0, -1), (1, -1), (0, 2), (1, 2)))
        for dy, dx, col in cross:
            y_, x_ = my + dy, mx + dx
            if 2 <= y_ < CELL - 2 and 2 <= x_ < CELL - 2 and ((not solid[y_, x_] and not ringm[y_, x_]) or kd < B["dep"][y_, x_]
                                                                or (ringm[y_, x_] and col == C_FX["gold"])):
                if col == C_FX["gold"] or img[y_, x_] < 0 or (solid[y_, x_] and kd < B["dep"][y_, x_]):
                    img[y_, x_] = col
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    mote_map = np.zeros(solid.shape)
    for m in P["motes"]:
        mx, my = (int(math.floor(v)) for v in project(m))
        if 0 <= my < CELL and 0 <= mx < CELL:
            mote_map[my, mx] = 1.0
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], (fl[..., None] + 1.0) / 8.0,
                          (plain[..., None] + 1.0) / 8.0, mote_map[..., None],
                          np.full(solid.shape + (1,), C["glow"] + C["eyes"] + C["pulse"] + C["light"] + C["bk_flare"])], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, deep=deep), ref


# ---------------------------------------------------------------- image i/o ---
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



def scale_nn(a, w, h):
    """Nearest-neighbour resample of an image array."""
    ys = np.minimum((np.arange(h) + 0.5) * a.shape[0] / h, a.shape[0] - 1).astype(int)
    xs = np.minimum((np.arange(w) + 0.5) * a.shape[1] / w, a.shape[1] - 1).astype(int)
    return a[ys][:, xs]


def over(bg_rgb, c, opacity=1.0):
    """Sprite c (RGBA) over a flat colour -> RGBA opaque."""
    a = c[..., 3:4].astype(np.float32) / 255 * opacity
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg_rgb), np.float32) * (1 - a)
    return np.concatenate([rgb + 0.5, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


# -------------------------------------------------------------------- render --
cells, refs, upper, staffm, beltrow, att_state, bootpx = {}, {}, {}, {}, {}, {}, {}
G_LOWER = [_gi(g_) for g_ in ("skirt", "foot_l", "foot_r")]
WA_STATE = arg("--wa-state", "mix")      # try-out: what a walking-cast frame's shading is seeded with (own | attack | mix)
_ST_FILL = dict(solid=False, reg=-1, tone=0, line=False, deep=False)


def wa_seed(dname, f, own, P):
    """The shading state a walking-cast frame starts from. Above the belt: the state the ATTACK's frame started from
    (the buffers there are the attack's, so the pixels come out the attack's). Below it: this clip's own last frame,
    moved by the change in the bob, so that the robe's hem and the boots are steadied where they stand on the ground."""
    att = att_state.get((dname, f - 1)) if f > 0 else None
    if WA_STATE == "own" or (dname, 0) not in att_state:
        return own
    if WA_STATE == "attack" or att is None or own is None:
        return att
    dy = (WA_TOP - WA_BOB[f - 1]) - (WA_TOP - WA_BOB[f])
    top = (_YY < int(math.floor(P["belt_row"])))
    return {k: np.where(top, att[k], shifted(own[k], dy, 0, _ST_FILL[k])) for k in _ST_FILL}

AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = -1e5
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    if SC != 1:              # larger, a stirring hem would leave the ground row for a frame: seated a little deeper, what goes below it is flattened
        AY = AY_VIEW[dname] = AY + 0.4
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            if arg("--dump") == f"{dname}:{anim}:{f}":
                Bd = bufs[f][0]
                print("groups:", {i: g_ for i, g_ in enumerate(GROUPS)})
                for y_ in range(20, 73) if SC == 1 else range(CELL):
                    print("%2d " % y_ + "".join("." if Bd["cov"][y_, x_] <= 0 else "0123456789abcdefghijklmnop"[Bd["grp"][y_, x_]] for x_ in (range(8, 72) if SC == 1 else range(CELL)))
                          + "  " + "".join("." if Bd["cov"][y_, x_] <= 0 else REGIONS[Bd["reg"][y_, x_]][0][0] for x_ in (range(8, 72) if SC == 1 else range(CELL))))
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if anim == "walk_attack":
                    state = wa_seed(dname, f, state, bufs[f][1])
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                if SC != 1:          # larger, the still is the still: the cast starts from it and ends on it, and he falls from it
                    if anim == "idle" and f == 0:
                        first_ = (img, state, ref)
                    elif (anim, f) in (("attack", 0), ("attack", 7), ("death", 0)) and (dname, "idle", 0) in cells:
                        img, state, ref = first_
                bootpx[(dname, anim, f)] = int((state["solid"] & np.isin(bufs[f][0]["grp"], G_LOWER[1:])).sum())
                if anim in ("attack", "walk_attack"):
                    up_ = state["solid"] & ~np.isin(bufs[f][0]["grp"], G_LOWER)      # what is not robe or boot
                    st_ = state["solid"] & np.isin(bufs[f][0]["grp"], (G_STAFF, G_CRYSTAL))
                    if anim == "attack":
                        att_state[(dname, f)] = state
                    else:                       # cast with the ground raised: the picture goes down by the bob
                        gnd_ = int(bufs[f][1]["C"]["ground"])
                        img, ref, up_, st_ = (shifted(img, gnd_, 0, -1), shifted(ref, gnd_, 0, 0.0), shifted(up_, gnd_, 0, False),
                                              shifted(st_, gnd_, 0, False))
                    upper[(dname, anim, f)] = up_
                    staffm[(dname, anim, f)] = st_
                    beltrow[(dname, anim, f)] = bufs[f][1]["belt_row"]
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
        if anim == "death" and not QUICK:           # settled means settled: not one pixel moves in the last step
            cells[(dname, anim, 7)] = cells[(dname, anim, 6)].copy()
            refs[(dname, anim, 7)] = refs[(dname, anim, 6)]
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[{UNIT}] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
if not PARTIAL and SC == 1:      # the roster's master palette = the union of every still's colours
    master = set()
    n_st = 0
    for fn_ in sorted(os.listdir(PIX)):
        if fn_.endswith(".png") and not any(fn_.endswith(s_) for s_ in ("_idle.png", "_walk.png", "_attack.png", "_death.png")):
            im_ = load_rgba(os.path.join(PIX, fn_))
            if im_.shape[:2] == (CELL, CELL):
                n_st += 1
                master |= {"%02x%02x%02x" % tuple(c_) for c_ in np.unique(im_[im_[..., 3] > 0][:, :3], axis=0).tolist()}
    out_ = [c_ for c_ in used if c_ not in master]
    print(f"[{UNIT}] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[{UNIT}] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells and os.path.exists(os.path.join(PIX, f"{UNIT}_{d_}.png")):      # (the old picture: archived since)
        cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
        cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
        ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
        print(f"[{UNIT}] {d_}: base sprite rows {cy_.min()}..{cy_.max()} cols {cx_.min()}..{cx_.max()} = "
              f"{cy_.max() - cy_.min() + 1} x {cx_.max() - cx_.min() + 1}; new rows {ny_.min()}..{ny_.max()} cols "
              f"{nx_.min()}..{nx_.max()} = {ny_.max() - ny_.min() + 1} x {nx_.max() - nx_.min() + 1}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        print(f"[{UNIT}] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}  ({ys.max() - ys.min() + 1} px tall)")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    if m < 2 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[{UNIT}] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"[{UNIT}] smallest cell margin in {anim}: {m} px ({where})")
# no popping: where the staff, crystal, book and both hands are (sprite px) at the joins between the clips
for dname, deg in DIRS:
    def _where(anim, f):
        Wp = pose(anim, f, deg)["W"]
        out = []
        for nm in ("shaft", "crystal", "spine", "hand_r", "hand_l"):
            p_ = PARTS[PN[nm]]
            c_ = Wp[p_["off"]:p_["off"] + len(p_["V"])].mean(0)
            out.append((c_[0] * S_PX, -(c_ @ UPV) * S_PX))
        return np.array(out)
    ref_ = _where("idle", 0)
    d_ = {k: float(np.abs(_where(*k) - ref_).max()) for k in (("attack", 0), ("attack", 7), ("walk", 0), ("death", 0))}
    print(f"[{UNIT}] {dname:>2} joins, largest move of staff/crystal/book/hands against idle frame 0 (px): "
          + "  ".join(f"{a} {f}: {v:.1f}" for (a, f), v in d_.items()))
for dname, _ in DIRS:      # how much of the boots shows under the hem, by frame (the robe hides most of the step)
    if (dname, "walk_attack", 0) in cells:
        print(f"[{UNIT}] {dname:>2} boot px showing by frame: " + "   ".join(
            a_ + " " + " ".join(str(bootpx[(dname, a_, f)]) for f in range(FRAMES)) for a_ in ("walk", "attack", "walk_attack")
            if (dname, a_, 0) in cells))
for dname, _ in DIRS:      # the walking cast against the attack moved down by the bob: above the belt it must be the attack's
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        out_, tot = [], [0, 0, 0, 0]
        for f in range(FRAMES):
            up = WA_TOP - WA_BOB[f]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            mid = int(math.floor(beltrow[(dname, "attack", f)])) + up          # the belt's lowest row in this frame
            d_ = a_ != b_
            body = shifted(upper[(dname, "attack", f)], up, 0, False) | upper[(dname, "walk_attack", f)]
            ys, xs = np.nonzero(b_ >= 0)
            stf = shifted(staffm[(dname, "attack", f)], up, 0, False) | staffm[(dname, "walk_attack", f)]
            for _ in range(4):                   # the staff, its crystal and the light round them
                stf = grow(stf, N8)
            sp_ = bool(pose("walk_attack", f, dict(DIRS)[dname])["C"]["sparks"] > 0)     # the burst's motes hang round the crystal
            stf |= sp_ & (d_ & ~body)[:mid].any() & (_YY < mid) & ~body
            n_ = (int((d_ & stf)[:mid].sum()), int((d_ & ~stf)[:mid].sum()), int((d_[mid:] & body[mid:]).sum()),
                  int((d_[mid:] & ~body[mid:]).sum()))
            tot = [t_ + v_ for t_, v_ in zip(tot, n_)]
            out_.append(f"{f}:{n_[0]}/{n_[1]}/{n_[2]}/{n_[3]} L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
        print(f"[{UNIT}] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above the belt on the staff, "
              f"its crystal and their light (planted: not lowered) / above the belt on anything else / below it on what is "
              f"not robe or boot / on robe, boots and ground; margins: " + "  ".join(out_)
              + f"   TOTAL {tot[0]}/{tot[1]}/{tot[2]}/{tot[3]}")
if "--margins" in ARGV:
    for dname, _ in DIRS:
        for anim in ("attack", "death"):
            if (dname, anim, 0) in cells:
                ms = []
                for f in range(FRAMES):
                    ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                    ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
                print(f"[{UNIT}] {dname} {anim} margins  " + "  ".join(ms))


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


if not QUICK and SC == 1 and ("se", "idle", 0) in cells:      # where does the idle change without cause? (red, over frame 0)
    mark = np.zeros((CELL, CELL), dtype=bool)
    for a in range(FRAMES):
        b = (a + 1) % FRAMES
        d = cells[("se", "idle", a)] != cells[("se", "idle", b)]
        still = np.abs(refs[("se", "idle", a)] - refs[("se", "idle", b)]).max(-1) < 0.012
        mark |= d & ~grow(~still, N8)
    dbg = to_rgba(cells[("se", "idle", 0)])
    dbg[mark] = (255, 0, 0, 255)
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:72], BG_DARK), 6))
for dname, _ in DIRS:      # the same for the walking cast, per view: per step, the pixels that changed over a still picture
    if (dname, "walk_attack", 0) in cells:
        tiles = []
        for a in range(FRAMES) if SC == 1 else ():
            b = (a + 1) % FRAMES
            d = cells[(dname, "walk_attack", a)] != cells[(dname, "walk_attack", b)]
            still = np.abs(refs[(dname, "walk_attack", a)] - refs[(dname, "walk_attack", b)]).max(-1) < 0.012
            dbg = to_rgba(cells[(dname, "walk_attack", b)])
            dbg[d & ~grow(~still, N8)] = (255, 0, 0, 255)
            tiles.append(big(flat(dbg[4:78, 4:76], BG_DARK), 4))
        if tiles:
            save_rgba(os.path.join(VIEWS, f"flicker_walk_attack_{dname}.png"),
                  np.concatenate([np.concatenate(tiles[:4], 1), np.concatenate(tiles[4:], 1)], 0))
if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:11s} changed/step | changed over a still picture: " +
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
    for a in done_anims if SC == 1 else ():   # review sheets: 2 rows of 4, 4x, on dark (the whole cell for the big moves)
        wide = a in ("attack", "death", "walk_attack")
        fr = [to_rgba(cells[(dname, a, f)])[(0 if wide else 12):78, (0 if wide else 6):(80 if wide else 74)] for f in range(FRAMES)]
        sheet = np.concatenate([np.concatenate([big(flat(c, BG_DARK if k == 0 or not wide else BG_SAND), 4) for c in fr[k:k + 4]], 1)
                                for k in (0, 4)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet)

if SC != 1:      # the larger one is only his pictures: the comparisons and the gifs below are the approved one's
    print(f"[{UNIT}] scale {SC}: cell {CELL}, ground point ({int(AX)}, {BOT_ROW}), done in {time.time() - T0:.0f}s -> {OUT}")
    sys.exit(0)
have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
if have("se") and have("ne") and os.path.exists(os.path.join(PIX, f"{UNIT}_se.png")):
    cur = {d: load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")}
    row = [cur["se"], still("se"), cur["ne"], still("ne")]
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("s") and have("e") and have("n"):
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "ns_views.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("s", "e", "n")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    BS = os.path.join(HERE, "..")
    names = [None, os.path.join(PIX, "mage_se.png"), os.path.join(BS, "necromancer", "out", "necromancer_se.png"),
             os.path.join(BS, "orc", "out", "orc_se.png"), os.path.join(PIX, "knight_se.png"),
             os.path.join(PIX, "lich_se.png"), os.path.join(PIX, "archer_se.png")]
    row = [still("se") if n is None else load_rgba(n) for n in names if n is None or os.path.exists(n)]
    crop = lambda c: c[10:78, 10:70]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
    # the mirror image: the same sprite at 95 % size and 65 % opacity, feet on the same ground row
    full = still("se")
    sm = scale_nn(full, 76, 76)
    ghost = np.zeros_like(full)
    gy0 = BOT_ROW + 1 - int(round((BOT_ROW + 1) * 0.95))
    ghost[gy0:gy0 + 76, 2:78] = sm
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "ghost.png"),
              np.concatenate([np.concatenate([big(over(bg, crop(ghost), 0.65), 4), big(over(bg, crop(full)), 4)], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
    for d in [d for d, _ in DIRS if d in ("se", "ne")]:
        z = still(d)[14:76, 10:72]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))
    for nm_, ds_ in (("zoom_a", ("s", "se", "e")), ("zoom_b", ("ne", "n")), ("zoom_c", ("sw", "w", "nw"))):
        if all(have(d) for d in ds_):
            save_rgba(os.path.join(VIEWS, nm_ + ".png"),
                      np.concatenate([np.concatenate([big(flat(still(d)[16:76, 10:70], bg), 6) for d in ds_], 1)
                                      for bg in (BG_SAND, BG_DARK)], 0))
    stills = [still(d)[14:78, 8:72] for d, _ in DIRS]
    save_rgba(os.path.join(VIEWS, "stills.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))
    save_rgba(os.path.join(VIEWS, "stills_1x.png"),
              np.concatenate([np.concatenate([flat(c, bg) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))

if all(have(d) for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")):      # the eight stills, in compass order
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "eight.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
OLD_MIRROR = {"sw": "se", "w": "e", "nw": "ne"}       # what the left views used to be: mirror images (staff in the LEFT hand)
if all(have(d) for d in ("se", "e", "ne", "sw", "w", "nw")) and all(a in done_anims for a in ("idle", "walk", "attack", "death")):
    # left_compare.png: per left view, the old mirrored picture (warm ground) beside the true one (green ground);
    # rows: idle frame 0, walk frame 2, attack frame 3, the last death frame
    gap, rows_ = 8, []
    pad = lambda a, w_, h_: np.concatenate([np.concatenate([a, np.tile(np.array(hex_rgb(BG_DARK) + (255,), np.uint8), (a.shape[0], w_, 1))], 1),
                                            np.tile(np.array(hex_rgb(BG_DARK) + (255,), np.uint8), (h_, a.shape[1] + w_, 1))], 0)
    for a_, f_ in (("idle", 0), ("walk", 2), ("attack", 3), ("death", FRAMES - 1)):
        row = []
        for west in ("sw", "w", "nw"):
            row.append(pad(big(flat(np.fliplr(to_rgba(cells[(OLD_MIRROR[west], a_, f_)])), "443434"), 4), gap // 2, gap))
            row.append(pad(big(flat(to_rgba(cells[(west, a_, f_)]), "2c3a34"), 4), gap * 2, gap))
        rows_.append(np.concatenate(row, 1))
    save_rgba(os.path.join(OUT, "left_compare.png"), np.concatenate(rows_, 0))

WA_DIRS = [d for d in ("s", "se", "e", "n", "w") if (d, "walk_attack", 0) in cells and (d, "attack", 0) in cells]
if WA_DIRS and (not arg("--dirs") or len(WA_DIRS) == 5):
    # walk_attack_compare.png: per direction the attack strip directly above the walk_attack strip, 3x, hard pixels
    bg_ = np.array(hex_rgb(BG_DARK) + (255,), np.uint8)
    rows_ = []
    for d in WA_DIRS:
        for a in ("attack", "walk_attack"):
            rows_.append(big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), BG_DARK), 3))
        rows_.append(np.tile(bg_, (12, FRAMES * CELL * 3, 1)))
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"), np.concatenate(rows_[:-1], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            if os.path.exists(os.path.join(PIX, f"{UNIT}_{d}_{a}.png")):
                save_rgba(os.path.join(curdir, f"{UNIT}_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"{UNIT}_{d}_{a}.png")))
    jobs = [["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--cell={CELL}", "--scale=3",
             "--bg=" + BG_DARK, curdir, OUT],
            ["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}",
             f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT]]
    if "walk_attack" in done_anims:      # the walking cast beside the walk and the attack it is made of, a row a direction
        jobs.append(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "walk_attack.gif"), f"--unit={UNIT}",
                     "--anims=walk,attack,walk_attack", f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK,
                     "--dirs=s,se,e,ne,n,nw,w,sw", OUT])
    for job in jobs:
        try:
            res = subprocess.run(job, capture_output=True, text=True, timeout=180)
            print(f"[{UNIT}]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(f"[{UNIT}] gif failed:", ex)

if "--blend" in ARGV:      # the model itself, posed as the s still, for anyone who wants to open it in Blender
    bpy.ops.wm.read_factory_settings(use_empty=True)
    AY = AY_VIEW.get("s", AY)
    Wb = pose("idle", 0, 0)["W"]
    mats = {}
    for p in PARTS:
        me = bpy.data.meshes.new(p["name"])
        me.from_pydata(Wb[p["off"]:p["off"] + len(p["V"])].tolist(), [], p["F"].tolist())
        me.polygons.foreach_set("use_smooth", [p["smooth"]] * len(me.polygons))
        ramp = REGIONS[int(p["rf"][0])][1]
        if ramp not in mats:
            m = bpy.data.materials.new(ramp)
            m.diffuse_color = tuple((v / 255.0) ** 2.2 for v in hex_rgb(RAMPS[ramp][1])) + (1.0,)
            mats[ramp] = m
        me.materials.append(mats[ramp])
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(p["name"], me))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{UNIT}.blend"))
    print(f"[{UNIT}] wrote", os.path.join(OUT, f"{UNIT}.blend"))
print(f"[{UNIT}] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
