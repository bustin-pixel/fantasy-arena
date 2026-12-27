"""The Wilds' boss, the DIRE ALPHA (unit id dire_alpha): a giant near-black dire wolf. Cell 160, foot anchor (80, 152).
A table for ../beast.py. Units: about the height of his hocks times three; forward is -Y, his left is +X.

WHO HE IS   not the Dire Wolf enlarged. His own body: a chest like a barrel and high withers over a tucked waist and lower
  hips, a thick neck carried forward so that the skull hangs LOW under a great mane of spiked hackles (some ninety blades of
  fur in rows, each a mass of its own: they rise, stir and flow with the neck), a heavy raised tail, forelegs like posts on
  broad paws with four toes and horn claws. The face: a heavy scowling brow, blood-red eyes, a long scarred muzzle, a wet
  nose, a snarl that never quite closes over bone-white fangs, one ear torn. An old slash of claws across his right flank,
  two shorter cuts on the left haunch.
COLOURS   the data's near-black #3f4550 going to black, its blood red #ef4444 for the eyes and nothing else.
CLIPS   idle: heavy breath, the mane stirring, a growl that lifts the lip. walk: a slow stalking four-beat prowl, the
  shoulders rolling. attack: he rears his head back, jaws wide, and tears down in a savage bite (frame 3), holds it and
  shakes. death: struck, he staggers, the forelegs give, he rolls on his side and the mane falls flat.
  extra: the howl (out/dire_alpha/enter/, facing s)."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)


def _h(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


TRUNK = [(-0.46, 0.05, 0.06, -0.01), (-0.38, 0.135, 0.145, -0.01), (-0.22, 0.215, 0.225, 0.0), (0.0, 0.255, 0.265, 0.0), (0.35, 0.220, 0.230, 0.02),
         (0.68, 0.295, 0.330, 0.0), (0.98, 0.340, 0.390, -0.02), (1.22, 0.300, 0.350, -0.01), (1.42, 0.17, 0.20, 0.0), (1.50, 0.05, 0.06, 0.0)]
NECK = [(-0.50, 0.25, 0.28, 0.0), (0.0, 0.285, 0.305, 0.0), (0.5, 0.255, 0.265, 0.0), (1.0, 0.205, 0.200, 0.0), (1.30, 0.11, 0.11, 0.0)]


def _at(secs, t):
    for a, b in zip(secs, secs[1:]):
        if t <= b[0]:
            q = (t - a[0]) / (b[0] - a[0])
            return [a[k] * (1 - q) + b[k] * q for k in (1, 2, 3)]
    return list(secs[-1][1:4])


# ------------------------------------------------------------------ the mane ---
_N = [0]


def _row(hose, secs, t, n, spread, ln, w, lay, grp, lay2=None, reg="mane", side_len=0.72, sink=0.80, off=0.0, hack=1.0, bend=0.16, th=0.55, flow=(0.0, 1.0, 0.0),
         centre=0.0, stir=1.0, tag="mn"):
    """n blades round a hose at t, fanned over +-spread degrees about its top (centre: about another angle)."""
    rx, rz, dz = _at(secs, t)
    out = []
    for i in range(n):
        u = 0.0 if n == 1 else 2.0 * i / (n - 1) - 1.0
        a = math.radians(centre + u * spread + off)
        k = _N[0]
        _N[0] += 1
        far = abs(u) if n > 1 else 0.0
        L = ln * (1 - (1 - side_len) * far ** 1.5) * (0.86 + 0.28 * _h(k))
        out.append(dict(name=f"{tag}{k}", kind="clump", on=f"{hose}@{t:g}", at=(rx * sink * math.sin(a), 0.0, dz + rz * sink * math.cos(a)),
                        out=(math.sin(a), 0.0, math.cos(a)), flow=flow, len=L, w=w * (0.88 + 0.24 * _h(k + 77)), th=th, lay=(lay if lay2 is None else lay + (lay2 - lay) * far) + 10 * (_h(k + 31) - 0.5),
                        side=9 * (_h(k + 13) - 0.5), bend=bend, reg=reg, grp=grp, hack=hack * (1 - 0.75 * far), stir=stir, ph=(round(8 * (1.6 * t + 0.30 * _h(k + 5))) % 8 + 0.5) / 8))
    return out


MANE = (
    _row("neck", NECK, 0.98, 7, 84, 0.25, 0.058, 34, "mane0", 52)
    + _row("neck", NECK, 0.74, 8, 104, 0.33, 0.064, 30, "mane1", 50)
    + _row("neck", NECK, 0.46, 9, 116, 0.40, 0.068, 27, "mane2", 50)
    + _row("neck", NECK, 0.16, 10, 122, 0.45, 0.072, 25, "mane0", 50)
    + _row("trunk", TRUNK, 1.02, 9, 100, 0.46, 0.074, 26, "mane1", 52)
    + _row("trunk", TRUNK, 0.82, 8, 78, 0.42, 0.070, 30, "mane2", 54)
    + _row("trunk", TRUNK, 0.62, 6, 50, 0.35, 0.064, 36, "mane0", 56)
    + _row("trunk", TRUNK, 0.42, 4, 32, 0.27, 0.058, 42, "mane1", 58)
    + _row("trunk", TRUNK, 0.22, 3, 20, 0.20, 0.052, 48, "mane2", 60)
    + _row("trunk", TRUNK, 0.02, 2, 9, 0.14, 0.046, 54, "mane0", 60)
)
# the ruff under the throat and down the chest, ashen; the shag of the belly
RUFF = (
    _row("neck", NECK, 0.86, 5, 56, 0.17, 0.052, 40, "mane2", reg="ash", centre=180.0, hack=0.3, tag="rf")
    + _row("neck", NECK, 0.62, 6, 62, 0.23, 0.058, 38, "mane0", reg="ash", centre=180.0, hack=0.3, tag="rf")
    + _row("neck", NECK, 0.36, 7, 68, 0.27, 0.062, 36, "mane1", reg="ash", centre=180.0, hack=0.3, tag="rf")
    + _row("neck", NECK, 0.10, 7, 68, 0.28, 0.064, 36, "mane2", reg="ash", centre=180.0, hack=0.3, tag="rf")
    + _row("trunk", TRUNK, 1.16, 6, 62, 0.25, 0.064, 44, "mane0", reg="ash", centre=180.0, hack=0.2, tag="rf")
    + _row("trunk", TRUNK, 0.98, 4, 40, 0.18, 0.060, 56, "mane1", reg="furdk", centre=180.0, hack=0.0, tag="bl")
    + _row("trunk", TRUNK, 0.80, 3, 34, 0.13, 0.066, 62, "mane2", reg="furdk", centre=180.0, hack=0.0, tag="bl")
    + _row("trunk", TRUNK, 0.52, 3, 30, 0.11, 0.060, 62, "mane0", reg="furdk", centre=180.0, hack=0.0, tag="bl")
)
TAIL = [(-0.12, 0.06, 0.06, 0.0), (0.0, 0.075, 0.075, 0.0), (0.35, 0.095, 0.095, 0.0), (0.7, 0.100, 0.100, 0.0), (0.95, 0.060, 0.060, 0.0), (1.05, 0.03, 0.03, 0.0)]
TAILF = (
    _row("tail", TAIL, 0.12, 5, 144, 0.19, 0.050, 66, "mane0", side_len=1.0, flow=(0, -1, 0), hack=0.3, tag="tf", sink=0.7)
    + _row("tail", TAIL, 0.32, 6, 150, 0.23, 0.054, 66, "mane1", side_len=1.0, flow=(0, -1, 0), hack=0.3, off=30, tag="tf", sink=0.7)
    + _row("tail", TAIL, 0.54, 6, 150, 0.25, 0.056, 68, "mane2", side_len=1.0, flow=(0, -1, 0), hack=0.3, tag="tf", sink=0.7)
    + _row("tail", TAIL, 0.76, 6, 150, 0.25, 0.054, 72, "mane0", side_len=1.0, flow=(0, -1, 0), hack=0.2, off=30, tag="tf", sink=0.7)
    + _row("tail", TAIL, 0.94, 5, 144, 0.22, 0.046, 80, "mane1", side_len=1.0, flow=(0, -1, 0), hack=0.1, tag="tf", sink=0.5)
)


def _tuft(name, on, at, out, flow, ln, w, lay, reg, grp, sym=True, **k):
    return dict(name=name, kind="clump", on=on, at=at, out=out, flow=flow, len=ln, w=w, lay=lay, reg=reg, grp=grp, sym=sym, **k)


CHEEKS = [
    _tuft("ck0", "H", (0.165, 0.05, 0.03), (1.0, 0.0, 0.10), (0.0, 1.0, 0.05), 0.24, 0.055, 38, "fur", "cheek"),
    _tuft("ck1", "H", (0.165, 0.02, -0.05), (1.0, 0.0, -0.30), (0.0, 1.0, -0.15), 0.27, 0.060, 36, "ash", "cheek"),
    _tuft("ck2", "H", (0.145, 0.00, -0.12), (0.80, 0.0, -0.65), (0.0, 1.0, -0.2), 0.25, 0.058, 36, "ash", "cheek"),
    _tuft("ck3", "H", (0.095, 0.00, -0.17), (0.40, 0.0, -1.0), (0.0, 1.0, -0.1), 0.22, 0.056, 40, "ash", "cheek"),
]
CREST = [dict(name=f"cr{i}", kind="clump", on="H", at=(x, y, z), out=(x * 1.2, -0.10, 1.0), flow=(x * 1.5, 1.0, 0.0), len=ln, w=0.046, lay=lay, reg="mane", grp="crest", hack=0.5,
              ph=_h(i + 60)) for i, (x, y, z, ln, lay) in enumerate([
                  (0.0, -0.085, 0.150, 0.15, 58), (-0.055, -0.045, 0.165, 0.17, 54), (0.060, -0.035, 0.165, 0.18, 54), (0.0, 0.015, 0.180, 0.24, 46),
                  (-0.070, 0.055, 0.170, 0.25, 42), (0.075, 0.060, 0.170, 0.26, 42), (0.0, 0.110, 0.165, 0.30, 36)])]
LEGF = [
    _tuft("el0", "ua_fl", (0.0, 0.10, -0.20), (0.15, 1.0, 0.0), (0, 0, -1), 0.14, 0.055, 55, "furdk", "legfur", stir=0.3),
    _tuft("el1", "ua_fl", (0.0, 0.08, -0.32), (0.10, 1.0, 0.0), (0, 0, -1), 0.13, 0.050, 58, "furdk", "legfur", stir=0.3),
]

_TOES = [(-0.082, -0.125, 0.042, 0.064, 0.13, 0.084), (-0.028, -0.158, 0.046, 0.064, 0.13, 0.092),
         (0.028, -0.158, 0.046, 0.064, 0.13, 0.092), (0.082, -0.125, 0.042, 0.064, 0.13, 0.084)]
_CLAWS = [((x, y - 0.045, 0.050), (x * 1.06, y - 0.115, 0.010)) for x, y, *_ in _TOES]


_HS = 1.14


def _hv(v):
    return tuple(c * _HS for c in v)


def _tooth(name, on, x, y, z0, z1, r, grp, lean=0.0, reg="tooth"):
    return dict(name=name, on=on, sym=True, kind="cone", path=[(x, y, z0), (x * 1.03, y - lean * 0.6, (z0 + z1) / 2), (x * 1.05, y - lean, z1)], r=(r, 0.006),
                reg=reg, grp=grp, caster=False)


V = dict(
    id="dire_alpha",
    cell=160,
    s_px=62.0,
    centre_y=-0.235,
    current={},
    outline="07080b",
    groups=["mane0", "mane1", "mane2", "cheek", "legfur", "crest"],
    ramps=dict(  # shadow, base, light, highlight
        fur=("1a1d24", "2a2e37", "3f4550", "5a6270"),
        furdk=("111318", "1a1d24", "2a2e37", "3f4550"),
        furdp=("111318", "1a1d24", "2a2e37", "3f4550"),
        pale=("2a2e37", "4b515c", "6f7681", "9aa0a9"),
        nose=("07080b", "111318", "2a2e37", "9aa0a9"),
        claw=("4b4740", "8b8474", "cbc4b0", "cbc4b0"),
        mouth=("380c11", "380c11", "380c11", "380c11"),
        teeth=("9a917a", "dcd5bc", "f5f1e2", "f5f1e2"),
        tooth=("9a917a", "dcd5bc", "f5f1e2", "f5f1e2"),           # the small ones: they win fewer pixels, so that dark shows between them
        earin=("2a171b", "2a171b", "2a171b", "2a171b"),
        mane=("0d0e12", "16181d", "262a32", "4b515c"),
        ash=("1a1d24", "343a45", "5a6270", "6f7681"),
        tongue=("5c1a20", "7a262c", "8c2d33", "8c2d33"),
        scar=("4d2f33", "74494b", "96696a", "96696a"),
    ),
    regions=[("tooth", 1.25, -0.10, 0.60, 9.0, -1, False), ("mane", 1.0, 0.02, 0.42, 0.80, 3, True), ("ash", 1.05, 0.02, 0.50, 0.84, 2, True), ("tongue", 1.4, 0.0, 0.55, 9.0, -1, False),
             ("scar", 1.35, 0.0, 0.50, 9.0, -1, True)],
    rims=dict(fur=3, furdk=3, furdp=3),
    line_soft=("0d0e12", ["mane0", "mane1", "mane2", "cheek", "legfur", "body", "crest", "head"]),
    t_hyst=0.13, ripple_flat=True,
    no_line=("scar", "tongue", "tooth"),
    eye=("ef4444", None),
    eyes_big=dict(
        cols={"r": "ef4444", "@": "ffc9b0", "g": "8a1a1c"}, tol=0.16,
        pat={(0, 0): ["..rr", "r@r.", "gg.."], (0, 1): ["rr..", ".r@r", "..gg"],
             (45, 1): ["rr..", "rr@r", ".ggg"], (45, 0): [".r", "@r", "gg"],
             (90, 1): ["rr..", "rr@r", ".ggg"],
             (315, 0): ["..rr", "r@rr", "ggg."], (315, 1): ["r.", "r@", "gg"],
             (270, 0): ["..rr", "r@rr", "ggg."]}),
    # the wet glint on his nose: two or three pixels that never change shape
    stamps=[dict(name="glint", on="H", inside=True, col="9aa0a9", hide=(135, 180, 225), tol=0.12, segs=[((-0.034, -0.612, -0.010), (0.004, -0.616, -0.010))])],
    trail=("2a2e37", "dcd5bc", "f5f1e2"),
    tones=dict(fur=(0.04, 0.48, 0.88), furdk=(0.04, 0.46, 0.80), furdp=(0.04, 0.46, 0.80), pale=(0.02, 0.55, 0.93)), far_drop=1,
    hip=(0.36, 0.89), sho=(-0.30, 1.01), zc=0.95, lie_z=0.28,
    trunk=TRUNK, trunk_n=2.0,
    lumps=[
        # ---- the head (origin: the middle of the skull)
        dict(name="skull", on="H", kind="loft", secs=[(0.25, 0.0, 0.08, 0.08), (0.17, 0.005, 0.185, 0.160), (0.03, 0.0, 0.225, 0.185), (-0.10, -0.010, 0.208, 0.152),
                                                       (-0.19, -0.025, 0.165, 0.112), (-0.27, -0.05, 0.10, 0.08)], reg="fur", grp="head"),
        dict(name="muzzle", on="H", kind="loft", secs=[(-0.08, -0.060, 0.150, 0.110, 2.4), (-0.20, -0.070, 0.126, 0.098, 2.5), (-0.34, -0.078, 0.107, 0.083, 2.6),
                                                        (-0.47, -0.084, 0.095, 0.074, 2.6), (-0.525, -0.086, 0.060, 0.054, 2.2)], reg="fur", grp="head"),
        dict(name="nose", on="H", size=(0.115, 0.080, 0.080), at=(0.0, -0.520, -0.036), n=(0.9, 0.9), reg="nose", grp="head", caster=False),
        dict(name="brow", on="H", sym=True, kind="cone", path=[(0.022, -0.262, 0.010), (0.085, -0.225, 0.052), (0.145, -0.165, 0.092), (0.175, -0.085, 0.105)], r=(0.040, 0.030), flat=1.0, up=(0, 0, 1), reg="furdk", grp="head", caster=True),
        dict(name="cheekb", on="H", sym=True, size=(0.17, 0.26, 0.22), at=(0.130, -0.02, -0.070), reg="fur", grp="head", caster=False),
        dict(name="palate", on="H", size=(0.180, 0.36, 0.08), at=(0.0, -0.265, -0.140), reg="mouth", grp="head", caster=False),
        dict(name="jaw", on="J", kind="loft", secs=[(0.00, -0.135, 0.120, 0.055), (-0.14, -0.180, 0.098, 0.050), (-0.33, -0.184, 0.078, 0.040),
                                                    (-0.465, -0.180, 0.060, 0.034), (-0.505, -0.174, 0.03, 0.02)], reg="pale", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.150, 0.38, 0.055), at=(0.0, -0.255, -0.148), reg="mouth", grp="jaw", caster=False),
        dict(name="tongue", on="J", size=(0.080, 0.28, 0.036), at=(0.0, -0.225, -0.140), reg="tongue", grp="jaw", caster=False),
        _tooth("cu", "H", 0.078, -0.400, -0.120, -0.262, 0.023, "head", -0.012, "teeth"),
        _tooth("cl", "J", 0.050, -0.476, -0.165, -0.092, 0.014, "jaw", 0.0),
        _tooth("b0", "J", 0.066, -0.365, -0.165, -0.134, 0.015, "jaw"),
        _tooth("b1", "J", 0.080, -0.285, -0.165, -0.134, 0.015, "jaw"),
        _tooth("t0", "H", 0.092, -0.325, -0.130, -0.182, 0.018, "head"),
        _tooth("t1", "H", 0.101, -0.255, -0.130, -0.186, 0.019, "head"),
        _tooth("t2", "H", 0.110, -0.190, -0.128, -0.176, 0.018, "head"),
        _tooth("i0", "H", 0.015, -0.512, -0.130, -0.164, 0.016, "head"),
        _tooth("i1", "H", 0.043, -0.498, -0.130, -0.166, 0.016, "head"),
        # the ears: the left whole, the right torn
        dict(name="ear_l", on="EL", kind="cone", path=[_hv((0.128, 0.055, 0.110)), _hv((0.172, 0.090, 0.262)), _hv((0.200, 0.160, 0.415))], r=(0.116, 0.010), flat=0.50, reg="furdk", grp="ear", caster=False),
        dict(name="ear_r", on="ER", kind="cone", path=[_hv((-0.128, 0.055, 0.110)), _hv((-0.150, 0.084, 0.222)), _hv((-0.156, 0.130, 0.335))], r=(0.116, 0.016), flat=0.50, reg="furdk", grp="ear", caster=False),
        dict(name="ear_rb", on="ER", kind="cone", path=[_hv((-0.165, 0.065, 0.130)), _hv((-0.204, 0.090, 0.202)), _hv((-0.232, 0.122, 0.278))], r=(0.070, 0.008), flat=0.55, reg="furdk", grp="ear", caster=False),
    ] + CHEEKS + CREST + MANE + RUFF + TAILF + LEGF,
    head_at=(0.0, -0.50, 0.10), head_pitch=12.0, head_scale=1.14, jaw_rest=16.0,
    jaw_at=(0.0, -0.03, -0.120), ear_at=(0.140, 0.055, 0.12),
    eyes=((0.116, -0.225, 0.028), (0.6, -1.0, 0.25)),
    neck=dict(at=(0.0, -0.10, 0.06), d0=(0.0, -0.90, 0.40), to=(0.0, 0.10, -0.01), d1=(0.0, -0.98, -0.10), secs=NECK),
    tail=dict(at=(0.0, 0.22, 0.10), d0=(0.0, 1.0, 0.15), vec=(0.0, 0.215, -0.40), d1=(0.0, 0.0, -1.0), secs=TAIL),
    fore=dict(joint=(0.215, 0.0, -0.16), ua=0.385, fa=0.385, wrist=(0.0, 0.03, 0.10), pole=(0.06, 1.0, 0.0),
              ua_sec=[(0.16, 0.06, 0.09), (0.08, 0.120, 0.18), (0.0, 0.150, 0.215), (-0.18, 0.126, 0.150), (-0.385, 0.100, 0.110)],
              fa_sec=[(0.02, 0.100, 0.110), (-0.18, 0.090, 0.096), (-0.385, 0.084, 0.090)],
              paw=dict(size=(0.215, 0.23, 0.13), at=(0.0, -0.030, 0.065)), toes=_TOES, claws=_CLAWS, claw_r=(0.020, 0.006),
              lower="furdk", upper="fur", paw_reg="furdk"),
    hind=dict(joint=(0.180, 0.03, -0.08), ua=0.37, fa=0.37, wrist=(0.0, 0.14, 0.33), pole=(0.05, -1.0, 0.30),
              ua_sec=[(0.18, 0.05, 0.08), (0.10, 0.125, 0.18), (0.0, 0.160, 0.235), (-0.16, 0.128, 0.170), (-0.28, 0.100, 0.122), (-0.37, 0.086, 0.098)],
              fa_sec=[(0.02, 0.086, 0.098), (-0.18, 0.078, 0.084), (-0.37, 0.076, 0.080)],
              paw=dict(size=(0.205, 0.22, 0.12), at=(0.0, -0.030, 0.060)), mt=(0.080, 0.086), toes=_TOES, claws=_CLAWS, claw_r=(0.018, 0.006),
              lower="furdk", upper="fur", paw_reg="furdk"),
    paws=dict(fl=(0.215, -0.430, 7.0), fr=(-0.215, -0.350, -7.0), hl=(0.170, 0.430, 1.0), hr=(-0.170, 0.530, -1.0)),
    gaps=dict(leg_body=0.034, head_body=0.030),
    gap_list=[("mane0", "mane1", 0.030), ("mane0", "mane2", 0.030), ("mane1", "mane2", 0.030), ("body", "mane0", 0.030), ("body", "mane1", 0.030), ("body", "mane2", 0.030),
              ("head", "mane0", 0.030), ("head", "mane1", 0.030), ("head", "mane2", 0.030), ("ear", "mane0", 0.030), ("ear", "mane1", 0.030), ("ear", "mane2", 0.030),
              ("head", "cheek", 0.030), ("jaw", "cheek", 0.030), ("cheek", "mane0", 0.030), ("cheek", "mane1", 0.030),
              ("cheek", "mane2", 0.030), ("head", "crest", 0.020), ("crest", "mane0", 0.030), ("ear", "crest", 0.020)],
    idle=[dict(breath=b, c_z=u, tail=(ts, 0.0), ears=(0.0, er), h=(0.0, hp, 0.0), jaw=j, ripple=(3.0, f / 8))
          for f, (b, u, er, hp, j, ts) in enumerate([(0.0, 0, 0, 0, 0, 0), (0.5, 0, 0, 0, 0, 5), (1.0, 1, 0, -1, 4, 5), (1.0, 1, 0, -1, 4, 5), (1.0, 1, 0, -1, 4, 0),
                                                     (1.0, 1, 26, -1, 4, -5), (0.5, 0, 26, 0, 0, -5), (0.0, 0, 0, 0, 0, -5)])],
    # a slow four-beat prowl
    gait=dict(duty=0.62, stride=0.46, lift=0.17, flex=44.0, phase=dict(hl=0.0, fl=0.75, hr=0.5, fr=0.25), hind_fwd=-0.02),
    walk=[dict(bz=bz, bzu=-0.03, c=(4.0 * _C((f - 1) / 8), 0.0, 3.0 * _S((f - 1) / 8)), p=(-3.5 * _C((f - 1) / 8), 0.0, -2.0 * _S((f - 1) / 8)),
               head=(0.0, -0.02, -0.05 + 0.014 * hz), h=(-3.0 * _C((f - 1) / 8), 1.0, 0.0), tail=(6.0 * _C((f - 2) / 8), -4.0 + tl), ears=(10.0, 10.0), ripple=(4.0, f / 8))
          for f, (bz, hz, tl) in enumerate([(0, 0, 0), (-1, -1, 2), (0, 0, 2), (1, 1, 0), (0, 0, 0), (-1, -1, 2), (0, 0, 2), (1, 1, 0)])],
    attack=[
        None,
        dict(by=0.030, bz=-1, rise=3, p=(0, -2, 0), c=(0, -4, 0), head=(0.0, 0.05, 0.07), h=(0, -14, 0), jaw=10, ears=(24, 24), tail=(0.0, -2.0), hackles=8, ripple=(3.0, 0.15)),
        dict(by=0.030, bz=-4, rise=6, p=(0, -4, 0), c=(0, -8, 0), head=(0.0, 0.09, 0.17), h=(0, -30, 0), jaw=34, ears=(38, 38), tail=(0.0, -4.0), hackles=16, ripple=(3.0, 0.3)),
        dict(by=-0.015, bz=-2, rise=-3, c=(0, 6, 0), c_y=-0.02, head=(0.0, -0.03, -0.10), h=(0, -1, 0), jaw=17, ears=(44, 44), tail=(0.0, 4.0), hackles=18, ripple=(3.0, 0.45)),
        dict(by=-0.015, bz=-2, rise=-3, c=(3, 7, 3), c_y=-0.02, head=(0.03, -0.02, -0.11), h=(9, 4, 13), jaw=-8, ears=(44, 44), tail=(7.0, 4.0), hackles=16, ripple=(5.0, 0.6)),
        dict(by=-0.012, bz=-2, rise=-2, c=(-3, 5, -3), c_y=-0.02, head=(-0.03, -0.02, -0.09), h=(-9, 4, -12), jaw=-6, ears=(36, 36), tail=(-7.0, 2.0), hackles=12, ripple=(5.0, 0.75)),
        dict(by=0.0, bz=-1, head=(0.0, -0.01, -0.03), h=(0, 4, 0), jaw=0, ears=(14, 14), tail=(0.0, 0.0), hackles=5, ripple=(3.0, 0.9)),
        None,
    ],
    trail_bulge=(0.0, 0.0, 0.0),
    death=[
        None,
        dict(bz=-4, by=0.02, rise=4, c=(0, -5, 6), head=(0.0, 0.04, 0.10), h=(10, -26, 8), jaw=26, ears=(36, 36), tail=(0.0, -6.0), hackles=16, ripple=(3.0, 0.2)),
        dict(bzu=-0.16, rise=-5, c=(0, 3, -4), p=(0, 0, 4), head=(0.0, 0.03, 0.03), h=(6, -8, 4), jaw=14, ears=(46, 46), tail=(0.0, 0.0), fall=0.10, free=0.15, hackles=4, ripple=(3.0, 0.4)),
        dict(bzu=-0.34, rise=-4, c=(0, 2, 0), head=(0.0, 0.02, 0.10), h=(4, -6, 2), jaw=9, ears=(50, 50), tail=(0.0, 3.0), fall=0.36, free=0.5, hackles=-8, ripple=(2.0, 0.6)),
        dict(bzu=-0.44, h=(0, 4, 0), jaw=6, ears=(50, 50), tail=(0.0, 4.0), fall=0.72, free=0.9, blink=1, hackles=-14),
        dict(bzu=-0.44, h=(0, 8, 0), jaw=4, ears=(50, 50), tail=(0.0, 4.0), fall=1.04, free=1.0, blink=1, hackles=-18),
        dict(bzu=-0.44, h=(0, 8, 0), jaw=4, ears=(50, 50), tail=(0.0, 4.0), fall=1.0, free=1.0, blink=1, hackles=-18),
        dict(bzu=-0.44, h=(0, 8, 0), jaw=4, ears=(50, 50), tail=(0.0, 4.0), fall=1.0, free=1.0, blink=1, hackles=-18),
    ],
    limp=dict(down_f=(0.02, -0.18, -0.62, 40), down_h=(0.02, -0.04, -0.58, 35), up_f=(0.34, -0.28, -0.50, 45), up_h=(0.34, -0.10, -0.48, 40)),
    dead_head=(0.06, 0.02, -0.18),
    turn={0: 42.0, 180: -42.0},
)

# ------------------------------------------------------------------- the howl ---
_H = lambda jw, ph, hp=0.0, bz=0: dict(by=0.030, bz=bz - 4, rise=5, p=(0, -5, 0), c=(0, -10, 0), head=(0.0, 0.14, 0.33), h=(0, -70 + hp, 0), jaw=jw, ears=(46, 46), tail=(0.0, -10.0),
                                       hackles=14, breath=1.0, blink=1, ripple=(7.0, ph))
V["extra"] = dict(howl=dict(dirs=("s",), per_row=5, frames=[
    None,
    dict(bz=-2, c=(0, 3, 0), head=(0.0, 0.0, -0.10), h=(0, 6, 0), jaw=-6, ears=(26, 26), tail=(0.0, -4.0), hackles=16, ripple=(3.0, 0.12)),
    dict(by=0.02, bz=-3, rise=4, p=(0, -3, 0), c=(0, -5, 0), head=(0.0, 0.08, 0.17), h=(0, -34, 0), jaw=2, ears=(38, 38), tail=(0.0, -8.0), hackles=16, breath=0.6, ripple=(4.0, 0.25)),
    _H(26, 0.40, 2), _H(31, 0.60), _H(28, 0.93, 1.5), _H(32, 1.27, -1.0),
    dict(by=0.015, bz=-2, rise=3, p=(0, -2, 0), c=(0, -3, 0), head=(0.0, 0.06, 0.13), h=(0, -27, 0), jaw=6, ears=(38, 38), tail=(0.0, -6.0), hackles=16, breath=0.4, ripple=(4.0, 0.5)),
    dict(by=-0.02, bz=-2, c=(0, 4, 0), head=(0.0, -0.02, -0.02), h=(0, -11, 0), jaw=11, ears=(44, 44), tail=(0.0, 0.0), hackles=22, ripple=(3.0, 0.7)),
    None]))


# ------------------------------------------- too fast to see: his entrance, 2026-12-26 ---
# the run: 0 stretched out, 1 the forelegs take the ground, 2 bunched up, 3 the hind legs drive; 4 he digs in, 5 coiled for the next spring
V["extra"]["dash"] = dict(dirs=("e", "w", "se", "sw"), cell=208, air=(0, 2), per_row=3, frames=[
    dict(bzu=0.10, by=-0.05, rise=2, head=(0.0, -0.14, -0.14), h=(0, 6, 0), jaw=8, ears=(52, 52), tail=(0.0, 46.0), hackles=-10, ripple=(5.0, 0.0),
         paws=dict(fl=(0, -0.44, 0.40, 8), fr=(0, -0.36, 0.30, 8), hl=(0, 0.46, 0.34, 100), hr=(0, 0.40, 0.26, 100))),
    dict(bzu=-0.08, by=-0.04, rise=-10, head=(0.0, -0.12, -0.12), h=(0, -4, 0), jaw=6, ears=(52, 52), tail=(0.0, 50.0), hackles=-10, ripple=(5.0, 0.25),
         paws=dict(fl=(0, -0.14, 0.0), fr=(0, 0.06, 0.0), hl=(0, 0.22, 0.42, 95), hr=(0, 0.14, 0.34, 95))),
    dict(bzu=0.02, by=0.0, rise=-4, p=(0, 14, 0), c=(0, -8, 0), head=(0.0, -0.08, -0.08), h=(0, 2, 0), jaw=4, ears=(52, 52), tail=(0.0, 34.0), hackles=-6, ripple=(5.0, 0.5),
         paws=dict(fl=(0, 0.26, 0.26, 70), fr=(0, 0.32, 0.20, 70), hl=(0, -0.24, 0.12, 20), hr=(0, -0.30, 0.18, 20))),
    dict(bzu=-0.08, by=-0.02, rise=14, head=(0.0, -0.12, -0.14), h=(0, 14, 0), jaw=8, ears=(52, 52), tail=(0.0, 26.0), hackles=-10, ripple=(5.0, 0.75),
         paws=dict(fl=(0, -0.18, 0.44, 40), fr=(0, -0.08, 0.36, 40), hl=(0, 0.10, 0.0), hr=(0, 0.02, 0.0))),
    dict(bzu=-0.24, by=0.12, rise=6, p=(0, -8, 0), head=(0.0, -0.02, -0.12), h=(0, 4, 0), jaw=-6, ears=(40, 40), tail=(0.0, 22.0), hackles=20, ripple=(5.0, 0.3),
         paws=dict(fl=(0.05, -0.22, 0), fr=(-0.05, -0.16, 0), hl=(0.03, -0.10, 0), hr=(-0.03, -0.06, 0))),
    dict(bzu=-0.30, by=0.08, rise=2, p=(0, -4, 0), head=(0.0, -0.06, -0.20), h=(0, 6, 0), jaw=2, ears=(44, 44), tail=(0.0, 14.0), hackles=22, ripple=(4.0, 0.6),
         paws=dict(fl=(0.04, -0.10, 0), fr=(-0.04, -0.06, 0), hl=(0.03, -0.06, 0), hr=(-0.03, -0.02, 0)))])
# he stops in front of you: 0-1 skidded down on to his chest, 2 the head comes up, 3-6 the roar, straight at you, 7 the jaws close
_R = lambda jw, yw, ph, hp=0.0: dict(by=-0.02, bzu=-0.05, rise=4, c=(yw * .3, -4, yw * .3), head=(0.0, -0.06, 0.10), h=(yw, -22 + hp, yw * .5), jaw=jw, ears=(50, 50), tail=(0.0, -6.0),
                                     hackles=26, breath=1.0, ripple=(8.0, ph), paws=dict(fl=(0.09, -0.06, 0), fr=(-0.09, -0.06, 0)))
V["extra"]["roar"] = dict(dirs=("s",), per_row=5, frames=[
    dict(bzu=-0.30, by=0.10, rise=-4, head=(0.0, -0.02, -0.14), h=(0, 0, 0), jaw=-8, ears=(48, 48), tail=(0.0, 24.0), hackles=24, ripple=(6.0, 0.0),
         paws=dict(fl=(0.16, -0.18, 0), fr=(-0.16, -0.14, 0), hl=(0.06, -0.04, 0), hr=(-0.06, 0.0, 0))),
    dict(bzu=-0.22, by=0.06, rise=-2, head=(0.0, -0.02, -0.12), h=(0, -2, 0), jaw=0, ears=(48, 48), tail=(0.0, 14.0), hackles=26, ripple=(6.0, 0.2),
         paws=dict(fl=(0.14, -0.14, 0), fr=(-0.14, -0.12, 0), hl=(0.04, -0.03, 0), hr=(-0.04, 0.0, 0))),
    dict(bzu=-0.12, by=0.02, rise=2, c=(0, -2, 0), head=(0.0, -0.03, 0.0), h=(0, -12, 0), jaw=16, ears=(50, 50), tail=(0.0, 4.0), hackles=26, breath=0.6, ripple=(6.0, 0.4),
         paws=dict(fl=(0.11, -0.10, 0), fr=(-0.11, -0.10, 0))),
    _R(36, 0, 0.0), _R(40, 7, 0.25, -2), _R(37, 0, 0.5), _R(40, -7, 0.75, -2),
    dict(bz=-2, by=-0.01, head=(0.0, -0.02, 0.02), h=(0, -8, 0), jaw=8, ears=(40, 40), tail=(0.0, 0.0), hackles=16, ripple=(4.0, 0.8), paws=dict(fl=(0.05, -0.03, 0), fr=(-0.05, -0.03, 0))),
    None])

# ------------------------------------------------- his big moves (engine/BossMoves), 2026-12-26 ---
_ALL = ("s", "se", "e", "ne", "n", "nw", "w", "sw")
V["extra"]["dash"]["dirs"] = _ALL
V["extra"]["cry"] = dict(V["extra"]["roar"], dirs=_ALL, cell=208)          # the same roar, to all sides
# in his jaws: 0 he sinks down, 1-2 crouched, teeth bare, the haunches treading; 3 the spring, 4 the bite; 5 shut on it, 6 the head comes up with it,
# 7-9 he shakes it (left, middle, right), 10 he flings it away, 11 hurt: the jaws fly open, 12 the still
_SH = lambda s, ph: dict(by=-0.01, bzu=-0.05, rise=4, c=(9 * s, -3, 9 * s), head=(0.09 * s, -0.02, 0.07), h=(34 * s, -9, 24 * s), jaw=3, ears=(48, 48), tail=(-9.0 * s, 2.0), hackles=24,
                         breath=0.5, ripple=(8.0, ph), paws=dict(fl=(0.10, -0.06, 0), fr=(-0.10, -0.06, 0)))
V["extra"]["jaws"] = dict(dirs=_ALL, cell=208, air=(3,), per_row=5, hold=(0.0, -0.40, -0.13), frames=[
    dict(bzu=-0.10, by=0.03, rise=-2, head=(0.0, -0.05, -0.05), h=(0, -4, 0), jaw=-2, ears=(40, 40), tail=(0.0, 8.0), hackles=16, ripple=(3.0, 0.0), paws=dict(fl=(0.05, -0.05, 0), fr=(-0.05, -0.03, 0))),
    dict(bzu=-0.25, by=0.07, rise=-3, p=(3, 0, 0), head=(0.0, -0.10, -0.03), h=(0, -13, 0), jaw=8, ears=(52, 52), tail=(6.0, 20.0), hackles=28, breath=0.4, ripple=(4.0, 0.2),
         paws=dict(fl=(0.09, -0.12, 0), fr=(-0.09, -0.08, 0), hl=(0.04, -0.07, 0), hr=(-0.04, -0.03, 0))),
    dict(bzu=-0.27, by=0.09, rise=-4, p=(-3, 0, 0), head=(0.0, -0.10, -0.03), h=(0, -13, 0), jaw=11, ears=(52, 52), tail=(-6.0, 20.0), hackles=28, breath=0.8, ripple=(4.0, 0.6),
         paws=dict(fl=(0.09, -0.12, 0), fr=(-0.09, -0.08, 0), hl=(0.04, -0.07, 0), hr=(-0.04, -0.03, 0))),
    dict(bzu=0.12, by=-0.06, rise=6, head=(0.0, -0.14, -0.06), h=(0, -16, 0), jaw=36, ears=(52, 52), tail=(0.0, 44.0), hackles=6, ripple=(6.0, 0.0),
         paws=dict(fl=(0.05, -0.42, 0.42, 10), fr=(-0.05, -0.34, 0.34, 10), hl=(0, 0.46, 0.30, 100), hr=(0, 0.40, 0.24, 100))),
    dict(bzu=-0.13, by=-0.05, rise=-5, head=(0.0, -0.16, -0.05), h=(0, -13, 0), jaw=32, ears=(52, 52), tail=(0.0, 34.0), hackles=22, ripple=(6.0, 0.3),
         paws=dict(fl=(0.09, -0.16, 0), fr=(-0.09, -0.10, 0), hl=(0, 0.10, 0.05, 40), hr=(0, 0.04, 0.0))),
    dict(bzu=-0.13, by=-0.02, rise=-4, head=(0.0, -0.12, -0.08), h=(0, -4, 0), jaw=4, ears=(50, 50), tail=(0.0, 16.0), hackles=24, ripple=(6.0, 0.5),
         paws=dict(fl=(0.10, -0.12, 0), fr=(-0.10, -0.08, 0))),
    dict(bzu=-0.03, by=0.01, rise=5, c=(0, -4, 0), head=(0.0, -0.02, 0.12), h=(0, -16, 0), jaw=3, ears=(48, 48), tail=(0.0, 2.0), hackles=24, breath=0.5, ripple=(6.0, 0.7),
         paws=dict(fl=(0.09, -0.06, 0), fr=(-0.09, -0.06, 0))),
    _SH(1, 0.0),
    dict(by=-0.02, bzu=-0.07, rise=2, c=(0, 0, 0), head=(0.0, -0.07, 0.01), h=(0, -4, 0), jaw=3, ears=(48, 48), tail=(0.0, 4.0), hackles=24, breath=0.8, ripple=(8.0, 0.25),
         paws=dict(fl=(0.10, -0.06, 0), fr=(-0.10, -0.06, 0))),
    _SH(-1, 0.5),
    dict(by=0.0, bzu=-0.05, rise=5, c=(14, -5, 10), head=(0.10, 0.0, 0.18), h=(40, -26, 20), jaw=38, ears=(50, 50), tail=(-10.0, -2.0), hackles=24, ripple=(8.0, 0.8),
         paws=dict(fl=(0.10, -0.05, 0), fr=(-0.10, -0.06, 0))),
    dict(by=0.07, bzu=-0.08, rise=7, c=(-6, -7, -4), head=(-0.04, 0.09, 0.16), h=(-16, -30, -10), jaw=32, ears=(54, 54), tail=(4.0, 20.0), hackles=-6, blink=1, ripple=(6.0, 0.4),
         paws=dict(fl=(0.08, 0.04, 0), fr=(-0.08, 0.05, 0))),
    None])


# ------------------------------------------------------------------- markings ---
def _seg(np, u, v, a, b, w):
    """Distance to the segment a-b in the (u, v) chart, tapering towards its ends: True inside a cut of half-width w."""
    du, dv = b[0] - a[0], b[1] - a[1]
    t = np.clip(((u - a[0]) * du + (v - a[1]) * dv) / (du * du + dv * dv), 0.0, 1.0)
    d = np.hypot(u - (a[0] + du * t), v - (a[1] + dv * t))
    return d < w * (0.45 + 0.55 * np.sin(math.pi * np.clip(t, 0.02, 0.98)) ** 0.6)


def paint(names, x, y, z, reg, R, np):
    fur = reg == R["fur"]
    tr = names == "trunk"
    reg[tr & (z < -0.17)] = R["furdk"]                           # the belly in shadow
    reg[tr & fur & (z > 0.17) & (np.abs(x) < 0.16)] = R["furdk"]   # the saddle
    reg[tr & (y > 0.30) & (z > 0.02 + 0.30 * (0.62 - np.clip(y, 0, 0.62)))] = R["mane"]
    nk = names == "neck"
    reg[nk] = R["mane"]
    reg[nk & (z < -0.10)] = R["ash"]
    reg[tr & (y > 1.05)] = R["mane"]
    reg[tr & (y > 1.05) & (z < -0.02)] = R["ash"]
    reg[names == "tail"] = R["mane"]
    # the slash across his right flank: three claws, long healed (x < 0 is his right; the chart is (y along, z up))
    fl = tr & (x < 0)
    s = 0.67                                                       # the trunk's length: y runs 0..1 over it
    for a, b, w in (((0.18, 0.13), (0.62, -0.12), 0.013), ((0.30, 0.15), (0.72, -0.08), 0.015), ((0.44, 0.15), (0.80, -0.03), 0.012)):
        reg[fl & _seg(np, y * s, z, (a[0] * s, a[1]), (b[0] * s, b[1]), w)] = R["scar"]
    # two cuts on the left thigh
    th = names == "ua_hl"
    for a, b in (((-0.10, -0.02), (0.05, -0.14)), ((-0.06, 0.03), (0.09, -0.08))):
        reg[th & (x > 0) & _seg(np, y, z, a, b, 0.012)] = R["scar"]
    # the legs darken downwards, with a ragged edge (no seam at the elbow)
    for leg, zz in (("fl", -0.22), ("fr", -0.22), ("hl", -0.23), ("hr", -0.23)):
        m = names == "ua_" + leg
        w = _tuftwave(np, -z[m], np.arctan2(x[m], y[m]) * 0.13, 0.062, 0.16)
        q = reg[m]
        q[(q == R["fur"]) & (z[m] < zz + 0.055 * w)] = R["furdk"]
        reg[m] = q
    # the face: grizzled along the lips and the cheeks, dark down the bridge
    mz = names == "muzzle"
    sk = names == "skull"
    reg[sk & (np.abs(x) < 0.030 + 0.25 * np.clip(y + 0.20, 0, 1)) & (z > 0.02)] = R["furdk"]
    for hd in (sk, mz):
        reg[hd & (((np.abs(x) - 0.118) / 0.062) ** 2 + ((y + 0.215) / 0.075) ** 2 + ((z - 0.015) / 0.050) ** 2 < 1.0)] = R["mane"]
    reg[mz & (z < -0.075)] = R["pale"]
    reg[mz & (z > 0.005) & (np.abs(x) < 0.05)] = R["furdk"]
    for n in ("cheekb_l", "cheekb_r"):
        reg[(names == n) & (z < -0.09)] = R["ash"]
    # two old cuts across the muzzle's bridge
    for k in (0.0, 0.075):
        reg[mz & (z > -0.10) & _seg(np, x, y, (-0.11, -0.25 - k), (0.10, -0.37 - k), 0.012)] = R["scar"]
    for n, sg in (("ear_l", 1.0), ("ear_r", -1.0)):
        e = names == n
        xx, yy, zz = np.abs(x) / 1.14, y / 1.14, z / 1.14
        ax = xx - (0.128 + (0.24 if n == "ear_l" else 0.12) * (zz - 0.11))
        reg[e & (yy < 0.058 + (0.26 if n == "ear_l" else 0.27) * (zz - 0.11)) & (zz > 0.14) & (zz < (0.36 if n == "ear_l" else 0.29)) & (np.abs(ax) < 0.060 * ((0.44 if n == "ear_l" else 0.37) - zz) / 0.28)] = R["earin"]
    # the lines between the toes
    for leg in ("fl", "fr", "hl", "hr"):
        pw = names == "paw_" + leg
        for cx in (-0.055, 0.0, 0.055):
            reg[pw & (y < -0.105) & (np.abs(x - cx) < 0.0075) & (z > 0.012)] = R["mouth"] if False else R["furdk"]
    return reg


def _tuftwave(np, u, w, cw, ln):
    """A chevron saw over the skin: u the way the fur lies, w across it. -1..1."""
    q = w / cw
    c = np.floor(q)
    lo = np.abs(q - c - 0.5) * 2.0
    ph = np.sin(c * 12.9898 + 4.1414) * 43758.5453
    ph = ph - np.floor(ph)
    p = u / ln + ph + 0.45 * lo
    return 2.0 * (p - np.floor(p)) - 1.0


def bias(names, x, y, z, reg, R, np):
    """How the fur breaks up the tone steps: ragged tufts on the body and the legs; every blade of the mane dark at its root, light at its tip."""
    out = np.zeros(len(x))
    tr = names == "trunk"
    out[tr] = 0.20 * _tuftwave(np, -y[tr] * 0.67, np.arctan2(x[tr], z[tr]) * 0.30, 0.092, 0.20)
    out[(tr | (names == "neck")) & (reg == R["ash"])] = -0.35
    out[(tr | (names == "neck")) & (reg == R["mane"])] = -0.30         # the skin between the blades lies in their shadow
    for leg in ("fl", "fr", "hl", "hr"):
        for n, r in (("ua_", 0.16), ("fa_", 0.10)):
            m = names == n + leg
            out[m] = 0.15 * _tuftwave(np, -z[m], np.arctan2(x[m], y[m]) * r, 0.075, 0.15)
    for leg, z0 in (("fl", 0.02), ("fr", 0.02), ("hl", 0.04), ("hr", 0.04)):      # the shoulder and the thigh grow out of the body: no bright cap on top of them
        m = names == "ua_" + leg
        out[m] -= 0.45 * np.clip((z[m] - z0 + 0.10) / 0.16, 0.0, 1.0)
    sk = names == "skull"
    out[sk] = 0.22 * _tuftwave(np, y[sk], x[sk], 0.062, 0.13)
    cl = np.char.startswith(names.astype(str), "mn") | np.char.startswith(names.astype(str), "tf") | np.char.startswith(names.astype(str), "rf") | np.char.startswith(names.astype(str), "ck")
    out[cl] = 0.55 * (y[cl] - 0.60)
    cr = np.char.startswith(names.astype(str), "cr")
    out[cr] = 0.60 * (y[cr] - 0.95)
    return out
