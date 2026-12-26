"""Vault Cultist -- the ranged caster of The Sealed Vault, a Blender-built, Blender-animated monster drawn as
hard pixel art in the language of the game's pixel roster (public/sprites/pixel/blender).

  blender -b --factory-startup -P tools/blender-sprites/cultist/cultist.py

The pipeline is the Bonecaller's (../bonecaller/bonecaller.py, itself the Warlock's; copied here, proved to
redraw the approved Bonecaller byte for byte, then rebuilt; those folders are not touched): the model is posed
in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region /
normal / depth buffers, and the picture is then DECIDED per pixel -- which material, which of its four tones,
outline, overlap line, rim -- straight in palette colours. Nothing is rendered through EEVEE / Cycles.

The Cultist: a gaunt robed zealot of human height. A tall, stiff hood that stands up like a spade blade, its two
planes creased down the middle (one lit, one dark), with nothing under it but black and two violet eyes; a long
dark violet robe, its hem torn into points; wide sleeves; a stole of tarnished silver-grey, two bands down the
front and one down the back; a big old iron key on a short chain at the right hip; pale bare hands and feet.
Between the raised hands floats its sigil, a violet ring with a triangle in it, a flat disc that faces where the
Cultist faces: full from the front, narrow in the three-quarter views, a bright edge from the side, behind the body
from the back. No staff, no weapon.

What keeps the small things steady (a hood's opening or a sigil that changes shape is the fault the owner spots first):
  * THE HOOD IS RIGID in idle, walk, attack and walk_attack: it keeps the still's orientation and follows the neck in
    WHOLE pixels, so every frame shows the still's own picture of it, opening and all. The eyes ride on it as a stamp.
  * THE SIGIL is a stamp, one shape per view (SIGIL), moved in whole pixels; it only steps between two brightnesses
    in the idle, and is drawn one size up while it flares in the attack.
  * THE KEY is a stamp too, one shape per view, decided from which way the hip faces in that view.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72 (anchor (40, 72)), no
ground shadow; cultist_<dir>.png, cultist_<dir>_{idle,walk,attack,death,walk_attack}.png (8 frames),
cultist_corpse_<dir>.png; all eight dirs are rendered for real, nothing is mirrored. out/enter/cultist_s_rise.png
(15 frames, same cell and anchor): it stands up out of a shadow. Plus sheets in out/ and out/_views.

The walking cast (walk_attack): the cast from the belt up, frame for frame, over the walk's skirt and feet; the upper
body is the attack's own picture, lowered by the walk's bob in whole pixels. See THE WALKING CAST below.

Options (after `--`):
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip the gifs                --enter-only   only the entrance strip
  --out <dir>      --elev 30   --scale <px/unit>

Model axes: X = side (+X is its LEFT), -Y = front, Z = up.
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
TOP_ROW, BOT_ROW = 24, 72  # the peak of the hood and the hem in the S still (outline rows): 49 px
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
# all eight are rendered for real: a mirrored view would move the key to the other hip
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "406088", "283038"      # the vault's brightest blue tile and its slate (the names are the old sheets')
ENTER_ONLY = "--enter-only" in ARGV

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))



# ------------------------------------------------------------------ palette ---
OUTLINE = "0f0b19"       # near-black, in the robe's own hue: darker than anything on the vault's floors
RAMPS = {  # shadow, base, light, lit, rim. The base (the unit's own colour) is as dark as the slate floor, so the lit
    # side carries two tones above it and every open edge is pale
    "robe":    ("241a36", "3b2a52", "5f4c88", "8f7ab8", "b9abe0"),
    "inside":  ("171022",) * 5,                                       # the lining, up the sleeves and through the torn hem
    "lining":  ("241a36",) * 5,                                       # the wide sleeves', seen up their mouths
    "void":    ("08060d",) * 5,
    "stole":   ("4d5266", "7b8299", "a9b0c4", "d5dbe8", "d5dbe8"),    # tarnished silver-grey
    "mark":    ("343848",) * 5,                                       # what is carved into it
    "skin":    ("7d6a76", "bba7a6", "e6d6cc", "e6d6cc", "e6d6cc"),    # the bare hands and feet: ashen
    "belt":    ("2b2026", "4a3a3a", "6b5650", "6b5650", "6b5650"),
    "iron":    ("2e3340", "5e687a", "97a3b5", "97a3b5", "97a3b5"),
}
SIG = {"halo": "5b3fb0", "fill": "2a1459", "dim": "a78bfa", "ring": "c4b5fd", "core": "f5f0ff"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_SIG = {k: ci(v) for k, v in SIG.items()}
C_VOID, C_INSIDE = ci("08060d"), ci("171022")
C_EYE, C_EYE_HOT, C_EYE_LOW = ci("c4b5fd"), ci("f5f0ff"), ci("5b3fb0")
C_MARK = ci("343848")
C_IRON = [ci(c) for c in RAMPS["iron"][:3]]

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel, t0, t1, t2 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, -0.15, 0.58, 0.82, True),
    ("sleeve", "robe", 1.0, -0.15, 0.52, 0.84, True),
    ("cuff", "robe", 1.3, -0.60, -0.30, 0.10, True),
    ("hood", "robe", 1.0, -0.05, 0.40, 0.79, True),
    ("lip", "robe", 1.4, -0.70, -0.45, 0.15, False),
    ("void", "void", 0.9, 0, 9, 9, False),
    ("inside", "inside", 0.8, 0, 9, 9, False),
    ("lining", "lining", 0.8, 0, 9, 9, False),
    ("stole", "stole", 1.3, -0.10, 0.42, 0.94, False),
    ("mark", "mark", 1.2, 0, 9, 9, False),
    ("skin", "skin", 1.6, -0.15, 0.45, 9, False),
    ("belt", "belt", 1.2, 0.00, 0.60, 9, False),
    ("iron", "iron", 2.4, -0.10, 0.45, 9, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T = np.array([r[3:6] for r in REGIONS], dtype=float)              # (NREG, 3)
REG_RIM = np.array([r[6] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
FLAT = np.array([r[1] in ("void", "inside", "lining", "mark") for r in REGIONS])
CLOTH = np.array([r[0] in ("robe", "sleeve", "hood", "stole") for r in REGIONS])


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
GROUPS = ["", "skirt", "torso", "hood", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "foot_l", "foot_r", "belt",
          "key", "goo"]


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


# --- proportions: gaunt. Narrow shoulders, a pinched waist, a long robe, and a hood a third of the whole height
Z_WAIST = 0.455
NECK = np.array([0.0, 0.0, 0.775])
SHO = np.array([0.148, 0.012, 0.704])  # left shoulder (+X); the right one is mirrored
UP_L, FORE_L = 0.200, 0.240            # shoulder -> elbow, elbow -> wrist (both sleeved)

# ---- skirt: a narrow A-line whose folds each run out into a torn point
SK_NU, SK_NV = 132, 16
SK_N = 11                              # points round the hem


def _tri(a):
    """0 in the notch between two points, 1 on the tip of a point; and the number of the notch."""
    p = a * SK_N / (2 * math.pi) + 0.5     # a tip in the middle of the front
    fr = p - math.floor(p)
    return 1.0 - abs(2 * fr - 1.0), int(round(p)) % SK_N


def hem_z(a):
    t, k = _tri(a)
    return 0.004 + (0.075 + 0.085 * hash1(k * 3 + 1)) * (1.0 - t) ** 1.15


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.128 + 0.122 * v ** 1.10
    ry = 0.112 + 0.106 * v ** 1.10
    fold = 1.0 + (0.010 + 0.060 * v) * math.cos(SK_N * a)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


P_SKIRT = part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center)
SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])

# ---- torso and belt
part("torso", tube([(0.395, 0.126, 0.108), (0.470, 0.124, 0.106), (0.580, 0.136, 0.108), (0.680, 0.146, 0.100), (0.722, 0.120, 0.070),
                    (0.742, 0.060, 0.040)], seg=28), "robe", group="torso")
part("belt", tube([(0.436, 0.136, 0.120), (0.454, 0.144, 0.128), (0.474, 0.136, 0.120)], seg=28, sub=1,
                  caps=(False, False)), "belt", group="belt", center=axis_center)

# ---- the hood: a spade blade. Its cross-section is close to a diamond, so it has a crease down the front and the back
# and two flat planes a side; it is open in front, and the hole's edge carries a pale lip.
_HOOD = [  # z, rx, ry, cy
    (0.630, 0.004, 0.128, 0.000), (0.700, 0.070, 0.148, 0.000), (0.780, 0.138, 0.154, 0.000), (0.846, 0.182, 0.148, 0.000),
    (0.872, 0.184, 0.144, 0.000), (0.930, 0.158, 0.130, 0.006), (1.000, 0.121, 0.106, 0.015), (1.070, 0.083, 0.080, 0.024),
    (1.140, 0.046, 0.050, 0.033), (1.190, 0.022, 0.026, 0.039), (1.215, 0.012, 0.014, 0.042)]
HOOD_E = 2.0 / 1.22
OPEN_Z = (0.745, 1.050)                 # the opening: from the chin to the brow's tip
OPEN_W = 0.122                          # ... its half width where it is widest


def open_w(z):
    """The opening's half width at height z: a small spade inside the big one."""
    t = (z - OPEN_Z[0]) / (OPEN_Z[1] - OPEN_Z[0])
    if t <= 0 or t >= 1:
        return 0.0
    return OPEN_W * (min(t / 0.36, 1.0) ** 0.60 if t < 0.36 else (1.0 - (t - 0.36) / 0.64) ** 0.85)


