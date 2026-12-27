"""The Elder Treant's big moves: extra clips made from the approved model, which is only read here; and the saplings he sows.
  blender -b --factory-startup -P treant_moves.py -- --do moves|sapling [--dirs s,e] [--clips cage,sow] [--ss 4]
  --do moves   (cell 240, his ground point at (120, 192))
    cage    Root Cage, every mode: 0 rears back, 1 both claws up, 2-4 they are in the floor to the wrist, and he strains (held on
            3 and 4), 5 he heaves: the roots shoot up, 6 tears them out, 7-8 straightens
    sow     Saplings, Hard: 0 folds up, 1-4 hunched, green sap running down his bark into the floor (these go round), 5 throws his
            arms wide, 6-7 stands so (held on these), 8 sinks back
    call    The Forest Closes In, Elite: 0 the claws come up, 1-3 reared back, roaring at the walls (held on 2 and 3), 4 drags it all
            in, 5-6 hunched over what he holds (held on these), 7 straightens
  --do sapling (128 by 96 a picture, ground point (64, 84); it has no sides, so only the one view): grow 9, idle 8, fall 7
-> out/"""
import math, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "elder_treant", "elder_treant.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
DO = opt("--do", "moves")
OUT_ = os.path.join(ME, "out")
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4")]
src = open(SRC, encoding="utf8").read()


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


src = src[:src.index("\ncells, refs, bodyrows")]
cut("CELL = 160 ", "CELL = 240 ")
# ---- sap: it shines in the cracks of the bark
cut('    "iron":   (', '    "sapg":   ("4fc238",) * 4,\n    "saph":   ("cdfb8e",) * 4,\n    "iron":   (')
cut('    ("iron",    "iron",', '    ("sapg",   "sapg",   1.7,  0, 9, 9, -1, False),\n    ("saph",   "saph",   2.0,  0, 9, 9, -1, False),\n    ("iron",    "iron",')
cut('"gill", "fungrim") for r', '"gill", "fungrim", "sapg", "saph") for r')
cut('    # the snapped end of the nose', '''    m = names == "sap_trunk"
    if m.any():
        ph_ = 2 * np.arctan2(y[m], x[m]) / (2 * np.pi) + z[m] * 5.0
        r = reg[m]
        r[np.abs(ph_ - np.round(ph_)) < 0.13] = RI["furrow"]
        reg[m] = r
    if SAP is not None:
        u = np.mod(z * 2.3 + SAP, 1.0)
        m = (reg == RI["furrow"]) & ~TP_FUNG[pidx]
        reg[m & (u < 0.55)] = RI["sapg"]
        reg[m & (u < 0.20)] = RI["saph"]
    # the snapped end of the nose''')
