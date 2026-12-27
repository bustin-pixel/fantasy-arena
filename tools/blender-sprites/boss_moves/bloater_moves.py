"""The Bloater's three big moves: extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P bloater_moves.py -- [--dirs s,e] [--clips flop,feast,swell] [--ss 4]
  flop   Belly Flop, every mode: 0 bends his knees, 1-2 down low and trembling (the wind-up is held on these), 3 off the
         ground, 4 in the air, spread out, 5 coming down on his front, 6 SPLAT, 7 the belly rebounds, 8 pushes himself up, 9 nearly up
  feast  Hard: 0 bends down, 1-2 his hand on the Bloatling (held on these; the real one is still there), 3 swings it up,
         4-5 dangles it over his open mouth, 6 stuffs it in, 7-8 chews, 9 swallows, 10 the belly fuller
  swell  Elite, when he falls: 0 staggers, 1-4 fills up, the splits gape, 5-8 so full that he trembles (held on these);
         then the death clip goes on from its burst
The height of the leap is not in the pictures: the game lifts him. -> out/bloater_<dir>_<clip>.png, one cell of 240 a frame,
his ground point at (120, 192)."""
import math, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "bloater", "bloater.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
CLIPS = opt("--clips", "flop,feast,swell").split(",")
sys.argv = [sys.argv[0], "--", "--unit", "bloater", "--ss", opt("--ss", "4")]
src = open(SRC, encoding="utf8").read()


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


src = src[:src.index("\ncells, refs, bodyrows")]
cut("CELL = 160 if BOSS else 80", "CELL = 240 if BOSS else 80")
cut("    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)\n", "    if not FREE: W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)\n")
cut('"foot_l", "burst", "pool"]', '"foot_l", "burst", "pool", "morsel"]')
# the Bloatling in his hand: the same flesh, a ball with nubs and a gaping mouth
cut('PN = {p["name"]: i for i, p in enumerate(PARTS)}\n', '''part("morsel", merge(superellipsoid(0.36, 0.34, 0.33, U=20, V=12), superellipsoid(0.10, 0.12, 0.12, U=10, V=6, c=(-0.09, -0.02, -0.17)),
     superellipsoid(0.10, 0.12, 0.12, U=10, V=6, c=(0.09, -0.02, -0.17)), superellipsoid(0.12, 0.09, 0.09, U=10, V=6, c=(-0.19, -0.02, 0.0)),
     superellipsoid(0.12, 0.09, 0.09, U=10, V=6, c=(0.19, -0.02, 0.0))), "taut", group="morsel", m="morsel")
part("morsel_mouth", superellipsoid(0.15, 0.05, 0.065, U=12, V=8, c=(0.0, -0.155, 0.045)), "socket", group="morsel", m="morsel", caster=False)
PN = {p["name"]: i for i, p in enumerate(PARTS)}
''')
cut("    # ---- legs\n", '''    mo = C.get("morsel")
    if mo is None:
        M["morsel"] = B @ T(HIDE) @ tiny
    else:
        at = xform(H, MOUTH_AT) if mo[0] == "mouth" else reach["r"]
        M["morsel"] = T(at + np.array(mo[1])) @ R4(ypr(*mo[2])) @ S4(mo[3], mo[3], mo[3])
    # ---- legs
''')
# the whole of him tipped over forwards about his middle, and what would go into the ground is flattened on it
cut("    slump = C[\"slump\"]\n", '''    tip = C.get("tip")
    if tip is not None:
        pv = np.array([0.0, 0.0, 0.42])
        Fa = T(pv + np.array(tip[1])) @ R4(rot("x", tip[0])) @ T(-pv)
    slump = C["slump"]
''')
cut("        if fall != 0 or slump:\n            Vr = xform(Fa, Vr)", "        if fall != 0 or slump or tip is not None:\n            Vr = xform(Fa, Vr)")
FREE = False
MOUTH_AT = (0.0, -0.30, 0.02)
__file__ = os.path.abspath(SRC)
exec(compile(src, SRC, "exec"))
OUT_ = os.path.join(ME, "out")
os.makedirs(OUT_, exist_ok=True)
GROUND_ROW = 192
own = channels
WIDE = lambda x, y, z: (np.array([-x, y, z]), np.array([x, y, z]))
LEGS = lambda dy, dz, pit, out=0.0: ((FEET0[0][0] + out, FEET0[0][1] + dy, dz, FEET0[0][3], pit), (FEET0[1][0] - out, FEET0[1][1] + dy, dz, FEET0[1][3], pit))


