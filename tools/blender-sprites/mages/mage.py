"""The mage family -- ONE Blender-built, Blender-animated body for five units, drawn as hard
pixel art in the language of the game's pixel roster (public/sprites/pixel).

  blender -b --factory-startup -P tools/blender-sprites/mages/mage.py -- --element plain

  --element plain | fire | ice | arcane | electric      (default plain)
      -> mages/out/<unit id>/   (mage, fire_mage, ice_mage, arcane_mage, electric_mage)

The pipeline is the necromancer's (tools/blender-sprites/necromancer): the model is built and
posed in Blender, ray-cast through the sprite's own pixel grid (Blender's BVH, K x K rays a
pixel) into region / normal / depth buffers, and the picture is DECIDED per pixel -- which
material, which of its three tones, outline, overlap line, rim -- straight in palette colours.

HOW THE FILE IS SPLIT
  1. THE PER-ELEMENT BLOCK (just below): everything that may differ from one mage to the next --
     palette, hat details, robe trim and sigil, staff head, ambient effect, cast effect, death
     flavour. One table entry and a few hook functions per element.
  2. THE SHARED MAGE (everything after "END OF THE PER-ELEMENT BLOCK"): body, proportions, rig,
     poses, animation timing, ray caster, shading, output. Do not edit it for one element; if a
     hook is missing, add the hook for all five.
See FAMILY-NOTES.md.

Output (same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72
(anchor (40, 72)), no ground shadow; <unit>_<dir>.png, <unit>_<dir>_{idle,walk,attack,death,walk_attack}.png
(8 frames), <unit>_corpse_<dir>.png; ALL EIGHT dirs are rendered for real (no mirrors). walk_attack is THE
WALKING CAST: the game draws it in place of the attack while he casts ON THE MOVE, at the same frame index
(see "THE WALKING CAST" below). Plus walk_attack_compare.png (attack above walk_attack: s, se, e, n, w),
compare.png, ns_views.png, eight.png (the eight stills in compass order), lineup.png, preview.gif, all.gif, walk_attack.gif
and review sheets in _views/; and for the family mages/out/family.png and family_left.png.

Options (after `--`):
  --element <name>   which mage                 --dirs se,ne     only these directions
  --anims idle,walk  only these clips           --quick          stills only
  --ss 4             rays per pixel, each way   --no-gif         skip the gifs
  --family           only rebuild mages/out/family.png and family_left.png from the five rendered folders
  --blend            also save the posed model  --out <dir>      another output folder
  --relock           accept a change to the SHARED part of this file (see SHARED.lock below, and FAMILY-NOTES.md)
(--dirs, --anims and --quick skip the roster-palette report and the gifs.)

Model axes: X = side, -Y = front, Z = up; the staff is in the RIGHT hand (-X) in every view -- the three
left-facing views (nw, w, sw) included: they are true views of the one body, never mirror images.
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


ELEMENT = arg("--element", "plain")


# ##########################################################################################
# ##                                                                                      ##
# ##                           T H E   P E R - E L E M E N T   B L O C K                  ##
# ##                                                                                      ##
# ##  One entry in ELEMENTS per mage. An element agent edits ITS OWN entry and ITS OWN    ##
# ##  hook functions (named <hook>_<element>) and nothing else in this file.              ##
# ##  Everything an entry does not mention is inherited from PLAIN through derive().      ##
# ##                                                                                      ##
# ##########################################################################################
#
# THE KEYS OF AN ENTRY
#   unit       the game's unit id: file prefix and output folder
#   outline    the 1 px outline: the darkest shade of the unit's own hue (never black)
#   ramps      name -> (shadow, base, light, rim/highlight). Four equal colours = a flat tone.
#              robe    the outer robe and the sleeves         under   the inner robe (front panel)
#              hem     the worn band at the robe's hem        mantle  the shoulder cape and collar
#              hat     crown and brim                         hatin   the brim's underside
#              patch   the stitched patch on the crown        band    the hat band
#              trim    mantle edge, cuffs, panel edges        sash    the cloth sash round the waist
#              rune    the marks on the sash                  hair    what shows under the hat, behind
#              skin    the hands                              wood    the staff
#              metal   buckle, clasp, ferrule, case caps      leather strap, pouch, scroll case
#              paper   the scroll's end                       boot    the boots
#              orb     the staff's light: (rim, body, lit, core)   orb_dead   the same, gone dark
#              void    the face in shadow                     inside  the inside of cloth
#   fx         the five effect colours, dim to bright: dim2, dim, outer, mid, core
#   eyes       (top row, bottom row) of each 2 x 2 eye; (hot top, hot bottom) on the cast
#   new_colours  colours that are NOT in the roster's master palette, on purpose (reported)
#   hat        spine  = the crown's centre line: (x, y, z, radius) from the brim's centre up to the
#                       tip (x = his left, y = behind him). The bend is real 3D: it points the same
#                       way in every view. Keep the radius >= 0.02 or the tip is lost.
#              tail_from = the share of the spine after which the crown counts as "the tail" and gets
#                       an overlap line where it hangs in front of the hat
#              brim_r, tilt (front up), droop, notches [(degrees round from the front, width, depth)]
#              band (z0, z1 above the brim), patch (t0, t1, angle0, angle1) or None
#              ornament = (template rows, {char: ramp name or colour}) stamped on the band, or None
#   robe       hem [(degrees, width, depth)] notches; hem_band (0..1: where the worn band starts);
#              panel (half-width of the open front in radians, 0 = none); runes [radians round]
#              clasp = (template rows, {char: colour}) at the throat
#   staff      head = a function -> dict(parts=[(name, geometry, region)], orb=(x, y, z), orb_r=r,
#              top=z) in staff space (origin = the grip, +Z up the shaft; the shaft ends at z = 0.335)
#   regions    extra shading regions: (name, ramp, vote weight, t0, t1, rim?) -- see REGIONS
#   extra_parts  a function -> [(name, geometry, region, follow)], follow in "torso" | "head" | "staff"
#   decals     a function (names, rest, attr, reg, angle) -> reg: paint marks in rest space
#   stamps     [(anchor function P -> world point, template rows, {char: colour}, depth tolerance)]
#   channels   a function (C, anim, f, view_deg) -> C: change the pose channels of a frame
#   ambient    a function (fx, P, C): the idle / walk effect, every frame
#   cast       a function (fx, P, C): the attack's effect (C["burst"] is 1 on the hit frame, 3)
#   death      a function (fx, P, C): the death's effect
#   orb_dark   the death frame from which the staff's light is out
#
# In the hooks: fx is an FX canvas (see class FX: px, disc, ring, star, bolt, flame, sparkle; tones
# FX.DIM2 < FX.DIM < FX.OUTER < FX.MID < FX.CORE; front=True draws over the figure), P is the posed
# frame (P["orb"], P["tip"], P["lh"], P["rh"], P["chest"] are world points -- fx.at(point) gives the
# pixel) and C its channels (C["anim"], C["f"] 0..7, C["ph"] the loop's phase, C["burst"],
# C["burst_r"], C["sparks"], C["pulse"], C["orb"]; C["calm"] is True on every frame that shows the
# resting pose -- idle, walk, and the first and last frame of the attack -- so the ambient effect
# must look at C["calm"], not at C["anim"], or the attack will pop).


def derive(base, over):
    """A copy of `base` with `over` laid on top, dictionaries merged key by key."""
    out = dict(base)
    for k, v in over.items():
        out[k] = derive(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


# ============================================================ element: plain (unit "mage") ====
def head_plain():
    """Three wooden claws cradling a glass orb."""
    oz, r = 0.455, 0.090
    claws = []
    for k in range(3):
        a = math.radians(30 + 120 * k)
        c, s = math.cos(a), math.sin(a)
        path = [(0.0, 0.0, 0.320), (0.040 * c, 0.040 * s, 0.350), (0.088 * c, 0.088 * s, 0.395),
                (0.106 * c, 0.106 * s, 0.455), (0.094 * c, 0.094 * s, 0.510), (0.064 * c, 0.064 * s, 0.552)]
        claws.append(sweep_ref(catmull(path, 3), lambda t: 0.024 * (1.0 - 0.55 * t), seg=6, ref=(-s, c, 0.0)))
    ferrule = tube([(0.292, 0.030, 0.030), (0.312, 0.046, 0.046), (0.334, 0.034, 0.034)], seg=10, sub=1)
    orb = superellipsoid(2 * r, 2 * r, 2 * r, U=16, V=10, c=(0.0, 0.0, oz))
    return dict(parts=[("claws", merge(*claws), "wood"), ("ferrule", ferrule, "metal"), ("orb", orb, "orb")],
                orb=(0.0, 0.0, oz), orb_r=r, top=0.56)


def ambient_plain(fx, P, C):
    """Two motes drift up past the orb, one after the other; the loop is 8 frames."""
    if not C["calm"] or C["orb"] <= 0:
        return
    ox, oy = fx.at(P["orb"])
    for k, (sx, sy, side) in enumerate(((5, 3, 1), (-5, 5, -1))):
        age = (C["f"] + 4 * k) % 8
        if age > 6:
            continue
        x = ox + sx + side * (0, 0, 1, 1, 1, 0, 0)[age]
        y = oy + sy - age - (1 if age > 3 else 0)
        fx.px(x, y, FX.MID if age < 4 else FX.OUTER if age < 6 else FX.DIM)
        if age in (1, 2):
            fx.px(x, y + 1, FX.DIM)


def cast_plain(fx, P, C):
    """The orb flares into a four-pointed star, which breaks into sparkles."""
    ox, oy = fx.at(P["orb"])
    if C["burst"] > 0:
        fx.halo = 2
        fx.star(ox, oy, C["burst_r"], 4, 0.30, 0.0, tones=(FX.MID, FX.MID, FX.CORE))
        fx.star(ox, oy, C["burst_r"] * 0.62, 4, 0.45, math.pi / 4, tones=(FX.MID, FX.MID, FX.CORE), front=True)
    if C["sparks"] > 0:
        late = C["sparks"] > 1.5
        n = 4 if late else 6
        for k in range(n):
            a = (0.79 if late else 0.5) + k * 2 * math.pi / n
            x = ox + int(round(C["burst_r"] * math.cos(a)))
            y = oy - int(round(C["burst_r"] * 0.9 * math.sin(a))) - (2 if late else 0)
            fx.sparkle(x, y, 0 if late else 1, front=True)


def death_plain(fx, P, C):
    """The light leaves the orb: one last curl of motes."""
    i = C["f"]
    if i in (3, 4, 5):
        ox, oy = fx.at(P["orb"])
        for k, (dx, dy) in enumerate(((0, -3), (2, -5), (-1, -7))):
            if k <= i - 3 or i == 3:
                fx.px(ox + dx, oy + dy - 2 * (i - 3), FX.MID if i == 3 else FX.OUTER if i == 4 else FX.DIM)


PLAIN = dict(
    unit="mage",
    outline="161b23",
    ramps=dict(
        robe=("5e7088", "8d97a6", "b4bdc9", "dde3ec"),
        under=("364356", "545e6d", "667080", "8d97a6"),
        hem=("364356", "5e7088", "667080", "8d97a6"),
        mantle=("364356", "5e7088", "8d97a6", "b4bdc9"),
        hat=("262f36", "4a4f5c", "667080", "98909f"),
        hatin=("17141f", "17141f", "17141f", "17141f"),
        patch=("262f36", "364356", "545e6d", "667080"),
        band=("38195d", "4f2d79", "704698", "8158ab"),
        trim=("4f2d79", "704698", "8158ab", "8158ab"),
        sash=("38195d", "4f2d79", "704698", "704698"),
        rune=("c4b5fd", "c4b5fd", "c4b5fd", "c4b5fd"),
        hair=("667080", "98909f", "bdc6c7", "bdc6c7"),
        skin=("8a5a42", "b8825e", "e0b48c", "e0b48c"),
        wood=("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
        metal=("7d5a36", "b08d3a", "e3c06f", "e3c06f"),
        leather=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        paper=("a89e7f", "ded4b4", "ded4b4", "ded4b4"),
        boot=("17141f", "3a2718", "5b3f26", "5b3f26"),
        orb=("704698", "8158ab", "c4b5fd", "dde3ec"),
        orb_dead=("262f36", "4a4f5c", "667080", "667080"),
        void=("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
        inside=("17141f", "17141f", "17141f", "17141f"),
    ),
    fx=dict(dim2="38195d", dim="4f2d79", outer="8158ab", mid="c4b5fd", core="dde3ec"),
    eyes=(("dde3ec", "c4b5fd"), ("dde3ec", "dde3ec")),
    new_colours={"c4b5fd"},                      # the unit's accent in src/data/units.ts
    hat=dict(
        spine=[(0.000, 0.000, -0.025, 0.160), (0.000, 0.002, 0.048, 0.138), (0.002, 0.004, 0.104, 0.112),
               (0.008, 0.008, 0.156, 0.085), (0.022, 0.014, 0.200, 0.060), (0.050, 0.024, 0.232, 0.041),
               (0.092, 0.036, 0.242, 0.029), (0.128, 0.046, 0.222, 0.021)],
        tail_from=0.62,                          # the share of the spine after which the crown is "the tail" (it gets its own line)
        brim_r=0.256, tilt=0.056, droop=0.040, notches=[(118, 13, 0.050), (-72, 9, 0.028)],
        band=(0.014, 0.052), patch=None,
        ornament=(["MM", "mm"], {"M": ("metal", 2), "m": ("metal", 1)}),
    ),
    robe=dict(
        hem=[(-64, 8, 0.045), (-24, 6, 0.030), (30, 7, 0.040), (78, 8, 0.050), (128, 9, 0.045), (172, 7, 0.035),
             (-140, 8, 0.050), (-104, 6, 0.030)],
        hem_band=0.86, panel=0.27, panel_trim=0.0,
        runes=[-0.62, 0.0, 0.62, math.pi - 0.62, math.pi, math.pi + 0.62],
        clasp=(["MG", "mM"], {"M": ("metal", 2), "m": ("metal", 1), "G": ("fx", "mid")}),
    ),
    staff=dict(head=head_plain),
    regions=[],
    extra_parts=None,
    decals=None,
    stamps=[],
    channels=None,
    ambient=ambient_plain,
    cast=cast_plain,
    death=death_plain,
    orb_dark=3,
)


# ============================================================ element: fire (unit "fire_mage") ==
# A pyromancer who has stood too close for too long: the hem is burnt to points that still glow, the
# hat's tip is a spent match that will not quite go out, soot on the sash, and on the staff an iron
# fire basket of live coals.
# The five fx tones are used like this: DIM2 = SMOKE (grey), DIM = the fire's deepest red, OUTER / MID /
# CORE = the flame. (channels_fire keeps the shared second pulse ring off: it is drawn in DIM2.)
def head_fire():
    """An iron fire basket: a socket, a wide bowl whose wall is cut into bars (decals_fire paints the fire
    showing between them), and a heap of live coals. The flame itself is drawn by the effects."""
    socket = tube([(0.288, 0.030, 0.030), (0.308, 0.050, 0.050), (0.330, 0.036, 0.036)], seg=10, sub=1)
    bowl = tube([(0.326, 0.036, 0.036), (0.346, 0.068, 0.068), (0.386, 0.102, 0.102), (0.430, 0.114, 0.114),
                 (0.448, 0.106, 0.106)], seg=20, sub=2)
    coal = superellipsoid(0.184, 0.184, 0.090, U=12, V=8, c=(0.0, 0.0, 0.448))
    return dict(parts=[("socket", socket, "metal"), ("bowl", bowl, "metal"), ("orb", coal, "orb")],
                orb=(0.0, 0.0, 0.462), orb_r=0.07, top=0.50)


def _fire_px(fx, x, y, ch, front=False):
    """s d o m c = the fx tones, dim to bright: smoke, deep red, orange, light orange, pale heart."""
    fx.px(x, y, {"s": 1, "d": 2, "o": 3, "m": 4, "c": 5}[ch], front)


def _fire_tpl(fx, cx, by, rows, lean=0.0, flip=False, front=False, sit=0):
    """A hard-pixel template standing on row `by`, its middle column on cx. lean = how many pixels the
    tenth row up is blown sideways; flip mirrors it; the lowest `sit` rows are drawn in front of the figure
    as well (the flame sits ON the coals, not behind them)."""
    h, w = len(rows), len(rows[0])
    for j, row in enumerate(rows):
        up = h - 1 - j
        sh = int(round(lean * (up / 10.0) ** 1.5))
        for i, ch in enumerate(row):
            if ch != ".":
                _fire_px(fx, cx + ((w - 1 - i) if flip else i) - w // 2 + sh, by - up, ch, front or up < sit)


# the living flame: four pictures, then the same four mirrored -- a lick climbs, breaks off, and the next
# one climbs on the other side. The lower body hardly changes, so it does not flicker.
_FIRE_CALM = (
    ["....o....",
     "...oo....",
     "...omo...",
     "..oomo...",
     "..ommo...",
     "..omcmo..",
     ".oomcmo..",
     ".omccmmo.",
     ".omcccmo.",
     ".omcccmo.",
     "..omcmo.."],
    ["...d.....",
     ".........",
     "....o....",
     "...omo...",
     "...ommo..",
     "..omcmo..",
     "..omcmmo.",
     ".omcccmo.",
     ".omcccmo.",
     ".omcccmo.",
     "..omcmo.."],
    [".....o...",
     "....ooo..",
     "...ommo..",
     "..omcmmo.",
     ".oomcmo..",
     ".omcccmo.",
     ".omcccmo.",
     ".omcccmo.",
     "..omcmo.."],
    [".....o...",
     "....oo...",
     "....omo..",
     "...ommo..",
     "..omcmo..",
     "..omcmoo.",
     ".omccmmo.",
     ".omcccmo.",
     ".omcccmo.",
     "..omcmo.."],
)
_FIRE_SWELL = [".....o.....",          # the cast, frame 2: the fire balls up on the coals
               "....oo..o..",
               "...oomooo..",
               "..oommmmoo.",
               ".oommccmmo.",
               ".ommcccccmo",
               ".ommcccccmo",
               ".oommcccmmo",
               "..oommmmmo.",
               "...ooooo..."]
_FIRE_BURST = [".......d.........",    # the cast, frame 3: a ball of fire, its flames torn upward
               ".......o....d....",
               "...d..oo....o....",
               "...o..oo...oo....",
               "...oo.omo..oo....",
               "....oooomo.omo...",
               "....oommmooomo...",
               "...oommmmmmmmoo..",
               "..oommmcccmmmmo..",
               "..ommmcccccmmmoo.",
               ".oommcccccccmmmo.",
               ".oommcccccccmmmo.",
               ".oommmcccccmmmmo.",
               ".ooommmcccmmmmoo.",
               "..oommmmmmmmmmo..",
               "..ooommmmmmmmoo..",
               "...ooommmmmooo...",
               "....ooooooooo....",
               "......ooooo......"]
_FIRE_GATHER = ["...o.o...",           # the cast, frame 1: the flame crouches
                "..oomoo..",
                ".oomcmoo.",
                ".omcccmo.",
                ".omcccmo.",
                "..omcmo.."]
_FIRE_BIG = ["....d....",              # the cast, frame 4, and the death's first blow: a tall flame
             "....o....",
             "...oo....",
             "...oo....",
             "...omo...",
             "..oomo...",
             "..ommo...",
             "..omcmo..",
             ".oomcmo..",
             ".omcccmo.",
             ".omcccmoo",
             ".omcccmo.",
             ".omcccmo.",
             "..omcmo.."]
_FIRE_GUTTER = ["..d......",           # the death: it gutters ...
                "...o.d...",
                "..oo.oo..",
                "..omoom..",
                "..ommmo..",
                "...omo..."]
_FIRE_NUB = ["....d....",              # ... down to a nub
             "...do....",
             "...oo....",
             "...om...."]
_FIRE_SMOKE = (              # one grey tone, so: thin wavering trails, never a blob
    [".s.",              # 0: the first smoke, off the last nub of flame
     ".ss",
     "..s",
     ".s."],
    ["...s...",          # 1: as it goes out
     ".......",
     "..s....",
     "..ss...",
     "...ss..",
     "....ss.",
     "....ss.",
     "...sss.",
     "..sss..",
     "..ss...",
     "...ss.."],
    ["....s..",          # 2: the last of it off the dead coals, thinning
     ".......",
     "...s...",
     "..s....",
     "..ss...",
     "...s...",
     ".......",
     "....s..",
     "....ss.",
     "...ss..",
     "..ss...",
     "..s....",
     "...s..."],
)
# the stream of embers: (born on frame, from the coals or the hat's tip, where it is at each age, its tone at each age)
_FIRE_EMBERS = (
    (0, "orb", [(1, -14), (1, -16), (2, -17), (2, -19), (3, -20), (4, -21)], "cmmood"),
    (3, "orb", [(-2, -13), (-2, -15), (-1, -16), (-1, -18), (0, -19), (0, -20), (1, -21)], "mmooodd"),
    (5, "orb", [(3, -10), (4, -12), (4, -13), (5, -15), (6, -16), (6, -17)], "mmoodd"),
    (6, "tip", [(0, -2), (0, -3), (1, -5), (1, -6)], "oodd"),
)


_FIRE_TOP = 5               # no ember or spark above this row: with its halo it would come within 4 px of the cell's top


def _fire_lean(P, C):
    """The flame trails behind the fire basket: pixels of lean from the staff head's move since the last frame."""
    f, anim = C["f"], C["anim"]
    if anim == "idle" or C["calm"] and anim == "attack" or f == 0 and anim == "death":
        return 0.0
    x0 = project(pose(anim, (f - 1) % 8, C["view"])["orb"])[0]
    x1 = project(P["orb"])[0]
    return max(-3.0, min(3.0, -0.9 * (x1 - x0)))


