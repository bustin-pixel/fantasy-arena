"""Imp -- the Sealed Vault's arcane vermin: the approved Void Imp's kin, in blue, with blue fire.

A copy of ../void_imp/void_imp.py (which, unchanged, redraws the game's Void Imp byte for byte: 48 files of 48). The body,
the scale (fixed at the Void Imp's own 25.118 px a unit), the pose, the wingbeat, the clips and their timing are the approved
ones; read that script's header for them. What is this one's own:

  colour   skin #2563eb, lit edges #7db4ff, shadows #132a6b; blue-black wings with grey-blue finger bones; bone-pale horns and
           claws; pale yellow eyes; blue fire (#1d4ed8 rim, #38bdf8, #a5f3fc, white heart) over the RIGHT hand, with a dark
           line round it where it stands in front of the blue skin.
  marks    longer horns, swept back in a curve (HORN_PATH); a notch torn out of the LEFT wing's outer edge, the second finger
           broken off short (NOTCH, W_TIP2L); claws on the feet and the left hand.
  steady   the eyes and mouth of a hovering clip are placed once, from its first frame, and carried by the head (FACES).
  the way in   enter/imp_s_portal.png, 15 frames of 80 x 80, anchor (40, 72): enter_channels().

RUN (from the game's root; about 7 s):   vault_imp/run.sh [--quick | --dirs se,ne | --anims attack | --enter | --no-gif | --out DIR]
Writes vault_imp/out: 48 game files, enter/, and the review sheets. view.sh makes the enlarged sheets and floors.png.
Nothing is copied into the game.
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
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "imp"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
GROUND_ROW = 72           # the anchor row: the ground beneath it
HEIGHT_PX = float(arg("--height", 29))     # horn tips to feet in the se still, outline included (the current sprite: 43)
HOVER_PX = float(arg("--hover", 5))        # rows between the outline under its feet and row 72, at rest (the bob adds 0-2)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "406088", "283038"      # the vault's palest tiles, its slate

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell.
OUTLINE = "0a0f22"       # near-black, the darkest shade of its own blue
BODY = "1d4bb8"
ACCENT = "38bdf8"        # the blue fire
RAMPS = {  # shadow, base, light, lit edge
    "skin":  ("132a6b", BODY, "2563eb", "7db4ff"),
    "wing":  ("0c142e", "131e43", "1b2a58", "1b2a58"),     # blue-black membranes
    "bone":  ("35456e", "566a9a", "7d92be", "7d92be"),     # the wing's arm and fingers: lighter, so the dark wing keeps its shape on a dark floor
    "horn":  ("857d66", "c2b998", "efe6cb", "efe6cb"),     # bone-pale
    "claw":  ("c2b998", "efe6cb", "efe6cb", "efe6cb"),
    "barb":  ("1d4ed8", ACCENT, ACCENT, "a5f3fc"),          # the tail's tip, the colour of its fire
}
FX = {"halo": "1d4ed8", "outer": ACCENT, "mid": "a5f3fc", "core": "ffffff", "smoke": "6f7f9e"}
EMBER_LIT = ("4b8bff", "8fd6ff")       # skin lit by the flame: near, nearest
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_TEETH = ci("fde68a"), ci("efe6cb")
C_LIT = [ci(c) for c in EMBER_LIT]

C_DEEP = ci("4a4638")
DIM = [(ci(a_), ci(b_)) for a_, b_ in ((RAMPS["skin"][3], RAMPS["skin"][1]), (RAMPS["skin"][2], RAMPS["skin"][0]), (RAMPS["skin"][1], RAMPS["skin"][0]),
                                      (RAMPS["skin"][0], RAMPS["wing"][0]), (RAMPS["horn"][2], RAMPS["horn"][0]), (RAMPS["horn"][1], "4a4638"), ("efe6cb", RAMPS["horn"][0]))]

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("skin",  "skin", 1.0,  0.03, 0.42, 0.83, -1, True),
    ("wing",  "wing", 0.9, -0.30, 0.62, 9.0, -1, False),
    ("bone",  "bone", 1.3, -0.30, 0.50, 9.0, -1, False),
    ("horn",  "horn", 1.5, -0.05, 0.45, 9.0, -1, False),
    ("barb",  "barb", 1.6, -0.20, 9.0, 9.0, -1, False),
    ("claw",  "claw", 1.6, -0.10, 9.0, 9.0, -1, False),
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
FLAT = np.array([False for r in REGIONS])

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
GROUPS = ["", "body", "head", "horn",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l",
          "wing_r", "wing_l", "tail", "barb"]


def part(name, geo, front, back=None, group="body", smooth=True, caster=True, center=None, m=None):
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


# --- proportions (body space: right = -X, forward = -Y, up = +Z; the soles hang at z = 0, the horn
# tips reach about 1.0). After the hand-drawn imp: the head a third of it, the belly a round pot,
# the legs a fifth, everything else thin.
C_BELLY = np.array([0.0, -0.045, 0.360])  # the belly's centre: the body turns about it
NECK = np.array([0.0, -0.010, 0.560])     # the head's pivot, body space
SHO = np.array([0.190, -0.040, 0.500])    # left shoulder (+X), body space; the right one is mirrored
HIP = np.array([0.100, 0.000, 0.200])     # left hip
UA, FA, HAND = 0.170, 0.170, 0.040        # upper arm, forearm, wrist -> the hand's centre
TH, SH = 0.090, 0.090                     # thigh, shin
ANKLE = np.array([0.0, 0.020, 0.035])     # the ankle, in the foot's own frame
WROOT = np.array([0.070, 0.150, 0.490])   # the left wing's root on the back
W_SWEEP, W_TILT = float(arg("--sweep", 22.0)), float(arg("--tilt", 12.0))   # degrees: swept back, leaning back

part("belly", superellipsoid(0.54, 0.52, 0.46, U=20, V=10, c=tuple(C_BELLY)), "skin", group="body", m="B")
part("chest", superellipsoid(0.36, 0.30, 0.20, U=16, V=8, c=(0.0, -0.005, 0.500)), "skin", group="body", m="B", caster=False)

# ---- the head (origin = the neck pivot): a ball, a little wider than tall; two horns that curve out and in
HEAD_C, HEAD_R = np.array([0.0, -0.025, 0.125]), np.array([0.235, 0.210, 0.195])
part("head", superellipsoid(2 * HEAD_R[0], 2 * HEAD_R[1], 2 * HEAD_R[2], U=20, V=10, c=tuple(HEAD_C)), "skin", group="head", m="H")


def HORN_PATH(s_):       # longer than its kin's and swept back over the skull
    return [(s_ * 0.105, -0.040, 0.245), (s_ * 0.195, 0.000, 0.290), (s_ * 0.262, 0.065, 0.335), (s_ * 0.285, 0.140, 0.395),
            (s_ * 0.268, 0.200, 0.465), (s_ * 0.230, 0.235, 0.535)]


for _s, _n in ((1, "l"), (-1, "r")):
    part(f"horn_{_n}", sweep(HORN_PATH(_s), lambda t: 0.058 * (1 - t) + 0.014, seg=8),
         "horn", group="horn", m="H", caster=False)
HEAD_TOP = float(NECK[2] + HEAD_C[2] + HEAD_R[2])


def head_pt(az, zh):
    """A point on the head's surface (head space) and its outward normal: az degrees round from straight ahead (+ = its left)."""
    k = math.sqrt(max(1.0 - ((zh - HEAD_C[2]) / HEAD_R[2]) ** 2, 0.0))
    a = math.radians(az)
    p = np.array([HEAD_R[0] * k * math.sin(a), HEAD_C[1] - HEAD_R[1] * k * math.cos(a), zh])
    n = (p - HEAD_C) / HEAD_R ** 2
    return p, n / np.linalg.norm(n)


