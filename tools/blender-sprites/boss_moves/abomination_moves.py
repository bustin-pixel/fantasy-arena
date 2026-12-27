"""The Abomination's big moves: extra clips, and what he looks like with other people's arms sewn on, all made from the
approved model, which is only read here.
  blender -b --factory-startup -P abomination_moves.py -- --set 0|1|2 --do moves|own|limbs [--dirs s,e] [--clips hook,stitch] [--ss 4]
  --set    how many arms he has sewn on so far (0, 1, 2)
  --do moves   (cell 240, his ground point at (120, 192))
    hook    Hook and Drag, every mode: 0 draws back, 1-4 whirls the hook over his head (held on these), 5 throws, 6 arm out while the
            chain runs, 7-8 hauls, hand over hand (held on these), 9 the hook back on its cap. From 1 to 8 the hook is not in the
            picture: the game draws it, on its chain. Where the cap is in each picture goes to hook_cap.json
    stitch  Fresh Parts, Hard: 0 reaches out, 1-2 his threads pull at the body (held on these), 3 an arm in his fist, 4 sets it on his
            back, 5 presses it down, 6 it wakes, 7 he bellows with one arm more
    apart   Comes Apart, Elite: 0 struck, 1 the seams give, 2 the pieces fly, 3 the trunk drops, 4 it lands, 5-6 lies there, not still
            (held on these)
    rise    0 sits up, threads out, 1 the big arm is on, 2 pushes himself up, 3 feels for his head, 4 up it comes, 5 on to the neck,
            6 pressed down, 7-8 bellows
  --do own     his own 48 files again, wearing the arms (cell 160), by the approved script's own hand
  --do limbs   the four pieces that crawl back: arm, hook, head, leg (cell 96, ground point (48, 72)): idle, walk, death
-> out/"""
import json, math, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "abomination", "abomination.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
SET, DO = int(opt("--set", "0")), opt("--do", "moves")
NAME = "abomination" + ("" if SET == 0 else f"_sewn{SET}")
OUT_ = os.path.join(ME, "out")
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--no-gif"]
if DO == "own":
    argv += ["--out", os.path.join(OUT_, f"own{SET}_" + "_".join(WANT)), "--dirs", ",".join(WANT)]
sys.argv = argv
src = open(SRC, encoding="utf8").read()


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('UNIT = "abomination"', f'UNIT = "{NAME}"')
if DO != "own":
    src = src[:src.index("\ncells, refs, bodyrows")]
    cut("CELL = 160 ", "CELL = 240 ")
# ---- somebody else's arms: their skin is warmer than his, and each still has its sleeve
cut('    "wound":  (', '    "fresh":  ("5a332c", "96604c", "c48a6c", "c48a6c"),\n    "slv1":   ("20263a", "36415e", "56658a", "56658a"),\n    "slv2":   ("3a171b", "6b2a2a", "934438", "934438"),\n    "wound":  (')
cut('    ("lskin",', '    ("fresh",   "fresh",  1.0,  0.16, 0.66, 9.0, 2, True),\n    ("slv1",    "slv1",   1.0,  0.10, 0.70, 9.0, -1, True),\n    ("slv2",    "slv2",   1.0,  0.10, 0.70, 9.0, -1, True),\n    ("lskin",')
cut('"gear", "guts", "pool"]', '"gear", "guts", "pool", "new1u", "new1f", "new2u", "new2f"]')
cut('PN = {p["name"]: i for i, p in enumerate(PARTS)}\n', '''UA_N, FA_N = 0.250, 0.235
if NEW_PARTS:
    for n_ in (1, 2):
        part(f"a{n_}_sock", superellipsoid(0.150, 0.150, 0.100, U=12, V=6), "raw", group=f"new{n_}u", m=f"a{n_}_u", caster=False)
        part(f"a{n_}_ua", tube([(0.030, 0.050, 0.050), (0.0, 0.066, 0.066), (-0.5 * UA_N, 0.064, 0.066), (-UA_N, 0.050, 0.052), (-UA_N - 0.02, 0.036, 0.038)], seg=14),
             f"slv{n_}", group=f"new{n_}u", m=f"a{n_}_u")
        part(f"a{n_}_fa", tube([(0.020, 0.040, 0.040), (-0.02, 0.054, 0.056), (-0.40 * FA_N, 0.056, 0.058), (-FA_N, 0.038, 0.040)], seg=14),
             "fresh", group=f"new{n_}f", m=f"a{n_}_f")
        part(f"a{n_}_palm", superellipsoid(0.096, 0.062, 0.110, 0.8, 0.8, U=12, V=8, c=(0.0, 0.0, -FA_N - 0.045)), "fresh", group=f"new{n_}f", m=f"a{n_}_f", caster=False)
        for k_, (x_, sp_) in enumerate(((-0.036, -0.045), (0.0, 0.0), (0.036, 0.045))):
            z0_ = -FA_N - 0.085
            part(f"a{n_}_fin{k_}", sweep([(x_, 0.0, z0_), (x_ + 0.5 * sp_, 0.006, z0_ - 0.050), (x_ + sp_, -0.026, z0_ - 0.088), (x_ + sp_, -0.066, z0_ - 0.092)],
                 lambda t: 0.019 - 0.006 * t, seg=8, up=(1, 0, 0)), "fresh", group=f"new{n_}f", m=f"a{n_}_f", caster=False)
        part(f"a{n_}_thumb", sweep([(0.040, -0.010, -FA_N - 0.030), (0.072, -0.030, -FA_N - 0.060), (0.074, -0.062, -FA_N - 0.084)], lambda t: 0.018 - 0.005 * t, seg=8, up=(1, 0, 0)),
             "fresh", group=f"new{n_}f", m=f"a{n_}_f", caster=False)
PN = {p["name"]: i for i, p in enumerate(PARTS)}
''')
NEW_PARTS = SET > 0 or DO == "moves"
# the torn hem of the sleeve, and the thread it is sewn on with
cut('    m = names == "th_l"\n    seam(', '''    for n_ in (1, 2):
        m = (names == f"a{n_}_ua") & (z < -UA_N + 0.050 + 0.026 * np.sin(4 * np.arctan2(y, x) + n_))
        reg[m] = RI["fresh"]
        m = (names == f"a{n_}_sock")
        reg[m & (np.floor(np.degrees(np.arctan2(y, x)) / 22.5) % 2 == 0)] = RI["stitch"]
    m = names == "th_l"
    seam(''')
