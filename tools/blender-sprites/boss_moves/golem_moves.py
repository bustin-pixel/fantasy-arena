"""The Rune Golem's big moves: extra clips, what he looks like with plates burst off him, and the pieces that lie about,
all made from the approved model, which is only read here.
  blender -b --factory-startup -P golem_moves.py -- --plates 3|2|1|0 --do moves|own|pieces [--dirs s,e] [--clips slam,crack] [--ss 4]
  --plates     how many he still wears. They go in this order: the cap of his right shoulder, the cap of his left one, the
               great slab on his chest with the two on his back. Where one is gone the light in him shows.
  --do moves   (cell 240, his ground point at (120, 192))
    slam    Rune Slam, every mode: 0 both fists come up, 1-3 held over his head (these go round), 4 THE BLOW, 5 held,
            6 heaves himself up, 7 nearly the still
    crack   a plate bursts, every mode: 0 flinches, 1-3 hunched over it while the cracks in it burn (2 and 3 in turn),
            4 it is off: thrown wide open, 5 held, 6 settles
    call    Reforge, Elite: 0 his arms open, 1-3 raised, everything in him blazing (these go round), 4 hauls it all in,
            5 it strikes home, 6 settles
  --do own     his own files again (cell 160), without the plates, by the approved script's own hand
  --do pieces  rune_plate_<0-2>_idle (4 steps of light, cell 72, ground point (36, 52)) and _fly (8 turns, its middle at (36, 36))
-> out/"""
import math, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "rune_golem", "rune_golem.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
DO, ON = opt("--do", "moves"), int(opt("--plates", "3"))
OUT_ = os.path.join(ME, "out")
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
NAME = "rune_golem" + ("" if ON == 3 else f"_plates{ON}")
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--no-gif"]
if DO == "own":
    sys.argv += ["--out", os.path.join(OUT_, f"golem{ON}_" + "_".join(WANT)), "--dirs", ",".join(WANT)]
src = open(SRC, encoding="utf8").read()


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
cut('UNIT = "rune_golem"', f'UNIT = "{NAME}"')
if DO != "own":
    src = src[:src.index("\ncells, solids, pelvis_x")]
    cut("CELL = 160 ", "CELL = 240 ")
    cut("BOT_ROW = CELL - 8 ", "BOT_ROW = CELL - 48 ")
# ---- the plates, and what is under them
PLATES_ = [("plate", "spine1", "spine2"), ("cap_l",), ("cap_r",)]          # what the third, the second, the first to go is made of
GONE = [n for i, g in enumerate(PLATES_) if i >= ON for n in g]
BURN = PLATES_[ON - 1] if ON else ()
RAW = ""
if "cap_r" in GONE:
    RAW += 'hot("sho_r", (0.0, -0.15, 1.0), "sho", ((-0.75, -0.55), (-0.25, -0.15), (0.10, 0.25), (0.70, 0.50)), ((-0.25, -0.15), (-0.55, 0.55)), ((0.10, 0.25), (0.45, -0.60)))\n'
if "cap_l" in GONE:
    RAW += 'hot("sho_l", (0.0, -0.15, 1.0), "sho", ((-0.70, 0.45), (-0.20, 0.10), (0.20, -0.25), (0.75, -0.45)), ((-0.20, 0.10), (-0.45, -0.60)), ((0.20, -0.25), (0.50, 0.55)))\n'
if "plate" in GONE:
    RAW += '''rune("chest", (0, -1, 0.05), "heart", 0.200, 0.230, "chest", "big", (0.0, -0.045))
hot("chest", (0, -1, 0.05), "chest", ((-0.42, 0.10), (-0.62, 0.30), (-0.88, 0.25)), ((0.42, 0.05), (0.60, -0.20), (0.90, -0.10)), ((0.20, 0.42), (0.40, 0.65), (0.42, 0.90)), ((-0.20, -0.55), (-0.45, -0.75)))
hot("chest", (0, 1, 0.05), "back", ((0.0, 0.75), (0.10, 0.35), (-0.10, 0.0), (0.05, -0.55)), ((0.10, 0.35), (0.45, 0.50)), ((-0.10, 0.0), (-0.50, -0.20)))
'''
for n_ in ("q0_a", "q1_a", "q2_a") if DO == "pieces" else BURN:
    for w_ in ((0, -1, 0.1), (0, 1, 0.1), (-1, 0, 0.1), (1, 0, 0.1), (0, 0, 1)):
        RAW += f'hot("{n_}", {w_}, "burn", ((-0.85, -0.50), (-0.35, -0.10), (0.05, -0.30), (0.40, 0.20), (0.90, 0.35)), ((-0.35, -0.10), (-0.50, 0.75)), ((0.05, -0.30), (0.25, -0.90)), ((0.40, 0.20), (0.25, 0.85)))\n'