cut("TEAR = 0.0 ", "SAP = None          # where the sap has got to, 0..1 round and round\nTEAR = 0.0 ")
# ---- the sapling
cut('+ [f"str{_k}" for _k in range(NSTR)])\n', '+ [f"str{_k}" for _k in range(NSTR)] + ["sapling"] + [f"pads{_k}" for _k in range(4)])\n')
cut('PN = {p["name"]: i for i, p in enumerate(PARTS)}\n', '''part("sap_trunk", sweep(catmull([(0.0, 0.0, -0.03), (0.030, 0.0, 0.13), (-0.030, 0.0, 0.32), (0.020, 0.0, 0.52), (0.0, 0.010, 0.66)], 6), lambda t: 0.068 - 0.044 * t + 0.030 * max(0.0, 1 - 7 * t), seg=12), "bark", group="sapling", at="sap", center="asis")
for k_, (a_, l_) in enumerate(((-80, 0.21), (-28, 0.19), (30, 0.22), (85, 0.20), (150, 0.16), (-140, 0.17))):
    x_, y_ = math.sin(math.radians(a_)), -math.cos(math.radians(a_))
    part(f"sap_root{k_}", sweep([(0.03 * x_, 0.03 * y_, 0.075), (0.45 * l_ * x_ + 0.02 * y_, 0.45 * l_ * y_, 0.040), (l_ * x_, l_ * y_, 0.004)], lambda t: 0.036 * (1 - 0.72 * t), seg=7), "root", group="sapling", at="sap", center="asis")
for k_, (path_, r_) in enumerate((([(-0.020, 0.0, 0.34), (-0.090, -0.010, 0.43), (-0.150, -0.020, 0.52)], 0.028), ([(0.005, 0.0, 0.42), (0.090, 0.0, 0.50), (0.150, 0.0, 0.58)], 0.026))):
    part(f"sap_bough{k_}", sweep(path_, lambda t, r_=r_: r_ * (1 - 0.5 * t), seg=7), "limb", group="sapling", at="sap", center="asis")
SAPC = [np.array(c_) for c_ in ((0.165, 0.0, 0.600), (-0.175, -0.030, 0.530), (0.010, 0.030, 0.745), (0.015, -0.090, 0.610))]
for k_, (s_, n_) in enumerate((((0.300, 0.230, 0.130), 46), ((0.260, 0.210, 0.115), 38), ((0.290, 0.230, 0.135), 46), ((0.220, 0.160, 0.090), 26))):
    g_, r_ = pad_geo(SAPC[k_] / 0.70, np.array(s_) / 0.70, 71 + 9 * k_, n_, 0.0, 5)
    g_ = ([tuple(np.array(v_) * 0.70) for v_ in g_[0]], g_[1])
    part(f"sap_pad{k_}", g_, r_, group=f"pads{k_}", at="sap", k=k_, smooth=False, center=tuple(SAPC[k_]))
PN = {p["name"]: i for i, p in enumerate(PARTS)}
''')
cut('''        if at == "pad":
            k = p["k"]
            Vr = xform(ROOT, V)''', '''        if at == "sap":
            W[sl_] = xform(ROOT, sap_at(p, V, C["sapling"])) if C.get("sapling") else xform(ROOT, np.zeros((len(V), 3)) + (0.0, 0.0, 0.3))
            continue
        if at == "pad":
            k = p["k"]
            Vr = xform(ROOT, V)''')
# whatever goes under the floor is out of sight; and next to a sapling there is no Treant
cut("    over = (BOT_ROW + C", '''    if C.get("sunk"):
        W[:, 2] = np.maximum(W[:, 2], 0.0)
    if C.get("sapling"):
        for p in PARTS:
            if p["at"] != "sap":
                W[p["off"]:p["off"] + len(p["V"])] = (0.0, 0.0, 0.05)
    over = (BOT_ROW + C''')
cut('''    lv = C["leaves"]
''', '''    for n_ in ("r", "l") if C.get("clods") else ():        # the floor broken open round each wrist
        hd_ = np.array([reach[n_][0], reach[n_][1], 0.0])
        for i in range(15):
            a = 2 * math.pi * (i + 0.8 * hash1(i + 61)) / 15
            r = 0.105 + 0.075 * hash1(i + 71)
            z = [0.0, 0.10, 0.03][C["clods"] - 1] * hash1(i + 83)
            fx.append((xform(ROOT, hd_ + (r * math.cos(a), r * math.sin(a), z)), "chipdk" if i % 3 else "dust", 4 if i % 2 else 2))
    lv = C["leaves"]
''')
exec(compile(src, SRC, "exec"), globals())

GROUND_ROW = 192
base_channels = channels
UP_R, UP_L = np.array([-0.560, -0.060, 1.560]), np.array([0.560, -0.040, 1.500])
IN_R, IN_L = np.array([-0.340, -0.540, 0.105]), np.array([0.330, -0.560, 0.100])
DOWN = dict(ax_r=(0.05, -0.22, -1.0), pl_r=(0.10, 1.0, -0.2), ax_l=(-0.05, -0.22, -1.0), pl_l=(-0.10, 1.0, -0.2))