_rows = [tuple(np.array(_HOOD[i]) * (1 - k / 5) + np.array(_HOOD[i + 1]) * (k / 5)) for i in range(len(_HOOD) - 1) for k in range(5)] + [_HOOD[-1]]     # straight edges: it is stiff
HOOD_NU = 64


def _hood_pt(row, a):
    z, rx, ry, cy = row
    return (rx * _pw(math.sin(a), HOOD_E), cy - ry * _pw(math.cos(a), HOOD_E), z)


def _hood_edge(row):
    w = open_w(row[0])
    return math.asin(min((w / max(row[1], 1e-6)), 0.98) ** (1.0 / HOOD_E)) if w > 0 else 0.0


_V, _F = [], []
for _j, _r in enumerate(_rows):
    _ae = _hood_edge(_r)
    for _i in range(HOOD_NU + 1):
        _V.append(_hood_pt(_r, _ae + (2 * math.pi - 2 * _ae) * _i / HOOD_NU))
    if _j:
        for _i in range(HOOD_NU):
            _a = (_j - 1) * (HOOD_NU + 1) + _i
            _F.append((_a, _a + 1, _a + HOOD_NU + 2, _a + HOOD_NU + 1))
part("hood", (_V, _F), "hood", "void", group="hood", smooth=False,
     center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _HOOD], [r[3] for r in _HOOD])), p[2]))
_op = [r for r in _rows if _hood_edge(r) > 0]
_edge = [_hood_pt(r, _hood_edge(r)) for r in _op]
_lip_path = [(0.0, _hood_pt(_op[0], 0.0)[1], _op[0][0] - 0.010)] + _edge + [(0.0, _hood_pt(_op[-1], 0.0)[1], _op[-1][0] + 0.010)]
for _s, _nm in ((1, "lip_l"), (-1, "lip_r")):
    _pp = [(p[0] * _s, p[1] - 0.003, p[2]) for p in _lip_path]
    part(_nm, sweep(_pp, 0.0125, seg=6, up=(0, 1, 0)), "lip", group="hood", caster=False,
         center=seg_center(*[(_pp[i], _pp[i + 1]) for i in range(len(_pp) - 1)]))

# what is under it: nothing, a black that the robe's neck does not show through
part("dark", superellipsoid(0.190, 0.160, 0.230, U=14, V=8, c=(0.0, -0.030, 0.815)), "void", group="hood", caster=False)

# ---- arms: a narrow upper sleeve, and from the elbow a wide one whose mouth hangs down in a point (local -Y = down)
FS_SHEAR = 0.42                         # the low side of the mouth hangs back towards the elbow
_FS = [(-0.034, 0.030, 0.030, 0.0, 0.0), (-0.012, 0.052, 0.054, 0.0, 0.0), (0.060, 0.056, 0.066, 0.0, -0.010),
       (0.130, 0.062, 0.084, 0.0, -0.026), (0.220, 0.066, 0.102, 0.0, -0.044)]
for _s in "rl":
    part(f"arm_{_s}", tube([(0.030, 0.030, 0.034), (-0.010, 0.058, 0.060), (-0.100, 0.058, 0.060), (-UP_L, 0.054, 0.058),
                            (-UP_L - 0.030, 0.030, 0.032)], seg=20), "sleeve", "inside", group=f"arm_{_s}", center=axis_center, caster=False)
    _fg = tube(_FS, seg=24, sub=3, caps=(True, False))
    _fp = part(f"fore_{_s}", _fg, "sleeve", "lining", group=f"fore_{_s}", caster=False,
               center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _FS], [r[4] for r in _FS])), p[2]))
    _fp["R"] = _fp["V"].copy()             # what the decals look up: the sleeve before its mouth was slanted
    _fp["V"][:, 2] += FS_SHEAR * np.minimum(_fp["V"][:, 1], 0.0) * np.clip(_fp["V"][:, 2] / 0.2, 0, 1)
    _rim = _fp["V"][24 * 12:24 * 13]       # its hem: a pale cord round the mouth
    _rp = [tuple(p) for p in _rim] + [tuple(_rim[0])]
    part(f"cuff_{_s}", sweep(_rp, 0.0105, seg=6, up=(0, 0, 1)), "cuff", group=f"fore_{_s}", caster=False,
         center=seg_center(*[(_rp[i], _rp[i + 1]) for i in range(24)]))
    # the hand: origin at the wrist, +Z along the fingers, the palm faces -Y; long thin fingers, a little spread and hooked
    _side = 1.0 if _s == "l" else -1.0
    _FING = [((-0.020, 0.0, 0.050), (-0.030, -0.004, 0.092), (-0.032, -0.026, 0.128)),
             ((0.000, 0.0, 0.054), (0.000, 0.002, 0.104), (0.000, -0.022, 0.144)),
             ((0.020, 0.0, 0.050), (0.030, -0.004, 0.092), (0.032, -0.026, 0.126)),
             ((-0.018 * _side, -0.012, 0.012), (-0.030 * _side, -0.048, 0.034), (-0.030 * _side, -0.066, 0.066))]
    _hg, _hs = [superellipsoid(0.060, 0.036, 0.072, 0.8, 0.8, U=10, V=6, c=(0.0, 0.0, 0.026)),
                tube([(-0.070, 0.022, 0.022), (0.010, 0.020, 0.018)], seg=8, sub=1)], [((0, 0, -0.06), (0, 0, 0.055))]
    for _f in _FING:
        _hg.append(sweep(catmull(list(_f), 3), lambda t: 0.0135 - 0.003 * t, seg=6, up=(1, 0, 0)))
        _hs += [(_f[0], _f[1]), (_f[1], _f[2])]
    part(f"hand_{_s}", merge(*_hg), "skin", group=f"hand_{_s}", caster=False, center=seg_center(*_hs))

# ---- bare feet
_foot = merge(superellipsoid(0.070, 0.165, 0.056, 0.8, 0.9, U=12, V=6, c=(0.0, -0.030, 0.028)),
              tube([(0.030, 0.026, 0.028, 0.0, 0.030), (0.260, 0.026, 0.028, 0.0, 0.040)], seg=8, sub=1))
_fcen = seg_center(((0.0, -0.08, 0.028), (0.0, 0.03, 0.028)), ((0.0, 0.030, 0.030), (0.0, 0.040, 0.260)))
part("foot_l", _foot, "skin", group="foot_l", caster=False, center=_fcen)
part("foot_r", _foot, "skin", group="foot_r", caster=False, center=_fcen)

# ---- the key as it lies beside the corpse (while it hangs at the belt it is a stamp: see KEY_STAMPS). Built flat on the ground,
# the bow at the origin, the shaft along +X
_kb = [(0.064 * math.cos(2 * math.pi * i / 14), 0.064 * math.sin(2 * math.pi * i / 14), 0.0) for i in range(15)]
_kg = [sweep(_kb, 0.0130, seg=6), sweep([(0.064, 0, 0), (0.170, 0, 0), (0.285, 0, 0)], 0.0150, seg=6),
       sweep([(0.215, 0, 0), (0.215, -0.074, 0)], 0.0140, seg=6), sweep([(0.272, 0, 0), (0.272, -0.086, 0)], 0.0140, seg=6)]
part("key", merge(*_kg), "iron", group="key", caster=False,
     center=seg_center(*[(_kb[i], _kb[i + 1]) for i in range(14)], ((0.06, 0, 0), (0.285, 0, 0)), ((0.215, 0, 0), (0.215, -0.074, 0)),
                       ((0.272, 0, 0), (0.272, -0.086, 0))))

# ---- the entrance only: the shadow itself, standing up. A round column whose profile is set per frame (rows of z, rx, ry)
GOO_NU, GOO_NV = 32, 12
part("goo", band(lambda u, v: (math.cos(2 * math.pi * u), math.sin(2 * math.pi * u), v), GOO_NU, GOO_NV), "robe", "robe", group="goo",
     center=axis_center, caster=False)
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
REST = np.concatenate([p.get("R", p["V"]) for p in PARTS])

