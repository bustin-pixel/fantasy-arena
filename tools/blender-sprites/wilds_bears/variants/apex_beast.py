"""The Wilds' APEX BEAST (unit id apex_beast): the great predator, a colossal, ancient bear the forest has begun to grow over.
A table for ../beast.py. Units as the Grizzly's; forward is -Y, its left is +X. Drawn in a 112 cell, feet on row 104.
Its own creature, not a big Grizzly: nearly all of it is shoulder -- a mountain of a hump with moss on it, a snapped spear and two arrows
grown into the hide -- over a back that falls away to low haunches; a long, low, skull-like head thrust out in front with a heavy
underbite and great crooked tusks; burning amber eyes in dark sockets; four old claw scars; a coat hanging in ropes to its knees; claws like
bone sickles. Dark umber and ash where the Grizzly is tawny and silver."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)


def _r(i):
    v = math.sin(i * 12.9898 + 9.733) * 43758.5453
    return v - math.floor(v)


TUFTS = []
_n = [0]


def _t(**k):
    TUFTS.append(k)


def _j(a, b):
    _n[0] += 1
    return a + (b - a) * _r(_n[0])


# the ridge of the hump and the spine behind it: coarse, standing clumps
for _tt, _o in [(1.12, 0.06), (1.00, 0.14), (0.86, 0.17), (0.72, 0.14), (0.58, 0.07), (0.42, 0.0), (0.24, 0.0), (0.06, 0.0)]:
    _t(t=_tt, ang=_j(-14, 14), out=_o, len=_j(0.17, 0.24), w=0.080, th=0.045, way=(_j(-0.3, 0.3), -1, 0.1), lift=_j(0.045, 0.080), reg="moss" if 0.70 < _tt < 0.90 else "fur")
for _s in (1, -1):
    # the mantle over the shoulders: two rows of long ropes
    for _tt, _a in [(1.04, 40), (0.90, 34), (0.74, 40), (0.56, 34)]:
        if _s > 0 and _tt > 1:                       # (the scars: no coat grows over them)
            continue
        _t(t=_tt + _j(-0.03, 0.03), ang=_s * _a, out=0.09, len=_j(0.22, 0.30), w=0.085, th=0.045, way=(_s * 0.4, -1, -0.5), lift=0.045, reg="fur")
    for _tt, _a in [(1.02, 72), (0.88, 80), (0.74, 70), (0.60, 82), (0.46, 66)]:
        if _s > 0 and _tt > 1:
            continue
        _t(t=_tt + _j(-0.02, 0.02), ang=_s * _a, out=0.01, len=_j(0.26, 0.36), w=0.080, th=0.045, way=(_s * 0.1, -0.55, -1.0), lift=0.045,
           sag=(0, 0, -0.04), reg="fur")
    # the flank and haunch
    for _tt, _a in [(0.34, 78), (0.22, 48), (0.12, 74), (-0.02, 56), (-0.14, 80)]:
        _t(t=_tt, ang=_s * (_a + _j(-6, 6)), len=_j(0.20, 0.28), w=0.080, th=0.040, way=(_s * 0.1, -0.8, -0.8), lift=0.040, reg="fur")
    # the belly's curtain
    for _tt in [0.92, 0.80, 0.68, 0.56, 0.44, 0.32, 0.20, 0.08]:
        _t(t=_tt + _j(-0.02, 0.02), ang=_s * _j(112, 136), len=_j(0.18, 0.30), w=0.065, th=0.040, way=(_s * 0.05, -0.30, -1.0), lift=0.02,
           sag=(0, 0, -0.05), reg="furdk")
    # the ruff: ropes of mane hanging from behind the jaw
    for _tt, _a in [(0.50, 58), (0.62, 88), (0.52, 112), (0.62, 140)]:
        if _s > 0 and _a in (58, 88):
            continue
        _t(host="neck", t=_tt, ang=_s * _a, len=_j(0.24, 0.32), w=0.080, th=0.045, way=(_s * 0.25, -0.8, -0.9), lift=0.055,
           sag=(0, 0, -0.05), reg="fur")
for _tt, _a, _l in [(0.58, 172, 0.26), (0.40, 188, 0.30), (0.70, 184, 0.20)]:
    _t(host="neck", t=_tt, ang=_a, len=_l, w=0.080, th=0.045, way=(0, -0.35, -1), lift=0.03, sag=(0, 0, -0.04), reg="furdk")
for _tt, _a in [(0.55, 8), (0.30, -14)]:
    _t(host="neck", t=_tt, ang=_a, len=0.22, w=0.085, th=0.045, way=(0, -1, 0.1), lift=0.045, reg="fur")
# moss that has let itself down from the crest over the hump's sides: small tongues, close under the patch painted on the hump
for _tt, _a, _o, _l in [(0.96, 15, 0.14, 0.13), (0.84, -22, 0.14, 0.17), (0.72, 15, 0.14, 0.14), (0.88, 23, 0.13, 0.13)]:
    _t(t=_tt, ang=_a, out=_o + 0.014, len=_l, w=0.060, th=0.035, way=((0.7 if _a > 0 else -0.7), -0.7, -0.5), lift=0.022, reg="moss")


def _claws(xs, y0, y1, z0, k=1.10):
    return [((x, y0, z0), (x * k, y1, 0.012)) for x in xs]


# the four scars: down over the left side of its chest, side by side
_WELTS = [dict(name=f"welt{i}", reg="scar", r=(0.015, 0.013),
               path=[(0.43 - 0.070 * i - 0.10 * u, 0.25 - 0.03 * i - 0.54 * u) for u in [k / 11 for k in range(12)]])
          for i in range(4)]

V = dict(
    id="apex_beast",
    cell=112,
    s_px=45.0,
    centre_y=-0.33,
    current={},                      # the game has no pixel Apex Beast: it is drawn by hand (drawApexBeast)
    outline="1b110b",
    ramps=dict(  # shadow, base, light, highlight
        fur=("3a2616", "573a21", "76522e", "9a7344"),
        furdk=("26180e", "3a2616", "573a21", "76522e"),
        furdp=("1b110b", "26180e", "3d2a1d", "573a21"),
        ash=("573a21", "7d6a50", "a1907a", "a1907a"),                # the grey of its age: the muzzle, the ends of the mane
        pale=("5f4d3a", "7d6a50", "a1907a", "a1907a"),
        nose=("120d0c", "211a1a", "4b4142", "4b4142"),
        claw=("a68d62", "d8c194", "f5e0b8", "f5e0b8"),
        teeth=("a68d62", "f5e0b8", "f5e0b8", "f5e0b8"),
        mouth=("4a1714", "4a1714", "4a1714", "4a1714"),
        earin=("26180e", "26180e", "26180e", "26180e"),
        moss=("2e331b", "4a5228", "6c7236", "6c7236"),
        wood=("3d2a1d", "7d6a50", "a68d62", "a68d62"),
        earth=("26180e", "3d2a1d", "5f4d3a", "5f4d3a"),              # (the entrance: what has grown over it while it slept)
        leaf=("8a3d14", "d06a1c", "d06a1c", "d06a1c"),
        scar=("8f5a48", "c08a70", "c08a70", "c08a70"),
        iron=("5a606b", "9aa2ad", "9aa2ad", "9aa2ad"),
    ),
    regions=[("ash", 1.0, 0.0, 0.62, 9.0, -1, True), ("moss", 1.1, 0.08, 0.66, 9.0, 2, True), ("wood", 1.9, -0.05, 0.50, 9.0, -1, False),
             ("earth", 1.1, 0.08, 0.68, 9.0, 2, True), ("leaf", 1.7, 0.1, 9.0, 9.0, -1, False), ("scar", 2.1, -0.10, 0.9, 9.0, -1, False), ("iron", 1.9, 0.1, 9.0, 9.0, -1, False)],
    eye=("ffb43a", None),
    eye_px=[(0, 0, "ffe08a"), (1, 0, "ffb43a"), (0, 1, "ffb43a"), (1, 1, "d06a1c"), (2, 0, "8a3d14")],
    eye_px2=[(0, 0, "fff3c4"), (1, 0, "ffe08a"), (0, 1, "ffe08a"), (1, 1, "ffb43a"), (2, 0, "d06a1c"), (2, -1, "8a3d14")],
    eyes_by_still=True,
    clean_lines=7,
    specks=dict(claw=5, teeth=2, mouth=2, scar=4, iron=3),
    crease=dict(gap=0.028),
    trail=("7d6a50", "d8c194", "f5e0b8"),
    trail_legs=("fr", "fl"),
    tones=dict(fur=(0.05, 0.66, 9.0), furdk=(0.05, 0.68, 9.0), furdp=(0.05, 0.62, 9.0), pale=(-0.02, 0.55, 9.0)),
    # ---- the spine: a mountain at the shoulders, falling away to low haunches
    hip=(0.42, 0.60), sho=(-0.30, 0.76), zc=0.72, lie_z=0.36,
    trunk=[(-0.33, 0.08, 0.09, -0.05), (-0.25, 0.21, 0.20, -0.02), (-0.08, 0.285, 0.27, 0.00), (0.20, 0.320, 0.30, 0.00),
           (0.52, 0.370, 0.36, 0.02), (0.84, 0.410, 0.43, 0.05), (1.03, 0.385, 0.41, 0.04), (1.17, 0.27, 0.29, 0.00),
           (1.25, 0.10, 0.11, -0.03)],
    trunk_n=2.15,
    tufts=TUFTS,
    welts=_WELTS,
    lumps=[
        dict(name="hump", on="C", size=(0.62, 0.70, 0.54), at=(0.0, 0.10, 0.335), reg="fur", grp="body"),
        dict(name="tailstub", on="P", size=(0.12, 0.14, 0.13), at=(0.0, 0.265, 0.05), reg="fur", grp="body", caster=False),
        # what it carries in its hide: a snapped spear, and two arrows on the other side
        dict(name="spear", on="C", kind="cone", path=[(-0.09, 0.08, 0.50), (-0.23, 0.155, 0.655), (-0.365, 0.230, 0.81)], r=(0.027, 0.027), reg="wood", grp="tail", caster=False),
        dict(name="spearlash", on="C", kind="cone", path=[(-0.165, 0.122, 0.585), (-0.200, 0.142, 0.625)], r=(0.040, 0.040), reg="iron", grp="tail", caster=False),
        dict(name="arrow_a", on="C", kind="cone", path=[(0.20, 0.22, 0.46), (0.33, 0.33, 0.66)], r=(0.013, 0.013), reg="wood", grp="tail", caster=False),
        dict(name="fletch_a", on="C", kind="cone", path=[(0.275, 0.283, 0.575), (0.345, 0.343, 0.683)], r=(0.036, 0.036), flat=0.4, reg="ash", grp="tail", caster=False),
        dict(name="arrow_b", on="C", kind="cone", path=[(0.10, 0.40, 0.44), (0.19, 0.53, 0.60)], r=(0.013, 0.013), reg="wood", grp="tail", caster=False),
        dict(name="fletch_b", on="C", kind="cone", path=[(0.150, 0.474, 0.529), (0.205, 0.552, 0.627)], r=(0.036, 0.036), flat=0.4, reg="ash", grp="tail", caster=False),
        # the head (origin: the middle of the skull): long and low, a bony brow, deep sockets, a jaw that runs out past the nose
        dict(name="skull", on="H", size=(0.46, 0.46, 0.34), at=(0.0, 0.02, 0.02), n=(0.85, 0.9), reg="fur", grp="head"),
        dict(name="cheek", on="H", sym=True, size=(0.17, 0.30, 0.24), at=(0.175, 0.0, -0.06), reg="fur", grp="head", caster=False),
        dict(name="socket", on="H", sym=True, size=(0.150, 0.09, 0.105), at=(0.130, -0.190, 0.045), reg="furdp", grp="head", caster=False),
        dict(name="brow", on="H", sym=True, kind="cone", path=[(0.235, -0.120, 0.140), (0.135, -0.215, 0.112), (0.035, -0.250, 0.062)], r=(0.042, 0.040),
             reg="fur", grp="head", caster=False),
        dict(name="muzzle", on="H", kind="cone", path=[(0.0, -0.12, -0.035), (0.0, -0.27, -0.045), (0.0, -0.405, -0.050)], r=(0.130, 0.092),
             reg="pale", grp="head", caster=False),
        dict(name="nose", on="H", size=(0.125, 0.080, 0.090), at=(0.0, -0.440, -0.010), reg="nose", grp="head", caster=False),
        dict(name="jaw", on="J", size=(0.200, 0.38, 0.105), at=(0.0, -0.285, -0.165), n=(0.85, 0.85), reg="pale", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.155, 0.32, 0.04), at=(0.0, -0.285, -0.118), reg="mouth", grp="jaw", caster=False),
        dict(name="ear_l", on="EL", size=(0.125, 0.10, 0.105), at=(0.205, 0.09, 0.165), reg="furdk", grp="ear", caster=False),          # (torn short)
        dict(name="ear_r", on="ER", size=(0.135, 0.10, 0.145), at=(-0.205, 0.09, 0.180), reg="furdk", grp="ear", caster=False),
        dict(name="fang_u", on="H", sym=True, kind="cone", path=[(0.080, -0.350, -0.095), (0.086, -0.360, -0.185)], r=(0.024, 0.008), reg="teeth", grp="head", caster=False),
        dict(name="tusk", on="J", sym=True, kind="cone", path=[(0.075, -0.430, -0.150), (0.098, -0.475, -0.085), (0.100, -0.470, 0.000)], r=(0.032, 0.010),
             reg="teeth", grp="jaw", caster=False),
        dict(name="snag_a", on="J", kind="cone", path=[(-0.025, -0.455, -0.150), (-0.040, -0.495, -0.085)], r=(0.022, 0.009), reg="teeth", grp="jaw", caster=False),
        dict(name="snag_b", on="J", kind="cone", path=[(0.105, -0.330, -0.140), (0.128, -0.340, -0.055)], r=(0.022, 0.009), reg="teeth", grp="jaw", caster=False),
        dict(name="snag_c", on="J", kind="cone", path=[(-0.105, -0.300, -0.140), (-0.128, -0.300, -0.075)], r=(0.022, 0.009), reg="teeth", grp="jaw", caster=False),
    ],
    leg_lumps=[   # the coat hangs off the backs of its forelegs too
        dict(name="feather_a", legs=("fl", "fr"), on="ua", kind="cone", path=[(0.05, 0.09, -0.16), (0.055, 0.17, -0.27), (0.05, 0.19, -0.37)], r=(0.070, 0.012), reg="furdk", caster=False),
        dict(name="feather_b", legs=("fl", "fr"), on="ua", kind="cone", path=[(0.10, 0.02, -0.17), (0.125, 0.06, -0.28), (0.12, 0.08, -0.38)], r=(0.065, 0.012), reg="furdk", caster=False),
    ],
    head_at=(0.0, -0.49, 0.06), head_pitch=1.0, head_scale=1.20, jaw_rest=8.0,
    jaw_at=(0.0, -0.08, -0.12), ear_at=(0.18, 0.09, 0.12),
    eyes=((0.118, -0.235, 0.045), (1.0, -1.0, 0.15)),
    neck=dict(at=(0.0, -0.08, 0.04), d0=(0.0, -1.0, -0.05), to=(0.0, 0.12, 0.0), d1=(0.0, -1.0, -0.20),
              secs=[(-0.5, 0.31, 0.33, 0.0), (0.0, 0.315, 0.33, 0.0), (0.5, 0.275, 0.27, -0.01), (1.0, 0.205, 0.18, 0.0), (1.5, 0.12, 0.11, 0.0)]),
    tail=None,
    fore=dict(joint=(0.275, 0.02, -0.12), ua=0.34, fa=0.31, wrist=(0.0, 0.03, 0.09), pole=(0.10, 1.0, 0.0),
              ua_sec=[(0.08, 0.15, 0.19), (0.0, 0.180, 0.220), (-0.16, 0.160, 0.175), (-0.34, 0.128, 0.134)],
              fa_sec=[(0.02, 0.126, 0.130), (-0.14, 0.124, 0.126), (-0.31, 0.112, 0.116)],
              paw=dict(size=(0.275, 0.33, 0.135), at=(0.0, -0.050, 0.067)),
              claws=_claws((-0.105, -0.036, 0.036, 0.105), -0.175, -0.330, 0.070), claw_r=(0.029, 0.010),
              lower="furdp", upper="furdk", paw_reg="furdp"),
    hind=dict(joint=(0.215, 0.0, -0.04), ua=0.29, fa=0.27, wrist=(0.0, 0.09, 0.08), pole=(0.08, -1.0, 0.30),
              ua_sec=[(0.08, 0.15, 0.21), (0.0, 0.180, 0.24), (-0.14, 0.150, 0.180), (-0.29, 0.122, 0.132)],
              fa_sec=[(0.02, 0.116, 0.124), (-0.13, 0.108, 0.112), (-0.27, 0.098, 0.102)],
              paw=dict(size=(0.230, 0.33, 0.12), at=(0.0, -0.03, 0.06)),
              claws=_claws((-0.075, 0.0, 0.075), -0.175, -0.262, 0.055, 1.08), claw_r=(0.024, 0.009),
              lower="furdp", upper="furdk", paw_reg="furdp"),
    paws=dict(fl=(0.330, -0.44, -6.0), fr=(-0.330, -0.34, 6.0), hl=(0.235, 0.40, 6.0), hr=(-0.235, 0.49, -6.0)),
    gaps=dict(leg_body=0.100, head_body=0.045),
    # ---- the clips
    # idle: slow, huge breaths; on the way out the jaw drops and the eyes burn up; an ear flicks at a fly
    idle=[dict(breath=b, c_z=u, bx=0.008 * _S(f / 8), c=(0.0, 0.0, 1.0 * _S(f / 8)), head=(0.0, 0.0, hz), h=(hy, hp, 0.0), jaw=j, ears=(el, er), flare=fl)
          for f, (b, u, hz, hy, hp, j, el, er, fl) in enumerate([
              (0.0, 0, 0, 0, 0, 0, 0, 0, 0), (0.4, 1, 0, 0, 0, 0, 0, 0, 0), (0.8, 1, 0.01, 1, -1, 0, 0, 0, 0), (1.0, 2, 0.02, 1, -2, 3, 0, 16, 1),
              (1.0, 2, 0.02, 1, -1, 8, 0, 5, 1), (0.7, 1, 0.01, 1, 1, 7, 0, 0, 1), (0.4, 1, 0, 0, 1, 3, 0, 0, 0), (0.1, 0, 0, 0, 0, 0, 0, 0, 0)])],
    # walk: a slow prowl, the great shoulders working one after the other, the head swinging low
    gait=dict(duty=0.68, stride=0.36, lift=0.11, flex=36.0, phase=dict(hl=0.0, fl=0.25, hr=0.5, fr=0.75), hind_fwd=0.0),
    walk=[dict(c_z=cz, p_z=pz, bx=0.026 * _C((f - 1.7) / 8),
               c=(3.0 * _C((f - 0.7) / 8), 0.0, 4.5 * _C((f - 1.7) / 8)),
               p=(-2.5 * _C((f - 2.7) / 8), 0.0, -3.0 * _C((f - 0.7) / 8)),
               head=(0.018 * _C((f - 2.7) / 8), 0.0, -0.03 + hz * 0.02), h=(5.0 * _C((f - 2.2) / 8), 2 + hpt, 0.0))
          for f, (cz, pz, hz, hpt) in enumerate([(1, 0, 0, 0), (2, -1, 1, -1), (0, 0, 1, 0), (-1, 1, 0, 2),
                                                 (1, 0, -1, 0), (2, -1, 1, -1), (0, 0, 1, 0), (-1, 1, 0, 2)])],
    # attack: it gathers over its haunches (1), half-rears with both forepaws up beside its head (2), and brings all of itself down on them (3);
    # it stands on what it hit, the head low, the shoulders sinking (4, 5). The hind paws never move.
    attack=[
        None,
        dict(rise=4, by=0.045, bz=-3, p=(0, -4, 0), c=(0, -3, 0), head=(0.0, 0.05, -0.03), h=(0, 4, 0), jaw=8,
             paws=dict(fl=(0.0, 0.04, 0.03, 10), fr=(0.0, 0.03, 0.03, 10)), flare=1),
        dict(rise=37, by=0.025, bz=-1, p=(0, -20, 0), c=(0, -4, 0), head=(0.0, 0.03, -0.14), h=(0, 20, 0), jaw=32,
             paws=dict(fl=(0.16, 0.26, 1.46, -15), fr=(-0.16, 0.14, 1.50, -15)), flare=1),
        dict(rise=1, by=-0.010, bz=-3, p=(0, 2, 0), c=(0, 10, 0), c_y=-0.03, head=(0.0, 0.00, 0.10), h=(0, -8, 0), jaw=34,
             paws=dict(fl=(-0.08, -0.16, 0.0, 0), fr=(0.08, -0.25, 0.0, 0)), trail=1, flare=1),
        dict(rise=-3, by=-0.010, bz=-5, p=(0, 3, 0), c=(0, 11, 0), c_y=-0.03, head=(0.0, 0.00, 0.12), h=(0, -6, 0), jaw=22,
             paws=dict(fl=(-0.08, -0.16, 0.0, 0), fr=(0.08, -0.25, 0.0, 0)), flare=1),
        dict(rise=-2, by=-0.006, bz=-4, p=(0, 2, 0), c=(0, 8, 0), c_y=-0.02, head=(0.0, 0.0, 0.05), h=(0, -3, 0), jaw=15,
             paws=dict(fl=(-0.08, -0.16, 0.0, 0), fr=(0.08, -0.25, 0.0, 0)), flare=1),
        dict(rise=2, bz=-1, c=(0, 2, 0), h=(0, 1, 0), jaw=4,
             paws=dict(fl=(-0.03, -0.07, 0.05, 12), fr=(0.03, -0.11, 0.02, 8))),
        None,
    ],
    trail_bulge=(-0.42, -0.30, 0.05), trail_wide=1,
    # death: struck, it roars; the forelegs give and the chest hits the ground; then the whole hill of it goes over
    death=[
        None,
        dict(bz=1, by=0.02, rise=5, c=(0, -4, 4), head=(0.0, 0.02, 0.06), h=(8, -12, 6), jaw=32, flare=1),
        dict(bzu=-0.10, rise=-8, c=(0, 3, -4), p=(0, 5, 2), head=(0.0, 0.02, 0.12), h=(4, -6, 3), jaw=22, fall=0.06, free=0.05),
        dict(bzu=-0.24, rise=-3, c=(0, 2, 0), head=(0.0, 0.02, 0.12), h=(0, 0, 0), jaw=14, fall=0.30, free=0.45),
        dict(bzu=-0.28, h=(0, 12, 0), jaw=10, fall=0.70, free=0.9, blink=1),
        dict(bzu=-0.28, h=(0, 14, 0), jaw=8, fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.28, h=(0, 14, 0), jaw=8, fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.28, h=(0, 14, 0), jaw=8, fall=1.0, free=1.0, blink=1),
    ],
    limp=dict(down_f=(0.03, -0.18, -0.52, 35), down_h=(0.03, -0.12, -0.48, 30), up_f=(0.46, -0.24, -0.36, 40), up_h=(0.42, -0.16, -0.32, 35)),
    dead_head=(0.10, -0.02, -0.22),
    turn={0: 38.0, 180: -38.0},
)


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk and the neck: x across, y along, z up from the middle)."""
    tr = names == "trunk"
    wob = 0.035 * np.sin(y * 19.0 + 0.7) + 0.025 * np.sin(y * 43.0 + x * 11.0)
    reg[tr & (z < -0.16 + wob)] = R["furdk"]
    nk = names == "neck"
    reg[nk & (z < -0.12 + wob)] = R["furdk"]
    # moss on the hump: a patch with a ragged edge, a little to his right of the top
    h = names == "hump"
    q = ((x + 0.02) / 0.23) ** 2 + ((y - 0.10) / 0.31) ** 2 + 0.30 * np.sin(x * 38.0 + 1.0) * np.sin(y * 31.0)
    reg[h & (q < 0.78) & (z > 0.42)] = R["moss"]
    reg[tr & (y > 0.88) & (x > 0.20) & (z < 0.30 + wob)] = R["furdk"]                    # thin, dark coat round the scars
    # (the entrance) earth shows through the moss and moss through the earth
    gm, ge = np.char.find(names.astype(str), "_moss") > 0, np.char.find(names.astype(str), "_earth") > 0
    n_ = np.sin(x * 29.0 + 1.0) * np.sin(y * 25.0 + 0.5) + 0.7 * np.sin(z * 33.0 + x * 17.0)
    reg[gm & (n_ > 1.05)] = R["earth"]
    reg[ge & (n_ < -0.80)] = R["moss"]
    ear = (names == "ear_l") | (names == "ear_r")
    reg[ear & (y < 0.06) & (np.hypot(np.abs(x) - 0.205, z - 0.175) < 0.040)] = R["earin"]
    # the muzzle's age: ash along the bridge and the lips, brown where it meets the face
    for n in ("ua_fl", "ua_fr", "ua_hl", "ua_hr"):
        reg[(names == n) & (z > -0.13 + 0.03 * np.sin(x * 40.0))] = R["fur"]
    # the scars run on down the front of his left foreleg's shoulder
    a = (names == "ua_fl") & (y < 0.04) & (z > -0.17)
    for i in range(4):
        reg[a & (np.abs(x - (0.088 - 0.070 * i + 0.18 * z)) < 0.0135) & (z < 0.10 - 0.02 * i)] = R["scar"]
    return reg