# ---- arms and legs (built hanging down -Z from the joint): thin; a ball of a hand, a small flat foot
_ua = tube([(0.020, 0.030, 0.030), (0.0, 0.040, 0.040), (-UA, 0.034, 0.034)], seg=10)
_fa = tube([(0.010, 0.033, 0.033), (-FA, 0.030, 0.030)], seg=10)
_hand = superellipsoid(0.105, 0.105, 0.105, U=10, V=6, c=(0.0, 0.0, -FA - HAND))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "skin", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "skin", group=f"arm_{_n}f", caster=False)
    part(f"hand_{_n}", _hand, "skin", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")
_th = tube([(0.020, 0.038, 0.038), (-TH, 0.034, 0.034)], seg=10)
_sh = tube([(0.010, 0.034, 0.034), (-SH, 0.030, 0.030)], seg=10)
_foot = superellipsoid(0.105, 0.150, 0.066, 0.8, 0.9, U=10, V=6, c=(0.0, -0.028, 0.033))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "skin", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "skin", group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _foot, "skin", group=f"foot_{_n}", caster=False)

# ---- the wings: a thin membrane in the wing's own plane (u = out along the span, w = up), scalloped between
# three finger tips; the arm runs from the root up to the wrist, the fingers fan out from the wrist.
WS_U, WS_W = float(arg("--wing-u", 0.90)), float(arg("--wing-w", 0.82))    # the wing's size: along the span, up and down


def _w(u, w):
    return (u * WS_U, w * WS_W)


W_ROOT_T, W_ARM, W_WRIST, W_LEAD, W_TIP1 = _w(0.000, 0.060), _w(0.140, 0.240), _w(0.270, 0.360), _w(0.440, 0.270), _w(0.600, 0.080)
W_CLAW = (_w(0.255, 0.350), _w(0.282, 0.410), _w(0.305, 0.345))            # the thumb claw on the wrist
W_TIP2, W_TIP3, W_ROOT_B = _w(0.430, -0.140), _w(0.210, -0.220), _w(0.000, -0.090)
W_SC1, W_SC2, W_SC3 = _w(0.460, 0.120), _w(0.310, 0.030), _w(0.120, -0.030)    # the scallops (curve controls)
WING_C = _w(0.200, 0.080)
WING_T = float(arg("--wing-t", 0.042))        # the membrane's thickness: a pixel and a bit, so edge-on it is one thin line


def _bez(p0, c, p1, n):
    return [tuple((1 - t) ** 2 * np.array(p0) + 2 * t * (1 - t) * np.array(c) + t * t * np.array(p1)) for t in np.linspace(0, 1, n + 1)[:-1]]


WING_POLY = ([W_ROOT_T, W_ARM] + list(W_CLAW) + [W_LEAD] + _bez(W_TIP1, W_SC1, W_TIP2, 5) + _bez(W_TIP2, W_SC2, W_TIP3, 5)
             + _bez(W_TIP3, W_SC3, W_ROOT_B, 5) + [W_ROOT_B])
WING_TIP_I = 6                                # the outer finger tip's place in the outline
# the LEFT wing's own outline: a notch torn out of its outer edge, between the first two fingers
W_TIP2L = _w(0.392, -0.060)                   # and that second finger is broken off short
NOTCH = (_w(0.555, 0.070), _w(0.385, 0.215))
WING_POLY_L = ([W_ROOT_T, W_ARM] + list(W_CLAW) + [W_LEAD, W_TIP1] + list(NOTCH) + _bez(W_TIP2L, W_SC2, W_TIP3, 5)
               + _bez(W_TIP3, W_SC3, W_ROOT_B, 5) + [W_ROOT_B])


def ears(poly):
    """Triangles of a simple polygon that need not be star-shaped (ear clipping)."""
    P = [np.array(p, dtype=float) for p in poly]
    idx, out = list(range(len(P))), []
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    sgn = math.copysign(1, sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))))
    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(P[i], P[j], P[l]) * sgn <= 1e-9:
                continue
            if any(min(cr(P[i], P[j], P[q]) * sgn, cr(P[j], P[l], P[q]) * sgn, cr(P[l], P[i], P[q]) * sgn) > -1e-9 for q in idx if q not in (i, j, l)):
                continue
            out.append((i, j, l))
            idx.pop(k)
            break
        else:
            idx.pop(0)
    return out + [tuple(idx)]


def torn_geo(poly, thick):
    """flat_geo for an outline with a tear in it."""
    n = len(poly)
    V = [(x, -thick / 2, z) for x, z in poly] + [(x, thick / 2, z) for x, z in poly]
    F = [t for i, j, k in ears(poly) for t in ((i, j, k), (i + n, k + n, j + n))]
    return V, F + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]


def flat_geo(poly, thick, centre):
    """A thin plate in the XZ plane from an outline (x, z) that is star-shaped about `centre`."""
    n = len(poly)
    V = ([(x, -thick / 2, z) for x, z in poly] + [(x, thick / 2, z) for x, z in poly]
         + [(centre[0], -thick / 2, centre[1]), (centre[0], thick / 2, centre[1])])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(2 * n, i, j), (2 * n + 1, j + n, i + n), (i, i + n, j + n, j)]
    return V, F


_wing = flat_geo(WING_POLY, WING_T, WING_C)
_wing_l = torn_geo(WING_POLY_L, WING_T)
part("wing_l", _wing_l, "wing", group="wing_l", smooth=False, caster=False)
part("wing_r", mirrored(_wing), "wing", group="wing_r", smooth=False, caster=False)
WING_V, WING_VL = np.array(_wing[0], dtype=float), np.array(_wing_l[0], dtype=float)      # right (before mirroring), left
WING_BONES = ((W_ROOT_T, W_ARM), (W_ARM, W_WRIST), (W_WRIST, W_TIP1), (W_WRIST, W_TIP2), (W_WRIST, W_TIP3))
BONE_W = float(arg("--bone", 0.020))

# ---- the tail: thin, out behind and round to its LEFT, ending in a barb the colour of the fire
TAIL0 = np.array([(0.000, 0.150, 0.280), (0.020, 0.270, 0.180), (0.100, 0.350, 0.100), (0.220, 0.365, 0.075),
                  (0.320, 0.320, 0.130), (0.365, 0.260, 0.240)])
TAIL_TRAIL = np.array([(0.000, 0.150, 0.280), (0.012, 0.270, 0.200), (0.040, 0.380, 0.120), (0.090, 0.470, 0.060),
                       (0.140, 0.540, 0.040), (0.170, 0.600, 0.070)])       # flying: streaming out behind
TAIL_LIMP = np.array([(0.000, 0.150, 0.280), (0.030, 0.220, 0.190), (0.100, 0.200, 0.070), (0.200, 0.100, -0.010),
                      (0.280, -0.050, -0.050), (0.340, -0.200, -0.070)])    # dead, face down: draped over the rump to the ground
TAIL_SUB = 3


def tail_geo(pts):
    path = catmull([tuple(p) for p in pts], TAIL_SUB)
    return sweep(path, lambda t: 0.037 - 0.009 * t, seg=6), path


part("tail", tail_geo(TAIL0)[0], "skin", group="tail", caster=False)
BARB_L = 0.150
part("barb", loft([ring(z, r, r, seg=8) for z, r in ((-0.020, 0.030), (0.010, 0.036), (0.030, 0.078), (0.090, 0.040), (BARB_L, 0.006))]),
     "barb", group="barb", caster=False)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
FIGURE_GROUPS = np.array([g not in ("", "wing_r", "wing_l", "tail", "barb") for g in GROUPS])   # horn tips to feet: no wings, no tail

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
FIGV = np.concatenate([np.full(len(p["V"]), bool(FIGURE_GROUPS[p["group"]])) for p in PARTS])
FEETV = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] in ("foot_r", "foot_l")) for p in PARTS])
TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)