def _fire_embers(fx, P, C, f, anim, pull=0.0):
    """The embers of loop frame f; pull draws them in towards the coals (the cast gathering)."""
    for born, anchor, path, tones in _FIRE_EMBERS:
        age = (f - born) % 8
        if age >= len(path):
            continue
        src = P if (anim == "idle" or born == f) else pose(anim, born, C["view"])
        ax, ay = fx.at(src["orb" if anchor == "orb" else "tip"])
        dx, dy = path[age]
        y = ay + int(round(dy * (1.0 - 0.6 * pull)))
        if y >= _FIRE_TOP:                               # (the far-side views, sw w nw: the staff stands higher in the picture)
            _fire_px(fx, ax + int(round(dx * (1.0 - pull))), y, tones[age])


def _fire_tip(fx, P, tone):
    """The ember at the end of the hat's burnt tip."""
    tx, ty = fx.at(P["tip"])
    fx.px(tx, ty, tone, front=True)


def _fire_flame(fx, P, C, rows, lean=0.0, flip=False, sit=3):
    """A flame template on the coals. Effects are drawn behind the figure, but the staff is often held nearer
    the camera than the hat: where the staff head is the nearer of the two (measured against the brim's
    point next to the flame in the picture), the flame is drawn in front, or the hat would cut into it."""
    ox, oy = fx.at(P["orb"])
    front = False
    if C["anim"] != "death":
        best, depth = 1e9, 0.0
        for k in range(16):
            a = 2 * math.pi * k / 16
            pt = xform(P["RH"], HAT_C + np.array([0.25 * math.sin(a), -0.25 * math.cos(a), 0.0]))
            x, y = project(pt)
            d = (x - ox) ** 2 + (y - (oy - 5)) ** 2
            if d < best:
                best, depth = d, float(pt @ VIEW)
        front = float(np.asarray(P["orb"]) @ VIEW) > depth
    _fire_tpl(fx, ox, oy - 1, rows, lean=lean, flip=flip, front=front, sit=sit)


def ambient_fire(fx, P, C):
    """A living flame on the coals, a loose stream of embers, the hat's tip smouldering; all loop over 8 frames."""
    f = C["f"]
    if C["anim"] == "death" and f > 0:
        return                                           # death_fire draws the flame guttering
    if not C["calm"] and C["anim"] == "attack":
        _fire_tip(fx, P, FX.CORE if C["burst"] > 0 or C["sparks"] == 1 else FX.MID)
        return                                           # cast_fire draws the rest
    ox, oy = fx.at(P["orb"])
    k = f if C["anim"] != "attack" and C["anim"] != "death" else 0
    _fire_flame(fx, P, C, _FIRE_CALM[k % 4], lean=_fire_lean(P, C), flip=k >= 4)
    _fire_embers(fx, P, C, k, "walk" if C["anim"] == "walk" else "idle")
    _fire_tip(fx, P, FX.MID if k in (2, 3, 4) else FX.OUTER)


def _fire_sparks(fx, cx, cy, sparks, tone, tail=True):
    """Sparks thrown clear of (cx, cy): [(degrees, radius)], 0 = picture right, 90 = up."""
    for deg, rr in sparks:
        a = math.radians(deg)
        x, y = int(round(cx + rr * math.cos(a))), int(round(cy - rr * math.sin(a)))
        if 4 <= x <= CELL - 5 and _FIRE_TOP <= y:
            fx.px(x, y, tone)
            if tail:
                fx.px(int(round(cx + (rr - 1.5) * math.cos(a))), int(round(cy - (rr - 1.5) * math.sin(a))), FX.DIM)


def cast_fire(fx, P, C):
    """The fire is drawn in to the coals, swells into a ball, bursts on the hit frame, and settles."""
    if C["calm"]:
        return
    f = C["f"]
    ox, oy = fx.at(P["orb"])
    lean = _fire_lean(P, C)
    if f == 1:                                           # drawn in: the flame crouches, the embers fall back to it
        _fire_flame(fx, P, C, _FIRE_GATHER, lean=lean)
        _fire_embers(fx, P, C, 1, "idle", pull=0.55)
        for deg, rr in ((35, 8), (150, 9), (95, 10)):
            a = math.radians(deg)
            fx.px(ox + int(round(rr * math.cos(a))), oy - 3 - int(round(rr * math.sin(a))), FX.MID)
            fx.px(ox + int(round((rr + 1.6) * math.cos(a))), oy - 3 - int(round((rr + 1.6) * math.sin(a))), FX.DIM)
    elif f == 2:                                         # it swells into a ball on the coals
        fx.halo = 1
        _fire_tpl(fx, ox, oy, _FIRE_SWELL, lean=lean)
        _fire_sparks(fx, ox, oy - 4, [(20, 8), (160, 8), (100, 9), (60, 9)], FX.OUTER, tail=False)
    elif f == 3:                                         # THE HIT: the fireball
        fx.halo = 1
        _fire_tpl(fx, ox, oy + 1, _FIRE_BURST)
        _fire_sparks(fx, ox, oy - 7, [(68, 14.0), (112, 14.5), (150, 12.0), (30, 12.5), (188, 10.5), (-8, 11.0),
                                      (222, 10.0), (-40, 10.5)], FX.MID)
    elif f == 4:                                         # it breaks up: torn flames and sparks fly outward
        _fire_flame(fx, P, C, _FIRE_BIG, lean=lean)
        cy = oy - 4
        for deg, rr, curl in ((75, 9.0, 1), (118, 9.5, -1), (40, 9.0, 1), (160, 8.5, -1), (5, 8.5, 1), (200, 8.0, -1)):
            a = math.radians(deg)
            x, y = ox + int(round(rr * math.cos(a))), cy - int(round(rr * math.sin(a)))
            if 5 <= x <= CELL - 6 and 5 <= y:
                fx.px(x, y, FX.MID)
                fx.px(x + curl, y - 1, FX.OUTER)
                fx.px(x + curl, y - 2, FX.DIM)
        for deg, rr in ((95, 13.0), (55, 13.0), (138, 12.5), (22, 12.0), (178, 11.0)):
            a = math.radians(deg)
            x, y = ox + int(round(rr * math.cos(a))), cy - int(round(rr * math.sin(a)))
            if 4 <= x <= CELL - 5 and 4 <= y:
                fx.px(x, y, FX.MID)
    elif f == 5:                                         # the last sparks drift down and cool
        _fire_flame(fx, P, C, _FIRE_CALM[2], lean=lean, flip=True)
        cy = oy - 4
        for deg, rr, tone in ((100, 14.0, FX.OUTER), (50, 13.5, FX.DIM), (142, 13.0, FX.DIM), (15, 12.0, FX.OUTER)):
            a = math.radians(deg)
            x, y = ox + int(round(rr * math.cos(a))), cy - int(round(rr * math.sin(a))) + 1
            if 4 <= x <= CELL - 5 and 4 <= y:
                fx.px(x, y, tone)
    else:                                                # 6: as the frame before the idle's first
        _fire_flame(fx, P, C, _FIRE_CALM[3], lean=lean, flip=True)
        _fire_embers(fx, P, C, 7, "idle")


def death_fire(fx, P, C):
    """Struck, the flame flares and is torn sideways; it gutters as his knees go; it goes out as the staff
    falls, and a curl of smoke hangs where it was."""
    f = min(C["f"], 6)
    if f == 0 or f == 6:
        return
    ox, oy = fx.at(P["orb"])
    lean = _fire_lean(P, C)
    if f == 1:
        _fire_flame(fx, P, C, _FIRE_BIG, lean=lean * 1.5 + 1.5)
        for dx, dy, ch in ((5, -9, "m"), (-5, -11, "m"), (7, -5, "o"), (-3, -15, "o"), (2, -16, "d")):
            _fire_px(fx, ox + dx, oy + dy, ch)
        _fire_tip(fx, P, FX.CORE)
    elif f == 2:
        _fire_flame(fx, P, C, _FIRE_GUTTER, lean=lean, sit=2)
        for dx, dy, ch in ((7, -6, "o"), (-6, -9, "d"), (9, -2, "d")):
            _fire_px(fx, ox + dx, oy + dy, ch)
        _fire_tip(fx, P, FX.OUTER)
    elif f == 3:                                         # a last nub of flame; the first smoke
        _fire_flame(fx, P, C, _FIRE_NUB, lean=lean, sit=2)
        _fire_tpl(fx, ox + 1, oy - 7, _FIRE_SMOKE[0], front=True)
        _fire_tip(fx, P, FX.DIM)
    else:                                                # out. The smoke hangs in the air where it died, and thins
        x3, y3 = fx.at(pose("death", 3, C["view"])["orb"])
        if f == 4:
            _fire_tpl(fx, x3 + 1, y3 - 6, _FIRE_SMOKE[1], front=True)
            for k in (0.35, 0.7):                        # ... and a broken thread of it follows the bowl down
                _fire_px(fx, int(round(x3 + (ox - x3) * k)) + 1, int(round(y3 + (oy - y3) * k)) - 4, "s", True)
        else:
            _fire_tpl(fx, x3 + 2, y3 - 10, _FIRE_SMOKE[2], front=True)


def channels_fire(C, anim, f, view_deg):
    """The coals' rim glows steadily (the shared second pulse ring would be drawn in the smoke tone)."""
    C["pulse"] = 1 if C["orb"] > 0 else 0
    return C


def decals_fire(names, rest, attr, reg, a):
    """Burn marks, in rest space."""
    z = rest[:, 2]
    # the hat: the tip is charcoal, and the cloth under it is scorched along a ragged line
    reg[names == "tail"] = RI["char"]
    reg[(names == "crown") & (reg == RI["hat"]) & (attr > 0.50 + 0.05 * np.sin(3.0 * a + 0.8))] = RI["patch"]
    # the brim is burnt black round each bite out of it
    br = np.nonzero((names == "brim") & (reg == RI["brim"]) & (attr > 0.45))[0]
    if len(br):
        d = np.degrees(a[br])
        near = np.zeros(len(br))
        for c, w, dep in EL["hat"]["notches"]:
            near = np.maximum(near, 1.0 - np.abs((d - c + 180.0) % 360.0 - 180.0) / (w * 1.5))
        reg[br[attr[br] > 1.0 - 0.55 * np.clip(near, 0.0, 1.0)]] = RI["patch"]
    # the hem: burnt to points, the scorch climbing higher over each bite, and the points still glow
    sk = np.nonzero((names == "skirt") & ((reg == RI["robe"]) | (reg == RI["under"])) & (attr > 0.62))[0]
    if len(sk):
        bite = np.array([hem_z(v) for v in a[sk]]) / 0.13
        reg[sk[attr[sk] > 0.80 - 0.16 * np.clip(bite, 0.0, 1.0)]] = RI["hem"]
    idx = np.nonzero((names == "skirt") & (reg == RI["hem"]) & (attr > 0.91))[0]
    if len(idx):
        low = np.array([hem_z(v) for v in a[idx]]) < 0.036
        reg[idx[low]] = RI["orb"]                         # ... as the coals do: they flare with the cast and die with him
    # the fire basket: the fire shows between five bars
    reg[(names == "bowl") & (z > 0.362) & (z < 0.424) & (np.cos(5.0 * a + 0.6) > 0.40)] = RI["orb"]
    # the staff is charred under the fire basket
    reg[(names == "shaft") & (z > 0.272)] = RI["char"]
    return reg


FIRE = derive(PLAIN, dict(
    unit="fire_mage",
    outline="310d09",
    ramps=dict(
        robe=("471310", "781b19", "ad2c25", "e57d63"),
        under=("2b1210", "471310", "781b19", "b64241"),
        hem=("17141f", "2b1210", "471310", "781b19"),          # scorched
        mantle=("2b1210", "4a1f1a", "781b19", "b64241"),
        hat=("2b1210", "4a1f1a", "781b19", "b64241"),
        patch=("17141f", "2b1210", "471310", "471310"),        # the scorched cloth under the hat's burnt tip
        band=("471310", "9f3600", "e86509", "e86509"),          # smouldering
        trim=("9f3600", "e86509", "fb923c", "fb923c"),
        sash=("17141f", "332c3f", "4a4f5c", "4a4f5c"),         # sooty
        rune=("fb923c", "fb923c", "fb923c", "fb923c"),
        hair=("332c3f", "4a4f5c", "8d97a6", "8d97a6"),         # ash grey: dark under the brim, pale in the open
        wood=("3a2718", "5b3f26", "8a5a42", "8a5a42"),
        metal=("332c3f", "4a4f5c", "667080", "8d97a6"),        # iron
        orb=("9f3600", "e86509", "fb923c", "ebc578"),
        orb_dead=("17141f", "2b1210", "471310", "471310"),
        char=("17141f", "332c3f", "4a4f5c", "4a4f5c"),
    ),
    fx=dict(dim2="bdc6c7", dim="9f3600", outer="e86509", mid="fb923c", core="ebc578"),
    eyes=(("ebc578", "fb923c"), ("ebc578", "ebc578")),
    new_colours={"fb923c"},                      # the unit's accent in src/data/units.ts
    hat=dict(
        # a tall crown whose top third is burnt down to a crooked wick with a knob of charcoal on the end
        spine=[(0.000, 0.000, -0.025, 0.160), (0.000, 0.002, 0.048, 0.138), (0.002, 0.004, 0.104, 0.112),
               (0.004, 0.008, 0.156, 0.086), (0.008, 0.012, 0.196, 0.062), (0.012, 0.014, 0.216, 0.044),
               (0.016, 0.016, 0.228, 0.026), (0.018, 0.018, 0.254, 0.022), (0.054, 0.024, 0.276, 0.022),
               (0.092, 0.030, 0.268, 0.026)],
        tail_from=0.66,
        brim_r=0.256, tilt=0.056, droop=0.040,
        notches=[(125, 14, 0.070), (-80, 10, 0.045), (35, 8, 0.035), (-165, 9, 0.040)],
    ),
    robe=dict(
        hem=[(-168, 13, 0.10), (-138, 12, 0.13), (-108, 14, 0.09), (-76, 12, 0.12), (-47, 13, 0.10), (-16, 12, 0.08),
             (14, 12, 0.09), (44, 13, 0.12), (74, 12, 0.10), (106, 14, 0.13), (136, 12, 0.09), (166, 13, 0.12)],
        hem_band=0.80,
    ),
    staff=dict(head=head_fire),
    regions=[("char", "char", 1.2, -0.15, 0.55, True)],
    decals=decals_fire,
    channels=channels_fire,
    ambient=ambient_fire, cast=cast_fire, death=death_fire,
    orb_dark=4,
))


# ============================================================ element: ice (unit "ice_mage") ====
# The Ice Mage: a cold, pale blue robe under a rime-white collar; a stiff, frozen hat with icicles on its
# brim; a hem of icicles; a cluster of ice crystals for a staff head. Everything pale is one of two
# materials: "ice" (clear, cyan: the icicles and shards) and "rime" (white frost lying on cloth and wood).
def _ice_crystal(length, r, seg=6, foot=0.45, girdle=0.24, shoulder=0.64):
    """A six-sided crystal standing on the origin, pointing up +Z: a narrow foot, a girdle, a long point."""
    return loft([ring(0.0, r * foot, r * foot, seg=seg), ring(length * girdle, r, r, seg=seg),
                 ring(length * shoulder, r * 0.84, r * 0.84, seg=seg), ring(length, r * 0.05, r * 0.05, seg=seg)])


def _ice_dir(az, tilt):
    """The rotation that tips +Z by `tilt` degrees towards the azimuth `az` (0 = his left, 90 = behind him)."""
    return rot("z", az) @ rot("y", tilt)


def head_ice():
    """A tall six-sided crystal in a ring of six smaller ones that radiate from its foot (the original's six
    spikes, in the round: the cluster reads the same from every side). Flat faces: hard facets."""
    main = moved(_ice_crystal(0.310, 0.060, girdle=0.20, shoulder=0.70), 0.0, 0.0, 0.330, M=rot("z", 15))
    shards = [moved(_ice_crystal(ln, r, foot=0.60, girdle=0.20, shoulder=0.60), 0.0, 0.0, 0.365, M=_ice_dir(az, tilt))
              for az, tilt, ln, r in ((20, 50, 0.185, 0.034), (80, 68, 0.150, 0.030), (140, 48, 0.175, 0.034),
                                      (200, 66, 0.150, 0.030), (260, 50, 0.185, 0.034), (320, 68, 0.145, 0.030))]
    ferrule = tube([(0.290, 0.030, 0.030), (0.312, 0.052, 0.052), (0.345, 0.046, 0.046)], seg=10, sub=1)
    return dict(parts=[("ferrule", ferrule, "metal"), ("orb", merge(main, *shards), "orb")], orb=(0.0, 0.0, 0.455),
                orb_r=0.085, top=0.63, flat=("orb",))


# icicles on the hat's brim: (degrees round from the front, length, radius). Thin: one pixel wide. The angles are
# chosen view by view: none hangs in front of the eyes in s, se or e, and each view has one at an end of the brim.
# (They were chosen when sw / w / nw were mirror images. In the true sw view the eyes are clear; in the true w view
# the one at 50 degrees hangs right beside the single profile eye and the two read as one. Moving it would change
# s and se as well: a decision for the whole ice mage, not made here.)
_ICE_BRIM = ((-135, 0.095, 0.017), (-100, 0.150, 0.018), (50, 0.105, 0.018), (92, 0.095, 0.017), (165, 0.150, 0.018))


def parts_ice():
    """The icicles on the brim. Each is a part of its own, so that its faces are wound about its own axis."""
    out = []
    for k, (d, ln, r) in enumerate(_ICE_BRIM):
        x, y, z = brim_fn((d % 360) / 360.0, 0.94)
        out.append((f"ice_b{k}", loft([ring(z + 0.012, r, r, x, y, seg=5), ring(z - 0.50 * ln, r * 0.80, r * 0.80, x, y, seg=5),
                                       ring(z - 0.85 * ln, r * 0.50, r * 0.50, x, y, seg=5), ring(z - ln, r * 0.15, r * 0.15, x, y, seg=5)]),
                    "ice", "head"))
    return out


# The frame being built. decals_ice is not told which frame it paints, and the frost that takes him as he dies
# needs to know: channels_ice notes it here.
_ICE_NOW = {"k": ("idle", 0)}
_ICE_FREEZE = (0.0, 0.0, 0.26, 0.52, 0.80, 1.0, 1.0, 1.0)     # death, frame by frame: how far the frost has climbed


def channels_ice(C, anim, f, view_deg):
    """The body's pose is untouched. The hat's tip is frozen stiff: it whips a third as far as the plain mage's
    soft one. And the frame is noted for decals_ice."""
    C["tip"] = tuple(0.35 * v for v in C["tip"])
    k = (anim, int(f) % FRAMES)
    # (while death frame 0 is posed the shared code looks ahead at the corpse, frame 7: that look is not a frame)
    if not (k == ("death", FRAMES - 1) and _ICE_NOW["k"] == ("death", 0)):
        _ICE_NOW["k"] = k
    return C


def decals_ice(names, rest, attr, reg, a):
    z = rest[:, 2]
    # dying, he freezes from the hem up: the cloth turns to frost, but for a few patches
    g = _ICE_FREEZE[_ICE_NOW["k"][1]] if _ICE_NOW["k"][0] == "death" else 0.0
    if g > 0:
        arm = (names == "arm_r") | (names == "arm_l")
        zz = np.where(arm, z + 0.56, z)                  # a sleeve is modelled hanging from the origin
        cloth = np.isin(reg, [RI["robe"], RI["sleeve"], RI["hem"], RI["mantle"], RI["cuff"], RI["hat"], RI["brim"], RI["mtrim"]])
        climb = 0.10 + 0.62 * np.clip(zz / 0.80, 0.0, 1.0) + 0.14 * np.sin(3 * a + 0.7) * np.cos(9 * zz + 1.0)
        patch = np.sin(2 * a + 2.1) * np.sin(11 * zz + 0.3) > 0.55
        reg[cloth & (climb < g) & ~patch] = RI["frozen"]
    # the hem's teeth are icicles: clear ice below the line the notches reach up to
    sk = (names == "skirt") & (reg != RI["inside"])
    reg[sk & (z < 0.100 + 0.075 * np.maximum(0.0, np.sin(3 * a + 0.9)) ** 3) & (reg != RI["under"])] = RI["frost"]   # frost climbs the cloth above them
    reg[sk & (z < 0.100)] = RI["ice"]
    # rime along the brim's edge, in patches, and none in front, where the eyes need the dark; the crown's tip is frozen white
    reg[(names == "brim") & (reg == RI["brim"]) & (attr > 0.80 + 0.22 * np.sin(3 * a + 0.4) + 0.6 * np.exp(-(a / 0.95) ** 2))] = RI["rime"]
    reg[((names == "crown") | (names == "tail")) & (reg == RI["hat"]) & (attr > 0.68 + 0.05 * np.sin(3 * a))] = RI["rime"]
    # frost lies on the shoulders, deepest where they are flattest; the collar is crusted white
    reg[(names == "mantle") & (reg == RI["mantle"]) & (attr < 0.30 - 0.12 * np.cos(2 * a) + 0.05 * np.sin(7 * a))] = RI["rime"]
    reg[names == "collar"] = RI["rime"]
    # ... and creeps down the staff from the crystal
    reg[(names == "shaft") & (z > 0.275)] = RI["rime"]
    return reg


