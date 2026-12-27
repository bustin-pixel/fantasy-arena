"""The Silencer's big moves, at the size the dungeon meets him (--big 1.5): extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P silencer_moves.py -- [--dirs s,e] [--clips thread,stab] [--cell 168] [--out folder] [--part name]
    thread   0 draws a red thread off his right glove, 1-2 holds it taut before the mask (in turn), 3 low, about to go
    stab     0 the right blade drawn back high, 1 STABS, arm and blade in one line, 2 holds it there, 3 nearly the still
    smoke    0 a black pellet in his left hand, 1 the arm up, 2 THROWN AT THE FLOOR, 3 the cloak over his face
    doubles  0 draws the cloak round him, 1-2 wrapped up, shivering (in turn), 3 THE CLOAK FLUNG WIDE
    hush     0 a finger to the mask, 1 the other arm back, a small black knife in it, 2 THROWN, 3 the arm all the way through
  A hand that is needed for something else has put its blade in the red cord. No smoke, spark, trail or flying thing is in them: the game draws
  that. The thread between his hands is his own; the one to whoever is next is the game's.
  silencer_points.json: clip -> view -> frame -> hand_r, hand_l, tip (the point of the right blade; in thread the hand that
  draws the thread, his left, in hush the one that throws, his right), in pixels from the ground point.
-> out_rare/"""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "den_silencer", "silencer.py")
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
cut('"foot_l", "foot_r", "blade_r", "blade_l"]', '"foot_l", "foot_r", "blade_r", "blade_l", "thread", "knife"]')
# --- what only these clips show: a thread and its coil on the glove, a pellet, a small knife, a raised finger, an open hand
cut("rig.freeze()\n", '''_rod = utube([(0.0, 0.52, 0.52), (1.0, 0.52, 0.52)], seg=8, sub=1)
_rod = ([(x, y, z / U) for x, y, z in _rod[0]], _rod[1])              # one unit long: it is stretched from place to place
rig.part("thr_a", _rod, "redge", group="thread", caster=False, center=axis_center)
rig.part("thr_b", _rod, "redge", group="thread", caster=False, center=axis_center)
rig.part("coil", merge(*[utube([(z, 1.2, 1.2), (z + 0.1, 1.95, 1.95), (z + 0.75, 1.95, 1.95), (z + 0.85, 1.2, 1.2)], seg=12, sub=1) for z in (6.1, 7.6)]), "redge", group="thread", caster=False, center=axis_center)
rig.part("pellet", ball(3.9, 3.9, 3.9, nu=12, nv=8), "mask", group="knife", caster=False)
_kb = lambda x0, x1, tip: ([(x * U, y * U, z * U) for z, a, b in ((1.6, x0, x1), (8.6, x0, x1), (13.4, tip, tip + 0.1)) for x, y in ((a, -0.4), (b, -0.4), (b, 0.4), (a, 0.4))],
                           [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(2) for k in range(4)] + [(3, 2, 1, 0), (8, 9, 10, 11)])
rig.part("kn_blade", _kb(-1.35, 0.75, -0.1), "fold", group="knife", smooth=False, caster=False)
rig.part("kn_edge", _kb(0.75, 1.45, 0.0), "kedge", group="knife", smooth=False, caster=False)
rig.part("kn_hilt", merge(ball(4.4, 1.8, 1.0, (0, 0, 1.5), nu=8, nv=6), ball(1.9, 1.9, 1.7, (0, 0, -4.3), nu=8, nv=6)), "redge", group="knife", caster=False)
rig.part("kn_grip", utube([(-3.8, 0.75, 0.75), (1.4, 0.75, 0.75)], seg=8, sub=1), "wrap", group="knife", caster=False, center=axis_center)
rig.part("finger", merge(utube([(0.6, 0.8, 0.8), (1.2, 0.95, 0.95), (5.6, 0.85, 0.85), (6.4, 0.45, 0.45)], seg=8, sub=1)), "glove", group="hand_l", caster=False, center=axis_center)
for _s in "rl":
    _g = [ball(3.4, 2.0, 3.0, (0, 0, 0.8), 0.8, 0.8, 12, 8)]
    for _a, _l in ((-34, 3.4), (-11, 4.4), (12, 4.3), (35, 3.4)):
        _d = np.array([math.sin(math.radians(_a)), 0.0, math.cos(math.radians(_a))])
        _o = np.array([_a / 34.0 * 1.2, 0.0, 1.6])
        _g.append(sweep([_o * U, (_o + _d * _l * 0.55) * U, (_o + _d * _l + (0, -0.5, 0)) * U], lambda t: (0.68 - 0.16 * t) * U, seg=6, up=(0, 1, 0)))
    rig.part(f"open_{_s}", merge(*_g), "glove", group=f"hand_{_s}", caster=False)
EXTRA = ("thr_a", "thr_b", "coil", "pellet", "kn_blade", "kn_edge", "kn_hilt", "kn_grip", "finger", "open_r", "open_l")
rig.freeze()
''')
cut('rig.set_gap("blade_l", "blade_r", 0.004)\n', '''rig.set_gap("blade_l", "blade_r", 0.004)
for _g in ("thread", "knife"):
    rig.set_gap(["cloak", "mantle", "hood"] + INNER + ARMS + LEGS + ["blade_r", "blade_l"], _g, 0.010)
    rig.set_gap(_g, ARMS, 9.0)
rig.set_gap(["hand_r", "hand_l", "fore_r", "fore_l"], "thread", 9.0)
''')
cut('GROUPS = ["", "cloak"', '''RAMPS["kedge"] = (RAMPS["cloak"][4],) * 5
REGIONS.append(("kedge", "kedge", 1.2, 0, 9, 9, 0, False))
GROUPS = ["", "cloak"''')
# --- thrown open, the inside of the cloak is cloth too, not a black hole
cut('    cl = (pidx == PN["cloak"]) & ~backf\n', '''    cl = (pidx == PN["cloak"]) & (~backf | INSIDE)
    if INSIDE:
        reg[(pidx == PN["cloak"]) & backf] = RI["suit"]
''')
cut("def decals(", "INSIDE = False\n\n\ndef decals(")
# --- the pose: a blade in the cord, the extra things in their hands, the cloak on an arm
cut('''        fr = C["free"][k]
        if fr:
''', '''        fr = C["free"][k]
        if C.get("belt", (0, 0))[k]:
            sg = 1.0 if s_ == "l" else -1.0
            C["on"] = tuple(0.0 if j_ == k else v_ for j_, v_ in enumerate(C["on"]))      # put away, its edge goes dark, as before he drew it
            KM[s_] = SK["BP"] @ T(pt(sg * 4.4, -5.6, 28.4)) @ R4(aim((0, 0, 1), (1, 0, 0), (sg * 0.20, 0.0, -0.98), (sg, 0.0, 0.2)))
        elif fr:
''')
cut('''    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in HEAD:
''', '''    XM = extras(C, SK)
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in EXTRA or (n[:5] == "hand_" and "open_" + n[-1] in C.get("with", ())):
            W[p["sl"]] = xform(ROOT, xform(XM[n], V) if n in XM else np.repeat(xform(BT, pt(0, 0, 30.0))[None], len(V), 0))
            continue
        if n in HEAD:
''')
cut('        P[:, 2] = np.maximum(P[:, 2], 0.2 * U)\n', '''        P[:, 2] = np.maximum(P[:, 2], 0.2 * U if not C.get("rag") else (0.2 + 0.75 * hem_r(CU) * CV ** 3) * U)      # (the hem stays torn where he sinks low)
''')
cut('    if C["heap"]:              # the cloth over', '''    for d_ in C.get("drape", ()):
        P = draped(P, SK, *d_)
    if C["heap"]:              # the cloth over''')
