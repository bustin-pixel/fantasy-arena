"""The rare Slime half again as big (and more): blob.py's `slime`, redrawn at a larger scale. blob.py is only read here.
  blender -b --factory-startup -P blob_big.py -- --unit slime          (1.8 times, cell 144)
  blender -b --factory-startup -P blob_big.py -- --unit slime_grown    (2.16 times, cell 176: the same slime, full of what it has swallowed)
  blender -b --factory-startup -P blob_big.py -- --unit slime --factor 1 --cell 80 --out <dir>     (the proof: the game's old 48, pixel for pixel)
The model is the same and is drawn with more pixels; only what blob.py stamps in fixed pixels is drawn anew here: the eyes, the
window of light, the bubbles, the light along the rim. `slime_grown` has the same foot and the same face; its dome is fuller.
-> out_big/<id>_*.png, foot point at (cell / 2, cell - 8). ../boss_moves/slime_rare_moves.py makes the clips of its moves from the same source."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE_, "blob.py")
UNITS = dict(slime=(1.8, 144), slime_grown=(2.16, 176))

# ---- what is stamped, by size: L for 1.8, XL for 2.16. Eyes as in blob.py: e eye, p pupil, s shine, k dark; the inner corner is on the right
STAMPS = dict(
    L=dict(
        eye=(11, 9),
        eye_shape=["kkk........",
                   "kkkkk......",
                   "eeekkkk....",
                   "eeeeekkkk..",
                   "eeeeeppkkkk",
                   "eseeeppeekk",
                   "eeeeeppeee.",
                   ".eeeeppee..",
                   "...eeee...."],
        eye_shut=["...........",
                  "...........",
                  "...........",
                  "kkkk.......",
                  "kkkkkkk....",
                  "eeeekkkkkk.",
                  ".eeeeeekkkk",
                  "....eeeee..",
                  "..........."],
        eye_far=["kk.....",
                 "kkkk...",
                 "eekkk..",
                 "eeekkkk",
                 "eeeppkk",
                 "eseppek",
                 "eeeppe.",
                 "eeeppe.",
                 ".eeee.."],
        eye_far_shut=[".......",
                      ".......",
                      ".......",
                      "kkk....",
                      "kkkkk..",
                      "eeekkkk",
                      ".eeeekk",
                      "...eee.",
                      "......."],
        gloss=["..###.",
               ".#####",
               "######",
               "#####.",
               ".###..",
               "......",
               ".....#",
               "....##",
               "....##"], gloss_at=(2, 3),
        gloss_flat=["#########..##"], bubble={1: 2, 2: 4}),
    XL=dict(
        eye=(13, 11),
        eye_shape=["kkkk.........",
                   "kkkkkk.......",
                   "eeekkkkk.....",
                   "eeeeekkkkk...",
                   "eeeeeekkkkkk.",
                   "eeeeeeppkkkkk",
                   "esseeeppeekkk",
                   "eseeeeppeeee.",
                   "eeeeeeppeeee.",
                   ".eeeeeppeee..",
                   "...eeeeee...."],
        eye_shut=[".............",
                  ".............",
                  ".............",
                  "kkkk.........",
                  "kkkkkkk......",
                  "eeekkkkkkk...",
                  "eeeeeekkkkkk.",
                  ".eeeeeeeekkkk",
                  "....eeeeeee..",
                  ".............",
                  "............."],
        eye_far=["kk......",
                 "kkkk....",
                 "eekkkk..",
                 "eeekkkk.",
                 "eeeekkkk",
                 "eeeeppkk",
                 "esseppek",
                 "eseeppee",
                 "eeeeppee",
                 ".eeeppe.",
                 "..eeee.."],
        eye_far_shut=["........",
                      "........",
                      "........",
                      "kkk.....",
                      "kkkkk...",
                      "eekkkkk.",
                      "eeeekkkk",
                      ".eeeeekk",
                      "...eeee.",
                      "........",
                      "........"],
        gloss=["...###.",
               ".######",
               ".######",
               "######.",
               "######.",
               ".####..",
               ".......",
               "......#",
               ".....##",
               ".....##",
               ".....#."], gloss_at=(3, 3),
        gloss_flat=["###########..###"], bubble={1: 2, 2: 5}),
)


def patched(unit, factor, cell):
    """blob.py's source, changed to draw `unit` at `factor` in a cell of `cell`. At factor 1 nothing it draws changes."""
    src = open(SRC, encoding="utf8").read()

    def cut(a, b, n=1):
        nonlocal src
        assert src.count(a) == n, (a, src.count(a))
        src = src.replace(a, b)

    big = factor > 1.4
    ST = STAMPS["XL" if factor > 2 else "L"]
    off = lambda rows, at=(0, 0): tuple((y - at[0], x - at[1]) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#")
    row = dict(mesh=(128, 64), eye=ST["eye"], eye_shape=ST["eye_shape"], eye_shut=ST["eye_shut"], eye_far=ST["eye_far"], eye_far_shut=ST["eye_far_shut"],
               gloss=off(ST["gloss"], ST["gloss_at"]), gloss_flat=off(ST["gloss_flat"])) if big else {}
    grown = unit == "slime_grown"
    if grown:
        row.update(core_size=(0.80, 0.42, 0.52), core_z=0.43, skirt=0.22, skirt_pow=9,
                   bubble_at=[(-0.46, 2, 0.00), (0.56, 1, 0.26), (-0.06, 1, 0.14), (0.26, 2, 0.66), (-0.72, 1, 0.82), (0.74, 2, 0.45), (-0.22, 1, 0.55)])
    cut('VARIANT = arg("--variant", "slime_squire")\n', f'VARIANTS["{unit}"] = dict(VARIANTS["slime"], **{row!r})\nVARIANT = "{unit}"\n')
    cut("os.makedirs(VIEWS, exist_ok=True)\n", "os.makedirs(OUT, exist_ok=True)\n")
    cut("CELL = 80\n", f"CELL = {cell}\n")
    cut("AX = 40.0 ", f"AX = {cell / 2} ")
    cut("BOT_ROW = 72\n", f"BOT_ROW = {cell - 8}\n")
    # the shape is fitted as it always was, then the whole of it is drawn larger; the outline (1 px either side) does not grow
    cut("_fit()\nprint(", f"_fit()\nif {factor} != 1:\n    S_PX *= ({factor} * V_['width'] - 1.8) / (V_['width'] - 1.8)\nFAT = {0.22 if grown else 0.0}\nprint(")
    # fuller: the dome swells over its foot, most at the middle, and its shoulders fill out
    cut("def dome(H, D):\n", "FAT = 0.0\n\n\ndef dome(H, D):\n")
    cut("        h = z / H\n", "        h = z / H\n        if FAT:\n            r *= 1.0 + FAT * math.sin(math.pi * min(1.0, 0.10 + 0.86 * h)) ** 1.2\n")
    if big:
        cut("for s_ in range(0, 7)", "for s_ in range(0, 14)")
        # the light through the far side, along the rim: as much wider as he is
        cut("    img[edge & (B[\"nrm\"] @ BOUNCE > 0.50) & (tone == 0)] = C_BODY\n", '''    for dy, dx in ((0, -2), (-2, 0), (-1, -2), (-2, -1)):
        edge = edge | (body & ~shifted(solid, dy, dx, False))
    img[edge & (B["nrm"] @ BOUNCE > 0.50) & (tone == 0)] = C_BODY
''')
        # the foot's shade: a clean band at this size too, and no dots left of it along the outline's steps
        cut("        for _ in range(2):\n            near = (low", "        for _ in range(5):\n            near = (low")
        cut("    img[low & ~edge] = C_DEEP\n", """    low = low & ~edge
    for _ in range(2):
        low = low & (sum(shifted(low, dy, dx, False).astype(int) for dy, dx in N4) >= 2)
    low = pieces(body & ~edge & grow(low), prev and prev.get("low"))
    img[low] = C_DEEP
    dim = np.isin(img, (C_SHADE, C_DEEP, C_CORE, C_CORE2))          # nor is one dark pixel left standing in the light along the rim,
    split = body & (img == C_BODY) & ~edge & ((shifted(dim, 1, 0, False) & shifted(dim, -1, 0, False)) | (shifted(dim, 0, 1, False) & shifted(dim, 0, -1, False)))
    img[split], dim = C_SHADE, dim | split                          # nor a thread of light between two shades
    for _ in range(2):
        alone = body & (img == C_SHADE) & (sum(shifted(dim, dy, dx, False).astype(int) for dy, dx in N4) <= 1)
        img[alone], dim = C_BODY, dim & ~alone
""")
        cut("return img, dict(solid=solid, tone=tone, gloss=gloss)", "return img, dict(solid=solid, tone=tone, gloss=gloss, low=low)")
        # no point of one pixel sticks out of him
        cut("solid = (solid & (nb >= 1))", "solid = (solid & (nb >= 2))")
        # a bubble has a shape now: a ring with the light on its upper left, half the size where it is born and where it goes
        cut("            n_ = size if 0.22 < t < 0.78 else 1\n", f'''            n_ = {ST["bubble"]!r}[size] if 0.22 < t < 0.78 else {{1: 1, 2: 2}}[size]
            if n_ > 2:
                draw_bubble(img, body, bx, by, n_, darks, mids)
                continue
''')
        cut("def shade(B, P, prev=None):\n", f'''SCRAP = {round(28 * factor * factor)}''' + '''


def patches(m):
    """The connected patches of a mask, each as its list of pixels."""
    left = {(int(y), int(x)) for y, x in zip(*np.nonzero(m))}
    while left:
        todo, got = [left.pop()], []
        while todo:
            y, x = todo.pop()
            got.append((y, x))
            for dy, dx in N4:
                if (y + dy, x + dx) in left:
                    left.remove((y + dy, x + dx))
                    todo.append((y + dy, x + dx))
        yield got


def pieces(m, was, least=SCRAP):
    """The patches of a shade that are large enough to be one. In a loop one that was there stays until it is much smaller."""
    out = np.zeros_like(m)
    for got in patches(m):
        if len(got) >= least or (was is not None and len(got) >= 0.4 * least and sum(bool(was[p]) for p in got) > 0.3 * len(got)):
            for p in got:
                out[p] = True
    return out


def settle(tone, solid, least, was):
    """A patch of a tone too small to stay takes the tone of what lies round it (was: the tones of the frame before, in a loop)."""
    for t_ in (3, 0, 2, 1):
        m = solid & (tone == t_)
        for got in patches(m & ~pieces(m, None if was is None else was == t_, least)):
            near = [int(tone[y + dy, x + dx]) for y, x in got for dy, dx in N4 if solid[y + dy, x + dx] and tone[y + dy, x + dx] != t_]
            if near:
                to = max(sorted(set(near)), key=near.count)
                for p in got:
                    tone[p] = to
    return tone


def draw_bubble(img, body, bx, by, n, darks, mids):
    for dy in range(n):
        for dx in range(n):
            y_, x_ = by + dy, bx + dx
            rim = dy in (0, n - 1) or dx in (0, n - 1)
            if (dy in (0, n - 1) and dx in (0, n - 1)) or not (0 <= y_ < CELL and 0 <= x_ < CELL and body[y_, x_]):
                continue
            spot = dy + dx in (1, 2) and dy < 2 and dx < 2
            if img[y_, x_] in darks:
                img[y_, x_] = C_LIT if spot else C_BODY if rim else img[y_, x_]
            elif img[y_, x_] in mids:
                img[y_, x_] = C_GLOSS if spot else C_LIGHT if rim else img[y_, x_]


def shade(B, P, prev=None):
''')
    if grown:                # its skin is nearly upright over the foot: there the light frays, and small patches would come and go
        cut("    drop = B[\"knd\"] > 0.5\n", '''    cap = tone == 3
    for _ in range(4):
        cap = solid & (sum(shifted(cap, dy, dx, False).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) >= 5)
    tone = np.where(cap, 3, np.minimum(tone, 2))
    if flatness > 0.5:
        tone = settle(tone, solid, SCRAP, prev["tone"] if prev else None)
    drop = B["knd"] > 0.5
''')
    return src


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = lambda n, d: A[A.index(n) + 1] if n in A else d
    unit = opt("--unit", "slime")
    factor, cell = float(opt("--factor", UNITS[unit][0])), int(opt("--cell", UNITS[unit][1]))
    src = patched(unit, factor, cell)
    src = src[:src.index("\nCROP = lambda")]                   # the review sheets are made by ../check and ../boss_moves/sheet.cjs
    sys.argv = [sys.argv[0], "--"] + [a for i, a in enumerate(A) if not (a in ("--unit", "--factor", "--cell") or (i and A[i - 1] in ("--unit", "--factor", "--cell")))]
    if "--out" not in A:
        sys.argv += ["--out", os.path.join(HERE_, "out_big")]
    __file__ = SRC
    exec(compile(src, SRC, "exec"))
