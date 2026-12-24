"""mage_ice/out/_crystal_<clip>.png: the staff head, frame by frame, 8x, a row a view (s se e ne n) -- for the facet flicker check."""
import os, sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
clip = ARGV[0] if ARGV else "walk"
def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)
def save(path, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new("o", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
ORB = [(0x28, 0x5b, 0xab), (0x00, 0x9e, 0xda), (0x7d, 0xd3, 0xfc), (0xdd, 0xe3, 0xec)]
rows = []
for d in ("s", "se", "e", "ne", "n"):
    s = load(os.path.join(OUT, "ice_mage", f"ice_mage_{d}_{clip}.png"))
    cells = []
    prev = None
    for i in range(8):
        c = s[:, i * 80:(i + 1) * 80]
        m = np.zeros((80, 80), bool)
        for col in ORB[1:3]:
            m |= (c[..., :3] == col).all(-1) & (c[..., 3] > 0)
        m[40:] = False
        ys, xs = np.nonzero(m)
        # the crystal: the densest blob -- take the median of the top 60% rows
        cy, cx = int(np.median(ys[ys <= np.percentile(ys, 60)])), int(np.median(xs[ys <= np.percentile(ys, 60)]))
        y0, x0 = max(0, min(60, cy - 10)), max(0, min(60, cx - 10))
        w = c[y0:y0 + 20, x0:x0 + 20].astype(np.float32)
        a = w[..., 3:4] / 255
        w = np.concatenate([w[..., :3] * a + np.array([0x3a, 0x3a, 0x40]) * (1 - a), np.full((20, 20, 1), 255.0)], -1).astype(np.uint8)
        cells.append(np.repeat(np.repeat(w, 8, 0), 8, 1))
        cells.append(np.full((160, 4, 4), 255, np.uint8) * np.array([0, 0, 0, 1], np.uint8))
    rows.append(np.concatenate(cells, 1))
save(os.path.join(OUT, f"_crystal_{clip}.png"), np.concatenate(rows, 0))
print("[crystal] wrote", clip)
