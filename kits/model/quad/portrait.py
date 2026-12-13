"""Simple cross-section study with a smooth close cap."""
from flow import *


def nose(z):
    return 1.35 * ga(z - 159, 1.45) + 0.22 * ga(z - 156, 1.0)


def relief(x, z):
    return (
        -nose(z) * ga(x, 0.76 + 0.1 * ga(z - 158, 0.7))
        - 0.31 * ga(abs(x) - 0.76, 0.32) * ga(z - 157.71, 0.45)
        + 0.27 * ga(abs(x) - 3.63, 1.66) * ga(z - 162.15, 1.01)
        - 0.19 * ga(abs(x) - 3.68, 1.74) * ga(z - 163.53, 0.54)
    )


def soften(x, z):
    # Keep the central lip and chin profile; let the cheek pass alongside.
    _, r, f, b = sample("face", np.asarray(z)).T
    soft = -9.87 + 1.82 * np.exp(-(z - 152.27) / 2.66)
    return (soft - f) * (1 - ga(x, 1.5)) * ramp(152.15, 153.22, z) * ramp(160.0, 157.82, z)


def surface(x, z):
    _, r, f, b = sample("face", np.asarray(z)).T
    return (
        (f + b) * 0.5
        - 0.5 * (b - f) * np.maximum(0.001, 1 - (x / r) ** 2) ** 0.40
        + relief(x, z)
        + soften(x, z) * np.maximum(0.001, 1 - (x / r) ** 2) ** 0.40
    )


def face():
    Z = np.linspace(152.1, 175.9, 50)
    v = section("face", Z, 56)
    x, y, z = v.transpose(2, 0, 1)
    # Replace only the anterior arcs, preserving the cranium and masseter.
    for i in range(len(Z)):
        u = np.r_[0:14, 43:56]
        _, _, f, b = sample("face", Z[i])
        y[i, u] = (
            0.5 * (f + b)
            - 0.5
            * (b - f - 2 * soften(x[i, u], Z[i]))
            * np.maximum(0.0, np.cos(u * np.pi / 28)) ** 0.8
            + relief(x[i, u], Z[i])
        )
    add(
        "Cranium and profile",
        1,
        "Skin",
        "head",
        v,
        {"chin": 4, "nose": 14, "brow": 24},
        {"profile": (0, 2, 31)},
    )
    neck = section("neck", np.linspace(140, 160, 25), 28)
    nx, ny, nz = neck.transpose(2, 0, 1)
    nx *= 1 + 0.32 * ramp(147, 142, nz) - 0.097 * ramp(141.9, 140.0, nz)
    ny -= 1.84 * ramp(147, 142.95, nz) * ramp(1.0, -4.0, ny)
    ny *= 1 - 0.1 * ramp(142.0, 140.0, nz)
    add("Neck", 2, "Skin", "trunk", neck, {"throat": 11}, {"nape": (14, 3, 21)})

    for side, s in (("L", 1), ("R", -1)):
        knot("Pinna." + side, 1, "Skin", "head", (s * 7.8, -0.12, 161.0), (0.93, 1.25, 2.4), 16, 10)
        u = orb((s * 3.43, 0.0, 162.0), (0.49, 0.11, 0.58))
        x, y, z = u.reshape(-1, 3).T
        y += surface(x, z) - 0.05
        add("Marker." + side, 1, "Ink", "head", u)


def hair():
    rows = section("hair", np.linspace(164, 177.2, 28), 48)
    add("Close cap", 3, "Hair", "head", rows)
