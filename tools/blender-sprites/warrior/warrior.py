"""Warrior -- the game's pixel warrior (public/sprites/pixel/warrior_*.png) reworked: built and
posed in Blender, drawn as hard pixel art in the language of the pixel roster. The pipeline is
the knight's (a copy of ../knight2/knight.py, which this file never touches or runs); the
character and his whirlwind are new.

  blender -b --factory-startup -P tools/blender-sprites/warrior/warrior.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender,
ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region /
normal / depth buffers, and the picture is then DECIDED per pixel -- which material, which of
its tones, outline, overlap line, rim -- straight in palette colours.

The warrior: the same man as the base sprite -- plain grey steel plate inside a thin dark-red
outline, a CLOSED helm with a dark sight (no face), a red plume, a brown leather belt, a
baldric and an apron of leather tabs, leather gloves, and a long two-handed claymore with a
brass guard and pommel. No shield. He is leaner and plainer than the knights: a soldier. The
steel is lit from the upper left by a side key (--steel, --key) and kept darker than theirs.

Small marks (the sight, the breaths, the buckle, the baldric, the cuffs) are not geometry: they
are painted in the model's REST space (decals(), below) and looked up per ray, so they sit
still on the body however it moves.

TWO HANDS, EIGHT REAL VIEWS: one body in every view, both hands on the grip, the RIGHT hand
uppermost (next to the guard); only the camera turns. All eight directions are ray-cast
(s se e ne n nw w sw); nothing is mirrored. The carry (CARRY) is ONE pose in body space, the same
in every view: an upright guard on his right -- both fists in front of his right hip and lower
chest, clear of the body, the torso turned forty degrees to that side, the claymore standing
at sixty-six degrees and leaning out to his right. Being steep, it is seen at nearly its full
length from every side, and it is on his right whichever way he faces: picture-left from in
front, picture-right from behind, before his face seen from the side. Four views turn it by
ten degrees at most so that it clears the helm (CARRY_NUDGE); it never crosses his centre line.
At the carry the blade is drawn twice the model's thickness (CARRY_THICK), so that edge-on it
is a 2 px edge and not a hair; in the sweep it is the model's own.
(Before: each view had a heading of its own and the sword changed sides -- warrior.before-carry.py,
out_before_carry; then one carry, low and flat, a short sword from three sides -- warrior.carry-r1.py,
out_carry_r1. carry_compare.png shows all three.)

The attack is the whirlwind (SPIN): 0 the carry; 1, 2 he winds back and coils, sinking; 3 (the
blow) he is a quarter of the way round, dropped on bent knees, the claymore level at arm's
length; 4, 5, 6 he goes on round, a full turn anticlockwise seen from above (the ROOT turns:
`spin`), and 7 is the carry again. He pivots on the anchor: the feet take small steps on the
spot and the figure is set back down on row 72 in every frame; nothing travels. The trail is
the arc the point has just swept -- part of a level circle, so a flat ellipse on screen -- drawn
in hard pixels, steel-white with a red edge, tapering with age, and hidden where it passes
behind him (shade()). SPIN_V holds the few frames a view needs turned a little so that the
blade is not end-on to it; SPIN_SHOW pitches the level blade's flat a little towards the camera
in the sweep so that it is more than a line (a small, deliberate cheat on true perspective).

Death: he turns as he falls and comes to rest ACROSS the picture (LIE), never end-on, with the
claymore on the ground beside him on the camera's side (LAY).

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row
72 (anchor (40, 72)), no ground shadow; warrior_<dir>.png, warrior_<dir>_{idle,walk,attack,
death}.png (8 frames), warrior_corpse_<dir>.png for all eight dirs. Plus compare.png (current /
new, se and ne), eight.png (the eight stills in compass order), lineup.png (beside the knight,
orc, necromancer and rogue, read from their out folders), corpses.png, all.gif (a row a
direction: idle, walk, attack, death), attack.gif (attack-sheets.cjs: the eight attacks in a
grid) and review sheets in out/_views.

Options (after `--`):
  --dirs se,ne   only these directions        --anims idle,walk     --quick  stills only
  --ss 4   rays per pixel, each way            --no-gif              --blend  also save warrior.blend
  --out <dir>   --elev 30   --scale <px/unit>  --no-cast  no cast shadows
  --steel "t0,t1,t2,glint,gradient,seamgap,deep"   --key "x,y,z"   --rim <tone>   --castdrop 0.30
  --blade <length>   --show <0..1>   --lay "u,v"   --probe
  --carry "gx,gy,gz,heading,rise,roll"   --nudge "view:dheading:drise,..."   --carry-report  (blade and helm px per still)
(--dirs, --anims and --quick skip the roster-palette report, the sheets of all eight and the gif.)

Model axes: X = side (+X is his LEFT), -Y = front, Z = up.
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
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
LINEUP = [os.path.abspath(os.path.join(HERE, "..", *p_)) for p_ in (       # the reworked units he stands beside (lineup.png)
    ("knight2", "out_true", "knight_se.png"), ("orc", "true", "out", "orc_se.png"), ("necromancer", "out", "necromancer_se.png"),
    ("rogues", "out", "rogue", "rogue_se.png"))]
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "warrior"
if HANDS != "true":
    sys.exit("[warrior] only --hands true is built")

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 32, 72  # the base knight's helm top (outline row; its plume rises to 27) and feet, se still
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
# Every colour is named here; nothing else can reach a cell. All of them are roster colours
# (taken from the union of the existing stills); most are the base knight's own.
OUTLINE = "340a05"       # the roster's rule: the darkest shade of the unit's own hue (the base warrior's dark red)
RAMPS = {  # shadow, base, light, highlight, rim
    "steel":   ("4a4f5c", "667080", "8d97a6", "b4bdc9", "dde3ec"),
    "scuff":   ("4a4f5c", "4a4f5c", "667080", "8d97a6", "b4bdc9"),     # a tone under the plate it is scratched into
    "groove":  ("332c3f", "4a4f5c", "4a4f5c", "667080", "667080"),     # the line between two lames
    "mail":    ("17141f", "2a2636", "332c3f", "453f52", "453f52"),
    "brass":   ("7d5a36", "a37c4c", "b28a52", "b28a52", "b28a52"),     # the guard, the pommel, the buckle: the base warrior's own
    "plume":   ("7e0c0a", "be3735", "df6a54", "df6a54", "df6a54"),
    "sight":   ("0d0b12", "17141f", "17141f", "17141f", "17141f"),     # the dark of the closed helm's sight
    "strap":   ("3a2718", "5b3f26", "7d5a36", "7d5a36", "7d5a36"),     # leather over the plate: belt, baldric
    "leather": ("17141f", "3a2718", "5b3f26", "5b3f26", "5b3f26"),
    "hide":    ("3a2718", "5d3b2e", "7d5a36", "7d5a36", "7d5a36"),     # the leather apron under the belt
    "blade":   ("4a4f5c", "667080", "8d97a6", "b4bdc9", "dde3ec"),
    "edge":    ("8d97a6", "b4bdc9", "dde3ec", "dde3ec", "dde3ec"),
    "sole":    ("17141f", "241f2e", "241f2e", "241f2e", "241f2e"),
}
FX = {"dark": "8d97a6", "mid": "b4bdc9", "core": "dde3ec", "red": "be3735", "reddk": "7e0c0a"}
NEW_COLOURS = set()
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_LINE = ci("17141f")     # the line where one plate stands in front of another: the roster's shared near-black, as in the base knight's joints
C_FX = {k: ci(v) for k, v in FX.items()}

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("steel",   "steel",   1.0,  0.05, 0.48, 0.92, int(arg("--rim", 2)), True),
    ("scuff",   "scuff",   1.3,  0.05, 0.48, 0.92, -1, True),
    ("groove",  "groove",  1.5,  0.00, 9.0, 9.0, -1, False),
    ("mail",    "mail",    0.9,  0.00, 0.60, 9.0, -1, False),
    ("brass",   "brass",   1.5, -0.05, 0.66, 9.0, -1, False),
    ("plume",   "plume",   1.2,  0.10, 0.80, 9.0, -1, False),
    ("sight",   "sight",   1.6,  9.0, 9.0, 9.0, -1, False),
    ("strap",   "strap",   1.4, -0.05, 0.62, 9.0, -1, False),
    ("leather", "leather", 1.3, -0.05, 0.50, 9.0, -1, False),
    ("hide",    "hide",    1.1, -0.25, 0.45, 9.0, -1, True),
    ("blade",   "blade",   1.3,  0.10, 0.55, 0.93, -1, False),
    ("edge",    "edge",    1.5, -0.30, 0.50, 9.0, -1, False),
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
_ST = [float(v) for v in arg("--steel", "0.50,0.80,0.95,0.99,0.25,9,0.22").split(",")]     # (for trying tones: t0, t1, t2, glint, gradient, seam gap, deep)
_ST += [9.0] * (7 - len(_ST))
DEEP = _ST[6]              # plate this far of N.L under its shade tone (turned right away from the light, or in a cast shadow) goes to C_DEEP
for _r in ("steel", "scuff"):
    REG_T0[RI[_r]], REG_T1[RI[_r]], REG_T2[RI[_r]] = _ST[0], _ST[1], _ST[2]
REG_SPEC = np.array([_ST[3] if r[0] == "steel" else 9.0 for r in REGIONS])     # N.L above which plate throws a hard glint (ramp[4])
# The pixel roster's convention for plate: every piece is lighter at its top and darker at its foot.
# How much the height within its own part (0 foot .. 1 top) adds to N.L:
REG_GRAD = np.array([_ST[4] if r[0] in ("steel", "scuff") else 0.0 for r in REGIONS])
# Seen from behind he is in his own shadow, as the base knight's back is: plate drops by this much of N.L per view
REG_EXPO = np.array([1.0 if r[0] in ("steel", "scuff", "blade") else 0.0 for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
C_SEAM = ci("332c3f")     # the edge of one plate lying on another (the base knight's joint colour)
C_DEEP = ci(arg("--deepc", "453f52"))
SEAM_GAP = _ST[5]          # how far the nearer plate must stand proud (model units; a pixel is about 0.02)
PLATE = np.array([r[0] in ("steel", "scuff") for r in REGIONS])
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
GROUPS = ["", "pelvis", "torso", "head", "plume", "pauld_r", "pauld_l", "cloth",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "sword"]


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
SHO = np.array([0.184, 0.000, 0.640])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.104, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.165, 0.155, 0.035        # upper arm, forearm, wrist -> the fist's centre (longer than the knight's: two hands must meet on one grip)
TH, SH = 0.173, 0.178                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.075])     # the ankle, in the foot's own frame

# ---- the cuirass: narrow at the waist, a globe of a chest (a little leaner than the knight's)
TORSO = [(0.445, 0.126, 0.108, 0.0, 0.000), (0.485, 0.124, 0.106, 0.0, -0.002), (0.540, 0.158, 0.134, 0.0, -0.016),
         (0.605, 0.174, 0.146, 0.0, -0.020), (0.658, 0.158, 0.126, 0.0, -0.006), (0.705, 0.090, 0.088, 0.0, 0.000)]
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
    part("blade_" + ("l" if _sx > 0 else "r"), superellipsoid(0.114, 0.058, 0.118, 0.9, 0.9, U=12, V=8, c=(_sx * 0.074, 0.098, 0.600)),
         "steel", group="torso", m="B", caster=False)
part("gorget", tube([(0.672, 0.114, 0.106), (0.704, 0.100, 0.096), (0.736, 0.106, 0.102)], seg=20, sub=2), "mail", group="torso",
     m="B", caster=False)

# ---- pauldrons: a plain shell on each shoulder (smaller than the knight's: a soldier's)
PA_L = SHO + (0.026, 0.0, 0.026)
PA_R = PA_L * (-1, 1, 1)
for _n, _c in (("l", PA_L), ("r", PA_R)):
    part(f"pauldron_{_n}", superellipsoid(0.164, 0.196, 0.126, 0.75, 0.85, U=18, V=10, c=tuple(_c)), "steel", group=f"pauld_{_n}",
         m="B")

# ---- hips: mail under a leather belt and a fauld of two lames, longer over each thigh (the tassets)
part("hips", superellipsoid(0.292, 0.232, 0.170, c=(0.0, 0.0, 0.388)), "mail", group="pelvis", m="P")
part("belt", tube([(0.440, 0.144, 0.122), (0.458, 0.152, 0.129), (0.476, 0.144, 0.122)], seg=28, sub=1,
                  caps=(False, False)), "strap", group="pelvis", center=axis_center, m="P")
FA_NU, FA_NV = 56, 6
FA_TOP = 0.452


def fauld_hem(a):
    d = (math.degrees(a) + 180) % 360 - 180            # 0 = front
    front = max(0.0, 1.0 - (abs(abs(d) - 40) / 30.0) ** 2)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 70.0) ** 2)
    return 0.366 - 0.052 * front + 0.016 * back


def fauld_r(v):
    return 0.146 + 0.044 * v ** 0.9, 0.122 + 0.046 * v ** 0.9


def fauld_fn(u, v):
    a = 2 * math.pi * u
    z = FA_TOP - (FA_TOP - fauld_hem(a)) * v
    rx, ry = fauld_r(v)
    return (rx * math.sin(a), -ry * math.cos(a), z)


part("fauld", band(fauld_fn, FA_NU, FA_NV), "steel", "mail", group="pelvis", center=axis_center, m="P")

# ---- a leather apron from under the belt, front and back
TAB_TOP, TAB_BOT, TAB_W = 0.448, 0.318, 0.050


def tab_fn(sign):
    def fn(u, v):
        z = TAB_TOP - (TAB_TOP - TAB_BOT) * v
        vf = min((FA_TOP - z) / (FA_TOP - fauld_hem(0.0 if sign < 0 else math.pi)), 1.0)
        return ((2 * u - 1) * TAB_W * (1.0 - 0.25 * v ** 2), sign * (fauld_r(max(vf, 0.0))[1] + 0.014), z)
    return fn


TAB_NU, TAB_NV = 6, 8
P_TABF = part("tab_f", grid(tab_fn(-1.0), TAB_NU, TAB_NV), "hide", "hide", group="cloth", center=lambda p: (p[0], 1.0, p[2]),
              m="P", caster=False)
P_TABB = part("tab_b", grid(tab_fn(1.0), TAB_NU, TAB_NV), "hide", "hide", group="cloth", center=lambda p: (p[0], -1.0, p[2]),
              m="P", caster=False)
TAB_V = np.array([j / TAB_NV for j in range(TAB_NV + 1) for _ in range(TAB_NU + 1)])

# ---- the helm (origin = the neck pivot): a closed dome and a visor that juts a little, with a dark sight across it
HELM_C = np.array([0.0, -0.008, 0.112])
part("helm", superellipsoid(0.280, 0.292, 0.268, 0.85, 0.90, U=24, V=14, c=tuple(HELM_C)), "steel", group="head", m="H")
FACE_C, FACE_S = np.array([0.0, -0.106, 0.060]), (0.178, 0.104, 0.150)
part("visor", superellipsoid(FACE_S[0], FACE_S[1], FACE_S[2], 0.55, 0.60, U=16, V=8, c=tuple(FACE_C)), "steel", group="head", m="H",
     caster=False)
SIGHT_Z = (0.074, 0.106)                     # the sight: a dark slit across the visor ...
BREATH_Z = 0.010                             # ... and a slot down from its middle to here
# the plume: red horsehair from the crown, up, back and down
_PLUME = catmull([(0.0, 0.020, 0.226), (0.0, 0.030, 0.304), (0.0, 0.092, 0.356), (0.0, 0.172, 0.350), (0.0, 0.230, 0.310),
                  (0.0, 0.250, 0.258)], 3)
P_PLUME = part("plume", sweep(_PLUME, lambda t: 0.036 + 0.050 * math.sin(math.pi * min(t * 1.25, 1.0)) ** 0.8 * (1 - 0.40 * t),
                              seg=8, up=(1, 0, 0), flat=0.80), "plume", group="plume", m="H", caster=False)
_pn = len(_PLUME)
PL_T = np.array([i / (_pn - 1) for i in range(_pn) for _ in range(8)] + [0.0, 1.0])

# ---- arms (built hanging down -Z from the joint): rerebrace, couter, vambrace, a leather glove
_ua = tube([(0.030, 0.034, 0.034), (0.0, 0.051, 0.053), (-0.085, 0.047, 0.049), (-UA, 0.044, 0.046)], seg=16)
_fa = tube([(0.015, 0.046, 0.048), (-0.045, 0.060, 0.063), (-0.110, 0.054, 0.057), (-FA, 0.048, 0.050)], seg=16)
_couter = superellipsoid(0.112, 0.118, 0.090, 0.8, 0.8, U=12, V=8, c=(0.0, 0.012, 0.0))
_fist = superellipsoid(0.106, 0.112, 0.106, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "mail", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "steel", group=f"arm_{_n}f", caster=False)
    part(f"couter_{_n}", _couter, "steel", group=f"arm_{_n}f", caster=False, m=f"fa_{_n}")
    part(f"fist_{_n}", _fist, "leather", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: cuisse, poleyn, greave, sabaton
_th = tube([(0.030, 0.054, 0.058), (0.0, 0.068, 0.078), (-0.080, 0.063, 0.072), (-TH, 0.055, 0.061)], seg=16)
_sh = tube([(0.020, 0.052, 0.058), (-0.040, 0.061, 0.070), (-0.110, 0.053, 0.061), (-SH, 0.048, 0.054)], seg=16)
_poleyn = superellipsoid(0.118, 0.114, 0.102, 0.8, 0.8, U=12, V=8, c=(0.0, -0.036, 0.004))
_boot = superellipsoid(0.110, 0.190, 0.094, 0.75, 0.85, U=12, V=6, c=(0.0, -0.028, 0.047))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "steel", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "steel", group=f"shin_{_n}", caster=False)
    part(f"poleyn_{_n}", _poleyn, "steel", group=f"shin_{_n}", caster=False, m=f"sh_{_n}")
    part(f"foot_{_n}", _boot, "steel", group=f"foot_{_n}", caster=False)

# ---- the claymore (origin = the UPPER hand on the grip, +Z up the blade, the edges towards -Y and +Y, the flats
# towards -X and +X). The lower hand holds the grip HAND2 further down, above the pommel.
BL0, BL1, BLW = 0.074, float(arg("--blade", 0.660)), 0.055      # where the blade starts and ends, and its half width
HAND2 = 0.088
_BLADE = [(-BLW, BL0), (-BLW * 0.86, BL1 - 0.110), (-BLW * 0.50, BL1 - 0.034), (0.0, BL1), (BLW * 0.50, BL1 - 0.034),
          (BLW * 0.86, BL1 - 0.110), (BLW, BL0)]
_SPINE = [(-0.013, BL0), (-0.013, BL1 - 0.150), (0.0, BL1 - 0.085), (0.013, BL1 - 0.150), (0.013, BL0)]
TIP_PT = np.array([0.0, 0.0, BL1 - 0.03])
EDGE_PT = np.array([0.0, -BLW, 0.36])                # on the leading edge, two thirds up
part("grip", tube([(-HAND2 - 0.048, 0.016, 0.016), (0.050, 0.016, 0.016)], seg=8, sub=1), "leather", group="sword", caster=False, m="sword")
part("pommel", superellipsoid(0.054, 0.054, 0.052, U=8, V=6, c=(0.0, 0.0, -HAND2 - 0.062)), "brass", group="sword", caster=False, m="sword")
part("guard", superellipsoid(0.040, 0.250, 0.036, 0.5, 0.5, U=10, V=6, c=(0.0, 0.0, 0.060)), "brass", group="sword", caster=False,
     m="sword")
part("blade_edge", plate(_BLADE, 0.024, (0.0, 0.30)), "edge", group="sword", smooth=False, caster=False, m="sword")
part("blade", plate(_SPINE, 0.036, (0.0, 0.30)), "blade", group="sword", smooth=False, caster=False, m="sword")

PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("helm",)
G_SWORD, G_PLUME = GROUPS.index("sword"), GROUPS.index("plume")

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
    # the helm is closed: a dark sight across the visor, a breath slot down from its middle; a low comb over the crown
    vis = steel & ((names == "visor") | (names == "helm")) & (y < -0.020)
    reg[vis & (z > SIGHT_Z[0]) & (z < SIGHT_Z[1])] = RI["sight"]
    reg[vis & (y < -0.060) & (z > BREATH_Z) & (z <= SIGHT_Z[0]) & (ax < 0.013)] = RI["sight"]
    # the cuirass: the line of the spine behind; a leather baldric from the right shoulder to the left hip, front and back
    cu = steel & (names == "cuirass")
    reg[cu & (y > 0.05) & (ax < 0.010) & (z > 0.505) & (z < 0.670)] = RI["groove"]
    reg[steel & ((names == "blade_l") | (names == "blade_r")) & (ax < 0.034)] = RI["groove"]      # the spine, between the shoulder blades
    bald = np.abs(0.628 * (x - 0.0) + 0.778 * (z - 0.578)) < 0.017
    reg[steel & ((names == "cuirass") | (names == "plackart") | (names == "blade_l") | (names == "blade_r")) & bald] = RI["strap"]
    for n_ in ("l", "r"):
        reg[steel & (names == f"ua_{n_}") & (z < -UA + 0.028)] = RI["mail"]          # mail in the crook of the elbow
        reg[steel & (names == f"fa_{n_}") & (z < -FA + 0.030)] = RI["leather"]       # the glove's cuff
        reg[(names == f"foot_{n_}") & (z < 0.018)] = RI["sole"]
        reg[steel & (names == f"th_{n_}") & (z > -0.050)] = RI["mail"]                # mail between the fauld and the cuisse
    reg[(names == "belt") & (y < 0) & (ax < 0.030)] = RI["brass"]                    # the buckle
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
# All channels below are written for ONE arrangement: the claymore on the +X side, the upper hand on the grip the +X hand.
# Every view shows the mirror image of that (GRIP -1): his RIGHT hand is uppermost on the grip, nearest the guard, and the
# sword stands at his right shoulder, in all eight views. Only the camera turns; nothing is mirrored in the picture.
GRIP = {d: -1 for _, d in ALL_DIRS}
# The carry: ONE guard on his right, defined once in body space and used in all eight views. Both fists on the grip in
# front of his right hip, the right hand uppermost, the torso turned to that side (CARRY_YAW) so that the far hand reaches;
# the blade stands steeply and leans out to his right. Steep, because a blade with a large level component is a stub from
# every view that looks along it. Only the camera differs between views -- so the blade is picture-left when he faces us,
# picture-right from behind, before his face from the side: always his right.
# --carry: the upper hand G (channel space: sword side +x, forward -y), the blade's heading (degrees from straight ahead,
# + towards the sword side), how steeply it rises, and the roll of its flat (0: the flat faces front and back).
# CARRY_NUDGE (view: heading, rise): se and nw lean it ten degrees further out, e and w ten degrees further forward (and e
# stands it seven degrees straighter), so that it clears the helm; it stays on his right of his centre line.
def _carry(g, heading, rise):
    h, r = math.radians(heading), math.radians(rise)
    return dict(G=g, A=(math.sin(h) * math.cos(r), -math.cos(h) * math.cos(r), math.sin(r)))


_CA = [float(v) for v in arg("--carry", "0.200,-0.150,0.570,80,66,0").split(",")]      # gx, gy, gz, heading, rise, the flat's roll
CARRY_ROLL = _CA[5]
CARRY_NUDGE = {45: (10.0, 0.0), 90: (-10.0, 7.0), 225: (10.0, 0.0), 270: (-10.0, 0.0)}
if arg("--nudge"):
    for _n in arg("--nudge").split(","):
        _d, _dh, _dr = _n.split(":")
        CARRY_NUDGE[int(_d)] = (float(_dh), float(_dr))
CARRY = {d: _carry(tuple(_CA[:3]), _CA[3] + CARRY_NUDGE.get(d, (0.0, 0.0))[0], _CA[4] + CARRY_NUDGE.get(d, (0.0, 0.0))[1]) for _, d in ALL_DIRS}
CARRY_THICK = float(arg("--thick", 2.0))         # the blade's thickness at the carry, times the model's (see channels())
CARRY_YAW = float(arg("--cyaw", 40.0))           # the torso is turned a little to the sword side, so that the far hand reaches the grip

HEAD_BACK = -(CARRY_YAW - 9.0)       # the head's yaw on the torso: he looks ahead (a little to the sword side), not where the chest does

FALL = {0: -1, 45: -1, 90: -1, 135: 1, 180: 1, 225: 1, 270: -1, 315: -1}      # death: -1 falls on his back, +1 on his face; always away from the camera
HUNCH_V = {0: HUNCH, 45: HUNCH, 90: HUNCH, 135: 2.0, 180: 2.0, 225: 2.0, 270: HUNCH, 315: HUNCH}
HEAD_YAW = {0: 0.0, 45: -20.0, 90: -10.0, 135: -12.0, 180: 0.0, 225: 12.0, 270: 10.0, 315: 20.0}     # the head turns a little into the picture
PLUME_LEAN = {0: -0.085, 45: 0.150, 90: 0.0, 135: 0.0, 180: -0.060, 225: float(arg("--pl225", -0.20)), 270: 0.0, 315: -0.150}  # seen end-on the plume falls to one side: behind him
FEET0 = ((0.118, -0.008, 0.0, 8.0, 0.0), (-0.118, -0.008, 0.0, -8.0, 0.0))   # x, y, z, toe-out, pitch (sword side, far side)
# In the diagonal views the foot on the far side stands half a step towards the camera, so that the two
# stand side by side in the picture (a square, planted stance) instead of one above the other.
_FD = float(arg("--fd", 0.020))
FEET_V = {45:  ((0.118, -0.008 + _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 - _FD, 0.0, -8.0, 0.0)),
          315: ((0.118, -0.008 - _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 + _FD, 0.0, -8.0, 0.0)),
          135: ((0.118, -0.008 - _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 + _FD, 0.0, -8.0, 0.0)),
          225: ((0.118, -0.008 + _FD, 0.0, 8.0, 0.0), (-0.118, -0.008 - _FD, 0.0, -8.0, 0.0)),
          90:  ((0.130, -0.050, 0.0, 8.0, 0.0), (-0.130, 0.040, 0.0, -8.0, 0.0)),      # side on, he stands fore and aft
          270: ((0.130, 0.080, 0.0, 8.0, 0.0), (-0.130, -0.070, 0.0, -8.0, 0.0))}
FREE_R, FREE_L = np.array([-0.300, -0.050, 0.340]), np.array([0.300, -0.050, 0.340])

# The sword is held edge-forward, as a sword is. So facing the camera or away (s, n) the blade is seen
# edge-on and thin; side on (e) it shows its whole flat. The value is how many degrees it is turned
# from that, towards the picture's right, so that the thin views keep a sliver of the flat.
EDGE_ON = {0: 20.0, 45: 12.0, 90: 0.0, 135: 12.0, 180: 20.0, 225: 12.0, 270: 0.0, 315: 12.0}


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


# The scale and the ground row of each view are fitted on a still (seat()). They are fitted on the stance the approved
# sweep was fitted on (the torso turned 20 degrees, the hands where they were then), not on the present carry, so that a
# change to the carry cannot move a pixel of the other frames.
FIT_REF = False


def base_pose(view_deg):
    cr = SPIN_SETTLE[view_deg] if FIT_REF else CARRY[view_deg]
    if FIT_REF:
        return dict(base_pose_(view_deg, cr), yaw=20.0, h_yaw=-12.0)
    return base_pose_(view_deg, cr)


def base_pose_(view_deg, cr):
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # pelvis (and all above it)
        t_up=0.0, yaw=CARRY_YAW, pitch=0.0, roll=0.0,                # torso, about the waist (t_up in px)
        h_yaw=HEAD_BACK, h_pitch=0.0, h_roll=0.0, h_up=0.0,   # head, on top of the torso (it looks ahead, not where the chest does)
        G=np.array(cr["G"], dtype=float), A=unitv(cr["A"]), E=None, main=1,          # sword: upper hand, blade direction, edge direction
        feet=FEET_V.get(view_deg, FEET0), sway=(0.0, 0.0), flap=0.0, plume=(0.0, 0.0, 0.0),
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, slide=0.0,
        spin=0.0, kv=1.0, ring=None, flash=0, show=0.0, thick=CARRY_THICK)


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


# ---- the whirlwind: every swing he makes is a full spin, the claymore swept level in a circle round him.
# He is right-handed, so the blow goes from his right round to his left and he turns with it: anticlockwise seen from
# above (s -> e -> n -> w). He winds the blade back off the shoulder and coils away from it (1, 2), lets go (3: the blade
# passes the side his target stands on, at full reach, his knees bent), and the turn carries him right round -- his back,
# his other side (4, 5, 6) -- until he stands at the carry again (7). He pivots where he stands: the whole figure is
# turned about the point between his feet (SPIN psi), so his centre never leaves the anchor; nothing steps towards the
# target and nothing slides.
# Per frame: psi = how far the whole man has turned (degrees, anticlockwise, real space: NOT mirrored with the channels),
# drop (px), hips' yaw and the torso's yaw on top of it (channel space: + is towards the sword side, i.e. winding up),
# torso pitch, roll, g = the blade's heading in the torso's own turn (0 = straight out to the sword side, + = further
# back), tilt = how much the blade points up, the upper hand (torso's turn, x to the sword side), head yaw and pitch
# (channel), arc = the degrees of sweep trail behind the point, and how much of the view's own carry is left (0..1).
SPIN = {
    1: dict(psi=-10.0, drop=-1, p_yaw=5.0, yaw=14.0, pitch=3.0, roll=1.0, g=0.0, tilt=0.42, G=(0.090, -0.215, 0.560), h_yaw=-14.0,
            h_pitch=2.0, arc=0.0, kv=0.5, cut=0.0),
    2: dict(psi=-25.0, drop=-5, p_yaw=10.0, yaw=25.0, pitch=10.0, roll=4.0, g=0.0, tilt=0.26, G=(0.110, -0.185, 0.600), h_yaw=-40.0,
            h_pitch=5.0, arc=0.0, kv=0.0, cut=0.0),
    3: dict(psi=85.0, drop=-8, p_yaw=-3.0, yaw=-5.0, pitch=13.0, roll=-9.0, g=0.0, tilt=0.0, G=(0.075, -0.215, 0.690), h_yaw=-16.0,
            h_pitch=-6.0, arc=150.0, kv=0.0, cut=1.0),
    4: dict(psi=170.0, drop=-7, p_yaw=0.0, yaw=0.0, pitch=11.0, roll=-9.0, g=0.0, tilt=0.0, G=(0.060, -0.215, 0.680), h_yaw=-16.0,
            h_pitch=-5.0, arc=125.0, kv=0.0, cut=1.0),
    5: dict(psi=250.0, drop=-5, p_yaw=0.0, yaw=0.0, pitch=8.0, roll=-7.0, g=0.0, tilt=0.0, G=(0.050, -0.215, 0.650), h_yaw=-12.0,
            h_pitch=-4.0, arc=110.0, kv=0.0, cut=1.0),
    6: dict(psi=322.0, drop=-3, p_yaw=3.0, yaw=8.0, pitch=4.0, roll=-3.0, g=4.0, tilt=0.10, G=(0.055, -0.215, 0.600), h_yaw=-6.0,
            h_pitch=0.0, arc=70.0, kv=0.3, cut=0.6),
}
SPIN_SHOW = float(arg("--show", 0.30))      # in the sweep the flat lies level (the edge leads); it is pitched this much towards the camera, to be seen
# Where a frame's blade would point straight away from the camera it would be hidden behind him, so that view takes
# the turn in slightly different steps (the blow itself, frame 3, is the same in every view).
SPIN_V = {
    0:   {5: dict(psi=228.0), 6: dict(psi=305.0)},
    180: {3: dict(psi=105.0)},
    90:  {1: dict(cut=1.0, tilt=-0.05), 4: dict(psi=205.0), 5: dict(psi=265.0), 6: dict(psi=325.0)},
    270: {1: dict(cut=1.0, g=-25.0)},
    315: {2: dict(g=30.0), 6: dict(psi=350.0, p_yaw=0.0, yaw=0.0, g=-10.0)},
}


# The sweep (frames 3..6) is the approved one and is kept to the pixel. Its last frame (6) eases a little (15 %) towards
# where the hands will settle; that was written when each view had a carry of its own, and those places are kept here
# for that one frame only, so that nothing in the sweep moved when the carry became one. (Frames 0, 1 and 7 use CARRY.)
_SETTLE = {0: ((0.110, -0.215, 0.520), 80.0, 48.0), 45: ((0.050, -0.235, 0.510), -45.0, 38.0), 90: ((0.075, -0.235, 0.505), 0.0, 40.0),
           135: ((0.075, -0.235, 0.505), 0.0, 38.0), 180: ((0.110, -0.215, 0.520), 80.0, 48.0), 225: ((0.075, -0.235, 0.505), 0.0, 38.0),
           270: ((0.075, -0.235, 0.505), 0.0, 40.0), 315: ((0.080, -0.240, 0.500), 45.0, 40.0)}
SPIN_SETTLE = {d: _carry(*v) for d, v in _SETTLE.items()}
SPIN_SETTLE_LEAN = {225: 0.0}          # ... and the plume's lean of that frame


def spin_key(view_deg, i):
    return {**SPIN[i], **SPIN_V.get(view_deg, {}).get(i, {})}


SPIN_FEET = ((0.146, -0.004, 0.0, 14.0, 0.0), (-0.146, -0.004, 0.0, -14.0, 0.0))      # the stance he turns on: square and a little wide
SPIN_STEP = {3: (0.0, 0.020), 4: (0.022, 0.0), 5: (0.0, 0.022), 6: (0.016, 0.0)}      # he shuffles round: the foot (sword side, far side) off the ground
# What follows the turn a frame late: the plume (x, y, z at its tip, head space; x is towards the far side, where the
# turn leaves it) and the apron (sway to the far side, flare)
SPIN_PLUME = {1: (0.0, 0.010, 0.0), 2: (0.040, 0.0, 0.010), 3: (-0.110, 0.050, 0.060), 4: (-0.130, 0.060, 0.075), 5: (-0.125, 0.060, 0.070),
              6: (-0.080, 0.040, 0.040)}
SPIN_APRON = {1: (0.0, 0.0), 2: (0.010, 0.010), 3: (-0.034, 0.075), 4: (-0.040, 0.090), 5: (-0.036, 0.080), 6: (-0.016, 0.036)}


# Where only the point of a toe touches the ground row its pixel is not drawn and the foot ends a row high: in those
# frames (found by the report's "feet bottom row") he is set this much of a pixel lower.
SPIN_SEAT = {(0, 4): 0.6, (90, 3): 1.1, (270, 3): 0.6}


def spin_pose(view_deg, i):
    """Attack frame i (1..6), channel space: body channels and the sword."""
    k = spin_key(view_deg, i)
    Y = math.radians(k["p_yaw"] + k["yaw"])
    Rz = rot("z", math.degrees(Y))
    b = np.array([0.0, 0.0, px_up(k["drop"])])
    g = math.radians(k["g"])
    A = unitv(Rz @ np.array([math.cos(g), math.sin(g), k["tilt"]]))
    G = b + Rz @ np.array(k["G"])
    return dict(b=b, A=A, G=G)


# ---- how he lies. A body seen end-on (feet first or head first) is a mound, so he turns as he falls and
# comes to rest ACROSS the picture, never along the line of sight: LIE is the view angle the body has when it
# is down (he faces s at 0 and ends as if he had faced 310, and so on; the turn is at most 50 degrees). Seen
# from in front he goes over on to his back, from behind on to his face (FALL), so the head is always the far end.
LIE = {0: -50.0, 45: 62.0, 90: 80.0, 135: 118.0, 180: 230.0, 225: 242.0, 270: 280.0, 315: 298.0}
# Where the claymore lands: its upper hand's place along the body (u: 0 at his heels, towards his head) and beside it on
# the camera's side (v), so that it is not hidden behind him: beside him, the point past his feet.
LAY = (0.520, 0.340)
if arg("--lay"):
    LAY = tuple(float(v_) for v_ in arg("--lay").split(","))
BODY_MID = 0.36          # the middle of all that along u: this point of the corpse lies under the anchor


def lie_frame(view_deg):
    """-> head direction and camera-side direction on the ground (world x, y), and the world x that centres the corpse."""
    th = math.radians(LIE[view_deg])
    back = np.array([-math.sin(th), math.cos(th)])
    h = back if FALL[view_deg] < 0 else -back
    v = np.array([-h[1], h[0]])
    if v[1] > 0:
        v = -v
    return h, v, -BODY_MID * h[0]


def carry_edge(view_deg, A, roll=None):
    """The edge as he carries the sword: up and down. It lies on the pauldron on its back edge, as it falls when a blade
    held upright in both fists is let back on to the shoulder; so its flat stands upright too, and shows wherever the
    blade is seen from the side."""
    A_ = unitv(A)
    up = np.array([0.0, 0.0, 1.0])
    E0 = unitv(up - A_ * float(up @ A_))
    roll = CARRY_ROLL if roll is None else roll
    if roll == 0.0:
        return E0
    r = math.radians(roll)
    return unitv(E0 * math.cos(r) + np.cross(A_, E0) * math.sin(r))


def channels(anim, f, view_deg):
    C = base_pose(view_deg)
    cr = SPIN_SETTLE[view_deg] if FIT_REF else CARRY[view_deg]
    G0, A0 = np.array(cr["G"], dtype=float), unitv(cr["A"])
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the cuirass and pauldrons rise a pixel
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... the helm follows a frame late
        heft = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... and so does the sword, in both fists
        C.update(t_up=up, h_up=head - up, pitch=-0.8 * math.sin(ph - 0.6), h_pitch=1.0 * math.sin(ph - 1.4),
                 b=(0.006 * math.sin(ph - 0.4), 0.0, 0.0), p_roll=0.6 * math.sin(ph - 0.4), roll=-0.6 * math.sin(ph - 0.4),
                 G=G0 + (0.0, 0.0, px_up(heft)), A=unitv(A0 + (0.020 * math.sin(ph - 1.9), -0.016 * math.sin(ph - 1.9), 0.0)),
                 sway=(0.005 * math.sin(ph - 1.0), 0.0),
                 plume=(0.012 * math.sin(ph - 1.2), 0.010 * math.sin(ph - 2.0), 0.010 * math.sin(ph - 2.0)))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, 0.120, 12.0, WALK_Y[view_deg])     # the sword-side foot lands on 0, the other on 4
        fr = foot_path(f / FRAMES + 0.5, -0.120, -12.0, WALK_Y[view_deg])
        # the claymore has weight: it comes down with each step a frame after he does, and its point nods on after that
        C.update(b=(0.014 * math.sin(ph + 0.5), -0.010, px_up(bob)), p_yaw=-5.0 * c, p_roll=-2.0 * math.sin(ph + 0.5),
                 yaw=CARRY_YAW + 3.0 * c, pitch=3.5 + 1.5 * math.cos(2 * ph), roll=2.5 * math.sin(ph + 0.5),
                 h_yaw=HEAD_BACK + 1.5 * c, h_pitch=-1.0 + 1.5 * math.cos(2 * ph - 0.8), h_up=lag - bob, h_roll=-1.5 * math.sin(ph + 0.5),
                 G=G0 + (0.006 * math.sin(ph + 0.5), -0.004, px_up(lag)),
                 A=unitv(A0 + (0.0, 0.0, -0.085 * max(0.0, math.cos(2 * ph - 1.5)) + 0.030 * max(0.0, -math.cos(2 * ph - 1.5)))),
                 feet=(fl, fr), sway=(-0.010 * math.sin(ph - 0.7), 0.008), flap=0.026 * math.cos(2 * ph - 0.9),
                 plume=(0.016 * math.sin(ph - 0.9), 0.014 + 0.016 * math.cos(2 * ph - 1.2), 0.022 * math.cos(2 * ph - 1.2)))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        if i == FRAMES - 1:      # settled: the carry itself, a pixel high
            C.update(G=G0 + (0.0, 0.0, px_up(1)), A=A0)
        else:
            k = spin_key(view_deg, i)
            sp = spin_pose(view_deg, i)
            kv = k["kv"]
            Gc, Ac = (G0, A0) if i < 3 else (np.array(SPIN_SETTLE[view_deg]["G"], dtype=float), unitv(SPIN_SETTLE[view_deg]["A"]))
            Gk, Ak = lerp(sp["G"], Gc, kv * 0.5), unitv(lerp(sp["A"], Ac, kv * 0.5))
            Es = unitv(np.cross(Ak, (0.0, 0.0, 1.0))) if abs(Ak[2]) < 0.95 else np.array([0.0, -1.0, 0.0])      # the edge leads the sweep
            if SPIN_SHOW > 0:
                Ef = edge_for(Ak, cam_dir(view_deg + k["psi"], GRIP[view_deg]), Es)
                Es = unitv(Es * (1.0 - SPIN_SHOW) + Ef * SPIN_SHOW)
            f0, f1 = FEET_V.get(view_deg, FEET0), SPIN_FEET
            lift = SPIN_STEP.get(i, (0.0, 0.0))
            feet = tuple(tuple(lerp(a_, b_, 1.0 - kv)) for a_, b_ in zip(f0, f1))
            feet = tuple((ft[0], ft[1], ft[2] + lf, ft[3], ft[4]) for ft, lf in zip(feet, lift))
            C.update(b=tuple(sp["b"]), p_yaw=k["p_yaw"], yaw=k["yaw"], pitch=k["pitch"], roll=k["roll"],
                     h_yaw=k["h_yaw"], h_pitch=k["h_pitch"], G=Gk, A=Ak,
                     E=unitv(lerp(carry_edge(view_deg, Ak, None if i < 3 else 0.0), Es, k["cut"])), spin=k["psi"], kv=kv, feet=feet,
                     ring=dict(arc=k["arc"]) if k["arc"] > 0 else None, flash=1 if i == 3 else 0,
                     thick=lerp(1.0, CARRY_THICK, 0.5) if i == 1 else 1.0,
                     sway=(SPIN_APRON[i][0], 0.0), flap=SPIN_APRON[i][1], plume=SPIN_PLUME[i])
    elif anim == "death":
        # struck (1), the knees go (2), he topples (3, 4), hits the ground (5), lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        fd = FALL[view_deg]                                     # -1: onto his back, +1: onto his face
        fall = [0, 0, 0.14, 0.46, 0.86, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        if fd < 0:
            fr_, fl_ = np.array([-0.330, 0.060, 0.440]), np.array([0.310, 0.060, 0.400])        # the arms by his sides, on the ground
            feet = ((0.112, -0.020 - 0.02 * lie, 0.0, 22.0 * lie + 8, 0.0), (-0.108, -0.015 - 0.035 * lie, 0.0, -8.0 - 18.0 * lie, 0.0))
        else:
            fr_, fl_ = np.array([-0.300, -0.170, 0.780]), np.array([0.340, -0.110, 0.450])      # one arm thrown up beside his head
            feet = ((0.118, 0.000, 0.0, 30.0 * lie + 10, 0.0), (-0.112, 0.020, 0.0, -10.0 - 22 * lie, 0.0))
        C.update(fall=fall * fd, slide=lie_frame(view_deg)[2],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -3, -3, 0, 0, 0, 0][i])),
                 pitch=[0, 12, 6, 0, 0, 0, 0, 0][i] * fd - HUNCH * lie * (1.0 if fd < 0 else 0.5),
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i], yaw=CARRY_YAW * (1 - lie),
                 h_pitch=[0, 18, 10, 6, 0, 0, 0, 0][i] * fd + (-10.0 * lie if fd < 0 else 0.0),
                 h_yaw=HEAD_BACK * (1 - lie) + (22.0 if fd < 0 else 44.0) * lie, h_roll=6.0 * lie,
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet,
                 plume=(0.070 * lie, 0.030 * lie * fd, -0.100 * lie) if fd < 0 else (0.050 * lie, -0.220 * lie, 0.060 * lie))
    lean = SPIN_SETTLE_LEAN.get(view_deg, PLUME_LEAN[view_deg]) if anim == "attack" and 3 <= int(f) % FRAMES <= 6 else PLUME_LEAN[view_deg]
    C["plume"] = (C["plume"][0] + lean * (1.0 - abs(C["fall"])) * C["kv"], C["plume"][1], C["plume"][2])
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
    for k in ("G", "A", "E"):
        D[k] = mx(C[k])
    D["main"] = -C["main"]
    fl, fr = C["feet"]
    D["feet"] = ((-fr[0], fr[1], fr[2], -fr[3], fr[4]), (-fl[0], fl[1], fl[2], -fl[3], fl[4]))
    D["free_r"], D["free_l"] = mx(C["free_l"]), mx(C["free_r"])
    D["sway"] = (-C["sway"][0], C["sway"][1])
    D["plume"] = (-C["plume"][0], C["plume"][1], C["plume"][2])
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


def view_expo(deg):
    """Seen from behind he is in his own shadow: how much N.L the plate loses, by the way he faces (smooth, for the spin)."""
    return -0.05 * min(max((-math.cos(math.radians(deg)) - 0.30) / 0.40, 0.0), 1.0)


def fit_pose(view_deg):
    """The still the views' scale and ground row are fitted on (see FIT_REF)."""
    global FIT_REF
    FIT_REF = True
    try:
        return pose("idle", 0, view_deg)
    finally:
        FIT_REF = False


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    if GRIP[view_deg] < 0:
        C = mirror(C)
    kv = C["kv"]
    turn = (LIE[view_deg] - view_deg) * ease(min(abs(C["fall"]), 1.0))       # he turns as he falls (LIE)
    ROOT = R4(rot("z", view_deg + turn + C["spin"]))
    Ri = ROOT[:3, :3].T
    hunch = HUNCH_V[view_deg]
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + hunch, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + HEAD_YAW[view_deg] * (1.0 - abs(C["fall"])) * kv, C["h_pitch"] - hunch, C["h_roll"])))
    M = {"B": B, "P": Pm, "H": H}

    # ---- the claymore, and both hands on it: the main hand at the grip's origin, the other HAND2 below it
    G, A, E = np.array(C["G"], dtype=float) + (0, 0, LIFT), unitv(C["A"]), np.array(C["E"], dtype=float)
    mn, of = ("l", "r") if C["main"] > 0 else ("r", "l")
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    LMAX = UA + FA + FIST - 0.004
    for _it in range(3):                 # the sword comes to the hands: pulled in until both arms reach
        for n_, off_ in ((mn, 0.0), (of, -HAND2)):
            d = G + A * off_ - sho[n_]
            L = float(np.linalg.norm(d))
            if L > LMAX:
                if L - LMAX > 0.012 and _it == 0 and C["free"] == 0 and (anim, f, view_deg, n_) not in REACH_WARN:
                    REACH_WARN.append((anim, f, view_deg, n_))
                    print(f"[warrior] note: {anim} {f} view {view_deg}: the sword was pulled in {L - LMAX:.3f} for the {'upper' if n_ == mn else 'lower'} hand")
                G = G - d / L * (L - LMAX)
    if C["drop"] > 0:        # it leaves his hands, turns over and lies beside the body
        t = ease(C["drop"])
        h_, v_, sl_ = lie_frame(view_deg)
        sx, sy = np.array([sl_, 0.0]) + LAY[0] * h_ + LAY[1] * v_
        ax_, ay_ = -h_
        Gd = Ri @ np.array([sx, sy, 0.022])
        Ad = Ri @ unitv((ax_, ay_, 0.0))
        Ed = Ri @ unitv((-ay_, ax_, 0.0))
        G = lerp(G, Gd, t) + (0, 0, 0.16 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ad, t ** 1.3) + (0, 0, 0.30 * math.sin(math.pi * t)))
        E = unitv(lerp(E, Ed, t))
    M["sword"] = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), A, E)) @ np.diag([C["thick"], 1.0, 1.0, 1.0])
    hand = {mn: G, of: G - A * HAND2}
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = B[:3, :3] @ np.array([sgn * 0.75, 0.55, -0.35])
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd, ref=A if C["free"] < 0.5 else (0, -1, 0.3))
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

    fall = C["fall"]
    if fall != 0:            # the whole body goes over, about its heels (or its toes)
        fd = 1.0 if fall > 0 else -1.0
        ang = 90.0 * ease(min(abs(fall), 1.0)) + (4.0 if abs(fall) > 1.0 else 0.0)
        piv = np.array([0.0, -0.20 if fd > 0 else 0.16, 0.0])
        Fa = T(piv + (0, fd * 0.30 * ease(min(abs(fall), 1.0)), 0)) @ R4(rot("x", fd * ang)) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    body = np.zeros(NV_ALL, dtype=bool)
    sword_v = np.zeros(NV_ALL, dtype=bool)
    for p in PARTS:
        n = p["name"]
        V = p["V"]
        if n == "plume":         # the horsehair bends from its root
            V = V.copy()
            V += (PL_T ** 1.6)[:, None] * np.array(C["plume"])[None, :]
        elif n in ("tab_f", "tab_b"):
            V = V.copy()
            low = TAB_V ** 1.5
            V[:, 0] += low * C["sway"][0]
            V[:, 1] += low * (C["sway"][1] + (-C["flap"] if n == "tab_f" else C["flap"]))
        Vr = xform(M[p["m"]], V)
        isbody = GROUPS[p["group"]] != "sword"
        if fall != 0 and isbody:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        elif not isbody:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
        body[p["off"]:p["off"] + len(p["V"])] = isbody
        sword_v[p["off"]:p["off"] + len(p["V"])] = GROUPS[p["group"]] == "sword"
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if fall != 0:            # a body lies where it fell: it is moved whole on to the ground row, never squashed
        lo = float(over.min())       # (and what it dropped with it: the nearest of them all touches the ground row)
        W[:, 1] -= (lo if lo < 0 else lo * ease(abs(fall) / 0.5)) / math.sin(ELEV)
        W[body, 0] += C["slide"] * ease(abs(fall))
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    if anim == "attack":         # the feet stand on the ground row; a blade that sweeps round in front of them may draw lower
        over[sword_v] = 0.0
    dz = 0.0
    if anim == "attack":         # the spin: whichever foot is nearest the camera stands on the ground row; he is moved whole, never squashed
        dz = -float(over[~sword_v].min()) / math.cos(ELEV) if C["spin"] != 0.0 else -float(np.minimum(over, 0.0).min()) / math.cos(ELEV)
        dz -= SPIN_SEAT.get((view_deg, f), 0.0) / S_PX / math.cos(ELEV)
        W[:, 2] += dz
    else:
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    if fall != 0:
        Fw = ROOT @ Fa
        HB, BB, PB = Fw @ H, Fw @ B, Fw @ Pm
    else:
        HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
    SWM = T((0.0, 0.0, dz)) @ ROOT @ M["sword"]
    ring = None
    if C["ring"]:            # where the point has just been: the last `arc` degrees of its circle round him, oldest first
        tip = xform(SWM, np.array([0.0, 0.0, BL1 - 0.012]))
        ring = dict(pts=[rot("z", -d_) @ tip for d_ in np.linspace(C["ring"]["arc"], 0.0, int(C["ring"]["arc"] / 3) + 2)])
    return dict(view=view_deg, facing=view_deg + turn + C["spin"], ring=ring, W=W, C=C, HB=HB, BB=BB, PB=PB, SWM=SWM,
                M={k: ROOT @ v for k, v in M.items()},
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]), body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]),
                edge=xform(SWM, np.array([0.0, 0.0, BL1 - 0.05])))


