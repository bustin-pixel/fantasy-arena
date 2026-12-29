"""Engineer -- the roster's dwarf Fortifier, rebuilt as a real 3D figure and ray-cast to hard pixels.

Started as a copy of ../ogre/ogre.py (the pipeline: procedural parts -> posed per frame -> ray-cast at
KxK into 80x80 cells -> hard tone steps, overlap lines, one outline); the figure, his gun and his clips
are new. Nothing here reads or writes ../ogre.

WHO HE IS  a short, broad dwarf: a rounded brass miner's helmet with a lamp on the brow, dark goggles,
a big ginger beard braided to a brass bead, a grey-blue work tunic under brass pauldrons, leather
bracers, apron and boots, and a steam boiler strapped to his back (a brass tank with hoops, a valve
wheel and a gauge, a tool roll under it). He is as tall as his current sprite and much wider than he
is deep in the leg: a big head, long thick arms, almost no legs.

THE GUN  a short heavy blunderbuss: a wooden stock, a steel lock and barrel, a brass bell mouth. It is
a TWO-handed weapon: his RIGHT hand on the grip, his LEFT hand under the barrel, in all eight views
(eight real renders, never mirrored).
  The carry: held low across the body at the ready, the right fist in front of his right hip, the
  muzzle forward, down and to his left; he stands a little bladed, left shoulder forward. Set once in
  body space; only the camera turns.

THE CLIPS  8 frames each; frame 0 of every clip is the still.
  idle    breathing: chest and shoulders up a pixel, head and gun a frame late; the lamp glints
          (frames 1-3); a fidget on 4-6: the left hand shifts its grip and the muzzle lifts a hair.
  walk    a short heavy stomp, the gun carried across him, bouncing a frame behind his step.
  attack  1 the gun comes up. 2 shouldered and levelled along his facing line, cheek to the stock,
          leaning in. 3 FIRE: a small amber flash at the muzzle; the gun kicks back and up, the
          shoulders go back with it. 4 the top of the kick, embers. 5 he rocks forward again.
          6 lowers it. 7 the still. The feet never move; the pelvis stays on the centre line.
          No projectile is drawn (the game draws its own).
  walk_attack  THE WALKING SHOT: the game draws it in place of the attack while he fires ON THE MOVE, at the
          same frame index, and may swap the two at any frame. From the hips up it is the attack, frame for
          frame (the attack's own pixels, lowered by the walk's bob in whole pixels); under it the walk's
          legs take one whole cycle, with a shorter step that stays inside the footprint of his stance.
          See THE WALKING SHOT below.
  death   struck, the knees go, he topples forward and turns as he falls so that he lies ACROSS
          the picture, face down, the boiler on his back uppermost; the gun lies in front of him.
          Frames 6 and 7 are one picture; the corpse is frame 7.

RUN (from the game's root; about 20 s)
  blender -b --factory-startup -P tools/blender-sprites/engineer/engineer.py
    [-- --quick | --dirs se,ne | --anims attack | --no-gif | --blend | --out <folder>]
Writes engineer/out/engineer: the 48 game files, the 8 walk_attack strips and the review sheets compare.png, eight.png,
lineup.png, corpses.png, attack.gif, all.gif, walk_attack_compare.png, walk_attack.gif (and _views/
per-clip sheets). Nothing is copied into the game.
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
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", "engineer")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "engineer"
TAG = "[engineer]"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = int(arg("--top", 25)), 72   # the current engineer's helmet top and feet in the se still (outline rows)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
LEFT = (225, 270, 315)     # the views in which he faces the picture's left
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack", "attack2", "walk_attack2"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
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
# Every colour is named here; nothing else can reach a cell.
OUTLINE = "2b1307"       # the current engineer's own outline: the darkest shade of his browns
RAMPS = {  # shadow, base, light, highlight
    "brass":   ("7d5a36", "a37c4c", "c19651", "e7c590"),     # the roster's own gold (the knight's trim); shared with the turret
    "brassdk": ("5b3f26", "7d5a36", "a37c4c", "a37c4c"),     # hoops, bands, the lamp's housing
    "skin":    ("8a5a42", "b8825e", "e0b48c", "f0c097"),
    "beard":   ("69300a", "a05a2b", "cd8e5f", "cd8e5f"),     # ginger: the current sprite's own three
    "braid":   ("69300a", "69300a", "69300a", "69300a"),
    "tunic":   ("241f2e", "332c3f", "4a4f5c", "4a4f5c"),     # grey-blue work tunic
    "leather": ("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    "glove":   ("241f2e", "3a2718", "5d3b2e", "5d3b2e"),
    "apron":   ("5d3b2e", "8a5a42", "b8825e", "b8825e"),
    "trouser": ("3a2718", "5b3f26", "7d5a36", "7d5a36"),
    "belt":    ("17141f", "3a2718", "3a2718", "3a2718"),
    "sole":    ("17141f", "3a2718", "3a2718", "3a2718"),
    "goggle":  ("17141f", "241f2e", "241f2e", "241f2e"),
    "steel":   ("332c3f", "4a4f5c", "667080", "8d97a6"),
    "wood":    ("3a2718", "5b3f26", "7d5a36", "7d5a36"),
    "gunmetal": ("4a4f5c", "667080", "8d97a6", "b4bdc9"),   # the gun: a step lighter than his tunic, so it reads across it
    "boot":    ("2b1307", "3a2718", "5d3b2e", "5d3b2e"),
    "lamp":    ("ded4b4", "ded4b4", "ded4b4", "ded4b4"),     # the lens; its bright centre is stamped on (shade)
    "gauge":   ("ded4b4", "ded4b4", "ded4b4", "ded4b4"),
    "bore":    ("17141f", "17141f", "17141f", "17141f"),
}
FX = {"amber": "f59e0b", "core": "fff0c4", "smoke": "8d97a6", "smokelt": "b4bdc9"}    # the muzzle flash (the unit's accent), its white core, a wisp of smoke
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE = ci("8d97a6")                                              # the glint on each goggle lens

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("brass",   "brass",   1.3,  0.32, 0.82, 0.985, 2, True),
    ("brassdk", "brassdk", 1.3,  0.05, 0.60, 9.0, -1, False),
    ("skin",    "skin",    1.4, -0.45, 0.45, 0.950, -1, False),
    ("beard",   "beard",   1.1,  0.00, 0.86, 9.0, -1, False),
    ("braid",   "braid",   1.0,  0.00, 9.0, 9.0, -1, False),
    ("tunic",   "tunic",   1.0,  0.08, 0.68, 9.0, 2, True),
    ("leather", "leather", 1.0,  0.05, 0.64, 9.0, 2, True),
    ("glove",   "glove",   1.5, -0.05, 0.55, 9.0, -1, False),
    ("apron",   "apron",   1.0,  0.05, 0.70, 9.0, -1, True),
    ("trouser", "trouser", 1.0,  0.05, 0.66, 9.0, -1, True),
    ("belt",    "belt",    1.2, -0.20, 9.0, 9.0, -1, False),
    ("sole",    "sole",    1.0,  0.0, 9.0, 9.0, -1, False),
    ("goggle",  "goggle",  1.8,  0.30, 9.0, 9.0, -1, False),
    ("steel",   "steel",   1.4,  0.00, 0.50, 0.900, 2, False),
    ("wood",    "wood",    1.2,  0.00, 0.58, 9.0, -1, False),
    ("gunmetal", "gunmetal", 1.5, 0.00, 0.50, 0.900, -1, False),
    ("boot",    "boot",    1.0,  0.05, 0.62, 9.0, -1, True),
    ("lamp",    "lamp",    3.0, 0, 9, 9, -1, False),
    ("gauge",   "gauge",   2.0, 0, 9, 9, -1, False),
    ("bore",    "bore",    1.6, 0, 9, 9, -1, False),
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
FLAT = np.array([r[1] in ("lamp", "gauge", "bore") for r in REGIONS])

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
GROUPS = ["", "pelvis", "torso", "pauldron", "pack", "head", "helmet", "beard",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "gun"]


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


# --- proportions (true body space: +X his LEFT, -Y forward, Z up; he stands about 0.98 tall).
# A dwarf: a third of him is head and helmet, the trunk is a barrel, the legs are two short posts
# in big boots, the arms are long and thick.
Z_HIP, Z_WAIST = 0.255, 0.340
HUNCH = float(arg("--hunch", 4.0))        # degrees the torso leans forward at rest
NECK = np.array([0.0, -0.020, 0.650])     # the head's pivot, torso space
SHO = np.array([0.226, 0.000, 0.580])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.105, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = float(arg("--lift", 0.030))       # the pelvis (and all above it) stands this much higher than it is modelled: a little more leg
UA, FA, FIST = 0.180, 0.170, 0.045        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.118, 0.112                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.085])     # the ankle, in the foot's own frame

# ---- trunk: a barrel in a grey-blue tunic, belted low
TORSO = [(0.250, 0.182, 0.146, 0.0, 0.000), (0.300, 0.212, 0.164, 0.0, -0.006), (0.380, 0.228, 0.170, 0.0, -0.008),
         (0.470, 0.236, 0.168, 0.0, -0.006), (0.545, 0.232, 0.158, 0.0, 0.000), (0.605, 0.204, 0.142, 0.0, 0.004),
         (0.645, 0.120, 0.110, 0.0, 0.000), (0.675, 0.070, 0.068, 0.0, 0.000)]
part("torso", tube([s + (2.4,) for s in TORSO], seg=32), "tunic", group="torso", m="B")
for _s, _n in ((1, "l"), (-1, "r")):       # brass pauldrons
    part(f"pauldron_{_n}", superellipsoid(0.160, 0.186, 0.094, 0.9, 0.9, U=14, V=8, c=(_s * 0.224, 0.000, 0.606)),
         "brass", group="pauldron", m="B", caster=False)
part("hips", superellipsoid(0.400, 0.330, 0.170, c=(0.0, 0.005, 0.250)), "trouser", group="pelvis", m="P")
part("apron", superellipsoid(0.200, 0.070, 0.180, 0.5, 0.6, U=14, V=8, c=(0.0, -0.176, 0.215)), "apron", group="pelvis", m="P", caster=False)

# ---- the boiler on his back: a brass tank with two hoops, a valve wheel on top, a gauge; a tool roll under it
TANK_C = (-0.095, 0.240)                    # behind his RIGHT shoulder, as in the current sprite
part("tank", tube([(0.345, 0.050, 0.050) + TANK_C, (0.365, 0.088, 0.088) + TANK_C, (0.600, 0.088, 0.088) + TANK_C,
                   (0.640, 0.072, 0.072) + TANK_C, (0.668, 0.036, 0.036) + TANK_C], seg=18, sub=2), "brass", group="pack", m="B")
part("valve", tube([(0.660, 0.026, 0.026) + TANK_C, (0.705, 0.026, 0.026) + TANK_C, (0.712, 0.052, 0.052) + TANK_C,
                    (0.732, 0.052, 0.052) + TANK_C], seg=10, sub=1), "brassdk", group="pack", m="B", caster=False)
part("roll", sweep([(-0.165, 0.228, 0.330), (0.0, 0.236, 0.326), (0.165, 0.228, 0.330)], 0.062, seg=10), "leather", group="pack", m="B",
     caster=False)

# ---- the head (origin = the neck pivot): helmet, lamp, goggles, a big nose, a bigger beard
HS = float(arg("--hs", 1.0))


def hpart(name, geo, front, group="head", **kw):
    return part(name, moved(geo, M=np.eye(3) * HS), front, group=group, m="H", **kw)


hpart("face", superellipsoid(0.236, 0.236, 0.215, 0.9, 0.9, c=(0.0, -0.020, 0.095)), "skin")
hpart("nose", superellipsoid(0.080, 0.080, 0.070, U=10, V=6, c=(0.0, -0.152, 0.052)), "skin", caster=False)
hpart("goggles", superellipsoid(0.236, 0.084, 0.098, 0.35, 0.5, U=16, V=8, c=(0.0, -0.114, 0.114)), "goggle", caster=False)
hpart("hairback", superellipsoid(0.246, 0.200, 0.180, c=(0.0, 0.050, 0.060)), "beard", group="beard", caster=False)
HELM_Y = -0.016
hpart("helmet", tube([(0.176, 0.140, 0.146, 0.0, HELM_Y), (0.212, 0.140, 0.146, 0.0, HELM_Y), (0.250, 0.127, 0.133, 0.0, HELM_Y),
                      (0.282, 0.099, 0.103, 0.0, HELM_Y), (0.304, 0.058, 0.060, 0.0, HELM_Y), (0.314, 0.015, 0.015, 0.0, HELM_Y)],
                     seg=20), "brass", group="helmet")
hpart("brim", tube([(0.172, 0.166, 0.166, 0.0, HELM_Y - 0.004), (0.186, 0.174, 0.174, 0.0, HELM_Y - 0.004),
                    (0.198, 0.142, 0.150, 0.0, HELM_Y - 0.004)], seg=20, sub=1), "brass", group="helmet")
hpart("lamp", superellipsoid(0.104, 0.070, 0.104, 0.6, 0.6, U=10, V=6, c=(0.0, -0.160, 0.246)), "steel", group="helmet", caster=False)
hpart("lens", superellipsoid(0.070, 0.030, 0.070, 0.8, 0.8, U=10, V=6, c=(0.0, -0.196, 0.246)), "lamp", group="helmet", caster=False)
LAMP_PT = np.array([0.0, -0.208, 0.246]) * HS
hpart("beard_main", superellipsoid(0.320, 0.200, 0.270, c=(0.0, -0.085, -0.020)), "beard", group="beard")
hpart("beard_low", superellipsoid(0.240, 0.130, 0.220, c=(0.0, -0.150, -0.110)), "beard", group="beard", caster=False)
hpart("beard_tip", superellipsoid(0.100, 0.080, 0.120, c=(0.0, -0.172, -0.235)), "beard", group="beard", caster=False)
hpart("bead", superellipsoid(0.100, 0.092, 0.038, 0.8, 0.8, U=10, V=6, c=(0.0, -0.172, -0.205)), "brass", group="beard", caster=False)
for _s, _n in ((1, "l"), (-1, "r")):
    hpart(f"stache_{_n}", superellipsoid(0.128, 0.070, 0.062, U=10, V=6, c=(_s * 0.058, -0.152, 0.026)), "beard", group="beard", caster=False)
EYE_L, EYE_R = np.array([0.056, -0.156, 0.116]) * HS, np.array([-0.056, -0.156, 0.116]) * HS

# ---- arms (built hanging down -Z from the joint): tunic sleeves, leather bracers, gloved fists
_ua = tube([(0.040, 0.046, 0.046), (0.0, 0.076, 0.078), (-0.090, 0.072, 0.074), (-UA, 0.062, 0.064)], seg=14)
_fa = tube([(0.020, 0.056, 0.058), (-0.050, 0.064, 0.066), (-0.125, 0.058, 0.060), (-FA, 0.050, 0.052)], seg=14)
_fist = superellipsoid(0.112, 0.122, 0.112, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "tunic", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "leather", group=f"arm_{_n}f", caster=False)
    part(f"fist_{_n}", _fist, "glove", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: two short posts; big boots
_th = tube([(0.025, 0.070, 0.072), (0.0, 0.092, 0.096), (-0.055, 0.088, 0.092), (-TH, 0.078, 0.082)], seg=14)
_sh = tube([(0.020, 0.072, 0.076), (-0.030, 0.084, 0.088), (-SH, 0.076, 0.080)], seg=14)
_foot = superellipsoid(0.166, 0.252, 0.112, 0.75, 0.85, U=12, V=6, c=(0.0, -0.038, 0.056))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "trouser", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "boot", group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _foot, "boot", group=f"foot_{_n}", caster=False)

# ---- the gun (origin = the right fist on the grip, +Z towards the muzzle, the model's -Y is the gun's TOP):
# a short heavy blunderbuss. The barrel's axis runs GUN_AX above the fists.
GUN_BUTT, GUN_TOP, GUN_AX = float(arg("--butt", -0.150)), float(arg("--muzzle", 0.385)), -0.018
part("stock", tube([(GUN_BUTT, 0.032, 0.058, 0.0, 0.026), (GUN_BUTT + 0.050, 0.032, 0.050, 0.0, 0.018), (-0.020, 0.030, 0.038, 0.0, 0.002)],
                   seg=10, sub=2), "wood", group="gun", caster=False, m="gun")
part("lock", superellipsoid(0.086, 0.104, 0.150, 0.45, 0.45, U=10, V=6, c=(0.0, -0.010, 0.040)), "gunmetal", group="gun", caster=False, m="gun")
part("barrel", tube([(0.090, 0.043, 0.043, 0.0, GUN_AX), (GUN_TOP - 0.080, 0.043, 0.043, 0.0, GUN_AX), (GUN_TOP - 0.042, 0.052, 0.052, 0.0, GUN_AX),
                     (GUN_TOP, 0.074, 0.074, 0.0, GUN_AX)], seg=12, sub=2), "gunmetal", group="gun", caster=False, m="gun")
part("bore", superellipsoid(0.114, 0.114, 0.012, U=10, V=4, c=(0.0, GUN_AX, GUN_TOP + 0.001)), "bore", group="gun", caster=False, m="gun")
MUZZLE = np.array([0.0, GUN_AX, GUN_TOP])
PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("helmet",)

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
BODYV = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] != "gun") for p in PARTS])    # every vertex but the gun's
TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_ARR[pidx]
    tor = names == "torso"
    # the belt, low on the barrel of him, and its brass buckle
    belt = tor & (z > 0.290) & (z < 0.334)
    reg[belt] = RI["belt"]
    reg[belt & (np.abs(x) < 0.034) & (y < 0)] = RI["brass"]
    # the boiler's straps, over both shoulders
    reg[tor & (z >= 0.334) & (np.abs(np.abs(x) - 0.118) < 0.021)] = RI["leather"]
    # the helmet: a darker band round its base
    reg[(names == "helmet") & (z < 0.200 * HS)] = RI["brassdk"]
    # the tank: two hoops, and a gauge on its back
    tank = names == "tank"
    reg[tank & ((np.abs(z - 0.415) < 0.013) | (np.abs(z - 0.560) < 0.013))] = RI["brassdk"]
    reg[tank & (y > TANK_C[1] + 0.060) & (np.abs(x - TANK_C[0]) < 0.036) & (np.abs(z - 0.488) < 0.034)] = RI["gauge"]
    # the beard: the lower half is braided (dark chevrons), down to the brass bead
    low = (names == "beard_low") | (names == "beard_tip")
    reg[low & (np.mod((z + 0.3) / (0.080 * HS) + np.abs(x) * 6.0, 1.0) < 0.24)] = RI["braid"]
    # boots: a dark sole
    for n_ in ("l", "r"):
        reg[(names == f"foot_{n_}") & (z < 0.022)] = RI["sole"]
    # the gun: a brass band behind the barrel and a brass bell mouth
    brl = names == "barrel"
    reg[brl & ((z < 0.122) | (z > GUN_TOP - 0.030))] = RI["brass"]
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


# The pose channels are written for the gun hand on +X and then mirrored whole (GRIP is -1 in every
# view: his RIGHT hand is on the grip, always), so in channels() "+X" is his RIGHT.
GRIP = {0: -1, 45: -1, 90: -1, 135: -1, 180: -1, 225: -1, 270: -1, 315: -1}
# death: +1 falls on his face (the boiler on his back ends up on top, where it can be seen and does not prop him up)
FALL = {d: 1 for d in GRIP}
# ... and as he goes over he turns (degrees about the vertical, at most a quarter turn) so that he comes to
# lie ACROSS the picture, never end-on to the camera.
TURN = {0: 90.0, 45: 45.0, 90: 0.0, 135: -45.0, 180: 90.0, 225: 45.0, 270: 0.0, 315: -45.0}
HEAD_SIDE = {0: 1.0, 45: 1.0, 90: 1.0, 135: 1.0, 180: -1.0, 225: -1.0, 270: -1.0, 315: -1.0}   # where his head ends up: +1 picture-right
SLIDE = {}                   # world x that centres the fallen body in the cell: measured, once the model can be posed
BACK = 0.20                  # the body comes to rest this far behind the ground row: the gun lies in front of it
# the head turns a little into the picture (towards the camera)
HEAD_YAW = {0: 0.0, 45: -10.0, 90: -8.0, 135: -5.0, 180: 0.0, 225: 5.0, 270: 8.0, 315: 10.0}
HEAD_UP = 1.0                                       # the head's own tilt against the hunch (degrees, + = chin down)
HEAD_FOLLOW = 0.85                                  # how much of the torso's turn the head undoes (he looks where he faces)
# ---- THE CARRY. One 3D pose, set once in body space, the same in every view; only the camera turns.
#   G  the right fist (on the grip)      A  the gun's direction (butt -> muzzle)
#   S2 the left fist closes this far along the gun from the right (towards the muzzle)
G0 = np.array([float(v) for v in arg("--G", "0.110,-0.175,0.415").split(",")])
A0 = np.array([float(v) for v in arg("--A", "-0.62,-0.58,-0.46").split(",")]); A0 /= np.linalg.norm(A0)
S2 = float(arg("--s2", 0.205))
OFF0 = np.array([-0.300, -0.060, 0.280])             # where the left fist hangs when it is off the gun (pelvis space)
BASE_YAW = float(arg("--yaw", 24.0))                 # (mirrored: he stands bladed, turned to his own right, the left shoulder forward)
# x, y, z, toe-out, pitch (gun side, other side): after the mirror the LEFT foot stands forward
FEET0 = ((0.132, 0.042, 0.0, 24.0, 0.0), (-0.132, -0.046, 0.0, -18.0, 0.0))
FREE_R, FREE_L = np.array([-0.300, -0.060, 0.300]), np.array([0.300, -0.060, 0.300])
E_REF = np.array([0.0, 0.0, 1.0])                    # the gun's top faces up, as near as its direction allows
POLE_R, POLE_L = (0.75, 0.50, -0.55), (1.0, 0.20, -0.45)   # where the elbows point: (out, back, up)


def gun_E(A):
    A_ = unitv(A)
    e = E_REF - A_ * float(E_REF @ A_)
    if np.linalg.norm(e) < 0.2:
        e = np.array([0.0, 1.0, 0.0]) - A_ * float(A_[1])
    return unitv(e)


# (arm) seen from behind on his right the gun hand comes round to his side, so that the forearm shows
CARRY_G = {135: np.array([float(v) for v in arg("--ne-g", "0.250,-0.050,0.390").split(",")])}
CARRY_A = {135: unitv([float(v) for v in arg("--ne-a", "-0.15,-0.90,-0.40").split(",")])}
NE_FAR = tuple(float(v) for v in arg("--ne-far", "0.80,0.55,0.10").split(","))      # from the left fist towards his left elbow (torso space)
NE_S2 = float(arg("--ne-s2", 0.185))
HIP_UP = float(arg("--hip-up", 0.03))
CARRY_P = {135: tuple(float(v) for v in arg("--ne-pole", "0.35,1.0,-0.4").split(","))}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=BASE_YAW, pitch=0.0, roll=0.0,                 # torso, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head, on top of the torso
        G=G0.copy(), A=A0.copy(), E=None, main=1,                    # gun: grip, direction, top side
        off=1.0, off_at=OFF0.copy(), s2=S2,                          # the left hand: 1 on the gun, 0 hangs at off_at
        feet=FEET0, pole=POLE_R, pole_l=POLE_L,
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, slide=0.0, ride=0.0, yaw0=BASE_YAW, drop_side=1.0, turn=0.0,
        flash=0, glint=0)


# ---- the walk: a short heavy stomp. Its first frame IS the still: the left foot has just come down in
# front (where the still has it), the right is planted behind and about to lift; every other channel is
# written so that it is zero on frame 0.
DUTY = 0.625
STRIDE = (FEET0[0][1] - FEET0[1][1]) / 0.8          # so that the planted feet of frame 0 are the still's
WALK_Y0 = FEET0[1][1] + STRIDE / 2
W_BOB = [0, 1, 2, 0, 0, 1, 2, 0]                     # px: up over each step, and down on to it
STEP_UP = 0.065


def foot_path(p, x, toe):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and stamped down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), STEP_UP * math.sin(math.pi * t) ** 0.8, toe, 14.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the shot, frame by frame (channel space: the gun hand on +X; the whole is then mirrored).
# The gun is levelled along his facing line, AIM_X to his right of the centre line (the stock against the
# right of his chest, his cheek on it), and never leaves that line while it fires: the kick is back along
# it and up. The feet never move. bz px.
AIM_X, AIM_Z = float(arg("--aimx", 0.055)), float(arg("--aimz", 0.612))


def _lvl(up):
    """The gun's direction when it points along his facing line, the muzzle `up` degrees above level."""
    return (0.0, -math.cos(math.radians(up)), math.sin(math.radians(up)))