# ---- decals: marks painted in rest space (region overrides for the hit points of one frame)
STOLE_LO, STOLE_IN, STOLE_OUT = 0.150, 0.018, 0.080     # the two bands in front: how low they hang, inner and outer edge (x)
BACK_LO, BACK_W = 0.120, 0.050                          # the one band down the back
FRONT_MARKS = ((0.385, 0.020, 0.0), (0.315, 0.013, 1.0), (0.245, 0.020, 0.0))       # z, half height, 1 = only its middle
MARK_DECAL = False
BACK_MARKS = ((0.620, 0.016, 0.0), (0.560, 0.014, 1.0), (0.385, 0.020, 0.0), (0.315, 0.013, 1.0), (0.245, 0.020, 0.0))


# upright, each mark is a small stamp that rides on one point of the cloth (part, x, y side, z, glyph)
MARKS = [("skirt", sx * (0.049 + 0.08 * (Z_WAIST - z)), -1, z, g) for sx in (-1, 1) for z, g in ((0.375, 0), (0.300, 1), (0.225, 2))]
MARKS += [("torso", 0.0, 1, 0.560, 1), ("skirt", 0.0, 1, 0.375, 0), ("skirt", 0.0, 1, 0.290, 1), ("skirt", 0.0, 1, 0.205, 2)]


def _mark_vertex(name, x, side, z):
    p = PARTS[PN[name]]
    V = p["V"]
    d = (V[:, 0] - x) ** 2 + (V[:, 2] - z) ** 2 + 9.0 * (V[:, 1] * side < 0)
    return p["off"] + int(np.argmin(d))


MARK_V = [_mark_vertex(n, x, sd, z) for n, x, sd, z, g in MARKS]
# the glyphs, by how many pixels of the band there are to cut them into
GLYPHS = {3: (((0, 0), (1, 0), (2, 0), (1, 1)), ((1, 0),), ((0, 0), (2, 0), (1, 1))),
          2: (((0, 0), (1, 0), (0, 1)), ((0, 0), (1, 0)), ((1, 0), (0, 1), (1, 1))),
          1: (((0, 0), (0, 1)), ((0, 0),), ((0, 0), (0, 1)))}


def decals(pidx, rest, reg):
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    body = ((pidx == PN["skirt"]) | (pidx == PN["torso"])) & (reg == RI["robe"])
    ax = np.abs(x)
    spread = 0.10 * np.clip(Z_WAIST - z, 0, 1)            # the bands part a little as they fall
    xi, xo = STOLE_IN + spread * 0.6, STOLE_OUT + spread
    mid = 0.5 * (xi + xo)
    f = body & (y < 0) & (ax > xi) & (ax < xo) & (z > STOLE_LO + 0.35 * np.abs(ax - mid))
    b = body & (y > 0) & (ax < BACK_W + 0.5 * spread) & (z > BACK_LO + 0.5 * ax)
    reg[f | b] = RI["stole"]
    if MARK_DECAL:        # the fall and the corpse: painted on the cloth, wherever it ends up (upright they are stamps: MARKS)
        for zc, hh, only in FRONT_MARKS:
            reg[f & (np.abs(z - zc) < hh) & (np.abs(ax - mid) < (0.012 if only else 0.024))] = RI["mark"]
        for zc, hh, only in BACK_MARKS:
            reg[b & (np.abs(z - zc) < hh) & (ax < (0.014 if only else 0.034))] = RI["mark"]
    for s in "rl":        # the sleeves' mouths have a pale edge
        m = (pidx == PN[f"fore_{s}"]) & (reg == RI["sleeve"])
        reg[m & (z > 0.206)] = RI["cuff"]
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


# torso space, the LEFT arm (the right one mirrors it): wrist and elbow; and the sigil, a little in front of the hands
WR_REST, EL_REST = np.array([0.158, -0.250, 0.668]), np.array([0.232, -0.045, 0.545])
SG_REST = np.array([0.0, -0.360, 0.735])
MUFF_W, MUFF_E = np.array([0.030, -0.185, 0.530]), np.array([0.205, -0.045, 0.510])     # hands in the sleeves
KEY_ANG = -62.0                                # degrees round from the front (- = to its right): where the key hangs on the belt
KEY_AT = np.array([0.180 * math.sin(math.radians(KEY_ANG)), -0.150 * math.cos(math.radians(KEY_ANG)), 0.440])
KEY_DEAD = np.array([-0.325, -0.250, 0.016])    # where it comes to lie (root space, before the heap is centred)
KEY_DEAD_YAW = 208.0
# per view: the hood turns a little towards the picture plane, so its black mouth shows
VIEW_TWEAK = {0: dict(h_yaw=0.0), 45: dict(h_yaw=-12.0), 90: dict(h_yaw=-26.0), 135: dict(h_yaw=0.0), 180: dict(h_yaw=0.0),
              225: dict(h_yaw=0.0), 270: dict(h_yaw=26.0), 315: dict(h_yaw=12.0)}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,             # body offset; torso turn about the waist
        rigid=True, h_yaw=0.0, h_pitch=0.0, h_roll=0.0,              # the hood: rigid = the still's own picture, moved in whole pixels
        wl=WR_REST.copy(), el=EL_REST.copy(), wr=None, er=None,      # left wrist and elbow; the right ones mirror them unless given
        fdir=(-0.16, -0.22, 1.0), hand=1.0,                          # where the left hand's fingers point; the hands' size (0 = in the sleeves)
        slv=(0.0, 0.0),                                              # the sleeves' low points: trail back, swing
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.004, 0.0), lift=0.0,   # skirt
        feet=((0.066, -0.096, 0.0, 10.0), (-0.066, -0.096, 0.0, -10.0)),   # x, y, z, toe-out (left, right)
        sg=SG_REST.copy(), sg_px=0, sigil="std", dim=False,          # the sigil: place (torso space), its own float in px, which stamp, dimmed
        key=True, key_dx=0,                                          # the key at the belt, and how far its foot has swung (px)
        glow=0.30, eyes=0,                                           # the sigil's light; eyes: 0 steady, 1 hot, -1 going out, -2 out
        kneel=0.0, fall=0.0, lie=0.0, back=0.0, spread=0.0,          # the death
        scale=(1.0, 1.0), sink=0.0, clip=None, goo=None, ink=None)   # the entrance


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame     0      1      2      3      4      5      6     7
# the hands draw the sigil in to the chest (1, 2), push it out at arm's length (3: it flares), hold it there (4, 5)
# and bring it home (6); 0 and 7 are the still. It all happens on the centre line.
A_BZ = [0, 0, 1, -1, -1, 0, 0, 0]                      # px
A_PITCH = [0, -3, -6, 8, 7, 4, 1, 0]
A_WR = [None, (0.145, -0.215, 0.660), (0.136, -0.180, 0.646), (0.134, -0.415, 0.728), (0.134, -0.410, 0.725), (0.145, -0.345, 0.690),
        (0.156, -0.275, 0.668), None]
A_EL = [None, (0.242, -0.005, 0.540), (0.252, 0.035, 0.540), (0.182, -0.190, 0.640), (0.183, -0.186, 0.637), (0.204, -0.130, 0.592),
        (0.226, -0.065, 0.555), None]
A_SG = [None, (0, -0.322, 0.716), (0, -0.290, 0.696), (0, -0.530, 0.800), (0, -0.525, 0.797), (0, -0.458, 0.758), (0, -0.388, 0.736), None]
A_SIG = ["std", "std", "std", "flare", "big", "big", "std", "std"]
A_FLARE = [0, -0.02, -0.03, 0.09, 0.07, 0.04, -0.01, 0]
A_SLV = [0, -0.03, -0.05, 0.10, 0.06, 0.02, 0.0, 0]
A_GLOW = [0.30, 0.40, 0.60, 1.0, 0.75, 0.50, 0.35, 0.30]
A_EYES = [0, 0, 1, 1, 1, 0, 0, 0]

