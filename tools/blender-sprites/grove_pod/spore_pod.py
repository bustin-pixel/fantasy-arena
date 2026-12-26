"""The Overgrowth's SPORE POD (unit id spore_pod): a squat, swollen, sick mushroom. A huge sagging cap, lopsided and lumped, with pale glowing
spore blisters in fixed places; torn gills hanging in tatters from its rim; a fat pale stalk on stubby root feet; and in the shadow under the
rim, on its front only, two dim eyes and a sagging mouth. No arms.

  bash run.sh                      (or: blender -b --factory-startup -P spore_pod.py -- [--quick] [--dirs se,ne] [--anims attack] [--no-gif] [--out dir])

Started from ../slime_knight/blob.py (kept as scratch/blob.before.py, which still redraws the game's 48 Slime files exactly): its contract, camera,
light, hard tone steps, outline and export are here; the body is new. Nothing is rendered through EEVEE or Cycles: the parts are meshes built
anew each frame, ray-cast K x K per pixel into region / normal / depth buffers, and the picture is then DECIDED per pixel in palette colours.

THE MODEL is written in sprite pixels (1 unit = 1 px across the screen). X = its left, -Y = its front, Z = up; the ground is z = 0.
  cap     a dome round its own axis, u = the angle from its front, a = how far up (0 the lip, 90 degrees the crown); lumped, its lip in waves
  gills   a torn curtain that hangs from inside the lip, in strips (with a camera looking down, only what hangs below the rim can be seen)
  stalk   a fat tube from the ground to the cap, that bends
  feet    five stubby roots
Blisters, eyes and mouth are too small to ray-cast: they are STAMPS, groups of pixels tied to one point of the skin. Which ones a view shows and
their shape is decided once, from that view's still, and they then only move, whole (a tilted cap in the attack or the death is looked at afresh).

THE CLIPS   idle: it breathes, the blisters brighten and dim in turn, slowly. walk: it barely creeps: the roots reach and gather, the stalk leans,
the cap comes after. attack: the cap heaves back (1, 2), slams forward (3), lies there (4), spores bursting from the rim (3 to 5). death: struck,
it swells (2), bursts (3) and sinks into a slack heap (4 to 6). THE ENTRANCE (enter/spore_pod_s_sprout.png, 16 frames): see sprout().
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


UNIT = "spore_pod"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", UNIT)))
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)

# ------------------------------------------------------- the sprite contract --
CELL, FRAMES, AX, BOT_ROW = 80, 8, 40.0, 72
K = int(arg("--ss", 4))
ELEV = math.radians(30)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
QUICK = "--quick" in ARGV
ANIMS = [a for a in ["idle", "walk", "attack", "death", "sprout"] if a == "idle" or (not QUICK and (not arg("--anims") or a in arg("--anims").split(",")))]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
BG_MOSS, BG_WOOD = "2c3b30", "4b3020"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])
KEY = np.array([-0.58, -0.38, 0.72]); KEY /= np.linalg.norm(KEY)          # upper left, a little in front; it never moves


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci("12160c")
#                 shadow    base      light     highlight       thresholds on N.L        takes cast shadow
REG = dict(
    cap=(("3d4a1f", "6b7f3a", "97aa55", "c6d489"), (0.10, 0.66, 0.90), True),
    pit=(("2b3517", "4c5c28", "6b7f3a", "6b7f3a"), (0.10, 0.62, 9.0), True),           # sunk, rotten places in the cap
    lip=(("4c5c28", "97aa55", "c6d489", "c6d489"), (0.02, 0.50, 9.0), False),           # the rolled edge: it catches the light
    gill=(("6f6947", "a39b70", "c4bc90", "c4bc90"), (-0.10, 0.50, 9.0), False),
    gap=(("1d1d12", "2b3517", "2b3517", "2b3517"), (0.20, 9.0, 9.0), True),             # between the gills
    stalk=(("57523a", "8f8860", "c4bc90", "e6e0ba"), (0.05, 0.50, 0.95), True),
    foot=(("3f3b28", "6f6947", "a39b70", "c4bc90"), (0.10, 0.55, 0.92), True),
    ribs=(("2f2c1e", "3f3b28", "57523a", "57523a"), (0.30, 0.80, 9.0), False),
    under=(("2f2c1e", "3f3b28", "3f3b28", "3f3b28"), (0.45, 9.0, 9.0), False),           # the stalk in the shadow of the rim
    stain=(("3f3b28", "6f6947", "a39b70", "c4bc90"), (0.05, 0.50, 0.88), True),          # rot on the stalk
    void=(("12160c", "1d1d12", "2b3517", "2b3517"), (0.30, 0.95, 9.0), False),          # inside the burst cap
)
RN = list(REG)
RI = {n: i for i, n in enumerate(RN)}
REG_COL = np.array([[ci(c) for c in REG[n][0]] for n in RN])
REG_T = np.array([REG[n][1] for n in RN])
REG_CAST = np.array([REG[n][2] for n in RN])
C_RING, C_DIM, C_GLOW, C_CORE = ci("4c5c28"), ci("a9cc62"), ci("d9f99d"), ci("f7ffdc")
C_EYE, C_EYE2, C_DARK, C_MAW = ci("c9b84c"), ci("efe08a"), ci("1d1d12"), ci("3b2320")
GROUPS = dict(cap=1, gill=2, stalk=3, foot=4)

# ----------------------------------------------------------------- the model ---
R0, H0, BASE = 18.4, 15.4, 19.4        # the cap's radius and height, and how high its lip stands over the ground
REST_PITCH = -7.0                      # the cap sits tipped back a little: the front of the rim is up, the face looks out under it
NU, NA = 72, 20
LUMPS = [(2.45, 0.50, 1.3, 0.55), (-1.30, 0.62, 2.6, 0.36), (0.85, 0.95, 1.8, 0.32), (-2.55, 0.30, 1.0, 0.40), (1.45, 0.25, 1.1, 0.45), (-0.25, 0.55, -1.6, 0.24), (1.95, 0.75, -1.8, 0.24), (-1.95, 0.85, -1.3, 0.28), (3.05, 0.42, -0.9, 0.26)]      # (angle, height, px, width)
PITS = [(0.35, 0.72, 0.19), (-0.72, 0.30, 0.17), (1.95, 0.62, 0.20), (-1.95, 0.80, 0.20), (3.05, 0.42, 0.18), (1.10, 0.16, 0.14), (-2.9, 1.05, 0.2)]
STAINS = [(0.95, 0.20, 0.30), (-1.05, 0.10, 0.26), (1.9, 0.32, 0.34), (-2.1, 0.24, 0.36), (3.0, 0.14, 0.30), (-0.1, 0.02, 0.2)]        # on the stalk
# the blisters: (angle from the front, height on the cap in radians, radius in px, phase of its glow)
BLISTERS = [(-0.58, 0.72, 3.6, 0.00), (0.30, 0.34, 2.4, 0.45), (0.98, 0.72, 3.2, 0.20), (-1.55, 0.40, 2.8, 0.65), (2.00, 0.36, 2.4, 0.85), (-2.38, 0.74, 3.6, 0.35),
            (2.78, 0.66, 3.1, 0.10), (-3.05, 0.26, 2.3, 0.55), (-0.18, 0.44, 1.4, 0.15), (-0.98, 0.24, 1.4, 0.30), (1.42, 0.44, 1.4, 0.40), (-2.86, 0.98, 1.4, 0.60), (2.36, 0.30, 1.4, 0.05)]
BITES = [(-0.55, 0.16, 3.2), (0.62, 0.11, 2.4), (1.75, 0.15, 3.4), (-1.35, 0.13, 3.0), (2.55, 0.14, 3.2), (-2.85, 0.15, 3.0)]       # (angle, half width, how deep)
TOES = [(26, 3.6, 3.0), (-30, 3.2, 3.2), (74, 2.6, 2.6), (-84, 3.0, 2.8), (128, 3.4, 3.0), (-136, 3.2, 2.7), (180, 3.4, 3.1)]      # (degrees from the front, how far it reaches out of the stalk, thickness)


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def wave(u, seed):
    return 0.55 * np.sin(2 * u + seed) + 0.35 * np.sin(3 * u + 2.3 * seed + 1.1) + 0.25 * np.sin(5 * u + 0.7 * seed)


def angdiff(a, b):
    return (np.asarray(a) - b + math.pi) % (2 * math.pi) - math.pi


def cap_point(u, a, D):
    """A point of the cap's skin, in the cap's own space (its lip at about z = 0). a in radians: 0 the lip, pi / 2 the crown."""
    u, a = np.asarray(u, dtype=float), np.asarray(a, dtype=float)
    slack = D["slack"]
    R = R0 * D["capw"] * (1.0 + 0.045 * wave(u, 0.7) + slack * 0.13 * wave(1.0 * u, 2.9))
    H = H0 * D["caph"]
    lip = (1.3 * wave(u, 1.9) - 1.7 * np.exp(-(angdiff(u, 2.0) / 0.75) ** 2) - 2.2 * np.exp(-(angdiff(u, -2.3) / 0.5) ** 2) + 2.2 * np.exp(-(angdiff(u, 0.0) / 1.25) ** 4)) * D["k"] * (1 - 0.6 * slack)      # two places where it sags
    for c, w, v in BITES:                    # torn out of the rim
        lip = lip + v * D["k"] * np.maximum(0.0, 1 - np.abs(angdiff(u, c)) / w)
    ca, sa = np.maximum(np.cos(a), 0.0), np.sin(a)
    r = R * ca ** 0.80 * (1 + 0.05 * np.exp(-(a / 0.22) ** 2))          # the rim flares a little
    z = lip * (1 - sa) + 1.4 * D["k"] + H * sa ** 0.92
    push = np.zeros(np.broadcast(u, a).shape)
    for lu, la, amp, w in LUMPS:
        d2 = (angdiff(u, lu) * np.cos(np.minimum(a, 1.2))) ** 2 + (a - la) ** 2
        push = push + amp * D["k"] * (1 - 0.5 * slack) * np.exp(-d2 / (w * w))
    r = r + push * ca
    z = z + push * sa * 0.8
    if D["dent"]:                         # the crown falls in
        z = z - D["dent"] * H * np.exp(-(r / (0.62 * R)) ** 2) + slack * 1.35 * (np.sin(6 * u - 1.1) + 0.7 * np.sin(11 * u + 4.0)) * ca * np.sqrt(sa) * 1.6
    if slack:                             # and the skin lies in folds
        r = r * (1 + slack * (0.045 * np.sin(6 * u - 1.1) + 0.03 * np.sin(11 * u + 4.0) - 0.07 * np.exp(-(angdiff(u, 0.0) / 0.5) ** 2)) * ca)
    x = r * np.sin(u) + 1.2 * D["k"] * (sa ** 2)
    y = -r * np.cos(u) + 0.8 * D["k"] * (sa ** 2)
    return np.stack([x, y, z], -1)


def cap_frame(D):
    """-> (rotation, origin): where the cap stands on the stalk in this frame."""
    M = rot("x", D["pitch"] + REST_PITCH * D["tip"]) @ rot("y", D["roll"])
    return M, np.array([D["sway"], -D["lean"], D["base"] - D["sink"]])


def grid_faces(nr, nu, off=0):
    j, i = np.meshgrid(np.arange(nr - 1), np.arange(nu), indexing="ij")
    a, b = j * nu + i, j * nu + (i + 1) % nu
    return np.concatenate([np.stack([a, b, b + nu], -1).reshape(-1, 3), np.stack([a, b + nu, a + nu], -1).reshape(-1, 3)]) + off


def gill_len(u, D):
    """How far the torn curtain hangs below the lip: ragged, with holes; short over the face, a long tatter on either side of it."""
    ln = 4.2 + 1.2 * np.sin(4 * u + 0.6) + 1.2 * np.sin(7 * u + 2.0)
    for c, w, v in ((1.55, 0.15, 7.6), (-1.50, 0.15, 7.2), (2.2, 0.20, 8.6), (-2.05, 0.18, 9.6), (3.0, 0.18, 7.8)):
        ln = np.where(np.abs(angdiff(u, c)) < w, v - 9.0 * np.abs(angdiff(u, c)), ln)
    for c, w in ((1.85, 0.12), (-1.80, 0.12), (2.65, 0.12), (-2.6, 0.13)):
        ln = np.where(np.abs(angdiff(u, c)) < w, 0.6, ln)
    front = np.exp(-(np.asarray(angdiff(u, 0.0)) / 0.95) ** 4)
    return np.maximum(ln * (1 - front) + 1.5 * front, 0.4) * D["k"] * D["gills"]


NSTRIP = 30


def stalk_r(t):
    """How thick the stalk is, t from the ground (0) to the cap (1): swollen low down."""
    return 9.6 + 3.0 * math.exp(-((t - 0.17) / 0.20) ** 2) - 2.2 * t


def build(D):
    """The parts of one frame in body space: verts (N, 3), tris (M, 3), region and group of each tri, and two rest coordinates of each vert."""
    V, F, Rg, G, Q = [], [], [], [], []
    n0 = 0

    def add(v, f, reg, grp, q):
        nonlocal n0
        V.append(v); F.append(np.asarray(f) + n0); Rg.append(np.broadcast_to(reg, (len(f),)).copy()); G.append(np.full(len(f), GROUPS[grp])); Q.append(q)
        n0 += len(v)

    M, O = cap_frame(D)
    us = 2 * math.pi * np.arange(NU) / NU
    # ---- the cap: a rolled lip (three rings from inside, under and round it), then the dome
    rows, qs = [], []
    lipP = cap_point(us, np.zeros(NU), D)
    ctr = np.array([0.0, 0.0, 0.0])
    for k_, dz in ((0.80, 1.6), (0.915, -1.5), (0.985, -1.3)):
        p = lipP * np.array([k_, k_, 1.0]) + np.array([0, 0, dz * D["k"]])
        rows.append(p); qs.append(np.stack([us, np.full(NU, -0.3)], -1))
    for a in np.linspace(0.0, math.pi / 2, NA) ** 1.0:
        rows.append(cap_point(us, np.full(NU, a), D)); qs.append(np.stack([us, np.full(NU, a)], -1))
    P = np.concatenate(rows) @ M.T + O
    f = grid_faces(len(rows), NU)
    ring = (f.min(1) // NU)
    reg = np.full(len(f), RI["cap"]); reg[ring == 0] = RI["gap"]; reg[(ring == 1) | (ring == 2)] = RI["lip"]
    add(P, f, reg, "cap", np.concatenate(qs))
    # ---- the gills: flat strips
    nu = NSTRIP * 4
    ug = 2 * math.pi * (np.arange(nu) + 0.5) / nu
    top = cap_point(ug, np.zeros(nu), D) * np.array([0.95, 0.95, 1.0]) + np.array([0, 0, 0.4 * D["k"]])
    strip = np.arange(nu) // 4
    uc = 2 * math.pi * (strip * 4 + 2) / nu
    ln = gill_len(uc, D)
    low = top * np.array([0.965, 0.965, 1.0]) - np.array([0.0, 0.0, 1.0]) * ln[:, None]
    P = np.concatenate([top, low]) @ M.T + O
    f = grid_faces(2, nu)
    st = strip[f.min(1) % nu]
    add(P, f, np.where(st % 2 == 0, RI["gill"], RI["gap"]), "gill", np.zeros((len(P), 2)))
    # ---- the stalk: from the ground to inside the cap, bent
    nz, us_ = 12, 2 * math.pi * np.arange(28) / 28
    rows, qs = [], []
    topc = O + M @ np.array([0.0, 0.0, 3.0 * D["k"] * (1 - 1.6 * D["slack"])])
    D["ztop"] = topc[2] / D["k"]
    for j in range(nz):
        t = j / (nz - 1)
        c = np.array([topc[0] * t * t, topc[1] * t * t, lerp(-D["sink"], topc[2], t)])
        r = D["st"] * stalk_r(t) * (1 + D["bulge"] * math.sin(math.pi * t))
        rr = r * (1 + 0.035 * np.sin(5 * us_ + 1.0) * (1 - t) + 0.02 * np.sin(9 * us_ + 3 * t))
        rows.append(np.stack([c[0] + rr * np.sin(us_), c[1] - rr * np.cos(us_), np.full(28, c[2])], -1)); qs.append(np.stack([us_, np.full(28, t)], -1))
    add(np.concatenate(rows), grid_faces(nz, 28), RI["stalk"], "stalk", np.concatenate(qs))
    # ---- the feet
    if D["feet"] > 0.05:
        for i, (deg, reach, th) in enumerate(TOES):
            d_ = math.radians(deg)
            dv = np.array([math.sin(d_), -math.cos(d_), 0.0])
            ext = D["toes"][i]
            r_in, r_out = 7.0 * D["st"], (11.0 + reach * ext * D["feet"]) * D["st"] ** 0.5
            sd = np.array([dv[1], -dv[0], 0.0])
            rows, qs = [], []
            for j in range(8):
                t = j / 7
                c = dv * lerp(r_in, r_out, t) + sd * 1.3 * math.sin(math.pi * t * 0.9) * (1 if i % 2 else -1)
                hh = D["feet"] * th * (1.25 - 0.55 * t) * (1.0 if j < 7 else 0.35) + D["lift"][i] * math.sin(math.pi * min(t * 1.1, 1.0))
                w = D["feet"] * th * (1.12 - 0.38 * t) * (1.0 if j < 7 else 0.45)
                aa = 2 * math.pi * np.arange(10) / 10
                rows.append(c + np.outer(np.cos(aa) * w, sd) + np.outer(np.maximum(np.sin(aa), -0.25) * hh, (0, 0, 1)) + np.array([0, 0, 0.3 * hh]))
                qs.append(np.stack([aa, np.full(10, t)], -1))
            P = np.concatenate(rows + [np.array([rows[-1].mean(0)])])
            f = np.concatenate([grid_faces(8, 10), np.array([(70 + q, 70 + (q + 1) % 10, 80) for q in range(10)])])
            add(P, f, RI["foot"], "foot", np.concatenate(qs + [np.array([[0.0, 1.0]])]))
    return np.concatenate(V), np.concatenate(F), np.concatenate(Rg), np.concatenate(G), np.concatenate(Q)


def paint(reg, q0, q1, D):
    """Marks on the cap in its own coordinates: sunk rotten places; the hole where it burst."""
    cap = reg == RI["cap"]
    for pu, pa, pr in PITS:
        d = np.hypot(angdiff(q0, pu) * np.cos(np.minimum(q1, 1.3)), q1 - pa) * (1 + 0.18 * np.sin(3 * q0 * 5 + pu * 9) + 0.12 * np.sin(q1 * 19 + pu * 5))
        reg[cap & (d < pr)] = RI["pit"]
    reg[cap & (q1 < 0.16 + 0.05 * np.sin(11 * q0) + 0.04 * np.sin(17 * q0 + 1.0)) & (np.sin(26 * q0 + 0.8 * np.sin(5 * q0)) > 0.45)] = RI["pit"]      # pleats over the lip
    st = reg == RI["stalk"]
    for pu, pa, pr in STAINS:
        reg[st & (np.hypot(angdiff(q0, pu) * 0.9, (q1 - pa) * 1.7) * (1 + 0.2 * np.sin(q0 * 17 + pu * 9)) < pr)] = RI["stain"]
    reg[(reg == RI["stalk"]) | (reg == RI["stain"])] = np.where((np.abs(angdiff(q0, 0.0)) < 1.15 + 0.1 * np.sin(q1 * 60)) & (q1 * D["ztop"] > 7.0 + 0.7 * np.sin(q0 * 9 + 0.5) + 2.6 * (np.abs(angdiff(q0, 0.0)) / 1.15) ** 3), RI["under"], reg)[(reg == RI["stalk"]) | (reg == RI["stain"])]
    if D["torn"]:
        rho = math.pi / 2 - q1
        hx, hy = rho * np.sin(q0) - 0.10, rho * np.cos(q0) - 0.06                    # the tear is a little off the crown
        fi, rr = np.arctan2(hx, hy), np.hypot(hx * 0.86, hy)
        edge = D["torn"] * (1.0 + 0.16 * np.sin(2 * fi + 0.9) + 0.11 * np.sin(5 * fi + 2.0) + 0.12 * np.sin(11 * fi) + 0.10 * np.sin(17 * fi + 1.0))
        reg[cap & (rr < edge + 0.13)] = RI["gill"]
        reg[cap & (rr < edge)] = RI["void"]
        reg[cap & (rr < edge) & (rr > 0.16) & (np.sin(15 * fi + 1.2 * np.sin(3 * fi)) > 0.55)] = RI["ribs"]
    return reg


# -------------------------------------------------------------------- poses ---
def rest():
    return dict(k=1.0, capw=1.0, caph=1.0, base=BASE, st=1.0, bulge=0.0, pitch=0.0, roll=0.0, tip=1.0, lean=0.0, sway=0.0, sink=0.0, dent=0.0, slack=0.0, torn=0.0,
                gills=1.0, feet=1.0, toes=[1.0] * 7, lift=[0.0] * 7, glow=None, eyes="open", face=True, spores=None, blis=1.0, burst=None, dead=False)


def glow_at(phase, f):
    """0 dim, 1 bright: each blister is bright for three or four frames of the eight, in turn: a slow swell, never a blink."""
    return 0.5 + 0.5 * math.sin(2 * math.pi * (f / FRAMES - phase))


STEP = [0.0, math.pi, 2.1, -1.0, math.pi, 0.0, 1.6]                  # which root reaches when


def channels(anim, f):
    D = rest()
    D["glow"] = [glow_at(b[3], 0) for b in BLISTERS]
    ph = 2 * math.pi * f / FRAMES
    if anim == "idle":
        b = 0.5 - 0.5 * math.cos(ph)                      # the breath: it fills and rises, and sinks back
        D.update(capw=1.0 + 0.022 * b, caph=1.0 + 0.035 * b, base=BASE + 0.9 * b, bulge=0.05 * b, sway=0.7 * math.sin(ph), roll=1.2 * math.sin(ph),
                 glow=[glow_at(q[3], f) for q in BLISTERS])
    elif anim == "walk":
        # a creep: the front roots reach out and take hold, the stalk leans after them, the cap comes last, nodding; the back roots are drawn in
        s_, c_ = math.sin(ph), math.cos(ph)
        reach = lambda p: 1.0 + 0.50 * math.sin(ph + p)
        up = lambda p: max(0.0, math.cos(ph + p)) * 1.6
        D.update(toes=[reach(q) for q in STEP], lift=[up(q) for q in STEP],
                 lean=1.5 * math.sin(ph - 0.7), pitch=2.6 * math.sin(ph - 1.6), base=BASE - 0.4 + 0.7 * math.cos(ph - 0.5), capw=1.0 - 0.015 * math.cos(ph - 0.5),
                 caph=1.0 + 0.03 * math.cos(ph - 0.5), sway=0.9 * math.sin(ph + 0.4), roll=1.8 * math.sin(ph + 0.2), bulge=-0.04 * math.cos(ph),
                 glow=[glow_at(q[3], f) for q in BLISTERS])
    elif anim == "attack":
        if f in (0, 7):
            return channels("idle", 0)
        #        pitch  lean  base   capw   caph   bulge  glow
        k = [None, (-13, -2.2, -0.5, 1.02, 0.97, 0.05, 0.4), (-25, -4.6, -1.8, 1.05, 0.95, 0.12, 0.8), (27, 5.4, -3.8, 1.04, 0.90, 0.05, 1.0),
             (23, 4.8, -4.4, 1.07, 0.87, 0.10, 1.0), (10, 2.2, -1.8, 1.02, 0.97, 0.04, 0.6), (-4, -0.8, 0.3, 0.99, 1.02, 0.0, 0.3)][f]
        D.update(pitch=k[0], lean=k[1], base=BASE + k[2], capw=k[3], caph=k[4], bulge=k[5], glow=[max(g, k[6]) if f < 6 else g for g in D["glow"]],
                 spores={3: 0.0, 4: 0.5, 5: 1.0}.get(f), eyes="shut" if f in (2, 3, 4) else "open")
    elif anim == "death":
        if f == 0:
            return channels("idle", 0)
        dark = [0.0] * len(BLISTERS)
        if f == 1:
            D.update(pitch=-9, lean=-1.5, base=BASE - 3.0, capw=1.06, caph=0.88, bulge=0.12, eyes="shut", glow=[1.0] * len(BLISTERS))
        elif f == 2:
            D.update(pitch=2, base=BASE + 0.5, capw=1.13, caph=1.12, bulge=0.10, eyes="shut", glow=[1.0] * len(BLISTERS))
        else:
            #        base   capw  caph  dent  slack torn  pitch roll st   bulge  gills
            k = {3: (13.5, 1.10, 0.74, 0.36, 0.45, 0.46, 3, 3, 1.02, 0.10, 0.9), 4: (7.0, 1.08, 0.56, 0.50, 0.85, 0.50, 4, 7, 0.98, 0.16, 0.7),
                 5: (2.4, 1.08, 0.38, 0.60, 1.0, 0.52, 3, 7, 0.86, 0.10, 0.45), 6: (1.9, 1.09, 0.34, 0.62, 1.0, 0.52, 3, 7, 0.86, 0.10, 0.45)}[min(f, 6)]
            D.update(base=k[0], capw=k[1], caph=k[2], dent=k[3], slack=k[4], torn=k[5], pitch=k[6], roll=k[7], st=k[8], bulge=k[9], gills=k[10], tip=0.0, eyes="shut", face=False,
                     glow=dark if f > 3 else [0.4] * len(BLISTERS), burst={3: 0.25, 4: 0.75, 5: 1.0}.get(f), blis=0.85, dead=f > 3)
    elif anim == "sprout":
        return sprout(f)
    return D


def sprout(f):
    """The entrance: 0 a bump of cap; 1 a button; 2, 3 a small thin mushroom; 4-11 four gulps, each a frame too fat and a frame settled; 12 squashed;
    13 sprung up, stretched, blisters bright; 14 settling; 15 the still."""
    D = rest()
    if f == 15:
        return channels("idle", 0)
    #        size  cap w  cap h  stalk h  stalk w  feet  gills  sink  blisters  glow
    k = [(0.26, 1.00, 0.46, 0.00, 0.80, 0.0, 0.0, 0.0, 0.0, 0.0), (0.34, 1.00, 0.95, 0.16, 0.95, 0.0, 0.0, 0.0, 0.0, 0.0),
         (0.36, 0.88, 0.80, 1.05, 0.66, 0.0, 0.3, 0.0, 0.0, 0.0), (0.42, 0.95, 0.86, 1.42, 0.62, 0.55, 0.4, 0.0, 0.0, 0.0),
         (0.62, 1.16, 0.90, 0.96, 0.74, 0.5, 0.6, 0.0, 0.5, 0.8), (0.60, 0.98, 1.00, 1.06, 0.62, 0.55, 0.7, 0.0, 0.5, 0.2),
         (0.76, 1.16, 0.90, 0.84, 0.94, 0.7, 0.8, 0.0, 0.65, 0.8), (0.73, 0.98, 1.00, 0.97, 0.82, 0.75, 0.8, 0.0, 0.65, 0.2),
         (0.89, 1.15, 0.90, 0.86, 1.06, 0.85, 0.9, 0.0, 0.85, 0.8), (0.86, 0.98, 1.00, 0.98, 0.94, 0.9, 0.9, 0.0, 0.85, 0.2),
         (1.02, 1.13, 0.90, 0.88, 1.10, 1.0, 1.0, 0.0, 1.0, 0.8), (0.98, 0.99, 1.00, 0.98, 1.00, 1.0, 1.0, 0.0, 1.0, 0.2),
         (1.00, 1.17, 0.66, 0.66, 1.12, 1.0, 0.9, 0.0, 1.0, 0.5), (1.00, 0.93, 1.16, 1.18, 0.92, 1.0, 1.1, 0.0, 1.0, 1.0),
         (1.00, 1.03, 0.95, 0.95, 1.03, 1.0, 1.0, 0.0, 1.0, 0.6)][f]
    D.update(k=k[0], capw=k[0] * k[1], caph=k[0] * k[2], base=BASE * k[0] * k[3], st=k[0] * k[4], feet=k[0] * k[5] if k[5] else 0.0, gills=k[6], blis=k[8] * (1 if k[0] < 0.9 else 1),
             tip=min(1.0, k[0]), face=f >= 8, eyes="shut" if f < 13 else "open", glow=[k[9]] * len(BLISTERS))
    if f == 0:
        D["sink"] = 1.0
    return D


# ------------------------------------------------------------ the ray caster --
AY = BOT_ROW - 0.1
_DIR, _KEY = tuple((-VIEW).tolist()), tuple(KEY.tolist())


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + P[..., 0], AY - P @ UPV], -1)


def pose(anim, f, deg):
    D = channels(anim, f)
    V, F, Rg, G, Q = build(D)
    Rz = rot("z", deg)
    W = V @ Rz.T
    seat = W[W[:, 2] > -0.01]
    low = float((np.where(W[:, 2:3] < 0, W * np.array([1, 1, 0]), W) @ UPV).min())          # the nearest point on the ground stands on the ground row
    back = np.array([0.0, -low / UPV[1], 0.0])
    return dict(anim=anim, f=f, deg=deg, D=D, W=W + back, F=F, R=Rg, G=G, Q=Q, Rz=Rz, back=back)


def cast(P):
    W, F = P["W"], P["F"]
    tl = [tuple(t) for t in F.tolist()]
    bvh = BVHTree.FromPolygons(W.tolist(), tl, all_triangles=True)
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    h, w = (y1 - y0) * K, (x1 - x0) * K
    idx, dist = np.full(h * w, -1, dtype=np.int64), np.zeros(h * w)
    n, rc = 0, bvh.ray_cast
    for j in range(h):
        t = AY - (y0 + (j + 0.5) / K)
        oy, oz = UPV[1] * t + VIEW[1] * 200.0, UPV[2] * t + VIEW[2] * 200.0
        for i in range(w):
            hit = rc((x0 + (i + 0.5) / K - AX, oy, oz), _DIR)
            if hit[0] is not None and hit[0][2] > -0.02:                     # (what is under the ground is not seen)
                idx[n], dist[n] = hit[2], hit[3]
            n += 1
    hi = np.nonzero(idx >= 0)[0]
    jj, ii = hi // w, hi % w
    tt = AY - (y0 + (jj + 0.5) / K)
    org = np.stack([x0 + (ii + 0.5) / K - AX, UPV[1] * tt + VIEW[1] * 200.0, UPV[2] * tt + VIEW[2] * 200.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    tri = F[idx[hi]]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    fn = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]])
    vn = np.zeros_like(W)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11, d20, d21 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1), (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1, b2 = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2
    sn = vn[tri[:, 0]] * b0[:, None] + vn[tri[:, 1]] * b1[:, None] + vn[tri[:, 2]] * b2[:, None]
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-12)
    gn = np.cross(v0, v1)
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    sn = np.where(((sn * gn).sum(1) < 0)[:, None], -sn, sn)
    sn = np.where(((gn @ VIEW) < 0)[:, None], -sn, sn)
    gn = np.where(((gn @ VIEW) < 0)[:, None], -gn, gn)
    Q = P["Q"]
    qu = Q[tri[:, 0], 0] + b1 * angdiff(Q[tri[:, 1], 0], Q[tri[:, 0], 0]) + b2 * angdiff(Q[tri[:, 2], 0], Q[tri[:, 0], 0])
    qv = Q[tri[:, 0], 1] * b0 + Q[tri[:, 1], 1] * b1 + Q[tri[:, 2], 1] * b2
    reg = paint(P["R"][idx[hi]].copy(), qu, qv, P["D"])
    so = loc + gn * 0.15 + KEY * 0.1
    shadow = np.array([rc(o, _KEY, 80.0)[0] is not None for o in so.tolist()])
    NR = len(RN)

    def full(vals, fill, dtype, tail=()):
        a = np.full((h * w,) + tail, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape((y1 - y0, K, x1 - x0, K) + tail).swapaxes(1, 2).reshape((y1 - y0, x1 - x0, K * K) + tail)

    Rf = full(reg, -1, np.int64)
    counts = np.stack([(Rf == r).sum(-1) for r in range(NR)], -1)
    cov = (Rf >= 0).mean(-1)
    win = counts.argmax(-1)
    sel = Rf == win[..., None]
    ns = np.maximum(sel.sum(-1), 1)
    nrm = (full(sn, 0.0, float, (3,)) * sel[..., None]).sum(2)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
    dep = (full(dist[hi], 0.0, float) * sel).sum(-1) / ns
    shad = (full(shadow, False, bool) * sel).sum(-1) / ns
    grp = np.where(sel, full(P["G"][idx[hi]], 0, np.int64), -1).max(-1)

    def place(a, fill, dtype, tail=()):
        o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    return dict(cov=place(cov, 0.0, float), reg=place(np.where(cov > 0, win, -1), -1, np.int64), counts=place(counts, 0, np.int64, (NR,)), nrm=place(nrm, 0.0, float, (3,)),
                dep=place(np.where(cov > 0, dep, 999.0), 999.0, float), shad=place(shad, 0.0, float), grp=place(np.maximum(grp, 0), 0, np.int64))


def shifted(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def grow(m):
    out = m.copy()
    for dy, dx in N4:
        out |= shifted(m, dy, dx, False)
    return out


# ---------------------------------------------------------------- the stamps --
HOLD = {}                  # (view, blister) -> (shown, its pixels, where it stands) in that view's still
FACE_AT = {}               # view -> where the parts of the face stand in that view's still


def blister_at(P, i):
    """-> (the point, which way the skin looks there) in the world."""
    u, a = BLISTERS[i][0], BLISTERS[i][1]
    D = P["D"]
    M, O = cap_frame(D)
    e = 0.02
    p = [cap_point(np.array(u + du), np.array(a + da), D) for du, da in ((0, 0), (e, 0), (0, e))]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n = n / max(np.linalg.norm(n), 1e-9)
    if n @ np.array([math.sin(u), -math.cos(u), 0.6]) < 0:
        n = -n
    return (M @ p[0] + O) @ P["Rz"].T + P["back"], (M @ n) @ P["Rz"].T


def blister_px(n, r):
    """The pixels of a blister of radius r on skin that looks along n: (dx, dy, how far out 0..1, how far towards the light)."""
    nx, ny, nz = float(n[0]), float(n @ UPV), max(float(n @ VIEW), 0.62)
    if r < 1.2:
        return [(0, 0, 0.0, 0.0)]
    if r < 2.0:                                       # the small ones: two by two
        return [(0, 0, 0.2, 0.5), (1, 0, 0.5, 0.0), (0, 1, 0.5, 0.0), (1, 1, 0.7, -0.5)]
    out = []
    m = int(r) + 2
    for dy in range(-m, m + 1):
        for dx in range(-m, m + 1):
            ex, ey = dx, -dy
            d = math.sqrt(ex * ex + ey * ey + ((nx * ex + ny * ey) / nz) ** 2 * 0.6)
            if d <= r - 0.35:
                out.append((dx, dy, d / r, (-ex + ey) / 1.414 / r))
    return out


def step(P, key, at, x, y, prev):
    """The pixel a stamp stands on: it follows its point of the skin, but does not hop to and fro."""
    off = []
    for i, d in enumerate((x - at[0], y - at[1])):
        o = math.floor(d + 0.5)
        if prev is not None and key in prev and abs(d - prev[key][i]) < 0.8:
            o = prev[key][i]
        off.append(o)
    P["off"][key] = tuple(off)
    return math.floor(at[0]) + off[0], math.floor(at[1]) + off[1]


# the face: rows of characters, written for the eye on ITS RIGHT (the left of the picture, seen from the front): k black, e the eye, E its bright pixel, m the mouth
EYES = dict(full=["kkkkk", "kkeEk", "keeek", ".kkkk"], narrow=["kkk", "keE", "kee", ".kk"], shut=["kkkkk", "kkkkk", "keekk", ".kkk."], shutn=["kkk", "kkk", "kek", ".k."])
MOUTH = dict(full=["...kkkk...", ".kkmmmmkk.", "kkmmkkmmkk", "kk.kk.kkmk", "k......kk."], three=["..kkkk", ".kmmmk", "kkmkmk", "kk..kk", "k...k."], side=["kk", "mk", "mk", ".k"])


def shade(B, P, prev=None):
    D, deg = P["D"], P["deg"]
    cov, reg = B["cov"], B["reg"].copy()
    P["off"], was = {}, None if prev is None else prev["off"]
    if prev is None:
        solid = cov >= 0.5
    else:
        solid = np.where(prev["solid"], cov >= 0.42, cov >= 0.58)
        pr = prev["reg"]
        keep = (pr >= 0) & (np.take_along_axis(B["counts"], np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.75 * B["counts"].max(-1)) & (B["counts"].max(-1) > 0)
        reg = np.where(keep, pr, reg)
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r], -9.0, v)
    T = REG_T[r]
    tone = (lit[..., None] > T).sum(-1)
    if prev is not None:
        pt, same = prev["tone"], prev["solid"] & (prev["reg"] == reg)
        lo = np.take_along_axis(np.concatenate([np.full(T.shape[:2] + (1,), -99.0), T], -1), pt[..., None], -1)[..., 0]
        hi = np.take_along_axis(np.concatenate([T, np.full(T.shape[:2] + (1,), 99.0)], -1), pt[..., None], -1)[..., 0]
        tone = np.where(same & (lit > lo - 0.06) & (lit < hi + 0.06), pt, tone)
    big_ = (reg == RI["cap"]) | (reg == RI["stalk"]) | (reg == RI["stain"]) | (reg == RI["pit"]) | (reg == RI["foot"])
    for _ in range(2):                                     # no tone stands alone, nor is it a line one pixel wide
        c_ = np.stack([np.where(shifted(solid, dy, dx, False) & (shifted(reg, dy, dx, -1) == reg), shifted(tone, dy, dx, -1), -1) for dy, dx in N4])
        lone = solid & big_ & ((c_ == tone[None]).sum(0) == 0) & ((c_ >= 0).sum(0) >= 2)
        tone = np.where(lone, np.stack([(c_ == t).sum(0) for t in range(4)]).argmax(0), tone)
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    # ---- a line where one part stands in front of another
    g, line = B["grp"], np.zeros(solid.shape, dtype=bool)
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 999.0), shifted(solid, dy, dx, False)
        gap = np.where((g == GROUPS["gill"]) & (ng == GROUPS["cap"]), 99.0, np.where((g == GROUPS["stalk"]) & (ng == GROUPS["foot"]), 9.0, 1.6))
        line |= solid & ns & (ng != g) & (B["dep"] - nd > gap * hold)
    img[line] = C_OUT
    if D["face"] or P["anim"] != "death":                # the rim keeps the top of the stalk in the dark
        over, dark = (g == GROUPS["cap"]) | (g == GROUPS["gill"]) & solid, np.zeros(solid.shape, dtype=bool)
        for q in range(1, 1 + max(1, int(round(4 * D["k"])))):
            dark |= shifted(over, q, 0, False)
        dark &= solid & ((reg == RI["stalk"]) | (reg == RI["stain"])) & ~line
        img[dark] = np.where((tone >= 1)[dark], ci("3f3b28"), ci("2f2c1e"))
    # ---- the blisters
    base_ok = solid & np.isin(reg, (RI["cap"], RI["pit"], RI["lip"])) & ~line
    if D["blis"] > 0.05:
        still = P["anim"] in ("idle", "walk")
        order = sorted(range(len(BLISTERS)), key=lambda q: float(blister_at(P, q)[0] @ VIEW))
        for i in order:
            pt, n = blister_at(P, i)
            rad = BLISTERS[i][2] * D["blis"] * (1.0 if P["anim"] != "sprout" else 1.0)
            x_, y_ = project(pt)
            h_ = HOLD.get((deg, i))
            if h_ is None and P["anim"] == "idle" and P["f"] == 0:
                h_ = HOLD[(deg, i)] = (float(n @ VIEW) > 0.24, blister_px(n, rad), (x_, y_), n)
            if h_ is not None and (still or (abs(D["blis"] - 1) < 0.01 and float(n @ h_[3]) > 0.97)):
                shown, px, at = h_[0], h_[1], h_[2]
                ax_, ay_ = step(P, i, at, x_, y_, was)
            else:
                shown, px = float(n @ VIEW) > 0.24, blister_px(n, rad)
                ax_, ay_ = math.floor(x_), math.floor(y_)
            if not shown or not px:
                continue
            own = {(ax_ + q[0], ay_ + q[1]) for q in px if 0 <= ax_ + q[0] < CELL and 0 <= ay_ + q[1] < CELL and base_ok[ay_ + q[1], ax_ + q[0]]}
            if len(own) < 0.7 * len(px):
                continue
            if D["dead"]:                               # popped
                if BLISTERS[i][2] < 2.0 or i == 1:
                    continue
                for x, y in own:
                    img[y, x] = ci("4c5c28") if (x - 1, y) in own and (x, y - 1) in own else ci("2b3517")
                continue
            gl = D["glow"][i]
            for x, y in own:                            # a dark ring under it, on the side away from the light
                for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1), (1, -1)):
                    q = (x + dx, y + dy)
                    if q not in own and 0 <= q[0] < CELL and 0 <= q[1] < CELL and base_ok[q[1], q[0]]:
                        img[q[1], q[0]] = C_RING
            best = max(px, key=lambda q: q[3] - 0.35 * abs(q[2] - 0.35))
            for dx, dy, d, lt in px:
                q = (ax_ + dx, ay_ + dy)
                if q not in own:
                    continue
                c = C_GLOW if (lt > -0.25 or gl > 0.62) else C_DIM
                if gl < 0.30 and lt < 0.15:
                    c = C_DIM
                img[q[1], q[0]] = c
            if rad >= 2.0:
                core = [(best[0], best[1])] + ([(best[0] + 1, best[1]), (best[0], best[1] + 1)] if rad > 2.2 and gl > 0.62 else [])
                for dx, dy in core:
                    q = (ax_ + dx, ay_ + dy)
                    if q in own:
                        img[q[1], q[0]] = C_CORE
    # ---- the face, on the front of the stalk
    if D["face"]:
        face(img, P, was, solid & np.isin(reg, (RI["stalk"], RI["stain"], RI["under"])))
    # ---- the outline over everything, then the spores
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    for t, motes in ((D["spores"], SPORES), (D["burst"], BURST)):
        if t is not None:
            for x, y, c, s in motes(P, t):
                for dy in range(s):
                    for dx in range(s):
                        X, Y = x + dx, y + dy
                        if 3 <= X < CELL - 3 and 3 <= Y < BOT_ROW and not (s == 3 and dx == 2 and dy != 1) and (motes is BURST or not (solid[Y, X] or ringm[Y, X])):
                            img[Y, X] = C_CORE if (c == 2 and dx < s - 1 and dy == 0) else C_DIM if (c == 0 or (s == 3 and dy == 2)) else C_GLOW
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, off=P["off"])


def on_stalk(P, u, z):
    """A point of the stalk's skin: u from its front, z px over the ground."""
    D = P["D"]
    M, O = cap_frame(D)
    topc = O + M @ np.array([0.0, 0.0, 3.0 * D["k"]])
    t = min(max(z * D["k"] / max(topc[2], 1e-6), 0.0), 1.0)
    r = D["st"] * stalk_r(t) * (1 + D["bulge"] * math.sin(math.pi * t))
    p = np.array([topc[0] * t * t + r * math.sin(u), topc[1] * t * t - r * math.cos(u), topc[2] * t])
    return p @ P["Rz"].T + P["back"], np.array([math.sin(u), -math.cos(u), 0.0]) @ P["Rz"].T


