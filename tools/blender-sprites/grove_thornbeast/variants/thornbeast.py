"""The Overgrowth's THORNBEAST (unit id thornbeast): a low, quick charger that is not an animal at all but brambles grown into the shape
of one. Ropes of dark vine wound round a lean, hunched body (solids, not paint: see THE VINES in beast.py) with near-black gaps between them,
cold lichen on the top of the weave, long hooked thorns down the spine and off the shoulders, a blunt wedge of a head like a ram, two burning
eyes in dark hollows, two thorn tusks, root claws for feet and a trailing vine for a tail.
A table for ../beast.py. Forward is -Y, its left is +X. The look is the game's hand-drawn thornbeast (drawThornbeast): #3f6b2f, #8fae52, #c6f76a.
Not the Hunter's boar nor the Razorback: no snout disc, no ears, no fur, an arched back instead of a shoulder hump, a few big hooks for quills."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)

_TH = ["35502a", "5d7a34", "8fae52", "cdd79c", "f1ecd2"]
_THF = ["20351b", "42602b", "5d7a34", "8fae52", "cdd79c"]
OUT = "0b140c"


def _thorn(name, x, y, length, lean, splay=0.0, curve=46.0, far=False, **kw):
    """A hooked thorn standing on the weave: a wide green root, a bone-pale point that curves back towards the tail."""
    d = dict(name=name, root=(x, y), length=length, lean=lean, splay=splay, curve=curve, rise=24.0, cols=_THF if far else _TH,
             stops=(0.0, 0.14, 0.34, 0.62), edge=OUT, w=(0.78, 0.46), tol=0.05, sink=0.03, least=4)
    d.update(kw)
    return d


def _thorns():
    q = []
    # the spine: big hooks, longest over the arch of the back, falling to one side and the other in turn
    for i, (y, ln, le, sp) in enumerate([(-0.31, 0.30, -6, 26), (-0.14, 0.39, 6, -28), (0.05, 0.36, 12, 25), (0.23, 0.27, 22, -24)]):
        q.append(_thorn(f"tm{i}", 0.0, y, ln, le, sp))
    # off the shoulders and the hips, swept out and back
    for nm, sg in (("l", 1.0), ("r", -1.0)):
        for i, (y, ln, le, sp) in enumerate([(-0.23, 0.40, 4, 66), (0.17, 0.29, 22, 60)]):
            q.append(_thorn(f"t{nm}{i}", 0.12 * sg, y + (0.03 if sg < 0 else 0.0), ln, le, sg * sp, curve=34.0, w=(0.70, 0.0), hide=((90,) if sg > 0 else (270,)) if i == 1 else ()))      # (that one points straight at the camera there: a pale dot)
    return q


def _sym(name, path, **kw):
    out = []
    for nm, sg in (("l", 1.0), ("r", -1.0)):
        d = dict(name=f"{name}_{nm}", on="H", path=[(sg * x, y, z) for x, y, z in path], edge=OUT, tol=0.10, least=3)
        d.update(kw)
        out.append(d)
    return out


def _wind(on, n, t, turns, r, reg="fur", phase=0.0, **kw):
    """n ropes side by side, wound round `on`."""
    return [dict(on=on, t=t, turns=turns, phase=phase + i / n, r=r, reg=reg, **kw) for i in range(n)]


def _ball():
    """The ball it rolls in as: ropes round a black core, hooked thorns all over that trail the turn, and its face tucked into the front of it."""
    st = []
    R, n, ga = 0.325, 21, math.pi * (3 - math.sqrt(5))
    for i in range(n):
        x = 1 - 2 * (i + 0.5) / n
        q = math.sqrt(1 - x * x)
        d = (x, q * math.cos(ga * i + 0.4), q * math.sin(ga * i + 0.4))
        if d[1] < -0.70 and abs(d[2]) < 0.60:
            continue                                             # not in its face
        v = (0.0, -d[2], d[1])                                   # the way the skin moves there as it rolls forward
        ln = 0.150 + 0.045 * ((i * 7) % 5) / 4
        at = lambda k, b: tuple(d[j] * (R + ln * k) - v[j] * b * ln for j in range(3))
        st.append(dict(name=f"b{i}", path=[at(0.0, 0.0), at(0.6, 0.10), at(1.0, 0.62)], cols=_TH, stops=(0.0, 0.10, 0.30, 0.60), edge=OUT, w=(0.62, 0.0),
                       tol=0.05, least=4))
    for sg in (1.0, -1.0):
        st.append(dict(name=f"be{sg}", face=True, path=[(sg * 0.085, -0.372, 0.030), (sg * 0.120, -0.362, 0.034), (sg * 0.150, -0.350, 0.040)], cols=["f4ffc0", "c6f76a"],
                       stops=(0.45,), edge=OUT, tol=0.06, least=1, near=0.3))
        st.append(dict(name=f"bt{sg}", face=True, path=[(sg * 0.090, -0.355, -0.120), (sg * 0.190, -0.365, -0.130), (sg * 0.240, -0.375, -0.040), (sg * 0.210, -0.365, 0.070)],
                       cols=["5d7a34", "8fae52", "cdd79c", "f1ecd2"], stops=(0.10, 0.26, 0.50), edge=OUT, w=(0.88, 0.0), tol=0.10, least=3, near=0.2))
    ropes = [
        ((1.0, 0.0, 0.0), 0.185, 0.047, "fur", 0, 1), ((1.0, 0.12, -0.1), 0.055, 0.047, "fur", 0, 1), ((1.0, 0.15, 0.1), -0.075, 0.047, "fur", 0, 1),
        ((1.0, -0.1, 0.1), -0.200, 0.047, "fur", 0, 1), ((0.10, -0.90, 0.42), 0.00, 0.050, "fur", 0, 1), ((0.10, 0.85, 0.50), 0.135, 0.044, "fur", 0, 1), ((-0.10, 0.80, 0.55), -0.140, 0.044, "furdk", 0, 1),
        ((0.55, 0.70, 0.35), 0.03, 0.044, "fur", 0.1, 0.8), ((-0.60, 0.65, 0.45), 0.05, 0.044, "furdk", 0.3, 1.1),
        ((0.35, -0.55, 0.75), -0.06, 0.044, "fur", 0.45, 1.05), ((0.25, 0.80, -0.55), 0.16, 0.044, "furdk", 0, 1),
        ((0.0, 0.42, 0.90), 0.0, 0.060, "moss", -0.27, 0.27),     # the pale one: it goes round and shows the turning
        ((1.0, 0.0, 0.0), 0.0, 0.046, "pale", -0.13, 0.12, "head"),
        ((0.85, 0.0, 0.53), 0.13, 0.046, "pale", 0.37, 0.60, "head"), ((-0.85, 0.0, 0.53), 0.13, 0.046, "pale", 0.37, 0.60, "head")]
    return dict(core=0.312, r=0.318, rest=0.430, ropes=ropes, strokes=st)


V = dict(
    id="thornbeast",
    s_px=31.0, big_form=0.9,
    centre_y=-0.10,
    current={},
    outline=OUT,
    ramps=dict(  # shadow, base, light, highlight
        fur=("1f3a1c", "3f6b2f", "6b9a55", "a9cf96"),
        furdk=("172b16", "2c4d23", "47732f", "6b9a55"),           # the under side, the far legs
        furdp=("0b140c", "132113", "1f3a1c", "1f3a1c"),           # the gaps in the weave, the hollows of the eyes
        pale=("2f4430", "62805a", "98b183", "cddbb4"),            # the mask of its face
        nose=("0b140c",) * 4,
        claw=("5d7a34", "8fae52", "cdd79c", "f1ecd2"),
        mouth=("132113",) * 4,
        teeth=("cdd79c", "f1ecd2", "f1ecd2", "f1ecd2"),
        earin=("132113",) * 4,
        moss=("3f6b2f", "6b9a55", "a3c9a0", "cddbb4"),            # lichen: cold, pale
    ),
    extra_regions=[("moss", 1.05, 0.02, 0.50, 0.92, 2, False)],
    eye=("c6f76a", "f4ffc0"), eye_ring=True,
    eyes_by_still=True,
    trail=("2c4d23", "8fae52", "f1ecd2"),
    tones=dict(fur=(0.12, 0.66, 0.93), furdk=(0.12, 0.72, 9.0), furdp=(0.30, 0.90, 9.0), pale=(-0.02, 0.50, 0.90)), far_drop=1,
    hip=(0.27, 0.430), sho=(-0.23, 0.480), zc=0.50, lie_z=0.19,
    trunk=[(-0.40, 0.04, 0.04, -0.03), (-0.34, 0.085, 0.090, -0.02), (-0.12, 0.115, 0.125, 0.01), (0.12, 0.120, 0.130, 0.07), (0.42, 0.125, 0.135, 0.125),
           (0.70, 0.145, 0.155, 0.120), (1.00, 0.155, 0.165, 0.060), (1.24, 0.120, 0.130, 0.0), (1.36, 0.05, 0.05, -0.03)],
    trunk_n=2.0,
    lumps=[
        # the head (origin: the middle of the skull): a blunt wedge like a ram's, but hollow: a black core in a cage of ropes that run
        # together at the snout, and the eyes burn in the gaps
        dict(name="skull", on="H", kind="loft", reg="furdp", grp="head",
             secs=[(-0.13, 0.03, 0.03, 0.02), (-0.11, 0.105, 0.100, 0.02, 2.2), (0.02, 0.150, 0.130, 0.01, 2.4), (0.15, 0.130, 0.110, -0.015, 2.4),
                   (0.27, 0.090, 0.080, -0.050, 2.4), (0.33, 0.05, 0.05, -0.065)]),
        dict(name="ridge", on="H", kind="cone", path=[(0.0, 0.10, 0.130), (0.0, -0.06, 0.150), (0.0, -0.20, 0.085), (0.0, -0.33, 0.000)], r=(0.050, 0.036),
             reg="pale", grp="head", caster=False),
        dict(name="brow", on="H", sym=True, kind="cone", path=[(0.105, 0.10, 0.115), (0.175, -0.03, 0.140), (0.165, -0.13, 0.115), (0.070, -0.215, 0.080)],
             r=(0.048, 0.036), reg="pale", grp="head", caster=False),
        dict(name="cheek", on="H", sym=True, kind="cone", path=[(0.140, 0.09, -0.030), (0.180, -0.06, -0.070), (0.145, -0.21, -0.090), (0.055, -0.33, -0.080)],
             r=(0.048, 0.044), reg="pale", grp="head", caster=False),
        dict(name="snout", on="H", size=(0.185, 0.115, 0.150), at=(0.0, -0.335, -0.050), n=(0.8, 0.8), reg="pale", grp="head", caster=False),
        dict(name="jaw", on="J", kind="cone", path=[(0.0, 0.02, -0.125), (0.0, -0.14, -0.150), (0.0, -0.295, -0.140)], r=(0.070, 0.050), flat=1.3,
             reg="furdk", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.13, 0.26, 0.022), at=(0.0, -0.170, -0.092), reg="mouth", grp="jaw", caster=False),
    ],
    vines=(_wind("trunk", 3, (-0.34, 1.28), 1.55, 0.053, lift=0.026)
           + _wind("trunk", 1, (-0.16, 1.14), -0.95, 0.040, lift=0.058, phase=0.40)
           + _wind("neck", 3, (-0.05, 1.05), 0.9, 0.046, lift=0.020, phase=0.1)
           + _wind("tail", 2, (-0.10, 1.10), 1.6, (0.024, 0.016), lift=0.002)
           + [dict(on="tail", path=[(1.05, 0.0, 0.0), (1.22, 0.05, 0.03), (1.42, 0.09, 0.02)], r=(0.012, 0.050, 0.008), reg="moss"),
              dict(on="tail", path=[(1.05, 0.0, 0.0), (1.16, -0.06, 0.02), (1.26, -0.12, -0.01)], r=(0.012, 0.044, 0.008), reg="moss")]
           + [v for l in ("fl", "fr", "hl", "hr") for v in _wind("ua_" + l, 2, (-0.03, 0.21), 0.75, 0.036, lift=0.012, dive=False, reg="fur" if l[1] == "l" or True else "fur")
              + _wind("fa_" + l, 2, (0.0, 0.20), 0.75, (0.031, 0.026), lift=0.006, dive=False, reg="furdk")]),
    strokes=_thorns()
    + _sym("horn", [(0.125, 0.04, 0.130), (0.185, 0.070, 0.230), (0.200, 0.150, 0.320)], cols=_TH, stops=(0.06, 0.22, 0.45, 0.70), w=(0.60, 0.0))
    + _sym("tusk", [(0.095, -0.270, -0.100), (0.195, -0.355, -0.130), (0.250, -0.440, -0.070), (0.220, -0.470, 0.060)], cols=["5d7a34", "8fae52", "cdd79c", "f1ecd2"],
           stops=(0.10, 0.26, 0.50), w=(0.88, 0.0), always=True, tol=0.12),
    head_at=(0.0, -0.265, 0.035), head_pitch=8.0, head_scale=0.95, jaw_rest=0.0,
    jaw_at=(0.0, -0.02, -0.11), ear_at=(0.14, 0.06, 0.13),
    eyes=((0.125, -0.205, 0.010), (0.7, -1.0, 0.25)),
    neck=dict(at=(0.0, -0.05, 0.03), d0=(0.0, -1.0, -0.10), to=(0.0, 0.07, 0.01), d1=(0.0, -1.0, -0.20),
              secs=[(-0.4, 0.125, 0.135, 0.0), (0.0, 0.130, 0.140, 0.0), (0.5, 0.120, 0.130, 0.0), (1.0, 0.105, 0.110, 0.0), (1.4, 0.06, 0.06, 0.0)]),
    tail=dict(at=(0.0, 0.15, 0.04), d0=(0.1, 1.0, -0.60), vec=(0.14, 0.26, 0.04), d1=(0.50, 0.30, 0.9),
              secs=[(-0.3, 0.040, 0.040, 0.0), (0.0, 0.028, 0.028, 0.0), (0.4, 0.018, 0.018, 0.0), (1.0, 0.014, 0.014, 0.0), (1.20, 0.008, 0.008, 0.0)]),
    fore=dict(joint=(0.175, 0.0, -0.065), ua=0.225, fa=0.225, wrist=(0.0, 0.015, 0.055), pole=(0.45, 1.0, 0.1),
              ua_sec=[(0.05, 0.060, 0.080), (0.0, 0.064, 0.082), (-0.12, 0.045, 0.050), (-0.225, 0.032, 0.034)],
              fa_sec=[(0.02, 0.032, 0.034), (-0.12, 0.027, 0.028), (-0.225, 0.024, 0.025)],
              paw=dict(size=(0.105, 0.115, 0.075), at=(0.0, -0.01, 0.038)),
              claws=[((0.0, -0.03, 0.035), (0.0, -0.135, 0.008)), ((0.03, -0.02, 0.035), (0.085, -0.095, 0.008)), ((-0.03, -0.02, 0.035), (-0.085, -0.095, 0.008))],
              claw_r=(0.028, 0.010), lower="furdk", upper="furdk", paw_reg="furdk"),
    hind=dict(joint=(0.140, 0.02, -0.035), ua=0.205, fa=0.200, wrist=(0.0, 0.055, 0.135), pole=(0.35, -1.0, 0.30),
              ua_sec=[(0.05, 0.062, 0.085), (0.0, 0.070, 0.095), (-0.10, 0.052, 0.062), (-0.205, 0.034, 0.036)],
              fa_sec=[(0.02, 0.034, 0.036), (-0.10, 0.028, 0.030), (-0.200, 0.024, 0.026)],
              paw=dict(size=(0.100, 0.110, 0.075), at=(0.0, -0.01, 0.038)), mt=(0.032, 0.034),
              claws=[((0.0, -0.03, 0.035), (0.0, -0.130, 0.008)), ((0.03, -0.02, 0.035), (0.080, -0.090, 0.008)), ((-0.03, -0.02, 0.035), (-0.080, -0.090, 0.008))],
              claw_r=(0.028, 0.010), lower="furdk", upper="furdk", paw_reg="furdk"),
    paws=dict(fl=(0.325, -0.270, 16.0), fr=(-0.325, -0.205, -16.0), hl=(0.235, 0.320, 12.0), hr=(-0.235, 0.375, -12.0)),
    gaps=dict(leg_body=0.045, head_body=0.034),
    # ---- the clips. bristle: the thorns stand up (1) or lie flat (-1); loose: the weave springs open
    idle=[dict(breath=b, c_z=u, h=(hy, hp, 0.0), head=(0.0, 0.0, hz), tail=(tl, tu), bristle=br)
          for f, (b, u, hy, hp, hz, tl, tu, br) in enumerate([
              (0.0, 0, 0, 0, 0.0, 0, 0, 0.0), (0.4, 0, 0, 0, 0.0, 9, 3, 0.1), (0.9, 1, 0, -2, 0.0, 16, 8, 0.35), (1.0, 1, 0, -4, 0.018, 14, 12, 0.8),
              (0.8, 1, 0, -4, 0.018, 2, 12, 1.0), (0.45, 0, 0, 0, 0.018, -10, 8, 0.6), (0.15, 0, 0, 2, -0.012, -14, 3, 0.2), (0.0, 0, 0, 2, -0.012, -8, 0, 0.0)])],
    gait=dict(duty=0.50, stride=0.34, lift=0.10, flex=40.0, phase=dict(fl=0.0, hr=0.06, fr=0.5, hl=0.56), hind_fwd=-0.01),
    walk=[dict(bz=bz, c=(3.0 * _C((f - 1) / 8), 0.0, 0.0), p=(-3.5 * _C((f - 1) / 8), 0.0, 0.0),
               head=(0.0, -0.010, hz * 0.030), h=(0.0, hp, 0.0), tail=(14.0 * _C((f - 2) / 8), 6.0 + tl), bristle=-0.15)
          for f, (bz, hz, hp, tl) in enumerate([(0, 0, 0, 0), (-1, -1, 3, 5), (0, 0, 0, 8), (1, 0, -3, 3),
                                                (0, 0, 0, 0), (-1, -1, 3, 5), (0, 0, 0, 8), (1, 0, -3, 3)])],
    # it ducks, the thorns lying flat, and rips upward with the tusks as every thorn flares out
    attack=[
        None,
        dict(by=0.030, p=(0, -2, 0), c=(0, 5, 0), head=(0.0, 0.030, -0.030), h=(0, 10, 0), tail=(0.0, 10.0), bristle=-0.3),
        dict(by=0.045, p=(0, 4, 0), p_z=1, rise=-4, c=(0, 10, 0), head=(0.0, 0.035, -0.075), h=(0, 22, 0), tail=(0.0, 26.0), bristle=-0.7),
        dict(by=-0.030, rise=7, p=(0, -3, 0), c=(0, -9, 0), c_y=-0.03, head=(0.0, -0.025, 0.105), h=(0, -30, 0), jaw=16, tail=(0.0, -10.0), bristle=1.5),
        dict(by=-0.028, rise=6, p=(0, -3, 0), c=(0, -8, 0), c_y=-0.03, head=(0.0, -0.020, 0.115), h=(0, -34, 0), jaw=12, tail=(10.0, -6.0), bristle=1.35),
        dict(by=-0.012, rise=2, c=(0, -3, 0), c_y=-0.01, head=(0.0, -0.010, 0.060), h=(0, -15, 0), jaw=4, tail=(-6.0, 4.0), bristle=0.8),
        dict(by=0.0, head=(0.0, 0.0, 0.008), h=(0, -2, 0), tail=(0.0, 3.0), bristle=0.25),
        None,
    ],
    trail_bulge=(0.0, 0.0, 0.0),
    # the entrance: 0-7 one full turn of the ball, forward; 8 it slows and cracks open: the head comes out of it; 9 half unrolled, the forelegs
    # out; 10 down on all fours, low, the thorns flat; 11, 12 it shakes, every thorn flaring; 13 the still
    ball=_ball(),
    extra=dict(roll=dict(dirs=("s", "e", "w"), frames=[dict(ball=dict(turn=45.0 * f), fore=1.0) for f in range(8)] + [
        dict(ball=dict(turn=12.0, size=1.06, y=0.10, show=("head", "jaw")), fore=0.85, c_z=-1, head=(0.0, 0.00, 0.02), h=(0, 14, 0)),
        dict(bz=-3, p=(0, -38, 0), p_z=-3, c=(0, 34, 0), c_z=1, head=(0.0, 0.02, 0.05), h=(0, -22, 0), tail=(0.0, -40.0), bristle=0.2, fore=0.45,
             paws=dict(fl=(0.03, -0.10, 0.0), fr=(-0.03, -0.06, 0.0), hl=(0.0, -0.16, 0.06, 20), hr=(0.0, -0.16, 0.06, 20))),
        dict(bz=-4, p=(0, 2, 0), c=(0, 3, 0), head=(0.0, 0.0, -0.030), h=(0, 6, 0), tail=(0.0, -14.0), bristle=-1.0,
             paws=dict(fl=(0.05, -0.05, 0.0), fr=(-0.05, -0.05, 0.0), hl=(0.04, 0.03, 0.0), hr=(-0.04, 0.03, 0.0))),
        dict(bz=-1, p=(-5, 0, -9), c=(7, 0, 12), head=(0.02, 0.0, 0.0), h=(16, -4, 10), tail=(26.0, 8.0), bristle=1.6),
        dict(bz=0, p=(5, 0, 9), c=(-7, 0, -12), head=(-0.02, 0.0, 0.0), h=(-16, -4, -10), tail=(-26.0, 8.0), bristle=1.4),
        None])),
    # it is struck, the legs give, it goes over on its side and the weave springs open: a heap of slack bramble
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -5, 5), h=(8, -18, 6), jaw=14, tail=(0.0, 24.0), bristle=1.4),
        dict(bzu=-0.09, c=(0, 1, -3), p=(0, 0, 3), head=(0.0, 0.02, 0.040), h=(4, -6, 3), jaw=10, tail=(0.0, 10.0), fall=0.12, free=0.15, bristle=0.9, loose=0.15),
        dict(bzu=-0.16, head=(0.0, 0.02, 0.070), h=(0, -4, 0), jaw=8, tail=(0.0, -4.0), fall=0.40, free=0.5, bristle=0.5, loose=0.30),
        dict(bzu=-0.20, head=(0.0, 0.0, 0.020), h=(0, 4, 0), jaw=6, tail=(0.0, -10.0), fall=0.76, free=0.9, blink=1, bristle=0.2, loose=0.65),
        dict(bzu=-0.20, h=(0, 10, 0), jaw=5, tail=(0.0, -14.0), fall=1.04, free=1.0, blink=1, bristle=-0.1, loose=1.15),
        dict(bzu=-0.20, h=(0, 10, 0), jaw=5, tail=(0.0, -14.0), fall=1.0, free=1.0, blink=1, bristle=-0.2, loose=1.0),
        dict(bzu=-0.20, h=(0, 10, 0), jaw=5, tail=(0.0, -14.0), fall=1.0, free=1.0, blink=1, bristle=-0.2, loose=1.0),
    ],
    limp=dict(down_f=(0.03, -0.11, -0.33, 35), down_h=(0.03, -0.05, -0.30, 30), up_f=(0.24, -0.15, -0.26, 40), up_h=(0.22, -0.08, -0.24, 35)),
    dead_head=(0.05, 0.02, -0.04),
    turn={0: 42.0, 180: -42.0},
)


def paint(names, x, y, z, reg, R, np):
    """The ropes are solids; paint only says which stretch of them is lichen and which hangs in the shade underneath."""
    fur = reg == R["fur"]
    core = np.isin(names, ("trunk", "neck", "tail"))
    reg[core] = R["furdp"]
    for l in ("fl", "fr", "hl", "hr"):
        reg[np.isin(names, ("ua_" + l, "fa_" + l))] = R["furdp"]
    vt = np.char.startswith(names.astype(str), "vine_trunk")
    n = _n1(np, y * 1.3 + 3.0, x * 2.2 + 9.0, 0.17)
    reg[vt & (z > 0.13) & (n > 0.62)] = R["moss"]
    reg[vt & fur & (z < -0.02)] = R["furdk"]
    vn = np.char.startswith(names.astype(str), "vine_neck")
    reg[vn & (z < -0.05)] = R["furdk"]
    return reg


def _n1(np, a, b, s):
    x, y = a / s, b / s
    i, j = np.floor(x), np.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    h = lambda p, q: (lambda w: w - np.floor(w))(np.sin(p * 127.1 + q * 311.7) * 43758.5453)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
