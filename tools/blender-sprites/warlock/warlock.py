"""Warlock -- a Blender-built, Blender-animated unit drawn as hard pixel art in
the language of the game's pixel roster (public/sprites/pixel). Same pipeline as
../necromancer/necromancer.py (see its STYLE-NOTES.md), with the rest-space
decals of ../orc/orc.py; the character is new.

  blender -b --factory-startup -P tools/blender-sprites/warlock/warlock.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is
posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH,
K x K rays a pixel) into region / normal / depth buffers, and the picture is
then DECIDED per pixel -- which material, which of its three tones, outline,
overlap line, rim -- straight in palette colours.

The warlock: a pact-bound fire-and-brimstone caster, upright and sharp where
the necromancer is hunched and soft. A charred black robe with a smouldering
hem and a blood-red lining, a peaked cowl with two horns through it, burning
eyes, a four-pointed shoulder cape with the pact's inverted star on its chest
point and again on its back point, an iron chain belt, ashen hands, and a
black iron staff whose four talons hold a coal with a red flame over it. Ember
red is the only bright colour. He dies by his own fire: the robe chars from
the hem up and he drops into a smouldering heap under the horned cowl.

Small marks (chain links, the smouldering hem, the char) are not geometry: they
are painted in the model's REST space (decals(), below) and looked up per ray,
so they sit still on the cloth however it moves.

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255,
lowest pixel row 72 (anchor (40, 72)), no ground shadow; warlock_<dir>.png,
warlock_<dir>_{idle,walk,attack,death,walk_attack}.png (8 frames), warlock_corpse_<dir>.png;
all eight dirs (s se e ne n nw w sw) are rendered: nothing is mirrored, because a
mirror image would move the staff to his left hand. Plus compare.png,
ns_views.png, eight.png (all eight stills in compass order), left_compare.png
(the old mirrored sw / w / nw against the true ones, if ./out_before_trueleft is
there), lineup.png, walk_attack_compare.png (the cast above the walking cast),
preview.gif, all.gif and sheets in out/_views.

The walking cast (walk_attack: the game draws it in place of the attack while he
casts ON THE MOVE, at the same frame index, and may swap the two at any frame):
the cast from the belt up, frame for frame, over the walk's skirt and feet. The
upper body is the attack's own picture, lowered by the walk's bob in whole
pixels. See THE WALKING CAST below.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip the gifs                --blend  also save out/warlock.blend
  --no-cast        no cast shadows on cloth     --out <dir>   --elev 30   --scale <px/unit>
(--dirs, --anims and --quick skip the roster-palette and body-height reports.)

Model axes: X = side (+X is his LEFT), -Y = front, Z = up. The staff is in the
RIGHT hand (-X) in every view and every clip: one body, only the camera turns.
In sw, w and nw that hand is on the far side of the body, so VIEW_TWEAK carries
the staff a little forward (sw, w) or out and back (nw) to keep the shaft, the
hand on it and the clawed head clear of the robe, the cowl and the horns.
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
TOP_ROW, BOT_ROW = 28, 72  # the base warlock's hood tip and feet in the se still (outline rows): 45 px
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
OUTLINE = "380400"       # the roster's rule: the darkest shade of the unit's own hue (the base warlock's)
ROBE = ("17141f", "241d20", "362a2c", "7f0a00")     # warm charcoal; 241d20 is NEW, the other two are the roster's
RAMPS = {  # shadow, base, light, rim / glow
    "robe":    ROBE,
    "mantle":  ROBE,
    "void":    ("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
    "inside":  ("471310", "471310", "471310", "471310"),     # the lining: the imps' maroon
    "tabard":  ("380400", "471310", "7f0a00", "7f0a00"),
    "ash":     ("6b6478", "98909f", "b4bdc9", "dde3ec"),     # the base warlock's pale hands
    "horn":    ("453f52", "6b6478", "98909f", "b4bdc9"),
    "iron":    ("0d0b12", "241f2e", "453f52", "6b6478"),
    "chain":   ("241f2e", "4a4f5c", "8d97a6", "8d97a6"),
    "chain_d": ("17141f", "241f2e", "453f52", "453f52"),
    "coal":    ("380400", "7f0a00", "d10002", "ffb894"),
    "hem":     ("7f0a00", "7f0a00", "7f0a00", "7f0a00"),
    "hot":     ("d10002", "d10002", "d10002", "d10002"),
    "char":    ("0d0b12", "17141f", "241f2e", "241f2e"),
    "boot":    ("17141f", "241f2e", "332c3f", "453f52"),
}
FX = {"halo": "7f0a00", "outer": "d10002", "mid": "ff6832", "core": "ffb894"}
ACCENT = "ef4444"                      # units.ts accent (NEW): the eyes and the pact's star
NEW_COLOURS = {"ef4444", "241d20"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_EYE_HOT, C_EYE_DIM = ci(ACCENT), ci("ff6832"), ci("7f0a00")
C_SIG, C_SIG_DIM, C_WHITE = ci("d10002"), ci("d10002"), ci("dde3ec")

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
    ("tabard", "tabard", 1.05, -0.15, 0.78, False),
    ("hand", "ash", 1.5, -0.55, 0.45, False),
    ("horn", "horn", 1.6, -0.10, 0.50, False),
    ("iron", "iron", 1.5, -0.05, 0.50, False),
    ("coal", "coal", 1.4, -0.30, 0.40, False),
    ("link", "chain", 1.2, -0.10, 0.55, False),
    ("gap", "chain_d", 1.2, -0.10, 0.55, False),
    ("hem", "hem", 1.5, 0, 9, False),
    ("hot", "hot", 1.6, 0, 9, False),
    ("char", "char", 1.0, -0.20, 0.70, False),
    ("boot", "boot", 1.0, 0.05, 0.70, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("void", "inside", "hem", "hot") for r in REGIONS])
CLOTH = np.array([r[0] in ("robe", "sleeve", "mantle", "hood", "tabard", "char") for r in REGIONS])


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
GROUPS = ["", "skirt", "torso", "mantle", "hood", "arm_r", "arm_l", "hand_r", "hand_l", "staff", "claw", "horn",
          "foot_l", "foot_r"]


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
# a body as wide as the head and a half, no neck, no visible legs. Unlike the
# necromancer he stands straight: no hunch, squarer shoulders, a peaked cowl.
Z_WAIST = 0.400
NECK = np.array([0.0, -0.005, 0.640])
SHO = np.array([0.220, 0.0, 0.598])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.215
STAFF_BELOW, STAFF_ABOVE = 0.505, 0.365  # grip -> foot, grip -> the rim of the claw's cup
SA = STAFF_ABOVE
HUNCH = 1.5                            # degrees the torso leans forward at rest

# ---- skirt: an A-line of scorched cloth with deep folds, its hem burnt into tongues
SK_NU, SK_NV = 96, 14
_NOTCH = [(-80, 10, 0.090), (-55, 8, 0.050), (-33, 11, 0.105), (-12, 7, 0.045), (10, 9, 0.085), (33, 8, 0.055),
          (56, 11, 0.110), (82, 8, 0.060), (108, 11, 0.095), (136, 9, 0.055), (164, 12, 0.110), (-164, 9, 0.060),
          (-136, 11, 0.100), (-106, 8, 0.050)]


def hem_z(a):
    d = math.degrees(a)
    d = (d + 180) % 360 - 180
    z = 0.006 + 0.010 * hash1(int((d + 180) / 9)) + 0.048 * math.exp(-((d / 50.0) ** 2))   # shorter in front: boots show
    for c, w, dep in _NOTCH:
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, dep * max(0.0, 1.0 - dd / w))
    return z


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.205 + 0.125 * v ** 1.05
    ry = 0.176 + 0.110 * v ** 1.05
    fold = 1.0 + (0.008 + 0.075 * v) * math.cos(7 * a + 0.6) + 0.030 * v * math.cos(12 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


_sk = band(skirt_fn, SK_NU, SK_NV)
P_SKIRT = part("skirt", _sk, "robe", "inside", group="skirt", center=axis_center)
SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])

# ---- hood: a deep cowl lofted back to front; its crown is drawn up into a peak
HOOD_SEG = 32
_HOOD = [  # y, rx, rz, cz, shear (top forward), peak
    (0.215, 0.030, 0.030, 0.750, 0.0, 0.000),    # the nape
    (0.190, 0.105, 0.095, 0.780, 0.0, 0.010),
    (0.130, 0.160, 0.150, 0.788, 0.0, 0.040),
    (0.040, 0.186, 0.172, 0.784, 0.0, 0.150),    # the peak
    (-0.045, 0.192, 0.178, 0.778, 0.0, 0.060),
    (-0.125, 0.190, 0.180, 0.774, -0.05, 0.030),
    (-0.180, 0.182, 0.176, 0.770, -0.08, 0.026),   # the lip's outer edge
    (-0.184, 0.156, 0.152, 0.767, -0.08, 0.020),   # ... its inner edge: the band that catches the light
]
_HOLLOW = [(-0.184, 0.156, 0.152, 0.767, -0.08, 0.020), (-0.110, 0.150, 0.148, 0.772, 0.0, 0.016),
           (0.040, 0.105, 0.105, 0.785, 0.0, 0.0)]


def _hood_ring(y, rx, rz, cz, sh, pk):
    out = []
    for i in range(HOOD_SEG):
        a = 2 * math.pi * i / HOOD_SEG
        x, z = rx * math.sin(a), rz * math.cos(a)
        if z < 0:
            z *= 0.90
        else:
            z += pk * (1.0 - abs(math.sin(a))) ** 2.1       # a tip drawn up out of the arch: the ridge of the peak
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

_hs = catmull([(0.0, r[0] + 0.004, r[3] + r[2] + r[5] + 0.004) for r in _HOOD[:4]], 8)
SEAM = np.array(_hs[2:])          # the ridge down the back of the cowl, from the peak to the nape


# ---- horns: two, through the cowl, swept out and up (origin = hood space)
def _horn(sg):
    path = catmull([(sg * 0.140, 0.040, 0.852), (sg * 0.214, 0.034, 0.872), (sg * 0.252, 0.008, 0.922),
                    (sg * 0.256, -0.028, 0.984), (sg * 0.236, -0.060, 1.040)], 4)
    return sweep(path, lambda t: 0.038 * (1.0 - t) ** 0.85 + 0.007, seg=8, up=(0, 1, 0))


part("horn_l", _horn(1.0), "horn", group="horn", caster=False)
part("horn_r", _horn(-1.0), "horn", group="horn", caster=False)

# ---- torso, chain belt
part("torso", tube([(0.340, 0.205, 0.176), (0.430, 0.212, 0.178), (0.540, 0.218, 0.178), (0.605, 0.194, 0.160),
                    (0.630, 0.105, 0.095)], seg=28), "robe", group="torso")
part("belt", tube([(0.334, 0.232, 0.200), (0.355, 0.246, 0.212), (0.376, 0.232, 0.200)], seg=28, sub=1,
                  caps=(False, False)), "link", group="torso", center=axis_center)

# ---- mantle: a short shoulder cape cut into flame points, a long one down the back
MA_NU, MA_NV = 72, 9
MA_TEETH = 4


def _mtooth(a):
    """0 at the tip of a point, 1 in the notch between two (points at the front, the back and over each shoulder)."""
    return abs(((a * MA_TEETH / (2 * math.pi) + 0.5) % 1.0) - 0.5) * 2.0


def mantle_fn(u, v):
    a = 2 * math.pi * u
    back = math.exp(-(((a - math.pi) / 0.70) ** 2))
    front = math.exp(-((min(a, 2 * math.pi - a) / 0.55) ** 2))
    vv = v * (1.0 - 0.38 * _mtooth(a) ** 0.9)
    z = 0.690 - (0.180 + 0.150 * back + 0.075 * front) * vv ** 1.30
    s = math.sin(min(vv * (1.0 + 0.10 * back), 1.0) * math.pi / 2) ** 0.80
    rx = 0.130 + (0.292 - 0.130) * s
    ry = 0.116 + (0.230 - 0.116) * s
    fold = 1.0 + 0.030 * vv * math.cos(8 * a)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.008, z)


P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "inside", group="mantle", center=axis_center)
MA_V = np.array([j / MA_NV for j in range(MA_NV + 1) for _ in range(MA_NU)])
MA_A = np.array([2 * math.pi * (i / MA_NU) for _ in range(MA_NV + 1) for i in range(MA_NU)])

# ---- sleeves (built hanging down -Z from the shoulder) and ashen hands
_sleeve = tube([(0.040, 0.062, 0.062), (-0.010, 0.088, 0.088), (-0.090, 0.086, 0.088), (-0.150, 0.104, 0.110),
                (-0.215, 0.140, 0.152)], seg=20, caps=(True, False))       # a bell sleeve
part("arm_r", _sleeve, "sleeve", "inside", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "inside", group="arm_l", center=axis_center, caster=False)
_hand = superellipsoid(0.105, 0.105, 0.115, 0.85, 0.85, U=12, V=8)
part("hand_r", _hand, "hand", group="hand_r", caster=False)
part("hand_l", _hand, "hand", group="hand_l", caster=False)

# ---- staff (origin at the grip, +Z up the shaft): twisted black iron, a spike for a
# foot, and a claw of four talons round a cup that holds the coal. All of it is a
# body of revolution or four-fold, so it is the same thing from every side.
_shaft = catmull([(0.004, 0.0, -STAFF_BELOW + 0.035), (-0.006, 0.003, -0.40), (0.006, -0.003, -0.25),
                  (-0.005, 0.002, -0.10), (0.0, 0.0, 0.0), (0.005, -0.002, 0.10), (-0.004, 0.0, 0.18),
                  (0.0, 0.0, SA - 0.09)], 4)


def _shaft_r(t):
    return 0.0235 * (1.0 + 0.16 * math.sin(t * 46.0))


part("shaft", merge(sweep(_shaft, _shaft_r, seg=8, up=(0, 1, 0)),
                    tube([(-STAFF_BELOW, 0.004, 0.004), (-STAFF_BELOW + 0.045, 0.024, 0.024)], seg=8, sub=1),
                    tube([(SA - 0.105, 0.022, 0.022), (SA - 0.070, 0.040, 0.040), (SA - 0.030, 0.074, 0.074),
                          (SA, 0.084, 0.084)], seg=12, sub=2)),
     "iron", group="staff", caster=False)


def _talon(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    path = catmull([(0.080 * c, 0.080 * s, SA - 0.020), (0.106 * c, 0.106 * s, SA + 0.045),
                    (0.096 * c, 0.096 * s, SA + 0.105), (0.060 * c, 0.060 * s, SA + 0.150)], 3)
    return sweep(path, lambda t: 0.018 - 0.009 * t, seg=6, up=(-s, c, 0))


part("claw", merge(*[_talon(45 + 90 * k) for k in range(4)]), "iron", group="claw", caster=False)
part("coal", superellipsoid(0.130, 0.130, 0.085, c=(0.0, 0.0, SA + 0.012)), "coal", group="staff", caster=False)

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
REST = np.concatenate([p["V"] for p in PARTS])


def rest_vertex(name, pt):
    """Global index of the vertex of a part that is nearest to a rest-space point."""
    p = PARTS[PN[name]]
    return p["off"] + int(np.argmin(((p["V"] - np.asarray(pt, dtype=float)) ** 2).sum(1)))


def _mantle_at(z, a):
    """Point on the mantle's rest surface at height z, angle a (0 = front)."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if mantle_fn(a / (2 * math.pi) % 1.0, mid)[2] > z:
            lo = mid
        else:
            hi = mid
    return np.array(mantle_fn(a / (2 * math.pi) % 1.0, 0.5 * (lo + hi)))


