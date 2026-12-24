"""The Slime Knight (slime_knight): a suit of the knights' plate that ooze wears.

Built on the knight family's body (a copy of ../knight2/knight.py: same build, proportions, upright
carry, walk and level cut) and drawn the same way: numpy meshes posed by matrices, ray-cast through the
80x80 cell with a BVH, the picture decided per pixel in palette colours. No render engine.

What is his own:
  - green plate (the old sprite's greens), a grey steel helm closed over a dark visor with two small
    green lights in it, a pale plume, a green heater with a pale cross;
  - nobody inside: neck, upper arms, hips, the tabs, the backs of the knees, the crooks of the elbows
    and a seam across his middle are wet gel (the unit's data colours), with a gloss; where a plate
    is open (collar, cuffs, boot tops) it shows a dark hollow;
  - the idle: the pauldrons shift a pixel as the ooze moves, the lights in the visor dim once, a drop
    falls from the sword hand and later one from the shield arm;
  - the death: the gel pours out, the plates come apart and clatter into a heap laid out per view
    (HEAP, mirrored for the views that face left by LS), three gouts fly off along the kit's fling
    angles, a puddle spreads; the corpse is the empty heap in its puddle, inside the cell.

Run (headless):  blender -b --factory-startup -P slime_knight.py -- [options]      (or: bash run.sh [options])
  --out DIR        where to write (default out/slime_knight)
  --dirs s,se      only these views          --anims idle,death   only these clips
  --quick          stills only               --no-gif             skip all.gif
  --top N          helm-top row (29)         --ss N               rays per pixel side (4)
  --ramp a,b,c     plate shade,base,light    --deepc hex          plate's deepest tone
  --plate ...      the plate's tone steps    --steel ...          the helm's
  --gloss x        where the gel glints      --slit z             height of the visor slit
  --seam x         width of the gel seam on the plackart
  --probe          print where the parts land  --blend            save the posed model as a .blend
A partial run (--quick, --dirs, --anims) skips the checks that need every file.

Writes the 48 game files, plus compare.png, eight.png, lineup.png, corpses.png, all.gif and _views/.
The blob he bursts into is ./blob.py (see BLOB-NOTES.md).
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
HANDS = arg("--hands", "true")
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", "slime_knight")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
BLENDER_PIX = os.path.join(PIX, "blender")
LINEUP = [os.path.join(BLENDER_PIX, f"{n_}_se.png") for n_ in ("knight", "aegis_knight", "holy_knight", "warrior")]      # the family he stands beside (lineup.png); read only
BLOB_SE = os.path.join(HERE, "out", "slime_squire", "slime_squire_se.png")      # his own blob (blob.py), when it has been built
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "slime_knight"
if HANDS != "true":
    sys.exit("[slime] only --hands true is built: the sword in his right hand in all eight views")

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = int(arg("--top", 29)), 72  # the current Slime Knight's helm top (outline row: 29 in se, 28 in ne; its plume rises to 22) and feet
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}                # all eight are rendered: a mirrored view would swap his hands
LEFT = (225, 270, 315)     # the views in which he faces the picture's left
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([float(v) for v in arg("--key", "-0.60,-0.35,0.72").split(",")]); KEY /= np.linalg.norm(KEY)   # key: upper left, in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. The plate, the plume, the shield and the steel are the
# current Slime Knight's own colours; the ooze is the unit's own pair from src/data/units.ts (#2b9d54, #a7f3c0) and the
# two greens of his Slime Blob (#3ec46f, #c9f9d8: blob.py), so that the blobs are plainly what was inside him.
OUTLINE = "1d1c00"       # the roster's rule: the darkest shade of the unit's own hue (the current Slime Knight's olive-black)
P_SH, P_BASE, P_LT = arg("--ramp", "406c0e,73b342,bbd87a").split(",")      # the plate's shade, base and light
P_DEEP = arg("--deepc", "354b00")                                           # plate turned right away from the light, and its seams
OOZE = ("008623", "2b9d54", "3ec46f", "a7f3c0", "c9f9d8")                   # deep, body (the unit's colour), light, shine (the unit's accent), gloss
RAMPS = {  # shadow, base, light, highlight, rim
    "steel":   (P_SH, P_BASE, P_LT, P_LT, OOZE[4]),                    # THE PLATE: bright slime-green
    "scuff":   (P_SH, P_SH, P_BASE, P_LT, P_LT),                       # a tone under the plate it is scratched into
    "groove":  (P_DEEP, P_SH, P_SH, P_BASE, P_BASE),                   # the line between two lames
    "iron":    ("4a4f5c", "667080", "8d97a6", "b4bdc9", "dde3ec"),     # the helm: grey steel, as the current sprite's
    "mail":    ("0d0b12", "17141f", "241f2e", "241f2e", "241f2e"),     # the hollow inside a plate: there is no man in there
    "ooze":    OOZE,                                                   # the gel at the joints, and what runs out of him
    "puddle":  (OOZE[0], OOZE[1], OOZE[2], OOZE[2], OOZE[2]),          # what is left of him on the ground: flat, so lit by its edge only
    "gloss":   (OOZE[3],) * 5,                                         # the wet shine on it
    "visor":   ("0d0b12", "0d0b12", "0d0b12", "17141f", "17141f"),     # the slit of the closed helm
    "gold":    ("5b3f26", "7d5a36", "a37c4c", "a37c4c", "a37c4c"),     # brass: the buckle, the guard and the pommel only
    "plume":   (P_BASE, P_LT, P_LT, "ded4b4", "ded4b4"),               # the pale yellow-green plume
    "blue":    (P_DEEP, "008623", "008623", "2b9d54", "2b9d54"),       # the shield's face: deep green
    "bluedk":  ("1d1c00", P_DEEP, P_DEEP, "008623", "008623"),         # scratches in it
    "cross":   (P_BASE, P_LT, P_LT, OOZE[4], OOZE[4]),                 # the pale cross
    "shback":  ("1d1c00", P_DEEP, P_SH, P_SH, P_SH),
    "leather": ("17141f", "3a2718", "5b3f26", "5b3f26", "5b3f26"),
    "blade":   ("4a4f5c", "667080", "8d97a6", "b4bdc9", "dde3ec"),
    "edge":    ("8d97a6", "b4bdc9", "dde3ec", "dde3ec", "dde3ec"),
    "rim":     ("332c3f", "4a4f5c", "667080", "8d97a6", "b4bdc9"),     # the shield's iron rim, worn dark
    "sole":    ("17141f", "241f2e", "241f2e", "241f2e", "241f2e"),
}
FX = {"dark": OOZE[2], "mid": OOZE[3], "core": "dde3ec"}      # the glint where the cut lands: caustic
TRAIL = (OOZE[1], OOZE[1], OOZE[2], OOZE[3], OOZE[4])        # the smear of the cut, thin and dark to broad and bright: the acid on the blade
NEW_COLOURS = set()
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_LINE = ci("17141f")     # the line where one plate stands in front of another: the roster's shared near-black, as in the base knight's joints
C_FX = {k: ci(v) for k, v in FX.items()}
C_TRAIL = [ci(c_) for c_ in TRAIL]

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("steel",   "steel",   1.0,  0.05, 0.48, 0.92, int(arg("--rimtone", 2)), True),
    ("scuff",   "scuff",   1.3,  0.05, 0.48, 0.92, -1, True),
    ("groove",  "groove",  1.5,  0.00, 9.0, 9.0, -1, False),
    ("iron",    "iron",    1.0,  0.05, 0.48, 0.92, 3, True),
    ("mail",    "mail",    0.9,  0.00, 0.60, 9.0, -1, False),
    ("ooze",    "ooze",    1.25, -0.10, 0.55, 0.88, 2, False),
    ("puddle",  "puddle",  0.8, -0.20, 0.80, 9.0, -1, False),
    ("gloss",   "gloss",   1.6,  0.0, 9.0, 9.0, -1, False),
    ("visor",   "visor",   1.6,  0.30, 9.0, 9.0, -1, False),
    ("gold",    "gold",    1.5, -0.05, 0.66, 9.0, -1, False),
    ("plume",   "plume",   1.2,  0.08, 0.64, 0.95, -1, False),
    ("blue",    "blue",    1.0, -0.10, 9.0, 0.90, -1, False),
    ("bluedk",  "bluedk",  1.4,  0.12, 9.0, 9.0, -1, False),
    ("cross",   "cross",   1.5, -0.20, 9.0, 0.95, -1, False),
    ("shback",  "shback",  1.0, -0.30, 0.70, 9.0, -1, False),
    ("leather", "leather", 1.3, -0.05, 0.50, 9.0, -1, False),
    ("blade",   "blade",   1.3,  0.10, 0.72, 0.93, -1, False),
    ("edge",    "edge",    1.5, -0.30, 0.50, 9.0, -1, False),
    ("rim",     "rim",     1.3, -0.05, 0.45, 0.85, 3, False),
    ("sole",    "sole",    1.0,  0.0, 9.0, 9.0, -1, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_T2 = np.array([r[5] for r in REGIONS])
REG_RIM = np.array([r[6] for r in REGIONS])
REG_CAST = np.array([r[7] for r in REGIONS])
_ST = [float(v) for v in arg("--steel", "0.30,0.60,0.84,0.97,0.25,9,0.25").split(",")]     # (for trying tones: t0, t1, t2, glint, gradient, seam gap, deep)
_ST += [9.0] * (7 - len(_ST))
DEEP = _ST[6]              # plate this far of N.L under its shade tone (turned right away from the light, or in a cast shadow) goes to its region's deep colour (REG_DEEPC)
for _r in ("steel", "scuff", "iron"):
    REG_T0[RI[_r]], REG_T1[RI[_r]], REG_T2[RI[_r]] = _ST[0], _ST[1], _ST[2]
_PT = [float(v) for v in arg("--plate", "0.40,0.74,9,0.97").split(",")]      # the green plate's own steps: shade | base | light, and its glint
for _r in ("steel", "scuff"):
    REG_T0[RI[_r]], REG_T1[RI[_r]], REG_T2[RI[_r]] = _PT[0], _PT[1], _PT[2]
REG_SPEC = np.array([_PT[3] if r[0] == "steel" else _ST[3] if r[0] == "iron" else float(arg("--gloss", 0.80)) if r[0] == "ooze" else 9.0 for r in REGIONS])     # N.L above which plate throws a hard glint (ramp[4])
# The pixel roster's convention for plate: every piece is lighter at its top and darker at its foot.
# How much the height within its own part (0 foot .. 1 top) adds to N.L:
REG_GRAD = np.array([_ST[4] if r[0] in ("steel", "scuff", "iron") else 0.0 for r in REGIONS])
# Seen from behind he is in his own shadow, as the base knight's back is: plate drops by this much of N.L per view
REG_EXPO = np.array([1.0 if r[0] in ("steel", "scuff", "iron", "blade") else 0.0 for r in REGIONS])
VIEW_EXPO = {0: 0.0, 45: 0.0, 90: 0.0, 135: -0.05, 180: -0.05, 225: -0.05, 270: 0.0, 315: 0.0}
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
# the edge of one plate lying on another, and plate turned right away from the light: the plate's own dark (grey for the helm)
REG_SEAMC = np.array([ci("332c3f") if r[0] == "iron" else ci(P_DEEP) for r in REGIONS])
REG_DEEPC = np.array([ci("453f52") if r[0] == "iron" else ci(P_DEEP) for r in REGIONS])
SEAM_GAP = _ST[5]          # how far the nearer plate must stand proud (model units; a pixel is about 0.02)
PLATE = np.array([r[0] in ("steel", "scuff", "iron") for r in REGIONS])
FLAT = np.array([False for r in REGIONS])
C_EYES = [ci(c_) for c_ in ("17141f", OOZE[2], OOZE[3], OOZE[4])]      # the ooze behind the visor: out, low, lit, flaring
C_OOZE = [ci(c_) for c_ in OOZE]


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
GROUPS = ["", "pelvis", "torso", "head", "plume", "pauld_r", "pauld_l", "cloth",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "sword", "shield", "goo"]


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


# --- proportions: the roster's build (a big head, about three heads tall), upright and
# broad: a short barrel of a cuirass, big pauldrons, thick short limbs in plate.
Z_HIP, Z_WAIST = 0.408, 0.465
HUNCH = 3.0                               # degrees the torso leans forward at rest
NECK = np.array([0.0, -0.005, 0.700])     # the head's pivot, torso space
SHO = np.array([0.192, 0.000, 0.640])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.104, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.150, 0.140, 0.035        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.173, 0.178                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.075])     # the ankle, in the foot's own frame

# ---- the cuirass: narrow at the waist, a globe of a chest
TORSO = [(0.445, 0.132, 0.110, 0.0, 0.000), (0.485, 0.130, 0.108, 0.0, -0.002), (0.540, 0.166, 0.138, 0.0, -0.016),
         (0.605, 0.184, 0.150, 0.0, -0.020), (0.658, 0.166, 0.128, 0.0, -0.006), (0.705, 0.092, 0.088, 0.0, 0.000)]
part("cuirass", tube([s + (2.3,) for s in TORSO], seg=32), "steel", group="torso", m="B", caster=False)
# the plackart: a lame round the waist, standing a little proud of the breastplate, rising to a point in front
PLK_NU = 40


def plackart_fn(u, v):
    a = 2 * math.pi * u
    top = 0.506 + 0.028 * max(0.0, math.cos(a)) ** 3
    z = 0.458 + (top - 0.458) * v
    k = 1.0 + 0.060 * (1.0 - v) + 0.035
    rx = float(np.interp(z, [s[0] for s in TORSO], [s[1] for s in TORSO])) * k
    ry = float(np.interp(z, [s[0] for s in TORSO], [s[2] for s in TORSO])) * k
    cy = float(np.interp(z, [s[0] for s in TORSO], [s[4] for s in TORSO]))
    e = 2.0 / 2.3
    return (rx * _pw(math.sin(a), e), cy - ry * _pw(math.cos(a), e), z)


part("plackart", band(plackart_fn, PLK_NU, 3), "steel", group="torso", center=axis_center, m="B", caster=False)
for _sx in (1.0, -1.0):      # the shoulder blades of the backplate
    part("blade_" + ("l" if _sx > 0 else "r"), superellipsoid(0.120, 0.060, 0.120, 0.9, 0.9, U=12, V=8, c=(_sx * 0.078, 0.100, 0.600)),
         "steel", group="torso", m="B", caster=False)
part("gorget", tube([(0.672, 0.118, 0.108), (0.704, 0.102, 0.096), (0.736, 0.108, 0.102)], seg=20, sub=2), "ooze", group="torso",
     m="B", caster=False)

# ---- pauldrons: a big shell on each shoulder
PA_L = SHO + (0.030, 0.0, 0.028)
PA_R = PA_L * (-1, 1, 1)
for _n, _c in (("l", PA_L), ("r", PA_R)):
    part(f"pauldron_{_n}", superellipsoid(0.184, 0.214, 0.136, 0.75, 0.85, U=18, V=10, c=tuple(_c)), "steel", group=f"pauld_{_n}",
         m="B")

# ---- hips: mail under a belt and a fauld of two lames, longer over each thigh (the tassets)
part("hips", superellipsoid(0.300, 0.236, 0.170, c=(0.0, 0.0, 0.388)), "ooze", group="pelvis", m="P")
part("belt", tube([(0.440, 0.148, 0.124), (0.458, 0.156, 0.131), (0.476, 0.148, 0.124)], seg=28, sub=1,
                  caps=(False, False)), "leather", group="pelvis", center=axis_center, m="P")
FA_NU, FA_NV = 56, 6
FA_TOP = 0.452


def fauld_hem(a):
    d = (math.degrees(a) + 180) % 360 - 180            # 0 = front
    front = max(0.0, 1.0 - (abs(abs(d) - 40) / 30.0) ** 2)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 70.0) ** 2)
    return 0.366 - 0.052 * front + 0.016 * back


def fauld_r(v):
    return 0.150 + 0.044 * v ** 0.9, 0.124 + 0.046 * v ** 0.9


def fauld_fn(u, v):
    a = 2 * math.pi * u
    z = FA_TOP - (FA_TOP - fauld_hem(a)) * v
    rx, ry = fauld_r(v)
    return (rx * math.sin(a), -ry * math.cos(a), z)


part("fauld", band(fauld_fn, FA_NU, FA_NV), "steel", "mail", group="pelvis", center=axis_center, m="P")

# ---- a little blue cloth from under the belt, front and back, with a gold hem
TAB_TOP, TAB_BOT, TAB_W = 0.448, 0.326, 0.046


def tab_fn(sign):
    def fn(u, v):
        z = TAB_TOP - (TAB_TOP - TAB_BOT) * v
        vf = min((FA_TOP - z) / (FA_TOP - fauld_hem(0.0 if sign < 0 else math.pi)), 1.0)
        return ((2 * u - 1) * TAB_W * (1.0 + 0.10 * v), sign * (fauld_r(max(vf, 0.0))[1] + 0.014), z)
    return fn


TAB_NU, TAB_NV = 6, 8
P_TABF = part("tab_f", grid(tab_fn(-1.0), TAB_NU, TAB_NV), "ooze", "ooze", group="cloth", center=lambda p: (p[0], 1.0, p[2]),
              m="P", caster=False)
P_TABB = part("tab_b", grid(tab_fn(1.0), TAB_NU, TAB_NV), "ooze", "ooze", group="cloth", center=lambda p: (p[0], -1.0, p[2]),
              m="P", caster=False)
TAB_V = np.array([j / TAB_NV for j in range(TAB_NV + 1) for _ in range(TAB_NU + 1)])

# ---- the helm (origin = the neck pivot): a closed dome, a visor that juts a little under the eye slit
HELM_C = np.array([0.0, -0.008, 0.112])
HELM_S = (0.280, 0.292, 0.268)
part("helm", superellipsoid(HELM_S[0], HELM_S[1], HELM_S[2], 0.85, 0.90, U=24, V=14, c=tuple(HELM_C)), "iron", group="head", m="H")
# CLOSED, and nobody in it: the eye slit and the breath under it are one T of darkness painted on the helm (decals()),
# and the ooze looks out of the slit: two points of light (shade(), C["eyes"]).
SLIT_X, SLIT_Z = 0.088, (float(arg("--slit", 0.154)), float(arg("--slit", 0.154)) + 0.040)      # (the camera looks down on him: the slit sits high on the helm to show at its middle)
BREATH_X, BREATH_Z = 0.016, 0.070
HELM_BAND = 0.046           # (head space) below this the helm is a band of darker iron
EYES = [np.array([sx * 0.044, HELM_C[1] - HELM_S[1] / 2 + 0.012, 0.5 * (SLIT_Z[0] + SLIT_Z[1])]) for sx in (-1.0, 1.0)]
# the plume: horsehair from the crown, up, back and down
_PLUME = catmull([(0.0, 0.020, 0.226), (0.0, 0.034, 0.300), (0.0, 0.092, 0.348), (0.0, 0.168, 0.342), (0.0, 0.222, 0.306),
                  (0.0, 0.240, 0.262)], 3)
P_PLUME = part("plume", sweep(_PLUME, lambda t: 0.034 + 0.046 * math.sin(math.pi * min(t * 1.25, 1.0)) ** 0.8 * (1 - 0.40 * t),
                              seg=8, up=(1, 0, 0), flat=0.80), "plume", group="plume", m="H", caster=False)
_pn = len(_PLUME)
PL_T = np.array([i / (_pn - 1) for i in range(_pn) for _ in range(8)] + [0.0, 1.0])

# ---- arms (built hanging down -Z from the joint): rerebrace, couter, vambrace, gauntlet
_ua = tube([(0.030, 0.036, 0.036), (0.0, 0.054, 0.056), (-0.080, 0.050, 0.052), (-UA, 0.046, 0.048)], seg=16)
_fa = tube([(0.015, 0.048, 0.050), (-0.040, 0.063, 0.066), (-0.100, 0.057, 0.060), (-FA, 0.050, 0.052)], seg=16)
_couter = superellipsoid(0.118, 0.124, 0.094, 0.8, 0.8, U=12, V=8, c=(0.0, 0.012, 0.0))
_fist = superellipsoid(0.112, 0.118, 0.112, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "ooze", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "steel", group=f"arm_{_n}f", caster=False)
    part(f"couter_{_n}", _couter, "steel", group=f"arm_{_n}f", caster=False, m=f"fa_{_n}")
    part(f"fist_{_n}", _fist, "steel", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: cuisse, poleyn, greave, sabaton
_th = tube([(0.030, 0.054, 0.058), (0.0, 0.070, 0.080), (-0.080, 0.065, 0.074), (-TH, 0.056, 0.062)], seg=16)
_sh = tube([(0.020, 0.052, 0.058), (-0.040, 0.062, 0.072), (-0.110, 0.054, 0.062), (-SH, 0.048, 0.054)], seg=16)
_poleyn = superellipsoid(0.120, 0.116, 0.104, 0.8, 0.8, U=12, V=8, c=(0.0, -0.036, 0.004))
_boot = superellipsoid(0.112, 0.192, 0.094, 0.75, 0.85, U=12, V=6, c=(0.0, -0.028, 0.047))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "steel", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "steel", group=f"shin_{_n}", caster=False)
    part(f"poleyn_{_n}", _poleyn, "steel", group=f"shin_{_n}", caster=False, m=f"sh_{_n}")
    part(f"foot_{_n}", _boot, "steel", group=f"foot_{_n}", caster=False)

# ---- the sword (origin = the grip, +Z up the blade, the edges towards -Y and +Y, the flats towards -X and +X)
BL0, BL1, BLW = 0.078, 0.560, 0.045                 # where the blade starts and ends, and its half width
_BLADE = [(-BLW, BL0), (-BLW, BL1 - 0.085), (-BLW * 0.55, BL1 - 0.030), (0.0, BL1), (BLW * 0.55, BL1 - 0.030),
          (BLW, BL1 - 0.085), (BLW, BL0)]
_SPINE = [(-0.012, BL0), (-0.012, BL1 - 0.100), (0.0, BL1 - 0.050), (0.012, BL1 - 0.100), (0.012, BL0)]
TIP_PT = np.array([0.0, 0.0, BL1 - 0.03])
EDGE_PT = np.array([0.0, -BLW, 0.36])                # on the leading edge, two thirds up: where the cut lands
part("grip", tube([(-0.050, 0.017, 0.017), (0.050, 0.017, 0.017)], seg=8, sub=1), "leather", group="sword", caster=False, m="sword")
part("pommel", superellipsoid(0.052, 0.052, 0.050, U=8, V=6, c=(0.0, 0.0, -0.070)), "gold", group="sword", caster=False, m="sword")
part("guard", superellipsoid(0.040, 0.196, 0.036, 0.5, 0.5, U=10, V=6, c=(0.0, 0.0, 0.062)), "gold", group="sword", caster=False,
     m="sword")
part("blade_edge", plate(_BLADE, 0.024, (0.0, 0.30)), "edge", group="sword", smooth=False, caster=False, m="sword")
part("blade", plate(_SPINE, 0.036, (0.0, 0.30)), "blade", group="sword", smooth=False, caster=False, m="sword")

# ---- the heater shield (origin = where the arm holds it; the face looks along -Y, +Z is its top)
SH_HW, SH_BULGE = 0.166, 0.038
_SHO_HALF = [(0.0, 0.212), (0.055, 0.214), (0.110, 0.212), (0.158, 0.205), (0.166, 0.140), (0.166, 0.065), (0.160, -0.010),
             (0.140, -0.080), (0.106, -0.145), (0.058, -0.205), (0.0, -0.255)]
SH_OUT = _SHO_HALF + [(-x, z) for x, z in _SHO_HALF[-2:0:-1]]
SH_CZ = 0.0


def _sh_y(x):
    return -SH_BULGE * (1.0 - (x / SH_HW) ** 2)


def shield_sheet(rings=5):
    n = len(SH_OUT)
    V = [(0.0, _sh_y(0.0), SH_CZ)]
    for k in range(1, rings + 1):
        s = k / rings
        V += [(x * s, _sh_y(x * s), SH_CZ + (z - SH_CZ) * s) for x, z in SH_OUT]
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for k in range(1, rings):
        a0, b0 = 1 + (k - 1) * n, 1 + k * n
        F += [(a0 + i, b0 + i, b0 + (i + 1) % n, a0 + (i + 1) % n) for i in range(n)]
    return V, F


part("shield", shield_sheet(), "blue", "shback", group="shield", center=lambda p: (p[0], p[1] + 1.0, p[2]), m="shield", caster=False)
_rimpath = [(x, _sh_y(x), z) for x, z in SH_OUT + SH_OUT[:2]]
part("shield_rim", sweep(_rimpath, 0.0165, seg=6, up=(0, -1, 0)), "rim", group="shield", m="shield", caster=False)
HAND_S = np.array([0.0, 0.052, 0.010])               # the hand behind the shield, in the shield's frame
CROSS_Z = 0.030                                      # the height of the cross's arms on the shield

# ---- what runs out of him when he dies (hidden, a point inside the cuirass, in every other frame): a puddle with a lobed
# edge, and three gouts flung the way the game flings his Slime Blobs (GLOB_DIR)
PUD_NU = 28


def _pud_r(a):
    return 1.0 + 0.16 * math.sin(3 * a + 0.6) + 0.10 * math.sin(5 * a + 2.1) + 0.06 * math.sin(8 * a)


_pud_rings = []
for _k, (_rr, _zz) in enumerate(((1.0, 0.0), (1.0, 0.007), (0.93, 0.012), (0.55, 0.013), (0.0, 0.013))):
    _pud_rings.append([(_rr * _pud_r(2 * math.pi * i_ / PUD_NU) * math.cos(2 * math.pi * i_ / PUD_NU),
                        _rr * _pud_r(2 * math.pi * i_ / PUD_NU) * math.sin(2 * math.pi * i_ / PUD_NU), _zz) for i_ in range(PUD_NU)])
part("puddle", loft(_pud_rings, caps=(True, False)), "puddle", group="goo", smooth=True, caster=False, m="goo", center=(0.0, 0.0, -1.0))
N_GLOB = 3
for _g in range(N_GLOB):
    part(f"glob_{_g}", superellipsoid(1.0, 1.0, 1.0, U=10, V=6), "ooze", group="goo", caster=False, m="goo")

PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("helm",)
G_SWORD, G_SHIELD, G_PLUME = GROUPS.index("sword"), GROUPS.index("shield"), GROUPS.index("plume")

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
# parts that are one plate between them show no seam where they meet
_FAM = {"blade_l": "cuirass", "blade_r": "cuirass"}
FAMILY = np.array([PN[_FAM.get(p["name"], p["name"])] for p in PARTS])
PART_Z0 = np.array([p["V"][:, 2].min() for p in PARTS])
PART_ZR = np.array([max(p["V"][:, 2].max() - p["V"][:, 2].min(), 1e-6) for p in PARTS])



def fauld_hem_np(a):
    d = (np.degrees(a) + 180) % 360 - 180
    front = np.maximum(0.0, 1.0 - (np.abs(np.abs(d) - 40) / 30.0) ** 2)
    back = np.maximum(0.0, 1.0 - ((180 - np.abs(d)) / 70.0) ** 2)
    return 0.366 - 0.052 * front + 0.016 * back


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = np.array(TP_NAME)[pidx]
    steel = reg == RI["steel"]
    ax = np.abs(x)
    # the closed helm: the eye slit, and the breath under it
    helm = (names == "helm") & (y < -0.020)
    reg[helm & (ax < SLIT_X) & (z > SLIT_Z[0]) & (z < SLIT_Z[1])] = RI["visor"]
    reg[helm & (ax < BREATH_X) & (z > BREATH_Z) & (z <= SLIT_Z[0])] = RI["visor"]
    hl_ = (names == "helm") & (reg == RI["iron"])
    reg[hl_ & (z < HELM_BAND)] = RI["rim"]                                           # a band of darker iron round its foot
    reg[hl_ & (ax < 0.011) & (y > -0.060) & (z >= HELM_BAND)] = RI["rim"]            # and a low comb from the crown down the back
    # pauldrons: the gel wells out from under each shell's rim
    for n_, c in (("l", PA_L), ("r", PA_R)):
        pa = steel & (names == f"pauldron_{n_}")
        reg[pa & (z < c[2] - 0.036) & (z > c[2] - 0.058)] = RI["ooze"]
    # the plackart: the gel wells along its upper edge, a wet seam across his middle
    pk = steel & (names == "plackart")
    reg[pk & (z > 0.506 + 0.028 * np.maximum(0.0, -y / np.maximum(np.hypot(x, y), 1e-6)) ** 3 - float(arg("--seam", 0.013)))] = RI["ooze"]
    # the cuirass: the line of the spine behind
    cu = steel & (names == "cuirass")
    reg[cu & (y > 0.05) & (ax < 0.010) & (z > 0.505) & (z < 0.670)] = RI["groove"]
    reg[steel & ((names == "blade_l") | (names == "blade_r")) & (ax < 0.034)] = RI["groove"]      # the spine, between the shoulder blades
    for n_ in ("l", "r"):
        reg[steel & (names == f"fa_{n_}") & (z < -FA + 0.034)] = RI["ooze"]          # gel at the wrist, where the gauntlet joins
        reg[(names == f"foot_{n_}") & (z < 0.018)] = RI["sole"]
        reg[steel & (names == f"th_{n_}") & (z > -0.050)] = RI["ooze"]                # gel between the fauld and the cuisse
        reg[steel & (names == f"th_{n_}") & (z < -TH + 0.030) & (y > -0.010)] = RI["ooze"]      # ... and in the back of the knee
        reg[steel & (names == f"sh_{n_}") & (z > -0.030) & (y > -0.010)] = RI["ooze"]
        reg[steel & (names == f"fa_{n_}") & (z > -0.012)] = RI["ooze"]                 # ... and in the crook of the elbow, under the couter
    reg[(names == "belt") & (y < 0) & (ax < 0.030)] = RI["gold"]                     # the buckle
    # the shield: the pale cross, two old scratches; behind, the arm straps
    sf = (names == "shield") & (reg == RI["blue"])
    zc = z - CROSS_Z
    cross = ((ax < 0.024) & (zc > -0.165) & (zc < 0.135)) | ((np.abs(zc - 0.030) < 0.024) & (ax < 0.100))     # a plain cross, as the current sprite's
    reg[sf & cross] = RI["cross"]
    reg[sf & ~cross & (np.abs((z + 0.090) - 1.4 * (x - 0.095)) < 0.0065) & (x > 0.060) & (x < 0.130)] = RI["bluedk"]
    reg[sf & ~cross & (np.abs((z - 0.150) + 0.8 * (x + 0.100)) < 0.0065) & (x > -0.150) & (x < -0.060)] = RI["bluedk"]
    # NOBODY INSIDE: where a plate's open end shows (it never does while he stands) there is only the dark of the hollow
    reg[(names == "cuirass") & ((z < 0.4455) | (z > 0.7045))] = RI["mail"]
    reg[(names == "helm") & (z < HELM_C[2] - HELM_S[2] / 2 + 0.040)] = RI["mail"]
    for n_ in ("l", "r"):
        reg[(names == f"fa_{n_}") & (z > 0.0149)] = RI["mail"]
        reg[(names == f"th_{n_}") & ((z > 0.0299) | (z < -TH + 1e-4))] = RI["mail"]
        reg[(names == f"sh_{n_}") & (z > 0.0199)] = RI["mail"]
        reg[(names == f"foot_{n_}") & (z > 0.078) & (y > -0.035)] = RI["mail"]
    sb = (names == "shield") & (reg == RI["shback"])
    reg[sb & (np.abs(ax - 0.085) < 0.015) & (np.abs(z - 0.010) < 0.085)] = RI["leather"]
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
# All channels below are written for ONE arrangement: the sword in the +X hand, the shield on
# the -X arm. GRIP says whether a view shows that (+1) or its mirror image (-1).
#   base: the roster's way -- the shield on the picture's left and the sword on its right in
#         every right-facing view, as in the base sprite; the arms swap behind his back.
#   true: the sword is in his RIGHT hand (-X) in every view: always the mirror image.
GRIPS = {"true": {d: -1 for _, d in ALL_DIRS}}
# The carry, per view: sword grip G, blade direction A; shield centre SG, the way its face looks SN.
CARRIES = {
    "true": {      # (channel space: the sword on +x, the shield on -x; -y is forward)
        0:   dict(G=(0.270, -0.090, 0.435), A=(0.22, -0.06, 0.97), SG=(-0.165, -0.215, 0.465), SN=(-0.10, -0.995, 0.0)),
        45:  dict(G=(0.320, -0.040, 0.430), A=(0.20, 0.10, 0.97), SG=(-0.150, -0.235, 0.480), SN=(0.30, -0.954, 0.0)),
        90:  dict(G=(0.250, -0.070, 0.430), A=(0.00, -0.46, 0.89), SG=(-0.110, -0.280, 0.475), SN=(0.64, -0.77, 0.0)),
        135: dict(G=(0.270, -0.100, 0.435), A=(0.16, -0.16, 0.97), SG=(-0.300, -0.080, 0.440), SN=(-0.62, -0.785, 0.0)),
        180: dict(G=(0.270, -0.090, 0.435), A=(0.22, -0.06, 0.97), SG=(-0.270, -0.140, 0.430), SN=(-0.40, -0.920, 0.0)),
        225: dict(G=(0.280, -0.040, 0.435), A=(0.16, 0.14, 0.97), SG=(-0.300, -0.050, 0.455), SN=(-0.98, 0.10, 0.0)),
        270: dict(G=(0.168, -0.248, 0.428), A=(0.00, -0.24, 0.97), SG=(-0.260, -0.100, 0.530), SN=(-0.93, -0.37, 0.0)),
        315: dict(G=(0.262, -0.100, 0.435), A=(0.17, -0.15, 0.97), SG=(-0.200, -0.200, 0.470), SN=(-0.50, -0.866, 0.0)),
    },
}
GRIP, CARRY = GRIPS[HANDS], CARRIES[HANDS]


HUNCH_V = {0: HUNCH, 45: HUNCH, 90: HUNCH, 135: 2.0, 180: 2.0, 225: 2.0, 270: HUNCH, 315: HUNCH}
HEAD_YAW = {0: 0.0, 45: -20.0, 90: -10.0, 135: -12.0, 180: 0.0, 225: 12.0, 270: 10.0, 315: 20.0}     # the head turns a little into the picture
PLUME_LEAN = {0: -0.085, 45: 0.150, 90: 0.0, 135: 0.0, 180: -0.060, 225: 0.0, 270: 0.0, 315: -0.150}  # seen end-on the plume falls to one side: behind him
SU0 = np.array([0.03, 0.06, 1.0])                   # the shield's top leans in to the shoulder a little
FEET0 = ((0.118, -0.008, 0.0, 8.0, 0.0), (-0.118, -0.008, 0.0, -8.0, 0.0))   # x, y, z, toe-out, pitch (sword side, shield side)
# In the diagonal views the foot on the far side stands half a step towards the camera, so that the two
# stand side by side in the picture (a square, planted stance) instead of one above the other.
_FD = float(arg("--fd", 0.020))
FEET_V = {45:  ((0.118, -0.008 + _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 - _FD, 0.0, -8.0, 0.0)),
          315: ((0.118, -0.008 - _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 + _FD, 0.0, -8.0, 0.0)),
          135: ((0.118, -0.008 - _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 + _FD, 0.0, -8.0, 0.0)),
          225: ((0.118, -0.008 + _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 - _FD, 0.0, -8.0, 0.0)),
          90:  ((0.130, -0.050, 0.0, 8.0, 0.0), (-0.130, 0.040, 0.0, -8.0, 0.0)),      # side on, he stands fore and aft
          270: ((0.130, 0.080, 0.0, 8.0, 0.0), (-0.130, -0.070, 0.0, -8.0, 0.0))}
FREE_R, FREE_L = np.array([-0.300, -0.050, 0.360]), np.array([0.300, -0.050, 0.360])

# The sword is held edge-forward, as a sword is. So facing the camera or away (s, n) the blade is seen
# edge-on and thin; side on (e) it shows its whole flat. The value is how many degrees it is turned
# from that, towards the picture's right, so that the thin views keep a sliver of the flat.
EDGE_ON = {0: 16.0, 45: 12.0, 90: 0.0, 135: 12.0, 180: 16.0, 225: 12.0, 270: 0.0, 315: 12.0}


def cam_dir(view_deg, grip):
    """Towards the camera, in the space the channels are written in (model space, before the mirror)."""
    return (rot("z", -view_deg) @ VIEW) * (grip, 1, 1)


def right_dir(view_deg, grip):
    """The picture's right, in the same space."""
    return (rot("z", -view_deg) @ np.array([1.0, 0.0, 0.0])) * (grip, 1, 1)


