"""The Apex Beast's big moves (2026-12-27): extra clips made from the approved model at its new size (--big), which is only read here.
  blender -b --factory-startup -P apex_moves.py -- [--dirs s,e] [--clips rage,slam,swipes] [--ss 4] [--out folder] [--points]
  (one cell for all three, his ground point at (cell / 2, cell - 8), like the rest of him)
    rage    Blood Rage: 0 head low, 1 rears up, the eyes burn from here on, 2-3 ROARS AT THE SKY, shaking (in turn), 4 drops onto all fours
    slam    Quake: 0 gathers himself, 1 rears, 2-3 at full height, both paws over his head (in turn), 4 BOTH PAWS SLAM DOWN, 5 stays low,
            6 nearly the still
    swipes  Three Swipes: 0 the left paw drawn back, 1 THE LEFT PAW ALL THE WAY ACROSS, 2 the right one back, 3 THE RIGHT PAW ACROSS,
            4 up, both paws high, 5 BOTH DOWN AHEAD
  He steps up on to his hind paws as in his entrance: they come forward under him, so that he stands where he stood. Every frame stands
  with its lowest paw on the ground row, in every view (the two frames of a loop alike).
-> out_rare/ (--points: where his mouth and his two forepaws are, in pixels from the ground point: out_rare/apex_points.json)"""
import json, math, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "wilds_bears", "beast.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.abspath(os.path.join(ME, opt("--out", "out_rare")))
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
MOVE_CELL = int(opt("--cell", 152))
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut("HERE = os.path.dirname(os.path.abspath(__file__))", f"HERE = {os.path.dirname(os.path.abspath(SRC))!r}")
cut("os.makedirs(VIEWS, exist_ok=True)\n", "")
cut("# ------------------------------------------------------- the sprite contract --", 'V = {**V, "cell": MOVE_CELL}\n# ------------------------------------------------------- the sprite contract --')
# a forepaw may also be rolled, and a foreleg drawn a little longer when he reaches with it
cut("        x, y, z, toe, pit = C[\"paws\"][leg]\n", "        x, y, z, toe, pit = C[\"paws\"][leg][:5]\n        rol = C[\"paws\"][leg][5] if len(C[\"paws\"][leg]) > 5 else 0.0\n        far_ = C.get(\"long\", {}).get(leg, 1.0)\n")
cut('        Rp = rot("z", toe) @ rot("x", pit)\n', '        Rp = rot("z", toe) @ rot("x", pit) @ rot("y", rol)\n')
cut('El, Hd = ik2(joint, wr, t_["ua"], t_["fa"], pole)', 'El, Hd = ik2(joint, wr, t_["ua"] * far_, t_["fa"] * far_, pole)')
cut('        M[f"ua_{leg}"] = limb_m(joint, El)\n        M[f"fa_{leg}"] = limb_m(El, Hd)\n',
    '        M[f"ua_{leg}"] = limb_m(joint, El) @ np.diag([1.0, 1.0, far_, 1.0])\n        M[f"fa_{leg}"] = limb_m(El, Hd) @ np.diag([1.0, 1.0, far_, 1.0])\n')
src = src[:src.index("# ----------------------------------------------------------- the entrance strip --")]
sys.argv = [sys.argv[0], "--", "--variant", "apex_beast", "--big", "--ss", opt("--ss", "4"), "--out", OUT_]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels


def P_(leg, x, y, z, pit=0.0, toe=None, rol=0.0):
    """A paw at a place of its own (x: + his left, y: - ahead, z: up; units), its claws `pit` degrees down, turned `toe` to his left."""
    return leg, (x, y, z, V["paws"][leg][2] if toe is None else toe, pit, rol)