# ---- the entrance: a mound of moss and earth that breathes, opens an eye, gets up, shakes itself clean, rears and roars
_G = []


def _g(on, at, size, reg, off, land, rough=0.10):
    i = len(_G)
    _G.append(dict(name=f"grown{i}_{reg}", on=on, size=size, at=at, reg=reg, grp="body", caster=False, off=off, land=land, rough=(rough, i * 1.7), U=20, V=10))


def _leaf(on, at, off, land, turn=0):
    i = len(_G)
    dx, dy = 0.055 * math.cos(turn), 0.055 * math.sin(turn)
    _G.append(dict(name=f"grown{i}_leaf", on=on, kind="cone", path=[(at[0] - dx, at[1] - dy, at[2]), (at[0], at[1], at[2] + 0.02), (at[0] + dx, at[1] + dy, at[2])],
                   r=(0.034, 0.012), reg="leaf", grp="body", caster=False, off=off, land=land))


_g("H", (0.02, -0.02, 0.215), (0.54, 0.50, 0.22), "moss", 3, (0.56, -0.78))
_g("H", (-0.17, -0.06, 0.10), (0.26, 0.40, 0.24), "earth", 3, (-0.58, -0.80))
_g("H", (0.24, -0.06, 0.03), (0.16, 0.34, 0.26), "earth", 3, (0.74, -0.70))
_g("H", (-0.11, -0.36, 0.01), (0.38, 0.42, 0.30), "earth", 3, (0.10, -1.00))
_g("H", (0.21, -0.42, -0.09), (0.30, 0.30, 0.18), "moss", 3, (-0.30, -0.98))
_g("paw_fl", (0.03, -0.18, 0.07), (0.46, 0.42, 0.26), "earth", 3, (0.62, -0.62))
_g("paw_fr", (-0.03, -0.20, 0.07), (0.46, 0.42, 0.26), "moss", 3, (-0.66, -0.58))
_g("C", (0.00, -0.22, 0.34), (0.56, 0.40, 0.36), "earth", 4, (0.70, -0.62))
_g("C", (-0.28, -0.06, 0.34), (0.46, 0.52, 0.40), "moss", 4, (-0.82, -0.40))
_g("C", (0.29, 0.00, 0.33), (0.46, 0.56, 0.42), "moss", 5, (0.88, -0.25))
_g("C", (-0.42, 0.06, 0.06), (0.30, 0.62, 0.52), "earth", 5, (-0.92, -0.10))
_g("C", (0.42, 0.10, 0.04), (0.30, 0.62, 0.52), "earth", 4, (0.92, -0.45))
_g("C", (0.02, 0.10, 0.58), (0.58, 0.60, 0.30), "moss", 6, (-0.86, -0.34))
_g("C", (-0.12, 0.40, 0.44), (0.52, 0.44, 0.36), "earth", 6, (0.92, -0.02))
_g("P", (-0.14, 0.06, 0.25), (0.52, 0.54, 0.34), "moss", 6, (-0.94, 0.12))
_g("P", (0.20, 0.02, 0.23), (0.46, 0.56, 0.36), "earth", 5, (0.94, 0.20))
for _on, _at, _off, _land, _tn in [("H", (0.10, -0.06, 0.300), 3, (0.50, -0.90), 0.4), ("H", (-0.12, 0.10, 0.285), 3, (-0.48, -0.92), 2.0),
                                   ("C", (-0.22, -0.16, 0.550), 4, (-0.76, -0.60), 1.0), ("C", (0.16, -0.24, 0.530), 4, (0.62, -0.78), 2.6),
                                   ("C", (0.36, -0.08, 0.530), 5, (0.96, -0.40), 0.2), ("C", (0.10, 0.02, 0.735), 6, (-0.70, -0.50), 1.5),
                                   ("C", (-0.14, 0.16, 0.725), 6, (-0.98, -0.20), 0.7), ("C", (-0.44, 0.00, 0.320), 5, (-1.0, -0.30), 1.2),
                                   ("P", (0.16, 0.00, 0.430), 5, (1.0, 0.05), 2.2), ("P", (-0.18, 0.10, 0.440), 6, (-1.0, 0.02), 0.5)]:
    _leaf(_on, _at, _off, _land, _tn)