# where the pact's star sits: on the cape's chest point, and on its back point
SIG_F = rest_vertex("mantle", _mantle_at(0.540, 0.0))
SIG_B = rest_vertex("mantle", _mantle_at(0.520, math.pi))

# live sparks caught in the cloth, as the base warlock has: (part, rest point, phase)
def _sk_at(deg, v):
    return skirt_fn((deg % 360) / 360.0, v)


SPECKS = [(rest_vertex("skirt", _sk_at(d, v)), ph) for d, v, ph in
          ((-38, 0.50, 0), (30, 0.74, 3), (-84, 0.72, 5), (122, 0.56, 6), (-158, 0.50, 2), (172, 0.78, 4))]

# ---- decals: marks painted in rest space (region overrides for the hit points of one frame)
_HEM_D = np.arange(721) * 0.5 - 180.0
_HEM_Z = np.array([hem_z(math.radians(d)) for d in _HEM_D])
BURN = 0.0        # the death: how far up the robe the fire has eaten (set per frame)
BURN_HOT = True   # ... and whether its edge is still alight


def ahash(i):
    v = np.sin(np.asarray(i, dtype=float) * 12.9898 + 4.1414) * 43758.5453
    return v - np.floor(v)


def decals(pidx, rest, reg):
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    a = np.arctan2(x, -y)                        # 0 = front, + = his left
    hz = np.interp(np.degrees(a), _HEM_D, _HEM_Z)
    sk = (pidx == PN["skirt"]) & (reg == RI["robe"])
    # the belt is a chain: light links, dark gaps
    reg[(pidx == PN["belt"]) & (np.mod(a * (18 / (2 * math.pi)), 1.0) < 0.42)] = RI["gap"]
    # the hem smoulders: a dull red edge with live coals in it
    cell = np.floor((a + math.pi) * (64 / (2 * math.pi)))
    hem = sk & (z < hz + 0.030)
    reg[hem] = RI["hem"]
    reg[hem & (ahash(cell) > 0.84)] = RI["hot"]
    if BURN > 0:      # the fire climbs: a glowing line, charred cloth below it
        body = (pidx == PN["skirt"]) | (pidx == PN["torso"]) | (pidx == PN["mantle"]) | (pidx == PN["hood"]) | (pidx == PN["belt"])
        zb = -0.05 + 1.22 * BURN + 0.030 * np.sin(a * 5.0 + 1.0) + 0.018 * np.sin(a * 11.0)
        below = body & (z < zb) & (reg != RI["void"])
        arm = ((pidx == PN["arm_r"]) | (pidx == PN["arm_l"])) & (BURN > 0.45)
        speck = ahash(np.floor((a + math.pi) * 9.0) * 7.0 + np.floor(z * 34.0))
        front = below & (z > zb - 0.050)
        reg[below | arm] = RI["char"]
        reg[below & (speck > 0.86)] = RI["hem"]
        reg[below & (speck > 0.955)] = RI["hot"]
        reg[front] = RI["hem"]
        if BURN_HOT:
            reg[front & (ahash(cell) > 0.45)] = RI["hot"]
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


