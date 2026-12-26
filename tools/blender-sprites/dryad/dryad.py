"""Dryad (unit id `dryad`) -- the Overgrowth's healer, built and posed in Blender, ray-cast to hard pixels.
Started from the approved Druid (druid.py): its camera, key light, ray caster, tone steps, outline and export live on
in grove.py beside this file; the body is new and nothing of the Druid is left.

  blender -b --factory-startup -P tools/blender-sprites/dryad/dryad.py -- [--quick | --dirs se,ne | --anims attack
                                                                            | --enter-only | --out <dir>]

A slender tree spirit at human height: leaf-green skin of smooth bark, a mane of pale mint leaves, calm glowing eyes in
dark hollows, a gown of silver bark plates under a girdle of hanging moss, thin legs that end in root feet. In the
RIGHT hand, in all eight facings, a glowing white-mint blossom, held up at shoulder height; long twig fingers cradle it.

One pose in body space, eight cameras. NUDGE: in w and nw the blossom is on the far side, straight behind the head; the
arm swings 14 or 15 degrees there (forward in w, outward in nw) so that it is not hidden by it.

  idle         breath (a pixel), the mane and the moss a frame late, the blossom's halo swells and sinks once a loop
  walk         root feet step under the gown, the blossom rides a frame behind
  attack       (also its healing) the blossom is drawn in to the chest and shuts to a bud (1, 2), then is held up and
               out and flares (3), held (4), let down (5, 6), the still (7)
  walk_attack  the attack from the hips up, its own pixels, over a shorter, quieter step (cast with the ground raised by
               the bob, then moved down whole pixels: the Druid's method)
  death        struck, the knees give, it topples across the picture; the blossom rolls out of the hand and goes dull
  enter        dryad_s_grow.png, 14 frames: time-lapse growth out of the ground

Model axes: X = side (+X is its LEFT), -Y = front, Z = up.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import grove as g
from grove import (np, arg, ARGV, FRAMES, UPV, VIEW, KEY, ease, lerp, px_up, tube, superellipsoid, band, grid, sweep, moved, merge, catmull, hash1,
                   T, R4, rot, ypr, unitv, aim, xform, ik2, limb_m, path_center, axis_center, part, gap, RI, PARTS, PN, ci)

UNIT = "dryad"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
g.configure(80, float(arg("--scale", 46.0)))

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, highlight, line
    "skin":  ("1f4b38", "2f6b4a", "6db489", "cdeccf", "14301f"),      # smooth bark, leaf green, a birch-pale light on it
    "bark":  ("36423a", "68755f", "a9b492", "e0e3c6", "232c25"),      # the gown: weathered silver plates
    "moss":  ("2f4a1c", "557f2c", "93b94c", "bdd673", "22350f"),
    "leaf":  ("3a8a69", "6cc394", "bbf7d0", "eafff0", "235c44"),      # the mane
    "root":  ("2b2c25", "56533f", "8c886a", "bdb794", "1b1c17"),
    "dark":  ("14301f", "14301f", "14301f", "14301f", "14301f"),      # hollows, the shade under the gown
    "bloom": ("6cc394", "bbf7d0", "eafff0", "ffffff", "5fc493"),
    "core":  ("e8ff9a", "e8ff9a", "ffffff", "ffffff", "3f9272"),
    "dull":  ("235c44", "3a8a69", "6cc394", "bbf7d0", "14301f"),      # the blossom gone out
}
# (name, ramp, weight, t0, t1, t2, rim, takes cast shadow, kind)
REGIONS = [
    ("skin", "skin", 1.0, 0.16, 0.66, 0.90, 2, True, ""),
    ("arm", "skin", 1.1, 0.06, 0.52, 0.86, 2, False, ""),
    ("knot", "skin", 1.3, 0.62, 9.0, 9.0, -1, False, ""),
    ("socket", "dark", 1.5, 0, 9, 9, -1, False, "flat"),
    ("inside", "dark", 0.8, 0, 9, 9, -1, False, "flat"),
    ("bark", "bark", 1.0, 0.10, 0.62, 0.88, 2, True, ""),
    ("furrow", "bark", 1.3, 0.72, 9.0, 9.0, -1, False, ""),
    ("moss", "moss", 1.1, 0.14, 0.66, 0.92, 2, False, ""),
    ("leaf", "leaf", 1.0, 0.10, 0.56, 0.90, 2, False, ""),
    ("vein", "leaf", 1.2, 0.34, 0.97, 9.0, -1, False, ""),
    ("face", "skin", 1.2, -0.62, -0.12, 0.80, 2, False, ""),
    ("root", "root", 1.2, 0.05, 0.55, 0.88, 2, False, ""),
    ("bloom", "bloom", 1.6, -0.35, 0.34, 0.93, -1, False, "emit"),
    ("core", "core", 2.6, -9, 0.55, 9, -1, False, "emit"),
    ("dull", "dull", 1.4, 0.05, 0.50, 0.90, -1, False, ""),
]
GROUPS = ["legs", "foot_l", "foot_r", "gown", "plateA", "plateB", "moss", "torso", "neck", "head", "leafA", "leafB", "leafC", "arm_ru", "arm_rf",
          "hand_r", "arm_lu", "arm_lf", "hand_l", "bloom", "bloomB", "bloomC", "sprig"]
g.define("0b1610", RAMPS, REGIONS, GROUPS)
C_SKIN = ci("2f6b4a")
C_EYE, C_EYE2, C_SOCK = ci("eafff0"), ci("7fd3a6"), ci("14301f")
C_H1, C_H2 = ci("5fc493"), ci("2f6b4a")                # the blossom's halo: near ring, far ring
C_W, C_M, C_D = ci("ffffff"), ci("bbf7d0"), ci("3f9272")

gap("leaf*", "leaf*", 0.018, soft=True)
gap("plate*", "plate*", 0.010, soft=True)
gap("gown", "plate*", 9.0)
gap("bloom*", "bloom*", 9.0)
gap("plate*", "moss", 0.004, both=False, soft=True)
gap("torso", "moss", 9.0)
gap("torso", "plate*", 9.0)
gap("torso", "neck", 9.0)
gap("neck", "head", 0.012, both=False)
gap("torso", "head", 0.020, both=False)
gap("head", "leaf*", 0.004, both=False, soft=True)
gap("torso", "leaf*", 0.012, both=False)
gap("neck", "leaf*", 0.010, both=False)
gap("sprig", "leaf*", 0.012, both=False)
gap("torso", "sprig", 0.004, both=False, soft=True)
for s_ in ("r", "l"):
    gap(f"arm_{s_}u", f"arm_{s_}f", 9.0)
    gap(f"arm_{s_}f", f"hand_{s_}", 9.0)
    gap("torso", f"arm_{s_}u", 0.030, both=False)
    gap(f"arm_{s_}u", "torso", 0.030, both=False)
    gap(f"arm_{s_}u", "sprig", 0.004, both=False, soft=True)
    gap("legs", f"foot_{s_}", 9.0)
    gap(f"hand_{s_}", "bloom*", 9.0)

# --------------------------------------------------------------- proportions ---
Z_HIP, Z_WAIST = 0.415, 0.515
NECK = np.array([0.0, 0.000, 0.752])
SHO = np.array([0.112, 0.004, 0.690])       # left (+X); the right is mirrored
HIP = np.array([0.044, 0.004, Z_HIP])
UA, FA = 0.178, 0.172
TH, SH = 0.200, 0.198
ANKLE = np.array([0.0, 0.0, 0.042])
HC = np.array([0.0, -0.014, 0.862])         # the skull's centre

# ---- body
part("torso", tube([(0.390, 0.086, 0.072), (0.450, 0.084, 0.068), (0.515, 0.066, 0.056), (0.580, 0.078, 0.062), (0.640, 0.098, 0.068),
                    (0.688, 0.106, 0.064), (0.722, 0.070, 0.050), (0.738, 0.036, 0.034)], seg=28), "skin", group="torso", caster=True, m="B")
part("neck", tube([(0.712, 0.034, 0.034), (0.790, 0.030, 0.030, 0.0, -0.006)], seg=12, sub=1), "skin", group="neck", m="B")
part("head", tube([(0.744, 0.026, 0.028, 0.0, -0.060), (0.762, 0.052, 0.052, 0.0, -0.044), (0.800, 0.084, 0.082, 0.0, -0.024), (0.850, 0.101, 0.100, 0.0, -0.014),
                   (0.910, 0.098, 0.098, 0.0, -0.006), (0.955, 0.060, 0.064)], seg=24), "face", group="head", caster=True, m="H")
part("sockets", merge(*[superellipsoid(0.070, 0.050, 0.052, 0.7, 0.7, U=12, V=8, c=(sx_ * 0.046, -0.094, 0.862), ) for sx_ in (-1, 1)]), "socket", group="head", m="H",
     center=lambda p: (0.046 if p[0] > 0 else -0.046, -0.094, 0.862))
part("nose", sweep([(0.0, -0.112, 0.872), (0.0, -0.124, 0.834), (0.0, -0.116, 0.820)], lambda t: 0.007 + 0.006 * t, seg=6), "face", group="head", m="H")
EYE_L, EYE_R = np.array([0.044, -0.118, 0.856]), np.array([-0.044, -0.118, 0.856])


# ---- leaves
def leaf_geo(root, d, up, length, width, thick=0.030, droop=0.0, curl=0.0, n=8):
    root, d, up = np.array(root, dtype=float), unitv(d), np.array(up, dtype=float)
    path = [root + d * length * t + np.array([0, 0, -droop * length * t * t]) + unitv(up) * curl * length * t * t for t in np.linspace(0, 1, n)]
    prof = lambda t: (0.30 + 0.70 * math.sin(math.pi * min(1.0, 0.06 + 0.94 * t) ** 0.80)) * (1.0 if t < 0.62 else max(0.03, 1.0 - ((t - 0.62) / 0.38) ** 1.5))
    return sweep(path, lambda t: 0.5 * thick * prof(t) + 0.0015, seg=8, up=tuple(up), flat=width / thick), path


def leaf_attr(geo, n=8):
    """(0 on a leaf's midrib .. 1 at its edge, 0 at its root .. 1 at its tip) per vertex."""
    return [(abs(math.cos(2 * math.pi * (i % 8) / 8)), (i // 8) / (n - 1)) if i < 8 * n else (0.0, float(i > 8 * n)) for i in range(len(geo[0]))]


def az_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])


def skull(az, el):
    return HC + az_dir(az, el) * (0.092, 0.094, 0.090)


LEAVES = []          # (name, matrix)


def mane_leaf(name, az, el, daz, del_, length, width, grp, m, droop=0.0, curl=0.0):
    r, d = skull(az, el), az_dir(daz, del_)
    up = az_dir(az, el) + np.array([0, 0, 0.15])
    geo, path = leaf_geo(r, d, up - d * float(up @ d), length, width, droop=droop, curl=curl)
    part(name, geo, "leaf", group=grp, m=m, center=path_center(path), caster=False, attr=leaf_attr(geo))
    LEAVES.append(name)


# few and big: a crest standing up off the brow, a leaf swept back over each ear, two rows down the back whose tips flick out
for nm_, az_, el_, daz_, del_, ln_, wd_, gr_, m_, dr_, cu_ in (
        ("tip",     6, 62,  174,  50, 0.180, 0.112, "leafA", "H", 0.00, 0.10),
        ("crest_l", 66, 56, 128,  28, 0.190, 0.112, "leafB", "H", 0.05, 0.12),
        ("crest_r", -62, 54, -124, 33, 0.185, 0.112, "leafC", "H", 0.05, 0.12),
        ("side_l", 96, 44, 104,  -4, 0.180, 0.124, "leafC", "H", 0.30, 0.10),
        ("side_r", -96, 44, -104,  0, 0.175, 0.124, "leafB", "H", 0.30, 0.10),
        ("top_b", 178, 56, 176, -14, 0.210, 0.150, "leafB", "H", 0.25, 0.08),
        ("ear_l", 104, 14, 106, -56, 0.225, 0.116, "leafA", "MANE1", -0.10, 0.22),
        ("ear_r", -104, 14, -106, -60, 0.210, 0.116, "leafA", "MANE1", -0.10, 0.22),
        ("up_l", 138, 24, 134, -44, 0.225, 0.140, "leafC", "MANE1", 0.00, 0.12),
        ("up_r", -138, 24, -134, -46, 0.215, 0.140, "leafC", "MANE1", 0.00, 0.12),
        ("low_l", 118, -10, 122, -68, 0.250, 0.128, "leafB", "MANE2", -0.05, 0.16),
        ("low_r", -118, -10, -122, -70, 0.235, 0.128, "leafB", "MANE2", -0.05, 0.16),
        ("low_c", 176, -2, 178, -68, 0.300, 0.150, "leafA", "MANE2", -0.05, 0.14)):
    mane_leaf(nm_, az_, el_, daz_, del_, ln_, wd_, gr_, m_, droop=dr_, curl=cu_)

# ---- the gown: tongues of silver bark lapped round the hips, longer behind, parted in front; moss hangs from the girdle
GZ0 = 0.540


def bell(z):
    v = min(max((GZ0 - z) / 0.46, 0.0), 1.05)
    return 0.072 + 0.106 * v ** 1.05, 0.062 + 0.100 * v ** 1.05


def tongue(a0, hw, z1, out):
    def fn(u, v):
        s_ = 2 * u - 1
        z = GZ0 - (GZ0 - z1) * v * (1.0 - 0.16 * abs(s_) ** 1.6)
        rx, ry = bell(z)
        a = math.radians(a0 + s_ * hw * (0.95 + 0.05 * v) * (1.0 if v < 0.80 else 1.0 - 0.60 * ((v - 0.80) / 0.20) ** 1.6))
        k = out + 0.010 * (1 - s_ * s_)
        return ((rx + k) * math.sin(a), -(ry + k) * math.cos(a), z)
    return grid(fn, 6, 12)


TONGUES = [(52, 31, 0.100, 0.014, "plateA"), (-52, 31, 0.120, 0.014, "plateA"), (18, 20, 0.215, 0.002, "plateB"), (-20, 20, 0.250, 0.002, "plateB"),
           (92, 27, 0.075, 0.003, "plateB"), (-92, 27, 0.085, 0.003, "plateB"), (130, 29, 0.080, 0.014, "plateA"), (-130, 29, 0.065, 0.014, "plateA"),
           (180, 32, 0.060, 0.004, "plateB")]
for i_, (a_, hw_, z_, o_, gr_) in enumerate(TONGUES):
    part(f"tongue{i_}", tongue(a_, hw_, z_, o_), "bark", "inside", group=gr_, center=axis_center, caster=True, m="GOWN")
part("lining", band(lambda u, v: ((bell(GZ0 - 0.33 * v)[0] - 0.012) * math.sin(2 * math.pi * u), -(bell(GZ0 - 0.33 * v)[1] - 0.012) * math.cos(2 * math.pi * u),
                                  GZ0 - 0.33 * v), 32, 6), "inside", "inside", group="gown", center=axis_center, m="GOWN")
# the moss: a thin girdle, and beards of it hanging over the bark, long on the left hip
part("girdle", band(lambda u, v: ((bell(GZ0)[0] + 0.020 + 0.006 * math.sin(math.pi * v)) * math.sin(2 * math.pi * u), -(bell(GZ0)[1] + 0.020 + 0.006 * math.sin(math.pi * v)) * math.cos(2 * math.pi * u),
                                  0.548 - (0.026 + 0.010 * math.sin(10 * math.pi * u)) * v), 40, 3), "moss", "inside", group="moss", center=axis_center, m="GOWN")
for k_, (a_, ln_, wd_) in enumerate(((44, 0.250, 0.050), (70, 0.180, 0.046), (-40, 0.120, 0.042), (-82, 0.190, 0.046), (124, 0.230, 0.048), (168, 0.130, 0.044),
                                     (-140, 0.200, 0.048))):
    ra_ = math.radians(a_)
    pts_ = []
    for t_ in np.linspace(0, 1, 7):
        z_ = 0.540 - ln_ * t_
        rx_, ry_ = bell(z_)
        pts_.append((( rx_ + 0.027) * math.sin(ra_), -(ry_ + 0.027) * math.cos(ra_), z_))
    pr_ = lambda t: (0.62 + 0.38 * math.sin(math.pi * min(1.0, t * 1.15)) - 0.75 * max(0.0, t - 0.55) / 0.45)
    part(f"beard{k_}", sweep(pts_, lambda t, w=wd_: 0.010 * max(pr_(t), 0.10), seg=8, up=(math.sin(ra_), -math.cos(ra_), 0.0), flat=wd_ / 0.020), "moss", group="moss",
         center=path_center(pts_), m="GOWN")
# moss grown over the LEFT shoulder, hanging before and behind it
_sp = []
for d_, up_, ln_ in (((0.3, -0.7, -0.9), (0.3, -1, 0.4), 0.135), ((0.75, -0.25, -0.9), (1, -0.2, 0.4), 0.115), ((0.5, 0.7, -0.9), (0.4, 1, 0.4), 0.130),
                     ((-0.25, -0.75, -0.75), (0, -1, 0.6), 0.110)):
    _sp.append(leaf_geo(SHO + (0.004, 0.0, 0.034), d_, up_, ln_, 0.052, thick=0.030, droop=0.15)[0])
part("sprig", merge(*_sp, superellipsoid(0.100, 0.096, 0.050, c=tuple(SHO + (0.0, 0.0, 0.026)))), "moss", group="sprig", m="B")

# ---- arms: thin boughs with a knot at the elbow; long twig fingers
_ua = tube([(0.022, 0.024, 0.024), (0.0, 0.036, 0.036), (-0.050, 0.032, 0.032), (-0.120, 0.026, 0.026), (-UA, 0.030, 0.030)], seg=12)
_fa = tube([(0.012, 0.026, 0.026), (-0.010, 0.032, 0.032), (-0.060, 0.026, 0.026), (-0.130, 0.022, 0.022), (-FA, 0.022, 0.022)], seg=12)


def twigs(specs):
    out = [superellipsoid(0.050, 0.044, 0.056, 0.9, 0.9, U=10, V=6, c=(0.0, 0.0, -0.022))]
    for path in specs:
        out.append(sweep(catmull(path, 3), lambda t: 0.0145 - 0.0045 * t, seg=6, up=(0.3, 1, 0)))
    return merge(*out)


# (hand space: -Z runs on from the wrist, -Y is the palm's side)
_cup = twigs([[(0.012, 0.0, -0.030), (0.052, -0.004, -0.058), (0.064, -0.002, -0.100)], [(-0.012, 0.0, -0.030), (-0.052, -0.004, -0.058), (-0.066, -0.002, -0.096)],
              [(0.0, 0.014, -0.030), (0.004, 0.050, -0.062), (0.004, 0.058, -0.098)], [(0.0, -0.014, -0.030), (0.0, -0.048, -0.056), (0.0, -0.058, -0.084)]])
_loose = twigs([[(0.016, 0.0, -0.034), (0.040, 0.004, -0.070), (0.050, -0.014, -0.116)], [(0.0, 0.0, -0.036), (0.004, 0.006, -0.086), (0.004, -0.010, -0.138)],
                [(-0.016, 0.0, -0.034), (-0.036, 0.004, -0.070), (-0.042, -0.012, -0.120)], [(0.010, -0.014, -0.012), (0.030, -0.046, -0.030), (0.036, -0.060, -0.062)]])
for s_ in ("r", "l"):
    part(f"ua_{s_}", _ua, "arm", group=f"arm_{s_}u", center=axis_center)
    part(f"fa_{s_}", _fa, "arm", group=f"arm_{s_}f", center=axis_center)
part("hand_r", _cup, "arm", group="hand_r", center=None)
part("hand_l", _loose, "arm", group="hand_l", center=None)

# ---- the blossom (origin = its heart, +Z = the way it opens): six blunt petals and a small pale heart
_heart = superellipsoid(0.044, 0.044, 0.040, U=10, V=6, c=(0.0, 0.0, 0.040))
PETALS = []
for k_ in range(9):
    out_ = k_ < 5
    a_ = math.radians(72 * k_ + 18) if out_ else math.radians(90 * (k_ - 5) + 54)
    d_ = np.array([math.cos(a_), math.sin(a_), 0.0])
    g_, p_ = leaf_geo(d_ * 0.014, d_ + (0, 0, 0.55 if out_ else 1.9), (0, 0, 1) if out_ else -d_, 0.122 if out_ else 0.088, 0.066 if out_ else 0.050, thick=0.024,
                      curl=0.10 if out_ else 0.12)
    for nm_, rg_ in ((f"petal{k_}", "bloom"), (f"dull{k_}", "dull")):
        part(nm_, g_, rg_, group="bloom", center=path_center(p_), m="BLOOM")
        PETALS.append(nm_)
part("heart", _heart, "core", group="bloom", m="BLOOM")
LIVE = tuple(n for n in PETALS if n[0] == "p") + ("heart",)
DULL = tuple(n for n in PETALS if n[0] == "d")

# ---- legs and root feet
_th = tube([(0.020, 0.044, 0.046), (-0.060, 0.044, 0.046), (-TH, 0.032, 0.034)], seg=12)
_sh = tube([(0.014, 0.030, 0.032), (-0.040, 0.034, 0.036), (-0.130, 0.027, 0.028), (-SH, 0.030, 0.030)], seg=12)
_toes = [superellipsoid(0.066, 0.076, 0.056, U=10, V=6, c=(0.0, 0.0, 0.038))]
for ax_, ln_ in ((-34, 0.112), (4, 0.130), (42, 0.108), (150, 0.080), (-140, 0.075)):
    d_ = az_dir(ax_, 0)
    _toes.append(sweep([tuple(np.array([0, 0, 0.044]) + d_ * 0.018), tuple(np.array([0, 0, 0.034]) + d_ * 0.055), tuple(np.array([0, 0, 0.018]) + d_ * 0.090),
                        tuple(np.array([0, 0, 0.010]) + d_ * ln_)], lambda t: 0.022 - 0.011 * t, seg=6))
for s_ in ("r", "l"):
    part(f"th_{s_}", _th, "arm", group="legs", center=axis_center)
    part(f"sh_{s_}", _sh, "root", group="legs", center=axis_center)
    part(f"foot_{s_}", merge(*_toes), "root", group=f"foot_{s_}", center=lambda p: (p[0] * 0.9, p[1] * 0.9, 0.018))

# ---- the entrance's own parts: a stem of any height and thickness (its points are set per frame), four leaves on it, and
# the bud its head is shut in. Hidden in every other clip, like the thighs (they are under the gown and must not poke through).
ST_N, ST_SEG = 26, 14
_st = sweep([(0.0, 0.0, i / (ST_N - 1)) for i in range(ST_N)], 0.05, seg=ST_SEG)
part("stem", _st, "skin", group="torso", center=axis_center)
STEM_LEAF = leaf_geo((0, 0, 0), (0, -1, 0), (0, 0, 1), 0.190, 0.092, curl=-0.10)
for k_ in range(4):
    part(f"stemleaf{k_}", STEM_LEAF[0], "leaf", group=("leafA", "leafB")[k_ % 2], center=path_center(STEM_LEAF[1]), attr=leaf_attr(STEM_LEAF[0]))
# the closed mane: eight long leaves standing shut round the head, their tips ragged
BUDS = []
for k_, (a_, ln_, sp_) in enumerate(((8, 0.250, 0.0), (-66, 0.275, 1.15), (78, 0.235, 1.25), (140, 0.300, 0.75), (-128, 0.350, 0.60), (-176, 0.400, 0.05), (-34, 0.150, 0.0), (46, 0.140, 0.0))):
    o_ = az_dir(a_, 0)
    r_ = 0.080 if k_ < 6 else 0.092
    ws_ = (0.62, 0.98, 1.16, 1.02, 0.72, 0.50, 0.38) if k_ < 6 else (0.60, 1.00, 1.25, 1.45, 1.70, 1.95, 2.20)      # the last two are sepals, bent out
    pts_ = [HC * (1, 1, 0) + o_ * r_ * w_ + (o_ * sp_ * 0.30 * max(0.0, t_ - 0.7)) + (0, 0, 0.765 + ln_ * t_) for t_, w_ in zip((0.0, 0.14, 0.30, 0.50, 0.70, 0.86, 1.0), ws_)]
    geo_ = sweep(pts_, lambda t: 0.013 * float(np.interp(t, (0, 0.15, 0.35, 0.55, 0.80, 1.0), (0.55, 0.95, 1.0, 0.86, 0.42, 0.04))), seg=8, up=tuple(o_), flat=4.6)
    part(f"bud{k_}", geo_, "leaf", group=("leafA", "leafB", "leafC")[k_ % 3], m="H", center=(lambda p, o=o_: (p[0] - o[0] * 0.09, p[1] - o[1] * 0.09, p[2] - 0.02)), attr=leaf_attr(geo_, 7))
    BUDS.append(f"bud{k_}")
BUDS = tuple(BUDS)
STEMS = ("stem",) + tuple(f"stemleaf{k}" for k in range(4))
ALWAYS_HID = ("th_r", "th_l")
g.compile_parts()
MANE = tuple(n for n in LEAVES)
SKIRT = [n for n in PN if PARTS[PN[n]]["m"] == "GOWN"]
STANDS = np.concatenate([np.full(len(p["V"]), p["name"] in ("foot_l", "foot_r")) for p in PARTS])
IS_BLOOM = np.concatenate([np.full(len(p["V"]), p["m"] == "BLOOM") for p in PARTS])


STEM_BARK = [0.0, 540.0]          # how far up the stem the bark has come, and its twist in degrees over the height


def decals(names, rest, reg, attr):
    """Marks painted in rest space, so they sit still on the bark however it moves."""
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    a = np.degrees(np.arctan2(x, -y))
    to = names == "torso"
    # the bodice: bark plates that run up the ribs in points, highest under the arms
    saw = np.abs(((a / 36.0) % 1.0) * 2 - 1)
    top = 0.606 + 0.046 * saw + 0.018 * (1 - np.cos(np.radians(2 * a))) / 2
    reg[to & (z < top)] = RI["bark"]
    reg[to & (z < top) & (np.abs(((a + 18) / 36.0 + 0.5) % 1.0 - 0.5) < 0.085)] = RI["furrow"]
    # the gown's tongues: a furrow or two down each
    tg = np.char.startswith(names.astype(str), "tongue") & (reg == RI["bark"])
    if tg.any():
        h_ = np.abs(np.sin(np.floor(a / 15.0) * 12.9898 + 4.1) * 43758.5) % 1.0
        reg[tg & (np.abs((a / 15.0) % 1.0 - 0.5) < 0.10) & (z < 0.42 - 0.13 * h_) & (z > 0.13 + 0.12 * h_)] = RI["furrow"]
    st = names == "stem"           # the bark runs up the growing stem in a twist
    if st.any() and STEM_BARK[0] > 0:
        edge = STEM_BARK[0] * 1.25 - 0.25 * (((a + 720.0 * z) / 360.0) % 1.0)
        reg[st & (z < edge)] = RI["bark"]
        reg[st & (z < edge - 0.04) & (np.abs((((a + STEM_BARK[1] * z) / 45.0) % 1.0) - 0.5) < 0.13)] = RI["furrow"]
    bd = np.char.startswith(names.astype(str), "bud")
    reg[bd & (attr[:, 0] > 0.78)] = RI["vein"]      # the edges of the shut leaves
    lf = (reg == RI["leaf"]) & ~bd
    reg[lf & (attr[:, 0] < 0.16) & (attr[:, 1] > 0.10) & (attr[:, 1] < 0.72) & (names != "tip")] = RI["vein"]
    return reg


g.DECALS[0] = decals

# -------------------------------------------------------------------- poses ---
RH_R, RH_AZ, RH_Z = 0.375, 68.0, 0.625                 # the right wrist: out, round from the front, up
NUDGE = {270: -14.0, 225: 15.0}
BA = unitv((-0.10, -0.34, 1.0))                          # the way the blossom faces: up, a little out and forward
LH0 = np.array([0.250, -0.060, 0.440])                   # the left wrist (torso space): hanging loose, away from the gown
FEET0 = ((0.060, -0.040, 0.0, 16.0), (-0.066, 0.030, 0.0, -20.0))      # x, y, z, toe-out: weight on the left leg
HEAD_YAW = {0: 0.0, 45: -18.0, 90: -26.0, 135: -8.0, 180: 0.0, 225: 8.0, 270: 26.0, 315: 16.0}
BLOOM_OFF = 0.092
W_BOB = [-1, -1, 0, 0, -1, -1, 0, 0]
W_TOP = 0


def rh_at(az, r=RH_R, z=RH_Z):
    a = math.radians(az)
    return np.array([-r * math.sin(a), -r * math.cos(a), z])


def base_pose(deg):
    return dict(b=(0.010, 0.0, 0.0), p=(0.0, 0.0, -2.0), t=(2.0, 1.0, 3.0), t_up=0.0,          # pelvis / torso yaw, pitch, roll
                h=(0.0, 3.0, -5.0), h_up=0.0,                                                # head: tilted towards the blossom
                rh=rh_at(RH_AZ + NUDGE.get(deg, 0.0)), ba=BA.copy(), bs=1.0, lh=LH0.copy(), lfd=(0.10, 0.02, -1.0), pole_r=(-0.5, 0.35, -0.9),
                pole_l=(0.6, 0.7, 0.1), mane=(0.0, 0.0), lock=(0.0, 0.0), feet=FEET0, sway=(0.0, 0.0), flut=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0),
                glow=0.55, halo2=True, eyes=2, ground=0, fall=0.0, limp=0.0, drop=0.0, dull=False, fx=None, flat=0.0)


WALK_A, WA_A = 0.095, 0.052


def foot_cycle(p, x, toe, amp, lift, y0=0.0):
    p = p % 1.0
    if p <= 0.58:
        return (x, y0 - amp + 2 * amp * p / 0.58, 0.0, toe)
    t = (p - 0.58) / 0.42
    return (x, y0 + amp - 2 * amp * ease(t), lift * math.sin(math.pi * t), toe)


#            0     1                2                3                4                5                6              7
ATT = dict(
    bz=    (0,    -1,              -1,              1,               1,               0,               0,             0),
    tup=   (0,     0,               0,              1,               1,               1,               0,             0),
    t=     (None, (-10, 7, 0),     (-16, 11, 0),   (10, -8, 2),     (9, -7, 2),      (6, -3, 3),      (3, 0, 3),     None),
    h=     (None, (6, 9, -6),      (8, 13, -5),    (-8, -12, -4),   (-8, -10, -4),   (-4, -3, -5),    (0, 2, -5),    None),
    rh=    (None, (-.210, -.200, .610), (-.085, -.190, .590), (-.255, -.280, .815), (-.258, -.276, .805), (-.300, -.240, .735), (-.340, -.165, .665), None),
    ba=    (None, (-0.05, -0.40, 1.0), (0.0, -0.40, 1.0), (-0.15, -0.55, 1.0), (-0.15, -0.53, 1.0), (-0.14, -0.45, 1.0), (-0.12, -0.38, 1.0), None),
    bs=    (1.0,   0.84,            0.62,           1.32,            1.26,            1.12,            1.0,           1.0),
    lh=    (None, (.170, -.170, .490), (.075, -.205, .525), (.285, -.020, .490), (.288, -.012, .482), (.275, -.030, .462), (.260, -.050, .448), None),
    mane=  (None, (0.0, -0.004),   (0.0, -0.010),  (0.0, 0.050),    (0.0, 0.040),    (0.0, 0.018),    (0.0, -0.006), None),
    flare= (0,    -0.03,           -0.05,           0.13,            0.10,            0.05,            0.0,           0),
    glow=  (0.55,  0.62,            0.75,           1.60,            1.35,            1.00,            0.70,          0.55),
)


def channels(anim, f, deg):
    C = base_pose(deg)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        late = [0, 0, 0, 1, 1, 1, 1, 0][f]
        C.update(t_up=up, h_up=late - up, rh=C["rh"] + (0, 0, px_up(late)), lh=LH0 + (0.0, 0.0, 0.4 * px_up(1) * (late - up)),
                 mane=(0.012 * math.sin(ph - 1.4), 0.006 * math.sin(ph - 0.8)), lock=(0.007 * math.sin(ph - 1.0), 0.0),
                 sway=(0.008 * math.sin(ph - 0.9), 0.0), flut=(0.005, ph), halo2=f in (0, 1, 2, 3, 7), glow=0.55)
    elif anim == "walk":
        bob, late = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        C.update(b=(0.014 * math.cos(ph - 0.6), -0.004, px_up(bob)), p=(5.0 * c, 2.0, 2.0 * math.cos(ph - 0.6)), t=(-6.0 * c, 4.0, -1.5 * math.cos(ph - 0.6) + 1.0),
                 h=(1.5 * c, -1.0, -4.0), h_up=late - bob,
                 rh=C["rh"] + (0.0, 0.016 * c, px_up(late)), lh=LH0 + (-0.010, 0.080 * c, px_up(bob) + 0.010 * abs(c)),
                 feet=(foot_cycle(f / FRAMES, 0.050, 10.0, WALK_A, 0.045), foot_cycle(f / FRAMES + 0.5, -0.050, -10.0, WALK_A, 0.045)),
                 sway=(-0.016 * math.sin(ph - 0.6), 0.026 + 0.010 * math.cos(2 * ph - 0.6)), flut=(0.006, 2 * ph),
                 knee=(0.040 * max(0.0, math.cos(ph - 0.2)), 0.040 * max(0.0, -math.cos(ph - 0.2))),
                 mane=(-0.012 * math.sin(ph - 0.8), 0.030 + 0.010 * math.cos(2 * ph - 1.0)), lock=(-0.006 * math.sin(ph - 0.6), 0.010), halo2=True)
    elif anim in ("attack", "walk_attack"):
        if f not in (0, 7):
            A = {k: v[f] for k, v in ATT.items()}
            rh = np.array(A["rh"], dtype=float)
            nd = NUDGE.get(deg, 0.0)
            if nd:       # the same small swing of the arm as in the still, fading as the blossom comes to the chest
                rh = rot("z", -nd * [0, 0.5, 0, 0.6, 0.6, 0.8, 1.0, 1][f]) @ rh
            C.update(b=(0.010, 0.0, px_up(A["bz"])), t=A["t"], t_up=A["tup"], h=A["h"], rh=rh, ba=unitv(A["ba"]), bs=A["bs"], lh=np.array(A["lh"], dtype=float),
                     mane=A["mane"], lock=(0.0, 0.5 * A["mane"][1]), flare=A["flare"], flut=(0.004 + 0.03 * abs(A["flare"]), 2 * ph), glow=A["glow"], halo2=True,
                     lfd=(0.10, 0.02, -1.0) if f not in (1, 2) else (-0.6, -0.5, 0.35), eyes=2 if f not in (1, 2) else 1, fx=f if f in (3, 4, 5, 6) else None)
        if anim == "walk_attack":
            C.update(ground=W_TOP - W_BOB[f],
                     feet=(foot_cycle(f / FRAMES, 0.056, 13.0, WA_A, 0.034), foot_cycle(f / FRAMES + 0.5, -0.058, -15.0, WA_A, 0.034)),
                     sway=(C["sway"][0] - 0.010 * math.sin(ph - 0.6), C["sway"][1] + 0.008 * math.cos(2 * ph - 0.6)),
                     knee=(0.026 * max(0.0, math.cos(ph - 0.2)), 0.026 * max(0.0, -math.cos(ph - 0.2))), flut=(max(C["flut"][0], 0.005), 2 * ph))
    elif anim == "death":
        if f == 7:
            return channels("death", 6, deg)
        if f > 0:
            fall = [0, 0, 0.10, 0.42, 0.84, 1.03, 1.0][f]
            C.update(fall=fall, b=(0.010, [0, 0.025, 0.02, 0, 0, 0, 0][f], px_up([0, 0, -4, -3, 0, 0, 0][f])),
                     t=((2, -9, 5), (4, 8, 7), (4, 10, 4), (0, 6, 0), (0, 2, 0), (0, 3, 0))[f - 1], h=((0, -12, -8), (0, 14, -10), (0, 18, -6), (0, 6, 0), (0, -4, 4), (0, 0, 6))[f - 1],
                     limp=[0, 0.15, 0.6, 1, 1, 1, 1][f], drop=[0, 0.0, 0.12, 0.45, 0.80, 1.0, 1.0][f], dull=f >= 4, bs=[1, 1.0, 0.85, 0.75, 0.70, 0.70, 0.70][f],
                     mane=((0.0, -0.02), (0.0, 0.03), (0.0, 0.05), (0.0, 0.03), (0.0, 0.0), (0.0, 0.0))[f - 1], flare=[0, 0.05, 0.04, 0.0, -0.10, -0.16, -0.16][f],
                     glow=[0.55, 0.5, 0.35, 0.2, 0, 0, 0][f], halo2=False, eyes=[2, 2, 1, 1, 0, 0, 0][f],
                     feet=(FEET0[0], (-0.066, 0.030 - 0.04 * ease(fall), 0.045 * ease(fall), -20.0)))
    return C


FALL_SIDE = {0: 1.0, 45: -1.0, 90: -1.0, 135: -1.0, 180: -1.0, 225: 1.0, 270: 1.0, 315: 1.0}       # the picture side the head comes to lie on
CORPSE_BACK = 4.0


def pose(anim, f, deg):
    return build(channels(anim, f, deg), deg)


def build(C, deg):
    ROOT = R4(rot("z", deg))
    Ri = ROOT[:3, :3].T
    gz = px_up(C["ground"])
    M = {}
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(*C["p"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(*C["t"])) @ T((0, 0, -Z_WAIST))
    hy, hp, hr = C["h"]
    H = B @ T(NECK + (0, 0, px_up(C["h_up"]))) @ R4(ypr(hy + HEAD_YAW[deg] * (1 - min(C["fall"], 1.0)), hp - C["t"][1] * 0.7, hr)) @ T(-NECK)
    M.update(P=Pm, B=B, H=H)
    for nm, lag in (("MANE1", C["lock"]), ("MANE2", C["mane"])):      # whole clumps of leaves swing about the crown; nothing boils
        M[nm] = H @ T(HC) @ R4(np.diag(C.get("mane_s", (1.0, 1.0, 1.0)))) @ R4(rot("y", math.degrees(-lag[0] / 0.25)) @ rot("x", math.degrees(lag[1] / 0.25))) @ T(-HC)
    if "mane_s" in C:
        M["H_L"] = H @ T(HC) @ R4(np.diag(C["mane_s"])) @ T(-HC)
    # ---- arms
    rh, ba = np.array(C["rh"], dtype=float), unitv(C["ba"])
    lh = xform(B, C["lh"])
    lfd = B[:3, :3] @ unitv(C["lfd"])
    if C["limp"] > 0:
        rh = lerp(rh, xform(B, (-0.235, -0.090, 0.500)), C["limp"])
        lh = lerp(lh, xform(B, (0.215, -0.120, 0.575)), C["limp"])
    # ---- falling: the whole body goes over about its feet and lies ACROSS the picture
    fall, Fa, lie = C["fall"], np.eye(4), 0.0
    if fall:
        dv = Ri @ np.array([FALL_SIDE[deg], 0.0, 0.0])
        lie = ease(min(fall, 1.0))
        ang = math.radians(90.0 * lie + (4.0 if fall > 1 else 0.0))
        k = np.cross([0.0, 0.0, 1.0], dv)
        Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Fa = T(dv * 0.06) @ R4(np.eye(3) + math.sin(ang) * Kx + (1 - math.cos(ang)) * (Kx @ Kx)) @ T(-dv * 0.06)
        Fi = np.linalg.inv(Fa)      # limp hands lie on the ground beside it, not in the air
        for nm_ in ("rh", "lh"):
            q = xform(Fa, rh if nm_ == "rh" else lh)
            q[2] = lerp(q[2], 0.035, ease(max(0.0, (fall - 0.4) / 0.6)))
            q = xform(Fi, q)
            if nm_ == "rh":
                rh = q
            else:
                lh = q
    for s_, sg, tgt, pole in (("r", -1.0, rh, C["pole_r"]), ("l", 1.0, lh, C["pole_l"])):
        S = xform(B, SHO * (sg, 1, 1))
        El, Wr = ik2(S, tgt, UA, FA, pole)
        M[f"ua_{s_}"], M[f"fa_{s_}"] = limb_m(S, El), limb_m(El, Wr)
        fd = unitv(Wr - El)
        if s_ == "r":
            ax = unitv(lerp(ba, fd, C["limp"]))
            M["hand_r"] = T(Wr) @ R4(aim((0, 0, -1), (0, -1, 0), ax, (0, -1, 0.0)))
            hold = Wr + ax * BLOOM_OFF
        else:
            M["hand_l"] = T(Wr) @ R4(aim((0, 0, -1), (0, -1, 0), unitv(fd * 0.8 + lfd), (0, -1, 0.0)))
    # ---- legs
    for s_, sg, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        Fm = T((ft[0], ft[1], ft[2] + gz)) @ R4(rot("z", ft[3]))
        hip = xform(Pm, HIP * (sg, 1, 1))
        Kn, An = ik2(hip, xform(Fm, ANKLE), TH, SH, (sg * 0.15, -1.0, 0.1))
        M[f"th_{s_}"], M[f"sh_{s_}"], M[f"foot_{s_}"] = limb_m(hip, Kn), limb_m(Kn, An), Fm
    # ---- the blossom
    bM = T(hold) @ R4(aim((0, 0, 1), (0, -1, 0), unitv(lerp(ba, (0, 0, 1), 0.0)), (0, -1, 0))) @ np.diag([C["bs"], C["bs"], C["bs"] ** 0.6, 1.0])
    M["BLOOM"] = bM
    M.update({n: np.eye(4) for n in STEMS})
    W = np.zeros((g.NV_ALL, 3))
    for p in PARTS:
        V = p["V"]
        if p["m"] == "GOWN":
            V = V.copy()
            a = np.arctan2(V[:, 0], -V[:, 1])
            low = np.clip((GZ0 - V[:, 2]) / 0.44, 0, 1) ** 1.35
            amp, fp = C["flut"]
            V[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * a + fp))
            V[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * a + fp + 0.8))
            V[:, :2] *= (1 + low * C["flare"])[:, None]
            for kn, a0 in ((C["knee"][0], 0.45), (C["knee"][1], -0.45)):
                da = (a - a0 + math.pi) % (2 * math.pi) - math.pi
                V[:, 1] -= kn * np.exp(-(da / 0.5) ** 2) * low
            Vr = xform(Pm, V)
        else:
            Vr = xform(M["H_L" if "mane_s" in C and p["m"] == "H" and p["name"] in MANE else p["m"]], V)
        if fall and p["m"] != "BLOOM":
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2] * (1 - (0.16 if p["m"] == "GOWN" else 0.06) * lie), 0.006)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    if fall:
        ay = g.AY
        t = ease(min(fall / 0.6, 1.0))
        body = ~IS_BLOOM
        ov = (g.BOT_ROW - 0.05 - ay) / g.S_PX + W[body] @ UPV
        lo = float(ov.min()) - CORPSE_BACK * lie / g.S_PX
        sh = np.array([-0.5 * float(W[body, 0].min() + W[body, 0].max()) * t, -(lo if lo < 0 else lo * t) / math.sin(g.ELEV), 0.0])
        W[body] += sh
        # the blossom rolls out of the hand and lies before the body
        sd = FALL_SIDE[deg]
        c0 = xform(ROOT @ Fa, hold) + sh
        y1 = -2.0 * (g.BOT_ROW - 0.05 - ay) / g.S_PX + 0.075
        c1 = np.array([sd * 0.10, y1, 0.030])
        td = C["drop"]
        ctr = lerp(c0, c1, ease(td)) + (0, 0, 0.10 * math.sin(math.pi * td) * (1 - td))
        Rb = R4(ROOT[:3, :3]) @ R4(aim((0, 0, 1), (0, -1, 0), unitv(lerp(ba, Ri @ np.array([sd * 0.5, -0.75, 0.55]), ease(td))), (0, -1, 0.2)))
        for nm in LIVE + DULL:
            p = PARTS[PN[nm]]
            W[p["off"]:p["off"] + len(p["V"])] = xform(T(ctr) @ Rb @ np.diag([C["bs"]] * 3 + [1.0]), p["V"])
        ov = (g.BOT_ROW - 0.05 - ay) / g.S_PX + W @ UPV
        W[:, 2] -= np.minimum(ov, 0.0) / math.cos(g.ELEV)
    else:
        ctr = xform(ROOT, hold)
    HB = ROOT @ Fa @ H
    stem = C.get("stem")
    STEM_BARK[:] = (0.0, 540.0) if stem is None else (stem["bark"], stem.get("twist", 540.0))
    if stem is not None:
        set_stem(W, stem)
    eyes = [xform(HB, EYE_R), xform(HB, EYE_L)]
    if fall:
        eyes = [e_ + sh for e_ in eyes]
    hide = ALWAYS_HID + (LIVE if C["dull"] else DULL)
    if stem is None:
        hide = hide + STEMS
    else:
        hide = tuple(n for n in PN if n not in STEMS[:1 + len(stem["leaves"])] + tuple(stem.get("show", ())))
    if C.get("bud"):
        hide = hide + MANE + ("sockets",)
    elif stem is None:
        hide = hide + BUDS
    if C.get("nobloom"):
        hide = hide + LIVE
    return dict(W=W, C=C, deg=deg, stand=STANDS, hide=hide, eyes=eyes, face=float((HB[:3, :3] @ np.array([0, -1.0, 0])) @ VIEW), bloom=ctr, lie=lie,
                lights=[(ctr + ROOT[:3, :3] @ (ba * 0.03), C["glow"], 0.24)] if C["glow"] > 0 else [], halo=(C_H1, C_H2 if C["halo2"] else None, C_H2),
                head=xform(HB, HC) + (sh if fall else 0.0))