def _ice_core(P):
    """Where the crystal's bright heart is stamped; nowhere once its light is out."""
    return P["orb"] if P["C"]["orb"] > 0 else np.array([9.0, 0.0, 0.0])


def _ice_rays(n=6, phase=math.pi / 2):
    """n unit steps on the pixel grid (y down), the first one pointing up when phase = 90 degrees."""
    return [(math.cos(phase + k * 2 * math.pi / n), -math.sin(phase + k * 2 * math.pi / n)) for k in range(n)]


def _ice_axis(P):
    """The staff's direction on the picture (unit step, y down): the crystal's long axis, wherever it lies."""
    ax = P["RS"][:3, 2]
    dx, dy = float(ax[0]), -float(ax @ UPV)
    n = max(math.hypot(dx, dy), 1e-6)
    return dx / n, dy / n


def ambient_ice(fx, P, C):
    """Frost falls from the crystal, three flakes one after the other; a glint slides down a facet. 8 frames."""
    if not C["calm"] or C["orb"] <= 0:
        return
    ox, oy = fx.at(P["orb"])
    f = C["f"]
    for k, (sx, sy, drift) in enumerate(((6, -4, -1), (-6, -1, 1), (3, 3, 1))):
        age = (f + (0, 3, 5)[k]) % 8
        if age < 6:
            fx.px(ox + sx + drift * (age // 3), oy + sy + age, FX.CORE if age < 2 else FX.MID if age < 4 else FX.OUTER)
    if f in (2, 3, 4):                                   # the glint: two pixels sliding down the big crystal
        g = f - 2
        fx.px(ox - 1 + g, oy - 5 + 2 * g, FX.CORE, front=True)
        fx.px(ox - 1 + g, oy - 4 + 2 * g, FX.CORE, front=True)


def cast_ice(fx, P, C):
    """Cold gathers at the crystal (1, 2), bursts into a six-rayed blast of shards (3), which fly out (4) and
    come down as frost (5, 6)."""
    ox, oy = fx.at(P["orb"])
    f = C["f"]
    if f in (1, 2):                                      # motes drawn in towards the crystal, each with a tail
        rad = 10 if f == 1 else 6
        for cx, cy in _ice_rays(6, 0.3 if f == 1 else 0.8):
            x, y = ox + cx * rad, oy + cy * rad
            fx.px(round(x), round(y), FX.CORE)
            fx.px(round(x + cx * 1.5), round(y + cy * 1.5), FX.MID)
            fx.px(round(x + cx * 3.0), round(y + cy * 3.0), FX.OUTER if f == 2 else FX.DIM)
            if f == 1:
                fx.px(round(x + cx * 4.5), round(y + cy * 4.5), FX.DIM2)
    if C["burst"] > 0:
        fx.halo = 1
        R = C["burst_r"] + 2.0
        fx.disc(ox + 0.5, oy + 0.5, 3.4, FX.CORE)
        for cx, cy in _ice_rays(6):                      # six long shards: a white spine, a cyan edge at the root
            fx.line(ox, oy, ox + cx * R, oy + cy * R, FX.CORE)
            for s in (-1, 1):
                fx.line(ox - cy * s, oy + cx * s, ox - cy * s + cx * R * 0.55, oy + cx * s + cy * R * 0.55, FX.MID)
            bx, by = ox + cx * R * 0.62, oy + cy * R * 0.62   # the barbs of a snow crystal
            for s in (-1, 1):
                a2 = math.atan2(-cy, cx) + s * math.pi / 3
                fx.line(bx, by, bx + math.cos(a2) * 2.4, by - math.sin(a2) * 2.4, FX.MID)
        for cx, cy in _ice_rays(6, math.pi / 2 + math.pi / 6):   # six short ones between them
            fx.line(ox, oy, ox + cx * R * 0.5, oy + cy * R * 0.5, FX.MID)
    if C["sparks"] > 0:
        late = C["sparks"] > 1.5
        fx.halo = 0 if late else 1
        R = C["burst_r"] + (1.0 if late else 2.0)
        for cx, cy in _ice_rays(6):                      # the shards fly out, then drop
            x, y = ox + cx * R, oy + cy * R + (3 if late else 0)
            if late:
                fx.px(round(x), round(y), FX.MID)
                fx.px(round(x), round(y) - 1, FX.OUTER)
            else:
                fx.line(x - cx * 3, y - cy * 3, x, y, FX.CORE)
                fx.px(round(x - cx * 4.5), round(y - cy * 4.5), FX.MID)
        for cx, cy in _ice_rays(6, math.pi / 2 + math.pi / 6):
            x, y = ox + cx * R * 0.66, oy + cy * R * 0.66 + (4 if late else 0)
            fx.px(round(x), round(y), FX.OUTER if late else FX.MID)
            if not late:
                fx.px(round(x - cx), round(y - cy), FX.MID)
    if f == 6:                                           # the last of the frost comes down
        for sx, sy in ((7, 4), (-6, 7), (2, 10)):
            fx.px(ox + sx, oy + sy, FX.OUTER)


def death_ice(fx, P, C):
    """The crystal cracks from end to end (1), bursts and goes dark (2); a last cold breath leaves it and its
    splinters fall with him (3, 4), and lie beside the dead crystal (5 and on)."""
    i = min(C["f"], 6)
    ox, oy = fx.at(P["orb"])
    ax, ay = _ice_axis(P)
    if i >= 1:                                           # the crack: a dark, broken line along the crystal
        for t, side in ((-3, 0), (-2, 0), (-1, 1), (0, 1), (1, 0), (2, -1), (3, -1), (4, 0)):
            fx.px(round(ox + ax * t - ay * side), round(oy + ay * t + ax * side), FX.DIM2, front=True)
    if i == 1:                                           # ... and the flash of it
        for cx, cy in _ice_rays(4, 0.6):
            fx.px(round(ox + cx * 6), round(oy + cy * 6), FX.CORE)
    if i == 2:                                           # it bursts: splinters fly
        fx.halo = 1
        for k, (cx, cy) in enumerate(_ice_rays(6, 0.5)):
            r0 = 5 + (k % 2)
            fx.line(ox + cx * r0, oy + cy * r0, ox + cx * (r0 + 2), oy + cy * (r0 + 2), FX.CORE if k % 2 else FX.MID)
    if i in (3, 4):                                      # they fall; a last cold breath rises
        for dx, dy in ((-6, 1), (5, 3), (8, -2), (-2, 6)):
            fx.px(ox + dx, oy + dy + 3 * (i - 3), FX.MID if i == 3 else FX.OUTER)
        for dx, dy in ((0, -7), (1, -9), (-1, -11)):
            fx.px(ox + dx, oy + dy - 2 * (i - 3), FX.OUTER if i == 3 else FX.DIM)
    if i >= 5:                                           # the splinters on the ground
        for dx, tone in ((-5, FX.MID), (-3, FX.OUTER), (4, FX.MID), (6, FX.CORE)):
            fx.px(ox + dx, BOT_ROW - 1 - (1 if dx == 4 else 0), tone, front=True)


ICE = derive(PLAIN, dict(
    unit="ice_mage",
    outline="0c163d",
    ramps=dict(
        robe=("1b2d4d", "285bab", "4e91cf", "4e91cf"),
        under=("0c163d", "1b2d4d", "26465e", "285bab"),
        hem=("121832", "1b2d4d", "285bab", "4e91cf"),
        mantle=("121832", "1b2d4d", "285bab", "487490"),
        hat=("121832", "1b2d4d", "285bab", "487490"),
        band=("487490", "85a4b1", "b4bdc9", "dde3ec"),
        trim=("487490", "85a4b1", "b4bdc9", "dde3ec"),
        sash=("285bab", "009eda", "7dd3fc", "7dd3fc"),
        rune=("dde3ec", "dde3ec", "dde3ec", "dde3ec"),
        hair=("5e7088", "8395a0", "b4bdc9", "b4bdc9"),
        metal=("4a4f5c", "8d97a6", "dde3ec", "dde3ec"),
        orb=("285bab", "009eda", "7dd3fc", "dde3ec"),
        orb_dead=("1b2d4d", "466271", "7599a1", "7599a1"),
        ice=("009eda", "7dd3fc", "dde3ec", "dde3ec"),
        rime=("8395a0", "b4bdc9", "dde3ec", "dde3ec"),
        frozen=("285bab", "4e91cf", "7dd3fc", "dde3ec"),    # cloth frozen stiff: the death
    ),
    fx=dict(dim2="1b2d4d", dim="285bab", outer="009eda", mid="7dd3fc", core="dde3ec"),
    eyes=(("dde3ec", "7dd3fc"), ("dde3ec", "dde3ec")),
    new_colours={"7dd3fc", "4e91cf"},            # the unit's accent; the robe's lit tone (cold, between its blue and the accent)
    hat=dict(
        # stiff: the crown stands up and only kinks, where the plain mage's folds over
        spine=[(0.000, 0.000, -0.025, 0.160), (0.000, 0.002, 0.048, 0.136), (0.002, 0.006, 0.110, 0.106),
               (0.006, 0.012, 0.170, 0.078), (0.014, 0.020, 0.225, 0.054), (0.030, 0.030, 0.272, 0.036),
               (0.056, 0.040, 0.305, 0.026), (0.090, 0.048, 0.322, 0.020)],
        tail_from=0.70,
        notches=[(118, 11, 0.036)],
        ornament=(["WC", "Cc"], {"W": "dde3ec", "C": "7dd3fc", "c": "009eda"}),
    ),
    robe=dict(
        # sixteen notches that nearly meet: the hem is a row of teeth, the icicles (blunt, so one always stands on the ground row)
        hem=[(-168.75 + 22.5 * k, (7.5, 8.5, 7.5, 9.4)[k % 4], (0.125, 0.100, 0.135, 0.110)[k % 4]) for k in range(16)],
        hem_band=0.80,
    ),
    staff=dict(head=head_ice),
    regions=[("ice", "ice", 1.1, -0.20, 0.80, False), ("rime", "rime", 1.2, -0.25, 0.45, True),
             ("frost", "trim", 1.0, -0.20, 0.70, False), ("frozen", "frozen", 1.0, -0.05, 0.84, True)],
    extra_parts=parts_ice,
    decals=decals_ice,
    channels=channels_ice,                       # the stiff hat tip; and see _ICE_NOW
    stamps=[(_ice_core, ["W", "W"], {"W": "dde3ec"}, 0.14)],
    ambient=ambient_ice, cast=cast_ice, death=death_ice,
    orb_dark=2,
))


# ============================================================ element: arcane (unit "arcane_mage")
# THE STAR-GAZER. Saturated violet (lighter and far more saturated than the necromancer's) under a tall
# midnight hat sewn with stars; a night-sky tabard down the front with one large four-pointed star, the same
# star on his back; for a staff head an orrery -- a pale orb caged in two crossed gold hoops -- with three
# motes circling it in a real 3D orbit. The cast is artillery: a circle of sigils stands round the orb and
# three missiles leave it one after the other. The death: the orb goes out and lets its motes go.
#
# How the marks are made (the same three tools for any element):
#   decals_arcane   shapes with a size -- the stars on the hat, the big stars on the robe -- painted in rest
#                   space, so they foreshorten and go thin edge-on like everything else;
#   stamps          single pixels that must never break up: the orb's glint, and specks that ride one vertex
#                   of the cloth (_arc_cloth_pt) through every pose, the fall included;
#   fx              everything that is light: motes, the sigil circle, the missiles.
_ARC_OZ = 0.458            # staff space: the orb's centre
_ARC_ORB = 0.072           # the orb's radius
_ARC_RING = 0.120          # the radius of the two hoops round it
_ARC_ORBIT = 0.180         # the motes' orbit radius, model units (about 7.5 px)


def _arc_orbit_m():
    """Hoop space (a circle in the XZ plane) -> the plane the motes circle in (staff space): level, leaning
    22 degrees down towards his right."""
    return rot("y", -22.0) @ rot("x", 90.0)


def _arc_hoop(R, r, n=28):
    """A hoop of radius R, r thick, standing in the XZ plane round the origin."""
    return sweep_ref([(R * math.cos(2 * math.pi * i / n), 0.0, R * math.sin(2 * math.pi * i / n)) for i in range(n + 1)],
                     r, seg=6, ref=(0.0, 1.0, 0.0), caps=(False, False))


def head_arcane():
    """An orrery: a pale orb caged in two gold hoops that stand crossed on the shaft, 45 degrees either side
    of his front. From the front, the back and the sides the two are seen as one open oval round the orb;
    from the diagonals one is a full circle and the other, edge-on, a bar down its middle. No view loses it.
    (The top of the head is kept low: a longer staff costs cell margin when it lies beside the corpse.)"""
    oz = _ARC_OZ
    ring_ = merge(*[moved(_arc_hoop(_ARC_RING, 0.016), 0.0, 0.0, oz, M=rot("z", az)) for az in (45.0, -45.0)],
                  superellipsoid(0.044, 0.044, 0.060, 2.0, 1.0, U=8, V=6, c=(0.0, 0.0, oz + _ARC_RING + 0.030)))
    ferrule = tube([(0.286, 0.030, 0.030), (0.306, 0.048, 0.048), (0.328, 0.034, 0.034), (0.352, 0.030, 0.030),
                    (0.372, 0.040, 0.040)], seg=10, sub=1)
    orb = superellipsoid(2 * _ARC_ORB, 2 * _ARC_ORB, 2 * _ARC_ORB, U=16, V=10, c=(0.0, 0.0, oz))
    return dict(parts=[("ring", ring_, "metal"), ("ferrule", ferrule, "metal"), ("orb", orb, "orb")],
                orb=(0.0, 0.0, oz), orb_r=_ARC_ORB, top=oz + _ARC_RING + 0.060)


def _arc_orbit_pt(P, a, R=_ARC_ORBIT):
    """A point of the motes' orbit, in the world."""
    return xform(P["RS"], ORB_C + _arc_orbit_m() @ np.array([R * math.cos(a), 0.0, R * math.sin(a)]))


def _arc_mote(fx, P, a, R, small=False):
    """One mote. On the near half of its orbit it is a bright spark and passes over the figure; on the far
    half it is one dim pixel and passes behind."""
    pt = _arc_orbit_pt(P, a, R)
    near = float((pt - P["orb"]) @ VIEW) > 0.0
    x, y = fx.at(pt)
    if near:
        if not small:
            for dx, dy in N4:
                fx.px(x + dx, y + dy, FX.OUTER, front=True)
        fx.px(x, y, FX.CORE, front=True)
    else:
        fx.px(x, y, FX.MID if not small else FX.OUTER)


def ambient_arcane(fx, P, C):
    """Three motes circle the orb, a third of a turn every 8 frames: each takes the next one's place."""
    if not C["calm"] or C["orb"] <= 0:
        return
    step = 2 * math.pi / 3 / 8
    for k in range(3):
        _arc_mote(fx, P, C["f"] * step + k * 2 * math.pi / 3, _ARC_ORBIT)


def _arc_comet(fx, ox, oy, a, head, bend, fade=False):
    """A missile on its way: its head `head` px out from the orb along screen angle a, drifting sideways by
    `bend`; a diamond for a head, a thick neck, a tail of dimming pixels. Kept well inside the cell.
    fade = what is left of one that has gone: a short dim streak."""
    at = lambda d: (ox + math.cos(a) * d + bend * (d / 20.0) ** 2, oy + math.sin(a) * d)
    while head > 6.0 and not (9 <= at(head)[0] <= CELL - 10 and at(head)[1] >= 9):
        head -= 1.0
    wide = (1, 0) if abs(math.cos(a)) < 0.6 else (0, 1)          # which way the neck is thickened
    if fade:
        for j, tone in enumerate((FX.OUTER, FX.DIM, FX.DIM)):
            x, y = at(head - 1.5 * j)
            fx.px(int(round(x)), int(round(y)), tone)
        return
    for j, tone in enumerate((FX.CORE, FX.CORE, FX.MID, FX.MID, FX.MID, FX.OUTER, FX.OUTER, FX.OUTER, FX.DIM, FX.DIM)):
        d = head - 1.0 * j
        if d < 3.0:
            break
        x, y = at(d)
        x, y = int(round(x)), int(round(y))
        fx.px(x, y, tone)
        if 1 <= j <= 4:
            fx.px(x + wide[0], y + wide[1], FX.MID if j <= 2 else FX.OUTER)
    hx, hy = at(head)
    hx, hy = int(round(hx)), int(round(hy))
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if abs(dx) + abs(dy) <= 2:
                fx.px(hx + dx, hy + dy, FX.CORE if abs(dx) + abs(dy) <= 1 else FX.MID)


def cast_arcane(fx, P, C):
    """Arcane Barrage. The motes are drawn in while a circle forms (1, 2); on the hit (3) the circle of sigils
    stands bright round the orb, a star behind it, and the first missile is away -- the second and third
    follow it (4, 5); the circle breaks up (5), the last trail fades and the motes find their orbit again (6)."""
    f = C["f"]
    if f in (0, 7):
        return
    ox, oy = fx.at(P["orb"])
    if f in (1, 2):                               # the motes close in on the orb
        fx.halo = 1
        for k in range(3):
            _arc_mote(fx, P, (0.9 if f == 1 else 2.3) + k * 2 * math.pi / 3, _ARC_ORBIT * (0.86 if f == 1 else 0.62), small=f == 2)
        if f == 2:
            fx.ring(ox, oy, 9.0, FX.OUTER, gaps=4)
        return
    # the volley leaves upwards, fanned, leaning the way he faces; the missile on that side goes first
    lean = float(P["body_fwd"][0])
    side = 1.0 if lean >= 0 else -1.0
    heads = {3: (19.0, 12.5, 0.0), 4: (27.0, 21.0, 14.0), 5: (0.0, 28.0, 22.0), 6: (0.0, 0.0, 28.0)}[f]
    push = 0.45 if ox < 22 else -0.45 if ox > CELL - 23 else 0.0      # near a side of the cell the fan turns inwards
    for k, spread in enumerate((side * 0.66, 0.0, -side * 0.66)):
        if heads[k] > 0:
            _arc_comet(fx, ox, oy, -math.pi / 2 + spread + 0.25 * lean + push, heads[k], 4.0 * lean, fade=heads[k] > 26.0)
    fx.halo = 2 if f == 3 else 1
    if f == 3:
        fx.star(ox, oy, 8.5, 4, 0.36, math.pi / 4, tones=(FX.MID, FX.MID, FX.CORE))
        fx.ring(ox, oy, 9.0, FX.MID)
    elif f == 4:
        fx.ring(ox, oy, 9.0, FX.OUTER)
    elif f == 5:
        fx.ring(ox, oy, 9.5, FX.DIM, gaps=4)
    elif f == 6:                                  # the motes come back, dim, a step before where the idle has them
        for k in range(3):
            _arc_mote(fx, P, (k - 1.0 / 8) * 2 * math.pi / 3, _ARC_ORBIT, small=True)
    if f in (3, 4):                               # four sigils on the circle; they turn as it fades
        for k in range(4):
            a = (0.0 if f == 3 else 0.6) + k * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            fx.px(ox + int(round(9.0 * c)), oy - int(round(9.0 * s)), FX.CORE)
            fx.px(ox + int(round(7.6 * c)), oy - int(round(7.6 * s)), FX.CORE if f == 3 else FX.MID)


def death_arcane(fx, P, C):
    """The orb lets go of its motes: from where they circled they are flung outwards, hop, fall like shot
    stars and wink out one after the other. Frames 6 and 7 are still."""
    i = C["f"]
    if i < 1 or i > 5:
        return
    P1 = pose("death", 1, C["view"])
    ox, oy = fx.at(P1["orb"])
    for k, life in enumerate((5, 4, 3)):
        if i > life:
            continue
        sx, sy = fx.at(_arc_orbit_pt(P1, k * 2 * math.pi / 3))
        L = max(math.hypot(sx - ox, sy - oy), 1e-6)
        ux, uy = ((sx - ox) / L, (sy - oy) / L) if L > 1.0 else (0.0, -1.0)
        at = lambda t: (int(round(sx + ux * 3.0 * t)), int(round(sy + uy * 3.0 * t + 0.7 * t * t - 2.0 * t)))
        x, y = at(i)
        tx, ty = at(i - 0.5)
        if not (5 <= x <= CELL - 6 and y >= 5):
            continue
        if i == life:                             # winks out
            fx.px(x, y, FX.DIM, front=True)
        elif i <= 2:
            fx.px(tx, ty, FX.OUTER, front=True)
            fx.sparkle(x, y, 1, front=True)
        else:
            fx.px(tx, ty, FX.OUTER if i == 3 else FX.DIM, front=True)
            fx.px(x, y, FX.CORE if i == 3 else FX.MID, front=True)


def _arc_glint(P):
    """Where the orb's highlight sits: on its near side, up and to the left. Nowhere once the light is out."""
    if P["C"]["orb"] <= 0:
        return np.array([9.0, 9.0, 9.0])
    return P["orb"] + VIEW * _ARC_ORB + UPV * 0.045 + np.array([-0.045, 0.0, 0.0])


def _arc_cloth_pt(part_name, nu, deg, row):
    """-> a function P -> the world point of one vertex of the skirt or the mantle (they are grids: `nu` round,
    row 0 at the top), so that a stamp rides the cloth through every pose, the fall included."""
    return lambda P: P["W"][PARTS[PN[part_name]]["off"] + row * nu + int(round(deg % 360 / 360.0 * nu)) % nu]


# faint stars sewn into the robe and the cape: (part, vertices round, degrees round from his front, row)
_ARC_SPECKS = [("skirt", 96, 42, 6), ("skirt", 96, 78, 10), ("skirt", 96, 122, 5), ("skirt", 96, 150, 10),
               ("skirt", 96, -148, 6), ("skirt", 96, -108, 10), ("skirt", 96, -68, 5), ("skirt", 96, -38, 10),
               ("mantle", 72, 62, 5), ("mantle", 72, -58, 5), ("mantle", 72, 150, 4), ("mantle", 72, -136, 5)]


def decals_arcane(names, rest, attr, reg, a):
    """Embroidery, painted in rest space: stars on the hat, the star on the tabard and on his back."""
    reg = reg.copy()
    z = rest[:, 2]
    star = RI["star"]
    wrap = lambda d: (d + math.pi) % (2 * math.pi) - math.pi
    # the hat: stars sewn round the crown, at different heights, so that every view has one or two
    cr = names == "crown"
    for t0, deg in ((0.30, 25), (0.23, 105), (0.35, 178), (0.24, -108), (0.40, -45), (0.43, 70), (0.38, -150)):
        reg[cr & (np.abs(wrap(a - math.radians(deg))) / 0.24 + np.abs(attr - t0) / 0.045 < 1.0)] = star
    reg[cr & (attr > 0.555) & (attr < 0.625)] = RI["band"]                 # a gold ring near the tip
    # the robe: a four-pointed star on the tabard, a larger one on the back
    sk = (names == "skirt") & (reg != RI["inside"])
    for a0, z0, Rx, Rz in ((-0.10, 0.200, 0.075, 0.105), (math.pi, 0.150, 0.085, 0.100)):
        X, Z = wrap(a - a0) * 0.25, z - z0
        reg[sk & (np.abs(X / Rx) ** 0.60 + np.abs(Z / Rz) ** 0.60 < 1.0)] = star
    return reg


ARCANE = derive(PLAIN, dict(
    unit="arcane_mage",
    outline="1c1433",
    ramps=dict(
        robe=("4f2d79", "7a2eb5", "9c50d8", "cc5dd4"),
        under=("17141f", "1c1433", "312748", "4b3175"),
        hem=("38195d", "4f2d79", "704698", "8752ae"),
        mantle=("38195d", "4f2d79", "7a2eb5", "cc5dd4"),
        hat=("1c1433", "312748", "4b3175", "704698"),
        band=("7b551c", "b08d3a", "e3c06f", "e3c06f"),
        trim=("7b551c", "b08d3a", "e3c06f", "e3c06f"),
        sash=("1c1433", "312748", "4b3175", "4b3175"),
        rune=("e3c06f", "e3c06f", "e3c06f", "e3c06f"),
        star=("dde3ec", "dde3ec", "dde3ec", "dde3ec"),
        orb=("8700bf", "cc5dd4", "ffb0cd", "dde3ec"),
        orb_dead=("312748", "4b3175", "667080", "667080"),
    ),
    fx=dict(dim2="38195d", dim="8700bf", outer="cc5dd4", mid="c084fc", core="dde3ec"),
    eyes=(("ffb0cd", "cc5dd4"), ("dde3ec", "ffb0cd")),
    new_colours={"c084fc", "9c50d8"},
    hat=dict(
        spine=[(0.000, 0.000, -0.025, 0.160), (0.000, 0.002, 0.050, 0.134), (0.001, 0.004, 0.115, 0.104),
               (0.004, 0.008, 0.176, 0.076), (0.012, 0.014, 0.234, 0.052), (0.030, 0.024, 0.282, 0.034),
               (0.060, 0.038, 0.310, 0.025), (0.094, 0.050, 0.308, 0.021), (0.112, 0.058, 0.282, 0.020)],
        tail_from=0.66,
        notches=[(118, 13, 0.050)],
        band=(0.014, 0.058),
        ornament=(["Gg", "gd"], {"G": ("orb", 2), "g": ("orb", 1), "d": ("orb", 0)}),
    ),
    robe=dict(
        panel=0.30, panel_trim=0.0,
        runes=[-0.95, 0.95, math.pi - 0.62, math.pi, math.pi + 0.62],
        clasp=([".M.", "MSM", ".m."], {"M": ("metal", 2), "m": ("metal", 1), "S": ("fx", "core")}),
    ),
    staff=dict(head=head_arcane),
    regions=[("star", "star", 2.2, 0, 9, False)],
    decals=decals_arcane,
    stamps=[(_arc_glint, ["W"], {"W": ("orb", 3)}, 0.05)]
    + [(_arc_cloth_pt(n_, nu_, deg_, row_), ["S"], {"S": ("fx", "mid")}, 0.03) for n_, nu_, deg_, row_ in _ARC_SPECKS],
    ambient=ambient_arcane, cast=cast_arcane, death=death_arcane,
))


# ============================================================ element: electric (unit "electric_mage")
# The storm-caller: stormcloud slate over a slate-indigo robe, and hard yellow as the only bright colour.
# A tall straight cone of a hat with a thin copper lightning rod and knob for a tip; a copper two-tined fork
# with ball electrodes on a coil-wound staff, the charge sitting in its cradle; tarnished zigzag trim on mantle
# and robe.
_EL_TINE_X, _EL_TINE_Z = 0.080, 0.566          # the fork's ball electrodes, staff space
_EL_BOX = (6, 6, 73, 70)                       # no effect pixel outside this: 6 px to the cell edge, 4 with a double halo


def head_electric():
    """A copper fork: two tines ending in ball electrodes, a ribbed coil wound round the shaft under it; the
    charge sits in the cradle and the spark jumps the gap between the balls. Flat: thin edge-on (e, w)."""
    tines = []
    for sgn in (-1.0, 1.0):
        path = [(0.0, 0.0, 0.328), (sgn * 0.042, 0.0, 0.348), (sgn * 0.074, 0.0, 0.386), (sgn * 0.084, 0.0, 0.436),
                (sgn * 0.082, 0.0, 0.496), (sgn * _EL_TINE_X, 0.0, 0.548)]
        tines.append(sweep_ref(catmull(path, 3), 0.0225, seg=6, ref=(0.0, 1.0, 0.0)))
        tines.append(superellipsoid(0.070, 0.070, 0.070, U=8, V=6, c=(sgn * _EL_TINE_X, 0.0, _EL_TINE_Z)))
    coil = tube([(0.212 + 0.021 * k, r, r) for k, r in enumerate((0.030, 0.045, 0.034, 0.045, 0.034, 0.045, 0.030))], seg=10, sub=1)
    orb = superellipsoid(0.096, 0.096, 0.096, U=12, V=8, c=(0.0, 0.0, 0.458))
    return dict(parts=[("tines", merge(*tines), "copper"), ("coil", coil, "copper"), ("orb", orb, "orb")],
                orb=(0.0, 0.0, 0.458), orb_r=0.048, top=0.602)


def decals_electric(names, rest, attr, reg, a):
    """The lightning rod at the hat's tip; a tarnished zigzag for the mantle's edge and round the robe."""
    tri = lambda n_, ph_=0.0: np.abs(((a * n_ / (2 * math.pi) + ph_) % 1.0) - 0.5) * 2.0       # 0..1 sawtooth round the body
    reg[(names == "tail") & (attr > 0.52)] = RI["copper"]
    ma = names == "mantle"
    reg[ma & (reg == RI["mtrim"])] = RI["mantle"]
    c = 0.70 + 0.20 * tri(9)
    reg[ma & (reg == RI["mantle"]) & (np.abs(attr - c) < 0.065)] = RI["mtrim"]
    sk = (names == "skirt") & (reg == RI["robe"])
    c = 0.66 + 0.13 * tri(11, 0.25)
    reg[sk & (np.abs(attr - c) < 0.036)] = RI["zig"]
    return reg


def _el_clip(x, y):
    x0, y0, x1, y1 = _EL_BOX
    return min(max(x, x0), x1), min(max(y, y0), y1)


def _el_bolt(fx, x0, y0, ang, length, seed=0, tone=None, front=False, amp=1.7, fork=None, fat=0, node=False):
    """A hard-pixel lightning stroke from (x0, y0), `length` px long at screen angle `ang` (degrees, 0 = right,
    90 = up): kinks that alternate sides at uneven steps. fork = (where along it 0..1, degrees off, length share,
    tone) splits a branch off; node = a flash where it lands. -> the end point. Never leaves _EL_BOX."""
    tone = tone or FX.CORE
    ca, sa = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
    n = max(2, int(round(length / 3.6)))
    pts = [(float(x0), float(y0))]
    for i in range(1, n):
        t = (i + 0.5 * (hash1(seed * 13 + i) - 0.5)) / n
        s = (1 if (i + seed) % 2 else -1) * amp * (0.65 + 0.7 * hash1(seed * 5 + i * 3))
        pts.append((x0 + ca * length * t - sa * s, y0 + sa * length * t + ca * s))
    pts.append((x0 + ca * length, y0 + sa * length))
    pts = [_el_clip(*p) for p in pts]
    steep = abs(sa) > abs(ca)
    for k, ((ax_, ay_), (bx_, by_)) in enumerate(zip(pts[:-1], pts[1:])):
        fx.line(ax_, ay_, bx_, by_, tone, front)
        if k < fat:                                   # the root of a stroke is two pixels thick
            fx.line(ax_ + steep, ay_ + (not steep), bx_ + steep, by_ + (not steep), tone, front)
    if fork:
        at, off, share, ftone = fork
        k = min(max(1, int(round(at * n))), n - 1)
        _el_bolt(fx, pts[k][0], pts[k][1], ang + off, length * share, seed + 3, ftone or tone, front, amp * 0.8)
    if node:
        ex, ey = _el_clip(pts[-1][0], pts[-1][1])
        ex, ey = min(max(int(round(ex)), _EL_BOX[0] + 1), _EL_BOX[2] - 1), min(max(int(round(ey)), _EL_BOX[1] + 1), _EL_BOX[3] - 1)
        fx.sparkle(ex, ey, 1, front)
    return pts[-1]


def _el_gap(P):
    """The two ball electrodes and the middle of the gap, as pixels (left one first)."""
    l = FX.at(xform(P["RS"], (-_EL_TINE_X, 0.0, _EL_TINE_Z)) + P["slide"])
    r = FX.at(xform(P["RS"], (_EL_TINE_X, 0.0, _EL_TINE_Z)) + P["slide"])
    if l[0] > r[0]:
        l, r = r, l
    return l, r, ((l[0] + r[0]) // 2, (l[1] + r[1]) // 2)


def _el_crawl(fx, x, y, shape, tone, flip=1, tail=None):
    """A few pixels of arc crawling over the cloth, in front of the figure; tail = the tone of its first pixel."""
    for k, (dx, dy) in enumerate(shape):
        fx.px(x + flip * dx, y + dy, tail if tail and k == 0 else tone, front=True)


_EL_ARC_A = ((0, 0), (1, -1), (2, -1), (3, 0), (4, -1), (5, -2))  # a crawl of arc, and where it has got to a frame later
_EL_ARC_B = ((3, 0), (4, -1), (5, -2), (6, -2), (7, -1))
_EL_ARC_V = ((0, 0), (1, 1), (1, 2), (0, 3), (1, 4), (2, 5))      # the same, running down the cloth
_EL_ARC_W = ((0, 3), (1, 4), (2, 5), (2, 6), (3, 7))


def _el_body_px(P, C, a_off, v):
    """A pixel on the robe's skirt, a_off radians round from the side that faces the camera, v down it (0..1)."""
    a = -math.radians(C["view"]) + a_off
    p = np.array(skirt_fn((a / (2 * math.pi)) % 1.0, v))
    return FX.at(xform(R4(rot("z", C["view"])), p) + (0.0, 0.0, C["b"][2] * 0.5) + P["slide"])


def _el_hat_px(P, C, t):
    """A pixel on the crown, on the side that faces the camera, t of the way up the spine."""
    k = int(round(t * (len(SPINE) - 1)))
    a = -math.radians(C["view"])
    return FX.at(xform(P["RH"], SPINE[k] + 0.8 * SPINE_R[k] * np.array([math.sin(a), -math.cos(a), 0.0])) + P["slide"])


def _el_side(C):
    """The staff's side of the picture: -1 left (s, se, sw, w), +1 right (e, ne, n, nw)."""
    return -1 if C["view"] in (0, 45, 270, 315) else 1


def _el_spark(fx, l, r, g, f):
    """The spark that jumps the gap: an arch from ball to ball (f = 0 fresh, 1 breaking up). Edge-on, when
    the two balls stand in line, it stands over them instead."""
    wide = r[0] - l[0]
    top = min(l[1], r[1])
    if wide >= 4:
        ys = (-2, -3, -4, -3, -4, -3, -2, -3) if f == 0 else (-3, -4, None, None, -5, -3, None, -2)
        for i, x in enumerate(range(l[0], r[0] + 1)):
            dy = ys[(i * len(ys)) // (wide + 1)]
            if dy is not None:
                fx.px(x, top + dy, FX.CORE if f == 0 else FX.MID, front=True)
    else:
        for i, dy in enumerate((-3, -4, -5, -6) if f == 0 else (-5, -7)):
            fx.px(g[0] + (i % 2), top + dy, FX.CORE if f == 0 else FX.MID, front=True)


def ambient_electric(fx, P, C):
    """The loop of 8: the spark jumps the fork's gap (1, 2), an arc crawls down the robe (4, 5), another over
    the hat (6, 7). Frame 0 is clean: it is the still, and the first and last frame of the cast."""
    if not C["calm"] or C["orb"] <= 0:
        return
    f = C["f"] % 8
    l, r, g = _el_gap(P)
    if f in (1, 2):
        _el_spark(fx, l, r, g, f - 1)
    side = _el_side(C)                                 # away from the staff's side of the picture
    if f in (4, 5):
        x, y = _el_body_px(P, C, -0.50, 0.14)
        _el_crawl(fx, x, y, _EL_ARC_V if f == 4 else _EL_ARC_W, FX.CORE if f == 4 else FX.MID, tail=FX.MID if f == 4 else FX.OUTER)
    if f in (6, 7):
        x, y = _el_hat_px(P, C, 0.33)
        _el_crawl(fx, x - 3 * side, y + 1, _EL_ARC_A if f == 6 else _EL_ARC_B, FX.CORE if f == 6 else FX.MID, flip=side,
                  tail=FX.MID if f == 6 else FX.OUTER)


# the cast's strokes, by view: (degrees, length px, fork) -- the first is the great one. They leap up and out,
# away from the body, and towards where he faces wherever that is open sky (e, ne, n).
_EL_CAST = {
    0: ((62, 19, (0.45, 52, 0.50, None)), (140, 9, (0.50, -55, 0.50, None)), (212, 6, None), (-20, 7, None)),
    45: ((60, 21, (0.45, 50, 0.50, None)), (138, 12, (0.55, -50, 0.50, None)), (200, 8, None), (-25, 6, None)),
    90: ((28, 18, (0.45, 52, 0.55, None)), (108, 13, (0.50, 45, 0.50, None)), (-38, 8, None), (150, 6, None)),
    135: ((48, 19, (0.45, 52, 0.50, None)), (118, 13, (0.55, 45, 0.50, None)), (-15, 8, None), (200, 5, None)),
    180: ((124, 18, (0.45, -54, 0.50, None)), (35, 9, (0.50, 50, 0.50, None)), (-30, 7, None), (165, 7, None)),
    # the true left-facing views. The staff is on the far side of him, so the fork stands some 6 px higher in the
    # picture than in the five above and there is less sky over it: the strokes leap OUT more than up (none
    # rises more than 12 px, or _EL_BOX would flatten it against the top of the cell).
    225: ((150, 19, (0.45, -36, 0.45, None)), (42, 11, (0.50, 42, 0.50, None)), (-25, 7, None), (182, 6, None)),
    270: ((160, 17, (0.45, -45, 0.50, None)), (68, 12, (0.50, -42, 0.50, None)), (215, 8, None), (22, 6, None)),
    315: ((152, 19, (0.45, -38, 0.45, None)), (40, 12, (0.55, 42, 0.45, None)), (205, 8, None), (-22, 6, None)),
}


def cast_electric(fx, P, C):
    """The charge gathers on the fork (1, 2); on the hit (3) forked bolts leap from the gap; the great one
    strikes again, thinner (4), and what is left crackles away (5)."""
    f = C["f"]
    l, r, g = _el_gap(P)
    strokes = _EL_CAST[C["view"]]
    side = _el_side(C)
    if f == 1:                                         # the first threads of charge find the electrodes
        fx.px(l[0] - 2, l[1] - 2, FX.OUTER)
        fx.px(l[0] - 3, l[1] - 3, FX.OUTER)
        fx.px(r[0] + 2, r[1] - 3, FX.OUTER)
        fx.px(g[0], min(l[1], r[1]) - 4, FX.MID)
    elif f == 2:                                       # the gap is alight, arcs reach in from the air
        fx.halo = 1
        _el_spark(fx, l, r, g, 0)
        for k, (ang, ln, _) in enumerate(strokes[:3]):
            a_ = math.radians(ang)
            _el_bolt(fx, g[0] + 7 * math.cos(a_), g[1] - 7 * math.sin(a_), ang + 180, 4.5, seed=k + 20, tone=FX.MID, amp=1.2)
    elif C["burst"] > 0:                               # the hit
        fx.halo = 2
        fx.disc(g[0] + 0.5, g[1] + 0.5, 3.0, FX.CORE)
        for k, (ang, ln, fork) in enumerate(strokes):
            end = _el_bolt(fx, g[0], g[1], ang, ln, seed=k, tone=FX.CORE if k < 2 else FX.MID,
                           fork=(fork[0], fork[1], fork[2], FX.MID if k else FX.CORE) if fork else None, fat=2 if k == 0 else 0,
                           node=k == 0)
            if k == 0:                                 # the chain: where it lands it leaps on, another way
                _el_bolt(fx, end[0], end[1], ang - 78 * side * (1 if C["view"] not in (180, 225) else -1), 6.5, seed=5, tone=FX.MID, amp=1.3)
        x, y = _el_hat_px(P, C, 0.33)                  # ... and he is alive with it
        _el_crawl(fx, x - 3 * side, y + 1, _EL_ARC_A, FX.CORE, flip=side, tail=FX.MID)
        x, y = _el_body_px(P, C, -0.50, 0.14)
        _el_crawl(fx, x, y, _EL_ARC_V, FX.CORE, tail=FX.MID)
    elif C["sparks"] > 0:
        late = C["sparks"] > 1.5
        ang, ln, fork = strokes[0]
        if not late:                                   # the second stroke down the same channel: thinner, forking the other way
            fx.halo = 1
            _el_bolt(fx, g[0], g[1], ang - 6, ln * 0.95, seed=9, tone=FX.MID, fork=(0.6, -fork[1] * 0.8, 0.45, FX.OUTER))
            a2, l2, _ = strokes[1]
            _el_bolt(fx, g[0], g[1], a2 + 9, l2 * 0.7, seed=12, tone=FX.OUTER, amp=1.3)
            fx.disc(g[0] + 0.5, g[1] + 0.5, 1.8, FX.CORE)
            x, y = _el_hat_px(P, C, 0.33)
            _el_crawl(fx, x - 3 * side, y + 1, _EL_ARC_B, FX.MID, flip=side, tail=FX.OUTER)
        else:                                          # what is left of it: broken ends, drifting out
            for k, (a_, l_, _) in enumerate(strokes[:2]):
                ar = math.radians(a_ - 4)
                x0, y0 = g[0] + 0.60 * l_ * math.cos(ar), g[1] - 0.60 * l_ * math.sin(ar)
                _el_bolt(fx, x0, y0, a_ - 4, l_ * 0.36, seed=k + 31, tone=FX.OUTER, amp=1.2)
                fx.px(*_el_clip(g[0] + 1.08 * l_ * math.cos(ar), g[1] - 1.08 * l_ * math.sin(ar)), FX.MID)
            fx.px(g[0], min(l[1], r[1]) - 3, FX.MID)


def _el_staff(fx, P, z0, z1, tone, head):
    """An arc running down the shaft from z0 to z1 (staff space), kinking from side to side of it; head = the
    tone of its leading end."""
    a, b = FX.at(xform(P["RS"], (0.0, 0.0, z0)) + P["slide"]), FX.at(xform(P["RS"], (0.0, 0.0, z1)) + P["slide"])
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1))
    flat_ = abs(b[0] - a[0]) > abs(b[1] - a[1])
    for i in range(n + 1):
        k = (1, 1, 0, -1, -1, 0)[i % 6]
        x, y = round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)
        fx.px(x + (0 if flat_ else k), y + (k if flat_ else 0), head if i >= n - 1 else tone, front=True)


def channels_electric(C, anim, f, view_deg):
    """Not a pose: the cast's light on him is hard yellow, so less of the cloth takes it than takes the plain mage's lilac."""
    if anim == "attack":
        C["glow"] = min(C["glow"], 0.20 + 0.72 * (C["glow"] - 0.20))
    return C


def death_electric(fx, P, C):
    """The charge has nowhere to go: a last discharge arcs from the fork over him (1) and runs to ground down his
    robe (2); the fork is dark from 3, and what is left crawls off him (3, 4). 5, 6, 7: nothing."""
    i = C["f"]
    l, r, g = _el_gap(P)
    tx, ty = fx.at(P["tip"])
    cx, cy = fx.at(P["chest"])
    side = _el_side(C)                                 # the staff's side of the picture: -1 left, +1 right
    if i == 1:
        fx.halo = 1
        fx.disc(g[0] + 0.5, g[1] + 0.5, 2.2, FX.CORE)
        # from the gap up and over the hat's rod, and down the far side of him
        hy = fx.at(xform(P["RH"], HAT_C) + P["slide"])[1]
        apex = (tx, min(ty, hy - 10) - 5)
        far = (cx - side * 15, cy + 6)
        for (x0, y0), (x1, y1), sd in ((g, apex, 1), (apex, far, 2)):
            ang = math.degrees(math.atan2(-(y1 - y0), x1 - x0))
            _el_bolt(fx, x0, y0, ang, math.hypot(x1 - x0, y1 - y0), seed=sd, tone=FX.CORE, amp=2.0,
                     fork=(0.55, 40 * side, 0.4, FX.MID) if sd == 2 else None)
        fx.line(tx, ty - 1, tx, apex[1], FX.CORE)      # it takes the rod on the way
        _el_crawl(fx, cx - 2, cy - 1, _EL_ARC_A, FX.CORE)
    elif i == 2:                                       # it goes to ground: down the staff, and through him
        fx.halo = 1
        _el_bolt(fx, g[0], g[1], 90 + 30 * side, 5, seed=4, tone=FX.MID, amp=1.2)
        _el_staff(fx, P, 0.20, -0.14, FX.MID, FX.CORE)
        _el_crawl(fx, cx - 4, cy - 2, _EL_ARC_V, FX.CORE, tail=FX.MID)
        _el_crawl(fx, cx + 4, cy + 4, _EL_ARC_V, FX.CORE, flip=-1, tail=FX.MID)
        _el_crawl(fx, tx - 2, ty + 5, _EL_ARC_A, FX.MID)
    elif i == 3:                                       # the fork is dark; the last of it runs out at the staff's foot
        _el_staff(fx, P, -0.20, -0.47, FX.OUTER, FX.MID)
        x, y = fx.at(xform(P["RS"], (0.0, 0.0, -0.49)) + P["slide"])
        for dx, dy, t_ in ((-2, 0, FX.MID), (2, -1, FX.MID), (-3, -2, FX.OUTER), (3, 1, FX.OUTER)):
            fx.px(x + dx, min(y + dy, BOT_ROW - 1), t_)
        _el_crawl(fx, cx - 2, cy + 2, _EL_ARC_B, FX.MID)
    elif i == 4:
        _el_crawl(fx, cx + 1, cy + 1, ((0, 0), (1, -1), (2, -1)), FX.OUTER)


ELECTRIC = derive(PLAIN, dict(
    unit="electric_mage",
    outline="121832",
    ramps=dict(
        wood=("17141f", "3a2718", "5d3b2e", "5d3b2e"),
        robe=("1b2d4d", "313b7b", "575d70", "8395a0"),
        under=("121832", "1a1631", "1b2d4d", "313b7b"),
        hem=("1a1631", "1b2d4d", "313b7b", "575d70"),
        mantle=("262f36", "364356", "545e6d", "8395a0"),
        hat=("262f36", "364356", "545e6d", "8395a0"),
        patch=("262f36", "262f36", "364356", "545e6d"),
        band=("a89200", "d9c46e", "fde047", "fde047"),
        trim=("715b00", "a89200", "d9c46e", "d9c46e"),
        zig=("715b00", "a89200", "d9c46e", "d9c46e"),
        sash=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        rune=("d07842", "d07842", "d07842", "d07842"),
        hair=("545e6d", "8395a0", "b4bdc9", "b4bdc9"),
        metal=("715b00", "a89200", "d9c46e", "d9c46e"),
        copper=("69300a", "a05a2b", "d07842", "d07842"),
        orb=("d9c46e", "fde047", "fff7cc", "fff7cc"),
        orb_dead=("262f36", "364356", "545e6d", "545e6d"),
    ),
    fx=dict(dim2="313b7b", dim="a89200", outer="d9c46e", mid="fde047", core="fff7cc"),
    eyes=(("fff7cc", "fde047"), ("fff7cc", "fff7cc")),
    new_colours={"fde047", "fff7cc"},            # the unit's accent (units.ts) and its spark's core (sprites.ts)
    hat=dict(
        # a straight, concave cone; then a rod 1 px thick and a knob (decals_electric paints both copper). The
        # hat's height is capped by the corpse: it lands tipped over beside the fork and both widen the same side.
        spine=[(0.000, 0.000, -0.025, 0.160), (0.000, 0.002, 0.048, 0.138), (-0.002, 0.003, 0.098, 0.104),
               (-0.005, 0.003, 0.132, 0.070), (-0.008, 0.004, 0.172, 0.047), (-0.009, 0.004, 0.206, 0.030),
               (-0.009, 0.004, 0.226, 0.0150), (-0.009, 0.004, 0.258, 0.0150), (-0.009, 0.004, 0.290, 0.0150),
               (-0.009, 0.004, 0.295, 0.030), (-0.009, 0.004, 0.313, 0.034), (-0.009, 0.004, 0.334, 0.022)],
        tail_from=0.545, notches=[(150, 12, 0.045), (-72, 9, 0.028)],
        ornament=(["CC", "cc"], {"C": ("copper", 2), "c": ("copper", 1)}),
    ),
    robe=dict(
        clasp=(["CG", "cC"], {"C": ("copper", 2), "c": ("copper", 1), "G": ("fx", "mid")}),
    ),
    staff=dict(head=head_electric),
    regions=[("copper", "copper", 1.5, -0.10, 0.50, False), ("zig", "zig", 1.6, -0.20, 0.62, False)],
    decals=decals_electric, channels=channels_electric,
    ambient=ambient_electric, cast=cast_electric, death=death_electric,
))

ELEMENTS = {"plain": PLAIN, "fire": FIRE, "ice": ICE, "arcane": ARCANE, "electric": ELECTRIC}

# ##########################################################################################
# ##                                                                                      ##
# ##                   E N D   O F   T H E   P E R - E L E M E N T   B L O C K            ##
# ##                                                                                      ##
# ##    Below: THE SHARED MAGE. One body, one rig, one set of poses for all five.         ##
# ##    Do not change it for the sake of one element.                                     ##
# ##                                                                                      ##
# ##########################################################################################

if ELEMENT not in ELEMENTS:
    raise SystemExit(f"[mage] unknown --element {ELEMENT!r}: one of {', '.join(ELEMENTS)}")
EL = ELEMENTS[ELEMENT]
UNIT = EL["unit"]
TAG = f"[{UNIT}]"

HERE = os.path.dirname(os.path.abspath(__file__))


# ---- THE FAMILY'S LOCK. A fingerprint of everything in this file that is NOT one of the four element
# sections (fire, ice, arcane, electric): the header, the plain mage -- which the others inherit -- and the
# shared mage. It is kept in SHARED.lock; a run with a different fingerprint stops before it writes anything.
def shared_fingerprint():
    import hashlib
    import re
    src = open(os.path.abspath(__file__), encoding="utf-8").read().replace("\r\n", "\n")
    a = re.search(r"\n# =+ element: fire ", src).start()
    b = src.index("\nELEMENTS = {")
    text = "\n".join(line.rstrip() for line in (src[:a] + src[b:]).split("\n"))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


LOCK = os.path.join(HERE, "SHARED.lock")
FINGERPRINT = shared_fingerprint()
if "--relock" in ARGV or not os.path.exists(LOCK):
    with open(LOCK, "w") as fh:
        fh.write(FINGERPRINT + "\n")
    print(f"[mage] SHARED.lock <- {FINGERPRINT} (re-render all five elements after a change to the shared part)")
elif open(LOCK).read().strip() != FINGERPRINT:
    raise SystemExit(f"[mage] STOP: the shared part of mage.py has changed (SHARED.lock {open(LOCK).read().strip()}, "
                     f"this file {FINGERPRINT}).\n  The shared part is everything outside the fire / ice / arcane / "
                     "electric sections: the header, the plain mage and all that follows the per-element block.\n"
                     "  An element agent edits only its own section: undo the other change.\n  If the change is "
                     "meant for the whole family: pass --relock once, then re-render all five elements.")
else:
    print(f"[mage] shared part unchanged ({FINGERPRINT})")
FAMILY_OUT = os.path.join(HERE, "out")
OUT = os.path.abspath(arg("--out", os.path.join(FAMILY_OUT, UNIT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
VIEWS = os.path.join(OUT, "_views")
QUICK = "--quick" in ARGV
BG_SAND, BG_DARK = "b39a6e", "3a3a40"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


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


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg), np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def family_sheet():
    """mages/out/family.png: the five se stills on one ground line, the five ne stills below; 4x, dark and sand."""
    rows = []
    for d in ("se", "ne"):
        cells_ = []
        for e in ("plain", "fire", "ice", "arcane", "electric"):
            p = os.path.join(FAMILY_OUT, ELEMENTS[e]["unit"], f"{ELEMENTS[e]['unit']}_{d}.png")
            cells_.append(load_rgba(p)[14:78, 10:74] if os.path.exists(p) else np.zeros((64, 64, 4), np.uint8))
        rows.append(cells_)
    sheet = np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in r], 1) for bg in (BG_DARK, BG_SAND) for r in rows], 0)
    save_rgba(os.path.join(FAMILY_OUT, "family.png"), sheet)
    print("[mage] wrote", os.path.join(FAMILY_OUT, "family.png"))
    # family_left.png: the three true left-facing stills (sw, w, nw) of the five, a row a view
    rows = []
    for d in ("sw", "w", "nw"):
        cells_ = []
        for e in ("plain", "fire", "ice", "arcane", "electric"):
            p = os.path.join(FAMILY_OUT, ELEMENTS[e]["unit"], f"{ELEMENTS[e]['unit']}_{d}.png")
            cells_.append(load_rgba(p)[6:78, 8:72] if os.path.exists(p) else np.zeros((72, 64, 4), np.uint8))
        rows.append(cells_)
    sheet = np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in r], 1) for bg in (BG_DARK, BG_SAND) for r in rows], 0)
    save_rgba(os.path.join(FAMILY_OUT, "family_left.png"), sheet)
    print("[mage] wrote", os.path.join(FAMILY_OUT, "family_left.png"))


