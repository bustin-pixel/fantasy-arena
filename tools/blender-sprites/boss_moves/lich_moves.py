"""The Lich's big moves, at the size the dungeon meets him (scale 1.5): extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P lich_moves.py -- [--dirs s,e] [--clips raise,strike] [--out folder]
    raise    0 both arms start up, 1-2 arms wide and high, the staff high, the robe stirring (in turn), 3 THE STAFF THRUST UP, head back
    strike   0 the staff lifted, 1-2 lifted high in both hands (in turn), 3 ITS FOOT SLAMMED ON THE FLOOR, he is bent over it, 4 holds
    crumble  0 staggers, 1 his knees go, 2 the robe falls in and the bones tumble, 3 A HEAP, the skull on top, 4 it lies, the eyes out
    rise     0 the heap stirs, the eyes light, 1 the bones draw together, 2 the skull lifts, 3 the robe fills, 4 up, bent, 5 nearly the still
  No light or smoke is in them: the game draws that. The crystal's own glow stays, and goes out while he lies in a heap.
  lich_points.json: where the crystal, the staff's foot and the skull's face are in each picture, in pixels from the ground point.
-> out_rare/"""
import json, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "lich", "lich.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.join(ME, opt("--out", "out_rare"))
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
cut('os.makedirs(VIEWS, exist_ok=True)', '')
# --- what only these clips show: the bare forearms the sleeves slide off, an open claw for the left hand, his backbone
cut('PN = {p["name"]: i for i, p in enumerate(PARTS)}', '''
_fore = tube([(0.02, 0.026, 0.026), (0.08, 0.021, 0.021), (0.26, 0.021, 0.021), (0.33, 0.034, 0.034), (0.36, 0.020, 0.020)], seg=8, sub=1)
part("fore_r", _fore, "hand", group="hand_r", caster=False, center=axis_center)
part("fore_l", _fore, "hand", group="hand_l", caster=False, center=axis_center)
_claw = [superellipsoid(0.086, 0.050, 0.080, 0.8, 0.8, U=12, V=8, c=(0.0, 0.0, -0.020))]
for _a, _l in ((-34, 0.115), (-11, 0.140), (12, 0.135), (35, 0.105)):
    _d = np.array([math.sin(math.radians(_a)), 0.0, -math.cos(math.radians(_a))])
    _o = np.array([_a / 34.0 * 0.034, 0.0, -0.045])
    _claw.append(sweep([_o, _o + _d * _l * 0.55 + (0, 0.010, 0), _o + _d * _l + (0, -0.030, 0)], lambda t: 0.0165 - 0.006 * t, seg=6, up=(0, 1, 0)))
_claw.append(sweep([(0.034, 0.0, 0.000), (0.085, -0.020, -0.022), (0.105, -0.050, -0.055)], lambda t: 0.0165 - 0.006 * t, seg=6, up=(0, 1, 0)))
part("claw_l", merge(*_claw), "hand", group="hand_l", caster=False)
part("spine", merge(*[superellipsoid(0.070, 0.070, 0.052, 0.8, 0.8, U=10, V=6, c=(0.0, 0.020, Z_WAIST - 0.03 + 0.060 * _k)) for _k in range(6)]),
     "rib", group="rib", caster=False, center=lambda p: (0.0, 0.020, p[2]))
PN = {p["name"]: i for i, p in enumerate(PARTS)}''')
# --- the pose: the staff where the clip says, sleeves that slide back, and the bones on their own
cut("0.50), 1.8), 1.0])", '0.50), C.get("cuff", 1.8)), 1.0])')
cut("    G[2] -= sink\n", '''    if "G2" in C:
        G, sink = np.array(C["G2"], dtype=float), sink * (1.0 - C["w"])
    G[2] -= sink
''')
cut('    lh = xform(B, C["lh"])\n', '''    lh = xform(B, C["lh"]) if "two" not in C else G - A * C["two"]
''')
cut("    W = np.zeros((NV_ALL, 3))\n    for p in PARTS:\n        n = p[\"name\"]\n", '''    M["fore_r"], M["fore_l"], M["claw_l"], M["spine"] = M["hand_r"], M["hand_l"], M["hand_l"] @ R4(rot("z", 38.0 if view_deg == 90 else 0.0)), B      # (side-on the spread hand is a stick: there he turns his wrist)
    BW = {}                      # bones on their own: from where they sit in him to where they lie
    for n_, (t_, lift_) in C.get("bones", {}).items():
        V0 = xform(ROOT @ M[n_], PARTS[PN[n_]]["V"])
        c0_, (c1_, R1_) = V0.mean(0), HEAP(n_, view_deg)
        L_ = np.linalg.norm((ROOT @ M[n_])[:3, 2])                 # a leg bone is stretched to fit: it keeps its length
        R0_ = (ROOT @ M[n_])[:3, :3] / np.array([1.0, 1.0, L_])
        q_ = Matrix(R0_.tolist()).to_quaternion().slerp(Matrix(R1_.tolist()).to_quaternion(), t_)
        R_ = np.array(q_.to_matrix()) * np.array([1.0, 1.0, L_])
        c_ = c0_ * (1 - t_) + np.array(c1_) * t_ + (0, 0, lift_)
        BW[n_] = T(c_ - R_ @ PARTS[PN[n_]]["V"].mean(0)) @ R4(R_)
    SHOW = C.get("show", ())
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if (n in ("fore_r", "fore_l", "claw_l", "spine") and n not in SHOW) or (n == "hand_l" and "claw_l" in SHOW):
            W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, np.array([0.0, 0.0, 0.3]))
            continue
        if n in BW:
            Vw = xform(BW[n], p["V"])
            Vw[:, 2] = np.maximum(Vw[:, 2], 0.004)
            over = (BOT_F - AY) / S_PX + Vw @ UPV
            Vw[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
            W[p["off"]:p["off"] + len(p["V"])] = Vw
            continue
''')
cut("            Vw = xform(HW, p[\"V\"])\n", '''            Vw = xform(HW if n == "skull" else HW @ T(CR_C) @ R4(rot("y", C.get("askew", 0.0)) @ rot("x", 0.4 * abs(C.get("askew", 0.0)))) @ T(-CR_C), p["V"])
''')
cut("            c1 = np.array([-side_ * 0.150, -0.150, 0.150 + C[\"skull_up\"]])\n", '''            c1 = np.array([-side_ * 0.150, -0.150, 0.150 + C["skull_up"]])
            if "top" in C:           # on top of the heap, looking at whoever looks at it
                c1 = np.array([C["top"][0] * -side_, C["top"][1], C["top"][2]])
                q1 = Matrix((rot("y", -side_ * C["top"][3]) @ rot("z", SKULL_YAW[view_deg]) @ rot("x", C["top"][4])).tolist()).to_quaternion()
''')
cut("strides=anim ==", 'staff_foot=xform(ROOT, G - A * STAFF_BELOW), strides=anim ==')
# --- the painting: in a heap a bone is a bone from every side, and the skull has its face wherever it turns
cut("    if v_ in SIDE_BACK:\n", '    if v_ in SIDE_BACK and not C.get("bones"):\n')
cut('    if P["view"] in (135, 180, 225):      # ... and what little', '    if P["view"] in (135, 180, 225) and not C.get("bones") and not C.get("legs"):      # ... and what little')
cut('    if view_side(P["view"]):      # in profile', '    if view_side(P["view"]) and not C.get("bones"):      # in profile')
cut('    if C["collapse"] < 0.5 and view in FACE_OF:\n        name, flip = FACE_OF[view]\n', '''    face_ = FACE_OF.get(view) if not C.get("bones") else face_seen(P)
    if face_:
        name, flip = face_
''')
cut('    elif C["collapse"] >= 0.5 and P["head_fwd"] @ VIEW > 0.05:', '    elif False:')
cut('    if C["collapse"] < 0.5 and view in JEWEL_VIEWS:', '    if (view in JEWEL_VIEWS if not C.get("bones") else face_seen(P) and face_seen(P)[0] != "side"):')
cut("def shade(B, P, state=None):", '''def face_seen(P):
    """The face's picture for a skull that is on its own: by where it looks."""
    f_ = P["head_fwd"]
    a_ = math.degrees(math.atan2(f_[0], -f_[1]))
    return None if abs(a_) > 112 else ("front" if abs(a_) < 20 else "three" if abs(a_) < 66 else "side", a_ < 0)


def shade(B, P, state=None):''')
src = src[:src.index("\ncells, refs = {}, {}\n")]
sys.argv = [sys.argv[0], "--", "--scale", "1.5", "--cell", opt("--cell", "152"), "--ss", opt("--ss", "4")]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels
_up = np.isin(TPART, (PN["arm_l"], PN["arm_r"])) & (TREG_B == RI["inside"])
TREG_B[_up] = RI["lining"]          # raised, a sleeve is looked into: the cloak's own lining, not a black hole
for _a, _b, _g in (("rib", "hand_l", 0.02), ("rib", "hand_r", 0.02), ("rib", "leg_l", 0.02), ("rib", "leg_r", 0.02), ("leg_l", "leg_r", 0.02), ("leg_l", "hand_l", 0.02),
                   ("leg_l", "hand_r", 0.02), ("leg_r", "hand_l", 0.02), ("leg_r", "hand_r", 0.02), ("head", "hand_l", 0.02), ("head", "rib", 0.03), ("head", "leg_l", 0.02), ("head", "leg_r", 0.02)):
    GAP[_gi(_a), _gi(_b)] = GAP[_gi(_b), _gi(_a)] = _g            # bone lying on bone gets its line