def _seg_d(u, w, a, b):
    ax_, ay_ = a
    bx_, by_ = b
    dx, dy = bx_ - ax_, by_ - ay_
    t = np.clip(((u - ax_) * dx + (w - ay_) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(u - (ax_ + t * dx), w - (ay_ + t * dy))


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    names = TP_ARR[pidx]
    wing = (names == "wing_l") | (names == "wing_r")
    if wing.any():
        u, w = np.abs(rest[:, 0]), rest[:, 2]
        d = np.full(len(rest), 9.0)
        for a, b in WING_BONES:
            d = np.minimum(d, _seg_d(u, w, a, b))
        reg[wing & (d < BONE_W)] = RI["bone"]
    # bone claws: the front of each foot, the finger ends of the hands
    foot = (names == "foot_r") | (names == "foot_l")
    reg[foot & (rest[:, 1] < -0.056)] = RI["claw"]
    hand = (names == "hand_l") | (names == "hand_r")
    reg[hand & (rest[:, 2] < -FA - HAND - 0.008)] = RI["claw"]
    return reg


# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 30.0, GROUND_ROW - 0.1
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units
HOVER = 0.0                                       # the rest height of the soles above the ground, model units (fitted)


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


# ---- THE POSE. One 3D pose, set once in body space, the same in every view; only the camera turns.
# Hands are given in the HOVER frame (the body's own frame before it tilts: right = -X, forward = -Y,
# z above its soles' rest height); feet in BODY space (the legs dangle from it and tilt with it).
_h = arg("--hand")
HAND_R0 = np.array([float(v) for v in _h.split(",")]) if _h else np.array([-0.220, -0.400, 0.440])   # the flame hand: the RIGHT
HAND_L0 = np.array([0.265, -0.100, 0.330])
REST_PITCH = float(arg("--rest-pitch", 8.0))          # it hangs in the air a little hunched forward
PALM_OFF = np.array([0.0, -0.045, 0.065])            # the flame floats just over the fingers
FEET0 = ((0.105, -0.030, 0.000, 12.0, 10.0), (-0.105, -0.010, 0.018, -12.0, 16.0))   # left, right: x, y, z, toe-out, toes-down
# the wingbeat, frame by frame: the stroke (degrees above the horizontal), the finger tips' lag, the body's bob (px)
FLAP = [20, 2, -18, -24, -12, 6, 24, 32]              # down on 0-3 (fast), up on 4-7
BEND = [12, 16, 10, 0, -14, -18, -10, 2]              # + = the tips trail above the stroke (down), - = below it (up)
BOB = [0, 1, 1, 2, 2, 1, 0, 0]                        # it rises on the downstroke and sinks on the upstroke
# death: it goes over on to its face, and turns as it falls (at most a quarter turn) so that it lies ACROSS the picture
TURN = {0: 90.0, 45: 45.0, 90: 0.0, 135: -45.0, 180: 90.0, 225: 45.0, 270: 0.0, 315: -45.0}
SLIDE, BACKS = {}, {}        # per view, measured below: what centres the fallen body in the cell and seats it on the ground row
FALL_PIV = np.array([0.0, -0.270, 0.0])               # it goes over FORWARD about a point under its belly's front
SEAT_PX = float(arg("--seat", 0.5))                   # the fallen body's lowest point, this far below the ground row's top edge


def base_pose():
    return dict(
        z=0.0, hover=1.0, b=(0.0, 0.0),                               # bob (px), share of the hover height, drift (never used alive)
        pitch=REST_PITCH, yaw=0.0, roll=0.0,                          # the whole body, about its belly
        h_yaw=0.0, h_pitch=-0.75 * REST_PITCH, h_roll=0.0,                          # head, on top of the body
        hand_r=HAND_R0.copy(), hand_l=HAND_L0.copy(), pole_r=(-0.5, 0.3, -1.0), pole_l=(0.7, 0.6, -0.4),
        feet=FEET0, flap=float(FLAP[0]), bend=float(BEND[0]),
        tail=TAIL0, sway=(0.0, 0.0),
        flame=1.0, f_ph=0.0, f_lean=0.0, glow=0.62, sparks=0, smoke=0, eyes=1, embers=None,
        fall=0.0, turn=0.0, slide=0.0, backs=0.0, dead=0, sweep=W_SWEEP, tilt=W_TILT)


# ---- the throw, frame by frame. R, L: the hands (hover frame). The right hand rears up and back beside the head,
# then whips forward on to the body's centre line (x = 0): seen from in front or behind, the throw goes straight
# down the middle of the frame. The body coils away (yaw < 0 takes the right shoulder back) and unwinds.
ATT = [
    None,
    dict(z=1, pitch=-3, yaw=-10, roll=-2, h_yaw=7, h_pitch=-4, R=(-0.250, -0.100, 0.840), L=(0.240, -0.180, 0.360),
         pole=(-0.9, 0.3, -0.3), flame=1.45, glow=0.85),
    dict(z=2, pitch=-12, yaw=-22, roll=-3, h_yaw=15, h_pitch=4, R=(-0.290, 0.160, 0.840), L=(0.200, -0.260, 0.420),
         pole=(-0.9, 0.4, -0.2), flame=2.0, glow=1.0),
    dict(z=1, pitch=20, yaw=14, roll=2, h_yaw=-8, h_pitch=-12, R=(0.000, -0.440, 0.500), L=(0.300, 0.100, 0.340),
         pole=(-0.6, 0.2, -0.8), flame=0.0, glow=0.0, sparks=1),
    dict(z=1, pitch=22, yaw=16, roll=2, h_yaw=-9, h_pitch=-13, R=(0.010, -0.450, 0.470), L=(0.300, 0.120, 0.330),
         pole=(-0.6, 0.2, -0.8), flame=0.0, glow=0.0, sparks=2),
    dict(z=1, pitch=9, yaw=6, roll=1, h_yaw=-3, h_pitch=-5, R=(-0.170, -0.370, 0.450), L=(0.285, 0.020, 0.310),
         pole=(-0.5, 0.3, -1.0), flame=0.40, glow=0.25),
    dict(z=0, pitch=2, yaw=1, roll=0, h_yaw=0, h_pitch=-1, R=(-0.290, -0.290, 0.440), L=(0.275, -0.040, 0.300),
         pole=(-0.5, 0.3, -1.0), flame=0.75, glow=0.45),
    None,     # 7 = the still, exactly
]


# ---- the way in: out of an upright ring of blue fire that faces the viewer (the game draws the ring). Its black mouth is an
# oval 26 x 38 px, middle 19 px above the ground point; the imp hauls itself up over the lower rim as over a window sill.
ENTER_N = 15
MOUTH_CX, MOUTH_CY, MOUTH_RX, MOUTH_RY = 40.0, GROUND_ROW - 19.0, 13.0, 19.0
RIM_GRIP = (0.262, -0.100, 0.236)              # the left hand on the rim, world: 7 px out, 4 px above the ground point
FOLDED = dict(flap=30.0, bend=-88.0, sweep=48.0, tilt=4.0)


def enter_channels(f):
    C = base_pose()
    if f >= ENTER_N - 1:
        return channels("idle", 0, 0)
    C.update(flame=0.0, glow=0.0, sway=(0.0, 0.0), f_ph=0.8 * f, **FOLDED)
    if f <= 4:                                 # only the head and the claws; the rest is in the dark of the mouth
        C.update(z=[-8.5, -8.5, -8.0, -7.0, -7.0][f], pitch=4.0, h_pitch=[-2, -2, -4, -8, -8][f], h_yaw=[0, 0, 0, -40, 40][f],
                 h_roll=[0, 0, 0, 4, -4][f], grip=RIM_GRIP, dim=int(f <= 2), stage=f, sill=1)
    elif f == 5:                               # heaves itself up on its arms, shoulders through
        C.update(z=-2.5, pitch=14.0, h_pitch=-14.0, grip=RIM_GRIP, stage=5, sill=1, pole_r=(-1.0, 0.5, 0.2), pole_l=(1.0, 0.5, 0.2))
    elif f == 6:                               # half out, leaning at the viewer
        C.update(z=0.5, b=(0.0, -0.10), pitch=38.0, h_pitch=-26.0, stage=6, sill=1,
                 hand_r=np.array((-0.300, -0.400, 0.150)), hand_l=np.array((0.300, -0.400, 0.150)),
                 feet=((0.110, 0.080, 0.050, 10.0, 40.0), (-0.110, 0.080, 0.050, -10.0, 40.0)))
    elif f == 7:                               # out: a ball, still folded, dropping
        C.update(z=-3.0, pitch=26.0, h_pitch=-2.0, stage=7, hand_r=np.array((-0.150, -0.330, 0.240)), hand_l=np.array((0.150, -0.330, 0.240)),
                 feet=((0.095, -0.190, 0.120, 8.0, -10.0), (-0.095, -0.190, 0.120, -8.0, -10.0)), tail=lerp(TAIL0, TAIL_LIMP, 0.35))
    elif f == 8:                               # the wings snap wide open
        C.update(z=-2.0, pitch=2.0, h_pitch=-8.0, stage=8, flap=13.0, bend=8.0, sweep=-2.0, tilt=0.0,
                 hand_r=np.array((-0.390, -0.140, 0.480)), hand_l=np.array((0.390, -0.140, 0.480)), tail=lerp(TAIL0, TAIL_LIMP, 0.15))
    elif f == 9:                               # they beat down, it rises
        C.update(z=3.0, pitch=4.0, h_pitch=-6.0, stage=9, flap=-26.0, bend=14.0, sweep=14.0, tilt=8.0,
                 hand_r=np.array((-0.330, -0.220, 0.400)) + (0.0, 0.0, px_up(2.0)), hand_l=np.array((0.330, -0.120, 0.330)) + (0.0, 0.0, px_up(2.0)),
                 feet=((0.105, -0.020, -0.030, 12.0, 34.0), (-0.105, 0.000, -0.015, -12.0, 38.0)))
    else:                                      # 10 the fire catches, 11 full size and a grin, 12 and 13 settling
        k = f - 10
        fl_ = (4, 5, 6, 7)[k]
        z = (2.0, 1.0, 0.0, 0.0)[k]
        C.update(z=z, stage=f, sweep=W_SWEEP, tilt=W_TILT, flap=FLAP[fl_], bend=BEND[fl_], pitch=(4.0, 2.0, 6.0, 8.0)[k], h_pitch=(-4.0, -8.0, -7.0, -6.0)[k],
                 hand_r=HAND_R0 + (0.0, 0.0, px_up(z) + (0.02, 0.05, 0.02, 0.0)[k]), hand_l=HAND_L0 + (0.0, 0.0, px_up(z)),
                 flame=(0.45, 1.30, 1.10, 1.0)[k], glow=(0.30, 0.85, 0.70, 0.62)[k], grin=int(k == 1), sway=(0.030, 2 * math.pi * fl_ / FRAMES),
                 f_ph=2 * math.pi * fl_ / FRAMES)
    return C


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) if anim == "enter" else int(f) % FRAMES
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    lag = BOB[(f - 1) % FRAMES]
    if anim == "idle":
        # hovering: the wingbeat carries it up a pixel or two; the legs and the left arm hang a frame behind the body
        d = BOB[f] - lag
        C.update(z=BOB[f], flap=FLAP[f], bend=BEND[f], h_pitch=-0.75 * REST_PITCH + 2.0 * s,
                 feet=((FEET0[0][0], FEET0[0][1] + 0.014 * s, FEET0[0][2] - px_up(0.5 * d), FEET0[0][3], FEET0[0][4] + 6.0 * s),
                       (FEET0[1][0], FEET0[1][1] - 0.014 * s, FEET0[1][2] - px_up(0.5 * d), FEET0[1][3], FEET0[1][4] - 6.0 * s)),
                 hand_r=HAND_R0 + (0.0, 0.0, px_up(BOB[f])), hand_l=HAND_L0 + (0.0, 0.0, px_up(lag)),
                 sway=(0.040, ph), f_ph=ph, glow=0.62 + 0.10 * math.sin(2 * ph), embers=f)
    elif anim == "walk":
        # flying forward: tilted into it, the head held up to look ahead, the legs trailing, the tail streaming
        C.update(z=BOB[f], pitch=16.0, h_pitch=-12.0 + 2.0 * s, flap=FLAP[f] * 1.12 + 3.0, bend=BEND[f],
                 feet=((0.100, 0.105 + 0.014 * s, 0.040, 10.0, 56.0), (-0.100, 0.130 - 0.014 * s, 0.055, -10.0, 62.0)),
                 hand_r=HAND_R0 + (0.0, -0.010, px_up(BOB[f])), hand_l=np.array([0.280, 0.040, 0.330]) + (0.0, 0.0, px_up(lag)),
                 tail=TAIL_TRAIL, sway=(0.034, ph), f_ph=ph, f_lean=2.2, glow=0.62 + 0.10 * math.sin(2 * ph), embers=f)
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends in the still itself
            return channels("idle", 0, view_deg)
        k = ATT[f]
        C.update(z=k["z"], pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"], h_yaw=k["h_yaw"], h_pitch=k["h_pitch"],
                 hand_r=np.array(k["R"], dtype=float) + (0.0, 0.0, px_up(k["z"])), hand_l=np.array(k["L"], dtype=float) + (0.0, 0.0, px_up(k["z"])),
                 pole_r=k["pole"], flap=FLAP[f], bend=BEND[f], sway=(0.040, ph),
                 flame=k["flame"], glow=k["glow"], sparks=k.get("sparks", 0), f_ph=ph)
    elif anim == "enter":
        return enter_channels(f)
    elif anim == "death":
        # struck: it jolts back and the flame gutters (1); the wings go slack above it and it tips forward out of the air
        # (2, 3); it hits the ground on its face (4); the wings come down over it (5); it lies still (6, 7)
        if f == 0:
            return channels("idle", 0, view_deg)
        i = f
        fall = [0, 0.0, 0.26, 0.66, 1.0, 1.0, 1.0, 1.0][i]
        lie = ease(fall)
        free = [0, 0.3, 0.7, 1, 1, 1, 1, 1][i]
        C.update(fall=fall, hover=[1, 1.16, 0.70, 0.22, 0.0, 0.0, 0.0, 0.0][i], turn=TURN[view_deg],
                 slide=SLIDE.get(view_deg, 0.0), backs=BACKS.get(view_deg, 0.0),
                 pitch=[0, -12, 2, 6, 0, 0, 0, 0][i], roll=[0, 4, -5, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -16, -4, 8, 6, 0, 0, 0][i], h_roll=9.0 * lie,
                 flap=[FLAP[0], 40, 52, 46, 34, 16, 8, 8][i], bend=[BEND[0], 16, -6, -20, -26, -8, 6, 6][i],
                 sweep=[W_SWEEP, W_SWEEP, W_SWEEP, 30, 20, -14, -34, -34][i], tilt=[W_TILT, W_TILT, W_TILT, 8, 4, 0, 0, 0][i],
                 hand_r=lerp(HAND_R0, (-0.380, -0.240, 0.450), ease(free)), hand_l=lerp(HAND_L0, (0.380, -0.240, 0.420), ease(free)),
                 feet=((0.105 + 0.030 * lie, -0.030, 0.0, 12.0 + 22.0 * lie, 10.0 + 40.0 * lie),
                       (-0.105 - 0.030 * lie, -0.010, 0.018, -12.0 - 22.0 * lie, 16.0 + 40.0 * lie)),
                 tail=lerp(TAIL0, TAIL_LIMP, lie), sway=(0.030 * (1 - lie), ph),
                 flame=[1, 0.55, 0, 0, 0, 0, 0, 0][i], glow=[0.62, 0.3, 0, 0, 0, 0, 0, 0][i], f_ph=ph,
                 smoke=[0, 0, 1, 2, 3, 0, 0, 0][i], eyes=[1, 1, 1, 0, 0, 0, 0, 0][i], dead=[0, 0, 0, 1, 1, 1, 1, 1][i])
    return C


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg))
    Hf = T((C["b"][0], C["b"][1], HOVER * C["hover"] + px_up(C["z"])))
    B = Hf @ T(C_BELLY) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T(-C_BELLY)
    H = B @ T(NECK) @ R4(ypr(C["h_yaw"], C["h_pitch"], C["h_roll"]))
    M = {"B": B, "H": H}
    # ---- arms
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    hand = {"r": xform(Hf, C["hand_r"]), "l": xform(Hf, C["hand_l"])}
    if C.get("grip") is not None:      # the climb: both hands stay on the rim, wherever the body is
        hand = {"r": np.array(C["grip"]) * (-1, 1, 1), "l": np.array(C["grip"])}
    reached = {}
    for n_, pole in (("r", C["pole_r"]), ("l", C["pole_l"])):
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + HAND, B[:3, :3] @ np.array(pole, dtype=float))
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd)
        reached[n_] = Hd
    # ---- legs: they dangle
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = B @ T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(B, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, B[:3, :3] @ np.array((sgn * 0.3, -1.0, 0.1)))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = T(An - ank) @ Fm
    # ---- wings: the fingers close or open about the wrist (BEND), the whole wing beats about its root (FLAP)
    Wm = T(WROOT) @ R4(rot("z", C["sweep"]) @ rot("x", -C["tilt"]) @ rot("y", -C["flap"]))

    def beat(V):
        V = V.copy()
        a = math.radians(C["bend"]) * np.clip((V[:, 0] - W_WRIST[0] + 0.04) / 0.08, 0, 1)
        du, dw = V[:, 0] - W_WRIST[0], V[:, 2] - W_WRIST[1]
        V[:, 0] = W_WRIST[0] + du * np.cos(a) - dw * np.sin(a)
        V[:, 2] = W_WRIST[1] + du * np.sin(a) + dw * np.cos(a)
        return xform(Wm, V)

    wing_l, wing_r = beat(WING_VL), beat(WING_V)
    # ---- tail: it sways from the root out, the tip most and last
    pts = np.array(C["tail"], dtype=float).copy()
    amp, tph = C["sway"]
    tt = np.linspace(0, 1, len(pts))
    pts[:, 0] += amp * tt ** 1.5 * np.sin(tph - 1.6 * tt)
    pts[:, 2] += 0.4 * amp * tt ** 1.5 * np.cos(tph - 1.6 * tt)
    (tail_v, _), path = tail_geo(pts)
    tang = unitv(np.array(path[-1]) - np.array(path[-2]))
    M["barb"] = B @ T(path[-1]) @ R4(aim((0, 0, 1), (0, -1, 0), tang, (0, -1, 0)))

    fall = C["fall"]
    Fa = np.eye(4)
    if fall != 0:            # the whole body goes over on to its face, about a point under the front of its belly
        e = ease(min(fall, 1.0))
        piv = FALL_PIV + (0.0, 0.0, HOVER * C["hover"])
        Fa = R4(rot("z", C["turn"] * e)) @ T(piv) @ R4(rot("x", 90.0 * e)) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n == "wing_l":
            Vr = xform(B, wing_l)
        elif n == "wing_r":
            Vr = xform(B, wing_r * (-1, 1, 1))
        elif n == "tail":
            Vr = xform(B, np.array(tail_v))
        else:
            Vr = xform(M[p["m"]], p["V"])
        if fall != 0:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    Fw = ROOT @ Fa
    if fall != 0:            # a body lies where it fell: moved whole on to the ground row and the cell's middle
        e = ease(min(fall, 1.0))
        W[:, 1] += C["backs"] * e
        W[:, 0] += C["slide"] * e
        under = (W @ UPV) + SEAT_PX / S_PX           # < 0: this point would be drawn below the ground row (a wing tip, mid-fall)
        W[:, 2] -= np.minimum(under, 0.0) / math.cos(ELEV)
    shift = np.array([C["slide"], C["backs"], 0.0]) * (ease(min(fall, 1.0)) if fall != 0 else 0.0)

    def wpt(M_, p):
        q = xform(Fw @ M_, p)
        if fall != 0:
            q = q.copy()
            q[..., 2] = np.maximum(q[..., 2], 0.006)
        return q + shift

    def wdir(M_, d):
        return (Fw @ M_)[:3, :3] @ np.asarray(d, dtype=float)

    palm = wpt(np.eye(4), reached["r"] + B[:3, :3] @ PALM_OFF)
    eyes = [(wpt(H, p_), wdir(H, n_)) for p_, n_ in (head_pt(-EYE_AZ, EYE_Z), head_pt(EYE_AZ, EYE_Z))]       # right, left
    mouth = [(wpt(H, p_), wdir(H, n_), k_) for (p_, n_), k_ in
             [(head_pt(a_, MOUTH_Z + 0.010 * (abs(a_) / MOUTH_AZ) ** 2), 0) for a_ in np.linspace(-MOUTH_AZ, MOUTH_AZ, 25)]
             + [(head_pt(sg * (MOUTH_AZ + 9.0), MOUTH_Z + 0.030), 1) for sg in (-1, 1)]]
    tips = [wpt(B, wing_l[WING_TIP_I]), wpt(B, wing_r[WING_TIP_I] * (-1, 1, 1))]                              # left, right
    return dict(view=view_deg, anim=anim, head_c=wpt(H, HEAD_C), W=W, C=C, palm=palm, eyes=eyes, mouth=mouth, nose=wpt(H, head_pt(0.0, EYE_Z - 0.03)[0]),
                tips=tips, belly=wpt(B, C_BELLY), hand_l=wpt(np.eye(4), reached["l"]), hand_r=wpt(np.eye(4), reached["r"]),
                fwd=ROOT[:3, :3] @ np.array([0.0, -1.0, 0.0]), right=ROOT[:3, :3] @ np.array([-1.0, 0.0, 0.0]),
                tail_tip=wpt(B, np.array(path[-1])), head_top=wpt(H, HEAD_C + (0, 0, HEAD_R[2])))


