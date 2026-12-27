"""The Archmage of the Sealed Vault's moves, at the size the dungeon meets him (--big 1.5): extra clips made from the approved model, only read here.
  blender -b --factory-startup -P archmage_moves.py -- [--dirs s,e] [--clips summon,clock] [--out folder]
    summon   0 the book floats before him, 1-2 his free hand draws circles in the air (in turn), 3 THE HAND FLUNG OPEN
    well     0 leans in, the free hand out, palm down, 1-2 presses down on what pushes back (in turn), 3 THE HAND SNAPS SHUT
    clock    0 lifts the staff, 1-2 holds it level over his head in both hands, turning a little (in turn), 3 ITS FOOT STRIKES THE FLOOR
    meteors  0 the book thrown open, 1-2 looks up, the free arm to the sky (in turn), 3 THE ARM COMES DOWN, 4 holds
    split    0 the arms cross on his chest, 1 crossed, the head bowed, 2 FLUNG WIDE, 3 nearly the still
  The staff never leaves his right hand; the book floats by itself, so his left hand is the free one. No light or flying thing is in them (his
  three motes are left out too): the game draws that. The crystal's own glow and the script on the pages stay.
  archmage_points.json: both hands, the staff's crystal and foot, the book and the face in each picture, in pixels from the ground point.
-> out_rare/"""
import json, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "archmage", "archmage.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.join(ME, opt("--out", "out_rare"))
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
cut('os.makedirs(VIEWS, exist_ok=True)', '')
# --- what only these clips show: the bare forearms the sleeves slide off, the left hand open and as a fist (built hanging down, palm to the front)
cut('RI = {r[0]: i for i, r in enumerate(REGIONS)}\n', '''RAMPS["knuck"] = (RAMPS["skin"][0],) * 4
REGIONS.append(("knuck", "knuck", 1.7, 9.0, 9.0, False))            # the lines between a fist's fingers
RI = {r[0]: i for i, r in enumerate(REGIONS)}
''')
cut("    # the turning page carries script too\n", '''    fi = (names == "fist_l") & (z < -0.018)
    for xc in (-0.030, 0.0, 0.030):
        reg[fi & (np.abs(x - xc) < 0.0085)] = RI["knuck"]
    # the turning page carries script too
''')
cut('PN = {p["name"]: i for i, p in enumerate(PARTS)}', '''
_fore = tube([(0.00, 0.030, 0.030), (0.06, 0.027, 0.027), (0.20, 0.033, 0.033), (0.34, 0.036, 0.036)], seg=10, sub=1)
part("fore_r", _fore, "skin", group="hand_r", caster=False, center=axis_center)
part("fore_l", _fore, "skin", group="hand_l", caster=False, center=axis_center)
_open = [superellipsoid(0.104, 0.062, 0.100, 0.8, 0.8, U=12, V=8, c=(0.0, 0.0, -0.020))]
for _a, _l in ((-33, 0.100), (-11, 0.122), (11, 0.120), (33, 0.098)):
    _d = np.array([math.sin(math.radians(_a)), 0.0, -math.cos(math.radians(_a))])
    _o = np.array([_a / 33.0 * 0.038, 0.0, -0.045])
    _open.append(sweep([_o, _o + _d * _l * 0.55 + (0, 0.008, 0), _o + _d * _l + (0, -0.012, 0)], lambda t: 0.0195 - 0.005 * t, seg=6, up=(0, 1, 0)))
_open.append(sweep([(0.036, 0.0, 0.010), (0.085, -0.014, -0.010), (0.112, -0.030, -0.045)], lambda t: 0.0205 - 0.005 * t, seg=6, up=(0, 1, 0)))
part("open_l", merge(*_open), "skin", group="hand_l", caster=False)
part("fist_l", superellipsoid(0.118, 0.112, 0.112, 0.75, 0.75, U=12, V=8, c=(0.0, 0.0, -0.030)), "skin", group="hand_l", caster=False)
EXTRA = ("fore_r", "fore_l", "open_l", "fist_l")
PN = {p["name"]: i for i, p in enumerate(PARTS)}''')
# --- the pose: the staff where the clip says, both hands wherever they hold it, arms as long as they are asked to be, the book before him
cut("    A = unitv(C[\"A\"])\n    Gh = G.copy()", '''    A = unitv(C["A"])
    if "G2" in C:
        G = np.array(C["G2"], dtype=float)
    Gh = G + A * C.get("slip", 0.0)''')
