"""Roster master palette, grouped by hue (study aid).
blender -b --factory-startup -P tools/blender-sprites/archmage/palette.py
"""
import os, colorsys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)
master = {}
for fn in sorted(os.listdir(PIX)):
    if fn.endswith(".png") and not any(fn.endswith(s) for s in ("_idle.png", "_walk.png", "_attack.png", "_death.png")):
        im = load(os.path.join(PIX, fn))
        if im.shape[:2] == (80, 80):
            cols, cnt = np.unique(im[im[..., 3] > 0][:, :3], axis=0, return_counts=True)
            for c, n in zip(cols.tolist(), cnt.tolist()):
                master.setdefault(tuple(c), [0, set()])
                master[tuple(c)][0] += n
                master[tuple(c)][1].add(fn.split("_")[0])
print(len(master), "colours")
rows = []
for c, (n, us) in master.items():
    h, s, v = colorsys.rgb_to_hsv(*[x / 255 for x in c])
    rows.append((int(h * 360), round(s, 2), round(v, 2), "%02x%02x%02x" % c, n, ",".join(sorted(us))[:60]))
for lo, hi, name in ((0, 20, "red"), (20, 62, "orange/gold/skin"), (62, 170, "green"), (170, 205, "cyan"), (205, 262, "blue"), (262, 361, "violet/pink")):
    print("==", name)
    for r in sorted([r for r in rows if lo <= r[0] < hi], key=lambda r: (r[2], r[0])):
        print("  %s h%3d s%.2f v%.2f n%5d %s" % (r[3], r[0], r[1], r[2], r[4], r[5]))