cut("shard=xform(ROOT, pt(SHARD_AT", 'hands={s_: xform(ROOT, SK["limbs"][s_][2]) + move for s_ in "rl"}, shard=xform(ROOT, pt(SHARD_AT')
# --- the painting: the thread is lit like the edges of the blades
cut('thin=("blade_r", "blade_l", "cord"))', 'thin=("blade_r", "blade_l", "cord", "thread", "knife"))')
cut("    # ---- the stitches on its back\n", '''    m = solid & (g == rig.gi("thread"))
    img[m] = C_THR
    redm |= m
    # ---- the stitches on its back
''')
cut('den.run()', '')
at_ = src.index("den = Den(")
src, last = src[:at_], src[at_:]
sys.argv = [sys.argv[0], "--", "--big", "1.5", "--cell", opt("--cell", "168"), "--ss", opt("--ss", "4"), "--out", OUT_]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels
V3 = lambda *a: np.array(a, dtype=float)
m_ = lambda v: (-v[0], v[1], v[2])


def extras(C, SK):
    """Where the extra things are, in the figure's own space."""
    out, on = {}, C.get("with", ())
    (Sr, Er, Hr), (Sl, El, Hl) = SK["limbs"]["r"], SK["limbs"]["l"]
    if "thread" in on:                     # from the right glove to the left hand, by way of a middle that may hang or swing
        a, b = Hr + V3(0, -1.6, 0.6) * U, Hl + V3(0, -1.4, 0.4) * U
        mid = 0.5 * (a + b) + V3(*C.get("sag", (0, 0, 0))) * U
        for n, p, q in (("thr_a", a, mid), ("thr_b", mid, b)):
            L = float(np.linalg.norm(q - p))
            out[n] = T(p) @ R4(aim((0, 0, 1), (0, -1, 0), q - p, (0.1, -1, 0.3))) @ np.diag([1.0, 1.0, L, 1.0])
    if "coil" in on:
        out["coil"] = T(Er) @ R4(aim((0, 0, 1), (0, -1, 0), Hr - Er, (0, 0, -1)))
    if "pellet" in on:
        out["pellet"] = T(Hl + V3(*C.get("pel_at", (0, -0.8, 3.0))) * U)
    if "knife" in on:
        M = T(Hr) @ R4(aim((0, 0, 1), (1, 0, 0), C["axk"], C["sdk"]))
        out.update(kn_blade=M, kn_edge=M, kn_hilt=M, kn_grip=M)
    if "finger" in on:
        out["finger"] = T(Hl + V3(-0.3, -0.6, 0.6) * U) @ R4(aim((0, 0, 1), (0, -1, 0), C.get("point", (-0.06, 0.05, 1.0)), (0, -1, 0)))
    for s_, E_, H_ in (("r", Er, Hr), ("l", El, Hl)):
        if "open_" + s_ in on:
            out["open_" + s_] = T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, C.get("palm_" + s_, (0, -0.3, -1.0))))
    return out