if "--family" in ARGV:
    family_sheet()
    sys.exit(0)

os.makedirs(VIEWS, exist_ok=True)

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
BOT_ROW = 72              # the feet: the lowest pixel row of every still
S_PX = 42.0               # THE FAMILY'S SCALE, sprite pixels per model unit. Fixed: never fitted to one element.
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)  # measured off the roster (halo, hat brims): 20-30 deg
# All eight directions are rendered for real: a mirror image would put the staff in his LEFT hand.
# (The three left-facing views come last, so that the other five are computed exactly as they always were.)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}                # west name -> the east view it is flipped from: none
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right

# ------------------------------------------------------------------ palette ---
# Every colour comes from the element's table; nothing else can reach a cell.
PAL = []


def ci(h):
    h = h.lstrip("#").lower()
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


RAMPS = {k: tuple(v) for k, v in EL["ramps"].items()}
C_OUT = ci(EL["outline"])
C_FX = [-1] + [ci(EL["fx"][k]) for k in ("dim2", "dim", "outer", "mid", "core")]     # by FX tone
C_EYE = [[ci(c) for c in pair] for pair in EL["eyes"]]

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("robe", "robe", 1.0, -0.12, 0.80, True),
    ("sleeve", "robe", 1.0, -0.20, 0.80, True),
    ("under", "under", 1.0, -0.20, 0.80, False),
    ("ptrim", "trim", 1.1, -0.30, 0.70, False),
    ("hem", "hem", 1.0, -0.20, 0.84, True),
    ("cuff", "mantle", 1.2, -0.30, 0.60, False),
    ("mantle", "mantle", 1.0, -0.20, 0.80, True),
    ("mtrim", "trim", 1.3, -0.30, 0.60, False),
    ("collar", "mantle", 1.0, -0.25, 0.62, True),
    ("hat", "hat", 1.0, -0.15, 0.78, True),
    ("brim", "hat", 1.0, -0.30, 0.56, True),
    ("hatin", "hatin", 0.9, 0, 9, False),
    ("patch", "patch", 1.0, -0.15, 0.78, False),
    ("band", "band", 1.3, -0.20, 0.55, False),
    ("void", "void", 0.9, 0, 9, False),
    ("beard", "void", 0.9, 0, 9, False),          # in the hat's shadow it is the void; bare-headed, a white beard
    ("inside", "inside", 0.8, 0, 9, False),
    ("hair", "hair", 1.1, -0.15, 0.55, False),
    ("hand", "skin", 1.5, -0.40, 0.45, False),
    ("wood", "wood", 1.4, 0.00, 0.60, False),
    ("metal", "metal", 1.5, -0.10, 0.50, False),
    ("orb", "orb", 1.3, -0.30, 0.50, False),
    ("orb_dead", "orb_dead", 1.3, -0.30, 0.50, False),
    ("sash", "sash", 1.1, -0.10, 0.62, False),
    ("rune", "rune", 2.2, 0, 9, False),
    ("leather", "leather", 1.2, 0.00, 0.60, False),
    ("strap", "leather", 1.3, -0.10, 0.62, False),
    ("paper", "paper", 1.3, -0.10, 0.55, False),
    ("boot", "boot", 1.0, 0.05, 0.70, False),
] + list(EL["regions"])
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS], dtype=float)
REG_T1 = np.array([r[4] for r in REGIONS], dtype=float)
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([len(set(RAMPS[r[1]])) == 1 for r in REGIONS])