# --------------------------------------------------------- eyes, light, leaves ---
# the eyes are decided once per view (from the still): how many show and how wide each is drawn: (its right, its left)
EYES = {0: ((-1, 0), (0, 1)), 45: ((-1, 0), (0,)), 90: ((-1, 0), None), 270: (None, (0, 1)), 315: ((0,), (0, 1))}


def stamps(img, solid, reg, B, P):
    spec = EYES.get(P["deg"])
    if spec is None or P["face"] < -0.35:
        return
    lv = P["C"]["eyes"]
    if lv <= 0:              # shut: the hollows close, a lid's dark line is left
        img[solid & (reg == RI["socket"])] = C_SKIN
    pts = [g.project(e) for e in P["eyes"]]
    iy = int(math.floor(0.5 * (pts[0][1] + pts[1][1])))
    for k, cols in enumerate(spec):
        if cols is None:
            continue
        ix = int(math.floor(pts[k][0]))
        for d in cols:
            x, y = ix + d, iy
            if 0 < x < g.CELL - 1 and 0 < y < g.CELL - 1 and solid[y, x] and B["grp"][y, x] in HEADG:
                img[y, x] = (C_SOCK, C_EYE2, C_EYE)[lv]


HEADG = (g.GROUPS.index("head"), g.GROUPS.index("leafA"), g.GROUPS.index("leafB"), g.GROUPS.index("leafC"))
RAYS = [(0, -1), (0.72, -0.72), (1, 0), (0.72, 0.72), (0, 1), (-0.72, 0.72), (-1, 0), (-0.72, -0.72)]