def draped(P, SK, s_, wide=0.26, off=(0, 0, 0), hem=4.0, belly=(0, 0, 0), top=1.6, kick=(0, 0, 0), torn=0.0):
    """One front edge of the cloak goes with that arm: held in the fist, it hangs from shoulder, elbow and hand. off: which side of the arm it hangs,
    hem: rows from the ground at the edge, belly: how it is blown out halfway down, top: how far it stands over the arm, kick: where the hem swings,
    torn: rows between its tatters and its gaps."""
    u = CU if s_ == "l" else 1.0 - CU
    s = np.clip(1.0 - u / wide, 0, 1)
    S_, E_, H_ = SK["limbs"][s_]
    t = np.clip(s * 1.06, 0, 1)[:, None]
    q = np.where(t < 0.5, S_ + (E_ - S_) * (t * 2), E_ + (H_ - E_) * (t * 2 - 1))
    q = q + V3(*off) * U * np.sin(0.5 * math.pi * np.clip(s * 1.8, 0, 1))[:, None] + V3(0, 0, top) * U * (1.0 - 0.6 * s)[:, None]
    low = (hem * s + hem_r(CU) + torn * np.abs((s * 3.6 + 0.35) % 1.0 * 2 - 1) * np.clip(s * 4, 0, 1)) * U / C30
    Q = q.copy()
    Q[:, 2] = q[:, 2] + (low - q[:, 2]) * CV
    bl = np.sin(math.pi * CV ** 0.8) + 0.25 * CV * np.sin(9.0 * s + 1.0)
    Q += V3(*belly) * U * (bl * s)[:, None] + V3(*kick) * U * (CV * np.clip(s * 2.0, 0, 1))[:, None]
    Q[:, 2] = np.maximum(Q[:, 2], 0.2 * U)
    w = ease_np(s / 0.45)[:, None]
    return P * (1 - w) + Q * w