# ---- the fit: in the se still the top of the helm lands on row TOP_ROW + 1 and the
# lowest point of the figure on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    W = fit_pose(45)["W"]
    top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
    feet = np.concatenate([W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] for n in ("foot_l", "foot_r")])
    bot = (feet @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)))
    AY = TOP_ROW + 0.60 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
print(f"[warrior] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}; "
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
RING_W = (1.2, 3.4)        # the sweep trail's width in px: at its old end, at the blade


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
        for d in range(1, 4):
            for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                put(ex + sx * d, ey + sy * d, 3 if d == 1 else 2 if d == 2 else 1)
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

    # ---- tone: hard steps of N.L; a cast shadow takes the plate down to its shade tone, never to black
    v = B["nrm"] @ KEY
    vg = v + REG_GRAD[np.maximum(reg, 0)] * (B["hb"] - 0.55) + REG_EXPO[np.maximum(reg, 0)] * view_expo(P["facing"])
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
    img[deep] = C_DEEP

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    line &= (reg != RI["brass"]) | (g == G_SWORD)       # trim is too thin to give up pixels
    # ---- seams: where a plate lies on another plate of the same assembly, the under one's edge pixel is dark
    seam = np.zeros(solid.shape, dtype=bool)
    pt_ = B["part"]
    holds = 1.0 if prev is None else np.where(prev["seam"], 0.5, 1.0)
    for dy, dx in N4:
        npt, nd, ns = shifted(pt_, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        seam |= solid & ns & (FAMILY[npt] != FAMILY[pt_]) & (B["dep"] - nd > SEAM_GAP * holds)
    seam &= PLATE[r] & ~grow(line)                     # one dark pixel is a line; two are a smudge
    img[seam] = C_SEAM
    img[line] = C_LINE
    # ---- the sweep trail: the circle the point has just drawn round him, seen as a flat ellipse. What passes behind
    # him is hidden by him; what passes in front is drawn over him. Hard pixels: steel-white, a thin red edge outside.
    fl = fx_layer(P)
    ringm = ~solid & grow(solid)
    sm = np.zeros(solid.shape, dtype=np.int8)        # 0 none, 1 dark red, 2 red, 3 steel, 4 light, 5 white
    smd = np.full(solid.shape, 99.0)                 # how far from the camera the trail is there
    if P["ring"]:
        pts = np.array(P["ring"]["pts"])
        tp, td = project(pts), 6.0 - pts @ VIEW
        cen = project(np.array([0.0, 0.0, float(pts[-1][2])]))
        n_ = len(tp)
        cut_ = 0
        for i_ in range(n_ - 1):
            tg = tp[i_ + 1] - tp[i_]
            nr = np.array([-tg[1], tg[0]])
            nr = nr / max(float(np.linalg.norm(nr)), 1e-6)
            if nr @ (cen - tp[i_]) < 0:
                nr = -nr                               # towards the middle of the circle, on screen
            for u_ in np.linspace(0, 1, 5, endpoint=False):
                age = (i_ + u_) / (n_ - 1)             # 0 old ... 1 at the blade
                p_ = tp[i_] * (1 - u_) + tp[i_ + 1] * u_
                d_ = td[i_] * (1 - u_) + td[i_ + 1] * u_
                wid = RING_W[0] + (RING_W[1] - RING_W[0]) * age ** 1.3      # px, measured in from the point's path
                for w_ in np.arange(-1.0 if age > 0.10 else 0.0, wid, 0.5):
                    xi, yi = int(math.floor(p_[0] + nr[0] * w_)), int(math.floor(p_[1] + nr[1] * w_))
                    if 3 <= xi < CELL - 3 and 3 <= yi < CELL - 3:
                        if w_ < 0:
                            t_ = 2 if age > 0.45 else 1
                        else:
                            t_ = 5 if age > 0.62 else 4 if age > 0.30 else 3
                        if t_ >= 3 or sm[yi, xi] == 0 or (sm[yi, xi] < 3 and t_ > sm[yi, xi]):
                            if not (t_ < 3 and sm[yi, xi] >= 3):
                                sm[yi, xi] = max(sm[yi, xi], t_) if (t_ >= 3) == (sm[yi, xi] >= 3) or sm[yi, xi] == 0 else (t_ if t_ >= 3 else sm[yi, xi])
                        smd[yi, xi] = min(smd[yi, xi], d_)
                    else:
                        cut_ += 1
        if cut_:
            print(f"[warrior] note: view {P['view']}: the trail leaves the cell's 3 px margin ({cut_} samples dropped)")
        near = np.where(solid, B["dep"], 99.0)       # the figure's own depth there (for its outline: the nearest of the pixels beside it)
        nb_ = np.minimum.reduce([shifted(near, dy, dx, 99.0) for dy, dx in N4])
        near = np.where(solid, near, np.where(ringm, nb_, 99.0))
        sm[(solid | ringm) & ~(smd < near - 0.03)] = 0      # behind him: hidden
    img[ringm] = C_OUT
    for k_, c_ in ((1, C_FX["reddk"]), (2, C_FX["red"]), (3, C_FX["dark"]), (4, C_FX["mid"]), (5, C_FX["core"])):
        img[sm == k_] = c_
    for k, name in ((1, "dark"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, sm[..., None] / 5.0], -1)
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
        W = fit_pose(deg)["W"]
        top = max((W[PARTS[PN[n]]["off"]:PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])] @ UPV).max() for n in HEAD_PARTS)
        bot = float((W @ UPV).min())
        S_VIEW[deg] = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)))
    S_PX = S_VIEW[deg]
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = BOT_ROW - 0.1 + S_PX * float((fit_pose(deg)["W"] @ UPV).min())
    return AY