def clip_flop(i):
    C = base_pose()
    k = [
        # bz, torso pitch, head pitch, jaw, hands (x, y, z), belly's scale, feet, tip (deg, shift)
        dict(bz=-4, pitch=8, hp=-2, jaw=18, h=(0.52, 0.10, 0.42), bs=(1.03, 1.02, 0.97)),
        dict(bz=-9, pitch=17, hp=-8, jaw=22, h=(0.58, 0.34, 0.52), bs=(1.08, 1.05, 0.90)),
        dict(bz=-10, pitch=18, hp=-9, jaw=26, h=(0.60, 0.38, 0.55), bs=(1.10, 1.06, 0.88)),
        dict(bz=3, pitch=-8, hp=-6, jaw=34, h=(0.62, -0.10, 1.36), bs=(0.95, 0.97, 1.09), feet=LEGS(0.06, 0.02, 46.0), tip=(10.0, (0, 0, 0.02))),
        dict(bz=2, pitch=-10, hp=-14, jaw=38, h=(1.04, -0.10, 1.12), bs=(0.98, 1.00, 1.03), feet=LEGS(0.10, 0.05, 56.0, 0.10), tip=(46.0, (0, 0.09, 0.08))),
        dict(bz=2, pitch=-12, hp=-20, jaw=38, h=(1.06, -0.04, 1.04), bs=(1.00, 1.04, 1.02), feet=LEGS(0.12, 0.06, 60.0, 0.12), tip=(80.0, (0, 0.16, 0.13))),
        dict(bz=0, pitch=-6, hp=-14, jaw=40, h=(1.06, -0.24, 1.02), bs=(1.34, 0.90, 1.24), feet=LEGS(0.05, 0.02, 40.0, 0.16), tip=(87.0, (0, 0.17, -0.10)), splat=1),
        dict(bz=0, pitch=-8, hp=-20, jaw=30, h=(1.05, -0.16, 1.00), bs=(1.14, 1.00, 1.10), feet=LEGS(0.08, 0.04, 52.0, 0.12), tip=(83.0, (0, 0.17, 0.03)), splat=2),
        dict(bz=-2, pitch=-4, hp=-20, jaw=22, hw=(0.52, -0.52, 0.09), bs=(1.03, 1.02, 0.99), feet=LEGS(0.02, 0.0, 26.0), tip=(42.0, (0, 0.10, 0.0)), splat=3),
        dict(bz=-6, pitch=15, hp=-6, jaw=18, h=(0.54, -0.22, 0.40), bs=(1.03, 1.02, 0.97)),
    ][i]
    C.update(b=(0.0, 0.0, px_up(k["bz"])), pitch=k["pitch"], h_pitch=k["hp"], jaw=k["jaw"], bscale=k["bs"], tip=k.get("tip", (0.0, (0, 0, 0))))
    if "feet" in k:
        C["feet"] = k["feet"]
    if "h" in k:
        C["hr"], C["hl"] = WIDE(*k["h"])
    else:                                       # he pushes himself up off the ground
        C["hr"], C["hl"] = WIDE(0.60, -0.42, 0.62)
    C["splat"] = k.get("splat", 0)
    return C