def _lie(**k):                               # down on its belly, the head laid between its paws
    d = dict(bzu=-0.31, rise=-5, by=-0.06, p=(0, 3, 0), head=(0.0, 0.08, 0.00), h=(0, 6, 0), jaw=-7, ears=(30, 30), blink=1,
             paws=dict(fl=(0.03, 0.02, 0.0), fr=(-0.03, -0.08, 0.0), hl=(0.06, -0.16, 0.0), hr=(-0.06, -0.20, 0.0)))
    d.update(k)
    return d


def _tall(jaw, roll, arm, hp):
    return dict(rise=60, by=-0.56, bzu=0.03, p=(0, -44, 0), c=(0, 2, roll), head=(0.0, 0.10, -0.16), h=(0, 48 + hp, -roll), jaw=jaw, breath=1.0, ears=(18, 18), flare=1,
                paws=dict(fl=(0.42, -0.22, 1.22 + arm, -15), fr=(-0.42, -0.32, 1.26 + arm, -15), hl=(0.04, -0.62, 0.0), hr=(-0.04, -0.70, 0.0)))


V["enter"] = dict(wake=dict(dir="s", cell=128, growth=_G, frames=[
    _lie(),
    _lie(bz=1, breath=1.0, c_z=1),
    _lie(bz=1, breath=0.8, c_z=1, blink=2, flare=1),
    _lie(bzu=-0.29, rise=0, head=(0.0, 0.02, 0.14), h=(-4, -8, 3), jaw=4, blink=0, ears=(10, 10)),
    dict(bzu=-0.20, rise=8, by=-0.03, p=(0, -4, 0), c=(0, 0, 2), head=(0.0, 0.0, 0.02), h=(0, 0, 0), jaw=8, flare=1,
         paws=dict(fl=(0.02, 0.0, 0.0), fr=(-0.02, -0.02, 0.0), hl=(0.04, -0.10, 0.0), hr=(-0.04, -0.12, 0.0))),
    dict(bz=-1, head=(0.0, 0.0, -0.02), h=(0, 3, 0), jaw=6, paws=dict(hl=(0.02, -0.04, 0.0), hr=(-0.02, -0.06, 0.0))),
    dict(bz=0, c=(9, 0, 13), p=(-6, 0, -8), bx=0.03, head=(0.03, 0.0, -0.02), h=(16, 2, 18), jaw=12, ears=(24, 0), paws=dict(hl=(0.02, -0.06, 0.0), hr=(-0.02, -0.08, 0.0))),
    dict(bz=0, c=(-9, 0, -13), p=(6, 0, 8), bx=-0.03, head=(-0.03, 0.0, -0.02), h=(-16, 2, -18), jaw=12, ears=(0, 24), paws=dict(hl=(0.02, -0.12, 0.0), hr=(-0.02, -0.16, 0.0))),
    dict(rise=36, by=-0.30, p=(0, -22, 0), head=(0.0, 0.04, -0.10), h=(0, 24, 0), jaw=20, flare=1,
         paws=dict(fl=(0.14, -0.22, 0.72, 30), fr=(-0.14, -0.28, 0.76, 30), hl=(0.03, -0.42, 0.0), hr=(-0.03, -0.48, 0.0))),
    _tall(38, 1.5, 0.0, -4),
    _tall(45, -1.5, 0.03, -8),
    None,
]))


