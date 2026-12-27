"""The Penitent's moves, at the size the dungeon meets him (--big 1.5): extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P penitent_moves.py -- [--dirs s,e] [--clips call,fall] [--cell 176] [--out folder]
    call      0 lifts his chained hands, 1-2 head back, cries out to the sky (in turn), 3 BOTH FISTS DOWN
    feathers  0 the wings fold round him, 1-2 wrapped up, trembling (in turn), 3 THE WINGS BURST OPEN, 4 wide, leaning back, 5 draws in hands and wings
    pray      0 onto his knees, 1-2-3 kneeling, hands folded, head bowed (in turn), 4 looks up, arms apart
    guilt     0 both wrists drawn back, 1 THROWN FORWARD, 2-3 leans back and hauls on two chains (in turn), 4 nearly the still
    fall      0 crouches, wings up, 1 THE WINGS BEAT DOWN, 2 in the air, wings wide, 3 falling, wings swept back, 4 HITS THE FLOOR on one knee,
              wings flung wide, 5 stays down, 6 nearly the still
  The crook never leaves his right hand (while he prays it leans in the bend of that arm). No light, feathers or chains in the air are in the
  pictures: the game draws those. Round either wrist, under the sleeve, lie two turns of iron chain: they show only where the sleeve slides
  back off a lifted arm, and in `guilt` the game's chains start from them.
  His lowest point stands on the foot row in every frame, in the air too: the game lifts him.
  penitent_points.json: clip -> view -> frame -> hand_r, hand_l (the wrists, where the chain lies) and wing_r, wing_l (the tips), in pixels from
  the foot point (x to the right, y down).
-> out_rare/"""
import json, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "cathedral_penitent", "penitent.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.abspath(os.path.join(ME, opt("--out", "out_rare")))
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
M_CELL = int(opt("--cell", "176"))
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