# ---------------------------------------------------------------------------------------------- the poses --
# In the model's own sprite pixels: x to HIS left, -y ahead, the last number rows of height. b = the hips moved, tor / h = yaw (+ the right shoulder
# ahead), lean, tilt. "w": the hand in the figure's own ground, however the chest has turned. flat: how far the blade's flat is turned to the camera.
W_ = lambda *p: ("w", tuple(p))
WIDE = ((4.6, 7.0, 0.0, 16.0, 24.0), (-4.0, -7.0, 0.0, -6.0, 0.0))            # the right foot ahead, up on the ball of the left
TRAIL = dict(lh=W_(11.6, 9.0, 27.0), axl=(0.42, 0.62, -0.66), sdl=(0.8, 0.0, 0.5))
UP_EL = dict(er=(-0.9, 0.3, -0.5), el=(0.9, 0.3, -0.5))
TAUT = dict(UP_EL, belt=(0, 1), b=(0.0, 0.6, 0.0), tor=(6.0, -2.0, 0.0), h=(0.0, 5.0, 0.0), rh=W_(-10.4, -7.0, 42.4), lh=W_(10.6, -12.0, 42.4), axr=(-0.46, 0.10, 0.88), flat=(0.7, 0.0),
            **{"with": ("thread", "coil")}, eyes=2, gap=(0.62, 0.92))
