"""The Eclipse Warden's big moves: extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P warden_moves.py -- [--suit whole|light|dark|both] [--dirs s,e] [--clips arrows,sky] [--ss 4]
  (cell 240, his ground point at (120, 192))
    arrows  Three Arrows, every mode: 0 the bow comes up, 1-2 full draw at the sky (in turn), 3 THE LOOSE,
            4 looks after them, 5 lowers it, 6 nearly the still
    sky     the eclipse, Hard and Elite: 0 his right hand comes up, 1-2 held to the sky (in turn), 3 HE CUTS DOWN
            with it, 4 it is down, 5 nearly the still
    part    Two Wardens, Elite: 0 drawn in, 1-2 thrown open, head back (in turn), 3 comes to, 4 nearly the still
    drink   the other one's light: 0 it hits him, 1-2 takes it in (in turn), 3 THE BOW UP, blazing, 4 lowers it
  blender ... -- --suit light --full     his ordinary clips in that suit: idle, walk, attack, death, walking shot
-> out/ (the moves), ../spire_warden/out_<suit>/ (the ordinary ones)"""
import os, sys
ME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ME)
from warden_suits import dress
SRC = os.path.join(ME, "..", "spire_warden", "eclipse_warden.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.join(ME, "out")
os.makedirs(OUT_, exist_ok=True)
SUIT = opt("--suit", "whole")
NAME = "eclipse_warden" + ("" if SUIT == "whole" else "_" + SUIT)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
src = dress(open(SRC, encoding="utf8").read(), SUIT)


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
cut('UNIT = "eclipse_warden"', f'UNIT = {NAME!r}')
if "--full" in A_:
    sys.argv = [sys.argv[0], "--", "--out", os.path.join(ME, "..", "spire_warden", "out_" + SUIT)] + (["--dirs", opt("--dirs", "")] if "--dirs" in A_ else [])
    exec(compile(src, SRC, "exec"), globals())
    sys.exit(0)
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--quick"]
src = src[:src.index("\ncells = {}\nKNEEL = ")]
cut("CELL = 160 ", "CELL = 240 ")
cut("BOT_ROW = CELL - 8 ", "BOT_ROW = CELL - 48 ")
exec(compile(src, SRC, "exec"), globals())
base_channels = channels
V3 = lambda *a: np.array(a, dtype=float)
HOLD_L = (HOLD_G, unitv(HOLD_U), unitv(HOLD_F))
NUM = ("p_yaw", "p_pitch", "p_roll", "yaw", "pitch", "roll", "h_yaw", "h_pitch", "h_roll", "flare", "part_", "ck_out")
TWO = ("b", "sway", "ck_sway")


def take(K_, t=1.0, **more):
    """The pose K_, taken only as far as t from the still."""
    C = base_pose()
    K_ = dict(K_, **more)
    for k_ in NUM:
        if k_ in K_:
            C[k_] = lerp(C[k_], K_[k_], t)
    for k_ in TWO:
        if k_ in K_:
            C[k_] = tuple(float(x) for x in lerp(C[k_], K_[k_], t))
    if "hl" in K_:                                   # the bow: grip, up, belly (the ground's space)
        g, u, f_ = K_["hl"]
        C["L_w"] = (lerp(HOLD_L[0], g, t), slerp(HOLD_L[1], u, t), slerp(HOLD_L[2], f_, t))
    if "hr" in K_:
        C["R_w"] = lerp(HOLD_R, K_["hr"], t)
    for k_ in ("bow", "eyes", "nock", "draw", "pole_r", "pole_l", "up", "h_up", "sho", "ck_flap", "flap", "ph", "pulse", "feet"):
        if k_ in K_:
            C[k_] = K_[k_]
    return C


# --- Three Arrows: he leans back and draws at the sky, past the side of his helm (over his face it hid him). The bow
# lies half across, so that its whole curve shows from the front as well as from the side.
UP_F = unitv(V3(0.03, -0.10, 0.99))
UP_U = orth((-0.80, 0.58, 0.10), UP_F)[0]
AT_SKY = dict(b=(0.0, 0.010, 0.0), pitch=-7.0, roll=-5.0, h_pitch=-26.0, yaw=-10.0, h_yaw=6.0, hl=(V3(0.185, -0.110, 1.350), UP_U, UP_F), pole_l=(1.0, 0.1, -0.2), pole_r=(-1.0, 0.25, 0.10),
              ck_sway=(0.0, 0.020), ck_out=0.010, eyes=3)
LET_GO = dict(AT_SKY, hr=V3(-0.360, 0.060, 0.800), pole_r=(-1.0, 0.5, -0.1))
ARROWS_ = [take(AT_SKY, 0.55, hr=V3(-0.060, -0.280, 0.900), bow=2, eyes=2), take(AT_SKY, nock=True, draw=1.0, bow=3), take(AT_SKY, nock=True, draw=1.0, bow=4, ck_out=0.020, sho=1),
           take(LET_GO, pitch=-12.0, bow=4, ck_sway=(0.0, -0.030), ck_out=0.040, up=1), take(LET_GO, pitch=-8.0, hr=V3(-0.400, -0.020, 0.620), bow=3, h_pitch=-34.0, ck_sway=(0.0, -0.010), ck_out=0.024),
           take(LET_GO, 0.55, bow=2, eyes=2), take(LET_GO, 0.18, bow=2, eyes=2)]

# --- the eclipse: his right hand to the sky, and he cuts the floor in two with it
TO_SKY = dict(pitch=-7.0, roll=3.0, h_pitch=-26.0, h_yaw=16.0, hr=V3(-0.265, -0.010, 1.320), pole_r=(-1.0, 0.2, 0.0), ck_out=0.030, ck_sway=(0.010, 0.010), bow=3, eyes=3)
CUT = dict(b=(0.0, -0.010, px_up(-3)), pitch=13.0, yaw=16.0, h_yaw=-14.0, h_pitch=-6.0, hr=V3(-0.090, -0.520, 0.640), pole_r=(-1.0, 0.1, 0.2), ck_sway=(0.0, 0.050), ck_out=0.050, flare=0.04, bow=4, eyes=3)
SKY_ = [take(TO_SKY, 0.55, bow=2, eyes=2), take(TO_SKY), take(TO_SKY, ck_out=0.044, sho=1, bow=4), take(CUT), take(CUT, 0.85, hr=V3(-0.200, -0.410, 0.460), ck_sway=(0.0, 0.030), bow=3), take(CUT, 0.25, hr=V3(-0.300, -0.300, 0.420), bow=2, eyes=2)]

# --- Two Wardens: he folds up, then it tears him open
IN = dict(b=(0.0, 0.0, px_up(-4)), pitch=17.0, h_pitch=14.0, hr=V3(-0.060, -0.275, 0.700), pole_r=(-1.0, 0.1, -0.3), hl=(V3(0.300, -0.300, 0.600), V3(0.10, -0.20, 0.97), HOLD_L[2]), ck_out=0.0, bow=3, eyes=3)
OPEN = dict(b=(0.0, 0.006, px_up(1)), pitch=-10.0, h_pitch=-28.0, h_yaw=14.0, hr=V3(-0.520, -0.070, 0.960), pole_r=(-0.6, 0.5, -0.8), hl=(V3(0.520, -0.120, 0.930), V3(0.16, -0.06, 0.98), HOLD_L[2]), pole_l=(0.6, 0.5, -0.8),
            ck_out=0.060, ck_sway=(0.0, 0.020), flare=0.05, bow=4, eyes=3)
PART_ = [take(IN), take(OPEN), take(OPEN, roll=1.6, ck_out=0.074, sho=1), take(OPEN, 0.5, bow=3), take(OPEN, 0.18, bow=2, eyes=2)]

# --- the light of the one who fell
HIT = dict(b=(0.0, 0.030, px_up(-2)), pitch=9.0, roll=-3.0, h_pitch=10.0, hr=V3(-0.110, -0.260, 0.770), pole_r=(-1.0, 0.1, -0.3), ck_sway=(0.0, -0.040), ck_out=0.030, bow=2, eyes=2)
DRINK = dict(b=(0.0, 0.0, 0.0), pitch=-8.0, h_pitch=-20.0, h_yaw=12.0, hr=V3(-0.430, -0.270, 0.700), pole_r=(-0.7, 0.6, -0.5), hl=(V3(0.440, -0.300, 0.680), V3(0.10, -0.10, 0.99), HOLD_L[2]), pole_l=(0.7, 0.6, -0.5),
             ck_out=0.040, ck_sway=(0.0, 0.014), flare=0.03, bow=3, eyes=3)
ALOFT = dict(b=(0.0, 0.0, px_up(1)), pitch=-6.0, roll=-2.0, h_pitch=-16.0, h_yaw=10.0, hl=(V3(0.225, -0.080, 1.275), V3(-0.10, -0.02, 1.0), HOLD_L[2]), pole_l=(1.0, 0.2, 0.1), hr=V3(-0.400, -0.120, 0.560), pole_r=(-1.0, 0.5, 0.0),
             ck_out=0.070, ck_sway=(0.0, 0.030), flare=0.05, bow=4, eyes=3)
DRINK_ = [take(HIT), take(DRINK), take(DRINK, ck_out=0.056, sho=1, bow=4), take(ALOFT), take(ALOFT, 0.35, bow=3)]
MAKE = dict(arrows=ARROWS_, sky=SKY_, part=PART_, drink=DRINK_)


def channels(anim, f, view_deg):
    if anim not in MAKE:
        return base_channels(anim, f, view_deg)
    C = dict(MAKE[anim][int(f)])
    C.update(anim=anim, f=int(f))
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
        MARK_ON[(deg, i_)] = mark_seen(mk_, P0) > {"rivet": 0.30, "star": STAR_MIN, "breath": 0.30}[mk_["kind"]]
    P0["first"] = True
    im0 = shade(cast(P0), P0)[0]
    was = os.path.join(HERE, "out" if SUIT == "whole" else "out_" + SUIT, f"{NAME}_{dname}.png")          # the same figure as the one in the game?
    print(f"[warden] {dname} against the still:", "nothing to compare" if not os.path.exists(was) else int((np.asarray(load_rgba(was)) != np.asarray(to_rgba(im0)[40:200, 40:200])).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        imgs = []
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            img = shade(cast(P), P)[0]
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[warden] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        save_rgba(os.path.join(OUT_, f"{NAME}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[warden] {dname} done ({time.time() - T1:.0f}s)", flush=True)