def frame(paws=(), hind=0.0, long=None, **k):
    """hind: how far the hind paws have come forward under him."""
    C = apply(base_pose(), k)
    for leg in ("hl", "hr"):
        x, y, z, toe, pit = C["paws"][leg]
        C["paws"][leg] = (x + (0.04 if leg == "hl" else -0.04) * min(1.0, -hind / 0.6 if hind else 0.0), y + hind - (0.05 if leg == "hr" and hind < -0.3 else 0.0), z, toe, pit)
    for leg, p in paws:
        C["paws"][leg] = p
    if long:
        C["long"] = dict(fl=long, fr=long) if not isinstance(long, dict) else long
    return C


# the two frames of a loop: he shakes as a whole, half a pixel either way, and works his jaw; the coat and the scars hold still
HALF = 0.5 / S_PX


# ---- Blood Rage
def roar(s):
    return frame(rise=62, bx=HALF * s, by=-0.57 + HALF * s, bzu=0.03, p=(0, -44, 0), c=(0, 2, 0.3 * s), head=(0.008 * s, 0.05, -0.08), h=(2.5 * s, 25 - 1.5 * s, -0.8 * s), jaw=48 + 3 * s, breath=1.0, ears=(22, 22), flare=2,
                 hind=-0.62, paws=[P_("fl", 0.82, -0.05, 0.90 + 0.012 * s, -98, 10, 22), P_("fr", -0.82, -0.07, 0.92 + 0.012 * s, -98, -10, -22)])


RAGE = [
    frame(bz=-4, by=0.02, rise=-5, p=(0, 2, 0), c=(0, 6, 0), head=(0.0, 0.01, 0.05), h=(0, 6, 0), jaw=2, ears=(20, 20), hind=-0.08),
    frame(rise=38, by=-0.32, p=(0, -24, 0), c=(0, 0, 0), head=(0.0, 0.04, -0.12), h=(0, 22, 0), jaw=20, breath=0.6, ears=(18, 18), flare=2, hind=-0.42,
          paws=[P_("fl", 0.50, -0.50, 0.96, 14), P_("fr", -0.50, -0.50, 1.00, 14)]),
    roar(1), roar(-1),
    frame(rise=-4, by=-0.02, bz=-5, p=(0, 2, 0), c=(0, 7, 0), c_y=-0.02, head=(0.0, 0.0, 0.15), h=(0, -10, 0), jaw=26, ears=(18, 18), flare=2,
          paws=[P_("fl", 0.32, -0.52, 0.0), P_("fr", -0.32, -0.48, 0.0)]),
]


# ---- Quake
def high(s, **k):
    d = dict(rise=66, bx=HALF * s, by=-0.60 + HALF * s, bzu=0.04, p=(0, -46, 0), c=(0, 0, 0.3 * s), head=(0.008 * s, 0.13, -0.15), h=(1.8 * s, 34 + s, -0.6 * s), jaw=24 + 3 * s, breath=1.0, ears=(18, 18), flare=1, hind=-0.62, long=1.24,
             paws=[P_("fl", 0.35, -0.48, 1.97 + 0.012 * s, -74, -8), P_("fr", -0.35, -0.50, 1.99 - 0.012 * s, -74, 8)])
    d.update(k)
    return frame(**d)


