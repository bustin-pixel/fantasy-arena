"""Shapes and the picture writer, copied from ../chests/chests.py (only read there)."""
import math, struct, zlib
import numpy as np

rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fan(V, F, loop):
    c = len(V); V.append(tuple(np.mean([V[i] for i in loop], axis=0)))
    for i in range(len(loop)):
        F.append((c, loop[i], loop[(i + 1) % len(loop)]))


def box(x0, x1, y0, y1, z0, z1, taper=0.0):
    V = [(x, y, z) for z, t in ((z0, taper), (z1, 0.0)) for x, y in
         ((x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t))]
    F = []
    for l in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fan(V, F, l)
    return V, F


def shell(x0, x1, prof, thick, walls=False):
    """A lid: the profile (y, z) from the front lip over the top to the back lip, run along x, hollow below."""
    P = np.array(prof, float); n = len(P)
    c = np.array([0.0, 0.0])
    inn = P + (c - P) / np.maximum(np.linalg.norm(c - P, axis=1, keepdims=True), 1e-6) * thick
    inn[0], inn[-1] = P[0] + [thick, 0], P[-1] - [thick, 0]
    V = [(x, y, z) for x in (x0, x1) for y, z in np.vstack([P, inn])]
    F, m = [], 2 * n
    for i in range(n - 1):
        F += [(i, i + m, i + 1), (i + 1, i + m, i + 1 + m)]                       # outside
        F += [(n + i, n + i + 1, n + i + m), (n + i + 1, n + i + 1 + m, n + i + m)]  # inside
    for lip in ((0, n), (n - 1, 2 * n - 1)):
        a, b = lip; F += [(a, b, a + m), (b, b + m, a + m)]
    for off in (0, m):                                                             # end walls, solid down to the lip
        if walls:
            fan(V, F, [off + i for i in range(n)])
        else:
            for i in range(n - 1): F += [(off + i, off + i + 1, off + n + i + 1), (off + i, off + n + i + 1, off + n + i)]
    return V, F


def ball(cx, cy, cz, sx, sy, sz, n=1.0, U=16, Vn=10):
    pw = lambda v: math.copysign(abs(v) ** n, v)
    V, F = [], []
    for j in range(Vn + 1):
        v = -math.pi / 2 + math.pi * j / Vn
        for i in range(U):
            u = 2 * math.pi * i / U
            V.append((cx + sx * pw(math.cos(v)) * pw(math.cos(u)), cy + sy * pw(math.cos(v)) * pw(math.sin(u)), cz + sz * pw(math.sin(v))))
    for j in range(Vn):
        for i in range(U):
            a, b = j * U + i, j * U + (i + 1) % U
            F += [(a, b, b + U), (a, b + U, a + U)]
    return V, F


def tube(path, r, seg=8):
    path = [np.array(p, float) for p in path]; V, F = [], []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        s = np.cross(t, (1, 0, 0)); s = np.cross(t, (0, 1, 0)) if np.linalg.norm(s) < 1e-3 else s
        s /= np.linalg.norm(s); q = np.cross(t, s); rr = r(i / (len(path) - 1)) if callable(r) else r
        V += [tuple(p + rr * (math.cos(2 * math.pi * k / seg) * s + math.sin(2 * math.pi * k / seg) * q)) for k in range(seg)]
    for i in range(len(path) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            F += [(a, b, b + seg), (a, b + seg, a + seg)]
    fan(V, F, list(range(seg))); fan(V, F, [(len(path) - 1) * seg + k for k in range(seg)])
    return V, F


def h1(a):
    v = np.sin(a * 12.9898 + 4.1414) * 43758.5453
    return v - np.floor(v)


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def png(path, a):
    h, w = a.shape[:2]
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))
