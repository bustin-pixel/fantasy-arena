"""Seraphiel's big moves: extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P seraph_moves.py -- [--dirs s,e] [--clips judge,pray] [--ss 4] [--out folder]
  (cell 240, his ground point at (120, 192))
    judge  Judgement, every mode: 0 the staff comes up, 1-2 held to the sky, his hand on the one he means (in turn),
           3 the hand shuts, 4 THE STAFF COMES DOWN, 5 it stands, 6 nearly the still
    pray   his prayer: 0 he sinks, 1-2 on one knee, both hands on the staff, wings round him (in turn),
           3 HEARD: up, wings wide, 4 nearly the still
    reel   the prayer is broken: 0 IT THROWS HIM BACK, 1-2 bent over, he holds on to his staff (in turn), 3 comes to
    choir  Hard and Elite: 0 arms low, 1-2 arms and wings wide, head back (in turn), 3 HE LIFTS THEM OUT, 4 nearly the still
    fly    Last Flight, Elite: 0 he crouches, 1 deeper, wings up, 2 THEY COME DOWN and he is off the floor, 3-6 one beat of
           the wings, the staff held down (a loop), 7 he drops, 8 THE CRASH, 9-10 dazed (in turn), 11 gets up
-> out/"""
import os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "cathedral_seraphiel", "fallen_seraph.py")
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
cut('if C["anim"] == "death" and f >= 3:  ', 'if C.get("knelt") or (C["anim"] == "death" and f >= 3):  ')
src = src[:src.index("\ncells, sink_cells = {}, {}\n")]
cut("\nCELL = CELL0\n", "\nCELL = 240\n")
cut("BOT_ROW = CELL - 8 ", "BOT_ROW = CELL - 48 ")
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--quick"]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels
V3 = lambda *a: np.array(a, dtype=float)
NUM = ("p_yaw", "p_pitch", "p_roll", "yaw", "pitch", "roll", "h_yaw", "h_pitch", "h_roll", "flare", "w_open", "w_sweep", "w_raise", "w_lean", "w_tip", "hot")
TWO = ("b", "sway", "tail")
STAND = (ST_G, ST_U, ST_F, ST_GRIP)


def staff(g, u, f_, hold=None):
    """Hand, which way it points, which way the crook turns, how far up it he holds it (None: its foot is on the floor)."""
    g = V3(*g)
    U_, F_ = orth(V3(*u), V3(*f_))
    return (g, U_, F_, float(g[2] / U_[2]) if hold is None else hold)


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
    if "st" in K_:
        s_ = K_["st"]
        C["st"] = (lerp(STAND[0], s_[0], t), slerp(STAND[1], s_[1], t), slerp(STAND[2], s_[2], t), float(lerp(STAND[3], s_[3], t)))
    if "L" in K_:
        C["L"] = lerp(REST_L, V3(*K_["L"]), t)
    for k_ in ("L_w", "pole_r", "pole_l", "feet", "knee_r", "knee_l", "eyes", "orb", "up", "h_up", "sho", "halo_up", "flap", "ph", "pulse", "wave", "flash", "glow", "knelt", "crackle", "settle"):
        if k_ in K_:
            C[k_] = K_[k_]
    return C


# --- Judgement
SKYWARD = dict(b=(0.0, 0.010, 0.0), pitch=-6.0, yaw=6.0, h_yaw=-6.0, h_pitch=-3.0, st=staff((-0.300, -0.130, 1.090), (-0.05, 0.02, 1.0), (-0.95, 0.24, 0.0), 0.62), L=(0.330, -0.330, 0.790), pole_l=(0.8, 0.4, -0.6),
               w_open=0.34, w_sweep=30.0, w_raise=14.0, flare=0.02, sway=(0.0, 0.014), eyes=3, orb=4, flash=2, glow=1.0, hot=0.34)