if "--probe" in ARGV:      # where the parts land on screen in each still (rows and columns), for checking a pose by numbers
    for dname, deg in DIRS:
        seat(deg)
        Wp = pose("idle", 0, deg)["W"]
        for p in PARTS:
            sc = project(Wp[p["off"]:p["off"] + len(p["V"])])
            print(f"[probe] {dname:>2} {p['name']:<12} cols {sc[:, 0].min():5.1f}..{sc[:, 0].max():5.1f}  rows {sc[:, 1].min():5.1f}..{sc[:, 1].max():5.1f}")
cells, refs, bodyrows, idle0, helm, stats = {}, {}, {}, {}, {}, {}
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    AY_VIEW[dname] = seat(deg)
    print(f"[warrior] {dname}: scale {S_PX:.2f} px/unit ({100 * S_PX / S_FIT - 100:+.1f}% against se)")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"] @ UPV).min()) for f_ in range(FRAMES))
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"[warrior] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if f == 0 and anim in ("attack", "death") and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # the very picture the idle shows: no pop going in (rule 3)
                elif f == FRAMES - 1 and anim == "death":
                    pass                                          # the last two frames are one picture: he lies still
                else:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                if f == 0 and anim == "idle":
                    idle0[(dname, "idle")] = (img, state, ref)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                gr_ = bufs[f][0]["grp"]
                rows_ = np.nonzero((state["solid"] & (gr_ != G_SWORD) & (gr_ != G_PLUME)).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                bx_ = np.nonzero((state["solid"] & (gr_ != G_SWORD) & (gr_ != G_PLUME)).any(0))[0]
                fy_ = np.nonzero((state["solid"] & (gr_ >= GROUPS.index("thigh_r")) & (gr_ != G_SWORD)).any(1))[0]
                rg_ = state["reg"]
                stats[(dname, anim, f)] = dict(cx=(int(bx_.min()) + int(bx_.max()) + 1) / 2.0, foot=int(fy_.max()) + 1 if len(fy_) else -1,
                                               blade=int(((rg_ == RI["edge"]) | (rg_ == RI["blade"])).sum()),
                                               px=float(project(bufs[f][1]["PB"][:3, 3] * (1, 1, 0))[0]))
                hy_, hx_ = np.nonzero(state["solid"] & (gr_ == GROUPS.index("head")))
                helm[(dname, anim, f)] = (int(hy_.min()) - 1, float(hx_.mean())) if len(hy_) else (0, 0.0)
                if anim == "idle" and f == 0 and "--carry-report" in ARGV:      # the carry by numbers: what shows of the blade, and what it hides
                    sy_, sx_ = np.nonzero(state["solid"] & (gr_ == G_SWORD))
                    by_, bx2_ = np.nonzero((rg_ == RI["edge"]) | (rg_ == RI["blade"]))
                    print(f"[warrior] carry {dname:>2}: blade px {len(by_):3d}  head px {len(hy_):3d}  plume px {int((state['solid'] & (gr_ == G_PLUME)).sum()):3d}  "
                          f"blade cols {bx2_.min() if len(bx2_) else -1}..{bx2_.max() if len(bx2_) else -1} rows {by_.min() if len(by_) else -1}..{by_.max() if len(by_) else -1}  "
                          f"helm centre col {float(hx_.mean()) if len(hx_) else 0:.1f}  blade mean col {float(bx2_.mean()) if len(bx2_) else 0:.1f}")
    print(f"[warrior] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[warrior] colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"[warrior] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[warrior] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells:
        continue
    cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
    cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"[warrior] {d_}: base sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no plume, no sword) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; whole sprite rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        bt_, bb_ = bodyrows[(dname, "idle", 0)]
        print(f"[warrior] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; body rows {bt_}..{bb_}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
        u_, n_ = np.unique(cells[(d_, "idle", 0)][cells[(d_, "idle", 0)] >= 0], return_counts=True)
        print(f"[warrior] {d_} still, pixels a colour: " + " ".join(f"{PAL[i]}:{k}" for i, k in sorted(zip(u_.tolist(), n_.tolist()), key=lambda t: -t[1])))
for d_, _deg in DIRS:      # rule 3 and the settled end of the death, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[warrior] {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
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
        print(f"[warrior] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[warrior] {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # how far he drops into the blow: the top of the helm and of the body, row by frame
    if (dname, "attack", 0) in cells:
        print(f"[warrior] {dname:>2} attack, helm top row / helm centre column by frame: " +
              " ".join(f"{f}:{helm[(dname, 'attack', f)][0]}/{helm[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for dname, _ in DIRS:      # the spin: does he stay where he stands, and is the blade seen?
    if (dname, "attack", 1) in stats:
        st_ = [stats[(dname, "attack", f)] for f in range(1, FRAMES)]
        print(f"[warrior] {dname:>2} attack 1..7: pivot column " + " ".join(f"{s_['px']:.1f}" for s_ in st_) +
              " | body centre column " + " ".join(f"{s_['cx']:.1f}" for s_ in st_) +
              " | feet bottom row " + " ".join(str(s_['foot']) for s_ in st_) +
              " | blade px " + " ".join(str(s_['blade']) for s_ in st_))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"[warrior] smallest cell margin in the {a_}: {m_} px ({w_})")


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
    row = [to_rgba(cells[("se", "idle", 0)])] + [load_rgba(n) for n in LINEUP if os.path.exists(n)]
    save_rgba(os.path.join(OUT, "lineup.png"), sheet(row, lambda c: c[14:78, 12:76], 4, (BG_SAND, BG_DARK)))
    for d in [d for d, _ in DIRS]:
        z = to_rgba(cells[(d, "idle", 0)])[18:76, 10:74]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print("[warrior]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[warrior] gif failed:", ex)
    try:      # the attack on its own, moving: the eight views in a grid
        res = subprocess.run(["node", os.path.join(HERE, "attack-sheets.cjs"), OUT],
                             capture_output=True, text=True, timeout=180)
        print("[warrior]", (res.stdout or res.stderr).strip().replace("\n", "\n[warrior] "))
    except Exception as ex:
        print("[warrior] attack sheets failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "warrior.blend"))
    print("[warrior] wrote", os.path.join(OUT, "warrior.blend"))
print(f"[warrior] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