# the hook comes off its cap
cut('     "iron", group="hand_l", caster=False, m="fa_l")\n\n', '     "iron", group="hand_l", caster=False, m="HK")\n\n')
cut("    CEN[_m] = np.concatenate([p[\"V\"] for p in PARTS if p[\"m\"] == _m]).mean(0)\n",
    "    CEN[_m] = np.concatenate([p[\"V\"] for p in PARTS if p[\"m\"] == _m or (_m == \"fa_l\" and p[\"m\"] == \"HK\")]).mean(0)\n")
cut('    # the broken chain on the wrist: it hangs', '''    hid = M["B"] @ T((0.0, 0.0, 0.90)) @ TINY
    for n_ in (1, 2):
        a_ = (C.get("arms") or (None, None))[n_ - 1]
        if a_ is None:
            M[f"a{n_}_u"] = M[f"a{n_}_f"] = hid
        elif a_[0] == "on":                   # sewn to his back: which way the upper arm and the forearm point
            S_ = xform(M["B"], NEW_AT[n_])
            E_ = S_ + M["B"][:3, :3] @ unitv(a_[1]) * UA_N
            H_ = E_ + M["B"][:3, :3] @ unitv(a_[2]) * FA_N
            M[f"a{n_}_u"], M[f"a{n_}_f"] = limb_m(S_, E_), limb_m(E_, H_, M["B"][:3, :3] @ np.array((0.0, -0.25, -1.0)))
        else:                                 # hanging from the big fist by its upper arm
            f_ = reach["r"]
            S_ = f_ + np.array((0.02, -0.02, 0.10))
            E_ = S_ + unitv((0.10, -0.10, -1.0)) * UA_N
            M[f"a{n_}_u"], M[f"a{n_}_f"] = limb_m(S_, E_), limb_m(E_, E_ + unitv(a_[1]) * FA_N)
    M["HK"] = M["fa_l"] if C.get("hook", 1) else hid
    # the broken chain on the wrist: it hangs''')