# Spread wings are turned a little by the view, as they are in his ordinary pictures: from the side they lie further back, or they would be two sticks;
# in the diagonals the one that points at us or away from us comes forward.
TOWARDS = {(45, "l"), (315, "r"), (135, "r"), (225, "l")}
cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
# --- what only these clips show: the bare forearms with the chain round them, a left fist, the folded hands
cut('RAMPS = {  # shadow, base, light, lit, pale edge\n', '''RAMPS = {  # shadow, base, light, lit, pale edge
    "iron":   ("2a211f", "4a413c", "7d7468", "a89e90", "a89e90"),
    "ironD":  ("17110f", "17110f", "2a211f", "4a413c", "4a413c"),
    "knuck":  ("6d5a55",) * 5,
''')
cut('REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow\n', '''REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("iron", "iron", 1.7, -0.30, 0.25, 0.70, 0, False),
    ("ironD", "ironD", 1.6, -0.30, 0.40, 0.80, 0, False),
    ("knuck", "knuck", 1.6, 0, 9, 9, 0, False),
''')
cut('rig.freeze()\n', '''_loop = lambda z, r: [((r * math.cos(2 * math.pi * i / 16)) * U, (r * math.sin(2 * math.pi * i / 16)) * U, (z + 0.55 * math.sin(2 * math.pi * i / 16 + 0.6)) * U) for i in range(17)]
for _s in "rl":
    rig.part(f"wrist_{_s}", tube([(1.0 * U, 1.7 * U, 1.7 * U), (5.0 * U, 1.55 * U, 1.55 * U), (9.4 * U, 1.30 * U, 1.30 * U)], seg=12, sub=1), "skin", group=f"hand_{_s}", caster=False, center=axis_center)
    rig.part(f"chain_{_s}", merge(sweep(_loop(CH_Z - 0.95, 2.0), 0.86 * U, seg=6), sweep(_loop(CH_Z + 0.95, 1.9), 0.86 * U, seg=6)), "iron", group=f"hand_{_s}", caster=False,
             center=path_center(_loop(CH_Z - 0.95, 2.0), _loop(CH_Z + 0.95, 1.9)))
rig.part("fist_l", superellipsoid(3.6 * U, 3.6 * U, 3.8 * U, 0.8, 0.8, U=12, V=8, c=(0, 0, 0.8 * U)), "skin", group="hand_l", caster=False)
rig.part("folded", merge(*[tube([(z_ * U, a_ * U, b_ * U, c_ * _x * U, 0.0) for z_, a_, b_, c_ in ((-1.6, 0.9, 1.2, 1.3), (0.0, 1.4, 1.9, 1.3), (3.0, 1.4, 1.8, 1.25), (6.0, 1.0, 1.3, 0.95), (8.0, 0.5, 0.6, 0.6))], seg=12, sub=2) for _x in (-1, 1)]), "skin", group="hand_l", caster=False)
EXTRA = ("wrist_r", "wrist_l", "chain_r", "chain_l", "fist_l", "folded")
rig.freeze()
''')
cut('UA, FA = 8.8 * U, 9.2 * U\n', 'UA, FA = 8.8 * U, 9.2 * U\nCH_Z = 6.6                     # where the chain lies on the forearm\n')
cut('''    ma = (pidx == PN["mantle"]) & (reg == RI["mantle"])
''', '''    for ch_ in (PN["chain_r"], PN["chain_l"]):               # every other link stands on edge
        q_ = pidx == ch_
        reg[q_ & (np.sin(4.0 * np.arctan2(y, x) + np.where(r * U / C30 / U > CH_Z, 0.0, 1.6)) < -0.15)] = RI["ironD"]
    reg[(pidx == PN["folded"]) & (np.abs(x) < 0.30)] = RI["knuck"]
    ma = (pidx == PN["mantle"]) & (reg == RI["mantle"])
''')
cut('pole = BB[:3, :3] @ np.array([sg * 0.85, 0.35, -0.75])', 'pole = BB[:3, :3] @ np.array(C.get("pole", (0.85, 0.35, -0.75)), dtype=float) * (sg, 1, 1)')
# --- the pose: how much of the view's own turn the wings take, sleeves that slide back, what is shown, and no seating of its own
cut('FAR_SWEEP.get((deg, side), VIEW_SWEEP[deg]) * (1 - C["heap"])', '(FAR_SWEEP.get((deg, side), VIEW_SWEEP[deg]) * C.get("sweep", 1.0) + (C.get("side", 0.0) if deg in (90, 270) else -0.9 * C.get("side", 0.0) if (deg, side) in TOWARDS else 0.0)) * (1 - C["heap"])')
cut('    ts = np.linspace(0, 1, F_NT + 1)[:, None]\n', '    n_in = unitv(Rs @ (np.array(C["nin"], dtype=float) * m)) if "nin" in C else n\n    ts = np.linspace(0, 1, F_NT + 1)[:, None]\n')
cut('        p, L = f["p"], f["L"] * U * float(c["k"])\n', '        p, L = f["p"], f["L"] * U * float(c["k"]) * (C.get("long_in", 1.0) if f["kind"] == "sec" and not f.get("cov") else 1.0)\n')
cut('        M, E, Nn = B + D * L * 0.5 + n * 0.9 * U, B + D * L, n\n', '        M, E, Nn = B + D * L * 0.5 + n * 0.9 * U, B + D * L, unitv(lerp(n_in, n, min(1.0, 1.3 * p))) if f["kind"] == "sec" else n\n')
cut('''        if n[:4] == "bone":
            continue
''', '''        if n[:4] == "bone":
            continue
        show = C.get("show", ())
        if n in C.get("hide", ()) or (n in EXTRA and n not in show and not (n[:5] in ("wrist", "chain") and "bare" in show)) or (n == "hand_l" and ("fist_l" in show or "folded" in show)) or (n == "hand_r" and "folded" in show):
            W[p["sl"]] = xform(ROOT @ BB, np.array([0.0, 0.0, 30.0 * U]))
            continue
        if n in ("wrist_r", "wrist_l", "chain_r", "chain_l"):
            S_, E_, H_ = limbs[n[-1]]
            W[p["sl"]] = xform(ROOT @ T(E_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, (0.2, 0.1, -1))), V)
            continue
        if n == "folded":
            H_ = 0.5 * (limbs["r"][2] + limbs["l"][2])
            W[p["sl"]] = xform(ROOT @ T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), BB[:3, :3] @ np.array(C.get("fold_ax", (0, -0.30, 1.0))), (0, -1, 0))), V)
            continue
''')
cut('''(0, 0, -1) if C["G"] is None or f == 2 else (0.3, 0, 1))), V)
            elif s_ == "r":''', '''(0, 0, -1) if C["G"] is None or f == 2 else (0.3, 0, 1))), V * slid(C, s_, H_ - E_))
            elif s_ == "r" or n == "fist_l":''')
