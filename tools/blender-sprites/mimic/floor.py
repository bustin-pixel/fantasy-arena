"""Does anything go through the floor, or a limb through the box? python floor.py   (needs numpy only)"""
import sys, types, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
for n in ("mathutils", "mathutils.bvhtree"): sys.modules.setdefault(n, types.ModuleType(n))
sys.modules["mathutils.bvhtree"].BVHTree = None; sys.modules["mathutils"].Vector = None; sys.modules["mathutils"].bvhtree = sys.modules["mathutils.bvhtree"]
import numpy as np, mimic as M
got = []
def cast(S, V, RV, F, own, meta, fc, P, ax, OR, cell, bright): got.append((V * M.PX, len(S["V"]), S)); return (None, None)
M.cast = cast
S = M.suit("silver"); A = {**M.CLIPS, "wake": M.WAKE, **M.MOVES}
for c, fr in A.items():
    out = []
    for i, p in enumerate(fr):
        P = M.fill(p); got.clear(); Mb = M.shoot(S, P, "s", 144, 0)[2]; V, nc, _ = got[0]; box = V[:nc]; box = box[box[:, 2] > -900]; limb = V[nc:]
        thr = 0
        if len(limb) and not P.get("swell"):
            Q = (limb - Mb[:3, 3]) @ Mb[:3, :3]; hx, hy, hb = 19.5, S["YFp"] - 2.5, S["HBp"] - 1.5                    # well inside the walls of the lower box, above its bottom
            thr = int(((abs(Q[:, 0]) < hx) & (abs(Q[:, 1]) < hy) & (Q[:, 2] > 3.5) & (Q[:, 2] < hb)).sum())
        out.append(f"{i}:{box[:, 2].min():.0f}/{limb[:, 2].min():.0f}" .replace("-0", "0") + (f" IN-BOX {thr}" if thr else "") if len(limb) else f"{i}:{box[:, 2].min():.0f}/-")
    print(f"{c:7} lowest chest/limb  " + "  ".join(out))