def clip_cage(f):
    C = base_pose()
    if f in (0, 1):                 # back, and both claws up
        t = (0.5, 1.0)[f]
        C.update(b=(0.0, 0.02 * t, px_up((0, 2)[f])), pitch=-11 * t, maw=0.35 * t, hr=lerp(HR0, UP_R, t), hl=lerp(HL0, UP_L, t),
                 ax_r=((-0.45, -0.45, 0.35), (-0.10, -0.15, 1.0))[f], pl_r=(0.2, -1.0, -0.1), ax_l=((0.45, -0.45, 0.35), (0.10, -0.15, 1.0))[f], pl_l=(-0.2, -1.0, -0.1),
                 pole_r=(-1.0, 0.4, 0.0), pole_l=(1.0, 0.4, 0.0), curl_r=16 * t, curl_l=16 * t,
                 sway=lags(lambda lg, q: (0, -2 * t * lg, -1 * t)))
    elif f <= 5:                    # in to the wrist
        s = (0, 1, -1, 0)[f - 2]
        heave = f == 5
        C.update(b=(0.012 * s, -0.03, px_up(-9 if heave else -12)), pitch=30 if heave else 36, roll=1.6 * s, maw=(0.5, 0.25, 0.25, 0.8)[f - 2], sunk=True, clods=(2, 1, 1, 3)[f - 2],
                 hr_w=IN_R.copy(), hl_w=IN_L.copy(), pole_r=(-1.0, 0.35, 0.45), pole_l=(1.0, 0.35, 0.45), **DOWN,
                 sway=lags(lambda lg, q: (s, (3, 0, 0, -2)[f - 2] * lg, (-3, 0, -1, 3)[f - 2])), leaves=("shake", (1, 2, 3, 1)[f - 2]) if f in (2, 5) else None)
    else:                           # out, and up again
        t = (0.70, 0.30, 0.08)[f - 6]
        C.update(b=(0.0, -0.02 * t, px_up(round(-9 * t))), pitch=26 * t, maw=0.4 * t, hr=lerp(HR0, (-0.470, -0.500, 0.480), t), hl=lerp(HL0, (0.440, -0.520, 0.460), t),
                 ax_r=(-0.25, -0.50, -0.80), ax_l=(0.10, -0.45, -0.88), curl_r=14 * t, curl_l=14 * t, sway=lags(lambda lg, q: (0, -2 * t * lg, -1 * t)),
                 leaves=("shake", 2) if f == 6 else ("shake", 3) if f == 7 else None)
    return C


def clip_sow(f):
    C = base_pose()
    HUG_R, HUG_L = np.array([-0.170, -0.420, 0.760]), np.array([0.200, -0.430, 0.640])
    if f <= 4:                      # folded up, and the sap runs down him
        t = 0.55 if f == 0 else 1.0
        s = (0, 0, 1, 0, -1)[f]
        C.update(b=(0.0, 0.0, px_up((-3, -7, -7, -8, -8)[f])), pitch=20 * t, hr=lerp(HR0, HUG_R, t), hl=lerp(HL0, HUG_L, t),
                 ax_r=(0.55, -0.55, 0.35), pl_r=(0.2, 1.0, 0.3), ax_l=(-0.60, -0.50, 0.25), pl_l=(-0.2, 1.0, 0.3), pole_r=(-0.9, 0.2, -0.5), pole_l=(0.9, 0.2, -0.5),
                 curl_r=26 * t, curl_l=26 * t, sway=lags(lambda lg, q: (s, 0, -1)), sap=None if f == 0 else (f - 1) / 4.0)
    else:                           # and wide open
        t = (0.8, 1.0, 1.0, 0.4)[f - 5]
        s = (0, 1, -1, 0)[f - 5]
        C.update(b=(0.0, 0.015 * t, px_up((3, 1, 1, 0)[f - 5])), pitch=-12 * t, roll=0.8 * s, maw=(0.9, 0.8, 0.8, 0.2)[f - 5],
                 hr=lerp(HR0, (-0.960, -0.090, 1.130), t), hl=lerp(HL0, (0.900, -0.110, 1.060), t), ax_r=(-0.75, -0.30, 0.55), pl_r=(0.3, -1.0, 0.3), ax_l=(0.75, -0.30, 0.55), pl_l=(-0.3, -1.0, 0.3),
                 pole_r=(-0.5, 0.5, -0.8), pole_l=(0.5, 0.5, -0.8), curl_r=-6 * t, curl_l=-6 * t, spl_r=1.0 + 0.3 * t, spl_l=1.0 + 0.3 * t,
                 sway=lags(lambda lg, q: (s, -2 * t * lg, (3, 0, 0, 0)[f - 5])), leaves=("shake", 1) if f == 5 else None, sap=(0.0, 0.25, 0.75, None)[f - 5])
    return C


