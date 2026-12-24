"""Holy Knight -- the game's pixel Holy Knight (public/sprites/pixel/holy_knight_*.png) reworked:
built and posed in Blender, drawn as hard pixel art in the language of the pixel roster.
Started as a copy of the approved knight (../knight2/knight.py, which is not touched and not
imported: only its se still is READ for lineup.png); same pipeline, build, stance and attack.

  blender -b --factory-startup -P tools/blender-sprites/holy_knight/holy_knight.py

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender,
ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region /
normal / depth buffers, and the picture is then DECIDED per pixel -- which material, which of
its tones, outline, overlap line, rim -- straight in palette colours.

The Holy Knight: the same man as his current sprite -- polished GOLD full plate in a warm dark
brown outline, a CLOSED helm (no face: a dark T of a visor, the eye slit and a breathing slot),
a cream-white plume, a WHITE KITE shield with a gold cross and a gilt rim, a bright straight
sword. New: a short cream cape with a gold hem (it is what he shows from behind, where the
shield's face cannot be seen, and it is the white against all the gold), cream cloth under the
belt in front, dark mail at the joints.

What is his and not the knight's:
  gold      GOLD: amber shadow, strong yellow, light, highlight and a near-white glint, with a
            deep amber under the shadow. The figure is lit as ONE form (FIG): the plate darkens
            from the shoulders down to the feet and only the big plates throw the hard glint --
            small plates that each ran from glint to shadow made a heap of nuggets.
  helm      closed: a visor plate over the face, the T painted on it (decals()).
  shield    a kite (round top, long point), white, gilt rim, the cross in gold.
  cape      "cape": hangs from the shoulders with the torso, sways and lifts in the walk and the
            cut; fold lines are painted in rest space so they show from every side.
  light     idle and walk: a few single-pixel motes of pale gold rise beside him and go out; in
            the idle a small star glints once on the helm's lit edge (MOTES, SPARK). Nothing on
            frame 0. The cut's smear and its flash are pale gold.
  corpse    the fallen shield leans on his flank with its face to the camera (SH_TILT), so the
            cross is seen in all eight.
  height    helm top on row 30 (TOP_ROW): his current sprite is 49 px in se and 46 in ne (helm
            top on rows 28 and 32); this sits between, one height in all eight views.

Small marks (the visor, trim, the cross, straps, mail, folds) are not geometry: they are painted
in the model's REST space (decals(), below) and are looked up per ray, so they sit still on the
body however it moves.

TRUE HANDS, EIGHT REAL VIEWS: one body in every view -- the sword in his RIGHT hand, the shield
on his LEFT arm; only the camera turns. All eight directions are ray-cast (s se e ne n nw w sw):
nothing is mirrored, because a mirrored view would swap his hands. Every per-view table below
(carry, feet, head turn, fall, fit) therefore has eight entries. Each view is fitted so that
the helm top and the feet land on the same rows (seat()).

The attack (the knight's wind-up and blow, with a level stop; the game plays it for the Blessing too): one
committed cut, the feet planted (no step, no lunge): he coils behind the shield with the sword up
over his sword shoulder (1, 2), uncoils and drops on bent knees as the blade comes over and down
in front (3, the blow, with a hard smear along the arc of the point) and STOPS LEVEL: the hand at
his waist, the blade horizontal in body space (3 to 4 degrees under it at most), straight on from
the forearm -- it does not carry on down to the ground, which read as a broken wrist. He holds
that line (4, 5: the body sinks a pixel and the arm gives, the point stays), draws back (6) and
stands as the still (7 is the still, as 0 is). The smear ends at the level point and nothing of
it, nor of the glint, hangs below the blade's line. Where the blade lies along the picture's
width (e, w, ne, sw, and se, nw a little) the arm cannot reach out as well: the blade alone is
27 px of the 37 between his middle and the 3 px margin, so the hand stops at his hip.
The edge leads the cut, so each view has its own plane for it, chosen to lie in the picture (CUT, below); facing the camera or away (s, n) it goes
straight over the top and down his own line.

Death: he turns as he falls and comes to rest ACROSS the picture (LIE), never end-on, with the
shield leaning on his flank and the sword beside his legs (LAY).

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel
row 72 (anchor (40, 72); the sword may dip below it in the cut, as the knight's does), no
ground shadow; holy_knight_<dir>.png, holy_knight_<dir>_{idle,walk,attack,death}.png (8 frames),
holy_knight_corpse_<dir>.png for all eight dirs. Plus compare.png (current / new, se and ne),
eight.png (the eight stills in compass order), lineup.png (beside the approved knight, orc,
necromancer and rogue), corpses.png, all.gif (a row a direction) and review sheets in out/_views.

Options (after `--`):
  --dirs se,ne   only these directions     --anims idle,walk     --quick  stills only
  --ss 4   rays per pixel, each way        --no-gif              --blend  also save holy_knight.blend
  --no-cast  no cast shadows               --out <dir>   --elev 30   --scale <px/unit>   --top 30
  --steel "t0,t1,t2,glint,gradient,seamgap,deep"  (the plate's tones)   --fig "grade,small"   --key "x,y,z"
  --cape 0|1|2   --capef, --capefold   --trim bronze|cream|white   --visor t|eyes   --ambient 0|1
  --castdrop 0.30   --lay "gu,gv,su,sv"   --shtilt 0.60
  --settle 0   --nwz -0.105   --narm "reach,z"   --neaim "hx,hy,r3,r4,r5"   (the cut: see CUT, below)
(--dirs, --anims and --quick skip the roster-palette report, the sheets of all eight and the gif.)
If ./out_before_level exists (the clips before the cut was made to stop level) the run also writes
out/swing_compare.png with swingcmp.cjs: attack frames 2-6, before and after, for all eight.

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
LINEUP = [os.path.abspath(os.path.join(HERE, "..", *p_)) for p_ in (       # the reworked units he stands beside (lineup.png); read only
    ("knight2", "out_true", "knight_se.png"), ("orc", "true", "out", "orc_se.png"), ("necromancer", "out", "necromancer_se.png"),
    ("rogues", "out", "rogue", "rogue_se.png"))]
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "holy_knight"
if HANDS != "true":
    sys.exit("[holy] only --hands true is built (the sword in his right hand, the shield on his left arm, in all eight views)")

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = int(arg("--top", 30)), 72  # the helm top (outline row) and the feet. The current sprite's helm tops out on row 28 in se and 32 in ne
                           # (its two views are not one height: 49 and 46 px with the plume); 30 sits between them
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
TRIMS = {"cream": ("6f6a55", "a89e7f", "ded4b4", "ded4b4", "ded4b4"), "bronze": ("3e2a00", "5a3b00", "8d6800", "8d6800", "8d6800"),
         "white": ("8d97a6", "b4bdc9", "dde3ec", "dde3ec", "dde3ec")}
# Every colour is named here; nothing else can reach a cell. All of them are roster colours
# (taken from the union of the existing stills); most are the base knight's own.
OUTLINE = "291500"       # the roster's rule: the darkest shade of the unit's own hue (the current Holy Knight's warm dark brown)
GOLD = ("8d6800", "c6961f", "e8bf4c", "f6dc8a", "fff4c2")      # polished gold: amber shadow, strong yellow, light, highlight, the near-white glint
RAMPS = {  # shadow, base, light, highlight, rim / glint
    "plate":   GOLD,
    "scuff":   ("8d6800", "8d6800", "c6961f", "e8bf4c", "f6dc8a"),     # a tone under the plate it is scratched into
    "groove":  ("3e2a00", "5a3b00", "5a3b00", "8d6800", "8d6800"),     # the line between two lames
    "mail":    ("17141f", "2a2636", "332c3f", "453f52", "453f52"),
    "gold":    ("8d6800", "c6961f", "e8bf4c", "e8bf4c", "e8bf4c"),     # the sword's furniture, the cross on the shield, hems, the buckle
    "trim":    TRIMS[arg("--trim", "bronze")],                          # the bands on the plate itself
    "plume":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4", "ded4b4"),     # cream-white horsehair
    "white":   ("8d97a6", "b4bdc9", "dde3ec", "dde3ec", "dde3ec"),     # the shield's white face
    "cloth":   ("6f6a55", "a89e7f", "ded4b4", "ded4b4", "ded4b4"),     # the cream cloth under the belt
    "capefold": ("6f6a55", "a89e7f", "a89e7f", "a89e7f", "a89e7f"),    # the valley of a fold in the cape
    "capein":  ("6f6a55", "6f6a55", "6f6a55", "6f6a55", "6f6a55"),     # the inside of the cape, seen between his legs
    "shback":  ("291500", "3a2718", "5b3f26", "5b3f26", "5b3f26"),
    "leather": ("17141f", "3a2718", "5b3f26", "5b3f26", "5b3f26"),
    "visor":   ("0d0b12", "0d0b12", "0d0b12", "0d0b12", "0d0b12"),     # the dark of the closed helm's eye slit
    "blade":   ("667080", "8d97a6", "b4bdc9", "dde3ec", "dde3ec"),     # a bright blade
    "edge":    ("8d97a6", "b4bdc9", "dde3ec", "dde3ec", "dde3ec"),
    "rim":     ("5a3b00", "8d6800", "c6961f", "e8bf4c", "e8bf4c"),     # the shield's gilt rim
    "sole":    ("17141f", "241f2e", "241f2e", "241f2e", "241f2e"),
}
FX = {"dark": "e8bf4c", "mid": "f6dc8a", "core": "fff4c2", "white": "ffffff"}
TRAIL = ("c6961f", "e8bf4c", "f6dc8a", "fff4c2")      # the smear of the cut: pale gold, thin and dim at its old end
NEW_COLOURS = set()
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_LINE = ci(arg("--linec", "17141f"))     # the line where one plate stands in front of another: the roster's shared near-black, as in the base knight's joints
C_FX = {k: ci(v) for k, v in FX.items()}
C_TRAIL = [ci(v) for v in TRAIL]

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("plate",   "plate",   1.0,  0.05, 0.48, 0.92, 3, True),
    ("scuff",   "scuff",   1.3,  0.05, 0.48, 0.92, -1, True),
    ("groove",  "groove",  1.5,  0.00, 9.0, 9.0, -1, False),
    ("mail",    "mail",    0.9,  0.00, 0.60, 9.0, -1, False),
    ("gold",    "gold",    1.5, -0.05, 0.55, 9.0, -1, False),
    ("trim",    "trim",    1.5, -0.30, 0.25, 9.0, -1, False),
    ("plume",   "plume",   1.2, -0.20, 0.30, 9.0, -1, False),
    ("white",   "white",   1.0, -0.25, 0.12, 9.0, -1, False),
    ("cloth",   "cloth",   1.1, -0.45, -0.12, 9.0, -1, True),
    ("cape",    "cloth",   1.1, -0.70, 0.22, 9.0, -1, True),
    ("capefold", "capefold", 1.2, -0.10, 9.0, 9.0, -1, True),
    ("capein",  "capein",  1.0,  9.0, 9.0, 9.0, -1, False),
    ("shback",  "shback",  1.0, -0.30, 0.70, 9.0, -1, False),
    ("leather", "leather", 1.3, -0.05, 0.50, 9.0, -1, False),
    ("visor",   "visor",   1.6,  9.0, 9.0, 9.0, -1, False),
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
_ST = [float(v) for v in arg("--steel", "0.42,0.74,0.94,0.99,0.15,9,0.20").split(",")]     # (for trying tones: t0, t1, t2, glint, gradient, seam gap, deep)
_ST += [9.0] * (7 - len(_ST))
DEEP = _ST[6]              # plate this far of N.L under its shade tone (turned right away from the light, or in a cast shadow) goes to C_DEEP
for _r in ("plate", "scuff"):
    REG_T0[RI[_r]], REG_T1[RI[_r]], REG_T2[RI[_r]] = _ST[0], _ST[1], _ST[2]
REG_SPEC = np.array([_ST[3] if r[0] == "plate" else 9.0 for r in REGIONS])     # N.L above which plate throws a hard glint (ramp[4])
# The pixel roster's convention for plate: every piece is lighter at its top and darker at its foot.
# How much the height within its own part (0 foot .. 1 top) adds to N.L:
REG_GRAD = np.array([_ST[4] if r[0] in ("plate", "scuff") else 0.0 for r in REGIONS])
# Seen from behind he is in his own shadow, as the base knight's back is: plate drops by this much of N.L per view
REG_EXPO = np.array([1.0 if r[0] in ("plate", "scuff", "blade") else 0.0 for r in REGIONS])
VIEW_EXPO = {0: 0.0, 45: 0.0, 90: 0.0, 135: -0.05, 180: -0.05, 225: -0.05, 270: 0.0, 315: 0.0}
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
C_SEAM = ci("3e2a00")     # the edge of one plate lying on another (the base knight's joint colour)
C_DEEP = ci(arg("--deepc", "5a3b00"))
SEAM_GAP = _ST[5]          # how far the nearer plate must stand proud (model units; a pixel is about 0.02)
PLATE = np.array([r[0] in ("plate", "scuff") for r in REGIONS])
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
GROUPS = ["", "pelvis", "torso", "head", "plume", "pauld_r", "pauld_l", "cloth", "cape",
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
SHO = np.array([0.192, 0.000, 0.640])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.104, 0.0, Z_HIP])       # left hip, pelvis space
LIFT = 0.0
UA, FA, FIST = 0.150, 0.140, 0.035        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.173, 0.178                     # thigh, shin
ANKLE = np.array([0.0, 0.030, 0.075])     # the ankle, in the foot's own frame

# ---- the cuirass: narrow at the waist, a globe of a chest
TORSO = [(0.445, 0.132, 0.110, 0.0, 0.000), (0.485, 0.130, 0.108, 0.0, -0.002), (0.540, 0.166, 0.138, 0.0, -0.016),
         (0.605, 0.184, 0.150, 0.0, -0.020), (0.658, 0.166, 0.128, 0.0, -0.006), (0.705, 0.092, 0.088, 0.0, 0.000)]
part("cuirass", tube([s + (2.3,) for s in TORSO], seg=32), "plate", group="torso", m="B", caster=False)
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


part("plackart", band(plackart_fn, PLK_NU, 3), "plate", group="torso", center=axis_center, m="B", caster=False)
for _sx in (1.0, -1.0):      # the shoulder blades of the backplate
    part("blade_" + ("l" if _sx > 0 else "r"), superellipsoid(0.120, 0.060, 0.120, 0.9, 0.9, U=12, V=8, c=(_sx * 0.078, 0.100, 0.600)),
         "plate", group="torso", m="B", caster=False)
part("gorget", tube([(0.672, 0.118, 0.108), (0.704, 0.102, 0.096), (0.736, 0.108, 0.102)], seg=20, sub=2), "mail", group="torso",
     m="B", caster=False)

# ---- pauldrons: a big shell on each shoulder
PA_L = SHO + (0.030, 0.0, 0.028)
PA_R = PA_L * (-1, 1, 1)
for _n, _c in (("l", PA_L), ("r", PA_R)):
    part(f"pauldron_{_n}", superellipsoid(0.184, 0.214, 0.136, 0.75, 0.85, U=18, V=10, c=tuple(_c)), "plate", group=f"pauld_{_n}",
         m="B")

# ---- hips: mail under a belt and a fauld of two lames, longer over each thigh (the tassets)
part("hips", superellipsoid(0.300, 0.236, 0.170, c=(0.0, 0.0, 0.388)), "leather", group="pelvis", m="P")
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


part("fauld", band(fauld_fn, FA_NU, FA_NV), "plate", "mail", group="pelvis", center=axis_center, m="P")

# ---- a little blue cloth from under the belt, front and back, with a gold hem
CAPE = int(arg("--cape", 1))             # 0 none (a cloth behind, as in front), 1 the cape, 2 with his cross on it
TAB_TOP, TAB_BOT, TAB_W = 0.448, 0.288, 0.066


def tab_fn(sign):
    def fn(u, v):
        z = TAB_TOP - (TAB_TOP - TAB_BOT) * v
        vf = min((FA_TOP - z) / (FA_TOP - fauld_hem(0.0 if sign < 0 else math.pi)), 1.0)
        return ((2 * u - 1) * TAB_W * (1.0 + 0.10 * v), sign * (fauld_r(max(vf, 0.0))[1] + 0.014), z)
    return fn


TAB_NU, TAB_NV = 6, 8
P_TABF = part("tab_f", grid(tab_fn(-1.0), TAB_NU, TAB_NV), "cloth", "cloth", group="cloth", center=lambda p: (p[0], 1.0, p[2]),
              m="P", caster=False)
if not CAPE:
    P_TABB = part("tab_b", grid(tab_fn(1.0), TAB_NU, TAB_NV), "cloth", "cloth", group="cloth", center=lambda p: (p[0], -1.0, p[2]),
                  m="P", caster=False)
TAB_V = np.array([j / TAB_NV for j in range(TAB_NV + 1) for _ in range(TAB_NU + 1)])

# ---- the cape: a short cream mantle from the shoulders to the back of the knee, a gold hem, his cross on it
CAPE_TOP, CAPE_BOT = 0.676, 0.318
CAPE_NU, CAPE_NV = 20, 10
CAPE_FOLD = [float(v_) for v_ in arg("--capefold", "0.30,0.80").split(",")]      # where down the cape the fold lines start, and how narrow they are
CAPE_F = [float(v_) for v_ in arg("--capef", "0.026,3.0,0.010").split(",")]      # fold depth, folds across, how far the hem waves


def cape_fn(u, v):
    z = CAPE_TOP - (CAPE_TOP - CAPE_BOT) * v
    hw = 0.100 + 0.066 * v ** 0.8
    k = 2 * u - 1
    yb = float(np.interp(z, [0.318, 0.450, 0.520, 0.600, 0.676], [0.238, 0.220, 0.196, 0.176, 0.140]))
    fold = math.cos(k * CAPE_F[1] * math.pi)             # the folds: none at the shoulders, deepest at the hem
    return (k * hw, yb - 0.060 * k * k * (1.0 - 0.35 * v) + CAPE_F[0] * v * fold, z + CAPE_F[2] * v * v * fold)


if CAPE:
    P_CAPE = part("cape", grid(cape_fn, CAPE_NU, CAPE_NV), "cape", "capein", group="cape", center=lambda p: (p[0], -1.0, p[2]),
                  m="B", caster=False)
CAPE_V = np.array([j / CAPE_NV for j in range(CAPE_NV + 1) for _ in range(CAPE_NU + 1)])

# ---- the helm (origin = the neck pivot): a closed dome, a visor that juts a little under the eye slit
HELM_C = np.array([0.0, -0.008, 0.112])
part("helm", superellipsoid(0.280, 0.292, 0.268, 0.85, 0.90, U=24, V=14, c=tuple(HELM_C)), "plate", group="head", m="H")
# the CLOSED face: a visor plate that stands a little proud of the dome; the eye slit is painted on it (decals)
FACE_C, FACE_S = np.array([0.0, -0.106, 0.060]), (0.204, 0.106, 0.156)
part("visor", superellipsoid(FACE_S[0], FACE_S[1], FACE_S[2], 0.50, 0.60, U=16, V=8, c=tuple(FACE_C)), "plate", group="head", m="H",
     caster=False)
SLIT_Z = (0.072, 0.116)                      # the eye slit, head space
NASAL = float(arg("--nasal", 0.022))         # the breathing slot (half width)
TH_MAIL = float(arg("--thmail", 0.135))      # how far down the thigh the mail shows (the cuisse is `TH` long)
SLOT_Z = 0.008
VISOR = arg("--visor", "t")
BAND_Z = (0.140, 0.172)
# the plume: horsehair from the crown, up, back and down
_PLUME = catmull([(0.0, 0.020, 0.226), (0.0, 0.036, 0.286), (0.0, 0.094, 0.326), (0.0, 0.172, 0.322), (0.0, 0.230, 0.288),
                  (0.0, 0.250, 0.244)], 3)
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
    part(f"ua_{_n}", _ua, "mail", group=f"arm_{_n}u", caster=False)
    part(f"fa_{_n}", _fa, "plate", group=f"arm_{_n}f", caster=False)
    part(f"couter_{_n}", _couter, "plate", group=f"arm_{_n}f", caster=False, m=f"fa_{_n}")
    part(f"fist_{_n}", _fist, "plate", group=f"hand_{_n}", caster=False, m=f"fa_{_n}")

# ---- legs: cuisse, poleyn, greave, sabaton
_th = tube([(0.030, 0.054, 0.058), (0.0, 0.070, 0.080), (-0.080, 0.065, 0.074), (-TH, 0.056, 0.062)], seg=16)
_sh = tube([(0.020, 0.052, 0.058), (-0.040, 0.062, 0.072), (-0.110, 0.054, 0.062), (-SH, 0.048, 0.054)], seg=16)
_poleyn = superellipsoid(0.120, 0.116, 0.104, 0.8, 0.8, U=12, V=8, c=(0.0, -0.036, 0.004))
_boot = superellipsoid(0.112, 0.192, 0.094, 0.75, 0.85, U=12, V=6, c=(0.0, -0.028, 0.047))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "plate", group=f"thigh_{_n}", caster=False)
    part(f"sh_{_n}", _sh, "plate", group=f"shin_{_n}", caster=False)
    part(f"poleyn_{_n}", _poleyn, "plate", group=f"shin_{_n}", caster=False, m=f"sh_{_n}")
    part(f"foot_{_n}", _boot, "plate", group=f"foot_{_n}", caster=False)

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
_SHO_HALF = [(0.0, 0.222), (0.060, 0.216), (0.112, 0.196), (0.148, 0.160), (0.164, 0.110), (0.166, 0.050), (0.158, -0.020),
             (0.138, -0.100), (0.106, -0.180), (0.060, -0.262), (0.0, -0.335)]      # a kite: round at the top, a long point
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


part("shield", shield_sheet(), "white", "shback", group="shield", center=lambda p: (p[0], p[1] + 1.0, p[2]), m="shield", caster=False)
_rimpath = [(x, _sh_y(x), z) for x, z in SH_OUT + SH_OUT[:2]]
part("shield_rim", sweep(_rimpath, 0.0165, seg=6, up=(0, -1, 0)), "rim", group="shield", m="shield", caster=False)
HAND_S = np.array([0.0, 0.052, 0.010])               # the hand behind the shield, in the shield's frame
CROSS_Z = 0.030                                      # the height of the cross's arms on the shield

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
# Gold everywhere would be a heap of bright nuggets if every small plate ran from glint to shadow. So the figure is lit as ONE
# form: brightest at the helm and the shoulders, darker towards the feet (FIG[0], of N.L per model unit below FIG_Z); the small
# plates (fists, couters, poleyns, sabatons) sit a little under the big ones (FIG[1]); and only the big plates throw the hard
# near-white glint.
FIG = [float(v_) for v_ in arg("--fig", "0.55,0.14").split(",")]
FIG_Z = 0.62               # the shoulders: from here up the plate is lit as it is; below, it darkens towards the feet
_SMALL = ("fist_", "couter_", "poleyn_", "foot_")
PART_BIAS = np.array([-FIG[1] if p["name"].startswith(_SMALL) else 0.0 for p in PARTS])
PART_GLINT = np.array([p["name"] in ("helm", "visor", "pauldron_l", "pauldron_r", "cuirass", "plackart") for p in PARTS])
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
    plate_ = reg == RI["plate"]
    ax = np.abs(x)
    # the closed helm: the dark eye slit across the visor, a bar between the eyes
    vz = plate_ & (names == "visor")
    if VISOR == "t":       # a T: the eye slit, and a breathing slot down the middle
        reg[vz & (y < FACE_C[1] + 0.004) & (((z > SLIT_Z[0]) & (z < SLIT_Z[1])) | ((ax < NASAL) & (z <= SLIT_Z[0]) & (z > SLOT_Z)))] = RI["visor"]
    else:                  # two eyes, a bar between them
        reg[vz & (z > SLIT_Z[0]) & (z < SLIT_Z[1]) & (ax > NASAL) & (y < FACE_C[1] + 0.004)] = RI["visor"]
    # pauldrons: a gold rim underneath, an old cut across the left one
    for n_, c in (("l", PA_L), ("r", PA_R)):
        pa = plate_ & (names == f"pauldron_{n_}")
        reg[pa & (z < c[2] - 0.034) & (z > c[2] - 0.058)] = RI["trim"]
    # the cuirass: a gash on the breast, a dent and the line of the spine behind
    cu = plate_ & (names == "cuirass")
    reg[cu & (y > 0.05) & (ax < 0.010) & (z > 0.505) & (z < 0.670)] = RI["groove"]
    reg[plate_ & ((names == "blade_l") | (names == "blade_r")) & (ax < 0.034)] = RI["groove"]      # the spine, between the shoulder blades
    for n_ in ("l", "r"):
        reg[plate_ & (names == f"ua_{n_}") & (z < -UA + 0.028)] = RI["mail"]          # mail in the crook of the elbow
        reg[plate_ & (names == f"fa_{n_}") & (z < -FA + 0.034)] = RI["trim"]          # a cuff on each gauntlet
        reg[(names == f"foot_{n_}") & (z < 0.018)] = RI["sole"]
        reg[plate_ & (names == f"th_{n_}") & (z > -TH_MAIL)] = RI["mail"]              # mail on the thigh, from the fauld down to the knee: the dark between the gold
    # the fauld: the line between its two lames
    fa_ = plate_ & (names == "fauld")
    v = (FA_TOP - z) / np.maximum(FA_TOP - fauld_hem_np(np.arctan2(x, -y)), 1e-6)
    reg[(names == "belt") & (y < 0) & (ax < 0.030)] = RI["gold"]                     # the buckle
    tab = (names == "tab_f") | (names == "tab_b")
    reg[tab & (z < TAB_BOT + 0.028)] = RI["gold"]                                    # the cloth's hem
    cp = (names == "cape") & (reg == RI["cape"])
    cv_ = np.clip((CAPE_TOP - z) / (CAPE_TOP - CAPE_BOT), 0.0, 1.0)
    ck_ = x / (0.100 + 0.066 * cv_ ** 0.8)
    reg[cp & (cv_ > CAPE_FOLD[0]) & (np.cos(ck_ * CAPE_F[1] * np.pi) < -CAPE_FOLD[1])] = RI["capefold"]      # the folds: a line of shade down each valley
    reg[(names == "cape") & (z < CAPE_BOT + 0.030) & ((reg == RI["cape"]) | (reg == RI["capefold"]))] = RI["gold"]      # the cape's hem
    if CAPE > 1:           # his cross on the cape
        reg[cp & (((ax < 0.020) & (z > 0.400) & (z < 0.610)) | ((np.abs(z - 0.545) < 0.020) & (ax < 0.066)))] = RI["gold"]
    # the shield: a gold cross on the white; behind, the arm straps
    sf = (names == "shield") & (reg == RI["white"])
    zc = z - CROSS_Z
    cross = ((ax < 0.026) & (zc > -0.200) & (zc < 0.125)) | ((np.abs(zc - 0.030) < 0.026) & (ax < 0.098))
    reg[sf & cross] = RI["gold"]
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


FALL = {0: -1, 45: -1, 90: -1, 135: 1, 180: 1, 225: 1, 270: -1, 315: -1}      # death: -1 falls on his back, +1 on his face; always away from the camera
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
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, slide=0.0,
        flash=0, trail=0, show=0.0, motes=(), spark=0)


# ---- the light about him (idle and walk): a few motes of pale gold that rise beside him and go out, and in the idle one
# glint that flares on the helm. Hard single pixels, sparing; nothing on frame 0 (the still), so every clip starts clean.
# A mote: (column off the centre line, row off the ground row when it appears, first frame, frames it lives).
AMBIENT = int(arg("--ambient", 1))
MOTES = ((-17, -12, 1, 5), (16, -24, 3, 5), (-9, -33, 5, 3))
MOTE_TONE = {5: (1, 2, 2, 1, 1), 3: (1, 2, 1)}       # 1 dim, 2 bright, by age
SPARK = {3: 1, 4: 2, 5: 1}                           # idle: the glint on the helm, by frame (1 a small cross, 2 a long one)


def motes_at(f):
    out = []
    for dx, dy, f0, life in MOTES:
        age = f - f0
        if AMBIENT and 0 <= age < life:
            out.append((dx + (1 if age >= 3 else 0) * (1 if dx < 0 else -1), dy - (3 * age + 1) // 2, MOTE_TONE[life][age]))
    return tuple(out)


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
# in front, and STOPS LEVEL at his waist (LEVEL: frames 3, 4, 5; the blade's angle is 93-94 from straight up, 90.5-91 in
# sw). Held there (4, 5), drawn back (6), the still (7). Nothing steps or slides: the power is the twist and the drop.
# The run prints, per view, the blade's angle below the horizontal, the hand's height and where both land in the picture.
#
# TRUE PERSPECTIVE: the edge leads the cut, so the blade shows its flat only to a camera that looks square on to the
# plane of the cut. Each view therefore gets its own plane (CUT[view]["h"]: the horizontal heading of the cut in the
# channel space, sword on +x, forward -y), chosen to lie in the picture as far as a blow at a man in front allows:
#   se  the forehand diagonal (it lies in the picture)        e,w straight over the top and down in front
#   ne, sw  over and down, forward and out to the sword side
#   s, n  STRAIGHT: over the top and down his own line, at the camera (s) or away from it (n), as the orc's axe goes; the
#         level blade then points at the camera (s: drawn straight down the picture, half its length, ending on the ground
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
    3: (0.21, (0.00, -0.02, -0.12), 93.0),           # THE CUT STOPS LEVEL: the hand at his waist, the arm out, the blade straight on from the forearm
    4: (0.18, (0.00, -0.02, -0.11), 94.0),           # ... held there (the body follows through and sinks a pixel more; the arm gives, so the point stays where it stopped)
    5: (0.15, (0.00, -0.04, -0.12), 93.5),           # ... and drawn back along the same line
    6: (0.06, (0.03, -0.08, -0.19), 75.0),
}
# Where the heading runs along the picture's width (e, w) or out past the sword shoulder (ne, n, sw) the blow is
# struck shorter, nearer the body: a sword's length further out and the point would leave the cell.
_NEAR = {3: (0.06, (0.00, -0.03, -0.12), 93.0), 4: (0.035, (0.00, -0.03, -0.105), 94.0), 5: (0.02, (0.00, -0.04, -0.12), 93.5),
         6: (0.00, (0.03, -0.08, -0.19), 75.0)}
# ne, sw: the heading lies along the picture's width AND starts from the far shoulder: the hand stops at his hip, the elbow behind it
_AIM = [float(v_) for v_ in arg("--neaim", "0.6,-0.8,-0.02,-0.03,-0.05").split(",")]
_AIM_NE = {i_: (_AIM[0], _AIM[1]) for i_ in (3, 4, 5)}
_HIP_NE = {3: (_AIM[2], (0.00, -0.03, -0.12), 93.0), 4: (_AIM[3], (0.00, -0.03, -0.12), 94.0), 5: (_AIM[4], (0.00, -0.04, -0.12), 93.5)}
_HIP_SW = {3: (-0.02, (0.00, -0.03, -0.12), 90.5), 4: (-0.03, (0.00, -0.03, -0.095), 91.0), 5: (-0.05, (0.00, -0.04, -0.12), 91.0)}      # (its heading comes a little towards the camera, which already tips the blade down in the picture)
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
SETTLE = float(arg("--settle", 0.0))      # attack frame 7 is the still's own pose; (a value lifts the sword that many pixels in the fist)
NW_Z = float(arg("--nwz", -0.105))
LEVEL = (3, 4, 5)           # the frames on which the cut has stopped: the blade level, the wrist straight (pose(): the elbow goes behind the hand)
CUT_INFO = {}
CUT_BACK = {6: 0.72}       # how far frame 6 has come back to the view's own carry
# The shield, besides swinging with the twist: (towards the middle, forward (-y), up)
CUT_SH = {1: (0.015, -0.030, 0.016), 2: (0.030, -0.055, 0.035), 2.5: (0.0, 0.0, 0.0), 3: (-0.020, 0.020, -0.035), 4: (-0.025, 0.025, -0.045),
          5: (-0.012, 0.012, -0.022), 6: (0.0, 0.0, -0.004)}
# What follows through a frame late: the plume (x, y, z at its tip, head space), the cloth (sway back, flare)
CUT_PLUME = {1: (0.0, 0.012, -0.006), 2: (0.020, -0.022, 0.008), 3: (-0.030, 0.050, 0.036), 4: (0.030, -0.060, -0.044),
             5: (0.0, -0.020, -0.014), 6: (0.0, 0.008, 0.004)}
CUT_CLOTH = {1: (0.0, 0.0), 2: (-0.008, 0.012), 3: (0.012, 0.034), 4: (0.022, -0.016), 5: (0.010, 0.010), 6: (0.003, 0.0)}
# From behind, leaning into the blow carries the helm UP the picture and hides the drop: he sinks a pixel deeper there.
_BACK = {3: (-3,) + CUT_BODY[3][1:], 4: (-3,) + CUT_BODY[4][1:]}
CUT = {
    0:   dict(h=(0.0, -1.0), body=_NS_BODY_S, arm=_NS_ARM_S, lean=_NS_LEAN_S, back={6: 0.60}, sh=_NS_SH, show=_NS_SHOW, smear=(0.28, 0.80, 1.2, 3.0, 4)),
    45:  dict(h=(-0.707, -0.707)),
    90:  dict(h=(0.0, -1.0), arm={**_NEAR, 1: (0.00, (0.06, 0.07, 0.14), -30.0), 2: (0.00, (0.06, 0.10, 0.24), -45.0)}),
    135: dict(h=(0.60, -0.80), body=_BACK, arm={**_NEAR, **_HIP_NE, **_HIGH_NE, **_TIGHT}, aim=_AIM_NE),
    180: dict(h=(0.0, -1.0), body=_NS_BODY_N, arm=_NS_ARM_N, lean=_NS_LEAN_N, back={6: 0.60}, sh=_NS_SH, show=_NS_SHOW, smear=(0.47, 1.0, 1.0, 2.2, 3)),
    225: dict(h=(-0.707, -0.707), body=_BACK, back={6: 0.90}, arm={3: (0.21, (0.00, -0.03, NW_Z), 93.0), 4: (0.17, (0.00, -0.03, NW_Z), 94.0), 5: (0.14, (0.00, -0.05, NW_Z), 93.5)},
              sh={3: (-0.015, 0.030, -0.050), 4: (-0.020, 0.040, -0.060), 5: (-0.010, 0.020, -0.040)}),
    270: dict(h=(0.0, -1.0), arm=_NEAR),
    315: dict(h=(0.60, -0.80), arm={**_NEAR, **_HIP_SW, **_TIGHT}),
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


# ---- how he lies. A body seen end-on (feet first or head first) is a mound, so he turns as he falls and
# comes to rest ACROSS the picture, never along the line of sight: LIE is the view angle the body has when it
# is down (he faces s at 0 and ends as if he had faced 310, and so on; the turn is at most 50 degrees). Seen
# from in front he goes over on to his back, from behind on to his face (FALL), so the head is always the far end.
LIE = {0: -50.0, 45: 62.0, 90: 80.0, 135: 118.0, 180: 230.0, 225: 242.0, 270: 280.0, 315: 298.0}
# Where the sword and the shield land, along the body (u: 0 at his heels, towards his head) and beside it on
# the camera's side (v), so that neither is hidden behind him: the shield flat by his chest, its cross up; the
# sword by his legs, pointing past his feet. (grip u, v), (shield centre u, v)
LAY = ((0.300, 0.250), (0.540, 0.400))
if arg("--lay"):
    _l = [float(v_) for v_ in arg("--lay").split(",")]
    LAY = ((_l[0], _l[1]), (_l[2], _l[3]))
SH_TILT = float(arg("--shtilt", 0.60))      # the fallen shield leans on his flank, its face turned up to the camera: the cross is seen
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
        C.update(t_up=up, h_up=head - up, pitch=-0.8 * math.sin(ph - 0.6), h_pitch=1.0 * math.sin(ph - 1.4),
                 b=(0.006 * math.sin(ph - 0.4), 0.0, 0.0), p_roll=0.6 * math.sin(ph - 0.4), roll=-0.6 * math.sin(ph - 0.4),
                 G=G0 + (0.0, 0.0, px_up(heft)), A=unitv(A0 + (0.024 * math.sin(ph - 1.9), -0.020 * math.sin(ph - 1.9), 0.0)),
                 SG=SG0 + (0.0, 0.0, px_up(shd)), SU=SU0 + (0.012 * math.sin(ph - 2.2), 0.0, 0.0),
                 sway=(0.005 * math.sin(ph - 1.0), 0.0),
                 plume=(0.012 * math.sin(ph - 1.2), 0.010 * math.sin(ph - 2.0), 0.010 * math.sin(ph - 2.0)),
                 motes=motes_at(f), spark=SPARK.get(f, 0) if AMBIENT else 0)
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
                 plume=(0.016 * math.sin(ph - 0.9), 0.014 + 0.016 * math.cos(2 * ph - 1.2), 0.022 * math.cos(2 * ph - 1.2)),
                 motes=motes_at(f))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        if i == FRAMES - 1:      # settled: the still's own pose (idle 0), the sword a pixel high in the fist -- so the clip hands back to the still
            C = dict(channels("idle", 0, view_deg))
            C["G"] = np.array(C["G"], dtype=float) + (0.0, 0.0, px_up(SETTLE))
            return C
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
                     sway=(0.0, sy_), flap=fl_, plume=(px_, py_, pz_), straight=1 if i in LEVEL else 0)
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
        C.update(fall=fall * fd, slide=lie_frame(view_deg)[2],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -3, -3, 0, 0, 0, 0][i])),
                 pitch=[0, 12, 6, 0, 0, 0, 0, 0][i] * fd - HUNCH * lie * (1.0 if fd < 0 else 0.5),
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i], yaw=5.0 * (1 - lie),
                 h_pitch=[0, 18, 10, 6, 0, 0, 0, 0][i] * fd + (-10.0 * lie if fd < 0 else 0.0),
                 h_yaw=(22.0 if fd < 0 else 44.0) * lie, h_roll=6.0 * lie,
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet,
                 plume=(0.070 * lie, 0.030 * lie * fd, -0.100 * lie) if fd < 0 else (0.050 * lie, -0.220 * lie, 0.060 * lie))
    C["plume"] = (C["plume"][0] + PLUME_LEAN[view_deg] * (1.0 - abs(C["fall"])), C["plume"][1], C["plume"][2])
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
            print(f"[holy] note: {anim} {f} view {view_deg}: the sword was pulled in {L - LMAX:.3f} to reach")
        G = G - d / L * (L - LMAX)
    d = xform(shield_m(), HAND_S) - sho[of]
    L = float(np.linalg.norm(d))
    if L > LMAX:
        SG = SG - d / L * (L - LMAX)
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
        SGd = Ri @ np.array([hx, hy, 0.024 + SH_HW * SH_TILT / math.hypot(SH_TILT, 1.0)])      # (its near edge on the ground)
        SNd = Ri @ unitv((0.0, -SH_TILT, 1.0))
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
        if n_ == mn and C.get("straight"):      # the cut has stopped: the forearm lies behind the blade, on its line
            pole = (hand[n_] - A * (FA + FIST)) - sho[n_]
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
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
        elif n == "cape":        # hangs from the shoulders: its lower half sways and lifts
            V = V.copy()
            low = CAPE_V ** 1.6
            V[:, 0] += low * 1.5 * C["sway"][0]
            V[:, 1] += low * (1.5 * C["sway"][1] + 1.3 * C["flap"])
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
    trail = []
    if C["trail"]:           # where the end of the blade has just been (the tip, and the blade's direction there), oldest first
        for Gt, At in C["trail"]:
            trail.append((xform(ROOT, Gt + (0.0, 0.0, LIFT) + At * (BL1 - 0.02)), ROOT[:3, :3] @ At))
    return dict(view=view_deg, trail=trail, W=W, C=C, HB=HB, BB=BB, PB=PB, SWM=SWM, M={k: ROOT @ v for k, v in M.items()},
                head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]), body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]),
                edge=xform(SWM, np.array([0.0, 0.0, BL1 - 0.05])),
                spark=xform(HB, HELM_C))                    # the helm's middle: its glint is looked for from here (shade())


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
print(f"[holy] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}; "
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
for _a, _b in (("torso", "pelvis"), ("head", "plume"), ("pelvis", "cloth"), ("torso", "cloth"), ("torso", "cape")):
    _gap(_a, _b, 9.0)
_gap("torso", "head", 0.030)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
CAST_DROP = float(arg("--castdrop", 0.30))


def fx_layer(P):
    """A hard glint of light where the cut lands. -> int8 map: 0 nothing, 1 dark, 2 mid, 3 core."""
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
    up_ = 1.0 - ease(min(abs(C["fall"]), 1.0))            # (a man on the ground is lit as he lies: no height to grade)
    vg = vg + PLATE[np.maximum(reg, 0)] * (FIG[0] * up_ * (np.clip(B["pos"][..., 2], 0.0, FIG_Z) - FIG_Z) + PART_BIAS[B["part"]])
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
    spec = solid & (vg > REG_SPEC[r]) & ~((B["shad"] > 0.5) & CAST_ON) & PART_GLINT[B["part"]]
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
    line &= ((reg != RI["gold"]) & (reg != RI["trim"]) & (reg != RI["visor"])) | (g == G_SWORD)       # trim is too thin to give up pixels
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
            print(f"[holy] note: view {P['view']}: the smear leaves the cell's 3 px margin ({cut_} samples dropped)")
        sm[solid | ringm] = 0
    for k_ in (1, 2, 3, 4):
        img[sm == k_] = C_TRAIL[k_ - 1]
    img[ringm] = C_OUT
    for k, name in ((1, "dark"), (2, "mid"), (3, "core")):
        img[fl == k] = C_FX[name]
    amb = np.zeros(solid.shape, dtype=np.int8)       # the light about him: motes behind the figure, the helm's glint over it
    for dx_, dy_, t_ in C["motes"]:
        xi, yi = int(AX) + dx_, BOT_ROW + dy_
        if 3 <= xi < CELL - 3 and 3 <= yi < BOT_ROW and not solid[yi, xi] and not ringm[yi, xi]:
            amb[yi, xi] = t_
    if C["spark"]:
        fx_, fy_ = project(P["spark"])                    # ... on the helm's lit edge, at the temple: a star that flares over the outline
        for _ in range(24):
            sx_, sy_ = int(math.floor(fx_)), int(math.floor(fy_))
            if not (4 < sx_ < CELL - 5 and 4 < sy_ < CELL - 5) or not solid[sy_, sx_]:
                break
            fx_, fy_ = fx_ - 0.5, fy_ - 0.2
        for d_ in range(0, C["spark"] + 1):
            for ox_, oy_ in ((d_, 0), (-d_, 0), (0, d_), (0, -d_)):
                if 3 <= sx_ + ox_ < CELL - 3 and 3 <= sy_ + oy_ < BOT_ROW:
                    amb[sy_ + oy_, sx_ + ox_] = max(amb[sy_ + oy_, sx_ + ox_], 3 if d_ == 0 else 2 if d_ == 1 else 1)
    img[amb == 1] = C_FX["dark"]
    img[amb == 2] = C_FX["core"]
    img[amb == 3] = C_FX["white"]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 3.0, sm[..., None] / 4.0, amb[..., None] / 3.0], -1)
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
    print(f"[holy] {dname}: scale {S_PX:.2f} px/unit ({100 * S_PX / S_FIT - 100:+.1f}% against se)")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"] @ UPV).min()) for f_ in range(FRAMES))
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"[holy] {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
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
                elif f == FRAMES - 1 and anim == "attack" and (dname, "idle") in idle0:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], idle0[(dname, "idle")][1])      # settled on the still's pose: decided from the still's own picture, so only the sword differs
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
    print(f"[holy] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[holy] colours used: {len(used)} (limit 32): {' '.join(used)}")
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
    print(f"[holy] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[holy] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells:
        continue
    cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
    cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"[holy] {d_}: base sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no plume, sword, shield) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; whole sprite rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        bt_, bb_ = bodyrows[(dname, "idle", 0)]
        print(f"[holy] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; body rows {bt_}..{bb_}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
        u_, n_ = np.unique(cells[(d_, "idle", 0)][cells[(d_, "idle", 0)] >= 0], return_counts=True)
        print(f"[holy] {d_} still, pixels a colour: " + " ".join(f"{PAL[i]}:{k}" for i, k in sorted(zip(u_.tolist(), n_.tolist()), key=lambda t: -t[1])))
for d_, _deg in DIRS:      # rule 3 and the settled end of the death, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[holy] {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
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
        print(f"[holy] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"[holy] {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # how far he drops into the blow: the top of the helm and of the body, row by frame
    if (dname, "attack", 0) in cells:
        print(f"[holy] {dname:>2} attack, helm top row / helm centre column by frame: " +
              " ".join(f"{f}:{helm[(dname, 'attack', f)][0]}/{helm[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"[holy] smallest cell margin in the {a_}: {m_} px ({w_})")
for dname, deg_ in DIRS:   # the cut stops level: the blade's angle below the horizontal (body space), the hand's height, the bend at the wrist
    if (deg_, LEVEL[0]) in CUT_INFO:
        print(f"[holy] {dname:>2} cut, frame: blade below level / hand z / wrist bend / arm of {UA + FA + FIST:.3f}:  " +
              "  ".join(f"{f_}: {CUT_INFO[(deg_, f_)][0]:+.1f} / {CUT_INFO[(deg_, f_)][1]:.3f} / {CUT_INFO[(deg_, f_)][2]:.0f} / {CUT_INFO[(deg_, f_)][3]:.3f}" for f_ in LEVEL))
        print(f"[holy] {dname:>2} cut, in the picture, hand (col, row) -> point:  " +
              "  ".join(f"{f_}: ({CUT_INFO[(deg_, f_)][4][0]:.1f}, {CUT_INFO[(deg_, f_)][4][1]:.1f}) -> ({CUT_INFO[(deg_, f_)][5][0]:.1f}, {CUT_INFO[(deg_, f_)][5][1]:.1f})" for f_ in LEVEL))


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
for d in [d for d, _ in DIRS if have(d)]:
    z = to_rgba(cells[(d, "idle", 0)])[18:76, 10:74]
    save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))

if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print("[holy]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[holy] gif failed:", ex)

_SWING, _BEFORE = os.path.join(HERE, "swingcmp.cjs"), os.path.join(HERE, "out_before_level")
if not PARTIAL and os.path.isfile(_SWING) and os.path.isdir(_BEFORE):      # the cut before it stopped level, and now: attack frames 2-6 of all eight
    try:
        res = subprocess.run(["node", _SWING, os.path.join(OUT, "swing_compare.png"), _BEFORE, OUT], capture_output=True, text=True, timeout=120)
        print("[holy]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[holy] swing_compare failed:", ex)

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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "holy_knight.blend"))
    print("[holy] wrote", os.path.join(OUT, "holy_knight.blend"))
print(f"[holy] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
