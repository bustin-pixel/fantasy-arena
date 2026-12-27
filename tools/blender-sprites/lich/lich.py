"""Lich -- the rare deathless lord of The Bonefields, built on the Necromancer's builder
(tools/blender-sprites/necromancer/necromancer.py, which this file started as a copy of).
The Necromancer's dark original: the family's build and walking staff (right hand), but a bare
skull with burning eyes under a tall crown, a high collar, a long cloak, and a robe that hangs open
over bare ribs and bare leg bones, so the walk is the old pixel Lich's: bone legs striding out of
the cloth. The staff is taller: a violet soul-crystal cradled in a pair of bone horns.

  blender -b --factory-startup -P tools/blender-sprites/lich/lich.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender,
ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region /
normal / depth buffers, and the picture is then DECIDED per pixel -- which material, which of its
three tones, outline, overlap line, rim -- straight in palette colours.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72
(anchor (40, 72)), no ground shadow; lich_<dir>.png, lich_<dir>_{idle,walk,attack,death,
walk_attack}.png (8 frames), lich_corpse_<dir>.png; all eight dirs are rendered (s se e ne n nw w
sw): nothing is mirrored, so the staff is in his right hand in every view. Plus compare.png,
lineup.png, eight.png, corpses.png, walk_attack_compare.png, all.gif, walk_attack.gif and sheets
in out/_views.

What keeps the small things from flickering (the owner's two faults on the Necromancer):
  * THE HEAD IS RIGID. In idle, walk, attack and walk_attack the skull, its crown and its face keep
    the still's orientation and follow the neck in WHOLE pixels (see "the rigid head" in pose()),
    so every frame shows the still's own head picture, moved; it is never re-rasterised at a
    fraction of a pixel. The face (sockets, eyes, nose, teeth) is a stamp chosen per VIEW, not per
    frame, and rides on the same whole-pixel position.
  * Nothing is decided from which side faces the camera per frame: the face template, the crown's
    jewel and the staff head's facing are all keyed by the view.

The walking cast (walk_attack) is the Necromancer's: the cast from the belt up, frame for frame,
over the walk's skirt and feet; the upper body is the attack's own picture, lowered by the walk's
bob in whole pixels. See THE WALKING CAST below.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip the gifs                --out <dir>   --elev 30
  --scale 1.5      the same figure rendered larger (the rare as the dungeon meets him: cell 120, ground point (60, 112),
                   into out_big/); what is stamped or counted in whole pixels has its own larger version (SC below).
                   Without it nothing here is any different.      --cell 176   another cell for it
(--dirs, --anims and --quick skip the gifs and some reports.)

Model axes: X = side, -Y = front, Z = up; the staff is in the RIGHT hand (-X).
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


UNIT = "lich"
HERE = os.path.dirname(os.path.abspath(__file__))
SC = float(arg("--scale", 1))                # 1: the Lich as he was approved; 1.5: the rare, half again as big
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out" if SC == 1 else "out_big")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
GAME = os.path.join(PIX, "blender")          # the reworked roster, as the game has it
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV

# ------------------------------------------------------- the sprite contract --
CELL = 80 if SC == 1 else int(arg("--cell", 8 * math.ceil(80 * SC / 8)))
FRAMES = 8
AX = CELL / 2.0           # the figure's centre line: between pixel columns 39 and 40
BOT_ROW = CELL - 8        # the feet (outline row)
BOT_F = BOT_ROW + 0.35    # no vertex goes below this: a rounded foot still fills the row above the outline
MARGIN = 3                # px that must stay clear at the left, right and top
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
# all eight are rendered: a mirrored view would put the staff in his LEFT hand
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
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
# Every colour is named here; nothing else can reach a cell. All but two are the roster's own
# (the Necromancer's violets and bone, the Knight's gold); 2a2140 is the Lich's body colour in
# src/data/units.ts, and the crystal, eyes and jewels are the old pixel Lich's own 8700bf / e03edd.
OUTLINE = "17141f"       # the roster's shared violet-black: the darkest shade of his own hue
RAMPS = {  # shadow, base, light, rim / glow
    "robe":    ("17141f", "2a2140", "3b2a52", "4f2d79"),
    "mantle":  ("1b1531", "312748", "3b2a52", "704698"),
    "lining":  ("241f2e", "38195d", "4f2d79", "4f2d79"),
    "inside":  ("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
    "bone":    ("6f6a55", "a89e7f", "ded4b4", "dde3ec"),
    "velvet":  ("0d0b12", "241f2e", "38195d", "38195d"),
    "gold":    ("805300", "be862d", "e9bc7a", "e9bc7a"),
    "wood":    ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "gem":     ("8700bf", "8700bf", "e03edd", "dde3ec"),
    "gem_dead": ("38195d", "4f2d79", "704698", "704698"),
}
FX = {"halo": "4f2d79", "halo2": "38195d", "outer": "8700bf", "mid": "e03edd", "core": "dde3ec"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_EYE_HOT, C_SOCKET = ci("e03edd"), ci("dde3ec"), ci("17141f")

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, -0.20, 0.80, True),
    ("sleeve", "robe", 1.0, -0.20, 0.80, True),
    ("mantle", "mantle", 1.0, -0.20, 0.84, True),
    ("collar", "mantle", 1.0, -0.20, 0.84, True),
    ("lining", "lining", 1.0, -0.05, 0.55, False),
    ("inside", "inside", 0.8, 0, 9, False),
    ("hand", "bone", 1.5, -0.55, 0.45, False),
    ("skull", "bone", 1.4, -0.02, 0.55, False),
    ("rib", "bone", 1.5, -0.40, 0.62, False),
    ("horn", "bone", 1.6, -0.10, 0.50, False),
    ("foot", "bone", 1.3, -0.30, 0.55, False),
    ("leg", "bone", 1.7, -0.35, 0.40, False),
    ("cape", "robe", 1.0, -0.20, 0.80, True),
    ("velvet", "velvet", 1.0, 0.10, 0.75, False),
    ("gold", "gold", 1.5, 0.05, 0.78, False),
    ("wood", "wood", 1.4, 0.00, 0.60, False),
    ("gem", "gem", 1.5, -0.05, 0.45, False),
    ("gem_dead", "gem_dead", 1.5, -0.05, 0.45, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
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


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb (region per tri: front / back face), group, smooth, caster)
GROUPS = ["", "skirt", "torso", "mantle", "collar", "arm_r", "arm_l", "hand_r", "hand_l", "staff", "finial", "gem",
          "head", "crown", "rib", "amulet", "foot_l", "foot_r", "cape", "leg_l", "leg_r"]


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


def sheet(fn, nu, nv):
    """Open surface fn(u, v) -> point (not closed in u)."""
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    return verts, faces


def octa(w, d, h, c=(0.0, 0.0, 0.0)):
    """A cut stone: an octahedron, one edge towards -Y (the camera)."""
    V = [(w, 0, 0), (-w, 0, 0), (0, d, 0), (0, -d, 0), (0, 0, h), (0, 0, -h)]
    F = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    return [tuple(np.add(v, c)) for v in V], F


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# --- proportions: the mage family's body as the Necromancer has it (stocky, a big head, a bell of
# robe with the feet under it), stood up straight and a touch longer in the body: a bare skull has
# no hat or cowl above it, and he must still reach the family's height with his crown.
DZ = 0.115                             # taller than the family below the belt: his legs show, and he is a king
Z_WAIST = 0.47 + DZ
NECK = np.array([0.0, -0.015, 0.745 + DZ])
SHO = np.array([0.215, 0.0, 0.700 + DZ])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.215
STAFF_BELOW = 0.67                     # grip -> foot
GEM_Z, GEM_H, GEM_W = 0.685, 0.105, 0.058   # the soul-crystal on the staff: centre above the grip, half height, half width
HUNCH = 3.0                            # degrees the torso leans forward at rest (the Necromancer: 8)
HEAD_PITCH = 5.0                       # the skull looks a little down: a glower
HC = np.array([0.0, -0.045, 0.905 + DZ])    # the cranium's centre

# ---- skirt: a bell of heavy cloth with deep folds and a hem in tatters
SK_NU, SK_NV = 88, 14
_NOTCH = [(-78, 9, 0.095), (-52, 7, 0.055), (-30, 10, 0.120), (-8, 6, 0.050), (12, 9, 0.105), (36, 7, 0.065),
          (58, 10, 0.130), (84, 7, 0.070), (112, 10, 0.110), (140, 8, 0.065), (168, 11, 0.125), (-160, 8, 0.075),
          (-132, 10, 0.110), (-104, 7, 0.060)]


def hem_z(a):
    d = math.degrees(a)
    d = (d + 180) % 360 - 180
    z = 0.006 + 0.012 * hash1(int((d + 180) / 9)) + 0.050 * math.exp(-((d / 50.0) ** 2))   # shorter in front: the feet show
    for c, w, dep in _NOTCH:
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, dep * max(0.0, 1.0 - dd / w))
    return z


def _gap(v):
    """Half the opening of the robe in front, in radians: a slit under the belt, wide at the hem."""
    return math.radians(13.0 + 45.0 * v ** 0.75)


def skirt_fn(u, v):
    a = _gap(v) + (2 * math.pi - 2 * _gap(v)) * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.196 + 0.114 * v ** 0.85
    ry = 0.170 + 0.102 * v ** 0.85
    fold = 1.0 + (0.010 + 0.080 * v) * math.cos(7 * a + 0.6) + 0.028 * v * math.cos(12 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


_sk = sheet(skirt_fn, SK_NU, SK_NV)
P_SKIRT = part("skirt", _sk, "robe", "inside", group="skirt", center=axis_center)
SK_A = np.array([_gap(j / SK_NV) + (2 * math.pi - 2 * _gap(j / SK_NV)) * i / SK_NU for j in range(SK_NV + 1) for i in range(SK_NU + 1)])

# ---- the cloak: from the shoulders to the ground behind him, open in front of the arms (the old sprite's whole back)
CA_NU, CA_NV = 56, 16
CA_TOP = 0.735 + DZ


def _crag(a):
    d = math.degrees(a) % 360
    z = 0.004 + 0.012 * hash1(int(d / 8) + 77)
    for c, w, dep in ((92, 8, 0.10), (113, 7, 0.06), (134, 9, 0.12), (156, 7, 0.055), (178, 9, 0.105), (201, 7, 0.06),
                      (222, 9, 0.125), (246, 7, 0.06), (268, 8, 0.10)):
        z = max(z, dep * max(0.0, 1.0 - abs(d - c) / w))
    return z


def cape_fn(u, v):
    span = math.radians(72.0 + 24.0 * v)
    a = math.pi + (u - 0.5) * 2 * span
    z = CA_TOP - (CA_TOP - _crag(a)) * v
    r = 0.180 + 0.180 * v ** 0.75
    fold = 1.0 + (0.004 + 0.085 * v) * math.cos(8 * a + 1.1) + 0.022 * v * math.cos(13 * a + 0.4)
    return (r * 1.02 * fold * math.sin(a), -r * 0.86 * fold * math.cos(a) + 0.012, z)


part("cape", sheet(cape_fn, CA_NU, CA_NV), "cape", "lining", group="cape", center=axis_center)
CA_V = np.array([j / CA_NV for j in range(CA_NV + 1) for _ in range(CA_NU + 1)])
CA_U = np.array([i / CA_NU for _ in range(CA_NV + 1) for i in range(CA_NU + 1)])
CA_LOW = np.clip((CA_V - 0.36) / 0.64, 0, 1) ** 1.5      # nothing of it moves on its own above the belt

# ---- the legs: bare bone, a thigh and a shin each (built hanging down -Z, one unit long, and stretched to fit)
HIP = np.array([0.080, -0.030, Z_WAIST - 0.045])
LEG_L = 0.256
_thigh = tube([(0.02, 0.040, 0.040), (-0.12, 0.034, 0.034), (-0.80, 0.031, 0.031), (-1.0, 0.043, 0.043), (-1.10, 0.030, 0.030)], seg=10, sub=2)
_shin = tube([(0.02, 0.040, 0.040), (-0.18, 0.034, 0.034), (-0.75, 0.027, 0.027), (-1.0, 0.032, 0.032)], seg=10, sub=2)
for _n in ("l", "r"):
    part("thigh_" + _n, _thigh, "leg", group="leg_" + _n, center=axis_center, caster=False)
    part("shin_" + _n, _shin, "leg", group="leg_" + _n, center=axis_center, caster=False)
part("pelvis", superellipsoid(0.235, 0.150, 0.085, 0.8, 0.8, U=14, V=6, c=(0.0, -0.035, Z_WAIST - 0.045)), "leg", group="torso", caster=False)

# ---- torso, a belt of dull gold
_TOR = [(z_ + DZ, rx_, ry_) for z_, rx_, ry_ in
        ((0.41, 0.196, 0.170), (0.50, 0.204, 0.174), (0.63, 0.210, 0.174), (0.705, 0.186, 0.156), (0.738, 0.110, 0.100))]
part("torso", tube(_TOR, seg=28), "robe", group="torso")
part("belt", tube([(0.400 + DZ, 0.218, 0.190), (0.424 + DZ, 0.232, 0.203), (0.448 + DZ, 0.218, 0.190)], seg=28, sub=1,
                  caps=(False, False)), "gold", group="torso", center=axis_center)
_blt = PARTS[-1]           # ... gold only where it crosses the front: no scraps of it between arm and cloak from the side or behind
_bc = _blt["V"][_blt["F"]].mean(1)
_blt["rf"] = _blt["rb"] = np.where(np.abs(np.degrees(np.arctan2(_bc[:, 0], -_bc[:, 1]))) < 50.0, RI["gold"], RI["robe"])


def _tor_r(z):
    zs = [s[0] for s in _TOR[:4]]
    return float(np.interp(z, zs, [s[1] for s in _TOR[:4]])), float(np.interp(z, zs, [s[2] for s in _TOR[:4]]))


# ---- the ribcage breastplate: three ribs of bone and a breastbone, strapped over the robe
RIB_Z = (0.655 + DZ, 0.572 + DZ, 0.489 + DZ)


def _rib(z0, half):
    pts = []
    for k in range(15):
        a = math.radians(-half + 2 * half * k / 14)
        rx, ry = _tor_r(z0)
        pts.append((rx * 1.045 * math.sin(a), -ry * 1.045 * math.cos(a) - 0.004, z0 - 0.075 * (1 - math.cos(a))))
    return sweep(pts, 0.0145, seg=6)


# the robe is open over the chest: the ribs stand on the dark inside it
part("chest", sheet(lambda u, v: ((_tor_r(0.45 + DZ + 0.25 * v)[0] * 1.015) * math.sin(math.radians(-42 + 84 * u)),
                                  -(_tor_r(0.45 + DZ + 0.25 * v)[1] * 1.015) * math.cos(math.radians(-42 + 84 * u)), 0.45 + DZ + 0.25 * v), 12, 8),
     "inside", group="torso", caster=False, center=axis_center)
_ribs = [_rib(z, h) for z, h in zip(RIB_Z, (36, 38, 28))]
_ribs.append(sweep([(0.0, -_tor_r(0.48 + DZ)[1] * 1.06, 0.485 + DZ), (0.0, -_tor_r(0.60 + DZ)[1] * 1.07, 0.60 + DZ),
                    (0.0, -_tor_r(0.665 + DZ)[1] * 1.06, 0.668 + DZ)], 0.013, seg=6, up=(0, 1, 0)))
part("ribs", merge(*_ribs), "rib", group="rib", caster=False, center=axis_center)

# ---- mantle: a ragged shoulder cape, cut away in front (the breastplate shows), long down the back
MA_NU, MA_NV = 72, 9
MA_TOP = 0.790 + DZ


def _mrag(a):
    d = (math.degrees(a) + 180) % 360 - 180
    r = 0.10 * hash1(int((d + 180) / 12) + 31)
    for c, w, dep in ((-115, 13, 0.14), (-62, 10, 0.12), (28, 11, 0.20), (75, 10, 0.12), (128, 12, 0.16),
                      (165, 9, 0.22), (-160, 10, 0.26)):
        dd = abs((d - c + 180) % 360 - 180)
        r = max(r, dep * max(0.0, 1.0 - dd / w))
    return r


def mantle_fn(u, v):
    a = 2 * math.pi * u
    aw = (a + math.pi) % (2 * math.pi) - math.pi
    vv = v * (1.0 - _mrag(a) * 0.55)
    back = math.exp(-(((a - math.pi) / 0.75) ** 2))
    front = math.exp(-((aw / 0.80) ** 2))
    z = MA_TOP - (0.215 - 0.105 * front + 0.110 * back) * vv ** 1.45
    s = math.sin(min(vv * (1.0 + 0.10 * back), 1.0) * math.pi / 2) ** 0.80
    rx = 0.130 + (0.282 - 0.130) * s
    ry = 0.118 + (0.222 - 0.118 - 0.022 * front + 0.045 * back) * s
    fold = 1.0 + 0.045 * vv * math.cos(6 * a + 1.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.008, z)


P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "inside", group="mantle", center=axis_center)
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


# ---- the high collar: stands up behind the skull, open in front, its wings highest at the sides
CO_NU, CO_NV = 44, 6
CO_BASE, CO_SPAN = 0.715 + DZ, 124.0


def collar_fn(u, v):
    d = (u - 0.5) * 2 * CO_SPAN            # degrees round from the back
    a = math.radians(180 + d)
    ad = abs(d)
    h = 0.150 + 0.085 * ease(ad / 90) if ad <= 90 else 0.235 - 0.205 * ((ad - 90) / (CO_SPAN - 90)) ** 0.8
    z = CO_BASE + h * v
    rx = 0.150 + 0.125 * v ** 1.2
    ry = 0.132 + 0.092 * v ** 1.2
    return (rx * math.sin(a), -ry * math.cos(a) + 0.020, z)


part("collar", sheet(collar_fn, CO_NU, CO_NV), "collar", "lining", group="collar", center=axis_center)

# ---- the phylactery: a violet stone at the throat, where the mantle parts
AMULET = _mantle_front(0.712 + DZ, 0.0) + (0.0, -0.022, 0.0)
part("amulet", octa(0.047, 0.040, 0.058, c=tuple(AMULET)), "gem", group="amulet", smooth=False, caster=False)

# ---- sleeves (built hanging down -Z from the shoulder) and bone hands
_sleeve = tube([(0.040, 0.070, 0.070), (-0.010, 0.100, 0.100), (-0.090, 0.098, 0.100), (-0.150, 0.110, 0.116),
                (-0.215, 0.136, 0.146)], seg=20, caps=(True, False))
part("arm_r", _sleeve, "sleeve", "inside", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "inside", group="arm_l", center=axis_center, caster=False)
for _p in PARTS[-2:]:       # the shoulder end is cloth on both sides: only the open cuff shows a dark inside
    _p["rb"][_p["V"][_p["F"]].mean(1)[:, 2] > -0.10] = RI["sleeve"]
_hand = merge(superellipsoid(0.098, 0.098, 0.105, 0.85, 0.85, U=12, V=8),
              tube([(0.0, 0.026, 0.026), (0.20, 0.026, 0.026)], seg=8, sub=1))      # and the forearm's bone up into the sleeve
part("hand_r", _hand, "hand", group="hand_r", caster=False)
part("hand_l", _hand, "hand", group="hand_l", caster=False)

# ---- the skull (head space = model space at rest): a cranium and a jaw; the face is stamped (see shade())
_skull = merge(superellipsoid(0.286, 0.310, 0.250, 0.92, 0.95, U=18, V=10, c=tuple(HC)),
               superellipsoid(0.186, 0.175, 0.165, 0.55, 0.70, U=12, V=6, c=(0.0, HC[1] - 0.066, HC[2] - 0.132)))
part("skull", _skull, "skull", group="head")
FACE_C = HC + (0.0, -0.155, -0.020)                  # the middle of the face, on the bone
EYE_L, EYE_R = HC + (0.068, -0.150, 0.000), HC + (-0.068, -0.150, 0.000)
# ... and the crown: tall, of old dull gold, five long points round a cap of dark violet. It sits high on the cranium.
CR_Z = HC[2] + 0.062
part("crown", tube([(CR_Z, 0.137, 0.150, 0.0, HC[1]), (CR_Z + 0.036, 0.142, 0.152, 0.0, HC[1]),
                    (CR_Z + 0.080, 0.150, 0.156, 0.0, HC[1])], seg=24, sub=1, caps=(False, False)),
     "gold", "velvet", group="crown", caster=False, center=lambda p: (0.0, HC[1], p[2]))
part("cap", superellipsoid(0.262, 0.280, 0.170, 0.8, 1.0, U=16, V=8, c=(0.0, HC[1], CR_Z + 0.015)), "velvet", group="crown", caster=False)
HEAD_PARTS = {"skull", "crown", "cap"}
for _k, _ang in enumerate((0, 72, 144, 216, 288)):
    _cx, _cy = 0.146 * math.sin(math.radians(_ang)), -0.152 * math.cos(math.radians(_ang))
    _h = 0.215 if _ang == 0 else 0.145
    part("spike%d" % _k, tube([(CR_Z + 0.050, 0.042, 0.042, _cx, HC[1] + _cy),
                               (CR_Z + 0.050 + 0.45 * _h, 0.027, 0.027, _cx * 1.06, HC[1] + _cy * 1.04),
                               (CR_Z + 0.050 + _h, 0.006, 0.006, _cx * 1.12, HC[1] + _cy * 1.08)], seg=8, sub=1),
         "gold", group="crown", caster=False)
    HEAD_PARTS.add("spike%d" % _k)
JEWEL = np.array([0.0, HC[1] - 0.156, CR_Z + 0.040])     # the stone on the crown's brow (a stamp)

# ---- staff (origin at the grip, +Z up the shaft): dark wood banded with gold, a pair of bone horns, the soul-crystal
SHAFT_TOP = 0.530
_shaft = [(0.010, 0.0, -STAFF_BELOW), (0.0, 0.0, -0.44), (-0.012, 0.004, -0.29), (0.006, 0.0, -0.14), (0.0, 0.0, 0.0),
          (0.010, -0.004, 0.13), (-0.006, 0.0, 0.26), (0.004, 0.0, 0.40), (0.0, 0.0, SHAFT_TOP)]
_shaft = catmull(_shaft, 4)


def _shaft_r(t):
    return 0.0255 * (1.0 + 0.14 * math.sin(t * 23.0) * math.sin(t * 7.0)) * (0.94 + 0.12 * t)


part("shaft", sweep(_shaft, _shaft_r, seg=8), "wood", group="staff", caster=False)
part("bands", merge(tube([(0.215, 0.040, 0.040), (0.240, 0.040, 0.040)], seg=10, sub=1),
                    tube([(SHAFT_TOP - 0.045, 0.036, 0.036), (SHAFT_TOP + 0.010, 0.062, 0.062), (SHAFT_TOP + 0.040, 0.046, 0.046)],
                         seg=10, sub=1),
                    tube([(-STAFF_BELOW + 0.010, 0.034, 0.034), (-STAFF_BELOW + 0.050, 0.034, 0.034)], seg=10, sub=1)),
     "gold", group="staff", caster=False)
_HORN = catmull([(0.036, 0.0, SHAFT_TOP + 0.020), (0.090, 0.0, SHAFT_TOP + 0.050), (0.118, 0.0, GEM_Z - 0.030),
                 (0.112, 0.0, GEM_Z + 0.055), (0.078, 0.0, GEM_Z + 0.125)], 4)
_horn = sweep(_HORN, lambda t: 0.030 * (1.0 - 0.80 * t) + 0.004, seg=8, up=(0, 1, 0))
part("horns", merge(_horn, moved(_horn, M=np.diag([-1.0, 1.0, 1.0]))), "horn", group="finial", caster=False,
     center=lambda p: (math.copysign(float(np.interp(p[2], [q[2] for q in _HORN], [q[0] for q in _HORN])), p[0]), 0.0, p[2]))
part("gem", octa(GEM_W, GEM_W, GEM_H, c=(0.0, 0.0, GEM_Z)), "gem", group="gem", smooth=False, caster=False)
STAFF_PARTS = {"shaft", "bands", "horns", "gem"}

# ---- feet: bare bone under the hem
_foot = superellipsoid(0.110, 0.205, 0.085, 0.8, 0.9, U=12, V=6, c=(0.0, -0.02, 0.042))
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

# the projection. The scale is a hair (3%) over the Necromancer's own fitted 40.87, FIXED (the family's body
# size is not fitted to this unit); the origin row AY is seated per view in the render loop.
S_PX, AY = 42.0 * SC, 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


DG = 0.070                             # the grip stands this much higher than the Necromancer's
G_REST = np.array([-0.500, 0.000, 0.600 + DG])
A_REST = unitv((-0.04, 0.0, 1.0))
LH_REST = np.array([0.300, -0.215, 0.440 + DZ])
# per view: the head turns a little towards the picture plane, and the staff arm reaches less where
# it would otherwise stand in front of the body. These are the Necromancer's own (approved) entries:
# the three left-facing views (225, 270, 315) have the staff hand on the FAR side of the body. True
# perspective draws a far staff higher up the cell, so there the grip is brought in towards the
# body's mid-plane (reach) and carried a little ahead of him.
#   h_pitch the head tips a little to the picture as well (up in the front views, down from behind), so the crown stands
#           up as a crown and the face is not lost under it
#   thrust  how much of the cast's forward thrust is kept (forward is up the cell in nw, left in w)
#   late    the falling staff stays behind the body until this much of the fall is done
#   back    ... and first swings this far behind his mid-plane
#   sink    the staff stands this much lower (its foot is out of sight behind the robe), so its head stays inside the cell:
#           nw carries it AHEAD of him. The Necromancer's entry holds it behind the body there, and the owner saw that as
#           "too far back" on the Lich (2026-12-24)
#   swing   how much of the walking staff's fore-aft swing is kept
VIEW_TWEAK = {0: dict(h_yaw=0.0, h_pitch=-13.0, reach=1.0, gy=0.0, raise_=0.75), 45: dict(h_yaw=-14.0, h_pitch=-11.0, reach=1.07, gy=0.0, raise_=0.9, thrust=0.1, swing=0.4),
              90: dict(h_yaw=-16.0, h_pitch=-5.0, reach=0.56, gy=-0.40, raise_=1.0, swing=0.45), 135: dict(h_yaw=0.0, h_pitch=5.0, reach=1.0, gy=0.0, raise_=0.8, swing=0.4),
              180: dict(h_yaw=0.0, h_pitch=9.0, reach=1.0, gy=0.0, raise_=0.25),
              225: dict(h_yaw=0.0, h_pitch=5.0, reach=1.0, gy=-0.05, sink=0.13, raise_=0.08, thrust=0.4, late=0.6),
              270: dict(h_yaw=16.0, h_pitch=-5.0, reach=0.14, gy=-0.44, raise_=0.10, thrust=0.5, late=0.6, back=0.24, swing=0.6),
              315: dict(h_yaw=14.0, h_pitch=-11.0, reach=0.66, gy=-0.24, raise_=0.40, thrust=0.7, late=0.6, back=0.24)}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0, h_free=False,  # the skull (h_up in px; the turns only when it is free)
        G=G_REST.copy(), A=A_REST.copy(),                            # staff: grip point, shaft direction (root space)
        lh=LH_REST.copy(),                                           # left hand target (torso space)
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.006, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.004, 0.0), m_lift=0.0,           # mantle
        feet=((0.100, -0.165, 0.0, 10.0), (-0.100, -0.090, 0.0, -10.0)),   # x, y, z, toe-out (left, right): the left a little ahead
        cape=(0.0, 0.0, 0.006, 0.0),                                 # the cloak's fall: sway, trail behind him, ripple and its phase
        pulse=1, burst=0.0, burst_r=0.0, sparks=0.0, glow=0.0, eyes=0, dead=False,
        collapse=0.0, fall=0.0, skull=0.0, skull_up=0.0, wisp=None)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame         0     1      2      3      4      5      6     7
# the staff rises and tips back (1, 2), is thrust forward as the curse goes (3), held (4, 5), and comes home
A_BZ = [spx(v) for v in (0, -1, 1, 2, 2, 1, 0, 0)]     # px
A_PITCH = [0, 6, -3, -8, -6, -2, 2, 0]
A_YAW = [0, 8, 2, -7, -6, -3, 1, 0]
A_ROLL = [0, -3, 1, 3, 3, 1, -1, 0]
A_HUP = [0, 0, -1, 0, 0, 0, 1, 0]      # px (one at any size: a nod)
A_G = [None, (-0.440, -0.030, 0.570), (-0.470, -0.080, 0.770), (-0.450, -0.110, 0.860), (-0.455, -0.105, 0.845),
       (-0.480, -0.060, 0.745), (-0.500, 0.000, 0.585), None]
A_A = [None, (-0.02, 0.12, 1.0), (-0.07, -0.02, 1.0), (-0.12, -0.16, 1.0), (-0.11, -0.14, 1.0), (-0.07, -0.05, 1.0),
       (-0.04, 0.02, 1.0), None]
A_LH = [None, (0.265, -0.190, 0.470), (0.365, -0.060, 0.430), (0.425, 0.020, 0.430), (0.420, 0.010, 0.420),
        (0.375, -0.080, 0.415), (0.320, -0.180, 0.430), None]     # the free arm is flung out and down, clear of the robe
A_FLARE = [0, -0.03, 0.03, 0.13, 0.10, 0.05, -0.02, 0]
A_MLIFT = [0, -0.2, 0.4, 1.0, 0.8, 0.4, -0.1, 0]
A_PULSE = [1, 1, 2, 3, 2, 2, 1, 1]                     # the crystal: 1 its one-ring glow, 2 two rings, 3 white-hot
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [v * SC for v in (0, 0, 0, 9.0, 10.5, 12.5, 0, 0)]        # the burst's radius, then the ring of motes it leaves
A_SPARKS = [0, 0, 0, 0, 1.0, 2.0, 0, 0]
A_GLOW = [0.0, 0.0, 0.55, 1.0, 0.80, 0.50, 0.0, 0.0]
A_EYES = [0, 0, 1, 2, 2, 1, 0, 0]

# the old sprite's walk: long strides of bare bone out of the open robe, the cloak swinging behind
W_STEP, W_Y, W_LIFT = 0.165, -0.105, 0.075
W_BOB = [-1, -2, -1, 0, -1, -2, -1, 0]                 # px: sinks onto each step, rises over it
if SC != 1:
    W_BOB = [-2, -3, -1, 0, -2, -3, -1, 0]             # ... and larger: half again, still in whole pixels


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # the shoulders rise a pixel (habit: nothing breathes in there)
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and the skull follows a frame late
        if SC != 1:                                            # larger: two pixels, one at a time
            up, head = [0, 1, 1, 2, 2, 1, 1, 0][f], [0, 0, 1, 1, 2, 2, 1, 1][f]
        C.update(b=(0, 0, px_up(up)), h_up=head - up,
                 sway=(0.022 * math.sin(ph - 0.8), 0.010 * math.sin(ph - 1.6)), flut=(0.014, ph),
                 cape=(0.018 * math.sin(ph - 1.2), 0.0, 0.013, ph - 0.6),
                 m_flut=(0.006, ph - 0.7), lh=LH_REST + (0, 0, 0.5 * SC * PXZ * math.sin(ph - 1.5)),
                 pulse=[1, 1, 1, 1, 2, 2, 2, 2][f])
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.085, -W_STEP * c + W_Y, W_LIFT * max(0.0, -s), 6.0)
        fr = (-0.085, W_STEP * c + W_Y, W_LIFT * max(0.0, s), -6.0)
        # the staff is a walking staff: planted at 0, the body walks past it, lifted and swung on 4..7
        if f < 4:
            foot = np.array([-0.500, -0.100 + 0.180 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([-0.500, 0.080 - 0.180 * ease(t), 0.075 * math.sin(math.pi * t)])
        G = np.array([-0.500, -0.030 + 0.020 * c, G_REST[2] - 0.005 + px_up(bob)])
        C.update(b=(0.012 * s, -0.008, px_up(bob)), pitch=4.0 + 1.5 * math.cos(2 * ph), yaw=5.0 * s, roll=2.4 * s,
                 h_up=lag - bob,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.075 * c, 0.02 + 0.02 * math.cos(2 * ph)),
                 sway=(-0.022 * math.sin(ph - 0.7), 0.022 + 0.014 * math.cos(2 * ph - 0.6)),
                 knee=(0.060 * max(0.0, math.cos(ph - 0.5)), 0.060 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.016, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.010 * math.sin(ph - 0.9), 0.014 + 0.008 * math.cos(2 * ph - 0.9)), m_flut=(0.008, 2 * ph - 0.6),
                 cape=(-0.050 * math.sin(ph - 0.9), 0.050 + 0.030 * math.cos(2 * ph - 0.8), 0.016, 2 * ph),
                 m_lift=0.25 + 0.25 * math.cos(2 * ph - 1.4), feet=(fl, fr),
                 pulse=[1, 1, 1, 1, 2, 2, 2, 2][f])
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0 or i == FRAMES - 1:
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], roll=A_ROLL[i], h_up=A_HUP[i],
                 G=G_REST if A_G[i] is None else np.array(A_G[i]) + (0, 0, DG), A=A_REST if A_A[i] is None else unitv(A_A[i]),
                 lh=LH_REST if A_LH[i] is None else np.array(A_LH[i]) + (0, 0, DZ),
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.008 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 m_lift=A_MLIFT[i], m_flut=(0.006 + 0.008 * A_MLIFT[i], ph * 2),
                 cape=(0.0, 0.25 * A_FLARE[i], 0.008 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 pulse=A_PULSE[i], burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i],
                 glow=A_GLOW[i], eyes=A_EYES[i])
    elif anim == "death":
        # struck (1), sags (2), the robe empties and sinks and the skull drops with it (3-5), lies still (6 = 7 = the corpse)
        i = min(int(f) % FRAMES, FRAMES - 2)
        if i == 0:
            return channels("idle", 0, view_deg)
        ph = 2 * math.pi * i / FRAMES
        C.update(skull=[0, 0, 0.05, 0.42, 0.82, 1.0, 1.0][i], skull_up=[0, 0, 0, 0, 0, 0.035, 0][i],
                 collapse=[0, 0, 0.22, 0.55, 0.86, 1.05, 1.0][i], fall=[0, 0.04, 0.28, 0.62, 0.93, 1.0, 1.0][i],
                 b=(0, 0.02 if i == 1 else 0.0, px_up([0, spx(1), 0, 0, 0, 0, 0][i])),
                 pitch=[0, -11, 7, 10, 6, 0, 0][i], roll=[0, 3, -4, -3, 0, 0, 0][i],
                 h_pitch=[0, -15, 9, 0, 0, 0, 0][i], h_free=True,
                 lh=LH_REST + [(0, 0, 0), (0.11, 0.14, 0.04), (0.05, 0.04, 0.02), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0][i],
                 flut=(0.006, ph * 2), pulse=[1, 2, 1, 0, 0, 0, 0][i], dead=i >= 3,
                 glow=[0, 0.3, 0.0, 0, 0, 0, 0][i], eyes=[0, 2, 0, -1, -1, -1, -1][i],
                 wisp=[None, None, None, (0.50, 0.06), (0.55, 0.16), (0.40, 0.30), None][i])
    return C


# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while he casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the belt up it IS the attack, frame for
# frame -- the same channels, staff, crystal, burst and eyes -- and under it the walk takes one whole cycle (the left
# foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the feet, the hem, and the row nothing may fall below); the finished picture
#     is then moved down by the bob. So the rays meet the upper body exactly as they do in the attack, the shading
#     carries from frame to frame exactly as the attack's does, and it all comes out as the attack's own pixels, a
#     row or two lower on the frames the walk dips.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but shorter and it stays under the robe where the cast stands; the robe's trail to the rear is cut down.
#   * Nothing is reseated: the figure stands where the attack stands, on the attack's ground row.
#   * The staff is the attack's: where the bob would push its foot under the ground row, the foot is simply cut there.
#   * Something always stands on the ground row, as in every other clip: on a frame where the step leaves the whole
#     figure a fraction of a pixel short of it, whatever comes nearest -- a foot or the hem -- is set down on it
#     (WA_PRESS logs each one).
WA_STEP = 0.095          # the feet go this far either side of WA_Y (the walk: 0.170)
WA_Y = -0.115            # the middle of the step (the cast stands with its feet at -0.165 and -0.090; the walk's middle is -0.105)
WA_LIFT = 0.055          # how high a free foot swings (the walk: 0.075)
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
    cx, cy, camp, cph = C["cape"]
    C.update(clip="walk_attack", ground=WA_UP[i],
             cape=(cx - 0.030 * math.sin(ph - 0.9), cy + 0.015 + 0.012 * math.cos(2 * ph - 0.8), max(camp, 0.012), cph),
             feet=((0.100, WA_Y - WA_STEP * c, z0 + WA_LIFT * max(0.0, -s), 8.0),
                   (-0.100, WA_Y + WA_STEP * c, z0 + WA_LIFT * max(0.0, s), -8.0)),
             sway=(sx - WA_SWAY * 0.022 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.022 + WA_SWAY * 0.014 * math.cos(2 * ph - 0.6)),
             knee=(WA_KNEE * 0.060 * max(0.0, math.cos(ph - 0.5)), WA_KNEE * 0.060 * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(amp, 0.012), fph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


SINKS = {"skirt", "torso", "belt", "mantle", "collar", "cape", "chest"}                 # cloth: sinks and spreads as the robe empties
VANISH = {"arm_r", "arm_l", "hand_r", "hand_l", "foot_l", "foot_r", "ribs", "amulet", "pelvis",
          "thigh_l", "thigh_r", "shin_l", "shin_r"}
B0 = T((0, 0, Z_WAIST)) @ R4(ypr(0.0, HUNCH, 0.0)) @ T((0, 0, -Z_WAIST))   # the torso at rest
XV = np.array([1.0, 0.0, 0.0])


def _sunk(P, col):
    """Where a point of the emptying robe ends up."""
    P = np.array(P, dtype=float)
    P[..., :2] *= 1.0 + 0.24 * min(col, 1.0) * np.clip(1.1 - P[..., 2:3] * 1.6, 0.2, 1)
    P[..., 2] = P[..., 2] * (1.0 - 0.75 * col)
    return P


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
    col = C["collapse"]
    # ---- the rigid head. At rest the skull sits on the neck, turned a little to the picture (h_yaw, per view) and
    # looking a little down. In idle, walk and the casts it KEEPS that orientation and follows the neck's move on
    # screen rounded to whole pixels (and its true move in depth): every frame shows the still's own head, moved.
    H0 = B0 @ T(NECK) @ R4(ypr(tw["h_yaw"], HEAD_PITCH - HUNCH + tw["h_pitch"], 0.0)) @ T(-NECK)
    if C["h_free"]:      # the death: it is knocked back, then drops onto the heap and rolls over, gaping at the sky
        H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
             @ R4(ypr(C["h_yaw"] + tw["h_yaw"], C["h_pitch"] + HEAD_PITCH - HUNCH + tw["h_pitch"], C["h_roll"])) @ T(-NECK))
        HW = ROOT @ H
        hf = C["skull"]
        if hf > 0:       # it drops off the sinking robe, rolls, and comes to rest on the ground in front of the heap,
            side_ = -1.0 if (ROOT[:3, :3] @ G_REST)[0] < 0 else 1.0       # on the side away from the staff's head
            q0 = Matrix(HW[:3, :3].tolist()).to_quaternion()
            yaw_ = (view_deg + 180.0) % 360.0 - 180.0
            q1 = Matrix((rot("y", -side_ * 42.0) @ rot("z", max(-24.0, min(24.0, 0.3 * yaw_))) @ rot("x", -22.0)).tolist()).to_quaternion()
            c0 = xform(HW, HC)
            c1 = np.array([-side_ * 0.150, -0.150, 0.150 + C["skull_up"]])
            t_ = np.array([hf, hf, hf ** 1.6])                            # out first, then down
            HW = T(c0 * (1 - t_) + c1 * t_) @ R4(np.array(q0.slerp(q1, hf).to_matrix())) @ T(-HC)
    else:
        n0 = xform(ROOT @ B0, NECK)
        n1 = xform(ROOT @ B, NECK + (0, 0, px_up(C["h_up"])))
        d = project(n1) - project(n0)
        HW = T(XV * (round(float(d[0])) / S_PX) - UPV * (round(float(d[1])) / S_PX) + VIEW * float((n1 - n0) @ VIEW)) @ ROOT @ H0
    M = {}
    for n in ("torso", "belt", "chest", "ribs", "collar", "amulet"):
        M[n] = B
    # arms: aimed from the shoulder at the hand, stretched to reach it
    G = np.array(C["G"], dtype=float) * (tw["reach"], 1, 1) + (0, tw["gy"], 0)
    G[2] = G_REST[2] + (G[2] - G_REST[2]) * (tw["raise_"] if G[2] > G_REST[2] else 1.0)
    A = unitv(C["A"])
    if anim == "attack" and "thrust" in tw:      # far-side views: less of the cast's forward thrust (it reads as height there)
        G[1] = tw["gy"] + (G[1] - tw["gy"]) * tw["thrust"]
        A = unitv(A * (1.0, tw["thrust"], 1.0))
    if anim == "walk" and view_deg in (135, 180, 225):      # from behind the cloak hides the legs: a stride that stays under it
        C["feet"] = tuple((x_, -0.050 + 0.55 * (y_ - W_Y), z_, t_) for x_, y_, z_, t_ in C["feet"])      # (no toe pokes out for one frame)
    if anim == "walk" and "swing" in tw:         # ... and less of the walking staff's fore-aft swing
        A = unitv(A * (1.0, tw["swing"], 1.0))
    sink = tw.get("sink", 0.0) * (1.0 - ease(C["fall"]))
    G[2] -= sink
    fin_yaw = -float(view_deg)                   # the horns and the crystal face the picture in every view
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
        y0 = (fin_yaw + 90.0) % 180.0 - 90.0     # ... and the horns come to lie flat on the ground
        fin_yaw = lerp(y0, 90.0 if y0 >= 0 else -90.0, t)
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
    M["shaft"] = M["bands"] = T(G) @ R4(Rs)
    M["horns"] = M["gem"] = T(G) @ R4(Rs) @ R4(rot("z", fin_yaw))
    gem_c = G + A * GEM_Z
    hip_b = np.zeros(3) if anim == "idle" else np.array(C["b"])      # he stands still while the shoulders rise: the legs do not flex
    M["pelvis"] = T(hip_b)
    for sd, sx_, (x, y, z, toe) in zip(("l", "r"), (1.0, -1.0), C["feet"]):
        # a foot that steps towards the camera would go below the cell's ground row: it is set down ON the row, whole
        toe_w = xform(ROOT @ T((x, y, 0.0)) @ R4(rot("z", toe)), PARTS[PN["foot_" + sd]]["V"])
        low_ = float((toe_w @ UPV).min()) - (AY - BOT_F + gpx) / S_PX
        zf = max(z, z * 0.6 - low_ / math.cos(ELEV)) if low_ < 0 else z
        M["foot_" + sd] = T((x, y, zf)) @ R4(rot("z", toe) @ rot("x", C.get("heel", (0, 0))[0 if sd == "l" else 1]))
        hip = HIP * (sx_, 1, 1) + hip_b
        ank = np.array([x, y + 0.035, zf + 0.060])
        d = ank - hip
        L = max(float(np.linalg.norm(d)), 1e-6)
        l1 = max(LEG_L, L / 2 + 1e-4)                    # a leg that is a little short simply reaches
        u_ = d / L
        fwd = np.array([0.10 * sx_, -1.0, 0.0])
        fwd = unitv(fwd - u_ * float(fwd @ u_))
        kn = hip + d / 2 + fwd * math.sqrt(max(l1 * l1 - L * L / 4, 0.0))
        for nm, p0, p1 in (("thigh_", hip, kn), ("shin_", kn, ank)):
            M[nm + sd] = T(p0) @ R4(aim((0, 0, -1), (0, -1, 0), p1 - p0, (0, -1, 0.3))) @ np.diag([1.0, 1.0, float(np.linalg.norm(p1 - p0)), 1.0])

    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n in HEAD_PARTS:
            Vw = xform(HW, p["V"])
            over = (BOT_F - AY) / S_PX + Vw @ UPV
            Vw[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
            W[p["off"]:p["off"] + len(p["V"])] = Vw
            continue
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
        elif n == "cape":        # hangs from the shoulders; its lower half swings, trails and ripples
            P = xform(B, p["V"])
            V = p["V"] + np.array(C["b"])                                 # low down it does not turn with the shoulders
            w = np.clip(p["V"][:, 2] / CA_TOP, 0, 1)[:, None] ** 0.8
            P = V + w * (P - V)
            cx, cy, camp, cph = C["cape"]
            P[:, 0] += CA_LOW * (cx + camp * np.sin(14.0 * CA_U + 5.0 * CA_V - cph))
            P[:, 1] += CA_LOW * (cy + camp * 1.2 * np.cos(11.0 * CA_U + 5.0 * CA_V - cph))
            P[:, :2] *= (1.0 + CA_LOW * C["flare"])[:, None]
            P[:, 2] += CA_LOW * np.clip(cy, 0, 1) * 0.6
            if gpx:
                P[:, 2] += CA_LOW * px_up(gpx)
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
            Vr = _sunk(Vr, col)
            Vr[:, 2] += 0.012 * min(col, 1.0) * np.sin(Vr[:, 0] * 31.0 + Vr[:, 1] * 23.0)
        elif col > 0 and n in VANISH:        # ... and what was inside it is gone
            k = 1.0 - ease((col - 0.15) / 0.36)
            c0 = Vr.mean(0)
            Vr = c0 * (1, 1, 1.0 - 0.70 * min(col, 1.0)) + (Vr - c0) * k
        Vw = xform(ROOT, Vr)
        if col > 0 and n not in STAFF_PARTS:
            Vw[:, 1] += 0.075 * min(col, 1.0)    # the heap spreads away from the ground line, not over it
        over = (BOT_F - AY) / S_PX + Vw @ UPV          # < 0: this vertex would fall below the ground row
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
                over = (BOT_F - AY - gpx) / S_PX + W[sl] @ UPV
                W[sl, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
            WA_PRESS.append((view_deg, int(f), p["name"], round((lo - m) * S_PX, 2)))
    _b = PARTS[PN["belt"]]
    return dict(W=W, C=C, view=view_deg, stands=anim == "idle", strides=anim == "walk" or C.get("clip") == "walk_attack", belt_top=float(project(W[_b["off"]:_b["off"] + len(_b["V"])])[:, 1].min()),
                face=xform(HW, FACE_C), eyes=[xform(HW, EYE_L), xform(HW, EYE_R), xform(HW, HC + (0.0, -0.160, -0.075))], jewel=xform(HW, JEWEL),
                head_c=xform(HW, HC), head_fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), head_up=HW[:3, :3] @ np.array([0, 0, 1.0]),
                hands={n_: xform(ROOT @ M[n_], np.zeros(3)) for n_ in ("hand_r", "hand_l")},
                toes={n_: xform(ROOT @ M[n_], np.array([0.0, -0.118, 0.050])) for n_ in ("foot_l", "foot_r")},
                gem=xform(ROOT, gem_c), body_fwd=(ROOT @ B)[:3, :3] @ np.array([0, -1.0, 0]))


print(f"[lich] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit (fixed)")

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


def clumps(m, least):
    """The pixels of m that belong to a joined-up patch of at least `least` pixels."""
    keep, left = np.zeros_like(m), m.copy()
    while left.any():
        one = np.zeros_like(m)
        one[tuple(np.argwhere(left)[0])] = True
        while True:
            more = grow(one, N8) & left
            if (more == one).all():
                break
            one = more
        if one.sum() >= least:
            keep |= one
        left &= ~one
    return keep


LINE_GAP = 0.055
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index
for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("arm_l", "hand_l"), ("staff", "finial"), ("staff", "gem"),
               ("finial", "gem"), ("staff", "hand_r"), ("head", "crown"), ("rib", "torso"), ("amulet", "mantle"),
               ("amulet", "torso"), ("amulet", "rib"), ("mantle", "collar")):
    GAP[_gi(_a), _gi(_b)] = GAP[_gi(_b), _gi(_a)] = 9.0
for _far in ("torso", "skirt", "arm_r", "arm_l", "rib"):
    GAP[_gi(_far), _gi("mantle")] = 0.014     # the mantle's ragged edge always draws
for _far, _near, _g in (("cape", "mantle", 0.014), ("cape", "collar", 0.02), ("cape", "arm_l", 0.03), ("cape", "arm_r", 0.03), ("cape", "skirt", 0.03),
                       ("skirt", "cape", 0.03), ("torso", "cape", 0.03), ("arm_l", "cape", 0.03), ("arm_r", "cape", 0.03),
                       ("leg_l", "foot_l", 9.0), ("foot_l", "leg_l", 9.0), ("leg_r", "foot_r", 9.0), ("foot_r", "leg_r", 9.0),
                       ("leg_l", "skirt", 0.02), ("leg_r", "skirt", 0.02), ("leg_l", "leg_r", 0.045), ("leg_r", "leg_l", 0.045),
                       ("torso", "leg_l", 9.0), ("torso", "leg_r", 9.0), ("leg_l", "torso", 9.0), ("leg_r", "torso", 9.0)):
    GAP[_gi(_far), _gi(_near)] = _g
GAP[_gi("skirt"), _gi("arm_l")] = GAP[_gi("skirt"), _gi("arm_r")] = 0.035
GAP[_gi("torso"), _gi("arm_l")] = GAP[_gi("torso"), _gi("arm_r")] = 0.035
GAP[_gi("collar"), _gi("head")] = GAP[_gi("collar"), _gi("crown")] = 0.030
RIGID = [_gi(n_) for n_ in ("head", "crown", "rib", "torso", "amulet", "collar")]
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_GEM, G_STAFF, G_FIN = _gi("gem"), _gi("staff"), _gi("finial")


def fx_layer(P):
    """The curse's burst at the crystal, the motes it leaves, and the wisp that leaves the skull when he
    dies, drawn straight on the pixel grid. -> int8 map: 0 nothing, 1 outer, 2 mid, 3 core."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    xc, yc = xx + 0.5, yy + 0.5
    if C["wisp"] is not None:        # the last of him leaves the fallen skull
        size, rise = C["wisp"]
        ax, ay = project(P["head_c"] + (0, 0, 0.10 + rise))
        cx, by = float(round(ax)), float(round(ay)) + 1.0
        ph = rise * 20.0
        Ht = size * (10.0 + 1.0 * math.sin(ph)) * SC
        W0 = size ** 0.7 * 4.1 * SC
        hgt = by - yc
        t = np.clip(hgt / Ht, 0, 1)
        wdt = W0 * (1 - t) ** 0.72 * (1 + 0.20 * np.sin(t * 5.0 + ph))
        wdt = np.where(hgt < 0, np.sqrt(np.maximum(W0 ** 2 - (hgt * 1.3) ** 2, 0)), wdt)
        cen = cx + 1.05 * size * np.sin(t * 4.4 - ph) * t * SC
        F = 1 - np.abs(xc - cen) / np.maximum(wdt, 1e-6)
        ok = (hgt < Ht) & (wdt > 0.3)
        out[ok & (F > 0)] = 1
        out[ok & (F > 0.28) & (t < 0.74)] = 2
    bx_, by_ = project(P["gem"])
    safe = (xx >= MARGIN + 1) & (xx < CELL - MARGIN - 1) & (yy >= MARGIN + 1)
    if C["burst"] > 0:
        dx, dy = xc - round(bx_), yc - round(by_)
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        R = C["burst_r"] * (0.62 + 0.38 * np.abs(np.cos(2 * th)) ** 2.5)     # a four-pointed star
        out[(r < R) & safe] = np.maximum(out[(r < R) & safe], 1)
        out[(r < R * 0.78) & safe] = np.maximum(out[(r < R * 0.78) & safe], 2)
        out[(r < R * 0.56) & safe] = 3
    if C["sparks"] > 0:      # what the burst leaves: motes flung outwards, each a small hard cross, then a dash
        late = C["sparks"] > 1.5
        rad = C["burst_r"]
        for k in range(8):
            if late and k % 2:
                continue
            a = 0.39 + k * 2 * math.pi / 8
            sx, sy = int(round(bx_ + rad * math.cos(a))), int(round(by_ - 1 - rad * math.sin(a) * 0.92 - (2 if late else 0)))
            shape = ((0, 0, 2), (0, -1, 1)) if late else ((0, 0, 3), (1, 0, 2), (-1, 0, 2), (0, 1, 2), (0, -1, 2))
            if SC != 1:      # larger: a cross with a square heart, then a longer dash
                shape = (((0, 0, 2), (0, 1, 2), (0, -1, 1), (0, -2, 1)) if late else
                         ((0, 0, 3), (1, 0, 3), (0, 1, 3), (1, 1, 3), (0, -1, 2), (1, -1, 2), (0, 2, 2), (1, 2, 2),
                          (-1, 0, 2), (-1, 1, 2), (2, 0, 2), (2, 1, 2)))
            for dx_, dy_, tone_ in shape:
                x_, y_ = sx + dx_, sy + dy_
                if 5 <= x_ < CELL - 5 and 5 <= y_ < CELL - 5 and 5 <= sy - 1:
                    out[y_, x_] = max(out[y_, x_], tone_)
    return out