EYE_AZ, EYE_Z, MOUTH_AZ, MOUTH_Z = 19.0, 0.165, 20.0, 0.040


# ---- the fit: in the se still the horn tips land on the top row and the soles on the bottom row of a
# figure HEIGHT_PX rows tall (the outline takes a row each way); the soles' outline hangs HOVER_PX rows
# above the ground row. The origin row never moves: it is the ground beneath the imp.
def _fit():
    global S_PX, PXZ, HOVER, EYE_AZ, MOUTH_AZ
    HOVER = 0.0
    W = pose("idle", 0, 45)["W"]
    top, bot = float((W[FIGV] @ UPV).max()), float((W[FEETV] @ UPV).min())
    S_PX = float(arg("--scale", 25.118365245130892))     # the approved Void Imp's scale, exactly (its horns were shorter: do not re-fit)
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    HOVER = (HOVER_PX / S_PX - bot) / math.cos(ELEV)
    kz = math.sqrt(1.0 - ((EYE_Z - HEAD_C[2]) / HEAD_R[2]) ** 2)
    EYE_AZ = math.degrees(math.asin(min(float(arg("--eye-px", 2.0)) / (S_PX * HEAD_R[0] * kz), 0.9)))   # seen from in front: 2 px either side of the middle
    km = math.sqrt(1.0 - ((MOUTH_Z - HEAD_C[2]) / HEAD_R[2]) ** 2)
    MOUTH_AZ = math.degrees(math.asin(min(float(arg("--mouth-px", 1.9)) / (S_PX * HEAD_R[0] * km), 0.9)))


