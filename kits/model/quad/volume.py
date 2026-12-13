import numpy as np
from proportions import P, sample

pitch = 0.40
corner = np.array([-32.0, -21.2, 0.0])
shape = (160, 102, 446)
X, Y, Z = [(np.arange(n) + 0.5) * pitch + b for n, b in zip(shape, corner)]
v = np.zeros(shape, "u1")
x = X[:, None, None]
y = Y[None, :, None]
order = ["shoe", "trouser", "pelvis", "body", "arm", "cuff", "hand", "neck", "face", "hair"]
for k, key in enumerate(order, 1):
    lo, hi = P[key][0][0], P[key][-1][0]
    q = np.where((Z >= lo) & (Z <= hi))[0]
    z = Z[q]
    a, r, f, b = sample(key, z).T
    for side in (1, -1) if a.max() > 1 else (1,):
        xx = (side * x - a) / r
        yy = (y - 0.5 * (f + b)) / (0.5 * (b - f))
        exponent = {"shoe": 3.25, "body": 2.41, "cuff": 2.16, "trouser": 2.12}.get(key, 2.0)
        mask = abs(xx) ** exponent + abs(yy) ** exponent <= 1
        v[:, :, q] = np.where(mask, k, v[:, :, q])


def ell(cx, cy, cz, u, w, h, tag):
    a, b, c = np.ogrid[: shape[0], : shape[1], : shape[2]]
    mask = ((X[a] - cx) / u) ** 2 + ((Y[b] - cy) / w) ** 2 + ((Z[c] - cz) / h) ** 2 <= 1
    v[mask] = order.index(tag) + 1


ell(0, -9.3, 159, 1.1, 1.35, 1.3, "face")
for s in (-1, 1):
    ell(s * 7.8, -0.12, 161, 0.93, 1.25, 2.4, "face")
