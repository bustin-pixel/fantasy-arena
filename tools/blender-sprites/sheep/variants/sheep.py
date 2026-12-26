"""The Mage's SHEEP (unit id sheep): what Polymorph turns somebody into. A round ball of dirty cream wool on four short
black legs, a long black face, ears out to the sides, a tuft of wool between them.
A table for ../beast.py. Units: 1.0 is about the height of the poll. Forward is -Y, its left is +X.
The look is the game's hand-drawn sheep (src/assets/sprites.ts, drawSheep): fleece #eceae3, face #3a3530, legs #2a2622.
It only ever stands (a sheep cannot act) and dies: the game uses the still, the idle, the death and the corpse."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)

HIP, SHO = (0.215, 0.565), (-0.215, 0.575)
HALF, RX, RZ, MID = 0.470, 0.300, 0.255, 0.585      # the fleece: half its length, half its width and height, the height of its middle


def _girth(y):
    """How full the fleece is there, 0..1: a barrel with round ends."""
    q = min(abs(y) / HALF, 1.0)
    return (1 - q ** 2.6) ** (1 / 2.2)


def _curl(name, on, at, size, grp, reg="fur"):
    return dict(name=name, on=on, size=size, at=at, n=(0.95, 0.95), U=14, V=8, reg=reg, grp=grp)


def _fleece():
    """Locks of wool in staggered rings round the barrel."""
    out, k = [], 0
    rings = [(-0.445, 5), (-0.270, 8), (-0.090, 9), (0.090, 9), (0.270, 8), (0.445, 5)]
    for j, (y, n) in enumerate(rings):
        g = _girth(y)
        for i in range(n):
            a = 2 * math.pi * (i + (0.5 if j % 2 else 0.0)) / n
            x, z = math.sin(a) * RX * g, math.cos(a) * RZ * g
            if z < -0.17:                       # under the belly nobody sees them
                continue
            on, (oy, oz) = ("P", HIP) if y > 0 else ("C", SHO)
            s = 0.205 + 0.03 * math.sin(k * 2.7)
            out.append(_curl(f"w{j}_{i}", on, (x, y - oy, MID + z - oz), (s, s * 1.02, s * 0.94), f"wool{(i + 2 * j) % 3}"))
            k += 1
    out.append(_curl("w_rump", "P", (0.0, 0.485 - HIP[0], 0.0), (0.24, 0.16, 0.24), "wool1"))
    # the ruff: where the neck comes out of the fleece
    for i, (x, y, z, s) in enumerate([(0.0, -0.42, 0.21, 0.28), (0.12, -0.46, 0.13, 0.22), (-0.12, -0.46, 0.13, 0.22), (0.0, -0.52, 0.10, 0.22),
                                      (0.10, -0.47, -0.02, 0.23), (-0.10, -0.47, -0.02, 0.23)]):
        out.append(_curl(f"ruff{i}", "C", (x, y - SHO[0], z), (s, s, s), f"wool{(i + 1) % 3}"))
    return out


_LEG_UP = [(0.05, 0.085, 0.095), (0.0, 0.092, 0.105), (-0.10, 0.078, 0.082), (-0.20, 0.052, 0.054)]
_LEG_LO = [(0.02, 0.050, 0.052), (-0.09, 0.043, 0.045), (-0.19, 0.041, 0.043)]
_HOOF = dict(size=(0.105, 0.125, 0.10), at=(0.0, -0.014, 0.050))

V = dict(
    id="sheep",
    s_px=32.0,
    centre_y=-0.20,
    current={},
    outline="17110f",
    ramps=dict(  # shadow, base, light, highlight
        fur=("8a7d6d", "b9ae9b", "dcd4c2", "f1ecdf"),             # the fleece
        furdk=("1f1917", "322a27", "463c37", "5a4e47"),          # the face, the ears and the legs
        furdp=("120e0d", "1f1917", "322a27", "463c37"),          # the hooves
        pale=("322a27", "463c37", "5a4e47", "5a4e47"),           # the bridge of the nose, a shade lighter
        nose=("0d0a0a", "17110f", "322a27", "322a27"),
        claw=("120e0d", "1f1917", "322a27", "322a27"),
        mouth=("0d0a0a", "0d0a0a", "0d0a0a", "0d0a0a"),
        teeth=("b9ae9b", "dcd4c2", "f1ecdf", "f1ecdf"),
        earin=("6b4a47", "6b4a47", "6b4a47", "6b4a47"),
    ),
    eye=("e9dfc2", None),
    # round pale eyes with a dark pupil, by hand for each view that shows one ('@': the eye's own point; 'O': the same,
    # but not drawn, as it lies on the very edge of the face; 0: its left eye, 1: its right)
    eyes_big=dict(cols={"@": "efe6cc", "w": "efe6cc", "k": "0d0a0a"}, tol=0.12,
                  pat={(0, 0): [" wwO", " kw "], (0, 1): ["Oww ", " wk "], (45, 1): ["@w", "wk"], (90, 1): ["@w", "wk"],
                       (270, 0): ["w@", "kw"], (315, 0): ["w@", "kw"]}),
    trail=("8a7d6d", "b9ae9b", "dcd4c2"),
    tones=dict(fur=(-0.02, 0.42, 0.86), furdk=(0.06, 0.60, 9.0), furdp=(0.02, 0.58, 9.0), pale=(-0.02, 0.50, 9.0)), far_drop=1,
    groups=["wool0", "wool1", "wool2", "poll"],
    line_soft=("6f6457", ["body", "wool0", "wool1", "wool2", "poll"]),
    gap_list=[("wool0", "wool1", 0.040), ("wool0", "wool2", 0.040), ("wool1", "wool2", 0.040),
              ("body", "wool0", 0.040), ("body", "wool1", 0.040), ("body", "wool2", 0.040),
              ("poll", "head", 0.012), ("poll", "ear", 0.012)],
    # ---- the spine: a short barrel
    hip=HIP, sho=SHO, zc=0.56, lie_z=0.25,
    trunk=[(-0.55, 0.10, 0.10, 0.0), (-0.45, 0.17, 0.155, 0.0), (-0.20, 0.225, 0.205, 0.0), (0.20, 0.25, 0.225, 0.0), (0.80, 0.25, 0.225, 0.0),
           (1.20, 0.225, 0.205, 0.0), (1.45, 0.17, 0.155, 0.0), (1.55, 0.10, 0.10, 0.0)],
    trunk_n=2.1,
    lumps=_fleece() + [
        # the head (origin: the middle of the skull): a long, narrow, blunt wedge
        dict(name="skull", on="H", size=(0.290, 0.320, 0.270), at=(0.0, -0.010, 0.0), n=(0.95, 0.95), reg="furdk", grp="head"),
        dict(name="snout", on="H", size=(0.195, 0.360, 0.185), at=(0.0, -0.195, -0.040), n=(0.85, 0.9), reg="furdk", grp="head", caster=False),
        dict(name="jaw", on="J", size=(0.140, 0.300, 0.085), at=(0.0, -0.165, -0.125), reg="furdk", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.095, 0.220, 0.020), at=(0.0, -0.175, -0.096), reg="mouth", grp="jaw", caster=False),
        # the ears: long leaves held straight out to the sides, drooping a little at the tips
        dict(name="ear_l", on="EL", kind="cone", path=[(0.105, 0.030, 0.070), (0.225, 0.030, 0.070), (0.325, 0.030, 0.030)], r=(0.070, 0.022),
             flat=0.45, up=(0, 1, 0.9), reg="furdk", grp="ear", caster=False),
        dict(name="ear_r", on="ER", kind="cone", path=[(-0.105, 0.030, 0.070), (-0.225, 0.030, 0.070), (-0.325, 0.030, 0.030)], r=(0.070, 0.022),
             flat=0.45, up=(0, 1, 0.9), reg="furdk", grp="ear", caster=False),
        # the tuft between them, and wool down the back of the head
        _curl("poll0", "H", (0.0, 0.045, 0.128), (0.200, 0.160, 0.140), "poll"),
        _curl("poll1", "H", (0.0, 0.110, 0.115), (0.245, 0.205, 0.190), "poll"),
        _curl("poll2", "H", (0.0, 0.150, -0.030), (0.255, 0.190, 0.230), "poll"),
    ],
    head_at=(0.0, -0.385, 0.300), head_pitch=34.0, head_scale=1.20, jaw_rest=0.0,
    jaw_at=(0.0, -0.02, -0.080), ear_at=(0.10, 0.045, 0.060),
    eyes=((0.104, -0.128, 0.000), (1.0, -0.75, 0.25)),
    neck=dict(at=(0.0, -0.12, 0.02), d0=(0.0, -0.8, 0.6), to=(0.0, 0.06, -0.03), d1=(0.0, -0.9, 0.45),
              secs=[(-0.4, 0.17, 0.17, 0.0), (0.0, 0.175, 0.175, 0.0), (0.5, 0.150, 0.150, 0.0), (1.0, 0.120, 0.120, 0.0), (1.2, 0.07, 0.07, 0.0)]),
    # the tail: a short woolly stub
    tail=dict(at=(0.0, 0.300, 0.060), d0=(0.0, 0.8, 0.1), vec=(0.0, 0.055, -0.150), d1=(0.0, 0.0, -1.0),
              secs=[(-0.3, 0.045, 0.045, 0.0), (0.0, 0.055, 0.055, 0.0), (0.6, 0.062, 0.062, 0.0), (1.0, 0.050, 0.050, 0.0), (1.15, 0.018, 0.018, 0.0)]),
    # ---- the legs: thin black sticks out of a woolly thigh
    fore=dict(joint=(0.145, -0.01, -0.130), ua=0.200, fa=0.190, wrist=(0.0, 0.012, 0.080), pole=(0.0, 1.0, 0.0),
              ua_sec=_LEG_UP, fa_sec=_LEG_LO, paw=_HOOF, claws=[], lower="furdk", upper="fur", paw_reg="furdp"),
    hind=dict(joint=(0.150, 0.03, -0.120), ua=0.205, fa=0.190, wrist=(0.0, 0.030, 0.095), pole=(0.0, -1.0, 0.2),
              ua_sec=_LEG_UP, fa_sec=_LEG_LO, paw=_HOOF, mt=(0.041, 0.043), claws=[], lower="furdk", upper="fur", paw_reg="furdp"),
    paws=dict(fl=(0.150, -0.250, 4.0), fr=(-0.150, -0.215, -4.0), hl=(0.155, 0.265, 4.0), hr=(-0.155, 0.300, -4.0)),
    gaps=dict(leg_body=0.045, head_body=0.030),
    # ---- the clips
    # idle: it chews the cud (twice round: the head dips and tilts with the jaw), breathes, and on 4 the left ear flicks and the tail wags
    idle=[dict(breath=b, ears=(el, 0.0), head=(0.0, 0.0, hz), h=(0.0, 0.0, hr), jaw=j, tail=(tl, 0.0))
          for (b, el, hz, hr, j, tl) in [(0.0, 0, 0.0, 0, 0, 0), (0.3, 0, -0.018, 3, 8, 0), (0.7, 0, -0.030, 4, 13, 0), (1.0, 14, -0.012, 1, 5, 10),
                                         (0.9, 40, 0.0, 0, 0, 24), (0.6, 18, -0.018, -3, 8, -22), (0.3, 0, -0.030, -4, 13, 12), (0.1, 0, -0.012, -1, 5, 0)]],
    gait=dict(duty=0.55, stride=0.18, lift=0.07, flex=30.0, phase=dict(fl=0.0, hr=0.04, fr=0.5, hl=0.54), hind_fwd=0.0),
    walk=[dict(bz=bz, h=(0.0, hp, 0.0)) for (bz, hp) in [(0, 0), (-1, 2), (0, 0), (1, -2), (0, 0), (-1, 2), (0, 0), (1, -2)]],
    attack=[None] * 8,                                            # a sheep never attacks
    trail_bulge=(0.0, 0.0, 0.0),
    # death: a start, the legs give, over on its side with its legs out stiff
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -3, 3), h=(5, -16, 5), jaw=16, ears=(30, 30), tail=(0.0, 20.0)),
        dict(bzu=-0.06, c=(0, 2, -2), h=(3, 4, 3), jaw=12, ears=(35, 35), fall=0.12, free=0.15),
        dict(bzu=-0.12, h=(0, 6, 0), jaw=10, ears=(35, 35), fall=0.38, free=0.5),
        dict(bzu=-0.15, h=(0, 6, 0), jaw=8, ears=(30, 30), fall=0.74, free=0.9, blink=1),
        dict(bzu=-0.15, h=(0, 6, 0), jaw=6, ears=(30, 30), fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.15, h=(0, 6, 0), jaw=6, ears=(30, 30), fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.15, h=(0, 6, 0), jaw=6, ears=(30, 30), fall=1.0, free=1.0, blink=1),
    ],
    limp=dict(down_f=(0.04, -0.09, -0.44, 20), down_h=(0.04, 0.06, -0.44, 15), up_f=(0.22, -0.12, -0.41, 25), up_h=(0.22, 0.03, -0.41, 20)),
    dead_head=(0.06, -0.02, -0.10),
    turn={0: 38.0, 180: -38.0},
)


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk, neck and tail: x across, y along (0..1), z up from the middle)."""
    sn = names == "snout"
    reg[sn & (y < -0.335) & (np.abs(np.abs(x) - 0.040) < 0.022) & (z > -0.070) & (z < -0.020)] = R["nose"]          # the nostrils
    reg[((names == "ear_l") | (names == "ear_r")) & (y < 0.045) & (np.abs(x) > 0.150) & (np.abs(x) < 0.270)] = R["earin"]
    return reg