cut("    W = np.zeros((NV_ALL, 3))\n    for p in PARTS:\n", '''    for k_ in C.get("off", ()):
        M[k_] = hid
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
''')
cut("def channels(anim, f, view_deg):\n", "def channels_own(anim, f, view_deg):\n")
cut('def ik2(S, Tg, l1, l2, pole):\n', '''NEW_AT = {1: np.array([-0.250, 0.150, 1.262]), 2: np.array([0.165, 0.190, 1.185])}
REST_N = {1: ((-0.62, 0.30, 0.80), (0.06, -0.62, 0.80)), 2: ((0.50, 0.42, 0.80), (0.24, -0.84, 0.36))}


def sewn(n, sway=0.0, nod=0.0, fall=0.0):
    """How a sewn-on arm is held: it feels about by itself (sway sideways, nod up and down); fall: it hangs, dead."""
    u, f = (np.array(v) for v in REST_N[n])
    s_ = -1.0 if n == 1 else 1.0
    u = u + np.array((0.12 * sway, -0.10 * nod, -0.10 * abs(nod)))
    f = f + np.array((0.42 * sway, 0.0, 0.50 * nod))
    u = lerp(u, (s_ * 0.9, 0.5, 0.05), fall)
    f = lerp(f, (s_ * 0.5, 0.2, -0.9), fall)
    return ("on", u, f)


def channels(anim, f, view_deg):
    C = channels_own(anim, f, view_deg)
    if anim in ("idle", "walk", "attack", "death") and SET:
        p_ = 2 * math.pi * (int(f) % FRAMES) / FRAMES
        fr_ = int(f) % FRAMES
        def one(n):
            q = p_ + (0.0 if n == 1 else 2.2)
            if anim == "idle":
                return sewn(n, 0.45 * math.sin(q), 0.35 * math.sin(q + 1.1))
            if anim == "walk":
                return sewn(n, 0.7 * math.sin(q - 1.0), 0.45 * math.sin(2 * q - 0.6))
            i_ = sewn(n, 0.45 * math.sin(0.0 if n == 1 else 2.2), 0.35 * math.sin(1.1 if n == 1 else 3.3))
            if anim == "attack":                 # it strikes along with him
                k = [0.0, 0.8, 1.3, -1.7, -1.8, -0.9, -0.3, 0.0][fr_]
                return (i_[0], i_[1] + np.array((0.0, -0.22 * max(-k, 0.0), -0.12 * abs(k))), i_[2] + np.array((0.0, 0.25 * max(k, 0.0), 0.55 * k)))
            return sewn(n, 0.0, [0.3, 0.9, 1.2, 0.4, 0, 0, 0, 0][fr_], [0, 0, 0.1, 0.45, 0.9, 1.0, 1.0, 1.0][fr_])
        C["arms"] = tuple(one(n) if n <= SET else None for n in (1, 2))
    return C


def ik2(S, Tg, l1, l2, pole):
''')
__file__ = os.path.abspath(SRC)
exec(compile(src, SRC, "exec"))
if DO == "own":
    sys.exit(0)

GROUND_ROW = 192
V3 = lambda *a: np.array(a, dtype=float)
on = lambda k1=(0.0, 0.0), k2=(0.0, 0.0): (sewn(1, *k1) if SET >= 1 else None, sewn(2, *k2) if SET >= 2 else None)
base_channels = channels


def put(C, k):
    """The keys every hand-made frame may have."""
    h2 = k.pop("h2", (0.0, 0.0))
    bz = k.pop("bz", None)
    C.update(h2_pitch=h2[0], h2_roll=h2[1])
    if bz is not None:
        C["b"] = (0.0, k.pop("by", 0.0), px_up(bz))
    C.update({n: (np.array(v, float) if n in ("hr", "hl", "hr_w", "hl_w") else v) for n, v in k.items()})
    return C


# ---- the hook. The left arm throws; the feet never move.
def clip_hook(i):
    c, s = math.cos(math.pi / 2 * (i - 1)), math.sin(math.pi / 2 * (i - 1))
    W = lambda: dict(bz=1, by=0.012, pitch=-5, yaw=9 + 2 * c, roll=-3, h_pitch=-4, h_yaw=-6, jaw=30, hl=(0.470 + 0.050 * c, -0.030 - 0.050 * s, 1.440), pole_l=(1.0, 0.3, 0.1),
                     hr=(-0.680, -0.120, 0.400), h2=(6 * s, 10 * c), chain=(5 * s, 4 * c), hook=0)
    H = lambda a: dict(bz=-3 - a, by=0.030, pitch=-11 - 2 * a, yaw=9 + 8 * a, roll=2, h_pitch=-2, h_yaw=-9 - 6 * a, jaw=34,
                       hl=(0.330 + 0.120 * a, -0.420 + 0.240 * a, 0.940), pole_l=(1.0, 0.6, -0.2), hr=(0.060 - 0.050 * a, -0.640 + 0.120 * a, 0.930), pole_r=(1.0, -0.1, -0.5), h2=(-8 + 8 * a, 6), hook=0)
    k = [dict(bz=-3, by=0.012, pitch=4, yaw=17, roll=-2, h_yaw=-10, jaw=22, hl=(0.600, 0.170, 0.640), pole_l=(1.0, 0.5, 0.2), hr=(-0.600, -0.220, 0.360), h2=(-4, 4)),
         W(), W(), W(), W(),
         dict(bz=-3, by=-0.010, pitch=13, yaw=-20, roll=2, h_pitch=6, h_yaw=12, jaw=40, hl=(0.200, -0.560, 1.180), pole_l=(1.0, 0.2, -0.1), hr=(-0.660, 0.060, 0.420), h2=(12, -6), hook=0, chain=(12, 0)),
         dict(bz=-4, by=-0.012, pitch=12, yaw=-23, roll=2, h_pitch=4, h_yaw=14, jaw=36, hl=(0.180, -0.600, 1.080), pole_l=(1.0, 0.2, -0.1), hr=(-0.660, 0.080, 0.410), h2=(4, -2), hook=0),
         H(0), H(1),
         dict(bz=-2, by=0.006, pitch=5, yaw=3, h_pitch=2, jaw=26, hl=(0.500, -0.240, 0.640), hr=(-0.560, -0.200, 0.330), h2=(-3, 2))][i]
    C = put(base_pose(), k)
    C["arms"] = on((0.5 * c, 0.5 * s), (0.5 * s, -0.4 * c)) if 1 <= i <= 4 else on((0.2, [0.4, 0, 0, 0, 0, -1.0, -0.8, 0.5, 0.2, 0.2][i]), (-0.2, [0.4, 0, 0, 0, 0, -0.8, -0.6, 0.4, 0.1, 0.2][i]))
    return C


