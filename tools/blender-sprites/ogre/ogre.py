"""Ogre -- the roster's Tank Bruiser, rebuilt as a real 3D figure and ray-cast to hard pixels.

Started as a copy of the approved ../orc/true/orc_true.py (the pipeline: procedural parts ->
posed per frame -> ray-cast at KxK into 80x80 cells -> hard tone steps, overlap lines, one
outline); everything about the figure is new. Nothing here reads or writes ../orc.

WHO HE IS  a mountain of olive fat on short bent legs: a pot belly that hangs over a ragged
orange loincloth, slabs of chest, rolls over the hips, a hump of shoulders with no neck, a
small head on a great jaw with two tusks, a black tuft of hair, darker blotches, a rope belt
with a gnawed bone in it. He is the widest unit; his green is yellower than the orc's.

THE CLUB  a tree trunk nearly as long as he is tall (0.87 of a unit; he stands 1.0), thin at the
grip and swelling to a head 13 px across, well over twice his forearm: knots, grain, a hide wrap, a
rough iron band, iron studs. It is in his RIGHT hand in all eight views (the views are eight
real renders, never mirrored).
  The carry (CARRIES, number 11): resting on his RIGHT shoulder. The fist holds the grip in
  front of the shoulder, the elbow down and forward; the shaft lies over the shoulder and the
  head stands behind and above it, 54 degrees up and 20 degrees out from his head. Set once in
  body space; only the camera turns (CARRY_NUDGE: the n view turns it 10 degrees further out).
  Why 54 and not flatter: the camera looks down at 30 degrees, so a club laid back at 30-50
  points straight at it from behind and is drawn as a ball (carries 8, 9).  --options renders
  the candidates. Carries 1-7 are the old holds at his side, kept for the record.

THE CLIPS  8 frames each; frame 0 of every clip is the still (the walk is written so that its
first frame IS the still's pose; the cell is then the idle's own, pixel for pixel).
  idle    heavy breathing: chest and shoulders up a pixel, head and belly a frame late; the
          club rides the shoulder up and down with them.
  walk    a slow waddle: weight thrown from side to side, the belly a frame behind, the club
          bouncing on his shoulder a frame behind his step.
  attack  a ONE-handed GROUND SMASH, right hand only, hit on frame 3. 1-2 he lifts the club a
          little off his shoulder: the fist rises to head height, the club tips back 15 degrees
          further than he carries it, its head always ABOVE the fist; he leans back and twists
          away, the left arm coming forward. 3 the club pivots about his fist like a hammer,
          up, over and down in one plane along his facing line, and its head hits the ground
          in front of his right foot; he drops over it, knees bent, head down, left arm thrown
          back. 4 held, a pixel of settle, the dust at its widest. 5 he hauls it up with the
          same hand. 6 back towards the shoulder. 7 the still. The feet never move. The left
          hand never touches the club. SLAM: how far out the head lands per view (the cell's
          side or bottom edge is the limit; s and se land nearer). The club (only) may use
          rows 73-78 below his feet; row 79 stays empty. fx_layer: dust, grit, chips and
          cracks on the ground plane, hidden by whatever stands in front of them; nothing red.
  death   struck, the knees go, he topples and turns as he falls so that he lies ACROSS the
          picture; the club slips off his shoulder and lies in front of him. Frames 6 and 7
          are one picture; the corpse is frame 7.

RUN (from the game's root; about 20 s)
  blender -b --factory-startup -P tools/blender-sprites/ogre/ogre.py
    [-- --quick | --dirs se,ne | --anims attack | --options [--options-of 9,11] | --no-gif | --blend]
Writes ogre/out: the 48 game files (ogre_<dir>.png, ogre_<dir>_{idle,walk,attack,death}.png,
ogre_corpse_<dir>.png) and the review sheets compare.png, eight.png, lineup.png, corpses.png,
club_compare.png (against out_before_shoulder), onehand_compare.png (against out_before_onehand),
attack.gif, all.gif (and _views/ per-clip
sheets). The console reports colours, sizes against the current sprite, the club's side and
length per view, where the slam lands, the feet, the margins and the no-pop checks. Nothing
is copied into the game.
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
OPTIONS = "--options" in ARGV                                        # phase 1: the carry candidates, stills only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "ogre"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 26, 72  # the current ogre's top (its tuft of hair) and feet in the se still (outline rows)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
LEFT = (225, 270, 315)     # the views in which he faces the picture's left
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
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
OUTLINE = "2a2610"       # the roster's rule: the darkest shade of the unit's own hue (a near-black olive; it holds him on sand)
RAMPS = {  # shadow, base, light, highlight
    "skin":   ("4a5a16", "6e8028", "909b32", "c0c468"),     # olive, yellower than the orc; 909b32: the current sprite's own
    "blotch": ("3c4810", "4a5a16", "6e8028", "909b32"),     # the same skin a step darker: blotches and warts
    "crease": ("2a2610", "3c4810", "3c4810", "3c4810"),
    "sole":   ("3c4810", "4a5a16", "4a5a16", "4a5a16"),
    "nail":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4"),
    "cloth":  ("6e2f10", "96400c", "d07842", "d07842"),     # the ragged orange loincloth (96400c, d07842: the current sprite's)
    "hem":    ("4a2110", "6e2f10", "96400c", "96400c"),
    "inside": ("4a2110", "4a2110", "4a2110", "4a2110"),
    "rope":   ("5b3f26", "a37c4c", "ded4b4", "ded4b4"),
    "ropedk": ("3a2718", "7d5a36", "a37c4c", "a37c4c"),
    "bone":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4"),
    "hair":   ("17141f", "241f2e", "332c3f", "332c3f"),
    "socket": ("17141f", "17141f", "17141f", "17141f"),
    "wood":   ("3a2718", "5b3f26", "7d5a36", "a37c4c"),     # the club: dark and mid browns, a warm light
    "grain":  ("241f2e", "3a2718", "5b3f26", "7d5a36"),
    "wrap":   ("17141f", "241f2e", "3a2718", "3a2718"),
    "iron":   ("332c3f", "4a4f5c", "667080", "8d97a6"),
}
FX = {"dust": "ded4b4", "dim": "7d5a36", "core": "fff0c4", "chip": "6f6a55"}    # the slam: sand and warm white dust, stone chips; nothing red
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}
C_EYE, C_SOCKET = ci("fff0c4"), ci("17141f")
C_TRAIL = [ci("7d5a36"), ci("a37c4c"), ci("ded4b4")]              # the smear behind the club's head, old -> new

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("skin",    "skin",   1.0,  0.24, 0.78, 0.972, int(arg("--rim", 2)), True),
    ("blotch",  "blotch", 1.0,  0.24, 0.78, 9.0, int(arg("--rim", 2)), True),
    ("crease",  "crease", 1.2,  0.10, 9.0, 9.0, -1, True),
    ("sole",    "sole",   1.0,  0.0, 9.0, 9.0, -1, False),
    ("nail",    "nail",   1.7, -0.10, 0.45, 9.0, -1, False),
    ("cloth",   "cloth",  1.0, -0.05, 0.66, 9.0, 2, True),
    ("hem",     "hem",    1.0, -0.05, 0.80, 9.0, -1, True),
    ("inside",  "inside", 0.8, 0, 9, 9, -1, False),
    ("rope",    "rope",   1.4,  0.00, 0.62, 9.0, -1, False),
    ("ropedk",  "ropedk", 1.4,  0.00, 0.62, 9.0, -1, False),
    ("bone",    "bone",   2.2, -0.10, 0.45, 9.0, -1, False),
    ("hair",    "hair",   1.1,  0.10, 0.70, 9.0, 2, False),
    ("socket",  "socket", 1.4, 0, 9, 9, -1, False),
    ("wood",    "wood",   1.0,  0.02, 0.58, 0.930, 3, False),
    ("grain",   "grain",  1.0,  0.02, 0.58, 9.0, 3, False),
    ("wrap",    "wrap",   1.2,  0.00, 0.62, 9.0, -1, False),
    ("iron",    "iron",   1.5,  0.15, 0.66, 0.93, 2, False),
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
FLAT = np.array([r[1] in ("socket", "inside") for r in REGIONS])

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
GROUPS = ["", "pelvis", "torso", "head", "jaw", "tusk", "hair", "trophy",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "club"]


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


# --- proportions: a mountain of fat on short bent legs. Everything hangs: the belly over the
# loincloth, the chest over the belly, the arms to the knees; the head is small and sunk
# between shoulders that slope away from it.
Z_HIP, Z_WAIST = 0.36, 0.45
HUNCH = float(arg("--hunch", 7.0))        # degrees the torso leans forward at rest
NECK = np.array([0.0, -0.070, 0.785])     # the head's pivot, torso space
SHO = np.array([0.290, 0.000, 0.695])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.135, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.205, 0.190, 0.050        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.175, 0.165                     # thigh, shin
ANKLE = np.array([0.0, 0.035, 0.070])     # the ankle, in the foot's own frame

# ---- torso: a sack, widest at the belly, the shoulders sloping in to no neck at all
TORSO = [(0.350, 0.200, 0.170, 0.0, 0.005), (0.410, 0.264, 0.228, 0.0, -0.008), (0.490, 0.290, 0.246, 0.0, -0.012),
         (0.570, 0.290, 0.238, 0.0, -0.010), (0.650, 0.280, 0.216, 0.0, -0.003), (0.715, 0.248, 0.184, 0.0, 0.010),
         (0.765, 0.158, 0.130, 0.0, 0.012), (0.805, 0.085, 0.080, 0.0, 0.000)]
TORSO_N = ("torso", "hump", "neckroll", "belly", "pec_l", "pec_r", "flank_l", "flank_r", "backroll")

part("torso", tube([s + (2.3,) for s in TORSO], seg=32), "skin", group="torso", m="B")
part("hump", superellipsoid(0.42, 0.27, 0.19, c=(0.0, 0.070, 0.722)), "skin", group="torso", m="B")
part("neckroll", superellipsoid(0.24, 0.18, 0.09, c=(0.0, 0.035, 0.782)), "skin", group="torso", m="B", caster=False)
# the belly: a great round pot that hangs out over the loincloth (it has its own matrix: it lags and swings)
part("belly", superellipsoid(0.59, 0.48, 0.39, 0.95, 0.95, U=24, V=12, c=(0.0, -0.100, 0.500)), "skin", group="torso", m="BELLY")
for _s, _n in ((1, "l"), (-1, "r")):
    # slabs of chest that sag on to the belly; a roll of fat over each hip
    part(f"pec_{_n}", superellipsoid(0.265, 0.20, 0.16, c=(_s * 0.132, -0.152, 0.660)), "skin", group="torso", m="B", caster=False)
    part(f"flank_{_n}", superellipsoid(0.16, 0.30, 0.12, c=(_s * 0.260, 0.040, 0.455)), "skin", group="torso", m="B", caster=False)
# ... and one across the small of the back
part("backroll", superellipsoid(0.47, 0.17, 0.115, c=(0.0, 0.182, 0.470)), "skin", group="torso", m="B", caster=False)

# ---- hips, a rope for a belt, a ragged loincloth
part("hips", superellipsoid(0.50, 0.40, 0.21, c=(0.0, 0.010, 0.365)), "skin", group="pelvis", m="P")
ROPE_RX, ROPE_RY, ROPE_Z = 0.272, 0.238, 0.435
part("rope", tube([(ROPE_Z - 0.020, ROPE_RX - 0.010, ROPE_RY - 0.010), (ROPE_Z, ROPE_RX, ROPE_RY), (ROPE_Z + 0.020, ROPE_RX - 0.010, ROPE_RY - 0.010)],
                  seg=28, sub=1, caps=(False, False)), "rope", group="pelvis", center=axis_center, m="P")
KI_NU, KI_NV = 72, 8
KI_TOP = 0.445


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    front = max(0.0, 1.0 - (abs(d) / 46.0) ** 4)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 36.0) ** 4)
    z = 0.330 - 0.165 * front - 0.100 * back + 0.020 * hash1(int((d + 180) / 9))
    for c, w, dep in ((-14, 7, 0.050), (10, 6, 0.040), (26, 5, 0.030), (172, 8, 0.05), (-165, 7, 0.04), (-150, 6, 0.03), (150, 6, 0.03),
                      (70, 6, 0.03), (-80, 6, 0.03)):
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, min(0.350, z + dep * max(0.0, 1.0 - dd / w)))
    return z


HEM_TAB = np.array([hem_z(math.radians(d_)) for d_ in range(360)])


def kilt_fn(u, v):
    a = 2 * math.pi * u
    z = KI_TOP - (KI_TOP - hem_z(a)) * v
    rx = 0.252 + 0.034 * v ** 0.8
    ry = 0.216 + 0.060 * v ** 0.8
    fold = 1.0 + 0.035 * v * math.cos(6 * a + 0.6)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


P_KILT = part("kilt", band(kilt_fn, KI_NU, KI_NV), "cloth", "inside", group="pelvis", center=axis_center, m="P")
KI_A = np.array([2 * math.pi * (i / KI_NU) for _ in range(KI_NV + 1) for i in range(KI_NU)])
KI_V = np.array([j / KI_NV for j in range(KI_NV + 1) for _ in range(KI_NU)])


def rope_pt(a, z=ROPE_Z, k=1.0):
    return np.array([ROPE_RX * k * math.sin(a), -ROPE_RY * k * math.cos(a), z])


# a gnawed bone tucked through the rope over his LEFT hip (the club is on the right)
_bt, _bb = rope_pt(math.radians(62), ROPE_Z + 0.012, 1.10), rope_pt(math.radians(74), ROPE_Z - 0.125, 1.16)
part("bone", sweep([tuple(lerp_) for lerp_ in (_bt + (_bt - _bb) * 0.12, _bt, (_bt + _bb) / 2, _bb, _bb + (_bb - _bt) * 0.12)],
                   lambda t: 0.015 + 0.016 * abs(2 * t - 1) ** 2.5, seg=6), "bone", group="trophy", m="P", caster=False)

# ---- the head (origin = the neck pivot): a small skull on a great jaw, tusks up out of the underbite, a tuft of black hair
HS = float(arg("--hs", 1.08))


def hpart(name, geo, front, group="head", **kw):
    return part(name, moved(geo, M=np.eye(3) * HS), front, group=group, m="H", **kw)


hpart("cranium", superellipsoid(0.190, 0.205, 0.170, 0.9, 0.9, c=(0.0, -0.030, 0.095)), "skin")
hpart("brow", superellipsoid(0.204, 0.078, 0.052, 0.5, 0.6, U=16, V=8, c=(0.0, -0.118, 0.106)), "skin", caster=False)
hpart("socket", superellipsoid(0.166, 0.036, 0.040, 0.3, 0.3, U=12, V=6, c=(0.0, -0.131, 0.070)), "socket", caster=False)
hpart("nose", superellipsoid(0.078, 0.062, 0.056, 0.7, 0.7, U=10, V=6, c=(0.0, -0.150, 0.044)), "skin", caster=False)
hpart("jaw", superellipsoid(0.258, 0.220, 0.136, 0.6, 0.75, U=18, V=8, c=(0.0, -0.076, -0.002)), "skin", group="jaw")
for _s, _n in ((1, "l"), (-1, "r")):
    hpart(f"tusk_{_n}", sweep([(_s * 0.080, -0.172, -0.016), (_s * 0.092, -0.192, 0.022), (_s * 0.100, -0.190, 0.062)],
                              lambda t: 0.021 * (1 - t) + 0.009, seg=6), "bone", group="tusk", caster=False)
    hpart(f"ear_{_n}", sweep([(_s * 0.080, 0.005, 0.085), (_s * 0.128, 0.022, 0.100), (_s * 0.160, 0.036, 0.122)],
                             lambda t: 0.042 * (1 - t) + 0.016, seg=8, flat=0.5), "skin", caster=False)
hpart("hair", merge(superellipsoid(0.150, 0.170, 0.070, c=(0.0, 0.015, 0.172)),
                    superellipsoid(0.100, 0.110, 0.050, c=(0.0, 0.055, 0.196))),
      "hair", group="hair", caster=False)
EYE_L, EYE_R = np.array([0.046, -0.150, 0.071]) * HS, np.array([-0.046, -0.150, 0.071]) * HS

# ---- arms (built hanging down -Z from the joint): long, thick, soft; fists like stones
_ua = tube([(0.050, 0.050, 0.050), (0.0, 0.118, 0.120), (-0.080, 0.116, 0.118), (-0.150, 0.098, 0.100), (-UA, 0.084, 0.086)],
           seg=16)
_fa = tube([(0.020, 0.076, 0.078), (-0.040, 0.096, 0.099), (-0.100, 0.096, 0.099), (-0.160, 0.080, 0.082), (-FA, 0.068, 0.070)],
           seg=16)
_fist = superellipsoid(0.172, 0.184, 0.170, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "skin", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "skin", group=f"arm_{_n}f", caster=False)
    part(f"fist_{_n}", _fist, "skin", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: short and thick; broad bare feet with three toes and cracked nails
_th = tube([(0.030, 0.084, 0.084), (0.0, 0.115, 0.119), (-0.075, 0.108, 0.112), (-TH, 0.086, 0.090)], seg=16)
_sh = tube([(0.025, 0.076, 0.080), (-0.030, 0.094, 0.100), (-0.090, 0.084, 0.088), (-SH, 0.072, 0.076)], seg=16)
_foot = merge(superellipsoid(0.165, 0.250, 0.098, 0.75, 0.85, U=12, V=6, c=(0.0, -0.030, 0.049)),
              *[superellipsoid(0.060, 0.085, 0.060, 0.8, 0.8, U=8, V=6, c=(_x, -0.165 + 0.012 * abs(_x) / 0.052, 0.031))
                for _x in (-0.054, 0.0, 0.054)])
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "skin", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "skin", group=f"shin_{_n}", caster=False)
    part(f"foot_{_n}", _foot, "skin", group=f"foot_{_n}", caster=False)

# ---- the club (origin = the right fist's grip, +Z towards the head): a length of trunk, thin where he
# holds it and swelling to a head as thick as his forearm; a knot or two, a rough iron band, a few studs
# (second brief: "a lot bigger": a real tree trunk, about his own height, the head near three times his forearm)
CLUB_BUTT, CLUB_TOP, HEAD_Z = float(arg("--butt", -0.130)), float(arg("--top", 0.740)), 0.610
CLUB_R = 0.148
_CK = (CLUB_TOP - 0.770)       # a longer or shorter club moves everything above the grip
_CLUB = [(CLUB_BUTT, 0.030, 0.030), (CLUB_BUTT + 0.018, 0.050, 0.050), (CLUB_BUTT + 0.050, 0.036, 0.036), (-0.030, 0.033, 0.033),
         (0.100, 0.035, 0.035, 0.003, 0.000), (0.220 + _CK, 0.046, 0.046, 0.008, 0.003), (0.340 + _CK, 0.070, 0.069, 0.007, -0.004),
         (0.450 + _CK, 0.104, 0.102, -0.003, 0.000), (0.550 + _CK, 0.134, 0.131, -0.005, 0.004), (0.640 + _CK, CLUB_R, 0.144, 0.000, 0.002),
         (0.715 + _CK, 0.132, 0.129, 0.000, 0.000), (0.755 + _CK, 0.098, 0.096, 0.000, 0.000), (CLUB_TOP, 0.050, 0.050, 0.000, 0.000)]
HEAD_Z += _CK
part("club", tube(_CLUB, seg=16, sub=3), "wood", group="club", caster=False, m="club")
KNOTS = (("knot_a", (0.104, -0.030, 0.515 + _CK)), ("knot_b", (-0.112, 0.080, 0.655 + _CK)))
for _nm, _c in KNOTS:
    part(_nm, superellipsoid(0.082, 0.082, 0.070, U=8, V=6, c=_c), "wood", group="club", caster=False, m="club")
part("band", tube([(0.372 + _CK, 0.084, 0.083, 0.006, -0.003), (0.400 + _CK, 0.094, 0.093, 0.003, -0.002), (0.428 + _CK, 0.103, 0.101, 0.000, -0.001)],
                  seg=16, sub=1, caps=(False, False)), "iron", group="club", center=axis_center, caster=False, m="club")
for _k, (_a, _z) in enumerate(((20, 0.570), (110, 0.650), (200, 0.565), (290, 0.655), (155, 0.500), (335, 0.505), (65, 0.720), (245, 0.715))):
    _z += _CK
    _r = float(np.interp(_z, [s[0] for s in _CLUB], [s[1] for s in _CLUB])) + 0.004
    part(f"stud_{_k}", superellipsoid(0.060, 0.060, 0.060, 0.8, 0.8, U=8, V=6,
                                      c=(_r * math.cos(math.radians(_a)), _r * math.sin(math.radians(_a)), _z)),
         "iron", group="club", caster=False, m="club")
PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("cranium", "brow", "hair")
BODY_GROUPS = np.array([g != "club" for g in GROUPS])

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
BODYV = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] != "club") for p in PARTS])    # every vertex but the club's
TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)
TP_SEED = np.array([hash1(7 + 3 * i) * 40.0 for i in range(len(PARTS))])       # so that no two limbs wear the same blotches
TP_TORSO = np.array([n in TORSO_N for n in TP_NAME])


def _h3(i, j, k):
    v = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


def noise3(P, cell):
    """Smooth value noise in [0, 1] over 3D points (a lattice of hashed values, blended)."""
    Q = P / cell
    I = np.floor(Q)
    Fr = Q - I
    Fr = Fr * Fr * (3 - 2 * Fr)
    out = np.zeros(len(P))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = ((Fr[:, 0] if dx else 1 - Fr[:, 0]) * (Fr[:, 1] if dy else 1 - Fr[:, 1]) * (Fr[:, 2] if dz else 1 - Fr[:, 2]))
                out += w * _h3(I[:, 0] + dx, I[:, 1] + dy, I[:, 2] + dz)
    return out


BLOTCH_CELL, BLOTCH_AT = float(arg("--blotch-cell", 0.13)), float(arg("--blotch", 0.74))


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    skin = reg == RI["skin"]
    names = TP_ARR[pidx]
    torso = TP_TORSO[pidx]
    # darker blotches and warts, everywhere but the face, the fists and the feet (the torso's parts share one field)
    seed = np.where(torso, 0.0, TP_SEED[pidx])
    nz = noise3(rest + seed[:, None], BLOTCH_CELL)
    plain = np.isin(names, ("jaw", "nose", "brow", "fist_r", "fist_l", "foot_r", "foot_l", "ear_l", "ear_r"))
    reg[skin & ~plain & (nz > BLOTCH_AT)] = RI["blotch"]
    # the furrow of the spine, the navel
    back = torso & (y > 0.04) & (reg != RI["rope"])
    reg[back & (np.abs(x) < 0.011) & (z > 0.53) & (z < 0.71)] = RI["crease"]
    reg[(names == "belly") & (np.abs(x) < 0.013) & (np.abs(z - 0.440) < 0.013) & (y < -0.22)] = RI["crease"]
    # the mouth: a dark line across the front of the jaw, from tusk to tusk
    reg[(names == "jaw") & (np.abs(x) < 0.082 * HS) & (y < -0.120 * HS) & (np.abs(z - (0.020 - 0.9 * x * x) * HS) < 0.0075 * HS)] = RI["crease"]
    for n_ in ("l", "r"):
        foot = names == f"foot_{n_}"
        reg[foot & (z < 0.018)] = RI["sole"]
        reg[foot & (y < -0.194 + 0.21 * np.abs(x)) & (z > 0.034)] = RI["nail"]       # three broad nails
    # the loincloth: a darker ragged edge, a patch
    kilt = (names == "kilt") & (reg == RI["cloth"])
    hz = HEM_TAB[(np.degrees(np.arctan2(x, -y)).astype(int)) % 360]
    reg[kilt & (z < hz + 0.026)] = RI["hem"]
    # the rope is twisted
    rope = names == "rope"
    reg[rope & (np.mod(np.arctan2(x, -y) * 7.0 / math.pi + z * 26.0, 1.0) < 0.42)] = RI["ropedk"]
    # the club: grain along it, a hide wrap where he holds it, the cut end
    club = (names == "club") | (names == "knot_a") | (names == "knot_b")
    ang = np.arctan2(y, x)
    reg[club & (z > 0.10) & (np.mod(ang * 2.5 / math.pi + 1.3 * np.sin(z * 9.0) * 0.15 + 0.07, 1.0) < 0.20) & (reg == RI["wood"])] = RI["grain"]
    reg[(names == "club") & (z > CLUB_BUTT + 0.060) & (z < 0.060) & (np.mod(z * 30.0 + ang * 0.5 / math.pi, 1.0) < 0.62)] = RI["wrap"]
    for nm_, c_ in KNOTS:
        d_ = np.sqrt((x - c_[0]) ** 2 + (y - c_[1]) ** 2 + (z - c_[2]) ** 2)
        rad = np.sqrt(c_[0] ** 2 + c_[1] ** 2)
        out_ = (x * c_[0] + y * c_[1]) / rad                   # how far out along the knot's own direction
        reg[(names == nm_) & (out_ > rad + 0.018)] = RI["grain"]     # the dark eye of the knot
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


# The pose channels are written for the club hand on +X and then mirrored whole (GRIP is -1 in
# every view: the club is in his RIGHT hand, always), so in channels() "+X" is his RIGHT.
GRIP = {0: -1, 45: -1, 90: -1, 135: -1, 180: -1, 225: -1, 270: -1, 315: -1}
# death: -1 falls on its back, +1 on its face. He always goes over backwards, away from whatever struck him:
# belly up he is a mound with a face, tusks and a loincloth; face down he was a featureless slab.
FALL = {0: -1, 45: -1, 90: -1, 135: -1, 180: -1, 225: -1, 270: -1, 315: -1}
# ... and as he goes over he turns (degrees about the vertical, at most a quarter turn) so that he comes to
# lie ACROSS the picture, never end-on to the camera: a mound with a head at one end and feet at the other.
TURN = {0: 90.0, 45: 45.0, 90: 0.0, 135: -45.0, 180: 90.0, 225: 45.0, 270: 0.0, 315: -45.0}
HEAD_SIDE = {0: -1.0, 45: -1.0, 90: -1.0, 135: -1.0, 180: 1.0, 225: 1.0, 270: 1.0, 315: 1.0}   # where his head ends up: -1 picture-left
SLIDE = {}                   # world x that centres the fallen body in the cell: measured, once the model can be posed
BACK = 0.30                  # the body comes to rest this far behind the ground row: the club lies in front of it
DROP_C = (0.0, 0.0)          # the fallen club's middle: this far towards his feet from the cell's centre; depth is set from the ground row
HUNCH_V = {d: HUNCH for d in GRIP}                  # one posture, whatever the view
# the head turns a little into the picture (towards the camera: to his right in the east views, to his left in the west)
HEAD_YAW = {0: 0.0, 45: -16.0, 90: -10.0, 135: -8.0, 180: 0.0, 225: 8.0, 270: 10.0, 315: 16.0}
HEAD_UP = 4.0                                       # the head's own tilt against the hunch (degrees, + = chin down)
# ---- THE CARRY. One 3D pose, set once in body space, the same in every view; only the camera turns.
#   G  the right fist (the club's grip)      A  the club's direction (butt -> head)
#   off_at  where the left fist hangs (pelvis space)
CARRIES = {
    # A: head DOWN, the head of the club on the ground outside his right foot, the fist on the grip above the hip
    1: dict(name="A head down, leant on", G=(0.450, -0.060, 0.518), A=(0.10, -0.08, -1.0), off_at=(-0.385, -0.070, 0.300)),
    # B: head UP, gripped low at his side, nearly upright, leaning a little out to his right
    2: dict(name="B head up, at his side", G=(0.430, -0.045, 0.340), A=(0.17, 0.03, 1.0), off_at=(-0.385, -0.070, 0.300)),
    # B2: head UP, the forearm brought forward, the club standing in front of the right shoulder
    3: dict(name="B2 head up, forearm forward", G=(0.390, -0.220, 0.430), A=(0.15, 0.06, 1.0), off_at=(-0.385, -0.070, 0.300)),
    # B3: head UP, the fist forward of the belly, the club's head beside his own and in front of it
    4: dict(name="B3 head up, held out in front", G=(0.365, -0.320, 0.430), A=(0.15, 0.00, 1.0), off_at=(-0.385, -0.070, 0.300)),
    # B4: head UP, at his side and a little behind it, the fist at belly height; nearly upright, leaning out and a touch back
    5: dict(name="B4 head up, at his side, a little back", G=(0.490, 0.060, 0.345), A=(0.19, 0.12, 1.0), off_at=(-0.400, -0.070, 0.300)),
    # A2: head DOWN in front of his right foot, leant on like a cane, the fist on the grip at chest height
    6: dict(name="A2 head down, in front, like a cane", G=(0.400, -0.200, 0.600), A=(0.06, -0.04, -0.50), off_at=(-0.400, -0.070, 0.300)),
    7: dict(name="A3 head down, wider", G=(0.420, -0.160, 0.590), A=(0.10, -0.07, -0.50), off_at=(-0.400, -0.070, 0.300)),
    # ---- second brief: ON HIS RIGHT SHOULDER. The fist in front of the right chest, the shaft across the top of
    # the shoulder, the head behind and above it, up and back and a little out. pole = where the elbow points.
    8: dict(name="S1 on the shoulder, 42 up, 14 out", G=(0.260, -0.200, 0.705), A=(0.18, 0.72, 0.67), off_at=(-0.400, -0.070, 0.300), pole=(0.30, -0.25, -1.0)),
    9: dict(name="S2 on the shoulder, 50 up, 28 out", G=(0.235, -0.180, 0.690), A=(0.30, 0.57, 0.766), off_at=(-0.400, -0.070, 0.300), pole=(0.30, -0.25, -1.0)),
    10: dict(name="S3 on the shoulder, 57 up, 15 out", G=(0.265, -0.150, 0.640), A=(0.15, 0.52, 0.84), off_at=(-0.400, -0.070, 0.300), pole=(0.30, -0.25, -1.0)),
    11: dict(name="S4 on the shoulder, 54 up, 20 out", G=(0.262, -0.155, 0.645), A=(0.201, 0.552, 0.809), off_at=(-0.400, -0.070, 0.300), pole=(0.30, -0.25, -1.0)),
    12: dict(name="S5 on the shoulder, 48 up, 24 out", G=(0.250, -0.175, 0.670), A=(0.272, 0.611, 0.743), off_at=(-0.400, -0.070, 0.300), pole=(0.30, -0.25, -1.0)),
}
CARRY = int(arg("--carry", 11))          # CHOSEN
G0 = A0 = OFF0 = POLE0 = None
S2 = -0.105                                         # the left fist closes this far along the club from the right (towards the butt)


def set_carry(n):
    global CARRY, G0, A0, OFF0, POLE0
    c = CARRIES[n]
    CARRY = n
    POLE0 = c.get("pole")
    G0, A0 = np.array(c["G"], dtype=float), unitv(c["A"])
    OFF0 = np.array(c["off_at"], dtype=float)


set_carry(CARRY)
BASE_YAW = 5.0                                       # (mirrored: he is turned 5 degrees to his own right)
# x, y, z, toe-out, pitch (club side, other side): after the mirror the LEFT foot stands forward, as a right-hander's does
FEET0 = ((0.178, 0.030, 0.0, 24.0, 0.0), (-0.178, -0.090, 0.0, -24.0, 0.0))
FREE_R, FREE_L = np.array([-0.330, -0.060, 0.330]), np.array([0.330, -0.060, 0.330])
E_REF = np.array([0.0, -1.0, 0.0])                   # which way the club's knots face: forward, as near as the club's direction allows


def club_E(A):
    A_ = unitv(A)
    e = E_REF - A_ * float(E_REF @ A_)
    if np.linalg.norm(e) < 0.2:
        e = np.array([0.0, 0.0, 1.0]) - A_ * float(A_[2])
    return unitv(e)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=BASE_YAW, pitch=0.0, roll=0.0,                 # torso, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head, on top of the torso
        belly=(0.0, 0.0, 0.0),                                       # the belly against the torso: x, y (units), z (px)
        G=G0.copy(), A=A0.copy(), E=None, main=1, gs=0.0,            # club: grip, direction, knot side
        off=0.0, off_at=OFF0.copy(), s2=S2,                          # the left hand: 0 hangs at off_at, 1 on the club
        feet=FEET0, sway=(0.0, 0.0), flut=(0.0, 0.0), flap=0.0,      # loincloth
        elbow=0.25,                                                  # how far the elbows stand out (the IK pole's sideways part)
        pole=POLE0,                                                  # the club arm's elbow: (out, back, up), or None for the default
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, slide=0.0, ride=0.0, yaw0=BASE_YAW, drop_side=1.0, turn=0.0,
        flash=0, motes=0.0, blink=0, trail=0, tip=None, club_low=0)


# ---- the walk: a slow, heavy waddle. Its first frame IS the still: the left foot has just come down in
# front (where the still has it), the right is planted behind and about to lift; every other channel is
# written so that it is zero on frame 0.
DUTY = 0.625
STRIDE = (FEET0[0][1] - FEET0[1][1]) / 0.8          # so that the planted feet of frame 0 are the still's
WALK_Y0 = FEET0[1][1] + STRIDE / 2
W_BOB = [0, 1, 2, 0, 0, 1, 2, 0]                     # px: heaved up over each step, and dropped on to it
W_BELLY = [0, -1, -1, 1, 0, -1, -1, 1]               # px: the belly a frame behind the body
STEP_UP = 0.050


def foot_path(p, x, toe):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and stamped down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), STEP_UP * math.sin(math.pi * t) ** 0.8, toe, 14.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


YAW_AWAY = float(arg("--yaw-away", 1.0))       # the sign of the torso's turn that takes the club shoulder BACK
# ---- the smash, frame by frame (channel space: the club hand on +X; the whole is then mirrored).
# Third brief: ONE hand. He lifts the club a little off his shoulder (its head always ABOVE the fist, tipping
# back no more than 17 degrees past the carry), then it pivots forward about the fist like a hammer: up,
# over and down in one plane along his facing line, to hit the ground in front of his right foot. The left
# arm never touches it: it comes forward as he rears and goes back as the blow falls.
# The feet never move. bz px, by units (+ = the hips sit back), belly = (y units, z px).
# THE FIT. The cell ends 7 rows under his feet and 36 columns from his middle. SLAM: per view, how far in
# front of his middle the end of the club lands (his toes are at 0.28) and where the fist stops (y); the
# fist's height follows from the club's length. Side on and from behind the cell's side is the limit; facing
# the camera (s) and in se, where his right side is the near one, its bottom is, so there the blow lands
# nearer and the fist stops higher. One motion otherwise.
SLAM_L = CLUB_TOP - 0.030                      # grip -> the middle of the club's end
SLAM_X = 0.200                                 # in front of his right foot
SLAM = {d: (-0.720, -0.090) for d in GRIP}
SLAM[0] = (-0.530, 0.150)
SLAM[45] = (-0.580, 0.080)
if arg("--slam"):
    for it_ in arg("--slam").split(";"):
        SLAM[int(it_.split(":")[0])] = (float(it_.split(":")[1]), float(it_.split(":")[2]))
_CARRY_POLE = (0.30, -0.25, -1.0)


def _back(el, az=20.0):
    """The club's direction when it points up and back over the shoulder: el above the horizontal, az out."""
    e_, a_ = math.radians(el), math.radians(az)
    return (math.cos(e_) * math.sin(a_), math.cos(e_) * math.cos(a_), math.sin(e_))


