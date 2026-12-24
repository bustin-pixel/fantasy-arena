"""Slime blob -- a table-driven builder for the game's armless slimes.

  blender -b --factory-startup -P tools/blender-sprites/slime_knight/blob.py -- --variant slime_squire

The owner's rule: JUST A BLOB, NO ARMS. A gelatinous dome with a spreading, lobed foot where it meets the ground, a
glossy highlight, bubbles rising in it (or, by the table, a darker core seen through the gel), and two dark eyes that
say which way it faces. Nothing else: no arms, hands, legs, weapon or ground.

Built for `slime_squire` ("Slime Blob"): the little runners a dying Slime Knight is flung into (slimeKnight.ts: they
never fight, they ooze slowly back to his corpse and the first to arrive is him again; killed on the way, one bursts).
It had no pixel sprite: the game drew the hand-drawn drawSlime (src/assets/sprites.ts) at 0.6. Its greens are the
unit's own (#3ec46f, #c9f9d8) and the Slime Knight's ooze (#2b9d54, #a7f3c0, #008623: slime_knight.py), so that the
blobs are plainly what was inside him.

A VARIANT IS ONE ROW OF A TABLE (VARIANTS, below): its id, its size in pixels, its colours. See BLOB-NOTES.md for how
to add one.

Also in the table, for the first dungeon (The Depths): `slime` ("Slime", the rare legendary: big, dark, a core in the gel,
glowing slit eyes) and `slime_clone` ("Slimeling", what it splits into: small, lighter, angry little eyes). Both fight,
so their attack is a real blow (a slam, the foot planted) and not the squire's pulse; both burst when they die. What
they add is switched on by optional keys of their rows, so that `slime_squire` is drawn exactly as before (proved file
for file against the game's 48: see BLOB-NOTES.md).

Same pipeline as slime_knight.py and the rest of the pixel roster (../necromancer/STYLE-NOTES.md): nothing is rendered
through EEVEE or Cycles. The dome is a mesh, deformed per frame (squash, stretch, lean, sway), ray-cast through the
sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into coverage / normal buffers, and the picture is then
DECIDED per pixel in palette colours: hard pixels, a 1 px outline in the darkest shade of its own hue, alpha 0 or 255.

EIGHT REAL VIEWS: the body turns under a fixed camera and a fixed light (upper left). The body is round, so the facing
is told by the eyes (both from the front, one from the side, none from behind), by the highlight, which stays put in the
world and so moves across the body as it turns, by the lean of the dome (its top sits forward of its foot), and by the
lobes of the foot, which turn with it.

Clips (8 frames each):
  idle    a slow breath: it sinks and spreads, rises and narrows, and sways; a bubble rises through it. Loops.
  walk    a crawl, slow and gooey: the front reaches out low, the hump travels forward over it, the back is drawn in.
          The foot is on the ground in every frame; the middle stays on x = 40. Loops.
  attack  it never attacks (damage 0), but the game needs the strip: a harmless pulse in place. It gathers (1, 2),
          stands up tall on frame 3, drops and spreads (4), rebounds (5, 6) and is the still again (7).
  death   it is hit and flattens (1), swells (2), bursts (3: drops fly, the eyes are gone), and what is left runs out
          into a small puddle (4, 5) and lies still (6, 7). The corpse is that puddle.

Output (--out, default ./out/<variant>): <id>_<dir>.png, <id>_<dir>_{idle,walk,attack,death}.png, <id>_corpse_<dir>.png
for the eight dirs, plus compare.png (there is no current pixel sprite: that side is left empty), eight.png, lineup.png
(beside the Slime Knight, 4x and 1x), corpses.png, all.gif and review sheets in _views.

Options (after `--`):  --variant <id>   --dirs se,ne   --anims idle,walk   --ss 4   --out <dir>   --no-gif
Model axes: X = side (+X is its left), -Y = front, Z = up.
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


# ------------------------------------------------------------------ variants --
# One row a slime. Sizes are in sprite pixels, outline included, measured on the se still.
#   width, height   the blob at rest (the hand-drawn Slime Blob is 0.51 of the hand-drawn Slime Knight's body height:
#                   21 of 41 units; the pixel Slime Knight's body is 44 px, so the blob is 21 px)
#   pal             outline (the darkest shade of its own hue), deep (the core, and the foot's shade), shade, body,
#                   lit (the side towards the light), light (the cap round the gloss), gloss, eye, shine (the light in
#                   an eye; None for none)
#   eye             (width, height) of one eye in px        eye_at  (side, height) of an eye on the dome, 0..1
#   lobes, skirt    how many lobes the foot has, and how far it spreads beyond the dome (of the radius)
#   lean            how far the top of the dome sits forward of the foot (of the radius)
#   crawl           how far it reaches and gathers in the walk (of its length)
#   core, bubbles   the darker core seen through the gel; how many bubbles rise through it in the idle
#   drops           how many drops fly when it bursts
VARIANTS = {
    "slime_squire": dict(
        name="Slime Blob", width=22, height=20,
        pal=dict(outline="0e3b23", deep="008623", shade="2b9d54", body="3ec46f", lit="72dc98", light="a7f3c0", gloss="c9f9d8",
                 eye="17141f", shine=None),
        eye=(2, 3), eye_at=(0.40, 0.50), lobes=3, skirt=0.20, lean=0.14, crawl=0.15, core=False, bubbles=2, drops=4),
    # ---- The Depths (the first dungeon): the rare legendary Slime and the Slimelings it splits into (kits/slime.ts:
    # both fight in melee and both burst when they die). Sizes from the hand-drawn drawSlime: the Slime is drawn at 1.0,
    # the Slimeling at 0.7, the Slime Blob above at 0.6 (BLOB-NOTES.md).
    # Optional keys, used only by these rows (a row without them is drawn exactly as before):
    #   mesh         (round, up) resolution of the dome              lob         depth of the foot's lobes (1 = as before)
    #   eye_shape    an eye as rows of characters, drawn for the eye whose inner side (the middle of the face) is on the
    #                right and mirrored for the other: e eye, p pupil, s shine, k dark rim or brow, . nothing.
    #                With it the eye rides one fixed point of the surface and which eyes show is decided once a view.
    #   eye_shut     the same, for the frame it is hit            gloss, gloss_flat   the window of light, as (dy, dx)
    #   bubble_at    (side, size px, phase) a bubble              attack      "slam": a real blow (the squire only pulses)
    #   drop_far, drop_size   how far the burst throws its drops, and how big they are (1 = as before)
    #   pal: pupil, core (the core seen through the gel), core2 (its middle)
    #   beside       roster units of the game for lineup.png (their se stills), then every blob
    "slime": dict(
        name="Slime", width=46, height=40,
        pal=dict(outline="041f0d", deep="08502a", shade="0a6130", body="0f823b", lit="16a34a", light="4fca66", gloss="c4f5a6",
                 eye="b9d334", shine="f2f7a8", pupil="0d0b12", core="07401f", core2="052f17"),
        eye=(6, 5), eye_at=(0.48, 0.70),
        eye_shape=["kk....",
                   "eekk..",
                   "eeepkk",
                   "eeepe.",
                   ".eee.."],
        eye_shut=["......",
                  "......",
                  "kkk...",
                  "eeekkk",
                  "......"],
        eye_far=["k...",
                 "ekk.",
                 "eepk",
                 "eepe",
                 ".ee."],
        eye_far_shut=["....",
                      "....",
                      "kk..",
                      "eekk",
                      "...."],
        mesh=(64, 32), lobes=6, skirt=0.30, skirt_pow=14, lob=1.1, lob3=0.6, lob_pow=7, lean=0.12, crawl=0.14,
        core=True, core_z=0.42, core_size=(0.70, 0.37, 0.50), bubbles=5, drops=7,
        bubble_at=[(-0.46, 2, 0.00), (0.56, 1, 0.26), (-0.06, 1, 0.14), (0.26, 2, 0.66), (-0.72, 1, 0.82)],
        gloss=((-1, 0), (-1, 1), (0, -1), (0, 0), (0, 1), (1, -1), (1, 0), (3, 2), (4, 2)),
        gloss_flat=((0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 7), (1, 8)), gloss_dir=(-0.42, -0.42, 0.80),
        attack="slam", drop_far=0.80, drop_size=0.80, beside=("outlaw", "skeleton", "ogre")),
    "slime_clone": dict(
        name="Slimeling", width=26, height=24,
        pal=dict(outline="0b3d1e", deep="12893d", shade="16a34a", body="22c55e", lit="62dd6a", light="a6ee84", gloss="e2fbc4",
                 eye="b9d334", shine=None, pupil="0d0b12", core="16a34a", core2="12893d"),
        eye=(3, 3), eye_at=(0.44, 0.62),
        eye_shape=["p..",
                   "pep",
                   ".pp"],
        eye_shut=["...",
                  "pp.",
                  ".pp"],
        eye_far=["p.",
                 "ep",
                 "pp"],
        eye_far_shut=["..",
                      "p.",
                      "pp"],
        mesh=(48, 24), lobes=4, skirt=0.24, lean=0.16, crawl=0.18, core=True, core_z=0.38, core_size=(0.58, 0.30, 0.40),
        bubbles=3, drops=5, bubble_at=[(-0.40, 1, 0.00), (0.42, 1, 0.35), (0.02, 1, 0.68)],
        gloss=((0, 0), (0, 1), (1, 0), (1, 1), (3, 2)), gloss_dir=(-0.42, -0.42, 0.80),
        attack="slam", beside=("outlaw", "skeleton", "ogre")),
}
VARIANT = arg("--variant", "slime_squire")
if VARIANT not in VARIANTS:
    sys.exit(f"[blob] no variant '{VARIANT}': have {', '.join(VARIANTS)}")
V_ = VARIANTS[VARIANT]
UNIT = VARIANT

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", VARIANT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
KNIGHT_SE = os.path.join(HERE, "out", "slime_knight", "slime_knight_se.png")      # whose blob it is (lineup.png)
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
BOT_ROW = 72
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.60, -0.35, 0.72]); KEY /= np.linalg.norm(KEY)       # the light: upper left, in front (screen-locked)
HALF = KEY + VIEW; HALF /= np.linalg.norm(HALF)                          # where the gloss sits
BOUNCE = np.array([0.75, 0.10, -0.55]); BOUNCE /= np.linalg.norm(BOUNCE)   # light coming through the gel on the far side: low right
GLOSS_DIR = HALF            # the part of the dome that carries the gloss; a row's gloss_dir puts it elsewhere (up on the crown, clear of drawn eyes)
if V_.get("gloss_dir"):
    GLOSS_DIR = np.array(V_["gloss_dir"], dtype=float); GLOSS_DIR /= np.linalg.norm(GLOSS_DIR)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


P_ = V_["pal"]
C_OUT, C_DEEP, C_SHADE, C_BODY, C_LIT, C_LIGHT, C_GLOSS, C_EYE = (ci(P_[k]) for k in ("outline", "deep", "shade", "body", "lit", "light", "gloss", "eye"))
C_SHINE = ci(P_["shine"]) if P_.get("shine") else None
C_PUPIL = ci(P_["pupil"]) if P_.get("pupil") else C_EYE
C_CORE = ci(P_["core"]) if P_.get("core") else C_DEEP
C_CORE2 = ci(P_["core2"]) if P_.get("core2") else C_DEEP


# ----------------------------------------------------------------- geometry ---
NU, NV = V_.get("mesh", (40, 22))            # round the dome, and up it
PROFILE = float(arg("--profile", V_.get("profile", 2.5)))      # 2 = half an ellipse; more = fuller shoulders, a flatter crown
LOB3 = V_.get("lob3", 0.0)
SKIRT_POW, LOB_POW = V_.get("skirt_pow", 7), V_.get("lob_pow", 3)      # how low the foot's spread and its lobes stay (more = lower)
R0 = 1.0                   # the dome's radius: the model's unit


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def dome(H, D):
    """The blob as a closed mesh in its own frame, deformed by D:
    sz height, sl length (along -Y, its way), sw width, lean (top forward), sway (top to its left), bulge (the middle
    goes sideways: the jelly's second mode), fwd (the whole body shifted along its way), foot (how far the foot spreads),
    lob (how deep the foot's lobes are), spin (the lobes' phase).
    -> (verts (N, 3), tris)"""
    sz, sl, sw = D.get("sz", 1.0), D.get("sl", 1.0), D.get("sw", 1.0)
    skirt = V_["skirt"] * D.get("foot", 1.0)
    lob, nl = 0.07 * D.get("lob", 1.0) * V_.get("lob", 1.0), V_["lobes"]
    verts = []
    for j in range(NV + 1):
        v = j / NV
        a = v * math.pi / 2
        z = H * math.sin(a) ** 0.92
        r = R0 * (1.0 - (z / H) ** PROFILE) ** (1.0 / PROFILE) + R0 * skirt * (1.0 - v) ** SKIRT_POW
        h = z / H
        for i in range(NU):
            u = 2 * math.pi * i / NU
            rr = r * (1.0 + lob * (1.0 - v) ** LOB_POW * (math.sin(nl * u + D.get("spin", 0.4)) + 0.45 * math.sin((nl + 2) * u + 1.9)))
            if LOB3:         # a slow third wave under the lobes: the foot is not a regular star
                rr += r * lob * (1.0 - v) ** LOB_POW * LOB3 * math.sin((nl - 3) * u + 4.1)
            x, y = rr * math.sin(u) * sw, -rr * math.cos(u) * sl
            y += -(V_["lean"] + D.get("lean", 0.0)) * R0 * h ** 1.4 + -D.get("fwd", 0.0) * R0
            x += D.get("sway", 0.0) * R0 * h ** 1.4 + D.get("bulge", 0.0) * R0 * math.sin(math.pi * h)
            verts.append((x, y, z * sz))
    faces = []
    for j in range(NV):
        for i in range(NU):
            a, b = j * NU + i, j * NU + (i + 1) % NU
            faces.append((a, b, b + NU))
            faces.append((a, b + NU, a + NU))
    c = len(verts)
    verts.append((0.0, -D.get("fwd", 0.0) * R0, 0.0))
    for i in range(NU):
        faces.append((c, (i + 1) % NU, i))
    return np.array(verts), faces


def on_dome(H, D, side, height, front=1.0):
    """A point on the deformed surface: `side` of the radius to its left, `height` of H up, on the front (or back)."""
    verts, _ = dome(H, D)
    j = int(round(height_to_v(height) * NV))
    ring = verts[j * NU:(j + 1) * NU]
    half = (ring[:, 0].max() - ring[:, 0].min()) / 2
    cx = (ring[:, 0].max() + ring[:, 0].min()) / 2
    x = cx + side * half
    frontv = ring[ring[:, 1] <= np.median(ring[:, 1])] if front > 0 else ring[ring[:, 1] > np.median(ring[:, 1])]
    k = np.argmin(np.abs(frontv[:, 0] - x))
    return frontv[k]


def height_to_v(h):
    return math.asin(min(max(h, 0.0), 1.0) ** (1 / 0.92)) / (math.pi / 2)


def ball(c, r, n=8):
    verts, faces = [], []
    for j in range(1, n):
        a = math.pi * j / n
        for i in range(n):
            u = 2 * math.pi * i / n
            verts.append((c[0] + r * math.sin(a) * math.cos(u), c[1] + r * math.sin(a) * math.sin(u), c[2] + r * math.cos(a)))
    t, b = len(verts), len(verts) + 1
    verts += [(c[0], c[1], c[2] + r), (c[0], c[1], c[2] - r)]
    for j in range(n - 2):
        for i in range(n):
            a_, b_ = j * n + i, j * n + (i + 1) % n
            faces.append((a_, b_, b_ + n))
            faces.append((a_, b_ + n, a_ + n))
    for i in range(n):
        faces.append((t, (i + 1) % n, i))
        faces.append((b, (n - 2) * n + i, (n - 2) * n + (i + 1) % n))
    return np.array(verts), faces


# ------------------------------------------------------------------- the fit --
S_PX, AY, H_DOME = 10.0, 66.0, 1.3


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def _fit():
    """Scale and height from the variant's size in pixels (outline included), on the se still."""
    global S_PX, H_DOME
    for _ in range(12):
        Vd = dome(H_DOME, {})[0] @ rot_z(45).T
        wid = Vd[:, 0].max() - Vd[:, 0].min()
        S_PX = (V_["width"] - 2 + 0.2) / wid
        hgt = ((Vd @ UPV).max() - (Vd @ UPV).min()) * S_PX + 2 - 0.2
        H_DOME *= 1.0 + 0.9 * (V_["height"] - hgt) / max(hgt, 1e-6)


_fit()
print(f"[blob] {VARIANT}: scale {S_PX:.2f} px/unit, dome height {H_DOME:.3f} radii; wanted {V_['width']} x {V_['height']} px")


def _eye_fix():
    """For shaped eyes: where an eye sits, as two neighbouring vertices of one ring and a weight, found on the dome at rest."""
    vd, _ = dome(H_DOME, {})
    j = int(round(height_to_v(V_["eye_at"][1]) * NV))
    ring = vd[j * NU:(j + 1) * NU]
    half, cx = (ring[:, 0].max() - ring[:, 0].min()) / 2, (ring[:, 0].max() + ring[:, 0].min()) / 2
    out = {}
    for sx in (-1.0, 1.0):
        x = cx + sx * V_["eye_at"][0] * half
        best = None
        for i in range(NU):
            a, b = i, (i + 1) % NU
            if ring[a, 1] > 0 or ring[b, 1] > 0 or (ring[a, 0] - x) * (ring[b, 0] - x) > 0:      # the front half only
                continue
            w = (x - ring[a, 0]) / (ring[b, 0] - ring[a, 0]) if ring[b, 0] != ring[a, 0] else 0.0
            best = (j * NU + a, j * NU + b, float(w))
        out[sx] = best
    return out


EYE_FIX = _eye_fix() if V_.get("eye_shape") else None
EYE_HOLD = {}              # view -> for each eye (shown, which side its inner corner is on), decided on the first frame drawn


# -------------------------------------------------------------------- poses ---
def channels(anim, f):
    """The deformation of frame f, and what rides on it: eyes (0 gone, 1 shut, 2 open), drops (the burst), bubble phase."""
    ph = 2 * math.pi * f / FRAMES
    D = dict(eyes=2, drops=None, bub=None)
    if anim == "idle":
        b = math.sin(ph - 0.3)                                   # the breath: down and wide, up and narrow
        D.update(sz=1.0 + 0.055 * b, sl=1.0 - 0.028 * b, sw=1.0 - 0.028 * b, sway=0.050 * math.sin(ph - 1.3),
                 bulge=0.030 * math.sin(ph - 2.4), foot=1.0 - 0.25 * b, bub=f / FRAMES)
    elif anim == "walk":
        # the crawl: the front reaches out low (the body long and flat), then the hump comes forward over it and the
        # back is drawn in (short and tall). The foot's lobes roll back under it as it goes.
        c = V_["crawl"]
        s_, c_ = math.sin(ph), math.cos(ph)
        D.update(sl=1.0 + c * s_, sz=1.0 - 0.75 * c * s_, sw=1.0 - 0.18 * c * s_, lean=0.20 * c_ + 0.04, fwd=0.10 * c * c_,
                 sway=0.030 * math.sin(ph + 0.8), foot=1.0 + 0.3 * s_, lob=1.2)
    elif anim == "attack" and V_.get("attack") == "slam":
        # a real blow, the foot planted: it gathers low and back (1, 2), whips up and over, its top well forward of its
        # foot, on frame 3, hangs there slumped and spread (4), rebounds (5, 6) and is the still again (7)
        i = int(f) % FRAMES
        if i in (0, 7):
            return channels("idle", 0)
        I0 = channels("idle", 0)
        #            sz    sl    sw    lean   foot  (how much of the still's own sway is left)
        key = [None, (0.90, 1.05, 1.07, -0.12, 1.3, 0.60), (0.76, 1.10, 1.15, -0.24, 1.8, 0.25), (1.20, 1.06, 0.95, 0.58, 0.8, 0.0),
               (0.84, 1.12, 1.08, 0.40, 1.6, 0.0), (1.07, 0.98, 0.96, 0.14, 0.8, 0.25), (0.97, 1.02, 1.02, 0.03, 1.1, 0.60)][i]
        D.update(sz=key[0], sl=key[1], sw=key[2], lean=key[3], foot=key[4], sway=key[5] * I0["sway"], bulge=key[5] * I0["bulge"])
    elif anim == "attack":
        i = int(f) % FRAMES
        #            sz     sw/sl   lean   foot
        key = [(1.00, 1.00, 0.00, 1.0), (0.86, 1.08, -0.04, 1.5), (0.74, 1.15, -0.06, 1.9), (1.30, 0.87, 0.10, 0.3),
               (0.80, 1.12, 0.02, 1.8), (1.10, 0.95, 0.03, 0.7), (0.96, 1.02, 0.00, 1.2), (1.00, 1.00, 0.00, 1.0)][i]
        D.update(sz=key[0], sl=key[1], sw=key[1], lean=key[2], foot=key[3])
        if i in (0, 7):
            return channels("idle", 0)
    elif anim == "death":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0)
        #            sz    spread  lean   foot  lob  eyes
        key = [None, (0.76, 1.12, -0.10, 1.6, 1.0, 1), (1.20, 0.94, 0.02, 0.5, 1.0, 2), (0.52, 1.14, -0.08, 1.6, 1.2, 0),
               (0.25, 1.08, -0.12, 1.4, 1.2, 0), (0.15, 1.00, -0.14, 1.3, 1.1, 0), (0.12, 0.97, -0.14, 1.3, 1.1, 0),
               (0.12, 0.97, -0.14, 1.3, 1.1, 0)][i]
        D.update(sz=key[0], sl=key[1], sw=key[1], lean=key[2], foot=key[3], lob=key[4], eyes=key[5],
                 drops={3: 0.35, 4: 0.75, 5: 1.0, 6: 1.0, 7: 1.0}.get(i))
        if V_.get("eye_shape") and i == 2:
            D["eyes"] = 1        # a drawn eye stays shut from the hit to the burst: it does not blink for a single frame
    return D