# ---- the face: a stamp per VIEW (never chosen per frame), laid on the skull at the whole-pixel place of the face's
# middle. 'S' socket, 'E' the fire in it, 'N' nose, 'T' the gaps between the teeth, 'J' the line of the jaw.
# The first row's offset from the anchor is (ox, oy); the "three" and "side" templates face the picture's RIGHT.
FACES = {
    "front": (-4, -1, ["SFS..SFS",
                       "SES..SES",
                       "...NN...",
                       "........",
                       "..T.T.T."]),
    "three": (-4, -1, ["SFS.SF",
                       "SES.SE",
                       "....N.",
                       "......",
                       "..T.T."]),
    "side": (-3, -1, ["SF.",
                      "SE.",
                      "..N",
                      "...",
                      ".T."]),
}
if SC != 1:      # the same face with half again as many pixels to it: sockets of four, a fire of two in each
    FACES = {
        "front": (-6, -2, ["SS........SS",
                           "SFSS....SSFS",
                           "SEFS....SFES",
                           "SEES....SEES",
                           ".SS......SS.",
                           ".....NN.....",
                           ".....NN.....",
                           "............",
                           "..T.T..T.T..",
                           "..T.T..T.T.."]),
        "three": (-6, -2, ["SS.....SS",
                           "SFSS..SSF",
                           "SEFS..SFE",
                           "SEES..SEE",
                           ".SS....SS",
                           "......N..",
                           "......NN.",
                           ".........",
                           "..T.T..T.",
                           "..T.T..T."]),
        "side": (-5, -2, ["SS...",
                          "SFSS.",
                          "SEFS.",
                          "SEES.",
                          ".SS..",
                          "....N",
                          "....N",
                          ".....",
                          ".T.T.",
                          ".T.T."]),
    }