ATT = [
    None,
    # 1 the lift begins: the fist rises, the club tips back a little; the left arm starts forward
    dict(bz=-1, by=0.010, pitch=-3, yaw=YAW_AWAY * 5, roll=1, h_pitch=-1, G=(0.268, -0.150, 0.695), A=_back(47.0, 16.0),
         belly=(0.0, 0), pole=_CARRY_POLE, L=(-0.400, -0.150, 0.320)),
    # 2 the top of it: up on his legs, leaning back and twisted away, weight on his heels; the fist at head height,
    # the club 17 degrees further back than he carries it, its head still above the fist
    dict(bz=0, by=0.025, pitch=-6, yaw=YAW_AWAY * 8, roll=2, h_pitch=-5, G=(0.275, -0.135, 0.735), A=_back(39.0, 11.0),
         belly=(0.0, 1), pole=(0.55, -0.30, -0.80), L=(-0.380, -0.250, 0.400)),
    # 3 THE SMASH: the club comes over the top about his fist and its head hits the ground in front of his right
    # foot; he drops over it: knees bent, back rounded, head down, the left arm thrown back
    dict(bz=-5, by=0.045, pitch=26, yaw=-YAW_AWAY * 8, roll=-2, h_pitch=18, G=(0.310, 0.0, 0.0), tip=(SLAM_X, 0.0, 0.085),
         belly=(-0.018, 1), pole=(0.25, 1.00, -0.50), L=(-0.420, 0.170, 0.360), flash=1, trail=1),
    # 4 held on the ground: he settles a pixel, the belly lands, the dust is at its biggest
    dict(bz=-6, by=0.050, pitch=28, yaw=-YAW_AWAY * 9, roll=-2, h_pitch=20, G=(0.310, 0.0, 0.0), tip=(SLAM_X, 0.0, 0.072),
         belly=(-0.022, -1), pole=(0.25, 1.00, -0.50), L=(-0.420, 0.190, 0.350), flash=2),
    # 5 he starts to haul it up, the same hand: the head comes off the ground
    dict(bz=-3, by=0.030, pitch=14, yaw=-YAW_AWAY * 4, roll=-1, h_pitch=8, G=(0.300, -0.040, 0.500), A=(-0.10, -0.92, -0.38),
         belly=(-0.008, 0), pole=(0.35, 1.00, -0.50), L=(-0.410, 0.060, 0.320), flash=3),
    # 6 up and back towards the shoulder
    dict(bz=-1, by=0.010, pitch=2, yaw=YAW_AWAY * 2, roll=1, h_pitch=-2, G=(0.265, -0.160, 0.660), A=(0.17, 0.20, 0.965),
         belly=(0.0, 1), pole=_CARRY_POLE),
    None,     # 7 = the carry, exactly
]