CR_C = np.array([0.0, HC[1], CR_Z])
SKULL_YAW = {0: 0.0, 45: 34.0, 90: 40.0, 135: 34.0, 180: 0.0, 225: -34.0, 270: -40.0, 315: -34.0}      # (+: to the picture's right)
V3 = lambda *a: np.array(a, dtype=float)


def lying(yaw, up=0.0, turn=0.0):
    """A bone (built along -Z) with its far end pointing yaw degrees round in the picture (0 right, 90 away), raised by up."""
    d = V3(math.cos(math.radians(yaw)) * math.cos(math.radians(up)), math.sin(math.radians(yaw)) * math.cos(math.radians(up)), math.sin(math.radians(up)))
    return aim((0, 0, -1), (0, -1, 0), d, (0, -0.4, 1.0)) @ rot("z", turn)


HEAP_ = {   # the middle of each bone, and how it lies: x runs away from the staff's head, y away from the eye
    "thigh_l": ((0.230, -0.175, 0.045), lying(-14)),
    "thigh_r": ((-0.090, -0.215, 0.045), lying(166)),
    "shin_l":  ((0.300, 0.050, 0.215), lying(30, 52)),
    "shin_r":  ((-0.190, -0.150, 0.110), lying(118, 18)),
    "hand_l":  ((0.375, -0.090, 0.050), lying(8)),
    "hand_r":  ((-0.330, 0.020, 0.190), lying(150, 48)),
    "ribs":    ((0.090, -0.200, 0.120), rot("z", 18.0) @ rot("x", -48.0)),
}