THREAD_ = [
    dict(UP_EL, belt=(0, 1), b=(0.0, 0.2, -0.4), tor=(4.0, 3.0, 0.0), h=(0.0, 11.0, 0.0), rh=W_(-6.4, -9.6, 29.6), lh=W_(2.6, -13.0, 33.6), axr=(-0.86, -0.36, 0.36), flat=(0.7, 0.0), **{"with": ("thread", "coil")}, sag=(0, 0, -0.6),
         sway=(0.0, 0.4), flut=(0.016, 0.6)),
    dict(TAUT, sag=(0, 0, 0.0), sway=(0.5, 0.8), flut=(0.022, 1.2)),
    dict(TAUT, sag=(0, 0, -0.9), sway=(-0.5, 0.8), flut=(0.022, 2.6), h=(0.0, 6.5, 0.0), lh=W_(10.9, -12.2, 42.0)),
    dict(belt=(0, 1), b=(0.0, -0.6, -6.0), pel=(-4.0, 10.0, 0.0), tor=(-20.0, 20.0, 0.0), h=(0.0, 4.0, 0.0), feet=WIDE, rh="cock", lh=W_(3.0, -21.0, 29.0), **{"with": ("thread", "coil")}, eyes=2, gap=(0.62, 0.92),
         sway=(0.0, 2.4), flut=(0.03, 3.0), lift=0.8, wind=0.3),
]
STRUCK = dict(TRAIL, b=(0.0, -1.6, -5.6), pel=(8.0, 10.0, 0.0), tor=(26.0, 16.0, 0.0), h=(0.0, 4.0, 0.0), feet=WIDE, rh="land", er=(-0.8, 0.0, -0.6), eyes=2, gap=(0.64, 0.95))
STAB_ = [
    dict(TRAIL, b=(0.0, 1.0, -1.6), pel=(-6.0, 0.0, 0.0), tor=(-26.0, -4.0, 0.0), h=(0.0, 4.0, 0.0), feet=((4.0, -4.6, 0.0, 12.0, 0.0), (-4.0, 5.0, 0.0, -20.0, 0.0)), rh=W_(-9.0, 5.6, 48.6), er=(-0.9, 0.5, -0.1), axr=(0.10, -0.95, -0.26), flat=(0.9, 0.3),
         eyes=2, gap=(0.60, 0.90), sway=(0.0, 0.8), flut=(0.026, 1.0)),
    dict(STRUCK, flare=0.16, sway=(0.0, 5.4), lift=2.6, wind=0.5, flut=(0.04, 2.0)),
    dict(STRUCK, b=(0.0, -1.2, -4.8), flare=0.08, sway=(0.0, 2.6), lift=1.0, wind=0.3, flut=(0.03, 3.4)),
    None,                                  # (the last but one picture of his ordinary thrust)
]
SMOKE_ = [
    dict(UP_EL, belt=(0, 1), b=(0.0, 0.0, -0.6), tor=(-4.0, 4.0, 0.0), h=(2.0, 10.0, 0.0), lh=W_(6.4, -13.0, 33.0), **{"with": ("pellet", "open_l")}, palm_l=(0.0, 0.0, 1.0), pel_at=(0, -0.8, 2.6), sway=(0.0, 0.3), flut=(0.016, 0.6)),
    dict(belt=(0, 1), b=(0.0, 1.0, 0.4), tor=(18.0, -9.0, 0.0), h=(-6.0, -2.0, 0.0), el=(0.9, 0.4, 0.1), lh=W_(11.6, 1.0, 50.6), **{"with": ("pellet",)}, pel_at=(0.2, -0.6, 3.2), eyes=2, sway=(0.0, 1.0), flut=(0.03, 1.4), lift=0.4),
    dict(belt=(0, 1), b=(0.0, -0.8, -6.0), pel=(-6.0, 12.0, 0.0), tor=(-24.0, 26.0, 0.0), h=(0.0, 6.0, 0.0), feet=((4.0, -6.0, 0.0, 10.0, 0.0), (-4.4, 6.0, 0.0, -16.0, 20.0)), el=(0.8, 0.0, 0.5), lh=W_(7.0, -18.6, 15.0), **{"with": ("open_l",)}, palm_l=(0.0, 0.4, -1.0),
         rh=W_(-13.0, 6.0, 29.0), axr=(-0.42, 0.60, -0.62), flat=(0.4, 0.0), eyes=2, flare=0.14, sway=(0.0, 4.0), lift=2.0, wind=0.5, flut=(0.04, 2.6)),
    dict(belt=(0, 1), b=(0.0, 0.0, -2.8), tor=(-10.0, 6.0, 0.0), h=(4.0, 6.0, 0.0), el=(1.0, -0.6, 0.2), lh=W_(-8.2, -8.8, 38.6), drape=(("l", 0.32, (-0.4, -2.6, 0), 1.0, (0, -0.8, 0), 2.0, (-1.0, -5.5, 0), 4.5),), eyes=2, sway=(0.0, 0.6), flut=(0.022, 4.0)),
]
WRAPPED = dict(b=(0.0, 0.0, 0.0), tor=(0.0, 5.0, 0.0), gap=(0.02, 0.03), slim=0.95, h=(0.0, 12.0, 0.0), eyes=2, show=(False, False), hot=-1, feet=((2.4, 0.0, 0.0, 6.0, 0.0), (-2.4, 0.6, 0.0, -6.0, 0.0)), rh=W_(-2.6, -1.0, 27.0), lh=W_(2.6, -1.0, 27.0))
DOUBLES_ = [
    dict(b=(0.0, 0.0, -0.8), tor=(0.0, 6.0, 0.0), h=(0.0, 9.0, 0.0), rh=W_(-5.4, -8.6, 30.6), lh=W_(4.4, -9.8, 32.0), axr=(0.12, -0.22, -0.97), axl=(-0.12, -0.22, -0.97), er=(-0.8, 0.1, -0.7), el=(0.8, 0.1, -0.7), flat=(0.6, 0.6), gap=(0.40, 0.56),
         drape=(("r", 0.24, (-1.0, -2.8, 0), 1.0, (0, -0.6, 0), 2.6, (0, -2.0, 0), 2.6), ("l", 0.24, (1.0, -2.8, 0), 1.0, (0, -0.6, 0), 2.6, (0, -2.0, 0), 2.6)), sway=(0.0, 0.4), flut=(0.02, 0.6)),
    dict(WRAPPED, sway=(0.6, 0.2), flut=(0.030, 0.6)),
    dict(WRAPPED, sway=(-0.6, 0.2), flut=(0.030, 2.4), hd=(1, 0), tor=(3.0, 6.0, 0.0)),
    dict(b=(0.0, 0.6, -2.0), tor=(0.0, -10.0, 0.0), h=(0.0, 0.0, 0.0), feet=((5.4, -2.0, 0.0, 18.0, 0.0), (-5.4, 1.2, 0.0, -18.0, 0.0)), rh=W_(-18.4, -2.0, 44.0), lh=W_(18.4, -2.0, 44.0), axr=(-0.30, -0.42, 0.86), axl=(0.30, -0.42, 0.86), er=(-0.4, 0.3, -0.9), el=(0.4, 0.3, -0.9),
         flat=(0.7, 0.7), gap=(0.9, 1.2), drape=(("r", 0.30, (0, 2.0, 0), 10.0, (-2.0, 2.0, 0), 0.6), ("l", 0.30, (0, 2.0, 0), 10.0, (2.0, 2.0, 0), 0.6)), eyes=2, sway=(0.0, 2.6), lift=1.6, wind=0.6, flut=(0.04, 2.0)),
]
SHH = dict(UP_EL, belt=(1, 1), lh=W_(1.0, -8.9, 34.8), **{"with": ("finger",)})
HUSH_ = [
    dict(SHH, b=(0.0, 0.2, -0.4), tor=(-4.0, 3.0, 0.0), h=(0.0, 5.0, 0.0), rh=W_(-10.4, -1.0, 22.0), er=(-0.6, 0.9, 0.0), eyes=2, sway=(0.0, 0.3), flut=(0.016, 0.6)),
    dict(SHH, b=(0.0, 1.0, -1.2), pel=(-6.0, 0.0, 0.0), tor=(-30.0, -4.0, 0.0), h=(0.0, 3.0, 0.0), feet=((4.0, -4.6, 0.0, 12.0, 0.0), (-4.0, 5.0, 0.0, -20.0, 0.0)), rh=W_(-12.0, 11.0, 45.4), er=(-0.9, 0.5, -0.3), **{"with": ("finger", "knife")}, axk=(-0.10, 0.10, 1.0),
         eyes=2, sway=(0.0, 0.8), flut=(0.026, 1.2)),
    dict(belt=(1, 1), b=(0.0, -1.4, -4.6), pel=(8.0, 8.0, 0.0), tor=(26.0, 16.0, 0.0), h=(0.0, 4.0, 0.0), feet=WIDE, rh="throw", er=(-0.8, 0.0, -0.6), lh=W_(12.0, 8.0, 28.0), el=(0.6, 0.6, 0.4), **{"with": ("open_r",)}, palm_r=(0.0, -0.2, -1.0), eyes=2,
         flare=0.14, sway=(0.0, 4.6), lift=2.2, wind=0.5, flut=(0.04, 2.0), gap=(0.64, 0.95)),
    dict(belt=(1, 1), b=(0.0, -1.4, -5.6), pel=(12.0, 12.0, 0.0), tor=(38.0, 22.0, 0.0), h=(0.0, 4.0, 0.0), feet=WIDE, rh=W_(6.0, -18.0, 17.0), er=(-0.8, -0.2, 0.4), lh=W_(12.6, 8.0, 30.0), el=(0.6, 0.6, 0.4), **{"with": ("open_r",)}, palm_r=(0.6, 0.3, -0.7), eyes=2,
         flare=0.06, sway=(0.0, 2.6), lift=1.0, wind=0.3, flut=(0.03, 3.4), gap=(0.64, 0.95)),
]
MAKE = {"thread": THREAD_, "stab": STAB_, "smoke": SMOKE_, "doubles": DOUBLES_, "hush": HUSH_}
LOOP2 = ("thread", "doubles")              # pictures 1 and 2 take turns: the second leans on the first
# A thrust and a throw go straight along his facing line. Straight at us: down the middle of the picture; straight away: up past the hood on its own side,
# for behind it nobody would see them. There the blade is seen from its edge ("edge"). (hand, blade)
LANDS = {None: ((-1.8, -30.0, 31.0), (0.0, -1.0, 0.0)), 0: ((1.4, -24.0, 32.6), (0.0, -0.93, -0.37)), 180: ((-9.6, -22.0, 36.0), (0.0, -0.93, 0.37)), 135: ((-6.0, -28.0, 34.0), (0.0, -1.0, 0.05)), 225: ((-6.0, -28.0, 34.0), (0.0, -1.0, 0.05))}
THROWS = {None: (-1.8, -30.0, 33.0), 0: (0.4, -25.0, 27.0), 180: (-10.4, -22.0, 38.0), 135: (-6.0, -28.0, 35.0), 225: (-6.0, -28.0, 35.0)}
turned = lambda yaw, *p: ("w", tuple(rot("z", yaw) @ V3(*p)))
OVER = {
    ("stab", 0, 45): dict(axr=(-0.04, -0.88, 0.46), rh=W_(-10.0, 4.6, 49.0)), ("stab", 0, 90): dict(axr=(0.10, -0.98, 0.14), rh=W_(-7.0, 5.6, 50.0)), ("stab", 0, 180): dict(axr=(-0.10, -0.86, 0.50), rh=W_(-13.0, 6.0, 41.0)),
    ("stab", 1, 0): dict(lh=W_(8.4, 11.0, 25.0), axl=(0.10, 0.88, -0.46)), ("stab", 2, 0): dict(lh=W_(8.4, 11.0, 25.0), axl=(0.10, 0.88, -0.46)),
    ("smoke", 1, 270): dict(lh=W_(11.0, 9.0, 48.0)),
    ("hush", 0, 45): dict(lh=W_(-2.2, -8.6, 34.8)), ("hush", 0, 315): dict(lh=W_(3.2, -8.6, 34.8)), ("hush", 1, 45): dict(lh=W_(-2.2, -8.6, 34.8)), ("hush", 1, 315): dict(lh=W_(3.2, -8.6, 34.8), rh=W_(-16.0, 3.0, 45.4)),
    ("hush", 1, 135): dict(rh=W_(-15.6, 2.0, 45.0)),
    ("doubles", 3, 90): dict(tor=(-50.0, -10.0, 0.0), rh=turned(-50.0, -18.4, -2.0, 44.0), lh=turned(-50.0, 18.4, -2.0, 44.0), axr=tuple(rot("z", -50.0) @ V3(-0.30, -0.42, 0.86)), axl=tuple(rot("z", -50.0) @ V3(0.30, -0.42, 0.86))),
    ("doubles", 3, 270): dict(tor=(50.0, -10.0, 0.0), rh=turned(50.0, -18.4, -2.0, 44.0), lh=turned(50.0, 18.4, -2.0, 44.0), axr=tuple(rot("z", 50.0) @ V3(-0.30, -0.42, 0.86)), axl=tuple(rot("z", 50.0) @ V3(0.30, -0.42, 0.86))),
}
for _f in (1, 2):                          # side-on the thread before the mask is seen from its end: there the hands hold it more up and down
    _d = 0.4 * (_f - 1)
    OVER[("thread", _f, 45)] = dict(rh=W_(-14.4, -1.4, 41.0), lh=W_(10.4 + _d, -12.0, 42.0 - _d))
    OVER[("thread", _f, 90)] = dict(rh=W_(-9.6, -8.6, 36.0), lh=W_(8.0, -13.0 - _d, 44.4 - _d), axr=(-0.20, -0.86, 0.46))