# The carry is ONE pose; a view may turn the club about the upright by a few degrees (never more than 10) where
# the camera would otherwise look straight down its length. + = further out from his head.
CARRY_NUDGE = {180: 10.0}
if arg("--nudge"):
    CARRY_NUDGE = {int(it_.split(":")[0]): float(it_.split(":")[1]) for it_ in arg("--nudge").split(";") if it_}


def channels(anim, f, view_deg):
    C = base_pose()
    A0 = rot("z", -CARRY_NUDGE.get(view_deg, 0.0)) @ C["A"]
    C["A"] = A0.copy()
    f = int(f) % FRAMES
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # heavy breathing: the chest and shoulders heave up a pixel; the head and the belly follow a frame late.
        # The club does not float: the fist stays where it is and the arm takes up the breath.
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        late = [0, 0, 0, 1, 1, 1, 1, 0][f]
        C.update(t_up=up, h_up=late - up, pitch=-1.6 * (1 - c) / 2, h_pitch=1.5 * math.sin(ph) * (1 - c) / 2,
                 belly=(0.0, -0.014 * late, late - up), off_at=OFF0 + (0.0, 0.0, px_up(late) * 0.7),
                 G=G0 + (0.0, 0.0, px_up(up)),                    # the club rides the breathing shoulder
                 sway=(0.004 * s, 0.0), flut=(0.003 * (1 - c), ph))
    elif anim == "walk":
        bob, lag = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        fr = foot_path(f / FRAMES + 0.5, FEET0[0][0], FEET0[0][3])        # the club-side (right) foot lands on 4
        fl = foot_path(f / FRAMES, FEET0[1][0], FEET0[1][3])              # the left foot lands on 0
        fwd = (1 - c) / 2                                                 # 0 on frame 0, 1 on frame 4
        # the club bounces on his shoulder a frame behind his step, and rolls a little with his weight
        Aw = rot("y", -2.0 * s) @ rot("x", 3.0 * (bob - lag)) @ A0
        C.update(b=(-0.034 * s, 0.0, px_up(bob)), p_roll=2.5 * s, p_yaw=4.0 * s,
                 yaw=BASE_YAW - 3.0 * s, pitch=2.0 * (1 - math.cos(2 * ph)) / 2, roll=-4.0 * s,
                 h_up=lag - bob, h_roll=2.0 * s, h_pitch=1.5 * math.sin(2 * ph),
                 belly=(0.010 * s, 0.0, W_BELLY[f]),
                 G=G0 + (-0.034 * s, 0.0, px_up(lag)), A=Aw,
                 off_at=OFF0 + (0.0, -0.080 * fwd, px_up(lag) + 0.012 * fwd),
                 feet=(fr, fl), sway=(0.012 * s, 0.0), flut=(0.006 * (1 - math.cos(2 * ph)) / 2, 2 * ph),
                 flap=0.022 * math.sin(2 * ph))
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends in the carry itself
            return channels("idle", 0, view_deg)
        k = ATT[f]
        Gk = np.array(k["G"], dtype=float)
        if "tip" in k:                 # the club's head is ON THE GROUND at this view's spot: the grip is set from it
            Tk = np.array([k["tip"][0], SLAM[view_deg][0] + k["tip"][1], k["tip"][2]])
            Gk[1] += SLAM[view_deg][1]
            dxy = float(np.hypot(*(Tk[:2] - Gk[:2])))
            Gk[2] = Tk[2] + math.sqrt(max(SLAM_L ** 2 - dxy ** 2, 0.01))
            Ak = Tk - Gk
        else:
            Ak = np.array(k["A"], dtype=float)
        C.update(b=(0.0, k["by"], px_up(k["bz"])), pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"],
                 h_pitch=k.get("h_pitch", 0.0), h_yaw=k.get("h_yaw", 0.0), h_roll=k.get("h_roll", 0.0),
                 G=Gk, A=unitv(Ak), trail=k.get("trail", 0), off=k.get("off", 0.0),
                 off_at=np.array(k.get("L", OFF0), dtype=float), belly=(0.0, k["belly"][0], k["belly"][1]),
                 elbow=k.get("elbow", 0.25), pole=k.get("pole"), club_low=1,
                 flash=k.get("flash", 0), motes=k.get("motes", 0.0), tip=(Tk if "tip" in k else None),
                 sway=(0.0, 0.02 * k["pitch"] / 25.0), flut=(0.005, ph * 2), flap=-0.03 * k["pitch"] / 25.0)
    elif anim == "death":
        # struck (1), the knees go (2), he topples (3, 4), hits the ground (5), lies still (6, 7)
        if f == 0:
            return channels("idle", 0, view_deg)
        i = f
        fd = FALL[view_deg]                                     # -1: onto his back, +1: onto his face
        fall = [0, 0, 0.14, 0.46, 0.86, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        if fd < 0:
            fr_, fl_ = np.array([-0.520, 0.060, 0.570]), np.array([0.490, 0.060, 0.750])
            feet = ((0.178 + 0.03 * lie, 0.030 - 0.05 * lie, 0.0, 24.0 + 20.0 * lie, 0.0),
                    (-0.178 - 0.02 * lie, -0.090 - 0.05 * lie, 0.14 * lie, -24.0 - 10.0 * lie, 0.0))
        else:
            fr_, fl_ = np.array([-0.440, -0.200, 0.850]), np.array([0.490, -0.150, 0.590])
            feet = ((0.175, 0.020, 0.0, 34.0 * lie + 14, 0.0), (-0.165, 0.000, 0.0, -14.0 - 20 * lie, 0.0))
        C.update(fall=fall * fd, slide=SLIDE.get(view_deg, 0.0), ride=1.0, drop_side=HEAD_SIDE[view_deg], turn=TURN[view_deg],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -3, -3, 0, 0, 0, 0][i])),
                 pitch=[0, 12, 6, 0, 0, 0, 0, 0][i] * fd - HUNCH * lie * (1.0 if fd < 0 else 0.5),
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i], yaw=BASE_YAW * (1 - lie),
                 h_pitch=[0, 18, 10, 6, 0, 0, 0, 0][i] * fd + (-12.0 * lie if fd < 0 else 0.0),
                 h_yaw=(26.0 if fd < 0 else 48.0) * lie, h_roll=8.0 * lie,
                 belly=(0.0, 0.0, [0, 1, 1, 0, 0, -1, 0, 0][i]),
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet,
                 flut=(0.006 if i < 6 else 0.0, ph * 2 if i < 6 else 0.0), blink=1 if i >= 3 else 0)   # 6 and 7: he lies still
    if C["E"] is None:
        C["E"] = club_E(C["A"])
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
    if C["tip"] is not None:
        D["tip"] = mx(C["tip"])
    D["belly"] = tuple(mx(C["belly"]))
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


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    if GRIP[view_deg] < 0:
        C = mirror(C)
    ROOT = R4(rot("z", view_deg))
    Ri = ROOT[:3, :3].T
    hunch = HUNCH_V[view_deg]
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + hunch, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + HEAD_YAW[view_deg] * (1.0 - abs(C["fall"])), C["h_pitch"] - hunch + HEAD_UP, C["h_roll"])))
    bl = C["belly"]
    M = {"B": B, "P": Pm, "H": H, "BELLY": B @ T((bl[0], bl[1], px_up(bl[2])))}

    # ---- the club, and the hands on it
    G, A, E = np.array(C["G"], dtype=float) + (0, 0, LIFT), unitv(C["A"]), np.array(C["E"], dtype=float)
    if C["ride"] > 0:        # the club goes where the torso goes (the carry is written for the torso at rest)
        Brest = T((0, 0, LIFT + Z_WAIST)) @ R4(ypr(C["yaw0"], HUNCH, 0.0)) @ T((0, 0, -Z_WAIST))
        Dm = B @ np.linalg.inv(Brest)
        G, A, E = lerp(G, xform(Dm, G), C["ride"]), unitv(lerp(A, Dm[:3, :3] @ A, C["ride"])), unitv(lerp(E, Dm[:3, :3] @ E, C["ride"]))
    mn, of = ("l", "r") if C["main"] > 0 else ("r", "l")
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    LMAX = UA + FA + FIST - 0.004
    Tt = None if C["tip"] is None else np.array(C["tip"], dtype=float)
    for _ in range(4 if Tt is None else 24):       # the club comes to the hands: pull it in until the arms reach
        if Tt is not None:   # the slam: its head stays where it struck the ground, and the club turns about that
            G = Tt + unitv(G - Tt) * SLAM_L
            A = unitv(Tt - G)
            E = club_E(A)
        fix = np.zeros(3)
        for n_, pt, w_ in ((mn, G, 1.0), (of, G + A * C["s2"], 1.0 if C["off"] > 0.9 else 0.0)):
            d = pt - sho[n_]
            L = float(np.linalg.norm(d))
            if L > LMAX:
                fix -= w_ * d / L * (L - LMAX)
        if np.linalg.norm(fix) < 1e-5:
            break
        if np.linalg.norm(fix) > 0.02 and C["free"] == 0 and Tt is None and (anim, f, view_deg) not in REACH_WARN:
            REACH_WARN.append((anim, f, view_deg))
            print(f"[ogre] note: {anim} {f} view {view_deg}: the club was pulled in {np.linalg.norm(fix):.3f} to reach")
        G = G + fix
    if Tt is not None:
        G = Tt + unitv(G - Tt) * SLAM_L
        A = unitv(Tt - G)
        E = club_E(A)
    hand = {mn: G, of: lerp(xform(Pm, np.array(C["off_at"])), G + A * C["s2"], ease(C["off"]))}
    O = G - A * C["gs"]      # the club's own origin: the fist closes at gs along it
    if C["drop"] > 0:        # the club leaves the hand, turns over and lies beside the body
        t = ease(C["drop"])
        hs = C["drop_side"]                         # the picture side his head comes to lie on: the club's head points to his feet
        Ad_w = unitv((-hs * 1.0, -0.06, 0.14))
        y_c = -2.0 * (BOT_ROW - 0.05 - AY) / S_PX + 0.27 * CLUB_R + 0.045   # so that its near side just rests on the ground row
        mid = np.array([-hs * DROP_C[0], y_c + DROP_C[1], 0.092])
        Gd = Ri @ (mid - Ad_w * (CLUB_BUTT + CLUB_TOP) / 2)
        Ad = Ri @ Ad_w
        O = lerp(O, Gd, t) + (0, 0, 0.16 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ad, t ** 1.3) + (0, 0, 0.30 * math.sin(math.pi * t)))
        E = unitv(lerp(E, (0.0, 0.0, 1.0), t))
        E = unitv(E - A * float(E @ A))
    M["club"] = T(O) @ R4(aim((0, 0, 1), (0, -1, 0), A, E))
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    on_haft, wrist = {}, {}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = B[:3, :3] @ np.array([sgn * C["elbow"], 0.55, -0.35])
        if n_ == mn and C["pole"] is not None and C["free"] < 0.5:
            pole = B[:3, :3] @ (np.array(C["pole"], dtype=float) * (sgn, 1, 1))
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd, ref=A if (n_ == mn or C["off"] > 0.5) and C["free"] < 0.5 else (0, -1, 0.3))
        t_ = min(max(float((Hd - O) @ A), CLUB_BUTT), CLUB_TOP)     # the fist's centre against the club
        on_haft[n_] = float(np.linalg.norm(Hd - (O + A * t_))) < 0.035 and t_ < 0.12
        wrist[n_] = math.degrees(math.acos(max(-1.0, min(1.0, float(unitv(Hd - El) @ A)))))    # forearm against the club: 0 = one line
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
    if fall != 0:            # the whole body goes over, about its heels (or its toes)
        fd = 1.0 if fall > 0 else -1.0
        ang = 90.0 * ease(min(abs(fall), 1.0)) + (4.0 if abs(fall) > 1.0 else 0.0)
        piv = np.array([0.0, -0.20 if fd > 0 else 0.16, 0.0])
        Fa = (R4(rot("z", C["turn"] * ease(min(abs(fall), 1.0))))
              @ T(piv + (0, fd * 0.30 * ease(min(abs(fall), 1.0)), 0)) @ R4(rot("x", fd * ang)) @ T(-piv))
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
        isbody = GROUPS[p["group"]] != "club"
        if fall != 0 and isbody:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        elif not isbody:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
        body[p["off"]:p["off"] + len(p["V"])] = isbody
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if C["club_low"]:        # the slam: the club comes down in FRONT of his feet, which is below them in the picture
        over[~body] = 1.0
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
    CLM = ROOT @ M["club"]
    trail = []
    if C["trail"]:           # where the head of the club has just been: from the top of the swing down to the blow
        C2 = channels(anim, f - 1, view_deg)
        if GRIP[view_deg] < 0:
            C2 = mirror(C2)
        for t in np.linspace(0.22, 0.90, 17):
            bul = 1.0 if C["trail"] == 1 else 0.35           # the blow comes over the top; the heave only lifts
            At = unitv(lerp(unitv(C2["A"]), unitv(C["A"]), t) + np.array([0.0, -0.9, 0.9]) * math.sin(math.pi * t) * bul)
            Gt = lerp(C2["G"], C["G"], t) + (0, 0, LIFT) + (0.0, 0.0, 0.10 * math.sin(math.pi * t) * bul)
            trail.append(xform(ROOT, Gt + At * (HEAD_Z + 0.06)))
    return dict(view=view_deg, trail=trail, W=W, C=C, HB=HB, BB=BB, PB=PB, CLM=CLM, M={k: ROOT @ v for k, v in M.items()}, on_haft=on_haft,
                eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]), head=xform(CLM, (0.0, 0.0, CLUB_TOP + 0.01)), wrist=wrist,
                fist_z=float(xform(CLM, (0.0, 0.0, 0.0))[2]))