W_BOB = [0, -1, -1, 0, 0, -1, -1, 0]                   # px: a glide -- it sinks a pixel onto each step


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes: hood, shoulders and hands rise a pixel, whole pixels only
        C.update(b=(0, 0, px_up(up)), sg_px=[0, 0, -1, 0, 0, 0, 1, 0][f], dim=f in (3, 4, 5),    # the sigil floats: it follows a frame later
                 sway=(0.013 * math.sin(ph - 0.8), 0.006 * math.sin(ph - 1.6)), flut=(0.008, ph),
                 slv=(0.010 * math.sin(ph - 1.2), 0.008 * math.sin(ph - 0.6)))
    elif anim == "walk":
        bob = W_BOB[f]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.066, -0.095 * c - 0.05, 0.040 * max(0.0, -s), 10.0)
        fr = (-0.066, 0.095 * c - 0.05, 0.040 * max(0.0, s), -10.0)
        C.update(b=(0.0, -0.008, px_up(bob)), pitch=3.0,
                 sway=(-0.020 * math.sin(ph - 0.7), 0.030 + 0.014 * math.cos(2 * ph - 0.6)),
                 knee=(0.055 * max(0.0, math.cos(ph - 0.5)), 0.055 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.012, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0), feet=(fl, fr),
                 slv=(0.022 + 0.014 * math.cos(2 * ph - 1.0), -0.016 * math.sin(ph - 0.9)),
                 sg_px=[0, 1, 0, -1, 0, 1, 0, -1][f], key_dx=[0, 1, 1, 0, 0, -1, -1, 0][f])
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):      # the cast opens and closes on the still
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], wl=np.array(A_WR[i]), el=np.array(A_EL[i]), sg=np.array(A_SG[i], dtype=float),
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.005 + 0.05 * abs(A_FLARE[i]), ph * 2), slv=(A_SLV[i], 0.0),
                 fdir=(-0.16, -0.22 + (0.10 if i == 2 else 0.0), 1.0), sigil=A_SIG[i], glow=A_GLOW[i], eyes=A_EYES[i])
    elif anim == "death":
        # the sigil snaps and the hands fly apart (1); it goes out and the knees give (2); on its knees, the hood sinking (3);
        # it goes over forwards (4), down (5), and what is left is a robe with nobody in it (6); 7 is the corpse and equals 6
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        up = [None, (0.290, -0.220, 0.780), (0.265, -0.200, 0.600), (0.215, -0.190, 0.500), (0.205, -0.170, 0.780),
              (0.215, -0.060, 0.985), (0.215, -0.050, 0.985), (0.215, -0.050, 0.985)][i]
        elb = [None, (0.265, -0.030, 0.620), (0.265, -0.020, 0.560), (0.230, -0.030, 0.560), (0.235, -0.080, 0.690),
               (0.235, -0.030, 0.800), (0.235, -0.030, 0.800), (0.235, -0.030, 0.800)][i]
        C.update(rigid=i < 2, kneel=[0, 0, 0.35, 1, 1, 1, 1, 1][i], fall=[0, 0, 0, 12, 50, 84, 88, 88][i],
                 lie=[0, 0, 0, 0, 0.30, 0.85, 1, 1][i], back=[0, 0, 0, 0.03, 0.12, 0.21, BACK_END, BACK_END][i], spread=[0, 0, 0, 0.3, 0.6, 1, 1, 1][i],
                 b=(0, 0.02 if i == 1 else 0.0, px_up(1 if i == 1 else 0)), pitch=[0, -8, 2, 8, 0, 0, 0, 0][i], roll=[0, 0, 0, 3, 5, 0, 0, 0][i],
                 h_pitch=[0, 0, 10, 24, 12, 0, 0, 0][i], h_yaw=[0, 0, 0, 0, 20, 50, 58, 58][i], h_roll=[0, 0, 3, 4, 4, 0, 0, 0][i],
                 wl=np.array(up), el=np.array(elb), fdir=[None, (0.35, -0.30, 1.0), (0.20, -0.7, 0.4), (0.1, -0.5, -0.8), (0.0, -0.8, 0.8),
                                                          (0.15, 0.0, 1.0), (0.15, 0.0, 1.0), (0.15, 0.0, 1.0)][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], sigil=[None, "snap", "motes", None, None, None, None, None][i],
                 glow=[0, 0.7, 0.2, 0, 0, 0, 0, 0][i], eyes=[0, 1, -1, -2, -2, -2, -2, -2][i], key=i < 3)
    elif anim == "rise":      # the entrance: it stands up out of a shadow (facing s only)
        i = int(f)
        muff = dict(wl=MUFF_W.copy(), el=MUFF_E.copy(), hand=0.0, sigil=None, glow=0.0, eyes=-3)
        if i >= 5:
            C.update({k: v for k, v in channels("idle", 0, view_deg).items() if k in ("sway", "flut", "slv")})
        C.update(**muff)
        if i <= 4:
            C.update(ink=9.0, key=False, clip=0.0,
                     sink=[1.40, 0.985, 0.700, 0.350, 0.0][i], scale=[(0.5, 1), (0.92, 1.0), (1.0, 1.0), (0.92, 1.0), (0.54, 1.175)][i],
                     goo=[[(0.0, 0.215, 0.052), (0.022, 0.188, 0.046), (0.046, 0.120, 0.030), (0.066, 0.052, 0.014), (0.074, 0.004, 0.004)],
                          [(0.0, 0.180, 0.100), (0.030, 0.130, 0.076), (0.070, 0.090, 0.060), (0.130, 0.010, 0.010)],
                          [(0.0, 0.205, 0.130), (0.035, 0.165, 0.108), (0.090, 0.130, 0.090), (0.170, 0.010, 0.010)],
                          [(0.0, 0.230, 0.165), (0.040, 0.185, 0.135), (0.110, 0.140, 0.105), (0.200, 0.010, 0.010)],
                          [(0.0, 0.180, 0.140), (0.040, 0.125, 0.098), (0.120, 0.080, 0.066), (0.260, 0.010, 0.010)]][i])
        elif i == 5:
            C.update(ink=9.0, key=False, clip=0.0, scale=(1.05, 1.050), flare=0.04)
        elif i <= 9:
            C.update(ink=[0.80, 0.42, None, None][i - 6], rigid=False, h_pitch=[8, 26, 46, 46][i - 6], pitch=[1, 4, 8, 8][i - 6], key=i >= 8)
        elif i == 10:
            pass
        elif i == 11:
            C.update(eyes=0)
        elif i == 12:
            C.update(eyes=0, wl=lerp(MUFF_W, WR_REST, 0.62) + (0.01, -0.01, -0.02), el=lerp(MUFF_E, EL_REST, 0.7), hand=1.0,
                     fdir=(-0.35, -0.40, 0.9))
        elif i == 13:
            C.update(eyes=0, wl=WR_REST - (0.022, 0, 0.006), el=EL_REST.copy(), hand=1.0, sigil="small", glow=0.2)
        else:
            return channels("idle", 0, view_deg)
    return C


# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while it casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the belt up it IS the attack, frame for
# frame -- the same channels, sigil, light and eyes -- and under it the walk takes one whole cycle (the left foot lands
# on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides a bob in WHOLE pixels: one pixel down on frames 1 and 5 (never on 0, 7 or the hit, 3). The
#     frame is cast with the body where the attack has it and the GROUND raised by the bob instead (the feet, the
#     hem, and the row nothing may fall below); the finished picture is then moved down by the bob. So the rays
#     meet the upper body exactly as they do in the attack and it all comes out as the attack's own pixels, a row
#     lower on the frames the walk dips.
#   * One clip serves advancing and backing away, so the step is the walk's but shorter and it stays under the robe
#     where the cast stands; the robe's trail to the rear is cut down. Nothing is reseated.
#   * Something always stands on the ground row, as in the attack (WA_PRESS logs each frame that needed setting down).
WA_STEP = 0.045          # the feet go this far either side of WA_Y (the walk: 0.095)
WA_Y = -0.096            # the middle of the step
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
    C.update(walk=True, ground=WA_UP[i],
             feet=((0.066, WA_Y - WA_STEP * c, z0 + WA_LIFT * max(0.0, -s), 10.0),
                   (-0.066, WA_Y + WA_STEP * c, z0 + WA_LIFT * max(0.0, s), -10.0)),
             sway=(sx - WA_SWAY * 0.020 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.030 + WA_SWAY * 0.014 * math.cos(2 * ph - 0.6)),
             knee=(WA_KNEE * 0.055 * max(0.0, math.cos(ph - 0.5)), WA_KNEE * 0.055 * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(amp, 0.010), fph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


BODY_LOW = ("skirt", "foot_l", "foot_r")


def body_matrix(C):
    return (T(C["b"]) @ T((0, 0, -KNEEL * C["kneel"])) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T((0, 0, -Z_WAIST)))


BACK_END, KEY_SLIDE = 0.23, {}         # how far back the heap ends up (it is centred on the anchor); per view, how far up the picture
KNEEL = 0.250                          # how far the waist drops when it is on its knees
PIVOT = np.array([0.0, -0.055, 0.085])  # ... and what it goes over: the knees


def hood_matrix(C, B, view_deg):
    return (B @ T(NECK) @ R4(ypr(C["h_yaw"] + VIEW_TWEAK[view_deg]["h_yaw"], C["h_pitch"], C["h_roll"])) @ T(-NECK))


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack, with the walk's feet and hem laid under it (THE WALKING CAST)
        C = walk_under(channels("attack", f, view_deg), f)
    else:
        C = channels(anim, f, view_deg)
    gpx = C.get("ground", 0)     # the walking cast: the ground is this many px higher as the frame is cast
    ROOT = R4(rot("z", view_deg))
    B = body_matrix(C)
    if C["fall"] > 0:
        B = T(PIVOT) @ R4(rot("x", C["fall"])) @ T(-PIVOT) @ B
    if C["rigid"]:      # the hood keeps the still's own picture: its orientation, and a move of whole pixels on the screen
        C0 = base_pose()
        B0 = body_matrix(C0)
        H0 = hood_matrix(C0, B0, view_deg)
        d = xform(ROOT, xform(B, NECK)) - xform(ROOT, xform(B0, NECK))
        dx, dy = round(d[0] * S_PX), round(float(d @ UPV) * S_PX)
        H = np.linalg.inv(ROOT) @ T((dx / S_PX, 0.0, 0.0)) @ T(UPV * dy / S_PX) @ T(VIEW * float(d @ VIEW)) @ ROOT @ H0
    else:
        H = hood_matrix(C, B, view_deg)
    M = dict(torso=B, belt=B, hood=H, lip_l=H, lip_r=H, dark=H)
    hands = {}
    for s_, sg in (("l", 1.0), ("r", -1.0)):
        mir = np.array([sg, 1.0, 1.0])
        w_, e_ = C["wl"] * mir, C["el"] * mir
        if s_ == "r":
            w_, e_ = (w_ if C["wr"] is None else C["wr"]), (e_ if C["er"] is None else C["er"])
        sh, el, wr = xform(B, SHO * mir), xform(B, e_), xform(B, w_)
        du, df = el - sh, wr - el
        M[f"arm_{s_}"] = T(sh) @ R4(aim((0, 0, -1), (0, -1, 0), du, (0, -1, 0.3))) @ np.diag([1.0, 1.0, float(np.linalg.norm(du)) / UP_L, 1.0])
        down = (0.0, 0.0, -1.0) if C["lie"] < 0.2 else (0.6 * sg, 0.0, -1.0)
        M[f"fore_{s_}"] = T(el) @ R4(aim((0, 0, 1), (0, -1, 0), df, down)) @ np.diag([1.0, 1.0, min(max(float(np.linalg.norm(df)) / FORE_L, 0.5), 1.4), 1.0])
        fd = B[:3, :3] @ (np.array(C["fdir"], dtype=float) * mir)
        palm = B[:3, :3] @ np.array([-1.0 * sg, -0.45, 0.0])
        k = max(C["hand"], 1e-3)
        M[f"cuff_{s_}"] = M[f"fore_{s_}"]
        M[f"hand_{s_}"] = T(wr) @ R4(aim((0, 0, 1), (0, -1, 0), fd, palm)) @ np.diag([k, k, k, 1.0])
        hands[s_] = wr
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe))
    lying = C["kneel"] >= 1.0
    M["key"] = T(KEY_DEAD) @ R4(rot("z", KEY_DEAD_YAW)) if lying else np.diag([0.0, 0.0, 0.0, 1.0])

    W = np.zeros((NV_ALL, 3))
    sx_, sz_ = C["scale"]
    for p in PARTS:
        n = p["name"]
        V = p["V"]
        if n == "goo":
            if C["goo"] is None:
                Vr = np.zeros_like(V)
            else:
                rows = C["goo"]
                z_ = V[:, 2] * rows[-1][0]
                zz = [r[0] for r in rows]
                Vr = np.stack([V[:, 0] * np.interp(z_, zz, [r[1] for r in rows]), V[:, 1] * np.interp(z_, zz, [r[2] for r in rows]), z_], 1)
        elif n == "skirt":
            w = np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1) ** 1.3         # 1 at the belt, 0 on the ground
            low = (1.0 - np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
            P = V + w[:, None] * (xform(B, V) - V)
            if gpx:
                P[:, 2] += (1.0 - w) * px_up(gpx)
            amp, fph = C["flut"]
            P[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            P[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph * 1.0 + 0.8))
            P[:, :2] *= (1.0 + low * C["flare"] + 0.13 * C["spread"] * np.clip(1.0 - w, 0, 1))[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):   # a knee pushes the cloth out in front
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.22) / 0.15) ** 2)
                P[:, 1] -= k * bump
                P[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            P[:, 2] += low * back * C["lift"] * 0.030
            P[:, 2] = np.maximum(P[:, 2], 0.004 + px_up(gpx) if gpx else 0.004)
            Vr = P
        elif n[:4] in ("fore", "cuff"):       # the low point of the sleeve swings and trails
            V = V.copy()
            e = np.clip(-V[:, 1] / 0.16, 0.0, 1.0) * np.clip(V[:, 2] / 0.10, 0.0, 1.0)
            V[:, 2] -= e * C["slv"][0]
            V[:, 0] += e * C["slv"][1]
            Vr = xform(M[n], V)
        else:
            Vr = xform(M[n], V)
        if n in ("foot_l", "foot_r") and C["kneel"] > 0:       # the feet go under the cloth
            c0 = Vr.mean(0)
            Vr = c0 + (Vr - c0) * max(1.0 - 1.6 * C["kneel"], 0.0)
        if C["lie"] > 0 and n not in ("key", "goo"):           # nobody in it: everything goes flat, a little rumpled
            q = C["lie"]
            keep = {"hood": 0.50, "lip_l": 0.50, "lip_r": 0.50, "dark": 0.40, "hand_l": 0.8, "hand_r": 0.8}.get(n, 0.38)
            z_ = np.maximum(Vr[:, 2], 0.0)
            Vr = Vr.copy()
            Vr[:, 2] = z_ * (1 - q) + q * (0.006 + z_ * keep) + 0.010 * q * np.sin(Vr[:, 0] * 27.0 + 1.0) * np.cos(Vr[:, 1] * 19.0)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.003)
        if (sx_, sz_) != (1.0, 1.0) and n != "goo":            # the entrance: pulled tall and thin
            Vr = Vr * (sx_, sx_, sz_)
        if C["sink"] and n != "goo":
            Vr = Vr - (0, 0, C["sink"])
        if n == "key":
            Vr = Vr + (0, BACK_END, 0)
        elif C["back"]:
            Vr = Vr + (0, C["back"], 0)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    slide = 0.0
    if C["fall"] > 0:         # facing the viewer it would lie below the ground row: the whole heap goes up the picture, along the floor
        over = (BOT_ROW - 0.05 - AY) / S_PX + float((W[:PARTS[PN["goo"]]["off"]] @ UPV).min())
        slide = max(-over, 0.0) / math.sin(ELEV)
        W[:, 1] += slide
        if f >= FRAMES - 2:
            KEY_SLIDE[view_deg] = slide
        elif lying:           # the key falls once, to where it stays
            if view_deg not in KEY_SLIDE:
                pose("death", FRAMES - 2, view_deg)
            k_ = PARTS[PN["key"]]
            W[k_["off"]:k_["off"] + len(k_["V"]), 1] += KEY_SLIDE[view_deg] - slide
    elif C["clip"] is None:
        over = (BOT_ROW - 0.05 - AY - gpx) / S_PX + W @ UPV          # < 0: this vertex would fall below the ground row
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    if C.get("walk"):      # the walking cast: something always stands on the ground row (see WA_PRESS)
        go = PARTS[PN["goo"]]["off"]
        hgt = W[:go] @ UPV
        hgt[PARTS[PN["key"]]["off"]:PARTS[PN["key"]]["off"] + len(PARTS[PN["key"]]["V"])] = 9.0
        lo, m = float(hgt.min()), (AY - BOT_ROW + 0.1 + gpx) / S_PX      # m: where the still's lowest point stands
        if lo > m + 0.02 / S_PX:
            k = int(hgt.argmin())
            p = [q for q in PARTS if q["off"] <= k < q["off"] + len(q["V"])][0]
            if p["name"] in BODY_LOW:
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
    RB = ROOT @ B
    HW = ROOT @ H
    bl = PARTS[PN["belt"]]
    return dict(W=W, C=C, view=view_deg, axis=xform(ROOT, (0.0, 0.0, 0.3)), belt_top=float(project(W[bl["off"]:bl["off"] + len(bl["V"])])[:, 1].min()),
                marks=[project(W[k]) for k in MARK_V], hood_shift=(dx, dy) if C["rigid"] else None,
                eyes=[xform(HW, EYE_L), xform(HW, EYE_R)], head_fwd=HW[:3, :3] @ np.array([0, -1.0, 0]),
                sig=xform(RB, C["sg"]) + np.array([0, slide + 0.0, px_up(C["sg_px"])]), key_at=xform(RB, KEY_AT) + (0, slide, 0))


EYE_L, EYE_R = np.array([0.050, -0.080, 0.868]), np.array([-0.050, -0.080, 0.868])     # hood space


