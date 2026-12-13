"""Ordered quad strips and four-corner caps, built in centimetres."""
import numpy as np
from functools import lru_cache
from proportions import sample, P
from volume import v as occ, pitch, corner as origin, order

labels = ["empty", *order]
# Reconstruct each deposited part's visible cross-section extents from its occupied cells.
fits = {}
for k, key in enumerate(labels[1:], 1):
    volume = occ == k
    X = np.nonzero(volume.any(axis=1))
    Y = np.nonzero(volume.any(axis=0))
    lim = np.full((occ.shape[2], 4), np.nan)
    for j in np.unique(X[1]):
        xx = (X[0][X[1] == j] + 0.5) * pitch + origin[0]
        yy = (Y[0][Y[1] == j] + 0.5) * pitch + origin[1]
        if key in ("arm", "cuff", "hand", "trouser", "shoe"):
            xx = xx[xx > 0]
        if len(xx) and len(yy):
            lim[j] = [
                (xx.min() + xx.max()) / 2,
                (np.ptp(xx) + pitch) / 2,
                yy.min() - 0.5 * pitch,
                yy.max() + 0.5 * pitch,
            ]
    fits[key] = lim


def guide(key, z):
    # Do not pull a contour inward when the neighbouring garment occluded part of a section.
    z = np.atleast_1d(z)
    a = sample(key, z)
    b = fits[key][np.clip((z / pitch).astype("i"), 0, occ.shape[2] - 1)]
    err = np.nan_to_num(b - a)
    valid = np.max(abs(err), 1) < 0.56
    err[~valid] = 0
    return a + 0.23 * err


def ga(x, w):
    return np.exp(-((x / w) ** 2))


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def power(v, a):
    return np.sign(v) * np.abs(v) ** a


def section(key, z, n, side=1, expo=1.0):
    z = np.asarray(z)
    c, r, f, b = guide(key, z).T
    t = 2 * np.pi * np.arange(n) / n
    x = side * (c[:, None] + r[:, None] * power(np.sin(t), expo))
    y = (b + f)[:, None] * 0.5 - (b - f)[:, None] * 0.5 * power(np.cos(t), expo)
    return np.stack([x, y, np.repeat(z[:, None], n, 1)], axis=2)


def bezier(points, count=16):
    p = np.asarray(points, float)
    t = np.linspace(0, 1, count)[:, None]
    q = [np.broadcast_to(k, (count, 3)) for k in p]
    while len(q) > 1:
        q = [a * (1 - t) + b * t for a, b in zip(q, q[1:])]
    return q[0]


def normalize(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1.0e-12)


def tube(path, n, radii, axis=(1.0, 0, 0), ratio=1.0):
    p = np.asarray(path, float)
    tangent = normalize(np.gradient(p, axis=0))
    U = []
    a = np.asarray(axis, float)
    for tangent_i in tangent:
        v = a - tangent_i * (tangent_i @ a)
        if np.linalg.norm(v) < 1.0e-4:
            v = np.cross(tangent_i, [0, 1.0, 0])
        a = normalize(v)
        U.append(a)
    U = np.asarray(U)
    V = np.cross(tangent, U)
    phi = 2 * np.pi * np.arange(n) / n
    if np.ndim(ratio) == 0 and abs(1 - ratio) > 1e-5:
        # Equalise the two sides of each elliptical quarter arc.
        theta = np.linspace(0, 2 * np.pi, 513)
        d = np.hypot(np.diff(np.cos(theta)), ratio * np.diff(np.sin(theta)))
        cum = np.r_[0, np.cumsum(d)]
        phi = 0.22 * phi + 0.78 * np.interp(phi * cum[-1] / (2 * np.pi), cum, theta)
    radius = np.broadcast_to(np.asarray(radii), (len(p),))[:, None, None]
    shape = np.broadcast_to(np.asarray(ratio), (len(p),))[:, None, None]
    return p[:, None] + radius * (
        np.cos(phi)[None, :, None] * U[:, None] + np.sin(phi)[None, :, None] * V[:, None] * shape
    )


def orb(center, radii, n=12, m=6):
    angles = np.linspace(-1.27, 1.27, m)
    phi = 2 * np.pi * np.arange(n) / n
    a = np.cos(angles)[:, None] * np.sin(phi)
    b = -np.cos(angles)[:, None] * np.cos(phi)
    c = np.sin(angles)[:, None] + 0 * a
    return np.asarray(center) + np.asarray(radii) * np.stack([a, b, c], axis=2)


@lru_cache(None)
def cap(n):
    # A discrete harmonic square with its 4m boundary mapped to one contour.
    m = n // 4
    assert 4 * m == n and m >= 2
    ids = np.empty((m + 1, m + 1), "i")
    chain = (
        [(0, i) for i in range(m)]
        + [(i, m) for i in range(m)]
        + [(m, m - i) for i in range(m)]
        + [(m - i, 0) for i in range(m)]
    )
    for i, ij in enumerate(chain):
        ids[ij] = (i - m // 2) % n
    L = (m - 1) ** 2
    ids[1:-1, 1:-1] = np.arange(L).reshape(m - 1, m - 1) + n
    A = np.eye(L) * 4
    B = np.zeros((L, n))
    for j in range(1, m):
        for i in range(1, m):
            k = ids[j, i] - n
            for t in (ids[j - 1, i], ids[j, i - 1], ids[j + 1, i], ids[j, i + 1]):
                if t < n:
                    B[k, t] += 1
                else:
                    A[k, t - n] -= 1
    F = np.stack([ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]], axis=-1).reshape(-1, 4)
    return np.linalg.solve(A, B), F