def edge_for(A, cam, toward):
    """Edge direction that shows the blade's flat to the camera, the edge on the side of 'toward'."""
    A = unitv(A)
    n = unitv(cam - A * float(cam @ A))
    E = np.cross(A, n)
    return E if E @ toward > 0 else -E


def base_pose(view_deg):
    cr = CARRY[view_deg]
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=5.0, pitch=0.0, roll=0.0,                      # torso, about the waist (t_up in px)
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head, on top of the torso
        G=np.array(cr["G"], dtype=float), A=unitv(cr["A"]), E=None, main=1,          # sword: grip, blade direction, edge direction
        SG=np.array(cr["SG"], dtype=float), SN=unitv(cr["SN"]), SU=SU0.copy(),       # shield: centre, face normal, top
        feet=FEET_V.get(view_deg, FEET0), sway=(0.0, 0.0), flap=0.0, plume=(0.0, 0.0, 0.0),
        free=0.0, free_r=FREE_R, free_l=FREE_L, col=0.0, drain=0.0, pud=0.0, glob=0, eyes=2, wob=(0, 0), drip=None,
        flash=0, trail=0, show=0.0)


IDLE_WOB = ([0, 0, -1, -1, 0, 0, 1, 1], [0, 0, -1, 0, 0, 0, 1, 0])      # px against the cuirass: (sword side, shield side)
IDLE_EYES = [2, 2, 2, 2, 2, 1, 1, 2]
DRIP = [0, 1, 2, 3, 4, 5, 6, 0]                       # a drop's life: nothing, a bead, a longer bead, falling, falling, a splash, its last, nothing
DRIP_FALL = {3: 0.10, 4: 0.27}                        # how far under the bead it has fallen (model units)
W_BOB = [-1, -1, 0, 0, -1, -1, 0, 0]                  # px: he drops onto each step and heaves up over it
STRIDE, DUTY = 0.170, 0.625
WALK_Y = {0: 0.0, 45: 0.01, 90: 0.0, 135: -0.02, 180: 0.0, 225: -0.02, 270: 0.0, 315: 0.01}     # the cycle stands a little back or forward per view