#                                # (clip, frame, view) -> channels of its own


def channels(anim, f, deg=0):
    if anim not in MAKE:
        return base_channels(anim, f, deg)
    f = int(f)
    S = MAKE[anim][f]
    if S is None:
        return dict(base_channels("attack", 6, deg), stab=None, flut=(0.02, 5.0))
    C = dict(base_pose(), rag=True)
    C.update(carry(deg))
    if "lh" not in S:
        S = dict(S, axl=C["axl"], sdl=C["sdl"])
    S = dict(S, **OVER.get((anim, f, deg), {}))
    flat_ = S.pop("flat", None)
    if S.get("rh") == "cock":
        p, a, show = STAB.get(deg, {}).get("cock", COCK)
        S.update(rh=W_(-p[0], p[1] + 1.0, p[2] - 2.0), axr=m_(a))
        flat_ = (show, 0.0)
    elif S.get("rh") == "land":
        p, a = LANDS.get(deg, LANDS[None])
        S.update(rh=W_(*p), axr=a)
        flat_ = ("edge" if deg in (0, 180) else 0.9, 0.3)
    elif S.get("rh") == "throw":
        S.update(rh=W_(*THROWS.get(deg, THROWS[None])))
    if "axk" in S:
        S["sdk"] = flat_to(S["axk"], (0.7, -0.7, 0.0), deg, 0.85)
    if "axr" in S and flat_:
        if flat_[0] == "edge":
            v = rot("z", deg).T @ VIEW     # the red edge towards the eye
            v = unitv(v - unitv(S["axr"]) * float(v @ unitv(S["axr"])))
            S["sdr"] = tuple(unitv(v + 0.45 * np.cross(v, unitv(S["axr"]))))      # (a hair turned: a line of steel beside the red)
        else:
            S["sdr"] = flat_to(S["axr"], S.get("sdr", (-0.85, -0.10, 0.50)), deg, flat_[0])
    if "axl" in S and "sdl" not in MAKE[anim][f] and flat_ and "lh" in MAKE[anim][f]:
        S["sdl"] = flat_to(S["axl"], (0.85, -0.10, 0.50), deg, flat_[1])
    C.update(S)
    return C