cut("    if C[\"limp\"] > 0:\n        Gh = lerp(", '''    if "LH" in C:
        lh = lerp(lh, xform(B, C["LH"]), C["lw"])
    if "two" in C:
        lh = G + A * C["two"]
    if C["limp"] > 0:
        Gh = lerp(''')
cut('''        if L > 0.36:         # an arm is only so long: the hand stops short
            tgt, d, L = s0 + d * (0.36 / L), d * (0.36 / L), 0.36
''', '''        far = C.get("arm", 0.36)
        if L > far:          # an arm is only so long: the hand stops short
            tgt, d, L = s0 + d * (far / L), d * (far / L), far
''')
cut('''        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((L - 0.050) / ARM_L0, 0.50), 1.8), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
''', '''        up_ = max(0.0, float(unitv(d)[2]))              # a raised arm's sleeve slides back and hangs closer
        cuff = C.get("cuff_r" if hand == "hand_r" else "cuff_l", 2.25 - 1.20 * up_)
        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0 - 0.22 * up_, 1.0 - 0.22 * up_, min(max((L - 0.050) / ARM_L0, 0.50), cuff), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
        M["fore_" + hand[-1]] = M[hand]
        if hand == "hand_l":
            M["fist_l"] = M[hand]
            f_, n_ = C.get("palm", ((0, 0, -1), (0, -1, 0)))
            M["open_l"] = T(tgt) @ R4(aim((0, 0, -1), (0, -1, 0), f_, n_))
''')
cut("    HATM = H @ T(HAT_O)", '''    nod = min(nod, C.get("nod_max", 99.0))              # (bent deep, the hat goes with him: else the back of his head lies bare)
    HATM = H @ T(HAT_O)''')
cut('''    opn = C["bk_open"] + (88.0''', '''    byaw = tw.get("byaw", 0.0)
    if "BK" in C:           # before him, or wherever the clip wants it
        bpos, byaw = lerp(bpos, C["BK"], C["bw"]), byaw * (1.0 - C["bw"]) + (C["bk_yaw"] - BOOK_YAW) * C["bw"]
    opn = C["bk_open"] + (88.0''')
cut('rot("z", BOOK_YAW + tw.get("byaw", 0.0) * (1.0 - bd) + 55.0 * bd)', 'rot("z", BOOK_YAW + byaw * (1.0 - bd) + 55.0 * bd)')
cut('''    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
''', '''    W = np.zeros((NV_ALL, 3))
    SHOW = C.get("show", ())
    for p in PARTS:
        n = p["name"]
        if (n in EXTRA and n not in SHOW) or (n == "hand_l" and ("open_l" in SHOW or "fist_l" in SHOW)):
            W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, np.array([0.0, 0.0, 0.3]))
            continue
''')
cut("motes=motes)\n", '''motes=motes,
                hands=[xform(ROOT @ M["hand_r"], np.zeros(3)), xform(ROOT @ M["open_l" if "open_l" in SHOW else "hand_l"], np.array([0.0, 0.0, -0.03]))],
                staff_foot=xform(ROOT, G - A * STAFF_BELOW), face=xform(HB, np.array([0.0, -0.166, 0.770])))
''')
src = src[:src.index("\ncells, refs, upper, staffm")]
sys.argv = [sys.argv[0], "--", "--big", "1.5", "--cell", opt("--cell", "120"), "--ss", opt("--ss", "4")]
exec(compile(src, SRC, "exec"), globals())
base_channels = channels
V3 = lambda *a: np.array(a, dtype=float)
GAP[_gi("hand_l"), _gi("arm_l")] = GAP[_gi("arm_l"), _gi("hand_l")] = 9.0
OPEN, FIST = ("open_l", "fore_l"), ("fist_l", "fore_l")
DOWN, PRESS = (0.45, -0.88, -0.12), (0.0, -0.15, -1.0)
AHEAD = (-0.38, -0.92, 0.10)            # where a raised palm looks: ahead and a little inwards, so that no view has the spread hand quite edge-on