def clip_call(f):
    C = base_pose()
    HI_R, HI_L = np.array([-0.680, 0.020, 1.520]), np.array([0.660, 0.020, 1.460])
    if f <= 3:                      # up, and it roars at the walls
        t = (0.45, 1.0, 1.0, 1.0)[f]
        s = (0, 0, 1, -1)[f]
        C.update(b=(0.012 * s, 0.025 * t, px_up((0, 3, 2, 2)[f])), pitch=-15 * t, roll=1.4 * s, maw=(0.3, 1.0, 1.0, 1.0)[f], hr=lerp(HR0, HI_R, t), hl=lerp(HL0, HI_L, t),
                 ax_r=(-0.50, -0.25, 0.85), pl_r=(0.3, -1.0, 0.2), ax_l=(0.50, -0.25, 0.85), pl_l=(-0.3, -1.0, 0.2), pole_r=(-1.0, 0.3, -0.3), pole_l=(1.0, 0.3, -0.3),
                 curl_r=(4, -8, -8, -8)[f], curl_l=(4, -8, -8, -8)[f], spl_r=1.0 + 0.35 * t, spl_l=1.0 + 0.35 * t,
                 sway=lags(lambda lg, q: (2 * s * (1 if q % 2 else -1), -2 * t * lg, (0, 2, s, -s)[f])), leaves=None if f == 0 else ("roar", f))
    elif f == 4:                    # both claws rake in and down
        C.update(b=(0.0, -0.01, px_up(-4)), pitch=16, maw=0.7, hr=np.array([-0.560, -0.480, 0.900]), hl=np.array([0.560, -0.480, 0.860]), ax_r=(0.35, -0.80, -0.20), pl_r=(0.3, 0.6, -0.8),
                 ax_l=(-0.35, -0.80, -0.20), pl_l=(-0.3, 0.6, -0.8), pole_r=(-1.0, 0.2, 0.3), pole_l=(1.0, 0.2, 0.3), curl_r=20, curl_l=20, sway=lags(lambda lg, q: (0, 3 * lg, -2)), leaves=("shake", 1))
    else:
        t = (1.0, 1.0, 0.4)[f - 5]
        s = (1, -1, 0)[f - 5]
        C.update(b=(0.0, 0.0, px_up(round(-8 * t))), pitch=22 * t, roll=0.8 * s, maw=0.4 * t, hr=lerp(HR0, (-0.260, -0.500, 0.620), t), hl=lerp(HL0, (0.260, -0.500, 0.580), t),
                 ax_r=(0.40, -0.60, -0.50), pl_r=(0.3, 0.8, 0.5), ax_l=(-0.40, -0.60, -0.50), pl_l=(-0.3, 0.8, 0.5), pole_r=(-1.0, 0.2, 0.2), pole_l=(1.0, 0.2, 0.2), curl_r=34 * t, curl_l=34 * t,
                 sway=lags(lambda lg, q: (s, 0, -1 if t == 1 else 0)), leaves=("shake", 2) if f == 5 else None)
    return C


def sap_at(p, V, S):
    """One part of the sapling: how high it stands (h), how thick (w), its crown (c), bent over (lean) or falling (deg)."""
    h, w, c, lean, deg = S["h"], S["w"], S["c"], S["lean"], S["deg"]
    bend = lambda Q: np.stack([Q[:, 0] + lean * Q[:, 2] ** 2, Q[:, 1], Q[:, 2]], 1)
    if "k" in p:
        c0 = SAPC[p["k"]]
        at = bend((c0 * (0.5 + 0.5 * w, 0.5 + 0.5 * w, h))[None])[0]
        Vr = at + (V - c0) * max(c, 1e-3)
        Vr[:, 2] += S.get("dip", 0.0) * (1 + p["k"] % 2)
    else:
        Vr = bend(V * (w, w, h if not p["name"].startswith("sap_root") else w))
    if deg:
        a = math.radians(deg)
        root = p["name"].startswith("sap_root")
        if not root:
            Vr = np.stack([Vr[:, 0] * math.cos(a) + Vr[:, 2] * math.sin(a), Vr[:, 1], np.maximum(Vr[:, 2] * math.cos(a) - Vr[:, 0] * math.sin(a), 0.012)], 1)
    return Vr