def HEAP(n, view):
    (x, y, z), R = HEAP_[n]
    side = 1.0 if (rot("z", view) @ G_REST)[0] < 0 else -1.0
    F = np.diag([side, 1.0, 1.0])
    j = math.sin(view * 0.7 + len(n)) * 7.0                          # no two views' heaps lie quite alike
    return V3(x * side, y, z), rot("z", j) @ F @ R @ F


UP = ("fore_r", "fore_l", "claw_l")
# Where his hands go is decided a little by the view, as in his ordinary clips (VIEW_TWEAK): the staff rises from where he holds it there,
# and neither arm goes across the face. ("up": of the still's own place, how much is kept, how far ahead, how high.)
LEFT_Y = {0: -0.200, 45: -0.200, 90: 0.100, 135: 0.0, 180: -0.100, 225: -0.100, 270: 0.200, 315: 0.060}
BEFORE = {0: (-0.270, -0.250), 45: (-0.370, -0.050), 90: (-0.240, -0.390), 135: (-0.390, -0.090), 180: (-0.310, -0.160), 225: (-0.300, -0.130), 270: (-0.080, -0.430),
          315: (-0.260, -0.260)}
# --- the dead are called: both arms wide and high; then the staff goes up and his head goes back
RAISE_ = [
    dict(b=(0, 0, 0), pitch=5, w=0.80, up=(0.95, -0.040, 0.960), A=(-0.06, 0.02, 1.0), lh=(0.430, 0.0, 0.930), cuff=1.55, show=UP, flare=0.03, m_lift=0.3,
         cape=(0.0, 0.010, 0.012, 0.6), flut=(0.012, 0.6), pulse=2, eyes=1),
    dict(b=(0, 0, 2), pitch=-3, w=1.0, up=(0.90, -0.040, 1.170), A=(-0.09, 0.02, 1.0), lh=(0.480, 0.0, 1.200), cuff=1.28, show=UP, flare=0.10, m_lift=0.7,
         cape=(0.020, 0.030, 0.020, 1.2), flut=(0.020, 1.2), pulse=2, eyes=1),
    dict(b=(0, 0, 2), pitch=-3, w=1.0, up=(0.90, -0.040, 1.184), A=(-0.10, 0.02, 1.0), lh=(0.485, 0.0, 1.215), cuff=1.28, show=UP, flare=0.12, m_lift=0.8,
         cape=(-0.010, 0.034, 0.022, 3.0), flut=(0.020, 3.0), pulse=2, eyes=1),
    dict(b=(0, 0.02, 4), pitch=-11, roll=3, h_free=True, h_pitch=-12, w=1.0, up=(0.74, -0.020, 1.370), A=(-0.02, -0.02, 1.0), lh=(0.560, 0.060, 1.020), cuff=1.28, show=UP,
         flare=0.20, m_lift=1.0, cape=(0.0, 0.055, 0.024, 4.4), flut=(0.020, 4.4), pulse=3, eyes=2, glow=0.8),
]
# --- the staff's foot goes into the floor
STRIKE_ = [
    dict(b=(0, 0, 1), pitch=-1, yaw=-6, w=0.55, z=0.900, A=(-0.02, 0.06, 1.0), lh=(0.080, -0.290, 0.700), cuff=1.6, show=("fore_r", "fore_l"), flare=0.02, m_lift=0.2,
         pulse=2, eyes=1, feet=((0.125, -0.185, 0.0, 12.0), (-0.115, -0.060, 0.0, -12.0))),
    dict(b=(0, 0.02, 3), pitch=-8, yaw=-14, w=1.0, z=1.160, A=(-0.05, 0.08, 1.0), two=0.270, cuff=1.30, show=("fore_r", "fore_l"), flare=0.07, m_lift=0.6,
         cape=(0.0, 0.020, 0.016, 1.0), flut=(0.012, 1.0), pulse=2, eyes=1, feet=((0.135, -0.190, 0.0, 12.0), (-0.125, -0.040, 0.0, -12.0))),
    dict(b=(0, 0.02, 3), pitch=-8, yaw=-14, w=1.0, z=1.174, A=(-0.06, 0.09, 1.0), two=0.270, cuff=1.30, show=("fore_r", "fore_l"), flare=0.08, m_lift=0.7,
         cape=(0.012, 0.024, 0.018, 2.6), flut=(0.012, 2.6), pulse=2, eyes=1, feet=((0.135, -0.190, 0.0, 12.0), (-0.125, -0.040, 0.0, -12.0))),
    dict(legs=True, b=(0, 0.03, -9), pitch=30, yaw=-4, h_free=True, h_pitch=-10, w=1.0, z=None, A=(0.00, -0.10, 1.0), two=0.200, cuff=1.6, show=("fore_r", "fore_l"), flare=0.18, m_lift=1.0,
         cape=(0.0, 0.080, 0.026, 3.6), flut=(0.024, 3.6), pulse=3, eyes=2, glow=0.8, feet=((0.150, -0.200, 0.0, 14.0), (-0.140, -0.020, 0.0, -14.0))),
    dict(legs=True, b=(0, 0.03, -8), pitch=26, yaw=-4, h_free=True, h_pitch=-8, w=1.0, z=None, A=(-0.01, -0.09, 1.0), two=0.200, cuff=1.6, show=("fore_r", "fore_l"), flare=0.08, m_lift=0.3,
         cape=(0.0, 0.040, 0.014, 4.6), flut=(0.012, 4.6), pulse=2, eyes=1, feet=((0.150, -0.200, 0.0, 14.0), (-0.140, -0.020, 0.0, -14.0))),
]
TOP = (0.030, -0.045, 0.335, 7.0, -8.0)       # the skull on the heap: x, y, z, how far it leans, how far it looks up
LEGS, HANDS = ("thigh_l", "thigh_r", "shin_l", "shin_r"), ("hand_l", "hand_r")
bones = lambda legs, hands, ribs, up=0.0: {**{n: (legs, up) for n in LEGS}, **{n: (hands, up) for n in HANDS}, "ribs": (ribs, up)}
HEAPED = dict(h_free=True, skull=1.0, collapse=1.0, fall=1.0, bones=bones(1, 1, 1), top=TOP, askew=-9.0, pulse=0, dead=True)
CRUMBLE_ = [
    dict(b=(0.020, 0.035, -1), pitch=-9, yaw=10, roll=7, h_free=True, h_pitch=6, h_roll=6, w=1.0, dG=(-0.05, 0.0, 0.0), A=(-0.20, 0.02, 1.0), lh=(0.270, -0.280, 0.700), flare=0.04, m_lift=0.4,
         cape=(0.02, 0.0, 0.012, 1.0), pulse=1, eyes=0, feet=((0.150, -0.120, 0.0, 14.0), (-0.090, 0.020, 0.0, -14.0))),
    dict(legs=True, b=(0.0, 0.010, -13), pitch=19, roll=-5, h_free=True, h_pitch=8, h_roll=-6, w=1.0, dG=(0.02, -0.06, -0.08), A=(-0.10, -0.22, 1.0), lh=(0.330, -0.260, 0.560), flare=0.10, m_lift=0.0,
         cape=(0.0, 0.020, 0.010, 2.0), pulse=1, eyes=0, collapse=0.10, feet=((0.130, -0.150, 0.0, 16.0), (-0.130, -0.060, 0.0, -16.0))),
    dict(b=(0.0, 0.0, -10), pitch=10, h_free=True, h_roll=-8, skull=0.55, collapse=0.62, fall=0.58, bones=bones(0.55, 0.50, 0.45, 0.02), top=TOP, askew=-14.0, show=("spine",), pulse=0, dead=True, eyes=0),
    dict(HEAPED, top=(0.030, -0.045, 0.350, 11.0, -10.0), collapse=0.97, askew=-13.0, bones=bones(1, 1, 1, 0.012), eyes=0),
    dict(HEAPED, eyes=-1),
]
RISE_ = [
    dict(HEAPED, top=(0.020, -0.045, 0.365, -3.0, -14.0), collapse=0.97, askew=-6.0, bones=bones(0.95, 0.90, 0.95, 0.018), eyes=1),
    dict(HEAPED, top=(0.010, -0.040, 0.480, 4.0, -8.0), collapse=0.93, askew=-4.0, fall=0.96, bones=bones(0.55, 0.62, 0.78, 0.015), eyes=1),
    dict(h_free=True, skull=0.42, b=(0, 0, -6), pitch=6, collapse=0.78, fall=0.70, bones=bones(0.08, 0.25, 0.10), top=TOP, askew=0.0, show=("spine",), pulse=1, eyes=1),
    dict(h_free=True, b=(0, 0, -7), pitch=12, h_pitch=4, collapse=0.26, fall=0.22, pulse=1, eyes=1, bones=bones(0.0, 0.0, 0.0), flare=0.08, m_lift=0.6, show=("spine",)),
    dict(legs=True, b=(0, 0.01, -8), pitch=26, h_free=True, h_pitch=0, w=1.0, dG=(0.03, -0.06, 0.0), A=(-0.02, -0.10, 1.0), lh=(0.320, -0.260, 0.500), flare=0.06, m_lift=0.3, cape=(0.0, 0.02, 0.012, 1.0), pulse=2, eyes=1),
    dict(b=(0, 0, -1), pitch=5, lh=(0.310, -0.225, 0.545), flare=0.02, pulse=1, eyes=0),
]
MAKE = {"raise": RAISE_, "strike": STRIKE_, "crumble": CRUMBLE_, "rise": RISE_}


