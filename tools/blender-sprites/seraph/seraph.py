"""Seraph (unit id `seraph`) -- a Blender-built, Blender-animated unit drawn as
hard pixel art in the language of the game's pixel roster (public/sprites/pixel).
Same pipeline as ../druid/druid.py (this is an adapted copy of it; see
../necromancer/STYLE-NOTES.md and ../mages/FAMILY-NOTES.md), with real wings as
../void_imp/void_imp.py builds them.

  blender -b --factory-startup -P tools/blender-sprites/seraph/seraph.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is
posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH,
K x K rays a pixel) into region / normal / depth buffers, and the picture is
then DECIDED per pixel -- which material, which of its tones, outline, overlap
line, rim -- straight in palette colours.

The seraph: the game's capstone healer, an angel. A slender figure in a pale
ivory robe with a gold stripe, collar, cuffs and hem, a gold sash knotted on her
LEFT hip, fair hair parted on her left, a gold halo over the head, and a pair of
large white feathered wings on the shoulder blades, wider than the body. No
weapon. Her hands rest together in front of her; she casts by raising both.

She STANDS: the current sprite's lowest pixel is on row 72 (a toe in the south
views, the hem in the north ones), so her toes stay on the ground row and the
body rides a pixel on the wing beat above them.

True perspective: one body in every view, only the camera turns. Each wing is two
thin plates hinged at the wrist (arm + secondaries, hand + primaries); the feather
rows are painted in the wing's REST space (decals(), below) and looked up per ray,
so they sit still on the wing however it beats or folds. The halo and the cast's
sun are hard-pixel stamps at projected 3D points.

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255,
lowest pixel row 72 (anchor (40, 72)), no ground shadow; seraph_<dir>.png,
seraph_<dir>_{idle,walk,attack,death}.png (8 frames), seraph_corpse_<dir>.png;
all eight dirs rendered for real (nothing is mirrored). Plus compare.png,
ns_views.png, lineup.png, eight.png (the eight stills in compass order),
corpses.png, preview.gif, all.gif and sheets in out/_views.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip the gifs                --blend  also save out/seraph.blend
  --no-cast        no cast shadows on cloth     --out <dir>   --elev 30   --scale <px/unit>
(--dirs, --anims and --quick skip the roster-palette report and the gifs; --anims must include idle.)

Model axes: X = side (+X is her LEFT), -Y = front, Z = up.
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
UNIT = "seraph"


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
BOT_ROW = 72              # the feet (outline row)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
# All eight directions are rendered for real: nothing is mirrored (the sash knot and the parting keep their true side).
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}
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
# (all in the union of the existing stills; most are the current seraph's own)
# unless marked NEW.
OUTLINE = "3f2902"       # the roster's rule: the darkest shade of the unit's own hue (the current seraph's)
RAMPS = {  # shadow, base, light, rim
    "robe":    ("a89e7f", "ded4b4", "f4ecd6", "f4ecd6"),   # the current seraph's ivory; its light is the unit's colour
    "inside":  ("6f6a55", "6f6a55", "6f6a55", "6f6a55"),   # the robe's lining, the sleeves' mouths
    "gold":    ("755900", "b58c00", "e3c06f", "ffd76a"),   # the current seraph's golds; the brightest is the unit's accent
    "hair":    ("a37c4c", "e3c06f", "e3c06f", "ffd76a"),
    "skin":    ("b8825e", "e0b48c", "e0b48c", "e0b48c"),
    "covert":  ("b4bdc9", "dde3ec", "dde3ec", "dde3ec"),   # the wing's upper row: cool white
    "flight":  ("cbc4ae", "ded4b4", "f4ecd6", "f4ecd6"),   # the long feathers: warm ivory
    "fline":   ("a37c4c", "e3c06f", "e3c06f", "e3c06f"),   # the gold shadow under each row of feathers
}
FX = {"ring": "e3c06f", "gold": "ffd76a", "white": "dde3ec", "dim": "b58c00", "dim2": "755900"}
NEW_COLOURS = {"f4ecd6", "ffd76a"}     # the unit's colour and accent in src/data/units.ts
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_DEEP = ci(arg("--deep-col", "6f6a55"))    # the cloth's fourth tone
T_DEEP = float(arg("--deep", -0.45))
ROBE_T0 = float(arg("--t0", 0.10))
ROBE_T1 = float(arg("--t1", 0.62))
WING_T0 = float(arg("--wt0", -0.45))
WING_T1 = float(arg("--wt1", 0.30))
C_FX = {k: ci(v) for k, v in FX.items()}

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, ROBE_T0, ROBE_T1, True),
    ("sleeve", "robe", 1.0, ROBE_T0, ROBE_T1, True),
    ("trim", "gold", 1.7, -0.05, 0.50, False),
    ("sash", "gold", 1.5, -0.05, 0.50, False),
    ("inside", "inside", 0.8, 0, 9, False),
    ("skin", "skin", 1.3, -0.25, 9.0, False),
    ("hair", "hair", 1.2, -0.05, 0.58, False),
    ("covert", "covert", 1.0, WING_T0, 9.0, False),
    ("flight", "flight", 1.0, WING_T0, WING_T1, False),
    ("fline", "fline", float(arg("--fline-w", 2.0)), WING_T0, 9.0, False),
    ("foot", "gold", 1.0, -0.05, 0.50, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("inside",) for r in REGIONS])
DEEP_OK = np.array([r[0] in ("robe", "sleeve") for r in REGIONS])     # only the cloth has the fourth tone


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
GROUPS = ["", "skirt", "torso", "sash", "tails", "hair", "head", "arm_r", "arm_l", "hand_r", "hand_l", "wing_l", "wing_r",
          "foot_l", "foot_r"]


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


# --- proportions: the mage family's short robed caster, drawn slender: a narrow A-line robe, no visible legs, a
# head a little smaller than the mages' (she is an angel, not a gnome), long arms.
Z_WAIST = 0.43
NECK = np.array([0.0, -0.005, 0.672])
SHO = np.array([0.150, 0.0, 0.612])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.205
ARM_MAX = 0.40

# ---- skirt: a clean bell of pale cloth with a few long folds; it stops just short of the ground, a little higher
# in front where the toes show
SK_NU, SK_NV = 96, 14
HEM_RX, HEM_RY = float(arg("--hem-rx", 0.194)), float(arg("--hem-ry", 0.168))


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    return 0.030 + 0.006 * math.sin(3 * a + 0.4) + 0.034 * math.exp(-((d / 42.0) ** 2))


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.116 + (HEM_RX - 0.116) * v ** 1.15
    ry = 0.098 + (HEM_RY - 0.098) * v ** 1.15
    fold = 1.0 + (0.004 + 0.060 * v) * math.cos(6 * a + 0.6) + 0.018 * v * math.cos(11 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])
P_SKIRT = part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center, attr=SK_V)

# ---- torso (it runs up into the neck), the gold sash, its knot on her LEFT hip and the two ends that hang from it
part("torso", tube([(0.36, 0.112, 0.094), (0.44, 0.118, 0.098), (0.55, 0.142, 0.106), (0.615, 0.138, 0.098),
                    (0.655, 0.066, 0.058), (0.700, 0.046, 0.046)], seg=28), "robe", group="torso")
part("sash", tube([(0.402, 0.123, 0.103), (0.430, 0.132, 0.111), (0.458, 0.123, 0.103)], seg=28, sub=1,
                  caps=(False, False)), "sash", group="sash", center=axis_center, m="torso")
KNOT = np.array([0.112, -0.058, 0.428])
part("knot", superellipsoid(0.066, 0.060, 0.060, U=10, V=6, c=tuple(KNOT)), "sash", group="sash", m="torso", caster=False)
TAIL_LEN = 0.200
_tail_a = [tuple(KNOT + (0.004 * i / 8, -0.012 - 0.010 * i / 8, -TAIL_LEN * i / 8)) for i in range(9)]
_tail_b = [tuple(KNOT + (0.034 * i / 8, 0.004, -0.158 * i / 8)) for i in range(9)]
part("tails", merge(sweep(_tail_a, lambda t: 0.021 + 0.007 * t, seg=6, up=(0, 1, 0), flat=1.0),
                    sweep(_tail_b, lambda t: 0.019 + 0.006 * t, seg=6, up=(0, 1, 0), flat=1.0)),
     "sash", group="tails", m="torso", caster=False, center=path_center(_tail_a, _tail_b))

# ---- sleeves (built hanging down -Z from the shoulder): slim, with a small bell at the cuff; small hands
_sleeve = tube([(0.032, 0.046, 0.046), (-0.010, 0.062, 0.062), (-0.090, 0.058, 0.060), (-0.150, 0.066, 0.070),
                (-0.205, 0.086, 0.092)], seg=20, caps=(True, True))
part("arm_r", _sleeve, "sleeve", "sleeve", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "sleeve", group="arm_l", center=axis_center, caster=False)
_hand = superellipsoid(0.074, 0.074, 0.086, 0.85, 0.85, U=12, V=8)
part("hand_r", _hand, "skin", group="hand_r", caster=False)
part("hand_l", _hand, "skin", group="hand_l", caster=False)

# ---- head: a fair face; fair hair in a cap that falls down the back between the wings, a lock beside each cheek.
# The hairline is painted on the face (decals): parted on her LEFT, the fringe swept over to her right.
HEAD_C = np.array([0.0, -0.022, 0.805])
HEAD_S = np.array([0.240, 0.245, 0.255])
part("face", superellipsoid(*HEAD_S, U=16, V=10, c=tuple(HEAD_C)), "skin", group="head", m="head", caster=False)
part("cap", superellipsoid(0.264, 0.256, 0.258, U=16, V=10, c=(0.0, 0.010, 0.818)), "hair", group="hair", m="head", caster=False)
part("lock_l", superellipsoid(0.060, 0.090, 0.200, U=8, V=6, c=(0.112, -0.040, 0.758)), "hair", group="hair", m="head", caster=False)
part("lock_r", superellipsoid(0.060, 0.090, 0.200, U=8, V=6, c=(-0.112, -0.040, 0.758)), "hair", group="hair", m="head", caster=False)
HAIR_Z0 = 0.600
P_HAIRB = part("hair_back", tube([(HAIR_Z0, 0.050, 0.026, 0.0, 0.122), (0.650, 0.082, 0.040, 0.0, 0.116),
                                  (0.720, 0.112, 0.056, 0.0, 0.092), (0.820, 0.124, 0.070, 0.0, 0.050)], seg=20),
               "hair", group="hair", m="head", caster=False)


def _on_face(x, z):
    """The point of the face's surface in front of (x, z)."""
    k = 1.0 - ((x - HEAD_C[0]) / (0.5 * HEAD_S[0])) ** 2 - ((z - HEAD_C[2]) / (0.5 * HEAD_S[2])) ** 2
    return np.array([x, HEAD_C[1] - 0.5 * HEAD_S[1] * math.sqrt(max(k, 0.0)), z])