FACE = dict(eye=(0.46, 9.4), mouth=3.7)


def face(img, P, was, skin):
    deg, D = P["deg"], P["D"]
    side = {0: "s", 45: "q", 315: "q", 90: "p", 270: "p"}.get(deg)
    if side is None:
        return
    col = dict(k=C_DARK, e=C_EYE, E=C_EYE2, m=C_MAW)

    def put(key, pt, rows, flip):
        x_, y_ = project(pt)
        at = FACE_AT.setdefault((deg, key), (x_, y_))
        ax_, ay_ = step(P, key, at, x_, y_, was)
        w = len(rows[0])
        for j, row in enumerate(rows):
            for i, ch in enumerate(row[::-1] if flip else row):
                X, Y = ax_ - w // 2 + i, ay_ - len(rows) // 2 + j
                if ch != "." and 0 <= X < CELL and 0 <= Y < CELL and skin[Y, X]:
                    img[Y, X] = col[ch]

    shut = D["eyes"] == "shut"
    for sg in (-1.0, 1.0):                         # -1: its right eye
        pt, n = on_stalk(P, sg * FACE["eye"][0], FACE["eye"][1])
        if float(n @ VIEW) < 0.12:
            continue
        narrow = abs(float(n[0])) > 0.72
        rows = EYES[("shutn" if narrow else "shut") if shut else ("narrow" if narrow else "full")]
        put(("e", sg), pt - np.array([0, 0, 1.4 if side == "p" else 0.0]), rows, sg > 0)
    pt, n = on_stalk(P, 0.0, FACE["mouth"])
    if side == "s":
        put("m", pt, MOUTH["full"], False)
    elif side == "q":
        put("m", pt, MOUTH["three"], deg == 315)
    else:
        put("m", on_stalk(P, 0.25 if deg == 90 else -0.25, FACE["mouth"])[0], MOUTH["side"], deg == 270)