EYE_L, EYE_R = np.array([0.058, -0.150, 0.812]), np.array([-0.058, -0.150, 0.812])
G_REST = np.array([-0.500, 0.000, 0.505])
A_REST = unitv((-0.02, 0.0, 1.0))
LH_REST = np.array([0.305, -0.215, 0.450])
# per view: the head turns a little towards the picture plane, and the staff arm
# reaches less where it would otherwise stand in front of the body
# sink: the staff stands this much lower (its foot is out of sight behind the robe). nw carries the staff AHEAD of him, on
# the far side of the body; it used to be held behind his shoulder there, which the owner saw as "too far back" (2026-12-24)
VIEW_TWEAK = {0: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.55), 45: dict(h_yaw=-14.0, reach=1.0, gy=0.0, raise_=1.0),
              90: dict(h_yaw=-28.0, reach=0.56, gy=-0.45, raise_=1.0), 135: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              180: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.25),
              # the true left-facing views: the head-turn signs flip; the staff is still in the RIGHT hand, which
              # is now on the far side of the body, so it stands higher in the picture (it is planted farther away)
              # and would hide behind the robe if it were carried as in se / e / ne.
              #   nw: out to the side and a little ahead of him -> beside the right horn, clear of it, the arm reaching round
              #   w:  well forward (the picture's left) and only slightly out, so shaft, hand and claw are all
              #       in front of his face, never over the cowl
              #   sw: forward and out -> the picture's left, clear of the left horn, the far arm reaching to it
              # swing: in the death the staff comes round the sinking cowl on its way down, not through it
              225: dict(h_yaw=0.0, reach=1.1, gy=-0.05, sink=0.06, raise_=0.8, swing=0.22),
              270: dict(h_yaw=28.0, reach=0.30, gy=-0.45, raise_=1.0, swing=0.22),
              315: dict(h_yaw=14.0, reach=0.84, gy=-0.25, raise_=1.0, swing=0.22)}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # hood, on top of the torso (h_up in px)
        G=G_REST.copy(), A=A_REST.copy(),                            # staff: grip point, shaft direction (root space)
        lh=LH_REST.copy(),                                           # left hand target (torso space)
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.006, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.004, 0.0), m_lift=0.0,           # mantle
        feet=((0.100, -0.130, 0.0, 8.0), (-0.100, -0.130, 0.0, -8.0)),   # x, y, z, toe-out (left, right)
        flame=1.0, f_lean=0.0, f_ph=0.0, burst=0.0, burst_r=0.0, sparks=0.0, glow=0.22, eyes=0,
        embers=None, palm=0.0, cinders=0.0, smoke=None,
        collapse=0.0, fall=0.0, burn=0.0, burn_hot=True)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame         0     1      2      3      4      5      6     7
A_BZ = [0, -2, 0, 1, 1, 0, -1, 0]                      # px
A_PITCH = [0, -7, 3, 9, 8, 4, -1, 0]                   # rears back, then drives the spell forward
A_YAW = [0, -10, -2, 9, 8, 4, -1, 0]                   # the left shoulder goes back, then through
A_ROLL = [0, -2, 0, 2, 2, 1, 0, 0]
A_HPITCH = [0, -8, 2, 7, 6, 3, -1, 0]
A_HUP = [0, 0, 0, 0, 0, 0, 1, 0]
A_G = [None, (-0.480, 0.030, 0.490), (-0.495, -0.040, 0.610), (-0.490, -0.090, 0.690), (-0.492, -0.085, 0.680),
       (-0.498, -0.045, 0.610), (-0.500, 0.000, 0.497), None]
A_A = [None, (0.05, 0.14, 1.0), (-0.03, -0.03, 1.0), (-0.09, -0.17, 1.0), (-0.08, -0.15, 1.0), (-0.05, -0.06, 1.0),
       (-0.02, 0.01, 1.0), None]
A_LH = [None, (0.235, -0.150, 0.500), (0.300, -0.260, 0.545), (0.320, -0.380, 0.585), (0.320, -0.370, 0.580),
        (0.315, -0.300, 0.520), (0.308, -0.225, 0.445), None]
A_FLARE = [0, -0.03, 0.03, 0.12, 0.10, 0.05, -0.02, 0]
A_MLIFT = [0, -0.2, 0.4, 1.0, 0.8, 0.4, -0.1, 0]
A_FLAME = [1.0, 0.60, 1.40, 1.0, 1.50, 1.30, 1.10, 1.0]
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [0, 0, 0, 9.5, 11.0, 13.0, 0, 0]        # the burst's radius, then the ring of sparks it leaves
A_SPARKS = [0, 0, 0, 0, 1.0, 2.0, 0, 0]
A_GLOW = [0.22, 0.12, 0.55, 1.0, 0.80, 0.50, 0.30, 0.22]
A_EYES = [0, 0, 1, 2, 2, 1, 0, 0]
A_PALM = [0, 0.5, 0.9, 1.5, 1.1, 0.6, 0.0, 0]       # fire in the free hand