EYE_L, EYE_R = _on_face(0.050, 0.792), _on_face(-0.050, 0.792)
HALO_P = np.array([0.0, -0.012, float(arg("--halo-z", 1.035))])      # the halo's centre, head space

# ---- the wings. Each is two thin plates in the wing's own plane (u = out along the span, w = up), hinged at the
# wrist: the arm with its coverts and secondaries, and the hand with the long primaries. At rest they stand up and
# out in a V. (Her LEFT one; the right is its mirror image.)
WROOT = np.array([float(arg("--root-x", 0.070)), 0.100, 0.590])            # where the left wing leaves the shoulder blade
W_SWEEP, W_TILT = float(arg("--sweep", 18.0)), float(arg("--tilt", 0.0))   # degrees: swept back, leaning back
W_FLAP0 = float(arg("--flap0", 0.0))
W_CUP = float(arg("--cup", 0.0))                # degrees the whole wing is raised about its root at rest
WSC = float(arg("--wing", 1.0))                    # the wing's size


def _w(u, w):
    return (u * WSC, w * WSC)


W_LEAD = [_w(0.000, 0.050), _w(0.100, 0.200), _w(0.220, 0.330), _w(0.350, 0.420), _w(0.470, 0.490), _w(0.580, 0.540)]
W_WRIST = W_LEAD[2]
W_ROOTB = _w(0.000, -0.100)
W_SEC = [_w(0.100, -0.170), _w(0.210, -0.160), _w(0.320, -0.120), _w(0.420, -0.050), _w(0.510, 0.050)]   # secondaries' tips, root outwards
W_PRIM = [_w(0.585, 0.200), _w(0.635, 0.310), _w(0.645, 0.430)]                                       # primaries' tips, inner to outer
W_CEN = np.array(_w(0.280, 0.150))
NOTCH = float(arg("--notch", 0.030)) * WSC
WING_T = 0.036                                     # a plate's thickness: edge-on it is one thin line