ATT = [
    None,
    # 1 the gun comes up: half way from the carry to the shoulder, the muzzle swinging forward
    dict(bz=0, pitch=1, yaw=24, h_pitch=2, h_roll=2, G=(0.082, -0.205, 0.540), A=(-0.34, -0.90, -0.16), s2=S2),
    # 2 shouldered and levelled: he leans into it, cheek to the stock
    dict(bz=-1, pitch=5, yaw=34, h_pitch=3, h_roll=7, G=(AIM_X, -0.215, AIM_Z), A=_lvl(0.0), s2=S2 - 0.01),
    # 3 FIRE: the gun kicks straight back and the muzzle jumps; the shoulders go back with it
    dict(bz=0, pitch=-2, yaw=37, h_pitch=-3, h_roll=5, G=(AIM_X, -0.170, AIM_Z + 0.012), A=_lvl(9.0), s2=S2 - 0.01, flash=1),
    # 4 the top of the kick: he rocks back on his heels, the muzzle at its highest
    dict(bz=0, pitch=-6, yaw=38, h_pitch=-6, h_roll=4, G=(AIM_X, -0.160, AIM_Z + 0.024), A=_lvl(15.0), s2=S2 - 0.01, flash=2),
    # 5 he rocks forward again and the gun comes level
    dict(bz=-1, pitch=2, yaw=32, h_pitch=3, h_roll=4, G=(AIM_X + 0.005, -0.200, AIM_Z - 0.010), A=_lvl(3.0), s2=S2),
    # 6 lowers it towards the carry
    dict(bz=0, pitch=0, yaw=22, h_pitch=0, h_roll=1, G=(0.084, -0.202, 0.520), A=(-0.42, -0.84, -0.24), s2=S2),
    None,     # 7 = the carry, exactly
]
POLE_AIM = (1.0, 0.25, -0.45)                        # the firing arm's elbow stands out to his right


