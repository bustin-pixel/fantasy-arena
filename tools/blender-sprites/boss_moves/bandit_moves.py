"""The Bandit King's big moves: extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P bandit_moves.py -- [--dirs s,e] [--clips knives,drink] [--out folder]
  (cell 224, anchor (112, 216), like the rest of him; bottle, knives and bag of gold are shown in these clips only)
    knives   Fan of Knives: 0 the hand goes to his belt, 1-2 drawn back over his right shoulder, five blades in it (in turn),
             3 HE THROWS, 4 the arm all the way round, 5 nearly the still
    whistle  Call the Guards (south only): 0 the kerchief comes down, 1 two fingers in his mouth, 2 THE WHISTLE, 3 nearly the still
    drink    behind them: 0 the bottle out, 1-2 bottoms up (in turn), 3 a breath, 4 the bottle down, nearly the still
    spill    0 IT IS KNOCKED OUT OF HIS HAND, 1-2 he shakes the hand and reels (in turn), 3 comes to
    price    Price on a Head: 0 the bag off his belt, 1 weighed in his hand, 2 swung back, 3 THROWN, 4 the blade points: that one, 5 nearly the still
    grab     Hostage: 0 he crouches, the hand open, 1 the rush
    hold     (south only) 0-1 somebody in his arm, the blade at the throat (in turn), 2 he shoves it away; hold_over is what of him is in front of it
-> out/"""
import os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "den_king", "bandit_king.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.join(ME, opt("--out", "out"))
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
cut('    "core":  (JOINT,) * 6,\n}', '    "core":  (JOINT,) * 6,\n    "glass": (JOINT, "1d6b4c", "1d6b4c", "2fae74", "2fae74", WHITE),\n}')
cut('"H", "red", blk="mask"', '"Mk", "red", blk="mask"', 2)
cut("# --------------------------------------------- everything in one index space --", '''
# --- what these clips put in his left hand (Pr; its origin is the middle of the fist, +Z the way it points)
part("mouth", slab((0.092, 0.030, 0.026), 0.008), "H", "core", at=(0.0, -0.176, 0.056), show="mouth", caster=False, edge=0, fam="head", blk="mouth")
part("bottle", lathe([(-0.215, 0.050), (-0.205, 0.080), (0.010, 0.082), (0.060, 0.070), (0.105, 0.034), (0.210, 0.030), (0.215, 0.040), (0.240, 0.040), (0.242, 0.020)], 22), "Pr", "glass", show="bottle", caster=False, edge=2, spec=16.0)
part("label", lathe([(-0.150, 0.0835), (-0.149, 0.0865), (-0.081, 0.0865), (-0.080, 0.0835)], 22), "Pr", "purse", show="bottle", caster=False, edge=0, blk="label")
for _j in range(5):
    _R = rot("x", (_j - 2) * 25.0)
    part(f"kn{_j}", slab((0.026, 0.056, 0.190), 0.006, top=(0.4, 0.15)), "Pr", "steel", at=_R @ np.array([0.0, 0.0, 0.215]), turn=_R, show="knives", caster=False, edge=2, blk=f"kn{_j}", bias=0.05)
    part(f"kh{_j}", slab((0.034, 0.040, 0.090), 0.008), "Pr", "strap", at=_R @ np.array([0.0, 0.0, 0.085]), turn=_R, show="knives", caster=False, edge=0, blk=f"kh{_j}")
part("bag", superellipsoid(0.250, 0.230, 0.240, 0.9, 0.9, 22, 14, (0, 0, -0.165)), "Pr", "purse", show="bag", caster=False, edge=2)
part("bag_neck", lathe([(-0.070, 0.050), (-0.050, 0.036), (-0.030, 0.036), (0.020, 0.072), (0.030, 0.050)], 18), "Pr", "purse", show="bag", caster=False, edge=1, blk="bag_neck")
part("bag_tie", cyl(0.044, 0.044, -0.052, -0.030, 0, 16), "Pr", "gold", show="bag", caster=False, edge=0)
part("bag_coin", superellipsoid(0.090, 0.040, 0.090, 1, 1, 14, 8, (0.0, -0.108, -0.160)), "Pr", "gold", show="bag", caster=False, edge=1)

# --------------------------------------------- everything in one index space --''')
cut("dark=None, behind=0.0, squeeze=0.0)", "dark=None, behind=0.0, squeeze=0.0, prop=None, mask=0.0)")
cut("    # ---- the falchion\n", '''    M["Mk"] = H @ T((0.0, 0.010 * min(1.0, C["mask"] * 20), -C["mask"]))
    at_l = xform(M["F_l"], np.zeros(3)) if C["open_l"] is None else xform(M["Op"], np.array([0.0, -0.05, -0.10]))
    kind, pu, pe = C["prop"] or (None, (0, 0, 1), (0, -1, 0))
    if kind:
        show.add(kind)
    if C["mask"] > 0.09:
        show.add("mouth")
    M["Pr"] = T(at_l) @ R4(aim((0, 0, 1), (0, -1, 0), *orth(pu, pe)))
    # ---- the falchion
''')
src = src[:src.index("\ncells = {}\nDOOR = ")]
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--quick"]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels
V3 = lambda *a: np.array(a, dtype=float)


