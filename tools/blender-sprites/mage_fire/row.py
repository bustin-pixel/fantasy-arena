"""mage_fire/out/row.png: the family's se stills in one row, 4x hard-edge, on dark and on sand:
the finished plain mage, THIS fire mage, and the first-pass ice, arcane and electric.
Also out/row_1x.png (the same at 1x, colour above greyscale) for the silhouette test.

  blender -b --factory-startup -P tools/blender-sprites/mage_fire/row.py
"""
import os
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MAGES = os.path.join(HERE, "..", "mages", "out")
SRC = [os.path.join(MAGES, "mage", "mage_se.png"), os.path.join(HERE, "out", "fire_mage", "fire_mage_se.png"),
       os.path.join(MAGES, "ice_mage", "ice_mage_se.png"), os.path.join(MAGES, "arcane_mage", "arcane_mage_se.png"),
       os.path.join(MAGES, "electric_mage", "electric_mage_se.png")]
DARK, SAND = (0x3a, 0x3a, 0x40), (0xb3, 0x9a, 0x6e)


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


def grey(c):
    g = (0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2]).astype(np.uint8)
    return np.stack([g, g, g, c[..., 3]], -1)


cells = [load(p)[8:78, 8:72] for p in SRC]
save(os.path.join(HERE, "out", "row.png"),
     np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in cells], 1) for bg in (DARK, SAND)], 0))
one = [np.concatenate([flat(fn(c), bg) for c in cells], 1) for bg in (DARK, SAND) for fn in (lambda c: c, grey)]
save(os.path.join(HERE, "out", "row_1x.png"), big(np.concatenate(one, 0), 2))
print("[row] wrote", os.path.join(HERE, "out", "row.png"))