# ---- THE SECOND ATTACK (attack2): FROM THE HIP (channel space, as the first one). The gun never goes near his eye:
# he turns from the waist and drags it round to his right hip (1), sinks and coils there, the barrel level across
# him (2), swings it forward and fires from the hip (3); the kick throws the muzzle up and rocks him back on to his
# heels (4); he comes forward again (5), and it drops back to the carry (6). The feet never move.
ATT2 = [
    None,
    dict(bz=-1, pitch=3, yaw=35, h_pitch=1, h_roll=1, G=(0.150, -0.180, 0.415), A=(-0.64, -0.74, -0.14), s2=0.185),
    dict(bz=-2, pitch=9, yaw=48, h_pitch=-3, h_roll=2, G=(0.175, -0.165, 0.405), A=(-0.60, -0.80, 0.00), s2=0.175),
    dict(bz=0, pitch=-3, yaw=27, h_pitch=-2, h_roll=2, G=(0.125, -0.185, 0.425), A=(-0.20, -0.97, 0.10), s2=0.175, flash=3),
    dict(bz=0, pitch=-11, yaw=21, h_pitch=-8, h_roll=0, G=(0.130, -0.150, 0.450), A=(-0.12, -0.90, 0.42), s2=0.175, flash=4),
    dict(bz=0, pitch=-5, yaw=22, h_pitch=-3, h_roll=0, G=(0.125, -0.170, 0.435), A=(-0.26, -0.93, 0.18), s2=0.185, flash=5),
    dict(bz=0, pitch=1, yaw=23, h_pitch=0, h_roll=0, G=(0.115, -0.176, 0.420), A=(-0.50, -0.80, -0.24), s2=0.195, flash=6),
    None,     # 7 = the carry, exactly
]
# (arm) seen from behind on his right the shot from the hip stays at his right side all the way: grip, direction
ATT2_NE = {1: dict(G=(0.250, -0.020, 0.385), A=(-0.02, -0.94, 0.02), s2=0.185),
           2: dict(G=(0.250, 0.010, 0.375), A=(0.00, -0.94, 0.12), s2=0.175),
           3: dict(G=(0.245, -0.070, 0.400), A=(-0.12, -0.97, 0.10), s2=0.175),
           4: dict(G=(0.245, -0.030, 0.425), A=(-0.08, -0.90, 0.42), s2=0.175),
           5: dict(G=(0.245, -0.045, 0.410), A=(-0.06, -0.93, 0.18), s2=0.185),
           6: dict(G=(0.250, -0.050, 0.395), A=(0.02, -0.94, 0.00), s2=0.195)}