cut('''BB[:3, :3] @ np.array([0.0, 1.0, 0.1]))), V * C["hands"])''', '''BB[:3, :3] @ np.array(C.get("palm", (0.0, 1.0, 0.1)), dtype=float))), V * C["hands"])''')
cut('''    elif anim != "fall" or (BIG and f >= 14):''', '''    elif anim[:2] == "m_" and not C["stand"]:
        if C["kneel"] > 0:         # what hangs or leans lower in the picture than the kneeling body does ends on its row
            low = np.zeros(rig.nv, dtype=bool)
            for n_ in ("wing_l", "wing_r", "bone_l", "bone_r", "crook", "ferrule"):
                low[PARTS[PN[n_]]["sl"]] = True
            h_ = W @ UPV
            over = h_ - h_[~low].min()
            W[:, 2] -= np.where(low, np.minimum(over, 0.0), 0.0) / math.cos(ELEV)
    elif anim != "fall" or (BIG and f >= 14):''')
cut('''    return dict(W=W, C=C, deg=deg,''', '''    tip = lambda sd: W[PARTS[PN["wing_" + sd]]["sl"]][([f_["key"] for f_ in FE[sd]].index(("pri", 5)) + 1) * (F_NT + 1) * 3 - 2]
    return dict(wrists={s_: xform(ROOT, limbs[s_][1] + unitv(limbs[s_][2] - limbs[s_][1]) * CH_Z * U) for s_ in "rl"}, tips={s_: tip(s_) for s_ in "rl"},
                mouth=xform(HW, MOUTH), W=W, C=C, deg=deg,''')
cut('''HALO_AT = pt(0.0, 3.4, 55.4)
''', '''HALO_AT = pt(0.0, 3.4, 55.4)
MOUTH = pt(0.0, -5.8, 39.6)


def slid(C, s_, d):
    """The sleeve on a lifted arm falls back towards the elbow."""
    k = C.get("cuff_" + s_, 1.0 - 0.56 * max(0.0, float(unitv(d)[2])) if "stand" in C else 1.0)
    return np.array([1.0 - 0.30 * (1 - k), 1.0 - 0.45 * (1 - k), k])
''')
cut('''    # ---- the outline, the light by its depth, the halo
''', '''    if C.get("cry") and float(P["fwd"] @ VIEW) > 0.30:      # the open mouth
        mx, my = cam.project(P["mouth"])
        mx, my = int(math.floor(mx)), int(math.floor(my))
        rows = ((0, 1), (-1, 2), (-1, 2), (-1, 2), (0, 1)) if C["cry"] == 2 else ((0, 1), (-1, 2), (-1, 2), (0, 1))
        hole = {(mx + dx_, my + dy_) for dy_, w_ in enumerate(rows) for dx_ in range(*w_)}
        for x_, y_ in hole | {(x_ + a_, y_ + b_) for x_, y_ in hole for a_, b_ in N4}:
            if solid[y_, x_] and reg[y_, x_] in DARK_R and img[y_, x_] != C_EYE:
                img[y_, x_] = C_OUT if (x_, y_) in hole else rig.ci("6d5a55")
    # ---- the outline, the light by its depth, the halo
''')
src = src[:src.index("\nfor dname, deg in ([] if ENTER_ONLY else DIRS):")]
sys.argv = [sys.argv[0], "--", "--big", "1.5", "--ss", opt("--ss", "4")]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels

# ---------------------------------------------------------------------------------------------- the poses --
# Written as the model is: x (+ = his left), y (- = ahead), rows above the floor, in its own pixels. wp(n) = n whole pixels of the picture.


def held(hand, ax, g):
    """The crook held with this much of the shaft under the fist, the fist there."""
    a = unitv(ax)
    return dict(p=(hand[0] - a[0] * g, hand[1] - a[1] * g, hand[2] - a[2] * g * C30), ax=tuple(a), g=g)