# dG/dA: the staff from where he holds it in that view; G2: exactly there. LH: the left hand (on his body). BK: the book (on the ground's axes).
# --- the pages open, the hand draws, and what it drew comes
SUMMON_ = [
    dict(b=(0, 0, 0), pitch=2, yaw=4, h_pitch=5, LH=(0.420, -0.240, 0.720), palm=((0.20, 0.0, 1.0), AHEAD), show=OPEN, BK=(0.060, -0.500, 0.560), bw=0.75, bk_yaw=-4.0, bk_tilt=24.0, bk_open=14.0,
         flare=0.01, m_lift=0.1, flut=(0.006, 0.6), pulse=1, eyes=1, bk_flare=1),
    dict(b=(0, 0, 1), pitch=-2, yaw=7, h_pitch=4, LH=(0.500, -0.280, 0.930), palm=((0.25, 0.05, 1.0), AHEAD), show=OPEN, BK=(0.030, -0.520, 0.590), bw=1.0, bk_yaw=0.0, bk_tilt=24.0, bk_open=10.0,
         flare=0.03, m_lift=0.3, flut=(0.010, 1.2), pulse=1, eyes=1, bk_flare=1, leaf=0.30, beard=(0.004, 0.0)),
    dict(b=(0, 0, 1), pitch=-1, yaw=5, h_pitch=5, LH=(0.410, -0.320, 0.820), palm=((-0.10, 0.0, 1.0), AHEAD), show=OPEN, BK=(0.030, -0.520, 0.604), bw=1.0, bk_yaw=0.0, bk_tilt=24.0, bk_open=10.0,
         flare=0.03, m_lift=0.4, flut=(0.010, 2.6), pulse=1, eyes=1, bk_flare=1, leaf=0.70, beard=(-0.006, 0.0)),
    dict(b=(0, 0, 2), pitch=7, yaw=-13, roll=4, h_pitch=-10, h_yaw=6, LH=(0.640, -0.270, 0.980), palm=((0.70, -0.10, 0.70), AHEAD), show=OPEN, dG=(-0.060, 0.050, 0.060), dA=(-0.10, 0.10, 0.0),
         BK=(0.020, -0.560, 0.500), bw=1.0, bk_yaw=0.0, bk_tilt=32.0, bk_open=2.0, flare=0.10, m_lift=1.0, sway=(0.0, 0.03), flut=(0.012, 4.0), beard=(-0.030, -0.030), pulse=2, eyes=2, glow=0.5, bk_flare=2),
]
# --- something under his palm wants up (the book floats up out of the way of the arm, and back when the hand has shut)
ASIDE = dict(BK=(0.520, -0.250, 0.980), bk_yaw=-20.0, bk_tilt=10.0)
WELL_ = [
    dict(ASIDE, b=(0, 0, 0), pitch=11, yaw=-8, h_pitch=-3, LH=(0.460, -0.380, 0.660), palm=(DOWN, PRESS), show=OPEN, bw=0.70, dG=(-0.020, 0.020, 0.0), dA=(-0.05, 0.04, 0.0),
         flare=0.02, m_lift=0.2, flut=(0.006, 0.6), pulse=1, eyes=1),
    dict(ASIDE, b=(0, -0.010, -3), pitch=18, yaw=-13, roll=2, h_pitch=-8, LH=(0.470, -0.420, 0.590), palm=(DOWN, PRESS), show=OPEN, bw=1.0, dG=(-0.050, 0.040, 0.0), dA=(-0.10, 0.08, 0.0),
         flare=0.05, m_lift=0.5, sway=(0.010, 0.02), flut=(0.012, 1.2), beard=(0.0, -0.010), pulse=1, eyes=1),
    dict(ASIDE, b=(0, -0.010, -2), pitch=16, yaw=-12, roll=1, h_pitch=-7, LH=(0.475, -0.420, 0.640), palm=((0.45, -0.88, 0.05), (0.0, -0.25, -1.0)), show=OPEN, bw=1.0, dG=(-0.050, 0.040, 0.0), dA=(-0.10, 0.08, 0.0),
         flare=0.06, m_lift=0.7, sway=(-0.006, 0.02), flut=(0.012, 2.8), beard=(0.006, -0.010), pulse=1, eyes=1),
    dict(b=(0, 0.020, 2), pitch=-9, yaw=8, roll=-3, h_pitch=-3, LH=(0.430, -0.370, 0.860), show=FIST, cuff_l=1.95, dG=(-0.030, 0.0, 0.020), dA=(-0.06, 0.0, 0.0),
         flare=0.10, m_lift=1.0, sway=(0.0, -0.02), flut=(0.012, 4.2), beard=(0.010, -0.030), pulse=2, eyes=2, glow=0.4),
]
# --- the clock's hand: level over his head, then its foot goes into the floor
LEVEL = lambda yaw: V3(-math.cos(math.radians(yaw)), -math.sin(math.radians(yaw)), 0.0)
over_ = lambda z, yaw: dict(G2=V3(0.0, 0.070, z) + LEVEL(yaw) * 0.050, A=LEVEL(yaw), slip=0.280, two=-0.360)
CLOCK_ = [
    dict(b=(0, 0, 1), pitch=-4, yaw=-6, h_pitch=-4, G2=(-0.330, -0.120, 0.760), A=(-0.62, -0.10, 0.80), slip=0.140, LH=(0.360, -0.220, 0.800), palm=((-0.35, 0.0, 1.0), AHEAD), show=OPEN + ("fore_r",),
         flare=0.03, m_lift=0.4, flut=(0.008, 0.6), pulse=1, eyes=1),
    dict(over_(1.190, 15.0), b=(0, 0.010, 3), pitch=-5, yaw=-3, h_pitch=4, show=("fore_l", "fore_r"), flare=0.06, m_lift=0.8, flut=(0.010, 1.2), sway=(0.006, 0.01), pulse=1, eyes=1),
    dict(over_(1.204, 30.0), b=(0, 0.010, 3), pitch=-5, yaw=3, h_pitch=4, show=("fore_l", "fore_r"), flare=0.07, m_lift=0.9, flut=(0.010, 2.8), sway=(-0.006, 0.01), pulse=1, eyes=1),
    dict(b=(0, 0.030, -8), pitch=18, yaw=10, roll=-4, h_pitch=-10, plant=0.0, A=(0.0, -0.05, 1.0), slip=0.080, LH=(0.600, 0.100, 1.000), palm=((0.70, 0.10, 0.75), AHEAD), show=OPEN,
         flare=0.18, m_lift=1.0, sway=(0.0, 0.03), flut=(0.016, 4.2), beard=(0.0, -0.040), pulse=2, eyes=2, glow=0.6),
]
# --- he looks up, and calls it down
METEORS_ = [
    dict(b=(0, 0, 0), pitch=6, yaw=-8, h_pitch=2, LH=(0.520, -0.300, 0.720), palm=((0.80, -0.30, 0.45), (-0.20, -0.80, 0.50)), show=OPEN, BK=(0.060, -0.540, 0.440), bw=0.85, bk_yaw=0.0, bk_tilt=48.0, bk_open=0.0,
         flare=0.03, m_lift=0.4, flut=(0.008, 0.6), pulse=1, eyes=1, bk_flare=1),
    dict(b=(0, 0.020, 2), pitch=-13, yaw=5, roll=-3, h_pitch=-14, LH=(0.470, -0.080, 1.150), palm=((0.12, -0.05, 1.0), AHEAD), show=OPEN, dG=(-0.030, 0.0, 0.0), dA=(-0.08, 0.0, 0.0), BK=(0.040, -0.560, 0.470), bw=1.0, bk_yaw=0.0, bk_tilt=46.0,
         bk_open=0.0, flare=0.06, m_lift=0.7, flut=(0.010, 1.2), sway=(0.0, -0.01), beard=(0.004, -0.030), pulse=1, eyes=1, bk_flare=2, leaf=0.35),
    dict(b=(0, 0.020, 2), pitch=-13, yaw=4, roll=-3, h_pitch=-15, LH=(0.455, -0.080, 1.178), palm=((0.02, -0.05, 1.0), AHEAD), show=OPEN, dG=(-0.030, 0.0, 0.0), dA=(-0.08, 0.0, 0.0), BK=(0.040, -0.560, 0.484), bw=1.0, bk_yaw=0.0, bk_tilt=46.0,
         bk_open=0.0, flare=0.07, m_lift=0.8, flut=(0.010, 2.8), sway=(0.006, -0.01), beard=(-0.006, -0.032), pulse=1, eyes=1, bk_flare=2, leaf=0.65),
    dict(b=(0, -0.010, -6), pitch=23, yaw=-14, roll=4, h_pitch=-12, h_yaw=8, LH=(0.640, -0.380, 0.560), palm=((0.45, -0.70, -0.45), (-0.10, -0.75, -0.65)), show=OPEN, dG=(-0.060, 0.060, 0.0), dA=(-0.12, 0.12, 0.0), BK=(0.000, -0.560, 0.360), bw=1.0, bk_yaw=0.0, bk_tilt=50.0,
         bk_open=0.0, flare=0.14, m_lift=1.0, flut=(0.014, 4.2), sway=(0.0, 0.04), beard=(-0.020, -0.050), pulse=2, eyes=2, glow=0.5, bk_flare=2),
    dict(b=(0, -0.006, -4), pitch=18, yaw=-11, roll=3, h_pitch=-9, h_yaw=6, LH=(0.620, -0.370, 0.580), palm=((0.45, -0.74, -0.38), (-0.10, -0.70, -0.70)), show=OPEN, dG=(-0.045, 0.045, 0.0), dA=(-0.09, 0.09, 0.0), BK=(0.010, -0.545, 0.400), bw=1.0, bk_yaw=0.0, bk_tilt=44.0,
         bk_open=4.0, flare=0.06, m_lift=0.4, flut=(0.010, 5.4), sway=(0.0, 0.02), beard=(-0.008, -0.020), pulse=1, eyes=1, bk_flare=1),
]
# --- one of him, then more
SPLIT_ = [
    dict(b=(0, 0, 0), pitch=4, h_pitch=4, G2=(-0.180, -0.330, 0.560), A=(-0.20, -0.02, 1.0), LH=(0.080, -0.330, 0.620), show=(), flare=-0.01, m_lift=0.0, flut=(0.006, 0.6), pulse=1, eyes=0, bk=(0.02, 0.0, 0.0)),
    dict(b=(0, 0, -3), pitch=10, h_pitch=14, G2=(0.090, -0.350, 0.540), A=(0.34, -0.02, 1.0), LH=(-0.130, -0.320, 0.590), show=(), flare=-0.03, m_lift=-0.2, flut=(0.006, 1.6), pulse=1, eyes=0, bk=(0.04, 0.0, -0.02), bk_open=48.0),
    dict(b=(0, 0.020, 4), pitch=-12, h_pitch=-10, G2=(-0.640, -0.040, 0.760), A=(-0.34, 0.0, 1.0), LH=(0.660, -0.040, 0.820), palm=((0.90, 0.0, 0.45), AHEAD), show=OPEN + ("fore_r",), BK=(0.640, -0.200, 0.330), bw=1.0, bk_yaw=-10.0, bk_tilt=30.0,
         bk_open=0.0, flare=0.20, m_lift=1.0, flut=(0.018, 3.4), beard=(0.0, -0.050), pulse=2, eyes=2, glow=0.6, bk_flare=2),
    dict(b=(0, 0, 0), pitch=2, h_pitch=1, dG=(-0.030, 0.0, 0.010), dA=(-0.04, 0.0, 0.0), LH=(0.450, -0.080, 0.450), lw=0.6, show=(), bk=(0.0, 0.0, -0.02), flare=0.03, m_lift=0.2, flut=(0.006, 4.8), pulse=1, eyes=0),
]
MAKE = {"summon": SUMMON_, "well": WELL_, "clock": CLOCK_, "meteors": METEORS_, "split": SPLIT_}
# Decided by the view, as in his ordinary clips (VIEW_TWEAK): the same gesture, reached a little more to the side or ahead, so that in the views
# where he would stand between it and us the hand (LHV), the staff (GV) or the book (BKV, a place of its own) shows. (clip, view): x, y, z, or one per frame.
PLANT = {0: (-0.300, -0.300), 45: (-0.360, -0.120), 90: (-0.240, -0.420), 135: (-0.380, -0.120), 180: (-0.330, -0.160), 225: (-0.330, -0.130), 270: (-0.120, -0.420), 315: (-0.280, -0.280)}
SIDE = (0.180, 0.320, -0.030)            # ne, sw: out to his left, clear of the body
LHV = {
    ("summon", 90): (-0.050, -0.260, 0.020), ("summon", 135): SIDE, ("summon", 270): (0.0, -0.300, 0.100), ("summon", 315): (0.160, 0.260, 0.0),
    ("well", 90): (0.0, -0.060, 0.0), ("well", 135): {0: (0.200, 0.400, 0.0), 1: (0.140, 0.680, 0.060), 2: (0.140, 0.680, 0.060), 3: (0.220, 0.380, 0.0)}, ("well", 180): {0: (0.200, 0.240, 0.0), 1: (0.200, 0.240, 0.0), 2: (0.200, 0.240, 0.0), 3: (0.160, 0.200, 0.040)}, ("well", 270): {3: (0.0, -0.220, 0.0)}, ("well", 315): {3: (0.140, 0.120, 0.0)},
    ("clock", 45): {3: (0.060, -0.160, 0.0)}, ("clock", 90): {0: (-0.050, -0.260, 0.0), 3: (0.0, 0.240, -0.050)}, ("clock", 135): {0: SIDE}, ("clock", 270): {0: (0.0, -0.200, 0.0), 3: (0.0, 0.240, -0.050)},
    ("clock", 315): {0: (0.200, 0.200, 0.120)},
    ("meteors", 90): {0: (0.0, -0.200, 0.040), 3: (0.0, -0.120, 0.160), 4: (0.0, -0.120, 0.160)}, ("meteors", 135): {0: SIDE, 3: (-0.020, 0.680, 0.060), 4: (-0.020, 0.660, 0.060)},
    ("meteors", 180): {3: (0.060, 0.260, 0.060), 4: (0.060, 0.240, 0.060)}, ("meteors", 270): {1: (0.0, -0.420, -0.100), 2: (0.0, -0.420, -0.100)},
    ("meteors", 315): {0: (0.140, 0.200, 0.0), 1: (0.140, 0.100, 0.0), 2: (0.140, 0.100, 0.0), 3: (0.060, 0.160, 0.0), 4: (0.060, 0.160, 0.0)},
    ("split", 90): {2: (-0.060, 0.500, 0.0)}, ("split", 270): {2: (0.0, 0.340, 0.0)},
}
CUFF = {("well", 135): 1.55, ("well", 180): 1.55, ("meteors", 135): {3: 1.50, 4: 1.50}, ("meteors", 180): {3: 1.50, 4: 1.50}, ("meteors", 315): {3: 1.50, 4: 1.50}}     # (seen into, a sleeve would hide the hand)
GV = {("clock", 90): {0: (0.060, -0.260, 0.0)}, ("split", 45): {0: (0.200, -0.030, 0.0)}, ("split", 315): {1: (-0.150, -0.070, 0.0)}, ("split", 90): {2: (0.100, -0.380, 0.0)}, ("split", 270): {2: (0.100, -0.400, 0.0)}}
AV = {("split", 45): {0: (0.250, 0.0, 0.0)}, ("split", 315): {1: (-0.500, 0.0, 0.0)}}
BKV = {("summon", 270): (0.030, -0.500, 0.430), ("well", 90): (0.450, 0.560, 0.700), ("well", 135): (0.680, 0.120, 0.960), ("well", 180): (0.680, 0.0, 1.000), ("well", 270): (0.200, 0.540, 0.760), ("well", 315): (0.680, 0.150, 0.820),
       ("split", 270): (0.250, -0.500, 0.450)}