def fx(img, solid, ringm, B, P):
    k = P["C"]["fx"]
    if k is None:
        return
    free = ~solid

    def put(x, y, col, front=False):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 3 <= x < g.CELL - 3 and 3 <= y <= g.BOT_ROW and (front or (free[y, x] and not (ringm[y, x] and B is None))):
            img[y, x] = col

    def leaflet(x, y, flip):
        q = 1 if flip else -1
        for dx, dy, c_ in ((0, 0, C_M), (1, 0, C_M), (1, -1, C_W), (2, -1, C_M), (2, 0, C_H1), (3, -1, C_H1)):
            put(x + q * dx, y + dy, c_)

    if isinstance(k, tuple) and k[0] == "grow":      # leaves thrown off as the mane bursts open
        hx, hy = g.project(P["head"])
        for i, (vx, vy) in enumerate(((-13, -9), (12, -11), (17, 0), (-18, 1), (3, -16))):
            t = (0.80, 1.12, 1.30)[k[1] - 2]
            leaflet(hx + vx * t, hy + vy * t + (0, 1, 6)[k[1] - 2], vx > 0)
        return
    bx, by = g.project(P["bloom"])
    cx, cy = math.floor(bx) + 0.5, math.floor(by) + 0.5
    if k == 3:                    # the flare: eight rays round the open blossom
        for i, (ux, uy) in enumerate(RAYS):
            for r in range(6, 13 if i % 2 == 0 else 11):
                put(cx + ux * r, cy + uy * r, C_W if r < 8 else C_M if r < 10 else C_H1)
    elif k in (4, 5):             # its light goes out as a ring of small sparks, close in, that rise and fade
        rad, rise = (10.5, 10.5)[k - 4], (0, 3)[k - 4]
        for i, (ux, uy) in enumerate(RAYS):
            if k == 5 and i % 2 == 0:
                continue
            x, y = cx + ux * rad, cy + uy * rad - rise
            put(x, y, (C_W, C_M)[k - 4])
            put(x - math.copysign(1.0, ux) * (abs(ux) > 0.5), y - math.copysign(1.0, uy) * (abs(ux) <= 0.5), (C_M, C_H1)[k - 4])


