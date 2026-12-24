"""Aegis Knight -- the game's pixel Aegis Knight (public/sprites/pixel/aegis_knight_*.png) reworked:
built and posed in Blender, drawn as hard pixel art in the language of the pixel roster.
Started as a copy of the approved knight (../knight2/knight.py, --hands true): the same pipeline, body,
shading and committed cut; the character is the legendary Anti-Magic Bulwark.

  blender -b --factory-startup -P tools/blender-sprites/aegis_knight/aegis_knight.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender,
ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region /
normal / depth buffers, and the picture is then DECIDED per pixel -- which material, which of
its tones, outline, overlap line, rim -- straight in palette colours.

The Aegis Knight: cold steel-blue full plate (the unit's own #5b6b8a is the plate's base tone), a CLOSED
helm -- no face: the eye slit and the breath under it are one T of darkness -- a tall teal crest, a
small brass buckle and pommel, and the thing he is named for: a tower of a heater shield, chin to shin,
dark steel with the rune of protection cut through it and lit cyan (#7dd3fc, the unit's accent). The
same rune, small, sits between his shoulder blades, so that he is the warded one from behind as well.
What sets him apart from the knight he was copied from: broader (shoulders, cuirass, hips and stance
are 5-7% wider), a second lame under each bigger pauldron, the closed helm, the darker, bluer plate
with a navy deep tone, the cyan back-light on helm and pauldrons, the shield and the ward.

THE WARD (C["rune"], RUNE_IDLE / RUNE_WALK / RUNE_CUT / RUNE_DIE): its light is its own, not the key's.
0 out (no cyan left: the corpse), 1 low (the ends of the strokes dim), 2 lit, 3 its heart white, 4 flaring
(the steel round the strokes lit too). It breathes 2-3-2-1 through the idle and the walk (whole pixels,
loop-clean), flares on the blow and the held follow-through, and goes out as he falls.

Small marks (the visor, trim, the runes, straps, mail) are not geometry: they are painted
in the model's REST space (decals(), below) and are looked up per ray, so they sit still on the
body however it moves.

TRUE HANDS, EIGHT REAL VIEWS: one body in every view -- the sword in his RIGHT hand, the shield
on his LEFT arm; only the camera turns. All eight directions are ray-cast (s se e ne n nw w sw):
nothing is mirrored, because a mirrored view would swap his hands. Every per-view table below
(carry, feet, head turn, fall, fit) therefore has eight entries. Each view is fitted so that
the helm top and the feet land on the same rows (seat()). The shield shows its face and the ward in
s, se, sw, w and nw, three quarters of both in e, and its back in ne and n; the blade is edge-on in s and n.
Side on (e, w) he stands as a sword-and-board man does: the shield before him, the sword trailed behind, so
that nothing crosses the ward (the knight carried his sword across his shield there).
The shield is rigid and is never pressed into the ground: where a drop would take its point below the
ground row he carries it that much higher (pose()); his FEET, not the shield, stand on row 72.

The attack is the knight's, unchanged in its keys: one committed cut, the feet planted (no step, no lunge):
he coils behind the shield with the sword up over his sword shoulder (1, 2), uncoils and drops on bent knees
as the blade comes over and down in front (3, the blow, with a hard smear along the arc of the point -- cyan
here, thin and dark to broad and white), holds it low (4), draws back (5, 6) and stands (7 is the still
itself). The edge leads the cut, so each view has its own plane for it, chosen to lie in the picture (CUT,
below); in s and n it goes straight down his own line.

Death: he turns as he falls and comes to rest ACROSS the picture (LIE), never end-on; the sword lies beside
his legs, and the shield does not lie flat: its far edge rests on him, so its face and the dead ward are
turned up to the camera (LAY, LAY_TILT).

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255, feet on row 72
(anchor (40, 72); the sword may dip below it in the cut, as the base sprite's does), no
ground shadow; aegis_knight_<dir>.png, aegis_knight_<dir>_{idle,walk,attack,death}.png (8 frames),
aegis_knight_corpse_<dir>.png for all eight dirs. Plus compare.png (current / new, se and ne),
eight.png (the eight stills in compass order), lineup.png (beside the knight, the orc, the necromancer and
the rogue), corpses.png, all.gif (a row a direction: idle, walk, attack, death) and review sheets in out/_views.

Options (after `--`):
  --dirs se,ne   only these directions                         --anims idle,walk
  --quick  stills only                                         --ss 4   rays per pixel, each way
  --no-gif            --blend  also save aegis_knight.blend    --no-cast  no cast shadows
  --out <dir>   --elev 30   --scale <px/unit>
  --steel "t0,t1,t2,glint,gradient,seamgap,deep"   --ramp "shade,base,light"   --deepc <hex>   --rimtone 2
  --key "x,y,z"   --castdrop 0.30   --lay "gu,gv,su,sv"   --laytilt 26   --runew 0.017   --no-backrune
(--dirs, --anims and --quick skip the roster-palette report, the sheets of all eight and the gif.)

Model axes: X = side (+X is the knight's LEFT), -Y = front, Z = up.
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
UNIT = "aegis_knight"
if HANDS != "true":
    sys.exit("[aegis] only --hands true is built: the sword in his right hand in all eight views")

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 30, 72  # the current Aegis Knight's helm top (outline row; its plume rises to 24 in se, 20 in ne) and feet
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
S_SH, S_BASE, S_LT = (arg("--ramp", "364356,5b6b8a,8395a0").split(","))      # the plate's shade, base and light
RUNE = ("487490", "72a9b3", "7dd3fc", "dde3ec")      # the ward's light: out, low, lit (the unit's accent colour), white hot
OUTLINE = "101c26"       # the roster's rule: the darkest shade of the unit's own hue (the current Aegis Knight's blue-black)
RAMPS = {  # shadow, base, light, highlight, rim
    "steel":   (S_SH, S_BASE, S_LT, "b4bdc9", "dde3ec"),               # cold steel-blue plate
    "scuff":   (S_SH, S_SH, S_BASE, S_LT, "b4bdc9"),                   # a tone under the plate it is scratched into
    "groove":  ("241f2e", S_SH, S_SH, S_BASE, S_BASE),                 # the line between two lames
    "mail":    ("17141f", "241f2e", "2a2636", "364356", "364356"),
    "gold":    ("5b3f26", "a37c4c", "e0b48c", "e0b48c", "e0b48c"),     # brass: the buckle and the pommel only
    "plume":   ("26465e", "487490", "72a9b3", "aad5cd", "aad5cd"),     # the teal crest
    "ward":    ("26465e", "487490", "72a9b3", "72a9b3", "aad5cd"),     # warded trim: the pauldrons' rims, the cuffs, the hem
    "face":    ("17141f", "241f2e", "262f36", "26465e", "26465e"),     # the shield's face: dark steel
    "facedk":  ("0d0b12", "17141f", "17141f", "241f2e", "241f2e"),     # scratches in it
    "rune":    (RUNE[0],) * 5,                                         # the ward itself: coloured by its pulse, not by the light (shade())
    "runet":   (RUNE[0],) * 5,                                         # ... the ends of its strokes, which dim first
    "runec":   (RUNE[0],) * 5,                                         # ... and its heart, where the strokes meet
    "visor":   ("0d0b12", "0d0b12", "0d0b12", "17141f", "17141f"),     # the slit of the closed helm
    "cloth":   ("101c26", "1b2d4d", "26465e", "26465e", "26465e"),
    "shback":  ("0d0b12", "17141f", "241f2e", "2a2636", "2a2636"),
    "leather": ("17141f", "3a2718", "5b3f26", "5b3f26", "5b3f26"),
    "blade":   ("364356", "5e7088", "8395a0", "b4bdc9", "dde3ec"),
    "edge":    ("8395a0", "b4bdc9", "dde3ec", "dde3ec", "dde3ec"),
    "rim":     ("2a2636", "364356", "5e7088", "5e7088", "8395a0"),     # the shield's iron rim, worn dark
    "sole":    ("17141f", "241f2e", "241f2e", "241f2e", "241f2e"),
}
FX = {"dark": "72a9b3", "mid": RUNE[2], "core": "dde3ec"}             # the glint where the cut lands: warded steel throws it cyan
TRAIL = ("26465e", "487490", "72a9b3", RUNE[2], "dde3ec")             # the smear of the cut, thin and dark to broad and bright
NEW_COLOURS = set()
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_LINE = ci("17141f")     # the line where one plate stands in front of another: the roster's shared near-black, as in the base knight's joints
C_FX = {k: ci(v) for k, v in FX.items()}
C_RUNE = [ci(c) for c in RUNE]
C_TRAIL = [ci(c) for c in TRAIL]
C_WARD_RIM = ci("aad5cd")  # the back-light on the helm and the pauldrons: cold cyan, not steel white

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("steel",   "steel",   1.0,  0.05, 0.48, 0.92, int(arg("--rimtone", 2)), True),
    ("scuff",   "scuff",   1.3,  0.05, 0.48, 0.92, -1, True),
    ("groove",  "groove",  1.5,  0.00, 9.0, 9.0, -1, False),
    ("mail",    "mail",    0.9,  0.00, 0.60, 9.0, -1, False),
    ("gold",    "gold",    1.5, -0.05, 0.66, 9.0, -1, False),
    ("plume",   "plume",   1.2,  0.05, 0.50, 0.90, -1, False),
    ("ward",    "ward",    1.5, -0.05, 0.55, 9.0, -1, False),
    ("face",    "face",    1.0,  0.12, 0.50, 0.97, -1, False),
    ("facedk",  "facedk",  1.4,  0.12, 9.0, 9.0, -1, False),
    ("rune",    "rune",    2.2,  0.0, 9.0, 9.0, -1, False),
    ("runet",   "runet",   2.2,  0.0, 9.0, 9.0, -1, False),
    ("runec",   "runec",   2.2,  0.0, 9.0, 9.0, -1, False),
    ("visor",   "visor",   1.6,  0.30, 9.0, 9.0, -1, False),
    ("cloth",   "cloth",   1.1, -0.45, -0.12, 9.0, -1, True),
    ("shback",  "shback",  1.0, -0.30, 0.40, 0.80, -1, False),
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
_ST = [float(v) for v in arg("--steel", "0.32,0.74,0.96,1.06,0.25,9,0.25").split(",")]     # (for trying tones: t0, t1, t2, glint, gradient, seam gap, deep)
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
VIEW_EXPO = {0: 0.0, 45: 0.0, 90: 0.0, 135: -0.05, 180: -0.05, 225: -0.05, 270: 0.0, 315: 0.0}
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
C_SEAM = ci("241f2e")     # the edge of one plate lying on another
C_DEEP = ci(arg("--deepc", "1b2d4d"))      # plate turned right away from the light: navy, not black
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
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "sword", "shield"]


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
SHO = np.array([0.206, 0.000, 0.640])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.110, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.150, 0.140, 0.035        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.173, 0.178                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.075])     # the ankle, in the foot's own frame

# ---- the cuirass: narrow at the waist, a globe of a chest
TORSO = [(0.445, 0.132, 0.110, 0.0, 0.000), (0.485, 0.130, 0.108, 0.0, -0.002), (0.540, 0.166, 0.138, 0.0, -0.016),
         (0.605, 0.184, 0.150, 0.0, -0.020), (0.658, 0.166, 0.128, 0.0, -0.006), (0.705, 0.092, 0.088, 0.0, 0.000)]
TORSO = [(z_, rx_ * 1.07, ry_ * 1.05, cx_, cy_) for z_, rx_, ry_, cx_, cy_ in TORSO]      # broader than the knight: a bulwark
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
    part("blade_" + ("l" if _sx > 0 else "r"), superellipsoid(0.126, 0.060, 0.120, 0.9, 0.9, U=12, V=8, c=(_sx * 0.083, 0.106, 0.600)),
         "steel", group="torso", m="B", caster=False)
part("gorget", tube([(0.672, 0.118, 0.108), (0.704, 0.102, 0.096), (0.736, 0.108, 0.102)], seg=20, sub=2), "mail", group="torso",
     m="B", caster=False)

# ---- pauldrons: a big shell on each shoulder
PA_L = SHO + (0.034, 0.0, 0.030)
PA_R = PA_L * (-1, 1, 1)
PA_LAME = np.array([0.052, 0.0, -0.064])      # a second lame under each shell, further out: he is broader than the knight
for _n, _c in (("l", PA_L), ("r", PA_R)):
    _sx = 1.0 if _n == "l" else -1.0
    part(f"pauldron_{_n}", superellipsoid(0.210, 0.240, 0.150, 0.75, 0.85, U=18, V=10, c=tuple(_c)), "steel", group=f"pauld_{_n}",
         m="B")
    part(f"lame_{_n}", superellipsoid(0.150, 0.204, 0.112, 0.80, 0.85, U=14, V=8, c=tuple(_c + PA_LAME * (_sx, 1, 1))), "steel",
         group=f"pauld_{_n}", m="B", caster=False)

# ---- hips: mail under a belt and a fauld of two lames, longer over each thigh (the tassets)
part("hips", superellipsoid(0.318, 0.244, 0.170, c=(0.0, 0.0, 0.388)), "cloth", group="pelvis", m="P")
part("belt", tube([(0.440, 0.158, 0.130), (0.458, 0.166, 0.137), (0.476, 0.158, 0.130)], seg=28, sub=1,
                  caps=(False, False)), "leather", group="pelvis", center=axis_center, m="P")
FA_NU, FA_NV = 56, 6
FA_TOP = 0.452


def fauld_hem(a):
    d = (math.degrees(a) + 180) % 360 - 180            # 0 = front
    front = max(0.0, 1.0 - (abs(abs(d) - 40) / 30.0) ** 2)
    back = max(0.0, 1.0 - ((180 - abs(d)) / 70.0) ** 2)
    return 0.366 - 0.052 * front + 0.016 * back


def fauld_r(v):
    return 0.160 + 0.046 * v ** 0.9, 0.130 + 0.047 * v ** 0.9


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
P_TABF = part("tab_f", grid(tab_fn(-1.0), TAB_NU, TAB_NV), "cloth", "cloth", group="cloth", center=lambda p: (p[0], 1.0, p[2]),
              m="P", caster=False)
P_TABB = part("tab_b", grid(tab_fn(1.0), TAB_NU, TAB_NV), "cloth", "cloth", group="cloth", center=lambda p: (p[0], -1.0, p[2]),
              m="P", caster=False)
TAB_V = np.array([j / TAB_NV for j in range(TAB_NV + 1) for _ in range(TAB_NU + 1)])

# ---- the helm (origin = the neck pivot): a closed dome, a visor that juts a little under the eye slit
HELM_C = np.array([0.0, -0.008, 0.118])
part("helm", superellipsoid(0.280, 0.296, 0.284, 0.80, 0.90, U=24, V=14, c=tuple(HELM_C)), "steel", group="head", m="H")
# CLOSED: no face. The eye slit and the breath under it are one T of darkness, painted on the helm (decals()).
SLIT_X, SLIT_Z = 0.100, (0.138, 0.176)        # (the camera looks down on him: the slit sits high on the helm to show at its middle)
BREATH_X, BREATH_Z = 0.019, 0.030
# the crest: teal horsehair from the crown, up, back and down; taller than the knight's
_PLUME = catmull([(0.0, 0.016, 0.228), (0.0, 0.036, 0.270), (0.0, 0.106, 0.296), (0.0, 0.196, 0.286), (0.0, 0.260, 0.244),
                  (0.0, 0.286, 0.188)], 3)
P_PLUME = part("plume", sweep(_PLUME, lambda t: 0.040 + 0.054 * math.sin(math.pi * min(t * 1.25, 1.0)) ** 0.8 * (1 - 0.35 * t),
                              seg=8, up=(1, 0, 0), flat=0.85), "plume", group="plume", m="H", caster=False)
_pn = len(_PLUME)
PL_T = np.array([i / (_pn - 1) for i in range(_pn) for _ in range(8)] + [0.0, 1.0])

# ---- arms (built hanging down -Z from the joint): rerebrace, couter, vambrace, gauntlet
_ua = tube([(0.030, 0.036, 0.036), (0.0, 0.054, 0.056), (-0.080, 0.050, 0.052), (-UA, 0.046, 0.048)], seg=16)
_fa = tube([(0.015, 0.048, 0.050), (-0.040, 0.063, 0.066), (-0.100, 0.057, 0.060), (-FA, 0.050, 0.052)], seg=16)
_couter = superellipsoid(0.118, 0.124, 0.094, 0.8, 0.8, U=12, V=8, c=(0.0, 0.012, 0.0))
_fist = superellipsoid(0.112, 0.118, 0.112, 0.7, 0.7, U=12, V=8, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "mail", group=f"arm_{_n}u", caster=False)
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
BL0, BL1, BLW = 0.078, 0.560, 0.050                 # where the blade starts and ends, and its half width
_BLADE = [(-BLW, BL0), (-BLW, BL1 - 0.085), (-BLW * 0.55, BL1 - 0.030), (0.0, BL1), (BLW * 0.55, BL1 - 0.030),
          (BLW, BL1 - 0.085), (BLW, BL0)]
_SPINE = [(-0.012, BL0), (-0.012, BL1 - 0.100), (0.0, BL1 - 0.050), (0.012, BL1 - 0.100), (0.012, BL0)]
TIP_PT = np.array([0.0, 0.0, BL1 - 0.03])
EDGE_PT = np.array([0.0, -BLW, 0.36])                # on the leading edge, two thirds up: where the cut lands
part("grip", tube([(-0.050, 0.017, 0.017), (0.050, 0.017, 0.017)], seg=8, sub=1), "leather", group="sword", caster=False, m="sword")
part("pommel", superellipsoid(0.052, 0.052, 0.050, U=8, V=6, c=(0.0, 0.0, -0.070)), "gold", group="sword", caster=False, m="sword")
part("guard", superellipsoid(0.044, 0.204, 0.038, 0.5, 0.5, U=10, V=6, c=(0.0, 0.0, 0.062)), "rim", group="sword", caster=False,
     m="sword")
part("blade_edge", plate(_BLADE, 0.024, (0.0, 0.30)), "edge", group="sword", smooth=False, caster=False, m="sword")
part("blade", plate(_SPINE, 0.036, (0.0, 0.30)), "blade", group="sword", smooth=False, caster=False, m="sword")

# ---- the heater shield (origin = where the arm holds it; the face looks along -Y, +Z is its top)
SH_HW, SH_BULGE = 0.165, 0.046
_SHO_HALF = [(0.0, 0.236), (0.060, 0.236), (0.120, 0.232), (0.158, 0.220), (0.165, 0.180), (0.165, 0.050), (0.160, -0.060),
             (0.142, -0.150), (0.108, -0.225), (0.058, -0.295), (0.0, -0.345)]      # a tower of a heater: chin to shin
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


part("shield", shield_sheet(), "face", "shback", group="shield", center=lambda p: (p[0], p[1] + 1.0, p[2]), m="shield", caster=False)
_rimpath = [(x, _sh_y(x), z) for x, z in SH_OUT + SH_OUT[:2]]
part("shield_rim", sweep(_rimpath, 0.0165, seg=6, up=(0, -1, 0)), "rim", group="shield", m="shield", caster=False)
HAND_S = np.array([0.0, 0.062, 0.010])               # the hand behind the shield, in the shield's frame
# The ward on its face: the rune of protection (a stem, two arms rising from it), cut right through the steel and lit from inside.
RUNE_W = float(arg("--runew", 0.017))                # half the width of a stroke
RUNE_STEM = (-0.220, 0.150)                          # the stem, bottom to top (shield frame z)
RUNE_FORK, RUNE_K, RUNE_ARM = -0.030, 1.10, 0.104    # where the arms leave the stem, their slope, how far out they go
RUNE_TIP = 0.050                                     # how much of each stroke's end dims when the ward is low
BACK_RUNE = "--no-backrune" not in ARGV
BR_W, BR_Z, BR_FORK, BR_ARM = 0.013, (0.498, 0.668), 0.572, 0.078      # (torso space)
GEM = (0.034, 0.040, 0.556) if "--gem" in ARGV else None                  # (a ward stone on the breast was tried: the helm and the shield hide it)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
SH_RIM_V = PARTS[PN["shield_rim"]]["V"]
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
_FAM = {"blade_l": "cuirass", "blade_r": "cuirass"}      # (a pauldron's lame is its own plate: a seam shows under the shell)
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
    helm = steel & (names == "helm") & (y < -0.020)
    reg[helm & (ax < SLIT_X) & (z > SLIT_Z[0]) & (z < SLIT_Z[1])] = RI["visor"]
    reg[helm & (ax < BREATH_X) & (z > BREATH_Z) & (z <= SLIT_Z[0])] = RI["visor"]
    # pauldrons: a warded rim under each shell
    for n_, c in (("l", PA_L), ("r", PA_R)):
        pa = steel & (names == f"lame_{n_}")
        reg[pa & (z < c[2] + PA_LAME[2] - 0.022) & (z > c[2] + PA_LAME[2] - 0.046)] = RI["ward"]
    # the cuirass: the line of the spine behind
    cu = steel & (names == "cuirass")
    bk = steel & (y > 0.03) & (cu | (names == "blade_l") | (names == "blade_r"))
    if BACK_RUNE:            # the ward again, small, between the shoulder blades: what he shows from behind
        kb = math.sqrt(1.0 + RUNE_K ** 2)
        reg[bk & (((ax < BR_W) & (z > BR_Z[0]) & (z < BR_Z[1]))
                  | ((np.abs(z - BR_FORK - RUNE_K * ax) < BR_W * kb) & (ax < BR_ARM) & (z > BR_FORK - BR_W)))] = RI["rune"]
        reg[bk & (ax < BR_W) & (np.abs(z - BR_FORK) < 0.030)] = RI["runec"]
    else:
        reg[cu & (y > 0.05) & (ax < 0.010) & (z > 0.505) & (z < 0.670)] = RI["groove"]
        reg[steel & ((names == "blade_l") | (names == "blade_r")) & (ax < 0.034)] = RI["groove"]      # the spine, between the shoulder blades
    if GEM:                  # a ward stone on the breast
        reg[cu & (y < 0) & (ax / GEM[0] + np.abs(z - GEM[2]) / GEM[1] < 1.0)] = RI["rune"]
    for n_ in ("l", "r"):
        reg[steel & (names == f"ua_{n_}") & (z < -UA + 0.028)] = RI["mail"]          # mail in the crook of the elbow
        reg[steel & (names == f"fa_{n_}") & (z < -FA + 0.034)] = RI["ward"]          # a warded cuff on each gauntlet
        reg[(names == f"foot_{n_}") & (z < 0.018)] = RI["sole"]
        reg[steel & (names == f"th_{n_}") & (z > -0.050)] = RI["mail"]                # mail between the fauld and the cuisse
    reg[(names == "belt") & (y < 0) & (ax < 0.042)] = RI["gold"]                     # the small brass buckle
    tab = (names == "tab_f") | (names == "tab_b")
    reg[tab & (z < TAB_BOT + 0.030)] = RI["ward"]                                    # the cloth's hem
    # the shield: the ward; behind, the arm straps
    sf = (names == "shield") & (reg == RI["face"])
    kk = math.sqrt(1.0 + RUNE_K ** 2)
    stem = (ax < RUNE_W) & (z > RUNE_STEM[0]) & (z < RUNE_STEM[1])
    arms = (np.abs(z - RUNE_FORK - RUNE_K * ax) < RUNE_W * kk) & (ax < RUNE_ARM) & (z > RUNE_FORK - RUNE_W)
    reg[sf & (stem | arms)] = RI["rune"]
    reg[sf & (stem | arms) & ((z < RUNE_STEM[0] + RUNE_TIP) | (z > RUNE_STEM[1] - RUNE_TIP) | (ax > RUNE_ARM - RUNE_TIP))] = RI["runet"]
    reg[sf & stem & (z > RUNE_FORK - 0.060) & (z < RUNE_FORK + 0.045)] = RI["runec"]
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
        0:   dict(G=(0.284, -0.090, 0.435), A=(0.22, -0.06, 0.97), SG=(-0.200, -0.215, 0.462), SN=(-0.10, -0.995, 0.0)),
        45:  dict(G=(0.334, -0.040, 0.430), A=(0.20, 0.10, 0.97), SG=(-0.195, -0.225, 0.455), SN=(0.30, -0.954, 0.0)),
        90:  dict(G=(0.290, -0.115, 0.435), A=(0.20, -0.14, 0.97), SG=(-0.110, -0.290, 0.465), SN=(0.64, -0.77, 0.0)),     # the same upright ready as every view: it stands before his near shoulder
        135: dict(G=(0.284, -0.100, 0.435), A=(0.16, -0.16, 0.97), SG=(-0.375, 0.010, 0.445), SN=(-0.62, -0.785, 0.0)),
        180: dict(G=(0.284, -0.090, 0.435), A=(0.22, -0.06, 0.97), SG=(-0.284, -0.140, 0.430), SN=(-0.40, -0.920, 0.0)),
        225: dict(G=(0.294, -0.040, 0.435), A=(0.16, 0.14, 0.97), SG=(-0.314, -0.050, 0.445), SN=(-0.98, 0.10, 0.0)),
        270: dict(G=(0.284, -0.200, 0.435), A=(0.22, -0.22, 0.95), SG=(-0.215, -0.250, 0.470), SN=(-0.62, -0.785, 0.0)),     # ... the far hand a hand's breadth forward, or helm and pauldron would hide the whole blade
        315: dict(G=(0.276, -0.100, 0.435), A=(0.17, -0.15, 0.97), SG=(-0.225, -0.185, 0.474), SN=(-0.50, -0.866, 0.0)),
    },
}
GRIP, CARRY = GRIPS[HANDS], CARRIES[HANDS]


FALL = {0: -1, 45: -1, 90: -1, 135: 1, 180: 1, 225: 1, 270: -1, 315: -1}      # death: -1 falls on his back, +1 on his face; always away from the camera
HUNCH_V = {0: HUNCH, 45: HUNCH, 90: HUNCH, 135: 2.0, 180: 2.0, 225: 2.0, 270: HUNCH, 315: HUNCH}
HEAD_YAW = {0: 0.0, 45: -20.0, 90: -10.0, 135: -12.0, 180: 0.0, 225: 12.0, 270: 10.0, 315: 20.0}     # the head turns a little into the picture
PLUME_LEAN = {0: -0.085, 45: 0.150, 90: 0.0, 135: -0.120, 180: -0.150, 225: 0.100, 270: 0.0, 315: -0.150}  # seen end-on the plume falls to one side: behind him
PLUME_SET = {135: (-0.080, 0.080), 180: (-0.020, 0.030), 225: (-0.080, 0.080)}      # seen from behind the crest stands up more (y, z at its tip), or its fall would hide its height
SU0 = np.array([0.03, 0.06, 1.0])                   # the shield's top leans in to the shoulder a little
FEET0 = ((0.125, -0.008, 0.0, 8.0, 0.0), (-0.125, -0.008, 0.0, -8.0, 0.0))   # x, y, z, toe-out, pitch (sword side, shield side)
# In the diagonal views the foot on the far side stands half a step towards the camera, so that the two
# stand side by side in the picture (a square, planted stance) instead of one above the other.
_FD = float(arg("--fd", 0.020))
FEET_V = {45:  ((0.125, -0.008 + _FD, 0.0, 8.0, 0.0), (-0.125, -0.008 - _FD, 0.0, -8.0, 0.0)),
          315: ((0.125, -0.008 - _FD, 0.0, 8.0, 0.0), (-0.125, -0.008 + _FD, 0.0, -8.0, 0.0)),
          135: ((0.125, -0.008 - _FD, 0.0, 8.0, 0.0), (-0.125, -0.008 + _FD, 0.0, -8.0, 0.0)),
          225: ((0.125, -0.008 + _FD, 0.0, 8.0, 0.0), (-0.125, -0.008 - _FD, 0.0, -8.0, 0.0)),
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
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, slide=0.0,
        flash=0, trail=0, show=0.0, rune=2)


# The ward's pulse (0 out, 1 low, 2 lit, 3 its heart white, 4 flaring): it breathes at rest, flares with the blow, dies with him.
RUNE_IDLE = [2, 2, 3, 3, 2, 2, 1, 1]
RUNE_WALK = [2, 3, 3, 2, 2, 1, 1, 2]
RUNE_CUT = [2, 2, 3, 4, 4, 3, 2, 2]
RUNE_DIE = [2, 2, 1, 1, 0, 0, 0, 0]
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
# in front. Held low (4), drawn back (5, 6), the carry (7). Nothing steps or slides: the power is the twist and the drop.
#
# TRUE PERSPECTIVE: the edge leads the cut, so the blade shows its flat only to a camera that looks square on to the
# plane of the cut. Each view therefore gets its own plane (CUT[view]["h"]: the horizontal heading of the cut in the
# channel space, sword on +x, forward -y), chosen to lie in the picture as far as a blow at a man in front allows:
#   se  the forehand diagonal (it lies in the picture)        e,w straight over the top and down in front
#   ne, sw  over and down, forward and out to the sword side
#   s, n  STRAIGHT: over the top and down his own line, at the camera (s) or away from it (n), as the orc's axe goes. No
#         plane through his facing line lies in the picture there, so the blade is seen edge-on and thin, truly; a blow
#         across the body (the round before) read as sliding off to one side. What sells it instead is the drop (_NS_BODY),
#         a blade that stays on his own width from top to bottom, and a short upright smear over the sword shoulder.
#   nw  the forehand diagonal again, kept at shoulder height: lower, it would be behind the shield
# Body, per frame: (drop px, shift along the heading, torso pitch, whole twist, roll, head yaw, head pitch)
CUT_BODY = {
    1: (-1, -0.010, 3.0, 16.0, 2.0, -9.0, 2.0),
    2: (0, -0.018, -7.0, 27.0, 3.0, -17.0, -3.0),
    3: (-3, 0.028, 15.0, -17.0, -3.0, 6.0, 5.0),      # (a pixel deeper and a little more shoulder than the knight's: the blow ends level now, so its weight is in the body)
    4: (-4, 0.034, 19.0, -23.0, -4.0, 11.0, 7.0),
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
    3: (0.18, (0.00, -0.04, -0.13), 93.0),           # THE BLOW ENDS LEVEL: the arm out in front at the waist, the blade straight on from it, at the man.
    4: (0.17, (0.00, -0.03, -0.125), 94.0),          # ... held there (it never points at the ground: that read as a broken wrist),
    5: (0.14, (0.00, -0.06, -0.16), 94.0),           # ... and drawn back along the same line
    6: (0.06, (0.03, -0.08, -0.19), 75.0),
}
# Where the heading runs along the picture's width (e, w) or out past the sword shoulder (ne, n, sw) the blow is
# struck shorter, nearer the body: a sword's length further out and the point would leave the cell.
_NEAR = {3: (0.03, (0.00, -0.06, -0.13), 93.0), 4: (0.02, (0.00, -0.05, -0.115), 94.0), 5: (-0.01, (0.00, -0.07, -0.16), 94.0),
         6: (0.00, (0.03, -0.08, -0.19), 75.0)}
_TIGHT = {2.5: (-0.04, (0.04, -0.04, 0.22), 40.0)}      # the hand stays back longer, so that the arc of the point stays in the cell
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
# a little down (in the picture: straight down, from his belt to the ground before his feet); n ends level, ahead of him (in
# the picture: upright beside the helm), and dips in the follow-through.
_NS_ARM_S = {1: (0.00, (0.04, 0.00, 0.13), -6.0), 2: (0.00, (0.03, 0.03, 0.25), -12.0), 2.5: (0.04, (0.02, -0.08, 0.22), 40.0),
             3: (0.13, (-0.155, -0.02, -0.04), 92.0), 4: (0.12, (-0.155, -0.02, -0.025), 92.0), 5: (0.05, (-0.04, -0.05, -0.07), 92.0),
             6: (0.02, (0.00, -0.06, -0.10), 8.0)}
_NS_ARM_N = {**_NS_ARM_S, 2: (0.00, (0.03, 0.02, 0.27), -8.0), 2.5: (0.04, (-0.01, -0.08, 0.22), 40.0), 3: (0.14, (-0.03, -0.02, 0.03), 90.0), 4: (0.13, (-0.03, -0.02, 0.03), 91.0), 5: (0.05, (-0.02, -0.05, 0.00), 90.0)}
_NS_LEAN_S = {2: (-0.12, 0.0, 0.0), 2.5: (-0.10, 0.0, 0.0), 3: (-0.04, 0.0, 0.0), 4: (-0.04, 0.0, 0.0), 5: (-0.01, 0.0, 0.0)}      # the point in over his head, then on his middle
_NS_LEAN_N = {2: (-0.10, 0.0, 0.0), 2.5: (-0.03, 0.0, 0.0)}
_NS_SH = {3: (0.0, -0.010, -0.010), 4: (0.0, -0.010, -0.015), 5: (0.0, -0.005, -0.010)}      # the shield stays braced in front
_NS_SHOW = 0.35            # edge-on, the blade keeps a sliver of its flat, as it does in the carry (EDGE_ON)
_HIGH_NE = {1: (0.00, (0.10, -0.04, 0.11), -4.0), 2: (0.00, (0.17, -0.07, 0.24), -24.0)}      # ... and clear of it, out on the picture's right      # seen from behind: raised, not laid back across the helm
# A level sword is its whole length across the picture: where the blow goes out past the sword shoulder (ne, sw) the hand
# stays in at the hip, the elbow back (never a shorter sword), and seen from behind (ne) the blade ends nearer his own line.
_IN_NE = {3: (0.00, (0.00, -0.06, -0.13), 93.0), 4: (-0.01, (0.00, -0.05, -0.15), 94.0), 5: (-0.02, (0.00, -0.07, -0.16), 94.0)}
_FWD_NE = {3: (-0.35, -0.05, 0.0), 4: (-0.35, -0.05, 0.0), 5: (-0.35, -0.05, 0.0)}
_IN_SW = {3: (-0.02, (0.00, -0.03, -0.13), 90.0), 4: (-0.03, (0.00, -0.03, -0.105), 91.0), 5: (-0.03, (0.00, -0.05, -0.16), 91.0)}      # (level to the eye as well: this blow comes a little towards the camera, which adds its own dip on screen)
CUT_BACK = {6: 0.72}       # how far frame 6 has come back to the view's own carry
# The shield, besides swinging with the twist: (towards the middle, forward (-y), up)
CUT_SH = {1: (0.015, -0.030, 0.016), 2: (0.030, -0.055, 0.035), 2.5: (0.0, 0.0, 0.0), 3: (-0.020, 0.020, -0.035), 4: (-0.025, 0.025, -0.045),
          5: (-0.012, 0.012, -0.022), 6: (0.0, 0.0, -0.004)}
# What follows through a frame late: the plume (x, y, z at its tip, head space), the cloth (sway back, flare)
CUT_PLUME = {1: (0.0, 0.012, -0.006), 2: (0.020, -0.022, 0.008), 3: (-0.030, 0.050, 0.036), 4: (0.030, -0.060, -0.044),
             5: (0.0, -0.020, -0.014), 6: (0.0, 0.008, 0.004)}
CUT_CLOTH = {1: (0.0, 0.0), 2: (-0.008, 0.012), 3: (0.012, 0.034), 4: (0.022, -0.016), 5: (0.010, 0.010), 6: (0.003, 0.0)}
# From behind, leaning into the blow carries the helm UP the picture and hides the drop: he sinks a pixel deeper there.
_BACK = {3: (-4,) + CUT_BODY[3][1:], 4: (-4,) + CUT_BODY[4][1:]}
CUT = {
    0:   dict(h=(0.0, -1.0), body=_NS_BODY_S, arm=_NS_ARM_S, lean=_NS_LEAN_S, back={6: 0.60}, sh=_NS_SH, show=_NS_SHOW, smear=(0.28, 0.80, 1.2, 3.0, 4)),
    45:  dict(h=(-0.707, -0.707)),
    90:  dict(h=(0.0, -1.0), arm={**_NEAR, 1: (0.00, (0.06, 0.07, 0.14), -30.0), 2: (0.00, (0.06, 0.10, 0.24), -45.0)}),
    135: dict(h=(0.60, -0.80), body=_BACK, arm={**_NEAR, **_HIGH_NE, **_TIGHT, **_IN_NE}, lean=_FWD_NE),
    180: dict(h=(0.0, -1.0), body=_NS_BODY_N, arm=_NS_ARM_N, lean=_NS_LEAN_N, back={6: 0.60}, sh=_NS_SH, show=_NS_SHOW, smear=(0.47, 1.0, 1.0, 2.2, 3)),
    225: dict(h=(-0.707, -0.707), body=_BACK, back={6: 0.90}, arm={3: (0.20, (0.00, -0.04, -0.06), 93.0), 4: (0.18, (0.00, -0.03, -0.07), 94.0), 5: (0.14, (0.00, -0.06, -0.10), 94.0)},
              sh={3: (-0.015, 0.030, -0.050), 4: (-0.020, 0.040, -0.060), 5: (-0.010, 0.020, -0.040)}),
    270: dict(h=(0.0, -1.0), arm={**_NEAR, 1: (0.22, (0.05, 0.00, 0.08), -8.0)}),      # the far hand lifts the sword before his face first: straight up behind the helm it would vanish
    315: dict(h=(0.60, -0.80), arm={**_NEAR, **_TIGHT, **_IN_SW}),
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
    A = unitv(h * math.sin(a) + (0.0, 0.0, math.cos(a)) + np.array(cv.get("lean", {}).get(i, (0.0, 0.0, 0.0))))
    return dict(b=b, p_yaw=p_yaw, yaw=yaw, pitch=pitch, roll=roll, h_yaw=hy, h_pitch=hp, tw=tw, G=S + h * r + np.array(off), A=A)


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


# ---- how he lies. A body seen end-on (feet first or head first) is a mound, so he turns as he falls and
# comes to rest ACROSS the picture, never along the line of sight: LIE is the view angle the body has when it
# is down (he faces s at 0 and ends as if he had faced 310, and so on; the turn is at most 50 degrees). Seen
# from in front he goes over on to his back, from behind on to his face (FALL), so the head is always the far end.
LIE = {0: -50.0, 45: 62.0, 90: 80.0, 135: 118.0, 180: 230.0, 225: 242.0, 270: 280.0, 315: 298.0}
# Where the sword and the shield land, along the body (u: 0 at his heels, towards his head) and beside it on
# the camera's side (v), so that neither is hidden behind him: the shield flat by his chest, its cross up; the
# sword by his legs, pointing past his feet. (grip u, v), (shield centre u, v)
LAY = ((0.300, 0.250), (0.520, 0.350))
LAY_TILT = math.radians(float(arg("--laytilt", 26)))      # the tall shield does not lie flat: its far edge rests on him, and its face (and the dead ward) is turned up to the camera
if arg("--lay"):
    _l = [float(v_) for v_ in arg("--lay").split(",")]
    LAY = ((_l[0], _l[1]), (_l[2], _l[3]))
BODY_MID = 0.26          # the middle of all that along u: this point of the corpse lies under the anchor


def lie_frame(view_deg):
    """-> head direction and camera-side direction on the ground (world x, y), and the world x that centres the corpse."""
    th = math.radians(LIE[view_deg])
    back = np.array([-math.sin(th), math.cos(th)])
    h = back if FALL[view_deg] < 0 else -back
    v = np.array([-h[1], h[0]])
    if v[1] > 0:
        v = -v
    return h, v, -BODY_MID * h[0]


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
        C.update(rune=RUNE_IDLE[f], t_up=up, h_up=head - up, pitch=-0.8 * math.sin(ph - 0.6), h_pitch=1.0 * math.sin(ph - 1.4),
                 b=(0.006 * math.sin(ph - 0.4), 0.0, 0.0), p_roll=0.6 * math.sin(ph - 0.4), roll=-0.6 * math.sin(ph - 0.4),
                 G=G0 + (0.0, 0.0, px_up(heft)), A=unitv(A0 + (0.024 * math.sin(ph - 1.9), -0.020 * math.sin(ph - 1.9), 0.0)),
                 SG=SG0 + (0.0, 0.0, px_up(shd)), SU=SU0 + (0.012 * math.sin(ph - 2.2), 0.0, 0.0),
                 sway=(0.005 * math.sin(ph - 1.0), 0.0),
                 plume=(0.012 * math.sin(ph - 1.2), 0.010 * math.sin(ph - 2.0), 0.010 * math.sin(ph - 2.0)))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, 0.126, 12.0, WALK_Y[view_deg])     # the sword-side foot lands on 0, the other on 4
        fr = foot_path(f / FRAMES + 0.5, -0.126, -12.0, WALK_Y[view_deg])
        C.update(rune=RUNE_WALK[f], b=(0.014 * math.sin(ph + 0.5), -0.010, px_up(bob)), p_yaw=-5.0 * c, p_roll=-2.0 * math.sin(ph + 0.5),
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
        if i == FRAMES - 1:      # settled: the still itself, so that nothing pops when the idle takes over
            return channels("idle", 0, view_deg)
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
            C.update(rune=RUNE_CUT[i], b=tuple(k["b"]), p_yaw=k["p_yaw"], pitch=k["pitch"], yaw=k["yaw"], roll=k["roll"],
                     h_pitch=k["h_pitch"], h_yaw=k["h_yaw"], G=Gk, A=Ak,
                     E=unitv(lerp(cut_edge(view_deg, Ak), carry_edge(view_deg, Ak), to)),
                     SG=SGk, SN=SNk, trail=cut_path(view_deg, 44, 0.22) if i == 3 else 0, flash=1 if i == 3 else 0,
                     sway=(0.0, sy_), flap=fl_, plume=(px_, py_, pz_))
            if "show" in cv:       # (s, n) edge-on to the camera: a sliver of the flat
                C["show"] = cv["show"]
            if "smear" in cv and i == 3:      # (s, n) the smear stands upright over the shoulder: the stretch of the cut that shows there
                C["trail"] = cut_path(view_deg, 44, cv["smear"][0], cv["smear"][1])
                C["upright"] = cv["smear"][2:]      # its width in px, old end and new, and its brightest tone
    elif anim == "death":
        # struck (1), the knees go (2), he topples (3, 4), hits the ground (5), lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        fd = FALL[view_deg]                                     # -1: onto his back, +1: onto his face
        fall = [0, 0, 0.14, 0.46, 0.86, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        if fd < 0:
            fr_, fl_ = np.array([-0.330, 0.060, 0.460]), np.array([0.310, 0.060, 0.420])        # the arms by his sides, on the ground
            feet = ((0.112, -0.020 - 0.02 * lie, 0.0, 22.0 * lie + 8, 0.0), (-0.108, -0.015 - 0.035 * lie, 0.0, -8.0 - 18.0 * lie, 0.0))
        else:
            fr_, fl_ = np.array([-0.300, -0.170, 0.760]), np.array([0.340, -0.110, 0.470])      # one arm thrown up beside his head
            feet = ((0.118, 0.000, 0.0, 30.0 * lie + 10, 0.0), (-0.112, 0.020, 0.0, -10.0 - 22 * lie, 0.0))
        C.update(rune=RUNE_DIE[i], fall=fall * fd, slide=lie_frame(view_deg)[2],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -3, -3, 0, 0, 0, 0][i])),
                 pitch=[0, 12, 6, 0, 0, 0, 0, 0][i] * fd - HUNCH * lie * (1.0 if fd < 0 else 0.5),
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i], yaw=5.0 * (1 - lie),
                 h_pitch=[0, 18, 10, 6, 0, 0, 0, 0][i] * fd + (-10.0 * lie if fd < 0 else 0.0),
                 h_yaw=(22.0 if fd < 0 else 44.0) * lie, h_roll=6.0 * lie,
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet,
                 plume=(0.070 * lie, 0.030 * lie * fd, -0.100 * lie) if fd < 0 else (0.050 * lie, -0.220 * lie, 0.060 * lie))
    _up = 1.0 - min(abs(C["fall"]), 1.0)
    _ps = PLUME_SET.get(view_deg, (0.0, 0.0))
    C["plume"] = (C["plume"][0] + PLUME_LEAN[view_deg] * _up, C["plume"][1] + _ps[0] * _up, C["plume"][2] + _ps[1] * _up)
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
LEVEL_SEEN = set()



def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f, view_deg)
    if GRIP[view_deg] < 0:
        C = mirror(C)
    turn = (LIE[view_deg] - view_deg) * ease(min(abs(C["fall"]), 1.0))       # he turns as he falls (LIE)
    ROOT = R4(rot("z", view_deg + turn))
    Ri = ROOT[:3, :3].T
    hunch = HUNCH_V[view_deg]
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = (Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + hunch, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + HEAD_YAW[view_deg] * (1.0 - abs(C["fall"])), C["h_pitch"] - hunch, C["h_roll"])))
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
            print(f"[aegis] note: {anim} {f} view {view_deg}: the sword was pulled in {L - LMAX:.3f} to reach")
        G = G - d / L * (L - LMAX)
    d = xform(shield_m(), HAND_S) - sho[of]
    L = float(np.linalg.norm(d))
    if L > LMAX:
        SG = SG - d / L * (L - LMAX)
    if C["drop"] == 0 and C["fall"] == 0:      # the tall shield is never pressed into the ground: where a drop or a swing would
        lo = float(((BOT_ROW - 0.05 - AY) / S_PX + xform(ROOT @ shield_m(), SH_RIM_V) @ UPV).min()) - 0.012      # take its point below the ground row, he carries it that much higher, whole
        if lo < 0:
            SG = SG - (0.0, 0.0, lo / math.cos(ELEV))
    if C["drop"] > 0:        # both leave his hands, turn over and lie beside the body
        t = ease(C["drop"])
        h_, v_, sl_ = lie_frame(view_deg)
        (sx, sy), (hx, hy) = (np.array([sl_, 0.0]) + u_ * h_ + w_ * v_ for u_, w_ in LAY)
        (ax_, ay_), (ux, uy) = -h_, h_
        Gd = Ri @ np.array([sx, sy, 0.022])
        Ad = Ri @ unitv((ax_, ay_, 0.0))
        Ed = Ri @ unitv((-ay_, ax_, 0.0))
        G = lerp(G, Gd, t) + (0, 0, 0.16 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ad, t ** 1.3) + (0, 0, 0.30 * math.sin(math.pi * t)))
        E = unitv(lerp(E, Ed, t))
        SGd = Ri @ np.array([hx, hy, 0.024 + SH_HW * math.sin(LAY_TILT)])
        SNd = Ri @ np.array([v_[0] * math.sin(LAY_TILT), v_[1] * math.sin(LAY_TILT), math.cos(LAY_TILT)])
        SUd = Ri @ unitv((ux, uy, 0.0))
        SG = lerp(SG, SGd, t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        SN = unitv(lerp(SN, SNd, t))
        SU = unitv(lerp(unitv(SU), SUd, t))
    M["sword"] = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), A, E))
    M["shield"] = shield_m()
    hand = {mn: G, of: xform(M["shield"], HAND_S)}
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = B[:3, :3] @ (np.array([sgn * 0.75, 0.55, -0.35]) if n_ == mn or C["free"] > 0 else np.array([sgn * 0.10, 1.0, -0.45]))     # the shield arm's elbow goes back, behind the shield
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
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
        isbody = GROUPS[p["group"]] not in ("sword", "shield")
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
    if anim == "attack":         # a blade that reaches towards the camera draws below the feet, as it does in the base sprite
        over[sword_v] = 0.0
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    if fall != 0:
        Fw = ROOT @ Fa
        HB, BB, PB = Fw @ H, Fw @ B, Fw @ Pm
    else:
        HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
    SWM = ROOT @ M["sword"]
    if anim == "attack" and f in (3, 4, 5) and (view_deg, f) not in LEVEL_SEEN:
        LEVEL_SEEN.add((view_deg, f))
        hp_, tp_ = project(xform(SWM, np.array([[0.0, 0.0, 0.0], [0.0, 0.0, BL1]])))
        print(f"[aegis] level: view {view_deg} frame {f}: blade {math.degrees(math.asin(-float(A[2]))):+.1f} deg below level; hand px {hp_[0]:.1f},{hp_[1]:.1f} point px {tp_[0]:.1f},{tp_[1]:.1f}")
    trail = []
    if C["trail"]:           # where the end of the blade has just been (the tip, and the blade's direction there), oldest first
        for Gt, At in C["trail"]:
            trail.append((xform(ROOT, Gt + (0.0, 0.0, LIFT) + At * (BL1 - 0.02)), ROOT[:3, :3] @ At))
    return dict(view=view_deg, trail=trail, W=W, body=body, C=C, HB=HB, BB=BB, PB=PB, SWM=SWM, M={k: ROOT @ v for k, v in M.items()},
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
print(f"[aegis] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}; "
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
WARDED = np.array([g_ in ("head", "pauld_r", "pauld_l") for g_ in GROUPS])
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
    # ---- the ward: its light is its own (C["rune"]), whatever the key does
    lv = int(C.get("rune", 2))
    heart = solid & (reg == RI["runec"])
    tips = solid & (reg == RI["runet"])
    runem = heart | tips | (solid & (reg == RI["rune"]))
    img[runem] = C_RUNE[2 if lv >= 1 else 1]
    if lv <= 1:              # low: the light draws in from the ends of the strokes; out: no cyan left in it at all
        img[tips] = C_RUNE[lv]
    if lv >= 3:              # high: its heart goes white
        img[heart] = C_RUNE[3]

    # ---- rim: the cold back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rimt = REG_RIM[r]
    rim = solid & (rimt > tone) & open_r & (B["nrm"][..., 0] > 0.25)
    img[rim] = REG_COL[r[rim], rimt[rim]]
    img[rim & WARDED[B["grp"]]] = C_WARD_RIM            # the helm and the pauldrons: edge-lit cold cyan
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
    line &= (reg != RI["gold"]) | (g == G_SWORD)       # trim is too thin to give up pixels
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
    if lv >= 4:              # flaring: the steel round the strokes is lit too
        img[solid & (reg == RI["face"]) & grow(runem) & ~line] = C_RUNE[0]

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
            print(f"[aegis] note: view {P['view']}: the smear leaves the cell's 3 px margin ({cut_} samples dropped)")
        sm[solid | ringm] = 0
    for k_ in (1, 2, 3, 4):
        img[sm == k_] = C_TRAIL[k_]
    img[ringm] = C_OUT
    for k, name in ((1, "dark"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, sm[..., None] / 4.0,
                          (runem * (lv + 1) / 5.0)[..., None]], -1)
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


_BODY_V = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] not in ("sword", "shield")) for p in PARTS])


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
        bot = float((W[_BODY_V] @ UPV).min())
        S_VIEW[deg] = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 0.60)) / (top - bot)))
    S_PX = S_VIEW[deg]
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][_BODY_V] @ UPV).min())      # his FEET stand on the ground row (the shield is carried above it: pose())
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
    print(f"[aegis] {dname}: scale {S_PX:.2f} px/unit ({100 * S_PX / S_FIT - 100:+.1f}% against se)")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"][_BODY_V] @ UPV).min()) for f_ in range(FRAMES))
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"[aegis] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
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
                rows_ = np.nonzero((state["solid"] & (gr_ != G_SWORD) & (gr_ != G_SHIELD) & (gr_ != G_PLUME)).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                hy_, hx_ = np.nonzero(state["solid"] & (gr_ == GROUPS.index("head")))
                helm[(dname, anim, f)] = (int(hy_.min()) - 1, float(hx_.mean())) if len(hy_) else (0, 0.0)
    print(f"[aegis] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[aegis] colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"[aegis] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[aegis] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells:
        continue
    cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
    cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"[aegis] {d_}: base sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no plume, sword, shield) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; whole sprite rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        bt_, bb_ = bodyrows[(dname, "idle", 0)]
        print(f"[aegis] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; body rows {bt_}..{bb_}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
        u_, n_ = np.unique(cells[(d_, "idle", 0)][cells[(d_, "idle", 0)] >= 0], return_counts=True)
        print(f"[aegis] {d_} still, pixels a colour: " + " ".join(f"{PAL[i]}:{k}" for i, k in sorted(zip(u_.tolist(), n_.tolist()), key=lambda t: -t[1])))
for d_, _deg in DIRS:      # rule 3 and the settled end of the death, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[aegis] {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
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
        print(f"[aegis] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[aegis] {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # how far he drops into the blow: the top of the helm and of the body, row by frame
    if (dname, "attack", 0) in cells:
        print(f"[aegis] {dname:>2} attack, helm top row / helm centre column by frame: " +
              " ".join(f"{f}:{helm[(dname, 'attack', f)][0]}/{helm[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"[aegis] smallest cell margin in the {a_}: {m_} px ({w_})")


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
        print("[aegis]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[aegis] gif failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "aegis_knight.blend"))
    print("[aegis] wrote", os.path.join(OUT, "aegis_knight.blend"))
print(f"[aegis] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