def _notch(a, b):
    m = 0.5 * (np.array(a) + np.array(b))
    return tuple(m + unitv(W_CEN - m) * NOTCH)


def _notched(pts):
    """tip, notch, tip, notch ...: between two feather tips the edge steps in towards the wing's middle."""
    out = [tuple(pts[0])]
    for a, b in zip(pts[:-1], pts[1:]):
        out += [_notch(a, b), tuple(b)]
    return out


W_SPLIT = _notch(W_SEC[-1], W_PRIM[0])             # where the hand's feathers begin
_tr_in = [W_ROOTB] + _notched(W_SEC) + [W_SPLIT]
_tr_out = [W_SPLIT] + _notched(W_PRIM + [W_LEAD[-1]])
W_SPLITS = [(p, tuple(np.array(p) + unitv(np.array(W_LEAD[3]) - p) * 0.085 * WSC)) for p in _tr_out[2:-1:2]] \
    + [(W_SPLIT, tuple(np.array(W_SPLIT) + unitv(np.array(W_WRIST) - W_SPLIT) * 0.085 * WSC))] \
    + [(p, tuple(np.array(p) + unitv(np.array(W_LEAD[1]) * 0.5 + np.array(W_LEAD[2]) * 0.5 - p) * 0.070 * WSC))
       for p in _tr_in[2:-1:2]]
ROW1 = float(arg("--row1", 0.082)) * WSC           # the coverts' depth below the leading edge
ROWL = float(arg("--rowl", 0.020)) * WSC           # the shadow line under them


def flat_geo(poly, thick, centre, y0=0.0):
    """A thin plate in the XZ plane from an outline (x, z) that is star-shaped about `centre`."""
    n = len(poly)
    V = ([(x, y0 - thick / 2, z) for x, z in poly] + [(x, y0 + thick / 2, z) for x, z in poly]
         + [(centre[0], y0 - thick / 2, centre[1]), (centre[0], y0 + thick / 2, centre[1])])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(2 * n, i, j), (2 * n + 1, j + n, i + n), (i, i + n, j + n, j)]
    return V, F


_lipd = unitv(W_CEN - 0.5 * (np.array(W_WRIST) + np.array(W_SPLIT))) * 0.030 * WSC      # the hand plate laps under the arm plate
WING_IN_POLY = list(W_LEAD[:3]) + _tr_in[::-1]
WING_OUT_POLY = list(W_LEAD[2:]) + _tr_out[::-1][1:] + [tuple(np.array(W_SPLIT) + _lipd), tuple(np.array(W_WRIST) + _lipd)]
_win = flat_geo(WING_IN_POLY, WING_T, _w(0.200, 0.060))
_wout = flat_geo(WING_OUT_POLY, WING_T, _w(0.490, 0.330), y0=0.014)      # the hand lies just behind the arm
WING_IN_V, WING_OUT_V = np.array(_win[0], dtype=float), np.array(_wout[0], dtype=float)
W_TIP_I = 3                                        # the wing tip's vertex in the hand plate
for _sd in ("l", "r"):
    part(f"wing_{_sd}_in", _win if _sd == "l" else mirrored(_win), "flight", group=f"wing_{_sd}", smooth=False, caster=False)
    part(f"wing_{_sd}_out", _wout if _sd == "l" else mirrored(_wout), "flight", group=f"wing_{_sd}", smooth=False, caster=False)

# ---- the feet: two gold slippers, toes down
_foot = superellipsoid(0.058, 0.110, 0.084, 0.9, 0.9, U=10, V=6, c=(0.0, 0.0, 0.042))
part("foot_l", _foot, "foot", group="foot_l", caster=False)
part("foot_r", _foot, "foot", group="foot_r", caster=False)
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
WING_P = np.array([n.startswith("wing_") for n in TP_NAME])