# ---------------------------------------------------------------- the entrance ---
def set_stem(W, st):
    """The growing stem: st = height, radius(t), bend (sideways reach of its tip, and how far it hangs over), y0, leaves [(t, azimuth, scale, lift)]."""
    p = PARTS[PN["stem"]]
    ts = np.linspace(0, 1, ST_N)
    bx, hang = st["bend"]
    cl = np.stack([bx * ts ** 2.2 + 0.012 * np.sin(ts * 7.0) * st["h"], np.full(ST_N, st["y0"]), st["h"] * (ts - hang * ts ** 4)], 1)
    tan = np.gradient(cl, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    side = np.cross(tan, np.array([0.0, 1.0, 0.0]))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    nrm = np.cross(side, tan)
    V = np.zeros((len(p["V"]), 3))
    for i, t in enumerate(ts):
        for j in range(ST_SEG):
            a = 2 * math.pi * j / ST_SEG
            V[i * ST_SEG + j] = cl[i] + st["r"](t) * (side[i] * math.cos(a) + nrm[i] * math.sin(a))
    V[ST_N * ST_SEG], V[ST_N * ST_SEG + 1] = cl[0], cl[-1]
    W[p["off"]:p["off"] + len(V)] = V
    for k, (t, az, sc, lift) in enumerate(st["leaves"]):
        q = PARTS[PN[f"stemleaf{k}"]]
        c = np.array([np.interp(t, ts, cl[:, i]) for i in range(3)])
        M = T(c) @ R4(rot("z", az) @ rot("x", -lift)) @ np.diag([sc, sc, sc, 1.0])
        W[q["off"]:q["off"] + len(q["V"])] = xform(M, q["V"])


def cone(r0, r1=0.004, p=1.0):
    return lambda t: r1 + (r0 - r1) * (1 - t) ** p


def enter_pose(f):
    if f == 13:
        return None                      # the still itself
    y = -0.115
    if f <= 5:
        stem = [
            dict(h=0.085, r=cone(0.030, p=0.7), bend=(0.0, 0.0), y0=y, bark=0.0, leaves=[]),
            dict(h=0.235, r=cone(0.026, p=0.6), bend=(-0.02, 0.0), y0=y, bark=0.0, leaves=[(0.62, 78, 0.48, 50), (0.80, -82, 0.40, 58)]),
            dict(h=0.820, r=cone(0.027, p=0.5), bend=(0.05, 0.0), y0=y, bark=0.0, leaves=[(0.62, 80, 0.85, 40), (0.80, -75, 0.80, 45)]),
            dict(h=1.540, r=cone(0.032, p=0.45), bend=(-0.34, 0.11), y0=y, bark=0.10, leaves=[(0.40, 85, 0.85, 20), (0.60, -80, 0.95, 15), (0.80, 70, 0.80, 0), (0.97, -100, 0.75, -40)]),
            dict(h=1.200, r=lambda t: 0.012 + 0.066 * (1 - t) ** 0.55 + 0.030 * max(0.0, 0.12 - t) / 0.12, bend=(0.10, 0.02), y0=y * 0.6, bark=0.66,
                 leaves=[(0.70, 80, 0.70, 30), (0.86, -80, 0.75, 45), (0.97, 60, 0.60, 60)]),
            dict(h=0.860, r=lambda t: float(np.interp(t, (0, 0.08, 0.30, 0.60, 0.85, 1.0), (0.175, 0.140, 0.106, 0.080, 0.066, 0.050))), bend=(-0.006, 0.0),
                 y0=0.0, bark=0.86, twist=110.0, leaves=[(0.66, 80, 1.05, 35), (0.46, -76, 1.15, 28)], show=BUDS + ("foot_l", "foot_r", "beard0", "beard1", "beard3", "beard6")),
        ][f]
        C = base_pose(0)
        C.update(stem=stem, glow=0.0, eyes=0, flare=-0.10, b=(0.0, 0.0, px_up(-1)))
        P = build(C, 0)
        P["face"] = -1.0
        return P
    k = f - 6
    C = base_pose(0)
    C.update(
        b=(0.010, 0.0, px_up((-1, 0, 1, 1, 0, 0, 0)[k])), t_up=(0, 1, 1, 1, 0, 0, 0)[k],
        t=((0, 4, 0), (-3, 0, 1), (4, -5, 3), (6, -12, 6), (2, 2, 3), (2, 1, 3), (0, -2, 3))[k], h=((0, 8, 0), (0, 4, 0), (0, -8, -2), (0, -14, 2), (0, 7, -5), (0, 3, -5), (-6, 4, -7))[k],
        rh=np.array(((0.050, -0.120, 0.560), (-0.250, -0.130, 0.800), (-0.300, -0.060, 0.860), (-0.345, -0.030, 0.740), (-0.345, -0.130, 0.600), tuple(rh_at(RH_AZ)), tuple(rh_at(RH_AZ) + (0, 0, px_up(1))))[k]),
        lh=np.array(((-0.050, -0.128, 0.500), (0.240, -0.110, 0.780), (0.300, -0.040, 0.820), (0.330, 0.010, 0.600), (0.270, -0.040, 0.430), tuple(LH0), tuple(LH0))[k]),
        ba=unitv(((0.5, 0, 0.5), (-0.4, -0.2, 1), (-0.5, -0.1, 1), (-0.5, -0.1, 0.9), (-0.2, -0.3, 1), tuple(BA), tuple(BA))[k]),
        lfd=((-0.5, 0, 0.3), (0.5, -0.1, 0.9), (0.6, 0, 0.8), (0.8, 0, -0.1), (0.2, 0, -1), (0.10, 0.02, -1.0), (0.10, 0.02, -1.0))[k],
        flare=(-0.22, -0.16, -0.05, 0.10, 0.04, 0.0, 0.0)[k], sway=((0, 0), (0, 0), (0.006, 0), (-0.016, -0.02), (0.008, 0.01), (0, 0), (0, 0))[k],
        mane=((0, 0), (0, 0), (0, 0.10), (0, 0.13), (0, -0.02), (0, 0), (0, 0))[k], lock=((0, 0), (0, 0), (0, 0.06), (0, 0.08), (0, -0.01), (0, 0), (0, 0))[k],
        bs=(1, 1, 1, 1, 1, 0.42, 1.22)[k], glow=(0, 0, 0, 0, 0, 0.30, 1.0)[k], halo2=k == 6, eyes=(0, 0, 0, 0, 0, 2, 2)[k], nobloom=k < 5, bud=k < 2, fx=("grow", k) if k in (2, 3) else None)
    if k == 2:
        C["mane_s"] = (0.92, 0.92, 1.10)
    elif k == 3:
        C["mane_s"] = (1.22, 1.15, 1.06)
    P = build(C, 0)
    P["glow_off"] = k < 6
    if k < 2:
        P["face"] = -1.0
    return P



if __name__ == "__main__":
    g.render(UNIT, OUT, pose, stamps, fx, ["idle", "walk", "attack", "death", "walk_attack"], w_ground=lambda f: W_TOP - W_BOB[f],
             enter=(14, enter_pose, (6, 8)), enter_name="dryad_s_grow.png")