GROW_ = [(0.10, 0.45, 0.0), (0.34, 0.60, 0.10), (0.66, 0.75, 0.30), (1.08, 0.86, 0.62), (0.95, 0.95, 1.12), (1.03, 1.0, 0.96), (0.99, 1.0, 1.03), (1.0, 1.0, 1.0), (1.0, 1.0, 1.0)]
FALL_ = [(0, 0.10), (-7, -0.10), (14, 0.0), (44, 0.0), (76, 0.0), (86, 0.0), (86, 0.0)]


def clip_sap(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / 8
    S = dict(h=1.0, w=1.0, c=1.0, lean=0.0, deg=0.0)
    if anim == "grow":
        S["h"], S["w"], S["c"] = GROW_[f]
        S["lean"] = [0, 0.4, -0.3, 0.15, -0.10, 0.05, 0, 0, 0][f]
    elif anim == "idle":
        S["lean"] = 0.045 * math.sin(ph)
        S["dip"] = (0.0, 0.0, 0.0, 0.016, 0.016, 0.016, 0.0, 0.0)[f]
    else:
        S["deg"], S["lean"] = FALL_[f]
        S["c"] = [1, 1.05, 0.95, 0.92, 0.88, 0.85, 0.85][f]
    C["sapling"] = S
    C["sap"] = None if anim == "fall" or f < 3 and anim == "grow" else (f % 8) / 8.0 * 2 % 1.0
    return C


MAKE = dict(cage=(clip_cage, 9), sow=(clip_sow, 9), call=(clip_call, 8))


def channels(anim, f, view_deg):
    if anim in MAKE:
        return MAKE[anim][0](int(f))
    if anim.startswith("sap."):
        return clip_sap(anim[4:], int(f))
    return base_channels(anim, f, view_deg)


def draw(anim, i, deg, state):
    global MAW, SAP
    P = pose(anim, i, deg)
    MAW, SAP = P["C"]["maw"], P["C"].get("sap")
    if P["C"].get("sapling"):
        P["C"]["eyes"] = "off"
    img, state, _ = shade(cast(P["W"]), P, state)
    MAW, SAP = 0.0, None
    return img, state


def seat(deg):
    global AY
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min()) - (BOT_ROW - GROUND_ROW)


for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    seat(deg)
    if DO == "sapling":
        AY = GROUND_ROW - 0.5
        for clip, n in (("grow", 9), ("idle", 8), ("fall", 7)):
            if "--clips" in A_ and clip not in opt("--clips", "").split(","):
                continue
            state, imgs = None, []
            for _pass in range(2 if clip == "idle" else 1):
                imgs = []
                for f in range(n):
                    img, state = draw("sap." + clip, f, deg, state)
                    img = img[GROUND_ROW - 84:GROUND_ROW + 12, 120 - 64:120 + 64]
                    ys, xs = np.nonzero(img >= 0)
                    if min(xs.min(), ys.min(), 127 - xs.max(), 95 - ys.max()) < 1:
                        print(f"[sapling] WARNING {clip} {f}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
                    imgs.append(img)
            save_rgba(os.path.join(OUT_, f"sapling_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
            print(f"[sapling] {clip}: rows {min(np.nonzero(imgs[-1] >= 0)[0])}..{max(np.nonzero(imgs[-1] >= 0)[0])} ({time.time() - T0:.0f}s)", flush=True)
        break
    for clip in opt("--clips", "cage,sow,call").split(","):
        state, imgs = None, []
        for i in range(MAKE[clip][1]):
            img, state = draw(clip, i, deg, state)
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[moves] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        save_rgba(os.path.join(OUT_, f"elder_treant_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
        print(f"[moves] {dname} {clip} done ({time.time() - T0:.0f}s)", flush=True)