def _seg_dist(u, w, a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    ab = b - a
    t = np.clip(((u - a[0]) * ab[0] + (w - a[1]) * ab[1]) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    return np.hypot(u - (a[0] + t * ab[0]), w - (a[1] + t * ab[1]))


def decals(pidx, rest, attr, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_NAME[pidx]
    sk, to = names == "skirt", names == "torso"
    robe = reg == RI["robe"]
    # gold on the robe: a stripe down the front, a band round the hem, a collar; the neck is skin
    reg[robe & (sk | to) & (y < 0) & (np.abs(x) < 0.018) & (z < 0.612)] = RI["trim"]
    reg[sk & robe & (attr > 0.885)] = RI["trim"]
    reg[to & (z > 0.600) & (z <= 0.640)] = RI["trim"]
    reg[to & (z > 0.640)] = RI["skin"]
    arm = (names == "arm_r") | (names == "arm_l")
    reg[arm & (reg == RI["sleeve"]) & (z < -0.168)] = RI["trim"]
    # the hairline: parted on her LEFT (+X), the fringe sweeps down over her right brow
    fc = names == "face"
    nx, ny, nz = ((rest - HEAD_C) / (0.5 * HEAD_S)).T
    reg[fc & ((nz > 0.40 + 0.34 * nx) | (ny > -0.10))] = RI["hair"]
    # the wings: a row of coverts under the leading edge, a gold shadow under it, then the long feathers, split
    # where the edge is notched
    wg = WING_P[pidx]
    if wg.any():
        u, w = np.abs(x[wg]), z[wg]
        d = np.full(u.shape, 9.0)
        for a, b in zip(W_LEAD[:-1], W_LEAD[1:]):
            d = np.minimum(d, _seg_dist(u, w, a, b))
        r_ = np.full(u.shape, RI["flight"])
        s_ = np.full(u.shape, 9.0)
        for a, b in W_SPLITS:
            s_ = np.minimum(s_, _seg_dist(u, w, a, b))
        r_[s_ < 0.010 * WSC] = RI["fline"]
        r_[(d >= ROW1) & (d < ROW1 + ROWL)] = RI["fline"]
        r_[d < ROW1] = RI["covert"]
        reg[wg] = r_
    return reg


# the projection: the scale is fixed (the mage family's size on the cell), the origin row is seated per view
S_PX, AY = float(arg("--scale", 35.0)), 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


RH_REST = np.array([-0.218, -0.052, 0.392])    # the arms hang a little out from her sides, the hands open
LH_REST = np.array([0.218, -0.052, 0.392])
RH_LIMP, LH_LIMP = np.array([-0.200, -0.050, 0.900]), np.array([0.170, -0.050, 0.860])    # fallen: flung out past the head
FEET0 = ((0.046, -0.084, 0.0, 6.0), (-0.046, -0.084, 0.0, -6.0))     # x, y, z, toe-out (left, right)
# ONE pose in body space, seen from eight cameras. The only thing keyed by view is the family's small turn of the
# head towards the picture plane (see ../mages/FAMILY-NOTES.md).
VIEW_TWEAK = {0: dict(h_yaw=0.0), 45: dict(h_yaw=-10.0), 90: dict(h_yaw=-22.0), 135: dict(h_yaw=0.0),
              180: dict(h_yaw=0.0), 225: dict(h_yaw=0.0), 270: dict(h_yaw=22.0), 315: dict(h_yaw=10.0)}
# death: she goes down on her face and, going down, turns so that she lies ACROSS the picture, where a fallen
# figure reads (never down the length of the robe). TURN = how far she turns (degrees, + = to her left);
# the head ends up to the picture's right in s, se, e, ne and to its left in n, nw, w, sw.
TURN = {0: 80.0, 45: 37.0, 90: -6.0, 135: -50.0, 180: 100.0, 225: 55.0, 270: 8.0, 315: -37.0}
HEAD_SIDE = {0: -1.0, 45: -1.0, 90: -1.0, 135: -1.0, 180: 1.0, 225: 1.0, 270: 1.0, 315: 1.0}   # the cheek she lies on shows
CORPSE_BACK = 2.0          # px the body lies behind the ground row


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head and hair, on top of the torso (h_up in px)
        rh=RH_REST.copy(), lh=LH_REST.copy(),                        # hand targets (torso space)
        sway=(0.0, 0.0), flare=0.0, flut=(0.004, 0.0), lift=0.0,     # skirt
        hair=(0.0, 0.0), tail=(0.0, 0.0),                            # the hair's fall and the sash's ends: sideways, fore-aft
        feet=FEET0,
        flap=0.0, fold=0.0, sweep=W_SWEEP, tilt=W_TILT, droop=0.0,   # wings: beat about the root, hand folded at the wrist
        halo=2, sun=0, sun_r=0.0, glow=0.0, eyes=0, f=0,
        sink=0.0, fall=0.0, limp=0.0, turn=0.0, face=0.0, ride=0.0)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the wing beat (idle): one slow beat a loop; the hand lags the arm; the body rides up on the downstroke
I_FLAP = float(arg("--iflap", 6.5))
I_BOB = [0, 0, 0, 1, 1, 1, 1, 0]                     # px
# ---- the glide (walk): a wider beat, leaning into her travel
W_FLAP = float(arg("--wflap", 12.0))
W_BOB = [0, 0, 0, 1, 1, 1, 1, 0]
# ---- the cast (also her token attack): the wings sweep back and down as the hands part (1) and rise (2); a small
# sun blooms over her raised hands (3) and is held as the wings open wide (4); it fades as the hands come down
# (5, 6) and she stands (7).
#              frame   0     1      2      3      4      5      6     7
A_BZ = [0, -1, -1, 1, 2, 1, 0, 0]                      # px
A_PITCH = [0, 5, 3, -4, -5, -2, 1, 0]
A_HPITCH = [0, 8, -4, -14, -14, -6, 2, 0]
A_RH = [None, (-0.150, -0.130, 0.470), (-0.230, -0.110, 0.720), (-0.200, -0.070, 0.975), (-0.215, -0.060, 0.985),
        (-0.230, -0.100, 0.800), (-0.120, -0.140, 0.580), None]
A_FLAP = [0, -16, -30, -12, 8, 6, 2, 0]
A_FOLD = [0, 0.10, 0.20, 0.06, -0.05, -0.02, 0.02, 0]
A_SWEEP = [0, 8, 13, 6, 0, 0, 0, 0]              # added to the rest sweep
A_FLARE = [0, -0.03, 0.00, 0.07, 0.09, 0.04, -0.01, 0]
A_LIFT = [0, 0.0, 0.3, 1.0, 1.0, 0.5, 0.0, 0]
A_SUN = [0, 0, 1, 2, 3, 4, 5, 0]                     # nothing, a mote, the bloom, held, fading, sparks
A_SUN_R = [0, 0, 1.6, 4.6, 5.6, 2.6, 0, 0]
A_GLOW = [0.0, 0.0, 0.30, 1.0, 1.0, 0.45, 0.0, 0.0]
SUN_UP = float(arg("--sun-up", 0.300))               # the sun's centre above the hands


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C.update(f=int(f) % FRAMES)
    if anim == "idle":
        up = I_BOB[f]
        hd = I_BOB[(f - 1) % FRAMES]                       # the head follows a frame late
        C.update(b=(0, 0, px_up(up)), h_up=hd - up, h_pitch=1.5 * math.sin(ph - 1.2),
                 flap=I_FLAP * s, fold=0.035 * c,
                 sway=(0.012 * math.sin(ph - 0.8), 0.008 * math.sin(ph - 1.6)), flut=(0.008, ph),
                 hair=(0.012 * math.sin(ph - 2.0), 0.006 * math.sin(ph - 0.6)),
                 tail=(0.022 * math.sin(ph - 1.4), 0.014 * math.sin(ph - 2.4)),
                 rh=RH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)), lh=LH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        C.update(b=(0.0, -0.012, px_up(bob)), pitch=9.0 + 1.0 * c, h_pitch=-5.0, h_up=lag - bob,
                 flap=W_FLAP * s + 2.0, fold=0.06 * c, sweep=W_SWEEP + 5.0, ride=1.0,
                 sway=(0.008 * math.sin(ph - 0.7), 0.034 + 0.010 * math.cos(ph - 0.6)), flut=(0.012, ph),
                 lift=0.7 + 0.3 * math.cos(ph - 1.0), flare=0.02,
                 hair=(0.008 * math.sin(ph - 1.0), 0.030 + 0.010 * math.cos(ph - 0.8)),
                 tail=(0.012 * math.sin(ph - 1.0), 0.060 + 0.020 * math.cos(ph - 1.2)),
                 feet=((0.046, -0.050, 0.0, 6.0), (-0.046, -0.050, 0.0, -6.0)))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, 7):
            return channels("idle", 0, view_deg)
        rh = np.array(A_RH[i])
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], h_pitch=A_HPITCH[i],
                 rh=rh, lh=rh * (-1, 1, 1),
                 flap=A_FLAP[i], fold=A_FOLD[i], sweep=W_SWEEP + A_SWEEP[i],
                 flare=A_FLARE[i], lift=A_LIFT[i], flut=(0.004 + 0.04 * abs(A_FLARE[i]), ph * 2),
                 hair=(0.0, -0.020 * A_LIFT[i]), tail=(0.020 * A_LIFT[i], -0.020 * A_LIFT[i]),
                 sun=A_SUN[i], sun_r=A_SUN_R[i], glow=A_GLOW[i])
    elif anim == "death":
        # struck: the wings start up and the halo dims (1); her knees go, the wings begin to fold, the halo gutters
        # (2); it goes out and she turns and goes down on her face (3, 4); the wings come down over her (5); she
        # lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        if i == 7:               # settled: the last two frames are one and the same
            return channels("death", 6, view_deg)
        fall = [0, 0, 0.05, 0.30, 0.76, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        C.update(fall=fall, turn=TURN[view_deg], sink=[0, 0.12, 0.62, 1, 1, 1, 1, 1][i],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i], px_up([0, 1, 0, 0, 0, 0, 0, 0][i])),
                 pitch=[0, -9, 5, 2, 0, 0, 0, 0][i], roll=[0, 2, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -14, 10, 14, 6, 0, 0, 0][i], face=[0, 0, 0, 0.3, 0.8, 1, 1, 1][i],
                 limp=[0, 0.15, 0.45, 0.75, 1, 1, 1, 1][i],
                 rh=RH_REST + [(0, 0, 0), (-0.05, -0.02, 0.10), (-0.03, 0.0, 0.03), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)][i],
                 lh=LH_REST + [(0, 0, 0), (0.05, -0.02, 0.10), (0.03, 0.0, 0.03), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)][i],
                 flap=[0, 14, -8, -22, -30, -36, -32][i], fold=[0, -0.04, 0.06, 0.12, 0.18, 0.22, 0.20][i],
                 sweep=[W_SWEEP, W_SWEEP + 4, W_SWEEP, 10, 4, 0, 0][i], tilt=W_TILT * (1 - lie),
                 droop=[0, 0, 0, 0.03, 0.12, 0.22, 0.20][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0][i], flut=(0.004, ph * 2),
                 hair=(0.0, [0, -0.02, 0.01, 0, 0, 0, 0][i]),
                 halo=[2, 1, 1, 0, 0, 0, 0][i], eyes=[0, 0, 0, -1, -1, -1, -1][i])
    return C