def colour_of(spec):
    """A colour named in an element table: "rrggbb", (ramp, tone) or ("fx", name)."""
    if isinstance(spec, str):
        return ci(spec)
    if spec[0] == "fx":
        return ci(EL["fx"][spec[1]])
    return ci(RAMPS[spec[0]][spec[1]])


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


def unitv(v):
    v = np.array(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-9)


def sweep_ref(path, radius, seg=10, ref=(1.0, 0.0, 0.0), caps=(True, True)):
    """A round section swept along `path`; `ref` (never parallel to the path) fixes the rings' twist.
    radius: a number, a list (one a point) or a function of 0..1."""
    path = [np.array(p, dtype=float) for p in path]
    ref = np.array(ref, dtype=float)
    rings, n = [], len(path)
    for i, p in enumerate(path):
        t = unitv(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
        side = unitv(ref - t * float(ref @ t))
        nrm = np.cross(t, side)
        r = radius(i / (n - 1)) if callable(radius) else (radius[i] if hasattr(radius, "__len__") else radius)
        rings.append([tuple(p + side * (r * math.cos(2 * math.pi * k / seg)) + nrm * (r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    return loft(rings, caps)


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


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest, F tris, rf, rb (region per tri: front / back face), group, smooth, caster, attr, follow)
GROUPS = ["", "skirt", "torso", "sash", "mantle", "collar", "head", "hat", "hat_tail", "arm_r", "arm_l", "hand_r", "hand_l", "staff",
          "orb", "case", "pouch", "foot_l", "foot_r", "x_torso", "x_head", "x_staff"]


def part(name, geo, front, back=None, group="torso", smooth=True, caster=True, center=None, attr=None, follow=None):
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    # outward winding: away from `center` (a point, a function of the face centre, or None = the part's centroid)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fc = V[F].mean(1)
    if callable(center):
        c = np.array([center(p) for p in fc])
    else:
        c = V.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front]) if isinstance(front, str) else np.asarray(front)
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster,
             attr=np.zeros(len(V)) if attr is None else np.asarray(attr, dtype=float), follow=follow or name)
    PARTS.append(p)
    return p


def axis_center(p):
    return (0.0, 0.0, p[2])


# --- proportions: the roster's build -- short and stout, no neck, no visible legs. The body
# stands as high as the current mage's; the hat goes on top of that.
Z_WAIST = 0.385
NECK = np.array([0.0, -0.010, 0.600])
SHO = np.array([0.196, 0.0, 0.560])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.195
HEAD_C = np.array([0.0, -0.010, 0.758])
HEAD_R = 0.155
HAT_C = np.array([0.0, -0.004, 0.842])  # the brim's centre: the hat sits back on the head, so the face shows under it
STAFF_BELOW = 0.50                      # grip -> the staff's foot
SHAFT_TOP = 0.335                       # grip -> where the staff's head begins
HUNCH = 4.0                             # degrees the torso leans forward at rest

# ---- skirt: a bell of cloth, worn at the hem, shorter in front so the boots show
SK_NU, SK_NV = 96, 14


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    z = 0.006 + 0.008 * hash1(int((d + 180) / 9)) + 0.046 * math.exp(-((d / 50.0) ** 2))
    for c, w, dep in EL["robe"]["hem"]:
        dd = abs((d - c + 180) % 360 - 180)
        z = max(z, dep * max(0.0, 1.0 - dd / w))
    return z


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = 0.186 + 0.106 * v ** 0.85
    ry = 0.160 + 0.096 * v ** 0.85
    fold = 1.0 + (0.008 + 0.078 * v) * math.cos(7 * a + 0.6) + 0.024 * v * math.cos(12 * a + 2.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])
P_SKIRT = part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center, attr=SK_V)
# what the camera sees up the robe once he is down: the inner robe, not a black hole
part("floor", superellipsoid(0.50, 0.44, 0.03, U=20, V=4, c=(0.0, 0.0, 0.085)), "under", group="skirt", caster=False)

# ---- torso, the sash round the waist
part("torso", tube([(0.330, 0.186, 0.160), (0.420, 0.193, 0.164), (0.520, 0.197, 0.164), (0.575, 0.172, 0.146),
                    (0.600, 0.104, 0.094)], seg=28), "robe", group="torso")
part("sash", tube([(0.330, 0.205, 0.178), (0.352, 0.219, 0.191), (0.385, 0.219, 0.191), (0.404, 0.203, 0.176)], seg=32, sub=1,
                  caps=(False, False)), "sash", group="sash", center=axis_center)
SASH_Z = 0.368

# ---- mantle: a short shoulder cape with a worn edge, longer down the back
MA_NU, MA_NV = 72, 9


def _mrag(a):
    d = (math.degrees(a) + 180) % 360 - 180
    r = 0.06 * hash1(int((d + 180) / 12) + 31)
    for c, w, dep in ((-118, 12, 0.22), (-40, 9, 0.14), (34, 10, 0.20), (96, 10, 0.16), (150, 11, 0.24), (-164, 9, 0.16)):
        dd = abs((d - c + 180) % 360 - 180)
        r = max(r, dep * max(0.0, 1.0 - dd / w))
    return r


