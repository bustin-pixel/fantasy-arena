"""The Depths' GIANT RAT (unit id giant_rat): a dog-sized sewer rat -- hunched, mangy, a long bare tail, big round
ears, a pointed snout over two yellow incisors, small mean eyes. The dungeon's fodder: small, low and fast.
A table for ../beast.py. Units: the wolf's (1.0 is about the height of the WOLF's withers; the rat's back is 0.6).
Forward is -Y, its left is +X.
The look is the game's hand-drawn rat (src/assets/sprites.ts, drawGiantRat): the data's mangy brown-grey #6d5c4d,
its pink (#f4a8a8) on the ears, the feet and the tail, dirtied down for this roster; the mange is raw bald skin."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)

# ---- the ears: a round dish each, standing on the back of the skull, opening outwards and a little forwards.
# beast.py's "cone" is a sweep whose radius runs evenly from r0 to r1 over the path's POINTS, so a round outline is
# made by spacing the points like a circle: a dome above the middle and a shorter one below it.
_H = 1.18                                     # the head is written at scale 1 and enlarged here
_ER = 0.108 * _H                              # the dish's radius
_EC = (0.140 * _H, 0.065 * _H, 0.150 * _H)    # its middle, in the head's space (the left ear; the right is mirrored)
_EA = (0.20, 0.00, 0.98)                      # its long axis: up and a little out
_EN = {}                                      # each dish's facing, for paint()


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


_TX = 0.5 / (_H * 29.0)                       # half a pixel, in the head's own units


def _ear(side):
    sx = 1.0 if side == "l" else -1.0
    ax = (_EA[0] * sx, _EA[1], _EA[2])
    n = math.sqrt(sum(a * a for a in ax))
    ax = tuple(a / n for a in ax)
    c = (_EC[0] * sx, _EC[1], _EC[2])

    def dome(sign, r_end, steps):
        rs = [1.0 - (1.0 - r_end) * i / (steps - 1) for i in range(steps)]
        return [tuple(c[k] + sign * ax[k] * _ER * math.sqrt(max(1.0 - r * r, 0.0)) for k in range(3)) for r in rs]

    up = (-0.66, -0.75, 0.0) if side == "l" else (-0.66, 0.75, 0.0)          # the way the dish is WIDE; it is thin across this
    nn = (ax[1] * up[2] - ax[2] * up[1], ax[2] * up[0] - ax[0] * up[2], ax[0] * up[1] - ax[1] * up[0])      # axis x up
    if nn[1] > 0:
        nn = tuple(-v for v in nn)
    ln = math.sqrt(sum(v * v for v in nn))
    _EN[side] = tuple(v / ln for v in nn)                                # forwards and outwards
    return [dict(name=f"ear_{side}", on="E" + side.upper(), kind="cone", path=dome(1.0, 0.30, 6), r=(_ER, _ER * 0.30),
                 flat=0.24, up=up, reg="furdk", grp="ear", caster=False),
            dict(name=f"earb_{side}", on="E" + side.upper(), kind="cone", path=dome(-1.0, 0.55, 4), r=(_ER, _ER * 0.55),
                 flat=0.24, up=up, reg="furdk", grp="ear", caster=False)]


def _tuft(name, on, y, z0, z1, lean=0.05, r=0.050):
    """A tuft of staring fur on the spine: a flat blade, leaning back."""
    return dict(name=name, on=on, kind="cone", path=[(0.0, y, z0), (0.0, y + lean * 0.4, (z0 + z1) / 2), (0.0, y + lean, z1)],
                r=(r, 0.012), flat=0.55, up=(0, 1, 0), reg="furdk", grp="body", caster=False)


V = dict(
    id="giant_rat",
    s_px=29.0,
    centre_y=-0.05,
    current={},                      # the game has no pixel rat: it is drawn by hand (drawGiantRat)
    outline="1f1814",
    ramps=dict(  # shadow, base, light, highlight
        fur=("42372f", "6d5c4d", "857361", "a08c74"),
        furdk=("2c2420", "42372f", "5a4b3f", "6d5c4d"),          # the greasy spine, the backs of the ears, the lower legs
        furdp=("4f3433", "7a504d", "94645f", "94645f"),          # mange: raw bald skin
        pale=("6f4648", "a56f6c", "c98f89", "dfa9a1"),           # bare skin: the tail, the feet
        nose=("38211f", "38211f", "38211f", "38211f"),                 # (one flat tone: it is two pixels)
        claw=("a89e7f", "ded4b4", "ded4b4", "ded4b4"),
        mouth=("4a1d20", "4a1d20", "4a1d20", "4a1d20"),
        teeth=("e3d294", "e3d294", "e3d294", "e3d294"),          # yellowed incisors (one flat tone: a tooth is two pixels)
        earin=("b0727a", "b0727a", "b0727a", "b0727a"),          # inside the ears: a shade rawer than the tail
    ),
    eye=("c8382c", None),            # one small red eye a side
    eyes_by_still=True,              # which eyes a view shows is decided once, from its still (no eye comes or goes with a turn of the head)
    trail=("42372f", "ded4b4", "e3d294"),
    # the incisors and the nose are STAMPS (beast.py): a rigid group of pixels each, its shape decided once per view from the still.
    # (As ray-cast parts they were two or three pixels that changed shape with every sub-pixel move of the head.)
    # The two incisors stand exactly one pixel apart (2 * _TX * _H * s_px = 1), so from the front they are two columns, always.
    stamps=[
        dict(name="incisors", on="H", col="e3d294", hide=(135, 180, 225), tol=0.30,
             segs=[(_hv((_TX, -0.282, -0.150)), _hv((_TX, -0.279, -0.116))), (_hv((-_TX, -0.282, -0.150)), _hv((-_TX, -0.279, -0.116)))]),
        dict(name="nose", on="H", col="38211f", hide=(135, 180, 225),
             segs=[(_hv((_TX, -0.312, -0.028)), _hv((-_TX, -0.312, -0.028)))]),
    ],
    tones=dict(fur=(0.10, 0.60, 0.90), furdk=(0.06, 0.62, 9.0), furdp=(0.04, 0.60, 9.0), pale=(0.0, 0.50, 0.88)), far_drop=1,
    # ---- the spine: fat round haunches, the back arched over them and falling to narrow shoulders and a low head
    hip=(0.20, 0.36), sho=(-0.20, 0.25), zc=0.33, lie_z=0.20,
    trunk=[(-0.50, 0.05, 0.05, -0.06), (-0.40, 0.135, 0.125, -0.03), (-0.18, 0.205, 0.190, 0.0), (0.12, 0.235, 0.230, 0.04),
           (0.45, 0.220, 0.225, 0.085), (0.80, 0.180, 0.185, 0.05), (1.05, 0.15, 0.15, 0.0), (1.28, 0.07, 0.08, -0.01)],
    trunk_n=2.0,
    lumps=[
        # staring fur along the spine: three ragged tufts of different sizes (two ride the hips, one the shoulders)
        _tuft("tuft0", "P", -0.030, 0.215, 0.375, lean=0.07, r=0.066),
        _tuft("tuft1", "P", -0.165, 0.200, 0.330, lean=0.06, r=0.054),
        _tuft("tuft2", "C", 0.095, 0.205, 0.335, lean=0.06, r=0.060),
        # the head (origin: the middle of the skull): a wedge, a long pointed snout, a dark nose, the incisors under it
        _h(dict(name="skull", on="H", size=(0.27, 0.30, 0.25), at=(0.0, 0.0, 0.0), reg="fur", grp="head")),
        _h(dict(name="snout", on="H", kind="cone", path=[(0.0, -0.07, -0.015), (0.0, -0.19, -0.032), (0.0, -0.300, -0.045)], r=(0.116, 0.054),
                reg="fur", grp="head", caster=False)),
        _h(dict(name="cheek", on="H", sym=True, size=(0.11, 0.17, 0.15), at=(0.085, -0.02, -0.05), reg="fur", grp="head", caster=False)),
        _h(dict(name="jaw", on="J", size=(0.10, 0.19, 0.055), at=(0.0, -0.15, -0.095), reg="furdk", grp="jaw", caster=False)),
        _h(dict(name="gullet", on="J", size=(0.07, 0.14, 0.02), at=(0.0, -0.16, -0.07), reg="mouth", grp="jaw", caster=False)),
    ] + _ear("l") + _ear("r"),
    head_at=(0.0, -0.235, 0.095), head_pitch=5.0, head_scale=1.0, jaw_rest=0.0,
    jaw_at=_hv((0.0, -0.03, -0.08)), ear_at=_hv((0.130, 0.075, 0.10)),
    # the eyes: 5 px apart seen from the front (2 * 0.0731 * 1.18 * 29 = 5.0: half-way between two pixel columns each, so the pair never
    # changes its spacing when the head shifts); they face out and forwards and are not seen from behind
    eyes=(_hv((0.0731, -0.110, 0.050)), (0.70, -0.70, 0.05)),
    neck=dict(at=(0.0, -0.05, 0.0), d0=(0.0, -1.0, 0.05), to=_hv((0.0, 0.08, -0.01)), d1=(0.0, -1.0, -0.10),
              secs=[(-0.5, 0.15, 0.155, 0.0), (0.0, 0.15, 0.155, 0.0), (0.5, 0.14, 0.14, 0.0), (1.0, 0.125, 0.12, 0.0), (1.4, 0.07, 0.07, 0.0)]),
    # the tail: bare, thick at the root, carried off the ground like a whip: it sags off the rump, runs back and
    # rises, the end curling up (and it snakes a little from side to side). Held up, it never lies nearer the camera
    # than the hind feet do, so the feet are what stand on the ground row in every view.
    tail=dict(at=(0.0, 0.17, -0.04), d0=(0.0, 0.92, -0.38), vec=(0.0, 0.38, -0.09), d1=(0.0, 0.76, 0.65),
              secs=[(-0.15, 0.055, 0.055, 0.0, 0.0), (0.0, 0.055, 0.055, 0.0, 0.0), (0.35, 0.048, 0.048, 0.0, 0.030), (0.75, 0.042, 0.042, 0.0, 0.055),
                    (1.05, 0.038, 0.038, 0.0, 0.030), (1.35, 0.034, 0.034, 0.010, -0.025), (1.65, 0.031, 0.031, 0.035, -0.060),
                    (1.90, 0.028, 0.028, 0.080, -0.050), (2.02, 0.012, 0.012, 0.105, -0.040)]),
    # ---- the legs: short and bent, he is always crouched; a heavy thigh, long bare hind feet flat on the ground
    fore=dict(joint=(0.125, 0.0, -0.05), ua=0.13, fa=0.13, wrist=(0.0, 0.015, 0.045), pole=(0.06, 1.0, 0.0),
              ua_sec=[(0.04, 0.070, 0.090), (0.0, 0.080, 0.100), (-0.07, 0.065, 0.075), (-0.13, 0.050, 0.052)],
              fa_sec=[(0.015, 0.050, 0.052), (-0.07, 0.044, 0.046), (-0.13, 0.040, 0.042)],
              paw=dict(size=(0.10, 0.14, 0.055), at=(0.0, -0.030, 0.028)), claws=[], lower="fur", upper="fur", paw_reg="pale"),
    hind=dict(joint=(0.15, 0.03, -0.08), ua=0.17, fa=0.15, wrist=(0.0, 0.10, 0.09), pole=(0.05, -1.0, 0.30),
              ua_sec=[(0.06, 0.100, 0.140), (0.0, 0.125, 0.175), (-0.09, 0.100, 0.125), (-0.17, 0.060, 0.066)],
              fa_sec=[(0.02, 0.060, 0.066), (-0.08, 0.050, 0.052), (-0.15, 0.042, 0.044)],
              paw=dict(size=(0.10, 0.20, 0.050), at=(0.0, -0.050, 0.025)), mt=(0.040, 0.042), claws=[],
              lower="fur", upper="fur", paw_reg="pale"),
    paws=dict(fl=(0.140, -0.275, 8.0), fr=(-0.140, -0.240, -8.0), hl=(0.170, 0.200, 12.0), hr=(-0.170, 0.240, -12.0)),
    gaps=dict(leg_body=0.045, head_body=0.045),
    # ---- the clips
    # idle: he sniffs the air -- the nose goes up twice (once a little to each side), an ear flicks with each, the tail's
    # end twitches; quick breath in the flank
    idle=[dict(breath=b, head=(0.0, 0.0, hz), h=(hy, hp, 0.0), jaw=j, ears=(el, er), tail=(ts, tl))
          for f, (b, hy, hp, hz, j, el, er, ts, tl) in enumerate([
              (0.0, 0, 0, 0.0, 0, 0, 0, 0, 0), (0.6, 2, -5, 0.008, 0, 0, 0, 3, 0), (1.0, 5, -11, 0.016, 3, 0, 22, 6, 2),
              (0.5, 2, -6, 0.010, 0, 0, 8, 4, 0), (1.0, -4, -12, 0.018, 3, 18, 0, -2, 0), (0.5, -2, -5, 0.008, 0, 6, 0, -7, 5),
              (0.9, 0, -1, 0.0, 0, 0, 0, -3, 1), (0.3, 0, 0, 0.0, 0, 0, 0, 0, 0)])],
    # walk: a fast low scurry -- short quick steps in diagonal pairs, the feet barely leaving the ground, the spine
    # wriggling, the head low and stretched out, the ears laid back, the tail trailing and whipping behind the hips
    gait=dict(duty=0.50, stride=0.27, lift=0.07, flex=32.0, phase=dict(fl=0.0, hr=0.05, fr=0.5, hl=0.55), hind_fwd=0.0),
    walk=[dict(bz=bz, bzu=-0.012, c=(3.5 * _C((f - 1) / 8), 0.0, 0.0), p=(-4.0 * _C((f - 1) / 8), 0.0, 0.0),
               head=(0.0, -0.040, -0.030), h=(-2.0 * _C((f - 1) / 8), 4.0, 0.0), tail=(9.0 * _C((f - 3) / 8), -6.0 + tl), ears=(26.0, 26.0))
          for f, (bz, tl) in enumerate([(0, 0), (-1, 2), (0, 3), (0, 1), (0, 0), (-1, 2), (0, 3), (0, 1)])],
    # attack: a quick snapping bite, sprung off the hind legs. He sits back on his haunches, head pulled in (1, 2), then
    # springs: the forequarters come up off the ground and he snaps forward and UP, jaws wide (3: the bite). The jaws
    # shut and he hangs on (4), drops (5), the forepaws land on their own marks and he settles (6). The hind feet never
    # move and the hips stay where they are. (The bite goes up, not along the floor: facing the camera his nose is
    # already the lowest thing in the picture and has nowhere lower to go.)
    attack=[
        None,
        dict(by=0.030, p=(0, -3, 0), p_z=-1, head=(0.0, 0.030, 0.0), h=(0, 2, 0), jaw=3, ears=(30, 30), tail=(0.0, 8.0)),
        dict(by=0.050, rise=-2, p=(0, -6, 0), p_z=-1, head=(0.0, 0.050, -0.005), h=(0, 2, 0), jaw=12, ears=(48, 48), tail=(0.0, 14.0)),
        dict(by=-0.020, rise=17, c_y=-0.030, head=(0.0, -0.100, 0.020), h=(0, 7, 0), jaw=42, ears=(50, 50), tail=(0.0, -8.0),
             paws=dict(fl=(0.0, -0.030, 0.100, 30.0), fr=(0.0, -0.030, 0.090, 30.0))),
        dict(by=-0.018, rise=15, c=(2, 0, 2), c_y=-0.028, head=(0.004, -0.090, 0.010), h=(3, 11, 5), jaw=0, ears=(50, 50), tail=(6.0, -4.0),
             paws=dict(fl=(0.0, -0.025, 0.085, 30.0), fr=(0.0, -0.025, 0.075, 30.0))),
        dict(by=-0.008, rise=6, c=(-1, 0, -1), c_y=-0.010, head=(-0.003, -0.045, 0.005), h=(-2, 4, -3), jaw=6, ears=(32, 32), tail=(-4.0, 6.0),
             paws=dict(fl=(0.0, -0.008, 0.030, 14.0), fr=(0.0, -0.008, 0.026, 14.0))),
        dict(by=0.0, head=(0.0, -0.012, 0.004), h=(0, 0, 0), jaw=2, ears=(10, 10), tail=(0.0, 3.0)),
        None,
    ],
    trail_bulge=(0.0, 0.0, 0.0),
    # death: struck, he jolts and squeals, the short legs give, he rolls on to his side and lies still
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -5, 0), h=(0, -14, 0), jaw=30, ears=(40, 40), tail=(0.0, 24.0)),
        dict(bzu=-0.04, c=(0, 1, -3), p=(0, 0, 3), head=(0.0, 0.0, 0.035), h=(4, -6, 3), jaw=18, ears=(50, 50), tail=(0.0, 10.0), fall=0.10, free=0.15),
        dict(bzu=-0.08, c=(0, 2, 0), h=(0, 8, 0), jaw=12, ears=(50, 50), tail=(0.0, -4.0), fall=0.36, free=0.5),
        dict(bzu=-0.10, h=(0, 9, 0), jaw=10, ears=(50, 50), tail=(0.0, -10.0), fall=0.72, free=0.9, blink=1),
        dict(bzu=-0.10, h=(0, 10, 0), jaw=9, ears=(50, 50), tail=(0.0, -12.0), fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.10, h=(0, 10, 0), jaw=9, ears=(50, 50), tail=(0.0, -12.0), fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.10, h=(0, 10, 0), jaw=9, ears=(50, 50), tail=(0.0, -12.0), fall=1.0, free=1.0, blink=1),
    ],
    limp=dict(down_f=(0.02, -0.10, -0.20, 40), down_h=(0.02, 0.0, -0.26, 35), up_f=(0.15, -0.12, -0.16, 45), up_h=(0.16, -0.04, -0.22, 40)),
    dead_head=(0.03, -0.02, -0.03),
    turn={0: 38.0, 180: -38.0},
)


def _patch(np, x, y, z, cx, cy, cz, rx, ry, rz):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2 < 1.0


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk, neck and tail: x across, y along (0..1), z up from the middle)."""
    fur = reg == R["fur"]
    tr = names == "trunk"
    nk = names == "neck"
    reg[tr & fur & (z > 0.17) & (np.abs(x) < 0.075)] = R["furdk"]                        # the greasy spine
    reg[tr & fur & (z < -0.105)] = R["furdk"]                                           # the belly, filthy
    reg[nk & fur & (z < -0.075)] = R["furdk"]                                           # the throat
    reg[nk & fur & (z > 0.11) & (np.abs(x) < 0.06)] = R["furdk"]
    # mange: bald, raw patches -- one on each flank (a different place each side) and one on the rump
    reg[tr & _patch(np, x, y, z, -0.22, 0.40, 0.06, 0.10, 0.22, 0.085)] = R["furdp"]     # his right flank
    reg[tr & _patch(np, x, y, z, 0.20, 0.72, 0.07, 0.10, 0.17, 0.075)] = R["furdp"]      # his left shoulder
    reg[tr & _patch(np, x, y, z, 0.13, -0.02, 0.19, 0.075, 0.16, 0.08)] = R["furdp"]     # the rump, left of the spine
    reg[names == "tail"] = R["pale"]
    # the ears: bare pink inside the dish (the side that faces forwards and outwards)
    for n, sd, sx in (("ear_l", "l", 1.0), ("ear_r", "r", -1.0), ("earb_l", "l", 1.0), ("earb_r", "r", -1.0)):
        e = names == n
        nx, ny, nz = _EN[sd]
        dx, dy, dz = x - _EC[0] * sx, y - _EC[1], z - _EC[2]
        front = dx * nx + dy * ny + dz * nz
        rad2 = dx * dx + dy * dy + dz * dz - front * front
        reg[e & (front > 0.004) & (rad2 < (0.76 * _ER) ** 2)] = R["earin"]
    return reg