def foot_path(p, x, toe, y0=0.0):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and set down flat."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + STRIDE / 2 - STRIDE * ease(t), 0.058 * math.sin(math.pi * t) ** 0.8, toe, 18.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the cut: one committed blow, the feet planted (written for GRIP +1; the other grip is its mirror image).
# Wind-up (1, 2): the torso coils away, the shield comes across in front, the sword goes up and back over the sword
# shoulder. The blow (3): hips and shoulders uncoil, he drops on bent knees, the blade comes over in ONE PLANE and down
# in front, and STOPS LEVEL at his waist (LEVEL: frames 3, 4, 5; the blade's angle is 90-94 from straight up, so 0-4
# degrees under the horizontal in body space: 91.5-92 where it lies across the picture, which draws it as one straight
# row of pixels, the same row on 3 and 4). Held there (4, 5), drawn back (6), the carry (7). Nothing steps or slides:
# the power is the twist and the drop. The run prints, per view, the blade's angle below the horizontal, the hand's
# height, the bend at the wrist and where hand and point land in the picture.
#
# TRUE PERSPECTIVE: the edge leads the cut, so the blade shows its flat only to a camera that looks square on to the
# plane of the cut. Each view therefore gets its own plane (CUT[view]["h"]: the horizontal heading of the cut in the
# channel space, sword on +x, forward -y), chosen to lie in the picture as far as a blow at a man in front allows:
#   se  the forehand diagonal (it lies in the picture)        e,w straight over the top and down in front
#   ne, sw  over and down, forward and out to the sword side
#   s, n  STRAIGHT: over the top and down his own line, at the camera (s) or away from it (n), as the orc's axe goes; the
#         level blade then points at the camera (s: drawn straight down the picture, foreshortened, ending on the ground
#         row and not below it) or away (n: upright beside the helm). No
#         plane through his facing line lies in the picture there, so the blade is seen edge-on and thin, truly; a blow
#         across the body (the round before) read as sliding off to one side. What sells it instead is the drop (_NS_BODY),
#         a blade that stays on his own width from top to bottom, and a short upright smear over the sword shoulder.
#   nw  the forehand diagonal again; the level blade passes just over the shield's top (NW_Z)
# Body, per frame: (drop px, shift along the heading, torso pitch, whole twist, roll, head yaw, head pitch)
CUT_BODY = {
    1: (-1, -0.010, 3.0, 16.0, 2.0, -9.0, 2.0),
    2: (0, -0.018, -7.0, 27.0, 3.0, -17.0, -3.0),
    3: (-2, 0.028, 14.0, -15.0, -3.0, 6.0, 5.0),
    4: (-3, 0.034, 18.0, -21.0, -4.0, 11.0, 7.0),
    5: (-2, 0.020, 11.0, -11.0, -2.0, 5.0, 3.0),
    6: (-1, 0.006, 4.0, 0.0, 0.0, 0.0, 0.0),
}
CUT_BODY[2.5] = tuple(0.5 * (a_ + b_) for a_, b_ in zip(CUT_BODY[2], CUT_BODY[3]))
HIP_TWIST = 0.35           # how much of the twist the hips take over the planted feet
# The sword hand, from the sword shoulder where the body has put it: (reach along the heading, (x, y, z) besides),
# and the blade's angle in the plane of the cut, from straight up, positive towards the heading.
CUT_ARM = {
    1: (0.00, (0.05, 0.00, 0.12), -15.0),
    2: (0.00, (0.07, 0.04, 0.23), -45.0),
    2.5: (0.04, (0.04, -0.08, 0.22), 40.0),          # the blade comes over first; the hand follows it down
    3: (0.21, (0.00, -0.02, -0.12), 91.5),           # THE CUT STOPS LEVEL: the hand at his waist, the arm out, the blade straight on from the forearm
    4: (0.18, (0.00, -0.02, -0.10), 92.0),           # ... held there (the body follows through and sinks a pixel more; the arm gives, so the point stays where it stopped)
    5: (0.15, (0.00, -0.04, -0.12), 92.0),           # ... and drawn back along the same line
    6: (0.06, (0.03, -0.08, -0.19), 75.0),
}
# Where the heading runs along the picture's width (e, w) or out past the sword shoulder (ne, n, sw) the blow is
# struck shorter, nearer the body: a sword's length further out and the point would leave the cell.
_NEAR = {3: (0.06, (0.00, -0.03, -0.12), 91.5), 4: (0.035, (0.00, -0.03, -0.105), 92.0), 5: (0.02, (0.00, -0.04, -0.135), 92.0),
         6: (0.00, (0.03, -0.08, -0.19), 75.0)}