def clip_feast(i):
    C = base_pose()
    DOWN = np.array([-0.16, -0.70, 0.30])
    k = [
        dict(bz=-3, pitch=10, yaw=8, hp=4, jaw=20, hw=(-0.30, -0.62, 0.42), hl=(0.52, 0.06, 0.42), bs=(1.02, 1.01, 0.98)),
        dict(bz=-8, pitch=21, yaw=13, hp=6, jaw=26, hw=DOWN, hl=(0.56, 0.18, 0.52), bs=(1.06, 1.04, 0.92)),
        dict(bz=-9, pitch=22, yaw=14, hp=7, jaw=32, hw=DOWN + (0.0, 0.0, 0.02), hl=(0.56, 0.20, 0.52), bs=(1.07, 1.05, 0.91)),
        dict(bz=-2, pitch=4, yaw=4, hp=-6, jaw=34, h=(-0.52, -0.50, 0.92), hl=(0.52, 0.02, 0.44), bs=(1.0, 1.0, 1.0), mo=("hand", (0.0, -0.06, -0.14), (10, 0, -14), 1.0)),
        dict(bz=1, pitch=-9, yaw=0, hp=-26, jaw=46, h=(-0.17, -0.42, 1.56), hl=(0.50, 0.0, 0.46), bs=(0.98, 0.98, 1.03), mo=("hand", (0.0, -0.02, -0.17), (0, 0, -16), 1.0), pole=(1.0, 0.0, 0.3)),
        dict(bz=1, pitch=-10, yaw=0, hp=-27, jaw=48, h=(-0.17, -0.42, 1.54), hl=(0.50, 0.0, 0.46), bs=(0.98, 0.98, 1.03), mo=("hand", (0.0, -0.02, -0.17), (0, 0, 16), 1.0), pole=(1.0, 0.0, 0.3)),
        dict(bz=0, pitch=-4, yaw=0, hp=-16, jaw=48, h=(-0.10, -0.56, 1.16), hl=(0.49, -0.02, 0.44), bs=(1.0, 1.0, 1.0), mo=("mouth", (0.0, -0.02, 0.02), (0, -30, 0), 0.72), pole=(1.0, 0.0, -0.2)),
        dict(bz=-1, pitch=2, yaw=0, hp=0, jaw=4, h=(-0.16, -0.60, 1.02), hl=(0.49, -0.03, 0.42), bs=(1.0, 1.0, 1.0), pole=(1.0, 0.0, -0.3), crumbs=1),
        dict(bz=0, pitch=1, yaw=0, hp=-3, jaw=24, h=(-0.34, -0.46, 0.84), hl=(0.49, -0.04, 0.41), bs=(1.01, 1.01, 1.0), crumbs=2),
        dict(bz=1, pitch=-6, yaw=0, hp=-16, jaw=8, h=(-0.49, -0.12, 0.48), hl=(0.49, -0.05, 0.42), bs=(1.05, 1.06, 1.04)),
        dict(bz=0, pitch=-3, yaw=0, hp=-6, jaw=30, h=(-0.50, -0.06, 0.42), hl=(0.50, -0.05, 0.42), bs=(1.09, 1.10, 1.06)),
    ][i]
    C.update(b=(0.0, 0.0, px_up(k["bz"])), pitch=k["pitch"], yaw=k["yaw"], h_yaw=-0.5 * k["yaw"], h_pitch=k["hp"], jaw=k["jaw"], bscale=k["bs"], hl=np.array(k["hl"]),
             tip=(0.0, (0, 0, 0)))
    if "hw" in k:
        C["hr_w"] = np.array(k["hw"], dtype=float)
        C["pole_r"] = (0.8, 0.5, 0.2)
    else:
        C["hr"] = np.array(k["h"], dtype=float)
        if "pole" in k:
            C["pole_r"] = k["pole"]
    C["morsel"] = k.get("mo")
    C["crumbs"] = k.get("crumbs", 0)
    return C