def mantle_fn(u, v):
    a = 2 * math.pi * u
    vv = v * (1.0 - _mrag(a) * 0.55)
    back = math.exp(-(((a - math.pi) / 0.80) ** 2))
    front = math.exp(-((min(a, 2 * math.pi - a) / 0.95) ** 2))      # shorter in front: robe shows between it and the sash
    z = 0.650 - (0.165 - 0.040 * front + 0.220 * back) * vv ** 1.45
    s = math.sin(min(vv * (1.0 + 0.10 * back), 1.0) * math.pi / 2) ** 0.80
    rx = 0.122 + (0.266 - 0.122) * s
    ry = 0.110 + (0.208 - 0.020 * front + 0.022 * back - 0.110) * s
    fold = 1.0 + 0.040 * vv * math.cos(6 * a + 1.0)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.008, z)


MA_V = np.array([j / MA_NV for j in range(MA_NV + 1) for _ in range(MA_NU)])
MA_A = np.array([2 * math.pi * (i / MA_NU) for _ in range(MA_NV + 1) for i in range(MA_NU)])
P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "inside", group="mantle", center=axis_center, attr=MA_V)


def mantle_at(z, a):
    """Point on the mantle's rest surface at height z, angle a (0 = front)."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if mantle_fn(a / (2 * math.pi) % 1.0, mid)[2] > z:
            lo = mid
        else:
            hi = mid
    return np.array(mantle_fn(a / (2 * math.pi) % 1.0, 0.5 * (lo + hi)))


CLASP = mantle_at(0.560, -0.10) + (0.0, -0.012, 0.0)
# a rolled collar: the scarf the head sits in
_col = tube([(0.550, 0.146, 0.132), (0.590, 0.166, 0.150), (0.625, 0.152, 0.138), (0.645, 0.116, 0.106)], seg=24)
_col = ([(x, y, z + 0.26 * y * max(0.0, (z - 0.55) / 0.095)) for x, y, z in _col[0]], _col[1])     # it dips in front, under the chin
part("collar", _col, "collar", group="collar", follow="torso")

# ---- head: the face is lost in the hat's shadow; grey hair shows behind
P_HEAD = part("head", superellipsoid(2 * HEAD_R, 2 * HEAD_R, 2 * HEAD_R, U=24, V=14, c=tuple(HEAD_C)), "hair", group="head")
_V, _F = P_HEAD["V"], P_HEAD["F"]
_n = np.cross(_V[_F[:, 1]] - _V[_F[:, 0]], _V[_F[:, 2]] - _V[_F[:, 0]])
_n /= np.maximum(np.linalg.norm(_n, axis=1, keepdims=True), 1e-9)
P_HEAD["rf"][(_n @ unitv((0.0, -1.0, -0.10))) > 0.05] = RI["void"]
EYE_L, EYE_R = HEAD_C + (0.064, -0.138, -0.034), HEAD_C + (-0.064, -0.138, -0.034)
# the hair gathered at the nape
part("nape", superellipsoid(0.250, 0.170, 0.200, U=14, V=8, c=(0.0, 0.105, 0.685)), "hair", group="head", follow="head")

# ---- the hat: a worn brim and a crown that folds over backwards -- the same way in every view
HAT = EL["hat"]
BR_NU, BR_NV = 64, 5


def brim_fn(u, v):
    a = 2 * math.pi * u
    d = (math.degrees(a) + 180) % 360 - 180
    R = HAT["brim_r"] * (1.0 + 0.035 * math.cos(3 * a + 1.0) + 0.020 * math.cos(5 * a + 0.4))
    for c, w, dep in HAT["notches"]:
        dd = abs((d - c + 180) % 360 - 180)
        R -= dep * max(0.0, 1.0 - dd / w)
    r = 0.100 + (R - 0.100) * v
    z = (HAT_C[2] + HAT["tilt"] * math.cos(a) * (r / 0.26)
         - HAT["droop"] * v ** 2 * (0.5 - 0.5 * math.cos(a)) * (1.0 + 0.6 * math.sin(2 * a + 0.5)) + 0.008 * v * math.sin(4 * a + 0.7))
    return (HAT_C[0] + r * math.sin(a), HAT_C[1] - r * math.cos(a), z)


part("brim", band(brim_fn, BR_NU, BR_NV), "brim", "hatin", group="hat", center=(0.0, 0.0, 0.2), follow="hat",
     attr=[j / BR_NV for j in range(BR_NV + 1) for _ in range(BR_NU)])
_sp = catmull(HAT["spine"], 5)
SPINE = np.array([(HAT_C[0] + x, HAT_C[1] + y, HAT_C[2] + z) for x, y, z, r in _sp])
SPINE_R = [r for x, y, z, r in _sp]
CR_SEG = 16
_spine_c = lambda p: SPINE[int(np.argmin(((SPINE - np.asarray(p)) ** 2).sum(1)))]
_ks = next(i for i in range(len(SPINE)) if i / (len(SPINE) - 1) >= HAT["tail_from"])
_ct = [i / (len(SPINE) - 1) for i in range(len(SPINE))]
part("crown", sweep_ref(SPINE[:_ks + 1], SPINE_R[:_ks + 1], seg=CR_SEG, caps=(False, False)), "hat", group="hat", center=_spine_c,
     follow="hat", attr=[t for t in _ct[:_ks + 1] for _ in range(CR_SEG)])
# the tail of the crown is a part of its own, so that where it hangs in front of the hat a line is drawn round it
part("tail", sweep_ref(SPINE[_ks:], SPINE_R[_ks:], seg=CR_SEG, caps=(False, True)), "hat", group="hat_tail", center=_spine_c,
     follow="hat", attr=[t for t in _ct[_ks:] for _ in range(CR_SEG)] + [1.0])
_bi = [i for i in range(len(SPINE)) if HAT["band"][0] <= SPINE[i][2] - HAT_C[2] <= HAT["band"][1]]
_bi = list(range(max(_bi[0] - 1, 0), min(_bi[-1] + 2, len(SPINE))))
part("band", sweep_ref(SPINE[_bi], [SPINE_R[i] + 0.012 for i in _bi], seg=CR_SEG, caps=(False, False)), "band", group="hat",
     center=_spine_c, follow="hat")
_orn_a = math.radians(-38.0)                # the hat's ornament sits front-right on the band: seen in s, se and e
_bz = 0.5 * (HAT["band"][0] + HAT["band"][1])
_bk = int(np.argmin(np.abs(SPINE[:, 2] - HAT_C[2] - _bz)))
ORNAMENT = SPINE[_bk] + (SPINE_R[_bk] + 0.016) * np.array([math.sin(_orn_a), -math.cos(_orn_a), 0.0])
ORN_N = np.array([math.sin(_orn_a), -math.cos(_orn_a), 0.0])
HAT_TIP = SPINE[-1]

# ---- sleeves (built hanging down -Z from the shoulder) and hands
_sleeve = tube([(0.036, 0.062, 0.062), (-0.010, 0.092, 0.092), (-0.085, 0.090, 0.092), (-0.140, 0.100, 0.106),
                (-0.196, 0.122, 0.130)], seg=20, caps=(True, False))
part("arm_r", _sleeve, "sleeve", "under", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "under", group="arm_l", center=axis_center, caster=False)
_hand = superellipsoid(0.098, 0.098, 0.108, 0.85, 0.85, U=12, V=8)
part("hand_r", _hand, "hand", group="hand_r", caster=False)
part("hand_l", _hand, "hand", group="hand_l", caster=False)

# ---- staff (origin at the grip, +Z up the shaft): gnarled wood; the head is the element's
_shaft = catmull([(0.008, 0.0, -STAFF_BELOW), (0.0, 0.0, -0.38), (-0.010, 0.004, -0.25), (0.005, 0.0, -0.12), (0.0, 0.0, 0.0),
                  (0.008, -0.004, 0.11), (-0.005, 0.0, 0.22), (0.0, 0.0, SHAFT_TOP)], 4)
part("shaft", sweep_ref(_shaft, lambda t: 0.0245 * (1.0 + 0.14 * math.sin(t * 23.0) * math.sin(t * 7.0)) * (0.94 + 0.12 * t),
                        seg=8, ref=(1.0, 0.0, 0.0)), "wood", group="staff", caster=False)
STAFF_HEAD = EL["staff"]["head"]()
ORB_C, ORB_R = np.array(STAFF_HEAD["orb"], dtype=float), float(STAFF_HEAD["orb_r"])
for _n_, _g_, _r_ in STAFF_HEAD["parts"]:
    part(_n_, _g_, _r_, group="orb" if _r_ == "orb" else "staff", caster=False, follow="shaft",
         smooth=_n_ not in STAFF_HEAD.get("flat", ()))

# ---- the scroll case slung across the back, on the strap that crosses the chest
CASE_TILT = -46.0
_case = tube([(-0.150, 0.030, 0.030), (-0.142, 0.046, 0.046), (-0.112, 0.046, 0.046), (-0.106, 0.038, 0.038),
              (0.106, 0.038, 0.038), (0.112, 0.046, 0.046), (0.142, 0.046, 0.046), (0.150, 0.030, 0.030)], seg=12, sub=1)
part("case", moved(_case, 0.010, 0.264, 0.480, M=rot("y", CASE_TILT)), "leather", group="case", follow="torso", caster=False,
     attr=np.array(_case[0])[:, 2])

# ---- a pouch on the sash, front-left (hang point = origin)
part("pouch", superellipsoid(0.118, 0.074, 0.122, 0.55, 0.55, U=14, V=8, c=(0.0, -0.030, -0.070)), "leather", group="pouch",
     caster=False)
POUCH_HANG = np.array([0.132, -0.168, 0.352])
POUCH_YAW = -34.0

# ---- boots
_boot = superellipsoid(0.120, 0.205, 0.092, 0.8, 0.9, U=12, V=6, c=(0.0, -0.02, 0.046))
part("foot_l", _boot, "boot", group="foot_l", caster=False)
part("foot_r", _boot, "boot", group="foot_r", caster=False)

# ---- whatever the element adds
_FOLLOW = {"torso": ("torso", "x_torso"), "head": ("hat", "x_head"), "staff": ("shaft", "x_staff")}
if EL["extra_parts"]:
    for _n_, _g_, _r_, _f_ in EL["extra_parts"]():
        part(_n_, _g_, _r_, group=_FOLLOW[_f_][1], follow=_FOLLOW[_f_][0], caster=False)
PN = {p["name"]: i for i, p in enumerate(PARTS)}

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
ATTR = np.concatenate([p["attr"] for p in PARTS])
TP_NAME = np.array([p["name"] for p in PARTS])
HAT_PARTS = [p["name"] for p in PARTS if p["follow"] == "hat"]
STAFF_PARTS = [p["name"] for p in PARTS if p["follow"] == "shaft"]
G_STAFFISH = [GROUPS.index(g) for g in ("staff", "orb", "x_staff")]
G_HATISH = [GROUPS.index(g) for g in ("hat", "hat_tail", "x_head")]


def decals(names, rest, attr, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    a = np.arctan2(x, -y)                              # 0 = his front, + = towards his left
    R = EL["robe"]
    sk = (names == "skirt") & (reg == RI["robe"])
    if R["panel"]:                                     # the outer robe hangs open in front over the inner one
        reg[sk & (np.abs(a) < R["panel"])] = RI["under"]
        reg[sk & (np.abs(a) >= R["panel"]) & (np.abs(a) < R["panel"] + R["panel_trim"])] = RI["ptrim"]
    reg[(names == "skirt") & (reg != RI["inside"]) & (attr > R["hem_band"])] = RI["hem"]
    ma = (names == "mantle") & (reg == RI["mantle"])
    reg[ma & (attr > 0.86)] = RI["mtrim"]
    # the strap of the scroll case, down the back from the right shoulder
    d = z - (0.520 - 0.90 * x)
    reg[ma & (np.abs(d) < 0.019) & (attr <= 0.86) & (y > 0.03)] = RI["strap"]
    for n_ in ("arm_r", "arm_l"):
        reg[(names == n_) & (reg == RI["sleeve"]) & (z < -0.160)] = RI["cuff"]
    sa = names == "sash"
    for a0 in R["runes"]:
        da = (a - a0 + math.pi) % (2 * math.pi) - math.pi
        reg[sa & (np.abs(da) < 0.085) & (np.abs(z - SASH_Z) < 0.013)] = RI["rune"]
    if HAT["patch"]:
        t0, t1, a0, a1 = HAT["patch"]
        reg[(names == "crown") & (attr > t0) & (attr < t1) & (a > a0) & (a < a1)] = RI["patch"]
    # bare-headed (the death) the face is an old man's: white hair down to the brow, a white beard round the jaw
    reg[(names == "head") & (reg == RI["void"])
        & ((z < HEAD_C[2] - 0.052 + 0.32 * np.abs(x)) | (z > HEAD_C[2] + 0.034))] = RI["beard"]
    cs = names == "case"
    reg[cs & (np.abs(attr) > 0.108) & (np.abs(attr) < 0.145)] = RI["metal"]
    reg[(names == "pouch") & (z > -0.062)] = RI["strap"]
    reg[(names == "shaft") & (z > 0.215) & (z < 0.265)] = RI["strap"]
    if EL["decals"]:
        reg = EL["decals"](names, rest, attr, reg, a)
    return reg


AY = 66.0                                         # the origin's pixel row; seated per view below
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


G_REST = np.array([-0.405, -0.020, 0.500])
A_REST = unitv((-0.035, 0.0, 1.0))
LH_REST = np.array([0.262, -0.185, 0.365])
RH_FREE = np.array([-0.275, -0.060, 0.330])
# per view: the head turns a little towards the picture plane, and the staff arm reaches less
# where it would otherwise stand in front of the body. ONE body: only the camera turns.
VIEW_TWEAK = {0: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.60, fwd=0.80),
              45: dict(h_yaw=-12.0, reach=1.0, gy=0.0, raise_=1.0, fwd=1.0),
              90: dict(h_yaw=-14.0, reach=0.56, gy=-0.34, raise_=1.0, fwd=0.45),
              135: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0, fwd=1.0),
              180: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.40, fwd=0.80),
              # THE TRUE LEFT-FACING VIEWS. His right hand is on the FAR side of the body in all three, so the staff
              # stands some 6 px higher in the picture than in the near-side views (true perspective: leave it) and
              # the cast has less sky over it: raise_ is small, or the elements' bursts would leave the cell.
              # nw: the staff stands on the picture's right, beyond his shoulder; he looks away, the head does not turn.
              225: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=0.05, fwd=1.0),
              # w: at rest the staff would stand straight behind him, only its head showing over the hat. So he holds
              # it in front of him -- to the picture's left, clear of the brim (gy) -- and nearly on his centre line
              # (reach), which keeps it low and its foot beside the hem. The head turns to the camera, as in e.
              270: dict(h_yaw=14.0, reach=0.30, gy=-0.38, raise_=0.45, fwd=0.45),
              # sw: the staff stands on the picture's left, beyond his shoulder; the head turns to the camera, as in se.
              315: dict(h_yaw=12.0, reach=1.0, gy=0.0, raise_=0.20, fwd=1.0)}
# death: he keels over ACROSS the picture, so the body lies along the ground line and reads as a body:
# +1 towards the picture's right, -1 its left -- always away from the side the staff stands on
# (s se sw w: the staff is on the left, he falls to the right; e ne n nw: the other way round)
FALL_DIR = {0: 1.0, 45: 1.0, 90: -1.0, 135: -1.0, 180: -1.0, 225: -1.0, 270: 1.0, 315: 1.0}
# ... and where the hat comes to rest (world x, y) and which way it tips over: where he stood
HAT_LAND = {0: (-0.36, 0.12, -1.0), 45: (-0.36, 0.12, -1.0), 90: (0.38, 0.12, 1.0), 135: (0.38, 0.12, 1.0),
            180: (0.38, 0.12, 1.0), 225: (0.38, 0.12, 1.0), 270: (-0.36, 0.12, -1.0), 315: (-0.36, 0.12, -1.0)}


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head and hat, on top of the torso (h_up in px)
        G=G_REST.copy(), A=A_REST.copy(),                            # staff: grip point, shaft direction (root space)
        lh=LH_REST.copy(), rh=None,                                  # hand targets (torso space); rh None = on the staff
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.005, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.003, 0.0), m_lift=0.0,           # mantle
        tip=(0.0, 0.0, 0.0),                                         # the hat's tip, lagging (head space)
        pouch=(0.0, 0.0),                                            # pouch swing (deg about x, about y)
        feet=((0.096, -0.118, 0.0, 8.0), (-0.096, -0.118, 0.0, -8.0)),   # x, y, z, toe-out (left, right)
        pulse=1, glow=0.20, orb=1.0, burst=0.0, burst_r=0.0, sparks=0.0, eyes=0,
        crumple=0.0, fall_b=0.0, fall=0.0, hat_off=0.0, hat_rock=0.0)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the cast: frame         0     1      2      3      4      5      6     7
A_BZ = [0, -2, 0, 1, 1, 0, -1, 0]                      # px
A_PITCH = [0, -6, 2, 10, 8, 4, -1, 0]
A_YAW = [0, 10, 3, -8, -7, -3, 1, 0]
A_ROLL = [0, -3, 0, 3, 3, 1, -1, 0]
A_HPITCH = [0, -5, 2, 6, 5, 2, 0, 0]
A_HUP = [0, 0, -1, 0, 0, 0, 1, 0]
A_G = [None, (-0.415, 0.045, 0.530), (-0.445, -0.030, 0.670), (-0.470, -0.040, 0.760), (-0.468, -0.040, 0.748),
       (-0.440, -0.035, 0.640), (-0.405, -0.020, 0.505), None]
A_A = [None, (0.04, 0.24, 1.0), (-0.12, 0.02, 1.0), (-0.22, -0.06, 1.0), (-0.21, -0.06, 1.0), (-0.12, -0.04, 1.0),
       (-0.035, 0.02, 1.0), None]
A_LH = [None, (0.215, -0.150, 0.450), (0.290, -0.230, 0.560), (0.230, -0.385, 0.610), (0.235, -0.375, 0.600),
        (0.275, -0.270, 0.500), (0.270, -0.185, 0.380), None]
A_FLARE = [0, -0.03, 0.03, 0.12, 0.09, 0.04, -0.02, 0]
A_MLIFT = [0, -0.2, 0.4, 1.0, 0.8, 0.4, -0.1, 0]
A_TIP = [0, 0.030, -0.010, -0.050, -0.030, 0.012, 0.016, 0]        # the hat's tip whips back and forth (y, head space)
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [0, 0, 0, 10.0, 10.5, 12.5, 0, 0]        # the burst's radius, then the ring of sparkles it leaves
A_SPARKS = [0, 0, 0, 0, 1.0, 2.0, 0, 0]
A_GLOW = [0.20, 0.15, 0.55, 1.0, 0.80, 0.50, 0.30, 0.20]
A_ORB = [1.0, 1.0, 1.5, 2.0, 1.5, 1.0, 1.0, 1.0]     # 2 = white-hot
A_PULSE = [1, 0, 2, 2, 2, 1, 1, 1]
A_EYES = [0, 0, 1, 1, 1, 0, 0, 0]

W_BOB = [-1, -2, -1, 0, -1, -2, -1, 0]                 # px: sinks onto each step, rises over it
I_PULSE = [1, 1, 2, 2, 2, 1, 1, 0]

# ---- THE WALKING CAST (walk_attack). The game draws this strip in place of the attack while he casts and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the sash up it IS the attack, frame for
# frame -- the same channels, the element's hooks and effects and all (frames 0 and 7 ARE the idle's first frame, as
# the attack's are) -- and under it the robe walks: one whole cycle of the walk's feet, knees and hem (the left foot
# lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0.
#   * The body rides the walk's bob in WHOLE pixels, at half the walk's depth: down a pixel on 1 and 5, where the
#     walk is lowest. Such a frame is cast with the body where the attack has it and the GROUND raised by the bob
#     instead (the feet, the hem, and the row nothing may fall below); the finished picture is then moved down by
#     the bob. So the rays meet the upper body exactly as they do in the attack and it comes out as the attack's own
#     pixels, one row lower. Frames 0, 7 (the still) and 3 (the hit) do not dip.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but under half as long, and it lands where the feet of the casting stance stand: nothing reaches out in front
#     of the stance. The hem sways as in the walk, a little less; the walk's trail to the rear is cut to a third.
#   * Nothing is reseated: the figure stands where the attack stands. The staff, the arms, the mantle, the hat's tip
#     and the pouch are the attack's.
WA_BOB = [0, -1, 0, 0, 0, -1, 0, 0]                    # px
WA_FEET = (-0.088, 0.052, 0.034)                       # the step: its middle (y), half its length, its lift (the walk: -0.040, 0.100, 0.050)
WA_SWAY, WA_TRAIL, WA_KNEE = 0.8, 0.33, 0.036          # shares of the walk's hem sway and of its trail; the knee's push (the walk: 0.060)


def walk_under(C, i):
    """The channels of an attack frame (after the element's hook) -> the same, with the walk under the sash."""
    ph = 2 * math.pi * i / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    up = -WA_BOB[i]                                    # px the body is down on this frame = px the ground is raised as it is cast
    gz = px_up(up)
    y0, half, lift = WA_FEET
    sx, sy = C["sway"]
    C.update(ground=up,
             feet=((0.096, y0 - half * c, gz + lift * max(0.0, -s), 8.0), (-0.096, y0 + half * c, gz + lift * max(0.0, s), -8.0)),
             sway=(sx - WA_SWAY * 0.022 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.022 + WA_SWAY * 0.014 * math.cos(2 * ph - 0.6)),
             knee=(WA_KNEE * max(0.0, math.cos(ph - 0.5)), WA_KNEE * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(C["flut"][0], 0.011), 2 * ph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the shoulders rise a pixel
        hat = [0, 0, 0, 1, 1, 1, 1, 0][f]                      # ... and the hat follows a frame late
        C.update(b=(0, 0, px_up(up)), h_up=hat - up, h_pitch=1.0 * math.sin(ph - 1.2),
                 sway=(0.018 * math.sin(ph - 0.8), 0.008 * math.sin(ph - 1.6)), flut=(0.010, ph),
                 m_flut=(0.005, ph - 0.7), lh=LH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)),
                 tip=(0.0, 0.010 * math.sin(ph - 2.2), -0.006 * max(0.0, math.sin(ph - 2.2))), pulse=I_PULSE[f])
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (0.096, -0.100 * c - 0.04, 0.050 * max(0.0, -s), 8.0)
        fr = (-0.096, 0.100 * c - 0.04, 0.050 * max(0.0, s), -8.0)
        # the staff is a walking staff: planted at 0, the body walks past it, lifted and swung on 4..7
        if f < 4:
            foot = np.array([G_REST[0], -0.100 + 0.180 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([G_REST[0], 0.080 - 0.180 * ease(t), 0.070 * math.sin(math.pi * t)])
        G = np.array([G_REST[0], -0.030 + 0.020 * c, G_REST[2] - 0.005 + px_up(bob)])
        C.update(b=(0.012 * s, -0.008, px_up(bob)), pitch=5.0 + 2.0 * math.cos(2 * ph), yaw=6.0 * s, roll=2.8 * s,
                 h_yaw=-4.0 * s, h_pitch=-2.5 + 1.5 * math.cos(2 * ph), h_up=lag - bob, h_roll=-1.5 * s,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.075 * c, 0.02 + 0.02 * math.cos(2 * ph)),
                 sway=(-0.022 * math.sin(ph - 0.7), 0.022 + 0.014 * math.cos(2 * ph - 0.6)),
                 knee=(0.060 * max(0.0, math.cos(ph - 0.5)), 0.060 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.014, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.010 * math.sin(ph - 0.9), 0.014 + 0.008 * math.cos(2 * ph - 0.9)), m_flut=(0.007, 2 * ph - 0.6),
                 m_lift=0.25 + 0.25 * math.cos(2 * ph - 1.4),
                 tip=(0.012 * math.sin(ph - 1.0), 0.020 + 0.022 * math.cos(2 * ph - 1.9), -0.014 * (0.5 + 0.5 * math.cos(2 * ph - 1.9))),
                 pouch=(9.0 * math.sin(2 * ph - 1.2), 5.0 * math.sin(ph - 0.8)), feet=(fl, fr), pulse=I_PULSE[f])
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):          # NO POPPING: the cast starts and ends on the idle's first frame
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], roll=A_ROLL[i],
                 h_pitch=A_HPITCH[i], h_up=A_HUP[i],
                 G=G_REST if A_G[i] is None else np.array(A_G[i]), A=A_REST if A_A[i] is None else unitv(A_A[i]),
                 lh=LH_REST if A_LH[i] is None else np.array(A_LH[i]),
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.006 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 m_lift=A_MLIFT[i], m_flut=(0.005 + 0.008 * A_MLIFT[i], ph * 2), tip=(0.0, A_TIP[i], -0.3 * abs(A_TIP[i])),
                 pouch=(-14.0 * A_MLIFT[i], 0.0),
                 burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i], glow=A_GLOW[i], orb=A_ORB[i],
                 pulse=A_PULSE[i], eyes=A_EYES[i])
    elif anim == "death":
        # struck (1), the knees go (2), he falls and the hat comes off (3, 4), lands (5); 6 and 7 are the corpse
        i = min(int(f) % FRAMES, FRAMES - 2)       # the last two frames are one picture: the corpse
        ph = 2 * math.pi * i / FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        dk = EL["orb_dark"]
        C.update(crumple=[0, 0, 0.55, 0.80, 0.95, 1.0, 1.0, 1.0][i], fall_b=[0, 0, 0.08, 0.40, 0.70, 1.05, 1.0, 1.0][i],
                 fall=[0, 0.05, 0.22, 0.48, 0.76, 1.0, 1.0, 1.0][i],
                 hat_off=[0, 0.0, 0.16, 0.42, 0.72, 1.0, 1.0, 1.0][i], hat_rock=[0, 0, 0, 0, 0, 1.0, 0, 0][i],
                 b=(0, 0.02 if i == 1 else 0.0, px_up([0, 1, 0, 0, 0, 0, 0, 0][i])),
                 pitch=[0, -11, 9, 6, 2, 0, 0, 0][i], roll=[0, 3, -4, -2, 0, 0, 0, 0][i],
                 h_pitch=[0, -14, 10, 4, 2, 0, 0, 0][i], h_up=[0, 1, 0, 0, 0, 0, 0, 0][i],
                 lh=LH_REST + [(0, 0, 0), (0.04, -0.03, 0.17), (0.03, 0.0, 0.05), (0.04, 0.03, 0.0), (0.06, 0.05, -0.02),
                               (0.06, 0.05, -0.02), (0.06, 0.05, -0.02), (0.06, 0.05, -0.02)][i],
                 rh=None if i < 2 else lerp(G_REST, RH_FREE, [0, 0, 0.5, 1, 1, 1, 1, 1][i]),
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0, 0][i],
                 feet=tuple((x_, y_, -0.075 * ease([0, 0, 0, 0.4, 0.8, 1, 1, 1][i]), t_) for x_, y_, _, t_ in base_pose()["feet"]),
                 flut=(0.005, ph * 2), tip=(0.0, [0, 0.03, -0.02, 0, 0, 0, 0, 0][i], 0.0),
                 glow=[0.20, 0.30, 0.10, 0, 0, 0, 0, 0][i], orb=0.0 if i >= dk else (1.5 if i == 1 else 1.0),
                 pulse=[1, 2, 0, 0, 0, 0, 0, 0][i], eyes=[0, 1, 0, -1, -1, -1, -1, -1][i])
    return C