def drops_at(t):
    """The drops of the burst at time t (0 just out, 1 landed): (centre, radius) in the world, the same from every side."""
    out = []
    n = V_["drops"]
    for k in range(n):
        a = 2 * math.pi * (k + 0.35) / n + 0.5
        stays = k == 1                                           # one drop lies where it lands, clear of the puddle; the rest fall back into it
        far = (1.95 if stays else 1.05) * R0 * V_.get("drop_far", 1.0)
        r = far * (0.45 + 0.55 * t)
        dy = math.sin(a) * r
        if dy < 0:               # towards the camera: not past the puddle's own front edge
            dy *= 0.45
        size = 0.20 * R0 * V_.get("drop_size", 1.0) * (1.0 if stays else 1.0 - 0.9 * ease((t - 0.6) / 0.4))
        z = 1.35 * H_DOME * 4 * t * (1 - t) * (0.5 + 0.2 * (k % 2)) + size * 0.55
        out.append((np.array([math.cos(a) * r, dy, z]), size))
    return out


def pose(anim, f, view_deg):
    D = channels(anim, f)
    Rz = rot_z(view_deg)
    Vd, F = dome(H_DOME, D)
    W = Vd @ Rz.T
    # THE FOOT IS ON THE GROUND ROW IN EVERY FRAME: whatever it does (spread, reach, burst) the nearest point of the body
    # sits on row 72, so it is moved along the line of sight, never squashed and never left hovering
    back = np.array([0.0, -float((W @ UPV).min()) / math.sin(ELEV), 0.0])
    W = W + back
    tris = list(F)
    kind = [0] * len(F)
    if D["drops"] is not None:
        for c, r in drops_at(D["drops"]):
            bv, bf = ball(c + back, r)
            off = len(W)
            W = np.concatenate([W, bv])
            tris += [tuple(i + off for i in t_) for t_ in bf]
            kind += [1] * len(bf)
    eyes, eye_n, face, eye_r = [], [], None, 0.0
    if D["eyes"]:
        vd_, _ = dome(H_DOME, D)
        j_ = int(round(height_to_v(V_["eye_at"][1]) * NV))
        mid_ = vd_[j_ * NU:(j_ + 1) * NU].mean(axis=0)                  # the middle of the dome at the eyes' height
        face = vd_[j_ * NU] @ Rz.T + back                               # the middle of the face: an eye's inner side looks at it
        eye_r = float(np.linalg.norm((vd_[j_ * NU:(j_ + 1) * NU] - mid_)[:, :2], axis=1).mean())      # the dome's radius there
        for sx in (-1.0, 1.0):
            if EYE_FIX:      # one point of the surface in every frame, so that an eye never hops from vertex to vertex
                a_, b_, w_ = EYE_FIX[sx]
                p_ = vd_[a_] * (1 - w_) + vd_[b_] * w_
            else:
                p_ = on_dome(H_DOME, D, sx * V_["eye_at"][0], V_["eye_at"][1])
            r_ = p_ - mid_
            r_[2] = 0.3 * math.hypot(r_[0], r_[1])                      # (the dome leans back a little at that height)
            eyes.append(p_ @ Rz.T + back)
            eye_n.append(r_ / np.linalg.norm(r_) @ Rz.T)                # the way that eye looks: decides whether the camera sees it
    core = np.array([0.0, -(V_["lean"] + D.get("lean", 0.0)) * 0.35 - D.get("fwd", 0.0), V_.get("core_z", 0.36) * H_DOME * D.get("sz", 1.0)]) @ Rz.T
    core[0] += 0.5 * D.get("sway", 0.0) + D.get("bulge", 0.0)
    core = core + back
    return dict(W=W, tris=tris, kind=np.array(kind), D=D, eyes=eyes, eye_n=eye_n, face=face, eye_r=eye_r, core=core, view=view_deg, Rz=Rz, back=back,
                fwd=Rz @ np.array([0.0, -1.0, 0.0]))


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())