POLE_HIP = (0.90, 0.55, -0.20)                       # the elbow of the firing arm stands out behind him
# the smoke of that shot, frame by frame: it stays where the gun went off and climbs and thins, whatever he does.
# (px along the barrel, px up, px to the side, radius)
SMOKE2 = {4: ((3.0, 1.0, 0.5, 3.0), (6.0, 2.0, -1.5, 2.4), (4.5, 3.5, 1.5, 2.2)),
          5: ((3.5, 6.0, 0.5, 2.5), (6.0, 8.0, -1.5, 1.9), (4.5, 10.5, 1.5, 1.4)),
          6: ((4.0, 12.0, 0.5, 1.0), (6.0, 14.0, -1.5, 0.6), (3.5, 15.5, 1.5, 0.3))}


# ---- THE WALKING SHOT (walk_attack). The game draws this strip in place of the attack while he fires and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the hips up it IS the attack, frame for
# frame -- the same channels, the same gun, flash and embers -- and under it the walk's legs take one whole cycle (the
# left foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the feet, and the row nothing may fall below); the finished picture is then
#     moved down by the bob. So the rays meet the upper body exactly as they do in the attack, and it comes out as
#     the attack's own pixels, lower on the frames the walk dips.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but shorter: it stays inside the footprint of his firing stance, about its middle. Nothing is reseated: the
#     figure stands where the attack stands, and the pelvis stays on the centre line.
#   * The pelvis keeps the attack's (no hip swing, no sway): the torso stands on it, and the torso must not move.
WA_BOB = [int(v) for v in arg("--wa-bob", "0,1,1,0,0,1,1,0").split(",")]   # px: the walk's stomp, quieter (the walk's own is 0 1 2 0 0 1 2 0)
WA_TOP = max(WA_BOB)
WA_STRIDE = min(STRIDE, abs(FEET0[0][1] - FEET0[1][1])) * float(arg("--wa-step", 1.0))   # the stance's own length, heel line to heel line
WA_Y = 0.5 * (FEET0[0][1] + FEET0[1][1])
WA_LIFT = float(arg("--wa-lift", STEP_UP))


