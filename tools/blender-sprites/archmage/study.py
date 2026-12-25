"""Study sheets of the base archmage and the ordinary mage (4x hard-edge).
blender -b --factory-startup -P tools/blender-sprites/archmage/study.py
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
DIRS = ["se", "ne"]
for u in ("archmage", "mage"):
    st = [load(os.path.join(PIX, f"{u}_{d}.png")) for d in DIRS]
    save(os.path.join(OUT, f"{u}_stills.png"),
         np.concatenate([np.concatenate([big(flat(c[8:78, 8:72], bg), 5) for c in st], 1) for bg in (SAND, DARK)], 0))
    for d, c in zip(DIRS, st):
        ys, xs = np.nonzero(c[..., 3] > 0)
        cols, cnt = np.unique(c[c[..., 3] > 0][:, :3], axis=0, return_counts=True)
        order = np.argsort(-cnt)
        print(f"{u} {d}: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()} ({ys.max()-ys.min()+1} x {xs.max()-xs.min()+1}), "
              f"{len(cols)} colours, alpha {sorted(set(np.unique(c[..., 3]).tolist()))}")
        if d == "se":
            print("   ", " ".join(f"{hexs(cols[i])}:{cnt[i]}" for i in order))
    for a in ("idle", "walk", "attack", "death"):
        for d in ("se", "ne", "s"):
            p = os.path.join(PIX, f"{u}_{d}_{a}.png")
            if not os.path.exists(p):
                continue
            s = load(p)
            fr = [s[:, i * 80:(i + 1) * 80] for i in range(s.shape[1] // 80)]
            tops = [int(np.nonzero(f[..., 3] > 0)[0].min()) for f in fr]
            print(f"{u} {d} {a}: {len(fr)} frames, top rows {tops}")
            save(os.path.join(OUT, f"{u}_{a}_{d}.png"),
                 np.concatenate([np.concatenate([big(flat(c[2:78, 6:74], DARK), 4) for c in fr[k:k + 4]], 1) for k in (0, 4)], 0))
    for d in ("se", "ne"):
        p = os.path.join(PIX, f"{u}_corpse_{d}.png")
        if os.path.exists(p):
            save(os.path.join(OUT, f"{u}_corpse_{d}.png"), big(flat(load(p), DARK), 4))