DOWN_HE_STRIKES = dict(b=(0.0, -0.014, px_up(-3)), pitch=11.0, yaw=-7.0, h_yaw=6.0, h_pitch=-2.0, st=staff((-0.205, -0.330, 0.700), (0.02, -0.06, 1.0), (-0.20, -0.95, 0.0)), L=(0.400, -0.160, 0.620),
                       w_open=0.20, w_sweep=16.0, w_raise=-10.0, w_tip=-6.0, flare=0.07, sway=(0.0, -0.030), tail=(0.0, 9.0), eyes=3, orb=4, flash=3, glow=1.0, hot=0.60)
JUDGE_ = [take(SKYWARD, 0.55, flash=0, orb=3), take(SKYWARD), take(SKYWARD, hot=0.5, flash=3, w_open=0.40, w_raise=17.0, sway=(0.004, 0.020), sho=1), take(SKYWARD, L=(0.300, -0.235, 0.680), w_open=0.46, w_raise=20.0, flash=3, hot=0.55, pitch=-8.0),
          take(DOWN_HE_STRIKES), take(DOWN_HE_STRIKES, 0.8, flash=1, flare=0.04, hot=0.35, w_open=0.12), take(DOWN_HE_STRIKES, 0.25, flash=0, orb=2, eyes=2, hot=0.1)]

# --- his prayer: on his right knee, both hands on the staff before him, the wings drawn round him
ONE_KNEE = ((0.110, -0.200, 0.0, 6.0, 0.0), (-0.100, 0.270, 0.0, 4.0, 58.0))
KNELT = dict(settle=1.0, b=(0.0, 0.040, -0.262), feet=ONE_KNEE, knee_r=(-0.08, -1.0, -0.55), knee_l=(0.14, -1.0, 0.30), pitch=9.0, h_pitch=20.0, st=staff((-0.030, -0.385, 0.560), (0.0, -0.02, 1.0), (-0.95, 0.24, 0.0)), L_w=V3(0.010, -0.385, 0.650),
             pole_r=(-1.0, 0.2, -0.4), pole_l=(1.0, 0.2, -0.4), w_open=-0.34, w_sweep=2.0, w_raise=-6.0, sway=(0.0, 0.010), eyes=0, orb=3, hot=-0.10)
HEARD = dict(b=(0.0, 0.0, px_up(2)), pitch=-7.0, h_pitch=-14.0, st=staff((-0.420, -0.110, 0.860), (-0.12, 0.0, 1.0), (-0.95, 0.24, 0.0), 0.68), L=(0.450, -0.130, 0.830), pole_l=(0.6, 0.6, -0.6), w_open=0.92, w_sweep=20.0, w_raise=12.0, w_tip=4.0,
             flare=0.06, sway=(0.0, 0.020), eyes=3, orb=4, flash=2, glow=1.0, hot=0.45, up=1)
PRAY_ = [take(KNELT, 0.5, feet=((0.108, -0.150, 0.0, 6.0, 0.0), (-0.106, 0.120, 0.0, 4.0, 40.0)), L_w=None, L=(0.170, -0.300, 0.700), knelt=False, eyes=2), take(KNELT, knelt=True), take(KNELT, knelt=True, h_pitch=22.0, w_open=-0.30, orb=4, sho=1, hot=0.06),
         take(HEARD), take(HEARD, 0.22, flash=0, orb=2, eyes=2, up=0)]

# --- broken
THROWN = dict(b=(0.0, 0.052, px_up(-2)), pitch=-15.0, roll=4.0, yaw=12.0, h_pitch=-24.0, h_yaw=-8.0, st=staff((-0.440, -0.040, 0.820), (-0.34, 0.12, 1.0), (-0.95, 0.24, 0.0), 0.68), L=(0.480, -0.060, 0.860), pole_l=(0.5, 0.7, -0.6),
              w_open=0.66, w_sweep=12.0, w_raise=20.0, w_tip=12.0, flare=0.07, sway=(0.0, -0.050), tail=(6.0, -10.0), eyes=3, orb=1, hot=-0.3, halo_up=3, crackle=1.6)