def wa_foot(p, x, toe, up):
    """foot_path with the walking shot's own stride, about the stance's middle, on a ground `up` px higher."""
    p = p % 1.0
    z0 = px_up(up)
    if p <= DUTY + 1e-9:
        return (x, WA_Y - WA_STRIDE / 2 + WA_STRIDE * p / DUTY, z0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WA_Y + WA_STRIDE / 2 - WA_STRIDE * ease(t), z0 + WA_LIFT * math.sin(math.pi * t) ** 0.8, toe,
            14.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


def walk_under(C, f):
    """An attack frame's channels -> the same with the walk's legs under them (channel space: before the mirror)."""
    i = int(f) % FRAMES
    up = WA_TOP - WA_BOB[i]                            # px the body is down on this frame = px the ground is raised as it is cast
    C = dict(C)
    C.update(ground=up,
             feet=(wa_foot(i / FRAMES + 0.5, FEET0[0][0], FEET0[0][3], up),     # the gun-side (right) foot lands on 4
                   wa_foot(i / FRAMES, FEET0[1][0], FEET0[1][3], up)))          # the left foot lands on 0
    return C


def channels(anim, f, view_deg):
    if anim == "walk_attack":      # the attack, flash and all, with the walk's legs laid under it (THE WALKING SHOT)
        return walk_under(channels("attack", f, view_deg), f)
    if anim == "walk_attack2":
        return walk_under(channels("attack2", f, view_deg), f)
    C = base_pose()
    f = int(f) % FRAMES
    g0, a0 = CARRY_G.get(view_deg, G0), CARRY_A.get(view_deg, A0)
    C.update(G=g0.copy(), A=a0.copy(), pole=CARRY_P.get(view_deg, POLE_R))
    if view_deg == 135 and arg("--ne-off", "1") and anim in ("idle", "walk", "death"):
        C.update(far=NE_FAR, s2=NE_S2, off=float(arg("--ne-off", "1")), off_at=np.array([float(v) for v in arg("--ne-offat", "-0.160,-0.220,0.380").split(",")]))
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # breathing: the chest and shoulders rise a pixel; the head and the gun follow a frame late. The lamp
        # glints as his head comes up. Then a fidget: the left hand shifts its grip, the muzzle lifts a hair.
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        late = [0, 0, 0, 1, 1, 1, 1, 0][f]
        fid = [0, 0, 0, 0, 0.5, 1.0, 0.5, 0][f]
        C.update(t_up=up, h_up=late - up, pitch=-1.2 * (1 - c) / 2, h_pitch=1.5 * s * (1 - c) / 2,
                 G=g0 + (0.0, 0.0, px_up(late)), A=unitv(a0 + (0.0, 0.0, 0.075 * fid)), s2=C["s2"] - 0.030 * fid,
                 glint=[0, 1, 2, 1, 0, 0, 0, 0][f])
    elif anim == "walk":
        bob, lag = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        fr = foot_path(f / FRAMES + 0.5, FEET0[0][0], FEET0[0][3])        # the gun-side (right) foot lands on 4
        fl = foot_path(f / FRAMES, FEET0[1][0], FEET0[1][3])              # the left foot lands on 0
        # the gun bounces a frame behind his step and rocks a little with his shoulders
        Aw = rot("z", -3.0 * s) @ rot("x", 2.0 * (bob - lag)) @ a0
        C.update(b=(-0.030 * s, 0.0, px_up(bob)), p_roll=3.0 * s, p_yaw=5.0 * s,
                 yaw=BASE_YAW - 5.0 * s, pitch=1.5 * (1 - math.cos(2 * ph)) / 2, roll=-4.0 * s,
                 h_up=lag - bob, h_roll=1.5 * s, h_pitch=1.0 * math.sin(2 * ph),
                 G=g0 + (-0.030 * s, 0.0, px_up(lag)), A=Aw, feet=(fr, fl))
    elif anim in ("attack", "attack2"):
        if f in (0, FRAMES - 1):       # it starts and ends in the carry itself
            return channels("idle", 0, view_deg)
        k = (ATT if anim == "attack" else ATT2)[f]
        if anim == "attack2" and view_deg == 135 and arg("--ne-hip", "1"):
            k = {**k, **ATT2_NE[f]}
            k["G"] = tuple(np.array(k["G"]) + (0.0, 0.0, HIP_UP * (1.0 if f in (3, 4, 5) else 0.5)))
        C.update(b=(0.0, 0.0, px_up(k["bz"])), pitch=k["pitch"], yaw=k["yaw"], roll=k.get("roll", 0.0),
                 h_pitch=k.get("h_pitch", 0.0), h_yaw=k.get("h_yaw", 0.0), h_roll=k.get("h_roll", 0.0),
                 G=np.array(k["G"], dtype=float), A=unitv(k["A"]), s2=k.get("s2", S2),
                 pole=POLE_HIP if anim == "attack2" else POLE_AIM if f in (2, 3, 4, 5) else POLE_R, flash=k.get("flash", 0))
        if anim == "attack2" and view_deg == 135 and arg("--ne-hip", "1"):
            C.update(far=NE_FAR, s2=NE_S2, pole=CARRY_P[135], off=float(arg("--ne-hip", "1")), off_at=C["off_at"] if arg("--ne-hip", "1") != "0" else np.array([-0.160, -0.220, 0.380]))
    elif anim == "death":
        # struck (1), the knees go (2), he topples forward (3, 4), hits the ground (5), lies still (6, 7)
        if f == 0:
            return channels("idle", 0, view_deg)
        i = f
        fd = FALL[view_deg]
        if f >= 2 and view_deg in CARRY_P:       # (arm) from here on he falls as he always did
            C.update(far=None, off=1.0, off_at=OFF0.copy(), s2=S2, G=G0.copy(), A=A0.copy(), pole=POLE_R)
            if f == 2:                           # the gun slips from where he held it
                C.update(off=0.0, G=g0.copy(), A=a0.copy())
        fall = [0, 0, 0.12, 0.38, 0.68, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        fr_, fl_ = np.array([-0.290, -0.100, 0.700]), np.array([0.250, -0.120, 0.800])     # both arms thrown forward, either side of his head
        feet = ((FEET0[0][0], FEET0[0][1], 0.0, 24.0 + 26.0 * lie, 0.0), (FEET0[1][0], FEET0[1][1] + 0.04 * lie, 0.0, -18.0 - 26.0 * lie, 0.0))
        C.update(fall=fall * fd, slide=SLIDE.get(view_deg, 0.0), ride=1.0, drop_side=HEAD_SIDE[view_deg], turn=TURN[view_deg],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -2, -2, 0, 0, 0, 0][i])),
                 pitch=[0, -8, 6, 4, 0, 0, 0, 0][i] - HUNCH * lie * 0.5,
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i], yaw=BASE_YAW * (1 - lie),
                 h_pitch=[0, -14, 8, 6, 0, 0, 0, 0][i] - 14.0 * lie,
                 h_yaw=38.0 * lie, h_roll=6.0 * lie,
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet)
    if C["E"] is None:
        C["E"] = gun_E(C["A"])
    return C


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
    up_ = 1.0 - min(abs(C["fall"]), 1.0)
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] - HEAD_FOLLOW * C["yaw"] * up_ + HEAD_YAW[view_deg] * up_, C["h_pitch"] - HUNCH + HEAD_UP, C["h_roll"])))
    M = {"B": B, "P": Pm, "H": H}

    # ---- the gun, and the hands on it
    G, A, E = np.array(C["G"], dtype=float) + (0, 0, LIFT), unitv(C["A"]), np.array(C["E"], dtype=float)
    if C["ride"] > 0:        # the gun goes where the torso goes (the carry is written for the torso at rest)
        Brest = T((0, 0, LIFT + Z_WAIST)) @ R4(ypr(C["yaw0"], HUNCH, 0.0)) @ T((0, 0, -Z_WAIST))
        Dm = B @ np.linalg.inv(Brest)
        G, A, E = lerp(G, xform(Dm, G), C["ride"]), unitv(lerp(A, Dm[:3, :3] @ A, C["ride"])), unitv(lerp(E, Dm[:3, :3] @ E, C["ride"]))
    mn, of = ("l", "r") if C["main"] > 0 else ("r", "l")
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    LMAX = UA + FA + FIST - 0.004
    for _ in range(6):       # the gun comes to the hands: pull it in until both arms reach
        fix = np.zeros(3)
        for n_, pt, w_ in ((mn, G, 1.0), (of, G + A * C["s2"], 1.0 if C["off"] > 0.9 and not C.get("far") else 0.0)):
            d = pt - sho[n_]
            L = float(np.linalg.norm(d))
            if L > LMAX:
                fix -= w_ * d / L * (L - LMAX)
        if np.linalg.norm(fix) < 1e-5:
            break
        if np.linalg.norm(fix) > 0.012 and C["free"] == 0 and (anim, f, view_deg) not in REACH_WARN:
            REACH_WARN.append((anim, f, view_deg))
            if view_deg == 45 or "--dirs" in ARGV:
                print(f"{TAG} note: {anim} {f} view {view_deg}: the gun was pulled in {np.linalg.norm(fix):.3f} to reach")
        G = G + fix
    hand = {mn: G, of: lerp(xform(Pm, np.array(C["off_at"])), G + A * C["s2"], ease(C["off"]))}
    O = G.copy()             # the gun's own origin is the right fist
    if C["drop"] > 0:        # the gun leaves his hands, turns over and lies in front of the body
        t = ease(C["drop"])
        hs = C["drop_side"]                         # the picture side his head comes to lie on: the muzzle points the same way
        Ad_w = unitv((hs * 1.0, -0.10, 0.0))
        y_c = -2.0 * (BOT_ROW - 0.05 - AY) / S_PX + 0.060       # so that its near side just rests on the ground row
        mid = np.array([hs * 0.10, y_c, 0.058])
        Gd = Ri @ (mid - Ad_w * (GUN_BUTT + GUN_TOP) / 2)
        Ad = Ri @ Ad_w
        O = lerp(O, Gd, t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ad, t ** 1.3) + (0, 0, 0.20 * math.sin(math.pi * t)))
        E = unitv(lerp(E, Ri @ np.array([0.0, -1.0, 0.25]), t))          # it comes to rest on its side, the lock towards the camera
        E = unitv(E - A * float(E @ A))
    M["gun"] = T(O) @ R4(aim((0, 0, 1), (0, -1, 0), A, E))
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    on_gun = {}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pl = C["pole"] if n_ == mn else C["pole_l"]
        pole = B[:3, :3] @ (np.array(pl, dtype=float) * (sgn, 1, 1))
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        if C.get("far") and n_ == of:            # (arm) the fist closes on the barrel; what joins it to the shoulder is behind his belly
            Hd = hand[n_]
            El = Hd + unitv(B[:3, :3] @ np.array(C["far"], dtype=float)) * (FA + FIST)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd, ref=E if C["free"] < 0.5 else (0, -1, 0.3))
        t_ = min(max(float((Hd - O) @ A), GUN_BUTT), GUN_TOP)     # the fist's centre against the gun
        on_gun[n_] = float(np.linalg.norm(Hd - (O + A * t_))) < 0.035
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
    if fall != 0:            # the whole body goes over, about its toes (or its heels)
        fd = 1.0 if fall > 0 else -1.0
        ang = 90.0 * ease(min(abs(fall), 1.0)) + (4.0 if abs(fall) > 1.0 else 0.0)
        piv = np.array([0.0, -0.16 if fd > 0 else 0.14, 0.0])
        Fa = (R4(rot("z", C["turn"] * ease(min(abs(fall), 1.0))))
              @ T(piv + (0, fd * 0.20 * ease(min(abs(fall), 1.0)), 0)) @ R4(rot("x", fd * ang)) @ T(-piv))
    W = np.zeros((NV_ALL, 3))
    body = np.zeros(NV_ALL, dtype=bool)
    for p in PARTS:
        Vr = xform(M[p["m"]], p["V"])
        isbody = GROUPS[p["group"]] != "gun"
        if fall != 0 and isbody:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        elif not isbody:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
        body[p["off"]:p["off"] + len(p["V"])] = isbody
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if C.get("ground"):      # the walking shot: the ground is cast this many px higher (the picture is moved down afterwards)
        over = (BOT_ROW - C["ground"] - 0.05 - AY) / S_PX + W @ UPV
    if fall != 0:            # a body lies where it fell: it is moved whole on to the ground row, never squashed
        lo = float(over[body].min())
        W[body, 1] -= (lo if lo < 0 else lo * ease(abs(fall) / 0.5)) / math.sin(ELEV)
        W[body, 0] += C["slide"] * ease(abs(fall))
        W[body, 1] += BACK * ease(min(abs(fall), 1.0))
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    if fall != 0:
        Fw = ROOT @ Fa
        HB, BB, PB = Fw @ H, Fw @ B, Fw @ Pm
    else:
        HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
    GM = ROOT @ M["gun"]
    shot_at = None
    if C["flash"] >= 4:      # the second attack's smoke hangs where the gun went off
        P3 = pose("attack2", 3, view_deg)
        shot_at = (np.array(P3["muzzle"], dtype=float), unitv(P3["gun_dir"]), ROOT[:3, :3] @ np.array([1.0, 0.0, 0.0]))
    return dict(shot_at=shot_at, view=view_deg, W=W, C=C, HB=HB, BB=BB, PB=PB, GM=GM, M={k: ROOT @ v for k, v in M.items()}, on_gun=on_gun,
                eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                lamp=xform(HB, LAMP_PT), body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]),
                muzzle=xform(GM, MUZZLE), gun_dir=GM[:3, :3] @ np.array([0.0, 0.0, 1.0]), gun_up=GM[:3, :3] @ np.array([0.0, -1.0, 0.0]))


# ---- the fit: in the se still the top of the helmet lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    W = pose("idle", 0, 45)["W"]
    top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
    bot = (W[BODYV] @ UPV).min()
    own = (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)
    S_PX = float(arg("--scale", own))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()                       # (twice: the idle's pixel offsets are written in px, which depend on the scale)