W_COCOON = cfg(A=(9.8, -4.6, 6.0), H=(-7.2, -8.8, -3.0), din=(0.05, 0.30, -1.0), dwr=(0.06, -0.08, -1.0), dtip=(-0.22, -0.10, -1.0), n=(0.72, -0.69, 0.0), k=0.87, w=2.1)
W_WIDE = cfg(A=(14.5, 5.0, 9.5), H=(12.5, 3.6, 5.0), din=(0.22, 0.16, -1.0), dwr=(0.66, 0.20, -0.80), dtip=(1.0, 0.24, 0.16), n=(-0.24, 1.0, 0.10), k=0.92, w=1.25)
W_WIDE2 = cfg(W_WIDE, A=(14.5, 6.0, 8.5), H=(12.5, 5.0, 3.4), dwr=(0.70, 0.28, -0.76), dtip=(1.0, 0.32, 0.02))
W_CRY = cfg(A=(12.6, 4.0, 12.0), H=(9.0, 1.2, -1.0), din=(0.36, 0.14, -1.0), dwr=(0.62, 0.12, -0.85), dtip=(0.86, 0.06, -0.50), n=(-0.2, 1.0, 0.0), k=0.92, w=1.12)
W_JOLT = cfg(A=(13.0, 6.0, 11.5), H=(10.5, 5.0, 8.0), din=(0.55, 0.30, -0.80), dwr=(1.0, 0.36, 0.10), dtip=(0.80, 0.24, 0.72), n=(-0.25, 1.0, 0.10), k=0.88, w=1.25)
W_BEAT = cfg(A=(13.0, 6.0, 4.0), H=(10.0, 4.0, -4.6), din=(0.30, 0.16, -1.0), dwr=(0.66, 0.20, -0.72), dtip=(0.92, 0.16, -0.36), n=(-0.20, 1.0, 0.1), k=0.90, w=1.2)
W_BACK = cfg(A=(9.5, 6.0, 10.0), H=(7.0, 5.0, 9.0), din=(0.95, 0.45, 0.10), dwr=(0.72, 0.40, 0.80), dtip=(0.30, 0.30, 1.0), n=(-0.1, 1.0, -0.1), k=0.90, w=1.2)
W_RISE = cfg(W_UP, A=(10.5, 4.0, 11.0), H=(7.5, 3.0, 8.6), din=(1.0, 0.36, 0.0), dwr=(0.86, 0.30, 0.66), dtip=(0.34, 0.12, 1.0), n=(-0.2, 1.0, 0.0), k=0.86, w=1.2)
W_LAND = cfg(A=(14.5, 5.0, 8.0), H=(12.5, 3.6, 5.0), din=(0.24, 0.20, -1.0), dwr=(0.74, 0.24, -0.62), dtip=(1.0, 0.24, 0.34), n=(-0.24, 1.0, 0.10), k=0.90, w=1.25)
W_DROOP = cfg(A=(12.6, 7.0, 8.0), H=(9.5, 3.0, -4.0), din=(0.36, 0.24, -1.0), dwr=(0.66, 0.20, -0.72), dtip=(0.92, 0.14, -0.38), k=0.84, w=1.2)
both = lambda w: dict(wl=w, wr=w)
FEET = lambda y=0.0, w=0.0: ((2.9 + w, -5.4 + y, 0.0, 10.0), (-2.9 - w, -5.4 + y, 0.0, -10.0))