cut('for _sx in (-1, 1):                            # the eyes', f'''

def hot(name, want, key, *lines):
    """Light in a crack: strokes from -1 to 1 across and up a face of a block, as far as the face goes."""
    q = face_of(name, want)
    if q["n"] @ (M_BODY[PARTS[PN[name]]["m"]][:3, :3].T @ unitv(want)) < 0.5:
        return
    u, v = face_axes(name, q)
    L = np.array(q["loop"]) - q["c"]
    a, b = 0.86 * np.abs(L @ u).max(), 0.86 * np.abs(L @ v).max()
    MARKS.append(dict(part=PN[name], kind="hot", key=key, n=q["n"], c=q["c"], face=q["id"],
                      lines=[[q["c"] + u * (x * a) + v * (y * b) for x, y in ln] for ln in lines]))


{RAW}
for _sx in (-1, 1):                            # the eyes''')
cut('    "roots": [[(0, 1)', '    "heart": [[(0, 1.0), (0.80, 0.30), (0.55, -0.60), (0, -1.0), (-0.55, -0.60), (-0.80, 0.30), (0, 1.0)], [(0, 0.45), (0, -0.40)], [(0.25, 0.10), (-0.25, -0.05)]],\n    "roots": [[(0, 1)')
cut('''        elif kind == "rivet":
''', '''        elif kind == "hot":
            lv_ = C["lev"].get(mk["key"], 0)
            if mk["key"] == "burn" and lv_ == 0:
                continue
            heart, body, wall = LIT[lv_]
            pts = [q for ln in lines for a, b in zip(ln[:-1], ln[1:]) for q in thin(a, b)]
            for x, y in pts:
                for dx, dy in ((1, 0), (0, 1)) + (((-1, 0), (0, -1)) if lv_ == 3 else ()):
                    put(x + dx, y + dy, body if lv_ > 1 else wall)
            for x, y in pts:
                put(x, y, heart)
        elif kind == "rivet":
''')
# whoever has gone is a point inside the chest: unseen, and casting nothing
cut("    shift = np.zeros(3)\n", f'''    for p in PARTS:
        if p["name"] in GONE_ or not hp and p["m"].startswith("Q"):
            W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT @ M["Bc"], CEN["Bc"][None])[0]
    shift = np.zeros(3)
''')
cut("PARTS = []       # dict", f"GONE_ = {tuple(GONE)!r}\nPARTS = []       # dict")
# ---- the pieces a plate breaks into: a slab and what broke off it, each by itself about its own middle
if DO == "pieces":
    BLOCKS = """
block("q0_a", "Q0", (0.360, 0.300, 0.150), (0.0, 0.0, 0.0), 201, bias=0.05, chip=0.20, turn=rot("y", -16.0), corner=0.6)
block("q0_b", "Q0", (0.150, 0.150, 0.110), (0.150, -0.130, -0.050), 202, chip=0.20, turn=rot("z", 25.0))
block("q1_a", "Q1", (0.280, 0.260, 0.230), (0.0, 0.0, 0.0), 203, bias=0.05, chip=0.24, turn=rot("x", 14.0), top=(0.70, 0.74), corner=0.6)
block("q1_b", "Q1", (0.140, 0.130, 0.100), (-0.180, -0.080, -0.060), 204, chip=0.20, turn=rot("z", -20.0))
block("q2_a", "Q2", (0.250, 0.340, 0.150), (0.020, 0.0, 0.0), 205, bias=0.05, chip=0.20, turn=rot("x", -20.0) @ rot("z", 30.0), corner=0.6)
block("q2_b", "Q2", (0.160, 0.130, 0.140), (-0.130, -0.110, -0.030), 206, chip=0.20, turn=rot("y", 18.0))
"""
    cut('\nPN = {p["name"]: i', BLOCKS + '\nPN = {p["name"]: i')
    cut('M = {"B": B, "P": Pm, "H": H}', 'M = {"B": B, "P": Pm, "H": H, "Q0": np.eye(4), "Q1": np.eye(4), "Q2": np.eye(4)}')
globals_ = globals()
if DO == "own":
    exec(compile(src, SRC, "exec"), globals_)
    sys.exit(0)