# ---- one more arm
def clip_stitch(i):
    n = min(SET + 1, 2)
    at = NEW_AT[n]
    ue, fe = (V3(*v) for v in REST_N[n])
    grip = at + unitv(ue) * 0.200
    up = dict(pole_r=(1.0, 0.3, 0.2) if n == 1 else (1.0, -0.2, 0.6))
    k = [dict(bz=-3, by=-0.004, pitch=9, yaw=-8, h_pitch=4, h_yaw=5, jaw=26, hl=(0.300, -0.420, 0.880), hr=(-0.640, -0.180, 0.420), h2=(6, 0)),
         dict(bz=-5, by=-0.006, pitch=13, yaw=-10, h_pitch=6, h_yaw=6, jaw=34, hl=(0.260, -0.500, 0.960), hr=(-0.560, -0.420, 0.640), h2=(10, 3)),
         dict(bz=-5, by=-0.002, pitch=11, yaw=-9, h_pitch=4, h_yaw=6, jaw=38, hl=(0.280, -0.470, 0.980), hr=(-0.560, -0.400, 0.660), h2=(6, -3)),
         dict(bz=-2, by=0.010, pitch=0, yaw=-2, h_pitch=4, h_yaw=-10, jaw=22, hl=(0.470, -0.180, 0.640), hr=(-0.360, -0.500, 1.020), pole_r=(1.0, 0.0, -0.4), h2=(-4, 2), new=("fist", (0.1, -0.5, -0.9))),
         dict(bz=1, by=0.016, pitch=-6, yaw=-10 if n == 1 else 6, h_pitch=2, h_yaw=-14, jaw=18, hl=(0.500, -0.120, 0.600), hr=grip + V3(0, 0, 0.09), h2=(-8, 6), new=("on", ue + V3(0, 0, 0.6), (0.2, -0.3, -0.9)), **up),
         dict(bz=-4, by=0.010, pitch=5, yaw=-8 if n == 1 else 4, h_pitch=8, h_yaw=-10, jaw=6, hl=(0.540, -0.080, 0.600), hr=grip - V3(0, 0, 0.02), h2=(10, -6), new=("on", ue, (0.2, -0.3, -0.9)), **up),
         dict(bz=-1, by=0.012, pitch=-2, yaw=2, h_pitch=-4, h_yaw=0, jaw=22, hl=(0.560, -0.160, 0.680), hr=(-0.700, -0.160, 0.560), h2=(-6, 6), new=("on", ue + V3(0, 0, 0.3), fe + V3(0.3, 0, 0.9))),
         dict(bz=2, by=0.020, pitch=-10, yaw=0, roll=1, h_pitch=-12, jaw=50, hl=(0.700, -0.130, 0.860), pole_l=(1.0, 0.5, 0.0), hr=(-0.880, -0.100, 0.720), pole_r=(0.6, 0.6, 0.2), h2=(-12, 10), chest=(1.05, 1.08, 1.0),
              new=("on", ue + V3(0, 0, 0.5), fe + V3(0.0, 0.2, 0.7)))][i]
    new = k.pop("new", None)
    C = put(base_pose(), k)
    a = list(on((0.2, [0.2, -0.6, -0.4, 0.2, 0.5, -0.5, 0.4, 1.0][i]), (0, 0)))
    if SET < 2:
        a[n - 1] = new
    C["arms"] = tuple(a)
    return C