_TIGHT = {2.5: (-0.04, (0.04, -0.04, 0.22), 40.0)}      # the hand stays back longer, so that the arc of the point stays in the cell
# ne, sw: the heading lies along the picture's width AND starts from the far shoulder: the hand stops at his hip, the elbow behind it
_HIP_NE = {3: (-0.02, (0.00, -0.03, -0.12), 93.0), 4: (-0.03, (0.00, -0.03, -0.12), 94.0), 5: (-0.05, (0.00, -0.04, -0.135), 93.5)}
# w, sw: the sword hand is on the far side, which the camera draws higher (level at his waist it sat at his chin): it stops at his
# hip there, a little further out than in e (hand z, frames 3 4 5, for w and then for sw)
_LW = [float(v_) for v_ in arg("--lw", "-0.17,-0.145,-0.17,-0.17,-0.13,-0.17").split(",")]
# (he is 5% bigger in the cell than the knight these were set for: the hand stops that much nearer in, or the point would leave the cell's 3 px margin)
_LOW_W = {3: (0.045, (0.00, -0.03, _LW[0]), 91.5), 4: (0.02, (0.00, -0.03, _LW[1]), 92.0), 5: (-0.015, (0.00, -0.04, _LW[2]), 92.0)}
_HIP_SW = {3: (-0.045, (0.00, -0.03, _LW[3]), 91.5), 4: (-0.055, (0.00, -0.03, _LW[4]), 92.0), 5: (-0.09, (0.00, -0.04, _LW[5]), 92.0)}
# sw: the cut's own heading comes a little towards the camera, which would tip a level blade down in the picture: stopped, it
# points 8 degrees further out, along the picture (as se's does), and so is drawn as level as it is
_AIM_SW = {i_: (0.707, -0.707) for i_ in (3, 4, 5)}
# ---- s and n: the straight cut. He drops further than in the other views (the blade cannot show the blow, so the body
# must): (drop px, shift, pitch, twist, roll, head yaw, head pitch); little twist, nothing goes sideways.
_NS_BODY_S = {1: (-1, -0.008, 2.0, 12.0, 1.0, -5.0, 2.0), 2: (0, -0.014, -8.0, 16.0, 1.0, -8.0, -4.0),
              3: (-5, 0.026, 13.0, -4.0, -1.0, 2.0, -8.0), 4: (-6, 0.030, 17.0, -6.0, -1.0, 3.0, -9.0),
              5: (-4, 0.020, 11.0, -2.0, 0.0, 1.0, -4.0), 6: (-2, 0.008, 5.0, 3.0, 0.0, 0.0, 0.0)}
_NS_BODY_N = {**_NS_BODY_S, 3: (-6, 0.026, 7.0, -4.0, -1.0, 2.0, 3.0), 4: (-7, 0.030, 9.0, -6.0, -1.0, 3.0, 4.0),
              5: (-5, 0.020, 6.0, -2.0, 0.0, 1.0, 2.0)}
for _b in (_NS_BODY_S, _NS_BODY_N):
    _b[2.5] = tuple(0.5 * (a_ + b_) for a_, b_ in zip(_b[2], _b[3]))
# The hand: up beside the helm, then down in front, drawn in to his middle (s) or kept on the sword shoulder's line (n: there
# the blade must stand clear of the helm to be seen at all). Blade angles from straight up: s ends pointing at the camera and
# LEVEL (in the picture: straight down, from his belt to the ground row, not below it); n ends level, ahead of him (in
# the picture: upright beside the helm).
_NS_ARM_S = {1: (0.00, (0.04, 0.00, 0.13), -6.0), 2: (0.00, (0.03, 0.03, 0.25), -12.0), 2.5: (0.04, (0.02, -0.08, 0.22), 40.0),
             3: (0.10, (-0.155, -0.02, -0.05), 93.0), 4: (0.09, (-0.155, -0.02, -0.03), 94.0), 5: (0.05, (-0.08, -0.04, -0.06), 94.0),
             6: (0.02, (0.00, -0.06, -0.10), 8.0)}