BENT = dict(b=(0.020, 0.010, px_up(-6)), pitch=25.0, roll=-5.0, yaw=-8.0, h_pitch=18.0, h_roll=6.0, st=staff((-0.270, -0.330, 0.650), (0.12, 0.06, 1.0), (-0.95, 0.24, 0.0)), L=(0.250, -0.230, 0.440), w_open=-0.30, w_sweep=34.0, w_raise=-20.0, w_tip=-14.0,
            flare=0.02, sway=(0.010, 0.020), eyes=0, orb=1, hot=-0.35, halo_up=-1, crackle=0.9)
REEL_ = [take(THROWN), take(BENT), take(BENT, roll=-1.0, h_roll=-6.0, h_yaw=8.0, sway=(-0.008, 0.016), sho=-1), take(BENT, 0.42, eyes=2, orb=2, crackle=0.3)]

# --- Choir
LOW = dict(b=(0.0, 0.004, px_up(-3)), pitch=13.0, h_pitch=12.0, st=staff((-0.400, -0.180, 0.600), (-0.10, -0.06, 1.0), (-0.95, 0.24, 0.0)), L=(0.360, -0.240, 0.480), w_open=-0.16, w_sweep=30.0, eyes=2, orb=3, hot=0.1)
WIDE = dict(b=(0.0, 0.010, 0.0), pitch=-8.0, h_pitch=-20.0, st=staff((-0.480, -0.150, 0.830), (-0.26, -0.02, 1.0), (-0.95, 0.10, -0.2), 0.70), L=(0.500, -0.150, 0.790), pole_l=(0.5, 0.6, -0.7), pole_r=(-0.5, 0.6, -0.7), w_open=0.95, w_sweep=16.0, w_raise=4.0,
            flare=0.03, sway=(0.0, 0.014), eyes=3, orb=4, flash=1, glow=0.7, hot=0.38)
LIFT = dict(b=(0.0, 0.0, px_up(2)), pitch=-10.0, h_pitch=-16.0, st=staff((-0.420, -0.180, 1.060), (-0.16, 0.02, 1.0), (-0.95, 0.10, -0.2), 0.66), L=(0.440, -0.180, 1.020), pole_l=(0.7, 0.6, -0.4), pole_r=(-0.7, 0.6, -0.4), w_open=0.78, w_sweep=20.0, w_raise=26.0,
            w_tip=6.0, flare=0.06, sway=(0.0, 0.026), eyes=3, orb=4, flash=3, glow=1.0, hot=0.6)
CHOIR_ = [take(LOW), take(WIDE), take(WIDE, w_raise=9.0, hot=0.5, flash=2, sho=1), take(LIFT), take(LIFT, 0.22, flash=0, orb=2, eyes=2)]

# --- Last Flight
CROUCH = dict(settle=1.0, b=(0.0, 0.020, -0.130), feet=((0.118, -0.110, 0.0, 10.0, 0.0), (-0.118, -0.060, 0.0, -10.0, 0.0)), pitch=20.0, h_pitch=-12.0, st=staff((-0.400, -0.160, 0.640), (-0.06, -0.14, 1.0), (-0.95, 0.24, 0.0)), L=(0.360, -0.110, 0.470), w_open=0.30, w_sweep=30.0,
              w_raise=26.0, w_tip=6.0, eyes=3, orb=3, hot=0.2)
HANG = ((0.052, 0.020, 0.0, 6.0, 62.0), (-0.052, 0.065, 0.0, -6.0, 62.0))
POUR = staff((-0.205, -0.330, 0.640), (0.10, -0.50, -0.80), (-0.90, -0.30, 0.10), 0.74)      # head down: the light runs out of it
AIR = dict(b=(0.0, 0.0, 0.092), feet=HANG, pitch=15.0, h_pitch=-3.0, yaw=-6.0, h_yaw=5.0, st=POUR, L=(0.400, -0.130, 0.640), pole_l=(0.6, 0.6, -0.6), flare=-0.08, sway=(0.0, 0.050), tail=(0.0, -9.0), eyes=3, orb=4, flash=2, glow=1.0, hot=0.45)
DROP = dict(b=(0.0, 0.0, 0.092), feet=HANG, pitch=28.0, h_pitch=-14.0, st=staff((-0.120, -0.340, 0.560), (0.05, -0.16, -0.98), (-0.90, -0.30, 0.10), 0.74), L_w=V3(0.030, -0.330, 0.700), w_open=0.42, w_sweep=62.0, w_raise=46.0, w_tip=20.0, flare=-0.10, sway=(0.0, 0.070),
            tail=(0.0, -20.0), eyes=3, orb=4, flash=3, glow=1.0, hot=0.7)