if DO == "pieces":
    exec(compile(src, SRC, "exec"), globals_)
    AY = GROUND_ROW = 192
    P0 = pose("idle", 0, 0)
    STILL_M[0] = P0["M"]
    P0["first"] = True
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(0, i_)] = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW) > 0.30
    for v in range(3):
        mine = [p for p in PARTS if p["m"] == f"Q{v}"]

        def picture_of(Rm, up_, level, st):
            """The piece turned by Rm, its middle up_ above the floor; everything else is a point inside it."""
            Vs = [p["V"] @ Rm.T for p in mine]
            z = -min(V_[:, 2].min() for V_ in Vs) if up_ is None else up_
            W = np.zeros((NV_ALL, 3)) + (0.0, 0.0, z)
            for p, V_ in zip(mine, Vs):
                W[p["off"]:p["off"] + len(V_)] = V_ + (0.0, 0.0, z)
            P = pose("idle", 0, 0)
            P["C"]["lev"] = dict(lev(0), burn=level)
            P["M"] = dict({k_: T((0, 0, z)) for k_ in P["M"]}, **{f"Q{v}": T((0, 0, z)) @ R4(Rm)})
            P["W"], P["fx"] = W, []
            img, st_, _ = shade(cast(W), P, st)
            return img, st_
        still, st = picture_of(np.eye(3), None, 2, None)
        idle = [picture_of(np.eye(3), None, l_, st)[0][GROUND_ROW - 52:GROUND_ROW + 20, 84:156] for l_ in (1, 2, 3, 2)]
        fly = [picture_of(rot("y", 45.0 * k_) @ rot("x", 45.0 * k_ + 20), 0.5, 3, None)[0] for k_ in range(8)]
        mid = int(round(GROUND_ROW - 0.5 * S_PX * math.cos(ELEV)))
        fly = [im[mid - 36:mid + 36, 84:156] for im in fly]
        for nm_, ims in (("idle", idle), ("fly", fly)):
            for im in ims:
                ys, xs = np.nonzero(im >= 0)
                if min(xs.min(), ys.min(), 71 - xs.max(), 71 - ys.max()) < 1:
                    print("[golem] WARNING", v, nm_, xs.min(), xs.max(), ys.min(), ys.max())
            save_rgba(os.path.join(OUT_, f"rune_plate_{v}_{nm_}.png"), np.concatenate([to_rgba(im) for im in ims], 1))
    print("[golem] the pieces are done", flush=True)
    sys.exit(0)
exec(compile(src, SRC, "exec"), globals_)

base_channels = channels
STILL = dict(b=(0, 0.0), pitch=0, yaw=0, roll=0, h=(0, 0, 0), hr=HR0, hl=HL0)


def between(K_, t, shake=0):
    """The pose K_, taken only as far as t from the still; shake -1, 0, 1: it trembles."""
    o = {}
    for k_, v0 in STILL.items():
        v = K_.get(k_, v0)
        o[k_] = tuple(np.asarray(v0, dtype=float) * (1 - t) + np.asarray(v, dtype=float) * t) if np.ndim(v0) else v0 * (1 - t) + v * t
    o["b"] = (round(o["b"][0]), o["b"][1])
    o["roll"] += 1.3 * shake
    o["yaw"] += 1.6 * shake
    for k_ in ("pole_r", "pole_l", "lev", "dust", "dust_at", "hr_w", "hl_w"):
        if k_ in K_:
            o[k_] = K_[k_]
    return o


UP = dict(b=(1, 0.030), pitch=-13, h=(0, 6, 0), hr=(-0.175, -0.110, 1.370), hl=(0.180, -0.110, 1.355), pole_r=(1.0, 0.1, 0.0), pole_l=(1.0, 0.1, 0.0), lev=lev(3))
BLOW = dict(b=(-13, 0.020), pitch=23, h=(0, -16, 0), hr_w=(-0.180, -0.520, 0.150), hl_w=(0.170, -0.540, 0.150), pole_r=(1.0, 0.6, 0.3), pole_l=(1.0, 0.6, 0.3),
            dust_at=(0.0, -0.530), lev=lev(3))