# ---- the fit: in the S still the hood's peak lands on row TOP_ROW + 1 and the lowest point of the
# figure on row BOT_ROW - 1 (the outline takes a row each way)
def _low(W):
    """The lowest screen height of the figure (the two parts that are not there in the clips left out)."""
    return min(float((W[p["off"]:p["off"] + len(p["V"])] @ UPV).min()) for p in PARTS if p["name"] not in ("goo", "key"))


def _top_of(W):
    p = PARTS[PN["hood"]]
    return float((W[p["off"]:p["off"] + len(p["V"])] @ UPV).max())


def _fit():
    global S_PX, AY, PXZ
    for _ in range(3):      # the pose itself leans on the scale (the ground-row clamp), so settle it
        W = pose("idle", 0, 0)["W"]
        top, bot = _top_of(W), _low(W)
        S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 - 0.25)) / (top - bot)))
        AY = TOP_ROW + 1 - 0.25 + S_PX * top
        PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[cultist] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def cast(W, clip=None):
    """World vertices -> per-pixel buffers over the whole cell:
    cov, reg (winning region, -1 none), nrm, dep, pos, shad, grp. clip: what is lower than this is in the floor."""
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
    if clip is not None:
        ok = loc[:, 2] >= clip
        hi, loc = hi[ok], loc[ok]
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


LINE_GAP = 0.050
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to become line; 9 = never
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index
for _a, _b in (("torso", "skirt"), ("torso", "belt"), ("skirt", "belt"), ("arm_r", "fore_r"), ("arm_l", "fore_l"), ("goo", "hood"), ("goo", "skirt"),
               ("goo", "torso"), ("goo", "arm_l"), ("goo", "arm_r"), ("goo", "fore_l"), ("goo", "fore_r")):
    GAP[_gi(_a), _gi(_b)] = GAP[_gi(_b), _gi(_a)] = 9.0
for _far in ("torso", "skirt", "belt", "arm_r", "arm_l"):
    GAP[_gi(_far), _gi("hood")] = 0.012       # the hood's hem always draws
    for _near in ("fore_l", "fore_r", "arm_l", "arm_r"):
        if _far[:3] != "arm":
            GAP[_gi(_far), _gi(_near)] = 0.020      # a dark sleeve on a dark robe always gets its line
for _far in ("torso", "skirt", "belt", "hood", "arm_l", "arm_r", "fore_l", "fore_r"):
    for _near in ("hand_l", "hand_r", "key"):
        GAP[_gi(_far), _gi(_near)] = 0.010
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5

# ---- THE SIGIL: a flat disc that faces where the Cultist faces, one stamp per view and size, in true perspective.
# R the ring, T the triangle, '.' the dark glass between them. Seen from s and n it is the full ring; from se / nw (and,
# the other way round, sw / ne) it is narrow and its far side stands higher; from e and w it is a bright edge.
_FULL = ["...RRRR...", ".RR.TT.RR.", ".R..TT..R.", "R..T..T..R", "R..T..T..R", "R.T....T.R", "RTTTTTTTTR", ".RR....RR.", "...RRRR..."]
_HALF = ["...RRR.", "..R.T.R", ".R..T.R", "R..T.TR", "R..T.TR", "R.T..TR", "R.TTT.R", "RT...R.", ".RRRR.."]
_EDGE = ["R", "R", "R", "T", "T", "T", "R", "R", "R"]
_FULL_B = [".....RRRR.....", "...RR.TT.RR...", "..R...TT...R..", ".R...T..T...R.", ".R...T..T...R.", "R...T....T...R", "R...T....T...R",
           "R..T......T..R", "R..T......T..R", ".RTTTTTTTTTTR.", ".R..........R.", "..RR......RR..", "....RRRRRR...."]
_HALF_B = [".....RRRR.", "...RR...RR", "..R...T..R", ".R...T.T.R", ".R...T.T.R", "R...T..T.R", "R..T...T.R", "R..T....TR", "R.T...TTTR",
           "R.TTTT..R.", "RTT.....R.", "RR....RR..", ".RRRRR...."]
_EDGE_B = ["R", "R", "R", "R", "T", "T", "T", "T", "T", "R", "R", "R", "R"]
_FULL_S = [".RRRR.", "R.TT.R", "R.TT.R", "RTTTTR", ".RRRR."]