W_BOB = [-1, -2, -1, 0, -1, -2, -1, 0]                 # px: sinks onto each step, rises over it


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    fwd = rot("z", view_deg) @ np.array([0.0, -1.0, 0.0])       # where it is walking, on screen
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the shoulders rise a pixel
        hood = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and the cowl follows a frame late
        C.update(b=(0, 0, px_up(up)), h_up=hood - up, h_pitch=1.0 * math.sin(ph - 1.2),
                 sway=(0.016 * math.sin(ph - 0.8), 0.008 * math.sin(ph - 1.6)), flut=(0.011, ph),
                 m_flut=(0.005, ph - 0.7), lh=LH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)),
                 flame=1.0, f_ph=ph, embers=f, eyes=[0, 0, 0, 1, 1, 1, 0, 0][f])
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.100, -0.110 * c - 0.04, 0.050 * max(0.0, -s), 8.0)
        fr = (-0.100, 0.110 * c - 0.04, 0.050 * max(0.0, s), -8.0)
        # the staff is planted at 0, the body walks past it, then it is lifted and swung on 4..7
        if f < 4:
            foot = np.array([G_REST[0], -0.075 + 0.120 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([G_REST[0], 0.045 - 0.120 * ease(t), 0.060 * math.sin(math.pi * t)])
        G = np.array([G_REST[0], -0.040 + 0.016 * c, G_REST[2] + px_up(bob) + (0.012 if f >= 4 else 0.0)])
        C.update(b=(0.010 * s, -0.008, px_up(bob)), pitch=3.5 + 1.5 * math.cos(2 * ph), yaw=5.0 * s, roll=2.2 * s,
                 h_yaw=-3.5 * s, h_pitch=-2.0 + 1.2 * math.cos(2 * ph), h_up=lag - bob, h_roll=-1.2 * s,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.060 * c, 0.012 * math.cos(2 * ph)),
                 sway=(-0.022 * math.sin(ph - 0.7), 0.026 + 0.014 * math.cos(2 * ph - 0.6)),
                 knee=(0.060 * max(0.0, math.cos(ph - 0.5)), 0.060 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.016, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.010 * math.sin(ph - 0.9), 0.018 + 0.008 * math.cos(2 * ph - 0.9)), m_flut=(0.008, 2 * ph - 0.6),
                 m_lift=0.30 + 0.25 * math.cos(2 * ph - 1.4), feet=(fl, fr),
                 flame=1.0, f_ph=ph, f_lean=-3.0 * fwd[0], embers=f)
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
                 flame=A_FLAME[i], f_ph=ph, burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i],
                 glow=A_GLOW[i], eyes=A_EYES[i], palm=A_PALM[i], embers=f if i >= 6 else None)
    elif anim == "death":
        # struck (1), the flame gutters and he sags (2), the fire he bargained for takes the robe from the
        # hem up while it sinks (3-5), cinders (6); 7 is the corpse and equals 6
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        C.update(collapse=[0, 0, 0.20, 0.52, 0.84, 1.04, 1.0, 1.0][i], fall=[0, 0.04, 0.26, 0.60, 0.92, 1.0, 1.0, 1.0][i],
                 burn=[0, 0.06, 0.22, 0.42, 0.58, 0.66, 0.67, 0.67][i], burn_hot=i < 6,
                 b=(0, 0.02 if i == 1 else 0.0, px_up([0, 1, 0, 0, 0, 0, 0, 0][i])),
                 pitch=[0, -12, 6, 10, 6, 0, 0, 0][i], roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -16, 10, 0, 0, 0, 0, 0][i],
                 lh=LH_REST + [(0, 0, 0), (0.05, -0.03, 0.17), (0.03, 0.0, 0.03), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
                               (0, 0, 0)][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0, 0][i],
                 flut=(0.006, ph * 2), flame=[1, 1.15, 0.55, 0.30, 0, 0, 0, 0][i], f_ph=ph,
                 f_lean=[0, 3.0, 1.0, 0, 0, 0, 0, 0][i],
                 glow=[0.22, 0.35, 0.1, 0, 0, 0, 0, 0][i], eyes=[0, 2, 0, -1, -1, -1, -1, -1][i],
                 cinders=[0, 0, 1, 2, 3, 4, 0, 0][i] + (2 if i == 6 else 0) * 0, smoke=[None, None, None, None, 0, 1, None, None][i])
    return C


# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while he casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the belt up it IS the attack, frame for
# frame -- the same channels, staff, flame, burst, palm fire and eyes -- and under it the walk takes one whole cycle
# (the left foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the feet, the hem, and the row nothing may fall below); the finished picture
#     is then moved down by the bob. So the rays meet the upper body exactly as they do in the attack, the shading
#     carries from frame to frame exactly as the attack's does (frame 0 from what the idle's frame 0 was shaded from,
#     frame 7 -- the idle's frame 7 in the attack -- from what that was shaded from), and it all comes out as the
#     attack's own pixels, a row or two lower on the frames the walk dips.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but shorter and it stays under the robe where the cast stands; the robe's trail to the rear is cut down.
#   * Nothing is reseated: the figure stands where the attack stands, on the attack's ground row.
#   * The staff is the attack's: where the bob would push its foot under the ground row, the foot is simply cut there.
#   * Something always stands on the ground row, as in the attack: on a frame where the step leaves the whole figure
#     a fraction of a pixel short of it (the near foot is in the air, or planted a little further back than the cast
#     stands), whatever comes nearest -- a foot or the hem -- is set down on it (WA_PRESS logs each one).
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
             sway=(sx - WA_SWAY * 0.022 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.026 + WA_SWAY * 0.014 * math.cos(2 * ph - 0.6)),
             knee=(WA_KNEE * 0.060 * max(0.0, math.cos(ph - 0.5)), WA_KNEE * 0.060 * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(amp, 0.012), fph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


SINKS = {"skirt", "torso", "belt", "mantle"}
VANISH = {"arm_r", "arm_l", "hand_r", "hand_l", "foot_l", "foot_r"}
BODY_PARTS = {"skirt", "torso", "belt", "mantle", "hood", "hollow", "horn_l", "horn_r", "arm_r", "arm_l", "hand_r",
              "hand_l", "foot_l", "foot_r"}
_TOP = [n for n in ("hood", "horn_l", "horn_r")]


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack, with the walk's feet and hem laid under it (THE WALKING CAST)
        # (the attack's last frame is drawn as the idle's last frame: see the render loop)
        C = walk_under(channels("idle" if int(f) % FRAMES == FRAMES - 1 else "attack", f, view_deg), f)
    else:
        C = channels(anim, f, view_deg)
    gpx = C.get("ground", 0)     # the walking cast: the ground is this many px higher as the frame is cast
    tw = VIEW_TWEAK[view_deg]
    ROOT = R4(rot("z", view_deg))
    B = T(C["b"]) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + tw["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"])) @ T(-NECK))
    col = C["collapse"]
    if col > 0:      # the empty cowl drops onto the heap and rolls onto its side, a horn in the air
        cc = min(col, 1.0)
        c0 = np.array([0.0, -0.02, 0.78])
        H = T((0.03 * cc, -0.03 * cc, -0.550 * col)) @ T(c0) @ R4(ypr(-10.0 * cc, -16.0 * cc, 18.0 * cc)) @ T(-c0) @ H
    M = {}
    for n in ("torso", "belt"):
        M[n] = B
    M["hood"] = M["hollow"] = M["horn_l"] = M["horn_r"] = H
    # arms: aimed from the shoulder at the hand, stretched to reach it
    G = np.array(C["G"], dtype=float) * (tw["reach"], 1, 1) + (0, tw["gy"], 0)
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
    M["shaft"] = M["claw"] = M["coal"] = T(G) @ R4(Rs)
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
            Vr[:, :2] *= 1.0 + 0.22 * min(col, 1.0) * np.clip(1.1 - Vr[:, 2:3] * 1.6, 0.2, 1)
            Vr[:, 2] = Vr[:, 2] * (1.0 - 0.72 * col) + 0.012 * min(col, 1.0) * np.sin(Vr[:, 0] * 31.0 + Vr[:, 1] * 23.0)
        elif col > 0 and n in VANISH:        # ... and what was inside it is gone
            k = 1.0 - ease((col - 0.15) / 0.6)
            c0 = Vr.mean(0)
            Vr = c0 * (1, 1, 1.0 - 0.72 * min(col, 1.0)) + (Vr - c0) * k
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
    HB = ROOT @ H
    MS = ROOT @ M["shaft"]
    RB = ROOT @ B
    hl = PARTS[PN["hand_l"]]
    palm = W[hl["off"]:hl["off"] + len(hl["V"])].mean(0)
    return dict(W=W, C=C, belt_top=float(project(W[PARTS[PN["belt"]]["off"]:PARTS[PN["belt"]]["off"] + len(PARTS[PN["belt"]]["V"])])[:, 1].min()), eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                seam=xform(HB, SEAM), body_fwd=RB[:3, :3] @ np.array([0, -1.0, 0]),
                sig_f=W[SIG_F], sig_b=W[SIG_B], specks=[(W[i], ph) for i, ph in SPECKS], hood_c=xform(HB, (0.0, -0.05, 0.78)),
                fire=xform(MS, (0, 0, SA + 0.085)), fire_c=xform(MS, (0, 0, SA + 0.12)), palm=palm,
                heap=xform(ROOT, (0.0, 0.075 * min(col, 1.0), 0.0)))