# ---- the fit: in the se still the top of the head lands on row TOP_ROW + 1 and the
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
for _d in GRIP:              # centre each fallen body in its cell
    SLIDE[_d] = 0.0
    _x = pose("death", FRAMES - 1, _d)["W"][BODYV][:, 0]
    SLIDE[_d] = -float(_x.min() + _x.max()) / 2
print(f"[ogre] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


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
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.040)
    _gap(f"hand_{_s}", "club", 9.0)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    _gap("torso", f"arm_{_s}u", 0.035)
    _gap("torso", f"arm_{_s}f", 0.035)
    _gap("torso", f"hand_{_s}", 0.028)        # a fist held against the belly must still read as a fist
for _a, _b in (("head", "tusk"), ("jaw", "tusk"), ("head", "hair"), ):
    _gap(_a, _b, 9.0)
_gap("pelvis", "torso", 0.030, both=False)   # the belly hangs over the loincloth: the line is its underside
_gap("torso", "pelvis", 0.045, both=False)
_gap("pelvis", "trophy", 0.012, both=False)
_gap("head", "jaw", 0.016, both=False)       # the far side is the face: the line is the mouth
_gap("jaw", "head", 9.0, both=False)
_gap("torso", "head", 0.030)
_gap("torso", "jaw", 0.030)
_gap("torso", "hair", 0.020)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_CLUB = GROUPS.index("club")