BODY_GROUPS = [GROUPS.index(g) for g in ("skirt", "torso", "sash", "mantle", "collar", "head", "arm_r", "arm_l", "hand_r",
                                         "hand_l", "case", "pouch", "foot_l", "foot_r", "x_torso")]
G_HEAD = GROUPS.index("head")
_SLIDE = {}


def pose(anim, f, view_deg, slide=None):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    wa = anim == "walk_attack"
    if wa:      # THE WALKING CAST: the attack's own frame (its first and last ARE the idle's first), then the walk under it
        wi = int(f) % FRAMES
        anim, f = ("idle", 0) if wi in (0, FRAMES - 1) else ("attack", wi)
    C = channels(anim, f, view_deg)
    C.update(anim=anim, f=int(f) % FRAMES, ph=2 * math.pi * f / FRAMES, view=view_deg,
             calm=anim in ("idle", "walk") or (anim == "attack" and int(f) % FRAMES in (0, FRAMES - 1)))
    if EL["channels"]:
        C = EL["channels"](C, anim, f, view_deg) or C
    up, gz = 0, 0.0      # the walking cast's ground: px it is raised as this frame is cast, and the same as a height
    if wa:
        C = walk_under(C, wi)
        up, gz = C["ground"], px_up(C["ground"])
    tw = VIEW_TWEAK[view_deg]
    ROOT = R4(rot("z", view_deg))
    B = T(C["b"]) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + tw["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"])) @ T(-NECK))
    M = {}
    for p in PARTS:
        if p["follow"] == "torso":
            M[p["name"]] = B
    M["sash"] = B
    M["head"] = M["nape"] = M["hat"] = H
    M["floor"] = T((0.0, 0.0, gz)) if wa else np.eye(4)
    # the staff: the grip is brought in where it would stand in front of the body, its thrust tamed where
    # it would leave the cell
    G = np.array(C["G"], dtype=float)
    G[1] = G_REST[1] + (G[1] - G_REST[1]) * (tw["fwd"] if G[1] < G_REST[1] else 1.0)
    G = G * (tw["reach"], 1, 1) + (0, tw["gy"], 0)
    G[2] = G_REST[2] + (G[2] - G_REST[2]) * (tw["raise_"] if G[2] > G_REST[2] else 1.0)
    A = np.array(C["A"], dtype=float)
    A[1] *= tw["fwd"] if A[1] < 0 else 1.0
    A = unitv(A)
    if C["fall"] > 0:    # the staff topples to its own side of the picture and lies just behind the ground line
        Ri = ROOT[:3, :3].T
        gw = ROOT[:3, :3] @ G
        side = -1.0 if gw[0] < 0 else 1.0
        t = ease(C["fall"])
        G = lerp(G, Ri @ np.array([side * 0.04, -0.20, 0.052]), t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ri @ unitv((side * 0.95, 0.16, 0.095)), t ** 1.5) + (0, 0, 0.35 * math.sin(math.pi * t)))
    lh = xform(B, C["lh"])
    rh = G if C["rh"] is None else xform(B, C["rh"])
    for name, sho, tgt, hand in (("arm_r", SHO * (-1, 1, 1), rh, "hand_r"), ("arm_l", SHO, lh, "hand_l")):
        s0 = xform(B, sho)
        d = tgt - s0
        L = float(np.linalg.norm(d))
        Rm = aim((0, 0, -1), (0, -1, 0), d, (0, -1, 0.3))
        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((L - 0.050) / ARM_L0, 0.50), 1.8), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
    # the staff's foot never sinks into the ground, nor below the cell's ground row
    foot = xform(ROOT, G - A * STAFF_BELOW)
    need = max(-foot[2], ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV), 0.0)
    G = G + (0, 0, need)
    Rs = aim((0, 0, 1), (0, -1, 0), A, (0, -1, 0))
    M["shaft"] = T(G) @ R4(Rs)
    M["pouch"] = B @ T(POUCH_HANG) @ R4(rot("z", POUCH_YAW)) @ R4(rot("x", C["pouch"][0])) @ R4(rot("y", C["pouch"][1]))
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe))

    # he goes down: the knees give (crumple), then the whole body keels over about the hem (fall_b), in the
    # picture's plane, and settles flatter than it stood
    cr, fb = C["crumple"], C["fall_b"]
    sgn = FALL_DIR[view_deg]
    FBm, flatk = None, 1.0
    if fb > 0:
        piv = np.array([sgn * 0.140, 0.0, 0.0])
        FBm = T(piv) @ R4(rot("y", sgn * 86.0 * (ease(min(fb, 1.0)) + max(fb - 1.0, 0.0)))) @ T(-piv)
        flatk = 1.0 - 0.32 * ease(min(fb, 1.0))

    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n == "skirt":
            V = p["V"]
            w = np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1) ** 1.3         # 1 at the sash, 0 on the ground
            low = (1.0 - np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
            P = V + w[:, None] * (xform(B, V) - V)
            if wa:
                P[:, 2] += (1.0 - w) * gz
            amp, fph = C["flut"]
            P[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            P[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph * 1.0 + 0.8))
            P[:, :2] *= (1.0 + low * C["flare"])[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):   # a knee pushes the cloth out in front
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.20) / 0.14) ** 2)
                P[:, 1] -= k * bump
                P[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            P[:, 2] += low * back * C["lift"] * 0.030
            P[:, 2] = np.maximum(P[:, 2], 0.004 + gz)
            Vr = P
        elif n == "mantle":
            V = p["V"].copy()
            e = MA_V ** 2
            amp, fph = C["m_flut"]
            V[:, 0] += e * (C["m_lag"][0] + amp * np.sin(4 * MA_A + fph))
            V[:, 1] += e * (C["m_lag"][1] + amp * np.cos(3 * MA_A + fph))
            V[:, 2] += e * (C["m_lift"] * 0.035 + amp * 0.8 * np.sin(5 * MA_A + fph + 1.0))
            V[:, :2] *= (1.0 + e * C["m_lift"] * 0.10)[:, None]
            Vr = xform(B, V)
        elif n in ("crown", "tail"):
            V = p["V"] + (p["attr"] ** 2)[:, None] * np.array(C["tip"])   # the tip lags and whips
            Vr = xform(H, V)
        else:
            Vr = xform(M[p["follow"]] if p["follow"] in M and n not in M else M[n], p["V"])
        if p["group"] in BODY_GROUPS:
            if cr > 0:               # the knees give: the body sinks into its robe
                Vr = Vr.copy()
                Vr[:, 2] *= 1.0 - 0.24 * cr * np.clip(1.2 - Vr[:, 2], 0.3, 1.0)
                Vr[:, :2] *= 1.0 + 0.05 * cr
        Vw = xform(ROOT, Vr)
        if FBm is not None and p["group"] in BODY_GROUPS:
            Vw = xform(FBm, Vw)
            if p["group"] == G_HEAD:         # the head keeps its shape; the cloth does not
                c0 = Vw.mean(0)
                Vw = Vw - (0.0, 0.0, c0[2] * (1.0 - flatk))
            else:
                Vw[:, 2] *= flatk
        W[p["off"]:p["off"] + len(p["V"])] = Vw

    RH = ROOT @ H
    hat_c = xform(RH, HAT_C)
    tip_w = xform(RH, HAT_TIP + np.array(C["tip"]))
    orn_w, orn_n = xform(RH, ORNAMENT), RH[:3, :3] @ ORN_N
    if C["hat_off"] > 0:      # the hat comes off, turns over in the air and lands on its side beside him
        lx, ly, spin = HAT_LAND[view_deg]
        t = min(C["hat_off"], 1.0)
        e = ease(t)
        c1 = lerp(hat_c, (lx, ly, 0.0), e) + (0, 0, 0.26 * math.sin(math.pi * t) * (1.0 - 0.4 * t))
        ang = spin * (104.0 * e + 9.0 * C["hat_rock"])
        Rw = rot("z", -spin * 26.0 * e) @ rot("y", ang)
        idx = np.concatenate([np.arange(PARTS[PN[n_]]["off"], PARTS[PN[n_]]["off"] + len(PARTS[PN[n_]]["V"])) for n_ in HAT_PARTS])
        Vh = c1 + (W[idx] - hat_c) @ Rw.T
        Vh[:, 2] += max(0.0, 0.006 - float(Vh[:, 2].min())) * e
        W[idx] = Vh
        tip_w = c1 + (tip_w - hat_c) @ Rw.T
        orn_w, orn_n = c1 + (orn_w - hat_c) @ Rw.T, Rw @ orn_n
    W[:, 2] = np.maximum(W[:, 2], 0.004 + gz)
    if anim == "death":       # the corpse is brought back under the anchor
        if slide is None:
            if view_deg not in _SLIDE:
                Wl = pose("death", FRAMES - 1, view_deg, slide=0.0)["W"]
                _SLIDE[view_deg] = -0.5 * float(Wl[:, 0].min() + Wl[:, 0].max())
            slide = _SLIDE[view_deg]
        sl = np.array([slide * ease(max(C["fall_b"], C["fall"])), 0.0, 0.0])
    else:
        sl = np.zeros(3)
    W += sl
    over = (BOT_ROW - up - 0.05 - AY) / S_PX + W @ UPV      # < 0: this vertex would fall below the ground row
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)

    RB, RS = ROOT @ B, ROOT @ M["shaft"]
    FB4 = np.eye(4) if FBm is None else FBm
    body_pt = lambda Mx, pt: xform(FB4, xform(Mx, pt)) * (1.0, 1.0, flatk) + sl
    return dict(W=W, C=C, eyes=[body_pt(RH, EYE_L), body_pt(RH, EYE_R)],
                head_fwd=FB4[:3, :3] @ RH[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=FB4[:3, :3] @ RB[:3, :3] @ np.array([0, -1.0, 0]),
                clasp=body_pt(RB, CLASP), chest=body_pt(RB, (0.0, -0.17, 0.50)), lh=body_pt(ROOT, lh), rh=body_pt(ROOT, rh),
                ornament=orn_w + sl, orn_n=orn_n, tip=tip_w + sl, orb=xform(RS, ORB_C) + sl,
                pouch=body_pt(ROOT @ M["pouch"], (0.0, -0.070, -0.075)), RB=RB, RH=RH, RS=RS, FB=FB4, slide=sl)


print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; family scale {S_PX:.1f} px/unit")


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
    reg = decals(TP_NAME[TPART[idx[hi]]], REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None],
                 ATTR[tri[:, 0]] * b0 + ATTR[tri[:, 1]] * b1 + ATTR[tri[:, 2]] * b2, reg)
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


class FX:
    """The hard-pixel effects of one frame, drawn straight on the sprite's pixel grid.
    Tones, dim to bright (the brighter wins a pixel): DIM2 < DIM < OUTER < MID < CORE -- the
    element's five fx colours. Everything goes BEHIND the figure unless front=True.
    Set halo = 1 or 2 for one or two hard rings of DIM / DIM2 round what was drawn behind."""
    DIM2, DIM, OUTER, MID, CORE = 1, 2, 3, 4, 5

    def __init__(self):
        self.back = np.zeros((CELL, CELL), dtype=np.int8)
        self.front = np.zeros((CELL, CELL), dtype=np.int8)
        self.halo = 0

    @staticmethod
    def at(pt):
        """The pixel of a world point."""
        x, y = project(pt)
        return int(math.floor(x)), int(math.floor(y))

    def px(self, x, y, tone, front=False):
        x, y = int(x), int(y)
        if 3 <= x < CELL - 3 and 3 <= y <= BOT_ROW - 1:
            m = self.front if front else self.back
            m[y, x] = max(m[y, x], tone)

    def _mask(self, mask, tone, front=False):
        m = self.front if front else self.back
        mask = mask.copy()
        mask[:3], mask[BOT_ROW:], mask[:, :3], mask[:, CELL - 3:] = False, False, False, False
        m[mask] = np.maximum(m[mask], tone)

    def disc(self, cx, cy, r, tone, front=False):
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        self._mask(np.hypot(xx - cx, yy - cy) < r, tone, front)

    def ring(self, cx, cy, r, tone, gaps=0, front=False):
        """A 1 px circle; gaps = n leaves n breaks in it."""
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        d = np.hypot(xx - cx, yy - cy)
        m = (d >= r - 0.5) & (d < r + 0.5)
        if gaps:
            m &= np.cos(gaps * np.arctan2(yy - cy, xx - cx) + 0.6) < 0.55
        self._mask(m, tone, front)

    def star(self, cx, cy, R, points=4, waist=0.3, phase=0.0, tones=None, front=False):
        """A star with `points` rays of length R; waist = its radius between rays, as a share of R."""
        tones = tones or (FX.OUTER, FX.MID, FX.CORE)
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        dx, dy = xx - cx, yy - cy
        r = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        Rr = R * (waist + (1.0 - waist) * np.abs(np.cos(points * 0.5 * (th - phase))) ** 3.0)
        self._mask(r < Rr, tones[0], front)
        self._mask(r < Rr * 0.74, tones[1], front)
        self._mask(r < Rr * 0.50, tones[2], front)

    def line(self, x0, y0, x1, y1, tone, front=False):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), tone, front)

    def bolt(self, x0, y0, x1, y1, seed=0, tone=None, front=False):
        """A jagged line: a spark."""
        tone = tone or FX.CORE
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) // 3))
        nx, ny = -(y1 - y0), (x1 - x0)
        L = max(math.hypot(nx, ny), 1e-6)
        pts = [(x0, y0)]
        for i in range(1, n):
            j = (hash1(seed * 7 + i) - 0.5) * 4.0
            pts.append((x0 + (x1 - x0) * i / n + nx / L * j, y0 + (y1 - y0) * i / n + ny / L * j))
        pts.append((x1, y1))
        for (ax_, ay_), (bx_, by_) in zip(pts[:-1], pts[1:]):
            self.line(ax_, ay_, bx_, by_, tone, front)

    def sparkle(self, x, y, size=1, front=False):
        """A mote: a hard plus with a bright heart (size 1), or two pixels of it (size 0)."""
        if size >= 1:
            for dx, dy in N4:
                self.px(x + dx, y + dy, FX.MID, front)
            self.px(x, y, FX.CORE, front)
        else:
            self.px(x, y, FX.MID, front)
            self.px(x, y + 1, FX.DIM, front)

    def flame(self, cx, by, size, ph, lean=0.0, front=False):
        """A flame standing on (cx, by), about 10 px tall at size 1; ph = the loop's phase."""
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        xc, yc = xx + 0.5, yy + 0.5
        Ht = size * (10.0 + 1.0 * math.sin(ph) + 0.6 * math.sin(2 * ph + 1.0))
        W0 = size ** 0.7 * 4.1
        hgt = by - yc
        t = np.clip(hgt / Ht, 0, 1)
        wdt = W0 * (1 - t) ** 0.72 * (1 + 0.20 * np.sin(t * 5.0 + ph))
        wdt = np.where(hgt < 0, np.sqrt(np.maximum(W0 ** 2 - (hgt * 1.3) ** 2, 0)), wdt)
        cen = cx + 0.5 + lean * t ** 1.6 + 1.05 * size * np.sin(t * 4.4 - ph) * t
        F = 1 - np.abs(xc - cen) / np.maximum(wdt, 1e-6)
        ok = (hgt < Ht) & (wdt > 0.3)
        self._mask(ok & (F > 0), FX.OUTER, front)
        self._mask(ok & (F > 0.28) & (t < 0.74), FX.MID, front)
        self._mask(ok & (F > 0.62) & (t < 0.42) & (hgt > -1), FX.CORE, front)