CALL_ = [
    dict(b=(0, 0, 0), pitch=-2, h=(0, 2, 0), ck=held((-12.6, -9.0, 36.0), (0.01, 0.02, 1.0), 30.0), lh=("b", (9.6, -9.6, 36.0)), palm=(0.2, 1.0, 0.0), show=("bare",), cuff_l=0.90, cuff_r=0.90, **both(mix(W_REST, W_CRY, 0.35)), run=1),
    dict(b=(0, 0.6, wp(1)), pitch=-11, h=(0, -26, 0), ck=held((-15.0, 0.6, 48.6), (-0.05, 0.02, 1.0), 33.0), lh=("w", (15.4, 0.8, 49.4)), palm=(0.0, 1.0, 0.1), show=("bare",), **both(W_CRY), light=1, run=2, cry=1, flut=(0.2, 0.6)),
    dict(b=(0, 0.6, wp(1)), pitch=-11, h=(0, -26, 0), ck=held((-15.0, 0.6, 48.6 + wp(1)), (-0.05, 0.02, 1.0), 33.0), lh=("w", (15.4, 0.8, 49.4 + wp(1))), palm=(0.0, 1.0, 0.1), show=("bare",),
         **both(cfg(W_CRY, A=(12.6, 4.0, 13.0), H=(9.0, 1.2, -0.4))), light=1, run=4, cry=2, flut=(0.2, 1.6)),
    dict(b=(0, -1.0, -8), pitch=32, h=(0, 20, 0), ck=dict(p=(-13.0, -12.0, 0.0), ax=(-0.05, 0.07, 1.0), g=17.0), lh=("w", (11.4, -14.4, 10.5)), show=("fist_l",), cuff_l=0.92, cuff_r=0.92, **both(W_JOLT), sweep=0.0, side=26, sway=(0.0, 0.6), flare=0.10, knee=(1.6, 1.6), flut=(0.5, 3.0), run=6),
]
FEATHERS_ = [
    dict(b=(0, 0, 0), pitch=6, h=(0, 14, 0), ck=dict(p=(-9.4, -8.6, 0.0), ax=(0.02, 0.02, 1.0), g=30.0), lh=("b", (0.6, -7.2, 31.0)), **both(mix(W_REST, W_COCOON, 0.55)), sweep=0.5, run=1),
    dict(b=(0, 0, wp(-3)), pitch=11, h=(0, 20, 0), ck=dict(p=(-5.0, -7.4, 0.0), ax=(-0.05, 0.02, 1.0), g=29.5), lh=("b", (0.8, -7.0, 31.0)), pole=(-0.25, 0.10, -1.0), nin=(0.10, 1.0, 0.0), long_in=1.35, hide=("hand_r", "hand_l", "fore_r", "fore_l"), **both(W_COCOON), sweep=0.0, flare=-0.04, run=2),
    dict(b=(0, 0, wp(-3)), pitch=11, h=(0, 20, 0), ck=dict(p=(-5.0, -7.4, 0.0), ax=(-0.05, 0.02, 1.0), g=29.5), lh=("b", (0.8, -7.0, 31.0)), pole=(-0.25, 0.10, -1.0), nin=(0.10, 1.0, 0.0), long_in=1.35, hide=("hand_r", "hand_l", "fore_r", "fore_l"), **both(cfg(W_COCOON, A=(10.6, -4.6, 6.8))), sweep=0.0, flare=-0.04, run=4),
    dict(b=(0, 0.6, wp(1)), pitch=-9, h=(0, -14, 0), ck=held((-17.4, -1.6, 37.0), (-0.16, 0.03, 1.0), 30.0), lh=("w", (19.0, 0.4, 40.0)), palm=(0.0, 1.0, 0.2), show=("bare",), cuff_l=0.58, cuff_r=0.58, **both(W_WIDE), sweep=0.0, side=26, flare=0.12, flut=(0.6, 2.0), run=5, light=2),
    dict(b=(0, 1.6, 0), pitch=-15, h=(0, -18, 0), ck=held((-16.8, -0.8, 35.4), (-0.20, 0.07, 1.0), 30.0), lh=("w", (18.4, 1.2, 38.0)), palm=(0.0, 1.0, 0.2), show=("bare",), cuff_l=0.62, cuff_r=0.62, **both(W_WIDE2), sweep=0.0, side=26, flare=0.06, flut=(0.4, 3.0), run=6),
    dict(b=(0, 0, -1), pitch=8, h=(0, 14, 0), ck=dict(p=(-11.0, -9.4, 0.0), ax=(0.03, 0.03, 1.0), g=30.0), lh=("b", (2.4, -8.6, 31.6)), **both(cfg(A=(12.4, 1.6, 9.0), H=(6.0, -4.0, -7.4), din=(0.26, 0.02, -1.0), dwr=(0.26, -0.18, -1.0), dtip=(0.20, -0.36, -1.0), n=(-0.1, 1.0, 0.0), w=1.1)), sweep=0.6, run=7),
]
KNEEL = dict(kneel=1.0, h=(0, 22, 0), rh=("b", (-0.5, -11.4, 30.6)), lh=("b", (0.5, -11.4, 30.6)), show=("folded",), ck=dict(p=(-10.6, -14.0, 0.0), ax=(0.03, 0.42, 1.0), g=27.0), stand=False)
W_KNEEL = cfg(A=(11.6, 5.0, 10.0), H=(6.6, 1.8, -7.6), din=(0.22, 0.18, -1.0), dwr=(0.32, 0.20, -1.0), dtip=(0.46, 0.16, -1.0), k=0.80, w=1.15)
PRAY_ = [
    dict(b=(0, 0.6, -7), pitch=10, h=(0, 14, 0), kneel=0.6, ck=dict(p=(-12.2, -10.0, 0.0), ax=(0.02, 0.05, 1.0), g=26.0), lh=("b", (1.4, -8.4, 30.6)), **both(mix(W_REST, W_KNEEL, 0.6)), run=0, stand=False),
    dict(KNEEL, b=(0, 1.0, -12), pitch=13, **both(W_KNEEL), run=0.0),
    dict(KNEEL, b=(0, 1.0, -12 + wp(1)), pitch=13, **both(cfg(W_KNEEL, A=(11.2, 5.2, 8.6))), run=8 / 3.0),
    dict(KNEEL, b=(0, 1.0, -12 + wp(1)), pitch=13, **both(cfg(W_KNEEL, A=(11.4, 5.2, 9.2), H=(5.8, 1.8, -9.2))), run=16 / 3.0),
    dict(b=(0, 1.2, -11), pitch=-5, h=(0, -14, 0), kneel=1.0, ck=held((-14.4, -8.0, 29.0), (-0.07, 0.03, 1.0), 29.0), lh=("w", (17.4, -4.4, 31.6)), palm=(0.0, 0.5, -1.0), show=("bare",), cuff_l=0.60, cuff_r=0.75, **both(mix(W_KNEEL, W_CRY, 0.6)), run=7, light=2, stand=False),
]
GUILT_ = [
    dict(b=(0, 0.6, -2), pitch=3, h=(0, 6, 0), ck=held((-13.8, 2.0, 27.0), (-0.02, -0.16, 1.0), 30.0), lh=("w", (13.8, 2.4, 27.4)), show=("fist_l", "bare"), cuff_l=0.60, cuff_r=0.60, **both(cfg(mix(W_REST, W_CRY, 0.45), A=(11.7, 9.0, 12.0), H=(7.7, 3.4, -5.3))), knee=(1.2, 1.2), run=1),
    dict(b=(0, -2.6, -4), pitch=25, h=(0, 4, 0), ck=held((-9.4, -22.4, 33.0), (-0.02, -0.20, 1.0), 24.0), lh=("w", (9.4, -22.8, 33.4)), show=("fist_l", "bare"), cuff_l=0.48, cuff_r=0.48, **both(W_JOLT), sweep=0.0, side=26, sway=(0.0, 1.4), flare=0.10, knee=(2.2, 0.8), flut=(0.5, 1.4), run=3),
    dict(b=(0, 3.4, -5), pitch=-20, h=(0, -2, 0), ck=held((-6.6, -11.6, 27.6), (-0.10, 0.30, 1.0), 26.0), lh=("w", (6.6, -12.0, 28.0)), show=("fist_l", "bare"), cuff_l=0.52, cuff_r=0.52, **both(W_CRY), sway=(0.0, -1.6), flare=0.05, feet=FEET(-3.4, 0.6), knee=(2.6, 2.6), flut=(0.2, 2.0), run=4),
    dict(b=(0, 4.0, -5 - wp(1)), pitch=-20, h=(0, -2, 0), ck=held((-6.6, -10.8, 27.6 - wp(1)), (-0.10, 0.30, 1.0), 26.0), lh=("w", (6.6, -11.2, 28.0 - wp(1))), show=("fist_l", "bare"), cuff_l=0.52, cuff_r=0.52, **both(cfg(W_CRY, A=(12.6, 4.0, 11.0), H=(9.0, 1.2, -1.8))), sway=(0.0, -1.6), flare=0.05, feet=FEET(-3.4, 0.6),
         knee=(2.6, 2.6), flut=(0.2, 3.0), run=6),
    dict(b=(0, 0.4, -1), pitch=3, h=(0, 11, 0), ck=dict(CK0), lh=("b", (3.4, -8.0, 29.0)), **both(mix(W_REST, W_CRY, 0.16)), run=7),
]
FALL_ = [
    dict(b=(0, 0.4, -9), pitch=20, h=(0, 14, 0), kneel=0.25, ck=dict(p=(-12.4, -9.4, 0.0), ax=(0.0, 0.04, 1.0), g=23.0), lh=("w", (11.0, -7.0, 17.0)), show=("fist_l",), **both(W_RISE), sweep=0.0, side=26, knee=(2.4, 2.4), run=1),
    dict(b=(0, 0, 1), pitch=3, h=(0, -8, 0), ck=held((-14.0, -6.0, 30.0), (-0.05, 0.06, 1.0), 28.0), lh=("w", (14.0, -3.0, 24.0)), palm=(-0.6, 0.6, 0.3), **both(W_BEAT), sweep=0.0, side=26, feet=((2.4, -1.0, -3.2, 6.0), (-2.4, 0.6, -2.0, -6.0)), footang=-52.0, sway=(0.0, 1.2), flare=-0.05, flut=(0.5, 1.0), run=2, stand=False),
    dict(b=(0, 0, 1), pitch=-5, h=(0, 2, 0), ck=held((-16.0, -6.0, 38.0), (-0.12, 0.04, 1.0), 28.0), lh=("w", (18.0, -1.0, 38.0)), palm=(0.0, 1.0, 0.2), show=("bare",), cuff_l=0.60, cuff_r=0.60, **both(W_WIDE), sweep=0.0, side=26, feet=((2.4, -1.6, -3.2, 6.0), (-2.4, 0.2, -1.8, -6.0)), footang=-52.0,
         sway=(0.0, 0.6), flare=0.05, flut=(0.7, 2.0), run=3, stand=False),
    dict(b=(0, 0, 1), pitch=12, h=(0, 16, 0), ck=held((-14.6, -8.0, 36.0), (-0.14, -0.10, 1.0), 27.0), lh=("w", (15.0, -8.0, 43.0)), palm=(0.0, 1.0, 0.0), show=("bare",), **both(W_BACK), sweep=0.0, side=18, feet=((2.6, -4.6, -1.0, 8.0), (-2.6, -1.0, -2.6, -8.0)), footang=-30.0, sway=(0.0, 1.0),
         flare=0.16, lift=2.2, flut=(1.0, 3.4), run=4, stand=False),
    dict(b=(0, 1.0, -13), pitch=30, h=(0, 12, 0), kneel=0.85, ck=dict(p=(-14.6, -10.0, 0.0), ax=(-0.10, 0.02, 1.0), g=20.0), lh=("w", (9.4, -14.6, 2.2)), show=(), cuff_l=0.9, **both(W_LAND), sweep=0.0, side=26, knee=(4.6, 0.0), flare=0.14, flut=(0.6, 4.4), feet=((4.4, -10.4, 0.0, 12.0), (-3.0, 4.0, 0.0, -10.0)), run=5, stand=False),
    dict(b=(0, 1.0, -13), pitch=34, h=(0, 24, 0), kneel=0.85, ck=dict(p=(-14.4, -10.0, 0.0), ax=(-0.08, 0.02, 1.0), g=19.4), lh=("w", (9.4, -14.6, 2.2)), show=(), cuff_l=0.9, **both(W_DROOP), sweep=0.3, side=14.0, knee=(4.6, 0.0), flare=0.05, feet=((4.4, -10.4, 0.0, 12.0), (-3.0, 4.0, 0.0, -10.0)), run=6, stand=False),
    dict(b=(0, 0.4, -2), pitch=7, h=(0, 12, 0), ck=dict(CK0, g=28.0), lh=("b", (3.0, -7.8, 28.6)), **both(mix(W_REST, W_HALF, 0.4)), knee=(1.0, 0.0), run=7),
]
MAKE = {"call": CALL_, "feathers": FEATHERS_, "pray": PRAY_, "guilt": GUILT_, "fall": FALL_}
LOOP = {"call": (1, 2), "feathers": (1, 2), "pray": (1, 2, 3), "guilt": (2, 3), "fall": ()}