FACE_OF = {0: ("front", False), 45: ("three", False), 90: ("side", False), 270: ("side", True), 315: ("three", True)}
JEWEL_VIEWS = (0, 45, 315)
SIDE_BACK = (90, 135, 180, 225, 270)


def bone_lines(img, solid, reg, g, P):
    """At the larger size there is room for the fingers and the toes. Like the face they are stamps on a whole-pixel place
    (the middle of the fist, the tip of the foot), one pattern per view, so they never crawl."""
    dark = REG_COL[RI["hand"], 0]

    def dot(x_, y_, region, group):
        if 0 <= x_ < CELL and 0 <= y_ < CELL and solid[y_, x_] and reg[y_, x_] == RI[region] and g[y_, x_] == _gi(group) and img[y_, x_] != C_OUT:
            img[y_, x_] = dark

    if P["C"]["collapse"] > 0.3:
        return
    away = 1 if P["view"] in (45, 90, 135, 180, 225) else -1       # the side of the fist its knuckles are on
    x0, y0 = (int(math.floor(v_)) for v_ in project(P["hands"]["hand_r"]))
    for dy_ in (-2, 0, 2):
        for k_ in range(3):
            dot(x0 + away * k_, y0 + dy_, "hand", "hand_r")
    if not P["C"].get("open_l"):
        x0, y0 = (int(math.floor(v_)) for v_ in project(P["hands"]["hand_l"]))
        for dx_ in (-2, 0, 2):
            for k_ in range(3):
                dot(x0 + dx_, y0 + 1 + k_, "hand", "hand_l")
    if P["view"] in (0, 45, 90, 270, 315):
        for n_ in ("foot_l", "foot_r"):
            R_ = rot("z", P["view"])                                # (the toe-out is too small to show)
            fx_ = np.array([S_PX * (R_ @ np.array([0.0, 1.0, 0.0]))[0], -S_PX * float((R_ @ np.array([0.0, 1.0, 0.0])) @ UPV)])      # back along the foot
            sx_ = np.array([S_PX * (R_ @ np.array([1.0, 0.0, 0.0]))[0], -S_PX * float((R_ @ np.array([1.0, 0.0, 0.0])) @ UPV)])      # across it
            x0, y0 = (int(math.floor(v_)) for v_ in project(P["toes"][n_]))
            for side_ in (-0.020, 0.020) if P["view"] % 90 == 0 else (-0.032, 0.032):
                for k_ in range(4):
                    q_ = fx_ * (0.012 + 0.016 * k_) + sx_ * side_
                    dot(x0 + int(round(float(q_[0]))), y0 + int(round(float(q_[1]))), "foot", n_)