def cast(P):
    W, tris = P["W"], P["tris"]
    bvh = BVHTree.FromPolygons(W.tolist(), tris, all_triangles=True)
    T_ = np.array(tris)
    fn = np.cross(W[T_[:, 1]] - W[T_[:, 0]], W[T_[:, 2]] - W[T_[:, 0]])
    vn = np.zeros_like(W)
    for k in range(3):
        np.add.at(vn, T_[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    cen = W.mean(0)
    if (vn * (W - cen)).sum() < 0:      # outward
        vn = -vn
    h = w = CELL * K
    cov = np.zeros((CELL, CELL))
    nrm = np.zeros((CELL, CELL, 3))
    dep = np.full((CELL, CELL), 99.0)
    knd = np.zeros((CELL, CELL))
    hgt = np.zeros((CELL, CELL))
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    rc = bvh.ray_cast
    for py in range(y0, y1):
        for px in range(x0, x1):
            n_hit, ns, ds, ks, zs = 0, np.zeros(3), 0.0, 0.0, 0.0
            for sj in range(K):
                t = (AY - (py + (sj + 0.5) / K)) / S_PX
                oy, oz = UPV[1] * t + VIEW[1] * 30.0, UPV[2] * t + VIEW[2] * 30.0
                for si in range(K):
                    ox = ((px + (si + 0.5) / K) - AX) / S_PX
                    hit = rc((ox, oy, oz), _DIR)
                    if hit[0] is None:
                        continue
                    tri = T_[hit[2]]
                    p0, p1, p2 = W[tri[0]], W[tri[1]], W[tri[2]]
                    v0, v1, v2 = p1 - p0, p2 - p0, np.array(hit[0]) - p0
                    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
                    den = max(d00 * d11 - d01 * d01, 1e-18)
                    b1, b2 = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
                    n_ = vn[tri[0]] * (1 - b1 - b2) + vn[tri[1]] * b1 + vn[tri[2]] * b2
                    ns += n_
                    ds += hit[3]
                    ks += P["kind"][hit[2]]
                    zs += hit[0][2]
                    n_hit += 1
            if n_hit:
                cov[py, px] = n_hit / (K * K)
                nrm[py, px] = ns / max(np.linalg.norm(ns), 1e-9)
                dep[py, px] = ds / n_hit
                knd[py, px] = ks / n_hit
                hgt[py, px] = zs / n_hit
    return dict(cov=cov, nrm=nrm, dep=dep, knd=knd, hgt=hgt)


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


A_CUT = 0.5
CORE_RX, CORE_RY, CORE_IN = V_.get("core_size", (0.46, 0.30, 0.40))      # the core: half width (radii), half height (of the dome), its middle
T_SHADE, T_LIT, T_LIGHT = float(arg("--tshade", 0.02)), float(arg("--tlit", 0.60)), float(arg("--tlight", 0.90))


def shade(B, P, prev=None):
    """Buffers of one frame -> index image (-1 = transparent)."""
    D = P["D"]
    cov = B["cov"]
    solid = cov >= A_CUT if prev is None else np.where(prev["solid"], cov >= A_CUT - 0.08, cov >= A_CUT + 0.08)
    for _ in range(2):       # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    v = B["nrm"] @ KEY
    flatness = min(max((D.get("sz", 1.0) - 0.12) / 0.5, 0.0), 1.0)      # a puddle has no shaded side
    lo_t = np.array([-9.0, T_SHADE * flatness - (1 - flatness), T_LIT + 0.20 * (1 - flatness), T_LIGHT + 0.2 * (1 - flatness)])
    tone = (v > lo_t[1]).astype(np.int64) + (v > lo_t[2]) + (v > lo_t[3])      # 0 shade, 1 body, 2 lit, 3 light
    if prev is not None and flatness > 0.9:      # a pixel keeps its tone while it is near the step
        pt = prev["tone"]
        hi_t = np.array([lo_t[1], lo_t[2], lo_t[3], 9.0])
        keep = prev["solid"] & solid & (v > lo_t[pt] - 0.06) & (v < hi_t[pt] + 0.06)
        tone = np.where(keep, pt, tone)
    if V_.get("gloss") and flatness > 0.5:       # the cap of light belongs to the dome: the foot's lobes are lit at most
        tone = np.where((B["hgt"] < 0.16 * H_DOME) & (tone == 3), 2, tone)
    if V_.get("gloss"):      # on a big body a tone's edge frays into single pixels: one that stands alone takes its neighbours' tone
        for _ in range(2):
            cands = np.stack([np.where(shifted(solid, dy, dx, False), shifted(tone, dy, dx, -1), -1) for dy, dx in N4])
            lone = solid & ((cands == tone[None]).sum(0) == 0)
            maj = np.stack([(cands == t_).sum(0) for t_ in range(4)]).argmax(0)
            tone = np.where(lone, maj, tone)
        for (ay, ax), (by, bx) in (((0, 1), (0, -1)), ((1, 0), (-1, 0))):      # nor is a tone a line one pixel wide
            ta = np.where(shifted(solid, ay, ax, False), shifted(tone, ay, ax, -1), -1)
            tb = np.where(shifted(solid, by, bx, False), shifted(tone, by, bx, -2), -2)
            tone = np.where(solid & (ta == tb) & (ta != tone), ta, tone)
    drop = B["knd"] > 0.5
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    cols = np.array([C_SHADE, C_BODY, C_LIT, C_LIGHT])
    img[solid] = cols[tone[solid]]
    body = solid & ~drop
    # ---- the core: darker, seen through the gel (not where the light sits)
    if V_["core"] and body.any():
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        if flatness > 0.25:
            # a darker mass low in the middle of it. The gel in front of it still takes the light: the core darkens what
            # is drawn over it by one tone, its middle by two, and the cap of light is left alone
            cx, cy = project(P["core"])
            rx, ry = CORE_RX * S_PX * D.get("sw", 1.0), CORE_RY * H_DOME * S_PX * D.get("sz", 1.0) * math.cos(ELEV)
            d2 = ((xx + 0.5 - cx) / max(rx, 0.5)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.5)) ** 2
            th_ = np.arctan2((yy + 0.5 - cy) / max(ry, 0.5), (xx + 0.5 - cx) / max(rx, 0.5))
            d2 = d2 / (1.0 + 0.06 * np.sin(2 * th_ + 0.6) + 0.04 * np.sin(3 * th_ + 0.9)) ** 2       # not a perfect oval
            ramp = np.array([C_CORE2, C_CORE, C_SHADE, C_BODY, C_LIT])       # tone + 2 is the surface's own colour
            outer, inner = body & (d2 < 1.0) & (tone < 3), body & (d2 < CORE_IN) & (tone < 3)
            img[outer] = ramp[tone[outer] + 1]
            img[inner] = ramp[tone[inner]]
        else:
            # the puddle: what is left of the core is a darker stain in the middle of it
            ys_, xs_ = np.nonzero(body)
            cx, cy = xs_.mean() + 0.5, ys_.mean() + 0.5
            rx, ry = 0.24 * np.ptp(xs_), 0.24 * np.ptp(ys_)
            d2 = ((xx + 0.5 - cx) / max(rx, 0.5)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.5)) ** 2
            th_ = np.arctan2((yy + 0.5 - cy) / max(ry, 0.5), (xx + 0.5 - cx) / max(rx, 0.5))
            d2 = d2 / (1.0 + 0.06 * np.sin(2 * th_ + 0.6) + 0.04 * np.sin(3 * th_ + 0.9)) ** 2
            img[body & (d2 < 1.0)] = C_SHADE
    # ---- the light through the far side: one pixel inside the outline, low on the right
    edge = body & ~(shifted(solid, 0, -1, False) & shifted(solid, -1, 0, False) & shifted(solid, -1, -1, False))
    img[edge & (B["nrm"] @ BOUNCE > 0.50) & (tone == 0)] = C_BODY
    # ---- the foot: where it meets the ground it is in its own shade, on the side away from the light
    low = body & (B["hgt"] < 0.10 * H_DOME) & (v < 0.30) & (flatness > 0.5)
    if V_.get("gloss"):      # a wide foot: the shade is a clean band along its rim, not a scatter of single pixels
        for _ in range(2):
            near = (low | ~solid).astype(int)
            cnt = sum(shifted(near, dy, dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
            low = body & (cnt >= 5) & (B["hgt"] < 0.16 * H_DOME)
    img[low & ~edge] = C_DEEP
    # ---- the gloss: a hard little window of light where the dome looks at the light, and a dot under it
    if body.any():
        sp = np.where(body, B["nrm"] @ GLOSS_DIR, -9.0)
        if V_.get("gloss") and flatness > 0.5:       # a spread foot can look at the light too: the window stays on the dome
            sp = np.where(B["hgt"] > 0.30 * H_DOME * D.get("sz", 1.0), sp, -9.0)
        gy, gx = np.unravel_index(int(np.argmax(sp + 0.002 * (np.arange(CELL)[None, :] * -1.0))), sp.shape)
        if prev is not None and prev.get("gloss") and abs(prev["gloss"][0] - gy) + abs(prev["gloss"][1] - gx) <= 1 \
                and body[prev["gloss"][0], prev["gloss"][1]] and sp[prev["gloss"][0], prev["gloss"][1]] > sp[gy, gx] - 0.012:
            gy, gx = prev["gloss"]       # it does not hop a pixel for nothing
        big_ = flatness > 0.5
        if flatness < 0.3:       # a puddle: its shine is a short dash on the side of the light, and a dot
            ys_, xs_ = np.nonzero(body)
            gy, gx = int(round(ys_.mean() - 0.18 * np.ptp(ys_))), int(round(xs_.mean() - 0.22 * np.ptp(xs_)))
        for dy, dx in (V_.get("gloss", ((0, 0), (0, 1), (1, 0), (1, 1), (3, 2))) if big_ else V_.get("gloss_flat", ((0, 0), (0, 1), (0, 2), (1, 5)))):
            y_, x_ = gy + dy, gx + dx
            if 0 <= y_ < CELL and 0 <= x_ < CELL and body[y_, x_] and (shifted(solid, 1, 0, False) & shifted(solid, 0, 1, False))[y_, x_]:
                img[y_, x_] = C_GLOSS
        gloss = (gy, gx)
    else:
        gloss = None
    # ---- a bubble rising through it (idle only): one light pixel
    if D.get("bub") is not None and V_["bubbles"] and not V_.get("bubble_at"):
        for k in range(V_["bubbles"]):
            t = (D["bub"] + k / V_["bubbles"]) % 1.0
            if 0.12 < t < 0.88:
                pb = np.array([(0.42 - 0.62 * k) * R0, 0.0, (0.12 + 0.50 * t) * H_DOME]) + P["back"]
                bx, by = (int(math.floor(c_)) for c_ in project(pb))
                if 0 <= by < CELL and 0 <= bx < CELL and body[by, bx] and img[by, bx] in (C_BODY, C_SHADE, C_DEEP, C_LIT):
                    img[by, bx] = C_LIGHT if img[by, bx] != C_SHADE else C_LIT
    if D.get("bub") is not None and V_.get("bubble_at"):
        # more of them, in their own columns and of two sizes; each is born small, rises, and is small again before it is gone
        darks, mids = (C_SHADE, C_DEEP, C_CORE, C_CORE2), (C_BODY, C_LIT)
        for side, size, phase in V_["bubble_at"]:
            t = (D["bub"] + phase) % 1.0
            if not 0.10 < t < 0.90:
                continue
            pb = np.array([side * 0.8 * R0, 0.0, (0.10 + 0.55 * t) * H_DOME]) + P["back"]
            bx, by = (int(math.floor(c_)) for c_ in project(pb))
            n_ = size if 0.22 < t < 0.78 else 1
            for dy in range(n_):
                for dx in range(n_):
                    y_, x_ = by + dy, bx + dx
                    if 0 <= y_ < CELL and 0 <= x_ < CELL and body[y_, x_]:
                        if img[y_, x_] in darks:      # (quiet inside the core: two bright dots in the dark would be eyes)
                            img[y_, x_] = C_LIT if (n_ > 1 and dy == 0 and dx == 0) else C_BODY
                        elif img[y_, x_] in mids:
                            img[y_, x_] = C_GLOSS if (n_ > 1 and dy == 0 and dx == 0) else C_LIGHT
    # ---- the drops of the burst: a lit pixel on each
    dl = drop & solid & (v > 0.55)
    img[dl] = C_LIGHT
    # ---- the eyes: on the front of the dome; only those the camera can see
    ew, eh = V_["eye"]
    if V_.get("eye_shape") and D["eyes"]:
        # a drawn eye: one shape, mirrored so that its inner corner is towards the middle of the face. Which eyes the
        # camera sees, and which way each is mirrored, is decided once a view (on its first frame, the still) and held
        hold = EYE_HOLD.setdefault(P["view"], [])
        fx_ = project(P["face"])[0]
        colour = dict(e=C_EYE, p=C_PUPIL, s=C_EYE if C_SHINE is None else C_SHINE, k=C_OUT)
        inside_ = body & shifted(body, 0, 1, False) & shifted(body, 0, -1, False) & shifted(body, 1, 0, False) & shifted(body, -1, 0, False)

        def eye_px(rows_, ex, ey, inner, shift):
            sh_, sw_ = len(rows_), len(rows_[0])
            xi, yi = int(math.floor(ex - (sw_ - 1) / 2.0)) + shift, int(math.floor(ey - (sh_ - 1) / 2.0))
            return [(yi + dy, xi + dx, rows_[dy][dx if inner > 0 else sw_ - 1 - dx]) for dy in range(sh_) for dx in range(sw_)
                    if rows_[dy][dx if inner > 0 else sw_ - 1 - dx] != "."]

        for n_, (e_, en_) in enumerate(zip(P["eyes"], P["eye_n"])):
            ex, ey = project(e_)
            if len(hold) <= n_:
                # (shown, the side of its inner corner, drawn narrow, pixels it is moved in from the edge). Shown and
                # narrow are read off the model, not off the pixels, so that a view and its mirror view always agree: an
                # eye that looks well to the side is seen edge-on, so it is the narrow shape. It is then moved in from the
                # edge of the body until all of it, and a pixel round it, is on the body in the still.
                shown, inner = float(en_ @ VIEW) >= 0.10, 1 if fx_ >= ex else -1
                lat = abs(float(en_[0]))
                far_ = 1 if lat > 0.60 else 0
                rows_ = V_["eye_shape"] if not far_ else V_.get("eye_far", V_["eye_shape"])
                on_ = lambda sh__: sum(1 for y_, x_, _c in eye_px(rows_, ex, ey, inner, sh__) if 0 <= y_ < CELL and 0 <= x_ < CELL and inside_[y_, x_])
                need_ = len(eye_px(rows_, ex, ey, inner, 0))
                in_ = -1 if ex > AX else 1                    # towards the middle of the body
                shift = next((in_ * s_ for s_ in range(0, 7) if on_(in_ * s_) == need_), 0) if far_ else 0
                fits = on_(shift) == need_
                hold.append((shown, inner, far_, shift))
                print(f"[blob] view {P['view']:>3} eye {n_}: " + ("hidden" if not shown else
                      f"{'narrow' if far_ else 'full'}, moved in {abs(shift)} px (side {lat:.2f}){'' if fits else '  NOT ALL ON THE BODY'}"))
            shown, inner, far_, shift = hold[n_]
            if not shown:
                continue
            key_ = ("eye_shape" if D["eyes"] == 2 else "eye_shut") if not far_ else ("eye_far" if D["eyes"] == 2 else "eye_far_shut")
            for y_, x_, ch in eye_px(V_.get(key_, V_["eye_shape"]), ex, ey, inner, shift):
                if 0 <= y_ < CELL and 0 <= x_ < CELL and body[y_, x_]:
                    img[y_, x_] = colour[ch]
    for e_, en_ in (zip(P["eyes"], P["eye_n"]) if D["eyes"] and not V_.get("eye_shape") else []):
        ex, ey = project(e_)
        xi, yi = int(math.floor(ex - (ew - 1) / 2.0)), int(math.floor(ey - (eh - 1) / 2.0))
        if not (0 <= yi < CELL - eh and 0 <= xi < CELL - ew):
            continue
        if float(en_ @ VIEW) < 0.10:         # it looks away from the camera (decided on the model, so that left and right views agree)
            continue
        rows = range(eh) if D["eyes"] == 2 else range(eh - 1, eh)      # shut: its lowest row only
        for dy in rows:
            for dx in range(ew):
                if body[yi + dy, xi + dx]:
                    img[yi + dy, xi + dx] = C_EYE
        if C_SHINE is not None and D["eyes"] == 2 and ew >= 2 and eh >= 2:
            img[yi, xi] = C_SHINE
    # ---- the outline over everything
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, dict(solid=solid, tone=tone, gloss=gloss)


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
AY = BOT_ROW - 0.1         # the ground row: pose() puts the nearest point of every frame on it

cells = {}
for dname, deg in DIRS:
    still = None
    for anim in ANIMS:
        loop = anim in ("idle", "walk")
        bufs = {}
        for f in range(FRAMES):
            P = pose(anim, f, deg)
            bufs[f] = (cast(P), P)
        state = None
        for _pass in range(2 if loop else 1):
            for f in range(FRAMES):
                if f == FRAMES - 1 and anim == "death":
                    pass                                         # the last two frames are one picture: it lies still
                elif anim in ("attack", "death") and f == 0 and still is not None:
                    img, state = still                           # the very picture the idle shows
                elif anim == "attack" and f == FRAMES - 1 and still is not None:
                    img, state = still
                else:
                    # (a frame leans on the one before it so that edges do not crawl; in the big moves of a drawn-eyed
                    # variant's attack and death the frame before is another shape, and what it left behind were streaks)
                    img, state = shade(bufs[f][0], bufs[f][1], state if (loop or not V_.get("eye_shape")) else None)
                if anim == "idle" and f == 0:
                    still = (img, state)
                cells[(dname, anim, f)] = img
    print(f"[blob] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[blob] colours used: {len(used)} (limit 32): {' '.join(used)}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        ys, xs = np.nonzero(cells[(dname, "idle", 0)] >= 0)
        print(f"[blob] {dname:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px")
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > BOT_ROW:
        print(f"[blob] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim in ANIMS:
    for dname, _ in DIRS:
        bot = [int(np.nonzero(cells[(dname, anim, f)] >= 0)[0].max()) for f in range(FRAMES)]
        top = [int(np.nonzero(cells[(dname, anim, f)] >= 0)[0].min()) for f in range(FRAMES)]
        cx = [float(np.nonzero(cells[(dname, anim, f)] >= 0)[1].mean()) for f in range(FRAMES)]
        if dname in ("se", "s", "e", "n"):
            print(f"[blob] {dname:>2} {anim:6s} top rows {top}  bottom rows {bot}  mean col {' '.join(f'{c:.1f}' for c in cx)}")
for dname, _ in DIRS:
    if all((dname, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[blob] {dname:>2} pixels differing: attack 0 vs still {df((dname, 'attack', 0), (dname, 'idle', 0))}, attack 7 vs still "
              f"{df((dname, 'attack', 7), (dname, 'idle', 0))}, death 0 vs still {df((dname, 'death', 0), (dname, 'idle', 0))}, "
              f"death 6 vs 7 {df((dname, 'death', 6), (dname, 'death', 7))}, idle 7 vs 0 {df((dname, 'idle', 7), (dname, 'idle', 0))}, "
              f"walk 7 vs 0 {df((dname, 'walk', 7), (dname, 'walk', 0))}")

# -------------------------------------------------------------------- output --
for dname, _ in DIRS:
    if "idle" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))

CROP = lambda c: c[40:78, 20:60]          # the part of the cell a blob can be in (this variant is small)
if V_["width"] > 36 or V_["height"] > 34:
    CROP = lambda c: c[2:78, 2:78]
for a in ANIMS:            # one sheet an animation: a row a direction, all eight frames, 4x (the ground row marked)
    rows_ = []
    for dname in [d for d in COMPASS if (d, a, 0) in cells]:
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("se", "s", "n", "w") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(CROP(c))
        rows_.append(np.concatenate(fr, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 4))
        small = np.concatenate([np.concatenate([CROP(flat(to_rgba(cells[(d, a, f)]), BG_SAND)) for f in range(FRAMES)], 1)
                                for d in COMPASS if (d, a, 0) in cells], 0)
        save_rgba(os.path.join(VIEWS, f"sheet_{a}_1x.png"), small)

have = lambda d: (d, "idle", 0) in cells
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
KCROP = lambda c: c[16:78, 10:74]
if V_.get("beside"):       # a monster with an old pixel sprite: those fill the cell, so compare.png shows all of it
    KCROP = lambda c: c[2:78, 2:78]
if have("se") and have("ne"):      # current | new, se and ne: there is no current pixel sprite, so that side is empty
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    cur = {}
    for d in ("se", "ne"):
        p_ = os.path.join(PIX, f"{UNIT}_{d}.png")
        cur[d] = load_rgba(p_) if os.path.exists(p_) else empty
    save_rgba(os.path.join(OUT, "compare.png"),
              sheet([cur["se"], to_rgba(cells[("se", "idle", 0)]), cur["ne"], to_rgba(cells[("ne", "idle", 0)])], KCROP, 4, (BG_SAND, BG_DARK)))
if all(have(d) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), sheet([to_rgba(cells[(d, "idle", 0)]) for d in COMPASS], CROP, 6, (BG_DARK, BG_SAND)))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], CROP, 6, (BG_DARK, BG_SAND)))
if have("se") and V_.get("beside"):
    # a monster's lineup: the roster's se stills from the game, then every blob (the Slime Knight's from the game, this
    # one from this run, the others from their own out folders if they are there), one scale, 3x, on the dark floor
    row, names = [], []
    for u in V_["beside"]:
        p_ = os.path.join(PIX, "blender", f"{u}_se.png")
        if os.path.exists(p_):
            row.append(load_rgba(p_)); names.append(u)
    for u in VARIANTS:
        if u == VARIANT:
            row.append(to_rgba(cells[("se", "idle", 0)])); names.append(u)
            continue
        own, game = os.path.join(HERE, "out", u, f"{u}_se.png"), os.path.join(PIX, "blender", f"{u}_se.png")
        p_ = game if (os.path.exists(game) and not VARIANTS[u].get("beside")) else own
        if os.path.exists(p_):
            row.append(load_rgba(p_)); names.append(u)
    save_rgba(os.path.join(OUT, "lineup.png"), sheet(row, lambda c: c[14:76, 10:70], 3, (BG_DARK,)))
    print(f"[blob] lineup.png (3x, se stills, left to right): {', '.join(names)}")
elif have("se"):             # beside the Slime Knight it comes out of: 4x, and 1x under it
    row = ([load_rgba(KNIGHT_SE)] if os.path.exists(KNIGHT_SE) else []) + [to_rgba(cells[("se", "idle", 0)])]
    if have("s"):
        row.append(to_rgba(cells[("s", "idle", 0)]))
    big_ = sheet(row, lambda c: c[14:78, 12:76], 4, (BG_SAND, BG_DARK))
    small_ = sheet(row, lambda c: c[14:78, 12:76], 1, (BG_SAND, BG_DARK))
    pad_ = np.zeros((small_.shape[0], big_.shape[1], 4), np.uint8)
    pad_[..., :3], pad_[..., 3] = hex_rgb("202024"), 255
    pad_[:, :small_.shape[1]] = small_
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate([big_, pad_], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print("[blob]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[blob] gif failed:", ex)
print(f"[blob] done in {time.time() - T0:.0f}s -> {OUT}")
