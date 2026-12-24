"""Scratch review sheets for the electric mage (not part of the family script).
  blender -b --factory-startup -P sheet.py -- current | row | strips <clip> <scale> | grey
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PIX = os.path.join(GAME, "public", "sprites", "pixel")
MAGES = os.path.join(HERE, "..", "mages", "out")
OUT = os.path.join(HERE, "out")
ARGV = sys.argv[sys.argv.index("--") + 1:]


def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)


def save(path, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array([int(bg[i:i + 2], 16) for i in (0, 2, 4)], np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def grey(a):
    g = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]).astype(np.uint8)
    return np.stack([g, g, g, a[..., 3]], -1)


DARK, SAND = "3a3a40", "b39a6e"
mode = ARGV[0]
if mode == "current":
    for clip in ("idle", "walk", "attack", "death"):
        rows = [flat(load(os.path.join(PIX, f"electric_mage_{d}_{clip}.png")), DARK) for d in ("se", "ne")]
        save(os.path.join(HERE, "scratch", f"current_{clip}.png"), big(np.concatenate(rows, 0), 2))
elif mode == "row":
    mine = os.path.join(OUT, "electric_mage", "electric_mage_se.png")
    paths = [os.path.join(MAGES, "mage", "mage_se.png"), os.path.join(MAGES, "fire_mage", "fire_mage_se.png"),
             os.path.join(MAGES, "ice_mage", "ice_mage_se.png"), os.path.join(MAGES, "arcane_mage", "arcane_mage_se.png"), mine]
    cells = [load(p)[14:78, 10:74] for p in paths]
    sheet = np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in cells], 1) for bg in (DARK, SAND)], 0)
    save(os.path.join(OUT, "row.png"), sheet)
    # scratch: the same row at 1x and in greyscale (2x), for the "identifiable at 1x in greyscale" question
    one = np.concatenate([np.concatenate([flat(c, bg) for c in cells], 1) for bg in (DARK, SAND)], 0)
    g = np.concatenate([np.concatenate([grey(flat(c, bg)) for c in cells], 1) for bg in (DARK, SAND)], 0)
    pad = np.zeros((one.shape[0], 16, 4), np.uint8)
    pad[..., 3] = 255
    save(os.path.join(HERE, "scratch", "row_1x_grey.png"), np.concatenate([big(one, 2), big(pad, 2), big(g, 2)], 1))
    print("wrote", os.path.join(OUT, "row.png"))
elif mode == "strips":      # strips <clip> <scale> [dirs]: my strips, a row a direction
    clip, k = ARGV[1], int(ARGV[2])
    dirs = ARGV[3].split(",") if len(ARGV) > 3 else ["s", "se", "e", "ne", "n"]
    rows = []
    for d in dirs:
        s = flat(load(os.path.join(OUT, "electric_mage", f"electric_mage_{d}_{clip}.png")), DARK)
        rows.append(s)
    save(os.path.join(HERE, "scratch", f"strips_{clip}.png"), big(np.concatenate(rows, 0), k))
elif mode == "vars":        # vars A,B,C [dirs]: variants rendered to scratch/var<X>, beside the first-pass arcane and ice
    vs = ARGV[1].split(",")
    dirs = ARGV[2].split(",") if len(ARGV) > 2 else ["se", "ne"]
    rows = []
    for bg in (DARK, SAND):
        for d in dirs:
            cs = [load(os.path.join(MAGES, u, f"{u}_{d}.png")) for u in ("arcane_mage", "ice_mage")]
            cs += [load(os.path.join(HERE, "scratch", f"var{v}", f"electric_mage_{d}.png")) for v in vs]
            rows.append(np.concatenate([big(flat(c[14:78, 10:74], bg), 3) for c in cs], 1))
    save(os.path.join(HERE, "scratch", "vars.png"), np.concatenate(rows, 0))
elif mode == "heat":        # heat <clip> : per direction, how often each pixel changes over the loop (mine | plain)
    clip = ARGV[1]
    rows = []
    for d in ("s", "se", "e", "ne", "n"):
        pair = []
        for folder, unit in ((os.path.join(OUT, "electric_mage"), "electric_mage"), (os.path.join(HERE, "scratch", "plain"), "mage")):
            s = load(os.path.join(folder, f"{unit}_{d}_{clip}.png"))
            fr = [s[:, 80 * i:80 * i + 80] for i in range(8)]
            n = sum((fr[i] != fr[(i + 1) % 8]).any(-1).astype(int) for i in range(8))
            base = flat(fr[0], DARK).astype(np.float32) * 0.45
            base[n >= 1] = (90, 90, 160, 255)
            base[n >= 3] = (255, 160, 0, 255)
            base[n >= 5] = (255, 0, 0, 255)
            pair.append(base.astype(np.uint8)[14:78, 8:72])
            print(d, unit, "pixels changing >=3 times:", int((n >= 3).sum()), ">=5:", int((n >= 5).sum()))
        rows.append(np.concatenate(pair, 1))
    save(os.path.join(HERE, "scratch", f"heat_{clip}.png"), big(np.concatenate(rows, 0), 3))
elif mode == "frames":      # frames <clip> <first> <last> [scale] [bg] [dirs]: those frames of every view, a row a view
    clip, f0, f1 = ARGV[1], int(ARGV[2]), int(ARGV[3])
    k = int(ARGV[4]) if len(ARGV) > 4 else 4
    bg = ARGV[5] if len(ARGV) > 5 else DARK
    dirs = ARGV[6].split(",") if len(ARGV) > 6 else ["s", "se", "e", "ne", "n"]
    rows = []
    for d in dirs:
        s = flat(load(os.path.join(OUT, "electric_mage", f"electric_mage_{d}_{clip}.png")), bg)
        rows.append(np.concatenate([s[2:76, 80 * i + 2:80 * i + 78] for i in range(f0, f1 + 1)], 1))
    save(os.path.join(HERE, "scratch", f"frames_{clip}.png"), big(np.concatenate(rows, 0), k))