SLAM = [between(dict(b=(-3, 0.015), pitch=-2, hr=(-0.330, -0.430, 0.860), hl=(0.340, -0.430, 0.840), pole_r=(1.0, 0.5, -0.4), pole_l=(1.0, 0.5, -0.4), lev=lev(2, 2, 3, 3)), 1),
        between(UP, 1), between(UP, 1, 1), between(UP, 1, -1),
        dict(BLOW, dust=1), dict(BLOW, b=(-14, 0.022), pitch=24, dust=2),
        dict(b=(-7, 0.010), pitch=13, h=(0, -8, 0), hr=(-0.300, -0.460, 0.420), hl=(0.300, -0.450, 0.410), pole_r=(0.6, 0.8, 0.0), pole_l=(0.6, 0.8, 0.0), dust=3, dust_at=(0.0, -0.530), lev=lev(2)),
        between(dict(b=(-3, 0.004), pitch=5, hr=(-0.420, -0.390, 0.390), hl=(0.430, -0.330, 0.380), lev=lev(2)), 1)]

HUG = dict(b=(-7, 0.0), pitch=15, h=(0, 10, 0), hr=(-0.230, -0.430, 0.600), hl=(0.230, -0.450, 0.560), pole_r=(1.0, 0.4, -0.3), pole_l=(1.0, 0.4, -0.3))
WIDE = dict(b=(2, 0.025), pitch=-14, h=(0, -12, 0), hr=(-0.860, -0.120, 0.760), hl=(0.830, -0.120, 0.720), pole_r=(0.4, 0.9, -0.3), pole_l=(0.4, 0.9, -0.3))
if BURN == ("cap_r",):          # his fist on the shoulder it is about
    HUG.update(h=(-22, 8, -6), hl=(-0.120, -0.440, 0.780), yaw=-6, roll=3)
elif BURN == ("cap_l",):
    HUG.update(h=(22, 8, 6), hr=(0.120, -0.440, 0.790), yaw=6, roll=-3)
burn = lambda n, *a: dict(lev(*a), burn=n)
CRACK = [between(dict(HUG, lev=burn(1, 1, 2)), 0.5), between(dict(HUG, lev=burn(2, 1, 1)), 1), between(dict(HUG, lev=burn(3, 1, 1)), 1, 1), between(dict(HUG, lev=burn(2, 1, 1)), 1, -1),
         between(dict(WIDE, lev=lev(3)), 1), between(dict(WIDE, b=(0, 0.02), lev=lev(3)), 0.92), between(dict(WIDE, lev=lev(2)), 0.4)]

RAISED = dict(b=(1, 0.030), pitch=-12, h=(0, -8, 0), hr=(-0.690, -0.200, 1.150), hl=(0.680, -0.200, 1.130), pole_r=(0.5, 0.6, -0.8), pole_l=(0.5, 0.6, -0.8), lev=lev(3))
HOME = dict(b=(-7, 0.0), pitch=14, h=(0, 6, 0), hr=(-0.170, -0.460, 0.760), hl=(0.170, -0.480, 0.660), pole_r=(1.0, 0.4, -0.2), pole_l=(1.0, 0.4, -0.2), lev=lev(3))
CALL = [between(dict(RAISED, lev=lev(2)), 0.5), between(RAISED, 1), between(RAISED, 1, 1), between(RAISED, 1, -1), between(HOME, 1), between(dict(HOME, b=(-10, 0.0), pitch=17), 1, 1), between(dict(HOME, lev=lev(2)), 0.4)]
MAKE = dict(slam=SLAM, crack=CRACK, call=CALL)


def channels(anim, f, view_deg):
    if anim not in MAKE:
        return base_channels(anim, f, view_deg)
    C = base_pose()
    spec_to(C, MAKE[anim][int(f)])
    C["floor"] = SLAM_FLOOR if anim == "slam" else 2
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
        nv = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW)
        MARK_ON[(deg, i_)] = nv > {"crack": 0.35, "eye": 0.20, "rivet": 0.30, "hot": 0.24}.get(mk_["kind"], 0.24)
    P0["first"] = True
    im0, st0, _ = shade(cast(P0["W"]), P0, None)
    if ON == 3:                 # the same figure as the approved one?
        was = load_rgba(os.path.join(HERE, "out", f"rune_golem_{dname}.png")) if os.path.exists(os.path.join(HERE, "out", f"rune_golem_{dname}.png")) else None
        now_ = to_rgba(im0)[40:200, 40:200]
        print(f"[golem] {dname} against the approved still:", "nothing to compare" if was is None else int((np.asarray(was) != np.asarray(now_)).any(-1).sum()), "pixels off")
    for clip in opt("--clips", "slam,crack,call").split(","):
        imgs = []
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            img = shade(cast(P["W"]), P, st0)[0]
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[golem] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        save_rgba(os.path.join(OUT_, f"{NAME}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[golem] {NAME} {dname} done ({time.time() - T1:.0f}s)", flush=True)