def _outside(rows):
    """The stamp's cells that lie outside the ring: '.' reached from the border -> ' '."""
    g = [list(r) for r in rows]
    h, w = len(g), len(g[0])
    todo = [(y, x) for y in range(h) for x in range(w) if (y in (0, h - 1) or x in (0, w - 1)) and g[y][x] == "."]
    while todo:
        y, x = todo.pop()
        if g[y][x] != ".":
            continue
        g[y][x] = " "
        todo += [(y + dy, x + dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= y + dy < h and 0 <= x + dx < w and g[y + dy][x + dx] == "."]
    return ["".join(r) for r in g]


_flip = lambda rows: [r[::-1] for r in rows]
SIGIL = {}
for _deg, _std, _big in ((0, _FULL, _FULL_B), (45, _HALF, _HALF_B), (90, _EDGE, _EDGE_B), (135, _flip(_HALF), _flip(_HALF_B)), (180, _FULL, _FULL_B),
                         (225, _HALF, _HALF_B), (270, _EDGE, _EDGE_B), (315, _flip(_HALF), _flip(_HALF_B))):
    SIGIL[_deg] = {"std": _outside(_std), "big": _outside(_big), "small": _outside(_FULL_S)}
# the flare: short hard rays off the ring (dx, dy from its middle), per kind of view; from the side it throws forward
_RAYS = {"full": ((-9, 0), (-10, 0), (-11, 0), (9, 0), (10, 0), (11, 0), (-7, -6), (-8, -7), (-9, -8), (7, -6), (8, -7), (9, -8),
                  (-7, 6), (-8, 7), (7, 6), (8, 7), (0, 8), (0, 9), (1, 8), (1, 9)),
         "half": ((-7, 0), (-8, 0), (-9, 0), (7, 0), (8, 0), (9, 0), (0, -8), (0, -9), (0, -10), (0, 8), (0, 9), (6, -6), (7, -7), (-6, -6), (-7, -7),
                  (-6, 6), (-7, 7), (6, 6), (7, 7)),
         "edge": ((2, 0), (3, 0), (4, 0), (5, 0), (2, -4), (3, -5), (4, -6), (2, 4), (3, 5), (4, 6), (0, -8), (0, -9), (0, 8), (0, 9))}
MOTES = {"snap": ((-7, -4), (6, -6), (7, 3), (-5, 6), (1, -8)), "motes": ((-7, -7), (5, -8), (8, 0), (-6, 4), (2, 6))}


def sigil_layer(P):
    """-> (map of sigil cells: 0 none, 1 glass, 2 ring, 3 triangle / core, 4 dying), its place (middle, px) or None."""
    C = P["C"]
    m = np.zeros((CELL, CELL), dtype=np.int8)
    kind = C["sigil"]
    if kind is None:
        return m
    px, py = project(P["sig"])
    deg = P["view"]
    form = {0: "full", 180: "full", 90: "edge", 270: "edge"}.get(deg, "half")
    fwd = 1 if deg in (45, 90, 135) else -1

    def put(x, y, t):
        if 3 <= x < CELL - 3 and 3 <= y < CELL - 3:
            m[y, x] = max(m[y, x], t)

    if kind != "motes":
        rows = SIGIL[deg]["big" if kind == "flare" else kind if kind in ("std", "big", "small") else "std"]
        h, w = len(rows), len(rows[0])
        x0, y0 = int(math.floor(px - 0.5 * w + 0.5 + 1e-6)), int(math.floor(py - 0.5 * h + 0.5 + 1e-6))
        cx, cy = x0 + 0.5 * (w - 1), y0 + 0.5 * (h - 1)
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == " ":
                    continue
                x, y = x0 + i, y0 + j
                if kind == "snap":        # it breaks into three pieces that jump apart; the glass is gone
                    if ch == ".":
                        continue
                    a = (math.degrees(math.atan2(-(y - cy), (x - cx) or 1e-6)) + 360) % 360 if form != "edge" else (45 if y < cy - 1 else 250 if y > cy + 1 else 150)
                    k = 0 if a < 100 else 1 if a < 220 else 2
                    if form != "edge" and min(abs(a - e_) for e_ in (0, 100, 220, 360)) < 13:
                        continue
                    ox, oy = ((2, -2), (-2, 0), (1, 2))[k]
                    put(x + ox, y + oy, 2 if ch == "R" else 3)
                else:
                    put(x, y, {".": 1, "R": 2, "T": 3}[ch])
        if kind == "flare":
            for dx, dy in _RAYS[form]:
                put(int(math.floor(cx + 0.5)) + (dx * fwd if form == "edge" else dx if dx <= 0 or w % 2 else dx - 1), int(round(cy)) + dy, 3 if max(abs(dx), abs(dy)) < 9 else 2)
    else:
        cx, cy = px, py
    if kind in MOTES:
        for dx, dy in MOTES[kind]:
            put(int(math.floor(cx + dx)), int(round(cy)) + dy + (3 if kind == "motes" else 0), 2 if kind == "snap" else 4)
    return m


# ---- THE KEY at the belt: an old iron vault key on two links of chain, one stamp per view by the way the hip faces.
# d dark, k iron, K lit. (rows, column of the chain)
_KF = ["..k..", "..d..", ".KKk.", "K...k", "K...k", ".Kkk.", "..K..", "..K..", "..Kkk", "..K..", "..Kkk"]
_K3 = [".k..", ".d..", ".KK.", "K..k", "K..k", ".Kk.", ".K..", ".K..", ".Kk.", ".K..", ".Kk."]
KEY_STAMPS = {0: ([r[::-1] for r in _K3], 2), 45: ([r[::-1] for r in _KF], 2), 90: ([r[::-1] for r in _KF], 2)}      # not there: the hip is behind the body


def eye_plan(P):
    """What of the two eyes this view shows, as pixel offsets from the stamp's corner: 'e' the eye, 'l' its low inner corner."""
    if float(P["head_fwd"] @ VIEW) < 0.15:
        return None
    (lx, _), (rx_, _) = project(P["eyes"][0]), project(P["eyes"][1])
    sp = abs(lx - rx_)
    right = P["head_fwd"][0] > 0          # it looks towards the picture's right
    if sp >= 3.7:
        return dict(w=6, px=[(0, 0, "e"), (1, 0, "e"), (4, 0, "e"), (5, 0, "e"), (1, 1, "l"), (4, 1, "l")])
    if sp >= 2.0:       # three-quarter: the near eye two wide, the far one a single column
        px = [(0, 0, "e"), (1, 0, "e"), (3, 0, "e"), (1, 1, "l")]
        return dict(w=4, px=px if right else [(3 - x, y, k) for x, y, k in px])
    return dict(w=1, px=[(0, 0, "e")])      # profile


EYE_PLAN, MARK_PLAN, HOOD0 = {}, {}, {}      # per view, decided once from the still: the eyes, the stole's marks, the hood's own pixels


def mark_plan(P, reg):
    """Which of the stole's marks this view shows and how wide each is cut: by the band's own pixels in the still."""
    out = {}
    for k, (x, y) in enumerate(P["marks"]):
        xi, yi = int(math.floor(x)), int(math.floor(y))
        row = reg[yi] == RI["stole"]
        if not row[xi]:
            continue
        a, b = xi, xi
        while row[a - 1]:
            a -= 1
        while row[b + 1]:
            b += 1
        w = b - a + 1
        near = P["W"][MARK_V[k]] @ VIEW > (P["W"][MARK_V[k]] * 0 + P["axis"]) @ VIEW - 0.02      # not one on the far side of the body
        if w >= 2 and near:
            out[k] = 3 if w >= 5 else 2 if w >= 3 else 1
    return out


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    # what is carried rigidly (the hood) moves in whole pixels, so it comes out the same picture by itself; holding it
    # to the last frame's pixels would only bend it. The rest is held.
    held = B["grp"] != GROUPS.index("hood")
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
    body = solid.copy()
    r = np.maximum(reg, 0)

    # ---- tone: four hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & CLOTH[r], -9.0, v)      # only cloth takes cast shadows
    T_ = REG_T[r]
    tone = (lit[..., None] > T_).sum(-1)
    if prev is not None:
        pt = prev["tone"]
        same = held & prev["solid"] & (prev["reg"] == reg)
        lo_ = np.where(pt > 0, np.take_along_axis(T_, np.maximum(pt - 1, 0)[..., None], -1)[..., 0], -99.0)
        hi_ = np.where(pt < 3, np.take_along_axis(T_, np.minimum(pt, 2)[..., None], -1)[..., 0], 99.0)
        tone = np.where(same & (lit > lo_ - T_HYST) & (lit < hi_ + T_HYST), pt, tone)
    # the sigil lights what faces it
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["sig"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.45) ** 2)
        tone = np.where(solid & (e > 0.20) & ~FLAT[r] & (r != RI["stole"]), np.minimum(tone + 1, 3), tone)
        glow = solid & (e > 0.42) & CLOTH[r]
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
    img[glow] = C_SIG["halo"]

    # ---- the pale edges: a cold back-light one pixel inside the outline on the far side and along the top, and on the key's side
    # the contour is never darker than the lit tone, so the dark cloth keeps its edge on a dark floor
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    open_l = ~shifted(solid, 0, 1, False)
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    edge_l = solid & REG_RIM[r] & (open_l | open_u) & ~rim & (B["nrm"][..., 0] < 0.1)
    img[rim] = REG_COL[r[rim], 3]
    img[edge_l] = REG_COL[r[edge_l], 4]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"] & held, 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = C_OUT

    # ---- the hood is the still's own picture: a pixel of its black that a shoulder would let in or take away is put back
    if P["hood_shift"] is not None and P["view"] in HOOD0:
        img0, void0 = HOOD0[P["view"]]
        sx_, sy_ = P["hood_shift"]
        want, had = shifted(void0, -sy_, sx_, False), shifted(img0, -sy_, sx_, -1)
        near_ = np.isin(g, [_gi(n_) for n_ in ("fore_l", "fore_r", "hand_l", "hand_r")])
        extra = solid & (reg == RI["void"]) & ~want & (had >= 0)
        img[extra] = had[extra]
        img[want & solid & (reg != RI["void"]) & ~near_] = C_VOID

    # ---- the marks carved into the stole: stamps, each riding on its own point of the cloth in whole pixels
    marks_at = {}
    if C["kneel"] == 0 and C["ink"] is None:
        for k, w_ in MARK_PLAN.get(P["view"], {}).items():
            fx_, fy_ = P["marks"][k]
            mx_, my_ = int(math.floor(fx_ - 0.5 * w_ + 0.5)), int(math.floor(fy_))
            if prev is not None and k in prev["marks"]:
                qx, qy, ox, oy = prev["marks"][k]
                if abs(fx_ - ox) < 0.8:
                    mx_, fx_ = qx, ox
                if abs(fy_ - oy) < 0.8:
                    my_, fy_ = qy, oy
            marks_at[k] = (mx_, my_, fx_, fy_)
            for dx, dy in GLYPHS[w_][MARKS[k][4]]:
                if solid[my_ + dy, mx_ + dx] and reg[my_ + dy, mx_ + dx] == RI["stole"] and not line[my_ + dy, mx_ + dx]:
                    img[my_ + dy, mx_ + dx] = C_MARK

    # ---- the entrance: what is still shadow is one near-black with a thin violet light along its open edges
    if C["ink"] is not None:
        drip = np.array([0.0, 0.055, 0.02, 0.085, 0.0, 0.035, 0.07, 0.01])[(_XX // 2) % 8]
        ink = solid & (B["pos"][..., 2] < C["ink"] + (drip if C["ink"] < 5 else 0.0))
        img[ink] = C_VOID
        img[ink & (open_u | ((open_l | open_r) & shifted(solid, -1, 0, False)))] = C_SIG["halo"]

    # ---- the eyes: a rigid stamp, its shape decided once per view (EYE_PLAN), moved in whole pixels with the hood
    plan = EYE_PLAN.get(P["view"])
    if plan and C["eyes"] > -2:
        (lx, ly), (rx_, ry_) = project(P["eyes"][0]), project(P["eyes"][1])
        fx_, fy_ = 0.5 * (lx + rx_), 0.5 * (ly + ry_)
        x0, iy = int(math.floor(fx_ - 0.5 * plan["w"] + 0.5 + 1e-6)), int(math.floor(fy_))
        for dx, dy, kind in plan["px"]:
            x_, y_ = x0 + dx, iy + dy
            if not (0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] == RI["void"]):
                continue
            if C["eyes"] < 0:
                img[y_, x_] = C_EYE_LOW if kind == "e" else C_VOID
            elif kind == "l":
                img[y_, x_] = C_EYE_LOW
            else:
                img[y_, x_] = (C_EYE, C_EYE_HOT)[int(C["eyes"])]

    # ---- the key at the belt, and its dark edge; hidden only by what really hangs in front of it (a sleeve)
    if C["key"] and P["view"] in KEY_STAMPS:
        rows, chain = KEY_STAMPS[P["view"]]
        kx, ky = project(P["key_at"])
        kd = 6.0 - float(P["key_at"] @ VIEW)
        x0, y0 = int(math.floor(kx)) - chain, int(math.floor(ky))
        km = np.zeros((CELL, CELL), dtype=np.int8)
        for j, row_ in enumerate(rows):
            for i, ch in enumerate(row_):
                if ch != ".":
                    km[y0 + j, x0 + i + (C["key_dx"] if j >= 4 else 0)] = {"d": 1, "k": 2, "K": 3}[ch]
        hid = solid & np.isin(g, [_gi(n_) for n_ in ("fore_l", "fore_r", "hand_l", "hand_r")]) & (B["dep"] < kd)
        km[hid] = 0
        edge = grow(km > 0) & (km == 0) & solid & ~hid
        img[edge] = C_OUT
        for k in (1, 2, 3):
            img[km == k] = C_IRON[k - 1]
        solid = solid | (km > 0)

    # ---- the sigil, in front of or behind the rest by its depth; its hard violet halo; the outline
    sm = sigil_layer(P)
    sd = 6.0 - float(P["sig"] @ VIEW)
    front = solid & (B["dep"] > sd) & (B["dep"] < 90)
    hidden = solid & ~front
    sm[hidden] = 0
    ringm = ~solid & grow(solid)
    sm[~solid & grow(hidden) & ~grow(front)] = 0           # it does not eat the outline of what stands before it
    halo = (sm == 0) & grow(sm > 1) & ~hidden & ~(solid & (reg == RI["void"]))      # it never eats into the hood's black
    img[ringm] = C_OUT
    img[halo & ~solid] = C_SIG["halo"]
    img[halo & front] = C_SIG["fill"]
    dim = bool(C["dim"])
    img[sm == 1] = C_SIG["halo"] if C["sigil"] == "flare" else C_SIG["fill"]      # the flare lights the glass
    img[sm == 2] = C_SIG["dim"] if dim else C_SIG["ring"]
    img[sm == 3] = C_SIG["ring"] if dim else C_SIG["core"]
    img[sm == 4] = C_SIG["dim"]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], sm[..., None] / 5.0, halo[..., None] * 1.0,
                          np.full(solid.shape + (1,), C["glow"] + C["eyes"] + 0.3 * dim)], -1)
    return img, dict(solid=body, reg=np.where(body, reg, -1), tone=tone, line=line, marks=marks_at), ref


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
UNIT = "cultist"
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
VAULT = ("283038", "182840", "406088")      # the vault's floors: slate, navy tile, bright blue tile
cells, refs = {}, {}
AY_FIT, AY_VIEW = AY, {}
IDLE0 = {}
SEED0 = {}      # what the idle's frame 0 was shaded FROM (the walking cast's frames 0 and 7 start there too)
belt_row = {}