_fit()
for _d in TURN:              # seat each fallen body on the ground row and centre it in its cell
    SLIDE[_d] = BACKS[_d] = 0.0
    _W = pose("death", FRAMES - 1, _d)["W"]
    BACKS[_d] = -(float((_W @ UPV).min()) + SEAT_PX / S_PX) / math.sin(ELEV)
    SLIDE[_d] = -float(_W[:, 0].min() + _W[:, 0].max()) / 2
print(f"[imp] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}, "
      f"hover {HOVER:.3f} units = {HOVER * S_PX * math.cos(ELEV):.1f} px of height")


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



LINE_GAP = 0.045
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
    _gap(f"arm_{_s}u", f"arm_{_s}f", 9.0)
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 9.0)
    _gap("body", f"thigh_{_s}", 9.0)
    _gap("body", f"shin_{_s}", 0.060)
    _gap("body", f"foot_{_s}", 0.030)
    _gap("body", f"arm_{_s}u", 0.022)
    _gap("body", f"arm_{_s}f", 0.022)
    _gap("body", f"hand_{_s}", 0.022)        # a hand held against the belly must still read as a hand
    _gap("head", f"hand_{_s}", 0.022)
    _gap("head", f"arm_{_s}f", 0.022)
for _g in GROUPS[1:]:                         # the wings are black on maroon: they need no line against anything; nor do the horns or the barb
    for _w in ("wing_r", "wing_l", "horn", "barb"):
        if _g != _w:
            _gap(_g, _w, 9.0)