_NR, _NZ = (float(v_) for v_ in arg("--narm", "0.23,-0.06").split(","))
_NS_ARM_N = {**_NS_ARM_S, 2: (0.00, (0.03, 0.02, 0.27), -8.0), 2.5: (0.04, (-0.01, -0.08, 0.22), 40.0), 3: (_NR, (-0.03, -0.02, _NZ), 92.0), 4: (_NR, (-0.03, -0.02, _NZ), 94.0), 5: (_NR - 0.08, (-0.02, -0.05, _NZ - 0.01), 92.0)}
_NS_LEAN_S = {2: (-0.12, 0.0, 0.0), 2.5: (-0.10, 0.0, 0.0), 3: (-0.04, 0.0, 0.0), 4: (-0.04, 0.0, 0.0), 5: (-0.01, 0.0, 0.0)}      # the point in over his head, then on his middle
_NS_LEAN_N = {2: (-0.10, 0.0, 0.0), 2.5: (-0.03, 0.0, 0.0)}
_NS_SH = {3: (0.0, -0.010, -0.010), 4: (0.0, -0.010, -0.015), 5: (0.0, -0.005, -0.010)}      # the shield stays braced in front
_NS_SHOW = 0.35            # edge-on, the blade keeps a sliver of its flat, as it does in the carry (EDGE_ON)
_HIGH_NE = {1: (0.00, (0.10, -0.04, 0.11), -4.0), 2: (0.00, (0.17, -0.07, 0.24), -24.0)}      # ... and clear of it, out on the picture's right      # seen from behind: raised, not laid back across the helm
CUT_BACK = {6: 0.72}       # how far frame 6 has come back to the view's own carry
NW_Z = float(arg("--nwz", -0.105))
LEVEL = (3, 4, 5)           # the frames on which the cut has stopped: the blade level, the wrist straight (pose(): the elbow goes behind the hand)
CUT_INFO = {}
# The shield, besides swinging with the twist: (towards the middle, forward (-y), up)
CUT_SH = {1: (0.015, -0.030, 0.016), 2: (0.030, -0.055, 0.035), 2.5: (0.0, 0.0, 0.0), 3: (-0.020, 0.020, -0.035), 4: (-0.025, 0.025, -0.045),
          5: (-0.012, 0.012, -0.022), 6: (0.0, 0.0, -0.004)}
# What follows through a frame late: the plume (x, y, z at its tip, head space), the cloth (sway back, flare)
CUT_PLUME = {1: (0.0, 0.012, -0.006), 2: (0.020, -0.022, 0.008), 3: (-0.030, 0.050, 0.036), 4: (0.030, -0.060, -0.044),
             5: (0.0, -0.020, -0.014), 6: (0.0, 0.008, 0.004)}
CUT_CLOTH = {1: (0.0, 0.0), 2: (-0.008, 0.012), 3: (0.012, 0.034), 4: (0.022, -0.016), 5: (0.010, 0.010), 6: (0.003, 0.0)}
# From behind, leaning into the blow carries the helm UP the picture and hides the drop: he sinks a pixel deeper there.
_BACK = {3: (-3,) + CUT_BODY[3][1:], 4: (-3,) + CUT_BODY[4][1:]}
# e, ne: side on and from behind the drop shows least (the helm sinks a pixel or two), and the blow ends level now, so its weight
# must be in the body: a pixel deeper there, and a little more shoulder.
_DEEP = {3: (-3, 0.028, 15.0, -17.0, -3.0, 6.0, 5.0), 4: (-4, 0.034, 19.0, -23.0, -4.0, 11.0, 7.0)}
_DEEP_BACK = {3: (-4,) + _DEEP[3][1:], 4: (-4,) + _DEEP[4][1:]}
CUT = {
    0:   dict(h=(0.0, -1.0), body=_NS_BODY_S, arm=_NS_ARM_S, lean=_NS_LEAN_S, back={6: 0.60}, sh=_NS_SH, show=_NS_SHOW, smear=(0.28, 0.80, 1.2, 3.0, 4)),
    45:  dict(h=(-0.707, -0.707)),
    90:  dict(h=(0.0, -1.0), body=_DEEP, arm={**_NEAR, 1: (0.00, (0.06, 0.07, 0.14), -30.0), 2: (0.00, (0.06, 0.10, 0.24), -45.0)}),
    135: dict(h=(0.60, -0.80), body=_DEEP_BACK, arm={**_NEAR, **_HIP_NE, **_HIGH_NE, **_TIGHT}),
    180: dict(h=(0.0, -1.0), body=_NS_BODY_N, arm=_NS_ARM_N, lean=_NS_LEAN_N, back={6: 0.60}, sh=_NS_SH, show=_NS_SHOW, smear=(0.47, 1.0, 1.0, 2.2, 3)),
    225: dict(h=(-0.707, -0.707), body=_BACK, back={6: 0.90}, arm={3: (0.21, (0.00, -0.03, NW_Z), 91.5), 4: (0.17, (0.00, -0.03, NW_Z), 92.0), 5: (0.14, (0.00, -0.05, NW_Z), 92.0)},
              sh={3: (-0.015, 0.030, -0.050), 4: (-0.020, 0.040, -0.060), 5: (-0.010, 0.020, -0.040)}),
    270: dict(h=(0.0, -1.0), arm={**_NEAR, **_LOW_W}),
    315: dict(h=(0.60, -0.80), arm={**_NEAR, **_HIP_SW, **_TIGHT}, aim=_AIM_SW),
}


def cut_pose(view_deg, i):
    """The body and the sword of attack frame i (1..6; 2.5 is the middle of the cut, for the smear), channel space."""
    cv = CUT[view_deg]
    h = unitv((cv["h"][0], cv["h"][1], 0.0))
    bz, sh, pitch, tw, roll, hy, hp = cv.get("body", {}).get(i, CUT_BODY[i])
    k_ = cv.get("twist", 1.0)
    tw, hy = 5.0 + (tw - 5.0) * k_, hy * k_
    p_yaw, yaw = HIP_TWIST * (tw - 5.0), 5.0 + (1.0 - HIP_TWIST) * (tw - 5.0)
    b = h * sh + (0.0, 0.0, px_up(bz))
    Pm = T(b) @ T((0, 0, Z_HIP)) @ R4(ypr(p_yaw, 0.0, 0.0)) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(yaw, pitch + HUNCH_V[view_deg], roll)) @ T((0, 0, -Z_WAIST))
    S = xform(B, SHO)
    r, off, al = cv.get("arm", {}).get(i, CUT_ARM[i])
    a = math.radians(al)
    ha = cv.get("aim", {}).get(i)      # where the stopped blade points, if not along the plane it came down in
    ha = h if ha is None else unitv((ha[0], ha[1], 0.0))
    A = unitv(ha * math.sin(a) + (0.0, 0.0, math.cos(a)) + np.array(cv.get("lean", {}).get(i, (0.0, 0.0, 0.0))))
    return dict(b=b, p_yaw=p_yaw, yaw=yaw, pitch=pitch, roll=roll, h_yaw=hy, h_pitch=hp, tw=tw, G=S + ha * r + np.array(off), A=A)


def cut_edge(view_deg, A):
    """The edge leads: the way the blade is turning in the cut, square to the blade."""
    n = unitv(np.cross(cut_pose(view_deg, 2)["A"], cut_pose(view_deg, 2.5)["A"]))
    return unitv(np.cross(n, unitv(A)))