def seat(dname, deg):
    """Every direction stands on the same ground row: the hem sits at a different depth from view to view."""
    global AY
    AY = AY_FIT
    AY = BOT_ROW - 0.1 + S_PX * _low(pose("idle", 0, deg)["W"])
    for _ in range(4):      # a torn point can be too thin to make a pixel: go down until the still really stands on the row
        P0 = pose("idle", 0, deg)
        B0 = cast(P0["W"])
        img0, st0, _r = shade(B0, P0)
        if np.nonzero(img0 >= 0)[0].max() >= BOT_ROW:
            break
        AY += 0.3
    MARK_PLAN[deg] = mark_plan(P0, st0["reg"])
    HOOD0[deg] = (img0, st0["reg"] == RI["void"])
    AY_VIEW[dname] = AY
    EYE_PLAN[deg] = eye_plan(P0)      # the eyes in this view: decided here, once, from the still


for dname, deg in ([] if ENTER_ONLY else DIRS):
    seat(dname, deg)
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            MARK_DECAL = P["C"]["kneel"] > 0
            bufs[f] = (cast(P["W"]), P)
            MARK_DECAL = False
            belt_row[(dname, anim, f)] = int(math.floor(P["belt_top"]))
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
    print(f"[cultist] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ---- the entrance: s only, 15 frames; the last one is the still itself
RISE_N = 15
rise = []
if ENTER_ONLY or not PARTIAL:
    seat("s", 0)
    state = None
    for f in range(RISE_N):
        P = pose("rise", f, 0)
        if f in (5, 6, 10):
            state = None
        img, state, _r = shade(cast(P["W"], P["C"]["clip"]), P, state)
        rise.append(img)
    if "s" in IDLE0:
        rise[-1] = IDLE0["s"][0].copy()
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_rise.png"), np.concatenate([to_rgba(im) for im in rise], 1))
    for f, im in enumerate(rise):
        ys, xs = np.nonzero(im >= 0)
        print(f"[cultist] rise {f:2d}: rows {ys.min()}..{ys.max()} ({BOT_ROW - ys.min() + 1} px above the ground row) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} wide)")
    # the contact sheet: 3x, five frames a row, on the slate
    k_ = [big(flat(to_rgba(im)[10:78, 12:68], VAULT[0]), 3) for im in rise]
    save_rgba(os.path.join(OUT, "enter", "rise_contact_3x.png"), np.concatenate([np.concatenate(k_[i:i + 5], 1) for i in range(0, RISE_N, 5)], 0))
RENDER_S = time.time() - T0
if ENTER_ONLY:
    sys.stdout.flush()
    os._exit(0)

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + rise for i in np.unique(v[v >= 0])})
print(f"[cultist] colours used: {len(used)} (limit 32): {' '.join(used)}")
for d_, deg_ in DIRS:
    new_ = cells[(d_, "idle", 0)]
    ny_, nx_ = np.nonzero(new_ >= 0)
    print(f"[cultist] {d_:>2} still: rows {ny_.min()}..{ny_.max()} ({ny_.max() - ny_.min() + 1} px) cols {nx_.min()}..{nx_.max()} ({nx_.max() - nx_.min() + 1} px); eyes {EYE_PLAN[deg_] and EYE_PLAN[deg_]['w']}")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (int(m), dname, f)
    if m < 3 or ys.max() > BOT_ROW:
        print(f"[cultist] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
print("[cultist] smallest cell margin: " + "  ".join(f"{a} {m} px ({d} frame {f})" for a, (m, d, f) in worst.items()))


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
        print(f"[cultist] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below the belt's top row "
              f"({belt_row[(dname, 'attack', 0)]} in the still), and the lowest row: " + "  ".join(out_))
if WA_PRESS:
    _dn = {deg_: d_ for d_, deg_ in ALL_DIRS}
    print("[cultist] walk_attack, set down on the ground row (view frame part: px it was short): " +
          "  ".join(f"{_dn[v_]} {f_} {n_}: {d_}" for v_, f_, n_, d_ in sorted(set(WA_PRESS))))
if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
for a in done_anims:       # one sheet an animation: a row a direction, all eight frames, 3x, in two halves; and all of it at 1x on the three floors
    ds = [d for d, _ in ALL_DIRS if (d, a, 0) in cells]
    strip = {d: np.concatenate([to_rgba(cells[(d, a, f)])[8:77, 6:74] for f in range(FRAMES)], 1) for d in ds}
    for h_, part_ in enumerate((ds[:4], ds[4:])):
        if part_:
            save_rgba(os.path.join(VIEWS, f"sheet_{a}_{'ab'[h_]}.png"), big(np.concatenate([flat(strip[d], VAULT[0]) for d in part_], 0), 3))
    save_rgba(os.path.join(VIEWS, f"sheet1x_{a}.png"), np.concatenate([np.concatenate([flat(strip[d], bg) for d in ds], 0) for bg in VAULT], 1))

have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
if all((d, a, FRAMES - 1) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):
    # the cast directly above the walking cast, 3x: s, se, e, n, w
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), VAULT[0]), 3)
                              for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))
if all(have(d) for d in COMPASS):      # the eight stills in compass order on the vault's floors, at 4x, 2x and game size
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate([sheet([still(d) for d in h_], lambda c: c[14:78, 12:68], 6, (VAULT[0],)) for h_ in (COMPASS[:4], COMPASS[4:])], 0))
    save_rgba(os.path.join(OUT, "floors.png"), sheet([still(d) for d in COMPASS], lambda c: c, 2, VAULT))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), sheet([still(d) for d in COMPASS], lambda c: c[14:78, 12:68], 1, VAULT))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):      # the eight corpses
    save_rgba(os.path.join(OUT, "corpses.png"),
              np.concatenate([sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in h_], lambda c: c[34:78, 2:78], 5, (VAULT[0],)) for h_ in (COMPASS[:4], COMPASS[4:])], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    GIF_ALL = os.path.join(HERE, "..", "sheets", "gif-all.cjs")
    jobs = [["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
             "--bg=" + VAULT[0], "--dirs=" + ",".join(COMPASS), OUT],
            # walk_attack.gif: the attack beside the walking cast, a row a direction
            ["node", GIF_ALL, os.path.join(OUT, "walk_attack.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
             "--bg=" + VAULT[0], "--anims=attack,walk_attack", "--dirs=" + ",".join(COMPASS), OUT]]
    for job in jobs:
        try:
            res = subprocess.run(job, capture_output=True, text=True, timeout=180)
            print("[cultist]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print("[cultist] gif failed:", ex)
print(f"[cultist] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