def fx_layer(P, B=None, solid=None):
    """The slam's mark, on the GROUND where the head of the club lands (so it is a flat ellipse in this camera,
    and whatever stands in front of a point of it hides that point): a burst of dust and grit (frame 3), at its
    widest with stone chips thrown up and cracks running out from the head (4), thinning (5).
    -> int8 map: 0 nothing, 1 dust, 2 dim dust, 3 warm white, 4 stone chip / crack."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    k = C["flash"]
    if not k:
        return out
    Rw = rot("z", P["view"])
    fw, lt = Rw @ np.array([0.0, -1.0, 0.0]), Rw @ np.array([1.0, 0.0, 0.0])
    c0 = np.array(P["head"], dtype=float)
    c0[2] = 0.0

    def put(r, ang, z, t, tol=0.04):
        a = math.radians(ang)
        p = c0 + r * (math.cos(a) * fw + math.sin(a) * lt) + (0.0, 0.0, z)
        x_, y_ = project(p)
        x, y = int(math.floor(x_)), int(math.floor(y_))
        if not (3 <= x < CELL - 3 and 3 <= y <= BOT_ROW + 6):
            return
        if solid is not None and solid[y, x] and (6.0 - p @ VIEW) > B["dep"][y, x] - tol:
            return                      # behind his feet, or behind the club
        out[y, x] = max(out[y, x], t) if t != 4 else 4

    if k == 1:
        for i in range(12):
            put(0.150 + 0.030 * hash1(i + 3), i * 30 + 8, 0.0, 1 if i % 3 else 3)
        for i in range(6):
            put(0.085, i * 60 + 20, 0.01, 3)
        for i, (r, a, z) in enumerate(((0.22, 35, 0.09), (0.20, 150, 0.12), (0.24, 250, 0.08), (0.21, 320, 0.13))):
            put(r, a, z, 4)
    elif k == 2:
        for i in range(18):
            put(0.290 + 0.035 * hash1(i + 11), i * 20 + 5, 0.0, 1 if i % 2 else 2)
        for i in range(14):
            put(0.400 + 0.060 * hash1(i + 71), i * 26 + 9, 0.0, 2 if i % 3 else 1)
        for i in range(8):
            put(0.180 + 0.020 * hash1(i + 31), i * 45 + 17, 0.0, 3 if i % 4 == 0 else 2)
        for a0, r1, bend in ((-52, 0.40, 9), (12, 0.36, -8), (71, 0.42, 7), (160, 0.34, -6), (-118, 0.36, 8)):     # cracks, running out from the head
            for r in np.arange(0.12, r1, 0.022):
                put(r, a0 + bend * (r - 0.12) / 0.2, 0.0, 4)
        for i, (r, a, z) in enumerate(((0.34, 25, 0.16), (0.30, 130, 0.22), (0.38, 215, 0.14), (0.33, 300, 0.20), (0.44, 80, 0.10),
                                       (0.46, 270, 0.12))):
            put(r, a, z, 4 if i % 2 == 0 else 1)
        for sgn in (-1, 1):                                            # grit thrown out and up to either side
            for r, a, z in ((0.46, 84, 0.02), (0.56, 96, 0.02), (0.64, 88, 0.04), (0.60, 100, 0.16), (0.68, 80, 0.10), (0.72, 94, 0.22),
                            (0.52, 108, 0.10), (0.58, 116, 0.20), (0.66, 106, 0.30), (0.50, 72, 0.14), (0.62, 122, 0.08)):
                put(r, sgn * a, z, 1 if r < 0.62 else 2)
    else:
        for i in range(10):
            put(0.385 + 0.045 * hash1(i + 51), i * 36 + 12, 0.0, 2)
        for a0, r1, bend in ((-52, 0.25, 9), (12, 0.23, -8), (71, 0.26, 7)):
            for r in np.arange(0.13, r1, 0.03):
                put(r, a0 + bend * (r - 0.12) / 0.2, 0.0, 4)
        for r, a, z in ((0.42, 40, 0.05), (0.40, 230, 0.06), (0.60, 90, 0.03), (0.60, -90, 0.03)):
            put(r, a, z, 2)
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
    # a blotch is a patch, not a speck: one alone goes back to plain skin
    bl_ = r == RI["blotch"]
    r = np.where(bl_ & (sum(shifted(bl_, dy, dx, False).astype(int) for dy, dx in N4) == 0), RI["skin"], r)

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
    line &= reg != RI["bone"]              # tusks and teeth are too small to give up pixels
    img[line] = C_OUT

    def seen(pt, tol=0.035):
        """Projected pixel of a world point, or None if something stands in front of it."""
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (3 < ix < CELL - 4 and 3 < iy < CELL - 4) or not solid[iy, ix]:
            return None
        return (ix, iy) if (6.0 - pt @ VIEW) < B["dep"][iy, ix] + tol else None

    # ---- the eyes: two small pale points deep under the brow, a rigid pair on one row
    eyes_px = []
    if P["head_fwd"] @ VIEW > -0.05 and not C["blink"]:
        pts = project(np.array(P["eyes"]))
        iy = int(math.floor(pts[:, 1].mean()))
        for ex_, _ in pts:
            ix = int(math.floor(ex_))
            for dy, dx in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)):
                x_, y_ = ix + dx, iy + dy
                if 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] == RI["socket"]:
                    if all(abs(x_ - q[0]) > 1 for q in eyes_px):
                        eyes_px.append((x_, y_))
                    break
        for x_, y_ in eyes_px:
            img[y_, x_] = C_EYE

    # ---- the swing's smear behind the figure; the outline over everything; the burst of the blow on top
    fl = fx_layer(P, B, solid)
    ringm = ~solid & grow(solid)
    sm = np.zeros(solid.shape, dtype=np.int8)
    if P["trail"]:
        pts = project(np.array(P["trail"]))
        n_ = len(pts)
        cut_ = 0
        for i_ in range(n_ - 1):
            for u_ in np.linspace(0, 1, 6):
                x_, y_ = pts[i_] * (1 - u_) + pts[i_ + 1] * u_
                age = (i_ + u_) / (n_ - 1)             # 0 old ... 1 at the club
                for w_ in range(3 if age > 0.70 else 2 if age > 0.35 else 1):
                    xi, yi = int(math.floor(x_)) + (w_ if P["view"] in LEFT else -w_), int(math.floor(y_))   # thicker behind the head
                    if 3 <= xi < CELL - 3 and 3 <= yi < BOT_ROW:
                        sm[yi, xi] = max(sm[yi, xi], 3 if age > 0.75 else 2 if age > 0.40 else 1)
                    else:
                        cut_ += 1
        sm[solid | ringm] = 0
        if int((sm > 0).sum()) < (9 if P["C"]["trail"] == 1 else 14) or (P["C"]["trail"] == 2 and cut_):
            sm[:] = 0                      # a stub of a smear, or one the cell cuts in two, is only dirt
    for k_ in (1, 2, 3):
        img[sm == k_] = C_TRAIL[k_ - 1]
    img[ringm] = C_OUT
    for k, name in ((1, "dust"), (2, "dim"), (3, "core"), (4, "chip")):
        img[fl == k] = C_FX[name]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 4.0, sm[..., None] / 3.0], -1)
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



# ------------------------------------------------- phase 1: the carry options --
def still_of(deg):
    """The idle's first frame in one view, seated on the ground row -> (index image, pose)."""
    global AY
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][BODYV] @ UPV).min())
    P = pose("idle", 0, deg)
    img, _, _ = shade(cast(P["W"]), P, None)
    return img, P