exec(compile(last, SRC, "exec"), globals())
T1 = time.time()
points, room, seen = {}, {}, set()
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    den.seat(deg)                          # seated on its row exactly as in his ordinary pictures
    P0 = pose("idle", 0, deg)
    im0 = to_rgba(paint(den.cast(P0), P0)[0], rig.pal)
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in his ordinary pictures?
    if os.path.exists(was):
        I_ = bpy.data.images.load(was)
        a_ = np.flipud((np.array(I_.pixels[:]) * 255 + 0.5).astype(np.uint8).reshape(I_.size[1], I_.size[0], 4))
        o_ = (den.cell - a_.shape[0]) // 2
        b_ = im0[den.cell - a_.shape[0]:, o_:o_ + a_.shape[0]]
        print(f"[{UNIT}] {dname} against the still:", int(((a_ != b_).any(-1) & ((a_[..., 3] > 0) | (b_[..., 3] > 0))).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        imgs, state = [], None
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            INSIDE = bool(P["C"].get("drape"))
            img, state, _ = paint(den.cast(P), P, state if clip in LOOP2 and i == 2 else None)
            down = den.foot - int(np.nonzero((img >= 0).any(1))[0].max())
            img = np.roll(img, down, 0)    # his lowest point stands on the foot row in every picture
            INSIDE = False
            imgs.append(to_rgba(img, rig.pal))
            seen |= set(np.unique(img[img >= 0]).tolist())
            ys, xs = np.nonzero(img >= 0)
            room[f"{dname} {clip} {i}"] = (int(min(xs.min(), den.cell - 1 - xs.max())), int(ys.min()), int(den.foot - ys.max()))
            q = lambda p_: [int(round(float(v_))) for v_ in cam.project(p_) - np.array([cam.ax, den.foot - down])]
            points.setdefault(clip, {}).setdefault(dname, []).append(dict(hand_r=q(P["hands"]["r"]), hand_l=q(P["hands"]["l"]), tip=q({"thread": P["hands"]["l"], "hush": P["hands"]["r"]}.get(clip, P["bl"]["r"][1]))))
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate(imgs, 1))
    print(f"[{UNIT}] {dname} done ({time.time() - T1:.0f}s)", flush=True)
tight = [n for n, r in room.items() if min(r[0], r[1]) < 3 or r[2] != 0]
if tight:
    print(f"[{UNIT}] WARNING less than three pixels of air, or not on the foot row:", ", ".join(f"{n} {room[n]}" for n in tight))
for k, what in enumerate(("sideways", "above")):
    w_ = min(room, key=lambda n: room[n][k])
    print(f"[{UNIT}] cell {den.cell}, ground point ({int(cam.ax)}, {den.foot}); least room {what}: {room[w_][k]} ({w_})")
print(f"[{UNIT}] colours: {len(seen)}")
if "--clips" not in A_:                    # views rendered in different processes: each leaves its part, whoever has all eight joins them
    if len(WANT) == 8:
        json.dump(points, open(os.path.join(OUT_, f"{UNIT}_points.json"), "w"), separators=(",", ":"))
    elif "--part" in A_:
        json.dump(points, open(opt("--part", ""), "w"), separators=(",", ":"))
