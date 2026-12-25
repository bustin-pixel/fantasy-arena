import os, sys, colorsys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)
master = {}
for fn in sorted(os.listdir(PIX)):
    if fn.endswith(".png") and not any(fn.endswith(s) for s in ("_idle.png", "_walk.png", "_attack.png", "_death.png")):
        im = load_rgba(os.path.join(PIX, fn))
        if im.shape[:2] == (80, 80):
            u, n = np.unique(im[im[..., 3] > 0][:, :3], axis=0, return_counts=True)
            for c, k in zip(u.tolist(), n.tolist()):
                master["%02x%02x%02x" % tuple(c)] = master.get("%02x%02x%02x" % tuple(c), 0) + k
print(len(master), "colours")
rows = []
for h, k in master.items():
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    hh, s, v = colorsys.rgb_to_hsv(r, g, b)
    rows.append((hh, s, v, h, k))
print("BLUES:", " ".join(f"{h}(v{v:.2f},s{s:.2f},n{k})" for hh, s, v, h, k in sorted(rows, key=lambda r: r[2]) if 0.52 < hh < 0.70 and s > 0.35))
print("GOLDS:", " ".join(f"{h}(v{v:.2f},s{s:.2f},n{k})" for hh, s, v, h, k in sorted(rows, key=lambda r: r[2]) if 0.08 < hh < 0.15 and s > 0.45))
print("GREYS:", " ".join(f"{h}(v{v:.2f},s{s:.2f},n{k})" for hh, s, v, h, k in sorted(rows, key=lambda r: r[2]) if s < 0.30))
for d in ("se", "ne"):
    im = load_rgba(os.path.join(PIX, f"knight_{d}.png"))
    print(d)
    for y in range(24, 74):
        print("%2d " % y + "".join(("." if im[y, x, 3] == 0 else {"1b2d4d": "#", "285bab": "B", "009eda": "b", "be862d": "g", "e9bc7a": "G", "805300": "d", "a37c4c":"g"}.get("%02x%02x%02x" % tuple(im[y, x, :3]), "o" if im[y, x, :3].sum() > 380 else "x")) for x in range(16, 68)))