# ---- he comes apart, and puts himself together again (the pieces as in his way in: entrances/enter.py)
def armr(S_, E_, H_):
    S_, E_, H_ = np.array(S_, float), np.array(E_, float), np.array(H_, float)
    return dict(sho_r=T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), unitv(E_ - S_), (0, -1, 0.3))) @ T(-SHO_R), ua_r=limb_m(S_, E_), fa_r=limb_m(E_, H_))


def arml(S_, E_, H_, ref=(0, -1, 0.3)):
    return dict(ua_l=limb_m(S_, E_), fa_l=limb_m(E_, H_, ref))


def legr(hip, ank, toe=0.0, pole=(0.0, 0.1, 1.0), pit=0.0):
    hip, ank = np.array(hip, float), np.array(ank, float)
    Kn, An = ik2(hip, ank, TH, SH, pole)
    Fm = R4(rot("z", toe)) @ R4(rot("x", pit))
    return dict(th_r=limb_m(hip, Kn), sh_r=limb_m(Kn, An), foot_r=T(An - xform(Fm, ANKLE * (1, FSC["r"], 1))) @ Fm)


trunk_ = lambda x, y, z, yaw, pitch, roll=0.0: dict(B=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)) @ T((0.0, 0.0, -0.900)))
hips_ = lambda x, y, z, yaw, pitch, roll=0.0: dict(P=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)) @ T((0.0, 0.0, -Z_HIP)))
bigh = lambda x, y, z, yaw, pitch, roll: dict(H=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)))
dead = lambda x, y, z, yaw, pitch, roll: dict(H2=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)))
ARMR, ARML, LEGR = ("sho_r", "ua_r", "fa_r"), ("ua_l", "fa_l", "HK"), ("th_r", "sh_r", "foot_r")
HEAD = ("H", "J", "HS")
LEFT_LEG = {k: HEAP[k] for k in ("th_l", "sh_l", "foot_l")}
SET_HEAP, SET_HEAP_T = HEAP, HEAP_T


def heaped(C, at, t=1.0):
    """These pieces are where `at` says, or t of the way there."""
    SET_HEAP.clear(); SET_HEAP_T.clear()
    for k, m in at.items():
        SET_HEAP[k] = m
        SET_HEAP_T[k] = (0.0, 1.0 / max(t, 1e-6))
    C["heap"] = 1.0 if at else 0.0
    return C


def clip_apart(i):
    SET_HEAP.clear(); SET_HEAP_T.clear()
    flop = (0.0, [0.4, 0.9, 1.2, 0.6, 0.0, 0.25, -0.15][i])
    fall = [0, 0, 0, 0.3, 0.75, 0.75, 0.75][i]
    a = tuple(sewn(n, flop[0], flop[1], fall) if n <= SET else None for n in (1, 2))
    if i < 3:
        C = put(base_pose(), [
            dict(bz=-1, by=0.015, pitch=-6, roll=2, h_pitch=-10, jaw=36, h2=(-10, 6), hr=HR0 + (-0.05, 0.03, 0.05), hl=HL0 + (0.05, 0.02, 0.08), tear=0.5),
            dict(bz=1, by=0.020, pitch=-10, roll=-2, h_pitch=-18, jaw=48, h2=(8, 14), hr=(-0.860, -0.060, 0.660), pole_r=(0.6, 0.6, 0.2), hl=(0.700, -0.100, 0.840), pole_l=(1.0, 0.5, 0.0), tear=1.0),
            dict(bz=1, by=0.020, pitch=-6, roll=2, h_pitch=-18, jaw=50, h2=(12, 16), hr=(-0.860, -0.060, 0.700), pole_r=(0.6, 0.6, 0.2), hl=(0.700, -0.100, 0.880), pole_l=(1.0, 0.5, 0.0), tear=1.0, spray=2)][i])
        if i == 2:
            out = {**armr((-1.15, 0.10, 0.90), (-1.45, 0.05, 1.05), (-1.75, 0.0, 0.85)), **arml((0.95, 0.05, 0.95), (1.18, 0.0, 1.05), (1.40, -0.05, 0.92)),
                   **bigh(0.20, -0.30, 1.75, 20, -40, 30), **legr((-0.45, 0.30, 0.55), (-0.75, 0.45, 0.35), pole=(-1.0, 0, 0.2))}
            heaped(C, out, 0.42)
        C["arms"] = a
        return C
    C = put(base_pose(), dict(bz=0, pitch=0, tear=1.0, jaw2=[32, 44, 32, 46, 30][i - 2], dust=[0, 0, 1, 0, 0][i - 2], dustc=(0.04, 0.08)))
    j = [0, 0, 0, 0, 0, 1, -1][i]
    lie = {**trunk_(0.05, 0.10, 0.235 + 0.012 * j, -24 + 3 * j, -74 + 4 * j, 12), **hips_(0.0, -0.300, 0.140, 12, 78), **LEFT_LEG, **dead(-0.270, -0.520, 0.03, 22, -18 + 8 * j, -26 + 5 * j)}
    heaped(C, {**lie, "sho_r": M4I, "H": M4I}, 1.0)
    if i == 3:                               # on the way down
        C = put(base_pose(), dict(bz=-10, by=0.05, pitch=-24, roll=8, tear=1.0, h2=(20, 20)))
        heaped(C, {**lie, "sho_r": M4I, "H": M4I}, 1.0)
        for k in ("B", "P", "th_l", "sh_l", "foot_l"):
            SET_HEAP_T[k] = (0.0, 1.0 / 0.45)
        SET_HEAP_T["H2"] = (0.0, 1.0 / 0.7)
    C["off"] = ARMR + ARML + LEGR + HEAD + ("CHAIN",)
    C["arms"] = a
    return C