def view_side(v):
    return v in (90, 270)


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
        if SC != 1:      # what moves in whole pixels (the head always, his chest while he stands) is read afresh: then it is the
            # still's own picture in every frame. Held to the last frame's, which stands a pixel off, its tones would swim.
            fresh = np.isin(B["grp"], RIGID if P["stands"] else RIGID[:2]) & (not C["h_free"])
            solid = np.where(fresh, cov >= A_CUT, solid)
            reg = np.where(fresh, B["reg"], reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    covered = solid
    g = B["grp"]
    # trim that only a scrap of would show past an arm or the cloak's edge is left out of the views it does not belong
    # to: decided once per VIEW, never per frame (the belt's gold from the side and behind; the ribs and the stone in profile)
    v_ = P["view"]
    if v_ in SIDE_BACK:
        reg = np.where((reg == RI["gold"]) & (g == _gi("torso")), RI["robe"], reg)
        reg = np.where((reg == RI["rib"]) | ((reg == RI["gem"]) & (g == _gi("amulet"))), RI["inside"], reg)
    r = np.maximum(reg, 0)
    gem_px = solid & (reg == RI["gem"]) & (g == G_GEM)          # the staff's crystal (not the stone at his throat)
    if C["dead"]:
        r = np.where(gem_px if SC == 1 else reg == RI["gem"], RI["gem_dead"], r)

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
        tone = np.where(keep & ~fresh if SC != 1 else keep, pt, tone)
    # the crystal lights what faces it while the curse goes
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["gem"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.60) ** 2)
        lift = solid & (e > 0.18) & (g != G_GEM) & (g != G_STAFF) & (g != G_FIN)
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
    if C["pulse"] >= 3:          # the hit: the crystal itself goes white-hot
        img[gem_px] = np.where(tone[gem_px] == 0, REG_COL[RI["gem"], 1], REG_COL[RI["gem"], 3])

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
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = C_OUT
    if P["view"] in (135, 180, 225):      # ... and what little of a leg still shows there is shadow
        img[solid & ((reg == RI["leg"]) | (reg == RI["foot"]))] = C_OUT
    if view_side(P["view"]):      # in profile a leg shows as a leg or not at all: no one-pixel slivers past the robe's edge
        legs = solid & ~line & ((reg == RI["leg"]) | (reg == RI["foot"]))
        b2 = legs & shifted(legs, -1, 0, False) & shifted(legs, 0, -1, False) & shifted(legs, -1, -1, False)      # 2 x 2 blocks
        b2 = b2 | shifted(b2, 1, 0, False) | shifted(b2, 0, 1, False) | shifted(b2, 1, 1, False)
        if SC == 1:
            img[legs & ~clumps(b2, 6)] = C_OUT
        else:       # larger: what is too small to be a foot is not there at all (black, it stood out of the robe as lumps)
            scrap = solid & ((reg == RI["leg"]) | (reg == RI["foot"])) & ~grow(clumps(b2, 8 if P["strides"] else 20), N8)      # (a foot that stands still may not peep out for one frame)
            img[scrap] = -1
            solid = solid & ~scrap

    # ---- stamps: the skull's face and the stone on the crown's brow
    skull_px = solid & (reg == RI["skull"])
    view = P["view"]
    bone_sh = REG_COL[RI["skull"], 0]
    if C["collapse"] < 0.5 and view in FACE_OF:
        name, flip = FACE_OF[view]
        ox, oy, rows = FACES[name]
        fx_, fy_ = project(P["face"])
        ax_, ay_ = int(math.floor(fx_)), int(math.floor(fy_))
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == ".":
                    continue
                x_ = ax_ + (ox + i if not flip else -(ox + i))      # a mirrored view: floor() has already moved the anchor a column
                y_ = ay_ + oy + j
                if not (0 <= x_ < CELL and 0 <= y_ < CELL and skull_px[y_, x_]):
                    continue
                if ch == "S":
                    img[y_, x_] = C_SOCKET if C["eyes"] < 2 else C_FX["outer"]
                elif ch == "E":
                    img[y_, x_] = C_SOCKET if C["eyes"] < 0 else C_EYE if C["eyes"] == 0 else C_EYE_HOT
                elif ch == "F":      # the fire licking up out of the socket
                    img[y_, x_] = C_SOCKET if C["eyes"] < 0 else C_FX["outer"] if C["eyes"] == 0 else C_EYE
                elif ch == "N":
                    img[y_, x_] = C_SOCKET
                else:
                    img[y_, x_] = bone_sh
    elif C["collapse"] >= 0.5 and P["head_fwd"] @ VIEW > 0.05:      # the fallen skull: two empty sockets, where they really are
        for e3 in P["eyes"]:
            ex, ey = project(e3)
            wide_ = (0, 1) if SC == 1 or e3 is P["eyes"][2] else (-1, 0, 1, 2)
            for dx_ in wide_:
                for dy_ in wide_ if e3 is not P["eyes"][2] else (0,) if SC == 1 else (0, 1):
                    if len(wide_) == 4 and dx_ in (-1, 2) and dy_ in (-1, 2):      # larger: four across, its corners off
                        continue
                    x_, y_ = int(math.floor(ex - 0.5)) + dx_, int(math.floor(ey - 0.5)) + dy_
                    if 0 <= x_ < CELL and 0 <= y_ < CELL and skull_px[y_, x_]:
                        img[y_, x_] = C_SOCKET
    if C["collapse"] < 0.5 and view in JEWEL_VIEWS:
        jx, jy = project(P["jewel"])
        x_, y_ = int(math.floor(jx)), int(math.floor(jy))
        for dx_, dy_ in ((0, 0),) if SC == 1 else ((0, 0), (-1, 0), (0, 1), (-1, 1)):
            if 0 <= x_ + dx_ < CELL and 0 <= y_ + dy_ < CELL and solid[y_ + dy_, x_ + dx_] and reg[y_ + dy_, x_ + dx_] == RI["gold"]:
                img[y_ + dy_, x_ + dx_] = C_EYE if not dy_ else C_FX["outer"]

    if SC != 1:
        bone_lines(img, solid & ~line, reg, g, P)

    # ---- the cast's effects, behind the figure; the crystal's hard halo; then the outline over everything
    fl = fx_layer(P)
    fl[solid] = 0
    ringm = ~solid & grow(solid)
    alive = not C["dead"] and C["pulse"] >= 1
    halo = ~solid & grow(gem_px) if alive else np.zeros_like(solid)
    halo2 = (~solid & ~ringm & grow(halo)) if (alive and C["pulse"] >= 2) else np.zeros_like(solid)
    if SC != 1 and alive:       # larger: the glow is a ring wider
        halo2 = ~solid & ~ringm & grow(halo)
        if C["pulse"] >= 2:
            halo, halo2 = halo | halo2, ~solid & ~ringm & ~halo2 & ~halo & grow(halo | halo2)
    for k, name in ((1, "outer"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    img[halo2 & (fl == 0)] = C_FX["halo2"] if C["pulse"] < 3 else C_FX["halo"]
    img[ringm & ~halo] = C_OUT
    img[halo & (fl == 0)] = C_FX["halo"] if C["pulse"] < 3 else C_FX["outer"]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0,
                          (halo | halo2)[..., None] * 1.0, np.full(solid.shape + (1,), C["glow"] + C["eyes"] + C["pulse"])], -1)
    return img, dict(solid=covered, reg=np.where(covered, reg, -1), tone=tone, line=line), ref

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
AY_VIEW = {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is seated per view
    AY = 66.0
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for _try in range(4):        # ... and the still's lowest PIXEL has to be the ground row, not only its lowest point
        _c = cast(pose("idle", 0, deg)["W"])
        if np.nonzero((_c["cov"] >= A_CUT).any(1))[0].max() + 1 >= BOT_ROW:      # + 1: the outline
            break
        AY += 0.25
    AY_VIEW[dname] = AY
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            belt_row[(dname, anim, f)] = int(math.floor(P["belt_top"]))
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
    if (dname, "death", FRAMES - 1) in cells:      # the corpse lies still: frames 6 and 7 are one picture
        cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
        refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)].copy()
    for a_ in ("attack", "walk_attack"):           # the cast ends on the still itself (no hysteresis left over)
        for f_ in (0, FRAMES - 1):
            if (dname, a_, f_) in cells and (dname, "idle", 0) in cells and not (a_ == "walk_attack" and WA_UP[f_]):
                cells[(dname, a_, f_)] = cells[(dname, "idle", 0)].copy()
    for f in range(FRAMES):      # the walking cast was cast with the ground raised by the bob: now the picture goes down by it
        if (dname, "walk_attack", f) in cells and WA_UP[f]:
            cells[(dname, "walk_attack", f)] = shifted(cells[(dname, "walk_attack", f)], WA_UP[f], 0, -1)
            refs[(dname, "walk_attack", f)] = shifted(refs[(dname, "walk_attack", f)], WA_UP[f], 0, 0.0)
    print(f"[lich] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[lich] colours used: {len(used)} (limit 32): {' '.join(used)}")