def hand(q, f, n, c1=14.0, c2=14.0, two=False):
    """The left hand, open: its middle, where the fingers point, where the palm looks, how far they curl."""
    return dict(q=V3(*q), f=V3(*f), n=V3(*n), c1=c1, c2=c2, two=two)


# --- Fan of Knives: the left hand throws, the falchion stays in the right, out of the way
KNIVES_ = [
    dict(b=(-1, 0.0), pitch=5, yaw=-8, h=(4, 6, 0), hl_w=(0.200, -0.430, 0.640), pole_l=(1.0, 0.2, 0.1), hr_w=(-0.700, -0.200, 0.780), fu_w=(-0.50, -0.05, 0.86), fe_w=(-0.60, -0.80, 0.0)),
    dict(b=(0, 0.030), pitch=-4, yaw=-32, roll=3, p_yaw=-10, h=(30, 2, -3), hl_w=(-0.040, -0.420, 1.190), pole_l=(0.7, -0.5, -0.4), prop=("knives", (-0.62, 0.10, 0.78), (0.62, -0.50, 0.55)), hr_w=(-0.700, 0.190, 0.800), fu_w=(-0.62, 0.30, 0.72), fe_w=(-0.60, -0.76, 0.1), sway=(0.012, -0.02), sho=1),
    dict(b=(0, 0.036), pitch=-5, yaw=-35, roll=3, p_yaw=-11, h=(33, 2, -3), hl_w=(-0.070, -0.410, 1.205), pole_l=(0.7, -0.5, -0.4), prop=("knives", (-0.68, 0.14, 0.72), (0.58, -0.48, 0.62)), hr_w=(-0.695, 0.215, 0.795), fu_w=(-0.62, 0.32, 0.72), fe_w=(-0.60, -0.76, 0.1), sway=(0.014, -0.024), sho=0, bel=-1),
    dict(b=(-5, 0.040), pitch=10, yaw=12, roll=-3, p_yaw=6, h=(-12, -5, 2), open_l=hand((0.420, -0.640, 1.010), (0.25, -0.95, 0.10), (-0.6, -0.1, -0.8), 6.0, 6.0), pole_l=(1.0, 0.0, -0.4), hr_w=(-0.740, 0.100, 0.840), fu_w=(-0.70, 0.30, 0.65), fe_w=(-0.60, -0.70, 0.1), flare=0.05, sway=(-0.01, 0.0), t_sway=(0.02, 0.05), bel=-1),
    dict(b=(-5, 0.045), pitch=9, yaw=30, roll=-3, p_yaw=12, h=(-28, -4, 2), open_l=hand((0.810, -0.290, 0.940), (0.88, -0.45, -0.05), (0.2, 0.3, -0.9), 12.0, 14.0), pole_l=(0.8, 0.4, -0.5), hr_w=(-0.660, -0.080, 0.800), fu_w=(-0.60, 0.05, 0.80), fe_w=(-0.60, -0.76, 0.1), flare=0.04, sway=(-0.02, 0.0), t_sway=(0.04, 0.02)),
    dict(b=(-1, 0.010), pitch=3, yaw=8, h=(-6, 0, 0), hl_w=(0.620, -0.200, 0.690), pole_l=(1.0, 0.3, 0.0)),
]
# --- the whistle
LIPS = (0.010, -0.330, 1.235)
WHISTLE_ = [
    dict(b=(0, 0.005), pitch=-1, h=(4, 4, 0), hl_w=(0.120, -0.380, 1.130), pole_l=(1.0, -0.1, -0.5), mask=0.050),
    dict(b=(1, 0.012), pitch=-6, roll=1, h=(0, -8, 0), open_l=hand((0, 0, 0), (-0.86, 0.10, 0.42), (-0.30, 0.86, -0.42), 4.0, 6.0, True), pole_l=(1.0, -0.2, -0.5), mask=0.098, bel=1, sho=1),
    dict(b=(-2, -0.010), pitch=7, roll=-1, h=(0, -14, 0), open_l=hand((0, 0, 0), (-0.86, 0.10, 0.42), (-0.30, 0.86, -0.42), 4.0, 6.0, True), pole_l=(1.0, -0.3, -0.4), mask=0.098, bel=-1, sho=2, flare=0.02),
    dict(b=(0, 0.0), pitch=1, h=(-4, -3, 0), hl_w=(0.420, -0.400, 0.800), pole_l=(1.0, 0.1, -0.2), mask=0.040),
]
# --- behind his guards
REST_BLADE = dict(hr_w=(-0.680, -0.300, 0.700), fu_w=(-0.30, -0.42, -0.86), fe_w=(-0.60, -0.70, 0.55), pole_r=(1.0, 0.4, 0.0))
DRINK_ = [
    dict(REST_BLADE, b=(0, 0.0), pitch=2, h=(8, 8, 2), hl_w=(0.330, -0.500, 0.880), pole_l=(1.0, 0.1, -0.3), prop=("bottle", (-0.16, -0.10, 0.98), (0.0, -1.0, 0.0)), mask=0.060),
    dict(REST_BLADE, b=(1, 0.030), pitch=-9, roll=-1, h=(4, -20, -2), hl_w=(0, 0, 0), pole_l=(1.0, -0.2, -0.2), prop=("bottle", (-0.80, 0.26, -0.46), (0.0, -1.0, 0.0)), mask=0.098, bel=1, sho=1),
    dict(REST_BLADE, b=(1, 0.034), pitch=-10, roll=-1, h=(4, -23, -2), hl_w=(0, 0, 0), pole_l=(1.0, -0.2, -0.2), prop=("bottle", (-0.76, 0.26, -0.56), (0.0, -1.0, 0.0)), mask=0.098, bel=0, sho=2, bel_s=(1.03, 1.02, 1.0)),
    dict(REST_BLADE, b=(0, 0.010), pitch=-3, roll=2, h=(-6, -6, 3), hl_w=(0.480, -0.420, 1.020), pole_l=(1.0, 0.1, -0.3), prop=("bottle", (0.12, -0.16, 0.97), (0.0, -1.0, 0.0)), mask=0.098, bel=1, bel_s=(1.03, 1.02, 1.0)),
    dict(b=(0, 0.0), pitch=1, h=(-3, 2, 0), hl_w=(0.520, -0.330, 0.700), pole_l=(1.0, 0.3, 0.0), prop=("bottle", (0.10, -0.40, 0.90), (0.0, -1.0, 0.0)), mask=0.030),
]
# --- knocked out of it
SPILL_ = [
    dict(b=(-1, 0.060), pitch=-13, yaw=16, roll=5, p_yaw=6, h=(-12, -14, 6), open_l=hand((0.810, -0.190, 1.220), (0.62, -0.30, 0.72), (-0.3, -0.9, 0.0), 10.0, 20.0), pole_l=(0.8, 0.4, -0.6), hr_w=(-0.830, 0.060, 0.800), fu_w=(-0.72, 0.05, 0.69), fe_w=(-0.60, -0.76, 0.1), pole_r=(0.7, 0.5, -0.5), mask=0.098, flare=0.05, sway=(0.0, -0.04), t_sway=(0.0, 0.06), sho=1),
    dict(b=(-6, 0.010), pitch=16, yaw=-8, roll=-6, h=(6, 12, -6), open_l=hand((0.330, -0.520, 0.800), (-0.20, -0.62, -0.76), (0.0, 0.7, -0.6), 26.0, 26.0), pole_l=(1.0, 0.2, 0.0), hr_w=(-0.600, -0.330, 0.640), fu_w=(-0.40, -0.44, 0.80), fe_w=(-0.50, -0.80, -0.2), mask=0.070, bel=-1, sway=(0.0, 0.02), t_sway=(0.0, -0.03)),
    dict(b=(-6, 0.012), pitch=15, yaw=-5, roll=-1, h=(-6, 14, 4), open_l=hand((0.390, -0.500, 0.830), (0.18, -0.62, -0.76), (0.0, 0.7, -0.6), 16.0, 20.0), pole_l=(1.0, 0.2, 0.0), hr_w=(-0.610, -0.320, 0.645), fu_w=(-0.44, -0.40, 0.80), fe_w=(-0.50, -0.80, -0.2), mask=0.070, bel=0, sho=-1, sway=(0.010, 0.016), t_sway=(0.01, -0.02)),
    dict(b=(-2, 0.004), pitch=6, yaw=-2, h=(0, 4, 0), hl_w=(0.520, -0.300, 0.690), pole_l=(1.0, 0.3, 0.0), mask=0.020),
]
# --- the bag of gold
PRICE_ = [
    dict(b=(-1, 0.0), pitch=7, yaw=6, h=(8, 10, 0), hl_w=(0.300, -0.470, 0.700), pole_l=(1.0, 0.1, 0.0), prop=("bag", (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))),
    dict(b=(0, 0.010), pitch=-3, roll=2, h=(-10, 2, 4), hl_w=(0.560, -0.500, 1.060), pole_l=(1.0, 0.1, -0.4), prop=("bag", (0.05, 0.0, 1.0), (0.0, -1.0, 0.0)), sho=1),
    dict(b=(-3, 0.030), pitch=5, yaw=24, roll=3, p_yaw=8, h=(-20, -3, 0), hl_w=(0.740, 0.280, 0.760), pole_l=(0.9, 0.5, 0.0), prop=("bag", (-0.35, -0.55, 0.76), (0.4, -0.9, 0.0)), hr_w=(-0.640, -0.380, 0.780), fu_w=(-0.36, -0.36, 0.86), fe_w=(-0.44, -0.90, 0.0)),
    dict(b=(-4, 0.030), pitch=7, yaw=-16, roll=-3, p_yaw=-6, h=(12, -6, 0), open_l=hand((0.360, -0.560, 1.240), (0.10, -0.52, 0.85), (0.0, -0.85, -0.5), 6.0, 10.0), pole_l=(1.0, 0.0, -0.5), hr_w=(-0.740, 0.050, 0.760), fu_w=(-0.62, 0.20, 0.75), fe_w=(-0.60, -0.76, 0.1), flare=0.04, t_sway=(0.0, 0.05)),
    dict(b=(-4, 0.050), pitch=7, yaw=24, roll=-1, p_yaw=8, h=(-22, -4, 0), hr_w=(-0.220, -0.640, 1.030), fu_w=(0.02, -0.985, 0.17), fe_w=(0.05, -0.17, -0.98), pole_r=(0.9, 0.1, -0.5), hl_w=(0.560, 0.080, 0.670), pole_l=(1.0, 0.5, 0.1), flare=0.03, sho=1),
    dict(b=(-1, 0.010), pitch=2, yaw=5, h=(-4, -1, 0), hr_w=(-0.580, -0.500, 0.840), fu_w=(-0.28, -0.44, 0.85), fe_w=(-0.44, -0.90, 0.0)),
]
# --- Hostage
WIDE_FEET = ((0.300, -0.250, 0.0, 16.0, 0.0), (-0.300, 0.190, 0.0, -26.0, 18.0))
GRAB_ = [
    dict(bz=-0.120, by=0.020, pitch=18, yaw=-6, h=(2, -12, 0), feet=((0.300, -0.170, 0.0, 18.0, 0.0), (-0.300, 0.120, 0.0, -26.0, 0.0)), open_l=hand((0.700, -0.440, 0.720), (0.10, -0.92, 0.36), (-0.8, 0.0, -0.4), 24.0, 24.0), pole_l=(1.0, 0.3, 0.0), hr_w=(-0.760, 0.040, 0.720), fu_w=(-0.66, 0.24, 0.70), fe_w=(-0.60, -0.76, 0.1), flare=0.03, sway=(0.0, -0.02), settle=1.0),
    dict(bz=-0.085, by=-0.060, pitch=27, yaw=-14, h=(8, -20, 0), feet=WIDE_FEET, open_l=hand((0.300, -0.730, 0.900), (0.0, -0.97, 0.20), (-0.6, 0.0, -0.8), 20.0, 26.0), pole_l=(1.0, 0.1, -0.2), hr_w=(-0.720, 0.330, 0.800), fu_w=(-0.55, 0.62, 0.55), fe_w=(-0.60, -0.66, 0.2), flare=0.07, sway=(0.0, 0.05), t_sway=(0.0, 0.10), settle=1.0),
]
CLOSE = dict(b=(-4, 0.060), pitch=8, yaw=-13, roll=1, p_yaw=-4, h=(13, 0, -5), hl_w=(0.085, -0.510, 0.690), pole_l=(1.0, -0.2, 0.1), hr_w=(-0.400, -0.450, 0.815), fu_w=(0.945, -0.32, 0.05), fe_w=(0.30, 0.95, 0.10), pole_r=(1.0, 0.2, 0.0), flare=0.02)
HOLD_ = [
    dict(CLOSE), dict(CLOSE, h=(17, 2, -3), hr_w=(-0.400, -0.450, 0.827), sho=1, bel=1),
    dict(b=(-4, 0.030), pitch=11, yaw=14, roll=-2, p_yaw=6, h=(-10, -4, 2), open_l=hand((0.330, -0.560, 0.900), (0.0, -0.80, 0.60), (0.0, -0.75, -0.6), 4.0, 4.0), pole_l=(1.0, 0.0, -0.4), hr_w=(-0.800, -0.290, 1.010), fu_w=(-0.50, -0.38, 0.78), fe_w=(-0.60, -0.76, 0.0), pole_r=(0.8, 0.3, -0.5), flare=0.05, t_sway=(0.02, 0.05)),
]
MAKE = dict(knives=KNIVES_, whistle=WHISTLE_, drink=DRINK_, spill=SPILL_, price=PRICE_, grab=GRAB_, hold=HOLD_)
SOUTH = ("whistle", "hold")
ARMS = [i for i, p in enumerate(PARTS) if p["m"] in ("W", "F_l", "F_r", "fa_l", "fa_r", "Op", "Of", "Ot")]