M4I = T((0.0, 0.0, 0.0))
HX, HY = -0.40, -0.52                       # where the big head lies when he picks it up
LOOK = bigh(HX, HY, 0.02, 8.0, -14.0, -10.0)
SIT = dict(feet=((0.300, -0.330, 0.0, 26.0, 0.0), (-0.270, -0.250, 0.0, -26.0, 0.0)))
RISE = [
    (dict(b=(0.0, 0.04, -0.44), pitch=14, roll=4, **SIT), {**armr((-0.74, 0.12, 0.16), (-0.72, -0.12, 0.46), (-0.60, -0.44, 0.12)),
        **arml((0.74, 0.08, 0.10), (0.66, -0.08, 0.30), (0.56, -0.30, 0.10), (0, 0, -1)), **LOOK, **dead(0.36, -0.56, 0.0, -20, -10, 24)}, (1, 1, 1)),
    (dict(b=(0.0, 0.02, -0.32), pitch=12, roll=6, hr_w=(-0.62, -0.30, 0.13), hl=(0.540, -0.040, 0.660), **SIT), {**LOOK, **dead(0.40, -0.34, 0.46, 0, -10, 60)}, (0, 0, 1)),
    (dict(b=(0.0, 0.01, -0.17), pitch=16, roll=4, hr_w=(-0.60, -0.28, 0.13), hl=(0.520, -0.080, 0.600), h2=(18, -10)), LOOK, ()),
    (dict(b=(0.0, 0.02, -0.10), pitch=25, yaw=6, roll=-5, hr_w=(HX - 0.02, HY - 0.02, 0.40), hl=(0.560, 0.060, 0.620), h2=(-10, 8)), LOOK, ()),
    (dict(b=(0.0, 0.01, -0.03), pitch=6, yaw=-4, roll=0, hr=(-0.500, -0.480, 1.000), pole_r=(1.0, 0.1, -0.3), hl=(0.520, -0.060, 0.600), h2=(6, -4)), "held", ()),
    (dict(b=(0.0, 0.01, 0.0), pitch=-3, yaw=0, roll=0, hr=(-0.130, -0.230, 1.500), pole_r=(1.0, -0.1, 0.35), hl=(0.510, -0.120, 0.580), h_up=5, jaw=6, h2=(-6, 2)), {}, ()),
    (dict(b=(0.0, 0.01, -0.035), pitch=0, yaw=0, roll=0, hr=(-0.120, -0.220, 1.430), pole_r=(1.0, -0.1, 0.35), hl=(0.515, -0.110, 0.590), h_up=-1, jaw=4, h2=(8, -4)), {}, ()),
    (dict(b=(0.0, 0.02, 0.02), pitch=-10, yaw=-3, roll=2, hr=(-0.880, -0.080, 0.720), pole_r=(0.6, 0.6, 0.2), hl=(0.700, -0.100, 0.860), h_pitch=-12, jaw=50, h2=(-14, 10), chest=(1.05, 1.08, 1.0)), {}, ()),
    (dict(b=(0.0, 0.02, 0.02), pitch=-9, yaw=3, roll=-1, hr=(-0.860, -0.110, 0.690), pole_r=(0.6, 0.6, 0.2), hl=(0.690, -0.130, 0.840), h_pitch=-11, jaw=44, h2=(-4, -6), chest=(1.05, 1.08, 1.0)), {}, ())]