if OPTIONS:      # every carry candidate as eight stills (compass order: n ne e se s sw w nw), 4x on dark, 4x on sand, and 1x
    which = [int(x) for x in arg("--options-of", ",".join(str(k) for k in sorted(CARRIES))).split(",")]
    order = [("n", 180), ("ne", 135), ("e", 90), ("se", 45), ("s", 0), ("sw", 315), ("w", 270), ("nw", 225)]
    rows4, rows1 = [], []
    for n in which:
        set_carry(n)
        got, lens_ = [], {}
        for dn, deg in order:
            img, P = still_of(deg)
            got.append(to_rgba(img))
            b_, t_ = project(xform(P["CLM"], (0.0, 0.0, CLUB_BUTT))), project(xform(P["CLM"], (0.0, 0.0, CLUB_TOP)))
            lens_[dn] = float(np.linalg.norm(t_ - b_))
            ys, xs = np.nonzero(img >= 0)
            vis = int(((cast(P["W"])["grp"] == G_CLUB) & (img >= 0)).sum())
            print(f"[options] {n} {CARRIES[n]['name']:28s} {dn:>2}: club {'LEFT ' if (b_[0] + t_[0]) / 2 < AX else 'RIGHT'} of centre, "
                  f"drawn {lens_[dn]:.1f} px long, {vis} px of it showing; cell rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
        print(f"[options] {n}: drawn length shortest/longest = {100 * min(lens_.values()) / max(lens_.values()):.0f} percent")
        for bg in (BG_DARK, BG_SAND):
            rows4.append(big(np.concatenate([flat(c, bg)[6:78, 4:76] for c in got], 1), 4))
        rows1.append(np.concatenate([flat(c, BG_DARK)[6:78, 4:76] for c in got], 1))
        save_rgba(os.path.join(VIEWS, f"opt_{n}.png"), np.concatenate(rows4[-2:], 0))
    save_rgba(os.path.join(OUT, "options.png"), np.concatenate(rows4, 0))
    save_rgba(os.path.join(VIEWS, "options_1x.png"), np.concatenate(rows1, 0))
    print(f"[options] wrote {os.path.join(OUT, 'options.png')} in {time.time() - T0:.0f}s")
    sys.exit(0)

# -------------------------------------------------------------------- render --
cells, refs, bodyrows, bodycols, hands, club_ax, club_dip, feetcols, pelvis_x, raw_diff = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
slam, fist_h = {}, {}
pose_diff = {}
AY_FIT, AY_VIEW = AY, {}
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
            hands[(dname, anim, f)] = P["on_haft"]
            club_ax[(dname, anim, f)] = (project(xform(P["CLM"], (0.0, 0.0, CLUB_BUTT))), project(xform(P["CLM"], (0.0, 0.0, CLUB_TOP))))
            club_dip[(dname, anim, f)] = -math.degrees(math.asin(max(-1.0, min(1.0, float(P["CLM"][2, 2])))))
            if anim == "attack":
                fist_h[f] = (float(P["fist_z"]) * S_PX, float(P["head"][2]) * S_PX, -club_dip[(dname, anim, f)])
                fw_ = rot("z", deg) @ np.array([0.0, -1.0, 0.0])
                low_ = P["W"][BODYV][P["W"][BODYV][:, 2] < 0.10]
                slam[(dname, f)] = (float(P["head"] @ fw_ - (low_ @ fw_).max()) * S_PX, project(P["head"]), float(P["head"][2]) * S_PX,
                                    P["wrist"]["r"], P["wrist"]["l"])
            pelvis_x[(dname, anim, f)] = float(project(xform(P["PB"], (0.0, 0.0, Z_HIP)))[0])
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                bodym = state["solid"] & (bufs[f][0]["grp"] != G_CLUB)
                rows_ = np.nonzero(bodym.any(1))[0]
                cols_ = np.nonzero(bodym.any(0))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                bodycols[(dname, anim, f)] = (int(cols_.min()) - 1, int(cols_.max()) + 1)
                fc_ = np.nonzero((state["solid"] & _FEET_G[bufs[f][0]["grp"]]).any(0))[0]
                feetcols[(dname, anim, f)] = (int(fc_.min()), int(fc_.max())) if len(fc_) else (-1, -1)
                if "--dbg" in ARGV and anim == "idle" and f == 0:
                    g_ = bufs[f][0]["grp"]
                    d_ = to_rgba(cells[(dname, anim, f)]).copy()
                    for gn_, col_ in (("hand_r", (255, 0, 255, 255)), ("hand_l", (255, 255, 0, 255)), ("club", (0, 255, 255, 255))):
                        d_[(g_ == GROUPS.index(gn_)) & state["solid"]] = col_
                    save_rgba(os.path.join(VIEWS, f"dbg_{dname}.png"), big(flat(d_, BG_DARK), 6))
    print(f"[ogre] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The walk, the attack and the death begin, and the attack ends, on the still: those frames ARE the idle's
# first frame, pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel;
# raw_diff keeps how many pixels the walk's own first frame differed by before this, for the report).
if not QUICK:
    for dname, _ in DIRS:
        if (dname, "idle", 0) in cells:
            for anim, f in (("walk", 0), ("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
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
print(f"[ogre] colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"[ogre] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[ogre] alpha values in the cells: {alphas}")
CURRENT = {"se": ((26, 72), (23, 61)), "ne": ((26, 72), (19, 55))}     # the sprite the game has now: rows, columns (measured)
for d_, _ in DIRS:
    if (d_, "idle", 0) not in cells:
        continue
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    bl_, br_ = bodycols[(d_, "idle", 0)]
    im = cells[(d_, "idle", 0)]
    ys, xs = np.nonzero(im >= 0)
    cu_ = CURRENT.get(d_)
    print(f"[ogre] {d_:>2} still: body (no club) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px, cols {bl_}..{br_} = {br_ - bl_ + 1} px; "
          f"with the club rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}"
          + (f"; the current sprite: rows {cu_[0][0]}..{cu_[0][1]} = {cu_[0][1] - cu_[0][0] + 1}, cols {cu_[1][0]}..{cu_[1][1]} = {cu_[1][1] - cu_[1][0] + 1}" if cu_ else ""))
# ---- the club in the still: which side of the picture, how long it draws, how it leans
lens_ = {}
for dname, _ in DIRS:
    if (dname, "idle", 0) in club_ax:
        b_, t_ = club_ax[(dname, "idle", 0)]
        lens_[dname] = float(np.linalg.norm(t_ - b_))
        mid = (b_ + t_) / 2
        print(f"[club] {dname:>2} still: {'LEFT' if mid[0] < AX else 'RIGHT'} of the centre line by {abs(mid[0] - AX):.0f} px; "
              f"drawn length {lens_[dname]:.1f} px; leans {math.degrees(math.atan2(t_[0] - b_[0], b_[1] - t_[1])):+.0f} deg from upright "
              f"(+ = to the picture's right)")
if lens_:
    print(f"[club] drawn length: shortest {min(lens_.values()):.1f} px ({min(lens_, key=lens_.get)}), longest {max(lens_.values()):.1f} px "
          f"({max(lens_, key=lens_.get)}): {100 * min(lens_.values()) / max(lens_.values()):.0f} percent")
# ---- handedness: which fist is closed on the club, frame by frame (R right only, B both, L LEFT ONLY, - neither)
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
        print(f"[hands] {dname:>2} {anim:6s} {row}")
print(f"[hands] frames where the right fist is NOT on the club outside the death: {bad_hand}")
# ---- the smash: the club's angle below the horizontal on frames 2..6, the feet and the body's centre
for dname, _ in DIRS:
    if (dname, "attack", 3) not in club_dip:
        continue
    print(f"[smash] {dname:>2}: club below horizontal, deg: " + "  ".join(f"f{f} {club_dip[(dname, 'attack', f)]:+.1f}" for f in (2, 3, 4, 5, 6))
          + "; feet cols (frame: left..right) " + " ".join(f"{f}:{feetcols[(dname, 'attack', f)][0]}..{feetcols[(dname, 'attack', f)][1]}" for f in range(FRAMES))
          + "; pelvis x, px from the centre line: " + " ".join(f"{pelvis_x[(dname, 'attack', f)] - AX:+.1f}" for f in range(FRAMES)))
    a_, (px_, py_), hz_, wr_, wl_ = slam[(dname, 3)]
    ims_ = [cells[(dname, "attack", f)] for f in range(FRAMES)]
    lo_ = max(int(np.nonzero(im >= 0)[0].max()) for im in ims_)
    mg_ = [min(int(np.nonzero(im >= 0)[1].min()) for im in ims_), min(CELL - 1 - int(np.nonzero(im >= 0)[1].max()) for im in ims_),
           min(int(np.nonzero(im >= 0)[0].min()) for im in ims_)]
    print(f"[slam]  {dname:>2}: the end of the club lands {a_:.1f} px of ground in front of his toes (drawn at col {px_:.0f}, row {py_:.0f}; its middle {hz_:.1f} px off the ground);"
          f" forearm against the club at the blow: right {wr_:.0f}, left {wl_:.0f} deg (0 = one line); lowest row used in the attack {lo_}, row 79 {'EMPTY' if lo_ < 79 else 'USED'};"
          f" smallest margins L {mg_[0]} R {mg_[1]} T {mg_[2]}")
if fist_h:
    print("[lift] last view rendered; px above the ground, frame: fist / end of the club / club's angle above the horizontal: "
          + "  ".join(f"{f}: {fist_h[f][0]:.0f} / {fist_h[f][1]:.0f} / {fist_h[f][2]:+.0f}" for f in sorted(fist_h))
          + f"; the head is above the fist on frames 0-2: {all(fist_h[f][1] > fist_h[f][0] for f in (0, 1, 2) if f in fist_h)}")
# ---- no popping: does each clip start (and the attack end) on the still, pixel for pixel?
for dname, _ in DIRS:
    if QUICK or (dname, "idle", 0) not in cells:
        continue
    st = cells[(dname, "idle", 0)]
    bits = []
    for anim, f in (("walk", 0), ("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
        if (dname, anim, f) in cells:
            bits.append(f"{anim} {f}: {int((cells[(dname, anim, f)] != st).sum())}")
    if (dname, "death", FRAMES - 1) in cells:
        bits.append(f"death 6 vs 7: {int((cells[(dname, 'death', FRAMES - 2)] != cells[(dname, 'death', FRAMES - 1)]).sum())}")
    print(f"[pop] {dname:>2}: pixels that differ from the still -- " + ", ".join(bits)
          + (f"; (the walk's own frame 0: the posed model is within {pose_diff.get(dname, -1):.3f} px of the still's everywhere; shaded after walk 7"
             f" instead of after idle 7 it differed in {raw_diff.get((dname, 'walk'), 0)} array cells before it was made the still itself)" if (dname, 'walk') in raw_diff else ""))
worst, worst_d = (99, None), (99, None)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim == "attack" and m < worst[0]:
        worst = (int(m), f"{dname} frame {f}")
    if anim == "death" and m < worst_d[0]:
        worst_d = (int(m), f"{dname} frame {f}")
    if m < 3 or ys.max() > (BOT_ROW + 6 if anim == "attack" else BOT_ROW) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[ogre] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("walk", "attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[ogre] {dname} {anim} margins  " + "  ".join(ms))
if worst[1]:
    print(f"[ogre] smallest cell margin (left, right, top) in the attack: {worst[0]} px ({worst[1]})")
if worst_d[1]:
    print(f"[ogre] smallest cell margin (left, right, top) in the death: {worst_d[0]} px ({worst_d[1]})")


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
            bgm = (c[:, int(AX), :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 4 == 0)
            c[bgm, int(AX), :3] = (70, 70, 80)             # the centre line, dotted, behind the figure
            fr.append(c[2:78, 0:80])
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}_{half}.png"), np.concatenate([big(c, 4) for c in sl], 1))

have = lambda d: (d, "idle", 0) in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]


def ground(b_, bg, gl):
    """One dotted ground line on a band of cells."""
    free_ = (b_[..., :3] == np.array(hex_rgb(bg), np.uint8)).all(-1)
    b_[gl, free_[gl], :3] = (90, 90, 100) if bg == BG_DARK else (140, 118, 82)
    return b_


if all(have(d) for d in COMPASS):
    # eight.png: every still, in compass order, on dark and on sand, one ground line each
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[1:78, 6:74] for d in COMPASS], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 1), 4))
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    # ... and at the size the game shows them
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[1:78, 6:74] for d in COMPASS], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se") and have("ne"):
    # compare.png: the sprite the game has now, then the new one, for se and ne; on dark and on sand
    cur = [load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")]
    new = [to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")]
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(c, bg)[8:78, 6:74] for c in (cur[0], new[0], cur[1], new[1])], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 8), 4))
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "compare_1x.png"), np.concatenate(
        [np.concatenate([flat(c, bg)[8:78, 6:74] for c in (cur[0], new[0], cur[1], new[1])], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    # lineup.png: beside the approved units' se stills (read from their own out folders; never written)
    bs = os.path.abspath(os.path.join(HERE, ".."))
    line_ = [("orc", os.path.join(bs, "orc", "true", "out", "orc_se.png")), ("ogre", None),
             ("knight", os.path.join(bs, "knight2", "out_true", "knight_se.png")),
             ("necromancer", os.path.join(bs, "necromancer", "out", "necromancer_se.png")),
             ("rogue", os.path.join(bs, "rogues", "out", "rogue", "rogue_se.png"))]
    got_ = [(n_, to_rgba(cells[("se", "idle", 0)]) if p_ is None else load_rgba(p_)) for n_, p_ in line_ if p_ is None or os.path.exists(p_)]
    print("[ogre] lineup:", ", ".join(n_ for n_, _ in got_))
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(c, bg)[2:78, 8:76] for _, c in got_], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 2), 4))
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "lineup_1x.png"), np.concatenate(
        [np.concatenate([flat(c, bg)[2:78, 8:76] for _, c in got_], 1) for bg in (BG_DARK, BG_SAND)], 0))