class Part:
    def __init__(self, name, region, color, bind, rows, marks=None, arcs=None):
        self.name = name
        self.region = region
        self.color = color
        self.bind = bind
        m, n, _ = rows.shape
        assert m >= 2 and np.isfinite(rows).all(), name
        self.groups = {}
        idx = np.arange(m * n, dtype="i").reshape(m, n)
        for key, row in (marks or {}).items():
            self.groups["LOOP_" + key] = idx[row]
        for key, (col, i, j) in (arcs or {}).items():
            self.groups["ARC_" + key] = idx[i:j, col]
        a, b = idx[:-1], idx[1:]
        faces = [
            np.stack([a, np.roll(a, -1, axis=1), np.roll(b, -1, axis=1), b], axis=2).reshape(-1, 4)
        ]
        points = [rows.reshape(-1, 3)]
        # Lift only the four terminal corners when the cap angle is too open.
        # Interior joint rings are locked. The adjustment is in the cross-sectional plane.
        for top in (0, -1):
            row = rows[top]
            for corner in (np.arange(4) * (n // 4) - n // 8) % n:
                a = row[(corner - 1) % n]
                b = row[(corner + 1) % n]
                chord = b - a
                direction = normalize(chord)
                normal = row[corner] - a
                normal -= direction * (normal @ direction)
                need = 0.108 * np.linalg.norm(chord) - np.linalg.norm(normal)
                if need > 0:
                    row[corner] += normalize(normal) * need
        W, F = cap(n)
        for top in [0, -1]:
            ids = np.r_[idx[top], np.arange(len(W)) + sum(map(len, points))]
            points.append(W @ rows[top])
            faces.append(ids[F[:, ::-1] if top == 0 else F])
        self.p = np.vstack(points)
        self.f = np.vstack(faces)
        pa, pb, pc, pd = self.p[self.f].transpose(1, 0, 2)
        vol = np.einsum("ij,ij->i", pa, np.cross(pb, pc) + np.cross(pc, pd)).sum() / 6
        assert abs(vol) > 1e-8, name
        if vol < 0:
            self.f = self.f[:, ::-1].copy()
        self.n = n
        self.m = m


parts = []


def add(name, region, color, bind, rows, marks=None, arcs=None):
    ob = Part(name, region, color, bind, rows, marks, arcs)
    parts.append(ob)
    return ob


def trim(name, reg, col, bind, path, r=0.11, n=8, axis=(1, 0, 0), ratio=1.0):
    # Measure each station along a tapered generatrix, in units of the local
    # chord. Monotone Hermite interpolation preserves the crease and endpoints.
    p = np.asarray(path, dtype=float)
    r = np.broadcast_to(np.asarray(r, dtype=float), (len(p),))
    q = np.column_stack((p, r))
    ds = np.linalg.norm(np.diff(q, axis=0), axis=1)
    ds = np.maximum(ds, 1.0e-6)
    arc = np.r_[0, np.cumsum(ds)]
    chord = (r[1:] + r[:-1]) * np.sin(np.pi / n) * max(0.56, ratio**0.53)
    desired = np.r_[0, np.cumsum(ds / chord)]
    steps = max(5, min(355, round(desired[-1] / 1.215)))
    steps = max(steps, len(p) - 1)
    u = np.interp(np.linspace(0, desired[-1], steps + 1), desired, arc)
    j = np.minimum(len(p) - 2, np.searchsorted(arc, u, "right") - 1)
    h = ds[j, None]
    t = (u - arc[j])[:, None] / h
    d = np.gradient(q, arc, axis=0)
    new = (1 - t) ** 2 * ((1 + 2 * t) * q[j] + h * t * d[j]) + t * t * (
        (3 - 2 * t) * q[j + 1] + h * (t - 1) * d[j + 1]
    )
    return add(name, reg, col, bind, tube(new[:, :3], n, new[:, 3], axis, ratio))


def knot(name, reg, col, bind, center, rad, n=12, m=6):
    return add(name, reg, col, bind, orb(center, rad, n, m))


def flow_panel(name, color, rows):
    # A thin panel uses front/back matched rectangular grids. The four edges
    # remain explicit, with one valence-three corner at each end of the wall.
    m, n, _ = rows.shape
    obj = Part.__new__(Part)
    obj.name = name
    obj.region = 4
    obj.color = color
    obj.bind = "trunk"
    obj.groups = {}
    normal = normalize(np.cross(np.gradient(rows, axis=1), np.gradient(rows, axis=0))).reshape(
        -1, 3
    )
    front = rows.reshape(-1, 3)
    back = front - normal * 0.22
    idx = np.arange(m * n).reshape(m, n)
    first = np.stack((idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]), axis=-1).reshape(
        -1, 4
    )
    a = np.r_[idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]]
    rim = front[a]
    step = normalize(np.roll(rim, -1, axis=0) - rim)
    out = normalize(np.cross(np.roll(step, 1, axis=0) + step, normal[a]))
    bevel1 = rim - 0.068 * normal[a] + 0.048 * out
    bevel2 = rim - 0.152 * normal[a] + 0.048 * out
    obj.p = np.vstack((front, back, bevel1, bevel2))
    extra = np.arange(len(a)) + 2 * m * n
    chain = [a, extra, extra + len(a), a + m * n]
    walls = []
    for c, d in zip(chain, chain[1:]):
        walls.append(np.stack((c, d, np.roll(d, -1), np.roll(c, -1)), axis=1))
    obj.f = np.vstack((first, first[:, ::-1] + m * n, *walls))
    parts.append(obj)