def clip_rise(i):
    ch, at, _ = RISE[i]
    C = put(base_pose(), dict(ch))
    C["arms"] = tuple(sewn(n, 0.0, [0.2, -0.5, -0.3, -0.6, 0.1, 0.4, -0.4, 1.0, 0.7][i], [0.6, 0.3, 0.1, 0, 0, 0, 0, 0, 0][i]) if n <= SET else None for n in (1, 2))
    if at == "held":                         # the head hangs from the big fist: found from the pose without it
        heaped(C, {})
        global channels
        keep, channels = channels, (lambda *_a: dict(C))
        f_ = xform(np.linalg.inv(T((0.0, ROOT_Y, 0.0))) @ pose("rise", 0, 0)["M"]["fa_r"], (0.0, 0.0, -FA_R - FIST_R))
        channels = keep
        at = dict(H=T(f_ + np.array((0.03, -0.10, -0.25))) @ R4(ypr(10.0, 0.0, 16.0)))
    return heaped(C, at)


# ---- the pieces that crawl
def crawl(what, p, dead_=0.0, jolt=0.0):
    """One piece at p of its crawl (0 = stretched right out), forwards = -y. dead_: it has gone limp."""
    p = p % 1.0
    g = 0.6                                  # it pulls for this much of the time, then reaches out again
    pull, reach_ = min(p / g, 1.0), max((p - g) / (1 - g), 0.0)
    up = math.sin(math.pi * reach_) * (1 - dead_)
    e_ = ease(pull) if p < g else 1.0 - ease(reach_)      # 0 stretched, 1 bunched up
    e_ *= 1 - dead_
    side = lerp((0.25, 0.05, 1.0), (1.0, 0.0, 0.04), ease(dead_))
    z_ = lambda a: a + 0.10 * jolt
    if what == "arm":
        S, H = V3(0.04, 0.400 - 0.170 * e_, z_(0.105)), V3(0.0, -0.430 + 0.230 * e_, z_(0.130) + 0.16 * up)
        E, H = ik2(S, H, UA_R, FA_R + FIST_R, side)
        E[2] = max(E[2], 0.10)
        return armr(S, E, H), ARMR + ("CHAIN",)
    if what == "hook":
        S, H = V3(0.02, 0.300 - 0.120 * e_, z_(0.070)), V3(0.0, -0.200 + 0.190 * e_, z_(0.150 - 0.07 * dead_) + 0.12 * up)
        E, H = ik2(S, H, UA_L, FA_L + TIP_L, side)
        E[2] = max(E[2], 0.07)
        return arml(S, E, H, lerp((0.0, -0.4, -1.0), (1.0, 0.0, 0.1), dead_)), ARML
    if what == "leg":
        hip, ank = V3(0.02, 0.400 - 0.160 * e_, z_(0.100)), V3(0.0, -0.080 + 0.150 * e_, z_(0.072) + 0.12 * up)
        L = legr(hip, ank, 0.0, side, -18.0 * up + 60.0 * dead_)
        if dead_ > 0:
            L["foot_r"] = L["foot_r"] @ T(ANKLE) @ R4(rot("y", 70.0 * dead_)) @ T(-ANKLE)
        return L, LEGR
    hop = math.sin(math.pi * min(max((p - 0.35) / 0.5, 0.0), 1.0)) * (1 - dead_)
    fore = lerp(12.0, -20.0, hop)
    return bigh(0.0, 0.02 - 0.06 * (1 - math.cos(2 * math.pi * p)) * (1 - dead_), 0.02 + 0.13 * hop + 0.10 * jolt + 0.09 * dead_, 0.0, fore * (1 - dead_) - 10 * dead_, 7.0 * math.sin(2 * math.pi * p) * (1 - dead_) + 82.0 * dead_), HEAD


JAW_AT = [10, 40, 54, 30, 12, 8, 6, 8]      # the head bites its way along


def limb_frame(what, anim, f):
    C = base_pose()
    if anim == "walk":
        at, keep = crawl(what, f / 8.0)
        C["jaw"] = JAW_AT[f]
    elif anim == "idle":
        at, keep = crawl(what, 0.34 + 0.05 * math.sin(2 * math.pi * f / 8.0))
        C["jaw"] = 20 + 12 * math.sin(2 * math.pi * f / 8.0)
    else:
        d = [0.0, 0.0, 0.25, 0.6, 0.95, 1.0, 1.0, 1.0][f]
        at, keep = crawl(what, 0.3 * (1 - d), d, [0.0, 1.0, 0.7, 0.2, 0, 0, 0, 0][f])
        C["jaw"] = [20, 48, 44, 38, 34, 32, 32, 32][f]
        C["pool"] = [0, 0, 0, 0.10, 0.22, 0.30, 0.34, 0.34][f] * (0.8 if what in ("hook", "head") else 1.0)
        C["blink"] = 1 if f >= 3 else 0
        C["spray"] = 0
    heaped(C, at)
    C["off"] = tuple({p["m"] for p in PARTS} - set(keep) - {"POOL"})
    C["drip"] = None
    return C