if "death" in done_anims and all(have(d) for d in COMPASS):
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "death", FRAMES - 1)]), bg)[24:78, :] for d in COMPASS], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 24), 3))
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

# club_compare.png: the eight stills and attack frames 2-4 of every view; the club at his side and the level
# chop (BEFORE, read from out_before_shoulder) above the club on his shoulder and the ground slam (AFTER).
_F35 = {"A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "E": "111100110100111", "F": "111100110100100",
        "I": "111010010010111", "K": "101110100110101", "L": "100100100100111", "N": "101111111101101", "O": "111101101101111",
        "R": "110101110101101", "S": "011100010001110", "T": "111010010010010", "W": "101101111111101", "2": "110001010100111",
        "3": "110001010001110", "4": "101101111001001", " ": "000000000000000"}


def text35(canvas, x, y, s, rgb):
    for ch in s.upper():
        g = _F35.get(ch, _F35[" "])
        for i_, b_ in enumerate(g):
            if b_ == "1":
                canvas[y + i_ // 3, x + i_ % 3, :3] = rgb
        x += 4


_before = os.path.join(HERE, "out_before_shoulder")
if "attack" in done_anims and all(have(d) for d in COMPASS) and os.path.isdir(_before):
    ORDER = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
    LW, HH = 26, 9
    blocks = []
    for title, src in (("BEFORE", "old"), ("AFTER", "new")):
        blk = np.zeros((HH * 2 + 4 * CELL, LW + 8 * CELL, 4), np.uint8)
        blk[..., :3] = hex_rgb(BG_DARK)
        blk[..., 3] = 255
        text35(blk, 2, 2, title, (255, 240, 196) if src == "new" else (168, 158, 127))
        for ci, d in enumerate(ORDER):
            text35(blk, LW + ci * CELL + 36, HH + 2, d, (222, 212, 180))
            if src == "old":
                st_ = load_rgba(os.path.join(_before, f"{UNIT}_{d}.png"))
                at_ = load_rgba(os.path.join(_before, f"{UNIT}_{d}_attack.png"))
                row_ = [st_] + [at_[:, f * CELL:(f + 1) * CELL] for f in (2, 3, 4)]
            else:
                row_ = [to_rgba(cells[(d, "idle", 0)])] + [to_rgba(cells[(d, "attack", f)]) for f in (2, 3, 4)]
            for ri, c in enumerate(row_):
                y0, x0 = HH * 2 + ri * CELL, LW + ci * CELL
                blk[y0:y0 + CELL, x0:x0 + CELL] = flat(c, BG_DARK)
                free_ = (blk[y0 + BOT_ROW + 1, x0:x0 + CELL, :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 2 == 0)
                blk[y0 + BOT_ROW + 1, x0:x0 + CELL][free_, :3] = (90, 90, 100)
        for ri, lab in enumerate(("STILL", "ATK 2", "ATK 3", "ATK 4")):
            text35(blk, 2, HH * 2 + ri * CELL + 36, lab, (222, 212, 180))
        blocks.append(blk)
    save_rgba(os.path.join(OUT, "club_compare.png"), big(np.concatenate(blocks, 0), 4))
    print("[ogre] club_compare.png: BEFORE (out_before_shoulder) above, AFTER below; stills and attack frames 2-4, 4x")

# onehand_compare.png: attack frames 0-5 of every view; the two-handed heave (BEFORE, read from
# out_before_onehand) above the one-handed hammer blow (AFTER).
_F35.update({"0": "111101101101111", "1": "010110010010111", "5": "111100110001110"})
_before1 = os.path.join(HERE, "out_before_onehand")
if "attack" in done_anims and all(have(d) for d in COMPASS) and os.path.isdir(_before1):
    ORDER = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
    LW, HH, FR = 26, 9, (0, 1, 2, 3, 4, 5)
    blocks = []
    for title, src in (("BEFORE", "old"), ("AFTER", "new")):
        blk = np.zeros((HH * 2 + len(FR) * CELL, LW + 8 * CELL, 4), np.uint8)
        blk[..., :3] = hex_rgb(BG_DARK)
        blk[..., 3] = 255
        text35(blk, 2, 2, title, (255, 240, 196) if src == "new" else (168, 158, 127))
        for ci, d in enumerate(ORDER):
            text35(blk, LW + ci * CELL + 36, HH + 2, d, (222, 212, 180))
            if src == "old":
                at_ = load_rgba(os.path.join(_before1, f"{UNIT}_{d}_attack.png"))
                row_ = [at_[:, f * CELL:(f + 1) * CELL] for f in FR]
            else:
                row_ = [to_rgba(cells[(d, "attack", f)]) for f in FR]
            for ri, c in enumerate(row_):
                y0, x0 = HH * 2 + ri * CELL, LW + ci * CELL
                blk[y0:y0 + CELL, x0:x0 + CELL] = flat(c, BG_DARK)
                free_ = (blk[y0 + BOT_ROW + 1, x0:x0 + CELL, :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 2 == 0)
                blk[y0 + BOT_ROW + 1, x0:x0 + CELL][free_, :3] = (90, 90, 100)
        for ri, f in enumerate(FR):
            text35(blk, 2, HH * 2 + ri * CELL + 36, f"ATK {f}", (222, 212, 180))
        blocks.append(blk)
    save_rgba(os.path.join(OUT, "onehand_compare.png"), big(np.concatenate(blocks, 0), 4))
    print("[ogre] onehand_compare.png: BEFORE (out_before_onehand) above, AFTER below; attack frames 0-5, 4x")

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.join(HERE, "gif.cjs")
    for what, cmd in (
            ("all.gif", ["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                         "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT]),
            ("attack.gif", ["node", gif_, os.path.join(OUT, "attack.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=4",
                            "--bg=" + BG_DARK, "--dirs=nw,n,ne,w,-,e,sw,s,se", "--anims=attack", "--grid=3", OUT])):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            print(f"[ogre] {what}:", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(f"[ogre] {what} failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "ogre.blend"))
    print("[ogre] wrote", os.path.join(OUT, "ogre.blend"))
print(f"[ogre] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