def channels(anim, f, deg=0):
    if anim[:2] != "m_":
        return base_channels(anim, f, deg)
    C = base_pose()
    C.update(stand=True)
    C.update({k: (dict(v) if isinstance(v, dict) else v) for k, v in MAKE[anim[2:]][int(f)].items()})
    if deg == 270 and anim == "m_call" and f in (1, 2):      # seen from his left the lifted hand stands beside the face, not before it
        C["lh"] = ("w", (11.0, 14.0, 51.0 + (wp(1) if f == 2 else 0.0)))
    return C


def steady(imgs, lp):
    """A speck of ember (or of the pale robe between two feathers) that only one frame of a loop has would wink: it takes the colour round it."""
    for marks, most in (([rig.ci(c_) for c_ in ("7a3420", "b4532a", "e08a44")], 9), ([rig.ci(c_) for c_ in ("f4eee2", "cfc6b8", "a89e90")], 3)):
        for _again in range(3):
            for i in lp:
                im = imgs[i]
                here = np.isin(im, marks)
                seen = np.zeros_like(here)
                for y0, x0 in np.argwhere(here):
                    if seen[y0, x0]:
                        continue
                    spot, todo = [], [(y0, x0)]
                    seen[y0, x0] = True
                    while todo:
                        y_, x_ = todo.pop()
                        spot.append((y_, x_))
                        for a_ in (-1, 0, 1):
                            for b_ in (-1, 0, 1):
                                if here[y_ + a_, x_ + b_] and not seen[y_ + a_, x_ + b_]:
                                    seen[y_ + a_, x_ + b_] = True
                                    todo.append((y_ + a_, x_ + b_))
                    if len(spot) > most or all(any(np.isin(imgs[j][y_ - 2:y_ + 3, x_ - 2:x_ + 3], marks).any() for y_, x_ in spot) for j in lp if j != i):
                        continue
                    near = [int(im[y_ + a_, x_ + b_]) for y_, x_ in spot for a_ in (-1, 0, 1) for b_ in (-1, 0, 1)]
                    near = [c_ for c_ in near if c_ >= 0 and c_ not in marks and c_ != C_OUT]
                    if near:
                        for y_, x_ in spot:
                            im[y_, x_] = max(sorted(set(near)), key=near.count)