def _slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    if w < 1e-6:
        return a
    return (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


def cut_path(view_deg, n=40, t0=0.0, t1=1.0):
    """The sword through the cut itself, from the top of the swing (frame 2) through its middle to the blow (frame 3):
    a list of (grip, blade direction), oldest first."""
    k2, km, k3 = (cut_pose(view_deg, i_) for i_ in (2, 2.5, 3))
    out = []
    for t in np.linspace(t0, t1, n):
        G = k2["G"] * (2 * (t - 0.5) * (t - 1)) + km["G"] * (-4 * t * (t - 1)) + k3["G"] * (2 * t * (t - 0.5))
        A = _slerp(k2["A"], km["A"], t / 0.5) if t < 0.5 else _slerp(km["A"], k3["A"], (t - 0.5) / 0.5)
        out.append((G, A))
    return out


# ---- THE COLLAPSE (his death). There is no man in the armour: when the ooze runs out of it there is nothing to fall over.
# The gel at the joints pours to the ground (GEL, DRAIN), and the plates, each a rigid piece now (PIECE), drop where they
# stood and come to rest in a heap (HEAP): the fauld and the cuirass on the greaves, the helm on top of them with its dark
# slit empty, a pauldron and a vambrace either side, the boots still standing where he stood, the sword on the ground before
# them and the shield leaning on the heap with its cross to the camera. A puddle is left under it (PUD), and three gouts
# are flung the way the game flings his Slime Blobs (GLOB_DIR, the kit's fling angles: -60, 60 and 180 degrees on the field).
# The heap is laid out on the GROUND AS THE CAMERA SEES IT (x across the picture, y away from the camera), nothing nearer
# than the toes of his boots, so that the corpse lies where he stood and its lowest row is the ground row; each plate keeps
# its own facing (the helm on the heap looks the way he looked), and what was on his left lies on the side his left was (LS).
PIECE = {}
for _n in ("cuirass", "plackart", "blade_l", "blade_r", "gorget"):
    PIECE[_n] = "cuirass"
for _n in ("hips", "belt", "fauld", "tab_f", "tab_b"):
    PIECE[_n] = "pelvis"
for _n in ("helm", "plume"):
    PIECE[_n] = "helm"
for _n in ("grip", "pommel", "guard", "blade_edge", "blade"):
    PIECE[_n] = "sword"
for _n in ("shield", "shield_rim"):
    PIECE[_n] = "shield"
for _s in ("l", "r"):
    PIECE[f"pauldron_{_s}"] = f"pauld_{_s}"
    PIECE[f"ua_{_s}"] = f"ua_{_s}"
    for _n in ("fa", "couter", "fist"):
        PIECE[f"{_n}_{_s}"] = f"arm_{_s}"
    PIECE[f"th_{_s}"] = f"th_{_s}"
    PIECE[f"sh_{_s}"] = PIECE[f"poleyn_{_s}"] = f"sh_{_s}"
    PIECE[f"foot_{_s}"] = f"foot_{_s}"
GEL = ("gorget", "hips", "tab_f", "tab_b", "ua_l", "ua_r")      # the parts that are ooze right through: they pour away
PIV = {}                   # each piece turns about the middle of its own plate
for _pc in sorted(set(PIECE.values())):
    _vs = [p_["V"] for p_ in PARTS if PIECE.get(p_["name"]) == _pc and p_["name"] not in GEL] or [p_["V"] for p_ in PARTS if PIECE.get(p_["name"]) == _pc]
    PIV[_pc] = np.concatenate(_vs).mean(0) if _pc not in ("sword", "shield") else np.zeros(3)
PIECE_M = {PIECE[p_["name"]]: p_["m"] for p_ in PARTS if p_["name"] in PIECE}
LS = {0: 1, 45: 1, 90: 1, 135: -1, 180: -1, 225: -1, 270: -1, 315: 1}      # +1: his left lies on the picture's right
# piece: (kind, (x towards his left, y away from the camera), turn, lift, delay, duration)
#   body: turn = (yaw, pitch, roll) in his own frame        limb: turn = the way its length lies (x towards his left, y, z)
HEAP = {
    "pelvis":  ("body", (0.14, 0.05), (10.0, 38.0, 12.0), 0.00, 0.00, 0.80),
    "cuirass": ("body", (0.00, 0.19), (-14.0, -62.0, 6.0), 0.02, 0.06, 0.90),
    "helm":    ("body", (-0.27, 0.03), (18.0, 8.0, -80.0), 0.00, 0.22, 1.00),
    "pauld_l": ("body", (0.22, 0.24), (0.0, -15.0, 50.0), 0.00, 0.10, 0.85),
    "pauld_r": ("body", (-0.22, 0.25), (0.0, 10.0, -58.0), 0.00, 0.04, 0.85),
    "arm_l":   ("limb", (0.36, 0.26), (0.60, 0.70, 0.0), 0.00, 0.08, 0.85),
    "arm_r":   ("limb", (-0.07, -0.05), (-0.92, -0.30, 0.0), 0.00, 0.02, 0.85),
    "th_l":    ("limb", (0.10, 0.31), (0.35, 0.90, 0.0), 0.00, 0.00, 0.80),
    "th_r":    ("limb", (-0.10, 0.32), (-0.95, 0.15, 0.0), 0.00, 0.00, 0.80),
    "sh_l":    ("limb", (0.24, 0.12), (0.80, 0.55, 0.0), 0.00, 0.00, 0.75),
    "sh_r":    ("limb", (-0.04, 0.09), (-0.90, 0.35, 0.0), 0.00, 0.00, 0.75),
    "sword":   ("sword", (-0.32, -0.095), (0.985, -0.03, 0.0), 0.016, 0.00, 0.85),
    "shield":  ("shield", (0.33, 0.07), ((0.30, -0.72, 0.62), (-0.30, 0.50, 0.80)), 0.00, 0.05, 0.90),
}
COL = [0.0, 0.0, 0.18, 0.60, 1.0, 1.25, 1.25, 1.25]      # how far the collapse has run, by death frame (a piece: (COL - delay) / duration)
DRAIN = [0.0, 0.0, 0.50, 0.90, 1.0, 1.0, 1.0, 1.0]       # how much of the gel has poured to the ground
PUD = [0.0, 0.0, 0.34, 0.74, 1.0, 1.0, 1.0, 1.0]         # the puddle's size
PUD_C, PUD_R = np.array([-0.03, 0.085]), (0.56, 0.225)        # where it lies (the middle of the heap) and its radii
GLOB_DIR = [(0.5, 0.87), (0.5, -0.87), (-1.0, 0.0)]       # the kit's fling angles, on the ground as the camera sees it
GLOB = {2: (0.20, 0.60, 0.100), 3: (0.42, 0.46, 0.092), 4: (0.56, 0.16, 0.070)}      # frame: (how far out, how high, how big)
GLOB_NEAR = 0.52           # the one flung at the camera goes this much of the way: it must not land below the ground row
HIDE = np.array([0.0, 0.0, 0.56])      # where the puddle and the gouts are kept in every other frame: a point inside the cuirass
PART_H = [(p_["V"][:, 2] - p_["V"][:, 2].min()) / max(float(np.ptp(p_["V"][:, 2])), 1e-6) for p_ in PARTS]      # each vertex's height within its part
_HEAP_CACHE = {}


def _q(R3):
    from mathutils import Matrix
    return Matrix(R3.tolist()).to_quaternion()


def _slerp_r(R0, R1, t):
    q = _q(R0).slerp(_q(R1), float(t))
    return np.array(q.to_matrix())


def heap_target(pc, view_deg):
    """Where a piece comes to rest: (rotation, position of its pivot), in the world as the camera sees it."""
    if (pc, view_deg) in _HEAP_CACHE:
        return _HEAP_CACHE[(pc, view_deg)]
    kind, (x, y), turn, lift, _d, _u = HEAP[pc]
    ls = LS[view_deg]
    if kind == "body":
        R1 = rot("z", view_deg) @ ypr(*turn)
    elif kind == "limb":
        R1 = aim((0, 0, -1), (0, -1, 0), (ls * turn[0], turn[1], turn[2]), (0, 0, 1))
    elif kind == "sword":      # flat on the ground: its length across the picture, an edge towards the camera
        R1 = aim((0, 0, 1), (0, -1, 0), (ls * turn[0], turn[1], turn[2]), (0, -1, 0))
    else:                      # the shield: (the way its face looks, the way its top points)
        R1 = aim((0, -1, 0), (0, 0, 1), (ls * turn[0][0], turn[0][1], turn[0][2]), (ls * turn[1][0], turn[1][1], turn[1][2]))
    V = np.concatenate([p_["V"] for p_ in PARTS if PIECE.get(p_["name"]) == pc and p_["name"] not in GEL]) - PIV[pc]
    z = 0.006 - float((V @ R1.T)[:, 2].min()) + lift
    _HEAP_CACHE[(pc, view_deg)] = (R1, np.array([ls * x, y, z]))
    return _HEAP_CACHE[(pc, view_deg)]


def carry_edge(view_deg, A):
    """The edge as he carries the sword: forward, turned a little to the picture's right (EDGE_ON)."""
    grip = GRIP[view_deg]
    A_ = unitv(A)
    fwd = np.array([0.0, -1.0, 0.0])
    fwd = unitv(fwd - A_ * float(fwd @ A_))
    out = np.cross(A_, fwd)
    if out @ right_dir(view_deg, grip) < 0:
        out = -out
    a_ = math.radians(EDGE_ON[view_deg])
    return fwd * math.cos(a_) + out * math.sin(a_)


def channels(anim, f, view_deg):
    C = base_pose(view_deg)
    cr = CARRY[view_deg]
    G0, A0, SG0 = np.array(cr["G"], dtype=float), unitv(cr["A"]), np.array(cr["SG"], dtype=float)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the cuirass and pauldrons rise a pixel
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... the helm follows a frame late
        heft = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and so does the sword, hefted in the fist
        shd = [0, 0, 0, 0, 1, 1, 1, 0][f]                      # ... the shield settles last
        C.update(t_up=up, h_up=head - up, pitch=-0.8 * math.sin(ph - 0.6), h_pitch=1.0 * math.sin(ph - 1.4),
                 b=(0.006 * math.sin(ph - 0.4), 0.0, 0.0), p_roll=0.6 * math.sin(ph - 0.4), roll=-0.6 * math.sin(ph - 0.4),
                 G=G0 + (0.0, 0.0, px_up(heft)), A=unitv(A0 + (0.024 * math.sin(ph - 1.9), -0.020 * math.sin(ph - 1.9), 0.0)),
                 SG=SG0 + (0.0, 0.0, px_up(shd)), SU=SU0 + (0.012 * math.sin(ph - 2.2), 0.0, 0.0),
                 sway=(0.005 * math.sin(ph - 1.0), 0.0),
                 plume=(0.012 * math.sin(ph - 1.2), 0.010 * math.sin(ph - 2.0), 0.010 * math.sin(ph - 2.0)),
                 # THE OOZE: it shifts under the shells (each pauldron rides the breath a frame or two late, and not together), it
                 # dims and comes back behind the visor, and a bead of it gathers on the pommel, falls and is gone (and half a
                 # loop later one from the shield arm's elbow, which is the one that shows from behind)
                 wob=(IDLE_WOB[0][f], IDLE_WOB[1][f]), eyes=IDLE_EYES[f],
                 drip=(("pommel", DRIP[f]), ("elbow", DRIP[(f + 4) % FRAMES])))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, 0.120, 12.0, WALK_Y[view_deg])     # the sword-side foot lands on 0, the other on 4
        fr = foot_path(f / FRAMES + 0.5, -0.120, -12.0, WALK_Y[view_deg])
        C.update(b=(0.014 * math.sin(ph + 0.5), -0.010, px_up(bob)), p_yaw=-5.0 * c, p_roll=-2.0 * math.sin(ph + 0.5),
                 yaw=5.0 + 4.0 * c, pitch=3.0 + 1.5 * math.cos(2 * ph), roll=3.0 * math.sin(ph + 0.5),
                 h_yaw=1.5 * c, h_pitch=-1.0 + 1.5 * math.cos(2 * ph - 0.8), h_up=lag - bob, h_roll=-1.5 * math.sin(ph + 0.5),
                 G=G0 + (0.008 * math.sin(ph + 0.5), -0.010 + 0.030 * c, px_up(lag)),
                 A=unitv(A0 + (-0.020, 0.060 * math.cos(ph - 0.6), 0.0)),
                 SG=SG0 + (-0.012 + 0.016 * math.sin(ph + 0.5), -0.016 - 0.008 * c, px_up(lag)),
                 SU=SU0 + (0.020 * math.sin(ph + 0.5), 0.020 * math.cos(2 * ph), 0.0),
                 feet=(fl, fr), sway=(-0.010 * math.sin(ph - 0.7), 0.008), flap=0.026 * math.cos(2 * ph - 0.9),
                 plume=(0.016 * math.sin(ph - 0.9), 0.014 + 0.016 * math.cos(2 * ph - 1.2), 0.022 * math.cos(2 * ph - 1.2)))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        if i == FRAMES - 1:      # settled: the carry itself, a pixel high
            C.update(G=G0 + (0.0, 0.0, px_up(1)), A=A0)
        else:
            cv = CUT[view_deg]
            k = cut_pose(view_deg, i)
            to = cv.get("back", CUT_BACK).get(i, 0.0)
            Gk, Ak = lerp(k["G"], G0, to), unitv(lerp(k["A"], A0, to))
            tw = math.radians(k["tw"] - 5.0)
            sw = rot("z", math.degrees(0.8 * tw))            # the shield swings with the shoulders
            dS = np.array(cv.get("sh", {}).get(i, CUT_SH[i])) * (-1.0, 1.0, 1.0)
            SGk = sw @ SG0 + k["b"] * (1.0, 1.0, 0.7) + dS
            SNk = rot("z", math.degrees(0.6 * tw)) @ unitv(cr["SN"])
            px_, py_, pz_ = cv.get("plume", CUT_PLUME)[i]
            sy_, fl_ = CUT_CLOTH[i]
            C.update(b=tuple(k["b"]), p_yaw=k["p_yaw"], pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"],
                     h_pitch=k["h_pitch"], h_yaw=k["h_yaw"], G=Gk, A=Ak,
                     E=unitv(lerp(cut_edge(view_deg, Ak), carry_edge(view_deg, Ak), to)),
                     SG=SGk, SN=SNk, trail=cut_path(view_deg, 44, 0.22) if i == 3 else 0, flash=1 if i == 3 else 0,
                     sway=(0.0, sy_), flap=fl_, plume=(px_, py_, pz_), straight=1 if i in LEVEL else 0,
                     eyes=3 if i in (3, 4) else 2)
            if "show" in cv:       # (s, n) edge-on to the camera: a sliver of the flat
                C["show"] = cv["show"]
            if "smear" in cv and i == 3:      # (s, n) the smear stands upright over the shoulder: the stretch of the cut that shows there
                C["trail"] = cut_path(view_deg, 44, cv["smear"][0], cv["smear"][1])
                C["upright"] = cv["smear"][2:]      # its width in px, old end and new, and its brightest tone
    elif anim == "death":
        # the seal breaks: he jolts and the ooze flares in the slit (1); it bursts out at every joint and the knees go (2);
        # with nothing left inside, the plates come apart as they drop (3) and clatter down in a heap (4); the helm comes
        # to rest on top (5); it lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        C.update(b=(0.0, [0, 0.014, -0.006, 0, 0, 0, 0, 0][i], px_up([0, 1, -3, -4, -4, -4, -4, -4][i])),
                 pitch=[0, -7, 10, 10, 10, 10, 10, 10][i], roll=[0, 2, -4, -4, -4, -4, -4, -4][i],
                 h_pitch=[0, -12, 16, 16, 16, 16, 16, 16][i], h_roll=[0, -3, 6, 6, 6, 6, 6, 6][i],
                 col=COL[i], drain=DRAIN[i], pud=PUD[i], glob=i, eyes=[2, 3, 1, 0, 0, 0, 0, 0][i],
                 plume=(0.0, [0, -0.030, 0.040, 0.020, 0, 0, 0, 0][i], [0, 0.020, -0.030, -0.060, -0.080, -0.080, -0.080, -0.080][i]))
    C["plume"] = (C["plume"][0] + PLUME_LEAN[view_deg], C["plume"][1], C["plume"][2])
    if C["E"] is not None and C["show"] > 0:
        grip = GRIP[view_deg]
        E0 = unitv(np.array(C["E"], dtype=float) - unitv(C["A"]) * float(np.array(C["E"]) @ unitv(C["A"])))
        Ef = edge_for(C["A"], cam_dir(view_deg, grip), E0)
        C["E"] = unitv(E0 * (1.0 - C["show"]) + Ef * C["show"])
    if C["E"] is None:
        C["E"] = carry_edge(view_deg, C["A"])
    return C