def puff(p, s, c):
    x, y = project(p)
    return int(math.floor(x)) - s // 2, int(math.floor(y)) - s // 2, c, s


def SPORES(P, t):
    """The burst at the front of the rim: motes thrown out and up, the same ones in all three frames. t: 0 just out, 1 last seen."""
    out = []
    for i in range(34):
        h1, h2, h3 = ((math.sin(i * 12.9898 + s) * 43758.5453) % 1.0 for s in (1.0, 2.0, 3.0))
        u = ((i + 0.6 * h2) / 33.0 - 0.5) * 4.0
        r = 21.5 + (1.0 + 12.0 * h1) * (0.55 + 0.45 * t)
        z = 1.0 + 8.0 * h2 + (8.0 + 9.0 * h3) * (0.25 + 0.95 * t) - 3.0 * t * t
        s = (3 if i % 3 == 0 else 2) if t < 0.3 else (3 if i % 5 == 0 else 2 if i % 2 else 1) if t < 0.8 else (2 if i % 4 == 0 else 1)
        if t > 0.8 and i % 3 == 1:
            continue
        out.append(puff(np.array([r * math.sin(u), -P["D"]["lean"] - r * math.cos(u), z]) @ P["Rz"].T + P["back"], s, 2 if t < 0.8 else 1 if i % 2 else 0))
    return out