for _d in GRIP:              # centre each fallen body in its cell
    SLIDE[_d] = 0.0
    _x = pose("death", FRAMES - 1, _d)["W"][BODYV][:, 0]
    SLIDE[_d] = -float(_x.min() + _x.max()) / 2
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
    _gap(f"thigh_{_s}", f"shin_{_s}", 9.0)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.045)
    _gap(f"hand_{_s}", "gun", 9.0)
    _gap(f"arm_{_s}f", "gun", 9.0)
    _gap("pelvis", f"thigh_{_s}", 0.035)
    _gap("torso", f"arm_{_s}u", 0.035)
    _gap("torso", f"arm_{_s}f", 0.030)
    _gap("torso", f"hand_{_s}", 0.028)
    _gap("pauldron", f"arm_{_s}u", 9.0)
    _gap("beard", f"hand_{_s}", 0.030)
    _gap("beard", f"arm_{_s}f", 0.030)
_gap("torso", "pauldron", 9.0)
_gap("head", "helmet", 9.0)
_gap("head", "beard", 9.0)
_gap("helmet", "beard", 9.0)
_gap("torso", "beard", 0.030)
_gap("torso", "head", 0.030)
_gap("torso", "gun", 0.030)
_gap("pelvis", "gun", 0.030)
_gap("beard", "gun", 0.030)
_gap("torso", "pack", 0.030)
_gap("pelvis", "torso", 9.0)
_gap("pack", "helmet", 0.030)
_gap("pack", "beard", 0.030)
_gap("pauldron", "helmet", 0.030)
_gap("pauldron", "beard", 0.030)
GAP_FALL = GAP.copy()                                # (arm) a fallen body keeps the lines it had
ARM_GAP = float(arg("--arm-gap", 0.004))              # (arm) how far the sleeve must stand off the coat to get its dark line
for _s in ("r", "l"):
    _gap("torso", f"arm_{_s}u", ARM_GAP)
    if arg("--fore-gap", "0.006"):
        for _o in ("pelvis", "torso", f"thigh_{_s}"):
            _gap(_o, f"arm_{_s}f", float(arg("--fore-gap", "0.006")))
            _gap(_o, f"hand_{_s}", float(arg("--fore-gap", "0.006")))
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_GUN = GROUPS.index("gun")


def fx2_layer(P, B, solid):
    """The shot from the hip: a wide flash at the muzzle (3), then its smoke, which hangs where it went off (4-6)."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    k = C["flash"]
    px = 1.0 / S_PX
    Z = np.array([0.0, 0.0, px / math.cos(ELEV)])

    def put(p, t, ox=0, oy=0, air=False):
        x_, y_ = project(p)
        x, y = int(math.floor(x_)) + ox, int(math.floor(y_)) + oy
        if not (3 <= x < CELL - 3 and 3 <= y <= BOT_ROW):
            return
        if solid is not None and solid[y, x] and (6.0 - p @ VIEW) > B["dep"][y, x] + 0.010:
            return                      # behind him
        if air and solid is not None and solid[y, x]:
            return                      # the last wisps show against the air only, never as specks on him
        out[y, x] = t
    if k == 3:
        m, a, u = np.array(P["muzzle"], dtype=float), unitv(P["gun_dir"]), unitv(P["gun_up"])
        w = np.cross(a, u)
        rad = lambda an: u * math.cos(math.radians(an)) + w * math.sin(math.radians(an))
        for i, an in enumerate(range(0, 360, 45)):             # eight rays thrown wide, a long one and a short one in turn
            d = unitv(0.55 * a + rad(an + 10))
            for r_ in np.arange(2.0, 8.8 if i % 2 == 0 else 6.2, 0.4):
                put(m + d * r_ * px, 1)
        for t_, r0, r1, l1 in ((1, 2.4, 3.6, 8.6), (2, 1.2, 2.3, 6.2)):      # the ball of fire: amber, and its white heart
            for s_ in np.arange(0.0, l1, 0.4):
                q_ = s_ / l1
                rr = lerp(r0, r1, min(q_ / 0.45, 1.0)) * math.sqrt(max(1.0 - max(q_ - 0.45, 0.0) / 0.55, 0.0))
                for r_ in np.arange(0.0, float(rr) + 0.01, 0.4):
                    for an in range(0, 360, 20):
                        put(m + (a * s_ + rad(an) * r_) * px, t_)
        return out
    m, a, w = P["shot_at"]                                      # where the gun went off
    for s_, h_, d_, r_ in SMOKE2[k]:
        c = m + a * s_ * px + w * d_ * px + Z * h_
        for oy in range(-4, 5):
            for ox in range(-4, 5):
                if ox * ox + oy * oy <= r_ * r_ + 0.3:
                    put(c, 4 if (ox + oy < -0.4 * r_ and k < 6) else 3, ox, oy, air=k == 6)
    if k == 4:                          # a few embers in it
        for s_, h_, d_ in ((8.0, -1.0, 2.0), (9.5, 2.0, -3.0), (6.0, -2.0, -2.5)):
            put(m + a * s_ * px + w * d_ * px + Z * h_, 1)
    return out


def fx_layer(P, B=None, solid=None):
    """The muzzle flash: a small 3D star at the muzzle, a tongue along the barrel and a ring of short rays
    about it, so it foreshortens with the gun (seen end on it is a little star; side on, a tongue). Whatever
    stands in front of a point of it hides that point.  -> int8 map: 0 nothing, 1 amber, 2 white core, 3 smoke."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    k = C["flash"]
    if not k:
        return out
    if k >= 3:
        return fx2_layer(P, B, solid)
    m, a, u = np.array(P["muzzle"], dtype=float), unitv(P["gun_dir"]), unitv(P["gun_up"])
    w = np.cross(a, u)

    def put(p, t):
        x_, y_ = project(p)
        x, y = int(math.floor(x_)), int(math.floor(y_))
        if not (3 <= x < CELL - 3 and 3 <= y <= BOT_ROW):
            return
        if solid is not None and solid[y, x] and (6.0 - p @ VIEW) > B["dep"][y, x] + 0.010:
            return                      # behind him
        out[y, x] = max(out[y, x], t) if t != 3 else (3 if out[y, x] == 0 else out[y, x])

    px = 1.0 / S_PX
    if k == 1:
        for s_ in np.arange(0.0, 6.6, 0.5):                    # the tongue: 6 px long
            for r_ in np.arange(0.0, 1.6 if s_ < 3.0 else 0.6, 0.5):
                for an in range(0, 360, 45):
                    q = m + a * s_ * px + (u * math.cos(math.radians(an)) + w * math.sin(math.radians(an))) * r_ * px
                    put(q, 2 if (s_ < 3.2 and r_ < 0.9) else 1)
        for an in range(0, 360, 60):                           # six short rays about the muzzle, 3 px
            for r_ in np.arange(1.0, 3.6, 0.5):
                q = m + a * 1.0 * px + (u * math.cos(math.radians(an + 30)) + w * math.sin(math.radians(an + 30))) * r_ * px
                put(q, 1)
    else:
        for i, (s_, an, r_) in enumerate(((2.0, 20, 1.2), (4.5, 140, 2.2), (6.5, 260, 1.5), (3.5, 320, 2.8))):   # embers, still near the muzzle
            put(m + a * s_ * px + (u * math.cos(math.radians(an)) + w * math.sin(math.radians(an))) * r_ * px, 1)
        for s_, h_ in ((0.5, 1.5), (1.5, 2.5), (0.5, 2.5)):     # a wisp of smoke over the muzzle
            put(m + a * s_ * px + np.array([0.0, 0.0, h_ * px / math.cos(ELEV)]), 3)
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
        line |= solid & ns & (ng != g) & (B["dep"] - nd > (GAP if C["fall"] == 0 and P["view"] in CARRY_P else GAP_FALL)[g, ng] * hold)
    line &= ~FLAT[r]
    line &= (reg != RI["goggle"])
    img[line] = C_OUT
    if arg("--lit", "2") and C["fall"] == 0 and P["view"] in CARRY_P:     # (arm) navy on navy: the sleeve also shows a lit edge along that line
        ln = np.zeros(solid.shape, dtype=bool)
        slv = solid & ~line & np.isin(g, [GROUPS.index("arm_ru"), GROUPS.index("arm_lu")]) & (reg == RI["tunic"])
        for dy, dx in N4:
            near = shifted(line, dy, dx, False) & np.isin(shifted(g, dy, dx, 0), [GROUPS.index("torso")])
            ln |= slv & near
        img[ln & (tone < int(arg("--lit", "2")))] = REG_COL[RI["tunic"], int(arg("--lit", "2"))]

    def seen(pt, tol=0.035):
        """Projected pixel of a world point, or None if something stands in front of it."""
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (3 < ix < CELL - 4 and 3 < iy < CELL - 4) or not solid[iy, ix]:
            return None
        return (ix, iy) if (6.0 - pt @ VIEW) < B["dep"][iy, ix] + tol else None

    # ---- the goggles: one small glint on each lens, a rigid pair on one row
    eyes_px = []
    if P["head_fwd"] @ VIEW > -0.05 and abs(C["fall"]) < 0.3:
        pts = project(np.array(P["eyes"]))
        iy = int(math.floor(pts[:, 1].mean()))
        for ex_, _ in pts:
            ix = int(math.floor(ex_))
            for dy, dx in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)):
                x_, y_ = ix + dx, iy + dy
                if 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] == RI["goggle"]:
                    if all(abs(x_ - q[0]) > 1 for q in eyes_px):
                        eyes_px.append((x_, y_))
                    break
        for x_, y_ in eyes_px:
            img[y_, x_] = C_EYE

    # ---- the outline over everything; the lamp's glint and the muzzle flash on top
    fl = fx_layer(P, B, solid)
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    if C["flash"] == 3 and int((fl > 0).sum()) < 12:      # the muzzle is hidden behind him (n): the blaze shows round the edge of his helmet
        mx_, my_ = project(P["muzzle"])
        yy_, xx_ = np.mgrid[0:CELL, 0:CELL]
        top_ = ringm & (np.abs(xx_ + 0.5 - mx_) <= 9.0) & (yy_ < my_) & ((g == GROUPS.index("helmet")) | grow(solid & (g == GROUPS.index("helmet"))))
        img[top_] = C_FX["amber"]
        for an_ in (-52, -26, 0, 26, 52):                 # ... and its longest rays above it
            for r_ in range(1, 4 if an_ % 52 == 0 else 3):
                x_, y_ = int(mx_ + (11.5 + r_) * math.sin(math.radians(an_))), int(my_ + 1.0 - (11.5 + r_) * math.cos(math.radians(an_)))
                if y_ >= 3 and not solid[y_, x_]:
                    img[y_, x_] = C_FX["amber"]
    gl = np.zeros(solid.shape, dtype=np.int8)
    if P["head_fwd"] @ VIEW > 0.10 and abs(C["fall"]) < 0.3:
        lp = seen(P["lamp"], tol=0.06)
        if lp is not None:           # the lamp's bright centre: one pixel, always; a 1 px amber halo when it glints, a longer sparkle at its peak
            lx, ly = lp
            if C["glint"]:
                for dy, dx in N4 if C["glint"] == 1 else N4 + ((-2, 0), (0, -2), (0, 2)):
                    if 3 <= lx + dx < CELL - 3 and 3 <= ly + dy < BOT_ROW:
                        gl[ly + dy, lx + dx] = 1
            gl[ly, lx] = 2
    img[gl == 1] = C_FX["amber"]
    img[gl == 2] = C_FX["core"]
    for k, name in ((1, "amber"), (2, "core"), (3, "smoke"), (4, "smokelt")):
        img[fl == k] = C_FX[name]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, gl[..., None] / 2.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line), ref