CRASHED = dict(settle=1.0, b=(0.0, 0.020, -0.300), feet=ONE_KNEE, knee_r=(-0.08, -1.0, -0.55), knee_l=(0.14, -1.0, 0.30), knelt=True, pitch=38.0, h_pitch=10.0, st=staff((-0.250, -0.400, 0.400), (0.10, -0.10, 1.0), (-0.95, 0.24, 0.0)), L_w=V3(0.270, -0.420, 0.070), pole_l=(1.0, 0.2, 0.4),
               w_open=1.0, w_sweep=20.0, w_raise=-24.0, w_tip=-14.0, flare=0.05, eyes=3, orb=4, flash=3, glow=1.0, hot=0.7)
DAZED = dict(CRASHED, b=(0.010, 0.040, -0.290), pitch=24.0, roll=-5.0, h_pitch=22.0, h_roll=8.0, h_yaw=-6.0, st=staff((-0.230, -0.370, 0.480), (0.10, 0.02, 1.0), (-0.95, 0.24, 0.0)), L_w=None, L=(0.240, -0.260, 0.420), pole_l=None, w_open=0.30, w_sweep=34.0, w_raise=-30.0, w_tip=-20.0,
             flare=0.0, eyes=0, orb=1, flash=0, glow=0.0, hot=-0.35, crackle=0.9)
BEAT = [(0.95, 8.0, 40.0, 10.0, 0), (1.0, 6.0, 14.0, -8.0, 1), (0.96, 2.0, -16.0, -18.0, 1), (0.70, 20.0, 6.0, 16.0, 0)]             # open, sweep, raise, tip, how the body bobs against it
FLY_ = [take(CROUCH, 0.55, feet=FEET0), take(CROUCH, w_open=0.90, w_raise=42.0, w_tip=12.0, b=(0.0, 0.020, -0.170), pitch=24.0, hot=0.4, feet=CROUCH["feet"]),
        take(AIR, w_open=0.95, w_sweep=0.0, w_raise=-22.0, w_tip=-18.0, pitch=2.0, h_pitch=-16.0, st=staff((-0.430, -0.130, 0.860), (-0.18, 0.0, 1.0), (-0.95, 0.24, 0.0), 0.68), flash=1, sway=(0.0, 0.020))]
FLY_ += [take(AIR, w_open=o_, w_sweep=sw_, w_raise=r_, w_tip=ti_, sho=sh_, sway=(0.0, 0.044 + 0.010 * i_ % 0.03), hot=(0.40, 0.55, 0.50, 0.40)[i_]) for i_, (o_, sw_, r_, ti_, sh_) in enumerate(BEAT)]
FLY_ += [take(DROP), take(CRASHED), take(DAZED), take(DAZED, roll=1.0, h_roll=-7.0, h_yaw=8.0, sho=-1), take(CROUCH, 0.8, w_open=0.0, w_raise=0.0, orb=2, eyes=2, hot=0.0, feet=CROUCH["feet"])]
MAKE = dict(judge=JUDGE_, pray=PRAY_, reel=REEL_, choir=CHOIR_, fly=FLY_)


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
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][SEATV] @ UPV).min())
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    P0["first"] = True
    im0 = shade(cast(P0), P0)[0]
    was = os.path.join(HERE, "out", f"{UNIT}_{dname}.png")          # the same figure as the one in the game?
    print(f"[seraph] {dname} against the still:", int((np.asarray(load_rgba(was)) != np.asarray(to_rgba(im0)[40:200, 40:200])).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        imgs = []
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            img = shade(cast(P), P)[0]
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[seraph] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[seraph] {dname} done ({time.time() - T1:.0f}s)", flush=True)