def staff_rest(view):
    tw = VIEW_TWEAK[view]
    return G_REST * (tw["reach"], 1, 1) + (0, tw["gy"], 0)


def channels(anim, f, view_deg):
    if anim not in MAKE:
        return base_channels(anim, f, view_deg)
    C, S = base_pose(), dict(MAKE[anim][int(f)])
    x, y, z = S.pop("b", (0, 0, 0))
    S["b"] = (x, y, px_up(z))
    g0, w = staff_rest(view_deg), S.pop("w", 0.0)
    A = unitv(S.get("A", A_REST))
    if "up" in S:                   # straight up from where he holds it in this view
        k, ahead, z = S.pop("up")
        g1 = V3(g0[0] * k, g0[1] * k + ahead, z)
        S["lh"] = V3(*S["lh"]) + (0.0, LEFT_Y[view_deg], 0.0)
    elif "z" in S:                  # before him, in both hands: lifted, or (None) its foot on the floor
        z = S.pop("z")
        g1 = V3(*BEFORE[view_deg], z) if z else V3(*BEFORE[view_deg], 0.0) + A * STAFF_BELOW
    else:
        g1 = g0 + S.pop("dG", (0, 0, 0))
    S.update(A=A, w=0.0 if anim in ("crumble", "rise") else w, G2=lerp(g0, g1, w))
    C.update(S)
    return C