def BURST(P, t):
    """What flies out of the crown when it bursts."""
    out = []
    for i in range(16):
        h1, h2, h3 = ((math.sin(i * 78.233 + s) * 43758.5453) % 1.0 for s in (1.0, 2.0, 3.0))
        a = 2 * math.pi * (i + 0.5 * h1) / 16
        r = (6.0 + 19.0 * h2) * (0.30 + 0.70 * t)
        z = 21.0 + (16.0 + 9.0 * h3) * 4 * (0.30 + 0.38 * t) * (1 - (0.30 + 0.38 * t)) - 13.0 * t
        s = (3 if i % 3 == 0 else 2) if t < 0.5 else (3 if i % 5 == 0 else 2 if i % 2 else 1) if t < 0.9 else (2 if i % 4 == 0 else 1)
        if t > 0.9 and i % 3 == 1:
            continue
        out.append(puff(np.array([r * math.cos(a), r * math.sin(a) * 0.8, z]) + P["back"], s, 2 if t < 0.9 else 1 if i % 2 else 0))
    return out


# ---------------------------------------------------------------- image i/o ---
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
cells = {}
for dname, deg in DIRS:
    for anim in ANIMS:
        if anim == "sprout" and dname != "s":
            continue
        n = 16 if anim == "sprout" else 1 if QUICK else FRAMES
        loop = anim in ("idle", "walk") and not QUICK
        bufs = {}
        for f in range(n):
            P = pose(anim, f, deg)
            bufs[f] = (cast(P), P)
        if anim == "idle":
            shade(*bufs[0], None)                          # the still decides which blisters this view shows, and their shape
        state = None
        for _pass in range(2 if loop else 1):
            for f in range(n):
                img, state = shade(bufs[f][0], bufs[f][1], state if loop else None)
                cells[(dname, anim, f)] = img
        for f in ({"attack": (0, 7), "death": (0,), "sprout": (15,)}.get(anim, ())):
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
        if anim == "death":
            cells[(dname, anim, 7)] = cells[(dname, anim, 6)].copy()
    print(f"[pod] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[pod] colours used: {len(used)} (limit 32): {' '.join(used)}")