SLAM = [
    frame(bz=-5, by=0.04, rise=-3, p=(0, -3, 0), c=(0, 3, 0), head=(0.0, 0.05, 0.05), h=(0, 4, 0), jaw=5, ears=(10, 10), hind=-0.10),
    frame(rise=40, by=-0.34, p=(0, -26, 0), head=(0.0, 0.05, -0.12), h=(0, 24, 0), jaw=14, ears=(12, 12), flare=1, hind=-0.44, long=1.08,
          paws=[P_("fl", 0.42, -0.62, 1.12, -8), P_("fr", -0.42, -0.62, 1.16, -8)]),
    high(1), high(-1),
    frame(rise=-14, by=-0.07, bz=2, p=(0, 10, 0), c=(0, 10, 0), c_y=-0.04, head=(0.0, 0.03, 0.22), h=(0, -16, 0), jaw=40, ears=(24, 24), flare=1, long=1.10,
          paws=[P_("fl", 0.44, -0.66, 0.0, 0, 20), P_("fr", -0.44, -0.66, 0.0, 0, -20), P_("hl", 0.25, 0.40, 0.045, 22), P_("hr", -0.25, 0.47, 0.045, 22)]),
    frame(rise=-10, by=-0.05, bz=-5, p=(0, 6, 0), c=(0, 9, 0), c_y=-0.04, head=(0.0, 0.02, 0.21), h=(0, -10, 0), jaw=20, ears=(16, 16), flare=1, long=1.10,
          paws=[P_("fl", 0.44, -0.66, 0.0, 0, 20), P_("fr", -0.44, -0.66, 0.0, 0, -20)]),
    frame(rise=0, by=-0.01, bz=-1, c=(0, 2, 0), h=(0, 1, 0), jaw=4,
          paws=[P_("fl", 0.33, -0.50, 0.0), P_("fr", -0.33, -0.42, 0.02, 6)]),
]


# ---- Three Swipes. s: +1 the left paw, -1 the right one
def back(s):
    a, b = ("fl", "fr") if s > 0 else ("fr", "fl")
    return frame(rise=34, by=-0.24, bz=-2, p=(8 * s, -20, 0), c=(30 * s, 0, 7 * s), head=(-0.03 * s, 0.04, -0.10), h=(-24 * s, 20, -6 * s), jaw=16, ears=(14, 14), flare=1, hind=-0.36, long={a: 1.18, b: 1.0},
                 paws=[P_(a, 0.90 * s, -0.10, 1.26, -92, 16 * s, 34 * s), P_(b, -0.44 * s, -0.40, 0.76, 30, 4 * s)])


def across(s):
    a, b = ("fl", "fr") if s > 0 else ("fr", "fl")
    return frame(rise=22, by=-0.26, bz=-1, p=(-10 * s, -12, 0), c=(-38 * s, 2, -9 * s), head=(0.05 * s, 0.02, 0.13), h=(24 * s, 0, 8 * s), jaw=34, ears=(20, 20), flare=1, hind=-0.26, long={a: 1.42, b: 1.24},
                 paws=[P_(a, -0.70 * s, -0.84, 0.30, 0, -64 * s, 26 * s), P_(b, -0.46 * s, 0.00, 0.0, 0, -8 * s)])


SWIPES = [
    back(1), across(1), back(-1), across(-1),
    high(0, rise=60, by=-0.50, c=(0, 4, 0), head=(0.0, 0.10, -0.12), h=(0, 28, 0), jaw=36, hind=-0.54, paws=[P_("fl", 0.42, -0.50, 1.88, -80, 6, 10), P_("fr", -0.42, -0.50, 1.88, -80, -6, -10)]),
    frame(rise=-8, by=-0.07, bz=-3, p=(0, 5, 0), c=(0, 9, 0), c_y=-0.05, head=(0.0, -0.02, 0.18), h=(0, -13, 0), jaw=36, ears=(20, 20), flare=1, long=1.12,
          paws=[P_("fl", 0.27, -0.76, 0.0, 0, 2), P_("fr", -0.27, -0.72, 0.0, 0, -2)]),
]
CLIPS = dict(rage=RAGE, slam=SLAM, swipes=SWIPES)
LOOPS = dict(rage=(2, 3), slam=(2, 3), swipes=())


def channels(anim, f):
    if anim not in CLIPS:
        return base_channels(anim, f)
    C = CLIPS[anim][int(f)]
    return dict(C, paws=dict(C["paws"]))


PAWS_ = np.concatenate([np.arange(p["off"], p["off"] + len(p["V"])) for p in PARTS if p["name"].startswith(("paw_", "claw_"))])


def lowest(clip, f, deg):
    """How low the lowest of his paws comes in this frame (nothing held up off the ground row while it is being found)."""
    global AY
    AY = -1e5
    return float((pose(clip, f, deg)["W"][PAWS_] @ UPV).min())