# ---- the fit: in the se still the cowl's peak (or a horn) lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _top_of(W):
    return max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in _TOP)


def _fit():
    global S_PX, AY, PXZ
    W = pose("idle", 0, 45)["W"]
    top = _top_of(W)
    bot = (W @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[warlock] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("arm_l", "hand_l"), ("staff", "claw"), ("staff", "hand_r")):
    GAP[_gi(_a), _gi(_b)] = GAP[_gi(_b), _gi(_a)] = 9.0
for _far in ("torso", "skirt", "arm_r", "arm_l"):
    GAP[_gi(_far), _gi("mantle")] = 0.014     # the mantle's flame-cut edge always draws
GAP[_gi("mantle"), _gi("hood")] = 0.030
GAP[_gi("hood"), _gi("horn")] = 0.020
GAP[_gi("skirt"), _gi("arm_l")] = GAP[_gi("skirt"), _gi("arm_r")] = 0.035
GAP[_gi("torso"), _gi("arm_l")] = GAP[_gi("torso"), _gi("arm_r")] = 0.035
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5

# the pact's star, point down: 5 x 5, drawn whole or not at all
STAR = ["X...X", ".X.X.", ".XXX.", "XXXXX", "..X.."]


def tongue(out, cx, by, size, ph, lean, h0=10.0, w0=4.4, core=True):
    """One flame on the pixel grid: a bulb at (cx, by) and a licking tip above it."""
    if size <= 0:
        return
    Ht = size * (h0 + 0.9 * math.sin(ph) + 0.6 * math.sin(2 * ph + 1.0))
    W0 = size ** 0.7 * w0
    hgt = by - _YC
    t = np.clip(hgt / Ht, 0, 1)
    wdt = W0 * (1 - t) ** 0.80 * (1 + 0.22 * np.sin(t * 5.0 + ph))
    wdt = np.where(hgt < 0, np.sqrt(np.maximum(W0 ** 2 - (hgt * 1.5) ** 2, 0)), wdt)
    cen = cx + lean * t ** 1.6 + 1.15 * size * np.sin(t * 4.4 - ph) * t
    F = 1 - np.abs(_XC - cen) / np.maximum(wdt, 1e-6)
    ok = (hgt < Ht) & (wdt > 0.3)
    out[ok & (F > 0)] = np.maximum(out[ok & (F > 0)], 1)
    m = ok & (F > 0.46) & (t < 0.50)
    out[m] = np.maximum(out[m], 2)
    if core:
        m = (np.abs(_XC - cx) < 1.2) & (hgt > 0.2) & (hgt < 2.8 * size ** 0.5)       # a white-hot heart, two by two
        out[m] = np.maximum(out[m], 3)


# idle embers: (first frame, column offset, rise px a frame); each lives five frames
_EMBERS = ((1, -2, 2.6), (3, 3, 2.2), (4, 0, 3.0))
# death cinders: (stage born, x offset from the heap, height above the ground when born)
_CINDERS = ((1, -7, 12), (1, 5, 20), (2, -2, 26), (2, 9, 10), (2, -10, 17), (2, 3, 15), (3, 2, 15), (3, -5, 8),
            (3, 8, 21), (3, -11, 11), (4, -1, 11), (4, -8, 6), (4, 6, 8), (5, 1, 7), (5, -6, 10))


