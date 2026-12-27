"""The APEX BEAST IN A RAGE (unit id apex_beast_rage, 2026-12-27): the same bear, the same clips, drawn big (cell 144, feet on row 136).
A table over apex_beast.py's: his eyes burn red with a hot middle, the hackles stand up along his whole back, the lips are drawn off his
teeth and never quite close, he heaves for breath, and the coat is a little darker and redder. Nothing else about him changes."""
import os
import runpy

_B = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "apex_beast.py"))
_V, _r, paint = _B["V"], _B["_r"], _B["paint"]

# ---- the hackles: the crest of the hump, the spine and the nape stand on end; between the old clumps grow narrower ones
# (none beside the spear and the arrows: a clump that sways across a shaft makes it blink)
_T = [dict(t) for t in _V["tufts"]]
_CREST = _T[:8]
for _t in _CREST:
    _t.update(lift=0.135 if _t["t"] > 0.95 else 0.205 if _t["t"] > 0.3 else 0.165, len=_t["len"] * (0.86 if _t["t"] > 0.95 else 0.98), w=0.074, way=(_t["way"][0] * 0.6, -1, 0.1))
for _t in _T:
    if _t.get("host") == "neck" and abs(_t["ang"]) < 20:
        _t.update(lift=0.165, w=0.070)
_OUT = lambda t: 0.17 * max(0.0, 1 - ((t - 0.84) / 0.36) ** 2)            # (how far the hump lies over the trunk there)
for _i, (_tt, _a) in enumerate([(1.05, 24), (1.05, -24), (0.92, 14), (0.93, -15), (0.79, 20), (0.62, -16), (0.50, 15), (0.50, -13), (0.33, -13), (0.15, 9), (0.15, -10)]):
    _T.append(dict(t=_tt, ang=_a, out=_OUT(_tt) * (0.92 if abs(_a) > 18 else 1.0), len=0.17 + 0.05 * _r(_i + 40), w=0.060, th=0.042, way=(0.45 if _a > 0 else -0.45, -1, 0.1),
                   lift=0.125 if _tt > 1 else 0.185 if _tt > 0.4 else 0.145, reg="fur"))

# ---- the snarl: the upper lip hauled up off the gum, a row of teeth under it, two folds across the muzzle
_L = [dict(l, reg="wood") if l["name"] == "spearlash" else dict(l) for l in _V["lumps"]]        # (the iron band is lost in the hackles: it only blinked)
_L += [
    dict(name="gum", on="H", sym=True, kind="cone", path=[(0.112, -0.200, -0.105), (0.104, -0.300, -0.098), (0.074, -0.400, -0.092)], r=(0.026, 0.026), reg="mouth", grp="head", caster=False),
    dict(name="bite_a", on="H", sym=True, kind="cone", path=[(0.120, -0.225, -0.105), (0.122, -0.228, -0.160)], r=(0.020, 0.008), reg="teeth", grp="head", caster=False),
    dict(name="bite_b", on="H", sym=True, kind="cone", path=[(0.114, -0.288, -0.105), (0.116, -0.292, -0.165)], r=(0.021, 0.008), reg="teeth", grp="head", caster=False),
    dict(name="fold_a", on="H", sym=True, kind="cone", path=[(0.112, -0.250, 0.010), (0.066, -0.284, 0.066), (0.020, -0.298, 0.082)], r=(0.021, 0.017), reg="pale", grp="head", caster=False),
    dict(name="fold_b", on="H", sym=True, kind="cone", path=[(0.100, -0.330, -0.004), (0.058, -0.356, 0.046), (0.018, -0.366, 0.058)], r=(0.020, 0.016), reg="pale", grp="head", caster=False),
]

_S = dict(_V["big"])
V = {**_V, **_S}
_ATT = list(_V["attack"])
_ATT[2] = dict(_ATT[2], by=-0.020)                         # (reared up the hackles reach further back: he stands a hair further forward)
V.update(
    id="apex_beast_rage",
    attack=_ATT,
    big={},                          # (he is only ever drawn big)
    ramps=dict(_V["ramps"],
               fur=("361d13", "522d1b", "6f4327", "94603c"),
               furdk=("23130d", "361d13", "522d1b", "6f4327"),
               furdp=("1b110b", "23130d", "382016", "522d1b"),
               earin=("23130d",) * 4,
               mouth=("5e1512",) * 4),
    tufts=_T,
    lumps=_L,
    jaw_rest=17.0,
    head_at=(0.0, -0.49, 0.12), head_pitch=-1.0,             # (the open jaw clears his paws)
    eye_px=_S["eye_px3"],
    eye_px2=[(2, -1, "ff5a2a"), (3, -1, "ff5a2a"), (0, 0, "fff0c8"), (1, 0, "fff0c8"), (2, 0, "ffb060"), (3, 0, "e01e14"), (0, 1, "ff5a2a"), (1, 1, "ffb060"), (2, 1, "ff5a2a")],
    # idle: he heaves: two breaths where he took one, the jaw working, the head never quite still
    idle=[dict(breath=b, c_z=u / _B["BIG"], bx=0.008 * _B["_S"](f / 8), c=(0.0, 0.0, 1.2 * _B["_S"](f / 8)), head=(0.0, 0.0, 0.0), h=(hy, hp, 0.0), jaw=j, ears=(e, e), flare=fl)
          for f, (b, u, hy, hp, j, e, fl) in enumerate([
              (0.0, 0, 0, 0, 0, 14, 0), (0.7, 2, 1, -1, 3, 14, 0), (1.0, 3, 1, -2, 6, 14, 1), (0.5, 1, 0, 0, 3, 14, 1),
              (0.0, 0, 0, 1, 0, 14, 0), (0.7, 2, -1, 0, 4, 14, 0), (1.0, 3, -1, -1, 7, 14, 1), (0.4, 1, 0, 0, 2, 14, 1)])],
)