def at(table, clip, view, f):
    v = table.get((clip, view), (0.0, 0.0, 0.0))
    return V3(*(v.get(f, (0.0, 0.0, 0.0)) if isinstance(v, dict) else v))


def staff_rest(view):
    tw = VIEW_TWEAK[view]
    return G_REST * (tw["reach"], 1, 1) + (0, tw["gy"], tw.get("gz", 0.0))


def channels(anim, f, view_deg):
    if anim not in MAKE:
        return base_channels(anim, f, view_deg)
    C, S = base_pose(), dict(MAKE[anim][int(f)])
    x, y, z = S.pop("b", (0, 0, 0))
    S["b"] = (x, y, px_up(z))
    A = unitv(np.array(S.get("A", A_REST), dtype=float) + S.pop("dA", (0, 0, 0)) + at(AV, anim, view_deg, int(f)))
    if "plant" in S:                # its foot on the floor
        S.pop("plant")
        S["G2"] = V3(*PLANT[view_deg], 0.012) + A * STAFF_BELOW
    elif "G2" not in S:
        S["G2"] = staff_rest(view_deg) + V3(*S.pop("dG", (0, 0, 0)))
    if "LH" in S:
        S["LH"] = V3(*S["LH"]) + at(LHV, anim, view_deg, int(f))
        S.setdefault("lw", 1.0)
        c_ = CUFF.get((anim, view_deg))
        c_ = c_.get(int(f)) if isinstance(c_, dict) else c_
        if c_:
            S["cuff_l"] = c_
    S["G2"] = V3(*S["G2"]) + at(GV, anim, view_deg, int(f))
    if "BK" in S and (anim, view_deg) in BKV:
        S["BK"] = BKV[(anim, view_deg)]
    C.update(motes=None, f=-1, arm=0.62, nod_max=6.0)
    C.update(S, A=A)
    return C