MAKE = dict(hook=(clip_hook, 10), stitch=(clip_stitch, 8), apart=(clip_apart, 7), rise=(clip_rise, 9))


def channels(anim, f, view_deg):
    if anim in MAKE:
        return MAKE[anim][0](f)
    if "." in anim:
        return limb_frame(*anim.split("."), f)
    return base_channels(anim, f, view_deg)


LIGHT_, DARK_ = ci(L3), ci("17141f")


def thread(im, a, b, sag):       # a stitch drawn across the gap: it hangs, and is pulled straight as the gap closes
    n = 60
    for k in range(n + 1):
        u = k / n
        p = a + (b - a) * u + np.array([0.0, 0.0, -sag * 4 * u * (1 - u)])
        p[2] = max(p[2], 0.01)
        x, y = project(p)
        x, y = int(x), int(y)
        if 0 <= x < CELL and 0 <= y < CELL - 1:
            im[y, x] = LIGHT_
            if im[y + 1, x] < 0:
                im[y + 1, x] = DARK_


def draw(anim, i, deg, state):
    global TEAR, ARM_OFF
    P = pose(anim, i, deg)
    off = set(P["C"].get("off", ())) | (set(SET_HEAP) if P["C"]["heap"] else set())
    TEAR, ARM_OFF = P["C"]["tear"], "sho_r" in off and P["C"]["heap"] > 0
    if anim == "rise":
        TEAR = 1.0 if i == 0 else 0.6 if i == 1 else 0.0
    if anim == "apart" and i == 2:
        ARM_OFF = True
    img, state, _ = shade(cast(P["W"]), P, state)
    M_ = P["M"]
    links = RISE[i][2] if anim == "rise" else (1, 1, 0) if (anim, i) == ("apart", 2) else ()
    for on_, seat_, piece in zip(links or (0, 0, 0), (SHO_R, SHO_L, NECK2), ("ua_r", "ua_l", "H2")):
        if on_:
            for k in range(3):
                o_ = np.array(((-0.05, 0.0, 0.10), (0.02, -0.12, 0.02), (0.05, -0.10, -0.10))[k])
                thread(img, xform(M_["B"], seat_ + o_), xform(M_[piece], o_ * 0.7), 0.05 + 0.03 * k if anim == "rise" else 0.01)
    TEAR, ARM_OFF = 0.0, False
    return img, state, P


def seat(deg):
    global AY
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min()) - (BOT_ROW - GROUND_ROW)


CAPS = {}
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    seat(deg)
    if DO == "limbs":
        for what in opt("--clips", "arm,hook,head,leg").split(","):
            for anim in ("idle", "walk", "death"):
                state, imgs = None, []
                for _pass in range(2 if anim != "death" else 1):
                    imgs = []
                    for f in range(8):
                        img, state, _ = draw(f"{what}.{anim}", f, deg, state)
                        img = img[GROUND_ROW - 72:GROUND_ROW + 24, 120 - 48:120 + 48]
                        imgs.append(img)
                        ys, xs = np.nonzero(img >= 0)
                        if min(xs.min(), ys.min(), 95 - xs.max(), 95 - ys.max()) < 1:
                            print(f"[limbs] WARNING {dname} {what} {anim} {f}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
                rgba = [to_rgba(im) for im in imgs]
                save_rgba(os.path.join(OUT_, f"sewn_limb_{what}_{dname}_{anim}.png"), np.concatenate(rgba, 1))
                if anim == "idle":
                    save_rgba(os.path.join(OUT_, f"sewn_limb_{what}_{dname}.png"), rgba[0])
                if anim == "death":
                    save_rgba(os.path.join(OUT_, f"sewn_limb_{what}_corpse_{dname}.png"), rgba[-1])
        print(f"[limbs] {dname} done ({time.time() - T0:.0f}s)", flush=True)
        continue
    for clip in opt("--clips", "hook,stitch,apart,rise" if SET < 2 else "hook,apart,rise").split(","):
        state, imgs = None, []
        for i in range(MAKE[clip][1]):
            img, state, P = draw(clip, i, deg, state)
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[moves] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
            px = lambda q: [int(round(v)) for v in project(q) - (AX, GROUND_ROW)]
            CAPS.setdefault(clip, []).append([px(xform(P["M"]["fa_l"], (0.0, 0.0, -FA_L - TIP_L))), px(xform(P["M"]["B"], (0.0, 0.0, 0.95)))])
        save_rgba(os.path.join(OUT_, f"{NAME}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
        print(f"[moves] {dname} {clip} done ({time.time() - T0:.0f}s)", flush=True)
    if SET == 0:
        json.dump(CAPS, open(os.path.join(OUT_, f"points_{dname}.json"), "w"))
    CAPS = {}
