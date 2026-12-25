"""The Druid's SPIRIT WOLF (unit id wolf): a lean grey wolf with bright green eyes.
A table for ../beast.py. Units: 1.0 is about the height of the withers. Forward is -Y, its left is +X."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)

V = dict(
    id="wolf",
    s_px=29.0,
    centre_y=-0.09,
    current=dict(se=((29, 72), (15, 55)), ne=((30, 72), (25, 64))),
    outline="273300",               # the current sprite's own: a near-black green, the spirit's rim
    ramps=dict(
        fur=("4a4f5c", "575e6b", "667080", "8d97a6"),
        furdk=("2b2e33", "4a4f5c", "575e6b", "667080"),
        furdp=("2b2e33", "4a4f5c", "575e6b", "667080"),
        pale=("667080", "9190a0", "b4bdc9", "dde3ec"),
        nose=("0d0b12", "17141f", "332c3f", "332c3f"),
        claw=("9190a0", "b4bdc9", "dde3ec", "dde3ec"),
        mouth=("5d3b2e", "5d3b2e", "5d3b2e", "5d3b2e"),
        teeth=("b4bdc9", "dde3ec", "dde3ec", "dde3ec"),
        earin=("3d272a", "3d272a", "3d272a", "3d272a"),
    ),
    eye=("a3e635", "49ad00"),       # the data's accent, and the current sprite's green beside it
    trail=("4a4f5c", "b4bdc9", "dde3ec"),
    tones=dict(fur=(0.04, 0.42, 0.76), pale=(-0.05, 0.40, 0.80)), far_drop=2,
    hip=(0.32, 0.76), sho=(-0.30, 0.76), zc=0.76, lie_z=0.24,
    trunk=[(-0.36, 0.06, 0.07, 0.02), (-0.26, 0.18, 0.18, 0.02), (0.0, 0.245, 0.235, 0.01), (0.35, 0.225, 0.21, 0.03),
           (0.70, 0.255, 0.25, 0.0), (1.0, 0.275, 0.285, -0.025), (1.22, 0.22, 0.24, -0.02), (1.36, 0.07, 0.09, -0.02)],
    trunk_n=2.0,
    lumps=[
        dict(name="skull", on="H", size=(0.44, 0.38, 0.36), at=(0.0, 0.0, 0.0), reg="fur", grp="head"),
        dict(name="snout", on="H", size=(0.185, 0.28, 0.16), at=(0.0, -0.250, -0.060), reg="fur", grp="head", caster=False),
        dict(name="nose", on="H", size=(0.085, 0.065, 0.07), at=(0.0, -0.380, -0.035), reg="nose", grp="head", caster=False),
        dict(name="jaw", on="J", size=(0.145, 0.24, 0.065), at=(0.0, -0.230, -0.140), reg="pale", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.11, 0.19, 0.022), at=(0.0, -0.240, -0.112), reg="mouth", grp="jaw", caster=False),
        dict(name="cheek", on="H", sym=True, size=(0.17, 0.24, 0.27), at=(0.175, 0.04, -0.075), reg="fur", grp="head", caster=False),
        dict(name="ear", on="E", sym=True, kind="cone", path=[(0.130, 0.04, 0.10), (0.155, 0.05, 0.23), (0.180, 0.06, 0.355)], r=(0.115, 0.014),
             flat=0.50, reg="fur", grp="ear", caster=False),
        dict(name="fang_u", on="H", sym=True, kind="cone", path=[(0.055, -0.335, -0.110), (0.057, -0.340, -0.170)], r=(0.020, 0.007),
             reg="teeth", grp="head", caster=False),
        dict(name="fang_d", on="J", sym=True, kind="cone", path=[(0.046, -0.320, -0.120), (0.048, -0.325, -0.070)], r=(0.017, 0.007),
             reg="teeth", grp="jaw", caster=False),
    ],
    head_at=(0.0, -0.29, 0.41), head_pitch=6.0, head_scale=1.16, jaw_rest=10.0,
    jaw_at=(0.0, -0.09, -0.125), ear_at=(0.14, 0.045, 0.11),
    eyes=((0.115, -0.155, 0.045), (0.6, -1.0, 0.25)),
    neck=dict(at=(0.0, -0.08, 0.04), d0=(0.0, -0.70, 0.70), to=(0.0, 0.08, -0.05), d1=(0.0, -0.75, 0.65),
              secs=[(-0.45, 0.22, 0.24, 0.0), (0.0, 0.24, 0.26, 0.0), (0.5, 0.225, 0.225, 0.0), (1.0, 0.19, 0.175, 0.0), (1.35, 0.10, 0.10, 0.0)]),
    # the tail: from the pelvis pivot; it hangs back and down, fat in the middle
    tail=dict(at=(0.0, 0.19, 0.06), d0=(0.0, 0.80, -0.60), vec=(0.0, 0.20, -0.46), d1=(0.0, 0.25, -0.97),
              secs=[(-0.15, 0.04, 0.04, 0.0), (0.0, 0.075, 0.075, 0.0), (0.35, 0.115, 0.115, 0.0), (0.7, 0.125, 0.125, 0.0), (0.92, 0.08, 0.08, 0.0),
                    (1.0, 0.015, 0.015, 0.0)]),
    fore=dict(joint=(0.180, 0.0, -0.12), ua=0.29, fa=0.31, wrist=(0.0, 0.02, 0.07), pole=(0.06, 1.0, 0.0),
              ua_sec=[(0.05, 0.105, 0.14), (0.0, 0.125, 0.165), (-0.15, 0.105, 0.118), (-0.29, 0.090, 0.094)],
              fa_sec=[(0.02, 0.090, 0.094), (-0.15, 0.082, 0.084), (-0.31, 0.076, 0.078)],
              paw=dict(size=(0.175, 0.21, 0.10), at=(0.0, -0.035, 0.05)), claws=[], lower="fur", upper="fur", paw_reg="fur"),
    hind=dict(joint=(0.175, 0.02, -0.07), ua=0.28, fa=0.29, wrist=(0.0, 0.10, 0.24), pole=(0.05, -1.0, 0.30),
              ua_sec=[(0.06, 0.12, 0.18), (0.0, 0.142, 0.215), (-0.14, 0.118, 0.15), (-0.28, 0.092, 0.098)],
              fa_sec=[(0.02, 0.092, 0.098), (-0.15, 0.080, 0.082), (-0.29, 0.072, 0.074)],
              paw=dict(size=(0.170, 0.205, 0.098), at=(0.0, -0.032, 0.049)), mt=(0.072, 0.076), claws=[],
              lower="fur", upper="fur", paw_reg="fur"),
    paws=dict(fl=(0.195, -0.335, 4.0), fr=(-0.195, -0.285, -4.0), hl=(0.190, 0.375, 5.0), hr=(-0.190, 0.435, -5.0)),
    gaps=dict(leg_body=0.040, head_body=0.040),
    # idle: the flank breathes, the tail sways, the right ear flicks on 5
    idle=[dict(breath=b, c_z=u, tail=(9.0 * _S(f / 8), 0.0), ears=(0.0, er), h=(0.0, hp, 0.0))
          for f, (b, u, er, hp) in enumerate([(0.0, 0, 0, 0), (0.35, 0, 0, 0), (0.85, 0, 0, 0), (1.0, 1, 0, 0), (1.0, 1, 0, -1),
                                              (0.65, 1, 38, -1), (0.3, 0, 14, 0), (0.0, 0, 0, 0)])],
    # walk: a light, quick trot, the legs in diagonal pairs (left fore + right hind, then right fore + left hind)
    gait=dict(duty=0.54, stride=0.30, lift=0.15, flex=42.0, phase=dict(fl=0.0, hr=0.04, fr=0.5, hl=0.54), hind_fwd=-0.02),
    walk=[dict(bz=bz, c=(2.0 * math.cos(2 * math.pi * (f - 1) / 8), 0.0, 0.0), p=(-2.5 * math.cos(2 * math.pi * (f - 1) / 8), 0.0, 0.0),
               head=(0.0, -0.015, hz * 0.042 - 0.03), h=(0.0, 5.0 + hp, 0.0), tail=(6.0 * math.cos(2 * math.pi * (f - 2) / 8), 28.0 + tl),
               ears=(12.0, 12.0))
          for f, (bz, hz, hp, tl) in enumerate([(0, 0, 0, 0), (-1, 0, 1, 4), (0, 0, 0, 6), (1, -1, -1, 2),
                                                (0, 0, 0, 0), (-1, 0, 1, 4), (0, 0, 0, 6), (1, -1, -1, 2)])],
    # attack: it gathers, snaps a bite forward and down, holds and tugs, recovers. The bite is frame 3. The paws never move.
    attack=[
        None,
        dict(by=0.025, bz=-1, p=(0, -2, 0), head=(0.0, 0.05, -0.03), h=(0, 5, 0), jaw=6, ears=(30, 30), tail=(0.0, 8.0)),
        dict(by=0.045, bz=-2, rise=-3, p=(0, -4, 0), c_y=0.02, head=(0.0, 0.10, -0.09), h=(0, -6, 0), jaw=30, ears=(50, 50), tail=(0.0, 16.0)),
        dict(by=-0.030, bz=-1, c=(0, 7, 0), c_y=-0.045, head=(0.0, -0.20, -0.25), h=(0, 24, 0), jaw=34, ears=(50, 50), tail=(0.0, 22.0), trail=0),
        dict(by=-0.028, bz=-2, c=(3, 8, 3), c_y=-0.045, head=(0.012, -0.185, -0.27), h=(7, 27, 12), jaw=2, ears=(50, 50), tail=(8.0, 20.0)),
        dict(by=-0.010, bz=-1, c=(-1, 4, -1), c_y=-0.015, head=(-0.006, -0.10, -0.15), h=(-4, 15, -6), jaw=10, ears=(35, 35), tail=(-6.0, 12.0)),
        dict(by=0.0, head=(0.0, -0.02, -0.03), h=(0, 3, 0), jaw=3, ears=(14, 14), tail=(0.0, 4.0)),
        None,
    ],
    trail_bulge=(0.0, 0.0, 0.0),
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -5, 5), h=(8, -16, 6), jaw=22, ears=(40, 40), tail=(0.0, 30.0)),
        dict(bzu=-0.14, c=(0, 3, -3), p=(0, 0, 3), h=(4, 6, 3), jaw=12, ears=(50, 50), tail=(0.0, 10.0), fall=0.10, free=0.15),
        dict(bzu=-0.28, c=(0, 2, 0), h=(0, 10, 0), jaw=8, ears=(50, 50), tail=(0.0, -10.0), fall=0.36, free=0.5),
        dict(bzu=-0.36, h=(0, 12, 0), jaw=6, ears=(50, 50), tail=(0.0, -20.0), fall=0.72, free=0.9, blink=1),
        dict(bzu=-0.36, h=(0, 14, 0), jaw=5, ears=(50, 50), tail=(0.0, -24.0), fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.36, h=(0, 14, 0), jaw=5, ears=(50, 50), tail=(0.0, -24.0), fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.36, h=(0, 14, 0), jaw=5, ears=(50, 50), tail=(0.0, -24.0), fall=1.0, free=1.0, blink=1),
    ],
    limp=dict(down_f=(0.02, -0.16, -0.54, 40), down_h=(0.02, -0.02, -0.48, 35), up_f=(0.30, -0.24, -0.44, 45), up_h=(0.30, -0.08, -0.40, 40)),
    dead_head=(0.07, -0.05, -0.22),
    turn={0: 38.0, 180: -38.0},
)


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk, neck and tail: x across, y along (0..1), z up from the middle)."""
    fur = reg == R["fur"]
    # the trunk: a pale belly and chest, a darker saddle along the back
    tr = names == "trunk"
    reg[tr & fur & (z < -0.11 - 0.06 * np.clip(y, 0, 1))] = R["pale"]
    reg[tr & fur & (y > 1.04) & (z < 0.08)] = R["pale"]
    reg[tr & fur & (z > 0.15) & (np.abs(x) < 0.15)] = R["furdk"]
    nk = names == "neck"
    reg[nk & fur & (z < -0.06)] = R["pale"]                      # the throat
    reg[nk & fur & (z > 0.16) & (np.abs(x) < 0.12)] = R["furdk"]    # the hackles
    tl = names == "tail"
    reg[tl & fur & (z > 0.045)] = R["furdk"]
    reg[tl & (y > 0.86)] = R["furdk"]
    # the face: pale below the eyes and along the sides of the snout, a darker bridge
    reg[(names == "snout") & (z < -0.060)] = R["pale"]
    reg[(names == "skull") & (z < -0.06) & (y < 0.02)] = R["pale"]
    for n in ("cheek_l", "cheek_r"):
        reg[(names == n) & (z < -0.12)] = R["pale"]
    for n in ("ear_l", "ear_r"):
        e = names == n
        reg[e & (y < 0.058) & (z > 0.15) & (z < 0.31) & (np.abs(np.abs(x) - 0.130 - 0.196 * (z - 0.10)) < 0.050 * (0.375 - z) / 0.225)] = R["earin"]
    return reg