# ---- the bigger picture (--big, 2026-12-27: the rares half again as big as they were): the same bear drawn at 1.27 times the scale. What is
# counted in model units grows by itself; here is what is counted in pixels: the cell, the eyes, the smallest marks worth drawing, his breath.
BIG = 1.27
RAGE_EYE = [(2, -1, "ff5a2a"), (3, -1, "e01e14"), (0, 0, "ffb060"), (1, 0, "fff0c8"), (2, 0, "ff5a2a"), (3, 0, "8c0f10"), (0, 1, "e01e14"), (1, 1, "ff5a2a"), (2, 1, "e01e14")]
V["big"] = dict(
    cell=144,
    s_px=45.0 * BIG,
    px_at=45.0,
    eye_px=[(0, 0, "ffe08a"), (1, 0, "ffb43a"), (2, 0, "d06a1c"), (0, 1, "ffb43a"), (1, 1, "ffb43a"), (2, 1, "8a3d14"), (2, -1, "8a3d14")],
    eye_px2=[(0, 0, "fff3c4"), (1, 0, "ffe08a"), (2, 0, "ffb43a"), (0, 1, "ffe08a"), (1, 1, "ffb43a"), (2, 1, "d06a1c"), (2, -1, "d06a1c"), (3, -1, "8a3d14")],
    eye_px3=RAGE_EYE,                                  # (flare=2: his own move `rage`, and all of apex_beast_rage)
    clean_lines=9,                                     # (the specks stay as they are: a higher bar made claws and scars blink in the walk)
    idle=[dict(k, c_z=u / BIG) for k, u in zip(V["idle"], (0, 1, 2, 3, 3, 2, 1, 0))],
    trail_wide=2,
    tooth_holes=True,
    quiet=dict(idle=4, walk=7),
    tuck=dict(parts=("snag_b", "snag_c"), views=(0,), jaw=12),
    enter=dict(wake=dict(V["enter"]["wake"], cell=168)),
)