def channels(anim, f, view_deg):
    if anim not in MAKE:
        return base_channels(anim, f, view_deg)
    C = spec_to(base_pose(), MAKE[anim][int(f)])
    lips = xform(trunk(C)[2], np.array([0.0, -0.190, 0.056]))        # the fingertips and the bottle's neck go exactly there
    if anim == "whistle" and int(f) in (1, 2):
        C["open_l"] = dict(C["open_l"], q=lips - unitv(C["open_l"]["f"]) * 0.150)
    if anim == "drink" and int(f) in (1, 2):
        C["hl_w"] = lips - unitv(np.array(C["prop"][1])) * 0.236
    return C


T1 = time.time()
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(deg, i_)] = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW) > 0.34
    im0 = shade(cast(P0), P0)[0]
    was = os.path.join(HERE, "out", f"{UNIT}_{dname}.png")          # the same figure as the one in the game?
    print(f"[bandit] {dname} against the still:", int((np.asarray(load_rgba(was)) != np.asarray(to_rgba(im0))).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        if clip in SOUTH and dname != "s":
            continue
        imgs, over = [], []
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            B_ = cast(P)
            img = shade(B_, P)[0]
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > BOT_ROW + 2:
                print(f"[bandit] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
            if clip == "hold":                                       # his arms and the blade once more, with a line round them, to go over whoever he holds
                m = np.isin(B_["part"], ARMS) & (img >= 0)
                over.append(np.where(m, img, np.where(grow(m) & (img >= 0) & ~m, C_OUT, -1)) if i < 2 else np.full_like(img, -1))
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
        if over:
            save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}_over.png"), np.concatenate([to_rgba(im) for im in over], 1))
    print(f"[bandit] {dname} done ({time.time() - T1:.0f}s)", flush=True)
