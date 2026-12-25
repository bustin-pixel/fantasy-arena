"""Study of the base pixel warlock: 4x contact sheets + measurements.
blender -b --factory-startup -P tools/blender-sprites/warlock/study.py
"""
import os
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
OUT = os.path.join(HERE, "study")
os.makedirs(OUT, exist_ok=True)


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


SAND, DARK = (0xb3, 0x9a, 0x6e), (0x3a, 0x3a, 0x40)
hexs = lambda c: "%02x%02x%02x" % tuple(int(v) for v in c)
for d in ("se", "ne"):
    c = load(os.path.join(PIX, f"warlock_{d}.png"))
    a = c[..., 3]
    ys, xs = np.nonzero(a > 0)
    cols, cnt = np.unique(c[a > 0][:, :3], axis=0, return_counts=True)
    print(f"warlock {d}: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()} colours {len(cols)}")
    print("  ", " ".join(f"{hexs(k)}:{n}" for k, n in sorted(zip(cols.tolist(), cnt.tolist()), key=lambda t: -t[1])))
    # per row: extent and dominant colours, to find where the body (robe) starts
    for y in range(ys.min(), ys.max() + 1):
        xr = np.nonzero(a[y] > 0)[0]
        print(f"   row {y}: cols {xr.min()}..{xr.max()}  " + "".join(
            "." if a[y, x] == 0 else ("R" if c[y, x, 0] > 150 and c[y, x, 1] < 120 else ("#" if c[y, x, :3].sum() < 120 else "o"))
            for x in range(xs.min(), xs.max() + 1)))
stills = [load(os.path.join(PIX, f"warlock_{d}.png"))[8:78, 10:70] for d in ("se", "ne")]
corps = [load(os.path.join(PIX, f"warlock_corpse_{d}.png"))[8:78, 10:70] for d in ("se", "ne")]
save(os.path.join(OUT, "base_stills.png"),
     np.concatenate([np.concatenate([big(flat(s, bg), 6) for s in stills + corps], 1) for bg in (SAND, DARK)], 0))
for d in ("se", "ne"):
    for an in ("idle", "walk", "attack", "death"):
        s = load(os.path.join(PIX, f"warlock_{d}_{an}.png"))
        fr = [s[:, i * 80:(i + 1) * 80][4:78, 6:74] for i in range(8)]
        sheet = np.concatenate([np.concatenate([big(flat(c, DARK), 4) for c in fr[:4]], 1),
                                np.concatenate([big(flat(c, DARK), 4) for c in fr[4:]], 1)], 0)
        save(os.path.join(OUT, f"base_{an}_{d}.png"), sheet)