_gap("body", "head", 0.006)                   # the chin: the head always sits apart from the belly
_gap("body", "tail", 0.020)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--cast" in ARGV
G_HEAD = GROUPS.index("head")
G_WINGS = (GROUPS.index("wing_r"), GROUPS.index("wing_l"))
GLOW_R = float(arg("--glow-r", 0.22))
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5


def tongue(out, cx, by, size, ph, lean, h0=5.0, w0=2.1):
    """One flame on the pixel grid: a bulb at (cx, by) and a licking tip above it (the warlock's, smaller)."""
    if size <= 0:
        return
    Ht = size * (h0 + 0.7 * math.sin(ph) + 0.5 * math.sin(2 * ph + 1.0))
    W0 = size ** 0.7 * w0
    hgt = by - _YC
    t = np.clip(hgt / Ht, 0, 1)
    wdt = W0 * (1 - t) ** 0.80 * (1 + 0.22 * np.sin(t * 5.0 + ph))
    wdt = np.where(hgt < 0, np.sqrt(np.maximum(W0 ** 2 - (hgt * 1.5) ** 2, 0)), wdt)
    cen = cx + lean * t ** 1.6 + 0.9 * size * np.sin(t * 4.4 - ph) * t
    F = 1 - np.abs(_XC - cen) / np.maximum(wdt, 1e-6)
    ok = (hgt < Ht) & (wdt > 0.3)
    out[ok & (F > 0)] = np.maximum(out[ok & (F > 0)], 1)
    m = ok & (F > 0.46) & (t < 0.55) & (size > 1.2)
    out[m] = np.maximum(out[m], 2)
    m = (np.abs(_XC - cx) < 1.2 * max(size, 1.0) ** 0.8) & (hgt > -0.8) & (hgt < 1.9 * size ** 0.9) & (out > 0)      # a pale-hot heart
    out[m] = np.maximum(out[m], 3)


# idle sparks: (first frame, column offset, rise px a frame)
_EMBERS = ((0, -1, 2.4), (4, 1, 2.0))


def fire_layer(P):
    """The flame over the right hand, the sparks it leaves when it is thrown, the smoke when it dies.
    -> (flame, motes): int8 maps, 0 nothing, 1 outer, 2 mid, 3 core, 4 dying, 5 smoke."""
    C = P["C"]
    fl = np.zeros((CELL, CELL), dtype=np.int8)
    motes = np.zeros((CELL, CELL), dtype=np.int8)
    ax, ay = project(P["palm"])
    cx, by = float(round(ax)), float(round(ay))
    back = -float(P["fwd"][0])                       # which way is "behind it" on the screen

    def put(m, x, y, t):
        x, y = int(x), int(y)
        if 3 <= x < CELL - 3 and 3 <= y < GROUND_ROW:
            m[y, x] = max(m[y, x], t)

    if C["flame"] > 0:
        tongue(fl, cx, by, C["flame"], C["f_ph"], C["f_lean"] * back)
    if C["embers"] is not None and C["flame"] > 0.9:      # sparks climb off the flame, each for four frames
        for f0, ox, rise in _EMBERS:
            age = (int(C["embers"]) - f0) % FRAMES
            if age < 4:
                put(motes, cx + ox + round(1.2 * math.sin(age * 1.3 + f0)) + round(C["f_lean"] * back * 0.5 * age), by - 6 - round(rise * age), (1, 1, 4, 4)[age])
    if C["sparks"] == 1:         # the fire has just left the hand: what is left of it, flung off the fingers
        for dx, dy, t in ((-2, -2, 1), (2, -3, 1), (0, -4, 4), (1, -1, 2)):
            put(motes, cx + dx, by + dy, t)
    elif C["sparks"] == 2:
        for dx, dy, t in ((-3, -4, 4), (2, -5, 4)):
            put(motes, cx + dx, by + dy, t)
    if C["smoke"]:               # the flame is out: a wisp where it was
        k = C["smoke"]
        for dx, dy in (((0, -1), (1, -3)), ((1, -4), (0, -6)), ((0, -8),))[k - 1]:
            put(motes, cx + dx, by + dy - 2 * k, 5)
    return fl, motes


