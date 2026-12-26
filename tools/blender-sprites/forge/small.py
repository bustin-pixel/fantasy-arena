"""The shop's 19 items again at three quarters, for the racks: out/_sm_<id>.png (40 px cells, foot on row 34).   -- a/b = that share of them"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grubbins"))
from items import *
k, of = map(int, sys.argv[-1].split("/"))
for i, n in enumerate(ITEMS):
    if i % of != k: continue
    sc = scene(); ITEMS[n](sc)
    for p in sc.parts: p["V"] = np.array(p["V"]) * FIT.get(n, 1) * .76
    png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", f"_sm_{n}.png"), sc.render(-S // 2, 0, S // 2, S, alpha=True))