if not PARTIAL:      # the roster's master palette = the union of every still's colours (old sprites and reworked ones)
    master = set()
    n_st = 0
    for folder_ in (PIX, GAME):
        for fn_ in sorted(os.listdir(folder_)):
            if fn_.endswith(".png") and not fn_.startswith(UNIT + "_") and not any(fn_.endswith(s_) for s_ in ("_idle.png", "_walk.png", "_attack.png", "_death.png", "_walk_attack.png")):
                im_ = load_rgba(os.path.join(folder_, fn_))
                if im_.shape[:2] == (CELL, CELL):
                    n_st += 1
                    master |= {"%02x%02x%02x" % tuple(c_) for c_ in np.unique(im_[im_[..., 3] > 0][:, :3], axis=0).tolist()}
    out_ = [c_ for c_ in used if c_ not in master]
    print(f"[lich] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[lich] alpha values in the cells: {alphas}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        print(f"[lich] {dname:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()}; origin row {AY_VIEW[dname]:.2f}")
_worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if m < _worst.get(anim, (99,))[0]:
        _worst[anim] = (m, dname, f, xs.min(), ys.min(), CELL - 1 - xs.max())
    if m < MARGIN or ys.max() > BOT_ROW:
        print(f"[lich] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for a_, (m, d_, f_, l_, t_, r_) in _worst.items():
    print(f"[lich] smallest margin in {a_}: {m} px ({d_} frame {f_}: L {l_} T {t_} R {r_})")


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


for dname, _ in DIRS:   # the walking cast against the attack: above the belt it must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        out_ = []
        for f in range(FRAMES):
            up, mid = WA_UP[f], belt_row[(dname, "attack", f)]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            ys = np.nonzero(b_ >= 0)[0]
            out_.append(f"{f}:{int((a_[:mid + up] != b_[:mid + up]).sum())}/{int((a_[mid + up:] != b_[mid + up:]).sum())} B{ys.max()}")
        print(f"[lich] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below the belt's top row "
              f"({belt_row[(dname, 'attack', 0)]} in the still), and the lowest row: " + "  ".join(out_))
if WA_PRESS:
    _dn = {deg_: d_ for d_, deg_ in ALL_DIRS}
    print("[lich] walk_attack, set down on the ground row (view frame part: px it was short): " +
          "  ".join(f"{_dn[v_]} {f_} {n_}: {d_}" for v_, f_, n_, d_ in sorted(set(WA_PRESS))))
if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: 2 rows of 4, 4x, on dark
        fr = [to_rgba(cells[(dname, a, f)])[4:CELL - 2, 4:CELL - 4] for f in range(FRAMES)]
        sheet_ = np.concatenate([np.concatenate([big(flat(c, BG_DARK), 4) for c in fr[:4]], 1),
                                 np.concatenate([big(flat(c, BG_DARK), 4) for c in fr[4:]], 1)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet_)
for a in done_anims:       # every view of a clip at 2x, a row each, and at 1x
    if all((d, a, 0) in cells for d, _ in ALL_DIRS):
        strip = lambda d: np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1)
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), np.concatenate([big(flat(strip(d), BG_DARK), 2) for d, _ in ALL_DIRS], 0))
        save_rgba(os.path.join(VIEWS, f"at_1x_{a}.png"), np.concatenate([flat(strip(d), BG_DARK) for d, _ in ALL_DIRS], 0))