def wing_pts(C):
    """The left wing's two plates in body space."""
    Wm = T(WROOT) @ R4(rot("z", C["sweep"]) @ rot("x", -C["tilt"]) @ rot("y", -(C["flap"] + W_FLAP0)))
    a = math.radians(-130.0 * C["fold"])
    Vo = WING_OUT_V.copy()
    du, dw = Vo[:, 0] - W_WRIST[0], Vo[:, 2] - W_WRIST[1]
    Vo[:, 0] = W_WRIST[0] + du * math.cos(a) - dw * math.sin(a)
    Vo[:, 2] = W_WRIST[1] + du * math.sin(a) + dw * math.cos(a)
    cup = math.radians(C.get("cup", W_CUP))
    if cup:                  # the hand is cupped forwards about the line where its feathers begin
        ax = np.array([W_SPLIT[0] - W_WRIST[0], 0.0, W_SPLIT[1] - W_WRIST[1]])
        ax /= np.linalg.norm(ax)
        p0 = np.array([W_WRIST[0], 0.0, W_WRIST[1]])
        r = WING_OUT_V - p0
        Vc = p0 + r * math.cos(cup) + np.cross(ax, r) * math.sin(cup) + ax * (r @ ax)[:, None] * (1 - math.cos(cup))
        du, dw = Vc[:, 0] - W_WRIST[0], Vc[:, 2] - W_WRIST[1]
        Vo = Vc.copy()
        Vo[:, 0] = W_WRIST[0] + du * math.cos(a) - dw * math.sin(a)
        Vo[:, 2] = W_WRIST[1] + du * math.sin(a) + dw * math.cos(a)
    out = [xform(Wm, WING_IN_V), xform(Wm, Vo)]
    if C["droop"] > 0:       # lying on her, they hang down either side of her like a cloak
        for V in out:
            V[:, 1] -= C["droop"] * 0.9 * np.maximum(np.abs(V[:, 0]) - 0.090, 0.0)
    return out


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    tw = VIEW_TWEAK[view_deg]
    ROOT = R4(rot("z", view_deg))
    fallen = ease(min(abs(C["fall"]), 1.0))
    sink = C["sink"] * (1.0 - 0.65 * fallen)                    # lying, she stretches out again
    bob = C["b"][2]
    bz = bob - 0.220 * ease(sink)                        # the knees go: the body drops inside the robe
    B = (T((C["b"][0], C["b"][1], bz)) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"], C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    hy = C["h_yaw"] + tw["h_yaw"] * (1.0 - fallen) + 62.0 * HEAD_SIDE[view_deg] * C["face"]
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"]))) @ R4(ypr(hy, C["h_pitch"], C["h_roll"])) @ T(-NECK))
    M = {"torso": B, "head": H}
    rh, lh = xform(B, C["rh"]), xform(B, C["lh"])
    if C["limp"] > 0:
        rh = lerp(rh, xform(B, RH_LIMP), ease(C["limp"]))
        lh = lerp(lh, xform(B, LH_LIMP), ease(C["limp"]))
    hands = {}
    for name, sho, tgt, hand in (("arm_r", SHO * (-1, 1, 1), rh, "hand_r"), ("arm_l", SHO, lh, "hand_l")):
        s0 = xform(B, sho)
        d = tgt - s0
        L = float(np.linalg.norm(d))
        if L > ARM_MAX:      # an arm is only so long: the hand stops short
            tgt, d, L = s0 + d * (ARM_MAX / L), d * (ARM_MAX / L), ARM_MAX
        Rm = aim((0, 0, -1), (0, -1, 0), d, (0, -1, 0.3))
        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((L - 0.040) / ARM_L0, 0.50), 1.9), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
        hands[hand] = tgt
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe) @ rot("x", 20.0))
    wl = wing_pts(C)
    wings = {"wing_l_in": wl[0], "wing_l_out": wl[1], "wing_r_in": wl[0] * (-1, 1, 1), "wing_r_out": wl[1] * (-1, 1, 1)}

    fall = C["fall"]
    Fa = np.eye(4)
    lie = 0.0
    if fall != 0:            # the whole body goes over forwards about the front edge of its hem, turning as it goes
        lie = ease(min(fall, 1.0))
        ang = 90.0 * lie + (4.0 if fall > 1.0 else 0.0)
        piv = np.array([0.0, -0.150, 0.0])
        Fa = R4(rot("z", C["turn"] * lie)) @ T(piv) @ R4(rot("x", ang)) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n == "skirt":
            V = p["V"]
            w = np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1) ** 1.3         # 1 at the sash, 0 at the hem
            low = (1.0 - np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
            Pv = V + w[:, None] * (xform(B, V) - V)
            Pv[:, 2] += (1.0 - w) * bob * C["ride"]                       # gliding, the hem rides the wing beat with her
            amp, fph = C["flut"]
            Pv[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            Pv[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph * 1.0 + 0.8))
            Pv[:, :2] *= (1.0 + low * C["flare"] + 0.50 * ease(sink) * w * (1.0 - w) - 0.10 * low * fallen)[:, None]
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            Pv[:, 2] += low * back * C["lift"] * 0.030
            Pv[:, 2] = np.maximum(Pv[:, 2], 0.004)
            Vr = Pv
        elif n == "tails":
            V = p["V"].copy()
            w = np.clip((KNOT[2] - V[:, 2]) / TAIL_LEN, 0, 1) ** 1.5
            V[:, 0] += w * C["tail"][0]
            V[:, 1] += w * C["tail"][1]
            Vr = xform(B, V)
        elif n == "hair_back":
            V = p["V"].copy()
            w = np.clip((0.760 - V[:, 2]) / (0.760 - HAIR_Z0), 0, 1) ** 1.5
            V[:, 0] += w * C["hair"][0]
            V[:, 1] += w * C["hair"][1]
            Vr = xform(H, V)
        elif n in wings:
            Vr = xform(B, wings[n])
        else:
            Vr = xform(M[p["m"]], p["V"])
        if fall != 0:
            Vr = xform(Fa, Vr)
            # the cloth settles: a lying robe is flatter than a standing one is wide
            k = 0.25 if n in ("skirt", "torso", "sash") else (0.0 if n in wings else 0.10)
            Vr[:, 2] = np.maximum(Vr[:, 2] * (1.0 - k * lie), 0.006)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    shift = np.zeros(3)
    if fall != 0:            # a body lies where it fell: moved whole (never squashed) to lie centred on the ground row
        t = ease(min(fall / 0.6, 1.0))
        lo = float(over.min()) - CORPSE_BACK * lie / S_PX
        shift[1] = -(lo if lo < 0 else lo * t) / math.sin(ELEV)
        shift[0] = -0.5 * float(W[:, 0].min() + W[:, 0].max()) * t
        W += shift
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Fw = ROOT @ Fa
    HB, BB = Fw @ H, Fw @ B
    hr, hl = xform(Fw, hands["hand_r"]) + shift, xform(Fw, hands["hand_l"]) + shift
    sun = 0.5 * (hr + hl) + (0.0, 0.0, SUN_UP)
    tips = [xform(Fw @ B, wl[1][W_TIP_I] * sx) + shift for sx in ((1, 1, 1), (-1, 1, 1))]
    return dict(W=W, C=C, eyes=[xform(HB, EYE_L) + shift, xform(HB, EYE_R) + shift], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]), halo=xform(HB, HALO_P) + shift, sun=sun,
                hands=[hr, hl], tips=tips)


