"""Study of the five current pixel mages: 4x contact sheets + measurements.
blender -b --factory-startup -P tools/blender-sprites/mages/study.py
"""
import os
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
OUT = os.path.join(HERE, "study")
os.makedirs(OUT, exist_ok=True)
UNITS = ["mage", "fire_mage", "ice_mage", "arcane_mage", "electric_mage"]
SAND, DARK = (0xb3, 0x9a, 0x6e), (0x3a, 0x3a, 0x40)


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


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(bg, np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


hx = lambda c: "%02x%02x%02x" % tuple(int(v) for v in c)
crop = lambda c: c[8:78, 8:72]
rows = []
for d in ("se", "ne"):
    cells = [load(os.path.join(PIX, f"{u}_{d}.png")) for u in UNITS]
    for bg in (DARK, SAND):
        rows.append(np.concatenate([big(flat(crop(c), bg), 4) for c in cells], 1))
save(os.path.join(OUT, "current_stills.png"), np.concatenate(rows, 0))

for u in UNITS:
    for d in ("se", "ne"):
        c = load(os.path.join(PIX, f"{u}_{d}.png"))
        a = c[..., 3] > 0
        ys, xs = np.nonzero(a)
        cols, cnt = np.unique(c[a][:, :3], axis=0, return_counts=True)
        order = np.argsort(-cnt)
        print(f"{u:14s} {d} rows {ys.min()}..{ys.max()} h {ys.max() - ys.min() + 1} cols {xs.min()}..{xs.max()} "
              f"w {xs.max() - xs.min() + 1} colours {len(cols)}")
        print("   ", " ".join(f"{hx(cols[i])}:{cnt[i]}" for i in order[:32]))
        # row profile: first/last column per row
        if d == "se":
            print("   rows:", " ".join(f"{y}:{np.nonzero(a[y])[0].min()}-{np.nonzero(a[y])[0].max()}"
                                       for y in range(ys.min(), ys.max() + 1)))
    for anim in ("idle", "walk", "attack", "death"):
        strips = []
        for d in ("se", "ne"):
            s = load(os.path.join(PIX, f"{u}_{d}_{anim}.png"))
            fr = [s[:, i * 80:(i + 1) * 80] for i in range(8)]
            for f in fr:
                a = f[..., 3] > 0
                ys, xs = np.nonzero(a)
            strips.append(np.concatenate([big(flat(f[4:78, 4:76], DARK), 3) for f in fr], 1))
        save(os.path.join(OUT, f"{u}_{anim}.png"), np.concatenate(strips, 0))
    cp = load(os.path.join(PIX, f"{u}_corpse_se.png"))
    ys, xs = np.nonzero(cp[..., 3] > 0)
    print(f"   corpse se rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
print("ok")