def mirror(C):
    """The same pose with left and right exchanged."""
    D = dict(C)
    mx = lambda v: np.array(v, dtype=float) * (-1, 1, 1)
    D["b"] = tuple(mx(C["b"]))
    for k in ("p_yaw", "p_roll", "yaw", "roll", "h_yaw", "h_roll"):
        D[k] = -C[k]
    for k in ("G", "A", "E", "SG", "SN", "SU"):
        D[k] = mx(C[k])
    D["main"] = -C["main"]
    fl, fr = C["feet"]
    D["feet"] = ((-fr[0], fr[1], fr[2], -fr[3], fr[4]), (-fl[0], fl[1], fl[2], -fl[3], fl[4]))
    D["free_r"], D["free_l"] = mx(C["free_l"]), mx(C["free_r"])
    D["sway"] = (-C["sway"][0], C["sway"][1])
    D["plume"] = (-C["plume"][0], C["plume"][1], C["plume"][2])
    D["wob"] = (C["wob"][1], C["wob"][0])
    if C["trail"]:
        D["trail"] = [(mx(g_), mx(a_)) for g_, a_ in C["trail"]]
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
         @ R4(ypr(C["h_yaw"] + HEAD_YAW[view_deg], C["h_pitch"] - hunch, C["h_roll"])))
    M = {"B": B, "P": Pm, "H": H}

    # ---- the sword and the shield, and the hands on them
    G, A, E = np.array(C["G"], dtype=float) + (0, 0, LIFT), unitv(C["A"]), np.array(C["E"], dtype=float)
    SG, SN, SU = np.array(C["SG"], dtype=float) + (0, 0, LIFT), unitv(C["SN"]), np.array(C["SU"], dtype=float)
    mn, of = ("l", "r") if C["main"] > 0 else ("r", "l")
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    LMAX = UA + FA + FIST - 0.004
    shield_m = lambda: T(SG) @ R4(aim((0, -1, 0), (0, 0, 1), SN, SU))
    d = G - sho[mn]                      # the sword comes to the hand: pulled in until the arm reaches
    L = float(np.linalg.norm(d))
    if L > LMAX:
        if L - LMAX > 0.02 and C["free"] == 0 and (anim, f, view_deg) not in REACH_WARN:
            REACH_WARN.append((anim, f, view_deg))
            print(f"[slime] note: {anim} {f} view {view_deg}: the sword was pulled in {L - LMAX:.3f} to reach")
        G = G - d / L * (L - LMAX)
    d = xform(shield_m(), HAND_S) - sho[of]
    L = float(np.linalg.norm(d))
    if L > LMAX:
        SG = SG - d / L * (L - LMAX)
    M["sword"] = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), A, E))
    M["shield"] = shield_m()
    hand = {mn: G, of: xform(M["shield"], HAND_S)}
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    elbow = {}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = B[:3, :3] @ (np.array([sgn * 0.75, 0.55, -0.35]) if n_ == mn or C["free"] > 0 else np.array([sgn * 0.10, 1.0, -0.45]))     # the shield arm's elbow goes back, behind the shield
        if n_ == mn and C.get("straight"):      # the cut has stopped: the forearm lies behind the blade, on its line
            pole = (hand[n_] - A * (FA + FIST)) - sho[n_]
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        elbow[n_] = El
        if n_ == mn and C.get("straight") and (view_deg, int(f)) not in CUT_INFO:
            fa_ = unitv(Hd - El)
            CUT_INFO[(view_deg, int(f))] = (math.degrees(math.asin(-A[2])), float(G[2]), math.degrees(math.acos(min(1.0, float(fa_ @ A)))),
                                             float(np.linalg.norm(hand[n_] - sho[n_])),
                                             project(xform(ROOT, G)), project(xform(ROOT, G + A * BL1)))
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd, ref=A if n_ == mn and C["free"] < 0.5 else (0, -1, 0.3))
    # ---- legs
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(Pm, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * 0.35, -1.0, 0.15))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

    col = float(C["col"])
    W = np.zeros((NV_ALL, 3))
    goo = np.zeros(NV_ALL, dtype=bool)
    sword_v = np.zeros(NV_ALL, dtype=bool)
    xf = {}                  # the collapse: where each piece is now (rotation, the position of its pivot), in the world
    if col > 0:
        for pc, hp in HEAP.items():
            t = min(max((col - hp[4]) / hp[5], 0.0), 1.0)
            M0 = ROOT @ M[PIECE_M[pc]]
            R0, p0 = M0[:3, :3], xform(M0, PIV[pc])
            R1, p1 = heap_target(pc, view_deg)
            pk = lerp(p0, p1, t)
            pk[2] = p0[2] + (p1[2] - p0[2]) * t * t          # it drops as a thing dropped does
            xf[pc] = (_slerp_r(R0, R1, t) if 0 < t < 1 else (R1 if t >= 1 else R0), pk)
    hide = xform(ROOT, HIDE)
    for pi_, p in enumerate(PARTS):
        n = p["name"]
        V = p["V"]
        sl = slice(p["off"], p["off"] + len(p["V"]))
        if n == "puddle":
            goo[sl] = True
            if C["pud"] > 0:
                W[sl] = V * (PUD_R[0] * C["pud"], PUD_R[1] * C["pud"], 1.0) + (PUD_C[0], PUD_C[1], 0.002)
            else:
                W[sl] = hide
            continue
        if n.startswith("glob_"):
            goo[sl] = True
            g_ = GLOB.get(C["glob"])
            if g_:
                dx_, dy_ = GLOB_DIR[int(n[-1])]
                k_ = GLOB_NEAR if dy_ < 0 else 1.0
                W[sl] = V * g_[2] * (1.0, 1.0, 0.9) + (dx_ * g_[0] * k_, PUD_C[1] + dy_ * g_[0] * k_, g_[1] + (0.06 if dy_ < 0 else 0.0))
            else:
                W[sl] = hide
            continue
        if n == "plume":         # the horsehair bends from its root
            V = V.copy()
            V += (PL_T ** 1.6)[:, None] * np.array(C["plume"])[None, :]
        elif n in ("tab_f", "tab_b"):
            V = V.copy()
            low = TAB_V ** 1.5
            V[:, 0] += low * C["sway"][0]
            V[:, 1] += low * (C["sway"][1] + (-C["flap"] if n == "tab_f" else C["flap"]))
        elif n in ("pauldron_l", "pauldron_r") and any(C["wob"]):      # the ooze shifts under a shell: it rides a pixel late
            V = V + (0.0, 0.0, px_up(C["wob"][0 if n.endswith("_l") else 1]))
        pc = PIECE.get(n)
        if pc in xf:
            Wp = (V - PIV[pc]) @ xf[pc][0].T + xf[pc][1]
        else:
            Wp = xform(ROOT, xform(M[p["m"]], V))
        if n in GEL and C["drain"] > 0:      # the gel pours down: the low end of each part reaches the ground first, the rest follows it in
            d_ = float(C["drain"])
            k_ = np.clip(2.0 * d_ - PART_H[pi_], 0.0, 1.0)
            k_ = k_ * k_ * (3 - 2 * k_)
            mid = Wp[:, :2].mean(0)
            thin = 1.0 - 0.55 * min(2.0 * d_, 1.0)
            xy = mid + (Wp[:, :2] - mid) * thin
            xy = xy + (PUD_C + (xy - PUD_C) * 0.55 - xy) * (k_ * d_)[:, None]
            Wp = np.concatenate([xy, (Wp[:, 2] * (1 - k_) + 0.004 * k_)[:, None]], 1)
        if col > 0:
            Wp[:, 2] = np.maximum(Wp[:, 2], 0.004)
        elif GROUPS[p["group"]] in ("sword", "shield"):
            Wp[:, 2] = np.maximum(Wp[:, 2], 0.004)
        W[sl] = Wp
        sword_v[sl] = GROUPS[p["group"]] == "sword"
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    over[goo & (W[:, 2] > 0.05)] = 0.0                       # (a gout in the air is not standing on anything)
    if col > 0:              # the heap lies where he stood: if anything of it lies nearer than his toes it is moved whole, never squashed
        lo = float(over.min())
        if lo < 0:
            W[:, 1] -= lo / math.sin(ELEV)
            over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
            over[goo & (W[:, 2] > 0.05)] = 0.0
    if anim == "attack":         # a blade that reaches towards the camera draws below the feet, as it does in the base sprite
        over[sword_v] = 0.0
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
    SWM = ROOT @ M["sword"]
    trail = []
    if C["trail"]:           # where the end of the blade has just been (the tip, and the blade's direction there), oldest first
        for Gt, At in C["trail"]:
            trail.append((xform(ROOT, Gt + (0.0, 0.0, LIFT) + At * (BL1 - 0.02)), ROOT[:3, :3] @ At))
    drips = []
    for src, stage in (C["drip"] or ()):
        if stage:
            at = xform(ROOT, (G - A * 0.098) if src == "pommel" else (elbow[of] - (0.0, 0.0, 0.052)))
            drips.append((at, stage))
    return dict(view=view_deg, trail=trail, drips=drips, W=W, C=C, HB=HB, BB=BB, PB=PB, SWM=SWM, M={k: ROOT @ v for k, v in M.items()},
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]), body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]),
                edge=xform(SWM, np.array([0.0, 0.0, BL1 - 0.05])))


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
print(f"[slime] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}; "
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
# become line; 9 = never.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _s in ("r", "l"):
    _gap(f"arm_{_s}f", f"hand_{_s}", 9.0)
    _gap(f"shin_{_s}", f"foot_{_s}", 0.045)
    _gap(f"thigh_{_s}", f"shin_{_s}", 0.030)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.040)
    _gap(f"hand_{_s}", "sword", 9.0)
    _gap(f"hand_{_s}", "shield", 0.030)
    _gap(f"arm_{_s}f", "shield", 0.030)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    _gap("torso", f"arm_{_s}u", 0.035)
    _gap("torso", f"arm_{_s}f", 0.035)
    _gap("torso", f"pauld_{_s}", 0.022)
    _gap(f"arm_{_s}u", f"pauld_{_s}", 0.022)
    _gap("head", f"pauld_{_s}", 0.030)
for _a, _b in (("torso", "pelvis"), ("head", "plume"), ("pelvis", "cloth"), ("torso", "cloth")):
    _gap(_a, _b, 9.0)
_gap("torso", "head", 0.030)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
CAST_DROP = float(arg("--castdrop", 0.30))