print(f"[{UNIT}] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit")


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


LINE_GAP = 0.055
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _a, _b in (("torso", "skirt"), ("torso", "sash"), ("skirt", "sash"), ("arm_r", "hand_r"), ("arm_l", "hand_l"),
               ("head", "hair"), ("sash", "tails"), ("skirt", "tails"), ("torso", "tails"), ("hand_r", "hand_l"),
               ("torso", "head"), ("skirt", "foot_l"), ("skirt", "foot_r")):
    _gap(_a, _b, 9.0)
for _arm in ("arm_l", "arm_r"):
    _gap("skirt", _arm, 0.035, both=False)
    _gap("torso", _arm, 0.035, both=False)
    _gap("sash", _arm, 0.035, both=False)
_gap("arm_l", "arm_r", 0.030)
for _w_ in ("wing_l", "wing_r"):                   # whatever stands in front of a wing is drawn on it with a line
    for _near in ("torso", "skirt", "hair", "head", "arm_l", "arm_r", "sash"):
        _gap(_w_, _near, 0.030, both=False)
_gap("torso", "hair", 0.030, both=False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_HEAD, G_WL, G_WR = _gi("head"), _gi("wing_l"), _gi("wing_r")
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5
FX_TOP = 4          # nothing of the light is drawn above this row

# the halo: a flat gold ring seen from 30 degrees above, the same from every side. Rows top (far) to bottom (near).
HALO = ["01111110",
        "11000011",
        "11000011",
        "01111110"]
HALO_HOLE = [(1, 2), (1, 3), (1, 4), (1, 5), (2, 2), (2, 3), (2, 4), (2, 5)]
# a glint runs once round the ring every loop: (row, col) of its two pixels, frame by frame; at rest it sits upper left
HALO_RUN = [((0, 1), (0, 2)), ((0, 3), (0, 4)), ((0, 5), (0, 6)), ((1, 7), (2, 7)), ((3, 6), (3, 5)), ((3, 4), (3, 3)),
            ((3, 2), (3, 1)), ((2, 0), (1, 0))]
HALO_SHADE = [(3, 1), (3, 2), (3, 3), (3, 4), (3, 5), (3, 6), (2, 6), (2, 7), (1, 7)]     # away from the key: the paler gold
# the sun's rays: (angle in degrees, length on the bloom, length while it is held)
SUN_RAYS = [(0, 3, 2), (30, 2, 3), (60, 3, 2), (90, 2, 4), (120, 3, 2), (150, 2, 3), (180, 3, 2), (210, 2, 3), (240, 3, 2),
            (270, 2, 3), (300, 3, 2), (330, 2, 3)]
SUN_SPARKS = [(-7, -4), (6, -6), (-3, -9), (8, 0), (2, -10), (-9, 1), (4, 5), (-5, 4), (0, -6), (-1, 7)]


def fx_layer(P):
    """The sun over her raised hands: a mote, a white-hearted disc with short rays, embers as it goes out.
    -> palette-index map (-1 nothing)."""
    C = P["C"]
    fl = np.full((CELL, CELL), -1, dtype=np.int64)
    st = C["sun"]
    if st <= 0:
        return fl
    bx_, by_ = project(P["sun"])
    cx, cy = float(round(bx_)), math.floor(by_) + 0.5         # an even disc, symmetric about a pixel boundary
    r = np.hypot(_XC - cx, _YC - cy)
    R = C["sun_r"]

    def dot(x_, y_, col):
        x_, y_ = int(math.floor(x_)), int(math.floor(y_))
        if 4 <= x_ < CELL - 4 and FX_TOP <= y_ < BOT_ROW:
            fl[y_, x_] = col

    if st in (1, 2, 3, 4):
        if st != 1:
            fl[r < R + 1.0] = C_FX["ring"]
        fl[r < R] = C_FX["gold"]
        fl[r < R * (0.62 if st != 1 else 0.55)] = C_FX["white"]
    if st in (2, 3):
        for ang, l2, l3 in SUN_RAYS:
            n_ = l2 if st == 2 else l3
            ux, uy = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
            for t in range(n_):
                dot(cx + ux * (R + 1.6 + t), cy + uy * (R + 1.6 + t), C_FX["gold"] if t < n_ - 1 else C_FX["ring"])
    if st in (4, 5):         # what it leaves: a few embers drifting out and up
        k = 1.0 if st == 4 else 1.25
        for q, (dx_, dy_) in enumerate(SUN_SPARKS):
            if st == 5 and q % 2:
                continue
            dot(cx + dx_ * k, cy + dy_ * k - (1 if st == 5 else 0), C_FX["gold"] if (q + st) % 3 else C_FX["ring"])
    fl[:FX_TOP] = -1
    return fl


def halo_layer(P):
    """-> (gold: palette-index map, hole: bool map) of the halo, or (None, None) when it is out."""
    C = P["C"]
    lvl = C["halo"]
    if lvl <= 0:
        return None, None
    hx, hy = project(P["halo"])
    x0, y0 = int(round(hx)) - 4, int(round(hy)) - 2
    gold = np.full((CELL, CELL), -1, dtype=np.int64)
    hole = np.zeros((CELL, CELL), dtype=bool)
    if not (3 <= x0 and x0 + 8 <= CELL - 3 and 3 <= y0 and y0 + 4 < BOT_ROW):
        return None, None
    for j, row in enumerate(HALO):
        for i, ch in enumerate(row):
            if ch == "1":
                gold[y0 + j, x0 + i] = C_FX["gold"] if lvl == 2 else C_FX["dim"]
    for j, i in HALO_SHADE:
        gold[y0 + j, x0 + i] = C_FX["ring"] if lvl == 2 else C_FX["dim2"]
    if lvl == 2:
        for j, i in HALO_RUN[C["f"] % FRAMES]:
            gold[y0 + j, x0 + i] = C_FX["white"]
    for j, i in HALO_HOLE:
        hole[y0 + j, x0 + i] = True
    return gold, hole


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
    g = B["grp"]
    wing = (g == G_WL) | (g == G_WR)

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
    # the sun lights what faces it
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["sun"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.70) ** 2)
        lift = solid & (e > 0.16)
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

    # the cloth has a fourth, deepest tone: in cast shadow where it also turns from the key, and where it faces right away
    dthr = T_DEEP if prev is None else np.where(prev["deep"], T_DEEP + T_HYST, T_DEEP - T_HYST)
    deep = solid & DEEP_OK[r] & ((v < dthr) | ((B["shad"] > 0.5) & (v < dthr + 0.55) & CAST_ON))
    deep &= sum(shifted(deep, dy, dx, False).astype(int) for dy, dx in N4) >= 1

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    img[deep] = C_DEEP

    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], 3]
    open_l = ~shifted(solid, 0, 1, False)
    edge_l = solid & REG_RIM[r] & open_l & ~rim & (B["nrm"][..., 0] < 0.1)
    img[edge_l] = REG_COL[r[edge_l], 2]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = C_OUT

    # ---- stamps: the eyes (a rigid pair on one pixel row)
    if P["head_fwd"] @ VIEW > -0.3 and C["eyes"] >= 0:
        pe = [project(e) for e in P["eyes"]]
        iy = int(math.floor(0.5 * (pe[0][1] + pe[1][1])))
        for e, (ex, _) in zip(P["eyes"], pe):
            ix = int(math.floor(ex))
            kd = 6.0 - e @ VIEW
            if 1 < ix < CELL - 1 and 1 < iy < CELL - 1 and solid[iy, ix] and reg[iy, ix] == RI["skin"] and g[iy, ix] == G_HEAD \
                    and kd < B["dep"][iy, ix] + 0.035:
                img[iy, ix] = C_OUT

    # ---- the sun (her body hides it, it hides her wings), then the outline, then the halo over everything
    fl = fx_layer(P)
    fl[solid & ~wing] = -1
    ringm = ~solid & grow(solid)
    img[ringm & (fl < 0)] = C_OUT
    img[fl >= 0] = fl[fl >= 0]
    hg, hole = halo_layer(P)
    if hg is not None:
        hm = hg >= 0
        hring = grow(hm) & ~hm & ~hole
        img[hring] = C_OUT
        img[hm] = hg[hm]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], (fl[..., None] + 1.0) / 8.0,
                          ((hg if hg is not None else np.full(solid.shape, -1))[..., None] + 1.0) / 8.0,
                          np.full(solid.shape + (1,), C["glow"] + C["eyes"] + C["sun"])], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, deep=deep), ref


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
cells, refs = {}, {}
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the toes and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = -1e5
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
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
                for y_ in range(20, 73):
                    print("%2d " % y_ + "".join("." if Bd["cov"][y_, x_] <= 0 else "0123456789abcdefghijklmnop"[Bd["grp"][y_, x_]] for x_ in range(8, 72))
                          + "  " + "".join("." if Bd["cov"][y_, x_] <= 0 else REGIONS[Bd["reg"][y_, x_]][0][0] for x_ in range(8, 72)))
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
        if anim == "death" and not QUICK:           # settled means settled: not one pixel moves in the last step
            cells[(dname, anim, 7)] = cells[(dname, anim, 6)].copy()
            refs[(dname, anim, 7)] = refs[(dname, anim, 6)]
    # the clips join on the still: frame 0 of the attack and of the death, and the attack's last frame, ARE idle
    # frame 0 (the same pose; this only removes what the frame-to-frame hysteresis could leave different)
    for anim, f in (("attack", 0), ("attack", 7), ("death", 0)):
        if (dname, anim, f) in cells and (dname, "idle", 0) in cells:
            SEAM_DIFF = globals().setdefault("SEAM_DIFF", {})
            SEAM_DIFF[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
            refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[{UNIT}] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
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
    print(f"[{UNIT}] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[{UNIT}] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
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
if globals().get("SEAM_DIFF"):
    print(f"[{UNIT}] pixels the joins differed by before they were made copies of the still (largest): "
          f"{max(SEAM_DIFF.values())} ({max(SEAM_DIFF, key=SEAM_DIFF.get)})")
# no popping: where both hands and both wing hands are (sprite px) at the joins between the clips
for dname, deg in DIRS:
    def _where(anim, f):
        Wp = pose(anim, f, deg)["W"]
        out = []
        for nm in ("hand_r", "hand_l", "wing_l_out", "wing_r_out"):
            p_ = PARTS[PN[nm]]
            c_ = Wp[p_["off"]:p_["off"] + len(p_["V"])].mean(0)
            out.append((c_[0] * S_PX, -(c_ @ UPV) * S_PX))
        return np.array(out)
    ref_ = _where("idle", 0)
    d_ = {k: float(np.abs(_where(*k) - ref_).max()) for k in (("attack", 0), ("attack", 7), ("walk", 0), ("death", 0))}
    print(f"[{UNIT}] {dname:>2} joins, largest move of hands and wings against idle frame 0 (px): "
          + "  ".join(f"{a} {f}: {v:.1f}" for (a, f), v in d_.items()))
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
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:72], BG_DARK), 6))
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
    for a in done_anims:   # review sheets: 2 rows of 4, 4x, on dark (the whole cell for the big moves)
        wide = a in ("attack", "death")
        fr = [to_rgba(cells[(dname, a, f)])[(0 if wide else 12):78, (0 if wide else 6):(80 if wide else 74)] for f in range(FRAMES)]
        sheet = np.concatenate([np.concatenate([big(flat(c, BG_DARK if k == 0 or not wide else BG_SAND), 4) for c in fr[k:k + 4]], 1)
                                for k in (0, 4)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet)

have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
if have("se") and have("ne"):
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
    BL = os.path.join(PIX, "blender")          # the reworked roster: a mage, a knight, the necromancer and the hovering imp
    names = [os.path.join(BL, "mage_se.png"), os.path.join(BL, "knight_se.png"), None, os.path.join(BL, "necromancer_se.png"),
             os.path.join(BL, "void_imp_se.png")]
    row = [still("se") if n is None else load_rgba(n) for n in names if n is None or os.path.exists(n)]
    crop = lambda c: c[10:78, 10:70]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)]
                             + [np.concatenate([np.concatenate([flat(crop(c), bg) for c in row], 1) for bg in (BG_SAND, BG_DARK, BG_SAND)], 1)[:, :len(row) * 180]], 0))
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
if all((d, "death", FRAMES - 1) in cells for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")):      # the eight corpses
    crop = lambda c: c[30:78, 2:78]
    save_rgba(os.path.join(OUT, "corpses.png"),
              np.concatenate([np.concatenate([big(flat(crop(to_rgba(cells[(d, "death", FRAMES - 1)])), bg), 4) for d in ds_], 1)
                              for bg in (BG_DARK, BG_SAND) for ds_ in (("n", "ne", "e", "se"), ("s", "sw", "w", "nw"))], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            save_rgba(os.path.join(curdir, f"{UNIT}_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"{UNIT}_{d}_{a}.png")))
    jobs = [["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--cell={CELL}", "--scale=3",
             "--bg=" + BG_DARK, curdir, OUT],
            ["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}",
             f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT]]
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