def clip_swell(i):
    C = base_pose()
    ks = [0.05, 0.16, 0.30, 0.44, 0.56, 0.60, 0.64, 0.60, 0.65][i]
    tear = [0.2, 0.45, 0.8, 1.1, 1.35, 1.45, 1.55, 1.45, 1.55][i]
    roll = [3, -2, 1, -1, 0, 1.6, -1.6, 1.0, -1.0][i]
    out = ease(min(1.0, i / 4.0))
    C.update(b=(0.0, 0.05 * out, px_up([-4, -2, 0, 1, 2, 2, 2, 2, 2][i])), pitch=[7, 0, -5, -8, -10, -10, -10, -10, -10][i], roll=roll,
             h_pitch=[8, -4, -12, -16, -19, -20, -18, -20, -18][i], h_roll=-roll, jaw=[24, 28, 34, 40, 44, 46, 42, 46, 42][i],
             bscale=(1 + 0.80 * ks, 1 + 0.72 * ks, 1 + 0.62 * ks), tear=tear, tip=(0.0, (0, 0, 0)),
             hr=lerp(HR0 + (0, -0.12, 0.05) if i == 0 else HR0, (-0.86, 0.12, 0.90 + 0.02 * roll), out),
             hl=lerp(HL0 + (0, -0.12, 0.05) if i == 0 else HL0, (0.86, 0.12, 0.90 - 0.02 * roll), out), elbow=0.25 + 0.3 * out)
    C["h_up"] = [0, 1, 3, 4, 5, 5, 5, 5, 5][i]      # the belly lifts his head
    return C


MAKE = dict(flop=(clip_flop, 10), feast=(clip_feast, 11), swell=(clip_swell, 9))


def channels(anim, f, view_deg):
    return MAKE[anim][0](f) if anim in MAKE else own(anim, f, view_deg)


def more_fx(P, clip, i, deg):
    """The pus and dust that go with a move, as points on his own effect list."""
    fx, C = [], P["C"]
    ROOT = R4(rot("z", deg)) @ T((0.0, ROOT_Y, 0.0))
    if C.get("splat"):                 # a ring of dust and pus driven out from under him
        k = C["splat"]
        for j in range(30):
            if k == 3 and j % 3:
                continue
            a = 2 * math.pi * (j + 0.6 * hash1(j + 5)) / 30
            r = (0.60, 0.76, 0.86)[k - 1] * (0.94 + 0.22 * hash1(j + 71))
            z = (0.05, 0.10, 0.0)[k - 1] * (1 + hash1(j + 31)) if j % 3 == 0 else 0.0
            fx.append((np.array([r * math.cos(a), r * math.sin(a), z]), ("dust", "pus", "dim", "puslt", "dust", "chip")[j % 6], 3 if k < 3 and j % 2 else 2))
    if C.get("crumbs"):
        m = xform(P["M"]["H"], (0.0, -0.24, -0.02))
        for j in range(7):
            fall = 0.10 * C["crumbs"] * (0.5 + hash1(j + 9))
            fx.append((m + np.array([0.16 * (hash1(j + 3) - 0.5) * C["crumbs"], 0.10 * (hash1(j + 13) - 0.5), -fall]), ("pus", "gore", "puslt")[j % 3], 2))
    if clip == "swell" and i >= 2:     # gas and pus spit out of the splits
        for s, (az0, e1, e0, hw, zig) in enumerate(SPLITS):
            for j in range(3 if i < 5 else 5):
                h = hash1(13 * s + 7 * j + 31 * i)
                base = bsurf(az0 + zig, e0 + (e1 - e0) * hash1(5 * s + j + i), 1.03 + 0.20 * h)
                q = xform(P["M"]["BELLY"], base)
                fx.append((q, ("pus", "puslt", "pus")[j % 3], 2 if h > 0.4 else 1))
    return fx


FREE = True
AY = -1e5
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    FREE = True
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min()) - (BOT_ROW - GROUND_ROW)
    for clip in CLIPS:
        state, imgs = None, []
        n = MAKE[clip][1]
        for i in range(n):
            P = pose(clip, i, deg)
            TEAR = P["C"]["tear"]
            P["fx"] = [f for f in P["fx"]] + more_fx(P, clip, i, deg)
            img, state, _ = shade(cast(P["W"]), P, state)
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            if min(xs.min(), ys.min(), CELL - 1 - xs.max(), CELL - 1 - ys.max()) < 3:
                print(f"[moves] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        TEAR = 0.0
        save_rgba(os.path.join(OUT_, f"bloater_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
        print(f"[moves] {dname} {clip} done ({time.time() - T0:.0f}s)", flush=True)
