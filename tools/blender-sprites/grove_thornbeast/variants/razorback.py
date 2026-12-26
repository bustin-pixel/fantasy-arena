"""The Wilds' RAZORBACK (unit id razorback): a huge bristling brute of a wild boar -- all shoulder, falling away to a lean rump,
a long scarred wedge of a head, two long tusks (his right one is broken short), dark hide caked with dried mud, and down the
spine his signature: a ridge of long PALE bone-coloured quills in three rows, fanned like a crest.
A table for ../beast.py. Units: 1.0 is about the height of his back. Forward is -Y, his left is +X.
The look is the game's hand-drawn razorback (src/assets/sprites.ts, drawRazorback): the data's hide #5a3f2c and bone #d9c2a3.
Not the Hunter's boar (russet, a short black ridge, a pink snout): darker and greyer, front-heavy, longer in the leg and the head."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)

_H = 1.22        # the head is written at scale 1 and enlarged here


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


# ---- the quills. Each is a line of pixels with a dark root and a pale shaft (beast.py, STROKES), standing on the spine and leaning
# back; the outer rows splay to the sides. Ragged on purpose: no two neighbours have the same length or lean.
_BONE = ["2a1d15", "8a7355", "bfa582", "d9c2a3", "f3e6cc"]
_BONE_FAR = ["2a1d15", "6b563f", "8a7355", "bfa582", "d9c2a3"]


def _quill(name, x, y, length, lean, splay=0.0, far=False, near=0.0, **kw):
    d = dict(name=name, root=(x, y), length=length, lean=lean, splay=splay, curve=14.0, rise=20.0, cols=_BONE_FAR if far else _BONE,
             stops=(0.10, 0.24, 0.42, 0.72), edge="1a110b", w=(0.74, 0.34), tol=0.05, sink=0.02, near=near, least=5)
    d.update(kw)
    return d


def _ridge():
    q = []
    # the middle row: poll to rump, longest over the shoulder; they fall a little to one side and the other in turn, so that seen end-on
    # they are a sheaf and not one line. (y, length, lean, splay)
    mid = [(-0.50, 0.17, 22, 5), (-0.37, 0.26, 26, -8), (-0.235, 0.33, 24, 7), (-0.10, 0.34, 32, -9), (0.025, 0.30, 26, 8), (0.13, 0.26, 24, -10),
           (0.225, 0.22, 24, 9), (0.32, 0.16, 26, -6)]
    for i, (y, ln, le, sp) in enumerate(mid):
        q.append(_quill(f"qm{i}", 0.0, y, ln, le, splay=sp))
    side = {"l": [(-0.42, 0.19, 24, 32), (-0.29, 0.26, 30, 38), (-0.15, 0.27, 28, 32), (-0.02, 0.24, 28, 36), (0.075, 0.21, 24, 26)],
            "r": [(-0.44, 0.17, 28, 36), (-0.31, 0.25, 24, 33), (-0.175, 0.28, 34, 38), (-0.045, 0.25, 24, 32), (0.175, 0.17, 26, 26)]}
    for nm, sg in (("l", 1.0), ("r", -1.0)):
        for i, (y, ln, le, sp) in enumerate(side[nm]):
            q.append(_quill(f"q{nm}{i}", 0.10 * sg, y, ln, le, splay=sg * sp, w=(0.66, 0.0), hide=(135, 180) if (nm, i) == ("r", 4) else ()))
    return q


def _hair(name, x, y, length, lean, splay=0.0, **kw):
    """A lock of dark bristle hanging off the throat, the chest or the belly."""
    d = dict(name=name, root=(x, y), under=True, length=length, lean=lean, splay=splay, curve=-12.0, rise=0.0, cols=["231812", "35251c"], stops=(0.45,),
             edge=None, w=(0.6, 0.0), tol=0.05, sink=0.03, least=2, alive=True)
    d.update(kw)
    return d


def _scar(name, col="9c7361", **kw):
    d = dict(name=name, cols=[col], stops=(), edge=None, tol=0.05, least=3, skin=True)
    d.update(kw)
    return d


V = dict(
    id="razorback",
    s_px=33.5,
    centre_y=-0.33,
    current={},                      # the game has no pixel razorback: it is drawn by hand
    outline="1a110b",
    ramps=dict(  # shadow, base, light, highlight
        fur=("35251c", "523a2a", "684c37", "80624a"),
        furdk=("231812", "38261b", "49332a", "5a3f2c"),          # the belly, the far masses, the ears
        furdp=("1a110b", "2a1d15", "3d2b20", "49332a"),          # the root of the ridge, the hooves
        pale=("4a2f29", "74503f", "946a54", "946a54"),           # the flat of the snout: dark leather
        nose=("1a110b", "1a110b", "1a110b", "1a110b"),
        claw=("8a7355", "bfa582", "d9c2a3", "f3e6cc"),
        mouth=("5e2f2a", "5e2f2a", "5e2f2a", "5e2f2a"),
        teeth=("bfa582", "f3e6cc", "f3e6cc", "f3e6cc"),
        earin=("49332a", "49332a", "49332a", "49332a"),
        mud=("3f3228", "614f3e", "7c6852", "95816a"),            # dried mud
    ),
    extra_regions=[("mud", 1.0, 0.06, 0.60, 9.0, 2, True)],
    eye=("f0a83c", "1a110b"),
    eyes_by_still=True,
    trail=("38261b", "bfa582", "f3e6cc"),
    tones=dict(fur=(0.05, 0.74, 0.96), furdk=(0.06, 0.62, 9.0), furdp=(0.02, 0.58, 9.0), pale=(-0.02, 0.50, 9.0)), far_drop=1,
    # ---- the spine: a barrel of a chest carried high, the back falling away to a narrow rump
    hip=(0.29, 0.540), sho=(-0.23, 0.725), zc=0.64, lie_z=0.30,
    trunk=[(-0.42, 0.08, 0.08, -0.02), (-0.39, 0.15, 0.145, -0.01), (-0.29, 0.205, 0.195, -0.005), (-0.10, 0.24, 0.225, 0.0), (0.25, 0.265, 0.25, 0.0),
           (0.55, 0.33, 0.31, 0.0), (0.85, 0.395, 0.375, 0.0), (1.12, 0.385, 0.365, 0.0), (1.28, 0.27, 0.27, -0.01),
           (1.35, 0.09, 0.10, -0.03)],
    trunk_n=2.1,
    lumps=[
        dict(name="hump", on="C", size=(0.54, 0.66, 0.46), at=(0.0, 0.02, 0.255), reg="fur", grp="body"),
        # the shoulder shields: the slabs of gristle a boar fights with
        dict(name="shield", on="C", sym=True, size=(0.24, 0.46, 0.52), at=(0.285, 0.02, -0.01), n=(0.9, 0.9), reg="fur", grp="body", caster=False),
        # the head (origin: the middle of the skull): a long deep wedge
        _h(dict(name="skull", on="H", size=(0.40, 0.46, 0.43), at=(0.0, 0.0, 0.0), n=(0.95, 0.95), reg="fur", grp="head")),
        _h(dict(name="snout", on="H", kind="cone", path=[(0.0, -0.08, -0.030), (0.0, -0.26, -0.060), (0.0, -0.42, -0.080), (0.0, -0.545, -0.088)],
                r=(0.178, 0.096), reg="fur", grp="head", caster=False)),
        _h(dict(name="disc", on="H", size=(0.215, 0.065, 0.205), at=(0.0, -0.548, -0.086), n=(0.7, 0.9), reg="pale", grp="head", caster=False)),
        _h(dict(name="jaw", on="J", size=(0.18, 0.44, 0.09), at=(0.0, -0.250, -0.178), reg="furdk", grp="jaw", caster=False)),
        _h(dict(name="gullet", on="J", size=(0.13, 0.32, 0.022), at=(0.0, -0.265, -0.146), reg="mouth", grp="jaw", caster=False)),
        _h(dict(name="cheek", on="H", sym=True, size=(0.19, 0.30, 0.31), at=(0.145, 0.04, -0.080), reg="fur", grp="head", caster=False)),
        _h(dict(name="brow", on="H", sym=True, kind="cone", path=[(0.200, -0.070, 0.150), (0.125, -0.160, 0.120), (0.035, -0.210, 0.060)], r=(0.042, 0.032),
                reg="furdp", grp="head", caster=False)),
        # the ears: small, ragged, laid half back
        _h(dict(name="ear_l", on="EL", kind="cone", path=[(0.135, 0.06, 0.12), (0.200, 0.10, 0.205), (0.250, 0.15, 0.275)], r=(0.078, 0.012),
                flat=0.45, up=(-1, -1, 0), reg="furdk", grp="ear", caster=False)),
        _h(dict(name="ear_r", on="ER", kind="cone", path=[(-0.135, 0.06, 0.12), (-0.200, 0.10, 0.205), (-0.250, 0.15, 0.275)], r=(0.078, 0.012),
                flat=0.45, up=(-1, 1, 0), reg="furdk", grp="ear", caster=False)),
    ],
    strokes=_ridge() + [
        # shaggy underneath: a beard on the throat, locks on the chest and the belly
        _hair("beard0", 0.06, -0.62, 0.12, 165, 8), _hair("beard1", -0.05, -0.55, 0.14, 160, -8), _hair("beard2", 0.04, -0.46, 0.15, 158, 5),
        _hair("belly0", 0.05, 0.00, 0.10, 150), _hair("belly1", -0.05, 0.10, 0.09, 150), _hair("belly2", 0.03, 0.20, 0.08, 145),
        # old scars: two raking his right flank, one long one on his left, one across the bridge of the snout
        _scar("scar_r0", flank=(-1, [(0.02, 0.86), (0.07, 0.76), (0.09, 0.66)])), _scar("scar_r1", flank=(-1, [(0.12, 0.82), (0.16, 0.74), (0.175, 0.67)])),
        _scar("scar_l0", flank=(1, [(0.21, 0.80), (0.13, 0.72), (0.03, 0.67)])),
        _scar("scar_f", on="H", path=[_hv(p) for p in [(0.075, -0.250, 0.085), (0.0, -0.300, 0.072), (-0.085, -0.340, 0.035)]]),
        # the tusks: his left sweeps out and up past the brow; his right is broken off short, blunt
        dict(name="tusk_l", on="H", path=[_hv(p) for p in [(0.085, -0.370, -0.165), (0.185, -0.430, -0.140), (0.235, -0.430, -0.030), (0.195, -0.365, 0.095)]],
             w=(0.66, 0.0), cols=["8a7355", "bfa582", "f3e6cc"], stops=(0.0, 0.16), edge="1a110b", tol=0.12, least=3, always=True),
        dict(name="tusk_r", on="H", path=[_hv(p) for p in [(-0.085, -0.370, -0.165), (-0.170, -0.425, -0.150), (-0.200, -0.430, -0.075)]],
             w=(1.1, 0.0), cols=["8a7355", "bfa582", "f3e6cc"], stops=(0.0, 0.16), edge="1a110b", tol=0.12, least=3, always=True),
    ],
    head_at=(0.0, -0.33, -0.075), head_pitch=11.0, head_scale=1.0, jaw_rest=0.0,
    jaw_at=_hv((0.0, -0.05, -0.13)), ear_at=_hv((0.14, 0.06, 0.13)),
    eyes=(_hv((0.140, -0.150, 0.062)), (0.7, -1.0, 0.25)),
    neck=dict(at=(0.0, -0.08, 0.02), d0=(0.0, -1.0, -0.15), to=_hv((0.0, 0.10, 0.01)), d1=(0.0, -1.0, -0.30),
              secs=[(-0.5, 0.33, 0.35, 0.0), (0.0, 0.335, 0.36, 0.02), (0.5, 0.305, 0.325, 0.02), (1.0, 0.25, 0.27, 0.0), (1.45, 0.15, 0.15, 0.0)]),
    # the tail: a thin whip with a tuft, hanging
    tail=dict(at=(0.0, 0.200, 0.090), d0=(0.0, 0.95, 0.10), vec=(0.0, 0.10, -0.20), d1=(0.0, 0.0, -1.0),
              secs=[(-0.3, 0.03, 0.03, 0.0), (0.0, 0.038, 0.038, 0.0), (0.6, 0.032, 0.032, 0.0), (0.95, 0.05, 0.05, 0.0), (1.20, 0.014, 0.014, 0.0)]),
    # ---- the legs: heavy at the shoulder, thin and long at the cannon, black hooves
    fore=dict(joint=(0.255, 0.0, -0.125), ua=0.300, fa=0.290, wrist=(0.0, 0.02, 0.08), pole=(0.06, 1.0, 0.0),
              ua_sec=[(0.06, 0.12, 0.17), (0.0, 0.145, 0.195), (-0.15, 0.110, 0.125), (-0.300, 0.078, 0.084)],
              fa_sec=[(0.02, 0.078, 0.084), (-0.14, 0.068, 0.070), (-0.290, 0.062, 0.064)],
              paw=dict(size=(0.155, 0.180, 0.11), at=(0.0, -0.022, 0.055)), claws=[], lower="mud", upper="fur", paw_reg="furdp"),
    hind=dict(joint=(0.165, 0.02, -0.04), ua=0.235, fa=0.225, wrist=(0.0, 0.07, 0.17), pole=(0.05, -1.0, 0.30),
              ua_sec=[(0.07, 0.115, 0.17), (0.0, 0.140, 0.205), (-0.12, 0.112, 0.14), (-0.235, 0.080, 0.086)],
              fa_sec=[(0.02, 0.080, 0.086), (-0.12, 0.068, 0.070), (-0.225, 0.060, 0.062)],
              paw=dict(size=(0.145, 0.17, 0.11), at=(0.0, -0.022, 0.055)), mt=(0.058, 0.062), claws=[],
              lower="mud", upper="fur", paw_reg="furdp"),
    paws=dict(fl=(0.305, -0.365, 6.0), fr=(-0.305, -0.300, -6.0), hl=(0.195, 0.345, 4.0), hr=(-0.195, 0.400, -4.0)),
    gaps=dict(leg_body=0.045, head_body=0.034),
    # ---- the clips
    idle=[dict(breath=b, c_z=u, ears=(0.0, er), h=(0.0, hp, 0.0), head=(0.0, 0.0, hz), jaw=j, tail=(tl, tu), bristle=br)
          for f, (b, u, er, hp, hz, j, tl, tu, br) in enumerate([
              (0.0, 0, 0, 0, 0.0, 0, 0, 0, 0), (0.4, 0, 0, 0, 0.0, 0, 0, 0, 0), (0.9, 1, 0, -1, 0.0, 0, 0, 0, 0), (1.0, 1, 0, -3, 0.012, 0, 10, 6, 0.5),
              (0.8, 1, 34, 4, -0.012, 6, 24, 14, 1.0), (0.45, 0, 12, 1, 0.0, 2, -10, 4, 0.6), (0.15, 0, 0, 0, 0.0, 0, 0, 0, 0), (0.0, 0, 0, 0, 0.0, 0, 0, 0, 0)])],
    gait=dict(duty=0.52, stride=0.30, lift=0.115, flex=40.0, phase=dict(fl=0.0, hr=0.04, fr=0.5, hl=0.54), hind_fwd=-0.01),
    walk=[dict(bz=bz, c=(2.0 * _C((f - 1) / 8), 0.0, 0.0), p=(-2.5 * _C((f - 1) / 8), 0.0, 0.0),
               head=(0.0, -0.010, hz * 0.030), h=(0.0, hp, 0.0), tail=(8.0 * _C((f - 2) / 8), 16.0 + tl), ears=(14.0, 14.0))
          for f, (bz, hz, hp, tl) in enumerate([(0, 0, 0, 0), (-1, -1, 2, 5), (0, 0, 0, 8), (1, 0, -2, 3),
                                                (0, 0, 0, 0), (-1, -1, 2, 5), (0, 0, 0, 8), (1, 0, -2, 3)])],
    attack=[
        None,
        dict(by=0.028, p=(0, -3, 0), p_z=-1, head=(0.0, 0.030, -0.010), h=(0, 4, 0), ears=(4, 4), tail=(0.0, 10.0), bristle=0.4),
        dict(by=0.052, p=(0, -6, 0), p_z=-2, rise=-1, head=(0.0, 0.045, 0.000), h=(-3, 9, -5), ears=(-6, -6), tail=(0.0, 18.0), bristle=1.0),
        dict(by=-0.040, rise=5, p=(0, 2, 0), c=(0, -5, 0), c_y=-0.05, head=(0.0, -0.045, 0.085), h=(4, -23, 9), jaw=14, ears=(26, 26),
             tail=(0.0, 40.0), bristle=0.6),
        dict(by=-0.036, rise=4, p=(0, 2, 0), c=(0, -4, 0), c_y=-0.05, head=(0.0, -0.040, 0.098), h=(6, -27, 12), jaw=8, ears=(26, 26),
             tail=(6.0, 34.0), bristle=0.6),
        dict(by=-0.014, bz=-1, rise=0, c=(0, 2, 0), c_y=-0.015, head=(0.0, -0.030, 0.045), h=(2, -10, 3), jaw=2, ears=(16, 16), tail=(-5.0, 16.0), bristle=0.4),
        dict(by=0.0, head=(0.0, -0.006, -0.004), h=(0, 1, 0), ears=(5, 5), tail=(0.0, 5.0)),
        None,
    ],
    trail_bulge=(0.0, 0.0, 0.0),
    # the entrance: 0-3 a gallop that loops (gathered in the air; the hind legs strike and drive; stretched out in the air; the forelegs
    # strike), the quills streaming back; 4 he skids: forelegs braced, haunches down, the quills up; 5 the still
    extra=dict(charge=dict(dirs=("s", "e", "w"), loop=4, frames=[
        dict(bz=1, p=(0, -7, 0), c=(0, 7, 0), head=(0.0, 0.00, 0.010), h=(0, -4, 0), ears=(40, 40), tail=(0.0, 92.0), bristle=-0.35,
             paws=dict(fl=(-0.02, 0.27, 0.15, 48), fr=(0.02, 0.19, 0.19, 52), hl=(0.01, -0.27, 0.09, -12), hr=(-0.01, -0.20, 0.12, -8))),
        dict(bz=0, rise=5, p=(0, -3, 0), c=(0, -2, 0), head=(0.0, -0.03, 0.000), h=(0, -2, 0), ears=(48, 48), tail=(6.0, 80.0), bristle=-0.55,
             paws=dict(fl=(0.0, 0.00, 0.23, 34), fr=(0.0, -0.10, 0.20, 18), hl=(0.0, -0.17, 0.0), hr=(0.0, -0.05, 0.0))),
        dict(bz=2, rise=2, p=(0, 5, 0), c=(0, -4, 0), head=(0.0, -0.04, 0.005), h=(0, -2, 0), ears=(50, 50), tail=(0.0, 86.0), bristle=-0.45,
             paws=dict(fl=(0.0, -0.20, 0.13, -14), fr=(0.0, -0.24, 0.09, -16), hl=(0.0, 0.27, 0.15, 55), hr=(0.0, 0.20, 0.10, 50))),
        dict(bz=0, rise=-3, p=(0, 6, 0), c=(0, 3, 0), head=(0.0, 0.00, 0.015), h=(0, -3, 0), ears=(42, 42), tail=(-6.0, 98.0), bristle=-0.20,
             paws=dict(fl=(0.0, -0.04, 0.0), fr=(0.0, 0.10, 0.0, 16), hl=(0.0, 0.04, 0.18, 36), hr=(0.0, 0.14, 0.20, 48))),
        dict(by=0.060, bz=-4, rise=12, p=(0, -10, 0), c=(0, -2, 0), head=(0.0, 0.045, 0.010), h=(0, -4, 0), jaw=10, ears=(50, 50), tail=(0.0, 108.0), bristle=1.0,
             paws=dict(fl=(0.020, -0.120, 0.0, -14), fr=(-0.020, -0.150, 0.0, -14), hl=(0.045, -0.26, 0.0), hr=(-0.045, -0.20, 0.0))),
        None])),
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -4, 5), h=(7, -14, 6), jaw=14, ears=(40, 40), tail=(0.0, 30.0), bristle=0.8),
        dict(bzu=-0.10, c=(0, 1, -3), p=(0, 0, 3), head=(0.0, 0.02, 0.085), h=(4, -4, 3), jaw=10, ears=(50, 50), tail=(0.0, 12.0), fall=0.10, free=0.15, bristle=0.4),
        dict(bzu=-0.19, c=(0, 0, 0), head=(0.0, 0.02, 0.140), h=(0, -4, 0), jaw=8, ears=(50, 50), tail=(0.0, -6.0), fall=0.36, free=0.5, bristle=0.3),
        dict(bzu=-0.23, head=(0.0, 0.0, 0.050), h=(0, 4, 0), jaw=6, ears=(50, 50), tail=(0.0, -14.0), fall=0.72, free=0.9, blink=1, bristle=0.3),
        dict(bzu=-0.23, h=(0, 10, 0), jaw=5, ears=(50, 50), tail=(0.0, -18.0), fall=1.04, free=1.0, blink=1, bristle=0.3),
        dict(bzu=-0.23, h=(0, 10, 0), jaw=5, ears=(50, 50), tail=(0.0, -18.0), fall=1.0, free=1.0, blink=1, bristle=0.3),
        dict(bzu=-0.23, h=(0, 10, 0), jaw=5, ears=(50, 50), tail=(0.0, -18.0), fall=1.0, free=1.0, blink=1, bristle=0.3),
    ],
    limp=dict(down_f=(0.03, -0.13, -0.44, 35), down_h=(0.03, -0.05, -0.38, 30), up_f=(0.32, -0.18, -0.34, 40), up_h=(0.30, -0.09, -0.30, 35)),
    dead_head=(0.08, -0.03, -0.06),
    turn={0: 38.0, 180: -38.0},
)


def _n1(np, a, b, s):
    """Smooth value noise in 0..1 over two coordinates: the ragged edge of a mud cake."""
    x, y = a / s, b / s
    i, j = np.floor(x), np.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    h = lambda p, q: (lambda w: w - np.floor(w))(np.sin(p * 127.1 + q * 311.7) * 43758.5453)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk, neck and tail: x across, y along (0..1), z up from the middle)."""
    fur = reg == R["fur"]
    tr = names == "trunk"
    nk = names == "neck"
    rag = _n1(np, y * 0.55 + (x > 0) * 7.3, z * 0.4, 0.10)
    reg[tr & fur & (z < -0.030 + 0.18 * (rag - 0.5))] = R["mud"]                       # the belly and the flanks, caked, with a ragged edge
    reg[tr & (z < -0.20)] = R["furdk"]
    for i, l in enumerate(("fl", "fr", "hl", "hr")):                                   # and up the legs
        a = _n1(np, x + 3.1 * i, y + z * 0.3, 0.075)
        reg[(names == "ua_" + l) & (z < -0.150 + 0.13 * (a - 0.5))] = R["mud"]
    for i, n in enumerate(("shield_l", "shield_r")):
        a = _n1(np, y + 5.7 * i, z * 0.5, 0.080)
        reg[(names == n) & (z < -0.170 + 0.17 * (a - 0.5))] = R["mud"]
    reg[nk & fur & (z < -0.10)] = R["furdk"]                                           # the throat
    # a dark saddle under the ridge, its edge in ragged points: the quills stand out against it
    zig = 0.055 * np.abs(((y * 7.0) % 1.0) * 2 - 1)
    reg[tr & fur & (y > -0.05) & (z > 0.165 + 0.055 * np.clip(y, 0, 1) - zig)] = R["furdk"]
    zigh = 0.065 * np.abs(((y * 9.0) % 1.0) * 2 - 1)
    reg[(names == "hump") & (z > 0.215 - zigh)] = R["furdk"]
    reg[nk & fur & (z > 0.215 - 0.06 * np.abs(((y * 3.5) % 1.0) * 2 - 1))] = R["furdk"]
    # the root of the ridge, along the spine
    reg[tr & (z > 0.13) & (np.abs(x) < 0.085) & (y > -0.10)] = R["furdp"]
    reg[nk & (z > 0.15) & (np.abs(x) < 0.085)] = R["furdp"]
    reg[(names == "hump") & (np.abs(x) < 0.085) & (z > 0.27)] = R["furdp"]
    reg[names == "tail"] = R["furdk"]
    reg[(names == "tail") & (y > 0.80)] = R["furdp"]                                    # the tuft
    for n in ("cheek_l", "cheek_r"):
        reg[(names == n) & (z < -0.165)] = R["furdk"]
    reg[(names == "snout") & (z < -0.205)] = R["furdk"]
    dc = names == "disc"
    reg[dc & (y < -0.655) & (np.abs(np.abs(x) - 0.056) < 0.028) & (np.abs(z + 0.100) < 0.036)] = R["nose"]
    return reg
