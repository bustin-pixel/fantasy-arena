"""The Hunter's WAR BOAR (unit id boar): a low, heavy, russet boar -- a high shoulder hump, a black bristle ridge
down the spine, a long wedge of a head carried low, a flat snout and two tusks.
A table for ../beast.py. Units: 1.0 is about the height of the hump. Forward is -Y, its left is +X.
The look is the game's hand-drawn boar (src/assets/sprites.ts, drawBoar): boar brown #6b4423 from the unit's data,
the ridge and the hooves its near-black #2b1c10, the tusks the data's accent #d6d3d1."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)


def _bristle(name, on, y, z0, z1, lean=0.07, r=0.085, grp="body"):
    """One tooth of the ridge: a flat blade standing on the spine, leaning back."""
    return dict(name=name, on=on, kind="cone", path=[(0.0, y, z0), (0.0, y + lean * 0.45, (z0 + z1) / 2), (0.0, y + lean, z1)],
                r=(r, 0.014), flat=0.52, up=(0, 1, 0), reg="furdp", grp=grp, caster=False)


_H = 1.20        # the head is written at scale 1 and enlarged here (the ears are one-sided parts, which beast.py does not scale)


def _h(d):
    d = dict(d)
    for k in ("size", "at", "r"):
        if k in d:
            d[k] = tuple(v * _H for v in d[k])
    if "path" in d:
        d["path"] = [tuple(v * _H for v in p) for p in d["path"]]
    return d


def _hv(v):
    return tuple(c * _H for c in v)


V = dict(
    id="boar",
    s_px=32.0,
    centre_y=-0.31,
    current={},                      # the game has no pixel boar yet
    outline="1e120a",
    ramps=dict(  # shadow, base, light, highlight
        fur=("432a17", "6b4423", "7f5230", "99683a"),
        furdk=("2b1c10", "432a17", "58391f", "6b4423"),          # the belly, the lower legs, the jaw
        furdp=("17100b", "2b1c10", "3a2718", "432a17"),          # the bristle ridge and the hooves
        pale=("8a5a42", "b8825e", "d6a384", "d6a384"),           # the flat of the snout
        nose=("0d0b12", "17141f", "2b1c10", "2b1c10"),
        claw=("98909f", "b4bdc9", "dde3ec", "dde3ec"),
        mouth=("5d3b2e", "5d3b2e", "5d3b2e", "5d3b2e"),
        teeth=("a89e7f", "d6d3d1", "f1efec", "f1efec"),
        earin=("3d272a", "3d272a", "3d272a", "3d272a"),
    ),
    eye=("0d0b12", "b8825e"),
    trail=("432a17", "b4bdc9", "dde3ec"),
    tones=dict(fur=(0.05, 0.58, 0.90), furdk=(0.06, 0.62, 9.0), furdp=(0.02, 0.58, 9.0), pale=(-0.02, 0.50, 9.0)), far_drop=1,
    # ---- the spine: deep in the chest, sloping down to a smaller rump
    hip=(0.25, 0.585), sho=(-0.25, 0.65), zc=0.62, lie_z=0.27,
    trunk=[(-0.43, 0.09, 0.09, -0.01), (-0.40, 0.17, 0.16, 0.0), (-0.30, 0.235, 0.215, 0.0), (-0.10, 0.275, 0.245, 0.0), (0.25, 0.295, 0.265, 0.0),
           (0.60, 0.31, 0.29, 0.015), (0.90, 0.32, 0.315, 0.02), (1.12, 0.30, 0.30, 0.02), (1.26, 0.22, 0.22, 0.0),
           (1.34, 0.08, 0.09, -0.02)],
    trunk_n=2.2,
    lumps=[
        dict(name="hump", on="C", size=(0.45, 0.52, 0.36), at=(0.0, 0.02, 0.255), reg="fur", grp="body"),
        # the bristle ridge: from the poll, highest over the hump, dying out before the hips
        _bristle("br0", "C", -0.25, 0.22, 0.44, lean=0.06),
        _bristle("br1", "C", -0.12, 0.30, 0.565),
        _bristle("br2", "C", 0.01, 0.33, 0.60),
        _bristle("br3", "C", 0.14, 0.31, 0.555),
        _bristle("br4", "C", 0.27, 0.26, 0.475),
        _bristle("br5", "C", 0.39, 0.21, 0.385),
        _bristle("br6", "P", -0.06, 0.16, 0.315, r=0.075),
        _h(_bristle("br7", "H", 0.10, 0.10, 0.275, lean=0.06, r=0.07, grp="head")),
        # the head (origin: the middle of the skull): a deep wedge, no neck to speak of
        _h(dict(name="skull", on="H", size=(0.42, 0.46, 0.44), at=(0.0, 0.0, 0.0), n=(0.95, 0.95), reg="fur", grp="head")),
        _h(dict(name="snout", on="H", size=(0.255, 0.50, 0.245), at=(0.0, -0.250, -0.062), n=(0.85, 0.9), reg="fur", grp="head", caster=False)),
        _h(dict(name="disc", on="H", size=(0.215, 0.07, 0.200), at=(0.0, -0.487, -0.066), n=(0.7, 0.9), reg="pale", grp="head", caster=False)),
        _h(dict(name="jaw", on="J", size=(0.19, 0.40, 0.09), at=(0.0, -0.230, -0.172), reg="furdk", grp="jaw", caster=False)),
        _h(dict(name="gullet", on="J", size=(0.13, 0.30, 0.022), at=(0.0, -0.245, -0.140), reg="mouth", grp="jaw", caster=False)),
        _h(dict(name="cheek", on="H", sym=True, size=(0.18, 0.27, 0.29), at=(0.150, 0.03, -0.085), reg="fur", grp="head", caster=False)),
        _h(dict(name="brow", on="H", sym=True, kind="cone", path=[(0.195, -0.085, 0.135), (0.120, -0.165, 0.115), (0.035, -0.200, 0.070)], r=(0.036, 0.030),
                reg="furdk", grp="head", caster=False)),
        # the ears: upright leaves that open forwards and outwards (one part a side: the flat turns with the side)
        _h(dict(name="ear_l", on="EL", kind="cone", path=[(0.130, 0.05, 0.13), (0.178, 0.07, 0.245), (0.208, 0.09, 0.350)], r=(0.078, 0.012),
                flat=0.45, up=(-1, -1, 0), reg="furdk", grp="ear", caster=False)),
        _h(dict(name="ear_r", on="ER", kind="cone", path=[(-0.130, 0.05, 0.13), (-0.178, 0.07, 0.245), (-0.208, 0.09, 0.350)], r=(0.078, 0.012),
                flat=0.45, up=(-1, 1, 0), reg="furdk", grp="ear", caster=False)),
        # the tusks: out of the lower jaw, up and out past the snout (they ride the head, so they do not drop when the mouth opens)
        _h(dict(name="tusk", on="H", sym=True, kind="cone", path=[(0.090, -0.325, -0.150), (0.138, -0.370, -0.085), (0.160, -0.372, 0.020)], r=(0.040, 0.011),
                reg="teeth", grp="head", caster=False)),
    ],
    head_at=(0.0, -0.30, -0.075), head_pitch=12.0, head_scale=1.0, jaw_rest=0.0,
    jaw_at=_hv((0.0, -0.05, -0.13)), ear_at=_hv((0.14, 0.05, 0.14)),
    eyes=(_hv((0.134, -0.150, 0.060)), (0.7, -1.0, 0.25)),
    neck=dict(at=(0.0, -0.08, 0.02), d0=(0.0, -1.0, -0.15), to=_hv((0.0, 0.10, 0.01)), d1=(0.0, -1.0, -0.30),
              secs=[(-0.5, 0.27, 0.30, 0.0), (0.0, 0.275, 0.305, 0.02), (0.5, 0.26, 0.285, 0.02), (1.0, 0.235, 0.255, 0.0), (1.45, 0.15, 0.15, 0.0)]),
    # the tail: a short hooked whip off the top of the rump
    tail=dict(at=(0.0, 0.215, 0.115), d0=(0.0, 0.85, 0.50), vec=(0.0, 0.10, -0.11), d1=(0.0, -0.25, -1.0),
              secs=[(-0.3, 0.03, 0.03, 0.0), (0.0, 0.042, 0.042, 0.0), (0.6, 0.036, 0.036, 0.0), (0.95, 0.05, 0.05, 0.0), (1.12, 0.014, 0.014, 0.0)]),
    # ---- the legs: short; heavy at the shoulder and the ham, thin at the cannon, a black hoof
    fore=dict(joint=(0.195, 0.0, -0.08), ua=0.275, fa=0.260, wrist=(0.0, 0.02, 0.08), pole=(0.06, 1.0, 0.0),
              ua_sec=[(0.06, 0.11, 0.15), (0.0, 0.135, 0.175), (-0.14, 0.105, 0.115), (-0.275, 0.080, 0.084)],
              fa_sec=[(0.02, 0.080, 0.084), (-0.13, 0.072, 0.074), (-0.260, 0.066, 0.068)],
              paw=dict(size=(0.155, 0.175, 0.11), at=(0.0, -0.022, 0.055)), claws=[], lower="furdk", upper="fur", paw_reg="furdp"),
    hind=dict(joint=(0.185, 0.02, -0.04), ua=0.235, fa=0.225, wrist=(0.0, 0.07, 0.17), pole=(0.05, -1.0, 0.30),
              ua_sec=[(0.07, 0.13, 0.19), (0.0, 0.155, 0.225), (-0.12, 0.122, 0.15), (-0.235, 0.085, 0.09)],
              fa_sec=[(0.02, 0.085, 0.09), (-0.12, 0.074, 0.076), (-0.225, 0.066, 0.068)],
              paw=dict(size=(0.150, 0.17, 0.11), at=(0.0, -0.022, 0.055)), mt=(0.064, 0.068), claws=[],
              lower="furdk", upper="fur", paw_reg="furdp"),
    paws=dict(fl=(0.222, -0.295, 4.0), fr=(-0.222, -0.250, -4.0), hl=(0.200, 0.310, 4.0), hr=(-0.200, 0.360, -4.0)),
    gaps=dict(leg_body=0.045, head_body=0.045),
    # ---- the clips
    # idle: heavy breathing in the flank; on 3 he lifts his head a touch, on 4 he snorts (the head jerks down, the right ear
    # flicks, the tail whips), and settles
    idle=[dict(breath=b, c_z=u, ears=(0.0, er), h=(0.0, hp, 0.0), head=(0.0, 0.0, hz), jaw=j, tail=(tl, tu))
          for f, (b, u, er, hp, hz, j, tl, tu) in enumerate([
              (0.0, 0, 0, 0, 0.0, 0, 0, 0), (0.4, 0, 0, 0, 0.0, 0, 0, 0), (0.9, 1, 0, -1, 0.0, 0, 0, 0), (1.0, 1, 0, -3, 0.012, 0, 10, 6),
              (0.8, 1, 34, 4, -0.012, 6, 24, 14), (0.45, 0, 12, 1, 0.0, 2, -10, 4), (0.15, 0, 0, 0, 0.0, 0, 0, 0), (0.0, 0, 0, 0, 0.0, 0, 0, 0)])],
    # walk: a quick, short-legged trot in diagonal pairs; the heavy head nods, the tail is up
    gait=dict(duty=0.52, stride=0.25, lift=0.105, flex=40.0, phase=dict(fl=0.0, hr=0.04, fr=0.5, hl=0.54), hind_fwd=-0.01),
    walk=[dict(bz=bz, c=(2.0 * _C((f - 1) / 8), 0.0, 0.0), p=(-2.5 * _C((f - 1) / 8), 0.0, 0.0),
               head=(0.0, -0.010, hz * 0.030), h=(0.0, hp, 0.0), tail=(8.0 * _C((f - 2) / 8), 16.0 + tl), ears=(14.0, 14.0))
          for f, (bz, hz, hp, tl) in enumerate([(0, 0, 0, 0), (-1, -1, 2, 5), (0, 0, 0, 8), (1, 0, -2, 3),
                                                (0, 0, 0, 0), (-1, -1, 2, 5), (0, 0, 0, 8), (1, 0, -2, 3)])],
    # attack: a tusk gore. He sinks back on his haunches, pulls his head in and tucks his chin, then drives up and forward:
    # the snout rips UPWARD, the tusks leading (the blow is frame 3), the forelegs straightening with the heave.
    # Held, then down. No hoof leaves the ground. (The head is not dropped to the ground in the wind-up: facing the camera
    # the snout is already the lowest thing in the picture, and it has nowhere lower to go.)
    attack=[
        None,
        dict(by=0.028, p=(0, -3, 0), p_z=-1, head=(0.0, 0.045, -0.010), h=(0, 5, 0), ears=(28, 28), tail=(0.0, 10.0)),
        dict(by=0.052, p=(0, -6, 0), p_z=-2, rise=-1, head=(0.0, 0.092, -0.022), h=(-3, 10, -5), ears=(48, 48), tail=(0.0, 18.0)),
        dict(by=-0.040, rise=4, p=(0, 2, 0), c=(0, -4, 0), c_y=-0.05, head=(0.0, -0.055, 0.090), h=(4, -23, 8), jaw=12, ears=(50, 50),
             tail=(0.0, 40.0)),
        dict(by=-0.036, rise=3, p=(0, 2, 0), c=(0, -3, 0), c_y=-0.05, head=(0.0, -0.048, 0.102), h=(6, -27, 11), jaw=7, ears=(50, 50),
             tail=(6.0, 34.0)),
        dict(by=-0.014, bz=-1, rise=0, c=(0, 2, 0), c_y=-0.015, head=(0.0, -0.035, 0.040), h=(2, -8, 3), jaw=2, ears=(32, 32), tail=(-5.0, 16.0)),
        dict(by=0.0, head=(0.0, -0.006, -0.004), h=(0, 1, 0), ears=(12, 12), tail=(0.0, 5.0)),
        None,
    ],
    trail_bulge=(0.0, 0.0, 0.0),
    # death: struck, the short legs give, he rolls on to his side and lies still
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -4, 5), h=(7, -14, 6), jaw=14, ears=(40, 40), tail=(0.0, 30.0)),
        dict(bzu=-0.10, c=(0, 3, -3), p=(0, 0, 3), h=(4, 6, 3), jaw=10, ears=(50, 50), tail=(0.0, 12.0), fall=0.10, free=0.15),
        dict(bzu=-0.19, c=(0, 2, 0), h=(0, 8, 0), jaw=8, ears=(50, 50), tail=(0.0, -6.0), fall=0.36, free=0.5),
        dict(bzu=-0.23, h=(0, 9, 0), jaw=6, ears=(50, 50), tail=(0.0, -14.0), fall=0.72, free=0.9, blink=1),
        dict(bzu=-0.23, h=(0, 10, 0), jaw=5, ears=(50, 50), tail=(0.0, -18.0), fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.23, h=(0, 10, 0), jaw=5, ears=(50, 50), tail=(0.0, -18.0), fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.23, h=(0, 10, 0), jaw=5, ears=(50, 50), tail=(0.0, -18.0), fall=1.0, free=1.0, blink=1),
    ],
    limp=dict(down_f=(0.03, -0.13, -0.42, 35), down_h=(0.03, -0.05, -0.38, 30), up_f=(0.32, -0.18, -0.32, 40), up_h=(0.32, -0.09, -0.30, 35)),
    dead_head=(0.08, -0.03, -0.06),
    turn={0: 38.0, 180: -38.0},
)


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk, neck and tail: x across, y along (0..1), z up from the middle)."""
    fur = reg == R["fur"]
    tr = names == "trunk"
    reg[tr & fur & (z < -0.105 - 0.03 * np.clip(y, 0, 1))] = R["furdk"]                 # the belly
    reg[tr & (z > 0.16) & (np.abs(x) < 0.065) & (y > 0.05)] = R["furdp"]                # the root of the ridge, along the spine
    nk = names == "neck"
    reg[nk & fur & (z < -0.09)] = R["furdk"]                                           # the throat
    reg[nk & (z > 0.15) & (np.abs(x) < 0.065)] = R["furdp"]
    reg[(names == "hump") & (np.abs(x) < 0.065) & (z > 0.30)] = R["furdp"]
    reg[names == "tail"] = R["furdk"]
    reg[(names == "tail") & (y > 0.80)] = R["furdp"]                                    # the tuft
    # the face: a dark jowl, the flat of the snout with two nostrils
    for n in ("cheek_l", "cheek_r"):
        reg[(names == n) & (z < -0.165)] = R["furdk"]
    reg[(names == "snout") & (z < -0.150)] = R["furdk"]
    dc = names == "disc"
    reg[dc & (y < -0.585) & (np.abs(np.abs(x) - 0.052) < 0.026) & (np.abs(z + 0.072) < 0.034)] = R["nose"]
    return reg