T1 = time.time()
points = {}
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    AY = 66.0                       # seated on its row exactly as in lich.py
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for _try in range(4):
        _c = cast(pose("idle", 0, deg)["W"])
        if np.nonzero((_c["cov"] >= A_CUT).any(1))[0].max() + 1 >= BOT_ROW:
            break
        AY += 0.25
    P0 = pose("idle", 0, deg)
    im0 = to_rgba(shade(cast(P0["W"]), P0)[0])
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in his ordinary pictures?
    if os.path.exists(was):
        a_ = load_rgba(was)
        o_ = (CELL - a_.shape[0]) // 2
        print(f"[lich] {dname} against the still:", int((a_ != im0[CELL - a_.shape[0]:, o_:o_ + a_.shape[0]]).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        imgs, state = [], None
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            img, state, _ = shade(cast(P["W"]), P, state if clip in ("raise", "strike") and i == 2 else None)      # only the two that take turns lean on each other
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            m_ = min(xs.min(), ys.min(), CELL - 1 - xs.max())
            points.setdefault("_margin", {})[f"{dname} {clip} {i}"] = int(m_)
            if m_ < 3 or ys.max() > BOT_ROW:
                print(f"[lich] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
            q = lambda p_: [int(round(float(v_))) for v_ in project(p_) - np.array([AX, BOT_ROW])]
            points.setdefault(clip, {}).setdefault(dname, []).append(dict(crystal=q(P["gem"]), foot=q(P["staff_foot"]), face=q(P["face"])))
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[lich] {dname} done ({time.time() - T1:.0f}s)", flush=True)
mg = points.pop("_margin")
w_ = min(mg, key=mg.get)
print(f"[lich] cell {CELL}, ground point ({int(AX)}, {BOT_ROW}); smallest margin {mg[w_]} ({w_})")
if len(WANT) == 8 and "--clips" not in A_:
    json.dump(points, open(os.path.join(OUT_, "lich_points.json"), "w"), separators=(",", ":"))