LINE_GAP = 0.055
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("arm_l", "hand_l"), ("staff", "orb"), ("staff", "hand_r"),
               ("torso", "sash"), ("skirt", "sash"), ("staff", "x_staff"), ("orb", "x_staff"), ("hat", "x_head")):
    _gap(_a, _b, 9.0)
for _far in ("torso", "skirt", "arm_r", "arm_l", "sash"):
    _gap(_far, "mantle", 0.014, both=False)     # the mantle's worn edge always draws
_gap("hat", "hat_tail", 0.020)
_gap("mantle", "collar", 0.030)
_gap("collar", "head", 0.030)
_gap("head", "hat", 0.020, both=False)
_gap("collar", "hat", 0.030, both=False)
_gap("mantle", "hat", 0.030, both=False)
_gap("mantle", "case", 0.020, both=False)
_gap("skirt", "pouch", 0.020, both=False)
_gap("sash", "pouch", 0.020, both=False)
for _arm in ("arm_l", "arm_r"):
    _gap("skirt", _arm, 0.035, both=False)
    _gap("torso", _arm, 0.035, both=False)
    _gap("sash", _arm, 0.035, both=False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
G_ORB = GROUPS.index("orb")


def stamp(img, B, solid, pt, tpl, cmap, tol=0.05, only=None, reg=None):
    """A small pixel template centred on the projection of world point `pt`, on the pixels in front of
    which nothing stands. -> True if its centre was seen."""
    x_, y_ = project(pt)
    h, w = len(tpl), len(tpl[0])
    cx, cy = int(math.floor(x_)), int(math.floor(y_))
    kd = 6.0 - pt @ VIEW
    if not (4 <= cx < CELL - 4 and 4 <= cy < CELL - 4) or not solid[cy, cx] or kd > B["dep"][cy, cx] + tol:
        return False
    for j, row in enumerate(tpl):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = cx - (w - 1) // 2 + i, cy - (h - 1) // 2 + j
            if solid[y, x] and kd < B["dep"][y, x] + tol + 0.04 and (only is None or reg[y, x] in only):
                img[y, x] = cmap[ch]
    return True


_CLASP_T, _CLASP_C = EL["robe"]["clasp"][0], {k: colour_of(v) for k, v in EL["robe"]["clasp"][1].items()}
_ORN = None if not HAT["ornament"] else (HAT["ornament"][0], {k: colour_of(v) for k, v in HAT["ornament"][1].items()})
_STAMPS = [(fn, tpl, {k: colour_of(v) for k, v in cm.items()}, tol) for fn, tpl, cm, tol in EL["stamps"]]
_POUCH_C = {"M": colour_of(("metal", 2))}
C_SHUT = colour_of(("wood", 0))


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
    is_orb = solid & (reg == RI["orb"])

    # ---- tone: three hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_RIM[r], -9.0, v)      # only cloth takes cast shadows
    t0, t1 = REG_T0[r], REG_T1[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        keep = same & (((pt == 0) & (lit < t0 + T_HYST)) | ((pt == 1) & (lit > t0 - T_HYST) & (lit < t1 + T_HYST))
                       | ((pt == 2) & (lit > t1 - T_HYST)))
        tone = np.where(keep, pt, tone)
    # the staff's light falls on what faces it
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0 and C["orb"] > 0:
        d = P["orb"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.60) ** 2)
        notstaff = ~np.isin(B["grp"], G_STAFFISH)
        lift = solid & (e > 0.18) & notstaff
        glow = solid & (e > 0.42) & REG_RIM[r] & notstaff
        tone = np.where(lift, np.minimum(tone + 1, 2), tone)
    tone = np.where(FLAT[r], 1, tone)
    # tone islands of one pixel join their neighbours
    for _ in range(2):
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (3,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(3):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~FLAT[r]
        tone = np.where(lone, votes.argmax(-1), tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    img[glow] = C_FX[FX.MID]

    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], np.where(r[rim] == RI["sleeve"], 2, 3)]      # a sleeve's edge is no blade
    # ... and on the key's side the contour never falls below the light tone
    open_l = ~shifted(solid, 0, 1, False)
    edge_l = solid & REG_RIM[r] & open_l & ~rim & (B["nrm"][..., 0] < 0.1)
    img[edge_l] = REG_COL[r[edge_l], 2]

    # ---- the staff's light itself: dark, lit, white-hot
    if C["orb"] <= 0:
        img[is_orb] = REG_COL[RI["orb_dead"], tone[is_orb]]
    elif C["orb"] >= 2.0:
        img[is_orb] = np.where(tone[is_orb] == 0, REG_COL[RI["orb"], 2], REG_COL[RI["orb"], 3])
    elif C["orb"] >= 1.5:
        img[is_orb] = REG_COL[RI["orb"], np.minimum(tone[is_orb] + 1, 3)]

    # ---- with the hat gone the face is out of its shadow: an old man's face, the eyes shut
    bare = C["hat_off"] >= 0.4
    if bare:
        face = solid & (reg == RI["void"])
        img[face] = REG_COL[RI["hand"], ((lit[face] > -0.30).astype(np.int64) + (lit[face] > 0.50))]
        beard = solid & (reg == RI["beard"])
        img[beard] = REG_COL[RI["hair"], ((lit[beard] > -0.15).astype(np.int64) + (lit[beard] > 0.45))]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= (~FLAT[r] | (bare & ((reg == RI["void"]) | (reg == RI["beard"])))) & ~is_orb
    img[line] = C_OUT

    # ---- stamps: the eyes in the hat's shadow, the clasp, the hat's ornament, the pouch's stud
    isvoid = lambda x_, y_: (0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_]
                             and reg[y_, x_] in (RI["void"], RI["beard"]) and not (bare and reg[y_, x_] == RI["beard"]))
    if P["head_fwd"] @ VIEW > -0.05 and (C["eyes"] >= 0 or bare):
        # a rigid pair on one pixel row: the eyes never drift against each other. Each is 2 x 2 where the
        # face is wide enough, 1 x 2 where it is not; in profile the far one is lost
        (lx, ly), (rx_, ry_) = project(P["eyes"][0]), project(P["eyes"][1])
        iy = int(math.floor(0.5 * (ly + ry_))) - 1
        top, bot = C_EYE[1 if C["eyes"] >= 1 else 0]
        gap_ = abs(lx - rx_)

        def dot(x_, y_):
            if C["eyes"] >= 0:
                img[y_, x_], img[y_ + 1, x_] = top, bot
            else:
                img[y_ + 1, x_] = C_SHUT

        done = False
        for wd, sp in ((2, max(4, int(round(gap_)))), (1, max(2, int(round(gap_)))), (1, max(2, int(round(gap_))) - 1)):
            if gap_ < 2.0 or done:
                break
            x0 = int(round(0.5 * (lx + rx_) - 0.5 * (sp + wd)))
            for sh in (0, 1, -1):
                cols = [x0 + sh + i for i in range(wd)] + [x0 + sh + sp + i for i in range(wd)]
                if all(isvoid(x_, iy) and isvoid(x_, iy + 1) for x_ in cols):
                    for x_ in cols:
                        dot(x_, iy)
                    done = True
                    break
        if not done:          # profile: the near eye alone
            near = P["eyes"][0] if (P["eyes"][0] @ VIEW) > (P["eyes"][1] @ VIEW) else P["eyes"][1]
            nx_, _ = project(near)
            for sh in (0, 1, -1, 2, -2):
                x_ = int(math.floor(nx_)) + sh
                if isvoid(x_, iy) and isvoid(x_, iy + 1):
                    dot(x_, iy)
                    break
    if P["body_fwd"] @ VIEW > 0.0:
        stamp(img, B, solid, P["clasp"], _CLASP_T, _CLASP_C, tol=0.05)
    if _ORN and P["orn_n"] @ VIEW > 0.10:
        stamp(img, B, solid, P["ornament"], _ORN[0], _ORN[1], tol=0.05)
    stamp(img, B, solid, P["pouch"], ["M"], _POUCH_C, tol=0.03, only=(RI["leather"], RI["strap"]), reg=reg)
    for fn, tpl, cm, tol in _STAMPS:
        stamp(img, B, solid, fn(P), tpl, cm, tol=tol)

    # ---- effects behind the figure, their hard halo; the outline over everything; effects in front
    fx = FX()
    if EL["ambient"]:
        EL["ambient"](fx, P, C)
    if C["anim"] == "attack" and EL["cast"]:
        EL["cast"](fx, P, C)
    if C["anim"] == "death" and EL["death"]:
        EL["death"](fx, P, C)
    fb = fx.back.copy()
    fb[solid] = 0
    ringm = ~solid & grow(solid)
    lit_fx = fb >= FX.OUTER
    halo = np.zeros_like(solid)
    halo2 = np.zeros_like(solid)
    if fx.halo >= 1:
        halo = (fb == 0) & grow(lit_fx) & ~solid & ~ringm
    if fx.halo >= 2:
        halo2 = (fb == 0) & ~halo & grow(halo) & ~solid & ~ringm
    for k in range(1, 6):
        img[fb == k] = C_FX[k]
    img[halo] = C_FX[FX.DIM]
    img[halo2] = C_FX[FX.DIM2]
    img[ringm] = C_OUT
    # the staff's light pulses in hard pixels: its outline takes its colour, then a ring of glow stands off it
    if C["orb"] > 0 and C["pulse"] >= 1:
        orb_ring = ringm & grow(is_orb, N8)
        img[orb_ring] = C_FX[FX.DIM]
        if C["pulse"] >= 2:
            ring2 = ~solid & ~ringm & grow(orb_ring) & (fb == 0)
            img[ring2] = C_FX[FX.DIM2]
    ff = fx.front
    for k in range(1, 6):
        img[ff == k] = C_FX[k]
    img[:1, :] = -1
    img[BOT_ROW + 1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fx.back[..., None] / 5.0,
                          fx.front[..., None] / 5.0, (halo | halo2)[..., None] * 1.0,
                          np.full(solid.shape + (1,), C["glow"] + C["eyes"] + C["pulse"] + C["orb"])], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line), ref


def to_rgba(idx):
    pal = np.array([hex_rgb(h) + (255,) for h in PAL] + [(0, 0, 0, 0)], dtype=np.uint8)
    return pal[np.where(idx < 0, len(PAL), idx)]


# -------------------------------------------------------------------- render --
cells, refs, rows_of, states, seed0 = {}, {}, {}, {}, {}
AY_VIEW = {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = -1e5
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
        state = states.get((dname, "idle"))        # a one-shot clip starts from the idle's first frame
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if anim == "idle" and f == 0:
                    seed0[dname] = state           # what the still is shaded from
                if anim == "walk_attack":
                    # frames 0 and 7 are the still from the sash up: shaded from the very state the still was shaded from,
                    # so the upper body comes out as the still's own pixels; 1-6 follow on exactly as the attack's do
                    # (from frame 0 shaded out of the idle's state). Then the picture goes down by the bob: it was cast
                    # with the ground raised instead (walk_under).
                    if f in (0, FRAMES - 1):
                        img, st7, ref = shade(bufs[f][0], bufs[f][1], seed0.get(dname))
                        state = shade(bufs[f][0], bufs[f][1], state)[1] if f == 0 else st7
                    else:
                        img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                    wup = int(bufs[f][1]["C"]["ground"])
                    if wup:
                        img, ref = shifted(img, wup, 0, -1), shifted(ref, wup, 0, 0.0)
                else:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                g_ = bufs[f][0]["grp"]
                body_ = np.nonzero((state["solid"] & ~np.isin(g_, G_STAFFISH + G_HATISH)).any(1))[0]
                hat_ = np.nonzero((state["solid"] & np.isin(g_, G_HATISH)).any(1))[0]
                rows_of[(dname, anim, f)] = (int(body_.min()), int(body_.max()), int(hat_.min()), int(hat_.max()))
                if anim == "idle" and f == 0:
                    states[(dname, "idle")] = state
        # NO POPPING, to the pixel: the frames that show the resting pose ARE the idle's first frame
        if (dname, "idle", 0) in cells and not QUICK:
            if anim in ("attack", "death"):
                cells[(dname, anim, 0)], refs[(dname, anim, 0)] = cells[(dname, "idle", 0)], refs[(dname, "idle", 0)]
            if anim == "attack":
                cells[(dname, anim, FRAMES - 1)], refs[(dname, anim, FRAMES - 1)] = cells[(dname, "idle", 0)], refs[(dname, "idle", 0)]
        if anim == "death" and not QUICK:
            cells[(dname, anim, FRAMES - 1)], refs[(dname, anim, FRAMES - 1)] = cells[(dname, anim, FRAMES - 2)], refs[(dname, anim, FRAMES - 2)]
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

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
          f"{len(out_)} outside it: {out_} (declared new: {sorted(EL['new_colours'])})")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"{TAG} alpha values in the cells: {alphas}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        b0_, b1_, h0_, h1_ = rows_of[(dname, "idle", 0)]
        cur_p = os.path.join(PIX, f"{UNIT}_{dname}.png")
        cur_s = ""
        if os.path.exists(cur_p):
            cy_, cx_ = np.nonzero(load_rgba(cur_p)[..., 3] > 0)
            cur_s = f" | current sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}"
        print(f"{TAG} {dname:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()}; "
              f"body without hat and staff: rows {b0_ - 1}..{b1_ + 1} = {b1_ - b0_ + 3} px; hat rows {h0_ - 1}..{h1_ + 1}{cur_s}")
worst = {"attack": (99, None), "death": (99, None), "walk_attack": (99, None)}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max())
    if anim in worst and m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}: L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()} B {CELL - 1 - ys.max()}")
    if m < 2 or ys.max() > BOT_ROW or (anim == "idle" and f == 0 and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    if where:
        print(f"{TAG} smallest cell margin in the {anim}: {m} px ({where})")
if "death" in ANIMS and not QUICK:
    same = [d for d, _ in DIRS if np.array_equal(cells[(d, "death", 6)], cells[(d, "death", 7)])]
    print(f"{TAG} death frames 6 and 7 identical in: {' '.join(same) or 'NONE'}")
if "attack" in ANIMS and "idle" in ANIMS and not QUICK:
    for d, _ in DIRS:
        a0, a7, i0 = cells[(d, "attack", 0)], cells[(d, "attack", 7)], cells[(d, "idle", 0)]
        print(f"{TAG} {d:>2} no-pop check: attack 0 vs idle 0: {int((a0 != i0).sum())} px differ; attack 7 vs idle 0: "
              f"{int((a7 != i0).sum())} px differ")
if "attack" in ANIMS and "walk_attack" in ANIMS and not QUICK:
    # THE WALKING CAST against the attack moved down by the bob: above the sash it must be the same picture
    for d, _ in DIRS:
        mid = int(round(AY_VIEW[d] - S_PX * (Z_WAIST - 0.055) * math.cos(ELEV)))      # the sash's lower edge, at the body's middle
        ab, be = [], []
        for f in range(FRAMES):
            a_, b_ = shifted(cells[(d, "attack", f)], -WA_BOB[f], 0, -1), cells[(d, "walk_attack", f)]
            df = a_ != b_
            ab.append(int(df[:mid - WA_BOB[f]].sum()))
            be.append(int(df[mid - WA_BOB[f]:].sum()))
        print(f"{TAG} {d:>2} walk_attack vs the attack moved down by the bob, px differing above | from row {mid} (+bob) down, "
              f"frames 0-7: {' '.join(f'{x}|{y}' for x, y in zip(ab, be))}; above in all: {sum(ab)}")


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


if not QUICK and ("se", "idle", 0) in cells:      # where does the idle change without cause? (red, over frame 0)
    mark = np.zeros((CELL, CELL), dtype=bool)
    for a in range(FRAMES):
        b = (a + 1) % FRAMES
        d = cells[("se", "idle", a)] != cells[("se", "idle", b)]
        still = np.abs(refs[("se", "idle", a)] - refs[("se", "idle", b)]).max(-1) < 0.012
        mark |= d & ~grow(~still, N8)
    dbg = to_rgba(cells[("se", "idle", 0)])
    dbg[mark] = (255, 0, 0, 255)
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:72], BG_DARK), 6))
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
        save_rgba(os.path.join(OUT, f"{UNIT}_{dn}.png"), fn(to_rgba(cells[(dname, "idle", 0)])))
        for a in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_{dn}_{a}.png"),
                      np.concatenate([fn(to_rgba(cells[(dname, a, f)])) for f in range(FRAMES)], 1))
        if "death" in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dn}.png"), fn(to_rgba(cells[(dname, "death", FRAMES - 1)])))
    for a in done_anims:   # review sheets: frames 0-3 over 4-7, 4x, on dark, the ground row marked
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[2:78, 2:78] if a in ("attack", "death", "walk_attack") else c[14:78, 10:72])
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"),
                  np.concatenate([np.concatenate([big(c, 4) for c in fr[:4]], 1), np.concatenate([big(c, 4) for c in fr[4:]], 1)], 0))

for a in done_anims:       # one sheet a clip: a row a direction, 2x, for checking the motion at a glance
    wide = a in ("attack", "death", "walk_attack")
    rows_ = []
    for dname, _ in DIRS:
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[4:76, 2:78] if wide else c[16:76, 12:72])
        rows_.append(np.concatenate([big(c, 2) for c in fr], 1))
    save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), np.concatenate(rows_, 0))

if "walk_attack" in done_anims and "attack" in done_anims and all((d, "walk_attack", 0) in cells for d in ("s", "se", "e", "n", "w")):
    # walk_attack_compare.png: for s, se, e, n, w the attack strip directly above the walking cast's, 3x, on the dark ground
    strip = lambda d, a: np.concatenate([flat(to_rgba(cells[(d, a, f)]), BG_DARK) for f in range(FRAMES)], 1)
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(strip(d, a), 3) for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))

have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
if have("se") and have("ne"):
    row = [load_rgba(os.path.join(PIX, f"{UNIT}_se.png")), still("se"), load_rgba(os.path.join(PIX, f"{UNIT}_ne.png")), still("ne")]
    crop = lambda c: c[12:78, 8:72]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("s") and have("e") and have("n"):
    crop = lambda c: c[12:78, 8:72]
    save_rgba(os.path.join(OUT, "ns_views.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("s", "e", "n")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
if all(have(d) for d, _ in ALL_DIRS):       # the eight stills in compass order, 4x, on dark and on sand
    crop = lambda c: c[4:76, 8:72]
    save_rgba(os.path.join(OUT, "eight.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    BS = os.path.abspath(os.path.join(HERE, ".."))
    names = [None, os.path.join(BS, "necromancer", "out", "necromancer_se.png"), os.path.join(BS, "orc", "out", "orc_se.png"),
             "knight", "archer", "warrior", "skeleton"]
    row = [still("se") if n is None else load_rgba(n if os.path.isabs(n) else os.path.join(PIX, f"{n}_se.png")) for n in names]
    crop = lambda c: c[10:78, 10:74]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
    stills = [still(d)[12:78, 8:72] for d, _ in DIRS]
    save_rgba(os.path.join(VIEWS, "stills.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))
    for d in [d for d, _ in DIRS]:
        z = still(d)[14:76, 10:72]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))
    if not QUICK:
        one = np.concatenate([np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg) for d, _ in DIRS], 1)
                              for bg in (BG_DARK, BG_SAND)], 0)
        save_rgba(os.path.join(VIEWS, "at_1x.png"), one)

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            save_rgba(os.path.join(curdir, f"{UNIT}_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"{UNIT}_{d}_{a}.png")))
    for cmd in (["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--unit={UNIT}", f"--cell={CELL}",
                 "--scale=3", "--bg=" + BG_DARK, curdir, OUT],
                ["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}",
                 f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--dirs=se,ne,s,e,n,sw,w,nw", OUT],
                # walk_attack.gif: the attack beside the walking cast, a row a direction
                ["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "walk_attack.gif"), f"--unit={UNIT}",
                 f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--anims=attack,walk_attack", "--dirs=se,ne,s,e,n,sw,w,nw", OUT]):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            print(TAG, (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(TAG, "gif failed:", ex)
if not PARTIAL:
    family_sheet()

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
    print(TAG, "wrote", os.path.join(OUT, f"{UNIT}.blend"))
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
