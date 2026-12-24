import os, colorsys, numpy as np
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "necromancer", "study", "master_palette.npy")
m = np.load(p)
rows = []
for r, g, b in m.tolist():
    h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
    rows.append((round(h*12) % 12 if s > 0.12 else -1, l, "%02x%02x%02x" % (r, g, b), s))
rows.sort()
cur = None
out = []
for hb, l, hx, s in rows:
    if hb != cur:
        if out: print(cur, " ".join(out))
        out, cur = [], hb
    out.append(f"{hx}({int(l*100)})")
print(cur, " ".join(out))