def box(im):
    ys, xs = np.nonzero(im >= 0)
    return int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())


for dname, _ in DIRS:
    y0, y1, x0, x1 = box(cells[(dname, "idle", 0)])
    print(f"[pod] {dname:>2} still: rows {y0}..{y1} = {y1 - y0 + 1} px, cols {x0}..{x1} = {x1 - x0 + 1} px (middle {(x0 + x1 + 1) / 2:.1f})")
for dname, _ in DIRS:
    for anim in ANIMS:
        bx = [box(cells[(dname, anim, f)]) for f in range(16) if (dname, anim, f) in cells]
        if not bx:
            continue
        mg = (min(b[2] for b in bx), min(CELL - 1 - b[3] for b in bx), min(b[0] for b in bx))
        if min(mg) < 3 or max(b[1] for b in bx) > BOT_ROW or anim == "sprout":
            print(f"[pod] {dname:>2} {anim}: margins L {mg[0]} R {mg[1]} T {mg[2]}; heights {' '.join(str(b[1] - b[0] + 1) for b in bx)}; lowest rows {' '.join(str(b[1]) for b in bx)}"
                  + (" <-- MARGIN" if min(mg) < 3 or max(b[1] for b in bx) > BOT_ROW else ""))

# -------------------------------------------------------------------- output --
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    if QUICK:
        continue
    for a in ANIMS:
        if a == "sprout":
            continue
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", 7)]))
if ("s", "sprout", 0) in cells:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    strip = np.concatenate([to_rgba(cells[("s", "sprout", f)]) for f in range(16)], 1)
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_sprout.png"), strip)
    save_rgba(os.path.join(OUT, "enter_s_sprout_3x.png"), big(np.concatenate([flat(strip[:, :8 * CELL], BG_MOSS), flat(strip[:, 8 * CELL:], BG_MOSS)], 0), 3))
if all((d, "idle", 0) in cells for d in COMPASS):
    st = [to_rgba(cells[(d, "idle", 0)]) for d in COMPASS]
    save_rgba(os.path.join(OUT, "eight.png"), big(np.concatenate([np.concatenate([flat(c, bg) for c in st], 1) for bg in (BG_MOSS, BG_WOOD)], 0), 3))
if all((d, "death", 7) in cells for d in COMPASS):
    st = [to_rgba(cells[(d, "death", 7)]) for d in COMPASS]
    save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([np.concatenate([flat(c, bg)[30:78] for c in st], 1) for bg in (BG_MOSS, BG_WOOD)], 0), 3))
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3", "--bg=" + BG_MOSS, "--dirs=" + ",".join(COMPASS), OUT],
                         capture_output=True, text=True, timeout=180)
    print("[pod]", (res.stdout or res.stderr).strip())
print(f"[pod] done in {time.time() - T0:.0f}s -> {OUT}")