POINTS = {}
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    AY0 = seat_px([("idle", 0)], deg)
    LOW0 = lowest("idle", 0, deg)
    AY = AY0
    _P0 = pose("idle", 0, deg)
    EYE_SET[deg] = set(shade(cast(_P0["W"]), _P0, None)[1]["eyes"])
    _s0 = shade(cast(_P0["W"]), _P0, None)[1]
    for clip in opt("--clips", "rage,slam,swipes").split(","):
        n, lp = len(CLIPS[clip]), LOOPS[clip]
        lows = [lowest(clip, f, deg) for f in range(n)]
        AYS = [AY0 + S_PX * ((min(lows[g] for g in lp) if f in lp else lows[f]) - LOW0) for f in range(n)]
        bufs = []
        for f in range(n):
            AY = AYS[f]
            P = pose(clip, f, deg)
            if f in lp[1:]:
                P["far"] = bufs[lp[0]][1]["far"]
            bufs.append((cast(P["W"]), P))
            pts = dict(mouth=xform(P["M"]["J"], np.array([0.0, -0.36, -0.06]) * HS), paw_l=xform(P["M"]["paw_fl"], (0.0, -0.18, 0.05)), paw_r=xform(P["M"]["paw_fr"], (0.0, -0.18, 0.05)))
            POINTS.setdefault(clip, {}).setdefault(dname, []).append({k: [int(round(c)) for c in (project(xform(R4(rot("z", 0)), v)) - (AX, BOT_ROW))] for k, v in pts.items()})
        eyes_ = set(EYE_SET[deg])
        for f in lp:                             # an eye that only one frame of a loop shows would blink: both show it or neither
            AY = AYS[f]
            EYE_SET[deg] &= set(shade(bufs[f][0], bufs[f][1], None)[1]["eyes"])
        loop_eyes, EYE_SET[deg] = EYE_SET[deg], eyes_
        state, imgs = _s0, []
        for f in range(n):
            AY = AYS[f]
            fresh = f not in lp[1:]
            EYE_SET[deg] = loop_eyes if f in lp else eyes_
            img, state, _ = shade(bufs[f][0], bufs[f][1], None if fresh and f else state)
            imgs.append(img)
        if lp:                                   # a loop's first frame is seeded by its last, as in the idle
            EYE_SET[deg] = loop_eyes
            AY = AYS[lp[0]]
            img, state, _ = shade(bufs[lp[0]][0], bufs[lp[0]][1], state)
            imgs[lp[0]] = img
            for f in lp[1:]:
                imgs[f], state, _ = shade(bufs[f][0], bufs[f][1], state)
            EYE_SET[deg] = eyes_
            quiet(imgs, {lp[0]: (lp[1],), lp[1]: (lp[0],)}, 4)
        bx = [(int(np.nonzero((v >= 0).any(1))[0].min()), int(np.nonzero((v >= 0).any(1))[0].max()), int(np.nonzero((v >= 0).any(0))[0].min()), int(np.nonzero((v >= 0).any(0))[0].max())) for v in imgs]
        m = min(min(b[0], b[2], CELL - 1 - b[3]) for b in bx)
        save_rgba(os.path.join(OUT_, f"apex_beast_{dname}_{clip}.png"), np.concatenate([to_rgba(v) for v in imgs], 1))
        print(f"[moves] {dname} {clip}: rows {min(b[0] for b in bx)}..{max(b[1] for b in bx)}, half-width {max(max(AX - b[2], b[3] + 1 - AX) for b in bx):.0f}, lowest {[b[1] for b in bx]}, margin {m}{' <-- MARGIN' if m < 3 else ''} ({time.time() - T0:.0f}s)", flush=True)
if REACH_WARN:
    print("[moves] paws pulled in:", REACH_WARN)
if "--points" in A_:
    json.dump(POINTS, open(os.path.join(OUT_, "apex_points.json"), "w"), indent=0)