# ---------------------------------------------------------------- image i/o ---
def load_rgba(path):
    if not os.path.exists(path):      # (moves) the hand-drawn sprites have left public/: the reworked ones stand in (review pictures only)
        path = os.path.join(os.path.dirname(path), "blender", os.path.basename(path))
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
cells, refs, bodyrows, bodycols, hands, feetcols, pelvis_x, raw_diff, gun_px = {}, {}, {}, {}, {}, {}, {}, {}, {}
seed0 = {}                 # dir -> the shading state the still (the idle's first frame) was shaded from: the walking shot starts from it too
pose_diff = {}
AY_FIT, AY_VIEW = AY, {}
RELEASE = {}               # dir -> the muzzle on frame 3 of the second attack, in cell pixels
_FEET_G = np.array([g in ("foot_r", "foot_l") for g in GROUPS])
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths
    # from view to view, so the origin row is re-seated per view. Every clip of a view
    # is seated like its still: the planted feet never leave where the still has them.
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][BODYV] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            if anim == "walk" and f == 0:
                pose_diff[dname] = float(np.abs(P["W"] - pose("idle", 0, deg)["W"]).max()) * S_PX
            hands[(dname, anim, f)] = P["on_gun"]
            if anim == "attack2" and f == 3:
                RELEASE[dname] = [int(math.floor(v_)) for v_ in project(P["muzzle"])]
            gun_px[(dname, anim, f)] = (project(xform(P["GM"], (0.0, GUN_AX, GUN_BUTT))), project(P["muzzle"]))
            pelvis_x[(dname, anim, f)] = float(project(xform(P["PB"], (0.0, 0.0, Z_HIP)))[0])
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if anim == "idle" and f == 0:
                    seed0[dname] = state
                if anim in ("walk_attack", "walk_attack2"):
                    # 1-6 are shaded one after another exactly as the attack's are (which starts from a frame 0 shaded
                    # from nothing). Frames 0 and 7 are the still from the hips up: their picture is shaded from the
                    # very state the still was shaded from, so the upper body comes out as the still's own pixels.
                    # Then the picture goes down by the bob (it was cast with the ground raised instead: walk_under).
                    if f in (0, FRAMES - 1):
                        img, st_, ref = shade(bufs[f][0], bufs[f][1], seed0.get(dname))
                        state = shade(bufs[f][0], bufs[f][1], None)[1] if f == 0 else st_
                    else:
                        img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                    up_ = int(bufs[f][1]["C"]["ground"])
                    img, ref = shifted(img, up_, 0, -1), shifted(ref, up_, 0, 0.0)
                else:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                bodym = state["solid"] & (bufs[f][0]["grp"] != G_GUN)
                rows_ = np.nonzero(bodym.any(1))[0]
                cols_ = np.nonzero(bodym.any(0))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                bodycols[(dname, anim, f)] = (int(cols_.min()) - 1, int(cols_.max()) + 1)
                fc_ = np.nonzero((state["solid"] & _FEET_G[bufs[f][0]["grp"]]).any(0))[0]
                feetcols[(dname, anim, f)] = (int(fc_.min()), int(fc_.max())) if len(fc_) else (-1, -1)
                if "--dbg" in ARGV and anim == "idle" and f == 0:
                    g_ = bufs[f][0]["grp"]
                    d_ = to_rgba(cells[(dname, anim, f)]).copy()
                    for gn_, col_ in (("hand_r", (255, 0, 255, 255)), ("hand_l", (255, 255, 0, 255)), ("gun", (0, 255, 255, 255)),
                                      ("arm_rf", (255, 0, 0, 255)), ("arm_lf", (0, 255, 0, 255)), ("arm_ru", (140, 0, 0, 255)), ("arm_lu", (0, 130, 0, 255))):
                        d_[(g_ == GROUPS.index(gn_)) & state["solid"]] = col_
                    save_rgba(os.path.join(VIEWS, f"dbg_{dname}.png"), big(flat(d_, BG_DARK), 6))
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The walk, the attack and the death begin, and the attack ends, on the still: those frames ARE the idle's
# first frame, pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel;
# raw_diff keeps how many pixels the frame differed by before this, for the report).
if not QUICK:
    for dname, _ in DIRS:
        if (dname, "idle", 0) in cells:
            for anim, f in (("walk", 0), ("attack", 0), ("attack", FRAMES - 1), ("death", 0), ("attack2", 0), ("attack2", FRAMES - 1)):
                if (dname, anim, f) in cells:
                    if f == 0:
                        raw_diff[(dname, anim)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
                    cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                    refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"{TAG} roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"{TAG} alpha values in the cells: {alphas}")
CURRENT = {"se": ((25, 72), (23, 58)), "ne": ((24, 72), (15, 57))}     # the sprite the game has now: rows, columns (measured, gun and pack included)
for d_, _ in DIRS:
    if (d_, "idle", 0) not in cells:
        continue
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    bl_, br_ = bodycols[(d_, "idle", 0)]
    im = cells[(d_, "idle", 0)]
    ys, xs = np.nonzero(im >= 0)
    cu_ = CURRENT.get(d_)
    b_, t_ = gun_px[(d_, "idle", 0)]
    print(f"{TAG} {d_:>2} still: body (no gun) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px, cols {bl_}..{br_} = {br_ - bl_ + 1} px; "
          f"with the gun rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; gun drawn {np.linalg.norm(t_ - b_):.1f} px, "
          f"butt ({b_[0]:.0f},{b_[1]:.0f}) muzzle ({t_[0]:.0f},{t_[1]:.0f})"
          + (f"; the current sprite: rows {cu_[0][0]}..{cu_[0][1]} = {cu_[0][1] - cu_[0][0] + 1}, cols {cu_[1][0]}..{cu_[1][1]} = {cu_[1][1] - cu_[1][0] + 1}" if cu_ else ""))
# ---- handedness: which fists are closed on the gun, frame by frame (B both, R right only, L left only, - neither)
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
            bad_hand += ch != "B" and anim != "death"
            row += ch
        print(f"[hands] {dname:>2} {anim:6s} {row}")
print(f"[hands] frames where both fists are NOT on the gun outside the death: {bad_hand}")
# ---- the shot: where the gun points on the aimed frames, the feet and the pelvis
for dname, _ in DIRS:
    if (dname, "attack", 3) not in gun_px:
        continue
    print(f"[shot] {dname:>2}: butt -> muzzle, px: " + "  ".join(
        f"f{f} ({gun_px[(dname, 'attack', f)][0][0]:.0f},{gun_px[(dname, 'attack', f)][0][1]:.0f})->({gun_px[(dname, 'attack', f)][1][0]:.0f},{gun_px[(dname, 'attack', f)][1][1]:.0f})"
        for f in (2, 3, 4))
          + "; feet cols (frame: left..right) " + " ".join(f"{f}:{feetcols[(dname, 'attack', f)][0]}..{feetcols[(dname, 'attack', f)][1]}" for f in range(FRAMES))
          + "; pelvis x, px from the centre line: " + " ".join(f"{pelvis_x[(dname, 'attack', f)] - AX:+.1f}" for f in range(FRAMES))
          + f"; flash px on frame 3: {int(sum((cells[(dname, 'attack', 3)] == C_FX[n_]).sum() for n_ in ('amber',)))} amber")
# ---- no popping: does each clip start (and the attack end) on the still, pixel for pixel?
for dname, _ in DIRS:
    if QUICK or (dname, "idle", 0) not in cells:
        continue
    st = cells[(dname, "idle", 0)]
    bits = []
    for anim, f in (("walk", 0), ("attack", 0), ("attack", FRAMES - 1), ("death", 0), ("attack2", 0), ("attack2", FRAMES - 1)):
        if (dname, anim, f) in cells:
            bits.append(f"{anim} {f}: {int((cells[(dname, anim, f)] != st).sum())}")
    if (dname, "death", FRAMES - 1) in cells:
        bits.append(f"death 6 vs 7: {int((cells[(dname, 'death', FRAMES - 2)] != cells[(dname, 'death', FRAMES - 1)]).sum())}")
    print(f"[pop] {dname:>2}: pixels that differ from the still -- " + ", ".join(bits)
          + (f"; (walk 0: the posed model is within {pose_diff.get(dname, -1):.3f} px of the still's; before it was made the still itself it differed in"
             f" {raw_diff.get((dname, 'walk'), 0)} cells)" if (dname, 'walk') in raw_diff else ""))
worst, worst_d = (99, None), (99, None)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim == "attack" and m < worst[0]:
        worst = (int(m), f"{dname} frame {f}")
    if anim == "death" and m < worst_d[0]:
        worst_d = (int(m), f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
if worst[1]:
    print(f"{TAG} smallest cell margin (left, right, top) in the attack: {worst[0]} px ({worst[1]})")
if len(RELEASE) == 8:
    import json
    with open(os.path.join(OUT, f"{UNIT}_release.json"), "w") as fh:
        fh.write(json.dumps({"attack2": RELEASE}) + "\n")
    print(f"{TAG} release {RELEASE}")
for dname, _ in DIRS:
    if (dname, "walk_attack2", 0) in cells and (dname, "attack2", 0) in cells:
        mid = (bodyrows[(dname, "idle", 0)][0] + BOT_ROW) // 2
        print(f"{TAG} {dname} walk_attack2 vs attack2 above row {mid} (+bob), px differing: " + " ".join(
            str(int((shifted(cells[(dname, "attack2", f)], WA_TOP - WA_BOB[f], 0, -1) != cells[(dname, "walk_attack2", f)])[:mid + WA_TOP - WA_BOB[f]].sum())) for f in range(FRAMES)))
for dname, _ in DIRS:      # the walking shot against the attack: above the legs it must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        mid = (bodyrows[(dname, "idle", 0)][0] + BOT_ROW) // 2
        bits = []
        for f in range(FRAMES):
            up_ = WA_TOP - WA_BOB[f]
            d_ = shifted(cells[(dname, "attack", f)], up_, 0, -1) != cells[(dname, "walk_attack", f)]
            ys, xs = np.nonzero(cells[(dname, "walk_attack", f)] >= 0)
            top_ = int(np.nonzero(d_.any(1))[0].min()) if d_.any() else -1
            bits.append(f"{f}(+{up_}):{int(d_[:mid + up_].sum())}/{int(d_[mid + up_:].sum())} top{top_} B{ys.max()} L{xs.min()} R{CELL - 1 - xs.max()} T{ys.min()}")
        print(f"[walk_attack] {dname:>2} vs the attack moved down by the bob (+px): px differing above/below row {mid} (+bob), the highest "
              f"row that differs, the lowest row and the margins: " + "  ".join(bits))
if worst_d[1]:
    print(f"{TAG} smallest cell margin (left, right, top) in the death: {worst_d[0]} px ({worst_d[1]})")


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


if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))
        print(f"[steps]   {anim:6s} pixels changed, frame to frame (se): " + " ".join(
            str(int((cells[("se", anim, t)] != cells[("se", anim, (t + 1) % FRAMES)]).sum())) for t in range(FRAMES if anim in ("idle", "walk", "walk_attack") else FRAMES - 1))
              if ("se", anim, 0) in cells else "")

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: all 8 frames, enlarged, on dark (the ground row and the centre line marked)
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            bgm = (c[:, int(AX), :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 4 == 0)
            c[bgm, int(AX), :3] = (70, 70, 80)             # the centre line, dotted, behind the figure
            fr.append(c[14:78, 4:76])
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), np.concatenate([big(np.concatenate(fr[:4], 1), 4), big(np.concatenate(fr[4:], 1), 4)], 0))