have = lambda d: (d, "idle", 0) in cells
if all(have(d) for d, _ in ALL_DIRS):      # the eight stills in compass order, on dark and on sand
    st = {d: to_rgba(cells[(d, "idle", 0)]) for d in COMPASS}
    save_rgba(os.path.join(OUT, "eight.png"),
              np.concatenate([np.concatenate([big(flat(st[d], bg), 4) for d in COMPASS[r:r + 4]], 1)
                              for bg in (BG_DARK, BG_SAND) for r in (0, 4)], 0))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate([flat(st[d], BG_DARK) for d in COMPASS], 1))
    if all((d, "death", FRAMES - 1) in cells for d in COMPASS):
        co = {d: to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS}
        save_rgba(os.path.join(OUT, "corpses.png"),
                  np.concatenate([np.concatenate([big(flat(co[d][int(30 * SC):CELL - 2], BG_DARK), 4) for d in COMPASS[r:r + 4]], 1) for r in (0, 4)], 0))

if all((d, a, FRAMES - 1) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):
    # the cast directly above the walking cast, 3x on dark: s, se, e, n, w
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), BG_DARK), 3)
                              for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))

if SC != 1:      # the larger one is only his pictures: the comparisons and the gifs below are the approved one's
    print(f"[lich] scale {SC}: cell {CELL}, ground point ({int(AX)}, {BOT_ROW}), done in {time.time() - T0:.0f}s -> {OUT}")
    sys.exit(0)
