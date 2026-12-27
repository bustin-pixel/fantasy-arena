"""The Forge Golem's big moves: extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P forge_moves.py -- [--dirs s,e] [--clips breath,pound] [--ss 4]
  (cell 240, his ground point at (120, 192))
    breath  Furnace Breath, every mode: 0 draws his arms in, 1-3 leans back, white behind the bars (2 and 3 in turn),
            4 the grate swings open, 5-6 THE FIRE (in turn), 7 it swings shut, 8 nearly the still
    pound   Molten Floor, Hard and Elite: 0 both fists come up, 1-2 held over his head (in turn), 3 THE BLOW,
            4-5 leans on them, his knuckles white (in turn), 6 heaves himself up, 7 nearly the still
    melt    Meltdown, Elite: 0 locks up, 1-4 shakes, fire out of every hole (these go round)
    boil    he goes off: 0 drawn in tight, 1-2 thrown wide open (in turn), 3 it leaves him
    cool    out: 0 sags, 1-2 hangs there, no light in him (in turn), 3 the fire takes again, 4 nearly the still
-> out/"""
import os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "forge_golem", "forge_golem.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.join(ME, "out")
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--quick"]
src = open(SRC, encoding="utf8").read()


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


src = src[:src.index("\ncells = {}\nGATE = ")]
cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
cut("CELL = 160 ", "CELL = 240 ")
cut("BOT_ROW = CELL - 8 ", "BOT_ROW = CELL - 48 ")
# the fire that comes straight at whoever stands there: out of the mouth, over the open grate
cut('for _t, _h in (("vA"', '''for _t, _k in (("mC", 1), ("mD", -1)):
    fire(_t, "Bb", [([(x * 0.6, _y + .08, z), (x * 0.9, _y - .10, z - .02), (x * 1.25 + _k * .03, _y - .30, z - .05), (x * 1.6 - _k * .03, _y - .48, z - .07), (x * 1.9 + _k * .05, _y - .64 - _k * d, z - .06)], r)
                    for x, z, r, d in ((-0.17, 0.60, 0.105, .05), (-0.06, 0.70, 0.120, -.05), (0.06, 0.58, 0.120, .04), (0.17, 0.68, 0.105, -.04), (0.0, 0.52, 0.110, -.02))])
for _t, _h in (("vA"''')
# with the grate down the fire lights him all the more
cut('if Lf and C["door"] < 0.2:', 'if Lf and C["dead"] == 0:')
exec(compile(src, SRC, "exec"), globals())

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
    o["yaw"] += 1.8 * shake
    for k_ in K_:
        if k_ not in STILL:
            o[k_] = K_[k_]
    return o


# --- Furnace Breath: he plants himself, sucks it in, and his grate comes down
FULL = dict(b=(-1, 0.045), pitch=-15, h=(0, 8, 0), hr=(-0.600, -0.060, 0.420), hl=(0.600, -0.030, 0.410), pole_r=(0.8, 0.9, -0.2), pole_l=(0.8, 0.9, -0.2), fire=5.0, vent=3, eyes=3, knu=3)
POUR = dict(b=(-4, -0.010), pitch=1, h=(0, -10, 0), hr=(-0.680, -0.120, 0.470), hl=(0.680, -0.090, 0.460), pole_r=(0.6, 0.9, -0.4), pole_l=(0.6, 0.9, -0.4), fire=5.0, vent=4, eyes=3, knu=3, door=0.72)
BREATH = [between(dict(FULL, fire=3.0, vent=2), 0.5), between(dict(FULL, fire=4.0), 1), between(FULL, 1, 1), between(FULL, 1, -1),
          between(dict(POUR, door=0.40, pitch=-5, show=("v1",)), 1), between(dict(POUR, show=("mC", "vA")), 1, 1), between(dict(POUR, b=(-5, -0.012), show=("mD", "vB")), 1, -1),
          between(dict(POUR, door=0.30, fire=2.6, vent=2, eyes=2, knu=2), 0.6), between(dict(POUR, door=0.0, fire=2.0, vent=1, eyes=2, knu=2), 0.25)]

# --- Molten Floor: both fists up, and down through the floor
UP = dict(b=(1, 0.030), pitch=-10, h=(0, 4, 0), hr=(-0.200, -0.120, 1.440), hl=(0.200, -0.120, 1.430), pole_r=(1.0, 0.0, 0.0), pole_l=(1.0, 0.0, 0.0), fire=3.4, vent=3, eyes=3, knu=3)
DOWN = dict(b=(-14, 0.030), pitch=21, h=(0, -16, 0), hr_w=(-0.215, -0.500, 0.150), hl_w=(0.215, -0.510, 0.150), ext=0.0, pole_r=(1.0, 0.6, 0.3), pole_l=(1.0, 0.6, 0.3), fire=4.0, vent=3, eyes=3, knu=3)
POUND = [between(dict(UP, hr=(-0.430, -0.430, 0.860), hl=(0.430, -0.430, 0.850), pole_r=(1.0, 0.5, -0.4), pole_l=(1.0, 0.5, -0.4), pitch=-3, fire=2.6, vent=2, knu=2), 1), between(UP, 1, 1), between(UP, 1, -1),
         dict(DOWN, show=("vA",)), dict(DOWN, b=(-15, 0.032), pitch=22, show=("v1",)), dict(DOWN, b=(-14, 0.032), pitch=22, yaw=1.5, vent=2),
         dict(b=(-7, 0.012), pitch=11, h=(0, -8, 0), hr=(-0.440, -0.470, 0.410), hl=(0.440, -0.450, 0.400), pole_r=(0.6, 0.8, 0.0), pole_l=(0.6, 0.8, 0.0), fire=2.6, vent=2, knu=2),
         between(dict(b=(-3, 0.004), pitch=5, hr=(-0.560, -0.330, 0.370), hl=(0.590, -0.230, 0.340), fire=2.2), 1)]