have = lambda d: (d, "idle", 0) in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
ORDER = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]


def ground(b_, bg, gl):
    """One dotted ground line on a band of cells."""
    free_ = (b_[..., :3] == np.array(hex_rgb(bg), np.uint8)).all(-1)
    b_[gl, free_[gl], :3] = (90, 90, 100) if bg == BG_DARK else (140, 118, 82)
    return b_


if all(have(d) for d in COMPASS):
    # eight.png: every still, in compass order, on dark and on sand, one ground line each
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[14:78, 10:70] for d in COMPASS], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 14), 4))
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    # ... and at the size the game shows them
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[14:78, 10:70] for d in COMPASS], 1) for bg in (BG_DARK, BG_SAND)], 0))
    if not QUICK:
        # per clip: every view (a row each, s se e ne n nw w sw), all eight frames, 2x and 1x: the whole clip at a glance
        for a in done_anims:
            rows_ = [np.concatenate([flat(to_rgba(cells[(d, a, f)]), BG_DARK)[10:78, 4:76] for f in range(FRAMES)], 1) for d in ORDER]
            save_rgba(os.path.join(VIEWS, f"all_{a}_2x.png"), big(np.concatenate(rows_, 0), 2))
            rows_ = [np.concatenate([flat(to_rgba(cells[(d, a, f)]), BG_SAND)[10:78, 4:76] for f in range(FRAMES)], 1) for d in ORDER]
            save_rgba(os.path.join(VIEWS, f"all_{a}_1x.png"), np.concatenate(rows_, 0))
if have("se") and have("ne"):
    # compare.png: the sprite the game has now, then the new one, for se and ne; on dark and on sand
    cur = [load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")]
    new = [to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")]
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(c, bg)[14:78, 8:72] for c in (cur[0], new[0], cur[1], new[1])], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 14), 4))
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "compare_1x.png"), np.concatenate(
        [np.concatenate([flat(c, bg)[14:78, 8:72] for c in (cur[0], new[0], cur[1], new[1])], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    # lineup.png: beside the reworked units' se stills in the game (read only) and his own turret (from ./out/turret)
    bl = os.path.join(PIX, "blender")
    line_ = [("knight", os.path.join(bl, "knight_se.png")), ("engineer", None), ("turret", os.path.join(HERE, "out", "turret", "turret_se.png")),
             ("orc", os.path.join(bl, "orc_se.png")), ("ogre", os.path.join(bl, "ogre_se.png"))]
    got_ = [(n_, to_rgba(cells[("se", "idle", 0)]) if p_ is None else load_rgba(p_)) for n_, p_ in line_ if p_ is None or os.path.exists(p_)]
    print(f"{TAG} lineup:", ", ".join(n_ for n_, _ in got_))
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(c, bg)[10:78, 10:72] for _, c in got_], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 10), 4))
    one_ = np.concatenate([np.concatenate([flat(c, bg)[10:78, 10:72] for _, c in got_], 1) for bg in (BG_DARK, BG_SAND)], 0)
    pad_ = np.zeros((one_.shape[0], bands[0].shape[1] - one_.shape[1], 4), np.uint8)
    pad_[..., :3] = hex_rgb(BG_DARK)
    pad_[..., 3] = 255
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate(bands + [np.concatenate([one_, pad_], 1)], 0))      # 4x on dark, 4x on sand, then 1x
if "death" in done_anims and all(have(d) for d in COMPASS):
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "death", FRAMES - 1)]), bg)[30:78, :] for d in COMPASS], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 30), 3))
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.join(HERE, "gif.cjs")
    for what, cmd in (
            ("all.gif", ["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                         "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT]),
            ("attack.gif", ["node", gif_, os.path.join(OUT, "attack.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=4",
                            "--bg=" + BG_DARK, "--dirs=nw,n,ne,w,-,e,sw,s,se", "--anims=attack", "--grid=3", OUT]),
            # the walking shot's own sheets: walk_attack_compare.png (the attack above the walk_attack) and walk_attack.gif
            ("walk_attack sheets", ["node", os.path.join(HERE, "walk_attack_review.cjs"), OUT])):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            print(f"{TAG} {what}:", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(f"{TAG} {what} failed:", ex)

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
    print(f"{TAG} wrote", os.path.join(OUT, f"{UNIT}.blend"))
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
