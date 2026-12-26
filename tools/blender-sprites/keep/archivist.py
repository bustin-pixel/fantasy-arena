"""The Archivist over the vault, 195 wide: his block stays put (the four key books in the front of his desk), the dungeon tomes scroll under it. MOCKUP.
RUN  bash keep.sh archivist desk [save as] [~flame] [@frame of his writing 0..23]  |  bash keep.sh archivist vault"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library
from library import *
DESK_H, VAULT_H, Y0 = 209, 262, -30


def shelf_row(sc, x0, x1, y, z, items, grp):
    """what stands along one shelf, left to right"""
    x = x0; dim_ = -.07
    for i, it in enumerate(items):
        k, *a = it; g = f"{grp}{i}"; s = x * 1.7 + z
        if k == "b":                                                                         # n books, the last one leaning if asked
            n, lean = a[0], (a[1] if len(a) > 1 else 0)
            for j in range(n):
                w = 3.6 + 2.6 * float(h1(s + j * 3.1)); hh = 14 + 7 * float(h1(s * .7 + j * 5.3)); m = ("velvet2", "leather", "lea_rogues_den", "lea_deep_forge", "cloak", "lea_sealed_vault", "lea_overgrowth", "leather", "lea_eclipse_spire", "fur")[int(h1(s * 1.3 + j * 7.7) * 9.99)]; b0 = box(0, w, -12, 0, 0, hh)
                def pt(R, N, P, hh=hh, w=w, j=j): r = R[:, 2]; b = (np.abs(r - 3.0) < .55) | (np.abs(r - hh + 3.0) < .55); t = (np.abs(r - hh * .56) < 1.6) & (np.abs(R[:, 0] - w / 2) < 1.1) & (w > 4.6); return dict(mat=np.where(b | t, MI["gold"], -1) if h1(s + j) > .45 else np.full(len(R), -1), add=np.where(b | t, -.14, np.where(R[:, 0] < .8, .07, 0)))
                last = j == n - 1 and lean; sc.add(move(b0, x + (1.6 if last else 0), y, z, R=rot("y", lean) if last else np.eye(3)), m, g, f"b{j}", False, lambda R, N, P, pt=pt, m=m: (lambda d: dict(mat=np.where(d["mat"] < 0, MI[m], d["mat"]), add=d["add"]))(pt(R, N, P)), b0[0], ink=True, boost=dim_, line=.8); x += w + .6
            x += 3 if lean else 0
        elif k == "flat":                                                                    # n books lying down
            zz = z; w = a[1]
            for j in range(a[0]): hh = 3.2 + 1.6 * float(h1(s + j * 9)); o = float(h1(s + j * 4)) * 2; sc.add(box(x + o, x + o + w, y - 12, y, zz, zz + hh), ("leather", "velvet2", "cloak", "lea_sealed_vault")[int(h1(s + j * 2.3) * 3.99)], g, f"f{j}", False, lambda R, N, P, zz=zz, hh=hh: dict(add=np.where(np.abs(R[:, 2] - zz - hh / 2) < .5, .12, 0)), ink=True, boost=dim_, line=.6); zz += hh
            if len(a) > 2: skull(sc, x + w / 2 + 1, y - 6, zz, a[2], g + "s")
            x += w + 3
        elif k == "scroll":                                                                  # a heap of rolled parchments, ends out
            n, r = a[0], 2.9; q = 0; row = 0
            while q < n:
                for j in range(max(1, (n + 1) // 2 - row)):
                    if q >= n: break
                    cx, cz = x + r + (j * 2 + row) * r, z + r + row * r * 1.75; o = float(h1(cx * 3)) * 3
                    sc.add(tube([(cx, y - 13 - o, cz), (cx, y, cz)], r - .1, 12, bend=False), "paper", g, f"s{q}", True, lambda R, N, P, cx=cx, cz=cz: dict(add=np.where((np.hypot(P[:, 0] - cx, P[:, 2] - cz) < 1.1) & (N[:, 1] < -.6), -.42, -.12)), ink=True, line=.5); q += 1
                row += 1
            x += (n + 1) // 2 * r * 2 + 2
        elif k == "jar": m, h_, r = a; bottle(sc, x + r, y - 7, z, m, h_, r, g); sc.add(lathe(x + r, y - 7, z + h_, [(r * .5, 0), (r * .5, 1.6), (.1, 1.7)], 10), "wood", g, "cork", ink=True, line=.4); x += r * 2 + 2
        elif k == "skull": skull(sc, x + 5 * a[0], y - 7, z, a[0], g); x += 11 * a[0] + 1
        elif k == "gap": x += a[0]


def archive(sc, ph):
    """the room behind him: a leaded window with the moon in it, and cases of chained books going up into the dark"""
    WY = 58; base = bricks(9.6, 18, seed=5)
    def brick(R, N, P): d = base(R, N, P); d["add"] = d.get("add", 0) - .10 - np.clip((P[:, 2] - 52) / 60, 0, .16); return d       # the wall goes up into the dark
    wall_with(sc, WY, -99, 99, -36, 104, [(0, 25.5, 8, 53)], brick, dep=14, trim=6, step=1.5)
    night(sc, 300, moon=(15, 39, 5.6), hills=((78, 6, 1.0), (86, 4, 2.0)), x0=-120, x1=120)
    k = dict(grp="tracery", ink=True, line=.5)                                                # stone tracery: two lancets and a round light over them
    sc.add(box(-1.5, 1.5, WY + 4, WY + 8, 8, 56), "stone", name="mull", **k); sc.add(ring((0, WY + 6, 65), 7.6, 1.5, "y", 26), "stone", name="eye", **k)
    for s in (-1, 1): sc.add(tube([(s * (12.6 + 12 * math.cos(a)), WY + 6, 39 + 13 * math.sin(a)) for a in np.linspace(0, math.pi, 13)], 1.4, 7), "stone", name=f"lan{s}", **k)
    for d in (-1, 1):                                                                         # the leads
        for i in range(-9, 10):
            c = i * 9.0
            for j in range(22):                                                               # none across the round light or the moon
                a, b = (v3(c + d * (-44 + 4 * t), WY + 9, 4 * t) for t in (j, j + 1)); m_ = (a + b) / 2
                if math.hypot(m_[0], m_[2] - 65) > 7.4 and math.hypot(m_[0] - 15, (123 - (WY + 9) * .4226 - m_[2] * .9063) - 39) > 7.6: sc.add(tube([a, b], .42, 4, bend=False), "lead", "leads", f"l{d}", False, cast=False, boost=.04, line=9)
    for q in (-1, 1):
        a, b = (-104, -40) if q < 0 else (40, 104); face = WY - 20
        sc.add(box(a, b, WY - 2, WY, -36, 96), "wood2", f"cs{q}", "back", False, planks(9, "x", "z", 7, 1, "wood2", 60, False), boost=-.16)
        x = b if q < 0 else a; sc.add(box(x - 3.4, x + 3.4, face - 2, WY, -36, 100), "wood", f"cs{q}", "post", False, planks(20, "x", "z", 3, 1, "wood", 60, False), ink=True, boost=-.03)
        sc.add(tube([(x, face - 2.6, -36), (x, face - 2.6, 100)], 1.5, 8, bend=False), "wood", f"cs{q}", "bead", ink=True, line=.5)
        for z in (6, 33, 60, 87):                                                             # an iron stud where each shelf meets the post
            sc.add(ball(x, face - 3.6, z - 1.5, 2.2, 1.4, 2.2, U=10, Vn=8), "iron", f"cs{q}", f"stud{z}", ink=True, line=.4)
            sc.add(box(a, b, face, WY, z - 3, z), "wood", f"cs{q}", f"sh{z}", False, planks(20, "z", "x", int(z) + 2, .9, "wood", 60), ink=True, boost=.02, line=.6)
    y = WY - 5
    L = {87: [], 60: [("b", 3), ("scroll", 5), ("b", 2, 14)], 33: [("jar", "hex", 13, 3.6), ("b", 4, 12), ("gap", 1), ("skull", .95)], 6: [("flat", 3, 17, .8), ("b", 4), ("jar", "glassg", 11, 3.2)], -21: [("b", 9)]}
    R_ = {87: [], 60: [("b", 6, 12), ("jar", "glassb", 12, 3.4)], 33: [("skull", .95), ("scroll", 5), ("b", 4)], 6: [("b", 4, 13), ("jar", "coin", 10, 3.0), ("flat", 4, 17)], -21: [("b", 9)]}
    for z, it in L.items(): shelf_row(sc, -92, -44, y, z, it, f"L{z}")
    for z, it in R_.items(): shelf_row(sc, 46, 97, y, z, it, f"R{z}")
    for x0, x1, z in ((-93, -70, 58), (-70, -45, 58), (-88, -62, 31), (46, 70, 58), (70, 96, 58), (56, 84, 31)): chain(sc, (x0, WY - 21.4, z), (x1, WY - 21.4, z), 5.5, f"swag{x0}", r=1.5, w=.5, boost=.16, mat="black")   # the books are chained to their shelves
    # a ladder against the left hand case
    r0, r1 = v3(-83, 26, -34), v3(-68, 37, 92); u = v3(9.5, 0, 0)
    for s in (0, 1): sc.add(tube([r0 + u * s, r1 + u * s], 1.25, 7, bend=False), "wood", "ladder", f"rail{s}", ink=True, boost=.05, line=.6)
    for i in range(11): p = r0 + (r1 - r0) * (i + .6) / 11; sc.add(tube([p, p + u], .95, 6, bend=False), "wood", "ladder", f"rung{i}", ink=True, boost=.07, line=.6)


WEB = ["##.#..#...#....", "#.#..#...#.....", ".##.#..#.......", "#..#.#.........", "..#..#.........", "#.#.#..........", "...#...........", "#.#............", "..#............", "#..............", ".#.............", "#.............."]


def desk(sc, ph=0, frame=None):
    sc.R0 = 123; sc.amb, sc.key_i = .075, .05; rooms.PH = ph; archive(sc, ph); y0 = Y0
    # what he writes on
    sc.add(box(-99, 99, y0 - 3, 16, -4, 0), "wood", "desk", "desk", False, planks(11, "y", "x", 4, 1, "wood", 74), ink=True, boost=.03, line=.5)
    for x in (-90, 90): sc.add(box(x - 4, x + 4, y0 - 4, 16, -4.6, .6), "black", "desk", f"ds{x}", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 1] + 100, 9) < 1.6, .3, 0)), ink=True, boost=.14, line=.4)
    # its front: four alcoves for the books everyone needs, a ledge, and a board under it for their names
    foot = -55.5; mid = (-73.5, -24.5, 24.5, 73.5)
    wall_with(sc, y0, -99, 99, -84, -3, [(x, 18.6, foot, -23.5) for x in mid], planks(9, "x", "z", 11, .9, "wood2", 60, False), dep=14, trim=3.2, step=1.5, mat="wood2", tmat="wood", grp="front")
    sc.add(box(-99, 99, y0 + 13, y0 + 14, -84, 0), "wood2", "front", "nback", False, planks(8, "x", "z", 13, 1, "wood2", 60, False), boost=-.12)
    sc.add(box(-99, 99, y0 - 7, y0 + 14, foot - 3.4, foot), "wood", "ledge", "ledge", False, planks(20, "z", "x", 9, .9, "wood", 66), ink=True, boost=.05, line=.5)
    sc.add(box(-99, 99, y0 - 5, y0, -84, foot - 3.4), "wood2", "board", "board", False, planks(30, "z", "x", 5, .9, "wood2", 98), ink=True, boost=-.10, line=.5)
    for x in (-98, -49, 0, 49, 98):                                                           # carved posts, an iron strap on each
        sc.add(tube([(x, y0 - 2.4, foot), (x, y0 - 2.4, -5)], 2.3, 10, bend=False), "wood", "front", f"post{x}", True, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2] + 100, 8) < 1.2, -.22, 0)), ink=True, boost=.04, line=.6)
        sc.add(box(x - 3.2, x + 3.2, y0 - 6.2, y0, foot - 3.6, foot + .4), "black", "board", f"strap{x}", False, lambda R, N, P: dict(add=np.where((np.abs(np.mod(R[:, 2] + 84, 9) - 4) < .8) & (np.abs(R[:, 0] - np.round(R[:, 0] / 49) * 49) < .8), .34, 0)), ink=True, boost=.10, line=.4)
    for i, x in enumerate(mid): cover(sc, BOOKS[9 + i][0], x, foot, 31, 42, 9 + i, y=y0)
    for x in (-49, 0, 49): candle(sc, x, y0 - 5.4, foot + .4, 7, f"d{x}"); sc.lamp((x, y0 - 24, foot + 20), .50, 36, True, False)
    # on the board
    for x, y, h_ in ((-80, -6, 17), (-73, -14, 10), (-86, -16, 7)): candle(sc, x, y, 0, h_, "cl")
    skull(sc, 77, -6, 0, 1.0, "sk"); candle(sc, 77, -6, 9.6, 6, "sk"); bottle(sc, 58, -14, 0, "hex", 9, 4.0, "ink")
    # light: his own candle, the desk's, and the moon coming in behind him
    sc.lamp((-76, -20, 28), .86, 40); sc.lamp((74, -20, 26), .62, 36); sc.lamp((0, -46, 26), .38, 44, True, False)
    sc.lamp((0, 34, 80), .55, 40, False, False); sc.lamp((-30, 22, 60), .30, 40, False, False); sc.lamp((30, 22, 60), .30, 40, False, False); sc.lamp((0, -90, -40), .26, 90, True, False)
    f = 0 if frame is None else frame % 24; w = min(f, 16)                                    # along the line, a flick back, a breath
    dip = 0 if f in (0, 23) else (1.2, 0, 0, 1.2, 0)[f % 5] if f < 16 else (3.4, 4.6, 4.6, 3.4, 1.6, .4, 0)[f - 16]; wx = -5 + w * .55 if f < 17 else -5 + 8.8 * max(0, 1 - (f - 16) / 4)
    keeper(sc, breath=1.1034 if 6 <= f < 17 else 0, dip=dip, wx=wx)
    sc.live = ["keeper", "keych", "keys", "quill", "hand1", "hand-1", "openbk"]
    pal = {"#": "3a3c48"}; sc.stamps += [(WEB, -98, 20, pal)]


def vault(sc, ph=0):
    """the nine dungeon tomes, three to a row; row 0 is the top of what scrolls"""
    sc.R0 = 372; sc.amb, sc.key_i = .11, .10; rooms.PH = ph; o = 372 - VAULT_H; Z = lambda row: (sc.R0 - row) / sc.ce; feet = (66, 148, 230)
    wall_with(sc, 0, -99, 99, Z(VAULT_H + 12), Z(-14), [(x, 24.5, Z(r), Z(r - 38)) for r in feet for x in (-65, 0, 65)], bricks(8.8, 16, seed=5), dep=15, trim=4.4)
    sc.add(box(-99, 99, 15, 16, Z(VAULT_H + 12), Z(-20)), "stone", "wall", "nback", False, bricks(8.4, 13, seed=15, rough=.6), boost=-.14)
    for r in feet: sc.add(box(-99, 99, -7, 15, Z(r) - 4.6, Z(r)), "stone", f"sill{r}", "sill", False, bricks(30, 33, seed=r, rough=.6), ink=True, boost=.06, line=.6)
    for i in range(9): cover(sc, BOOKS[i][0], (-65, 0, 65)[i % 3], Z(feet[i // 3]), 37, 55, i)
    for i, x in enumerate((-32.5, 32.5)):
        for r in feet[::2]: torch(sc, x, 0, Z(r - 44), ph + i, .78, .95, 44, tag=str(r))
        candle(sc, x - 2, -2, Z(feet[1]), 9, f"c{x}"); candle(sc, x + 3, -4, Z(feet[1]), 5, f"c{x}"); sc.lamp((x, -20, Z(feet[1] - 22)), .60, 40, True, False)


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; n = A[0]; fr = next((int(q[1:]) for q in A if q[0] == "@"), None)
    if n == "desk": bands(lambda sc, ph=0: desk(sc, ph, fr), W, DESK_H, X0, n)
    else: bands(vault, W, VAULT_H, X0, n)
    json.dump(WHERE, open(os.path.join(OUT, n + ".json"), "w"))