T1 = time.time()
points = {}
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    AY = -1e5                       # seated on its row exactly as in archmage.py
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min()) + 0.4
    P0 = pose("idle", 0, deg)
    im0 = to_rgba(shade(cast(P0["W"]), P0)[0])
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in his ordinary pictures?
    if os.path.exists(was):
        a_ = load_rgba(was)
        o_ = (CELL - a_.shape[0]) // 2
        print(f"[archmage] {dname} against the still:", int((a_ != im0[CELL - a_.shape[0]:, o_:o_ + a_.shape[0]]).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        imgs, state = [], None
        for i in range(len(MAKE[clip])):
            P = pose(clip, i, deg)
            img, state, _ = shade(cast(P["W"]), P, state if clip != "split" and i == 2 else None)      # only the two that take turns lean on each other
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            m_ = min(xs.min(), ys.min(), CELL - 1 - xs.max())
            points.setdefault("_margin", {})[f"{dname} {clip} {i}"] = int(m_)
            if m_ < 3 or ys.max() != BOT_ROW:
                print(f"[archmage] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
            q = lambda p_: [int(round(float(v_))) for v_ in project(p_) - np.array([AX, BOT_ROW])]
            points.setdefault(clip, {}).setdefault(dname, []).append(dict(hand_r=q(P["hands"][0]), hand_l=q(P["hands"][1]), crystal=q(P["crystal"]), foot=q(P["staff_foot"]),
                                                                          book=q(P["book"]), face=q(P["face"])))
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[archmage] {dname} done ({time.time() - T1:.0f}s)", flush=True)
mg = points.pop("_margin")
w_ = min(mg, key=mg.get)
print(f"[archmage] cell {CELL}, ground point ({int(AX)}, {BOT_ROW}); smallest margin {mg[w_]} ({w_})")
if len(WANT) == 8 and "--clips" not in A_:
    json.dump(points, open(os.path.join(OUT_, "archmage_points.json"), "w"), separators=(",", ":"))