def load_rgba(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.flipud((np.array(im.pixels[:]).reshape(h, w, 4) * 255 + 0.5).astype(np.uint8))
    bpy.data.images.remove(im)
    return a


# Every frame is cast in a larger cell with the figure higher up, then moved in whole pixels until its lowest point stands on the foot row.
ROOM = 40
T1 = time.time()
points, air = {}, {}
FOOT = M_CELL - 8
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    seat(deg)
    small = cam
    st = None
    for _p in range(2):
        for f in range(FRAMES):
            P = pose("idle", f, deg)
            im, st, _r = paint(rig.cast(P["W"], cam, decals), P, st)
            if f == 0:
                still = im
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in his ordinary pictures?
    if os.path.exists(was):
        print(f"[{UNIT}] {dname} against the still:", int((load_rgba(was) != to_rgba(still, PAL)).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        n, lp = len(MAKE[clip]), LOOP[clip]
        bufs, imgs, sts, down = {}, {}, {}, {}
        for i in range(n):
            cam = small
            P = pose("m_" + clip, i, deg)
            cam = Cam(small.s, small.ay - small.cell + M_CELL + ROOM, M_CELL + 2 * ROOM)      # the foot row lies ROOM + ROOM above the bottom edge
            bufs[i] = (rig.cast(P["W"], cam, decals), P)
        for i in [i for i in range(n) if not lp or i < lp[0]] + list(lp) * 2 + [i for i in range(n) if lp and i > lp[-1]]:
            before = sts.get(lp[lp.index(i) - 1]) if i in lp else None      # only the ones that take turns lean on each other
            imgs[i], sts[i], _r = paint(bufs[i][0], bufs[i][1], before)
        steady(imgs, lp)
        for i in range(n):
            ys, xs = np.nonzero(imgs[i] >= 0)
            down[i] = FOOT + ROOM - int(ys.max())
        for i in lp:
            if down[i] != down[lp[0]]:
                print(f"[{UNIT}] WARNING {dname} {clip} {i}: the loop's frames stand {down[i] - down[lp[0]]} apart")
            down[i] = down[lp[0]]
        out = []
        for i in range(n):
            im = shifted(imgs[i], down[i], 0, -1)[ROOM:ROOM + M_CELL, ROOM:ROOM + M_CELL]
            lost = int((imgs[i] >= 0).sum()) - int((im >= 0).sum())
            ys, xs = np.nonzero(im >= 0)
            air[f"{dname} {clip} {i}"] = (int(xs.min()), int(M_CELL - 1 - xs.max()), int(ys.min()), int(ys.max()) - FOOT, lost, down[i])
            q = lambda p: [int(round(float(v))) for v in cam.project(p) - np.array([cam.ax, FOOT + ROOM - down[i]])]
            P = bufs[i][1]
            points.setdefault(clip, {}).setdefault(dname, []).append(dict(hand_r=q(P["wrists"]["r"]), hand_l=q(P["wrists"]["l"]), wing_r=q(P["tips"]["r"]), wing_l=q(P["tips"]["l"])))
            out.append(to_rgba(im, PAL))
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate(out, 1))
    cam = small
    print(f"[{UNIT}] {dname} done ({time.time() - T1:.0f}s)", flush=True)
for k, v in air.items():
    if min(v[:3]) < 3 or v[3] != 0 or v[4]:
        print(f"[{UNIT}] WARNING {k}: left {v[0]} right {v[1]} top {v[2]} lowest {v[3]:+d} lost {v[4]}")
if "--say" in A_:
    print("moved down:", " ".join(f"{k.replace(' ', '/')}:{v[5]}" for k, v in air.items()))
for k_, what in enumerate(("left", "right", "above")):
    w_ = min(air, key=lambda n: air[n][k_])
    print(f"[{UNIT}] cell {M_CELL}, foot point ({M_CELL // 2}, {FOOT}); least room {what}: {air[w_][k_]} ({w_})")
if len(WANT) == 8 and "--clips" not in A_:
    json.dump(points, open(os.path.join(OUT_, f"{UNIT}_points.json"), "w"), separators=(",", ":"))
