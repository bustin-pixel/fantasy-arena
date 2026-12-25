"""Enlarged contact sheets of the base pixel knight + measurements."""
import os, sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
ST = os.path.join(HERE, "study")

def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)

def save_rgba(path, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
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

DARK = (0x3a, 0x3a, 0x40)
SAND = (0xb3, 0x9a, 0x6e)
for d in ("se", "ne"):
    im = load_rgba(os.path.join(PIX, f"knight_{d}.png"))
    ys, xs = np.nonzero(im[..., 3] > 0)
    print(d, "rows", ys.min(), ys.max(), "cols", xs.min(), xs.max(), "alpha", np.unique(im[..., 3]))
    cols = np.unique(im[im[..., 3] > 0][:, :3], axis=0)
    print(d, len(cols), "colours:", " ".join("%02x%02x%02x" % tuple(c) for c in cols.tolist()))
    # counts
    flatc = im[im[..., 3] > 0][:, :3]
    u, n = np.unique(flatc, axis=0, return_counts=True)
    order = np.argsort(-n)
    print("  by count:", " ".join("%02x%02x%02x:%d" % (tuple(u[i]) + (n[i],)) for i in order))
    save_rgba(os.path.join(ST, f"still_{d}.png"), np.concatenate([big(flat(im[14:76, 8:76], bg), 10) for bg in (DARK, SAND)], 1))
    for a in ("idle", "walk", "attack", "death"):
        s = load_rgba(os.path.join(PIX, f"knight_{d}_{a}.png"))
        fr = [flat(s[:, i * 80:(i + 1) * 80], DARK) for i in range(8)]
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(ST, f"{a}_{d}_{half}.png"), np.concatenate([big(c[4:78], 4) for c in sl], 1))
        for i in range(8):
            c = s[:, i * 80:(i + 1) * 80]
            ys, xs = np.nonzero(c[..., 3] > 0)
            print(f"  {d} {a} {i}: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}")
    c = load_rgba(os.path.join(PIX, f"knight_corpse_{d}.png"))
    save_rgba(os.path.join(ST, f"corpse_{d}.png"), big(flat(c, DARK), 5))