def fx_layer(P):
    """A hard glint of steel where the cut lands. -> int8 map: 0 nothing, 1 dark, 2 mid, 3 core."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)

    def put(x, y, t):
        if 2 <= x < CELL - 2 and 2 <= y < CELL - 2:
            out[y, x] = max(out[y, x], t)

    if C["flash"]:
        ex, ey = (int(round(v)) for v in project(P["edge"]))
        ey = min(max(ey, 6), BOT_ROW - 4)
        ex = min(max(ex, 6), CELL - 7)
        level = not C.get("upright")      # the cut stopped level: nothing of its light hangs below the blade's line (s, n: the blade stands in the picture)
        for d in range(1, 4):
            for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if level and sy > 0 and d > 1:
                    continue
                put(ex + sx * d, ey + sy * d, 3 if d == 1 else 2 if d == 2 else 1)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            if level and sy > 0:
                continue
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
    img[deep] = REG_DEEPC[r[deep]]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    line &= (reg != RI["gold"]) | (g == G_SWORD)       # trim is too thin to give up pixels
    # ---- seams: where a plate lies on another plate of the same assembly, the under one's edge pixel is dark
    seam = np.zeros(solid.shape, dtype=bool)
    pt_ = B["part"]
    holds = 1.0 if prev is None else np.where(prev["seam"], 0.5, 1.0)
    for dy, dx in N4:
        npt, nd, ns = shifted(pt_, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        seam |= solid & ns & (FAMILY[npt] != FAMILY[pt_]) & (B["dep"] - nd > SEAM_GAP * holds)
    seam &= PLATE[r] & ~grow(line)                     # one dark pixel is a line; two are a smudge
    img[seam] = REG_SEAMC[r[seam]]
    img[line] = C_LINE
    # ---- the ooze behind the visor: a point of light for each eye, where the slit shows it (C["eyes"]: 0 out, 1 low, 2 lit, 3 flaring)
    eyes = []
    lvl = int(C.get("eyes", 2))
    eye_row = int(math.floor(float(np.mean([project(xform(P["HB"], e_))[1] for e_ in EYES]))))      # both on one row
    for e_ in EYES:
        ex_, ey_ = int(math.floor(project(xform(P["HB"], e_))[0])), eye_row
        if 0 < ex_ < CELL - 1 and 0 < ey_ < CELL - 1 and solid[ey_, ex_] and reg[ey_, ex_] == RI["visor"] and (ex_, ey_) not in eyes:
            eyes.append((ex_, ey_))
    if len(eyes) == 2 and abs(eyes[0][0] - eyes[1][0]) == 1:      # never two eyes side by side: the farther one is not seen
        eyes = eyes[:1] if P["HB"][0, 1] > 0 else eyes[1:]
    if lvl >= 3:             # flaring: the whole slit is lit behind them
        img[solid & (reg == RI["visor"]) & ~line] = C_OOZE[1]
    if lvl > 0:
        for ex_, ey_ in eyes:
            img[ey_, ex_] = C_EYES[lvl]

    # ---- the swing's smear behind the figure; the outline over everything; the glint on top
    fl = fx_layer(P)
    ringm = ~solid & grow(solid)
    sm = np.zeros(solid.shape, dtype=np.int8)
    if P["trail"]:           # a hard smear where the end of the blade has just been: a thin tail that widens and brightens to the blade
        tp = project(np.array([t_[0] for t_ in P["trail"]]))
        bd = project(np.array([t_[0] - 0.2 * t_[1] for t_ in P["trail"]])) - tp       # towards the hilt, on screen
        n_ = len(tp)
        cut_ = 0
        for i_ in range(n_ - 1):
            for u_ in np.linspace(0, 1, 6, endpoint=False):
                age = (i_ + u_) / (n_ - 1)             # 0 old ... 1 at the blade
                p_ = tp[i_] * (1 - u_) + tp[i_ + 1] * u_
                d_ = bd[i_] * (1 - u_) + bd[i_ + 1] * u_
                d_ = d_ / max(float(np.linalg.norm(d_)), 1e-6)
                if C.get("upright"):      # (s, n) the blade comes down along the line of sight: the smear's width lies across the picture
                    d_ = np.array([-1.0 if P["view"] == 0 else 1.0, 0.0])
                wid = 1.2 + 2.6 * age                  # px, measured in from the tip's path
                top_ = 4
                if C.get("upright"):
                    wid, top_ = C["upright"][0] + (C["upright"][1] - C["upright"][0]) * age, C["upright"][2]
                for w_ in np.arange(0.0, wid, 0.5):
                    xi, yi = int(math.floor(p_[0] + d_[0] * w_)), int(math.floor(p_[1] + d_[1] * w_))
                    if 3 <= xi < CELL - 3 and 3 <= yi < BOT_ROW:
                        tone = (top_ if age > 0.62 else top_ - 1 if age > 0.30 else top_ - 2) - (1 if w_ >= 1.5 else 0)
                        sm[yi, xi] = max(sm[yi, xi], tone)
                    elif yi < BOT_ROW:
                        cut_ += 1
        if cut_:
            print(f"[slime] note: view {P['view']}: the smear leaves the cell's 3 px margin ({cut_} samples dropped)")
        sm[solid | ringm] = 0
    for k_ in (1, 2, 3, 4):
        img[sm == k_] = C_TRAIL[k_]
    img[ringm] = C_OUT
    for k, name in ((1, "dark"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    # ---- the drips: a bead of ooze gathers, falls and splashes (hard pixels; hidden where something stands in front of it)
    dr = np.zeros(solid.shape, dtype=np.int8)

    def _drop(pw, c_):
        px_, py_ = project(pw)
        xi, yi = int(math.floor(px_)), min(int(math.floor(py_)), BOT_ROW)
        if 3 <= xi < CELL - 3 and 3 <= yi <= BOT_ROW and not (solid[yi, xi] and B["dep"][yi, xi] < 6.0 - float(np.dot(pw, VIEW)) - 0.03):
            dr[yi, xi] = c_
        return xi, yi

    for at, stage in P["drips"]:
        if stage == 1:
            _drop(at, 3)
        elif stage == 2:
            xi, yi = _drop(at, 3)
            _drop(at - (0.0, 0.0, PXZ), 4)
        elif stage in DRIP_FALL:
            low = at - (0.0, 0.0, min(DRIP_FALL[stage], at[2] - 0.02))
            _drop(low + (0.0, 0.0, PXZ), 3)
            _drop(low, 4)
        else:                # on the ground under it
            g_ = np.array([at[0], at[1], 0.0])
            for dx_ in ((-1, 0, 1) if stage == 5 else (0,)):
                _drop(g_ + (dx_ / S_PX, 0.0, 0.0), 3 if stage == 5 else 2)
    for k in (2, 3, 4):
        img[dr == k] = C_OOZE[k - 1]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, sm[..., None] / 4.0, dr[..., None] / 4.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, spec=spec, seam=seam, deep=deep), ref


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
        bot = float((W @ UPV).min())
        S_VIEW[deg] = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)))
    S_PX = S_VIEW[deg]
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    return AY


if "--probe" in ARGV:      # where the parts land on screen in each still (rows and columns), for checking a pose by numbers
    for dname, deg in DIRS:
        seat(deg)
        Wp = pose("idle", 0, deg)["W"]
        for p in PARTS:
            sc = project(Wp[p["off"]:p["off"] + len(p["V"])])
            print(f"[probe] {dname:>2} {p['name']:<12} cols {sc[:, 0].min():5.1f}..{sc[:, 0].max():5.1f}  rows {sc[:, 1].min():5.1f}..{sc[:, 1].max():5.1f}")
cells, refs, bodyrows, idle0, helm = {}, {}, {}, {}, {}
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    AY_VIEW[dname] = seat(deg)
    print(f"[slime] {dname}: scale {S_PX:.2f} px/unit ({100 * S_PX / S_FIT - 100:+.1f}% against se)")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"] @ UPV).min()) for f_ in range(FRAMES))
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"[slime] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if (f == 0 and anim in ("attack", "death") or f == FRAMES - 1 and anim == "attack") and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # the very picture the idle shows: no pop going in, none coming out
                elif f == FRAMES - 1 and anim == "death":
                    pass                                          # the last two frames are one picture: he lies still
                else:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                if f == 0 and anim == "idle":
                    idle0[(dname, "idle")] = (img, state, ref)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                gr_ = bufs[f][0]["grp"]
                rows_ = np.nonzero((state["solid"] & (gr_ != G_SWORD) & (gr_ != G_SHIELD) & (gr_ != G_PLUME)).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                hy_, hx_ = np.nonzero(state["solid"] & (gr_ == GROUPS.index("head")))
                helm[(dname, anim, f)] = (int(hy_.min()) - 1, float(hx_.mean())) if len(hy_) else (0, 0.0)
    print(f"[slime] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[slime] colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"[slime] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[slime] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells:
        continue
    cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
    cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"[slime] {d_}: base sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no plume, sword, shield) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; whole sprite rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        bt_, bb_ = bodyrows[(dname, "idle", 0)]
        print(f"[slime] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; body rows {bt_}..{bb_}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
        u_, n_ = np.unique(cells[(d_, "idle", 0)][cells[(d_, "idle", 0)] >= 0], return_counts=True)
        print(f"[slime] {d_} still, pixels a colour: " + " ".join(f"{PAL[i]}:{k}" for i, k in sorted(zip(u_.tolist(), n_.tolist()), key=lambda t: -t[1])))
for d_, _deg in DIRS:      # rule 3 and the settled end of the death, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[slime] {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
              f"attack 7 vs idle 0 = {df((d_, 'attack', 7), (d_, 'idle', 0))}, death 0 vs idle 0 = {df((d_, 'death', 0), (d_, 'idle', 0))}, "
              f"death 6 vs 7 = {df((d_, 'death', 6), (d_, 'death', 7))}, death 5 vs 6 = {df((d_, 'death', 5), (d_, 'death', 6))}, "
              f"walk 7 vs walk 0 = {df((d_, 'walk', 7), (d_, 'walk', 0))}")
worst = {"attack": (99, None), "death": (99, None)}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim in worst and m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    if m < 3 or ys.max() > (BOT_ROW + 4 if anim == "attack" else BOT_ROW) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[slime] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[slime] {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # how far he drops into the blow: the top of the helm and of the body, row by frame
    if (dname, "attack", 0) in cells:
        print(f"[slime] {dname:>2} attack, helm top row / helm centre column by frame: " +
              " ".join(f"{f}:{helm[(dname, 'attack', f)][0]}/{helm[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for dname, deg_ in DIRS:   # the cut stops level: the blade's angle below the horizontal (body space), the hand's height, the bend at the wrist
    if (deg_, LEVEL[0]) in CUT_INFO:
        print(f"[slime] {dname:>2} cut, frame: blade below level / hand z / wrist bend / arm of {UA + FA + FIST:.3f}:  " +
              "  ".join(f"{f_}: {CUT_INFO[(deg_, f_)][0]:+.1f} / {CUT_INFO[(deg_, f_)][1]:.3f} / {CUT_INFO[(deg_, f_)][2]:.0f} / {CUT_INFO[(deg_, f_)][3]:.3f}" for f_ in LEVEL))
        print(f"[slime] {dname:>2} cut, in the picture, hand (col, row) -> point:  " +
              "  ".join(f"{f_}: ({CUT_INFO[(deg_, f_)][4][0]:.1f}, {CUT_INFO[(deg_, f_)][4][1]:.1f}) -> ({CUT_INFO[(deg_, f_)][5][0]:.1f}, {CUT_INFO[(deg_, f_)][5][1]:.1f})" for f_ in LEVEL))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"[slime] smallest cell margin in the {a_}: {m_} px ({w_})")


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk") else n - 1)]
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
        wide = a in ("attack", "death")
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
            fr.append(c[8:78] if a in ("attack", "death") else c[14:78, 8:72])
        rows_.append(np.concatenate(fr, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 2))

cur = {d: load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")}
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
    # the family, in the game's own order of rank, him in the middle of it, and his Slime Blob beside him: at 4x, and at 1x under it
    row = [load_rgba(n) for n in LINEUP[:2] if os.path.exists(n)] + [to_rgba(cells[("se", "idle", 0)])]
    row += [load_rgba(n) for n in [BLOB_SE] + LINEUP[2:] if os.path.exists(n)]
    big_ = sheet(row, lambda c: c[14:78, 12:76], 4, (BG_SAND, BG_DARK))
    small_ = sheet(row, lambda c: c[14:78, 12:76], 1, (BG_SAND, BG_DARK))
    pad_ = np.zeros((small_.shape[0], big_.shape[1], 4), np.uint8)
    pad_[..., :3], pad_[..., 3] = hex_rgb("202024"), 255
    pad_[:, :small_.shape[1]] = small_
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate([big_, pad_], 0))
    for d in [d for d, _ in DIRS]:
        z = to_rgba(cells[(d, "idle", 0)])[18:76, 10:74]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print("[slime]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[slime] gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "slime_knight.blend"))
    print("[slime] wrote", os.path.join(OUT, "slime_knight.blend"))
print(f"[slime] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