def fire_layer(P):
    """The staff's flame, the cast's burst and sparks, drifting embers; and the fire in the free hand.
    -> (behind, motes, palm): int8 maps, 0 nothing, 1 outer, 2 mid, 3 core, 4 dying, 5 white-hot."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    motes = np.zeros((CELL, CELL), dtype=np.int8)
    palm = np.zeros((CELL, CELL), dtype=np.int8)
    ax, ay = project(P["fire"])
    cx, by = float(round(ax)), float(round(ay)) + 1.0
    size, ph = C["flame"], C["f_ph"]

    def put(m, x, y, t):
        if 3 <= x < CELL - 3 and 3 <= y < CELL - 3:
            m[y, x] = max(m[y, x], t)

    if size > 0:
        tongue(out, cx, by, size, ph, C["f_lean"])
        tongue(out, cx + (1.8 if math.sin(ph * 2 + 0.5) > 0 else -1.8) * size, by, size * 0.60, ph + 2.1, C["f_lean"] * 0.5,
               core=False)                                                     # a second lick, changing sides
    if C["embers"] is not None and size > 0:
        f = int(C["embers"])
        for f0, ox, rise in _EMBERS:
            age = (f - f0) % FRAMES
            if age < 4:
                ex = int(cx + ox + round(1.4 * math.sin(age * 1.3 + f0)) + C["f_lean"] * 0.4 * age)
                ey = int(by - 10 - rise * age)
                put(motes, ex, ey, (2, 1, 1, 4)[age])
    if C["burst"] > 0:
        bx_, by_ = project(P["fire_c"])
        dx, dy = _XC - round(bx_), _YC - round(by_)
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        R = C["burst_r"] * (0.62 + 0.38 * np.abs(np.cos(2.5 * th + 0.9)) ** 2.0)     # five ragged points
        out[r < R] = np.maximum(out[r < R], 1)
        out[r < R * 0.76] = np.maximum(out[r < R * 0.76], 2)
        out[r < R * 0.52] = 3
        out[r < R * 0.26] = 5
    if C["sparks"] > 0:      # what the burst leaves: sparks flung outwards, each a small hard cross, then a dash
        bx_, by_ = project(P["fire_c"])
        late = C["sparks"] > 1.5
        rad = C["burst_r"]
        for k in range(8):
            if late and k % 2:
                continue
            a = 0.39 + k * 2 * math.pi / 8
            sx, sy = int(round(bx_ + rad * math.cos(a))), int(round(by_ - 1 - rad * math.sin(a) * 0.92 - (2 if late else 0)))
            shape = ((0, 0, 1), (0, -1, 4)) if late else ((0, 0, 3), (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1))
            for dx_, dy_, tone_ in shape:
                if 5 <= sy - 1:
                    put(motes if late else out, sx + dx_, sy + dy_, tone_)
    if C["cinders"] > 0:     # the death: cinders lift off the burning robe
        st = int(C["cinders"])
        hx, hy = project(P["heap"])
        for born, ox, h0 in _CINDERS:
            age = st - born
            if 0 <= age < 3:
                mx_, my_ = int(round(hx)) + ox + (age if ox > 0 else -age), int(BOT_ROW - h0 * (1.0 - 0.10 * st) - 5 * age)
                put(motes, mx_, my_, (2, 1, 4)[age])
                if age == 0:
                    put(motes, mx_, my_ + 1, 1)
    if C["palm"] > 0:
        px_, py_ = project(P["palm"])
        pcx, pby = float(round(px_)), float(round(py_)) - 1.0
        tongue(palm, pcx, pby, C["palm"], ph + 1.0, 0.0, h0=5.0, w0=2.3)
        if C["burst"] > 0:
            r = np.hypot(_XC - pcx - 0.5, _YC - pby + 2.5)
            palm[r < 4.6] = np.maximum(palm[r < 4.6], 1)
            palm[r < 3.3] = np.maximum(palm[r < 3.3], 2)
            palm[r < 2.0] = 3
    return out, motes, palm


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
    lit = np.where((B["shad"] > 0.5) & CLOTH[r] & CAST_ON, -9.0, v)      # only cloth takes cast shadows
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
        d = P["fire_c"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.60) ** 2)
        metal = (B["grp"] == GROUPS.index("staff")) | (B["grp"] == GROUPS.index("claw"))
        lift = solid & (e > 0.18) & ~metal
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
    if C["burst"] >= 1.0:        # the hit: the coal goes white-hot
        hot = solid & (reg == RI["coal"])
        img[hot] = np.where(tone[hot] == 0, REG_COL[RI["coal"], 2], REG_COL[RI["coal"], 3])
    elif C["flame"] <= 0:        # ... and when the flame is out it is a dead red
        dead = solid & (reg == RI["coal"])
        img[dead] = np.where(tone[dead] == 2, REG_COL[RI["coal"], 0], C_OUT)

    # ---- rim: the ember back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], 3]
    # ... and on the key's side the contour never falls below the light tone, so the
    # black cloth keeps an edge on a dark floor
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
    # black on black: a dark line alone is lost, so the cloth that lies in FRONT also shows a lit edge
    near = np.zeros(solid.shape, dtype=bool)
    for dy, dx in N4:
        fg, fd, fl_ = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(line & CLOTH[r], dy, dx, False)
        near |= solid & CLOTH[r] & fl_ & (fg != g) & (fd - B["dep"] > 0.010)
    near &= ~line & ~rim
    img[near] = REG_COL[r[near], 2]
    img[line] = REG_COL[r[line], 0]
    img[line & ~CLOTH[r]] = C_OUT

    # ---- stamps: the eyes in the cowl
    isvoid = lambda x_, y_: 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] == RI["void"]
    eyes_px = []
    eye_at = None
    if P["head_fwd"] @ VIEW > 0.15 and C["eyes"] >= 0 and C["collapse"] < 0.3:
        # a rigid pair on one pixel row: the eyes never drift against each other
        (lx, ly), (rx_, ry_) = project(P["eyes"][0]), project(P["eyes"][1])
        sp = max(3, int(round(abs(lx - rx_))))
        x0, iy = int(round(0.5 * (lx + rx_) - 0.5 * sp - 0.5)), int(math.floor(0.5 * (ly + ry_)))
        if prev is not None and prev.get("eye"):       # they hold their pixel until the head has really moved
            px0, piy, pfx, pfy = prev["eye"]
            if abs(0.5 * (lx + rx_) - pfx) < 0.6:
                x0 = px0
            if abs(0.5 * (ly + ry_) - pfy) < 0.6:
                iy = piy
        eye_at = (x0, iy, 0.5 * (lx + rx_) if prev is None or not prev.get("eye") or x0 != prev["eye"][0] else prev["eye"][2],
                  0.5 * (ly + ry_) if prev is None or not prev.get("eye") or iy != prev["eye"][1] else prev["eye"][3])
        # ... and both stay inside the dark of the cowl: the pair is fitted to the run of void pixels on its row
        cxe = int(round(0.5 * (lx + rx_) - 0.5))
        for row in (iy, iy + 1, iy - 1):
            xs_ = [x_ for x_ in range(max(cxe - 9, 1), min(cxe + 10, CELL - 1)) if isvoid(x_, row)]
            if not xs_:
                continue
            seed_ = min(xs_, key=lambda x_: abs(x_ - cxe))
            lo_ = hi_ = seed_
            while isvoid(lo_ - 1, row):
                lo_ -= 1
            while isvoid(hi_ + 1, row):
                hi_ += 1
            if hi_ - lo_ >= 3:              # room for two with a gap: keep the spacing if it fits
                sp_ = min(sp, hi_ - lo_)
                xl = min(max(x0, lo_), hi_ - sp_)
                eyes_px = [(xl, row, -1), (xl + sp_, row, 1)]
            else:                           # in profile, the one eye the camera can see
                side = 1 if P["head_fwd"][0] > 0 else -1
                eyes_px = [(hi_ if side > 0 else lo_, row, -side)]
            break
        hotc = (C_EYE, C_EYE, C_EYE_HOT)[int(C["eyes"])]
        for ix, iy, out_ in eyes_px:       # each eye is a slanted coal: the inner pixel, and one up and out
            if C["eyes"] >= 1:
                for dy, dx in N4:
                    if isvoid(ix + dx, iy + dy):
                        img[iy + dy, ix + dx] = C_EYE_DIM if C["eyes"] == 1 else C_SIG_DIM
        for ix, iy, out_ in eyes_px:
            img[iy, ix] = hotc
            if isvoid(ix + out_, iy - 1):
                img[iy - 1, ix + out_] = C_SIG_DIM if C["eyes"] == 0 else hotc

    # ---- the pact's star: on the chest point of the cape, and on its back
    def star(pt, regs, col):
        sx_, sy_ = project(pt)
        ix, iy = int(math.floor(sx_)), int(math.floor(sy_))
        if prev is not None and prev.get("sig") and abs(sx_ - prev["sig"][0] - 0.5) < 0.85 and abs(sy_ - prev["sig"][1] - 0.5) < 0.85:
            ix, iy = prev["sig"]          # it stays on its pixel until the cloth has really moved
        sig_at[0] = (ix, iy)
        kd = 6.0 - pt @ VIEW
        if not (4 < ix < CELL - 4 and 4 < iy < CELL - 4):
            return
        px_ = [(ix + dx - 2, iy + dy - 2) for dy in range(5) for dx in range(5) if STAR[dy][dx] == "X"]
        ok_ = [solid[y_, x_] and reg[y_, x_] in regs and kd < B["dep"][y_, x_] + 0.09 for x_, y_ in px_]
        if sum(ok_) >= 10 and ok_[6]:          # all of it, or all but a corner behind a hand
            for (x_, y_), o_ in zip(px_, ok_):
                if o_:
                    img[y_, x_] = col
            return True

    sig_col = C_EYE_HOT if C["glow"] > 0.7 else C_SIG
    sig_on = False
    sig_at = [None]
    if C["collapse"] < 0.3:
        if P["body_fwd"] @ VIEW > 0.35:
            sig_on = star(P["sig_f"], (RI["mantle"],), sig_col)
        elif P["body_fwd"] @ VIEW < -0.35:
            sig_on = star(P["sig_b"], (RI["mantle"],), sig_col)
    spk = np.zeros(solid.shape, dtype=np.int8)
    if C["collapse"] <= 0:       # sparks in the cloth: one pixel each, breathing out of step with one another
        fr = int(round(C["f_ph"] / (2 * math.pi) * FRAMES)) % FRAMES
        for pt, ph_ in P["specks"]:
            sx_, sy_ = project(pt)
            ix, iy = int(math.floor(sx_)), int(math.floor(sy_))
            if not (3 < ix < CELL - 3 and 3 < iy < CELL - 3):
                continue
            if solid[iy, ix] and reg[iy, ix] in (RI["robe"], RI["mantle"]) and (6.0 - pt @ VIEW) < B["dep"][iy, ix] + 0.04 \
                    and not rim[iy, ix] and not line[iy, ix] and solid[iy - 1, ix] and solid[iy + 1, ix]:
                lvl = (2, 2, 1, 1, 1, 1, 2, 2)[(fr + ph_) % FRAMES] if C["embers"] is not None else 2
                spk[iy, ix] = lvl
                img[iy, ix] = (C_FX["halo"], C_FX["outer"])[lvl - 1]
    if P["head_fwd"] @ VIEW < -0.1 and C["collapse"] < 0.3:     # the ridge down the back of the cowl
        pts, deps = project(P["seam"]), 6.0 - P["seam"] @ VIEW
        seen = set()
        for (sx_, sy_), kd in zip(pts, deps):
            ix, iy = int(math.floor(sx_)), int(math.floor(sy_))
            if (ix, iy) in seen or not (2 < ix < CELL - 2 and 2 < iy < CELL - 2):
                continue
            seen.add((ix, iy))
            if solid[iy, ix] and reg[iy, ix] == RI["hood"] and kd < B["dep"][iy, ix] + 0.04 and not rim[iy, ix]:
                img[iy, ix] = REG_COL[RI["hood"], max(int(tone[iy, ix]) - 1, 0)] if tone[iy, ix] > 0 else C_OUT

    # ---- the fire, behind the figure; its hard halo; then the outline over everything
    fl, motes, palm = fire_layer(P)
    fl[solid & ~((B["grp"] == GROUPS.index("claw")) & (fl >= 2))] = 0     # the heart of the fire outshines the talons
    motes[solid] = 0
    ringm = ~solid & grow(solid)
    halo = (fl == 0) & grow(fl > 0) & ~solid & ~ringm
    if C["burst"] >= 1.0 or C["glow"] > 0.7:
        halo2 = (fl == 0) & ~halo & grow(halo) & ~solid & ~ringm
    else:
        halo2 = np.zeros_like(halo)
    fx_col = {1: C_FX["outer"], 2: C_FX["mid"], 3: C_FX["core"], 4: C_FX["halo"], 5: C_WHITE}
    img[halo2] = C_OUT
    img[halo] = C_FX["halo"]
    for k, col in fx_col.items():
        img[fl == k] = col
    img[ringm] = C_OUT
    for k, col in fx_col.items():
        img[(fl == k) & solid] = col
        img[(motes == k) & ~solid & (fl == 0)] = col
    # the fire in the free hand burns in front of whatever is behind the hand
    if palm.any():
        kd = 6.0 - P["palm"] @ VIEW
        show = (palm > 0) & (~solid | (kd < B["dep"] + 0.07))
        palm = np.where(show, palm, 0)
        ph_ = (palm == 0) & grow(palm > 0) & (~solid | (kd < B["dep"] + 0.07)) & (reg != RI["hand"])
        img[ph_ & ~solid] = C_FX["halo"]
        for k, col in fx_col.items():
            img[palm == k] = col
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 5.0,
                          motes[..., None] / 5.0, palm[..., None] / 5.0, spk[..., None] / 3.0,
                          (halo | halo2)[..., None] * 1.0, np.full(solid.shape + (1,), C["glow"] + C["eyes"])], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, sig=sig_at[0], eye=eye_at), ref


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
IDLE0, IDLE7 = {}, {}
SEED0, SEED7 = {}, {}      # what the idle's frames 0 and 7 were shaded FROM (the walking cast's frames 0 and 7 start there too)
belt_row = {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = AY_FIT
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            BURN, BURN_HOT = P["C"]["burn"], P["C"]["burn_hot"]
            bufs[f] = (cast(P["W"]), P)
            belt_row[(dname, anim, f)] = int(math.floor(P["belt_top"]))
        BURN = 0.0
        state, start = None, 0
        if anim in ("attack", "death") and dname in IDLE0:      # no pop: these open on the idle's own first frame
            cells[(dname, anim, 0)], refs[(dname, anim, 0)], state = IDLE0[dname]
            start = 1
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs[start:]:
                if anim == "idle" and _pass == 1 and f == 0:
                    SEED0[dname] = state
                if anim == "idle" and _pass == 1 and f == FRAMES - 1:
                    SEED7[dname] = state
                if anim == "walk_attack" and f == 0 and dname in SEED0:
                    state = SEED0[dname]
                if anim == "walk_attack" and f == FRAMES - 1 and dname in SEED7:
                    state = SEED7[dname]
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                if anim == "idle" and f == 0 and _pass == 1:
                    IDLE0[dname] = (img, ref, state)
                if anim == "idle" and f == FRAMES - 1 and _pass == 1:
                    IDLE7[dname] = (img, ref)
        if anim == "attack" and dname in IDLE7 and not QUICK:   # ... and the cast closes on the idle's last frame,
            cells[(dname, anim, FRAMES - 1)] = IDLE7[dname][0].copy()   # so cast -> idle is the idle's own loop seam
            refs[(dname, anim, FRAMES - 1)] = IDLE7[dname][1]
        if anim == "death" and not QUICK:           # the last two frames are settled: the corpse
            cells[(dname, anim, FRAMES - 1)] = cells[(dname, anim, FRAMES - 2)].copy()
            refs[(dname, anim, FRAMES - 1)] = refs[(dname, anim, FRAMES - 2)]
    for f in range(FRAMES):      # the walking cast was cast with the ground raised by the bob: now the picture goes down by it
        if (dname, "walk_attack", f) in cells and WA_UP[f]:
            cells[(dname, "walk_attack", f)] = shifted(cells[(dname, "walk_attack", f)], WA_UP[f], 0, -1)
            refs[(dname, "walk_attack", f)] = shifted(refs[(dname, "walk_attack", f)], WA_UP[f], 0, 0.0)
    print(f"[warlock] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[warlock] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[warlock] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
BASE_TOP = {"se": 28, "ne": 27}      # the base warlock's hood tip (outline row), read off the stills; feet on row 72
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
    print(f"[warlock] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[warlock] alpha values in the cells: {alphas}")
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
    base_ = f"; base body rows {BASE_TOP[d_]}..72 = {73 - BASE_TOP[d_]} px" if d_ in BASE_TOP else ""
    hr_ = PARTS[PN["hand_r"]]
    grip_ = lambda a_, f_: project(pose(a_, f_, deg_)["W"][hr_["off"]:hr_["off"] + len(hr_["V"])].mean(0))
    if not QUICK:      # the carry: where the staff hand is at the ends of each clip, and the largest step inside the loops
        ends_ = "  ".join(f"{a_} {grip_(a_, 0)[0]:.1f},{grip_(a_, 0)[1]:.1f} -> {grip_(a_, FRAMES - 1)[0]:.1f},{grip_(a_, FRAMES - 1)[1]:.1f}"
                          for a_ in ("idle", "walk", "attack"))
        step_ = {a_: max(float(np.abs(grip_(a_, f_) - grip_(a_, (f_ + 1) % FRAMES)).max()) for f_ in range(FRAMES))
                 for a_ in ("idle", "walk", "attack")}
        print(f"[warlock] {d_:>2} carry (staff hand, px; frame 0 -> 7): {ends_}; largest step idle {step_['idle']:.1f} "
              f"walk {step_['walk']:.1f} attack {step_['attack']:.1f}")
    print(f"[warlock] {d_:>2} still: rows {ny_.min()}..{ny_.max()} cols {nx_.min()}..{nx_.max()}; cowl/horn top row {top_}, "
          f"feet row {ny_.max()} -> body {ny_.max() - top_ + 1} px{base_}; staff at column {sx_:.0f} "
          f"({'left' if sx_ < 39.5 else 'right'} of the picture)")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (int(m), dname, f)
    if m < 2 or ys.max() > BOT_ROW:
        print(f"[warlock] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for d_, _ in DIRS:      # per view: the tightest frame of the cast and of the death
    for a_ in ("attack", "death"):
        ms_ = []
        for f_ in range(FRAMES):
            if (d_, a_, f_) in cells:
                ys_, xs_ = np.nonzero(cells[(d_, a_, f_)] >= 0)
                ms_.append((int(min(xs_.min(), ys_.min(), CELL - 1 - xs_.max(), CELL - 1 - ys_.max())), f_))
        if ms_:
            print(f"[warlock] {d_:>2} {a_} margin: {min(ms_)[0]} px (frame {min(ms_)[1]})" + (
                f"; last two frames identical: {bool((cells[(d_, a_, FRAMES - 1)] == cells[(d_, a_, FRAMES - 2)]).all())}"
                if a_ == "death" and len(ms_) == FRAMES else ""))
for d_, _ in DIRS:      # rule: the cast starts and ends on the idle's staff and arm pose
    if (d_, "attack", 0) in cells and (d_, "idle", 0) in cells:
        a0 = int((cells[(d_, "attack", 0)] != cells[(d_, "idle", 0)]).sum())
        a7 = int((cells[(d_, "attack", FRAMES - 1)] != cells[(d_, "idle", FRAMES - 1)]).sum())
        print(f"[warlock] {d_:>2} no pop: attack frame 0 vs idle frame 0: {a0} px differ; attack frame 7 vs idle frame 7: {a7} px differ")
print("[warlock] smallest cell margin: " + "  ".join(f"{a} {m} px ({d} frame {f})" for a, (m, d, f) in worst.items()))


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
        print(f"[warlock] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below the belt's top row "
              f"({belt_row[(dname, 'attack', 0)]} in the still), and the lowest row: " + "  ".join(out_))
if WA_PRESS:
    _dn = {deg_: d_ for d_, deg_ in ALL_DIRS}
    print("[warlock] walk_attack, set down on the ground row (view frame part: px it was short): " +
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
        save_rgba(os.path.join(OUT, f"warlock_{dn}.png"), fn(to_rgba(cells[(dname, "idle", 0)])))
        for a in done_anims:
            save_rgba(os.path.join(OUT, f"warlock_{dn}_{a}.png"),
                      np.concatenate([fn(to_rgba(cells[(dname, a, f)])) for f in range(FRAMES)], 1))
        if "death" in done_anims:
            save_rgba(os.path.join(OUT, f"warlock_corpse_{dn}.png"), fn(to_rgba(cells[(dname, "death", FRAMES - 1)])))
    for a in done_anims:   # review sheets: 2 rows of 4, 4x, on dark (and the walk on sand as well)
        fr = [to_rgba(cells[(dname, a, f)])[4:78, 4:76] for f in range(FRAMES)]
        sheet = np.concatenate([np.concatenate([big(flat(c, BG_DARK), 4) for c in fr[:4]], 1),
                                np.concatenate([big(flat(c, BG_DARK), 4) for c in fr[4:]], 1)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet)

have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
if all((d, a, FRAMES - 1) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):
    # the cast directly above the walking cast, 3x on dark: s, se, e, n, w
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), BG_DARK), 3)
                              for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))
if have("se") and have("ne"):
    cur = {d: load_rgba(os.path.join(PIX, f"warlock_{d}.png")) for d in ("se", "ne")}
    row = [cur["se"], still("se"), cur["ne"], still("ne")]
    crop = lambda c: c[10:78, 8:72]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("s") and have("e") and have("n"):
    crop = lambda c: c[10:78, 8:72]
    save_rgba(os.path.join(OUT, "ns_views.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("s", "e", "n")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    TOOLS = os.path.abspath(os.path.join(HERE, ".."))
    row = [still("se"), load_rgba(os.path.join(TOOLS, "necromancer", "out", "necromancer_se.png")),
           load_rgba(os.path.join(TOOLS, "orc", "out", "orc_se.png"))]
    row += [load_rgba(os.path.join(PIX, f"{n}_se.png")) for n in ("mage", "lich", "knight", "archer")]
    crop = lambda c: c[8:78, 10:70]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
    # the same line-up at 1x and 2x: what it looks like in the game
    save_rgba(os.path.join(VIEWS, "lineup_1x.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in (BG_SAND, BG_DARK)
                              for k in (1,)], 0))
    zs = [still(d)[14:76, 12:68] for d, _ in DIRS]
    zrows = [(zs[:3], BG_SAND), (zs[3:5] + zs[1:2], BG_DARK)] + ([(zs[5:8], BG_DARK)] if len(zs) > 5 else [])
    zrows = [np.concatenate([big(flat(z, bg), 7) for z in zr], 1) for zr, bg in zrows if zr]
    zw = max(r_.shape[1] for r_ in zrows)      # rows of unequal length (partial runs) are padded, not an error
    zrows = [np.concatenate([r_, np.zeros((r_.shape[0], zw - r_.shape[1], 4), np.uint8)], 1) for r_ in zrows]
    save_rgba(os.path.join(VIEWS, "zoom.png"), np.concatenate(zrows, 0))
    stills = [still(d)[10:78, 8:72] for d, _ in DIRS]
    save_rgba(os.path.join(VIEWS, "stills.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))

COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
if all(have(d) for d in COMPASS):      # all eight stills in compass order, on dark and on sand
    crop = lambda c: c[10:78, 8:72]
    save_rgba(os.path.join(OUT, "eight.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in COMPASS], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
OLD_LEFT = os.path.join(HERE, "out_before_trueleft")     # the mirrored left views, kept from before they were rendered
LEFT = ["sw", "w", "nw"]
_FOUR = ["idle", "walk", "attack", "death"]
if all(a in done_anims for a in _FOUR) and all(have(d) for d in LEFT) and all(
        os.path.exists(os.path.join(OLD_LEFT, f"warlock_{d}_{a}.png")) for d in LEFT for a in _FOUR):
    # old mirrored (warm ground) | new true (cool ground), for sw, w, nw; rows: idle 0, walk 2, attack 3, last death frame
    rows_ = []
    for a, f in (("idle", 0), ("walk", 2), ("attack", 3), ("death", FRAMES - 1)):
        row_ = []
        for d in LEFT:
            old_ = load_rgba(os.path.join(OLD_LEFT, f"warlock_{d}_{a}.png"))[:, f * CELL:(f + 1) * CELL]
            row_ += [big(flat(old_[4:78, 4:76], "443434"), 4), big(flat(to_rgba(cells[(d, a, f)])[4:78, 4:76], "2c3a34"), 4)]
        rows_.append(np.concatenate(row_, 1))
    save_rgba(os.path.join(OUT, "left_compare.png"), np.concatenate(rows_, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            save_rgba(os.path.join(curdir, f"warlock_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"warlock_{d}_{a}.png")))
    jobs = [["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--cell={CELL}", "--scale=3",
             "--bg=" + BG_DARK, curdir, OUT],
            ["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), "--unit=warlock",
             f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--dirs=se,ne,s,e,n,sw,w,nw", OUT]]
    for job in jobs:
        try:
            res = subprocess.run(job, capture_output=True, text=True, timeout=180)
            print("[warlock]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print("[warlock] gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "warlock.blend"))
    print("[warlock] wrote", os.path.join(OUT, "warlock.blend"))
print(f"[warlock] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