if have("se") and have("ne"):              # the old pixel Lich beside the new one: se, ne; 4x on sand and on dark
    cur = {d: load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")}
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    row = [cur["se"], new["se"], cur["ne"], new["ne"]]
    crop = lambda c: c[10:78, 8:72]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("se"):                             # beside the game's Knight, Skeleton, Necromancer and Ogre: se stills, 3x
    row = [load_rgba(os.path.join(GAME, f"{n}_se.png")) for n in ("knight", "skeleton", "necromancer")]
    row += [to_rgba(cells[("se", "idle", 0)]), load_rgba(os.path.join(GAME, "ogre_se.png"))]
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate([big(flat(c[6:78, 8:72], BG_DARK), 3) for c in row], 1))
    save_rgba(os.path.join(VIEWS, "lineup_1x.png"), np.concatenate([flat(c[6:78, 8:72], BG_DARK) for c in row], 1))
    # ... and in his family: the plain Mage, the Archmage, the Warlock, the Necromancer, then the Lich
    fam = [load_rgba(os.path.join(GAME, f"{n}_se.png")) for n in ("mage", "archmage", "warlock", "necromancer")]
    fam += [to_rgba(cells[("se", "idle", 0)]), load_rgba(os.path.join(PIX, f"{UNIT}_se.png"))]
    save_rgba(os.path.join(VIEWS, "family.png"), np.concatenate([big(flat(c[6:78, 8:72], BG_DARK), 3) for c in fam], 1))
    for d in [d for d, _ in DIRS]:
        z = to_rgba(cells[(d, "idle", 0)])[8:76, 8:72]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), big(flat(z, BG_DARK), 8))

if not PARTIAL and "--no-gif" not in ARGV:
    for name_, anims_ in (("all.gif", "idle,walk,attack,death"), ("walk_attack.gif", "attack,walk_attack")):
        try:
            res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, name_), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                                  "--bg=" + BG_DARK, "--anims=" + anims_, "--dirs=" + ",".join(COMPASS), OUT],
                                 capture_output=True, text=True, timeout=180)
            print("[lich]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print("[lich] gif failed:", ex)
print(f"[lich] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