# --- Meltdown: he locks, his fists at his sides, and shakes harder and harder
LOCK = dict(b=(-5, 0.0), pitch=5, h=(0, -8, 0), hr=(-0.560, -0.290, 0.470), hl=(0.560, -0.270, 0.460), pole_r=(1.0, 0.7, -0.4), pole_l=(1.0, 0.7, -0.4), fire=5.0, vent=4, eyes=3, knu=3, back=3)
MELT = [between(dict(LOCK, fire=3.4, vent=3, back=2), 0.7), between(dict(LOCK, show=("vA",)), 1, 1), between(dict(LOCK, b=(-4, 0.0), show=("mA", "vB")), 1, -1),
        between(dict(LOCK, b=(-6, 0.0), show=("vA",)), 1, 0.4), between(dict(LOCK, show=("mB", "vB")), 1, -1.5)]
IN = dict(b=(-13, 0.0), pitch=20, h=(0, 14, 0), hr=(-0.330, -0.470, 0.470), hl=(0.330, -0.470, 0.460), pole_r=(1.0, 0.4, -0.2), pole_l=(1.0, 0.4, -0.2), fire=5.0, vent=4, eyes=3, knu=3, back=3)
OPEN = dict(b=(2, 0.030), pitch=-15, h=(0, -14, 0), hr=(-0.860, -0.150, 0.980), hl=(0.860, -0.130, 0.960), pole_r=(0.3, 0.7, -0.9), pole_l=(0.3, 0.7, -0.9), fire=5.0, vent=4, eyes=3, knu=3, back=3, door=0.55)
SAG = dict(b=(-13, 0.020), pitch=17, h=(0, 22, -4), roll=-2, hr_w=(-0.560, -0.330, 0.170), hl_w=(0.580, -0.270, 0.170), pole_r=(0.7, 0.7, 0.3), pole_l=(0.7, 0.7, 0.3), fire=0.6, vent=0, eyes=1, knu=0, back=0)
BOIL = [between(IN, 1), between(dict(OPEN, show=("mC", "mA", "vA")), 1, 1), between(dict(OPEN, show=("mD", "mB", "vB")), 1, -1), between(dict(OPEN, pitch=-4, door=0.35, fire=2.0, vent=1, eyes=2, knu=1, back=1), 0.6)]
COOL = [between(dict(IN, pitch=11, h=(0, 14, -2), hr=(-0.560, -0.280, 0.360), hl=(0.580, -0.230, 0.350), fire=1.2, vent=0, eyes=1, knu=1, back=1), 0.9), dict(SAG), dict(SAG, b=(-14, 0.020), pitch=18, h=(0, 24, -4)),
        between(dict(b=(-6, 0.01), pitch=9, h=(0, 6, 0), hr=(-0.590, -0.260, 0.340), hl=(0.590, -0.190, 0.330), fire=1.5, vent=1, eyes=2, knu=1, back=1), 1), between(dict(b=(-2, 0.0), pitch=3), 1)]
MAKE = dict(breath=BREATH, pound=POUND, melt=MELT, boil=BOIL, cool=COOL)


def channels(anim, f, view_deg):
    if anim not in MAKE:
        return base_channels(anim, f, view_deg)
    C = base_pose()
    spec_to(C, MAKE[anim][int(f)])
    C["floor"] = dict(pound=SLAM_FLOOR, cool=SLAM_FLOOR, breath=43, boil=43).get(anim, 2)          # (the fire may reach far below his feet)
    return C


T1 = time.time()
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    SINK[deg] = 0.0
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(deg, i_)] = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW) > {"rivet": 0.30, "glow": 0.16}[mk_["kind"]]
    P0["first"] = True
    im0 = shade(cast(P0), P0)[0]
    was = os.path.join(HERE, "out", f"forge_golem_{dname}.png")          # the same figure as the approved one?
    print(f"[forge] {dname} against the approved still:", "nothing to compare" if not os.path.exists(was) else int((np.asarray(load_rgba(was)) != np.asarray(to_rgba(im0)[40:200, 40:200])).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        imgs = []
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            img = shade(cast(P), P)[0]
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[forge] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        save_rgba(os.path.join(OUT_, f"forge_golem_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[forge] {dname} done ({time.time() - T1:.0f}s)", flush=True)