FACES = {}
CLAW_VIEWS = (0, 270, 315)          # the left hand's claws are drawn where the still shows that hand: s, w, sw


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    stage = C.get("stage", 99)
    if stage <= 4:                              # head, horns and claws only
        cov = np.where(np.isin(B["grp"], [G_HEAD, GROUPS.index("horn")]), cov, 0.0)
    elif stage <= 6:                            # legs and tail are still inside
        cov = np.where(np.isin(B["grp"], [GROUPS.index(g_) for g_ in ("tail", "barb", "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l")]), 0.0, cov)
    if C.get("sill"):                           # below the rim of the mouth there is nothing yet (the hands lie over the rim)
        low = (_YC > MOUTH_CY) & (((_XC - MOUTH_CX) / MOUTH_RX) ** 2 + ((_YC - MOUTH_CY) / MOUTH_RY) ** 2 > 1.0) & (_YC > 62)
        hands = np.isin(B["grp"], [GROUPS.index(g_) for g_ in ("hand_r", "hand_l", "arm_rf", "arm_lf")])
        cov = np.where(low & ~hands, 0.0, cov)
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

    # ---- tone: hard steps of N.L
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

    # ---- the flame lights the skin that faces it: two hard steps of ember light
    lit1 = np.zeros(solid.shape, dtype=bool)
    lit2 = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["palm"] + UPV * 0.05 - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / GLOW_R) ** 2)
        skin = solid & (r == RI["skin"])
        lit1, lit2 = skin & (e > 0.26) & (tone < 3), skin & (e > 0.52)      # (never darker than the light it falls on)
        img[lit1] = C_LIT[0]
        img[lit2] = C_LIT[1]

    hide_ = (["hand_l"] if P["view"] not in CLAW_VIEWS else []) + (["hand_r"] if P["anim"] != "enter" else [])      # (the right hand is lost in its fire)
    for h_ in hide_:
        img[solid & (r == RI["claw"]) & (B["grp"] == GROUPS.index(h_))] = REG_COL[RI["skin"], 1]
    if C["dead"]:            # its fire is out: the tail's ember tip goes dark with it
        img[solid & (r == RI["barb"])] = REG_COL[RI["barb"], 0]

    # ---- rim: the wings and horns keep a pale edge on the key's side (up, and left), so black holds a contour on a dark floor;
    # the back-light on the far side for whatever asks for it
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    open_l = ~shifted(solid, 0, 1, False)              # nothing to the left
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
    line &= (r == RI["skin"])
    img[line] = C_OUT

    # ---- the face: two slanted glowing eyes (three pixels each, the inner top one a dark brow) and a row of teeth,
    # placed from the head's own 3D points, so they turn with it and hide when it turns away
    def ok(ix, iy, kd):
        return 0 < ix < CELL - 1 and 0 < iy < CELL - 1 and solid[iy, ix] and g[iy, ix] == G_HEAD and r[iy, ix] == RI["skin"]

    face = []
    nose_x = float(project(P["nose"])[0])
    vis = [(project(p_), 6.0 - float(p_ @ VIEW)) for p_, n_ in P["eyes"] if float(n_ @ VIEW) > 0.10]
    row = int(math.floor(np.mean([q[0][1] for q in vis]))) if vis else None
    # the grin: a row of teeth three rows under the eyes' top row, a dark lip under it, a dark corner at either end
    for p_, n_, k_ in P["mouth"]:
        if float(n_ @ VIEW) < 0.16:
            continue
        x_, y_ = project(p_)
        ix, iy = int(math.floor(x_)), (row + 3 if row is not None else int(math.floor(y_)))
        if k_ == 0:
            face.append((ix, iy, 0.0, C_TEETH if C["eyes"] else C_OUT, 0))
            if C["eyes"]:
                face.append((ix, iy + 1, 0.0, C_OUT, 0))
        else:
            face.append((ix, iy, 0.0, C_OUT, 1))
    face.sort(key=lambda q: q[4])
    if vis:
        for (x_, _), kd in vis:
            c0 = int(round(x_)) - 1
            back_ = -1 if nose_x > x_ else 1          # away from the nose
            for sh_ in (0, back_, 2 * back_):          # an eye on the very rim of the head (a profile) sits a pixel or two in from it
                inner, outer = (c0 + 1 + sh_, c0 + sh_) if nose_x > x_ else (c0 + sh_, c0 + 1 + sh_)
                if ok(inner + (1 if nose_x > x_ else -1), row + 1, kd) and ok(inner, row, kd) and ok(outer, row, kd):
                    break
            if C["eyes"]:
                face += [(outer, row, kd, C_EYE, 2), (outer, row + 1, kd, C_EYE, 2), (inner, row + 1, kd, C_EYE, 2), (inner, row, kd, C_OUT, 2)]
            else:                # shut
                face += [(outer, row + 1, kd, C_OUT, 2), (inner, row + 1, kd, C_OUT, 2)]
    if C.get("grin"):        # the corners of the mouth go up: one more tooth at either end, a row higher
        tx = [q[0] for q in face if q[3] == C_TEETH]
        ty = [q[1] for q in face if q[3] == C_TEETH]
        face += [(x_, ty[0] + dy_, 0.0, c_, 3) for x_, dy_, c_ in ((min(tx) - 1, 0, C_TEETH), (max(tx) + 1, 0, C_TEETH), (min(tx) - 2, -1, C_TEETH),
                                                                   (max(tx) + 2, -1, C_TEETH), (min(tx) - 1, 1, C_OUT), (max(tx) + 1, 1, C_OUT))]
    eye_px = 0
    hx, hy = (int(math.floor(q)) for q in project(P["head_c"]))
    key_ = (P["view"], P["anim"])
    if P["anim"] in ("idle", "walk") and key_ in FACES:        # a hovering head hardly turns: its face is the first frame's, carried by the head
        for dx_, dy_, col in FACES[key_]:
            ix, iy = hx + dx_, hy + dy_
            if 0 < ix < CELL - 1 and 0 < iy < CELL - 1:
                solid[iy, ix] = True            # (an eye on the rim of the head keeps its place: the outline goes round it)
                img[iy, ix] = col
                eye_px += col == C_EYE
    else:
        drawn = {}
        for ix, iy, kd, col, k_ in face:
            if ok(ix, iy, kd):
                img[iy, ix] = col
                drawn[(ix - hx, iy - hy)] = col
        eye_px = sum(c_ == C_EYE for c_ in drawn.values())
        FACES[key_] = [(dx_, dy_, c_) for (dx_, dy_), c_ in drawn.items()]

    # ---- the grip: two sets of claws hooked over the rim, the same shape in every frame of the climb
    if C.get("grip") is not None and stage >= 2:
        for sg in (-1, 1):
            cx_ = 34 if sg < 0 else 45                     # the middle claw's column
            for dx_, dy_, col in ((-1, -2, 2), (0, -2, 3 if sg < 0 else 2), (1, -2, 2), (-1, -1, 1), (0, -1, 2), (1, -1, 1), (-1, 0, 9), (0, 0, 8), (1, 0, 9), (-1, 1, 9), (1, 1, 9)):
                img[67 + dy_, cx_ + dx_] = C_TEETH if col == 9 else C_OUT if col == 8 else REG_COL[RI["skin"], col]
                solid[67 + dy_, cx_ + dx_] = True

    # ---- the outline over everything; then the fire: its hard halo, the flame, the sparks
    fl, motes = fire_layer(P)
    kd = 6.0 - float(P["palm"] @ VIEW)
    fl = np.where(~solid | (kd < B["dep"] + 0.06), fl, 0)
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    halo = (fl == 0) & grow(fl > 0) & ~solid
    img[halo] = C_FX["halo"]
    img[(fl == 0) & grow(fl > 0) & solid & (kd < B["dep"] + 0.06) & (r != RI["horn"])] = REG_COL[RI["skin"], 0]     # blue fire on blue skin: a dark line round it
    fx_col = {1: C_FX["outer"], 2: C_FX["mid"], 3: C_FX["core"], 4: C_FX["halo"], 5: C_FX["smoke"]}
    for k, col in fx_col.items():
        img[fl == k] = col
        img[(motes == k) & ~solid & (fl == 0)] = col
    if C.get("dim"):         # still in the dark of the mouth: everything but the eyes sinks to its shadow colours
        lut = np.arange(len(PAL))
        for a_, b_ in DIM:
            lut[a_] = b_
        img = np.where(img >= 0, lut[np.maximum(img, 0)], -1)
    if stage <= 1:           # 0 only the eyes; 1 and the tips of the horns
        keep_ = img == C_EYE
        if stage == 1:
            hy_ = np.nonzero((B["grp"] == GROUPS.index("horn")).any(1) & solid.any(1))[0].min()
            keep_ |= solid & (r == RI["horn"]) & (_YY < hy_ + 5)
        img = np.where(keep_, img, -1)
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 5.0, motes[..., None] / 5.0,
                          halo[..., None] * 1.0, (lit1.astype(float) + lit2)[..., None] / 2.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, eye_px=eye_px, fl=fl), ref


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
cells, refs, figrows, feetrow, tips_y, palm_xy, handl_xy, belly_x, eye_n, flame_n, wing_px = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
_FIG_G = FIGURE_GROUPS
_FEET_G = np.array([g in ("foot_r", "foot_l") for g in GROUPS])
_WING_G = np.array([g in ("wing_r", "wing_l") for g in GROUPS])
for dname, deg in DIRS:
    # the origin row is the ground beneath it, the same in every view and every clip: nothing is re-seated
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            tips_y[(dname, anim, f)] = [float(project(t_)[1]) for t_ in P["tips"]]
            palm_xy[(dname, anim, f)] = (project(P["hand_r"]), float(P["hand_r"] @ VIEW))
            handl_xy[(dname, anim, f)] = (project(P["hand_l"]), float(P["hand_l"] @ VIEW))
            belly_x[(dname, anim, f)] = float(project(P["belly"])[0])
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                g_ = bufs[f][0]["grp"]
                figm = state["solid"] & _FIG_G[g_]
                rows_ = np.nonzero(figm.any(1))[0]
                figrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1) if len(rows_) else (-1, -1)
                # the feet's outline row, from the model (so that a tail or a belly in front of them does not hide the answer)
                feetrow[(dname, anim, f)] = int(math.floor(float(project(bufs[f][1]["W"][FEETV])[:, 1].max()) - 0.4)) + 1
                eye_n[(dname, anim, f)] = int(state["eye_px"])
                flame_n[(dname, anim, f)] = int((state["fl"] > 0).sum())
                wing_px[(dname, anim, f)] = int((state["solid"] & _WING_G[g_]).sum())
    print(f"[imp] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
if "--no-enter" not in ARGV and (not PARTIAL or "--enter" in ARGV):      # the way in, one view (s)
    ENTER = []
    st_ = None
    for f in range(ENTER_N - 1):
        P = pose("enter", f, 0)
        img, st_, _ = shade(cast(P["W"]), P, st_ if f in (1, 11, 12, 13) else None)
        ENTER.append(img)
    ENTER.append(cells[("s", "idle", 0)].copy())
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
# The attack and the death begin, and the attack ends, on the still: those frames ARE the idle's first
# frame, pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel).
raw_diff = {}
if not QUICK:
    for dname, _ in DIRS:
        for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
            if (dname, anim, f) in cells:
                raw_diff[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[imp] colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"[imp] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[imp] alpha values in the cells: {alphas}")
CURRENT = {"se": (30, 72), "ne": (28, 72), "nw": (28, 72), "sw": (30, 72)}     # the sprite the game has now: rows of the still (measured)
for d_, _ in DIRS:
    if (d_, "idle", 0) not in cells:
        continue
    t_, b_ = figrows[(d_, "idle", 0)]
    ys, xs = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    cu_ = CURRENT.get(d_)
    print(f"[imp] {d_:>2} still: horn tips to feet rows {t_}..{b_} = {b_ - t_ + 1} px; feet's outline on row {feetrow[(d_, 'idle', 0)]}, "
          f"{GROUND_ROW - feetrow[(d_, 'idle', 0)]} px above row {GROUND_ROW}; whole sprite rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}"
          + (f"; the current sprite: rows {cu_[0]}..{cu_[1]} = {cu_[1] - cu_[0] + 1} px, standing on row 72" if cu_ else ""))
# ---- hovering: the feet's outline row against the ground row, frame by frame; the wing tips' travel
for anim in ("idle", "walk", "attack"):
    for d_, _ in DIRS:
        if (d_, anim, 1) not in feetrow:
            continue
        hv = [GROUND_ROW - feetrow[(d_, anim, f)] for f in range(FRAMES)]
        ty = np.array([tips_y[(d_, anim, f)] for f in range(FRAMES)])
        print(f"[hover] {d_:>2} {anim:6s} feet above row {GROUND_ROW}, px: {' '.join(str(h) for h in hv)}; wing tips travel "
              f"left {ty[:, 0].max() - ty[:, 0].min():.1f} px, right {ty[:, 1].max() - ty[:, 1].min():.1f} px up and down; "
              f"wing px showing: {' '.join(str(wing_px[(d_, anim, f)]) for f in range(FRAMES))}")
# ---- handedness: the flame is over the RIGHT hand. The right hand is the one on the body's -X side; here is where
# each hand is drawn and how deep, so the side can be read off the picture too.
for d_, deg in DIRS:
    if (d_, "idle", 0) not in palm_xy:
        continue
    (rx, ry), rd = palm_xy[(d_, "idle", 0)]
    (lx, ly), ld = handl_xy[(d_, "idle", 0)]
    exp = -math.cos(math.radians(deg))          # the right hand's side of the picture in this view: < 0 left, > 0 right
    side = "LEFT" if rx < AX - 0.5 else "RIGHT" if rx > AX + 0.5 else "MIDDLE"
    want = "LEFT" if exp < -0.3 else "RIGHT" if exp > 0.3 else ("NEAR" if deg == 90 else "FAR")
    print(f"[hands] {d_:>2}: flame hand drawn at col {rx:.1f} row {ry:.1f} ({side} of centre; {'nearer' if rd > ld else 'farther'} than the other hand at col {lx:.1f}); "
          f"a RIGHT hand belongs on the picture's {want} side here; flame px in the still {flame_n[(d_, 'idle', 0)]}, eye px {eye_n[(d_, 'idle', 0)]}")
# ---- the throw: the body's centre, the hand, the flame, frame by frame
for d_, _ in DIRS:
    if (d_, "attack", 3) not in palm_xy:
        continue
    print(f"[throw] {d_:>2}: belly centre x - 40: " + " ".join(f"{belly_x[(d_, 'attack', f)] - AX:+.1f}" for f in range(FRAMES))
          + "; flame hand (col,row): " + " ".join(f"{palm_xy[(d_, 'attack', f)][0][0]:.0f},{palm_xy[(d_, 'attack', f)][0][1]:.0f}" for f in range(FRAMES))
          + "; flame px: " + " ".join(str(flame_n[(d_, 'attack', f)]) for f in range(FRAMES)))
# ---- no popping: does each clip start (and the attack end) on the still, pixel for pixel?
for dname, _ in DIRS:
    if QUICK or (dname, "idle", 0) not in cells:
        continue
    st = cells[(dname, "idle", 0)]
    bits = []
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
        if (dname, anim, f) in cells:
            bits.append(f"{anim} {f}: {int((cells[(dname, anim, f)] != st).sum())} (before it was made the still itself: {raw_diff.get((dname, anim, f), 0)})")
    if (dname, "death", FRAMES - 1) in cells:
        bits.append(f"death 6 vs 7: {int((cells[(dname, 'death', FRAMES - 2)] != cells[(dname, 'death', FRAMES - 1)]).sum())}")
    print(f"[pop] {dname:>2}: pixels that differ from the still -- " + ", ".join(bits))
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if m < worst.get(anim, (99, None))[0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    alive_low = ys.max() > GROUND_ROW - 2 and anim != "death"
    if m < 3 or ys.max() > GROUND_ROW or alive_low or (anim == "death" and f == FRAMES - 1 and ys.max() != GROUND_ROW):
        print(f"[imp] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"[imp] smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
for dname, _ in DIRS:
    for anim in ("death",):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[imp] {dname} {anim} margins  " + "  ".join(ms))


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
    for anim in ("idle", "walk"):      # the loop's seam against its other steps
        for d, _ in DIRS:
            if (d, anim, 0) in cells:
                st_ = [int((cells[(d, anim, a)] != cells[(d, anim, (a + 1) % FRAMES)]).sum()) for a in range(FRAMES)]
                print(f"[loop] {d:>2} {anim}: pixels changed per step 0>1 .. 7>0: {' '.join(str(x) for x in st_)}")

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
if "ENTER" in globals():
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_portal.png"), np.concatenate([to_rgba(im) for im in ENTER], 1))
    for f, im in enumerate(ENTER):
        ys, xs = np.nonzero(im >= 0)
        print(f"[enter] {f:2d}: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}, {len(ys)} px")
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: all eight frames, enlarged, on dark (the ground row and the centre line marked)
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            free_ = (c[GROUND_ROW + 1, :, :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 2 == 0)
            c[GROUND_ROW + 1, free_, :3] = (90, 90, 100)
            bgm = (c[:, int(AX), :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 4 == 0)
            c[bgm, int(AX), :3] = (70, 70, 80)             # the centre line, dotted, behind the figure
            fr.append(c[18:78, 6:74])
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), np.concatenate([big(c, 4) for c in fr], 1))

have = lambda d: (d, "idle", 0) in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]


def ground(b_, bg, gl):
    """One dotted ground line on a band of cells."""
    free_ = (b_[..., :3] == np.array(hex_rgb(bg), np.uint8)).all(-1)
    free_[:, 1::2] = False
    b_[gl, free_[gl], :3] = (90, 90, 100) if bg == BG_DARK else (140, 118, 82)
    return b_


if all(have(d) for d in COMPASS):
    # eight.png: every still, in compass order, on dark and on sand, one ground line each
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[22:78, 14:66] for d in COMPASS], 1)
        bands.append(big(ground(b_, bg, GROUND_ROW + 1 - 22), 4))
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    # ... and at the size the game shows them
    save_rgba(os.path.join(VIEWS, "eight_8x.png"), np.concatenate(
        [big(np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), BG_DARK)[30:74, 16:64] for d in ds_], 1), 8)
         for ds_ in (COMPASS[:4], COMPASS[4:])], 0))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[22:78, 14:66] for d in COMPASS], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se") and have("ne"):
    # compare.png: the sprite the game has now, then the new one, for se and ne; on dark and on sand
    cur = [load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")]
    new = [to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")]
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(c, bg)[20:78, 8:72] for c in (cur[0], new[0], cur[1], new[1])], 1)
        bands.append(big(ground(b_, bg, GROUND_ROW + 1 - 20), 4))
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "compare_1x.png"), np.concatenate(
        [np.concatenate([flat(c, bg)[20:78, 8:72] for c in (cur[0], new[0], cur[1], new[1])], 1) for bg in (BG_DARK, BG_SAND)], 0))
if "death" in done_anims and all(have(d) for d in COMPASS):
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "death", FRAMES - 1)]), bg)[40:78, 10:70] for d in COMPASS], 1)
        bands.append(big(ground(b_, bg, GROUND_ROW + 1 - 40), 4))
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.join(HERE, "gif.cjs")
    for what, cmd in (
            ("all.gif", ["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                         "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT]),
            ("attack.gif", ["node", gif_, os.path.join(OUT, "attack.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=4",
                            "--bg=" + BG_DARK, "--dirs=nw,n,ne,w,-,e,sw,s,se", "--anims=attack", "--grid=3", OUT])):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            print(f"[imp] {what}:", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(f"[imp] {what} failed:", ex)

print(f"[imp] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
